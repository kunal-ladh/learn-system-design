---
title: Partner Bank Downtime
type: question
category: Fintech
themes: ["Reliability & Incidents", "Customer & Business Impact"]
stories: ["[[Account Opening Form PDF Pipeline]]", "[[Fund Transfers with Limits, OTP and Duplicate Prevention]]", "[[NSDL Payments Bank Services and S2S Callbacks]]", "[[NSDL Error Handling and Kafka Retry Hardening]]"]
tags: [question, fintech, reliability-incidents, customer-business-impact]
summary: "Split by whether the customer is waiting: off the request path, queue it and keep a replayable copy; on the request path, treat a timeout as unknown and make retries safe — with what you built for each."
related: ["[[Working With a Banking Partner API]]", "[[Money-Movement Correctness]]", "[[Handling On-Call and Incidents]]", "[[Reliability & Incidents]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Partner Bank Downtime

> [!abstract] What they are really asking
> "The bank is slow or down — which it will be. What does your customer see, and is their money safe?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: answering with one tool ("we use retries" or "we use a circuit breaker"). Start with what the customer experiences and work back.)

## What they are really assessing
Whether you design for a dependency you do not control: isolation from the request path where possible, an honest unknown state where not, safe retries, bounded load on a struggling partner, and visibility. They want concrete mechanisms you have used, and what the customer sees.

## Best stories
- [[Account Opening Form PDF Pipeline]] — delivery to the bank moved off the request path, with a stored copy for replay.
- [[Fund Transfers with Limits, OTP and Duplicate Prevention]] — the customer is waiting: timeout handling and protection against a repeated confirm.
- [[NSDL Payments Bank Services and S2S Callbacks]] — a queue in front of processing, and scheduled sync that picks up what was missed.
- [[NSDL Error Handling and Kafka Retry Hardening]] — making the bank's failures visible instead of generic.

```mermaid
flowchart TD
    q{"Is the customer<br/>waiting on this call?"}
    q -->|"no"| async["Take the bank off the path:<br/>event, queue, worker"]
    async --> keep["Keep a replayable copy;<br/>scheduled sync catches up"]
    q -->|"yes"| sync["Call with a timeout"]
    sync --> t{"Answer in time?"}
    t -->|"yes"| done["Final status"]
    t -->|"no"| unk["Unknown, not failed:<br/>show pending"]
    unk --> safe["Retries are safe:<br/>duplicate checks"]
    unk --> settle["Callback or enquiry<br/>settles it"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Partner Bank Downtime — Best stories.excalidraw]]
> [[Partner Bank Downtime — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. The split: is the customer waiting? (10 s).
2. Not waiting: off the request path, replayable (25 s).
3. Waiting: timeout is unknown; retries are safe (25 s).
4. Around both: bounded retries, breakers, clear errors (15 s).
5. What I would add: visibility (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I separate two cases, because they need opposite designs: is the customer waiting on this call, or not?

When the customer is not waiting, I take the bank off the request path. On the Utkarsh platform, opening an account publishes an event; a separate worker generates the account-opening form, delivers it to the bank's SFTP server and writes a copy to S3. If the bank's server is unavailable, account opening still succeeds and the delivery can be replayed from the stored copy. On the payments-bank integration I used the same shape with a queue in front of the processing, and scheduled jobs that sync with the bank every fifteen minutes — so an update that was missed is picked up by the next run rather than lost.

When the customer is waiting — a fund transfer — the rule is that a timeout is not a failure. The transfer path had a gateway-timeout handler, a callback API for the bank to report final status, and protection against a repeated confirm, so a customer who retries during a slowdown cannot be debited twice `<confirm what the customer sees on a timeout>`.

Around both: retry only what is transient, with a limit, and do not retry what the bank has clearly refused. Our ledger service uses circuit breakers on external calls for the same reason — stop calling a dependency that is down `<confirm what you configured>`.

What I would add is visibility: an alert on the partner's error rate and on queue depth, and an honest status for the customer. "Pending with the bank" is honest. A spinner is not.

## Traps
> [!warning] What a weak answer sounds like
> "We retry three times." Retrying a non-idempotent money call is how double debits happen; retrying a partner that is down makes it worse. Also weak: no answer for what the customer sees, or treating a timeout as a failure and telling the customer to try again.

## Follow-ups
1. "The bank is down for two hours. What happens to transfers?" — new ones fail fast with a clear message or queue, depending on product; in-flight ones stay pending until settled.
2. "How do you avoid hammering the bank when it comes back?" — backoff with jitter, bounded concurrency, drain the queue gradually.
3. "When does a circuit breaker open and close?" — failure rate over a window; half-open probes; know your library's defaults.
4. "How do you know the bank is down before customers tell you?" — error-rate and latency alerts on the partner call; synthetic checks.
5. "What do you tell support?" — a status they can read, and what to say to customers.

## Related
### Themes
- [[Reliability & Incidents]] · [[Customer & Business Impact]]
### Other questions
- [[Working With a Banking Partner API]]
- [[Money-Movement Correctness]]
- [[Handling On-Call and Incidents]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] What does the customer actually see when the bank times out on a transfer?
- [ ] Did I configure the circuit breakers on the ledger service, and with what thresholds?
- [ ] Was the publisher retry on the NSDL service kept or reverted? (The record shows "kafka changes" reverted on 27 Feb 2026.)
- [ ] A real partner outage I lived through: duration, impact, what we did (`<add>`).
