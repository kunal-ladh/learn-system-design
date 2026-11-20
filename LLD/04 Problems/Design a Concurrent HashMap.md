---
title: Design a Concurrent HashMap
type: problem
category: Stretch
tier: stretch
week: 8
patterns: [Lock striping, Safe publication]
tags: [problem, lld, stretch, concurrency]
aliases: [Thread-safe hash map design, Striped map, Implement ConcurrentHashMap]
summary: "Split the table into independently locked segments chosen by the high bits of the hash so writers to different segments never contend, make reads lock-free by publishing fully built nodes through volatile slots (an AtomicReferenceArray table, volatile value and next), resize one segment at a time by copying nodes into a bigger table and swapping the reference, and offer per-key atomic merge under the segment lock — then explain what the JDK does differently since Java 8 (CAS on empty bins, synchronized on the bin head, trees, cooperative resize, striped counters)."
related: ["[[ConcurrentHashMap Internals]]", "[[ReentrantLock & Conditions]]", "[[Java Memory Model & Happens-Before]]", "[[Atomics & CAS]]", "[[Double-Checked Locking & Safe Publication]]", "[[Design an LRU Cache]]", "[[Design a Key-Value Store]]"]
priority: medium
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design a Concurrent HashMap

> [!abstract] In one sentence
> `StripedMap` hashes a key once, uses the high bits to pick one of N `Segment`s and the low bits to pick a bucket inside it; `put`, `remove` and `merge` take only that segment's lock, `get` takes no lock at all because every node it can reach was published through a volatile write, and a segment that grows past its load factor copies its nodes into a table twice the size and swaps one reference — sixteen writers can proceed at once, readers never wait, and nothing ever sees a half-built node.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `Collections.synchronizedMap(new HashMap<>())` is thread-safe. Give two reasons an interviewer would still reject it for a cache hit by 64 threads, and say which operation a plain `HashMap` breaks first under concurrency.

## Requirements

**Functional**

1. `get`, `put`, `putIfAbsent`, `remove`, `containsKey`, `size`.
2. Per-key atomic read-modify-write: `merge(key, value, fn)` (and `compute` by extension).
3. `null` keys and values are rejected (a `null` return must mean "absent").
4. Grows automatically; never needs external locking for single operations.
5. Iteration is weakly consistent: never throws `ConcurrentModificationException`, may or may not reflect concurrent updates.

**Non-functional**: reads are lock-free and never block; writes to different segments run in parallel; a resize blocks only one segment; memory visibility is correct by construction (no data races under the Java Memory Model); `size` is O(segments).

**Out of scope, say it out loud**: tree bins for collision attacks, cooperative multi-threaded resize, bulk parallel operations — name them as what the JDK adds.

## Clarifying questions

| Ask | Assume |
|---|---|
| Read-heavy or write-heavy? | Read-heavy with steady writes (a cache) — the reason reads must be lock-free. |
| Exact `size()`? | Weakly consistent sum; an exact snapshot means locking every segment in order. |
| Null keys/values? | Rejected. |
| Compound operations? | `putIfAbsent` and `merge` atomic per key; multi-key transactions out of scope. |
| Concurrency level? | Fixed number of segments (power of two), 16 by default. |
| Is this "reimplement the JDK"? | No — design a correct striped map, then discuss how the JDK improves on it. |

## Entities & relationships

Nouns: *map, segment (stripe), lock, table, bucket, node, hash, load factor, resize*. Verbs: *hash, locate, lock, publish, link, unlink, copy, swap*.

`StripedMap` owns an array of `Segment`s. A `Segment` owns a lock, a volatile reference to its table (an `AtomicReferenceArray<Node>`), and a count. A `Node` holds an immutable hash and key, a volatile value and a volatile next pointer.

## Class diagram

```mermaid
classDiagram
    class StripedMap {
        -segments: Segment[]
        -segmentShift: int
        -segmentMask: int
        +get(key) V
        +put(key, value) V
        +putIfAbsent(key, value) V
        +remove(key) V
        +merge(key, value, fn) V
        +size() int
    }
    class Segment {
        -lock: ReentrantLock
        -table: AtomicReferenceArray~Node~
        -count: int
        +get(hash, key) V
        +put(hash, key, value, onlyIfAbsent) V
        +remove(hash, key) V
        +merge(hash, key, value, fn) V
        -resize()
    }
    class Node {
        -hash: int
        -key: K
        -value: V
        -next: Node
    }
    StripedMap "1" *-- "16" Segment
    Segment "1" *-- "*" Node
    Node --> Node : next
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Concurrent HashMap — Class diagram.excalidraw]]
> [[Design a Concurrent HashMap — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- **Lock striping** — one lock per segment instead of one per map; contention drops by the number of stripes for uniformly hashed keys. The smell it fixes: every thread queuing on one monitor for unrelated keys.
- **Safe publication** — a node is fully constructed, then made reachable by one volatile write (`table.set` or `prev.next = …`); readers therefore never see a partially initialised node ([[Double-Checked Locking & Safe Publication]]).
- **Copy on resize** — never relink nodes a reader may be traversing; build new nodes in a new table and swap one reference.
- Honest note for the interview: this problem is about a concurrency *technique*, not a GoF pattern. Forcing Strategy or Factory into it is a red flag.

## Key flows

```mermaid
sequenceDiagram
    participant W1 as Writer 1 (key in segment 3)
    participant W2 as Writer 2 (key in segment 9)
    participant R as Reader (key in segment 3)
    participant S3 as Segment 3
    participant S9 as Segment 9
    par different segments, no contention
        W1->>S3: lock, walk bucket, build node, table.set (volatile), unlock
        W2->>S9: lock, walk bucket, update value (volatile), unlock
    end
    R->>S3: read table reference (volatile), walk bucket, no lock
    S3-->>R: old value or new value, never a half-built node
    Note over S3: resize copies nodes into a bigger table, then table = bigger
    R->>S3: a reader on the old table finishes its walk safely
```

## API

```java
// snippet
interface ConcurrentMapLite<K, V> {
    V get(Object key);                                    // lock-free
    V put(K key, V value);                                // returns the previous value or null
    V putIfAbsent(K key, V value);                        // atomic check-then-act
    V remove(Object key);
    V merge(K key, V value, BinaryOperator<V> remap);     // atomic per key: insert, or combine with the existing value
    boolean containsKey(Object key);
    int size();                                           // weakly consistent
}
```

## Concurrency

This *is* the concurrency section, so say the three invariants. **One**: all structural changes to a segment (insert, unlink, resize, count) happen under that segment's lock — writers to the same segment are serialised, writers to different segments are independent. **Two**: readers take no lock and rely on happens-before from volatile reads — the segment's `table` reference is volatile, each slot is read through `AtomicReferenceArray.get` (a volatile read), and `Node.value` / `Node.next` are volatile, so a reader sees a consistent, fully built chain as of some recent moment ([[Java Memory Model & Happens-Before]]). **Three**: resize never mutates nodes reachable from the old table; it copies into new nodes, so a reader that started on the old table completes on an intact snapshot. Compound user logic (`if (!map.containsKey(k)) map.put(k, v)`) is still a race — that's what `putIfAbsent` and `merge` are for. The remap function runs under the segment lock, so it must be short and must not touch the map again (the JDK throws `IllegalStateException: Recursive update` for the same reason).

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;
import java.util.function.*;

final class StripedMap<K, V> {
    private static final class Node<K, V> {
        final int hash; final K key; volatile V value; volatile Node<K, V> next;        // immutable identity, volatile links
        Node(int hash, K key, V value, Node<K, V> next) { this.hash = hash; this.key = key; this.value = value; this.next = next; }
    }

    private static final class Segment<K, V> {
        private final ReentrantLock lock = new ReentrantLock();
        private volatile AtomicReferenceArray<Node<K, V>> table = new AtomicReferenceArray<>(16);   // swapped wholesale on resize
        private volatile int count;                                                         // written under the lock, read anywhere

        V get(int h, Object key) {                                                          // no lock: every hop is a volatile read
            AtomicReferenceArray<Node<K, V>> t = table;
            for (Node<K, V> n = t.get(h & (t.length() - 1)); n != null; n = n.next) if (n.hash == h && n.key.equals(key)) return n.value;
            return null;
        }
        V put(int h, K key, V value, boolean onlyIfAbsent) {
            lock.lock();
            try {
                AtomicReferenceArray<Node<K, V>> t = table; int i = h & (t.length() - 1);
                for (Node<K, V> n = t.get(i); n != null; n = n.next) if (n.hash == h && n.key.equals(key)) { V old = n.value; if (!onlyIfAbsent) n.value = value; return old; }
                t.set(i, new Node<>(h, key, value, t.get(i)));                              // build fully, then publish with one volatile write
                if (++count > t.length() * 3 / 4) resize();
                return null;
            } finally { lock.unlock(); }
        }
        V merge(int h, K key, V value, BinaryOperator<V> remap) {                           // atomic per key
            lock.lock();
            try {
                AtomicReferenceArray<Node<K, V>> t = table; int i = h & (t.length() - 1);
                for (Node<K, V> n = t.get(i); n != null; n = n.next) if (n.hash == h && n.key.equals(key)) { V merged = remap.apply(n.value, value); n.value = merged; return merged; }
                t.set(i, new Node<>(h, key, value, t.get(i)));
                if (++count > t.length() * 3 / 4) resize();
                return value;
            } finally { lock.unlock(); }
        }
        V remove(int h, Object key) {
            lock.lock();
            try {
                AtomicReferenceArray<Node<K, V>> t = table; int i = h & (t.length() - 1);
                Node<K, V> prev = null;
                for (Node<K, V> n = t.get(i); n != null; prev = n, n = n.next) {
                    if (n.hash != h || !n.key.equals(key)) continue;
                    if (prev == null) t.set(i, n.next); else prev.next = n.next;           // a reader standing on n still reaches n.next
                    count--; return n.value;
                }
                return null;
            } finally { lock.unlock(); }
        }
        private void resize() {                                                             // caller holds the lock
            AtomicReferenceArray<Node<K, V>> old = table, bigger = new AtomicReferenceArray<>(old.length() * 2);
            for (int i = 0; i < old.length(); i++)
                for (Node<K, V> n = old.get(i); n != null; n = n.next) { int j = n.hash & (bigger.length() - 1); bigger.set(j, new Node<>(n.hash, n.key, n.value, bigger.get(j))); }   // copy, never relink
            table = bigger;                                                                 // readers on the old table finish on an intact snapshot
        }
    }

    private final Segment<K, V>[] segments; private final int segmentShift, segmentMask;

    @SuppressWarnings("unchecked")
    StripedMap(int concurrencyLevel) {
        int n = Integer.highestOneBit(Math.max(1, concurrencyLevel - 1)) << 1; if (concurrencyLevel <= 1) n = 1;   // next power of two
        segments = (Segment<K, V>[]) new Segment[n];
        for (int i = 0; i < n; i++) segments[i] = new Segment<>();
        segmentMask = n - 1; segmentShift = 32 - Integer.numberOfTrailingZeros(n);
    }
    private static int spread(Object key) { int h = Objects.requireNonNull(key, "null keys are not allowed").hashCode(); return h ^ (h >>> 16); }
    private Segment<K, V> segmentFor(int h) { return segments[segmentMask == 0 ? 0 : (h >>> segmentShift) & segmentMask]; }   // high bits pick the stripe, low bits the bucket

    V get(Object key) { int h = spread(key); return segmentFor(h).get(h, key); }
    boolean containsKey(Object key) { return get(key) != null; }
    V put(K key, V value) { int h = spread(key); return segmentFor(h).put(h, key, Objects.requireNonNull(value), false); }
    V putIfAbsent(K key, V value) { int h = spread(key); return segmentFor(h).put(h, key, Objects.requireNonNull(value), true); }
    V merge(K key, V value, BinaryOperator<V> remap) { int h = spread(key); return segmentFor(h).merge(h, key, Objects.requireNonNull(value), remap); }
    V remove(Object key) { int h = spread(key); return segmentFor(h).remove(h, key); }
    int size() { long sum = 0; for (Segment<K, V> s : segments) sum += s.count; return (int) Math.min(sum, Integer.MAX_VALUE); }   // weakly consistent
}

class Demo {
    static void run() throws Exception {
        StripedMap<String, Integer> map = new StripedMap<>(16);
        int threads = 8, perThread = 10_000;
        try (ExecutorService pool = Executors.newFixedThreadPool(threads)) {
            for (int t = 0; t < threads; t++) { int id = t; pool.submit(() -> { for (int i = 0; i < perThread; i++) { map.merge("hits", 1, Integer::sum); map.put(id + ":" + i, i); } }); }
        }                                                                                   // close() waits for the tasks
        System.out.println(map.get("hits") + " " + map.size() + " " + map.putIfAbsent("hits", -1) + " " + map.remove("3:42") + " " + map.get("3:42"));
        // 80000 80001 80000 42 null
    }
}
```

## Extensions & follow-ups

- **What the JDK does since Java 8** ([[ConcurrentHashMap Internals]]): no segments — one table; an empty bin is filled with a CAS, a non-empty bin is locked with `synchronized` on its head node (a lock per *bin*, not per stripe); bins with 8+ nodes become red-black trees; resize is cooperative (threads that hit a `ForwardingNode` help move bins); `size` uses striped counter cells like `LongAdder`.
- **Exact size / snapshot**: lock all segments in index order (a fixed order prevents deadlock), sum, unlock in reverse.
- **Weakly consistent iterator**: walk segment by segment over the table reference captured at the start of each segment.
- **`computeIfAbsent` with a loader**: the same lock-held shape as `merge`; document that the function must not re-enter the map.
- **Read-mostly alternative**: copy-on-write map with a single volatile reference when writes are rare.
- **Striped locks without owning the table**: Guava's `Striped<Lock>` for protecting external per-key state.

> [!question] What changes if…
> …keys are adversarial and all collide into one bucket? (A segment's chain degrades to O(n); the JDK's answer is treeification for `Comparable` keys plus per-bin locks. Here you would add a tree bin or at least a randomised hash seed.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Lock per segment | N-way write parallelism with ordinary locks | a hot segment still serialises; the JDK locks per bin |
| Lock-free reads via volatile hops | readers never block or deadlock | readers may see a value one write old; volatile reads have a small cost |
| Copy nodes on resize | readers never see a broken chain | garbage proportional to the segment per resize |
| Weakly consistent `size` | O(segments), no global pause | not a point-in-time answer |
| Remap under the lock | per-key atomicity | long functions stall a whole segment |

## Red flags to avoid

> [!warning] What loses points here
> - One global lock ("just synchronise every method") presented as the design.
> - Non-volatile `next`/`value` with lock-free reads — a data race the interviewer will find.
> - Relinking existing nodes during resize while readers traverse them.
> - Allowing `null` values, then being unable to tell "absent" from "mapped to null".
> - `containsKey` followed by `put` in the caller, called atomic.
> - Claiming `size()` is exact.

## Interview script

- **Minute 0–4**: "A map safe for concurrent use with lock-free reads, parallel writes, per-key atomic merge, auto-resize, weakly consistent size; nulls rejected; trees and cooperative resize out of scope but I'll describe them."
- **Minute 5–14**: draw segments → table → node chains; high bits pick the segment, low bits the bucket; state the three invariants (structural changes under the segment lock, volatile hops for readers, copy on resize).
- **Minute 15–19**: the API; ask about read/write mix and exact size.
- **Minute 20–24**: memory visibility — why `AtomicReferenceArray` and volatile fields, safe publication of nodes.
- **Minute 25–40**: code `Segment.get`, `put`, `remove`, `resize`, then `merge`.
- **Minute 41–45**: JDK 8 design (CAS + per-bin `synchronized`, tree bins, forwarding nodes, counter cells), exact snapshots, recursive update pitfall.

## Related

### Patterns
- Lock striping and safe publication are techniques rather than GoF patterns — see [[Thread-Safe Class Design]] for the catalogue.

### Concurrency
- [[ConcurrentHashMap Internals]] — the real thing · [[Java Memory Model & Happens-Before]] — why the volatile hops are enough · [[ReentrantLock & Conditions]] — the segment lock · [[Atomics & CAS]] — what the JDK uses for empty bins · [[Double-Checked Locking & Safe Publication]] — publishing a built node

### Similar problems
- [[Design an LRU Cache]] — a map plus an order, where lock-free reads are much harder
- [[Design a Key-Value Store]] — this map with TTLs and a write-ahead log on top
- [[Design a Rate Limiter]] — per-key atomic updates in practice

### Framework
- [[Concurrency in LLD Interviews]] — how to state invariants out loud · [[45-Minute LLD Framework]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> State the three invariants from memory, then write `Segment.put` and explain exactly which write makes the new node visible to readers.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Why did the JDK drop segments in Java 8 — what does a lock per bin buy over a lock per stripe, and what did it cost in complexity?
- [ ] In `remove`, a reader standing on the unlinked node still follows `n.next`. Can it ever reach a node that was *also* removed and miss a live one?
