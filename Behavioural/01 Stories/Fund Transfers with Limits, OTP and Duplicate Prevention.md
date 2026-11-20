---
title: Fund Transfers with Limits, OTP and Duplicate Prevention
type: story
project: Utkarsh Banking Platform
period: "Jun 2023 – Jul 2024"
themes: [Security & Compliance, Technical Trade-offs, Customer & Business Impact]
verified: false
tags: [story, security-compliance, technical-trade-offs, customer-business-impact]
aliases: [Fund transfer story, NEFT IMPS story, 5 lakh limit story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Five Microservices for the Utkarsh Neobank]]", "[[Real-Time Events with Kafka MSK and SSE]]", "[[Security & Compliance]]", "[[Technical Trade-offs]]"]
summary: "Kunal built the Utkarsh fund-transfer system — NEFT/IMPS/IFT initiate → OTP authorise → bank callback — with a ₹5 lakh daily cap, duplicate clientTxnRefId and duplicate-confirm prevention, beneficiary cooldown and soft delete, narration clipping and gateway-timeout handling; it is his cleanest money-movement correctness story."
created: 2026-11-04
updated: 2026-11-20
---

# Fund Transfers with Limits, OTP and Duplicate Prevention

> [!abstract] Headline result
> I built the money-movement path for the Utkarsh neobank — NEFT, IMPS and internal transfers with OTP authorisation, a ₹5 lakh daily cap, duplicate-request prevention at two points, a cooldown for new beneficiaries and the bank's rules as explicit validations — across a BFF and a separate transaction service.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The code I treated most carefully was fund transfers: initiate, OTP, authorise, bank callback — where the interesting work is everything that stops money moving twice or moving when it should not."

## Situation

The Utkarsh neobank needed customers to move money out of their accounts: NEFT and IMPS to other banks, and internal transfers (IFT) between Utkarsh accounts. The rules encoded in the service include a ₹5 lakh daily limit, narration clipped at 35 characters, no NEFT or IMPS between two Utkarsh accounts, and an alphanumeric check on account numbers `<confirm which were the bank's rules and which were product decisions>`. The product also needed beneficiary management with OTP on add, a cooldown for new payees, and SMS notifications. The flow spans the mobile app, `sa-utkarsh-x2-bff`, `sa-utkarsh-transaction-service`, the bank connector, and a callback with the transfer's final status. A defect here is a customer's money in the wrong place.

## Task

I was the primary developer of the transfer and beneficiary APIs in both the BFF and the transaction service: the daily-limit logic, duplicate prevention, the standardised error messages, the SMS and OTP integration, and the transaction-history and statement endpoints. `<Add who owned the bank connector, who set the limits and the error wording, and who ran the bank's test scenarios.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Built the flow as initiate, authorise, callback.** The BFF exposes initiate-with-OTP, authorise and a transaction-callback API. The client supplies a transaction reference (`clientTxnRefId`), and a duplicate reference is refused `<confirm where the check runs and what the caller gets back>`.
2. **Stopped the second kind of duplicate separately**: a repeated confirm on a transfer that is already confirmed is refused. A retry after a timeout is the realistic way a transfer is submitted twice, which is why there is also a gateway-timeout handler `<confirm what it returns and what state the transfer is left in>`.
3. **Enforced the ₹5 lakh daily cap on the server.** In the record the limit logic appears in both the BFF and the transaction service — know which one is authoritative, and how the day's total is computed.
4. **Encoded the rules as explicit validations**: narration clipped beyond 35 characters, branch code extracted from the beneficiary's account number, NEFT and IMPS between two Utkarsh accounts refused in favour of an internal transfer, IFSC validated against a bank database through a validation pipe, credit and debit flags handled explicitly.
5. **Made beneficiaries safe to add and remove**: OTP verification on add, a cooldown before a new beneficiary can be paid, and soft delete (`isDeleted`) with a restriction on transfers to a deleted beneficiary, so history survives but the payee cannot be paid.
6. **Standardised error messages to an error sheet** and fixed the error-response bugs that turned up.
7. **Gave customers visibility**: transaction history with status filters (success, failed, pending), ATM, POS and e-commerce types, date-range validation, SMS for transfers and payee addition, and SSE events for transfer and beneficiary status (see [[Real-Time Events with Kafka MSK and SSE]]).
8. **Tests and gates**: test cases for the IFSC controller, and a Sonar quality gate in the pipeline.

```mermaid
sequenceDiagram
    participant App as Mobile app
    participant BFF as x2-bff
    participant TS as Transaction service
    participant Bank as Bank connector
    App->>BFF: initiate transfer with clientTxnRefId
    BFF->>TS: validate, check daily cap, refuse duplicate reference
    TS-->>App: OTP sent
    App->>BFF: authorise with OTP
    BFF->>TS: verify OTP, refuse repeated confirm
    TS->>Bank: NEFT, IMPS or IFT request
    Bank-->>TS: callback with final status
    TS-->>App: status by SSE and SMS
```

## Result

| What | Evidence from the sources |
|---|---|
| Delivered | NEFT/IMPS/IFT with OTP, ₹5L daily cap, duplicate ref + duplicate confirm prevention, cooldown, soft delete, IFSC validation, history, statements |
| Safety | Two independent idempotency checks; limit computed server-side; bank rules encoded as validators |
| Customer experience | Standardised error messages, SMS on transfer and payee add, real-time status |
| Transfers per day / success rate | `<add metric>` |
| Duplicate transfers in production | `<add metric>` (target: zero) |
| Reconciliation breaks attributable to the service | `<add metric>` |

## Reflection

> [!todo] Fill in from memory
> Was there ever a duplicate transfer, or one stuck in pending? What happens when the callback never arrives? Where did the limit logic end up, and how did it come to be in two services?

In general terms: what holds this design together is that the reference comes from the client, so it survives the client's retry, and that a repeated confirm is refused. What I would add today is an outbox between "authorised" and "sent to the bank", so that a crash between the two cannot strand a transfer — and one home for each rule, because a limit that exists in two services is a future inconsistency.

## 30-second version

I built the fund-transfer path for the Utkarsh neobank: initiate, OTP, authorise, bank callback. The safety work was a client-supplied reference that is refused if it repeats, a second check against a repeated confirm, a ₹5 lakh daily cap enforced on the server, a cooldown and soft delete for beneficiaries, and the bank's rules — narration length, same-bank restrictions — as explicit validations.

## 2-minute version

Moving money was the highest-risk feature on the Utkarsh platform, and I was the primary developer for it across the BFF and the transaction service.

A transfer is three steps: initiate, authorise with an OTP, and a callback that carries the final status. The client sends a transaction reference with the request, and a duplicate reference is refused. Separately, a repeated confirm on a transfer that is already confirmed is refused, because a retry after a timeout is how duplicates really happen; there is also a gateway-timeout handler for that case `<say what it does>`.

The ₹5 lakh daily limit is enforced on the server. The other rules are explicit validations: narration clipped at 35 characters, the branch code taken from the account number, NEFT and IMPS between two Utkarsh accounts refused in favour of an internal transfer, IFSC checked against a bank database.

Beneficiaries need an OTP to add, have a cooldown before they can be paid, and are soft-deleted so that history survives. Error messages follow a standard sheet. Customers see history with success, failed and pending as separate statuses, get an SMS, and get a real-time update in the app.

`<Result: volume, success rate, and whether a duplicate ever got through.>` What I would add now is an outbox around the call to the bank, so that a crash between authorisation and sending cannot leave a transfer in limbo.

## Follow-up probes

- **"What if the bank never calls back?"** → Pending state; reconciliation against bank status; say the timeout and who reconciles — `<add metric>` for the window.
- **"Where exactly is idempotency enforced and what is the key?"** → `clientTxnRefId` uniqueness on initiate; authorised-state check on confirm; both in the transaction service.
- **"How is the day's total computed?"** → Know which statuses count — pending has to, or two concurrent initiates can both pass — and how concurrent requests are serialised. Read the code first.
- **"What could still go wrong?"** → Crash between authorise and bank call; your answer is the outbox you would add.
- **"How did you test money movement?"** → The record shows Jest with mocks for external APIs and test cases for the IFSC controller; say what else existed, and what did not.
- **"Why soft delete?"** → History and statements must still reference the payee; a deleted payee must not be payable.
- **"What was your role versus the connector's owners?"** → I built the transfer logic in the BFF and the transaction service; say exactly who owned the bank connector.

## Questions this story answers

- [[Money-Movement Correctness]]
- [[Idempotency in Payments]]
- [[Testing Financial Flows]]
- [[Approaching Reconciliation]]
- [[Partner Bank Downtime]]
- [[A Time You Made a Trade-off]]
- [[A Time You Disagreed With a Product Decision]]
- [[Why Fintech]]
- [[Why This Company]]

## Evidence to confirm

- [ ] ₹5 lakh daily cap, 35-character narration, same-bank restriction — bank rules or product rules?
- [ ] That both duplicate checks (ref on initiate, confirm on authorised) were in the transaction service
- [ ] The gateway-timeout behaviour and the callback timeout / reconciliation window
- [ ] Beneficiary cooldown duration
- [ ] Transfers per day, success rate, and any duplicate-transfer incidents
- [ ] Whether the daily cap really lived in the BFF for a time (sources list "Daily FT limit logic" in both)
- [ ] Where the duplicate-reference check runs, and what a duplicate request receives
- [ ] Which service is authoritative for the daily cap, and how the total is computed
- [ ] Who owned the connector, the limits and the error sheet
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Security & Compliance]], [[Technical Trade-offs]], [[Customer & Business Impact]]
- Stories: [[Five Microservices for the Utkarsh Neobank]], [[Real-Time Events with Kafka MSK and SSE]], [[Bulk Transaction Sync with Rate Limiting]]
- Frameworks: [[STAR Method for SDE-2]], [[Red Flags to Avoid]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I explain the difference between the two duplicate checks without notes, with the failure each prevents?
- [ ] What is my one-line answer on "exactly-once" when the bank's callback itself can be duplicated?
