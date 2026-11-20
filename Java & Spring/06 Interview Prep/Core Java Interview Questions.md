---
title: Core Java Interview Questions
type: guide
category: Interview
tags: [guide, interview]
aliases: [Java Q&A, Core Java interview prep, Java interview questions]
summary: "Sixty core Java questions an SDE-2 interviewer asks, grouped by area — language and OOP, equals/hashCode and strings, collections, generics and modern language features, concurrency, JVM memory and GC, and version knowledge — each with a 2–5 line answer and the vault note that carries the depth."
related: ["[[Spring Interview Questions]]", "[[Java & Spring Readiness Checklist]]", "[[HashMap Internals]]", "[[Java Memory Model]]", "[[Virtual Threads]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Core Java Interview Questions

> [!abstract] In one sentence
> Sixty questions, answered the way an interviewer wants — mechanism first, then the trap, then the version where it changed — ordered from language basics to JVM internals so a single pass is also a revision schedule.

**Map:** [[Interview Prep MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Cover the answers and say each in one breath. Keep a tally: any area with three misses is the note to read this week, not the question to memorise.

> [!tip] How to use this guide
> An interviewer rarely stops at the first answer. Each answer here ends where the follow-up begins; the linked note holds the follow-up. Practise saying the answer *and* the first follow-up.

```mermaid
flowchart LR
    l["Language & OOP"] --> e["equals, hashCode,<br/>strings, immutability"]
    e --> c["Collections"]
    c --> g["Generics & modern<br/>language features"]
    g --> t["Concurrency"]
    t --> j["JVM, memory, GC"]
    j --> v["Versions"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Core Java Interview Questions — Core Java Interview Questions.excalidraw]]
> [[Core Java Interview Questions — Core Java Interview Questions.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Language and OOP

1. **Why is Java "pass by value" when objects seem to be passed by reference?** Every argument is copied; for objects the copy is the reference, so the callee can mutate the object but cannot make the caller's variable point elsewhere. → [[Immutability in Java]]
2. **Overloading vs overriding resolution?** Overloads are chosen at compile time by the static types of the arguments; overrides are chosen at run time by the dynamic type of the receiver. Boxing and varargs are considered only after exact and widening matches. → [[Boxing, Integer Cache & Numeric Pitfalls]]
3. **What does `final` mean on a class, a method, a field and a local?** No subclass; no override; assign exactly once (and a safe-publication guarantee under the JMM for final fields); a local that lambdas may capture (effectively final suffices). → [[Immutability in Java]]
4. **Abstract class vs interface after Java 8?** Interfaces can carry default, static and (9+) private methods but no state or constructor; abstract classes carry state and constructor chains and allow single inheritance only. Prefer interfaces for contracts, abstract classes for shared state. → [[Interface Evolution — default, static & private methods]]
5. **What is the diamond problem with default methods?** A class inheriting the same default from two interfaces must override it and may call `A.super.m()`; a superclass method always wins over an interface default. → [[Interface Evolution — default, static & private methods]]
6. **Checked vs unchecked exceptions — when do you use which?** Checked for recoverable conditions the caller must handle (rare in service code); unchecked for programming errors and for failures the caller cannot fix. Wrap checked exceptions at module boundaries; never swallow. → [[Exceptions & Error Handling]]
7. **What does try-with-resources guarantee, and what are suppressed exceptions?** `close()` is called in reverse order even on exception; an exception from `close()` while another is propagating is attached via `addSuppressed` rather than replacing it. → [[Exceptions & Error Handling]]
8. **Why are enums the right way to implement a singleton or a strategy table?** Instances are created once by the JVM, are serialisation-safe and reflection-safe, can implement interfaces and carry per-constant behaviour; `EnumMap`/`EnumSet` are bitset-fast. → [[Enums]]
9. **What is a static nested class vs an inner class, and why does it matter for memory?** An inner class holds an implicit reference to its enclosing instance; a long-lived inner instance (listener, lambda capturing `this`) keeps the outer object alive. Prefer static nested. → [[Memory Leaks & Profiling]]
10. **What is the difference between `String`, `StringBuilder` and `StringBuffer`?** Immutable value; mutable builder for loops; synchronised builder almost never needed. The compiler turns `+` chains into `StringConcatFactory` invokedynamic since Java 9, so single-expression concatenation is fine. → [[String Internals & String Pool]]

## equals, hashCode, strings and immutability

11. **State the `equals`/`hashCode` contract.** Equal objects must have equal hash codes; unequal objects may collide. `equals` is reflexive, symmetric, transitive, consistent, false for null. Breaking it corrupts `HashMap`/`HashSet` silently. → [[equals & hashCode Contract]]
12. **Why must you not use a mutable field in `hashCode` for a map key?** Mutating the key after insertion changes its bucket; the entry becomes unreachable through `get` and the map leaks it. → [[equals & hashCode Contract]]
13. **`Comparable` vs `Comparator`, and what is "consistent with equals"?** `Comparable` is the natural order on the type; `Comparator` is an external order. `TreeMap`/`TreeSet` use compare, not `equals`, so a comparator that returns 0 for unequal objects merges them. → [[Comparable & Comparator]]
14. **Why is `String` immutable?** Safety for the string pool and hash-based keys, cached `hashCode`, thread-safety without locks, and security (class names, file paths). → [[String Internals & String Pool]]
15. **What does `String.intern()` do and when is `==` on strings true?** Returns the pooled instance; literals and compile-time constants are pooled, so `"a" == "a"` is true while `new String("a") == "a"` is false. Since Java 9 strings are compact (Latin-1 one byte per char). → [[String Internals & String Pool]]
16. **How do you make a class immutable?** `final` class, private final fields, no setters, defensive copies of mutable inputs and outputs, no `this` escape from the constructor; or a record with the same defensive copies in a compact constructor. → [[Immutability in Java]]
17. **What does a record give you and what does it not?** Final class, private final components, canonical constructor, accessors, `equals`/`hashCode`/`toString`; no inheritance, no mutable fields, no extra instance fields. Compact constructors validate. → [[Records]]
18. **`Integer a = 127, b = 127; a == b` vs 128?** True for 127 (the `Integer` cache covers −128…127), false for 128 — new objects. Always `equals` or unbox; also watch `Long` vs `Integer` `equals` returning false. → [[Boxing, Integer Cache & Numeric Pitfalls]]
19. **Why is `0.1 + 0.2 != 0.3` and what do you use for money?** Binary floating point cannot represent 0.1 exactly; use `BigDecimal` with an explicit scale and `RoundingMode`, or a `long` of minor units. → [[Boxing, Integer Cache & Numeric Pitfalls]]
20. **`LocalDateTime` vs `Instant` vs `ZonedDateTime` — which for a database timestamp?** `Instant` (UTC point in time) stored as `timestamptz`; `LocalDateTime` has no zone and silently shifts across servers; `ZonedDateTime` for user-facing times with rules. → [[Date and Time API]]

## Collections

21. **How does `HashMap` work internally?** Array of buckets indexed by `(h ^ (h >>> 16)) & (n − 1)`; collisions chain in a linked list that becomes a red-black tree at 8 entries (back to a list at 6); resize doubles at `size > capacity × 0.75` and splits each bucket into two. → [[HashMap Internals]]
22. **Why is `HashMap` not thread-safe and what happens if you share it?** Lost updates, and in Java 7 a resize race could create a cycle and an infinite loop; in Java 8+ it is "only" corruption. Use `ConcurrentHashMap`. → [[ConcurrentHashMap Internals]]
23. **How does `ConcurrentHashMap` achieve concurrency?** Per-bin locking (`synchronized` on the first node) and CAS for empty bins since Java 8, no global lock; `size()` is approximate via counter cells; `computeIfAbsent` is atomic per key but must not recursively touch the map. → [[ConcurrentHashMap Internals]]
24. **`ArrayList` vs `LinkedList` vs `ArrayDeque` — when does `LinkedList` win?** Almost never: `ArrayList` for indexed access and amortised O(1) append, `ArrayDeque` for both-ends O(1) with cache-friendly arrays; `LinkedList` only when you hold iterators and remove in the middle. → [[ArrayList, LinkedList & ArrayDeque]]
25. **What is fail-fast iteration?** `modCount` checked on each `next()`; structural modification outside the iterator throws `ConcurrentModificationException` on a best-effort basis. Remove through the iterator or use `removeIf`. → [[ArrayList, LinkedList & ArrayDeque]]
26. **`TreeMap` operations and when you want one?** O(log n) red-black tree with `floorKey`, `ceilingKey`, `headMap`, `tailMap`; use it for range queries and ordered iteration, otherwise `HashMap`. → [[TreeMap & Sorted Collections]]
27. **`List.of` vs `Arrays.asList` vs `Collections.unmodifiableList`?** Truly immutable, null-hostile; fixed-size view over the array (set allowed, add not); read-only *view* that still reflects changes to the backing list. → [[Immutability in Java]]
28. **What did sequenced collections (Java 21) add?** `SequencedCollection`/`SequencedMap` with `getFirst`, `getLast`, `addFirst`, `removeLast`, `reversed()` across `List`, `Deque`, `LinkedHashSet`, `LinkedHashMap`. → [[Java 21]]
29. **Which `Map` APIs do you reach for and why?** `getOrDefault`, `computeIfAbsent` (build multimaps), `merge` (counters), `putIfAbsent`, `entrySet()` iteration with `Map.Entry`; they replace the get-check-put pattern and are atomic in `ConcurrentHashMap`. → [[HashMap Internals]]
30. **`PriorityQueue` — ordering guarantees and complexity?** Binary heap: O(log n) offer/poll, O(1) peek, iteration is *not* sorted; comparator fixed at construction; not thread-safe (`PriorityBlockingQueue` is). → [[Comparable & Comparator]]

## Generics and modern language features

31. **What is type erasure and what does it prevent?** Generic types are compiled to their bounds; no `new T()`, no `T[]`, no `instanceof List<String>`, and overloads differing only in type arguments clash. → [[Generics & Wildcards]]
32. **PECS — explain `? extends` vs `? super`.** Producer Extends: read from `List<? extends Number>`; Consumer Super: write into `List<? super Integer>`. `List<Number>` is not a supertype of `List<Integer>` (invariance). → [[Generics & Wildcards]]
33. **What is a functional interface and how does a lambda get its type?** One abstract method (`@FunctionalInterface`); the lambda's type is inferred from the target type. Lambdas compile to `invokedynamic` + `LambdaMetafactory`, not inner classes. → [[Lambdas & Functional Interfaces]]
34. **Streams: lazy or eager, and what does a terminal operation do?** Intermediate operations build a pipeline; nothing runs until a terminal operation; short-circuiting (`findFirst`, `anyMatch`, `limit`) stops early. A stream is single-use. → [[Streams API]]
35. **When is `parallelStream` a mistake?** Small data, I/O-bound work, shared mutable state, or inside a servlet thread — it uses the common `ForkJoinPool` and a blocked task starves every other parallel stream in the JVM. → [[Streams API]]
36. **`Collectors.groupingBy` with a downstream — give an example.** `groupingBy(Txn::account, mapping(Txn::amount, summingLong(x -> x)))` builds a per-account sum in one pass; `toMap` needs a merge function for duplicate keys. → [[Collectors]]
37. **`Optional` — three misuses?** As a field or parameter, `get()` without `isPresent`, and `Optional.of(nullable)`. Use it as a return type and chain `map`/`orElseThrow`. → [[Optional]]
38. **Sealed interfaces plus pattern-matching switch — why together?** The compiler knows every permitted subtype, so a switch over a sealed type is exhaustive without `default` and adding a subtype breaks compilation where handling is missing. → [[Sealed Classes]]
39. **What are record patterns and unnamed patterns?** Deconstruct a record in `instanceof` or `switch` (`case Point(var x, var y)`), nested; `_` (Java 22) for components you ignore. → [[Pattern Matching]]
40. **Switch expression vs statement, and what does `yield` do?** Expressions return a value, must be exhaustive, use `->` with no fall-through; `yield` returns from a block case. Guards `case X x when cond`. → [[Switch Expressions & Patterns]]

## Concurrency

41. **What does the Java Memory Model guarantee without synchronisation?** Almost nothing: writes may be reordered or stay invisible to other threads. Happens-before comes from `synchronized`, `volatile`, thread start/join, `Lock`s, concurrent collections and `final` field freezes. → [[Java Memory Model]]
42. **`volatile` vs `synchronized` vs `AtomicInteger`?** Visibility and ordering only; mutual exclusion plus visibility; lock-free CAS read-modify-write. `volatile int i; i++` is still a race. → [[Locks & Atomics]]
43. **Why is double-checked locking broken without `volatile`?** The reference can be published before the constructor's writes are visible; `volatile` adds the required happens-before. Prefer a holder class or an enum. → [[Java Memory Model]]
44. **How does `ThreadPoolExecutor` decide between core threads, the queue and max threads?** Below core: new thread. At core: enqueue. Queue full: add threads up to max. Max and queue full: `RejectedExecutionHandler`. With an unbounded `LinkedBlockingQueue`, `max` is never reached. → [[Executors & Thread Pools]]
45. **Why not `Executors.newFixedThreadPool` in production?** Unbounded queue hides overload until memory runs out; no rejection policy; no naming. Build `ThreadPoolExecutor` with a bounded queue, a named factory and `CallerRunsPolicy` or a metric on rejections. → [[Executors & Thread Pools]]
46. **What is a virtual thread and what changes?** A JVM-managed thread parked and resumed by a continuation on a carrier thread; blocking I/O no longer costs a platform thread, so you stop pooling threads and start limiting concurrency with semaphores. Final in Java 21. → [[Virtual Threads]]
47. **What pins a virtual thread?** `synchronized` around blocking calls (fixed in Java 24, JEP 491) and native frames; pinned carriers reduce throughput. Use `ReentrantLock` on older JDKs. → [[Virtual Threads]]
48. **`CompletableFuture` — `thenApply` vs `thenCompose`, and which executor runs the callbacks?** `thenApply` maps a value; `thenCompose` flattens a future-returning function. Non-async callbacks run on whichever thread completed the stage; `*Async` variants use the common pool unless you pass an executor. → [[CompletableFuture]]
49. **What is structured concurrency?** `StructuredTaskScope` forks subtasks that must complete before the scope closes; cancellation and errors propagate as a unit. Still preview in Java 25–27. → [[Structured Concurrency & Scoped Values]]
50. **How do you detect and avoid deadlock?** Consistent lock ordering, `tryLock` with timeout, no calls out while holding a lock; detect with a thread dump (`jcmd Thread.print`) showing circular `waiting to lock`. → [[Locks & Atomics]]

## JVM, memory and GC

51. **Walk through class loading.** Bootstrap → platform → application loaders, parent delegation; loading, linking (verify, prepare, resolve), initialisation on first active use; two loaders make two distinct classes from the same bytes. → [[JVM Architecture & Class Loading]]
52. **Heap vs stack vs Metaspace — what lives where?** Objects on the heap; frames with locals and operand stacks per thread on the stack; class metadata in Metaspace (native memory, grows unless capped). → [[JVM Architecture & Class Loading]]
53. **How does the JIT work and why does warm-up matter?** Interpreter → C1 → C2 tiered compilation driven by invocation and back-edge counters; inlining and escape analysis need profiles, so the first minutes are slow. Lambda SnapStart and CDS/AOT reduce the cost. → [[JIT, Bytecode & the Interpreter]]
54. **G1 vs ZGC vs Shenandoah — one line each and the default?** G1 (default): region-based, generational, pause goal via `MaxGCPauseMillis`. ZGC: concurrent, sub-millisecond pauses, generational by default since 23. Shenandoah: concurrent, generational since 25. Pick G1 unless pauses matter more than throughput. → [[Garbage Collection — G1, ZGC, Shenandoah]]
55. **Which flags do you set in a container?** `-XX:MaxRAMPercentage` (not `-Xmx` against an unknown limit), `-XX:+UseContainerSupport` (default), `-XX:+ExitOnOutOfMemoryError`, GC logging, `-XX:+HeapDumpOnOutOfMemoryError` to a mounted volume. Leave room for Metaspace, threads and direct buffers below the pod limit. → [[JVM Flags & Tuning]]
56. **A service's RSS grows while the heap stays flat — where do you look?** Off-heap: Metaspace, thread stacks, direct `ByteBuffer`s (Netty, Kafka clients), native libraries, and the GC's own structures. `NativeMemoryTracking`, `jcmd VM.native_memory`. → [[Memory Leaks & Profiling]]
57. **How do you find a heap leak?** Heap dump on OOM, open in MAT or JFR, look at dominator tree and retained size; the usual suspects are static collections, caches without eviction, listeners and `ThreadLocal`s in pools. → [[Memory Leaks & Profiling]]
58. **What is an object header and what did compact headers change?** Mark word (hash, GC age, lock state) plus class pointer; 12 bytes with compressed class pointers, 8 with compact headers (final in Java 25, default in 27), which shrinks small objects noticeably. → [[Object Layout & Compact Headers]]

## Versions

59. **Why are you on Java 17 (or 21) and not 25?** LTS cadence; 21 brings virtual threads, sequenced collections, pattern matching for switch and record patterns; 25 adds compact headers, scoped values, module imports, and AOT caching — worth it when the framework stack certifies it (Boot 3.5/4 do). Say what you measured. → [[Java Release Timeline]]
60. **Name one thing from each of 8, 11, 17, 21, 25.** 8: lambdas and streams. 11: `HttpClient`, `var` in lambdas, string helpers. 17: sealed classes, pattern matching for `instanceof`, strong encapsulation. 21: virtual threads, record patterns, pattern-matching switch, generational ZGC. 25: compact object headers, scoped values, module import declarations, compact source files. → [[Java Release Timeline]]

## Related
### Prerequisites
- [[Java Release Timeline]]
- [[HashMap Internals]]
### Builds on this
- [[Spring Interview Questions]]
- [[Java & Spring Readiness Checklist]]
- [[Coding Exercises — Java & Spring]]
### Notes this guide draws on
- [[Immutability in Java]]
- [[equals & hashCode Contract]]
- [[String Internals & String Pool]]
- [[Records]]
- [[Sealed Classes]]
- [[Pattern Matching]]
- [[Generics & Wildcards]]
- [[Streams API]]
- [[Collectors]]
- [[Optional]]
- [[ConcurrentHashMap Internals]]
- [[Executors & Thread Pools]]
- [[Java Memory Model]]
- [[Virtual Threads]]
- [[CompletableFuture]]
- [[Locks & Atomics]]
- [[JVM Architecture & Class Loading]]
- [[Garbage Collection — G1, ZGC, Shenandoah]]
- [[JVM Flags & Tuning]]
- [[Memory Leaks & Profiling]]

## Personal understanding

> [!question] Explain it without the note
> Pick five questions at random, answer them aloud, then check. Write the ones you missed here with the date.

### Mastery checklist
- [ ] I can answer every language and collections question in one breath
- [ ] I can draw `HashMap` buckets, the thread-pool decision and the JMM happens-before edges from memory
- [ ] I can state the version in which each modern feature became final
- [ ] I can tell one JVM-in-a-container story with numbers
- [ ] I can name the `Map` APIs I keep forgetting without looking

## Open questions
- [ ] Which five of these did I miss on the first pass, and which notes did that point to?

Sources:
- https://openjdk.org/projects/jdk/21/
- https://openjdk.org/projects/jdk/25/
- https://openjdk.org/jeps/491
