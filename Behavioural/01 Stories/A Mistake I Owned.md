---
title: A Mistake I Owned
type: story
project: To fill in
period: ""
themes: [Failure & Learning, Ownership]
verified: false
tags: [story, failure-learning, ownership, template]
aliases: [Failure story, Mistake story template, Biggest mistake]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Bulk Transaction Sync with Rate Limiting]]", "[[Kafka Consumer Rebalancing Incident]]", "[[NSDL Error Handling and Kafka Retry Hardening]]", "[[Failure & Learning]]", "[[Ownership]]"]
summary: "A template, not a finished story: prompts for the one real mistake Kunal is willing to tell in full — with six seeds from his record (a verification bypass left in after UAT, a consumer deleted during a clean-up, an SQS listener disabled by accident, a cron scheduled in the wrong timezone, an unbounded bulk endpoint that was rolled back, secrets logged while debugging) and the five beats an interviewer listens for."
created: 2026-11-19
updated: 2026-11-19
---

# A Mistake I Owned

> [!abstract] What this note is
> A template for the failure story. Pick **one** seed, tell it in full, and keep the others as back-ups for "tell me about another". The interviewer is not grading the mistake; they are grading the distance between the mistake and the change you made because of it.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The mistake I learnt the most from was mine alone: I `<what you did>`. Here is what it cost, what I did in the first hour, and what I changed so it cannot happen the same way again."

## Seeds from your record

All six are in your commit history. Choose by two tests: it was clearly yours, and the fix changed how you work.

| Seed | What the record says | Why it is a good or risky choice |
|---|---|---|
| Verification bypass left in | A Digio face-match bypass added for UAT testing was reverted later (agent onboarding, BHAR-175) | Strong in fintech: small, yours, compliance-relevant. Know exactly how far it travelled before it was reverted. |
| Consumer deleted in a clean-up | The policy-renewal consumer and insurance retry logic were removed by accident during topic clean-up and restored (VAS, BHAR-537) | Good "clean-up is also a change" lesson. Know who or what caught it. |
| Listener disabled by accident | An SQS listener was commented out and later restored (agent onboarding, BHAR-200) | Small; use as a back-up. |
| Wrong timezone on a schedule | The Aadhaar-seeding MIS cron ran at 8 am UTC instead of 8 am IST and was corrected (cron Lambda, NSDL-83) | Classic, low-drama, easy to explain; modest impact. |
| Unbounded bulk endpoint | The ledger bulk-sync work was rolled back — 50 commits reverted — and re-shipped with caps (BHAR-400) | The biggest. Use it only if the design gap was yours; see [[Bulk Transaction Sync with Rate Limiting]]. |
| Secrets logged while debugging | Loaded secrets were logged during a Secrets Manager migration and the logging later removed (agent onboarding) | Honest and instructive, but think hard before telling it to a fintech interviewer; if you do, lead with rotation and the control you added. |

## Situation

> [!todo] Fill in
> What were you doing, under what pressure, and why did the shortcut or omission look reasonable at the time? Two or three sentences — the interviewer needs to believe a careful person could have done it.

## Task

> [!todo] Fill in
> What exactly was your responsibility? Say "mine" early.

## Action

> [!todo] Fill in, as numbered steps
> 1. The mistake, in one plain sentence with no softening adjectives.
> 2. How it was discovered, and by whom — you, a reviewer, QA, an alert, a customer.
> 3. The first hour: contain (revert, disable, restore), verify, tell the people who needed to know.
> 4. The repair: data fixed, messages replayed, secrets rotated — whatever "made whole" meant.
> 5. The systemic change: a check in the pipeline, a config instead of code, a review rule, an alert, a habit.

```mermaid
flowchart LR
    m["The mistake,<br/>stated plainly"] --> d["How it was<br/>discovered"]
    d --> c["Contain first:<br/>revert, disable, restore"]
    c --> t["Tell the people<br/>affected, early"]
    t --> r["Repair the damage<br/>and verify"]
    r --> s["Change the system<br/>so it cannot recur"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[A Mistake I Owned — Action.excalidraw]]
> [[A Mistake I Owned — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Fill in |
|---|---|
| Impact: who or what was affected, for how long | `<add metric>` |
| Time from discovery to containment | `<add metric>` |
| The systemic change, and evidence that it has held | `<add>` |
| What you do differently every day because of it | `<add>` |

## Reflection

> [!todo] Fill in
> One or two sentences without self-punishment and without excuses. Name the belief that was wrong ("test scaffolding is not production code", "deleting is safe", "internal endpoints get reasonable inputs").

## 30-second version

"While `<context>`, I `<mistake>`. It `<impact>` and was caught by `<how>`. I `<contained it>` within `<time>`, `<repaired>`, and then `<systemic change>`. Since then `<evidence it held>`."

## Follow-up probes

- **"Did it reach production? Did customers notice?"** → Exact answers. "Near miss" and "incident" are different stories.
- **"Why did review or tests not catch it?"** → Describe the gap without blaming the reviewer, then what you added.
- **"What would have happened if it had not been caught?"** → Show that you understand the blast radius.
- **"Has it happened again?"** → If a variant did, say so and say what you changed the second time.
- **"Tell me about another mistake."** → Have a second seed ready, shorter.

## Questions this story answers

- [[A Time You Failed]]
- [[A Technical Decision You Regret]]
- [[Receiving Critical Feedback]]
- [[Your Biggest Weakness]]
- [[A Time You Missed a Deadline]]
- [[Taking Ownership of Something Broken]]
- [[A Production Incident You Handled]]

## Evidence to confirm

- [ ] Which seed you are telling, and that the mistake was yours
- [ ] How far it travelled (branch, UAT, beta, production) and what the real impact was
- [ ] Who discovered it
- [ ] That the systemic change exists today and you can point to it
- [ ] For the secrets seed: whether the secrets were rotated

## Related

- Themes: [[Failure & Learning]], [[Ownership]]
- Stories: [[Bulk Transaction Sync with Rate Limiting]], [[Kafka Consumer Rebalancing Incident]], [[NSDL Error Handling and Kafka Retry Hardening]], [[Background Verification with Face Match and PDF Reports]], [[Configurable Risk Engine with Maker-Checker]]
- Frameworks: [[STAR Method for SDE-2]], [[Red Flags to Avoid]], [[Follow-up Probes and How to Handle Them]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Which seed is my primary, and which is my back-up? 
- [ ] Can I tell it in ninety seconds without the word "but"?
