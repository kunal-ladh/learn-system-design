---
title: Factory Method
type: pattern
category: Creational
tier: core
tags: [pattern, creational, core]
aliases: [Factory Method pattern, Static factory, Simple factory, Factory]
summary: "Factory Method puts object creation behind a method so callers ask for 'a vehicle for this string', 'a parser for this content type', 'a rate limiter for this config' and get the right concrete class without naming it — in Java usually a static factory or a registry map from key to constructor rather than the GoF subclass-overrides-creator form; it pairs with Strategy and State (something must pick the implementation) and is over-engineering when there is one concrete class."
related: ["[[Design Patterns Overview]]", "[[Abstract Factory]]", "[[Builder]]", "[[Strategy]]", "[[Singleton]]", "[[Design a Parking Lot]]", "[[Design a Notification System]]", "[[Design Chess]]", "[[Design Snake and Ladder]]"]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Factory Method

> [!abstract] In one sentence
> When the caller knows *what kind* it wants (a key, a config, an input) but must not know *which class* that is, put a method between them — `Vehicle.of(plate, type)`, `ChannelFactory.forKind("sms")`, `RateLimiters.from(config)` — so the mapping from key to class lives in one place, new classes are registered there, and constructors stop leaking across the code base.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> The parking gate reads `"CAR"` from a card. Three designs: `new Car(plate)` at the gate, `Vehicle.of(plate, "CAR")` as a static factory, and an abstract `Gate` subclassed per vehicle type with a `createVehicle()` override. Which one is the GoF Factory Method, which is what you should write, and why is the third wrong here?

## Intent

Define an interface for creating an object, but let the implementation decide which class to instantiate — the creation point defers to a method whose body (or override) picks the concrete type.

## Problem it solves (the smell)

`new ConcreteX()` scattered across callers, each with a `switch (type)` deciding which `new`; or a class that must create collaborators but should not depend on their concrete types (a notification service that creates channels). When a new type arrives, every switch changes; when a constructor changes, every caller changes. The factory centralises the decision and the construction.

## Structure

```mermaid
classDiagram
    class Vehicle {
        <<record>>
        +plate: String
        +type: VehicleType
    }
    class VehicleType {
        <<enumeration>>
        MOTORCYCLE
        CAR
        TRUCK
        +fitsIn(SpotSize) boolean
    }
    class Channel {
        <<interface>>
        +send(to, msg)
    }
    class ChannelFactory {
        -registry: Map~String, Supplier~
        +register(kind, supplier)
        +create(kind) Channel
    }
    class SmsChannel
    class EmailChannel
    Vehicle --> VehicleType
    Channel <|.. SmsChannel
    Channel <|.. EmailChannel
    ChannelFactory ..> Channel : creates
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Factory Method — Structure.excalidraw]]
> [[Factory Method — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Product** (the interface or record), **ConcreteProduct**, **Creator** (the factory: a static method, a registry object, or — GoF form — an abstract class with a `create()` hook overridden by subclasses). In modern Java the registry or static form is almost always what you want; the subclass form appears when the *creator itself* is the varying thing (a `Game` subclass that creates its own `Board`).

## Java implementation

```java
import java.util.*;
import java.util.function.*;

enum SpotSize { SMALL, MEDIUM, LARGE }

enum VehicleType {
    MOTORCYCLE(SpotSize.SMALL), CAR(SpotSize.MEDIUM), TRUCK(SpotSize.LARGE);
    final SpotSize minSpot;
    VehicleType(SpotSize s) { this.minSpot = s; }
    boolean fitsIn(SpotSize spot) { return spot.ordinal() >= minSpot.ordinal(); }
}

record Vehicle(String plate, VehicleType type) {
    static Vehicle of(String plate, String kind) {                        // static factory: one place that parses a key
        Objects.requireNonNull(plate, "plate");
        try { return new Vehicle(plate, VehicleType.valueOf(kind.trim().toUpperCase(Locale.ROOT))); }
        catch (IllegalArgumentException e) { throw new IllegalArgumentException("unknown vehicle kind: " + kind); }
    }
}

interface Channel { String send(String to, String message); }

final class SmsChannel implements Channel { public String send(String to, String m) { return "sms:" + to + ":" + m; } }
final class EmailChannel implements Channel { public String send(String to, String m) { return "email:" + to + ":" + m; } }

final class ChannelFactory {                                              // registry factory: open for extension without edits
    private final Map<String, Supplier<Channel>> registry = new HashMap<>();
    ChannelFactory register(String kind, Supplier<Channel> supplier) { registry.put(kind, supplier); return this; }
    Channel create(String kind) {
        Supplier<Channel> s = registry.get(kind);
        if (s == null) throw new IllegalArgumentException("no channel for " + kind + "; known: " + registry.keySet());
        return s.get();
    }
}

class Demo {
    static void run() {
        Vehicle v = Vehicle.of("KA01AB1234", "car");
        System.out.println(v + " fits MEDIUM: " + v.type().fitsIn(SpotSize.MEDIUM));
        ChannelFactory channels = new ChannelFactory().register("sms", SmsChannel::new).register("email", EmailChannel::new);
        System.out.println(channels.create("sms").send("+91-98", "hi"));     // sms:+91-98:hi
    }
}
```

The GoF subclass form, for when the creator is what varies:

```java
import java.util.*;

interface Board { int size(); }
record SquareBoard(int size) implements Board {}

abstract class Game {                                                      // creator with a factory method hook
    protected abstract Board createBoard();                               // subclasses decide the product
    private Board board;
    final void start() { board = createBoard(); }                         // the template that uses the hook
    Board board() { return board; }
}

final class TicTacToe extends Game { protected Board createBoard() { return new SquareBoard(3); } }
final class Chess extends Game { protected Board createBoard() { return new SquareBoard(8); } }
```

## A real example from fintech/backend

`PaymentGatewayFactory.forCountryAndMethod("IN", UPI)` returning the right client; `KycVerifierFactory.forDocument(docType)`; `RateLimiters.from(config)` turning `algorithm: token-bucket, capacity: 100` into a `TokenBucket`. In each, the factory is also where the only `switch` on the key is allowed to exist, and where the construction details (credentials, timeouts) are assembled so callers never see them.

> [!example] Where Spring and the JDK use it
> `List.of`, `Map.of`, `Optional.of`, `LocalDate.of`, `Integer.valueOf` (static factories with the *same* interface returning different classes — `List.of(1)` and `List.of(1, 2, 3)` are different implementations); `Calendar.getInstance()`; `Executors.newFixedThreadPool`; `Charset.forName`; `DriverManager.getConnection`. Spring: `BeanFactory.getBean` is the registry factory at scale; `FactoryBean<T>` lets a bean be created by a method; `@Bean` methods are factory methods the container calls.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| One place maps keys to classes; callers never name concretes | One more indirection; a reader must find the factory to know what is created |
| New product = new class + one registration | A registry keyed by strings fails at runtime, not compile time (use enums for closed sets) |
| Construction details (validation, defaults, caching) centralised | The GoF subclass form multiplies classes; prefer static/registry |
| Pairs with Strategy/State to pick the implementation | With one product it is YAGNI: `new` is a factory with zero indirection |

## Related patterns and how to tell them apart

- [[Abstract Factory]] — a factory for *families* of related products that must match (all SMS-provider objects together); Factory Method makes one product.
- [[Builder]] — step-by-step construction of one complex object; Factory Method picks a class and calls its constructor.
- [[Strategy]] / [[State]] — what the factory usually creates.
- [[Singleton]] — a factory may cache and return the same instance; the caller cannot tell.
- [[Prototype]] — creates by copying an example instead of by constructor.

## LLD problems that use it

**In the design:** [[Design a Parking Lot]] (`Vehicle.of` hides which type a gate's input becomes), [[Design a Rate Limiter]] (`Algorithm.create` on the enum, so the registry never names a concrete class), [[Design a Notification System]] (`SenderFactory.forChannel` builds the decorated sender), [[Design Snake and Ladder]] (`BoardFactory.standard()` and `random(...)` own the board's validity rules), [[Design Chess]] (`PieceFactory.create(symbol, colour)` for the opening position and for promotion).

**Deliberately left out:** [[Design Splitwise]] (split strategies are chosen by an enum in the request), [[Design a Hotel Booking System]] (room types are an enum), [[Design an Elevator System]] and [[Design a Cab Booking System]] (plain constructors).

## Interview script

"The gate gets a string; the lot needs a typed vehicle. `Vehicle.of(plate, kind)` is the one place that parses and validates it — a static factory. Channels are created by a registry factory keyed by kind, so adding WhatsApp is a new class and one `register` line; the notification service never calls `new`. I am not using the subclass form of Factory Method: nothing varies in the creator." When asked "isn't this just a switch?": "yes, one switch, in one place, instead of one per caller — that is the point."

## Spot the misuse

```java
// snippet — three problems
class VehicleFactory {
    static Vehicle create(String kind, String plate) {
        if (kind.equals("car")) return new Car(plate);
        if (kind.equals("truck")) return new Truck(plate);
        return null;                                                   // 1: unknown kind becomes a null that explodes later
    }
}
class ParkingLot {
    Ticket park(String kind, String plate) {
        Vehicle v = VehicleFactory.create(kind, plate);
        if (v instanceof Car) { /* ... */ } else if (v instanceof Truck) { /* ... */ }   // 2: the caller switches on the concrete type anyway
    }
}
abstract class Car extends Vehicle { }                                      // 3: subclasses with no behaviour, only to be created by a factory
```

> [!example]- The fix
> Throw on unknown kinds; put the varying behaviour on the product (`type.fitsIn(spot)`) so callers never check its class; collapse behaviour-free subclasses into a record with an enum.

## Related

### Prerequisites
- [[Enums with Behaviour]] — the product is often an enum-typed record

### Builds on this
- [[Abstract Factory]], [[Builder]], [[Singleton]], [[Prototype]] — the creational neighbours
- [[Strategy]] and [[State]] — what factories create

### Problems that use it
- [[Design a Parking Lot]] · [[Design a Notification System]] · [[Design Chess]] · [[Design Snake and Ladder]]

## Personal understanding

> [!question] Explain it without the note
> Write the registry factory from memory, then explain in one sentence the difference between it and the GoF subclass form, and when you would use each.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can draw the structure for the static/registry form
- [ ] I can name when NOT to use it (one concrete class)
- [ ] I can write a registry factory with validation in five minutes
- [ ] I can tell it from Abstract Factory and Builder to a colleague

## Open questions
- [ ] For a closed set of kinds, is an enum with a `create()` method a better factory than a string registry? What do you lose?
- [ ] How does a factory get the dependencies the products need (credentials, clocks) without becoming a service locator?
