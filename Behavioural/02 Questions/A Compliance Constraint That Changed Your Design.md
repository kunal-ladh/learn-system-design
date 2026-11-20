---
title: A Compliance Constraint That Changed Your Design
type: question
category: Fintech
themes: ["Security & Compliance", "Technical Trade-offs"]
stories: ["[[Background Verification with Face Match and PDF Reports]]", "[[Template-Based SMS Notification System]]", "[[Configurable Risk Engine with Maker-Checker]]", "[[Building Bharat Agent Onboarding from Scratch]]"]
tags: [question, fintech, security-compliance, technical-trade-offs]
summary: "A rule you did not choose that reshaped what you built — told on background verification, where 'no agent onboards a customer until verified' became two default-false flags, an officer-only role, a masked report and an activity log."
related: ["[[Regulated-Environment Trade-offs]]", "[[Handling PII and Compliance]]", "[[Designing for Auditability]]", "[[Security & Compliance]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# A Compliance Constraint That Changed Your Design

> [!abstract] What they are really asking
> "When a rule you cannot negotiate lands on your design, do you bolt it on, or do you let it shape the design properly?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: treating compliance as an obstacle you worked around. The strong answer shows the constraint made the design better, or at least more honest.)

## What they are really assessing
Whether you understand the intent behind a constraint well enough to build it in, rather than satisfying the letter. Signals: you can state the rule and its reason, you show the design before and after, and the compliant behaviour is the default — it does not rely on someone remembering.

## Best stories
- [[Background Verification with Face Match and PDF Reports]] — a gate: two flags that start false, an officer role, evidence in a generated report.
- [[Template-Based SMS Notification System]] — a template requirement turned messages into template IDs with placeholders — confirm whose rule it was.
- [[Configurable Risk Engine with Maker-Checker]] — no risk rule changes without a second person: edit-in-place became request and approve.
- [[Building Bharat Agent Onboarding from Scratch]] — mobile numbers out of URL paths, done with versioned APIs.
- Also usable: [[Dual-Auth System for Inventory Manager]].

## Answer outline
1. The rule, and the reason behind it (15 s).
2. What the design would have been without it (10 s).
3. What it became: the constraint as a default (30 s).
4. What it cost (10 s).
5. Why the constrained design is the better one (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

On the agent-onboarding service for our payments-bank partnership, the constraint was simple to state: an agent must not onboard customers until their background verification is complete, and that verification has to be evidenced.

Without that rule, verification could have been a single field set by an operator. With it, the design changed in four ways.

First, it became a gate that fails closed. There are two flags — whether the agent is background-verified, and whether customer onboarding is allowed — and both start as false for every new agent. Nothing upstream has to remember to block an unverified agent; the default does it.

Second, access is restricted. Searching for an agent by mobile number in this flow needs a specific background-verification officer permission `<confirm which other endpoints it guards>`.

Third, the evidence is generated, not typed. The flow runs from document collection through a face match to a PDF report built from a template — the agent's photos, the match score, the officer's own selfie — with the PAN masked, because the report itself is a document that travels. There are also APIs to capture photographs of the shop during the field visit.

Fourth, every step writes to an activity log, so a partly finished verification is visible and can be explained.

The cost was time: roughly three months for something that could have been a checkbox. But the checkbox would have been a claim, and this is a record — which is what the bank and an auditor actually need.

## Traps
> [!warning] What a weak answer sounds like
> "Compliance made us add extra checks." No rule stated, no reason, no change of shape. Or a story about getting an exemption. Also weak: a compliant path that depends on people following a procedure.

## Follow-ups
1. "What was the actual rule, and whose was it?" — the bank's, a regulator's, or internal policy; be exact, and do not cite a regulation you cannot explain.
2. "Did the constraint slow delivery? How did you handle that?" — yes; say what you phased.
3. "How do you know the gate cannot be bypassed?" — and here be honest: a UAT bypass of the face match once stayed in longer than it should have and was reverted. Know how far it travelled.
4. "What happens when the rule changes?" — the template-based report and configuration make wording and fields cheap to change.
5. "Give me another example." — template-based SMS, or maker-checker.

## Related
### Themes
- [[Security & Compliance]] · [[Technical Trade-offs]]
### Other questions
- [[Regulated-Environment Trade-offs]]
- [[Handling PII and Compliance]]
- [[Designing for Auditability]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Whose rule was it — bank, regulator or internal? State it in one sentence I can defend.
- [ ] How far did the UAT face-match bypass travel before it was reverted?
- [ ] Has the report been used in an audit or a dispute?
- [ ] Time from invite to verified, before and after (`<add metric>`).
