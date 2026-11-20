---
title: "Scheduling & @Async"
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: ["@Scheduled", "@Async", "@EnableScheduling", "@EnableAsync", TaskExecutor, TaskScheduler]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Spring AOP & Proxies]]", "[[Executors & Thread Pools]]", "[[CompletableFuture]]", "[[Virtual Threads in Spring Boot]]", "[[@Transactional Internals]]", "[[Spring Events]]", "[[Observability — Micrometer & OpenTelemetry]]", "[[Graceful Shutdown & Kubernetes Probes]]"]
summary: "@Scheduled methods run on a TaskScheduler that is single-threaded by default (one slow job delays every other job); @Async is proxy advice that submits the call to a TaskExecutor and must return void or CompletableFuture — both need their @Enable* switch, both are invisible to self-invocation, and both run on multiple pods at once unless you add a lock."
created: 2026-11-04
updated: 2026-11-04
---

# Scheduling & @Async

> [!abstract] In one sentence
> `@Scheduled` is a timer that submits your method to a `TaskScheduler` (pool size 1 unless configured), `@Async` is an AOP interceptor that submits your method to a `TaskExecutor` and returns immediately — simple, until you remember that the pool is shared, the proxy is bypassed on self-calls, exceptions vanish, and every pod runs the same cron.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Two `@Scheduled(fixedRate = 1000)` methods in one app; one of them takes 5 seconds. With Boot defaults, how often does the other one run? And if an `@Async` method throws, who sees the exception when the return type is `void` versus `CompletableFuture<Void>`?

## Definition

`@EnableScheduling` registers `ScheduledAnnotationBeanPostProcessor`, which finds `@Scheduled` methods after all singletons exist and registers them with a `TaskScheduler` (`cron`, `fixedRate`, `fixedDelay`, `initialDelay`, `zone`, Boot's `Duration` strings such as `fixedDelayString = "30s"`). Boot auto-configures one `ThreadPoolTaskScheduler` named `taskScheduler` with pool size **1** (`spring.task.scheduling.pool.size`). `@EnableAsync` registers `AsyncAnnotationBeanPostProcessor`, which proxies beans with `@Async` methods ([[Spring AOP & Proxies]]); the interceptor submits the invocation to a `TaskExecutor` — Boot's `applicationTaskExecutor` (`ThreadPoolTaskExecutor`, core 8, unbounded queue by default) or the bean named in `@Async("name")`. Allowed return types: `void`, `Future`, `CompletableFuture` (`ListenableFuture` is gone in Framework 7).

## Problem solved

Periodic work (reconciliation, outbox polling, token refresh) without an external scheduler, and fire-and-forget or parallel fan-out (send the email, call two downstreams in parallel) without hand-written executor code in every service. The framework contributes thread management, graceful shutdown hooks and, since Boot 4.1, context propagation of trace ids and MDC into `@Async` tasks.

## How it works

```mermaid
flowchart TD
    subgraph sg1["@Scheduled"]
        s1["ScheduledAnnotationBeanPostProcessor<br/>after all singletons"] --> s2["ScheduledTaskRegistrar"]
        s2 --> s3["TaskScheduler<br/>(pool size 1 by default)"]
        s3 --> s4["fixedRate: start every N ms<br/>fixedDelay: N ms after completion<br/>cron: next matching instant"]
    end
    subgraph sg2["@Async"]
        a1["caller -> proxy"] --> a2["AsyncExecutionInterceptor"]
        a2 --> a3["executor.submit(invocation)"]
        a3 --> a4{"return type?"}
        a4 -->|"void"| a5["caller gets nothing;<br/>exception -> AsyncUncaughtExceptionHandler"]
        a4 -->|"CompletableFuture"| a6["caller gets future;<br/>exception completes it"]
    end
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Scheduling & @Async — How it works.excalidraw]]
> [[Scheduling & @Async — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Scheduling semantics.** `fixedRate` schedules by start time; if a run overruns, the next starts immediately after (they do not overlap on a single-thread scheduler, they queue). `fixedDelay` measures from the end of the previous run. `cron` is six fields (seconds first) and supports Spring's macros (`@hourly`), `zone = "Asia/Kolkata"`. With pool size 1, every scheduled method shares one thread: a 5-second job delays everything else by 5 seconds. Set `spring.task.scheduling.pool.size` or give heavy jobs their own `TaskScheduler`. On shutdown, `ThreadPoolTaskScheduler` waits for running tasks only if `spring.task.scheduling.shutdown.await-termination=true` ([[Graceful Shutdown & Kubernetes Probes]]).

**Async semantics.** The proxy returns before the method runs; the method's `CompletableFuture` is *unwrapped* — return `CompletableFuture.completedFuture(result)` and the caller receives a future that completes when the submitted task completes. With `void`, exceptions go to `AsyncUncaughtExceptionHandler` (default: log at error) and the caller never knows. The caller's thread-locals — `SecurityContext`, MDC, the thread-bound transaction — are **not** on the executor thread: `@Async` + `@Transactional` on the same method starts the transaction on the worker (the async advice runs first), which is fine, but the *caller's* transaction never reaches it ([[@Transactional Internals]]). Security context propagation needs `DelegatingSecurityContextAsyncTaskExecutor`; MDC/trace propagation needs a `TaskDecorator` or Boot 4.1's built-in propagation.

**Virtual threads.** With `spring.threads.virtual.enabled=true` (Boot 3.2+), both `applicationTaskExecutor` and the scheduler become `SimpleAsyncTaskExecutor`/`SimpleAsyncTaskScheduler` on virtual threads: no pool limit, no queue, the "size 1" problem disappears, and `@Async` fan-out becomes cheap ([[Virtual Threads in Spring Boot]]).

## Self-invocation

`this.sendEmail()` from another method of the same bean runs synchronously on the caller's thread — `@Async` is proxy advice. `@Scheduled` is *not* proxy-based (the post-processor calls the method reflectively through the bean), so it works on package-private methods and does not care about self-calls; but a `@Scheduled` method that calls its own `@Transactional` or `@Async` sibling hits the trap.

## Code

Both defaults reproduced with JDK executors: a single-thread scheduler where one slow job starves another, and async submission showing the `void`-vs-future exception difference.

```java
import java.util.*;
import java.util.concurrent.*;

class Demo {
    static long t0 = System.currentTimeMillis();
    static void log(String s) { System.out.printf("%5d ms %-12s %s%n", System.currentTimeMillis() - t0, Thread.currentThread().getName(), s); }

    public static void main(String[] args) throws Exception {
        // 1. Boot's default TaskScheduler: ONE thread shared by every @Scheduled method
        ScheduledExecutorService scheduler = Executors.newScheduledThreadPool(1, r -> new Thread(r, "scheduling-1"));
        scheduler.scheduleAtFixedRate(() -> log("fast job"), 0, 100, TimeUnit.MILLISECONDS);        // fixedRate = 100
        scheduler.scheduleWithFixedDelay(() -> { log("slow job start"); sleep(350); log("slow job end"); },
                50, 100, TimeUnit.MILLISECONDS);                                                     // fixedDelay = 100
        sleep(600);
        scheduler.shutdownNow();
        log("-> fast-job ticks queued behind the slow job, then ran back-to-back (fixedRate catch-up)");

        // 2. @Async: proxy submits to the executor; return type decides who sees the failure
        ExecutorService executor = Executors.newFixedThreadPool(2, r -> new Thread(r, "task-1"));
        Runnable asyncVoid = () -> { throw new IllegalStateException("void: only the AsyncUncaughtExceptionHandler logs me"); };
        executor.submit(asyncVoid);                                     // Future discarded: like a void @Async
        CompletableFuture<String> f = CompletableFuture.supplyAsync(() -> { throw new IllegalStateException("future: caller sees me"); }, executor);
        try { f.join(); } catch (CompletionException e) { log("caller caught: " + e.getCause().getMessage()); }
        executor.shutdown();
        executor.awaitTermination(1, TimeUnit.SECONDS);
    }
    static void sleep(long ms) { try { Thread.sleep(ms); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } }
}
```

```java
// snippet
@Configuration @EnableAsync @EnableScheduling
class AsyncConfig implements AsyncConfigurer {
    @Bean(name = "notificationExecutor")
    ThreadPoolTaskExecutor notificationExecutor() {
        var ex = new ThreadPoolTaskExecutor();
        ex.setCorePoolSize(4); ex.setMaxPoolSize(8); ex.setQueueCapacity(500);   // bounded: back-pressure instead of OOM
        ex.setThreadNamePrefix("notify-");
        ex.setRejectedExecutionHandler(new ThreadPoolExecutor.CallerRunsPolicy());
        ex.setTaskDecorator(new MdcTaskDecorator());                           // copy MDC/trace into the worker
        return ex;
    }
    @Override public AsyncUncaughtExceptionHandler getAsyncUncaughtExceptionHandler() {
        return (ex, method, params) -> log.error("async {} failed", method.getName(), ex);
    }
}

@Service
class NotificationService {
    @Async("notificationExecutor")
    public CompletableFuture<Void> email(String to) { mailer.send(to); return CompletableFuture.completedFuture(null); }

    @Scheduled(cron = "0 */5 * * * *", zone = "Asia/Kolkata")
    @SchedulerLock(name = "outboxPoller", lockAtMostFor = "4m")        // ShedLock: one pod at a time
    void pollOutbox() { outbox.publishPending(); }
}
```

## Configuration

```yaml
spring:
  task:
    execution:                      # applicationTaskExecutor (used by @Async without a name)
      pool:
        core-size: 8
        max-size: 16
        queue-capacity: 1000        # default is unbounded -> max-size never kicks in
      thread-name-prefix: task-
      shutdown:
        await-termination: true
        await-termination-period: 20s
    scheduling:
      pool:
        size: 4                     # default 1
      thread-name-prefix: sched-
  threads:
    virtual:
      enabled: false                # true: both become virtual-thread executors
```

## What changed in Spring 6 → 7

Framework 6.0 removed `@Async` support for the deprecated `AsyncResult`; 6.1 added `SimpleAsyncTaskScheduler` and virtual-thread flags. Framework 7 removes `ListenableFuture` entirely — `@Async` methods must return `CompletableFuture` (or `void`). Boot 4.1 propagates the Micrometer context (trace id, baggage, MDC) into `@Async` executions by default, removing the custom `TaskDecorator` most teams carried. The `spring.task.*` properties are unchanged in Boot 4.

## Pitfalls

> [!warning] Common mistakes
> - **Pool size 1.** One slow `@Scheduled` job delays all others; the symptom is "the token refresh ran late" with no error anywhere.
> - **Unbounded queue.** `ThreadPoolTaskExecutor` with the default `queueCapacity = Integer.MAX_VALUE` never grows past `core-size` and silently buffers until OOM under load ([[Executors & Thread Pools]]).
> - **Lost exceptions.** `void @Async` failures are only logged; return a future and handle it, or at least set the uncaught handler.
> - **Every pod runs the cron.** Three replicas send the reconciliation email three times; use ShedLock/Quartz with a DB lock, or a leader election, or a Kafka-driven trigger.
> - **`@Async` on the same class that calls it**, or on a `private` method.
> - **Caller's `SecurityContext` and MDC missing in the worker.** Known-good fix: `TaskDecorator`; in Boot 4.1 it is automatic for tracing.
> - **`@Scheduled` on a prototype or `@Lazy` bean.** Never registered; the post-processor only sees singletons at startup.

## How it shows up at work

Your notes already carry the ledger-style `@Scheduled` jobs and `@Async` email sends. The Boot 2→3 migration is where `ListenableFuture` deprecation warnings appeared; in the 3→4 move they become compile errors. On Kubernetes via Facets the "every pod runs the cron" problem is real for the inventory manager's periodic stock sync: either a ShedLock table in the service's database or moving the trigger to a Kafka message consumed by one partition owner. Virtual threads (`spring.threads.virtual.enabled`) are the cheapest fix for `@Async` fan-out to NSDL/S2S callbacks, since those threads mostly block on I/O.

## Interview questions

1. **Default threads for `@Scheduled` in Boot?** One; configure `spring.task.scheduling.pool.size` or a dedicated scheduler.
2. **`fixedRate` vs `fixedDelay`?** Start-to-start vs end-to-start; neither overlaps on a single thread, `fixedRate` catches up after an overrun.
3. **What can an `@Async` method return?** `void`, `Future`, `CompletableFuture`; Framework 7 dropped `ListenableFuture`.
4. **Why does `@Async` not work when called from the same class?** It is proxy advice; `this` bypasses the proxy.
5. **Where do exceptions from a `void @Async` method go?** `AsyncUncaughtExceptionHandler` (logging by default); the caller never sees them.
6. **Does the caller's transaction propagate into an `@Async` method?** No; transactions are thread-bound.
7. **How do you stop a cron from running on every replica?** Distributed lock (ShedLock), leader election, or an external scheduler.
8. **What do virtual threads change?** Both executors become unbounded virtual-thread executors; blocking tasks stop competing for a pool.

## Related

### Prerequisites
- [[Spring AOP & Proxies]]
- [[Executors & Thread Pools]] · [[CompletableFuture]]

### Builds on this
- [[Virtual Threads in Spring Boot]]
- [[Spring Events]] — `@Async @EventListener`
- [[Observability — Micrometer & OpenTelemetry]] — context propagation into workers
- [[Graceful Shutdown & Kubernetes Probes]] — awaiting in-flight tasks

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
- [ ] How many `@Scheduled` methods share the default scheduler in each service, and which one is the slowest?
- [ ] Which crons run on every replica today, and has that ever produced duplicate side effects?
