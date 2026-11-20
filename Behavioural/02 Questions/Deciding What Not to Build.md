---
title: Deciding What Not to Build
type: question
category: Hiring Manager
themes: ["Ambiguity & Prioritisation", "Technical Trade-offs"]
stories: ["[[Lambda to Kubernetes Consolidation]]", "[[Greenfield Lending Offers Service]]", "[[Configurable Risk Engine with Maker-Checker]]", "[[Bulk Transaction Sync with Rate Limiting]]"]
tags: [question, hiring-manager, ambiguity-prioritisation, technical-trade-offs]
summary: "Three sizes of not-building — a second file format removed, half a migration deliberately left where it was, and a whole service that in hindsight was more surface than the bet needed — and the test you now apply first."
related: ["[[A Time You Said No]]", "[[A Time You Made a Trade-off]]", "[[Prioritising When Everything Is Urgent]]", "[[Ambiguity & Prioritisation]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Deciding What Not to Build

> [!abstract] What they are really asking
> "Do you understand that every line you ship is something the team has to run — and can you say no to your own ideas?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: only describing things other people stopped you building. They want your own restraint.)

## What they are really assessing
Product and operational judgement: can you weigh the cost of owning something against its value, choose the smallest thing that answers the question, and delete what does not earn its keep. An example where you over-built, told plainly, is the most convincing evidence that you have learnt this.

## Best stories
- [[Lambda to Kubernetes Consolidation]] — not migrating everything: the callback and queue processing stayed on Lambda because they fitted it.
- [[Greenfield Lending Offers Service]] — the over-build: three environments, a pipeline and Kafka for a service switched off seven months later.
- [[Configurable Risk Engine with Maker-Checker]] — CSV support built and then removed in favour of Excel only.
- [[Bulk Transaction Sync with Rate Limiting]] — not supporting unbounded requests.
- Also usable: [[Five Microservices for the Utkarsh Neobank]], [[Pushing Back on Scope or Deadline]].

## Answer outline
1. Small: a feature I removed (15 s).
2. Medium: a migration I deliberately did not finish (20 s).
3. Large: something I over-built, and the question I did not ask (25 s).
4. The test I apply now (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

Three examples, in increasing size.

Small. On our risk engine I had built bulk upload and download in both CSV and Excel. The risk team worked in Excel. I removed CSV: one format, one parser to keep correct `<confirm whose call it was>`.

Medium. When we consolidated a payments-bank service from a large Lambda function onto Kubernetes, the tidy thing would have been to move everything. I did not. The bank's callback endpoint and a queue consumer are occasional, event-shaped work — a good fit for Lambda — so they stayed, and only the long-running API and the Kafka workers moved. Not building the second half of that migration was the decision.

Large, and the one I learnt most from. I built a lending-offers service for a partnership: three environments, a full pipeline, Kafka, real-time consent updates. It was switched off about seven months after it started, when the business need changed. The engineering was sound, but I now think I built more surface than the bet justified. The question I did not ask at the start was: what number makes this a success, and what is the cheapest version that would tell us?

So my test before building anything is: who is waiting for it, what happens if we do not build it, and what is the smallest thing that answers the question. And I count deletion as output — on the framework upgrades I have led, removing dead code came first, and it made everything after it easier.

## Traps
> [!warning] What a weak answer sounds like
> "Product decides what we build." That abdicates the engineering half: cost, risk and operations. Also weak: restraint presented as laziness, or no example where you were the one who over-built.

## Follow-ups
1. "How would you have built the lending service more cheaply?" — one environment less, a file drop and a read API first, Kafka and real-time updates only when someone needed them.
2. "How do you push back when product wants the bigger version?" — options with costs, and a smallest version with a date.
3. "When is over-building right?" — when the cost of being wrong later is high and the foundation is cheap now: security, data model, idempotency.
4. "What have you deleted that you were proud of?" — an unused client, auto-topic-creation beans, a deprecated connector.
5. "How do you tell necessary flexibility from speculative generality?" — is there a second real use today, or only an imagined one?

## Related
### Themes
- [[Ambiguity & Prioritisation]] · [[Technical Trade-offs]]
### Other questions
- [[A Time You Said No]]
- [[A Time You Made a Trade-off]]
- [[Prioritising When Everything Is Urgent]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Whose decision was dropping CSV, and why?
- [ ] Why was the lending service switched off? Have a one-sentence, non-defensive account.
- [ ] One thing I argued we should not build, and the outcome.
- [ ] Time from first commit to first production deploy on the lending service (`<add metric>`).
