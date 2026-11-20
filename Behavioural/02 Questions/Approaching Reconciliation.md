---
title: Approaching Reconciliation
type: question
category: Fintech
themes: ["Reliability & Incidents", "Security & Compliance"]
stories: ["[[NSDL Payments Bank Services and S2S Callbacks]]", "[[Fund Transfers with Limits, OTP and Duplicate Prevention]]", "[[Bulk Transaction Sync with Rate Limiting]]", "[[Account Opening Form PDF Pipeline]]"]
tags: [question, fintech, reliability-incidents, security-compliance]
summary: "Say plainly that you have not built a settlement reconciliation system, show the reconciliation-shaped things you have built — scheduled sync with the bank, an idempotent sync API, callback-settled transfers — then lay out how you would design the real one."
related: ["[[Money-Movement Correctness]]", "[[Idempotency in Payments]]", "[[Designing for Auditability]]", "[[Reliability & Incidents]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Approaching Reconciliation

> [!abstract] What they are really asking
> "Two systems each think they know the truth about some money. How do you find out where they disagree, and what do you do about it?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: bluffing. If you have not run financial reconciliation, say so in the first sentence and then show you understand it; a bluff here is found in two follow-ups.)

## What they are really assessing
Whether you understand that distributed money systems drift and that correctness is restored by a routine process, not by hoping the happy path holds. They listen for: two independent sources, a matching key, named categories of break, ageing, idempotent re-runs and ownership of exceptions — and for honesty about your actual experience.

## Best stories
- [[NSDL Payments Bank Services and S2S Callbacks]] — scheduled jobs that sync customer records with the bank, and a sync API with an "internally synced" flag.
- [[Fund Transfers with Limits, OTP and Duplicate Prevention]] — one transaction at a time: a pending state settled by the bank's callback.
- [[Bulk Transaction Sync with Rate Limiting]] — re-syncing ledger data per customer, with a bounded batch size.
- [[Account Opening Form PDF Pipeline]] — a stored copy that lets a disputed delivery be replayed.

> [!note] What your record shows
> Synchronisation and status-settlement work, not ledger-to-bank financial reconciliation. That is a respectable base; present it as exactly that.

```mermaid
flowchart TD
    ours["Our records<br/>for the period"] --> m{"Match on a<br/>shared reference"}
    theirs["Bank file, statement<br/>or status enquiry"] --> m
    m -->|"same on both"| ok["Matched:<br/>mark reconciled"]
    m -->|"only ours"| a["Missing at bank:<br/>enquire, then reverse or retry"]
    m -->|"only theirs"| b["Missing with us:<br/>create or investigate"]
    m -->|"differs"| c["Amount or status mismatch:<br/>exception queue with an owner"]
    a --> age["Track every break<br/>by age"]
    b --> age
    c --> age
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Approaching Reconciliation — Best stories.excalidraw]]
> [[Approaching Reconciliation — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. What I have and have not built (10 s).
2. Reconciliation-shaped work: scheduled sync and an idempotent sync API (25 s).
3. One transaction: pending until the bank's callback (10 s).
4. How I would design money reconciliation: sources, key, buckets, ageing (30 s).
5. The mistake to avoid (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I should say first that I have not built a settlement reconciliation system. What I have built is the same idea applied to customer and status data, so I will describe that and then how I would approach the money version.

For our payments-bank integration I built a scheduled Lambda with three jobs: one marks customers for sync weekly, one syncs customers with the bank every fifteen minutes, and one syncs a daily Aadhaar-seeding report. Later I built an internal sync API over a date range, with an "internally synced" flag on each record and indexes on creation date plus that flag — so a run can find what is still outstanding, and running it again does not repeat finished work `<confirm that this is how the flag is used>`. On fund transfers, the bank reports the final status through a callback and our history shows pending as its own state; that is reconciliation at the level of a single transaction.

For money, I would design it like this. Two independent records — ours, and the bank's statement or settlement file — matched on a shared reference. Every item lands in one of four buckets: matched; missing at the bank; missing with us; or amount or status mismatch. The first is automatic. The other three go to a queue with an owner. The job is idempotent and can be re-run for any date. And the number I would watch is unreconciled items by age, because an old break is the one that becomes a loss.

The mistake to avoid is reconciling our data against a copy of our own data. The two sides have to come from different sources.

## Traps
> [!warning] What a weak answer sounds like
> Claiming a reconciliation system you did not build, or "our data was always consistent". Also weak: describing only the matching and nothing about what happens to breaks — the exception process is the system.

## Follow-ups
1. "A transfer is debited by us but the bank has no record. What now?" — status enquiry first; if confirmed absent, reverse; never re-send without an idempotency key.
2. "How often would you reconcile?" — continuously per transaction via callbacks, and at least daily against the bank's file; the cut-off time matters.
3. "Who fixes the breaks?" — an operations queue with ageing and escalation; engineers fix the classes of break, not the individual ones.
4. "How do you reconcile across a day boundary or a time zone?" — your own bug applies: a job that ran at 8 am UTC instead of 8 am IST.
5. "What does your sync job do when the bank is down?" — the next scheduled run picks it up, because outstanding records are still flagged.

## Related
### Themes
- [[Reliability & Incidents]] · [[Security & Compliance]]
### Other questions
- [[Money-Movement Correctness]]
- [[Idempotency in Payments]]
- [[Designing for Auditability]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] What exactly do mark-for-sync and sync-with-bank do, in one sentence each?
- [ ] Was there any financial reconciliation at Niyo that I touched or depended on? Who owned it?
- [ ] How are pending transfers that never receive a callback resolved?
- [ ] Records reconciled per run and typical lag (`<add metric>`).
