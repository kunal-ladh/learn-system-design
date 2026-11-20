---
title: Testing Financial Flows
type: question
category: Fintech
themes: ["Reliability & Incidents", "Technical Trade-offs"]
stories: ["[[Fund Transfers with Limits, OTP and Duplicate Prevention]]", "[[Configurable Risk Engine with Maker-Checker]]", "[[NSDL Error Handling and Kafka Retry Hardening]]", "[[Ledger Service Java 8 to 17 Migration]]"]
tags: [question, fintech, reliability-incidents, technical-trade-offs]
summary: "Four rings from cheapest to most realistic — rules as tables, edges with mocked partner failures, the partner's UAT with retries and duplicates, a beta soak — plus the negative tests you insist on for money and the gap you admit."
related: ["[[How You Ensure Code Quality]]", "[[Money-Movement Correctness]]", "[[Working With a Banking Partner API]]", "[[Reliability & Incidents]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Testing Financial Flows

> [!abstract] What they are really asking
> "How do you get confidence in code that moves money when you cannot test against the real bank?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: describing only happy-path tests. For money, the valuable tests are the negative ones: twice, over the limit, timed out.)

## What they are really assessing
Whether your testing follows the risk: pure rules tested exhaustively and cheaply, partner failures simulated, real integration exercised with the awkward cases, and a production-like soak before risky releases. They also want the honest limits of what a test environment can prove.

## Best stories
- [[Fund Transfers with Limits, OTP and Duplicate Prevention]] — limits, duplicate references, repeat confirms and timeouts as the cases that matter.
- [[Configurable Risk Engine with Maker-Checker]] — ten validators with parameterised tests: a new case is a new row.
- [[NSDL Error Handling and Kafka Retry Hardening]] — testing a bank's error paths, and a test publish method removed before merging.
- [[Ledger Service Java 8 to 17 Migration]] — a beta environment with its own configuration as the last ring.

```mermaid
flowchart LR
    r1["Ring 1: rules as tables<br/>limits, validators, dates"] --> r2["Ring 2: edges<br/>partner failures mocked"]
    r2 --> r3["Ring 3: partner UAT<br/>retries, duplicates, late callbacks"]
    r3 --> r4["Ring 4: beta soak<br/>production-like config"]
    r4 --> prod["Production:<br/>alerts on what tests cannot see"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Testing Financial Flows — Best stories.excalidraw]]
> [[Testing Financial Flows — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. Four rings, cheapest first (5 s).
2. Rules as tables (15 s).
3. Edges: the partner's failures, mocked (15 s).
4. Partner UAT with the awkward cases (15 s).
5. Soak (10 s).
6. The tests I insist on, and where I have been weaker (20 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

For code that moves money I test in four rings, from cheapest to most realistic.

Ring one is rules as tables. Limits, validators and date arithmetic are pure functions, so they get parameterised tests. On our risk engine each of the ten validators has a table of cases, and I tested the EMI-date calculation on our lending service the same way `<confirm>`.

Ring two is the edges. On the Utkarsh services I set up Jest with mocks for every external API, so the bank's failures can be simulated — a timeout, a decline, a malformed body — and not only its successes.

Ring three is real integration in the partner's test environment, doing what production will do: retries, the same request submitted twice, a callback that arrives late. We mocked OTPs outside production so QA could run complete flows.

Ring four is a soak: a beta environment on production-like configuration before a risky release.

I also led a proof of concept of a record-and-replay tool that captures real API traffic and replays it as regression tests; we covered the transaction and balance APIs `<outcome>`.

Where I have been weaker: I have used temporary endpoints in UAT to trigger things like a Kafka publish, and deleted them before production. They work, but they are not regression tests.

For money paths, the tests I insist on are the negative ones — the same request twice, the limit exactly at and just over the boundary, and the timeout.

## Traps
> [!warning] What a weak answer sounds like
> "QA tests it in UAT." No account of failure injection, duplicates or boundaries. Also weak: quoting coverage, or claiming UAT proves production behaviour — a partner's test environment rarely behaves like its production one.

## Follow-ups
1. "How do you test a timeout from the bank?" — a mock or stub that delays; assert the transfer is left in an unknown state and a retry does not double-debit.
2. "How do you test idempotency?" — send the same request twice, concurrently if you can; assert one effect.
3. "What can UAT not tell you?" — production data shapes, real latency, the partner's real error behaviour; hence soak and alerts.
4. "Would you test in production?" — small real transactions by a controlled account, feature flags, and strong monitoring; never with customer money.
5. "How do you keep test data safe?" — synthetic or masked; no production PII in lower environments.

## Related
### Themes
- [[Reliability & Incidents]] · [[Technical Trade-offs]]
### Other questions
- [[How You Ensure Code Quality]]
- [[Money-Movement Correctness]]
- [[Working With a Banking Partner API]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] What came of the record-and-replay proof of concept?
- [ ] Which money-path tests exist today in the transaction service beyond the IFSC controller tests?
- [ ] One bug that a negative test would have caught — and one that a test did catch.
- [ ] How was the EMI-date calculation tested? Boundary cases: month ends, leap years.
