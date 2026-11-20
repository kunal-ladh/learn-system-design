---
title: Java 22
type: version
category: Java Language
java_version: 22
lts: false
released: "2024-03"
tags: [version, java]
aliases: [JDK 22, Java SE 22]
priority: low
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
related: ["[[Java 21]]", "[[Java 23]]", "[[Java 24]]", "[[Java 25]]", "[[Pattern Matching]]", "[[Streams API]]", "[[Structured Concurrency & Scoped Values]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[Java Release Timeline]]"]
summary: "Java 22 (March 2024, non-LTS) finalised the Foreign Function & Memory API (JEP 454) and unnamed variables and patterns `_` (JEP 456), let `java` run multi-file source programs (JEP 458), pinned regions in G1 to kill GCLocker stalls (JEP 423), and previewed stream gatherers (461), statements before super() (447), the Class-File API (457), string templates' doomed second round (459), and the second previews of structured concurrency, scoped values and implicit classes."
created: 2026-11-04
updated: 2026-11-04
---

# Java 22

> [!abstract] In one sentence
> Java 22 is the first post-21 release: `_` becomes a real unnamed variable, the FFM API replaces JNI as the supported way to call native code, and the stream pipeline gets its first extension point in ten years — `Stream.gather(...)` — as a preview.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `Stream` has had `map`, `filter`, `flatMap`, `takeWhile` for years, but no `window(3)` or `scan`. Why can you not write those yourself as *intermediate* operations without a new API — what does an intermediate op need that a `Collector` does not have?

## Headline

1. **Unnamed variables and patterns final** (JEP 456) — `_` for a variable, catch parameter, lambda parameter or pattern component you do not use: `case Credit(var acct, _)`, `catch (IOException _)`, `(k, _) -> k`. Reads as intent, and silences the "unused variable" noise. See [[Pattern Matching]].
2. **Foreign Function & Memory API final** (JEP 454) — `Linker`, `MemorySegment`, `Arena`, `SymbolLookup`: call C functions and manage off-heap memory without JNI glue code and with bounds-checked, lifetime-scoped segments. Libraries like ZSTD/LZ4 bindings and Netty's native transports are moving to it.
3. **Stream gatherers preview** (JEP 461) — `Stream.gather(Gatherer)` is to intermediate operations what `collect(Collector)` is to terminal ones; built-ins `Gatherers.windowFixed`, `windowSliding`, `fold`, `scan`, `mapConcurrent`. Final in [[Java 24]]. See [[Streams API]].

Also: region pinning for G1 (JEP 423); launch multi-file source-code programs (JEP 458, `java Main.java` now compiles sibling files on demand); statements before `super(...)` preview (JEP 447); Class-File API preview (JEP 457); string templates second preview (JEP 459, withdrawn in 23); implicitly declared classes and instance `main` second preview (JEP 463); scoped values and structured concurrency second previews (JEP 464, 462); Vector API seventh incubator (JEP 460).

## Language changes

**Unnamed variables and patterns** (`_`) are the only final language change. On 21 `_` is a compile error ("as of release 9, `_` is a keyword"), so the compiling block uses the 21 spelling and the snippet shows 22.

```java
import java.util.*;
import java.util.function.*;

record Txn(String id, long paise, String channel) {}

class Java22Unnamed {
    static long total(List<Txn> txns) {
        long sum = 0;
        for (Txn t : txns) {                       // 22: `for (Txn _ : txns)` if you only count
            if (t instanceof Txn(var id, var p, var channel)) sum += p;   // 22: Txn(_, var p, _)
        }
        return sum;
    }

    static int parseOrZero(String s) {
        try { return Integer.parseInt(s); }
        catch (NumberFormatException ignored) { return 0; }             // 22: catch (NumberFormatException _)
    }

    public static void main(String[] args) {
        Map<String, Long> byChannel = new HashMap<>();
        List.of(new Txn("1", 100, "upi"), new Txn("2", 50, "upi")).forEach(t ->
                byChannel.merge(t.channel(), t.paise(), Long::sum));
        BiFunction<String, Long, String> keyOnly = (k, v) -> k;          // 22: (k, _) -> k
        System.out.println(total(List.of(new Txn("3", 7, "card"))) + " " + parseOrZero("x") + " " + keyOnly.apply("a", 1L) + " " + byChannel);
    }
}
```

```java
// snippet — Java 22 forms (JEP 456), all final
for (Txn _ : txns) count++;
case Txn(_, var paise, _) -> paise;
catch (NumberFormatException _) { return 0; }
map.forEach((_, v) -> sink.accept(v));
int _ = compute();   // discard a result you must assign (e.g. in a try-with-resources header)

// snippet — JEP 447 statements before super(...) (preview in 22, final in 25 as "flexible constructor bodies", JEP 513)
class PositiveMoney extends Money {
    PositiveMoney(long paise) {
        if (paise <= 0) throw new IllegalArgumentException("paise");   // validate BEFORE the super call
        super(paise);
    }
}
```

## Library & API changes

- **FFM final** (`java.lang.foreign`): `Linker.nativeLinker().downcallHandle(...)`, `Arena.ofConfined()/ofShared()/ofAuto()/global()`, `MemorySegment.allocate`, `MemoryLayout`, `ValueLayout.JAVA_LONG`, `SymbolLookup.libraryLookup`. Restricted methods (`Linker.downcallHandle`, `SymbolLookup.libraryLookup`, `MemorySegment.reinterpret`) warn unless `--enable-native-access=ALL-UNNAMED` or the module name is given — JNI itself gets the same treatment in [[Java 24]] (JEP 472).
- **`Stream.gather(Gatherer)`** and `java.util.stream.Gatherers` (preview): see [[Java 24]] for compiling code.
- **`java.lang.classfile`** (preview, JEP 457): a JDK-maintained replacement for ASM, used by the JDK itself (lambda metafactory, `jlink`), ASM-independent so it is always current with the class-file version.
- **`java.io.Console`** switched to a JLine-based implementation by default (reverted to opt-in in 23: `-Djdk.console=jdk.internal.le`) — relevant only if you read passwords from a terminal.
- **Multi-file source launch** (JEP 458): `java src/Main.java` compiles `src/**` referenced classes on demand, honouring `--class-path` jars; handy for scripts and interview exercises, not for builds.

## JVM & GC changes

- **G1 region pinning** (JEP 423): JNI critical regions (`GetPrimitiveArrayCritical`) used to lock the whole GC out (the "GCLocker" — threads waiting for a GC stall until the critical section ends; `GCLocker Initiated GC` in logs). G1 now pins the *region* holding the array and collects everything else. If your logs on 17/21 show `GCLocker` pauses from a native compression library (zstd-jni in Kafka producers does use critical arrays), 22+ removes them.
- **Restricted native access**: `--enable-native-access` governs FFM; `--illegal-native-access=warn|deny|allow` arrives in 24.
- ZGC: generational mode improvements on the path to being default in [[Java 23]]. Shenandoah: generational work still experimental until 24/25.
- Class-file version 66.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 461 | Preview (1st) | Stream gatherers — custom intermediate operations |
| 447 | Preview (1st) | Statements before `super(...)` — later "flexible constructor bodies" |
| 457 | Preview (1st) | Class-File API — parse/generate/transform class files |
| 459 | Preview (2nd) | String templates — withdrawn in 23 |
| 462 | Preview (2nd) | Structured concurrency |
| 463 | Preview (2nd) | Implicitly declared classes and instance `main` |
| 464 | Preview (2nd) | Scoped values |
| 460 | Incubator (7th) | Vector API |

## Removed or deprecated

- **Removed**: nothing user-visible beyond cleanups; the `jdk.incubator.foreign` module is gone (FFM is in `java.base`).
- **Deprecated**: nothing new of note; the `sun.misc.Unsafe` memory-access deprecation lands next release (JEP 471 in 23).
- **String templates** — if you adopted `STR."..."` on 21/22 previews, delete it: the feature was pulled in 23 with no replacement yet.

## Migration notes

1. Non-LTS; six months of updates. Use it to *test* `_`, gatherers and FFM; ship 21 or wait for 25.
2. **`_` as an identifier** — any code with a variable literally named `_` has been a compile error since 9, so there is nothing to break; but Kotlin/Scala-habit code that used `__` or `ignored` can be cleaned up.
3. **FFM replaces hand-rolled JNI** — if you maintain a JNI binding (unlikely at Niyo), the migration is: `MethodHandle` per C function via `Linker`, `Arena` per call scope. Every FFM user needs `--enable-native-access` in the JVM args or a `Enable-Native-Access: ALL-UNNAMED` manifest attribute for the uber-jar.
4. **GCLocker**: drop any `-XX:+UseGCOverheadLimit`-style workarounds you added for native compression stalls.

## Interview questions on this version

**Q1. What is a gatherer and how does it differ from a collector?**
A `Gatherer<T, A, R>` describes an *intermediate* operation: an optional initializer for state, an integrator that receives each element and a downstream to push zero-or-more results into (and can signal short-circuit), an optional combiner for parallel use, and a finisher. A `Collector` is *terminal* — it only produces a single result at the end. Gatherers let you write `windowFixed`, `scan`, deduplicate-by-key, or rate-limiting steps without a hand-written `Spliterator`.

**Q2. Why is `_` better than an unused named variable?**
It tells the reader *and the compiler* the value is deliberately discarded; you can use `_` several times in one scope (named variables would clash); and in record patterns it keeps a deconstruction readable when you only need one component out of five.

**Q3. What does FFM give you over JNI?**
No C glue code or `javah` headers; memory with explicit, scoped lifetimes (`Arena`) and bounds checks; `MethodHandle`-based downcalls that the JIT can inline; and `jextract` to generate bindings from headers. JNI is now the thing being restricted (warnings in 24, JEP 472), FFM is the supported path.

**Q4. What was GCLocker and why did region pinning matter for Kafka producers?**
JNI critical sections give native code a raw pointer into a Java array, so the GC must not move it; the old G1 answer was to block *all* GC until the section ended, which stalled allocating threads. Native compression (zstd-jni, lz4-java in the Kafka producer path) uses critical arrays per batch, so under load you saw `GCLocker Initiated GC` pauses. With region pinning G1 just skips evacuating that region.

**Q5. Can you call `super()` after validation in 22?**
As a preview (JEP 447). Statements before `super(...)` may not reference `this` but can validate arguments, compute values to pass up, or throw. Final in 25 as flexible constructor bodies (JEP 513), which also allows initialising the subclass's own fields before the super call.

## Preview → final path of the headline feature

```mermaid
flowchart LR
    n1["14: foreign memory access<br/>incubator (JEP 370)"] --> n2["15, 16: incubators<br/>383, 393"]
    n2 --> n3["17: FFM merged<br/>incubator (JEP 412)"]
    n3 --> n4["18: 2nd incubator<br/>(JEP 419)"]
    n4 --> n5["19, 20, 21: previews<br/>424, 434, 442"]
    n5 --> n6["22: FFM final<br/>(JEP 454)"]
    n7["21: unnamed patterns<br/>preview (JEP 443)"] --> n8["22: final<br/>(JEP 456)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 22 — Preview → final path of the headline feature.excalidraw]]
> [[Java 22 — Preview → final path of the headline feature.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 21]] — pattern matching and the preview of `_`
### Builds on this
- [[Pattern Matching]] · [[Streams API]] · [[Structured Concurrency & Scoped Values]] · [[Garbage Collection — G1, ZGC, Shenandoah]]
### Next version
- [[Java 23]] — generational ZGC by default, Markdown Javadoc; gatherers go final in [[Java 24]]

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
- [ ] Do our GC logs on the Kafka producer side show `GCLocker Initiated GC`? That would be an argument for 22+ (or for 25) on those services.
- [ ] Which of our stream pipelines batch by hand (collect to list, then partition)? Those are `windowFixed` candidates on 24+.

Sources: https://openjdk.org/projects/jdk/22/ · https://openjdk.org/jeps/456 · https://openjdk.org/jeps/454 · https://openjdk.org/jeps/461 · https://openjdk.org/jeps/423
