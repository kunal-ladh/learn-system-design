---
title: Interfaces vs Abstract Classes
type: concept
category: Foundations
tags: [concept, foundations]
aliases: [Interface or abstract class, Abstract class vs interface]
summary: "An interface declares a capability any class can promise (multiple allowed, no state, default methods since Java 8, sealed since 17); an abstract class declares a partial implementation with state and a constructor that subclasses complete (single inheritance) — default to interfaces for every contract you inject or swap, and use an abstract class only when subclasses genuinely share fields or a template skeleton."
related: ["[[Composition over Inheritance]]", "[[Template Method]]", "[[Interface Segregation Principle]]", "[[Dependency Inversion Principle]]", "[[Enums with Behaviour]]"]
priority: medium
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Interfaces vs Abstract Classes

> [!abstract] In one sentence
> Use an interface to say *what* a type can do (a capability, implementable by anyone, combinable with others) and an abstract class to say *how most of it is done* (shared fields, a constructor, a skeleton with holes) — and when in doubt pick the interface, because it is the one you can add later without breaking anything.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Since Java 8 an interface can carry method bodies (`default`). What is the one thing an abstract class can still do that an interface cannot, and why does that one thing decide the choice?

## Definition

| | Interface | Abstract class |
|---|---|---|
| Expresses | a capability / contract | a partial type |
| Instance state | none (only `static final` constants) | fields, any visibility |
| Constructor | no | yes — can enforce invariants at construction |
| Method bodies | `default`, `static`, `private` (Java 9) | any |
| Inheritance | a class implements many | a class extends one |
| Sealing | `sealed interface … permits` (Java 17) | `sealed abstract class` also allowed |
| Functional use | one abstract method → lambda target | never a lambda target |
| Evolution | adding an abstract method breaks all implementers; a `default` does not | adding a concrete method is safe |

The deciding row is *instance state and constructor*. If the shared thing is a field that every subtype needs (a `plate`, a `name`, a `createdAt`), an abstract class holds it once. If the shared thing is a promise, an interface.

## Problem solved

Choosing wrong in either direction costs you. An abstract class where an interface would do blocks the implementer from extending anything else, cannot be a lambda, and drags its fields into classes that do not need them. An interface where an abstract class would do forces each implementation to re-declare the same three fields and the same constructor validation, and the duplication drifts. The interview version of the question is "why did you make `Vehicle` abstract and `FeePolicy` an interface?" — you need a one-sentence answer for each.

## How it works

1. Start with an interface for anything injected, swapped or faked: policies, gateways, repositories, listeners. These are roles ([[Interface Segregation Principle]]) and roles are interfaces.
2. If several implementations end up with identical fields *and* identical constructor validation, introduce an abstract class *behind* the interface: `interface Vehicle` stays the public type, `abstract class BaseVehicle implements Vehicle` holds the plate. Callers never see the base class.
3. If the shared thing is an algorithm skeleton with varying steps, the abstract class is a [[Template Method]] — acceptable inheritance because subclasses exist only to fill the holes.
4. For small, fixed families where you want the compiler to enforce exhaustiveness, use a `sealed interface` with records as the leaves and `switch` with pattern matching ([[Enums with Behaviour]] covers the enum alternative).

```mermaid
flowchart TD
    q1{"Will it be injected,<br/>swapped or faked?"} -->|"yes"| i["interface"]
    q1 -->|"no"| q2{"Do subtypes share<br/>fields + constructor checks?"}
    q2 -->|"yes"| a["abstract class<br/>(optionally behind an interface)"]
    q2 -->|"no"| q3{"Shared algorithm skeleton<br/>with varying steps?"}
    q3 -->|"yes"| t["abstract class<br/>(Template Method)"]
    q3 -->|"no"| i
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Interfaces vs Abstract Classes — How it works.excalidraw]]
> [[Interfaces vs Abstract Classes — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

Both tools in one design: `Vehicle` is the public interface (lot code depends on it), `BaseVehicle` removes the duplicated plate handling, and `FeePolicy` is a pure interface because it is swapped and faked.

```java
import java.util.*;

enum SpotSize { SMALL, MEDIUM, LARGE }

interface Vehicle {                               // the contract the lot depends on
    String plate();
    SpotSize requiredSpot();
}

abstract class BaseVehicle implements Vehicle {   // shared state + validation, hidden from callers
    private final String plate;
    protected BaseVehicle(String plate) {
        if (plate == null || plate.isBlank()) throw new IllegalArgumentException("plate required");
        this.plate = plate.trim().toUpperCase();
    }
    @Override public final String plate() { return plate; }
}

class Car extends BaseVehicle {
    Car(String plate) { super(plate); }
    public SpotSize requiredSpot() { return SpotSize.MEDIUM; }
}

class Truck extends BaseVehicle {
    Truck(String plate) { super(plate); }
    public SpotSize requiredSpot() { return SpotSize.LARGE; }
}

interface FeePolicy { long feePaise(long minutes); }     // pure contract: lambda-friendly, fakeable

class ExitGate {
    private final FeePolicy policy;
    ExitGate(FeePolicy policy) { this.policy = policy; }
    long settle(Vehicle v, long minutes) { return policy.feePaise(minutes); }
}

class Demo {
    static long run() {
        ExitGate gate = new ExitGate(min -> ((min + 59) / 60) * 2000);   // lambda implements the interface
        return gate.settle(new Car("ka01ab1234"), 125);
    }
}
```

Because `FeePolicy` is an interface with one method, the test can pass `min -> 0`. Because `BaseVehicle` has a constructor, every vehicle is guaranteed a normalised plate.

## Before/after refactor

> [!example] An abstract class as the injected type
> **Before** — `NotificationChannel` is abstract so it can share a `name` field; every channel must extend it, none can be a lambda, and the mock in tests has to subclass:
> ```java
> // snippet
> abstract class NotificationChannel {
>     protected final String name;
>     NotificationChannel(String name) { this.name = name; }
>     abstract void send(User u, String msg);
> }
> ```
> **After** — the capability is an interface; the shared field moves into an optional base class or is simply a method:
> ```java
> // snippet
> interface NotificationChannel { String name(); void send(User u, String msg); }
> record SmsChannel(SmsClient client) implements NotificationChannel {
>     public String name() { return "sms"; }
>     public void send(User u, String msg) { client.send(u.phone(), msg); }
> }
> ```
> Records can implement interfaces but cannot extend classes — one more reason to make the contract an interface.

## Class diagram

```mermaid
classDiagram
    class Vehicle {
        <<interface>>
        +plate() String
        +requiredSpot() SpotSize
    }
    class BaseVehicle {
        <<abstract>>
        -String plate
        +plate() String
    }
    class FeePolicy {
        <<interface>>
        +feePaise(long minutes) long
    }
    Vehicle <|.. BaseVehicle
    BaseVehicle <|-- Car
    BaseVehicle <|-- Truck
    ExitGate --> FeePolicy
    ExitGate ..> Vehicle
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Interfaces vs Abstract Classes — Class diagram.excalidraw]]
> [[Interfaces vs Abstract Classes — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Dashed realisation (`<|..`) for the interface, solid inheritance (`<|--`) for the class — see [[UML & Mermaid Class Diagrams]].

## When to apply / when not

Interface: every role you inject; every type with more than one unrelated implementer; anything a record should implement; anything you want as a lambda. Abstract class: shared fields with constructor validation; template skeletons; a base for a *closed* family you own. Do not use an abstract class as the public type of a role — put an interface in front. Do not use `default` methods to smuggle state-dependent logic into an interface; a default method that needs a field is a sign you wanted an abstract class behind the interface. Do not create an abstract class with no abstract methods — that is a concrete class with a lock on it.

## Smells it fixes

- Three implementations with the same three fields and the same null checks.
- A mock that has to `extends` a base class and call a constructor to test a one-method behaviour.
- `default` methods on an interface that call `this.getSomething()` five times to simulate state.
- A class that needs two base behaviours and can only extend one.
- `instanceof` on an abstract class because callers were handed the implementation type.

## Interview script

Answer the choice before it is asked, in one sentence per type: "`Vehicle` is an interface because the lot only needs `requiredSpot()`; I'll add a small abstract base to normalise plates if we see duplication. `FeePolicy` is an interface so I can fake it and pass a lambda." Interviewers check that you know the state/constructor distinction and that your injected types are interfaces. Follow-ups: "Java 8 defaults — why still abstract classes?" (state and constructors), "sealed?" (closed families with exhaustive switches), "what breaks if you add a method to the interface later?" (implementers; use a `default` or a new role interface).

## Spot the violation

```java
// snippet
abstract class Repository<T> {
    protected final DataSource ds = DataSources.global();    // state nobody can replace
    abstract T findById(String id);
    abstract void save(T t);
}
class OrderService { OrderService(Repository<Order> repo) { /* ... */ } }   // depends on the abstract class
```

Tests must subclass and inherit the global `DataSource`. Fix: `interface OrderRepository { Optional<Order> findById(String id); void save(Order o); }` as the injected type; an abstract `JdbcRepository` may exist behind it for the real implementations, taking the `DataSource` through its constructor.

## Related

### Prerequisites
- [[OOP Pillars]]

### Builds on this
- [[Composition over Inheritance]] — why the interface is the safer default
- [[Template Method]] — the abstract class used well
- [[Interface Segregation Principle]] — how to size the interface
- [[Dependency Inversion Principle]] — why injected types are interfaces
- [[Enums with Behaviour]] — the third option for fixed families
- [[UML & Mermaid Class Diagrams]] — drawing the difference

### Problems that use it
- [[Design a Parking Lot]]
- [[Design a Logging Framework]]
- [[Design Chess]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the deciding difference (state + constructor) in one sentence
- [ ] I can draw interface-in-front, abstract-class-behind
- [ ] I can name when NOT to use an abstract class
- [ ] I have justified the choice for every type in three designs without hints
- [ ] I can explain default methods and sealed types to a colleague in two minutes

## Open questions
- [ ] In my Spring services, which base classes could become an interface plus a record?
- [ ] When does a `sealed interface` with records beat an enum for a fixed family?
