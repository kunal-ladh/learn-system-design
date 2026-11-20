---
title: Thread-Safe Class Design
type: concept
category: Concurrency
tags: [concept, concurrency, thread-safety]
aliases: [Thread safety, Designing thread-safe classes, Confinement, Invariants under concurrency]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[Concurrency in LLD Interviews]]", "[[synchronized & Intrinsic Locks]]", "[[ReentrantLock & Conditions]]", "[[Atomics & CAS]]", "[[ConcurrentHashMap Internals]]", "[[Java Memory Model & Happens-Before]]", "[[Double-Checked Locking & Safe Publication]]", "[[Design an LRU Cache]]", "[[Design a Rate Limiter]]", "[[Design BookMyShow]]"]
summary: "A class is thread-safe when its invariants hold under any interleaving of calls, and the design method is to list the invariants, find every compound action that could observe a broken one (check-then-act, read-modify-write, multi-field updates), and protect each with the cheapest adequate tool — immutability, confinement, an atomic, a concurrent collection, or a lock whose scope covers exactly the compound action; the note builds a thread-safe LRU cache, a token-bucket rate limiter and an ID generator this way and names the questions interviewers ask about each."
created: 2026-11-10
updated: 2026-11-10
---

# Thread-Safe Class Design

> [!abstract] In one sentence
> Thread safety is a property of invariants, not of keywords: write down what must always be true (`size <= capacity`, `tokens <= capacity`, ids never repeat), find the compound actions that can break it between two threads (check-then-act, read-modify-write, two fields updated together), and give each one the smallest protection that makes it atomic — immutable values need nothing, a counter needs an atomic, a map needs `ConcurrentHashMap`'s compute methods, and an LRU needs one lock around get-and-reorder because reads mutate.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> An LRU cache built on `ConcurrentHashMap` plus a doubly linked list "for recency". Which operation is the race — `put`, `get`, or eviction — and why does using a concurrent map not help? Then: a token bucket with `AtomicLong tokens` — is `if (tokens.get() > 0) tokens.decrementAndGet()` safe?

## Definition

- **Invariant** — a condition that must hold between operations: `size <= capacity`, `head` is the most recently used, `balance >= 0`, each id issued once.
- **Compound action** — several steps that must appear atomic to keep an invariant: check-then-act (`if (!map.containsKey(k)) map.put(k, v)`), read-modify-write (`count++`), multi-variable updates (move a node and update a map).
- **The tools, cheapest first**: *immutability* (no shared mutable state — nothing to protect); *confinement* (state owned by one thread, e.g. a worker's local map; or stack-confined); *atomics* (`AtomicLong`, `AtomicReference.compareAndSet`) for single-variable invariants; *concurrent collections* (`ConcurrentHashMap.compute*`, `ConcurrentLinkedQueue`, `CopyOnWriteArrayList`) for per-key invariants; *locks* (`synchronized`, `ReentrantLock`, `ReadWriteLock`, striped locks) for multi-variable invariants, scoped to the compound action; *thread-safe delegation* (build on classes that are already safe and do not add compound actions across them).
- **Publication** — a safely constructed object must be *published* safely (final fields, volatile, or through a concurrent structure) for other threads to see it complete ([[Double-Checked Locking & Safe Publication]]).

## Problem solved

Code that is correct single-threaded and silently wrong under load: a cache that over-fills, a limiter that admits twice its budget at the boundary, an id generator that repeats once a year. The method — invariants, compound actions, smallest protection — finds the race on the whiteboard instead of in production, and it is exactly what the interviewer's "what about concurrency?" is asking you to perform.

## How it works

```mermaid
flowchart TD
    i["list the invariants"] --> c["find compound actions<br/>that can break each"]
    c --> q{"shared mutable state?"}
    q -->|"no"| im["immutable or confined:<br/>nothing to do"]
    q -->|"one variable"| at["atomic: CAS / increment"]
    q -->|"per key"| chm["ConcurrentHashMap.compute* /<br/>per-key lock"]
    q -->|"several variables together"| lock["one lock scoped to the<br/>compound action"]
    lock --> cost{"contention too high?"}
    cost -->|"yes"| stripe["stripe the lock / RW lock /<br/>reduce the critical section"]
    cost -->|"no"| done["done: document the invariant"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Thread-Safe Class Design — How it works.excalidraw]]
> [[Thread-Safe Class Design — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## The race

The LRU `get` that reorders — two readers of different keys both move their node to the head, and the list links are updated in two interleaved halves:

```mermaid
sequenceDiagram
    participant T1 as T1 get(A)
    participant L as linked list
    participant T2 as T2 get(B)
    T1->>L: unlink A (A.prev.next = A.next)
    T2->>L: unlink B (B.prev.next = B.next)
    T1->>L: A.next = head, head.prev = A
    T2->>L: B.next = head, head.prev = B
    T1->>L: head = A
    T2->>L: head = B
    Note over T1,T2: head = B but A.next = old head and B.next = old head — A is now unreachable from head, size is wrong, eviction will skip it forever
```

A concurrent map does not help because the invariant spans *two* structures (map and list); only a lock around the compound action restores it.

## Fix it

The three classes the brief asks for, each designed by the method above.

**1. LRU cache** — invariants: `map.size() == list.size() <= capacity`; the list order is recency. Every operation touches both structures, so one lock scoped to the whole operation; reads mutate, so no read/write split. `computeIfAbsent` with a loader is kept *outside* the lock when the loader is slow (compute, then insert; tolerate a duplicate load):

```java
import java.util.*;
import java.util.concurrent.locks.*;
import java.util.function.*;

final class LruCache<K, V> {
    private final class Node { final K key; V value; Node prev, next; Node(K k, V v) { key = k; value = v; } }
    private final int capacity;
    private final Map<K, Node> index = new HashMap<>();
    private final Node head = new Node(null, null), tail = new Node(null, null);   // sentinels: no null checks in link/unlink
    private final ReentrantLock lock = new ReentrantLock();

    LruCache(int capacity) {
        if (capacity <= 0) throw new IllegalArgumentException("capacity");
        this.capacity = capacity; head.next = tail; tail.prev = head;
    }

    Optional<V> get(K key) {
        lock.lock();
        try {
            Node n = index.get(key);
            if (n == null) return Optional.empty();
            moveToFront(n);                                            // a read is a write: hence the exclusive lock
            return Optional.of(n.value);
        } finally { lock.unlock(); }
    }

    void put(K key, V value) {
        lock.lock();
        try {
            Node n = index.get(key);
            if (n != null) { n.value = value; moveToFront(n); return; }
            if (index.size() == capacity) {                            // invariant: never exceed capacity
                Node lru = tail.prev; unlink(lru); index.remove(lru.key);
            }
            n = new Node(key, value); index.put(key, n); linkFront(n);
        } finally { lock.unlock(); }
    }

    V getOrLoad(K key, Function<? super K, ? extends V> loader) {      // slow loader outside the lock; duplicate loads tolerated
        Optional<V> hit = get(key);
        if (hit.isPresent()) return hit.get();
        V v = loader.apply(key);
        put(key, v);
        return v;
    }

    int size() { lock.lock(); try { return index.size(); } finally { lock.unlock(); } }

    private void moveToFront(Node n) { unlink(n); linkFront(n); }
    private void unlink(Node n) { n.prev.next = n.next; n.next.prev = n.prev; }
    private void linkFront(Node n) { n.next = head.next; n.prev = head; head.next.prev = n; head.next = n; }
}
```

**2. Token-bucket rate limiter** — invariants: `0 <= tokens <= capacity`; refill is a function of elapsed time; a permit is granted only if a token is consumed. Two fields (`tokens`, `lastRefill`) change together, so the per-key bucket is a small locked object; keys are independent, so buckets live in a `ConcurrentHashMap` and contention is per key, not per limiter:

```java
import java.time.*;
import java.util.concurrent.*;

final class TokenBucketLimiter {
    private static final class Bucket {                               // two coupled fields: guarded by the bucket's own monitor
        double tokens; long lastNanos;
        Bucket(double tokens, long now) { this.tokens = tokens; this.lastNanos = now; }
    }
    private final double capacity, refillPerSecond;
    private final ConcurrentHashMap<String, Bucket> buckets = new ConcurrentHashMap<>();
    private final Clock clock;

    TokenBucketLimiter(int capacity, double refillPerSecond, Clock clock) {
        if (capacity <= 0 || refillPerSecond <= 0) throw new IllegalArgumentException();
        this.capacity = capacity; this.refillPerSecond = refillPerSecond; this.clock = clock;
    }

    boolean tryAcquire(String key) {
        long now = nanos();
        Bucket b = buckets.computeIfAbsent(key, k -> new Bucket(capacity, now));   // per-key creation is atomic
        synchronized (b) {                                                          // refill + consume is one compound action
            double refilled = (now - b.lastNanos) / 1e9 * refillPerSecond;
            if (refilled > 0) { b.tokens = Math.min(capacity, b.tokens + refilled); b.lastNanos = now; }
            if (b.tokens < 1) return false;
            b.tokens -= 1;
            return true;
        }
    }

    private long nanos() { Instant i = clock.instant(); return i.getEpochSecond() * 1_000_000_000L + i.getNano(); }
}
```

**3. ID generator** — invariant: never the same id twice, across threads, and ideally sortable. A single `AtomicLong` suffices in one process; the Snowflake shape (timestamp, node id, sequence) needs the sequence-and-timestamp pair to change together, so it is a tiny `synchronized` method — contention is fine because the critical section is nanoseconds:

```java
import java.time.*;
import java.util.concurrent.atomic.*;

final class IdGenerators {
    static final class Counter {                                    // one variable: an atomic is the whole design
        private final AtomicLong next = new AtomicLong();
        long next() { return next.incrementAndGet(); }
    }

    static final class Snowflake {                                  // 41 bits ms timestamp | 10 bits node | 12 bits sequence
        private static final long EPOCH = 1_700_000_000_000L;
        private final long nodeId;
        private long lastMs = -1, sequence = 0;                      // coupled: guarded by this
        private final Clock clock;
        Snowflake(long nodeId, Clock clock) { if (nodeId < 0 || nodeId > 1023) throw new IllegalArgumentException(); this.nodeId = nodeId; this.clock = clock; }

        synchronized long next() {
            long ms = clock.millis();
            if (ms < lastMs) throw new IllegalStateException("clock moved backwards by " + (lastMs - ms) + " ms");   // never issue a duplicate: fail
            if (ms == lastMs) {
                sequence = (sequence + 1) & 0xFFF;
                if (sequence == 0) { while ((ms = clock.millis()) <= lastMs) { Thread.onSpinWait(); } }   // 4096 per ms exhausted: wait for the next ms
            } else sequence = 0;
            lastMs = ms;
            return ((ms - EPOCH) << 22) | (nodeId << 12) | sequence;
        }
    }
}
```

## Java example

The three under a quick concurrent check — `n` threads hammering each class and the invariants asserted afterwards:

```java
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class Harness {
    static void run() throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(8);
        // LRU: capacity never exceeded
        LruCache<Integer, Integer> cache = new LruCache<>(100);
        List<Future<?>> fs = new ArrayList<>();
        for (int t = 0; t < 8; t++) fs.add(pool.submit(() -> { for (int i = 0; i < 10_000; i++) { cache.put(i % 500, i); cache.get(i % 300); } }));
        for (Future<?> f : fs) f.get();
        System.out.println("lru size " + cache.size() + " <= 100");
        // limiter: at most capacity permits in a frozen instant
        TokenBucketLimiter limiter = new TokenBucketLimiter(50, 1, Clock.fixed(Instant.EPOCH, ZoneOffset.UTC));
        AtomicInteger granted = new AtomicInteger();
        fs.clear();
        for (int t = 0; t < 8; t++) fs.add(pool.submit(() -> { for (int i = 0; i < 100; i++) if (limiter.tryAcquire("k")) granted.incrementAndGet(); }));
        for (Future<?> f : fs) f.get();
        System.out.println("granted " + granted.get() + " == 50");
        // ids: unique
        IdGenerators.Snowflake ids = new IdGenerators.Snowflake(7, Clock.systemUTC());
        Set<Long> seen = ConcurrentHashMap.newKeySet();
        fs.clear();
        for (int t = 0; t < 8; t++) fs.add(pool.submit(() -> { for (int i = 0; i < 5_000; i++) seen.add(ids.next()); }));
        for (Future<?> f : fs) f.get();
        System.out.println("unique ids " + seen.size() + " == 40000");
        pool.shutdown();
    }
}

final class LruCache<K, V> {                                         // minimal copy so this block compiles on its own
    private final int capacity; private final LinkedHashMap<K, V> map;
    LruCache(int capacity) { this.capacity = capacity; this.map = new LinkedHashMap<>(16, 0.75f, true) { protected boolean removeEldestEntry(Map.Entry<K, V> e) { return size() > LruCache.this.capacity; } }; }
    synchronized Optional<V> get(K k) { return Optional.ofNullable(map.get(k)); }
    synchronized void put(K k, V v) { map.put(k, v); }
    synchronized int size() { return map.size(); }
}

final class TokenBucketLimiter {
    private final double capacity, refill; private final Clock clock;
    private final ConcurrentHashMap<String, double[]> b = new ConcurrentHashMap<>();
    TokenBucketLimiter(int capacity, double refill, Clock clock) { this.capacity = capacity; this.refill = refill; this.clock = clock; }
    boolean tryAcquire(String key) {
        long now = clock.millis();
        double[] s = b.computeIfAbsent(key, k -> new double[]{capacity, now});
        synchronized (s) { s[0] = Math.min(capacity, s[0] + (now - s[1]) / 1000.0 * refill); s[1] = now; if (s[0] < 1) return false; s[0] -= 1; return true; }
    }
}

final class IdGenerators {
    static final class Snowflake {
        private final long nodeId; private long lastMs = -1, seq; private final Clock clock;
        Snowflake(long nodeId, Clock clock) { this.nodeId = nodeId; this.clock = clock; }
        synchronized long next() {
            long ms = clock.millis();
            if (ms == lastMs) { seq = (seq + 1) & 0xFFF; if (seq == 0) while ((ms = clock.millis()) <= lastMs) Thread.onSpinWait(); } else seq = 0;
            lastMs = ms; return ((ms - 1_700_000_000_000L) << 22) | (nodeId << 12) | seq;
        }
    }
}
```

## Trade-offs

| Choice | You gain | You sacrifice |
|---|---|---|
| One lock per LRU | Simple, correct, every invariant covered | Serialises all callers; fine to ~100k ops/s, then stripe or use Caffeine |
| Per-key buckets in `ConcurrentHashMap` | Contention per key only | Memory per key; needs eviction of idle keys |
| `synchronized` Snowflake | Trivially correct, nanosecond critical section | A hot id generator on 64 cores still queues — shard by node id |
| Loader outside the lock | No slow I/O under the lock | Duplicate loads on a miss storm; use per-key futures when loads are expensive |
| Immutable values everywhere | Free sharing, no publication bugs | Allocation per change; fine for everything but hot counters |

## Pitfalls

> [!warning] What goes wrong
> - `ConcurrentHashMap` + a second structure (list, counter, index) with no lock across both: each is safe, the pair is not.
> - `if (atomic.get() > 0) atomic.decrementAndGet()` — check-then-act on an atomic is still a race; use `updateAndGet` or a CAS loop.
> - Lock scope too small (lock inside `moveToFront` but not around `get`'s read of the map) or too large (I/O under the lock).
> - A `volatile` field used for `count++` — visibility, not atomicity.
> - Unsynchronised lazy initialisation and unsafe publication of a half-built object ([[Double-Checked Locking & Safe Publication]]).
> - Synchronising on a boxed `Integer`/`String` (shared instances) or on `this` of a publicly reachable object (external callers can deadlock you).
> - Forgetting the clock: `System.currentTimeMillis()` inside the limiter makes it untestable and skews under NTP; inject a `Clock`.
> - Claiming "thread-safe" without naming the invariant; the interviewer will ask which operation is atomic and why.

## How it shows up in Spring Boot services

Singleton beans are shared by every request thread: any mutable field on a `@Service` needs this analysis (most should have none). Caches are Caffeine (`Cache.get(key, loader)` guarantees one load per key); rate limiting is Bucket4j or Resilience4j in-process and Redis-scripted across pods — the per-key bucket above is what those libraries do; ids are database sequences, UUIDv7, or a Snowflake node per pod with the node id from the pod ordinal. The cross-pod versions of these invariants move to the database (`SELECT … FOR UPDATE`, optimistic versions) or Redis (atomic Lua) — say so when the problem is "distributed".

## Interview script

"Let me name the invariants: size never exceeds capacity and the list order is recency. Both `get` and `put` touch the map and the list, so every operation is one critical section under a single lock — a read lock would not help because `get` reorders. The loader runs outside the lock; I accept a duplicate load rather than hold the lock during I/O. For the limiter, refill-and-consume is one compound action per key, so buckets are per-key objects in a concurrent map and the lock is on the bucket. For ids, one `AtomicLong` in-process, a Snowflake with a tiny `synchronized` method when they must be sortable across nodes." Then: "if contention shows up I would stripe the LRU lock by key hash or move to Caffeine."

## Spot the bug

```java
// snippet — find the three races
class Inventory {
    private final ConcurrentHashMap<String, Integer> stock = new ConcurrentHashMap<>();
    private volatile int reserved;
    boolean reserve(String sku, int qty) {
        if (stock.get(sku) >= qty) {                 // 1: check-then-act across two calls
            stock.put(sku, stock.get(sku) - qty);
            reserved += qty;                         // 2: volatile read-modify-write
            return true;
        }
        return false;
    }
    int available(String sku) { return stock.get(sku) - reserved; }   // 3: reads two things that change together, without the lock
}
```

> [!example]- The fix
> `stock.compute(sku, (k, v) -> v != null && v >= qty ? v - qty : v)` with a flag captured in an `int[]`/`AtomicBoolean` to know whether it succeeded, `AtomicInteger reserved` updated inside the same compute lambda only if you accept that `reserved` can lag — or, since `stock` and `reserved` form one invariant, one lock around the pair.

## Related

### Prerequisites
- [[Java Memory Model & Happens-Before]] — why visibility needs an edge
- [[synchronized & Intrinsic Locks]] and [[ReentrantLock & Conditions]] — the lock tools
- [[Atomics & CAS]] and [[ConcurrentHashMap Internals]] — the lock-free tools

### Builds on this
- [[Concurrency in LLD Interviews]] — the three sentences this analysis produces
- [[Double-Checked Locking & Safe Publication]] — the publication half
- [[Deadlock, Livelock & Starvation]] — what happens when locks nest

### Problems that use it
- [[Design an LRU Cache]] · [[Design a Rate Limiter]] · [[Design BookMyShow]] · [[Design a Parking Lot]] · [[Design a Concurrent HashMap]]

## Personal understanding

> [!question] Explain it without the note
> Write the LRU `get` and `put` from memory and name the invariant each line protects; then explain why a `ReadWriteLock` is the wrong tool here.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can list a class's invariants and compound actions on a whiteboard
- [ ] I can name when NOT to lock (immutable, confined, single atomic)
- [ ] I can write the LRU, token bucket and Snowflake in fifteen minutes
- [ ] I can explain lock scope and striping to a colleague

## Open questions
- [ ] Implement the per-key future variant of `getOrLoad` so a miss storm performs one load; what happens when the loader throws?
- [ ] For the LRU under 8 threads, measure a single lock versus 16 striped locks with JMH — at what hit ratio does striping win?
