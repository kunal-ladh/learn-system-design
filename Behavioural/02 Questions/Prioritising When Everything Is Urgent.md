---
title: Prioritising When Everything Is Urgent
type: question
category: Generic
themes: ["Ambiguity & Prioritisation", "Ownership"]
stories: ["[[Security Remediation Waves]]", "[[Five Microservices for the Utkarsh Neobank]]", "[[Facets Cloud Migration of Agent Onboarding]]"]
tags: [question, generic, ambiguity-prioritisation, ownership]
summary: "Owning a cluster of production services means feature work, security findings, migrations and incidents compete daily — show the rule you use to order them and one week where it was tested."
related: ["[[Handling Ambiguous Requirements]]", "[[Deciding What Not to Build]]", "[[A Time You Said No]]", "[[Ambiguity & Prioritisation]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# Prioritising When Everything Is Urgent

> [!abstract] What they are really asking
> "Do you have a rule for ordering work under pressure, and do you make the ordering visible so others can object?" — a judgement and transparency test.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: "I just worked on all of them" — no rule, no trade-off, no one told.)

## What they are really assessing
Whether you distinguish urgent from important, whether you weigh blast radius and reversibility, whether you negotiate scope instead of silently dropping things, and whether you protect production first. They want the rule *and* the example.

## Best stories
- [[Security Remediation Waves]] — scanner findings across repos blocking releases, arriving on top of feature work: a real triage.
- [[Five Microservices for the Utkarsh Neobank]] — five services, one developer per layer, a launch date: ordering by dependency and customer path.
- [[Facets Cloud Migration of Agent Onboarding]] — platform migration competing with product features on the same service.

## Answer outline
1. The situation (10 s): what was competing, concretely.
2. Your rule (15 s): production safety → compliance or release blockers → customer-visible commitments → everything else; prefer reversible work when unsure.
3. How you applied it that week (25 s).
4. What you deferred and who you told (15 s).
5. The result (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

Owning several production services means the queue is never short, so I use a fixed order rather than deciding afresh each time.

First, anything that is wrong in production for customers. In January 2026 a Kafka consumer in our NSDL customer service was missing messages; lost events are a correctness problem, so that went ahead of everything else `<what it displaced>`.

Second, whatever is blocking releases for everyone — in my case usually security findings. A scanner finding that stops a pipeline blocks other people's work as well as mine, so clearing it comes before my own features.

Third, commitments with an external date: something agreed with a partner bank, or tied to an app release.

Fourth, important work that is reversible and has no external date — a platform migration step, an upgrade. That moves first when the week is full, and I say so openly rather than letting it slip silently `<where you say it: stand-up, a channel, your lead>`.

So the order is customer impact, then who else is blocked, then external commitments, then reversibility. `<Add one real week: the three or four things that collided, what you did first, what waited, and who you told.>`

What makes it defensible is that it is written down, and that the person whose work waited heard it from me.

## Traps
> [!warning] What a weak answer sounds like
> Doing whatever was asked most recently or most loudly; "I worked extra hours to do everything"; or dropping work without telling the owner. Also weak: a rule with no example, or an example with no deferral — if nothing was deferred, nothing was prioritised.

## Follow-ups
1. "How did you know the Kafka issue was a correctness problem and not just lag?" — missed messages versus delayed; the consumer config.
2. "Who decided the migration could wait?" — you proposed, the team or manager agreed; say which.
3. "What if the bank date and a production bug collide?" — production first, then renegotiate the date with evidence.
4. "How do you avoid the security findings piling up again?" — bridge to [[A Time You Improved a Process]].

## Related
### Themes
- [[Ambiguity & Prioritisation]] · [[Ownership]]
### Other questions
- [[Handling Ambiguous Requirements]]
- [[Deciding What Not to Build]]
- [[A Time You Said No]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Reconstruct one real week from Jira/commits (the sample is assembled from events that happened in 2025, not necessarily the same week) and replace it.
