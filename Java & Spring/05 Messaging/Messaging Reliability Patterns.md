---
title: Messaging Reliability Patterns
type: concept
category: Messaging
tags: [concept, messaging]
aliases: [Outbox pattern, Idempotent consumer, Poison message, At-least-once, Ordering key]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "Every broker you use is at-least-once end to end, so reliability is built from the same six patterns regardless of Kafka, SQS, RabbitMQ or Redis — transactional outbox on the producer, idempotent consumer with a dedupe key stored with the side effect, bounded retries with backoff, a dead-letter destination for poison messages, an ordering key per entity, and an accounting of where a message can be lost or duplicated at each hop."
related: ["[[Kafka vs SQS vs RabbitMQ vs Redis Streams]]", "[[Delivery Semantics & Exactly-Once in Kafka]]", "[[Spring Kafka Error Handling, Retries & DLT]]", "[[Visibility Timeout, DLQ & Redrive]]", "[[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]", "[[@Transactional Internals]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Messaging Reliability Patterns

> [!abstract] In one sentence
> There are two places a message can go wrong — between your database write and the publish (lost or phantom event) and between the consumer's side effect and its acknowledgement (duplicate) — and the outbox closes the first, the idempotent consumer closes the second, while retries, dead-lettering and ordering keys decide what happens to everything in between.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A service writes an order to Postgres inside `@Transactional` and then calls `kafkaTemplate.send` in the same method. List the two orderings of "commit" and "send" and say which failure each one produces. Then say what a table named `outbox` changes.

## Definition

| Pattern | Closes which gap | One-line mechanism |
|---|---|---|
| Transactional outbox | DB write vs publish | Write the event into an `outbox` table in the same transaction; a relay publishes it and marks it sent |
| Idempotent consumer | Side effect vs ack | Record a dedupe key atomically with the side effect; skip on repeat |
| Bounded retry with backoff | Transient downstream failure | Retry n times with growing delay; classify exceptions as retryable or not |
| Dead-letter destination | Permanent failure | After n attempts move the message aside, alarm, repair, redrive |
| Ordering key | Causally related events | Same key → same partition / message group / stream; never a constant key |
| At-least-once accounting | Design review | Walk every hop and write down: lost, duplicated, or reordered? |

The deeper treatment — sagas, CDC-based outbox, exactly-once in stream processing, and the system-design framing — lives in the *HLD* vault (see the messaging and consistency notes there); this note keeps the Java-side mechanics.

## Problem solved

A broker cannot know about your database and your database cannot know about the broker, so there is no transaction spanning both. Dual writes (DB then publish, or publish then DB) fail in the gap: a commit with no event, or an event for a rolled-back commit. On the consumer side, the ack always follows the side effect, so a crash between them replays the side effect. These two gaps exist in every broker in [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]; the patterns are broker-neutral and the broker only decides *where* the retry counter and the dead-letter live.

## How it works

```mermaid
flowchart LR
    subgraph p["producer service"]
        tx["one DB transaction:<br/>orders row + outbox row"] --> relay["outbox relay<br/>(poll or CDC)"]
    end
    relay -->|"publish, then mark sent"| broker["broker<br/>(Kafka / SQS / Redis)"]
    broker --> c["consumer"]
    subgraph cs["consumer service"]
        c --> dedupe{"key already in<br/>processed_events?"}
        dedupe -->|"no"| work["side effect + key<br/>in one transaction"]
        dedupe -->|"yes"| skip["skip"]
        work --> ack["ack / delete / commit offset"]
        skip --> ack
    end
    work -->|"fails n times"| dlq["dead letter + alarm"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Messaging Reliability Patterns — How it works.excalidraw]]
> [[Messaging Reliability Patterns — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Outbox.** The business write and an `outbox(id, aggregate_id, type, payload, created_at, sent_at)` row commit together, so the event exists if and only if the write did. A relay — a scheduled poller (`SELECT ... WHERE sent_at IS NULL ORDER BY id FOR UPDATE SKIP LOCKED`) or change-data-capture (Debezium reading the WAL) — publishes and marks `sent_at`. The relay can crash after publishing and before marking, so the outbox gives at-least-once publishing, which is why the consumer must still be idempotent. Prediction answer: commit-then-send loses the event on a crash in between; send-then-commit emits an event for data that may roll back; the outbox makes the event part of the commit.

**Idempotent consumer.** A dedupe key (producer-assigned `eventId`, never the broker's message id) stored *in the same transaction* as the side effect, with a unique constraint; a duplicate raises the constraint violation, which you catch and treat as done. When the side effect is not transactional (an HTTP call to a partner) claim the key first in Redis with `SET NX EX`, do the call, and release the key on failure ([[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]). Business-level idempotency (a `status` state machine that ignores an already-applied transition) is stronger than a key table and works across replays beyond the TTL.

**Retries and classification.** Retry only what can succeed later: timeouts, 5xx, lock contention, `OptimisticLockException`. Never retry deserialisation errors, validation failures or `IllegalArgumentException` — those are poison and should go straight to the dead letter. Backoff grows (e.g. 1 s, 2 s, 4 s … capped) with jitter so a thousand consumers do not retry in lockstep. In Spring Kafka this is `DefaultErrorHandler` with a `BackOff` and `addNotRetryableExceptions` ([[Spring Kafka Error Handling, Retries & DLT]]); in SQS it is the visibility timeout plus `ApproximateReceiveCount` ([[Visibility Timeout, DLQ & Redrive]]); in Redis Streams it is the pending list's delivery count.

**Dead letter.** A separate destination with the original payload plus headers for the exception, the attempt count and the source; an alarm on its depth; a documented redrive path. A dead letter without an alarm is data loss with extra steps.

**Ordering key.** Events for one aggregate share a key so they land on one partition (Kafka), one message group (SQS FIFO) or one stream (Redis). Retries that move a message out of line (retry topics, DLQ on FIFO) break order; blocking retries keep it at the cost of throughput. Choose per topic, and make consumers tolerate out-of-order where possible (apply by version number, ignore older).

**Accounting.** For each hop write the answer to three questions — can a message be lost here, duplicated here, reordered here — and name the pattern that handles it. The table below is the template.

| Hop | Lost? | Duplicated? | Reordered? | Handled by |
|---|---|---|---|---|
| DB commit → publish | yes (crash between) | no | no | outbox |
| relay → broker | no (retry) | yes (publish then crash before mark) | per key no | idempotent consumer |
| broker storage | no (RF 3 / managed) | no | no | `acks=all`, `min.insync.replicas` |
| broker → consumer | no (uncommitted / lease) | yes (crash before ack) | retries may | idempotent consumer, ordering key |
| consumer → downstream | retry | retry | — | retry classification, dead letter |

## Configuration that matters

| Knob | Kafka | SQS | Why |
|---|---|---|---|
| Producer durability | `acks=all`, `enable.idempotence=true` | managed | No acknowledged event may be lost |
| Ack timing | `AckMode.MANUAL_IMMEDIATE` after the DB commit | `MANUAL` / delete after the commit | Ack follows the side effect |
| Retry budget | `BackOff` attempts × delay < `max.poll.interval.ms` | `maxReceiveCount` × visibility | Bounded, and inside the poll/lease budget |
| Non-retryable set | `addNotRetryableExceptions(...)` | fast-fail by visibility 0 | Poison goes aside quickly |
| Dead letter | `DeadLetterPublishingRecoverer` → `<topic>.DLT` | redrive policy → DLQ | Alarm on depth |
| Dedupe key TTL | retention of the topic | retention + redrive window | Keys outlive redelivery |
| Outbox relay | poll interval, batch size, `FOR UPDATE SKIP LOCKED` | same | Multiple relay instances without double-send |

## Code

The two patterns in one compiling model: an outbox written with the business row, a relay that may fail after publishing, and a consumer whose dedupe key lives with its side effect. Run the relay twice to see the duplicate, then watch the consumer absorb it.

```java
import java.util.*;

/** In-memory stand-ins for the producer database, the broker and the consumer database. */
class ReliabilityModel {
    record Event(String eventId, String aggregateId, String type, String payload) {}

    /** Producer DB: business rows and outbox rows change in one "transaction". */
    static class ProducerDb {
        final Map<String, String> orders = new HashMap<>();
        final List<Event> outbox = new ArrayList<>();
        final Set<String> sent = new HashSet<>();

        void placeOrder(String orderId, String payload) {
            orders.put(orderId, payload);                                 // business write
            outbox.add(new Event(UUID.randomUUID().toString(), orderId, "OrderPlaced", payload));   // same transaction
        }
    }

    /** Relay: publish then mark; crashing between the two republishes the event next run. */
    static class OutboxRelay {
        private final ProducerDb db;
        private final List<Event> broker;
        private final boolean crashBeforeMark;

        OutboxRelay(ProducerDb db, List<Event> broker, boolean crashBeforeMark) {
            this.db = db; this.broker = broker; this.crashBeforeMark = crashBeforeMark;
        }

        void run() {
            for (Event e : db.outbox) {
                if (db.sent.contains(e.eventId())) continue;
                broker.add(e);                                             // publish (at-least-once)
                if (crashBeforeMark) return;                               // simulated crash: not marked sent
                db.sent.add(e.eventId());
            }
        }
    }

    /** Consumer DB: side effect and dedupe key in one transaction; unique key = idempotency. */
    static class ConsumerDb {
        final Map<String, Integer> ledger = new HashMap<>();              // aggregateId -> applied count
        final Set<String> processedEvents = new HashSet<>();

        /** Returns false when the event was already applied (unique-constraint violation in a real DB). */
        boolean apply(Event e) {
            if (!processedEvents.add(e.eventId())) return false;         // key first, same transaction
            ledger.merge(e.aggregateId(), 1, Integer::sum);
            return true;
        }
    }

    /** Retry classification: only transient failures earn another attempt. */
    static boolean retryable(Throwable t) {
        return t instanceof java.util.concurrent.TimeoutException
            || (t instanceof IllegalStateException && t.getMessage() != null && t.getMessage().contains("lock"));
    }

    static long backoffMillis(int attempt, long baseMs, long capMs, Random jitter) {
        long exp = Math.min(capMs, baseMs * (1L << Math.min(attempt, 20)));
        return exp / 2 + (long) (jitter.nextDouble() * exp / 2);          // "equal jitter"
    }
}
```

**Time** O(1) per event · **Space** O(events + keys)

> [!question] Spot the bug
> A colleague moves `processedEvents.add` to *after* `ledger.merge` "so failed events can be retried". Which crash now produces a double-applied ledger line, and what is the correct way to allow retries without reopening the gap?

## Failure modes

> [!warning] Where reliability quietly breaks
> - **Publishing inside `@Transactional` without an outbox**: `KafkaTemplate.send` runs before the commit; a rollback leaves a phantom event, a crash after commit leaves a missing one ([[@Transactional Internals]]).
> - **Dedupe key written outside the side effect's transaction**, or on the broker's message id instead of a producer id.
> - **Retrying everything**: a poison message burns the retry budget and blocks the partition or group; classify.
> - **Unbounded retries with no dead letter**: the consumer loops forever and lag climbs, the symptom of your rebalancing incident ([[Rebalancing Protocols]]).
> - **Retry topics or a DLQ on an ordered stream**: later events overtake the retried one; decide per topic whether order or throughput wins.
> - **A constant ordering key** ("for safety"): one partition, one consumer, no parallelism.
> - **Outbox relay without `SKIP LOCKED`** or a leader: two relay instances publish everything twice (the consumer survives it, the broker bill does not).
> - **Outbox never pruned**: the table grows without limit; delete or archive sent rows.
> - **Trusting "exactly-once" on the box**: Kafka's is Kafka-to-Kafka, FIFO's is send-side; your database write is yours.

## How it shows up at work

Three of your production changes are these patterns by name. The NSDL publish-retry work was retry classification plus a dead letter with alerts; the duplicate-callback handling in the Lambda is the idempotent consumer with the NSDL reference id as the key; the ledger's bulk sync with rate limiting is bounded retry with backoff inside the poll budget. The outbox is the one to be able to describe even if no service has it yet: "where do you publish `OrderPlaced` today, before or after the commit, and what happens on a crash in between?" is the question that separates knowing the term from knowing the gap. The move to Redis Streams changes none of this — it only moves the retry counter into the pending list and makes you write the reaper.

## Interview questions

1. **What is the dual-write problem?** A DB write and a publish cannot share a transaction, so a crash between them loses or fabricates an event; the outbox puts the event in the same transaction and relays it afterwards.
2. **Poll-based outbox vs CDC?** Polling is simple and adds latency and DB load; CDC (Debezium) reads the WAL with near-zero latency but is more infrastructure. Both are at-least-once.
3. **How do you make a consumer idempotent?** Producer-assigned event id stored atomically with the side effect under a unique constraint, or claimed first in Redis for non-transactional side effects; or a state machine that ignores already-applied transitions.
4. **Which exceptions do you retry?** Transient ones — timeouts, 5xx, lock contention; never deserialisation or validation errors; those go to the dead letter immediately.
5. **Why jitter?** Without it every consumer that failed at the same moment retries at the same moment and re-creates the overload.
6. **How do retries interact with ordering?** Non-blocking retries (retry topics, DLQ on FIFO) reorder; blocking retries preserve order but must fit the poll or lease budget.
7. **What does "exactly-once" mean in practice?** Effectively-once: at-least-once delivery plus idempotent processing; broker-level exactly-once covers only the broker's own boundary.
8. **What is your accounting method?** For every hop: can it lose, duplicate, reorder — and which pattern handles it; the table is the design review.

## Related
### Prerequisites
- [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]
- [[Delivery Semantics & Exactly-Once in Kafka]]
### Builds on this
- [[Spring Kafka Error Handling, Retries & DLT]]
- [[Visibility Timeout, DLQ & Redrive]]
- [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
- [[Kafka Transactions & Idempotent Producer]]
### Background
- [[@Transactional Internals]]
- [[Rebalancing Protocols]]
### Questions that use it
- [[Kafka Interview Questions]]
- [[SQS Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the outbox and the idempotent consumer on a whiteboard
- [ ] I can name when NOT to use non-blocking retries
- [ ] I can fill the lost / duplicated / reordered table for one of my pipelines
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our services publish inside the transaction today, and which events would an outbox protect first?
- [ ] For the Redis Streams plan: who owns the pending-list reaper and the dead-letter stream?

Sources:
- https://docs.spring.io/spring-kafka/reference/kafka/annotation-error-handling.html
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html
- https://redis.io/docs/latest/develop/data-types/streams/
