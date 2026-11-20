---
title: Real-Time Events with Kafka MSK and SSE
type: story
project: Utkarsh Banking Platform
period: "Jun 2023 – Jul 2024"
themes: [Technical Trade-offs, Customer & Business Impact]
verified: false
tags: [story, technical-trade-offs, customer-business-impact]
aliases: [SSE story, real-time updates story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Five Microservices for the Utkarsh Neobank]]", "[[Fund Transfers with Limits, OTP and Duplicate Prevention]]", "[[Technical Trade-offs]]", "[[Customer & Business Impact]]"]
summary: "Kunal built the real-time update path for the Utkarsh app: the transaction service publishes fund-transfer and beneficiary events through a Kafka MSK producer, and a Server-Sent Events service in the customer service — event constants, event methods and a generic payload builder — streams status updates to the mobile client."
created: 2026-11-04
updated: 2026-11-20
---

# Real-Time Events with Kafka MSK and SSE

> [!abstract] Headline result
> I built the real-time update path for the Utkarsh app — the transaction service publishes fund-transfer and beneficiary events to Kafka MSK, and an SSE service with a generic payload builder streams status updates to the mobile client — so the app can show a change when it happens.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The app needed to show a transfer's status as it changed. I built that on Server-Sent Events fed from Kafka — and I can explain why that is the right size of solution for one-way, low-frequency updates."

## Situation

On the Utkarsh platform several things finish after the customer has acted: a fund transfer's final status arrives through a callback, a beneficiary passes through OTP verification and a cooldown, and onboarding moves through video KYC and account opening. The mobile app needed real-time updates for transactions and beneficiaries. The platform used Kafka — Confluent at first, AWS MSK later — for events. `<Confirm how the app learnt of status changes before this: polling, or a manual refresh?>`

## Task

I built the SSE service in the customer service — event constants, event methods, a generic payload builder — and, in the transaction service, the MSK producer, topic configuration and the publishing of fund-transfer and beneficiary events, plus the app's "X2" events. `<Add who consumed the stream on the app side and who ran the Kafka clusters.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Built the SSE service with a generic payload builder.** Event constants and event methods give every event one shape, and the builder means a new event type needs a constant and a mapping rather than a new endpoint.
2. **Streamed customer-status updates** in real time from the customer service.
3. **Set up the MSK producer in the transaction service**, with topic management and configuration, and published SSE events for fund transfers and beneficiaries, and X2 events for the app.
4. **Fixed environment-specific Kafka broker configuration** that failed in staging `<confirm the detail>`.

Why Server-Sent Events fits this problem — general reasoning to make your own: the traffic is one-directional (server to client) and low-frequency; SSE is plain HTTP with reconnection built into the protocol; WebSockets add a bidirectional, stateful channel that this use does not need; and polling harder puts load on services that call a bank. The safe design keeps the database as the source of truth and treats the stream as a hint — the client can always fetch the current status. `<Confirm: was SSE your choice or a given? Did the app re-fetch on reconnect?>`

```mermaid
flowchart LR
    cb["Bank callback:<br/>final transfer status"] --> ts["Transaction service"]
    ts -->|"publish event"| msk[("Kafka MSK topic")]
    msk --> sse["SSE service:<br/>constants, event methods,<br/>generic payload builder"]
    cs["Customer service:<br/>customer status changes"] --> sse
    sse -->|"event stream"| app["Mobile app screen"]
    app -->|"can always fetch<br/>current status"| ts
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Real-Time Events with Kafka MSK and SSE — Action.excalidraw]]
> [[Real-Time Events with Kafka MSK and SSE — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Delivered | SSE service with constants, event methods and generic payload builder; MSK producer; events for FT, beneficiary, customer status, X2 events |
| Customer effect | Real-time updates delivered to the app, improving the experience around transfer completion |
| Design property (to confirm) | Database remains the source of truth; the stream is a hint and the client can re-fetch |
| Polling reduction / request volume change | `<add metric>` |
| Median time from bank callback to app update | `<add metric>` |

## Reflection

> [!todo] Fill in from memory
> What went wrong after launch — dropped connections, stale screens, events that did not arrive? Was the reconnect behaviour agreed with the app team before or after release? How do connections spread across pods?

What I would say in general terms: the generic payload builder is the abstraction worth keeping, because it keeps the SSE service out of every later feature's diff; and "best-effort stream plus re-fetch" is only true if the client really does re-fetch, so that contract belongs in the design, not in a bug report.

## 30-second version

The Utkarsh app needed real-time status for transfers and beneficiaries. I built the path: the transaction service publishes events to Kafka MSK, and an SSE service with a generic payload builder streams updates to the app. SSE suits it because the traffic is one-way and low-frequency, and the database stays the source of truth, so a dropped stream cannot show a wrong status `<confirm the client behaviour>`.

## 2-minute version

On the Utkarsh neobank, a transfer's final status arrives from the bank after the customer has confirmed it, and the mobile app needed to show that — and beneficiary and onboarding status — in real time.

I built both ends of the path. In the transaction service I set up the Kafka MSK producer and its topics and published events when a fund transfer or a beneficiary changed state. In the customer service I built the SSE service: event constants, event methods and a generic payload builder, so that adding an event type is a constant and a mapping, not a new endpoint.

The transport is Server-Sent Events `<say whether you chose it>`. It fits because the traffic is one-directional and low-frequency; it is plain HTTP with reconnection built in; WebSockets would have added a two-way, stateful channel we did not need; and faster polling would have loaded services that call the bank. What you give up is the two-way channel and guaranteed delivery, which is why the database remains the source of truth and the stream is a hint.

`<Result: what the customer saw, and a number if you have one — polling removed, time from callback to screen.>` What I would do next time is agree the reconnect behaviour with the app team in the design.

## Follow-up probes

- **"Why not WebSockets?"** → One-directional, low frequency, simpler infra and reconnection; say when you would choose WebSockets (chat, bidirectional).
- **"How do you scale SSE across pods?"** → Each pod consumes the topic and pushes to its connected clients; say how a client finds its events (consumer group vs broadcast) — be ready: `<add metric>` for connections per pod.
- **"What if the event is lost?"** → DB is truth; client re-fetches on reconnect; stream is a hint.
- **"Ordering guarantees?"** → Per-key ordering in Kafka by customer/transfer id; the app shows the latest status.
- **"What was your role versus the team's?"** → I built the producer, the topics and the SSE service; say who consumed it on the app side and who ran the clusters.
- **"Any production issue?"** → Broker config differences across environments; say how you detected it.
- **"Would you use it for a notification system?"** → Yes for in-app live state; no for guaranteed delivery — that is push notifications or SMS.

## Questions this story answers

- [[A Time You Made a Trade-off]]
- [[Simplifying Something Complex]]
- [[Working With Another Team]]
- [[A Technical Decision You Regret]]

## Evidence to confirm

- [ ] Which services published which events (transaction: FT + beneficiary; customer: status) and the X2 event list
- [ ] Whether the app really re-fetched on reconnect in the first release
- [ ] How SSE connections were distributed across pods and whether a consumer group or broadcast was used
- [ ] Reduction in polling traffic or request volume after launch
- [ ] Latency from bank callback to app update
- [ ] Whether SSE was my choice, and what the app did before (polling or manual refresh)
- [ ] The staging broker-configuration problem: what failed and how it was found
- [ ] Who I worked with on the app side (role)
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Technical Trade-offs]], [[Customer & Business Impact]]
- Stories: [[Fund Transfers with Limits, OTP and Duplicate Prevention]], [[Five Microservices for the Utkarsh Neobank]], [[Greenfield Lending Offers Service]] (SSE reused for consent capture), [[Kafka Consumer Rebalancing Incident]]
- Frameworks: [[Follow-up Probes and How to Handle Them]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I answer the multi-pod SSE fan-out question with a diagram in under a minute?
- [ ] What would I measure to prove this improved the customer experience?
