---
title: Giving Difficult Feedback
type: question
category: Generic
themes: ["Mentoring & Growth", "Communication & Stakeholders"]
stories: ["[[Mentoring and Code Review]]", "[[Disagreeing with a Product Decision]]"]
tags: [question, generic, mentoring-growth, communication-stakeholders]
summary: "Telling a peer something they did not want to hear — about a design, a pull request or a habit — privately, specifically, with the impact named and a way forward, and then checking it landed."
related: ["[[Receiving Critical Feedback]]", "[[Underperformance in a Peer]]", "[[A Conflict With a Teammate]]", "[[Mentoring & Growth]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Giving Difficult Feedback

> [!abstract] What they are really asking
> "Will you tell a colleague the uncomfortable thing, or will you let it slide and complain to me later?" — a courage-plus-care test.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: feedback delivered as a review comment with no conversation — that is not difficult, it is asynchronous.)

## What they are really assessing
Whether you give feedback early and privately, whether you describe behaviour and impact rather than character, whether you offered help, and whether you followed up. They also check that the feedback was actually difficult — a real risk to the relationship or to their standing.

## Best stories
- [[Mentoring and Code Review]] — template: the real conversation, usually about a repeated pattern in someone's code or how they handled an incident.
- [[Disagreeing with a Product Decision]] — template: if the hard feedback went to a PM or stakeholder rather than an engineer.

## Answer outline
1. The behaviour and its impact (15 s) — on the system, the team or a customer.
2. Why it was hard to say (10 s): seniority, relationship, timing.
3. How you said it (20 s): private, specific, impact, question.
4. Their response and the agreed change (15 s).
5. Follow-up and what you learned (15 s).

## Sample answer
Template — fill before use:

"<fill: who — role, e.g. a peer on the Bharat team> had a pattern of <fill: the behaviour — e.g. merging Kafka consumer changes straight to the release branch after testing locally, skipping UAT, because 'it is just config'>. The impact was real: <fill: e.g. a consumer group in UAT stopped processing for a day and two other people lost time finding out why>.

It was hard to raise because <fill: e.g. they were more senior / we got on well / the last one had just happened and tempers were short>. I asked for ten minutes, privately, the same day. I described the two specific instances and what each one cost, not the habit, and I asked a question rather than making a rule: <fill: e.g. 'what would make UAT not feel like a tax for config changes?'>.

Their answer was <fill: e.g. that the UAT worker deploy step was manual and slow>, which was fair — so we <fill: e.g. added the UAT worker deploy to the pipeline so the safe path was also the fast path>. I checked in two weeks later; <fill: outcome>. What I took from it is that most 'difficult feedback' is easier when I bring the obstacle they are routing around."

## Traps
> [!warning] What a weak answer sounds like
> Feedback in a group channel, feedback about personality ("you are careless"), feedback with no follow-up, or a story where you told the manager instead. Also weak: a story where the other person simply agreed instantly — then it was not difficult.

## Follow-ups
1. "What if they had rejected it?" — restate the impact, agree what evidence would change your mind, escalate only if the risk persists.
2. "Have you given feedback upward?" — bridge to [[A Disagreement With Your Manager]].
3. "How do you decide what is worth saying?" — repeated, impactful, and fixable.

## Related
### Themes
- [[Mentoring & Growth]] · [[Communication & Stakeholders]]
### Other questions
- [[Receiving Critical Feedback]]
- [[Underperformance in a Peer]]
- [[A Conflict With a Teammate]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Identify the real conversation — the sources contain none; the UAT-skipping example above is illustrative shape only and must be replaced or confirmed.
