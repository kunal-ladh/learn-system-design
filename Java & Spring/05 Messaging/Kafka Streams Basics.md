---
title: Kafka Streams Basics
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Kafka Streams, KStream, KTable, Stream processing topology]
priority: low
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "Kafka Streams is a client library, not a cluster: your JVM runs a topology of stateless and stateful operators over KStreams and KTables, with local RocksDB state backed by changelog topics, tasks assigned one per input partition, and exactly-once available by wrapping each task's reads, writes and commits in a Kafka transaction."
related: ["[[Kafka Consumers & Consumer Groups]]", "[[Kafka Transactions & Idempotent Producer]]", "[[Retention, Compaction & Log Segments]]", "[[KRaft & Kafka 4.x]]", "[[Rebalancing Protocols]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Kafka Streams Basics

> [!abstract] In one sentence
> Kafka Streams turns "consume, transform, aggregate, produce" into a declarative topology that runs inside your service: a `KStream` is a changelog of events, a `KTable` is the latest value per key, state lives in a local store with a compacted changelog topic for recovery, and parallelism is the number of input partitions — so it scales, fails over and guarantees delivery with nothing but Kafka.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You count transactions per merchant per 5-minute window. The pod dies. Where is the count when the replacement pod starts, how does it get it back, and what does "exactly once" mean for the count?

## Definition

**Kafka Streams** is a Java library (`kafka-streams`) for building applications that read from topics, process records, and write to topics. The programme is a **topology** of processors built with the Streams DSL (`StreamsBuilder`) or the Processor API. Core abstractions: **`KStream<K,V>`** — an unbounded sequence of records (inserts); **`KTable<K,V>`** — a changelog view where each key's latest value wins (upserts, backed by a state store); **`GlobalKTable`** — a fully replicated table on every instance for lookups. **Stateful operators** (aggregations, joins, windows) keep state in **state stores** (RocksDB by default, in-memory optional) that are made fault-tolerant by **changelog topics** (compacted). Work is split into **tasks**, one per input partition; tasks are assigned to **stream threads** across instances sharing an `application.id` (the consumer group).

## Problem solved

Writing the same thing with [[Kafka Consumers & Consumer Groups]] plus a database means hand-rolling windowing, joins, repartitioning by a new key, state recovery after a crash, and exactly-once between the input offset and the output write. Streams gives all of it with Kafka as the only dependency: state recovery is "replay the changelog", repartitioning is "write to an internal topic", exactly-once is [[Kafka Transactions & Idempotent Producer]] applied per task. The price is that it is Java-only, your state is sharded by partition (no global queries without the interactive-queries API), and the topology's internal topics are real topics you must size and monitor.

## How it works

```mermaid
flowchart LR
    src["source topic<br/>txn-posted (6 partitions)"] --> t["task per partition<br/>(6 tasks over 2 pods)"]
    t --> m["map / filter<br/>(stateless)"]
    m --> rp["repartition topic<br/>(if key changed)"]
    rp --> agg["groupByKey + windowedBy<br/>+ count (stateful)"]
    agg --> st[("RocksDB store")]
    st -->|"every write"| cl["changelog topic<br/>(compacted)"]
    agg --> sink["sink topic<br/>merchant-5m-counts"]
    cl -.->|"restore on failover"| st
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Kafka Streams Basics — How it works.excalidraw]]
> [[Kafka Streams Basics — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Topology and tasks.** `StreamsBuilder` builds a graph of sub-topologies, split wherever a repartition is needed. For each sub-topology the number of tasks equals the number of partitions of its input topics; tasks are the unit of parallelism and of assignment, spread across `num.stream.threads` threads per instance.
2. **Stateless vs stateful.** `filter`, `map`, `flatMap`, `branch`, `peek` touch no state. `groupByKey().count()/aggregate()/reduce()`, `windowedBy(...)`, and joins (`KStream-KStream` windowed, `KStream-KTable`, `KTable-KTable`) need a state store. Changing the key (`map`, `selectKey`, `groupBy`) marks the stream for repartitioning so that all records of a key reach one task.
3. **State and changelogs.** Each stateful operator has a store partitioned like its task. Every store write is also written to `<app-id>-<store>-changelog` (compacted; for windowed stores, compact+delete with retention). On failover the new owner restores the store by replaying the changelog from its last checkpoint; `num.standby.replicas` keeps warm copies on other instances to make failover fast.
4. **Time and windows.** Event time comes from the record timestamp (`TimestampExtractor`). Windows: tumbling, hopping, sliding, session. Results are emitted continuously as updates; `suppress(untilWindowCloses(...))` emits only the final result after the **grace period** for late records (`ofTimeDifferenceAndGrace`).
5. **Delivery guarantees.** `processing.guarantee=at_least_once` (default): commit interval 30 s, duplicates on crash. `exactly_once_v2` (2.5+): each task's consumed offsets, state changelog writes and output records go into one Kafka transaction per `commit.interval.ms` (100 ms default under EOS); consumers of the output use `read_committed`. 4.4's KIP-892 makes the *local* RocksDB state transactional too, so an aborted transaction no longer needs a full store wipe-and-restore.
6. **Rebalancing.** Streams uses its own assignor to keep tasks sticky and respect standbys; KIP-1071 (early access 4.1, GA with limits 4.2) moves this to the broker, the Streams counterpart of KIP-848 in [[Rebalancing Protocols]]. KIP-1034 (4.2) adds a dead-letter queue for records that fail processing or deserialisation.

Prediction answer: the count is in RocksDB on the dead pod and, more importantly, in the changelog topic; the new task restores it by replaying the changelog (or takes over a standby). With `exactly_once_v2`, the input offset, the changelog write and the output record commit atomically, so a crash can neither double-count a record nor lose one.

The relationship between a KStream of events and the KTable it aggregates into, as a table of successive states:

> [!example] KStream (events) -> KTable (count per merchant)
> ![[Kafka Streams Basics — KStream (events) -- KTable (count per merchant).excalidraw]]
> [[Kafka Streams Basics — KStream (events) -- KTable (count per merchant).excalidraw|Open in Excalidraw]] — each event upserts one key's row; the changelog topic holds exactly these row updates, compacted to the last one per key

%% excalidraw-spec
{"kind": "grid", "title": "KStream (events) -> KTable (count per merchant)", "col_labels": ["", "t1 m42 +1", "t2 m7 +1", "t3 m42 +1", "t4 m42 +1", "t5 m7 +1"], "row_labels": ["", "m42", "m7"], "rows": [ [0, 0, 0, 0, 0, 0], [0, 1, 1, 2, 3, 3], [0, 0, 1, 1, 1, 2] ], "highlight": [ [1, 4], [2, 5] ], "caption": "each event upserts one key's row; the changelog topic holds exactly these row updates, compacted to the last one per key"}
%%

## Configuration that matters

| Property | Default | Choose | Why |
|---|---|---|---|
| `application.id` | — | `<service>-<purpose>` | Consumer group + topic prefix; changing it resets everything |
| `processing.guarantee` | at_least_once | `exactly_once_v2` for money | Atomic read-process-write |
| `commit.interval.ms` | 30000 (100 under EOS) | default | Latency vs overhead |
| `num.stream.threads` | 1 | cores, ≤ tasks | Parallelism per pod |
| `num.standby.replicas` | 0 | 1 for big stores | Fast failover |
| `state.dir` | /tmp/kafka-streams | a persistent volume | Avoid full restore on every pod restart |
| `cache.max.bytes.buffering` / `statestore.cache.max.bytes` | 10 MB | larger for high-churn keys | Fewer downstream updates |
| `default.deserialization.exception.handler` | fail | `LogAndContinue` + DLQ (KIP-1034) | Poison records |
| `replication.factor` (internal topics) | -1 (broker default) | 3 | Changelog durability |
| `topology.optimization` | none | `all` | Reuse source topic as changelog |
| `group.protocol` | classic | `streams` once your broker supports KIP-1071 | Server-side task assignment |

## Code

A windowed count per merchant with EOS — the DSL shape to remember:

```java
// snippet
StreamsBuilder builder = new StreamsBuilder();
KStream<String, Txn> txns = builder.stream("txn-posted", Consumed.with(Serdes.String(), txnSerde));
txns.filter((k, t) -> t.status() == Status.POSTED)
    .selectKey((k, t) -> t.merchantId())                              // forces a repartition
    .groupByKey(Grouped.with(Serdes.String(), txnSerde))
    .windowedBy(TimeWindows.ofSizeAndGrace(Duration.ofMinutes(5), Duration.ofMinutes(1)))
    .count(Materialized.as("merchant-5m"))
    .suppress(Suppressed.untilWindowCloses(Suppressed.BufferConfig.unbounded()))
    .toStream()
    .map((w, c) -> KeyValue.pair(w.key() + "@" + w.window().start(), c))
    .to("merchant-5m-counts", Produced.with(Serdes.String(), Serdes.Long()));

Properties p = new Properties();
p.put(StreamsConfig.APPLICATION_ID_CONFIG, "ledger-merchant-counts");
p.put(StreamsConfig.BOOTSTRAP_SERVERS_CONFIG, "msk:9098");
p.put(StreamsConfig.PROCESSING_GUARANTEE_CONFIG, StreamsConfig.EXACTLY_ONCE_V2);
p.put(StreamsConfig.NUM_STANDBY_REPLICAS_CONFIG, 1);
KafkaStreams streams = new KafkaStreams(builder.build(), p);
streams.start();
```

Spring Boot wires the same through `@EnableKafkaStreams` and a `StreamsBuilder` bean (`spring.kafka.streams.*` properties).

What a tumbling window with a grace period does, in compiling Java: records are bucketed by event time, late records within grace still update, and a window emits its final value only when stream time passes `end + grace`.

```java
import java.util.*;

/** Tumbling-window count per key with a grace period and suppress-until-close semantics. */
class TumblingWindowCount {
    final long sizeMs, graceMs;
    final Map<String, Map<Long, Long>> counts = new HashMap<>();   // key -> windowStart -> count
    final TreeSet<Long> openWindows = new TreeSet<>();
    long streamTime = Long.MIN_VALUE;

    TumblingWindowCount(long sizeMs, long graceMs) { this.sizeMs = sizeMs; this.graceMs = graceMs; }

    /** Returns the windows that closed because of this record's timestamp (what suppress would emit). */
    List<Map.Entry<Long, Map<String, Long>>> process(String key, long timestamp) {
        streamTime = Math.max(streamTime, timestamp);                 // stream time only moves forward
        long start = timestamp - Math.floorMod(timestamp, sizeMs);
        if (start + sizeMs + graceMs > streamTime) {                  // not yet closed: update
            counts.computeIfAbsent(key, k -> new HashMap<>()).merge(start, 1L, Long::sum);
            openWindows.add(start);
        }                                                            // else: too late, dropped (Streams counts it as a skipped record)
        List<Map.Entry<Long, Map<String, Long>>> closed = new ArrayList<>();
        while (!openWindows.isEmpty() && openWindows.first() + sizeMs + graceMs <= streamTime) {
            long w = openWindows.pollFirst();
            Map<String, Long> result = new TreeMap<>();
            for (var e : counts.entrySet()) {
                Long c = e.getValue().remove(w);
                if (c != null) result.put(e.getKey(), c);
            }
            closed.add(Map.entry(w, result));
        }
        return closed;
    }
}
```

**Time** O(keys) per closed window · **Space** O(keys × open windows)

## Failure modes

> [!warning] Streams pitfalls
> - **Changing `application.id`** or the topology shape (adding a stateful operator mid-graph) renames internal topics; state is "lost" and rebuilt from the beginning of the inputs. Name stores explicitly (`Materialized.as`) and treat the topology as a schema.
> - **`state.dir` on ephemeral disk** means every pod restart is a full changelog restore; on Kubernetes give it a PVC or set standbys.
> - **Skipped late records** are silent unless you monitor `dropped-records-total`; the grace period is a business decision, not a default.
> - **Repartition topics with the broker default partition count** silently cap parallelism; create them (or set `Repartitioned.numberOfPartitions`).
> - **EOS with a slow commit interval** holds transactions open; consumers with `read_committed` see output only at commit, so `commit.interval.ms` is your end-to-end latency.
> - **One hot key** is one hot task; the same fix as in [[Kafka Operations — Lag, Hot Partitions & Monitoring]].
> - **Streams is a JVM library.** A Node/NestJS service cannot share the state; the output topic is the contract.

## How it shows up at work

You do not run Kafka Streams today; the bulk transaction sync on the ledger service is a plain consumer with a rate limiter. The interview value of this note is the comparison: when an interviewer asks "how would you compute per-merchant counts in near real time", the Streams answer (windowed `count` + changelog state + EOS) is cleaner than "consumer + Redis counters", and you should be able to say why you would still pick the consumer + Redis shape in a polyglot shop (Node services need to read the counts; Redis is already there). The HLD vault's Kafka note covers the stream-processing architecture at the system level; this is the library-level view.

## Interview questions

1. **KStream vs KTable?** A KStream is an append-only sequence of events; a KTable is the latest value per key (an upsert view) backed by a store.
2. **How is Kafka Streams parallelised?** One task per input partition, tasks over stream threads over instances with the same `application.id`.
3. **How does state survive a crash?** Every store write goes to a compacted changelog topic; the new task replays it, or a standby replica takes over.
4. **What does `exactly_once_v2` do?** Wraps each task's offsets, changelog writes and outputs in one Kafka transaction per commit interval.
5. **When does a repartition happen?** Whenever the key changes before a stateful operation; it writes to an internal topic.
6. **What is a grace period?** How long after a window's end late records are still accepted; `suppress` emits the final result after it.
7. **What is new for Streams in Kafka 4.2–4.4?** KIP-1071 broker-side rebalance (GA with limits 4.2), KIP-1034 DLQ (4.2), KIP-892 transactional state stores (4.4).
8. **Why not Streams for a polyglot team?** It is JVM-only and state is local; non-Java consumers only see the output topics.

## Related
### Prerequisites
- [[Kafka Consumers & Consumer Groups]]
- [[Kafka Transactions & Idempotent Producer]]
### Builds on this
- [[Retention, Compaction & Log Segments]]
- [[KRaft & Kafka 4.x]]
- [[Rebalancing Protocols]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw a topology with a repartition, a store and its changelog on a whiteboard
- [ ] I can name when NOT to use Kafka Streams
- [ ] I can explain how EOS applies to a stateful task
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Would the per-merchant aggregates the inventory manager needs be simpler as a Streams app than as a consumer writing to Redis?
- [ ] Does our MSK version support `group.protocol=streams` (KIP-1071)?

Sources:
- https://kafka.apache.org/documentation/streams/
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-1071%3A+Streams+Rebalance+Protocol
- https://kafka.apache.org/blog/2026/02/17/apache-kafka-4.2.0-release-announcement/
- https://kafka.apache.org/blog/2026/10/22/apache-kafka-4.4.0-release-announcement/
