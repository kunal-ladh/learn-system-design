---
title: "ArrayList, LinkedList & ArrayDeque"
type: concept
category: Collections
tags: [concept, collections]
aliases: [ArrayList, LinkedList, ArrayDeque, Deque, Stack, Circular buffer, SequencedCollection]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[HashMap Internals]]", "[[Object Layout & Compact Headers]]", "[[Boxing, Integer Cache & Numeric Pitfalls]]", "[[Immutability in Java]]", "[[Comparable & Comparator]]", "[[Streams API]]", "[[Java 21]]", "[[Java 9]]"]
summary: "ArrayList is a lazily allocated Object[] that grows by 1.5x with System.arraycopy, LinkedList is a doubly linked chain of 24-byte nodes that only wins when you insert through a live ListIterator, and ArrayDeque is a circular array with head and tail indices that is the right stack and queue for everything single-threaded — with the traps that matter: remove(int) vs remove(Object) on List<Integer>, Arrays.asList being fixed-size, List.of rejecting null, subList being a live view, and ArrayDeque rejecting null because null is its empty marker."
created: 2026-11-04
updated: 2026-11-04
---

# ArrayList, LinkedList & ArrayDeque

> [!abstract] In one sentence
> `ArrayList` is a growable array (×1.5, `arraycopy` on insert in the middle), `LinkedList` is a doubly linked chain that pays a 24-byte node and a cache miss per element for an O(1) insert you can only exploit through a `ListIterator`, and `ArrayDeque` is a circular array with `head`/`tail` that gives O(1) at both ends with no per-element object — so the default answer is `ArrayList` for lists and `ArrayDeque` for stacks and queues, and `LinkedList` almost never.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `List<Integer> xs = new ArrayList<>(List.of(10, 20, 30)); xs.remove(1); xs.remove(Integer.valueOf(10));` — what is left in the list, and why does the first call not remove `1`?

## Definition

`ArrayList<E>` holds `Object[] elementData` and `int size`. `new ArrayList<>()` allocates nothing until the first `add`, which creates an array of `DEFAULT_CAPACITY = 10`; a full array grows to `old + (old >> 1)` (via `ArraysSupport.newLength`, capped near `Integer.MAX_VALUE - 8`). `get`/`set` are a bounds check and an array access; `add(i, e)` and `remove(i)` shift the tail with `System.arraycopy`; `modCount` makes iterators fail-fast.

`LinkedList<E>` is a doubly linked list of `Node { E item; Node next, prev; }` with `first`/`last` pointers; it implements both `List` and `Deque`. `get(i)` walks from the nearer end.

`ArrayDeque<E>` is a circular buffer `Object[] elements` with `head` and `tail` indices; `addFirst` decrements `head` modulo the length, `addLast` increments `tail`, a full array grows (by 2 below 64 elements, by 50 % above). It forbids `null` because an empty slot is `null`. It implements `Deque` (so `push`/`pop`/`peek` = `addFirst`/`removeFirst`/`peekFirst`, and `offer`/`poll` = `addLast`/`pollFirst`), is faster than `Stack` (which is a synchronized `Vector`) and than `LinkedList` as a queue, and is not thread-safe. Since [[Java 21]] all three are `SequencedCollection`s: `getFirst()`, `getLast()`, `addFirst`, `addLast`, `removeFirst`, `removeLast`, `reversed()`.

## Problem solved

A sequence needs cheap indexed access, cheap append, and sometimes cheap insert or removal at the ends or the middle. No single layout gives all three. A contiguous array gives O(1) index and amortised O(1) append, with O(n) middle insert; a linked chain gives O(1) insert anywhere *if you already hold the node*, with O(n) index. The practical twist is hardware: an array of references is one allocation that prefetches well, while a linked list is `n` allocations scattered across the heap, each access a likely cache miss. That is why `ArrayList` beats `LinkedList` even on the workloads `LinkedList` is designed for, unless the insert is through a live iterator and the list is large. `ArrayDeque` closes the last gap — O(1) at *both* ends without per-node objects — by letting the array wrap around.

## How it works

**ArrayList growth.** `add(e)` calls `grow()` only when `size == elementData.length`; the new array is `Arrays.copyOf(old, newCapacity)`. Adding one million elements one at a time triggers about 35 copies (`10, 15, 22, 33, 49, … `), moving ~3 million references in total — cheap, but presizing with `new ArrayList<>(n)` or `ensureCapacity(n)` avoids it, and `trimToSize()` returns the slack when a list becomes long-lived.

> [!example] ArrayList after 11 adds: capacity 10 -> 15
> ![[ArrayList, LinkedList & ArrayDeque — ArrayList after 11 adds- capacity 10 -- 15.excalidraw]]
> [[ArrayList, LinkedList & ArrayDeque — ArrayList after 11 adds- capacity 10 -- 15.excalidraw|Open in Excalidraw]] — newCapacity = old + (old >> 1); the old array is copied with Arrays.copyOf and dropped

%% excalidraw-spec
{"kind": "array", "title": "ArrayList after 11 adds: capacity 10 -> 15", "values": ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k", null], "pointers": {"size": 11, "capacity": 15}, "highlight": [10], "labels": {"10": "11th add triggered grow"}, "caption": "newCapacity = old + (old >> 1); the old array is copied with Arrays.copyOf and dropped"}
%%

**ArrayList middle insert.** `add(3, x)` on a 10-element list runs `arraycopy(elementData, 3, elementData, 4, 7)` then writes slot 3. `remove(3)` is the mirror and nulls the last slot so the GC can collect it. `removeIf` and `removeAll` are smarter: one pass with a bitset, O(n) total rather than O(n²).

**ArrayDeque wrap-around.** With a 8-slot array, `head = 6`, `tail = 2` means elements live at `6, 7, 0, 1`. `addFirst` writes at `(head - 1) & (len - 1)` (Java 8; Java 9+ uses `dec(head, len)` since lengths are no longer powers of two), `addLast` at `tail` then `tail = inc(tail, len)`; when `head == tail` after an add the array is full and `grow` reallocates and unwraps.

> [!example] ArrayDeque circular buffer, 8 slots, 4 elements
> ![[ArrayList, LinkedList & ArrayDeque — ArrayDeque circular buffer, 8 slots, 4 elements.excalidraw]]
> [[ArrayList, LinkedList & ArrayDeque — ArrayDeque circular buffer, 8 slots, 4 elements.excalidraw|Open in Excalidraw]] — iteration order a, b, c, d; addFirst writes at slot 5, addLast at slot 2; null marks empty, so null elements are forbidden

%% excalidraw-spec
{"kind": "array", "title": "ArrayDeque circular buffer, 8 slots, 4 elements", "values": ["c", "d", null, null, null, null, "a", "b"], "pointers": {"head": 6, "tail": 2}, "highlight": [6, 7, 0, 1], "caption": "iteration order a, b, c, d; addFirst writes at slot 5, addLast at slot 2; null marks empty, so null elements are forbidden"}
%%

**LinkedList node.** Every element costs a `Node` (12-byte header + 3 compressed references = 24 bytes, see [[Object Layout & Compact Headers]]) on top of the element itself, versus 4 bytes per slot in an `ArrayList`. `get(i)` is `i < size / 2 ? walk from first : walk from last`, so a `for (int i …) list.get(i)` loop over a `LinkedList` is O(n²).

> [!example] LinkedList with a ListIterator positioned after b
> ![[ArrayList, LinkedList & ArrayDeque — LinkedList with a ListIterator positioned after b.excalidraw]]
> [[ArrayList, LinkedList & ArrayDeque — LinkedList with a ListIterator positioned after b.excalidraw|Open in Excalidraw]] — iterator.add(x) splices a node between b and c in O(1); list.add(2, x) first walks to index 2

%% excalidraw-spec
{"kind": "list", "title": "LinkedList with a ListIterator positioned after b", "nodes": ["a", "b", "c", "d"], "pointers": {"first": 0, "cursor": 2, "last": 3}, "caption": "iterator.add(x) splices a node between b and c in O(1); list.add(2, x) first walks to index 2"}
%%

```mermaid
flowchart TD
    q["I need a sequence of elements"] --> idx{"indexed access or<br/>mostly append?"}
    idx -->|"yes"| al["ArrayList<br/>(presize if size known)"]
    idx -->|"no"| ends{"push/pop/offer/poll<br/>at the ends only?"}
    ends -->|"yes"| ad["ArrayDeque"]
    ends -->|"no"| mid{"insert/remove in the middle<br/>while iterating?"}
    mid -->|"yes, via ListIterator"| ll["LinkedList (rare)"]
    mid -->|"no"| al
    al --> ts{"shared across threads?"}
    ad --> ts
    ts -->|"read-mostly"| cow["CopyOnWriteArrayList"]
    ts -->|"producer/consumer"| bq["ArrayBlockingQueue /<br/>ConcurrentLinkedDeque"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[ArrayList, LinkedList & ArrayDeque — How it works.excalidraw]]
> [[ArrayList, LinkedList & ArrayDeque — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The predict question: `List.remove(int index)` is chosen for the literal `1`, so the element at index 1 (`20`) goes; the second call is `remove(Object)` and removes the value `10`. What is left is `[30]`. With `xs.remove(Integer.valueOf(1))` nothing would be removed — see [[Boxing, Integer Cache & Numeric Pitfalls]].

## Code

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class SequenceFacts {
    // the Deque API you forget: a stack and a queue from the same class
    static boolean balanced(String s) {
        Deque<Character> stack = new ArrayDeque<>();
        for (char c : s.toCharArray()) {
            switch (c) {
                case '(', '[', '{' -> stack.push(c);                       // addFirst
                case ')' -> { if (stack.isEmpty() || stack.pop() != '(') return false; }
                case ']' -> { if (stack.isEmpty() || stack.pop() != '[') return false; }
                case '}' -> { if (stack.isEmpty() || stack.pop() != '{') return false; }
                default -> { }
            }
        }
        return stack.isEmpty();
    }

    static List<Integer> bfsOrder(Map<Integer, List<Integer>> adj, int start) {
        Deque<Integer> queue = new ArrayDeque<>();
        Set<Integer> seen = new HashSet<>(List.of(start));
        List<Integer> order = new ArrayList<>();
        queue.offer(start);                                                // addLast
        while (!queue.isEmpty()) {
            int u = queue.poll();                                          // pollFirst, null when empty
            order.add(u);
            for (int v : adj.getOrDefault(u, List.of())) if (seen.add(v)) queue.offer(v);
        }
        return order;
    }

    // chunking a batch into groups of 10 (SQS SendMessageBatch limit) with subList views
    static <T> List<List<T>> chunks(List<T> items, int size) {
        List<List<T>> out = new ArrayList<>((items.size() + size - 1) / size);
        for (int i = 0; i < items.size(); i += size) out.add(List.copyOf(items.subList(i, Math.min(i + size, items.size()))));
        return out;                       // copyOf: the chunk survives later changes to items
    }

    // the remove overload trap on List<Integer>
    static List<Integer> removeTrap() {
        List<Integer> xs = new ArrayList<>(List.of(10, 20, 30));
        xs.remove(1);                     // remove(int index): drops 20
        xs.remove(Integer.valueOf(10));   // remove(Object): drops the value 10
        return xs;                        // [30]
    }

    // removing while iterating: iterator.remove, or removeIf (one pass, bitset)
    static void dropEvens(List<Integer> xs) {
        for (Iterator<Integer> it = xs.iterator(); it.hasNext(); ) if (it.next() % 2 == 0) it.remove();
    }
    static void dropEvensFast(List<Integer> xs) { xs.removeIf(x -> x % 2 == 0); }

    // Java 21 SequencedCollection: no more get(size() - 1)
    static <T> T lastOf(List<T> xs) { return xs.getLast(); }

    // Spot the bug: three lists that look mutable and are not
    static void fixedSizeTraps() {
        List<String> a = Arrays.asList("x", "y");   // fixed-size view over the array: set ok, add throws
        List<String> b = List.of("x", "y");         // immutable, null-hostile: contains(null) throws NPE
        List<String> c = Collections.unmodifiableList(new ArrayList<>(a));
        a.set(0, "z");                              // fine, writes through to the array
        // a.add("w"); b.add("w"); c.add("w");      // UnsupportedOperationException, all three
    }
}
```

**Spot the bug:** `fixedSizeTraps` — `Arrays.asList` returns `java.util.Arrays$ArrayList`, not `java.util.ArrayList`; it supports `set` but not `add`/`remove`. `List.of` is immutable *and* throws `NullPointerException` from `contains(null)`. If a method needs to mutate, copy first: `new ArrayList<>(a)`.

## Performance characteristics

| Operation | `ArrayList` | `LinkedList` | `ArrayDeque` |
|---|---|---|---|
| `get(i)` / `set(i)` | O(1) | O(n) | — (not a `List`) |
| `add(e)` at end | amortised O(1), O(n) on grow | O(1) | amortised O(1) |
| `add(0, e)` / `addFirst` | O(n) shift | O(1) | amortised O(1) |
| `add(i, e)` middle | O(n) | O(n) walk, O(1) via `ListIterator` | — |
| `remove(Object)` | O(n) | O(n) | O(n) |
| `removeFirst` / `poll` | O(n) | O(1) | O(1) |
| `contains` | O(n) | O(n) | O(n) |
| memory per element (compressed oops) | 4 B slot (+ slack up to 50 %) | 24 B node + 4 B ref in neighbours | 4 B slot (+ slack) |
| iteration | sequential, prefetch-friendly | pointer chasing | sequential, may wrap |
| `null` elements | allowed | allowed | **forbidden** |
| fail-fast iterator | yes | yes | yes |

## Pitfalls

> [!warning] Common mistakes
> - `remove(int)` vs `remove(Object)` on `List<Integer>`; `Integer.valueOf(x)` selects the object overload.
> - `Arrays.asList` is fixed-size and backed by the array; `List.of` and `Stream.toList()` are immutable; `Collectors.toList()` gives an `ArrayList` today but does not promise it.
> - `subList` is a live view: structural changes to the parent make the view throw `ConcurrentModificationException`; `List.copyOf(subList)` to detach.
> - Modifying a list inside a for-each loop: `ConcurrentModificationException`, best-effort. Use `Iterator.remove`, `removeIf`, or iterate by index backwards.
> - `LinkedList` as a queue "because it is a linked list": `ArrayDeque` is faster and smaller; `LinkedList` only pays off with a `ListIterator` and insertions during traversal.
> - `java.util.Stack` for a stack: synchronized `Vector`, with `search` and index access that break the abstraction; use `Deque<T> s = new ArrayDeque<>()`.
> - `ArrayDeque.push(null)`: `NullPointerException`. `ArrayDeque.iterator()` runs from head (stack top) to tail — `removeFirst` throws on empty, `pollFirst` returns `null`.
> - Growing an `ArrayList` to millions of elements one `add` at a time without presizing, then keeping it: up to 50 % slack until `trimToSize`.
> - `Collections.synchronizedList` for sharing: fine for single operations, but iteration must be wrapped in `synchronized (list)`; prefer `CopyOnWriteArrayList` for read-mostly listener lists.

## How it shows up at work

Nearly every list a Boot 3 service touches is an `ArrayList`: Jackson deserialises JSON arrays into one, Spring Data JPA returns one (with `Collectors.toList()` semantics), a Kafka batch listener receives `List<ConsumerRecord<K,V>>` sized by `max.poll.records`. Presizing matters in the hot loops: a consumer that collects a poll into `new ArrayList<>(records.count())` before a bulk upsert avoids five regrowths per batch. Chunking an outbound SQS batch into tens is the `subList` idiom above; forgetting `List.copyOf` and then clearing the parent list is a classic `ConcurrentModificationException` at runtime. Under a pod memory limit the per-element difference is real: a 10-million-element `LinkedList<Long>` costs ~240 MB in nodes plus ~160 MB in boxed `Long`s, an `ArrayList<Long>` ~40 MB plus the same boxes, and a `long[]` 80 MB — see [[Boxing, Integer Cache & Numeric Pitfalls]]. `ArrayDeque` is the right stack for recursion-free tree walks and the right queue for BFS in a coding round; `LinkedList` in a code review is a question ("why?"), not a choice.

## Interview questions

1. **How does `ArrayList` grow?** Lazily to 10 on the first add, then by 50 % (`old + old >> 1`) with `Arrays.copyOf`; amortised O(1) append.
2. **`ArrayList` vs `LinkedList`?** Array: O(1) index, O(n) middle insert, contiguous and cache-friendly, 4 B per element. Linked: O(n) index, O(1) insert through an iterator, 24 B node per element, pointer chasing. Default to `ArrayList`.
3. **Why prefer `ArrayDeque` over `Stack` and `LinkedList`?** Circular array: O(1) at both ends, no per-element node, no synchronization; `Stack` is a synchronized `Vector` with leaky index methods.
4. **Why does `ArrayDeque` reject `null`?** Empty slots are `null`, and `poll`/`peek` return `null` to mean empty.
5. **What does `subList` return?** A view backed by the parent; structural modification of the parent invalidates it.
6. **What is a fail-fast iterator?** It checks `modCount` on every `next` and throws `ConcurrentModificationException` on a best-effort basis; it is not a thread-safety mechanism.
7. **What does `SequencedCollection` add in Java 21?** `getFirst`/`getLast`/`addFirst`/`addLast`/`removeFirst`/`removeLast`/`reversed()` on `List`, `Deque`, `LinkedHashSet`, `LinkedHashMap`.
8. **Which list to share between threads?** `CopyOnWriteArrayList` for read-mostly, a `BlockingQueue` for hand-off, otherwise confine to one thread.

## Related

### Prerequisites
- [[Object Layout & Compact Headers]] — where the 24-byte node and 4-byte slot come from
- [[Boxing, Integer Cache & Numeric Pitfalls]] — the `remove(int)` trap and boxed-element cost

### Builds on this
- [[HashMap Internals]] — a `HashMap` is an array of lists too
- [[Comparable & Comparator]] — `List.sort` and the ordering contract
- [[Streams API]] — `Stream.toList()` vs `Collectors.toList()`
- [[Immutability in Java]] — `List.of`, `List.copyOf`, unmodifiable views
- [[Java 21]] — `SequencedCollection`
- [[Java 9]] — `List.of` and the `ArrayDeque` rewrite

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the ArrayList grow and the ArrayDeque wrap-around on a whiteboard
- [ ] I can recite the Deque methods for stack and queue use and which ones throw vs return null
- [ ] I can explain why LinkedList rarely wins
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which hot-path lists in the ledger service are built without presizing, and does `Arrays.copyOf` show in the allocation profile?
- [ ] Is there any `LinkedList` or `Stack` left in our code base, and what was the reason?
