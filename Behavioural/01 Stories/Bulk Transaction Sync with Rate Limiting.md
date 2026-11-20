---
title: Bulk Transaction Sync with Rate Limiting
type: story
project: Ledger Service
period: "Jun 2025 – Aug 2025"
themes: [Technical Trade-offs, Reliability & Incidents]
verified: false
tags: [story, technical-trade-offs, reliability-incidents]
aliases: [Bulk sync story, BHAR-400 story, Ledger rollback story, CRN cap story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Ledger Service Java 8 to 17 Migration]]", "[[Kafka Consumer Rebalancing Incident]]", "[[A Mistake I Owned]]", "[[Technical Trade-offs]]", "[[Reliability & Incidents]]"]
summary: "Kunal's 'I shipped it unbounded and learnt' story: a bulk transaction-sync API on the ledger service that publishes one Kafka event per customer; the first release accepted unlimited entries and the work was rolled back (50 commits reverted) for stability, then re-shipped with a cap of 2,000 and finally 100 entries per request, a log line before every publish, ZSTD compression on the producer and a fresh consumer group for reprocessing."
created: 2026-11-19
updated: 2026-11-20
---

# Bulk Transaction Sync with Rate Limiting

> [!abstract] Headline result
> I built the ledger service's bulk transaction-sync path — an API that takes a list or file of customers and publishes a sync event per customer to Kafka — and after the first, unbounded version had to be rolled back for stability, I re-shipped it with a hard cap per request (2,000, then 100), traceable publishes and ZSTD-compressed production.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The feature I learnt the most from is one I had to roll back: a bulk endpoint with no upper bound. The fix was not clever — it was a cap, a log line and a smaller blast radius."

## Situation

The Bharat ledger service holds customers' transaction data and feeds statements. In mid-2025 (BHAR-400) the team needed a way to trigger a sync of transactions for many customers at once rather than one at a time (be ready to say who asked for it and why). The service already had an API module and a Kafka worker module, so the natural design was: accept the customers to sync, publish one event per customer (CRN) to a topic, and let the worker do the heavy work at its own pace. I had just finished migrating the same service to Java 17 and Spring Boot 3.

## Task

I owned the design and implementation: the sync API, the bulk variant with file input, the publishing path, its limits, and the release across UAT, beta and production — and, when it went wrong, the rollback and the second attempt.

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Chose asynchronous fan-out over a synchronous loop.** The API validates the request and publishes one Kafka event per CRN; the worker consumes and syncs. Rejected alternative: doing the sync inside the HTTP request — simple, but one large request would hold a connection for minutes and time out half-finished with no record of where it stopped.
2. **Built the bulk variant with file processing** (`bulk_sync`) and iterated on the file handling several times as real input shapes turned up.
3. **Shipped the first version without an upper bound on entries.** That was the mistake: one call could enqueue an arbitrary amount of work for the worker and everything downstream of it.
4. **Rolled back when stability suffered.** The change set was reverted — 50 commits — to restore the service first and diagnose second. I treated the revert as the fix and the redesign as separate work.
5. **Re-shipped with a cap**: at most 2,000 CRN entries per request, then tightened to 100 — small batches called repeatedly are safer than one large batch, and the caller can pace them. The cap is validation at the boundary — a rejected request with a clear message, not a silently truncated one.
6. **Made every publish traceable**: a log line before each publish event, so "was customer X's sync requested, and when" has an answer in the logs without replaying the topic.
7. **Reduced the weight on Kafka**: switched the producer's compression to ZSTD — the same standard I applied across the Bharat services — and used a temporary test API to validate publishing in UAT, then deleted it.
8. **Reprocessed safely**: changed the consumer group id for the reprocessing topic so the corrected consumer read the events it needed without disturbing the offsets of the normal flow.
9. **Right-sized under the same ticket**: reduced the ledger service's pod count to one, as a cost optimisation.

```mermaid
flowchart TD
    req["Ops request:<br/>sync N customers"] --> api["bulk_sync API"]
    api --> cap{"N within cap?<br/>(2,000, then 100)"}
    cap -->|"no"| rej["Reject with<br/>clear error"]
    cap -->|"yes"| log["Log each publish"]
    log --> pub["Publish one event<br/>per CRN, ZSTD"]
    pub --> topic[("Kafka topic")]
    topic --> worker["Ledger worker<br/>syncs at its own pace"]
    worker --> db[("MongoDB")]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Bulk Transaction Sync with Rate Limiting — Action.excalidraw]]
> [[Bulk Transaction Sync with Rate Limiting — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Delivered | Sync API and `bulk_sync` with file processing, publishing to Kafka (BHAR-400, Jun – Aug 2025) |
| Incident | 50 commits reverted for stability — recorded as a production incident |
| Fix | Per-request cap: unlimited → 2,000 → 100 CRN entries; log before each publish; ZSTD compression |
| Reprocessing | New consumer group id for the reprocessing topic |
| Cost | Ledger pod count reduced to 1 |
| What exactly degraded during the incident (lag, memory, downstream errors) | `<add metric>` |
| Time to detect and time to roll back | `<add metric>` |
| Largest request before the cap; typical request after | `<add metric>` |

## Reflection

I designed the happy path and forgot that an internal, operations-only endpoint is still an endpoint: whoever calls it will eventually send the largest input the system allows, and I had allowed everything. Every bulk API I write now starts with three numbers — the maximum batch size, the publish rate and what the consumer can absorb — before the handler exists. The rollback itself I would do the same way again: revert first, understand afterwards. What I would add is a dry-run mode that reports how many events a request *would* publish, and consumer-lag alerting on the topic so the system tells me, not a colleague.

## 30-second version

Operations needed to re-sync transactions for many customers at once on our ledger service. I built it as an API that publishes one Kafka event per customer for a worker to process. My first version had no upper bound; stability suffered and we reverted about fifty commits. I re-shipped it with a cap of 2,000 entries per request, then 100, a log line before every publish and compressed production — and added "what is the maximum input?" to how I design every bulk endpoint.

## 2-minute version

On the Bharat ledger service, operations needed to trigger transaction re-syncs for many customers at a time. I chose an asynchronous design: the API validates the request and publishes one event per customer to Kafka, and the worker module consumes them at its own pace — a synchronous loop would have tied up a request for minutes and failed halfway with no record. I added a bulk variant that takes a file. The mistake was in what I did not add: a limit. The first release accepted any number of entries, so a single call could enqueue far more work than the worker and its downstream calls could absorb. Stability suffered and we rolled back — roughly fifty commits reverted — because restoring the service came before understanding it. Then I rebuilt it with the limit as the first design decision. Requests over the cap are rejected with a clear error, not truncated; the cap started at 2,000 and I brought it down to 100, because small repeated batches are safer than one large one. I log before every publish so we can answer "was this customer's sync requested?" from logs. I switched the producer to ZSTD compression, validated publishing in UAT with a temporary endpoint that I then deleted, and used a new consumer group for the reprocessing topic so the corrected consumer did not disturb normal offsets. What changed in me: a bulk endpoint gets a maximum, a rate and a consumer budget before it gets a handler.

## Follow-up probes

- **"What actually went wrong?"** → Be exact about the symptom you saw (lag, memory, downstream rate limits) — confirm; do not improvise a root cause.
- **"Why 100 and not 1,000?"** → Derive it: worker throughput × acceptable drain time, downstream limits; say that 100 was chosen conservatively and how you would tune it with data.
- **"Why reject rather than chunk the request server-side?"** → Rejection keeps the contract honest and puts pacing in the caller's hands; server-side chunking is fine *with* a queue depth check — say which you would build next.
- **"Is the cap rate limiting?"** → It bounds batch size, not rate. A real rate limit would be a token bucket per caller or a paced publisher; say that plainly.
- **"What if the same customer is synced twice?"** → The sync must be idempotent per CRN; explain how the worker makes a repeat harmless — confirm.
- **"Why a new consumer group?"** → To read the reprocessing topic from the right position without moving the committed offsets of the live group.
- **"Whose decision was the rollback?"** → Say whose; own your part either way.
- **"How would you know today before users do?"** → Consumer lag on the topic, publish-rate and error-rate alerts, a dry-run count.

## Questions this story answers

- [[A Time You Failed]]
- [[A Technical Decision You Regret]]
- [[A Production Incident You Handled]]
- [[A Time You Made a Trade-off]]
- [[Taking Ownership of Something Broken]]
- [[A Time You Pushed Back]]
- [[A Time You Said No]]
- [[Deciding What Not to Build]]
- [[A Disagreement With Your Manager]]
- [[Approaching Reconciliation]]
- [[Handling On-Call and Incidents]]
- [[Money-Movement Correctness]]

## Evidence to confirm

- [ ] The order of events: unbounded release → incident → 50-commit revert → caps (the sources list them without a timeline)
- [ ] What degraded in the incident and what, if anything, customers saw
- [ ] Who called the rollback and how long it took
- [ ] Why the cap went from 2,000 to 100, and who asked for it
- [ ] Whether a request over the cap is rejected (as described here) or truncated
- [ ] Whether there has been any incident on this path since the re-release
- [ ] What the business need for the bulk re-sync was
- [ ] How the worker handles a repeated sync for the same CRN
- [ ] Whether the pod reduction to 1 applies to production or only lower environments
- [ ] That the unbounded request size was the cause of the rollback — the record shows both facts under one ticket, not the link between them
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Technical Trade-offs]], [[Reliability & Incidents]], [[Failure & Learning]]
- Stories: [[Ledger Service Java 8 to 17 Migration]], [[Kafka Consumer Rebalancing Incident]], [[A Mistake I Owned]], [[Pushing Back on Scope or Deadline]]
- Frameworks: [[STAR Method for SDE-2]], [[Red Flags to Avoid]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I explain the difference between a batch-size cap, a rate limit and back-pressure in three sentences?
- [ ] What would the dry-run mode return, and who would use it?
