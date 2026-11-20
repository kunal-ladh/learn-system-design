---
title: A Technical Decision You Regret
type: question
category: Generic
themes: ["Failure & Learning", "Technical Trade-offs"]
stories: ["[[Ledger Service Java 8 to 17 Migration]]", "[[Bulk Transaction Sync with Rate Limiting]]", "[[Lambda to Kubernetes Consolidation]]", "[[Building Bharat Agent Onboarding from Scratch]]"]
tags: [question, generic, failure-learning, technical-trade-offs]
summary: "A call that was reasonable at the time and wrong in hindsight — removing a pipeline test step for speed during a migration, or, if it was your decision, a Spring Boot service on Lambda that later moved to Kubernetes — told with what you knew then, what it cost, and the rule you took from it."
related: ["[[A Time You Failed]]", "[[A Time You Made a Trade-off]]", "[[Regulated-Environment Trade-offs]]", "[[Technical Trade-offs]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# A Technical Decision You Regret

> [!abstract] What they are really asking
> "Can you evaluate your own design decisions honestly, separate bad luck from bad judgement, and extract a rule?" — a reflection and taste test.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: regretting a decision you did not make, or one so small it reveals nothing.)

## What they are really assessing
Whether you think in trade-offs rather than right/wrong, whether you can name what information you lacked, and whether the regret produced a heuristic you now apply. They want a decision with real consequence that you owned.

## Best stories
- [[Ledger Service Java 8 to 17 Migration]] — the test step removed from the master pipeline for speed, and three framework majors in one branch.
- [[Bulk Transaction Sync with Rate Limiting]] — shipping the bulk endpoint unbounded the first time.
- [[Lambda to Kubernetes Consolidation]] — only if the original placement was your decision: a Spring Boot customer service on a 7 GB Lambda with SnapStart, later consolidated onto Kubernetes while the Lambda stayed for S2S callbacks and SQS.
- [[Building Bharat Agent Onboarding from Scratch]] — relying on temporary UAT test endpoints instead of integration tests from day one.

## Answer outline
1. The decision and the context that made it sensible (15 s).
2. What went wrong or what it cost (15 s).
3. What you did about it (15 s).
4. Bad luck versus bad judgement — your honest split (10 s).
5. The rule you now apply (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

During the ledger service's upgrade from Java 8 to 17, I removed the test step from the master pipeline to make deployments faster.

At the time it looked reasonable. The migration needed many iterations — more than sixty commits over two months — every one of them waited on the pipeline, and `<confirm: the tests still ran on branch builds>`. The test step on master felt like paying twice.

I regret it for two reasons. The master pipeline is the last gate before an image is deployed, and it is the one place where what was merged — rather than what was proposed — gets tested. And a shortcut taken for a migration tends to outlive the migration: `<was it restored, and when?>`.

What I would do instead is keep the gate and attack the slowness. I did add Maven caching in the same period, which is the right kind of fix. Failing that, I would make the skip explicit and temporary, with a ticket to restore it on the day the migration lands.

The rule I took from it: when a safety check is slow, make it faster; do not make it optional.

`<If putting the NSDL customer service on Lambda was your decision, that is a second and larger example: a long-lived Spring Boot service with Kafka consumers inside a 7 GB function that later had to move to Kubernetes. If you inherited that design, do not present it as your regret — present the consolidation as your work.>`

## Traps
> [!warning] What a weak answer sounds like
> "I regret not using microservices / Kotlin / GraphQL" (taste, not consequence); a regret that was someone else's decision; or no rule at the end. Also weak: regretting something you would do again — then it is a trade-off, not a regret.

## Follow-ups
1. "What would have told you earlier?" — the first time something reached master that the branch build had not tested; say whether that happened.
2. "Why not just speed the tests up?" — you did part of that (Maven caching); say what else was slow.
3. "Was the test step restored?" — exact; if not, say what you would do about it now.
4. "Give me a bigger one." — the unbounded bulk endpoint; or the Lambda placement if it was your call, with the cost of running two versions in parallel.

## Related
### Themes
- [[Failure & Learning]] · [[Technical Trade-offs]]
### Other questions
- [[A Time You Failed]]
- [[A Time You Made a Trade-off]]
- [[Regulated-Environment Trade-offs]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Confirm who made the original Lambda decision — if it predates you, reframe as "a decision I inherited and should have challenged earlier".
- [ ] Cold-start and cost numbers before and after (`<add metric>`).
- [ ] Was the test step restored to the ledger service's master pipeline? When? Did the tests run on branch builds in the meantime?
