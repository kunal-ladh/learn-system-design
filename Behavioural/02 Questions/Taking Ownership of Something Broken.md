---
title: Taking Ownership of Something Broken
type: question
category: Generic
themes: ["Ownership", "Reliability & Incidents"]
stories: ["[[Kafka Consumer Rebalancing Incident]]", "[[Ledger Service Java 8 to 17 Migration]]", "[[Facets Cloud Migration of Agent Onboarding]]", "[[Security Remediation Waves]]"]
tags: [question, generic, ownership, reliability-incidents]
summary: "Something was failing or neglected and it was not obviously yours — you made it yours, fixed the layer nobody claims, and followed through — told on a consumer group that would not stop rebalancing."
related: ["[[Going Beyond Your Role]]", "[[A Production Incident You Handled]]", "[[The Hardest Bug You Debugged]]", "[[Ownership]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Taking Ownership of Something Broken

> [!abstract] What they are really asking
> "When something is broken and it is nobody's job, do you pick it up — and do you finish it, or only start it?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a broken thing that was squarely your job to fix. The point of the question is the moment you decided it was yours.)

## What they are really assessing
The ownership instinct and its follow-through: you did not wait for assignment, you did not stop at your own layer, and you stayed until the cause was gone rather than until the symptom was. They also listen for respect — taking ownership is not the same as blaming whoever left it broken.

## Best stories
- [[Kafka Consumer Rebalancing Incident]] — a failure below the application code, in the layer nobody thinks of as theirs.
- [[Ledger Service Java 8 to 17 Migration]] — a service left behind on old versions, with vulnerabilities that could not be patched until someone upgraded it.
- [[Facets Cloud Migration of Agent Onboarding]] — pods failing readiness and liveness after a platform move, fixed by separating the metrics port.
- [[Security Remediation Waves]] — findings that belong to everyone and therefore to no one.
- Also usable: [[Bulk Transaction Sync with Rate Limiting]], [[Spring Boot 3 Migration with Zero Downtime]], [[A Mistake I Owned]].

> [!note] Another candidate from your record
> In December 2025 the fee narrations on customer account statements were wrong because the narration builder was not pulling data from the levy service; you integrated the levy API and corrected the SMS-fee, subscription-fee and inactivity-fee narrations. It is not a story note yet, and it is customer-facing — worth writing up if you remember how it was found.

## Answer outline
1. What was broken, and why it was nobody's (15 s).
2. The moment I decided it was mine (10 s).
3. What I did, including the layer below my own (30 s).
4. The follow-through after the symptom was gone (15 s).
5. What I took from it (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

In July 2025 the Kafka consumers in our VAS worker were rebalancing continuously in production, and message processing was delayed behind them. It was broken in the awkward way: a consumer group that will not settle can be blamed on the brokers, the network, the platform or the code, and each of those has a different owner.

I owned the service, so I decided the whole problem was mine, including the parts underneath my code. I first suppressed the repetitive health-check logging so that the consumer events were readable. The cause turned out to be in the layer nobody thinks of as theirs — the consumer configuration and the Node base image `<add: how you established that>`. So I upgraded the Kafka client, rebuilt the base image through several iterations until the native modules built cleanly, refactored the Docker images, and rolled the change through UAT, beta and production until the group was stable in all three.

Ownership also meant the follow-through. I cleaned up unused topics afterwards — and removed a consumer by mistake in doing so, which I restored. And I had to accept the real gap: we had no consumer-lag alerting, so we were learning about this from logs.

What I took from it is that the runtime under my service is part of my service. I now record the client and image versions and treat an image change as a deployment to be watched.

## Traps
> [!warning] What a weak answer sounds like
> "Nobody else would do it, so I did." Ownership told as a complaint about colleagues. Also weak: fixing the symptom and leaving — no cause, no prevention — or taking over something that had an owner without talking to them.

## Follow-ups
1. "Why was it not someone else's problem?" — because the customer does not care whose layer it is; and say who you involved.
2. "How did you know it was the image and the client?" — the observation that pointed there; do not improvise this.
3. "What is still broken?" — the honest remainder: alerting.
4. "Did you tell anyone you were taking it?" — ownership without communication creates two people fixing the same thing.
5. "When should you not take ownership?" — when it has an owner who simply has not been told.

## Related
### Themes
- [[Ownership]] · [[Reliability & Incidents]]
### Other questions
- [[Going Beyond Your Role]]
- [[A Production Incident You Handled]]
- [[The Hardest Bug You Debugged]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] How did I establish that the cause was configuration and the base image? Reconstruct the steps.
- [ ] How long was processing delayed, and what was affected (`<add metric>`)?
- [ ] Does consumer-lag alerting exist now? If so, since when?
- [ ] Write up the statement-narration fix if I remember how it was found.
