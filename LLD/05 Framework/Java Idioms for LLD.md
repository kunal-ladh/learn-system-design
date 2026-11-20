---
title: Java Idioms for LLD
type: framework
category: Framework
tags: [framework, lld, java]
aliases: [Java for LLD, LLD Java idioms, Modern Java in design interviews]
summary: "The dozen Java 21 idioms that make interview code read like a design — records for values, sealed interfaces with exhaustive switch for closed variants, enums with behaviour, Optional and result types for expected misses, immutability with defensive copies, builders only for many optional parts, equals/hashCode by identity or value, Objects.requireNonNull at boundaries, generics for type-safe registries, streams in domain code without the loop-in-disguise, injected Clock and Supplier for testability, and the two concurrency primitives you reach for first — each as compiling code."
related: ["[[Immutability & Value Objects]]", "[[Enums with Behaviour]]", "[[Equals, HashCode & Comparable]]", "[[Exceptions Design]]", "[[Generics for LLD]]", "[[Builder]]", "[[Thread-Safe Class Design]]", "[[45-Minute LLD Framework]]"]
created: 2026-11-10
updated: 2026-11-10
---

# Java Idioms for LLD

> [!abstract] In one sentence
> Interview code is graded on how much design it carries per line, and modern Java lets a line carry a lot — a record *is* a value object, a sealed interface plus `switch` *is* a closed set of cases checked by the compiler, an enum with a method *is* a strategy table — so these idioms are the vocabulary of the "code the heart" step, each shown compiling and each with the sentence that explains why you chose it.

**Map:** [[Framework MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> You need a `Money` type, an `OrderStatus` with legal transitions, and a `PaymentResult` that is either success, declined or retry-later. Which Java construct is each one, and which of the three would you *not* make a record?

## 1. Records for values

A value has no identity: two `Money(500, "INR")` are the same thing. Records give you the constructor, `equals`/`hashCode`/`toString` and immutability; the compact constructor is where validation lives ([[Immutability & Value Objects]]).

```java
import java.util.*;

record Money(long paise, String currency) {
    Money {
        if (paise < 0) throw new IllegalArgumentException("negative: " + paise);
        Objects.requireNonNull(currency, "currency");
    }
    static Money inr(long paise) { return new Money(paise, "INR"); }
    Money plus(Money o) {
        if (!currency.equals(o.currency)) throw new IllegalArgumentException("currency mismatch");
        return new Money(Math.addExact(paise, o.paise), currency);
    }
    Money times(int n) { return new Money(Math.multiplyExact(paise, n), currency); }
}

record SeatId(String screen, int row, int number) {}       // compound identifiers are values too

record Ticket(String id, SeatId seat, Money price, java.time.Instant issuedAt) {
    Ticket {
        Objects.requireNonNull(id); Objects.requireNonNull(seat); Objects.requireNonNull(price); Objects.requireNonNull(issuedAt);
    }
}
```

Say: "records for the facts — money, ids, tickets; classes for the things with identity and lifecycle — accounts, bookings, elevators."

## 2. Sealed interfaces and exhaustive switch for closed variants

When the set of cases is known and closed — payment outcomes, parking results, commands — a sealed interface lets the compiler check every `switch` (the language feature is covered in the Java & Spring vault; the LLD use is here):

```java
sealed interface PaymentResult permits PaymentResult.Success, PaymentResult.Declined, PaymentResult.RetryLater {
    record Success(String receiptId) implements PaymentResult {}
    record Declined(String reason) implements PaymentResult {}
    record RetryLater(java.time.Duration after) implements PaymentResult {}
}

class CheckoutService {
    String describe(PaymentResult r) {
        return switch (r) {                                             // no default: a new case breaks compilation here, on purpose
            case PaymentResult.Success s -> "paid, receipt " + s.receiptId();
            case PaymentResult.Declined d -> "declined: " + d.reason();
            case PaymentResult.RetryLater l -> "retry in " + l.after().toSeconds() + "s";
        };
    }
}
```

Say: "the outcome is data, not an exception; sealed keeps the set closed so every handler is exhaustive."

## 3. Enums with behaviour and transition tables

An enum is the smallest strategy: constants that carry a method. A state machine whose states have no data fits in one enum with a transition set ([[Enums with Behaviour]], [[State]] for when it outgrows this):

```java
import java.util.*;

enum VehicleType {
    MOTORCYCLE(1), CAR(2), TRUCK(3);
    private final int size;
    VehicleType(int size) { this.size = size; }
    boolean fitsIn(VehicleType spot) { return spot.size >= size; }    // behaviour on the constant, no switch anywhere
}

enum OrderStatus {
    CREATED, PAID, PREPARING, DISPATCHED, DELIVERED, CANCELLED;

    private static final Map<OrderStatus, Set<OrderStatus>> NEXT = Map.of(
        CREATED, EnumSet.of(PAID, CANCELLED),
        PAID, EnumSet.of(PREPARING, CANCELLED),
        PREPARING, EnumSet.of(DISPATCHED),
        DISPATCHED, EnumSet.of(DELIVERED),
        DELIVERED, EnumSet.noneOf(OrderStatus.class),
        CANCELLED, EnumSet.noneOf(OrderStatus.class));

    boolean canMoveTo(OrderStatus next) { return NEXT.get(this).contains(next); }
    OrderStatus moveTo(OrderStatus next) {
        if (!canMoveTo(next)) throw new IllegalStateException(this + " -> " + next + " is not allowed");
        return next;
    }
}
```

Say: "transitions are data in one place; when a state needs behaviour of its own, I promote it to the State pattern."

## 4. Optional and result types instead of null and exceptions

Expected misses return `Optional`; expected failures return a result type; exceptions are for bugs and broken invariants ([[Exceptions Design]]):

```java
import java.util.*;

class SpotFinder {
    private final List<String> free = new ArrayList<>(List.of("1-04", "2-11"));

    Optional<String> nearestFree() {                                    // "no spot" is normal, not exceptional
        return free.isEmpty() ? Optional.empty() : Optional.of(free.get(0));
    }

    String allocateOrThrow() {
        return nearestFree().orElseThrow(() -> new IllegalStateException("lot full"));   // the caller decides to throw
    }
}

sealed interface BookingOutcome permits BookingOutcome.Booked, BookingOutcome.SeatTaken, BookingOutcome.HoldExpired {
    record Booked(String bookingId) implements BookingOutcome {}
    record SeatTaken(String seat) implements BookingOutcome {}
    record HoldExpired() implements BookingOutcome {}
}
```

Say: "`Optional` on the read, a result type on the command, exceptions only when the caller cannot do anything sensible."

## 5. Immutability with defensive copies

A class is immutable when its fields are final, it exposes no mutators, and collections are copied in and out:

```java
import java.util.*;

final class Order {
    private final String id;
    private final List<String> items;                                   // never exposed as-is

    Order(String id, List<String> items) {
        this.id = Objects.requireNonNull(id);
        this.items = List.copyOf(items);                                // copy in: caller's later edits cannot leak in
    }
    List<String> items() { return items; }                              // List.copyOf result is unmodifiable: safe to return
    Order withItem(String item) {                                       // "mutation" returns a new instance
        List<String> next = new ArrayList<>(items); next.add(item);
        return new Order(id, next);
    }
}
```

Say: "immutable objects are thread-safe for free and can be shared without locks; mutation is a new object."

## 6. Builder only when it earns its place

Four or more optional parts, or an object that must be valid at the end of several steps — otherwise a record or a constructor ([[Builder]]):

```java
import java.util.*;

record SearchQuery(String text, Optional<String> city, Optional<Integer> maxPrice, List<String> tags, int limit) {
    static Builder builder(String text) { return new Builder(text); }

    static final class Builder {
        private final String text; private String city; private Integer maxPrice;
        private final List<String> tags = new ArrayList<>(); private int limit = 20;
        private Builder(String text) { this.text = Objects.requireNonNull(text); }
        Builder city(String c) { this.city = c; return this; }
        Builder maxPrice(int p) { this.maxPrice = p; return this; }
        Builder tag(String t) { tags.add(t); return this; }
        Builder limit(int l) { if (l <= 0 || l > 100) throw new IllegalArgumentException("limit"); this.limit = l; return this; }
        SearchQuery build() {
            return new SearchQuery(text, Optional.ofNullable(city), Optional.ofNullable(maxPrice), List.copyOf(tags), limit);
        }
    }
}
```

## 7. equals, hashCode and identity

Values compare by content (records do it); entities compare by id; never by all fields on a mutable class ([[Equals, HashCode & Comparable]]):

```java
import java.util.*;

class Account {
    private final String id;                                            // identity
    private long balancePaise;                                          // state that changes
    Account(String id) { this.id = Objects.requireNonNull(id); }
    @Override public boolean equals(Object o) { return o instanceof Account a && a.id.equals(id); }
    @Override public int hashCode() { return id.hashCode(); }
    long balancePaise() { return balancePaise; }
    void credit(long paise) { balancePaise = Math.addExact(balancePaise, paise); }
}
```

## 8. Fail fast at the boundary

`Objects.requireNonNull` and argument checks in constructors and public methods, so a bad value never travels:

```java
import java.util.*;

class RateLimiterConfig {
    private final int permitsPerSecond;
    private final java.time.Duration window;
    RateLimiterConfig(int permitsPerSecond, java.time.Duration window) {
        if (permitsPerSecond <= 0) throw new IllegalArgumentException("permitsPerSecond must be > 0");
        this.permitsPerSecond = permitsPerSecond;
        this.window = Objects.requireNonNull(window, "window");
    }
    int permitsPerSecond() { return permitsPerSecond; }
    java.time.Duration window() { return window; }
}
```

## 9. Generics for type-safe registries and strategies

A registry keyed by type returns the right type without casts at the call site ([[Generics for LLD]]):

```java
import java.util.*;
import java.util.function.*;

interface Handler<E> { void handle(E event); }

class EventBus {
    private final Map<Class<?>, List<Handler<?>>> handlers = new HashMap<>();

    <E> void subscribe(Class<E> type, Handler<E> h) {
        handlers.computeIfAbsent(type, k -> new ArrayList<>()).add(h);
    }

    @SuppressWarnings("unchecked")
    <E> void publish(E event) {
        for (Handler<?> h : handlers.getOrDefault(event.getClass(), List.of())) {
            ((Handler<E>) h).handle(event);                             // the one cast lives here, justified by subscribe()'s key
        }
    }
}

class PricingRegistry {
    private final Map<String, Function<Long, Long>> rules = new LinkedHashMap<>();   // name -> paise transformer
    void register(String name, Function<Long, Long> rule) { rules.put(name, rule); }
    long apply(long paise) { for (var r : rules.values()) paise = r.apply(paise); return paise; }
}
```

## 10. Streams in domain code — where they read better than loops

Aggregations and projections, not state machines:

```java
import java.util.*;
import java.util.stream.*;

record Expense(String paidBy, long paise, List<String> among) {}

class Balances {
    static Map<String, Long> net(List<Expense> expenses) {              // positive = is owed, negative = owes
        Map<String, Long> net = new TreeMap<>();
        for (Expense e : expenses) {
            long share = e.paise() / e.among().size();                  // a loop: per-expense arithmetic with two updates
            net.merge(e.paidBy(), e.paise(), Long::sum);
            for (String p : e.among()) net.merge(p, -share, Long::sum);
        }
        return net;
    }
    static List<String> debtors(Map<String, Long> net) {               // a stream: filter + sort + project
        return net.entrySet().stream().filter(x -> x.getValue() < 0)
            .sorted(Map.Entry.comparingByValue()).map(Map.Entry::getKey).toList();
    }
}
```

## 11. Inject time and randomness

A `Clock` or a `Supplier` makes expiry, rate limits and dice testable; `Instant.now()` inside a class is an untestable dependency:

```java
import java.time.*;
import java.util.function.*;

class SeatHold {
    private final Instant expiresAt;
    SeatHold(Clock clock, Duration ttl) { this.expiresAt = clock.instant().plus(ttl); }
    boolean expired(Clock clock) { return !clock.instant().isBefore(expiresAt); }
}

class Dice {
    private final IntSupplier roll;
    Dice(IntSupplier roll) { this.roll = roll; }                        // tests pass () -> 6; production passes random::nextInt
    int roll() { return roll.getAsInt(); }
}
```

## 12. The two concurrency primitives to reach for first

`AtomicReference.compareAndSet` for "claim this one resource" and `ConcurrentHashMap` with `compute*` for "one entry per key" — before any `synchronized` ([[Thread-Safe Class Design]], [[Atomics & CAS]]):

```java
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class Seat {
    private final AtomicReference<String> holder = new AtomicReference<>();     // null = free
    boolean tryHold(String userId) { return holder.compareAndSet(null, userId); } // exactly one caller wins
    void release(String userId) { holder.compareAndSet(userId, null); }          // only the holder can release
}

class Counters {
    private final ConcurrentHashMap<String, AtomicLong> byKey = new ConcurrentHashMap<>();
    long increment(String key) { return byKey.computeIfAbsent(key, k -> new AtomicLong()).incrementAndGet(); }
}
```

## The sentence per idiom

| Idiom | Say |
|---|---|
| record | "a value: no identity, validated once, immutable" |
| sealed + switch | "closed set of outcomes; the compiler checks exhaustiveness" |
| enum with behaviour | "the smallest strategy; transitions as data" |
| Optional / result | "expected miss, not an exception" |
| defensive copy | "immutable means shareable without locks" |
| builder | "four optional parts; otherwise a constructor" |
| id-based equals | "entities by identity, values by content" |
| requireNonNull | "fail at the boundary, not three layers down" |
| typed registry | "one cast, justified by the key" |
| injected Clock | "time is a dependency; tests control it" |
| CAS / computeIfAbsent | "claim one resource atomically; one entry per key" |

## Related
- [[Immutability & Value Objects]], [[Enums with Behaviour]], [[Equals, HashCode & Comparable]], [[Exceptions Design]], [[Generics for LLD]] — the foundations each idiom comes from
- [[Builder]] and [[State]] — the patterns two idioms grow into
- [[Thread-Safe Class Design]] and [[Atomics & CAS]] — the concurrency idioms in depth
- [[45-Minute LLD Framework]] — step 6, where these are typed
