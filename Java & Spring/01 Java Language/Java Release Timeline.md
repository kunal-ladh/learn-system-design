---
title: Java Release Timeline
type: guide
category: Java Language
tags: [guide, java]
aliases: [Java versions, JDK timeline, LTS schedule]
summary: "One table from Java 8 to Java 27 — release date, LTS flag, the two or three features that matter, support notes — plus the six-month cadence rules and a script for the interview question 'why are you on 17/21 and what would 25 give you'."
related: ["[[Java 8]]", "[[Java 11]]", "[[Java 17]]", "[[Java 21]]", "[[Java 25]]", "[[Java 27]]", "[[Spring Boot 2 to 3 Migration]]", "[[Spring Boot 3 to 4 Migration]]", "[[Core Java Interview Questions]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Java Release Timeline

> [!abstract] In one sentence
> Java ships every March and September; every fourth release since 17 is an LTS (17, 21, 25, 29…), and the LTS line is the only thing a production team upgrades along — the table below tells you what each stop on that line bought and what the stops in between previewed.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Without looking: which version made G1 the default, which one finalised records, which one virtual threads, and which one compact object headers by default? If you hesitated on any, the table is your fix; if you got all four, go straight to the interview script.

## The table

| Version | Released | LTS | Headline features | Support and ecosystem notes |
|---|---|---|---|---|
| [[Java 8]] | 2014-03 | Yes | Lambdas, Streams, `Optional`, `java.time`, default methods, `CompletableFuture`, Metaspace replaces PermGen | Oracle extended support to 2030; still the floor for many Indian enterprises; Spring Boot 2.x's minimum |
| [[Java 9]] | 2017-09 | No | Modules (JEP 261), `jshell`, `List.of`/`Map.of`, private interface methods, Flow API, G1 default (JEP 248), compact strings | The release that broke things (`--illegal-access`, `javax.*` removals began); skipped by nearly everyone |
| [[Java 10]] | 2018-03 | No | `var` (JEP 286), `List.copyOf`, AppCDS, parallel full GC for G1, container-aware ergonomics | First six-month release; container limits finally respected (back-ported to 8u191) |
| [[Java 11]] | 2018-09 | Yes | HTTP Client (JEP 321), `var` in lambdas, `String.isBlank/lines/strip/repeat`, Epsilon GC, ZGC experimental, JFR open-sourced, Java EE/CORBA modules removed | The LTS most teams moved to from 8; JAXB/JAX-WS must be added as dependencies; Boot 2.x happy here |
| [[Java 12]] | 2019-03 | No | Switch expressions preview, `Collectors.teeing`, Shenandoah experimental, JVM constants API | — |
| [[Java 13]] | 2019-09 | No | Text blocks preview, switch expressions 2nd preview, dynamic CDS, ZGC uncommit | — |
| [[Java 14]] | 2020-03 | No | Switch expressions final (JEP 361), records preview (359), `instanceof` patterns preview (305), helpful NPEs (358), CMS removed | `-XX:+UseConcMarkSweepGC` becomes an error |
| [[Java 15]] | 2020-09 | No | Text blocks final (378), sealed preview (360), hidden classes, ZGC and Shenandoah production, Nashorn removed, biased locking disabled | — |
| [[Java 16]] | 2021-03 | No | Records final (395), `instanceof` patterns final (394), strong encapsulation by default (396), Unix-domain sockets, `Stream.toList()` | Illegal reflective access now denied by default |
| [[Java 17]] | 2021-09 | Yes | Sealed classes final (409), switch patterns preview (406), always-strict FP, `RandomGenerator`, `--illegal-access` removed (403), Security Manager deprecated (411) | Spring Boot 3 / Framework 6 baseline (and Boot 4 / Framework 7 baseline); Oracle NFTC free again; vendors support to 2029+ |
| [[Java 18]] | 2022-03 | No | UTF-8 by default (400), simple web server (408), `{@snippet}` (413), reflection on method handles (416), finalization deprecated (421) | — |
| [[Java 19]] | 2022-09 | No | Virtual threads preview (425), record patterns preview (405), `when` guards (427), structured concurrency incubator (428), FFM preview (424) | `Future.resultNow/state`, `ExecutorService` is `AutoCloseable` |
| [[Java 20]] | 2023-03 | No | Scoped values incubator (429); second previews of virtual threads, record patterns; fourth of switch patterns | `Thread.stop/suspend/resume` throw |
| [[Java 21]] | 2023-09 | Yes | Virtual threads final (444), switch patterns (441), record patterns (440), sequenced collections (431), generational ZGC (439), KEM API (452); previews of string templates (430), unnamed patterns (443), unnamed classes (445), scoped values (446), structured concurrency (453) | Spring Boot 3.2 `spring.threads.virtual.enabled`; Kafka 4 clients fine; vendors support to 2031 |
| [[Java 22]] | 2024-03 | No | Unnamed variables `_` final (456), FFM final (454), multi-file source launch (458), G1 region pinning (423); previews of gatherers (461), statements before super (447), class-file API (457) | String templates 2nd preview (459) — then withdrawn |
| [[Java 23]] | 2024-09 | No | Generational ZGC default (474), Markdown doc comments (467), `Unsafe` memory access deprecated (471); previews of primitive patterns (455), module imports (476), flexible constructors (482) | String templates removed; `Thread.suspend/resume` removed |
| [[Java 24]] | 2025-03 | No | Gatherers final (485), class-file API final (484), AOT class loading & linking (483), Security Manager permanently disabled (486), `synchronized` without pinning (491), ML-KEM/ML-DSA (496/497), non-generational ZGC removed (490); compact headers (450) and generational Shenandoah (404) experimental | 24 JEPs — the largest release by count |
| [[Java 25]] | 2025-09 | Yes | Scoped values final (506), module imports (511), compact source files & instance main (512), flexible constructor bodies (513), compact object headers final (519), generational Shenandoah (521), KDF API (510), AOT ergonomics & method profiling (514/515), JFR CPU-time profiling (509); previews of structured concurrency 5th (505), stable values (502), PEM (470), primitive patterns (507); 32-bit x86 removed (503) | Spring Boot 4.0 (Nov 2025) tested and recommended on 25; Kafka 4.2 supports 25; Oracle support to 2033 |
| [[Java 26]] | 2026-03 | No | HTTP/3 in `HttpClient` (517), AOT object caching with any GC (516), G1 throughput (522), "prepare to make final mean final" (500), Applet API removed (504); Lazy Constants 2nd preview (526), structured concurrency 6th (525), PEM 2nd (524), primitive patterns 4th (530) | Run it in CI to catch reflective `final` mutation |
| [[Java 27]] | 2026-09 | No | G1 default in all environments (523), compact object headers by default (534), post-quantum hybrid TLS key exchange (527), JFR in-process redaction (536); Lazy Constants 3rd (531), structured concurrency 7th (533), primitive patterns 5th (532), PEM 3rd (538) | `-noverify`, `-Xverify:none`, `-noclassgc`, Graal JIT flags removed; next LTS is 29 (2027-09) |

## The cadence, and what "LTS" means

Since [[Java 9]] a feature release ships every six months (March, September) and gets exactly six months of public updates from Oracle — the next feature release is its "update". **LTS** is not a JDK property; it is a *vendor* promise to keep back-porting security fixes to that line: Oracle, Eclipse Temurin, Amazon Corretto, Azul, Red Hat, Microsoft, BellSoft each publish their own end dates (typically 8 years for Oracle on 21 and 25; Temurin and Corretto similar but check). The LTS spacing changed from three years (11 → 17) to two years (17 → 21 → 25 → 29).

Three things follow:

1. **Previews are not for production.** A preview feature needs `--enable-preview` at compile *and* run time, its class files are tagged for that exact feature version, and the next release can change or withdraw it (string templates did). Incubator modules (`jdk.incubator.*`) are the same for APIs. Experimental JVM features (`-XX:+UnlockExperimentalVMOptions`) are supported but may change.
2. **A feature "arrives" in an LTS even when it went final earlier.** Gatherers are final in 24 but a team on the LTS line experiences them as "new in 25"; `_` is 22 but "new in 25" for the same reason. In an interview, name the real JEP version if you know it, then the LTS where you used it.
3. **Non-LTS releases are for CI, not for pods.** Running the test suite on 26/27 tells you what will break in 29 (reflective `final` mutation, `-noverify`, `Unsafe`, JNI opt-in) while production stays on 21/25.

```mermaid
flowchart LR
    n8["8 LTS<br/>2014"] --> n11["11 LTS<br/>2018"]
    n11 --> n17["17 LTS<br/>2021"]
    n17 --> n21["21 LTS<br/>2023"]
    n21 --> n25["25 LTS<br/>2025"]
    n25 --> n29["29 LTS<br/>2027"]
    n17 -.->|"18, 19, 20<br/>previews"| n21
    n21 -.->|"22, 23, 24<br/>previews"| n25
    n25 -.->|"26, 27, 28<br/>previews"| n29
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java Release Timeline — The cadence, and what -LTS- means.excalidraw]]
> [[Java Release Timeline — The cadence, and what -LTS- means.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Picking a version for a Spring Boot service

| Boot line | Java baseline | Tested up to | What you give up by staying below the tested maximum |
|---|---|---|---|
| Boot 2.7 (EOL) | 8 | 17–21 | Everything since records; `javax.*`; no virtual threads |
| Boot 3.0–3.1 | 17 | 20–21 | `spring.threads.virtual.enabled` (needs 3.2 + Java 21) |
| Boot 3.2–3.5 | 17 | 21–25 | On 17: virtual threads, sequenced collections, pattern switch; on 21: compact headers, scoped values, AOT cache |
| Boot 4.0–4.1 | 17 | 25–26 | Same as above; Boot 4 itself does not require 21 or 25 but is built and tested on 25 |

See [[Spring Boot 2 to 3 Migration]] and [[Spring Boot 3 to 4 Migration]] for the order of operations — JDK first, then framework, never both in one PR.

## The interview script: "why are you on 17 / 21, and what would 25 give you?"

Interviewers ask this to see whether you own your platform decisions or inherit them. A good answer has three parts: *why the current version is a decision*, *what the next LTS buys concretely for your workload*, and *what the upgrade costs*.

**If you are on 17.** "17 was the Boot 3 baseline when we migrated from Boot 2 in 2023 — that migration was the `javax` → `jakarta` namespace and the `--illegal-access` cleanup, so pairing it with the JDK jump kept the blast radius known. We stayed on 17 because nothing in our p99 was thread-bound: Tomcat's 200 threads were never saturated. What 21 would give us: virtual threads for the S2S callback bursts where requests sit waiting on partner APIs, exhaustive `switch` over our sealed event types so adding an event type is a compile error instead of a silent `default`, and generational ZGC on the latency-sensitive ledger path. Cost: a pinning audit (`synchronized` in old drivers until 24), Hikari re-sizing, Lombok/Byte Buddy bumps — a sprint, not a quarter."

**If you are on 21.** "21 gave us virtual threads under Boot 3.2 and we use them on the services that fan out to partners; we kept G1. 25 would give us compact object headers — 10–20% less heap on the Jackson-heavy consumers, so smaller pods or fewer GCs — plus the AOT cache with method profiles for faster scale-up under HPA, scoped values to carry tenant/trace context into virtual-thread subtasks without `InheritableThreadLocal` copying, and JFR CPU-time profiling that finds hot code wall-clock sampling misses with parked virtual threads. Cost: class-file 69 tooling (Lombok, Byte Buddy, Jacoco, Gradle), `--enable-native-access` for Netty/zstd, and testing compact headers against anything that sizes objects. Boot 4 is built on 25, so it lines up with the Boot 3 → 4 migration anyway."

**If asked about 26/27.** "Non-LTS; we run them in CI only. 26 warns on reflective `final` mutation and 27 flips G1 and compact headers on by default and removes `-noverify` — all things we want to find in CI before the 29 LTS, not in production."

**What they are checking:** that you can name *specific* features with *specific* effects on *your* workload, that you know preview versus final, and that you treat an upgrade as a project with a cost, not as a version bump.

## Related
### Version notes
- [[Java 8]] · [[Java 11]] · [[Java 17]] · [[Java 21]] · [[Java 25]] — the LTS line
- [[Java 18]] · [[Java 19]] · [[Java 20]] · [[Java 22]] · [[Java 23]] · [[Java 24]] · [[Java 26]] · [[Java 27]] — the previews between
### Builds on this
- [[Spring Boot 2 to 3 Migration]] · [[Spring Boot 3 to 4 Migration]] · [[Core Java Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Say the LTS line and one headline per LTS from memory, then the two or three previews between each pair that became final in the next one.

### Mastery checklist
- [ ] I can list the LTS versions with years and one headline each
- [ ] I can say which release finalised: records, sealed, switch patterns, virtual threads, scoped values, compact headers
- [ ] I can explain preview versus incubator versus experimental
- [ ] I can deliver the "why 17/21, what would 25 give you" answer in under two minutes
- [ ] I can name the three tooling bumps a 21 → 25 upgrade needs

## Open questions
- [ ] What are the exact vendor support end dates for the JDK build we ship (Temurin? Corretto?) on 17 and 21?
- [ ] Which of our services would benefit most from 25 — and is that the same service that is first in the Boot 4 migration order?

Sources: https://openjdk.org/projects/jdk/25/ · https://openjdk.org/projects/jdk/26/ · https://openjdk.org/projects/jdk/27/ · https://www.oracle.com/news/announcement/oracle-releases-java-26-2026-03-17/ · https://www.infoq.com/news/2026/09/java27-released/ · https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes
