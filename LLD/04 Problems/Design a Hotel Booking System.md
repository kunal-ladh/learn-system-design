---
title: Design a Hotel Booking System
type: problem
category: Booking & Money
tier: core
week: 6
patterns: [Strategy, State, Observer]
tags: [problem, lld, booking-money]
aliases: [Hotel reservation LLD, Hotel management design, Room booking system]
summary: "Rooms belong to a RoomType, a Reservation holds a guest, a room and a half-open DateRange, availability is 'no active reservation on this room overlaps the range' checked and inserted atomically under a per-room-type lock, nightly prices come from a PricingStrategy (seasonal, weekend), refunds from a CancellationPolicy, and reservations walk confirmed → checked in → checked out or cancelled — the interval-overlap test and the check-then-insert atomicity are the two things to get exactly right."
related: ["[[Strategy]]", "[[State]]", "[[Observer]]", "[[Immutability & Value Objects]]", "[[Thread-Safe Class Design]]", "[[Design BookMyShow]]", "[[Design a Library Management System]]", "[[Design a Cab Booking System]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design a Hotel Booking System

> [!abstract] In one sentence
> `HotelService.book(guest, type, range)` takes the lock for that room type, finds a `Room` whose active reservations don't overlap the half-open `[checkIn, checkOut)` range, creates a `Reservation` priced night by night through a `PricingStrategy`, and releases the lock — so two guests racing for the last suite on the same dates can't both win; `cancel` asks a `CancellationPolicy` for the refund and frees the dates; `checkIn`/`checkOut` are guarded transitions; events notify the guest and housekeeping.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Reservation A is 10→12 January, reservation B is 12→14. Do they overlap? Write the one-line overlap test for two half-open ranges before reading on.

## Requirements

**Functional**

1. A hotel has rooms, each of a `RoomType` (standard, deluxe, suite) with a nightly base rate.
2. Guests search availability for a type and a date range, book, modify dates, cancel, check in, check out.
3. A room is never double-booked for overlapping nights; a stay is `[checkIn, checkOut)` — checkout day is free for the next guest.
4. Pricing per night varies (season, weekend, length of stay); the total is fixed at booking.
5. Cancellation refunds follow a policy (free until N days before, then a percentage).
6. Guest and housekeeping are notified at each transition.
7. Overbooking with type-level allocation at check-in, multi-hotel, loyalty: extensions.

**Non-functional**: availability check in O(reservations on a room) — fine for one hotel; atomic check-and-book under concurrency; prices reproducible; money in minor units; testable with an injected clock.

**Out of scope, say it out loud**: payment gateway internals, channel managers (OTAs), housekeeping scheduling, pricing optimisation.

## Clarifying questions

| Ask | Assume |
|---|---|
| Assign a specific room at booking or at check-in? | At booking (simplest and no overbooking); type-level is an extension. |
| Checkout day counts as a night? | No — half-open ranges. |
| Can a reservation be modified? | Yes: cancel and rebook atomically under the same lock. |
| Pricing inputs? | Room type and the night's date (weekend/season); length-of-stay discount optional. |
| Cancellation policy? | Full refund ≥ 2 days before check-in, else 50%, else nothing after check-in. |
| One hotel? | Yes; `hotelId` on rooms later. |

## Entities & relationships

Nouns: *hotel, room, room type, guest, reservation, date range, night, rate, invoice, cancellation, check-in, housekeeping*. Verbs: *search, book, modify, cancel, check in, check out, price, refund, notify*.

`Room` is a value (number, type). `DateRange` is a value with `overlaps` and `nights`. `Reservation` is an entity: guest, room, range, total, `ReservationStatus`. `Inventory` keeps rooms per type and the reservations per room, and owns the per-type lock. `PricingStrategy` and `CancellationPolicy` are strategies. `HotelService` orchestrates and publishes `ReservationEvent`s.

## Class diagram

```mermaid
classDiagram
    class HotelService {
        -inventory: Inventory
        -pricing: PricingStrategy
        -cancellation: CancellationPolicy
        +book(guestId, type, range) Optional~Reservation~
        +cancel(reservationId) long
        +checkIn(reservationId)
        +checkOut(reservationId)
    }
    class Inventory {
        -rooms: Map~RoomType, List~
        -byRoom: Map~Room, List~
        -locks: Map~RoomType, Object~
        +tryBook(type, range, factory) Optional~Reservation~
        +release(reservation)
    }
    class Room {
        <<record>>
        +number: String
        +type: RoomType
    }
    class DateRange {
        <<record>>
        +checkIn: LocalDate
        +checkOut: LocalDate
        +overlaps(other) boolean
        +nights() long
    }
    class Reservation {
        -id: String
        -guestId: String
        -room: Room
        -range: DateRange
        -totalMinor: long
        -status: ReservationStatus
        +checkIn()
        +checkOut()
        +cancel() boolean
    }
    class ReservationStatus {
        <<enumeration>>
        CONFIRMED
        CHECKED_IN
        CHECKED_OUT
        CANCELLED
    }
    class PricingStrategy {
        <<interface>>
        +nightlyMinor(type, night) long
    }
    class CancellationPolicy {
        <<interface>>
        +refundMinor(reservation, today) long
    }
    HotelService --> Inventory
    HotelService ..> PricingStrategy
    HotelService ..> CancellationPolicy
    Inventory "1" o-- "*" Room
    Inventory "1" o-- "*" Reservation
    Reservation --> Room
    Reservation --> DateRange
    Reservation --> ReservationStatus
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Hotel Booking System — Class diagram.excalidraw]]
> [[Design a Hotel Booking System — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] for **pricing** (weekend, seasonal, length-of-stay) and **cancellation** (flexible, non-refundable, tiered). The smell: date arithmetic and percentages inside `book` and `cancel`.
- [[State]] — `ReservationStatus` with guarded transitions; `cancel` returns `false` after check-in; `checkOut` requires `CHECKED_IN`.
- [[Observer]] — `ReservationEvent`s to guest email, housekeeping, revenue reports.
- Not used: Builder (reservations have four required fields), Factory (room types are an enum), Singleton.

## Key flows

```mermaid
sequenceDiagram
    participant A as Guest A
    participant B as Guest B
    participant S as HotelService
    participant I as Inventory (lock per type)
    participant P as PricingStrategy
    par the last suite, same dates
        A->>S: book(A, SUITE, 10 to 12 Jan)
        B->>S: book(B, SUITE, 11 to 13 Jan)
    end
    S->>I: tryBook(SUITE, range A)
    I->>I: lock SUITE, find room with no overlap
    I->>P: nightly prices for 10, 11 Jan
    I-->>S: Reservation R1 on room 501
    S->>I: tryBook(SUITE, range B)
    I->>I: lock SUITE, 501 overlaps (11 < 12 and 10 < 13)
    I-->>S: empty
    S-->>A: confirmed
    S-->>B: no availability
```

## API

```java
// snippet
interface HotelApi {
    List<RoomType> availability(DateRange range);                   // types with at least one free room
    Optional<Reservation> book(String guestId, RoomType type, DateRange range);
    Optional<Reservation> modify(String reservationId, DateRange newRange);   // atomic cancel + rebook, same price rules
    long cancel(String reservationId);                              // refund in minor units
    void checkIn(String reservationId);
    void checkOut(String reservationId);
    void subscribe(Consumer<ReservationEvent> listener);
}
```

## Concurrency

The classic race is **check-then-book**: both guests see the suite free, both insert. The fix is to make "find a non-overlapping room and insert the reservation" one critical section under a lock **per room type** — fine-grained enough that suites and standards don't contend, coarse enough to be obviously correct ([[Thread-Safe Class Design]]). Reservation transitions are guarded by the reservation's monitor; `cancel` runs the transition first and only then releases the dates, so a concurrent `checkIn` either wins (cancel returns `false`) or loses (check-in throws). Pricing is pure. With a database, say the equivalent: `SELECT … FOR UPDATE` on the room-type row, or a Postgres exclusion constraint on `(room, daterange)` that makes double booking impossible at the storage layer. Say: immutable (`Room`, `DateRange`, events), locked (per-type inventory section, reservation transitions), pure (pricing, policy).

## Java implementation

```java
import java.time.*;
import java.time.temporal.ChronoUnit;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;

enum RoomType { STANDARD, DELUXE, SUITE }
enum ReservationStatus { CONFIRMED, CHECKED_IN, CHECKED_OUT, CANCELLED }
record Room(String number, RoomType type) {}
record ReservationEvent(String reservationId, ReservationStatus status) {}

record DateRange(LocalDate checkIn, LocalDate checkOut) {
    DateRange { if (!checkIn.isBefore(checkOut)) throw new IllegalArgumentException("checkOut must be after checkIn"); }
    boolean overlaps(DateRange o) { return checkIn.isBefore(o.checkOut) && o.checkIn.isBefore(checkOut); }   // half-open: 10-12 and 12-14 do not overlap
    long nights() { return ChronoUnit.DAYS.between(checkIn, checkOut); }
}

final class Reservation {
    final String id, guestId; final Room room; final DateRange range; final long totalMinor;
    private ReservationStatus status = ReservationStatus.CONFIRMED;
    Reservation(String id, String guestId, Room room, DateRange range, long totalMinor) { this.id = id; this.guestId = guestId; this.room = room; this.range = range; this.totalMinor = totalMinor; }
    synchronized void checkIn() { require(ReservationStatus.CONFIRMED); status = ReservationStatus.CHECKED_IN; }
    synchronized void checkOut() { require(ReservationStatus.CHECKED_IN); status = ReservationStatus.CHECKED_OUT; }
    synchronized boolean cancel() { if (status != ReservationStatus.CONFIRMED) return false; status = ReservationStatus.CANCELLED; return true; }
    synchronized ReservationStatus status() { return status; }
    boolean active() { ReservationStatus s = status(); return s == ReservationStatus.CONFIRMED || s == ReservationStatus.CHECKED_IN; }
    private void require(ReservationStatus expected) { if (status != expected) throw new IllegalStateException(id + " is " + status); }
}

interface PricingStrategy { long nightlyMinor(RoomType type, LocalDate night); }
final class WeekendPricing implements PricingStrategy {
    private final Map<RoomType, Long> baseMinor; private final double weekendMultiplier;
    WeekendPricing(Map<RoomType, Long> baseMinor, double weekendMultiplier) { this.baseMinor = Map.copyOf(baseMinor); this.weekendMultiplier = weekendMultiplier; }
    @Override public long nightlyMinor(RoomType type, LocalDate night) {
        DayOfWeek d = night.getDayOfWeek();
        boolean weekend = d == DayOfWeek.FRIDAY || d == DayOfWeek.SATURDAY;
        return Math.round(baseMinor.get(type) * (weekend ? weekendMultiplier : 1.0));
    }
}

interface CancellationPolicy { long refundMinor(Reservation r, LocalDate today); }
final class TieredCancellation implements CancellationPolicy {
    @Override public long refundMinor(Reservation r, LocalDate today) {
        long daysBefore = ChronoUnit.DAYS.between(today, r.range.checkIn());
        return daysBefore >= 2 ? r.totalMinor : daysBefore >= 0 ? r.totalMinor / 2 : 0;
    }
}

final class Inventory {
    private final Map<RoomType, List<Room>> rooms = new EnumMap<>(RoomType.class);
    private final Map<Room, List<Reservation>> byRoom = new ConcurrentHashMap<>();
    private final Map<RoomType, Object> locks = new EnumMap<>(RoomType.class);
    Inventory() { for (RoomType t : RoomType.values()) { rooms.put(t, new CopyOnWriteArrayList<>()); locks.put(t, new Object()); } }
    void add(Room r) { rooms.get(r.type()).add(r); byRoom.put(r, new ArrayList<>()); }

    Optional<Reservation> tryBook(RoomType type, DateRange range, Function<Room, Reservation> factory) {
        synchronized (locks.get(type)) {                                        // check-and-insert is one critical section per room type
            for (Room room : rooms.get(type)) {
                List<Reservation> existing = byRoom.get(room);
                boolean free = existing.stream().noneMatch(r -> r.active() && r.range.overlaps(range));
                if (free) { Reservation r = factory.apply(room); existing.add(r); return Optional.of(r); }
            }
            return Optional.empty();
        }
    }
    void release(Reservation r) { synchronized (locks.get(r.room.type())) { byRoom.get(r.room).remove(r); } }
    boolean anyFree(RoomType type, DateRange range) { synchronized (locks.get(type)) { return rooms.get(type).stream().anyMatch(room -> byRoom.get(room).stream().noneMatch(r -> r.active() && r.range.overlaps(range))); } }
}

final class HotelService {
    private final Inventory inventory; private final PricingStrategy pricing; private final CancellationPolicy cancellation; private final Supplier<LocalDate> today;
    private final Map<String, Reservation> reservations = new ConcurrentHashMap<>();
    private final List<Consumer<ReservationEvent>> listeners = new CopyOnWriteArrayList<>();
    private final AtomicInteger seq = new AtomicInteger();
    HotelService(Inventory inventory, PricingStrategy pricing, CancellationPolicy cancellation, Supplier<LocalDate> today) { this.inventory = inventory; this.pricing = pricing; this.cancellation = cancellation; this.today = today; }
    void subscribe(Consumer<ReservationEvent> l) { listeners.add(l); }

    Optional<Reservation> book(String guestId, RoomType type, DateRange range) {
        long total = 0; for (LocalDate n = range.checkIn(); n.isBefore(range.checkOut()); n = n.plusDays(1)) total += pricing.nightlyMinor(type, n);   // priced once, fixed at booking
        final long quoted = total;
        Optional<Reservation> r = inventory.tryBook(type, range, room -> new Reservation("R" + seq.incrementAndGet(), guestId, room, range, quoted));
        r.ifPresent(res -> { reservations.put(res.id, res); publish(res); });
        return r;
    }
    long cancel(String id) {
        Reservation r = reservations.get(id);
        if (r == null || !r.cancel()) return 0;                                  // transition first, then free the dates
        inventory.release(r); publish(r);
        return cancellation.refundMinor(r, today.get());
    }
    void checkIn(String id) { Reservation r = reservations.get(id); r.checkIn(); publish(r); }
    void checkOut(String id) { Reservation r = reservations.get(id); r.checkOut(); inventory.release(r); publish(r); }
    private void publish(Reservation r) { ReservationEvent e = new ReservationEvent(r.id, r.status()); for (Consumer<ReservationEvent> l : listeners) l.accept(e); }
}

class Demo {
    static void run() {
        LocalDate[] clock = { LocalDate.of(2026, 1, 7) };
        Inventory inv = new Inventory(); inv.add(new Room("101", RoomType.STANDARD));
        HotelService hotel = new HotelService(inv, new WeekendPricing(Map.of(RoomType.STANDARD, 300_000L, RoomType.DELUXE, 500_000L, RoomType.SUITE, 900_000L), 1.25), new TieredCancellation(), () -> clock[0]);
        hotel.subscribe(e -> System.out.print(e.reservationId() + ":" + e.status() + " "));
        DateRange satSun = new DateRange(LocalDate.of(2026, 1, 10), LocalDate.of(2026, 1, 12));            // Sat (weekend rate) + Sun
        Reservation a = hotel.book("A", RoomType.STANDARD, satSun).orElseThrow();                             // 375000 + 300000
        boolean bOverlap = hotel.book("B", RoomType.STANDARD, new DateRange(LocalDate.of(2026, 1, 11), LocalDate.of(2026, 1, 13))).isPresent();   // false
        boolean bAdjacent = hotel.book("B", RoomType.STANDARD, new DateRange(LocalDate.of(2026, 1, 12), LocalDate.of(2026, 1, 14))).isPresent();  // true: 12 is A's checkout
        long refund = hotel.cancel(a.id);                                                                        // 3 days before: full refund
        boolean bNow = hotel.book("B", RoomType.STANDARD, new DateRange(LocalDate.of(2026, 1, 10), LocalDate.of(2026, 1, 12))).isPresent();      // true
        System.out.println("| " + a.totalMinor + " " + bOverlap + " " + bAdjacent + " " + refund + " " + bNow);   // | 675000 false true 675000 true
    }
}
```

## Extensions & follow-ups

- **Type-level allocation**: book a *type*, assign the room at check-in; availability becomes `count(rooms of type) − count(overlapping reservations of type) > 0`; overbooking is a configurable percentage on top. The lock is already per type.
- **Modify dates**: under the type lock, remove the old reservation, try the new range, and put the old one back if it fails — a mini transaction.
- **Rate plans**: `PricingStrategy` composed from base + seasonal + length-of-stay decorators ([[Decorator]]).
- **Multi-hotel**: `hotelId` on `Room`; one `Inventory` per hotel.
- **Housekeeping**: a `RoomCondition` (clean/dirty/out of order) separate from reservation state — two state machines, not one enum with six values.
- **Storage**: a Postgres exclusion constraint `EXCLUDE USING gist (room_id WITH =, stay WITH &&)` makes double booking impossible even if the application lock is bypassed.

> [!question] What changes if…
> …availability is queried 1000× more often than it is booked? (Keep a per-type, per-date counter array of booked rooms — reads are O(nights), writes update counters under the same type lock; the overlap scan stays as the source of truth.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Half-open date ranges | checkout day reuse falls out of the overlap test | everyone must remember the convention (say it in the record's doc) |
| Lock per room type | obvious atomicity, no cross-type contention | a huge hotel with one type serialises bookings (shard by date month) |
| Room assigned at booking | no overbooking logic | less flexibility for housekeeping and upgrades |
| Price fixed at booking | reproducible invoices | rate changes don't apply to existing bookings (by design) |

## Red flags to avoid

> [!warning] What loses points here
> - An availability check followed by an unsynchronised insert.
> - Closed date ranges that make 10–12 and 12–14 "overlap".
> - Expanding every stay into per-night rows in a `Set<LocalDate>` per room (works, but O(nights) memory and the overlap test is simpler).
> - `LocalDate.now()` inside pricing or cancellation.
> - Room condition (dirty/clean) mixed into reservation status.
> - Money as `double`; totals recomputed at checkout from today's rates.

## Interview script

- **Minute 0–4**: "Rooms by type; book a type for `[in, out)`; no double booking; nightly pricing fixed at booking; tiered cancellation; check-in/out; one hotel; payments out of scope."
- **Minute 5–14**: nouns; `DateRange` with `overlaps`; `Reservation` state machine; `Inventory` owning rooms and the per-type lock; `PricingStrategy`, `CancellationPolicy`; events; justify each pattern.
- **Minute 15–19**: the API; ask about allocation timing and modification.
- **Minute 20–24**: concurrency — "check-and-insert under a per-type lock; transition first then release; DB equivalent is `FOR UPDATE` or an exclusion constraint."
- **Minute 25–40**: code `DateRange`, `Inventory.tryBook`, `book` with pricing, `cancel` with refund.
- **Minute 41–45**: type-level allocation and overbooking, rate plan decorators, housekeeping state, counters for fast availability.

## Related

### Patterns
- [[Strategy]] — pricing and cancellation · [[State]] — reservation transitions · [[Observer]] — events · [[Decorator]] — composable rate plans

### Concurrency
- [[Thread-Safe Class Design]] — the per-type critical section · [[Immutability & Value Objects]] — `DateRange` and `Room` as records

### Similar problems
- [[Design BookMyShow]] — exclusive seats with holds
- [[Design a Library Management System]] — single-status items, not date ranges
- [[Design a Cab Booking System]] — CAS reservation of a single resource

### Framework
- [[45-Minute LLD Framework]] · [[Clarifying Questions Bank]] — the booking family

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `DateRange.overlaps` and `Inventory.tryBook` from memory, then explain why `cancel` transitions before releasing and what goes wrong in the other order.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] With type-level allocation, how do you pick the room at check-in so that long stays don't fragment availability?
- [ ] How would an interval tree change the overlap check for a room with thousands of historical reservations?
