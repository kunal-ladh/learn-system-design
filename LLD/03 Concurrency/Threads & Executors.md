---
title: Threads & Executors
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [ExecutorService, ThreadPoolExecutor, Thread pools, Future]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Java Memory Model & Happens-Before]]", "[[Blocking Queues & Producer-Consumer]]", "[[CompletableFuture]]", "[[Virtual Threads]]", "[[ThreadLocal & Context Propagation]]", "[[Deadlock, Livelock & Starvation]]"]
summary: "A thread is an OS-scheduled unit of execution costing about a megabyte of stack and a slow start; an executor decouples submitting work from the threads that run it, and ThreadPoolExecutor's four knobs (core size, max size, queue, rejection policy) decide whether a burst is absorbed, queued, or dropped — the right sizing follows from whether the work is CPU-bound or waits on I/O."
created: 2026-11-04
updated: 2026-11-04
---

# Threads & Executors

> [!abstract] In one sentence
> Never create a thread per task; submit tasks to an executor whose pool size, queue and rejection policy you chose on purpose, because those three settings — not the code inside the task — decide what happens at 10x load.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `new ThreadPoolExecutor(4, 16, 60s, new LinkedBlockingQueue<>())` receives 1,000 tasks at once. How many threads are running after the burst: 4, 16, or 1,000? Why does the answer surprise most people?

## Definition

A `Thread` wraps an OS thread: its own stack (default 1 MB reserved), its own program counter, scheduled pre-emptively by the kernel. `Runnable` is a task with no result; `Callable<V>` returns a value or throws. An `ExecutorService` accepts tasks and returns `Future<V>` handles; `ThreadPoolExecutor` is the standard implementation and `Executors` the factory of presets (`newFixedThreadPool`, `newCachedThreadPool`, `newSingleThreadExecutor`, `newScheduledThreadPool`, and since Java 21 `newVirtualThreadPerTaskExecutor`).

`ThreadPoolExecutor` is defined by: `corePoolSize`, `maximumPoolSize`, `keepAliveTime`, the `BlockingQueue<Runnable>` work queue, a `ThreadFactory` (name your threads), and a `RejectedExecutionHandler` (`AbortPolicy` throws, `CallerRunsPolicy` runs on the submitter — natural backpressure, `DiscardPolicy`, `DiscardOldestPolicy`).

## Problem solved

Thread creation costs hundreds of microseconds and a megabyte of address space; a thread per request falls over at a few thousand concurrent requests. Pools reuse threads, bound concurrency (so a downstream with 50 connections is not hit by 5,000 callers), queue bursts, and give you a place to put naming, metrics, exception handling and context propagation. The executor also gives you a happens-before edge: whatever you did before `submit` is visible in the task, and the task's result is visible after `Future.get` ([[Java Memory Model & Happens-Before]]).

## How it works

The submission decision tree is the thing to memorise — it is the source of the "16 max threads but only 4 ever run" surprise:

```mermaid
flowchart TD
    s(["submit(task)"])
    d1{"running threads<br/>< corePoolSize?"}
    a1["start a new core thread"]
    d2{"queue.offer(task)<br/>succeeded?"}
    a2["task waits in queue"]
    d3{"running threads<br/>< maximumPoolSize?"}
    a3["start a non-core thread"]
    a4["RejectedExecutionHandler"]
    s --> d1
    d1 -->|"yes"| a1
    d1 -->|"no"| d2
    d2 -->|"yes"| a2
    d2 -->|"no (full)"| d3
    d3 -->|"yes"| a3
    d3 -->|"no"| a4
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Threads & Executors — How it works.excalidraw]]
> [[Threads & Executors — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



With an unbounded `LinkedBlockingQueue` the offer never fails, so `maximumPoolSize` is never consulted and the pool stays at `corePoolSize` with a queue that grows until OOM. With a `SynchronousQueue` (what `newCachedThreadPool` uses) the offer fails unless a thread is already waiting, so threads are created up to max. Sizing rules of thumb: CPU-bound → `cores` or `cores + 1`; I/O-bound → `cores × (1 + wait/compute)`, bounded above by what the downstream can take (your HikariCP `maximumPoolSize` is usually the real limit).

## The race

Pool threads collecting results into a plain `ArrayList` — the most common bug in "parallelise this loop" code:

```mermaid
sequenceDiagram
    participant T1 as T1 (worker)
    participant S as shared: ArrayList size=3
    participant T2 as T2 (worker)
    T1->>S: read size → 3
    T2->>S: read size → 3
    T1->>S: elements[3] = r1
    T2->>S: elements[3] = r2 (overwrites r1)
    T1->>S: size = 4
    T2->>S: size = 4
    Note over T1,T2: one result lost — or ArrayIndexOutOfBounds during grow
```

## Fix it

Do not share a mutable collector at all: return values through `Future`s and let the submitting thread assemble them.

```java
import java.util.*;
import java.util.concurrent.*;

class ParallelFetch {
    private final ExecutorService pool;

    ParallelFetch(ExecutorService pool) { this.pool = pool; }

    List<String> fetchAll(List<String> ids) throws InterruptedException, ExecutionException {
        List<Callable<String>> tasks = new ArrayList<>();
        for (String id : ids) tasks.add(() -> load(id));
        List<String> out = new ArrayList<>(ids.size());
        for (Future<String> f : pool.invokeAll(tasks)) {   // get() publishes the result
            out.add(f.get());                               // single thread writes 'out'
        }
        return out;
    }

    private String load(String id) { return "row-" + id; }
}
```

**Time** O(n / threads) wall-clock · **Space** O(n) futures. If you must share a collector, use `ConcurrentLinkedQueue` or `Collections.synchronizedList` — but a `Future` per task also carries the exception, which a shared list cannot.

## Java example

A pool you would actually put in a service: bounded queue, named threads, caller-runs backpressure, and a clean shutdown.

```java
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class ServicePool {
    static ExecutorService build(String name, int core, int max, int queueSize) {
        ThreadFactory tf = new ThreadFactory() {
            private final AtomicInteger n = new AtomicInteger();
            @Override public Thread newThread(Runnable r) {
                Thread t = new Thread(r, name + "-" + n.incrementAndGet());
                t.setDaemon(false);
                t.setUncaughtExceptionHandler((th, ex) ->
                        System.err.println(th.getName() + " died: " + ex));
                return t;
            }
        };
        return new ThreadPoolExecutor(core, max, 60, TimeUnit.SECONDS,
                new ArrayBlockingQueue<>(queueSize),           // bounded: max is reachable
                tf,
                new ThreadPoolExecutor.CallerRunsPolicy());      // overflow slows the caller
    }

    static void shutdown(ExecutorService pool) throws InterruptedException {
        pool.shutdown();                                        // no new tasks
        if (!pool.awaitTermination(30, TimeUnit.SECONDS)) {
            pool.shutdownNow();                                 // interrupt the rest
        }
    }
}
```

**Time** O(1) submit · **Space** `queueSize + max` tasks in flight. Note `submit` swallows exceptions into the `Future`; `execute` sends them to the uncaught handler. If nobody calls `get`, a `submit`-ted failure is silent — a classic production mystery.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Bounded concurrency protects downstreams | A pool sized for one downstream throttles work that did not need it |
| Reuse removes thread start cost | Threads carry `ThreadLocal` state between unrelated tasks ([[ThreadLocal & Context Propagation]]) |
| Queue absorbs bursts | An unbounded queue hides overload until the heap is gone |
| `Future` carries result and exception | Blocking on `get()` inside another pool task can deadlock the pool |

## Pitfalls

> [!warning] Common mistakes
> - **`Executors.newFixedThreadPool`** uses an unbounded queue; **`newCachedThreadPool`** has no max. Both are fine for tests and dangerous under load. Construct `ThreadPoolExecutor` yourself.
> - **Pool-within-pool deadlock**: tasks in pool A block on futures from pool A. All threads wait, nobody runs the futures. Size for the dependency or use [[CompletableFuture]] composition.
> - **Lost exceptions**: `submit` + never `get`. Wrap tasks or always collect futures.
> - **Unnamed threads** make `jstack` useless. Always pass a `ThreadFactory`.
> - **Forgetting shutdown**: non-daemon pool threads keep the JVM alive after `main` ends; in Kubernetes the pod never drains gracefully.

## How it shows up in Spring Boot services

- Spring's `ThreadPoolTaskExecutor` wraps `ThreadPoolExecutor`; its default `queueCapacity` is `Integer.MAX_VALUE`, so `maxPoolSize` is decorative until you set a capacity. `@Async` uses the bean named `applicationTaskExecutor`.
- Kafka: each `@KafkaListener` container has `concurrency` consumer threads, one per partition at most; handing records to another pool breaks ordering and offset semantics unless you commit after the pool finishes ([[Blocking Queues & Producer-Consumer]]).
- HikariCP: more worker threads than `maximumPoolSize` connections just means threads queue inside Hikari; the pool, not the executor, is the throughput ceiling.
- `spring.threads.virtual.enabled=true` (Boot 3.2+) replaces the Tomcat and application task executors with virtual-thread-per-task executors; pool sizing stops being the question and the limiting resource (connections, downstream rate) must be guarded with a `Semaphore` instead ([[Virtual Threads]]).

## Interview script

"I will not spawn threads in the domain classes; a scheduler or service will own an `ExecutorService`. I size it for the bottleneck — CPU count if the work computes, downstream capacity if it waits — with a bounded queue and caller-runs rejection so overload slows callers instead of growing the heap. Tasks return `Future`s so results and exceptions flow back without shared mutable collectors." They are checking that you know the four knobs, the unbounded-queue trap, and that you separate task definition (Command) from execution policy (Executor). Follow-ups: "What happens when the queue is full?", "How do you stop the pool cleanly?", "Why might `maximumPoolSize` never be reached?"

## Spot the bug

```java
// snippet
ExecutorService pool = Executors.newFixedThreadPool(8);
for (Order o : orders) {
    pool.submit(() -> process(o));      // bug 1: exceptions vanish into unread Futures
}
// bug 2: pool.shutdown() never called; bug 3: unbounded queue under a burst
```

Fix: keep the `Future`s and `get()` them (or use `execute` with an uncaught handler), build the pool with a bounded `ArrayBlockingQueue` and `CallerRunsPolicy`, and shut it down in a `@PreDestroy` / `finally`.

## Related

### Prerequisites
- [[Java Memory Model & Happens-Before]] — the edge `submit` gives you

### Builds on this
- [[Blocking Queues & Producer-Consumer]] — the work queue inside the pool
- [[CompletableFuture]] — composing tasks without blocking a pool thread
- [[Virtual Threads]] — when pools stop being the unit of sizing
- [[ThreadLocal & Context Propagation]] — what leaks between tasks on a reused thread
- [[Deadlock, Livelock & Starvation]] — pool-within-pool deadlocks

### Problems that use it
- [[Design a Job Scheduler]]
- [[Design a Pub-Sub System]]
- [[Design an Elevator System]]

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
- [ ] What are the core, max and queue settings of every executor in my services, and which of them have an unbounded queue?
- [ ] Which of my `@Async` methods are ever waited on from inside another `@Async` method?
