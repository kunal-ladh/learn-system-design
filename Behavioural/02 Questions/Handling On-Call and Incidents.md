---
title: Handling On-Call and Incidents
type: question
category: Generic
themes: ["Reliability & Incidents", "Ownership"]
stories: ["[[Kafka Consumer Rebalancing Incident]]", "[[Bulk Transaction Sync with Rate Limiting]]", "[[NSDL Error Handling and Kafka Retry Hardening]]", "[[Observability Uplift with Datadog and OpenTelemetry]]"]
tags: [question, generic, reliability-incidents, ownership]
summary: "Your order of operations when production breaks — stabilise, tell people, diagnose with evidence, fix, prevent — illustrated with three real incidents and an honest statement of what your on-call experience is."
related: ["[[A Production Incident You Handled]]", "[[The Hardest Bug You Debugged]]", "[[Partner Bank Downtime]]", "[[Reliability & Incidents]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Handling On-Call and Incidents

> [!abstract] What they are really asking
> "If we put you on the rota for a service that moves money, what do you do at the moment the alert fires — and what do you do the week after?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: narrating one incident again. This is a process question: give your order of operations, then use incidents as evidence for each step.)

## What they are really assessing
A stable method under stress: mitigation before root cause, communication as a step rather than an afterthought, evidence over guesses, and follow-through that removes the cause. They also listen for whether you have really carried a pager — be exact about that.

## Best stories
- [[Bulk Transaction Sync with Rate Limiting]] — stabilise first: fifty commits reverted, redesign treated as separate work.
- [[Kafka Consumer Rebalancing Incident]] — diagnose with evidence: reduce log noise first; the cause was in the client and the base image, not the handlers.
- [[NSDL Error Handling and Kafka Retry Hardening]] — silent failure: a consumer that was missing messages, and a workaround under pressure.
- [[Observability Uplift with Datadog and OpenTelemetry]] — the week after: making the next failure traceable.
- Also usable: [[Facets Cloud Migration of Agent Onboarding]].

> [!note] Know what you are claiming
> Your record shows incidents you handled on services you own. It does not show a formal on-call rota. If you were on one, say how it worked — rotation, hours, escalation. If you were not, say "I was the owner, so I was the person called" and answer from the incidents.

```mermaid
flowchart TD
    a["Alert or report"] --> b["Stabilise first:<br/>revert, disable, scale"]
    b --> c["Tell people:<br/>impact, action, next update"]
    c --> d["Diagnose with evidence:<br/>logs, lag, recent changes"]
    d --> e["Fix and validate<br/>in a lower environment"]
    e --> f["Prevent: alert, limit,<br/>test, written review"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Handling On-Call and Incidents — Best stories.excalidraw]]
> [[Handling On-Call and Incidents — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. What my on-call experience actually is (10 s).
2. Step one: stabilise before understanding — with an example (20 s).
3. Step two: communicate (10 s).
4. Step three: diagnose with evidence — with an example (20 s).
5. Step four: prevent — what I changed afterwards (20 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I have owned production services for more than three years, so when one of mine broke I was the person who handled it `<say here whether there was a formal rota>`. My order of operations has become fixed.

First, stabilise before understanding. When a bulk-sync endpoint I had built on our ledger service hurt stability, I reverted the whole change set — fifty commits — to restore the service, and treated the redesign as separate work. I would rather explain a rollback than a long outage.

Second, tell people: what is affected, what I have done, when the next update is. `<add your real channel and audience>`.

Third, diagnose with evidence. When the consumers in our VAS worker were rebalancing continuously, I first suppressed the repetitive health-check logs so the consumer events were readable. The cause turned out to sit in the consumer configuration and the Node base image rather than in our handlers `<add: the observation that pointed you there>`; upgrading the Kafka client and rebuilding the image stabilised the group in every environment.

Fourth, prevent. After a silent failure in an insurance-debit worker I added correlation IDs across the Kafka boundary, and after the bulk-sync rollback the endpoint got a hard cap per request.

What I was missing in all three was consumer-lag alerting — I found out from logs or from people. That is the first thing I would check on any service I join.

## Traps
> [!warning] What a weak answer sounds like
> Hero stories: "I stayed up all night and fixed it." No mitigation step, no communication, no prevention. Also weak: claiming a mature on-call process you did not have — a follow-up about escalation policy or severity levels will expose it in one question.

## Follow-ups
1. "What was your escalation path?" — exact; if informal, say so and say what you would want.
2. "How do you decide between rolling back and fixing forward?" — roll back when the change is recent and reversible and the impact is live; fix forward when data has already changed shape.
3. "What do you write after an incident?" — timeline, impact, cause, what went well, actions with owners; blameless.
4. "What alerts would you set up on day one?" — consumer lag, error rate, latency on the partner call, probe failures; one line each.
5. "How do you avoid alert fatigue?" — alert on symptoms customers feel, route the rest to dashboards.

## Related
### Themes
- [[Reliability & Incidents]] · [[Ownership]]
### Other questions
- [[A Production Incident You Handled]]
- [[The Hardest Bug You Debugged]]
- [[Partner Bank Downtime]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Was there a rota? Hours, rotation, escalation — write it down exactly.
- [ ] Who did I notify during each incident, and how?
- [ ] Did we write post-incident reviews? If yes, which one can I quote?
- [ ] Time to detect and time to mitigate for one incident (`<add metric>`).
