---
title: A Disagreement With Your Manager
type: question
category: Generic
themes: ["Conflict & Disagreement", "Communication & Stakeholders"]
stories: ["[[Pushing Back on Scope or Deadline]]", "[[Disagreeing with a Product Decision]]", "[[Bulk Transaction Sync with Rate Limiting]]"]
tags: [question, generic, conflict-disagreement, communication-stakeholders]
summary: "Disagreeing upward with evidence and a proposal, then committing to the call — the test is whether you can be candid with authority without being insubordinate."
related: ["[[A Conflict With a Teammate]]", "[[A Time You Pushed Back]]", "[[A Time You Said No]]", "[[Conflict & Disagreement]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# A Disagreement With Your Manager

> [!abstract] What they are really asking
> "Will you tell me when I am wrong, in a way I can act on, and then back the decision?" — the hiring manager is asking whether they want to manage you.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a story where you went around your manager, or one where you simply complied and resented it.)

## What they are really assessing
Candour plus judgement. They want to see that you raised the concern early and privately, with the cost stated in their terms (risk, time, customer), that you offered an alternative, and that once the decision was made you executed it fully. "Disagree and commit" is the shape they expect.

## Best stories
- [[Pushing Back on Scope or Deadline]] — template: the scope or date you thought was unsafe, and the re-cut you proposed.
- [[Disagreeing with a Product Decision]] — template: when the disagreement was about *what* to build, taken through your manager.
- [[Bulk Transaction Sync with Rate Limiting]] — a real technical seed: the argument for caps (2000 → 100 CRN entries) and rate limiting after the rolled-back release.

## Answer outline
1. The decision and your concern (15 s): what they wanted, what you saw as the risk.
2. How you raised it (15 s): privately, early, with evidence, in their vocabulary.
3. Your alternative (15 s): a concrete, cheaper or safer option.
4. The outcome (15 s): adopted, partly adopted, or overruled — and what you did next.
5. Reflection (10 s).

## Sample answer
Template — fill before use; the bulk-sync seed is real, the conversation details must be yours:

"When we were re-shipping the ledger bulk transaction sync after the first release had been rolled back, <fill: manager> wanted <fill: the original scope or date — e.g. the unbounded bulk endpoint back in production by the same week>. My concern was that the previous release had been rolled back for stability, that the endpoint accepted unbounded CRN lists `<confirm that this was the cause>`, and that re-shipping it without a cap risked repeating the rollback.

I raised it in our one-to-one with the evidence from the rollback and proposed a smaller change: cap the entries per request — we started at 2,000 and settled on 100 — add logging before every publish, and switch the producer to Zstd so throughput was not the constraint. That let us ship on <fill: date> with a bounded blast radius.

<fill: how it landed — adopted fully / they kept the date but accepted the cap>. Once agreed I owned the delivery without reopening it. The lesson for me was that pushing back works when it comes with a smaller plan, not a longer one."

## Traps
> [!warning] What a weak answer sounds like
> "I disagreed but did it anyway" with no attempt to influence; escalating over their head; a disagreement about something trivial; or a story that makes the manager look foolish. Also weak: claiming you were proven right afterwards with relish.

## Follow-ups
1. "What if they had said no?" — commit, add monitoring, agree a checkpoint to revisit.
2. "How did you know your risk estimate was right?" — the rollback evidence; be honest about uncertainty.
3. "Do you disagree often?" — rarely on direction, regularly on sequencing and risk; give the ratio honestly.
4. "How did your manager describe this later?" — bridge to [[What Your Manager Would Say About You]].

## Related
### Themes
- [[Conflict & Disagreement]] · [[Communication & Stakeholders]]
### Other questions
- [[A Conflict With a Teammate]]
- [[A Time You Pushed Back]]
- [[A Time You Said No]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Confirm whether the bulk-sync cap discussion was actually a disagreement with your manager or a team decision — only use it here if it was the former.
- [ ] Fill the template with the strongest real upward disagreement you can tell fairly.
