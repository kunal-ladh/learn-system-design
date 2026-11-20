---
title: "HashMap Internals"
type: concept
category: Collections
tags: [concept, collections]
aliases: [HashMap, Buckets, Treeify, Load factor, LinkedHashMap, Hash spreading]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[equals & hashCode Contract]]", "[[ConcurrentHashMap Internals]]", "[[String Internals & String Pool]]", "[[TreeMap & Sorted Collections]]", "[[Object Layout & Compact Headers]]", "[[Immutability in Java]]", "[[Comparable & Comparator]]", "[[Java 8]]"]
summary: "HashMap is a power-of-two array of buckets indexed by (n-1) & spread(hash), each bucket a linked list of Node entries that becomes a red-black tree when it reaches 8 entries and the table has at least 64 slots (back to a list at 6), resized to double capacity when size exceeds capacity × 0.75 by splitting each bucket into a lo and hi list — the facts that explain O(1) average lookups, why bad hashCodes degrade to O(log n) rather than O(n), why iteration order changes after resize, and why a HashMap shared between threads can lose entries."
created: 2026-11-04
updated: 2026-11-04
---

# HashMap Internals

> [!abstract] In one sentence
> A `HashMap` turns a key's `hashCode` into an array index with a mask, chains collisions in a list that treeifies at 8 (when the table has ≥ 64 slots) and untreeifies at 6, and doubles the table when it is 75 % full by splitting every bucket into a "stays" list and a "moves by old capacity" list — so lookups are O(1) on average, O(log n) under adversarial hashing, and all of it is unsafe to share across threads.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You insert 13 entries into `new HashMap<>()`. How many times has the table been resized, what is its capacity now, and why does a key with `hashCode()` returning a constant still give you working (if slow) `get`s?

## Definition

`java.util.HashMap<K,V>` stores entries in `Node<K,V>[] table`, whose length is always a power of two (default 16, `DEFAULT_INITIAL_CAPACITY`), with a `loadFactor` (default 0.75) and a `threshold = capacity × loadFactor` at which it **resizes** to double capacity. Each `Node` holds `final int hash`, `final K key`, `V value`, `Node next`. Collisions chain into a singly linked list; when a chain reaches `TREEIFY_THRESHOLD = 8` *and* the table has at least `MIN_TREEIFY_CAPACITY = 64` slots, the bucket is converted to a red-black tree of `TreeNode`s (otherwise the map resizes instead); a treeified bucket shrinks back to a list when a resize split leaves it with ≤ `UNTREEIFY_THRESHOLD = 6` nodes. One `null` key is allowed (hash 0, bucket 0); null values are allowed. Iteration order is the bucket order, unspecified and changing after resize; `LinkedHashMap` adds a doubly linked list across entries for insertion (or access) order; `modCount` makes iterators fail-fast.

## Problem solved

A map over arbitrary keys needs O(1) expected lookup regardless of key type. Hashing gives it, provided three things hold: the hash function spreads keys across buckets, collisions are handled cheaply, and the table grows before chains get long. `HashMap` solves each: it **spreads** weak hashes (`h ^ (h >>> 16)` folds the high bits into the low bits that the mask keeps), it **chains** and then **treeifies** so that a flood of colliding keys (accidental or a hash-collision denial-of-service attack through JSON keys) degrades to O(log n) rather than O(n) — the [[Java 8]] change — and it **resizes** at 75 % so that the expected chain length stays below one. The remaining requirement is yours: keys must implement `equals`/`hashCode` consistently ([[equals & hashCode Contract]]) and must not change while in the map ([[Immutability in Java]]).

## How it works

**put(k, v).** Compute `hash = spread(k.hashCode())`, index `i = (n - 1) & hash`. If `table[i]` is null, place a new node. Otherwise walk the chain comparing `hash` first (cheap int compare) and then `key == k || key.equals(k)`; replace the value on a match, else append at the tail, and if the chain length reaches 8 call `treeifyBin` (which resizes instead if `n < 64`). Then `if (++size > threshold) resize()`.

**get(k).** Same hash and index; check the first node, then either walk the tree (`TreeNode.find`, using `compareTo` if keys are `Comparable`, otherwise a tie-break on class name and `System.identityHashCode`) or the list.

**resize().** Allocate a table of `2n`. For each old bucket, split its nodes into two lists by the bit `hash & oldCap`: nodes with that bit 0 stay at index `i` (the **lo** list), nodes with it 1 move to `i + oldCap` (the **hi** list). Relative order within each list is preserved (unlike Java 7, which reversed it and could create a cycle under concurrent resize). A treeified bucket is split the same way and untreeified if either half has ≤ 6 nodes.

```mermaid
flowchart TD
    put["put(k, v)"] --> h["hash = h ^ (h >>> 16)<br/>i = (n-1) & hash"]
    h --> empty{"table[i] empty?"}
    empty -->|"yes"| node["new Node at table[i]"]
    empty -->|"no"| kind{"bucket is tree?"}
    kind -->|"yes"| tput["TreeNode.putTreeVal<br/>O(log n)"]
    kind -->|"no"| walk["walk chain: hash then equals"]
    walk -->|"match"| repl["replace value"]
    walk -->|"end"| tail["append at tail"]
    tail --> len{"chain length >= 8?"}
    len -->|"yes, n >= 64"| treeify["treeifyBin"]
    len -->|"yes, n < 64"| rs["resize instead"]
    node --> sz{"++size > threshold?"}
    tail --> sz
    sz -->|"yes"| resize["resize: double, split lo/hi"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[HashMap Internals — How it works.excalidraw]]
> [[HashMap Internals — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The picture a resize makes, with a table of 4 growing to 8: keys whose hash has bit 2 (`& 4`) set move up by four.

> [!example] Resize 4 -> 8: lo stays, hi moves by oldCap
> ![[HashMap Internals — Resize 4 -- 8- lo stays, hi moves by oldCap.excalidraw]]
> [[HashMap Internals — Resize 4 -- 8- lo stays, hi moves by oldCap.excalidraw|Open in Excalidraw]] — hash & oldCap == 0 keeps index i; otherwise the node moves to i + oldCap. Order inside each list is preserved.

%% excalidraw-spec
{"kind": "grid", "title": "Resize 4 -> 8: lo stays, hi moves by oldCap", "col_labels": ["bucket", "0", "1", "2", "3", "4", "5", "6", "7"], "row_labels": ["old (n=4)", "new (n=8)"], "rows": [ ["h=8,h=12", "h=5", "h=2,h=6", "-", "", "", "", ""], ["h=8", "h=5", "h=2", "-", "h=12", "-", "h=6", "-"] ], "highlight": [ [1, 4], [1, 6] ], "arrows": [ [ [0, 0], [1, 4] ], [ [0, 2], [1, 6] ] ], "caption": "hash & oldCap == 0 keeps index i; otherwise the node moves to i + oldCap. Order inside each list is preserved."}
%%

A bucket after collisions, before and after treeification, as a graph of nodes: the list becomes a red-black tree keyed by hash (and `compareTo` when keys are `Comparable`), with `next` pointers kept so iteration and untreeify stay cheap.

> [!example] Bucket 3 with 8 colliding keys: list -> red-black tree
> ![[HashMap Internals — Bucket 3 with 8 colliding keys- list -- red-black tree.excalidraw]]
> [[HashMap Internals — Bucket 3 with 8 colliding keys- list -- red-black tree.excalidraw|Open in Excalidraw]] — find() costs O(k) in the list, O(log k) in the tree; the tree keeps next links for iteration

%% excalidraw-spec
{"kind": "graph", "title": "Bucket 3 with 8 colliding keys: list -> red-black tree", "directed": true, "nodes": [{"id": "b", "label": "table[3]", "level": 0}, {"id": "n1", "label": "k1", "level": 1}, {"id": "n2", "label": "k2", "level": 1}, {"id": "n3", "label": "k3", "level": 1}, {"id": "n4", "label": "k4", "level": 1}, {"id": "t", "label": "TreeNode root", "level": 2}, {"id": "l", "label": "left subtree", "level": 3}, {"id": "r", "label": "right subtree", "level": 3}], "edges": [ ["b", "n1", "first"], ["n1", "n2", "next"], ["n2", "n3", "next"], ["n3", "n4", "next ... k8"], ["n4", "t", "treeifyBin (8, n>=64)"], ["t", "l", "hash <"], ["t", "r", "hash >="] ], "highlight_nodes": ["t"], "caption": "find() costs O(k) in the list, O(log k) in the tree; the tree keeps next links for iteration"}
%%

The predict question: the default table has 16 slots and threshold 12; the 13th insert makes `size = 13 > 12`, so one resize to 32 (threshold 24). A constant `hashCode` puts every key in one bucket; `get` still works because the chain walk compares with `equals`, at O(n) until the 8th entry — then, since the table is still 16 (< 64), the map resizes rather than treeifies; only once the table reaches 64 does the bucket become a tree, and if the keys are not `Comparable` the tree falls back to identity-hash tie-breaks and still finds the key by `equals`.

## Code

```java
import java.util.*;

class HashMapFacts {
    // the index arithmetic HashMap does, reproduced
    static int spread(int h) { return h ^ (h >>> 16); }
    static int index(Object key, int tableLength) { return (tableLength - 1) & spread(key == null ? 0 : key.hashCode()); }

    // size the table up front: capacity such that n / 0.75 fits without a resize
    static <K, V> HashMap<K, V> presized(int expected) {
        return new HashMap<>((int) (expected / 0.75f) + 1);     // Java 19+: HashMap.newHashMap(expected)
    }

    // the APIs you forget: all O(1) average, all one hash computation
    static Map<String, List<String>> group(List<String> words) {
        Map<String, List<String>> byInitial = new HashMap<>();
        for (String w : words) byInitial.computeIfAbsent(w.substring(0, 1), k -> new ArrayList<>()).add(w);
        return byInitial;
    }
    static Map<String, Integer> count(List<String> words) {
        Map<String, Integer> counts = new HashMap<>();
        for (String w : words) counts.merge(w, 1, Integer::sum);     // getOrDefault + put in one step
        return counts;
    }

    // LRU cache: LinkedHashMap in access order with an eviction hook
    static <K, V> Map<K, V> lru(int capacity) {
        return new LinkedHashMap<>(16, 0.75f, true) {
            @Override protected boolean removeEldestEntry(Map.Entry<K, V> eldest) { return size() > capacity; }
        };
    }

    // the classic key mistake: hashCode changes after insertion
    static final class MutableKey { int id; MutableKey(int id) { this.id = id; }
        @Override public boolean equals(Object o) { return o instanceof MutableKey m && m.id == id; }
        @Override public int hashCode() { return id; } }
    static boolean lostEntry() {
        Map<MutableKey, String> m = new HashMap<>();
        MutableKey k = new MutableKey(1);
        m.put(k, "v");
        k.id = 2;                                   // now filed under the wrong bucket
        return m.get(k) == null && m.get(new MutableKey(1)) == null && m.size() == 1;
    }

    // Spot the bug: modifying the map inside the mapping function
    static void recursiveCompute(Map<Integer, Integer> fib, int n) {
        fib.computeIfAbsent(n, k -> fib.get(k - 1) + fib.get(k - 2));   // may throw ConcurrentModificationException (Java 9+)
    }
}
```

**Spot the bug:** `recursiveCompute` above — `computeIfAbsent`'s mapping function must not modify the map; if `fib.get(k - 1)` were itself a `computeIfAbsent`, Java 9+ detects the resize/modCount change and throws `ConcurrentModificationException`, and Java 8 silently corrupts the table.

## Performance characteristics

| Operation | Average | Worst (one bucket) | Note |
|---|---|---|---|
| `get` / `containsKey` | O(1) | O(log n) treeified, O(n) list | one `hashCode`, then int compares, then `equals` |
| `put` (no resize) | O(1) | O(log n) | may trigger treeify at 8 |
| `put` (resize) | amortised O(1), O(n) that call | — | doubles table, re-splits every bucket |
| `remove` | O(1) | O(log n) | untreeify only on resize split |
| iteration | O(capacity + size) | — | walks empty buckets too: a 1-entry map with capacity 1 M is slow to iterate |
| memory per entry | 32 B node + 4 B slot (compressed oops, 12 B header) | 56 B as TreeNode | see [[Object Layout & Compact Headers]]: 24 B node with compact headers |
| `HashMap` vs `LinkedHashMap` | same | same | +16 B per entry for `before`/`after` links |

## Pitfalls

> [!warning] Common mistakes
> - Sharing a `HashMap` across threads: concurrent `put`s can lose entries, and a concurrent resize corrupts chains (Java 7 could loop forever; Java 8 no longer loops but still corrupts). Use [[ConcurrentHashMap Internals]].
> - Mutable keys: the entry becomes unreachable (above) and `size()` keeps counting it.
> - Depending on iteration order: it changes with capacity and with the JDK's hash spreading; `Set.of`/`Map.of` go further and randomise per run. Use `LinkedHashMap`/`TreeMap` when order matters.
> - `new HashMap<>(n)` meaning "n entries": it is the initial *capacity*, rounded up to a power of two, and the resize happens at 0.75 × that. Size for `n / 0.75`, or use `HashMap.newHashMap(n)` (Java 19).
> - Keys with weak `hashCode` (all fields xor'd, or `Objects.hash` of one small int) collide heavily; `Boolean`/small-`Integer` keys land in few buckets.
> - `computeIfAbsent` with a mapping function that touches the map, or that returns `null` (then nothing is stored).
> - `keySet().remove` and `entrySet()` views are live; modifying the map during iteration other than through the iterator throws `ConcurrentModificationException` on a best-effort basis — not a guarantee.
> - Non-`Comparable` keys in a treeified bucket are found by `equals` after a tie-break scan; correct but slower than you expect from "tree".

## How it shows up at work

A Boot 3 service's heap is full of `HashMap.Node`: every Jackson-deserialised `Map<String, Object>`, every `MDC` context, every `ConsumerRecord` header map, every Hibernate persistence context (`IdentityHashMap`/`HashMap` of entities), and the Spring bean registry itself (`ConcurrentHashMap`). Under a pod memory limit the per-entry overhead decides whether a 200 000-row cache fits: 32 bytes per node plus the key and value objects, which is why "a `HashMap<Long, Long>` of a million entries" costs ~80 MB, not 16. Kafka consumers that aggregate by key in a `HashMap` per poll should presize for the batch (`max.poll.records`) to avoid resizes in the hot loop. Hash-collision attacks via JSON object keys are why treeification exists and why Jackson limits object nesting and key counts. For an in-memory LRU, the `LinkedHashMap` idiom above is what Spring's `ConcurrentLruCache` and Caffeine replace with concurrent versions.

## Interview questions

1. **How does `put` work?** Spread the hash, mask to an index, compare hash then `equals` along the bucket, append or replace, treeify at 8 if the table ≥ 64, resize when size exceeds threshold.
2. **Why is capacity a power of two?** So `(n - 1) & hash` replaces the modulo and so a resize splits each bucket cleanly into `i` and `i + oldCap`.
3. **Why treeify at 8 and untreeify at 6?** Under a good hash, 8 collisions in one bucket is astronomically unlikely (Poisson, ~6 × 10⁻⁸), so a tree only appears under bad or adversarial hashing; the gap of two avoids flapping.
4. **What is the load factor trade-off?** Higher: less memory, longer chains; lower: more memory, fewer collisions. 0.75 balances both.
5. **Why does order change after resize?** Entries move to `i + oldCap` depending on one hash bit; iteration follows bucket order.
6. **What happens with `null` keys?** One allowed, hash 0, bucket 0; `ConcurrentHashMap` forbids them.
7. **What breaks when two threads write a `HashMap`?** Lost updates and corrupted chains; `size()` and the table disagree; no exception is guaranteed.
8. **How is `HashSet` implemented?** A `HashMap` with a shared dummy `PRESENT` value.

## Related

### Prerequisites
- [[equals & hashCode Contract]] — the contract the map relies on
- [[Object Layout & Compact Headers]] — the 32-byte node arithmetic

### Builds on this
- [[ConcurrentHashMap Internals]] — the same table with CAS and bin locks
- [[TreeMap & Sorted Collections]] — the red-black tree used for treeified bins
- [[String Internals & String Pool]] — cached string hashes as keys
- [[Comparable & Comparator]] — how treeified bins order keys
- [[Immutability in Java]] — why keys must not change
- [[Java 8]] — treeification and ordered resize splits

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw put, get and resize (lo/hi split) on a whiteboard
- [ ] I can recite 16 / 0.75 / 8 / 6 / 64 and what each does
- [ ] I can explain why a shared `HashMap` loses entries and what to use instead
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] In a heap histogram of the customer service, how many `HashMap$Node` instances exist and which maps own them?
- [ ] Which of our hot-path maps are built without presizing, and does a resize show up in the profiler?
