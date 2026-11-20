---
title: "Comparable & Comparator"
type: concept
category: Collections
tags: [concept, collections]
aliases: [Comparable, Comparator, compareTo, Natural ordering, TimSort, Stable sort, thenComparing, nullsFirst]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[TreeMap & Sorted Collections]]", "[[equals & hashCode Contract]]", "[[Lambdas & Functional Interfaces]]", "[[Streams API]]", "[[Records]]", "[[Boxing, Integer Cache & Numeric Pitfalls]]", "[[ArrayList, LinkedList & ArrayDeque]]", "[[Generics & Wildcards]]"]
summary: "Comparable.compareTo gives a type one natural ordering and Comparator.compare gives any number of external ones; both must be total orders (antisymmetric, transitive, consistent) or TimSort throws 'Comparison method violates its general contract' and TreeMap loses keys — built with Comparator.comparing/thenComparing/reversed/nullsFirst, used by List.sort (stable TimSort), Arrays.sort on primitives (unstable dual-pivot quicksort), TreeMap, PriorityQueue and Stream.sorted, with the traps of a - b overflow, reversed() flipping the whole chain, lambda type inference, and orderings that disagree with equals."
created: 2026-11-04
updated: 2026-11-04
---

# Comparable & Comparator

> [!abstract] In one sentence
> `Comparable` is the one ordering a type carries with it and `Comparator` is an ordering you hand in from outside; both must be consistent total orders because `TimSort`, `TreeMap` and `PriorityQueue` trust them blindly, and the `Comparator.comparing(...).thenComparing(...).reversed()` chain is how you compose one without writing `if` ladders.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `people.sort(Comparator.comparing(Person::city).thenComparing(Person::age).reversed())` — is this "city ascending, then age descending", or something else?

## Definition

`Comparable<T>` has one method, `int compareTo(T other)`: negative, zero or positive as `this` is less than, equal to or greater than `other`. It defines the type's *natural ordering*, used when you call `Collections.sort(list)`, `Arrays.sort(objects)`, `new TreeMap<>()`, `new PriorityQueue<>()`, `Stream.sorted()` or `Collections.max` without a comparator. `String`, boxed numbers, `java.time` types, enums (by declaration order) and `BigDecimal` implement it; [[Records]] do not get one generated.

`Comparator<T>` is a functional interface with `int compare(T a, T b)` plus default and static combinators: `comparing(keyExtractor)`, `comparing(keyExtractor, keyComparator)`, `comparingInt/Long/Double` (no boxing), `thenComparing(...)` in the same variants, `reversed()`, `naturalOrder()`, `reverseOrder()`, `nullsFirst(cmp)`, `nullsLast(cmp)`. Both contracts require a **total order**: `sgn(compare(x, y)) == -sgn(compare(y, x))`, transitivity, and `compare(x, y) == 0` implying `sgn(compare(x, z)) == sgn(compare(y, z))`; and both *should* be consistent with `equals` ([[equals & hashCode Contract]]), the one notable exception in the JDK being `BigDecimal` (`compareTo` ignores scale, `equals` does not).

## Problem solved

Sorting, ordered maps and heaps need a way to ask "which of these two comes first?" without knowing the type. A single interface method answers it, but one ordering per type is not enough: the same `Person` list is sorted by name on one screen and by age on another, and `String` wants case-insensitive sorting in one place and locale-aware in another. `Comparator` externalises the ordering so a type can have many, and the [[Java 8]] combinators make them composable: a key extractor plus a comparator for the key, chained by priority, reversed, null-tolerant. The contract exists because the algorithms are optimised on the assumption that it holds: `TimSort` merges runs it has already proven sorted and detects a contradiction only sometimes (the famous `IllegalArgumentException: Comparison method violates its general contract!`), while a red-black tree never detects it and simply misplaces keys.

## How it works

**Composition.** `Comparator.comparing(f)` returns `(a, b) -> f(a).compareTo(f(b))`. `c1.thenComparing(c2)` returns `(a, b) -> { int r = c1.compare(a, b); return r != 0 ? r : c2.compare(a, b); }`. `c.reversed()` returns `(a, b) -> c.compare(b, a)` — of the *whole* comparator it is called on, which is the predict question: the chain `comparing(city).thenComparing(age).reversed()` is "city descending, then age descending". To reverse one key, reverse it where it is built: `comparing(city).thenComparing(age, reverseOrder())` or `thenComparing(comparingInt(Person::age).reversed())`.

**Type inference.** `Comparator.comparing(p -> p.city())` alone infers `T` from the target type, but `.reversed()` after it breaks the chain of inference (the lambda is typed before the target is known), giving "cannot find symbol". Use a method reference (`Person::city`), an explicit lambda parameter type (`(Person p) -> p.city()`), or `Comparator.<Person, String>comparing(...)`.

**Which sort runs.** `Arrays.sort(int[])` and other primitive overloads use a dual-pivot quicksort (not stable — irrelevant for primitives, but it means you cannot sort `int[]` with a comparator; box or sort indices). `Arrays.sort(Object[])`, `Collections.sort`, `List.sort` and `Stream.sorted` use `TimSort`, a stable merge sort that finds existing runs and is O(n) on already-sorted input, O(n log n) worst case. Stability is what makes "sort by city, then (stably) by name" possible as two passes, and what keeps insertion order among equal keys.

**Where the comparator is consulted.** `TreeMap` on every `get`/`put` (a slow comparator slows every operation), `PriorityQueue` on `offer`/`poll` (sift up/down, O(log n) comparisons), `TimSort` O(n log n) times during a sort — so extract keys once (`comparing` calls the extractor on every comparison; for an expensive key, precompute into a record or use the Schwartzian idiom).

```mermaid
flowchart TD
    s["I need an ordering"] --> own{"is it THE ordering<br/>of the type?"}
    own -->|"yes, one obvious order"| cmp["implement Comparable<T><br/>consistent with equals"]
    own -->|"no, or several"| key{"single key?"}
    key -->|"yes"| c1["Comparator.comparing(key)<br/>comparingInt for primitives"]
    key -->|"several"| c2["comparing(k1).thenComparing(k2)"]
    c1 --> dir{"descending?"}
    c2 --> dir
    dir -->|"whole chain"| rev["chain.reversed()"]
    dir -->|"one key"| rk["thenComparing(k, reverseOrder())"]
    dir -->|"no"| nul{"nulls possible?"}
    rev --> nul
    rk --> nul
    nul -->|"yes"| nf["nullsFirst / nullsLast around it"]
    nul -->|"no"| use["List.sort / TreeMap / PriorityQueue"]
    nf --> use
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Comparable & Comparator — How it works.excalidraw]]
> [[Comparable & Comparator — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Stability, pictured: sorting by department keeps the original order among equal departments.

> [!example] TimSort is stable: sort by dept keeps arrival order within a dept
> ![[Comparable & Comparator — TimSort is stable- sort by dept keeps arrival order within a dept.excalidraw]]
> [[Comparable & Comparator — TimSort is stable- sort by dept keeps arrival order within a dept.excalidraw|Open in Excalidraw]] — after sort(comparing(dept)): Bo/eng, Di/eng, Ana/ops, Cy/ops, Ed/ops — eng and ops groups each keep 1st-before-3rd-before-5th order

%% excalidraw-spec
{"kind": "array", "title": "TimSort is stable: sort by dept keeps arrival order within a dept", "values": ["Ana/ops", "Bo/eng", "Cy/ops", "Di/eng", "Ed/ops"], "labels": {"0": "1st", "1": "2nd", "2": "3rd", "3": "4th", "4": "5th"}, "caption": "after sort(comparing(dept)): Bo/eng, Di/eng, Ana/ops, Cy/ops, Ed/ops — eng and ops groups each keep 1st-before-3rd-before-5th order"}
%%

## Code

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class OrderingFacts {
    record Person(String name, String city, int age, Integer score) {}

    // a composed comparator: city asc, then age desc, then name, nulls in score last
    static final Comparator<Person> BY_CITY_THEN_AGE_DESC =
        Comparator.comparing(Person::city)
                  .thenComparing(Comparator.comparingInt(Person::age).reversed())
                  .thenComparing(Person::name);
    static final Comparator<Person> BY_SCORE_NULLS_LAST =
        Comparator.comparing(Person::score, Comparator.nullsLast(Comparator.naturalOrder()));

    // Spot the bug: reversed() applies to the whole chain built so far
    static final Comparator<Person> WRONG = Comparator.comparing(Person::city).thenComparing(Person::age).reversed();

    // natural ordering on a value type: Comparable, consistent with equals, no subtraction
    record Version(int major, int minor) implements Comparable<Version> {
        @Override public int compareTo(Version o) {
            int c = Integer.compare(major, o.major);
            return c != 0 ? c : Integer.compare(minor, o.minor);
        }
    }

    // the overflow bug: a - b is not a valid comparator for ints near the limits
    static final Comparator<Integer> OVERFLOWS = (a, b) -> a - b;         // Integer.MIN_VALUE - 1 wraps positive
    static final Comparator<Integer> CORRECT = Integer::compare;

    // sort a primitive array by a custom order: sort indices, or box
    static int[] sortedByAbs(int[] xs) {
        Integer[] boxed = Arrays.stream(xs).boxed().toArray(Integer[]::new);
        Arrays.sort(boxed, Comparator.comparingInt(Math::abs));
        return Arrays.stream(boxed).mapToInt(Integer::intValue).toArray();
    }

    // top-k with a min-heap: the comparator decides what "smallest" means
    static List<Person> oldestK(List<Person> people, int k) {
        PriorityQueue<Person> heap = new PriorityQueue<>(Comparator.comparingInt(Person::age));   // youngest on top
        for (Person p : people) { heap.offer(p); if (heap.size() > k) heap.poll(); }
        List<Person> out = new ArrayList<>(heap);
        out.sort(Comparator.comparingInt(Person::age).reversed());
        return out;
    }

    // the type-inference trap and three fixes
    static Comparator<Person> inferenceFixes() {
        Comparator<Person> a = Comparator.comparing(Person::city).reversed();
        Comparator<Person> b = Comparator.comparing((Person p) -> p.city()).reversed();
        Comparator<Person> c = Comparator.<Person, String>comparing(p -> p.city()).reversed();
        return a.thenComparing(b).thenComparing(c);
    }
}
```

**Spot the bug:** `WRONG` — it sorts by city *descending* and then age descending, not city ascending. `reversed()` wraps the comparator it is called on, and by the time it is called the comparator is already the two-key chain.

## Performance characteristics

| Algorithm / use | Complexity | Stable | Note |
|---|---|---|---|
| `Arrays.sort(int[] …)` | O(n log n), dual-pivot quicksort | n/a | no comparator overload for primitives |
| `Arrays.sort(Object[])`, `List.sort`, `Collections.sort` | O(n log n), O(n) on sorted input (TimSort) | yes | allocates a temp array up to n/2 |
| `Arrays.parallelSort` | parallel merge sort over ForkJoinPool | yes | worth it above ~1 M elements |
| `Stream.sorted()` | collects to an array, TimSort | yes | needs the whole stream; not lazy |
| `TreeMap` / `TreeSet` | O(log n) comparisons per op | — | comparator cost multiplies everything |
| `PriorityQueue` | O(log n) `offer`/`poll`, O(1) `peek` | no | iteration is heap order, not sorted |
| `comparing(key)` vs `comparingInt(key)` | — | — | `comparing` boxes primitive keys and calls `compareTo`; `comparingInt` does not |
| key extraction | called twice per comparison | — | precompute expensive keys before sorting |

## Pitfalls

> [!warning] Common mistakes
> - `a - b` for `int` keys: overflow flips the sign; `(int) (a - b)` for `long` is worse. Use `Integer.compare`/`Long.compare`/`comparingInt`.
> - `reversed()` at the end of a chain reverses the whole chain; reverse the single key instead.
> - A comparator that is not a total order (returns `1` for both `(a, b)` and `(b, a)`, or uses `>` on doubles so `NaN` compares as equal to everything): `TimSort` may throw, `TreeMap` silently misplaces, `PriorityQueue` returns the wrong element.
> - Ordering inconsistent with `equals` in a `TreeMap`/`TreeSet`: keys merge — see [[TreeMap & Sorted Collections]].
> - `Comparator.comparing(lambda).reversed()` failing to compile: inference; use a method reference or type the lambda parameter.
> - `String.compareTo` is by UTF-16 code unit, so `"Z" < "a"` and accented letters sort after `z`; use `String.CASE_INSENSITIVE_ORDER` or `java.text.Collator` for human sorting.
> - `null` elements: `comparing(Person::score)` throws `NullPointerException` on the first `null` score; wrap with `nullsFirst`/`nullsLast`, and note that `nullsFirst(cmp)` handles null *elements*, while `comparing(key, nullsFirst(cmp))` handles null *keys*.
> - Changing a field used by the comparator while the object is in a `TreeMap` or `PriorityQueue`: the structure is silently corrupted.
> - Assuming `PriorityQueue.iterator()` or `toString()` is sorted; only `peek`/`poll` are.
> - `Collections.sort` on a `LinkedList`: it copies to an array, sorts, writes back — works, but it is a sign the list should be an `ArrayList`.

## How it shows up at work

Spring sorts beans implementing `Ordered` or annotated `@Order` with `AnnotationAwareOrderComparator` — filter chains, `HandlerInterceptor`s, `@EventListener`s, and `@Transactional` advisors all depend on it, which is why a wrong `@Order` moves your security filter after your logging filter. Spring Data's `Sort.by("createdAt").descending()` is a comparator turned into `ORDER BY`; the `Pageable` in a ledger query is the database sorting, not Java — keep it there for anything larger than a page. In code, the common cases are a top-k over a Kafka batch with a `PriorityQueue`, ordering events by `(partition, offset)` with a record that implements `Comparable`, and sorting API responses by a nullable field (the `nullsLast` form above). `BigDecimal` amounts should be compared with `compareTo`, never `equals`, both in sorting and in equality checks ([[Boxing, Integer Cache & Numeric Pitfalls]]). A comparator that calls `toString()` or formats dates on each comparison has shown up in profiles as the top frame of a report endpoint; precompute the key.

## Interview questions

1. **`Comparable` vs `Comparator`?** Natural ordering inside the type vs external, many possible; `compareTo(T)` vs `compare(T, T)`; `Comparator` composes with `comparing`/`thenComparing`/`reversed`.
2. **What contract must `compare` satisfy?** Antisymmetry, transitivity, consistency (a total preorder); ideally consistent with `equals`.
3. **What happens if it is violated?** `TimSort` may throw `IllegalArgumentException`, `TreeMap`/`PriorityQueue` silently misbehave.
4. **Which sort does Java use and is it stable?** TimSort for objects (stable), dual-pivot quicksort for primitives (not stable, no comparator).
5. **Why not `return a - b`?** Integer overflow flips the sign; use `Integer.compare`.
6. **How do you sort by one key ascending and another descending?** `comparing(k1).thenComparing(k2, reverseOrder())`; `reversed()` at the end would flip both.
7. **How do you handle nulls?** `nullsFirst`/`nullsLast` around the comparator for null elements, or as the key comparator for null keys.
8. **Why does `comparing(p -> p.name).reversed()` not compile?** The lambda's parameter type is inferred before the target type is known; use a method reference or type the parameter.

## Related

### Prerequisites
- [[Lambdas & Functional Interfaces]] — `Comparator` as a functional interface, method references
- [[Generics & Wildcards]] — `Comparator<? super T>` in the signatures

### Builds on this
- [[TreeMap & Sorted Collections]] — where the comparator is consulted on every operation
- [[equals & hashCode Contract]] — consistency with `equals`
- [[Streams API]] — `sorted`, `max`, `min`, `Collectors.maxBy`
- [[Records]] — records do not implement `Comparable` automatically
- [[ArrayList, LinkedList & ArrayDeque]] — `List.sort` and TimSort
- [[Boxing, Integer Cache & Numeric Pitfalls]] — `a - b` overflow, `BigDecimal.compareTo`

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can write a three-key comparator with one key descending and nulls last without an IDE
- [ ] I can explain why `a - b` is wrong and what TimSort does with a bad comparator
- [ ] I can say which JDK sorts are stable and why it matters
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Do we have any comparators doing formatting or allocation per comparison in report endpoints?
- [ ] Which of our `@Order` values on filters were chosen deliberately, and which by accident?
