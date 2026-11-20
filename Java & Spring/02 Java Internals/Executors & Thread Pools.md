---
title: "Executors & Thread Pools"
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [ThreadPoolExecutor, ExecutorService, Executors, Thread pool sizing, Rejection policy, newFixedThreadPool, newCachedThreadPool, ScheduledExecutorService]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[CompletableFuture]]", "[[Virtual Threads]]", "[[Locks & Atomics]]", "[[Java Memory Model]]", "[[Scheduling & @Async]]", "[[Embedded Servers & Thread Pools]]", "[[HikariCP & Connection Pools]]", "[[Virtual Threads in Spring Boot]]", "[[Kafka Consumers & Consumer Groups]]", "[[JVM Flags & Tuning]]", "[[Java 21]]"]
summary: "ThreadPoolExecutor runs submitted tasks on reusable worker threads governed by corePoolSize, maximumPoolSize, a BlockingQueue, keepAliveTime and a RejectedExecutionHandler, in that order of decision (below core: new thread; else queue; queue full: new thread up to max; else reject) — which is why Executors.newFixedThreadPool with its unbounded LinkedBlockingQueue never rejects and can OOM, newCachedThreadPool with its SynchronousQueue never queues and can spawn thousands of threads, and a correctly sized pool for blocking I/O follows cores x (1 + wait/compute) or Little's law, until Java 21's newVirtualThreadPerTaskExecutor removes the pool altogether."
created: 2026-11-04
updated: 2026-11-04
---

# Executors & Thread Pools

> [!abstract] In one sentence
> A thread pool decouples *submitting* work from *running* it: `ThreadPoolExecutor` keeps `corePoolSize` workers alive, queues extra tasks in a `BlockingQueue`, grows to `maximumPoolSize` only when the queue is full, retires idle extras after `keepAliveTime`, and hands what it cannot accept to a `RejectedExecutionHandler` — and every production incident with pools is a mis-set one of those five, usually the unbounded queue hidden inside `Executors.newFixedThreadPool`.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `new ThreadPoolExecutor(2, 10, 60, SECONDS, new LinkedBlockingQueue<>())` receives 50 long tasks at once. How many threads run them, and when (if ever) does the pool grow towards 10?

## Definition

`ExecutorService` (in `java.util.concurrent`) is the interface: `execute(Runnable)`, `submit(Callable/Runnable) → Future`, `invokeAll`, `invokeAny`, `shutdown()`, `shutdownNow()`, `awaitTermination`, and since Java 19 `close()` (`AutoCloseable`: shutdown then await). `ThreadPoolExecutor` is the implementation behind most factories: `corePoolSize`, `maximumPoolSize`, `keepAliveTime` (for threads above core; `allowCoreThreadTimeOut(true)` applies it to core threads too), a `BlockingQueue<Runnable> workQueue`, a `ThreadFactory` (name your threads), and a `RejectedExecutionHandler` — `AbortPolicy` (default, throws `RejectedExecutionException`), `CallerRunsPolicy` (the submitting thread runs the task: natural back-pressure), `DiscardPolicy`, `DiscardOldestPolicy`. `ScheduledThreadPoolExecutor` adds `schedule`, `scheduleAtFixedRate`, `scheduleWithFixedDelay` over a `DelayedWorkQueue` (unbounded; `maximumPoolSize` is ignored). `ForkJoinPool` is the work-stealing pool used by parallel streams and `CompletableFuture` defaults (`commonPool()` parallelism = `availableProcessors() - 1`, minimum 1). `Executors.newVirtualThreadPerTaskExecutor()` ([[Java 21]]) creates no pool at all: every task gets a fresh virtual thread.

## Problem solved

Creating a platform thread costs a system call, ~1 MB of reserved stack (`-Xss`, committed lazily) and scheduler state, and an unbounded number of them exhausts memory and makes the OS scheduler thrash. A pool amortises thread creation, **bounds concurrency** (the number of threads that compete for CPU, database connections or downstream capacity), and provides a **queue** that absorbs bursts. The queue is also the danger: an unbounded queue turns an overload into a slow memory leak followed by `OutOfMemoryError` instead of a fast rejection, and a `SynchronousQueue` with an unbounded `maximumPoolSize` turns it into thread exhaustion. Pool design is deciding where the back-pressure goes: into a bounded queue, into the caller (`CallerRunsPolicy`), or into an error (`AbortPolicy` surfacing as HTTP 503).

## How it works

**execute(task).** (1) If fewer than `corePoolSize` workers exist, start a new worker for this task — even if other workers are idle. (2) Otherwise `workQueue.offer(task)`; if it succeeds, done (an idle worker will take it). (3) If the queue refuses (bounded and full, or `SynchronousQueue` with no waiting taker), start a worker if fewer than `maximumPoolSize` exist. (4) Otherwise call the rejection handler. The order matters: **the pool grows past core only when the queue is full**, so with an unbounded queue `maximumPoolSize` is dead configuration — the predict question: two threads, forever, with 48 tasks waiting in the queue.

**Workers.** Each `Worker` is a `Runnable` holding a thread; it loops `getTask()` → `task.run()`. `getTask` is `workQueue.take()` for core threads and `poll(keepAliveTime)` for extras; a `null` return retires the worker. An exception thrown by `execute`d task kills the worker thread (the `UncaughtExceptionHandler` sees it) and a replacement is created; a `submit`ted task's exception is captured in the `Future` and nobody sees it until `get()` — the silent-failure trap.

**Shutdown.** `shutdown()` stops accepting, finishes queued tasks; `shutdownNow()` interrupts workers and returns the queued tasks; `awaitTermination(timeout)` blocks. `close()` does `shutdown` + unbounded `awaitTermination`, so a `try (var pool = …)` block waits for all tasks.

**Sizing.** CPU-bound: threads ≈ cores (`+1` to cover page faults). Blocking I/O (Goetz): threads ≈ cores × target utilisation × (1 + wait/compute); a call that waits 90 ms on the network for 10 ms of CPU on 2 cores wants ~20 threads. Little's law from the other side: threads needed = throughput × latency (200 req/s × 0.1 s = 20 concurrent). Then cap by the downstream: no point in 200 threads when HikariCP has 10 connections — see [[HikariCP & Connection Pools]]. Inside a container `availableProcessors()` reflects the cgroup CPU quota (rounded up), so a pod with `cpu: 500m` reports 1 and the common pool has parallelism 1.

```mermaid
flowchart TD
    ex["execute(task)"] --> core{"workers < corePoolSize?"}
    core -->|"yes"| nw["start new core worker<br/>run task"]
    core -->|"no"| off{"workQueue.offer(task)?"}
    off -->|"accepted"| q["task waits in queue<br/>idle worker takes it"]
    off -->|"refused: full or<br/>SynchronousQueue"| max{"workers < maximumPoolSize?"}
    max -->|"yes"| extra["start extra worker<br/>retires after keepAlive"]
    max -->|"no"| rej["RejectedExecutionHandler"]
    rej --> abort["Abort: throw"]
    rej --> caller["CallerRuns: submitter runs it"]
    rej --> discard["Discard / DiscardOldest"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Executors & Thread Pools — How it works.excalidraw]]
> [[Executors & Thread Pools — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

A bounded pool under a burst: core workers busy, the queue filling, extras created only once it is full.

> [!example] ThreadPoolExecutor(core=2, max=4, ArrayBlockingQueue(4)) under 9 submissions
> ![[Executors & Thread Pools — ThreadPoolExecutor(core=2, max=4, ArrayBlockingQueue(4)) under 9 submissions.excalidraw]]
> [[Executors & Thread Pools — ThreadPoolExecutor(core=2, max=4, ArrayBlockingQueue(4)) under 9 submissions.excalidraw|Open in Excalidraw]] — t1-t2 start workers; t3-t6 fill the queue; t7-t8 start extra workers because the queue is full; t9 hits the rejection handler

%% excalidraw-spec
{"kind": "array", "title": "ThreadPoolExecutor(core=2, max=4, ArrayBlockingQueue(4)) under 9 submissions", "values": ["t3", "t4", "t5", "t6", "t7 -> worker 3", "t8 -> worker 4", "t9 -> rejected", null], "pointers": {"queue head": 0, "queue full after": 3}, "highlight": [4, 5, 6], "labels": {"0": "t1, t2 on core workers"}, "caption": "t1-t2 start workers; t3-t6 fill the queue; t7-t8 start extra workers because the queue is full; t9 hits the rejection handler"}
%%

**Factories, and what they hide.** `newFixedThreadPool(n)` = `core = max = n`, `LinkedBlockingQueue` unbounded → never rejects, queue grows until OOM. `newCachedThreadPool()` = `core 0, max Integer.MAX_VALUE, 60 s keepAlive, SynchronousQueue` → never queues, one thread per concurrent task, unbounded. `newSingleThreadExecutor()` = fixed(1) wrapped so it cannot be reconfigured. `newScheduledThreadPool(n)` = core n, unbounded delayed queue. `newWorkStealingPool()` = `ForkJoinPool` with parallelism = cores. `newVirtualThreadPerTaskExecutor()` = no limit, no queue, cheap threads; back-pressure must come from a `Semaphore` or the downstream pool.

## Code

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class PoolFacts {
    // a pool you can defend in a review: named threads, bounded queue, back-pressure into the caller
    static ThreadPoolExecutor ioPool(String name, int threads, int queue) {
        AtomicInteger seq = new AtomicInteger();
        ThreadFactory tf = r -> { Thread t = new Thread(r, name + "-" + seq.incrementAndGet()); t.setDaemon(false); return t; };
        ThreadPoolExecutor pool = new ThreadPoolExecutor(threads, threads, 60, TimeUnit.SECONDS,
                new ArrayBlockingQueue<>(queue), tf, new ThreadPoolExecutor.CallerRunsPolicy());
        pool.allowCoreThreadTimeOut(true);          // shrink when idle; saves stacks under a memory limit
        return pool;
    }

    // sizing for blocking I/O: cores * utilisation * (1 + wait / compute)
    static int ioThreads(double waitMillis, double computeMillis, double targetUtilisation) {
        int cores = Runtime.getRuntime().availableProcessors();   // cgroup-aware inside a container
        return (int) Math.ceil(cores * targetUtilisation * (1 + waitMillis / computeMillis));
    }

    // Java 19+: ExecutorService is AutoCloseable; close() = shutdown + awaitTermination
    static List<Integer> fanOut(List<Callable<Integer>> jobs) throws InterruptedException, ExecutionException {
        try (ExecutorService pool = Executors.newFixedThreadPool(4)) {
            List<Future<Integer>> fs = pool.invokeAll(jobs);
            List<Integer> out = new ArrayList<>();
            for (Future<Integer> f : fs) out.add(f.get());
            return out;
        }
    }

    // Java 21: one virtual thread per task, bounded by a semaphore rather than a pool
    static void virtualFanOut(List<Runnable> jobs, int maxInFlight) {
        Semaphore permits = new Semaphore(maxInFlight);
        try (ExecutorService vt = Executors.newVirtualThreadPerTaskExecutor()) {
            for (Runnable job : jobs) vt.submit(() -> {
                permits.acquireUninterruptibly();
                try { job.run(); } finally { permits.release(); }
            });
        }
    }

    // Spot the bug: a periodic task that silently stops
    static ScheduledFuture<?> heartbeat(ScheduledExecutorService ses, Runnable ping) {
        return ses.scheduleAtFixedRate(ping, 0, 5, TimeUnit.SECONDS);     // first exception cancels it forever
    }
    static ScheduledFuture<?> heartbeatSafe(ScheduledExecutorService ses, Runnable ping) {
        return ses.scheduleAtFixedRate(() -> {
            try { ping.run(); } catch (RuntimeException e) { /* log and keep the schedule alive */ }
        }, 0, 5, TimeUnit.SECONDS);
    }

    // submit vs execute: where does the exception go?
    static void exceptionRouting(ExecutorService pool) {
        pool.execute(() -> { throw new IllegalStateException("seen by UncaughtExceptionHandler; worker replaced"); });
        Future<?> f = pool.submit(() -> { throw new IllegalStateException("stored in the Future; invisible until get()"); });
        try { f.get(); } catch (InterruptedException | ExecutionException ignored) { }
    }
}
```

**Spot the bug:** `heartbeat` — `scheduleAtFixedRate` cancels the periodic task on the first uncaught exception and the `ScheduledFuture` quietly holds it; nothing is logged. Wrap the body in a `try`/`catch`, as `heartbeatSafe` does, and check `future.isDone()` in a health probe.

## Performance characteristics

| Pool / queue choice | Threads | Queue | Failure mode under overload |
|---|---|---|---|
| `newFixedThreadPool(n)` | exactly n | unbounded `LinkedBlockingQueue` | latency grows without bound, then `OutOfMemoryError` |
| `newCachedThreadPool()` | 0 … unbounded | `SynchronousQueue` | thousands of threads, context-switch collapse, OOM on stacks |
| `ThreadPoolExecutor(core, max, bounded queue, CallerRuns)` | core … max | bounded | caller slows down (back-pressure) |
| `ThreadPoolExecutor(core, max, bounded queue, Abort)` | core … max | bounded | `RejectedExecutionException` → map to HTTP 503 / retry |
| `newScheduledThreadPool(n)` | n | unbounded delayed | periodic tasks drift when all n are busy |
| `ForkJoinPool.commonPool()` | cores − 1 | work-stealing deques | one blocking task starves parallel streams and `CompletableFuture` everywhere |
| `newVirtualThreadPerTaskExecutor()` | one per task, ~1 KB stack each | none | unbounded concurrency into the downstream; bound with a `Semaphore` |
| platform thread cost | ~1 MB reserved stack (`-Xss`), ~50–100 µs to start | — | 1 000 threads ≈ 1 GB of address space (committed lazily) |

## Pitfalls

> [!warning] Common mistakes
> - `Executors.newFixedThreadPool` in a request path: the unbounded queue hides overload until the pod is OOM-killed. Build a `ThreadPoolExecutor` with a bounded queue.
> - Expecting `maximumPoolSize` to matter with an unbounded queue; the pool never grows past core.
> - `submit` and never calling `get()`: exceptions vanish. Use `execute` for fire-and-forget (so the uncaught handler logs) or attach `whenComplete` on a [[CompletableFuture]].
> - Blocking inside the common `ForkJoinPool` (parallel streams, default `CompletableFuture.supplyAsync`): with parallelism = cores − 1, a handful of blocked tasks stalls every other user of the pool.
> - Forgetting `shutdown()`: non-daemon workers keep the JVM alive; in Kubernetes the pod ignores SIGTERM until the grace period kills it.
> - `ThreadLocal` values (MDC, `SecurityContext`, tenant id) do not follow a task into the pool; Spring's `TaskDecorator` or Micrometer context propagation must copy them.
> - Nested pool use with the same pool (a task that submits to its own pool and waits): deadlock once all workers are waiting on queued children.
> - Unnamed threads: a thread dump full of `pool-7-thread-3` is useless at 3 a.m. Always pass a `ThreadFactory`.
> - `scheduleAtFixedRate` vs `scheduleWithFixedDelay`: the first tries to catch up after a slow run (bursts), the second spaces runs from the end of the previous one.
> - Sizing by cores on a laptop and deploying into a pod with a 500 m CPU limit: `availableProcessors()` returns 1 and the "16-thread" pool is 1 thread.

## How it shows up at work

Every Boot 3 service runs several pools you did not write: Tomcat's connector pool (`server.tomcat.threads.max=200`, whose `TaskQueue` grows the pool to max *before* queueing — the opposite of `ThreadPoolExecutor` — with `accept-count` as the socket backlog behind it), Boot's `applicationTaskExecutor` for `@Async` (defaults `core-size=8`, unbounded queue, `max-size` effectively ignored — exactly the trap above; see [[Scheduling & @Async]]), the Kafka listener container's one-thread-per-consumer pool sized by `concurrency` ([[Kafka Consumers & Consumer Groups]]), HikariCP's housekeeper, and the common `ForkJoinPool`. The arithmetic that keeps a pod healthy: Tomcat threads × memory per in-flight request plus pool stacks must fit the memory limit, and total blocking threads should not exceed what HikariCP (`maximum-pool-size`, often 10) and the downstream services can serve — otherwise threads just queue on the connection pool with the connection-timeout set to 30 s and the p99 goes there. For the NSDL S2S callbacks and other fan-out calls, a dedicated bounded I/O pool with `CallerRunsPolicy` plus [[CompletableFuture]] is the Java 17 pattern; on Java 21 with `spring.threads.virtual.enabled=true` the Tomcat and `@Async` pools become virtual-thread-per-task, and the question changes from "how many threads" to "how many permits" ([[Virtual Threads in Spring Boot]]).

## Interview questions

1. **Walk through `ThreadPoolExecutor.execute`.** Below core: new thread. Else offer to queue. Queue full: new thread up to max. Else reject via the handler.
2. **Why is `newFixedThreadPool` dangerous?** Its `LinkedBlockingQueue` is unbounded: no rejection, unbounded latency and memory under overload.
3. **Why is `newCachedThreadPool` dangerous?** `SynchronousQueue` plus `maximumPoolSize = Integer.MAX_VALUE`: one thread per concurrent task, unbounded.
4. **How do you size a pool for blocking I/O?** cores × utilisation × (1 + wait/compute), or throughput × latency (Little), then cap by the downstream (DB connections, rate limits).
5. **What are the rejection policies?** Abort (throw), CallerRuns (back-pressure), Discard, DiscardOldest.
6. **`submit` vs `execute`?** `submit` returns a `Future` and captures exceptions in it; `execute` returns nothing and lets exceptions reach the uncaught handler, replacing the worker.
7. **`shutdown` vs `shutdownNow` vs `close`?** Stop accepting and drain; interrupt and return the queue; shutdown then await (Java 19+).
8. **What changes with virtual threads?** No pooling of threads (`newVirtualThreadPerTaskExecutor`); concurrency is bounded by semaphores and downstream pools instead of thread counts.

## Related

### Prerequisites
- [[Java Memory Model]] — `execute`/`submit` happen-before the task; `Future.get` happens-after completion
- [[Locks & Atomics]] — the `AtomicInteger` in the thread factory, `Semaphore` for permits

### Builds on this
- [[CompletableFuture]] — composition on top of an executor
- [[Virtual Threads]] and [[Virtual Threads in Spring Boot]] — the post-pool model
- [[Scheduling & @Async]] — Spring's `ThreadPoolTaskExecutor` and its defaults
- [[Embedded Servers & Thread Pools]] — Tomcat's connector pool
- [[HikariCP & Connection Pools]] — the downstream cap on useful thread count
- [[Kafka Consumers & Consumer Groups]] — the listener container's threads
- [[JVM Flags & Tuning]] — `-Xss` and container CPU awareness

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the execute decision tree with core, queue, max and rejection on a whiteboard
- [ ] I can say what each `Executors` factory hides and why it is risky
- [ ] I can size a pool for a given wait/compute ratio and justify the cap
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What are the actual `core-size`/`queue-capacity` of `applicationTaskExecutor` in our services, and has the queue ever been observed growing?
- [ ] In a thread dump of the customer service under load, how many threads are blocked on HikariCP `getConnection` versus doing work?
