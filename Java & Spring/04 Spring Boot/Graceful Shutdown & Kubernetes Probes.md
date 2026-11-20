---
title: Graceful Shutdown & Kubernetes Probes
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Graceful shutdown, server.shutdown, Liveness and readiness probes, preStop hook, Zero-downtime deploy]
summary: "Zero-downtime rollouts are a protocol between Boot and Kubernetes: Boot exposes liveness (is the JVM sane) and readiness (can it take traffic) as health groups, flips readiness to REFUSING_TRAFFIC the moment the context starts closing, and with server.shutdown=graceful stops accepting new requests while finishing in-flight ones within spring.lifecycle.timeout-per-shutdown-phase — while Kubernetes removes the pod from Service endpoints asynchronously, which is why a preStop sleep is still needed to cover the gap."
related: ["[[Actuator, Health & Metrics]]", "[[SpringApplication Startup Sequence]]", "[[Bean Lifecycle]]", "[[Embedded Servers & Thread Pools]]", "[[Spring Kafka Essentials]]", "[[HikariCP & Connection Pools]]"]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Graceful Shutdown & Kubernetes Probes

> [!abstract] In one sentence
> Kubernetes decides *when* a pod dies and *who* gets traffic from two separate, asynchronous loops; Boot's job is to answer the probes honestly, stop taking new work the instant SIGTERM arrives, and drain what it already accepted before the JVM exits — and the `preStop` sleep is there because the endpoint removal races the kill.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A rolling deploy with `server.shutdown=graceful` still produces a handful of `connection refused` errors per rollout. Boot drained in-flight requests correctly. Where did those requests come from, and which component of Kubernetes was late?

## Definition

Two probes, two questions. **Liveness** (`/actuator/health/liveness`): is the process in a state it can recover from on its own? If not, kill it. **Readiness** (`/actuator/health/readiness`): can it serve traffic right now? If not, take it out of the Service's endpoints but leave it running. Boot models them as `LivenessState { CORRECT, BROKEN }` and `ReadinessState { ACCEPTING_TRAFFIC, REFUSING_TRAFFIC }` in `ApplicationAvailability`, exposed through the `liveness` and `readiness` health groups when `management.endpoint.health.probes.enabled=true` — which Boot turns on automatically when it detects Kubernetes (`KUBERNETES_SERVICE_HOST` in the environment).

**Graceful shutdown** (`server.shutdown=graceful`, default since Boot 3.4; `immediate` before) makes the embedded server stop accepting new connections and wait up to `spring.lifecycle.timeout-per-shutdown-phase` (30 s) for active requests to complete before the context continues closing.

## Problem solved

The naive deploy kills a pod mid-request: the client sees a reset, the ledger has a half-applied posting (if the transaction was not atomic) and the Kafka consumer leaves without committing, so its partition replays. The naive health check restarts a pod because *the database* is slow, which makes the remaining pods slower. Separating liveness from readiness fixes the second; graceful shutdown plus a `preStop` delay fixes the first.

## How it works

Startup, in order ([[SpringApplication Startup Sequence]]): liveness is `BROKEN` and readiness `REFUSING_TRAFFIC` until the context is refreshed; `ApplicationStartedEvent` → liveness `CORRECT`; `ApplicationReadyEvent` (after runners) → readiness `ACCEPTING_TRAFFIC`. Kubernetes polls readiness and adds the pod to the Service endpoints once it passes.

Shutdown, when the kubelet sends SIGTERM:

1. The JVM runs Boot's shutdown hook, which calls `context.close()`.
2. Boot publishes `AvailabilityChangeEvent(REFUSING_TRAFFIC)` **first** — the readiness endpoint now returns 503 (`OUT_OF_SERVICE`). This is the only signal Kubernetes gets from Boot, and it only matters if the kubelet probes during the drain.
3. `SmartLifecycle` beans stop in descending phase order. `WebServerGracefulShutdownLifecycle` runs at phase `SmartLifecycle.DEFAULT_PHASE - 1024`: Tomcat stops accepting (closes the connector), in-flight requests finish, bounded by the timeout. Kafka listener containers (`KafkaListenerEndpointRegistry`, phase `Integer.MAX_VALUE - 100`) stop before that: they finish the current `poll()` batch, commit offsets, and leave the group cleanly ([[Spring Kafka Essentials]]).
4. Then singleton destruction: `@PreDestroy`, `DisposableBean`, Hikari `close()` ([[Bean Lifecycle]]).
5. The JVM exits. If it has not by `terminationGracePeriodSeconds` (30 s default), the kubelet sends SIGKILL.

In parallel, and *independently*, the endpoint controller notices the pod is `Terminating` and removes it from the Service's endpoints, and kube-proxy/ingress controllers update their rules. That propagation takes hundreds of milliseconds to several seconds. Until it lands, new requests still arrive at a pod that has already closed its connector — those are the `connection refused` in the prediction. The fix is a `preStop` hook that sleeps 5–10 s *before* SIGTERM is delivered, so endpoint removal finishes while the pod is still fully serving.

```mermaid
stateDiagram-v2
    [*] --> Starting
    Starting --> Started: StartedEvent, liveness CORRECT
    Started --> Ready: ReadyEvent, ACCEPTING_TRAFFIC
    Ready --> Draining: SIGTERM, REFUSING_TRAFFIC
    Draining --> Stopping: in-flight done or phase timeout
    Stopping --> [*]: beans destroyed, JVM exit
    Ready --> Ready: readiness probe 200
    Draining --> Draining: readiness probe 503
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Graceful Shutdown & Kubernetes Probes — How it works.excalidraw]]
> [[Graceful Shutdown & Kubernetes Probes — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

```mermaid
sequenceDiagram
    participant K as kubelet
    participant E as Endpoints controller
    participant P as Pod (Boot)
    participant C as Client via Service
    K->>P: preStop hook: sleep 8s
    K->>E: pod Terminating
    E-->>C: endpoint removed (async, ~1-3 s)
    C->>P: requests still arriving during the sleep
    P-->>C: 200 (still fully serving)
    K->>P: SIGTERM (after preStop returns)
    P->>P: readiness = REFUSING_TRAFFIC
    P->>P: Kafka containers stop, commit offsets
    P->>P: Tomcat: stop accepting, drain in-flight (<= 30 s)
    P->>P: @PreDestroy, Hikari close, JVM exit
    Note over K,P: SIGKILL only if terminationGracePeriodSeconds elapses
```

**Budget arithmetic.** `terminationGracePeriodSeconds` must cover `preStop` + the longest drain + bean destruction: 8 s + 30 s + ~2 s means 45 s, not the default 30. If the grace period is too short, Kubernetes SIGKILLs a pod that was still draining and you are back to reset connections.

## Code

```java
// snippet — custom liveness/readiness: tell Kubernetes the truth about a stuck consumer
@Component
public class ConsumerLivenessWatchdog {
    private final ApplicationEventPublisher events;
    private volatile Instant lastPoll = Instant.now();

    public ConsumerLivenessWatchdog(ApplicationEventPublisher events) { this.events = events; }

    @EventListener
    public void onPoll(ListenerContainerIdleEvent e) { lastPoll = Instant.now(); }   // or a RecordInterceptor

    @Scheduled(fixedDelay = 10_000)
    void check() {
        if (Duration.between(lastPoll, Instant.now()).toMinutes() > 5) {
            AvailabilityChangeEvent.publish(events, this, LivenessState.BROKEN);   // Kubernetes restarts the pod
        }
    }
}
```

The pure-Java model below is the whole drain protocol: a gate that closes on shutdown, an in-flight counter, and a bounded wait — the three pieces Tomcat's graceful shutdown and `WebServerGracefulShutdownLifecycle` implement.

```java
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class GracefulServer {
    private final AtomicBoolean accepting = new AtomicBoolean(true);
    private final AtomicInteger inFlight = new AtomicInteger();
    private volatile String readiness = "ACCEPTING_TRAFFIC";

    boolean handle(Runnable request) {               // what the connector + worker do per request
        if (!accepting.get()) return false;          // connection refused / 503
        inFlight.incrementAndGet();
        try { request.run(); } finally { inFlight.decrementAndGet(); }
        return true;
    }

    String shutdown(long timeoutMs) throws InterruptedException {  // what SIGTERM triggers
        readiness = "REFUSING_TRAFFIC";              // step 1: tell the probe
        accepting.set(false);                        // step 2: stop accepting
        long deadline = System.currentTimeMillis() + timeoutMs;
        while (inFlight.get() > 0 && System.currentTimeMillis() < deadline) Thread.sleep(5);
        return inFlight.get() == 0 ? "drained" : "timed out with " + inFlight.get() + " in flight";
    }

    public static void main(String[] args) throws Exception {
        GracefulServer server = new GracefulServer();
        ExecutorService workers = Executors.newFixedThreadPool(2);
        workers.submit(() -> server.handle(() -> sleep(200)));          // long request in flight
        Thread.sleep(20);
        Future<String> result = workers.submit(() -> server.shutdown(1000));
        Thread.sleep(20);
        System.out.println("late request accepted? " + server.handle(() -> {}));   // false
        System.out.println("readiness: " + server.readiness);                        // REFUSING_TRAFFIC
        System.out.println(result.get());                                             // drained
        workers.shutdown();
    }

    static void sleep(long ms) { try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } }
}
```

**Time** O(in-flight) wait bounded by timeout · **Space** O(1)

## Configuration

```yaml
server:
  shutdown: graceful                     # default since Boot 3.4; set explicitly so nobody wonders
spring:
  lifecycle:
    timeout-per-shutdown-phase: 30s      # per SmartLifecycle phase, not total
management:
  endpoint:
    health:
      probes:
        enabled: true                    # auto on Kubernetes; explicit is clearer
        add-additional-paths: true       # also /livez and /readyz on the main port
      group:
        readiness:
          include: readinessState,db     # pool exhausted -> stop traffic; never add remote services here
        liveness:
          include: livenessState         # nothing external, ever
  server:
    port: 8081                           # probes on a separate connector so a busy worker pool cannot starve them
```

```yaml
# Deployment (the Facets chart renders this; the numbers are the point)
spec:
  terminationGracePeriodSeconds: 45       # preStop 8 + drain 30 + destroy ~2, with margin
  strategy:
    rollingUpdate: { maxUnavailable: 0, maxSurge: 1 }
  template:
    spec:
      containers:
        - name: ledger
          lifecycle:
            preStop:
              exec: { command: ["sh", "-c", "sleep 8"] }
          readinessProbe:
            httpGet: { path: /actuator/health/readiness, port: 8081 }
            initialDelaySeconds: 10
            periodSeconds: 5
            failureThreshold: 2
          livenessProbe:
            httpGet: { path: /actuator/health/liveness, port: 8081 }
            initialDelaySeconds: 30
            periodSeconds: 10
            failureThreshold: 3
          startupProbe:
            httpGet: { path: /actuator/health/liveness, port: 8081 }
            failureThreshold: 30
            periodSeconds: 5              # up to 150 s for a slow JVM start without tripping liveness
```

## Pitfalls

> [!warning] Common mistakes
> - **Database or Kafka in the liveness group.** A slow dependency now restarts every pod in a loop. Liveness is `livenessState` only; dependencies belong in readiness, and only the ones the pod truly cannot serve without.
> - **No `preStop` sleep.** Boot drains perfectly and still gets requests routed to it after the connector closed, because endpoint removal is asynchronous. The sleep is not a hack; it is the only way to order the two loops.
> - **`terminationGracePeriodSeconds` shorter than the drain.** SIGKILL interrupts in-flight requests and Kafka offset commits; the symptom is duplicate processing after every deploy.
> - **Probes on the same Tomcat pool as traffic.** When the 200 workers are all blocked on a slow downstream, the probe times out and Kubernetes restarts a pod that was merely busy. Use `management.server.port` — a separate connector with its own small pool.
> - **Kafka consumers with long batches.** A listener processing a 500-record batch for 2 minutes cannot stop inside the 30 s phase; `max.poll.records` and per-record processing time must fit the shutdown budget, or you raise `timeout-per-shutdown-phase` and the grace period together.
> - **Assuming graceful shutdown covers `@Async` and `@Scheduled` work.** `ThreadPoolTaskExecutor` needs `setWaitForTasksToCompleteOnShutdown(true)` and `setAwaitTerminationSeconds`; Boot's `spring.task.execution.shutdown.await-termination=true` sets it for the default executor.
> - **The JVM's own exit path.** `System.exit()` from a runner or an uncaught `OutOfMemoryError` with `-XX:+ExitOnOutOfMemoryError` skips the drain entirely — fine for liveness, but know it.

## How it shows up at work

Facets templates the probes and `terminationGracePeriodSeconds` for every service; the per-service decisions are what goes in the readiness group and whether a `preStop` sleep exists. The inventory manager's "restart loop under partner slowness" incident was a liveness probe sharing the worker pool and a `db` indicator in the liveness group — the fix was `management.server.port` plus moving `db` to readiness. On the ledger service the Kafka side mattered more: with `AckMode.MANUAL` and a 30 s phase, a deploy during a backlog produced duplicate postings until batch size and the grace period were aligned, which is also why the consumer is idempotent on `(accountId, eventId)` regardless.

## What changed in Boot 4

- Behaviour unchanged from 3.4 (`graceful` default, probes auto-enabled on Kubernetes).
- Actuator health auto-configuration moved into per-technology modules, so `management.health.<tech>.enabled` exists only when that module is present ([[Actuator, Health & Metrics]]).
- Framework 7's `@ConcurrencyLimit` and virtual threads change what "in-flight" can mean (thousands instead of 200) — size the drain timeout for the long tail, not the average.

## Interview questions

1. **Liveness vs readiness — one line each.** Liveness: restart me if this fails. Readiness: stop sending me traffic if this fails. Only readiness may depend on anything external.
2. **What does Boot do on SIGTERM with `server.shutdown=graceful`?** Publishes `REFUSING_TRAFFIC`, stops `SmartLifecycle` beans in phase order (Kafka containers, then the web server which stops accepting and drains in-flight requests within the phase timeout), destroys beans, exits.
3. **Why is a `preStop` sleep still necessary?** Endpoint removal and SIGTERM delivery are independent; traffic can arrive after the connector closed. The sleep lets endpoints update while the pod still serves.
4. **How do you size `terminationGracePeriodSeconds`?** preStop + `timeout-per-shutdown-phase` + bean destruction, with margin; it must exceed the sum or SIGKILL truncates the drain.
5. **Why put probes on a management port?** So a saturated worker pool cannot make probes fail and turn an overload into restarts.
6. **How does a Kafka consumer shut down cleanly?** The listener container stops before the web server, finishes the current batch, commits offsets, leaves the group; if the batch cannot finish within the phase, offsets are not committed and records replay — so consumers must be idempotent.
7. **What is a startup probe for?** It disables liveness until the app has started once (bounded by `failureThreshold × periodSeconds`), so slow JVM starts are not killed as "unhealthy".
8. **How would you mark a pod broken from code?** `AvailabilityChangeEvent.publish(publisher, source, LivenessState.BROKEN)`; the liveness group reports DOWN and Kubernetes restarts the pod.

## Related
### Prerequisites
- [[Actuator, Health & Metrics]]
- [[SpringApplication Startup Sequence]]
- [[Bean Lifecycle]]
### Builds on this
- [[Spring Kafka Essentials]]
- [[Embedded Servers & Thread Pools]]
- [[HikariCP & Connection Pools]]
- [[Spring Boot 2 to 3 Migration]]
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
- [ ] What are the actual `terminationGracePeriodSeconds` and `preStop` values in the Facets chart for the ledger service, and do they add up?
- [ ] Which indicators are in the readiness group of each service today? List them from `/actuator/health/readiness` with `show-components`.
