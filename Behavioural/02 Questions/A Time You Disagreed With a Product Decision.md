---
title: A Time You Disagreed With a Product Decision
type: question
category: Generic
themes: ["Conflict & Disagreement", "Customer & Business Impact"]
stories: ["[[Disagreeing with a Product Decision]]", "[[Fund Transfers with Limits, OTP and Duplicate Prevention]]", "[[Greenfield Lending Offers Service]]"]
tags: [question, generic, conflict-disagreement, customer-business-impact]
summary: "Engineering pushing on a product call with customer or risk evidence, offering a cheaper alternative, and accepting the business owner's final decision — product sense plus humility."
related: ["[[A Disagreement With Your Manager]]", "[[Deciding What Not to Build]]", "[[A Difficult Stakeholder]]", "[[Conflict & Disagreement]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# A Time You Disagreed With a Product Decision

> [!abstract] What they are really asking
> "Do you think about the customer and the business, not just the code — and can you influence product without owning it?" — a product-sense and influence check.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: disagreeing on technical taste and calling it a product disagreement.)

## What they are really assessing
Whether you understand *why* a product decision was made before arguing, whether your objection is grounded in user impact, risk or cost rather than preference, and whether you can propose a smaller experiment instead of a veto. They also check that you accept product's authority on product calls.

## Best stories
- [[Disagreeing with a Product Decision]] — template: the real case where you disagreed with a PM and how it resolved.
- [[Fund Transfers with Limits, OTP and Duplicate Prevention]] — a seed: decisions like beneficiary cooldown and same-bank restrictions are product-versus-risk trade-offs you can speak to.
- [[Greenfield Lending Offers Service]] — a seed: a service built, shipped and later decommissioned when business needs changed — useful for "what would you have questioned earlier?".

## Answer outline
1. The product decision and its stated goal (15 s) — steelman it.
2. Your concern in customer or risk terms (15 s).
3. The evidence or question you brought (15 s).
4. The alternative or experiment you proposed (15 s).
5. Outcome and commitment (15 s).

## Sample answer
Template — the brackets must be filled from a real conversation:

"On <fill: product — e.g. the Utkarsh fund-transfer flow / the lending offers service>, product wanted <fill: the decision — e.g. to let a newly added beneficiary receive a transfer immediately to reduce drop-off>. The goal was good: <fill: their goal — conversion / fewer support calls>.

My concern was <fill: the customer or risk cost — e.g. the cooldown on new beneficiaries is a fraud control that partner-bank guidelines expect, and removing it shifts risk onto the customer>. Instead of saying no, I asked what the drop-off actually was and whether the friction was the cooldown itself or the lack of feedback during it — <fill: what you found>.

I proposed <fill: the alternative — e.g. keep the cooldown but push real-time status to the app over SSE so the user sees exactly when the beneficiary becomes active>. Product agreed to <fill: outcome>, and I built it. Where they kept their original call on <fill: the part they kept>, I shipped it as specified.

What I learned is that most product disagreements dissolve when I ask for the metric behind the request."

## Traps
> [!warning] What a weak answer sounds like
> "Product does not understand tech", a disagreement about UI colours, or a story where you refused to build something. Also weak: never having disagreed — at SDE-2 they expect you to have opinions about what you build and why.

## Follow-ups
1. "How did you find out what product's real goal was?" — the question you asked; the metric.
2. "What if they had overruled you entirely?" — build it, instrument it, bring the data back.
3. "Give an example where product was right and you were wrong." — have one.

## Fintech angle
Product-versus-risk tension is the normal state in fintech: limits, cooldowns, OTP steps, maker-checker all cost conversion. Show you can hold both — "we kept the control and removed the *uncertainty*, not the friction".

## Related
### Themes
- [[Conflict & Disagreement]] · [[Customer & Business Impact]]
### Other questions
- [[A Disagreement With Your Manager]]
- [[Deciding What Not to Build]]
- [[A Difficult Stakeholder]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Confirm whether the beneficiary cooldown or SSE status work actually came from a product disagreement — if not, use a different real example and keep these as talking points only.
