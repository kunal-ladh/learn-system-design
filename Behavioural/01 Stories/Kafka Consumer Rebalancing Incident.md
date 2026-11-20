---
title: Kafka Consumer Rebalancing Incident
type: story
project: Bharat VAS
period: "Jul 2025 – Aug 2025"
themes: [Reliability & Incidents, Failure & Learning]
verified: false
tags: [story, reliability-incidents, failure-learning]
aliases: [Rebalancing story, BHAR-502 story, KafkaJS incident]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Kafka Migration from Confluent to AWS MSK]]", "[[AWS SDK v2 to v3 Migration]]", "[[Reliability & Incidents]]", "[[Failure & Learning]]"]
summary: "Kunal's production-debugging story: the Kafka consumers in the VAS worker, on KafkaJS, were rebalancing repeatedly and delaying message processing; the cause was in the consumer configuration and the Node base image, and he fixed it by upgrading KafkaJS, moving to a multi-arch Node 22 image, refactoring the Docker images and adding the Zstd codec — after which the consumer group was stable in every environment."
created: 2026-11-04
updated: 2026-11-20
---

# Kafka Consumer Rebalancing Incident

> [!abstract] Headline result
> The VAS Kafka consumer group was rebalancing repeatedly and delaying message processing; the cause was in the consumer configuration and the Node base image, and I fixed it by upgrading KafkaJS to 2.2.4, moving to a multi-arch Node 22 image and refactoring the Docker images — after which the group was stable in UAT, beta and production.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "My best production-debugging story is a Kafka consumer group that would not stop rebalancing — and the cause turned out not to be in our business code at all."

## Situation

Bharat VAS is a TypeScript and Node service with two processes: an Express API and a separate Kafka worker on KafkaJS. The worker consumes the service's topics — work such as account statements, insurance payments and policy renewals `<confirm which topics were affected>`. In July 2025 (BHAR-502) the consumers began rebalancing repeatedly. Every rebalance pauses consumption while partitions are reassigned, so the effect was delayed message processing. Repetitive health-check entries were also filling the logs.

## Task

I diagnosed it and fixed it: the client and image changes, the deployment changes across environments, and the clean-up afterwards. `<Add how the problem was first noticed, and who else was involved — for example whoever looks after the Kafka clusters.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Made the signal readable.** I suppressed the repetitive health-check log entries so that the worker's logs showed consumer events.
2. **Narrowed it down.** `<From memory — this is the heart of the story and it is not in the written record: what you looked at, what you ruled out, and the observation that pointed below the application code.>` The usual suspects for a group that will not settle are session and heartbeat timing, handlers that run longer than the poll interval, members restarting, and the client library and runtime underneath. The record gives the conclusion: consumer configuration and Node base-image compatibility.
3. **Upgraded KafkaJS to 2.2.4.**
4. **Changed the Node base image** over several iterations — node, node-slim, then a custom multi-arch Node 22 image — and fixed a `segfault-handler` build failure for UAT and beta on the way.
5. **Refactored the Docker images (v1 to v2)** and the pipeline, and added the Zstd compression codec for Kafka messages.
6. **Rolled it out** until the consumer group was stable in all environments; Datadog was disabled in UAT and beta in the deployment files.
7. **Cleaned up afterwards (BHAR-537)**: removed unused topics and a test topic — and in doing so removed the policy-renewal consumer and the insurance retry logic by accident, and restored them.

```mermaid
flowchart TD
    sym["Symptom: repeated rebalancing,<br/>delayed processing"] --> noise["Suppress health-check<br/>log noise"]
    noise --> narrow["Narrow it down:<br/>timing, handlers, restarts,<br/>client and runtime"]
    narrow --> cause["Cause: consumer configuration<br/>and Node base image"]
    cause --> fix["KafkaJS 2.2.4,<br/>multi-arch Node 22 image"]
    fix --> docker["Docker images v2,<br/>Zstd codec"]
    docker --> roll["Stable in UAT,<br/>beta and production"]
    roll --> clean["Topic clean-up: a consumer<br/>removed by mistake, then restored"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Kafka Consumer Rebalancing Incident — Action.excalidraw]]
> [[Kafka Consumer Rebalancing Incident — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Outcome | Consumer group stabilised across all environments |
| Changes | KafkaJS v2.2.4, Node 22 multi-arch image, Zstd codec, Docker image refactor, segfault-handler build fix, log noise suppressed |
| In the same work | Datadog disabled in UAT and beta; Trivy and OSV issues resolved; unused topics removed afterwards |
| Duration of impact (first symptom to fix) | `<add metric>` |
| Peak consumer lag / delayed messages | `<add metric>` |
| Rebalances per hour before vs after | `<add metric>` |

## Reflection

The mistake in this story is the clean-up: I removed a consumer and the insurance retry logic along with the unused topics, and had to restore them. A clean-up after an incident is a change like any other and deserves the same review. `<Add how it was noticed and whether anything was affected.>`

The engineering lesson is that a worker's runtime — the client library and the base image — is part of the system. `<If true, say what you now do about it: pinning and recording versions, watching an image change the way you watch a deployment.>`

And the gap it exposed: `<how was the incident detected? If it was not an alert, then consumer-lag alerting is the real fix and the upgrade was only the repair.>`

## 30-second version

The Kafka consumers in our VAS worker were rebalancing repeatedly, and message processing was delayed behind them. I cut the health-check log noise so that the consumer events were readable, and traced the cause to the consumer configuration and the Node base image rather than our handlers `<how>`. Upgrading KafkaJS, moving to a multi-arch Node 22 image and refactoring the Docker images stabilised the group in every environment. In the clean-up afterwards I removed a consumer by mistake and had to restore it.

## 2-minute version

In July 2025 the Kafka consumers in our Bharat VAS worker started rebalancing repeatedly. The worker processes the service's asynchronous work, and every rebalance pauses consumption while partitions are reassigned, so processing was delayed `<what, and for how long>`.

I did the diagnosis. The first step was small: the health-check endpoint was filling the worker's logs, and suppressing that made the consumer events readable. `<Then, from memory: what you checked and ruled out, and what pointed you below the application code.>` The cause was in the consumer configuration and the Node base image, not in our handlers.

So the fix was underneath the application. I upgraded KafkaJS to 2.2.4. I changed the base image through a few iterations — node, node-slim, and finally a custom multi-arch Node 22 image — fixing a native-module build failure on the way. I refactored the Docker images and the pipeline and added the Zstd codec. Then I rolled it through the environments until the group was stable in all of them.

In the clean-up afterwards I removed unused topics — and with them, by mistake, a policy-renewal consumer and the insurance retry logic, which I restored.

Two lessons. The runtime under my service is part of my service. And a clean-up deserves the same review as the fix. `<And the alerting gap, if it applies.>`

## Follow-up probes

- **"What is a rebalance and why does it hurt?"** → Partition reassignment on membership change; consumption pauses; with cooperative vs eager protocols explained in one sentence.
- **"What config did you actually change?"** → Be specific: session timeout, heartbeat, max poll interval, or none — `<add metric>`; the sources say "consumer configuration and base image".
- **"How did you rule out slow handlers?"** → Say what you actually checked. The comparison that matters is handler duration against the poll interval.
- **"Why did the base image matter?"** → The record says base-image compatibility, and a native-module build failure appeared in the same work. Be able to explain the link — or say that you cannot.
- **"How did you know it was fixed?"** → Group stable across environments over time; lag back to baseline; say the observation window.
- **"What was your role versus the team's?"** → I did the diagnosis and the fix; be exact about anyone else involved, and about who or what caught the clean-up mistake.
- **"Any customer impact?"** → Delayed statements/insurance processing; `<add metric>` for how long and how many.
- **"What changed in your process?"** → Pin and record runtime versions; lag alerting; review deletions as carefully as additions.

## Questions this story answers

- [[A Production Incident You Handled]]
- [[The Hardest Bug You Debugged]]
- [[A Time You Failed]]
- [[Handling On-Call and Incidents]]
- [[Delivering Under Pressure]]
- [[Taking Ownership of Something Broken]]
- [[A Time You Learned Something Quickly]]
- [[A Time You Pushed Back]]

## Evidence to confirm

- [ ] First symptom date and fix date (sources: Jul–Aug 2025, BHAR-502)
- [ ] The specific consumer configuration values changed, if any
- [ ] Peak lag and customer-visible delay (statements, insurance debits)
- [ ] That the Node image path was node → node-slim → custom multi-arch node22
- [ ] That the consumer removal (BIMA policy renewal) was restored before customer impact
- [ ] Who or what caught the accidental removal — review, testing or monitoring
- [ ] How the cause was narrowed down: what was checked, what was ruled out, and by whom
- [ ] Whether lag alerting now exists
- [ ] How the incident was first detected (alert, logs, a person)
- [ ] Which topics and customer-facing work were actually delayed
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Reliability & Incidents]], [[Failure & Learning]]
- Stories: [[Kafka Migration from Confluent to AWS MSK]], [[AWS SDK v2 to v3 Migration]], [[NSDL Error Handling and Kafka Retry Hardening]], [[A Mistake I Owned]]
- Frameworks: [[Follow-up Probes and How to Handle Them]], [[Red Flags to Avoid]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I explain eager vs cooperative-sticky rebalancing and whether KafkaJS supports the latter?
- [ ] Do I remember the exact KafkaJS version before the upgrade?
