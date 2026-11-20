---
title: Reliability & Incidents
type: theme
tags: [theme, reliability-incidents]
aliases: [Incidents, Production ownership, Operational excellence, On-call]
summary: "Keeping production healthy and behaving well when it is not — stabilise first, use evidence, tell people, remove the cause, detect it sooner next time; eight real stories, with alerting as the recurring admitted gap."
related: ["[[Failure & Learning]]", "[[Migrations & Modernisation]]", "[[Ownership]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Reliability & Incidents

> [!abstract] In one sentence
> Reliability is what you build before the incident; incident handling is your order of operations during it and your follow-through after it.

**Map:** [[Themes MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> In your last incident, how did you find out — an alert, a log you happened to read, or a person? The answer is your next improvement.

## What it means at SDE-2

| Level | What this theme looks like |
|---|---|
| SDE-1 | Fixes bugs assigned to them; follows a runbook. |
| SDE-2 | Handles incidents on their own services: mitigates before diagnosing, diagnoses with evidence, communicates, and removes the cause. Designs for failure of dependencies. |
| Senior | Improves reliability across services; defines objectives, alerts and incident practice. |

## What interviewers listen for
- Mitigation before root cause: revert, disable, scale.
- Evidence — logs, lag, recent changes — rather than guesses.
- Communication as a step, with an audience.
- A cause, not only a fix; "the evidence pointed at" where that is the truth.
- Prevention that lives in the system.
- How you would have detected it sooner.

```mermaid
flowchart LR
    t0["Reliability and<br/>incidents"] --> s1["Stabilise before<br/>diagnosing"]
    t0 --> s2["Diagnose with<br/>evidence"]
    t0 --> s3["Design for a failing<br/>dependency"]
    t0 --> s4["Make the next one<br/>visible"]
    t0 --> s5["Release without<br/>a window"]
    s1 --> e1["Fifty commits reverted,<br/>then a cap"]
    s2 --> e2["Rebalancing traced to client<br/>and base image"]
    s3 --> e3["Bank delivery off the path,<br/>replayable from S3"]
    s4 --> e4["Correlation IDs across Kafka;<br/>gap: lag alerts"]
    s5 --> e5["Rolling deploys behind<br/>honest probes"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Reliability & Incidents — What interviewers listen for.excalidraw]]
> [[Reliability & Incidents — What interviewers listen for.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Your evidence

> [!success] Coverage: strong
> Eight real stories. The recurring admission in them is the same — you learnt of problems from logs or people, not alerts — so have a clear answer for what alerting you would set up on day one.

- [[Account Opening Form PDF Pipeline]] — delivery to the bank taken off the request path, with a copy that can be replayed.
- [[Bulk Transaction Sync with Rate Limiting]] — revert first — fifty commits — then redesign with a cap.
- [[Facets Cloud Migration of Agent Onboarding]] — pods failing their probes after a platform move, fixed by separating the metrics port.
- [[Kafka Consumer Rebalancing Incident]] — a consumer group that would not settle, fixed in the client library and the base image.
- [[Ledger Service Java 8 to 17 Migration]] — a release without downtime, with health probes added for the worker.
- [[NSDL Error Handling and Kafka Retry Hardening]] — missed messages and swallowed errors on a bank integration.
- [[Observability Uplift with Datadog and OpenTelemetry]] — a silent failure that took two days, and the correlation IDs that followed.
- [[Spring Boot 3 Migration with Zero Downtime]] — a framework upgrade released with no maintenance window.

## Questions that probe it
- **Generic:** [[A Migration You Led]] · [[A Production Incident You Handled]] · [[A Time You Improved a Process]] · [[Delivering Under Pressure]] · [[Handling On-Call and Incidents]] · [[How You Ensure Code Quality]] · [[Taking Ownership of Something Broken]]
- **Fintech:** [[Approaching Reconciliation]] · [[Partner Bank Downtime]] · [[Testing Financial Flows]] · [[Working With a Banking Partner API]]
- **Hiring Manager:** [[The Hardest Bug You Debugged]]

## Phrases that signal maturity
- "I reverted first and diagnosed afterwards."
- "The evidence pointed at…"
- "What customers saw was…, for about…"
- "It was behind, not wrong: the messages were still in the topic."
- "What I was missing was an alert on consumer lag."
- "A timeout is unknown, not failed."

## Anti-patterns
> [!warning] What loses points
> - Hero stories: long hours and no method.
> - The fix without the diagnosis.
> - "We restarted it and it went away."
> - A precise root cause you cannot defend under questioning.
> - No prevention, or prevention that is "be more careful".
> - Claiming a formal on-call process you did not have.

## Gaps to close
- [ ] Was there an on-call rota? Hours, rotation, escalation — exactly.
- [ ] Time to detect and time to mitigate for two incidents (`<add metric>`).
- [ ] Which alerts exist today that did not then?
- [ ] How the rebalancing cause was actually established — reconstruct the steps.

## Related
### Neighbouring themes
- [[Failure & Learning]] · [[Migrations & Modernisation]] · [[Ownership]]
### Frameworks
- [[Follow-up Probes and How to Handle Them]] · [[STAR Method for SDE-2]] · [[Story Selection Matrix]]
