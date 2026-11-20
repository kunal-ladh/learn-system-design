---
title: Red Flags & Golden Phrases
type: framework
category: Framework
tags: [framework, lld, interview]
aliases: [LLD red flags, Golden phrases, What loses points in LLD]
summary: "What loses points in an LLD round (jumping into code, pattern overload, public fields, no interfaces, no concurrency sentence, designing for imagined futures, vague diagrams, monologues) and the sentences that win them — 'prefer composition over inheritance', 'single-threaded works, but for concurrent X we'd use Y', 'I'm using <pattern> here because…', 'out of scope for now, but worth flagging' — each with the fix and where in the 45 minutes it belongs."
related: ["[[45-Minute LLD Framework]]", "[[LLD Interview Rubric]]", "[[Clarifying Questions Bank]]", "[[Design Patterns Overview]]", "[[Concurrency in LLD Interviews]]", "[[DRY, KISS & YAGNI]]", "[[Composition over Inheritance]]"]
created: 2026-11-10
updated: 2026-11-10
---

# Red Flags & Golden Phrases

> [!abstract] In one sentence
> Interviewers grade LLD rounds against a short list of failure modes they have seen a hundred times and a short list of signals that mark an SDE-2 — both lists fit on one page, both are about *how you talk about the design* as much as the design, and every item has a fix you can rehearse.

**Map:** [[Framework MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> You have used Strategy, Factory, Observer, Singleton and Decorator in a vending machine design. Which three would an interviewer ask you to justify, and which one sentence removes two of them without losing marks?

## Red flags — what loses points

| Red flag | What the interviewer writes down | Fix |
|---|---|---|
| Jumping into code or boxes without clarifying | "did not scope; built the wrong thing confidently" | Three questions first, always; restate the answers ([[Clarifying Questions Bank]]) |
| Five patterns where two would do | "over-engineers; pattern-dropping to impress" | One sentence of justification per pattern; delete any you cannot justify ([[Design Patterns Overview]]) |
| Public fields, setters everywhere, anaemic classes | "no encapsulation; data bags" | `private final` fields, constructor injection, behaviour on the class that owns the data |
| No interfaces, all concrete classes | "cannot see seams; untestable" | Default to `interface PaymentStrategy` + `class CardPayment implements PaymentStrategy` where change is expected |
| Inheritance for code reuse (`Car extends Vehicle` with nothing in it) | "is-a confusion" | Enum or composition; say "prefer composition over inheritance" ([[Composition over Inheritance]]) |
| No mention of concurrency | "SDE-1 answer" | One sentence minimum, at minute 19–24 ([[Concurrency in LLD Interviews]]) |
| `synchronized` on everything with no cost analysis | "knows one hammer" | Name the scope, the cost, and the finer-grained alternative |
| Designing for imagined future needs | "YAGNI violation; cannot prioritise" | Solve the asked problem; say what you would add *if* asked ([[DRY, KISS & YAGNI]]) |
| Forgetting nulls, empties, invalid input | "does not think about edges" | Mention them even when not coding them: "lot full", "unknown ticket", "double scan" |
| Vague class diagrams ("Manager", "Handler", "Data") | "no model" | Specific nouns from the domain, typed relationships ([[Class Diagram Cheat Sheet]]) |
| A God class (`ParkingLotManager` does everything) | "no SRP" | Split by reason to change ([[Single Responsibility Principle]]) |
| Long monologue, no checkpoints | "does not collaborate" | Pause every five minutes: "does this make sense so far?" |
| Reading from notes / reciting a memorised solution | "cannot adapt" | Practise without notes; expect one changed requirement and welcome it |
| Static everything, Singletons for convenience | "global state" | One defensible Singleton at most; prefer injecting instances ([[Singleton]]) |
| Strings and booleans in APIs (`book("A12", true)`) | "primitive obsession" | Value objects and enums: `book(SeatId, HoldPolicy)` |
| Exceptions for expected outcomes | "control flow by exception" | Result types / `Optional` for expected misses; exceptions for bugs ([[Exceptions Design]]) |

## Golden phrases — what wins points

Each phrase carries a design decision; say it when the decision is on the board, not as a slogan.

1. **"Prefer composition over inheritance."** — when you replace a class hierarchy with an interface and an enum or a strategy. Follow with why: "the variants differ in one behaviour, not in identity."
2. **"Single-threaded this works; for concurrent `<X>` we'd use `<Y>`."** — at the concurrency step. `<Y>` is specific: CAS on the spot, a `ConcurrentHashMap` for tickets, optimistic versioning on the seat row, a hold with a TTL.
3. **"I'm using `<pattern>` here because `<one sentence>`."** — as you draw. The sentence names the change the pattern isolates: "Strategy for pricing because pricing changes weekly and the booking must not."
4. **"If we later need `<feature>`, we'd extend `<class>` — nothing else changes."** — at the buffer step; it proves the seams are real.
5. **"Out of scope for now, but worth flagging: `<X>`."** — payments, auth, persistence, distributed locking. Flagging shows you saw it; scoping shows you can finish.
6. **"Let me check — does this approach make sense before I go deeper?"** — every five minutes.
7. **"That is a fact, this is a policy."** — when you keep pricing out of `Ticket`, eviction out of `Cache`, validation out of `Order`. Facts are value objects; policies are strategies.
8. **"The race lives here."** — pointing at one method. Naming the exact line where two threads collide is worth more than any lock.
9. **"I'd write the test for this first."** — the main flow or the race; shows testability thinking without spending minutes on tests.
10. **"Here is the trade-off I am making."** — a row of *you gain / you sacrifice* for the biggest decision (CAS vs lock, enum vs hierarchy, in-memory vs persisted).

## Phrases to avoid

"It depends" without finishing the sentence; "we can use microservices" in an LLD round; "I'd just use a library" for the thing being tested (the LRU, the rate limiter); "this is the standard solution" (there is none); "I don't think concurrency matters here" (it always matters to the interviewer).

## Where in the 45 minutes each phrase lands

```mermaid
flowchart LR
    c["0-4 clarify<br/>'out of scope, worth flagging'"] --> e["4-6 entities"]
    e --> d["6-14 diagram<br/>'using X because…'<br/>'composition over inheritance'"]
    d --> a["14-19 API<br/>'fact vs policy'"]
    a --> k["19-24 concurrency<br/>'the race lives here'<br/>'single-threaded works, but…'"]
    k --> h["24-39 code<br/>'I'd test this first'"]
    h --> b["39-45 buffer<br/>'if we later need X…'<br/>'the trade-off I'm making'"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Red Flags & Golden Phrases — Where in the 45 minutes each phrase lands.excalidraw]]
> [[Red Flags & Golden Phrases — Where in the 45 minutes each phrase lands.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Self-check after a mock

Score yourself on the red flags: each one you hit costs a point out of sixteen; fewer than three hits is an SDE-2 round. Then count the golden phrases you said *with the decision attached*; five or more, and the interviewer heard a designer. Record both in the [[LLD Interview Rubric]] table.

## Related
- [[45-Minute LLD Framework]] — the minute budgets the phrases attach to
- [[LLD Interview Rubric]] — the graded dimensions behind the red flags
- [[Design Patterns Overview]] — which patterns to justify and which to skip
- [[Concurrency in LLD Interviews]] — the three sentences in full
- [[Java Idioms for LLD]] — the code that avoids the "public fields" and "strings everywhere" flags
