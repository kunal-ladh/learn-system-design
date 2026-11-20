---
title: Working With Another Team
type: question
category: Generic
themes: ["Communication & Stakeholders", "Leadership Without Authority"]
stories: ["[[NSDL Payments Bank Services and S2S Callbacks]]", "[[Building Bharat Agent Onboarding from Scratch]]", "[[Kafka Migration from Confluent to AWS MSK]]", "[[Real-Time Events with Kafka MSK and SSE]]"]
tags: [question, generic, communication-stakeholders, leadership-without-authority]
summary: "A dependency on people you do not manage — the contract you agreed, how you kept both sides unblocked, and what you did when the timelines differed — told on API versioning for the mobile apps, with the bank callback as the second example."
related: ["[[A Difficult Stakeholder]]", "[[Influencing Without Authority]]", "[[Working With a Banking Partner API]]", "[[Communication & Stakeholders]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Working With Another Team

> [!abstract] What they are really asking
> "When your work depends on another team — or theirs on yours — do you make it easy for them, and do you protect the date without steamrolling?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a story where the other team is the villain. The interviewer will imagine being that team.)

## What they are really assessing
Collaboration mechanics: did you agree an explicit contract, find out their constraints early, give them something to build against, and absorb change on your side when that was cheaper for the whole. SDE-2 signal: you designed the interface so that the two teams did not have to release together.

## Best stories
- [[Building Bharat Agent Onboarding from Scratch]] — mobile numbers moved out of URL paths without breaking older app versions: old endpoints kept, v2 added.
- [[NSDL Payments Bank Services and S2S Callbacks]] — the bank's team calling into Niyo: contract, IP allow-list, audit logging, and minimum-app-version gates.
- [[Kafka Migration from Confluent to AWS MSK]] — a cut-over across six-plus services, one environment at a time.
- [[Real-Time Events with Kafka MSK and SSE]] — an event vocabulary the mobile team could parse once.
- Also usable: [[Five Microservices for the Utkarsh Neobank]], [[Template-Based SMS Notification System]].

## Answer outline
1. Who the other team was and what each side needed (15 s).
2. The constraint on their side that shaped the design (15 s).
3. The contract or mechanism that decoupled you (25 s).
4. What you absorbed on your side to make it work (15 s).
5. The result for both teams (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

On the agent-onboarding service, several endpoints carried the agent's mobile number in the URL path. That is a privacy problem — paths end up in access logs and proxies — so in April and May 2025 I moved it out of the path.

The difficulty was not the code; it was that the consumers were mobile apps on a different release cycle. A backend change deploys in minutes. An app release goes through the store, and older versions stay on customers' phones. If I had simply changed the endpoints, every agent on an old app version would have broken on the day I deployed.

So I made the change something the two teams did not have to release together. I kept the old endpoints for previous app versions and added v2 endpoints for new ones, so the app team could adopt them in their next release `<add: how you agreed the timeline with them>`. On the NSDL services we used a related mechanism — a minimum app version, raised deliberately — to retire old behaviour once enough users had moved.

What I absorbed was two versions of the same endpoints to maintain for a while, and a serialisation bug I had to fix during the refactor. What both teams got was a security improvement with no forced upgrade and no coordinated release day `<add metric: when were the old endpoints retired?>`.

## Traps
> [!warning] What a weak answer sounds like
> "They were slow, so I did it myself" or "I escalated to their manager." Also weak: no contract — if you cannot say what the two teams agreed, the collaboration happened to you.

## Follow-ups
1. "What did the other team need from you that you could not give?" — a real constraint on your side, and what you offered instead.
2. "How did you handle a disagreement about the contract?" — the strongest version of their position, then what you settled on.
3. "How long did you keep the old endpoints?" — exact; and the rule for retiring them.
4. "What would you do if they missed their date?" — the fallback that keeps you shipping: a flag, a default, the old path.
5. "Tell me about working with an external team." — the bank: callback contract, IP ranges, UAT environments, lead times.

## Fintech angle
With a partner bank the other team is outside your company and on a slower clock. Emphasise the written contract, the UAT environment you validated against, and the audit logging on the callback — a bank's team trusts what it can verify.

## Related
### Themes
- [[Communication & Stakeholders]] · [[Leadership Without Authority]]
### Other questions
- [[A Difficult Stakeholder]]
- [[Influencing Without Authority]]
- [[Working With a Banking Partner API]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] What triggered moving the mobile number out of the path — a security review, an audit, or my own initiative?
- [ ] How did I actually coordinate with the app team: a document, a channel, a meeting? Who was my counterpart (role)?
- [ ] When were the v1 endpoints retired, if they were?
- [ ] One real disagreement with another team and how it settled.
