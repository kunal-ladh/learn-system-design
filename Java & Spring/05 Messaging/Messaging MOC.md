---
title: Messaging MOC
aliases: [Messaging, Kafka, SQS]
type: moc
tags: [moc]
cssclasses: [wide]
summary: "The twenty-seven messaging notes: Kafka from architecture to KRaft and share groups, Spring Kafka, operations; SQS fundamentals, FIFO, visibility and redrive, Spring Cloud AWS, Lambda; and the cross-cutting comparison and reliability patterns."
created: 2026-11-04
updated: 2026-11-04
---

# Messaging MOC

**Map:** [[Java & Spring Dashboard]] · [[Spring Boot MOC]] · [[Spring Framework MOC]]


> [!abstract] Two systems you run in production
> Kafka for streams of events with replay and ordering per partition; SQS for work queues with visibility timeouts and redrive. The rebalance and NSDL incidents are the stories; these notes give them the mechanism.


### Kafka

- [[Kafka Architecture]] · week 5 — How a Kafka cluster is put together — brokers, the KRaft controller quorum, partition leaders and followers, the ISR, the coordinators, and the metadata that every client caches — so that every client setting you tune later has a mechanism behind it.
- [[Topics, Partitions & Replication]] · week 5 — A topic is a name; a partition is the real unit of ordering, parallelism and placement; replication with the ISR and high watermark is what turns 'acknowledged' into 'durable' — and partition count is the one decision you cannot undo.
- [[Kafka Producers]] · week 5 — The producer is an asynchronous batching pipeline — serialize, partition, accumulate per partition, send per broker — and its handful of settings (acks, idempotence, in-flight, linger, batch, compression, delivery timeout) decide throughput, ordering and whether a retry can duplicate or reorder.
- [[Kafka Consumers & Consumer Groups]] · week 5 — A consumer is a single-threaded poll loop that owns a set of partitions; a consumer group is the coordinator's way of splitting a topic's partitions across such loops — and every liveness, ordering and duplicate question comes back to what happens between two poll() calls.
- [[Rebalancing Protocols]] · week 5 — A rebalance is how the group coordinator moves partition ownership when membership or subscription changes; eager stops the world, cooperative-sticky moves only what must move, and KIP-848 moves the whole computation server-side — and most production 'rebalance storms' are really max.poll.interval.ms being exceeded.
- [[Offsets & Commit Strategies]] · week 5 — A committed offset is the next record a group will read after a restart or rebalance; where you commit relative to processing decides whether a crash duplicates or loses records, and auto-commit, manual sync/async, and per-record versus per-batch are the four strategies with different windows of exposure.
- [[Delivery Semantics & Exactly-Once in Kafka]] · week 5 — Delivery semantics are the product of two independent choices — how the producer retries and when the consumer commits — and Kafka's exactly-once is real but bounded: idempotent producers remove retry duplicates, transactions make produce+commit atomic inside Kafka, and anything outside Kafka still needs an idempotent consumer.
- [[Kafka Transactions & Idempotent Producer]] · week 5 — The idempotent producer is a (producer id, epoch, per-partition sequence) stamp that lets the broker drop retried batches; transactions add a coordinator, a transactional.id for fencing, and commit/abort markers so a set of writes across partitions plus an offset commit becomes atomic for read_committed readers.
- [[Retention, Compaction & Log Segments]] · week 5 — A partition is a sequence of segment files; retention deletes whole closed segments by age or size, compaction rewrites closed segments keeping the newest record per key (and removes tombstones after a grace period) — and both operate only on segments that have rolled, which is why 'retention.ms=1h' does not mean 'nothing older than an hour'.
- [[Kafka Storage Internals]] · week 5 — A partition is a directory of append-only segment files plus sparse offset and time indexes; Kafka is fast because every write is a sequential append into the page cache and every read is a binary search in a tiny index followed by a zero-copy sendfile of already-compressed record batches.
- [[KRaft & Kafka 4.x]] · week 5 — KRaft replaces ZooKeeper with a Raft-replicated metadata log inside Kafka's own controller quorum; Kafka 4.0 (2025-03) is the first release that runs only this way, and 4.1–4.4 (to 2026-10) build on it with the KIP-848 consumer protocol, share groups, the Streams rebalance protocol and controller lifecycle KIPs.
- [[Queues for Kafka (Share Groups)]] · week 5 — Share groups (KIP-932) let many consumers read the same partition concurrently with per-record acquisition locks, acknowledgements and delivery counts — SQS-style queue semantics on a Kafka topic — early access in 4.0, preview in 4.1, production-ready in 4.2, with a dead-letter queue in 4.4.
- [[Spring Kafka Essentials]] · week 5 — Spring Kafka wraps the producer in KafkaTemplate and the consumer poll loop in a listener container; the things that decide correctness in production are the AckMode, the concurrency-to-partition ratio, batch vs record listeners, and whether you let Boot auto-create topics — everything else is a property.
- [[Spring Kafka Error Handling, Retries & DLT]] · week 5 — When a listener throws, DefaultErrorHandler seeks back and retries in place with a BackOff (blocking the partition), then hands the record to a recoverer such as DeadLetterPublishingRecoverer; @RetryableTopic moves the retries to delayed retry topics so the partition keeps flowing — choosing between them, marking non-retryable exceptions and handling batch failures are the whole art.
- [[Kafka Operations — Lag, Hot Partitions & Monitoring]] · week 5 — Consumer lag is log-end offset minus committed offset per partition and only means something as a trend and in time units; hot partitions come from skewed keys and are fixed by changing the key or the partitioner, not by adding partitions; and the broker metrics that page you are under-replicated partitions, offline partitions, active controller count and request-handler idle percent.
- [[Kafka Streams Basics]] · week 5 — Kafka Streams is a client library, not a cluster: your JVM runs a topology of stateless and stateful operators over KStreams and KTables, with local RocksDB state backed by changelog topics, tasks assigned one per input partition, and exactly-once available by wrapping each task's reads, writes and commits in a Kafka transaction.
- [[Schema Registry & Serialization]] · week 5 — Kafka carries bytes; a serializer decides the contract between producer and consumer, and a schema registry turns that contract into a versioned, compatibility-checked artefact referenced by a 4-byte id in each record — which is how you evolve a payload without coordinating every deploy, and what plain JSON silently gives up.
- [[Kafka Interview Questions]] — Forty Kafka questions an SDE-2 interviewer asks, grouped from fundamentals to Spring Kafka, 4.x and production stories, each with a crisp answer and a link to the note that goes deeper.

### SQS

- [[SQS Fundamentals]] · week 5 — SQS is a fully managed, pull-based queue: producers send messages (up to 1 MiB) that live for up to 14 days, consumers receive up to 10 at a time with long polling, each receive hides the message for a visibility timeout, and the consumer must delete it with the receipt handle — at-least-once delivery with no ordering on standard queues, and the operational surface is five numbers.
- [[SQS Standard vs FIFO]] · week 5 — Standard queues trade ordering and single delivery for nearly unlimited throughput; FIFO queues give strict order per MessageGroupId and exactly-once processing inside a 5-minute deduplication window at 300 TPS per API action (3,000 with batching), or tens of thousands of TPS in high-throughput mode where ordering and dedup are scoped per message group — so the real decision is 'do I have a key whose events must stay in order?'.
- [[Visibility Timeout, DLQ & Redrive]] · week 5 — SQS never knows whether you processed a message — it only knows you received it; the visibility timeout (default 30 s, max 12 h total per receive) is the lease that hides a received message, ApproximateReceiveCount counts the leases, and a redrive policy moves a message to a dead-letter queue once the count passes maxReceiveCount, with redrive-to-source to put repaired messages back.
- [[SQS with Spring Cloud AWS]] · week 5 — Spring Cloud AWS 3.x (io.awspring.cloud) wraps the SDK v2 SqsAsyncClient in SqsTemplate for sending and @SqsListener containers for receiving, with acknowledgement modes ON_SUCCESS / MANUAL / ALWAYS deciding when DeleteMessage happens, a Visibility handle for lease extension, FIFO headers for group and dedup ids, batch listeners, and LocalStack for tests — the same shape as Spring Kafka's listener containers, with the queue's lease replacing the consumer's offset.
- [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]] · week 5 — SQS is a point-to-point queue, so the patterns around it supply what it lacks — SNS or EventBridge in front for fan-out and filtering, 10-message batches to cut API cost, a dedupe store (DB unique key or Redis SET NX with a TTL) to make at-least-once safe, visibility-based backoff for transient failures and a watched DLQ for poison messages — and message attributes carry the routing metadata so consumers can filter without parsing the body.
- [[SQS and AWS Lambda]] · week 5 — An event source mapping is a Lambda-owned poller that long-polls your queue, invokes the function synchronously with a batch (10 by default, up to 10,000 on standard queues with a batching window), deletes what succeeded and lets the rest return after the visibility timeout — so the function timeout, the queue's visibility timeout (≥ 6×), maxReceiveCount (≥ 5), ReportBatchItemFailures, maximumConcurrency (2–1,000) and SnapStart for Java cold starts are the six settings that decide whether the integration is correct, cheap and fast.
- [[SQS Interview Questions]] — Thirty SQS questions in interview order — fundamentals and quotas, standard vs FIFO, visibility timeout and DLQs, patterns, Spring Cloud AWS, Lambda, and the NSDL callback story — each with the one-breath answer and the note that carries the follow-up.

### Messaging

- [[Kafka vs SQS vs RabbitMQ vs Redis Streams]] · week 5 — Four brokers, four shapes — Kafka is a replicated log you read by offset (ordering per partition, replay, many independent consumer groups, the most to operate); SQS is a managed lease queue (no replay, no fan-out, no cluster, per-message retry and Lambda built in); RabbitMQ is a smart router (exchanges, bindings, push with acks, low latency, routing logic in the broker); Redis Streams is a log inside a cache (consumer groups and a pending list, replay until trimmed, no ops if Redis is already there) — and the decision reduces to five questions: do you need replay, do you need ordering per key, how many independent readers, what throughput, and who runs it.
- [[Messaging Reliability Patterns]] · week 5 — Every broker you use is at-least-once end to end, so reliability is built from the same six patterns regardless of Kafka, SQS, RabbitMQ or Redis — transactional outbox on the producer, idempotent consumer with a dedupe key stored with the side effect, bounded retries with backoff, a dead-letter destination for poison messages, an ordering key per entity, and an accounting of where a message can be lost or duplicated at each hop.

## Live status

![[Concepts.base#All]]

## Related
- [[Kafka Interview Questions]] · [[SQS Interview Questions]] · [[Messaging Reliability Patterns]] · [[Java & Spring Dashboard]]
