---
title: A Production Incident You Handled
type: question
category: Generic
themes: ["Reliability & Incidents", "Failure & Learning"]
stories: ["[[Kafka Consumer Rebalancing Incident]]", "[[NSDL Error Handling and Kafka Retry Hardening]]", "[[Bulk Transaction Sync with Rate Limiting]]"]
tags: [question, generic, reliability-incidents, failure-learning]
summary: "Detect, diagnose, mitigate, fix, prevent — told on the Kafka consumer rebalancing incident in Bharat VAS, with the root cause and the permanent change, not just the hotfix."
related: ["[[The Hardest Bug You Debugged]]", "[[Handling On-Call and Incidents]]", "[[Partner Bank Downtime]]", "[[Reliability & Incidents]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# A Production Incident You Handled

> [!abstract] What they are really asking
> "When production is broken and people are waiting, how do you think, what do you do first, and what do you change afterwards?" — a calm-under-fire and root-cause test.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: narrating the fix without the diagnosis — they want to see how you narrowed it down.)

## What they are really assessing
Your incident instincts: did you stop the bleeding before root-causing, did you use data (logs, metrics, consumer lag) rather than guesses, did you communicate, and did you leave the system more robust. SDE-2 answers include a prevention step and a measurable "it has not recurred".

## Best stories
- [[Kafka Consumer Rebalancing Incident]] — the headline: repeated rebalances delaying message processing, fixed at the client/image layer.
- [[NSDL Error Handling and Kafka Retry Hardening]] — a missed-messages consumer configuration fix plus publisher retries.
- [[Bulk Transaction Sync with Rate Limiting]] — a release that had to be rolled back, then re-shipped with caps.

```mermaid
flowchart TD
  d1{"What did the incident<br/>look like?"} -->|"delays, consumer lag"| s1["Kafka Consumer<br/>Rebalancing Incident"]
  d1 -->|"lost or unprocessed events"| s2["NSDL Error Handling and<br/>Kafka Retry Hardening"]
  d1 -->|"bad release, rollback"| s3["Bulk Transaction Sync<br/>with Rate Limiting"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[A Production Incident You Handled — Best stories.excalidraw]]
> [[A Production Incident You Handled — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Answer outline
1. Symptom and blast radius (10 s): what users or downstream saw.
2. Detection (10 s): how you found out — alert, lag, support ticket.
3. Mitigation first (15 s): what you did to stop impact before understanding it fully.
4. Diagnosis (25 s): the hypotheses, the evidence, the root cause.
5. Fix and prevention (20 s): the change, how you validated it, what guards it now.

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

In July 2025 the Kafka consumers in the Bharat VAS worker started rebalancing repeatedly in production. The symptom was delayed processing: every rebalance pauses consumption while partitions are reassigned `<what was delayed, for how long, and how it was noticed>`.

`<Mitigation, from memory: what you did first to limit the impact before you understood the cause.>`

For the diagnosis, the first step was to make the logs readable — repetitive health-check entries were drowning the consumer events, so I suppressed them. Then I worked through the usual causes of a group that will not settle: session and heartbeat timing, handlers that run longer than the poll interval, members restarting, and the client library and runtime underneath `<what you ruled out, and how>`. The cause was in the consumer configuration and the Node base image, not in our handlers.

So the fix was underneath the application. I upgraded KafkaJS to 2.2.4, moved through a few base images to a multi-arch Node 22 image, refactored the Docker images and added the Zstd codec. I rolled it through UAT, beta and production, and the consumer group stabilised in all three.

Afterwards I cleaned up unused topics — and removed a consumer by mistake in doing so, which I restored. What was missing throughout was an alert on consumer lag `<whether one exists now>`.

## Traps
> [!warning] What a weak answer sounds like
> "We restarted the pods and it went away." No detection story, no hypotheses, no prevention. Or a story where someone else diagnosed it and you deployed the fix. Also avoid claiming a precise root cause you cannot defend — say "the evidence pointed at X" where that is the truth.

## Follow-ups
1. "What exactly causes a consumer group to rebalance?" — member join/leave, missed heartbeats (session timeout), poll interval exceeded, partition changes.
2. "How did you know it was the client and not your handler?" — be ready with the evidence you actually had, or say which experiment you ran.
3. "What was the customer impact and duration?" — `<add metric>`; have a number or a bounded estimate.
4. "What alert exists now that did not then?" — consumer lag monitoring; tie to [[Observability Uplift with Datadog and OpenTelemetry]].

## Fintech angle
If it is true, say what was *not* at risk: the worker was behind, not wrong — delayed events were still in the topic. Check whether the consumers are idempotent before you claim it. That distinction is what a payments interviewer listens for.

## Related
### Themes
- [[Reliability & Incidents]] · [[Failure & Learning]]
### Other questions
- [[The Hardest Bug You Debugged]]
- [[Handling On-Call and Incidents]]
- [[Partner Bank Downtime]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Pin down the real root cause of the rebalancing (config value, library bug, or image) — the source only says client version and base image.
- [ ] Duration and impact numbers (`<add metric>`).
