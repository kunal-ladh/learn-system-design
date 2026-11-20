---
title: Liskov Substitution Principle
type: concept
category: SOLID
tags: [concept, solid]
aliases: [LSP, Behavioural subtyping]
summary: "LSP says any code written against a supertype must keep working, unchanged, when handed any subtype — so a subtype may not strengthen preconditions, weaken postconditions, break invariants or throw new exceptions — and the famous Square-extends-Rectangle failure is the test: if a subclass has to override a method to throw or to silently change meaning, the is-a relationship is a lie and composition or a narrower interface is the fix."
related: ["[[SOLID Principles]]", "[[Composition over Inheritance]]", "[[Interface Segregation Principle]]", "[[Interfaces vs Abstract Classes]]", "[[Immutability & Value Objects]]"]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Liskov Substitution Principle

> [!abstract] In one sentence
> A subtype must be usable wherever its supertype is expected without the caller knowing or caring — same preconditions or looser, same postconditions or stronger, same invariants, no new exceptions — because polymorphism is only safe when every implementation keeps the interface's promises.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `java.util.Collections.unmodifiableList(list)` returns a `List` whose `add` throws. Is that an LSP violation? What does the `List` Javadoc say that makes the answer "no, technically"?

## Definition

Barbara Liskov's formulation: if `S` is a subtype of `T`, then objects of type `T` may be replaced with objects of type `S` without altering any desirable property of the program. In contract terms (design by contract):

| Rule | A subtype may… | A subtype may not… |
|---|---|---|
| Preconditions | accept *more* inputs | demand more than the supertype did |
| Postconditions | promise *more* (stronger result) | deliver less (weaker result, nulls, partial work) |
| Invariants | keep them | break them (Square breaking "width and height vary independently") |
| Exceptions | throw subtypes of declared exceptions | throw new unchecked surprises like `UnsupportedOperationException` |
| History | — | change state in ways the supertype forbids (mutate an "immutable") |

The compiler checks signatures. LSP is about *behaviour*, which the compiler cannot check, so it is on you.

## Problem solved

Polymorphism ([[OOP Pillars]]) lets `ParkingLot` call `vehicle.requiredSpot()` without knowing the type. That is only safe if every `Vehicle` answers the question honestly. The moment one subtype throws, returns null or mutates something unexpected, every caller needs an `instanceof` check "just for that one", and you are back to the type switches [[Open-Closed Principle]] removed. LSP is what makes interfaces trustworthy and therefore what makes OCP work.

## How it works

Treat the supertype's Javadoc (or the interface's method names, if you wrote no Javadoc) as a contract. For each override ask:

1. Does it accept everything the parent accepted? (`parent.withdraw(amount)` allowed any positive amount; `child.withdraw` rejecting amounts over 10,000 strengthens the precondition — violation.)
2. Does it do everything the parent promised? (`parent.save()` promised the row exists afterwards; `child.save()` that only logs weakens the postcondition — violation.)
3. Does it keep every invariant the parent maintained?
4. Does it throw only what the parent declared?

The three honest fixes when the answer is no: stop inheriting and *compose* the parent ([[Composition over Inheritance]]); split the interface so the subtype only implements what it can honour ([[Interface Segregation Principle]]); or make the type immutable so the invariant cannot be broken by setters ([[Immutability & Value Objects]]).

```mermaid
flowchart TD
    q1{"accepts all parent inputs?"} -->|"no"| v["LSP violation"]
    q1 -->|"yes"| q2{"delivers all parent promises?"}
    q2 -->|"no"| v
    q2 -->|"yes"| q3{"keeps parent invariants?"}
    q3 -->|"no"| v
    q3 -->|"yes"| q4{"throws only declared exceptions?"}
    q4 -->|"no"| v
    q4 -->|"yes"| ok["Safe to substitute"]
    v --> fix["Compose it, or narrow the interface"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Liskov Substitution Principle — How it works.excalidraw]]
> [[Liskov Substitution Principle — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

The classic shape problem, solved by refusing the inheritance: `Square` and `Rectangle` are siblings under an immutable `Shape`, so there is no setter to break the invariant and any `Shape` consumer is safe.

```java
import java.util.*;

sealed interface Shape permits Rectangle, Square, Circle {
    double area();
    Shape scaled(double factor);           // postcondition: returns a shape with area * factor^2
}

record Rectangle(double width, double height) implements Shape {
    public double area() { return width * height; }
    public Shape scaled(double f) { return new Rectangle(width * f, height * f); }
}

record Square(double side) implements Shape {
    public double area() { return side * side; }
    public Shape scaled(double f) { return new Square(side * f); }
}

record Circle(double radius) implements Shape {
    public double area() { return Math.PI * radius * radius; }
    public Shape scaled(double f) { return new Circle(radius * f); }
}

class AreaReport {                          // written against Shape; never needs instanceof
    static double total(List<Shape> shapes) {
        double sum = 0;
        for (Shape s : shapes) sum += s.scaled(2).area();
        return sum;
    }
}
```

Every implementation honours the `scaled` postcondition, so `AreaReport` works for a `Square` exactly as for a `Rectangle`.

## Before/after refactor

> [!example] The read-only account that "extends" a mutable one
> **Before** — an override that throws turns every `Account` caller into a minefield:
> ```java
> // snippet
> class Account { void debit(Money m) { balance = balance.minus(m); } }
> class FrozenAccount extends Account {
>     @Override void debit(Money m) { throw new UnsupportedOperationException("frozen"); }
> }
> ```
> **After** — frozen is a *state* of one account type, and the contract says so:
> ```java
> // snippet
> class Account {
>     private AccountStatus status = AccountStatus.ACTIVE;
>     /** @throws AccountFrozenException if status is FROZEN — declared, part of the contract */
>     void debit(Money m) throws AccountFrozenException {
>         if (status == AccountStatus.FROZEN) throw new AccountFrozenException();
>         balance = balance.minus(m);
>     }
> }
> ```
> Callers now know from the signature that debit can fail for business reasons; nothing is substituted behind their back. A fuller version is the [[State]] pattern.

## Class diagram

```mermaid
classDiagram
    class Shape {
        <<interface>>
        +area() double
        +scaled(double factor) Shape
    }
    class Rectangle {
        -double width
        -double height
    }
    class Square {
        -double side
    }
    class Circle {
        -double radius
    }
    class AreaReport {
        +total(List~Shape~) double
    }
    Shape <|.. Rectangle
    Shape <|.. Square
    Shape <|.. Circle
    AreaReport ..> Shape : depends on contract only
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Liskov Substitution Principle — Class diagram.excalidraw]]
> [[Liskov Substitution Principle — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Siblings, not parent-child: that is the LSP-safe way to model "a square is a kind of rectangle".

## When to apply / when not

Apply every time you write `extends` or `implements`: it is a check, not a design choice. The question is sharpest when you inherit from a class you did not write (`ArrayList`, a framework base class) — you inherit its full contract including the parts you did not read. Where LSP tells you *not* to inherit, prefer composition. The principle is deliberately strict; the pragmatic exception is a documented, *declared* partial implementation (the JDK's "optional operations" on `Collection`, with `UnsupportedOperationException` named in the Javadoc). That is legal because the contract says so, but it is a design you should not copy in an interview: declare a narrower interface instead.

## Smells it fixes

- Overrides that throw `UnsupportedOperationException` or `NotImplementedException`.
- Overrides that are empty.
- `instanceof` checks on a parameter typed as the supertype.
- A subclass that overrides a method to *not* call `super` because the parent's behaviour is wrong for it.
- Subclasses that reset or ignore fields the parent maintains.

## Interview script

You rarely say "Liskov"; you *demonstrate* it when choosing between inheritance and composition. "I'm not going to make `Truck extends Car` even though they share fields, because the lot calls `requiredSpot()` and `fits(spot)` through `Vehicle`, and a truck does not behave like a car there — they will be siblings under `Vehicle`." When an interviewer proposes an inheritance, run the four questions aloud; naming "does the subclass still honour every method of the base?" is the signal they want. Follow-up they like: "What about a `ReadOnlyCache` that extends your `LruCache`?" — answer: narrower `CacheReader` interface, not a throwing override.

## Spot the violation

```java
// snippet
class Notifier { void send(User u, String msg) { /* sends, returns normally */ } }
class SmsNotifier extends Notifier {
    @Override void send(User u, String msg) {
        if (u.phone() == null) throw new IllegalArgumentException("no phone");   // new precondition
        if (msg.length() > 160) msg = msg.substring(0, 160);                     // weaker postcondition
        sms.send(u.phone(), msg);
    }
}
```

Callers holding a `Notifier` cannot know that users without phones blow up or that long messages are silently cut. Fix: make capability explicit — `boolean canReach(User u)` on the interface, callers check it; and either declare truncation in the contract or reject long messages uniformly. The channel list in [[Design a Notification System]] uses `supports(user)` for exactly this reason.

## Related

### Prerequisites
- [[SOLID Principles]]
- [[OOP Pillars]]

### Builds on this
- [[Composition over Inheritance]] — the usual fix
- [[Interface Segregation Principle]] — the other usual fix
- [[Immutability & Value Objects]] — removes the setter-driven invariant breaks
- [[Interfaces vs Abstract Classes]] — choosing a supertype whose contract you can honour
- [[Exceptions Design]] — declaring failure as part of the contract

### Problems that use it
- [[Design a Parking Lot]]
- [[Design a Notification System]]
- [[Design an LRU Cache]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the four contract rules (pre, post, invariant, exceptions)
- [ ] I can explain why Square extends Rectangle fails and how records fix it
- [ ] I can name when a declared partial implementation is acceptable
- [ ] I have caught three LSP breaks in code review or practice without hints
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] In my codebase, which overrides throw `UnsupportedOperationException` — and which interface should they have implemented instead?
- [ ] How does LSP apply to REST API versioning (a v2 that is a "subtype" of v1)?
