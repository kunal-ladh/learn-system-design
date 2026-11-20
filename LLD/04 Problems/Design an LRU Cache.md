---
title: Design an LRU Cache
type: problem
category: Data Structures & Caches
tier: core
week: 4
patterns: [Strategy, Decorator, Proxy]
tags: [problem, lld, data-structures-caches]
aliases: [LRU Cache LLD, Least Recently Used cache design]
summary: "The cache everyone asks for: a hash map for O(1) lookup plus a doubly linked list for O(1) recency updates, capacity enforced on insert, then the production questions — thread safety (one lock, because reads reorder), an EvictionPolicy seam (LRU today, LFU/TTL tomorrow), a loader that runs outside the lock with per-key futures to stop miss storms, decorators for metrics and a read-through proxy — and the honest comparison with Caffeine."
related: ["[[Strategy]]", "[[Decorator]]", "[[Proxy]]", "[[Thread-Safe Class Design]]", "[[ReentrantLock & Conditions]]", "[[ConcurrentHashMap Internals]]", "[[Generics for LLD]]", "[[Design a Key-Value Store]]", "[[Design a Rate Limiter]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design an LRU Cache

> [!abstract] In one sentence
> `Cache<K, V>` keeps a `HashMap<K, Node>` for lookup and a sentinel-bounded doubly linked list for recency, moves a node to the head on every hit and evicts the tail on an insert at capacity — all O(1) — and because `get` mutates the list, the thread-safe version takes one lock per operation (not a read/write lock), keeps slow loaders outside that lock with a per-key `CompletableFuture` so a miss is loaded once, and exposes the policy behind an `EvictionPolicy` interface so LFU or TTL is a new class.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Why can a `ReadWriteLock` not protect an LRU cache's `get`? And: 1,000 requests miss the same key at once with a 200 ms loader — what does "load once" require beyond the lock?

## Requirements

**Functional**

1. `get(key)` returns the value if present and marks it most recently used; `put(key, value)` inserts or updates and marks it most recently used.
2. Fixed capacity; inserting beyond it evicts the least recently used entry.
3. `getOrLoad(key, loader)` loads on a miss, caching the result; a miss storm on one key triggers one load.
4. Optional TTL per entry (expired entries behave as absent); optional eviction listener.
5. Metrics: hits, misses, evictions, size.
6. Thread-safe for many readers and writers.

**Non-functional**: O(1) `get`/`put`; memory bounded by capacity; a slow loader must not block unrelated keys; swap LRU for LFU without touching callers.

**Out of scope**: distributed cache, persistence, weighted entries (mention `Weigher`), write-behind.

## Clarifying questions

| Ask | Assume |
|---|---|
| Capacity in entries or bytes? | Entries; mention a `Weigher` for bytes. |
| Does `put` on an existing key count as a use? | Yes. |
| TTL — per entry or global? | Global default with per-entry override; lazy expiry on read. |
| Null values? | Not allowed; `Optional` on reads. |
| Read/write ratio? | Reads dominate — which is why "reads mutate" matters. |
| Must I implement the list, or may I use `LinkedHashMap`? | Implement it; then say `LinkedHashMap(accessOrder=true)` is the standard-library equivalent. |

## Entities & relationships

Nouns: *cache, entry, key, value, capacity, recency list, node, eviction policy, loader, TTL, metrics, listener*. Verbs: *get, put, evict, touch, load, expire, record*.

`LruCache<K, V>` *has* an index (`HashMap<K, Node>`) and the list (sentinels `head`/`tail`); `Node` is an inner class with key, value, expiry, prev/next. `EvictionPolicy<K>` is the seam that decides which key to evict and is told about touches and inserts — for LRU it *is* the list; for LFU it is frequency buckets. `Loader` is a function. `CacheMetrics` is a value updated by a [[Decorator]] or inline counters. `RemovalListener` is called on eviction.

## Class diagram

```mermaid
classDiagram
    class Cache~K,V~ {
        <<interface>>
        +get(key) Optional~V~
        +put(key, value)
        +getOrLoad(key, loader) V
        +size() int
    }
    class LruCache~K,V~ {
        -index: Map~K,Node~
        -head: Node
        -tail: Node
        -capacity: int
        -lock: ReentrantLock
        -inFlight: ConcurrentHashMap~K,CompletableFuture~
    }
    class Node {
        -key: K
        -value: V
        -expiresAt: long
        -prev: Node
        -next: Node
    }
    class EvictionPolicy~K~ {
        <<interface>>
        +onAccess(key)
        +onInsert(key)
        +evict() K
    }
    class MeteredCache~K,V~ {
        -delegate: Cache~K,V~
        -hits: LongAdder
        -misses: LongAdder
    }
    Cache~K,V~ <|.. LruCache~K,V~
    Cache~K,V~ <|.. MeteredCache~K,V~
    LruCache~K,V~ *-- Node
    LruCache~K,V~ ..> EvictionPolicy~K~ : LRU is the list itself
    MeteredCache~K,V~ o-- Cache~K,V~ : decorates
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design an LRU Cache — Class diagram.excalidraw]]
> [[Design an LRU Cache — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] for **eviction** — the smell is a cache class rewritten for LFU; `EvictionPolicy` with `onAccess/onInsert/evict` lets LFU or ARC plug in. For LRU the policy's data structure *is* the linked list, so in the core code it is inlined and the interface is shown as the seam.
- [[Decorator]] for **metrics** and **logging** — `MeteredCache` wraps any `Cache` and counts; the core stays twenty lines shorter.
- [[Proxy]] for **read-through** — `getOrLoad` is a caching proxy over the loader; the per-key future is what makes it a proxy and not a race.
- Not used: Observer for eviction (a single `RemovalListener` callback is enough), Singleton (inject the cache), Builder (two parameters).

## Key flows

```mermaid
sequenceDiagram
    participant C1 as Caller 1
    participant C2 as Caller 2
    participant L as LruCache
    participant F as inFlight futures
    participant D as Loader
    C1->>L: getOrLoad(k)
    L->>L: lock: miss, unlock
    L->>F: computeIfAbsent(k, new future)
    C2->>L: getOrLoad(k)
    L->>F: computeIfAbsent(k): existing future
    L->>D: load(k) (caller 1 only)
    D-->>L: value
    L->>L: lock: put(k, value), unlock
    L->>F: complete future, remove k
    L-->>C1: value
    L-->>C2: value (from the future)
```

## API

```java
// snippet
interface Cache<K, V> {
    Optional<V> get(K key);
    void put(K key, V value);
    V getOrLoad(K key, Function<? super K, ? extends V> loader);   // one load per key at a time
    boolean remove(K key);
    int size();
}
```

## Concurrency

The invariant spans two structures (index and list) and `get` *writes* the list, so every public operation is one critical section under a single `ReentrantLock` — a `ReadWriteLock` cannot help because there are no read-only operations. The loader is never called under the lock: on a miss, `getOrLoad` registers a `CompletableFuture` per key in a `ConcurrentHashMap` (`computeIfAbsent`, atomic), the registering thread loads and completes it, and concurrent callers wait on the same future — one load per key, no lock held during I/O. Contention remedy if measured: stripe into N independent `LruCache`s by `hash(key) % N` (approximate LRU per stripe), which is what production caches do before going lock-free. Say: immutable (keys, values should be), atomic (the per-key future registration), locked (every structural operation).

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.*;
import java.util.function.*;

interface Cache<K, V> {
    Optional<V> get(K key);
    void put(K key, V value);
    V getOrLoad(K key, Function<? super K, ? extends V> loader);
    boolean remove(K key);
    int size();
}

final class LruCache<K, V> implements Cache<K, V> {
    private final class Node { final K key; V value; Node prev, next; Node(K k, V v) { key = k; value = v; } }

    private final int capacity;
    private final Map<K, Node> index = new HashMap<>();
    private final Node head = new Node(null, null), tail = new Node(null, null);         // sentinels
    private final ReentrantLock lock = new ReentrantLock();
    private final ConcurrentHashMap<K, CompletableFuture<V>> inFlight = new ConcurrentHashMap<>();
    private final BiConsumer<K, V> onEvict;

    LruCache(int capacity) { this(capacity, (k, v) -> {}); }
    LruCache(int capacity, BiConsumer<K, V> onEvict) {
        if (capacity <= 0) throw new IllegalArgumentException("capacity must be > 0");
        this.capacity = capacity; this.onEvict = onEvict;
        head.next = tail; tail.prev = head;
    }

    @Override public Optional<V> get(K key) {
        lock.lock();
        try {
            Node n = index.get(key);
            if (n == null) return Optional.empty();
            moveToHead(n);                                                   // a read mutates: exclusive lock, not a read lock
            return Optional.of(n.value);
        } finally { lock.unlock(); }
    }

    @Override public void put(K key, V value) {
        Objects.requireNonNull(key); Objects.requireNonNull(value);
        K evictedKey = null; V evictedValue = null;
        lock.lock();
        try {
            Node n = index.get(key);
            if (n != null) { n.value = value; moveToHead(n); return; }
            if (index.size() == capacity) {
                Node lru = tail.prev; unlink(lru); index.remove(lru.key);
                evictedKey = lru.key; evictedValue = lru.value;
            }
            n = new Node(key, value); index.put(key, n); linkAtHead(n);
        } finally { lock.unlock(); }
        if (evictedKey != null) onEvict.accept(evictedKey, evictedValue);   // listener runs outside the lock
    }

    @Override public V getOrLoad(K key, Function<? super K, ? extends V> loader) {
        Optional<V> hit = get(key);
        if (hit.isPresent()) return hit.get();
        CompletableFuture<V> mine = new CompletableFuture<>();
        CompletableFuture<V> existing = inFlight.putIfAbsent(key, mine);     // atomic: exactly one loader per key
        if (existing != null) return existing.join();                        // someone else is loading: wait for their result
        try {
            V v = loader.apply(key);                                          // outside the cache lock: slow I/O does not block other keys
            put(key, v);
            mine.complete(v);
            return v;
        } catch (RuntimeException e) {
            mine.completeExceptionally(e); throw e;                          // waiters fail too, rather than hanging
        } finally { inFlight.remove(key, mine); }
    }

    @Override public boolean remove(K key) {
        lock.lock();
        try { Node n = index.remove(key); if (n == null) return false; unlink(n); return true; }
        finally { lock.unlock(); }
    }

    @Override public int size() { lock.lock(); try { return index.size(); } finally { lock.unlock(); } }

    private void moveToHead(Node n) { unlink(n); linkAtHead(n); }
    private void unlink(Node n) { n.prev.next = n.next; n.next.prev = n.prev; }
    private void linkAtHead(Node n) { n.next = head.next; n.prev = head; head.next.prev = n; head.next = n; }
}

final class MeteredCache<K, V> implements Cache<K, V> {                      // decorator: counts without touching the core
    private final Cache<K, V> delegate;
    final java.util.concurrent.atomic.LongAdder hits = new java.util.concurrent.atomic.LongAdder(), misses = new java.util.concurrent.atomic.LongAdder();
    MeteredCache(Cache<K, V> delegate) { this.delegate = delegate; }
    public Optional<V> get(K key) { Optional<V> v = delegate.get(key); (v.isPresent() ? hits : misses).increment(); return v; }
    public void put(K key, V value) { delegate.put(key, value); }
    public V getOrLoad(K key, Function<? super K, ? extends V> loader) { return delegate.getOrLoad(key, k -> { misses.increment(); return loader.apply(k); }); }
    public boolean remove(K key) { return delegate.remove(key); }
    public int size() { return delegate.size(); }
}

class Demo {
    static void run() throws Exception {
        LruCache<String, String> core = new LruCache<>(2, (k, v) -> System.out.println("evicted " + k));
        MeteredCache<String, String> cache = new MeteredCache<>(core);
        cache.put("a", "1"); cache.put("b", "2"); cache.get("a"); cache.put("c", "3");   // evicts b (a was touched)
        System.out.println(cache.get("b").isPresent() + " " + cache.get("a").orElse("?"));   // false 1
        ExecutorService pool = Executors.newFixedThreadPool(8);
        java.util.concurrent.atomic.AtomicInteger loads = new java.util.concurrent.atomic.AtomicInteger();
        List<Future<String>> fs = new ArrayList<>();
        for (int i = 0; i < 100; i++) fs.add(pool.submit(() -> cache.getOrLoad("z", k -> { loads.incrementAndGet(); try { Thread.sleep(50); } catch (InterruptedException e) {} return "loaded"; })));
        for (Future<String> f : fs) f.get();
        pool.shutdown();
        System.out.println("loads=" + loads.get() + " hits=" + cache.hits.sum() + " misses=" + cache.misses.sum());   // loads=1
    }
}
```

## Extensions & follow-ups

- **TTL**: an `expiresAt` on the node; `get` treats an expired node as absent (unlink + remove under the lock); a background sweeper is optional. Say "lazy expiry keeps `get` O(1); a sweeper bounds memory for keys never read again".
- **LFU**: `EvictionPolicy` with frequency buckets (a `LinkedHashSet` per count and a min-count pointer) — O(1) with the "LFU in O(1)" structure; the cache code only calls `onAccess/onInsert/evict`.
- **Weighted entries**: `Weigher<K, V>` and `totalWeight`; eviction loops until under the limit.
- **Striping**: `N` caches by key hash for contention; approximate LRU per stripe.
- **Write-through / write-behind**: a `Store` port; write-behind needs a queue and the "dirty" flag per node.
- **Compare with Caffeine**: window-TinyLFU admission, async loading, striped buffers for recency — "I would use it in production and explain why it beats a plain LRU on hit ratio".

> [!question] What changes if…
> …`get` must not block other readers at all? (Caffeine's answer: record accesses in lock-free ring buffers and apply reorders in batches under the lock — recency becomes approximate; say that trade.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Hand-written list over `LinkedHashMap` | shows the O(1) mechanics the interviewer wants | 30 more lines; `LinkedHashMap(accessOrder=true)` is the production shortcut |
| One lock, not read/write | correctness for free (reads mutate) | throughput ceiling; stripe when measured |
| Loader outside the lock + per-key future | one load per key, no I/O under the lock | a second map to keep consistent; waiters block on `join` |
| Eviction listener outside the lock | listener cannot deadlock the cache | listener sees the eviction slightly after it happened |

## Red flags to avoid

> [!warning] What loses points here
> - `ReadWriteLock` with `get` under the read lock.
> - `ConcurrentHashMap` + unsynchronised list "because the map is thread-safe".
> - Loader called under the lock (every key waits for one slow load).
> - Eviction on `get` or capacity checked after insert with a `while` that evicts the node just added.
> - No sentinels: null checks on every link operation and the off-by-one bugs that follow.
> - Forgetting that `put` of an existing key is also a touch.

## Interview script

- **Minute 0–3**: "O(1) get and put, fixed capacity, LRU eviction, thread-safe, read-through with one load per key, TTL and metrics as follow-ups."
- **Minute 4–10**: hash map + doubly linked list with sentinels; `EvictionPolicy` as the seam; decorator for metrics; justify each in one sentence.
- **Minute 11–14**: the `Cache<K, V>` API; ask about null values and TTL.
- **Minute 15–19**: concurrency — "reads mutate, so one lock; loader outside it; per-key future for miss storms; striping if measured."
- **Minute 20–38**: code `get`, `put` with eviction, `moveToHead`, `getOrLoad`; narrate the sentinels.
- **Minute 39–45**: TTL, LFU in O(1), weights, and the Caffeine comparison.

## Related

### Patterns
- [[Strategy]] — eviction policy · [[Decorator]] — metrics · [[Proxy]] — read-through

### Concurrency
- [[Thread-Safe Class Design]] — the LRU as the worked example · [[ReentrantLock & Conditions]] · [[ConcurrentHashMap Internals]] — the in-flight map

### Similar problems
- [[Design a Key-Value Store]] — the cache grown into a store
- [[Design a Rate Limiter]] — per-key state with the same contention shape

### Framework
- [[45-Minute LLD Framework]] · [[Generics for LLD]] — `Cache<K, V>` and the loader's wildcards

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `put` with eviction and `getOrLoad` from memory; then explain in two sentences why the loader must run outside the lock and what the per-key future adds.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Implement LFU in O(1) behind `EvictionPolicy` and confirm the cache class did not change.
- [ ] With 16 stripes, how approximate does LRU become, and does it matter for a hit ratio?
