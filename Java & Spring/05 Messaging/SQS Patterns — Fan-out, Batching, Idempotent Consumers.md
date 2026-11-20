---
title: SQS Patterns — Fan-out, Batching, Idempotent Consumers
type: concept
category: SQS
tags: [concept, sqs]
aliases: [SNS to SQS fan-out, SQS batching, Idempotent consumer, Poison messages, Message attributes routing]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "SQS is a point-to-point queue, so the patterns around it supply what it lacks — SNS or EventBridge in front for fan-out and filtering, 10-message batches to cut API cost, a dedupe store (DB unique key or Redis SET NX with a TTL) to make at-least-once safe, visibility-based backoff for transient failures and a watched DLQ for poison messages — and message attributes carry the routing metadata so consumers can filter without parsing the body."
related: ["[[SQS Fundamentals]]", "[[Visibility Timeout, DLQ & Redrive]]", "[[SQS Standard vs FIFO]]", "[[SQS with Spring Cloud AWS]]", "[[Messaging Reliability Patterns]]", "[[Delivery Semantics & Exactly-Once in Kafka]]"]
created: 2026-11-04
updated: 2026-11-04
---

# SQS Patterns — Fan-out, Batching, Idempotent Consumers

> [!abstract] In one sentence
> A queue delivers each message to one consumer at least once, so three patterns do almost all the work in production: put SNS or EventBridge in front when several consumers need the same event (fan-out with per-subscriber filtering), batch sends and receives in tens to pay for a tenth of the API calls, and make every consumer idempotent with a dedupe key stored atomically with the side effect — then retries, poison messages and backoff become queue configuration rather than code.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Two services both need every `PaymentSettled` event. The producer sends each event to two SQS queues in a loop. Which failure makes the two services disagree forever, and what does putting one SNS topic in front change about it?

## Definition

| Pattern | Problem | Shape |
|---|---|---|
| Fan-out | N consumers need the same event | Producer → SNS topic → one SQS queue per consumer (subscription filter policies); or EventBridge rules → queues |
| Batching | API cost and latency | `SendMessageBatch` / `ReceiveMessage` / `DeleteMessageBatch` with ≤ 10 entries |
| Idempotent consumer | At-least-once delivery | Dedupe key (message id or business id) checked and recorded atomically with the side effect |
| Backoff | Transient downstream failure | `ChangeMessageVisibility` to a growing delay instead of the full timeout |
| Poison message | Permanent failure | Redrive policy → DLQ, alarm, redrive after a fix |
| Attribute routing | Consumers need to pick without parsing | Message attributes (≤ 10) for type, tenant, version; SNS filter policies and Lambda event filtering read them |

## Problem solved

SQS deliberately has no topics, no consumer groups, no replay and no exactly-once across the consumer's own side effects. These are the gaps a Kafka user notices first ([[Kafka vs SQS vs RabbitMQ vs Redis Streams]]). The patterns here are how an SQS-based system covers the same needs: SNS replaces the topic, a dedupe store replaces the transactional offset commit from [[Delivery Semantics & Exactly-Once in Kafka]], and the DLQ replaces the error handler's recoverer. None of them is SQS-specific — the same idempotent consumer works for Kafka and Redis Streams — but with SQS they are not optional, because standard queues *will* deliver duplicates.

## How it works

```mermaid
flowchart LR
    p["producer"] --> sns["SNS topic<br/>PaymentSettled"]
    sns -->|"filter: type=SETTLED"| q1["ledger-queue"]
    sns -->|"filter: amount > 0"| q2["notification-queue"]
    sns --> q3["audit-queue"]
    q1 --> c1["ledger consumer<br/>dedupe on eventId"]
    q2 --> c2["notifier consumer"]
    q3 --> c3["archiver (batch 10)"]
    q1 -.->|"maxReceiveCount"| d1["ledger-dlq"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[SQS Patterns — Fan-out, Batching, Idempotent Consumers — How it works.excalidraw]]
> [[SQS Patterns — Fan-out, Batching, Idempotent Consumers — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Fan-out.** The producer publishes once to SNS; each subscribed queue receives its own copy, so a slow or failing consumer does not affect the others, and a new consumer is a new subscription with no producer change. Filter policies on the subscription select by message attributes (or, with `FilterPolicyScope=MessageBody`, by body fields), so the ledger queue only sees `SETTLED` events. Enable raw message delivery to get the original body instead of the SNS envelope. EventBridge does the same with rules on the event pattern and adds schema registry, archive and replay, at higher per-event cost and lower throughput quotas. The prediction answer: a producer that sends to two queues in a loop can crash between the sends, and now one service has the event and the other never will; one SNS publish is one atomic step (and the outbox pattern in [[Messaging Reliability Patterns]] makes the publish itself reliable).

**Batching.** Every SQS API call costs the same whether it carries one message or ten; batch calls carry up to 10 entries and the total payload is capped at 1 MiB (raised from 256 KiB in August 2025). `SendMessageBatch` returns `Successful` and `Failed` lists per entry — partial failure is a normal response, not an exception — so retry only the failed ids. `ReceiveMessage` with `MaxNumberOfMessages=10` and `WaitTimeSeconds=20` (long polling) is the consumer-side batch; `DeleteMessageBatch` acknowledges up to 10 receipt handles. Spring Cloud AWS does all three for you ([[SQS with Spring Cloud AWS]]).

**Idempotent consumer.** At-least-once means the handler will see a message twice: after a visibility timeout, after a crash between the side effect and the delete, or because a standard queue duplicated it. The fix is a dedupe key and an atomic check-and-record:

1. Choose the key. The SQS `MessageId` is unique per *send*; a producer retry gets a new one, so use a business id (`eventId`, `nsdlReferenceId + status`) that the producer sets.
2. Record the key *in the same transaction* as the side effect (a `processed_events(event_id PRIMARY KEY)` row inserted with the ledger write), or, when the side effect is not transactional, in Redis with `SET key 1 NX EX ttl` *before* the work and delete the key on failure so a retry can run.
3. On a duplicate, skip the work but still delete the message — the duplicate is not an error.

The TTL only has to outlive the maximum redelivery horizon (retention, 14 days at most, plus any DLQ redrive), not forever.

**Backoff and poison messages.** A transient failure (downstream 503) should not wait the full visibility timeout nor hammer the dependency: set the message's visibility to `min(cap, base × 2^attempt)` using `ApproximateReceiveCount` as the attempt. A permanent failure (schema the consumer cannot parse) should not be retried `maxReceiveCount` times either; set visibility to 0 so it reaches the DLQ quickly, or send it straight to the DLQ yourself and delete it. Both end in the DLQ from [[Visibility Timeout, DLQ & Redrive]].

**Attribute routing.** Message attributes travel outside the body (`String`, `Number`, `Binary`, ≤ 10 per message) and are visible to SNS filter policies, Lambda event filtering and your consumer without deserialising the payload. Put `eventType`, `schemaVersion` and `tenantId` there; put a `traceparent` there too so Datadog can stitch producer and consumer spans.

How one event's dedupe key and side effect interact across three deliveries:

> [!example] Idempotent consumer: three deliveries of event e-42
> ![[SQS Patterns — Fan-out, Batching, Idempotent Consumers — Idempotent consumer- three deliveries of event e-42.excalidraw]]
> [[SQS Patterns — Fan-out, Batching, Idempotent Consumers — Idempotent consumer- three deliveries of event e-42.excalidraw|Open in Excalidraw]] — 1 = happened; delivery 1 did the work but crashed before the delete; deliveries 2 and 3 see the key, skip the write and only delete

%% excalidraw-spec
{"kind": "grid", "title": "Idempotent consumer: three deliveries of event e-42", "col_labels": ["", "delivery 1", "delivery 2 (timeout)", "delivery 3 (dup)"], "row_labels": ["", "SET e-42 NX", "ledger write", "DeleteMessage"], "rows": [ [0, 0, 0, 0], [0, 1, 0, 0], [0, 1, 0, 0], [0, 0, 1, 1] ], "highlight": [ [1, 1], [2, 1] ], "caption": "1 = happened; delivery 1 did the work but crashed before the delete; deliveries 2 and 3 see the key, skip the write and only delete"}
%%

## Configuration that matters

| Knob | Default | Choose | Why |
|---|---|---|---|
| SNS subscription `RawMessageDelivery` | false | true | Body without the SNS JSON envelope |
| SNS `FilterPolicy` / `FilterPolicyScope` | none / `MessageAttributes` | per subscriber | Consumers see only what they handle |
| `SendMessageBatch` entries | — | 10, each `Id` unique in the call | One API call per 10 messages |
| `MaxNumberOfMessages` + `WaitTimeSeconds` | 1 / 0 | 10 / 20 | Long polling, fewer empty receives |
| Dedupe store TTL | — | ≥ retention + redrive window (e.g. 15 days) | Keys must outlive any possible redelivery |
| Backoff cap | — | ≤ 900 s (15-minute delay quota) | Beyond that the lease is the limit |
| `maxReceiveCount` | — | 3–5 | Retries for transient faults, finite for poison |
| Message attributes | — | `eventType`, `schemaVersion`, `tenantId`, `traceparent` | Routing, filtering, tracing |
| Payload > 1 MiB | — | SQS Extended Client Library (body in S3, pointer in SQS) | Hard limit |

## Code

Sending a batch and retrying only the failed entries, plus consumer-side backoff using the receive count (SDK v2):

```java
// snippet
List<SendMessageBatchRequestEntry> entries = events.stream()
        .map(e -> SendMessageBatchRequestEntry.builder()
                .id(e.eventId()).messageBody(toJson(e))
                .messageAttributes(Map.of(
                        "eventType", MessageAttributeValue.builder().dataType("String").stringValue(e.type()).build(),
                        "schemaVersion", MessageAttributeValue.builder().dataType("Number").stringValue("2").build()))
                .build())
        .toList();                                                  // ≤ 10 entries, ≤ 1 MiB total
SendMessageBatchResponse res = sqs.sendMessageBatch(b -> b.queueUrl(url).entries(entries));
List<String> retry = res.failed().stream().filter(f -> !f.senderFault()).map(BatchResultErrorEntry::id).toList();

// consumer: exponential backoff on a transient failure, fast-fail on a permanent one
int attempt = Integer.parseInt(m.attributes().get(MessageSystemAttributeName.APPROXIMATE_RECEIVE_COUNT));
int delay = transient ? Math.min(900, 10 * (1 << Math.min(attempt, 6))) : 0;   // 20, 40, ... 640, cap 900; 0 = straight back for the DLQ counter
sqs.changeMessageVisibility(c -> c.queueUrl(url).receiptHandle(m.receiptHandle()).visibilityTimeout(delay));
```

A compiling idempotent consumer. `DedupeStore` is the `SET NX EX` contract; the in-memory implementation stands in for Redis in tests, and the consumer shows the order of operations — claim the key, do the work, release the key on failure so a retry is allowed.

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.function.Consumer;

/** The contract Redis gives you with SET key value NX EX ttl: claim succeeds once per key until it expires. */
interface DedupeStore {
    boolean claim(String key, long ttlMillis, long now);
    void release(String key);
}

/** In-memory stand-in with the same semantics; keys expire lazily. */
class InMemoryDedupeStore implements DedupeStore {
    private final ConcurrentHashMap<String, Long> expiry = new ConcurrentHashMap<>();

    @Override
    public boolean claim(String key, long ttlMillis, long now) {
        long until = now + ttlMillis;
        Long prev = expiry.putIfAbsent(key, until);                   // NX
        if (prev == null) return true;
        if (prev <= now) return expiry.replace(key, prev, until);     // expired: one caller wins the renewal
        return false;
    }

    @Override
    public void release(String key) { expiry.remove(key); }
}

record Delivery(String messageId, String eventId, String body, int receiveCount) {}

/** Processes a delivery once per eventId no matter how many times SQS hands it over. */
class IdempotentConsumer {
    static final long TTL_MS = 15L * 24 * 60 * 60 * 1000;           // retention (14 d) + a margin
    private final DedupeStore store;
    private final Consumer<Delivery> sideEffect;
    private final List<String> deleted = new ArrayList<>();
    private int skipped;

    IdempotentConsumer(DedupeStore store, Consumer<Delivery> sideEffect) {
        this.store = store;
        this.sideEffect = sideEffect;
    }

    /** Returns true when the message should be deleted (processed or duplicate), false to let the lease expire. */
    boolean handle(Delivery d, long now) {
        if (!store.claim(d.eventId(), TTL_MS, now)) {                 // seen before: duplicate, not an error
            skipped++;
            deleted.add(d.messageId());
            return true;
        }
        try {
            sideEffect.accept(d);
        } catch (RuntimeException e) {
            store.release(d.eventId());                               // let the redelivery try again
            return false;
        }
        deleted.add(d.messageId());
        return true;
    }

    int skipped() { return skipped; }
    List<String> deleted() { return deleted; }
}
```

**Time** O(1) per delivery · **Space** O(keys inside the TTL window)

> [!question] What changes if…
> …the side effect is a database write and the dedupe table lives in the same database? Then you no longer need `release`: insert the key and the row in one transaction, and a duplicate shows up as a unique-constraint violation you catch and treat as "already done". Which of the two designs survives a Redis outage, and which survives a crash between the work and the key write?

## Failure modes

> [!warning] Pattern pitfalls
> - **Dedupe on `MessageId`.** Producer retries create new ids; only a producer-assigned business key catches them.
> - **Key written after the side effect, outside its transaction.** A crash in between leaves the work done and the key absent — the duplicate will run again. Claim first (Redis) or write atomically (DB).
> - **Redis `SET NX` without a TTL**, or with a TTL shorter than the redelivery horizon: memory grows forever, or an old redelivery slips through.
> - **Batch send treated as all-or-nothing.** `Failed` entries are silently dropped unless you read them; `senderFault = true` means do not retry as-is.
> - **A batch of 10 where one message is 600 KiB and the rest 100 KiB**: the batch exceeds 1 MiB and the whole call is rejected.
> - **Fan-out by sending to N queues from the producer** instead of SNS; partial sends and N× producer coupling.
> - **Filtering by parsing the body in every consumer** when an attribute and a subscription filter would have kept the message out of the queue entirely.
> - **Backoff longer than 15 minutes** via visibility: the 12-hour total still applies, and the queue cannot delay delivery further than its lease.
> - **Permanent failures retried `maxReceiveCount` times** at the full timeout: hours before the DLQ sees them. Fast-fail by setting visibility to 0.

## How it shows up at work

The NSDL S2S callbacks are the idempotent-consumer case in its purest form: NSDL retries callbacks it did not get an acknowledgement for, the gateway accepts and enqueues them, and the Lambda can see the same callback from an NSDL retry *and* from an SQS redelivery. The dedupe key is NSDL's reference id plus the status, stored with the status update; a duplicate is deleted without a second write. The interview follow-up is "why not FIFO content-based dedup?" — because the dedup window is 5 minutes and NSDL retries can arrive later, and because the duplicate may also come from the SQS lease, which send-side dedup does not cover ([[SQS Standard vs FIFO]]). For the ledger's bulk sync, batch receive plus one transactional insert of up to 10 lines with the processed-event table is the same pattern with the DB as the dedupe store.

## Interview questions

1. **How do you fan out one event to several consumers with SQS?** SNS topic (or EventBridge rules) with one queue per consumer and filter policies on message attributes; raw delivery on.
2. **Why batch?** Pricing is per API call and each call carries ≤ 10 messages and ≤ 1 MiB; batching cuts cost and round trips by up to 10×; handle per-entry failures.
3. **How do you make a consumer idempotent?** A producer-set business key recorded atomically with the side effect (DB unique key in the same transaction) or claimed before the work (`SET NX EX`), released on failure; duplicates are skipped and deleted.
4. **Why not dedupe on `MessageId`?** It changes when the producer retries the send.
5. **How long must dedupe keys live?** Longer than any possible redelivery: retention (≤ 14 days) plus DLQ redrive time.
6. **How do you back off on a transient failure?** `ChangeMessageVisibility` to an exponential delay derived from `ApproximateReceiveCount`, capped at 15 minutes.
7. **What is a poison message and how do you stop it?** One that fails deterministically; redrive policy with `maxReceiveCount`, fast-fail by setting visibility 0, DLQ with an alarm.
8. **What are message attributes for?** Metadata outside the body (≤ 10): routing, filtering in SNS and Lambda, schema version, trace context.
9. **How would you send a 5 MiB message?** You would not; the SQS Extended Client stores it in S3 and sends a pointer, or you send a reference and let the consumer fetch.

## Related
### Prerequisites
- [[SQS Fundamentals]]
- [[Visibility Timeout, DLQ & Redrive]]
- [[SQS Standard vs FIFO]]
### Builds on this
- [[SQS with Spring Cloud AWS]]
- [[SQS and AWS Lambda]]
- [[Messaging Reliability Patterns]]
### Compare with
- [[Delivery Semantics & Exactly-Once in Kafka]]
- [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]
### Questions that use it
- [[SQS Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw SNS → SQS fan-out with filters on a whiteboard
- [ ] I can name when NOT to use Redis as the dedupe store
- [ ] I can write the claim → work → release sequence and say why the order matters
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What is the dedupe key and TTL in the NSDL Lambda today, and where is it stored?
- [ ] Do any of our queues receive from more than one producer without SNS in front?

Sources:
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html
- https://aws.amazon.com/about-aws/whats-new/2025/08/amazon-sqs-max-payload-size-1mib
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html
- https://docs.aws.amazon.com/sns/latest/dg/sns-sqs-as-subscriber.html
