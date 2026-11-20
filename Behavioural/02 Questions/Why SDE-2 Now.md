---
title: Why SDE-2 Now
type: question
category: Generic
themes: ["Ownership", "Leadership Without Authority"]
stories: ["[[Building Bharat Agent Onboarding from Scratch]]", "[[Spring Boot 3 Migration with Zero Downtime]]", "[[Security Remediation Waves]]"]
tags: [question, generic, ownership, leadership-without-authority]
summary: "Prove you already operate at SDE-2 scope — end-to-end service ownership, cross-service migrations, production accountability — so the title is a recognition, not a bet."
related: ["[[Why Are You Leaving Niyo]]", "[[A System You Own End to End]]", "[[Going Beyond Your Role]]", "[[Ownership]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# Why SDE-2 Now

> [!abstract] What they are really asking
> "Show me evidence you are already doing SDE-2 work, so hiring you at that level is low-risk" — the burden of proof is on scope, not years.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: arguing from tenure — "it has been three years" — instead of from scope.)

## What they are really assessing
Whether your definition of SDE-2 matches theirs: owning a system rather than tickets, making design decisions others follow, being accountable for production, and raising the bar for people around you. They want three concrete proofs, not a self-assessment.

## Best stories
- [[Building Bharat Agent Onboarding from Scratch]] — a whole service, architecture to production, as sole developer.
- [[Spring Boot 3 Migration with Zero Downtime]] — cross-service platform work with production risk, led not assigned.
- [[Security Remediation Waves]] — proactive, unasked-for work that raised the baseline across repos.

## Answer outline
1. Your definition of SDE-2 (10 s): owns a system end to end, makes decisions others build on, accountable in production.
2. Proof 1 — built and own a service (20 s).
3. Proof 2 — led migrations across services (20 s).
4. Proof 3 — raised the bar beyond your tickets (15 s).
5. The honest gap and why this role closes it (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

For me SDE-2 means three things: you own a system rather than tasks inside someone else's, you make design decisions that other engineers build on, and you are accountable when it breaks in production. I have been doing all three since mid-2024.

I built the agent onboarding service for NSDL Payments Bank from scratch as the sole developer — 544 commits — including the multi-channel API design, the background-verification flow with face match and PDF reports, Kafka-based activity tracking, and the Facets Cloud migration. Those were my design calls, and when the service breaks in production I am the one who fixes it.

Beyond my own service, I led the Spring Boot 2-to-3 migration on Bharat customer service and the Java 8-to-17 migration on the ledger service, both without downtime, and the Kafka cluster migration across six-plus services. I also carried the security remediation across those repositories — Trivy, OSV and Sonar findings cleared service by service `<say whether this was assigned or your own initiative>`.

The gap I am honest about is scale: our traffic is partner-bank scale, not consumer-internet scale, and that is exactly what I want this role to stretch.

## Traps
> [!warning] What a weak answer sounds like
> "I have three years of experience", "my manager said I am ready", or a list of technologies. Also weak: claiming you did everything alone on a team project — the interviewer will probe and the credibility loss is total. Say "sole developer" only where it is literally true (agent onboarding).

## Follow-ups
1. "What would an SDE-2 have done differently on your biggest project?" — name one design decision you would revisit (see [[A Technical Decision You Regret]]).
2. "Give an example of a decision others built on." — the /ag, /app, /wb controller split; the dual-auth pattern reused for S2S.
3. "Where are you still SDE-1?" — the scale gap; or estimation (see [[How You Estimate Work]]).
4. "Have you mentored anyone?" — bridge to [[A Time You Mentored Someone]].

## Related
### Themes
- [[Ownership]] · [[Leadership Without Authority]]
### Other questions and frameworks
- [[Why Are You Leaving Niyo]]
- [[A System You Own End to End]]
- [[Going Beyond Your Role]] · [[Behavioural Round Formats]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Confirm whether you are formally on-call for the services you own (the "pager" claim must be literally true).
- [ ] Get a defensible traffic or user number for at least one service (`<add metric>`).
