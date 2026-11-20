---
title: A Project You Are Most Proud Of
type: question
category: Generic
themes: ["Ownership", "Technical Trade-offs", "Customer & Business Impact"]
stories: ["[[Building Bharat Agent Onboarding from Scratch]]", "[[Background Verification with Face Match and PDF Reports]]", "[[Five Microservices for the Utkarsh Neobank]]"]
tags: [question, generic, ownership, technical-trade-offs, customer-business-impact]
summary: "Your flagship story — agent onboarding, built solo from invite to activation — told as architecture decisions plus business outcome, with the hardest part named before they ask."
related: ["[[A System You Own End to End]]", "[[Tell Me About Yourself]]", "[[Simplifying Something Complex]]", "[[Ownership]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# A Project You Are Most Proud Of

> [!abstract] What they are really asking
> "Show me the best work you have done, and let me judge how you think about design, trade-offs and impact from it" — your choice of project is itself the first answer.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: pride in effort — "544 commits" — instead of pride in decisions and outcomes.)

## What they are really assessing
What you consider good work. They listen for: a clear problem, decisions you made and why, something that was hard, a measurable or at least business-legible result, and what you would change. "Proud" is a cue for ownership, not for modesty.

## Best stories
- [[Building Bharat Agent Onboarding from Scratch]] — the flagship: architecture, compliance, events, platform, all yours.
- [[Background Verification with Face Match and PDF Reports]] — the zoom-in if they want one feature end to end.
- [[Five Microservices for the Utkarsh Neobank]] — the alternative if the role values breadth or NestJS.

## Answer outline
1. Problem and stakes (10 s): NSDL PB needed agents onboarded with compliance checks; nothing existed.
2. What you built (20 s): the lifecycle — invite, OTP login, risk, BGV, approvals, activation.
3. Two design decisions and why (30 s): multi-channel controllers; worker pattern with Kafka and SQS.
4. Hardest part (15 s): BGV correctness and PII; or circular Spring Security config under approval flow.
5. Result and reflection (15 s): live, full lifecycle; what you would change.

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

The agent onboarding service for NSDL Payments Bank. In October 2024 there was nothing — the bank needed a way to invite field agents, verify them, and activate them to onboard customers, and I was the only developer on it for seventeen months.

I designed it around three channels — `/ag` for agents, `/app` for the mobile app, `/wb` for the web backoffice — so each client's API could evolve independently with its own permissions. Async work runs through a worker pattern: Kafka workers for onboarding and activity events, and an SQS-driven cron worker for dormancy tracking with a grace period.

The hardest piece was background verification: Digio face match, a PDF report generated from HTML templates with PDFBox, PAN masked in the report, and a dedicated BGV-officer role. One bug I still remember is the face-match score arriving as a string instead of a number — a reminder that partner payloads need schema checks, not trust.

It went live with the full invite-to-activation lifecycle and I later migrated it to Facets Cloud with Datadog APM and Secrets Manager. If I did it again I would add integration tests from day one instead of temporary test endpoints.

## Traps
> [!warning] What a weak answer sounds like
> A feature list with no decisions, no hard part, no result; or "we" throughout so the interviewer cannot tell what you did; or choosing a small bug fix because it is easy to tell. Do not lead with commit counts — use them once, as evidence of sole ownership, then move on.

## Follow-ups
1. "Why three controller packages instead of one API with roles?" — independent evolution per client, permission boundaries, app-version gating.
2. "How did you test it?" — be honest: unit tests on activity-log and cron services, UAT test endpoints removed before prod; see [[How You Ensure Code Quality]].
3. "What broke in production?" — NPEs in the BGV flow, readiness probes fixed by separating the metrics port.
4. "How many agents does it handle?" — `<add metric>`; have the number or say you will confirm.

## Fintech angle
Name the compliance pieces unprompted: risk-engine check before activation, BGV with face match, PAN masking, RBAC for the BGV officer, mobile numbers removed from URL paths. That is what a fintech hiring manager is grading.

## Related
### Themes
- [[Ownership]] · [[Technical Trade-offs]] · [[Customer & Business Impact]]
### Other questions
- [[A System You Own End to End]]
- [[Simplifying Something Complex]]
- [[Handling PII and Compliance]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Get agent volume and activation numbers (`<add metric>`).
- [ ] Confirm the team context: who did the frontend, who owned product, who reviewed your PRs.
