---
title: Java 16
type: version
category: Java Language
java_version: 16
lts: false
released: "2021-03"
tags: [version, java]
aliases: [JDK 16]
priority: medium
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Records]]", "[[Pattern Matching]]", "[[Sealed Classes]]", "[[Modules (JPMS)]]", "[[Streams API]]", "[[Java 15]]", "[[Java 17]]", "[[Java Release Timeline]]"]
summary: "Java 16 (March 2021) finalised records (JEP 395) and pattern matching for instanceof (JEP 394), made strong encapsulation of JDK internals the default (JEP 396, --illegal-access=deny), added Stream.toList and mapMulti, Unix-domain sockets, Elastic Metaspace, jpackage, the first Vector API and Foreign Linker incubators, and moved the JDK to Git and GitHub."
created: 2026-11-04
updated: 2026-11-04
---

# Java 16

> [!abstract] In one sentence
> Java 16 is the release where records and `instanceof` patterns became permanent, `Stream.toList()` ended the `collect(Collectors.toList())` ritual, and the JDK stopped letting your frameworks reflect into `java.base` by default — the change that made the 17 upgrade "break" when it was really 16's rule.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `stream.toList()` and `stream.collect(Collectors.toList())` both give you a `List`. Name two observable differences.

## Headline

1. **Records final** (JEP 395) — transparent, immutable data carriers; canonical and compact constructors; local records; record serialisation that bypasses the usual `readObject` hooks. See [[Records]].
2. **Pattern matching for `instanceof` final** (JEP 394) — `if (o instanceof Foo f)`; the binding is flow-scoped. See [[Pattern Matching]].
3. **Strongly encapsulate JDK internals by default** (JEP 396): `--illegal-access` now defaults to `deny`. Deep reflection into `java.*` packages fails with `InaccessibleObjectException` unless you pass `--add-opens`. The option itself is removed in [[Java 17]] (JEP 403).

Also: sealed classes second preview (JEP 397); Unix-domain socket channels (JEP 380); Elastic Metaspace (JEP 387); `jpackage` final (JEP 392); Vector API first incubator (JEP 338); Foreign Linker API incubator (JEP 389) and Foreign-Memory third incubator (JEP 393); warnings for value-based classes (JEP 390); Alpine Linux and Windows/AArch64 ports (JEP 386, 388); ZGC concurrent thread-stack processing (JEP 376); Git/GitHub migration (JEP 357, 369); C++14 in HotSpot (JEP 347).

## Language changes

**Records (final).** Compared to the preview: canonical constructors must be at least as accessible as the record; records may not declare `native` methods; nested records are implicitly static; local records, enums and interfaces are allowed inside methods; `@Override` on accessors works. Records implement `equals` by component comparison (floating-point via `Double.compare`), so `new R(0.0) .equals(new R(-0.0))` is `false`.

**Pattern matching for `instanceof` (final).** Compared to the preview: the pattern variable is no longer implicitly final (you may reassign it, though you should not), and `expr instanceof T t` where `expr`'s static type is already a subtype of `T` is a compile error (pointless pattern).

**Inner classes may declare static members** — a consequence of records-in-inner-classes.

```java
import java.util.*;
import java.util.stream.*;

class Java16Language {
    record OrderLine(String sku, int qty, long unitPaise) {
        OrderLine {
            if (qty <= 0) throw new IllegalArgumentException("qty must be positive: " + qty);
        }
        long totalPaise() { return qty * unitPaise; }
        static OrderLine free(String sku) { return new OrderLine(sku, 1, 0); }   // static factory on a record
    }

    static long total(List<?> lines) {
        long sum = 0;
        for (Object o : lines) {
            if (o instanceof OrderLine line && line.qty() < 1000) sum += line.totalPaise();   // flow-scoped binding
        }
        return sum;
    }

    public static void main(String[] args) {
        List<OrderLine> lines = List.of(new OrderLine("A", 2, 500), OrderLine.free("B"));
        System.out.println(total(lines));                                        // 1000
        List<String> skus = lines.stream().map(OrderLine::sku).toList();         // Java 16: unmodifiable
        System.out.println(skus);
        record Pair(String a, String b) {}                                       // local record
        System.out.println(new Pair("x", "y"));                                  // Pair[a=x, b=y]
    }
}
```

## Library & API changes

- **`Stream.toList()`** — returns an *unmodifiable* list (nulls allowed), allocated once; `Collectors.toList()` returns an `ArrayList` with no immutability guarantee. Not the same as `collect(Collectors.toUnmodifiableList())`, which rejects nulls. See [[Streams API]].
- **`Stream.mapMulti`** — a push-style, allocation-light alternative to `flatMap` for 0-to-few outputs per element.
- `InvocationHandler.invokeDefault` — call a default method through a dynamic proxy (Spring's `@HttpExchange` interface clients needed this shape).
- `DateTimeFormatter` pattern letter `B` ("in the morning"); `Period of day`.
- **Unix-domain socket channels** (JEP 380): `UnixDomainSocketAddress`, `SocketChannel.open(StandardProtocolFamily.UNIX)` — faster and safer than loopback TCP for sidecar-to-app traffic (an Envoy or OpenTelemetry collector on the same pod).
- **Vector API incubator** (JEP 338): SIMD operations that compile to AVX/NEON instructions; still incubating in [[Java 27]] because it waits for Valhalla's value types.
- **Foreign Linker API incubator** (JEP 389): call native functions without JNI — became the FFM API, final in [[Java 22]].
- Warnings for value-based classes (JEP 390): `synchronized (Integer.valueOf(1))` now warns, in preparation for Valhalla.
- `jpackage` final (JEP 392).

## JVM & GC changes

- **Elastic Metaspace** (JEP 387): Metaspace memory is now managed in smaller chunks with a buddy allocator and returned to the OS promptly after class unloading — fixes the "Metaspace never shrinks" complaint from the [[Java 8]] days. `-XX:MetaspaceReclaimPolicy` tunes it.
- **ZGC concurrent thread-stack processing** (JEP 376): stack scanning moves out of the safepoint, so ZGC pauses are now typically under a millisecond regardless of thread count.
- **Strong encapsulation** (JEP 396): run-time enforcement of module boundaries for `java.*` packages. `sun.misc.Unsafe` remains accessible (it is in `jdk.unsupported`, exported on purpose).
- Alpine/musl port (JEP 386) — official support for the `-alpine` container images; Windows/AArch64 (JEP 388).

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 397 | Preview (2nd) | Sealed classes |
| 338 | Incubator (1st) | Vector API |
| 389 | Incubator (1st) | Foreign Linker API |
| 393 | Incubator (3rd) | Foreign-Memory Access API |

## Removed or deprecated

- `--illegal-access=permit` no longer the default (deny); `--illegal-access` itself removed next release.
- Deprecated for removal: `java.security.Signer`/`Identity`-style legacy classes continue their march; `ThreadGroup.destroy()` and related degraded further.
- Experimental Graal JIT and `jaotc` still present (removed in 17).

## Migration notes

1. **Reflection into JDK internals fails.** Symptoms: `java.lang.reflect.InaccessibleObjectException: Unable to make field private ... accessible: module java.base does not "opens java.lang" to unnamed module`. Fix properly by upgrading the library (Lombok ≥ 1.18.20, Mockito ≥ 3.x inline, Hibernate 5.4+, Jackson 2.12+, Guava 30+), or temporarily with `--add-opens java.base/java.lang=ALL-UNNAMED` in `JAVA_TOOL_OPTIONS`. See [[Modules (JPMS)]].
2. **Lombok and records**: `@Value` classes are the obvious migration to records, but records have no no-arg constructor and no setters, so Jackson needs 2.12+ (which understands records natively) and JPA entities cannot be records.
3. `Stream.toList()` returns an unmodifiable list — code that did `stream.collect(toList()).add(x)` must now stay on `Collectors.toList()` or copy.
4. Records and `equals` on `double` components: `Double.compare` semantics, not `==` (`NaN` equals `NaN`).

## Interview questions on this version

**Q1. `Stream.toList()` versus `collect(Collectors.toList())`?**
`toList()` returns an unmodifiable list that permits nulls and may be sized exactly in one allocation; `Collectors.toList()` is documented to give no guarantees but in practice returns a mutable `ArrayList`. Use `toList()` by default; use the collector only if you need to mutate.

**Q2. Can a record have a mutable field?**
Not a component — they are final. It can hold a reference to a mutable object (a `List`), which breaks the "transparent immutable" promise unless the compact constructor defensively copies (`this.items = List.copyOf(items)`). See [[Immutability in Java]].

**Q3. Why did my Boot 2.x app on Java 11 break on 16/17 but not on 11?**
Because 9 through 15 only *warned* on illegal reflective access; 16 denies it. The library was always doing something unsupported; 16 made it visible.

**Q4. What is Elastic Metaspace fixing?**
Metaspace used to allocate large chunks per class loader and rarely gave memory back after unloading, so services with many short-lived class loaders (reloading, scripting, lots of lambdas in redeployed webapps) saw RSS creep. 16 splits allocation into fine-grained chunks and uncommits free ones.

**Q5. What does `mapMulti` buy over `flatMap`?**
`flatMap` needs you to build a `Stream` per element (allocation and laziness overhead); `mapMulti` hands you a `Consumer` to push zero or more results into, which is cheaper when most elements map to zero or one output and when you need imperative logic to decide.

## The road to pattern matching for instanceof

```mermaid
flowchart LR
    n1["Project Amber<br/>pattern matching"] --> n2["JEP 305 1st preview<br/>(14)"]
    n2 --> n3["JEP 375 2nd preview<br/>(15)"]
    n3 --> n4["JEP 394 final<br/>Java 16"]
    n4 --> n5["JEP 440 record<br/>patterns (21)"]
    n4 --> n6["JEP 441 switch<br/>patterns (21)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 16 — The road to pattern matching for instanceof.excalidraw]]
> [[Java 16 — The road to pattern matching for instanceof.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 14]] · [[Java 15]] — the previews that landed here
### Builds on this
- [[Records]] · [[Pattern Matching]] · [[Sealed Classes]] · [[Streams API]] · [[Modules (JPMS)]] · [[Immutability in Java]]
### Next version
- [[Java 17]] — sealed classes final, LTS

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
- [ ] Which DTOs in the customer service could become records today, and which cannot (JPA entities, classes Jackson needs setters on)?
- [ ] Does any of our code still rely on `Collectors.toList()` returning a mutable list?

Sources: https://openjdk.org/projects/jdk/16/ · https://openjdk.org/jeps/395 · https://openjdk.org/jeps/394 · https://openjdk.org/jeps/396 · https://openjdk.org/jeps/387
