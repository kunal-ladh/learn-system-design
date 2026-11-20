---
title: Java 27
type: version
category: Java Language
java_version: 27
lts: false
released: "2026-09"
tags: [version, java]
aliases: [JDK 27, Java SE 27]
priority: medium
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 26]]", "[[Java 25]]", "[[Java 24]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[Object Layout & Compact Headers]]", "[[JVM Flags & Tuning]]", "[[Structured Concurrency & Scoped Values]]", "[[Executors & Thread Pools]]", "[[Java Release Timeline]]"]
summary: "Java 27 (15 September 2026, non-LTS, 9 JEPs) made G1 the default collector in every environment including small containers (JEP 523), turned compact object headers on by default (JEP 534), enabled the post-quantum hybrid X25519MLKEM768 key exchange in TLS 1.3 (JEP 527), added in-process JFR data redaction (JEP 536), and continued the previews of Lazy Constants (531, Set.ofLazy), primitive patterns (532), structured concurrency (533, join() throws ExecutionException) and PEM (538, the PEM class and BinaryEncodable) plus the twelfth Vector incubator (537); it removed ThreadPoolExecutor.finalize(), the Graal JIT/JVMCI flags, -noverify, -Xverify:none and -noclassgc."
created: 2026-11-04
updated: 2026-11-04
---

# Java 27

> [!abstract] In one sentence
> Java 27 changes JVM defaults you have been opting into by hand — G1 even on a 1-CPU pod, compact object headers on, post-quantum key exchange in every TLS handshake — and keeps the language previews rolling toward the 29 LTS.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A Boot service runs in a Kubernetes pod with `resources.limits.cpu: 1` and `memory: 1Gi`. On Java 25 the JVM picked a GC for you without any flag. Which GC was it, why, and what changes in your GC logs after moving that pod to 27 with no flag changes?

## Headline

1. **G1 the default GC in all environments** (JEP 523) — the "server-class machine" test (≥ 2 CPUs and ≥ 2 GB) that silently picked **Serial** on small containers is gone; G1 is the default everywhere. Only an explicit `-XX:+UseSerialGC` gets Serial. Rationale: the throughput work in [[Java 24]] (JEP 475) and [[Java 26]] (JEP 522) closed the gap, and pause behaviour on small heaps is far better with G1. See [[Garbage Collection — G1, ZGC, Shenandoah]].
2. **Compact object headers by default** (JEP 534) — the 64-bit header from [[Java 25]] (JEP 519) is now on; `-XX:-UseCompactObjectHeaders` opts out. Every heap shrinks by roughly 10–20% in object-dense workloads with no code change. See [[Object Layout & Compact Headers]].
3. **Post-quantum hybrid key exchange for TLS 1.3** (JEP 527) — `X25519MLKEM768` is enabled and preferred in the JDK's TLS stack: a hybrid of classic X25519 ECDH and ML-KEM-768 ([[Java 24]], JEP 496), so a session is safe unless *both* are broken. Interoperates with Chrome, Cloudflare, OpenSSL 3.5; falls back to X25519 if the peer does not offer it.

Also: JFR in-process data redaction (JEP 536 — redact sensitive event fields, e.g. SQL text or URIs, before they are written to disk); Lazy Constants third preview (JEP 531, adds `Set.ofLazy()`); primitive types in patterns fifth preview (JEP 532); structured concurrency seventh preview (JEP 533 — `join()` now throws `ExecutionException` and the scope carries an exception type parameter); Vector API twelfth incubator (JEP 537); PEM encodings third preview (JEP 538 — a single `PEM` entry class and the `BinaryEncodable` interface). Removals: `ThreadPoolExecutor.finalize()`, `-XX:+UseGraalJIT` and the JVMCI compiler flags, `-noverify`, `-Xverify:none`, `-noclassgc`.

## Language changes

No final language change. The previews refine 25's shapes:

```java
// snippet — JEP 533 structured concurrency, 7th preview: join() declares ExecutionException; scope typed by exception
Profile load(String id) throws InterruptedException, ExecutionException {
    try (var scope = StructuredTaskScope.open()) {
        Subtask<Customer> c = scope.fork(() -> customers.get(id));
        Subtask<Ledger>   l = scope.fork(() -> ledger.get(id));
        scope.join();                                 // 27: throws ExecutionException wrapping the first failure
        return new Profile(c.get(), l.get());
    }
}

// snippet — JEP 531 Lazy Constants, 3rd preview: lazily populated immutable collections
static final Map<String, Pattern> PATTERNS = Map.ofLazy(Set.of("upi", "ifsc"), key -> Pattern.compile(load(key)));
static final Set<Integer> PRIMES_UNDER_100 = Set.ofLazy(() -> sieve(100));   // new in 27

// snippet — JEP 532 primitive patterns, 5th preview (unchanged exactness rules)
String bucket = switch (latencyMs) {
    case long l when l < 100 -> "fast";
    case long l when l < 1_000 -> "slow";
    case long l -> "timeout-ish";
};
```

The compiling block is the 21-compatible equivalent of the lazy-map idiom, which is also how you should write it on any LTS until Lazy Constants ship:

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.regex.*;

class Validators {
    // Java 21: lazy, thread-safe, immutable-after-first-use map of compiled patterns.
    private static final Map<String, String> SOURCES = Map.of("upi", "^[\\w.-]+@[\\w]+$", "ifsc", "^[A-Z]{4}0[A-Z0-9]{6}$");
    private static final ConcurrentMap<String, Pattern> COMPILED = new ConcurrentHashMap<>();

    static Pattern pattern(String key) {
        return COMPILED.computeIfAbsent(key, k -> Pattern.compile(Objects.requireNonNull(SOURCES.get(k), k)));
    }

    public static void main(String[] args) {
        System.out.println(pattern("upi").matcher("kunal@okaxis").matches() + " " + pattern("ifsc").matcher("HDFC0001234").matches());
        System.out.println(COMPILED.size());   // 2 — compiled on demand, cached; 27's Map.ofLazy makes the JIT see them as constants
    }
}
```

## Library & API changes

- **`StructuredTaskScope`** (JEP 533, preview): `join()` throws `ExecutionException`; `StructuredTaskScope<T, R, X extends Throwable>`-style exception typing so a custom `Joiner` can surface a domain exception type; `Subtask.get()` unchanged.
- **Lazy Constants** (JEP 531, preview): `LazyConstant.of(Supplier)`, `List.ofLazy(int, IntFunction)`, `Map.ofLazy(Set, Function)` and the new `Set.ofLazy(Supplier<Set>)`.
- **PEM** (JEP 538, preview): one `java.security.PEM` class with `encode`/`decode` entry points replaces the `PEMEncoder`/`PEMDecoder` pair of 25/26; `BinaryEncodable` is the interface for anything with DER bytes (`Key`, `Certificate`, `CRL`, `EncryptedPrivateKeyInfo`).
- **TLS**: `javax.net.ssl` named groups list now starts with `X25519MLKEM768`; `jdk.tls.namedGroups` lets you reorder or remove it; `SSLSession` exposes the negotiated group through the usual `SSLParameters`.
- **JFR redaction** (JEP 536): `-XX:StartFlightRecording:...` with a redaction configuration, and the `jdk.jfr.Redaction`-style settings so recordings shipped to Datadog or support do not carry PII.
- **`ThreadPoolExecutor.finalize()` removed** — it used to call `shutdown()` when the executor became unreachable (already a no-op since 9's deprecation era); if you relied on GC to shut down pools, you now leak threads *visibly*. Call `shutdown()`/`close()`.

## JVM & GC changes

- **Default GC** (JEP 523): G1 regardless of CPU/memory. For a 1-CPU, 1 GiB pod this means: a concurrent marking thread exists (`-XX:ConcGCThreads` = 1), remembered sets and card tables take a little heap, `MaxGCPauseMillis=200` ergonomics apply, and you stop seeing `Pause Full` as the *only* collection kind. Memory overhead is a few percent of heap; latency is far better. If you deliberately want Serial on tiny sidecars, add `-XX:+UseSerialGC` explicitly.
- **Compact object headers default** (JEP 534): `UseCompactObjectHeaders` = true; implies compressed class pointers; max ~4 M classes; `-XX:-UseCompactObjectHeaders` opts out if a tool misbehaves (JOL-based sizers, old agents that patch object headers).
- **JIT**: `-XX:+UseGraalJIT`, `-XX:+EnableJVMCI` and JVMCI-based compiler plumbing removed from the standard JDK build — Graal as a JIT lives in GraalVM only. HotSpot C1/C2 are the compilers.
- **Verification flags**: `-noverify` and `-Xverify:none` (deprecated since 13) are removed — a JVM started with them fails. Some IDE run configurations and old test scripts added them to shave startup; delete them. `-noclassgc` likewise.
- **TLS handshake size**: the ML-KEM share adds ~1.2 KB to the ClientHello; legacy middleboxes that choke on large hellos were the reason it was opt-in before. `-Djdk.tls.namedGroups=x25519,secp256r1` restores the old behaviour.
- Class-file version 71.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 533 | Preview (7th) | Structured concurrency — `join()` throws `ExecutionException`, exception type parameter |
| 531 | Preview (3rd) | Lazy Constants — `Set.ofLazy()` |
| 532 | Preview (5th) | Primitive types in patterns, `instanceof`, `switch` |
| 538 | Preview (3rd) | PEM encodings — `PEM` class, `BinaryEncodable` |
| 537 | Incubator (12th) | Vector API |

## Removed or deprecated

- **Removed**: `ThreadPoolExecutor.finalize()`; `-XX:+UseGraalJIT` / JVMCI compiler flags; `-noverify`; `-Xverify:none`; `-noclassgc`.
- **Default changes that act like removals**: Serial is no longer chosen by ergonomics (JEP 523); 96-bit object headers are no longer the default (JEP 534).
- **Still on notice**: `sun.misc.Unsafe` memory access (warning), JNI without native-access opt-in (warning), reflective `final` mutation (warning since 26).

## Migration notes

Non-LTS; you would run 27 to preview what the 29 LTS (September 2027) will default to:

1. **Delete `-noverify` / `-Xverify:none`** from every launch script, Dockerfile `JAVA_OPTS`, IDE run config and Gradle `jvmArgs`. The JVM refuses to start otherwise. This is the single most common 27 breakage.
2. **Re-baseline memory on small pods.** G1 on a 1 GiB pod uses slightly more native memory (remembered sets, concurrent threads) than Serial did. If a sidecar-sized service was tuned to the byte, give it ~5% more or pin `-XX:+UseSerialGC`.
3. **Compact headers on**: run the suite; anything using JOL to compute sizes, or agents that assume a 12-byte header, needs updating or `-XX:-UseCompactObjectHeaders`.
4. **TLS**: test against every partner endpoint (NSDL, bank APIs, payment gateways) — a middlebox that drops large ClientHellos surfaces as a handshake timeout. The fix is `jdk.tls.namedGroups` without `X25519MLKEM768` for that client, not globally.
5. **Thread pools**: grep for executors that are created and never shut down; with `finalize()` gone they are plain leaks. `try (var ex = Executors.new...())` since 19.
6. **Graal JIT**: if any service used `-XX:+UseGraalJIT` (unlikely), move to GraalVM's JDK or drop the flag.

## Interview questions on this version

**Q1. Why was Serial ever the default in containers, and why is that over?**
HotSpot's ergonomics called a machine "server-class" at ≥ 2 CPUs and ≥ 2 GB and picked G1 only there; smaller environments got Serial because G1's concurrent threads and data structures were considered overhead. Containers made the small case common and the resulting full-heap stop-the-world pauses surprised people who thought they were on G1. After the throughput improvements of 24 and 26, JEP 523 makes G1 the default everywhere; Serial stays available explicitly.

**Q2. What does a hybrid post-quantum key exchange protect against, and why hybrid?**
"Harvest now, decrypt later": recorded TLS traffic whose ECDH key exchange could be broken by a future quantum computer. `X25519MLKEM768` derives the session secret from *both* an X25519 shared secret and an ML-KEM-768 encapsulated secret, so an attacker must break both. Hybrid because ML-KEM is new and a flaw in it should not make today's sessions weaker than plain X25519.

**Q3. What changes in a heap dump when compact object headers are on?**
Each object's header is 8 bytes instead of 12 (and 16-byte alignment padding often disappears), so instance sizes reported by MAT/JOL drop; the class pointer is encoded in the mark word; identity hash codes have an extra "being computed" state. Tools that hard-code header sizes misreport; the JDK's own `jcmd GC.class_histogram` is correct.

**Q4. Why does `StructuredTaskScope.join()` now throw `ExecutionException`?**
Earlier previews threw a scope-specific unchecked exception or required `throwIfFailed()`. Declaring `ExecutionException` on `join()` makes failure explicit in the method signature — the same contract as `Future.get()` — and the exception type parameter lets a custom `Joiner` propagate a domain exception without wrapping. It also makes the "forgot to check for failure" bug impossible.

**Q5. If we are on 25, what should we take from 27 now?**
Set `-XX:+UseCompactObjectHeaders` explicitly on 25 (it is final there), measure, and keep it. Remove `-noverify` wherever it lingers. Decide consciously about G1 versus Serial on sub-2-CPU pods rather than letting ergonomics choose. Check partner TLS endpoints with `jdk.tls.namedGroups=X25519MLKEM768,x25519` on 24/25 (ML-KEM exists there) to find middlebox problems early. Everything else — structured concurrency, lazy constants, PEM — is still preview and should wait for the 29 LTS.

## Preview → final path of the headline feature

```mermaid
flowchart LR
    n1["9: G1 default on<br/>server-class machines (JEP 248)"] --> n2["24: late barrier<br/>expansion (JEP 475)"]
    n2 --> n3["26: less GC/mutator<br/>synchronisation (JEP 522)"]
    n3 --> n4["27: G1 default in all<br/>environments (JEP 523)"]
    n5["24: compact headers<br/>experimental (JEP 450)"] --> n6["25: final, opt-in<br/>(JEP 519)"]
    n6 --> n7["27: on by default<br/>(JEP 534)"]
    n8["24: ML-KEM primitives<br/>(JEP 496)"] --> n9["27: hybrid TLS 1.3 key<br/>exchange default (JEP 527)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 27 — Preview → final path of the headline feature.excalidraw]]
> [[Java 27 — Preview → final path of the headline feature.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 25]] — compact headers and the JFR/AOT groundwork; [[Java 26]] — G1 throughput, final-field warnings
### Builds on this
- [[Garbage Collection — G1, ZGC, Shenandoah]] · [[Object Layout & Compact Headers]] · [[JVM Flags & Tuning]] · [[Structured Concurrency & Scoped Values]] · [[Executors & Thread Pools]]
### Next version
- Java 28 (March 2027) and the 29 LTS (September 2027) — not yet in this vault; see [[Java Release Timeline]]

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
- [ ] Which of our pods are below 2 CPUs / 2 GB — were they on Serial all along without anyone noticing?
- [ ] Do any of our launch scripts still carry `-noverify` or `-Xverify:none` from a startup-time experiment?
- [ ] Which partner TLS endpoints would we need to test with the ML-KEM ClientHello?

Sources: https://openjdk.org/projects/jdk/27/ · https://www.infoq.com/news/2026/09/java27-released/ · https://howtodoinjava.com/java/java-27-features/ · https://openjdk.org/jeps/523 · https://openjdk.org/jeps/534 · https://openjdk.org/jeps/527
