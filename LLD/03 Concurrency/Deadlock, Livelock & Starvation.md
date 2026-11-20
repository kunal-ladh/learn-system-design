---
title: Deadlock, Livelock & Starvation
type: concept
category: Concurrency
tags: [concept, concurrency, deadlock]
aliases: [Deadlock, Livelock, Starvation, Lock ordering, Coffman conditions]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[synchronized & Intrinsic Locks]]", "[[ReentrantLock & Conditions]]", "[[Thread-Safe Class Design]]", "[[Concurrency in LLD Interviews]]", "[[Threads & Executors]]", "[[Design Splitwise]]", "[[Design a Stock Exchange]]", "[[Design an Elevator System]]"]
summary: "Deadlock is two threads each holding a lock the other needs (transfer A→B meets transfer B→A), livelock is two threads endlessly yielding to each other without progress (both retrying a CAS in lockstep, both backing off and retrying), starvation is a thread that is ready but never scheduled or never wins the lock (unfair locks, writer starvation under readers, priority inversion); the cures are a global lock order (by id, by System.identityHashCode with a tie-breaker), tryLock with timeout and back-off with jitter, fair locks or bounded queues, and — best — designs that take one lock at a time."
created: 2026-11-10
updated: 2026-11-10
---

# Deadlock, Livelock & Starvation

> [!abstract] In one sentence
> All three are failures of *progress*, not of correctness: deadlock when two lock holders wait on each other forever (fix: never take two locks except in one global order, or `tryLock` with a timeout and release what you hold), livelock when threads keep reacting to each other without ever finishing (fix: randomised back-off), starvation when a ready thread never gets the lock or the CPU (fix: fair locks, bounded work, no long critical sections) — and the question to answer on the whiteboard is "where do I hold two locks at once?"

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `transfer(from, to, amount)` locks `from` then `to`. Two threads run `transfer(A, B)` and `transfer(B, A)` at the same time. Draw the interleaving that hangs, then name the one-line rule that makes it impossible — without a timeout.

## Definition

- **Deadlock** — a cycle of threads each holding a resource the next one waits for. The four Coffman conditions must all hold: mutual exclusion, hold-and-wait, no preemption, circular wait. Breaking any one prevents it; *circular wait* is the one you break with lock ordering, *hold-and-wait* with `tryLock`-all-or-release.
- **Livelock** — threads are not blocked but make no progress: two polite threads each releasing their lock so the other can proceed, both retrying at the same moment; CAS loops that keep failing against each other; retry storms that collide in lockstep. Fix: randomised back-off so they desynchronise, or a single arbiter.
- **Starvation** — a runnable thread never gets what it needs: an unfair lock always handed to a newcomer, readers that never let a writer in on a `ReadWriteLock`, a low-priority thread, a consumer stuck behind an unbounded producer. Fix: fairness (`new ReentrantLock(true)` at a throughput cost), bounded queues, write-preferring locks, avoid long critical sections.
- **Lock ordering** — when two locks must be held, every thread acquires them in the same global order (by account id; by `System.identityHashCode` with a tie-break lock for collisions). Then circular wait is impossible.

## Problem solved

A transfer service that hangs under load once a week; an exchange's order book that stops matching when two symbols' locks cross; an elevator dispatcher that freezes because the dispatcher locks a car while the car's arrival callback locks the dispatcher. These do not show in tests (timing) and show in production as "everything is stuck, CPU idle" — the thread dump has two threads in `BLOCKED` pointing at each other.

## How it works

```mermaid
flowchart TD
    q{"does any method hold two locks?"} -->|"no"| safe["no deadlock possible:<br/>the best design"]
    q -->|"yes"| order{"same global order<br/>for everyone?"}
    order -->|"yes"| ok["circular wait impossible"]
    order -->|"cannot order (dynamic)"| trylock["tryLock all with timeout —<br/>release everything on failure, back off with jitter"]
    trylock --> live{"retries colliding?"}
    live -->|"yes"| jitter["randomised back-off"]
    live -->|"no"| ok
    ok --> starve{"a thread never wins?"}
    starve -->|"yes"| fair["fair lock / bounded queue /<br/>shorter critical sections"]
    starve -->|"no"| done["document the order"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Deadlock, Livelock & Starvation — How it works.excalidraw]]
> [[Deadlock, Livelock & Starvation — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## The race

```mermaid
sequenceDiagram
    participant T1 as T1 transfer(A, B)
    participant A as lock A
    participant B as lock B
    participant T2 as T2 transfer(B, A)
    T1->>A: lock A (held)
    T2->>B: lock B (held)
    T1->>B: lock B — waits for T2
    T2->>A: lock A — waits for T1
    Note over T1,T2: circular wait — both BLOCKED forever, no exception, no log line
```

## Fix it

Lock ordering by a total order on the resources, with a tie-break for equal keys, plus the `tryLock` variant for when the set of locks is not known in advance:

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.*;

final class Account {
    final String id; private long balance; final ReentrantLock lock = new ReentrantLock();
    Account(String id, long balance) { this.id = id; this.balance = balance; }
    long balance() { return balance; }
    void debit(long amt) { if (amt > balance) throw new IllegalStateException("insufficient"); balance -= amt; }
    void credit(long amt) { balance += amt; }
}

final class Transfers {
    static void transfer(Account from, Account to, long amount) {        // ordered locking: circular wait impossible
        Account first = from.id.compareTo(to.id) < 0 ? from : to;        // total order by id; ids are unique so no ties
        Account second = first == from ? to : from;
        first.lock.lock();
        try {
            second.lock.lock();
            try { from.debit(amount); to.credit(amount); }
            finally { second.lock.unlock(); }
        } finally { first.lock.unlock(); }
    }

    static boolean transferWithTimeout(Account from, Account to, long amount, long timeoutMs) throws InterruptedException {   // when ordering is impossible
        long deadline = System.nanoTime() + timeoutMs * 1_000_000;
        Random rnd = ThreadLocalRandom.current();
        while (System.nanoTime() < deadline) {
            if (from.lock.tryLock()) {
                try {
                    if (to.lock.tryLock()) {
                        try { from.debit(amount); to.credit(amount); return true; }
                        finally { to.lock.unlock(); }
                    }
                } finally { from.lock.unlock(); }                           // hold-and-wait broken: release what we hold
            }
            Thread.sleep(rnd.nextInt(1, 5));                                 // jitter: prevents the livelock of two polite retriers
        }
        return false;
    }
}

class Demo {
    static void run() throws Exception {
        Account a = new Account("A", 1_000_000), b = new Account("B", 1_000_000);   // large enough that neither side can run dry mid-test
        ExecutorService pool = Executors.newFixedThreadPool(2);
        Future<?> f1 = pool.submit(() -> { for (int i = 0; i < 10_000; i++) Transfers.transfer(a, b, 1); });
        Future<?> f2 = pool.submit(() -> { for (int i = 0; i < 10_000; i++) Transfers.transfer(b, a, 1); });
        f1.get(); f2.get(); pool.shutdown();
        System.out.println(a.balance() + " " + b.balance());              // 1000000 1000000, and it terminated
    }
}
```

## Java example

Starvation and its cure — an unfair lock lets a tight loop keep re-acquiring while a waiter starves; a fair lock hands it over in arrival order (and costs throughput, so use it only when starvation is observed):

```java
import java.util.concurrent.*;
import java.util.concurrent.locks.*;

final class FairnessDemo {
    static long holdCount(boolean fair) throws Exception {
        ReentrantLock lock = new ReentrantLock(fair);
        long[] counts = new long[2];
        Thread[] ts = new Thread[2];
        for (int t = 0; t < 2; t++) {
            final int id = t;
            ts[t] = new Thread(() -> {
                long end = System.nanoTime() + 200_000_000L;               // 200 ms of contention
                while (System.nanoTime() < end) { lock.lock(); try { counts[id]++; } finally { lock.unlock(); } }
            });
        }
        for (Thread t : ts) t.start();
        for (Thread t : ts) t.join();
        return Math.min(counts[0], counts[1]) * 100 / Math.max(1, Math.max(counts[0], counts[1]));   // share of the slower thread, in percent
    }
    static void run() throws Exception {
        System.out.println("unfair: slower thread got " + holdCount(false) + "% of the faster one's acquisitions");
        System.out.println("fair:   slower thread got " + holdCount(true) + "%");   // close to 100; total throughput much lower
    }
}
```

Detecting a deadlock in a running JVM: `jcmd <pid> Thread.print` (or `jstack`) prints "Found one Java-level deadlock" with the cycle; `ThreadMXBean.findDeadlockedThreads()` does it programmatically for a health check.

## Trade-offs

| Remedy | You gain | You sacrifice |
|---|---|---|
| One lock at a time (design) | Deadlock impossible by construction | Coarser lock or re-modelled operations (transfer as two steps + ledger) |
| Global lock order | Deadlock-free with fine-grained locks | Every acquisition site must follow it; dynamic sets need sorting first |
| `tryLock` with timeout | Works for dynamic lock sets; bounded wait | Retries, livelock risk without jitter, failure must be handled |
| Fair locks | No starvation | 2–10× lower throughput under contention |
| Bounded queues | Producers cannot starve consumers of memory | Back-pressure must be handled (block, drop, reject) |

## Pitfalls

> [!warning] What goes wrong
> - Locking by `System.identityHashCode` without a tie-break: two objects can share a hash; take a third "tie" lock when equal.
> - Ordering by a mutable key (a name that can change) — order by an immutable id.
> - Calling out of a locked region into code you do not control (a listener, a callback) that takes its own lock — the classic dispatcher/elevator cycle. Publish events after releasing the lock.
> - `synchronized` on a public object: callers can lock it too, forming a cycle you cannot see from inside the class.
> - `tryLock` loops without back-off: two threads fail and retry in lockstep forever (livelock).
> - `ReadWriteLock` with constant readers: writers starve unless the implementation is write-preferring (`ReentrantReadWriteLock` is roughly fair to writers in fair mode; in non-fair mode a steady stream of readers can starve them).
> - Thread pools where tasks submit sub-tasks to the same bounded pool and wait for them: pool-induced deadlock (all threads waiting, none free to run the sub-tasks).

## How it shows up in Spring Boot services

Row-level deadlocks in Postgres/MySQL when two transactions update the same rows in opposite orders — the database detects the cycle and kills one transaction (`DeadlockLoserDataAccessException`); the cure is the same lock ordering, applied to `SELECT … FOR UPDATE` order or to `UPDATE` statement order (sort ids). Hikari pool starvation: all connections held by threads waiting on a lock or a slow downstream, so unrelated requests time out — a pool-induced deadlock across resources. `@Async` tasks that call back into a `synchronized` singleton while the caller holds that lock and waits on the future.

## Interview script

"The transfer takes two account locks, so I take them in id order — then no two threads can wait on each other in a cycle. I release the lock before publishing the `TransferCompleted` event so listeners cannot form a cycle with us. If the set of locks were dynamic I'd `tryLock` all with a timeout, release everything on failure, and back off with jitter to avoid livelock. For the database version the same rule holds: update rows in sorted id order so Postgres never sees a cycle." If asked about starvation: "a fair lock if one caller is measured to starve; otherwise I keep critical sections short enough that it does not happen."

## Spot the bug

```java
// snippet — the dispatcher / elevator cycle
class Dispatcher {
    synchronized void hallCall(int floor) { Elevator e = pick(floor); e.goTo(floor); }      // holds Dispatcher lock, calls into Elevator
    synchronized void arrived(Elevator e, int floor) { /* update tables */ }
}
class Elevator {
    synchronized void goTo(int floor) { /* move */ dispatcher.arrived(this, floor); }      // holds Elevator lock, calls into Dispatcher
}
// T1: hallCall -> holds Dispatcher, waits for Elevator; T2: a car finishing a trip -> holds Elevator, waits for Dispatcher
```

> [!example]- The fix
> Never call out while holding a lock: `hallCall` picks the car under the lock, releases, then calls `goTo`; `goTo` moves under its lock, releases, then reports `arrived`. Or make the elevator's state an `AtomicReference` and the dispatcher's tables a `ConcurrentHashMap` so neither method needs a monitor.

## Related

### Prerequisites
- [[synchronized & Intrinsic Locks]] and [[ReentrantLock & Conditions]] — the locks involved
- [[Threads & Executors]] — pool-induced deadlock

### Builds on this
- [[Thread-Safe Class Design]] — choosing the smallest lock avoids the second lock
- [[Concurrency in LLD Interviews]] — "I take locks in a fixed order"

### Problems that use it
- [[Design Splitwise]] (transfers between balances) · [[Design a Stock Exchange]] (two order books) · [[Design an Elevator System]] (dispatcher/car cycle)

## Personal understanding

> [!question] Explain it without the note
> Draw the transfer deadlock, write the ordered-lock version from memory, and explain why jitter prevents livelock in the `tryLock` version.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can name the four Coffman conditions and which one lock ordering breaks
- [ ] I can name when NOT to use fair locks
- [ ] I can write ordered locking and tryLock-with-backoff in five minutes
- [ ] I can read a thread dump's "Found one Java-level deadlock" section

## Open questions
- [ ] How would you detect a deadlock in production automatically (`ThreadMXBean`) and what should the service do when it finds one?
- [ ] For a transfer that touches N accounts, what is the cost of sorting versus a single global transfer lock at your throughput?
