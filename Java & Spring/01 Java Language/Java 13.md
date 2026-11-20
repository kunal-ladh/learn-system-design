---
title: Java 13
type: version
category: Java Language
java_version: 13
lts: false
released: "2019-09"
tags: [version, java]
aliases: [JDK 13]
priority: low
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
related: ["[[Text Blocks & String Methods]]", "[[Switch Expressions & Patterns]]", "[[Java 12]]", "[[Java 14]]", "[[Java Release Timeline]]"]
summary: "Java 13 (September 2019) previewed text blocks (JEP 355), refined switch expressions with the yield keyword (JEP 354), added dynamic CDS archives, let ZGC uncommit unused memory and reimplemented the legacy Socket API — a five-JEP release."
created: 2026-11-04
updated: 2026-11-04
---

# Java 13

> [!abstract] In one sentence
> Java 13 is the text-blocks preview — multi-line string literals with automatic indentation stripping — plus `yield` replacing `break value` in switch expressions, and two quiet runtime improvements: dynamic CDS archives and ZGC returning memory to the OS.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A text block strips "incidental" indentation. Which line decides how much is stripped — the first content line, the least-indented one, or the closing `"""`?

## Headline

1. **Text blocks, first preview** (JEP 355): `"""` … `"""`, no escaping of quotes, incidental whitespace removed by the *least-indented line including the closing delimiter*. Finalised in [[Java 15]].
2. **Switch expressions, second preview** (JEP 354): `break value;` becomes `yield value;` so that a `break` inside a block-bodied case is unambiguous. Finalised in [[Java 14]].
3. **Dynamic CDS archives** (JEP 350): `-XX:ArchiveClassesAtExit=app.jsa` dumps the classes your application actually loaded, with no class-list step — the practical form of AppCDS from [[Java 10]].

## Language changes

Both are previews; the final syntax (Java 15 for text blocks, 14 for switch) is what is shown here.

```java
class Java13Language {
    static String query(String table) {
        return """
                SELECT id, amount
                FROM %s
                WHERE status = 'PENDING'
                """.formatted(table);          // formatted() arrived with text blocks (final in 15)
    }

    static int weight(String level) {
        return switch (level) {
            case "ERROR" -> 3;
            case "WARN" -> 2;
            default -> {
                System.out.println("unknown level " + level);
                yield 0;                       // Java 13 replaced `break 0;` with yield
            }
        };
    }

    public static void main(String[] args) {
        System.out.print(query("ledger_entries"));
        System.out.println(weight("DEBUG"));
    }
}
```

## Library & API changes

- `String.stripIndent()`, `translateEscapes()`, `formatted(...)` — added alongside text blocks (preview APIs in 13/14, final in 15). See [[Text Blocks & String Methods]].
- `FileSystems.newFileSystem(Path)` convenience for opening a ZIP/JAR as a file system.
- `ByteBuffer.slice(index, length)` and absolute bulk `get`/`put` methods.
- `javax.security.cert` deprecated; `Socket`/`ServerSocket` reimplemented (JEP 353) on top of NIO so that they could later work with virtual threads — the first step toward [[Virtual Threads]]. The old implementation stayed available behind `-Djdk.net.usePlainSocketImpl` until 15.

## JVM & GC changes

- **ZGC: uncommit unused memory** (JEP 351) — like G1's JEP 346 in [[Java 12]]; `-XX:ZUncommitDelay` controls how long a region stays free before it is returned.
- **Dynamic CDS** (JEP 350) — one JVM run with `-XX:ArchiveClassesAtExit`, then `-XX:SharedArchiveFile=app.jsa` on every start. Typical gains: 10–30% faster startup for a Boot service, more if the classpath is large.
- Legacy Socket API reimplementation (JEP 353) — a hidden foundation for Loom.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 355 | Preview (1st) | Text blocks |
| 354 | Preview (2nd) | Switch expressions with `yield` |

## Removed or deprecated

- `-XX:+UseAppCDS` flag removed (AppCDS is simply on); `javax.security.cert.X509Certificate` deprecated for removal.
- `Runtime.traceInstructions`/`traceMethodCalls` removed.

## Migration notes

Nothing breaks. The one practical reason to know 13 exists is that the switch expression syntax changed between the 12 and 13 previews (`break value` → `yield`), which is why you should never commit preview code.

## Interview questions on this version

**Q1. How does a text block decide how much indentation to strip?**
It finds the minimum indentation across all non-blank content lines *and* the line holding the closing `"""`, and removes that many leading spaces from each line. Moving the closing delimiter left therefore keeps more indentation in the content.

**Q2. Why `yield` and not `break value`?**
`break value` was ambiguous inside a switch expression nested in a loop or an old-style switch — is it breaking the loop or yielding a value? `yield` is a contextual keyword (still legal as a method name), so no existing code broke.

**Q3. What does a text block do with trailing spaces on a line?**
Strips them, which bites when you want a trailing space; use `\s` (added with text blocks) or `\` at end of line to join lines without a newline.

**Q4. Why reimplement `java.net.Socket` in 13?**
The old `PlainSocketImpl` was C code with its own locking and thread-stack-based I/O that could not be parked cheaply. The NIO-based `NioSocketImpl` is simpler, easier to maintain, and — the real motive — able to yield the carrier thread when a virtual thread blocks ([[Java 19]], [[Java 21]]).

**Q5. Dynamic CDS versus the default CDS archive?**
The default archive (JEP 341, [[Java 12]]) covers JDK classes only. Dynamic CDS records the application's own loaded classes at exit and layers them on top of the base archive — no class list, one extra flag.

## The road to text blocks

```mermaid
flowchart LR
    n1["JEP 326 raw string<br/>literals (withdrawn, 12)"] --> n2["JEP 355 text blocks<br/>1st preview (13)"]
    n2 --> n3["JEP 368 2nd preview<br/>new escapes (14)"]
    n3 --> n4["JEP 378 final<br/>Java 15"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 13 — The road to text blocks.excalidraw]]
> [[Java 13 — The road to text blocks.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 12]] — the preview mechanism these features use
### Builds on this
- [[Text Blocks & String Methods]] · [[Switch Expressions & Patterns]]
### Next version
- [[Java 14]] — switch expressions final, records preview, helpful NPEs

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
- [ ] Would a dynamic CDS archive in our base image measurably cut pod startup, and does our rolling-deploy budget care?

Sources: https://openjdk.org/projects/jdk/13/ · https://openjdk.org/jeps/355 · https://openjdk.org/jeps/354 · https://openjdk.org/jeps/350
