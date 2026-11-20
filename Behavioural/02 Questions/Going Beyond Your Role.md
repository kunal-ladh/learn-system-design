---
title: Going Beyond Your Role
type: question
category: Generic
themes: ["Ownership", "Leadership Without Authority"]
stories: ["[[Observability Uplift with Datadog and OpenTelemetry]]", "[[Security Remediation Waves]]", "[[Greenfield Lending Offers Service]]"]
tags: [question, generic, ownership, leadership-without-authority]
summary: "A gap nobody owned, what it was costing, and what you did about it without dropping your own work — told on the correlation-ID work that followed a two-day silent failure."
related: ["[[A Time You Improved a Process]]", "[[Taking Ownership of Something Broken]]", "[[Influencing Without Authority]]", "[[Ownership]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Going Beyond Your Role

> [!abstract] What they are really asking
> "Do you only close your own tickets, or do you notice what the team needs and pick it up — without dropping what you already owe?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: describing your normal job with enthusiasm. "Beyond" needs a boundary you crossed and a reason you crossed it.)

## What they are really assessing
Initiative with judgement: you saw a gap nobody owned, sized what it cost, fixed it without neglecting your commitments, and made the fix stick. At SDE-2 they also check that you told someone — silent heroics that surprise your lead are a negative signal, not a positive one.

## Best stories
- [[Observability Uplift with Datadog and OpenTelemetry]] — the ticket was a bug; the extra work was fixing the reason the bug took two days to find.
- [[Security Remediation Waves]] — scanning and secret hygiene carried across ten-plus services while feature work continued.
- [[Greenfield Lending Offers Service]] — patching a service's vulnerabilities before switching it off, when nobody would have checked.
- Also usable: [[Building Bharat Agent Onboarding from Scratch]], [[Dual-Auth System for Inventory Manager]].

## Answer outline
1. The boundary (10 s): what your assigned work was.
2. The gap you noticed and what it was costing (15 s).
3. What you did, and how you fitted it around your commitments (30 s).
4. Who you told, and how it was adopted (15 s).
5. The result, and what is still open (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

In August 2024 an insurance-debit worker in our Bharat VAS service was failing silently. My task was the bug. It took seven-plus pull requests over two days to find, because the only way to see where a message died was to add a log line, deploy and look again. The fault itself was small — the Kafka payload builder was not serialising one field correctly — and fixing it closed the ticket.

What I did beyond the ticket was fix the reason it had taken two days. Our Node logger already carried a correlation ID inside the API process, but the ID stopped at Kafka. In the same change I put it into the Kafka payload so a request could be followed into the worker. Later I fixed the worker's logging context so consumer logs carry it too, and on the Java services I added an MDC filter and a task decorator so the context survives thread hand-offs.

Nobody had asked for that `<confirm>`, so I kept each piece to a small pull request beside feature work `<add: who you told, and when>`. A failure on those paths is now traced rather than guessed `<add metric: time to diagnose before and after>`. What I would still add is consumer-lag alerting, so the next one reaches us as an alert.

## Traps
> [!warning] What a weak answer sounds like
> "I stayed late to finish my tickets" — that is your role. Or a side project nobody adopted, or work inside another team's system that they never agreed to. Also weak: no cost. If the thing you fixed was not hurting anyone, it was a hobby.

## Follow-ups
1. "Did anyone ask you to do it?" — answer exactly. If it was assigned, tell it as ownership, not as beyond-role.
2. "What did you drop to make time?" — nothing silently: small pull requests beside feature work; say what slipped if anything did.
3. "How do you know it was worth it?" — one later incident it shortened, or a before/after.
4. "When should you not go beyond your role?" — when it is someone else's system and they have not agreed, or when it risks a commitment your lead does not know is at risk.

## Related
### Themes
- [[Ownership]] · [[Leadership Without Authority]]
### Other questions
- [[A Time You Improved a Process]]
- [[Taking Ownership of Something Broken]]
- [[Influencing Without Authority]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Was the correlation-ID work my own initiative or asked for? Phrase the answer to match.
- [ ] One later incident that the correlation IDs shortened (`<add metric>`).
- [ ] Who did I tell at the time, and what did they say?
