---
title: "Virtual Threads"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Project Loom, JEP 444, Green threads, Carrier threads, Pinning]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Java 21]]", "[[Java 24]]", "[[Executors & Thread Pools]]", "[[Structured Concurrency & Scoped Values]]", "[[Virtual Threads in Spring Boot]]", "[[Locks & Atomics]]", "[[CompletableFuture]]", "[[HikariCP & Connection Pools]]", "[[Java Memory Model]]"]
summary: "Virtual threads (JEP 444, final in Java 21) are JVM-managed threads whose stacks live on the heap and that are mounted on a small pool of carrier platform threads only while running — a blocking call unmounts them instead of parking an OS thread — so a service can run millions of concurrent blocking tasks with thread-per-request code; the cost model is throughput for I/O-bound work, not speed, and the traps are pinning (fixed for synchronized in Java 24, JEP 491), thread-locals, and pools that still bound the real resources behind them."
created: 2026-11-04
updated: 2026-11-04
---

# Virtual Threads

> [!abstract] In one sentence
> A virtual thread is a cheap, heap-allocated continuation that the JDK schedules onto a handful of OS carrier threads and unmounts whenever it blocks, so you keep writing one-blocking-call-after-another code and get the scalability that previously required reactive frameworks — provided nothing pins the carrier and your bottleneck was waiting, not CPU.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A Boot 3.2 service sets `spring.threads.virtual.enabled=true`. Its HikariCP pool has 10 connections and each request does one 50 ms query. Does the switch raise the maximum requests per second? What does it change instead?

## Definition

A **virtual thread** is an instance of `java.lang.Thread` whose stack frames are stored in heap objects (stack chunks) rather than a fixed OS stack. It runs only when **mounted** on a **carrier**, a platform thread from a dedicated `ForkJoinPool` (default parallelism = `Runtime.availableProcessors()`, tunable with `-Djdk.virtualThreadScheduler.parallelism`, maximum pool size 256). When the virtual thread performs a blocking operation that the JDK knows how to intercept — socket I/O, `Thread.sleep`, `BlockingQueue.take`, `Lock.lock`, `Future.get`, file I/O via a compensating mechanism — the runtime copies its frames to the heap, **unmounts** it, and the carrier picks up another virtual thread. Virtual threads are always daemon threads, have no meaningful priority, and are never pooled: you create one per task and let it die. They were previewed in Java 19 (JEP 425) and 20 (JEP 436) and finalised in [[Java 21]] (JEP 444); [[Java 24]] (JEP 491) removed the pinning caused by `synchronized`.

## Problem solved

A platform thread costs ~1 MB of reserved stack, an OS scheduler entry and ~1 µs per context switch, so a service tops out at a few thousand threads — which is why Tomcat defaults to 200 and why a service doing slow downstream calls either queues requests or moves to non-blocking code (`WebClient`, reactive chains, callbacks) that is harder to write, debug and profile. Virtual threads keep the thread-per-request model, with its readable stack traces, exceptions and debugger behaviour, and make the thread cheap enough (a few hundred bytes plus the live frames) that the number of concurrent blocked requests is bounded by memory, not by OS threads. The problem solved is **blocking at scale**; nothing about a virtual thread makes a CPU-bound task faster.

## How it works

Creating a virtual thread allocates a `VirtualThread` object and a continuation. `start()` submits the continuation to the scheduler. A carrier runs it until it blocks; the blocking JDK method calls `yield` on the continuation, which freezes the frames into heap stack chunks and returns the carrier to the pool. When the I/O completes (the JDK uses a poller thread for sockets) the virtual thread is resubmitted, thawed lazily frame by frame, and continues on whichever carrier is free — possibly a different one, which is invisible to your code.

```mermaid
sequenceDiagram
    participant R as Request handler (VT)
    participant C as Carrier thread
    participant S as Scheduler (ForkJoinPool)
    participant K as Socket / poller
    S->>C: mount VT, run
    C->>R: execute until blocking call
    R->>K: socket read (would block)
    K-->>R: not ready
    R->>C: yield: freeze frames to heap
    C->>S: carrier free, take next VT
    K-->>S: data ready: resubmit VT
    S->>C: mount VT (any carrier), thaw frames
    C->>R: continue after the read
```

**Pinning.** A virtual thread cannot unmount while it holds a native frame (JNI), runs a class initialiser, or — before Java 24 — sits inside a `synchronized` block or method, because the monitor was tied to the carrier. A pinned thread that blocks takes its carrier with it; with 8 carriers, 8 pinned-and-blocked threads stall the whole scheduler. JEP 491 ([[Java 24]]) rewired monitors so `synchronized` and `Object.wait()` unmount like `ReentrantLock` does, and removed the `jdk.tracePinnedThreads` property; the JFR event `jdk.VirtualThreadPinned` remains the way to find pinning. On 21 the advice stands: replace `synchronized` around blocking calls with `ReentrantLock` ([[Locks & Atomics]]) and check JDBC drivers and client libraries for `synchronized` I/O paths.

**Thread-locals** work but are expensive at scale: a million virtual threads each holding an MDC map or a cached `SimpleDateFormat` is a million copies. [[Structured Concurrency & Scoped Values]] is the designed replacement. Thread dumps: `jcmd <pid> Thread.dump_to_file -format=json file` includes virtual threads grouped by their executor; the classic `Thread.print` does not list them.

## Code

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.*;

class VirtualThreadFacts {
    record Quote(String provider, long paise) {}

    // one virtual thread per task; the executor is closed (joined) by try-with-resources
    static List<Quote> fetchAll(List<Callable<Quote>> calls) throws InterruptedException {
        try (ExecutorService ex = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<Quote>> futures = ex.invokeAll(calls);
            List<Quote> out = new ArrayList<>();
            for (Future<Quote> f : futures) {
                try { out.add(f.get()); }
                catch (ExecutionException e) { /* one provider failed: skip it */ }
            }
            return out;
        }
    }

    static Thread named(Runnable r) {                         // Thread.Builder API (21)
        return Thread.ofVirtual().name("quote-", 0).unstarted(r);
    }

    // a resource that must be rate-limited still needs a real limiter: a Semaphore, not a pool
    private static final Semaphore DOWNSTREAM = new Semaphore(50);
    static Quote callProvider(Callable<Quote> c) throws Exception {
        DOWNSTREAM.acquire();
        try { return c.call(); } finally { DOWNSTREAM.release(); }
    }

    // Java 21: a lock that unmounts; synchronized would pin the carrier while blocked
    private static final ReentrantLock REFRESH = new ReentrantLock();
    static void refreshCache(Runnable slowIo) {
        REFRESH.lock();
        try { slowIo.run(); } finally { REFRESH.unlock(); }
    }

    static boolean isVirtual() { return Thread.currentThread().isVirtual(); }
}
```

**Spot the bug:** `ExecutorService pool = Executors.newFixedThreadPool(200, Thread.ofVirtual().factory());` — a bounded pool of virtual threads reintroduces the 200-thread ceiling and buys nothing; virtual threads are meant to be created per task. If you need to bound *a resource*, bound the resource with a `Semaphore` as above.

## Pitfalls

> [!warning] Common mistakes
> - Expecting latency or CPU gains. Throughput of *blocking* work improves; a CPU-bound loop runs on the same cores at the same speed, and extra scheduling adds a little overhead.
> - Pinning on Java 21: `synchronized` around a JDBC call, an HTTP call or a `BlockingQueue.take()` pins the carrier. Find it with the `jdk.VirtualThreadPinned` JFR event; fix with `ReentrantLock` or by upgrading to 24+.
> - Pooling virtual threads or caching them in a `ThreadLocal`. Both fight the design.
> - Unbounded fan-out: with no thread ceiling, one bad loop can open 100 000 connections to a downstream service. The backpressure that Tomcat's 200 threads provided for free must now be explicit (`Semaphore`, bulkhead, Hikari's pool).
> - Heavy `ThreadLocal` use: MDC, `SecurityContextHolder`, `RequestContextHolder` all still work, but the per-thread cost multiplies by concurrency.
> - `Thread.currentThread().getId()` or name as a key: virtual threads have no name by default and their ids are not reused in any useful way.
> - Deep recursion is fine (stack grows on the heap), but each live frame set is heap memory counted against `-Xmx`, not native stack.

## Performance notes

A parked virtual thread costs roughly its live frames plus ~1 KB of bookkeeping; a million idle ones fit in a few GB, versus a million platform threads which do not start. Mount/unmount is a few hundred nanoseconds, slower than a plain method call and faster than an OS context switch. The carrier pool defaults to the CPU count, so throughput equals the number of carriers divided by the *CPU* time per request; on a 1-CPU Kubernetes pod the scheduler has one carrier, which is still enough for thousands of blocked requests but is where `availableProcessors()` from cgroup quotas matters. Memory for stack chunks is allocated in the young generation and is GC-visible; a service with 50 000 concurrent requests sees that as allocation rate, not as thread count.

## How it shows up at work

The predict question's answer: no. With 10 Hikari connections and 50 ms per query the service does 200 queries per second whether the threads are virtual or not — the pool is the bottleneck ([[HikariCP & Connection Pools]]). What changes is that the other 10 000 requests wait cheaply in virtual threads instead of exhausting Tomcat's 200 threads and queueing at the acceptor, so timeouts become controllable and the thread pool stops being the thing that pages you. In Boot 3.2+ ([[Virtual Threads in Spring Boot]]) `spring.threads.virtual.enabled=true` switches Tomcat's executor, `@Async`, `@Scheduled` and the Kafka listener container threads to virtual threads; a Kafka consumer still processes one partition per listener thread, so the `concurrency` setting, not the thread type, decides parallelism. Where you must check for pinning on 21: older JDBC drivers, the AWS SDK v1 Apache client, and any `synchronized` cache loader in your own code. Datadog's profiler and JFR both show virtual threads; thread dumps from `kubectl exec jcmd` need the JSON format to include them.

## Interview questions

1. **What is a virtual thread?** A JDK-scheduled thread whose stack lives on the heap; it is mounted on a carrier platform thread only while running and unmounts when it blocks on JDK-intercepted operations.
2. **When does it help and when not?** Helps for high-concurrency *blocking* I/O workloads; no benefit for CPU-bound work, and a small overhead.
3. **What is pinning?** A virtual thread that cannot unmount (native frame, class initialiser, or `synchronized` before Java 24) blocks its carrier; JEP 491 in 24 fixed the `synchronized` case.
4. **Should virtual threads be pooled?** No; create one per task. Bound resources with semaphores or the resource's own pool.
5. **How do thread-locals behave?** They work but cost per thread; scoped values are the intended replacement for passing context.
6. **How many carriers are there?** A `ForkJoinPool` with parallelism = available processors by default; maximum 256 (compensation for pinned threads).
7. **How does Spring Boot enable them?** `spring.threads.virtual.enabled=true` since Boot 3.2 switches Tomcat, `@Async`, `@Scheduled` and listener containers.
8. **How do you find pinning in production?** The JFR event `jdk.VirtualThreadPinned` (the `jdk.tracePinnedThreads` property was removed in 24).

## Related

### Prerequisites
- [[Executors & Thread Pools]] — the platform-thread model virtual threads replace for blocking work
- [[Java Memory Model]] — happens-before is unchanged across mount/unmount

### Builds on this
- [[Structured Concurrency & Scoped Values]] — the APIs designed around cheap threads
- [[Virtual Threads in Spring Boot]] — what the Boot property switches
- [[Locks & Atomics]] — why `ReentrantLock` replaces `synchronized` on 21
- [[CompletableFuture]] — the async style virtual threads make optional
- [[HikariCP & Connection Pools]] — the pool that still bounds throughput
- [[Java 21]] and [[Java 24]] — JEP 444 and JEP 491

Sources: https://openjdk.org/jeps/444 · https://openjdk.org/jeps/491 · https://openjdk.org/jeps/425

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw mount / block / unmount / resubmit on a whiteboard
- [ ] I can name what pins a virtual thread on 21 and what changed in 24
- [ ] I can explain why a bounded pool of virtual threads is wrong and what to bound instead
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our services run with `spring.threads.virtual.enabled=true`, and did we check the `jdk.VirtualThreadPinned` event after enabling it?
- [ ] Does our JDBC driver version hold `synchronized` around socket reads?
