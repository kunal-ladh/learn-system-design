---
title: Java Memory Model
type: concept
category: Java Internals
tags: [concept, java-internals, concurrency]
aliases: [JMM, Happens-before, Volatile semantics]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Locks & Atomics]]", "[[Executors & Thread Pools]]", "[[CompletableFuture]]", "[[ConcurrentHashMap Internals]]", "[[Immutability in Java]]", "[[JIT, Bytecode & the Interpreter]]"]
summary: "The Java Memory Model (JSR-133) defines which writes a read may observe through the happens-before relation — program order, monitor unlock→lock, volatile write→read, Thread.start/join, final-field freeze, transitivity — so that correctly synchronised programs behave sequentially consistently while the JIT and CPU are still free to reorder everything else; it is the rulebook behind volatile, double-checked locking and every 'works on my laptop' race."
created: 2026-11-04
updated: 2026-11-04
---

# Java Memory Model

> [!abstract] In one sentence
> The JMM does not promise that a thread sees other threads' writes in program order; it promises that if an action *happens-before* another — through program order, a lock release and acquire, a volatile write and read, thread start and join, or chains of those — then the second sees the first, and a program with no data races on that relation behaves as if it ran on one sequentially consistent machine.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Thread A does `data = 42; ready = true;`. Thread B loops `while (!ready) {}` then prints `data`. Neither field is volatile. Name the two different wrong outcomes that are both legal.

## Definition

The Java Memory Model, part of the Java Language Specification (chapter 17, rewritten by JSR-133 for Java 5), specifies the possible values a read of a shared field or array element may return given the writes of all threads. Its core is the **happens-before** partial order: if write *w* happens-before read *r* and no other write to the same variable intervenes in that order, *r* must see *w*; if a read and a write to the same variable are not ordered by happens-before, the program has a **data race**, and the read may see the old value, the new value, or — for a non-volatile `long`/`double`, which JLS 17.7 allows to be written as two 32-bit halves — a torn mix of both (64-bit HotSpot writes them atomically in practice; the spec does not promise it). The model is deliberately weak so that the compiler (see [[JIT, Bytecode & the Interpreter]]) and the CPU may reorder, cache in registers and eliminate loads whenever the reordering is invisible to a correctly synchronised program.

## Problem solved

Without a memory model, "does thread B see A's write?" has no answer that is both portable and fast: x86 is strongly ordered, ARM (Graviton, Apple Silicon) is not, and the JIT hoists loads out of loops regardless of hardware. The JMM gives programmers one portable guarantee — **data-race-free programs are sequentially consistent** — and gives implementers freedom everywhere else. It also fixes the two famous pre-Java-5 bugs: double-checked locking was broken because the constructor's writes could be reordered after the reference publication, and `final` fields could be observed with default values; JSR-133 made volatile a two-way barrier and gave `final` a freeze at the end of the constructor.

## How it works

The happens-before rules you must be able to list:

1. **Program order**: each action in a thread happens-before every later action in that thread (as written, not as executed — reordering is allowed when it is unobservable within the thread).
2. **Monitor lock**: an unlock of a monitor happens-before every subsequent lock of the same monitor. `synchronized` blocks therefore publish everything written inside them.
3. **Volatile**: a write to a volatile field happens-before every subsequent read of that field. Crucially, the writes *before* the volatile write become visible too — volatile is a publication fence, not just a flag.
4. **Thread start**: `t.start()` happens-before any action in `t`. **Thread join**: every action in `t` happens-before `t.join()` returning.
5. **Interruption**: `t.interrupt()` happens-before the interrupted thread detecting it.
6. **Final fields**: writes to `final` fields in a constructor happen-before any read of that field through a reference obtained after the constructor completes — as long as `this` does not escape during construction.
7. **Transitivity**: if A hb B and B hb C then A hb C. This is how one volatile flag publishes a whole object graph.
8. **`java.util.concurrent`**: actions before submitting a task to an `Executor`, putting into a `BlockingQueue`, or completing a `Future` happen-before the task runs, the take returns, or `get()` returns. `ConcurrentHashMap` writes happen-before reads that observe them.

```mermaid
flowchart LR
    subgraph a["Thread A"]
        a1["data = 42"] --> a2["ready = true<br/>(volatile write)"]
    end
    subgraph b["Thread B"]
        b1["read ready == true<br/>(volatile read)"] --> b2["read data"]
    end
    a2 -->|"volatile hb"| b1
    a1 -.->|"transitive: data visible"| b2
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java Memory Model — How it works.excalidraw]]
> [[Java Memory Model — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Answering the predict question.** With plain fields, B may spin forever — the JIT hoists `ready` out of the loop into a register because nothing in the loop can change it as far as a single-threaded analysis knows. Or B may exit the loop and print `0`, because the two writes in A can be reordered (or the two reads in B). Making `ready` volatile forbids both: the loop re-reads memory, and rule 3 plus transitivity makes `data = 42` visible.

**What volatile is not.** It gives visibility and ordering, not atomicity of compound operations: `count++` on a volatile is still a lost-update race. For that you need [[Locks & Atomics]] — CAS or a lock — or `LongAdder`.

**Safe publication.** An object is safely published when its reference is made available to other threads through a happens-before edge: a volatile or `final` field, a `synchronized` initialiser, a static initialiser (class init is guarded by the JVM), or a concurrent collection. An immutable object with only `final` fields is safe to publish through a data race — the one case where racy publication is legal — which is the practical reason [[Immutability in Java]] and [[Records]] matter for concurrency.

## Code

Double-checked locking done right, and the same shape done wrong so you can see the race. The holder idiom is the simplest correct alternative because the JVM's class-initialisation lock provides the happens-before.

```java
import java.util.*;
import java.util.concurrent.*;

class Config {
    final Map<String, String> values;          // final: frozen at end of constructor
    Config(Map<String, String> v) { this.values = Map.copyOf(v); }
    static Config load() { return new Config(Map.of("region", "ap-south-1")); }
}

class LazyConfig {
    private static volatile Config instance;    // volatile is what makes DCL legal

    static Config get() {
        Config c = instance;                    // one volatile read on the fast path
        if (c == null) {
            synchronized (LazyConfig.class) {
                c = instance;
                if (c == null) instance = c = Config.load();  // volatile write publishes the object
            }
        }
        return c;
    }
}

class HolderConfig {                            // the simpler correct version
    private static class Holder { static final Config INSTANCE = Config.load(); }
    static Config get() { return Holder.INSTANCE; }   // class init lock = happens-before
}

class BrokenFlag {
    private boolean ready;                      // plain field: no happens-before
    private int data;
    void writer() { data = 42; ready = true; }  // may be reordered
    int reader() { while (!ready) { } return data; }  // may spin forever, or return 0
}

class FixedFlag {
    private volatile boolean ready;
    private int data;
    void writer() { data = 42; ready = true; }  // plain write before volatile write: published
    int reader() { while (!ready) { Thread.onSpinWait(); } return data; }  // 42, guaranteed
}
```

**Spot the bug:** `private static Config instance;` without `volatile`, with the same double-check — a second thread can see a non-null `instance` whose `values` map is still being constructed, unless every field in `Config` is `final`. That is exactly the broken pre-Java-5 DCL.

## Performance characteristics

| Primitive | Cost on x86 | Cost on ARM | Gives |
|---|---|---|---|
| Plain read/write | register or L1 | same | nothing across threads |
| Volatile read | ~free (plain load) | load-acquire | visibility of prior volatile write |
| Volatile write | store + `lock`ed fence (~20–40 cycles) | store-release + fence | publication |
| Uncontended `synchronized` | CAS on the mark word (~20 ns) | similar | mutual exclusion + hb |
| Contended `synchronized` | inflation to OS mutex, parking (µs) | same | same |
| `VarHandle` acquire/release | between plain and volatile | cheaper than volatile on ARM | one-directional ordering |

## Pitfalls

> [!warning] Common mistakes
> - Testing on x86 and shipping to Graviton: your laptop's strong ordering hides reorderings that the ARM nodes in your cluster perform. A race that "never happened" in staging is a race.
> - `volatile` on a reference does not make the referenced object's fields visible unless they were written *before* the volatile write. Mutating a `volatile List` after publishing it is a race.
> - Publishing `this` from a constructor (registering a listener, starting a thread in the constructor) defeats final-field semantics.
> - `synchronized` on a `String` literal or a boxed `Integer`: the interned literal is shared JVM-wide, and `Integer` locks collide inside the cache range — see [[Boxing, Integer Cache & Numeric Pitfalls]].
> - Believing `Thread.sleep` or `System.out.println` "fix" a race: they change timing, not ordering, and the bug returns under load.
> - Relying on benign-looking races in `HashMap`: a racy `put` can corrupt the table and make `get` loop — see [[HashMap Internals]].

## How it shows up at work

Most of the JMM in your Spring Boot 3 services is handled by the frameworks: a `@KafkaListener` runs on a container thread, and Spring Kafka hands records across threads through `BlockingQueue`s and `Executor`s that carry the rule-8 happens-before, so a record's fields are visible without you adding `volatile`. Where it leaks through is your own code: a `@Component` with a lazily initialised cache field read by many request threads (use `volatile` or a `ConcurrentHashMap`, see [[ConcurrentHashMap Internals]]), a feature-flag holder refreshed by a `@Scheduled` task and read by Tomcat threads (`volatile` or `AtomicReference`), and a metrics counter incremented from many threads (`LongAdder`, not `volatile int`). Singleton beans are shared by every request thread, so any mutable field on one is a shared variable under this model. Virtual threads ([[Virtual Threads]]) change the scheduler, not the memory model: the same happens-before rules apply, and `synchronized` still publishes.

## Interview questions

1. **What is happens-before?** A partial order over actions; if A hb B then A's effects are visible to B. Built from program order, monitor unlock/lock, volatile write/read, thread start/join, final-field freeze and transitivity.
2. **What does `volatile` guarantee and not guarantee?** Visibility and ordering (a volatile write publishes all earlier writes to a later volatile reader); not atomicity of read-modify-write.
3. **Why was double-checked locking broken before Java 5, and what fixed it?** The reference could be published before the constructor's writes; JSR-133 made volatile a full publication fence, so `volatile instance` fixes it; the holder idiom avoids it entirely.
4. **What is a data race, formally?** Two conflicting accesses (at least one write) to the same variable not ordered by happens-before.
5. **How can an immutable object be safely published through a race?** Final-field semantics: writes to final fields in the constructor are visible to any thread that sees the reference, provided `this` did not escape.
6. **Does `synchronized` give visibility or just mutual exclusion?** Both: unlock happens-before the next lock of the same monitor, so everything written inside is visible to the next holder.
7. **Why can a `while (!flag)` loop never terminate?** Without volatile the JIT may hoist the read out of the loop; the thread spins on a register.
8. **What happens-before edges does `ExecutorService.submit` provide?** Actions before submit hb the task's execution; the task's actions hb `Future.get()` returning.

## Related

### Prerequisites
- [[JIT, Bytecode & the Interpreter]] — the reorderings the model allows

### Builds on this
- [[Locks & Atomics]] — the primitives that create happens-before edges
- [[Executors & Thread Pools]] · [[CompletableFuture]] — hand-off edges in `java.util.concurrent`
- [[ConcurrentHashMap Internals]] — a data structure built on volatile reads and CAS
- [[Immutability in Java]] · [[Records]] — final-field publication
- [[Virtual Threads]] — same model, different scheduler
- [[Object Layout & Compact Headers]] — where the monitor lives in the header

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can list the happens-before rules on a whiteboard without looking
- [ ] I can explain why DCL needs volatile and why the holder idiom does not
- [ ] I can spot a racy lazy-init field in a Spring singleton during code review
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our singletons have non-final mutable fields written after construction, and which of those are read from request threads?
- [ ] Run jcstress's `BasicJMM` samples on an ARM machine: can I reproduce the reordering that x86 hides?
