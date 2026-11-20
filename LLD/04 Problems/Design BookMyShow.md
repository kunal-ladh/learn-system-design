---
title: Design BookMyShow
type: problem
category: Booking & Money
tier: core
week: 4
patterns: [Strategy, Observer, State]
tags: [problem, lld, booking-money]
aliases: [BookMyShow LLD, Movie ticket booking design, Seat booking concurrency]
summary: "The big booking problem: cinemas, screens, shows and a seat layout; a Booking lifecycle (held → confirmed | expired | cancelled) as State; seat holds as atomic per-seat claims with a TTL so two users can never hold the same seat; pricing per seat tier as a Strategy; payment as a port with release-on-failure; and events for notifications and seat-map refresh — the concurrency on seat selection is the actual test, and the distributed answer (row version or Redis SET NX PX) is the follow-up."
related: ["[[State]]", "[[Strategy]]", "[[Observer]]", "[[Concurrency in LLD Interviews]]", "[[Atomics & CAS]]", "[[Thread-Safe Class Design]]", "[[Design a Hotel Booking System]]", "[[Design a Parking Lot]]", "[[Design a Food Ordering System]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design BookMyShow

> [!abstract] In one sentence
> A `Show` owns `ShowSeat`s whose hold is an `AtomicReference<Hold>` claimed by CAS with an expiry, a `Booking` is a State machine (held → confirmed, or expired/cancelled with the seats released), pricing is a `PricingStrategy` over seat tiers and show time, payment is a port whose failure releases the holds, and `SeatsReleased`/`BookingConfirmed` events feed the seat map and notifications — so the hot path is "claim all seats atomically, pay, confirm" with every failure returning the seats.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A user selects seats A1, A2, A3; another user selects A3, A4 at the same moment. If holds are claimed seat by seat, what outcome is possible, and what must happen to the first user's A1, A2 when A3 is lost? Then: which single data structure makes "hold A1–A3 atomically" possible without a global lock?

## Requirements

**Functional**

1. Cities → cinemas → screens → shows (movie, start time); a screen has a seat layout with tiers (silver, gold, recliner).
2. Browse shows and see the seat map with availability; prices per tier, possibly per show time (weekend surcharge).
3. Select up to 10 seats and *hold* them for 5 minutes while paying; others see them as unavailable.
4. Pay; on success the booking is confirmed and a ticket issued; on failure or timeout the seats are released.
5. Cancel a confirmed booking before the show with a refund policy.
6. Notify the user (ticket, cancellation) and refresh viewers of the seat map.

**Non-functional**: two users can never hold or book the same seat; holds expire reliably; payment calls are slow and external; many shows, each with independent contention.

**Out of scope, say it out loud**: search/recommendations, payment gateway internals (a port), seat-map rendering, food and offers, multi-city pricing rules beyond a strategy.

## Clarifying questions

| Ask | Assume |
|---|---|
| Hold duration? | 5 minutes; extendable once? No. |
| Max seats per booking? | 10. |
| Partial availability: book what is free or fail the whole selection? | All or nothing. |
| Pricing: per tier, per show, dynamic? | Per tier with a show-time multiplier; strategy. |
| In-memory or distributed? | Design in-memory; give the distributed hold at minute 22. |
| Refund rules? | Full before 2 hours, none after; a strategy. |

## Entities & relationships

Nouns: *city, cinema, screen, seat (physical), show, show seat (availability of a seat for a show), tier, hold, booking, user, payment, ticket, refund*. Verbs: *list, hold, release, pay, confirm, cancel, expire, notify*.

`Seat` is layout (row, number, tier — a value); `ShowSeat` is the per-show availability state and the thing with concurrency; `Show` *has* show seats; `Booking` is an entity with a State and a list of show seats; `Hold` is a value (user, expiry); `PricingStrategy` prices a set of seats for a show; `PaymentGateway` is a port; `BookingService` orchestrates; events `SeatsHeld`, `SeatsReleased`, `BookingConfirmed`.

## Class diagram

```mermaid
classDiagram
    class Show {
        -id: String
        -seats: Map~SeatId,ShowSeat~
        +tryHold(seatIds, user, now, ttl) boolean
        +release(seatIds, user)
    }
    class ShowSeat {
        -seat: Seat
        -hold: AtomicReference~Hold~
        -booked: boolean
        +tryHold(user, now, ttl) boolean
        +release(user)
        +confirm(user, now) boolean
    }
    class Seat {
        <<record>>
        +row: String
        +number: int
        +tier: Tier
    }
    class Booking {
        -id: String
        -user: User
        -show: Show
        -seats: List~SeatId~
        -state: BookingState
        +confirm()
        +cancel()
        +expire()
    }
    class BookingState {
        <<interface>>
        +confirm(b) BookingState
        +cancel(b) BookingState
        +expire(b) BookingState
    }
    class PricingStrategy {
        <<interface>>
        +price(show, seats) long
    }
    class PaymentGateway {
        <<interface>>
        +charge(user, paise) boolean
    }
    class BookingService {
        +hold(showId, seatIds, user) Booking
        +pay(bookingId) PayResult
        +cancel(bookingId)
    }
    Show "1" *-- "*" ShowSeat
    ShowSeat --> Seat
    Booking --> Show
    Booking o-- BookingState
    BookingService ..> PricingStrategy
    BookingService ..> PaymentGateway
    BookingService ..> Booking : creates
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design BookMyShow — Class diagram.excalidraw]]
> [[Design BookMyShow — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[State]] for the **booking lifecycle** — `HELD`, `CONFIRMED`, `EXPIRED`, `CANCELLED` with illegal transitions (`pay` on an expired booking, `cancel` twice); states refuse rather than branches forgetting.
- [[Strategy]] for **pricing** and **refunds** — both change by product decision weekly; the booking never does.
- [[Observer]] for **events** — ticket email, seat-map push, analytics subscribe to `BookingConfirmed`/`SeatsReleased`.
- Atomic claim (not a pattern, the mechanism): per-seat CAS with rollback of already-claimed seats on failure — the all-or-nothing hold.
- Not used: Singleton for the seat map, Command for bookings (cancel is a transition with compensation, not an undo), Factory for seats (layout is data).

## Key flows

```mermaid
sequenceDiagram
    participant U as User
    participant S as BookingService
    participant Sh as Show
    participant P as PaymentGateway
    participant B as EventBus
    U->>S: hold(show, [A1,A2,A3])
    S->>Sh: tryHold([A1,A2,A3], user, now, 5 min)
    Sh->>Sh: CAS A1 ok, CAS A2 ok, CAS A3 fails -> release A1, A2
    Sh-->>S: false
    S-->>U: SeatsTaken([A3])
    U->>S: hold(show, [A1,A2])
    Sh-->>S: true -> Booking(HELD, expires in 5 min)
    U->>S: pay(bookingId)
    S->>P: charge(user, price)
    P-->>S: ok
    S->>Sh: confirm seats for user
    S->>B: BookingConfirmed
    S-->>U: Ticket
```

## API

```java
// snippet
interface BookingService {
    HoldResult hold(String showId, List<SeatId> seats, User user);     // Held(bookingId, expiresAt) | SeatsTaken(seats) | TooManySeats
    PayResult pay(String bookingId);                                   // Confirmed(ticket) | Declined | Expired
    void cancel(String bookingId);                                     // refund by policy; releases seats
    SeatMap seatMap(String showId);                                    // availability snapshot
    void subscribe(Consumer<BookingEvent> listener);
}
```

## Concurrency

The race is **two holds on one seat**. Each `ShowSeat` holds an `AtomicReference<Hold>`; `tryHold` reads the current hold, decides whether it is free or expired, and CASes the new hold in — exactly one caller wins per seat. A multi-seat hold claims seats in a fixed order and, if any claim fails, releases the ones it took (compensation, not a global lock). Expiry is lazy: an expired hold is treated as free by the next CAS; a sweeper may also release to refresh seat maps. `confirm` flips `booked` and clears the hold under the seat's monitor because two fields change together; payment runs with *no* lock held. Across pods the same design is `UPDATE show_seat SET holder=?, expires=? WHERE id=? AND (holder IS NULL OR expires < now())` per seat in one transaction, or Redis `SET seat:{id} user NX PX 300000` per seat with a Lua script for all-or-nothing. Say: immutable (`Seat`, `Hold`, tickets), atomic (per-seat CAS), locked (confirm's two fields; nothing per show).

## Java implementation

```java
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

enum Tier { SILVER, GOLD, RECLINER }
record SeatId(String row, int number) {}
record Seat(SeatId id, Tier tier) {}
record Hold(String userId, Instant expiresAt) { boolean live(Instant now) { return expiresAt.isAfter(now); } }

final class ShowSeat {
    final Seat seat;
    private final AtomicReference<Hold> hold = new AtomicReference<>();
    private volatile boolean booked;
    ShowSeat(Seat seat) { this.seat = seat; }

    boolean tryHold(String userId, Instant now, Duration ttl) {              // one CAS decides; expired holds count as free
        if (booked) return false;
        Hold current = hold.get();
        if (current != null && current.live(now) && !current.userId().equals(userId)) return false;
        return hold.compareAndSet(current, new Hold(userId, now.plus(ttl)));
    }
    void release(String userId) { Hold h = hold.get(); if (h != null && h.userId().equals(userId)) hold.compareAndSet(h, null); }
    synchronized boolean confirm(String userId, Instant now) {                // booked + hold change together
        Hold h = hold.get();
        if (booked || h == null || !h.userId().equals(userId) || !h.live(now)) return false;
        booked = true; hold.set(null); return true;
    }
    boolean available(Instant now) { Hold h = hold.get(); return !booked && (h == null || !h.live(now)); }
}

final class Show {
    final String id; final Instant startsAt;
    private final Map<SeatId, ShowSeat> seats = new HashMap<>();
    Show(String id, Instant startsAt, List<Seat> layout) { this.id = id; this.startsAt = startsAt; for (Seat s : layout) seats.put(s.id(), new ShowSeat(s)); }

    Optional<List<SeatId>> tryHold(List<SeatId> ids, String user, Instant now, Duration ttl) {   // all or nothing, with compensation
        List<SeatId> sorted = new ArrayList<>(ids);
        sorted.sort(Comparator.comparing(SeatId::row).thenComparingInt(SeatId::number));         // fixed order: two overlapping selections cannot interleave into mutual failure
        List<SeatId> taken = new ArrayList<>();
        for (SeatId id : sorted) {
            ShowSeat s = seats.get(id);
            if (s == null || !s.tryHold(user, now, ttl)) { for (SeatId t : taken) seats.get(t).release(user); return Optional.empty(); }
            taken.add(id);
        }
        return Optional.of(taken);
    }
    boolean confirm(List<SeatId> ids, String user, Instant now) { boolean ok = true; for (SeatId id : ids) ok &= seats.get(id).confirm(user, now); return ok; }
    void release(List<SeatId> ids, String user) { for (SeatId id : ids) seats.get(id).release(user); }
    Seat seat(SeatId id) { return seats.get(id).seat; }
    long availableCount(Instant now) { return seats.values().stream().filter(s -> s.available(now)).count(); }
}

interface PricingStrategy { long price(Show show, List<Seat> seats, Instant now); }
interface PaymentGateway { boolean charge(String userId, long paise); }

enum BookingState { HELD, CONFIRMED, EXPIRED, CANCELLED }                     // data-free states: an enum with guarded transitions is enough here

final class Booking {
    final String id; final String userId; final Show show; final List<SeatId> seats; final Instant expiresAt;
    private BookingState state = BookingState.HELD;
    Booking(String id, String userId, Show show, List<SeatId> seats, Instant expiresAt) { this.id = id; this.userId = userId; this.show = show; this.seats = List.copyOf(seats); this.expiresAt = expiresAt; }
    synchronized BookingState state() { return state; }
    synchronized boolean transition(BookingState from, BookingState to) { if (state != from) return false; state = to; return true; }
}

final class BookingService {
    private final Map<String, Show> shows = new ConcurrentHashMap<>();
    private final Map<String, Booking> bookings = new ConcurrentHashMap<>();
    private final PricingStrategy pricing; private final PaymentGateway gateway; private final Clock clock;
    private final List<String> events = new CopyOnWriteArrayList<>();
    static final Duration TTL = Duration.ofMinutes(5);

    BookingService(PricingStrategy pricing, PaymentGateway gateway, Clock clock) { this.pricing = pricing; this.gateway = gateway; this.clock = clock; }
    void addShow(Show s) { shows.put(s.id, s); }

    Optional<Booking> hold(String showId, List<SeatId> seatIds, String userId) {
        if (seatIds.isEmpty() || seatIds.size() > 10) return Optional.empty();
        Show show = shows.get(showId); Instant now = clock.instant();
        return show.tryHold(seatIds, userId, now, TTL).map(held -> {
            Booking b = new Booking(UUID.randomUUID().toString(), userId, show, held, now.plus(TTL));
            bookings.put(b.id, b); events.add("held " + held); return b;
        });
    }

    String pay(String bookingId) {
        Booking b = bookings.get(bookingId); Instant now = clock.instant();
        if (b == null) return "unknown";
        if (!now.isBefore(b.expiresAt)) { if (b.transition(BookingState.HELD, BookingState.EXPIRED)) b.show.release(b.seats, b.userId); return "expired"; }
        List<Seat> seats = new ArrayList<>(); for (SeatId id : b.seats) seats.add(b.show.seat(id));
        long price = pricing.price(b.show, seats, now);
        boolean paid = gateway.charge(b.userId, price);                        // no lock held here
        if (!paid) { if (b.transition(BookingState.HELD, BookingState.CANCELLED)) b.show.release(b.seats, b.userId); return "declined"; }
        if (!b.show.confirm(b.seats, b.userId, now) || !b.transition(BookingState.HELD, BookingState.CONFIRMED)) return "expired-after-payment: refund";   // the hold lapsed during payment: refund path
        events.add("confirmed " + b.id + " for " + price);
        return "confirmed " + price;
    }
    List<String> events() { return events; }
}

class Demo {
    static void run() {
        Clock clock = Clock.fixed(Instant.parse("2026-11-15T18:00:00Z"), ZoneOffset.UTC);
        List<Seat> layout = List.of(new Seat(new SeatId("A", 1), Tier.GOLD), new Seat(new SeatId("A", 2), Tier.GOLD), new Seat(new SeatId("A", 3), Tier.GOLD), new Seat(new SeatId("A", 4), Tier.GOLD));
        Show show = new Show("s1", clock.instant().plus(Duration.ofHours(3)), layout);
        BookingService svc = new BookingService((sh, seats, now) -> seats.size() * 25_000L, (u, p) -> true, clock);
        svc.addShow(show);
        Optional<Booking> b1 = svc.hold("s1", List.of(new SeatId("A", 1), new SeatId("A", 2), new SeatId("A", 3)), "u1");
        Optional<Booking> b2 = svc.hold("s1", List.of(new SeatId("A", 3), new SeatId("A", 4)), "u2");     // A3 is held by u1 -> all-or-nothing fails, A4 released
        System.out.println(b1.isPresent() + " " + b2.isPresent() + " available=" + show.availableCount(clock.instant()));   // true false available=1
        System.out.println(svc.pay(b1.get().id));                                                           // confirmed 75000
        System.out.println(svc.hold("s1", List.of(new SeatId("A", 4)), "u2").isPresent());                  // true
    }
}
```

## Extensions & follow-ups

- **Distributed holds**: per-seat conditional `UPDATE` in one transaction (sorted ids to avoid deadlocks), or Redis `SET NX PX` per seat with a Lua script for all-or-nothing; expiry comes free from `PX`.
- **Expiry sweeper**: a scheduled job expiring `HELD` bookings past `expiresAt` and publishing `SeatsReleased` so seat maps refresh; lazy expiry already keeps correctness.
- **Cancellation and refund**: a `RefundPolicy` strategy; `CONFIRMED → CANCELLED` releases seats and triggers a refund command (idempotent by booking id).
- **Seat map push**: subscribers get `SeatsHeld`/`SeatsReleased`; the map is a projection, never the source of truth.
- **Overselling protection on payment timeout**: the "expired-after-payment" branch — refund automatically, and prefer extending the hold while a payment is in flight.

> [!question] What changes if…
> …a show has 20,000 seats (a stadium) and 100,000 users hit it at once? (Per-seat CAS still scales — contention is per seat; the seat map read is the bottleneck: serve a snapshot refreshed every second rather than live reads.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Per-seat CAS with TTL | no global lock; contention per seat | compensation logic for multi-seat holds; lazy expiry needs a sweeper for freshness |
| All-or-nothing in sorted order | no partial holds; no mutual-failure interleavings | a selection spanning many seats retries as a whole |
| `BookingState` as an enum with guarded transitions | tiny | if states gain behaviour (refund windows), promote to State objects |
| Payment outside any lock | slow calls never block seats | the hold can lapse during payment: refund branch needed |

## Red flags to avoid

> [!warning] What loses points here
> - `synchronized bookSeats()` on the whole show (or the whole service) with no cost analysis.
> - Holds without expiry.
> - Checking availability, then holding, as two calls (check-then-act).
> - Payment under the lock.
> - No release of already-held seats when one seat in the selection fails.
> - Seat availability stored on the physical `Seat` instead of per show.

## Interview script

- **Minute 0–4**: "shows with seat layouts and tiers; hold up to 10 seats for 5 minutes, all or nothing; pay then confirm; expiry releases; cancel with a refund policy; gateway and search out of scope."
- **Minute 5–14**: nouns; `Seat` (layout value) versus `ShowSeat` (availability per show); `Booking` lifecycle; justify State, pricing Strategy, events.
- **Minute 15–19**: the API with sealed results (`Held`, `SeatsTaken`, `Expired`).
- **Minute 20–24**: concurrency — the three sentences plus the distributed version; this is where the round is won.
- **Minute 25–40**: code `ShowSeat.tryHold/confirm`, `Show.tryHold` with sorted order and compensation, `BookingService.pay` with every failure path.
- **Minute 41–45**: sweeper, refund policy, stadium scale, seat-map projection.

## Related

### Patterns
- [[State]] — booking lifecycle · [[Strategy]] — pricing, refunds · [[Observer]] — events

### Concurrency
- [[Concurrency in LLD Interviews]] — the worked example · [[Atomics & CAS]] · [[Thread-Safe Class Design]]

### Similar problems
- [[Design a Hotel Booking System]] — date ranges instead of seats
- [[Design a Parking Lot]] — one resource, two buyers, no TTL
- [[Design a Food Ordering System]] — the same payment-then-confirm discipline

### Framework
- [[45-Minute LLD Framework]] · [[Clarifying Questions Bank]] — the booking family questions

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `ShowSeat.tryHold` and `Show.tryHold` from memory, then explain why the seats are claimed in sorted order and what happens when the third claim fails.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Should a hold be extended while payment is in flight, and who extends it — the service before calling the gateway, or the gateway callback?
- [ ] Write the Lua script for an all-or-nothing hold of N seats in Redis; what does it return on partial failure?
