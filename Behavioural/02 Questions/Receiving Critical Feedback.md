---
title: Receiving Critical Feedback
type: question
category: Generic
themes: ["Mentoring & Growth", "Failure & Learning"]
stories: ["[[Mentoring and Code Review]]", "[[A Mistake I Owned]]", "[[Greenfield Lending Offers Service]]"]
tags: [question, generic, mentoring-growth, failure-learning]
summary: "Feedback you did not enjoy, what you did with it in the following month, and the evidence it changed your work — the interviewer is checking coachability, not humility theatre."
related: ["[[Your Biggest Weakness]]", "[[Giving Difficult Feedback]]", "[[A Time You Failed]]", "[[Mentoring & Growth]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Receiving Critical Feedback

> [!abstract] What they are really asking
> "When someone tells you something uncomfortable about your work, what happens next?" — a coachability test; they want the behaviour change, not the feeling.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: feedback that was secretly a compliment — "you take on too much".)

## What they are really assessing
Whether you can repeat the feedback accurately without softening it, whether you separated your reaction from your response, whether you asked for specifics, and whether there is observable evidence of change. They also notice if you dismiss the giver.

## Best stories
- [[Mentoring and Code Review]] — template: a review comment or 1:1 feedback that stung and changed how you work.
- [[A Mistake I Owned]] — template: feedback that arrived attached to a mistake.
- [[Greenfield Lending Offers Service]] — a small real seed: PR feedback on the greenfield service (Retrofit client as a singleton, removing unused methods and constants) — early review shaping your defaults.

## Answer outline
1. The feedback, verbatim-ish, and who gave it (15 s).
2. Your first reaction, honestly, and what you did instead of acting on it (10 s).
3. The clarifying question you asked (10 s).
4. What you changed, specifically (20 s).
5. The evidence it held, and what you still watch for (15 s).

## Sample answer
Template — fill with the real feedback; the lending-service seed is real but small, so use it only if nothing stronger exists:

"When I was building the lending offers service from scratch in late 2024, the first substantial review I got was not about the business logic — it was <fill: the reviewer's words — e.g. 'you are creating a new Retrofit client per call, and there is a lot of code here nobody asked for'>. My honest first reaction was defensive: it was a greenfield service and I had been moving fast. I did not reply for an hour.

Then I asked <fill: the clarifying question — e.g. which of the unused pieces they would keep if the requirements grew>, and the answer was 'none — add it when it is needed'. So I changed two things: the HTTP client became a singleton with connection pooling, and I removed the speculative methods and constants in the same PR rather than defending them. More importantly I changed my default for new services: build the thin version, add on demand.

The evidence it held is the <fill: later example — e.g. agent onboarding service, where I removed temporary endpoints before every production release and kept modules to what the lifecycle actually needed>. What I still watch for is the same instinct showing up as over-configurable code."

## Traps
> [!warning] What a weak answer sounds like
> Feedback you disagreed with and explained away; feedback about a soft trait with no behaviour attached; or a story that ends at "I thanked them". Also weak: naming the giver as wrong in hindsight.

## Follow-ups
1. "What feedback have you received that you *did* disagree with?" — have one, and show you still tested it.
2. "How do you ask for feedback now?" — specific question after a PR or a release, not "any feedback?".
3. "What would your current reviewer say you still do?" — bridge to [[Your Biggest Weakness]].

## Related
### Themes
- [[Mentoring & Growth]] · [[Failure & Learning]]
### Other questions
- [[Your Biggest Weakness]]
- [[Giving Difficult Feedback]]
- [[A Time You Failed]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Find the strongest real piece of critical feedback (performance review, 1:1, a hard PR) — the sources only show review-driven code changes, not the conversations.
