---
title: SQS Standard vs FIFO
type: concept
category: SQS
tags: [concept, sqs]
aliases: [FIFO queue, MessageGroupId, MessageDeduplicationId, High throughput FIFO]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "Standard queues trade ordering and single delivery for nearly unlimited throughput; FIFO queues give strict order per MessageGroupId and exactly-once processing inside a 5-minute deduplication window at 300 TPS per API action (3,000 with batching), or tens of thousands of TPS in high-throughput mode where ordering and dedup are scoped per message group — so the real decision is 'do I have a key whose events must stay in order?'."
related: ["[[SQS Fundamentals]]", "[[Visibility Timeout, DLQ & Redrive]]", "[[SQS with Spring Cloud AWS]]", "[[Topics, Partitions & Replication]]", "[[Messaging Reliability Patterns]]"]
created: 2026-11-04
updated: 2026-11-04
---

# SQS Standard vs FIFO

> [!abstract] In one sentence
> A standard queue is a bag: many servers, at-least-once, best-effort order, any throughput; a FIFO queue (`.fifo` suffix) is a set of ordered lanes keyed by `MessageGroupId`, where a message is delivered once per 5-minute `MessageDeduplicationId` window and the next message in a lane waits until the previous one is deleted or its visibility timeout expires — which is exactly a Kafka partition's ordering model with a per-key lock added.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A FIFO queue has one message group `account-7` with messages A, B, C. A consumer receives A and crashes without deleting it. Can another consumer receive B right now? And when A is redelivered after the timeout, does the queue still guarantee A before B?

## Definition

| | Standard | FIFO |
|---|---|---|
| Name | any | must end in `.fifo` |
| Ordering | best effort | strict within a `MessageGroupId`; groups are independent |
| Delivery | at-least-once | exactly-once *processing* within the 5-minute dedup window (duplicates removed on send) |
| Throughput | nearly unlimited | 300 TPS per API action (`SendMessage`, `ReceiveMessage`, `DeleteMessage`); 3,000 msg/s with 10-message batches; high-throughput mode up to 70,000 TPS in us-east-1/us-west-2/eu-west-1 (lower elsewhere), 700,000 msg/s batched |
| Required send fields | body | body + `MessageGroupId`; `MessageDeduplicationId` unless `ContentBasedDeduplication` is on |
| Dedup | none | by `MessageDeduplicationId` or SHA-256 of the body, 5 minutes |
| In-flight limit | ~120,000 | depends on active message groups (one in-flight batch per group) |
| Consumers of one group | any number | effectively one at a time per group |
| Fair queues (2025) | yes, via message group ID | n/a (groups already isolate) |

**High-throughput mode** sets `DeduplicationScope=messageGroup` and `FifoThroughputLimit=perMessageGroupId`: dedup and the throughput quota are applied per message group, so a queue with many groups scales out; a queue with one hot group does not.

## Problem solved

Order matters when events for one entity are state transitions: `created → funded → closed` for an account must be applied in that order or the consumer needs its own reordering buffer. Duplicates matter when the operation is not idempotent and you cannot make it so. FIFO solves both inside SQS at a throughput cost; standard queues solve neither and ask you to solve them in the consumer ([[Messaging Reliability Patterns]]). The message group is the same idea as a Kafka partition key ([[Topics, Partitions & Replication]]): ordering per key, parallelism across keys — but FIFO adds a per-group lock so that *processing* order, not only delivery order, is preserved.

## How it works

```mermaid
flowchart TD
    s["SendMessage<br/>group=acct-7, dedupId=evt-991"] --> d{"dedupId seen<br/>in last 5 min?"}
    d -->|"yes"| drop["accepted, not enqueued<br/>(same MessageId returned)"]
    d -->|"no"| lane["append to lane acct-7"]
    lane --> r["ReceiveMessage"]
    r --> lock{"lane acct-7 has a<br/>message in flight?"}
    lock -->|"yes"| skip["skip lane, serve other lanes"]
    lock -->|"no"| give["deliver head of lane<br/>(whole batch from one or more lanes)"]
    give --> del{"deleted before<br/>visibility timeout?"}
    del -->|"yes"| next["lane advances"]
    del -->|"no"| back["head visible again,<br/>same order kept"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[SQS Standard vs FIFO — How it works.excalidraw]]
> [[SQS Standard vs FIFO — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Lanes.** Each `MessageGroupId` is an independent ordered sequence. `ReceiveMessage` returns messages from as many groups as needed to fill the batch, but never two messages from one group while any of its messages is in flight. That is the per-group lock: group throughput is bounded by one consumer's latency, queue throughput by the number of active groups.
2. **Receive-side batching.** A FIFO receive returns up to 10 messages; all messages from the same group in that batch must be processed in order and, if one fails, the ones after it in the group must be returned too (or the order is broken). `ReceiveRequestAttemptId` lets a client retry a `ReceiveMessage` call and get the same messages back within 5 minutes after a network failure.
3. **Deduplication.** The producer sets `MessageDeduplicationId` (idempotency key: order id + event type) or enables `ContentBasedDeduplication` (SHA-256 of the body, attributes excluded). A second send with the same id within 5 minutes is accepted but not enqueued. This protects against producer retries, not against consumer-side redelivery after a timeout — that remains your idempotent handler's job.
4. **Exactly-once processing, precisely.** The guarantee is: within the dedup window a message is not *introduced* twice, and a message in flight is not delivered to another consumer until the timeout expires. If your consumer processes and fails to delete, you get the message again — FIFO does not change the receipt-handle discipline from [[SQS Fundamentals]].
5. **Sequence numbers.** Each FIFO message gets a 128-bit `SequenceNumber`, increasing per group, returned on send and receive; useful for debugging order, not for application logic.
6. **High-throughput mode.** With dedup scope and throughput limit set per message group, SQS partitions the queue by group hash and the quota applies per partition; many groups → high throughput. The announced ceilings are regional (70,000 TPS per action in N. Virginia, Oregon and Ireland; 19,000 in Ohio and Frankfurt; 9,000 in Mumbai, Singapore, Sydney, Tokyo and Spain; 2,400 elsewhere), batched messages 10× those.
7. **DLQ with FIFO.** The DLQ must also be FIFO; moving a message out of a group lets later messages in the group proceed, which breaks the group's order — the Developer Guide explicitly warns against using a DLQ when order must never break ([[Visibility Timeout, DLQ & Redrive]]).

Prediction answer: no — B is blocked while A is in flight; once A becomes visible again it is delivered before B, so the order holds, at the cost of the whole group pausing for the visibility timeout.

Three message groups in a FIFO queue with one receive in progress:

> [!example] FIFO lanes: one in-flight message blocks its group only
> ![[SQS Standard vs FIFO — FIFO lanes- one in-flight message blocks its group only.excalidraw]]
> [[SQS Standard vs FIFO — FIFO lanes- one in-flight message blocks its group only.excalidraw|Open in Excalidraw]] — amber = in flight (acct-7 head); a receive now returns acct-12 and acct-3 heads but nothing more from acct-7 until its head is deleted or times out

%% excalidraw-spec
{"kind": "grid", "title": "FIFO lanes: one in-flight message blocks its group only", "col_labels": ["", "head", "2nd", "3rd"], "row_labels": ["", "acct-7", "acct-12", "acct-3"], "rows": [ [0, 0, 0, 0], [0, 1, 0, 0], [0, 0, 0, 0], [0, 0, 0, 0] ], "highlight": [ [1, 1] ], "caption": "amber = in flight (acct-7 head); a receive now returns acct-12 and acct-3 heads but nothing more from acct-7 until its head is deleted or times out"}
%%

## Configuration that matters

| Attribute / field | Default | Choose | Why |
|---|---|---|---|
| `FifoQueue` | false | true only with an ordering key | Throughput and cost |
| `MessageGroupId` | — (required on FIFO) | the entity id (`account-<id>`), never a constant | A single group serialises the queue |
| `MessageDeduplicationId` | — | business idempotency key (`<entityId>-<eventId>`) | Content hash misses "same body, different intent" |
| `ContentBasedDeduplication` | false | true only when the body is naturally unique | Beware identical retries with new meaning |
| `DeduplicationScope` | queue | `messageGroup` for high throughput | Dedup per group |
| `FifoThroughputLimit` | perQueue | `perMessageGroupId` for high throughput | Quota per group |
| `VisibilityTimeout` | 30 s | tight for FIFO (p99 × 1.5) | A stuck message blocks its whole group |
| `RedrivePolicy` | none | FIFO DLQ, `maxReceiveCount` 3–5, only if order may break | Poison message blocks the group forever otherwise |
| `ReceiveRequestAttemptId` (receive) | — | set in SDK retries | Safe receive retry |
| Fair queues: `MessageGroupId` on standard | off | tenant id | Noisy-neighbour isolation without FIFO cost |

## Code

Sending to a FIFO queue with an explicit dedup id and group id (SDK v2):

```java
// snippet
sqs.sendMessage(b -> b.queueUrl(fifoUrl)
        .messageBody(json)
        .messageGroupId("account-" + event.accountId())            // ordering lane
        .messageDeduplicationId(event.accountId() + "-" + event.eventId()));   // producer-retry safety, 5-min window

// batch: 10 entries, each with its own group and dedup id
List<SendMessageBatchRequestEntry> entries = events.stream().map(e -> SendMessageBatchRequestEntry.builder()
        .id(e.eventId()).messageBody(toJson(e))
        .messageGroupId("account-" + e.accountId())
        .messageDeduplicationId(e.accountId() + "-" + e.eventId()).build()).toList();
SendMessageBatchResponse res = sqs.sendMessageBatch(b -> b.queueUrl(fifoUrl).entries(entries));
res.failed().forEach(f -> log.warn("not sent {}: {}", f.id(), f.message()));   // partial failure is normal
```

A compiling FIFO model: per-group lanes, a per-group in-flight lock, and a 5-minute dedup window. Run `receive` twice with one crash in between and you will see the prediction answer.

```java
import java.util.*;

/** FIFO semantics in miniature: ordered lanes per group, one in-flight head per lane, send-side dedup window. */
class FifoQueueModel {
    static final long DEDUP_WINDOW_MS = 5 * 60 * 1000L;
    record Msg(String group, String dedupId, String body) {}

    final long visibilityMs;
    final Map<String, ArrayDeque<Msg>> lanes = new LinkedHashMap<>();
    final Map<String, Long> inFlightUntil = new HashMap<>();      // group -> visibility expiry
    final Map<String, Long> seenDedup = new HashMap<>();          // dedupId -> sent time

    FifoQueueModel(long visibilityMs) { this.visibilityMs = visibilityMs; }

    /** Returns false when the send is deduplicated (accepted by the API but not enqueued). */
    boolean send(Msg m, long now) {
        Long seen = seenDedup.get(m.dedupId());
        if (seen != null && now - seen < DEDUP_WINDOW_MS) return false;
        seenDedup.put(m.dedupId(), now);
        lanes.computeIfAbsent(m.group(), g -> new ArrayDeque<>()).addLast(m);
        return true;
    }

    /** Heads of lanes that are not locked; locks each lane it returns from. */
    List<Msg> receive(int max, long now) {
        List<Msg> out = new ArrayList<>();
        for (var e : lanes.entrySet()) {
            if (out.size() == Math.min(max, 10)) break;
            Long until = inFlightUntil.get(e.getKey());
            if (until != null && until > now) continue;            // lane locked by an in-flight head
            if (e.getValue().isEmpty()) continue;
            out.add(e.getValue().peekFirst());                     // head stays in the lane until deleted
            inFlightUntil.put(e.getKey(), now + visibilityMs);
        }
        return out;
    }

    /** Delete the head of the group's lane (the message that was received) and unlock the lane. */
    void delete(Msg m) {
        ArrayDeque<Msg> lane = lanes.get(m.group());
        if (lane != null && lane.peekFirst() == m) { lane.pollFirst(); inFlightUntil.remove(m.group()); }
    }

    int activeGroups(long now) {
        int n = 0;
        for (var e : lanes.entrySet()) if (!e.getValue().isEmpty()) n++;
        return n;
    }
}
```

**Time** O(groups) per receive · **Space** O(messages + dedup ids in window)

## Failure modes

> [!warning] FIFO pitfalls
> - **One `MessageGroupId` for everything** turns the queue into a single lane: one consumer, 300 TPS, and one stuck message stops the world. Use the entity id.
> - **Content-based dedup with meaningful duplicates.** Two legitimate "debit 100 from account 7" messages in 5 minutes with identical bodies: the second is silently dropped. Use an explicit dedup id carrying the event id.
> - **Dedup is send-side only.** It does not stop redelivery after a visibility timeout; consumers still need idempotency.
> - **Processing a FIFO batch out of order or partially** (e.g. parallel threads over the 10 messages) breaks the guarantee you paid for; process a batch's same-group messages sequentially and stop at the first failure for that group.
> - **A poison message with no DLQ** blocks its group forever (redelivered until retention expires); with a DLQ it unblocks the group but breaks order. Choose consciously.
> - **Hot group in high-throughput mode.** Per-group quotas mean one group still caps at the per-partition rate; spread the key.
> - **Standard queue assumed ordered** because it "usually is" at low volume; it is not, and it also duplicates occasionally.

## How it shows up at work

The NSDL callback queue is a standard queue: callbacks are independent, idempotent by NSDL reference id, and throughput and Lambda scaling matter more than order. The interview question to prepare is "when would you have made it FIFO?" — if NSDL sent state transitions for one request (`initiated → pending → settled`) that must be applied in order and you could not make the handler order-tolerant, you would use FIFO with `MessageGroupId = requestId` and `MessageDeduplicationId = requestId + status`, accept the Lambda scaling model for FIFO (concurrency scales with active groups, see [[SQS and AWS Lambda]]), and keep the DLQ decision explicit. That is the same answer you give for a Kafka key: ordering per key, parallelism across keys.

## Interview questions

1. **Three differences between standard and FIFO?** Ordering (best effort vs per group), delivery (at-least-once vs exactly-once processing within the dedup window), throughput (unlimited vs 300 TPS per action, 3,000 batched, more in high-throughput mode).
2. **What is a message group?** An ordering lane; messages in one group are delivered in order, one in flight at a time; groups are processed in parallel.
3. **How does deduplication work and for how long?** By `MessageDeduplicationId` or a SHA-256 of the body; a duplicate within 5 minutes is accepted but not enqueued.
4. **Does FIFO remove the need for idempotent consumers?** No; redelivery after a visibility timeout still happens.
5. **What is high-throughput mode?** Dedup scope and throughput limit per message group, so the quota scales with the number of groups (up to 70,000 TPS per action in the largest regions).
6. **Why is a DLQ on FIFO a careful decision?** Moving the head of a group to the DLQ lets later messages in that group proceed, breaking the order.
7. **Which is the Kafka analogue of a message group?** The partition key — ordering per key, parallelism across keys; FIFO adds a per-group processing lock Kafka does not have.
8. **When do you pick standard?** Independent, idempotent jobs; maximum throughput and simplest Lambda scaling; most queues.

## Related
### Prerequisites
- [[SQS Fundamentals]]
### Builds on this
- [[Visibility Timeout, DLQ & Redrive]]
- [[SQS with Spring Cloud AWS]]
- [[SQS and AWS Lambda]]
- [[Messaging Reliability Patterns]]
- [[Topics, Partitions & Replication]]
### Questions that use it
- [[SQS Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw lanes with a locked head on a whiteboard
- [ ] I can name when NOT to use FIFO
- [ ] I can state the FIFO numbers (300 / 3,000 / 5 min / 70,000) and what high-throughput mode changes
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Do any NSDL callback types carry ordered state transitions that the current handler only tolerates by luck?
- [ ] Which region are our queues in, and what is the FIFO high-throughput quota there?

Sources:
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/FIFO-queues-exactly-once-processing.html
- https://aws.amazon.com/about-aws/whats-new/2023/11/amazon-sqs-throughput-quota-fifo-high-throughput-mode
- https://aws.amazon.com/about-aws/whats-new/2025/07/amazon-sqs-introduces-fair/
