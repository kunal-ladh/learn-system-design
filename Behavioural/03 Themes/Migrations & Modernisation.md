---
title: Migrations & Modernisation
type: theme
tags: [theme, migrations-modernisation]
aliases: [Migrations, Modernisation, Upgrades, Tech debt]
summary: "Changing a live system underneath its users — inventory, remove, upgrade in layers, soak, cut over, delete the old path last; your signature theme, with six real stories covering framework, platform, messaging, library and runtime moves."
related: ["[[Reliability & Incidents]]", "[[Technical Trade-offs]]", "[[Ownership]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Migrations & Modernisation

> [!abstract] In one sentence
> A migration is a change to a live system underneath its users: inventory, remove, upgrade in layers, soak, cut over, and delete the old path last.

**Map:** [[Themes MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> For your biggest migration, at what point did rollback stop being possible? If you have never asked yourself that, ask it now.

## What it means at SDE-2

| Level | What this theme looks like |
|---|---|
| SDE-1 | Carries out migration tasks from someone else's plan. |
| SDE-2 | Plans and leads the migration of a service: sequence, validation, cut-over, clean-up — and writes it down so the next one is cheaper. |
| Senior | Runs migrations across teams; decides which are worth doing at all. |

## What interviewers listen for
- Why it had to happen — the cost of not doing it.
- An inventory before the first change.
- A sequence chosen for risk, and a rollback plan.
- Real validation: a soak, not only a green build.
- Old and new running side by side at the cut-over.
- What went wrong, and the clean-up afterwards.

```mermaid
flowchart LR
    t0["Migrations and<br/>modernisation"] --> s1["Framework"]
    t0 --> s2["Platform"]
    t0 --> s3["Messaging"]
    t0 --> s4["Library"]
    t0 --> s5["Runtime model"]
    s1 --> e1["Spring Boot 2 to 3;<br/>Java 8 to 17"]
    s2 --> e2["Kubernetes manifests<br/>to Facets Cloud"]
    s3 --> e3["Confluent Kafka<br/>to AWS MSK"]
    s4 --> e4["AWS SDK v2 to v3"]
    s5 --> e5["Large Lambda<br/>to Kubernetes pods"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Migrations & Modernisation — What interviewers listen for.excalidraw]]
> [[Migrations & Modernisation — What interviewers listen for.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Your evidence

> [!success] Coverage: strongest — your signature
> Six real stories and no template. Few SDE-2 candidates can show five kinds of migration; lead with the ledger upgrade and keep one of each kind ready.

- [[AWS SDK v2 to v3 Migration]] — a library move on a live Node service, with the old client deleted in the same change.
- [[Facets Cloud Migration of Agent Onboarding]] — a platform move — configuration, secrets, pipeline, probes — UAT first, then applied to four more services.
- [[Kafka Migration from Confluent to AWS MSK]] — a messaging move across six-plus services, one environment at a time.
- [[Lambda to Kubernetes Consolidation]] — a change of runtime model, run in parallel until the cut-over was safe.
- [[Ledger Service Java 8 to 17 Migration]] — three major versions with a security rewrite, released without downtime.
- [[Spring Boot 3 Migration with Zero Downtime]] — the first framework upgrade, and the sequence the later ones reused.

## Questions that probe it
- **Generic:** [[A Migration You Led]] · [[Walk Me Through Your Resume]]

## Phrases that signal maturity
- "Before changing anything I listed every dependency and its target version."
- "I removed dead code first, so the diff was about the migration."
- ""It compiles" was not the milestone; "it starts in UAT with the worker" was."
- "Old and new pods served side by side."
- "I deleted the old path only after production had run on the new one."
- "I wrote the sequence down, and the next service took less time."

## Anti-patterns
> [!warning] What loses points
> - A list of version numbers.
> - "Zero downtime" with no account of how you know.
> - No rollback plan.
> - A migration with nothing going wrong — nobody believes it.
> - Leaving the old path, flags and temporary endpoints behind.

## Gaps to close
- [ ] Evidence for each "zero downtime" claim: a graph, a deployment log, an absence of alerts.
- [ ] The rollback plan for each migration as it really was.
- [ ] Duration and regression counts (`<add metric>`) for the two framework upgrades.
- [ ] Was the test step restored to the ledger's master pipeline?
- [ ] Is the migration sequence written down anywhere? If not, write it — it is also your best mentoring artefact.

## Related
### Neighbouring themes
- [[Reliability & Incidents]] · [[Technical Trade-offs]] · [[Ownership]]
### Frameworks
- [[STAR Method for SDE-2]] · [[Story Selection Matrix]] · [[Story Selection Matrix]]
