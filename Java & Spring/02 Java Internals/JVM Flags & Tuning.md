---
title: "JVM Flags & Tuning"
type: concept
category: Java Internals
tags: [concept, java-internals]
aliases: [JVM options, Container-aware JVM, MaxRAMPercentage]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[Memory Leaks & Profiling]]", "[[JVM Architecture & Class Loading]]", "[[JIT, Bytecode & the Interpreter]]", "[[Graceful Shutdown & Kubernetes Probes]]", "[[Performance Tuning a Spring Boot Service]]"]
summary: "A short, opinionated set of JVM flags matters in a container — heap as a percentage of the cgroup limit (-XX:MaxRAMPercentage), an explicit collector, GC logging, heap dump on OOM, exit on OOM, Metaspace and direct-memory caps — because the JVM's defaults were chosen for a developer's machine, and a pod with a memory limit and one CPU is the opposite of that; this note is the checklist and the reasoning behind each line."
created: 2026-11-04
updated: 2026-11-04
---

# JVM Flags & Tuning

> [!abstract] In one sentence
> Tune the JVM by first making it *see* the container (it has since 8u191/10), then sizing the heap as a fraction of the pod limit that leaves room for everything outside the heap, choosing the collector deliberately instead of by machine-class heuristics, and turning on the diagnostics (`-Xlog:gc*`, heap dump on OOM, JFR) *before* the incident, since the flags you need most are the ones you cannot add to a running process.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A pod has `resources.limits.memory: 1Gi` and no JVM flags. How big is the default max heap, which collector runs if the limit is also `cpu: 1`, and what happens to the container when the heap *and* Metaspace both grow to their maximum?

## Definition

JVM flags come in three forms: standard `-X` options (`-Xmx`, `-Xss`, `-Xlog`), `-XX:` options (`-XX:+Flag` boolean, `-XX:Name=value`), and system properties `-D`. The JVM reads them from the command line, from `JAVA_TOOL_OPTIONS` (any launcher, including tools), and from `JDK_JAVA_OPTIONS` (the `java` launcher only, Java 9+) — the environment variables are how you inject flags into a container image without rebuilding it. `java -XX:+PrintFlagsFinal -version` prints every flag with its effective value and whether it was `default`, `ergonomic` (chosen by the JVM from machine size) or `command line`; `jcmd <pid> VM.flags` shows a running process's non-default flags, and `jcmd <pid> VM.set_flag` can change the few marked `manageable` (such as `HeapDumpOnOutOfMemoryError` and `SoftMaxHeapSize`) live.

## Problem solved

The JVM's ergonomic defaults assume a machine whose memory it may use a quarter of and whose CPUs it may use all of. In a container the cgroup limit *is* the machine, and getting it wrong fails in one direction only: the kernel's OOM killer terminates the pod with exit code 137 and no Java stack trace, no heap dump and no log line. Container awareness (JDK-8146115, Java 10, backported to 8u191) made the JVM read the cgroup memory and CPU limits so `MaxRAMPercentage` and `availableProcessors()` are honest; the remaining job is choosing the percentage, because the heap is only one of six native consumers inside the limit.

## How it works

**Memory inside a pod.** The container limit must cover: heap (`-Xmx`), Metaspace (class metadata, 60–200 MB in a Boot 3 service), code cache (`ReservedCodeCacheSize`, up to 240 MB reserved, ~50–100 MB committed), thread stacks (`-Xss` 1 MB × threads, committed lazily), direct byte buffers (`MaxDirectMemorySize`, defaults to the heap size, used by Netty, NIO, Kafka clients), GC data structures (G1 remembered sets and marking bitmaps, 5–10 % of heap), plus `glibc` malloc arenas (often 50–100 MB with many threads; `MALLOC_ARENA_MAX=2` caps it). `jcmd <pid> VM.native_memory summary` with `-XX:NativeMemoryTracking=summary` itemises all of it.

**Heap sizing.** `-XX:MaxRAMPercentage` (default 25) sets the max heap as a fraction of the container limit; `-XX:InitialRAMPercentage` (default 1.5625) sets the initial heap, and `-XX:MinRAMPercentage` (default 50) applies only on tiny limits below ~256 MB. For a service pod the sensible range is **50–75 %**: 75 % for a 4 GB pod with few threads, 50 % for a 1 GB pod where non-heap is proportionally larger. Set `-Xms` equal to `-Xmx` (or `InitialRAMPercentage` = `MaxRAMPercentage`) so the heap does not grow and shrink under load and `-XX:+AlwaysPreTouch` if you want the pages committed at start rather than during the first traffic spike.

```mermaid
flowchart TD
    limit["Pod memory limit 2 GiB"] --> heap["Heap: MaxRAMPercentage=60<br/>~1.2 GiB"]
    limit --> meta["Metaspace ~150 MiB"]
    limit --> code["Code cache ~80 MiB"]
    limit --> stacks["Thread stacks: 200 x 1 MiB<br/>committed lazily"]
    limit --> direct["Direct buffers<br/>Kafka, Netty"]
    limit --> gc["GC structures + malloc<br/>~10% of heap"]
    heap --> ok{"sum < limit?"}
    meta --> ok
    code --> ok
    stacks --> ok
    direct --> ok
    gc --> ok
    ok -->|"no"| kill["exit 137: OOMKilled<br/>no heap dump"]
    ok -->|"yes"| run["JVM OOM instead:<br/>HeapDumpOnOutOfMemoryError works"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[JVM Flags & Tuning — How it works.excalidraw]]
> [[JVM Flags & Tuning — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**CPU.** `availableProcessors()` returns the cgroup CPU quota rounded up (a `cpu: 1500m` limit gives 2), which sizes the common `ForkJoinPool`, GC threads, JIT compiler threads and every "number of cores" default in libraries. `-XX:ActiveProcessorCount=n` overrides it. Fewer than 2 CPUs or less than 1792 MB visible means the JVM considers the machine non-server-class and defaults to **Serial GC** until Java 27 (JEP 523) — always set the collector explicitly.

**Startup.** `-XX:TieredStopAtLevel=1` trades peak performance for fast startup (useful for CLI tools, never for a service). `-Xshare:auto` with an AppCDS archive (`-XX:SharedArchiveFile`, created with `-XX:ArchiveClassesAtExit`) or the Java 24+ AOT cache (`-XX:AOTCache`) cuts class-loading time; see [[JIT, Bytecode & the Interpreter]].

## Code

The flags are plain text, so the "code" is the Dockerfile fragment and a reader of them from inside the process. The Java part shows how to confirm at runtime what the JVM actually sees — the first thing to log at startup in a container.

```java
import java.lang.management.*;
import java.util.*;

class JvmSelfReport {
    static String report() {
        Runtime rt = Runtime.getRuntime();
        RuntimeMXBean mx = ManagementFactory.getRuntimeMXBean();
        StringBuilder sb = new StringBuilder();
        sb.append("cpus=").append(rt.availableProcessors())                 // cgroup-aware since 10 / 8u191
          .append(" maxHeapMiB=").append(rt.maxMemory() / (1024 * 1024))     // = -Xmx or MaxRAMPercentage of limit
          .append(" gc=");
        for (GarbageCollectorMXBean gc : ManagementFactory.getGarbageCollectorMXBeans())
            sb.append(gc.getName()).append(',');                              // "G1 Young Generation" or "Copy" (Serial!)
        sb.append(" args=").append(String.join(" ", mx.getInputArguments())); // includes JAVA_TOOL_OPTIONS
        for (MemoryPoolMXBean pool : ManagementFactory.getMemoryPoolMXBeans())
            if (pool.getName().contains("Metaspace") || pool.getName().contains("CodeHeap"))
                sb.append(' ').append(pool.getName()).append('=')
                  .append(pool.getUsage().getUsed() / (1024 * 1024)).append("MiB");
        return sb.toString();
    }
}
```

```dockerfile
# snippet — the baseline for a Spring Boot 3 service pod (adjust the percentages to the pod size)
ENV JAVA_TOOL_OPTIONS="\
 -XX:MaxRAMPercentage=60 -XX:InitialRAMPercentage=60 \
 -XX:+UseG1GC -XX:MaxGCPauseMillis=200 \
 -XX:MaxMetaspaceSize=256m -XX:MaxDirectMemorySize=256m -Xss512k \
 -XX:+HeapDumpOnOutOfMemoryError -XX:HeapDumpPath=/dumps -XX:+ExitOnOutOfMemoryError \
 -Xlog:gc*,gc+age=trace,safepoint:file=/logs/gc.log:time,uptime,level,tags:filecount=5,filesize=20m \
 -XX:StartFlightRecording=disk=true,maxsize=200m,maxage=1d,dumponexit=true,filename=/dumps/ \
 -Djava.security.egd=file:/dev/./urandom"
```

**Spot the bug:** `-Xmx1500m` *and* `-XX:MaxRAMPercentage=60` on the same line — the explicit `-Xmx` wins silently, and the percentage never applies when the pod size changes in the Helm values. Pick one convention per fleet.

## Performance characteristics

| Flag | Default | Set to | Why |
|---|---|---|---|
| `MaxRAMPercentage` | 25 | 50–75 | the default wastes three quarters of the pod |
| `InitialRAMPercentage` | 1.56 | = max | avoid resize pauses and misleading early RSS |
| `UseG1GC` / `UseZGC` | ergonomic | explicit | 1-CPU pods silently get Serial before Java 27 |
| `MaxGCPauseMillis` | 200 | 100–200 | lower makes G1 shrink young gen; use ZGC for < 10 ms |
| `MaxMetaspaceSize` | unlimited | 256m | turns a loader leak into a diagnosable OOM, not a kill |
| `Xss` | 1m | 512k | 200 threads × 1 MB reserved; deep Spring stacks still fit in 512k |
| `ExitOnOutOfMemoryError` | off | on | a half-dead JVM is worse than a restart in Kubernetes |
| `HeapDumpOnOutOfMemoryError` | off | on + path on a volume | the only post-mortem that answers "what filled the heap" |
| `ActiveProcessorCount` | cgroup quota | leave | override only when the quota is fractional and pools look wrong |

## Pitfalls

> [!warning] Common mistakes
> - Forgetting that `-Xmx` is not the memory footprint. A rule of thumb for Boot 3 services: RSS ≈ heap + 300–500 MB at 200 threads; measure it in Datadog (`container.memory.rss`) before setting the percentage.
> - Setting `requests.memory` far below `limits.memory`: the JVM sizes from the *limit*, the scheduler packs by the *request*, and the node runs out of memory with every pod inside its own limit.
> - Dumps written to the container filesystem vanish with the pod. Mount an `emptyDir` or a PVC for `HeapDumpPath` and JFR files, and ship them off in a `preStop` hook or sidecar.
> - `-XX:+UseContainerSupport` is on by default; disabling it or running an ancient 8u1xx image is how "the JVM thinks it has 64 GB" happens.
> - Copying flags from a blog: `-XX:+UseParallelGC` for throughput, `-XX:+AggressiveOpts` (removed), `-XX:+UseBiasedLocking` (removed in 15), `-noverify` (removed in 27 — see [[Java 27]]). Unknown `-XX` flags fail the JVM start unless `-XX:+IgnoreUnrecognizedVMOptions` is set, which is itself a trap.
> - A `JAVA_TOOL_OPTIONS` set on the node or base image also applies to `jcmd`, `jstack` and `keytool`, which then try to allocate a 60 % heap too — prefer `JDK_JAVA_OPTIONS` when only the service launcher should see the flags.

## How it shows up at work

The predict question: with no flags a 1 GiB pod gets a 256 MiB max heap (25 %), runs Serial GC if it sees one CPU, and when heap and Metaspace both fill it throws `OutOfMemoryError` inside the JVM — unless the *sum* of native consumers crosses the limit first, in which case the kernel kills it with 137. Your OOM-killed Kafka consumer pods are the second case, and the fix is the baseline above: a percentage that leaves room, a Metaspace cap, `ExitOnOutOfMemoryError` so Kubernetes restarts a broken pod quickly (with `terminationGracePeriodSeconds` and the probes from [[Graceful Shutdown & Kubernetes Probes]] in place), and dumps on a volume so the next OOM is explained rather than repeated. Facets exposes these as environment values per service; keep one fleet-wide convention (percentages, never `-Xmx`) so a resize in Helm does the right thing. JFR always-on with a 200 MB ring (`StartFlightRecording=disk=true,maxsize=200m`) costs ~1 % CPU and is the cheapest insurance you can buy — see [[Memory Leaks & Profiling]] for reading it.

## Interview questions

1. **How does the JVM pick the default heap in a container?** 25 % of the cgroup memory limit (`MaxRAMPercentage`), 1.5625 % initial; container-aware since 10 and 8u191.
2. **Why can a pod be OOM-killed while the heap is only 60 % used?** Non-heap memory — Metaspace, code cache, thread stacks, direct buffers, GC structures, malloc — lives inside the same cgroup limit; the kernel kills on the total.
3. **Which collector does the JVM choose with 1 CPU?** Serial, because the machine is not server-class; G1 only with ≥ 2 CPUs and ≥ 1792 MB until Java 27 made G1 the default everywhere.
4. **`JAVA_TOOL_OPTIONS` vs `JDK_JAVA_OPTIONS`?** The first is read by every JVM launch including tools; the second only by the `java` launcher (Java 9+). Both are visible in `RuntimeMXBean.getInputArguments()`.
5. **What is the first flag you add for diagnosability?** `-XX:+HeapDumpOnOutOfMemoryError` with a path on a persistent volume, then `-Xlog:gc*` to a file, then always-on JFR.
6. **What is `-XX:+ExitOnOutOfMemoryError` for?** Terminate immediately on the first OOM instead of limping along with dead threads; in Kubernetes a restart is the better failure mode.
7. **How do you see what flags a running JVM has?** `jcmd <pid> VM.flags` (non-default) or `-XX:+PrintFlagsFinal` at start; some flags are `manageable` via `jcmd VM.set_flag`.

## Related

### Prerequisites
- [[JVM Architecture & Class Loading]] — the memory areas these flags size
- [[Garbage Collection — G1, ZGC, Shenandoah]] — the collectors these flags select

### Builds on this
- [[Memory Leaks & Profiling]] — using the dumps and recordings the flags enable
- [[Performance Tuning a Spring Boot Service]] — the service-level view
- [[Graceful Shutdown & Kubernetes Probes]] — what happens after `ExitOnOutOfMemoryError`
- [[Embedded Servers & Thread Pools]] — the thread counts behind the stack budget
- [[Java 27]] — G1 default everywhere, `-noverify` removed

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can list the six native memory consumers inside a pod limit
- [ ] I can write the baseline flag set for a 2 GiB Boot 3 pod from memory
- [ ] I can explain exit 137 vs `OutOfMemoryError` to an SRE
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What does `VM.native_memory summary` say for the ledger pod after 24 h — where do the non-heap megabytes actually go?
- [ ] Does Facets let us set `JDK_JAVA_OPTIONS` per service, and which services still use a hard `-Xmx`?
