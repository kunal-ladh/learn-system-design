---
title: Java Memory Model & Happens-Before
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [JMM, Happens-before, Visibility, volatile]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[synchronized & Intrinsic Locks]]", "[[Atomics & CAS]]", "[[Double-Checked Locking & Safe Publication]]", "[[Threads & Executors]]", "[[Thread-Safe Class Design]]", "[[Immutability & Value Objects]]"]
summary: "The Java Memory Model is the contract that says when a write by one thread is guaranteed visible to another: only along a happens-before chain (lock release to acquire, volatile write to read, thread start and join, final-field freeze); without such a chain the read is a data race and may see a stale or reordered value forever."
created: 2026-11-04
updated: 2026-11-04
---

# Java Memory Model & Happens-Before

> [!abstract] In one sentence
> Threads do not share "memory", they share a contract: a read is guaranteed to see a write only if a happens-before chain connects them, and the compiler, the JIT and the CPU are free to reorder and cache anything that chain does not pin down — which is why a `boolean` flag without `volatile` can be read as `false` forever.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Thread A does `data = 42; ready = true;` (plain fields). Thread B spins on `while (!ready) {}` and then prints `data`. Name every outcome B can legally observe, including the one where it never prints anything.

## Definition

The Java Memory Model (JLS §17.4) defines which values a read of a shared field may return. It does not talk about caches or registers; it talks about **actions** (reads, writes, lock, unlock, thread start, thread join, volatile accesses) and a partial order on them called **happens-before** (HB). If write *W* happens-before read *R*, then *R* must see *W* or a later write. If neither *W* HB *R* nor *R* HB *W*, the two are a **data race**, and *R* may return the old value, the new value, or — for non-volatile `long`/`double` — half of each.

The edges the JMM gives you for free:

| Edge | From | To |
|---|---|---|
| Program order | each action in a thread | the next action in the same thread |
| Monitor | `unlock(m)` | every later `lock(m)` on the same monitor |
| Volatile | write of volatile `v` | every later read of `v` |
| Thread start | `t.start()` | first action in `t` |
| Thread join | last action in `t` | return of `t.join()` |
| Final fields | end of a constructor that sets `final` fields | any thread that sees the object reference published correctly |
| Transitivity | A HB B and B HB C | A HB C |

Everything in `java.util.concurrent` documents its own edges in the same vocabulary: "actions in a thread prior to submitting a task happen-before the task runs", "a `put` happens-before a `take` that returns that element".

## Problem solved

Without a model, a correct program would depend on which JIT compiled it and which CPU ran it. The JIT hoists reads out of loops, stores are buffered before reaching the cache, and the hardware (especially ARM, which your Graviton nodes may be) reorders independent writes. The JMM lets you ignore all of that and reason only about edges: *is there a chain from the write I need to the read I am doing?* If yes, the JVM inserts whatever fences are needed on that platform. If no, you have a bug that may only appear under load, on a different machine, or after a JIT recompilation.

## How it works

```mermaid
flowchart TD
    w["Thread A writes shared field"]
    q{"Is there a happens-before<br/>chain to Thread B's read?"}
    y["B must see the write<br/>(or a later one)"]
    n["Data race: B may see stale,<br/>reordered or torn value"]
    e1["unlock → lock"]
    e2["volatile write → read"]
    e3["start / join / executor submit"]
    e4["final field + safe publication"]
    w --> q
    q -->|"yes"| y
    q -->|"no"| n
    e1 -.-> q
    e2 -.-> q
    e3 -.-> q
    e4 -.-> q
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java Memory Model & Happens-Before — How it works.excalidraw]]
> [[Java Memory Model & Happens-Before — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Three consequences you must be able to state:

1. **Visibility is per edge, not per field.** A `volatile` write publishes *everything* the writer did before it, not only the volatile field. That is why `volatile boolean ready` makes `data` visible too — the "piggybacking" the JDK uses everywhere.
2. **Atomicity is separate from visibility.** `volatile int n; n++` is three actions (read, add, write); another thread can interleave between them. `volatile` gives visibility and ordering, never compound atomicity — that is what [[Atomics & CAS]] and [[synchronized & Intrinsic Locks]] add.
3. **Reordering is allowed when no edge forbids it.** `data = 42; ready = true;` may be executed as `ready = true; data = 42;` when both are plain fields. Making `ready` volatile forbids moving `data = 42` after it (volatile write is a release), and forbids moving reads of `data` before the read of `ready` (volatile read is an acquire).

## The race

Plain fields, a flag and a payload, one writer and one reader:

```mermaid
sequenceDiagram
    participant T1 as T1 (writer)
    participant S as shared: ready=false, data=0
    participant T2 as T2 (reader)
    T1->>S: ready = true (reordered first)
    T2->>S: read ready
    S-->>T2: true
    T2->>S: read data
    S-->>T2: 0  (stale)
    T1->>S: data = 42
    Note over T1,T2: or: T2's JIT hoisted "ready" out of the loop and spins forever
```

Both outcomes are legal. The second one is the famous "it works in the debugger and hangs in production" bug: with no edge, the JIT may read `ready` once and loop on the register copy.

## Fix it

```java
import java.util.concurrent.*;

class Handoff {
    private int data;                  // plain: protected by the edge below
    private volatile boolean ready;    // the edge

    void produce() {
        data = 42;                     // 1. before the volatile write
        ready = true;                  // 2. release: publishes data too
    }

    int consume() throws InterruptedException {
        while (!ready) {               // acquire: cannot be hoisted
            Thread.onSpinWait();
        }
        return data;                   // guaranteed 42
    }
}
```

**Time** O(1) per access · **Space** O(1). The volatile write by T1 happens-before the volatile read by T2 that sees `true`, and by transitivity `data = 42` happens-before `return data`.

## Java example

The shape you actually use in a service: an immutable snapshot replaced atomically through a volatile reference, read lock-free by request threads and refreshed by a scheduler.

```java
import java.util.*;

record Limits(int perMinute, int burst) {}

class LimitsHolder {
    private volatile Limits current = new Limits(100, 20);   // never null

    Limits get() { return current; }                          // one volatile read, no lock

    void refresh(Map<String, Integer> fromRedis) {
        // build the whole snapshot first, publish last: readers see all-or-nothing
        Limits next = new Limits(fromRedis.getOrDefault("perMinute", 100),
                                 fromRedis.getOrDefault("burst", 20));
        current = next;                                       // single release
    }
}
```

**Time** O(1) read · **Space** one snapshot. Two mutable `int` fields updated one after the other would let a reader see `perMinute` from the new config and `burst` from the old; one volatile reference to an immutable record makes the swap atomic *and* visible.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Platform-independent reasoning: edges, not fences | Must know the edge list; "it worked on my laptop" proves nothing |
| `volatile` is cheap: a read is nearly a plain read on x86 | Every volatile write is a store fence; in a hot loop that costs |
| Immutable snapshot + volatile ref gives lock-free reads | Each refresh allocates a new object (fine for config, not for a counter) |
| `final` fields are visible without any synchronisation | Only if `this` does not escape the constructor |

## Pitfalls

> [!warning] Common mistakes
> - **`volatile` on an array or collection reference.** The reference is visible; the elements are not. `volatile int[] a; a[0] = 1` has no edge for `a[0]`. Use `AtomicIntegerArray` or replace the whole array.
> - **Assuming `synchronized` on the writer alone is enough.** The edge is unlock → *lock*. A reader that does not take the same lock has no edge. Both sides must synchronise.
> - **Treating `volatile` as a lock.** `volatile long balance; balance -= amount` is a lost-update race.
> - **Forgetting `long`/`double` tearing.** A plain 64-bit write may be seen as two 32-bit halves. `volatile` makes it atomic.
> - **Safe publication through a static initialiser only works once.** Lazy init needs [[Double-Checked Locking & Safe Publication]].

## How it shows up in Spring Boot services

- A `@Scheduled` method refreshing a field that `@RestController` threads read is exactly the example above. Make the field `volatile` (or an `AtomicReference`), publish an immutable snapshot, never mutate in place.
- Kafka listener threads handing work to an `@Async` executor: the executor submission is an edge, so anything you wrote before `submit` is visible inside the task. What you write *after* submit is not — do not "fix up" a shared object once the task is in flight.
- `ConcurrentHashMap`, `BlockingQueue`, HikariCP's pool and Lettuce's Redis client all publish their own edges; when you hand an object through them you are safe, when you hand it through a plain `HashMap` you are not ([[ConcurrentHashMap Internals]]).
- With `spring.threads.virtual.enabled=true` nothing changes: virtual threads obey the same model, a million of them can still race on one plain `boolean`.

## Interview script

Two minutes: "Java does not promise that one thread's write is visible to another unless a happens-before edge connects them — lock release to acquire, volatile write to read, start, join, and task submission. So when I share state in this design I will either keep it immutable and publish it through a volatile or an executor, or guard every access with the same lock. `volatile` gives visibility and ordering, not atomicity; for `count++` I need an atomic or a lock." The interviewer is checking that you separate *visibility* from *atomicity*, that you know `synchronized` must be on both sides, and that you can say why `final` fields on an immutable object need no lock.

Follow-ups they ask: "Why is DCL broken without volatile?" (→ [[Double-Checked Locking & Safe Publication]]), "Is `volatile` enough for a counter?" (no), "What edge does `ExecutorService.submit` give?" (submit happens-before the task runs, and the task's end happens-before `Future.get` returns).

## Spot the bug

```java
// snippet
class Stats {
    private volatile int requests;
    void hit() { requests++; }           // bug: read-add-write is not atomic
    int get() { return requests; }
}
```

Under 10 threads calling `hit()`, `get()` under-counts. `volatile` only makes each of the three steps visible. Fix: `private final AtomicInteger requests = new AtomicInteger(); void hit() { requests.incrementAndGet(); }` or a `LongAdder` for a hot metric ([[Atomics & CAS]]).

## Related

### Prerequisites
- [[Threads & Executors]] — who the "other thread" is
- [[Immutability & Value Objects]] — the easiest way to need no edges at all

### Builds on this
- [[synchronized & Intrinsic Locks]] — the unlock → lock edge
- [[Atomics & CAS]] — volatile semantics plus atomic read-modify-write
- [[Double-Checked Locking & Safe Publication]] — the classic JMM bug and the idioms that avoid it
- [[Thread-Safe Class Design]] — choosing a policy per field

### Problems that use it
- [[Design an LRU Cache]]
- [[Design a Rate Limiter]]
- [[Design a Key-Value Store]]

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
- [ ] In my services, which fields are refreshed by a scheduler and read by request threads, and which of them are neither `volatile` nor behind a lock?
- [ ] On an ARM (Graviton) node, which of my "works on x86" assumptions about store ordering would break?
