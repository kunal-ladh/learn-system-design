---
title: How You Estimate Work
type: question
category: Generic
themes: ["Ambiguity & Prioritisation", "Communication & Stakeholders"]
stories: ["[[Spring Boot 3 Migration with Zero Downtime]]", "[[Ledger Service Java 8 to 17 Migration]]", "[[Facets Cloud Migration of Agent Onboarding]]", "[[Pushing Back on Scope or Deadline]]"]
tags: [question, generic, ambiguity-prioritisation, communication-stakeholders]
summary: "A method you actually use — break down, separate the unknowns, compare with a similar past piece, pick a milestone that cannot lie, re-estimate out loud — with the migrations as the worked example."
related: ["[[A Time You Missed a Deadline]]", "[[Prioritising When Everything Is Urgent]]", "[[Delivering Under Pressure]]", "[[Ambiguity & Prioritisation]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# How You Estimate Work

> [!abstract] What they are really asking
> "When you tell me three weeks, what is behind the number — and what do you do when it turns out to be five?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: claiming your estimates are accurate. Nobody's are. They want a method and a habit of re-estimating early.)

## What they are really assessing
Whether an estimate from you is information or optimism. Signals: you decompose, you name unknowns separately from known work, you use a reference class instead of intuition, you give a range with what drives the top end, and you say so the day the range changes.

## Best stories
- [[Spring Boot 3 Migration with Zero Downtime]] — the first upgrade: no reference class, and "it compiles" as a milestone that misled.
- [[Ledger Service Java 8 to 17 Migration]] — the second: a reference to estimate from, and a better first milestone.
- [[Facets Cloud Migration of Agent Onboarding]] — a platform move estimated by inventory: every config value, secret and pipeline step listed first.
- [[Pushing Back on Scope or Deadline]] — what you do when the estimate and the date disagree.

## Answer outline
1. One sentence: an estimate is a range plus the thing that drives its top end (10 s).
2. Break down and separate known work from unknowns (15 s).
3. Reference class: the most similar thing I have done (15 s).
4. A first milestone that cannot lie (15 s).
5. Re-estimate at that milestone, out loud (15 s).
6. The example (20 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I give an estimate as a range, and I say what drives the top of it.

To get there I do four things. I break the work into pieces small enough to reason about. I separate what I know how to do from what I have not done before and list the unknowns by name, because they are where the time goes. I look for a reference: the most similar piece of work I have finished, and how long it really took. And I pick a first milestone that cannot lie to me.

The migrations taught me the last two. The first time I moved a service to Spring Boot 3 I had no reference, and my milestone was that it compiles. That is a milestone that lies — a framework upgrade that compiles can still fail at start-up on bean wiring, and those start-up failures were where the remaining effort was `<confirm how far out the first estimate was>`. So when I planned the ledger service's larger jump, from Java 8 to 17, I had a reference to size it against, and I set the first milestone as: it starts in UAT with the worker running. Everything before that is discovery; I re-estimate when I reach it and tell people the new range that day.

When the range and the deadline disagree, I do not shrink the estimate. I bring options: less scope by the date, everything later, or everything by the date with a named risk that someone senior accepts.

## Traps
> [!warning] What a weak answer sounds like
> "I add a buffer." "I am usually pretty accurate." No decomposition, no unknowns, no reference, no re-estimation. Also weak: estimates in ideal days with no mention of reviews, environments, other teams or the bank's lead times.

## Follow-ups
1. "Tell me about an estimate you got badly wrong." — a real one, how early you said so, what you re-cut.
2. "How do you estimate something you have never done?" — time-box a spike, then estimate; say how long the spike is.
3. "Your manager wants a single date." — give the date at the confidence they need and say what it assumes.
4. "What do you include that people forget?" — review rounds, environment and pipeline work, partner lead times, roll-out and soak.
5. "How do you estimate for someone else?" — you do not; you ask them and ask what would make it double.

## Related
### Themes
- [[Ambiguity & Prioritisation]] · [[Communication & Stakeholders]]
### Other questions
- [[A Time You Missed a Deadline]]
- [[Prioritising When Everything Is Urgent]]
- [[Delivering Under Pressure]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] My worst estimate: the number I gave, the number it took, and when I told someone.
- [ ] Is the "it compiles" lesson true for me, or have I borrowed it? Replace it with my own if not.
- [ ] Lead times I now ask about before estimating (app releases, bank template registration, partner UAT windows) — which of these has really bitten me?
