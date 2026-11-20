---
title: Open-Closed Principle
type: concept
category: SOLID
tags: [concept, solid]
aliases: [OCP, Open/Closed]
summary: "OCP says a module should be open for extension and closed for modification — you add a variant by adding a class, not by editing a switch — and it is achieved by naming the axis of change, putting an interface on it and letting polymorphism pick the variant; it is the principle that turns a growing if-else into Strategy, State or Chain of Responsibility."
related: ["[[SOLID Principles]]", "[[Strategy]]", "[[Dependency Inversion Principle]]", "[[State]]", "[[Chain of Responsibility]]", "[[Enums with Behaviour]]"]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Open-Closed Principle

> [!abstract] In one sentence
> Design the code so that the next variant — a new pricing rule, a new vehicle type, a new notification channel — is a new class plus a line of wiring, and never an edit to a class that already works and is already tested.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> You can make a `switch` over an enum OCP-compliant without adding any interface. How?

## Definition

A module is *closed* when it is finished — compiled, tested, deployed — and other code depends on it. It is *open* when you can still change its behaviour. OCP demands both at once, which sounds contradictory until you see the mechanism: the closed module depends on an *abstraction*, and the open part is the set of implementations of that abstraction. You extend the system by adding implementations; the closed module never learns about them.

## Problem solved

Every `if (type == A) ... else if (type == B)` is a list of variants written into the module that uses them. Each new variant is an edit to a file that already works, a re-review of logic that did not change, a re-test of paths that did not change, and a chance to break them. In a payment service, that is editing the money path to add a loyalty discount. OCP moves the variants out so the stable path stays stable; the risk of a new variant is confined to the new class.

## How it works

1. Find the *axis of change* — the thing that varies: the pricing rule, the allocation policy, the channel.
2. Define an interface whose single method expresses *what varies* (`Money price(Trip t)`), not how.
3. Make the stable module hold a reference to the interface and call it. It no longer knows the variants.
4. Each variant becomes a class. Selection happens at the *edge* — construction, configuration, a registry map — never inside the stable module.

Three Java mechanisms deliver OCP, from most to least flexible: an interface with implementations (runtime choice, unbounded variants); an abstract class with hook methods ([[Template Method]]); and an enum with behaviour per constant ([[Enums with Behaviour]]) — closed to *unknown* variants but adding a constant forces every exhaustive `switch` to be revisited by the compiler, which is a feature when the set is genuinely finite.

```mermaid
flowchart TD
    s["Stable module<br/>(closed)"] -->|"calls"| i["Interface on the axis of change"]
    i -.->|"implemented by"| a["Variant A<br/>(existing)"]
    i -.->|"implemented by"| b["Variant B<br/>(existing)"]
    i -.->|"implemented by"| c["Variant C<br/>(added later)"]
    wire["Wiring at the edge<br/>(config / registry)"] -->|"chooses"| i
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Open-Closed Principle — How it works.excalidraw]]
> [[Open-Closed Principle — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

A cab-fare calculator closed to modification and open to new pricing: surge and night pricing are added as classes; `FareService` is never edited.

```java
import java.util.*;

record Trip(double km, int minutes, int hourOfDay) {}
record Money(long paise) {
    Money times(double f) { return new Money(Math.round(paise * f)); }
}

interface PricingRule {                                  // the axis of change
    boolean applies(Trip t);
    Money price(Trip t, Money base);
}

class NightSurcharge implements PricingRule {
    public boolean applies(Trip t) { return t.hourOfDay() >= 23 || t.hourOfDay() < 5; }
    public Money price(Trip t, Money base) { return base.times(1.25); }
}

class LongTripDiscount implements PricingRule {
    public boolean applies(Trip t) { return t.km() > 50; }
    public Money price(Trip t, Money base) { return base.times(0.9); }
}

class FareService {                                      // closed: this class is finished
    private final long perKmPaise;
    private final List<PricingRule> rules;               // open: any number of rules, injected
    FareService(long perKmPaise, List<PricingRule> rules) {
        this.perKmPaise = perKmPaise;
        this.rules = List.copyOf(rules);
    }
    Money fare(Trip t) {
        Money m = new Money(Math.round(t.km() * perKmPaise));
        for (PricingRule r : rules) if (r.applies(t)) m = r.price(t, m);
        return m;
    }
}
```

Adding "airport pickup fee" is a new `PricingRule` and one more element in the list passed at construction — a Spring `List<PricingRule>` injection does the wiring for free.

## Before/after refactor

> [!example] Vehicle sizes in a parking lot
> **Before** — the allocator edits itself for every vehicle kind:
> ```java
> // snippet
> SpotSize needed(Vehicle v) {
>     if (v instanceof Bike) return SMALL;
>     if (v instanceof Car) return MEDIUM;
>     if (v instanceof Truck) return LARGE;
>     throw new IllegalArgumentException();          // the line you forget to update
> }
> ```
> **After** — the knowledge lives with the variant:
> ```java
> // snippet
> abstract class Vehicle { abstract SpotSize requiredSpot(); }
> class Van extends Vehicle { SpotSize requiredSpot() { return LARGE; } }   // new kind: one class
> ```
> If the set of kinds is closed and small, a `sealed interface Vehicle permits Bike, Car, Truck` with an exhaustive `switch` is also OCP-friendly: the compiler finds every site that must change.

## Class diagram

```mermaid
classDiagram
    class PricingRule {
        <<interface>>
        +applies(Trip) boolean
        +price(Trip, Money) Money
    }
    class FareService {
        -long perKmPaise
        -List~PricingRule~ rules
        +fare(Trip) Money
    }
    PricingRule <|.. NightSurcharge
    PricingRule <|.. LongTripDiscount
    PricingRule <|.. AirportFee
    FareService "1" o-- "many" PricingRule : applies in order
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Open-Closed Principle — Class diagram.excalidraw]]
> [[Open-Closed Principle — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Apply where the requirements *say* something will vary ("we may add more payment methods", "pricing changes by city") or where the domain obviously has a family (channels, vehicle kinds, split strategies). Do not apply to things that have one value and no stated reason to vary: making `TicketIdGenerator` an interface before a second generator exists is speculative generality. Also do not confuse OCP with "never change code": when the *interface itself* is wrong, changing it is the right move. OCP protects the stable *callers*, not every line ever written.

## Smells it fixes

- `switch`/`if-else` chains over a type, enum or string that grow with each release.
- `instanceof` ladders.
- A method that takes a `String mode` and branches on it.
- Copy-paste of a class with one line changed, because the original could not be extended.

## Interview script

The golden sentence from your plan is OCP: "I'm using a `PricingRule` interface here because pricing is the thing most likely to change, and I want new rules to be new classes rather than edits to `FareService`." Say it while drawing the arrow from the service to the interface. The interviewer checks that you picked the *right* axis (pricing, not `Trip`) and that you did not interface everything. Expect "how is a rule chosen?" — answer with the edge: registry, configuration or a `Map<Key, Rule>` built at startup — and "what if two rules conflict?" — ordering is part of the contract; make it explicit (a `priority()` method or ordered list).

## Spot the violation

```java
// snippet
class Notifier {
    void send(User u, String channel, String msg) {
        switch (channel) {
            case "SMS" -> smsClient.send(u.phone(), msg);
            case "EMAIL" -> mailClient.send(u.email(), msg);
            case "PUSH" -> pushClient.send(u.deviceToken(), msg);
        }
    }
}
```

WhatsApp arrives next sprint and `Notifier` is opened again. Fix:

```java
// snippet
interface Channel { boolean supports(User u); void send(User u, String msg); }
class Notifier {
    private final List<Channel> channels;                // SmsChannel, EmailChannel, PushChannel, WhatsAppChannel
    void send(User u, String msg) { channels.stream().filter(c -> c.supports(u)).forEach(c -> c.send(u, msg)); }
}
```

## Related

### Prerequisites
- [[SOLID Principles]]
- [[OOP Pillars]]

### Builds on this
- [[Strategy]] — OCP for an algorithm
- [[State]] — OCP for behaviour that depends on a lifecycle stage
- [[Chain of Responsibility]] — OCP for a sequence of handlers
- [[Decorator]] — OCP for adding behaviour around an object
- [[Dependency Inversion Principle]] — how the closed module gets its implementations
- [[Enums with Behaviour]] — OCP for a finite, known set

### Problems that use it
- [[Design a Rate Limiter]]
- [[Design a Cab Booking System]]
- [[Design a Notification System]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state OCP as "new variant = new class + wiring"
- [ ] I can find the axis of change in a requirement sentence
- [ ] I can name when NOT to add the interface
- [ ] I have converted three switches into polymorphism without hints
- [ ] I can explain the sealed-interface trade-off in two minutes

## Open questions
- [ ] When is a sealed interface with exhaustive switch *better* than an open interface for OCP?
- [ ] How do Spring's `List<Bean>` injections and `@Order` interact with the rule-ordering contract?
