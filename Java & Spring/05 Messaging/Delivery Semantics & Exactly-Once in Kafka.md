---
title: Delivery Semantics & Exactly-Once in Kafka
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [At-least-once, At-most-once, Exactly-once, EOS]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "Delivery semantics are the product of two independent choices — how the producer retries and when the consumer commits — and Kafka's exactly-once is real but bounded: idempotent producers remove retry duplicates, transactions make produce+commit atomic inside Kafka, and anything outside Kafka still needs an idempotent consumer."
related: ["[[Kafka Producers]]", "[[Offsets & Commit Strategies]]", "[[Kafka Transactions & Idempotent Producer]]", "[[Messaging Reliability Patterns]]", "[[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Delivery Semantics & Exactly-Once in Kafka

> [!abstract] In one sentence
> At-most-once commits before it processes, at-least-once processes before it commits, and exactly-once is at-least-once plus a way to make the duplicate a no-op — inside Kafka via idempotent producers and transactions, outside Kafka via an idempotency key your consumer checks.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A Spring listener reads a Kafka record, inserts a row in Postgres, and the container commits the offset. Which of "exactly-once" settings on the producer or consumer stops the row being inserted twice after a crash between the insert and the commit? (Hint: none of them.)

## Definition

**At-most-once**: a record may be lost but never processed twice (commit, then process; or `acks=0`). **At-least-once**: never lost, may be processed twice (process, then commit; `acks=all` with retries). **Exactly-once semantics (EOS)**: the *effect* of each record happens once. Kafka provides EOS for the Kafka-to-Kafka path: the **idempotent producer** (PID + sequence numbers) de-duplicates retries, and **transactions** (`transactional.id`, `read_committed`) make a batch of produces plus offset commits atomic. For effects outside Kafka — a database row, an HTTP call — EOS is built by you with an **idempotent consumer**.

## Problem solved

Networks lose acknowledgements, not just messages. A producer that got no ack must retry, and without de-duplication the retry is a second copy. A consumer that crashed after acting but before committing must re-read, and without idempotence the re-read is a second action. Every "we saw a duplicate payment event" incident is one of these two windows.

## How it works

```mermaid
flowchart LR
    subgraph prod["Producer side"]
        p1["acks=0"] -->|"may lose"| pa["at-most-once"]
        p2["acks=all, retries"] -->|"may duplicate"| pb["at-least-once"]
        p3["acks=all + idempotence"] -->|"no dup in Kafka"| pc["exactly-once append"]
    end
    subgraph cons["Consumer side"]
        c1["commit then process"] --> ca["at-most-once"]
        c2["process then commit"] --> cb["at-least-once"]
        c3["process + commit atomically"] --> cc["exactly-once"]
    end
    pc --> t["Kafka transaction:<br/>produce + sendOffsetsToTransaction"]
    cb --> idem["idempotent consumer:<br/>dedupe key in the DB"]
    t --> cc
    idem --> cc
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Delivery Semantics & Exactly-Once in Kafka — How it works.excalidraw]]
> [[Delivery Semantics & Exactly-Once in Kafka — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Producer retries.** With `enable.idempotence=true` each batch carries (producer id, epoch, sequence). The broker keeps the last five sequences per partition; a re-sent batch with a known sequence is acknowledged without being appended. Scope: one producer session, one partition. A producer restart gets a new PID, so a batch retried across restarts *can* duplicate — that is what the outbox pattern and transactions address.
2. **Kafka transactions.** `initTransactions()` registers a `transactional.id` with the transaction coordinator and fences older instances with the same id. `beginTransaction()` … `send()`s … `sendOffsetsToTransaction()` … `commitTransaction()` writes a commit marker to every touched partition. Consumers with `isolation.level=read_committed` never see records of an open or aborted transaction. Overhead: a coordinator round trip per commit, so batch many records per transaction (Kafka Streams does 100 ms by default).
3. **Consume-transform-produce** is the only pattern where Kafka alone gives end-to-end EOS: input offsets and output records are in one transaction. See [[Kafka Transactions & Idempotent Producer]].
4. **External side effects.** Nothing in Kafka can make an insert in Postgres atomic with an offset commit. Two working shapes: (a) store the processed record's key (or (topic, partition, offset)) in the *same* database transaction as the effect and skip on conflict; (b) make the effect naturally idempotent (upsert by business id). The committed offset becomes a performance hint, not a correctness boundary.
5. **At-most-once** is sometimes right: metrics, presence pings, anything where a late duplicate is worse than a gap.

Prediction answer: none. Idempotence and transactions protect Kafka's own log and offsets; the insert is outside. The fix is the dedupe key stored with the row.

## Configuration that matters

| Goal | Producer | Consumer / topic |
|---|---|---|
| At-most-once | `acks=0` or `acks=1` with `retries=0` | commit before process; `enable.auto.commit=true` and process after `poll()` returns next |
| At-least-once (the default you want) | `acks=all`, `enable.idempotence=true`, `delivery.timeout.ms` sized | process then commit; Spring `AckMode.RECORD`/`MANUAL_IMMEDIATE`; `min.insync.replicas=2` |
| Exactly-once Kafka → Kafka | `transactional.id`, `enable.idempotence=true` (implied) | `isolation.level=read_committed`; offsets via `sendOffsetsToTransaction` |
| Exactly-once Kafka → DB | at-least-once producer | idempotent consumer: unique key on (topic, partition, offset) or business id |
| `transaction.timeout.ms` | 60000 | must be < broker `transaction.max.timeout.ms` (15 min) |
| `transactional.id.expiration.ms` (broker) | 7 days | idle transactional ids are forgotten |

## Code

An idempotent-consumer dedupe store that compiles and demonstrates the "same transaction" idea with an in-memory stand-in. In production the `seen` set is a table with a unique constraint, written in the same JDBC transaction as the effect.

```java
import java.util.*;

record RecordId(String topic, int partition, long offset) {}

class IdempotentConsumer {
    private final Set<RecordId> seen = new HashSet<>();      // stand-in for a unique-indexed table
    private final List<String> effects = new ArrayList<>();  // stand-in for the real side effect

    /** Returns true if the effect ran, false if this delivery was a duplicate. */
    boolean handle(RecordId id, String payload) {
        if (!seen.add(id)) return false;                     // INSERT ... ON CONFLICT DO NOTHING; rowcount 0 → skip
        try {
            effects.add(payload);                            // the real work, same transaction as the insert above
            return true;
        } catch (RuntimeException e) {
            seen.remove(id);                                 // rollback undoes both
            throw e;
        }
    }

    int effectCount() { return effects.size(); }

    static void demo() {
        IdempotentConsumer c = new IdempotentConsumer();
        RecordId r = new RecordId("ledger.transactions", 2, 100L);
        c.handle(r, "credit 500");
        c.handle(r, "credit 500");                           // redelivered after a rebalance
        assert c.effectCount() == 1;
    }
}
```

**Time** O(1) per record · **Space** O(records within the dedupe window)

The Kafka-to-Kafka transactional loop, for reference:

```java
// snippet — kafka-clients
producer.initTransactions();
while (running) {
    ConsumerRecords<String, String> in = consumer.poll(Duration.ofMillis(200));
    if (in.isEmpty()) continue;
    producer.beginTransaction();
    try {
        for (ConsumerRecord<String, String> r : in)
            producer.send(new ProducerRecord<>("ledger.enriched", r.key(), enrich(r.value())));
        Map<TopicPartition, OffsetAndMetadata> offsets = nextOffsets(in);
        producer.sendOffsetsToTransaction(offsets, consumer.groupMetadata());
        producer.commitTransaction();
    } catch (ProducerFencedException | OutOfOrderSequenceException e) {
        throw e;                     // unrecoverable: another instance owns this transactional.id
    } catch (KafkaException e) {
        producer.abortTransaction(); // consumer position is reset by seeking back; records are reprocessed
    }
}
```

## Failure modes

> [!warning] Semantics pitfalls
> - **"We enabled idempotence, so no duplicates."** It removes *retry* duplicates within a producer session only; application-level re-sends (a retried HTTP request that publishes again) still duplicate. Use a business idempotency key in the record and in the consumer.
> - **Transactions without `read_committed` downstream** — the consumer happily reads aborted records.
> - **Too-small transactions.** One record per transaction costs a coordinator round trip each; throughput collapses. Batch.
> - **Dedupe key with no TTL.** The `seen` table grows forever; partition it by day or key it by business id with natural retention.
> - **Dedupe outside the DB transaction** (Redis `SETNX` then DB write) reintroduces the window: Redis says "new", the DB write fails, Redis still says "seen". Either store the key in the same DB transaction or clear the Redis key on failure and accept the race.
> - **`transactional.id` not unique per instance** → `ProducerFencedException` storms as instances fence each other.

## How it shows up at work

The NSDL publish path is at-least-once on both ends: retries with idempotence on the producer, process-then-commit on the consumer, and the "missed message" guard is the durable fallback when `delivery.timeout.ms` expires. Duplicates are therefore expected, and the ledger's bulk sync must be idempotent per transaction id — an upsert keyed by the NSDL transaction reference does it with no extra table. For SQS the same logic applies with a different mechanism (FIFO dedup within 5 minutes, or your own key on standard queues) — see [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]. Interviewers love "how do you get exactly-once?"; the strong answer is "at-least-once plus idempotent effects, and Kafka transactions only for Kafka-to-Kafka".

## Interview questions

1. **Define the three semantics in terms of commit order.** At-most-once: commit before process. At-least-once: process before commit. Exactly-once: process and commit atomically, or process idempotently.
2. **What does the idempotent producer guarantee and not guarantee?** No duplicate appends from retries within one producer session per partition; nothing across restarts or application-level re-sends.
3. **What is a Kafka transaction atomic over?** Produces to any number of partitions plus consumer offset commits, in one commit marker; visible atomically to `read_committed` readers.
4. **Can Kafka give exactly-once into a database?** Not by itself; the consumer must dedupe in the same DB transaction or make the write idempotent.
5. **What does `read_committed` cost?** Reads are capped at the last stable offset, so an open transaction delays everything behind it on that partition.
6. **How does `transactional.id` fencing work?** Each `initTransactions` bumps the producer epoch; the coordinator rejects writes from older epochs.
7. **When is at-most-once acceptable?** Metrics, heartbeats, best-effort notifications — where staleness beats duplication.

## Related
### Prerequisites
- [[Kafka Producers]]
- [[Offsets & Commit Strategies]]
### Builds on this
- [[Kafka Transactions & Idempotent Producer]]
- [[Messaging Reliability Patterns]]
- [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
- [[Spring Kafka Error Handling, Retries & DLT]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the two duplicate windows (producer retry, consumer re-read) on a whiteboard
- [ ] I can name when NOT to use Kafka transactions (external side effects)
- [ ] I can design an idempotent consumer with a unique key in the same DB transaction
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our consumers rely on a Redis dedupe key rather than a DB constraint, and what is their failure window?
- [ ] Do any of our Kafka-to-Kafka enrichers use transactions, or do they rely on downstream idempotence?

Sources:
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-98+-+Exactly+Once+Delivery+and+Transactional+Messaging
- https://www.confluent.io/blog/exactly-once-semantics-are-possible-heres-how-apache-kafka-does-it/
