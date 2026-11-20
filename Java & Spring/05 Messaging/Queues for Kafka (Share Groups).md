---
title: Queues for Kafka (Share Groups)
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Share groups, KIP-932, KafkaShareConsumer, Kafka queues]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "Share groups (KIP-932) let many consumers read the same partition concurrently with per-record acquisition locks, acknowledgements and delivery counts — SQS-style queue semantics on a Kafka topic — early access in 4.0, preview in 4.1, production-ready in 4.2, with a dead-letter queue in 4.4."
related: ["[[Kafka Consumers & Consumer Groups]]", "[[Rebalancing Protocols]]", "[[KRaft & Kafka 4.x]]", "[[Visibility Timeout, DLQ & Redrive]]", "[[Kafka vs SQS vs RabbitMQ vs Redis Streams]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Queues for Kafka (Share Groups)

> [!abstract] In one sentence
> A share group decouples consumer count from partition count: every member can fetch from every partition, each fetched record is locked for that member for `share.record.lock.duration.ms`, and the member must acknowledge it (accept, release or reject) — so Kafka gains the work-queue semantics of SQS without giving up the log.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A topic has 6 partitions and a burst of slow, independent jobs lands on it. With a consumer group you can run at most 6 useful consumers. What has to change on the broker for 30 consumers to share those 6 partitions safely, and what ordering guarantee do you lose?

## Definition

A **share group** is a new group type (KIP-932) alongside consumer groups. Members use `KafkaShareConsumer` and the broker's **share coordinator** tracks, per partition, a **share-partition state**: a start offset, and for every in-flight record its state (Available, Acquired, Acknowledged, Archived) and **delivery count**. Fetching a record *acquires* it for one member for a lock duration; the member then acknowledges with `ACCEPT` (done), `RELEASE` (make available again), `REJECT` (archive, never redeliver) or, from 4.2, `RENEW` (KIP-1222, extend the lock). Records whose delivery count exceeds `share.delivery.attempt.limit` are archived; from 4.4 they can instead be copied to a **dead-letter topic** (KIP-1191).

## Problem solved

Consumer groups give ordered, partition-exclusive consumption, which is right for stream processing and wrong for a bag of independent, variable-cost jobs: parallelism is capped by partition count, one slow record blocks the whole partition behind it, and "retry this one message later" means either blocking or a retry-topic dance ([[Spring Kafka Error Handling, Retries & DLT]]). Teams solved this by putting SQS or RabbitMQ next to Kafka. Share groups put the queue semantics on the broker, so the same topic can be consumed as a stream by one application and as a work queue by another.

## How it works

```mermaid
sequenceDiagram
    participant M as Share consumer (member)
    participant B as Broker (share partition leader)
    participant S as Share coordinator
    M->>B: ShareFetch(group, partitions)
    B->>B: acquire next Available records<br/>for M, lock = 30 s, deliveryCount++
    B-->>M: records with acquisition info
    M->>M: process each record
    M->>B: ShareAcknowledge(ACCEPT o1, RELEASE o2, REJECT o3)
    B->>S: persist state: o1 ACKED, o2 AVAILABLE, o3 ARCHIVED
    S-->>B: ok
    Note over M,B: lock expiry without ack = record<br/>becomes Available again (like SQS visibility)
```

1. **Membership without assignment ownership.** Members heartbeat with the group coordinator (the KIP-848 machinery, see [[Rebalancing Protocols]]), and the coordinator *does* assign partitions, but the assignment is non-exclusive: several members may be assigned the same partition and fetch from it concurrently. Adding a member never stops the others.
2. **Acquisition.** The share-partition leader (the broker leading the data partition) hands out contiguous batches of Available records to whichever member fetches, marks them Acquired with an expiry, and increments the delivery count. The lock is per record, not per partition.
3. **Acknowledgement.** Implicit mode: records are accepted when the next `poll()` happens (like SQS auto-delete, dangerous). Explicit mode: `consumer.acknowledge(record, AcknowledgeType.ACCEPT|RELEASE|REJECT)` followed by `commitSync()`/`commitAsync()`. The acknowledgement is sent on the next fetch or on commit.
4. **Lock expiry.** An unacknowledged record becomes Available again after `share.record.lock.duration.ms` (default 30 s) and will be redelivered, possibly to a different member — the same shape as SQS visibility timeout in [[Visibility Timeout, DLQ & Redrive]]. 4.2's `RENEW` lets a slow member extend the lock instead of losing the record.
5. **Delivery limit and DLQ.** After `share.delivery.attempt.limit` (default 5) deliveries the record is Archived. In 4.4, KIP-1191 lets the group route such records to a dead-letter topic so they are not silently dropped.
6. **State durability.** Share-partition state lives in the internal `__share_group_state` topic managed by the share coordinator; it is durable across broker restarts and the start offset moves forward as the oldest in-flight window is fully acknowledged (`share.partition.max.record.locks` bounds the window, default 200 per partition).
7. **Ordering.** None across members: two members can process records 10 and 11 of the same partition concurrently. Within a single member, records arrive in offset order. Delivery is at-least-once; idempotent handlers remain mandatory.

Prediction answer: the broker must track per-record state (locks, delivery counts) instead of one committed offset per partition, and you lose per-partition ordering. The in-flight window for one partition with six records acquired by three members:

> [!example] Share partition P2: six in-flight records, three members
> ![[Queues for Kafka (Share Groups) — Share partition P2- six in-flight records, three members.excalidraw]]
> [[Queues for Kafka (Share Groups) — Share partition P2- six in-flight records, three members.excalidraw|Open in Excalidraw]] — o43 was released or its lock expired and waits for any member; o45 hit the delivery limit and goes to the DLQ in 4.4; start offset is still 41

%% excalidraw-spec
{"kind": "graph", "title": "Share partition P2: six in-flight records, three members", "directed": true, "nodes": [{"id": "m1", "label": "member A", "level": 0}, {"id": "m2", "label": "member B", "level": 0}, {"id": "m3", "label": "member C", "level": 0}, {"id": "o40", "label": "o40 ACKED", "level": 1}, {"id": "o41", "label": "o41 ACQUIRED dc=1", "level": 1}, {"id": "o42", "label": "o42 ACQUIRED dc=2", "level": 1}, {"id": "o43", "label": "o43 AVAILABLE dc=1", "level": 1}, {"id": "o44", "label": "o44 ACQUIRED dc=1", "level": 1}, {"id": "o45", "label": "o45 ARCHIVED dc=5", "level": 1}], "edges": [ ["m1", "o41", "lock 30s"], ["m2", "o42", "redelivered"], ["m3", "o44", "lock 30s"] ], "highlight_nodes": ["o43", "o45"], "caption": "o43 was released or its lock expired and waits for any member; o45 hit the delivery limit and goes to the DLQ in 4.4; start offset is still 41"}
%%

## Configuration that matters

| Property | Where | Default | Choose | Why |
|---|---|---|---|---|
| `group.coordinator.rebalance.protocols` | broker | `classic,consumer` | add `share` | Enables share groups (needed through 4.1; check 4.2+ defaults for your version) |
| `share.record.lock.duration.ms` (group: `share.record.lock.duration.ms`) | broker/group | 30000 | ≥ 2 × worst-case handler time, or use `RENEW` | Lock expiry = redelivery |
| `share.delivery.attempt.limit` | broker | 5 | 3–5 | Poison-message cut-off |
| `share.partition.max.record.locks` | broker | 200 | 200–1000 | In-flight window per partition; bounds memory |
| `share.auto.offset.reset` (group) | group | latest | `earliest` for backlog workers | Where a new group starts |
| `share.acknowledgement.mode` | client | implicit | `explicit` | Never auto-accept work you may have failed |
| `max.poll.records` | client | 500 | 10–50 for slow jobs | Smaller acquisitions = fairer sharing |
| `group.protocol` | client | — | n/a | `KafkaShareConsumer` is its own client; consumer groups are unaffected |
| DLQ (KIP-1191, 4.4) | group | off | a `<topic>.dlq` with retention | Archived records become inspectable |

Group-level settings are changed with `kafka-configs.sh --entity-type groups --entity-name <group>`.

## Code

The client API (Kafka clients ≥ 4.2 for production use):

```java
// snippet
Properties p = new Properties();
p.put("bootstrap.servers", "msk-broker:9098");
p.put("group.id", "nsdl-callback-workers");
p.put("share.acknowledgement.mode", "explicit");
p.put("key.deserializer", StringDeserializer.class.getName());
p.put("value.deserializer", StringDeserializer.class.getName());
try (KafkaShareConsumer<String, String> consumer = new KafkaShareConsumer<>(p)) {
    consumer.subscribe(List.of("nsdl-callbacks"));
    while (running) {
        ConsumerRecords<String, String> records = consumer.poll(Duration.ofSeconds(1));
        for (ConsumerRecord<String, String> r : records) {
            try {
                handle(r);
                consumer.acknowledge(r, AcknowledgeType.ACCEPT);
            } catch (TransientException e) {
                consumer.acknowledge(r, AcknowledgeType.RELEASE);   // someone else, later
            } catch (PoisonException e) {
                consumer.acknowledge(r, AcknowledgeType.REJECT);    // archive / DLQ
            }
        }
        consumer.commitSync();                                      // ships the acknowledgements
    }
}
```

Spring Kafka 4.0 added a `ShareKafkaMessageListenerContainer` and `@KafkaListener(containerFactory = "shareKafkaListenerContainerFactory")` support; the acknowledgement vocabulary is the same.

The broker-side state machine, in compiling Java — this is what you must be able to reason about when a record is "stuck":

```java
import java.util.*;

/** Per-partition share state: records move Available -> Acquired -> (Acked | Available | Archived). */
class SharePartition {
    enum State { AVAILABLE, ACQUIRED, ACKED, ARCHIVED }
    record Slot(long offset, State state, String owner, long lockExpiresAt, int deliveryCount) {}

    final long lockMs, attemptLimit;
    final TreeMap<Long, Slot> inFlight = new TreeMap<>();
    final List<Long> deadLetter = new ArrayList<>();
    long nextToAcquire;                                 // offsets >= this have never been fetched

    SharePartition(long startOffset, long lockMs, long attemptLimit) {
        this.nextToAcquire = startOffset; this.lockMs = lockMs; this.attemptLimit = attemptLimit;
    }

    /** Member fetches: expired locks are reclaimed, then up to `max` Available or fresh records are locked. */
    List<Long> acquire(String member, int max, long now) {
        for (var e : inFlight.entrySet()) {              // lock expiry = release, like SQS visibility
            Slot s = e.getValue();
            if (s.state() == State.ACQUIRED && s.lockExpiresAt() <= now)
                e.setValue(new Slot(s.offset(), State.AVAILABLE, null, 0, s.deliveryCount()));
        }
        List<Long> got = new ArrayList<>();
        for (var e : inFlight.entrySet()) {              // first, previously released records
            if (got.size() == max) break;
            Slot s = e.getValue();
            if (s.state() == State.AVAILABLE) got.add(lock(s, member, now));
        }
        while (got.size() < max) {                       // then fresh offsets from the log
            Slot fresh = new Slot(nextToAcquire++, State.AVAILABLE, null, 0, 0);
            inFlight.put(fresh.offset(), fresh);
            got.add(lock(fresh, member, now));
        }
        return got;
    }

    private long lock(Slot s, String member, long now) {
        int dc = s.deliveryCount() + 1;
        if (dc > attemptLimit) {                         // KIP-1191: to the DLQ instead of silent archive
            inFlight.put(s.offset(), new Slot(s.offset(), State.ARCHIVED, null, 0, dc));
            deadLetter.add(s.offset());
            return -1;
        }
        inFlight.put(s.offset(), new Slot(s.offset(), State.ACQUIRED, member, now + lockMs, dc));
        return s.offset();
    }

    void acknowledge(long offset, String member, String type) {
        Slot s = inFlight.get(offset);
        if (s == null || s.state() != State.ACQUIRED || !member.equals(s.owner())) return;  // lost the lock
        State next = switch (type) { case "ACCEPT" -> State.ACKED; case "REJECT" -> State.ARCHIVED; default -> State.AVAILABLE; };
        inFlight.put(offset, new Slot(offset, next, null, 0, s.deliveryCount()));
        while (!inFlight.isEmpty()) {                    // advance the start offset past the settled prefix
            Slot head = inFlight.firstEntry().getValue();
            if (head.state() == State.ACKED || head.state() == State.ARCHIVED) inFlight.pollFirstEntry(); else break;
        }
    }
}
```

**Time** O(in-flight window) per fetch · **Space** O(`share.partition.max.record.locks`)

## Failure modes

> [!warning] Share-group pitfalls
> - **Implicit acknowledgement** accepts everything you polled the moment you poll again, including records whose handler threw. Use explicit mode for anything that matters.
> - **Lock shorter than the job** = the record is redelivered to another member while you are still processing it; you get duplicates with no error. Size the lock or `RENEW` (4.2+).
> - **Treating share groups as ordered.** Only a single member sees offset order; the group as a whole does not. Anything keyed and order-sensitive stays on consumer groups.
> - **Running share groups on a 4.0/4.1 cluster in production.** Early access and preview respectively; 4.2 is the first production-ready release, and MSK exposure lags the Apache release.
> - **Lag is not one number.** There is no committed offset; monitor the start offset, the in-flight count and the archived/DLQ rate instead ([[Kafka Operations — Lag, Hot Partitions & Monitoring]]).
> - **Poison records before 4.4 vanish.** Archived means gone from the group's view; without KIP-1191 you need your own REJECT-to-topic handling.

## How it shows up at work

Your NSDL S2S callback path is the textbook share-group use case: independent, retry-prone, variable-latency jobs for which you chose SQS + Lambda precisely because consumer groups could not give per-message retries and unbounded parallelism. When MSK ships a 4.2+ runtime with share groups, the comparison to make in an interview is: SQS gives visibility timeout, `maxReceiveCount` and a DLQ; share groups give lock duration, `share.delivery.attempt.limit` and (4.4) a DLQ topic — the same three knobs, on the log you already run, with retention and replay for free. The counter-argument you should also give: Lambda's event source mapping, IAM-native access and zero broker ops still favour SQS for the callback workload; the planned Redis Streams move is a third option with consumer groups and `XAUTOCLAIM` as its lock-expiry mechanism. See [[Kafka vs SQS vs RabbitMQ vs Redis Streams]].

## Interview questions

1. **What is a share group?** A Kafka group type where members fetch records from shared partitions under per-record locks and acknowledge each record; queue semantics on a topic.
2. **How is it different from a consumer group?** No exclusive partition ownership, no committed offset, no ordering across members; parallelism is not capped by partitions.
3. **What are the acknowledgement types?** `ACCEPT`, `RELEASE`, `REJECT`, and from 4.2 `RENEW` to extend the lock.
4. **What happens when a lock expires?** The record becomes Available and is redelivered with an incremented delivery count; after the attempt limit it is archived or (4.4) dead-lettered.
5. **Which Kafka versions?** Early access 4.0, preview 4.1, production-ready 4.2, share-group DLQ in 4.4.
6. **What is the SQS analogue of the lock duration?** Visibility timeout; `share.delivery.attempt.limit` ≈ `maxReceiveCount`.
7. **Where is share-group state stored?** In the `__share_group_state` internal topic via the share coordinator, durable across restarts.
8. **When would you still choose a consumer group?** Keyed ordering, stream processing, exactly-once with transactions — none of which share groups provide.

## Related
### Prerequisites
- [[Kafka Consumers & Consumer Groups]]
- [[KRaft & Kafka 4.x]]
### Builds on this
- [[Rebalancing Protocols]]
- [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]
- [[Visibility Timeout, DLQ & Redrive]]
- [[Spring Kafka Error Handling, Retries & DLT]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the record state machine (Available → Acquired → Acked/Available/Archived) on a whiteboard
- [ ] I can name when NOT to use share groups (ordering, EOS)
- [ ] I can map lock duration / attempt limit / DLQ to their SQS equivalents
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which MSK runtime first exposes share groups as production-ready, and is `share` enabled in `group.coordinator.rebalance.protocols` there?
- [ ] Would the NSDL callback workers be simpler on a share group than on SQS + Lambda, or does the Lambda scaling model still win?

Sources:
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-932%3A+Queues+for+Kafka
- https://kafka.apache.org/blog/2025/03/18/apache-kafka-4.0.0-release-announcement/
- https://kafka.apache.org/blog/2026/02/17/apache-kafka-4.2.0-release-announcement/
- https://kafka.apache.org/blog/2026/10/22/apache-kafka-4.4.0-release-announcement/
