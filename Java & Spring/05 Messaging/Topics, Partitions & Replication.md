---
title: Topics, Partitions & Replication
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Kafka partitions, ISR, In-sync replicas]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "A topic is a name; a partition is the real unit of ordering, parallelism and placement; replication with the ISR and high watermark is what turns 'acknowledged' into 'durable' — and partition count is the one decision you cannot undo."
related: ["[[Kafka Architecture]]", "[[Kafka Producers]]", "[[Kafka Consumers & Consumer Groups]]", "[[Retention, Compaction & Log Segments]]", "[[Kafka Operations — Lag, Hot Partitions & Monitoring]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Topics, Partitions & Replication

> [!abstract] In one sentence
> A partition is an append-only, replicated sequence of offsets; all ordering, parallelism, placement and durability guarantees in Kafka are per partition, and the ISR plus high watermark define exactly which acknowledged records survive a leader failover.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> With RF 3, `acks=all` and `min.insync.replicas=2`, a record is acknowledged while only two replicas have it. The leader and that one follower both die. Is the record lost, and can a consumer ever have seen it?

## Definition

A **topic** is a logical name with configuration (partition count, replication factor, retention, cleanup policy). It is split into **partitions**, numbered from 0; each partition is an ordered, immutable log where every record has an **offset** that increases by one per record and never repeats. Each partition has **replication factor** copies on different brokers; one is the **leader**, the rest **followers**. The **ISR** (in-sync replicas) is the subset of replicas caught up to the leader within `replica.lag.time.max.ms`. The **high watermark** (HW) is the highest offset replicated to every ISR member; the **log end offset** (LEO) is the leader's last written offset.

## Problem solved

Ordering across a whole topic would serialise every write through one broker. Kafka relaxes ordering to *per key* (same key → same partition → ordered) and uses partitions as the unit of everything else: a partition is what a producer batch targets, what one consumer in a group owns, what gets replicated, what gets moved between brokers. Replication with an explicit ISR lets you choose, per topic, how many copies must exist before a write is acknowledged — a durability dial that does not slow unrelated partitions.

## How it works

A topic with three partitions, drawn as partition × offset. Each row is an independent log; a key always hashes to the same row.

> [!example] Topic ledger.transactions, 3 partitions
> ![[Topics, Partitions & Replication — Topic ledger.transactions, 3 partitions.excalidraw]]
> [[Topics, Partitions & Replication — Topic ledger.transactions, 3 partitions.excalidraw|Open in Excalidraw]] — amber = log end offset of each partition; partitions fill at different rates

%% excalidraw-spec
{"kind": "grid", "title": "Topic ledger.transactions, 3 partitions", "col_labels": ["", "0", "1", "2", "3", "4", "5"], "row_labels": ["", "P0", "P1", "P2"], "rows": [ [0, 0, 0, 0, 0, 0, 0], [0, 1, 1, 1, 1, 1, 0], [0, 1, 1, 1, 0, 0, 0], [0, 1, 1, 1, 1, 1, 1] ], "highlight": [ [1, 5], [2, 3], [3, 6] ], "caption": "amber = log end offset of each partition; partitions fill at different rates"}
%%

Replication for one partition: three replicas, the ISR is the subset the leader waits for.

> [!example] Partition P0 replicas, RF 3
> ![[Topics, Partitions & Replication — Partition P0 replicas, RF 3.excalidraw]]
> [[Topics, Partitions & Replication — Partition P0 replicas, RF 3.excalidraw|Open in Excalidraw]] — ISR = {B1, B3}; B2 lagging beyond replica.lag.time.max.ms; HW = 12 only if B2 is out of ISR, else 9

%% excalidraw-spec
{"kind": "array", "title": "Partition P0 replicas, RF 3", "values": ["B1 leader LEO=12", "B3 follower LEO=12", "B2 follower LEO=9"], "pointers": {"HW": 1}, "highlight": [0, 1], "caption": "ISR = {B1, B3}; B2 lagging beyond replica.lag.time.max.ms; HW = 12 only if B2 is out of ISR, else 9"}
%%

```mermaid
sequenceDiagram
    participant P as Producer
    participant L as Leader (B1)
    participant F1 as Follower (B3)
    participant F2 as Follower (B2)
    P->>L: Produce batch, acks=all
    L->>L: append, LEO=12
    F1->>L: Fetch from 11
    L-->>F1: records 11..12
    F2->>L: Fetch from 8 (slow)
    L-->>F2: records 8..12
    Note over L,F1: ISR={B1,B3} once B2 falls behind 30 s
    L->>L: HW = min LEO over ISR = 12
    L-->>P: ack (offset 12)
```

1. **Partition choice** is the producer's: `murmur2(key) % numPartitions` for keyed records, sticky-per-batch for null keys. The broker never reassigns a record. See [[Kafka Producers]].
2. **Acknowledgement.** With `acks=all` the leader responds only when every ISR member has the batch *and* the ISR size ≥ `min.insync.replicas`; otherwise `NotEnoughReplicasException` and the producer retries until `delivery.timeout.ms`.
3. **ISR membership** is managed by the leader and recorded through the controller. A follower rejoins the ISR by catching up to the HW. Kafka 4.0 previewed KIP-966 "eligible leader replicas", which tracks replicas that are safe to elect even when they have left the ISR; its later status is unverified.
4. **Failover.** The controller picks a new leader from the ISR (never from outside it unless `unclean.leader.election.enable=true`). Consumers can only have read below the HW, so a clean failover never exposes then loses a record. The predict-question answer: with `min.insync.replicas=2` the record was on two replicas; if *both* die, the third is outside the ISR and the partition goes offline rather than electing it. Nothing acknowledged is served and then lost; availability is sacrificed instead.
5. **Partition count** can be increased but never decreased, and increasing it changes `hash % n` for every key — ordering per key is broken at the moment of the change. Plan it once: target throughput per partition (tens of MB/s is normal), consumer parallelism you will ever need, and keep it a multiple of the expected consumer count.
6. **Placement.** MSK spreads replicas across AZs (rack-aware). A reassignment (`kafka-reassign-partitions`) is a data copy and a throttle candidate.

## Configuration that matters

| Property | Scope | Default | Choose | Why |
|---|---|---|---|---|
| `partitions` | topic | broker `num.partitions` (1) | 6–12 for service topics, more for firehoses | Max consumer parallelism; cannot shrink |
| `replication.factor` | topic | broker default (1; MSK 3) | 3 | Survive one AZ |
| `min.insync.replicas` | topic/broker | 1 | 2 | With `acks=all`, 2 copies before ack |
| `unclean.leader.election.enable` | topic/broker | false | false | Never elect a stale replica for money topics |
| `replica.lag.time.max.ms` | broker | 30000 | default | ISR eviction threshold |
| `retention.ms` | topic | 604800000 (7 d) | per topic | See [[Retention, Compaction & Log Segments]] |
| `cleanup.policy` | topic | delete | `compact` for keyed state | Latest value per key |
| `max.message.bytes` | topic | 1048588 | default | Larger → claim check in S3 |
| `segment.bytes` | topic | 1073741824 | default | Segment roll size |

## Code

A compiling model of the ISR / high-watermark rule, so you can reason about which offsets are "safe".

```java
import java.util.*;

record Replica(int brokerId, long logEndOffset, long lastCaughtUpMs) {}

class IsrModel {
    private final long lagMaxMs;
    IsrModel(long lagMaxMs) { this.lagMaxMs = lagMaxMs; }

    List<Replica> isr(List<Replica> replicas, long nowMs) {
        List<Replica> in = new ArrayList<>();
        for (Replica r : replicas) {
            if (nowMs - r.lastCaughtUpMs() <= lagMaxMs) in.add(r);
        }
        return in;
    }

    /** High watermark = smallest LEO among in-sync replicas. Consumers read below this. */
    long highWatermark(List<Replica> isr) {
        long hw = Long.MAX_VALUE;
        for (Replica r : isr) hw = Math.min(hw, r.logEndOffset());
        return hw == Long.MAX_VALUE ? 0 : hw;
    }

    boolean canAcknowledge(List<Replica> isr, int minInsyncReplicas) {
        return isr.size() >= minInsyncReplicas;
    }
}
```

**Time** O(replicas) · **Space** O(1)

> [!example] Spot the bug
> A topic is created with RF 3 and `min.insync.replicas=3`. What happens during a single-broker rolling restart on MSK? Every partition with a replica on the restarting broker refuses writes (`NotEnoughReplicas`) for the whole restart. `min.insync.replicas` must be RF − 1 for rolling upgrades to be invisible.

## Failure modes

> [!warning] Where partitions and replicas hurt
> - **Under-replicated partitions during a slow disk.** ISR shrinks to 2, still ≥ `min.insync.replicas`, writes continue — but you are one failure from an outage. Alert on `UnderReplicatedPartitions > 0` for more than a few minutes.
> - **Repartitioning a keyed topic.** Adding partitions silently breaks per-key ordering for in-flight keys; do it with a drained consumer or accept it on non-ordered topics only.
> - **Hot partition.** One large tenant key saturates one leader and one consumer. Covered in [[Kafka Operations — Lag, Hot Partitions & Monitoring]].
> - **RF 1 topics from auto-creation.** A broker restart makes them offline; a disk loss makes them gone.

## How it shows up at work

On the ledger service's bulk transaction sync, the partition key decides correctness: keying by account id keeps one account's transactions ordered on one partition, so a consumer can apply them in sequence while other accounts proceed in parallel. The rate limiting you added on that path interacts with partitions in an obvious way once you see it — rate-limit per consumer (per partition set), not per process, or the busiest partition starves. On MSK the topic defaults (RF 3, `min.insync.replicas=2`) are good; the thing to check after the migration is that every topic created by hand on Confluent was recreated with the same partition count, since a different count re-maps every key.

## Interview questions

1. **Why can you add partitions but not remove them?** Offsets are per partition and consumers have committed them; removing a partition would orphan records and offsets. Adding also re-maps `hash % n`, breaking key order at that instant.
2. **What exactly does `acks=all` wait for?** Every replica currently in the ISR, and the ISR must be at least `min.insync.replicas` large. It does not wait for all RF replicas.
3. **Difference between LEO and HW?** LEO = last offset written on a replica; HW = min LEO across the ISR; consumers see only up to HW.
4. **How many partitions should a topic have?** Enough for target throughput at tens of MB/s per partition and for the maximum consumer parallelism; a multiple of expected consumer count; not thousands per broker without reason.
5. **What does `unclean.leader.election.enable=true` buy and cost?** Availability when the whole ISR is gone, at the cost of losing acknowledged records that only the dead ISR had.
6. **Can two partitions of the same topic have the same offset?** Yes — offsets are per partition; the identity of a record is (topic, partition, offset).
7. **How does rack awareness help on MSK?** Replicas spread across AZs, so an AZ loss leaves ≥ 2 replicas; `client.rack` lets consumers fetch from a same-AZ follower to cut cross-AZ transfer.

## Related
### Prerequisites
- [[Kafka Architecture]]
### Builds on this
- [[Kafka Producers]]
- [[Kafka Consumers & Consumer Groups]]
- [[Retention, Compaction & Log Segments]]
- [[Kafka Storage Internals]]
- [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the ISR / high-watermark rule on a whiteboard
- [ ] I can name when NOT to use it (when per-key order does not matter)
- [ ] I can size partitions for a given throughput and consumer count
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What is the current status of KIP-966 eligible leader replicas in 4.4?
- [ ] Which of our topics still have a partition count that is not a multiple of the consumer replica count?

Sources:
- https://kafka.apache.org/blog/2025/03/18/apache-kafka-4.0.0-release-announcement/
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-966%3A+Eligible+Leader+Replicas
