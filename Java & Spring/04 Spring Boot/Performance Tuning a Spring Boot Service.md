---
title: Performance Tuning a Spring Boot Service
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Spring Boot performance, Tuning Tomcat and Hikari, Startup time, CDS and AOT in Spring Boot]
summary: "Tuning a Boot service is finding which of four limits binds first — CPU (GC, JSON, JIT warm-up), the Tomcat worker pool, a downstream pool (Hikari, Mongo, HTTP client) or a downstream latency — using Micrometer's tomcat.threads.busy, hikaricp.connections.pending, http.client.requests and jvm.gc.pause, then moving that limit with the smallest change: timeouts first, then pool sizes, then virtual threads, then CDS/AOT for startup and MaxRAMPercentage/GC choice for memory in Kubernetes."
related: ["[[Embedded Servers & Thread Pools]]", "[[HikariCP & Connection Pools]]", "[[Virtual Threads in Spring Boot]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[JVM Flags & Tuning]]", "[[Memory Leaks & Profiling]]", "[[Observability — Micrometer & OpenTelemetry]]", "[[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]"]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Performance Tuning a Spring Boot Service

> [!abstract] In one sentence
> Performance work on a Boot service is a diagnosis before it is a configuration change: the metrics tell you which of CPU, worker threads, a pool or a dependency is saturated, and each has a different first fix — almost never "more threads".

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> p99 latency is 30 s, CPU is 15 %, `tomcat.threads.busy` is 200 and `hikaricp.connections.active` is 2. Which limit is binding, and why would raising `server.tomcat.threads.max` to 800 make the incident worse?

## Definition

A request on a Boot service passes through a fixed set of capacity-limited stages: the accept queue and worker pool ([[Embedded Servers & Thread Pools]]), JSON parsing (CPU), service logic, a data pool ([[HikariCP & Connection Pools]]) or an HTTP client pool, and the dependency itself. Throughput is bounded by the slowest stage (Little's law: `concurrency = throughput × latency` at every stage), and latency explodes when any stage's concurrency hits its cap. Tuning is the discipline of measuring each stage's utilisation and relieving the binding one.

| Symptom | Metric | Binding limit | First fix |
|---|---|---|---|
| p99 up, CPU low, `tomcat.threads.busy` at max | `tomcat.threads.busy`, `http.client.requests` max | worker pool blocked on a downstream | per-client timeouts, then bulkhead, then virtual threads |
| p99 up, `hikaricp.connections.pending` > 0 | `hikaricp.connections.*` | data pool | shorten transactions, lazy fetch, `connectionTimeout` 2–5 s |
| CPU ~100 %, `jvm.gc.pause` high | `jvm.gc.pause`, `jvm.memory.used` | heap too small / allocation rate | heap via `MaxRAMPercentage`, fewer allocations (N+1, DTO copies), G1 → ZGC for pause |
| CPU ~100 %, GC fine | `process.cpu.usage`, profiler | code (JSON, regex, reflection, logging) | profile with JFR/async-profiler; fix the top frame |
| First minutes slow after deploy | `jvm.compilation.time` | JIT warm-up, CDS absent | CDS archive / AOT cache, readiness delay, lower initial traffic |
| OOMKilled by Kubernetes | container memory vs `jvm.memory.max` | heap + metaspace + threads + direct > limit | `MaxRAMPercentage` ≤ 75, cap threads, `MaxDirectMemorySize` |

## Problem solved

The prediction is the inventory manager incident: worker threads blocked on a 10 s partner call, so the pool is the limit; CPU idle because nothing is computing. More threads let *more* requests wait on the same slow dependency, raising its load and your memory (1 MB stack each), and starving health probes — the queue is the symptom, the timeout is the cause.

## How it works

```mermaid
flowchart TD
    s(["p99 up"]) --> c{"CPU near 100%?"}
    c -->|"yes"| g{"GC pause high?"}
    g -->|"yes"| heap["heap / allocation:<br/>MaxRAMPercentage, N+1, ZGC"]
    g -->|"no"| prof["profile: JFR / async-profiler"]
    c -->|"no"| t{"tomcat.threads.busy<br/>at max?"}
    t -->|"yes"| d{"hikari pending > 0?"}
    d -->|"yes"| pool["pool bound: shorten tx,<br/>lazy fetch, size for DB"]
    d -->|"no"| down["downstream bound:<br/>timeouts, bulkhead,<br/>then virtual threads"]
    t -->|"no"| ext["not this service:<br/>client, ingress, DNS"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Performance Tuning a Spring Boot Service — How it works.excalidraw]]
> [[Performance Tuning a Spring Boot Service — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Order of changes, cheapest first.**

1. **Timeouts** on every outbound client (`RestClient` 3 s connect / 5–10 s read; Mongo `maxWaitTime`; Kafka `delivery.timeout.ms`). A dependency that is down should cost you milliseconds, not the worker pool.
2. **Bulkheads**: `@ConcurrencyLimit` (Framework 7) or a semaphore per dependency, so one slow partner cannot hold all 200 workers.
3. **Pool sizing** from the dependency's capacity ([[HikariCP & Connection Pools]]), not from thread count.
4. **Virtual threads** (`spring.threads.virtual.enabled=true`) once 1–3 are done, to lift the worker ceiling for I/O-bound services ([[Virtual Threads in Spring Boot]]).
5. **Data access**: N+1 queries, `open-in-view=false`, `@Transactional(readOnly = true)`, projections instead of entities, batch fetch size, indexes ([[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]).
6. **JVM in the container**: `-XX:MaxRAMPercentage=75`, `-XX:+UseG1GC` (default) or ZGC for latency with headroom, `-XX:+ExitOnOutOfMemoryError`, thread stacks `-Xss512k` if many platform threads ([[JVM Flags & Tuning]], [[Garbage Collection — G1, ZGC, Shenandoah]]).
7. **Startup**: CDS — Boot 3.3+ `java -Djarmode=tools -jar app.jar extract` then `-XX:ArchiveClassesAtExit`/`-XX:SharedArchiveFile` (or JDK 24+ `-XX:AOTCache`); `spring.main.lazy-initialization=true` only for dev; `spring.aot.enabled` with the AOT processing from the build plugin for the biggest cut. Project CRaC (Boot 3.2+) and Lambda SnapStart are the checkpoint/restore variants.
8. **Serialization and logging**: Jackson afterburner-style tricks are gone with Jackson 3, but `@JsonView`/projections cut payload; async appenders and `INFO` in prod; never `DEBUG` on `org.hibernate.SQL` in prod.

**Measuring.** Load test with the production ratio of endpoints, watch the four gauges together, and change *one* thing per run. `http.server.requests` percentiles need `management.metrics.distribution.percentiles-histogram.http.server.requests=true`; without it Datadog shows averages, which hide the tail.

## Code

The pure-Java block is Little's law and the two sizing formulas you use at the whiteboard: required concurrency for a target throughput, and the maximum throughput a pool of size N can sustain at a given hold time.

```java
import java.util.*;

class CapacityMath {
    // Little's law: L = lambda * W  (in-flight = throughput * latency)
    static double requiredConcurrency(double requestsPerSecond, double latencySeconds) {
        return requestsPerSecond * latencySeconds;
    }
    static double maxThroughput(int poolSize, double holdSeconds) {
        return poolSize / holdSeconds;
    }
    // HikariCP wiki: connections = cores * 2 + effective spindles (SSD ~ 1), total across all pods
    static int hikariBudget(int dbCores, int spindles, int pods) {
        return Math.max(2, (dbCores * 2 + spindles) / pods);
    }

    public static void main(String[] args) {
        System.out.printf("400 rps at 50 ms needs %.0f connections in use%n", requiredConcurrency(400, 0.05)); // 20
        System.out.printf("pool 10 at 50 ms sustains %.0f rps%n", maxThroughput(10, 0.05));                   // 200
        System.out.printf("pool 10 at 10 s (slow partner inside tx) sustains %.0f rps%n", maxThroughput(10, 10)); // 1
        System.out.printf("per-pod Hikari for a 4-core RDS, 4 pods: %d%n", hikariBudget(4, 1, 4));              // 2
        // the last line is the uncomfortable truth: the database, not the app, decides the pool size
        List<Integer> workers = List.of(200, 800);
        for (int w : workers)
            System.out.printf("%d workers x 1 MB stack = %d MB of stacks%n", w, w);
    }
}
```

**Time** O(1) · **Space** O(1)

```java
// snippet — a bulkhead per dependency with Framework 7, and an explicit timeout per client
@Service
class PartnerGateway {
    private final RestClient partner;
    PartnerGateway(RestClient.Builder builder) {
        this.partner = builder.baseUrl("https://partner.example")
            .requestFactory(ClientHttpRequestFactoryBuilder.jdk().build(
                ClientHttpRequestFactorySettings.defaults()
                    .withConnectTimeout(Duration.ofSeconds(3)).withReadTimeout(Duration.ofSeconds(8))))
            .build();
    }

    @ConcurrencyLimit(30)                                  // at most 30 workers can be inside the partner call
    Quote quote(String sku) { return partner.get().uri("/quote/{sku}", sku).retrieve().body(Quote.class); }
}
```

## Configuration

```yaml
server:
  tomcat:
    threads:
      max: 200                   # leave it; fix the blocking instead
    accept-count: 100
    connection-timeout: 5s       # idle keep-alive sockets do not hold a worker, but cap them anyway
  compression:
    enabled: true
    min-response-size: 2KB
spring:
  threads:
    virtual:
      enabled: true              # only after timeouts, bulkheads and pool sizing are in place
  jpa:
    open-in-view: false
    properties:
      hibernate:
        default_batch_fetch_size: 50
  datasource:
    hikari:
      maximum-pool-size: 8
      connection-timeout: 3000
management:
  metrics:
    distribution:
      percentiles-histogram:
        http.server.requests: true
        http.client.requests: true
```

```yaml
# Kubernetes: memory limit and JVM flags must agree
resources:
  requests: { cpu: "500m", memory: "1Gi" }
  limits:   { cpu: "2", memory: "1Gi" }
env:
  - name: JAVA_TOOL_OPTIONS
    value: >-
      -XX:MaxRAMPercentage=75 -XX:+ExitOnOutOfMemoryError
      -XX:SharedArchiveFile=/app/app.jsa -Xshare:auto
      -Xlog:gc*:stdout:time,uptime
```

```dockerfile
# CDS archive at build time (Boot 3.3+): training run writes the archive, runtime maps it
RUN java -Djarmode=tools -jar app.jar extract --destination /app
RUN cd /app && java -XX:ArchiveClassesAtExit=app.jsa -Dspring.context.exit=onRefresh -jar app.jar
```

## Pitfalls

> [!warning] Common mistakes
> - **Raising `threads.max` for a blocking problem.** More waiters on the same slow dependency, more memory, more load on the thing that is already slow. Diagnose first.
> - **`-Xmx` in a container without checking the limit.** Heap + metaspace + code cache + thread stacks + direct buffers + the Kafka client's native memory must fit the cgroup limit; `MaxRAMPercentage=75` leaves room, `-Xmx` equal to the limit gets OOMKilled with no Java exception.
> - **CPU limits that throttle GC.** A `limits.cpu: 1` with G1's parallel threads causes throttling spikes that look like GC pauses; set requests honestly and limits generously, or use `-XX:ActiveProcessorCount`.
> - **Averages.** `http.server.requests` mean hides a 30 s tail; enable percentile histograms and alert on p99.
> - **Lazy initialisation in production.** It moves class loading into the first requests, which then time out behind the readiness probe that passed.
> - **Caching before measuring.** A Redis cache in front of a query that was slow because of a missing index adds a network hop and a consistency problem; add the index.
> - **Virtual threads as step one.** They remove the worker ceiling and expose every unsized pool at once ([[Virtual Threads in Spring Boot]]).

## How it shows up at work

The inventory manager fix order was exactly steps 1–4: client timeouts (3 s/10 s), a management port so probes survive saturation, bulkheads, then virtual threads behind a load test. The ledger's pool incident was step 3 plus moving the partner call out of the transaction. For the agent onboarding guide's expected p95 drop (800–1200 ms → 300–500 ms), the honest attribution is the timeouts and the parallel IAM/NSDL calls — both achievable on Boot 3.5 — not the Boot 4 bump; say so in an interview and you sound like someone who measured. For Lambda (NSDL S2S callbacks) the equivalent of CDS is SnapStart; for pods behind an HPA, a CDS archive in the image cuts startup by roughly a third and makes scale-out events boring.

## What changed in Boot 4

- Boot 3.3 added the `tools` jar mode and CDS training-run support (`spring.context.exit=onRefresh`); 3.2 added CRaC and `spring.threads.virtual.enabled`; 4.1 removed `layertools`.
- Framework 7's `@ConcurrencyLimit`/`@Retryable` make bulkheads and retries first-party.
- Jackson 3 is somewhat faster at parsing and no longer supports the Jackson 2 afterburner/blackbird modules.
- JDK 24+ AOT cache (`-XX:AOTCache`) supersedes CDS for startup; Boot's AOT processing (`spring.aot.enabled`) remains the biggest startup lever.

## Interview questions

1. **A service has p99 of 30 s and 15 % CPU. Where do you look first?** `tomcat.threads.busy` and the downstream client latency: workers are blocked, not busy. Fix the timeout, add a bulkhead, consider virtual threads.
2. **How do you size thread pools and connection pools?** Threads: enough for the CPU-bound part, with blocking removed via timeouts or virtual threads. Connections: from the database's capacity, checked with Little's law against throughput × hold time.
3. **What JVM flags matter in Kubernetes?** `MaxRAMPercentage` (not `-Xmx`), `ExitOnOutOfMemoryError`, a GC chosen for the latency goal, `ActiveProcessorCount` if CPU limits are tight, and `Xlog:gc` to stdout.
4. **How do you cut Boot startup time?** CDS/AOT cache from a training run, Boot AOT processing, fewer auto-configurations (check the conditions report), no lazy init in prod; CRaC or SnapStart where checkpointing is available.
5. **Why can caching make things slower?** Extra hop and serialization, stale-read bugs, and it masks a missing index or an N+1 that would have been a one-line fix.
6. **When do virtual threads not help?** CPU-bound work, and any I/O that pins (`synchronized` before Java 24, native code); and never before downstream pools are sized.
7. **What single metric change gives the most insight?** Turning on percentile histograms for `http.server.requests` and `http.client.requests`.
8. **How do you prove a tuning change worked?** Same load profile, one variable changed, compare p50/p99 and the four saturation gauges, then soak in UAT and canary in prod.

## Related
### Prerequisites
- [[Embedded Servers & Thread Pools]]
- [[HikariCP & Connection Pools]]
- [[Observability — Micrometer & OpenTelemetry]]
### Builds on this
- [[Virtual Threads in Spring Boot]]
- [[JVM Flags & Tuning]]
- [[Garbage Collection — G1, ZGC, Shenandoah]]
- [[Memory Leaks & Profiling]]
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
- [ ] Do our dashboards show p99 from histograms or from Datadog's own aggregation of a timer without percentiles? Check one service.
- [ ] What is the cold-start time of the ledger pod with and without a CDS archive? Measure once.
