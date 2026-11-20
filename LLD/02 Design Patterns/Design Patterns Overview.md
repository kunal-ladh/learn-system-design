---
title: Design Patterns Overview
type: guide
category: Patterns
tags: [guide, patterns, lld]
aliases: [Patterns overview, Pattern recognition table, Which pattern when, Patterns to skip]
summary: "The twenty-two GoF patterns sorted into what to code fluently (Singleton, Factory Method, Builder, Adapter, Decorator, Strategy, Observer, State, Chain of Responsibility, Command), what to recognise (Abstract Factory, Facade, Proxy, Composite, Template Method, Iterator) and what to skip for SDE-2 loops (Prototype, Bridge, Flyweight, Mediator, Memento, Visitor), with the recognition table from smell to pattern, the one-sentence justification shape, and the rule that a pattern you cannot justify is one you remove."
related: ["[[Strategy]]", "[[Observer]]", "[[State]]", "[[Chain of Responsibility]]", "[[Command]]", "[[Decorator]]", "[[Factory Method]]", "[[Builder]]", "[[Singleton]]", "[[Adapter]]", "[[8-Week LLD Plan]]", "[[Red Flags & Golden Phrases]]"]
created: 2026-11-10
updated: 2026-11-10
---

# Design Patterns Overview

> [!abstract] In one sentence
> A pattern is a named answer to a specific smell — a growing `switch` on type, a constructor with eight parameters, a class that must notify strangers, behaviour that depends on a lifecycle — so learn the ten that answer the smells LLD problems actually contain, recognise six more when you see them in Spring and the JDK, skip the rest, and introduce any of them in an interview with the sentence "I'm using X for Y because Z changes independently".

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A notification system must send SMS, email and push; subscribers register for events; messages need retry and logging wrappers. Which three patterns, and which fourth one would be over-engineering?

## The tiers

| Tier | Patterns | What "knowing" means |
|---|---|---|
| **Code fluently** | [[Singleton]], [[Factory Method]], [[Builder]], [[Adapter]], [[Decorator]], [[Strategy]], [[Observer]], [[State]], [[Chain of Responsibility]], [[Command]] | write it in five minutes from the smell, with the modern Java shape (interfaces, lambdas, records, enums) |
| **Recognise** | [[Abstract Factory]], [[Facade]], [[Proxy]], [[Composite]], [[Template Method]], [[Iterator]] | name it when you see it, know one JDK/Spring example, use it when a problem is shaped for it (file system → Composite) |
| **Skip** | [[Prototype]], [[Bridge]], [[Flyweight]], [[Mediator]], [[Memento]] (except for undo), [[Visitor]] | one paragraph of recognition; never introduce them in an SDE-2 round unless the interviewer does |

The tiers follow what shows up in Indian product-company loops (Flipkart, PhonePe, Cred, Razorpay, Swiggy, Amazon India, Atlassian, Uber): the first ten appear in nearly every problem in [[8-Week LLD Plan]]; the middle six appear in follow-ups; the last six appear in textbooks.

## Recognition table — smell to pattern

| You see (the smell) | Reach for | Not for |
|---|---|---|
| a `switch`/`if` ladder on a *type* or *mode* that keeps growing (pricing kinds, dice kinds, eviction kinds) | [[Strategy]] | a ladder on *state* → State |
| behaviour that depends on where an entity is in its lifecycle; illegal transitions | [[State]] | two states → a boolean or an enum |
| one event, many interested parties that come and go | [[Observer]] | one fixed listener → a direct call |
| a request that several handlers might process in turn (log levels, denominations, middleware) | [[Chain of Responsibility]] | a fixed sequence of all steps → a pipeline/loop |
| operations that must be queued, undone, replayed, scheduled | [[Command]] | a single method call with no history |
| adding responsibilities to an object at runtime, in combinations (retry + log + metrics) | [[Decorator]] | a fixed combination → one class |
| an interface you do not control must look like the one you do (gateways, SDKs) | [[Adapter]] | your own class → change it |
| many optional parts, validation only at the end (requests, queries, configs) | [[Builder]] | ≤ 3 parameters → a record |
| the caller must not know which concrete class it gets (vehicle from a string, parser from a content type) | [[Factory Method]] | one concrete class → `new` |
| exactly one instance per process with global access (config, connection pool) | [[Singleton]] | "it's convenient" → inject one instance |
| a part–whole tree treated uniformly (folders and files, comment threads, menus) | [[Composite]] | a flat list |
| a simple entry point over a messy subsystem | [[Facade]] | one class already |
| access control, laziness, caching or remoting in front of an object, same interface | [[Proxy]] | adding behaviour the caller wants → Decorator |
| an algorithm skeleton with steps that vary per subclass | [[Template Method]] | varying steps as objects → Strategy |
| traversal of a structure without exposing it | [[Iterator]] | a `List` → `Iterable` for free |
| families of related products that must match (UI toolkits, DB driver sets) | [[Abstract Factory]] | one product → Factory Method |
| snapshot and restore of an object's state | [[Memento]] | undo as inverse commands → Command |
| many-to-many object chatter routed through one hub | [[Mediator]] | an event bus → Observer |
| sharing immutable intrinsic state among many objects | [[Flyweight]] | caching values → a map |
| an operation across a class hierarchy without touching it | [[Visitor]] | a sealed interface + switch |
| two dimensions of variation (shape × renderer) | [[Bridge]] | one dimension → Strategy |
| copying a configured object | [[Prototype]] | records with `with`-methods |

## How to introduce a pattern in a design

The sentence shape is fixed: *"I'm using **Strategy** for **spot allocation** because **nearest-first will become cheapest-first** and the lot should not change."* Pattern, the thing it applies to, the change it isolates. Then draw the interface. Never say "I'll use the Strategy pattern" without the "because"; never list patterns before the model exists ([[Object Modelling from Requirements]]). Two patterns justified score higher than five named; the interviewer's form has a row called "pattern judgement", not "pattern count" ([[LLD Interview Rubric]]).

Say what you are *not* using, once: "I'm not making the spot a State object — free/occupied is a CAS-guarded reference; State would pay off only when reservations add a third state." That sentence proves the judgement the row grades.

```mermaid
flowchart TD
    s["smell on the board"] --> t{"what varies?"}
    t -->|"an algorithm or rule"| strat["Strategy"]
    t -->|"behaviour by lifecycle stage"| st["State"]
    t -->|"who must be told"| obs["Observer"]
    t -->|"which handler takes it"| cor["Chain of Responsibility"]
    t -->|"an action over time: undo, queue"| cmd["Command"]
    t -->|"extra behaviour around a call"| dec["Decorator"]
    t -->|"which concrete class is created"| fac["Factory Method / Builder"]
    t -->|"a foreign interface"| ad["Adapter"]
    strat --> j["justify in one sentence,<br/>then draw the interface"]
    st --> j
    obs --> j
    cor --> j
    cmd --> j
    dec --> j
    fac --> j
    ad --> j
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Design Patterns Overview — How to introduce a pattern in a design.excalidraw]]
> [[Design Patterns Overview — How to introduce a pattern in a design.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Modern Java changes the shape

A Strategy with one method is a lambda or a method reference; a closed set of strategies is an enum with behaviour; a Command is a record implementing `execute`/`undo`; an Observer is a `Consumer<Event>` in a list; a Builder for a record is a nested static class; a State machine with data-free states is an enum with a transition table. Say so — "a lambda is enough here" is pattern judgement too. The pattern notes show both the classic shape and the Java 21 shape.

## Pairs that are confused

- **Strategy vs State**: both swap an object behind an interface; Strategy is chosen by the client and stays, State is changed by the object itself as events arrive.
- **Decorator vs Proxy**: same structure; Decorator adds behaviour the caller wants, Proxy controls access the caller does not see (lazy, cached, remote, guarded).
- **Observer vs Mediator**: Observer broadcasts to subscribers; Mediator routes between colleagues that know only the mediator.
- **Factory Method vs Abstract Factory vs Builder**: one product by type key; a family of matching products; one complex product step by step.
- **Chain of Responsibility vs Decorator**: a chain passes until one handles (or all touch); a decorator always wraps and delegates.
- **Command vs Strategy**: Command is a thing to do later (with undo); Strategy is how to do it now.

## Related
- The ten to code: [[Singleton]], [[Factory Method]], [[Builder]], [[Adapter]], [[Decorator]], [[Strategy]], [[Observer]], [[State]], [[Chain of Responsibility]], [[Command]]
- The six to recognise: [[Abstract Factory]], [[Facade]], [[Proxy]], [[Composite]], [[Template Method]], [[Iterator]]
- The six to skip: [[Prototype]], [[Bridge]], [[Flyweight]], [[Mediator]], [[Memento]], [[Visitor]]
- [[8-Week LLD Plan]] — the problems each tier is learned on · [[Red Flags & Golden Phrases]] — pattern overload is a red flag · [[DRY, KISS & YAGNI]] — the brakes
