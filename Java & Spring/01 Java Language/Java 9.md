---
title: Java 9
type: version
category: Java Language
java_version: 9
lts: false
released: "2017-09"
tags: [version, java]
aliases: [JDK 9, Project Jigsaw release]
priority: medium
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Modules (JPMS)]]", "[[Interface Evolution — default, static & private methods]]", "[[Immutability in Java]]", "[[Java 8]]", "[[Java 10]]", "[[Java 11]]", "[[Java Release Timeline]]"]
summary: "Java 9 (September 2017) shipped the module system (JEP 261) and started encapsulating JDK internals, plus jshell, List.of/Set.of/Map.of, private interface methods, the Flow API, G1 as default GC and compact strings; it is the release that made the 8-to-11 jump painful."
created: 2026-11-04
updated: 2026-11-04
---

# Java 9

> [!abstract] In one sentence
> Java 9 split the JDK into modules and began locking away `sun.*` internals, while quietly shipping the things you actually use every day — `List.of`, private interface methods, `Optional.ifPresentOrElse`, `Stream.takeWhile`, G1 as the default collector and compact strings.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `List.of("a", "b")` returns an immutable list. Guess what `List.of("a", null)` does and why the designers chose that behaviour.

## Headline

1. **Java Platform Module System** (JEP 261, Project Jigsaw): `module-info.java`, `requires`/`exports`, strong encapsulation of JDK internals (JEP 260) with `--illegal-access=permit` as the default escape hatch. Delivered the modular JDK (JEP 200), `jlink` (JEP 282) and modular runtime images (JEP 220) — `rt.jar` and `tools.jar` are gone.
2. **Six-month cadence begins** after 9: 9 was the last "big bang" release (three years after 8) and the first to use the new version-string scheme (JEP 223).
3. **G1 becomes the default garbage collector** (JEP 248) on server-class machines, replacing Parallel GC; CMS is deprecated (JEP 291).

## Language changes

Small, under the JEP 213 "Milling Project Coin" umbrella:

- **Private interface methods** — share code between default methods without leaking it into the API ([[Interface Evolution — default, static & private methods]]).
- **Effectively-final variables in try-with-resources**: `try (reader)` instead of `try (Reader r = reader)`.
- **Diamond with anonymous inner classes** where the inferred type is denotable.
- `_` is no longer a legal identifier (reserved — it returns as the unnamed variable in [[Java 22]]).
- `@SafeVarargs` allowed on private instance methods.

```java
import java.util.*;

interface Retry {
    int attempts();
    default long backoffMillis(int attempt) { return base() * (1L << attempt); }   // uses the private helper
    default long maxBackoffMillis() { return backoffMillis(attempts() - 1); }
    private long base() { return 100; }                                             // Java 9: private interface method
}

class Java9Language {
    public static void main(String[] args) throws Exception {
        Retry r = () -> 4;
        System.out.println(r.maxBackoffMillis());                 // 800
        var reader = new java.io.StringReader("x");
        try (reader) { System.out.println((char) reader.read()); } // Java 9: effectively-final resource
    }
}
```

## Library & API changes

- **Collection factories** (JEP 269): `List.of`, `Set.of`, `Map.of`, `Map.ofEntries`, `Map.entry`. Immutable, null-hostile (`NullPointerException` on a null element), `Set.of`/`Map.of` reject duplicate keys with `IllegalArgumentException`, and iteration order of `Set.of`/`Map.of` is deliberately randomised per JVM run so nobody depends on it. See [[Immutability in Java]].
- **Stream additions**: `takeWhile`, `dropWhile`, `ofNullable`, `iterate(seed, hasNext, next)`; `Collectors.filtering`, `Collectors.flatMapping`.
- **Optional additions**: `ifPresentOrElse`, `or`, `stream()` — the last one lets you `flatMap(Optional::stream)` to drop empties.
- **Flow API** (JEP 266): `java.util.concurrent.Flow` — the Reactive Streams interfaces (`Publisher`, `Subscriber`, `Subscription`, `Processor`) with no implementation beyond `SubmissionPublisher`. Project Reactor and the JDK 11 HTTP client build on it. `CompletableFuture` gained `orTimeout`, `completeOnTimeout`, `delayedExecutor`, `copy`.
- **Process API** (JEP 102): `ProcessHandle` for PIDs, parents, `onExit()`.
- **Stack-Walking API** (JEP 259): `StackWalker` — lazy, filterable, cheaper than `Thread.getStackTrace()`.
- **`VarHandle`** (JEP 193): typed, safe replacement for `sun.misc.Unsafe` field access with explicit memory ordering (`getAcquire`, `compareAndSet`) — the primitive under [[Locks & Atomics]].
- **Multi-release JARs** (JEP 238): `META-INF/versions/11/` overrides per JDK version — how libraries ship Java-9+ code while staying runnable on 8.
- `InputStream.transferTo`, `Objects.requireNonNullElse`, `Arrays.mismatch`, `Enumeration.asIterator`, `Matcher.results()`.
- **Enhanced `@Deprecated`** (JEP 277): `since` and `forRemoval` attributes; `jdeprscan` tool.
- **jshell** (JEP 222): the REPL — the fastest way to check what `Map.of("a",1).get("b")` returns before you write the note.

```java
import java.util.*;
import java.util.stream.*;

class Java9Api {
    public static void main(String[] args) {
        List<Integer> lags = List.of(0, 0, 3, 120, 5, 0);
        System.out.println(lags.stream().takeWhile(l -> l < 100).toList());   // [0, 0, 3]  (toList is 16)
        System.out.println(lags.stream().dropWhile(l -> l < 100).toList());   // [120, 5, 0]
        Map<String, Integer> partitions = Map.of("orders", 12, "payments", 6);
        Optional.ofNullable(partitions.get("refunds"))
                .ifPresentOrElse(n -> System.out.println(n), () -> System.out.println("no topic"));
        System.out.println(Stream.of(Optional.of(1), Optional.<Integer>empty(), Optional.of(3))
                .flatMap(Optional::stream).mapToInt(Integer::intValue).sum());  // 4
        try { List.of("a", null); } catch (NullPointerException e) { System.out.println("List.of rejects null"); }
    }
}
```

## JVM & GC changes

- **G1 default** (JEP 248); **CMS deprecated** (JEP 291) and the GC combinations deprecated in 8 removed (JEP 214).
- **Compact strings** (JEP 254): `String` stores Latin-1 text as one byte per char instead of two (`byte[]` + `coder` field). Typical heaps shrink 10–20% with no code change. See [[String Internals & String Pool]].
- **Indified string concatenation** (JEP 280): `"a" + b` compiles to `invokedynamic` (`StringConcatFactory`) instead of a `StringBuilder` chain, so the JDK can pick a better strategy without recompiling your code.
- **Unified JVM logging** (JEP 158) and unified GC logging (JEP 271): `-Xlog:gc*` replaces `-XX:+PrintGCDetails` and friends — every GC-tuning blog post written for 8 needs translating.
- **Ahead-of-time compilation** (JEP 295, experimental, `jaotc`) — removed again in [[Java 17]].
- `--illegal-access=permit` default: reflective access to `java.*` internals works with a one-time warning; `--add-opens` is the proper fix. See [[Modules (JPMS)]].
- CDS can now archive interned strings (JEP 250); `-XX:+UseStringDeduplication` for G1 continues from 8u20.

## Previews & incubators

Preview features as a formal mechanism arrive with JDK 12 (JEP 12). Java 9 introduced the *incubator module* concept (JEP 11) with one occupant:

| JEP | Status | What it is |
|---|---|---|
| 110 | Incubator (`jdk.incubator.httpclient`) | HTTP/2 client — became the standard `java.net.http` in [[Java 11]] (JEP 321) |
| 295 | Experimental | AOT compilation with `jaotc`, removed in 17 |

## Removed or deprecated

- `rt.jar`, `tools.jar`, the `jre/` directory layout, `-Xbootclasspath` (replaced by `--patch-module`), endorsed-standards and extension mechanisms.
- `hprof` agent (JEP 240) and `jhat` (JEP 241) removed — use JFR/`jcmd` and Eclipse MAT.
- Launch-time JRE version selection (`-version:`) removed (JEP 231).
- Deprecated for removal: Applet API (JEP 289), CMS (JEP 291), `Object.finalize()` marked `@Deprecated` (removal path finishes much later, [[Java 18]]).
- `java.se.ee` aggregate (JAXB, JAX-WS, `javax.annotation`, `javax.activation`) **not resolved by default** — the first warning shot before removal in [[Java 11]] (JEP 320).

## Migration notes

The 8 → 9+ jump is the one that hurts, and almost everything on this list is really a 9 problem that people met when they skipped straight to 11:

1. **Internal API access**: libraries that reflect into `sun.misc.Unsafe` fields or `java.lang` internals (old Lombok, Mockito, Hibernate, Guice, Netty) need versions that use `VarHandle`/`MethodHandle` or you add `--add-opens java.base/java.lang=ALL-UNNAMED`.
2. **Version string**: `System.getProperty("java.version")` is `"9"` not `"1.9"`; code that parses `1.x` breaks. Use `Runtime.version()`.
3. **JAXB/JAX-WS missing**: add `jakarta.xml.bind` as a dependency.
4. **Classpath still works** — you do not have to write `module-info.java`; the unnamed module reads every named module. Most Spring Boot services never do.
5. **GC flags**: `-XX:+UseConcMarkSweepGC` still runs (deprecated); `-XX:+PrintGCDetails` is replaced by `-Xlog:gc*`.
6. `Set.of`/`Map.of` iteration order changes between runs — tests that depended on `HashSet` order were already wrong, now they fail visibly.

## Interview questions on this version

**Q1. What is the module system, and does my Spring Boot app need `module-info.java`?**
JPMS adds a layer above packages: a module declares what it `requires` and `exports`, and the JVM enforces readability and accessibility at run time. Classpath code lives in the *unnamed module*, which reads all named modules, so a Boot fat jar needs no descriptor. You feel modules only through encapsulation — `--add-opens` for frameworks that reflect into `java.base`.

**Q2. Why does `List.of` reject `null` and why is `Set.of` order random?**
The factories are designed as value-based, compact, immutable collections. Nulls were excluded so `contains(null)` can throw and so implementations can use sentinel-free layouts; the per-run `SALT` in `Set.of`/`Map.of` iteration order stops code from depending on an order that was never specified.

**Q3. How did Java 9 make strings smaller without changing `String`'s API?**
Compact strings: `char[] value` became `byte[] value` plus a `coder` (LATIN1 or UTF16). Latin-1 strings use one byte per character; everything else uses two. `length()`, `charAt()` branch on the coder. Heap shrinks and GC runs less often, which is the real win.

**Q4. What is the difference between a default method and a private interface method?**
A default method is public API inherited by every implementor; a private method is implementation detail only other methods in that interface can call. Private methods let two default methods share code without exposing a third public method.

**Q5. What is the Flow API and who implements it?**
`java.util.concurrent.Flow` holds the four Reactive Streams interfaces so libraries can interoperate without a shared dependency. The JDK gives only `SubmissionPublisher`; Reactor, RxJava and the JDK 11 `HttpClient` body publishers/subscribers implement them.

## The road to modules

```mermaid
flowchart LR
    n1["2008: Project Jigsaw<br/>announced for JDK 7"] --> n2["Deferred to JDK 8,<br/>then JDK 9"]
    n2 --> n3["JEP 200 Modular JDK<br/>JEP 201 modular source"]
    n3 --> n4["JEP 260 encapsulate<br/>internals (permit)"]
    n4 --> n5["JEP 261 Module System<br/>Java 9 GA 2017-09"]
    n5 --> n6["Java 16: deny by<br/>default (JEP 396)"]
    n6 --> n7["Java 17: flag removed<br/>(JEP 403)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 9 — The road to modules.excalidraw]]
> [[Java 9 — The road to modules.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 8]] — lambdas and default methods that 9 refines
### Builds on this
- [[Modules (JPMS)]] · [[Interface Evolution — default, static & private methods]] · [[Immutability in Java]]
- [[String Internals & String Pool]] · [[Garbage Collection — G1, ZGC, Shenandoah]] · [[Locks & Atomics]]
### Next version
- [[Java 10]] — `var`, `List.copyOf`, Application CDS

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
- [ ] Which `--add-opens` flags do our Dockerfiles carry, and does any of them still need to be there after the Boot 3 upgrade?
- [ ] Did the G1 default change our pause profile when we moved off 8, or were we already setting the collector explicitly?

Sources: https://openjdk.org/projects/jdk9/ · https://openjdk.org/jeps/261 · https://openjdk.org/jeps/269 · https://openjdk.org/jeps/248 · https://openjdk.org/jeps/254
