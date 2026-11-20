---
title: Framework MOC
aliases: [Framework, Interview framework, LLD cheat sheets]
type: moc
tags: [moc]
cssclasses: [wide]
summary: "The seven notes about the interview itself — the 45-minute framework, the clarifying questions, red flags and golden phrases, the class diagram cheat sheet, Java idioms, the scoring rubric and the eight-week plan — plus the pattern overview."
created: 2026-11-19
updated: 2026-11-19
---

# Framework MOC

**Map:** [[LLD Dashboard]] · [[LLD Problems MOC]] · [[Design Patterns MOC]]


> [!abstract] Method first, then problems
> Read [[45-Minute LLD Framework]] and [[LLD Interview Rubric]] before the first problem, keep [[Class Diagram Cheat Sheet]] and [[Java Idioms for LLD]] open while coding, and re-read [[Red Flags & Golden Phrases]] after every mock.

- [[45-Minute LLD Framework]] — The seven steps every LLD answer follows — clarify (4 min), entities (2), class diagram with patterns justified as you draw (8), API signatures (5), concurrency (5), code the heart (15), buffer for extensions and trade-offs (6) — with what to say at each minute, how to lay out the whiteboard, and the checkpoints that keep the interviewer with you.
- [[Clarifying Questions Bank]] — The questions worth the first four minutes of any LLD round, grouped by problem family — state machines, booking and money, games, caches and data structures, scheduling, marketplaces — each with the answer to assume if the interviewer shrugs and the design decision it unlocks; ask three to five, never ten.
- [[Red Flags & Golden Phrases]] — What loses points in an LLD round (jumping into code, pattern overload, public fields, no interfaces, no concurrency sentence, designing for imagined futures, vague diagrams, monologues) and the sentences that win them — 'prefer composition over inheritance', 'single-threaded works, but for concurrent X we'd use Y', 'I'm using <pattern> here because…', 'out of scope for now, but worth flagging' — each with the fix and where in the 45 minutes it belongs.
- [[Class Diagram Cheat Sheet]] — The UML you need on a whiteboard and nothing more — class boxes with visibility, the six arrows (inheritance, realisation, composition, aggregation, association, dependency) and when each is right, multiplicities, how to draw a twelve-box diagram in eight minutes (interfaces on top, arrows pointing at abstractions, no getters) — plus the Mermaid classDiagram syntax card used throughout this vault.
- [[Java Idioms for LLD]] — The dozen Java 21 idioms that make interview code read like a design — records for values, sealed interfaces with exhaustive switch for closed variants, enums with behaviour, Optional and result types for expected misses, immutability with defensive copies, builders only for many optional parts, equals/hashCode by identity or value, Objects.requireNonNull at boundaries, generics for type-safe registries, streams in domain code without the loop-in-disguise, injected Clock and Supplier for testability, and the two concurrency primitives you reach for first — each as compiling code.
- [[LLD Interview Rubric]] — The seven dimensions an SDE-2 LLD interviewer scores — requirements and scoping, object modelling, pattern judgement, code quality, extensibility, concurrency, communication — with what a 1, 3 and 5 look like on each, the weight each carries at product companies, and a self-score table to fill after every mock so the weakest dimension gets the next week's practice.
- [[8-Week LLD Plan]] — Eight weeks at one problem per two days — pattern foundation (logger, rate limiter, notifications), state machines and classics (vending machine, parking lot twice, tic-tac-toe, snake and ladder, ATM), concurrency-heavy (LRU, Splitwise, BookMyShow), big domain models (elevator, cab, food ordering), command-style and consolidation (text editor, library, hotel, Stack Overflow, chess, pub-sub), then stretch problems — with the pattern and concurrency notes to read before each, three timed mocks, and the design-day/code-day rhythm.
- [[Design Patterns Overview]] — The twenty-two GoF patterns sorted into what to code fluently (Singleton, Factory Method, Builder, Adapter, Decorator, Strategy, Observer, State, Chain of Responsibility, Command), what to recognise (Abstract Factory, Facade, Proxy, Composite, Template Method, Iterator) and what to skip for SDE-2 loops (Prototype, Bridge, Flyweight, Mediator, Memento, Visitor), with the recognition table from smell to pattern, the one-sentence justification shape, and the rule that a pattern you cannot justify is one you remove.

## Guides in the vault

![[Guides.base#All]]

## Related
- [[Reviews MOC]] — where the weekly mock score is recorded
- [[Concurrency in LLD Interviews]] — the concurrency step of the framework · [[LLD Dashboard]]
