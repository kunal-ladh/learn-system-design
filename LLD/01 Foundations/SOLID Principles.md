---
title: SOLID Principles
type: concept
category: SOLID
tags: [concept, solid]
aliases: [SOLID]
summary: "SOLID is five rules about where change should land — one reason to change per class (SRP), extend without editing (OCP), subtypes honour the supertype's contract (LSP), clients see only the methods they need (ISP), policy depends on abstractions not details (DIP) — and in an LLD round they are the justification you attach to every interface and every split, not a checklist to recite."
related: ["[[Single Responsibility Principle]]", "[[Open-Closed Principle]]", "[[Liskov Substitution Principle]]", "[[Interface Segregation Principle]]", "[[Dependency Inversion Principle]]", "[[Design Patterns Overview]]"]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# SOLID Principles

> [!abstract] In one sentence
> SOLID is five answers to one question — "when a requirement changes, how many classes do I have to open?" — and the design that scores in an interview is the one where the answer is "one, and it is the one you would expect".

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A `PaymentService` has `if (method == UPI) ... else if (method == CARD) ...`. Which *two* of the five principles does adding `NETBANKING` violate, and which single refactor fixes both?

## Definition

| Letter | Principle | The rule in one line | The question it answers |
|---|---|---|---|
| S | [[Single Responsibility Principle]] | a class has one reason to change | who asks for changes to this class? |
| O | [[Open-Closed Principle]] | add behaviour by adding code, not editing it | what does a new variant cost? |
| L | [[Liskov Substitution Principle]] | a subtype must work wherever the supertype is expected | can I trust the interface? |
| I | [[Interface Segregation Principle]] | no client depends on methods it does not call | what does a caller see? |
| D | [[Dependency Inversion Principle]] | high-level policy depends on abstractions, details depend on them too | which direction do the arrows point? |

They are not independent. OCP is usually *achieved* by DIP (depend on an interface) plus LSP (the implementations are safe to swap). ISP is SRP applied to interfaces. Most "apply SOLID" refactors are the same move seen from five angles: find the axis of change, put an interface on it, inject the implementation.

## Problem solved

Each principle names a specific way a design rots. SRP fights the god class that every feature touches. OCP fights the `switch` that grows a case per release. LSP fights the subclass that throws `UnsupportedOperationException`. ISP fights the forty-method interface that forces every implementation to stub thirty. DIP fights the service that does `new RazorpayClient()` and so cannot be tested or swapped. Together they describe a codebase where a change request maps to a small, predictable set of files.

## How it works

The derivation you can run in an interview, in order:

1. List the *axes of change* the requirements imply ("pricing may change", "new vehicle types", "new notification channels"). Each axis is a candidate interface. That is OCP.
2. For each interface, keep the method set to what *one* caller needs. That is ISP.
3. Make the class that orchestrates (`ParkingLot`, `OrderService`) take those interfaces in its constructor. That is DIP.
4. Check each implementation keeps the interface's promises — same preconditions, no surprise exceptions, no weaker results. That is LSP.
5. Look at every remaining class and ask "who would ask for a change here?" If two different stakeholders would, split. That is SRP.

```mermaid
flowchart TD
    req["Requirement: 'pricing may change'"] --> axis["Axis of change found"]
    axis --> iface["Put an interface on it<br/>(OCP)"]
    iface --> narrow["Keep it to what one caller needs<br/>(ISP)"]
    narrow --> inject["Inject it into the orchestrator<br/>(DIP)"]
    inject --> contract["Every impl honours the contract<br/>(LSP)"]
    contract --> split["Each class: one reason to change<br/>(SRP)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[SOLID Principles — How it works.excalidraw]]
> [[SOLID Principles — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

One tiny design that satisfies all five, so you can point at each line and name the principle.

```java
import java.util.*;

record Money(long paise) {
    Money plus(Money o) { return new Money(paise + o.paise); }
}

interface FeePolicy {                                   // OCP + DIP: the axis of change is an interface
    Money fee(long minutesParked);
}

class HourlyFee implements FeePolicy {                  // LSP: never throws, never returns null
    private final long perHourPaise;
    HourlyFee(long perHourPaise) { this.perHourPaise = perHourPaise; }
    public Money fee(long minutes) { return new Money(((minutes + 59) / 60) * perHourPaise); }
}

class FlatFee implements FeePolicy {
    private final Money flat;
    FlatFee(Money flat) { this.flat = flat; }
    public Money fee(long minutes) { return flat; }
}

interface ReceiptPrinter { void print(String ticketId, Money amount); }   // ISP: one method, one client

class ExitGate {                                        // SRP: it settles exits, nothing else
    private final FeePolicy policy;
    private final ReceiptPrinter printer;
    ExitGate(FeePolicy policy, ReceiptPrinter printer) { // DIP: depends on abstractions only
        this.policy = policy;
        this.printer = printer;
    }
    Money settle(String ticketId, long minutesParked) {
        Money due = policy.fee(minutesParked);
        printer.print(ticketId, due);
        return due;
    }
}
```

Adding weekend pricing is a new `FeePolicy` class and a wiring change; `ExitGate` is not opened.

## Before/after refactor

> [!example] The payment switch
> **Before** — every new method opens `PaymentService` (OCP) and the class grows a reason to change per method (SRP):
> ```java
> // snippet
> class PaymentService {
>     void pay(Order o, String method) {
>         if (method.equals("UPI")) { /* upi flow */ }
>         else if (method.equals("CARD")) { /* card flow */ }
>     }
> }
> ```
> **After** — the axis of change is an interface; the service depends on it and on a registry, not on the variants:
> ```java
> // snippet
> interface PaymentMethod { Receipt pay(Order o); }
> class PaymentService {
>     private final Map<String, PaymentMethod> methods;      // injected, e.g. a Spring Map of beans
>     PaymentService(Map<String, PaymentMethod> methods) { this.methods = methods; }
>     Receipt pay(Order o, String method) {
>         PaymentMethod m = methods.get(method);
>         if (m == null) throw new IllegalArgumentException("unknown method " + method);
>         return m.pay(o);
>     }
> }
> ```
> This is the [[Strategy]] pattern; SOLID is the *why*, the pattern is the *shape*.

## Class diagram

```mermaid
classDiagram
    class FeePolicy {
        <<interface>>
        +fee(long minutes) Money
    }
    class ReceiptPrinter {
        <<interface>>
        +print(String id, Money amount) void
    }
    class ExitGate {
        -FeePolicy policy
        -ReceiptPrinter printer
        +settle(String id, long minutes) Money
    }
    FeePolicy <|.. HourlyFee
    FeePolicy <|.. FlatFee
    ExitGate --> FeePolicy : depends on
    ExitGate --> ReceiptPrinter : depends on
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[SOLID Principles — Class diagram.excalidraw]]
> [[SOLID Principles — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



The arrows all point *from* the orchestrator *to* abstractions; no arrow points at a concrete class. That picture is DIP.

## When to apply / when not

Apply SOLID at the *seams you expect to move*. Do not pre-emptively interface every class: an interface with one implementation and no test double is YAGNI, and an interviewer who sees `IParkingLot`, `IParkingFloor`, `IParkingSpot` will ask what each buys. The honest answer is usually "nothing yet". Interfaces earn their place on the axes you named in step 1 — pricing, allocation, notification, payment — and on anything you would mock in a test.

## Smells it fixes

- God class (`ParkingLotManager` with 40 methods) — SRP.
- Growing `switch`/`if-else` on a type or string — OCP.
- `UnsupportedOperationException` in an override — LSP.
- Empty method bodies in implementations — ISP.
- `new ConcreteCollaborator()` inside a constructor — DIP.

## Interview script

Never say "I'm applying SOLID". Say the consequence: "Pricing is the thing most likely to change, so I'm putting it behind `FeePolicy` and injecting it — new pricing is a new class, the gate never changes." That sentence carries OCP and DIP and the interviewer hears both. When asked "why the interface?", answer with the axis of change and the test double; when asked "isn't this over-engineered?", be willing to collapse an interface that has no second implementation. Interviewers check that you can *justify* each abstraction in one sentence and *remove* the ones you cannot.

## Spot the violation

```java
// snippet
class ReadOnlyLedger extends Ledger {
    @Override void post(Entry e) { throw new UnsupportedOperationException(); }
}
```

An `LSP` break: any code holding a `Ledger` can no longer call `post` safely. Fix: do not inherit; expose a narrower interface the read-only view actually honours.

```java
// snippet
interface LedgerReader { List<Entry> entries(); }
interface Ledger extends LedgerReader { void post(Entry e); }
class ReadOnlyView implements LedgerReader { /* only what it can promise */ }
```

That fix is also ISP (callers that only read depend on `LedgerReader`).

## Related

### Prerequisites
- [[OOP Pillars]]

### Builds on this
- [[Single Responsibility Principle]]
- [[Open-Closed Principle]]
- [[Liskov Substitution Principle]]
- [[Interface Segregation Principle]]
- [[Dependency Inversion Principle]]
- [[Design Patterns Overview]] — the shapes that SOLID refactors converge on
- [[Cohesion & Coupling]] — the metrics SOLID improves

### Problems that use it
- [[Design a Rate Limiter]]
- [[Design a Parking Lot]]
- [[Design a Notification System]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state each principle as a question about change
- [ ] I can run the five-step derivation on a fresh problem
- [ ] I can name when an interface is NOT justified
- [ ] I have refactored three switches into strategies without hints
- [ ] I can justify every abstraction in a design in one sentence each

## Open questions
- [ ] Which interfaces in my current service have exactly one implementation and no test double — and which of them are still justified?
- [ ] Is "one reason to change" measurable in my code by who files the tickets?
