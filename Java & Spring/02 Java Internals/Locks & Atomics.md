---
title: "Locks & Atomics"
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [ReentrantLock, StampedLock, ReadWriteLock, AtomicInteger, LongAdder, CAS, Compare-and-swap, ABA, AQS, VarHandle]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Java Memory Model]]", "[[ConcurrentHashMap Internals]]", "[[Executors & Thread Pools]]", "[[Virtual Threads]]", "[[Object Layout & Compact Headers]]", "[[CompletableFuture]]", "[[HikariCP & Connection Pools]]", "[[Java 24]]", "[[Java 9]]"]
summary: "Blocking locks (synchronized, ReentrantLock with fairness, tryLock and Conditions, ReentrantReadWriteLock, StampedLock with optimistic reads) park threads in an AQS queue until the owner releases, while atomics (AtomicInteger, AtomicReference, VarHandle) use a hardware compare-and-swap loop that never blocks but retries under contention — which is why LongAdder stripes a counter across cells, why CAS has the ABA problem (AtomicStampedReference), why a fair lock halves throughput, why StampedLock is not reentrant, and why on Java 21 virtual threads a long-held synchronized block pins its carrier until JEP 491 in Java 24."
created: 2026-11-04
updated: 2026-11-04
---

# Locks & Atomics

> [!abstract] In one sentence
> A lock makes one thread wait (parked in a queue) so another can finish a compound action; an atomic makes the compound action a single hardware instruction (`compare-and-swap`) that either wins or retries — so atomics scale until contention makes retries spin, locks scale until the critical section serialises everything, and the engineering is choosing the smallest primitive that keeps the invariant.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Sixteen threads each call `counter.incrementAndGet()` ten million times on one `AtomicInteger`. Why is this slower than the same work on a `LongAdder`, and why can `LongAdder.sum()` return a number that was never the counter's value at any instant?

## Definition

**Intrinsic lock.** Every object has a monitor; `synchronized` acquires it (reentrantly), blocks without timeout or interruption, has no fairness, and releases on any exit. The JVM implements it in the mark word (see [[Object Layout & Compact Headers]]): a lightweight lock by CAS when uncontended, inflated to an `ObjectMonitor` with a wait queue under contention (the "new lightweight locking" mode, default since Java 23, keeps a small per-thread lock stack instead of displacing the mark word into the stack frame).

**`java.util.concurrent.locks`.** `ReentrantLock`: `lock()`, `unlock()` (always in `finally`), `tryLock()` (immediate, barges even on a fair lock), `tryLock(timeout)`, `lockInterruptibly()`, `newCondition()` (`await`/`signal`/`signalAll`), constructor flag for **fairness** (FIFO hand-off; roughly 10–100× lower throughput under contention). `ReentrantReadWriteLock`: many readers or one writer; downgrade (write → read) allowed, upgrade (read → write) deadlocks; a queued writer blocks new readers to prevent starvation. `StampedLock` ([[Java 8]]): `writeLock()`/`readLock()` return a `long` stamp, `tryOptimisticRead()` returns a stamp without locking and `validate(stamp)` tells you whether a writer intervened; `tryConvertToWriteLock`; **not reentrant**, no `Condition`, and a thread holding a read lock that calls `writeLock()` deadlocks itself. All three are built on `AbstractQueuedSynchronizer` (AQS): a `volatile int state` changed by CAS and a CLH-style FIFO queue of parked threads (`LockSupport.park`/`unpark`). `Semaphore`, `CountDownLatch`, `CyclicBarrier` and `Phaser` are AQS too.

**Atomics.** `AtomicInteger`/`AtomicLong`/`AtomicBoolean`/`AtomicReference` (and array forms): `get`/`set` with volatile semantics, `compareAndSet(expected, new)` (CAS), `getAndIncrement`, `updateAndGet(fn)`, `accumulateAndGet`, `getAndUpdate`. `LongAdder`/`LongAccumulator`: a striped counter (`base` plus `Cell[]`) for write-heavy, read-rarely counters. `AtomicStampedReference`/`AtomicMarkableReference`: CAS on (reference, version) pairs for the ABA problem. `VarHandle` ([[Java 9]]) is the supported way to CAS a plain field (`MethodHandles.lookup().findVarHandle(...)`) with access modes `getAcquire`, `setRelease`, `getOpaque`, `compareAndExchange`.

## Problem solved

A read-modify-write (`count++`, "if absent then put", "if balance ≥ amount then subtract") is three steps, and another thread can interleave between them. Two cures: exclude other threads for the duration (a lock), or make the write conditional on the value still being what you read (CAS: `lock cmpxchg` on x86, LL/SC on ARM) and retry on failure. Locks compose (you can hold one while taking another) but cost a park/unpark when contended (microseconds, a context switch) and risk deadlock; CAS never blocks, so a descheduled thread cannot hold others up, but it does not compose and under heavy contention threads burn CPU retrying — the predict question's `AtomicInteger`: sixteen cores hammering one cache line, each CAS invalidating the line in the others, most attempts failing. `LongAdder` gives each contending thread its own cell so CASes rarely collide, and `sum()` reads the cells one after another without stopping writers — hence a sum that is correct eventually but corresponds to no single instant. The [[Java Memory Model]] supplies the rest: a lock release happens-before the next acquire, and a volatile/atomic write happens-before a subsequent read, so the data protected by them is visible.

## How it works

**CAS loop.** `incrementAndGet` is `do { v = get(); } while (!compareAndSet(v, v + 1)); return v + 1;` — on x86 the JIT emits a single `lock xadd` for the increment forms and `lock cmpxchg` for general CAS. A failed CAS costs the retry plus the cache-line bounce; `Thread.onSpinWait()` (Java 9) hints the CPU in explicit spin loops.

**AQS acquire.** `lock()` first tries a CAS of `state` from 0 to 1 (a non-fair lock barges here even if others are queued). On failure it enqueues a node, spins briefly checking whether it is the head's successor, then `park`s. `unlock()` decrements `state` (reentrancy counts) and, at 0, `unpark`s the head's successor. A fair lock skips the barge and checks `hasQueuedPredecessors()` first, which is why it is slower: every acquisition goes through the queue hand-off.

**StampedLock optimistic read.** `long s = lock.tryOptimisticRead(); x = this.x; y = this.y; if (!lock.validate(s)) { s = lock.readLock(); try { x = this.x; y = this.y; } finally { lock.unlockRead(s); } }` — the optimistic path is a volatile read of the stamp before and after; no CAS, no cache-line write, so readers do not slow each other or the writer. The data read optimistically may be torn; copy it to locals and only use it after `validate`.

**ABA.** Thread A reads reference `X`, is descheduled; thread B changes `X → Y → X`; A's CAS succeeds although the state changed. Harmless for counters and for immutable values; dangerous for lock-free stacks that reuse nodes. `AtomicStampedReference` CASes `(ref, int stamp)` together. Java's GC makes true ABA rarer (a freed node cannot be reallocated at the same address while A holds a reference), but logical ABA on reused objects remains.

```mermaid
flowchart TD
    s["protect a shared update"] --> single{"single variable,<br/>read-modify-write?"}
    single -->|"counter, flag, reference"| contended{"write-heavy and contended?"}
    contended -->|"yes, read rarely"| adder["LongAdder / LongAccumulator"]
    contended -->|"no"| atomic["AtomicX / VarHandle CAS"]
    single -->|"several fields,<br/>an invariant"| rw{"read-mostly?"}
    rw -->|"yes, short reads"| stamped["StampedLock optimistic read"]
    rw -->|"yes, long reads"| rwl["ReentrantReadWriteLock"]
    rw -->|"no"| need{"timeout, interrupt,<br/>fairness or Condition?"}
    need -->|"yes"| rl["ReentrantLock"]
    need -->|"no"| sync["synchronized"]
    sync --> vt{"Java 21 virtual threads,<br/>held across I/O?"}
    vt -->|"yes"| rl
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Locks & Atomics — How it works.excalidraw]]
> [[Locks & Atomics — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The AQS queue of a contended `ReentrantLock`: the owner runs, waiters are parked in FIFO order, and a non-fair newcomer may barge ahead of the head.

> [!example] ReentrantLock: state = 1 (held by T0), AQS queue of parked waiters
> ![[Locks & Atomics — ReentrantLock- state = 1 (held by T0), AQS queue of parked waiters.excalidraw]]
> [[Locks & Atomics — ReentrantLock- state = 1 (held by T0), AQS queue of parked waiters.excalidraw|Open in Excalidraw]] — unlock() sets state to 0 and unparks T1; a non-fair T4 arriving at that moment can CAS state first and barge; fair mode makes T4 queue behind T3

%% excalidraw-spec
{"kind": "list", "title": "ReentrantLock: state = 1 (held by T0), AQS queue of parked waiters", "nodes": ["head (dummy)", "T1 parked", "T2 parked", "T3 parked"], "pointers": {"next to unpark": 1, "tail": 3}, "caption": "unlock() sets state to 0 and unparks T1; a non-fair T4 arriving at that moment can CAS state first and barge; fair mode makes T4 queue behind T3"}
%%

`LongAdder` under contention: a base counter plus per-thread cells, summed on read.

> [!example] LongAdder: base + Cell[] (one cell per contending thread, padded to a cache line)
> ![[Locks & Atomics — LongAdder- base + Cell-- (one cell per contending thread, padded to a cache line).excalidraw]]
> [[Locks & Atomics — LongAdder- base + Cell-- (one cell per contending thread, padded to a cache line).excalidraw|Open in Excalidraw]] — sum() = base + cells = 10603, read without stopping writers; cells grow up to the CPU count on CAS failure

%% excalidraw-spec
{"kind": "array", "title": "LongAdder: base + Cell[] (one cell per contending thread, padded to a cache line)", "values": [1204, 3310, 2988, 3101, 0, 0, 0, 0], "pointers": {"base": 0, "cells 1..7": 1}, "highlight": [1, 2, 3], "labels": {"0": "base", "1": "cell 0", "2": "cell 1", "3": "cell 2"}, "caption": "sum() = base + cells = 10603, read without stopping writers; cells grow up to the CPU count on CAS failure"}
%%

## Code

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;
import java.lang.invoke.*;

class LockFacts {
    // ReentrantLock: tryLock with timeout avoids deadlock, Condition replaces wait/notify
    static final class BoundedBuffer<T> {
        private final ReentrantLock lock = new ReentrantLock();
        private final Condition notFull = lock.newCondition(), notEmpty = lock.newCondition();
        private final Deque<T> items = new ArrayDeque<>(); private final int capacity;
        BoundedBuffer(int capacity) { this.capacity = capacity; }
        boolean offer(T t, long timeoutMillis) throws InterruptedException {
            if (!lock.tryLock(timeoutMillis, TimeUnit.MILLISECONDS)) return false;
            try {
                while (items.size() == capacity) notFull.await();       // loop: spurious wake-ups
                items.addLast(t); notEmpty.signal(); return true;
            } finally { lock.unlock(); }
        }
        T take() throws InterruptedException {
            lock.lockInterruptibly();
            try { while (items.isEmpty()) notEmpty.await(); T t = items.pollFirst(); notFull.signal(); return t; }
            finally { lock.unlock(); }
        }
    }

    // StampedLock: optimistic read for a read-mostly pair of fields
    static final class Point {
        private final StampedLock sl = new StampedLock();
        private double x, y;
        void move(double dx, double dy) { long s = sl.writeLock(); try { x += dx; y += dy; } finally { sl.unlockWrite(s); } }
        double distanceFromOrigin() {
            long s = sl.tryOptimisticRead();
            double cx = x, cy = y;                                        // may be torn; validated below
            if (!sl.validate(s)) { s = sl.readLock(); try { cx = x; cy = y; } finally { sl.unlockRead(s); } }
            return Math.sqrt(cx * cx + cy * cy);
        }
    }

    // atomics: CAS loop by hand, and the library forms
    static final class Balance {
        private final AtomicLong minor = new AtomicLong();
        boolean debit(long amount) {                                      // "if enough then subtract", atomically
            while (true) {
                long cur = minor.get();
                if (cur < amount) return false;
                if (minor.compareAndSet(cur, cur - amount)) return true;  // retry if someone else moved it
            }
        }
        long credit(long amount) { return minor.addAndGet(amount); }
        long capAt(long max) { return minor.accumulateAndGet(max, Math::min); }
    }

    // LongAdder for hot counters; sum() is a snapshot, not a linearisable read
    static final LongAdder requests = new LongAdder();
    static void onRequest() { requests.increment(); }
    static long requestsSoFar() { return requests.sum(); }

    // VarHandle: CAS on a plain field without Unsafe (Java 9+)
    static final class Node {
        volatile Node next;
        static final VarHandle NEXT;
        static { try { NEXT = MethodHandles.lookup().findVarHandle(Node.class, "next", Node.class); } catch (ReflectiveOperationException e) { throw new ExceptionInInitializerError(e); } }
        boolean casNext(Node expect, Node update) { return NEXT.compareAndSet(this, expect, update); }
    }

    // ABA: stamp the reference
    static final AtomicStampedReference<String> head = new AtomicStampedReference<>("a", 0);
    static boolean replaceHead(String expect, String update) {
        int[] stamp = new int[1];
        String cur = head.get(stamp);
        return cur.equals(expect) && head.compareAndSet(cur, update, stamp[0], stamp[0] + 1);
    }

    // Spot the bug: lock ordering
    static final Object A = new Object(), B = new Object();
    static void t1() { synchronized (A) { synchronized (B) { } } }
    static void t2() { synchronized (B) { synchronized (A) { } } }     // deadlock when t1 and t2 interleave
}
```

**Spot the bug:** `t1`/`t2` acquire `A` and `B` in opposite orders; with one thread in each, both park forever and `jstack` reports "Found one Java-level deadlock". Fix with a global lock order (by identity hash, by account id), or with `tryLock(timeout)` and a back-off, or by holding one lock at a time.

## Performance characteristics

| Primitive | Uncontended | Contended | Notes |
|---|---|---|---|
| `synchronized` | one CAS on the mark word (~20 ns) | inflate to `ObjectMonitor`, park/unpark (µs) | no timeout, no fairness; pins virtual-thread carriers before [[Java 24]] |
| `ReentrantLock` (non-fair) | one CAS on `state` | AQS queue, park/unpark | `tryLock`, interruptible, `Condition`s; barging improves throughput |
| `ReentrantLock` (fair) | queue check + CAS | strict FIFO hand-off | 10–100× lower throughput; use only when starvation is observed |
| `ReentrantReadWriteLock` | CAS on a split `state` (16 bits readers, 16 writers) | readers share, writer waits for all readers | reader count CAS contends among readers too |
| `StampedLock` optimistic | two volatile reads, no write | retry on `validate` failure | not reentrant; writers are never slowed by readers |
| `AtomicInteger` CAS | ~10–20 ns (`lock cmpxchg`) | retries + cache-line ping-pong | fine up to a few contending threads |
| `LongAdder` | similar to atomic | per-thread cells, near-linear scaling | `sum()` is O(cells) and not atomic; +padding memory |
| `volatile` read/write | a plain load / a store with a fence (`lock addl` on x86) | — | visibility only, no atomic RMW |

## Pitfalls

> [!warning] Common mistakes
> - `lock()` outside `try` or `unlock()` not in `finally`: a thrown exception leaves the lock held forever.
> - `if (cond) await()` instead of `while (cond) await()`: spurious wake-ups and `signalAll` wake threads whose condition is still false.
> - Treating `volatile` as atomic for `count++`; it is a visibility guarantee, not a read-modify-write.
> - Check-then-act with atomics done as two calls (`if (a.get() > 0) a.decrementAndGet()`): use a CAS loop or `updateAndGet`.
> - `StampedLock` reentrancy: `readLock()` then `writeLock()` on the same thread deadlocks; no `Condition` support; use `ReentrantLock` if you need either.
> - Using the optimistic read's values before `validate`: they may be torn or inconsistent — compute after validation only.
> - A fair lock "to be safe": it is a throughput cliff, not a safety feature.
> - Long-held `synchronized` around I/O on [[Virtual Threads]] in Java 21: the carrier is pinned (`-Djdk.tracePinnedThreads`), so the virtual-thread advantage disappears; `ReentrantLock` does not pin, and [[Java 24]] (JEP 491) removes the pinning.
> - `LongAdder.sum()` for a value you then CAS against: not linearisable; use `AtomicLong` when the read must be exact.
> - Lock-free structures with node reuse and plain `AtomicReference`: ABA; stamp the reference or allocate fresh nodes.
> - Holding a `ReentrantLock` while calling out to code you do not control (callbacks, listeners): deadlock or long stalls; copy out, release, then call.

## How it shows up at work

HikariCP's pool is a `ConcurrentBag` built on `AtomicInteger` states per connection and `SynchronousQueue`-style hand-off; its `connection-timeout` wait is a parked thread, which is what a thread dump full of `HikariPool.getConnection` means ([[HikariCP & Connection Pools]]). Micrometer counters are `LongAdder`s (via `DoubleAdder`/`LongAdder` in `CumulativeCounter`), which is why a request counter never becomes the bottleneck of the request. Spring's `DefaultSingletonBeanRegistry` locks `singletonObjects` (a `ReentrantLock` in Framework 6.2+) during creation — the reason a slow `@PostConstruct` can block every `getBean` during startup, and why `@Lazy` + a prototype in a hot path can serialise requests. A Kafka listener with `concurrency = N` shares in-memory aggregates across N threads; `LongAdder` per metric and `ConcurrentHashMap.merge` per key ([[ConcurrentHashMap Internals]]) are the right primitives, a `synchronized` method on the listener bean is the wrong one (it serialises the partitions you asked to parallelise). Account-balance style invariants ("sufficient balance") do not belong in JVM atomics at all in a multi-pod deployment: they belong in the database row lock (`SELECT … FOR UPDATE`, optimistic `@Version`) or a Redis `WATCH`/Lua script — the in-process atomic protects only one replica.

## Interview questions

1. **`synchronized` vs `ReentrantLock`?** Same mutual exclusion and memory semantics; `ReentrantLock` adds `tryLock`, timed and interruptible acquisition, fairness, multiple `Condition`s, and must be unlocked in `finally`.
2. **What is CAS and how does `AtomicInteger.incrementAndGet` use it?** Compare-and-swap: write `new` only if the value still equals `expected`, in one instruction; the increment loops until a CAS succeeds (`lock xadd` on x86).
3. **What is the ABA problem?** A CAS succeeds because the value went A → B → A; fix with a stamped/versioned reference.
4. **Why is `LongAdder` faster than `AtomicLong` under contention, and what does it give up?** Striped cells avoid CAS collisions and cache-line bouncing; `sum()` is not an atomic snapshot and memory is higher.
5. **What does a fair lock cost?** Strict FIFO hand-off through the queue; throughput drops by an order of magnitude or more.
6. **How does `StampedLock` differ from `ReentrantReadWriteLock`?** Optimistic reads with no write to shared state, no reentrancy, no `Condition`, explicit stamps; readers never delay writers.
7. **What is AQS?** `AbstractQueuedSynchronizer`: a CAS-managed `int state` plus a FIFO queue of parked threads; the base of `ReentrantLock`, `Semaphore`, `CountDownLatch`, `ReentrantReadWriteLock`.
8. **How do you avoid deadlock?** Global lock ordering, one lock at a time, `tryLock` with timeout and back-off, and never calling foreign code while holding a lock.

## Related

### Prerequisites
- [[Java Memory Model]] — happens-before for locks and volatiles
- [[Object Layout & Compact Headers]] — the mark word where `synchronized` lives

### Builds on this
- [[ConcurrentHashMap Internals]] — CAS on empty bins, `synchronized` on heads, counter cells
- [[Executors & Thread Pools]] — `Semaphore` as a permit bound, AQS underneath
- [[CompletableFuture]] — lock-free completion via CAS on `result` and a Treiber stack
- [[Virtual Threads]] and [[Java 24]] — pinning and JEP 491
- [[HikariCP & Connection Pools]] — `ConcurrentBag` and timed waits
- [[Java 9]] — `VarHandle` and `Thread.onSpinWait`

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can write a CAS loop and an optimistic StampedLock read on a whiteboard
- [ ] I can explain AQS, fairness and why a fair lock is slow
- [ ] I can explain ABA and LongAdder's non-atomic sum
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Do we have any `synchronized` around HTTP or JDBC calls that would pin carriers if we enabled virtual threads on Java 21?
- [ ] Which in-process counters would be wrong across multiple pods, and are they only used for metrics?
