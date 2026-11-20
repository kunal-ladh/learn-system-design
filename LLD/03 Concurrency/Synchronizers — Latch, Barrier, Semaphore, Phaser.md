---
title: Synchronizers — Latch, Barrier, Semaphore, Phaser
type: concept
category: Concurrency
tags: [concept, concurrency, synchronizers]
aliases: [CountDownLatch, CyclicBarrier, Semaphore, Phaser, Exchanger, java.util.concurrent synchronizers]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
related: ["[[Threads & Executors]]", "[[ReentrantLock & Conditions]]", "[[Blocking Queues & Producer-Consumer]]", "[[CompletableFuture]]", "[[Thread-Safe Class Design]]", "[[Design a Rate Limiter]]", "[[Design a Job Scheduler]]", "[[Design an Elevator System]]"]
summary: "The four coordination tools you reach for before writing wait/notify by hand — CountDownLatch (wait once until N events happened: start-up gates, fan-out then join), CyclicBarrier (N threads wait for each other at a point, reusable: simulation rounds), Semaphore (N permits for a bounded resource: connection slots, concurrent downloads, a simple rate limit), Phaser (barrier with dynamic parties and phases) — each with the interleaving it prevents, the one it does not, and the Spring/JDK places you have already used them."
created: 2026-11-10
updated: 2026-11-10
---

# Synchronizers — Latch, Barrier, Semaphore, Phaser

> [!abstract] In one sentence
> Locks protect *state*; synchronizers coordinate *timing* — "wait until all N workers are ready" (latch), "everyone pause here until the group arrives, then go again" (barrier), "at most N of you in this section at once" (semaphore), "rounds with parties that join and leave" (phaser) — and knowing which one to name turns "I'd use threads" into a design the interviewer can picture.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A load test must start 100 requests at the same instant, then report when all have finished. Which synchronizer for the start, which for the end, and why is a `CountDownLatch` wrong for a *repeated* round?

## Definition

| Tool | Semantics | Reusable | Typical use |
|---|---|---|---|
| `CountDownLatch(n)` | `await()` blocks until `countDown()` has been called n times; then open forever | no | wait for N workers to finish; gate N threads on one "go" |
| `CyclicBarrier(n, action)` | each party calls `await()`; when the nth arrives, the optional action runs and all proceed; resets for the next round | yes | lock-step rounds (simulations, phased builds); fails all parties if one breaks (`BrokenBarrierException`) |
| `Semaphore(n, fair)` | `acquire()` takes a permit or blocks; `release()` returns one; `tryAcquire(timeout)` | n/a | bound concurrent access: N downloads, N connections, a crude rate limit, a resource pool |
| `Phaser` | barrier with dynamic registration (`register`/`arriveAndDeregister`) and numbered phases | yes | pipelines where parties come and go; replaces latch and barrier when both are needed |
| `Exchanger` | two threads swap objects at a rendezvous | yes | double-buffering between a producer and a consumer |

All of them establish happens-before: what a thread did before `countDown()`/`await()`/`release()` is visible to the thread that passes `await()`/`acquire()` ([[Java Memory Model & Happens-Before]]).

## Problem solved

Hand-rolled coordination with `wait`/`notify` and boolean flags is the classic source of missed signals and spurious-wakeup bugs; busy-wait loops burn CPU; "sleep a bit and check" is wrong under load. The synchronizers encode the common timing patterns correctly once, with memory visibility included.

## How it works

```mermaid
flowchart TD
    q{"what are you coordinating?"} -->|"wait once for N events"| latch["CountDownLatch"]
    q -->|"N parties meet repeatedly"| barrier["CyclicBarrier"]
    q -->|"at most N in a section"| sem["Semaphore"]
    q -->|"parties join/leave, phases"| phaser["Phaser"]
    q -->|"one result from one task"| fut["Future / CompletableFuture"]
    q -->|"hand-off of items"| bq["BlockingQueue"]
    q -->|"condition on shared state"| cond["Lock + Condition"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Synchronizers — Latch, Barrier, Semaphore, Phaser — How it works.excalidraw]]
> [[Synchronizers — Latch, Barrier, Semaphore, Phaser — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## The race

A fan-out that reads results before every worker has written — the "join" done with a sleep:

```mermaid
sequenceDiagram
    participant M as main
    participant W1 as worker 1
    participant W2 as worker 2
    M->>W1: start
    M->>W2: start
    W1-->>M: result[0] written
    M->>M: sleep(100 ms) then read results
    M->>M: reads result[1] = null
    W2-->>M: result[1] written (too late)
    Note over M,W2: a sleep is not a synchronizer — no happens-before, no guarantee of completion
```

## Fix it

```java
import java.util.*;
import java.util.concurrent.*;

final class FanOut {
    static List<String> fetchAll(List<String> urls) throws InterruptedException {
        String[] results = new String[urls.size()];
        CountDownLatch done = new CountDownLatch(urls.size());               // one count per worker
        ExecutorService pool = Executors.newFixedThreadPool(4);
        for (int i = 0; i < urls.size(); i++) {
            final int idx = i;
            pool.execute(() -> {
                try { results[idx] = "body of " + urls.get(idx); }
                finally { done.countDown(); }                                 // always, even on failure, or await() hangs
            });
        }
        boolean all = done.await(5, TimeUnit.SECONDS);                         // bounded wait; the latch's happens-before makes results visible
        pool.shutdown();
        if (!all) throw new IllegalStateException("timed out");
        return Arrays.asList(results);
    }
}

final class StartGate {                                                        // 100 threads released at one instant
    static long run(int threads) throws InterruptedException {
        CountDownLatch ready = new CountDownLatch(threads), go = new CountDownLatch(1), finished = new CountDownLatch(threads);
        for (int i = 0; i < threads; i++) {
            new Thread(() -> {
                ready.countDown();
                try { go.await(); } catch (InterruptedException e) { Thread.currentThread().interrupt(); return; }
                try { Thread.sleep(5); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
                finished.countDown();
            }).start();
        }
        ready.await();                                                         // everyone is parked at the gate
        long t0 = System.nanoTime();
        go.countDown();                                                        // all released together
        finished.await();
        return (System.nanoTime() - t0) / 1_000_000;
    }
}

class Demo {
    static void run() throws Exception {
        System.out.println(FanOut.fetchAll(List.of("a", "b", "c")));          // [body of a, body of b, body of c]
        System.out.println(StartGate.run(50) + " ms for 50 parallel 5 ms tasks");   // ~5-15 ms, not 250
    }
}
```

## Java example

Barrier for rounds, semaphore for a bounded resource, phaser for parties that leave:

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

final class Simulation {                                                      // each round: all elevators move one step, then the dispatcher reconciles
    static List<Integer> run(int elevators, int rounds) throws Exception {
        int[] floors = new int[elevators];
        List<Integer> log = Collections.synchronizedList(new ArrayList<>());
        CyclicBarrier barrier = new CyclicBarrier(elevators, () -> log.add(Arrays.stream(floors).sum()));   // runs once per round, after all arrive
        Thread[] ts = new Thread[elevators];
        for (int i = 0; i < elevators; i++) {
            final int id = i;
            ts[i] = new Thread(() -> {
                for (int r = 0; r < rounds; r++) {
                    floors[id] += id + 1;                                    // this elevator's step
                    try { barrier.await(); } catch (Exception e) { return; } // wait for the others; barrier resets for the next round
                }
            });
            ts[i].start();
        }
        for (Thread t : ts) t.join();
        return log;                                                           // [sum after round 1, sum after round 2, ...]
    }
}

final class BoundedDownloader {                                               // at most 3 concurrent downloads, the rest wait
    private final Semaphore permits = new Semaphore(3, true);                 // fair: FIFO, no starvation
    private final AtomicInteger inFlight = new AtomicInteger(), peak = new AtomicInteger();
    void download(String url) throws InterruptedException {
        permits.acquire();
        try {
            int now = inFlight.incrementAndGet(); peak.accumulateAndGet(now, Math::max);
            Thread.sleep(10);
        } finally { inFlight.decrementAndGet(); permits.release(); }         // always release, or the pool shrinks forever
    }
    int peak() { return peak.get(); }
}

final class PhasedPipeline {                                                  // parties can leave: a phaser does not break when one finishes early
    static int run() throws InterruptedException {
        Phaser phaser = new Phaser(1);                                        // main registers itself
        AtomicInteger phasesSeen = new AtomicInteger();
        for (int i = 0; i < 3; i++) {
            final int stages = i + 1;                                         // worker i participates in i+1 phases
            phaser.register();
            new Thread(() -> {
                for (int s = 0; s < stages; s++) { phasesSeen.incrementAndGet(); phaser.arriveAndAwaitAdvance(); }
                phaser.arriveAndDeregister();                                 // leaves without breaking the others
            }).start();
        }
        for (int phase = 0; phase < 3; phase++) phaser.arriveAndAwaitAdvance();
        phaser.arriveAndDeregister();
        return phasesSeen.get();                                              // 1 + 2 + 3 = 6 phase participations
    }
}
```

## Trade-offs

| Tool | You gain | You sacrifice |
|---|---|---|
| Latch | simplest fan-out/fan-in; bounded `await` | single use; forgetting `countDown` in a `finally` hangs the waiter |
| Barrier | lock-step rounds with a per-round action | one failure breaks the barrier for all; fixed party count |
| Semaphore | bounded concurrency without a pool; fairness optional | a permit is not a lock (no ownership); leaked permits on exceptions |
| Phaser | dynamic parties, phases, tiering | more API than most problems need |
| `CompletableFuture.allOf` | same fan-in with results and exceptions carried | needs an executor; see [[CompletableFuture]] |

## Pitfalls

> [!warning] What goes wrong
> - `countDown()` outside `finally`: an exception in a worker leaves the latch at 1 and `await()` waits forever (use a timeout).
> - Reusing a `CountDownLatch` for a second round: it never closes again — that is what `CyclicBarrier` is for.
> - `Semaphore.release()` without a matching `acquire()` *adds* a permit: the bound silently grows.
> - A semaphore as a mutex: no owner, so any thread can release it; use a lock when ownership matters.
> - Barrier parties that return early (exception, `return`) → `BrokenBarrierException` in everyone else; with Phaser, deregister instead.
> - Blocking on these from a thread pool whose threads are the ones you wait for: pool-induced deadlock ([[Deadlock, Livelock & Starvation]]).
> - Virtual threads: fine with all of them (they park, not pin) — but `synchronized` inside the section pins on Java 21 ([[Virtual Threads]]).

## How it shows up in Spring Boot services

`SmartLifecycle` start-up ordering and "readiness only after N caches warm" are latches in disguise; `Semaphore` is Resilience4j's bulkhead (`Bulkhead.of(name, config)` is a semaphore with metrics) and the simplest per-tenant concurrency limit (`@ConcurrencyLimit` in Framework 7 is a semaphore around a method); `CompletableFuture.allOf` is the latch you use for parallel downstream calls; Kafka's `KafkaConsumer` group rebalance is a barrier across consumers (join generation), which is why a slow member stalls all.

## Interview script

"The dispatcher simulation runs in rounds, so the elevators meet at a `CyclicBarrier` with a per-round action that reconciles the board; downloads are bounded by a fair `Semaphore(3)`; start-up waits on a `CountDownLatch` for the three caches to warm, with a timeout so a stuck cache fails loudly. I release permits and count down in `finally`." For a rate limiter follow-up: "a semaphore bounds *concurrency*, not *rate* — a token bucket is the rate limiter; a semaphore is the bulkhead."

## Spot the bug

```java
// snippet
CountDownLatch latch = new CountDownLatch(3);
for (int i = 0; i < 3; i++) pool.submit(() -> { work(); latch.countDown(); });   // 1: work() throws -> countDown skipped -> await hangs
latch.await();                                                                // 2: unbounded wait
for (int round = 0; round < 10; round++) { startWorkers(latch); latch.await(); }   // 3: a latch reused across rounds: round 2 never waits
Semaphore s = new Semaphore(1); s.release(); s.release();                      // 4: three permits now; it was meant as a mutex
```

> [!example]- The fix
> `try { work(); } finally { latch.countDown(); }`, `await(timeout)`, a `CyclicBarrier` for rounds, a `ReentrantLock` for mutual exclusion.

## Related

### Prerequisites
- [[Threads & Executors]] — where the parties run
- [[Java Memory Model & Happens-Before]] — why results are visible after `await`

### Builds on this
- [[CompletableFuture]] — fan-in with results
- [[Blocking Queues & Producer-Consumer]] — hand-off instead of rendezvous
- [[ReentrantLock & Conditions]] — when the condition is on your own state

### Problems that use it
- [[Design a Rate Limiter]] (semaphore as bulkhead, not limiter) · [[Design a Job Scheduler]] (latch for batch completion) · [[Design an Elevator System]] (barrier for simulation rounds)

## Personal understanding

> [!question] Explain it without the note
> For each of latch, barrier, semaphore and phaser, name one thing it guarantees and one thing people wrongly assume it guarantees.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can pick the synchronizer from the decision diagram without looking
- [ ] I can name when NOT to use a semaphore (as a mutex, as a rate limiter)
- [ ] I can write the start-gate and the bounded downloader in five minutes
- [ ] I can explain Kafka rebalancing as a barrier to a colleague

## Open questions
- [ ] Replace the latch fan-out with `CompletableFuture.allOf` and `StructuredTaskScope` (preview): which handles a failing worker best?
- [ ] Does a `Semaphore` with virtual threads make a thread pool unnecessary for bounding concurrent I/O?
