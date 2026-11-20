---
title: Failure & Learning
type: theme
tags: [theme, failure-learning]
aliases: [Mistakes, Learning from failure, Growth from failure]
summary: "Failure answers are graded on the distance between the mistake and the change you made because of it — plain statement, containment, repair, a systemic change and evidence that it held; three real stories and a template with six seeds."
related: ["[[Ownership]]", "[[Reliability & Incidents]]", "[[Mentoring & Growth]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Failure & Learning

> [!abstract] In one sentence
> A failure answer is graded on the distance between the mistake and the change you made because of it — not on the mistake.

**Map:** [[Themes MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> For your chosen failure: what do you do differently every working day because of it? If the answer is "I am more careful", it is not finished.

## What it means at SDE-2

| Level | What this theme looks like |
|---|---|
| SDE-1 | Admits a mistake when it is found; fixes the instance. |
| SDE-2 | Finds and reports their own mistakes, contains them first, and changes a habit or a system so the same class of mistake is harder. |
| Senior | Makes failure cheap for the whole team: blameless reviews, guard rails, defaults. |

## What interviewers listen for
- A real mistake that was yours, stated in one plain sentence.
- Containment before explanation: revert, disable, restore.
- Who you told, and how early.
- The belief that was wrong ("internal endpoints get sensible inputs").
- A change that lives in the system — a cap, a pipeline step, a test — not only in your intentions.
- Evidence that it held.

```mermaid
flowchart LR
    t0["Failure and<br/>learning"] --> s1["State it<br/>plainly"]
    t0 --> s2["Contain before<br/>explaining"]
    t0 --> s3["Name the belief<br/>that was wrong"]
    t0 --> s4["Change the<br/>system"]
    s1 --> e1["A change request that could<br/>be approved twice"]
    s2 --> e2["Fifty commits reverted,<br/>redesign afterwards"]
    s3 --> e3["Clean-up is also a change:<br/>a consumer removed by mistake"]
    s4 --> e4["A hard cap per request;<br/>a workaround with no expiry<br/>is the counter-example"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Failure & Learning — What interviewers listen for.excalidraw]]
> [[Failure & Learning — What interviewers listen for.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Your evidence

> [!info] Coverage: good, with a choice to make
> Three real stories plus a template holding six seeds from your commit history. Decide which single failure is your primary and tell it in full; keep one more as a back-up.

- [[Configurable Risk Engine with Maker-Checker]] — a change request that could be approved twice — the origin of "what if this arrives twice?".
- [[Kafka Consumer Rebalancing Incident]] — the incident itself, and a clean-up afterwards that removed a consumer by mistake.
- [[NSDL Error Handling and Kafka Retry Hardening]] — a hard-coded workaround shipped under pressure and removed two weeks later.
- [[A Mistake I Owned]] — *template to fill:* six seeds — a bypass left in, a consumer deleted, a listener disabled, a wrong timezone, an unbounded endpoint, secrets logged.

Also touches this theme (not tagged with it):
- [[Bulk Transaction Sync with Rate Limiting]] — the largest: an unbounded endpoint rolled back and re-shipped with a cap.
- [[Greenfield Lending Offers Service]] — more surface than the bet justified.
- [[Ledger Service Java 8 to 17 Migration]] — a test step removed from the pipeline for speed and not restored promptly.

## Questions that probe it
- **Generic:** [[A Production Incident You Handled]] · [[A Technical Decision You Regret]] · [[A Time You Failed]] · [[A Time You Learned Something Quickly]] · [[A Time You Missed a Deadline]] · [[Receiving Critical Feedback]] · [[Your Biggest Weakness]]
- **Hiring Manager:** [[The Hardest Bug You Debugged]]

## Phrases that signal maturity
- "The mistake was mine: I…"
- "I reverted first and diagnosed afterwards."
- "What I believed then, and no longer believe, is…"
- "The fix is in the pipeline, so it does not depend on me remembering."
- "It has not recurred, and here is how I know."
- "A variant did happen again, and the second time I changed…"

## Anti-patterns
> [!warning] What loses points
> - A humble-brag: "I took on too much because I care."
> - A failure that was really someone else's.
> - No change afterwards, or only "I learnt to communicate better".
> - Softening adjectives — "a slight oversight" — that make the interviewer distrust the rest.
> - A catastrophe with no recovery; choose one where the ending shows judgement.

## Gaps to close
- [ ] Choose the primary failure and the back-up; write both into [[A Mistake I Owned]].
- [ ] The real root cause of the double approval in the risk engine.
- [ ] For each seed: how far did it travel (branch, UAT, beta, production) and who found it?

## Related
### Neighbouring themes
- [[Ownership]] · [[Reliability & Incidents]] · [[Mentoring & Growth]]
### Frameworks
- [[STAR Method for SDE-2]] · [[Follow-up Probes and How to Handle Them]] · [[Story Selection Matrix]]
