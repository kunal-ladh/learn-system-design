---
title: A Time You Made a Trade-off
type: question
category: Generic
themes: ["Technical Trade-offs", "Customer & Business Impact"]
stories: ["[[Real-Time Events with Kafka MSK and SSE]]", "[[Lambda to Kubernetes Consolidation]]", "[[Ledger Service Java 8 to 17 Migration]]", "[[Bulk Transaction Sync with Rate Limiting]]"]
tags: [question, generic, technical-trade-offs, customer-business-impact]
summary: "Two real options, what each cost, the one you chose, what you gave up and the signal that would have told you it was wrong — told on Server-Sent Events versus WebSockets for the Utkarsh app."
related: ["[[A Technical Decision You Regret]]", "[[Deciding What Not to Build]]", "[[Regulated-Environment Trade-offs]]", "[[Technical Trade-offs]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# A Time You Made a Trade-off

> [!abstract] What they are really asking
> "Can you hold two options in your head, say what each costs, choose, and know how you would find out you were wrong?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a trade-off with no cost. If the option you chose was better in every way, it was not a trade-off.)

## What they are really assessing
Decision quality, not the decision. They listen for: the constraint that made it a real choice, an alternative you took seriously, what you gave up in plain words, and a tripwire — the observation that would have made you revisit it. Naming the cost unprompted is the SDE-2 signal.

## Best stories
- [[Real-Time Events with Kafka MSK and SSE]] — simplicity against capability: one-way push over plain HTTP instead of a bidirectional socket.
- [[Lambda to Kubernetes Consolidation]] — operational fit against not running servers: what stays on Lambda and what moves to pods.
- [[Ledger Service Java 8 to 17 Migration]] — one large release with a beta soak against two staged production releases.
- [[Bulk Transaction Sync with Rate Limiting]] — caller convenience against system safety: a hard cap of 100 entries per request.
- Also usable: [[Fund Transfers with Limits, OTP and Duplicate Prevention]], [[Account Opening Form PDF Pipeline]], [[Dual-Auth System for Inventory Manager]], [[Five Microservices for the Utkarsh Neobank]].

```mermaid
flowchart TD
    q{"Which tension does<br/>the interviewer care about?"} -->|"simple vs capable"| a["SSE instead of<br/>WebSockets"]
    q -->|"serverless vs containers"| b["Lambda kept only for<br/>callbacks and queues"]
    q -->|"one release vs staged"| c["Java 8 to 17 in one branch<br/>with a beta soak"]
    q -->|"convenience vs safety"| d["Bulk sync capped<br/>at 100 per request"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[A Time You Made a Trade-off — Best stories.excalidraw]]
> [[A Time You Made a Trade-off — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. The need and the constraint that made it a real choice (15 s).
2. Option A and option B, one cost each (20 s).
3. What I chose and the reason that decided it (15 s).
4. What I gave up, said plainly (10 s).
5. How it turned out, and the tripwire for revisiting (20 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

On the Utkarsh neobank app, customers needed to see the status of a transfer as it changed — the final status arrives from the bank after the customer has confirmed `<say what the app did before: polling, or a manual refresh>`.

There were two real options for push: WebSockets or Server-Sent Events. WebSockets give a bidirectional, stateful channel. SSE is one-way, plain HTTP, with reconnection built into the protocol. Our traffic was one-directional and low-frequency — the server tells the app that a transfer, a beneficiary or a customer status changed — so I built the service on SSE, fed by events the transaction service publishes to Kafka, with a generic payload builder so a new event type needs a constant and a mapper rather than a new endpoint.

What I gave up was the bidirectional channel, and I chose not to make the stream the source of truth: delivery is best-effort, the database holds the real status, and the app re-fetches when it reconnects. The cost of that choice is that it is only correct if the client really does re-fetch — so that contract with the app team belongs in the design `<confirm what the app actually did>`.

The tripwire would have been a need for client-to-server messages on the same channel, or stale screens after reconnects `<add metric>`.

## Traps
> [!warning] What a weak answer sounds like
> "We evaluated the options and picked the best one." No cost, no alternative you took seriously, no way of knowing whether it worked. Also weak: a trade-off someone else made that you merely implemented — say "the team chose" if that is the truth, and then explain why you agree.

## Follow-ups
1. "What exactly did you give up?" — name it in one clause: a bidirectional channel; guaranteed delivery.
2. "How would you have known it was the wrong call?" — the signal you would watch: stale screens, reconnect bugs, a new requirement for client-to-server messages.
3. "Would you choose the same at ten times the scale?" — open connections per pod, fan-out from Kafka, when a managed push channel becomes cheaper.
4. "Who disagreed?" — exact; if nobody did, say which alternative you nearly chose and why.

## Fintech angle
For a payments interviewer, put the safety property first: the push channel is a hint, never the record. No customer should see "success" from a stream that the ledger does not agree with.

## Related
### Themes
- [[Technical Trade-offs]] · [[Customer & Business Impact]]
### Other questions
- [[A Technical Decision You Regret]]
- [[Deciding What Not to Build]]
- [[Regulated-Environment Trade-offs]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Was SSE my choice or a given? If given, say "the team chose" and explain why I agree.
- [ ] A number for the customer effect: polling requests removed, or time from bank callback to app update (`<add metric>`).
- [ ] Which of the four trade-offs can I defend for five minutes of follow-ups?
