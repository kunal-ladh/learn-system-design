---
title: Class Diagram Cheat Sheet
type: framework
category: Framework
tags: [framework, lld, uml, mermaid]
aliases: [UML cheat sheet, Class diagram notation, Mermaid classDiagram card]
summary: "The UML you need on a whiteboard and nothing more — class boxes with visibility, the six arrows (inheritance, realisation, composition, aggregation, association, dependency) and when each is right, multiplicities, how to draw a twelve-box diagram in eight minutes (interfaces on top, arrows pointing at abstractions, no getters) — plus the Mermaid classDiagram syntax card used throughout this vault."
related: ["[[UML & Mermaid Class Diagrams]]", "[[45-Minute LLD Framework]]", "[[Object Modelling from Requirements]]", "[[Composition over Inheritance]]", "[[Interfaces vs Abstract Classes]]", "[[Design a Parking Lot]]"]
created: 2026-11-10
updated: 2026-11-10
---

# Class Diagram Cheat Sheet

> [!abstract] In one sentence
> A whiteboard class diagram has one job — show the seams — so it needs only boxes with a few typed members, six kinds of arrow drawn with the right head, multiplicities where they decide a collection, and a layout where abstractions sit on top and arrows point up at them; everything else (getters, constructors, every field) is noise that costs minutes.

**Map:** [[Framework MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `ParkingFloor` has a list of `ParkingSpot`s; a `Ticket` refers to a `ParkingSpot`; `ParkingLot` uses a `SpotAllocationStrategy`. Which arrow head goes on each of the three lines, and which one would change if spots could exist without a floor?

## The box

```
┌──────────────────────────────┐
│ «interface» FeeStrategy      │   stereotype on the first line; italics or «abstract» for abstract classes
├──────────────────────────────┤
│ - rate: Money                │   visibility: + public  - private  # protected  ~ package
│ - clock: Clock               │   only the fields that explain the design; never getters/setters
├──────────────────────────────┤
│ + fee(ticket, exitAt): Money │   name(params): return; underline static; italics abstract
└──────────────────────────────┘
```

On a whiteboard: name on top, two or three fields, two or three methods, a `<<I>>` marker for interfaces. Skip the compartments entirely for value objects and enums (`Vehicle(plate, type)`, `VehicleType {MOTORCYCLE, COMPACT, LARGE}`).

## The six arrows

| Relationship | Line and head | Read as | Use when | Mermaid |
|---|---|---|---|---|
| Inheritance | solid line, hollow triangle at the parent | "is-a" | a true subtype with substitutable behaviour (rare; see [[Composition over Inheritance]]) | `Parent <\|-- Child` |
| Realisation | dashed line, hollow triangle at the interface | "implements" | every strategy/state/observer implementation | `Interface <\|.. Impl` |
| Composition | solid line, filled diamond at the owner | "owns; dies with" | floor → spots, order → line items, lot → floors | `Owner *-- Part` |
| Aggregation | solid line, hollow diamond at the owner | "has, but shares" | team → players, playlist → songs; the part outlives the whole | `Whole o-- Part` |
| Association | solid line, open arrow | "knows / refers to" | ticket → spot, booking → user | `A --> B` |
| Dependency | dashed line, open arrow | "uses transiently" | a parameter or local: `ParkingLot ..> PaymentStrategy` | `A ..> B` |

Multiplicity sits at the ends: `"1" --> "*"`, `"1" --> "0..1"`. Write it only where it decides a field type (`List<ParkingSpot>` vs `ParkingSpot`). Label an association with the role or verb when the names alone are ambiguous (`Booking --> Seat : holds`).

## Which arrow — the decision in three questions

1. Does the part make sense without the whole? No → composition (filled diamond). Yes → aggregation or association.
2. Does one side keep a field referencing the other? Yes → association/aggregation (solid). No, it only receives it as a parameter → dependency (dashed).
3. Is it a type relationship? Interface → realisation (dashed triangle). Class → inheritance (solid triangle), and ask yourself whether composition would do.

## Drawing it in eight minutes

1. Write the interfaces first, across the top: `SpotAllocationStrategy`, `FeeStrategy`, `PaymentStrategy`.
2. Put the aggregate root in the middle: `ParkingLot`. Hang its composition below it: `ParkingFloor *-- ParkingSpot`.
3. Add value objects and enums as single boxes on the side: `Vehicle`, `Ticket`, `VehicleType`, `SpotSize`.
4. Draw realisations up from concrete strategies to their interfaces; draw dependencies from the root to the interfaces (never to the implementations).
5. Add multiplicities only on the two or three lines where they matter.
6. Say the pattern sentence for every interface as you draw it; the interviewer should hear a justification per `<<I>>`.
7. Stop at twelve boxes. If you have more, something is a field, not a class.

## The reference diagram

```mermaid
classDiagram
    direction TB
    class SpotAllocationStrategy {
        <<interface>>
        +allocate(floors, vehicle) Optional~ParkingSpot~
    }
    class FeeStrategy {
        <<interface>>
        +fee(ticket, exitAt) long
    }
    class ParkingLot {
        -floors: List~ParkingFloor~
        -active: Map~String, Ticket~
        +park(vehicle) Ticket
        +unpark(ticketId, payment) long
    }
    class ParkingFloor {
        -level: int
        +tryAcquire(size, vehicle) Optional~ParkingSpot~
    }
    class ParkingSpot {
        -size: SpotSize
        -occupant: AtomicReference~Vehicle~
        +tryOccupy(vehicle) boolean
        +release()
    }
    class Ticket {
        <<record>>
        +id: String
        +spot: ParkingSpot
        +entryAt: Instant
    }
    class Vehicle {
        <<record>>
        +plate: String
        +type: VehicleType
    }
    class NearestFitting {
    }
    class HourlyFee {
    }
    SpotAllocationStrategy <|.. NearestFitting
    FeeStrategy <|.. HourlyFee
    ParkingLot ..> SpotAllocationStrategy : uses
    ParkingLot ..> FeeStrategy : uses
    ParkingLot "1" *-- "1..*" ParkingFloor
    ParkingFloor "1" *-- "*" ParkingSpot
    Ticket --> ParkingSpot : refers to
    Ticket --> Vehicle
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Class Diagram Cheat Sheet — The reference diagram.excalidraw]]
> [[Class Diagram Cheat Sheet — The reference diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Read it top-down: two seams, one root, one composition chain, two values. That is the whole design, and it fits on a whiteboard in under eight minutes once rehearsed.

## Mermaid classDiagram syntax card

| You want | Write |
|---|---|
| Start, direction | `classDiagram` then `direction TB` (or `LR`) |
| A class with members | `class Foo {` … `}` with lines `+method(a, b) ReturnType` and `-field: Type` |
| Interface / abstract / enum / record | first member line `<<interface>>`, `<<abstract>>`, `<<enumeration>>`, `<<record>>` |
| Generics | `List~ParkingSpot~` (tildes instead of angle brackets) |
| Inheritance / realisation | `Parent <\|-- Child` / `Interface <\|.. Impl` |
| Composition / aggregation | `Whole *-- Part` / `Whole o-- Part` |
| Association / dependency | `A --> B` / `A ..> B` |
| Label and multiplicity | `A "1" --> "*" B : label` |
| Notes | `note for Foo "text"` |

Keep labels free of `[`, `]`, `{`, `}` and quotes inside quotes; Obsidian renders `classDiagram` natively, and the Excalidraw builder of this vault leaves class diagrams as Mermaid (it converts flowcharts and state diagrams).

## Smells visible in a diagram

A box with twenty methods (God class); a box named `Manager`, `Handler`, `Helper`, `Util`; inheritance arrows between things that differ only by a field; no interfaces at all; interfaces with one implementation and no second one in sight (speculative); arrows from the root to concrete classes (no seam); a cycle of associations (two classes that each own the other). Each has a fix in [[Red Flags & Golden Phrases]] or the foundations notes.

## Related
- [[UML & Mermaid Class Diagrams]] — the longer treatment with sequence and state diagrams
- [[45-Minute LLD Framework]] — step 3 is where this is spent
- [[Object Modelling from Requirements]] — how the boxes are found before they are drawn
- [[Composition over Inheritance]] and [[Interfaces vs Abstract Classes]] — the arrow choices behind the diagram
- [[Design a Parking Lot]] — the full version of the reference diagram
