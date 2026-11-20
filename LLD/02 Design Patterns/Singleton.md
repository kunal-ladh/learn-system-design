---
title: Singleton
type: pattern
category: Creational
tier: core
tags: [pattern, creational, core]
aliases: [Singleton pattern, Enum singleton, Holder idiom, Double-checked locking singleton]
summary: "Singleton guarantees one instance per process and a global way to reach it — a connection pool, a configuration snapshot, a metrics registry, the parking lot in a toy — and the interview is about knowing the safe Java forms (enum, holder idiom, eager static, double-checked locking with volatile), the costs (hidden global state, untestable callers, lifecycle you cannot control, one-per-classloader not one-per-cluster), and the better default: construct one instance and inject it."
related: ["[[Design Patterns Overview]]", "[[Double-Checked Locking & Safe Publication]]", "[[Dependency Inversion Principle]]", "[[Factory Method]]", "[[Design a Parking Lot]]", "[[Design a Logging Framework]]", "[[Design a Rate Limiter]]"]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Singleton

> [!abstract] In one sentence
> "Exactly one, reachable from anywhere" is a real requirement for a handful of things — pools, registries, caches of immutable config — and Java gives you a safe one-liner for it (`enum Registry { INSTANCE; }`) and a lazy one (the holder idiom); but a Singleton is global mutable state with a hidden dependency, so the SDE-2 answer is "one instance, created by the composition root and injected" and the pattern is kept for the case where injection is impossible.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Three `getInstance()` implementations: a plain lazy `if (instance == null) instance = new X();`, a `synchronized` version, and double-checked locking without `volatile`. Which is wrong under concurrency, which is correct but slow, and which is subtly broken by the memory model — and what single-line form makes all three unnecessary?

## Intent

Ensure a class has only one instance and provide a global point of access to it.

## Problem it solves (the smell)

Two connection pools opened to the same database because two services each built one; a configuration re-read from disk on every call; a metrics registry whose counters are split across instances; `new ParkingLot()` in a test and in production meaning different lots. Something must be shared, and the pattern names the sharing. The trouble starts when "shared" becomes "reachable from anywhere by a static call".

## Structure

```mermaid
classDiagram
    class ConnectionPool {
        -ConnectionPool()
        +getInstance() ConnectionPool
        +borrow() Connection
        +release(Connection)
    }
    class Config {
        <<enumeration>>
        INSTANCE
        +get(key) String
    }
    class Caller
    Caller ..> ConnectionPool : getInstance()
    Caller ..> Config : INSTANCE
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Singleton — Structure.excalidraw]]
> [[Singleton — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: just the **Singleton** (private constructor, static accessor, the instance). The injected alternative has the same class without the static accessor and a composition root that creates it once.

## Java implementation

The four safe forms, with the reason each works:

```java
import java.util.*;
import java.util.concurrent.atomic.*;

enum AppConfig {                                                   // 1. enum: JVM guarantees one instance, serialisation-safe, reflection-proof
    INSTANCE;
    private final Map<String, String> values = new HashMap<>(Map.of("region", "ap-south-1", "pool.size", "20"));
    public String get(String key) { return values.get(key); }
}

final class MetricsRegistry {                                      // 2. holder idiom: lazy, thread-safe by class-initialisation rules, no locks
    private final Map<String, AtomicLong> counters = new java.util.concurrent.ConcurrentHashMap<>();
    private MetricsRegistry() {}
    private static final class Holder { static final MetricsRegistry INSTANCE = new MetricsRegistry(); }
    static MetricsRegistry getInstance() { return Holder.INSTANCE; }   // Holder is initialised on first access, exactly once
    long increment(String name) { return counters.computeIfAbsent(name, k -> new AtomicLong()).incrementAndGet(); }
}

final class IdGenerator {                                          // 3. eager static: simplest when construction is cheap and always needed
    private static final IdGenerator INSTANCE = new IdGenerator();
    private final AtomicLong seq = new AtomicLong();
    private IdGenerator() {}
    static IdGenerator getInstance() { return INSTANCE; }
    String next() { return "id-" + seq.incrementAndGet(); }
}

final class ConnectionPool {                                       // 4. double-checked locking: only when you need lazy + a constructor argument
    private static volatile ConnectionPool instance;              // volatile: without it another thread can see a half-constructed object
    private final int size;
    private ConnectionPool(int size) { this.size = size; }
    static ConnectionPool getInstance(int size) {
        ConnectionPool local = instance;                           // one volatile read on the fast path
        if (local == null) {
            synchronized (ConnectionPool.class) {
                local = instance;
                if (local == null) instance = local = new ConnectionPool(size);
            }
        }
        return local;
    }
    int size() { return size; }
}

class Demo {
    static void run() {
        System.out.println(AppConfig.INSTANCE.get("region"));                      // ap-south-1
        System.out.println(MetricsRegistry.getInstance().increment("park") + " " + MetricsRegistry.getInstance().increment("park"));   // 1 2
        System.out.println(IdGenerator.getInstance().next());                       // id-1
        System.out.println(ConnectionPool.getInstance(20) == ConnectionPool.getInstance(99));   // true: the argument of the second call is ignored — a smell of this form
    }
}
```

The better default — one instance, injected. The class is ordinary; "one" is a property of the wiring, not of the class:

```java
import java.util.*;

final class ParkingLot {                                           // no static access; tests create as many as they like
    private final String name;
    ParkingLot(String name) { this.name = name; }
    String name() { return name; }
}

final class App {                                                  // composition root: the one place that decides "one"
    private final ParkingLot lot = new ParkingLot("Phoenix Mall");
    private final EntryGate gateA = new EntryGate(lot), gateB = new EntryGate(lot);   // both gates share it by construction
    EntryGate gateA() { return gateA; }
    EntryGate gateB() { return gateB; }
}

final class EntryGate {
    private final ParkingLot lot;
    EntryGate(ParkingLot lot) { this.lot = lot; }
    String lotName() { return lot.name(); }
}
```

## A real example from fintech/backend

In a Spring Boot service every bean is a singleton *by scope*, created once by the container and injected — the pattern's benefit without its static accessor. The things that are genuinely process-wide (the Hikari pool, the Micrometer registry, the Kafka producer — which is thread-safe and expensive, so one per process) are beans; nobody calls `getInstance()`. The anti-pattern shows up as a static `Utils.getRedis()` that makes a class untestable and hides a network dependency.

> [!example] Where Spring and the JDK use it
> `Runtime.getRuntime()`, `Desktop.getDesktop()`, `Toolkit.getDefaultToolkit()`, `Logger` registries, `SecureRandom` instances held statically; Spring's singleton scope (default) with the container as the holder; `java.util.Collections.emptyList()` returns a shared immutable instance (a singleton of a value — harmless because immutable).

## Trade-offs

| You gain | You sacrifice |
|---|---|
| One instance, trivially reachable | A hidden dependency: callers cannot be tested without the real thing |
| No wiring for the shared object | Global mutable state: order-dependent tests, cross-test leaks |
| Lazy forms defer expensive construction | Lifecycle is the classloader's: no clean shutdown, one per classloader, not one per cluster |
| Enum form is one line and safe against reflection/serialisation | The constructor argument problem (see `ConnectionPool`): the first caller's argument wins |

## Related patterns and how to tell them apart

- [[Factory Method]] — a factory that caches and returns one instance is a Singleton the caller cannot see; preferable because the caller depends on an interface.
- [[Dependency Inversion Principle]] — the alternative: depend on an interface, let the composition root provide one instance.
- [[Double-Checked Locking & Safe Publication]] — why form 4 needs `volatile`.
- [[Flyweight]] — many shared instances keyed by intrinsic state, instead of one.

## LLD problems that use it

**In the design:** [[Design a Logging Framework]] (`LogManager` as an enum — loggers are shared by name across the whole process) and [[Design a Parking Lot]] (one physical lot per process — the one defensible place, and even there you say injection is better).

**Deliberately left out almost everywhere else, which is the lesson:** [[Design a Rate Limiter]] (a static instance makes two policies impossible), [[Design an ATM]], [[Design BookMyShow]], [[Design an Elevator System]], [[Design a Cab Booking System]], [[Design a Hotel Booking System]], [[Design a Library Management System]], [[Design Stack Overflow]], [[Design a Pub-Sub System]], [[Design a Stock Exchange]], [[Design a Key-Value Store]], [[Design a Job Scheduler]], [[Design a Text Editor with Undo Redo]], [[Design an In-Memory File System]] — each of those notes lists Singleton under *Not used*, usually with the words "inject it".

## Interview script

"One lot per process is a real constraint, so I could make `ParkingLot` a Singleton — the enum form or the holder idiom are the safe ones, and double-checked locking needs `volatile`. But I would rather construct one instance in the composition root and inject it into the gates: same guarantee, no global state, and my tests can build two lots. If you want a Singleton, this is the one place I would accept it." That answer covers the pattern, the concurrency and the judgement in four sentences.

## Spot the misuse

```java
// snippet — three problems
class RateLimiter {
    private static RateLimiter instance;
    static RateLimiter getInstance() { if (instance == null) instance = new RateLimiter(); return instance; }   // 1: not thread-safe: two instances under a race
    private Map<String, Integer> counts = new HashMap<>();                                                      // 2: shared mutable map, unsynchronised
}
class PaymentService {
    void pay(Order o) { if (!RateLimiter.getInstance().allow(o.userId())) throw new TooManyRequests(); }       // 3: hidden dependency; untestable without the real limiter
}
```

> [!example]- The fix
> Holder idiom or enum for the instance, a `ConcurrentHashMap` (or per-key locks) inside, and `PaymentService(RateLimiter limiter)` so the test passes a permissive one.

## Related

### Prerequisites
- [[Double-Checked Locking & Safe Publication]] — the memory-model reason behind `volatile`

### Builds on this
- [[Factory Method]], [[Flyweight]] — the neighbours above
- [[Dependency Inversion Principle]] — the alternative

### Problems that use it
- [[Design a Parking Lot]] · [[Design a Logging Framework]] · [[Design a Rate Limiter]]

## Personal understanding

> [!question] Explain it without the note
> Write the holder idiom and the enum form from memory, then say in two sentences why you would inject instead.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can write the enum, holder and DCL forms and explain why each is safe
- [ ] I can name when NOT to use it (almost always — inject)
- [ ] I can explain the constructor-argument problem of lazy singletons
- [ ] I can explain Spring's singleton scope versus the pattern to a colleague

## Open questions
- [ ] How does the holder idiom behave when the constructor throws — what does the next `getInstance()` see?
- [ ] "One per cluster" (a leader, a scheduler) — what replaces the Singleton across processes?
