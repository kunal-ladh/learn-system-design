---
title: Embedded Servers & Thread Pools
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Embedded Tomcat, Tomcat thread pool, server.tomcat.threads.max, Acceptor and worker threads]
summary: "Boot embeds Tomcat (or Jetty; Undertow is gone in 4.0) and starts it inside the ApplicationContext refresh; a request passes an acceptor thread, an NIO poller and then one of at most server.tomcat.threads.max (200) worker threads for its whole lifetime, so concurrency is capped by the worker pool, queued connections wait in accept-count (100) and max-connections (8192) bounds the sockets — the numbers behind every thread-pool-exhaustion incident."
related: ["[[Virtual Threads in Spring Boot]]", "[[HikariCP & Connection Pools]]", "[[Performance Tuning a Spring Boot Service]]", "[[Spring MVC Request Lifecycle]]", "[[Executors & Thread Pools]]"]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Embedded Servers & Thread Pools

> [!abstract] In one sentence
> The embedded Tomcat is just a bean started during context refresh, and its model is thread-per-request on a bounded pool: one acceptor hands sockets to a poller, the poller hands ready requests to a worker, and a worker that blocks on a 2-second downstream call is a worker nobody else can use — so your maximum concurrency is `threads.max` divided by average request time, not something Tomcat "handles".

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Default Tomcat, 200 workers. A downstream dependency slows to 2 s per call and your endpoints average one call each. At what request rate does the service start queueing, and what does a client see when the queue is full?

## Definition

`spring-boot-starter-webmvc` (3.x: `-web`) brings `spring-boot-starter-tomcat`. `ServletWebServerFactoryAutoConfiguration` creates a `TomcatServletWebServerFactory`; `ServletWebServerApplicationContext.onRefresh` asks it for a `WebServer`, registers the `DispatcherServlet` and filters, and `finishRefresh` starts it ([[SpringApplication Startup Sequence]]). Tomcat's HTTP/1.1 NIO connector has three thread roles:

| Role | Count | Does |
|---|---|---|
| Acceptor | 1 | `accept()` on the server socket; hands the socket to a poller. Backlog beyond that is `accept-count` (100) in the OS queue |
| Poller | 1 (NIO) | Selector loop; detects readable sockets; keeps idle keep-alive connections cheaply up to `max-connections` (8192) |
| Worker (`http-nio-8080-exec-N`) | `threads.min-spare` (10) to `threads.max` (200) | Parses the request, runs the filter chain, `DispatcherServlet`, your controller, writes the response |

A worker is held for the *entire* request, including every blocking call your code makes. Jetty's model is similar (`server.jetty.threads.*`); Undertow was removed in Boot 4.0.

## Problem solved

Pre-Boot deployments shipped a WAR to a shared Tomcat whose thread pool, connectors and TLS were configured by someone else. Embedding the server makes the service self-contained — `java -jar` or a container `ENTRYPOINT` — and makes the thread pool a property of the service, versioned with its code. The cost is that the service owner now owns the capacity model: `threads.max`, connection limits, timeouts and their relationship to downstream pools.

## How it works

```mermaid
flowchart LR
    c["Client sockets"] --> acc["Acceptor<br/>1 thread"]
    acc -->|"accept-count 100<br/>OS backlog"| pol["Poller / Selector<br/>max-connections 8192"]
    pol -->|"request bytes ready"| q{"worker free?"}
    q -->|"yes"| w["Worker thread<br/>threads.max 200"]
    q -->|"no"| wait["connection waits<br/>in poller"]
    w --> f["Filter chain"]
    f --> d["DispatcherServlet"]
    d --> h["Controller → service<br/>→ blocking I/O"]
    h --> r["Response written,<br/>worker returned"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Embedded Servers & Thread Pools — How it works.excalidraw]]
> [[Embedded Servers & Thread Pools — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Little's law gives the capacity: concurrent requests in flight `L = λ × W` (arrival rate × mean time in system). With `W = 2 s`, 200 workers saturate at `λ = 100 req/s`. Above that, requests wait in the poller (they are accepted, parsed later), latency climbs by queueing time, and once `max-connections` is reached new connections sit in the OS backlog (`accept-count`); beyond that the kernel refuses and the client sees connection errors or load-balancer 502/504s. Nothing in Tomcat returns a 503 by itself — the symptom is latency, then timeouts.

Timeouts that bound the damage: `server.tomcat.connection-timeout` (time to receive the request line/headers, default 60 s on Tomcat 10+/11 via `connectionTimeout`), `server.tomcat.keep-alive-timeout`, `spring.mvc.async.request-timeout` (for `Callable`/`DeferredResult` handlers only). There is no server-side timeout for a synchronous controller; the request runs until it returns, so timeouts must be on the downstream calls (`RestClient` connect/read, JDBC statement timeout, Redis command timeout).

Threads are cheap to create but expensive to hold: each platform worker reserves stack (`-Xss`, 1 MB default, committed lazily) and is an OS thread the scheduler must manage. 200 is a pragmatic ceiling for CPU-light, I/O-heavy services on 1–2 vCPU pods; raising it to 1000 helps only if the downstream can absorb 1000 concurrent calls — usually it cannot, and the pool that then exhausts is HikariCP ([[HikariCP & Connection Pools]]).

## Code

```java
// snippet — programmatic tuning when properties are not enough
@Bean
WebServerFactoryCustomizer<TomcatServletWebServerFactory> tomcat() {
    return factory -> factory.addConnectorCustomizers(connector -> {
        var protocol = (org.apache.coyote.http11.Http11NioProtocol) connector.getProtocolHandler();
        protocol.setMaxThreads(200);
        protocol.setMaxConnections(8192);
        protocol.setConnectionTimeout(20_000);
    });
}

// Async handler: returns the worker immediately, completes later from another thread
@GetMapping("/report")
public DeferredResult<Report> report() {
    var result = new DeferredResult<Report>(5_000L);            // spring.mvc.async.request-timeout equivalent
    reportService.buildAsync().whenComplete((r, ex) -> { if (ex == null) result.setResult(r); else result.setErrorResult(ex); });
    return result;
}
```

A worker pool is a bounded `ThreadPoolExecutor` with a queue; the pure-Java demo reproduces the saturation point: 4 workers, 50 ms tasks, and arrivals faster than 80/s build a queue.

```java
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class WorkerPoolModel {
    public static void main(String[] args) throws Exception {
        int workers = 4;
        ExecutorService pool = Executors.newFixedThreadPool(workers);  // Tomcat: threads.max
        AtomicInteger inFlight = new AtomicInteger();
        AtomicInteger maxInFlight = new AtomicInteger();
        int requests = 40;
        long start = System.nanoTime();
        for (int i = 0; i < requests; i++) {
            pool.submit(() -> {
                int now = inFlight.incrementAndGet();
                maxInFlight.accumulateAndGet(now, Math::max);
                try { Thread.sleep(50); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
                inFlight.decrementAndGet();
            });
        }
        pool.shutdown();
        pool.awaitTermination(10, TimeUnit.SECONDS);
        long ms = (System.nanoTime() - start) / 1_000_000;
        // 40 tasks x 50 ms / 4 workers = ~500 ms wall time; concurrency never exceeds the pool size
        System.out.println("max in flight = " + maxInFlight.get() + ", wall ms ~ " + ms);
    }
}
```

**Time** O(requests × W / workers) · **Space** O(workers + queue)

## Configuration

```yaml
server:
  port: 8080
  tomcat:
    threads:
      max: 200             # worker ceiling
      min-spare: 10
    max-connections: 8192  # sockets held by the poller
    accept-count: 100      # OS backlog beyond max-connections
    connection-timeout: 20s
    keep-alive-timeout: 60s
    max-keep-alive-requests: 100
    mbeanregistry:
      enabled: true        # needed for tomcat.* Micrometer metrics on some versions
  shutdown: graceful
  http2:
    enabled: true
  compression:
    enabled: true
spring:
  mvc:
    async:
      request-timeout: 10s
```

Metrics to watch: `tomcat.threads.busy`, `tomcat.threads.current`, `tomcat.threads.config.max`, `tomcat.connections.current`, `http.server.requests` with `percentiles-histogram`. Alert when `busy / max` stays above 0.8 — that is the queue forming.

## Pitfalls

> [!warning] Common mistakes
> - **Raising `threads.max` to fix latency** without raising what the threads wait on: you move the queue from Tomcat to Hikari (`connection-timeout` exceptions after 30 s) or to the downstream.
> - **No timeouts on downstream clients** (the 2-minute OkHttp read timeout you found on agent onboarding): one slow dependency can hold all 200 workers for 2 minutes; the service is down for everyone, including endpoints that never touch that dependency. Bulkhead per dependency, or at least per-client timeouts.
> - **Blocking in `@Async`/`CompletableFuture` on the common pool** does not free Tomcat workers unless the controller returns asynchronously (`DeferredResult`, `CompletableFuture` return type).
> - **`ThreadLocal`s (MDC, `SecurityContextHolder`) outlive the request** because workers are reused; every filter that sets one must clear it in `finally`.
> - **Confusing `max-connections` with concurrency.** 8192 open keep-alive sockets is fine; 8192 *in-flight requests* is 200 running and 7992 waiting.
> - **Tomcat metrics missing** on Boot 3.x: enable `server.tomcat.mbeanregistry.enabled=true`.

## How it shows up at work

The inventory manager incident where p99 went to 30 s with CPU at 15% is this note end to end: a partner API degraded to 10 s responses, the Retrofit client had no read timeout below that, `tomcat.threads.busy` pinned at 200, and health checks (served by the same pool) started failing so Kubernetes restarted pods that were not broken. The fixes were in this order: per-client timeouts (3 s connect, 10 s read), a management port on a separate Tomcat connector so probes are not starved (`management.server.port`), then virtual threads to lift the concurrency ceiling ([[Virtual Threads in Spring Boot]]) once the downstream pools were sized for it.

## What changed in Boot 4

- Tomcat 11 (Servlet 6.1, Jakarta EE 11), Jetty 12.1; **Undertow support removed**.
- `server.tomcat.resource.cache-max-size` added; no change to the threading model or defaults.
- Virtual threads remain opt-in via `spring.threads.virtual.enabled` (unchanged since 3.2).

## Interview questions

1. **What is the Tomcat default worker count and what does it bound?** 200 (`server.tomcat.threads.max`); the number of requests executing simultaneously, each holding a worker for its full duration.
2. **Where does a request wait when all workers are busy?** In the poller as an accepted-but-unserved connection, up to `max-connections` (8192); then in the OS accept backlog (`accept-count`, 100); then refused.
3. **Does Tomcat return 503 when overloaded?** No; the symptom is rising latency and client/LB timeouts. A 503 needs a filter, a rate limiter or the load balancer.
4. **How do you compute capacity?** Little's law: concurrency = rate × mean latency; saturation when it reaches the worker count.
5. **How do you free a worker during a long operation?** Return `DeferredResult`/`CompletableFuture`/`Callable` from the controller, or switch to virtual threads so blocking does not pin a platform thread.
6. **Why does one slow dependency take down unrelated endpoints?** Shared worker pool; no bulkhead. Fix with timeouts, per-dependency concurrency limits, or a separate connector/pool.
7. **How are health probes affected by saturation?** They share the pool unless actuator runs on `management.server.port`; starved probes cause restarts of healthy pods.
8. **Why is `-Xss` relevant to `threads.max`?** Each platform thread reserves a stack; 1000 workers × 1 MB reserved (committed lazily) matters in a 512 MB container with other native memory.

## Related
### Prerequisites
- [[Executors & Thread Pools]]
- [[Spring MVC Request Lifecycle]]
- [[SpringApplication Startup Sequence]]
### Builds on this
- [[Virtual Threads in Spring Boot]]
- [[HikariCP & Connection Pools]]
- [[Graceful Shutdown & Kubernetes Probes]]
- [[Performance Tuning a Spring Boot Service]]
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
- [ ] What are `tomcat.threads.busy` p95 and the per-client read timeouts on each of our services today?
- [ ] Do our probes run on the main connector or on a management port?
