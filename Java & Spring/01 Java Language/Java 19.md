---
title: Java 19
type: version
category: Java Language
java_version: 19
lts: false
released: "2022-09"
tags: [version, java]
aliases: [JDK 19, Java SE 19]
priority: low
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
related: ["[[Java 18]]", "[[Java 20]]", "[[Java 21]]", "[[Virtual Threads]]", "[[Structured Concurrency & Scoped Values]]", "[[Pattern Matching]]", "[[Records]]", "[[Executors & Thread Pools]]", "[[Java Release Timeline]]"]
summary: "Java 19 (September 2022, non-LTS) is where Project Loom became visible: virtual threads first preview (JEP 425) and structured concurrency incubator (JEP 428), plus record patterns first preview (JEP 405), the third preview of pattern matching for switch that introduced `when` guards (JEP 427), the FFM API's first preview (JEP 424), a Linux/RISC-V port (JEP 422) and the fourth Vector incubator — nothing final at the language level, everything pointing at 21."
created: 2026-11-04
updated: 2026-11-04
---

# Java 19

> [!abstract] In one sentence
> Java 19 is the release that let you *run* virtual threads for the first time (behind `--enable-preview`) and that settled the syntax you use in 21 — `when` guards and record deconstruction patterns — so nearly every "new in 21" talk is really describing what 19 previewed.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A virtual thread is "cheap" — but cheap in what, exactly? Name the two resources a platform thread consumes that a parked virtual thread does not, and the one resource it still consumes.

## Headline

1. **Virtual threads, first preview** (JEP 425) — `Thread.ofVirtual().start(r)`, `Executors.newVirtualThreadPerTaskExecutor()`. A virtual thread is a `java.lang.Thread` whose stack lives on the heap and that is mounted on a small pool of carrier threads (a `ForkJoinPool`) only while running; blocking I/O unmounts it. See [[Virtual Threads]].
2. **Record patterns, first preview** (JEP 405) — `if (o instanceof Point(int x, int y))` deconstructs a record in the pattern itself; nested patterns compose. Final in [[Java 21]] (JEP 440).
3. **Pattern matching for switch, third preview** (JEP 427) — guards changed from `case Foo f && cond` to `case Foo f when cond`; `case null` handling and the exhaustiveness rules for sealed types were settled. This is the syntax that went final in 21.

Also: Structured Concurrency incubator (JEP 428, `jdk.incubator.concurrent.StructuredTaskScope`); Foreign Function & Memory API first preview (JEP 424 — out of incubation); Linux/RISC-V port (JEP 422); Vector API fourth incubator (JEP 426).

## Language changes

Nothing final; the previews are what matter. The compiling block below is the Java 21 form of both record patterns and `when` guards — which is exactly what 19 previewed, minus `--enable-preview`.

```java
import java.util.*;

sealed interface Payment permits Upi, Card {}
record Upi(String vpa, long paise) implements Payment {}
record Card(String last4, long paise, boolean international) implements Payment {}

class Java19Patterns {
    // Record patterns (JEP 405 preview in 19, final 21) + `when` guards (JEP 427 preview in 19, final 21).
    static String fee(Payment p) {
        return switch (p) {
            case Upi(String vpa, long paise) when paise > 200_000L -> "upi-large:" + vpa;
            case Upi u -> "upi:" + u.vpa();
            case Card(String last4, long paise, boolean intl) when intl -> "card-intl:" + last4;
            case Card(String last4, long paise, boolean intl) -> "card:" + last4;
        };
    }

    public static void main(String[] args) {
        List<Payment> ps = List.of(new Upi("k@upi", 500_000), new Card("4242", 100, true));
        ps.forEach(p -> System.out.println(fee(p)));
    }
}
```

```java
// snippet — Java 19 spelling under --enable-preview was identical; 18 used `&&` instead of `when`:
case Upi u && u.paise() > 200_000L -> ...   // JEP 420 (18) — rejected in 19+
case Upi u when u.paise() > 200_000L -> ... // JEP 427 (19) — the final form
```

## Library & API changes

- **`Thread.ofVirtual()` / `Thread.ofPlatform()` builders**, `Thread.startVirtualThread(Runnable)`, `Thread.isVirtual()`, `Executors.newVirtualThreadPerTaskExecutor()` and `Executors.newThreadPerTaskExecutor(factory)` — preview APIs in 19, final in 21.
- **`Future.resultNow()`, `exceptionNow()`, `state()`** — added in 19 (not preview) to support structured concurrency; `Future.State` enum `RUNNING / SUCCESS / FAILED / CANCELLED`.
- **`Thread.sleep(Duration)`**, `Thread.join(Duration)`, `Thread.threadId()` (final id accessor; `getId()` is deprecated because it is non-final and overridable).
- **`HashMap.newHashMap(int expected)`**, `HashSet.newHashSet`, `LinkedHashMap.newLinkedHashMap` — static factories that size the table for *n elements* so you stop computing `n / 0.75 + 1` by hand.
- **`jdk.incubator.concurrent.StructuredTaskScope`** (JEP 428): `ShutdownOnFailure` / `ShutdownOnSuccess`, `fork`, `join`, `throwIfFailed`. The API was redesigned twice before 25; see [[Structured Concurrency & Scoped Values]].
- **FFM preview** (JEP 424): `MemorySegment`, `Arena` is not yet there (it was `MemorySession`), `Linker`, `SymbolLookup`.

```java
import java.util.*;
import java.util.concurrent.*;

class Java19Api {
    public static void main(String[] args) throws Exception {
        Map<String, Integer> m = HashMap.newHashMap(1_000);          // Java 19: sized for 1000 entries, no resize
        m.put("a", 1);

        try (ExecutorService ex = Executors.newSingleThreadExecutor()) {   // AutoCloseable ExecutorService is Java 19
            Future<Integer> f = ex.submit(() -> 42);
            while (f.state() == Future.State.RUNNING) Thread.sleep(java.time.Duration.ofMillis(1)); // Java 19
            System.out.println(f.state() + " " + f.resultNow());        // SUCCESS 42
        }
        System.out.println(Thread.currentThread().threadId() > 0);       // Java 19
    }
}
```

Note `ExecutorService` implementing `AutoCloseable` (close = shutdown + awaitTermination) is a 19 change too, and it is the idiom every virtual-thread example in 21 relies on.

## JVM & GC changes

- **Virtual-thread runtime**: a new scheduler (a `ForkJoinPool` sized to `availableProcessors`, flags `jdk.virtualThreadScheduler.parallelism` / `maxPoolSize`), continuation support in the interpreter and both JITs, JFR events `jdk.VirtualThreadStart/End/Pinned/SubmitFailed`. `synchronized` blocks and native frames *pin* the carrier in 19–23 (fixed in [[Java 24]], JEP 491).
- **Thread dumps**: `jcmd <pid> Thread.dump_to_file -format=json` lists virtual threads grouped by their structured scope.
- **Linux/RISC-V** (JEP 422) — template interpreter, C1, C2, all GCs.
- GC: no headline. G1 and ZGC pause-time work continued; nothing that changes a tuning decision.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 425 | Preview (1st) | Virtual threads — heap-allocated stacks, M:N scheduling on carrier threads |
| 405 | Preview (1st) | Record patterns — `case Point(int x, int y)`; nested; still had named record patterns (removed in 20) |
| 427 | Preview (3rd) | Pattern matching for `switch` — `when` guards, `case null`, exhaustiveness |
| 424 | Preview (1st) | Foreign Function & Memory API |
| 428 | Incubator (1st) | Structured concurrency — `StructuredTaskScope` |
| 426 | Incubator (4th) | Vector API |

## Removed or deprecated

- **`Thread.getId()`** deprecated in favour of `threadId()`.
- **`Locale` constructors** deprecated — use `Locale.of(...)` (added 19) or `Locale.forLanguageTag`.
- **`ThreadGroup`** degraded: no longer "destroyed", `ThreadGroup.suspend/resume/stop` deprecated for removal; `Thread.stop` et al. start throwing in [[Java 20]].
- Nothing removed that a Boot service touches.

## Migration notes

1. **Do not ship 19 to production** — six months of support, and the preview flag forces every downstream jar to compile with `--enable-preview` for the same feature version; class files are tagged as preview and refuse to load on 20.
2. If you want to *try* virtual threads early: Spring Boot 3.0 (Nov 2022) on 19 with `--enable-preview` and a `TomcatProtocolHandlerCustomizer` that sets `Executors.newVirtualThreadPerTaskExecutor()`; the supported switch `spring.threads.virtual.enabled=true` arrived with Boot 3.2 on [[Java 21]]. See [[Virtual Threads in Spring Boot]].
3. Code using `Future.get()` after `join()` can switch to `resultNow()` safely on 19+ (it is final, not preview).

## Interview questions on this version

**Q1. What is a virtual thread, in one breath?**
A `java.lang.Thread` implemented by the JDK rather than the OS: its stack is a heap object (a continuation), it runs on a carrier thread from a `ForkJoinPool` only while runnable, and blocking operations in the JDK (sockets, `sleep`, locks, `Future.get`) unmount it instead of blocking the carrier. Millions can exist; the cost is roughly a few hundred bytes plus the live stack frames.

**Q2. Why did `&&` guards become `when`?**
`case Foo f && cond` was ambiguous with a boolean expression following the pattern and made parsing of `case Foo f && cond -> ...` versus a constant expression awkward. A contextual keyword reads better and leaves `&&` meaning conjunction only.

**Q3. Why does `Future` get `resultNow()` and `state()` in 19?**
Structured concurrency wants to inspect completed subtasks without the checked `ExecutionException`/`InterruptedException` ceremony of `get()`. `resultNow()` throws `IllegalStateException` if the task has not completed — it is a post-`join()` accessor, not a replacement for `get()`.

**Q4. What is "pinning" and why does it matter for a Boot app on 19–23?**
A virtual thread that blocks inside a `synchronized` block or while a native frame is on its stack cannot unmount, so it blocks its carrier. With a `ForkJoinPool` of 8 carriers, 8 pinned threads stall every other virtual thread. Old JDBC drivers and `synchronized` caches were the usual culprits; `-Djdk.tracePinnedThreads=full` found them; JEP 491 in 24 removed the `synchronized` case.

**Q5. Does 19 add any final language feature?**
No. 19 is third preview of switch patterns, first preview of record patterns and virtual threads, incubator of structured concurrency. The final versions are all in 21 (JEPs 441, 440, 444) except structured concurrency, still preview through 27.

## Preview → final path of the headline feature

```mermaid
flowchart LR
    n1["19: virtual threads<br/>1st preview (JEP 425)"] --> n2["20: 2nd preview<br/>(JEP 436)"]
    n2 --> n3["21 LTS: final<br/>(JEP 444)"]
    n3 --> n4["24: synchronized no<br/>longer pins (JEP 491)"]
    n5["19: structured concurrency<br/>incubator (JEP 428)"] --> n6["21: preview (JEP 453)"]
    n6 --> n7["25: redesigned API,<br/>5th preview (JEP 505)"]
    n7 --> n8["27: 7th preview<br/>(JEP 533)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 19 — Preview → final path of the headline feature.excalidraw]]
> [[Java 19 — Preview → final path of the headline feature.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 18]] — second switch-pattern preview; [[Java 17]] for sealed types that make exhaustive switches possible
### Builds on this
- [[Virtual Threads]] · [[Structured Concurrency & Scoped Values]] · [[Pattern Matching]] · [[Records]] · [[Executors & Thread Pools]]
### Next version
- [[Java 20]] — scoped values incubator; then [[Java 21]] makes it all final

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
- [ ] Which of our libraries still hold `synchronized` around I/O (old Redis clients, JDBC drivers)? That decides whether virtual threads help before 24.
- [ ] Is `Future.resultNow()` used anywhere in our code after `CompletableFuture.allOf(...).join()`? It would simplify the exception handling.

Sources: https://openjdk.org/projects/jdk/19/ · https://openjdk.org/jeps/425 · https://openjdk.org/jeps/405 · https://openjdk.org/jeps/427 · https://openjdk.org/jeps/428
