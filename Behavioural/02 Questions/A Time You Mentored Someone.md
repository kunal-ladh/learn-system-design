---
title: A Time You Mentored Someone
type: question
category: Generic
themes: ["Mentoring & Growth", "Leadership Without Authority"]
stories: ["[[Mentoring and Code Review]]", "[[Building Bharat Agent Onboarding from Scratch]]"]
tags: [question, generic, mentoring-growth, leadership-without-authority]
summary: "One person, one gap, one method, one visible change — the shape of a credible mentoring story; the template story must be filled from a real relationship before this is used."
related: ["[[Giving Difficult Feedback]]", "[[Underperformance in a Peer]]", "[[How You Ensure Code Quality]]", "[[Mentoring & Growth]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# A Time You Mentored Someone

> [!abstract] What they are really asking
> "Do you make the people around you better, and do you do it deliberately rather than by answering questions when asked?" — the multiplier test for SDE-2.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: "I helped juniors with their doubts" — no person, no gap, no outcome.)

## What they are really assessing
Whether you can name a specific person and the specific skill they lacked, whether you chose a method suited to them (pairing, review comments, a design doc exercise), whether you measured progress by *their* independence rather than your effort, and whether you adjusted when it was not working.

## Best stories
- [[Mentoring and Code Review]] — template: fill with the real person (role, not necessarily name), the gap, and what changed.
- [[Building Bharat Agent Onboarding from Scratch]] — a seed only if someone joined the service later and you onboarded them to it; otherwise do not use.

## Answer outline
1. Who and what gap (15 s): "a newer engineer who could write the code but not reason about the failure modes".
2. Why you, and how you framed it with them (10 s).
3. The method (25 s): what you did weekly, concretely.
4. How you knew it worked (15 s): what they did without you.
5. What you learned about mentoring (10 s).

## Sample answer
Template — do not deliver until every bracket is real:

"<fill: who — e.g. an engineer who joined the Bharat team in 2025> was shipping features fine but <fill: the gap — e.g. their Kafka consumers had no idempotency or retry handling, and their pull requests hid the risky part in the middle>. I <fill: how it started — offered / was asked by my manager> to work with them on it.

Rather than reviewing harder, I changed the loop. For <fill: n> weeks we <fill: the method — e.g. paired for an hour on their design before they wrote code; I asked the same three questions every time: what happens if this message arrives twice, what happens if the downstream is down, how will we know>. In code review I stopped suggesting fixes and started asking which of the three questions a change answered. For the NSDL error-handling work I <fill: e.g. let them own the Kafka publisher retry change end to end while I reviewed>.

The signal it worked was <fill: e.g. their next service PR had the retry and idempotency section in the description before I asked, and they caught a missed-message risk in someone else's review>. What I learned is that the questions transfer better than the answers."

## Traps
> [!warning] What a weak answer sounds like
> Generic helpfulness, no named gap, success measured by "they thanked me", or mentoring that was really delegation. Also weak: taking credit for their growth — the story should make *them* look good.

## Follow-ups
1. "What did you try that did not work?" — have one adjustment.
2. "How did you give them feedback when they got it wrong?" — bridge to [[Giving Difficult Feedback]].
3. "Who mentored you, and what did you take from it?" — be ready; it shows you value it.
4. "Would they describe it the same way?" — if unsure, say what they would say.

## Related
### Themes
- [[Mentoring & Growth]] · [[Leadership Without Authority]]
### Other questions
- [[Giving Difficult Feedback]]
- [[Underperformance in a Peer]]
- [[How You Ensure Code Quality]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Identify the real person and gap — the sources contain no mentoring facts, so this note is empty until you fill it.
- [ ] If there is no strong mentoring story, prepare the honest version: code-review mentoring plus what you would do with a formal mentee.
