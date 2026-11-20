---
title: A Difficult Stakeholder
type: question
category: Generic
themes: ["Communication & Stakeholders", "Conflict & Disagreement"]
stories: ["[[Disagreeing with a Product Decision]]", "[[Pushing Back on Scope or Deadline]]", "[[NSDL Payments Bank Services and S2S Callbacks]]", "[[NSDL Error Handling and Kafka Retry Hardening]]"]
tags: [question, generic, communication-stakeholders, conflict-disagreement]
summary: "Someone whose needs, pace or style made the work harder — what they actually needed, what you changed in how you worked with them, and the outcome — with a scaffold to fill from a real episode and seeds from the partner-bank work."
related: ["[[Working With Another Team]]", "[[A Time You Pushed Back]]", "[[A Disagreement With Your Manager]]", "[[Communication & Stakeholders]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# A Difficult Stakeholder

> [!abstract] What they are really asking
> "When someone is hard to work with, do you find out why — or do you decide they are the problem?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: making the stakeholder sound unreasonable. Describe them so that they would recognise themselves and agree with the description.)

## What they are really assessing
Empathy with a spine: can you state the stakeholder's real constraint, adapt how you communicate, hold the line on what matters, and keep the relationship. "Difficult" usually means different incentives, a different clock or missing information — show that you looked for which.

## Best stories
- [[Disagreeing with a Product Decision]] — the template for a product or business stakeholder.
- [[Pushing Back on Scope or Deadline]] — the template for a stakeholder with a fixed date.
- [[NSDL Payments Bank Services and S2S Callbacks]] — an external stakeholder: a partner bank's team on its own schedule and its own rules.
- [[NSDL Error Handling and Kafka Retry Hardening]] — pressure from production: registrations blocked, a workaround shipped — who was pressing, and what did you agree?

> [!note] This note is a scaffold
> Your documents record what you built, not the conversations around it. Fill the placeholders from one real episode. If you cannot think of a difficult stakeholder, use the one whose clock was most different from yours — usually the partner bank or the mobile release cycle.

## Answer outline
1. Who they were (role) and what made it hard — in neutral words (15 s).
2. What they actually needed, once I understood it (15 s).
3. What I changed: cadence, format, the level of detail, who was in the room (25 s).
4. The line I held, and why (15 s).
5. The outcome, for the work and for the relationship (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

`<Role — for example, the partner bank's integration contact, or a product owner>` and I were working on `<the piece of work — for example, the server-to-server callback for the NSDL integration, or the agent-registration failures in early 2026>`. What made it hard was `<the neutral description: they needed answers the same day, or their requirements changed between calls, or their environment was only available in fixed windows>`.

My first reaction was frustration, and it did not help. So I asked what was behind it. It turned out `<their real constraint — for example, they answered to a compliance deadline, or a field team was blocked every day the registrations failed>`. That changed how I read every message they sent.

I changed three things. I stopped sending technical detail and sent a short status in their terms: what works today, what does not, the date for the next change. I agreed `<a fixed cadence>` so that updates arrived before they had to ask. And I put the contract in writing — `<for the callback: the request shape, the IP allow-list, the error codes; for the registration failures: what each failure reason means>` — so disagreements were about a document rather than about memory.

The line I held was `<what you would not do — for example, shipping without audit logging, or leaving a workaround in place without an end date>`.

It ended with `<the outcome>`, and `<the state of the relationship — did they ask for you on the next piece of work?>`.

## Traps
> [!warning] What a weak answer sounds like
> "They kept changing their mind and did not understand technology." No curiosity about their side, no change in your own behaviour, no line held. Also weak: a story where you simply did everything they asked — that is compliance, not stakeholder management.

## Follow-ups
1. "What was their side of it?" — you must be able to argue it well.
2. "What did you get wrong?" — usually: you assumed intent, or you waited too long to talk.
3. "Did you escalate?" — if yes, how you told them first.
4. "What would you do if the same person joined your next project?" — the working agreement you would set on day one.

## Fintech angle
A bank or a compliance team is not being difficult when it asks for evidence, sign-off or a slower roll-out; that is its job. Say so. The strong answer shows you gave it what it needed to say yes — logs, a written contract, a test in its UAT — rather than waiting for it to relax.

## Related
### Themes
- [[Communication & Stakeholders]] · [[Conflict & Disagreement]]
### Other questions
- [[Working With Another Team]]
- [[A Time You Pushed Back]]
- [[A Disagreement With Your Manager]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Which real person is this about? Write the role and the piece of work.
- [ ] Their constraint, in one sentence they would agree with.
- [ ] The line I held.
- [ ] For the pincode workaround: who knew, who agreed, and what did I tell them when it was removed?
