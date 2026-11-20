---
title: A Time You Pushed Back
type: question
category: Generic
themes: ["Conflict & Disagreement", "Ambiguity & Prioritisation"]
stories: ["[[Pushing Back on Scope or Deadline]]", "[[Bulk Transaction Sync with Rate Limiting]]", "[[Kafka Consumer Rebalancing Incident]]"]
tags: [question, generic, conflict-disagreement, ambiguity-prioritisation]
summary: "Saying 'not like this' to a request with a concrete reason and a smaller alternative — caps on bulk sync, a deploy freeze during an incident — and owning the consequence of the pushback."
related: ["[[A Time You Said No]]", "[[A Disagreement With Your Manager]]", "[[Deciding What Not to Build]]", "[[Conflict & Disagreement]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# A Time You Pushed Back

> [!abstract] What they are really asking
> "Will you protect the system and the team when a request is unsafe, and can you do it without being the person who always says no?" — spine plus diplomacy.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: pushback that was really preference — "I did not want to do it that way".)

## What they are really assessing
Whether your pushback is grounded in risk or cost the requester cares about, whether you brought an alternative, whether you picked the right moment and channel, and whether you accepted the outcome. They also listen for proportion: pushing back on everything is as bad as never.

## Best stories
- [[Pushing Back on Scope or Deadline]] — template: your strongest real example, filled from memory.
- [[Bulk Transaction Sync with Rate Limiting]] — a real seed: after the rollback, re-shipping with entry caps (2,000 then 100) rather than the unbounded endpoint.
- [[Kafka Consumer Rebalancing Incident]] — a real seed: holding deployments to the VAS worker until the consumer group was understood.

## Answer outline
1. The request and who made it (10 s) — fairly.
2. The specific risk you saw, in their terms (15 s).
3. The alternative you proposed and its cost (20 s).
4. How the conversation went and what was decided (15 s).
5. The outcome and what you would do the same (10 s).

## Sample answer
Template — the technical facts are real; fill the people and conversation:

"After the first bulk transaction sync release on the ledger service had to be rolled back — about fifty commits reverted to get the service stable — <fill: who> wanted the bulk endpoint back as it was, as fast as possible, because <fill: the business reason — e.g. a partner reconciliation needed the data>.

I pushed back on *as it was*, not on the timeline. The endpoint accepted an unbounded list of CRNs and published an event for each to Kafka `<confirm that this is what caused the instability>`. So I proposed shipping it with a cap on entries per request, logging before every publish so we could trace progress, and Zstd compression on the producer so throughput was not the bottleneck. We started with a cap of 2,000 and then reduced it to 100 `<why>`, which meant the caller had to batch — a cost I was explicit about.

<fill: how it was received>. It shipped with the caps `<and whether it has been stable since>`. The part I would repeat is that I did not say 'no' — I said 'yes, with a limit, and here is why the limit is the feature'."

## Traps
> [!warning] What a weak answer sounds like
> Pushback with no alternative, pushback delivered in a public channel as a surprise, or pushback on taste ("I prefer events over REST"). Also weak: a story where you pushed back and were wrong, told without acknowledging it.

## Follow-ups
1. "Why 100 and not 500?" — the observed behaviour; be honest if it was empirical.
2. "What did the caller have to change?" — batching; who you told, how you documented it.
3. "Was there a time you should have pushed back and did not?" — have one; bridge to [[A Time You Failed]].
4. "How do you decide when to escalate versus accept?" — reversibility and blast radius.

## Related
### Themes
- [[Conflict & Disagreement]] · [[Ambiguity & Prioritisation]]
### Other questions
- [[A Time You Said No]]
- [[A Disagreement With Your Manager]]
- [[Deciding What Not to Build]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Confirm whether the cap decision involved an actual pushback conversation, and with whom.
- [ ] Why the caps went 2,000 → 100 — what was observed in between.
