---
title: Double-Checked Locking & Safe Publication
type: concept
category: Concurrency
tags: [concept, concurrency, memory-model]
aliases: [DCL, Double-checked locking, Safe publication, Lazy initialisation, Holder idiom]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[Java Memory Model & Happens-Before]]", "[[synchronized & Intrinsic Locks]]", "[[Atomics & CAS]]", "[[Singleton]]", "[[Thread-Safe Class Design]]", "[[Immutability & Value Objects]]", "[[Design an LRU Cache]]", "[[Design a Key-Value Store]]"]
summary: "An object is safely published when the thread that reads the reference is guaranteed to see the object fully constructed — which needs a happens-before edge (final fields, volatile, a lock, a concurrent collection, a thread start), not just 'the write happened first'; double-checked locking is the lazy-init idiom that is broken without volatile and correct with it, the holder idiom and enum are the forms that need no locking at all, and the same rule decides whether a cache, a config reload or a plugin registry can be read without a lock."
created: 2026-11-10
updated: 2026-11-10
---

# Double-Checked Locking & Safe Publication

> [!abstract] In one sentence
> The JIT and the CPU may reorder "allocate, construct, assign the reference" into "allocate, assign, construct", so a reader that sees a non-null reference without a happens-before edge can see an object whose fields are still default — `volatile` on the reference (or `final` fields, a lock, or handing the object through a concurrent structure) is what forbids that, which is why double-checked locking needs `volatile`, why the holder idiom and enums are the simpler answer for lazy singletons, and why "I set it in one thread and read it in another" is never enough on its own.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `if (config == null) { synchronized (this) { if (config == null) config = load(); } } return config;` with a plain (non-volatile) field. A second thread reads `config` non-null outside the lock and calls `config.get("x")`. Name the two different wrong things it might observe, and the one keyword that fixes both.

## Definition

- **Publication** — making an object reachable from another thread: assigning it to a shared field, putting it in a collection, passing it to a thread.
- **Safe publication** — publication with a happens-before edge between construction and the reader's use. The JLS-guaranteed ways: a `final` field set in the constructor (readers see its value and everything reachable through it as of construction end), a `volatile` field, a field written under a lock the reader also takes, a concurrent collection (`ConcurrentHashMap`, `BlockingQueue`, `CopyOnWriteArrayList`), `Thread.start`/`join`, `ExecutorService.submit`/`Future.get`, `CompletableFuture` completion.
- **Unsafe publication** — a plain field written in one thread and read in another: the reader may see `null`, the complete object, or a *partially constructed* one (default field values) — all three are legal outcomes under the memory model.
- **Double-checked locking (DCL)** — check without the lock, lock, check again, initialise. Correct in Java 5+ only with a `volatile` reference (the second read inside the lock is what prevents double initialisation; the volatile is what prevents seeing a half-built object).
- **Holder idiom** — `static final class Holder { static final T INSTANCE = create(); }`: class initialisation is guaranteed thread-safe and lazy by the JVM, with no volatile and no lock on the read path.
- **Immutable objects** (all fields `final`) are safe to publish through *any* mechanism — the one case where a data race on the reference cannot show a torn object (you may see `null`, never half-built).

## Problem solved

Lazy initialisation of expensive things (a parsed config, a compiled regex set, a connection, a cache) without paying a lock on every read, and without the once-a-month "NullPointerException inside an object that is definitely initialised" bug that unsafe publication produces. In design rounds it is the question behind "how do you create the singleton lazily and thread-safely" and behind "can readers see the new config without a lock during a reload".

## How it works

```mermaid
flowchart TD
    w["writer: obj = new T()"] --> ro{"could the JIT/CPU reorder<br/>construct and assign?"}
    ro -->|"yes, without an edge"| torn["reader sees non-null ref,<br/>fields still default"]
    ro -->|"final fields"| f["reader sees final fields set<br/>(freeze at constructor end)"]
    ro -->|"volatile ref / lock / concurrent collection"| hb["happens-before:<br/>everything before the write is visible"]
    f --> ok["safe"]
    hb --> ok
    init{"lazy init?"} -->|"no args, no laziness needed"| eager["static final field"]
    init -->|"lazy, no args"| holder["holder idiom / enum"]
    init -->|"lazy with arguments"| dcl["DCL with volatile<br/>or computeIfAbsent"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Double-Checked Locking & Safe Publication — How it works.excalidraw]]
> [[Double-Checked Locking & Safe Publication — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## The race

```mermaid
sequenceDiagram
    participant W as writer thread
    participant M as memory
    participant R as reader thread
    W->>M: tmp = allocate(Config)
    W->>M: config = tmp (reordered before the constructor finishes)
    R->>M: read config: non-null
    R->>R: config.values.get("x") -> NullPointerException: values not yet assigned
    W->>M: constructor writes config.values
    Note over W,R: legal under the JMM without volatile/final — the reader had no happens-before edge
```

## Fix it

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.function.*;

record Config(Map<String, String> values) {                       // immutable: final components, defensive copy
    Config { values = Map.copyOf(values); }
    String get(String k) { return values.get(k); }
}

final class ConfigHolder {                                         // 1. DCL done right: volatile reference, double check under the lock
    private volatile Config config;
    private final Supplier<Config> loader;
    ConfigHolder(Supplier<Config> loader) { this.loader = loader; }

    Config get() {
        Config c = config;                                         // one volatile read on the fast path
        if (c == null) {
            synchronized (this) {
                c = config;                                        // re-check: another thread may have initialised while we waited
                if (c == null) config = c = loader.get();          // the volatile write publishes the fully built object
            }
        }
        return c;
    }
    void reload() { config = loader.get(); }                       // readers see either the old or the new, never a torn one
}

final class RegexCache {                                           // 2. holder idiom: lazy, lock-free reads, no volatile
    private RegexCache() {}
    private static final class Holder { static final Map<String, java.util.regex.Pattern> PATTERNS = compileAll(); }
    static java.util.regex.Pattern get(String name) { return Holder.PATTERNS.get(name); }
    private static Map<String, java.util.regex.Pattern> compileAll() {
        return Map.of("pan", java.util.regex.Pattern.compile("[A-Z]{5}[0-9]{4}[A-Z]"), "ifsc", java.util.regex.Pattern.compile("[A-Z]{4}0[A-Z0-9]{6}"));
    }
}

final class LazyPerKey {                                           // 3. lazy init per key: let ConcurrentHashMap do the locking and publishing
    private final ConcurrentHashMap<String, Config> byTenant = new ConcurrentHashMap<>();
    private final Function<String, Config> loader;
    LazyPerKey(Function<String, Config> loader) { this.loader = loader; }
    Config forTenant(String tenant) { return byTenant.computeIfAbsent(tenant, loader); }   // exactly one load per key, safely published
}

class Demo {
    static void run() throws Exception {
        ConfigHolder holder = new ConfigHolder(() -> new Config(Map.of("region", "ap-south-1")));
        ExecutorService pool = Executors.newFixedThreadPool(8);
        List<Future<String>> fs = new ArrayList<>();
        for (int i = 0; i < 100; i++) fs.add(pool.submit(() -> holder.get().get("region")));
        for (Future<String> f : fs) if (!"ap-south-1".equals(f.get())) throw new AssertionError();
        pool.shutdown();
        System.out.println("100 readers saw a complete config; pan regex ok: " + RegexCache.get("pan").matcher("ABCDE1234F").matches());
    }
}
```

## Java example

The three publication mistakes side by side with their safe twins — the point is how little the code differs:

```java
import java.util.*;
import java.util.concurrent.*;

final class Publication {
    static class Holder { int x; Holder(int x) { this.x = x; } }                 // not final: needs an edge
    static final class Frozen { final int x; Frozen(int x) { this.x = x; } }    // final field: safe through any publication

    static Holder plain;                 // UNSAFE: a reader may see x == 0
    static volatile Holder viaVolatile;  // safe: volatile write/read is the edge
    static final List<Holder> viaLocked = Collections.synchronizedList(new ArrayList<>());   // safe: same lock on add and get
    static final Queue<Holder> viaQueue = new ConcurrentLinkedQueue<>();                     // safe: concurrent collection
    static Frozen frozenPlain;           // reader may see null, never x == 0 (final-field semantics)

    static void publishAll() {
        plain = new Holder(42);
        viaVolatile = new Holder(42);
        viaLocked.add(new Holder(42));
        viaQueue.add(new Holder(42));
        frozenPlain = new Frozen(42);
    }
}
```

`this` escape is the other half: starting a thread or registering a listener *inside* a constructor publishes a half-built object even with `final` fields (the freeze happens only when the constructor returns). Register in a static factory after construction.

## Trade-offs

| Form | You gain | You sacrifice |
|---|---|---|
| Eager `static final` | simplest, zero runtime cost | constructed at class load even if unused; no constructor arguments |
| Holder idiom | lazy, lock-free reads, no `volatile` | static only; no arguments; one per class |
| Enum singleton | one line, serialisation-safe | same limits as holder; awkward for non-trivial construction |
| DCL with `volatile` | lazy with arguments, instance-scoped | easy to get wrong (missing volatile, missing second check); a volatile read per access |
| `computeIfAbsent` | per-key laziness, publication included | the loader runs under the bin lock: keep it short and never recursive into the same map |
| Immutable + plain field | any publication is torn-free | readers can still see a stale reference without `volatile`; use for "eventually consistent" config |

## Pitfalls

> [!warning] What goes wrong
> - DCL without `volatile`: works on x86 for years, breaks on ARM or after a JIT change; the bug is a `NullPointerException` *inside* a "fully initialised" object.
> - DCL without the second check: two threads both pass the first check, both initialise.
> - Making the field `volatile` but then reading it three times (`if (f == null) f = …; return f;`): correct but three volatile reads; copy to a local.
> - Assuming `final` fields protect mutable contents: a `final Map` whose entries are added after construction is published safely as an *empty* map; later puts need their own edges.
> - `this` escaping from the constructor (`listeners.add(this)`, `new Thread(this).start()`).
> - `computeIfAbsent` whose loader touches the same map (recursive) → `IllegalStateException` or deadlock.
> - Lazy init of something cheap: the complexity is not worth it — an eager `final` field is correct and faster.

## How it shows up in Spring Boot services

Spring beans are published safely by the container (bean creation happens-before injection into other beans), so `final` constructor-injected fields need nothing. The risk is *your* lazy fields inside singletons: a `private Map<String, Rule> rules` filled on first request, a `private Config cached` reloaded by a scheduler — those need `volatile` or an `AtomicReference`, and reloads should swap an immutable snapshot (`AtomicReference<Config>.set(newConfig)`) rather than mutate in place. `@Lazy` beans and `@Cacheable` use proper synchronisation internally; `Caffeine.get(key, loader)` is the `computeIfAbsent` form with one load per key.

## Interview script

"The config is loaded lazily and read on every request, so the reference is `volatile` and the initialisation is double-checked under a lock — the volatile write is what makes a reader outside the lock see a complete object. If it had no constructor arguments I'd use the holder idiom and avoid the lock entirely. Reloads swap an immutable `Config` snapshot; readers see old or new, never a mix. Per-tenant configs go through `computeIfAbsent`, which does the locking and publishing for me."

## Spot the bug

```java
// snippet — three publication bugs
class Registry {
    private Map<String, Handler> handlers;                                   // 1: plain field, lazily built
    private final List<Listener> listeners = new ArrayList<>();
    Registry(EventBus bus) { bus.subscribe(this); }                          // 2: this escapes before the constructor finishes
    Map<String, Handler> handlers() {
        if (handlers == null) { handlers = new HashMap<>(); handlers.put("a", new AHandler()); }   // 3: unsafe publication + two threads build two maps
        return handlers;
    }
}
```

> [!example]- The fix
> Build `handlers` eagerly as a `final Map` (or `volatile` with DCL, or `computeIfAbsent` per key); subscribe in a static factory after construction: `static Registry create(EventBus bus) { Registry r = new Registry(); bus.subscribe(r); return r; }`.

## Related

### Prerequisites
- [[Java Memory Model & Happens-Before]] — the edges that make publication safe
- [[synchronized & Intrinsic Locks]] — the lock in DCL

### Builds on this
- [[Singleton]] — the lazy forms
- [[Atomics & CAS]] — `AtomicReference` snapshots for reloads
- [[Immutability & Value Objects]] — why immutable objects are the easy case

### Problems that use it
- [[Design an LRU Cache]] (lazy loaders) · [[Design a Key-Value Store]] (config and segment publication) · [[Design a Rate Limiter]] (per-key bucket creation)

## Personal understanding

> [!question] Explain it without the note
> Write DCL from memory with every line justified, then explain why the holder idiom needs neither `volatile` nor a lock.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can list five safe-publication mechanisms
- [ ] I can name when NOT to lazy-init (cheap objects)
- [ ] I can write DCL, holder and `computeIfAbsent` forms in five minutes
- [ ] I can explain `this`-escape and final-field freeze to a colleague

## Open questions
- [ ] On x86, why does broken DCL "work" for years, and which JIT optimisation finally breaks it?
- [ ] Is `VarHandle.setRelease`/`getAcquire` a cheaper edge than `volatile` for a reload-and-read config? When would you bother?
