---
title: "Collectors"
type: concept
category: Java Language
tags: [concept, java]
aliases: [java.util.stream.Collectors, groupingBy, partitioningBy, toMap, teeing, Collector interface]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 8]]", "[[Java 9]]", "[[Java 10]]", "[[Java 12]]", "[[Java 16]]", "[[Streams API]]", "[[Lambdas & Functional Interfaces]]", "[[Optional]]", "[[HashMap Internals]]", "[[TreeMap & Sorted Collections]]", "[[equals & hashCode Contract]]", "[[Immutability in Java]]", "[[Records]]"]
summary: "A Collector is a recipe of four functions — supplier, accumulator, combiner, finisher — that a stream's collect() uses to fold elements into a mutable container; Collectors supplies the ready-made ones (toList, toSet, toMap, joining, counting, summing, groupingBy, partitioningBy, mapping, filtering, flatMapping, teeing, collectingAndThen) and they compose by nesting a downstream collector inside groupingBy; the traps are toMap's duplicate-key exception and null intolerance, HashMap ordering assumptions, and nested groupings nobody can read."
created: 2026-11-04
updated: 2026-11-04
---

# Collectors

> [!abstract] In one sentence
> A collector packages "create a container, add an element to it, merge two containers, finish" so that `collect` can fold a stream into a list, a map, a string, a count or a nested grouping in one terminal call, and because the *downstream* of `groupingBy` is itself a collector, the small set of building blocks composes into any aggregation you would otherwise write as nested loops over maps.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `orders.stream().collect(Collectors.toMap(Order::customer, Order::paise))` with two orders from the same customer — does it keep the first, the last, sum them, or throw? And what happens if one order's `paise()` returns `null`?

## Definition

`Collector<T, A, R>` is the interface behind `Stream.collect`: `T` is the element type, `A` the mutable accumulation type (often hidden as `?`), `R` the result. It exposes `supplier()`, `accumulator()`, `combiner()` (used only by parallel streams to merge partial containers), `finisher()` and `characteristics()` (`IDENTITY_FINISH`, `UNORDERED`, `CONCURRENT`). The `Collectors` utility class, all in [[Java 8]], provides the standard ones; [[Java 9]] added `filtering` and `flatMapping`, [[Java 10]] `toUnmodifiableList/Set/Map`, [[Java 12]] `teeing`, and [[Java 16]] moved the most common case onto the stream itself as `Stream.toList()`.

| Family | Collectors | Result |
|---|---|---|
| Containers | `toList`, `toSet`, `toCollection(TreeSet::new)`, `toUnmodifiableList` | the elements |
| Maps | `toMap(k, v)`, `toMap(k, v, merge)`, `toMap(k, v, merge, mapFactory)`, `toUnmodifiableMap`, `toConcurrentMap` | `Map<K,V>` |
| Scalars | `counting`, `summingLong`, `averagingDouble`, `minBy`, `maxBy`, `summarizingLong`, `reducing`, `joining` | one value |
| Grouping | `groupingBy(classifier)`, `groupingBy(classifier, downstream)`, `groupingBy(classifier, mapFactory, downstream)`, `partitioningBy(predicate, downstream)`, `groupingByConcurrent` | `Map<K, D>` |
| Adapters | `mapping`, `filtering`, `flatMapping`, `collectingAndThen`, `teeing` | wrap another collector |

## Problem solved

Aggregations are where loop code rots: a `Map<String, List<Order>>` built with `getOrDefault` and `put`, a second map for totals, a third pass to sort the keys. `collect` makes the aggregation a *value* you can name, test and compose, it handles the parallel merge for you, and `groupingBy` with a downstream collector expresses "group, then per group do X" without a nested loop. `teeing` solves the "I need two results from one pass" problem (count and sum, min and max) without traversing twice or holding the whole list.

## How it works

`collect` calls `supplier()` once (per thread in parallel), then `accumulator().accept(container, element)` for every element, then `finisher().apply(container)`. `groupingBy(classifier, downstream)` keeps a `HashMap<K, A>`; for each element it computes the key, does `computeIfAbsent(key, k -> downstream.supplier().get())`, and feeds the element to the downstream accumulator for that bucket; its finisher runs the downstream finisher on every value. That is the whole trick: the downstream collector is an ordinary collector, so `counting()`, `mapping(f, toList())`, `summingLong`, another `groupingBy` or a `teeing` all plug in. `partitioningBy` is `groupingBy` over a boolean with both keys pre-populated. `toMap` uses `Map.merge`, which is why a duplicate key without a merge function throws and why a `null` value throws `NullPointerException` regardless.

```mermaid
flowchart TD
    e["element"] --> k["classifier(e) -> key"]
    k --> m[("HashMap key -> container")]
    m --> has{"bucket exists?"}
    has -->|"no"| sup["downstream.supplier()<br/>new bucket container"]
    sup --> acc
    has -->|"yes"| acc["downstream.accumulator()<br/>add e to the bucket"]
    acc --> more{"more elements?"}
    more -->|"yes"| e
    more -->|"no"| fin["downstream.finisher()<br/>on every bucket"]
    fin --> out["Map key -> result"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Collectors — How it works.excalidraw]]
> [[Collectors — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

`reduce` and `collect` differ in contract: `reduce` must treat its accumulator as immutable and return a new value each step (correct for sums, wasteful for lists); `collect` is built around mutating a container and merging containers, which is why `collect(ArrayList::new, List::add, List::addAll)` is right and `reduce(new ArrayList<>(), ...)` is wrong in parallel.

## Code

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

class CollectorFacts {
    record Order(String customer, String status, long paise) {}

    static List<Order> orders() {
        return List.of(new Order("kunal", "PAID", 500), new Order("kunal", "PAID", 300),
                       new Order("asha", "PENDING", 200), new Order("asha", "PAID", 900),
                       new Order("ravi", "FAILED", 100));
    }

    public static void main(String[] args) {
        List<Order> os = orders();

        // groupingBy with a map factory and a downstream collector: Map<customer, total>
        Map<String, Long> totalByCustomer = os.stream()
            .collect(Collectors.groupingBy(Order::customer, TreeMap::new, Collectors.summingLong(Order::paise)));
        System.out.println(totalByCustomer);                          // {asha=1100, kunal=800, ravi=100}

        // partitioningBy always yields both keys, even when one side is empty
        Map<Boolean, List<String>> paidSplit = os.stream()
            .collect(Collectors.partitioningBy(o -> o.status().equals("PAID"),
                     Collectors.mapping(Order::customer, Collectors.toList())));
        System.out.println(paidSplit.get(false));                     // [asha, ravi]

        // toMap: the merge function is mandatory when keys repeat, otherwise IllegalStateException
        Map<String, Long> maxByCustomer = os.stream()
            .collect(Collectors.toMap(Order::customer, Order::paise, Math::max));
        System.out.println(maxByCustomer.get("kunal"));               // 500

        // teeing (12): two collectors over the same elements, one merged result
        double paidShare = os.stream().collect(Collectors.teeing(
            Collectors.filtering(o -> o.status().equals("PAID"), Collectors.counting()),
            Collectors.counting(),
            (paid, all) -> (double) paid / all));
        System.out.println(paidShare);                                // 0.6

        // joining, summarizing, collectingAndThen
        String names = os.stream().map(Order::customer).distinct().collect(Collectors.joining(", ", "[", "]"));
        LongSummaryStatistics stats = os.stream().collect(Collectors.summarizingLong(Order::paise));
        List<Order> frozen = os.stream().filter(o -> o.paise() > 250)
            .collect(Collectors.collectingAndThen(Collectors.toList(), Collections::unmodifiableList));
        System.out.println(names + " " + stats.getMax() + " " + frozen.size()); // [kunal, asha, ravi] 900 3

        // nested grouping: customer -> status -> count
        Map<String, Map<String, Long>> matrix = os.stream()
            .collect(Collectors.groupingBy(Order::customer,
                     Collectors.groupingBy(Order::status, Collectors.counting())));
        System.out.println(matrix.get("asha").get("PAID"));           // 1

        // a hand-written Collector: supplier, accumulator, combiner, finisher (+ characteristics)
        Collector<Order, long[], Long> sumPaise = Collector.of(
            () -> new long[1],
            (acc, o) -> acc[0] += o.paise(),
            (a, b) -> { a[0] += b[0]; return a; },
            acc -> acc[0]);
        System.out.println(os.stream().collect(sumPaise));            // 2000

        // reduce vs collect: reduce must never mutate its accumulator, collect is built for mutation
        long viaReduce = os.stream().map(Order::paise).reduce(0L, Long::sum);
        System.out.println(viaReduce);                                // 2000
    }
}
```

The predict question's answer: the two-argument `toMap` throws `IllegalStateException: Duplicate key kunal (attempted merging values 500 and 300)`; a `null` value throws `NullPointerException` from `Map.merge` even with a merge function. Keep the last with `(a, b) -> b`, sum with `Long::sum`, or fall back to `groupingBy` when a key legitimately repeats.

**Spot the bug:** `Collectors.groupingBy(Order::customer, Collectors.toList())` and then `result.get("kunal").add(order)` — fine today because the inner list happens to be an `ArrayList`, but `groupingBy(…, toUnmodifiableList())` or a future JDK change breaks it. If you mutate the result, use `toCollection(ArrayList::new)` to say so.

## Pitfalls

> [!warning] Common mistakes
> - **`toMap` without a merge function** when keys can repeat — the exception arrives in production with the first duplicate, not in tests built from clean fixtures.
> - **`null` values in `toMap`/`toUnmodifiableMap`/`groupingBy` keys.** `toMap` rejects null values (from `Map.merge`), `groupingBy` rejects a null key (`Objects.requireNonNull` on the classifier result), `toUnmodifiable*` reject nulls everywhere. Map null to a sentinel or filter first.
> - **Assuming order.** `groupingBy` and `toMap` give a `HashMap`; `toSet` gives a `HashSet`. Pass `LinkedHashMap::new` or `TreeMap::new` as the map factory when order matters ([[HashMap Internals]], [[TreeMap & Sorted Collections]]).
> - **Grouping by a key with a broken `equals`/`hashCode`.** A mutable key class or a record with an array component groups wrongly ([[equals & hashCode Contract]]); records with scalar components are the safe key.
> - **Three-deep nesting.** `groupingBy(a, groupingBy(b, mapping(c, toList())))` is correct and unreadable; extract the downstream into a named `static final Collector` or write a loop.
> - **`counting()` returns `Long`, `summingInt` returns `Integer`, `averagingInt` returns `Double`.** Type mismatches here produce confusing inference errors that look like a lambda problem.
> - **`collectingAndThen(toList(), Collections::unmodifiableList)`** is the 8-era idiom; use `toUnmodifiableList()` (10) or `Stream.toList()` (16) and remember both reject or tolerate nulls differently (`toUnmodifiableList` rejects, `Stream.toList` allows).
> - **`joining` on non-strings.** It takes `CharSequence`; map first (`map(Object::toString)`), or you get a compile error far from the cause.
> - **`groupingByConcurrent` / `toConcurrentMap`** ignore encounter order; use them only with `parallel()` and only when order is irrelevant.

## Performance notes

`collect` is one pass; the cost is the container operations. `groupingBy` does one `HashMap.computeIfAbsent` per element plus the downstream accumulator, so a `groupingBy(..., counting())` over a million rows is a million hash lookups; `counting()` is `summingLong(e -> 1L)` over a `long[]` accumulator, so there is no boxing per element, only one `Long` per key in the result map. `toList` grows an `ArrayList` by doubling; `toCollection(() -> new ArrayList<>(n))` avoids the resizes when you know the size. `joining` uses a `StringBuilder` and is the right way to build a large string from a stream; string `+=` inside `reduce` is O(n²). `teeing` costs nothing extra over the two collectors it wraps. In parallel, the combiner is called per split, so collectors with expensive merges (`toMap` merging large maps) scale badly; `groupingByConcurrent` avoids merging at the cost of order.

## How it shows up at work

Most `collect` calls in the Boot 3 services turn a repository result into the shape the response or the next step needs: `toMap(Account::id, Function.identity())` for an id lookup before a loop, `groupingBy(Txn::accountId, summingLong(Txn::paise))` for a balance summary, `partitioningBy(Txn::isCredit)` for a credit/debit split in the ledger, `joining(",")` for a log line or an `IN` clause. In the Kafka batch consumers `groupingBy(record -> record.key())` turns one poll into per-key sequential work that preserves ordering within a key ([[Spring Kafka Essentials]]). The `toMap` duplicate-key exception is a real incident shape: a partner API started returning the same reference twice in one page, the mapping code threw, and the consumer stopped on that message until a merge function was added. `teeing` was the right tool for "how many of this batch succeeded and what was the total" in a single pass over a reconciliation file.

## Interview questions

1. **What are the parts of a `Collector`?** Supplier (new container), accumulator (add element), combiner (merge two containers, parallel only), finisher (container → result), characteristics.
2. **`reduce` versus `collect`?** `reduce` folds immutable values and must not mutate its accumulator; `collect` mutates a container and merges containers — use it for lists, maps, builders.
3. **What does `groupingBy` return and how do you change it?** A `HashMap<K, List<T>>` by default; the three-argument form takes a map factory and a downstream collector, e.g. `groupingBy(f, TreeMap::new, counting())`.
4. **`groupingBy` versus `partitioningBy`?** Partitioning is grouping by a boolean with both keys always present, even if one list is empty.
5. **What does `toMap` do on duplicate keys?** Throws `IllegalStateException` unless you pass a merge function; it also throws on null values.
6. **What is `teeing`?** Java 12: feeds every element to two collectors and merges the two results with a `BiFunction` in one pass.
7. **How do you make the collected list unmodifiable?** `Collectors.toUnmodifiableList()` (10), `Stream.toList()` (16), or `collectingAndThen` with `Collections::unmodifiableList` on older code.
8. **How would you write a custom collector?** `Collector.of(supplier, accumulator, combiner, finisher, characteristics...)` — for example a running `long[]` sum, or a `StringBuilder` with a custom separator.

## Related

### Prerequisites
- [[Streams API]] — `collect` is a terminal operation on a stream
- [[Lambdas & Functional Interfaces]] — classifier, mapper and merge functions
- [[equals & hashCode Contract]] — what makes a sound grouping key

### Builds on this
- [[Records]] — the natural grouping key and DTO target
- [[Optional]] — `minBy`/`maxBy` return `Optional`
- [[Immutability in Java]] — unmodifiable results and their null rules
- [[Java 8]], [[Java 9]], [[Java 10]], [[Java 12]], [[Java 16]] — where each collector arrived

Sources: https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/Collectors.html · https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/Collector.html

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw how `groupingBy` feeds a downstream collector per bucket on a whiteboard
- [ ] I can write `groupingBy`, `partitioningBy`, `toMap` with merge, and `teeing` from memory
- [ ] I can name the null and duplicate-key rules of `toMap`, `groupingBy` and the unmodifiable collectors
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Where do we use the two-argument `toMap` on data from a partner API, and what guarantees uniqueness there?
- [ ] Which `groupingBy` results are mutated afterwards and should use `toCollection(ArrayList::new)` explicitly?
