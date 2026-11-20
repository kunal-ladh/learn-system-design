---
title: KRaft & Kafka 4.x
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [KRaft, Kafka without ZooKeeper, Kafka 4.0, Kafka 4.4, Metadata quorum]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "KRaft replaces ZooKeeper with a Raft-replicated metadata log inside Kafka's own controller quorum; Kafka 4.0 (2025-03) is the first release that runs only this way, and 4.1–4.4 (to 2026-10) build on it with the KIP-848 consumer protocol, share groups, the Streams rebalance protocol and controller lifecycle KIPs."
related: ["[[Kafka Architecture]]", "[[Rebalancing Protocols]]", "[[Queues for Kafka (Share Groups)]]", "[[Kafka Storage Internals]]", "[[Kafka Operations — Lag, Hot Partitions & Monitoring]]"]
created: 2026-11-04
updated: 2026-11-04
---

# KRaft & Kafka 4.x

> [!abstract] In one sentence
> KRaft (KIP-500) makes cluster metadata an ordinary Kafka log replicated by a Raft quorum of controllers, so brokers learn topic, partition and leader changes by fetching a log instead of watching ZooKeeper — and Kafka 4.0 removed ZooKeeper entirely, which is why the 4.x line could drop old protocols and ship server-side group management.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> With ZooKeeper, a controller failover on a cluster with 100k partitions took tens of seconds because the new controller had to read every partition's state from ZooKeeper. What single design change makes KRaft failover near-instant, and what does that imply about how brokers store metadata?

## Definition

**KRaft** ("Kafka Raft") is the metadata management mode in which a small quorum of **controller** nodes (`process.roles=controller`, or `broker,controller` in combined mode) replicate a single-partition internal topic, `__cluster_metadata`, using a Raft-derived protocol. The **active controller** is the Raft leader; it is the only writer. Brokers are observers that fetch the metadata log continuously and apply it to an in-memory image, so every broker has the full metadata at all times. Dynamic quorum membership (KIP-853, 3.9) lets controllers be added and removed without downtime; 4.4 added the ability to unregister a removed controller (KIP-1312).

## Problem solved

ZooKeeper was a second distributed system to operate, secure and monitor, and its data model forced the controller to hold the only complete view of metadata: on failover the new controller reloaded everything, and each broker learned changes through controller RPCs that scaled with partition count. KRaft turns metadata into a log with offsets: a new leader already has the log, brokers resume fetching from where they were, and partition counts in the millions become possible. It also lets Kafka evolve group coordination server-side (KIP-848, share groups, KIP-1071) because the coordinator no longer depends on ZooKeeper-era assumptions.

## How it works

```mermaid
flowchart TD
    subgraph q["Controller quorum (3 or 5 voters)"]
        c1["controller 1<br/>active (Raft leader)"]
        c2["controller 2<br/>follower"]
        c3["controller 3<br/>follower"]
    end
    c1 -->|"replicate records"| c2
    c1 -->|"replicate records"| c3
    adm["AdminClient<br/>createTopic / alter"] -->|"RPC"| c1
    c1 -->|"append to __cluster_metadata"| c1
    b1["broker 1<br/>(observer)"] -->|"Fetch metadata log"| c1
    b2["broker 2<br/>(observer)"] -->|"Fetch metadata log"| c1
    b1 -->|"heartbeat + fenced/unfenced"| c1
    b2 -->|"heartbeat + fenced/unfenced"| c1
    c1 -.->|"periodic snapshot"| snap["metadata snapshot file"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[KRaft & Kafka 4.x — How it works.excalidraw]]
> [[KRaft & Kafka 4.x — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **One log, one writer.** Every metadata change (topic created, ISR shrunk, leader elected, config altered, broker registered) is a record in `__cluster_metadata`. The active controller appends, the quorum replicates with Raft's leader-epoch and high-watermark rules, and a record is committed once a majority has it. Pre-vote (KIP-996, 4.0) stops a partitioned controller from disrupting a healthy leader by asking for votes it cannot win.
2. **Brokers fetch, they are not pushed.** Each broker runs a metadata fetcher like a replica follower, applying records to a `MetadataImage`. Leader changes reach brokers in one fetch round trip, not in one controller RPC per broker per partition.
3. **Broker registration and fencing.** A broker registers with the controller, heartbeats every `broker.heartbeat.interval.ms`, and is **fenced** if it misses `broker.session.timeout.ms`; a fenced broker cannot lead partitions. Controlled shutdown is a heartbeat flag.
4. **Snapshots.** The log is periodically compacted into a snapshot (`metadata.log.max.record.bytes.between.snapshots`), so a new controller or broker loads a snapshot plus the log tail instead of replaying history.
5. **Failover.** Followers detect a missing leader after `controller.quorum.election.timeout.ms`, hold an election, and the winner already has the committed log; brokers simply retarget their fetch. Failover is bounded by the election timeout, not by metadata size.
6. **Migration.** 3.x clusters migrate ZooKeeper → KRaft with a dual-write bridge release; 4.0 cannot talk to ZooKeeper at all, so the migration must finish on 3.9 first. On MSK this is a managed version upgrade.

Prediction answer: the metadata is a replicated log that every controller *and* every broker already holds locally, so a new leader has nothing to load and brokers have nothing to re-request.

## Kafka 4.x release train

The facts below are from the release announcements listed in the sources; versions and dates are the ones to quote.

| Version | Date | What matters |
|---|---|---|
| **4.0.0** | 2025-03-18 | First release entirely without ZooKeeper (KRaft only). KIP-848 next-generation consumer rebalance protocol GA (`group.protocol=consumer`). KIP-932 Queues for Kafka (share groups) early access. Clients require Java 11; brokers, Connect and tools require Java 17. Old protocol API versions removed (KIP-896); message formats v0/v1 removed (KIP-724). KIP-996 pre-vote. KIP-966 eligible leader replicas shipped as preview. |
| **4.1.0** | 2025-09-04 | Share groups move to preview. KIP-1071 Streams rebalance protocol early access. `Consumer.close(CloseOptions)` (KIP-1092) to choose whether to leave the group on close. |
| **4.2.0** | 2026-02-17 | Queues for Kafka production-ready. Java 25 support. KIP-1071 server-side Streams rebalance GA (with limits). Kafka Streams dead-letter queue (KIP-1034). `RENEW` acknowledgement type for share consumers (KIP-1222). |
| **4.3.0** | 2026-05-22 | KIP-1274: warning to move off the classic consumer protocol ahead of its deprecation. KIP-1237 deprecates the broker property `group.coordinator.rebalance.protocols`. KIP-1066: cordon log directories (stop new partitions landing on a disk). |
| **4.4.0** | 2026-10-22 (latest) | Share-group dead-letter queue (KIP-1191). KIP-892 transactional state stores for Kafka Streams. KIP-909 asynchronous bootstrap server resolution. KIP-1312 unregister controllers. |

The thread through the table: 4.0 removed the past (ZooKeeper, old wire formats, old message formats), 4.1–4.2 delivered the server-side coordination that KRaft made feasible ([[Rebalancing Protocols]], [[Queues for Kafka (Share Groups)]]), and 4.3–4.4 started retiring the classic client protocol and hardening controller operations. KIP-966's status after the 4.0 preview is not confirmed in the sources here; treat ELR as "preview in 4.0, check the release notes of your broker version".

The controller quorum's view of one metadata partition, as an offset array: committed records up to the high watermark, uncommitted beyond it.

> [!example] __cluster_metadata on the active controller
> ![[KRaft & Kafka 4.x — __cluster_metadata on the active controller.excalidraw]]
> [[KRaft & Kafka 4.x — __cluster_metadata on the active controller.excalidraw|Open in Excalidraw]] — amber records are appended by the leader but not yet acknowledged by a majority; brokers only ever see records below the high watermark

%% excalidraw-spec
{"kind": "array", "title": "__cluster_metadata on the active controller", "values": ["TopicRecord", "PartitionRecord", "BrokerReg", "ISRChange", "LeaderChange", "ConfigRecord", "ISRChange", "Fence"], "pointers": {"snapshot": 0, "broker 2 fetched": 4, "high watermark": 6, "leader end": 8}, "highlight": [6, 7], "caption": "amber records are appended by the leader but not yet acknowledged by a majority; brokers only ever see records below the high watermark"}
%%

## Configuration that matters

| Property | Where | Default | Choose | Why |
|---|---|---|---|---|
| `process.roles` | node | — | `controller` on 3 dedicated nodes; `broker` on the rest | Combined mode only for dev; MSK manages this |
| `controller.quorum.bootstrap.servers` | node | — | all controller endpoints | KIP-853 dynamic quorum (replaces `controller.quorum.voters`) |
| `controller.quorum.election.timeout.ms` | controller | 1000 | default | Failover bound |
| `controller.quorum.fetch.timeout.ms` | controller | 2000 | default | Follower suspects leader |
| `broker.session.timeout.ms` | controller | 9000 | default | Broker fenced after this silence |
| `broker.heartbeat.interval.ms` | broker | 2000 | default | ≤ session/3 |
| `metadata.log.max.record.bytes.between.snapshots` | controller | 20 MiB | default | Snapshot cadence |
| `metadata.log.dir` | controller | first of `log.dirs` | dedicated disk | Isolate from data I/O |
| `group.coordinator.rebalance.protocols` | broker | `classic,consumer` | leave | Deprecated in 4.3 (KIP-1237); MSK sets it |
| `inter.broker.protocol.version` | broker | — | not used in KRaft | Feature levels replace it (`kafka-features.sh`) |

On the client side 4.x asks for Java 11+, and `group.protocol=consumer` is the setting that turns on KIP-848; everything else in your Spring Boot 3 services keeps working against a 4.x broker as long as the clients are 3.x or newer (removed protocol versions in KIP-896 affect clients older than 2.1).

## Code

The core of a replicated metadata log: a leader appends, followers acknowledge, and a record is *committed* when a majority holds it. Brokers only apply committed records. This compiles and shows why a new leader needs nothing from outside — the log is the state.

```java
import java.util.*;

/** A toy Raft-style log: records commit at the majority high watermark; observers apply only committed records. */
class MetadataQuorum {
    record Rec(String type, String payload) {}

    final int voters;                                   // e.g. 3 controllers
    final List<Rec> log = new ArrayList<>();
    final Map<String, Integer> fetchedUpTo = new HashMap<>();   // voter/observer -> next offset to fetch
    long highWatermark = 0;

    MetadataQuorum(int voters) { this.voters = voters; }

    long append(Rec r) { log.add(r); fetchedUpTo.put("leader", log.size()); return log.size() - 1; }

    /** A follower or observer fetched everything up to `offset` (exclusive). */
    void acknowledge(String node, int offset) {
        fetchedUpTo.put(node, Math.min(offset, log.size()));
        recomputeHighWatermark();
    }

    private void recomputeHighWatermark() {
        List<Integer> votes = new ArrayList<>();
        for (var e : fetchedUpTo.entrySet())
            if (e.getKey().startsWith("controller") || e.getKey().equals("leader")) votes.add(e.getValue());
        if (votes.size() < voters) return;              // not enough voters have reported yet
        votes.sort(Comparator.reverseOrder());
        highWatermark = votes.get(voters / 2);          // the (majority)-th highest acknowledged offset
    }

    /** What a broker (observer) is allowed to apply to its MetadataImage. */
    List<Rec> committedFor(String broker) {
        int from = fetchedUpTo.getOrDefault(broker, 0), to = (int) highWatermark;
        if (from >= to) return List.of();               // nothing new has committed since the last fetch
        List<Rec> out = new ArrayList<>(log.subList(from, to));
        fetchedUpTo.put(broker, to);
        return out;
    }
}
```

**Time** O(voters log voters) per acknowledgement · **Space** O(log length)

Checking what the quorum looks like on a live cluster:

```bash
# snippet
kafka-metadata-quorum.sh --bootstrap-server broker:9092 describe --status
kafka-metadata-quorum.sh --bootstrap-server broker:9092 describe --replication
kafka-features.sh --bootstrap-server broker:9092 describe
```

## Failure modes

> [!warning] KRaft pitfalls
> - **Even-sized quorums** (2 or 4 controllers) tolerate the same failures as the odd size below them and are more likely to tie; use 3 or 5.
> - **Combined-mode nodes in production** couple controller latency to broker I/O; a saturated disk on a broker that is also the active controller delays metadata for the whole cluster.
> - **Clock-free does not mean timeout-free.** Short `controller.quorum.election.timeout.ms` on a network with GC pauses causes needless elections; pre-vote (4.0) reduces the damage, it does not remove it.
> - **Metadata log on the data disk.** A full data disk also stops the metadata log; give `metadata.log.dir` its own volume.
> - **Upgrading to 4.0 from a ZooKeeper cluster directly** is impossible; the migration must complete on 3.9 first. MSK schedules this for you, but the client floor (Java 11, clients ≥ 2.1 for the kept protocol versions) is yours to check.
> - **Removing a controller without unregistering it** (pre-4.4) leaves a phantom voter in the quorum description; 4.4's KIP-1312 adds the explicit unregister.

## How it shows up at work

MSK runs KRaft for you, so the operational surface you own is the client one: which `group.protocol` your consumers use, whether your Spring Boot 3 services are on a Kafka client ≥ 3.x (they are, via Spring Kafka), and whether any tool in the pipeline still pins an old broker API version. The migration from Confluent to MSK is a good interview anchor for "what does a managed service take off your plate": in a self-managed cluster you would have owned the quorum sizing, the snapshot disk and the ZooKeeper-to-KRaft migration; on MSK you owned client compatibility, topic configuration and the compression change. The HLD vault's Kafka note has the architecture-level story; this note is for the "what changed in 4.x and why KRaft enables it" follow-up.

## Interview questions

1. **What is KRaft and why did Kafka drop ZooKeeper?** A Raft-replicated metadata log inside Kafka; one system to run, instant controller failover, metadata scales to millions of partitions.
2. **How do brokers learn about a leader change?** They fetch the metadata log continuously and apply committed records; no per-partition controller RPCs.
3. **What is the active controller?** The Raft leader of the controller quorum, the only node that writes metadata records.
4. **When is a metadata record committed?** When a majority of voters have replicated it (high watermark), same rule as a Kafka partition's ISR but with a fixed quorum.
5. **What is fencing?** A broker that misses its session timeout is marked fenced by the controller and cannot lead partitions until it heartbeats again.
6. **What did Kafka 4.0 remove?** ZooKeeper mode, old protocol API versions (KIP-896), message formats v0/v1 (KIP-724); it raised the Java floor to 11 for clients and 17 for brokers.
7. **What did 4.0 add on the client side?** KIP-848 consumer protocol GA, share groups early access.
8. **What is the state of share groups in 4.2 and 4.4?** Production-ready in 4.2; share-group DLQ (KIP-1191) in 4.4.
9. **What does 4.3 warn about?** KIP-1274: the classic consumer protocol is heading for deprecation; plan the move to `group.protocol=consumer`.
10. **Why are odd quorum sizes used?** Majority is ⌈n/2⌉ + 1; 4 nodes tolerate one failure, same as 3, with more coordination cost.

## Related
### Prerequisites
- [[Kafka Architecture]]
- [[Topics, Partitions & Replication]]
### Builds on this
- [[Rebalancing Protocols]]
- [[Queues for Kafka (Share Groups)]]
- [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
- [[Kafka Streams Basics]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the controller quorum, the metadata log and broker fetchers on a whiteboard
- [ ] I can name when NOT to use combined mode
- [ ] I can list the headline of each 4.x release (4.0 → 4.4) from memory
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which Kafka version is our MSK cluster on, and does it expose `group.protocol=consumer` for the ledger consumers?
- [ ] Is there any client in the pipeline (Connect, a Go service, a tool) older than 2.1 that KIP-896 would break?

Sources:
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-500%3A+Replace+ZooKeeper+with+a+Self-Managed+Metadata+Quorum
- https://kafka.apache.org/blog/2025/03/18/apache-kafka-4.0.0-release-announcement/
- https://kafka.apache.org/blog/2026/02/17/apache-kafka-4.2.0-release-announcement/
- https://kafka.apache.org/blog/2026/10/22/apache-kafka-4.4.0-release-announcement/
- https://kafka.apache.org/documentation/#kraft
