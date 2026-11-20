---
title: A Time You Said No
type: question
category: Generic
themes: ["Conflict & Disagreement", "Ambiguity & Prioritisation"]
stories: ["[[Bulk Transaction Sync with Rate Limiting]]", "[[Pushing Back on Scope or Deadline]]", "[[Disagreeing with a Product Decision]]", "[[Lambda to Kubernetes Consolidation]]"]
tags: [question, generic, conflict-disagreement, ambiguity-prioritisation]
summary: "A refusal with a reason and an alternative — told on an endpoint that learnt to say no after a rollback (a hard cap per request), with a scaffold for the human half of the story."
related: ["[[A Time You Pushed Back]]", "[[Deciding What Not to Build]]", "[[Prioritising When Everything Is Urgent]]", "[[Conflict & Disagreement]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# A Time You Said No

> [!abstract] What they are really asking
> "Can you refuse — a request, a shortcut, a scope — without damaging the relationship or the delivery?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a no without an alternative. "No" on its own is obstruction; "not like this — here is what I can do" is judgement.)

## What they are really assessing
Whether you can protect a system or a commitment at the cost of being briefly unpopular, and whether you do it well: early, with a reason the other person accepts, with an alternative, and without relitigating it afterwards. They also check that you say yes most of the time — a habit of refusing is a different signal.

## Best stories
- [[Bulk Transaction Sync with Rate Limiting]] — a no built into the system: requests above the cap are rejected with a clear message.
- [[Pushing Back on Scope or Deadline]] — the template for a no to a date or a scope.
- [[Disagreeing with a Product Decision]] — the template for a no to a requirement.
- [[Lambda to Kubernetes Consolidation]] — a no to "move everything": the callback and queue processing stayed where they fitted.

## Answer outline
1. The request, and why yes was the easy answer (15 s).
2. Why I said no — the specific risk (15 s).
3. How I said it, and the alternative I offered (25 s).
4. What happened next (15 s).
5. What I learnt about saying no (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

The most useful no I have said was to a request my own API had been built to serve.

On our ledger service I built a bulk transaction-sync endpoint: give it a list or a file of customers and it publishes one sync event per customer to Kafka. The first version accepted any number of entries, because that was the most convenient thing for whoever called it. The work was rolled back for stability — fifty commits reverted `<confirm that the unbounded request size was the cause>`.

When I shipped it again, the endpoint said no. At most 2,000 entries per request, and soon afterwards I tightened that to 100. A request above the cap is rejected with a clear message rather than silently truncated, so the caller knows to send smaller batches and can pace them.

`<Add the human half: who used the endpoint, whether they wanted the larger limit back, and what you said.>` The alternative I can always offer a caller is the same work in smaller batches, called repeatedly — slower for them, safer for everything downstream of the worker.

Two things I learnt. A limit is a kindness to the caller as much as a protection for the system: it tells them what is safe to ask for. And a no is only useful with a reason and an alternative attached. What I would add next is a dry-run mode that reports how many events a request would publish before it publishes any.

## Traps
> [!warning] What a weak answer sounds like
> "I told them it was not possible." No reason they would accept, no alternative, no outcome. Also weak: a no that was really someone else's decision, or a story in which you were right and everyone else was foolish.

## Follow-ups
1. "How did they react?" — exact; if they were unhappy, say so and say how it settled.
2. "What if they had insisted?" — who decides, and what you would need in writing.
3. "Why 100 and not 2,000?" — know the reasoning: what the consumer could absorb.
4. "Tell me about a time you should have said no and did not." — the unbounded first version is one; so is any scope you accepted and regretted.
5. "How do you say no to someone senior?" — once, clearly, with options; then you commit.

## Related
### Themes
- [[Conflict & Disagreement]] · [[Ambiguity & Prioritisation]]
### Other questions
- [[A Time You Pushed Back]]
- [[Deciding What Not to Build]]
- [[Prioritising When Everything Is Urgent]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Who called the bulk endpoint, and did anyone ask for the higher limit back?
- [ ] The reasoning behind 2,000 and then 100.
- [ ] One no to a person rather than to a request shape — fill the template in [[Pushing Back on Scope or Deadline]].
- [ ] A time I said yes and should have said no.
