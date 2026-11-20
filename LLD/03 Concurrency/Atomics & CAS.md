---
title: Atomics & CAS
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [Compare-and-swap, AtomicInteger, AtomicLong, AtomicReference, LongAdder, Lock-free]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java Memory Model & Happens-Before]]", "[[synchronized & Intrinsic Locks]]", "[[ConcurrentHashMap Internals]]", "[[Thread-Safe Class Design]]", "[[Design a Rate Limiter]]", "[[Design a Concurrent HashMap]]"]
summary: "Compare-and-swap is one hardware instruction that writes a new value only if the current value is what you expected, which lets a thread retry instead of wait; the java.util.concurrent.atomic classes wrap it with volatile semantics so counters, flags, references and max-updates become lock-free, as long as the whole decision fits in one word."
created: 2026-11-04
updated: 2026-11-04
---

# Atomics & CAS

> [!abstract] In one sentence
> An atomic variable replaces "lock, read, decide, write, unlock" with "read, decide, CAS, retry if someone changed it", which scales better than a lock for a single word of state and is exactly the wrong tool the moment the decision depends on two words.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `if (counter.get() < 100) counter.incrementAndGet();` on an `AtomicInteger`. Is the limit of 100 enforced? Every call is atomic — so where is the race?

## Definition

`compareAndSet(expected, newValue)` (CAS) atomically compares the current value with `expected` and, only if equal, stores `newValue`, returning whether it did. On x86 it is `LOCK CMPXCHG`; on ARM a load-linked/store-conditional loop. The `java.util.concurrent.atomic` package wraps it: `AtomicInteger`, `AtomicLong`, `AtomicBoolean`, `AtomicReference<V>`, array variants, field updaters, and since Java 8 `LongAdder`/`LongAccumulator` for write-heavy counters, plus `getAndUpdate`, `updateAndGet`, `accumulateAndGet` which run the CAS loop for you. All reads and writes have `volatile` semantics, so an atomic is also a happens-before edge ([[Java Memory Model & Happens-Before]]). Java 9's `VarHandle` exposes the same operations on ordinary fields with explicit memory modes.

## Problem solved

A lock makes every other thread *wait*; CAS makes a losing thread *retry*. For a single hot word — a request counter, a sequence number, a "latest snapshot" reference — a lock-free update avoids context switches, cannot deadlock, cannot be held by a thread that was descheduled, and under moderate contention is several times faster than `synchronized`. `LongAdder` goes further by striping the counter across cells so that writers rarely touch the same cache line.

## How it works

```mermaid
flowchart TD
    s(["update(f)"])
    r["cur = value (volatile read)"]
    c["next = f(cur)"]
    d{"CAS(cur, next)?"}
    ok["return next"]
    retry["someone changed it:<br/>reload and retry"]
    s --> r --> c --> d
    d -->|"true"| ok
    d -->|"false"| retry
    retry --> r
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Atomics & CAS — How it works.excalidraw]]
> [[Atomics & CAS — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



The loop is the whole idea. It is correct because the CAS fails if *any* write happened between your read and your write, so your `next` was computed from stale input and must be recomputed. It is progress-guaranteeing (lock-free): at least one thread's CAS succeeds each round. It is **not** wait-free: a single thread can in theory lose forever, which is why `LongAdder` exists for counters with many writers.

Two things CAS cannot express alone: a decision that depends on **two independent words** (pack them into one `long`, or use `AtomicReference` to an immutable record holding both), and the **ABA** problem — the value went A → B → A and the CAS wrongly succeeds; `AtomicStampedReference` pairs the value with a version to detect it (rarely matters in Java because GC prevents reused addresses, but it matters for lock-free stacks of reused nodes).

## The race

The textbook lost update:

```mermaid
sequenceDiagram
    participant T1 as T1
    participant S as shared: int count = 5
    participant T2 as T2
    T1->>S: read → 5
    T2->>S: read → 5
    T1->>S: write 6
    T2->>S: write 6
    Note over T1,T2: two increments, count = 6: one lost
```

## Fix it

```java
import java.util.concurrent.atomic.*;

class Counters {
    private final AtomicInteger count = new AtomicInteger();      // low write rate
    private final LongAdder hits = new LongAdder();               // very high write rate
    private final AtomicLong maxLatencyNanos = new AtomicLong();  // "keep the max" update

    void increment() { count.incrementAndGet(); }                  // CAS loop inside

    void hit() { hits.increment(); }                               // striped cells, sum() on read

    void observe(long latencyNanos) {
        // read-decide-CAS loop: only replace if ours is larger
        maxLatencyNanos.accumulateAndGet(latencyNanos, Math::max);
    }

    int count() { return count.get(); }
    long hits() { return hits.sum(); }                             // not atomic with increments, and fine
    long maxLatency() { return maxLatencyNanos.get(); }
}
```

**Time** O(1) expected, O(retries) under contention · **Space** `LongAdder` allocates up to one cell per core. Note `hits.sum()` is a snapshot, not a linearizable read; for a metric that is correct, for an "exactly N" invariant it is not.

## Java example

Two states that must change together — `tokens` and `lastRefill` — packed into one immutable record behind an `AtomicReference`, so the whole decision is one CAS. This is the lock-free token bucket you can write on a whiteboard; [[Thread-Safe Class Design]] shows the `AtomicLong` variant.

```java
import java.util.concurrent.atomic.*;

class CasTokenBucket {
    private record State(double tokens, long lastNanos) {}

    private final long capacity;
    private final double refillPerNano;
    private final AtomicReference<State> state;

    CasTokenBucket(long capacity, double tokensPerSecond) {
        this.capacity = capacity;
        this.refillPerNano = tokensPerSecond / 1_000_000_000.0;
        this.state = new AtomicReference<>(new State(capacity, System.nanoTime()));
    }

    boolean tryAcquire() {
        while (true) {
            State cur = state.get();
            long now = System.nanoTime();
            double refilled = Math.min(capacity, cur.tokens() + (now - cur.lastNanos()) * refillPerNano);
            if (refilled < 1.0) {
                // not enough: still publish the refill so time is not lost, then deny
                state.compareAndSet(cur, new State(refilled, now));
                return false;
            }
            State next = new State(refilled - 1.0, now);
            if (state.compareAndSet(cur, next)) return true;   // we won; else someone else moved it
        }
    }
}
```

**Time** O(1) expected · **Space** one small allocation per attempt (fine at request rates, not at tens of millions per second — then pack into a `long`).

## Trade-offs

| You gain | You sacrifice |
|---|---|
| No blocking, no deadlock, no priority inversion | Under heavy contention the retry loop burns CPU |
| Faster than a lock for one word | Cannot cover two words or a compound structure |
| `volatile` visibility included | Readers of several atomics see no consistent snapshot |
| `LongAdder` scales writes linearly | `sum()` is approximate under concurrent writes; more memory |

## Pitfalls

> [!warning] Common mistakes
> - **Check-then-act on an atomic.** `if (a.get() < max) a.incrementAndGet()` is a race. Use `accumulateAndGet`, `updateAndGet`, or an explicit CAS loop that includes the check.
> - **Two atomics as one invariant.** `tokens` and `lastRefill` as separate `AtomicLong`s can be observed mid-update. Pack or use `AtomicReference` to a record.
> - **Expensive or side-effecting functions in `updateAndGet`.** The function may run several times under contention; it must be pure and cheap.
> - **`AtomicInteger` as a hot metric.** All cores CAS one cache line. `LongAdder`.
> - **`volatile` on a field that is also updated with `++`.** Not atomic. That is the use case for `AtomicInteger`.
> - **`Atomic*` does not make the object it references thread-safe.** `AtomicReference<List<String>>` guards the pointer, not the list.

## How it shows up in Spring Boot services

- Micrometer's `Counter` and `Timer` are built on `LongAdder`-style striping; a hand-rolled `AtomicLong` metric that every request thread hits will show up as contention in a profile.
- Idempotency and "first wins" in a pod: `AtomicBoolean.compareAndSet(false, true)` to run a one-time init, `ConcurrentHashMap.putIfAbsent` to claim a key ([[ConcurrentHashMap Internals]]).
- Redis `INCR`, `INCRBY`, `SET NX` and Lua scripts are the distributed CAS: when you say "I'd do this with an atomic in-process and with `INCR` + `EXPIRE` or a Lua script across pods", you have given the SDE-2 answer for [[Design a Rate Limiter]].
- Kafka offset handling and HikariCP's pool state are CAS-based internally; the only atomic you tune is none.
- `spring.threads.virtual.enabled=true`: CAS loops are fine on virtual threads; `Thread.onSpinWait()` in a tight retry loop is still polite.

## Interview script

"The request counter per client is a single number, so I would not take a lock; an `AtomicLong` with `incrementAndGet` is atomic and visible. For the token bucket the decision depends on both the token count and the last refill time, so I either keep both in one immutable state object behind an `AtomicReference` and CAS the whole thing, or I use a small lock. I would use `LongAdder` for metrics where I only ever read a total." Checked: you distinguish a single-word decision from a multi-word one, you know check-then-act on an atomic is still a race, and you know what `LongAdder` is for. Follow-ups: "What is ABA?", "When is CAS slower than a lock?" (high contention with long retries), "How does this change across ten pods?" (Redis atomic ops).

## Spot the bug

```java
// snippet
class BoundedCounter {
    private final AtomicInteger n = new AtomicInteger();
    boolean tryIncrement(int max) {
        if (n.get() >= max) return false;    // bug: another thread can increment between
        n.incrementAndGet();                 // the check and the act; limit exceeded
        return true;
    }
}
```

Fix with a CAS loop: `int cur; do { cur = n.get(); if (cur >= max) return false; } while (!n.compareAndSet(cur, cur + 1)); return true;` — the check and the write are now one atomic decision.

## Related

### Prerequisites
- [[Java Memory Model & Happens-Before]] — atomics carry volatile semantics

### Builds on this
- [[ConcurrentHashMap Internals]] — CAS on empty bins, `LongAdder`-style size counters
- [[Double-Checked Locking & Safe Publication]] — `AtomicReference` as a lazy holder
- [[Thread-Safe Class Design]] — the `AtomicLong` token bucket
- [[ReadWriteLock & StampedLock]] — stamps are version numbers checked like a CAS

### Problems that use it
- [[Design a Rate Limiter]]
- [[Design a Concurrent HashMap]]
- [[Design a Stock Exchange]]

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
- [ ] Which counters in my services are `AtomicLong`s hit by every request, and would `LongAdder` change the profile?
- [ ] Where have I written `if (atomic.get() …) atomic.set(…)` and called it thread-safe?
