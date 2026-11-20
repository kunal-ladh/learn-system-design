---
title: "JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV"
type: concept
category: Spring Data
tags: [concept, spring-data, jpa, hibernate, n-plus-one, osiv]
aliases: [N+1 problem, LazyInitializationException, Open Session in View, OSIV, open-in-view, JOIN FETCH, EntityGraph, BatchSize, Hibernate pitfalls]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[Spring Data JPA Repositories]]", "[[@Transactional Internals]]", "[[Transaction Propagation & Isolation]]", "[[HikariCP & Connection Pools]]", "[[equals & hashCode Contract]]", "[[Spring MVC Request Lifecycle]]", "[[Performance Tuning a Spring Boot Service]]", "[[Spring Boot 4.0 — What Changed]]"]
summary: "Hibernate loads what you touch, when you touch it: a lazy collection read in a loop is one query per row (N+1), a lazy read after the transaction is a LazyInitializationException, and Spring Boot's open-in-view=true default hides the second problem by keeping the persistence context open for the whole request — at the price of queries firing during JSON serialisation and connections held while the controller waits on other services. The fixes are explicit fetching (JOIN FETCH, @EntityGraph, @BatchSize), DTO projections, readOnly transactions, counting statements in tests, and open-in-view=false."
created: 2026-11-10
updated: 2026-11-10
---

# JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV

> [!abstract] In one sentence
> Every pitfall here is the same mechanism seen from a different angle — Hibernate fetches lazily by default for collections and eagerly for single-valued associations, runs the fetch at the moment you call the getter, and needs an open `EntityManager` to do it — so the cure is always to decide the fetch plan per use case (`JOIN FETCH`, `@EntityGraph`, `@BatchSize`, or a DTO query), to keep data access inside the transaction, and to turn off `spring.jpa.open-in-view` so the framework stops papering over the misses.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `List<Account> accounts = repo.findAll(); for (var a : accounts) total += a.getEntries().size();` with `@OneToMany List<Entry> entries` — how many SQL statements for 200 accounts? Now move that loop into the controller, after the service's `@Transactional` method has returned: does it throw, and does the answer change with `spring.jpa.open-in-view=true` (the default) versus `false`?

## Definition

- **Fetch types.** JPA defaults: `@ManyToOne` and `@OneToOne` are `EAGER`, `@OneToMany` and `@ManyToMany` are `LAZY`. Lazy single-valued associations are Hibernate proxies (a generated subclass whose first method call loads the row); lazy collections are `PersistentBag`/`PersistentSet` wrappers that load on first access. `EAGER` is a loading rule, not a join rule: a JPQL query that returns `Entry` with an eager `@ManyToOne Account` runs the query and then one extra select per distinct account unless the query fetches it.
- **N+1.** One query for the parents, then one query per parent for a child association touched in a loop. The lazy version happens in your loop; the eager version happens inside Hibernate right after the first query. Both look like "the page is slow" and neither shows up in the code as a query.
- **`LazyInitializationException`** ("could not initialize proxy – no Session"). A lazy association touched after its persistence context closed — after the `@Transactional` method returned, in a controller, in a `@Async` method, in a Kafka listener thread, during JSON serialisation.
- **Open Session in View (OSIV)**, Spring's `OpenEntityManagerInViewInterceptor`, registered by Boot when `spring.jpa.open-in-view=true` — which is the default, with a startup warning ("spring.jpa.open-in-view is enabled by default. Therefore, database queries may be performed during view rendering…"). It binds an `EntityManager` to the request thread before the controller runs and closes it after the response is written, so lazy loads work anywhere on the request thread. Boot 4.0 kept the default after reconsidering it (the maintainers deferred the change).
- **The persistence context** is the first-level cache and the dirty-checking registry: every entity loaded in a transaction is kept, snapshotted and compared at flush. Large loops over entities are slow and memory-hungry for that reason alone.

## Problem solved

ORM lazy loading solves the real problem of not loading the whole object graph for every read: an `Account` with ten thousand entries must not drag them in when you only want its balance. The price is that the loading decision moves from the query to the first getter call, where it is invisible, unbounded and tied to an open session. Every technique below moves that decision back to a place you can see — the repository method, the query, or the DTO — so that one use case runs a known number of statements inside one transaction.

## How it works

```mermaid
flowchart TD
    q["repo.findAll()<br/>1 query: accounts"] --> loop["for each account:<br/>account.getEntries()"]
    loop --> pc{"persistence context open?"}
    pc -->|"no: tx ended, open-in-view=false"| lie["LazyInitializationException"]
    pc -->|"yes: inside tx, or OSIV"| init{"collection initialised?"}
    init -->|"no"| sel["SELECT ... FROM entry WHERE account_id = ?<br/>one per account: the N in N+1"]
    init -->|"yes"| mem["in-memory, no SQL"]
    sel --> bs{"@BatchSize / default_batch_fetch_size?"}
    bs -->|"yes"| inq["WHERE account_id IN (?, ?, ..., ?)<br/>N / batch queries"]
    bs -->|"no"| n["N extra round trips"]
    fix["JOIN FETCH / @EntityGraph / DTO query"] -.->|"decides the plan up front"| q
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV — How it works.excalidraw]]
> [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Where OSIV sits.** `DispatcherServlet` → `OpenEntityManagerInViewInterceptor.preHandle` opens an `EntityManager` and binds it to the thread → controller → service `@Transactional` (joins the bound `EntityManager`; the transaction commits, the context stays open) → controller maps entities to JSON → Jackson calls getters → lazy loads fire in auto-commit mode, outside any transaction → response written → `afterCompletion` closes the `EntityManager`. What that costs: queries during serialisation that no `@Transactional` boundary owns (no isolation with the service's transaction, no retry, no `readOnly` hint); the persistence context, with every entity the request loaded, alive until the response is sent; and, with Hibernate's default connection handling (`DELAYED_ACQUISITION_AND_RELEASE_AFTER_TRANSACTION`), a connection acquired by a non-transactional lazy load that is only returned when the `EntityManager` closes at the end of the request — so a controller that lazy-loads, then calls a slow downstream service, is holding a pooled connection while it waits. Pool exhaustion under load is the classic symptom; the Hikari `active` and `pending` gauges show it ([[HikariCP & Connection Pools]]).

**Where the queries come from.** Hibernate's `AUTO` flush runs before any JPQL/SQL query that might touch dirty tables: it walks every managed entity, compares it with its snapshot, and issues the updates first. In a loop that loads thousands of entities and runs a query per iteration, flush-time dirty checking becomes the hot spot, not the SQL.

> [!example] Statements for 200 accounts and their entries, by fetch strategy
> ![[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV — Statements for 200 accounts and their entries, by fetch strategy.excalidraw]]
> [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV — Statements for 200 accounts and their entries, by fetch strategy.excalidraw|Open in Excalidraw]] — the first two rows are the ones you find in production; the last three are the ones you write on purpose

%% excalidraw-spec
{"kind": "grid", "title": "Statements for 200 accounts and their entries, by fetch strategy", "col_labels": ["", "strategy", "statements", "rows transferred"], "row_labels": ["", "lazy, touched in loop", "eager @ManyToOne from entries side", "@BatchSize(50) on the collection", "JOIN FETCH / @EntityGraph", "DTO projection (select new)", "two queries: ids page + IN fetch"], "rows": [ ["N+1", "201", "accounts + entries"], ["N+1 after the first query", "1 + distinct accounts", "same"], ["batched IN", "1 + 4", "same"], ["single join", "1", "accounts x entries (duplicated parent columns)"], ["single select", "1", "only the columns asked for"], ["paginated fetch", "2", "one page, no in-memory paging"] ], "highlight": [ [0, 1], [1, 1] ], "caption": "the first two rows are the ones you find in production; the last three are the ones you write on purpose"}
%%

## Code

The entity pair used throughout — note the explicit `LAZY` on the `@ManyToOne`, the `Set` for the collection, and the id-based `equals` that does not touch lazy state:

```java
// snippet — needs Spring Data JPA / Jakarta Persistence on the class path
import jakarta.persistence.*;
import java.math.BigDecimal;
import java.util.*;

@Entity
class Account {
    @Id @GeneratedValue(strategy = GenerationType.SEQUENCE) Long id;
    String number;
    @OneToMany(mappedBy = "account", fetch = FetchType.LAZY)   // LAZY is the default for collections; written out for the reader
    @org.hibernate.annotations.BatchSize(size = 50)            // "when you load one lazily, load up to 50 in one IN query"
    Set<Entry> entries = new HashSet<>();                       // Set, not List: two List fetches throw MultipleBagFetchException

    @Override public boolean equals(Object o) {                 // id-based: stable once persisted, no lazy access, proxy-safe
        return o instanceof Account other && id != null && id.equals(other.id);
    }
    @Override public int hashCode() { return getClass().hashCode(); }   // constant: id is null before persist, so it cannot be used
}

@Entity
class Entry {
    @Id @GeneratedValue(strategy = GenerationType.SEQUENCE) Long id;
    @ManyToOne(fetch = FetchType.LAZY)                           // the JPA default is EAGER: always override it
    @JoinColumn(name = "account_id") Account account;
    BigDecimal amount;
    @Version long version;
}
```

The repository: one query per use case, fetch plan declared up front. `JOIN FETCH` for "always the whole thing", `@EntityGraph` for the same without rewriting the query, a projection for read models, and the two-query pattern for a page with collections:

```java
// snippet — needs Spring Data JPA / Jakarta Persistence on the class path
import jakarta.persistence.*;
import org.springframework.data.domain.*;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
import java.math.BigDecimal;
import java.util.*;

interface AccountSummary {                                    // interface projection: SELECT only these columns
    String getNumber();
    BigDecimal getBalance();
}

record AccountRow(Long id, String number, long entryCount) {}  // constructor expression target

interface AccountRepository extends JpaRepository<Account, Long> {

    @Query("select distinct a from Account a left join fetch a.entries where a.id in :ids")
    List<Account> findWithEntries(@Param("ids") Collection<Long> ids);        // one statement; distinct dedupes the parent rows

    @EntityGraph(attributePaths = "entries")
    Optional<Account> findWithEntriesById(Long id);                            // derived query + fetch plan, no JPQL

    @Query("select a.number as number, sum(e.amount) as balance from Account a join a.entries e group by a.number")
    List<AccountSummary> summaries();                                           // no entities, no persistence context cost

    @Query("select new AccountRow(a.id, a.number, count(e)) from Account a left join a.entries e group by a.id, a.number")
    Page<AccountRow> rows(Pageable pageable);                                   // paginates in SQL because nothing is fetched

    @Query("select a.id from Account a order by a.number")
    Page<Long> idPage(Pageable pageable);                                       // step 1 of the two-query pattern
}
```

The service: the transaction is where entities live, `readOnly` for reads, and the two-query pattern instead of `JOIN FETCH` + `Pageable` (which Hibernate pages *in memory* with the warning `HHH90003004: firstResult/maxResults specified with collection fetch; applying in memory`):

```java
// snippet — needs Spring Data JPA / Jakarta Persistence on the class path
import org.springframework.data.domain.*;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.util.*;

record AccountDto(Long id, String number, int entries) {}

@Service
class AccountService {
    private final AccountRepository repo;
    AccountService(AccountRepository repo) { this.repo = repo; }

    @Transactional(readOnly = true)                              // FlushMode.MANUAL + read-only session: no dirty-check snapshots
    public List<AccountDto> page(Pageable pageable) {
        Page<Long> ids = repo.idPage(pageable);                   // query 1: the page of ids, paged in SQL
        Map<Long, Account> byId = new HashMap<>();
        for (Account a : repo.findWithEntries(ids.getContent())) byId.put(a.getId(), a);   // query 2: those accounts with entries
        List<AccountDto> out = new ArrayList<>();
        for (Long id : ids) out.add(toDto(byId.get(id)));         // mapping happens here, inside the transaction, not in the controller
        return out;
    }

    private static AccountDto toDto(Account a) {
        return new AccountDto(a.getId(), a.getNumber(), a.getEntries().size());
    }
}
```

Proving it in a test — count statements instead of trusting your reading of the mapping. Hibernate statistics are enough; `datasource-proxy` or `p6spy` give the same number with the SQL text:

```java
// snippet — @DataJpaTest with spring.jpa.properties.hibernate.generate_statistics=true
import org.hibernate.SessionFactory;
import org.hibernate.stat.Statistics;

Statistics stats = entityManagerFactory.unwrap(SessionFactory.class).getStatistics();
stats.clear();
service.page(PageRequest.of(0, 20));
assertThat(stats.getPrepareStatementCount()).isEqualTo(2);    // fails loudly the day someone adds a lazy getter to toDto
```

Batch writes, the other half of the performance story — `IDENTITY` ids defeat JDBC batching because Hibernate needs the generated key after each row, so use a sequence with a pooled optimizer, order the statements and flush in chunks:

```java
// snippet — application properties for batched inserts/updates
// spring.jpa.properties.hibernate.jdbc.batch_size=50
// spring.jpa.properties.hibernate.order_inserts=true
// spring.jpa.properties.hibernate.order_updates=true
// spring.jpa.properties.hibernate.default_batch_fetch_size=50     # global @BatchSize for lazy loads
// spring.jpa.properties.hibernate.query.fail_on_pagination_over_collection_fetch=true   # make HHH90003004 an exception
// spring.jpa.open-in-view=false
// logging.level.org.hibernate.SQL=DEBUG
// logging.level.org.hibernate.orm.jdbc.bind=TRACE                   # bound parameters (Hibernate 6+)

// and in a batch job: flush and clear every batch_size entities so the persistence context stays small
// for (int i = 0; i < rows.size(); i++) { em.persist(rows.get(i)); if (i % 50 == 49) { em.flush(); em.clear(); } }
```

## Configuration

| Property | Default | Set it to | Why |
|---|---|---|---|
| `spring.jpa.open-in-view` | `true` (with warning) | `false` | lazy loads fail fast in tests instead of running during serialisation in production |
| `spring.jpa.properties.hibernate.default_batch_fetch_size` | unset | `50`–`100` | turns every lazy N+1 into N/50 `IN` queries without touching the mappings |
| `spring.jpa.properties.hibernate.jdbc.batch_size` + `order_inserts`/`order_updates` | unset | `50`, `true` | real JDBC batching for writes (not with `IDENTITY`) |
| `spring.jpa.properties.hibernate.query.fail_on_pagination_over_collection_fetch` | `false` | `true` | in-memory pagination becomes an error |
| `spring.jpa.properties.hibernate.generate_statistics` | `false` | `true` in tests | statement counts for assertions; `org.hibernate.stat` logs per-session summaries |
| `spring.jpa.properties.hibernate.enable_lazy_load_no_trans` | `false` | leave it | opens a temporary session per lazy load: the anti-fix |
| `spring.jpa.show-sql` | `false` | leave it; use `logging.level.org.hibernate.SQL=DEBUG` | `show-sql` prints to stdout, bypassing the log format and sampling |
| `spring.jpa.hibernate.ddl-auto` | `none` (Boot, non-embedded) | `validate` | catches a mapping that drifted from Flyway's schema at startup |

## What changed in Spring 6 → 7

Spring Boot 3 brought Hibernate 6 (the SQM query engine, Jakarta packages, `@Fetch`/`@BatchSize` unchanged, in-memory pagination still a warning). Spring Boot 4.0 ships Hibernate ORM 7.2 on Jakarta Persistence 3.2 with Spring Data JPA 4.0: derived query methods are now generated as JPQL strings instead of Criteria queries (the release notes report a large throughput gain and ask for behaviour reports), single-result query methods use the new JPA 3.2 `getSingleResultOrNull()` so "no result" is `Optional.empty()` without an exception path, AOT repositories are on by default (`spring.aot.repositories.enabled=false` to opt out), and Specifications gain `DeleteSpecification`/`UpdateSpecification`. Nothing about lazy loading or OSIV changed: `spring.jpa.open-in-view` is still `true` by default, which is why this note tells you to set it yourself.

## Pitfalls

> [!warning] What goes wrong
> - **The loop.** Any getter on a lazy association inside a loop over entities. Look for `.get…().size()`, `.stream()` on a collection field, or a mapper called per entity.
> - **Eager `@ManyToOne`** left at the default: every query returning the child triggers a select per distinct parent. Mark every single-valued association `LAZY` and fetch explicitly.
> - **`@OneToOne(mappedBy = …)` cannot be lazy** without bytecode enhancement: Hibernate must query to know whether to return `null` or a proxy. Map the owning side, or accept the extra query.
> - **Mapping in the controller.** Entities returned to the web layer get serialised by Jackson, which calls every getter — with OSIV that is a hidden N+1 in the serialiser; without it, a `LazyInitializationException` wrapped in an `HttpMessageNotWritableException`. Map to DTOs inside the transaction.
> - **`JOIN FETCH` with `Pageable`**: HHH90003004, the whole result set loaded and paged in memory. Two queries (ids, then fetch) or a projection.
> - **Two `List` collections fetched together**: `MultipleBagFetchException`. Use `Set`, or fetch them in separate queries (the persistence context merges them).
> - **Lombok `@Data`/`@EqualsAndHashCode`/`@ToString` on entities**: `hashCode` over a lazy collection initialises it; bidirectional `toString` recurses until `StackOverflowError`; `equals` on a mutable field breaks `Set` membership after an update. Id-based `equals`, constant `hashCode`, `toString` without associations.
> - **Proxies and `getClass()`**: `entry.getAccount().getClass()` is `Account$HibernateProxy$…`; use `Hibernate.getClass`/`Hibernate.unproxy`, and `instanceof` rather than class equality. `final` entity methods bypass the proxy.
> - **`getReferenceById`** returns a proxy without a query — perfect for setting a foreign key, an `EntityNotFoundException` the moment you read a field of a missing row.
> - **`saveAll` in a loop with `IDENTITY` ids**: no batching, one round trip per row; `SEQUENCE` with `allocationSize` and `batch_size`.
> - **Huge persistence contexts**: a 100 k-row export in one transaction — flush-time dirty checking and memory. `readOnly = true`, `Stream` results with `clear()` every N rows, or plain JDBC.
> - **`CascadeType.REMOVE`/`orphanRemoval` on `@ManyToMany`**: deleting one side deletes shared rows. Cascades belong on compositions, never on associations between aggregates.

## How it shows up at work

- **Ledger exports.** A statement endpoint that loads `Account` then streams `entries` through a DTO mapper was an N+1 that nobody saw in development (ten accounts) and a 40-second request in production (thousands). `@BatchSize` fixed it in an afternoon; the real fix was the projection query that returns exactly the statement columns.
- **Hikari exhaustion during a downstream outage.** With OSIV on, controllers that lazily touched an association and then called the NSDL or a partner API held connections for the duration of the slow call; when the partner timed out at 30 s, `pending` climbed and unrelated endpoints began failing with `Connection is not available, request timed out after 30000ms`. `open-in-view=false` plus mapping inside the service turned a cascading outage into a single slow endpoint. Told as a STAR story, this belongs in the Behavioural vault.
- **Kafka listeners and `@Async`.** No request, no OSIV, so the same code that "worked" in a controller throws `LazyInitializationException` in a listener — the usual way a team discovers it had been relying on OSIV all along. Fetch explicitly in the repository method the listener calls.
- **Code review checklist.** Every new `@ManyToOne` has `fetch = LAZY`; every repository method that feeds a response has a known statement count (ideally asserted); no entity crosses the service boundary; `@Transactional(readOnly = true)` on read paths.

## Interview questions

1. **What is the N+1 problem and how do you find it?** One query for the parents plus one per parent for an association touched in a loop (or eagerly after the query). Find it with SQL logging plus `org.hibernate.orm.jdbc.bind`, Hibernate statistics (`getPrepareStatementCount`), `datasource-proxy`/`p6spy` query counting in tests, or APM traces showing hundreds of identical spans.
2. **Four ways to fix it, and when you pick each?** `JOIN FETCH` (always need the children, small result), `@EntityGraph` (same plan on a derived query), `@BatchSize`/`default_batch_fetch_size` (keep lazy semantics, N/50 round trips, no mapping changes), DTO projections (read models, pagination, reports). Plus the two-query pattern for pages with collections.
3. **What is `LazyInitializationException` and why does OSIV "fix" it?** A lazy load after the persistence context closed. OSIV keeps the `EntityManager` open for the whole web request, so the load succeeds — outside any transaction, during serialisation, holding the context (and possibly a connection) until the response is written. The real fix is fetching inside the transaction and returning DTOs.
4. **Why is `spring.jpa.open-in-view=true` a problem under load?** Lazy loads in the view layer run in auto-commit mode and the connection they acquire is kept until the request ends; a controller that then waits on a remote call holds a pooled connection, so a slow dependency exhausts the pool for every endpoint.
5. **`@ManyToOne` default fetch type?** `EAGER` (and `@OneToOne`); collections are `LAZY`. Eager does not mean "joined": a JPQL query plus eager `@ManyToOne` is N+1 unless the query fetches it.
6. **Why does `JOIN FETCH` with `Pageable` warn, and what do you do?** The database cannot page parents when each parent spans several joined rows, so Hibernate loads everything and pages in memory (HHH90003004). Page the ids first and fetch the page's parents with their collections, or project.
7. **What does `@Transactional(readOnly = true)` change in Hibernate?** Spring sets `FlushMode.MANUAL` and marks the session read-only, so no snapshots are kept and no dirty checking runs at flush; the JDBC connection gets the read-only hint, which some drivers and routers use for replicas.
8. **`equals`/`hashCode` on entities — what is safe?** Id-based `equals` with `instanceof` (proxy-safe) and a null check, plus a constant `hashCode` so an entity keeps its hash before and after `persist`; or a natural business key. Never a Lombok-generated pair over all fields.

## Related

### Prerequisites
- [[Spring Data JPA Repositories]] — the proxy, `SimpleJpaRepository`, query derivation and `@Query`
- [[@Transactional Internals]] — where the persistence context begins and ends
- [[equals & hashCode Contract]] — the rules that entity identity must respect

### Builds on this
- [[Transaction Propagation & Isolation]] — why a lazy load outside the transaction sees a different snapshot
- [[HikariCP & Connection Pools]] — reading `active`/`pending`/`timeout` when OSIV holds connections
- [[Spring MVC Request Lifecycle]] — where `OpenEntityManagerInViewInterceptor` runs
- [[Performance Tuning a Spring Boot Service]] — statement counts and batch sizes as tuning levers
- [[Spring Boot 4.0 — What Changed]] — Hibernate 7.2, Spring Data JPA 4.0, AOT repositories

### Questions it answers
- [[Spring Interview Questions]] — the Data and JPA block
- [[Coding Exercises — Java & Spring]] — the `@Transactional` self-invocation exercise shares the proxy mechanism

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed. Start with where the persistence context opens and closes in a request with and without OSIV.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the request timeline with the transaction, the persistence context and OSIV on it
- [ ] I can name when NOT to use `JOIN FETCH` (pagination, two bags, wide rows)
- [ ] I have written a statement-count test for one repository method at work
- [ ] I can explain to a colleague why entities should not leave the service layer

## Open questions
- [ ] Which of our Boot 3 services still run with `open-in-view` at its default? Grep the configs; check the startup logs for the warning.
- [ ] Turn on `hibernate.generate_statistics` in one service's integration tests and record the statement count of the three slowest endpoints.
- [ ] Does bytecode enhancement (`hibernate-enhance-maven-plugin`, `enableLazyInitialization`) make the inverse `@OneToOne` lazy in our schema, and is it worth the build complexity?

Sources: https://github.com/spring-projects/spring-boot/issues/47547 · https://docs.spring.io/spring-boot/reference/data/sql.html · https://github.com/spring-projects/spring-data-commons/wiki/Spring-Data-2025.1-Release-Notes · https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes · https://docs.jboss.org/hibernate/orm/7.0/userguide/html_single/Hibernate_User_Guide.html#fetching
