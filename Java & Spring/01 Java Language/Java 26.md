---
title: Java 26
type: version
category: Java Language
java_version: 26
lts: false
released: "2026-03"
tags: [version, java]
aliases: [JDK 26, Java SE 26]
priority: medium
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 25]]", "[[Java 27]]", "[[Java 24]]", "[[HTTP Clients — RestClient, WebClient, RestTemplate]]", "[[Immutability in Java]]", "[[Reflection & Annotations]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[Structured Concurrency & Scoped Values]]", "[[Java Release Timeline]]"]
summary: "Java 26 (17 March 2026, non-LTS, 10 JEPs) added HTTP/3 to the built-in HttpClient (JEP 517), extended the AOT cache to archive heap objects with any GC (JEP 516), cut G1's synchronisation overhead for throughput (JEP 522), started warning when reflection mutates final fields (JEP 500), removed the Applet API (JEP 504), renamed Stable Values to Lazy Constants (JEP 526, 2nd preview), and re-previewed PEM (524), structured concurrency (525), primitive patterns (530) and the Vector API (529)."
created: 2026-11-04
updated: 2026-11-04
---

# Java 26

> [!abstract] In one sentence
> Java 26 is the first post-25 feature release: `HttpClient` speaks HTTP/3 over QUIC, the AOT cache stops being G1-only, G1 gets a measurable throughput bump, and "final means final" begins — a warning today, an error in a later release, for any framework that writes to a `final` field through reflection.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Hibernate, Jackson and some serialisation libraries set `final` fields via `Field.setAccessible(true); field.set(obj, v)`. Why does the JVM *want* to forbid that (what optimisation does it unlock), and which flag do you expect it to add so legacy code keeps working for now?

## Headline

1. **HTTP/3 for the HTTP Client API** (JEP 517) — `HttpClient.newBuilder().version(HTTP_3)` and `HttpRequest.Builder.setOption(H3_DISCOVERY, ...)`: QUIC transport (UDP, TLS 1.3 built in, no head-of-line blocking across streams, connection migration). Falls back to HTTP/2 or 1.1 when the server does not advertise `h3`. Spring's `JdkClientHttpRequestFactory` for `RestClient` inherits it. See [[HTTP Clients — RestClient, WebClient, RestTemplate]].
2. **Prepare to make `final` mean final** (JEP 500) — deep reflection that mutates a `final` instance field (`Field.set` after `setAccessible`) now prints a warning on first use per module; `--enable-final-field-mutation=ALL-UNNAMED|<module>` opts in silently, `--illegal-final-field-mutation=deny` makes it throw. The goal is constant-folding `final` fields in the JIT the way `static final` already is, which also underpins [[Java 25]]'s stable/lazy values.
3. **AOT object caching with any GC** (JEP 516) — the AOT cache from [[Java 24]]/[[Java 25]] could archive pre-initialised heap objects (strings, `Class` mirrors, module graph) only under G1 because the archive was G1-region shaped; 26 uses a GC-agnostic object-streaming format, so ZGC, Shenandoah, Parallel and Serial users get the same startup win.

Also: G1 throughput improvement by reducing synchronisation between application threads and GC (JEP 522 — the card-table/refinement handshake is cheaper); Applet API removed (JEP 504, `java.applet` gone — deprecated since 9/17); PEM encodings second preview (JEP 524); structured concurrency sixth preview (JEP 525); Lazy Constants second preview (JEP 526, the renamed Stable Values); Vector API eleventh incubator (JEP 529); primitive types in patterns fourth preview (JEP 530).

## Language changes

No final language change. JEP 500 changes what *reflection* may do, which feels like a language change to framework users:

```java
import java.lang.reflect.*;
import java.util.*;

class Config {
    private final String region;
    Config(String region) { this.region = region; }
    String region() { return region; }
}

class Java26FinalMutation {
    public static void main(String[] args) throws Exception {
        Config c = new Config("ap-south-1");
        Field f = Config.class.getDeclaredField("region");
        f.setAccessible(true);                       // same module/unnamed module: allowed
        f.set(c, "eu-west-1");                       // Java 26: prints a one-time WARNING for the caller's module
        System.out.println(c.region());              // eu-west-1 — works, until --illegal-final-field-mutation=deny
        // Static final fields and record components were ALREADY un-settable by reflection:
        try { Modifier.class.getDeclaredField("FINAL").set(null, 0); }
        catch (IllegalAccessException e) { System.out.println("static final: " + e.getClass().getSimpleName()); }
    }
}
```

```java
// snippet — JEP 526 Lazy Constants (2nd preview in 26; was StableValue in 25). Set once, then JIT-constant.
class Clients {
    private final LazyConstant<HttpClient> http = LazyConstant.of(() -> HttpClient.newBuilder().version(HTTP_3).build());
    HttpClient http() { return http.get(); }          // initialised on first call, thread-safe, no volatile DCL
}
```

## Library & API changes

- **`java.net.http.HttpClient`**: `HttpClient.Version.HTTP_3`; `HttpOption.H3_DISCOVERY` with `HTTP_3_URI_ONLY`, `ALT_SVC`, `ANY`; `-Djdk.httpclient.http3...` tunables. QUIC is implemented in the JDK (`jdk.internal.net.quic`) on top of `DatagramChannel` — no native dependency.
- **`LazyConstant<T>`** (JEP 526, preview; `java.lang.LazyConstant`): `LazyConstant.of(Supplier)`, `get()`, `isInitialized()`; `List.ofLazy(n, IntFunction)` / `Map.ofLazy(keys, Function)` for lazily populated immutable collections (the `Set.ofLazy()` factory follows in [[Java 27]]).
- **`StructuredTaskScope`** sixth preview (JEP 525): small API clean-ups on the `Joiner` design from 25; `Subtask.state()`.
- **PEM** second preview (JEP 524): `PEMEncoder`/`PEMDecoder` handle encrypted private keys (`EncryptedPrivateKeyInfo`) and certificate chains; shapes change again in 27.
- **Primitive patterns** fourth preview (JEP 530): unchanged exactness rules.
- **Removed classes**: `java.applet.*`, `javax.swing.JApplet`, `AppletContext`, `AppletStub`, `AudioClip`.

```java
import java.net.*;
import java.net.http.*;
import java.time.*;
import java.util.*;

class Java26HttpContrast {
    // Java 21: HTTP/2 is the ceiling for the built-in client; the builder shape is identical on 26.
    public static void main(String[] args) {
        HttpClient client = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_2)         // 26: HttpClient.Version.HTTP_3
                .connectTimeout(Duration.ofSeconds(2))
                .build();
        HttpRequest req = HttpRequest.newBuilder(URI.create("https://example.invalid/health"))
                .timeout(Duration.ofSeconds(2))
                .GET().build();
        try {
            HttpResponse<String> res = client.send(req, HttpResponse.BodyHandlers.ofString());
            System.out.println(res.version() + " " + res.statusCode());   // on 26 with an h3 server: HTTP_3
        } catch (Exception e) {
            System.out.println("no network in this demo: " + e.getClass().getSimpleName());
        }
    }
}
```

```java
// snippet — Java 26 (JEP 517): opt into HTTP/3 and let the client discover it via Alt-Svc or try it directly
HttpClient h3 = HttpClient.newBuilder().version(HttpClient.Version.HTTP_3).build();
HttpRequest req = HttpRequest.newBuilder(uri)
        .setOption(HttpOption.H3_DISCOVERY, HttpOption.Http3DiscoveryMode.HTTP_3_URI_ONLY)   // attempt h3 first
        .build();
```

## JVM & GC changes

- **G1 throughput** (JEP 522): the write-barrier post-filter and the concurrent-refinement thread handshake were restructured so mutator threads synchronise with GC threads less often; Oracle quotes a few percent throughput improvement on allocation-heavy benchmarks with no tuning. Combined with late barrier expansion (24) this is why "G1 everywhere" became tenable in 27.
- **AOT cache**: `-XX:AOTCache` now archives heap objects for every collector (JEP 516). If you run ZGC on [[Java 25]] you got only class loading/linking from the cache; 26 adds the pre-built module graph, interned strings and `Class` objects — a bigger startup cut for ZGC/Shenandoah users.
- **`--enable-final-field-mutation`** / `--illegal-final-field-mutation=allow|warn|debug|deny` (JEP 500): default `warn`. The JAR-manifest attribute `Enable-Final-Field-Mutation: ALL-UNNAMED` works for executable jars (same pattern as native access).
- Class-file version 70. `sun.misc.Unsafe` memory-access and JNI warnings unchanged (still `warn` by default).
- No default-GC change; G1 default on server-class machines, Serial on small containers until [[Java 27]].

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 526 | Preview (2nd) | Lazy Constants — renamed from Stable Values (JEP 502) |
| 525 | Preview (6th) | Structured concurrency |
| 524 | Preview (2nd) | PEM encodings of cryptographic objects |
| 530 | Preview (4th) | Primitive types in patterns, `instanceof`, `switch` |
| 529 | Incubator (11th) | Vector API |

## Removed or deprecated

- **Removed**: the Applet API (JEP 504) — `java.applet` package and `JApplet`; any build still compiling applet code fails. Deprecated-for-removal since [[Java 17]] (JEP 398).
- **Deprecated / restricted**: reflective mutation of `final` instance fields now warns (JEP 500); the plan is `deny` by default in a later release. `sun.misc.Unsafe` memory access still warns; JNI still warns without `--enable-native-access`.
- Internal: `jdk.internal.misc.Unsafe` users in the JDK itself migrated; `-XX:+UseSerialGC` ergonomics unchanged for now.

## Migration notes

Non-LTS, six months of updates. What you learn from running your suite on 26 before [[Java 27]] / the next LTS:

1. **Final-field mutation audit.** Run with `--illegal-final-field-mutation=deny` in CI. Expect hits from: Hibernate 6 (field-access entities with `final` fields — rare), Jackson with `final` fields and no constructor (`@JsonCreator` or records fix it), old Gson/Kryo/XStream, Mockito `@InjectMocks` into `final` fields, Spring's `ReflectionTestUtils.setField` on `final` fields in tests, Lombok `@Value` + field injection. Fix the code (constructors) rather than opting the module in.
2. **HTTP/3** is opt-in; nothing changes unless you set the version. If your ALB/NLB or Cloudflare front exposes `h3`, test `RestClient` over `JdkClientHttpRequestFactory` for the S2S callbacks — gains are in lossy networks and many parallel streams, not in a datacenter.
3. **AOT cache with ZGC**: regenerate the cache on 26; caches are JDK-build specific anyway.
4. **Applets**: irrelevant for services; only matters if a shared "commons" jar still references `java.applet`.

## Interview questions on this version

**Q1. What does HTTP/3 change compared with HTTP/2, and when does it not matter?**
Transport moves from TCP+TLS to QUIC over UDP with TLS 1.3 integrated: no TCP head-of-line blocking (a lost packet stalls one stream, not all), 0-RTT/1-RTT handshakes, and connection migration across IP changes. For service-to-service calls inside a VPC with stable, low-loss links the win is small; for mobile clients and cross-region calls it is real. Java 26's client implements QUIC in pure Java.

**Q2. Why does the JVM care whether `final` fields are really final?**
If the JIT can trust that a `final` instance field never changes after construction, it can treat loads of it as constants in compiled code — fold `this.config.limit`, devirtualise through it, eliminate reloads. Today it cannot, because reflection (`Field.set` with `setAccessible`) and `Unsafe` can rewrite the field at any time, so only `static final` and a few `@Stable` JDK-internal fields are trusted. JEP 500 starts closing that door.

**Q3. What was wrong with the AOT cache before JEP 516?**
Heap objects in the cache were stored in G1's region layout and mapped directly, so only G1 could use the archived module graph, strings and `Class` mirrors; other collectors fell back to loading classes without the pre-initialised objects. 26 stores objects in a collector-neutral streamed form that is materialised at startup under any GC.

**Q4. What is a lazy constant and how does it differ from a `volatile` double-checked-locking singleton?**
`LazyConstant.of(supplier)` computes the value once, on first `get()`, thread-safely, and then exposes it to the JIT as a true constant (constant-folded like `static final`). DCL gives you lazy + thread-safe but every read is a `volatile` load and the JIT cannot fold the value. It also avoids the holder-class idiom's limitation that the constant must be a static.

**Q5. Is there a reason to deploy 26 in production?**
Only if you need HTTP/3 or the ZGC/Shenandoah AOT startup gains six months before 27, and you accept re-upgrading every six months. The LTS answer is 25 now, 29 in September 2027. 26 is the version you run in CI to flush out final-field reflection before it becomes an error.

## Preview → final path of the headline feature

```mermaid
flowchart LR
    n1["11: HttpClient final,<br/>HTTP/2 (JEP 321)"] --> n2["21: HttpClient<br/>AutoCloseable"]
    n2 --> n3["26: HTTP/3 over QUIC<br/>(JEP 517)"]
    n4["25: Stable Values<br/>1st preview (JEP 502)"] --> n5["26: Lazy Constants<br/>2nd preview (JEP 526)"]
    n5 --> n6["27: 3rd preview,<br/>Set.ofLazy (JEP 531)"]
    n7["26: final-field mutation<br/>warns (JEP 500)"] -.-> n8["future: deny by default"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 26 — Preview → final path of the headline feature.excalidraw]]
> [[Java 26 — Preview → final path of the headline feature.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 25]] — the LTS this builds on; stable values, AOT cache, PEM first previews
### Builds on this
- [[HTTP Clients — RestClient, WebClient, RestTemplate]] · [[Immutability in Java]] · [[Reflection & Annotations]] · [[Garbage Collection — G1, ZGC, Shenandoah]] · [[Structured Concurrency & Scoped Values]]
### Next version
- [[Java 27]] — G1 everywhere, compact headers by default, post-quantum TLS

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
- [ ] Does any of our code or tests set `final` fields reflectively (`ReflectionTestUtils.setField`, Mockito `@InjectMocks`)? Run the suite on 26 with `deny` and see.
- [ ] Does our edge (ALB / CloudFront) advertise `h3`? Would the mobile app benefit before our services do?

Sources: https://openjdk.org/projects/jdk/26/ · https://www.oracle.com/news/announcement/oracle-releases-java-26-2026-03-17/ · https://bell-sw.com/blog/an-overview-of-jdk-26-features/ · https://www.infoworld.com/article/4050993/jdk-26-the-new-features-in-java-26.html
