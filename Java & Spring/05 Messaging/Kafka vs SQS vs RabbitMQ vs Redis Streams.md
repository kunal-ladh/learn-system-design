---
title: Kafka vs SQS vs RabbitMQ vs Redis Streams
type: concept
category: Messaging
tags: [concept, messaging]
aliases: [Message broker comparison, Choosing a message queue, Kafka vs SQS, RabbitMQ vs Kafka, Redis Streams vs Kafka]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "Four brokers, four shapes — Kafka is a replicated log you read by offset (ordering per partition, replay, many independent consumer groups, the most to operate); SQS is a managed lease queue (no replay, no fan-out, no cluster, per-message retry and Lambda built in); RabbitMQ is a smart router (exchanges, bindings, push with acks, low latency, routing logic in the broker); Redis Streams is a log inside a cache (consumer groups and a pending list, replay until trimmed, no ops if Redis is already there) — and the decision reduces to five questions: do you need replay, do you need ordering per key, how many independent readers, what throughput, and who runs it."
related: ["[[Kafka Architecture]]", "[[SQS Fundamentals]]", "[[Messaging Reliability Patterns]]", "[[Delivery Semantics & Exactly-Once in Kafka]]", "[[Queues for Kafka (Share Groups)]]", "[[SQS and AWS Lambda]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Kafka vs SQS vs RabbitMQ vs Redis Streams

> [!abstract] In one sentence
> The choice is not "which is best" but "which shape matches the data": a log (Kafka, Redis Streams) keeps messages after delivery so many readers can replay at their own offset, a queue (SQS, RabbitMQ) removes a message once a consumer acknowledges it so work is distributed and forgotten — and everything else (throughput, ordering, ops cost, exactly-once, dead-lettering) follows from that one difference plus who operates the thing.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your team has moved RabbitMQ → Kafka → SQS and now plans Redis Streams. Before reading, write the one-line reason each move made sense and the one thing each move gave up. Then compare with the worked section below.

## Definition

| | Kafka | SQS | RabbitMQ | Redis Streams |
|---|---|---|---|---|
| Model | Partitioned, replicated append-only log | Managed distributed queue with leases | Broker with exchanges → bindings → queues | Append-only log inside a Redis key |
| Delivery | Pull by offset | Pull (long poll), lease per receive | Push with prefetch, ack/nack | Pull (`XREADGROUP`), pending entries list |
| Ordering | Per partition (key) | FIFO: per message group; standard: best effort | Per queue with one consumer; lost with competing consumers or requeues | Per stream (single key) |
| Replay | Yes, by offset, within retention | No | No (classic queues); RabbitMQ Streams: yes | Yes, until trimmed (`MAXLEN` / `MINID`) |
| Retention | Time/size per topic, compaction | 4 days default, 14 max, deleted on ack | Until acked (TTL optional) | Until trimmed; memory-bound |
| Fan-out | Consumer groups, each with its own offsets | SNS/EventBridge in front, one queue per consumer | Fanout/topic exchange, one queue per consumer | Multiple consumer groups on one stream |
| Throughput | Millions/s per cluster; batching, zero-copy | Nearly unlimited (standard); FIFO 300 TPS/action, 3,000 batched, 70,000 high-throughput | Tens of thousands/s per node; quorum queues slower than classic | ~100k ops/s per shard, single-threaded; cluster by key |
| Consumer groups | Yes; partition ownership, rebalancing | None (competing consumers on one queue) | None as a concept; competing consumers on a queue | Yes; per-consumer pending list, `XAUTOCLAIM` |
| Exactly-once | Transactions within Kafka (`read_committed`); idempotent producer | FIFO dedup within 5 min (send side) | No; publisher confirms + idempotent consumers | No; `XACK` is at-least-once |
| Dead-lettering | None built in; Spring Kafka DLT, Streams DLQ (4.2+), share-group DLQ (4.4) | Redrive policy, `maxReceiveCount`, redrive to source | Dead-letter exchange on reject/TTL/overflow | None; you move entries with delivery count from `XPENDING` |
| Delay / scheduling | No (retry topics with delays) | Delay ≤ 15 min, per-message timers | TTL + DLX, delayed-message plugin | No |
| Message size | ~1 MB default (`message.max.bytes`) | 1 MiB (Extended Client for more) | Up to 128 MiB default, 512 MiB max | Memory-limited |
| Managed options | AWS MSK (incl. Serverless), Confluent Cloud, Redpanda Cloud | Only managed | Amazon MQ, CloudAMQP | ElastiCache, MemoryDB, Redis Cloud |
| Ops cost | Highest (brokers, partitions, rebalances, schema registry) | None | Medium (cluster, queues, policies, plugins) | Low if Redis exists; memory and trimming discipline |
| Best for | Event streams, replay, many consumers, high volume | Independent jobs, serverless, partner callbacks | Request/work queues with routing, RPC, priority, low latency | Lightweight event log where Redis is already the shared infra |

## Problem solved

Each broker exists because one shape of problem was poorly served by the others. RabbitMQ (AMQP, 2007) solved routing and reliable work distribution for applications that talk to each other. Kafka (2011) solved durable, replayable high-volume streams for pipelines and many independent readers. SQS (2006) solved "I do not want to run a broker". Redis Streams (5.0, 2018) solved "I already run Redis and need a small log with consumer groups". The interview mistake is to recite features; the right answer names the shape of the data and the operational budget, then picks.

## How it works

Decision tree, in the order the questions should be asked:

```mermaid
flowchart TD
    q1{"need replay or<br/>several independent readers<br/>of the same history?"}
    q1 -->|"yes"| q2{"volume high or<br/>retention long?"}
    q2 -->|"yes"| k["Kafka"]
    q2 -->|"no, Redis already<br/>in the stack"| rs["Redis Streams"]
    q2 -->|"no, no Redis"| k2["Kafka (managed)<br/>or RabbitMQ Streams"]
    q1 -->|"no, work queue"| q3{"willing to run<br/>a broker?"}
    q3 -->|"no"| q4{"ordering per key<br/>or dedup?"}
    q4 -->|"yes"| sf["SQS FIFO"]
    q4 -->|"no"| ss["SQS standard<br/>(+ SNS for fan-out)"]
    q3 -->|"yes"| q5{"routing, priorities,<br/>RPC, sub-10 ms latency?"}
    q5 -->|"yes"| r["RabbitMQ"]
    q5 -->|"no"| sq["SQS anyway, or<br/>Kafka share groups"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Kafka vs SQS vs RabbitMQ vs Redis Streams — How it works.excalidraw]]
> [[Kafka vs SQS vs RabbitMQ vs Redis Streams — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

What each shape does with a message after delivery — the single most useful picture for this comparison:

> [!example] After consumer A reads message 3: who can still see it?
> ![[Kafka vs SQS vs RabbitMQ vs Redis Streams — After consumer A reads message 3- who can still see it-.excalidraw]]
> [[Kafka vs SQS vs RabbitMQ vs Redis Streams — After consumer A reads message 3- who can still see it-.excalidraw|Open in Excalidraw]] — 1 = yes. Logs keep history (Kafka within retention, Redis until trimmed); SQS redelivers only until deleted; RabbitMQ removes on ack. Kafka's 'A again' = seek; SQS's = lease expiry

%% excalidraw-spec
{"kind": "grid", "title": "After consumer A reads message 3: who can still see it?", "col_labels": ["", "consumer A again", "consumer B (same group)", "consumer C (other group)", "new consumer, next week"], "row_labels": ["", "Kafka", "Redis Streams", "SQS standard", "RabbitMQ classic"], "rows": [ [0, 0, 0, 0, 0], [0, 1, 0, 1, 1], [0, 1, 0, 1, 1], [0, 1, 1, 0, 0], [0, 0, 0, 0, 0] ], "highlight": [ [1, 4], [2, 4] ], "caption": "1 = yes. Logs keep history (Kafka within retention, Redis until trimmed); SQS redelivers only until deleted; RabbitMQ removes on ack. Kafka's 'A again' = seek; SQS's = lease expiry"}
%%

**Ordering.** Kafka orders per partition and you choose the key; SQS FIFO orders per message group with a per-group processing lock Kafka does not have; RabbitMQ orders a queue only while one consumer reads it without requeues; Redis Streams orders the whole stream (one key, one shard). Only Kafka and FIFO SQS keep order *and* scale by key.

**Replay and fan-out.** Both come from retention: Kafka and Redis Streams keep entries, so each consumer group has its own position and a new reader can start from the past. SQS and RabbitMQ delete on acknowledgement; fan-out needs SNS (SQS) or a fanout exchange (RabbitMQ), configured before the message is published.

**Delivery guarantees.** All four are at-least-once by default and need idempotent consumers ([[Messaging Reliability Patterns]]). Kafka adds transactions that make Kafka-to-Kafka processing exactly-once ([[Delivery Semantics & Exactly-Once in Kafka]]); SQS FIFO deduplicates sends for 5 minutes; RabbitMQ and Redis offer neither.

**Throughput and latency.** Kafka batches and compresses, so it wins on throughput and loses a few milliseconds of latency; RabbitMQ pushes immediately and wins on latency at modest volume; SQS is fine for both at standard-queue scale but FIFO is quota-bound; Redis Streams is fast but single-threaded per shard and memory-bound.

**Consumer failure.** Kafka: offset not committed, partition reassigned at the next rebalance ([[Rebalancing Protocols]]). SQS: lease expires, redelivered ([[Visibility Timeout, DLQ & Redrive]]). RabbitMQ: unacked messages return when the channel closes. Redis Streams: the entry stays in the consumer's pending list until another consumer claims it with `XAUTOCLAIM` after `min-idle-time` — you must write that reaper.

**Operations.** Kafka: brokers, partitions, ISR, rebalances, retention, schema registry, upgrades; MSK removes the hosts, not the concepts. RabbitMQ: a cluster, quorum queues, memory alarms, plugins. SQS: quotas and IAM only. Redis: memory, `MAXLEN`, persistence, and the fact that the cache and the log now share a failure domain.

## Configuration that matters

| Decision | Kafka | SQS | RabbitMQ | Redis Streams |
|---|---|---|---|---|
| Ordering key | record key → partition | `MessageGroupId` (FIFO) | one queue, one consumer | one stream per key space |
| Retention | `retention.ms`, `cleanup.policy` | `MessageRetentionPeriod` ≤ 14 d | TTL/`x-message-ttl` | `XADD ... MAXLEN ~ n` or `MINID` |
| Ack | commit offset (`AckMode`) | `DeleteMessage` (ack mode) | `basic.ack` / `nack`, prefetch | `XACK`, `XAUTOCLAIM` reaper |
| Retries | error handler, retry topics | visibility + `maxReceiveCount` | requeue / DLX with TTL | re-claim by idle time, delivery count |
| Dead letter | DLT via `DeadLetterPublishingRecoverer` | redrive policy | dead-letter exchange | manual move after N deliveries |
| Durability | RF 3, `min.insync.replicas` 2, `acks=all` | managed | quorum queues, publisher confirms | AOF `everysec` or RDB; replicas |
| Scaling consumers | partitions ≥ consumers | add consumers (standard) / groups (FIFO) | add consumers, lower prefetch | add consumers in the group; one shard per stream |

## Code

The same "read, process, acknowledge" loop in each API, so the shapes are visible side by side:

```java
// snippet
// Kafka: position is an offset you commit
ConsumerRecords<String, String> recs = consumer.poll(Duration.ofMillis(500));
for (var r : recs) process(r.key(), r.value());
consumer.commitSync();                                           // at-least-once: commit after processing

// SQS: position does not exist; you hold leases and delete
for (Message m : sqs.receiveMessage(b -> b.queueUrl(url).maxNumberOfMessages(10).waitTimeSeconds(20)).messages()) {
    process(null, m.body());
    sqs.deleteMessage(d -> d.queueUrl(url).receiptHandle(m.receiptHandle()));
}

// RabbitMQ: the broker pushes; you ack per delivery tag
channel.basicQos(10);
channel.basicConsume("work", false, (tag, delivery) -> {
    process(delivery.getEnvelope().getRoutingKey(), new String(delivery.getBody()));
    channel.basicAck(delivery.getEnvelope().getDeliveryTag(), false);
}, tag -> {});

// Redis Streams (Lettuce): read as a group member, ack by entry id, reap stale pending entries
List<StreamMessage<String, String>> msgs = redis.xreadgroup(Consumer.from("ledger", "pod-1"),
        XReadArgs.Builder.block(5000).count(10), XReadArgs.StreamOffset.lastConsumed("events"));
for (var m : msgs) { process(m.getBody().get("key"), m.getBody().get("payload")); redis.xack("events", "ledger", m.getId()); }
redis.xautoclaim("events", XAutoClaimArgs.Builder.xautoclaim(Consumer.from("ledger", "pod-1"), 60_000, "0-0").count(10));
```

## Failure modes

> [!warning] Choosing wrong
> - **Kafka for a work queue** with ten independent jobs per second: a cluster, partitions and rebalances for a problem SQS solves with one API call. Kafka 4.2 share groups narrow this gap ([[Queues for Kafka (Share Groups)]]).
> - **SQS for an event stream** that three teams will want to replay next quarter: nothing to replay; add SNS and an archive, or start with a log.
> - **RabbitMQ with competing consumers and a requeue-on-error policy** when order matters: requeues reorder.
> - **Redis Streams without trimming**: the stream grows until the cache evicts or the node OOMs; `MAXLEN ~` on every `XADD` and a reaper for the pending list are not optional.
> - **Putting the event log in the same Redis as the session cache**: one failure domain, one memory budget, one maintenance window.
> - **Assuming "exactly-once" anywhere** without an idempotent consumer — Kafka's covers Kafka-to-Kafka only, FIFO's covers sends only.
> - **Migrating because the next broker is fashionable** rather than because the shape changed; every move costs a dual-write period, a replay strategy for in-flight data, and re-learned failure modes.

## How it shows up at work

Your messaging history is a worked example of the decision tree; tell it as four decisions with the trade each one accepted. Fill in the numbers from your own systems before an interview.

| Move | Why it made sense | What it cost |
|---|---|---|
| **RabbitMQ → Kafka (Confluent)** | Events were being consumed by more than one service and needed replay after consumer bugs; throughput and retention outgrew a queue; per-key ordering (account, transaction) mattered. The shape became a stream. | Partitions, consumer groups and rebalancing became your problem — the production incident in [[Rebalancing Protocols]]; schema discipline ([[Schema Registry & Serialization]]); a managed bill. |
| **Confluent → AWS MSK with ZSTD** | Same shape, different operator: cost and network locality inside AWS; ZSTD cut bytes on the wire and on disk at modest CPU ([[Kafka Storage Internals]]). | A client-side cut-over with dual consumption and offset translation; losing Confluent's tooling; MSK's slower version cadence and your own monitoring. |
| **Kafka → SQS for NSDL callbacks** | A new workload with a different shape: independent, idempotent partner callbacks, bursty, consumed once by a Lambda, nothing to replay. SQS gave per-message retry, a DLQ, and Lambda scaling with no cluster ([[SQS and AWS Lambda]]). Kafka stayed for the streams. | Fan-out would need SNS; no replay; at-least-once with duplicates from partner retries handled by the idempotency key. |
| **Redis Streams (planned)** | For low-volume internal events where Redis is already the shared dependency and running Kafka per environment is heavy: consumer groups, replay until trimmed, no new infrastructure. | Single shard per stream, memory-bound retention, a hand-written `XAUTOCLAIM` reaper and dead-letter logic, and the cache sharing a failure domain with the log — the questions to settle before the move. |

The one-line interview version: "We moved from a queue to a log when more than one consumer needed the history, changed operator for cost, used SQS where the workload was a work queue, and are considering Redis Streams for small internal event logs where Redis is already there — each time the broker followed the data's shape, not the other way round."

## Interview questions

1. **Kafka or SQS?** Kafka for ordered, replayable, high-volume streams with many readers; SQS for independent jobs, serverless consumers and no cluster. Name the shape first.
2. **What can RabbitMQ do that Kafka cannot?** Routing in the broker (exchanges, bindings, headers), priorities, per-message TTL with dead-letter exchanges, push delivery with sub-millisecond latency, RPC patterns.
3. **What does Kafka give up for throughput?** Latency (batching), broker-side routing, per-message acknowledgement (until share groups), and operational simplicity.
4. **Why is replay a Kafka and Redis Streams property?** Retention: messages stay after delivery and each reader keeps its own position; queues delete on ack.
5. **Redis Streams vs Kafka?** Same log idea; Redis is single-threaded per shard, memory-bound, one stream per key, no built-in DLQ, no transactions — fine for small internal logs when Redis already exists.
6. **Which one has exactly-once?** Kafka within Kafka (transactions); SQS FIFO for sends within 5 minutes; nobody end-to-end into your database — that is the idempotent consumer.
7. **How does a crashed consumer's work get redone in each?** Kafka: rebalance and uncommitted offsets; SQS: lease expiry; RabbitMQ: unacked messages return on channel close; Redis: pending list reclaimed by `XAUTOCLAIM`.
8. **Why did you move from RabbitMQ to Kafka?** More than one consumer needed the same history, replay after bugs, per-key ordering at volume; costs were rebalancing and schema discipline.
9. **Why SQS for the callbacks if you already had Kafka?** Different shape: single consumer, no replay, bursty, Lambda; per-message retry and DLQ out of the box; no cluster cost for a small workload.
10. **What would make you reject Redis Streams for the planned move?** Volume beyond one shard, retention longer than memory allows, the need for replay guarantees across restarts, or Redis being a shared cache whose failure would now take the log down.

## Related
### Prerequisites
- [[Kafka Architecture]]
- [[SQS Fundamentals]]
### Builds on this
- [[Messaging Reliability Patterns]]
- [[Queues for Kafka (Share Groups)]]
- [[SQS and AWS Lambda]]
### Deeper on each axis
- [[Delivery Semantics & Exactly-Once in Kafka]]
- [[Rebalancing Protocols]]
- [[Visibility Timeout, DLQ & Redrive]]
- [[SQS Standard vs FIFO]]
- [[Kafka Storage Internals]]
### Questions that use it
- [[Kafka Interview Questions]]
- [[SQS Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the decision tree on a whiteboard
- [ ] I can name when NOT to use each of the four
- [ ] I can tell the four-move migration story with the trade each accepted
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What were the actual triggers and numbers for RabbitMQ → Kafka and Confluent → MSK (throughput, cost, incident)?
- [ ] For the Redis Streams plan: expected volume, retention, which Redis (shared cache or dedicated), and who writes the pending-list reaper?

Sources:
- https://kafka.apache.org/documentation/
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html
- https://www.rabbitmq.com/docs/queues
- https://redis.io/docs/latest/develop/data-types/streams/
