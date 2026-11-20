---
title: Designing for Auditability
type: question
category: Fintech
themes: ["Security & Compliance", "Technical Trade-offs"]
stories: ["[[Configurable Risk Engine with Maker-Checker]]", "[[Background Verification with Face Match and PDF Reports]]", "[[Dual-Auth System for Inventory Manager]]"]
tags: [question, fintech, security-compliance, technical-trade-offs]
summary: "An audit trail answers who, what, when and on whose authority without anyone having to remember — shown through maker-checker on risk rules, an activity log with approver details, an audit-event module with an error topic, and identity propagated downstream."
related: ["[[Handling PII and Compliance]]", "[[A Compliance Constraint That Changed Your Design]]", "[[Approaching Reconciliation]]", "[[Security & Compliance]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Designing for Auditability

> [!abstract] What they are really asking
> "Six months from now an auditor asks who changed this and why. Can your system answer without you in the room?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: "we log everything". Logs are not an audit trail: they rotate, they are unstructured, and they are missing exactly when something fails.)

## What they are really assessing
Whether you design the evidence along with the feature. Signals: the record is part of the mechanism (an approval is the record), it identifies a person rather than a service, it is written even on failure, and it cannot be quietly edited. A real bug you fixed in an audit path is worth more than a perfect design.

## Best stories
- [[Configurable Risk Engine with Maker-Checker]] — audit by construction: a change takes effect only when a second person approves it.
- [[Background Verification with Face Match and PDF Reports]] — an activity log through every step, and a generated report as evidence.
- [[Dual-Auth System for Inventory Manager]] — the caller's identity carried to downstream services, so their records name a person.
- Also usable: [[Building Bharat Agent Onboarding from Scratch]], [[NSDL Payments Bank Services and S2S Callbacks]], [[Account Opening Form PDF Pipeline]].

```mermaid
flowchart LR
    q["An audit trail<br/>must answer"] --> who["Who:<br/>a person, not a service"]
    q --> what["What:<br/>before and after"]
    q --> when["When:<br/>one clock, one format"]
    q --> auth["On whose authority:<br/>the approver"]
    who --> p["Propagate identity<br/>downstream"]
    what --> a["Record the change<br/>with the change"]
    auth --> m["Maker-checker:<br/>the approval is the record"]
    when --> f["Write even on failure:<br/>error topic, not silence"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Designing for Auditability — Best stories.excalidraw]]
> [[Designing for Auditability — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. The four questions an audit trail must answer (10 s).
2. Audit by construction: maker-checker (20 s).
3. An activity log that names the actor and the approver — and the bug (20 s).
4. Audit events that survive failure (15 s).
5. Identity across services (10 s).
6. The properties I design for (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

An audit trail has to answer four questions without anyone having to remember: who did it, what exactly changed, when, and on whose authority.

Three designs from my own work. On our risk engine — the rules that score customers during onboarding — changes go through maker-checker: an edit is a request, and it takes effect only when a second person approves it. That is audit by construction: the record of who proposed and who approved is the mechanism, not a log beside it. On agent onboarding, status changes and approvals write to an activity log with the current user and the approver's details — and I learnt how easy that is to get subtly wrong when I had to fix a bug in which the logged user context was incorrect. On our VAS service I built an audit-event module on Kafka: a payload builder that stamps each event with a correlation ID and its target, and if publishing fails, the event goes to an error topic rather than disappearing.

More recently, building the authentication layer for our inventory service, I added a filter that carries the caller's identity to the services it calls, so their records show the person who acted and not just the name of the calling service.

The properties I design for are these: append-only; written with the change rather than after it; a person as the actor; and never dependent on the happy path — an audit record you lose when things fail is missing exactly when you need it.

## Traps
> [!warning] What a weak answer sounds like
> "Everything is in the logs." Or an audit table that the application can update and delete. Also weak: recording the service account as the actor, or audit writes that are best-effort and silently dropped.

## Follow-ups
1. "What if the audit write fails — does the business operation fail too?" — a real trade-off; for approvals, yes; for high-volume events, an error topic and an alert.
2. "How do you stop someone editing the trail?" — append-only storage, restricted write paths, and shipping copies somewhere the application cannot reach.
3. "What was the bug in the activity log?" — the current-user context was wrong; know why, and how it was caught.
4. "How long do you retain it?" — a compliance decision; you make retention a configuration, not a habit.
5. "Is a diff library enough?" — it records what changed, not who authorised it or why; you still need the actor and the reason.

## Related
### Themes
- [[Security & Compliance]] · [[Technical Trade-offs]]
### Other questions
- [[Handling PII and Compliance]]
- [[A Compliance Constraint That Changed Your Design]]
- [[Approaching Reconciliation]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] The cause of the activity-log user-context bug, and how it was found.
- [ ] What consumes the audit error topic? Is there an alert on it?
- [ ] What the object-diff library in the inventory service is attached to — read the code before citing it.
- [ ] Has an audit or compliance review ever used one of these trails? What did they ask for?
