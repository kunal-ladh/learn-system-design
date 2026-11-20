---
title: Kafka Producers
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [KafkaProducer, Producer internals]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "The producer is an asynchronous batching pipeline — serialize, partition, accumulate per partition, send per broker — and its handful of settings (acks, idempotence, in-flight, linger, batch, compression, delivery timeout) decide throughput, ordering and whether a retry can duplicate or reorder."
related: ["[[Kafka Architecture]]", "[[Topics, Partitions & Replication]]", "[[Kafka Transactions & Idempotent Producer]]", "[[Delivery Semantics & Exactly-Once in Kafka]]", "[[Spring Kafka Essentials]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Kafka Producers

> [!abstract] In one sentence
> `KafkaProducer.send()` never talks to a broker — it appends to an in-memory batch per partition and a background sender thread ships full-or-expired batches to each leader, which is why ordering, retries and latency are all properties of the batch pipeline rather than of your call.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `send()` returns a `Future`. If you call `send()` 1,000 times in a loop without `get()` and the broker is down, when do you first find out — and from which thread?

## Definition

`KafkaProducer<K,V>` is a thread-safe client that turns `ProducerRecord(topic, partition?, key?, value, headers, timestamp?)` into bytes with serializers, chooses a partition, appends the record to a `RecordAccumulator` batch for that partition, and lets a single **Sender** I/O thread drain ready batches into per-broker `Produce` requests. Delivery outcome arrives through the returned `Future<RecordMetadata>` or the `Callback`. Since Kafka 3.0 the defaults are `acks=all` and `enable.idempotence=true`, so the stock producer is already duplicate-free across retries within a session.

## Problem solved

Per-record network round trips would cap a producer at a few thousand records per second and would make "did it land, and in order?" a per-call question. Batching per partition amortises the request cost, compression of a batch beats compression of a record, and sequence numbers on each batch let the broker drop a retried duplicate instead of appending it twice.

## How it works

```mermaid
flowchart LR
    app["send(record)"] --> ser["Serializer<br/>key, value"]
    ser --> part["Partitioner<br/>murmur2(key) % n"]
    part --> acc["RecordAccumulator<br/>batch per partition"]
    acc -->|"batch.size full or linger.ms"| snd["Sender thread"]
    snd -->|"max.in.flight per broker"| b1["Broker 1 leader P0,P3"]
    snd --> b2["Broker 2 leader P1"]
    b1 -->|"ack / error"| snd
    snd -->|"callback"| app
    snd -.->|"retriable error"| acc
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Kafka Producers — How it works.excalidraw]]
> [[Kafka Producers — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Serialize.** Key and value serializers run on the caller's thread. A serializer exception is thrown synchronously from `send()` — the only error you get synchronously besides buffer exhaustion (`max.block.ms` → `TimeoutException`).
2. **Partition.** Explicit partition wins; else a key is hashed with murmur2 and taken modulo the partition count; else (null key) the **sticky partitioner** fills one batch per partition before moving on, and since 3.3 (KIP-794) the uniform sticky partitioner also skews away from slow brokers (`partitioner.adaptive.partitioning.enable`).
3. **Accumulate.** The record is appended to the open batch for its partition. A batch is "ready" when it reaches `batch.size` or has waited `linger.ms` (default 5 ms since 4.0, KIP-1030; it was 0). `buffer.memory` (32 MiB) bounds the total; when full, `send()` blocks up to `max.block.ms`.
4. **Send.** The Sender groups ready batches by leader broker into one request each, allowing `max.in.flight.requests.per.connection` (5) outstanding requests per broker. With idempotence on, the broker holds the last 5 sequence numbers per partition and can reorder-or-reject correctly, so 5 in flight keeps order.
5. **Retry.** Retriable errors (`NotLeaderOrFollower`, `NotEnoughReplicas`, timeouts) are re-queued with `retry.backoff.ms` (100 ms, exponential to `retry.backoff.max.ms` 1 s) until `delivery.timeout.ms` (120 s) expires for that batch — `retries` (now `Integer.MAX_VALUE` by default) is effectively bounded by the timeout, not the count.
6. **Complete.** The callback runs on the Sender thread. Never block in it — it stalls every partition.

Answer to the prediction: nothing fails in the loop. Batches sit in the accumulator; after `delivery.timeout.ms` each batch fails and the callbacks (or `get()`) see a `TimeoutException` — on the Sender thread, two minutes later. If the loop outruns `buffer.memory`, `send()` itself blocks for `max.block.ms` and then throws.

## Configuration that matters

| Property | Default (4.x) | Choose | Why |
|---|---|---|---|
| `acks` | all | all | Wait for the ISR; `1` loses on failover, `0` loses silently |
| `enable.idempotence` | true | true | Broker de-duplicates retried batches by sequence |
| `max.in.flight.requests.per.connection` | 5 | 5 | ≤ 5 keeps order with idempotence; 1 only if idempotence is off |
| `retries` | 2147483647 | default | Bounded by `delivery.timeout.ms` |
| `delivery.timeout.ms` | 120000 | ≥ `linger.ms` + `request.timeout.ms` | Total time for a batch incl. retries |
| `request.timeout.ms` | 30000 | default | Per-request wait for the broker |
| `linger.ms` | 5 | 5–50 for throughput, 0 for latency | Wait to fill a batch |
| `batch.size` | 16384 | 64–256 KiB with compression | Per-partition batch cap in bytes |
| `buffer.memory` | 33554432 | default | Total accumulator; `send()` blocks when full |
| `max.block.ms` | 60000 | lower (5–10 s) in request threads | Max time `send()` may block |
| `compression.type` | none | `zstd` | Best ratio, cheap decode; consumers must support it |
| `compression.zstd.level` | 3 | 3 | Added in 3.8 (KIP-390) |
| `max.request.size` | 1048576 | default | Match topic `max.message.bytes` |
| `partitioner.adaptive.partitioning.enable` | true | default | Steer null-key records away from slow brokers |
| `transactional.id` | null | set for EOS | See [[Kafka Transactions & Idempotent Producer]] |

## Code

Kafka's default partitioner, reproduced so you can predict where a key lands (the real code lives in `org.apache.kafka.common.utils.Utils.murmur2` and `BuiltInPartitioner`).

```java
import java.nio.charset.StandardCharsets;

class KeyPartitioner {
    /** Kafka's murmur2 (32-bit, seed 0x9747b28c), byte-for-byte compatible with the Java client. */
    static int murmur2(byte[] data) {
        int length = data.length;
        int seed = 0x9747b28c;
        final int m = 0x5bd1e995;
        final int r = 24;
        int h = seed ^ length;
        int length4 = length / 4;
        for (int i = 0; i < length4; i++) {
            int i4 = i * 4;
            int k = (data[i4] & 0xff) + ((data[i4 + 1] & 0xff) << 8)
                  + ((data[i4 + 2] & 0xff) << 16) + ((data[i4 + 3] & 0xff) << 24);
            k *= m; k ^= k >>> r; k *= m;
            h *= m; h ^= k;
        }
        switch (length % 4) {
            case 3: h ^= (data[(length & ~3) + 2] & 0xff) << 16;
            case 2: h ^= (data[(length & ~3) + 1] & 0xff) << 8;
            case 1: h ^= data[length & ~3] & 0xff; h *= m;
        }
        h ^= h >>> 13; h *= m; h ^= h >>> 15;
        return h;
    }

    static int partitionFor(String key, int numPartitions) {
        int hash = murmur2(key.getBytes(StandardCharsets.UTF_8));
        return (hash & 0x7fffffff) % numPartitions;   // toPositive, then modulo
    }
}
```

**Time** O(key length) · **Space** O(1)

The producer in plain Java, with the settings above and a non-blocking callback:

```java
// snippet — kafka-clients
Properties p = new Properties();
p.put("bootstrap.servers", "b-1.msk:9092,b-2.msk:9092");
p.put("key.serializer", StringSerializer.class.getName());
p.put("value.serializer", StringSerializer.class.getName());
p.put("acks", "all");
p.put("enable.idempotence", "true");
p.put("compression.type", "zstd");
p.put("linger.ms", "20");
p.put("batch.size", String.valueOf(128 * 1024));
p.put("delivery.timeout.ms", "60000");
p.put("max.block.ms", "5000");

try (KafkaProducer<String, String> producer = new KafkaProducer<>(p)) {
    producer.send(new ProducerRecord<>("ledger.transactions", accountId, json), (meta, ex) -> {
        if (ex != null) log.error("publish failed, will go to outbox retry", ex); // Sender thread: no blocking
        else log.debug("p{} o{}", meta.partition(), meta.offset());
    });
    producer.flush(); // only at shutdown or batch-job end; it drains every partition
}
```

Spring's `KafkaTemplate` wraps exactly this producer; see [[Spring Kafka Essentials]].

## Failure modes

> [!warning] Producer pitfalls
> - **Fire-and-forget by accident.** Ignoring the `Future` and the callback turns every broker outage into silent loss after `delivery.timeout.ms`. Always handle the callback or `get()` with a timeout in request threads.
> - **`max.in.flight=1` without idempotence** to "keep order" — it keeps order and halves throughput; idempotence with 5 in flight keeps order *and* throughput.
> - **Blocking callbacks.** A DB write inside the callback stalls the single Sender thread for every topic the producer serves.
> - **`linger.ms` tuned per process, not per topic.** One producer instance per service means a 50 ms linger on a latency-sensitive path too; use two producers if the paths differ.
> - **Compression mismatch.** A broker with `compression.type=producer` (default) stores batches as sent; a consumer on an old client without ZSTD support fails to decode. Pin client versions before switching.
> - **Large messages.** A record above `max.request.size` fails synchronously with `RecordTooLargeException`; a batch above `message.max.bytes` fails at the broker.

## How it shows up at work

The ZSTD rollout across API and worker modules is this note in one setting: `compression.type=zstd` on each producer, broker left at `producer`, consumer clients upgraded first. Expect roughly 3–5× smaller batches on JSON, lower MSK network cost and slightly higher producer CPU; raise `batch.size` so compression has something to work on. The NSDL publish-retry work is the `delivery.timeout.ms` story: a retried batch is safe because idempotence de-duplicates, but a batch that exhausts the timeout is *gone* unless the callback hands it to an outbox or retry table — "missed-message prevention" is exactly that callback plus a durable fallback, which is what [[Messaging Reliability Patterns]] describes.

## Interview questions

1. **Is `send()` synchronous?** No — it appends to a batch and returns a `Future`; the Sender thread does the I/O. Only serialization and buffer-full blocking happen on the caller.
2. **How does the idempotent producer prevent duplicates?** Each producer gets a PID and a per-partition sequence; the broker rejects a batch whose sequence it has already appended (`DuplicateSequenceException` swallowed as success).
3. **Why is `max.in.flight=5` safe for ordering?** The broker caches the last 5 sequences per partition and can detect an out-of-order batch (`OutOfOrderSequence`), so the client re-sends in order.
4. **What bounds retries today?** `delivery.timeout.ms`; `retries` is effectively infinite.
5. **Where does a keyed record go?** `murmur2(key) & 0x7fffffff % partitions`; null key → sticky partitioner.
6. **Which compression and why?** ZSTD: best ratio, fast decode; LZ4 when CPU is the constraint; none only for already-compressed payloads.
7. **What happens when `buffer.memory` is full?** `send()` blocks up to `max.block.ms`, then throws `TimeoutException` — a backpressure signal you should surface, not swallow.

## Related
### Prerequisites
- [[Kafka Architecture]]
- [[Topics, Partitions & Replication]]
### Builds on this
- [[Kafka Transactions & Idempotent Producer]]
- [[Delivery Semantics & Exactly-Once in Kafka]]
- [[Spring Kafka Essentials]]
- [[Schema Registry & Serialization]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the accumulator → sender pipeline on a whiteboard
- [ ] I can name when NOT to use batching (sub-millisecond latency paths)
- [ ] I can justify every value in our production producer config
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What `linger.ms` and `batch.size` did we actually settle on for the worker modules after ZSTD, and did p99 publish latency move?
- [ ] Do any of our request-thread publishes still use the 60 s `max.block.ms` default?

Sources:
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-794%3A+Strictly+Uniform+Sticky+Partitioner
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-1030%3A+Change+constraints+and+default+values+for+various+configurations
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-390%3A+Support+Compression+Level
- https://kafka.apache.org/blog/2025/03/18/apache-kafka-4.0.0-release-announcement/
