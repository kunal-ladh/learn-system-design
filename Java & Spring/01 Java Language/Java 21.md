---
title: Java 21
type: version
category: Java Language
java_version: 21
lts: true
released: "2023-09"
tags: [version, java]
aliases: [JDK 21, Java SE 21]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Virtual Threads]]", "[[Pattern Matching]]", "[[Switch Expressions & Patterns]]", "[[Records]]", "[[Sealed Classes]]", "[[Structured Concurrency & Scoped Values]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[Virtual Threads in Spring Boot]]", "[[Java 17]]", "[[Java 20]]", "[[Java 22]]", "[[Java 25]]", "[[Java Release Timeline]]"]
summary: "Java 21 (September 2023, LTS) is the Loom-and-Amber release: virtual threads final (JEP 444), pattern matching for switch (JEP 441) and record patterns (JEP 440) final, sequenced collections (JEP 431), generational ZGC (JEP 439), the KEM API (JEP 452), plus previews of string templates (430, later withdrawn), unnamed patterns (443), unnamed classes and instance main (445), scoped values (446), structured concurrency (453) and the FFM API (442) — it is the version Spring Boot 3.2+ targets for virtual threads and the one you should be able to defend upgrading to."
created: 2026-11-04
updated: 2026-11-04
---

# Java 21

> [!abstract] In one sentence
> Java 21 finishes two multi-year projects at once — Loom gives you virtual threads so a thread-per-request Boot service scales like a reactive one without changing its code, and Amber gives you `switch` over sealed records with exhaustiveness checking — and it is the LTS you move 17 services to when you want either.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your customer service on 17 runs Tomcat with 200 platform threads and a p99 dominated by waiting on Postgres and Redis. You flip `spring.threads.virtual.enabled=true` on 21. Which of these changes: throughput at saturation, latency of a single request, memory per idle connection, the number of Hikari connections you need? Decide before you read, then check the Migration notes.

## Headline

1. **Virtual threads final** (JEP 444) — `Thread.ofVirtual()`, `Executors.newVirtualThreadPerTaskExecutor()`. Cheap, heap-allocated threads scheduled on a carrier pool; blocking JDK I/O unmounts them. The blocking programming model finally scales. See [[Virtual Threads]] and [[Virtual Threads in Spring Boot]].
2. **Pattern matching for switch + record patterns final** (JEP 441, 440) — `switch` over a sealed interface with type patterns, deconstruction patterns, `when` guards and `case null`; the compiler proves exhaustiveness. With [[Records]] and [[Sealed Classes]] (17) this completes "data-oriented programming". See [[Pattern Matching]] and [[Switch Expressions & Patterns]].
3. **Sequenced collections** (JEP 431) — `SequencedCollection`, `SequencedSet`, `SequencedMap` give `getFirst()`, `getLast()`, `reversed()`, `addFirst/addLast`, `putFirst/putLast` to `List`, `Deque`, `LinkedHashSet`, `LinkedHashMap`, `TreeMap` and friends.

Also final: **Generational ZGC** (JEP 439, opt-in `-XX:+UseZGC -XX:+ZGenerational`); **Key Encapsulation Mechanism API** (JEP 452, `javax.crypto.KEM`); **Deprecate Windows 32-bit x86 port** (JEP 449); **Prepare to disallow dynamic loading of agents** (JEP 451 — a warning when an agent attaches to a running JVM; `-XX:+EnableDynamicAgentLoading` silences it). Previews: string templates (430), unnamed patterns and variables (443), unnamed classes and instance main methods (445), scoped values (446), structured concurrency (453), FFM third preview (442); Vector API sixth incubator (448).

## Language changes

**Pattern matching for `switch` (JEP 441).** Type patterns `case Circle c`, guards `case Circle c when c.r() > 10`, `case null` (and `case null, default`), exhaustiveness over sealed hierarchies and enums without `default`, dominance checking (a more specific case must come first — the compiler errors otherwise), and `switch` on any reference type including `Object`. A pattern `switch` that is not exhaustive is a compile error for a switch *expression* and for a *statement* that uses patterns; old-style statements over `int`/`String`/enum stay lenient.

**Record patterns (JEP 440).** `case Point(int x, int y)`, nested `case Line(Point(var x1, var y1), Point p2)`, generic inference, usable in `instanceof` and `switch`. Record patterns in enhanced `for` (previewed in 20) were dropped.

```java
import java.util.*;

sealed interface LedgerEvent permits Credit, Debit, Reversal {}
record Money(long paise, String currency) {}
record Credit(String account, Money amount) implements LedgerEvent {}
record Debit(String account, Money amount) implements LedgerEvent {}
record Reversal(LedgerEvent original, String reason) implements LedgerEvent {}

class Java21Patterns {
    // Exhaustive: no default — add a fourth permitted type and this stops compiling, which is the point.
    static long signedPaise(LedgerEvent e) {
        return switch (e) {
            case Credit(String acct, Money(long p, String ccy)) when !"INR".equals(ccy) -> throw new IllegalArgumentException("fx: " + ccy);
            case Credit(var acct, Money(var p, var ccy)) -> p;
            case Debit(var acct, Money(var p, var ccy)) -> -p;
            case Reversal(Credit c, var reason) -> -c.amount().paise();   // nested pattern on the wrapped event
            case Reversal(Debit d, var reason) -> d.amount().paise();
            case Reversal(Reversal r, var reason) -> signedPaise(r.original()); // double reversal = original
        };
    }

    static String label(Object o) {
        return switch (o) {
            case null -> "null";                       // JEP 441: no more NPE on switch(null)
            case Integer i when i < 0 -> "negative int";
            case Integer i -> "int " + i;
            case String s -> "string of " + s.length();
            default -> o.getClass().getSimpleName();
        };
    }

    public static void main(String[] args) {
        Credit c = new Credit("A1", new Money(500, "INR"));
        System.out.println(signedPaise(c) + " " + signedPaise(new Reversal(c, "dup")) + " " + signedPaise(new Reversal(new Reversal(c, "x"), "y")));
        System.out.println(label(null) + " | " + label(-3) + " | " + label("abc") + " | " + label(2.0));
    }
}
```

Previewed, so shown as snippets:

```java
// snippet — JEP 443 unnamed patterns and variables (preview in 21, final in 22 as JEP 456)
case Reversal(Credit c, _) -> -c.amount().paise();      // _ = "I do not care about this component"
try { parse(s); } catch (NumberFormatException _) { return 0; }

// snippet — JEP 445 unnamed classes and instance main methods (preview in 21, final in 25 as JEP 512)
void main() {
    System.out.println("no class, no static, no String[] args");
}

// snippet — JEP 430 string templates (preview in 21, second preview in 22, WITHDRAWN in 23 — never use)
String s = STR."Order \{orderId} for \{amount} paise";
```

## Library & API changes

- **`java.lang.Thread`**: `ofVirtual()`, `ofPlatform()`, `startVirtualThread`, `isVirtual()`, `Thread.Builder`; **`Executors.newVirtualThreadPerTaskExecutor()`** and `newThreadPerTaskExecutor(ThreadFactory)`; `ExecutorService` is `AutoCloseable` (19).
- **Sequenced collections**: `List.reversed()` is a *view* (writes go through); `LinkedHashMap.putFirst/putLast` move an existing key; `Collections.unmodifiableSequencedCollection` and friends; `SequencedMap.firstEntry/lastEntry/pollFirstEntry`. Watch for source-compat breaks: a class implementing both `List` and `Deque` and defining its own `reversed()` with a different return type no longer compiles.
- **Strings**: `String.indexOf(ch, from, to)`, `String.splitWithDelimiters`, `StringBuilder.repeat(cs, n)`, `Character.isEmoji` family, `String.indexOf(String, from, to)`.
- **`Math.clamp(value, min, max)`** (int/long/float/double), `StringBuilder.repeat`, `Collections.shuffle(List, RandomGenerator)`.
- **`HttpClient` implements `AutoCloseable`** (`close`, `shutdown`, `shutdownNow`, `awaitTermination`).
- **`javax.crypto.KEM`** (JEP 452): the API later used by ML-KEM in [[Java 24]].
- **`java.util.concurrent.Future` helpers** from 19; `ScopedValue` (preview), `StructuredTaskScope` (preview, `java.util.concurrent` — out of the incubator package).

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class Java21Api {
    public static void main(String[] args) throws Exception {
        // Sequenced collections (JEP 431)
        List<String> steps = new ArrayList<>(List.of("validate", "debit", "notify"));
        System.out.println(steps.getFirst() + " " + steps.getLast() + " " + steps.reversed());
        LinkedHashMap<String, Integer> lru = new LinkedHashMap<>();
        lru.put("a", 1); lru.put("b", 2); lru.putFirst("c", 3);       // c moves to the front
        System.out.println(lru.sequencedKeySet() + " " + lru.pollFirstEntry().getKey()); // [c, a, b] c
        SequencedSet<Integer> ordered = new LinkedHashSet<>(List.of(3, 1, 2));
        System.out.println(ordered.reversed());                            // [2, 1, 3]

        // Virtual threads (JEP 444): one thread per task, 10_000 of them, blocking is fine
        AtomicInteger done = new AtomicInteger();
        try (ExecutorService ex = Executors.newVirtualThreadPerTaskExecutor()) {
            for (int i = 0; i < 10_000; i++) {
                ex.submit(() -> { Thread.sleep(10); done.incrementAndGet(); return null; });
            }
        }   // close() waits for all tasks
        System.out.println(done.get() + " " + Thread.currentThread().isVirtual());

        // Small string/Math additions
        System.out.println(Math.clamp(150, 0, 100) + " " + new StringBuilder().repeat("ab", 3) + " "
                + Arrays.toString("a,b;c".splitWithDelimiters("[,;]", 0)));
    }
}
```

```java
// snippet — Structured concurrency as previewed in 21 (JEP 453); the API was redesigned in 25 (JEP 505)
try (var scope = new StructuredTaskScope.ShutdownOnFailure()) {
    Supplier<Customer> customer = scope.fork(() -> customerClient.get(id));
    Supplier<Ledger>   ledger   = scope.fork(() -> ledgerClient.get(id));
    scope.join().throwIfFailed();                     // either both succeed or the first failure cancels the other
    return new Profile(customer.get(), ledger.get());
}
```

## JVM & GC changes

- **Generational ZGC** (JEP 439): `-XX:+UseZGC -XX:+ZGenerational`. Young and old generations with the same sub-millisecond pauses; much lower allocation-stall risk and ~⅓ less heap headroom needed than single-generation ZGC for the same workload. Default in [[Java 23]]; the non-generational mode is removed in [[Java 24]]. See [[Garbage Collection — G1, ZGC, Shenandoah]].
- **Virtual-thread scheduler**: `jdk.virtualThreadScheduler.parallelism` (default = cores), `maxPoolSize` (256) for compensation when a carrier pins; `-Djdk.tracePinnedThreads=full|short` prints a stack when a virtual thread pins. `synchronized` still pins in 21 (fixed in 24, JEP 491); `ReentrantLock` does not.
- **Dynamic agent loading warning** (JEP 451): a profiler, Byte Buddy agent or Mockito inline attaching at runtime prints a warning; add `-XX:+EnableDynamicAgentLoading` or load agents with `-javaagent` at startup. Datadog's tracer is a `-javaagent`, so no warning.
- **G1**: refinement and remembered-set rewrites continue; `-XX:+G1UsePreventiveGC` obsoleted. **Parallel/Serial** unchanged. `-XX:+UseCompactObjectHeaders` is *not* in 21 (24 experimental, 25 final).
- **Thread dumps** include virtual threads (`jcmd <pid> Thread.dump_to_file -format=json`); the classic `jstack` does not list unmounted virtual threads.
- **JFR**: `jdk.VirtualThreadStart/End` (disabled by default — they are high-volume), `jdk.VirtualThreadPinned`, `jdk.VirtualThreadSubmitFailed`.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 430 | Preview (1st) | String templates `STR."..\{x}.."` — withdrawn after 22; never use |
| 442 | Preview (3rd) | Foreign Function & Memory API — final in 22 (JEP 454) |
| 443 | Preview (1st) | Unnamed patterns and variables `_` — final in 22 (JEP 456) |
| 445 | Preview (1st) | Unnamed classes and instance `main` — final in 25 (JEP 512) |
| 446 | Preview (1st) | Scoped values — final in 25 (JEP 506) |
| 453 | Preview (1st) | Structured concurrency — still preview in 27 |
| 448 | Incubator (6th) | Vector API |

## Removed or deprecated

- **Removed**: `java.lang.Compiler` (deprecated since 9, a no-op for years); `Thread.stop/suspend/resume` already throw since 20 and the deprecated `ThreadGroup` methods were degraded further.
- **Deprecated for removal**: Windows 32-bit x86 port (JEP 449, removed in 24); dynamic agent loading without opt-in (JEP 451, warns now, to be disallowed); `Thread.getId()` in favour of `threadId()`.
- **Source-compatibility notes**: the new `reversed()`/`getFirst()` default methods on `List`/`Deque`/`SortedSet` clash with user types that already defined methods with those names and different return types (notably some Guava/Eclipse Collections versions needed updates); `SequencedMap` adds `firstEntry()` which can conflict with `NavigableMap` implementations.

## Migration notes

From 17, for a Spring Boot 3 service:

1. **Boot version first.** Boot 3.2 (Nov 2023) is the first with `spring.threads.virtual.enabled`; 3.1 runs on 21 but you configure Tomcat/Jetty executors by hand. Spring Framework 6.1 added `VirtualThreadTaskExecutor` and the `@Async`/`@Scheduled` virtual-thread support.
2. **Answer to the predict question.** Flipping virtual threads changes *throughput at saturation* (no longer capped at `server.tomcat.threads.max`) and *memory per idle request* (a parked virtual thread is a few KB of heap, not a 1 MB stack). It does **not** make a single request faster, and it does **not** remove the Hikari cap: with 10,000 concurrent requests and `maximumPoolSize=20` you move the queue from Tomcat to Hikari, so size the pool, add timeouts, and consider a `Semaphore` or `@ConcurrencyLimit` (Framework 7) around the expensive calls.
3. **Pinning audit.** Run with `-Djdk.tracePinnedThreads=full` under load. `synchronized` in Jedis/old Lettuce versions, Logback's synchronous appenders, the PostgreSQL JDBC driver before 42.6.0 and some `HttpURLConnection` paths pinned. Replace `synchronized` with `ReentrantLock` where you own the code; upgrade the rest; or wait for [[Java 24]] which fixes `synchronized` pinning.
4. **ThreadLocal hygiene.** `ThreadLocal` works on virtual threads but every one of a million threads gets its own copy — a cached `SimpleDateFormat` per thread is now a million formatters. Move request context to parameters or (25+) `ScopedValue`.
5. **Agents**: add `-XX:+EnableDynamicAgentLoading` to test JVM args if Mockito inline or Byte Buddy warn; production tracers loaded with `-javaagent` are unaffected.
6. **GC**: keep G1 unless you have a measured pause problem; try `-XX:+UseZGC -XX:+ZGenerational` on a latency-sensitive service and compare the Datadog p99 and the heap you have to give it.
7. **Kotlin/Lombok/Byte Buddy/ASM** versions must know class-file version 65 — Lombok ≥ 1.18.30, Byte Buddy ≥ 1.14.x, Spring Framework ≥ 6.0.x all fine.
8. **Kafka**: clients and Boot's `spring-kafka` are unaffected; a `@KafkaListener` runs on a platform thread from the listener container's executor unless you set `KafkaListenerContainerFactory.setListenerTaskExecutor` to a virtual-thread executor — consumer `poll()` is CPU + network and gains little.

## Interview questions on this version

**Q1. What is the difference between a virtual thread and a platform thread, and when does a virtual thread *not* help?**
A platform thread is a 1:1 wrapper of an OS thread with a fixed native stack (≈1 MB reserved). A virtual thread is scheduled by the JDK onto a small pool of carrier threads; its stack is heap-allocated and grows/shrinks; when it blocks in JDK I/O or `sleep`/locks it unmounts and the carrier runs another. It does not help CPU-bound work (you still have N cores), code that pins (`synchronized` before 24, native calls), or anything already bottlenecked by a downstream pool.

**Q2. Why does `switch` on a sealed interface not need a `default`, and why is that *desirable*?**
The compiler enumerates the permitted subtypes and checks that the cases cover all of them. Omitting `default` turns "someone added a new event type" into a compile error at every switch — which is exactly the behaviour you want for a domain model. With `default` you silently route new types into the fallback. If the sealed hierarchy is in another module and changes at runtime without recompiling, the JVM throws `MatchException`.

**Q3. What is a sequenced collection and what common bug does `reversed()` fix?**
An interface family that unifies "has a defined encounter order" with first/last access: `List`, `Deque`, `LinkedHashSet`, `LinkedHashMap`, `SortedSet` all expose `getFirst/getLast/reversed`. Before 21, iterating a `LinkedHashSet` backwards meant copying into a list; `reversed()` is a live view, so writes through it also work (`list.reversed().addFirst(x)` appends to the end).

**Q4. How would you explain generational ZGC to someone who tuned G1?**
Same pause goal as ZGC (sub-millisecond, independent of heap size) but with young/old generations so short-lived objects are collected cheaply and the collector no longer has to scan the whole heap to keep up with allocation. It needs less headroom than single-gen ZGC and handles allocation bursts (e.g. a Kafka batch deserialised at once) without stalls. Trade-off versus G1: slightly lower throughput and more memory for the colouring/forwarding, and ZGC never uses compressed oops (G1 does below 32 GB) — so a 2 GB pod that fits on G1 may need *more* RSS on ZGC.

**Q5. We run Spring Boot 3.3 on 17. Make the case for 21.**
Three concrete wins and one cost. Wins: `spring.threads.virtual.enabled=true` removes the Tomcat thread cap and shrinks idle memory, which matters for the S2S callback bursts; sealed + pattern-matching switches make the ledger event model exhaustive at compile time; generational ZGC is an option for the latency-sensitive paths. Cost: a pinning audit and a Hikari/Redis pool re-sizing exercise, plus Lombok/agent version bumps. 17 OSS updates from most vendors run into 2029, so there is no forced date — the case is technical, not compliance.

## Preview → final path of the headline feature

```mermaid
flowchart LR
    n1["19: virtual threads<br/>1st preview (JEP 425)"] --> n2["20: 2nd preview<br/>(JEP 436)"]
    n2 --> n3["21 LTS: final<br/>(JEP 444)"]
    n3 --> n4["24: synchronized without<br/>pinning (JEP 491)"]
    n5["17: switch patterns<br/>preview (JEP 406)"] --> n6["18, 19, 20:<br/>previews 420, 427, 433"]
    n6 --> n7["21 LTS: switch patterns<br/>final (JEP 441)"]
    n8["19: record patterns<br/>preview (JEP 405)"] --> n9["20: 2nd preview<br/>(JEP 432)"]
    n9 --> n10["21 LTS: record patterns<br/>final (JEP 440)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 21 — Preview → final path of the headline feature.excalidraw]]
> [[Java 21 — Preview → final path of the headline feature.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 17]] — sealed classes, the baseline you come from
- [[Java 20]] — the last round of previews
### Builds on this
- [[Virtual Threads]] · [[Virtual Threads in Spring Boot]] · [[Pattern Matching]] · [[Switch Expressions & Patterns]] · [[Records]] · [[Sealed Classes]]
- [[Structured Concurrency & Scoped Values]] · [[Garbage Collection — G1, ZGC, Shenandoah]] · [[Executors & Thread Pools]]
### Next version
- [[Java 22]] — FFM and unnamed variables final; the next LTS is [[Java 25]]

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
- [ ] On our customer service, what is `server.tomcat.threads.max` versus Hikari `maximumPoolSize` today? With virtual threads, where would the queue move?
- [ ] Which of our `switch` statements over event types carry a `default` that would hide a new type? Could they become exhaustive switches over a sealed interface?
- [ ] Have we measured RSS of a 2 GB pod on G1 versus generational ZGC?

Sources: https://openjdk.org/projects/jdk/21/ · https://openjdk.org/jeps/444 · https://openjdk.org/jeps/441 · https://openjdk.org/jeps/440 · https://openjdk.org/jeps/431 · https://openjdk.org/jeps/439 · https://openjdk.org/jeps/451
