---
title: Template Method
type: pattern
category: Behavioral
tier: recognise
tags: [pattern, behavioral, recognise]
aliases: [Template Method pattern, Algorithm skeleton, Hook methods]
summary: "Template Method fixes the skeleton of an algorithm in a base-class method (validate → authorise → execute → record) and lets subclasses fill in the steps that vary through abstract or hook methods — a payment processor per method, a game loop per game, a report per format — so the sequence is written once and cannot be reordered by a subclass; recognise it in JDK and Spring base classes, and in your own designs prefer the Strategy form (steps as injected functions) unless subclassing is already the structure."
related: ["[[Design Patterns Overview]]", "[[Strategy]]", "[[Composition over Inheritance]]", "[[Interfaces vs Abstract Classes]]", "[[Design Tic Tac Toe]]", "[[Design Snake and Ladder]]", "[[Design a Food Ordering System]]"]
priority: medium
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Template Method

> [!abstract] In one sentence
> Write the invariant sequence once as a `final` method in a base class — `process()` calls `validate()`, `authorise()`, `execute()`, `record()` in that order — and leave the varying steps abstract (or as hooks with defaults) for subclasses to fill in; it guarantees the order and shares the glue, at the price of inheritance, which is why the same idea done with injected functions ([[Strategy]]) is what you reach for in a design of your own.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A board game loop is "initialise, then repeat (next player, read move, validate, apply, check end) until done, then announce". Which steps are the same for tic-tac-toe, snake-and-ladder and chess, and which three vary? Would you subclass a `Game` or inject three functions — and what decides?

## Intent

Define the skeleton of an algorithm in an operation, deferring some steps to subclasses; subclasses redefine certain steps without changing the algorithm's structure.

## Problem it solves (the smell)

Three processors (UPI, card, wallet) each with their own `process()` that validates, authorises, executes and records — the same sequence copied three times, with one of them forgetting to record on failure. Or a base class whose subclasses override `process()` wholesale and reorder the steps. The template method owns the sequence; subclasses own only the steps.

## Structure

```mermaid
classDiagram
    class PaymentProcessor {
        <<abstract>>
        +process(payment) Receipt
        #validate(payment)
        #authorise(payment) String
        #execute(payment, authRef) String
        #record(payment, ref)
        #onFailure(payment, error)
    }
    class UpiProcessor
    class CardProcessor
    PaymentProcessor <|-- UpiProcessor
    PaymentProcessor <|-- CardProcessor
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Template Method — Structure.excalidraw]]
> [[Template Method — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **AbstractClass** (the template method plus abstract primitive operations and optional hooks), **ConcreteClass** (fills the steps). The template method is `final`; hooks have default (often empty) bodies.

## Java implementation

```java
import java.util.*;

record Payment(String id, long paise, String method) {}
record Receipt(String paymentId, String ref) {}

abstract class PaymentProcessor {                                   // the skeleton, closed to reordering
    final List<String> audit = new ArrayList<>();

    public final Receipt process(Payment p) {
        validate(p);
        String auth = authorise(p);
        try {
            String ref = execute(p, auth);
            record(p, ref);
            return new Receipt(p.id(), ref);
        } catch (RuntimeException e) {
            onFailure(p, e);                                            // a hook: subclasses may override, default logs
            throw e;
        }
    }

    protected void validate(Payment p) { if (p.paise() <= 0) throw new IllegalArgumentException("amount"); }   // shared default step
    protected abstract String authorise(Payment p);                     // primitive operations: must be provided
    protected abstract String execute(Payment p, String authRef);
    protected void record(Payment p, String ref) { audit.add(p.id() + "->" + ref); }
    protected void onFailure(Payment p, RuntimeException e) { audit.add(p.id() + " failed: " + e.getMessage()); }
}

final class UpiProcessor extends PaymentProcessor {
    @Override protected void validate(Payment p) { super.validate(p); if (p.paise() > 10_000_000) throw new IllegalArgumentException("UPI limit"); }
    @Override protected String authorise(Payment p) { return "upi-auth-" + p.id(); }
    @Override protected String execute(Payment p, String auth) { return "upi-txn-" + auth.hashCode(); }
}

final class CardProcessor extends PaymentProcessor {
    @Override protected String authorise(Payment p) { return "3ds-" + p.id(); }
    @Override protected String execute(Payment p, String auth) { if (p.paise() == 1300) throw new IllegalStateException("declined"); return "card-txn-" + auth; }
}

class Demo {
    static void run() {
        PaymentProcessor upi = new UpiProcessor(), card = new CardProcessor();
        System.out.println(upi.process(new Payment("p1", 50_000, "upi")));
        try { card.process(new Payment("p2", 1300, "card")); } catch (IllegalStateException e) { System.out.println(card.audit); }   // [p2 failed: declined]
    }
}
```

The composition form of the same skeleton — the steps are functions passed in, no subclassing, and the processor can be assembled per payment method at wiring time:

```java
import java.util.*;
import java.util.function.*;

record Payment(String id, long paise) {}

final class PaymentPipeline {
    private final Consumer<Payment> validate; private final Function<Payment, String> authorise;
    private final BiFunction<Payment, String, String> execute; private final BiConsumer<Payment, String> record;
    PaymentPipeline(Consumer<Payment> validate, Function<Payment, String> authorise, BiFunction<Payment, String, String> execute, BiConsumer<Payment, String> record) {
        this.validate = validate; this.authorise = authorise; this.execute = execute; this.record = record;
    }
    String process(Payment p) {                                      // the same fixed order, steps injected
        validate.accept(p);
        String ref = execute.apply(p, authorise.apply(p));
        record.accept(p, ref);
        return ref;
    }
    static PaymentPipeline upi(List<String> audit) {
        return new PaymentPipeline(p -> { if (p.paise() <= 0) throw new IllegalArgumentException(); }, p -> "upi-auth-" + p.id(),
                                   (p, a) -> "upi-txn-" + a.hashCode(), (p, r) -> audit.add(p.id() + "->" + r));
    }
}
```

## A real example from fintech/backend

Every "processor" base class in a payments code base; batch job frameworks (`read → process → write` with hooks `beforeStep`/`afterStep`); partner-integration base classes (`buildRequest → sign → send → parseResponse → mapErrors`) where only `buildRequest` and `parseResponse` vary per partner.

> [!example] Where Spring and the JDK use it
> `java.util.AbstractList`/`AbstractMap` (implement `get`/`size` and the rest comes free), `InputStream.read(byte[])` calling the abstract `read()`, `Thread.run`; Spring: `AbstractApplicationContext.refresh()` (the canonical template with hooks `postProcessBeanFactory`, `onRefresh`), `JdbcTemplate`'s callbacks, `AbstractController`, Spring Batch `Tasklet`/`ItemProcessor` steps, `WebSecurityConfigurerAdapter` (removed in 6, precisely because templates by inheritance aged badly).

## Trade-offs

| You gain | You sacrifice |
|---|---|
| The sequence written once and un-reorderable (`final`) | Inheritance: one base per family, fragile base class, no composing two templates |
| Shared defaults with per-subclass overrides | Hooks multiply ("beforeX", "afterX") until the base is a framework |
| Easy to read when the hierarchy already exists | Testing a step means subclassing in the test |

## Related patterns and how to tell them apart

- [[Strategy]] — same goal via composition; the steps are objects/functions. Prefer it for new designs ([[Composition over Inheritance]]).
- [[Factory Method]] — a template method whose varying step is "create the product".
- [[Chain of Responsibility]] — a sequence where handlers may stop; a template's steps always run in order.

## LLD problems that use it

**In the design:** [[Design Stack Overflow]] (the abstract `Post` owns voting and commenting; `Question` and `Answer` add only their own parts) and, at its smallest, [[Design Chess]] (`Piece.show()` is fixed and calls the abstract `symbol()`).

**Recognised:** [[Design Tic Tac Toe]] and [[Design Snake and Ladder]] share a game-loop shape that a base class could own. **Deliberately left out:** [[Design a Job Scheduler]] — jobs are closures composed in, not subclasses of a base job; composition beats the template whenever the varying step is the whole behaviour.

## Interview script

"All three processors validate, authorise, execute and record in that order, so the order lives in one `final process()` and each processor fills `authorise` and `execute`. If I were writing it fresh I would inject those two as functions instead of subclassing — same skeleton, no hierarchy — but when an existing base class is the structure, this is the honest name for it." Say "template method" and "I would rather compose" in the same breath.

## Spot the misuse

```java
// snippet
abstract class Processor {
    void process(Payment p) { validate(p); execute(p); record(p); }           // not final: a subclass can reorder or skip steps
}
class FastProcessor extends Processor {
    @Override void process(Payment p) { execute(p); }                        // and does: validation and audit gone
    @Override void beforeValidate(Payment p) {} @Override void afterRecord(Payment p) {}   // hook sprawl
}
```

> [!example]- The fix
> `final void process(...)`; two abstract steps and one hook at most; or the pipeline form with injected functions.

## Related

### Prerequisites
- [[Interfaces vs Abstract Classes]] — when an abstract base is justified

### Builds on this
- [[Strategy]], [[Factory Method]], [[Chain of Responsibility]] — the neighbours above
- [[Composition over Inheritance]] — why the pipeline form is preferred

### Problems that use it
- [[Design Tic Tac Toe]] · [[Design Snake and Ladder]] · [[Design a Food Ordering System]]

## Personal understanding

> [!question] Explain it without the note
> Write the processor skeleton and its pipeline twin from memory, then state the one reason you would choose inheritance.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can recognise it in `AbstractApplicationContext.refresh()` and `AbstractList`
- [ ] I can name when NOT to use it (new designs → Strategy/pipeline)
- [ ] I can convert a template to injected steps in five minutes

## Open questions
- [ ] When steps need to share intermediate state (auth ref → execute), is a context object or method parameters cleaner in the pipeline form?
