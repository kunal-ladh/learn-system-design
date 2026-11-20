---
title: LLD Interview Rubric
type: framework
category: Framework
tags: [framework, lld, interview, rubric]
aliases: [LLD rubric, LLD scoring, What LLD interviewers grade]
summary: "The seven dimensions an SDE-2 LLD interviewer scores — requirements and scoping, object modelling, pattern judgement, code quality, extensibility, concurrency, communication — with what a 1, 3 and 5 look like on each, the weight each carries at product companies, and a self-score table to fill after every mock so the weakest dimension gets the next week's practice."
related: ["[[45-Minute LLD Framework]]", "[[Red Flags & Golden Phrases]]", "[[Clarifying Questions Bank]]", "[[Design Patterns Overview]]", "[[Concurrency in LLD Interviews]]", "[[Java Idioms for LLD]]", "[[8-Week LLD Plan]]"]
created: 2026-11-10
updated: 2026-11-10
---

# LLD Interview Rubric

> [!abstract] In one sentence
> Interviewers fill a form with five to seven rows and a hire/no-hire box, and the rows are predictable — scoping, modelling, patterns, code, extensibility, concurrency, communication — so grade your own mocks on the same rows, with the same anchors, and you will know which row to fix before the real one.

**Map:** [[Framework MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Which dimension do you expect to be your weakest today, and which do you think interviewers weight most for an SDE-2? Write both down; compare with the weights table and with your first mock score.

## The seven dimensions

| # | Dimension | Weight (SDE-2, product companies) | What is being observed |
|---|---|---|---|
| 1 | Requirements & scoping | 10% | Asked the questions that matter, stated scope, restated the contract |
| 2 | Object modelling | 20% | Right nouns, right relationships, no God class, no anaemic data bags |
| 3 | Pattern judgement | 15% | Patterns applied where a smell exists, each justified in a sentence, none decorative |
| 4 | Code quality | 20% | Compiles in the head, encapsulated, named well, validated at boundaries, modern Java |
| 5 | Extensibility | 10% | Follow-ups land in one class; seams are real, not speculative |
| 6 | Concurrency | 15% | The race named, the smallest correct fix chosen, the alternative costed |
| 7 | Communication | 10% | Talks while designing, checkpoints, takes corrections, manages the clock |

The weights move by company: infra-leaning teams push concurrency to 25%; teams that run "code it fully" rounds push code quality to 30%; hiring managers weight communication more than the form says because they imagine you in a design review.

## Anchors per dimension

### 1. Requirements & scoping
- **1** — starts drawing immediately; asks nothing or asks trivia; scope never stated.
- **3** — asks three sensible questions, states scope once, forgets one requirement later.
- **5** — asks the three questions that change the design, restates the contract, points back at it when justifying decisions, flags out-of-scope items with where they would plug in.

### 2. Object modelling
- **1** — one `Manager` class with everything, or a class per noun including the UI's; relationships missing or wrong.
- **3** — reasonable classes, some has-a/is-a confusion, one class doing two jobs.
- **5** — entities map to the domain, values are records, policies are interfaces, composition over inheritance, every class has one reason to change, ≤ 12 boxes and nothing missing.

### 3. Pattern judgement
- **1** — pattern names dropped without a smell ("I'll add an abstract factory"), or none at all where a switch ladder grows.
- **3** — the right core patterns, one unjustified extra.
- **5** — two to four patterns, each introduced by the change it isolates, one pattern explicitly *not* used with the reason (YAGNI), recognises when an enum or a lambda is enough.

### 4. Code quality
- **1** — pseudo-code, public fields, strings for everything, `static` sprinkled, would not compile.
- **3** — compiles, encapsulated, a few long methods, nulls unhandled.
- **5** — reads like production: final fields, constructor injection, records/enums/sealed where they fit, `Optional` and result types for expected outcomes, `requireNonNull` at the boundary, the main flow end to end in two or three classes.

### 5. Extensibility
- **1** — a follow-up ("add electric spots") requires editing three classes; or the design is riddled with hooks for things never asked.
- **3** — most follow-ups land in one class; one requires a redesign.
- **5** — follow-ups are answered by pointing at a seam; the candidate names the one follow-up that *would* force a redesign and why that is acceptable.

### 6. Concurrency
- **1** — never mentioned, or "I'll make everything synchronized".
- **3** — the race is named; the fix is a coarse lock with no cost analysis.
- **5** — the race is pointed at in a method; what is immutable, atomic and locked is stated; the alternative is costed; distributed variants (database versioning, TTL holds) are mentioned when the domain has shared resources.

### 7. Communication
- **1** — silent for minutes, or a monologue that ignores hints; runs out of time mid-diagram.
- **3** — talks, takes corrections, slightly over time on the diagram.
- **5** — announces the plan and the budgets, checkpoints every five minutes, welcomes the changed requirement, finishes with extensions and trade-offs on the clock.

## Hire thresholds (typical)

Average ≥ 4.0 with no dimension below 3 is a clear hire for SDE-2; an average of 3.5 with concurrency or modelling at 2 is a "lean no" that a strong second round can rescue; any dimension at 1 is a no regardless of the rest. The form usually also has "would you want this person in a design review?" — which is dimension 7 wearing a suit.

## The flow of a score

```mermaid
flowchart TD
    s(["mock finished"]) --> r["score the seven rows, 1-5,<br/>with one sentence of evidence each"]
    r --> w["weighted average"]
    w --> t{"average >= 4 and<br/>no row below 3?"}
    t -->|"yes"| ok["ready for this problem family:<br/>move to the next in the plan"]
    t -->|"no"| low["lowest row = next week's focus"]
    low --> fix["reread its note, redo one problem<br/>with only that row in mind"]
    fix --> s
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[LLD Interview Rubric — The flow of a score.excalidraw]]
> [[LLD Interview Rubric — The flow of a score.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Self-score table

Fill one row per mock, with the evidence sentence in the notes column of the weekly review.

| Date | Problem | 1 Scope | 2 Model | 3 Patterns | 4 Code | 5 Extend | 6 Concurrency | 7 Comms | Weighted | Weakest → action |
|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | |

Weighted = `0.10×S1 + 0.20×S2 + 0.15×S3 + 0.20×S4 + 0.10×S5 + 0.15×S6 + 0.10×S7`.

## What a 5 sounds like, in one line per dimension

"So: three sizes, hourly pricing that changes, concurrent gates, payments out — correct?" · "Spots are owned by floors; tickets are values that refer to a spot." · "Strategy for allocation because nearest-first becomes cheapest-first next quarter." · "`tryOccupy` is a CAS on the spot's occupant." · "Electric spots are a feature set on the spot, not a new size." · "The race lives in `tryAcquire`; a floor lock would also work but serialises the gates." · "Does this shape make sense before I write the API?"

## Related
- [[45-Minute LLD Framework]] — the steps the dimensions map onto
- [[Red Flags & Golden Phrases]] — the behaviours behind a 1 and a 5
- [[Clarifying Questions Bank]] — dimension 1
- [[Design Patterns Overview]] — dimension 3
- [[Java Idioms for LLD]] — dimension 4
- [[Concurrency in LLD Interviews]] — dimension 6
- [[8-Week LLD Plan]] — where the mocks sit and how the scores feed the next week
