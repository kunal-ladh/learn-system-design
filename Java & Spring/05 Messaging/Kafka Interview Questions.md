---
title: Kafka Interview Questions
type: guide
category: Kafka
tags: [guide, kafka]
aliases: [Kafka Q&A, Kafka interview prep]
summary: "Forty Kafka questions an SDE-2 interviewer asks, grouped from fundamentals to Spring Kafka, 4.x and production stories, each with a crisp answer and a link to the note that goes deeper."
related: ["[[Kafka Architecture]]", "[[Rebalancing Protocols]]", "[[Spring Kafka Essentials]]", "[[KRaft & Kafka 4.x]]", "[[Kafka vs SQS vs RabbitMQ vs Redis Streams]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Kafka Interview Questions

> [!abstract] In one sentence
> Forty questions with the answers an interviewer wants to hear in under a minute each, ordered the way interviews usually go — fundamentals, producers, consumers, delivery semantics, storage, Spring Kafka, operations, Kafka 4.x — ending with the four production stories you own.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Cover the answers. For each question, say your answer out loud in one breath before reading. Mark the ones where you needed a second breath; those are the notes to reread.

> [!tip] How to use this guide
> Answer first, then read. Each answer is deliberately short — the interviewer will follow up, and the linked note has the follow-up material. Where a question maps to one of your production changes, say the story in the symptom → cause → fix → verification shape from [[Rebalancing Protocols]].

The order below is the order a Kafka interview usually takes; each block is a place the interviewer can go deeper.

```mermaid
flowchart LR
    f["Fundamentals<br/>topics, replication, why fast"] --> p["Producers<br/>acks, idempotence, batching"]
    p --> c["Consumers<br/>groups, rebalancing, commits"]
    c --> d["Delivery semantics<br/>EOS, transactions"]
    d --> s["Spring Kafka<br/>AckMode, error handling"]
    s --> o["Operations<br/>lag, hot partitions"]
    o --> v["4.x<br/>KRaft, share groups"]
    v --> st["Your stories<br/>incident, migration, retries, bulk"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Kafka Interview Questions — Kafka Interview Questions.excalidraw]]
> [[Kafka Interview Questions — Kafka Interview Questions.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Fundamentals

1. **What is Kafka, in one sentence?** A distributed, partitioned, replicated commit log where producers append and consumers read by offset at their own pace. → [[Kafka Architecture]]
2. **Topic, partition, offset?** A topic is a named log split into partitions; each partition is an ordered, immutable sequence; an offset is a record's position in its partition. Ordering holds only within a partition. → [[Topics, Partitions & Replication]]
3. **What does a key do?** The default partitioner hashes it to choose the partition, so all records with one key are ordered on one partition; null keys are spread sticky-batch-wise. → [[Kafka Producers]]
4. **Leader, follower, ISR?** Each partition has one leader broker serving reads and writes and followers replicating it; the in-sync replica set is the followers caught up within `replica.lag.time.max.ms`; the high watermark is the offset replicated to the whole ISR. → [[Topics, Partitions & Replication]]
5. **What do `acks`, `min.insync.replicas` and replication factor do together?** RF=3, `min.insync.replicas=2`, `acks=all` means a write is acknowledged once two replicas have it and the cluster tolerates one broker loss without losing acknowledged data. → [[Kafka Producers]]
6. **Why is Kafka fast?** Sequential appends into the page cache, batched and compressed records, sparse indexes and zero-copy `sendfile` reads; the broker never deserialises. → [[Kafka Storage Internals]]
7. **Pull or push?** Consumers pull; that lets them batch, control their own pace and replay, and is why lag is a thing you measure rather than back-pressure the broker applies. → [[Kafka Consumers & Consumer Groups]]
8. **Can Kafka be a queue?** Classic consumer groups give competing consumers up to the partition count with ordering; share groups (KIP-932, production-ready in 4.2) give true queue semantics with per-record acknowledgements. → [[Queues for Kafka (Share Groups)]]

## Producers

9. **What happens inside `send()`?** Serialize → partition → append to the record accumulator batch for that partition → sender thread ships batches when `batch.size` or `linger.ms` is hit → broker acks → callback/future completes. → [[Kafka Producers]]
10. **Idempotent producer?** `enable.idempotence=true` gives each producer a PID and per-partition sequence numbers; the broker drops duplicates on retry, so retries are exactly-once per partition within a session. Default since 3.0. → [[Kafka Transactions & Idempotent Producer]]
11. **What do retries, `delivery.timeout.ms` and `max.in.flight.requests.per.connection` interact on?** Retries happen until `delivery.timeout.ms`; with idempotence, up to 5 in-flight requests keep ordering; without it, >1 in flight plus retries can reorder. → [[Kafka Producers]]
12. **Why ZSTD?** Best compression ratio of the four codecs at modest CPU; batches are compressed once by the producer and stored and replicated as-is when the topic is `compression.type=producer`. → [[Kafka Storage Internals]]
13. **When does a producer block?** When the buffer (`buffer.memory`) is full for `max.block.ms`, or on metadata fetch for an unknown topic — the latter is why unsafe auto-topic-creation can look like a hang. → [[Kafka Producers]]
14. **How do you make a publish reliable?** `acks=all`, idempotence, inspect the future or set a `ProducerListener`, alert on `record-error-rate`, and for business events use the outbox pattern. → [[Messaging Reliability Patterns]]

## Consumers and groups

15. **How does a consumer group work?** Members share a `group.id`; the group coordinator assigns each partition to exactly one member; offsets are committed to `__consumer_offsets`. → [[Kafka Consumers & Consumer Groups]]
16. **What triggers a rebalance and why does it hurt?** Join, leave, timeout, `max.poll.interval.ms` breach, subscription or partition change; under eager rebalancing every member stops and in-flight work is replayed. → [[Rebalancing Protocols]]
17. **Eager vs cooperative-sticky vs KIP-848?** Eager revokes everything; cooperative revokes only moving partitions across two light rounds; KIP-848 computes assignments on the broker and delivers them through heartbeats, GA in 4.0. → [[Rebalancing Protocols]]
18. **`session.timeout.ms` vs `max.poll.interval.ms`?** The first detects a dead process (heartbeat thread); the second detects a stuck or slow `poll()` loop (the client leaves the group itself). Most "random rebalances" are the second. → [[Rebalancing Protocols]]
19. **Static membership?** `group.instance.id` lets a member rejoin within the session timeout without a rebalance; use it for pods that restart often. → [[Rebalancing Protocols]]
20. **Auto-commit vs manual commit?** Auto-commit commits on the next poll every 5 s and can commit records you have not finished; manual `commitSync` after processing gives at-least-once with control. → [[Offsets & Commit Strategies]]
21. **`auto.offset.reset`?** Where a group with no committed offset starts: `latest` (default) skips history, `earliest` replays it; irrelevant once offsets exist. → [[Offsets & Commit Strategies]]
22. **How do you scale consumption?** Up to one consumer per partition per group; beyond that, more partitions (planned, ordering impact) or share groups. → [[Kafka Operations — Lag, Hot Partitions & Monitoring]]

## Delivery semantics

23. **At-most-once, at-least-once, exactly-once in Kafka?** Commit before processing; commit after processing; transactions that atomically write outputs and offsets, read with `read_committed`. → [[Delivery Semantics & Exactly-Once in Kafka]]
24. **What do Kafka transactions actually guarantee?** Atomic multi-partition writes plus offset commits from one transactional producer; they do not make an external database call exactly-once. → [[Kafka Transactions & Idempotent Producer]]
25. **How do you get effectively-once with a database?** Idempotent consumer: store the processed (key, offset) or a business id with the write in one DB transaction, or use the outbox on the producer side. → [[Messaging Reliability Patterns]]
26. **What is a zombie producer and how is it fenced?** An old instance still sending after a new one took over; `transactional.id` gives an epoch and the broker rejects the lower epoch. → [[Kafka Transactions & Idempotent Producer]]

## Storage and retention

27. **How is a partition stored?** A directory of segment files with sparse offset and time indexes; only the active segment is written; retention and compaction work on closed segments. → [[Kafka Storage Internals]]
28. **Retention vs compaction?** Time/size retention deletes whole old segments; compaction keeps the last value per key (plus tombstones for `delete.retention.ms`) — use it for changelog/state topics. → [[Retention, Compaction & Log Segments]]
29. **What limits a message's size?** `max.request.size` on the producer, `message.max.bytes` on broker/topic and `fetch.max.bytes`/`max.partition.fetch.bytes` on the consumer, all measured after compression. → [[Kafka Storage Internals]]

## Spring Kafka

30. **What does `@KafkaListener` create?** A `ConcurrentMessageListenerContainer` with `concurrency` threads, each owning a `KafkaConsumer`, polling and invoking your method; the container commits per `AckMode`. → [[Spring Kafka Essentials]]
31. **Name the `AckMode`s and the one you use for money.** RECORD, BATCH (default), TIME, COUNT, COUNT_TIME, MANUAL, MANUAL_IMMEDIATE; `MANUAL_IMMEDIATE` with `acknowledge()` after the DB write. → [[Spring Kafka Essentials]]
32. **What happens when the listener throws?** `DefaultErrorHandler`: seek back, retry per `BackOff` (default 10 immediate attempts), then the recoverer — configure `DeadLetterPublishingRecoverer` and non-retryable exceptions. → [[Spring Kafka Error Handling, Retries & DLT]]
33. **`@RetryableTopic` vs blocking retries?** Retry topics with delays keep the partition flowing but lose ordering; blocking retries keep ordering but must fit in `max.poll.interval.ms`. → [[Spring Kafka Error Handling, Retries & DLT]]
34. **How do you avoid a poison message spinning the consumer?** `ErrorHandlingDeserializer` for bad bytes; classify deterministic exceptions as non-retryable so they go straight to the DLT. → [[Schema Registry & Serialization]]
35. **Why did you remove auto topic-creation beans?** `NewTopic` beans plus `KafkaAdmin` create topics on whatever cluster the service points at with ad-hoc settings; topics are infrastructure. → [[Spring Kafka Essentials]]

## Operations and 4.x

36. **How do you know a consumer is unhealthy?** Committed offset stalled with lag > 0, rising `rebalance-rate-per-hour`, `last-poll-seconds-ago` approaching `max.poll.interval.ms`, time lag past the SLO. → [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
37. **A hot partition — cause and fix?** Key skew; change the key or partitioner, not the partition count. → [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
38. **What is KRaft and why does it matter?** Kafka's own Raft-replicated metadata log replacing ZooKeeper; 4.0 is KRaft-only; failover is instant because every node already has the log. → [[KRaft & Kafka 4.x]]
39. **What changed across Kafka 4.0–4.4?** 4.0: ZooKeeper gone, KIP-848 GA, share groups early access, Java 11/17 floors, old protocols removed. 4.1: share groups preview, Streams protocol early access. 4.2: queues production-ready, Streams DLQ. 4.3: classic protocol deprecation warning. 4.4: share-group DLQ, transactional state stores. → [[KRaft & Kafka 4.x]]
40. **Kafka or SQS for a new workload?** Kafka for ordered, replayable, high-throughput streams with many consumers; SQS for independent jobs with per-message retry, Lambda integration and no cluster to run; say which you chose for NSDL callbacks and why. → [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]

## Your four stories

> [!example] Tell these in symptom → cause → fix → verification
> - **Rebalancing incident** — lag climbing and duplicates; `max.poll.interval.ms` breached under eager rebalancing; poll budget resized, cooperative-sticky, static membership; rebalance rate and lag in Datadog. → [[Rebalancing Protocols]]
> - **Confluent → MSK with ZSTD** — cost and ops; client-side cut-over, `compression.type=zstd` on producers and `producer` on topics; bytes-in and `compression-rate-avg` before/after, URP = 0 during cut-over. → [[Kafka Storage Internals]]
> - **NSDL publish retries and missed-message prevention** — events lost on transient failures; idempotent producer, future inspection, error handler with DLT, non-retryable classification; DLT monitor and zero skipped records. → [[Spring Kafka Error Handling, Retries & DLT]]
> - **Bulk transaction sync with rate limiting on the ledger** — downstream overload during bulk windows; batch listener with `max.poll.records` and a rate limiter, poll interval sized for the slowest batch; time lag against the SLO. → [[Spring Kafka Essentials]]

## Related
### Prerequisites
- [[Kafka Architecture]]
- [[Kafka Consumers & Consumer Groups]]
### Builds on this
- [[SQS Interview Questions]]
- [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]
- [[Messaging Reliability Patterns]]
### Notes this guide draws on
- [[Kafka Producers]]
- [[Rebalancing Protocols]]
- [[Offsets & Commit Strategies]]
- [[Delivery Semantics & Exactly-Once in Kafka]]
- [[Kafka Transactions & Idempotent Producer]]
- [[Retention, Compaction & Log Segments]]
- [[Kafka Storage Internals]]
- [[KRaft & Kafka 4.x]]
- [[Queues for Kafka (Share Groups)]]
- [[Spring Kafka Essentials]]
- [[Spring Kafka Error Handling, Retries & DLT]]
- [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
- [[Kafka Streams Basics]]
- [[Schema Registry & Serialization]]

## Personal understanding

> [!question] Explain it without the note
> Pick five questions at random, answer them aloud, then check. Write the ones you missed here with the date.

### Mastery checklist
- [ ] I can answer every fundamentals question in one breath
- [ ] I can draw eager vs cooperative vs KIP-848 from memory
- [ ] I can state the `AckMode` list and the default error handler's behaviour
- [ ] I can tell all four production stories in under two minutes each
- [ ] I can list the 4.0 → 4.4 headlines

## Open questions
- [ ] Which numbers (lag, partitions, throughput, before/after) do I still need to recover from Datadog for the four stories?
