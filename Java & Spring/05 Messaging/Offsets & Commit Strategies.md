---
title: Offsets & Commit Strategies
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Offset commit, commitSync, commitAsync, auto commit]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "A committed offset is the next record a group will read after a restart or rebalance; where you commit relative to processing decides whether a crash duplicates or loses records, and auto-commit, manual sync/async, and per-record versus per-batch are the four strategies with different windows of exposure."
related: ["[[Kafka Consumers & Consumer Groups]]", "[[Delivery Semantics & Exactly-Once in Kafka]]", "[[Spring Kafka Essentials]]", "[[Rebalancing Protocols]]", "[[Messaging Reliability Patterns]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Offsets & Commit Strategies

> [!abstract] In one sentence
> Kafka tracks per-group progress as one number per partition — the offset of the *next* record to read — stored in `__consumer_offsets`; commit after processing for at-least-once, before for at-most-once, and in the same transaction as your side effects for exactly-once.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You consume offsets 100–104 in one poll, process them all, and the process is killed just before the commit. After restart, which offset is read first, and which records are processed twice?

## Definition

An **offset** is a record's position in a partition. A **committed offset** is a (group, topic, partition) → offset entry in the internal `__consumer_offsets` topic, written by `OffsetCommit` requests and read by the coordinator when a member is assigned the partition. By convention the committed value is the offset of the *next* record to read (last processed + 1). The current **position** of a live consumer is in memory and advances on every `poll()`; committing moves the durable marker up to it (or to any explicit offset you choose).

## Problem solved

Per-record acknowledgement means per-record broker state. A single integer per partition means commits can be batched, delayed, or skipped entirely without the broker caring — and a group can be rewound by writing one number. The cost is that correctness moves to you: the commit position relative to your side effects decides duplicates versus loss.

## How it works

Five records consumed, three processed, nothing committed yet — the window the prediction question is about.

> [!example] Partition P2, consumer position vs committed offset
> ![[Offsets & Commit Strategies — Partition P2, consumer position vs committed offset.excalidraw]]
> [[Offsets & Commit Strategies — Partition P2, consumer position vs committed offset.excalidraw|Open in Excalidraw]] — crash now → restart reads 100 again; 100-102 are processed twice

%% excalidraw-spec
{"kind": "array", "title": "Partition P2, consumer position vs committed offset", "values": [100, 101, 102, 103, 104, 105, 106], "pointers": {"committed": 0, "processed": 3, "position": 5, "LEO": 7}, "highlight": [0, 1, 2], "caption": "crash now → restart reads 100 again; 100-102 are processed twice"}
%%

```mermaid
flowchart TD
    poll["poll() returns 100..104<br/>position = 105"] --> which{"commit when?"}
    which -->|"auto-commit on next poll"| a["commit 105 only if<br/>auto.commit.interval.ms elapsed"]
    which -->|"commitSync after batch"| b["process all, then commit 105"]
    which -->|"per record"| c["process 100, commit 101,<br/>process 101, commit 102 ..."]
    which -->|"before processing"| d["commit 105, then process<br/>(at-most-once)"]
    a --> ra["crash: replay up to 5 s of records"]
    b --> rb["crash: replay the batch"]
    c --> rc["crash: replay one record,<br/>5x commit traffic"]
    d --> rd["crash: lose unprocessed records"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Offsets & Commit Strategies — How it works.excalidraw]]
> [[Offsets & Commit Strategies — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Auto-commit** (`enable.auto.commit=true`, default in the raw client). On every `poll()` (and on `close()`), if `auto.commit.interval.ms` (5 s) has elapsed, the consumer commits the *positions returned by the previous poll* asynchronously. Safe only if everything from the previous poll was fully processed before this poll — which the loop in [[Kafka Consumers & Consumer Groups]] guarantees, but a hand-off to a thread pool does not.
2. **`commitSync()`** blocks until the coordinator acknowledges, retrying on retriable errors. Use it before a partition is revoked and at shutdown. Cost: one round trip per call on the poll thread.
3. **`commitAsync()`** sends and returns; the callback reports success or failure. Do not retry a failed async commit naively — a later commit may already have moved the offset forward, and retrying the older one would move it back. Standard pattern: `commitAsync` in the loop, `commitSync` in `finally`.
4. **Explicit offsets.** `commitSync(Map<TopicPartition, OffsetAndMetadata>)` commits exactly what you pass. The metadata string (up to `offset.metadata.max.bytes`, 4 KiB) can carry a checkpoint id.
5. **Seeking.** `seek`, `seekToBeginning`, `seekToEnd`, and `offsetsForTimes` set the in-memory position; it becomes durable only on the next commit. Operationally, `kafka-consumer-groups --reset-offsets --to-datetime` while the group is *inactive* is the replay tool.
6. **Expiry.** Committed offsets for a group with no members are kept for `offsets.retention.minutes` (7 days); after that the group starts from `auto.offset.reset`.
7. **Transactions.** `producer.sendOffsetsToTransaction(offsets, groupMetadata)` writes the commit as part of a producer transaction — the consume-transform-produce exactly-once pattern in [[Kafka Transactions & Idempotent Producer]].

Prediction answer: restart reads 100 (the last committed value), and 100–104 are processed again. With auto-commit the window is up to 5 s of records; with commit-after-batch it is exactly one batch; the fix for the duplicates is an idempotent consumer, not a different commit timing.

## Configuration that matters

| Property | Default | Choose | Why |
|---|---|---|---|
| `enable.auto.commit` | true (raw client); Spring sets false | false | The container or your code commits deliberately |
| `auto.commit.interval.ms` | 5000 | — | Replay window with auto-commit |
| `auto.offset.reset` | latest | `earliest` for workers | Applies only without a committed offset |
| `offsets.retention.minutes` (broker) | 10080 | default | Offsets of idle groups expire after 7 days |
| `offset.metadata.max.bytes` (broker) | 4096 | default | Metadata per commit |
| `isolation.level` | read_uncommitted | `read_committed` with EOS upstream | Hide aborted records |
| Spring `AckMode` | BATCH | `MANUAL_IMMEDIATE` or `RECORD` for money paths | See [[Spring Kafka Essentials]] |
| Spring `spring.kafka.consumer.enable-auto-commit` | false | false | Spring Kafka manages commits |

## Code

A compiling offset tracker for the "worker pool per partition" pattern: records go to workers out of order, but you may only commit the lowest contiguous processed offset + 1. This is the mechanism behind every "parallel consumer" library.

```java
import java.util.*;

class CommittableOffsets {
    private final Map<Integer, TreeSet<Long>> done = new HashMap<>();      // partition -> processed offsets
    private final Map<Integer, Long> committed = new HashMap<>();          // partition -> next-to-read already committed

    void markProcessed(int partition, long offset) {
        done.computeIfAbsent(partition, k -> new TreeSet<>()).add(offset);
    }

    /** Highest offset such that every offset below it on this partition is processed; returns the value to commit (next-to-read). */
    OptionalLong committable(int partition) {
        TreeSet<Long> set = done.getOrDefault(partition, new TreeSet<>());
        long next = committed.getOrDefault(partition, set.isEmpty() ? 0L : set.first());
        while (set.contains(next)) next++;
        long base = committed.getOrDefault(partition, set.isEmpty() ? 0L : set.first());
        return next == base ? OptionalLong.empty() : OptionalLong.of(next);
    }

    void committed(int partition, long nextToRead) {
        committed.put(partition, nextToRead);
        TreeSet<Long> set = done.get(partition);
        if (set != null) set.headSet(nextToRead).clear();             // forget everything below the commit
    }
}
```

**Time** O(k) per commit for k contiguous offsets · **Space** O(in-flight records)

The manual-commit loop in the raw client, with the async-in-loop / sync-on-exit pattern:

```java
// snippet — kafka-clients
try {
    while (running) {
        ConsumerRecords<String, String> records = consumer.poll(Duration.ofMillis(500));
        for (ConsumerRecord<String, String> r : records) process(r);
        consumer.commitAsync((offsets, ex) -> { if (ex != null) log.warn("async commit failed {}", offsets, ex); });
    }
} finally {
    try { consumer.commitSync(); } finally { consumer.close(); }
}
```

## Failure modes

> [!warning] Commit pitfalls
> - **Committing the record's own offset.** Committing 104 after processing 104 means 104 is read again on restart. Commit `offset + 1` (Spring and `commitSync()` without arguments do this for you).
> - **Auto-commit with async processing.** Records handed to a thread pool are "returned by the previous poll" and get committed before they are done — silent loss on crash.
> - **Retrying `commitAsync` failures** can rewind a newer commit. Track a sequence and only retry if no later commit was issued.
> - **Offsets expiring during a long outage.** A consumer down for more than `offsets.retention.minutes` restarts at `auto.offset.reset`; `latest` means a silent gap.
> - **Committed offset beyond retention.** If retention deleted the committed record, the position is out of range and `auto.offset.reset` applies — again silently.
> - **Commit per record on a 50k rec/s topic.** `__consumer_offsets` becomes the bottleneck; commit per batch and make the consumer idempotent instead.

## How it shows up at work

"Missed-message prevention" on the NSDL services is a commit-strategy question on the consumer side: if the commit happens before the NSDL callback is durably recorded, a pod restart between the two loses the message. The ordering that cannot lose data is process → persist → commit, with Spring's `MANUAL_IMMEDIATE` or `RECORD` ack mode so the commit is tied to the record and not to a 5 s timer. For the ledger's bulk sync with rate limiting, per-batch commit after the rate-limited writes is the right granularity, and the idempotent-consumer key (transaction id) makes the inevitable replay after a rebalance harmless — see [[Messaging Reliability Patterns]].

## Interview questions

1. **What does a committed offset represent?** The next offset the group should read for that partition; last processed + 1.
2. **Where are offsets stored?** In the compacted internal topic `__consumer_offsets`, keyed by (group, topic, partition); the coordinator caches them.
3. **When is auto-commit unsafe?** Whenever processing of the previous poll's records is not complete at the next `poll()` — thread pools, async I/O.
4. **`commitSync` vs `commitAsync`?** Sync blocks and retries; async returns immediately and must not be retried blindly. Async in the loop, sync on exit and on revocation.
5. **How do you replay a topic for one group?** Stop the group, `kafka-consumer-groups --reset-offsets --to-datetime/--to-earliest --execute`, start the group; or `seek` in code.
6. **What happens if a committed offset no longer exists?** `auto.offset.reset` decides: `earliest` replays what is left, `latest` skips, `none` throws.
7. **How do you commit exactly once with a produce?** `sendOffsetsToTransaction` inside a producer transaction; consumers downstream use `read_committed`.

## Related
### Prerequisites
- [[Kafka Consumers & Consumer Groups]]
### Builds on this
- [[Delivery Semantics & Exactly-Once in Kafka]]
- [[Kafka Transactions & Idempotent Producer]]
- [[Spring Kafka Essentials]]
- [[Messaging Reliability Patterns]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw position vs committed offset and the crash window on a whiteboard
- [ ] I can name when NOT to use auto-commit
- [ ] I can pick a commit strategy for a given loss/duplicate tolerance
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our Spring listeners run with the default `BATCH` ack mode on a money-moving path?
- [ ] Do we have a runbook for resetting a group's offsets on MSK, and who has the ACL to do it?

Sources:
- https://kafka.apache.org/documentation/#consumerconfigs
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-1106%3A+Add+duration+based+offset+reset+option+for+consumer+clients
