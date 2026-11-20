---
title: Virtual Threads
type: concept
category: Concurrency
tags: [concept, concurrency, virtual-threads, loom]
aliases: [Project Loom, Virtual threads in LLD, newVirtualThreadPerTaskExecutor, Pinning]
priority: medium
status: not-started
confidence: 1
week: 7
last_reviewed:
next_review:
related: ["[[Threads & Executors]]", "[[Blocking Queues & Producer-Consumer]]", "[[CompletableFuture]]", "[[ThreadLocal & Context Propagation]]", "[[synchronized & Intrinsic Locks]]", "[[Thread-Safe Class Design]]", "[[Design a Pub-Sub System]]", "[[Design a Job Scheduler]]"]
summary: "Virtual threads (final in Java 21) are cheap JVM-scheduled threads that park instead of blocking a carrier, so 'one thread per task' becomes the right design for I/O-bound work — a consumer per partition, a handler per request, a fetch per downstream — without pools, queues or callbacks; they change the LLD answer for anything that waits (write blocking code, do not pool virtual threads, bound concurrency with a semaphore) and not the answer for anything that computes or for shared-state correctness, where locks and atomics are needed exactly as before; the traps are pinning on synchronized (fixed in Java 24), ThreadLocal explosion and unbounded fan-out."
created: 2026-11-10
updated: 2026-11-10
---

# Virtual Threads

> [!abstract] In one sentence
> A virtual thread is a thread whose stack lives on the heap and whose blocking operations unmount it from the OS carrier thread, so a million of them can wait on sockets at once — which means an LLD design for I/O can go back to one blocking thread per task (`Executors.newVirtualThreadPerTaskExecutor()`), must still protect shared state exactly as before, should bound fan-out with a `Semaphore` rather than a pool size, and must avoid `synchronized` around blocking calls on Java 21 (pinning) and large `ThreadLocal` caches.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A pub-sub system has 10,000 subscribers each waiting on its own queue. With platform threads, what is the design (and its cost)? With virtual threads, what changes in the design and what does *not* change? Then: does a virtual thread make your LRU cache's lock unnecessary?

## Definition

- **Virtual thread** — `Thread.ofVirtual().start(task)` / `Executors.newVirtualThreadPerTaskExecutor()`: a `java.lang.Thread` scheduled by the JVM on a small pool of **carrier** platform threads (a ForkJoinPool sized to the cores). When it blocks (socket read, `sleep`, `BlockingQueue.take`, `Lock.lock`), it is **unmounted**: its stack is copied to the heap and the carrier runs another virtual thread. Cost per thread: hundreds of bytes to a few KB, not the 1 MB stack of a platform thread.
- **Pinning** — a virtual thread that cannot unmount: inside a `synchronized` block/method on Java 21–23, or during a native call. A pinned thread holds its carrier; enough of them and the carriers are exhausted. Java 24 (JEP 491) removes the `synchronized` pinning; `ReentrantLock` never pinned.
- **Not pooled** — virtual threads are cheap to create and are meant to be created per task; a pool of virtual threads is a mistake. Concurrency is bounded with a `Semaphore`, not with a pool size.
- **Same memory model, same locks** — a virtual thread is a thread: data races, atomics, locks, happens-before all apply unchanged. What changes is the *cost of blocking*, not the rules of sharing.
- **Structured concurrency** (`StructuredTaskScope`, still preview through Java 27) and **scoped values** (final in 25) are the companions: fork subtasks on virtual threads, join with a deadline, carry context without `ThreadLocal`.

## Problem solved

Thread-per-request did not scale past a few thousand concurrent waits, so servers moved to pools (queueing, tuning, starvation) or to async callbacks and reactive pipelines (hard to read, hard to debug, stack traces gone). Virtual threads restore the simple design — blocking code, one thread per unit of concurrency — at the scale that previously required reactive code. For LLD, the questions "how many threads?" and "what is the queue depth?" turn into "what bounds the fan-out?" and "what is the shared state?"

## How it works

```mermaid
flowchart LR
    t1["virtual thread A<br/>runs on carrier 1"] -->|"blocks on socket"| park["unmount: stack to heap,<br/>carrier 1 freed"]
    park --> t2["virtual thread B<br/>mounts on carrier 1"]
    io["I/O completes"] -->|"A becomes runnable"| sched["scheduler queues A"]
    sched --> t3["A mounts on any free carrier,<br/>stack restored, continues after the read"]
    pin["synchronized(lock) { socket.read() }<br/>on Java 21-23"] -.->|"pinned: cannot unmount"| hog["carrier held — avoid, use ReentrantLock"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Virtual Threads — How it works.excalidraw]]
> [[Virtual Threads — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## The race

Nothing about virtual threads removes races; the one they *invite* is unbounded fan-out that exhausts a downstream or a connection pool:

```mermaid
sequenceDiagram
    participant H as request handler
    participant V as 50,000 virtual threads
    participant P as DB pool (20 connections)
    H->>V: one virtual thread per item (no bound)
    V->>P: 50,000 concurrent getConnection()
    P-->>V: 20 served, 49,980 queued on the pool
    Note over V,P: cheap threads, expensive resources — bound with a Semaphore sized to the pool, not with thread count
```

## Fix it

```java
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

final class BoundedFanOut {                                             // one virtual thread per item, concurrency bounded by permits
    private final Semaphore dbPermits = new Semaphore(20);               // sized to the real resource (the connection pool)
    private final AtomicInteger peak = new AtomicInteger(), inFlight = new AtomicInteger();

    List<String> enrichAll(List<String> ids) throws Exception {
        try (ExecutorService vt = Executors.newVirtualThreadPerTaskExecutor()) {
            List<Future<String>> fs = new ArrayList<>();
            for (String id : ids) fs.add(vt.submit(() -> enrich(id)));    // 10,000 submissions are fine: threads are cheap
            List<String> out = new ArrayList<>();
            for (Future<String> f : fs) out.add(f.get(10, TimeUnit.SECONDS));
            return out;
        }                                                                // close() waits for all tasks
    }

    private String enrich(String id) throws InterruptedException {
        dbPermits.acquire();                                             // the bound: at most 20 touch the "database" at once
        try {
            int now = inFlight.incrementAndGet(); peak.accumulateAndGet(now, Math::max);
            Thread.sleep(Duration.ofMillis(5));                          // blocking I/O: the virtual thread parks, the carrier is free
            return id + ":enriched";
        } finally { inFlight.decrementAndGet(); dbPermits.release(); }
    }
    int peak() { return peak.get(); }
}

final class SubscriberLoop {                                             // pub-sub: one virtual thread per subscriber, blocking take()
    private final BlockingQueue<String> inbox = new LinkedBlockingQueue<>();
    private final List<String> received = Collections.synchronizedList(new ArrayList<>());
    private final Thread loop;
    SubscriberLoop(String name) {
        loop = Thread.ofVirtual().name("sub-" + name).start(() -> {
            try { while (true) { String m = inbox.take(); if (m.equals("<stop>")) return; received.add(m); } }   // parks on take(): costs nothing
            catch (InterruptedException e) { Thread.currentThread().interrupt(); }
        });
    }
    void deliver(String m) { inbox.add(m); }
    List<String> stop() throws InterruptedException { inbox.add("<stop>"); loop.join(); return received; }
}

class Demo {
    static void run() throws Exception {
        BoundedFanOut f = new BoundedFanOut();
        List<String> ids = new ArrayList<>(); for (int i = 0; i < 2_000; i++) ids.add("id" + i);
        long t0 = System.currentTimeMillis();
        List<String> out = f.enrichAll(ids);
        System.out.println(out.size() + " enriched in " + (System.currentTimeMillis() - t0) + " ms, peak concurrency " + f.peak());   // ~500 ms, peak 20

        List<SubscriberLoop> subs = new ArrayList<>();
        for (int i = 0; i < 10_000; i++) subs.add(new SubscriberLoop("s" + i));   // 10,000 parked threads: fine
        for (SubscriberLoop s : subs) s.deliver("hello");
        int total = 0; for (SubscriberLoop s : subs) total += s.stop().size();
        System.out.println(total + " messages received by 10000 virtual-thread subscribers");
    }
}
```

## Java example

The pinning trap on Java 21 and its fix — the same critical section with `synchronized` pins the carrier while waiting; with `ReentrantLock` the virtual thread parks and the carrier moves on:

```java
import java.time.Duration;
import java.util.concurrent.*;
import java.util.concurrent.locks.*;

final class Gateway {
    private final ReentrantLock lock = new ReentrantLock();              // never pins; synchronized would, on 21-23
    private int calls;

    String call(String payload) throws InterruptedException {
        lock.lock();
        try {
            calls++;
            Thread.sleep(Duration.ofMillis(20));                          // blocking inside the critical section: parks, carrier released
            return "ok:" + payload;
        } finally { lock.unlock(); }
    }
    int calls() { return calls; }
}

final class PinningDemo {
    static void run() throws Exception {
        Gateway g = new Gateway();
        try (ExecutorService vt = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 100; i++) { final int n = i; vt.submit(() -> g.call("p" + n)); }
        }
        System.out.println(g.calls() + " calls serialised by the lock without pinning carriers");
        // diagnose pinning on 21: -Djdk.tracePinnedThreads=full prints a stack trace whenever a virtual thread pins
    }
}
```

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Virtual thread per task for I/O | blocking code, stack traces, no callback pyramid, millions of waits | nothing for CPU-bound work (carriers = cores); must bound fan-out yourself |
| `Semaphore` bound instead of pool size | the bound matches the scarce resource | a new habit: "how many threads" becomes "how many permits" |
| `ReentrantLock` over `synchronized` (21–23) | no pinning | slightly more code; on 24+ `synchronized` is fine again |
| Blocking queues between stages | simple back-pressure | per-stage threads still need bounds |
| Still using a platform pool for CPU work | predictable parallelism | two executors to reason about |

## Pitfalls

> [!warning] What goes wrong
> - Pooling virtual threads (`newFixedThreadPool` of virtual threads): defeats the point and caps concurrency arbitrarily.
> - Unbounded fan-out into a bounded resource (database pool, downstream rate limit, memory): the thread is free, the resource is not.
> - `synchronized` around blocking I/O on Java 21–23: pinned carriers, throughput collapse under load; `-Djdk.tracePinnedThreads` to find it.
> - `ThreadLocal` caches per thread (an `ObjectMapper` or a `SimpleDateFormat` per thread) × a million threads = a million copies; use shared thread-safe instances or scoped values.
> - Assuming "no pool means no limits": a virtual thread that spins on CPU still occupies a carrier; CPU-bound work belongs on a sized platform pool.
> - Expecting virtual threads to fix races: an LRU, a counter, a seat hold need the same atomics and locks.
> - Deep recursion or huge frames: stacks are on the heap and grow; thousands of deep stacks are real memory.

## How it shows up in Spring Boot services

`spring.threads.virtual.enabled=true` (Boot 3.2+) runs Tomcat request handling, `@Async`, `@Scheduled` and Kafka listener containers on virtual threads: thread-pool sizing questions disappear, Hikari pool size becomes the real bound (set it deliberately), and any `synchronized` around JDBC or HTTP calls must be reviewed on Java 21. For a Kafka consumer with many partitions, a virtual thread per partition processing loop is the natural design; for SQS, a virtual thread per in-flight message with a semaphore matching the downstream's capacity.

## Interview script

"Subscribers wait on their own queues, so each one is a virtual thread blocked on `take()` — ten thousand of them cost megabytes, not gigabytes, and the code is a plain loop. Nothing about shared state changes: the topic's subscriber list is a `CopyOnWriteArrayList`, the message counters are atomics. Fan-out into the database is bounded by a `Semaphore` sized to the pool, not by a thread pool. On Java 21 I'd use `ReentrantLock` rather than `synchronized` around any blocking call to avoid pinning; on 24 that is no longer an issue." Then the honest line: "for CPU-bound work I would still size a platform pool to the cores."

## Spot the bug

```java
// snippet — three virtual-thread mistakes
ExecutorService vt = Executors.newFixedThreadPool(200, Thread.ofVirtual().factory());   // 1: a pool of virtual threads: caps at 200 for no reason
for (Order o : millionOrders) vt.submit(() -> { synchronized (gateway) { gateway.charge(o); } });   // 2: synchronized around blocking I/O: pins (21-23); 3: no bound on concurrent charges
static final ThreadLocal<ObjectMapper> MAPPER = ThreadLocal.withInitial(ObjectMapper::new);            // one mapper per virtual thread: a million mappers
```

> [!example]- The fix
> `newVirtualThreadPerTaskExecutor()`; a `ReentrantLock` or, better, no lock around the charge and a `Semaphore` sized to the gateway's rate; one shared `ObjectMapper` (it is thread-safe).

## Related

### Prerequisites
- [[Threads & Executors]] — platform threads, pools, and why they were sized
- [[Blocking Queues & Producer-Consumer]] — the hand-off virtual threads park on

### Builds on this
- [[CompletableFuture]] — fan-in of virtual-thread tasks
- [[ThreadLocal & Context Propagation]] — scoped values as the replacement
- [[synchronized & Intrinsic Locks]] — the pinning caveat

### Problems that use it
- [[Design a Pub-Sub System]] · [[Design a Job Scheduler]] · [[Design a Notification System]] (a thread per delivery)

## Personal understanding

> [!question] Explain it without the note
> Explain mounting and unmounting with a socket read, then list the three things virtual threads change in an LLD design and the three they do not.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw mount/unmount/pin
- [ ] I can name when NOT to use them (CPU-bound, pooled, with per-thread caches)
- [ ] I can write the bounded fan-out and the subscriber loop in five minutes
- [ ] I can explain pinning and the Java 24 change to a colleague

## Open questions
- [ ] Rewrite the fan-out with `StructuredTaskScope.ShutdownOnFailure` (preview) and compare cancellation on the first failure.
- [ ] With virtual threads on Tomcat, what is the new bottleneck in your service — Hikari, the downstream, or GC from a million stacks?
