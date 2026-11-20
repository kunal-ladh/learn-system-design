---
title: Kafka Architecture
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Kafka internals, Kafka cluster architecture]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "How a Kafka cluster is put together — brokers, the KRaft controller quorum, partition leaders and followers, the ISR, the coordinators, and the metadata that every client caches — so that every client setting you tune later has a mechanism behind it."
related: ["[[Topics, Partitions & Replication]]", "[[Kafka Producers]]", "[[Kafka Consumers & Consumer Groups]]", "[[KRaft & Kafka 4.x]]", "[[Kafka Storage Internals]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Kafka Architecture

> [!abstract] In one sentence
> A Kafka cluster is a set of brokers that each own a slice of partition leaders, a KRaft controller quorum that decides who leads what, and two coordinators (group and transaction) that are themselves just partition leaders of internal topics — which is why "the cluster" is really a collection of independent, replicated logs plus a small amount of agreed metadata.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> When a producer sends a record, which component tells it *which broker* to send to — and what happens to that answer when the leader moves?

The HLD vault's Kafka note already covers the log model, use cases, trade-offs and alternatives. This note goes one level down: the parts of a cluster, what each part is responsible for, and what a client actually talks to.

## Definition

Kafka is a cluster of **brokers**. Each broker hosts a set of partition **replicas**; for each partition exactly one replica is the **leader** that serves all produces and (by default) all fetches, and the others are **followers** that replicate from it. A **controller** — since Kafka 4.0 always a KRaft quorum, never ZooKeeper — owns cluster metadata: which brokers are alive, which replica leads each partition, and the in-sync replica set (ISR). Clients hold a cached copy of that metadata and route each request straight to the right leader; the broker is never a proxy.

## Problem solved

A single ordered log is easy; a cluster of them that survives machine loss without a central bottleneck is the hard part. Kafka's split is: data moves broker-to-broker and client-to-leader with no coordinator in the path, while *decisions* (leadership, membership, ISR changes) go through one small replicated state machine. That separation is what lets throughput scale with brokers while leader election stays consistent.

## How it works

```mermaid
flowchart TD
    subgraph ctl["KRaft controller quorum"]
        c1["Active controller"]
        c2["Standby"]
        c3["Standby"]
        c1 -->|"metadata log"| c2
        c1 -->|"metadata log"| c3
    end
    subgraph brokers["Brokers (data plane)"]
        b1["Broker 1<br/>P0 leader, P1 follower"]
        b2["Broker 2<br/>P1 leader, P2 follower"]
        b3["Broker 3<br/>P2 leader, P0 follower"]
    end
    c1 -.->|"metadata fetch"| b1
    c1 -.->|"metadata fetch"| b2
    c1 -.->|"metadata fetch"| b3
    prod["Producer"] -->|"produce to leader"| b1
    b1 -->|"replica fetch"| b3
    cons["Consumer"] -->|"fetch from leader"| b2
    gc["Group coordinator<br/>(__consumer_offsets leader)"]
    cons -.->|"join / heartbeat / commit"| gc
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Kafka Architecture — How it works.excalidraw]]
> [[Kafka Architecture — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Metadata bootstrap.** A client connects to any `bootstrap.servers` entry, sends a `Metadata` request, and receives the full picture: brokers, topics, partitions, leaders. From then on the client talks directly to leaders. On a `NotLeaderOrFollower` error it refreshes metadata and retries — that is what producer `retries` are mostly spent on in a healthy cluster. Kafka 4.4 added async bootstrap resolution (KIP-909), so a slow DNS answer no longer blocks client construction.
2. **Controller.** The active KRaft controller is elected from the quorum by Raft (with KIP-996 pre-vote since 4.0 to avoid disruptive elections). It writes every metadata change — broker registration, ISR shrink, leader change — to the `__cluster_metadata` log; brokers fetch that log and apply it, so the whole cluster converges on one version-numbered view. See [[KRaft & Kafka 4.x]].
3. **Replication.** Followers issue fetch requests to the leader exactly like consumers do. A follower that stays within `replica.lag.time.max.ms` (30 s) of the leader's end is in the ISR. The **high watermark** is the smallest log end offset across the ISR; consumers only ever see records below it, which is what makes an acknowledged record survive a leader failover. Detail in [[Topics, Partitions & Replication]].
4. **Group coordinator.** The `__consumer_offsets` topic (50 partitions by default) is hashed by group id; the leader of the partition a group hashes to *is* that group's coordinator. It runs membership, triggers rebalances, and stores committed offsets. Moving the coordinator is just moving a partition leader. See [[Kafka Consumers & Consumer Groups]].
5. **Transaction coordinator.** Same trick with `__transaction_state`, hashed by `transactional.id`. See [[Kafka Transactions & Idempotent Producer]].
6. **Storage.** Each partition replica is a directory of segment files plus indexes; writes are appends into the page cache, reads from consumers use `sendfile` when TLS is off. See [[Kafka Storage Internals]] and [[Retention, Compaction & Log Segments]].

> [!example] What changes if…
> …the broker holding the group coordinator dies? The `__consumer_offsets` partition fails over to another replica, consumers get `NotCoordinator`, rediscover via `FindCoordinator`, and rejoin. No committed offset is lost because that topic is replicated like any other (RF 3 on MSK). What *is* lost is a few seconds of consumption while the group re-forms.

## Configuration that matters

| Property | Scope | Default | Choose | Why |
|---|---|---|---|---|
| `bootstrap.servers` | client | — | ≥ 3 brokers across AZs | Any one is only used for the first metadata fetch |
| `metadata.max.age.ms` | client | 300000 | default | Forces a refresh even without errors; lower only for very dynamic clusters |
| `replica.lag.time.max.ms` | broker | 30000 | default | Follower slower than this leaves the ISR |
| `min.insync.replicas` | broker/topic | 1 | 2 with RF 3 | With `acks=all`, the number of replicas that must have a record before it is acknowledged |
| `unclean.leader.election.enable` | broker/topic | false | false | Prefer an offline partition over electing a stale replica |
| `num.partitions` | broker | 1 | set per topic explicitly | Default for auto-created topics — one reason to disable auto-creation |
| `auto.create.topics.enable` | broker | true | false in prod | Typos become topics with RF 1 |
| `offsets.topic.replication.factor` | broker | 3 | 3 | Durability of committed offsets |
| `controller.quorum.voters` / `controller.quorum.bootstrap.servers` | controller | — | 3 or 5 voters | Raft quorum membership (MSK manages this) |

## Code

Metadata is observable from a client; this is what `AdminClient` sees after bootstrap.

```java
// snippet — needs kafka-clients on the classpath
import org.apache.kafka.clients.admin.*;
import java.util.*;

try (AdminClient admin = AdminClient.create(Map.of("bootstrap.servers", "b-1.msk:9092"))) {
    DescribeClusterResult cluster = admin.describeCluster();
    System.out.println("controller=" + cluster.controller().get());
    TopicDescription t = admin.describeTopics(List.of("ledger.transactions")).topicNameValues()
            .get("ledger.transactions").get();
    for (TopicPartitionInfo p : t.partitions()) {
        System.out.printf("p%d leader=%d isr=%s%n", p.partition(), p.leader().id(), p.isr());
    }
}
```

A tiny compiling model of the "metadata cache + route to leader" idea that a producer implements:

```java
import java.util.*;

record PartitionMeta(int partition, int leaderBroker, List<Integer> isr) {}

class MetadataCache {
    private final Map<String, List<PartitionMeta>> topics = new HashMap<>();
    private int version = 0;

    void update(String topic, List<PartitionMeta> partitions) {
        topics.put(topic, List.copyOf(partitions));
        version++;
    }

    /** The broker a produce for (topic, partition) must go to; -1 if unknown and a refresh is needed. */
    int leaderFor(String topic, int partition) {
        List<PartitionMeta> list = topics.get(topic);
        if (list == null || partition >= list.size()) return -1;
        return list.get(partition).leaderBroker();
    }

    int version() { return version; }
}
```

**Time** O(1) per lookup · **Space** O(partitions)

## Failure modes

> [!warning] Where clusters hurt
> - **Stale metadata loops.** A client with an old leader keeps getting `NotLeaderOrFollower`; it refreshes, but if the controller is slow to publish the new leader the producer burns through `delivery.timeout.ms`. Watch for `metadata` refresh log lines and controller latency on MSK.
> - **Controller loss of quorum.** With 3 voters, losing 2 freezes all metadata changes: no leader elections, no ISR updates, no new topics. Data traffic to existing leaders continues, which makes this failure deceptively quiet.
> - **Coordinator hot spot.** All groups hash into 50 `__consumer_offsets` partitions; hundreds of groups committing every 100 ms concentrate load on a few brokers.
> - **Auto topic creation.** A misspelled topic name on a producer silently creates a 1-partition, RF-1 topic — unsafe and unordered relative to the real one. Kunal removed exactly such beans; see "How it shows up at work".

## How it shows up at work

Your Confluent → MSK migration changed the *control plane you cannot see* (MSK runs KRaft, spreads replicas across three AZs, sets `default.replication.factor=3` and `min.insync.replicas=2` on new clusters) but not the client model: the same `bootstrap.servers`, metadata fetch and leader routing. What you *had* to change lived in the clients — ZSTD compression on API and worker modules, and removing the auto topic-creation beans (`NewTopic` / `KafkaAdmin` auto-create) so that no service could create a topic with broker defaults by accident. With Datadog, the metrics worth a dashboard per cluster are `UnderReplicatedPartitions`, `ActiveControllerCount` (must be 1), `OfflinePartitionsCount` and per-broker `BytesInPerSec` skew.

## Interview questions

1. **What does the controller do, and what happens to data traffic when it is down?** It owns metadata and elections; produces and fetches to existing leaders continue, but no failover or topic change can happen until a controller is back.
2. **How does a producer know which broker to send to?** A metadata fetch from any bootstrap broker gives leaders per partition; the client caches it and refreshes on `NotLeaderOrFollower` or every `metadata.max.age.ms`.
3. **Why is the group coordinator "just a partition leader"?** Group id hashes to a `__consumer_offsets` partition; that partition's leader is the coordinator. Failover of the coordinator is ordinary partition failover.
4. **What is the ISR and why does the high watermark matter?** ISR = replicas within `replica.lag.time.max.ms`; the HW = min log end offset across the ISR; consumers read only below it, so a record visible to consumers can never be lost in a clean failover.
5. **Why did Kafka drop ZooKeeper?** Metadata became the scaling limit and a second system to operate; KRaft stores metadata as a Kafka log in a Raft quorum, giving faster failover and far higher partition counts. Details in [[KRaft & Kafka 4.x]].
6. **Where is a Kafka cluster's single point of serialisation?** The active controller's metadata log — but it only carries decisions, never data, which is why it is not a throughput bottleneck.
7. **Does a follower ever serve reads?** Since 2.4 (KIP-392) a consumer may fetch from a follower in its own rack via `client.rack` + `replica.selector.class`; MSK supports it to cut cross-AZ cost.

## Related
### Prerequisites
- [[Topics, Partitions & Replication]]
### Builds on this
- [[Kafka Producers]]
- [[Kafka Consumers & Consumer Groups]]
- [[KRaft & Kafka 4.x]]
- [[Kafka Storage Internals]]
- [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard
- [ ] I can name when NOT to use it
- [ ] I can trace a produce request from bootstrap to acknowledged on a whiteboard
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] On MSK, how many `__consumer_offsets` partitions does our cluster have, and which brokers lead the busiest ones?
- [ ] Which of our clients still set `metadata.max.age.ms` from the Confluent days?

Sources:
- https://kafka.apache.org/blog/2025/03/18/apache-kafka-4.0.0-release-announcement/
- https://kafka.apache.org/blog/2026/10/22/apache-kafka-4.4.0-release-announcement/
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-392%3A+Allow+consumers+to+fetch+from+closest+replica
