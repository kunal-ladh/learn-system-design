---
title: SQS Fundamentals
type: concept
category: SQS
tags: [concept, sqs]
aliases: [Amazon SQS, Simple Queue Service, SQS basics, Receipt handle]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "SQS is a fully managed, pull-based queue: producers send messages (up to 1 MiB) that live for up to 14 days, consumers receive up to 10 at a time with long polling, each receive hides the message for a visibility timeout, and the consumer must delete it with the receipt handle — at-least-once delivery with no ordering on standard queues, and the operational surface is five numbers."
related: ["[[SQS Standard vs FIFO]]", "[[Visibility Timeout, DLQ & Redrive]]", "[[SQS with Spring Cloud AWS]]", "[[SQS and AWS Lambda]]", "[[Kafka vs SQS vs RabbitMQ vs Redis Streams]]"]
created: 2026-11-04
updated: 2026-11-04
---

# SQS Fundamentals

> [!abstract] In one sentence
> An SQS queue is a distributed, redundantly stored buffer with a tiny API — `SendMessage`, `ReceiveMessage`, `DeleteMessage`, `ChangeMessageVisibility` and their batch forms — where "receive" is a lease (the visibility timeout) rather than a dequeue, and the message is gone only when the consumer deletes it using the receipt handle from that specific receive.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A consumer receives a message, processes it successfully in 2 s, and crashes before calling `DeleteMessage`. What happens to the message, when, and what does that tell you about every SQS consumer you will ever write?

## Definition

**Amazon SQS** is a managed message queue. A **queue** has a URL and an ARN, a type (**standard** or **FIFO**, see [[SQS Standard vs FIFO]]), and attributes: `VisibilityTimeout`, `MessageRetentionPeriod`, `ReceiveMessageWaitTimeSeconds`, `DelaySeconds`, `MaximumMessageSize`, `RedrivePolicy`, and a resource policy. A **message** has a body (text, up to 1 MiB since August 2025; 256 KiB before), up to 10 **message attributes** (typed metadata), system attributes (`ApproximateReceiveCount`, `SentTimestamp`, `ApproximateFirstReceiveTimestamp`), a `MessageId`, and — on each receive — a **receipt handle** that identifies *that receive* and is what `DeleteMessage` and `ChangeMessageVisibility` take.

The numbers that matter, from the SQS Developer Guide (quotas page, visibility timeout page, polling page):

| Quota | Value |
|---|---|
| Message size | 1 byte – 1,048,576 bytes (1 MiB); Extended Client Library to 2 GB via S3 |
| Retention | default 4 days, min 60 s, max 14 days (1,209,600 s) |
| Visibility timeout | default 30 s, min 0, max 12 hours from first receive |
| Long-poll wait (`WaitTimeSeconds`) | 0 – 20 s |
| Batch (`SendMessageBatch`, `ReceiveMessage`, `DeleteMessageBatch`) | ≤ 10 messages, ≤ 1 MiB total |
| Delay (`DelaySeconds`, per message or per queue) | 0 – 15 minutes |
| Message attributes | ≤ 10 per message |
| In-flight messages | ~120,000 per standard queue (OverLimit on short polls above it); FIFO depends on active groups |

## Problem solved

A queue decouples a producer from a consumer in time (the consumer can be down, slow, or scaling) and in rate (the queue absorbs bursts). Compared with running a broker, SQS has no partitions to size, no brokers to patch, no disk to watch, per-request pricing, IAM for access and a Lambda event source for compute ([[SQS and AWS Lambda]]). Compared with Kafka ([[Kafka vs SQS vs RabbitMQ vs Redis Streams]]) it gives up replay, ordering across the queue, and multiple independent consumer groups per message — SQS messages are consumed once; fan-out is SNS's job ([[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]).

## How it works

```mermaid
sequenceDiagram
    participant P as Producer
    participant Q as SQS queue
    participant C as Consumer
    P->>Q: SendMessage(body, attributes, DelaySeconds?)
    Q-->>P: MessageId, MD5
    C->>Q: ReceiveMessage(MaxNumberOfMessages=10, WaitTimeSeconds=20)
    Q-->>C: messages + receipt handles (now in flight)
    Note over Q,C: visibility timeout running (30 s default)
    C->>C: process
    alt done in time
        C->>Q: DeleteMessage(receiptHandle)
    else needs longer
        C->>Q: ChangeMessageVisibility(receiptHandle, +N s)
    else crash / no delete
        Q->>Q: timeout expires: visible again,<br/>ApproximateReceiveCount + 1
    end
```

1. **Send.** `SendMessage` stores the body redundantly across multiple servers in the region and returns the `MessageId`. With `DelaySeconds` the message is invisible for up to 15 minutes before its first receive. The body is text; binary goes base64 or into attributes (`Binary` type).
2. **Receive is a lease.** `ReceiveMessage` returns up to `MaxNumberOfMessages` (≤ 10) messages and starts their **visibility timeout**: for that period the messages are *in flight*, hidden from other receivers but still in the queue. Each returned message carries a fresh receipt handle. See [[Visibility Timeout, DLQ & Redrive]] for the timeout as a mechanism.
3. **Polling.** **Short polling** (`WaitTimeSeconds=0`) samples a weighted-random subset of the storage servers and returns immediately, possibly empty even when messages exist. **Long polling** (1–20 s) queries all servers and returns as soon as at least one message is available or the wait expires. Long polling is cheaper (fewer empty receives, which are billed) and more complete; set it on the queue (`ReceiveMessageWaitTimeSeconds`) so every consumer gets it.
4. **Delete.** `DeleteMessage(receiptHandle)` removes the message. The receipt handle is tied to the receive, not the message: a handle from an earlier receive of the same message is invalid once the message has been received again. Deleting is idempotent-ish: deleting an already-deleted message succeeds.
5. **Retention.** A message that is never deleted expires after `MessageRetentionPeriod` from its send time (the enqueue timestamp survives a move to a DLQ on standard queues).
6. **Delivery.** Standard queues: at-least-once, best-effort ordering, nearly unlimited throughput — a message *can* be delivered twice even without a timeout expiry because of the redundant storage. FIFO: exactly-once processing within the 5-minute deduplication window and strict ordering per message group ([[SQS Standard vs FIFO]]).
7. **Access.** IAM identity policies on the consumer role (`sqs:ReceiveMessage`, `sqs:DeleteMessage`, `sqs:ChangeMessageVisibility`, `sqs:GetQueueAttributes`) and a queue resource policy for cross-account or SNS/EventBridge publishers. Encryption at rest with SSE-SQS (default) or SSE-KMS.
8. **Fair queues (July 2025).** A standard queue can be told which tenant a message belongs to via a message group ID; when one tenant builds a backlog, SQS prioritises other tenants' messages so a noisy neighbour cannot starve the rest — no consumer change required.

Prediction answer: the message stays in the queue, hidden; 30 s after the receive it becomes visible again with `ApproximateReceiveCount = 2` and is delivered to some consumer, which processes it a second time. Every SQS consumer is therefore an at-least-once consumer and must be idempotent — the single most important sentence in these SQS notes.

The life of one message as a timeline, with the visibility window as the amber cells:

> [!example] One message: send -> receive -> hidden -> delete
> ![[SQS Fundamentals — One message- send -- receive -- hidden -- delete.excalidraw]]
> [[SQS Fundamentals — One message- send -- receive -- hidden -- delete.excalidraw|Open in Excalidraw]] — receive #1's consumer crashed; the receipt handle from receive #1 is now invalid, only receive #2's handle can delete

%% excalidraw-spec
{"kind": "array", "title": "One message: send -> receive -> hidden -> delete", "values": ["t0 send", "t5 visible", "t12 receive #1", "t12-t42 in flight", "t42 visible again", "t44 receive #2", "t44-t74 in flight", "t50 delete"], "pointers": {"DelaySeconds=5": 1, "visibility 30 s": 3, "ApproximateReceiveCount=2": 5}, "highlight": [3, 6], "caption": "receive #1's consumer crashed; the receipt handle from receive #1 is now invalid, only receive #2's handle can delete"}
%%

## Configuration that matters

| Attribute | Default | Choose | Why |
|---|---|---|---|
| `VisibilityTimeout` | 30 s | ≥ 2 × p99 processing time; 6 × function timeout for Lambda | Avoid duplicate delivery mid-processing |
| `MessageRetentionPeriod` | 4 days | 14 days for anything you may need to replay or inspect | Incident buffer |
| `ReceiveMessageWaitTimeSeconds` | 0 | 20 | Long polling everywhere |
| `DelaySeconds` (queue) | 0 | 0; use per-message delay instead | Rarely want every message delayed |
| `MaximumMessageSize` | 1 MiB | 1 MiB; Extended Client for payloads via S3 | Large payloads |
| `RedrivePolicy` | none | DLQ with `maxReceiveCount` 3–5 | Poison messages stop looping |
| `SqsManagedSseEnabled` / `KmsMasterKeyId` | SSE-SQS on | KMS for regulated data | Encryption at rest |
| Queue type | standard | FIFO only when ordering or dedup is needed | Throughput and cost |
| Fair queues (message group ID on standard) | off | on for multi-tenant queues | Noisy-neighbour isolation |
| `MaxNumberOfMessages` (receive) | 1 | 10 | Fewer, fuller receives |

## Code

AWS SDK for Java v2, the three calls every consumer makes:

```java
// snippet
SqsClient sqs = SqsClient.builder().region(Region.AP_SOUTH_1).build();
String url = sqs.getQueueUrl(b -> b.queueName("nsdl-callbacks")).queueUrl();

sqs.sendMessage(b -> b.queueUrl(url).messageBody(json)
        .messageAttributes(Map.of("type", MessageAttributeValue.builder().dataType("String").stringValue("S2S_CALLBACK").build()))
        .delaySeconds(0));

ReceiveMessageResponse res = sqs.receiveMessage(b -> b.queueUrl(url)
        .maxNumberOfMessages(10).waitTimeSeconds(20)
        .messageSystemAttributeNames(MessageSystemAttributeName.APPROXIMATE_RECEIVE_COUNT)
        .messageAttributeNames("All"));
for (Message m : res.messages()) {
    try {
        handle(m.body(), m.messageAttributes());              // must be idempotent
        sqs.deleteMessage(b -> b.queueUrl(url).receiptHandle(m.receiptHandle()));
    } catch (Exception e) {
        // do nothing: the visibility timeout expires and the message is redelivered;
        // or shorten the wait: sqs.changeMessageVisibility(b -> b.queueUrl(url).receiptHandle(m.receiptHandle()).visibilityTimeout(0));
    }
}
```

A compiling model of the queue's visible / in-flight / deleted states and receipt handles — write it once and the "why did my delete fail" questions answer themselves:

```java
import java.util.*;

/** Standard-queue semantics in miniature: receive leases, receipt handles bound to a receive, delete by handle. */
class SqsQueueModel {
    static final class Msg {
        final String id, body; long visibleAt; int receiveCount; String currentHandle; final long sentAt;
        Msg(String id, String body, long sentAt, long delayMs) { this.id = id; this.body = body; this.sentAt = sentAt; this.visibleAt = sentAt + delayMs; }
    }
    final long visibilityMs, retentionMs;
    final Map<String, Msg> messages = new LinkedHashMap<>();   // id -> message
    final Map<String, Msg> byHandle = new HashMap<>();         // receipt handle -> message
    private int handleSeq = 0;

    SqsQueueModel(long visibilityMs, long retentionMs) { this.visibilityMs = visibilityMs; this.retentionMs = retentionMs; }

    String send(String body, long now, long delayMs) {
        String id = UUID.randomUUID().toString();
        messages.put(id, new Msg(id, body, now, delayMs));
        return id;
    }

    /** Returns up to max visible messages; each gets a new receipt handle and goes in flight. */
    List<String> receive(int max, long now) {
        List<String> handles = new ArrayList<>();
        Iterator<Msg> it = messages.values().iterator();
        while (it.hasNext() && handles.size() < Math.min(max, 10)) {
            Msg m = it.next();
            if (now - m.sentAt >= retentionMs) { it.remove(); continue; }     // expired, silently dropped
            if (m.visibleAt > now) continue;                                  // delayed or in flight
            m.receiveCount++;
            m.visibleAt = now + visibilityMs;
            if (m.currentHandle != null) byHandle.remove(m.currentHandle);    // old handle is void
            m.currentHandle = "rh-" + (++handleSeq);
            byHandle.put(m.currentHandle, m);
            handles.add(m.currentHandle);
        }
        return handles;
    }

    boolean delete(String handle) {
        Msg m = byHandle.remove(handle);
        if (m == null) return false;                       // stale handle: message was received again
        messages.remove(m.id);
        return true;
    }

    boolean changeVisibility(String handle, long now, long timeoutMs) {
        Msg m = byHandle.get(handle);
        if (m == null) return false;
        m.visibleAt = now + timeoutMs;                     // 0 = make visible immediately
        return true;
    }
}
```

**Time** O(messages) per receive · **Space** O(messages)

## Failure modes

> [!warning] SQS pitfalls
> - **Not deleting on success** (or deleting with an old handle) redelivers the message after the timeout; the consumer looks healthy and the DLQ fills with messages that were processed three times.
> - **Short polling in a tight loop** costs money (empty receives are billed) and misses messages on unsampled servers; set 20 s long polling on the queue.
> - **Visibility timeout shorter than processing time** = concurrent duplicate processing. Measure p99 and extend with `ChangeMessageVisibility` for long jobs.
> - **Assuming ordering or single delivery on standard queues.** Standard queues may deliver twice and out of order even without any timeout expiry.
> - **Retention left at 4 days** on a queue whose consumer broke on Friday evening: by Wednesday the messages are gone with no error.
> - **Hitting the in-flight quota** (~120,000 on standard) with short polling returns `OverLimit`; with long polling receives simply return nothing — it looks like an empty queue.
> - **Large payloads inline.** 1 MiB messages are billed in 64 KB chunks; put big documents in S3 and send the key (the Extended Client Library does this automatically).

## How it shows up at work

The NSDL S2S callback path is an SQS queue consumed by a Lambda with SnapStart ([[SQS and AWS Lambda]]): the callback receiver enqueues, the Lambda processes and deletes via the event source mapping. The fundamentals that matter there are exactly the ones above — idempotent handling because NSDL retries *and* SQS redelivers, a visibility timeout sized at six times the function timeout, long polling (the event source mapping does it), a DLQ with `maxReceiveCount` and a redrive procedure, and 14-day retention so an outage over a weekend is recoverable. When an interviewer asks why SQS and not Kafka for that path, the answer is in this note's "Problem solved": independent jobs, per-message retry, no consumer group to run, native Lambda integration — and the trade-off is no replay and no fan-out without SNS.

## Interview questions

1. **What does `ReceiveMessage` actually do?** Leases up to 10 messages for the visibility timeout and returns receipt handles; it does not remove anything.
2. **What is a receipt handle?** An identifier of one specific receive of a message; delete and visibility changes use it; a later receive invalidates earlier handles.
3. **Short vs long polling?** Short samples a subset of servers and returns at once (may be falsely empty); long waits up to 20 s and queries all servers.
4. **Default and max visibility timeout, retention, delay, batch?** 30 s / 12 h; 4 days / 14 days; 15 min; 10.
5. **What is the delivery guarantee of a standard queue?** At-least-once, best-effort ordering; duplicates are possible even without timeouts.
6. **What is the maximum message size and what for bigger?** 1 MiB (since Aug 2025); the Extended Client Library stores payloads in S3 up to 2 GB.
7. **What are fair queues?** A 2025 standard-queue feature: tag messages with a message group ID per tenant and SQS deprioritises a tenant with a backlog so others keep flowing.
8. **How do you replay in SQS?** You cannot re-read deleted messages; retention plus a DLQ with redrive are the only buffers, which is why Kafka wins when replay matters.

## Related
### Prerequisites
- [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]
### Builds on this
- [[SQS Standard vs FIFO]]
- [[Visibility Timeout, DLQ & Redrive]]
- [[SQS with Spring Cloud AWS]]
- [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
- [[SQS and AWS Lambda]]
### Questions that use it
- [[SQS Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw send → receive → in flight → delete / timeout on a whiteboard
- [ ] I can name when NOT to use SQS (replay, ordering across a stream, many consumers of one message)
- [ ] I can recite the quota table from memory
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What are the NSDL callback queue's actual visibility timeout, retention and `maxReceiveCount`?
- [ ] Is long polling set on the queue, or does each client set `WaitTimeSeconds` itself?

Sources:
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/AboutVT.html
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-short-and-long-polling.html
- https://aws.amazon.com/about-aws/whats-new/2025/08/amazon-sqs-max-payload-size-1mib
- https://aws.amazon.com/about-aws/whats-new/2025/07/amazon-sqs-introduces-fair/
