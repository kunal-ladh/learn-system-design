---
title: Virtual Threads in Spring Boot
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [spring.threads.virtual.enabled, Loom in Spring Boot, Virtual thread executor]
summary: "spring.threads.virtual.enabled=true (Boot 3.2+, still opt-in in Boot 4) swaps Tomcat's worker pool, the applicationTaskExecutor behind @Async, the @Scheduled scheduler and the Kafka/RabbitMQ listener containers to virtual-thread-per-task executors, lifting the 200-worker concurrency ceiling for blocking I/O — which then exposes every downstream pool (HikariCP, Redis, HTTP clients) as the new limit, plus pinning on synchronized before Java 24 and ThreadLocal-heavy code."
related: ["[[Virtual Threads]]", "[[Embedded Servers & Thread Pools]]", "[[HikariCP & Connection Pools]]", "[[Scheduling & @Async]]", "[[Spring Kafka Essentials]]", "[[Java 21]]"]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Virtual Threads in Spring Boot

> [!abstract] In one sentence
> One property makes Boot run each request, each `@Async` task, each scheduled job and each Kafka listener on a virtual thread, which removes the *thread* ceiling on concurrency and does nothing to the *connection* ceilings underneath it — so the migration is "flip the flag, then size the pools for the concurrency you just unlocked, then find the `synchronized` blocks".

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You enable virtual threads on the ledger API. Load test: throughput goes *up* from 100 to 400 req/s, then at 500 req/s requests start failing with `SQLTransientConnectionException: ... request timed out after 30000ms`. What happened, and why did it not happen before the flag?

## Definition

Virtual threads ([[Virtual Threads]], final in [[Java 21]]) are JVM-managed threads that mount on a small pool of carrier (platform) threads and unmount when they block on I/O, `sleep`, locks (`ReentrantLock`, `Semaphore`) or `Thread.join`. Spring Boot 3.2 added `spring.threads.virtual.enabled`. When it is `true` (and the JVM is 21+), Boot:

- gives Tomcat (and Jetty) a `VirtualThreadExecutor` instead of the worker pool — `server.tomcat.threads.max` no longer bounds concurrency;
- replaces the `applicationTaskExecutor` bean (`ThreadPoolTaskExecutor`) with a `SimpleAsyncTaskExecutor` set to virtual threads — this is what `@Async` and Spring MVC async handling use ([[Scheduling & @Async]]);
- makes the `@Scheduled` `TaskScheduler` a `SimpleAsyncTaskScheduler` on virtual threads;
- configures Spring Kafka, RabbitMQ and Pulsar listener containers to run their consumer/listener threads on virtual threads (`spring.kafka.listener` containers get a virtual-thread `listenerTaskExecutor`);
- in Boot 4.0, auto-configured JDK `HttpClient`-based clients also use virtual threads.

In Boot 4.x this is **still opt-in**. Kunal's `spring-boot-101` note said virtual threads were the Boot 4 default; that is wrong — the property default is `false` in 4.0 and 4.1.

## Problem solved

[[Embedded Servers & Thread Pools]] shows the ceiling: 200 workers × mean latency. Reactive (WebFlux) lifts it by never blocking, at the cost of rewriting every layer in a non-blocking style and losing stack traces and `ThreadLocal`. Virtual threads keep the blocking style — `restClient.get().retrieve().body(...)`, `jdbcTemplate.query(...)`, `kafkaTemplate.send(...).get()` — and let the JVM park the virtual thread instead of an OS thread. For I/O-bound services (every Niyo service), that is the throughput of reactive with the code of MVC.

## How it works

```mermaid
flowchart TD
    r["Request accepted by Tomcat poller"] --> v["new virtual thread per request"]
    v --> m["mounted on carrier<br/>ForkJoinPool, ~#cores"]
    m --> b{"blocking call?"}
    b -->|"socket read, lock, sleep"| u["unmount: carrier freed,<br/>continuation stored on heap"]
    u --> w["I/O completes"] --> m
    b -->|"synchronized (pre Java 24)<br/>or native frame"| p["PINNED: carrier blocked"]
    b -->|"CPU work"| m
    m --> done["response written,<br/>virtual thread ends"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Virtual Threads in Spring Boot — How it works.excalidraw]]
> [[Virtual Threads in Spring Boot — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

What stays bounded:

| Resource | Before | After the flag |
|---|---|---|
| Tomcat concurrency | 200 workers | unbounded (connections: `max-connections` 8192) |
| HikariCP connections | 10 by default | still 10 — now the first pool to exhaust |
| Redis/Lettuce | shared connection, pipelined | unchanged |
| HTTP client connections | per-client pool | per-client pool; JDK `HttpClient` has none by default |
| Kafka listener concurrency | `concurrency` × containers | same count, just virtual threads |
| CPU | cores | cores — virtual threads do nothing for CPU-bound work |

Carrier pool size defaults to the number of cores (`jdk.virtualThreadScheduler.parallelism`), with a few extra carriers compensating for pinned ones (`maxPoolSize`, default 256).

**Pinning.** A virtual thread that blocks *inside* a `synchronized` block or method (Java 21–23), or inside a native call, cannot unmount; its carrier is blocked. JDK 24 (JEP 491) removed the `synchronized` limitation; on 21 you find pinning with `-Djdk.tracePinnedThreads=full` or JFR `jdk.VirtualThreadPinned` events and fix it with `ReentrantLock`. Common offenders on 21: older JDBC drivers, OkHttp 4 internals, `Object.wait`-based pools.

**ThreadLocal.** Works, but a `ThreadLocal` with a large value × a million virtual threads is a memory problem, and `InheritableThreadLocal` is copied per thread. MDC and `SecurityContextHolder` are fine per request; `ScopedValue` (Java 25 final) is the long-term replacement ([[Structured Concurrency & Scoped Values]]).

## Code

```java
// snippet — opt-in and the executors Boot gives you
// application.yml: spring.threads.virtual.enabled: true

@Service
class SettlementService {
    private final TaskExecutor executor;                     // the auto-configured applicationTaskExecutor
    SettlementService(TaskExecutor executor) { this.executor = executor; }

    @Async                                                   // runs on a virtual thread when the flag is on
    public CompletableFuture<Void> settleAsync(String id) { return CompletableFuture.completedFuture(null); }
}

// Replacing synchronized on the path that blocks
class RateCache {
    private final ReentrantLock lock = new ReentrantLock();
    private volatile Rates rates;
    Rates refresh() {
        lock.lock();
        try { rates = client.fetch(); return rates; }        // virtual thread unmounts while waiting on the socket
        finally { lock.unlock(); }
    }
}
```

The pure-Java demo shows the ceiling moving: 10,000 concurrent 100 ms blocks finish in about a tenth of a second on virtual threads, where a 200-thread pool needs 5 seconds.

```java
import java.util.concurrent.*;
import java.util.stream.*;

class VirtualVsPool {
    static long run(ExecutorService ex, int tasks) throws Exception {
        long t0 = System.nanoTime();
        var futures = IntStream.range(0, tasks).mapToObj(i -> ex.submit(() -> {
            Thread.sleep(100);                                  // stands in for a blocking I/O call
            return i;
        })).toList();
        for (var f : futures) f.get();
        ex.shutdown();
        return (System.nanoTime() - t0) / 1_000_000;
    }

    public static void main(String[] args) throws Exception {
        int tasks = 2_000;
        System.out.println("fixed pool of 200: ~" + run(Executors.newFixedThreadPool(200), tasks) + " ms");   // ~1000 ms
        System.out.println("virtual per task : ~" + run(Executors.newVirtualThreadPerTaskExecutor(), tasks) + " ms"); // ~100 ms
    }
}
```

**Time** pool: O(tasks × W / threads) · virtual: O(W) wall · **Space** O(tasks) continuations on heap

## Configuration

```yaml
spring:
  threads:
    virtual:
      enabled: true
  datasource:
    hikari:
      maximum-pool-size: 20          # sized for the database, not for the request count
      connection-timeout: 2000       # fail fast instead of 30 s queues under overload
  kafka:
    listener:
      concurrency: 6                 # still = partitions you want in parallel
server:
  tomcat:
    max-connections: 10000           # the new effective ceiling; threads.max is ignored
```

```text
# JVM flags for finding pinning on Java 21–23
-Djdk.tracePinnedThreads=full
-XX:StartFlightRecording=filename=vt.jfr,settings=profile    # look at jdk.VirtualThreadPinned
```

A concurrency limiter in front of each downstream (Resilience4j `Bulkhead`, Framework 7's `@ConcurrencyLimit` — [[Resilience — @Retryable & @ConcurrencyLimit]]) is the replacement for the admission control Tomcat's pool used to give you for free.

## Pitfalls

> [!warning] Common mistakes
> - **Expecting Boot 4 to turn virtual threads on.** It does not; `spring.threads.virtual.enabled` defaults to `false`. Check `/actuator/env` after upgrading before trusting any load test.
> - **Pool exhaustion replaces thread exhaustion.** With the ceiling gone, a traffic spike drives 5,000 virtual threads into a 10-connection Hikari pool; each waits `connection-timeout` (30 s default) and then fails. Lower the timeout, size the pool for the database ([[HikariCP & Connection Pools]]), and add a bulkhead.
> - **`synchronized` around I/O on Java 21–23** pins carriers; enough pinned carriers and the whole service stalls with low CPU. Upgrade to Java 24+/25 LTS or switch to `ReentrantLock`.
> - **Custom `ThreadPoolTaskExecutor` beans** override Boot's virtual-thread executor; `@Async("myPool")` keeps using platform threads. Decide deliberately.
> - **CPU-bound endpoints** gain nothing and can regress slightly; virtual threads are for waiting, not computing.
> - **Thread dumps change shape**: `jcmd <pid> Thread.dump_to_file -format=json` includes virtual threads; `jstack` does not. Update the runbook.
> - **Kafka `max.poll.interval.ms` still applies**: a listener on a virtual thread that waits on an exhausted pool still misses the poll deadline and triggers a rebalance ([[Kafka Consumers & Consumer Groups]]).

## How it shows up at work

Your Boot 4 migration guide for agent onboarding planned "virtual threads by default, delete `AsyncConfiguration`, remove `@Async`". Corrected plan: keep `@Async` where you want fire-and-forget semantics (it still returns immediately; the executor underneath becomes virtual), delete the `ThreadPoolTaskExecutor` bean so Boot's virtual executor is used, keep an `MDC`-propagating `TaskDecorator` only if you are on Boot 4.0 (4.1 propagates context automatically — [[Spring Boot 4.1 — What Changed]]), replace OkHttp/Retrofit with `RestClient` because OkHttp 4 pins on Java 21, and size the Mongo pool (`maxSize`, `maxWaitTime`) before the flag goes to prod. Run the load test twice: once to find the new throughput, once to find which pool exhausts first.

## What changed in Boot 4

- 4.0: auto-configured JDK `HttpClient`-backed `RestClient`/`WebClient` use virtual threads when the flag is on; otherwise unchanged from 3.2–3.5.
- 4.1: `@Async` context propagation (MDC, security, observation) without a custom `TaskDecorator`.
- Framework 7: `@ConcurrencyLimit` gives you the per-method bulkhead that virtual threads make necessary.

## Interview questions

1. **What does `spring.threads.virtual.enabled=true` change?** Tomcat/Jetty request threads, `applicationTaskExecutor` (`@Async`, MVC async), `TaskScheduler` (`@Scheduled`), Kafka/RabbitMQ/Pulsar listener containers, and (4.0+) JDK `HttpClient` clients — all to virtual threads.
2. **Is it on by default in Boot 4?** No, still opt-in; requires Java 21+.
3. **What is the first thing that breaks after enabling it?** The smallest downstream pool — typically HikariCP at 10 — because request concurrency is no longer capped at 200.
4. **What is pinning and how do you find it?** A virtual thread blocked inside `synchronized`/native code cannot unmount, blocking its carrier (Java 21–23). `-Djdk.tracePinnedThreads=full` or JFR `jdk.VirtualThreadPinned`; fixed by JEP 491 in Java 24.
5. **Virtual threads vs WebFlux?** Same scalability goal for I/O-bound work; virtual threads keep blocking code, stack traces and `ThreadLocal`; WebFlux needs a non-blocking stack end to end and gives backpressure.
6. **Does `@Async` still make sense?** Yes for fire-and-forget or parallel fan-out; its executor just becomes virtual.
7. **How do you cap concurrency now that Tomcat does not?** Bulkheads: Resilience4j, `@ConcurrencyLimit`, a `Semaphore` around the dependency, or load-balancer rate limits.
8. **Any effect on Kafka consumers?** Listener threads become virtual; partition parallelism and `max.poll.interval.ms` semantics are unchanged.

## Related
### Prerequisites
- [[Virtual Threads]]
- [[Embedded Servers & Thread Pools]]
- [[Executors & Thread Pools]]
### Builds on this
- [[HikariCP & Connection Pools]]
- [[Scheduling & @Async]]
- [[Performance Tuning a Spring Boot Service]]
- [[Resilience — @Retryable & @ConcurrencyLimit]]
### Questions this answers
- [[Spring Boot Internals Interview Questions]]
- [[Core Java Interview Questions]]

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
- [ ] Which of our dependencies still use `synchronized` around I/O on Java 21 (OkHttp 4, older Mongo driver)? Run with `-Djdk.tracePinnedThreads=full` under load.
- [ ] What Mongo pool `maxSize` and `maxWaitTime` would we set on agent onboarding once the flag is on?

Sources: https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes · https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.1-Release-Notes
