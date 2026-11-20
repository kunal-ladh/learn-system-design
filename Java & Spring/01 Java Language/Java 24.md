---
title: Java 24
type: version
category: Java Language
java_version: 24
lts: false
released: "2025-03"
tags: [version, java]
aliases: [JDK 24, Java SE 24]
priority: low
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
related: ["[[Java 23]]", "[[Java 25]]", "[[Java 21]]", "[[Streams API]]", "[[Virtual Threads]]", "[[Object Layout & Compact Headers]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[JVM Flags & Tuning]]", "[[Java Release Timeline]]"]
summary: "Java 24 (March 2025, non-LTS, 24 JEPs) finalised stream gatherers (JEP 485) and the Class-File API (JEP 484), introduced the AOT cache for class loading and linking (JEP 483), let virtual threads block inside synchronized without pinning (JEP 491), permanently disabled the Security Manager (JEP 486), removed non-generational ZGC (JEP 490), added quantum-resistant ML-KEM and ML-DSA (JEP 496/497), and shipped compact object headers (JEP 450) and generational Shenandoah (JEP 404) as experimental — the dress rehearsal for 25."
created: 2026-11-04
updated: 2026-11-04
---

# Java 24

> [!abstract] In one sentence
> Java 24 is where the three features you will actually use on 25 landed in their final form — gatherers, pin-free `synchronized` for virtual threads and the first AOT cache — and where the JDK stopped carrying the Security Manager, the old ZGC and 32-bit Windows.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Project Leyden's AOT cache (JEP 483) promises faster Boot startup. CDS already archived *loaded* classes since Java 10. What extra work does "class loading **and linking**" cache that CDS could not, and why does that need a training run of your actual application?

## Headline

1. **Stream gatherers final** (JEP 485) — `Stream.gather(Gatherer)` with `Gatherers.windowFixed`, `windowSliding`, `fold`, `scan`, `mapConcurrent`. Custom intermediate operations without a `Spliterator`. See [[Streams API]].
2. **Virtual threads: `synchronized` without pinning** (JEP 491) — a virtual thread blocking on a monitor (`synchronized`, `Object.wait`) now unmounts; the lock is tracked by the virtual thread, not the carrier. The main 21-era reason to rewrite `synchronized` to `ReentrantLock` disappears. Native frames still pin.
3. **Ahead-of-time class loading & linking** (JEP 483) — `-XX:AOTMode=record -XX:AOTConfiguration=app.aotconf` during a training run, `-XX:AOTMode=create -XX:AOTCache=app.aot`, then `-XX:AOTCache=app.aot` at runtime: classes arrive loaded *and linked*, cutting startup of a Boot app noticeably (Oracle quotes ~40% on a Spring PetClinic). Project Leyden's first deliverable; extended in [[Java 25]] and [[Java 26]].

Also final: Class-File API (JEP 484); permanently disable the Security Manager (JEP 486); ZGC non-generational mode removed (JEP 490); ML-KEM key encapsulation (JEP 496) and ML-DSA signatures (JEP 497); late barrier expansion for G1 (JEP 475 — smaller C2 compiled code, better throughput); link run-time images without JMODs (JEP 493, smaller JDK images); remove Windows 32-bit x86 port (JEP 479); deprecate 32-bit x86 for removal (JEP 501); prepare to restrict JNI (JEP 472, warnings); warn on `Unsafe` memory access (JEP 498). Experimental: compact object headers (JEP 450), generational Shenandoah (JEP 404). Previews: scoped values 4th (487), structured concurrency 4th (499), primitive patterns 2nd (488), flexible constructor bodies 3rd (492), module imports 2nd (494), simple source files 4th (495), KDF API (478); Vector API 9th incubator (489).

## Language changes

No final language change. Gatherers are a library feature but change how you write pipelines, so the compiling block is a Java 21 hand-rolled version of `windowFixed` next to the 24 snippet.

```java
import java.util.*;
import java.util.stream.*;

record Order(String id, long paise) {}

class Java24WindowContrast {
    // Java 21: batch a stream of orders into chunks of n for a bulk insert — by index.
    static List<List<Order>> batches(List<Order> orders, int n) {
        return IntStream.range(0, (orders.size() + n - 1) / n)
                .mapToObj(i -> orders.subList(i * n, Math.min(orders.size(), (i + 1) * n)))
                .toList();
    }

    // Java 21: running balance (what Gatherers.scan does), needs a mutable holder
    static List<Long> runningTotal(List<Order> orders) {
        long[] acc = {0};
        return orders.stream().map(o -> acc[0] += o.paise()).toList();
    }

    public static void main(String[] args) {
        List<Order> orders = List.of(new Order("a", 10), new Order("b", 20), new Order("c", 30), new Order("d", 40), new Order("e", 50));
        System.out.println(batches(orders, 2).size() + " " + runningTotal(orders));   // 3 [10, 30, 60, 100, 150]
    }
}
```

```java
// snippet — Java 24 (JEP 485): same two pipelines with gatherers, no index arithmetic, works on infinite streams
List<List<Order>> batches = orders.stream().gather(Gatherers.windowFixed(2)).toList();
List<Long> running = orders.stream().gather(Gatherers.scan(() -> 0L, (acc, o) -> acc + o.paise())).toList();
// custom: deduplicate by key, keeping the first occurrence, as an intermediate op
Gatherer<Order, Set<String>, Order> distinctById = Gatherer.ofSequential(
        HashSet::new,
        (seen, o, downstream) -> seen.add(o.id()) ? downstream.push(o) : true);
// bounded parallel fan-out while preserving order — a thread-pool-free `map` over I/O calls
List<Customer> customers = ids.stream().gather(Gatherers.mapConcurrent(8, customerClient::get)).toList();
```

## Library & API changes

- **`java.util.stream.Gatherer` / `Gatherers`** final: `Gatherer.of`, `ofSequential`, `Integrator.of` / `ofGreedy`, `Downstream.push` returns `false` to short-circuit; `mapConcurrent(n, fn)` runs `fn` on virtual threads with at most `n` in flight and preserves order.
- **`java.lang.classfile`** final (JEP 484): `ClassFile.of().parse(bytes)`, `ClassModel`, `CodeBuilder`, transforms. ASM is still in `java.base` for the JDK's own use but is no longer the only option.
- **`javax.crypto.KEM` with `ML-KEM`** (JEP 496), **`Signature` with `ML-DSA`** (JEP 497) — FIPS 203/204; TLS integration follows in [[Java 27]]. **`javax.crypto.KDF`** preview (JEP 478, HKDF).
- **`System.setSecurityManager`** throws `UnsupportedOperationException` always; `-Djava.security.manager=allow` is an error (JEP 486). `AccessController.doPrivileged` and `Policy` remain as degraded no-ops for source compatibility.
- **`sun.misc.Unsafe` memory access** prints a warning on first use (JEP 498): `--sun-misc-unsafe-memory-access=allow|warn|debug|deny` controls it. **JNI**: `--illegal-native-access=warn` is the default (JEP 472) — a `System.loadLibrary` in an unnamed module warns unless `--enable-native-access=ALL-UNNAMED`.
- **`ScopedValue`** 4th preview drops `callWhere`/`runWhere`; `StructuredTaskScope` 4th preview is the last with the `ShutdownOnFailure` design.

## JVM & GC changes

- **AOT cache** (JEP 483): a superset of CDS (`-XX:SharedArchiveFile` still works) that also records *linking* — verification, resolution of constant-pool entries, lambda metafactory call sites. Requires the same JDK build, same classpath, same `--add-opens` set at run time as at training; a mismatch silently disables the cache (log with `-Xlog:aot` or `-Xlog:cds`).
- **Compact object headers, experimental** (JEP 450): `-XX:+UnlockExperimentalVMOptions -XX:+UseCompactObjectHeaders` shrinks the header from 96 to 64 bits (mark word + compressed class pointer merged), ~10–20% less heap for small-object-heavy workloads. Final in [[Java 25]], default in [[Java 27]]. See [[Object Layout & Compact Headers]].
- **Generational Shenandoah, experimental** (JEP 404): `-XX:+UseShenandoahGC -XX:ShenandoahGCMode=generational`; final in [[Java 25]].
- **ZGC non-generational removed** (JEP 490): `-XX:±ZGenerational` is now an obsolete flag — the JVM warns and ignores it in 24, and once it is fully removed in a later release it becomes a startup error unless `-XX:+IgnoreUnrecognizedVMOptions` is set. Clean the charts now.
- **G1 late barrier expansion** (JEP 475): C2 emits G1's write barriers late in compilation, reducing compiled-code size and compile time; no flag, pure win.
- **Virtual threads** (JEP 491): `Object.wait()`/`notify` and `synchronized` no longer pin; `jdk.VirtualThreadPinned` events now essentially only come from native frames and class initialisers.
- Class-file version 68. `jlink` works without the `jmods` directory (JEP 493) — distro JDKs shrink by ~25%.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 487 | Preview (4th) | Scoped values — final in 25 |
| 499 | Preview (4th) | Structured concurrency — redesigned in 25 |
| 488 | Preview (2nd) | Primitive types in patterns |
| 492 | Preview (3rd) | Flexible constructor bodies — final in 25 |
| 494 | Preview (2nd) | Module import declarations — final in 25 |
| 495 | Preview (4th) | Simple source files and instance `main` — final in 25 |
| 478 | Preview (1st) | Key Derivation Function API — final in 25 |
| 489 | Incubator (9th) | Vector API |
| 450 | Experimental | Compact object headers |
| 404 | Experimental | Generational Shenandoah |

## Removed or deprecated

- **Removed**: Security Manager functionality (JEP 486 — the classes stay, nothing can be enabled); Windows 32-bit x86 port (JEP 479); non-generational ZGC (JEP 490).
- **Deprecated for removal**: the 32-bit x86 port (JEP 501, removed in 25); `sun.misc.Unsafe` memory access now warns (JEP 498); JNI without `--enable-native-access` warns (JEP 472).
- **Behaviour change**: a `-Djava.security.manager=...` JVM option other than `disallow` makes the JVM exit at startup — old Tomcat/Elasticsearch-style launch scripts fail loudly.

## Migration notes

1. Non-LTS; six months of updates. The point of 24 is to *rehearse* the 25 move: run the test suite with `--sun-misc-unsafe-memory-access=deny` and `--illegal-native-access=deny` to find the libraries that will break later.
2. **Security Manager**: anything that calls `System.setSecurityManager` or ships `-Djava.security.manager` dies. Old sandboxes for scripting engines (Groovy/Nashorn-era), some Elasticsearch clients' bootstrap checks.
3. **ZGC flags**: remove `±ZGenerational`.
4. **Gatherers** can replace hand-rolled batching in Kafka consumers and bulk-upsert code; `mapConcurrent` can replace a `CompletableFuture.allOf` fan-out over HTTP calls — but it starts virtual threads, so the pinning audit from [[Java 21]] applies (and is mostly moot after JEP 491).
5. **AOT cache in a container**: training run must happen in the same image and the cache file must be baked into the image (`-XX:AOTCache` path inside the layer); Boot 3.3+ `spring-boot:process-aot` is a *different* AOT (Spring's build-time bean definitions) — they compose.

## Interview questions on this version

**Q1. How does `Gatherers.mapConcurrent(8, fn)` differ from `parallelStream().map(fn)`?**
`mapConcurrent` bounds concurrency to 8 regardless of core count, runs `fn` on *virtual* threads (so it is for blocking I/O, not CPU work), preserves encounter order, and propagates the first exception while cancelling the rest. `parallelStream` uses the common `ForkJoinPool` sized to cores, is for CPU-bound work, and blocking inside it starves every other parallel stream in the JVM.

**Q2. What did JEP 491 change in the JVM, in one sentence each for 21 and 24?**
21: a monitor was owned by the *carrier* thread, so a virtual thread blocked inside `synchronized` could not unmount without losing its lock — it pinned. 24: monitors are owned by the virtual thread itself, the JVM tracks the ownership in the virtual thread's state, so it can unmount while holding or waiting for a monitor and be remounted on any carrier.

**Q3. CDS versus the AOT cache?**
CDS archives the parsed form of classes so loading skips parsing and verification is partly pre-done. The AOT cache (JEP 483) additionally caches *linking*: resolved constant-pool references, invokedynamic call sites (lambdas, string concat), and method handles. That is why it needs a training run of *your* app — it records which call sites actually resolved — and why 25 adds method profiles (JEP 515) and 26 adds cached heap objects for every GC (JEP 516).

**Q4. Why was the Security Manager removed rather than fixed?**
It was designed to sandbox applets — untrusted code in a trusted JVM — a model nobody uses; it imposed a cost on every library (`doPrivileged` blocks, permission checks), rarely worked as a real security boundary, and blocked JDK evolution. Modern isolation is the OS/container boundary. JEP 411 (17) deprecated it; JEP 486 (24) disables it permanently; classes remain only so old code compiles.

**Q5. What are ML-KEM and ML-DSA and why in 24?**
NIST's post-quantum standards (FIPS 203 key encapsulation, FIPS 204 signatures), published August 2024. Java 24 provides the primitives through the standard `KEM`, `KeyPairGenerator`, `Signature` APIs so libraries can start "harvest-now-decrypt-later" defences; [[Java 27]] turns on the hybrid `X25519MLKEM768` TLS 1.3 key exchange by default.

## Preview → final path of the headline feature

```mermaid
flowchart LR
    n1["22: gatherers<br/>1st preview (JEP 461)"] --> n2["23: 2nd preview<br/>(JEP 473)"]
    n2 --> n3["24: final<br/>(JEP 485)"]
    n4["10: AppCDS<br/>(JEP 310)"] --> n5["13: dynamic CDS<br/>(JEP 350)"]
    n5 --> n6["19: auto CDS archive<br/>-XX:+AutoCreateSharedArchive"]
    n6 --> n7["24: AOT cache, loading<br/>and linking (JEP 483)"]
    n7 --> n8["25: AOT ergonomics and<br/>method profiles (514, 515)"]
    n8 --> n9["26: AOT object caching<br/>any GC (JEP 516)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 24 — Preview → final path of the headline feature.excalidraw]]
> [[Java 24 — Preview → final path of the headline feature.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 23]] — generational ZGC default, `Unsafe` deprecation; [[Java 21]] — virtual threads, the pinning problem
### Builds on this
- [[Streams API]] · [[Virtual Threads]] · [[Object Layout & Compact Headers]] · [[Garbage Collection — G1, ZGC, Shenandoah]] · [[JVM Flags & Tuning]]
### Next version
- [[Java 25]] — the LTS that packages all of this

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
- [ ] What is our Boot service's cold start today (Facets rollout, HPA scale-up)? Is 40% off the JVM part of it worth a training-run stage in CI?
- [ ] Which fan-out code (`CompletableFuture.allOf` over client calls) could become `mapConcurrent`?

Sources: https://openjdk.org/projects/jdk/24/ · https://openjdk.org/jeps/485 · https://openjdk.org/jeps/491 · https://openjdk.org/jeps/483 · https://openjdk.org/jeps/486 · https://openjdk.org/jeps/450 · https://openjdk.org/jeps/490
