---
title: A Conflict With a Teammate
type: question
category: Generic
themes: ["Conflict & Disagreement", "Communication & Stakeholders"]
stories: ["[[Disagreeing with a Product Decision]]", "[[Pushing Back on Scope or Deadline]]", "[[Mentoring and Code Review]]"]
tags: [question, generic, conflict-disagreement, communication-stakeholders]
summary: "A technical disagreement with a peer, resolved by making the trade-off explicit and agreeing on how to decide — the interviewer grades the process, not who was right."
related: ["[[A Disagreement With Your Manager]]", "[[A Time You Pushed Back]]", "[[Giving Difficult Feedback]]", "[[Conflict & Disagreement]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# A Conflict With a Teammate

> [!abstract] What they are really asking
> "When you and a peer disagree, do you argue from evidence, stay respectful, and commit once a decision is made?" — a collaboration and ego check.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a story where you were right and they were wrong — it reads as score-settling.)

## What they are really assessing
Whether you separate the person from the problem, whether you can state the other side's position fairly, how you move a disagreement to a decision (data, prototype, escalation, time-box), and whether you commit afterwards. They also check whether the conflict was about something that mattered.

## Best stories
- [[Disagreeing with a Product Decision]] — template: fill with a real disagreement about a product call that you took to the PM with a trade-off table.
- [[Pushing Back on Scope or Deadline]] — template: a scope or timeline disagreement resolved by re-cutting the work.
- [[Mentoring and Code Review]] — template: a code-review disagreement (design, not style) and how you settled it.

## Answer outline
1. The disagreement, stated neutrally (15 s): what each of you wanted and why — give their reason its best form.
2. What made it hard (10 s): time pressure, both options workable, no obvious owner.
3. How you moved it (30 s): wrote the trade-offs down, proposed a way to decide, involved the right third person only if needed.
4. The decision and your commitment (15 s): even if it was not your option.
5. What you learned about handling the next one (10 s).

## Sample answer
Template — fill every bracket with a real event before use:

"On <fill: service>, a teammate and I disagreed about <fill: the decision — e.g. whether to put X in the BFF or the domain service / whether to ship a sync call or an event>. Their case was <fill: their strongest argument>; mine was <fill: yours — e.g. the duplicate-prevention logic belongs next to the transaction record, not in the BFF, because two clients would otherwise need to agree>.

What made it hard was <fill: deadline / both options worked in UAT / no clear owner>. Rather than keep debating in the PR, I wrote a short note with the two options, what each cost us in <fill: latency / coupling / ops burden>, and the one question that would decide it: <fill: the deciding question>. We <fill: ran a quick spike / asked the PM about the actual requirement / agreed a reversibility test>, and the answer was <fill: outcome>.

We went with <fill: whose option>, and I <fill: implemented it / reviewed it> without re-litigating. What I took from it is that most of our disagreements were really about an unstated requirement, so now I ask for that first."

## Traps
> [!warning] What a weak answer sounds like
> "We never really have conflicts" (reads as avoidance), a personality clash with no technical substance, winning by escalating to the manager, or a story where you quietly did it your way anyway. Also weak: describing the other person as difficult — the interviewer may picture themselves as that person.

## Follow-ups
1. "What if they had still disagreed after the data?" — time-box, pick the reversible option, revisit with a date.
2. "What was their reaction to your write-up?" — be honest; a good story has them improving your option.
3. "Have you ever been the one who was wrong?" — bridge to [[Receiving Critical Feedback]].
4. "How did it affect the working relationship?" — one concrete positive consequence.

## Related
### Themes
- [[Conflict & Disagreement]] · [[Communication & Stakeholders]]
### Other questions
- [[A Disagreement With Your Manager]]
- [[A Time You Pushed Back]]
- [[Giving Difficult Feedback]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Pick the real disagreement for this note (code-review or design); the sources record outcomes, not the arguments, so this must come from memory.
- [ ] Make sure the story is one where the other person would recognise themselves fairly.
