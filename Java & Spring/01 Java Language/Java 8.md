---
title: Java 8
type: version
category: Java Language
java_version: 8
lts: true
released: "2014-03"
tags: [version, java]
aliases: [JDK 8, Java SE 8]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Lambdas & Functional Interfaces]]", "[[Streams API]]", "[[Optional]]", "[[Date and Time API]]", "[[Interface Evolution — default, static & private methods]]", "[[CompletableFuture]]", "[[Java 9]]", "[[Java Release Timeline]]"]
summary: "Java 8 (March 2014, LTS) is the release that made Java a functional-style language — lambdas, method references, the Streams API, Optional, default methods, java.time and CompletableFuture — and swapped PermGen for Metaspace; every later feature assumes you know this one."
created: 2026-11-04
updated: 2026-11-04
---

# Java 8

> [!abstract] In one sentence
> Java 8 added lambdas and the machinery that makes them useful — functional interfaces, default methods so old interfaces could grow, the Streams API, `Optional`, `java.time`, `CompletableFuture` — and replaced PermGen with Metaspace; it is the version every interviewer assumes you know cold.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `Collection` is an interface that existed since Java 1.2. Java 8 added `stream()` to it without breaking a single implementor. What language change made that possible, and what does it cost at call time?

## Headline

1. **Lambdas and functional interfaces** (JSR 335, JEP 126): `(a, b) -> a + b` compiles to an `invokedynamic` call site, not an anonymous inner class, so no extra `.class` files and the JVM can optimise the shape at runtime.
2. **Streams API** (JEP 107): declarative pipelines over collections with lazy intermediate operations and a terminal operation; parallel streams reuse the common `ForkJoinPool`.
3. **Default and static methods on interfaces**: how `Collection.stream()`, `Iterable.forEach()` and `Map.getOrDefault()` were added to interfaces that millions of classes already implement.

Supporting cast: `Optional`, `java.time` (JSR 310, JEP 150), `CompletableFuture`, `Nashorn`, Metaspace (JEP 122), `HashMap` bucket treeification (JEP 180), repeating annotations (JEP 120), type annotations (JEP 104), `Base64`, `StampedLock`, `LongAdder`, `Arrays.parallelSort` (JEP 103).

## Language changes

**Lambdas and method references.** A lambda is an instance of a *functional interface* — an interface with exactly one abstract method (`@FunctionalInterface` just makes the compiler enforce that). Method references (`String::length`, `this::handle`, `ArrayList::new`) are shorthand for lambdas that only delegate. Captured locals must be *effectively final*: the lambda copies the value, it does not share the variable, so the compiler forbids reassignment to avoid pretending otherwise.

**Default and static interface methods.** `default` gives an interface method a body; implementors inherit it unless they override. Diamond conflicts (`A` and `B` both default `m()`) must be resolved explicitly with `A.super.m()`. See [[Interface Evolution — default, static & private methods]].

**Type annotations and repeating annotations.** `@NonNull String` anywhere a type appears (JEP 104) and `@Schedule("a") @Schedule("b")` without a wrapper (JEP 120). Mostly matters for tooling (Checker Framework, Bean Validation on generics).

**Improved target typing** (JEP 101): `List<String> l = Collections.emptyList();` style inference now works through method arguments too, which is why `stream.collect(Collectors.toList())` needs no witness.

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

interface Greeter {
    String greet(String name);                       // the single abstract method
    default Greeter twice() { return n -> greet(greet(n)); }
    static Greeter polite() { return n -> "Dear " + n; }
}

class Java8Language {
    static long countLong(List<String> words, int min) {
        Predicate<String> longEnough = w -> w.length() >= min;   // captures min (effectively final)
        return words.stream().filter(longEnough).count();
    }

    public static void main(String[] args) {
        Greeter g = Greeter.polite().twice();
        System.out.println(g.greet("Kunal"));                     // Dear Dear Kunal
        Function<String, Integer> len = String::length;          // method reference
        Supplier<List<String>> fresh = ArrayList::new;            // constructor reference
        BiFunction<Integer, Integer, Integer> add = Integer::sum;
        System.out.println(len.apply("ledger") + add.apply(1, 2) + fresh.get().size());
        System.out.println(countLong(List.of("kafka", "sqs", "redis"), 5));
    }
}
```

## Library & API changes

| Area | What arrived | Why you care |
|---|---|---|
| `java.util.function` | `Function`, `Predicate`, `Supplier`, `Consumer`, `BiFunction`, `UnaryOperator`, primitive specialisations (`IntFunction`, `ToLongFunction` …) | The vocabulary every lambda is typed against; primitive variants avoid boxing in hot loops |
| `java.util.stream` | `Stream`, `IntStream`, `Collectors`, `Spliterator` | [[Streams API]], [[Collectors]] |
| `Optional` | `Optional<T>`, `OptionalInt` … | [[Optional]] — a return type, not a field type |
| `java.time` | `LocalDate`, `Instant`, `ZonedDateTime`, `Duration`, `DateTimeFormatter` | Immutable, thread-safe, replaces `Date`/`Calendar`; [[Date and Time API]] |
| `CompletableFuture` | Composable async futures (`thenCompose`, `thenCombine`, `exceptionally`, `allOf`) | [[CompletableFuture]]; the pre-virtual-thread way to fan out I/O |
| `Map` | `getOrDefault`, `computeIfAbsent`, `merge`, `putIfAbsent`, `forEach`, `replaceAll` | The methods you keep forgetting; `computeIfAbsent(k, k -> new ArrayList<>()).add(v)` replaces four lines |
| `Collection`/`Iterable` | `removeIf`, `forEach`, `spliterator`, `stream`, `parallelStream` | |
| `Comparator` | `comparing`, `thenComparing`, `reversed`, `nullsFirst` | [[Comparable & Comparator]] |
| `String` | `join`, `chars()`; `StringJoiner` | |
| Concurrency | `StampedLock`, `LongAdder`/`LongAccumulator`, `ConcurrentHashMap` rewrite with `compute*`, `ForkJoinPool.commonPool()` | [[ConcurrentHashMap Internals]], [[Locks & Atomics]] |
| `java.util.Base64` | Standard encoder/decoder | Kills `sun.misc.BASE64Encoder` |
| `Arrays.parallelSort` | Fork/join merge sort | |
| Nashorn | JavaScript engine (JEP 174) | Deprecated in 11, removed in 15 |

```java
import java.util.*;
import java.util.stream.*;

class Java8Api {
    record Txn(String account, long paise) {}   // records are Java 16; the Map/Stream usage below is pure Java 8

    static Map<String, Long> totalsByAccount(List<Txn> txns) {
        Map<String, Long> totals = new HashMap<>();
        for (Txn t : txns) totals.merge(t.account(), t.paise(), Long::sum);   // Java 8 Map.merge
        return totals;
    }

    static Map<String, List<Txn>> grouped(List<Txn> txns) {
        Map<String, List<Txn>> byAccount = new HashMap<>();
        for (Txn t : txns) byAccount.computeIfAbsent(t.account(), k -> new ArrayList<>()).add(t);
        return byAccount;
    }

    public static void main(String[] args) {
        List<Txn> txns = List.of(new Txn("A", 100), new Txn("B", 250), new Txn("A", 50));
        System.out.println(totalsByAccount(txns));                 // {A=150, B=250}
        System.out.println(grouped(txns).get("A").size());         // 2
        String csv = txns.stream().map(Txn::account).collect(Collectors.joining(","));
        System.out.println(csv);                                   // A,B,A
        Optional<Txn> biggest = txns.stream().max(Comparator.comparingLong(Txn::paise));
        System.out.println(biggest.map(Txn::account).orElse("none"));
    }
}
```

## JVM & GC changes

- **Metaspace replaces PermGen** (JEP 122). Class metadata moves from a fixed-size region of the Java heap to native memory that grows on demand; `-XX:MaxPermSize` is ignored and `java.lang.OutOfMemoryError: PermGen space` disappears — replaced, if you leak class loaders, by `Metaspace` OOMs and by native memory growth that Kubernetes sees before the JVM does. Interned strings had already moved to the heap in 7. See [[JVM Architecture & Class Loading]].
- **`invokedynamic` for lambdas**: `LambdaMetafactory` spins the implementation class at first call; the first invocation of each lambda site is slow (linkage), later ones are as fast as a direct call after inlining.
- **HashMap treeification** (JEP 180): a bucket with more than 8 entries (and table ≥ 64) becomes a red-black tree, so worst-case lookup falls from O(n) to O(log n) under hash collisions — a DoS fix as much as a performance one. See [[HashMap Internals]].
- **Parallel streams use `ForkJoinPool.commonPool()`** sized to cores − 1; a blocking call inside a parallel stream starves every other parallel stream in the JVM.
- Default GC remained **Parallel GC** on server-class machines (G1 became default only in [[Java 9]]). `-XX:+UseCompressedOops` already default.

## Previews & incubators

Java 8 predates the preview mechanism (introduced in JDK 12, JEP 12). Nothing to list.

| JEP | Status | What it is |
|---|---|---|
| — | — | No previews or incubators existed before JDK 12 |

## Removed or deprecated

- PermGen and `-XX:PermSize`/`-XX:MaxPermSize` (flags accepted with a warning, then ignored).
- `apt` tool removed (JEP 117) — use `javac` annotation processing.
- `Thread.stop(Throwable)` and friends further degraded; `Thread.destroy()` already gone.
- JDBC-ODBC bridge removed.
- Nothing you use in a Spring service was removed; the pain of 8 is what came later (9's modules), not 8 itself.

## Migration notes

Moving *to* Java 8 from 7 was easy — the pain today is moving *off* 8. If you inherit an 8 codebase:

1. Replace `MaxPermSize` flags; set `-XX:MaxMetaspaceSize` only if you want a hard cap (default is unbounded, which Kubernetes memory limits turn into an OOMKill rather than an `OutOfMemoryError`).
2. Code that reflects into `sun.misc.*` or `com.sun.*` works on 8 and starts warning on 9–16, failing on 17 ([[Java 17]]).
3. `Date`/`Calendar`/`SimpleDateFormat` keep working but `SimpleDateFormat` is not thread-safe — a classic bug in shared `static` formatters that `DateTimeFormatter` fixes.
4. Anonymous inner classes still compile; converting them to lambdas changes the meaning of `this` (lambda `this` is the enclosing instance).
5. Oracle's free public updates for 8 ended for commercial use in January 2019; use Temurin, Corretto or similar.

## Interview questions on this version

**Q1. How is a lambda compiled? Is it an anonymous inner class?**
No. `javac` emits a private synthetic method holding the body and an `invokedynamic` instruction whose bootstrap is `LambdaMetafactory`. At first execution the JVM spins a small class implementing the functional interface and links the call site to it; there is no `Outer$1.class` and no capture of `this` unless the body uses it. Non-capturing lambdas are effectively singletons.

**Q2. Why must captured variables be effectively final?**
The lambda receives a *copy* of the value (it may run on another thread after the frame is gone). Allowing reassignment would create the illusion of shared mutable state that is not actually shared. If you need mutation, use an `AtomicInteger` or a one-element array — and ask whether a reduction would be cleaner.

**Q3. What problem do default methods solve, and what is the diamond rule?**
Interface evolution: adding `stream()` to `Collection` would have broken every implementation. Rules: class wins over interface; the more specific interface wins; if two unrelated interfaces both provide the method, the class must override and may delegate with `Iface.super.m()`.

**Q4. What did Metaspace change versus PermGen?**
Class metadata moved from a fixed-size heap region (tuned with `MaxPermSize`, overflow = `OutOfMemoryError: PermGen`) to native memory that grows on demand and is reclaimed per class loader. You no longer size it up front, but class-loader leaks now grow native memory, which container limits catch.

**Q5. When does a parallel stream hurt?**
When the work per element is small (fork/join overhead dominates), when the source splits badly (`LinkedList`, `Iterator`-backed streams), when the pipeline is stateful (`sorted`, `distinct`, `limit`) or when the lambdas block on I/O — every parallel stream shares the common pool, so one blocked pipeline slows the whole JVM. Prefer explicit executors for I/O fan-out ([[Executors & Thread Pools]], [[Virtual Threads]]).

## The road to lambdas

```mermaid
flowchart LR
    n1["Java 5: generics,<br/>anonymous classes"] --> n2["2009: Project Lambda<br/>starts"]
    n2 --> n3["JSR 335 / JEP 126<br/>lambda + method refs"]
    n3 --> n4["Default methods<br/>(interface evolution)"]
    n4 --> n5["JEP 107<br/>Streams API"]
    n5 --> n6["Java 8 GA<br/>March 2014"]
    n6 --> n7["Java 9: private<br/>interface methods"]
    n6 --> n8["Java 11: var in<br/>lambda params"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 8 — The road to lambdas.excalidraw]]
> [[Java 8 — The road to lambdas.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java Release Timeline]] — where 8 sits and why it refused to die
### Builds on this
- [[Lambdas & Functional Interfaces]] · [[Streams API]] · [[Collectors]] · [[Optional]]
- [[Date and Time API]] · [[Interface Evolution — default, static & private methods]]
- [[CompletableFuture]] · [[HashMap Internals]] · [[JVM Architecture & Class Loading]]
### Next version
- [[Java 9]] — modules, `List.of`, private interface methods, G1 default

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
- [ ] Which of our services still run on 8, and what stops the upgrade — a library, a `sun.misc` reflection hack, or just inertia?
- [ ] Have I ever measured a parallel stream against a plain loop on our data sizes?

Sources: https://openjdk.org/projects/jdk8/ · https://openjdk.org/jeps/126 · https://openjdk.org/jeps/107 · https://openjdk.org/jeps/122 · https://openjdk.org/jeps/180
