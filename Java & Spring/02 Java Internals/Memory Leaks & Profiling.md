---
title: "Memory Leaks & Profiling"
type: concept
category: Java Internals
tags: [concept, java-internals]
aliases: [Heap dump analysis, JFR, Java Flight Recorder, OutOfMemoryError]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[JVM Flags & Tuning]]", "[[Executors & Thread Pools]]", "[[JVM Architecture & Class Loading]]", "[[HashMap Internals]]", "[[Observability — Micrometer & OpenTelemetry]]"]
summary: "A Java memory leak is a reachable object graph that keeps growing — a static map, a ThreadLocal on a pooled thread, an unclosed stream, a listener never removed, a cache without eviction, a class loader held by a thread — and the way to find it is a heap dump (jcmd GC.heap_dump or -XX:+HeapDumpOnOutOfMemoryError) read by dominator tree in Eclipse MAT, with Java Flight Recorder (OldObjectSample, allocation and GC events) as the always-on, low-overhead profiler for everything that is not a dump."
created: 2026-11-04
updated: 2026-11-04
---

# Memory Leaks & Profiling

> [!abstract] In one sentence
> The GC frees only what is unreachable, so a "leak" in Java is always a reference you forgot you were holding; the dominator tree of a heap dump names the holder in minutes, JFR tells you what allocates and where time goes with ~1 % overhead, and the six usual suspects — static collections, `ThreadLocal` in pools, unclosed resources, listener registrations, unbounded caches and class-loader pins — cover almost every incident you will see.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A Kafka consumer service's old generation grows 50 MB a day and a restart resets it. Heap dumps show millions of `char[]` owned by `String`s. Why is "millions of Strings" not the answer, and what single MAT view gives the real one?

## Definition

A **memory leak** in a managed runtime is unbounded growth of the *live* set: objects that are reachable from a GC root (thread stacks, static fields, JNI references, class metadata) but will never be used again. The JVM cannot distinguish "reachable" from "needed", so the symptom is a rising floor of old-generation occupancy after full or mixed collections, ending in `OutOfMemoryError: Java heap space` or, when the growth is in native memory or Metaspace, an OOM-killed container. **Profiling** is measuring where memory and CPU go in a running process: a **heap dump** is a snapshot of every object and reference (`hprof` format), **Java Flight Recorder (JFR)** is an event-recording engine built into HotSpot since Java 11 (open-sourced from the commercial JDK), and **async-profiler** is the sampling profiler people reach for when JFR's method sampling is not enough.

## Problem solved

Memory bugs are the ones you cannot reproduce on a laptop: they need days of traffic, a specific tenant, a rebalance at the wrong time. The tooling makes them tractable without reproduction. A heap dump taken from the leaking pod is complete evidence, and a dominator tree (which object *exclusively* keeps the most memory alive) answers "who is holding this" without reading code. JFR runs continuously in production at ~1 % overhead, so when an incident happens the previous hour's allocations, GC pauses, thread parks, socket waits and — with `OldObjectSample` — the allocation stacks of objects that survived into old space are already on disk.

## How it works

**The usual suspects.**

1. **Static collections**: a `static Map<String, Session>` or a registry populated per request and never cleared. Reachable forever via the class's `Class` mirror.
2. **`ThreadLocal` on pooled threads**: the value lives as long as the thread; Tomcat and executor threads live as long as the pod. `remove()` in a `finally` or do not use `ThreadLocal` from a pool — see [[Executors & Thread Pools]].
3. **Unclosed resources**: streams, `ResultSet`s, HTTP responses, `KafkaConsumer`s hold native memory and file descriptors; the Java object may be collected but the native side is not, or the object sits in a finalizer queue.
4. **Listener and callback registrations**: subscribing a component to an event bus, a `WatchService`, a metrics registry or Spring's `ApplicationEventMulticaster` without unsubscribing; the publisher holds the subscriber.
5. **Caches without eviction**: a `HashMap` used as a cache, a Caffeine cache without `maximumSize`/`expireAfterWrite`, memoisation on an unbounded key space (user IDs, request IDs).
6. **Class-loader pins**: a thread, `ThreadLocal`, JDBC driver or static singleton that holds a class from a loader keeps every class of that loader in Metaspace — the hot-redeploy leak, now mostly a Groovy/scripting/`MethodHandle` problem — see [[JVM Architecture & Class Loading]].

Also common: inner-class instances holding `this$0` of a large outer object, `substring` on Java 6 (fixed since 7u6), `String.intern()` on unbounded input, and `CompletableFuture` chains that hold large results until the whole chain completes.

```mermaid
flowchart TD
    sym["Old gen floor rising<br/>after GC / pod OOMKilled"] --> where{"heap or non-heap?"}
    where -->|"heap"| dump["jcmd pid GC.heap_dump<br/>or HeapDumpOnOutOfMemoryError"]
    dump --> mat["Eclipse MAT: Leak Suspects,<br/>dominator tree, path to GC roots"]
    mat --> holder["Holder found:<br/>static map / ThreadLocal / cache"]
    where -->|"non-heap"| nmt["NativeMemoryTracking summary,<br/>Metaspace and direct pools"]
    nmt --> loaders["class loaders, direct buffers,<br/>unclosed native resources"]
    sym --> jfr["JFR: OldObjectSample,<br/>ObjectAllocationSample, GC events"]
    jfr --> stack["Allocation stack of the<br/>objects that survive"]
    stack --> holder
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Memory Leaks & Profiling — How it works.excalidraw]]
> [[Memory Leaks & Profiling — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Taking a dump.** `jcmd <pid> GC.heap_dump /dumps/ledger.hprof` (live objects only; add `-all` to include unreachable) or `jmap -dump:live,format=b,file=…`. The JVM pauses for the dump — a few seconds per GB — so do it on one pod drained from the Service, not on all of them. `-XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/dumps` writes one automatically at the fatal OOM, which is why it belongs in every image ([[JVM Flags & Tuning]]).

**Reading a dump.** Open in Eclipse MAT (or IntelliJ's profiler, VisualVM, or `jhat`'s successors). The **histogram** shows classes by instance count and shallow size — this is where you see "millions of `char[]`" and learn nothing. The **dominator tree** shows objects by *retained* size: the one at the top retains everything below it, and it is the `HashMap` or the `ThreadLocalMap` or the `ArrayList` inside a listener. **Path to GC roots** (excluding weak/soft references) from that object names the static field or thread that pins it. MAT's *Leak Suspects* report does the first two steps automatically.

**JFR.** Start at launch (`-XX:StartFlightRecording=disk=true,maxsize=200m,maxage=1d`), or on demand (`jcmd <pid> JFR.start duration=120s filename=/dumps/x.jfr settings=profile`), dump with `jcmd <pid> JFR.dump`, read with JDK Mission Control or `jfr print --events OldObjectSample x.jfr` / `jfr summary`. The events that matter: `jdk.ObjectAllocationSample` (allocation pressure by stack, Java 16+), `jdk.OldObjectSample` (sampled objects that survived; with `path-to-gc-roots=true` it names the holder — the leak detector that needs no dump), `jdk.GarbageCollection` and `jdk.GCPhasePause`, `jdk.ExecutionSample` (CPU profile), `jdk.ThreadPark`/`jdk.JavaMonitorEnter` (lock contention), `jdk.SocketRead`, `jdk.FileRead`, and Java 25's CPU-time profiling (JEP 509) and method timing/tracing (JEP 520) — see [[Java 25]].

## Code

A leak detector you can run in a test: fill, drop references, force a collection, and assert that the live set shrank. The three "leaky" holders below are the real shapes from production.

```java
import java.util.*;
import java.util.concurrent.*;

class LeakShapes {
    // 1. static registry that only grows
    static final Map<String, Object> SESSIONS = new ConcurrentHashMap<>();
    static void onLogin(String sessionId, Object ctx) { SESSIONS.put(sessionId, ctx); }  // no remove on logout

    // 2. ThreadLocal on a pooled thread, never removed
    static final ThreadLocal<List<String>> AUDIT = ThreadLocal.withInitial(ArrayList::new);
    static void audit(String line) { AUDIT.get().add(line); }        // grows for the thread's lifetime
    static void auditFixed(String line, Runnable work) {
        try { AUDIT.get().add(line); work.run(); } finally { AUDIT.remove(); }
    }

    // 3. "cache" with no bound: a HashMap keyed by an unbounded id space
    static final Map<Long, byte[]> PROFILE_CACHE = new HashMap<>();
    static byte[] profile(long userId) {
        return PROFILE_CACHE.computeIfAbsent(userId, id -> new byte[4096]);
    }
}

class LeakProbe {
    // Measures live heap after a forced GC; use in a soak test, never in production code.
    static long liveBytesAfterGc() {
        Runtime rt = Runtime.getRuntime();
        for (int i = 0; i < 3; i++) { System.gc(); try { Thread.sleep(50); } catch (InterruptedException e) { Thread.currentThread().interrupt(); } }
        return rt.totalMemory() - rt.freeMemory();
    }

    static boolean grows(Runnable workload, int rounds) {
        long before = liveBytesAfterGc();
        for (int i = 0; i < rounds; i++) workload.run();
        long after = liveBytesAfterGc();
        return after - before > 10L * 1024 * 1024;                      // > 10 MiB retained across rounds = leak
    }
}
```

**Spot the bug:** `WeakHashMap<Long, Profile>` as the "fix" for shape 3 — `Long` keys outside the cache range are fresh objects nobody else references, so entries vanish immediately; and with interned or cached keys they never vanish. A bounded Caffeine cache with `maximumSize` is the fix, not weak references.

## Performance characteristics

| Tool | Overhead | What it gives | When |
|---|---|---|---|
| Heap dump | STW pause ~1–3 s per GB, file ≈ heap size | complete object graph, retained sizes, GC root paths | post-mortem, one drained pod |
| JFR continuous | ~1 % CPU, 200 MB disk ring | GC, allocation, CPU samples, locks, I/O, old-object samples | always on |
| JFR `profile` settings | ~2–3 % | finer sampling (10 ms), allocation stacks | 2-minute capture during an incident |
| async-profiler | ~1–2 % | wall-clock and native frames, flame graphs | CPU hot spots including JNI/GC |
| `jmap -histo:live` | STW, seconds | class histogram only | quick "what grew" check |
| Native Memory Tracking | 5–10 % | native allocations by JVM subsystem | Metaspace/direct/thread growth |

## Pitfalls

> [!warning] Common mistakes
> - Reading the histogram instead of the dominator tree: `char[]`, `byte[]`, `String` and `Object[]` top every histogram ever taken; they are what leaks are *made of*, not what holds them.
> - Dumping all pods at once: each dump pauses its pod for seconds and writes gigabytes; take one from a pod removed from the Service's endpoints.
> - Calling `System.gc()` in production "to check": with G1 it is a full STW collection unless `ExplicitGCInvokesConcurrent`; use `jcmd GC.run` sparingly and only for diagnosis.
> - Confusing a slow-growing old generation with a leak: G1 compacts old space only in mixed collections, so occupancy between marking cycles rises by design. Compare the floor across several cycles ([[Garbage Collection — G1, ZGC, Shenandoah]]).
> - Soft references as a cache: they are cleared only under memory pressure, so the heap always looks full and GC pauses lengthen; `-XX:SoftRefLRUPolicyMSPerMB` just moves the pain.
> - Leaks in the *native* side look like heap-healthy pods being OOM-killed: direct `ByteBuffer`s (Kafka, Netty), `Inflater`/`Deflater` not `end()`ed, `ZipFile`s, and Metaspace from loader churn.

## How it shows up at work

The predict question is shape 2 or 5: a `@KafkaListener` container thread lives for the pod's lifetime, so a `ThreadLocal` populated per record (an MDC-like context, a per-tenant buffer) or a per-key `HashMap` grows 50 MB a day, and the dominator tree in MAT shows a `Thread` → `ThreadLocalMap` → `ArrayList` chain (or a `HashMap` inside a `@Component`) retaining the strings. `jcmd GC.heap_dump` on one consumer pod cordoned from traffic, MAT's *Leak Suspects*, then *Path to GC Roots* on the top dominator gives the field name. With JFR already recording (`StartFlightRecording` in the image), `jfr print --events OldObjectSample` on the last hour often skips the dump entirely. In Datadog, `jvm.gc.old_gen_size` sampled right after each mixed collection is the leak graph; the JVM runtime metrics integration also exposes `jvm.buffer_pool.direct.used` for the native side. Before you have any of that, the only alternative is the one you have been using: restart the pod on a schedule — which is why the dumps-on-a-volume and JFR flags in [[JVM Flags & Tuning]] come first.

## Interview questions

1. **How can a garbage-collected language leak memory?** Objects stay reachable from a root through references the program no longer needs; the GC cannot know intent.
2. **Name five common leak sources.** Static collections, `ThreadLocal` on pooled threads, unclosed resources, listeners never unregistered, unbounded caches; plus class-loader pins in Metaspace.
3. **Shallow vs retained size?** Shallow is the object's own bytes; retained is everything that would become unreachable if it were collected — the dominator tree ranks by retained size, which is what finds leaks.
4. **How do you take a heap dump in production safely?** `jcmd <pid> GC.heap_dump` on one pod removed from traffic, or rely on `-XX:+HeapDumpOnOutOfMemoryError` with a path on a volume; expect a STW pause of seconds per GB.
5. **What is JFR and what does it cost?** HotSpot's built-in event recorder (GC, allocation, CPU samples, locks, I/O, old-object samples) at ~1 % overhead; always-on in production is the intended use.
6. **How do you find a leak without a heap dump?** JFR `OldObjectSample` with `path-to-gc-roots=true`, or allocation sampling by stack to see what keeps being created.
7. **Why are `WeakHashMap` and soft references usually the wrong cache?** Weak entries vanish as soon as the key is unreferenced (useless for value keys); soft entries fill the heap until pressure, lengthening every GC.
8. **What does `OutOfMemoryError: Metaspace` mean?** Class metadata exhausted the Metaspace limit, almost always a class loader that cannot be collected or unbounded class generation.

## Related

### Prerequisites
- [[Garbage Collection — G1, ZGC, Shenandoah]] — what "reachable" and "old generation" mean
- [[JVM Flags & Tuning]] — the flags that make dumps and JFR available

### Builds on this
- [[Executors & Thread Pools]] — `ThreadLocal` and pooled threads
- [[HashMap Internals]] — the `HashMap`-as-cache leak and its resize cost
- [[JVM Architecture & Class Loading]] — class-loader leaks
- [[Observability — Micrometer & OpenTelemetry]] — the JVM metrics that show the trend
- [[Spring Cache Abstraction]] — bounded caches done declaratively
- [[Java 25]] — JFR CPU-time profiling and method tracing

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can list the six leak shapes and the fix for each
- [ ] I can take a heap dump safely and read a dominator tree in MAT
- [ ] I can start, dump and read a JFR recording with `jcmd` and `jfr`
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our services have `HeapDumpOnOutOfMemoryError` pointed at a volume that survives the pod, and which write to the container filesystem?
- [ ] Take a JFR recording of a consumer pod for 10 minutes: what are the top three allocation sites, and are any of them per-record `ThreadLocal`s?
