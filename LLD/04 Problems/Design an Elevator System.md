---
title: Design an Elevator System
type: problem
category: Scheduling & Concurrency
tier: core
week: 5
patterns: [Strategy, State, Observer]
tags: [problem, lld, scheduling-concurrency]
aliases: [Elevator LLD, Lift system design, Elevator scheduling]
summary: "Multiple elevators serving hall calls (floor + direction) and car calls (destination buttons): each Elevator is a State machine (idle, moving up, moving down, doors open) that keeps its stops in two sorted sets and serves them SCAN/LOOK style, a Dispatcher assigns hall calls through a pluggable AssignmentStrategy (nearest car moving the same way, else nearest idle), and ElevatorEvents drive displays and the dispatcher's view — the trick is the multi-elevator assignment and the honesty that a tick-based simulation is what you can code in 45 minutes."
related: ["[[State]]", "[[Strategy]]", "[[Observer]]", "[[Mediator]]", "[[Synchronizers — Latch, Barrier, Semaphore, Phaser]]", "[[Deadlock, Livelock & Starvation]]", "[[Design a Parking Lot]]", "[[Design a Job Scheduler]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design an Elevator System

> [!abstract] In one sentence
> Each `Elevator` holds its current floor, direction and two `TreeSet`s of requested stops (above and below), serves the nearest stop in its direction of travel and reverses only when nothing remains ahead (LOOK), and exposes a `step()` the simulation ticks; the `Dispatcher` receives hall calls, asks an `AssignmentStrategy` which car should take each one, and listens to car events to keep its picture current — three patterns, one scheduling algorithm, and a concurrency story about what the dispatcher must not do while holding a car's lock.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Car A is at floor 3 moving up with stops at 7 and 9; a hall call arrives at floor 5 going down. Should A take it? What about a call at 5 going *up*? State the rule in one sentence before reading the strategy.

## Requirements

**Functional**

1. A building with `F` floors and `N` elevators; hall buttons per floor (up/down), car buttons per elevator (destination floors).
2. A hall call is assigned to one elevator; a car call is served by that elevator; both are served in an order that avoids reversing unnecessarily (SCAN/LOOK).
3. Elevators report position, direction and door state; displays show them.
4. An elevator can be taken out of service (maintenance) and its pending hall calls reassigned.
5. Capacity (weight/people) blocks new boarding; emergency stop.
6. The assignment policy is replaceable (nearest, least loaded, zoned).

**Non-functional**: assignment in O(N) per call; no hall call is ever lost; the system runs as a tick-based simulation (one `step()` per time unit) so it is testable without threads; real hardware would call the same `step()` from a timer.

**Out of scope, say it out loud**: physics (acceleration), door sensors beyond a state, firmware, group control optimisation (ETA prediction) beyond a strategy seam.

## Clarifying questions

| Ask | Assume |
|---|---|
| Hall calls carry direction? | Yes (up/down buttons); destination dispatch (type the floor at the hall) is an extension. |
| Can a car serve a hall call in the opposite direction while passing? | No — it serves it when it comes back; LOOK semantics. |
| Simulation or real-time? | Tick-based `step()`; threads only for the hardware adapter. |
| Capacity model? | A count with a max; boarding beyond it is refused. |
| Out-of-service cars? | Reassign their pending hall calls; car calls are lost (passengers exit). |
| What does the dispatcher know? | Each car's floor, direction, stop count, state — from events or direct query. |

## Entities & relationships

Nouns: *building, floor, elevator (car), hall call, car call, direction, stop, door, display, dispatcher, assignment policy, capacity*. Verbs: *call, assign, move, stop, open/close, board, reassign*.

`HallCall(floor, direction)` and `CarCall(floor)` are values. `Elevator` is an entity with `floor`, `direction`, `state` and two sorted stop sets. `Dispatcher` holds the elevators, receives hall calls, uses `AssignmentStrategy` (interface over the list of cars and a call), and subscribes to `ElevatorEvent`s. `Display` is an observer. `Building` is configuration (floors, cars).

## Class diagram

```mermaid
classDiagram
    class Dispatcher {
        -elevators: List~Elevator~
        -strategy: AssignmentStrategy
        -pending: Deque~HallCall~
        +hallCall(floor, direction)
        +step()
    }
    class AssignmentStrategy {
        <<interface>>
        +choose(elevators, call) Optional~Elevator~
    }
    class NearestInDirection
    class Elevator {
        -id: String
        -floor: int
        -direction: Direction
        -state: ElevatorState
        -up: TreeSet~Integer~
        -down: TreeSet~Integer~
        +addStop(floor)
        +step()
        +cost(call) int
    }
    class ElevatorState {
        <<enumeration>>
        IDLE
        MOVING
        DOORS_OPEN
        OUT_OF_SERVICE
    }
    class HallCall {
        <<record>>
        +floor: int
        +direction: Direction
    }
    class Display
    AssignmentStrategy <|.. NearestInDirection
    Dispatcher "1" o-- "*" Elevator
    Dispatcher ..> AssignmentStrategy
    Dispatcher ..> HallCall
    Elevator --> ElevatorState
    Elevator ..> Display : events
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design an Elevator System — Class diagram.excalidraw]]
> [[Design an Elevator System — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] for **assignment** — the smell is `if/else` over cars inside the dispatcher that changes every time ops tunes it; `NearestInDirection` today, `LeastLoaded` or `Zoned` tomorrow.
- [[State]] for the **car** — idle/moving/doors open/out of service decide what `step()` and `addStop()` do; an enum with guarded transitions suffices because the states carry no data of their own beyond the car's fields.
- [[Observer]] for **events** — displays, the dispatcher's view and logs subscribe to `Arrived`, `DoorsOpened`, `OutOfService`; cars never know about displays.
- [[Mediator]] (named if asked) — the dispatcher is the mediator between cars and calls; cars never talk to each other.
- Not used: Command for calls (values in sets are enough), Singleton for the dispatcher, Factory for cars.

## Key flows

```mermaid
sequenceDiagram
    participant H as Hall button (5, UP)
    participant D as Dispatcher
    participant S as AssignmentStrategy
    participant A as Elevator A (3, UP, stops 7,9)
    participant B as Elevator B (8, DOWN, stops 2)
    H->>D: hallCall(5, UP)
    D->>S: choose([A, B], call)
    S->>A: cost(call) = 2 (same direction, ahead)
    S->>B: cost(call) = 3 + 3 + 3 = 9 (finish down, come back)
    S-->>D: A
    D->>A: addStop(5)
    loop each tick
        D->>A: step()
        A-->>D: Arrived(5), DoorsOpened
    end
```

## API

```java
// snippet
interface ElevatorSystem {
    void hallCall(int floor, Direction direction);     // from a floor button
    void carCall(String elevatorId, int floor);         // from inside a car
    void step();                                        // advance the simulation one tick
    List<ElevatorStatus> status();                      // floor, direction, state per car
    void outOfService(String elevatorId);               // reassigns pending hall calls
    void subscribe(Consumer<ElevatorEvent> listener);
}
```

## Concurrency

In the simulation, `step()` is driven by one thread, so the model is single-threaded by construction — say so, then address the real system: hall buttons and car buttons arrive from many threads, so `addStop` is `synchronized` on the car (the stop sets are the shared state) and the dispatcher's pending queue is a `ConcurrentLinkedDeque`. The deadlock to avoid: the dispatcher calling a car while holding its own lock and the car calling back the dispatcher (`arrived`) while holding the car's lock — publish events *after* releasing the car's lock, and never hold the dispatcher lock while calling a car ([[Deadlock, Livelock & Starvation]]). The assignment reads car states that may be slightly stale; that is acceptable — a wrong assignment costs seconds, not correctness. Say: immutable (`HallCall`, events), atomic (nothing cross-car), locked (each car's stop sets; the dispatcher's own queue).

## Java implementation

```java
import java.util.*;
import java.util.function.*;

enum Direction { UP, DOWN, NONE }
enum ElevatorState { IDLE, MOVING, DOORS_OPEN, OUT_OF_SERVICE }
record HallCall(int floor, Direction direction) {}
record ElevatorEvent(String elevator, int floor, String kind) {}

final class Elevator {
    final String id;
    private int floor; private Direction direction = Direction.NONE; private ElevatorState state = ElevatorState.IDLE;
    private final TreeSet<Integer> up = new TreeSet<>(), down = new TreeSet<>(Comparator.reverseOrder());   // stops above (ascending) and below (descending)
    private final List<Consumer<ElevatorEvent>> listeners = new ArrayList<>();
    Elevator(String id, int floor) { this.id = id; this.floor = floor; }

    synchronized void addStop(int target) {
        if (state == ElevatorState.OUT_OF_SERVICE) throw new IllegalStateException(id + " out of service");
        if (target == floor) { open(); return; }
        if (target > floor) up.add(target); else down.add(target);
        if (direction == Direction.NONE) direction = target > floor ? Direction.UP : Direction.DOWN;   // idle car: head toward the request
    }

    int cost(HallCall c) {                                                   // LOOK estimate: floors to travel before serving this call
        if (state == ElevatorState.OUT_OF_SERVICE) return Integer.MAX_VALUE;
        int d = c.floor() - floor;
        boolean ahead = (direction == Direction.UP && d > 0 && c.direction() == Direction.UP) || (direction == Direction.DOWN && d < 0 && c.direction() == Direction.DOWN);
        if (direction == Direction.NONE || ahead) return Math.abs(d);
        int farthest = direction == Direction.UP ? (up.isEmpty() ? floor : up.last()) : (down.isEmpty() ? floor : down.last());
        return Math.abs(farthest - floor) + Math.abs(farthest - c.floor());  // finish the sweep, then come back
    }

    synchronized void step() {                                               // one tick: move one floor or handle doors
        ElevatorEvent event = null;
        switch (state) {
            case DOORS_OPEN -> { state = up.isEmpty() && down.isEmpty() ? ElevatorState.IDLE : ElevatorState.MOVING; if (state == ElevatorState.IDLE) direction = Direction.NONE; }
            case IDLE, MOVING -> {
                if (direction == Direction.UP && up.isEmpty()) direction = down.isEmpty() ? Direction.NONE : Direction.DOWN;   // LOOK: reverse only when nothing ahead
                if (direction == Direction.DOWN && down.isEmpty()) direction = up.isEmpty() ? Direction.NONE : Direction.UP;
                if (direction == Direction.NONE) { state = ElevatorState.IDLE; break; }
                state = ElevatorState.MOVING;
                floor += direction == Direction.UP ? 1 : -1;
                TreeSet<Integer> ahead = direction == Direction.UP ? up : down;
                if (!ahead.isEmpty() && ahead.first() == floor) { ahead.pollFirst(); event = open(); }
            }
            case OUT_OF_SERVICE -> {}
        }
        if (event != null) for (Consumer<ElevatorEvent> l : List.copyOf(listeners)) l.accept(event);   // published after the lock would be released in a real system
    }
    private ElevatorEvent open() { state = ElevatorState.DOORS_OPEN; return new ElevatorEvent(id, floor, "arrived"); }
    synchronized void outOfService() { state = ElevatorState.OUT_OF_SERVICE; up.clear(); down.clear(); direction = Direction.NONE; }
    void subscribe(Consumer<ElevatorEvent> l) { listeners.add(l); }
    synchronized int floor() { return floor; }
    synchronized Direction direction() { return direction; }
    synchronized ElevatorState state() { return state; }
}

interface AssignmentStrategy { Optional<Elevator> choose(List<Elevator> cars, HallCall call); }

final class NearestInDirection implements AssignmentStrategy {
    @Override public Optional<Elevator> choose(List<Elevator> cars, HallCall call) {
        return cars.stream().filter(e -> e.state() != ElevatorState.OUT_OF_SERVICE).min(Comparator.comparingInt(e -> e.cost(call)));
    }
}

final class Dispatcher {
    private final List<Elevator> cars; private final AssignmentStrategy strategy;
    private final Map<HallCall, Elevator> assigned = new HashMap<>();
    final List<String> log = new ArrayList<>();
    Dispatcher(List<Elevator> cars, AssignmentStrategy strategy) {
        this.cars = List.copyOf(cars); this.strategy = strategy;
        for (Elevator e : cars) e.subscribe(ev -> log.add(ev.elevator() + " " + ev.kind() + " at " + ev.floor()));
    }
    void hallCall(int floor, Direction dir) {
        HallCall call = new HallCall(floor, dir);
        Elevator chosen = strategy.choose(cars, call).orElseThrow(() -> new IllegalStateException("no elevator in service"));
        chosen.addStop(floor); assigned.put(call, chosen);                    // no dispatcher lock held while calling the car
        log.add("call " + floor + " " + dir + " -> " + chosen.id);
    }
    void carCall(String id, int floor) { cars.stream().filter(e -> e.id.equals(id)).findFirst().orElseThrow().addStop(floor); }
    void outOfService(String id) {
        Elevator dead = cars.stream().filter(e -> e.id.equals(id)).findFirst().orElseThrow();
        dead.outOfService();
        List<HallCall> redo = new ArrayList<>(); assigned.forEach((c, e) -> { if (e == dead) redo.add(c); });
        for (HallCall c : redo) { assigned.remove(c); hallCall(c.floor(), c.direction()); }   // never lose a hall call
    }
    void step() { for (Elevator e : cars) e.step(); }
}

class Demo {
    static void run() {
        Elevator a = new Elevator("A", 3), b = new Elevator("B", 8);
        Dispatcher d = new Dispatcher(List.of(a, b), new NearestInDirection());
        d.carCall("A", 7); d.carCall("A", 9); d.carCall("B", 2);           // A heading up, B heading down
        d.hallCall(5, Direction.UP);                                          // A: cost 2; B: 6 + 3 = 9 -> A
        d.hallCall(6, Direction.DOWN);                                        // A must finish its sweep to 9 and come back: 6 + 3 = 9; B: cost 2 -> B
        for (int i = 0; i < 12; i++) d.step();
        System.out.println(d.log);
    }
}
```

## Extensions & follow-ups

- **Destination dispatch** (type the floor at the hall): `HallCall` gains a destination; assignment can group passengers by destination — the strategy changes, the car does not.
- **Capacity**: a `load` counter per car; `addStop` from inside is always accepted, hall assignment skips full cars moving past.
- **Zoning / express cars**: a strategy that restricts cars to floor ranges; the car model is unchanged.
- **Real-time**: a `ScheduledExecutorService` calling `step()` every 100 ms; hardware adapters publish `ElevatorEvent`s from sensor callbacks.
- **Priority** (fire service, VIP): a state that overrides the stop sets.

> [!question] What changes if…
> …the building has 60 floors and 8 cars? (Assignment is still O(N); the cost function matters more — add ETA with door times; consider zoning in the strategy; the car model is identical.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Two `TreeSet`s (up, down) per car | LOOK in a few lines; O(log n) stop insertion | a sweep that ignores hall-call direction subtleties (a down call picked up while moving up) |
| Tick-based `step()` | deterministic tests, no threads in the model | real timing comes from an adapter; "doors open for 3 ticks" is a counter |
| Cost-based assignment | one strategy covers nearest/same-direction | estimates are approximate; stale state is tolerated |
| Enum states, not State classes | small | behaviour-rich states (emergency, fire mode) would push toward classes |

## Red flags to avoid

> [!warning] What loses points here
> - A single elevator with no dispatcher when the problem said "elevator *system*".
> - Serving stops FIFO (ping-pong between floors) instead of SCAN/LOOK.
> - Threads per elevator with sleeps in the core model — untestable, and the round's clock runs out.
> - The dispatcher mutating cars' fields directly instead of calling `addStop`.
> - Hall calls lost when a car goes out of service.

## Interview script

- **Minute 0–4**: "F floors, N cars; hall calls with direction, car calls; serve in sweep order; assignment policy replaceable; out-of-service reassigns; simulation via `step()`; physics out of scope."
- **Minute 5–14**: nouns; `Elevator` as a state machine with two sorted stop sets; `Dispatcher` with an `AssignmentStrategy`; events to displays; justify Strategy (ops tunes assignment), State (what step/addStop do per state), Observer.
- **Minute 15–19**: the API; ask about destination dispatch and capacity.
- **Minute 20–24**: concurrency — "single-threaded simulation; in the real system cars lock their stop sets, the dispatcher never holds its lock while calling a car, events after unlock."
- **Minute 25–40**: code `addStop`, `cost`, `step` with LOOK reversal; narrate the two sets.
- **Minute 41–45**: destination dispatch, capacity, zoning, 60-floor scale.

## Related

### Patterns
- [[Strategy]] — assignment · [[State]] — car states · [[Observer]] — events · [[Mediator]] — the dispatcher's role

### Concurrency
- [[Deadlock, Livelock & Starvation]] — the dispatcher/car cycle · [[Synchronizers — Latch, Barrier, Semaphore, Phaser]] — barrier-based simulation rounds

### Similar problems
- [[Design a Parking Lot]] — allocation across units
- [[Design a Job Scheduler]] — scheduling with priorities and timers
- [[Design a Cab Booking System]] — matching requests to moving resources

### Framework
- [[45-Minute LLD Framework]] · [[Clarifying Questions Bank]] — the scheduling family

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `Elevator.step` with LOOK reversal from memory, then explain the cost function for a car moving away from the call.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Should a car moving up pick up a *down* hall call on a floor it passes? What does LOOK say, and what do real elevators do?
- [ ] How would you test that no hall call is ever lost under random out-of-service events?
