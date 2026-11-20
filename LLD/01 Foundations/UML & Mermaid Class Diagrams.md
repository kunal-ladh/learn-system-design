---
title: UML & Mermaid Class Diagrams
type: concept
category: Foundations
tags: [concept, foundations, uml, mermaid]
aliases: [UML for interviews, Class diagrams, Sequence diagrams, State diagrams, Mermaid syntax]
summary: "The three UML diagrams an LLD round uses — the class diagram for structure and seams, the sequence diagram for one flow across objects, the state diagram for an entity's lifecycle — what each must show and must omit, the notation that interviewers actually read, how to draw each in minutes on a whiteboard, and the Mermaid syntax (classDiagram, sequenceDiagram, stateDiagram-v2) this vault uses so the same diagrams live in your notes."
related: ["[[Class Diagram Cheat Sheet]]", "[[Object Modelling from Requirements]]", "[[State]]", "[[45-Minute LLD Framework]]", "[[Design a Vending Machine]]", "[[Design BookMyShow]]"]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# UML & Mermaid Class Diagrams

> [!abstract] In one sentence
> Three diagrams cover every LLD conversation — the class diagram answers "what are the parts and where are the seams", the sequence diagram answers "who calls whom for this one flow", the state diagram answers "what can this entity become" — and each is worth drawing only at the level of detail that changes a decision, which on a whiteboard means boxes with a few members, one flow with six to ten messages, and states with guarded transitions.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> For a vending machine, which of the three diagrams would you draw first, and which one would you skip entirely if you had only ten minutes? Decide, then see whether the "when to draw which" table agrees.

## Definition

| Diagram | Shows | Draw when | Keep to |
|---|---|---|---|
| Class | types, members, relationships, interfaces | always, at minute 6–14 | ≤ 12 boxes, 2–3 members each, six arrow kinds ([[Class Diagram Cheat Sheet]]) |
| Sequence | the objects and messages of one flow in time | for the main flow and the race (book a seat, park a car) | ≤ 10 messages, lifelines = the classes on the class diagram |
| State | the lifecycle of one entity with transitions and guards | when an entity has ≥ 4 states or illegal transitions matter ([[State]]) | states as nouns/adjectives, transitions as events, guards in brackets |

Not drawn in interviews: use-case, activity, component and deployment diagrams. If the interviewer asks "how does a booking move through the system", the sequence diagram is the answer; "what can a booking become", the state diagram.

## Problem solved

A diagram exists to make a decision visible to two people at once. The class diagram shows the interviewer the seams before you code them; the sequence diagram exposes the race (two gates, one spot) at the exact message where it happens; the state diagram forces the question "what happens if `pay` arrives in `CANCELLED`" that prose hides. Candidates who skip them either describe the design in words (unverifiable) or code it (too late to change).

## How it works

### Class diagram — structure

Boxes with the name, the fields that matter, the methods that are the API; interfaces marked; arrows by meaning (inheritance, realisation, composition, aggregation, association, dependency); multiplicities only where they decide a collection. Layout: abstractions at the top, concretes below, arrows pointing up, the aggregate root in the middle. The reference layout and the six arrows are in the [[Class Diagram Cheat Sheet]]; this note adds the two other diagrams and the Mermaid forms.

### Sequence diagram — one flow

Lifelines are the classes that participate; messages are method calls with the arguments that matter; returns are dashed; `alt`/`opt`/`loop` frames show branches. Draw the main success path first, then the one branch that matters (payment fails, seat taken). The race in a booking shows as two actors sending the same message to the same lifeline:

```mermaid
sequenceDiagram
    participant U1 as User A
    participant U2 as User B
    participant S as BookingService
    participant Seat as Seat A12
    U1->>S: hold(A12)
    U2->>S: hold(A12)
    S->>Seat: tryHold(userA)
    Seat-->>S: true (CAS won)
    S->>Seat: tryHold(userB)
    Seat-->>S: false
    S-->>U1: Held(expires in 5 min)
    S-->>U2: SeatTaken
    Note over S,Seat: the race is the pair of tryHold calls - one CAS decides
```

### State diagram — one entity's lifecycle

States are the values of the entity's `status`; transitions are the events (methods) that move it; guards are the conditions. Every state should have an answer for every event, even if the answer is "ignored" or "error". A diagram with a state that nothing leaves (except terminal ones) or an event with no source state is a bug found before coding:

```mermaid
stateDiagram-v2
    [*] --> Idle
    Idle --> HasMoney : insertCoin
    HasMoney --> HasMoney : insertCoin
    HasMoney --> Idle : cancel / refund
    HasMoney --> Dispensing : select [enough money and in stock]
    HasMoney --> HasMoney : select [not enough]
    Dispensing --> Idle : dispensed / change returned
    Idle --> OutOfService : fault
    OutOfService --> Idle : serviced
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[UML & Mermaid Class Diagrams — State diagram — one entity's lifecycle.excalidraw]]
> [[UML & Mermaid Class Diagrams — State diagram — one entity's lifecycle.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).





### Reading them together

The state diagram's events are methods on the class diagram's entity; the sequence diagram's messages are those methods called by the service. When the three disagree — a transition with no method, a message to a class that is not on the diagram — one of them is wrong, and it is usually the class diagram that is missing a seam.

## Example in Java

The vending machine's state diagram, as the enum-with-transition-table that is the first implementation of any state diagram (promoted to the State pattern only when states need behaviour of their own):

```java
import java.util.*;

enum MachineState { IDLE, HAS_MONEY, DISPENSING, OUT_OF_SERVICE }
enum Event { INSERT_COIN, SELECT, CANCEL, DISPENSED, FAULT, SERVICED }

final class VendingStateMachine {
    private static final Map<MachineState, Map<Event, MachineState>> TABLE = Map.of(
        MachineState.IDLE, Map.of(Event.INSERT_COIN, MachineState.HAS_MONEY, Event.FAULT, MachineState.OUT_OF_SERVICE),
        MachineState.HAS_MONEY, Map.of(Event.INSERT_COIN, MachineState.HAS_MONEY, Event.CANCEL, MachineState.IDLE, Event.SELECT, MachineState.DISPENSING),
        MachineState.DISPENSING, Map.of(Event.DISPENSED, MachineState.IDLE),
        MachineState.OUT_OF_SERVICE, Map.of(Event.SERVICED, MachineState.IDLE));

    private MachineState state = MachineState.IDLE;

    MachineState fire(Event e) {                                       // the diagram, executable
        MachineState next = TABLE.get(state).get(e);
        if (next == null) throw new IllegalStateException(e + " not allowed in " + state);
        state = next;
        return state;
    }
    MachineState state() { return state; }
}
```

The guard `[enough money and in stock]` is not in the table — it is the point where the enum version stops being enough and `select` needs data (balance, stock), which is when [[State]] objects earn their place.

## Before/after refactor

> [!example] Before: a diagram that explains nothing
> Boxes named `VendingMachine`, `Product`, `Coin`, `Display`, `Button`; every field listed including getters; one fat arrow from `VendingMachine` to everything; no interfaces; no state diagram, so "what if cancel is pressed while dispensing" is discovered while coding.
> After: four states with transitions on a state diagram, a `PaymentStrategy` and an `Inventory` as the two seams on the class diagram, and a sequence diagram for "select → dispense → change" showing where the inventory decrement must be atomic.

## Class diagram

```mermaid
classDiagram
    class VendingMachine {
        -state: MachineState
        -balance: Money
        +insertCoin(Money)
        +select(productId) DispenseResult
        +cancel() Money
    }
    class Inventory {
        +available(productId) boolean
        +take(productId) boolean
    }
    class PaymentStrategy {
        <<interface>>
        +accept(Money) boolean
    }
    class MachineState {
        <<enumeration>>
        IDLE
        HAS_MONEY
        DISPENSING
        OUT_OF_SERVICE
    }
    VendingMachine --> MachineState
    VendingMachine *-- Inventory
    VendingMachine ..> PaymentStrategy : uses
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[UML & Mermaid Class Diagrams — Class diagram.excalidraw]]
> [[UML & Mermaid Class Diagrams — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).







## When to apply / when not

Draw the class diagram every time. Draw a sequence diagram for the flow that contains the concurrency question or the one the interviewer keeps asking about; never for CRUD. Draw a state diagram when an entity has a `status` with illegal transitions; skip it when the lifecycle is two states. Keep every diagram at whiteboard resolution — if you are drawing getters or every parameter, you are coding with a worse tool.

## Smells it fixes

- "Vague class diagrams" from [[Red Flags & Golden Phrases]]: `Manager`, `Data`, arrows without heads.
- Races discovered while coding instead of at the sequence diagram.
- Illegal transitions handled by `if (status.equals("PAID") || ...)` ladders instead of a table or State objects.
- Diagrams and code that disagree because one was drawn after the other.

## Interview script

"I'll draw the class diagram first — interfaces on top, the machine in the middle — then a state diagram because the machine has four states with illegal moves, and finally a sequence for select-and-dispense, which is where two selections could race on the last item. Each diagram should take under five minutes; stop me if you want a different flow."

## Spot the violation

```java
// snippet — the code contradicts the state diagram above: find the two transitions that are wrong
void select(String productId) {
    if (state == MachineState.IDLE) { state = MachineState.DISPENSING; dispense(productId); }     // select from IDLE without money
    if (state == MachineState.DISPENSING) { state = MachineState.HAS_MONEY; }                      // dispensing goes back to HAS_MONEY
}
```

> [!example]- The fix
> Use the transition table: `fire(Event.SELECT)` from `IDLE` throws; `DISPENSING` returns to `IDLE` on `DISPENSED` with change returned. When the code is generated from the table, it cannot contradict the diagram.

## Mermaid syntax card for the two other diagrams

| You want | sequenceDiagram | stateDiagram-v2 |
|---|---|---|
| declare | `participant S as BookingService` | `[*] --> Idle` |
| message / transition | `A->>B: hold(seat)` (sync), `B-->>A: Held` (return), `A-)B: fire-and-forget` | `Idle --> HasMoney : insertCoin` |
| branch | `alt held` … `else taken` … `end`; `opt`, `loop` | guard in the label: `: select [enough]` |
| grouping / note | `Note over A,B: text` | `state Dispensing { [*] --> Vending }` (nested) |
| rules in this vault | ≤ 12 messages, no `;` in text | states are identifiers without spaces; labels after the colon |

## Related

### Prerequisites
- [[Class Diagram Cheat Sheet]] — the arrows and the eight-minute layout
- [[Object Modelling from Requirements]] — where the boxes come from

### Builds on this
- [[State]] — when the state diagram becomes objects
- [[45-Minute LLD Framework]] — minute budgets for drawing

### Problems that use it
- [[Design a Vending Machine]] — the state diagram above, completed
- [[Design BookMyShow]] — the hold/confirm sequence with the race

## Personal understanding

> [!question] Explain it without the note
> Draw all three diagrams for an ATM withdrawal in ten minutes, then check: do the state events exist as methods, and does the sequence show where cash dispensing and balance update could race?

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw a sequence diagram that shows a race
- [ ] I can name when NOT to draw a state diagram
- [ ] I can turn a state diagram into a transition table in Java
- [ ] I can write all three in Mermaid without looking at the card

## Open questions
- [ ] How do you show a TTL (hold expiry) on a state diagram — a timed transition, or a separate sweeper actor on the sequence?
- [ ] When the interviewer wants "the whole system" on one diagram, what do you refuse to draw?
