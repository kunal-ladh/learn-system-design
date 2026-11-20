---
title: HikariCP & Connection Pools
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [HikariCP, Connection pool, spring.datasource.hikari, Pool exhaustion]
summary: "HikariCP is Boot's default JDBC pool: a fixed-size bag of open connections (maximumPoolSize 10) that a request borrows for the span of one transaction and must give back, with connectionTimeout 30 s deciding how long a borrower waits, maxLifetime 30 min / idleTimeout 10 min deciding when a connection is retired — size it from the database's core count and the service's concurrency, not from thread count, or virtual threads will turn the pool into your new bottleneck."
related: ["[[Virtual Threads in Spring Boot]]", "[[Embedded Servers & Thread Pools]]", "[[@Transactional Internals]]", "[[Performance Tuning a Spring Boot Service]]", "[[Actuator, Health & Metrics]]", "[[Spring Boot 4.1 — What Changed]]"]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# HikariCP & Connection Pools

> [!abstract] In one sentence
> A connection pool keeps a small, fixed number of expensive TCP+auth sessions to the database open and lends them out one transaction at a time; HikariCP's defaults (10 connections, 30 s wait, retire after 30 min) are tuned for a database that is happiest with few connections, which means the pool — not Tomcat — is the first thing that runs out when concurrency rises.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your service runs 200 Tomcat threads and a Hikari pool of 10. Load rises until all 200 threads want a connection at once. What does a request see after exactly 30 seconds, and why is "set maximumPoolSize to 200" the wrong fix?

## Definition

HikariCP (`com.zaxxer.hikari`) is the pool that `spring-boot-starter-jdbc` and `spring-boot-starter-data-jpa` bring in, and the one `DataSourceAutoConfiguration` picks when it is on the classpath. A pool is a `DataSource` whose `getConnection()` returns a *proxy* wrapping a real connection from a bag; `close()` on the proxy returns the real connection to the bag instead of closing it. Spring's `DataSourceUtils` and `DataSourceTransactionManager` / `JpaTransactionManager` bind one connection to the current transaction (via `TransactionSynchronizationManager`) so that every repository call inside a `@Transactional` method reuses the same connection.

The defaults that matter, all configurable under `spring.datasource.hikari.*`:

| Property | Default | What it decides |
|---|---|---|
| `maximumPoolSize` | 10 | hard ceiling on connections (idle + in use) |
| `minimumIdle` | = `maximumPoolSize` | Hikari recommends leaving this equal: a fixed-size pool |
| `connectionTimeout` | 30 000 ms | how long `getConnection()` blocks before `SQLTransientConnectionException` |
| `idleTimeout` | 600 000 ms (10 min) | retire idle connections above `minimumIdle` (only meaningful if min < max) |
| `maxLifetime` | 1 800 000 ms (30 min) | retire any connection older than this, in use or not (after it is returned) |
| `keepaliveTime` | 0 (off) | ping idle connections so a firewall/NAT does not drop them silently |
| `validationTimeout` | 5 000 ms | max time for the aliveness check before lending |
| `leakDetectionThreshold` | 0 (off) | log a stack trace if a connection is out longer than this |

## Problem solved

Opening a Postgres connection costs a TCP handshake, TLS, authentication and a backend process fork — tens of milliseconds and real memory on the server. A pool pays that once. The second, less obvious problem is *protecting the database*: Postgres performance degrades once active connections exceed roughly the number of cores, because every connection is a process competing for the same CPUs and buffers. A small pool is a bulkhead that keeps the database in its efficient range and converts overload into queueing on the application side, where it is visible as `hikaricp.connections.pending`.

## How it works

1. `getConnection()` first tries to steal an idle connection from the `ConcurrentBag` (a lock-free structure with a thread-local fast path, which is why Hikari is faster than Tomcat JDBC or DBCP).
2. If none is idle and the pool is below `maximumPoolSize`, the housekeeper thread creates one (creation is asynchronous — the caller still waits on the bag).
3. If the pool is full, the caller waits up to `connectionTimeout`. On timeout it throws `SQLTransientConnectionException: HikariPool-1 - Connection is not available, request timed out after 30000ms`. Spring translates it to `CannotGetJdbcConnectionException` and the HTTP request fails with 500.
4. Before lending, if the connection has been idle longer than 500 ms, Hikari validates it (JDBC4 `isValid` or `connectionTestQuery`).
5. `close()` on the proxy returns it; the housekeeper later retires it when `maxLifetime` expires (with a small random jitter so the pool does not refresh all at once) or when idle past `idleTimeout`.

```mermaid
flowchart TD
    s1(["getConnection()"]) --> d1{"idle connection<br/>in bag?"}
    d1 -->|"yes"| v1{"idle > 500 ms?"}
    v1 -->|"yes"| v2["validate (isValid)"]
    v1 -->|"no"| lend["lend proxy to caller"]
    v2 -->|"ok"| lend
    v2 -->|"dead"| evict["evict, try again"]
    evict --> d1
    d1 -->|"no"| d2{"pool size <<br/>maximumPoolSize?"}
    d2 -->|"yes"| create["housekeeper opens<br/>a new connection"]
    create --> lend
    d2 -->|"no"| wait["wait up to<br/>connectionTimeout"]
    wait -->|"released in time"| lend
    wait -->|"30 s elapsed"| fail["SQLTransientConnectionException"]
    lend --> use["transaction runs"]
    use --> ret["close() returns to bag"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[HikariCP & Connection Pools — How it works.excalidraw]]
> [[HikariCP & Connection Pools — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**The sizing formula.** HikariCP's wiki gives `connections = (core_count × 2) + effective_spindle_count` for the *database* host, derived from PostgreSQL benchmarks. A 4-core RDS instance wants a total of about 10 connections across *all* pods. So the per-pod pool is `database budget ÷ replicas`, bounded below by the service's concurrency need. The second constraint is Little's law: with 50 ms average hold time and 400 queries/s you need `0.05 × 400 = 20` connections in use on average. If those two numbers disagree, you shrink hold time (faster queries, shorter transactions, no HTTP calls inside transactions), not the database budget.

**The virtual-thread trap.** With `spring.threads.virtual.enabled=true` Tomcat's 200-thread ceiling disappears, so under a spike 2 000 requests can be in flight. Nothing changed in the pool: 10 connections, 1 990 waiters, each blocking for 30 s, then failing — and because waiting virtual threads cost almost nothing, the queue grows instead of back-pressuring. The fix is a bulkhead in front of the pool (`@ConcurrencyLimit` from Framework 7, or a semaphore around the data layer), a shorter `connectionTimeout` (2–5 s, so overload fails fast) and the pool sized for the database, as above.

## Code

Spring's part is configuration, not code. The pure-Java model below shows the three behaviours worth being able to reproduce on a whiteboard: bounded size, timed wait, and a leak detector that fires when a borrower forgets to return.

```java
import java.util.*;
import java.util.concurrent.*;

class PooledConnection {
    final int id;
    PooledConnection(int id) { this.id = id; }
}

class TinyPool {
    private final BlockingQueue<PooledConnection> idle = new LinkedBlockingQueue<>();
    private final Map<PooledConnection, Long> borrowedAt = new ConcurrentHashMap<>();
    private final long connectionTimeoutMs;
    private final long leakThresholdMs;

    TinyPool(int maximumPoolSize, long connectionTimeoutMs, long leakThresholdMs) {
        for (int i = 0; i < maximumPoolSize; i++) idle.add(new PooledConnection(i)); // fixed size
        this.connectionTimeoutMs = connectionTimeoutMs;
        this.leakThresholdMs = leakThresholdMs;
    }

    PooledConnection getConnection() throws InterruptedException, TimeoutException {
        PooledConnection c = idle.poll(connectionTimeoutMs, TimeUnit.MILLISECONDS);
        if (c == null) throw new TimeoutException("Connection is not available, request timed out");
        borrowedAt.put(c, System.currentTimeMillis());
        return c;
    }

    void close(PooledConnection c) {           // what the proxy's close() really does
        borrowedAt.remove(c);
        idle.add(c);
    }

    List<Integer> leaks() {                    // the housekeeper's leak detection pass
        long now = System.currentTimeMillis();
        List<Integer> out = new ArrayList<>();
        for (Map.Entry<PooledConnection, Long> e : borrowedAt.entrySet())
            if (now - e.getValue() > leakThresholdMs) out.add(e.getKey().id);
        return out;
    }

    public static void main(String[] args) throws Exception {
        TinyPool pool = new TinyPool(2, 100, 50);
        PooledConnection a = pool.getConnection();
        PooledConnection b = pool.getConnection();
        try { pool.getConnection(); } catch (TimeoutException ex) { System.out.println("third borrower: " + ex.getMessage()); }
        Thread.sleep(60);
        System.out.println("leaks: " + pool.leaks());   // [0, 1] — nobody returned a or b
        pool.close(a); pool.close(b);
    }
}
```

**Time** O(1) borrow/return · **Space** O(maximumPoolSize)

```java
// snippet — transaction boundaries decide hold time; keep remote calls outside them
@Service
public class LedgerService {
    private final PostingRepository postings;
    private final RestClient riskClient;

    public void post(PostingRequest req) {
        RiskVerdict verdict = riskClient.get().uri("/risk/{id}", req.accountId()).retrieve().body(RiskVerdict.class);
        applyPosting(req, verdict);               // transaction starts here, after the HTTP call
    }

    @Transactional
    void applyPosting(PostingRequest req, RiskVerdict verdict) {   // self-invocation! see the pitfall below
        postings.save(Posting.from(req, verdict));
    }
}
```

## Configuration

```yaml
spring:
  datasource:
    url: jdbc:postgresql://ledger-db:5432/ledger
    hikari:
      pool-name: ledger-pool
      maximum-pool-size: 8          # 4-core RDS, 4 pods -> ~10 total, leave headroom for migrations
      minimum-idle: 8               # fixed-size pool, as Hikari recommends
      connection-timeout: 3000      # fail fast under overload instead of holding Tomcat threads 30 s
      max-lifetime: 1500000         # 25 min: must be shorter than the DB/proxy idle kill (RDS Proxy, PgBouncer)
      keepalive-time: 300000        # 5 min pings so NAT/firewalls do not drop idle sockets
      leak-detection-threshold: 20000
      data-source-properties:
        socketTimeout: 30           # pgjdbc seconds: a hung query cannot hold a connection forever
    connection-fetch: lazy          # Boot 4.1: wrap in LazyConnectionDataSourceProxy
management:
  endpoints:
    web:
      exposure:
        include: health,metrics,prometheus
```

`spring.datasource.connection-fetch=lazy` (Boot 4.1) wraps the pool in Spring's `LazyConnectionDataSourceProxy`: a `@Transactional` method that never touches the database (cache hit, early validation failure) never borrows a connection, and the pool is held for the SQL, not for the whole method. Before 4.1 you declared the proxy bean yourself.

Metrics Boot registers automatically (Micrometer `hikaricp.*`): `connections.active`, `connections.idle`, `connections.pending` (waiters — the one to alert on), `connections.timeout` (counter of failed acquisitions), `connections.acquire` (timer), `connections.usage` (hold time — this is what the Little's-law estimate needs), `connections.creation`.

## Pitfalls

> [!warning] Common mistakes
> - **Sizing the pool to Tomcat threads.** 200 connections per pod × 6 pods = 1 200 backend processes on a 4-core database. Throughput *drops*. Size for the database and let the application queue.
> - **HTTP calls inside `@Transactional`.** A 10 s downstream timeout becomes a 10 s connection hold; with 8 connections that is 0.8 requests/s before the pool is dry. Move remote calls out, or use lazy connection fetch so the hold starts at the first SQL.
> - **`maxLifetime` longer than the infrastructure's idle timeout.** RDS Proxy, PgBouncer, AWS NAT (350 s idle) and some firewalls kill silent sockets; the next borrow then fails with `connection reset`. Keep `maxLifetime` a few minutes under the shortest infra timeout and turn on `keepaliveTime`.
> - **Connection leaks under exceptions.** Manual `DataSource.getConnection()` without try-with-resources leaks on exception; the pool fills with permanently borrowed connections and every request times out 30 s later. `leakDetectionThreshold` finds the stack trace.
> - **Health check that borrows a connection.** `DataSourceHealthIndicator` runs `isValid` (or a query) on a pooled connection; during exhaustion the readiness probe fails too, Kubernetes pulls the pod, and the remaining pods get more load ([[Graceful Shutdown & Kubernetes Probes]]).
> - **Self-invocation around `@Transactional`.** The snippet above calls `applyPosting` on `this`, bypassing the proxy — no transaction, no bound connection, and each repository call borrows and returns its own ([[@Transactional Internals]]).

## How it shows up at work

The ledger service is the textbook case: Postgres on RDS, four pods, HikariCP sized to 10 by default, and the first migration-related incident was not the migration — it was a slow partner call made inside a transactional method that turned a 2 s partner degradation into `connections.pending` climbing to 150 and `Connection is not available` across the fleet. The Datadog dashboard you want on every JDBC service is three lines: `hikaricp.connections.active` against `max`, `hikaricp.connections.pending`, and p99 of `hikaricp.connections.usage`. When `pending` rises while `usage` rises, the queries got slow; when `pending` rises while `usage` is flat, you are under-provisioned or leaking. Kafka listeners share the same pool as HTTP traffic, so a consumer catching up on a backlog after a rebalance competes with API requests — the inventory manager caps listener `concurrency` for exactly that reason.

## What changed in Boot 4

- Boot 4.0: HikariCP remains the default; the JDBC auto-configuration moved to the `spring-boot-jdbc` module (`org.springframework.boot.jdbc.autoconfigure.DataSourceAutoConfiguration`), so `exclude =` references and `spring.datasource.*` docs paths changed, not the properties.
- Boot 4.1: `spring.datasource.connection-fetch=lazy` auto-configures `LazyConnectionDataSourceProxy`.
- Nothing in Boot turns virtual threads on for you; if you do ([[Virtual Threads in Spring Boot]]), revisit `connectionTimeout` and add a bulkhead the same day.

## Interview questions

1. **What are HikariCP's defaults and which one bites first?** `maximumPoolSize` 10, `connectionTimeout` 30 s, `idleTimeout` 10 min, `maxLifetime` 30 min. The 30 s timeout bites first: under overload every request holds a Tomcat thread for 30 s before failing, which turns a database slowdown into total unavailability.
2. **How do you size the pool?** From the database: `cores × 2 + spindles` total, divided across pods; then verify with Little's law (`throughput × hold time`) and shrink hold time rather than grow the pool.
3. **Why is a bigger pool often slower?** Each Postgres connection is a backend process; past the core count they contend for CPU, locks and buffer cache, so latency rises and throughput falls.
4. **What happens to the pool when you enable virtual threads?** The request concurrency ceiling moves from 200 to "whatever arrives"; the pool stays at 10, so waiters pile up. You need a bulkhead and fail-fast timeouts, not a bigger pool.
5. **Why should `maxLifetime` be shorter than the database's idle timeout?** So Hikari retires the connection before a proxy or firewall silently drops it; otherwise the next borrower gets a dead socket and a `connection reset`.
6. **What is a connection leak and how do you find one?** A borrowed connection never returned (missing `close()` on an exception path). `leakDetectionThreshold` logs the borrowing stack trace after N ms.
7. **Where does the transaction's connection live between repository calls?** Bound to the thread in `TransactionSynchronizationManager`; `DataSourceUtils.getConnection` returns the bound one, so one transaction = one connection.
8. **What does `spring.datasource.connection-fetch=lazy` change?** The connection is borrowed at the first JDBC statement rather than at transaction start, so transactional methods that do non-DB work first (or hit a cache) hold the pool for less time.

## Related
### Prerequisites
- [[@Transactional Internals]]
- [[Embedded Servers & Thread Pools]]
### Builds on this
- [[Virtual Threads in Spring Boot]]
- [[Performance Tuning a Spring Boot Service]]
- [[Graceful Shutdown & Kubernetes Probes]]
- [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]
### Questions this answers
- [[Spring Boot Internals Interview Questions]]
- [[Spring Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard
- [ ] I can name when NOT to use it
- [ ] I have debugged or configured this in a real service
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What is the ledger RDS instance's core count, and what does `max_connections` sum to across all pods and the migration job today?
- [ ] Does the OSIV filter (`spring.jpa.open-in-view`, default true) hold a connection for the whole request on the ledger service? Check the hold-time histogram against request latency.
