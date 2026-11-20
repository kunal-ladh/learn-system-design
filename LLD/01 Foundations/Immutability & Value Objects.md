---
title: Immutability & Value Objects
type: concept
category: Foundations
tags: [concept, foundations]
aliases: [Value objects, Immutable objects, Records as value objects]
summary: "A value object is defined by its fields rather than an identity (two Money(500, INR) are the same thing), and making it immutable — final fields, no setters, operations that return new instances, defensive copies of collections — removes aliasing bugs, makes it safe to share across threads and use as a map key, and in Java 21 is one line with a record plus a compact constructor for validation."
related: ["[[Equals, HashCode & Comparable]]", "[[OOP Pillars]]", "[[Builder]]", "[[Thread-Safe Class Design]]", "[[Generics for LLD]]"]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Immutability & Value Objects

> [!abstract] In one sentence
> Model the things that are *what they are* rather than *who they are* — money, a date range, a seat position, a plate number — as immutable value objects, so that equality is by content, sharing is free, concurrency is a non-issue and an invalid value cannot exist because the constructor refused it.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A `record Order(String id, List<LineItem> items)` is "immutable" — yet a caller can still corrupt it after construction. How, and what one line in the record fixes it?

## Definition

An **entity** has an identity that persists while its fields change: `Account 4711` is the same account after a deposit. A **value object** has no identity: `Money(500, INR)` is interchangeable with any other `Money(500, INR)`; you never ask "which one". Value objects should be **immutable**: all fields `final`, no mutators, every "change" returns a new instance, any mutable component (collection, array, `Date`) defensively copied in and out. Java `record` (Java 16+) gives you the fields, constructor, accessors, `equals`, `hashCode` and `toString`; you add validation in a compact constructor and operations as methods.

## Problem solved

Mutable values are shared by reference, and a shared mutable thing is a bug waiting for its second owner. A `Money` with a setter passed to `applyDiscount` comes back changed and the caller's total is silently wrong. A mutable `DateRange` used as a `HashMap` key is mutated and the entry vanishes. Two threads add to the same mutable `Money`. Each bug is an *aliasing* bug, and each disappears when the object cannot change. Immutability also kills a class of invariant bugs: validate once in the constructor and the object is valid for life — no "is it initialised yet" states, no setter order dependencies.

## How it works

1. Decide entity or value: does the domain ever ask "is this the *same one*"? If no, it is a value.
2. Make it a `record`. Put validation in the compact constructor (`if (paise < 0) throw …`). Normalise there too (`currency = currency.toUpperCase()`).
3. For a collection component, copy in the compact constructor: `items = List.copyOf(items)`. `List.copyOf` returns an unmodifiable list and rejects nulls, which is usually what you want.
4. Express operations as methods returning new instances: `Money plus(Money)`, `DateRange overlaps(DateRange)`.
5. For entities, keep *identity* mutable but hold *values* immutable: an `Account` has a `Money balance` that is replaced, not mutated.
6. Primitive obsession check: if a `String` or `long` carries a unit or a rule (money, email, plate, percentage), wrap it. The type then carries the rule everywhere.

```mermaid
flowchart LR
    a["Money(500, INR)"] -->|"plus(Money(200, INR))"| b["new Money(700, INR)"]
    a -->|"still"| a2["Money(500, INR)<br/>unchanged, safe to share"]
    c["Money(500, USD)"] -->|"plus(Money(200, INR))"| err["IllegalArgumentException<br/>currency mismatch"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Immutability & Value Objects — How it works.excalidraw]]
> [[Immutability & Value Objects — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

`Money` and `SeatRange` as records with validation, normalisation, defensive copies and arithmetic that cannot produce an invalid value.

```java
import java.util.*;

record Money(long paise, String currency) {
    Money {                                                     // compact constructor: validate + normalise
        if (paise < 0) throw new IllegalArgumentException("negative money");
        Objects.requireNonNull(currency, "currency");
        currency = currency.toUpperCase();
    }
    static Money inr(long paise) { return new Money(paise, "INR"); }
    Money plus(Money o) {
        requireSameCurrency(o);
        return new Money(paise + o.paise, currency);
    }
    Money minus(Money o) {
        requireSameCurrency(o);
        return new Money(paise - o.paise, currency);           // constructor rejects a negative result
    }
    Money percent(int pct) { return new Money(Math.round(paise * pct / 100.0), currency); }
    private void requireSameCurrency(Money o) {
        if (!currency.equals(o.currency)) throw new IllegalArgumentException("currency mismatch");
    }
}

record Seat(char row, int number) {
    Seat {
        if (row < 'A' || row > 'Z' || number < 1) throw new IllegalArgumentException("bad seat");
    }
}

record Booking(String id, List<Seat> seats, Money total) {
    Booking {
        seats = List.copyOf(seats);                             // defensive copy; caller's list cannot leak in
        if (seats.isEmpty()) throw new IllegalArgumentException("no seats");
    }
    Booking withExtra(Seat s, Money price) {                    // "change" = new instance
        List<Seat> more = new ArrayList<>(seats);
        more.add(s);
        return new Booking(id, more, total.plus(price));
    }
}

class Demo {
    static boolean sameValue() {
        return Money.inr(500).equals(new Money(500, "inr"));    // true: value equality, normalised
    }
}
```

Note `Booking` has an `id` — it is an entity in the domain, but modelled here as an immutable snapshot, which is often the right choice for things you pass around and persist.

## Before/after refactor

> [!example] Primitive obsession in a transfer API
> **Before** — amounts are `double`, currencies are `String`, and nothing stops a USD amount being added to an INR balance or a negative "deposit":
> ```java
> // snippet
> void transfer(String from, String to, double amount, String currency) {
>     accounts.get(from).balance -= amount;
>     accounts.get(to).balance += amount;        // float arithmetic on money, no currency check
> }
> ```
> **After** — `Money` carries the unit and the rules; the signature documents itself:
> ```java
> // snippet
> void transfer(AccountId from, AccountId to, Money amount) {
>     accounts.get(from).debit(amount);           // Money.minus rejects negatives and currency mismatch
>     accounts.get(to).credit(amount);
> }
> ```
> `AccountId` is a one-field record too: it stops `transfer(to, from, …)` argument swaps from compiling when the two ids have different types (`CustomerId` vs `AccountId`).

## Class diagram

```mermaid
classDiagram
    class Money {
        <<record>>
        -long paise
        -String currency
        +plus(Money) Money
        +minus(Money) Money
        +percent(int) Money
    }
    class Seat {
        <<record>>
        -char row
        -int number
    }
    class Booking {
        <<record>>
        -String id
        -List~Seat~ seats
        -Money total
        +withExtra(Seat, Money) Booking
    }
    Booking "1" *-- "1..many" Seat
    Booking "1" *-- "1" Money
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Immutability & Value Objects — Class diagram.excalidraw]]
> [[Immutability & Value Objects — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Apply to everything that is a quantity, identifier, coordinate, range, name or configuration: money, dates, seat positions, plate numbers, email addresses, policies. Apply to events and messages (an event that happened cannot change). Apply to anything used as a map key or set element — a mutable key is a corrupted collection. Do not force immutability on large, long-lived entities that change thousands of times (an elevator's current floor, a cache's entries): copying on every change is wasteful and the identity *is* the point. There, keep the entity mutable but guarded ([[Thread-Safe Class Design]]) and keep its *components* immutable. Do not use records for JPA entities — they need a no-arg constructor and mutable state.

## Smells it fixes

- Setters on things that have no lifecycle (`money.setAmount`).
- `double` for money; `String` for ids, currencies, emails.
- Defensive `new ArrayList<>(x.getItems())` sprinkled at call sites because nobody trusts the getter.
- Methods that "fix up" an object after construction (`init()`, `validate()` called separately).
- `synchronized` on objects that would not need it if they were immutable.

## Interview script

Introduce value objects while listing entities: "`Money`, `Seat` and `TimeSlot` are value objects — records, immutable, validated in the constructor — so I can pass them around and use them as map keys without worrying about aliasing. `Booking` and `Show` are entities with ids." Interviewers check that you distinguish the two and that money is not a `double`. Follow-ups: "How do you change a booking's seats?" (return a new `Booking` or keep `Booking` an entity with guarded mutation), "What about thread safety?" (immutable values need none; the entity that holds them needs a lock or a CAS — see [[Atomics & CAS]]).

## Spot the violation

```java
// snippet
record Show(String id, List<Seat> available) {}
Show s = new Show("S1", seats);
seats.clear();                       // the record now has an empty available list
s.available().add(new Seat('A', 1)); // and callers can mutate through the accessor
```

Fix: `Show { available = List.copyOf(available); }` in a compact constructor. `List.copyOf` makes both the leak-in and the leak-out impossible. If callers need to modify, give them `withAvailable(...)` returning a new record.

## Related

### Prerequisites
- [[OOP Pillars]]

### Builds on this
- [[Equals, HashCode & Comparable]] — value equality done right (records give it to you)
- [[Builder]] — constructing large immutable objects readably
- [[Thread-Safe Class Design]] — immutability as the cheapest concurrency strategy
- [[Generics for LLD]] — typed ids and generic value wrappers
- [[Memento]] — snapshots are value objects

### Problems that use it
- [[Design BookMyShow]]
- [[Design Splitwise]]
- [[Design a Hotel Booking System]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the entity vs value distinction in one sentence
- [ ] I can write a validated, normalised record with a defensive copy from memory
- [ ] I can name when NOT to make something immutable
- [ ] I have used value objects in three designs without hints
- [ ] I can explain why a mutable map key breaks a HashMap in two minutes

## Open questions
- [ ] Which `double` amounts and `String` ids in my current service would become records first, and what bugs would that have prevented?
- [ ] How do records interact with Jackson and JPA in my stack — where do I still need a mutable DTO?
