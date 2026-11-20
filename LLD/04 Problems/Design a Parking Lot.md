---
title: Design a Parking Lot
type: problem
category: State Machines
tier: core
week: 2
patterns: [Strategy, Factory Method, Singleton]
tags: [problem, lld, state-machines]
aliases: [Parking Lot LLD]
summary: "The most-asked LLD problem in India: multi-floor lot, vehicle-to-spot sizing as a Strategy, ticket and fee as value objects, and a spot-allocation path that must not hand the same spot to two cars."
related: ["[[Strategy]]", "[[Factory Method]]", "[[Singleton]]", "[[Thread-Safe Class Design]]", "[[Design a Vending Machine]]", "[[Design an Elevator System]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Design a Parking Lot

> [!abstract] In one sentence
> A `ParkingLot` owns floors of typed spots, allocates a spot through a swappable `SpotAllocationStrategy`, issues an immutable `Ticket` at entry and prices it through a `FeeStrategy` at exit, with the allocate step guarded so that two gates never sell the same spot.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Two entry gates scan two cars at the same millisecond and there is exactly one free compact spot. Where exactly does the race live, and what is the smallest thing you can lock to fix it without serialising the whole lot?

## Requirements

**Functional**

1. The lot has several floors; each floor has spots of sizes `MOTORCYCLE`, `COMPACT`, `LARGE`.
2. Vehicles are motorcycles, cars and trucks; a vehicle may park in its own size or any larger size.
3. On entry the system finds a fitting spot, marks it occupied and prints a ticket (id, spot, entry time).
4. On exit the system computes the fee from the ticket, accepts a payment, frees the spot.
5. If no fitting spot exists, entry is refused with a clear reason.
6. Multiple entry and exit gates operate at the same time.
7. Pricing can change (hourly, slab, weekend) without touching allocation code.

**Non-functional**: allocation must not scan the whole building per car; correctness under concurrent gates beats throughput; "add electric-charging spots" must be an additive change.

**Out of scope, say it out loud**: payment gateway integration (a `PaymentStrategy` returns success/failure), persistence, reservations, barrier hardware, admin UI.

## Clarifying questions

| Ask | Assume |
|---|---|
| Can a smaller vehicle take a larger spot? | Yes; prefer the smallest fitting size, then the lowest floor. |
| Is the fee time-based or flat? | Hourly, rounded up, per vehicle type; must be swappable. |
| How many gates, and are they concurrent? | Several, concurrent — the concurrency question in disguise. |
| Do we need to find a vehicle by plate? | Nice to have: a `plate → ticket` index; mention, do not code. |
| One lot or many per process? | One; a composition-root Singleton is defensible, DI is better. |
| Electric / charging spots? | Not now; model spot attributes so it is additive. |

## Entities & relationships

Nouns: *lot, floor, spot, vehicle, ticket, gate, fee, payment, display board*. Verbs: *park, unpark, allocate, free, charge, pay*.

`ParkingLot` *has* floors; `ParkingFloor` *has* spots; `ParkingSpot` *has* a `SpotSize` and *may hold* one `Vehicle`. `Ticket` *references* spot and vehicle and *records* the entry time. `Vehicle` is a record with a `VehicleType` enum — its only contribution is "which spot sizes fit me", so keep it thin. `SpotAllocationStrategy` and `FeeStrategy` are the two seams that change independently of the lot. The gate is the caller; it does not earn a class unless per-gate state appears.

## Class diagram

```mermaid
classDiagram
    class ParkingLot {
        +park(Vehicle) Ticket
        +unpark(String, PaymentStrategy) long
    }
    class ParkingFloor {
        +tryAcquire(SpotSize, Vehicle) Optional~ParkingSpot~
    }
    class ParkingSpot {
        +SpotSize size
        +tryOccupy(Vehicle) boolean
        +vacate()
    }
    class VehicleType {
        <<enumeration>>
        +fits(SpotSize) boolean
    }
    class Vehicle {
        <<record>>
        +VehicleType type
    }
    class Ticket {
        <<record>>
        +Instant entryAt
    }
    class SpotAllocationStrategy {
        <<interface>>
        +allocate(List~ParkingFloor~, Vehicle) Optional~ParkingSpot~
    }
    class FeeStrategy {
        <<interface>>
        +feePaise(Ticket, Instant) long
    }
    ParkingLot *-- ParkingFloor
    ParkingFloor *-- ParkingSpot
    ParkingSpot o-- Vehicle
    Vehicle --> VehicleType
    Ticket --> ParkingSpot
    ParkingLot --> SpotAllocationStrategy
    ParkingLot --> FeeStrategy
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Parking Lot — Class diagram.excalidraw]]
> [[Design a Parking Lot — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] for **spot allocation** — the smell is a growing `if (vehicle.type() == TRUCK)` ladder inside `park`. `NearestFittingStrategy` today, `SameFloorAsEntranceStrategy` tomorrow, the lot never changes.
- [[Strategy]] again for **fees** — pricing is the most frequent change request in this domain, so it gets its own seam.
- [[Factory Method]] for **vehicles** — `Vehicle.of(plate, "CAR")` hides which enum constant a gate's input string becomes.
- [[Singleton]] for the **lot** — one physical lot per process. Say "I would rather inject one instance than call a static `getInstance()`, but if you want a Singleton this is the one defensible place."
- Deliberately not used: [[Observer]] for the display board (fine extension, YAGNI at minute 10) and [[State]] on the spot (`FREE`/`OCCUPIED` is a CAS-guarded reference, not two classes).

## Key flows

```mermaid
sequenceDiagram
    participant G as EntryGate
    participant L as ParkingLot
    participant S as SpotAllocationStrategy
    participant F as ParkingFloor
    participant P as ParkingSpot
    G->>L: park(vehicle)
    L->>S: allocate(floors, vehicle)
    S->>F: tryAcquire(size, vehicle)
    F->>P: tryOccupy(vehicle)
    P-->>F: true (CAS won)
    F-->>S: Optional[spot]
    S-->>L: Optional[spot]
    L-->>G: Ticket(id, spot, entryAt)
```

At exit the order matters: `activeTickets.remove(ticketId)` **before** charging, so a double scan of one ticket fails at the map instead of charging twice; on payment failure put the ticket back.

## API

```java
// snippet
interface ParkingService {
    Ticket park(Vehicle vehicle);                              // throws LotFullException
    long unpark(String ticketId, PaymentStrategy payment);     // returns fee; throws UnknownTicketException
    Optional<Ticket> findByPlate(String plate);                // optional index, mention only
}
```

## Concurrency

The race is **spot acquisition**: two gates both read "spot 2-14 is free" and both occupy it. Make *occupy* an atomic test-and-set on the spot itself — `AtomicReference<Vehicle>.compareAndSet(null, v)` ([[Atomics & CAS]]). A gate may still read a stale "free", but only one CAS wins and the loser moves to the next candidate: optimistic allocation with no global lock.

Nothing in the core path needs a lock. `ticketId → Ticket` is a `ConcurrentHashMap` ([[ConcurrentHashMap Internals]]) and `remove` at exit is the atomic "this ticket is being settled" step. Say the three sentences from [[Concurrency in LLD Interviews]]: immutable (`Vehicle`, `Ticket`), atomic (`tryOccupy`, ticket removal), locked (nothing global). Name the pessimistic alternative — `synchronized` on the floor — and reject it because it serialises every gate on that floor ([[Thread-Safe Class Design]]).

## Java implementation

```java
import java.time.Duration;
import java.time.Instant;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.atomic.AtomicReference;

enum SpotSize { MOTORCYCLE, COMPACT, LARGE }

enum VehicleType {
    MOTORCYCLE(SpotSize.MOTORCYCLE), CAR(SpotSize.COMPACT), TRUCK(SpotSize.LARGE);
    private final SpotSize minimum;
    VehicleType(SpotSize minimum) { this.minimum = minimum; }
    boolean fits(SpotSize size) { return size.ordinal() >= minimum.ordinal(); }  // enum order is size order
}

record Vehicle(String plate, VehicleType type) {
    static Vehicle of(String plate, String type) {            // factory method hides the enum
        return new Vehicle(plate, VehicleType.valueOf(type.toUpperCase()));
    }
}

final class ParkingSpot {
    final String id;
    final SpotSize size;
    private final AtomicReference<Vehicle> occupant = new AtomicReference<>();
    ParkingSpot(String id, SpotSize size) { this.id = id; this.size = size; }
    boolean tryOccupy(Vehicle v) { return occupant.compareAndSet(null, v); }   // the only race, settled by CAS
    void vacate() { occupant.set(null); }
    boolean isFree() { return occupant.get() == null; }
}

final class ParkingFloor {
    private final Map<SpotSize, List<ParkingSpot>> bySize = new EnumMap<>(SpotSize.class);
    ParkingFloor(List<ParkingSpot> spots) {
        for (ParkingSpot s : spots) bySize.computeIfAbsent(s.size, k -> new ArrayList<>()).add(s);
    }
    Optional<ParkingSpot> tryAcquire(SpotSize size, Vehicle v) {
        for (ParkingSpot s : bySize.getOrDefault(size, List.of()))
            if (s.isFree() && s.tryOccupy(v)) return Optional.of(s);   // check-then-CAS; losers keep scanning
        return Optional.empty();
    }
}

record Ticket(String id, Vehicle vehicle, ParkingSpot spot, Instant entryAt) {}

interface SpotAllocationStrategy { Optional<ParkingSpot> allocate(List<ParkingFloor> floors, Vehicle v); }
interface FeeStrategy { long feePaise(Ticket t, Instant exitAt); }
interface PaymentStrategy { boolean pay(long paise); }

/** Smallest fitting size first, lowest floor first. */
final class NearestFittingStrategy implements SpotAllocationStrategy {
    public Optional<ParkingSpot> allocate(List<ParkingFloor> floors, Vehicle v) {
        for (SpotSize size : SpotSize.values()) {
            if (!v.type().fits(size)) continue;
            for (ParkingFloor f : floors) {
                Optional<ParkingSpot> s = f.tryAcquire(size, v);
                if (s.isPresent()) return s;
            }
        }
        return Optional.empty();
    }
}

final class HourlyFee implements FeeStrategy {
    private final Map<VehicleType, Long> ratePerHour;
    HourlyFee(Map<VehicleType, Long> ratePerHour) { this.ratePerHour = ratePerHour; }
    public long feePaise(Ticket t, Instant exitAt) {
        long minutes = Duration.between(t.entryAt(), exitAt).toMinutes();
        return Math.max(1, (minutes + 59) / 60) * ratePerHour.get(t.vehicle().type());   // round up
    }
}

final class ParkingLot {
    private final List<ParkingFloor> floors;
    private final SpotAllocationStrategy allocation;
    private final FeeStrategy fee;
    private final Map<String, Ticket> activeTickets = new ConcurrentHashMap<>();

    ParkingLot(List<ParkingFloor> floors, SpotAllocationStrategy allocation, FeeStrategy fee) {
        this.floors = List.copyOf(floors); this.allocation = allocation; this.fee = fee;
    }
    Ticket park(Vehicle v) {
        ParkingSpot spot = allocation.allocate(floors, v)
            .orElseThrow(() -> new IllegalStateException("Lot full for " + v.type()));
        Ticket t = new Ticket(UUID.randomUUID().toString(), v, spot, Instant.now());
        activeTickets.put(t.id(), t);
        return t;
    }
    long unpark(String ticketId, PaymentStrategy payment) {
        Ticket t = activeTickets.remove(ticketId);                 // atomic: a second scan fails here
        if (t == null) throw new IllegalArgumentException("Unknown ticket " + ticketId);
        long due = fee.feePaise(t, Instant.now());
        if (!payment.pay(due)) { activeTickets.put(ticketId, t); throw new IllegalStateException("Payment failed"); }
        t.spot().vacate();
        return due;
    }
}
```

**Time** O(spots of one size on scanned floors) per park, O(1) per unpark · **Space** O(spots + active tickets)

## Extensions & follow-ups

- **O(1) free counts**: an `AtomicInteger` per `(floor, size)` adjusted after each CAS; the strategy skips floors at zero.
- **Electric spots**: not a new `SpotSize` — charging is orthogonal to size. Add `Set<SpotFeature>` on the spot and `requires()` on the vehicle; the strategy filters by features. Modelling orthogonal concerns separately is the SDE-2 answer.
- **Reservations**: the spot gains a third state `RESERVED(until)`; now [[State]] starts paying for itself.
- **Display board / metrics**: the lot publishes `SpotTaken`/`SpotFreed` through [[Observer]]; coupons wrap `FeeStrategy` with a [[Decorator]].

> [!question] What changes if…
> …"a truck takes two adjacent compact spots". Which class absorbs it, and does the CAS still work? (You now acquire two spots atomically: lock the floor, or acquire in a fixed order and roll back the first on failure.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| CAS per spot instead of a floor lock | Gates never block each other | Stale "free" reads cause a retry; counts lag briefly |
| Enum `VehicleType` + `fits()` instead of a class hierarchy | Four lines, no subclass explosion | Behaviour beyond sizing makes the enum grow |
| Remove ticket before charging | Double-scan impossible | Must restore the ticket on payment failure |
| Injected lot, not static Singleton | Testable, two lots in tests | The interviewer may still want to hear "Singleton" |

## Red flags to avoid

> [!warning] What loses points here
> - A `Vehicle` abstract class with `Car`, `Bike`, `Truck` subclasses that contain nothing but a size — inheritance with no behaviour.
> - `synchronized park()` on the whole lot with no sentence about what it costs and what the finer-grained option is.
> - Computing fees inside `Ticket` — the ticket is a fact, pricing is a policy.
> - Skipping the "lot full" and "unknown ticket" paths; both are one-liners and interviewers tick them.

## Interview script

- **Minute 0–4**: "Let me confirm: three sizes, smaller fits bigger, hourly pricing that may change, several concurrent gates, payment and persistence out of scope." Get a nod on each.
- **Minute 5–15**: nouns on the board, then the class diagram; justify the two Strategies in one sentence each; say why `Vehicle` is a record plus enum, not a hierarchy.
- **Minute 16–20**: write the `ParkingService` signatures; ask "does this API make sense before I go deeper?"
- **Minute 21–25**: concurrency — point at `tryOccupy`, say CAS, cost the floor-lock alternative. This is where the SDE-2 bar is cleared.
- **Minute 26–40**: code `ParkingSpot`, `ParkingFloor.tryAcquire`, `ParkingLot.park/unpark`; narrate ticket-removal-before-charge.
- **Minute 41–45**: offer two extensions (features for electric spots, O(1) counts) and one refactor you would do with more time.

## Related

### Patterns
- [[Strategy]] — allocation and fee policies · [[Factory Method]] — `Vehicle.of` · [[Singleton]] — the lot, and why DI is usually better

### Concurrency
- [[Atomics & CAS]] · [[ConcurrentHashMap Internals]] · [[Concurrency in LLD Interviews]] · [[Thread-Safe Class Design]]

### Similar problems
- [[Design a Vending Machine]] — same week, explicit State instead of a boolean
- [[Design an Elevator System]] — allocation Strategy across many units
- [[Design BookMyShow]] — the same "one resource, two buyers" race, with a TTL

### Framework
- [[45-Minute LLD Framework]] · [[Clarifying Questions Bank]] · [[Red Flags & Golden Phrases]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Draw the class diagram and write `tryAcquire` from memory, then compare: did you remember CAS on the spot and ticket removal before charging?

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] When sizes become features, does `fits()` stay on the enum or move into the strategy?
- [ ]
