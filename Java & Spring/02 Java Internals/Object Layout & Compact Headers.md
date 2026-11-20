---
title: "Object Layout & Compact Headers"
type: concept
category: Java Internals
tags: [concept, java-internals, memory, object-layout, compact-headers]
aliases: [Object header, Mark word, Klass pointer, Compressed oops, Compressed class pointers, JOL, Project Lilliput, JEP 450, JEP 519, JEP 534]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Boxing, Integer Cache & Numeric Pitfalls]]", "[[HashMap Internals]]", "[[String Internals & String Pool]]", "[[Garbage Collection — G1, ZGC, Shenandoah]]", "[[JVM Flags & Tuning]]", "[[Memory Leaks & Profiling]]", "[[Java Memory Model]]", "[[Java 25]]", "[[Java 27]]"]
summary: "Every HotSpot object is a header (mark word + class pointer), its fields packed largest-first, and padding to 8 bytes; with compressed class pointers the header is 12 bytes, so an Integer is 16 and a Long 24, and a million-entry HashMap<Long, Long> is mostly headers. Compact object headers (Project Lilliput: experimental in Java 24, product in 25 with -XX:+UseCompactObjectHeaders, default in 27) fold the class pointer into a 64-bit mark word, cutting the header to 8 bytes and typical heaps by 10–20% — the note shows the bits, the sizes, how to measure with JOL, and what the change costs."
created: 2026-11-10
updated: 2026-11-10
---

# Object Layout & Compact Headers

> [!abstract] In one sentence
> An object on the HotSpot heap is `[mark word][class pointer][fields…][padding to 8 bytes]`: 8 + 4 header bytes with compressed class pointers, which is why `new Object()` is 16 bytes, `Integer` 16, `Long` 24 and a `HashMap.Node` 32 — and compact object headers (JEP 519, Java 25; default from Java 27) squeeze the class pointer into the mark word, making the header 8 bytes and shrinking a small-object-heavy heap by a tenth to a fifth without touching your code.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> How many bytes does `new long[0]` occupy, and how many does `Long.valueOf(1_000_000)`? Both hold one 8-byte value at most — why would they differ? Then: after `-XX:+UseCompactObjectHeaders`, which of `Integer`, `Long` and `HashMap.Node` gets smaller, and which one does not?

## Definition

- **Header.** Every object starts with a **mark word** (64 bits on 64-bit JVMs: identity hash, GC age, lock state, GC forwarding) followed by a **class pointer** ("klass pointer") to the VM's `Klass` metadata in Metaspace — 32 bits when `-XX:+UseCompressedClassPointers` is on (the default), 64 otherwise. Arrays add a 32-bit length. So a plain object header is 12 bytes and an array header 16.
- **Fields.** Laid out by the VM, not in declaration order: superclass fields first, then this class's fields sorted by size (8-byte `long`/`double`, 4-byte `int`/`float`/compressed references, 2-byte `short`/`char`, 1-byte `byte`/`boolean`), packed to fill alignment gaps (the field-layout algorithm rewritten in JDK 15, JDK-8237767). A `boolean` costs one byte, never one bit.
- **References.** 4 bytes with **compressed oops** (`-XX:+UseCompressedOops`, automatic for heaps up to 32 GB: a 32-bit value shifted left by 3 because objects are 8-byte aligned; "zero-based" with no base addition when the heap fits under 4 GB), 8 bytes beyond 32 GB. `-XX:ObjectAlignmentInBytes=16` extends compressed oops to 64 GB at the cost of more padding.
- **Alignment.** Instance size rounds up to `ObjectAlignmentInBytes` (8). The gap at the end is the "alignment loss" JOL prints.
- **Compact object headers** (Project Lilliput): a single 64-bit mark word that also holds a 22-bit compressed class pointer. JEP 450 made it experimental in Java 24 (`-XX:+UnlockExperimentalVMOptions -XX:+UseCompactObjectHeaders`), JEP 519 made it a product flag in [[Java 25]] (`-XX:+UseCompactObjectHeaders`), and JEP 534 turns it on by default in [[Java 27]] (`-XX:-UseCompactObjectHeaders` opts out). The header drops from 12 to 8 bytes; array headers from 16 to 12; the class pointer's 22 bits cap the number of loaded classes at roughly four million.

## Problem solved

Heaps are dominated by small objects: boxed numbers, `String`s plus their `byte[]`s, map nodes, DTOs, lambdas. For an `Integer`, the header is three quarters of the object; for a `HashMap.Node` more than a third. Knowing the layout is what lets you predict the memory of a data structure before you build it (a `Map<Long, Long>` of ten million entries is ~640 MB of nodes and boxes before the table array), explain why a pod with a 1 GiB limit dies at a cache size that "should fit", and choose between `List<Integer>`, `int[]` and a primitive collection with numbers rather than hope. Compact headers attack the same cost at the VM level: the same program, 10–20% less live heap, fewer GC cycles, the same code.

## How it works

```mermaid
flowchart TD
    s(["new T()"]) --> h{"compact object headers?"}
    h -->|"yes (default in 27)"| h8["header = 8 bytes<br/>mark word incl. 22-bit class ptr"]
    h -->|"no"| cp{"compressed class pointers?"}
    cp -->|"yes (default)"| h12["header = 12 bytes<br/>8 mark + 4 klass"]
    cp -->|"no"| h16["header = 16 bytes<br/>8 mark + 8 klass"]
    h8 --> arr{"array?"}
    h12 --> arr
    h16 --> arr
    arr -->|"yes"| len["+ 4-byte length<br/>elements start aligned to their size"]
    arr -->|"no"| f["superclass fields first,<br/>then fields largest to smallest,<br/>gaps filled with smaller fields"]
    len --> pad["round up to 8 bytes<br/>(ObjectAlignmentInBytes)"]
    f --> pad
    pad --> e(["instance size"])
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Object Layout & Compact Headers — How it works.excalidraw]]
> [[Object Layout & Compact Headers — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**The two mark words.** In the legacy layout the mark word spends 25 bits doing nothing; the identity hash (31 bits, computed lazily on the first `hashCode()`/`System.identityHashCode` call and stored forever — 0 means "not yet computed"), the GC age (4 bits, bumped on each survivor copy until the tenuring threshold) and the lock bits (`01` unlocked, `00` lightweight-locked, `10` inflated monitor, `11` marked for GC) are what matter. Biased locking's bit went unused when biased locking was removed in JDK 18.

> [!example] Legacy 64-bit mark word (JDK 18+)
> ![[Object Layout & Compact Headers — Legacy 64-bit mark word (JDK 18+).excalidraw]]
> [[Object Layout & Compact Headers — Legacy 64-bit mark word (JDK 18+).excalidraw|Open in Excalidraw]] — the class pointer is a separate 32-bit word after this one; 25 bits are wasted

%% excalidraw-spec
{"kind": "grid", "title": "Legacy 64-bit mark word (JDK 18+)", "col_labels": ["", "25 bits", "31 bits", "1 bit", "4 bits", "1 bit", "2 bits"], "row_labels": ["", "mark word"], "rows": [ ["unused", "identity hash", "unused", "GC age", "unused (was biased lock)", "lock"] ], "highlight": [ [0, 1] ], "caption": "the class pointer is a separate 32-bit word after this one; 25 bits are wasted"}
%%

Compact headers reclaim those bits: the compressed class pointer moves into the mark word (22 bits, which forces `Klass` structures into a 1 KB-aligned class space — hence the ~4 million class limit), and a `self-forwarded` bit lets GCs record "this object was forwarded to itself" without needing a separate forwarding pointer during evacuation failure.

> [!example] Compact 64-bit mark word (JEP 450 / 519 / 534)
> ![[Object Layout & Compact Headers — Compact 64-bit mark word (JEP 450 - 519 - 534).excalidraw]]
> [[Object Layout & Compact Headers — Compact 64-bit mark word (JEP 450 - 519 - 534).excalidraw|Open in Excalidraw]] — one 8-byte word carries everything the old 12 bytes did

%% excalidraw-spec
{"kind": "grid", "title": "Compact 64-bit mark word (JEP 450 / 519 / 534)", "col_labels": ["", "22 bits", "4 bits", "31 bits", "4 bits", "1 bit", "2 bits"], "row_labels": ["", "mark word"], "rows": [ ["compressed class pointer", "unused", "identity hash", "GC age", "self-forwarded", "lock"] ], "highlight": [ [0, 0] ], "caption": "one 8-byte word carries everything the old 12 bytes did"}
%%

Locking has to change with it. The old "stack locking" displaced the whole mark word into a lock record on the thread's stack, which would hide the class pointer; the new **lightweight locking** (`-XX:LockingMode=2`, the default since JDK 23) keeps a per-thread lock stack and only flips the lock bits, and with compact headers inflated monitors are found through a side table (`-XX:+UseObjectMonitorTable`) instead of a pointer stored in the header. Compact headers require this mode and compressed class pointers, and they imply them.

**What the sizes become.** Two layouts of the same `Integer`, with compressed oops and class pointers:

> [!example] java.lang.Integer, legacy header: 16 bytes
> ![[Object Layout & Compact Headers — java.lang.Integer, legacy header- 16 bytes.excalidraw]]
> [[Object Layout & Compact Headers — java.lang.Integer, legacy header- 16 bytes.excalidraw|Open in Excalidraw]] — 12 bytes of header around 4 bytes of payload; no padding needed

%% excalidraw-spec
{"kind": "array", "title": "java.lang.Integer, legacy header: 16 bytes", "values": ["mark word 8 B", "klass 4 B", "int value 4 B"], "labels": {"0": "offset 0", "1": "offset 8", "2": "offset 12"}, "highlight": [0, 1], "caption": "12 bytes of header around 4 bytes of payload; no padding needed"}
%%

> [!example] java.lang.Integer, compact header: still 16 bytes
> ![[Object Layout & Compact Headers — java.lang.Integer, compact header- still 16 bytes.excalidraw]]
> [[Object Layout & Compact Headers — java.lang.Integer, compact header- still 16 bytes.excalidraw|Open in Excalidraw]] — 8-byte alignment eats the saving; Long goes 24 -> 16 and HashMap.Node 32 -> 24

%% excalidraw-spec
{"kind": "array", "title": "java.lang.Integer, compact header: still 16 bytes", "values": ["mark word 8 B", "int value 4 B", "padding 4 B"], "labels": {"0": "offset 0", "1": "offset 8", "2": "offset 12"}, "highlight": [0], "caption": "8-byte alignment eats the saving; Long goes 24 -> 16 and HashMap.Node 32 -> 24"}
%%

> [!example] HashMap.Node, legacy header: 32 bytes
> ![[Object Layout & Compact Headers — HashMap.Node, legacy header- 32 bytes.excalidraw]]
> [[Object Layout & Compact Headers — HashMap.Node, legacy header- 32 bytes.excalidraw|Open in Excalidraw]] — 28 bytes of content rounded to 32; with compact headers 24 bytes exactly

%% excalidraw-spec
{"kind": "array", "title": "HashMap.Node, legacy header: 32 bytes", "values": ["mark 8", "klass 4", "int hash 4", "ref key 4", "ref value 4", "ref next 4", "padding 4"], "highlight": [0, 1, 6], "caption": "28 bytes of content rounded to 32; with compact headers 24 bytes exactly"}
%%

The rule of thumb that follows: an object costs `header + fields`, rounded up to 8, and *every reference you store costs 4 bytes plus the whole object it points to*. A `String` of ten ASCII characters is a 24-byte `String` (header 12, `hash` 4, `coder` 1, `hashIsZero` 1, `value` reference 4, padding 2) plus a 32-byte `byte[]` (header 16, 10 bytes, padding 6) — 56 bytes for ten characters, 48 with compact headers.

## Code

Measuring instead of guessing — JOL (`org.openjdk.jol:jol-core`) is the tool the JDK developers use; it reads the real layout through `Unsafe` and the VM flags:

```java
// snippet — needs jol-core on the class path; run with and without -XX:+UseCompactObjectHeaders (Java 25+)
import org.openjdk.jol.info.ClassLayout;
import org.openjdk.jol.info.GraphLayout;
import org.openjdk.jol.vm.VM;

public class Sizes {
    public static void main(String[] args) {
        System.out.println(VM.current().details());                       // oops/klass compression, header size, alignment
        System.out.println(ClassLayout.parseClass(Integer.class).toPrintable());
        System.out.println(ClassLayout.parseClass(Long.class).toPrintable());
        System.out.println(ClassLayout.parseInstance(new long[0]).toPrintable());
        var map = new java.util.HashMap<Long, Long>();
        for (long i = 0; i < 1_000; i++) map.put(i, i);
        System.out.println(GraphLayout.parseInstance(map).totalSize());    // the whole reachable graph: table + nodes + boxes
    }
}
```

Field ordering and the alignment gap, visible without any library by comparing instance sizes through the JVM's own accounting. The `Instrumentation` route is the one that works everywhere:

```java
// snippet — java -javaagent:sizer.jar ...; the agent captures Instrumentation in premain
import java.lang.instrument.Instrumentation;

public class Sizer {
    private static Instrumentation inst;
    public static void premain(String args, Instrumentation i) { inst = i; }
    public static long shallow(Object o) { return inst.getObjectSize(o); }   // header + fields + padding, not the referenced objects
}
```

What field packing does to a class you write — declaration order does not matter, size and alignment do. The sizes in the comments are legacy header / compact header; the middle one is the kind of thing you only get right by measuring:

```java
record Flags(boolean a, boolean b, boolean c, boolean d) {}   // 12 + 4 x 1 = 16 / 8 + 4 = 12 -> 16 (alignment)

record Mixed(long id, int count, boolean active) {}            // legacy: count fills the gap at 12..16, id at 16..24 (8-aligned),
                                                               // active at 24 -> 25 -> 32 bytes; compact: id at 8, count 16, active 20 -> 24

record Refs(String name, String city, int age) {}              // 12 + 4 + 4 + 4 = 24 / 8 + 12 = 20 -> 24, plus the two Strings and their byte[]s

class Layouts {
    static final int LEGACY_HEADER = 12, COMPACT_HEADER = 8, ALIGN = 8;

    static int estimate(int header, int... fieldSizes) {           // rough: ignores gap filling, good enough for budgeting
        int size = header;
        for (int f : fieldSizes) size += f;
        return (size + ALIGN - 1) / ALIGN * ALIGN;
    }

    static void budget() {
        int nodes = 10_000_000;
        long legacy = (long) nodes * (estimate(LEGACY_HEADER, 4, 4, 4, 4) + 2 * estimate(LEGACY_HEADER, 8));   // Node + two Longs
        long compact = (long) nodes * (estimate(COMPACT_HEADER, 4, 4, 4, 4) + 2 * estimate(COMPACT_HEADER, 8));
        System.out.println(legacy / 1_000_000 + " MB vs " + compact / 1_000_000 + " MB before the table array");   // 800 vs 560
    }
}
```

## Performance characteristics

| Object (compressed oops) | Legacy header | Compact header | Where it shows up |
|---|---|---|---|
| `new Object()` | 16 | 8 | locks, sentinels |
| `Integer`, `Boolean`, `Optional<T>` | 16 | 16 (alignment) | boxed collections |
| `Long`, `Double` | 24 | 16 | `Map<Long, …>` keys, timestamps |
| `String` (10 chars) + `byte[]` | 24 + 32 = 56 | 24 + 24 = 48 | every DTO field |
| `HashMap.Node` | 32 | 24 | per map entry, plus the table slot |
| `ArrayList` + `Object[10]` | 24 + 56 | 24 + 56 (gap) | per list |
| `LinkedList.Node` | 24 | 24 (gap) | why `LinkedList` is 6× an `int[]` |
| `TreeMap.Entry` | 40 | 32 | per sorted entry |
| `int[n]` | 16 + 4n | 12 + 4n (elements at 12) | buffers |
| `long[n]` | 16 + 8n | 16 + 8n (elements realigned to 16) | the `long[0]` answer: 16 either way |

Compact headers cost a little CPU on the paths that decode the class pointer from the mark word (type checks, `instanceof`, GC marking) and give back cache locality and fewer GC cycles; the JEP measurements show net throughput gains on allocation-heavy workloads and small losses nowhere significant. Beyond 32 GB heaps, losing compressed oops doubles every reference and typically costs more memory than the extra gigabytes buy — a 31 GB heap often holds more live data than a 40 GB one.

## Pitfalls

> [!warning] What goes wrong
> - Sizing a structure by its payload. `List<Long>` of a million ids is not 8 MB; it is 24 MB of `Long`s plus 4 MB of references plus the backing array's slack. Multiply by header + alignment every time.
> - Assuming a reference is 8 bytes or 4 without checking the heap size: cross 32 GB (`-Xmx33g`) and every reference silently doubles. Check with `-Xlog:gc+heap+coops=info` at startup.
> - Treating `boolean[]` as bits — it is a byte per element; use `BitSet` or a `long[]` bitmap when millions are needed.
> - Reading object size from `Runtime.totalMemory() - freeMemory()` deltas: TLAB allocation, escape analysis and concurrent GC make the number meaningless. Use JOL, `Instrumentation.getObjectSize`, JFR allocation profiling or `jcmd <pid> GC.class_histogram`.
> - Relying on field order through `Unsafe.objectFieldOffset`, hand-written serialisers or agents that assume a 12-byte header: compact headers move every field offset by 4. That is the documented reason for `-XX:-UseCompactObjectHeaders` in Java 27 — a tool that breaks, not the JVM.
> - Calling `hashCode()` on objects you then lock (legacy stack locking): computing the identity hash of a lightweight-locked object inflates the monitor. Lightweight locking (default since 23) removes that interaction.
> - Padding against false sharing with `@jdk.internal.vm.annotation.Contended` in application code: it is ignored unless `-XX:-RestrictContended` is set; pad with explicit `long` fields or accept the sharing.
> - Loading millions of classes (generated proxies, scripting) on compact headers: the 22-bit class pointer caps classes at ~4 million; `java.lang.OutOfMemoryError` for the class space is the symptom.

## How it shows up at work

- **Kubernetes memory limits.** A Boot 3 consumer that deserialises Kafka JSON into DTOs allocates thousands of small objects per message; its live set is mostly headers and `String`s. Turning on compact headers in Java 25 (`JAVA_TOOL_OPTIONS=-XX:+UseCompactObjectHeaders`) on one pod and comparing `jcmd <pid> GC.heap_info` after a warm-up is a one-afternoon experiment that can shave 10–20% off the request or let `-XX:MaxRAMPercentage` stay where it is after a traffic increase.
- **Caches.** An in-memory `Map<Long, Account>` cache sized "by number of entries" needs a per-entry byte budget: `HashMap.Node` 32 + `Long` 24 + the `Account` graph. Measure one entry with JOL's `GraphLayout`, multiply, and compare with the pod limit before choosing between on-heap, Caffeine with a weigher, or Redis.
- **Jackson into `Map<String, Object>`.** Each JSON field becomes a `String` key, a boxed or `String` value and a `LinkedHashMap` entry (40 bytes with the extra `before`/`after` references): a 50-field document costs around 5 KB on the heap. Binding to a record with primitives is a fraction of that.
- **Profiling.** `jcmd GC.class_histogram` sorts classes by total bytes; `[B` (byte arrays behind strings), `java.lang.String`, `HashMap$Node` and boxed numbers at the top is the normal fingerprint of a JSON-heavy service and is not a leak — [[Memory Leaks & Profiling]] shows how to tell them apart.

## Interview questions

1. **What is in an object header?** The mark word (identity hash, GC age, lock bits, forwarding during GC) and the class pointer to the `Klass` in Metaspace; arrays also store their length. 12 bytes with compressed class pointers, 8 with compact object headers.
2. **Why is `new Object()` 16 bytes and `Integer` also 16?** Header 12 + nothing, padded to 8-byte alignment = 16; header 12 + `int` 4 = 16 exactly. With compact headers `Object` is 8 and `Integer` is 8 + 4 padded back to 16.
3. **What are compressed oops and when do you lose them?** 32-bit references that encode a 64-bit address by exploiting 8-byte alignment (shift by 3); available up to 32 GB heaps (64 GB with 16-byte alignment). Above that, references are 8 bytes and the heap needs noticeably more memory for the same data.
4. **Does declaration order affect layout?** No. The VM sorts fields by size, superclass first, and packs smaller fields into gaps. `@Contended` can add padding; nothing else in source changes offsets.
5. **What do compact object headers change?** The class pointer moves into the mark word as a 22-bit compressed pointer, so the header is 8 bytes instead of 12; small objects shrink by 4–8 bytes (often 10–20% of the heap), lightweight locking is required, and the class count is capped around four million. Experimental in 24, product in 25, default in 27.
6. **Where is the identity hash stored and what does it cost?** 31 bits in the mark word, generated on first use and stable thereafter; under legacy stack locking, computing it while the object is locked inflates the lock to a full monitor.
7. **How would you estimate the heap for ten million `Map<Long, Long>` entries?** Per entry: `Node` 32 + two `Long`s 48 + a table slot 4 ≈ 84 bytes → ~850 MB; with compact headers ≈ 600 MB; with a primitive long-to-long map ≈ 160 MB. Say "measure with JOL" after the estimate.
8. **Why can a bigger heap hold less?** Crossing 32 GB disables compressed oops; every reference doubles and most objects grow, so 33 GB can hold less live data than 31 GB. Either stay below 32 GB or go well beyond it.

## Related

### Prerequisites
- [[JVM Architecture & Class Loading]] — `Klass` metadata and Metaspace, which the class pointer references
- [[Boxing, Integer Cache & Numeric Pitfalls]] — why boxed numbers are the objects whose headers dominate

### Builds on this
- [[HashMap Internals]] — the 32-byte `Node`, the table and why load factor is a memory knob
- [[String Internals & String Pool]] — `String` + `byte[]`, compact strings, deduplication
- [[Garbage Collection — G1, ZGC, Shenandoah]] — the GC age bits, forwarding and why fewer bytes mean fewer collections
- [[JVM Flags & Tuning]] — `UseCompressedOops`, `UseCompactObjectHeaders`, `MaxRAMPercentage`
- [[Memory Leaks & Profiling]] — class histograms, JFR allocation profiling, heap dumps
- [[Java Memory Model]] — false sharing and `@Contended` are a layout problem seen from the concurrency side
- [[Java 25]] and [[Java 27]] — JEP 519 and JEP 534 in the release notes

### Questions it answers
- [[Core Java Interview Questions]] — the memory questions
- [[Performance Tuning a Spring Boot Service]] — heap sizing under a container limit

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed. Start by drawing the 16 bytes of an `Integer`.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the header, fields and padding of `Integer`, `Long`, `String` and `HashMap.Node` on a whiteboard
- [ ] I can name when NOT to rely on compact headers (tools that assume offsets, millions of classes)
- [ ] I have measured three classes from our code base with JOL
- [ ] I can explain compressed oops and the 32 GB cliff to a colleague in two minutes

## Open questions
- [ ] Run the JOL snippet on Java 21 and Java 25 (`-XX:+UseCompactObjectHeaders`) for our ledger `Entry` entity: how many bytes per instance, and how much of it is `String`?
- [ ] What does `jcmd <pid> GC.class_histogram` show as the top five classes on the customer service after an hour of traffic — and would compact headers shrink them?
- [ ] Why does JEP 519 require lightweight locking? Write the one-paragraph answer about the displaced mark word.

Sources: https://openjdk.org/jeps/450 · https://openjdk.org/jeps/519 · https://openjdk.org/jeps/534 · https://bugs.openjdk.org/browse/JDK-8237767 · https://github.com/openjdk/jol · https://wiki.openjdk.org/display/HotSpot/CompressedOops
