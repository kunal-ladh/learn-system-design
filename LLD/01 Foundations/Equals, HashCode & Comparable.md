---
title: Equals, HashCode & Comparable
type: concept
category: Foundations
tags: [concept, foundations, java]
aliases: [equals and hashCode, Comparable vs Comparator, Object identity vs equality]
summary: "Equality is a design decision, not boilerplate: values compare by content (records give you that), entities compare by identity (an id or the reference), and nothing mutable that participates in equals may change while it sits in a HashSet or HashMap; hashCode must agree with equals, Comparable defines the one natural order and Comparator every other — get these wrong and sets lose elements, maps lose keys and sorted collections disagree with equals."
related: ["[[Immutability & Value Objects]]", "[[Java Idioms for LLD]]", "[[Object Modelling from Requirements]]", "[[Design Splitwise]]", "[[Design an LRU Cache]]", "[[Design BookMyShow]]"]
priority: high
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Equals, HashCode & Comparable

> [!abstract] In one sentence
> Decide for every class whether two instances are "the same" by content (a value — a seat id, money, a date range) or by identity (an entity — a booking, an account), implement `equals`/`hashCode` to match that decision and nothing else, keep whatever `equals` reads immutable, and treat `Comparable` as the single natural order with `Comparator`s for the rest — because hash-based collections silently break the moment these disagree.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A `Booking` class has `equals` over all fields including `status`. You put a `PENDING` booking in a `HashSet`, then confirm it (`status = CONFIRMED`). Does `set.contains(booking)` return true? What single design change makes the answer always true?

## Definition

- **`equals` contract** (from `Object`): reflexive, symmetric, transitive, consistent, and `x.equals(null)` is false. **`hashCode` contract**: equal objects have equal hash codes (the reverse need not hold); consistent while the object's `equals`-relevant state is unchanged.
- **Value semantics** — equality by content; the object has no lifecycle. Records implement this for you over all components.
- **Entity semantics** — equality by identity: the object's id (or, before it has one, the reference). State changes; identity does not.
- **`Comparable<T>`** — `compareTo` defines the *natural* order, expected to be consistent with `equals` (`compareTo == 0` ⇔ `equals`), used by `TreeSet`/`TreeMap`/`Collections.sort` by default. **`Comparator<T>`** — any other order, passed explicitly; composed with `comparing`, `thenComparing`, `reversed`.
- **Hash-based collections** (`HashMap`, `HashSet`) locate an element by `hashCode` first and `equals` second; **sorted collections** use `compareTo`/`Comparator` *only* — a `TreeSet` with a comparator that ignores a field treats two elements as duplicates even when `equals` says otherwise.

## Problem solved

Without a deliberate equality decision, classes either inherit identity equality (two `Money(500)` are "different", so a set of amounts keeps duplicates) or get an IDE-generated `equals` over every field (a mutable entity changes hash while sitting in a set and can never be found again). In LLD rounds the decision shows up as soon as you use a `Set<Seat>`, a `Map<User, Balance>`, or sort bookings: the interviewer asks "what makes two of these equal?" and expects an answer tied to the domain, not to the IDE.

## How it works

`HashMap.put(key, v)` computes `key.hashCode()`, spreads it, picks a bucket, and walks the bucket comparing `hash` then `equals`. If the key's hash changes after insertion, `get` walks the *wrong* bucket and misses; the entry is still there, unreachable, until a resize happens to rehash it somewhere else. That is the failure mode behind "my set lost an element": not corruption, misplacement.

```mermaid
flowchart TD
    q["set.contains(x)"] --> h["bucket = spread(x.hashCode()) & (n-1)"]
    h --> w["walk bucket: hash equal?<br/>then equals()?"]
    w -->|"found"| t["true"]
    w -->|"not found"| f["false"]
    m["x mutated after insert<br/>(field used by equals changed)"] -.->|"hashCode now differs"| h
    m -.->|"so the walk looks<br/>in the wrong bucket"| f
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Equals, HashCode & Comparable — How it works.excalidraw]]
> [[Equals, HashCode & Comparable — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



The rule that follows: whatever `equals` reads must not change while the object is a key or set member. Values are immutable, so they qualify by construction; entities use an immutable id.

## Example in Java

```java
import java.util.*;

record SeatId(String screen, int row, int number) implements Comparable<SeatId> {
    private static final Comparator<SeatId> NATURAL =
        Comparator.comparing(SeatId::screen).thenComparingInt(SeatId::row).thenComparingInt(SeatId::number);
    @Override public int compareTo(SeatId o) { return NATURAL.compare(this, o); }   // consistent with the record's equals
}

final class Booking {                                   // entity: identity by id, state mutates
    private final String id;
    private final SeatId seat;
    private String status = "PENDING";

    Booking(String id, SeatId seat) { this.id = Objects.requireNonNull(id); this.seat = Objects.requireNonNull(seat); }

    @Override public boolean equals(Object o) { return o instanceof Booking b && b.id.equals(id); }
    @Override public int hashCode() { return id.hashCode(); }

    void confirm() { status = "CONFIRMED"; }             // changing state never changes equality
    String status() { return status; }
    SeatId seat() { return seat; }
}

record Money(long paise) implements Comparable<Money> {
    @Override public int compareTo(Money o) { return Long.compare(paise, o.paise); }   // never paise - o.paise: overflow
}

class Demo {
    static void run() {
        Set<Booking> open = new HashSet<>();
        Booking b = new Booking("bk-1", new SeatId("S1", 4, 12));
        open.add(b);
        b.confirm();
        System.out.println(open.contains(b));            // true: equality is the id, which did not change

        TreeSet<SeatId> seats = new TreeSet<>(List.of(new SeatId("S1", 4, 12), new SeatId("S1", 4, 11)));
        System.out.println(seats.first());               // SeatId[screen=S1, row=4, number=11]

        Comparator<Booking> bySeat = Comparator.comparing(Booking::seat);      // a Comparator for an order that is not "natural"
        System.out.println(bySeat.compare(b, b));        // 0
    }
}
```

## Before/after refactor

> [!example] Before: IDE-generated equals over every field of a mutable entity
> ```java
> // snippet
> class Booking {
>     String id; SeatId seat; String status;
>     @Override public boolean equals(Object o) {
>         return o instanceof Booking b && Objects.equals(id, b.id) && Objects.equals(seat, b.seat) && Objects.equals(status, b.status);
>     }
>     @Override public int hashCode() { return Objects.hash(id, seat, status); }   // status changes -> hash changes -> set loses it
> }
> ```
> After: identity-based equality on the immutable id (the class above). The `status` field is state; it never takes part in equality. For a true value, drop the class and use a record.

## Class diagram

```mermaid
classDiagram
    class Comparable~T~ {
        <<interface>>
        +compareTo(T) int
    }
    class Comparator~T~ {
        <<interface>>
        +compare(T, T) int
    }
    class SeatId {
        <<record>>
        +screen: String
        +row: int
        +number: int
    }
    class Booking {
        -id: String
        -seat: SeatId
        -status: String
        +equals(Object) boolean
        +hashCode() int
        +confirm()
    }
    Comparable~T~ <|.. SeatId : natural order
    Booking --> SeatId : refers to
    Booking ..> Comparator~T~ : sorted with
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Equals, HashCode & Comparable — Class diagram.excalidraw]]
> [[Equals, HashCode & Comparable — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Apply value semantics to anything you would copy rather than share: ids, money, ranges, coordinates, requests. Apply identity semantics to anything with a lifecycle: bookings, orders, accounts, elevators. Do not override `equals` on classes that are never compared or hashed (services, strategies, controllers) — the default identity is right and the override is noise. Do not make `Comparable` for a type with several reasonable orders (bookings by time? by price?); give it `Comparator`s and keep the natural order undefined.

## Smells it fixes

- Elements vanishing from `HashSet`s, keys unreachable in `HashMap`s after an update.
- `TreeSet` "deduplicating" objects that `equals` considers different (comparator inconsistent with equals).
- `contains`/`remove` on a `List<Seat>` failing because `Seat` has identity equality.
- `a - b` comparators overflowing for extreme values; `Double` compared with `==`.
- Lombok `@Data` on entities (equals over all fields, including collections and lazy state).

## Interview script

"Two `SeatId`s are equal when screen, row and number match — it is a value, so a record. A `Booking` is an entity: equal when the ids match, regardless of status, so `equals` and `hashCode` use the id only and the id is final. For ordering, seats have a natural order (screen, row, number) and I make that `Comparable`; bookings have many orders — by time, by price — so I pass `Comparator`s instead. And I keep anything hashed immutable, because a mutated key is unreachable in a `HashMap`."

## Spot the violation

```java
// snippet — what goes wrong when this Expense is used as a HashMap key and later edited?
class Expense {
    String description; long paise; Set<String> among;
    @Override public boolean equals(Object o) { return o instanceof Expense e && e.description.equals(description) && e.paise == paise && e.among.equals(among); }
    @Override public int hashCode() { return Objects.hash(description, paise, among); }
    void addParticipant(String p) { among.add(p); }     // mutates a field equals depends on
}
```

> [!example]- The fix
> Give `Expense` an identity (`expenseId`) and compare on that; or make it a record with `List.copyOf(among)` in the compact constructor and return a new `Expense` from `addParticipant`. Either way, nothing that `equals` reads changes after construction.

## Related

### Prerequisites
- [[Immutability & Value Objects]] — why values are immutable and how records enforce it

### Builds on this
- [[Java Idioms for LLD]] — the one-line versions of these decisions
- [[Object Modelling from Requirements]] — deciding value versus entity when the nouns are found

### Problems that use it
- [[Design Splitwise]] — users as entities, expenses with ids, balances keyed by user
- [[Design an LRU Cache]] — keys must be immutable; a mutable key corrupts the map
- [[Design BookMyShow]] — `SeatId` as a value, `Booking` as an entity

## Personal understanding

> [!question] Explain it without the note
> Write the `equals`/`hashCode` for a `Booking` and a `SeatId` from memory, then explain why one uses the id and the other all fields.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can explain the HashMap lookup and why a mutated key is lost
- [ ] I can name when NOT to override equals
- [ ] I can write a Comparator chain with `comparing`/`thenComparing`/`reversed`
- [ ] I can explain the Comparable-consistent-with-equals rule and a case where it is violated

## Open questions
- [ ] What does `TreeSet` do with two bookings whose comparator says 0 but whose `equals` says false? Try it.
- [ ] Should `Money` of different currencies be comparable at all, or should `compareTo` throw?
