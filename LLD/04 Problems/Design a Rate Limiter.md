---
title: Design a Rate Limiter
type: problem
category: Warm-up
tier: core
week: 1
patterns: [Strategy, Factory Method]
tags: [problem, lld, warm-up]
aliases: [Rate Limiter LLD, Token Bucket LLD]
summary: "An in-process limiter where the algorithm (token bucket, sliding window) is a Strategy behind one `allow(key)` call, a registry creates one limiter per key through a factory, and every per-key decision is atomic under a tiny lock."
related: ["[[Strategy]]", "[[Factory Method]]", "[[Thread-Safe Class Design]]", "[[Atomics & CAS]]", "[[Design a Logging Framework]]", "[[Design a Key-Value Store]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Design a Rate Limiter

> [!abstract] In one sentence
> `RateLimiter.allow(key)` looks up (or lazily creates) one `KeyLimiter` per key, and the `KeyLimiter` is whichever algorithm the policy names — token bucket for bursts, sliding window for smooth limits — each doing its check-and-consume under its own lock so two threads never both get the last token.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A token bucket refills 10 tokens/second and holds 10. Two threads call `allow("user:42")` at the same instant with one token left. Which line is the race, and why does `AtomicLong` alone not fix it?

This note is the single-process, in-memory design. The distributed version (Redis counters, Lua check-and-increment, fail-open vs fail-closed) lives in the HLD vault under the same title; keep the two separate in your head and in the interview.

## Requirements

**Functional**

1. `allow(key)` returns true/false for a client key (user id, API key, IP).
2. Limits are expressed as a policy: N requests per window, optionally with a burst allowance.
3. Several algorithms must be supported and selectable per policy: token bucket, sliding window log, fixed window (as the thing to contrast against).
4. Different keys have independent counters; a new key starts with a full allowance.
5. Policies can differ per endpoint or tier (`free` vs `pro`).
6. A denied call should be able to say how long until the next allowed call (`retryAfter`).
7. Idle keys must not leak memory forever.

**Non-functional**: `allow` is on the request path — sub-microsecond, no I/O; thread-safe; the algorithm must be swappable without touching callers.

**Out of scope**: distributed counters, config hot-reload, HTTP headers, metrics (mention each as a seam).

## Clarifying questions

| Ask | Assume |
|---|---|
| In-process or across a fleet? | In-process; say the fleet version is a different design (HLD). |
| Which algorithm? | Token bucket by default; sliding window log available; discuss trade-offs. |
| Allow bursts? | Token bucket capacity *is* the burst; sliding window has none. |
| Per-key or global limit? | Per key, with a per-policy registry. |
| What about clock changes? | Use `System.nanoTime()` (monotonic), never wall-clock. |
| Cost per request always 1? | Yes; `allow(key, cost)` is a trivial extension. |
| How many keys? | Up to millions — eviction of idle keys needed. |

## Entities & relationships

Nouns: *limiter, policy, key, bucket/window, token, clock*. `RateLimiter` (the facade the application calls) *has* a `Policy` and a registry of `KeyLimiter`s, one per key. `KeyLimiter` is the Strategy interface: `boolean tryAcquire(long nowNanos)`. `TokenBucket` and `SlidingWindowLog` implement it. A `Clock` abstraction (a `LongSupplier` of nanos) is injected so tests can move time. The factory that turns a `Policy` into a fresh `KeyLimiter` is the Factory Method — the registry calls it inside `computeIfAbsent`.

## Class diagram

```mermaid
classDiagram
    class RateLimiter {
        +allow(String key) boolean
        +retryAfterMillis(String key) long
    }
    class Policy {
        <<record>>
        +Algorithm algorithm
        +int limit
        +Duration window
    }
    class Algorithm {
        <<enumeration>>
        TOKEN_BUCKET
        SLIDING_WINDOW
        +create(Policy, LongSupplier clock) KeyLimiter
    }
    class KeyLimiter {
        <<interface>>
        +tryAcquire(long nowNanos) boolean
        +nanosUntilNext(long nowNanos) long
    }
    class TokenBucket {
        -double tokens
        -long lastRefill
    }
    class SlidingWindowLog {
        -ArrayDeque~Long~ timestamps
    }
    RateLimiter --> Policy
    RateLimiter o-- KeyLimiter : per key
    Policy --> Algorithm
    Algorithm ..> KeyLimiter : creates
    KeyLimiter <|.. TokenBucket
    KeyLimiter <|.. SlidingWindowLog
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Rate Limiter — Class diagram.excalidraw]]
> [[Design a Rate Limiter — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] — the smell is `if (algo == TOKEN_BUCKET) {...} else if (...)` inside `allow`, with each branch holding different state. Each algorithm becomes a class that owns its own state and its own lock; `RateLimiter` only knows `tryAcquire`.
- [[Factory Method]] — `Algorithm.create(policy, clock)` on the enum: the registry never names a concrete class, and adding `LEAKY_BUCKET` is one enum constant plus one class ([[Enums with Behaviour]]).
- Not used: [[Singleton]] — one limiter per policy, injected; a static instance makes two policies impossible. [[Decorator]] — a `MetricsRateLimiter` wrapping `RateLimiter` is the right answer when the interviewer asks for metrics, so keep it in your pocket.

## Key flows

```mermaid
sequenceDiagram
    participant A as Application
    participant R as RateLimiter
    participant M as ConcurrentHashMap
    participant B as TokenBucket
    A->>R: allow("user:42")
    R->>M: computeIfAbsent("user:42", factory)
    M-->>R: bucket
    R->>B: tryAcquire(now)
    Note over B: lock, refill by elapsed time, take 1 if available
    B-->>R: true
    R-->>A: true
    A->>R: allow("user:42") (bucket empty)
    R->>B: tryAcquire(now)
    B-->>R: false
    R-->>A: false + retryAfter
```

## API

```java
// snippet
interface RateLimiter {
    boolean allow(String key);                 // check-and-consume, atomic per key
    long retryAfterMillis(String key);         // 0 when allowed now
}
record Policy(Algorithm algorithm, int limit, Duration window) {}   // 100 per minute, burst = limit
```

## Concurrency

Two races. **Per key**: `tryAcquire` is read-modify-write on `tokens` and `lastRefill` together; an `AtomicLong` protects one field, not the pair, so either `synchronized` on the bucket or a CAS loop over an immutable `(tokens, lastRefill)` record ([[Atomics & CAS]]). The lock is per key, held for nanoseconds, so contention is only between callers of the *same* key — which is exactly the set you want to serialise. **Across keys**: `computeIfAbsent` on a `ConcurrentHashMap` guarantees one bucket per key even when two threads see the key for the first time simultaneously ([[ConcurrentHashMap Internals]]); never do `get` then `put`. Eviction of idle keys must not race with an in-flight `tryAcquire` — evict only buckets whose `lastSeen` is older than the window, and accept that a key evicted and recreated restarts with a full bucket (say this trade-off aloud). The compiling token bucket in [[Thread-Safe Class Design]] shows the CAS version.

## Java implementation

```java
import java.time.Duration;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.function.LongSupplier;

interface KeyLimiter {
    boolean tryAcquire(long nowNanos);
    long nanosUntilNext(long nowNanos);
}

enum Algorithm {
    TOKEN_BUCKET { KeyLimiter create(Policy p) { return new TokenBucket(p.limit(), p.limit() / (double) p.window().toNanos()); } },
    SLIDING_WINDOW { KeyLimiter create(Policy p) { return new SlidingWindowLog(p.limit(), p.window().toNanos()); } };
    abstract KeyLimiter create(Policy p);           // factory method per constant
}

record Policy(Algorithm algorithm, int limit, Duration window) {}

/** Burst up to capacity, then refill at a steady rate. State is the pair (tokens, lastRefill); guard both. */
final class TokenBucket implements KeyLimiter {
    private final int capacity; private final double tokensPerNano;
    private double tokens; private long lastRefill = Long.MIN_VALUE;
    TokenBucket(int capacity, double tokensPerNano) { this.capacity = capacity; this.tokensPerNano = tokensPerNano; this.tokens = capacity; }
    public synchronized boolean tryAcquire(long now) {
        refill(now);
        if (tokens < 1) return false;
        tokens -= 1; return true;
    }
    public synchronized long nanosUntilNext(long now) {
        refill(now);
        return tokens >= 1 ? 0 : (long) Math.ceil((1 - tokens) / tokensPerNano);
    }
    private void refill(long now) {
        if (lastRefill == Long.MIN_VALUE) { lastRefill = now; return; }
        tokens = Math.min(capacity, tokens + (now - lastRefill) * tokensPerNano);
        lastRefill = now;
    }
}

/** Exact: keeps every timestamp in the window. O(limit) memory per key. */
final class SlidingWindowLog implements KeyLimiter {
    private final int limit; private final long windowNanos;
    private final ArrayDeque<Long> hits = new ArrayDeque<>();
    SlidingWindowLog(int limit, long windowNanos) { this.limit = limit; this.windowNanos = windowNanos; }
    public synchronized boolean tryAcquire(long now) {
        evict(now);
        if (hits.size() >= limit) return false;
        hits.addLast(now); return true;
    }
    public synchronized long nanosUntilNext(long now) {
        evict(now);
        return hits.size() < limit ? 0 : hits.peekFirst() + windowNanos - now;
    }
    private void evict(long now) { while (!hits.isEmpty() && hits.peekFirst() <= now - windowNanos) hits.pollFirst(); }
}

final class RateLimiter {
    private record Entry(KeyLimiter limiter, long lastSeen) {}
    private final Policy policy;
    private final LongSupplier clock;                                   // injectable for tests
    private final Map<String, Entry> perKey = new ConcurrentHashMap<>();
    RateLimiter(Policy policy, LongSupplier clock) { this.policy = policy; this.clock = clock; }
    RateLimiter(Policy policy) { this(policy, System::nanoTime); }

    boolean allow(String key) {
        long now = clock.getAsLong();
        Entry e = perKey.compute(key, (k, old) ->                      // one limiter per key, atomically
            old == null ? new Entry(policy.algorithm().create(policy), now) : new Entry(old.limiter(), now));
        return e.limiter().tryAcquire(now);
    }
    long retryAfterMillis(String key) {
        Entry e = perKey.get(key);
        return e == null ? 0 : Duration.ofNanos(e.limiter().nanosUntilNext(clock.getAsLong())).toMillis();
    }
    void evictIdle(long idleNanos) {      // from a scheduler; a recreated key restarts full — say so aloud
        long cutoff = clock.getAsLong() - idleNanos;
        perKey.entrySet().removeIf(en -> en.getValue().lastSeen() < cutoff);
    }
}
```

```java
// snippet
long[] t = {0};
RateLimiter rl = new RateLimiter(new Policy(Algorithm.TOKEN_BUCKET, 2, Duration.ofSeconds(1)), () -> t[0]);
rl.allow("k"); rl.allow("k");              // burst of 2
rl.allow("k");                              // false
t[0] += 500_000_000L; rl.allow("k");        // true: half a second refilled one token
```

**Time** O(1) per call for token bucket, amortised O(1) for the log · **Space** O(keys) and O(keys × limit) for the log

`compute` rather than `computeIfAbsent` so that `lastSeen` is refreshed under the same map lock that creates the entry; `evictIdle` can still remove an entry between `compute` and `tryAcquire` — the call then succeeds on a limiter nobody references, which is harmless for a rate limit and worth saying aloud.

## Extensions & follow-ups

- **Sliding window counter**: two integers per key (previous and current window counts) weighted by overlap — O(1) memory, ~1% error; the usual production choice.
- **Cost per request**: `tryAcquire(now, cost)`; token bucket handles it natively.
- **Multiple policies per request** (per-user *and* per-endpoint): a `CompositeRateLimiter` that denies if any denies — note it must not consume from the first when the second denies, so check all then consume, or accept the small over-count.
- **Metrics / logging**: a [[Decorator]] around `RateLimiter`.
- **Distributed**: the HLD-vault version — Redis, Lua, hot keys, fail-open.

> [!question] What changes if…
> …the policy is "10 per second, but at most 1000 per hour"? (Two limiters per key, checked in order; the hourly one is the one you would move to Redis first.)

## Trade-offs

| Algorithm | You gain | You sacrifice |
|---|---|---|
| Token bucket | O(1) memory, bursts allowed, intuitive for clients | Burst can be 2× the rate at window edges in effect |
| Sliding window log | Exact | O(limit) memory per key; eviction on every call |
| Fixed window | Trivial | 2× burst at the boundary (0:59 and 1:00) |
| Per-bucket `synchronized` vs CAS record | Simple, obviously correct | Lock per key; CAS wins only under heavy same-key contention |

## Red flags to avoid

> [!warning] What loses points here
> - `System.currentTimeMillis()` for elapsed time — NTP corrections move it backwards; use `nanoTime`.
> - `AtomicLong tokens` and calling it thread-safe while `lastRefill` is a separate field.
> - `if (!map.containsKey(k)) map.put(k, new Bucket())` — two threads, two buckets, one lost.
> - Not knowing what `retryAfter` is, or returning 429 semantics from an LLD class.
> - Unbounded `Map<String, KeyLimiter>` with no eviction and no sentence about it.

## Interview script

- **Minute 0–4**: "In-process, per key, N per window, token bucket default, sliding window available, no distribution, no I/O." Confirm.
- **Minute 5–8**: nouns: limiter, policy, key limiter, clock. Say the clock is injected.
- **Minute 9–15**: diagram; Strategy for the algorithm and Factory Method on the enum; one sentence each.
- **Minute 16–19**: API: `allow(key)` and `retryAfterMillis(key)`; `Policy` record.
- **Minute 20–25**: concurrency: the pair `(tokens, lastRefill)`, `computeIfAbsent`, eviction race. This section is the interview.
- **Minute 26–40**: code `TokenBucket` and `RateLimiter.allow`; sketch `SlidingWindowLog`.
- **Minute 41–45**: trade-off table from memory; offer sliding window counter and the Redis version as "where this goes next".

## Related

### Patterns
- [[Strategy]] · [[Factory Method]] · [[Enums with Behaviour]] · [[Decorator]] — metrics wrapper

### Concurrency
- [[Thread-Safe Class Design]] — the CAS token bucket · [[Atomics & CAS]] · [[ConcurrentHashMap Internals]] · [[Concurrency in LLD Interviews]]

### Similar problems
- [[Design a Logging Framework]] — same week, same "policy object + strategy" shape
- [[Design a Key-Value Store]] — TTL and eviction share the clock-injection trick
- [[Design a Job Scheduler]] — time-driven state with an injectable clock

### Framework
- [[45-Minute LLD Framework]] · [[Red Flags & Golden Phrases]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `TokenBucket.tryAcquire` from memory, including refill. Then explain in two sentences why the sliding window log needs no refill but needs eviction.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Would a `record BucketState(double tokens, long lastRefill)` in an `AtomicReference` be clearer than `synchronized` in an interview?
- [ ]
