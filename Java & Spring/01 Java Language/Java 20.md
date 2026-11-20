---
title: Java 20
type: version
category: Java Language
java_version: 20
lts: false
released: "2023-03"
tags: [version, java]
aliases: [JDK 20, Java SE 20]
priority: low
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
related: ["[[Java 19]]", "[[Java 21]]", "[[Java 25]]", "[[Structured Concurrency & Scoped Values]]", "[[Virtual Threads]]", "[[Pattern Matching]]", "[[Records]]", "[[Generics & Wildcards]]", "[[Java Release Timeline]]"]
summary: "Java 20 (March 2023, non-LTS) contains no final feature at all: it is the second previews of virtual threads (JEP 436), record patterns (JEP 432, now with generic type inference), the fourth of pattern matching for switch (JEP 433), the FFM second preview (JEP 434), structured concurrency's second incubator (JEP 437) and the brand-new Scoped Values incubator (JEP 429) — the last polish before everything shipped in 21, plus the moment Thread.stop/suspend/resume started throwing."
created: 2026-11-04
updated: 2026-11-04
---

# Java 20

> [!abstract] In one sentence
> Java 20 is a release made entirely of previews and incubators — its real content is the one new idea, scoped values, a `ThreadLocal` replacement designed for virtual threads, plus the record-pattern inference that makes `case Pair<String>(var a, var b)` work without spelling the type arguments.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You use `ThreadLocal<RequestContext>` to carry the tenant and trace id. Why does that design become a problem the day you run a million virtual threads, and what two properties would a replacement need?

## Headline

1. **Scoped values, incubator** (JEP 429) — `ScopedValue<T>` is an immutable, inherited-by-child-tasks alternative to `ThreadLocal`: `ScopedValue.where(USER, u).run(() -> ...)`; the value is visible only inside the dynamic extent of `run`, cannot be mutated from below, and costs nothing to inherit into forked subtasks. Final in [[Java 25]] (JEP 506). See [[Structured Concurrency & Scoped Values]].
2. **Record patterns, second preview** (JEP 432) — type arguments of generic record patterns are now inferred (`case Box(var s)` works for `Box<String>`), record patterns are allowed in enhanced `for` headers (that part was dropped again in 21), and *named* record patterns (`Point(int x, int y) p`) were removed.
3. **Virtual threads, second preview** (JEP 436) — minor API changes (`Thread.Builder` was finalised, `ThreadGroup` degraded further). Functionally what shipped in 21.

Also: pattern matching for switch fourth preview (JEP 433 — exhaustiveness for generic sealed classes, `case null, default`); FFM second preview (JEP 434 — `Arena` replaces `MemorySession`); structured concurrency second incubator (JEP 437 — scoped values are inherited by forked subtasks); Vector API fifth incubator (JEP 438).

## Language changes

Nothing final. Record-pattern inference is the one that survives into your 21 code:

```java
import java.util.*;

record Box<T>(T value) {}
record Pair<A, B>(A left, B right) {}

class Java20Inference {
    // Generic record pattern: the type argument of Box is inferred from the static type of `b`
    // (JEP 432 preview in 20, final in 21 as JEP 440).
    static int len(Box<String> b) {
        if (b instanceof Box(var s)) return s.length();       // s : String, inferred
        return -1;
    }

    static String describe(Pair<String, Integer> p) {
        return switch (p) {
            case Pair(String s, Integer i) when i > 0 -> s + " positive";
            case Pair(var s, var i) -> s + " non-positive";
        };
    }

    public static void main(String[] args) {
        System.out.println(len(new Box<>("hello")) + " " + describe(new Pair<>("x", 0)));
    }
}
```

## Library & API changes

- **`ScopedValue`** (incubator, `jdk.incubator.concurrent`): `ScopedValue.newInstance()`, `ScopedValue.where(k, v).run(r)` / `.call(c)` / `.get()`, `isBound()`, `orElse(x)`. Rebinding inside a nested `where` shadows and is automatically undone on exit. See the snippet below for the final 25 form.
- **`StructuredTaskScope`** second incubator: subtasks inherit scoped values; `ShutdownOnFailure.throwIfFailed()`.
- **`Thread.Builder` API final** shape (`name(prefix, start)`, `inheritInheritableThreadLocals(false)`, `uncaughtExceptionHandler`).
- **`java.net.URL` constructors deprecated** — use `URI.create(...).toURL()`; `new URL(String)` does no validation and resolves hosts in `equals()`.
- **FFM** (JEP 434): `Arena.openConfined()` / `openShared()`, `MemorySegment.ofArray`, `SegmentAllocator` — the shape that went final in [[Java 22]].

```java
// snippet — Scoped values as they look final in Java 25 (JEP 506); incubator in 20 under jdk.incubator.concurrent
static final ScopedValue<String> TENANT = ScopedValue.newInstance();

void handle(Request req) {
    ScopedValue.where(TENANT, req.header("X-Tenant")).run(() -> service.process(req));
}
// anywhere below, on this thread or a forked StructuredTaskScope subtask:
String tenant = TENANT.get();          // throws NoSuchElementException if not bound
```

## JVM & GC changes

- **`Thread.stop()`, `suspend()`, `resume()` and the `ThreadGroup` equivalents now throw `UnsupportedOperationException`** unconditionally (they were deprecated-for-removal since 2). Any library that called `Thread.stop` as a "cancel" hack breaks here, not in 21.
- JFR: thread events (`jdk.ThreadSleep`, `jdk.ThreadPark`) record virtual threads; thread dumps via `jcmd Thread.dump_to_file` improved for structured scopes.
- G1: `-XX:+G1UsePreventiveGC` (introduced in 17, a source of surprise "preventive" young collections) was turned off by default in 20 and later removed. Nothing else to tune.
- No default GC or heap-ergonomics change. The compact-headers and generational-ZGC work lands in [[Java 21]] and beyond.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 429 | Incubator (1st) | Scoped values — immutable, inheritable per-thread context |
| 432 | Preview (2nd) | Record patterns — generic inference, nested patterns, named patterns removed |
| 433 | Preview (4th) | Pattern matching for `switch` — exhaustiveness for generic sealed types |
| 434 | Preview (2nd) | Foreign Function & Memory API — `Arena` |
| 436 | Preview (2nd) | Virtual threads — unchanged semantics |
| 437 | Incubator (2nd) | Structured concurrency — inherits scoped values |
| 438 | Incubator (5th) | Vector API |

## Removed or deprecated

- **Now throwing**: `Thread.stop/suspend/resume`, `ThreadGroup.suspend/resume/stop` (removed outright in [[Java 23]]).
- **Deprecated**: `java.net.URL` constructors; `Thread.getId()` already deprecated in 19; `ThreadGroup.destroy`/`isDaemon`/`setDaemon` deprecated for removal.
- Nothing removed that affects a Boot 3 service.

## Migration notes

1. Treat 20 as a preview build of 21: nothing final shipped, support ended in September 2023. If a job advert says "Java 20" they mean "we are on 17 and looking at 21".
2. If you compiled anything with `--enable-preview` on 19, those class files are **rejected** by 20 (`UnsupportedClassVersionError: preview features are not enabled`). Recompile per JDK version.
3. Record-pattern code written for 19 that used named patterns (`Point(int x, int y) p`) will not compile on 20+; bind the whole value with a type pattern in a nested `instanceof` instead.
4. Any library calling `Thread.stop` — old test frameworks, some scheduler "kill" paths — throws on 20+. Replace with interruption and cooperative cancellation.

## Interview questions on this version

**Q1. Why is `ThreadLocal` a bad fit for virtual threads?**
Three reasons. It is *mutable* from anywhere, so a value can change under you. It is *unbounded in lifetime* — it lives as long as the thread, and virtual threads are often short-lived but can also be pooled by nobody, so leaks are silent. And it is *expensive to inherit*: `InheritableThreadLocal` copies the whole map per child, which with a million virtual threads is a real memory cost. `ScopedValue` is immutable, bounded to a `run`/`call` extent, and shared by reference with subtasks.

**Q2. Can a scoped value be rebound?**
Yes, with a nested `ScopedValue.where(...)` — the inner binding shadows the outer for the inner extent and is undone on exit. What you cannot do is `set()` from deeper in the call stack; there is no setter.

**Q3. What changed for generic record patterns in 20?**
Type-argument inference. `record Box<T>(T t)` can be matched with `case Box(var s)` against a `Box<String>` and `s` is a `String` — before 20 you had to write `Box<String>(var s)`. The inference uses the same machinery as diamond and lambda typing.

**Q4. Why did named record patterns get removed?**
`Point(int x, int y) p` bound both the components and the whole; the designers found it was rarely needed and made the grammar ambiguous with upcoming features. If you need the whole value, use a type pattern `Point p` and call accessors.

**Q5. Is there anything in 20 a hiring manager would expect you to have used?**
No. The honest answer: "20 was all previews; the features it previewed — virtual threads, record patterns, switch patterns — are what I use on 21. Scoped values, which started in 20, went final in 25."

## Preview → final path of the headline feature

```mermaid
flowchart LR
    n1["20: scoped values<br/>incubator (JEP 429)"] --> n2["21: 1st preview<br/>(JEP 446)"]
    n2 --> n3["22: 2nd preview<br/>(JEP 464)"]
    n3 --> n4["23: 3rd preview<br/>(JEP 481)"]
    n4 --> n5["24: 4th preview<br/>(JEP 487)"]
    n5 --> n6["25 LTS: final<br/>(JEP 506)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 20 — Preview → final path of the headline feature.excalidraw]]
> [[Java 20 — Preview → final path of the headline feature.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Related
### Prerequisites
- [[Java 19]] — the first previews of everything 20 re-previews
### Builds on this
- [[Structured Concurrency & Scoped Values]] · [[Virtual Threads]] · [[Pattern Matching]] · [[Records]] · [[Generics & Wildcards]]
### Next version
- [[Java 21]] — the LTS where all of this becomes final; scoped values finish in [[Java 25]]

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
- [ ] Where do our services use `ThreadLocal` (MDC for logging, Spring `RequestContextHolder`, `SecurityContextHolder`)? Which of those would need scoped values before we switch to virtual threads?
- [ ] Does Micrometer context propagation (`ContextSnapshot`) interact with scoped values yet?

Sources: https://openjdk.org/projects/jdk/20/ · https://openjdk.org/jeps/429 · https://openjdk.org/jeps/432 · https://openjdk.org/jeps/436
