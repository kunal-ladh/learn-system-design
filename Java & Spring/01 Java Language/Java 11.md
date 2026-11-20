---
title: Java 11
type: version
category: Java Language
java_version: 11
lts: true
released: "2018-09"
tags: [version, java]
aliases: [JDK 11, Java SE 11]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Text Blocks & String Methods]]", "[[var & Local Type Inference]]", "[[Modules (JPMS)]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[Java 8]]", "[[Java 9]]", "[[Java 17]]", "[[Java Release Timeline]]"]
summary: "Java 11 (September 2018, LTS) is the version most teams jumped to from 8: a standard HTTP client (JEP 321), var in lambda parameters, String.isBlank/lines/strip/repeat, Files.readString, Epsilon and experimental ZGC, open-sourced Flight Recorder, single-file source launch — and the removal of the Java EE and CORBA modules that broke JAXB users."
created: 2026-11-04
updated: 2026-11-04
---

# Java 11

> [!abstract] In one sentence
> Java 11 is "Java 9 and 10 with long-term support": the HTTP client goes standard, `String` and `Files` grow the helpers everyone wanted, Flight Recorder becomes free, ZGC appears as an experiment — and `javax.xml.bind` disappears, which is the one thing that actually broke during the 8-to-11 migration.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `" ".isEmpty()` is `false`. Java 11 added `isBlank()`. Which Unicode definition of whitespace does `strip()` use that `trim()` does not, and why did that need a new method rather than a fix?

## Headline

1. **Standard HTTP client** (JEP 321): `java.net.http.HttpClient` — HTTP/1.1 and HTTP/2, synchronous and `CompletableFuture`-based asynchronous APIs, WebSocket; the `HttpURLConnection` era ends.
2. **Removal of Java EE and CORBA modules** (JEP 320): `java.xml.bind` (JAXB), `java.xml.ws`, `java.activation`, `java.corba`, `java.transaction` and `java.se.ee` are gone — you add them as Maven dependencies now.
3. **Flight Recorder open-sourced** (JEP 328) and **ZGC experimental** (JEP 333): production-grade profiling for free, and the first look at a concurrent collector with sub-10 ms pauses on multi-terabyte heaps.

Also: `var` in lambda parameters (JEP 323), single-file source launch (JEP 330), Epsilon no-op GC (JEP 318), nest-based access control (JEP 181), TLS 1.3 (JEP 332), ChaCha20-Poly1305 (JEP 329), Curve25519/448 (JEP 324), low-overhead heap profiling (JEP 331), dynamic class-file constants (JEP 309), Nashorn and Pack200 deprecated (JEP 335, 336).

## Language changes

Only one: **`var` for lambda parameters** (JEP 323). The point is not brevity — `(var x, var y) -> x + y` is longer than `(x, y) -> x + y` — but that you can now attach annotations to inferred lambda parameters: `(@NonNull var x) -> …`. All-or-nothing: you cannot mix `var` and explicit types in one lambda. See [[var & Local Type Inference]].

```java
import java.util.function.*;

class Java11Language {
    public static void main(String[] args) {
        BiFunction<Integer, Integer, Integer> add = (var a, var b) -> a + b;   // Java 11
        System.out.println(add.apply(2, 3));
    }
}
```

## Library & API changes

**String**: `isBlank()`, `lines()` (a lazy `Stream<String>` split on line terminators), `strip()`/`stripLeading()`/`stripTrailing()` (Unicode-aware, unlike `trim()` which only removes code points ≤ U+0020), `repeat(int)`. See [[Text Blocks & String Methods]].

**Files and Path**: `Files.readString`, `Files.writeString`, `Path.of(...)` (same as `Paths.get`), `Files.isSameFile`.

**Collections and functional**: `Collection.toArray(IntFunction)` (`list.toArray(String[]::new)`), `Predicate.not(...)` (`stream.filter(Predicate.not(String::isBlank))`), `Optional.isEmpty()`.

**HTTP client** (JEP 321): builder-style request/response, `BodyHandlers.ofString()`, `sendAsync` returning `CompletableFuture<HttpResponse<T>>`, HTTP/2 multiplexing by default, connection pooling built in. Spring's `RestClient`/`WebClient` can sit on top of it via `JdkClientHttpRequestFactory` — see *HTTP Clients — RestClient, WebClient, RestTemplate* in the Spring folder.

**Single-file launch** (JEP 330): `java Hello.java` compiles in memory and runs. Handy for a 20-line reproduction script; extended to multi-file programs in [[Java 22]].

```java
import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.*;
import java.util.function.Predicate;
import java.util.stream.*;

class Java11Api {
    static HttpRequest build(String base, String path) {
        return HttpRequest.newBuilder(URI.create(base + path))
                .timeout(Duration.ofSeconds(2))
                .header("Accept", "application/json")
                .GET()
                .build();                             // nothing is sent until client.send(...)
    }

    public static void main(String[] args) {
        HttpClient client = HttpClient.newBuilder()
                .connectTimeout(Duration.ofMillis(500))
                .version(HttpClient.Version.HTTP_2)
                .build();
        HttpRequest req = build("https://example.invalid", "/health");
        System.out.println(req.uri() + " " + client.version());

        String log = "  ok\n\n  ERROR lag=120\n WARN rebalance ";
        List<String> interesting = log.lines()
                .map(String::strip)
                .filter(Predicate.not(String::isBlank))
                .filter(l -> !l.startsWith("ok"))
                .collect(Collectors.toList());
        System.out.println(interesting);                      // [ERROR lag=120, WARN rebalance]
        String[] arr = interesting.toArray(String[]::new);    // Java 11 toArray(IntFunction)
        System.out.println(arr.length + " " + "-".repeat(5) + " " + Optional.empty().isEmpty());
    }
}
```

## JVM & GC changes

- **ZGC experimental** (JEP 333): a concurrent, region-based, compacting collector using coloured pointers and load barriers; pause times independent of heap size. Experimental in 11, production in [[Java 15]], generational in [[Java 21]].
- **Epsilon** (JEP 318): allocates and never collects. For benchmarking allocation cost and for short-lived jobs where you would rather die than pause — not for your services.
- **Flight Recorder** (JEP 328): `-XX:StartFlightRecording=duration=60s,filename=rec.jfr` with ~1% overhead; the data behind Mission Control and, later, the JFR streaming API in [[Java 14]]. See [[Memory Leaks & Profiling]].
- **Low-overhead heap profiling** (JEP 331) via JVMTI sampling — what async-profiler's allocation mode builds on.
- **Nest-based access control** (JEP 181): inner classes can access each other's private members directly instead of via synthetic `access$000` bridge methods, which also fixes reflection-vs-javac inconsistencies.
- Improved AArch64 intrinsics (JEP 315) — relevant now that Graviton nodes are common on AWS.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 333 | Experimental | ZGC, behind `-XX:+UnlockExperimentalVMOptions -XX:+UseZGC` |
| 318 | Experimental | Epsilon GC |

No language previews — the preview mechanism (JEP 12) starts in [[Java 12]].

## Removed or deprecated

- **Removed**: `java.xml.bind`, `java.xml.ws`, `java.xml.ws.annotation`, `java.activation`, `java.corba`, `java.transaction`, `java.se.ee` (JEP 320). JavaFX unbundled (now OpenJFX). Java Mission Control unbundled. `com.sun.awt.AWTUtilities`, `Thread.destroy()`, `Thread.stop(Throwable)`.
- **Deprecated for removal**: Nashorn (JEP 335), Pack200 (JEP 336).
- Oracle JDK 11 is no longer free for commercial production use (Oracle later relaxed this for 17+ under the NFTC licence) — which is why Temurin, Corretto, Zulu and Liberica exist.

## Migration notes

1. **JAXB**: `javax.xml.bind` classes vanish at runtime with `ClassNotFoundException`; add `jakarta.xml.bind:jakarta.xml.bind-api` plus an implementation (`org.glassfish.jaxb:jaxb-runtime`). Same for `javax.annotation.PostConstruct` → `jakarta.annotation-api` (Spring 5 handles `@PostConstruct` through its own annotation processing, so Boot 2 services rarely noticed).
2. Everything from [[Java 9]]'s list: `--add-opens`, version strings, GC logging flags, internal APIs.
3. Upgrade Lombok, Mockito, Byte Buddy, Hibernate, Jackson — the versions that first supported 11 are from late 2018.
4. `-XX:+UseConcMarkSweepGC` still works in 11 (CMS was removed in 14). If you are on CMS, 11 is the last stop before you must choose G1 or ZGC.
5. Container awareness (`UseContainerSupport`, default on since 10 and backported to 8u191) — the JVM finally sizes its heap from cgroup limits, so `-Xmx` percentages (`MaxRAMPercentage`) become usable in Kubernetes.

## Interview questions on this version

**Q1. Why did Java 11 remove JAXB and friends instead of keeping them?**
Those modules were Java EE technologies maintained outside the JDK (JSRs with their own release trains), had been superseded by Jakarta EE, and bloated `java.base`'s dependency graph. Removing them from the platform let them evolve independently; the price was a `ClassNotFoundException` for everyone who used them transitively.

**Q2. `trim()` versus `strip()`?**
`trim()` removes characters with code points ≤ U+0020 (ASCII control and space). `strip()` uses `Character.isWhitespace`, so it also removes Unicode spaces such as U+2003 (em space) — but not U+00A0 (non-breaking space), which is deliberately non-breaking. They could not change `trim()` without breaking behaviour.

**Q3. HTTP/2 in the new client — what changes for a caller?**
Nothing in the API; the client negotiates HTTP/2 via ALPN when TLS is used and multiplexes requests over one connection, which helps fan-out to the same host. Over plain `http://` it starts with HTTP/1.1 and upgrades only if the server agrees.

**Q4. What is ZGC's core idea in one breath?**
All heavy work (marking, relocation) runs concurrently with the application; the JVM inserts a load barrier on reference reads that checks metadata bits ("colours") in the pointer and fixes up the reference if the object moved. Pauses are bounded by root scanning, not heap size.

**Q5. What made 11 the version to migrate to, rather than 9 or 10?**
Support. 9 and 10 each had six months of updates; 11 is LTS with years of free updates from several vendors and the first LTS after 8. Nobody wanted the migration pain of modules twice.

## The road to the HTTP client

```mermaid
flowchart LR
    n1["Java 1.1:<br/>HttpURLConnection"] --> n2["JEP 110 incubator<br/>jdk.incubator.httpclient (9)"]
    n2 --> n3["Java 10: API<br/>reshaped in incubator"]
    n3 --> n4["JEP 321 standard<br/>java.net.http (11)"]
    n4 --> n5["Java 21: HttpClient<br/>is AutoCloseable"]
    n5 --> n6["Java 26 (JEP 517):<br/>HTTP/3"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 11 — The road to the HTTP client.excalidraw]]
> [[Java 11 — The road to the HTTP client.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 9]] · [[Java 10]] — 11 ships their features with support
### Builds on this
- [[Text Blocks & String Methods]] · [[var & Local Type Inference]] · [[Modules (JPMS)]]
- [[Garbage Collection — G1, ZGC, Shenandoah]] · [[Memory Leaks & Profiling]] · [[CompletableFuture]]
### Next version
- [[Java 12]] — switch expressions preview; the LTS successor is [[Java 17]]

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
- [ ] When we moved from 8 to 11, what actually broke — JAXB, a reflection hack, GC flags — and is that written down anywhere for the next migration?
- [ ] Have I ever opened a `.jfr` recording from one of our pods?

Sources: https://openjdk.org/projects/jdk/11/ · https://openjdk.org/jeps/321 · https://openjdk.org/jeps/320 · https://openjdk.org/jeps/333 · https://openjdk.org/jeps/328
