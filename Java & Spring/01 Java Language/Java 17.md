---
title: Java 17
type: version
category: Java Language
java_version: 17
lts: true
released: "2021-09"
tags: [version, java]
aliases: [JDK 17, Java SE 17]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Sealed Classes]]", "[[Records]]", "[[Pattern Matching]]", "[[Switch Expressions & Patterns]]", "[[Modules (JPMS)]]", "[[Java 16]]", "[[Java 21]]", "[[Java 11]]", "[[Java Release Timeline]]", "[[Spring Boot 2 to 3 Migration]]"]
summary: "Java 17 (September 2021, LTS) finalised sealed classes (JEP 409), previewed pattern matching for switch (JEP 406), restored always-strict floating point, added the RandomGenerator API and HexFormat, removed --illegal-access entirely (JEP 403), deprecated the Security Manager and dropped the experimental AOT/Graal JIT — it is the baseline for Spring Boot 3 and Spring Framework 6/7."
created: 2026-11-04
updated: 2026-11-04
---

# Java 17

> [!abstract] In one sentence
> Java 17 is the LTS that carries everything from 12 to 16 — switch expressions, text blocks, records, `instanceof` patterns, helpful NPEs, ZGC — adds sealed classes as the closing piece, and slams the door on `--illegal-access`; Spring Boot 3 chose it as the floor, so it is the version most of your services run today.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Records + sealed interfaces + pattern matching are called "data-oriented programming". With all three, what can the compiler check at a `switch` that it could not check with an enum and a `default` branch?

## Headline

1. **Sealed classes final** (JEP 409) — closed hierarchies the compiler understands. With records ([[Java 16]]) and pattern matching for switch ([[Java 21]]) this gives Java algebraic data types. See [[Sealed Classes]].
2. **`--illegal-access` removed** (JEP 403) — no more opting back into reflective access to `java.*` internals; only `--add-opens` per package works. Combined with Boot 3's Jakarta namespace change, this is why "upgrade to 17" was a project, not a flag.
3. **LTS and ecosystem baseline** — Spring Boot 3 / Framework 6 (Nov 2022), Jakarta EE 10, Kafka 4 brokers, most libraries' minimum. Free Oracle JDK again under the NFTC licence.

Also: pattern matching for switch first preview (JEP 406); always-strict floating point (JEP 306); enhanced pseudo-random generators (JEP 356); context-specific deserialization filters (JEP 415); Foreign Function & Memory incubator (JEP 412) and Vector second incubator (JEP 414); Security Manager deprecated for removal (JEP 411); Applet API deprecated for removal (JEP 398); RMI activation removed (JEP 407); experimental AOT and JIT removed (JEP 410); macOS/AArch64 port (JEP 391) and the Metal rendering pipeline (JEP 382).

## Language changes

**Sealed classes.** `sealed` + `permits`; permitted subtypes must be `final`, `sealed` or `non-sealed`, in the same module (or same package on the classpath). The `permits` clause may be omitted when all subtypes are in the same compilation unit. Reflection: `Class.isSealed()`, `getPermittedSubclasses()`. Jackson 2.12+ can deserialise a sealed interface with `@JsonTypeInfo` and no explicit `@JsonSubTypes`.

**Always-strict floating-point** (JEP 306): `strictfp` is now the only behaviour, so results are reproducible across platforms; the keyword is redundant and warns.

**Pattern matching for switch** — preview only in 17; the final form in [[Java 21]] is shown below as a snippet.

```java
import java.util.*;

sealed interface Event permits OrderPlaced, OrderCancelled, PaymentFailed {}
record OrderPlaced(String orderId, long amountPaise) implements Event {}
record OrderCancelled(String orderId, String reason) implements Event {}
record PaymentFailed(String orderId, int attempt) implements Event {}

class Java17Language {
    // Java 17 style: instanceof chain. The compiler cannot yet prove exhaustiveness here.
    static String route(Event e) {
        if (e instanceof OrderPlaced p) return "ledger:" + p.orderId() + ":" + p.amountPaise();
        if (e instanceof OrderCancelled c) return "refunds:" + c.orderId();
        if (e instanceof PaymentFailed f && f.attempt() >= 3) return "dlq:" + f.orderId();
        if (e instanceof PaymentFailed f) return "retry:" + f.orderId();
        throw new IllegalStateException("unreachable: sealed hierarchy");
    }

    public static void main(String[] args) {
        List<Event> events = List.of(new OrderPlaced("o1", 999), new PaymentFailed("o1", 3), new OrderCancelled("o2", "user"));
        events.forEach(e -> System.out.println(route(e)));
        System.out.println(Event.class.isSealed() + " " + Event.class.getPermittedSubclasses().length);   // true 3
    }
}
```

```java
// snippet — Java 21 form of the same routing (pattern matching for switch, JEP 441; previewed in 17 as JEP 406)
static String route(Event e) {
    return switch (e) {
        case OrderPlaced p -> "ledger:" + p.orderId();
        case OrderCancelled c -> "refunds:" + c.orderId();
        case PaymentFailed f when f.attempt() >= 3 -> "dlq:" + f.orderId();
        case PaymentFailed f -> "retry:" + f.orderId();
    };   // no default: the compiler knows the sealed hierarchy is covered
}
```

## Library & API changes

- **`RandomGenerator` API** (JEP 356): `RandomGenerator.of("L64X128MixRandom")`, splittable and jumpable generators, `RandomGeneratorFactory`. `ThreadLocalRandom` and `SplittableRandom` now implement the interface — pick by name, not by class.
- **`HexFormat`**: `HexFormat.of().formatHex(bytes)` / `parseHex` — kills the hand-written hex helper in every codebase.
- **`InstantSource`**: the `Clock` subset for code that only needs `instant()` — inject it for testability.
- **Context-specific deserialization filters** (JEP 415): `ObjectInputFilter.Config.setSerialFilterFactory` — per-stream allow-lists against gadget-chain attacks. See [[Serialization]].
- **FFM API incubator** (JEP 412): `jdk.incubator.foreign` — `MemorySegment`, `CLinker`; final in [[Java 22]].
- `Console.charset()`, `Thread.onSpinWait` intrinsic improvements, `java.util.random` package.
- Not in 17 (common confusion): `Stream.toList()` is 16, `HttpClient` is 11, virtual threads are 21.

```java
import java.util.*;
import java.util.random.*;

class Java17Api {
    public static void main(String[] args) {
        RandomGenerator rng = RandomGenerator.of("L64X128MixRandom");      // JEP 356
        int jitterMs = rng.nextInt(50, 150);                                // bounded nextInt is new on the interface
        System.out.println(jitterMs >= 50 && jitterMs < 150);

        byte[] traceId = new byte[8];
        rng.nextBytes(traceId);
        String hex = HexFormat.of().formatHex(traceId);                     // Java 17
        System.out.println(hex.length() + " " + Arrays.equals(HexFormat.of().parseHex(hex), traceId));

        java.time.InstantSource clock = java.time.InstantSource.system();   // Java 17
        System.out.println(clock.instant().isAfter(java.time.Instant.EPOCH));
    }
}
```

## JVM & GC changes

- **Strong encapsulation complete** (JEP 403): `--illegal-access` is ignored with a warning. `sun.misc.Unsafe` is still reachable (module `jdk.unsupported`) — which is why Kafka clients, Netty and friends kept working.
- **Experimental AOT (`jaotc`) and Graal JIT removed** (JEP 410) — GraalVM moved to its own distribution; the JDK's own AOT story restarts with the AOT cache in [[Java 24]].
- **macOS/AArch64** (JEP 391) — native Apple Silicon builds; the Metal pipeline (JEP 382) only matters for desktop apps.
- No GC headline. G1 default, ZGC and Shenandoah supported, Parallel for throughput batch jobs. 17 ships the G1 and ZGC improvements of 12–16 (uncommit, abortable mixed collections, concurrent stack processing).
- `-XX:+UseBiasedLocking` still accepted (deprecated), removed in 18.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 406 | Preview (1st) | Pattern matching for `switch` — type patterns, guards (`&&` syntax in 17, `when` from 19), `case null` |
| 412 | Incubator (1st) | Foreign Function & Memory API (merged linker + memory access) |
| 414 | Incubator (2nd) | Vector API |

## Removed or deprecated

- **Removed**: `--illegal-access` (JEP 403); RMI activation `java.rmi.activation` (JEP 407); experimental AOT and JIT (JEP 410); `jaotc` tool.
- **Deprecated for removal**: Security Manager (JEP 411 — permanently disabled in [[Java 24]]); Applet API (JEP 398 — removed in [[Java 26]]); `strictfp` is redundant; `java.lang.Compiler` class.
- `ThreadGroup` methods `suspend`/`resume`/`stop` deprecated for removal; `Thread.stop` still present but increasingly hostile.

## Migration notes

Coming from 11 — the migration most Boot services did in 2022–2023, usually bundled with [[Spring Boot 2 to 3 Migration]]:

1. **Illegal reflective access is a hard failure.** Audit `--illegal-access` flags in `JAVA_TOOL_OPTIONS`, Helm charts and Dockerfiles; replace each with the specific `--add-opens` (or remove, after upgrading the library). Common offenders: Lombok < 1.18.22, old Mockito/Byte Buddy, Hazelcast, Ehcache 2, old Kryo, Groovy < 3, old `ReflectionUtils` hacks in your own code.
2. **Spring Boot 2.x runs on 17** (2.5+ supports it) — you can upgrade the JDK before the Boot 3 move; that separates JDK failures from `javax` → `jakarta` failures. Do it in that order.
3. **GC flags**: `-XX:+UseConcMarkSweepGC` is now an error (CMS removed in 14); switch to G1 and re-baseline pause metrics in Datadog.
4. **`sun.misc.Unsafe`** still works; `sun.reflect.ReflectionFactory` is reachable via `jdk.unsupported`; everything else under `sun.*`/`jdk.internal.*` needs `--add-exports` or is gone.
5. **Nashorn gone** since 15, **JAXB gone** since 11, **`javax.annotation.@PostConstruct`** needs `jakarta.annotation-api` (Spring provides it transitively).
6. **Security Manager**: `System.setSecurityManager` warns and throws `UnsupportedOperationException` unless `-Djava.security.manager=allow`; a few old libraries called it.
7. Double-check Jackson ≥ 2.13 for records, Hibernate 5.6+/6, Kafka clients ≥ 3.0 for sanity (older ones work but have their own deprecations).

## Interview questions on this version

**Q1. Why did Spring Boot 3 pick Java 17 as the baseline?**
LTS, with records, sealed types, pattern matching and text blocks available for the framework's own code; the `--illegal-access` removal forced libraries to clean up anyway; and Jakarta EE 10 (the `jakarta.*` namespace Boot 3 adopted) itself requires 11+ and targets 17.

**Q2. What is a `non-sealed` subclass for?**
To reopen one branch of a sealed hierarchy. `sealed interface Shape permits Circle, Polygon` with `non-sealed class Polygon` lets anyone extend `Polygon` while the compiler still knows every `Shape` is a `Circle` or a `Polygon`.

**Q3. What changed between 16 and 17 for a Spring Boot 2 app?**
Only the removal of `--illegal-access`. 16 already denied by default, so an app that worked on 16 without that flag works on 17. An app that worked on 16 only because someone added `--illegal-access=permit` breaks on 17.

**Q4. Does `strictfp` still do anything?**
No. Since 17 every floating-point operation is strict (IEEE 754 with no extended-precision intermediates). The keyword compiles with a warning. This was practical because x87 extended precision is irrelevant on SSE2+ hardware.

**Q5. How would you pick a random-number generator in 17?**
By algorithm name through `RandomGenerator.of(...)`: `L64X128MixRandom` for general use, a splittable generator (`L32X64MixRandom` via `SplittableGenerator`) for parallel streams, `SecureRandom` for anything security-sensitive (tokens, keys). `java.util.Random` is kept only for compatibility and its legacy LCG.

## The road to the data-oriented trio

```mermaid
flowchart LR
    n1["Records preview (14)<br/>final (16)"] --> n4["Java 17 LTS:<br/>sealed final (JEP 409)"]
    n2["instanceof patterns<br/>preview (14) final (16)"] --> n4
    n3["Sealed preview (15)<br/>2nd preview (16)"] --> n4
    n4 --> n5["Switch patterns<br/>preview (17, JEP 406)"]
    n5 --> n6["3 more previews<br/>(18, 19, 20)"]
    n6 --> n7["Java 21 LTS: switch +<br/>record patterns final"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 17 — The road to the data-oriented trio.excalidraw]]
> [[Java 17 — The road to the data-oriented trio.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 16]] — records and `instanceof` patterns, strong encapsulation
- [[Java 11]] — the LTS most teams came from
### Builds on this
- [[Sealed Classes]] · [[Records]] · [[Pattern Matching]] · [[Switch Expressions & Patterns]] · [[Modules (JPMS)]] · [[Serialization]]
- [[Spring Boot 2 to 3 Migration]] — the project that usually carried the JDK upgrade
### Next version
- [[Java 18]] — UTF-8 by default; the next LTS is [[Java 21]]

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
- [ ] What `--add-opens` flags do our 17 services carry, and which library each one is for — could any be dropped now?
- [ ] If asked "why 17 and not 21", what is my honest answer — virtual threads not needed yet, or just that nobody scheduled it?

Sources: https://openjdk.org/projects/jdk/17/ · https://openjdk.org/jeps/409 · https://openjdk.org/jeps/406 · https://openjdk.org/jeps/403 · https://openjdk.org/jeps/356 · https://openjdk.org/jeps/411
