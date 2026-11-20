---
title: Java 15
type: version
category: Java Language
java_version: 15
lts: false
released: "2020-09"
tags: [version, java]
aliases: [JDK 15]
priority: low
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
related: ["[[Text Blocks & String Methods]]", "[[Sealed Classes]]", "[[Records]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[Java 14]]", "[[Java 16]]", "[[Java Release Timeline]]"]
summary: "Java 15 (September 2020) finalised text blocks (JEP 378), previewed sealed classes (JEP 360), promoted ZGC (JEP 377) and Shenandoah (JEP 379) to production, added hidden classes (JEP 371) and EdDSA, removed Nashorn and the Solaris/SPARC ports, and disabled biased locking."
created: 2026-11-04
updated: 2026-11-04
---

# Java 15

> [!abstract] In one sentence
> Java 15 made text blocks final, introduced sealed classes as a preview — the piece that lets the compiler know *all* subtypes of a type — and declared ZGC and Shenandoah production-ready, while removing Nashorn and turning off biased locking.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Lambdas have been implemented with "anonymous classes spun at runtime" since 8. Java 15 added *hidden classes* as the official mechanism. What property do hidden classes have that ordinary runtime-defined classes do not?

## Headline

1. **Text blocks final** (JEP 378) — unchanged since; see [[Text Blocks & String Methods]].
2. **Sealed classes preview** (JEP 360): `sealed interface Shape permits Circle, Square` — a closed hierarchy the compiler can check for exhaustiveness. Final in [[Java 17]]. See [[Sealed Classes]].
3. **ZGC and Shenandoah production** (JEP 377, 379): no more `-XX:+UnlockExperimentalVMOptions`; both are supported for real workloads (G1 stays the default).

Also: records second preview (JEP 384) adding local records and tightening rules; `instanceof` patterns second preview (JEP 375); hidden classes (JEP 371); EdDSA signatures (JEP 339); `DatagramSocket` reimplemented (JEP 373); biased locking disabled and deprecated (JEP 374); Nashorn removed (JEP 372); Solaris/SPARC removed (JEP 381); RMI activation deprecated (JEP 385); Foreign-Memory Access second incubator (JEP 383).

## Language changes

Text blocks are final. Sealed classes preview: a `sealed` class or interface lists its permitted direct subtypes (or, if they are in the same file, the compiler infers them); each permitted subtype must be `final`, `sealed` or `non-sealed`. Records second preview: records may be declared locally inside a method (handy for intermediate tuples in a stream pipeline), and records are implicitly static when nested.

```java
import java.util.*;

sealed interface PaymentResult permits Settled, Declined, Pending {}   // final in 17; shown in final form
record Settled(String ref) implements PaymentResult {}
record Declined(String reason) implements PaymentResult {}
record Pending(long retryAfterMs) implements PaymentResult {}

class Java15Language {
    static String render(PaymentResult r) {
        if (r instanceof Settled s) return "settled " + s.ref();
        if (r instanceof Declined d) return "declined: " + d.reason();
        if (r instanceof Pending p) return "retry in " + p.retryAfterMs() + " ms";
        throw new IllegalStateException();     // unreachable; pattern switch in 21 removes this line
    }

    static List<String> summarise(List<PaymentResult> results) {
        record Count(String kind, long n) {}   // Java 15: local record
        Map<String, Long> byKind = new TreeMap<>();
        for (PaymentResult r : results) byKind.merge(r.getClass().getSimpleName(), 1L, Long::sum);
        List<String> out = new ArrayList<>();
        byKind.forEach((k, v) -> out.add(new Count(k, v).toString()));
        return out;
    }

    public static void main(String[] args) {
        var results = List.<PaymentResult>of(new Settled("r1"), new Pending(500), new Settled("r2"));
        results.forEach(r -> System.out.println(render(r)));
        System.out.println(summarise(results));   // [Count[kind=Pending, n=1], Count[kind=Settled, n=2]]
        String json = """
                {"ref": "r1", "status": "SETTLED"}
                """;
        System.out.print(json);
    }
}
```

## Library & API changes

- `String.formatted`, `stripIndent`, `translateEscapes` become standard with text blocks.
- `CharSequence.isEmpty()` default method.
- `Hidden classes` (JEP 371): `Lookup.defineHiddenClass` — classes that are not discoverable by name, cannot be linked against by other classes, and are unloaded with their defining lookup; `LambdaMetafactory` and `StringConcatFactory` now use them instead of `Unsafe.defineAnonymousClass`. Frameworks that generate proxies (Spring's CGLIB fork, Mockito's inline mock maker) migrated to them.
- EdDSA (Ed25519/Ed448) in `java.security.Signature` (JEP 339) — the signature scheme behind modern JWT `EdDSA` tokens; see *JWT Resource Server & Method Security* in the Spring folder.
- `DatagramSocket` reimplemented on NIO (JEP 373), finishing the work started with `Socket` in [[Java 13]].
- `TreeMap` gained specialised `putIfAbsent`, `computeIfAbsent`, `merge` overrides (faster than the `Map` defaults).

## JVM & GC changes

- **ZGC production** (JEP 377): `-XX:+UseZGC`. Still non-generational in 15 — every cycle marks the whole heap, so allocation-heavy services need a lot of headroom. Generational ZGC arrives in [[Java 21]].
- **Shenandoah production** (JEP 379), in builds that include it.
- **Biased locking disabled and deprecated** (JEP 374): the optimisation that made uncontended `synchronized` nearly free on single-threaded code was removed because it complicated the runtime and modern CPUs made CAS cheap. Workloads with heavy uncontended locking of old collections (`Vector`, `Hashtable`, `StringBuffer`) can regress slightly; `-XX:+UseBiasedLocking` re-enables it until removal in 18.
- `-XX:+ShowCodeDetailsInExceptionMessages` (helpful NPEs) now on by default.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 360 | Preview (1st) | Sealed classes |
| 384 | Preview (2nd) | Records — local records, nested implicitly static |
| 375 | Preview (2nd) | Pattern matching for `instanceof` |
| 383 | Incubator (2nd) | Foreign-Memory Access API |

## Removed or deprecated

- **Removed**: Nashorn JavaScript engine and `jjs` (JEP 372 — available separately as `org.openjdk.nashorn`); Solaris and SPARC ports (JEP 381); `-XX:+UseAppCDS` (already a no-op).
- **Deprecated**: biased locking (JEP 374); RMI activation (JEP 385, removed in 17); `java.security.cert` legacy types.

## Migration notes

1. If anything evaluated JavaScript via `ScriptEngineManager.getEngineByName("nashorn")` — some rule engines and templating hacks did — add the standalone Nashorn artifact or switch to GraalJS.
2. Lock-heavy legacy code may see a small slowdown from disabled biased locking; measure before re-enabling.
3. Sealed classes and records still preview — do not ship them; `instanceof` patterns likewise.

## Interview questions on this version

**Q1. What problem do sealed classes solve that `final` and package-private constructors do not?**
They let a type say "these are all my subtypes" in a way the *compiler* understands across packages, so a `switch` over the type can be checked for exhaustiveness and the hierarchy is part of the API contract, not a convention.

**Q2. Must a permitted subclass be `final`?**
It must be exactly one of `final`, `sealed` or `non-sealed`. `non-sealed` reopens that branch of the hierarchy — useful when one subtype is extensible by plugins while the rest are closed.

**Q3. What is a hidden class and why do lambdas use one?**
A class defined via `Lookup.defineHiddenClass` that has no name usable from bytecode, cannot be found by `Class.forName`, and is unloadable independently of its class loader. Lambdas and string-concat strategies are generated per call site; hidden classes give them the isolation and garbage-collectability that `Unsafe.defineAnonymousClass` provided without the `Unsafe` dependency.

**Q4. Why disable biased locking?**
It was an optimisation for the days when atomic CAS was expensive and most locking was uncontended single-threaded. Revoking a bias requires a safepoint-like handshake, the implementation touched every lock path in the VM, and the benefit had shrunk on modern hardware. Removing it simplified Loom's work on `synchronized` later.

**Q5. What does "production" mean for ZGC in 15 compared with 11?**
No experimental flag, supported for real use, tested across platforms — but still non-generational and still not the default. Choosing it is a deliberate latency-over-throughput decision.

## The road to sealed classes

```mermaid
flowchart LR
    n1["Project Amber:<br/>algebraic data types"] --> n2["JEP 360 sealed<br/>1st preview (15)"]
    n2 --> n3["JEP 397 2nd preview<br/>(16)"]
    n3 --> n4["JEP 409 final<br/>Java 17"]
    n4 --> n5["JEP 441 exhaustive<br/>pattern switch (21)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 15 — The road to sealed classes.excalidraw]]
> [[Java 15 — The road to sealed classes.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 14]] — records and `instanceof` patterns, now in second preview
### Builds on this
- [[Sealed Classes]] · [[Text Blocks & String Methods]] · [[Records]] · [[Garbage Collection — G1, ZGC, Shenandoah]]
### Next version
- [[Java 16]] — records and `instanceof` patterns final, strong encapsulation by default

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
- [ ] Where in our code would a sealed result type replace a status enum plus nullable fields?

Sources: https://openjdk.org/projects/jdk/15/ · https://openjdk.org/jeps/378 · https://openjdk.org/jeps/360 · https://openjdk.org/jeps/377 · https://openjdk.org/jeps/371 · https://openjdk.org/jeps/374
