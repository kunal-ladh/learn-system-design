---
title: "Garbage Collection — G1, ZGC, Shenandoah"
type: concept
category: Java Internals
tags: [concept, java-internals]
aliases: [GC, G1GC, ZGC, Shenandoah, Generational GC]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[JVM Flags & Tuning]]", "[[Memory Leaks & Profiling]]", "[[Object Layout & Compact Headers]]", "[[JVM Architecture & Class Loading]]", "[[Java 21]]", "[[Java 25]]", "[[Java 27]]"]
summary: "HotSpot's collectors trade pause time against throughput and footprint: G1 (the default) divides the heap into regions, collects young regions in short stop-the-world pauses and old regions incrementally in mixed collections after concurrent marking, aiming at a pause-time goal; ZGC and Shenandoah do marking and compaction concurrently with load barriers for sub-millisecond pauses, and since Java 23/25 both are generational — choosing and sizing them is what decides whether a Kubernetes pod is OOM-killed or just slow."
created: 2026-11-04
updated: 2026-11-04
---

# Garbage Collection — G1, ZGC, Shenandoah

> [!abstract] In one sentence
> All three production collectors rely on the generational hypothesis (most objects die young) and reachability from roots, but they differ in *when* they stop your threads: G1 pauses to copy live objects out of young and selected old regions and only marks concurrently; ZGC and Shenandoah also *move* objects concurrently, hiding the relocation behind a barrier on every reference load, so pauses stay under a millisecond regardless of heap size.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your pod has a 2 GB limit and `-Xmx1500m`. G1 heap usage sits at 1.4 GB after every young collection, pauses are 30 ms, and the pod is OOM-killed twice a day. Is this a GC problem, a leak, or a sizing problem — and what single graph would tell you?

## Definition

A tracing collector finds every object reachable from **roots** (thread stacks, static fields, JNI handles, class metadata) and reclaims the rest; HotSpot's collectors are also **generational** — the heap is split into a young generation that is collected often and cheaply, and an old generation collected rarely. **G1** (Garbage-First, default since Java 9) divides the heap into equal regions (1–32 MB, chosen so there are about 2048) that are dynamically young (eden, survivor), old or **humongous** (objects of at least half a region, allocated directly into contiguous old regions). **ZGC** (production since 15, generational since 21, generational-only since 24) and **Shenandoah** (production since 15, generational final in 25) are **concurrent compacting** collectors: they mark *and* relocate while application threads run, using a **load barrier** on reference reads to fix up pointers to moved objects. Serial and Parallel remain for small heaps and batch jobs.

## Problem solved

Stop-the-world compaction of a large heap takes seconds — unacceptable for a latency-sensitive service — but never compacting leads to fragmentation and eventually a full collection anyway. G1's answer is incremental: collect a *set* of regions per pause, choosing the ones with the most garbage first (hence the name), and size that set to fit a **pause-time goal** (`-XX:MaxGCPauseMillis=200` by default). ZGC's and Shenandoah's answer is to remove the heap size from the pause equation altogether: pauses only scan roots and flip phases, and the work proportional to live data runs concurrently. The remaining trade-off is throughput — barriers cost a few percent of CPU — and footprint — concurrent collectors need headroom to allocate into while they are compacting.

## How it works

**G1 cycle.**

1. **Young collection** (stop-the-world): when eden fills, live objects in eden and survivor regions are copied (evacuated) into new survivor regions, and objects older than `MaxTenuringThreshold` (15) are promoted to old regions. The pause is proportional to *live* data, so a service whose requests allocate and drop objects quickly has cheap young pauses. Cross-region pointers from old to young are tracked in per-region **remembered sets** fed by a write barrier, so a young collection does not scan the whole old generation.
2. **Concurrent marking** starts when old occupancy crosses the **IHOP** (`InitiatingHeapOccupancyPercent`, 45 % initially, adaptive since Java 9): an initial-mark piggybacked on a young pause, then concurrent marking using **SATB** (snapshot-at-the-beginning: a write barrier records the *old* value of overwritten references so nothing reachable at the start is missed), then a short remark pause and a cleanup pause that frees fully empty regions.
3. **Mixed collections**: the next several young pauses (`G1MixedGCCountTarget=8`) also evacuate the old regions with the highest garbage ratio, until the reclaimable fraction falls below `G1HeapWastePercent=5`. This is how G1 compacts old space without a full GC.
4. **Full GC** (serial before Java 10, parallel since) happens only when evacuation fails — no free region to copy into — which shows up as `to-space exhausted` in the log and is the signal that the heap is too small or humongous objects are fragmenting it.

A snapshot of a small G1 heap: regions are typed dynamically, humongous objects take contiguous regions, and a mixed collection picks the old regions with the most garbage.

> [!example] G1 heap as regions (16 of ~2048)
> ![[Garbage Collection — G1, ZGC, Shenandoah — G1 heap as regions (16 of ~2048).excalidraw]]
> [[Garbage Collection — G1, ZGC, Shenandoah — G1 heap as regions (16 of ~2048).excalidraw|Open in Excalidraw]] — E = eden, S = survivor, O = old, H = humongous (contiguous), F = free. Amber = old regions chosen for the next mixed collection because they are mostly garbage.

%% excalidraw-spec
{"kind": "grid", "title": "G1 heap as regions (16 of ~2048)", "col_labels": ["", "0", "1", "2", "3", "4", "5", "6", "7"],
 "row_labels": ["", "row 0", "row 1"],
 "rows": [ ["E", "E", "S", "O", "O", "H", "H", "F"], ["E", "O", "O", "F", "S", "O", "F", "F"] ],
 "highlight": [ [1, 4], [2, 2] ],
 "caption": "E = eden, S = survivor, O = old, H = humongous (contiguous), F = free. Amber = old regions chosen for the next mixed collection because they are mostly garbage."}
%%

```mermaid
flowchart TD
    alloc["Allocation in eden<br/>(TLAB bump pointer)"] --> full{"eden full?"}
    full -->|"yes"| young["Young pause: evacuate<br/>eden+survivor, promote"]
    young --> ihop{"old occupancy<br/>> IHOP?"}
    ihop -->|"no"| alloc
    ihop -->|"yes"| mark["Concurrent marking (SATB)<br/>remark, cleanup"]
    mark --> mixed["Mixed collections:<br/>young + garbage-first old"]
    mixed --> waste{"reclaimable<br/>< 5%?"}
    waste -->|"yes"| alloc
    waste -->|"no"| mixed
    young -->|"to-space exhausted"| fullgc["Full GC (parallel)"]
    fullgc --> alloc
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Garbage Collection — G1, ZGC, Shenandoah — How it works.excalidraw]]
> [[Garbage Collection — G1, ZGC, Shenandoah — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**ZGC.** The heap is managed in pages; marking and relocation are concurrent, and pauses (start mark, end mark, start relocate) touch only roots. ZGC stores GC metadata in the pointer itself — **coloured pointers** (marked, remapped, finalizable bits in the high bits of the 64-bit address) — so the load barrier can test one bit to decide whether a reference needs healing (self-healing: the barrier fixes the pointer in place). Generational ZGC (JEP 439 in [[Java 21]], default in 23 by JEP 474, the non-generational mode removed in 24 by JEP 490) adds a young generation so that short-lived garbage is collected without re-marking the whole heap, which cut both CPU overhead and the heap headroom needed. Pauses are typically under 1 ms independent of heap size; `-XX:SoftMaxHeapSize` lets it uncommit memory it does not need.

**Shenandoah.** Red Hat's collector reaches the same goal with a different trick: **load-reference barriers** and forwarding pointers stored in the object (originally a Brooks pointer word before every object; since Shenandoah 2.0 reusing the mark word), so no spare address bits are needed and it works with compressed oops. Generational Shenandoah was experimental in 24 (JEP 404) and became final in [[Java 25]] (JEP 521), enabled with `-XX:+UseShenandoahGC -XX:ShenandoahGCMode=generational`. Shenandoah ships in OpenJDK builds from Red Hat, Amazon Corretto, Azul and others, but **not** in Oracle's JDK builds.

## Code

Reading a GC log is the skill; this program produces one. Run it with `-Xlog:gc*:file=gc.log -Xmx256m` and compare G1 against `-XX:+UseZGC`: the humongous allocations (arrays above half a region) are what make G1 fragment.

```java
import java.util.*;

class GcPressure {
    static final List<byte[]> retained = new ArrayList<>();

    static void run(int seconds) throws InterruptedException {
        long end = System.currentTimeMillis() + seconds * 1000L;
        Random rnd = new Random(42);
        while (System.currentTimeMillis() < end) {
            byte[] shortLived = new byte[rnd.nextInt(64 * 1024)];   // dies young: cheap for every collector
            if (rnd.nextInt(100) == 0) {
                retained.add(new byte[2 * 1024 * 1024]);            // humongous on a 1-4 MB region: old-gen pressure
                if (retained.size() > 32) retained.remove(0);       // bounded, so no leak: steady state
            }
            if (shortLived.length == 0) Thread.onSpinWait();
        }
    }

    // What the log lines mean (G1):
    //   GC(12) Pause Young (Normal) (G1 Evacuation Pause) 180M->40M(256M) 6.1ms
    //   GC(13) Pause Young (Concurrent Start) ...          <- IHOP crossed, marking begins
    //   GC(15) Pause Young (Mixed) 200M->90M(256M) 12.3ms   <- old regions included
    //   GC(20) Pause Full (G1 Compaction Pause) ...         <- evacuation failed: heap too small
}
```

## Performance characteristics

| Collector | Pause | Throughput cost | Footprint headroom | Best for |
|---|---|---|---|---|
| Serial | STW, proportional to live set | lowest | minimal | < 2 CPUs or < 2 GB; the default there until Java 27 |
| Parallel | STW, multi-threaded | low | small | batch jobs, max throughput |
| G1 | 10–200 ms young/mixed; rare full GC | ~5–10 % (barriers + concurrent threads) | ~10 % reserve (`G1ReservePercent`) | default for services; 1–32 GB heaps |
| ZGC (generational) | < 1 ms, independent of heap | ~5–15 % | needs 10–20 % free to relocate into | p99-sensitive, large heaps; 64-bit only, no compressed oops |
| Shenandoah (generational) | < 10 ms typically | similar to ZGC | similar | same niche; available on more platforms and with compressed oops |

Until [[Java 27]] (JEP 523) the JVM chose **Serial** when it saw fewer than 2 CPUs or less than 1792 MB of memory — which describes many Kubernetes pods with `cpu: 1` — so a pod could be running Serial GC while everyone assumed G1. Java 27 makes G1 the default everywhere. JEP 522 in [[Java 26]] reduced G1's barrier synchronisation for a throughput gain of a few percent.

## Pitfalls

> [!warning] Common mistakes
> - Treating heap-after-GC as "used memory": G1 only compacts old space through mixed collections, so a heap that stays at 90 % after young pauses may be fine (marking has not started) or may be a leak — the *after-mixed* or *after-full* occupancy trend is the honest number.
> - Setting `-Xmx` to the container limit: GC headroom, Metaspace, code cache, thread stacks, direct buffers and the `glibc` arena all live outside the heap; the pod gets OOM-killed by the kernel, not by the JVM — see [[JVM Flags & Tuning]].
> - Humongous allocations (big `byte[]` buffers, huge `ArrayList` backing arrays, Jackson serialising a large response) bypass eden, fragment old space and were only collected at marking cycles before Java 8u40's eager reclaim. Keep buffers under half a region or raise `-XX:G1HeapRegionSize`.
> - Tuning `-XX:MaxGCPauseMillis` down to 10 ms on G1: G1 responds by shrinking young generation, which makes collections more frequent and promotes prematurely. Switch to ZGC instead if you need that.
> - `System.gc()` in code or libraries: with G1 it triggers a full STW collection unless `-XX:+ExplicitGCInvokesConcurrent`; `-XX:+DisableExplicitGC` is the usual guard.
> - Reading ZGC's "used" memory: coloured pointers make the heap appear mapped three times in `RSS` on older kernels and tools; use the JVM's own numbers.

## How it shows up at work

The predict question is almost always sizing: a 1.5 GB heap in a 2 GB pod leaves 500 MB for ~150 MB of Metaspace, 50–100 MB of code cache, 200 Tomcat and Kafka threads at up to 1 MB of stack each, Netty or Kafka direct buffers, and native allocator overhead — the kernel OOM-kills the container while the JVM reports the heap as healthy. Datadog's `jvm.gc.old_gen_size` after mixed collections and `container.memory.rss` versus `jvm.heap_memory` on one graph settle it; a flat RSS with a climbing old gen is a leak ([[Memory Leaks & Profiling]]), a climbing RSS with a flat heap is non-heap growth. Your Boot 3 services on Java 17/21 run G1 by default **only if the pod sees ≥ 2 CPUs**; with `cpu: 1` and no explicit `-XX:+UseG1GC` they run Serial — check `jcmd <pid> VM.flags`. Kafka consumer pods with large batches and ZSTD decompression allocate big `byte[]`s that go humongous; `-Xlog:gc+humongous` confirms it. For the ledger's p99 target, generational ZGC on Java 21+ is the credible alternative: sub-millisecond pauses in exchange for roughly 10 % more CPU and a heap sized with 20 % free, and `-XX:SoftMaxHeapSize` to let it hand memory back inside the pod limit.

## Interview questions

1. **Why generational?** Most objects die young, so collecting the young generation frequently reclaims most garbage cheaply; the cost of a copying collection is proportional to live objects, not garbage.
2. **How does G1 avoid scanning the old generation during a young collection?** Remembered sets per region record old-to-young references, maintained by a post-write barrier.
3. **What is a mixed collection?** A young collection that also evacuates a few old regions with the highest garbage ratio, chosen after concurrent marking; the way G1 compacts old space incrementally.
4. **What is SATB?** Snapshot-at-the-beginning marking: a pre-write barrier logs the overwritten reference so objects reachable when marking started are never lost even as the application mutates the graph.
5. **How do ZGC and Shenandoah move objects without stopping the world?** Load barriers: every reference load checks (via coloured-pointer bits or a forwarding pointer) whether the object has moved, and heals the reference; mutators and GC threads can both relocate.
6. **What is a humongous object in G1 and why does it matter?** An object ≥ half a region, allocated into contiguous old regions outside eden; it fragments the heap and is freed only at marking or (since 8u40) eagerly if unreferenced at a young pause.
7. **When would you choose ZGC over G1?** Large heaps or strict p99 targets where 50–200 ms G1 pauses are unacceptable and 5–15 % more CPU plus heap headroom is affordable; generational ZGC (default in 23) made the trade cheaper.
8. **What changed in GC defaults across recent versions?** G1 default since 9 on server-class machines; ZGC generational by default in 23, non-generational removed in 24; generational Shenandoah final in 25; G1 the default in all environments in 27.

## Related

### Prerequisites
- [[JVM Architecture & Class Loading]] — heap, Metaspace and roots
- [[Object Layout & Compact Headers]] — the mark word and age bits GC uses

### Builds on this
- [[JVM Flags & Tuning]] — sizing the heap inside a container
- [[Memory Leaks & Profiling]] — distinguishing leaks from GC behaviour
- [[Performance Tuning a Spring Boot Service]] — GC choice per service
- [[Java 21]] · [[Java 25]] · [[Java 26]] · [[Java 27]] — the version notes behind each claim

Sources: https://openjdk.org/jeps/439 · https://openjdk.org/jeps/474 · https://openjdk.org/jeps/490 · https://openjdk.org/jeps/404 · https://openjdk.org/jeps/521 · https://openjdk.org/jeps/522 · https://openjdk.org/jeps/523

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the G1 cycle (young → marking → mixed → full) on a whiteboard
- [ ] I can explain how a concurrent compacting collector moves objects safely
- [ ] I can read a `-Xlog:gc*` line and say what phase it is and whether it is healthy
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which collector are our `cpu: 1` pods actually running (`jcmd VM.flags`), and did anyone set `-XX:+UseG1GC` explicitly?
- [ ] Trial generational ZGC on one ledger pod: what happens to p99, CPU and RSS over a day?
