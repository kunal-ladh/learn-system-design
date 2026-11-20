---
title: Start Here
aliases: [Beginner Guide, Reading Guide, How to read this vault]
type: guide
category: Guides
tags: [guide]
summary: "How to use this vault for SDE-2 low-level design rounds: what the foundation, pattern, concurrency, problem and framework notes are, the design-day and code-day routine for a problem note, the learning loop the properties track, the eight-week order, and what to skip."
created: 2026-11-19
updated: 2026-11-19
---

# Start here — a reading guide for the LLD vault

> [!abstract] The short version
> Twenty-five design problems are the spine; twenty-two patterns, nineteen foundation notes and sixteen concurrency notes are what you read *because a problem needs them*; seven framework notes teach the interview itself. The order is the [[8-Week LLD Plan]]; today's problem is on the [[LLD Dashboard]]; the measure of done is a mock scored on the [[LLD Interview Rubric]]. All code is Java 21 and every block compiles.

**Map:** [[LLD Dashboard]] · [[LLD Problems MOC]] · [[Design Patterns MOC]] · [[Workspace Guide]]

## What is in the vault

| Folder | What | How many |
|---|---|---|
| `01 Foundations` | OOP pillars, the five SOLID principles, modelling and code habits (`type: concept`) | 19 |
| `02 Design Patterns` | the GoF patterns in three tiers — core, recognise, skip (`type: pattern`) — and the overview | 22 + 1 |
| `03 Concurrency` | memory model, locks, atomics, concurrent collections, coordination, async; each with the race drawn | 16 |
| `04 Problems` | design problems from logging framework to stock exchange (`type: problem`), twenty core and five stretch | 25 |
| `05 Framework` | the 45-minute method, question bank, red flags, diagram and Java cheat sheets, rubric, plan | 7 |
| `06 Reviews` | your weekly review notes (from the template) | grows weekly |
| `Excalidraw` | editable canvases: the vault map, patterns-in-problems map, every class diagram, flowchart and state machine | 111 |

## How to work a problem note (two sessions)

**Design day — 60 minutes, paper first, note closed.**

1. Read only the title and the **Predict before you read** question. Set a 45-minute timer.
2. Follow the seven steps of the [[45-Minute LLD Framework]]: clarify (write your questions and assumed answers), entities, class diagram, patterns with a one-sentence reason each, API, concurrency in three sentences, code the heart.
3. Open the note. Compare section by section: **Requirements** and **Clarifying questions** against yours, your diagram against the **Class diagram** (open the Excalidraw twin and move boxes around until you see why it is shaped that way), **Patterns used and why** — especially the *Not used* line.
4. Fill one row of the **Design log**: what you designed, what the reference did better. Set `status: designing`, `last_worked` to today.

**Code day — 60 minutes, IDE.**

5. Implement the core from your corrected diagram without the note. One test per core flow.
6. Read **Java implementation** and **Concurrency**; run the note's `Demo` (every block compiles standalone on Java 21) and predict its printed output before running.
7. Answer two items from **Extensions & follow-ups** aloud, tick the mastery checklist honestly, set `status: reviewed`, `confidence`, and `next_review` to +7 days.

## How to read a pattern or concept note (20–30 minutes)

Answer the predict question; read **Problem it solves** (the smell) before the structure; type the Java example once; do **Spot the misuse** / **Spot the violation** before reading the fix; say the **Interview script** aloud; write three sentences under **Personal understanding**. Then open one problem from the pattern's *LLD problems that use it* list — a pattern is learned when you have used it in a design without naming it first.

## The learning loop the properties track

| Stage | Problems (`status`) | Patterns and concepts (`status`) |
|---|---|---|
| Discover | `not-started` | `not-started` |
| First pass | `exploring` — read the note | `reading`, `confidence: 2` |
| Own attempt | `designing` — your diagram; `implementing` — your code | `understood`, `confidence: 3` |
| Done once | `reviewed`, design log filled, `confidence: 3–4` | `applied` — used in a design, `confidence: 4` |
| Retain | redo from scratch at +7 and +21 days, `confidence: 5` | explained again at +7 and +21 days |
| Revisit | `needs-revision` after a failed mock | `needs-revision` |

## The eight-week order

[[8-Week LLD Plan]] is the full table. In one line: W1 pattern foundation (logger, rate limiter, notifications) → W2–3 state machines and classics (vending machine, parking lot, tic-tac-toe, snake and ladder, ATM) → W4 concurrency-heavy (LRU, Splitwise, BookMyShow) → W5 big domain models (elevator, cab, food ordering) → W6 consolidation (text editor, library, hotel, Stack Overflow) → W7–8 chess, pub-sub and the five stretch problems. Four weeks only? Do weeks 1, 2–3 and 4, then parking lot and BookMyShow again from scratch.

## What to skip for now

- The six **skip-tier** patterns ([[Prototype]], [[Bridge]], [[Flyweight]], [[Mediator]], [[Memento]], [[Visitor]]) until a problem names them.
- The five **stretch** problems unless the company is infra- or exchange-flavoured.
- [[Virtual Threads]], [[CompletableFuture]] and [[ThreadLocal & Context Propagation]] until week 7 — the locks-and-atomics notes carry the interviews.

## A weekly routine that fits around a job

Three design days and three code days of an hour each, one Sunday hour for the mock and the review. The DSA and Java vaults' plans run alongside; alternate mornings.

## Related
- [[Workspace Guide]] — how the dashboard, Bases and templates work
- [[Plugins to Install]] — Excalidraw and Dataview, five minutes
- [[Framework MOC]] — the interview method
