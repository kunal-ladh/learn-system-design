---
title: A Time You Missed a Deadline
type: question
category: Generic
themes: ["Failure & Learning", "Ambiguity & Prioritisation"]
stories: ["[[Pushing Back on Scope or Deadline]]", "[[A Mistake I Owned]]", "[[Spring Boot 3 Migration with Zero Downtime]]"]
tags: [question, generic, failure-learning, ambiguity-prioritisation]
summary: "A slipped date you saw coming, flagged early with options, and landed with a smaller scope — they grade the early warning and the re-plan, not the miss."
related: ["[[How You Estimate Work]]", "[[A Time You Failed]]", "[[Delivering Under Pressure]]", "[[Failure & Learning]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# A Time You Missed a Deadline

> [!abstract] What they are really asking
> "When a date is going to slip, how early do we find out, and what do you bring with the bad news?" — a communication and estimation question.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a miss discovered on the deadline day, or a miss blamed on a dependency.)

## What they are really assessing
Whether you track your own progress honestly, whether you escalate with options rather than excuses, and whether your estimates got better afterwards. A miss that was predicted two weeks out and re-planned is a good story; a surprise miss is a bad one regardless of cause.

## Best stories
- [[Pushing Back on Scope or Deadline]] — template: the real slip, how early you flagged it, what you re-cut.
- [[A Mistake I Owned]] — template: if the miss came from your own estimation or a defect you introduced.
- [[Spring Boot 3 Migration with Zero Downtime]] — a seed: migrations with 20+ dependency upgrades, circular-dependency and bean-configuration surprises are where estimates break; use if the migration ran longer than planned.

## Answer outline
1. The commitment and why it was made (10 s).
2. When you knew it would slip and how (15 s): the signal, not the date.
3. What you told whom, and the options you brought (20 s).
4. What actually shipped and when (15 s).
5. What changed in how you estimate (15 s).

## Sample answer
Template — the migration seed is real; the dates and conversation must be filled from memory:

"The Spring Boot 2-to-3 migration on Bharat customer service was planned as <fill: original estimate — e.g. a two-week change>. Around <fill: when — e.g. the end of week one>, it was clear that would not hold: the upgrade touched twenty-plus dependencies — Kafka, MongoDB drivers, JPA/Hibernate, Swagger, Datadog — and the real cost was not the version bumps but the bean configuration: circular dependencies that Spring Boot 3 refused to start with, lazy-loading changes, and the deprecated DCB bank-connector client that had to be removed rather than upgraded.

I flagged it to <fill: manager / team> as soon as the circular-dependency issue appeared, with three options: ship the dependency upgrades without the framework bump, extend by <fill: n> days and keep zero-downtime as the non-negotiable, or pair someone on the bean refactor. We chose <fill: option>. It shipped on <fill: date> with zero downtime.

What I changed afterwards: <fill: what you actually did differently on the next migration — for example, getting the application to start in a test environment before estimating the rest>."

## Traps
> [!warning] What a weak answer sounds like
> "I have never missed a deadline" (not credible at three years), a slip blamed on another team with no mitigation, or a miss where the first anyone heard was on the day. Also weak: heroics — "I worked nights and made it" is not a story about deadlines.

## Follow-ups
1. "Why was the original estimate wrong?" — unknown unknowns in startup wiring; no spike.
2. "How did stakeholders react?" — be honest; the early warning is what makes this a good reaction.
3. "What do you do differently now?" — spike the risky part first; see [[How You Estimate Work]].
4. "Was zero-downtime worth the delay?" — yes for a banking customer service; explain the alternative cost.

## Related
### Themes
- [[Failure & Learning]] · [[Ambiguity & Prioritisation]]
### Other questions
- [[How You Estimate Work]]
- [[A Time You Failed]]
- [[Delivering Under Pressure]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Did the Spring Boot 3 migration actually overrun? If not, pick a different real slip — do not force this seed.
- [ ] Original versus actual dates for whichever example you choose.
