---
title: Handling Ambiguous Requirements
type: question
category: Generic
themes: ["Ambiguity & Prioritisation", "Communication & Stakeholders"]
stories: ["[[Building Bharat Agent Onboarding from Scratch]]", "[[Greenfield Lending Offers Service]]", "[[NSDL Payments Bank Services and S2S Callbacks]]"]
tags: [question, generic, ambiguity-prioritisation, communication-stakeholders]
summary: "Turning a one-line ask — 'we need agent onboarding for NSDL' — into a shipped system by finding the real constraints, building the stable core first and designing the unknowns to be cheap to change."
related: ["[[Prioritising When Everything Is Urgent]]", "[[How You Estimate Work]]", "[[Deciding What Not to Build]]", "[[Ambiguity & Prioritisation]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# Handling Ambiguous Requirements

> [!abstract] What they are really asking
> "When nobody can tell you exactly what to build, do you freeze, guess, or systematically reduce the ambiguity and ship?" — the core SDE-2 competence.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: "I asked the PM for clarity" as the whole answer — they want to see *you* resolving it.)

## What they are really assessing
How you find the constraints that are fixed (regulation, partner-bank contracts, existing systems) versus negotiable (UX, sequencing), whether you make decisions reversible where you are unsure, and whether you communicate assumptions so others can correct them. They want a method, demonstrated.

## Best stories
- [[Building Bharat Agent Onboarding from Scratch]] — the best one: a greenfield service with the lifecycle discovered feature by feature over 17 months.
- [[Greenfield Lending Offers Service]] — a partner-driven spec (ABFL CSV offers) where the file format and statuses were the ambiguity.
- [[NSDL Payments Bank Services and S2S Callbacks]] — integration ambiguity: what the bank calls back with, when, and from where.

## Answer outline
1. The ask as you received it (10 s): one line, no spec.
2. How you found the fixed constraints (20 s): regulation, partner API, existing IAM/risk/notification services.
3. What you built first and why (20 s): the stable core; the parts you designed to change.
4. How you kept assumptions visible (15 s): written, reviewed, test endpoints in UAT.
5. What changed later and how cheap it was (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

When the agent-onboarding service for NSDL Payments Bank started in October 2024, the whole lifecycle was not something I could build in one go: login and invites came first, and background verification, the business approval flow and the dormancy rules were built over the following months `<say how much of that was known at the start>`.

My approach was to separate what was fixed from what was open. Fixed: agents would log in with an OTP through our notification service; users would be provisioned in IAM; there would be a risk assessment before activation; and three kinds of client — agents, the mobile app and the web back-office — would call the service. Open: the exact verification steps, the approval levels and the activity rules.

So I built the stable core first — OTP login, the invite with document upload, IAM provisioning, the risk check — and structured the service in three controller channels, so that each client's API could change without disturbing the others. Where behaviour was likely to change, I kept it as explicit state: flags for whether an agent is background-verified and whether customer onboarding is allowed, and an activity log.

When verification with a face match, the approval flow and the dormancy grace period were built later, each was added on that core `<confirm how much earlier work had to be redone>`.

`<How you checked your assumptions: who you confirmed them with, and where they were written down.>` What I would do the same way again is build the part that cannot change first, and make the uncertain parts explicit rather than guess.

## Traps
> [!warning] What a weak answer sounds like
> Waiting for a complete spec; building everything configurable "just in case"; or presenting guesses as decisions nobody agreed to. Also weak: a story where the ambiguity was trivial (a field name).

## Follow-ups
1. "What assumption turned out wrong?" — have one (e.g. email optional on invite, mobile in URL paths later removed).
2. "How did you decide the order?" — dependencies first (IAM, OTP), then compliance gates, then convenience features.
3. "How did you communicate progress against a moving target?" — the shipped-feature list per sprint, UAT test endpoints for product to try.
4. "What would you do with a bigger team?" — split by channel or by lifecycle stage; name the interfaces.

## Related
### Themes
- [[Ambiguity & Prioritisation]] · [[Communication & Stakeholders]]
### Other questions
- [[Prioritising When Everything Is Urgent]]
- [[How You Estimate Work]]
- [[Deciding What Not to Build]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Who was the product owner for agent onboarding and how were requirements actually delivered (tickets, calls, bank documents)?
- [ ] One assumption that was wrong and what it cost to fix — concrete example.
