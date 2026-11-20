---
title: Kafka Consumers & Consumer Groups
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [KafkaConsumer, Consumer group, poll loop]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "A consumer is a single-threaded poll loop that owns a set of partitions; a consumer group is the coordinator's way of splitting a topic's partitions across such loops — and every liveness, ordering and duplicate question comes back to what happens between two poll() calls."
related: ["[[Kafka Architecture]]", "[[Rebalancing Protocols]]", "[[Offsets & Commit Strategies]]", "[[Spring Kafka Essentials]]", "[[Kafka Operations — Lag, Hot Partitions & Monitoring]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Kafka Consumers & Consumer Groups

> [!abstract] In one sentence
> `KafkaConsumer` is not thread-safe and does everything — fetching, heartbeating (via a background thread), committing, rebalancing callbacks — inside or around `poll()`, so a group is a set of poll loops the coordinator keeps alive and assigned, with each partition owned by exactly one member at a time.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A group has 4 members and the topic has 3 partitions. Then you deploy a fix that makes processing a batch take 6 minutes. What happens to the fourth member, and what happens six minutes after the deploy?

## Definition

A **consumer** subscribes to topics (`subscribe`) or takes explicit partitions (`assign`), and repeatedly calls `poll(Duration)`, which returns `ConsumerRecords` in partition order. A **consumer group** (`group.id`) is a set of consumers that share one subscription: the group coordinator assigns each partition of the subscribed topics to exactly one member, stores the group's committed offsets, and reassigns partitions when membership changes. Members beyond the partition count idle. Different groups are independent — each has its own offsets — which is Kafka's fan-out.

## Problem solved

A queue gives you per-message competition between workers for free but no ordering and a lot of broker bookkeeping. Kafka gives ordered, replayable partitions and needs a way to spread them across workers without a per-record ledger. Groups solve it by assigning whole partitions: ordering inside a partition is preserved because one member reads it, parallelism equals partitions, and progress is a single committed offset per partition rather than an ack per record.

## How it works

Assignment is a bipartite mapping; here three members share six partitions (two topics).

> [!example] Group ledger-sync: 3 members, 6 partitions
> ![[Kafka Consumers & Consumer Groups — Group ledger-sync- 3 members, 6 partitions.excalidraw]]
> [[Kafka Consumers & Consumer Groups — Group ledger-sync- 3 members, 6 partitions.excalidraw|Open in Excalidraw]] — each partition has exactly one owner; the assignor decides the mapping

%% excalidraw-spec
{"kind": "graph", "title": "Group ledger-sync: 3 members, 6 partitions", "directed": true, "nodes": [{"id": "c1", "label": "consumer-1", "level": 0}, {"id": "c2", "label": "consumer-2", "level": 0}, {"id": "c3", "label": "consumer-3", "level": 0}, {"id": "p0", "label": "tx-P0", "level": 1}, {"id": "p1", "label": "tx-P1", "level": 1}, {"id": "p2", "label": "tx-P2", "level": 1}, {"id": "q0", "label": "fees-P0", "level": 1}, {"id": "q1", "label": "fees-P1", "level": 1}, {"id": "q2", "label": "fees-P2", "level": 1}], "edges": [ ["c1", "p0"], ["c1", "q0"], ["c2", "p1"], ["c2", "q1"], ["c3", "p2"], ["c3", "q2"] ], "highlight_nodes": ["c2"], "caption": "each partition has exactly one owner; the assignor decides the mapping"}
%%

```mermaid
flowchart TD
    s(["start"]) --> sub["subscribe(topics)"]
    sub --> poll["poll(timeout)"]
    poll --> join{"member of group?"}
    join -->|"no"| jg["JoinGroup / SyncGroup<br/>or ConsumerGroupHeartbeat"]
    jg --> assign["partitions assigned<br/>onPartitionsAssigned"]
    assign --> fetch["fetch from leaders<br/>up to max.poll.records"]
    join -->|"yes"| fetch
    fetch --> proc["process records"]
    proc --> commit["commit offsets<br/>auto or manual"]
    commit --> poll
    hb["heartbeat thread<br/>every heartbeat.interval.ms"] -.->|"session.timeout.ms"| jg
    poll -.->|"gap > max.poll.interval.ms"| leave["leave group<br/>partitions revoked"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Kafka Consumers & Consumer Groups — How it works.excalidraw]]
> [[Kafka Consumers & Consumer Groups — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Join.** The first `poll()` finds the coordinator (`FindCoordinator`) and joins. Under the classic protocol the members elect a leader that runs the assignor client-side; under KIP-848 (`group.protocol=consumer`, GA since 4.0) the coordinator computes assignments server-side and pushes them through heartbeats. See [[Rebalancing Protocols]].
2. **Fetch.** The consumer sends `Fetch` requests to each partition leader, waiting up to `fetch.max.wait.ms` for `fetch.min.bytes`; records are pre-fetched in the background and `poll()` returns at most `max.poll.records` of what is buffered.
3. **Two liveness clocks.** A **heartbeat thread** pings the coordinator every `heartbeat.interval.ms` (3 s); miss `session.timeout.ms` (45 s) and the member is dead. Separately, if the application does not call `poll()` within `max.poll.interval.ms` (5 min), the heartbeat thread itself sends a *leave* — the consumer is alive but stuck, and Kafka treats that as failure. With KIP-848 the session and heartbeat intervals are server-side (`group.consumer.session.timeout.ms`, `group.consumer.heartbeat.interval.ms`) but `max.poll.interval.ms` is still yours.
4. **Commit.** Progress is the *next offset to read* per partition, committed to `__consumer_offsets` automatically every `auto.commit.interval.ms` on the next `poll()`, or manually. See [[Offsets & Commit Strategies]].
5. **Rebalance.** Membership change → partitions move. Eager revokes everything; cooperative moves only what changes. Callbacks (`ConsumerRebalanceListener`) let you commit before losing a partition.
6. **Close.** `close()` commits (if auto) and leaves cleanly, triggering an immediate rebalance rather than a 45 s wait. Kafka 4.1 added `close(CloseOptions)` (KIP-1092) to choose whether to leave the group — useful with static membership, where you may *not* want to leave on a restart.

Prediction answer: the fourth member idles from the start. Six minutes after the deploy every busy member blows `max.poll.interval.ms`, leaves, gets its partitions revoked and reassigned to a member that will also take six minutes — a rebalance storm with duplicate processing of every batch. This is the shape of the incident in [[Rebalancing Protocols]].

## Configuration that matters

| Property | Default | Choose | Why |
|---|---|---|---|
| `group.id` | — | one per logical consumer app | Offsets and assignment are per group |
| `group.protocol` | classic | `consumer` on 4.x brokers | KIP-848 server-side rebalancing; classic to be deprecated (KIP-1274 warning in 4.3) |
| `max.poll.records` | 500 | small enough that a batch finishes well inside `max.poll.interval.ms` | Bounds work per poll |
| `max.poll.interval.ms` | 300000 | ≥ 3× worst batch time | Stuck-consumer detector |
| `session.timeout.ms` | 45000 | default (classic only) | Dead-process detector |
| `heartbeat.interval.ms` | 3000 | ≤ ⅓ session (classic only) | Liveness pings |
| `partition.assignment.strategy` | Range, CooperativeSticky | `CooperativeStickyAssignor` (classic only) | Incremental rebalances |
| `group.instance.id` | null | pod-stable id for stateful consumers | Static membership: restarts do not rebalance |
| `auto.offset.reset` | latest | `earliest` for workers, `latest` for live feeds | Only used when no committed offset exists; 4.0 added `by_duration:` (KIP-1106) |
| `enable.auto.commit` | true | false in Spring (container commits) | Who owns correctness |
| `auto.commit.interval.ms` | 5000 | — | Window of duplicates after a crash |
| `isolation.level` | read_uncommitted | `read_committed` when upstream uses transactions | Hide aborted records |
| `fetch.min.bytes` / `fetch.max.wait.ms` | 1 / 500 | raise `fetch.min.bytes` for throughput | Broker-side batching |
| `max.partition.fetch.bytes` | 1048576 | ≥ largest record | Per-partition fetch cap |
| `client.rack` | null | the AZ id on MSK | Fetch from a same-AZ follower |

## Code

The canonical loop with manual commit after processing — at-least-once, no auto-commit surprises.

```java
// snippet — kafka-clients
Properties p = new Properties();
p.put("bootstrap.servers", "b-1.msk:9092");
p.put("group.id", "ledger-sync");
p.put("group.protocol", "consumer");
p.put("enable.auto.commit", "false");
p.put("auto.offset.reset", "earliest");
p.put("max.poll.records", "100");
p.put("key.deserializer", StringDeserializer.class.getName());
p.put("value.deserializer", StringDeserializer.class.getName());

try (KafkaConsumer<String, String> consumer = new KafkaConsumer<>(p)) {
    consumer.subscribe(List.of("ledger.transactions"), new ConsumerRebalanceListener() {
        public void onPartitionsRevoked(Collection<TopicPartition> parts) { consumer.commitSync(); }
        public void onPartitionsAssigned(Collection<TopicPartition> parts) { }
    });
    while (running) {
        ConsumerRecords<String, String> records = consumer.poll(Duration.ofMillis(500));
        for (ConsumerRecord<String, String> r : records) process(r);   // must finish < max.poll.interval.ms
        consumer.commitAsync();                                         // commitSync on shutdown
    }
}
```

A compiling model of the round-robin and range assignors, to see why range assignment makes the first members heavier.

```java
import java.util.*;

class Assignors {
    /** Range: per topic, sort partitions, give the first (n mod m) members one extra. */
    static Map<String, List<Integer>> range(List<String> members, int partitions) {
        List<String> ms = new ArrayList<>(members);
        Collections.sort(ms);
        Map<String, List<Integer>> out = new LinkedHashMap<>();
        int per = partitions / ms.size(), extra = partitions % ms.size(), next = 0;
        for (int i = 0; i < ms.size(); i++) {
            int count = per + (i < extra ? 1 : 0);
            List<Integer> mine = new ArrayList<>();
            for (int k = 0; k < count; k++) mine.add(next++);
            out.put(ms.get(i), mine);
        }
        return out;
    }

    /** Round robin across all partitions of all topics: evens out multi-topic groups. */
    static Map<String, List<Integer>> roundRobin(List<String> members, int partitions) {
        List<String> ms = new ArrayList<>(members);
        Collections.sort(ms);
        Map<String, List<Integer>> out = new LinkedHashMap<>();
        for (String m : ms) out.put(m, new ArrayList<>());
        for (int p = 0; p < partitions; p++) out.get(ms.get(p % ms.size())).add(p);
        return out;
    }
}
```

**Time** O(partitions + members log members) · **Space** O(partitions)

## Failure modes

> [!warning] Consumer pitfalls
> - **Sharing a `KafkaConsumer` across threads** throws `ConcurrentModificationException`; parallelise by running more consumers (Spring `concurrency`) or by handing records to a worker pool and pausing the partition.
> - **Long processing inside the poll loop** trips `max.poll.interval.ms`; the symptom is "member left the group because poll() was not called" plus duplicates after reassignment.
> - **More members than partitions**: the extras idle silently. Scale partitions first.
> - **`auto.offset.reset=latest` on a new group** skips everything already in the topic; a new worker service starts "empty" and nobody notices until a replay is needed.
> - **Auto-commit with a crash mid-batch** replays up to `auto.commit.interval.ms` worth of records; without an idempotent consumer that is double processing.
> - **Multi-topic subscription with `RangeAssignor`** gives member 0 partition 0 of *every* topic — a hot member.

## How it shows up at work

The rebalancing incident you fixed in production was a consumer-group problem before it was a protocol problem: batch time versus `max.poll.interval.ms`, and how many partitions a pod owns when another pod is evicted. The durable fixes are the ones in the table — smaller `max.poll.records`, a `max.poll.interval.ms` sized to the slowest downstream call with headroom, cooperative or KIP-848 rebalancing so a single pod restart on Kubernetes does not stop the group, and `group.instance.id` tied to the StatefulSet ordinal where consumers hold state. Lag per partition in Datadog (`kafka.consumer_lag` from the MSK integration, or Micrometer's `kafka.consumer.fetch.manager.records.lag.max`) is the signal that assignment is unbalanced.

## Interview questions

1. **Why is a consumer group limited to one consumer per partition?** Ordering: one reader per partition keeps records in offset order; two would race.
2. **What are the two liveness timeouts?** `session.timeout.ms` (heartbeats; process dead) and `max.poll.interval.ms` (poll gap; process stuck).
3. **What does `poll()` do besides return records?** Joins the group, triggers rebalance callbacks, sends auto-commits, and keeps the poll-interval clock alive.
4. **How do you process records in parallel safely?** More consumers (up to partitions), or a worker pool per partition with `pause()`/`resume()` and commit only after the pool finishes that partition's records.
5. **What is static membership for?** `group.instance.id` lets a member restart within `session.timeout.ms` without a rebalance — ideal for stateful or slow-start consumers on Kubernetes.
6. **When does `auto.offset.reset` apply?** Only when the group has no committed offset for a partition, or the committed offset is out of range (retention passed it).
7. **What does `isolation.level=read_committed` change?** Hides records from aborted transactions and holds reads below the last stable offset.

## Related
### Prerequisites
- [[Kafka Architecture]]
- [[Topics, Partitions & Replication]]
### Builds on this
- [[Rebalancing Protocols]]
- [[Offsets & Commit Strategies]]
- [[Delivery Semantics & Exactly-Once in Kafka]]
- [[Spring Kafka Essentials]]
- [[Queues for Kafka (Share Groups)]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the poll loop with both liveness clocks on a whiteboard
- [ ] I can name when NOT to use a consumer group (`assign` for a single replaying tool)
- [ ] I can size `max.poll.records` × processing time against `max.poll.interval.ms`
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our consumers still run the classic protocol, and what blocks switching to `group.protocol=consumer` on MSK?
- [ ] Do we set `client.rack` anywhere to use follower fetching?

Sources:
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-848%3A+The+Next+Generation+of+the+Consumer+Rebalance+Protocol
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-1092%3A+Extend+Consumer%23close+with+an+option+to+leave+the+group+or+not
- https://kafka.apache.org/blog/2025/03/18/apache-kafka-4.0.0-release-announcement/
