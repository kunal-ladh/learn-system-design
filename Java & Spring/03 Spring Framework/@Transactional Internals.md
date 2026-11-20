---
title: "@Transactional Internals"
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [TransactionInterceptor, PlatformTransactionManager, Rollback rules, TransactionSynchronization]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Spring AOP & Proxies]]", "[[Transaction Propagation & Isolation]]", "[[Spring Events]]", "[[Spring Data JPA Repositories]]", "[[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]", "[[HikariCP & Connection Pools]]", "[[Kafka Transactions & Idempotent Producer]]"]
summary: "@Transactional is a proxy interceptor that asks a PlatformTransactionManager for a transaction bound to the current thread, runs the method, and commits — or rolls back only for RuntimeException/Error unless rollbackFor says otherwise; the connection is thread-bound via TransactionSynchronizationManager, which is why self-invocation, @Async, and catching the exception inside the method all break it."
created: 2026-11-04
updated: 2026-11-04
---

# @Transactional Internals

> [!abstract] In one sentence
> `TransactionInterceptor` wraps the method: `getTransaction` (bind a connection to the thread, `setAutoCommit(false)`), invoke, then `commit` — or `rollback` if the exception matches the rollback rules, which by default means unchecked exceptions only; everything surprising about it follows from "thread-bound" and "proxy".

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A `@Transactional` method saves a ledger entry, then calls a payment gateway that throws a checked `GatewayException`. The method declares `throws GatewayException` and does not catch it. Is the ledger entry committed? Now the method catches it, logs, and returns normally — what happens? And if a nested `@Transactional` method threw a `RuntimeException` that the outer method caught?

## Definition

`@Transactional` is metadata read by `AnnotationTransactionAttributeSource` into a `TransactionAttribute` (propagation, isolation, timeout, readOnly, rollback rules, transaction manager name). `TransactionInterceptor`, installed by `@EnableTransactionManagement` (auto-configured in Boot), is an AOP `MethodInterceptor` ([[Spring AOP & Proxies]]) that drives a `PlatformTransactionManager` — `JpaTransactionManager` with JPA, `DataSourceTransactionManager` with plain JDBC, `KafkaTransactionManager`, or a `ChainedTransactionManager`-style composition — around the invocation.

## Problem solved

Manual `connection.setAutoCommit(false); try { … commit } catch { rollback } finally { close }` repeated in every service, with the extra difficulty that *every repository call inside the method must use the same connection* or there is no atomicity. Spring solves the second part by binding the connection to the thread (`TransactionSynchronizationManager`) so that `JdbcTemplate`, `EntityManager` and Spring Data repositories all transparently pick it up, and the first part by the interceptor.

## How it works

```mermaid
sequenceDiagram
    participant C as Caller
    participant P as Proxy / TransactionInterceptor
    participant TM as JpaTransactionManager
    participant TSM as TransactionSynchronizationManager
    participant M as Target method
    C->>P: postEntry()
    P->>TM: getTransaction(attribute)
    TM->>TSM: bind EntityManager + Connection to thread
    TM-->>P: TransactionStatus (newTransaction=true)
    P->>M: invoke
    M->>M: repository.save() uses bound EntityManager
    alt method returns
        M-->>P: result
        P->>TM: commit(status) -> flush, COMMIT, unbind
    else throws RuntimeException or rollbackFor match
        M-->>P: exception
        P->>TM: rollback(status) -> ROLLBACK, unbind
    else throws checked exception not in rollbackFor
        M-->>P: exception
        P->>TM: commit(status)
    end
    P-->>C: result or exception
```

**Step by step** (`TransactionAspectSupport.invokeWithinTransaction`):

1. Resolve the `TransactionAttribute` (method annotation overrides class annotation) and the manager (the `transactionManager` attribute, else the single bean, else the one named `transactionManager`).
2. `getTransaction`: consult propagation ([[Transaction Propagation & Isolation]]); for a new transaction obtain a connection from the `DataSource`, `setAutoCommit(false)`, apply isolation/readOnly/timeout, bind resources to the thread.
3. Invoke the method. Any code on the same thread that asks `DataSourceUtils.getConnection` or `EntityManager` gets the bound one.
4. On exception, `completeTransactionAfterThrowing`: `rollbackOn(ex)` is true for `RuntimeException`/`Error` by default, extended by `rollbackFor`, narrowed by `noRollbackFor`; if it is an *inner* participating transaction, the outer one is marked **rollback-only** instead.
5. On normal return, `commitTransactionAfterReturning`: if the status is rollback-only (set by an inner failure), commit throws `UnexpectedRollbackException`; otherwise JPA flushes, the connection commits, resources unbind, the connection returns to the pool.
6. `TransactionSynchronization` callbacks fire around commit: `beforeCommit`, `beforeCompletion`, `afterCommit`, `afterCompletion`. `@TransactionalEventListener` is built on these ([[Spring Events]]).

**`readOnly = true`.** Hibernate sets `FlushMode.MANUAL` (no dirty checking, no flush — a modification is silently lost), the JDBC connection is flagged read-only (Postgres driver sends `BEGIN READ ONLY`; a routing `DataSource` can send it to a replica), and Spring Data skips `merge` overhead. It is a hint, not a guard. **`timeout`** is a deadline enforced through per-statement query timeouts, so a loop that does no queries never times out.

## Self-invocation

A `@Transactional` method called from another method of the same class, a `private` method, or a call inside `@PostConstruct` runs without the interceptor: no transaction, or the caller's. Fix with a separate bean or `TransactionTemplate`; verify with `TransactionSynchronizationManager.isActualTransactionActive()`, which must be `true` inside the method.

## Code

The rollback decision and the rollback-only marking, without Spring: unchecked rolls back, checked commits, `rollbackFor` extends.

```java
import java.util.*;

interface Body { void run() throws Exception; }
class GatewayException extends Exception { }

/** Minimal TransactionInterceptor: rollback rules + rollback-only marking for participating calls. */
class TxRunner {
    private boolean active, rollbackOnly;
    private final Set<Class<? extends Throwable>> rollbackFor;
    TxRunner(Set<Class<? extends Throwable>> rollbackFor) { this.rollbackFor = rollbackFor; }

    boolean rollbackOn(Throwable t) {                       // RuleBasedTransactionAttribute.rollbackOn
        for (Class<? extends Throwable> c : rollbackFor) if (c.isInstance(t)) return true;
        return t instanceof RuntimeException || t instanceof Error;
    }
    void transactional(Body body) throws Exception {
        boolean newTx = !active;                            // REQUIRED: join if one exists
        if (newTx) { active = true; rollbackOnly = false; System.out.println("BEGIN"); }
        try { body.run(); }
        catch (Exception t) {
            if (!rollbackOn(t)) { if (newTx) commit(); }      // checked exception: still commits!
            else if (newTx) rollback();
            else { rollbackOnly = true; System.out.println("  inner: mark rollback-only"); }
            throw t;
        }
        if (newTx) commit();                                 // may throw UnexpectedRollbackException
    }
    private void commit() {
        active = false;
        if (rollbackOnly) { System.out.println("ROLLBACK (rollback-only)"); throw new IllegalStateException("UnexpectedRollbackException"); }
        System.out.println("COMMIT");
    }
    private void rollback() { active = false; System.out.println("ROLLBACK"); }
}

class Demo {
    public static void main(String[] args) {
        TxRunner tx = new TxRunner(Set.of()), strict = new TxRunner(Set.of(Exception.class));
        attempt(() -> tx.transactional(() -> { throw new IllegalStateException(); }));   // ROLLBACK
        attempt(() -> tx.transactional(() -> { throw new GatewayException(); }));        // COMMIT (checked!)
        attempt(() -> strict.transactional(() -> { throw new GatewayException(); }));    // ROLLBACK (rollbackFor)
        attempt(() -> tx.transactional(() -> {                                           // outer swallows inner failure
            try { tx.transactional(() -> { throw new IllegalStateException("inner"); }); }
            catch (Exception caught) { System.out.println("  outer caught " + caught.getMessage()); }
        }));                                                                              // -> UnexpectedRollbackException
    }
    static void attempt(Body b) { try { b.run(); } catch (Exception e) { System.out.println("caller sees " + e.getMessage()); } }
}
```

Explicit demarcation (also solves self-invocation):
```java
// snippet
@Service
class LedgerService {
    private final TransactionTemplate tx;                     // built from the PlatformTransactionManager
    LedgerService(PlatformTransactionManager tm) { this.tx = new TransactionTemplate(tm); }

    void settle(List<Entry> batch) {                          // long method, one short tx per entry
        for (Entry e : batch) tx.executeWithoutResult(status -> repo.save(e));
    }
    @Transactional(rollbackFor = Exception.class, timeout = 5)
    public void post(Entry e) throws GatewayException {
        repo.save(e);
        TransactionSynchronizationManager.registerSynchronization(new TransactionSynchronization() {
            @Override public void afterCommit() { kafka.send("ledger.events", e.id()); }   // only if committed
        });
        gateway.debit(e);
    }
}
```

## Configuration

```yaml
spring:
  transaction:
    default-timeout: 30s          # applied when the annotation sets none
  jpa:
    open-in-view: false           # keep the EntityManager scoped to the transaction, not the request
```

## What changed in Spring 6 → 7

Framework 6.0 made `@Transactional` apply to protected and package-private methods on CGLIB proxies and added reactive support via `ReactiveTransactionManager`; 6.1 added `TransactionExecutionListener` for observing begin/commit/rollback. Framework 7 leaves the annotation unchanged (`jakarta.transaction.Transactional` is still recognised, Spring's own is preferred). Boot 4.1's `spring.datasource.connection-fetch=lazy` fetches the physical connection on the first statement, so a transaction that only hits a cache no longer pins a pool connection.

## Pitfalls

> [!warning] Common mistakes
> - **Checked exception commits.** Declare `rollbackFor = Exception.class` on service transactions unless you specifically want the checked path committed.
> - **Catching inside the method.** If you swallow the exception, the interceptor sees a normal return and commits the partial work; if the exception came from an *inner* `@Transactional` bean, the outer commit throws `UnexpectedRollbackException` because the transaction is already rollback-only.
> - **Calling out of process inside the transaction.** The Kafka send or HTTP call succeeds, then the commit fails; use `afterCommit` or the outbox pattern ([[Messaging Reliability Patterns]]). The same call also holds one of Hikari's 10 connections for its whole duration ([[HikariCP & Connection Pools]]).
> - **`@Transactional` + `@Async` on one method.** The transaction is started on the caller's thread and the work runs on another; the advice order makes it either useless or wrong ([[Scheduling & @Async]]).
> - **Expecting `readOnly` to prevent writes.** Hibernate just does not flush; the write is lost silently, not rejected. And tests marked `@Transactional` roll back by default, hiding a missing transaction in production code.

## How it shows up at work

In the ledger service every posting must be atomic across the entry table and the balance table and must publish an event *only* after commit — the `afterCommit` synchronisation (or `@TransactionalEventListener`) is the pattern to describe. The inventory manager's reservation flow is the "catch inside" trap: a reservation that catches a stock exception, logs it and returns a failure DTO will have committed the partial update unless the catch block calls `TransactionAspectSupport.currentTransactionStatus().setRollbackOnly()` or rethrows. Your SME service is on Mongo: `@Transactional` there needs a `MongoTransactionManager` bean and a replica set; without it the annotation is a no-op, which is a good interview example of "the annotation needs a manager that matches the resource".

## Interview questions

1. **Default rollback rule?** `RuntimeException` and `Error`; checked exceptions commit. `rollbackFor`/`noRollbackFor` adjust it.
2. **How do repositories inside the method share the connection?** It is bound to the thread in `TransactionSynchronizationManager`; `DataSourceUtils`/`EntityManagerFactoryUtils` look there first.
3. **What is `UnexpectedRollbackException`?** The outer transaction tried to commit after an inner participating transaction marked it rollback-only.
4. **What does `readOnly=true` actually do?** Flush mode MANUAL in Hibernate, read-only hint on the JDBC connection, possible replica routing; no enforcement.
5. **How do you publish a Kafka event only after commit?** `TransactionSynchronization.afterCommit` or `@TransactionalEventListener(phase = AFTER_COMMIT)`; for true atomicity, an outbox table.
6. **Where does the transaction live with `@Async`?** On the thread that runs the method; the caller's transaction is not propagated across threads. Without the annotation at all, use `TransactionTemplate.execute`.

## Related

### Prerequisites
- [[Spring AOP & Proxies]]

### Builds on this
- [[Transaction Propagation & Isolation]] — the `getTransaction` decision in step 3
- [[Spring Events]] — `@TransactionalEventListener`
- [[Spring Data JPA Repositories]] — `SimpleJpaRepository` is itself `@Transactional`
- [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]] · [[HikariCP & Connection Pools]]
- [[Kafka Transactions & Idempotent Producer]] — the Kafka transaction manager

### Questions it answers
- [[Spring Interview Questions]] · [[Coding Exercises — Java & Spring]] — the self-invocation demo

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard
- [ ] I can name when NOT to use it
- [ ] I have solved three problems with it without hints
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which ledger methods call Kafka or HTTP inside `@Transactional`, and is the default (checked exceptions commit) relied upon anywhere?
