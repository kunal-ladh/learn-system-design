---
title: Decorator
type: pattern
category: Structural
tier: core
tags: [pattern, structural, core]
aliases: [Decorator pattern, Wrapper, Cross-cutting wrapper]
summary: "Decorator wraps an object in another object of the same interface that adds behaviour before or after delegating — retries around a gateway, metrics around a cache, logging around a notifier, offers stacked on a price — so behaviours combine at runtime in any order without a subclass per combination; the difference from Proxy is intent (the caller wants the added behaviour) and from Chain of Responsibility is that a decorator always delegates; in Java the wrapper is a class or a lambda returning the same functional interface."
related: ["[[Design Patterns Overview]]", "[[Proxy]]", "[[Chain of Responsibility]]", "[[Composition over Inheritance]]", "[[Design a Notification System]]", "[[Design an LRU Cache]]", "[[Design a Food Ordering System]]", "[[Design a Rate Limiter]]"]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Decorator

> [!abstract] In one sentence
> Instead of `RetryingLoggingMetricsNotifier extends Notifier`, write three small wrappers that each implement `Notifier`, hold another `Notifier`, and add one thing around the delegated call — then compose `new Retrying(new Logging(new Metrics(sms)))` at wiring time, in whatever order and combination the case needs, with the core class untouched.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> You wrap a gateway as `new Retrying(new Logging(gateway))` versus `new Logging(new Retrying(gateway))`. On a call that fails twice and succeeds the third time, how many log lines does each produce? Which order do you want for an audit log, and which for debugging?

## Intent

Attach additional responsibilities to an object dynamically; decorators provide a flexible alternative to subclassing for extending functionality.

## Problem it solves (the smell)

Cross-cutting behaviour (retry, timeout, logging, metrics, caching, authorisation, rate limiting) added by subclassing: `RetryingSmsNotifier`, `LoggingSmsNotifier`, `RetryingLoggingSmsNotifier`, and the same again for email — a class per combination, with the behaviour copied. Or the behaviour pasted into every implementation's method. Decorator extracts each concern into one wrapper that works for every implementation of the interface.

## Structure

```mermaid
classDiagram
    class Notifier {
        <<interface>>
        +send(to, msg) boolean
    }
    class SmsNotifier
    class NotifierDecorator {
        <<abstract>>
        #delegate: Notifier
        +send(to, msg) boolean
    }
    class Retrying {
        -attempts: int
    }
    class Logging
    class Metered
    Notifier <|.. SmsNotifier
    Notifier <|.. NotifierDecorator
    NotifierDecorator <|-- Retrying
    NotifierDecorator <|-- Logging
    NotifierDecorator <|-- Metered
    NotifierDecorator o-- Notifier : wraps
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Decorator — Structure.excalidraw]]
> [[Decorator — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Component** (the interface), **ConcreteComponent** (the real thing), **Decorator** (implements the interface, holds a component), **ConcreteDecorator** (adds one behaviour). The abstract decorator base is optional in Java; with one-method interfaces a lambda is enough.

## Java implementation

```java
import java.util.*;
import java.util.function.*;

interface Notifier {
    boolean send(String to, String message);
}

final class SmsNotifier implements Notifier {                       // the concrete component
    private int failuresLeft;
    SmsNotifier(int failuresBeforeSuccess) { this.failuresLeft = failuresBeforeSuccess; }
    public boolean send(String to, String message) {
        if (failuresLeft-- > 0) throw new IllegalStateException("provider timeout");
        return true;
    }
}

final class Retrying implements Notifier {                          // one concern per wrapper
    private final Notifier delegate; private final int attempts;
    Retrying(Notifier delegate, int attempts) { this.delegate = delegate; this.attempts = attempts; }
    public boolean send(String to, String message) {
        RuntimeException last = null;
        for (int i = 0; i < attempts; i++) {
            try { return delegate.send(to, message); }
            catch (RuntimeException e) { last = e; }
        }
        throw last;
    }
}

final class Logging implements Notifier {
    private final Notifier delegate; final List<String> lines = new ArrayList<>();
    Logging(Notifier delegate) { this.delegate = delegate; }
    public boolean send(String to, String message) {
        try { boolean ok = delegate.send(to, message); lines.add("sent to " + to + " ok=" + ok); return ok; }
        catch (RuntimeException e) { lines.add("failed to " + to + ": " + e.getMessage()); throw e; }
    }
}

final class Metered implements Notifier {
    private final Notifier delegate; private final Map<String, Integer> counters;
    Metered(Notifier delegate, Map<String, Integer> counters) { this.delegate = delegate; this.counters = counters; }
    public boolean send(String to, String message) {
        counters.merge("attempts", 1, Integer::sum);
        boolean ok = delegate.send(to, message);
        counters.merge("success", 1, Integer::sum);
        return ok;
    }
}

class Demo {
    static void run() {
        Map<String, Integer> metrics = new HashMap<>();
        Logging log = new Logging(new SmsNotifier(2));
        Notifier n = new Retrying(new Metered(log, metrics), 3);       // retry outside, metrics and log inside: counts every attempt
        System.out.println(n.send("+91-98", "OTP 4321"));              // true
        System.out.println(log.lines);                                  // [failed ...: provider timeout, failed ...: provider timeout, sent to +91-98 ok=true]
        System.out.println(metrics);                                    // {attempts=3, success=1}
    }
}
```

The functional form, when the component is a one-method interface — decorators are functions from `Notifier` to `Notifier`, composed with `andThen`:

```java
import java.util.function.*;

interface Pricer { long price(long basePaise); }

final class Offers {
    static UnaryOperator<Pricer> percentOff(int pct) { return p -> base -> p.price(base) * (100 - pct) / 100; }
    static UnaryOperator<Pricer> flatOff(long paise) { return p -> base -> Math.max(0, p.price(base) - paise); }
    static UnaryOperator<Pricer> cap(long maxDiscount) {                // never discount more than maxDiscount below the base
        return p -> base -> Math.max(p.price(base), base - maxDiscount);
    }
    static void demo() {
        Pricer base = b -> b;
        Pricer offer = percentOff(10).andThen(flatOff(5_000)).andThen(cap(20_000)).apply(base);   // applied inside-out: 10% then -50 then cap
        System.out.println(offer.price(100_000));    // 90000 - 5000 = 85000; cap allows down to 80000: 85000
        System.out.println(offer.price(300_000));    // 270000 - 5000 = 265000; cap: max(265000, 280000) = 280000
    }
}
```

## A real example from fintech/backend

A payment gateway client wrapped as `Timeout(Retry(CircuitBreaker(Metrics(Logging(gateway)))))` — each a decorator over `PaymentGateway`, composed once in configuration; the same wrappers reuse across every gateway. Offer stacking in a food/commerce checkout: coupons, bank cashback and loyalty discounts as decorators over a `Pricer`, with the business order (percentage before flat, cap last) expressed in the composition. A `Cache` wrapped by a `Metered` decorator to count hits and misses without touching the eviction code.

> [!example] Where Spring and the JDK use it
> `java.io` is the textbook: `new BufferedReader(new InputStreamReader(new FileInputStream(f)))`; `Collections.unmodifiableList`, `synchronizedMap`, `checkedList` wrap a collection with the same interface. Spring AOP proxies are decorators generated at runtime — `@Transactional`, `@Cacheable`, `@Retryable`, `@Timed` each add behaviour around the bean's method; `HttpServletRequestWrapper`; Resilience4j's `Retry.decorateSupplier`, `CircuitBreaker.decorateFunction`.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Any combination of behaviours without a class per combination | Identity: the caller holds the outermost wrapper, `equals`/`instanceof` on the chain mislead |
| Core classes stay focused; concerns reusable across implementations | Order matters and is invisible at the call site (retry-outside-metrics counts attempts; inside counts calls) |
| Add or remove a behaviour by changing the wiring | Deep stacks are hard to debug; stack traces grow |
| Works with lambdas for functional interfaces | An interface with many methods makes each decorator forward many methods (a base class helps) |

## Related patterns and how to tell them apart

- [[Proxy]] — same shape; a proxy controls *access* (lazy, cached, remote, guarded) and the caller does not ask for it; a decorator adds behaviour the caller wants. In practice the difference is the sentence you say.
- [[Chain of Responsibility]] — a chain handler may stop the request; a decorator always delegates.
- [[Adapter]] — changes the interface; a decorator keeps it.
- [[Composite]] — tree of components with the same interface; a decorator is a one-child composite.
- [[Strategy]] — a decorator around a strategy adds caching/metrics to it without the strategy knowing.

## LLD problems that use it

**In the design:** [[Design a Notification System]] (retry and logging wrapped around any channel sender, in any order) and [[Design an LRU Cache]] (a metered cache around any cache).

**As a follow-up:** [[Design a Rate Limiter]] (a metrics wrapper around the limiter), [[Design a Logging Framework]] (the asynchronous appender wrapper), [[Design a Parking Lot]] (coupons around the fee strategy), [[Design a Hotel Booking System]] (rate plans composed from base, seasonal and length-of-stay decorators).

## Interview script

"Retry, logging and metrics apply to every channel and will be combined differently per channel, so they are decorators over `Notifier`: each holds a `Notifier`, adds one thing, and delegates. The composition order is a decision — retry outside metrics so attempts are counted — and it lives in the wiring, not in the channel. The SMS channel stays twenty lines. If the interface were one method, I would write these as lambdas." On "why not inheritance?": "three concerns on two channels would be twelve classes, and the behaviour would be copied."

## Spot the misuse

```java
// snippet — three problems
class RetryingSmsNotifier extends SmsNotifier {                          // 1: decorator by inheritance: tied to one implementation
    @Override boolean send(String to, String msg) {
        for (int i = 0; i < 3; i++) { try { return super.send(to, msg); } catch (Exception e) {} }   // 2: swallows the last failure, returns false silently
        return false;
    }
}
class CachedPricer implements Pricer {
    Map<Long, Long> cache = new HashMap<>();
    public long price(long base) { return cache.computeIfAbsent(base, b -> base * 9 / 10); }        // 3: not a decorator: there is no delegate; the rule is baked in
}
```

> [!example]- The fix
> `Retrying implements Notifier` holding any `Notifier` and rethrowing the last exception; `CachedPricer(Pricer delegate)` caching `delegate.price(base)` so the rule stays in the wrapped object.

## Related

### Prerequisites
- [[Composition over Inheritance]] — the principle Decorator embodies

### Builds on this
- [[Proxy]], [[Chain of Responsibility]], [[Adapter]], [[Composite]] — the neighbours above
- [[Strategy]] — decorators over strategies

### Problems that use it
- [[Design a Notification System]] · [[Design an LRU Cache]] · [[Design a Food Ordering System]] · [[Design a Rate Limiter]]

## Personal understanding

> [!question] Explain it without the note
> Write `Retrying` and `Logging` from memory, compose them both ways, and explain the difference in the log output.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can draw the structure with the four roles
- [ ] I can name when NOT to use it (one fixed combination, identity-sensitive objects)
- [ ] I can write class and lambda decorators in five minutes
- [ ] I can tell it from Proxy and Chain of Responsibility to a colleague

## Open questions
- [ ] How do you unwrap a decorator chain to reach the core (for tests or for `instanceof` checks) without breaking encapsulation?
- [ ] Where should the composition order be documented so the next engineer does not swap retry and circuit breaker?
