---
title: Retention, Compaction & Log Segments
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Log compaction, Tombstones, Segment roll, retention.ms]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "A partition is a sequence of segment files; retention deletes whole closed segments by age or size, compaction rewrites closed segments keeping the newest record per key (and removes tombstones after a grace period) — and both operate only on segments that have rolled, which is why 'retention.ms=1h' does not mean 'nothing older than an hour'."
related: ["[[Kafka Storage Internals]]", "[[Topics, Partitions & Replication]]", "[[Offsets & Commit Strategies]]", "[[Kafka Streams Basics]]", "[[Kafka Operations — Lag, Hot Partitions & Monitoring]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Retention, Compaction & Log Segments

> [!abstract] In one sentence
> Kafka never deletes a record; it deletes or rewrites *segments* — `delete` drops closed segments past `retention.ms`/`retention.bytes`, `compact` keeps the latest value per key and drops null-value tombstones after `delete.retention.ms` — so a compacted topic is a replayable changelog and a deleted topic is a sliding window.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A topic has `retention.ms=3600000` (1 h) and the default `segment.bytes` of 1 GiB. The producer writes 10 MB per day. How old can the oldest readable record get?

## Definition

Each partition replica is a directory of **segments**: a `.log` file holding records from a base offset, plus an offset index (`.index`) and a time index (`.timeindex`). Only the last segment, the **active segment**, is written. A segment **rolls** (closes, new one opens) when it reaches `segment.bytes` or its first record is older than `segment.ms`. **Retention** (`cleanup.policy=delete`) is a background task that deletes closed segments whose newest record is older than `retention.ms` or that push the partition over `retention.bytes`. **Compaction** (`cleanup.policy=compact`) is the log cleaner thread rewriting closed segments so that only the most recent record per key remains; a record with a null value is a **tombstone** that deletes the key and is itself removed after `delete.retention.ms`. A topic can use both (`compact,delete`).

## Problem solved

A log that only grows needs a bound. Time/size retention gives a sliding window for event streams where old events lose value. But some topics are *state* — the current balance per account, the latest config per tenant — where losing the oldest record loses a key forever. Compaction keeps the log bounded by the number of live keys instead of by time, so a new consumer (or a Kafka Streams state store, or a cache) can rebuild full state by reading from offset 0.

## How it works

Segments of one partition; retention removes whole closed files from the left, never individual records.

> [!example] Partition P0 on disk: segments by base offset
> ![[Retention, Compaction & Log Segments — Partition P0 on disk- segments by base offset.excalidraw]]
> [[Retention, Compaction & Log Segments — Partition P0 on disk- segments by base offset.excalidraw|Open in Excalidraw]] — amber segments are older than retention.ms and will be deleted whole; the active segment is never cleaned

%% excalidraw-spec
{"kind": "array", "title": "Partition P0 on disk: segments by base offset", "values": ["00000000000", "00000001842", "00000003990", "00000006115", "00000008270 (active)"], "pointers": {"oldest": 0, "retention cut": 2, "active": 4}, "highlight": [0, 1], "caption": "amber segments are older than retention.ms and will be deleted whole; the active segment is never cleaned"}
%%

Compaction keeps the last value per key; here key `acct-7` appears three times, and `acct-9` was tombstoned.

> [!example] Compaction of a closed segment (key -> kept?)
> ![[Retention, Compaction & Log Segments — Compaction of a closed segment (key -- kept-).excalidraw]]
> [[Retention, Compaction & Log Segments — Compaction of a closed segment (key -- kept-).excalidraw|Open in Excalidraw]] — offsets never change; o0, o2, o3 are removed; the tombstone at o5 stays delete.retention.ms

%% excalidraw-spec
{"kind": "grid", "title": "Compaction of a closed segment (key -> kept?)", "col_labels": ["", "o0 acct-7", "o1 acct-3", "o2 acct-7", "o3 acct-9", "o4 acct-7", "o5 acct-9 null"], "row_labels": ["", "before", "after"], "rows": [ [0, 0, 0, 0, 0, 0, 0], [0, 1, 1, 1, 1, 1, 1], [0, 0, 1, 0, 0, 1, 1] ], "highlight": [ [2, 2], [2, 5], [2, 6] ], "caption": "offsets never change; o0, o2, o3 are removed; the tombstone at o5 stays delete.retention.ms"}
%%

```mermaid
flowchart TD
    w["producer appends"] --> act["active segment"]
    act -->|"segment.bytes or segment.ms"| roll["roll: close segment"]
    roll --> closed["closed segments"]
    closed --> pol{"cleanup.policy"}
    pol -->|"delete"| del["delete segment if<br/>newest record > retention.ms<br/>or size > retention.bytes"]
    pol -->|"compact"| dirty{"dirty ratio ><br/>min.cleanable.dirty.ratio?"}
    dirty -->|"yes"| clean["log cleaner: build key->offset map,<br/>rewrite keeping latest per key"]
    clean --> tomb["drop tombstones older than<br/>delete.retention.ms"]
    dirty -->|"no"| wait["wait"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Retention, Compaction & Log Segments — How it works.excalidraw]]
> [[Retention, Compaction & Log Segments — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Rolling.** With 10 MB/day and a 1 GiB segment, the active segment would not roll for ~100 days; retention cannot touch it. That is the predict answer: the oldest record can be ~100 days old unless `segment.ms` (default 7 days) rolls it first — so on low-volume topics `segment.ms` is the real retention clock, and `retention.ms` is only honoured to within one segment.
2. **Delete policy.** The log manager checks every `log.retention.check.interval.ms` (5 min). It deletes a closed segment when its *largest timestamp* is older than `retention.ms`, or when total size exceeds `retention.bytes` (per partition, not per topic). Deleted segments are renamed `.deleted` and removed after `file.delete.delay.ms`.
3. **Compaction.** The cleaner picks the partition with the highest **dirty ratio** (bytes not yet compacted ÷ total), builds an in-memory map key → latest offset over the dirty portion (bounded by `log.cleaner.dedupe.buffer.size`), then copies the clean + dirty segments into new segments keeping only records whose offset is the latest for their key. Offsets are preserved (gaps appear). Records in the active segment and in segments younger than `min.compaction.lag.ms` are never compacted; `max.compaction.lag.ms` forces compaction even at a low dirty ratio.
4. **Tombstones.** A null value marks a key deleted. It survives at least `delete.retention.ms` (24 h) after the segment is cleaned so that a consumer that was reading during that window sees the delete. A consumer that is more than 24 h behind can miss the deletion.
5. **Tiered storage** (KIP-405, production-ready since 3.9): closed segments are copied to object storage after `local.retention.ms`, and consumers reading old offsets fetch from there transparently. Not used by compacted topics. MSK offers it as tiered storage on supported cluster types.
6. **Timestamps.** `message.timestamp.type=CreateTime` (producer-set) or `LogAppendTime`; retention uses whichever the topic stores. A producer sending far-future `CreateTime` values can make segments immortal; 4.0 tightened `message.timestamp.after.max.ms` to 1 hour (KIP-1030).

## Configuration that matters

| Property (topic / broker `log.*`) | Default | Choose | Why |
|---|---|---|---|
| `cleanup.policy` | delete | `compact` for keyed state, `compact,delete` for bounded state | Which cleaner runs |
| `retention.ms` | 604800000 (7 d) | per topic: hours for firehoses, days for events, `-1` with compaction | Age cut |
| `retention.bytes` | -1 | set when disk is the constraint | Size cut *per partition* |
| `segment.bytes` | 1073741824 | 100–256 MiB on low-volume topics | Granularity of retention and compaction |
| `segment.ms` | 604800000 | 1 d on low-volume topics | Time-based roll |
| `min.cleanable.dirty.ratio` | 0.5 | 0.1–0.2 for state topics read often from 0 | How eagerly to compact |
| `min.compaction.lag.ms` | 0 | > consumer catch-up time | Keep recent history uncompacted |
| `max.compaction.lag.ms` | Long.MAX | set for GDPR-style deletes | Force compaction |
| `delete.retention.ms` | 86400000 | ≥ max consumer lag | Tombstone visibility window |
| `log.retention.check.interval.ms` (broker) | 300000 | default | Retention scan period |
| `remote.storage.enable` / `local.retention.ms` | false / -2 | with tiered storage | Local hot window |
| `message.timestamp.type` | CreateTime | `LogAppendTime` for retention-critical topics | Immune to client clocks |

## Code

A compiling model of compaction over a list of (offset, key, value) records with tombstone handling, so you can predict what a consumer from offset 0 will see.

```java
import java.util.*;

record LogRecord(long offset, String key, String value) {}   // value == null is a tombstone

class Compactor {
    /** Keep the latest record per key; drop tombstones older than the grace cut-off (by offset here, by time in Kafka). */
    static List<LogRecord> compact(List<LogRecord> segment, long tombstoneGraceOffset) {
        Map<String, Long> latest = new HashMap<>();
        for (LogRecord r : segment) latest.put(r.key(), r.offset());       // last write wins
        List<LogRecord> out = new ArrayList<>();
        for (LogRecord r : segment) {
            if (latest.get(r.key()) != r.offset()) continue;               // superseded
            if (r.value() == null && r.offset() < tombstoneGraceOffset) continue; // old tombstone
            out.add(r);
        }
        return out;                                                        // offsets preserved, gaps allowed
    }

    static Map<String, String> materialise(List<LogRecord> compacted) {
        Map<String, String> state = new LinkedHashMap<>();
        for (LogRecord r : compacted) {
            if (r.value() == null) state.remove(r.key()); else state.put(r.key(), r.value());
        }
        return state;
    }
}
```

**Time** O(n) · **Space** O(distinct keys)

Topic creation with explicit policies (never rely on broker defaults):

```bash
kafka-topics --create --topic account.balance --partitions 12 --replication-factor 3 \
  --config cleanup.policy=compact --config min.cleanable.dirty.ratio=0.2 \
  --config delete.retention.ms=172800000 --config segment.bytes=268435456
```

## Failure modes

> [!warning] Retention and compaction pitfalls
> - **Retention shorter than consumer recovery.** A consumer down for longer than `retention.ms` restarts past a hole; its committed offset is out of range and `auto.offset.reset` decides silently.
> - **Compaction never runs.** Low-volume state topics with the 1 GiB segment never roll; `kafka-consumer-groups` shows a huge offset range from 0 and new consumers take an hour to start. Lower `segment.bytes`/`segment.ms`.
> - **Compacted topic without keys.** Null-key records cannot be compacted; the cleaner skips them and the topic grows forever (and recent brokers reject null keys on compacted topics with `InvalidRecord`).
> - **Tombstone missed.** A consumer more than `delete.retention.ms` behind rebuilds state with a deleted key still present.
> - **`retention.bytes` per partition.** 12 partitions × 10 GiB is 120 GiB per replica, not 10.
> - **Cleaner thread starvation.** One huge dirty partition blocks compaction for others; watch `max-dirty-percent` and `log-cleaner` metrics.

## How it shows up at work

Removing the auto topic-creation beans was partly about this: an auto-created topic inherits `log.retention.hours=168`, `cleanup.policy=delete` and one partition, and a "config" or "state" topic created that way silently loses keys after a week. On MSK, `retention.ms` directly sets your storage bill and your maximum replay window — the ledger's bulk sync replays need the window to cover the longest plausible outage plus investigation time. Datadog's `kafka.log.size` per topic and `UnderMinIsr` after a disk-full event are the metrics; retention is also the first lever when a broker's EBS volume fills.

## Interview questions

1. **Why does `retention.ms` not delete records exactly on time?** Retention operates on closed segments; the active segment is never deleted, so precision is one segment (`segment.bytes` or `segment.ms`).
2. **What does compaction guarantee?** At least the latest value for every key is retained; older values may be present until the cleaner runs; offsets never change.
3. **What is a tombstone and why does it have a retention?** A null value that deletes a key; kept for `delete.retention.ms` so lagging consumers see the delete.
4. **When do you use `compact,delete`?** Bounded state with an expiry, such as session or presence data: latest per key, and whole segments dropped after `retention.ms`.
5. **Can a consumer rely on reading every version of a key?** No — only from a `delete`-policy topic within retention; compaction removes history.
6. **What is tiered storage and what does it change?** Closed segments move to object storage; local disk holds a short hot window; replay from days ago becomes cheap but slower.
7. **Why can `retention.bytes` surprise you?** It is per partition and per replica.

## Related
### Prerequisites
- [[Topics, Partitions & Replication]]
- [[Kafka Storage Internals]]
### Builds on this
- [[Offsets & Commit Strategies]]
- [[Kafka Streams Basics]]
- [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw segments, the active segment and the retention cut on a whiteboard
- [ ] I can name when NOT to use compaction (unkeyed streams, need full history)
- [ ] I can choose segment, retention and compaction settings for a given topic
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What is `retention.ms` on our busiest MSK topics, and does it cover the longest outage we have had plus a day?
- [ ] Do we have any `compact` topics, and what are their segment sizes?

Sources:
- https://kafka.apache.org/documentation/#compaction
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-405%3A+Kafka+Tiered+Storage
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-1030%3A+Change+constraints+and+default+values+for+various+configurations
