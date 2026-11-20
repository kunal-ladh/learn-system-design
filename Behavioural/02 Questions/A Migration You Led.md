---
title: A Migration You Led
type: question
category: Generic
themes: ["Migrations & Modernisation", "Reliability & Incidents"]
stories: ["[[Ledger Service Java 8 to 17 Migration]]", "[[Spring Boot 3 Migration with Zero Downtime]]", "[[Facets Cloud Migration of Agent Onboarding]]", "[[Kafka Migration from Confluent to AWS MSK]]"]
tags: [question, generic, migrations-modernisation, reliability-incidents]
summary: "Inventory, remove dead weight, change one layer at a time, soak, cut over, delete the old path last — told on the ledger service's Java 8 to 17 and Spring Boot 2 to 3 upgrade, with the two shortcuts taken."
related: ["[[A Time You Made a Trade-off]]", "[[How You Estimate Work]]", "[[Delivering Under Pressure]]", "[[Migrations & Modernisation]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# A Migration You Led

> [!abstract] What they are really asking
> "Can you change a live system underneath its users without them noticing — and do you know which parts of that are risky?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: telling it as a list of version numbers. A migration story is about risk and sequence; the versions are the setting.)

## What they are really assessing
Whether you plan a migration as risk management: an inventory before the first change, a reversible path, a real validation step, a cut-over that old and new can share, and cleaning up afterwards. SDE-2 answers include the rollback plan and one thing that went wrong.

## Best stories
- [[Ledger Service Java 8 to 17 Migration]] — the biggest jump: three majors, a security rewrite and a new auth library, released without downtime.
- [[Spring Boot 3 Migration with Zero Downtime]] — the first one, whose sequence the later upgrades followed.
- [[Facets Cloud Migration of Agent Onboarding]] — a platform move: config, secrets, pipeline, probes — UAT first, old path deleted last.
- [[Kafka Migration from Confluent to AWS MSK]] — a messaging move across six-plus services with no recorded message loss.
- Also usable: [[AWS SDK v2 to v3 Migration]], [[Lambda to Kubernetes Consolidation]].

```mermaid
flowchart LR
    inv["Inventory:<br/>every dependency<br/>and its target"] --> rm["Remove dead code<br/>before upgrading"]
    rm --> up["Upgrade one layer<br/>at a time"]
    up --> soak["Soak in beta with<br/>its own config"]
    soak --> roll["Rolling deploy<br/>behind honest probes"]
    roll --> clean["Delete the old path,<br/>write the steps down"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[A Migration You Led — Best stories.excalidraw]]
> [[A Migration You Led — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. Why it had to happen, and what was at risk (15 s).
2. The sequence you chose and why that order (25 s).
3. The hardest part (15 s).
4. How you validated and cut over (15 s).
5. The result, and what you would do differently (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

The Bharat ledger service was on Java 8, Spring Boot 2 and Jetty. It had been left behind: vulnerabilities we could not patch, and no path to the platform the other services were moving to. Between May and July 2025 I took it to Java 17 and Spring Boot 3 on Tomcat — about sixty commits.

I reused the sequence from an earlier upgrade of our customer service. First an inventory: every dependency and the version compatible with the new framework. Then removal — dead code and unused files went before the upgrade, so the diff was about the migration. Then the layers: runtime and framework, the javax-to-jakarta namespace change, logging to structured JSON. The hardest part was security. Spring Security 6 removes the old configuration adapter, so I rewrote it as bean-based configuration, rebuilt the path whitelist and replaced our authentication library at the same time.

For validation I created a beta environment with its own configuration and ran the new build there before production. I added readiness and liveness probes for the worker, so that a rolling deployment would wait for it, and the release went out with no maintenance window `<confirm how it was released and what you watched>`.

Two things I would change. Three major versions in one branch is not the textbook route; I would stage it if I had the choice. And I removed the test step from the master pipeline for speed during the migration, and should have restored it the day it landed.

## Traps
> [!warning] What a weak answer sounds like
> "We upgraded from X to Y and it went fine." No inventory, no rollback plan, no validation, nothing that went wrong. Also weak: "zero downtime" with no account of how you know.

## Follow-ups
1. "What was your rollback plan?" — the previous image and config were still deployable; say at what point rollback stopped being possible, if it ever did.
2. "How do you know there was zero downtime?" — what you watched during the roll-out; if it is a resume claim, find the evidence first.
3. "Why not do it in two releases?" — defend the judgement: one beta soak against two production cut-overs; concede the risk.
4. "What broke?" — bean-instantiation failures after the namespace change; you allowed bean-definition overriding to get through and it is debt.
5. "How did you keep feature work moving?" — small rebases, a short freeze window, or a parallel branch; say which it really was.

## Related
### Themes
- [[Migrations & Modernisation]] · [[Reliability & Incidents]]
### Other questions
- [[A Time You Made a Trade-off]]
- [[How You Estimate Work]]
- [[Delivering Under Pressure]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] How was zero downtime verified? Find the graph or the deployment log.
- [ ] The rollback plan as it actually was, not as it should have been.
- [ ] Regression defects found after release (`<add metric>`).
- [ ] Was the test step restored to the master pipeline? When?
