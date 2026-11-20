---
title: Transaction Propagation & Isolation
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [REQUIRES_NEW, NESTED, Propagation, Isolation levels, Savepoints]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[@Transactional Internals]]", "[[Spring AOP & Proxies]]", "[[HikariCP & Connection Pools]]", "[[Spring Data JPA Repositories]]", "[[Spring Events]]", "[[Locks & Atomics]]"]
summary: "Propagation answers 'what happens when a transactional method calls another': REQUIRED joins, REQUIRES_NEW suspends and opens a second connection, NESTED takes a savepoint, SUPPORTS/NOT_SUPPORTED/MANDATORY/NEVER constrain; isolation answers what one transaction may see of another (READ_COMMITTED default on Postgres, REPEATABLE_READ on MySQL) — the two are set per method on @Transactional and only honoured when a new physical transaction starts."
created: 2026-11-04
updated: 2026-11-04
---

# Transaction Propagation & Isolation

> [!abstract] In one sentence
> Propagation decides whether an inner `@Transactional` call shares the outer physical transaction (REQUIRED, the default), gets its own on a second connection (REQUIRES_NEW), or a savepoint inside the same one (NESTED); isolation decides which anomalies — dirty, non-repeatable, phantom reads — the database must prevent, at the cost of locks or MVCC conflicts.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `postLedgerEntry()` (REQUIRED) calls `auditLog.write()` (REQUIRES_NEW), which commits, then `postLedgerEntry()` throws. Is the audit row still there? Now swap REQUIRES_NEW for NESTED and answer again. Then: how many pool connections did each variant hold at the peak?

## Definition

**Propagation** is the `@Transactional` attribute consulted in `AbstractPlatformTransactionManager.getTransaction` when a transaction is already bound to the thread. **Isolation** is the JDBC `Connection.setTransactionIsolation` level applied when a *new* physical transaction starts; `DEFAULT` leaves the database's own. Both are per-method and both are ignored on joined calls (a mismatch is only detected with `validateExistingTransaction=true`).

## Problem solved

Services compose: a ledger posting calls a balance update calls an audit writer, each written as if it owned a transaction. Usually the business wants one atomic unit; sometimes an exception — the audit row must survive the failed posting. Propagation lets each method state its need without the caller knowing. Isolation addresses concurrency: two pods updating the same balance need the database, not Java, to serialise them ([[Locks & Atomics]] does not reach across pods).

## How it works

```mermaid
sequenceDiagram
    participant S as postLedgerEntry (REQUIRED)
    participant TM as TransactionManager
    participant A as auditLog.write (REQUIRES_NEW)
    participant DB as Postgres
    S->>TM: getTransaction(REQUIRED)
    TM->>DB: BEGIN on conn#1
    S->>DB: INSERT ledger_entry (conn#1, uncommitted)
    S->>A: write()
    A->>TM: getTransaction(REQUIRES_NEW)
    TM->>TM: suspend tx1 (unbind conn#1)
    TM->>DB: BEGIN on conn#2
    A->>DB: INSERT audit (conn#2)
    A->>TM: commit -> COMMIT conn#2, resume tx1
    S->>S: throws RuntimeException
    S->>TM: rollback -> ROLLBACK conn#1
    Note over S,DB: audit row survives, ledger_entry gone, 2 connections at peak
```

**The seven propagation values.**

| Propagation | Existing tx | No existing tx | Physical connections |
|---|---|---|---|
| `REQUIRED` (default) | join it; inner failure marks it rollback-only | start one | 1 |
| `REQUIRES_NEW` | suspend outer, start a new one, resume after | start one | 2 (outer stays checked out) |
| `NESTED` | JDBC savepoint; inner rollback = rollback to savepoint | start one (behaves as REQUIRED) | 1 |
| `SUPPORTS` | join it | run non-transactionally | 0 or 1 |
| `NOT_SUPPORTED` | suspend it, run non-transactionally | run non-transactionally | outer still held |
| `MANDATORY` | join it | throw `IllegalTransactionStateException` | 1 |
| `NEVER` | throw `IllegalTransactionStateException` | run non-transactionally | 0 |

`NESTED` needs savepoints: `DataSourceTransactionManager` has them; with `JpaTransactionManager` the JDBC savepoint works but the persistence context is not rewound (persisted entities stay managed), so with JPA prefer `REQUIRES_NEW`.

**Isolation levels and the anomalies they stop.**

| Level | Dirty read | Non-repeatable read | Phantom | Postgres | MySQL InnoDB |
|---|---|---|---|---|---|
| `READ_UNCOMMITTED` | allowed | allowed | allowed | behaves as READ_COMMITTED | allowed |
| `READ_COMMITTED` | no | allowed | allowed | **default** | — |
| `REPEATABLE_READ` | no | no | allowed (Postgres: no, snapshot) | serialisation failures possible | **default**, gap locks |
| `SERIALIZABLE` | no | no | no | SSI, retry on `40001` | lock-based |

A **dirty read** sees uncommitted data; a **non-repeatable read** re-reads a row and sees a committed change; a **phantom** re-runs a range query and sees new rows. MVCC databases implement the higher levels with snapshots and abort conflicting writers (`could not serialize access`), so on Postgres above READ_COMMITTED your code must retry (`@Retryable` on `CannotSerializeTransactionException`, [[Resilience — @Retryable & @ConcurrencyLimit]]). For "read balance, then write balance" the answer is usually not isolation but `SELECT … FOR UPDATE` (`@Lock(PESSIMISTIC_WRITE)`) or an optimistic `@Version`.

## Self-invocation

Propagation is evaluated by the interceptor, so a `REQUIRES_NEW` method called from within the same class simply joins the caller's transaction — there is no interceptor to suspend anything. Move it to another bean.

## Code

A simulator of the propagation table — thread-bound current transaction, suspension for REQUIRES_NEW, savepoints for NESTED, the MANDATORY/NEVER checks. Run it to answer the audit-row question.

```java
import java.util.*;

enum Propagation { REQUIRED, REQUIRES_NEW, NESTED, SUPPORTS, NOT_SUPPORTED, MANDATORY, NEVER }

/** A physical transaction: a list of writes that survive only if committed. */
class Tx {
    final String conn; final List<String> writes = new ArrayList<>(); boolean rollbackOnly;
    Tx(String conn) { this.conn = conn; }
}

class TxManager {
    private Tx current;                      // what TransactionSynchronizationManager binds to the thread
    int conns, peakConns;                    // pool connections checked out now / at peak
    final List<String> committed = new ArrayList<>();

    interface Body { void run(TxManager tm) throws RuntimeException; }

    void run(Propagation p, Body body) {
        Tx outer = current;
        if (p == Propagation.MANDATORY && outer == null) throw new IllegalStateException("MANDATORY: no existing transaction");
        if (p == Propagation.NEVER && outer != null) throw new IllegalStateException("NEVER: existing transaction found");
        boolean newTx = outer == null ? p != Propagation.SUPPORTS && p != Propagation.NOT_SUPPORTED && p != Propagation.NEVER
                                      : p == Propagation.REQUIRES_NEW;
        boolean nested = outer != null && p == Propagation.NESTED;
        if (p == Propagation.NOT_SUPPORTED || newTx) current = null;                  // suspend
        if (newTx) { current = new Tx("conn#" + (++conns)); peakConns = Math.max(peakConns, conns); }
        int savepoint = nested ? outer.writes.size() : -1;
        try {
            body.run(this);
            if (newTx) commit(current);
        } catch (RuntimeException e) {
            if (newTx) rollback(current);
            else if (nested) outer.writes.subList(savepoint, outer.writes.size()).clear(); // rollback to savepoint
            else if (outer != null) outer.rollbackOnly = true;                             // REQUIRED: poison outer
            throw e;
        } finally {
            if (newTx) conns--;
            current = outer;                                                               // resume
        }
    }
    void write(String row) { if (current == null) committed.add(row + " (autocommit)"); else current.writes.add(row); }
    private void commit(Tx tx) { if (tx.rollbackOnly) throw new IllegalStateException("UnexpectedRollbackException"); committed.addAll(tx.writes); }
    private void rollback(Tx tx) { tx.writes.clear(); }
}

class Demo {
    static void scenario(String name, Propagation inner) {
        TxManager tm = new TxManager();
        try {
            tm.run(Propagation.REQUIRED, t -> {
                t.write("ledger_entry"); t.run(inner, u -> u.write("audit"));
                throw new RuntimeException("posting failed");
            });
        } catch (RuntimeException e) { }
        System.out.println(name + ": committed=" + tm.committed + " peakConns=" + tm.peakConns);
    }
    public static void main(String[] args) {
        scenario("REQUIRED    ", Propagation.REQUIRED);
        scenario("REQUIRES_NEW", Propagation.REQUIRES_NEW);
        scenario("NESTED      ", Propagation.NESTED);     // try: make the inner fail and the outer catch it
    }
}
```

In Spring the same thing is `@Transactional(propagation = Propagation.REQUIRES_NEW)` on `AuditLog.write` in its **own** bean, and `@Transactional(isolation = Isolation.REPEATABLE_READ, timeout = 5)` on the outermost service method.

## Configuration

```yaml
spring:
  datasource:
    hikari:
      maximum-pool-size: 10        # REQUIRES_NEW inside REQUIRED needs 2 of these per request
      transaction-isolation: TRANSACTION_READ_COMMITTED   # pool-wide default for new connections
```

## What changed in Spring 6 → 7

No semantic change. Boot 4.1's `spring.datasource.connection-fetch=lazy` changes the connection arithmetic: a transaction that never issues a statement checks out no connection, but `REQUIRES_NEW` still needs a second one the moment the inner method writes.

## Pitfalls

> [!warning] Common mistakes
> - **`REQUIRES_NEW` pool deadlock.** With a pool of 10 and 10 concurrent requests each holding an outer connection while waiting for a second, nobody progresses; Hikari's `connectionTimeout` (30 s) is the only way out ([[HikariCP & Connection Pools]]).
> - **`REQUIRES_NEW` cannot see the outer's uncommitted rows.** Different connection, different snapshot; a foreign key to the outer's new row fails.
> - **`NESTED` with JPA.** Savepoint rollback leaves the persistence context dirty; the next flush may re-issue the undone insert.
> - **Isolation on a joined method.** Ignored silently; only the outermost method's isolation counts. And `REPEATABLE_READ` on Postgres does not prevent lost updates, it raises a serialization error for the second writer — without a retry the request fails.

## How it shows up at work

In the ledger the audit trail is a textbook `REQUIRES_NEW` (the failed posting must still be visible to compliance), and the balance update is where isolation matters: two pods applying debits to the same account must either lock the row (`@Lock(PESSIMISTIC_WRITE)` on the balance query) or use `@Version` and retry. The inventory manager's reservation is the opposite: reserve stock and write the reservation in one `REQUIRED` unit, never `REQUIRES_NEW`, or a crash between them leaks stock. For the customer service on Mongo, multi-document transactions exist only with a replica set and `MongoTransactionManager`; propagation values apply but there are no savepoints, so `NESTED` is rejected.

## Interview questions

1. **REQUIRED vs REQUIRES_NEW?** Join vs suspend-and-start-new on a second connection; the inner commits independently and survives the outer's rollback.
2. **NESTED vs REQUIRES_NEW?** Same connection with a savepoint vs a separate transaction; NESTED's writes are only committed with the outer, but an inner failure can be rolled back alone.
3. **What does MANDATORY do?** Throws if no transaction exists; used to force callers to provide the boundary.
4. **Why is isolation ignored on an inner method?** It is applied only when a physical transaction starts; a joined call reuses the outer connection's level.
5. **Default isolation on Postgres and MySQL?** READ_COMMITTED and REPEATABLE_READ respectively; Spring's DEFAULT leaves them alone.
6. **How many connections does REQUIRES_NEW inside REQUIRED use?** Two at the same time; a pool sized for one per request can deadlock.
7. **How do you prevent a lost update on a balance?** Pessimistic row lock, optimistic version column with retry, or SERIALIZABLE with retry; raising isolation alone is not enough on MVCC databases without retry logic.

## Related

### Prerequisites
- [[@Transactional Internals]]
- [[Spring AOP & Proxies]]

### Builds on this
- [[HikariCP & Connection Pools]] — the two-connection arithmetic
- [[Spring Data JPA Repositories]] — `@Lock`, `@Version`
- [[Spring Events]] — `@TransactionalEventListener` as the alternative to REQUIRES_NEW side effects · [[Resilience — @Retryable & @ConcurrencyLimit]] — retrying serialization failures

### Questions it answers
- [[Spring Interview Questions]]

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
- [ ] Ledger: pool size versus concurrent `REQUIRES_NEW` audit writes under load; and does the balance update use a row lock, a version column, or nothing?
