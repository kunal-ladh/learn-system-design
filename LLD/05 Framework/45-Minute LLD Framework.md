---
title: 45-Minute LLD Framework
type: framework
category: Framework
tags: [framework, lld, interview]
aliases: [LLD Framework, Seven-step LLD answer, LLD answer framework]
summary: "The seven steps every LLD answer follows — clarify (4 min), entities (2), class diagram with patterns justified as you draw (8), API signatures (5), concurrency (5), code the heart (15), buffer for extensions and trade-offs (6) — with what to say at each minute, how to lay out the whiteboard, and the checkpoints that keep the interviewer with you."
related: ["[[Clarifying Questions Bank]]", "[[Red Flags & Golden Phrases]]", "[[Class Diagram Cheat Sheet]]", "[[LLD Interview Rubric]]", "[[Concurrency in LLD Interviews]]", "[[Object Modelling from Requirements]]", "[[8-Week LLD Plan]]"]
created: 2026-11-10
updated: 2026-11-10
---

# 45-Minute LLD Framework

> [!abstract] In one sentence
> An LLD round is not a test of twenty-three patterns but of whether you can turn a vague sentence into a clean, extensible, thread-safe class design in forty-five minutes while talking — so you run the same seven steps every time, say the minute budgets out loud, and never let a step be skipped by enthusiasm.

**Map:** [[Framework MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> The interviewer says "design a parking lot" and stops. What are the first three sentences out of your mouth, and at which minute do you write the first class name? If your answer is "I draw `ParkingLot` immediately", read the whole note.

## The seven steps and their budgets

| # | Step | Minutes | What is on the board at the end |
|---|---|---|---|
| 1 | Clarify requirements | 0–4 | 6–10 functional bullets, 2–3 non-functional, an explicit out-of-scope line |
| 2 | Identify entities | 4–6 | the nouns, with has-a / is-a / uses-a between them |
| 3 | Class diagram, patterns justified as you draw | 6–14 | ≤ 12 boxes, interfaces marked, one sentence per pattern |
| 4 | API | 14–19 | the 4–8 public signatures of the facade/service |
| 5 | Concurrency | 19–24 | the race named, what is immutable / atomic / locked |
| 6 | Code the heart | 24–39 | 2–3 classes that implement the main flow, compiling in your head |
| 7 | Buffer: extensions, trade-offs, tests | 39–45 | two extensions, one trade-off table row, one test you would write |

The budgets are not decoration. Interviewers at product companies time the steps implicitly: a candidate still clarifying at minute 10 "cannot scope", one who codes at minute 8 "did not design". Say the budget when you start a step — "I'll take about five minutes on the API, then concurrency" — because it shows control and it lets the interviewer redirect you early.

```mermaid
flowchart LR
    c["1 Clarify<br/>0-4"] --> e["2 Entities<br/>4-6"]
    e --> d["3 Class diagram<br/>+ patterns 6-14"]
    d --> a["4 API<br/>14-19"]
    a --> k["5 Concurrency<br/>19-24"]
    k --> h["6 Code the heart<br/>24-39"]
    h --> b["7 Buffer<br/>39-45"]
    d -.->|"checkpoint: does this shape make sense?"| a
    k -.->|"checkpoint: single-threaded first, then the race"| h
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[45-Minute LLD Framework — The seven steps and their budgets.excalidraw]]
> [[45-Minute LLD Framework — The seven steps and their budgets.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Step 1 — Clarify (0–4)

Three kinds of question, in this order: **functional** ("what must it do?" — 3–5 questions from the [[Clarifying Questions Bank]]), **non-functional** ("how many concurrent users, what latency, in-memory or persisted?"), **scope** ("I will leave payment integration and authentication out and say so"). Write the answers as bullets on the top-left of the board; they are the contract you will point back at. End the step by reading the bullets back: "so: three vehicle sizes, hourly pricing that may change, several concurrent gates, payments out of scope — correct?" The nod is your licence to proceed.

What not to do: ask ten questions, ask questions whose answers do not change the design ("what colour are the cars?"), or ask none because the problem "is famous". Famous problems are exactly where interviewers change one requirement to see whether you listened.

## Step 2 — Entities (4–6)

Underline the nouns in your requirement bullets; those are candidate classes. Underline the verbs; those are methods, and the noun that performs each verb is its home ([[Object Modelling from Requirements]]). Write the relationships with the three words: *has-a* (composition — floor has spots), *is-a* (inheritance — use rarely; see [[Composition over Inheritance]]), *uses-a* (a dependency passed in). Cross out nouns that are only data on another noun (a "plate number" is a field, not a class) and nouns that only the UI cares about.

## Step 3 — Class diagram with patterns (6–14)

Draw ≤ 12 boxes; mark interfaces with `«interface»` or `<<I>>`; draw arrows with the right head ([[Class Diagram Cheat Sheet]]). As you draw, apply patterns where a smell appears, and say the one sentence: "I'm using Strategy for spot allocation because we may want to swap nearest-first for cheapest-first without touching the lot." The sentence always has the shape *pattern + for + what + because + the change it isolates*. A pattern you cannot justify in one sentence is one you remove. Two patterns justified beat five patterns listed ([[Design Patterns Overview]]).

Checkpoint at the end: "Does this shape make sense before I write signatures?" It costs ten seconds and buys you the interviewer's corrections while they are cheap.

## Step 4 — API (14–19)

Write the public surface of the one class the caller touches: method names, parameters, return types, the exceptions or `Optional`s they return. No bodies. The API is where naming is graded: `park(vehicle)` returning `Ticket`, `unpark(ticketId, payment)` returning the fee. Prefer value objects and enums in signatures over strings and booleans; prefer returning a result type over throwing for expected outcomes.

## Step 5 — Concurrency (19–24)

The step SDE-1 candidates skip and SDE-2 candidates own. Name the race in one sentence ("two gates read the same free spot"), then say the three sentences from [[Concurrency in LLD Interviews]]: what is **immutable** (tickets, vehicles), what is **atomic** (the spot's occupied flag via CAS, the ticket map's `remove`), what is **locked** (ideally nothing global; if something, say its scope and its cost). Offer the alternative you rejected — "a `synchronized` floor would also work but serialises every gate on that floor." If the domain has a shared resource with money on it (seats, rooms, stock), mention optimistic versus pessimistic locking and a TTL on holds.

## Step 6 — Code the heart (24–39)

Not everything: the two or three classes that implement the main flow end to end — for a parking lot, `ParkingSpot.tryOccupy`, `ParkingFloor.tryAcquire`, `ParkingLot.park/unpark`. Write Java that would compile: real types, `final` fields, constructor injection, no public fields, `Objects.requireNonNull`, enums with behaviour, records for values ([[Java Idioms for LLD]]). Narrate the non-obvious lines ("I remove the ticket before charging so a double scan fails at the map"). Leave `// TODO validation` comments for what you consciously skip rather than pretending it is not there.

## Step 7 — Buffer (39–45)

Offer two extensions the interviewer is likely to ask for and say which class absorbs each ("electric spots are a feature set on the spot, not a new size; reservations add a third state"). Give one trade-off you made and its cost. Name the test you would write first (the race, or the main flow). If there is time, say what you would refactor with another hour — it shows you see your own design's limits.

## The whiteboard layout

Top-left: requirements and scope (never erased). Top-right: entities and relationships. Centre: the class diagram, interfaces at the top, concrete classes below, arrows pointing up toward abstractions. Bottom: API signatures, then code. Keep the requirements visible because you will point at them when justifying a pattern ("requirement 7 says pricing changes — that is why `FeeStrategy` exists").

## Checkpoints and talking

Every five minutes, pause and ask a yes/no question: "does this approach make sense?", "shall I go deeper on allocation or move to the API?" Silence is the most common failure mode: the interviewer cannot grade thinking they cannot hear. Equally, a monologue with no checkpoints reads as not listening. Pausing also lets you recover from a wrong turn at minute 12 instead of minute 40.

## Variants of the round

- **"Code it fully" rounds** (some fintech and infra companies): compress steps 1–5 to 12 minutes, type real code for 30, run a test. Same order, tighter.
- **"No code, just design" rounds**: expand steps 3–5, draw a sequence diagram for the main flow, spend the saved time on extensions and failure handling.
- **Follow-up-heavy rounds**: the interviewer changes a requirement every ten minutes — your class diagram's seams are what get graded, which is why patterns are justified by the change they isolate.

## Related
- [[Clarifying Questions Bank]] — step 1, by problem family
- [[Object Modelling from Requirements]] — step 2, the nouns-and-verbs derivation
- [[Class Diagram Cheat Sheet]] — step 3 notation, drawn fast
- [[Design Patterns Overview]] — which patterns to justify, which to skip
- [[Concurrency in LLD Interviews]] — step 5, the three sentences
- [[Java Idioms for LLD]] — step 6, the code that compiles and reads well
- [[Red Flags & Golden Phrases]] and [[LLD Interview Rubric]] — what is graded
- [[8-Week LLD Plan]] — the problems to run this framework on, in order
