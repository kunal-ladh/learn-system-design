---
title: Java 23
type: version
category: Java Language
java_version: 23
lts: false
released: "2024-09"
tags: [version, java]
aliases: [JDK 23, Java SE 23]
priority: low
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
related: ["[[Java 22]]", "[[Java 24]]", "[[Java 21]]", "[[Java 25]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[Pattern Matching]]", "[[Modules (JPMS)]]", "[[Streams API]]", "[[Java Release Timeline]]"]
summary: "Java 23 (September 2024, non-LTS) made generational ZGC the default ZGC mode (JEP 474), added Markdown `///` doc comments (JEP 467), deprecated sun.misc.Unsafe's memory-access methods for removal (JEP 471), withdrew string templates, and previewed primitive types in patterns (455), module import declarations (476), flexible constructor bodies (482), plus the next rounds of gatherers, the Class-File API, scoped values, structured concurrency and implicit classes."
created: 2026-11-04
updated: 2026-11-04
---

# Java 23

> [!abstract] In one sentence
> Java 23 is a consolidation release: `-XX:+UseZGC` now means generational, Javadoc can be written in Markdown, `Unsafe`'s memory tricks are formally on notice, and string templates vanished — while the language previews (`import module`, primitive patterns, flexible constructors) are the ones that go final in 25.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `switch (status) { case 200 -> ...; case int i when i >= 500 -> ... }` — why could you not write `case int i` on 21, and what does a primitive type pattern have to guarantee about *exactness* that a reference pattern never worried about?

## Headline

1. **ZGC generational by default** (JEP 474) — `-XX:+UseZGC` selects the generational collector from [[Java 21]]; `-XX:-ZGenerational` gets the old mode, which is deprecated and removed in [[Java 24]]. See [[Garbage Collection — G1, ZGC, Shenandoah]].
2. **Markdown documentation comments** (JEP 467) — `/// ` line comments with CommonMark instead of `/** */` HTML; `[Foo#bar]` link syntax; tables; fenced code blocks instead of `<pre>{@code}`.
3. **Deprecate `sun.misc.Unsafe` memory-access methods for removal** (JEP 471) — `allocateMemory`, `putInt`, `getObject`, `compareAndSwap*` and the rest; replacements are `VarHandle` (9) and the FFM API ([[Java 22]]). Warnings start in [[Java 24]] (JEP 498). Netty, Kafka clients, Hazelcast, Lucene, old Kryo and Guava used these.

Also: primitive types in patterns, `instanceof` and `switch` first preview (JEP 455); module import declarations first preview (JEP 476); flexible constructor bodies second preview (JEP 482, renamed from "statements before super"); implicitly declared classes third preview (JEP 477); stream gatherers (473), Class-File API (466), structured concurrency (480), scoped values (481) in their next previews; Vector API eighth incubator (469). **String templates (JEP 430/459) were withdrawn** — not in 23, no replacement scheduled.

## Language changes

Nothing final. The previews worth knowing because they shape 25 code:

```java
// snippet — JEP 476 module import declarations (preview 23, final 25 as JEP 511)
import module java.base;          // every exported package of java.base: util, io, time, concurrent...
import module java.sql;
// Ambiguities (java.util.Date vs java.sql.Date) must be resolved with a single-type import.

// snippet — JEP 455 primitive types in patterns (preview 23; still 5th preview in 27)
Object o = 42;
if (o instanceof int i) ...                // unboxing + exactness check
String s = switch (httpStatus) {
    case 200 -> "ok";
    case int i when i >= 500 -> "server error";
    case int i -> "other " + i;            // exhaustive: int i covers everything
};
long big = 1L << 40;
if (big instanceof int i) ...              // false: not exactly representable as int

// snippet — JEP 482 flexible constructor bodies (2nd preview 23, final 25 as JEP 513)
class Audited extends Base {
    private final String who;
    Audited(String who, long v) {
        this.who = Objects.requireNonNull(who);   // own field initialised BEFORE super()
        super(v);
    }
}
```

The compiling block shows the 21-compatible shape of a mixed primitive/reference `switch` for comparison — note the boxing dance you do without JEP 455.

```java
import java.util.*;

class Java23PreviewContrast {
    // On 21 you switch on the boxed value with type patterns; `case int i` does not exist yet.
    static String classify(Object status) {
        return switch (status) {
            case Integer i when i == 200 -> "ok";
            case Integer i when i >= 500 -> "server error";
            case Integer i -> "other " + i;
            case Long l -> "long " + l;
            default -> "not a number";
        };
    }

    public static void main(String[] args) {
        System.out.println(classify(200) + " | " + classify(503) + " | " + classify(1L << 40) + " | " + classify("x"));
    }
}
```

## Library & API changes

- **`java.lang.classfile`** second preview (JEP 466) — Spring's own class-reading (`ClassReader` via ASM in `spring-core`) is one of the obvious future users.
- **Gatherers** second preview (JEP 473): unchanged API, `Gatherers.mapConcurrent` semantics tightened. Final in [[Java 24]].
- **`StructuredTaskScope`** third preview (JEP 480), `ScopedValue` third preview (JEP 481) — `ScopedValue.where(...).run()` API stable; `callWhere`/`runWhere` convenience added (and removed again in 25).
- **Javadoc**: `///` comments, `javadoc --snippet-path` continues; `jdk.javadoc` understands Markdown tables and headings.
- **`Unsafe`** deprecations are compile-time (`@Deprecated(forRemoval = true)`) — check your dependency tree with `jdeps --jdk-internals` or just run on 24 and read the warnings.
- Small: `Thread.suspend/resume` and `ThreadGroup.suspend/resume/stop` **removed** (they threw since 20); `Runtime.exec(String)` warnings; `java.io.Console` JLine mode back to opt-in.

## JVM & GC changes

- **ZGC default = generational** (JEP 474). Tuning: `-XX:+UseZGC`, optionally `-XX:ZCollectionInterval`, `-XX:SoftMaxHeapSize`; `-XX:ZGenerational` is now a no-op warning. Expect lower RSS than non-gen ZGC on allocation-heavy services but still no compressed oops.
- **`-XX:+UseCompactObjectHeaders`** is *not* here yet (24 experimental, JEP 450).
- Class-file version 67; `--enable-preview` class files from 22 are rejected as always.
- No G1 or Parallel tuning change worth a flag; the G1 throughput work lands in 24 (late barrier expansion) and 26.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 455 | Preview (1st) | Primitive types in patterns, `instanceof` and `switch` |
| 476 | Preview (1st) | Module import declarations `import module M;` |
| 482 | Preview (2nd) | Flexible constructor bodies (fields before `super()`) |
| 477 | Preview (3rd) | Implicitly declared classes and instance `main` |
| 473 | Preview (2nd) | Stream gatherers |
| 466 | Preview (2nd) | Class-File API |
| 480 | Preview (3rd) | Structured concurrency |
| 481 | Preview (3rd) | Scoped values |
| 469 | Incubator (8th) | Vector API |

## Removed or deprecated

- **Withdrawn**: string templates — the `STR` processor and `\{}` syntax are gone; code compiled with the 21/22 preview will not compile on 23.
- **Deprecated for removal**: `sun.misc.Unsafe` memory-access methods (JEP 471) — ~79 methods; `allocateInstance`, `defineClass` and `throwException` are *not* in scope.
- **Removed**: `Thread.suspend/resume`, `ThreadGroup.suspend/resume/stop`; the non-generational ZGC mode is deprecated (removed in 24).
- `-XX:+UseZGC -XX:-ZGenerational` prints a deprecation warning.

## Migration notes

1. Non-LTS — treat as a preview of 25. Update any service that pinned `-XX:+ZGenerational` explicitly: harmless now (no-op), an *error* on 24+ where the flag is obsolete.
2. If you adopted string templates in an experiment, delete it before 23.
3. Run your test suite on 23 with `-Xlint:deprecation`; libraries using `Unsafe` memory access appear now, so you know what to upgrade before 24's runtime warnings and the eventual removal. Kafka clients ≥ 3.7 and Netty ≥ 4.1.100 are fine (they fall back to `VarHandle`/FFM paths).
4. Javadoc in Markdown is a per-comment choice — `///` and `/** */` coexist in one file, so migrate file by file, if at all.

## Interview questions on this version

**Q1. What does "ZGC generational by default" change for a service that already used ZGC on 21?**
Nothing in flags (`-XX:+UseZGC` still works) but the collector underneath now has a young generation: lower CPU spent on concurrent marking, far fewer allocation stalls under burst, typically lower heap requirement. If you had `-XX:+ZGenerational` it is now a no-op; if you had `-XX:-ZGenerational` you are on a deprecated mode that disappears in 24.

**Q2. Why deprecate `Unsafe` memory access now when it was "unsupported" for 15 years?**
Because supported replacements finally exist for every use: `VarHandle` for fences and atomic field access (9), FFM for off-heap memory (22). Until then removing it would have broken the ecosystem. JEP 471 is a three-phase plan: deprecate (23), warn at runtime (24, JEP 498), throw, then remove.

**Q3. What is the exactness rule for primitive patterns?**
`case int i` against a `long` matches only if the value converts to `int` *without loss* — the same rule that makes `(int) 1L << 40` lossy. So primitive patterns are safe narrowing: they never silently truncate, which lets `switch` on a `long` be exhaustive with `case int i` + `case long l`.

**Q4. Why were string templates withdrawn?**
The design tied template processing to a processor object (`STR`, `FMT`) with a method-call-like syntax many found surprising; the Amber team wanted to reconsider the separation of the *template* (a first-class value) from its *processing* and to decouple from the `\{}` escape. They chose to remove the preview rather than freeze a design they were not sure of.

**Q5. What does `import module java.base;` buy you?**
Every package exported by `java.base` (and transitively required modules) in one line — `java.util`, `java.io`, `java.time`, `java.util.concurrent`, `java.util.function`, `java.util.stream`, `java.nio.file`. Made for scripts and the implicit-class `main` programs; in a Boot service, your IDE manages imports and you should keep single-type imports for readability and to avoid `Date`-style ambiguities.

## Preview → final path of the headline feature

```mermaid
flowchart LR
    n1["11: ZGC experimental<br/>(JEP 333)"] --> n2["15: ZGC production<br/>(JEP 377)"]
    n2 --> n3["21: generational ZGC<br/>opt-in (JEP 439)"]
    n3 --> n4["23: generational by<br/>default (JEP 474)"]
    n4 --> n5["24: non-generational<br/>removed (JEP 490)"]
    n6["23: import module<br/>preview (JEP 476)"] --> n7["24: 2nd preview<br/>(JEP 494)"]
    n7 --> n8["25 LTS: final<br/>(JEP 511)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 23 — Preview → final path of the headline feature.excalidraw]]
> [[Java 23 — Preview → final path of the headline feature.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 22]] — FFM final, the `Unsafe` replacement; [[Java 21]] — generational ZGC opt-in
### Builds on this
- [[Garbage Collection — G1, ZGC, Shenandoah]] · [[Pattern Matching]] · [[Modules (JPMS)]] · [[Streams API]]
### Next version
- [[Java 24]] — gatherers and Class-File API final, Security Manager disabled; then [[Java 25]] LTS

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
- [ ] `jdeps --jdk-internals` on our fat jars: which dependencies still touch `sun.misc.Unsafe`?
- [ ] Do any of our Helm charts pass `-XX:+ZGenerational` or `-XX:-ZGenerational`? They need cleanup before 24+.

Sources: https://openjdk.org/projects/jdk/23/ · https://openjdk.org/jeps/474 · https://openjdk.org/jeps/467 · https://openjdk.org/jeps/471 · https://openjdk.org/jeps/455 · https://openjdk.org/jeps/476
