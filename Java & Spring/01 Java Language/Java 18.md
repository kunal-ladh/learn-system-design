---
title: Java 18
type: version
category: Java Language
java_version: 18
lts: false
released: "2022-03"
tags: [version, java]
aliases: [JDK 18, Java SE 18]
priority: low
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
related: ["[[Java 17]]", "[[Java 19]]", "[[Java 21]]", "[[Pattern Matching]]", "[[Switch Expressions & Patterns]]", "[[Reflection & Annotations]]", "[[Text Blocks & String Methods]]", "[[Java Release Timeline]]"]
summary: "Java 18 (March 2022, non-LTS) made UTF-8 the default charset everywhere (JEP 400), shipped a zero-config static file server (JEP 408), added {@snippet} to Javadoc (JEP 413), reimplemented core reflection on method handles (JEP 416), deprecated finalization for removal (JEP 421) and ran the second preview of pattern matching for switch — small release, but the UTF-8 change is the one that bites a service that reads files on Windows or in a Docker image with no locale."
created: 2026-11-04
updated: 2026-11-04
---

# Java 18

> [!abstract] In one sentence
> Java 18 is the quiet release after the 17 LTS: its one behaviour change that reaches production is that `Charset.defaultCharset()` is now UTF-8 regardless of the OS locale, and everything else is previews, incubators and a deprecation notice for `finalize()`.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your Boot service runs in a slim Docker image with no `LANG` set. On Java 17 a `new FileReader(path)` of a UTF-8 file with Hindi names returned mojibake; on 18 it is correct. What was the default charset on 17 inside that container, and which three APIs were *already* UTF-8 before 18?

## Headline

1. **UTF-8 by default** (JEP 400) — `file.encoding` defaults to `UTF-8` on every platform; the old locale-dependent behaviour is available with `-Dfile.encoding=COMPAT`, and the OS charset is exposed as the new `native.encoding` system property. `FileReader`, `FileWriter`, `InputStreamReader`, `PrintStream`, `String.getBytes()` without a charset argument all change with it.
2. **Finalization deprecated for removal** (JEP 421) — `Object.finalize()` is on the way out; `--finalization=disabled` lets you test today. Use `Cleaner` or try-with-resources.
3. **Core reflection on method handles** (JEP 416) — `Method.invoke`, `Constructor.newInstance` and `Field` access now sit on `java.lang.invoke`; same API, one implementation, fewer special cases for the JIT. Spring's reflection-heavy startup got slightly cheaper for free.

Also: Simple Web Server (JEP 408, the `jwebserver` tool and `com.sun.net.httpserver.SimpleFileServer`); `{@snippet}` tags in Javadoc (JEP 413); Internet-address resolution SPI (JEP 418, pluggable `InetAddress` lookups — hello, service-mesh DNS); pattern matching for switch second preview (JEP 420); Vector API third incubator (JEP 417); FFM second incubator (JEP 419).

## Language changes

Nothing final. The second preview of pattern matching for `switch` (JEP 420) refined dominance checking and exhaustiveness for sealed hierarchies; guards still used `&&` (the `when` keyword arrived in [[Java 19]]). The code below shows the 17-compatible shape of what 18 was previewing — see [[Java 21]] for the final syntax.

```java
import java.util.*;

sealed interface Shape permits Circle, Square {}
record Circle(double r) implements Shape {}
record Square(double side) implements Shape {}

class Java18Language {
    // What JEP 420 previewed in 18 is a switch over this; on 17 you write the chain.
    static double area(Shape s) {
        if (s instanceof Circle c) return Math.PI * c.r() * c.r();
        if (s instanceof Square q) return q.side() * q.side();
        throw new IllegalStateException("sealed: unreachable");
    }

    public static void main(String[] args) {
        List<Shape> shapes = List.of(new Circle(1), new Square(2));
        System.out.println(shapes.stream().mapToDouble(Java18Language::area).sum() > 7);
    }
}
```

## Library & API changes

- **`Charset.defaultCharset()` is UTF-8** (JEP 400). `System.out`/`System.err` keep using the console charset (`stdout.encoding`, `stderr.encoding` properties) so terminal output does not regress; files and streams change. `Charset.forName(String, Charset fallback)` is new.
- **`SimpleFileServer`** (JEP 408): `jwebserver -p 9000 -d /srv` or `SimpleFileServer.createFileServer(addr, root, OutputLevel.INFO)` — a dev/test tool, explicitly not a production server.
- **Javadoc `{@snippet}`** (JEP 413): inline or `file=` external snippets with `@highlight`, `@replace`, `@link` markup; a `--snippet-path` so examples can be compiled in CI.
- **`InetAddressResolverProvider`** (JEP 418): service-provider interface to replace the JDK's built-in host-name resolution; sidecars and test frameworks use it.
- **`Math.unsignedMultiplyHigh`**, `Duration.isPositive()`, `Thread.sleep(Duration)` is *not* 18 (it is 19). `ObjectInputFilter` tightening continued from [[Java 17]].

```java
import java.nio.charset.*;
import java.nio.file.*;
import java.io.*;
import java.util.*;

class Java18Charset {
    public static void main(String[] args) throws IOException {
        // Pre-18: depended on file.encoding / OS locale. 18+: always UTF-8 unless -Dfile.encoding=COMPAT.
        System.out.println(Charset.defaultCharset());                 // UTF-8 on 18+
        System.out.println(System.getProperty("native.encoding"));    // the OS charset, new property in 18

        Path tmp = Files.createTempFile("j18", ".txt");
        Files.writeString(tmp, "नमस्ते");                           // Files.* was UTF-8 since 11 anyway
        try (Reader r = new FileReader(tmp.toFile())) {               // this one changed meaning in 18
            char[] buf = new char[16];
            int n = r.read(buf);
            System.out.println(new String(buf, 0, n).equals("नमस्ते"));
        }
        // Explicit charset was always the portable answer and still is:
        System.out.println(Arrays.equals("é".getBytes(StandardCharsets.UTF_8), new byte[]{(byte) 0xC3, (byte) 0xA9}));
    }
}
```

## JVM & GC changes

- **Biased locking removed** (deprecated and disabled in 15 by JEP 374; the code was deleted in 18). `-XX:+UseBiasedLocking` is now an unrecognised-option error unless you also pass `-XX:+IgnoreUnrecognizedVMOptions`. Remove it from old Helm values.
- **Reflection via method handles** (JEP 416): fewer reflective-call inflation paths, so warm-up of frameworks that call `Method.invoke` millions of times (Spring, Jackson, Hibernate) behaves more uniformly. `-Djdk.reflect.useDirectMethodHandle=false` restored the old implementation during the transition (removed later).
- **`--finalization=disabled`** (JEP 421) and a JFR event `jdk.FinalizerStatistics` to find classes that still override `finalize()`.
- No GC headline. String deduplication (`-XX:+UseStringDeduplication`, G1-only since 8u20) was reimplemented so it works with Serial, Parallel and ZGC as well; ZGC and Shenandoah gained small concurrency improvements.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 420 | Preview (2nd) | Pattern matching for `switch` — dominance rules tightened, exhaustiveness for sealed/generic types |
| 419 | Incubator (2nd) | Foreign Function & Memory API — renamed `MemorySession`, `NativeSymbol` |
| 417 | Incubator (3rd) | Vector API — ARM SVE support, byte-vector ops |

## Removed or deprecated

- **Deprecated for removal**: `Object.finalize()` and finalization as a mechanism (JEP 421); `Thread.stop`/`suspend`/`resume` remain deprecated-for-removal (they start throwing in [[Java 20]]).
- **Removed**: biased locking implementation; the `-XX:+UseBiasedLocking` flag.
- **`Runtime.exec(String)`** (the single-string, tokenising overload) deprecated — use the `String[]` form.

## Migration notes

Moving 17 → 18 is a half-day job; the only trap is encoding:

1. **Audit charset-less I/O**: `new FileReader(f)`, `new String(bytes)`, `str.getBytes()`, `new PrintWriter(file)`, `Scanner(InputStream)`. On Linux containers with `LANG=C` or `POSIX`, 17 used US-ASCII/ANSI_X3.4-1968 and 18 uses UTF-8 — which is usually a *fix*, but a file written by the old process and read by the new one can double-encode. Make every call explicit with `StandardCharsets.UTF_8`.
2. **Windows developers**: the laptop default was `windows-1252`; test fixtures saved as cp1252 now read wrong on 18. Convert the files, do not set `COMPAT`.
3. **Remove `-XX:+UseBiasedLocking`** from JVM flags.
4. **Grep for `finalize()`** in your own code and in old SDKs; enable `--finalization=disabled` in a staging run and watch for leaked native resources.

## Interview questions on this version

**Q1. What exactly changed with "UTF-8 by default"?**
The *default charset* (`Charset.defaultCharset()`, the `file.encoding` property) is now UTF-8 on every platform instead of being derived from the OS locale. APIs that take an optional charset — `FileReader`, `InputStreamReader`, `String.getBytes()` — follow it. Console streams use `stdout.encoding`, and `Files.readString`/`writeString` were already UTF-8 since 11. `-Dfile.encoding=COMPAT` restores 17 behaviour.

**Q2. Why deprecate finalization rather than fix it?**
`finalize()` runs on an unspecified thread at an unspecified time, can resurrect objects, serialises all finalizable garbage through one finalizer thread, and is a well-known source of leaks and security bugs. `Cleaner` (9) gives the same "run when unreachable" hook without resurrection, and try-with-resources covers the deterministic case. JEP 421 adds `--finalization=disabled` so you can prove nothing depends on it.

**Q3. Does the Simple Web Server replace Tomcat for a small service?**
No. It serves static files only, single-threaded, no TLS, no auth, no config. It replaces `python -m http.server` during development, not an embedded server.

**Q4. What did JEP 416 change for a Spring developer?**
Nothing visible — `Method.invoke` behaves the same. Internally reflective calls are compiled to method handles, so the old "inflation after 15 calls into generated bytecode" machinery is gone, warm-up is more predictable, and the same code path serves hidden classes and records.

**Q5. Is there any language feature in 18?**
No final one. It is the second preview of pattern matching for switch. Interviewers use 18/19/20 to check you know the LTS rhythm: 17 is the baseline, the next things that matter land in 21.

## Preview → final path of the headline language feature

```mermaid
flowchart LR
    n1["17: switch patterns<br/>1st preview (JEP 406)"] --> n2["18: 2nd preview<br/>(JEP 420)"]
    n2 --> n3["19: 3rd preview, when guards<br/>(JEP 427)"]
    n3 --> n4["20: 4th preview<br/>(JEP 433)"]
    n4 --> n5["21 LTS: final<br/>(JEP 441)"]
    n6["18: finalization deprecated<br/>(JEP 421)"] -.-> n7["future: finalization removed"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 18 — Preview → final path of the headline language feature.excalidraw]]
> [[Java 18 — Preview → final path of the headline language feature.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 17]] — the LTS this sits on; sealed classes and the first switch-pattern preview
### Builds on this
- [[Pattern Matching]] · [[Switch Expressions & Patterns]] · [[Reflection & Annotations]] · [[Text Blocks & String Methods]]
### Next version
- [[Java 19]] — virtual threads and record patterns preview; the next LTS is [[Java 21]]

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
- [ ] Which of our base images set `LANG`? If none, what was `Charset.defaultCharset()` on our 17 pods?
- [ ] Do any of our SDK dependencies still override `finalize()` (run with `--finalization=disabled` in staging)?

Sources: https://openjdk.org/projects/jdk/18/ · https://openjdk.org/jeps/400 · https://openjdk.org/jeps/416 · https://openjdk.org/jeps/421
