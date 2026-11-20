---
title: ReentrantLock & Conditions
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [ReentrantLock, Condition, tryLock, Lock interface]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[synchronized & Intrinsic Locks]]", "[[ReadWriteLock & StampedLock]]", "[[Blocking Queues & Producer-Consumer]]", "[[Deadlock, Livelock & Starvation]]", "[[Thread-Safe Class Design]]", "[[Design BookMyShow]]"]
summary: "ReentrantLock is synchronized as an object: the same mutual exclusion and memory edge, plus tryLock with a timeout, interruptible acquisition, optional fairness and any number of Condition wait-sets — bought at the price of remembering unlock() in a finally and of a lock that is invisible to the language."
created: 2026-11-04
updated: 2026-11-04
---

# ReentrantLock & Conditions

> [!abstract] In one sentence
> Reach for `ReentrantLock` when `synchronized` cannot express what you need — "wait at most two seconds for this seat", "wake only the consumers, not the producers", "let the caller cancel while waiting" — and pay for it by writing `lock()` before `try` and `unlock()` in `finally`, every time.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A bounded buffer uses one `ReentrantLock` and one `Condition`. A producer adds an item and calls `signal()`. Which thread wakes up — a consumer, or possibly another producer that was waiting for space? What breaks if it is the wrong one?

## Definition

`java.util.concurrent.locks.Lock` is the interface; `ReentrantLock` the standard implementation, built on `AbstractQueuedSynchronizer` (AQS): a CAS-managed `state` integer plus a FIFO queue of parked threads. Methods: `lock()`, `unlock()`, `tryLock()` (immediate), `tryLock(timeout, unit)`, `lockInterruptibly()`, `newCondition()`, `isHeldByCurrentThread()`, `getQueueLength()` for diagnostics. The constructor flag `new ReentrantLock(true)` gives **fair** ordering (longest waiter first) at a throughput cost; default is unfair with barging, which is faster.

A `Condition` is a wait-set bound to a lock: `await()` releases the lock and parks; `signal()` wakes one waiter; `signalAll()` wakes all. You can create several conditions on one lock, which `synchronized` (one wait set per monitor) cannot.

## Problem solved

`synchronized` has no answer to three requirements that appear in real designs: *give up after a deadline* (a user holding a seat should not block another user forever), *stop waiting when cancelled* (interrupt a thread stuck on a lock during shutdown), and *wake the right kind of waiter* (consumers when an item arrives, producers when space frees). `ReentrantLock` adds exactly these without changing the memory semantics: `unlock()` happens-before the next `lock()`, same as a monitor.

## How it works

```mermaid
flowchart TD
    s(["lock.tryLock(2, SECONDS)"])
    d1{"state == 0?<br/>(CAS 0 → 1)"}
    own["owner = me, holds = 1"]
    d2{"owner == me?"}
    re["holds++ (reentrant)"]
    q["enqueue in AQS, park<br/>with deadline"]
    d3{"woken before<br/>deadline?"}
    t["return false:<br/>caller handles timeout"]
    body["critical section"]
    rel["unlock: holds--;<br/>if 0 → release, unpark head"]
    s --> d1
    d1 -->|"yes"| own
    d1 -->|"no"| d2
    d2 -->|"yes"| re
    d2 -->|"no"| q
    q --> d3
    d3 -->|"yes"| d1
    d3 -->|"no"| t
    own --> body
    re --> body
    body --> rel
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[ReentrantLock & Conditions — How it works.excalidraw]]
> [[ReentrantLock & Conditions — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## The race

Two users pick the same seat. The naive code checks the seat's state, then changes it, with no lock at all or with a lock that is held only inside each separate call:

```mermaid
sequenceDiagram
    participant T1 as T1 (user A)
    participant S as shared: seat A1 = AVAILABLE
    participant T2 as T2 (user B)
    T1->>S: status()? → AVAILABLE
    T2->>S: status()? → AVAILABLE
    T1->>S: status = HELD(A)
    T2->>S: status = HELD(B)
    Note over T1,T2: both proceed to payment — one of them will pay for a seat they do not have
```

## Fix it

Per-seat lock, bounded wait, and the check-and-hold inside one critical section:

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.*;

enum SeatStatus { AVAILABLE, HELD, BOOKED }

class Seat {
    private final String id;
    private final ReentrantLock lock = new ReentrantLock();
    private SeatStatus status = SeatStatus.AVAILABLE;   // guarded by lock
    private String holder;                              // guarded by lock

    Seat(String id) { this.id = id; }

    /** Returns true if this user now holds the seat; false if taken or if waiting timed out. */
    boolean tryHold(String userId, long timeoutMs) throws InterruptedException {
        if (!lock.tryLock(timeoutMs, TimeUnit.MILLISECONDS)) return false;  // bounded wait
        try {
            if (status != SeatStatus.AVAILABLE) return false;              // check ...
            status = SeatStatus.HELD;                                      // ... and act
            holder = userId;
            return true;
        } finally {
            lock.unlock();                                                 // always
        }
    }

    boolean confirm(String userId) {
        lock.lock();
        try {
            if (status != SeatStatus.HELD || !holder.equals(userId)) return false;
            status = SeatStatus.BOOKED;
            return true;
        } finally {
            lock.unlock();
        }
    }

    String id() { return id; }
}
```

**Time** O(1) · **Space** one lock per seat. In [[Design BookMyShow]] this is the in-process version; across pods the "lock" becomes a Redis `SET NX PX` or a database row lock with the same shape — the point you make in the interview is that the *shape* (bounded, check-and-act, released in `finally`) is identical.

## Java example

Two conditions on one lock, so a `put` wakes only consumers and a `take` wakes only producers. This is what `ArrayBlockingQueue` does internally.

```java
import java.util.*;
import java.util.concurrent.locks.*;

class ConditionBuffer<T> {
    private final ReentrantLock lock = new ReentrantLock();
    private final Condition notFull = lock.newCondition();
    private final Condition notEmpty = lock.newCondition();
    private final Deque<T> items = new ArrayDeque<>();
    private final int capacity;

    ConditionBuffer(int capacity) { this.capacity = capacity; }

    void put(T item) throws InterruptedException {
        lock.lockInterruptibly();                   // cancellable while waiting for the lock
        try {
            while (items.size() == capacity) notFull.await();   // releases lock while parked
            items.addLast(item);
            notEmpty.signal();                                  // exactly one consumer
        } finally {
            lock.unlock();
        }
    }

    T take() throws InterruptedException {
        lock.lockInterruptibly();
        try {
            while (items.isEmpty()) notEmpty.await();
            T item = items.pollFirst();
            notFull.signal();                                   // exactly one producer
            return item;
        } finally {
            lock.unlock();
        }
    }
}
```

**Time** O(1) · **Space** O(capacity). With a single wait set you would need `notifyAll` and every producer and consumer would wake on every change; two conditions make `signal` safe and cut context switches.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| `tryLock` with timeout: no caller waits forever | Must handle the `false` path everywhere |
| Interruptible acquisition: clean shutdown and cancellation | `lock()`/`unlock()` are ordinary calls; forgetting `finally` leaks the lock |
| Several conditions: targeted wake-ups | More objects, more lines, more ways to signal the wrong one |
| Fairness option for starvation-sensitive paths | Fair mode is markedly slower under contention |
| Does not pin virtual threads on JDK 21 | Lock is not visible as `synchronized` is in thread dumps (use `getOwner` via `jcmd Thread.print` with `-l`) |

## Pitfalls

> [!warning] Common mistakes
> - **`lock()` inside the `try`.** If `lock()` throws (it can, on interruption variants), `finally` unlocks a lock you do not hold → `IllegalMonitorStateException`. Pattern: `lock.lock(); try { … } finally { lock.unlock(); }`.
> - **`if` around `await()`.** Spurious wakeups and `signalAll` make the condition false again before you run. Always `while`.
> - **Calling `signal()` without holding the lock.** `IllegalMonitorStateException`.
> - **Using `tryLock()` (no timeout) to "avoid deadlock" and then busy-looping** — that is a livelock generator ([[Deadlock, Livelock & Starvation]]).
> - **Holding the lock across a Redis or JDBC call.** Same rule as monitors: copy out, release, then call.
> - **Assuming fairness prevents starvation of readers.** It orders the lock queue; it does not help if one holder keeps the lock for seconds.

## How it shows up in Spring Boot services

- In-process `ReentrantLock` per key (seat, account, job) protects an invariant inside one pod. Across the Kubernetes replicas the equivalent is `SELECT … FOR UPDATE` in Postgres, `@Lock(LockModeType.PESSIMISTIC_WRITE)` in Spring Data, or Redisson / `SET key value NX PX ttl` in Redis — all three have the `tryLock(timeout)` shape: a bounded wait and a release in `finally`.
- Kafka consumers rebalancing while a worker holds a lock: use `lockInterruptibly()` so the container's shutdown interrupt reaches the thread instead of hanging the rebalance.
- With `spring.threads.virtual.enabled=true` on JDK 21, `ReentrantLock` is the lock to use around anything that blocks (JDBC via HikariCP, HTTP clients): it parks the virtual thread without pinning the carrier, unlike `synchronized` ([[Virtual Threads]]).
- Spring's `@Scheduled` with a cluster: `ShedLock` or a database lease plays the role of the distributed `tryLock`.

## Interview script

"For seat selection I give each seat its own lock and do check-and-hold inside a `tryLock` with a timeout, so a second user is told 'seat taken' within a second instead of waiting on the first user's payment. I release in `finally`. In a single pod `ReentrantLock` does this; across pods the same shape moves to a Redis lock with a TTL or a database row lock, and I would mention optimistic versioning as the alternative when conflicts are rare." Checked: timeout thinking, `finally`, knowing that in-JVM locks do not span replicas, and that two conditions beat `notifyAll`. Follow-ups: "Why not `synchronized`?", "What happens when the holder's pod dies?" (TTL on the distributed lock), "Fair or unfair?"

## Spot the bug

```java
// snippet
void transfer(Account from, Account to, long amt) {
    try {
        lock.lock();
        if (from.balance() < amt) return;      // early return: fine, finally runs
        from.debit(amt);
        to.credit(amt);
    } finally {
        lock.unlock();                          // bug: if lock() threw, this throws too
    }
}
```

Move `lock.lock()` above the `try`. Then ask the second question: one global `lock` for all transfers serialises the whole system — per-account locks in a fixed order are the SDE-2 answer ([[Deadlock, Livelock & Starvation]]).

## Related

### Prerequisites
- [[synchronized & Intrinsic Locks]] — the semantics this reproduces
- [[Java Memory Model & Happens-Before]] — `unlock()` → `lock()` is the same edge

### Builds on this
- [[ReadWriteLock & StampedLock]] — many readers, one writer
- [[Blocking Queues & Producer-Consumer]] — the two-condition buffer, productised
- [[Synchronizers — Latch, Barrier, Semaphore, Phaser]] — other AQS-based tools
- [[Thread-Safe Class Design]] — token bucket with a lock

### Problems that use it
- [[Design BookMyShow]]
- [[Design a Hotel Booking System]]
- [[Design a Rate Limiter]]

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
- [ ] Where in my services do I wait for a lock with no timeout, and what does a user see when the holder is slow?
- [ ] How does my Redis-based lock release when the pod holding it is killed mid-request?
