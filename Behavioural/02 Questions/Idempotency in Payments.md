---
title: Idempotency in Payments
type: question
category: Fintech
themes: ["Technical Trade-offs", "Security & Compliance"]
stories: ["[[Fund Transfers with Limits, OTP and Duplicate Prevention]]", "[[Configurable Risk Engine with Maker-Checker]]", "[[NSDL Payments Bank Services and S2S Callbacks]]"]
tags: [question, fintech, technical-trade-offs, security-compliance]
summary: "Why retries are certain and what makes a request safe to repeat — the key, where it is enforced, what the duplicate gets back — with three levels you have built: API reference, state transition, and job re-run."
related: ["[[Money-Movement Correctness]]", "[[Partner Bank Downtime]]", "[[Testing Financial Flows]]", "[[Technical Trade-offs]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Idempotency in Payments

> [!abstract] What they are really asking
> "A request to move money arrives twice. Convince me the customer is debited once." — a concept question with your own code as the proof.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: defining idempotency and stopping. Define it in one sentence, then show three places you built it and the one question you would still check.)

## What they are really assessing
Depth on the single most important property of a payment API: who generates the key, where uniqueness is enforced, how a race is handled, what a duplicate caller receives, and how the same idea applies to message consumers. Hand-waving here ends a fintech loop.

## Best stories
- [[Fund Transfers with Limits, OTP and Duplicate Prevention]] — a client-generated reference refused on repeat, and a repeated confirm refused separately.
- [[Configurable Risk Engine with Maker-Checker]] — the bug that taught it: a change request that could be approved twice.
- [[NSDL Payments Bank Services and S2S Callbacks]] — idempotent re-runs: a sync that marks what it has already synced.
- Also usable: [[Bulk Transaction Sync with Rate Limiting]].

```mermaid
flowchart TD
    c["Client creates a key<br/>once per intended payment"] --> s["Server tries to record<br/>the key first"]
    s --> u{"Unique constraint<br/>accepts it?"}
    u -->|"yes: first time"| do["Do the work,<br/>store the outcome"]
    u -->|"no: seen before"| prev{"Earlier outcome<br/>known?"}
    prev -->|"finished"| same["Return the<br/>original result"]
    prev -->|"still running"| wait["Report in progress;<br/>do not start again"]
    do --> done["Respond"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Idempotency in Payments — Best stories.excalidraw]]
> [[Idempotency in Payments — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. One-sentence definition, and why retries are certain (15 s).
2. Level one — the API: a client-generated key (20 s).
3. Level two — the state transition: applied once (15 s).
4. Level three — jobs and consumers: safe to re-run (15 s).
5. The three design questions I ask now (20 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

Idempotency means that the same request delivered twice has the effect of being delivered once. Payments need it because retries are certain: the mobile network drops, a gateway times out, a message is redelivered — and the sender cannot tell "it failed" from "it worked and I did not hear".

I have built it at three levels. At the API: on the Utkarsh fund-transfer path the client generates a transaction reference, and a second request with the same reference is refused before anything reaches the bank. At the state transition: a repeated confirm for a transfer that is already confirmed is refused. I had met the same problem earlier, on our risk engine, where I fixed a bug that let a change request be approved twice — an approval or a confirmation is a transition that happens once, not an action you can apply again. At the job level: on the NSDL integration the sync marks each record as internally synced, so re-running it does not repeat work that is already done.

The questions I ask now are: who generates the key — the client, so that it survives their retry; where is it enforced — in the database with a unique constraint, not in application memory; and what does the duplicate get back — ideally the original result rather than an error `<confirm what our API returns>`.

The other half is consumers. With at-least-once delivery a handler must tolerate seeing a message twice, so the safety has to be in the handler, not in a hope about the broker.

## Traps
> [!warning] What a weak answer sounds like
> "We check whether the request already exists before processing." Read-then-write is a race; two requests can both pass the check. Also weak: "Kafka gives exactly-once", or using a server-generated ID as the key — it changes on every retry.

## Follow-ups
1. "Reject the duplicate, or return the original response?" — returning the original is friendlier to a retrying client; rejecting is simpler; say which you built and which you would choose.
2. "How long do you keep the keys?" — at least as long as a client may retry; longer for audit; a retention period is a decision.
3. "Same key, different payload?" — refuse loudly; it is a client bug or an attack.
4. "How do you make a Kafka consumer idempotent?" — upsert by business key, a processed-message table, or a conditional state change.
5. "Is a GET idempotent? A PUT? A POST?" — the HTTP basics; POST is the one that needs a key.

## Related
### Themes
- [[Technical Trade-offs]] · [[Security & Compliance]]
### Other questions
- [[Money-Movement Correctness]]
- [[Partner Bank Downtime]]
- [[Testing Financial Flows]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Is the reference check a unique index or a lookup? Read the code before the interview.
- [ ] What does a duplicate request receive — an error code, or the earlier result?
- [ ] The real root cause of the double approval in the risk engine.
- [ ] Are my Kafka consumers idempotent? Pick one and be able to prove it.
