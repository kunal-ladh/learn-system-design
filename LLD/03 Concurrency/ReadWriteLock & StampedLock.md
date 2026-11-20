---
title: ReadWriteLock & StampedLock
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [ReentrantReadWriteLock, StampedLock, Optimistic read, Reader-writer lock]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[ReentrantLock & Conditions]]", "[[Atomics & CAS]]", "[[ConcurrentHashMap Internals]]", "[[Thread-Safe Class Design]]", "[[Design an LRU Cache]]", "[[Design a Key-Value Store]]"]
summary: "A reader-writer lock lets any number of readers share the lock while a writer takes it exclusively, which pays off only when reads dominate and are long enough to amortise the heavier lock; StampedLock adds an optimistic read that costs almost nothing when no write intervenes, at the price of no reentrancy and no conditions."
created: 2026-11-04
updated: 2026-11-04
---

# ReadWriteLock & StampedLock

> [!abstract] In one sentence
> When reads vastly outnumber writes and each read is more than a field load, let readers run together and make writers wait for exclusivity — `ReentrantReadWriteLock` does this with two lock views, `StampedLock` goes further with an optimistic read that validates afterwards instead of locking at all.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A thread holds the read lock of a `ReentrantReadWriteLock` and, finding the value missing, calls `writeLock().lock()` to fill it. What happens, and why can the JVM not help you?

## Definition

`ReadWriteLock` exposes two `Lock` views over one state: `readLock()` may be held by many threads at once as long as no writer holds `writeLock()`; `writeLock()` is exclusive. `ReentrantReadWriteLock` is reentrant in both modes and supports **downgrading** (hold write, acquire read, release write) but not **upgrading** (read → write deadlocks: the writer waits for all readers, including itself). The fair flag orders arrivals; the default non-fair mode lets writers barge ahead of queued readers, which prevents writer starvation in practice.

`StampedLock` (Java 8) is not a `Lock`. It returns a `long` stamp from `writeLock()`, `readLock()`, or `tryOptimisticRead()`; `validate(stamp)` tells whether a write occurred since the optimistic stamp was issued. It is not reentrant, has no `Condition`, and supports conversion (`tryConvertToWriteLock`).

## Problem solved

A plain mutex serialises readers that could have run in parallel. For a config map read on every request and rewritten once a minute, or an in-memory index that is queried thousands of times per rebuild, the mutex becomes the bottleneck. The reader-writer split keeps throughput proportional to the number of cores for the read path, and the optimistic mode removes even the shared-counter contention that `ReentrantReadWriteLock` readers still pay (every `readLock()` is a CAS on the same word).

## How it works

```mermaid
flowchart TD
    r(["reader: tryOptimisticRead()"])
    s["stamp = current version<br/>(0 if write in progress)"]
    cp["copy fields to locals"]
    v{"validate(stamp)?<br/>no write since"}
    ok["use locals: no lock taken"]
    fb["fallback: readLock(),<br/>re-read, unlockRead"]
    w(["writer: writeLock()"]) 
    wx["exclusive; version++ on unlock"]
    r --> s --> cp --> v
    v -->|"yes"| ok
    v -->|"no"| fb
    w --> wx
    wx -.->|"invalidates stamps"| v
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[ReadWriteLock & StampedLock — How it works.excalidraw]]
> [[ReadWriteLock & StampedLock — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



The optimistic read is the interesting part: the reader never writes shared memory, so a hundred readers on a hundred cores do not bounce a cache line between them. The cost is that the copied locals may be garbage if a write intervened, which `validate` detects — so you must copy *first* and validate *before using* the copy, and the copy must be safe to make even from an inconsistent state (no pointer chasing that could throw).

## The race

Two fields that must change together, read while they are being written, with no lock on the read side:

```mermaid
sequenceDiagram
    participant T1 as T1 (reader)
    participant S as shared: limit=100, burst=20
    participant T2 as T2 (writer)
    T2->>S: limit = 500
    T1->>S: read limit → 500
    T1->>S: read burst → 20
    T2->>S: burst = 100
    Note over T1,T2: T1 computed with (500, 20): a config that never existed
```

## Fix it

```java
import java.util.concurrent.locks.*;

class RateConfig {
    private final StampedLock sl = new StampedLock();
    private int limit = 100;    // guarded by sl
    private int burst = 20;     // guarded by sl

    void update(int newLimit, int newBurst) {
        long stamp = sl.writeLock();
        try {
            limit = newLimit;
            burst = newBurst;
        } finally {
            sl.unlockWrite(stamp);
        }
    }

    /** Returns limit * 1000 + burst as one consistent pair. */
    int snapshot() {
        long stamp = sl.tryOptimisticRead();     // no lock, just a version
        int l = limit, b = burst;                // copy first
        if (!sl.validate(stamp)) {               // a write intervened: fall back
            stamp = sl.readLock();
            try {
                l = limit; b = burst;
            } finally {
                sl.unlockRead(stamp);
            }
        }
        return l * 1000 + b;
    }
}
```

**Time** O(1), read path lock-free in the common case · **Space** O(1). For *two* `int`s the simplest fix is an immutable record behind a `volatile` reference ([[Java Memory Model & Happens-Before]]); the lock version is what you reach for when the state is a larger structure that cannot be cheaply copied on each write.

## Java example

A read-mostly registry with `ReentrantReadWriteLock`, including a correct downgrade (write → read) so the writer can return the value it just stored without a gap in which another writer could change it.

```java
import java.util.*;
import java.util.concurrent.locks.*;

class Registry<K, V> {
    private final ReentrantReadWriteLock rw = new ReentrantReadWriteLock();
    private final Lock read = rw.readLock();
    private final Lock write = rw.writeLock();
    private final Map<K, V> map = new HashMap<>();   // guarded by rw

    V get(K key) {
        read.lock();
        try { return map.get(key); } finally { read.unlock(); }
    }

    /** Store and return the stored value, downgrading so no writer can slip in between. */
    V putAndGet(K key, V value) {
        write.lock();
        try {
            map.put(key, value);
            read.lock();                 // downgrade: acquire read while holding write
        } finally {
            write.unlock();              // release write; still hold read
        }
        try {
            return map.get(key);         // consistent with our own write
        } finally {
            read.unlock();
        }
    }

    int size() {
        read.lock();
        try { return map.size(); } finally { read.unlock(); }
    }
}
```

**Time** O(1) per operation · **Space** O(n). Honest note: for a `Map` the better answer is usually [[ConcurrentHashMap Internals]], which locks per bin and needs no reader lock at all; a read-write lock earns its place when the guarded structure is *not* a single map — a sorted index plus a map, a graph, or a cache with an eviction list ([[Design an LRU Cache]]).

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Readers run in parallel | Each read still CASes a shared counter (RRWL); writers wait for all readers to drain |
| Writers see a quiet world | Write latency grows with read volume; starvation possible in fair mode |
| `StampedLock` optimistic read: zero contention for readers | Not reentrant, no conditions, stamps must be handled by hand |
| Downgrade supports "write then read consistently" | Upgrade is impossible; attempting it deadlocks |

## Pitfalls

> [!warning] Common mistakes
> - **Upgrading read → write.** Deadlock, every time. Release the read lock, take the write lock, re-check the condition (the world may have changed).
> - **Using RRWL for short reads.** A `get` on a map is faster under a plain `ReentrantLock` or with `ConcurrentHashMap`; the reader-writer overhead only pays when reads are long or many cores contend.
> - **`StampedLock` optimistic read that dereferences.** If the state is being rewritten, following a reference you copied may throw. Copy primitives/references, validate, *then* use.
> - **`StampedLock` is not reentrant.** A method holding the write lock that calls another method taking any stamped lock deadlocks itself.
> - **Forgetting that `tryOptimisticRead()` can return 0** (write in progress). `validate(0)` is always false, so the fallback path handles it, but a custom check like `stamp != 0` is not enough.

## How it shows up in Spring Boot services

- Config refreshed by a `@Scheduled` job and read on every request: the two-field race above. Prefer an immutable snapshot behind `AtomicReference`; use `StampedLock` when the snapshot is big.
- A local Caffeine-style cache of Redis-backed lookups keeps an index and a map: reader-writer lock over both, or better, delegate to Caffeine which is already lock-striped.
- JPA entities loaded by HikariCP connections are not shared between threads at all; the reader-writer pattern belongs to in-memory structures, not to the persistence layer, where Postgres MVCC already gives readers a snapshot while writers proceed.
- `spring.threads.virtual.enabled=true`: both locks park virtual threads without pinning, so they are safe to use around blocking fallbacks.

## Interview script

"The order book is read by every price query and modified by every trade. Reads dominate, so I would use a read-write lock: queries share the read lock, matching takes the write lock. If I measured read-side contention I would move to `StampedLock`'s optimistic read, copying the top of book and validating. I would never try to upgrade a read lock to a write lock — I release and re-acquire." Checked: you know reads can be parallel, you know upgrade deadlocks, you know when the simpler tools (volatile snapshot, `ConcurrentHashMap`) win. Follow-ups: "What if writes are frequent?" (RWL degrades to worse than a mutex), "How do you avoid writer starvation?", "What does `validate` actually compare?"

## Spot the bug

```java
// snippet
V getOrLoad(K key) {
    read.lock();
    try {
        V v = map.get(key);
        if (v == null) {
            write.lock();                 // bug: upgrade while holding read → deadlock
            try { v = load(key); map.put(key, v); } finally { write.unlock(); }
        }
        return v;
    } finally { read.unlock(); }
}
```

Fix: read under the read lock, release it, take the write lock, **re-check** `map.get(key)` (another thread may have loaded it), then load and put. Or drop the lock and use `ConcurrentHashMap.computeIfAbsent`.

## Related

### Prerequisites
- [[ReentrantLock & Conditions]] — the exclusive lock these generalise

### Builds on this
- [[ConcurrentHashMap Internals]] — per-bin locking as the alternative for maps
- [[Atomics & CAS]] — the version-stamp idea in its purest form
- [[Thread-Safe Class Design]] — LRU cache with a lock, and when striping beats it

### Problems that use it
- [[Design an LRU Cache]]
- [[Design a Key-Value Store]]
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
- [ ] Do I have any in-memory structure in a service whose read/write ratio would justify a reader-writer lock, and have I measured it?
- [ ] What is the actual cost of `readLock()` under 32 threads on my node type compared with a `StampedLock` optimistic read?
