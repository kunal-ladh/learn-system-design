---
title: Builder
type: pattern
category: Creational
tier: core
tags: [pattern, creational, core]
aliases: [Builder pattern, Fluent builder, Staged builder, Telescoping constructor]
summary: "Builder constructs an object with many optional or interdependent parts step by step and validates the whole thing once at build() — search queries, HTTP requests, notification messages, test fixtures — replacing telescoping constructors and setter soup with a fluent, readable, immutable result; in Java it is a nested static class returning an immutable record or final class, a staged builder when some steps are mandatory, and it is over-kill for three parameters, where a record with a compact constructor does the job."
related: ["[[Design Patterns Overview]]", "[[Factory Method]]", "[[Immutability & Value Objects]]", "[[Java Idioms for LLD]]", "[[Design a Notification System]]", "[[Design a Hotel Booking System]]", "[[Design a Food Ordering System]]"]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Builder

> [!abstract] In one sentence
> When an object has four or more optional parts, parts that must be validated together, or a construction that happens in stages, give it a builder whose fluent methods collect the parts and whose `build()` validates once and returns an immutable object — the caller reads like a sentence, the object cannot exist half-made, and adding an optional part is one builder method, not a new constructor overload.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `new Notification(to, subject, body, null, null, true, 3, null)` — which parameters are which? Then: a hotel search needs city, check-in and check-out (mandatory, with check-out after check-in) plus guests, price range, amenities and sort (optional). Where does the check-in/check-out rule live in a builder, and what Java trick makes it impossible to call `build()` before the dates are set?

## Intent

Separate the construction of a complex object from its representation so the same construction process can create different representations — practically: collect parts fluently, validate once, produce an immutable result.

## Problem it solves (the smell)

Telescoping constructors (`Notification(to, body)`, `Notification(to, subject, body)`, `Notification(to, subject, body, cc, bcc, html, retries, template)`), or a no-arg constructor followed by eight setters with the object in an invalid state between them, or a constructor call where the reader cannot tell which `null` is which. Validation that spans parameters (check-out after check-in, either `template` or `body`) has nowhere to live. The builder is that place.

## Structure

```mermaid
classDiagram
    class HotelSearch {
        <<record>>
        +city: String
        +checkIn: LocalDate
        +checkOut: LocalDate
        +guests: int
        +maxPricePaise: Optional~Long~
        +amenities: Set~String~
    }
    class Builder {
        -city: String
        -checkIn: LocalDate
        -guests: int
        +guests(int) Builder
        +maxPrice(long) Builder
        +amenity(String) Builder
        +build() HotelSearch
    }
    HotelSearch ..> Builder : builder(city, in, out)
    Builder ..> HotelSearch : build()
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Builder — Structure.excalidraw]]
> [[Builder — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Product** (immutable), **Builder** (mutable accumulator with fluent setters and `build()`), optionally **Director** (a method that runs a standard sequence of builder calls — a named preset).

## Java implementation

```java
import java.time.LocalDate;
import java.util.*;

record HotelSearch(String city, LocalDate checkIn, LocalDate checkOut, int guests,
                   Optional<Long> maxPricePaise, Set<String> amenities, String sort) {

    HotelSearch {                                                      // the invariants, checked once, for every construction path
        Objects.requireNonNull(city); Objects.requireNonNull(checkIn); Objects.requireNonNull(checkOut);
        if (!checkOut.isAfter(checkIn)) throw new IllegalArgumentException("check-out must be after check-in");
        if (guests < 1 || guests > 10) throw new IllegalArgumentException("guests 1..10");
        amenities = Set.copyOf(amenities);
    }

    static Builder builder(String city, LocalDate checkIn, LocalDate checkOut) {   // mandatory parts are constructor arguments of the builder
        return new Builder(city, checkIn, checkOut);
    }

    static final class Builder {
        private final String city; private final LocalDate checkIn, checkOut;     // mandatory: final, set once
        private int guests = 2;                                                   // optional: defaults
        private Long maxPricePaise;
        private final Set<String> amenities = new LinkedHashSet<>();
        private String sort = "price";

        private Builder(String city, LocalDate checkIn, LocalDate checkOut) { this.city = city; this.checkIn = checkIn; this.checkOut = checkOut; }
        Builder guests(int n) { this.guests = n; return this; }
        Builder maxPrice(long paise) { this.maxPricePaise = paise; return this; }
        Builder amenity(String a) { amenities.add(a); return this; }
        Builder sortBy(String s) { this.sort = s; return this; }
        HotelSearch build() {
            return new HotelSearch(city, checkIn, checkOut, guests, Optional.ofNullable(maxPricePaise), amenities, sort);
        }
    }
}

class Demo {
    static void run() {
        HotelSearch s = HotelSearch.builder("Goa", LocalDate.of(2026, 12, 20), LocalDate.of(2026, 12, 23))
            .guests(3).maxPrice(800_000).amenity("pool").amenity("wifi").build();
        System.out.println(s.city() + " " + s.guests() + " " + s.maxPricePaise().orElse(-1L) + " " + s.amenities());
        try { HotelSearch.builder("Goa", LocalDate.of(2026, 12, 23), LocalDate.of(2026, 12, 20)).build(); }
        catch (IllegalArgumentException e) { System.out.println(e.getMessage()); }   // check-out must be after check-in
    }
}
```

The *staged* builder, when the compiler should refuse `build()` until mandatory steps are done — each stage is an interface exposing only the next legal method:

```java
import java.util.*;

record Notification(String to, String subject, String body, List<String> cc, boolean html, int retries) {}

final class NotificationBuilder {
    interface NeedsTo { NeedsSubject to(String to); }
    interface NeedsSubject { NeedsBody subject(String subject); }
    interface NeedsBody { Optionals body(String body); }
    interface Optionals {
        Optionals cc(String address);
        Optionals html();
        Optionals retries(int n);
        Notification build();
    }

    static NeedsTo create() { return to -> subject -> body -> new Stage(to, subject, body); }   // each stage is a lambda until the last

    private static final class Stage implements Optionals {
        private final String to, subject, body; private final List<String> cc = new ArrayList<>();
        private boolean html; private int retries = 1;
        Stage(String to, String subject, String body) { this.to = to; this.subject = subject; this.body = body; }
        public Optionals cc(String a) { cc.add(a); return this; }
        public Optionals html() { html = true; return this; }
        public Optionals retries(int n) { if (n < 0 || n > 5) throw new IllegalArgumentException("retries 0..5"); retries = n; return this; }
        public Notification build() { return new Notification(to, subject, body, List.copyOf(cc), html, retries); }
    }
}

class StagedDemo {
    static void run() {
        Notification n = NotificationBuilder.create().to("k@x.in").subject("OTP").body("4321").retries(3).build();
        System.out.println(n);
        // NotificationBuilder.create().to("k@x.in").build();   // does not compile: NeedsSubject has no build()
    }
}
```

## A real example from fintech/backend

Payment requests to a gateway have a dozen optional fields (descriptor, metadata, capture mode, 3DS flags, split settlements) and rules between them; a `PaymentRequest.builder(amount, currency, customer)` with `build()` validation is what keeps the SDK usable and the invariants in one place. Report queries, Kafka producer records, JWT claims sets, test fixtures (`anOrder().withLines(3).paid().build()`) are the other daily builders.

> [!example] Where Spring and the JDK use it
> `StringBuilder`, `HttpRequest.newBuilder()`, `ProcessBuilder`, `Stream.Builder`, `Locale.Builder`, `Calendar.Builder`; Spring's `UriComponentsBuilder`, `RestClient.builder()`, `MockMvcRequestBuilders`, `ResponseEntity.status(…).header(…).body(…)`, `ProblemDetail.forStatus`, Spring Security's `HttpSecurity` is a builder (`http.build()` returns the `SecurityFilterChain`); Lombok `@Builder` generates the nested class; Kafka's `ProducerRecord` is constructed by overloads precisely because it predates builders.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Readable construction; optional parts named at the call site | A second class to maintain, roughly doubling the type's lines |
| Validation once, object never half-built, result immutable | Mutable builder instances are not thread-safe (fine: they are short-lived locals) |
| Adding an optional part is one method | Staged builders are verbose; use them only when mandatory order matters |
| Presets (directors) for common shapes | For ≤ 3 parameters a record is simpler — Builder is YAGNI there |

## Related patterns and how to tell them apart

- [[Factory Method]] — picks *which class*; Builder assembles *one complex instance*. A factory may return a builder.
- [[Abstract Factory]] — families of products; a builder is about one product's parts.
- [[Prototype]] — copies a configured instance; records with `with`-methods (`withGuests(4)`) cover most of it.
- [[Composite]] — builders often build composites (menus, documents).
- [[Immutability & Value Objects]] — the builder is the mutable phase of an immutable value's life.

## LLD problems that use it

**No problem in this vault needs one in its core**, and saying why is the skill: [[Design a Food Ordering System]] (the cart *is* the builder — it accumulates lines and `snapshot()` validates once), [[Design a Hotel Booking System]] (a reservation has four required fields, so a constructor), [[Design an LRU Cache]] (two parameters).

**Where it arrives as an extension:** [[Design a Notification System]] (a message with optional subject, attachments and locale) and [[Design a Job Scheduler]] (a job definition once trigger, retry policy, timeout and priority all become optional). Reach for it when an object has four or more optional parts or validation that spans fields — not before.

## Interview script

"A search has three mandatory fields and six optional ones with a rule between the dates, so I expose `HotelSearch.builder(city, in, out)` — mandatory parts are the builder's constructor arguments, optional ones are fluent methods, and `build()` produces an immutable record whose compact constructor holds the invariant. Callers read like a sentence and the object cannot exist invalid. For the three-field value types I use plain records; the builder is for the one type where overloads would telescope."

## Spot the misuse

```java
// snippet — three problems
class Order {
    private List<Item> items; private String coupon; private boolean paid;
    static class Builder {
        Order o = new Order();
        Builder item(Item i) { if (o.items == null) o.items = new ArrayList<>(); o.items.add(i); return this; }   // 1: builds the product in place: callers can observe a half-built Order
        Builder coupon(String c) { o.coupon = c; return this; }
        Order build() { return o; }                                                                                  // 2: no validation; build() twice returns the same mutable object
    }
}
record Point(int x, int y) { static class Builder { int x, y; Builder x(int v) { x = v; return this; } Builder y(int v) { y = v; return this; } Point build() { return new Point(x, y); } } }   // 3: a builder for two ints
```

> [!example]- The fix
> Accumulate in builder fields and create the product in `build()` with validation (`items` non-empty, coupon format); make the product immutable; delete the `Point` builder — `new Point(x, y)` is already readable.

## Related

### Prerequisites
- [[Immutability & Value Objects]] — what the builder produces
- [[Java Idioms for LLD]] — the builder idiom in one block

### Builds on this
- [[Factory Method]], [[Abstract Factory]], [[Prototype]], [[Composite]] — the neighbours above

### Problems that use it
- [[Design a Notification System]] · [[Design a Hotel Booking System]] · [[Design a Food Ordering System]]

## Personal understanding

> [!question] Explain it without the note
> Write the `HotelSearch` builder from memory, then explain where the cross-field validation lives and why it is not in the builder's setters.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can draw the structure (product, builder, optional director)
- [ ] I can name when NOT to use it (≤ 3 parameters, no cross-field rules)
- [ ] I can write a nested builder for a record in five minutes
- [ ] I can explain the staged builder trick to a colleague

## Open questions
- [ ] Should validation live in the record's compact constructor (every path) or in `build()` (builder-only)? What does each protect?
- [ ] When does Lombok's `@Builder` hide a design decision you should have made explicitly?
