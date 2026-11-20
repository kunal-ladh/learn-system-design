---
title: "TreeMap & Sorted Collections"
type: concept
category: Collections
tags: [concept, collections]
aliases: [TreeMap, TreeSet, NavigableMap, SortedMap, Red-black tree, floorKey, ceilingKey, ConcurrentSkipListMap]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Comparable & Comparator]]", "[[HashMap Internals]]", "[[equals & hashCode Contract]]", "[[ArrayList, LinkedList & ArrayDeque]]", "[[Object Layout & Compact Headers]]", "[[ConcurrentHashMap Internals]]", "[[Java 21]]"]
summary: "TreeMap is a red-black tree of 40-byte entries ordered by compareTo or a Comparator (never by equals or hashCode) that gives O(log n) get/put/remove plus the navigation HashMap cannot — floorKey, ceilingKey, headMap, tailMap, subMap, first/last, descending — and TreeSet is a TreeMap underneath; the price is log n per operation, pointer chasing, and the rule that the ordering must be consistent with equals or entries silently merge."
created: 2026-11-04
updated: 2026-11-04
---

# TreeMap & Sorted Collections

> [!abstract] In one sentence
> `TreeMap` keeps keys in a balanced red-black tree ordered by `compareTo` or a `Comparator`, so every operation is O(log n) and you get range and neighbour queries (`floorKey`, `ceilingKey`, `headMap`, `tailMap`, `subMap`) that a hash table cannot answer — at the cost of 40 bytes per entry, no O(1) path, and an ordering that must agree with `equals` or two distinct keys collapse into one.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `Set<String> s = new TreeSet<>(String.CASE_INSENSITIVE_ORDER); s.add("a"); s.add("A");` — what is `s.size()`, and what does `s.contains("A")` return? Which method of `String` was never called?

## Definition

`java.util.TreeMap<K,V>` implements `NavigableMap` (which extends `SortedMap`, and since [[Java 21]] `SequencedMap`). Entries are `Entry { K key; V value; Entry left, right, parent; boolean color; }` nodes of a red-black tree: a binary search tree whose colouring invariants (root black, no red with a red child, equal black height on every root-to-leaf path) keep the height ≤ 2·log₂(n+1). Order comes from the `Comparator` given to the constructor or, if none, from the keys' `Comparable.compareTo`; `equals` and `hashCode` are never consulted. A `null` key is allowed only if the comparator accepts it (natural ordering throws `NullPointerException`); `null` values are allowed. `TreeSet<E>` is a `TreeMap<E, Object>` with a shared `PRESENT` value. `ConcurrentSkipListMap`/`ConcurrentSkipListSet` are the lock-free concurrent equivalents (a skip list, also O(log n), weakly consistent iterators).

## Problem solved

A hash table answers "what is the value for exactly this key?" and nothing else. Many real questions are about *order*: the largest key not above `t` (the rate-limit bucket a timestamp belongs to, the node that owns a hash on a consistent-hashing ring), all keys in a range (events between two timestamps), the smallest or largest key (the next scheduled job), or just "iterate in sorted order" (deterministic JSON for a signature). Sorting a list each time is O(n log n) per query; a balanced tree makes each of these O(log n) while still allowing O(log n) inserts and deletes. Red-black trees are the choice over AVL because rebalancing after an insert or delete touches O(1) rotations, which favours write-heavy maps; the same structure backs the treeified bins in [[HashMap Internals]].

## How it works

**get(k).** Start at the root; `cmp = compare(k, node.key)`; go left if negative, right if positive, return the node if zero. The comparison is the entire cost: a `Comparator` that allocates (string concatenation, `Objects.hash`) or compares many fields multiplies every operation.

**put(k, v).** Search as for `get`; if a node compares equal, replace its value and return (the key object already in the map stays — the new key is discarded). Otherwise attach a new red node at the leaf position and call `fixAfterInsertion`: while the parent is red, either recolour (uncle red) or rotate (uncle black), at most two rotations. `remove` is `deleteEntry` with `fixAfterDeletion`, at most three rotations.

**Navigation.** `floorKey(k)` is the greatest key ≤ k, `ceilingKey(k)` the least key ≥ k, `lowerKey`/`higherKey` the strict versions; each is one root-to-leaf walk remembering the best candidate. `firstKey`/`lastKey` follow the left/right spine. `headMap(to)`, `tailMap(from)`, `subMap(from, to)` return **live views** (changes in either direction are visible; the inclusive/exclusive overloads take boolean flags; writing a key outside the view's range throws `IllegalArgumentException`). `pollFirstEntry`/`pollLastEntry` remove and return. In-order iteration uses the `parent` pointer to find successors in amortised O(1) per step, so a full iteration is O(n) with no stack.

The tree after inserting 10, 20, 30, 40, 50, 25 in that order (two rotations and two recolourings on the way):

> [!example] TreeMap red-black tree after 10, 20, 30, 40, 50, 25
> ![[TreeMap & Sorted Collections — TreeMap red-black tree after 10, 20, 30, 40, 50, 25.excalidraw]]
> [[TreeMap & Sorted Collections — TreeMap red-black tree after 10, 20, 30, 40, 50, 25.excalidraw|Open in Excalidraw]] — highlighted nodes are red; black height is 2 on every path; floorKey(27) = 25, ceilingKey(27) = 30, headMap(30) = {10, 20, 25}

%% excalidraw-spec
{"kind": "tree", "title": "TreeMap red-black tree after 10, 20, 30, 40, 50, 25", "levels": [20, 10, 40, null, null, 30, 50, 25, null, null, null], "highlight": [2, 7], "caption": "highlighted nodes are red; black height is 2 on every path; floorKey(27) = 25, ceilingKey(27) = 30, headMap(30) = {10, 20, 25}"}
%%

```mermaid
flowchart TD
    q["ordered question on keys"] --> what{"which question?"}
    what -->|"exact key"| hm["HashMap: O(1)<br/>TreeMap only if you also<br/>need order"]
    what -->|"nearest key <= t or >= t"| fl["floorKey / ceilingKey<br/>lowerKey / higherKey"]
    what -->|"all keys in [a, b)"| sm["subMap(a, true, b, false)<br/>live view"]
    what -->|"min / max, remove it"| pf["firstKey / lastKey<br/>pollFirstEntry / pollLastEntry"]
    what -->|"expire everything before t"| hd["headMap(t).clear()"]
    what -->|"many threads"| cs["ConcurrentSkipListMap"]
    fl --> cost["each O(log n), one walk"]
    sm --> cost
    pf --> cost
    hd --> cost
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[TreeMap & Sorted Collections — How it works.excalidraw]]
> [[TreeMap & Sorted Collections — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The predict question: `size()` is 1 and `contains("A")` is `true` — the comparator said `"a"` and `"A"` are equal, so the second `add` was a no-op and the set still holds `"a"`. `String.equals` was never called. This is "not consistent with equals": `Set` semantics are defined in terms of `equals`, and the `TreeSet` Javadoc warns the behaviour is well defined but violates the general contract.

## Code

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class SortedFacts {
    // sliding-window rate limiter: timestamps -> count, expire with headMap
    static final class SlidingWindow {
        private final TreeMap<Long, Integer> hits = new TreeMap<>();
        private final long windowMillis; private final int limit; private int total;
        SlidingWindow(long windowMillis, int limit) { this.windowMillis = windowMillis; this.limit = limit; }
        synchronized boolean allow(long now) {
            NavigableMap<Long, Integer> expired = hits.headMap(now - windowMillis, false);   // live view
            for (int c : expired.values()) total -= c;
            expired.clear();                                               // removes from hits too
            if (total >= limit) return false;
            hits.merge(now, 1, Integer::sum); total++;
            return true;
        }
    }

    // consistent-hashing ring: the owner of a key is the first node clockwise from its hash
    static final class Ring {
        private final TreeMap<Integer, String> ring = new TreeMap<>();
        void add(String node, int replicas) { for (int i = 0; i < replicas; i++) ring.put((node + "#" + i).hashCode(), node); }
        String owner(String key) {
            if (ring.isEmpty()) return null;
            Map.Entry<Integer, String> e = ring.ceilingEntry(key.hashCode());
            return (e != null ? e : ring.firstEntry()).getValue();          // wrap around
        }
    }

    // interval lookup: which booked slot (if any) contains t?
    static Optional<int[]> slotContaining(TreeMap<Integer, Integer> startToEnd, int t) {
        Map.Entry<Integer, Integer> e = startToEnd.floorEntry(t);
        return e != null && t < e.getValue() ? Optional.of(new int[]{e.getKey(), e.getValue()}) : Optional.empty();
    }

    // Spot the bug: an ordering that is not consistent with equals
    record Employee(String id, String name, int salary) {}
    static int distinctEmployees(List<Employee> es) {
        Set<Employee> bySalary = new TreeSet<>(Comparator.comparingInt(Employee::salary));
        bySalary.addAll(es);
        return bySalary.size();           // two employees with equal salary count as one
    }
    static int distinctEmployeesFixed(List<Employee> es) {
        Set<Employee> s = new TreeSet<>(Comparator.comparingInt(Employee::salary).thenComparing(Employee::id));
        s.addAll(es);
        return s.size();
    }

    // deterministic key order for a canonical string (signatures, cache keys)
    static String canonical(Map<String, String> params) {
        StringBuilder sb = new StringBuilder();
        new TreeMap<>(params).forEach((k, v) -> sb.append(k).append('=').append(v).append('&'));
        return sb.toString();
    }
}
```

**Spot the bug:** `distinctEmployees` — the comparator looks only at salary, so the set merges employees with equal pay and `size()` under-counts. Any ordering used in a `TreeMap`/`TreeSet` needs a total tie-break (an id) unless merging is what you want. See [[Comparable & Comparator]].

## Performance characteristics

| Operation | `TreeMap` | `HashMap` | Note |
|---|---|---|---|
| `get` / `put` / `remove` / `containsKey` | O(log n) comparisons | O(1) average | each step is a `compare` call — keep comparators cheap |
| `floorKey` / `ceilingKey` / `lowerKey` / `higherKey` | O(log n) | not available | one root-to-leaf walk |
| `firstKey` / `lastKey` | O(log n) | not available | walk the spine (not cached) |
| `headMap` / `tailMap` / `subMap` | O(1) to create, live view | not available | iteration O(k + log n) |
| full iteration | O(n), sorted | O(capacity + n), unordered | successor via parent pointers, no recursion |
| memory per entry (compressed oops) | ~40 B entry | 32 B node + 4 B slot | `Entry` has 5 references + colour; see [[Object Layout & Compact Headers]] |
| `null` key | only with a null-safe comparator | one allowed | `Comparator.nullsFirst` |
| concurrent variant | `ConcurrentSkipListMap` | `ConcurrentHashMap` | skip list, lock-free, O(log n) |
| build from n sorted entries | O(n) (`putAll` on a `SortedMap` uses `buildFromSorted`) | O(n) | sorting first then bulk-building beats n inserts |

## Pitfalls

> [!warning] Common mistakes
> - An ordering inconsistent with `equals`: keys the comparator calls equal are merged, and `Map.equals` across a `TreeMap` and a `HashMap` can disagree. Add a tie-break.
> - A comparator that is not a total order (`(a, b) -> a.score > b.score ? 1 : -1`, never 0; or `a - b` overflowing on `int`): the tree becomes inconsistent, `get` misses keys that are present. Use `Integer.compare`.
> - Mutating a key while it is in the map: the tree is no longer a search tree at that node; the entry is lost until a rebuild.
> - `headMap`/`tailMap`/`subMap` are views, not copies: `clear()` on the view removes from the map (useful), and inserting out of range throws. `new TreeMap<>(view)` to copy.
> - Natural ordering with a `null` key: `NullPointerException` on `put`, even into an empty map.
> - Using `TreeMap` when only iteration order is needed: `LinkedHashMap` is O(1) and smaller. Using it for a one-off sorted output: `list.sort` once is cheaper than n log n tree inserts plus a walk.
> - Expecting `firstKey()`/`lastKey()` to be O(1); they are O(log n) walks, and both throw `NoSuchElementException` on empty — `firstEntry()` returns `null` instead.
> - `PriorityQueue` is not a sorted collection: only `peek` is the minimum; iteration order is heap order.
> - `TreeSet.remove(x)` uses the comparator, not `equals`, so an element can be "present" by `equals` and not removable, or vice versa.

## How it shows up at work

A canonical parameter string for an HMAC signature — the kind of thing a NSDL S2S callback or a payment-gateway request needs — is `new TreeMap<>(params)` iterated in order; Jackson can do the same for whole objects with `SerializationFeature.ORDER_MAP_ENTRIES_BY_KEYS`, which is how you get deterministic JSON for cache keys and idempotency hashes. A sliding-window limiter per API key is the `headMap(now - window).clear()` idiom; Redis sorted sets (`ZADD`/`ZRANGEBYSCORE`/`ZREMRANGEBYSCORE`) are the same tree, shared across pods. Consistent hashing for sharding is `ceilingEntry` with wrap-around — Kafka's default partitioner does not use it (it hashes modulo partitions), but client-side sharding over Redis nodes does. JPA `@OrderBy` on a `SortedSet` field forces a `TreeSet`, which forces the entity to be `Comparable` or an `@SortComparator` to be present, and merges entities whose comparator says equal — a silent data loss that appears as "a child disappeared from the collection". Under a memory limit, a `TreeMap<Long, X>` with millions of entries costs 40 bytes per entry plus a boxed `Long` key; sort a `long[]` and binary-search it instead when the set is static.

## Interview questions

1. **How is `TreeMap` implemented?** A red-black tree of entries with parent pointers; O(log n) get/put/remove with at most two (insert) or three (delete) rotations.
2. **`TreeMap` vs `HashMap`?** Order and navigation vs O(1); 40 B vs 32 B per entry; `compareTo` vs `hashCode`/`equals`; no `null` key under natural ordering.
3. **What does "consistent with equals" mean and why does it matter?** `compare(a, b) == 0` iff `a.equals(b)`; otherwise the map merges or separates keys differently from `equals` and breaks the `Map`/`Set` contracts.
4. **Give three uses of `floorKey`/`ceilingKey`.** Consistent-hashing ring owner, the time bucket a timestamp falls into, the booking that contains a given time.
5. **What does `headMap` return?** A live, range-restricted view; clearing it removes from the backing map.
6. **How would you keep a sorted map across threads?** `ConcurrentSkipListMap`; `Collections.synchronizedSortedMap` serialises everything.
7. **How is `TreeSet` implemented?** A `TreeMap` with a dummy value; `add` is `put`, `contains` is `containsKey`.
8. **Why red-black rather than AVL?** Fewer rotations on update (O(1) amortised), slightly taller tree; good for write-heavy maps.

## Related

### Prerequisites
- [[Comparable & Comparator]] — the ordering the tree is built on
- [[equals & hashCode Contract]] — what "consistent with equals" refers to

### Builds on this
- [[HashMap Internals]] — treeified bins reuse the red-black tree
- [[ConcurrentHashMap Internals]] — and `ConcurrentSkipListMap` as the concurrent sorted map
- [[ArrayList, LinkedList & ArrayDeque]] — sort once vs keep sorted
- [[Object Layout & Compact Headers]] — the 40-byte entry
- [[Java 21]] — `SequencedMap`

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw a red-black insert with one recolour and one rotation on a whiteboard
- [ ] I can list floor/ceiling/lower/higher/head/tail/sub and say which are views
- [ ] I can explain consistent-with-equals with the TreeSet CASE_INSENSITIVE example
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Where do we canonicalise request parameters for signatures today, and is the ordering a `TreeMap` or a `sorted()` stream?
- [ ] Do any JPA entities use `SortedSet` with a comparator that is not consistent with `equals`?
