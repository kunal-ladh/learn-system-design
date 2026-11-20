---
title: 8-Week LLD Plan
type: guide
category: Framework
tags: [guide, lld, plan]
aliases: [LLD plan, LLD 8-week schedule, LLD problem order]
summary: "Eight weeks at one problem per two days — pattern foundation (logger, rate limiter, notifications), state machines and classics (vending machine, parking lot twice, tic-tac-toe, snake and ladder, ATM), concurrency-heavy (LRU, Splitwise, BookMyShow), big domain models (elevator, cab, food ordering), command-style and consolidation (text editor, library, hotel, Stack Overflow, chess, pub-sub), then stretch problems — with the pattern and concurrency notes to read before each, three timed mocks, and the design-day/code-day rhythm."
related: ["[[45-Minute LLD Framework]]", "[[LLD Interview Rubric]]", "[[Design Patterns Overview]]", "[[Concurrency in LLD Interviews]]", "[[Design a Rate Limiter]]", "[[Design a Parking Lot]]", "[[Design BookMyShow]]", "[[Design a Text Editor with Undo Redo]]"]
created: 2026-11-10
updated: 2026-11-10
---

# 8-Week LLD Plan

> [!abstract] In one sentence
> Patterns are learned through problems, not before them — so each week pairs two or three problems with the patterns and concurrency notes they need, alternates a design day (paper, 60 minutes, the seven steps) with a code day (IDE, tests, a commit), and ends every second week with a timed mock scored on the [[LLD Interview Rubric]].

**Map:** [[Framework MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> You already know Singleton, Factory and Builder. Which pattern should the first week teach, and why does the plan start with a logging framework rather than the parking lot everyone asks about?

> [!tip] The rhythm
> **Design day (60 min):** 0–5 re-read the problem and ask yourself the clarifying questions · 5–15 entities and the class diagram on paper · 15–25 pick patterns and justify each out loud · 25–45 code the heart · 45–55 concurrency walkthrough · 55–60 five bullets "what I would improve / what I missed". **Code day (60 min):** implement fully in the IDE, one test per core flow, commit to `lld-prep` with a README (problem, patterns, trade-offs, improvements). Morning block on alternate days plus two evenings a week is enough; the `week` property on each problem note drives the dashboard.

```mermaid
flowchart LR
    w1["W1 pattern<br/>foundation"] --> w2["W2-3 state machines<br/>& classics"]
    w2 --> w4["W4 concurrency-<br/>heavy"]
    w4 --> w5["W5 big domain<br/>models"]
    w5 --> w6["W6 command-style<br/>& consolidation"]
    w6 --> w7["W7-8 stretch<br/>+ mocks"]
    w2 -.-> m1["mock 1"]
    w5 -.-> m2["mock 2"]
    w6 -.-> m3["mock 3"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[8-Week LLD Plan — 8-Week LLD Plan.excalidraw]]
> [[8-Week LLD Plan — 8-Week LLD Plan.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Week 1 — Pattern foundation

Read first: [[Design Patterns Overview]], [[Strategy]], [[Observer]], [[Chain of Responsibility]], [[Singleton]] (the "one defensible use" section), [[Factory Method]]; concurrency: [[Atomics & CAS]].

Foundations alongside (one a day, they are short): [[OOP Pillars]], [[SOLID Principles]], [[Single Responsibility Principle]], [[Open-Closed Principle]], [[Dependency Inversion Principle]], [[Interfaces vs Abstract Classes]].

| Days | Problem | Patterns | What it teaches |
|---|---|---|---|
| 1–2 | [[Design a Logging Framework]] | Chain of Responsibility, Singleton, Strategy | a tiny domain, so the patterns are the problem: the level chain, swappable appenders |
| 3–4 | [[Design a Rate Limiter]] | Strategy, Factory Method, `AtomicLong` | token bucket vs leaky bucket vs windows as strategies; the first real concurrency |
| 5–6 | [[Design a Notification System]] | Observer, Strategy, Decorator, Factory Method | multi-channel delivery you have built at work; subscribers and retries |
| 7 | review | — | re-implement the rate limiter from scratch without notes; write the week's pattern summary in [[Design Patterns Overview]]'s table |

**Milestone:** token bucket from scratch in 30 minutes; Strategy explained with two real examples without notes.

## Weeks 2–3 — State machines and the classics

Read first (week 2): [[State]], [[Enums with Behaviour]], [[Command]], [[Builder]], [[Object Modelling from Requirements]], [[Class Diagram Cheat Sheet]], [[UML & Mermaid Class Diagrams]]; concurrency: [[ConcurrentHashMap Internals]].

Foundations alongside (week 2): [[Liskov Substitution Principle]], [[Interface Segregation Principle]], [[Immutability & Value Objects]].

Read first (week 3): [[Adapter]], [[DRY, KISS & YAGNI]]; concurrency groundwork for week 4: [[Java Memory Model & Happens-Before]], [[Threads & Executors]], [[synchronized & Intrinsic Locks]].

| Days | Problem | Patterns | What it teaches |
|---|---|---|---|
| 8–9 | [[Design a Vending Machine]] | State (sealed state objects), enums with behaviour (coins) | the canonical State problem; transitions as objects |
| 10–12 | [[Design a Parking Lot]] | Strategy, Factory Method, Singleton, (Observer) | the most-asked problem in India — do it twice: basic, then multi-floor with concurrent gates |
| 13–14 | [[Design Tic Tac Toe]] | Strategy (win check), State | finishable in one sitting; board as a value |
| 15–16 | [[Design Snake and Ladder]] | Factory Method, Command, Observer (turns) | a step up: dice as an injected supplier, board entities |
| 17–18 | [[Design an ATM]] | State, Chain of Responsibility (denominations) | where the chain pattern becomes obvious |
| 19–21 | **Mock 1** + buffer | — | 45 minutes strict on a problem from weeks 1–3; score with the rubric; the weakest row sets week 4's emphasis |

**Milestone:** parking lot with multi-floor and concurrency in 45 minutes; comfortable verbalising the diagram before coding.

## Week 4 — Concurrency-heavy

Read first: [[Thread-Safe Class Design]], [[ReentrantLock & Conditions]], [[ReadWriteLock & StampedLock]], [[Double-Checked Locking & Safe Publication]], [[Deadlock, Livelock & Starvation]], [[Concurrency in LLD Interviews]]; patterns: [[Proxy]] (the LRU cache wraps a loader).

| Days | Problem | Patterns & concepts | What it teaches |
|---|---|---|---|
| 22–23 | [[Design an LRU Cache]] | Strategy (eviction), Decorator/Proxy, locks | hash map + doubly linked list, then thread-safe; asked everywhere |
| 24–25 | [[Design Splitwise]] | Strategy (split), Observer (balances) | lead with the data model; settlement as a graph algorithm behind an interface |
| 26–28 | [[Design BookMyShow]] | Strategy (pricing), Observer, State (booking), seat holds by CAS | the big one: holds with TTL, optimistic vs pessimistic locking |

**Milestone:** thread-safe LRU in 30 minutes; the three concurrency sentences said unprompted.

## Week 5 — Big domain models

Read first: [[Composition over Inheritance]], [[Cohesion & Coupling]], [[Law of Demeter & Tell Don't Ask]], [[Decorator]], [[Facade]], [[Mediator]] (the elevator dispatcher), [[Abstract Factory]] (recognition); concurrency: [[Blocking Queues & Producer-Consumer]], [[Synchronizers — Latch, Barrier, Semaphore, Phaser]].

| Days | Problem | Patterns | What it teaches |
|---|---|---|---|
| 29–30 | [[Design an Elevator System]] | State, Strategy (SCAN/LOOK), Observer | multi-elevator scheduling; requests from cars and hallways |
| 31–32 | [[Design a Cab Booking System]] | Strategy (pricing, matching), Observer, State (trip), driver reserved by CAS | marketplace flow close to fintech work |
| 33–34 | [[Design a Food Ordering System]] | State (transition table), Strategy (discounts, assignment), Observer | end-to-end order lifecycle with many actors; accept-vs-cancel race |
| 35 | **Mock 2** | — | a problem you have not done; time it; score it |

**Milestone:** a 12-class domain drawn without losing structure; follow-ups answered by pointing at seams.

## Week 6 — Command-style and consolidation

Read first: [[Command]], [[Memento]] (recognition), [[Composite]], [[Template Method]], [[Iterator]]; [[Exceptions Design]], [[Equals, HashCode & Comparable]].

| Days | Problem | Patterns | What it teaches |
|---|---|---|---|
| 36–37 | [[Design a Text Editor with Undo Redo]] | Command, Memento, Composite (macros) | the one problem where Command is the answer |
| 38–39 | [[Design a Library Management System]] and [[Design a Hotel Booking System]] | State, Strategy, reservation conflicts | consolidation: easier than BookMyShow, same races |
| 40–41 | [[Design Stack Overflow]] | Observer, Strategy (reputation), an abstract `Post` base | a shared base class done right, atomic vote switching, reputation as reversible deltas |
| 42 | **Mock 3** | — | 45 minutes strict; aim for every rubric row ≥ 3 |

**Milestone:** a mock cleared with strong feedback; correct patterns for an unseen problem in five minutes.

## Weeks 7–8 — Stretch and chess, pub-sub (pick by company)

Read first (week 7): [[Virtual Threads]], [[CompletableFuture]], [[ThreadLocal & Context Propagation]], [[Generics for LLD]].

Recognition only (week 8, twenty minutes each): [[Visitor]], [[Prototype]], [[Bridge]], [[Flyweight]].

| Problem | Patterns | When to do it |
|---|---|---|
| [[Design Chess]] | Strategy (piece moves), Factory Method, Command | always — the richest "games" problem |
| [[Design a Pub-Sub System]] | Observer (pull), Strategy (retry, retention), a log behind a lock and condition | always — bridges to the messaging work you do |
| [[Design a Stock Exchange]] | Strategy, Observer, order book as sorted price levels with FIFO queues | infra/fintech companies |
| [[Design a Concurrent HashMap]] | lock striping, safe publication, lock-free reads | infra-leaning companies |
| [[Design an In-Memory File System]] | Composite, Iterator | when Composite needs a showcase |
| [[Design a Key-Value Store]] | Strategy (eviction, write-ahead log), per-key atomicity, TTL | bridges into HLD |
| [[Design a Job Scheduler]] | Command, Strategy (trigger, retry), Observer, a min-heap behind a condition | cron, retries, idempotency — ties to SQS/Lambda work |

Skip the stretch rows if you are already interviewing well; redo any core problem from scratch instead.

## Non-negotiable habits

Talk out loud while designing and record one session a week; ask three clarifying questions before drawing anything; justify every pattern in one sentence; default to composition and interfaces; always discuss concurrency, even briefly; never memorise a solution — redo famous problems on paper from nothing; write one test per core flow. The weekly review (`Templates/Weekly Review Template.md`) records the mock score and the five bullets from each design day.

## Self-assessment checkpoints

- **End of week 2:** token bucket from scratch in 30 minutes · Strategy with two real examples, no notes · three problems committed.
- **End of week 4:** parking lot with multi-floor and concurrency in 45 minutes · thread-safe LRU in 30 · verbalising design before coding feels natural.
- **End of week 6:** one mock cleared with strong feedback · patterns for an unseen problem in five minutes · concurrency discussed unprompted every time.
- **End of week 8:** twelve problems in the repo · any of them redoable from scratch · first real round booked.

## Related
- [[45-Minute LLD Framework]] — the method applied on every design day
- [[LLD Interview Rubric]] — how the mocks are scored
- [[Red Flags & Golden Phrases]] — the self-check after each mock
- [[Design Patterns Overview]] — the pattern tiers the plan follows
- [[Concurrency in LLD Interviews]] — the sentences rehearsed from week 1
