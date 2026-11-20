---
title: Java 14
type: version
category: Java Language
java_version: 14
lts: false
released: "2020-03"
tags: [version, java]
aliases: [JDK 14]
priority: medium
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Switch Expressions & Patterns]]", "[[Records]]", "[[Pattern Matching]]", "[[Text Blocks & String Methods]]", "[[Exceptions & Error Handling]]", "[[Java 13]]", "[[Java 15]]", "[[Java 16]]", "[[Java Release Timeline]]"]
summary: "Java 14 (March 2020) finalised switch expressions (JEP 361), previewed records (JEP 359) and pattern matching for instanceof (JEP 305), added helpful NullPointerException messages (JEP 358), JFR event streaming, the jpackage incubator and the first Foreign-Memory Access incubator, and removed the CMS collector (JEP 363)."
created: 2026-11-04
updated: 2026-11-04
---

# Java 14

> [!abstract] In one sentence
> Java 14 is where the "modern Java" syntax starts: switch expressions become final, records and `instanceof` patterns appear as previews, and `NullPointerException` finally tells you *which* reference was null — while CMS, the collector half the industry still ran, is deleted.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `a.getB().getC().getD()` throws an NPE. Before 14 the message was empty. How can the JVM reconstruct "because the return value of `getC()` is null" from bytecode that has no variable names?

## Headline

1. **Switch expressions final** (JEP 361) — arrow cases, `yield`, exhaustiveness for expressions. The syntax you use today, unchanged since.
2. **Records preview** (JEP 359) and **pattern matching for `instanceof` preview** (JEP 305) — the first two pieces of the data-oriented programming trio (the third, sealed classes, previews in [[Java 15]]).
3. **Helpful NullPointerExceptions** (JEP 358) — `Cannot invoke "String.length()" because the return value of "Order.customer()" is null`. Off by default in 14 (`-XX:+ShowCodeDetailsInExceptionMessages`), on by default from [[Java 15]].

Plus: text blocks second preview (JEP 368), CMS removed (JEP 363), ZGC on macOS and Windows (JEP 364/365), NUMA-aware G1 (JEP 345), JFR event streaming (JEP 349), `jpackage` incubator (JEP 343), Foreign-Memory Access API incubator (JEP 370), non-volatile mapped byte buffers (JEP 352), Pack200 removed (JEP 367), Solaris/SPARC deprecated (JEP 362), ParallelScavenge + SerialOld deprecated (JEP 366).

## Language changes

**Switch expressions (final).** A `switch` can be an expression; arrow-form cases do not fall through; multiple labels per case; a block body returns with `yield`; switch *expressions* must be exhaustive (enums without `default` are fine, the compiler inserts a throwing default for values added later). Switch *statements* keep their old semantics. See [[Switch Expressions & Patterns]].

**Records (preview in 14, final in 16).** `record Point(int x, int y) {}` declares a final class with private final fields, a canonical constructor, accessors `x()`/`y()`, and `equals`/`hashCode`/`toString` derived from the components. Compact constructors validate without repeating assignments. See [[Records]].

**Pattern matching for `instanceof` (preview in 14, final in 16).** `if (o instanceof String s && s.length() > 3)` — the binding `s` is in scope wherever the compiler can prove the test passed, including the `&&` right-hand side and after an early `return` in the negated form. See [[Pattern Matching]].

```java
import java.util.*;

class Java14Language {
    record Money(long paise, String currency) {              // final in 16; shown in final syntax
        Money {
            if (paise < 0) throw new IllegalArgumentException("negative amount");
            Objects.requireNonNull(currency);
        }
        Money plus(Money o) { return new Money(paise + o.paise, currency); }
    }

    static String describe(Object o) {
        if (!(o instanceof Money m)) return "not money";        // m is in scope after the negated test
        return switch (m.currency()) {
            case "INR" -> "₹" + m.paise() / 100.0;
            case "USD", "EUR" -> "foreign " + m.paise();
            default -> {
                var note = "unknown currency " + m.currency();
                yield note;
            }
        };
    }

    public static void main(String[] args) {
        System.out.println(describe(new Money(12_50, "INR").plus(new Money(50, "INR"))));
        System.out.println(describe("cash"));
        System.out.println(new Money(1, "INR").equals(new Money(1, "INR")));   // true, value semantics
    }
}
```

> [!question] Spot the bug
> `if (o instanceof Money m || o instanceof String m)` does not compile. Why? (Hint: which branch of `||` guarantees that `m` is bound?)

## Library & API changes

- **Helpful NPE messages** (JEP 358): the JVM decodes the bytecode at the failing instruction and names the null expression and the operation attempted. Local variable names appear only if compiled with `-g`; otherwise you get `<local4>`. Spring Boot's Gradle/Maven plugins compile with `-parameters` and debug info by default, so you get the names. See [[Exceptions & Error Handling]].
- **JFR event streaming** (JEP 349): `RecordingStream` subscribes to events in-process — the basis for continuous profiling agents and for Micrometer's JFR-backed metrics.
- `Text blocks` 2nd preview adds the `\s` escape and `\<newline>` continuation.
- Foreign-Memory Access API (JEP 370, incubator): `MemorySegment`, the first incubation of what became the FFM API in [[Java 22]].
- `jpackage` (JEP 343, incubator): native installers (`.deb`, `.msi`, `.dmg`) — final in [[Java 16]].

## JVM & GC changes

- **CMS removed** (JEP 363). It had been deprecated since 9; teams still passing `-XX:+UseConcMarkSweepGC` get a warning and the *default* collector (G1), which changes their pause and throughput profile without telling them. See [[Garbage Collection — G1, ZGC, Shenandoah]].
- **ZGC on macOS and Windows** (JEP 364, 365) — still experimental, now usable on developer laptops.
- **NUMA-aware G1** (JEP 345, `-XX:+UseNUMA`) — young-generation allocation prefers the local memory node; relevant on big multi-socket hosts, not on a 2-vCPU pod.
- **ParallelScavenge + SerialOld deprecated** (JEP 366) — the odd combination `-XX:+UseParallelGC -XX:-UseParallelOldGC`.
- Non-volatile mapped byte buffers (JEP 352): `MappedByteBuffer` over persistent memory with `force()` semantics.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 359 | Preview (1st) | Records |
| 305 | Preview (1st) | Pattern matching for `instanceof` |
| 368 | Preview (2nd) | Text blocks (`\s`, line continuation) |
| 343 | Incubator | `jpackage` packaging tool |
| 370 | Incubator | Foreign-Memory Access API |

## Removed or deprecated

- **Removed**: CMS collector (JEP 363); Pack200 tools and API (JEP 367); `java.security.acl` package.
- **Deprecated for removal**: Solaris and SPARC ports (JEP 362, removed in 15); ParallelScavenge + SerialOld (JEP 366); `Thread.suspend/resume` further discouraged.

## Migration notes

1. **CMS users must pick a collector.** G1 is the default and the safe choice for heaps under ~32 GB; ZGC/Shenandoah for latency-critical services with large heaps. Re-tune: CMS flags (`CMSInitiatingOccupancyFraction`, `UseCMSInitiatingOccupancyOnly`) are now unrecognised and the JVM refuses to start with them unless you add `-XX:+IgnoreUnrecognizedVMOptions`.
2. Turn on `-XX:+ShowCodeDetailsInExceptionMessages` (14 only; default from 15) — free debugging information.
3. Do not commit code using records or `instanceof` patterns on 14; they changed slightly before 16 (records cannot declare native methods, local records were added, canonical constructor rules tightened).
4. `Pack200`-compressed jars (`.jar.pack.gz`) no longer unpack — only relevant for ancient applet deployments.

## Interview questions on this version

**Q1. What exactly is exhaustive about a switch expression?**
It must produce a value for every possible input. For enums, listing every constant suffices (the compiler adds a hidden default that throws `MatchException`/`IncompatibleClassChangeError` if a constant is added later without recompiling); for `String` and `int` you need `default`. Switch statements have no such requirement unless they use patterns ([[Java 21]]).

**Q2. What does a record give you, and what does it forbid?**
Given: a final class, private final fields per component, canonical constructor, accessors, `equals`/`hashCode`/`toString`, implicit `java.lang.Record` superclass. Forbidden: extending another class, declaring instance fields outside the header, mutable state (fields are final), native methods. You may add static members, instance methods, implement interfaces and write a compact constructor.

**Q3. How do helpful NPE messages work at the bytecode level?**
At the throw, the JVM looks at the bytecode index of the failing instruction (say `invokevirtual String.length()`), then simulates the stack backwards to find what pushed the null — a `getfield`, an `invokevirtual` return, an `aload` of a local — and prints a description built from the constant-pool names. It costs nothing until an NPE is actually thrown.

**Q4. Why was CMS removed rather than kept as an option?**
Maintenance cost: CMS had the most complex code paths of any HotSpot collector, few remaining maintainers, and G1 (plus ZGC/Shenandoah) covered its use cases. Deprecating it in 9 gave five releases of warning.

**Q5. Where is the pattern variable in scope in `if (!(o instanceof String s)) return; use(s);`?**
After the `if`, because the only way past it is when the test was true. The compiler applies flow scoping: the binding is in scope wherever the match is definitely true. This also means you cannot reuse `s` as a different type in the same scope.

## The road to records

```mermaid
flowchart LR
    n1["2017: Project Amber<br/>data classes proposal"] --> n2["JEP 359 records<br/>1st preview (14)"]
    n2 --> n3["JEP 384 2nd preview<br/>local records (15)"]
    n3 --> n4["JEP 395 final<br/>Java 16"]
    n4 --> n5["JEP 440 record<br/>patterns (21)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 14 — The road to records.excalidraw]]
> [[Java 14 — The road to records.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 13]] — the previews that 14 finalised or extended
### Builds on this
- [[Switch Expressions & Patterns]] · [[Records]] · [[Pattern Matching]] · [[Text Blocks & String Methods]]
- [[Exceptions & Error Handling]] · [[Garbage Collection — G1, ZGC, Shenandoah]]
### Next version
- [[Java 15]] — text blocks final, sealed classes preview, ZGC and Shenandoah production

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
- [ ] Which of our services were on CMS when 14 removed it, and who re-tuned them?
- [ ] Do our builds keep `-g` debug info so helpful NPEs name locals in production stack traces?

Sources: https://openjdk.org/projects/jdk/14/ · https://openjdk.org/jeps/361 · https://openjdk.org/jeps/359 · https://openjdk.org/jeps/305 · https://openjdk.org/jeps/358 · https://openjdk.org/jeps/363
