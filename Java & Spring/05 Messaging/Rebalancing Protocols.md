---
title: Rebalancing Protocols
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Consumer rebalance, Cooperative sticky, KIP-848, Static membership]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "A rebalance is how the group coordinator moves partition ownership when membership or subscription changes; eager stops the world, cooperative-sticky moves only what must move, and KIP-848 moves the whole computation server-side — and most production 'rebalance storms' are really max.poll.interval.ms being exceeded."
related: ["[[Kafka Consumers & Consumer Groups]]", "[[Offsets & Commit Strategies]]", "[[Spring Kafka Essentials]]", "[[Kafka Operations — Lag, Hot Partitions & Monitoring]]", "[[KRaft & Kafka 4.x]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Rebalancing Protocols

> [!abstract] In one sentence
> Rebalancing reassigns partitions among group members; the eager protocol revokes every partition from everyone for every change, cooperative-sticky revokes only the partitions that actually move, and the KIP-848 consumer protocol (GA in Kafka 4.0) replaces the client-side JoinGroup/SyncGroup dance with server-computed, heartbeat-delivered incremental assignments.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Ten pods, ten partitions, eager protocol. Kubernetes evicts one pod. How many partitions stop being consumed, and for how long — and does the answer change with cooperative-sticky?

## Definition

A **rebalance** is the coordinator-driven process that produces a new partition → member assignment for a consumer group. It is triggered by a member joining, leaving (gracefully or by timeout), changing its subscription, or by the subscribed topics' partition count changing. The **protocol** decides *how* ownership moves: the classic protocol (`group.protocol=classic`) runs a client-side JoinGroup → SyncGroup round in which one member (the group leader) computes the assignment with a pluggable **assignor**, and the assignor's *rebalance protocol* is either **eager** (`RangeAssignor`, `RoundRobinAssignor`, `StickyAssignor`) or **cooperative** (`CooperativeStickyAssignor`). The new **consumer protocol** (`group.protocol=consumer`, KIP-848) has no JoinGroup: the coordinator computes assignments and delivers them incrementally via `ConsumerGroupHeartbeat`.

## Problem solved

Eager rebalancing was designed for simplicity: everyone drops everything, everyone re-joins, one member decides. With a few members it is a sub-second blip. With fifty pods on Kubernetes, every rolling deploy, every eviction and every slow batch becomes a full stop of the group, followed by duplicate processing of whatever was in flight — and a slow member that rejoins late can cascade into a second rebalance. Cooperative rebalancing (KIP-429, Kafka 2.4) and then the server-side protocol (KIP-848, 4.0) exist to make membership changes local and cheap.

## How it works

```mermaid
sequenceDiagram
    participant A as Member A
    participant B as Member B
    participant C as Coordinator
    Note over A,C: Classic eager: member B joins
    B->>C: JoinGroup
    C-->>A: heartbeat says REBALANCE_IN_PROGRESS
    A->>A: onPartitionsRevoked(all)
    A->>C: JoinGroup
    C-->>A: you are leader, members=[A,B]
    A->>C: SyncGroup(assignment)
    C-->>B: SyncGroup(your partitions)
    C-->>A: SyncGroup(your partitions)
    Note over A,C: Everyone stopped between revoke and assign
```

```mermaid
sequenceDiagram
    participant A as Member A
    participant B as Member B
    participant C as Coordinator (KIP-848)
    B->>C: ConsumerGroupHeartbeat(join)
    C->>C: compute target: A keeps P0,P1 and B gets P2
    C-->>A: heartbeat: epoch 5, revoke P2
    A->>A: commit + onPartitionsRevoked(P2)
    A->>C: heartbeat: ack epoch 5, owned=[P0,P1]
    C-->>B: heartbeat: epoch 5, assign P2
    Note over A,C: P0,P1 never stopped
```

1. **Eager (classic).** Any trigger makes every member revoke *all* partitions, re-join, and wait for the leader's assignment. Two full round trips; the group is dark in between; offsets must be committed in `onPartitionsRevoked` or you replay.
2. **Cooperative-sticky (classic, KIP-429).** Same JoinGroup/SyncGroup machinery, but the assignor (`CooperativeStickyAssignor`) first computes an assignment that keeps existing ownership (sticky) and only revokes partitions that must move; members keep consuming the rest. A second, lighter rebalance then hands the revoked partitions to their new owners. Mixing eager and cooperative assignors in one group is an error; migrating requires listing both strategies for one rolling deploy.
3. **KIP-848 consumer protocol (4.0 GA).** The coordinator keeps a *target assignment* and a *group epoch*. Each member heartbeats with its current owned partitions and epoch; the coordinator replies with partitions to revoke or add. Assignment is computed on the broker by a server-side assignor (`group.remote.assignor`: `uniform` by default, or `range`), so there is no group leader, no SyncGroup, and a single slow member cannot block the others. Client-side `session.timeout.ms`, `heartbeat.interval.ms` and `partition.assignment.strategy` are ignored; the broker's `group.consumer.session.timeout.ms` (45 s) and `group.consumer.heartbeat.interval.ms` (5 s) apply. `max.poll.interval.ms` still applies — it is enforced by the client.
4. **Static membership (KIP-345).** With `group.instance.id` set, a member that disconnects and returns within `session.timeout.ms` gets its old partitions back with no rebalance at all. Pair it with a *longer* session timeout (e.g. 60–120 s) so a pod restart fits inside it; with 4.1's `close(CloseOptions)` you can choose not to leave the group on shutdown.
5. **Triggers.** Join; leave (`close()`, `unsubscribe()`); session timeout; `max.poll.interval.ms` exceeded (the client proactively leaves); subscription change (including regex matching a new topic); partition count change; coordinator failover.
6. **Kafka Streams.** 4.1 shipped KIP-1071 (server-side Streams rebalance protocol) as early access, GA with limits in 4.2 — the same idea for Streams' task assignment.

Prediction answer: eager — all ten partitions stop for the duration of two JoinGroup/SyncGroup rounds plus `session.timeout.ms` if the pod died without leaving (up to 45 s). Cooperative — nine partitions never stop; only the evicted pod's partition waits for the session timeout and then moves. KIP-848 — the same as cooperative, but the move is a single heartbeat round.

## The `max.poll.interval.ms` trap

Rebalances caused by *dead* members are rare. Rebalances caused by *slow* members are the common production incident, and they look like this:

```mermaid
flowchart TD
    slow["batch takes > max.poll.interval.ms<br/>(slow DB, downstream timeout)"] --> leave["client sends LeaveGroup"]
    leave --> rb["rebalance: partitions move"]
    rb --> dup["new owner replays from<br/>last committed offset"]
    dup --> more["new owner now has more<br/>partitions and the same slow DB"]
    more --> slow
    slow -.->|"fix"| f1["smaller max.poll.records"]
    slow -.->|"fix"| f2["bigger max.poll.interval.ms"]
    slow -.->|"fix"| f3["pause() + async workers"]
    slow -.->|"fix"| f4["cooperative / KIP-848 +<br/>group.instance.id"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Rebalancing Protocols — The max.poll.interval.ms trap.excalidraw]]
> [[Rebalancing Protocols — The max.poll.interval.ms trap.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).


The three numbers that must agree: `max.poll.records × worst-case per-record time < max.poll.interval.ms`, with headroom for a downstream timeout (a 30 s HTTP timeout times 100 records is already 50 minutes). The protocol choice decides the blast radius; the poll budget decides whether there is a storm at all.

## Configuration that matters

| Property | Where | Default | Choose | Why |
|---|---|---|---|---|
| `group.protocol` | client | classic | `consumer` | KIP-848; classic warns in 4.3 (KIP-1274) ahead of deprecation |
| `group.remote.assignor` | client (KIP-848) | uniform | uniform | Server-side assignor name |
| `partition.assignment.strategy` | client (classic) | Range, CooperativeSticky | `CooperativeStickyAssignor` | Incremental rebalances |
| `group.instance.id` | client | null | `<app>-<pod-ordinal>` | Static membership |
| `session.timeout.ms` | client (classic) | 45000 | 45–120 s with static membership | Dead-member detection |
| `heartbeat.interval.ms` | client (classic) | 3000 | ≤ session/3 | Liveness ping |
| `group.consumer.session.timeout.ms` | broker (KIP-848) | 45000 | default | Same role, server-side |
| `group.consumer.heartbeat.interval.ms` | broker (KIP-848) | 5000 | default | Same role, server-side |
| `max.poll.interval.ms` | client | 300000 | sized to the batch | Stuck-member detection |
| `max.poll.records` | client | 500 | 50–200 for slow handlers | Poll budget |
| `group.coordinator.rebalance.protocols` | broker | classic,consumer | both | Deprecated in 4.3 (KIP-1237); MSK sets it |

## Code

A compiling sticky assignor in miniature: keep what each member already owns, hand out only orphans, and report the minimal revocation set. This is the core idea behind both `CooperativeStickyAssignor` and the server-side uniform assignor.

```java
import java.util.*;

class StickyAssign {
    /** Returns the new assignment; revocations = partitions that change owner. */
    static Map<String, Set<Integer>> assign(Map<String, Set<Integer>> current, Set<String> members, int partitions) {
        Map<String, Set<Integer>> next = new TreeMap<>();
        for (String m : members) next.put(m, new TreeSet<>());
        Set<Integer> unowned = new TreeSet<>();
        for (int p = 0; p < partitions; p++) unowned.add(p);
        for (var e : current.entrySet()) {                // keep ownership of surviving members
            if (!members.contains(e.getKey())) continue;
            for (int p : e.getValue()) if (unowned.remove(p)) next.get(e.getKey()).add(p);
        }
        int target = (int) Math.ceil(partitions / (double) members.size());
        for (var e : next.entrySet()) {                   // shed excess from overloaded members
            while (e.getValue().size() > target) {
                Integer p = ((TreeSet<Integer>) e.getValue()).last();
                e.getValue().remove(p); unowned.add(p);
            }
        }
        for (int p : unowned) {                           // give orphans to the least-loaded member
            String least = null;
            for (var e : next.entrySet())
                if (least == null || e.getValue().size() < next.get(least).size()) least = e.getKey();
            next.get(least).add(p);
        }
        return next;
    }

    static Set<Integer> revoked(Map<String, Set<Integer>> before, Map<String, Set<Integer>> after) {
        Set<Integer> moved = new TreeSet<>();
        for (var e : before.entrySet())
            for (int p : e.getValue())
                if (!after.getOrDefault(e.getKey(), Set.of()).contains(p)) moved.add(p);
        return moved;
    }
}
```

**Time** O(members × partitions) · **Space** O(partitions)

Spring configuration for the new protocol plus static membership:

```yaml
spring:
  kafka:
    consumer:
      group-id: ledger-sync
      properties:
        group.protocol: consumer
        group.instance.id: ${HOSTNAME}      # StatefulSet ordinal or stable pod name
        max.poll.interval.ms: 600000
      max-poll-records: 100
```

## Failure modes

> [!warning] Rebalance pitfalls
> - **Eager + many pods + rolling deploy** = one full-stop rebalance per pod restart. Switch to cooperative or KIP-848 before scaling the group.
> - **Mixed assignors** (one deploy with `CooperativeSticky`, old pods with `Range`) fail with an "incompatible rebalance protocol" error unless both are listed during the migration deploy.
> - **Static membership with a short session timeout** gives you the bookkeeping cost and none of the benefit; the pod must come back within `session.timeout.ms`.
> - **`group.instance.id` reused by two live pods** → the second fences the first (`FencedInstanceIdException`). Use the ordinal, not the app name.
> - **Committing in `onPartitionsRevoked` with `commitAsync`** — the callback returns before the commit lands; use `commitSync` there.
> - **KIP-848 on a broker that has not enabled it** — MSK versions matter; check `group.coordinator.rebalance.protocols` includes `consumer`.

## How it shows up at work

Your production rebalancing fix is the interview story for this note. The shape to tell it in: symptom (lag climbing, "member left group, poll() not called" logs, duplicates downstream), diagnosis (batch time vs `max.poll.interval.ms`, eager protocol multiplying the blast radius on every pod event), fix (poll budget — `max.poll.records` down, interval up to match the slowest downstream call; cooperative-sticky so one pod no longer stops the group; static membership for pods that restart often), verification (rebalance count and lag in Datadog, duplicates gone). On MSK 4.x the next step is `group.protocol=consumer`, which also removes the client-side session and heartbeat tuning entirely. The specifics — which service, which numbers — are yours to fill in from the incident timeline; the mechanism above is what the interviewer is checking you understand.

## Interview questions

1. **What triggers a rebalance?** Member join/leave, session timeout, poll interval exceeded, subscription change, partition count change, coordinator move.
2. **Eager vs cooperative in one sentence each?** Eager revokes everything from everyone; cooperative revokes only partitions that change owner, over two light rounds.
3. **What does KIP-848 change?** Assignment computed on the coordinator and delivered incrementally through heartbeats; no group leader, no JoinGroup/SyncGroup, per-member epochs; session/heartbeat timings become broker config.
4. **Why does `max.poll.interval.ms` cause rebalances when the process is healthy?** The heartbeat thread leaves the group on the app's behalf when `poll()` is late; Kafka cannot tell "slow" from "stuck".
5. **What is static membership and when do you use it?** `group.instance.id` keeps assignment across quick restarts without a rebalance; use for stateful or slow-start consumers on Kubernetes.
6. **How do you migrate from eager to cooperative without downtime?** Rolling deploy with both strategies listed, then a second deploy with only cooperative.
7. **Why is a "rebalance storm" self-sustaining?** Each rebalance replays from the committed offset and gives survivors more partitions, so the next batch is slower still.
8. **Does cooperative rebalancing reduce duplicates?** Yes for partitions that do not move; partitions that move still replay from the last commit, so commit in `onPartitionsRevoked`.

## Related
### Prerequisites
- [[Kafka Consumers & Consumer Groups]]
### Builds on this
- [[Offsets & Commit Strategies]]
- [[Spring Kafka Essentials]]
- [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
- [[KRaft & Kafka 4.x]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw eager vs cooperative vs KIP-848 sequences on a whiteboard
- [ ] I can name when NOT to use static membership
- [ ] I can tell the production incident with symptom, cause, fix and verification in two minutes
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What were the exact `max.poll.records` / `max.poll.interval.ms` values before and after the incident fix?
- [ ] Does our MSK version expose `group.coordinator.rebalance.protocols=classic,consumer` so we can turn on KIP-848 per service?

Sources:
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-429%3A+Kafka+Consumer+Incremental+Rebalance+Protocol
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-345%3A+Introduce+static+membership+protocol+to+reduce+consumer+rebalances
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-848%3A+The+Next+Generation+of+the+Consumer+Rebalance+Protocol
- https://kafka.apache.org/blog/2025/03/18/apache-kafka-4.0.0-release-announcement/
- https://kafka.apache.org/blog/2026/02/17/apache-kafka-4.2.0-release-announcement/
