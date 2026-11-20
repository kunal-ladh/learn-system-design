---
title: Java 12
type: version
category: Java Language
java_version: 12
lts: false
released: "2019-03"
tags: [version, java]
aliases: [JDK 12]
priority: low
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
related: ["[[Switch Expressions & Patterns]]", "[[Collectors]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[Java 11]]", "[[Java 13]]", "[[Java Release Timeline]]"]
summary: "Java 12 (March 2019) introduced the preview-feature mechanism and used it for switch expressions (JEP 325), added Collectors.teeing, String.indent/transform, Shenandoah as an experimental GC, default CDS archives and G1 improvements that return unused memory to the OS."
created: 2026-11-04
updated: 2026-11-04
---

# Java 12

> [!abstract] In one sentence
> Java 12 is the release that invented *preview features* and tried them out on switch expressions, while shipping `Collectors.teeing`, a second low-pause collector (Shenandoah) and a G1 that gives memory back to the host when idle.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A preview feature compiles only with `--enable-preview`. Why does the JDK also refuse to *run* that class file on a later JDK version without the flag?

## Headline

1. **Preview features** (JEP 12): a language or VM feature can ship fully implemented but opt-in (`--enable-preview --release 12`), so the designers get real-world feedback before freezing it. Class files compiled with a preview feature are stamped with a minor version and only run on the same feature release, with the flag.
2. **Switch expressions, first preview** (JEP 325): `case A, B -> value;` arrow form, no fall-through, `switch` usable as an expression — finalised in [[Java 14]].
3. **Shenandoah, experimental** (JEP 189): Red Hat's low-pause collector lands in mainline OpenJDK (Oracle builds exclude it).

## Language changes

Only the preview. The arrow form has no fall-through and a `switch` expression must be exhaustive; in 12 the yield keyword was still `break value;` — it became `yield` in 13. The code below is the Java 14+ final syntax, which is what you write today.

```java
class Java12Language {
    enum Status { SUCCESS, ERROR, INVALID, PENDING }

    static String label(Status s) {
        return switch (s) {                       // final syntax since Java 14; previewed in 12 and 13
            case SUCCESS -> "success";
            case ERROR, INVALID -> "failed";
            case PENDING -> {
                String base = "pending";
                yield base + "…";                 // block body needs yield
            }
        };                                        // exhaustive over the enum, no default needed
    }

    public static void main(String[] args) { System.out.println(label(Status.INVALID)); }
}
```

## Library & API changes

- `Collectors.teeing(c1, c2, merger)` — run two collectors over one pass and merge their results (min and max, count and sum). See [[Collectors]].
- `String.indent(n)`, `String.transform(Function)`, `String.describeConstable()`.
- `Files.mismatch(a, b)` — first differing byte index, or −1.
- `CompactNumberFormat` (`1K`, `1M`) via `NumberFormat.getCompactNumberInstance`.
- JVM Constants API (JEP 334): `java.lang.constant` for describing class-file constants symbolically — tooling, not application code.
- Microbenchmark suite (JEP 230): JMH benchmarks inside the JDK source tree.

```java
import java.util.*;
import java.util.stream.*;

class Java12Api {
    public static void main(String[] args) {
        List<Integer> latenciesMs = List.of(12, 40, 7, 95, 23);
        double mean = latenciesMs.stream().collect(Collectors.teeing(
                Collectors.summingInt(Integer::intValue),
                Collectors.counting(),
                (sum, n) -> (double) sum / n));           // one pass, two collectors
        System.out.println(mean);                          // 35.4
        System.out.println("kafka".transform(String::toUpperCase).indent(2));
    }
}
```

## JVM & GC changes

- **Shenandoah experimental** (JEP 189): concurrent compaction using Brooks forwarding pointers (replaced by a lighter scheme in later versions); pause times in the low milliseconds regardless of heap size.
- **G1: abortable mixed collections** (JEP 344) — a mixed collection that would overrun the pause target is split, improving pause-time predictability.
- **G1: promptly return unused committed memory** (JEP 346) — when idle, G1 triggers a concurrent cycle and uncommits regions, so a quiet pod's RSS actually drops. Useful for bursty services on shared nodes.
- **Default CDS archives** (JEP 341): the JDK ships with a class-data archive already generated, so `-Xshare:auto` helps out of the box.
- One AArch64 port (JEP 340) — dropped the Oracle arm64 port in favour of the community one.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 325 | Preview (1st) | Switch expressions — arrow labels, multiple constants per case, switch as expression |
| 189 | Experimental | Shenandoah GC |

## Removed or deprecated

- `-XX:+AggressiveOpts` removed. `finalize()` on `FileInputStream`/`FileOutputStream`/`ZipFile` removed (uses `Cleaner`).
- The "raw string literals" preview planned for 12 was withdrawn before GA and redesigned as text blocks ([[Java 13]]).

## Migration notes

Nothing of substance. Two things that cause confusion later: code compiled with `--enable-preview` on 12 will not run on 13, and `String.indent`/`transform` are the first of the string helpers people confuse with the 11 batch. Treat 12 as a stepping stone, never a production target.

## Interview questions on this version

**Q1. What is a preview feature and how is it different from an incubator module?**
A preview is a *language or VM* feature, complete and specified, that must be enabled with `--enable-preview` at compile and run time and may change before becoming final. An incubator is an *API* module (`jdk.incubator.*`) that may change; you opt in by `--add-modules`. Vector API is an incubator; switch expressions were a preview.

**Q2. Why does the old `switch` fall through, and why did the new form drop it?**
The C heritage: `case` labels are jump targets, and execution continues until `break`. Fall-through is a frequent bug and rarely intended; the arrow form makes each case a single branch and the compiler enforces exhaustiveness for expressions.

**Q3. What does `Collectors.teeing` save you?**
A second pass over the stream (or a mutable accumulator). It composes two downstream collectors and merges their results; common for "average = sum / count" or "min and max in one go".

**Q4. What does G1 do with memory in an idle JVM after 12?**
Without load it periodically starts a concurrent cycle and uncommits free regions, returning memory to the OS (`G1PeriodicGCInterval`). Before 12 the heap stayed committed at its high-water mark.

**Q5. Shenandoah versus ZGC?**
Both concurrent compacting low-pause collectors. ZGC uses coloured pointers and is Oracle-led; Shenandoah uses a forwarding-pointer scheme and is Red Hat-led. Both became generational (ZGC in 21, Shenandoah in 25). Oracle JDK builds omit Shenandoah; Temurin and Red Hat builds include it.

## The road to switch expressions

```mermaid
flowchart LR
    n1["JEP 12: preview<br/>feature mechanism"] --> n2["JEP 325 switch expr<br/>1st preview (12)"]
    n2 --> n3["JEP 354 2nd preview<br/>yield keyword (13)"]
    n3 --> n4["JEP 361 final<br/>Java 14"]
    n4 --> n5["JEP 441 pattern<br/>matching switch (21)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 12 — The road to switch expressions.excalidraw]]
> [[Java 12 — The road to switch expressions.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 11]]
### Builds on this
- [[Switch Expressions & Patterns]] · [[Collectors]] · [[Garbage Collection — G1, ZGC, Shenandoah]]
### Next version
- [[Java 13]] — text blocks preview, `yield`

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
- [ ] Do any of our services still use the colon-form `switch` with fall-through on purpose?

Sources: https://openjdk.org/projects/jdk/12/ · https://openjdk.org/jeps/12 · https://openjdk.org/jeps/325 · https://openjdk.org/jeps/189
