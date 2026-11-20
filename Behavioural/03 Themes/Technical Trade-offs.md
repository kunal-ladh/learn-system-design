---
title: Technical Trade-offs
type: theme
tags: [theme, technical-trade-offs]
aliases: [Trade-offs, Engineering judgement, Design decisions]
summary: "Showing that you chose — two real options, the cost of each, what you gave up and how you would know you were wrong; thirteen stories carry it, so the work is choosing four and confirming which decisions were really yours."
related: ["[[Customer & Business Impact]]", "[[Reliability & Incidents]]", "[[Security & Compliance]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Technical Trade-offs

> [!abstract] In one sentence
> A trade-off answer shows that you chose: two real options, the cost of each, what you gave up, and how you would have known you were wrong.

**Map:** [[Themes MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> For your favourite design decision, name what you gave up. If nothing comes to mind, it was not a trade-off — or you did not make it.

## What it means at SDE-2

| Level | What this theme looks like |
|---|---|
| SDE-1 | Implements a design; can explain how it works. |
| SDE-2 | Makes design decisions inside a service, weighs alternatives against constraints, names the cost without being asked, and revisits the decision when the facts change. |
| Senior | Makes decisions that span services and years; sets the principles others decide by. |

## What interviewers listen for
- An alternative you took seriously, not a straw man.
- The constraint that decided it: load, team, deadline, compliance, a partner.
- The cost of your choice, said plainly.
- A tripwire: what observation would have made you revisit it.
- Whether you would choose the same again — and at ten times the scale.
- Honesty about decisions that were given to you.

```mermaid
flowchart LR
    t0["Technical<br/>trade-offs"] --> s1["Simple versus<br/>capable"]
    t0 --> s2["Safe versus<br/>convenient"]
    t0 --> s3["Sync versus<br/>async"]
    t0 --> s4["Placement and<br/>operating model"]
    t0 --> s5["Control versus<br/>speed"]
    s1 --> e1["SSE rather than<br/>WebSockets"]
    s2 --> e2["Bulk sync capped<br/>at 100 per request"]
    s3 --> e3["Bank delivery in a worker,<br/>with an S3 copy"]
    s4 --> e4["Callbacks stay on Lambda,<br/>API moves to pods"]
    s5 --> e5["Maker-checker rather than<br/>edit in place"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Technical Trade-offs — What interviewers listen for.excalidraw]]
> [[Technical Trade-offs — What interviewers listen for.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Your evidence

> [!success] Coverage: strong — choose four
> Thirteen stories. Prepare four in depth, one per tension in the diagram, and be able to say for each whether the decision was yours or the team's.

- [[Account Opening Form PDF Pipeline]] — an asynchronous worker rather than a synchronous call; delivery to the bank plus a stored copy.
- [[Background Verification with Face Match and PDF Reports]] — a report rendered from a template rather than drawn in code.
- [[Building Bharat Agent Onboarding from Scratch]] — separate API channels per client rather than one API with role switches.
- [[Bulk Transaction Sync with Rate Limiting]] — the caller's convenience against the system's safety: a hard cap.
- [[Configurable Risk Engine with Maker-Checker]] — approval before effect rather than edit-in-place with a log.
- [[Dual-Auth System for Inventory Manager]] — one filter chain for two kinds of caller rather than two mechanisms.
- [[Five Microservices for the Utkarsh Neobank]] — a BFF in front of the services, and where validation should live.
- [[Fund Transfers with Limits, OTP and Duplicate Prevention]] — the limit enforced in one service; duplicates stopped at two points.
- [[Kafka Migration from Confluent to AWS MSK]] — security and replica settings chosen per environment rather than one configuration everywhere.
- [[Lambda to Kubernetes Consolidation]] — placement per workload: event-shaped work stays on Lambda, long-lived work moves to pods.
- [[NSDL Payments Bank Services and S2S Callbacks]] — being called by the bank rather than polling it.
- [[Real-Time Events with Kafka MSK and SSE]] — SSE rather than WebSockets; the stream as a hint, the database as the truth.
- [[Template-Based SMS Notification System]] — template IDs with placeholders rather than text assembled in code.

Also touches this theme (not tagged with it):
- [[Ledger Service Java 8 to 17 Migration]] — one large release with a soak rather than two staged releases.

## Questions that probe it
- **Generic:** [[A Project You Are Most Proud Of]] · [[A Technical Decision You Regret]] · [[A Time You Made a Trade-off]] · [[How You Keep Up With Technology]] · [[Simplifying Something Complex]] · [[Your Strengths]]
- **Fintech:** [[A Compliance Constraint That Changed Your Design]] · [[Designing for Auditability]] · [[Idempotency in Payments]] · [[Money-Movement Correctness]] · [[Regulated-Environment Trade-offs]] · [[Testing Financial Flows]]
- **Hiring Manager:** [[A System You Own End to End]] · [[Deciding What Not to Build]]

## Phrases that signal maturity
- "The two real options were…"
- "What decided it was…"
- "What I gave up was…"
- "I would have revisited it if I had seen…"
- "That one was the team's decision; here is why I agree with it."
- "At ten times the load I would change…"

## Anti-patterns
> [!warning] What loses points
> - "We chose the best option" — no cost, so no trade-off.
> - A straw-man alternative nobody would have picked.
> - Claiming a decision that was handed to you.
> - Technology names instead of reasons.
> - No idea how you would know it was wrong.

## Gaps to close
- [ ] For each of the thirteen: was the decision mine, shared, or given? Mark it in the story.
- [ ] The rejected alternatives in the story notes are reconstructions — strike any I did not actually consider.
- [ ] Pick the four I will prepare in depth and rehearse the ten-times-scale follow-up for each.

## Related
### Neighbouring themes
- [[Customer & Business Impact]] · [[Reliability & Incidents]] · [[Security & Compliance]]
### Frameworks
- [[Follow-up Probes and How to Handle Them]] · [[Answer Timing & Structure]] · [[Story Selection Matrix]]
