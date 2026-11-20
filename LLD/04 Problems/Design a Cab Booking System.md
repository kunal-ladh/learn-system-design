---
title: Design a Cab Booking System
type: problem
category: Booking & Money
tier: core
week: 5
patterns: [Strategy, State, Observer]
tags: [problem, lld, booking-money]
aliases: [Uber LLD, Ola LLD, Ride hailing design, Cab booking]
summary: "Riders request trips, the service matches a driver through a pluggable MatchingStrategy (nearest available within a radius), the driver is reserved with one compareAndSet from AVAILABLE to ON_TRIP so two concurrent requests can never book the same car, the Trip is a guarded state machine (requested, assigned, started, completed, cancelled), fares come from a PricingStrategy with a surge multiplier, and TripEvents notify riders, drivers and analytics — the matching race and the trip state machine are what the interviewer is actually grading."
related: ["[[Strategy]]", "[[State]]", "[[Observer]]", "[[Atomics & CAS]]", "[[Thread-Safe Class Design]]", "[[Design BookMyShow]]", "[[Design an Elevator System]]", "[[Design a Food Ordering System]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design a Cab Booking System

> [!abstract] In one sentence
> `RideService.request` creates a `Trip`, asks the `MatchingStrategy` for the best `Driver`, reserves that driver with a single CAS (`AVAILABLE → ON_TRIP`) and retries with the next candidate if someone else won the race; the trip then walks `ASSIGNED → STARTED → COMPLETED` under its own lock, the `PricingStrategy` computes the fare with the current surge, and every transition publishes a `TripEvent` to observers — three patterns and one atomic reservation.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Two riders a street apart request a cab at the same instant and the nearest available driver is the same car for both. Without a database, what single Java operation guarantees exactly one of them gets that driver, and what does the loser do next?

## Requirements

**Functional**

1. Riders request a trip with a pickup and a drop location; drivers go online/offline and report their location.
2. The system assigns the best available driver (nearest within a radius by default; policy replaceable).
3. A trip moves through requested → assigned → started → completed, or is cancelled before it starts.
4. Fare = base + per-km × distance, times a surge multiplier; computed at completion (or quoted up front).
5. Rider and driver are notified at each transition; analytics consume the same events.
6. A driver is never on two trips at once; a trip never has two drivers.
7. Ratings, driver acceptance/decline, and payment capture are extensions — name them.

**Non-functional**: matching under 100 ms for a city-sized driver set (geo-index as an extension; a linear scan in the interview); no double booking under concurrent requests; every state change observable; the core testable without threads or a database.

**Out of scope, say it out loud**: maps/routing (distance is a function you can swap), payments beyond an interface, fraud, pooling.

## Clarifying questions

| Ask | Assume |
|---|---|
| Does the driver accept or is assignment automatic? | Automatic; an offer/accept step is an extension. |
| How is distance computed? | Straight-line for the interview, behind a method. |
| Surge: global or per area? | A global multiplier the service holds; per-zone is a strategy change. |
| Can a rider cancel after the driver starts the trip? | No; before start yes (fee is an extension). |
| Is the fare quoted up front? | Computed at completion from the same pricing strategy; quoting reuses it. |
| Scale of the driver set? | City-level; the interview uses a linear scan over in-memory drivers, note the geo-index. |

## Entities & relationships

Nouns: *rider, driver, vehicle, location, trip, pickup, drop, fare, surge, rating, notification*. Verbs: *request, match, reserve, assign, start, complete, cancel, notify, rate*.

`Rider` is a value (id, name). `Driver` is an entity with a mutable `location` and an atomic `DriverStatus`. `Trip` is an entity: rider, pickup, drop, driver, `TripStatus`, fare. `MatchingStrategy` picks a driver from the available set for a pickup; `PricingStrategy` turns a trip plus surge into a fare. `RideService` orchestrates and publishes `TripEvent`s; listeners (rider app, driver app, analytics) subscribe.

## Class diagram

```mermaid
classDiagram
    class RideService {
        -drivers: Map~String, Driver~
        -trips: Map~String, Trip~
        -matching: MatchingStrategy
        -pricing: PricingStrategy
        -surge: double
        +request(rider, pickup, drop) Trip
        +start(tripId)
        +complete(tripId, where)
        +cancel(tripId) boolean
        +subscribe(listener)
    }
    class MatchingStrategy {
        <<interface>>
        +pick(drivers, pickup) Optional~Driver~
    }
    class NearestAvailable
    class PricingStrategy {
        <<interface>>
        +fareMinor(trip, surge) long
    }
    class DistancePricing
    class Driver {
        -id: String
        -location: Location
        -status: AtomicReference~DriverStatus~
        +tryReserve() boolean
        +release()
    }
    class Trip {
        -id: String
        -rider: Rider
        -driver: Driver
        -status: TripStatus
        -fareMinor: long
        +assign(driver) boolean
        +start()
        +complete(fare)
        +cancel() boolean
    }
    class TripStatus {
        <<enumeration>>
        REQUESTED
        ASSIGNED
        STARTED
        COMPLETED
        CANCELLED
    }
    class DriverStatus {
        <<enumeration>>
        OFFLINE
        AVAILABLE
        ON_TRIP
    }
    MatchingStrategy <|.. NearestAvailable
    PricingStrategy <|.. DistancePricing
    RideService ..> MatchingStrategy
    RideService ..> PricingStrategy
    RideService "1" o-- "*" Driver
    RideService "1" o-- "*" Trip
    Trip --> TripStatus
    Trip --> "0..1" Driver
    Driver --> DriverStatus
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Cab Booking System — Class diagram.excalidraw]]
> [[Design a Cab Booking System — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] twice — **matching** (nearest, highest-rated, least-idle, ETA-based) and **pricing** (distance, time + distance, flat zones). The smell is a `switch` on a config flag inside `request`.
- [[State]] — `Trip` is a state machine with guarded transitions; `Driver` is a two-state resource (`AVAILABLE`/`ON_TRIP`) whose transition is a CAS. Enums suffice: the states carry no behaviour of their own.
- [[Observer]] — `TripEvent`s fan out to rider push, driver push, analytics; the service never imports a notification client.
- Not used: Factory for trips (a constructor), Singleton for the service (inject it), Command for requests (no undo).

## Key flows

```mermaid
sequenceDiagram
    participant R1 as Rider 1
    participant R2 as Rider 2
    participant S as RideService
    participant M as MatchingStrategy
    participant D as Driver D1 (AVAILABLE)
    par two requests at once
        R1->>S: request(pickup A)
        R2->>S: request(pickup B)
    end
    S->>M: pick(drivers, A)
    M-->>S: D1
    S->>M: pick(drivers, B)
    M-->>S: D1
    S->>D: tryReserve() CAS AVAILABLE to ON_TRIP
    D-->>S: true (rider 1 wins)
    S->>D: tryReserve()
    D-->>S: false (rider 2 loses)
    S->>M: pick(drivers, B) again
    M-->>S: D2 or empty
    S-->>R1: Trip ASSIGNED D1
    S-->>R2: Trip ASSIGNED D2 (or REQUESTED, no driver)
```

## API

```java
// snippet
interface RideApi {
    Trip request(Rider rider, Location pickup, Location drop);   // returns ASSIGNED or REQUESTED (no driver nearby)
    void start(String tripId);                                    // driver taps "start"
    void complete(String tripId, Location where);                 // computes the fare, frees the driver
    boolean cancel(String tripId);                                // false once the trip has started
    void setSurge(double multiplier);
    void subscribe(Consumer<TripEvent> listener);
}
```

## Concurrency

Three shared things. The **driver's status** is the contended one: two requests can pick the same driver, so reservation is a `compareAndSet(AVAILABLE, ON_TRIP)` — exactly one caller wins without any lock, the loser asks the strategy again ([[Atomics & CAS]]). The **trip's state** is guarded by the trip's own monitor; `assign` returns `false` if the trip was cancelled in the window between reserving the driver and assigning, and the service releases the driver in that case — the compensation that pairs with every optimistic step. **Driver location** is `volatile`: readers may see a position a second old, which only makes a match slightly worse, never incorrect. Say: immutable (`Rider`, `Location`, `TripEvent`), atomic (driver status), locked (trip transitions). Listeners run after the state change, outside the trip's lock, so a slow push notification never holds a trip.

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;

record Location(double x, double y) {
    double distanceKm(Location o) { double dx = x - o.x, dy = y - o.y; return Math.sqrt(dx * dx + dy * dy); }   // straight-line stand-in for routing
}
record Rider(String id, String name) {}
enum DriverStatus { OFFLINE, AVAILABLE, ON_TRIP }
enum TripStatus { REQUESTED, ASSIGNED, STARTED, COMPLETED, CANCELLED }
record TripEvent(String tripId, TripStatus status, String driverId) {}

final class Driver {
    final String id;
    private volatile Location location;
    private final AtomicReference<DriverStatus> status = new AtomicReference<>(DriverStatus.OFFLINE);
    Driver(String id, Location location) { this.id = id; this.location = location; }
    Location location() { return location; }
    void moveTo(Location l) { location = l; }
    DriverStatus status() { return status.get(); }
    void goOnline() { status.compareAndSet(DriverStatus.OFFLINE, DriverStatus.AVAILABLE); }
    boolean tryReserve() { return status.compareAndSet(DriverStatus.AVAILABLE, DriverStatus.ON_TRIP); }   // the one line that prevents double booking
    void release() { status.set(DriverStatus.AVAILABLE); }
}

final class Trip {
    final String id; final Rider rider; final Location pickup, drop;
    private Driver driver; private TripStatus status = TripStatus.REQUESTED; private long fareMinor;
    Trip(String id, Rider rider, Location pickup, Location drop) { this.id = id; this.rider = rider; this.pickup = pickup; this.drop = drop; }
    synchronized boolean assign(Driver d) { if (status != TripStatus.REQUESTED) return false; driver = d; status = TripStatus.ASSIGNED; return true; }
    synchronized void start() { require(TripStatus.ASSIGNED); status = TripStatus.STARTED; }
    synchronized void complete(long fare) { require(TripStatus.STARTED); fareMinor = fare; status = TripStatus.COMPLETED; }
    synchronized boolean cancel() { if (status == TripStatus.STARTED || status == TripStatus.COMPLETED || status == TripStatus.CANCELLED) return false; status = TripStatus.CANCELLED; return true; }
    private void require(TripStatus expected) { if (status != expected) throw new IllegalStateException(id + " is " + status + ", expected " + expected); }
    synchronized TripStatus status() { return status; }
    synchronized Driver driver() { return driver; }
    synchronized long fareMinor() { return fareMinor; }
    double distanceKm() { return pickup.distanceKm(drop); }
}

interface MatchingStrategy { Optional<Driver> pick(Collection<Driver> drivers, Location pickup); }

final class NearestAvailable implements MatchingStrategy {
    private final double radiusKm;
    NearestAvailable(double radiusKm) { this.radiusKm = radiusKm; }
    @Override public Optional<Driver> pick(Collection<Driver> drivers, Location pickup) {
        return drivers.stream()
            .filter(d -> d.status() == DriverStatus.AVAILABLE && d.location().distanceKm(pickup) <= radiusKm)
            .min(Comparator.comparingDouble(d -> d.location().distanceKm(pickup)));
    }
}

interface PricingStrategy { long fareMinor(Trip trip, double surge); }

final class DistancePricing implements PricingStrategy {
    private final long baseMinor, perKmMinor;
    DistancePricing(long baseMinor, long perKmMinor) { this.baseMinor = baseMinor; this.perKmMinor = perKmMinor; }
    @Override public long fareMinor(Trip t, double surge) { return Math.round((baseMinor + perKmMinor * t.distanceKm()) * surge); }
}

final class RideService {
    private final Map<String, Driver> drivers = new ConcurrentHashMap<>();
    private final Map<String, Trip> trips = new ConcurrentHashMap<>();
    private final List<Consumer<TripEvent>> listeners = new CopyOnWriteArrayList<>();
    private final MatchingStrategy matching; private final PricingStrategy pricing;
    private final AtomicInteger seq = new AtomicInteger();
    private volatile double surge = 1.0;
    RideService(MatchingStrategy matching, PricingStrategy pricing) { this.matching = matching; this.pricing = pricing; }

    void register(Driver d) { drivers.put(d.id, d); d.goOnline(); }
    void setSurge(double s) { surge = s; }
    void subscribe(Consumer<TripEvent> l) { listeners.add(l); }

    Trip request(Rider rider, Location pickup, Location drop) {
        Trip trip = new Trip("T" + seq.incrementAndGet(), rider, pickup, drop);
        trips.put(trip.id, trip);
        for (int attempt = 0; attempt < 3; attempt++) {                       // the strategy may hand us a driver someone else just reserved
            Optional<Driver> candidate = matching.pick(drivers.values(), pickup);
            if (candidate.isEmpty()) break;
            Driver d = candidate.get();
            if (!d.tryReserve()) continue;                                      // lost the CAS: ask again, the loser never blocks
            if (trip.assign(d)) break;                                          // cancelled in between? give the driver back
            d.release(); break;
        }
        publish(trip);
        return trip;
    }
    void start(String tripId) { Trip t = trips.get(tripId); t.start(); publish(t); }
    void complete(String tripId, Location where) {
        Trip t = trips.get(tripId);
        t.complete(pricing.fareMinor(t, surge));
        Driver d = t.driver(); d.moveTo(where); d.release();
        publish(t);
    }
    boolean cancel(String tripId) {
        Trip t = trips.get(tripId);
        if (!t.cancel()) return false;
        Driver d = t.driver();                                                   // stable once CANCELLED: assign refuses non-REQUESTED trips
        if (d != null) d.release();
        publish(t);
        return true;
    }
    private void publish(Trip t) {                                               // outside the trip's lock
        Driver d = t.driver();
        TripEvent e = new TripEvent(t.id, t.status(), d == null ? null : d.id);
        for (Consumer<TripEvent> l : listeners) l.accept(e);
    }
}

class Demo {
    static void run() {
        RideService s = new RideService(new NearestAvailable(10), new DistancePricing(5_000, 1_500));   // ₹50 base + ₹15/km, in paise
        s.subscribe(e -> System.out.println(e.tripId() + " " + e.status() + " " + e.driverId()));
        s.register(new Driver("D1", new Location(0, 0))); s.register(new Driver("D2", new Location(5, 5)));
        Trip t1 = s.request(new Rider("R1", "Asha"), new Location(1, 1), new Location(4, 1));   // D1 is 1.41 away, D2 5.66 -> D1
        Trip t2 = s.request(new Rider("R2", "Ravi"), new Location(1, 0), new Location(2, 0));   // D1 busy -> D2
        Trip t3 = s.request(new Rider("R3", "Meera"), new Location(1, 0), new Location(9, 9));  // nobody left -> REQUESTED null
        s.start(t1.id); s.complete(t1.id, t1.drop);                                              // 3 km -> 5000 + 4500 = 9500
        System.out.println(t1.fareMinor() + " " + s.cancel(t1.id) + " " + s.cancel(t2.id) + " " + t3.status());   // 9500 false true REQUESTED
    }
}
```

## Extensions & follow-ups

- **Offer / accept**: assignment becomes `OFFERED` with a timeout; decline or timeout re-runs matching and excludes that driver — a new trip state plus a scheduled check.
- **Geo-index**: bucket drivers by grid cell (or geohash) so `pick` scans a few cells instead of every driver; the strategy's interface is unchanged.
- **Quote up front**: call `pricing.fareMinor` at request time, store it on the trip, and reconcile at completion.
- **Payments**: a `PaymentGateway` port with an idempotency key per trip; capture on completion, refund on dispute.
- **Pooling**: a trip with multiple riders and a route — a different `Trip` subtype or a `SharedTrip` aggregate; matching considers detour cost.
- **Ratings and driver quality**: a `highestRatedNearby` strategy; ratings as an aggregate on the driver.

> [!question] What changes if…
> …drivers must accept within 15 seconds? (A new `OFFERED` state, a per-offer deadline, a scheduler that expires offers and re-matches, and the CAS now reserves for the *offer* and is released on decline — the model grows by one state and one timer, nothing else moves.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| CAS on driver status | lock-free, obviously correct reservation | a losing request re-runs matching (bounded retries) |
| Trip monitor for transitions | simple guard per transition | a hot trip serialises its callers (fine: one rider, one driver) |
| Linear scan matching | ten lines, correct | O(drivers) per request — the geo-index extension |
| Volatile driver location | no lock on the hottest write (GPS pings) | matches use slightly stale positions |

## Red flags to avoid

> [!warning] What loses points here
> - `synchronized` on the whole `request` method — serialises every rider in the city to protect one driver.
> - A `boolean busy` on the driver checked then set in two steps (check-then-act race).
> - Trip status as a `String`, or transitions without guards (`complete` on a `REQUESTED` trip).
> - Pricing logic inside `Trip.complete`.
> - Notifications sent from inside a `synchronized` block.
> - Forgetting to release the driver on cancel.

## Interview script

- **Minute 0–4**: "Riders request, drivers online with locations; nearest-available matching, replaceable; trip state machine; fare = base + per km × surge; events for notifications; no double booking; routing and payments out of scope."
- **Minute 5–14**: nouns; `Driver` with an atomic status, `Trip` as a guarded state machine, `MatchingStrategy`, `PricingStrategy`, `RideService` publishing `TripEvent`s; justify Strategy (ops tunes matching and pricing), State (guards), Observer (fan-out).
- **Minute 15–19**: the API; ask about acceptance and quoting.
- **Minute 20–24**: concurrency — "reserve the driver with one CAS; loser retries; trip transitions under the trip's monitor; compensation if the trip was cancelled between reserve and assign; locations volatile."
- **Minute 25–40**: code `tryReserve`, `Trip.assign/cancel`, `request` with the retry loop, one strategy.
- **Minute 41–45**: offer/accept, geo-index, pooling, payments idempotency.

## Related

### Patterns
- [[Strategy]] — matching and pricing · [[State]] — trip and driver states · [[Observer]] — trip events

### Concurrency
- [[Atomics & CAS]] — `tryReserve` · [[Thread-Safe Class Design]] — the trip monitor and the compensation step

### Similar problems
- [[Design BookMyShow]] — seat holds are the same reservation shape
- [[Design an Elevator System]] — assigning requests to moving resources
- [[Design a Food Ordering System]] — order state machine plus delivery matching
- [[Design a Hotel Booking System]] — overlapping reservations instead of exclusive ones

### Framework
- [[45-Minute LLD Framework]] · [[Clarifying Questions Bank]] — the booking family

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `request` with the CAS-and-retry loop from memory, then explain why `assign` must return `false` instead of throwing, and what the caller does with that `false`.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] With a database behind the service, does the CAS move to `UPDATE drivers SET status='ON_TRIP' WHERE id=? AND status='AVAILABLE'`, and what happens to the retry loop?
- [ ] How would you test the double-booking guarantee with 100 threads requesting the same driver?
