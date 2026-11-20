---
title: "Spring Data JPA Repositories"
type: concept
category: Spring Data
tags: [concept, spring-data]
aliases: [JpaRepository, SimpleJpaRepository, Query derivation, "@Query", Projections, Pageable, "@Modifying", Repository proxy]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]", "[[@Transactional Internals]]", "[[Transaction Propagation & Isolation]]", "[[Spring AOP & Proxies]]", "[[HikariCP & Connection Pools]]", "[[Testing Spring Applications]]", "[[Reflection & Annotations]]"]
summary: "A Spring Data repository interface becomes a JDK proxy whose interceptors route each call either to SimpleJpaRepository (the CRUD methods, @Transactional at class level with readOnly=true) or to a query derived from the method name, a @Query, or your own fragment implementation; save() is persist-or-merge decided by isNew(), Pageable adds a count query, projections change the SELECT list, and @Modifying queries bypass the persistence context."
created: 2026-11-04
updated: 2026-11-04
---

# Spring Data JPA Repositories

> [!abstract] In one sentence
> `JpaRepositoryFactoryBean` builds a proxy around `SimpleJpaRepository` (CRUD over an `EntityManager`) and adds a `QueryExecutorMethodInterceptor` that parses `findTop3ByStatusOrderByCreatedAtDesc` into a JPQL `PartTree` or uses your `@Query`; every call runs inside a `@Transactional(readOnly = true)` boundary unless the caller already has one — which is why `save()` works, why lazy collections fail outside, and why a bulk `@Modifying` update leaves stale entities behind.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `repo.save(entry)` on an entity whose `@Id` is already set and that you loaded two requests ago. How many SQL statements run, and is the object you passed in the one that ends up managed? Then: `Page<Entry> findByAccount(String a, Pageable p)` — how many queries, and what makes it one?

## Definition

- **Interfaces.** `Repository<T, ID>` (marker) ← `CrudRepository` / `ListCrudRepository` ← `PagingAndSortingRepository` / `ListPagingAndSortingRepository` ← `JpaRepository<T, ID>` (adds `flush`, `saveAndFlush`, `deleteAllInBatch`, `getReferenceById`, and `QueryByExampleExecutor`). Extend `JpaRepository` for JPA; extend only `Repository` and copy the method signatures you want to expose when you need a narrow API.
- **`SimpleJpaRepository<T, ID>`** — the default implementation: `@Repository` (exception translation to `DataAccessException`) and `@Transactional(readOnly = true)` on the class, `@Transactional` on `save`, `delete*`, `flush`; wraps `EntityManager` calls and a `JpaEntityInformation` (id/version metadata).
- **Query methods** — derived from the name (`findBy`, `readBy`, `getBy`, `queryBy`, `countBy`, `existsBy`, `deleteBy`, `streamBy`, `Distinct`, `Top3`/`First`, predicates `And`/`Or`/`Between`/`LessThan`/`In`/`Like`/`Containing`/`StartingWith`/`IsNull`/`True`/`IgnoreCase`, `OrderBy…Desc`), or declared with `@Query` (JPQL, `nativeQuery = true`), or named queries (`Entity.findBy…`).
- **Fragments** — `interface EntryRepositoryCustom { … }` + `class EntryRepositoryCustomImpl` (the `Impl` postfix is the contract) are composed into the proxy for anything the above cannot express (Criteria API, batch inserts via `JdbcTemplate`).
- **Return/parameter types** — `Optional<T>`, `List`, `Stream` (open transaction required, `try-with-resources`), `Page` (with count), `Slice` (no count), `Window<T>` with `ScrollPosition` (keyset/offset scrolling, Spring Data 3.1), `Pageable`/`Sort`/`Limit` parameters, interface or class (record) **projections**, dynamic projections via a `Class<T>` parameter.

## Problem solved

JPA alone gives `EntityManager` with `persist`/`merge`/`find`/`createQuery`; every DAO repeats transaction demarcation, pagination (count + page queries), sorting, and null-handling. Spring Data generates the boilerplate from the interface at startup, validates derived queries when the context starts (a typo in a property name fails fast), translates persistence exceptions into Spring's `DataAccessException` hierarchy, and keeps the interface mockable in tests.

## How it works

```mermaid
flowchart TD
    call["ledgerRepo.findByAccountAndStatus(a, s)"] --> proxy["JDK proxy<br/>from JpaRepositoryFactoryBean"]
    proxy --> ex["ExposeInvocationInterceptor<br/>+ TransactionInterceptor<br/>(readOnly=true from SimpleJpaRepository)"]
    ex --> q{"which interceptor?"}
    q -->|"method on fragment Impl"| impl["your CustomImpl"]
    q -->|"CRUD method"| simple["SimpleJpaRepository<br/>persist / merge / find / remove"]
    q -->|"query method"| qe["QueryExecutorMethodInterceptor"]
    qe --> kind{"@Query?"}
    kind -->|"yes"| declared["StringQuery: JPQL / native<br/>bind by name or index"]
    kind -->|"no"| tree["PartTree from method name<br/>-> Criteria query"]
    declared --> em["EntityManager<br/>+ Hibernate Session"]
    tree --> em
    simple --> em
    em --> sql["SQL via Hikari connection<br/>bound to the transaction"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Data JPA Repositories — How it works.excalidraw]]
> [[Spring Data JPA Repositories — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Startup.** `@EnableJpaRepositories` (auto-configured by Boot, `spring.data.jpa.repositories.bootstrap-mode` = `default` | `deferred` | `lazy`) scans for interfaces extending `Repository`, registers a `JpaRepositoryFactoryBean` per interface, and each factory creates a proxy with the interceptors above. Derived query method names are parsed and *validated against the entity metamodel* at this point — a mistyped property is a startup failure, not a runtime one.

**`save(entity)`.** `entityInformation.isNew(entity)` — true when the `@Version` attribute is null (if there is one, wrapper type), else when the `@Id` is null (or `0` for primitives), else `Persistable.isNew()` if you implement it. New → `em.persist(entity)`: the instance becomes managed, the INSERT happens at flush (immediately with `IDENTITY` ids, which also disables JDBC insert batching). Not new → `em.merge(entity)`: Hibernate loads the current row (one SELECT, unless already in the persistence context), copies your state onto the *managed copy*, returns that copy, and the UPDATE happens at flush if anything differs. So the answer to the predict question is two statements (SELECT, then UPDATE at commit) and *no*, the object you passed stays detached — use the return value.

**Dirty checking.** Inside a transaction you rarely need `save` at all: load the entity, mutate it, let flush write the UPDATE. Calling `save` on a managed entity is a no-op `merge`.

**Paging.** `Page` runs the page query (`setFirstResult/setMaxResults`) plus a `count` query (derived, or `countQuery` on `@Query`; skipped when the first page is shorter than its size). `Slice` runs only `size + 1` rows to know if there is a next page. `Pageable.unpaged()` disables both. Offset pagination degrades with depth; `Window` + `ScrollPosition.keyset()` turns it into an indexed range scan.

**Projections.** An *interface projection* with only getters matching entity properties is **closed**: Spring Data selects just those columns (a tuple query), which is the cheapest read you can do. Add a `@Value("#{target.first + ' ' + target.last}")` method and it is **open**: the whole entity is loaded. *Class/record projections* use a JPQL constructor expression (`select new …` generated for you) — also column-only, no proxies, immutable. Nested projections pull the associated entity.

**`@Modifying`.** `@Query("update Entry e set e.status = :s where e.account = :a") @Modifying int close(...)` executes `executeUpdate` directly in SQL; the persistence context is not updated, so entities already loaded in the same transaction keep their old state — `clearAutomatically = true` clears the context after, `flushAutomatically = true` flushes pending changes before (otherwise your earlier unsaved changes can be overwritten or lost). Requires an active transaction (`@Transactional` on the caller or the method).

**Locking and concurrency.** `@Lock(LockModeType.PESSIMISTIC_WRITE)` on a query method issues `SELECT … FOR UPDATE`; `@Version` on the entity gives optimistic locking (`ObjectOptimisticLockingFailureException` on conflict). `findById` vs `getReferenceById`: the latter returns a lazy proxy without a query — use it to set a `@ManyToOne` by id without loading the parent.

## The proxy trap

The repository *is* a proxy, so `@Transactional` on it is applied the normal way — and so are all the limitations. Calling a repository from a non-transactional service method gives each call its own short read-only transaction; a lazy association on the returned entity is then touched *after* that transaction closed → `LazyInitializationException` (see [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]). The fix is a transaction on the service method that spans every repository call and every lazy access; `readOnly = true` for reads so Hibernate skips dirty checking and the pool can route to a replica ([[@Transactional Internals]]).

## Code

The mechanism without Spring: a JDK dynamic proxy that turns `findByAccountAndStatus` into a predicate over an in-memory table. This is `PartTree` + `QueryExecutorMethodInterceptor` reduced to the idea.

```java
import java.lang.reflect.*;
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

record Entry(long id, String account, String status) { }

interface EntryRepository {                         // no implementation anywhere
    List<Entry> findByAccount(String account);
    List<Entry> findByAccountAndStatus(String account, String status);
    long countByStatus(String status);
    boolean existsByAccount(String account);
}

/** PartTree: subject (find/count/exists) + predicate parts split on "And". */
record PartTree(String subject, List<String> properties) {
    static PartTree parse(String methodName) {
        int by = methodName.indexOf("By");
        String subject = methodName.substring(0, by);
        List<String> props = Arrays.stream(methodName.substring(by + 2).split("And"))
            .map(p -> Character.toLowerCase(p.charAt(0)) + p.substring(1)).toList();   // Account -> account
        return new PartTree(subject, props);
    }
    Predicate<Entry> predicate(Object[] args) {
        return e -> IntStream.range(0, properties.size())
            .allMatch(i -> Objects.equals(read(e, properties.get(i)), args[i]));
    }
    private static Object read(Entry e, String property) {
        try { return Entry.class.getMethod(property).invoke(e); }      // record accessor = "column"
        catch (ReflectiveOperationException ex) { throw new IllegalStateException("No property " + property, ex); }
    }
}

/** RepositoryFactorySupport.getRepository: proxy + a query-executing interceptor. */
class RepositoryFactory {
    @SuppressWarnings("unchecked")
    static <R> R getRepository(Class<R> repositoryInterface, List<Entry> table) {
        return (R) Proxy.newProxyInstance(repositoryInterface.getClassLoader(), new Class<?>[]{repositoryInterface},
            (proxy, method, args) -> {
                if (method.getDeclaringClass() == Object.class) return "EntryRepository proxy";   // toString etc.
                PartTree tree = PartTree.parse(method.getName());                                 // validated at startup in Spring
                Stream<Entry> rows = table.stream().filter(tree.predicate(args));
                return switch (tree.subject()) {
                    case "find"   -> rows.toList();
                    case "count"  -> rows.count();
                    case "exists" -> rows.findAny().isPresent();
                    default       -> throw new UnsupportedOperationException(tree.subject());
                };
            });
    }
}

class Demo {
    public static void main(String[] args) {
        List<Entry> table = List.of(new Entry(1, "acc1", "POSTED"), new Entry(2, "acc1", "PENDING"), new Entry(3, "acc2", "POSTED"));
        EntryRepository repo = RepositoryFactory.getRepository(EntryRepository.class, table);
        System.out.println(repo.findByAccountAndStatus("acc1", "POSTED"));   // [Entry[id=1, ...]]
        System.out.println(repo.countByStatus("POSTED"));                    // 2
        System.out.println(repo.existsByAccount("acc3"));                    // false
        System.out.println(repo);                                            // Object methods short-circuited
    }
}
```

The real thing, with the shapes that matter:

```java
// snippet
interface LedgerEntryRepository extends JpaRepository<LedgerEntry, Long>, LedgerEntryRepositoryCustom {

    List<LedgerEntry> findTop50ByAccountIdAndStatusOrderByCreatedAtDesc(String accountId, Status status);

    Optional<LedgerEntry> findByIdempotencyKey(String key);

    @EntityGraph(attributePaths = "lines")                                   // fetch the collection in the same query
    Optional<LedgerEntry> findWithLinesById(Long id);

    @Query("select e from LedgerEntry e where e.accountId = :accountId and e.createdAt >= :since")
    Slice<LedgerEntry> recent(String accountId, Instant since, Pageable pageable);   // no count query

    interface BalanceView { String getAccountId(); long getBalancePaise(); }     // closed projection: two columns
    @Query("select e.accountId as accountId, sum(e.amountPaise) as balancePaise from LedgerEntry e group by e.accountId")
    List<BalanceView> balances();

    record EntrySummary(Long id, long amountPaise, Status status) { }               // record projection
    List<EntrySummary> findByAccountId(String accountId, Sort sort);

    @Modifying(clearAutomatically = true, flushAutomatically = true)
    @Query("update LedgerEntry e set e.status = 'EXPIRED' where e.status = 'PENDING' and e.createdAt < :cutoff")
    int expirePending(Instant cutoff);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select a from Account a where a.id = :id")
    Account lockAccount(String id);                                                 // SELECT ... FOR UPDATE
}

@Service
class PostingService {
    @Transactional                                                                  // one boundary for all of it
    public LedgerEntry post(PostingRequest req) {
        Account acc = repo.lockAccount(req.accountId());                            // serialise per account
        LedgerEntry e = new LedgerEntry(acc, req.amountPaise(), req.idempotencyKey());
        acc.apply(e);                                                               // dirty checking writes the balance
        return entries.save(e);                                                     // persist (id null) -> INSERT at flush
    }
    @Transactional(readOnly = true)
    public List<EntrySummary> statement(String accountId) {
        return entries.findByAccountId(accountId, Sort.by("createdAt").descending());
    }
}
```

## Configuration

```yaml
spring:
  jpa:
    open-in-view: false
    properties:
      hibernate:
        jdbc.batch_size: 50              # batch INSERT/UPDATE (needs SEQUENCE ids, not IDENTITY)
        order_inserts: true
        order_updates: true
        default_batch_fetch_size: 50
  data:
    jpa:
      repositories:
        bootstrap-mode: deferred         # build repository proxies in the background during startup
  datasource:
    hikari:
      maximum-pool-size: 10
```

## What changed in Spring 6 → 7

- **Spring Data 3.0 (Boot 3.0):** Jakarta Persistence 3.1, Hibernate 6 (new SQM query engine, `DISTINCT` no longer needed for `JOIN FETCH` de-duplication), `ListCrudRepository`/`ListPagingAndSortingRepository`, Java 17 baseline.
- **Spring Data 3.1:** `Window`/`ScrollPosition` keyset scrolling; **3.2:** `Limit` parameter, JPQL via JSqlParser for better native/sort handling; **3.3–3.5:** value expressions in `@Query`, `@NativeQuery`, Hibernate 6.6.
- **Spring Data 4.0 (Boot 4.0, Framework 7):** Jakarta Persistence 3.2 and Hibernate 7 (`EntityManager.runInTransaction`/`callInTransaction`, typed `find` with `FindOption`s such as lock mode and timeout, records as embeddables); **AOT repositories** — derived and declared queries are pre-generated into source at build time so startup skips reflection-based parsing and native images get real code; JSpecify `@Nullable` on repository APIs ([[Null Safety with JSpecify]]); deprecated `PageRequest`-era helpers removed. Repository bean names and proxy mechanics are unchanged, so migration pain is in Hibernate 7 behaviour, not Spring Data.

## Pitfalls

> [!warning] Common mistakes
> - **`save` on a detached entity to "update a field".** One SELECT + a full-row UPDATE through `merge`, and the passed-in object is still detached. Load, mutate, let flush write.
> - **`Page` for infinite scroll.** The count query is the expensive one on large tables; `Slice` or keyset `Window`.
> - **Open projection by accident.** One `@Value` method turns a two-column query into full entity loads.
> - **`@Modifying` without `clearAutomatically`.** The entity you loaded before the bulk update still shows the old status in the same transaction.
> - **`IDENTITY` ids with `jdbc.batch_size`.** Hibernate must execute each INSERT immediately to learn the id; batching silently does nothing. Use `SEQUENCE` with `allocationSize`.
> - **`deleteBy…` derived methods.** They load the entities and delete one by one (so lifecycle callbacks fire); for bulk use `@Modifying @Query("delete …")` or `deleteAllInBatch`.
> - **`Stream` results outside a transaction.** The cursor closes immediately; wrap in `@Transactional(readOnly = true)` and `try-with-resources`.
> - **Repository method called in a loop.** Each call is its own transaction and its own connection checkout from Hikari when the caller is not transactional ([[HikariCP & Connection Pools]]).

## How it shows up at work

The ledger's posting path is the canonical shape: lock the account row (`@Lock(PESSIMISTIC_WRITE)`), create the entry, mutate the balance on the managed `Account`, `save` the new entry — all inside one `@Transactional` service method so the lock, the INSERT and the balance UPDATE commit together. Its statement endpoint should be a record projection with `Slice`/keyset scrolling instead of `findAll` + mapping — the count query on the entries table is the query that shows up first in Datadog. The inventory manager's nightly "expire reservations" job is a `@Modifying` bulk update with `clearAutomatically` so the same job's later reads are not stale. In the customer service, `findByPan` must never exist as a plain derived query on raw PAN if PANs are stored hashed/masked — the repository method name documents the lookup key, which is why the interviewer may ask "what column does that hit and is it indexed". And the `isNew` rule explains a real bug class: a DTO-mapped entity with a client-supplied id makes `save` do `merge` (SELECT + UPDATE/INSERT) instead of `persist`.

## Interview questions

1. **How does Spring Data implement an interface with no code?** A JDK proxy from `JpaRepositoryFactoryBean`; CRUD methods go to `SimpleJpaRepository`, query methods to a `PartTree` or `@Query` executor, `Impl` fragments to your class.
2. **`save` — persist or merge?** `isNew()` (version null, else id null) decides; `merge` loads the row and returns a managed copy, the argument stays detached.
3. **Why is `SimpleJpaRepository` `@Transactional(readOnly = true)`?** So every repository call has a transaction (needed for the `EntityManager`), and reads skip dirty checking/flush; write methods override with `readOnly = false`.
4. **`Page` vs `Slice`?** `Page` adds a count query; `Slice` fetches `size + 1` rows to know `hasNext`.
5. **Closed vs open projection?** Closed interface projections select columns only; a `@Value` SpEL method makes it open and loads the entity. Records are constructor-expression projections.
6. **What does `@Modifying` do and what are its flags?** Marks a `@Query` as `executeUpdate`; `clearAutomatically` clears the persistence context after, `flushAutomatically` flushes before.
7. **How do you avoid N+1 at the repository level?** `@EntityGraph`, `JOIN FETCH` in `@Query`, batch fetch size, or projections ([[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]).
8. **`findById` vs `getReferenceById`?** Query now vs lazy proxy (no query until a non-id property is touched); the reference throws `EntityNotFoundException` late.
9. **What are AOT repositories in Spring Data 4?** Build-time generated implementations of query methods, replacing runtime parsing; faster startup and native-image friendly.

## Related

### Prerequisites
- [[@Transactional Internals]] · [[Spring AOP & Proxies]] · [[Reflection & Annotations]] — JDK proxies

### Builds on this
- [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]] — what goes wrong after the repository returns
- [[Transaction Propagation & Isolation]] · [[HikariCP & Connection Pools]]
- [[Testing Spring Applications]] — `@DataJpaTest` with Testcontainers

### Questions it answers
- [[Spring Interview Questions]] · [[Coding Exercises — Java & Spring]]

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
- [ ] Which ledger entities use `IDENTITY` ids, and is `jdbc.batch_size` therefore a no-op for them?
- [ ] Do any service methods call `save` on entities they loaded in the same transaction (harmless) or on detached DTO-mapped ones (SELECT + UPDATE)?
