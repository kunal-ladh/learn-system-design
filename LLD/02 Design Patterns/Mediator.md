---
title: Mediator
type: pattern
category: Behavioral
tier: skip
tags: [pattern, behavioral, skip]
aliases: [Mediator pattern, Hub-and-spoke coordination, Colleague coordination]
summary: "Mediator routes communication between a set of objects (colleagues) through one coordinator so they do not reference each other — a chat room between users, an air-traffic controller between planes, a form controller between widgets, a matching engine between buyers and sellers — turning n² links into n; it differs from Observer (which broadcasts) and Facade (which the subsystem does not call back), and in a backend it usually appears as a service that already exists, so recognise it rather than introduce it."
related: ["[[Design Patterns Overview]]", "[[Observer]]", "[[Facade]]", "[[Cohesion & Coupling]]", "[[Design a Stock Exchange]]", "[[Design a Cab Booking System]]", "[[Design an Elevator System]]"]
priority: low
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Mediator

> [!abstract] In one sentence
> When many objects would otherwise all know each other — every elevator asking every other elevator where it is, every trader messaging every other trader — give them one coordinator they talk to and that talks back, so each colleague knows exactly one thing and the interaction rules live in one class; the matching engine of an exchange and the dispatcher of an elevator bank are mediators you will design without naming them.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Four elevators and a hall-call button on floor 7: with no mediator, how does the button decide which car to summon, and how many references does each car hold? With a dispatcher, who holds the scheduling strategy?

## Intent

Define an object that encapsulates how a set of objects interact; promote loose coupling by keeping objects from referring to each other explicitly.

## Problem it solves (the smell)

Colleagues with references to each other: `elevator.others`, `trader.counterparties`, `widget.siblings`, each implementing part of the coordination logic, so a rule change ("nearest idle car first") touches every colleague and the graph of references grows as n².

## Structure and Java

```mermaid
classDiagram
    class Dispatcher {
        -elevators: List~Elevator~
        -strategy: AssignmentStrategy
        +hallCall(floor, direction)
        +arrived(elevator, floor)
    }
    class Elevator {
        -dispatcher: Dispatcher
        -floor: int
        +goTo(floor)
        +reportArrival()
    }
    class AssignmentStrategy {
        <<interface>>
        +pick(elevators, floor) Elevator
    }
    Dispatcher "1" o-- "*" Elevator : colleagues
    Elevator --> Dispatcher : talks only to
    Dispatcher ..> AssignmentStrategy
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Mediator — Structure and Java.excalidraw]]
> [[Mediator — Structure and Java.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



```java
import java.util.*;

interface AssignmentStrategy { Elevator pick(List<Elevator> elevators, int floor); }

final class Elevator {                                              // a colleague: knows the dispatcher, not the other cars
    final String id; private int floor; private final Dispatcher dispatcher; final List<Integer> trips = new ArrayList<>();
    Elevator(String id, int floor, Dispatcher d) { this.id = id; this.floor = floor; this.dispatcher = d; }
    int floor() { return floor; }
    void goTo(int target) { trips.add(target); floor = target; dispatcher.arrived(this, target); }   // reports back to the mediator
}

final class Dispatcher {                                            // the mediator: all coordination rules here
    private final List<Elevator> elevators = new ArrayList<>();
    private final AssignmentStrategy strategy;
    final List<String> log = new ArrayList<>();
    Dispatcher(AssignmentStrategy strategy) { this.strategy = strategy; }
    Elevator addElevator(String id, int floor) { Elevator e = new Elevator(id, floor, this); elevators.add(e); return e; }
    void hallCall(int floor) { Elevator e = strategy.pick(elevators, floor); log.add("call " + floor + " -> " + e.id); e.goTo(floor); }
    void arrived(Elevator e, int floor) { log.add(e.id + " at " + floor); }
}

class Demo {
    static void run() {
        AssignmentStrategy nearest = (es, floor) -> es.stream().min(Comparator.comparingInt(e -> Math.abs(e.floor() - floor))).orElseThrow();
        Dispatcher d = new Dispatcher(nearest);
        d.addElevator("A", 0); d.addElevator("B", 9);
        d.hallCall(7); d.hallCall(1);
        System.out.println(d.log);                                  // [call 7 -> B, B at 7, call 1 -> A, A at 1]
    }
}
```

## Where you meet it

> [!example] In Spring and the JDK
> `java.util.concurrent.Executor` mediates between task submitters and worker threads; Spring's `DispatcherServlet` mediates between requests and handlers; `ApplicationEventMulticaster` is on the Observer side; a Kafka broker mediates producers and consumers; message brokers in general are mediators between services.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| n links instead of n²; interaction rules in one place | The mediator can become the God class if it absorbs colleague behaviour |
| Colleagues reusable and testable with a fake mediator | One more hop on every interaction |

## Related patterns

- [[Observer]] — broadcast to subscribers, no coordination logic; a mediator often *uses* events internally.
- [[Facade]] — one-way simplification; a mediator's colleagues call it and it calls them back.
- [[Strategy]] — the mediator's scheduling/matching rule is a strategy.

## Interview script

Without the name: "cars do not know each other; a dispatcher holds them, receives hall calls, picks a car through an assignment strategy and receives arrivals — all coordination in one class." For an exchange: "the order book and matching engine mediate between buyers and sellers who never see each other."

## Related

### Builds on this
- [[Observer]], [[Facade]], [[Strategy]]

### Problems that use it
- [[Design an Elevator System]] — the dispatcher (the note names it) · [[Design a Stock Exchange]] and [[Design a Cab Booking System]] — recognisable by shape only: the order book stands between buyers and sellers, the ride service between riders and drivers · [[Design a Pub-Sub System]] — left out: a topic is simpler than a mediator

## Personal understanding

> [!question] Explain it without the note
> Count references with and without a dispatcher for five elevators, then name where the scheduling rule lives.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can tell Mediator from Observer and Facade
- [ ] I can point at the mediator in the elevator and exchange problems

## Open questions
- [ ] When the mediator holds all the rules, how do you stop it becoming the God class the pattern was meant to prevent?
