---
title: Enums with Behaviour
type: concept
category: Foundations
tags: [concept, foundations]
aliases: [Rich enums, Enum strategy, Constant-specific methods]
summary: "A Java enum is a closed set of singleton objects that can carry fields, constructors, abstract methods implemented per constant, interfaces and static lookup maps — which makes it the lightest way to express a fixed family of behaviours (coin values, vehicle sizes, order-state transitions, log levels) with the compiler enforcing exhaustiveness in a switch; use it when the set is genuinely closed, and a sealed interface or Strategy when it is not."
related: ["[[Open-Closed Principle]]", "[[State]]", "[[Strategy]]", "[[Singleton]]", "[[Interfaces vs Abstract Classes]]"]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Enums with Behaviour

> [!abstract] In one sentence
> An enum is a fixed set of named singletons that can hold data and methods — so a coin knows its value, a log level knows what it accepts, an order status knows which statuses it may move to — and a `switch` over it is checked for completeness by the compiler, which makes enums the right tool for small closed families and the wrong tool for anything that grows.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `OrderStatus.PLACED.canTransitionTo(SHIPPED)` — where should the transition table live so that adding a status cannot silently leave a transition undefined?

## Definition

A Java `enum` is a class with a fixed number of instances created by the JVM at class-init time (which also makes each constant a thread-safe [[Singleton]]). Beyond names, an enum may have: `private final` fields set through a constructor; ordinary methods; `abstract` methods that each constant implements in its own body (constant-specific class bodies); `implements` of interfaces; a `static` lookup map built in a static block; and `EnumMap`/`EnumSet` as fast, ordered collections keyed by it. `switch` over an enum (as an expression, Java 14+) must be exhaustive or have a default — the compiler tells you when you add a constant and forget a case.

## Problem solved

Three recurring LLD situations are closed sets with behaviour: *denominations* (coin or note values, `ATM` dispensing), *levels* (log levels and whether they pass a threshold), and *lifecycles* (which status may follow which). Modelling these as `String` constants scatters the behaviour into `if` chains; modelling each as a full class hierarchy is twelve files for twelve lines of logic. An enum with methods keeps the data, the behaviour and the exhaustiveness check in one place, and the type system stops a `"SHIPED"` typo from compiling.

## How it works

1. Attach data through a constructor: `COIN_5(500)`. Fields are `private final`.
2. Attach uniform behaviour as a normal method on the enum.
3. Attach per-constant behaviour either with an abstract method (each constant has a body) or, cleaner for tables, with a `switch` expression inside one method so the whole policy is visible at once.
4. For transitions, define the allowed set per constant *inside the enum* (`EnumSet` returned by a method, or a `switch`) so it is exhaustive.
5. For lookup by code (`"UPI"` from a request), build a `static final Map<String, PaymentMethod>` once in a static block; never loop `values()` per call.
6. Let the enum implement an interface when callers should depend on the role, not the enum: `enum FixedFee implements FeePolicy`.

```mermaid
stateDiagram-v2
    [*] --> PLACED
    PLACED --> PAID
    PLACED --> CANCELLED
    PAID --> SHIPPED
    PAID --> REFUNDED
    SHIPPED --> DELIVERED
    DELIVERED --> [*]
    CANCELLED --> [*]
    REFUNDED --> [*]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Enums with Behaviour — How it works.excalidraw]]
> [[Enums with Behaviour — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



The transition table that the enum below encodes; a `switch` makes the compiler check that every status has a row.

## Example in Java

Three enums with behaviour: denominations for an ATM, levels for a logger, and an order lifecycle with an exhaustive transition table and a code lookup.

```java
import java.util.*;

enum Note {                                              // data + uniform behaviour
    N2000(2000), N500(500), N200(200), N100(100);
    private final int value;
    Note(int value) { this.value = value; }
    int value() { return value; }
    int countFor(int amount) { return amount / value; }   // how many of me fit
}

enum Level {                                             // ordinal as a threshold
    DEBUG, INFO, WARN, ERROR;
    boolean accepts(Level incoming) { return incoming.ordinal() >= this.ordinal(); }
}

enum OrderStatus {
    PLACED("P"), PAID("A"), SHIPPED("S"), DELIVERED("D"), CANCELLED("C"), REFUNDED("R");

    private final String code;
    OrderStatus(String code) { this.code = code; }
    String code() { return code; }

    Set<OrderStatus> next() {                            // exhaustive: add a constant and this fails to compile
        return switch (this) {
            case PLACED -> EnumSet.of(PAID, CANCELLED);
            case PAID -> EnumSet.of(SHIPPED, REFUNDED);
            case SHIPPED -> EnumSet.of(DELIVERED);
            case DELIVERED, CANCELLED, REFUNDED -> EnumSet.noneOf(OrderStatus.class);
        };
    }
    boolean canTransitionTo(OrderStatus target) { return next().contains(target); }
    boolean isTerminal() { return next().isEmpty(); }

    private static final Map<String, OrderStatus> BY_CODE = new HashMap<>();
    static {
        for (OrderStatus s : values()) BY_CODE.put(s.code, s);
    }
    static OrderStatus fromCode(String code) {
        OrderStatus s = BY_CODE.get(code);
        if (s == null) throw new IllegalArgumentException("unknown status code " + code);
        return s;
    }
}

class Order {
    private OrderStatus status = OrderStatus.PLACED;
    void moveTo(OrderStatus target) {
        if (!status.canTransitionTo(target))
            throw new IllegalStateException(status + " -> " + target + " not allowed");
        status = target;
    }
    OrderStatus status() { return status; }
}
```

`Order.moveTo` is a complete, correct state machine in six lines. When behaviour *per state* grows beyond a transition check (different `cancel()` logic per state, side effects), graduate to the [[State]] pattern.

## Before/after refactor

> [!example] String statuses with scattered transition checks
> **Before**:
> ```java
> // snippet
> if (order.status.equals("PLACED") && newStatus.equals("PAID")) { ... }
> else if (order.status.equals("PAID") && (newStatus.equals("SHIPPED") || newStatus.equals("REFUNDED"))) { ... }
> // repeated, slightly differently, in three services
> ```
> **After** — the enum above: one table, compiler-checked, and `fromCode` is the only place a string is parsed.

## Class diagram

```mermaid
classDiagram
    class OrderStatus {
        <<enumeration>>
        PLACED
        PAID
        SHIPPED
        DELIVERED
        CANCELLED
        REFUNDED
        -String code
        +next() Set~OrderStatus~
        +canTransitionTo(OrderStatus) boolean
        +isTerminal() boolean
        +fromCode(String)$ OrderStatus
    }
    class Order {
        -OrderStatus status
        +moveTo(OrderStatus) void
    }
    class FeePolicy {
        <<interface>>
        +feePaise(long) long
    }
    class FixedFee {
        <<enumeration>>
        HOURLY
        DAILY
    }
    Order --> OrderStatus
    FeePolicy <|.. FixedFee : enum implements interface
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Enums with Behaviour — Class diagram.excalidraw]]
> [[Enums with Behaviour — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Apply when the set is closed by the domain, small (under ~20), and known at compile time: statuses, levels, denominations, days, vehicle size classes, directions. Apply when you want the compiler to force a decision for every member (exhaustive `switch`). Do not apply when new members arrive from configuration, a database or a partner (payment methods added per market, notification channels per tenant): that is an open set and wants an interface with implementations ([[Strategy]]) and a registry. Do not put I/O or heavy state in enums — they are global singletons and live forever. Do not depend on `ordinal()` for persistence (reordering constants changes it); persist `name()` or an explicit `code`.

## Smells it fixes

- `String` constants compared with `equals` for a fixed set.
- `int` codes with a comment explaining what each means.
- A `switch` on a status duplicated in several services.
- A class hierarchy with one trivial subclass per constant and no fields.
- `if (level.equals("ERROR") || level.equals("WARN"))` — threshold logic that should be `ordinal()` comparison.

## Interview script

Use the enum as your first state-machine answer: "Order status is an enum with a `next()` table, so transitions are validated in one place and the compiler forces me to handle a new status everywhere I switch on it. If per-state behaviour grows — different cancellation rules per state — I'd move to the State pattern with one class per state." That sentence shows you know both tools and when to step up. Interviewers check that you did not use strings and that you know the enum is closed. Follow-ups: "How do you add a status without redeploying?" (you cannot; that is the trade-off, and an open set is a different design), "enum vs sealed interface?" (sealed when the members need different *fields*; enum when they differ only in behaviour or constants).

## Spot the violation

```java
// snippet
enum Channel {
    SMS, EMAIL, PUSH;
    void send(User u, String msg) {
        switch (this) {
            case SMS -> TwilioClient.get().send(u.phone(), msg);     // I/O and a global inside an enum
            case EMAIL -> SesClient.get().send(u.email(), msg);
            case PUSH -> FcmClient.get().push(u.token(), msg);
        }
    }
}
```

Channels are an *open* set (WhatsApp next quarter, per-tenant providers) and the enum owns network clients it cannot have injected. Fix: `interface Channel { boolean supports(User u); void send(User u, String msg); }` with one class per channel, injected as a list — the design in [[Design a Notification System]]. Keep an enum only for the channel *kind* used as a key, if you need one at all.

## Related

### Prerequisites
- [[OOP Pillars]]
- [[Interfaces vs Abstract Classes]]

### Builds on this
- [[State]] — when per-state behaviour outgrows the enum
- [[Strategy]] — the open-set alternative
- [[Singleton]] — the enum idiom for a safe singleton
- [[Open-Closed Principle]] — what the closed set trades away
- [[Equals, HashCode & Comparable]] — enums get identity equality and `compareTo` by ordinal for free

### Problems that use it
- [[Design an ATM]]
- [[Design a Logging Framework]]
- [[Design a Food Ordering System]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can write an enum with a constructor, a per-constant method and a static lookup from memory
- [ ] I can encode a transition table that the compiler checks for exhaustiveness
- [ ] I can name when NOT to use an enum (open sets, I/O, ordinal persistence)
- [ ] I have used behavioural enums in three designs without hints
- [ ] I can explain enum vs State vs sealed interface to a colleague in two minutes

## Open questions
- [ ] Which enums in my codebase are persisted by `ordinal()` through JPA's default `@Enumerated`, and what happens if someone reorders them?
- [ ] At what point does a transition table inside an enum become harder to read than one class per state?
