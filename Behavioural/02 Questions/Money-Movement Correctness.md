---
title: Money-Movement Correctness
type: question
category: Fintech
themes: ["Security & Compliance", "Technical Trade-offs"]
stories: ["[[Fund Transfers with Limits, OTP and Duplicate Prevention]]", "[[Configurable Risk Engine with Maker-Checker]]", "[[Bulk Transaction Sync with Rate Limiting]]"]
tags: [question, fintech, security-compliance, technical-trade-offs]
summary: "Start from what must never happen — a transfer twice, over the limit, to an unintended payee, or in an unexplained state — and map each to the code that prevents it on the Utkarsh fund-transfer path."
related: ["[[Idempotency in Payments]]", "[[Testing Financial Flows]]", "[[Partner Bank Downtime]]", "[[Security & Compliance]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Money-Movement Correctness

> [!abstract] What they are really asking
> "When your code moves money, what must never happen — and what did you build so that it cannot?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: describing features (NEFT, IMPS, OTP) instead of invariants. Begin with what must never happen, then show the code that enforces each.)

## What they are really assessing
Whether you think in invariants and failure modes rather than happy paths: enforcement on the server, a deliberate answer for retries and timeouts, an explicit unknown state, and humility about what you did not build. This is the question that separates fintech engineers from engineers who have worked at a fintech.

## Best stories
- [[Fund Transfers with Limits, OTP and Duplicate Prevention]] — the money path itself: duplicate prevention at two points, a daily cap, OTP, beneficiary cooldown.
- [[Configurable Risk Engine with Maker-Checker]] — where you first learnt that an approval is a state transition that happens once.
- [[Bulk Transaction Sync with Rate Limiting]] — correctness under load: a ledger sync that had to be bounded.

```mermaid
flowchart TD
    req["Transfer request with<br/>client transaction reference"] --> dup{"Reference<br/>seen before?"}
    dup -->|"yes"| r1["Refuse: duplicate"]
    dup -->|"no"| lim{"Within daily cap<br/>and bank rules?"}
    lim -->|"no"| r2["Refuse with a reason"]
    lim -->|"yes"| otp["Customer authorises<br/>with OTP"]
    otp --> conf{"Already<br/>confirmed?"}
    conf -->|"yes"| r3["Refuse the repeat"]
    conf -->|"no"| bank["Call the bank"]
    bank --> out{"Answer?"}
    out -->|"final status"| fin["Record success<br/>or failure"]
    out -->|"timeout"| unk["Treat as unknown,<br/>not as failed"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Money-Movement Correctness — Best stories.excalidraw]]
> [[Money-Movement Correctness — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. The invariants: four things that must never happen (15 s).
2. Never twice: the two duplicate checks, and why two (20 s).
3. Never over the limit: where the cap is enforced (15 s).
4. Never to an unintended payee: OTP, cooldown, soft delete (15 s).
5. Never unexplained: timeouts and the bank's callback (15 s).
6. What I would add today (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I start from what must never happen. On the fund-transfer path I built for the Utkarsh neobank — NEFT, IMPS and same-bank transfers — there were four things: a transfer must never happen twice, never exceed what the bank allows, never go to a payee the customer did not deliberately set up, and never end in a state nobody can explain.

Each one is a specific piece of code. Twice: the client sends a transaction reference with the request, and a duplicate reference is refused. Separately, a repeated confirm on a transfer that is already confirmed is refused — because a retry after a timeout is how duplicates really happen. Limits: the ₹5 lakh daily cap is enforced on the server, in the transaction service, together with the bank's own rules — narration clipped at 35 characters, same-bank transfers sent as internal transfers rather than NEFT or IMPS, IFSC validated against a bank database. Payees: a transfer is authorised with an OTP, a new beneficiary has a cooldown before it can be paid, and a deleted beneficiary is soft-deleted, so history stays intact but it cannot receive money. Unexplained states: there is a gateway-timeout handler and a callback API for the bank, and transaction history shows pending as its own status `<confirm what the handler does on a timeout>`.

What I would add today is an outbox between "authorised" and "sent to the bank", so that a crash between the two cannot strand a transfer.

## Traps
> [!warning] What a weak answer sounds like
> "We used transactions and it was well tested." No invariants, no duplicate story, no answer for a timeout. Also weak: client-side enforcement of a limit, or claiming exactly-once delivery — say at-least-once plus idempotent handling.

## Follow-ups
1. "Two identical requests arrive in the same millisecond. What happens?" — the check has to be enforced by the database (a unique constraint), not by a read-then-write in code. Know which yours is.
2. "The bank times out. Did the money move?" — you do not know; mark it unknown, do not retry blindly, let the callback or a status enquiry settle it.
3. "How is the daily total calculated?" — which statuses count towards it (pending must), and what happens at midnight.
4. "How do you know your records match the bank's?" — see [[Approaching Reconciliation]]; say honestly what existed.
5. "What happens if the service crashes after the bank call but before you record the result?" — the gap an outbox or a status enquiry closes.

## Related
### Themes
- [[Security & Compliance]] · [[Technical Trade-offs]]
### Other questions
- [[Idempotency in Payments]]
- [[Testing Financial Flows]]
- [[Partner Bank Downtime]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] How is the duplicate reference enforced — unique index, or lookup then insert? What does the caller get back?
- [ ] What exactly does the gateway-timeout handler return, and what state is the transfer left in?
- [ ] Which statuses count towards the daily cap? What is the cooldown period?
- [ ] Duplicate transfers in production (`<add metric>` — target zero).
