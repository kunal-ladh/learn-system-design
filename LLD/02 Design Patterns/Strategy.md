---
title: Strategy
type: pattern
category: Behavioral
tier: core
tags: [pattern, behavioral, core]
aliases: [Strategy pattern, Policy pattern, Pluggable algorithm]
summary: "Strategy puts an algorithm behind an interface so the thing that uses it (a rate limiter, a parking lot, a pricing engine) never changes when a new variant arrives — token bucket, sliding window, nearest-first, surge pricing are each one class, chosen by the caller and swappable at runtime; in Java 21 a one-method strategy is a lambda or an enum constant, and the pattern earns its place exactly when a switch on 'which kind' starts to grow."
related: ["[[Design Patterns Overview]]", "[[Open-Closed Principle]]", "[[State]]", "[[Template Method]]", "[[Enums with Behaviour]]", "[[Design a Rate Limiter]]", "[[Design a Parking Lot]]", "[[Design Splitwise]]", "[[Design an Elevator System]]"]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Strategy

> [!abstract] In one sentence
> Name the axis that varies (how to limit, how to allocate, how to price, how to split), give it an interface with one or two methods, implement each variant as its own class or lambda, and inject the chosen one into the object that needs it — so adding a variant is a new class plus a line of wiring and the host class is closed to that kind of change.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A rate limiter supports token bucket today; the interviewer adds sliding window and then "per-customer overrides". Which of those is a new Strategy implementation, which is a change to how the strategy is *selected*, and which would tempt you into a switch?

## Intent

Define a family of algorithms, encapsulate each one, and make them interchangeable from the client's point of view — the host delegates the varying step to a strategy object it was given.

## Problem it solves (the smell)

A method with `if (type == TOKEN_BUCKET) {...} else if (type == SLIDING_WINDOW) {...}` that grows a branch per variant, each branch touching the same host class; or a host subclassed per variant (`TokenBucketLimiter extends RateLimiter`) so that two axes of variation (algorithm × storage) explode into four subclasses. Both violate the [[Open-Closed Principle]]: every new variant edits or extends the host. Strategy moves the variation out of the host into objects the host does not know by name.

## Structure

```mermaid
classDiagram
    class RateLimitStrategy {
        <<interface>>
        +tryAcquire(key, now) boolean
    }
    class TokenBucket {
        -capacity: int
        -refillPerSecond: double
        +tryAcquire(key, now) boolean
    }
    class SlidingWindowLog {
        -limit: int
        -window: Duration
        +tryAcquire(key, now) boolean
    }
    class RateLimiter {
        -strategy: RateLimitStrategy
        -clock: Clock
        +allow(key) boolean
    }
    RateLimitStrategy <|.. TokenBucket
    RateLimitStrategy <|.. SlidingWindowLog
    RateLimiter o-- RateLimitStrategy : delegates to
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Strategy — Structure.excalidraw]]
> [[Strategy — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Strategy** (the interface), **ConcreteStrategy** (each algorithm), **Context** (the host that holds a strategy and delegates). The context owns the data the strategies need or passes it in; the strategies hold only their own parameters and state.

## Java implementation

```java
import java.time.*;
import java.util.*;
import java.util.concurrent.*;

interface RateLimitStrategy {
    boolean tryAcquire(String key, Instant now);
}

final class TokenBucket implements RateLimitStrategy {
    private final int capacity;
    private final double refillPerSecond;
    private final ConcurrentHashMap<String, double[]> buckets = new ConcurrentHashMap<>();   // key -> {tokens, lastRefillEpochMillis}

    TokenBucket(int capacity, double refillPerSecond) { this.capacity = capacity; this.refillPerSecond = refillPerSecond; }

    @Override public boolean tryAcquire(String key, Instant now) {
        double[] b = buckets.computeIfAbsent(key, k -> new double[]{capacity, now.toEpochMilli()});
        synchronized (b) {                                                  // per-key lock, not per-limiter
            double elapsed = (now.toEpochMilli() - b[1]) / 1000.0;
            b[0] = Math.min(capacity, b[0] + elapsed * refillPerSecond);
            b[1] = now.toEpochMilli();
            if (b[0] >= 1) { b[0] -= 1; return true; }
            return false;
        }
    }
}

final class SlidingWindowLog implements RateLimitStrategy {
    private final int limit;
    private final Duration window;
    private final ConcurrentHashMap<String, Deque<Instant>> hits = new ConcurrentHashMap<>();

    SlidingWindowLog(int limit, Duration window) { this.limit = limit; this.window = window; }

    @Override public boolean tryAcquire(String key, Instant now) {
        Deque<Instant> q = hits.computeIfAbsent(key, k -> new ArrayDeque<>());
        synchronized (q) {
            Instant cutoff = now.minus(window);
            while (!q.isEmpty() && q.peekFirst().isBefore(cutoff)) q.pollFirst();
            if (q.size() >= limit) return false;
            q.addLast(now);
            return true;
        }
    }
}

final class RateLimiter {                                                   // the context: knows the interface only
    private final RateLimitStrategy strategy;
    private final Clock clock;
    RateLimiter(RateLimitStrategy strategy, Clock clock) { this.strategy = strategy; this.clock = clock; }
    boolean allow(String key) { return strategy.tryAcquire(key, clock.instant()); }
}

class Demo {
    static void run() {
        RateLimiter limiter = new RateLimiter(new TokenBucket(3, 1.0), Clock.fixed(Instant.EPOCH, ZoneOffset.UTC));
        System.out.println(limiter.allow("u1") + " " + limiter.allow("u1") + " " + limiter.allow("u1") + " " + limiter.allow("u1"));   // true true true false
        RateLimiter sliding = new RateLimiter(new SlidingWindowLog(2, Duration.ofSeconds(10)), Clock.systemUTC());
        System.out.println(sliding.allow("u1") + " " + sliding.allow("u1") + " " + sliding.allow("u1"));                               // true true false
    }
}
```

The Java 21 shapes of the same idea, for when the strategy is one pure function:

```java
import java.util.*;
import java.util.function.*;

enum SplitStrategy {                                                        // closed set, no data per instance: an enum
    EQUAL { public Map<String, Long> split(long paise, List<String> people) {
        Map<String, Long> out = new LinkedHashMap<>(); long each = paise / people.size(); long rem = paise % people.size();
        for (int i = 0; i < people.size(); i++) out.put(people.get(i), each + (i < rem ? 1 : 0));  // paise never vanish
        return out; } },
    PAYER_PAYS { public Map<String, Long> split(long paise, List<String> people) { return Map.of(people.get(0), paise); } };
    public abstract Map<String, Long> split(long paise, List<String> people);
}

final class Pricing {
    private final ToLongFunction<Long> rule;                                // open set, one method: a lambda
    Pricing(ToLongFunction<Long> rule) { this.rule = rule; }
    long price(long basePaise) { return rule.applyAsLong(basePaise); }
    static Pricing surge(double factor) { return new Pricing(p -> Math.round(p * factor)); }
    static Pricing flat() { return new Pricing(p -> p); }
}
```

## A real example from fintech/backend

Payment routing: `RoutingStrategy.choose(payment) -> Gateway` with `LowestFeeRouting`, `HighestSuccessRateRouting`, `StickyToIssuerBankRouting`; the `PaymentService` holds one and the product team changes it by configuration without a deploy of the service. KYC verification: `VerificationStrategy` per document type (PAN, Aadhaar, passport) each calling a different partner API. Risk scoring: a list of `RiskRule` strategies evaluated in order, each returning a score contribution. In every case the host class has not changed since the second variant arrived.

> [!example] Where Spring and the JDK use it
> `Comparator` is the JDK's purest Strategy (`Collections.sort(list, comparator)`); `java.util.concurrent.RejectedExecutionHandler` (`AbortPolicy`, `CallerRunsPolicy`) is a strategy the thread pool delegates to; Spring's `PasswordEncoder`, `LoadBalancerClient`, `RetryPolicy`/`BackOffPolicy`, `CacheManager`, `PlatformTransactionManager` are all strategies injected into a context that never changes when a new one appears.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| New variants without touching the host (OCP) | One more interface and class per variant; indirection when reading |
| Each algorithm testable in isolation | The client must know which strategy to pick (a factory or configuration decides) |
| Runtime swapping and composition (a list of strategies) | Shared data must be passed in or duplicated; strategies cannot reach into the host |
| The host's code shrinks to orchestration | A one-variant Strategy is YAGNI — keep the method until the second variant is real |

## Related patterns and how to tell them apart

- [[State]] — same structure; the *object* swaps its own behaviour as events arrive, Strategy is chosen by the client and stays.
- [[Template Method]] — varies steps by subclassing; Strategy varies by composition. Prefer Strategy ([[Composition over Inheritance]]).
- [[Command]] — a strategy is "how to do it now"; a command is "a thing to do later, maybe undo".
- [[Decorator]] — wraps a strategy to add behaviour (a caching `RateLimitStrategy`); the two compose well.
- [[Factory Method]] — usually the thing that picks the strategy from a key (`"token-bucket"` → `TokenBucket`).

## LLD problems that use it

**In the design:** [[Design a Rate Limiter]] (the algorithm — token bucket, sliding window), [[Design a Logging Framework]] (formatter and appender), [[Design a Notification System]] (one sender per channel), [[Design a Parking Lot]] (spot allocation, fees), [[Design Tic Tac Toe]] (win check, move provider), [[Design Snake and Ladder]] (dice, overshoot rule), [[Design an LRU Cache]] (eviction policy), [[Design Splitwise]] (split rules, settlement), [[Design BookMyShow]] (pricing, refunds), [[Design an Elevator System]] (which car takes a hall call), [[Design a Cab Booking System]] (matching, pricing), [[Design a Food Ordering System]] (discounts, delivery assignment), [[Design a Hotel Booking System]] (nightly pricing, cancellation refunds), [[Design a Library Management System]] (fine policy), [[Design Stack Overflow]] (reputation rules), [[Design Chess]] (movement per piece, by polymorphism), [[Design a Pub-Sub System]] (retry, retention), [[Design a Stock Exchange]] (crossing rule per order type), [[Design a Key-Value Store]] (eviction policy, write-ahead log), [[Design a Job Scheduler]] (trigger, retry policy).

**Deliberately left out:** [[Design a Vending Machine]] (payment is a seam to name, not to build) and [[Design a Text Editor with Undo Redo]] (coalescing is a `mergeWith` hook on the command, not a strategy). Twenty of twenty-five problems use it — which is why it is the first pattern in the plan.

## Interview script

Never "I'll use the Strategy pattern". Instead: "Allocation is the thing that will change — nearest-first today, cheapest-first or EV-priority later — so I put it behind `SpotAllocationStrategy` and the lot only knows that interface. The lot receives it in the constructor; a factory or config picks it. If the strategies share bookkeeping, the lot passes it in rather than each strategy owning a copy." If the interviewer asks "isn't that over-engineering for one strategy?", answer: "with one variant I'd keep a method; the interface appears when the second variant is a stated requirement — here it is."

## Spot the misuse

```java
// snippet — three misuses in one class
class Checkout {
    PricingStrategy strategy = new SurgePricing();                                   // 1: the host picks its own strategy with new
    long total(Order o) {
        if (o.isPremium()) return new PremiumPricing().price(o);                      // 2: a switch on type crept back in
        return strategy.price(o);
    }
    void setStrategy(PricingStrategy s) { this.strategy = s; }                        // 3: mutable mid-flow: two threads price differently
}
```

> [!example]- The fix
> Inject the strategy (constructor), move the premium choice into a `PricingStrategyFactory.forCustomer(customer)` or into a `TieredPricing` strategy that delegates, and make the field final — a different strategy is a different `Checkout` instance or a per-request parameter, not a setter.

## Related

### Prerequisites
- [[Open-Closed Principle]] — the principle Strategy implements
- [[Enums with Behaviour]] — the smallest Strategy

### Builds on this
- [[State]], [[Template Method]], [[Command]], [[Decorator]] — the neighbours above
- [[Factory Method]] — selecting the strategy

### Problems that use it
- [[Design a Rate Limiter]] · [[Design a Parking Lot]] · [[Design Splitwise]] · [[Design an Elevator System]]

## Personal understanding

> [!question] Explain it without the note
> Write the rate limiter's interface and context from memory, then say in one sentence why the limiter does not know `TokenBucket` by name.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can draw the structure with the three roles
- [ ] I can name when NOT to use it (one variant, state-driven switching)
- [ ] I can write it in classic and lambda/enum form in five minutes
- [ ] I can tell it from State and Template Method to a colleague

## Open questions
- [ ] When strategies need shared mutable state (a global token pool), who owns it — the context, a strategy, or a third object?
- [ ] Is a list of strategies evaluated in order a Strategy, a Chain of Responsibility, or a pipeline? What decides?
