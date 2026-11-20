---
title: "JIT, Bytecode & the Interpreter"
type: concept
category: Java Internals
tags: [concept, java-internals]
aliases: [Tiered compilation, C1 and C2, HotSpot JIT, Bytecode]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[JVM Architecture & Class Loading]]", "[[JVM Flags & Tuning]]", "[[String Internals & String Pool]]", "[[Lambdas & Functional Interfaces]]", "[[Java 24]]", "[[Java 27]]"]
summary: "HotSpot starts every method in a bytecode interpreter that collects profiles, then tiered compilation hands hot methods to C1 (fast, lightly optimised) and finally C2 (slow, aggressively optimised with inlining, escape analysis and speculative assumptions that can deoptimise) — which is why Java warms up, why microbenchmarks lie, and why a freshly scaled pod is slow for its first minute."
created: 2026-11-04
updated: 2026-11-04
---

# JIT, Bytecode & the Interpreter

> [!abstract] In one sentence
> `javac` emits stack-machine bytecode that the JVM first interprets while counting invocations and branches, then compiles in tiers — C1 for quick, profiled native code and C2 for the heavily optimised version — with the freedom to inline across call boundaries, eliminate allocations by escape analysis and guess (then undo the guess by deoptimising) when the profile turns out to be wrong.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A new pod of your ledger service serves its first 500 requests at 3× the p99 of the old pods, then settles. The heap is fine and the connection pool is warm. What is still cold, and which flag would show you it happening?

## Definition

Bytecode is the instruction set of the JVM: a stack machine with ~200 opcodes (`iload`, `invokevirtual`, `getfield`, `ifeq`…) stored per method in the class file, inspectable with `javap -c`. The **interpreter** executes it directly, one opcode at a time, through a template interpreter generated at JVM start. The **JIT compilers** translate bytecode into native machine code: **C1** (the "client" compiler) compiles quickly with simple optimisations and inserts profiling counters; **C2** (the "server" compiler) compiles slowly with the full optimisation set. **Tiered compilation** (default since Java 8) chains them: level 0 interpreter → level 3 C1 with full profiling → level 4 C2; levels 1–2 are C1 variants used when C2 is overloaded or a method is trivial. Compiled code lives in the **code cache** (`-XX:ReservedCodeCacheSize`, 240 MB default with tiering), split into non-method, profiled and non-profiled segments.

## Problem solved

Interpreting is 10–50× slower than native code, but compiling everything up front (the C++ model) throws away two things the JVM exploits: most code runs rarely, and runtime profiles know things a static compiler cannot — which concrete class a virtual call actually sees, which branch is never taken, whether an object escapes the method. The JIT compiles only the hot 2–5 % of methods and uses the profile to make **speculative** optimisations (devirtualise a call because only one receiver type was ever seen, drop a branch because it was never taken), guarded by cheap checks that fall back to the interpreter — **deoptimisation** — if the assumption breaks. This is how dynamic dispatch, interfaces and lambdas end up free in steady state.

## How it works

1. A method starts interpreted. Each invocation and each backward branch (loop iteration) bumps counters in the method's `MethodCounters`.
2. When `invocations + backedges` crosses the tier-3 threshold (`Tier3InvocationThreshold=200`, `Tier3BackEdgeThreshold=60000`, scaled by compiler queue load), a C1 compile is queued on a background compiler thread. The thread keeps interpreting until the code is installed; a long loop is entered mid-way via **on-stack replacement (OSR)**.
3. The C1 code records a profile: receiver types per call site (`invokevirtual`/`invokeinterface`), branch frequencies, `null` seen or not, array types.
4. At the tier-4 threshold (`Tier4InvocationThreshold=5000`, `Tier4BackEdgeThreshold=40000`) C2 compiles using that profile: **inlining** (the master optimisation; `MaxInlineSize=35` bytes for cold callees, `FreqInlineSize=325` for hot ones, depth ≤ 15), **escape analysis** (an object that never leaves the method is scalar-replaced — no allocation), loop unrolling and vectorisation, lock elision and coarsening, dead-code elimination of untaken branches.
5. Every speculation carries an **uncommon trap**. When it fires (a third receiver type appears, the "never taken" branch is taken), the frame is rebuilt for the interpreter, the compiled method is made *not entrant*, and the profile restarts; after `PerMethodRecompilationCutoff=400` recompilations the method stays at C1.

```mermaid
flowchart LR
    src["source"] -->|"javac"| bc["bytecode in<br/>class file"]
    bc --> interp["Level 0: interpreter<br/>counts invocations"]
    interp -->|"hot: ~200 calls"| c1["Level 3: C1<br/>fast code + profiling"]
    c1 -->|"hotter: ~5000 calls"| c2["Level 4: C2<br/>inline, escape analysis"]
    c2 -->|"speculation fails"| deopt["deoptimise:<br/>back to interpreter"]
    deopt --> interp
    c1 --> cache[("code cache")]
    c2 --> cache
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[JIT, Bytecode & the Interpreter — How it works.excalidraw]]
> [[JIT, Bytecode & the Interpreter — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Invocation opcodes.** `invokestatic` (static), `invokespecial` (constructors, `private`, `super`), `invokevirtual` (vtable), `invokeinterface` (itable), and `invokedynamic` — a call site bootstrapped at first execution by a method, which is how lambdas ([[Lambdas & Functional Interfaces]]) and string concatenation ([[String Internals & String Pool]]) are compiled since Java 8/9 without hard-coding a strategy in the class file.

**The interpreter is still there.** Rarely-run code, class initialisers and deoptimised frames all execute in it, and `-Xint` runs a whole program that way (useful once, to prove a bug is not a JIT bug).

## Code

Bytecode for a small method and what the JIT does with it. Read the `javap` output in your head: `iload`/`iadd` push and pop the operand stack; the `for` loop becomes `if_icmpge` + `goto`.

```java
import java.util.*;

class Hot {
    // javap -c Hot | sed -n '/sum/,/ireturn/p'
    //   0: iconst_0   1: istore_2   2: iconst_0   3: istore_3
    //   4: iload_3    5: aload_1    6: arraylength   7: if_icmpge 22
    //  10: iload_2   11: aload_1   12: iload_3   13: iaload  14: iadd  15: istore_2
    //  18: iinc 3, 1  21: goto 4   24: iload_2   25: ireturn
    static int sum(int[] xs) {
        int total = 0;
        for (int i = 0; i < xs.length; i++) total += xs[i];   // backedge counter here
        return total;
    }

    // C2 inlines area() into the loop, sees only Circle at the call site (monomorphic)
    // and devirtualises; a Square appearing later triggers an uncommon trap.
    interface Shape { double area(); }
    record Circle(double r) implements Shape { public double area() { return Math.PI * r * r; } }
    record Square(double s) implements Shape { public double area() { return s * s; } }

    static double totalArea(List<Shape> shapes) {
        double t = 0;
        for (Shape s : shapes) t += s.area();
        return t;
    }

    // Escape analysis: p never leaves the method, so C2 allocates nothing here.
    static int manhattan(int x, int y) {
        record P(int x, int y) { }
        P p = new P(x, y);
        return Math.abs(p.x()) + Math.abs(p.y());
    }
}
```

**What changes if…** you measure `sum` with a `System.nanoTime()` loop for 10 iterations? You time the interpreter and the compile queue, not the code. Use JMH, which runs warm-up iterations until the compiled code is stable, and use `Blackhole` so C2 cannot dead-code-eliminate the result.

## Performance characteristics

| Stage | Relative speed | Compile cost | Notes |
|---|---|---|---|
| Interpreter (0) | 1× | none | profiling counters on every call/backedge |
| C1 full profile (3) | ~5–10× | ~1 ms per method | 30 % slower than level 1 because of profiling |
| C2 (4) | ~20–50× | 10–100 ms per method, can be seconds for huge methods | may deoptimise |
| Warm-up of a Boot 3 service | — | 30–90 s of elevated CPU on 1–2 compiler threads | `-XX:CICompilerCount` |
| Code cache full | drops to interpreter for new methods | — | `CodeCache is full. Compiler has been disabled` |

Compile thresholds scale with load: when the C2 queue is long, the JVM raises the thresholds, so a heavily loaded cold pod compiles *later*, not sooner.

## Pitfalls

> [!warning] Common mistakes
> - Trusting a benchmark without warm-up or without a sink: C2 removes work whose result is unused, and inlines constants you meant to be variables. JMH exists for this reason.
> - Megamorphic call sites: a `Shape` interface with ≥ 3 receiver types at one call site cannot be inlined (a type profile holds two entries); the call goes through the itable. A `Map<String, Handler>` dispatch over many implementations is honest about this cost; a `switch` over a sealed interface gives the JIT a chance again.
> - Huge methods (> 8000 bytes of bytecode, `HugeMethodLimit`) are **never** compiled — generated code, giant `switch` statements, long `@Bean` methods that build everything.
> - Deoptimisation storms: a class-loading or profile change after warm-up (a new tenant type, a feature flag flipping paths) makes hot code not-entrant and p99 spikes until it recompiles. `-Xlog:jit+deoptimization=debug` or JFR's `Deoptimization` event shows it.
> - Assuming `final` locals or `synchronized` have a fixed cost: lock elision removes uncontended locks on non-escaping objects, and the JIT, not your keyword, decides.

## How it shows up at work

The predict question is JIT warm-up: a scaled-out pod runs the request path in the interpreter and C1 for its first tens of seconds, and a Kubernetes readiness probe that passes on `/actuator/health` says nothing about compiled code. The honest fixes are ordered by cost: give the pod **2 CPUs** so the compiler threads do not fight request threads (one CPU means the JIT and your handlers share a core — the first minute is dreadful); warm the hot paths before readiness with a few synthetic requests; use CDS/AppCDS for class loading; and on Java 24+ the AOT cache (JEP 483, extended by JEPs 514/515 in 25 and 516 in 26 — see [[Java 25]]) persists class loading and, in 25, **method profiles**, so a restarted pod starts C2 earlier. Kafka consumer pods are hit hardest because a rebalance assigns partitions to the cold pod immediately — see [[Kafka Consumers & Consumer Groups]]. Datadog's `jvm.cpu_load.process` sawtooth after every deploy is compile time, and JFR's `Compilation` and `CodeCacheFull` events (see [[Memory Leaks & Profiling]]) name the methods. Java 27 removed the Graal JIT option (`-XX:+UseGraalJIT`, JVMCI) from HotSpot; GraalVM remains the route for native image, which trades JIT warm-up for closed-world AOT — see [[Java 27]].

## Interview questions

1. **What does tiered compilation do?** Runs methods interpreted, then C1 with profiling, then C2 with the profile; balances start-up against peak performance and lets C2 speculate.
2. **What is inlining and why is it the most important optimisation?** Replaces a call with the callee's body, removing call overhead and, crucially, enabling every other optimisation (escape analysis, constant folding, lock elision) across the former boundary.
3. **What is deoptimisation?** Discarding compiled code when a speculative assumption (type profile, untaken branch, class hierarchy) is invalidated; execution resumes in the interpreter from a rebuilt frame.
4. **Monomorphic vs megamorphic call sites?** One receiver type → inlined with a guard; two → bimorphic, still inlined; three or more → virtual call through the vtable/itable, no inlining.
5. **Why do Java microbenchmarks mislead?** No warm-up, dead-code elimination, constant folding, OSR effects, and GC noise; JMH controls all five.
6. **Where does compiled code live and what happens when it runs out?** The code cache; when full the JIT stops compiling and new hot code stays interpreted — raise `-XX:ReservedCodeCacheSize`, and enable `-XX:+UseCodeCacheFlushing` (default on).
7. **What is `invokedynamic` for?** A call site whose target is linked at first execution by a bootstrap method; lambdas, string concatenation, records' `toString`/`equals`/`hashCode` and pattern switches use it.
8. **How does escape analysis save allocations?** If C2 proves an object never escapes the compiled region, its fields become locals (scalar replacement) and no heap allocation happens; this is why short-lived wrappers are usually free in hot code.

## Related

### Prerequisites
- [[JVM Architecture & Class Loading]] — where bytecode comes from and where compiled code is stored

### Builds on this
- [[JVM Flags & Tuning]] — compiler, code-cache and CDS flags
- [[Memory Leaks & Profiling]] — JFR compilation and deoptimisation events
- [[String Internals & String Pool]] — `invokedynamic` string concatenation
- [[Lambdas & Functional Interfaces]] — `invokedynamic` + `LambdaMetafactory`
- [[Performance Tuning a Spring Boot Service]] — warm-up before readiness
- [[Java 24]] · [[Java 25]] · [[Java 27]] — AOT cache and the Graal JIT removal

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard (tiers, thresholds, inlining, deopt)
- [ ] I can name when NOT to rely on it (cold pods, megamorphic sites, huge methods)
- [ ] I have read `javap -c` output for a loop and a lambda
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Run `-XX:+PrintCompilation` on the ledger service locally: how many methods reach level 4 in the first minute, and which are they?
- [ ] Would a readiness warm-up (10 synthetic requests per endpoint) measurably cut the post-deploy p99 spike in Datadog?
