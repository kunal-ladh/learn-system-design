---
title: STAR Method for SDE-2
type: framework
tags: [framework, star, answer-structure]
aliases: [STAR, STARR, STAR with reflection, Situation Task Action Result]
summary: "STAR with a reflection on the end, weighted 10/10/60/20: two sentences of situation, one of task, most of the time on your decisions and why, a result with a number, and one honest line on what you would change — in the first person."
related: ["[[Answer Timing & Structure]]", "[[Story Selection Matrix]]", "[[Follow-up Probes and How to Handle Them]]", "[[Red Flags to Avoid]]", "[[Rehearsal Protocol]]"]
created: 2026-11-20
updated: 2026-11-20
---

# STAR Method for SDE-2

> [!abstract] In one sentence
> Situation, Task, Action, Result — plus a Reflection — weighted 10/10/60/20, told in the first person, with a number in the result: it is the shape every story in this vault is written in.

**Map:** [[Frameworks MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> In a 90-second answer, how many seconds should the Action take? Most people give it thirty and spend the rest setting the scene. Guess, then check the table.

## The shape

| Part | Share | In a 90-second answer | What it must contain | The usual fault |
|---|---|---|---|---|
| **S**ituation | 10% | about 10 s, two sentences | Which system, what was at stake, when | A history of the company and the team |
| **T**ask | 10% | about 10 s, one sentence | What *you* were accountable for | The team's goal, not yours |
| **A**ction | 60% | about 50 s | Three or four decisions, each with its reason and the alternative you rejected | A list of technologies |
| **R**esult | 20% | about 20 s | A number, what it meant for the business — and one line of reflection | "It went live." |

```mermaid
flowchart LR
    s["Situation<br/>10%: which system,<br/>what was at stake"] --> t["Task<br/>10%: what was mine"]
    t --> a["Action<br/>60%: decisions<br/>and why"]
    a --> r["Result<br/>20%: a number and<br/>what it meant"]
    r --> f["Reflection<br/>one line: what I<br/>would change"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[STAR Method for SDE-2 — The shape.excalidraw]]
> [[STAR Method for SDE-2 — The shape.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



The interviewer is grading the Action. Situation and Task exist only so that the Action makes sense; if you are thirty seconds in and have not said what you did, cut.

## What makes it an SDE-2 answer

An SDE-1 answer describes tasks completed. An SDE-2 answer describes decisions made. For each action, add one of:

- **Why** — the constraint that decided it ("the traffic was one-directional, so…").
- **Instead of what** — the alternative you took seriously.
- **At what cost** — what you gave up.
- **And then** — what you did after it shipped: ran it, fixed it, upgraded it, handed it over.

Three decisions with reasons beat eight steps without them.

## The "I" and "we" rule

Use **I** for decisions and actions that were yours; use **we** for context and for delivery that was shared. The test: could the interviewer write down what *you* did?

| Instead of | Say |
|---|---|
| "We migrated the service to Spring Boot 3." | "I led the migration: I mapped every dependency first, removed a dead connector before upgrading, and fixed the bean cycles that appeared. `<who reviewed, who tested>`." |
| "We built the fund-transfer system." | "I built the transfer path in the transaction service — limits, duplicate checks, the callback. The connector to the bank was another team's." |
| "I built the risk engine from scratch." | "I built major parts of it in my first four months — the validators, an external data integration and the approval workflow — inside a team." |
| "We had an incident and fixed it." | "I reverted the change set first, then redesigned the endpoint with a cap." |

Over-claiming is as damaging as under-claiming. The accurate sentence is the stronger one, because it survives the follow-up "what did you personally do?".

## Quantify — the ladder

Go down this ladder until you reach something you can defend:

1. **An exact number** you can source: "sixty-plus commits between May and July 2025".
2. **A range**: "between ten and twenty services".
3. **An order of magnitude with its source**: "thousands of agents — the product team's figure".
4. **A before and after**: "from unbounded to one hundred entries per request".
5. **A qualitative result with evidence**: "the consumer group has been stable in all three environments since".

Never go off the bottom of the ladder by inventing. In this vault a missing number is written `<add metric>` and the story stays `verified: false` until you have replaced it.

What counts as a number in backend work: volume, latency, error rate, time to diagnose, time to deploy, incidents, findings closed, people or teams unblocked. A commit count is scale-of-work context — use one, once ("544 commits over seventeen months"); it is never the result.

## The reflection

One or two sentences, in two halves: a specific thing you would do differently, and the general rule you took from it.

- "I had allowed any batch size. Every bulk API I write now starts with three numbers: the maximum batch, the publish rate, and what the consumer can absorb."
- "An approval is a state change that happens once. I now ask 'what if this arrives twice?' before writing any handler."

It is not self-punishment and it is not a disguised boast. If your reflection would also fit somebody else's story, it is too vague.

## Worked example

[[Bulk Transaction Sync with Rate Limiting]], mapped onto the shape:

| Part | Content |
|---|---|
| Situation | The ledger service needed a way to re-sync transactions for many customers at once. |
| Task | I built the API: take a list or file of customers, publish one sync event per customer to Kafka. |
| Action | Chose asynchronous fan-out over a synchronous loop. Shipped the first version with no upper bound — the mistake. When stability suffered, reverted the change set, fifty commits, before diagnosing. Re-shipped with a cap of 2,000 entries per request, then 100; rejected requests get a clear message. Added a log line before each publish. |
| Result | A bounded, traceable bulk path that has stayed in production. `<add metric: what degraded, time to roll back>` |
| Reflection | An internal endpoint is still an endpoint. Three numbers before the handler exists. |

## Faults

> [!warning] What a weak STAR sounds like
> - Forty seconds of Situation.
> - A Task that belongs to the team.
> - An Action that is a technology list: "we used Kafka, Redis and Kubernetes".
> - A Result with no number and no consequence.
> - No reflection, or "I would communicate better".
> - The same story stretched to fit a question it does not answer — see [[Story Selection Matrix]].

## Related

- Timing and the three lengths: [[Answer Timing & Structure]]
- Which story for which question: [[Story Selection Matrix]]
- What comes after the answer: [[Follow-up Probes and How to Handle Them]]
- What to avoid: [[Red Flags to Avoid]]
- How to practise: [[Rehearsal Protocol]]
- Stories written in this shape: [[Building Bharat Agent Onboarding from Scratch]], [[Kafka Consumer Rebalancing Incident]], [[Ledger Service Java 8 to 17 Migration]]

## Open questions

- [ ] Which of my stories still has a Result with no number?
- [ ] Record one story and time each part: is my Action really 60%?
