---
title: "Streams API"
type: concept
category: Java Language
tags: [concept, java]
aliases: [java.util.stream, Stream pipeline, Lazy evaluation, IntStream, Parallel streams, Gatherers]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 8]]", "[[Java 9]]", "[[Java 16]]", "[[Java 22]]", "[[Java 24]]", "[[Lambdas & Functional Interfaces]]", "[[Collectors]]", "[[Optional]]", "[[Boxing, Integer Cache & Numeric Pitfalls]]", "[[Executors & Thread Pools]]", "[[ArrayList, LinkedList & ArrayDeque]]", "[[Immutability in Java]]"]
summary: "A stream is a single-use, lazily evaluated pipeline of intermediate operations (filter, map, flatMap, sorted, limit, takeWhile) ending in one terminal operation (collect, reduce, count, findFirst) that pulls elements one at a time through every stage; it is a way to express a loop declaratively, not a collection, and the traps are reuse, stateful or side-effecting lambdas, boxing, sorted/distinct buffering the whole input, and parallel() on the common ForkJoinPool."
created: 2026-11-04
updated: 2026-11-04
---

# Streams API

> [!abstract] In one sentence
> A stream is a lazy, one-shot description of "take elements from a source, pass each through these stages, and finish with this operation" that only executes when the terminal operation asks for results, so you write the *what* of a loop and let the library handle iteration, short-circuiting and, if you insist, parallelism.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `Stream.of("x", "y", "z").filter(f).map(m).findFirst()` — in what order do the calls `f(x)`, `m(x)`, `f(y)` … happen, and is `f(z)` ever called? What changes if you insert `.sorted()` before `map`?

## Definition

A `Stream<T>` (and the primitive `IntStream`, `LongStream`, `DoubleStream`) is a sequence of elements from a **source** — a collection, an array, `Stream.of`, `Stream.iterate`/`generate`, `Files.lines`, `String.chars`, a `Spliterator` — passed through zero or more **intermediate operations** that return a new stream (`filter`, `map`, `mapToInt`, `flatMap`, `mapMulti`, `distinct`, `sorted`, `peek`, `limit`, `skip`, `takeWhile`, `dropWhile`) and consumed by exactly one **terminal operation** (`forEach`, `collect`, `toList`, `reduce`, `count`, `sum`, `min`/`max`, `anyMatch`/`allMatch`/`noneMatch`, `findFirst`/`findAny`, `iterator`). Intermediate operations are *lazy*: building the pipeline runs nothing. The whole package arrived in [[Java 8]]; [[Java 9]] added `takeWhile`, `dropWhile`, `ofNullable` and the three-argument `iterate`; [[Java 16]] added `toList()` and `mapMulti`; [[Java 22]] previewed and [[Java 24]] finalised **gatherers** (`Stream.gather`, JEP 485), the extension point for custom intermediate operations such as windowing and folding.

## Problem solved

The typical pre-8 aggregation was a loop with a temporary list, a nested loop, and a mutable accumulator — every reader had to re-derive the intent, and every change risked the iteration state. Streams separate the *shape* of the computation (filter → group → sum) from its *execution*, which gives three things: readable intent for the common cases, short-circuiting and laziness for free (`findFirst` stops the source; `limit` on an infinite `iterate` terminates), and a single switch to parallel execution for the rare CPU-bound bulk computation. They are deliberately **not** a data structure: no indices, no re-reading, no random access.

## How it works

Calling an intermediate operation wraps the previous stage in a new `ReferencePipeline` node; nothing touches the source. The terminal operation builds a chain of `Sink` objects (one per stage, linked downstream) and drives the source's `Spliterator`, pushing each element through the whole sink chain before pulling the next one — **vertical** execution, element by element, not stage by stage. Short-circuiting terminals (`findFirst`, `anyMatch`, `limit`) make the sinks report `cancellationRequested()` so the driver stops early. A **stateful** stage (`sorted`, `distinct`, `skip` in ordered parallel streams) cannot push on until it has seen all of its input, so it acts as a barrier: `sorted` buffers everything, sorts, then re-emits. A **parallel** stream splits the spliterator recursively and evaluates the fragments as ForkJoin tasks on the common pool, then combines partial results — which only pays when the source splits well (`ArrayList`, arrays, `IntStream.range`) and the per-element work is CPU-bound.

```mermaid
flowchart LR
    src["source<br/>List / array / iterate"] --> sp["Spliterator<br/>tryAdvance / trySplit"]
    sp --> f["filter sink<br/>stateless"]
    f --> m["map sink<br/>stateless"]
    m --> s["sorted sink<br/>stateful: buffers all"]
    s --> l["limit sink<br/>short-circuits"]
    l --> t["terminal op<br/>collect / findFirst"]
    t -->|"cancellationRequested"| sp
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Streams API — How it works.excalidraw]]
> [[Streams API — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Ordering matters: an ordered source (`List`) plus ordered operations gives deterministic results even in parallel, at the cost of merging; `unordered()` or a `HashSet` source releases that constraint. `peek` exists for debugging and is permitted to be skipped entirely when the pipeline can compute its result without traversing (`count()` on a sized source with no filter, since 9).

## Code

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

class StreamFacts {
    record Txn(String account, String type, long paise) {}

    static List<Txn> sample() {
        return List.of(new Txn("A1", "CREDIT", 50_000), new Txn("A1", "DEBIT", 12_000),
                       new Txn("B2", "CREDIT", 7_000),  new Txn("B2", "DEBIT", 9_000),
                       new Txn("C3", "CREDIT", 100_000));
    }

    // a lazy pipeline: nothing runs until the terminal operation pulls
    static List<String> topCreditAccounts(List<Txn> txns, int n) {
        return txns.stream()
            .filter(t -> t.type().equals("CREDIT"))                   // intermediate, lazy, stateless
            .sorted(Comparator.comparingLong(Txn::paise).reversed())  // stateful: buffers everything first
            .limit(n)                                                 // short-circuiting
            .map(Txn::account)
            .toList();                                                // Java 16: unmodifiable list
    }

    // primitive streams avoid boxing; sum / average / max come for free
    static long totalDebits(List<Txn> txns) {
        return txns.stream().filter(t -> t.type().equals("DEBIT")).mapToLong(Txn::paise).sum();
    }

    // flatMap: one-to-many; mapMulti (16): push-style alternative that allocates no inner streams
    static List<Integer> digits(List<String> codes) {
        return codes.stream().flatMap(s -> s.chars().mapToObj(c -> c - '0')).toList();
    }
    static List<Txn> largeOnly(List<Txn> txns, long min) {
        return txns.stream().<Txn>mapMulti((t, sink) -> { if (t.paise() >= min) sink.accept(t); }).toList();
    }

    // Java 9: iterate with a condition, takeWhile / dropWhile, ofNullable
    static List<Integer> powersBelow(int limit) {
        return Stream.iterate(1, x -> x < limit, x -> x * 2).toList();
    }
    static List<Integer> prefixUnder(List<Integer> sorted, int bound) {
        return sorted.stream().takeWhile(x -> x < bound).toList();   // stops at the first failure, unlike filter
    }
    static long countOrZero(List<Txn> maybeNull) {
        return Stream.ofNullable(maybeNull).flatMap(List::stream).count();
    }

    // laziness made visible: elements flow one at a time through all stages (vertical), not stage by stage
    static void traceOrder() {
        Stream.of("x", "y", "z")
            .peek(s -> System.out.print("filter " + s + " | "))
            .filter(s -> !s.equals("y"))
            .peek(s -> System.out.print("map " + s + " | "))
            .map(String::toUpperCase)
            .findFirst()                                              // short-circuits: z is never visited
            .ifPresent(s -> System.out.println("-> " + s));
    }

    public static void main(String[] args) {
        System.out.println(topCreditAccounts(sample(), 2));           // [C3, A1]
        System.out.println(totalDebits(sample()));                    // 21000
        System.out.println(digits(List.of("12", "3")));               // [1, 2, 3]
        System.out.println(largeOnly(sample(), 50_000).size());       // 2
        System.out.println(powersBelow(20));                          // [1, 2, 4, 8, 16]
        System.out.println(prefixUnder(List.of(1, 3, 5, 2), 4));      // [1, 3]
        System.out.println(countOrZero(null));                        // 0
        traceOrder();                                                 // filter x | map x | -> X
        Stream<String> s = Stream.of("once");
        s.count();
        try { s.count(); } catch (IllegalStateException e) { System.out.println("stream already consumed"); }
    }
}
```

The predict question's answer is in `traceOrder`: `f(x)`, `m(x)`, done — `y` and `z` are never touched. Insert `sorted()` and every element must pass `filter` first, because sorting needs them all; `map` still runs only for the first one `findFirst` takes.

Gatherers (final in [[Java 24]], JEP 485) fill the gap that `collect` cannot: intermediate operations with state. They are newer than 21, so only a sketch:

```java
// snippet — Java 24+, java.util.stream.Gatherers
List<List<Txn>> batches = txns.stream().gather(Gatherers.windowFixed(100)).toList();   // fixed-size batches
List<Long> running = amounts.stream().gather(Gatherers.scan(() -> 0L, Long::sum)).toList(); // prefix sums
```

## Pitfalls

> [!warning] Common mistakes
> - **Reusing a stream.** A stream is consumed by one terminal operation; the second use throws `IllegalStateException: stream has already been operated upon or closed`. Keep the *source* and call `.stream()` again.
> - **Side effects in `map`/`filter`/`peek`.** Lambdas must be non-interfering and stateless; mutating a list inside `forEach` of a stream over the same list throws `ConcurrentModificationException`, and `peek` may not run at all when the pipeline can skip traversal. Use `peek` for debugging only.
> - **Boxing.** `list.stream().map(x -> x * 2).reduce(0, Integer::sum)` boxes per element; `mapToInt(...).sum()` does not ([[Boxing, Integer Cache & Numeric Pitfalls]]).
> - **`sorted` / `distinct` on large or infinite streams.** They buffer the entire input; `Stream.iterate(...).sorted().limit(5)` never finishes. Put `limit` before stateful stages when the semantics allow.
> - **`parallel()` by reflex.** It uses the common `ForkJoinPool` shared by the whole JVM (parallelism = cores − 1), it hurts I/O-bound work, and any blocking call inside it starves everything else that uses the pool ([[Executors & Thread Pools]]). Measure first; expect a win only for CPU-bound work on ≥ 10⁴ elements that split well.
> - **`toList()` versus `Collectors.toList()`.** `Stream.toList()` (16) returns an *unmodifiable* list that permits nulls; `Collectors.toList()` returns an `ArrayList` in practice but promises nothing. Calling `add` on the former throws `UnsupportedOperationException`.
> - **Checked exceptions and early returns.** You cannot `return` from the enclosing method inside a lambda or throw a checked exception; if the loop body needs either, write a loop.
> - **`findFirst` on an unordered parallel stream** still returns the encounter-order first (and pays for it); `findAny` is the cheap one.
> - **Streams as the only tool.** A five-stage pipeline with nested `flatMap` and a `Collectors.groupingBy` of a `groupingBy` is harder to read than two loops. Readability is the point; when the stream loses, drop it.

## Performance notes

A sequential stream over an `ArrayList` is within a small constant factor of a hand-written loop after JIT warm-up, but the pipeline objects, sinks and lambdas are allocated per terminal call and the interface calls per element inline only when the site is monomorphic; in a tight loop over millions of ints a plain `for` with an `int[]` is still faster, and `IntStream` is the middle ground. `flatMap` allocates an inner stream per element — `mapMulti` was added precisely to avoid that for small fan-outs. `sorted` costs O(n log n) and O(n) memory; `distinct` keeps a `HashSet`. For parallel streams the rule of thumb from the JDK team is `N × Q > 10 000` (elements times per-element cost in simple ops) before parallelism pays, and the source must split well: `ArrayList`/arrays split in O(1), `LinkedList` and `iterate` do not ([[ArrayList, LinkedList & ArrayDeque]]).

## How it shows up at work

In the Boot 3 services streams do the in-memory shaping between the repository and the response: filtering a page of orders, mapping entities to record DTOs ([[Records]]), building `Map<accountId, List<Txn>>` with [[Collectors]], and joining ids into an `IN (...)` clause with `Collectors.joining`. In the Kafka consumers a batch listener receives `List<ConsumerRecord<K, V>>`; `records.stream().map(ConsumerRecord::value).collect(groupingBy(Event::accountId))` turns one poll into per-account work, and `takeWhile` is the right tool for "process in order until the first poison record". Keep `parallel()` out of request handlers: Tomcat (or virtual threads) already gives you request-level parallelism, and a parallel stream inside a request shares one small common pool with every other request. The one place a parallel stream earned its keep was a nightly reconciliation job that hashed a few million ledger rows in memory.

## Interview questions

1. **What is the difference between intermediate and terminal operations?** Intermediate ones are lazy and return a stream; the single terminal operation triggers execution and produces a result or side effect.
2. **In what order are elements processed?** Vertically: each element flows through all stages before the next is pulled, except across stateful barriers like `sorted` and `distinct`.
3. **Why can't you reuse a stream?** Its spliterator is consumed; the design is one pass. Re-create it from the source.
4. **`map` versus `flatMap`?** `map` is one-to-one; `flatMap` maps each element to a stream and concatenates, one-to-many. `mapMulti` (16) is the push-based variant without inner streams.
5. **When does `parallel()` help?** CPU-bound, no blocking, large splittable source, no shared mutable state; it runs on the common ForkJoinPool. Never in request threads doing I/O.
6. **`Stream.toList()` versus `collect(Collectors.toList())`?** 16's `toList()` is unmodifiable and null-tolerant; the collector returns a mutable list by convention, not by contract.
7. **What does `takeWhile` do that `filter` does not?** It stops at the first element failing the predicate instead of testing every element.
8. **What are gatherers?** `Stream.gather(Gatherer)` (final in 24, JEP 485): user-defined intermediate operations with state, such as `windowFixed`, `fold`, `scan`; they do for intermediate stages what `Collector` does for terminal ones.

## Related

### Prerequisites
- [[Lambdas & Functional Interfaces]] — every stage takes one
- [[Optional]] — the result type of `findFirst`, `min`, `max`, `reduce` without identity

### Builds on this
- [[Collectors]] — the terminal operation you use most
- [[Immutability in Java]] — why `toList()` is unmodifiable
- [[Executors & Thread Pools]] — the common ForkJoinPool that `parallel()` uses
- [[Java 8]], [[Java 9]], [[Java 16]], [[Java 22]], [[Java 24]] — where each method landed

Sources: https://openjdk.org/jeps/107 · https://openjdk.org/jeps/485 · https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/stream/package-summary.html

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw source → spliterator → sink chain → terminal on a whiteboard and explain vertical execution
- [ ] I can name the stateful and the short-circuiting operations
- [ ] I can say when NOT to use a stream and when NOT to use `parallel()`
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Do any of our request paths call `parallelStream()`? What is the common pool parallelism on a 2-CPU pod?
- [ ] Which batch Kafka listeners would read better with `takeWhile` instead of a flag inside `forEach`?
