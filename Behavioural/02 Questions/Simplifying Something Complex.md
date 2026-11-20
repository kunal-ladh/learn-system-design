---
title: Simplifying Something Complex
type: question
category: Generic
themes: ["Technical Trade-offs", "Communication & Stakeholders"]
stories: ["[[Template-Based SMS Notification System]]", "[[Lambda to Kubernetes Consolidation]]", "[[Real-Time Events with Kafka MSK and SSE]]"]
tags: [question, generic, technical-trade-offs, communication-stakeholders]
summary: "Either making a system simpler or making an idea simpler for a listener — answer the one they mean. The system version is told on moving fifteen-plus SMS message types onto template IDs with placeholders."
related: ["[[A Time You Made a Trade-off]]", "[[Deciding What Not to Build]]", "[[A Time You Improved a Process]]", "[[Technical Trade-offs]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Simplifying Something Complex

> [!abstract] What they are really asking
> "Can you see the simple thing inside the complicated thing — and can you explain it so someone outside your team understands?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: answering the wrong half. Ask or decide aloud whether they mean simplifying a design or explaining something complex in simple terms.)

## What they are really assessing
Two different skills share this question. For design: whether you found the one concept that removed many special cases, and what it cost. For explanation: whether you can drop the jargon without dropping the truth. In both, the test is what got easier afterwards, and for whom.

## Best stories
- [[Template-Based SMS Notification System]] — fifteen-plus message types became template IDs with placeholders.
- [[Lambda to Kubernetes Consolidation]] — "serverless or containers" reduced to one placement rule per workload.
- [[Real-Time Events with Kafka MSK and SSE]] — a generic payload builder, so a new event is a constant and a mapper instead of a new endpoint.
- Also usable: [[Account Opening Form PDF Pipeline]], [[Background Verification with Face Match and PDF Reports]].

## Answer outline
1. State which reading you are answering (5 s).
2. What was complicated, and what the complication cost (15 s).
3. The one idea that simplified it (20 s).
4. What you removed, not only what you added (15 s).
5. What became easier, and for whom (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I will take the design reading — tell me if you meant explaining something instead.

The Bharat customer service sends SMS across the whole account lifecycle: phone number changes, deactivation warnings, card status, fees, payee addition. `<Say how the messages were built before, and what required the change — in India, transactional SMS generally has to match a pre-registered template.>`

The simplifying idea was that a message is not text; it is a notification type with a template ID and some placeholders. I gave every SMS the service sends — more than fifteen types — a template ID, sent through the shared notification service with its placeholder values. Things that had been repeated became placeholders too: the support phone number is one config value across every template.

What became easier: a message is identified by an ID rather than by text assembled in code, there is one place to see what the service can send, and when I built cross-sell messages for a credit card and a personal loan, a campaign was a campaign ID and a template rather than a new code path `<add metric: time to change a message before and after>`.

What I would add is an alert when a template ID fails at send time, with the event name in it.

## Traps
> [!warning] What a weak answer sounds like
> A refactor described in class names. If the listener cannot repeat your simplifying idea in one sentence, you have not simplified it. Also weak: "I rewrote it" with no statement of what was removed, or simplifying by deleting behaviour somebody needed.

## Follow-ups
1. "What did the simplification cost?" — a layer of indirection: you now need the map to know what a message says.
2. "How did you make sure nothing was lost?" — say how you made sure every existing message had a template before the old path was removed.
3. "Explain Kafka consumer groups to a product manager." — be ready for the explanation reading: one analogy, one consequence, no jargon.
4. "When is the complex version right?" — when the special cases are real requirements, not accidents of history.

## If they mean explaining
Use this shape: what it is in one sentence, an analogy from their world, the one consequence they care about, and what you need from them. Practise on three of your own topics: why a consumer group rebalances, why a transfer needs an idempotency key, why a migration needs a soak period.

## Related
### Themes
- [[Technical Trade-offs]] · [[Communication & Stakeholders]]
### Other questions
- [[A Time You Made a Trade-off]]
- [[Deciding What Not to Build]]
- [[A Time You Improved a Process]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] One explanation I gave to a non-engineer that worked — who, what, and what they did next.
- [ ] A number for the template work (`<add metric>`).
