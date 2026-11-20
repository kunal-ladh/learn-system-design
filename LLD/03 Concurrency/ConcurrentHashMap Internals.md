---
title: ConcurrentHashMap Internals
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [CHM, ConcurrentHashMap, computeIfAbsent, Lock striping]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Atomics & CAS]]", "[[synchronized & Intrinsic Locks]]", "[[ReadWriteLock & StampedLock]]", "[[Thread-Safe Class Design]]", "[[Design a Concurrent HashMap]]", "[[Design an LRU Cache]]"]
summary: "ConcurrentHashMap (Java 8+) is a hash table whose reads are lock-free volatile loads and whose writes lock only the head of one bin — CAS for an empty bin, synchronized on the first node otherwise — with cooperative resizing and a striped size counter; its compound methods (putIfAbsent, computeIfAbsent, merge, compute) are atomic per key, which is the property every LLD cache, registry and rate limiter actually needs."
created: 2026-11-04
updated: 2026-11-04
---

# ConcurrentHashMap Internals

> [!abstract] In one sentence
> `ConcurrentHashMap` is thread-safe per *operation* and, for the `compute*`/`merge`/`putIfAbsent` family, atomic per *key* — so the one rule is: never do `get` then `put` yourself; say what you want in a single call and the map runs it under that key's bin lock.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `map.containsKey(k) ? map.get(k) : map.put(k, new Bucket())` on a `ConcurrentHashMap`. Every call is thread-safe. How many `Bucket`s can exist for one key after two threads run this at once?

## Definition

Since Java 8, `ConcurrentHashMap<K,V>` is a single `Node<K,V>[] table` (no more segments). Each bin is a linked list that becomes a red-black `TreeBin` above 8 nodes (and back to a list below 6). Reads (`get`) take no lock: the table and `Node.val`/`Node.next` are `volatile`, so a reader sees the latest published node. Writes to an **empty** bin use a CAS on the array slot; writes to a non-empty bin `synchronized` on the bin's first node, so contention is per bin, not per map. `size()` is a `LongAdder`-style sum over `CounterCell`s and is approximate under concurrent writes. Iterators are **weakly consistent**: they never throw `ConcurrentModificationException` and reflect some state since creation. Null keys and null values are rejected — a `null` from `get` must mean "absent" because there is no lock to make `containsKey` + `get` consistent.

## Problem solved

`Collections.synchronizedMap` and `Hashtable` take one lock for the whole map: 32 threads reading 32 different keys queue on one monitor. CHM gives lock-free reads and per-bin writes, so throughput scales with cores. It also solves the *compound action* problem: "create the entry if missing, otherwise use it" is a check-then-act race on any map, and CHM makes it a single atomic call per key.

## How it works

```mermaid
flowchart TD
    s(["put / computeIfAbsent(k, f)"])
    h["h = spread(k.hashCode())<br/>i = h & (n - 1)"]
    d1{"table[i] == null?"}
    cas["CAS table[i] ← new Node<br/>(no lock)"]
    d2{"table[i] is<br/>ForwardingNode?"}
    help["helpTransfer: assist resize,<br/>then retry on new table"]
    sync["synchronized (table[i])<br/>walk list / tree, insert or update"]
    cnt["addCount: CounterCell++,<br/>maybe start resize"]
    s --> h --> d1
    d1 -->|"yes"| cas --> cnt
    d1 -->|"no"| d2
    d2 -->|"yes"| help --> d1
    d2 -->|"no"| sync --> cnt
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[ConcurrentHashMap Internals — How it works.excalidraw]]
> [[ConcurrentHashMap Internals — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



**Resize** is cooperative: the thread that triggers it allocates a table twice as large and threads that encounter a `ForwardingNode` in a bin help move a stripe of bins each; readers that hit a forwarding node follow it to the new table. No global pause.

**Atomic compound operations.** `computeIfAbsent(k, f)` locks bin *i*, checks for *k*, runs *f* while holding the bin lock, inserts, unlocks. Consequences: *f* runs at most once per key per absence (good), *f* runs under a lock so it must be short and must not touch the same map (a recursive `computeIfAbsent` into the same bin throws `IllegalStateException: Recursive update` since Java 9, or deadlocks/corrupts on 8). `merge(k, v, fn)` and `compute` follow the same rule. `putIfAbsent` is the cheap "claim this key" primitive: it returns the previous value or `null` if you won.

## The race

Two threads both find the key absent and both create a value; the second `put` silently replaces the first, and any state the first thread began accumulating is orphaned:

```mermaid
sequenceDiagram
    participant T1 as T1
    participant S as shared: CHM, key "user-7" absent
    participant T2 as T2
    T1->>S: get("user-7") → null
    T2->>S: get("user-7") → null
    T1->>S: put("user-7", bucketA)
    T1->>S: bucketA.consume()
    T2->>S: put("user-7", bucketB)
    Note over T1,T2: bucketA's consumption is lost — the limiter now undercounts
```

## Fix it

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class PerUserLimiter {
    private static class Bucket {
        final AtomicInteger used = new AtomicInteger();
    }

    private final ConcurrentHashMap<String, Bucket> buckets = new ConcurrentHashMap<>();
    private final int limit;

    PerUserLimiter(int limit) { this.limit = limit; }

    boolean allow(String userId) {
        // one Bucket per key, created at most once, visible to every thread
        Bucket b = buckets.computeIfAbsent(userId, id -> new Bucket());
        int cur;
        do {
            cur = b.used.get();
            if (cur >= limit) return false;          // check and act in one CAS decision
        } while (!b.used.compareAndSet(cur, cur + 1));
        return true;
    }

    void reset(String userId) { buckets.remove(userId); }
}
```

**Time** O(1) expected · **Space** O(users). The map guarantees one `Bucket` per key; the bucket's own atomic guarantees the count. Two tools, each doing one job ([[Atomics & CAS]]).

## Java example

The three compound methods you should be able to write without thinking, with the thing each one is *for*:

```java
import java.util.*;
import java.util.concurrent.*;

class ChmIdioms {
    private final ConcurrentHashMap<String, Integer> counts = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<String, List<String>> index = new ConcurrentHashMap<>();
    private final ConcurrentHashMap<String, String> claims = new ConcurrentHashMap<>();

    /** Word count: merge is an atomic read-modify-write per key. */
    void count(String word) { counts.merge(word, 1, Integer::sum); }

    /** Multi-map: the list is created once; the add still needs its own sync. */
    void index(String tag, String docId) {
        index.computeIfAbsent(tag, t -> Collections.synchronizedList(new ArrayList<>())).add(docId);
    }

    /** First caller wins the key: idempotent claim without a lock. */
    boolean claim(String key, String owner) {
        return claims.putIfAbsent(key, owner) == null;
    }

    /** Conditional update: compute sees the current value under the bin lock. */
    void decayAll() {
        counts.replaceAll((k, v) -> v / 2);              // per-entry atomic, not whole-map atomic
    }

    int total() {
        int sum = 0;                                     // weakly consistent snapshot
        for (int v : counts.values()) sum += v;
        return sum;
    }
}
```

**Time** O(1) expected per call · **Space** O(keys). The `index` method shows the limit: `computeIfAbsent` makes the *list creation* atomic, not the *add*; the value you store must be thread-safe itself (a synchronized list, a `ConcurrentLinkedQueue`, or an immutable value replaced via `compute`).

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Lock-free reads, per-bin writes: scales with cores | `size()` and iteration are approximate / weakly consistent |
| Per-key atomic compound operations | No multi-key atomicity: transferring between two keys needs an outer lock |
| No `ConcurrentModificationException`, no global resize pause | Null keys and values are forbidden |
| `computeIfAbsent` memoises safely | Long or re-entrant functions under the bin lock stall or throw |

## Pitfalls

> [!warning] Common mistakes
> - **`get` then `put`.** The race above. Use `computeIfAbsent`, `merge`, `putIfAbsent`, `compute`.
> - **Recursive `computeIfAbsent`** (the function reads or writes the same map, e.g. memoised recursion). `IllegalStateException` on Java 9+. Compute the value outside, then `putIfAbsent`.
> - **Slow work in `compute*`.** A Redis or DB call inside the function blocks every other key in that bin. Load outside, store with `putIfAbsent`; or store a `CompletableFuture` as the value so the lock is held only for the future creation ([[CompletableFuture]]).
> - **Relying on `size()` as an invariant.** "Reject if `size() >= max`" is a race; use a separate `AtomicInteger` with a CAS loop, or a `Semaphore`.
> - **`keySet()` + `remove` for eviction** as if it were a snapshot. It is live and weakly consistent; fine for best-effort cleanup, wrong for exact accounting.
> - **`ConcurrentHashMap` as "the LRU"**: it has no order. An LRU needs a lock or Caffeine ([[Design an LRU Cache]]).

## How it shows up in Spring Boot services

- In-pod caches of Redis lookups (JWT public keys, merchant configs) — `computeIfAbsent` memoises once; add a TTL by storing `(value, expiresAt)` and checking on read. Spring's `ConcurrentMapCacheManager` is exactly a CHM behind `@Cacheable`.
- A `ConcurrentHashMap<partition, offset>` in a Kafka consumer that tracks progress per partition across worker threads; `merge` with `Math::max` for "highest processed".
- Per-key `ReentrantLock`s in a `ConcurrentHashMap<String, ReentrantLock>` built with `computeIfAbsent` — the lock-striping idiom for seat or account locks in one pod. Remember it grows forever unless you evict.
- Across pods none of this is shared; the CHM is per-JVM state, and Redis hashes (`HINCRBY`, `HSETNX`) are the distributed counterpart.
- `spring.threads.virtual.enabled=true`: the bin lock is `synchronized`, so on JDK 21 a long `computeIfAbsent` that blocks pins a carrier; another reason to keep the function short.

## Interview script

"Every per-key registry in this design — buckets per client, locks per seat, subscribers per topic — is a `ConcurrentHashMap`, and I create entries with `computeIfAbsent` so exactly one is ever made per key with no explicit lock. Reads are lock-free, writes lock only one bin, so it scales with cores. What it does not give me is atomicity across two keys; for that I take an ordered lock on both." Checked: you know compound methods exist and why, you know the recursive-compute and slow-function traps, and you know `size()` is not an invariant. Follow-ups: "How does it resize without stopping readers?", "Why no null values?", "Can you implement a simpler one?" ([[Design a Concurrent HashMap]]: lock striping over N segments).

## Spot the bug

```java
// snippet
Map<String, Integer> stock = new ConcurrentHashMap<>();
boolean reserve(String sku) {
    Integer left = stock.get(sku);
    if (left != null && left > 0) {          // bug: another thread reserves between get and put
        stock.put(sku, left - 1);
        return true;
    }
    return false;
}
```

Fix: `return stock.computeIfPresent(sku, (k, v) -> v > 0 ? v - 1 : v) != null && …` is awkward because you also need to know whether it decremented; the clean way is an `AtomicInteger` value with a CAS loop, or `compute` returning a sentinel. Simplest readable fix: store `AtomicInteger` per SKU and do the CAS loop from the Fix-it section.

## Related

### Prerequisites
- [[Atomics & CAS]] — the CAS on empty bins and the striped counter
- [[synchronized & Intrinsic Locks]] — the per-bin monitor

### Builds on this
- [[ReadWriteLock & StampedLock]] — what to use when the structure is not a map
- [[Thread-Safe Class Design]] — LRU cache striped over a CHM
- [[Double-Checked Locking & Safe Publication]] — `computeIfAbsent` as lazy init

### Problems that use it
- [[Design a Concurrent HashMap]]
- [[Design a Rate Limiter]]
- [[Design a Pub-Sub System]]
- [[Design an LRU Cache]]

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
- [ ] Where in my services do I `get` then `put` on a `ConcurrentHashMap` and call it safe?
- [ ] Which `computeIfAbsent` functions in my code make a network call under the bin lock?
