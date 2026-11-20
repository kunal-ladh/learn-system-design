---
title: Kafka Operations — Lag, Hot Partitions & Monitoring
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Consumer lag, Hot partition, Kafka monitoring, Under-replicated partitions, Kafka Datadog]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "Consumer lag is log-end offset minus committed offset per partition and only means something as a trend and in time units; hot partitions come from skewed keys and are fixed by changing the key or the partitioner, not by adding partitions; and the broker metrics that page you are under-replicated partitions, offline partitions, active controller count and request-handler idle percent."
related: ["[[Kafka Consumers & Consumer Groups]]", "[[Topics, Partitions & Replication]]", "[[Rebalancing Protocols]]", "[[Spring Kafka Essentials]]", "[[Kafka Storage Internals]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Kafka Operations — Lag, Hot Partitions & Monitoring

> [!abstract] In one sentence
> Running Kafka in production is three questions asked continuously — are consumers keeping up (lag per partition, as a time), is load balanced (bytes and lag per partition, key skew), and is the cluster healthy (ISR, offline partitions, controller, disk, request queues) — and the answers come from the broker's JMX metrics, the consumer group's committed offsets and the client's own `records-lag-max`, all of which Datadog's Kafka integrations already collect.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Lag on `ledger-sync` is a flat 50,000 messages for an hour. Is that an incident? What one extra number turns the answer from "it depends" into "yes" or "no"?

## Definition

- **Consumer lag** for (group, partition) = **log-end offset (LEO)** − **committed offset**. Summed across partitions it is the group's lag; it is also exposed by the client as `records-lag-max` (largest lag of any partition assigned to this consumer, measured against the *fetched* position, not the committed one).
- **Hot partition**: one partition receiving disproportionate bytes or records because the key distribution is skewed (one big merchant, one null key before Kafka 2.4's sticky partitioner), or being consumed slower because its records are expensive.
- **Under-replicated partition (URP)**: a partition whose ISR is smaller than its replication factor; **offline partition**: no leader available (ISR empty, `unclean.leader.election.enable=false`).
- **Burrow-style evaluation**: lag is healthy if the committed offset keeps advancing, regardless of absolute lag; it is an incident when the committed offset stalls or lag grows monotonically.

## Problem solved

Lag as a raw count is misleading: 50,000 on a topic doing 10,000/s is five seconds; on a topic doing 10/s it is 83 minutes. A single partition with 10× the traffic caps throughput at one consumer's speed while the other partitions idle, and adding partitions does nothing for it. Broker health is invisible from the application unless you watch replication. This note gives you the metric set and the reasoning to find the real cause: producer skew, consumer slowness, rebalance churn, or broker trouble — the four root causes of "Kafka is slow".

## How it works

```mermaid
flowchart TD
    sym["lag rising"] --> q1{"committed offset<br/>advancing?"}
    q1 -->|"no"| q2{"rebalances in<br/>last 10 min?"}
    q2 -->|"yes"| rb["max.poll.interval.ms storm<br/>see Rebalancing Protocols"]
    q2 -->|"no"| stuck["consumer stuck:<br/>blocking retry, deadlock, DLT down"]
    q1 -->|"yes"| q3{"lag on all partitions<br/>or one?"}
    q3 -->|"one"| hot["hot partition:<br/>key skew or slow key"]
    q3 -->|"all"| q4{"produce rate ><br/>consume rate?"}
    q4 -->|"yes"| scale["scale consumers up to<br/>partition count, then partitions"]
    q4 -->|"no"| broker["broker side: URP, ISR shrink,<br/>disk, request queue"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Kafka Operations — Lag, Hot Partitions & Monitoring — How it works.excalidraw]]
> [[Kafka Operations — Lag, Hot Partitions & Monitoring — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Measuring lag.** Three sources, three meanings. (a) `kafka-consumer-groups.sh --describe` and Datadog's `kafka.consumer_lag` read `__consumer_offsets` vs LEO: this is *committed* lag — what would be replayed on a crash. (b) The client's `records-lag-max` and per-partition `records-lag` compare the fetch position to LEO: *fetched* lag, which ignores uncommitted in-flight work. (c) Time lag: `now − timestamp of the record at the committed offset`, the only version a product owner understands; derive it with `offsetsForTimes` or Burrow/kminion-style exporters.
2. **Reading lag.** Flat lag with advancing offsets = steady state, fine. Growing lag with advancing offsets = under-provisioned (consumers slower than producers). Flat or growing lag with *stalled* offsets = stuck consumer. Sawtooth lag = batch jobs or rebalances. Lag on one partition = hot key or slow key.
3. **Hot partitions.** The default partitioner hashes the key (murmur2) mod partition count; one key always lands on one partition. If `merchant-42` is 30 % of traffic, that partition is 30 % of traffic. Fixes, in order: make the key finer (`merchant:customer`), use a custom partitioner that spreads known-hot keys over a sub-range (ordering per key is then lost — decide), or if ordering is not needed, null keys with the default partitioner's sticky behaviour (KIP-480, 2.4; KIP-794 in 3.3 made it uniform-sticky and added `partitioner.adaptive.partitioning.enable`, which prefers faster brokers). Adding partitions makes it worse: existing keys remap and ordering breaks during the change.
4. **Broker metrics that page.** `UnderReplicatedPartitions` > 0 for more than a minute; `OfflinePartitionsCount` > 0; `ActiveControllerCount` ≠ 1 across the cluster; `IsrShrinksPerSec` sustained; `RequestHandlerAvgIdlePercent` < 0.3; `NetworkProcessorAvgIdlePercent` < 0.3; `LogFlushRateAndTimeMs` high; disk usage; `RequestQueueSize`; per-request `TotalTimeMs` p99 for Produce and Fetch. On MSK these arrive as CloudWatch metrics (`UnderReplicatedPartitions`, `OfflinePartitionsCount`, `KafkaDataLogsDiskUsed`, `CpuUser`) and Datadog pulls them via the AWS integration; JMX-level detail needs the open-monitoring (Prometheus) exporter.
5. **Producer metrics.** `record-error-rate`, `record-retry-rate`, `request-latency-avg`, `batch-size-avg` (is ZSTD batching working?), `compression-rate-avg`, `buffer-available-bytes` (near zero = `max.block.ms` stalls ahead), `record-queue-time-avg`.
6. **Consumer metrics.** `records-lag-max`, `fetch-latency-avg`, `commit-latency-avg`, `rebalance-rate-per-hour` and `failed-rebalance-rate-per-hour`, `last-poll-seconds-ago` (the early warning for `max.poll.interval.ms`), `poll-idle-ratio-avg`.
7. **Capacity rules of thumb.** Partitions ≥ max consumers you will ever run × pods; one consumer thread sustains roughly single-digit MB/s of JSON work with DB writes, far more for pass-through; keep per-broker partition replicas in the low thousands; keep disk under 70 %.

Prediction answer: not necessarily — you need the committed offset's movement (or the time lag). If the offset is advancing and the time lag is seconds, 50,000 is just the pipeline's buffer; if the offset is stalled, it is an incident regardless of the number.

Here is one group's lag per partition after a hot-key incident — the shape to recognise on a dashboard.

> [!example] ledger-sync lag per partition (messages)
> ![[Kafka Operations — Lag, Hot Partitions & Monitoring — ledger-sync lag per partition (messages).excalidraw]]
> [[Kafka Operations — Lag, Hot Partitions & Monitoring — ledger-sync lag per partition (messages).excalidraw|Open in Excalidraw]] — seven partitions are idle-ish; one carries the backlog — adding partitions or consumers will not help, changing the key or the partitioner will

%% excalidraw-spec
{"kind": "array", "title": "ledger-sync lag per partition (messages)", "values": [120, 95, 48210, 110, 130, 88, 101, 97], "pointers": {"merchant-42 lands here": 2}, "highlight": [2], "caption": "seven partitions are idle-ish; one carries the backlog — adding partitions or consumers will not help, changing the key or the partitioner will"}
%%

## Configuration that matters

| Metric / setting | Source | Alert when | Why |
|---|---|---|---|
| committed lag per partition | `kafka-consumer-groups`, Datadog `kafka.consumer_lag` | growing 10 min **and** offset stalled | Replay size on crash |
| time lag (seconds) | exporter / derived | > your SLO (e.g. 60 s for ledger sync) | Business meaning |
| `records-lag-max` | consumer JMX | sustained growth | Fetch-side view |
| `last-poll-seconds-ago` | consumer JMX | > 0.5 × `max.poll.interval.ms` | Rebalance early warning |
| `rebalance-rate-per-hour` | consumer JMX | > a few per hour outside deploys | Storm detection |
| `UnderReplicatedPartitions` | broker | > 0 for 60 s | Durability at risk |
| `OfflinePartitionsCount` | broker | > 0 | Unavailable data |
| `ActiveControllerCount` | broker | sum ≠ 1 | Split or missing controller |
| `RequestHandlerAvgIdlePercent` | broker | < 0.3 | Broker CPU-bound |
| `KafkaDataLogsDiskUsed` | MSK CloudWatch | > 70 % | Retention cannot save you quickly |
| `record-error-rate` | producer JMX | > 0 | Sends failing after retries |
| `buffer-available-bytes` | producer JMX | near 0 | Producer about to block |
| `num.partitions` per topic | topic config | — | Plan for consumer count × 2 |

## Code

Computing committed lag and spotting a hot partition with the `AdminClient` — the same calls `kafka-consumer-groups.sh` makes:

```java
// snippet
try (Admin admin = Admin.create(Map.of("bootstrap.servers", "msk:9098"))) {
    Map<TopicPartition, OffsetAndMetadata> committed =
            admin.listConsumerGroupOffsets("ledger-service").partitionsToOffsetAndMetadata().get();
    Map<TopicPartition, OffsetSpec> latest = new HashMap<>();
    committed.keySet().forEach(tp -> latest.put(tp, OffsetSpec.latest()));
    var ends = admin.listOffsets(latest).all().get();
    for (var tp : committed.keySet()) {
        long lag = ends.get(tp).offset() - committed.get(tp).offset();
        meters.gauge("kafka.lag", Tags.of("topic", tp.topic(), "partition", String.valueOf(tp.partition())), lag);
    }
}
```

The lag arithmetic and the hot-partition and stall detectors, in compiling Java — what you would put behind a Datadog monitor if the integration did not exist:

```java
import java.util.*;

class LagAnalyzer {
    record Partition(int id, long logEnd, long committed, long previousCommitted) {
        long lag() { return logEnd - committed; }
        boolean stalled() { return committed == previousCommitted; }
    }
    enum Verdict { HEALTHY, UNDER_PROVISIONED, STUCK, HOT_PARTITION }

    /** Classify a group's state from two successive samples. */
    static Verdict classify(List<Partition> parts, long previousTotalLag) {
        long total = 0, max = 0; int hot = -1; boolean anyStalled = false;
        for (Partition p : parts) {
            total += p.lag();
            if (p.lag() > max) { max = p.lag(); hot = p.id(); }
            anyStalled |= p.stalled() && p.lag() > 0;
        }
        if (anyStalled) return Verdict.STUCK;                     // offset not moving with work left
        double mean = total / (double) parts.size();
        if (parts.size() > 1 && max > 5 * mean && max > 1_000) return Verdict.HOT_PARTITION;
        if (total > previousTotalLag * 1.1 && total > 1_000) return Verdict.UNDER_PROVISIONED;
        return Verdict.HEALTHY;
    }

    /** Which partition a key lands on with the default partitioner (murmur2-like here, hash & mask for clarity). */
    static int partitionFor(String key, int partitions) {
        return (key.hashCode() & 0x7fffffff) % partitions;
    }

    /** Share of traffic the hottest key would put on one partition. */
    static double hottestShare(Map<String, Long> recordsPerKey) {
        long total = 0, max = 0;
        for (long v : recordsPerKey.values()) { total += v; max = Math.max(max, v); }
        return total == 0 ? 0 : max / (double) total;
    }
}
```

**Time** O(partitions + keys) · **Space** O(1)

Useful commands:

```bash
# snippet
kafka-consumer-groups.sh --bootstrap-server msk:9098 --describe --group ledger-service
kafka-consumer-groups.sh --bootstrap-server msk:9098 --group ledger-service --reset-offsets --to-datetime 2026-11-04T10:00:00.000 --topic ledger-sync --execute
kafka-topics.sh --bootstrap-server msk:9098 --describe --under-replicated-partitions
kafka-log-dirs.sh --bootstrap-server msk:9098 --describe --topic-list ledger-sync   # bytes per partition per broker
```

## Failure modes

> [!warning] Operations pitfalls
> - **Alerting on absolute lag** pages at every traffic peak and misses a stalled consumer with a small backlog. Alert on stalled offsets and time lag.
> - **Adding partitions to fix a hot key** remaps every key and breaks ordering during the change; it does not split the hot key.
> - **Scaling consumers past the partition count** idles the extra pods (one consumer per partition per group).
> - **Resetting offsets while the group is live** fails (`--reset-offsets` needs an inactive group); stop the pods first and know the replay cost downstream.
> - **A replay of days of data** evicts the page cache and slows every other consumer on those brokers ([[Kafka Storage Internals]]); throttle with `max.poll.records` and a rate limiter.
> - **Watching `records-lag-max` only** hides committed lag: a consumer that fetches but never commits looks healthy until it restarts.
> - **URP ignored during a broker restart** becomes data loss if a second broker fails before the ISR recovers; wait for URP = 0 between rolling restarts (MSK does this for you).

## How it shows up at work

Your rebalancing incident ([[Rebalancing Protocols]]) was diagnosed through this note's flowchart: lag rising, committed offsets stalled, rebalance rate up — not a hot partition and not a broker issue. The bulk transaction sync on the ledger service is the other case: lag rises during the bulk window by design, so the monitor should be on time lag against the sync SLO and on offset movement, not on the count. For the MSK migration, say what you watched during cut-over: `UnderReplicatedPartitions` and `OfflinePartitionsCount` on the new cluster, producer `record-error-rate` and `compression-rate-avg` after the ZSTD switch, and consumer lag converging to zero on each group. Datadog's Kafka consumer integration gives the committed lag; the Spring Kafka Micrometer bindings (`spring.kafka.listener.observation-enabled` plus the client's JMX metrics via `KafkaClientMetrics`) give the per-pod view.

## Interview questions

1. **Define consumer lag.** Log-end offset minus committed offset, per partition; sum for the group; convert to time for SLOs.
2. **Flat lag for an hour: incident?** Only if the committed offset is not advancing or the time lag breaches the SLO.
3. **How do you detect a hot partition and what fixes it?** Per-partition bytes-in/lag skew; fix the key or partitioner — more partitions do not split one key.
4. **Why can you not scale consumers beyond partitions?** Each partition is owned by exactly one consumer in a group.
5. **Which broker metrics page you?** URP > 0, offline partitions > 0, active controller count ≠ 1, request-handler idle < 30 %, disk > 70 %.
6. **What does `last-poll-seconds-ago` warn about?** An upcoming `max.poll.interval.ms` breach and rebalance.
7. **How do you replay from a timestamp?** Stop the group, `--reset-offsets --to-datetime`, restart with idempotent consumers and a throttle.
8. **What changes with ZSTD on the wire?** Lower bytes-in/out and disk, higher `compression-rate-avg`; CPU moves to producers and consumers.

## Related
### Prerequisites
- [[Kafka Consumers & Consumer Groups]]
- [[Topics, Partitions & Replication]]
### Builds on this
- [[Rebalancing Protocols]]
- [[Spring Kafka Essentials]]
- [[Kafka Storage Internals]]
- [[Spring Kafka Error Handling, Retries & DLT]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the lag-diagnosis decision tree on a whiteboard
- [ ] I can name when NOT to add partitions
- [ ] I can list the five broker metrics that page and say why
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which lag metric do our Datadog monitors use today — committed lag, `records-lag-max`, or time lag?
- [ ] What is the actual key distribution on `ledger-sync`; is any merchant above 10 % of traffic?

Sources:
- https://kafka.apache.org/documentation/#monitoring
- https://docs.aws.amazon.com/msk/latest/developerguide/metrics-details.html
- https://docs.datadoghq.com/integrations/kafka/
