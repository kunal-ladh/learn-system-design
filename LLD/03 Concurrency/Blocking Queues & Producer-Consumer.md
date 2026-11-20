---
title: Blocking Queues & Producer-Consumer
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [BlockingQueue, ArrayBlockingQueue, Producer-consumer, Backpressure, Poison pill]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
related: ["[[ReentrantLock & Conditions]]", "[[Threads & Executors]]", "[[synchronized & Intrinsic Locks]]", "[[Synchronizers — Latch, Barrier, Semaphore, Phaser]]", "[[Design a Pub-Sub System]]", "[[Design a Job Scheduler]]"]
summary: "A blocking queue is the hand-off point between threads that produce and threads that consume: put blocks when full, take blocks when empty, and the bound is the backpressure that stops a fast producer from exhausting memory — which makes it the one data structure behind thread pools, pub-sub, schedulers and every pipeline stage in a service."
created: 2026-11-04
updated: 2026-11-04
---

# Blocking Queues & Producer-Consumer

> [!abstract] In one sentence
> Put the shared state in a bounded `BlockingQueue` and let producers and consumers touch nothing else: the queue serialises the hand-off, carries the happens-before edge, and — because `put` blocks when full — turns "producer is faster" from an out-of-memory incident into a slower producer.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A hand-rolled queue uses `if (queue.isEmpty()) wait();` and `notify()`. Two consumers are waiting, a producer adds one item and calls `notify()`, and a second producer immediately adds another and calls `notify()`. Can both consumers wake and both find an item? Can one wake and find nothing?

## Definition

`BlockingQueue<E>` extends `Queue` with four behaviours per operation: throw (`add`/`remove`), return special value (`offer`/`poll`), block (`put`/`take`), and block with timeout (`offer(e, t, u)`/`poll(t, u)`). Implementations: `ArrayBlockingQueue` (bounded, one lock, two conditions, optional fairness), `LinkedBlockingQueue` (optionally bounded, separate put and take locks so producers and consumers do not contend), `SynchronousQueue` (zero capacity: a `put` waits for a `take` — a rendezvous), `PriorityBlockingQueue` (unbounded, ordered by comparator), `DelayQueue` (elements become available at a time — the heart of a scheduler), `LinkedTransferQueue`. A `put` happens-before the `take` that returns the same element ([[Java Memory Model & Happens-Before]]).

## Problem solved

Producer-consumer is the shape of almost every service: a Kafka listener produces records, workers consume; a request thread produces an event, a writer consumes it into a batch; a scheduler produces due jobs, a pool consumes them. Doing this with a plain list and `wait`/`notify` is a well-known minefield (lost wakeups, wrong-thread wakeups, missed `while`). The blocking queue packages the correct lock-and-two-conditions implementation ([[ReentrantLock & Conditions]]) and adds the property that matters in production: **a bound**. Without a bound, a slow consumer means unbounded memory growth and an OOM an hour later.

## How it works

```mermaid
flowchart LR
    subgraph sg1["Producers"]
        p1["Kafka listener thread"]
        p2["HTTP request thread"]
    end
    q[("ArrayBlockingQueue<br/>capacity 1000")]
    subgraph sg2["Consumers"]
        c1["worker 1"]
        c2["worker 2"]
        c3["worker N"]
    end
    p1 -->|"put: blocks when full"| q
    p2 -->|"offer(t): fail fast"| q
    q -->|"take: blocks when empty"| c1
    q -->|"take"| c2
    q -->|"poll(t): idle timeout"| c3
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Blocking Queues & Producer-Consumer — How it works.excalidraw]]
> [[Blocking Queues & Producer-Consumer — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Choosing the verb is the design decision: a Kafka listener should `put` (block, let `max.poll.interval.ms` and lag do the signalling); an HTTP handler should `offer` with a short timeout and return 429/503 rather than hang the user; a worker should `poll` with a timeout so it can check a shutdown flag.

**Shutdown** needs a protocol: a **poison pill** (a sentinel element each consumer recognises and re-enqueues for the next), or `executor.shutdown()` + interrupt which makes `take()` throw `InterruptedException`. Pick one and handle the other anyway.

## The race

The hand-rolled version with `if` and `notify`:

```mermaid
sequenceDiagram
    participant T1 as T1 (consumer)
    participant S as shared: list [], monitor
    participant T2 as T2 (consumer)
    T1->>S: if empty → wait()
    T2->>S: if empty → wait()
    Note over S: producer adds x, notify() wakes T1
    T1->>S: reacquire, remove() → x
    Note over S: producer adds y, notify() wakes… T1 is running, T2 wakes
    T2->>S: remove() → y (ok this time)
    Note over S: now: producer P2 waiting for space, consumer T2 waiting for item
    Note over S: a take frees space and notify() wakes another consumer, not P2
    Note over T1,T2: wrong waiter woken: P2 waits forever (lost wakeup)
```

With one wait set, `notify` picks *any* waiter — a consumer may wake a consumer. With `if` instead of `while`, a woken thread acts on a condition that another thread already consumed.

## Fix it

Do not write it: use `ArrayBlockingQueue`. If you must show the hand-written version in an interview, `while` plus two conditions is the only acceptable form (see [[ReentrantLock & Conditions]]). Here is the production shape, with a poison pill and clean shutdown:

```java
import java.util.*;
import java.util.concurrent.*;

record Job(long id, String payload) {
    static final Job POISON = new Job(-1, "");
}

class Pipeline {
    private final BlockingQueue<Job> queue;
    private final ExecutorService workers;
    private final int workerCount;

    Pipeline(int capacity, int workerCount) {
        this.queue = new ArrayBlockingQueue<>(capacity);      // the bound is the backpressure
        this.workerCount = workerCount;
        this.workers = Executors.newFixedThreadPool(workerCount);
        for (int i = 0; i < workerCount; i++) workers.submit(this::consume);
    }

    /** Producer side: block when full (use offer(t) for request threads). */
    void submit(Job job) throws InterruptedException { queue.put(job); }

    private void consume() {
        try {
            while (true) {
                Job job = queue.take();                        // blocks when empty
                if (job == Job.POISON) { queue.put(job); return; }   // pass the pill on
                handle(job);
            }
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();                // restore the flag, exit
        }
    }

    private void handle(Job job) { /* do work; exceptions must be caught per job */ }

    void shutdown() throws InterruptedException {
        queue.put(Job.POISON);                                 // one pill circulates
        workers.shutdown();
        workers.awaitTermination(30, TimeUnit.SECONDS);
    }
}
```

**Time** O(1) per hand-off · **Space** O(capacity). Note `handle` must swallow and log per-job exceptions; an uncaught one kills the worker loop silently inside `submit` ([[Threads & Executors]]).

## Java example

`DelayQueue` as a scheduler core — the structure behind [[Design a Job Scheduler]] and retry-with-backoff.

```java
import java.util.concurrent.*;

class DelayedTask implements Delayed {
    private final String name;
    private final long runAtNanos;

    DelayedTask(String name, long delayMs) {
        this.name = name;
        this.runAtNanos = System.nanoTime() + TimeUnit.MILLISECONDS.toNanos(delayMs);
    }

    @Override public long getDelay(TimeUnit unit) {
        return unit.convert(runAtNanos - System.nanoTime(), TimeUnit.NANOSECONDS);
    }

    @Override public int compareTo(Delayed other) {        // earliest first
        return Long.compare(runAtNanos, ((DelayedTask) other).runAtNanos);
    }

    String name() { return name; }
}

class RetryScheduler {
    private final DelayQueue<DelayedTask> due = new DelayQueue<>();

    void scheduleRetry(String job, int attempt) {
        long backoffMs = Math.min(60_000, 500L << attempt);  // exponential, capped
        due.put(new DelayedTask(job, backoffMs));            // unbounded: bound producers elsewhere
    }

    DelayedTask next() throws InterruptedException {
        return due.take();                                   // blocks until the head is due
    }
}
```

**Time** O(log n) insert, O(log n) take · **Space** O(pending). `DelayQueue` is unbounded; if producers can outrun the clock, cap pending retries with a `Semaphore` ([[Synchronizers — Latch, Barrier, Semaphore, Phaser]]).

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Correct hand-off with no custom locking | A queue is a buffer: it adds latency and hides a slow consumer until it is full |
| Backpressure from the bound | Choosing the bound is a capacity decision you must make and monitor |
| Decoupled producer and consumer rates | Ordering across consumers is lost; per-key ordering needs partitioning |
| `LinkedBlockingQueue` two-lock design scales | Unbounded by default: `new LinkedBlockingQueue<>()` is an OOM waiting to happen |

## Pitfalls

> [!warning] Common mistakes
> - **Unbounded queues.** `Executors.newFixedThreadPool` and Spring's `ThreadPoolTaskExecutor` default to unbounded. Set a capacity.
> - **Swallowing `InterruptedException`** in the consumer loop. Restore the flag or exit; otherwise shutdown hangs.
> - **One poison pill for N consumers** without re-enqueueing it: N − 1 consumers never stop.
> - **`add` instead of `put`/`offer`** on a bounded queue: `IllegalStateException: Queue full` under load.
> - **Exceptions inside the consumer loop** end the loop. Catch per item.
> - **Using the queue as the source of truth.** It lives in one pod's heap; a crash loses every element. Durable work belongs in Kafka/SQS/Postgres; the in-memory queue is for hand-off within one process.

## How it shows up in Spring Boot services

- Kafka → worker pool: the listener thread `put`s records into a bounded queue and the pool consumes. Commit offsets only after the batch is processed, or you acknowledge records you have not handled. If the queue fills, the listener blocks, poll stalls, and you must keep `max.poll.interval.ms` above the worst-case drain time or the consumer gets kicked out of the group.
- SQS long polling plus an in-process queue is the same shape; visibility timeout plays the `max.poll.interval.ms` role.
- A batching writer: request threads `offer` events to a queue, a single consumer drains up to N or until T ms and writes one Postgres batch over one HikariCP connection.
- `spring.threads.virtual.enabled=true`: you can afford one virtual thread per consumer, but the bound on the queue is still what protects the database; virtual threads remove the pool, not the need for backpressure.
- Spring Integration's `QueueChannel` and Reactor's `onBackpressureBuffer` are the same idea with different names.

## Interview script

"Publishers and subscribers do not call each other; publishers append to a bounded `BlockingQueue` per topic and a worker pool takes from it. The bound gives backpressure — a slow subscriber slows the publisher instead of growing the heap — and the queue's `put`/`take` gives the visibility guarantee so I need no extra locks on the message. For scheduling I'd use a `DelayQueue`; for shutdown, a poison pill or interrupt." Checked: you choose a bound, you know `put` vs `offer`, you have a shutdown story, and you know the in-memory queue is not durable. Follow-ups: "How do you preserve order per key?" (one queue per key or partition by hash), "What if the consumer throws?", "How would this change across pods?" (Kafka is the distributed blocking queue).

## Spot the bug

```java
// snippet
BlockingQueue<Event> q = new LinkedBlockingQueue<>();     // bug 1: unbounded
void onRequest(Event e) { q.add(e); }                      // bug 2: add throws if bounded later
void worker() {
    while (true) {
        Event e = q.take();                                // bug 3: InterruptedException unhandled
        process(e);                                        // bug 4: one exception kills the worker
    }
}
```

Fix: `new ArrayBlockingQueue<>(10_000)`; `q.offer(e, 50, MILLISECONDS)` returning 429 on false; catch `InterruptedException` and exit; wrap `process` in try/catch with logging.

## Related

### Prerequisites
- [[ReentrantLock & Conditions]] — the two-condition buffer inside `ArrayBlockingQueue`
- [[Threads & Executors]] — the pool that consumes

### Builds on this
- [[Synchronizers — Latch, Barrier, Semaphore, Phaser]] — bounding an unbounded queue with permits
- [[CompletableFuture]] — the non-blocking alternative for request/response
- [[Virtual Threads]] — one thread per consumer becomes affordable

### Problems that use it
- [[Design a Pub-Sub System]]
- [[Design a Job Scheduler]]
- [[Design a Logging Framework]]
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
- [ ] Which in-process queues in my services are unbounded, and what is the consumer's worst-case drain time against `max.poll.interval.ms`?
- [ ] How does each of my worker loops end on `SIGTERM` in Kubernetes — pill, interrupt, or not at all?
