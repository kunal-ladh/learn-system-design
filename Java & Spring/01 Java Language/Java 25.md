---
title: Java 25
type: version
category: Java Language
java_version: 25
lts: true
released: "2025-09"
tags: [version, java]
aliases: [JDK 25, Java SE 25]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 21]]", "[[Java 24]]", "[[Java 26]]", "[[Java 27]]", "[[Structured Concurrency & Scoped Values]]", "[[Virtual Threads]]", "[[Object Layout & Compact Headers]]", "[[Modules (JPMS)]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[Spring Boot 4.0 — What Changed]]", "[[Spring Boot 3 to 4 Migration]]", "[[Java Release Timeline]]"]
summary: "Java 25 (16 September 2025, LTS, 18 JEPs) finalised scoped values (JEP 506), module import declarations (511), compact source files and instance main methods (512), flexible constructor bodies (513), compact object headers (519), generational Shenandoah (521) and the KDF API (510); extended the AOT cache with command-line ergonomics (514) and method profiling (515); added JFR CPU-time profiling (509), cooperative sampling (518) and method timing (520); previewed PEM encodings (470), stable values (502), primitive patterns (507) and the fifth structured-concurrency redesign (505); removed the 32-bit x86 port (503) — it is the LTS Spring Boot 4 was built against and your next upgrade target after 21."
created: 2026-11-04
updated: 2026-11-04
---

# Java 25

> [!abstract] In one sentence
> Java 25 is the LTS that makes the post-21 work safe to adopt: scoped values and flexible constructors are final, compact object headers can cut heap by a fifth with one flag, the AOT cache is usable from the command line, and JFR finally profiles CPU time — while structured concurrency, the feature everyone expected, is still a preview with a new API.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Compact object headers shrink every object by 4 bytes (from 12 to 8 header bytes with compressed class pointers). Estimate: for a `HashMap<String, Long>` with one million entries, roughly how many objects exist and how much heap does the flag save? Then say why a Kafka consumer deserialising JSON benefits more than a service holding a few big byte arrays.

## Headline

1. **Scoped values final** (JEP 506) — `ScopedValue<T>`, `ScopedValue.where(K, v).run(...)` / `.call(...)` / `.get()`; immutable per-extent context inherited by `StructuredTaskScope` subtasks. The `ThreadLocal` replacement for request context on virtual threads. See [[Structured Concurrency & Scoped Values]].
2. **Compact object headers final** (JEP 519) — `-XX:+UseCompactObjectHeaders` (opt-in; default from [[Java 27]]) packs mark word and class pointer into 64 bits. Typical heap reduction 10–20%, measurable throughput gain from better cache density. See [[Object Layout & Compact Headers]].
3. **Language quality-of-life final** — flexible constructor bodies (JEP 513): statements and field assignments before `super(...)`; module import declarations (JEP 511): `import module java.base;`; compact source files and instance `main` (JEP 512): `void main() { IO.println("hi"); }` with `java.lang.IO`.

Also final: Key Derivation Function API (JEP 510, `javax.crypto.KDF` with HKDF); generational Shenandoah (JEP 521); AOT command-line ergonomics (JEP 514, `-XX:AOTCacheOutput=app.aot` does record+create in one run) and AOT method profiling (JEP 515, the cache carries JIT profiles so the app reaches peak faster); JFR CPU-time profiling on Linux (JEP 509, experimental), JFR cooperative sampling (JEP 518), JFR method timing and tracing (JEP 520); remove the 32-bit x86 port (JEP 503). Previews: PEM encodings of cryptographic objects (JEP 470), stable values (JEP 502), primitive types in patterns 3rd (JEP 507), structured concurrency 5th (JEP 505, redesigned); Vector API 10th incubator (JEP 508).

## Language changes

**Flexible constructor bodies (JEP 513).** A constructor body has a *prologue* (before the explicit `this(...)`/`super(...)` call) and an *epilogue*. In the prologue you may validate arguments, compute values, and **assign the class's own fields** — but not read `this`, call instance methods or pass `this` anywhere. This fixes the classic bug where a superclass constructor calls an overridden method that reads a subclass field still at its default.

**Module import declarations (JEP 511).** `import module M;` imports every package exported by `M` and by modules it `requires transitive`. `java.base` covers the everyday packages; `java.se` covers the whole platform. Ambiguities are compile errors fixed with a single-type import.

**Compact source files and instance main (JEP 512).** A file with top-level methods is an implicit final class; `main` may be an instance method, non-public, and parameterless; `java.lang.IO` offers `println`, `print`, `readln`; compact files implicitly `import module java.base`. For scripts, teaching and interview scratch files — not for services.

The compiling block shows the Java 21 workaround for the constructor problem and the sealed-switch style you keep; the 25 forms follow as snippets.

```java
import java.util.*;

abstract class Account {
    private final String id;
    Account(String id) {
        this.id = id;
        describe();                   // calls down into the subclass BEFORE its fields are set
    }
    abstract void describe();
    String id() { return id; }
}

class LimitedAccount extends Account {
    private final long limitPaise;    // still 0 when describe() runs from the super constructor
    LimitedAccount(String id, long limitPaise) {
        super(id);
        this.limitPaise = limitPaise;
    }
    @Override void describe() { System.out.println("limit seen in super ctor: " + limitPaise); }   // prints 0 on 21
}

class Java25Contrast {
    // Java 21 workaround for validation-before-super: a static helper in the argument expression.
    static long requirePositive(long v) {
        if (v <= 0) throw new IllegalArgumentException("limit must be positive");
        return v;
    }

    public static void main(String[] args) {
        new LimitedAccount("A1", requirePositive(5_000));
        try { new LimitedAccount("A2", requirePositive(0)); }
        catch (IllegalArgumentException e) { System.out.println(e.getMessage()); }
    }
}
```

```java
// snippet — Java 25 (JEP 513): validate and assign own fields before super(); describe() now sees 5000
class LimitedAccount extends Account {
    private final long limitPaise;
    LimitedAccount(String id, long limitPaise) {
        if (limitPaise <= 0) throw new IllegalArgumentException("limit must be positive");
        this.limitPaise = limitPaise;     // prologue: own field assignment is allowed, `this.method()` is not
        super(id);
    }
}

// snippet — Java 25 (JEP 511 + 512): a complete runnable file, e.g. Probe.java, run with `java Probe.java`
import module java.base;            // implicit for compact source files anyway

void main() {
    var scores = new TreeMap<String, Integer>(Map.of("p99", 420, "p50", 35));
    IO.println(scores.firstEntry() + " at " + Instant.now());
}
```

## Library & API changes

- **`java.lang.ScopedValue`** (JEP 506): `newInstance()`, `where(key, value)` returning a `Carrier` with `run(Runnable)`, `call(CallableOp)`, `get(key)`; `isBound()`, `orElse(other)`, `orElseThrow(...)`. `callWhere`/`runWhere` from earlier previews are gone. Rebinding = nested `where`.
- **`StructuredTaskScope` redesign** (JEP 505, preview): `StructuredTaskScope.open()` with a `Joiner` — `Joiner.allSuccessfulOrThrow()`, `anySuccessfulResultOrThrow()`, `awaitAllSuccessfulOrThrow()`, `awaitAll()`, custom joiners — replacing the `ShutdownOnFailure`/`ShutdownOnSuccess` subclasses; `scope.fork(callable)` returns a `Subtask`; `scope.join()` returns the joiner's result. Still preview in [[Java 27]], where `join()` throws `ExecutionException`.
- **`StableValue<T>`** (JEP 502, preview): a holder that is set at most once and then treated by the JIT as a constant (`@Stable` semantics for user code) — lazy singletons, lazily initialised static fields, lazy `List.of` elements (`StableValue.list(n, mapper)`). Renamed *Lazy Constants* in [[Java 26]].
- **`javax.crypto.KDF`** (JEP 510): `KDF.getInstance("HKDF-SHA256").deriveKey("AES", HKDFParameterSpec.ofExtract().addIKM(key).addSalt(salt).thenExpand(info, 32))` — the primitive behind TLS 1.3, Signal, JWE key wrapping.
- **PEM encodings** (JEP 470, preview): `PEMEncoder.of().encodeToString(key)`, `PEMDecoder.of().decode(pem, PrivateKey.class)` — no more Bouncy Castle just to read a `.pem` for your JWT signing key. Still preview in 27 (JEP 538).
- **`java.lang.IO`** (JEP 512) in `java.lang` — `IO.println`, `IO.readln`.
- **JFR**: `jdk.CPUTimeSample` event (JEP 509, `-XX:StartFlightRecording:cpu-time-profile...` on Linux) measures *CPU time* per stack, not wall-clock samples, so it finds the hot CPU code even when most threads are parked; method timing/tracing (JEP 520) replaces bytecode-instrumenting agents for "how long does `X` take" questions: `jfr configure method-trace=com.niyo.ledger.Posting::apply`.
- **Primitive patterns** 3rd preview (JEP 507), **Vector API** 10th incubator (JEP 508) — unchanged shape.

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.function.*;

// Java 21 shape of what ScopedValue (final in 25) replaces: an InheritableThreadLocal request context.
// The pain points JEP 506 fixes are marked.
class RequestContext {
    private static final InheritableThreadLocal<String> TENANT = new InheritableThreadLocal<>();

    static <T> T withTenant(String tenant, Supplier<T> body) {
        String previous = TENANT.get();          // (1) must save/restore by hand — ScopedValue unbinds on exit
        TENANT.set(tenant);
        try { return body.get(); } finally { TENANT.set(previous); }
    }
    static String tenant() {
        String t = TENANT.get();
        if (t == null) throw new IllegalStateException("no tenant bound");   // (2) ScopedValue.get() throws for you
        return t;
    }
}

class Java25ScopedContrast {
    public static void main(String[] args) throws Exception {
        String seen = RequestContext.withTenant("acme", () -> {
            try (ExecutorService ex = Executors.newVirtualThreadPerTaskExecutor()) {
                // (3) InheritableThreadLocal copies the map into EVERY child thread; ScopedValue shares by reference
                Future<String> f = ex.submit(RequestContext::tenant);
                return f.get();
            } catch (Exception e) { throw new RuntimeException(e); }
        });
        System.out.println(seen);                                   // acme
        try { RequestContext.tenant(); } catch (IllegalStateException e) { System.out.println("unbound outside"); }
    }
}
```

```java
// snippet — Java 25 (JEP 506 final, JEP 505 preview): the same thing, no save/restore, no copies, cancellation for free
static final ScopedValue<String> TENANT = ScopedValue.newInstance();

Profile load(String id) throws Exception {
    return ScopedValue.where(TENANT, "acme").call(() -> {
        try (var scope = StructuredTaskScope.open()) {                       // default joiner: all succeed or throw
            Subtask<Customer> c = scope.fork(() -> customers.get(id));       // subtasks see TENANT.get() == "acme"
            Subtask<Ledger>   l = scope.fork(() -> ledger.get(id));
            scope.join();                                                    // first failure cancels the sibling
            return new Profile(c.get(), l.get());
        }
    });
}
```

## JVM & GC changes

- **Compact object headers** (JEP 519): `-XX:+UseCompactObjectHeaders`. Header = 64 bits: 22-bit compressed class pointer + hash + GC age + lock bits. Consequences: max ~4 million loaded classes (fine), `hashCode` moves through an extra state, arrays shrink by 4 bytes too; locking uses the lightweight-locking mode. Measure RSS in Datadog before/after; expect the biggest win on small-object-dense heaps (DTO graphs, Jackson trees, Kafka record batches).
- **AOT cache ergonomics** (JEP 514): `java -XX:AOTCacheOutput=app.aot -cp app.jar com.niyo.App` runs the training and writes the cache in one go; `JAVA_TOOL_OPTIONS`-style `-XX:AOTMode=auto` picks the cache up if present and valid. **Method profiling** (JEP 515) stores C1/C2 profiles in the cache so the JIT starts from warm data — startup *and* time-to-peak improve.
- **Generational Shenandoah final** (JEP 521): `-XX:+UseShenandoahGC -XX:ShenandoahGCMode=generational` — Red Hat/Amazon builds; concurrent, low-pause, now with a young gen like ZGC. Oracle's JDK does not ship Shenandoah; Corretto and Temurin do.
- **JFR**: CPU-time profiler (JEP 509, Linux only, experimental), cooperative sampling (JEP 518 — samples at safepoints to avoid crashes and bias of async stack walking), method timing/tracing (JEP 520).
- **32-bit x86 removed** (JEP 503) — the last 32-bit HotSpot port; Zero interpreter remains for exotic targets.
- Class-file version 69. Vector API 10th incubator. `-XX:+UseCompressedClassPointers` is forced on with compact headers.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 505 | Preview (5th) | Structured concurrency — `StructuredTaskScope.open(Joiner)` redesign |
| 502 | Preview (1st) | Stable values — set-once, JIT-constant-foldable holders (renamed Lazy Constants in 26) |
| 470 | Preview (1st) | PEM encodings — `PEMEncoder` / `PEMDecoder` |
| 507 | Preview (3rd) | Primitive types in patterns, `instanceof`, `switch` |
| 508 | Incubator (10th) | Vector API |
| 509 | Experimental | JFR CPU-time profiling (Linux) |

## Removed or deprecated

- **Removed**: 32-bit x86 port (JEP 503); `ScopedValue.callWhere/runWhere` (preview-era API); the `ShutdownOnFailure`/`ShutdownOnSuccess` scope classes (replaced by joiners — preview-era API, so no compatibility promise was broken).
- **Deprecated for removal**: `sun.misc.Unsafe` memory access keeps warning (deny becomes default in a later release); JNI without native-access opt-in warns; `java.applet` is removed next release ([[Java 26]], JEP 504).
- **Behaviour**: Security Manager stays permanently disabled (from 24). `Thread.stop` and friends gone.

## Migration notes

From 21, for Spring Boot services — this is the upgrade you will be asked to plan:

1. **Framework first.** Spring Boot 3.5 supports 25; Boot 4.0 (Nov 2025, Framework 7) has a Java 17 *baseline* but tests on 25 and recommends it. Do 21 → 25 on Boot 3.5 *or* do Boot 3 → 4 on 21, not both at once. See [[Spring Boot 3 to 4 Migration]] and [[Spring Boot 4.0 — What Changed]].
2. **Tooling that parses class files** must know version 69: Lombok ≥ 1.18.40, Byte Buddy ≥ 1.17.x (Mockito), Jacoco ≥ 0.8.13, Gradle ≥ 8.14 / 9, Maven compiler plugin ≥ 3.14, Kotlin ≥ 2.2. These are the first failures you hit.
3. **Native-access warnings**: `WARNING: A restricted method in java.lang.foreign.Linker has been called` / JNI `System.load` warnings from Netty native epoll, zstd-jni, Snappy, RocksDB (Kafka Streams). Add `--enable-native-access=ALL-UNNAMED` (fat jar) or per module. `Unsafe` warnings from the same crowd — upgrade or silence with `--sun-misc-unsafe-memory-access=allow` *temporarily*.
4. **Turn on compact object headers** on one service, compare heap and GC frequency; the flag is product-grade in 25. Watch for libraries that compute object layout themselves (JOL-based sizing, Ehcache off-heap sizers) — they assume 12-byte headers.
5. **ThreadLocal → ScopedValue** where you own the propagation: tenant/trace context in `@Async` and virtual-thread fan-outs. Spring's own `RequestContextHolder` and `SecurityContextHolder` remain `ThreadLocal` (with `MODE_INHERITABLETHREADLOCAL` options) — Micrometer context propagation is still the bridge for those.
6. **AOT cache in the image**: add a CI stage that runs the app once with `-XX:AOTCacheOutput=/app/app.aot` against a representative smoke test, bake the file, run with `-XX:AOTCache=/app/app.aot`. Any classpath/JDK/`--add-opens` drift silently disables it — assert on `-Xlog:aot` output in a startup probe.
7. **GC**: if you moved to generational ZGC on 21, nothing changes. G1 remains default; the G1 throughput work (JEP 522) is 26, G1-everywhere (JEP 523) and compact headers by default (JEP 534) are 27.
8. **Kafka**: clients 3.9/4.x fine on 25; Kafka 4.2 added official Java 25 support for brokers. `spring-kafka` 3.3+/4.0 fine.

## Interview questions on this version

**Q1. What is a scoped value and when would you still use `ThreadLocal`?**
A `ScopedValue` is bound for the dynamic extent of a `run`/`call`, is immutable within that extent, is readable by the thread and by subtasks forked in a `StructuredTaskScope`, and is unbound automatically. Use `ThreadLocal` only when the value must be *mutated* in place across the call stack (a per-thread cache, a mutable `StringBuilder` buffer), or when a library you do not control reads it (Spring MVC's `RequestContextHolder`, SLF4J's MDC — though MDC can be bridged).

**Q2. How can a constructor assign fields before `super()` without breaking the "superclass initialised first" rule?**
JEP 513 keeps the rule for *reading* `this`: the prologue may only assign the class's own fields (which are simple stores into already-allocated memory) and may not call instance methods, pass `this`, or read fields. Because the stores happen before the superclass constructor runs, an overridden method called from the super constructor now sees the subclass's intended value instead of the default — safer than before.

**Q3. Explain compact object headers to the person who owns the Kubernetes memory limits.**
Every Java object starts with a header: 8-byte mark word (hash, lock, GC age) + 4-byte compressed class pointer = 12 bytes, padded to 16 for a tiny object. JEP 519 packs the class pointer into the mark word, so the header is 8 bytes: a `Long` goes from 16 to 16 (padding), but a `String`+`byte[]` pair, a `HashMap.Node`, a Jackson `TextNode` each save 4–8 bytes. On heaps made of millions of small objects that is 10–20% less live heap, so fewer GCs or a smaller `-Xmx`. For the predict question: a million-entry `HashMap<String, Long>` is roughly 4 million objects (`Node`, `String`, `byte[]`, `Long`), so ~16–32 MB saved.

**Q4. Why is structured concurrency still a preview after five rounds, and what changed in 25?**
Because the API shape was contested: the `ShutdownOnFailure` subclass design conflated the policy (when to cancel) with the scope. JEP 505 split it into `StructuredTaskScope.open(Joiner)` where the `Joiner` decides what `join()` returns and when to cancel siblings, and made subtasks explicit `Subtask` handles. 26 (JEP 525) and 27 (JEP 533, `join()` throws `ExecutionException`) keep refining. Previews signal "the semantics are right, the spelling may move".

**Q5. We are on 21 — what would 25 give us, concretely?**
Memory: compact object headers (10–20% heap). Startup and warm-up: AOT cache with method profiles (relevant to HPA scale-ups and SnapStart-style cold starts). Correctness: scoped values for tenant/trace context in virtual-thread fan-outs; flexible constructors for validation. Ops: JFR CPU-time profiling to find hot code that wall-clock sampling hides behind parked virtual threads. Security: KDF and PEM APIs replacing Bouncy Castle for key handling, ML-KEM/ML-DSA from 24. Support: Oracle and most vendors support 25 until at least 2033, versus 2029–2031 for 21. The cost is the tooling bump (Lombok, Byte Buddy, Gradle) and the native-access audit.

**Q6. What is a stable value?**
A `StableValue<T>` holds a value that is set at most once; after that the JIT treats it like a `static final` — constant-folded and inlined — even though it was initialised lazily. It gives you lazy initialisation without `volatile` double-checked locking or holder-class idioms, and without the "constant must be initialised at class-init time" cost. Renamed *Lazy Constants* in 26.

## Preview → final path of the headline feature

```mermaid
flowchart LR
    n1["20: scoped values<br/>incubator (JEP 429)"] --> n2["21: 1st preview<br/>(JEP 446)"]
    n2 --> n3["22, 23, 24: previews<br/>464, 481, 487"]
    n3 --> n4["25 LTS: final<br/>(JEP 506)"]
    n5["22: statements before<br/>super preview (JEP 447)"] --> n6["23, 24: flexible ctor<br/>bodies 482, 492"]
    n6 --> n7["25 LTS: final<br/>(JEP 513)"]
    n8["24: compact headers<br/>experimental (JEP 450)"] --> n9["25 LTS: final, opt-in<br/>(JEP 519)"]
    n9 --> n10["27: on by default<br/>(JEP 534)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 25 — Preview → final path of the headline feature.excalidraw]]
> [[Java 25 — Preview → final path of the headline feature.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 21]] — virtual threads, the LTS you come from
- [[Java 24]] — every 25 feature's last preview or experimental round
### Builds on this
- [[Structured Concurrency & Scoped Values]] · [[Virtual Threads]] · [[Object Layout & Compact Headers]] · [[Modules (JPMS)]] · [[Garbage Collection — G1, ZGC, Shenandoah]]
- [[Spring Boot 4.0 — What Changed]] · [[Spring Boot 3 to 4 Migration]]
### Next version
- [[Java 26]] — HTTP/3, AOT object caching; [[Java 27]] — compact headers and G1 by default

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
- [ ] On our 21 services, where does tenant/trace context cross a thread boundary today (MDC in `@Async`, Kafka listener containers, `CompletableFuture` fan-outs)? Which of those would scoped values simplify?
- [ ] What is our current Lombok / Byte Buddy / Jacoco / Gradle set, and which versions do we need for class-file 69?
- [ ] Can I measure the compact-object-headers saving on the inventory manager's heap in staging before proposing it?

Sources: https://openjdk.org/projects/jdk/25/ · https://openjdk.org/jeps/506 · https://openjdk.org/jeps/513 · https://openjdk.org/jeps/519 · https://openjdk.org/jeps/505 · https://openjdk.org/jeps/514 · https://openjdk.org/jeps/509 · https://bell-sw.com/blog/an-overview-of-jdk-26-features/ (for what changed after 25)
