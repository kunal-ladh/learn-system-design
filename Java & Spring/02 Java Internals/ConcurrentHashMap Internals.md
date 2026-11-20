---
title: "ConcurrentHashMap Internals"
type: concept
category: Collections
tags: [concept, collections]
aliases: [ConcurrentHashMap, CHM, Bin locking, sizeCtl, CounterCell, ForwardingNode]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[HashMap Internals]]", "[[Java Memory Model]]", "[[Locks & Atomics]]", "[[equals & hashCode Contract]]", "[[Executors & Thread Pools]]", "[[Spring Cache Abstraction]]", "[[Java 8]]"]
summary: "ConcurrentHashMap (Java 8+) is a HashMap-shaped table where reads are lock-free volatile reads, an empty bin is claimed by CAS, a non-empty bin is updated under synchronized on its head node, bins treeify at 8 into a TreeBin with its own read-write lock, resizes are cooperative with ForwardingNodes, size is a striped counter (baseCount + CounterCells), nulls are forbidden so get()==null means absent, computeIfAbsent runs the function under the bin lock and throws IllegalStateException on a recursive update, and iterators are weakly consistent — the design that lets a bean registry, a cache or a Kafka consumer's per-key state be shared by many threads without a global lock."
created: 2026-11-04
updated: 2026-11-04
---

# ConcurrentHashMap Internals

> [!abstract] In one sentence
> `ConcurrentHashMap` keeps the `HashMap` table shape but replaces the single-threaded invariants with per-bin ones: lock-free volatile reads, a CAS to claim an empty bin, `synchronized` on the head node to mutate a bin, a cooperative resize that leaves `ForwardingNode`s behind, and a striped counter for `size()` — so that writers on different bins never contend and readers never block.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Why does `ConcurrentHashMap` refuse `null` keys and values when `HashMap` accepts them — and what does that have to do with `get` being lock-free?

## Definition

`java.util.concurrent.ConcurrentHashMap<K,V>` is a hash table that supports full concurrency of retrievals and high expected concurrency for updates. Since [[Java 8]] it has no `Segment`s: the `concurrencyLevel` constructor argument is only a sizing hint. The table is `Node<K,V>[] table` (power-of-two length, default 16, load factor fixed at 0.75 for resize timing), every `Node` has `final int hash`, `final K key`, `volatile V val`, `volatile Node next`, and special nodes are recognised by negative hash: `MOVED = -1` (`ForwardingNode`, bin already moved to `nextTable`), `TREEBIN = -2` (`TreeBin`, holder of a red-black tree of `TreeNode`s with its own lightweight read-write lock), `RESERVED = -3` (`ReservationNode`, placeholder while `computeIfAbsent` runs on an empty bin). `sizeCtl` is a single `volatile int` that encodes table state: 0 default, positive = the threshold for the next resize (or initial capacity before the table exists), −1 while a thread initialises the table, and a large negative value `(resizeStamp(n) << 16) + 1 + resizers` during a resize. Keys and values are never `null`.

## Problem solved

A shared map has three contended points: the bins, the table resize, and the size counter. Java 7's answer was lock striping (16 `Segment`s, each a small `HashMap` with a `ReentrantLock`) which capped write parallelism at 16 and made `size()` lock everything. Java 8 moves the lock down to the bin: the first node in a bin is the monitor, so two writers only block each other when they hash to the same bin, and readers never lock at all because every field they traverse is `volatile` or `final` and the table slots are read with acquire semantics (`tabAt` uses `Unsafe.getReferenceAcquire`). Resize becomes a job that any writer can join, and `size()` becomes a sum over `CounterCell`s so that a thousand threads incrementing a counter do not serialise on one CAS — the same trick as `LongAdder` in [[Locks & Atomics]].

## How it works

**get(k).** Compute `spread(hash) = (h ^ (h >>> 16)) & 0x7fffffff` (the mask keeps the sign bit clear so that negative hashes are reserved for the special nodes). Read `tabAt(table, i)` with acquire semantics. If the head's hash is negative, delegate to `find` (a `ForwardingNode` searches `nextTable`, a `TreeBin` searches the tree — readers take the tree's read lock only if a writer is rebalancing, otherwise they walk the `next` chain). Otherwise walk the list comparing hash, then `==`, then `equals`. No lock is taken on any path; `val` is `volatile`, so a reader sees the latest completed write — which is the [[Java Memory Model]] happens-before that `synchronized` on the writer side pairs with.

**putVal(k, v).** Loop: if the table is null, `initTable` (CAS `sizeCtl` to −1; losers `Thread.yield()` and retry). If the bin is empty, CAS a new `Node` into it — no lock. If the head is `MOVED`, call `helpTransfer` and retry. Otherwise `synchronized (head)`, re-check that `tabAt(i) == head` (it may have been replaced by a resize or a treeify in between), then walk the list or `putTreeVal`, and after releasing the lock call `treeifyBin` if the chain hit 8 (which resizes instead when `n < 64`). Finally `addCount(1, binCount)`.

**addCount.** Try a CAS on `baseCount`; on failure (contention) fall back to a `CounterCell` chosen by the thread's probe value, growing the cells array up to the number of CPUs. Then, if `sumCount() >= sizeCtl` and no resize is running, start one.

**transfer (resize).** The initiating thread allocates `nextTable` of `2n` and sets `sizeCtl` to the resize stamp. Threads claim chunks of `stride` bins (≥ 16) by CAS on `transferIndex`, lock each bin, split it into `lo`/`hi` lists (same `hash & n` split as [[HashMap Internals]]), write both into `nextTable`, and set the old bin to a `ForwardingNode`. Any writer that meets a `ForwardingNode` helps; any reader that meets one follows it to `nextTable`. When the last helper finishes, `table = nextTable` and `sizeCtl` becomes the new threshold.

```mermaid
flowchart TD
    put["putVal(k, v)"] --> init{"table null?"}
    init -->|"yes"| it["initTable: CAS sizeCtl to -1"]
    it --> put
    init -->|"no"| bin{"bin i empty?"}
    bin -->|"yes"| cas["CAS new Node into bin"]
    cas -->|"lost race"| put
    cas -->|"won"| cnt["addCount: baseCount<br/>or CounterCell"]
    bin -->|"head.hash == MOVED"| help["helpTransfer, retry"]
    help --> put
    bin -->|"no"| lock["synchronized(head)<br/>recheck tabAt(i) == head"]
    lock --> kind{"TreeBin?"}
    kind -->|"yes"| tv["putTreeVal under TreeBin lock"]
    kind -->|"no"| walk["walk list: hash, ==, equals"]
    walk --> tree{"chain >= 8?"}
    tree -->|"yes"| tb["treeifyBin (resize if n < 64)"]
    tv --> cnt
    tree -->|"no"| cnt
    tb --> cnt
    cnt --> rs{"sum >= sizeCtl?"}
    rs -->|"yes"| xfer["transfer: claim stride of bins,<br/>leave ForwardingNodes"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[ConcurrentHashMap Internals — How it works.excalidraw]]
> [[ConcurrentHashMap Internals — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The table mid-resize: bins already moved hold a `ForwardingNode`, bins being moved are locked by their head, untouched bins still serve reads and writes from the old table.

> [!example] table (n=8) during transfer to nextTable (n=16)
> ![[ConcurrentHashMap Internals — table (n=8) during transfer to nextTable (n=16).excalidraw]]
> [[ConcurrentHashMap Internals — table (n=8) during transfer to nextTable (n=16).excalidraw|Open in Excalidraw]] — transfer works from the top index down in strides; FWD = ForwardingNode with hash -1 pointing at nextTable

%% excalidraw-spec
{"kind": "grid", "title": "table (n=8) during transfer to nextTable (n=16)", "col_labels": ["bin", "0", "1", "2", "3", "4", "5", "6", "7"], "row_labels": ["head node", "state", "write path"], "rows": [ ["null", "Node", "Node", "TreeBin", "FWD", "FWD", "FWD", "FWD"], ["empty", "list", "locked by T2", "tree, n=10", "moved", "moved", "moved", "moved"], ["CAS", "sync(head)", "wait", "sync(TreeBin)", "helpTransfer", "helpTransfer", "helpTransfer", "helpTransfer"] ], "highlight": [ [0, 4], [0, 5], [0, 6], [0, 7], [0, 8] ], "caption": "transfer works from the top index down in strides; FWD = ForwardingNode with hash -1 pointing at nextTable"}
%%

How a write and a concurrent read meet on one bin, and why the reader never waits:

> [!example] Bin 2: writer holds the monitor of the head, reader walks volatile links
> ![[ConcurrentHashMap Internals — Bin 2- writer holds the monitor of the head, reader walks volatile links.excalidraw]]
> [[ConcurrentHashMap Internals — Bin 2- writer holds the monitor of the head, reader walks volatile links.excalidraw|Open in Excalidraw]] — k3 becomes visible to T2 once the volatile next field is written; T2 may or may not see it — that is the weak consistency

%% excalidraw-spec
{"kind": "graph", "title": "Bin 2: writer holds the monitor of the head, reader walks volatile links", "directed": true, "nodes": [{"id": "slot", "label": "table[2]", "level": 0}, {"id": "h", "label": "head: k1 (monitor)", "level": 1}, {"id": "n2", "label": "k2", "level": 2}, {"id": "n3", "label": "k3 (new, appended)", "level": 3}, {"id": "w", "label": "writer T1: synchronized(head)", "level": 1}, {"id": "r", "label": "reader T2: tabAt, next, next", "level": 1}], "edges": [ ["slot", "h", "volatile read"], ["h", "n2", "next"], ["n2", "n3", "next (volatile)"], ["w", "h", "locks"], ["r", "h", "no lock"] ], "highlight_nodes": ["h", "n3"], "caption": "k3 becomes visible to T2 once the volatile next field is written; T2 may or may not see it — that is the weak consistency"}
%%

The predict question: `get` returns `null` to mean "absent". If `null` values were allowed, a caller could not tell "absent" from "present with null" without a second call (`containsKey`), and between the two calls another thread may have changed the map — so the ambiguity would be unresolvable without a lock. `HashMap` can afford the ambiguity because it is single-threaded by contract.

## Code

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class ConcurrentHashMapFacts {
    // per-key counting: merge is atomic per bin, no external lock
    static Map<String, Long> countByKey(List<String> keys) {
        ConcurrentHashMap<String, Long> counts = new ConcurrentHashMap<>();
        keys.parallelStream().forEach(k -> counts.merge(k, 1L, Long::sum));
        return counts;
    }

    // atomic check-then-act: compute runs under the bin lock, so two threads cannot both see "absent"
    static boolean claim(ConcurrentHashMap<String, String> leases, String resource, String owner) {
        return owner.equals(leases.computeIfAbsent(resource, r -> owner));
    }

    // mappingCount for maps that may exceed Integer.MAX_VALUE; size() saturates
    static long realSize(ConcurrentHashMap<?, ?> m) { return m.mappingCount(); }

    // a concurrent set and a per-key counter without boxing contention
    static final Set<String> seen = ConcurrentHashMap.newKeySet();
    static final ConcurrentHashMap<String, LongAdder> hits = new ConcurrentHashMap<>();
    static void hit(String key) { hits.computeIfAbsent(key, k -> new LongAdder()).increment(); }

    // Spot the bug: the mapping function updates the same map
    static int fib(ConcurrentHashMap<Integer, Integer> memo, int n) {
        if (n < 2) return n;
        return memo.computeIfAbsent(n, k -> fib(memo, k - 1) + fib(memo, k - 2)); // IllegalStateException: Recursive update
    }

    // the safe memoiser: compute outside, then putIfAbsent
    static int fibSafe(ConcurrentHashMap<Integer, Integer> memo, int n) {
        if (n < 2) return n;
        Integer cached = memo.get(n);
        if (cached != null) return cached;
        int v = fibSafe(memo, n - 1) + fibSafe(memo, n - 2);
        Integer prev = memo.putIfAbsent(n, v);
        return prev == null ? v : prev;
    }

    // weakly consistent iteration: never throws ConcurrentModificationException
    static int iterateWhileMutating(ConcurrentHashMap<Integer, Integer> m) {
        int visited = 0;
        for (Map.Entry<Integer, Integer> e : m.entrySet()) { m.put(e.getKey() + 1000, e.getValue()); visited++; }
        return visited;            // may or may not include the new entries
    }
}
```

**Spot the bug:** `fib` above. `computeIfAbsent` installs a `ReservationNode` in the (empty) bin, holds its monitor and runs the function; the recursive call tries to write a bin — possibly the same one — and since Java 9 the map detects that the function modified it and throws `IllegalStateException("Recursive update")`. On Java 8 the same code can loop forever. The rule: the mapping function must be short and must not touch *this* map. The second rule follows from the first: the function runs under the bin lock, so a slow function (a database lookup, an HTTP call) blocks every other writer whose key shares the bin.

## Performance characteristics

| Operation | Cost | Contention | Note |
|---|---|---|---|
| `get` / `containsKey` | O(1) average, O(log n) tree bin | none, lock-free | volatile reads only; sees writes that completed before the read |
| `put` into empty bin | O(1) | one CAS, no monitor | retries on CAS failure |
| `put` into occupied bin | O(chain) / O(log n) | `synchronized` on the head node | writers on other bins proceed |
| `computeIfAbsent` / `compute` / `merge` | as `put` plus the function | function runs under the bin lock | keep the function cheap and map-free |
| `size()` | O(#CounterCells) | none | snapshot, not atomic with concurrent writes; `mappingCount()` for `long` |
| resize | O(n) shared across helpers | per-bin locks | no global pause; readers follow `ForwardingNode`s |
| iteration | O(capacity + size) | none | weakly consistent, never fails fast |
| memory per entry | 32 B node + slot (compressed oops) | — | `val` and `next` are `volatile` but same size; `TreeBin` adds a holder object per tree bin |
| vs `Collections.synchronizedMap` | — | one monitor for everything | reads block reads; iteration needs manual locking |

## Pitfalls

> [!warning] Common mistakes
> - Expecting `null` to work: `put(k, null)`, `put(null, v)` and `computeIfAbsent` returning a value that is `null` (then nothing is stored) — all by design.
> - Treating `size()` or `isEmpty()` as exact while writers are active; both are snapshots of a striped counter.
> - Compound actions outside the atomic API: `if (!m.containsKey(k)) m.put(k, v)` races; use `putIfAbsent`, `computeIfAbsent`, `compute`, `merge`, `replace(k, old, new)`.
> - Long or blocking work inside `computeIfAbsent` (HTTP, JDBC, `Thread.sleep`): it holds the bin lock and can deadlock with another thread's `computeIfAbsent` on a bin that both touch.
> - Mutating the map from inside a mapping function: `IllegalStateException("Recursive update")` (Java 9+), undefined on Java 8.
> - Believing `concurrencyLevel` still matters: since Java 8 it is a sizing hint; what matters is the number of bins, so presize (`new ConcurrentHashMap<>(expected / 0.75f + 1)`) to spread writers.
> - Assuming an iterator reflects a consistent snapshot; it reflects some state at or after creation, entry by entry.
> - Using `ConcurrentHashMap` as a general "thread-safe" replacement when what you need is a compound invariant across keys (transfer between two accounts): that still needs a lock or a transaction.
> - Keys whose `hashCode` depends on mutable state ([[equals & hashCode Contract]]) break it as badly as `HashMap`; concurrency does not help.

## How it shows up at work

Spring's `DefaultSingletonBeanRegistry` keeps `singletonObjects` in a `ConcurrentHashMap(256)`, which is why `getBean` is cheap and lock-free after startup, and why a `@Lookup` or prototype-heavy path mostly costs the registry's `computeIfAbsent`-style checks. Micrometer's `MeterRegistry` stores meters in a `ConcurrentHashMap` keyed by `Meter.Id`, so a counter whose tags include a user id or an order id grows a map without bound — the cardinality leak that takes a pod past its memory limit (see [[Memory Leaks & Profiling]]). Caffeine, Spring's `ConcurrentMapCacheManager` and `ConcurrentLruCache` are `ConcurrentHashMap`s underneath; the [[Spring Cache Abstraction]] with `sync = true` is exactly "compute under the bin lock once, others wait". In a Kafka consumer with `concurrency > 1`, per-key in-memory state (last-seen offsets, dedup windows) shared across listener threads belongs in a `ConcurrentHashMap` with `merge`/`compute`, never in a `HashMap` guarded by nothing. The memoiser pitfall is real in a multi-tenant service: `computeIfAbsent(tenantId, id -> buildDataSource(id))` builds a HikariCP pool (seconds, with network calls) while holding the bin lock, so an unrelated tenant whose id hashes to the same bin stalls — build outside the lock and `putIfAbsent`, or use a `Map<K, CompletableFuture<V>>` so the lock only guards the future.

## Interview questions

1. **How is `ConcurrentHashMap` thread-safe without locking the whole table?** Lock-free volatile reads; CAS to claim an empty bin; `synchronized` on the bin's head node for updates; cooperative resize with `ForwardingNode`s; striped counter for size.
2. **What changed between Java 7 and 8?** Segments with `ReentrantLock` (16-way striping, `size()` locked all segments) were replaced by per-bin `synchronized`, treeified bins and `CounterCell`s; `concurrencyLevel` became a hint.
3. **Why no `null` keys or values?** `get` returning `null` must mean "absent"; disambiguating with `containsKey` is not atomic under concurrency.
4. **Is `size()` accurate?** It is a sum over `baseCount` and `CounterCell`s at some instant; concurrent writers may make it stale. `mappingCount()` returns a `long`.
5. **What is a weakly consistent iterator?** One that reflects the map's state at or after its creation, never throws `ConcurrentModificationException`, and may or may not show concurrent changes.
6. **What does `computeIfAbsent` guarantee and what does it cost?** The function runs at most once per absent key, atomically with the insert, under the bin lock; it must be short and must not modify the map (recursive update throws).
7. **How does a resize work concurrently?** The initiator allocates `nextTable`; threads claim strides of bins via `transferIndex`, move each bin under its lock, leave a `ForwardingNode`; writers that hit one help, readers follow it.
8. **`ConcurrentHashMap` vs `Collections.synchronizedMap` vs `Hashtable`?** The latter two use one monitor for every operation, so reads block reads and iteration needs manual locking; CHM scales reads perfectly and writes by bin.

## Related

### Prerequisites
- [[HashMap Internals]] — the table, spreading, treeify and lo/hi split are the same
- [[Java Memory Model]] — why volatile reads plus `synchronized` writes are enough
- [[equals & hashCode Contract]] — the key contract, unchanged by concurrency

### Builds on this
- [[Locks & Atomics]] — CAS, `LongAdder` and the counter cells
- [[Executors & Thread Pools]] — where the sharing threads come from
- [[Spring Cache Abstraction]] — `sync = true` is compute-under-lock
- [[Java 8]] — the release that rewrote it

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw get, put (CAS vs synchronized) and a cooperative resize on a whiteboard
- [ ] I can explain the null rule and the weak consistency of size() and iterators
- [ ] I can name what computeIfAbsent must not do and why
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which `computeIfAbsent` calls in the customer service run non-trivial work under the bin lock?
- [ ] How many bins does our Micrometer registry map have after a day, and which tag is unbounded?
