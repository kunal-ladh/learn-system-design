---
title: OOP Pillars
type: concept
category: Foundations
tags: [concept, foundations]
aliases: [Encapsulation Abstraction Inheritance Polymorphism, Four Pillars of OOP]
summary: "The four OOP pillars — encapsulation (state behind behaviour), abstraction (contract without mechanism), inheritance (is-a reuse) and polymorphism (one call, many behaviours) — are the vocabulary every LLD interview is graded in; in Java you express them with private fields, interfaces, extends/implements and dynamic dispatch, and the grading question is whether you used each one where it buys something."
related: ["[[SOLID Principles]]", "[[Composition over Inheritance]]", "[[Interfaces vs Abstract Classes]]", "[[Immutability & Value Objects]]", "[[Object Modelling from Requirements]]"]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# OOP Pillars

> [!abstract] In one sentence
> Encapsulation hides state behind behaviour, abstraction hides mechanism behind a contract, inheritance reuses a type's shape through an is-a relationship, and polymorphism lets one call site dispatch to many implementations — the four moves from which every pattern in this vault is assembled.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `Vehicle v = new Car(); v.requiredSpot();` — which pillar decides that `Car.requiredSpot()` runs, and which pillar is violated if `Car` exposes `public int wheels`?

## Definition

The four pillars are not Java features; they are design goals that Java features serve.

| Pillar | Goal | Java mechanism | What it protects you from |
|---|---|---|---|
| Encapsulation | an object's invariants are enforced by the object, not by every caller | `private` fields, methods that validate before mutating | corrupt state, logic duplicated at every call site |
| Abstraction | callers depend on *what* a thing does, never *how* | `interface`, `abstract class`, well-named public methods | ripple changes when an implementation changes |
| Inheritance | a subtype reuses and specialises a supertype's shape | `extends`, `super`, `@Override` | duplicated structure across siblings |
| Polymorphism | one call site, behaviour chosen by the runtime type | dynamic dispatch on overridden methods; overloading at compile time | `if (type == X)` ladders |

The pillar interviewers probe hardest is encapsulation, because it is the one most candidates get wrong under time pressure: a class with getters and setters for every field has no encapsulation at all, it is a struct with ceremony.

## Problem solved

Without these four, a growing codebase ends up as procedural code over shared mutable data: every function reads any field, invariants are checked in some places and not others, and adding a variant means finding every `switch` on a type tag. The pillars give you four places to put a change so it stays local. Encapsulation localises invariant checks to the class, abstraction localises the *mechanism* of a collaborator behind an interface, inheritance localises shared structure in one supertype, and polymorphism localises the choice of behaviour to the object instead of to each caller.

## How it works

**Encapsulation** is about the *writes*. A `BankAccount` that exposes `setBalance` has handed its invariant ("balance never goes negative unless overdraft is enabled") to every caller. Make the state private and expose the *operations* of the domain (`debit`, `credit`, `freeze`), each of which validates and then mutates. The test: can a caller put the object into an invalid state without going through a method that checks? If yes, it is not encapsulated.

**Abstraction** is about the *call sites*. `PaymentGateway.charge(customerId, amount)` tells the caller everything it needs; whether the implementation calls Razorpay or a sandbox is invisible. The test: can you swap the implementation without touching callers? See [[Interfaces vs Abstract Classes]] for which Java construct to pick.

**Inheritance** is about *shape reuse*, and it is the pillar to use least. It buys you a shared supertype so that `List<Vehicle>` can hold cars and trucks, and shared fields or template steps in one place. It costs you the tightest coupling Java has: a subclass depends on the parent's protected internals and on the exact order of the parent's method calls. [[Composition over Inheritance]] covers when to refuse it.

**Polymorphism** is what makes the other three pay off. When `ParkingLot` holds `List<Vehicle>` and calls `v.requiredSpot()`, the JVM looks up the method in the runtime class of `v` (virtual dispatch through the vtable). The caller has one line; the variants have one method each. Overloading (same name, different parameter types, resolved at compile time) is also called polymorphism but buys far less — it is convenience, not extensibility.

```mermaid
flowchart LR
    caller["ParkingLot.park(v)"] -->|"v.requiredSpot()"| disp{"runtime class of v?"}
    disp -->|"Car"| car["returns MEDIUM"]
    disp -->|"Bike"| bike["returns SMALL"]
    disp -->|"Truck"| truck["returns LARGE"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[OOP Pillars — How it works.excalidraw]]
> [[OOP Pillars — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

All four pillars in one compiling unit: an abstract `Vehicle` (inheritance + abstraction), a `ParkingSpot` whose state can only change through validated operations (encapsulation), and a lot that dispatches on the runtime type (polymorphism).

```java
import java.util.*;

enum SpotSize { SMALL, MEDIUM, LARGE }

abstract class Vehicle {
    private final String plate;                       // encapsulated: no setter, validated once
    protected Vehicle(String plate) {
        this.plate = Objects.requireNonNull(plate, "plate");
    }
    public String plate() { return plate; }
    public abstract SpotSize requiredSpot();          // abstraction: contract, no mechanism
}

class Bike extends Vehicle {
    Bike(String plate) { super(plate); }
    @Override public SpotSize requiredSpot() { return SpotSize.SMALL; }
}

class Car extends Vehicle {
    Car(String plate) { super(plate); }
    @Override public SpotSize requiredSpot() { return SpotSize.MEDIUM; }
}

class ParkingSpot {
    private final SpotSize size;
    private Vehicle occupant;                         // null means free; nobody outside can set it

    ParkingSpot(SpotSize size) { this.size = size; }

    boolean canFit(Vehicle v) {
        return occupant == null && size.ordinal() >= v.requiredSpot().ordinal();
    }

    void park(Vehicle v) {                            // invariant enforced here, once
        if (!canFit(v)) throw new IllegalStateException("spot " + size + " cannot take " + v.plate());
        occupant = v;
    }

    Optional<Vehicle> vacate() {
        Vehicle out = occupant;
        occupant = null;
        return Optional.ofNullable(out);
    }
}

class ParkingLot {
    private final List<ParkingSpot> spots;
    ParkingLot(List<ParkingSpot> spots) { this.spots = List.copyOf(spots); }

    Optional<ParkingSpot> park(Vehicle v) {           // polymorphism: one call, many vehicle types
        for (ParkingSpot s : spots) {
            if (s.canFit(v)) { s.park(v); return Optional.of(s); }
        }
        return Optional.empty();
    }
}
```

**Time** O(spots) per park · **Space** O(1) extra — the point is the shape, not the search.

## Before/after refactor

> [!example] From struct-with-setters to an object that owns its invariant
> **Before** — every caller is responsible for the rule, so the rule lives nowhere:
> ```java
> // snippet
> class Account { public double balance; public boolean frozen; }
> // somewhere in a service:
> if (!acc.frozen && acc.balance >= amt) acc.balance -= amt;   // and in five other places, slightly differently
> ```
> **After** — the rule has exactly one home and a name:
> ```java
> // snippet
> class Account {
>     private long balancePaise; private boolean frozen;
>     void debit(long paise) {
>         if (frozen) throw new IllegalStateException("frozen");
>         if (paise > balancePaise) throw new IllegalStateException("insufficient");
>         balancePaise -= paise;
>     }
> }
> ```
> Notice the second change: money moved from `double` to `long` paise. Encapsulation makes that a one-class change; with public fields it would touch every caller. See [[Immutability & Value Objects]] for the `Money` type that follows.

## Class diagram

```mermaid
classDiagram
    class Vehicle {
        <<abstract>>
        -String plate
        +plate() String
        +requiredSpot() SpotSize
    }
    class Bike {
        +requiredSpot() SpotSize
    }
    class Car {
        +requiredSpot() SpotSize
    }
    class ParkingSpot {
        -SpotSize size
        -Vehicle occupant
        +canFit(Vehicle) boolean
        +park(Vehicle) void
        +vacate() Optional~Vehicle~
    }
    class ParkingLot {
        -List~ParkingSpot~ spots
        +park(Vehicle) Optional~ParkingSpot~
    }
    Vehicle <|-- Bike
    Vehicle <|-- Car
    ParkingLot "1" *-- "many" ParkingSpot : owns
    ParkingSpot "1" o-- "0..1" Vehicle : holds
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[OOP Pillars — Class diagram.excalidraw]]
> [[OOP Pillars — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Apply encapsulation and abstraction always; there is no LLD answer where a public mutable field or a caller that depends on a concrete class is the better choice. Apply inheritance only when the subtype is a genuine *is-a* that will be used *through the supertype* — `List<Vehicle>` — and the hierarchy is stable (vehicle kinds do not change weekly). Do not inherit to share a helper method; compose a collaborator instead. Do not reach for runtime polymorphism when there is exactly one implementation and no test double: an interface with one implementation is a cost without a payoff until the second implementation or the test appears ([[DRY, KISS & YAGNI]]).

## Smells it fixes

- **Anaemic domain model**: classes with only getters and setters, all logic in a `Service`. Move the invariant-protecting operations onto the entity.
- **Type-tag switches**: `if (vehicle.getType() == CAR)` repeated across the codebase. Replace with a polymorphic method on `Vehicle`.
- **Leaky abstractions**: a `Repository` interface whose methods return `ResultSet`. The contract exposes the mechanism.
- **Deep inheritance for reuse**: `SmsNotifier extends EmailNotifier` because they share a retry loop. Extract the retry into a collaborator ([[Composition over Inheritance]]).

## Interview script

Open with the model, not the pillars by name: "I will keep `ParkingSpot` responsible for its own occupancy rule, so `park` validates and nobody else touches the occupant field. Vehicles share an abstract `Vehicle` because the lot needs to treat them uniformly, and each vehicle answers `requiredSpot()` itself, so adding a `Van` is one class and zero changes to the lot." You have just demonstrated all four pillars in three sentences without reciting a list. What the interviewer checks: do your public methods read like domain operations (`park`, `vacate`) or like field access (`setOccupant`)? Do callers depend on `Vehicle` or on `Car`? Follow-ups to expect: "What if a car can take a large spot when mediums are full?" (that is a policy — a [[Strategy]], not a vehicle concern) and "Why abstract class rather than interface for `Vehicle`?" ([[Interfaces vs Abstract Classes]]).

## Spot the violation

```java
// snippet
class Ticket {
    public String id;
    public long entryEpochMillis;
    public long exitEpochMillis;      // 0 means "not exited yet"
}
// elsewhere: fee = calc.fee(ticket.exitEpochMillis - ticket.entryEpochMillis);
```

Three problems: the sentinel `0` is a convention every reader must know; `exit` can be set before `entry`; the duration computation is a caller's job. Fix — make the ticket own its lifecycle and its derived values:

```java
// snippet
class Ticket {
    private final String id;
    private final Instant entry;
    private Instant exit;                              // null until closed, never exposed raw
    Ticket(String id, Instant entry) { this.id = id; this.entry = entry; }
    void close(Instant at) {
        if (exit != null) throw new IllegalStateException("already closed");
        if (at.isBefore(entry)) throw new IllegalArgumentException("exit before entry");
        exit = at;
    }
    Duration duration(Instant now) { return Duration.between(entry, exit != null ? exit : now); }
}
```

## Related

### Prerequisites
- [[Object Modelling from Requirements]] — where the classes come from in the first place

### Builds on this
- [[SOLID Principles]] — the five rules for *how* to apply the pillars
- [[Composition over Inheritance]] — the pillar to use least, and what to use instead
- [[Interfaces vs Abstract Classes]] — the two Java faces of abstraction
- [[Immutability & Value Objects]] — encapsulation taken to its limit
- [[UML & Mermaid Class Diagrams]] — how to draw what you just designed

### Problems that use it
- [[Design a Parking Lot]]
- [[Design a Vending Machine]]
- [[Design a Library Management System]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state each pillar in one sentence with its Java mechanism
- [ ] I can show why a class of getters and setters has no encapsulation
- [ ] I can name when NOT to use inheritance
- [ ] I have designed three problems where every public method is a domain operation
- [ ] I can explain virtual dispatch to a colleague in two minutes

## Open questions
- [ ] In my service code, which entities are anaemic (all logic in services) and which invariant would move onto them first?
- [ ] Where do I currently switch on an enum type tag that should be a polymorphic method?
