---
title: Kafka Storage Internals
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Log segments on disk, Offset index, Page cache, Zero-copy]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "A partition is a directory of append-only segment files plus sparse offset and time indexes; Kafka is fast because every write is a sequential append into the page cache and every read is a binary search in a tiny index followed by a zero-copy sendfile of already-compressed record batches."
related: ["[[Retention, Compaction & Log Segments]]", "[[Topics, Partitions & Replication]]", "[[Kafka Producers]]", "[[Kafka Operations — Lag, Hot Partitions & Monitoring]]", "[[KRaft & Kafka 4.x]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Kafka Storage Internals

> [!abstract] In one sentence
> A partition on disk is a folder of `.log` segment files written strictly by append, each paired with a sparse `.index` (offset → byte position) and `.timeindex` (timestamp → offset), and the broker never deserialises a record batch — it hands the producer's compressed bytes to the OS page cache on write and to the socket with `sendfile` on read.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A consumer asks for offset 1,000,003 in a partition whose oldest segment starts at 0 and whose segments are ~2,000 records each. How many disk reads does the broker need to find the byte position, and how many records does it deserialise to serve the fetch?

## Definition

Each topic partition maps to one directory on one broker's log directory (`log.dirs`), named `<topic>-<partition>`. Inside are **segments**: a `.log` file holding record batches, a `.index` file mapping *relative* offsets to byte positions, a `.timeindex` file mapping timestamps to offsets, and occasionally `.snapshot` (producer-id state) and `.txnindex` (aborted transactions) files. Only the last segment, the **active segment**, is ever written. Segment file names are the **base offset** zero-padded to 20 digits, so a sorted directory listing is already a sorted index of the partition.

## Problem solved

A message broker that stores each message as a row in a database pays random I/O on write and on read, plus serialisation on both sides. Kafka's design bet is that disks are fast at sequential I/O (hundreds of MB/s even on spinning disks, GB/s on NVMe), that the OS page cache is a better cache than anything the JVM could build, and that the broker should never look inside a record batch. Those three choices are why a single broker can serve hundreds of MB/s with a small heap, and why [[Retention, Compaction & Log Segments]] can delete whole files instead of individual rows.

## How it works

```mermaid
flowchart LR
    p["Producer batch<br/>(ZSTD compressed)"] -->|"ProduceRequest"| b["Broker"]
    b --> v["validate CRC, assign offsets<br/>(no decompress for ZSTD)"]
    v --> a["append to active .log<br/>(page cache, not fsync)"]
    a --> i["every log.index.interval.bytes:<br/>add .index + .timeindex entry"]
    i --> r["replica fetch<br/>(same bytes, same path)"]
    c["Consumer fetch(offset)"] --> s["find segment by<br/>file name (base offset)"]
    s --> bs["binary search .index"]
    bs --> sc["scan forward in .log<br/>to the exact batch"]
    sc --> z["sendfile() to socket:<br/>zero-copy, still compressed"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Kafka Storage Internals — How it works.excalidraw]]
> [[Kafka Storage Internals — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Write path.** The producer sends a `RecordBatch` already compressed with the producer's codec. The broker validates the CRC and header, assigns the base offset and the log-append timestamp, and appends the bytes to the active segment with a positional write. The write lands in the **page cache**; `fsync` is not on the hot path (`log.flush.interval.messages` is effectively infinite by default). Durability comes from replication, not from flushing — see [[Topics, Partitions & Replication]].
2. **Sparse indexes.** Not every record gets an index entry. Every `log.index.interval.bytes` (4 KB) of appended data, one entry `(relativeOffset: int32, position: int32)` goes into `.index`, and `(timestamp: int64, relativeOffset: int32)` into `.timeindex`. Relative offsets are 4 bytes because they are measured from the segment's base offset, which caps a segment at 2^31 records. Index files are memory-mapped and pre-allocated to `log.index.size.max.bytes` (10 MB), then trimmed when the segment rolls.
3. **Read path.** A fetch for offset *o* finds the segment with the largest base offset ≤ *o* (a lookup in a skip list of segments kept in memory), binary-searches its `.index` for the largest indexed offset ≤ *o*, seeks to that byte position and scans forward batch by batch until it reaches the batch containing *o*. The response is written with `FileChannel.transferTo` (`sendfile`): the bytes move from page cache to socket without entering JVM heap, and without decompression. The consumer decompresses.
4. **Segment roll.** The active segment closes when it reaches `log.segment.bytes` (1 GB), `log.roll.ms` (7 days), or when the index files fill up. A closed segment is immutable; it is the unit of retention and compaction.
5. **Timestamp lookups.** `offsetsForTimes` (consumer) and `kafka-consumer-groups --reset-offsets --to-datetime` use `.timeindex` first, then `.index`. Timestamps are only guaranteed monotonic per segment when `log.message.timestamp.type=LogAppendTime`; with `CreateTime` an out-of-order producer clock can make the time index skip entries.
6. **Tiered storage (KIP-405).** Closed segments can be copied to object storage and deleted locally after `local.retention.ms`; fetches for old offsets stream from remote. Production-ready since 3.9; on MSK it is the "tiered storage" toggle. The local read path is unchanged for recent data.

Here is one segment's two files side by side, for a segment with base offset 6115.

> [!example] Segment 00000000000000006115: sparse .index vs .log
> ![[Kafka Storage Internals — Segment 00000000000000006115- sparse .index vs .log.excalidraw]]
> [[Kafka Storage Internals — Segment 00000000000000006115- sparse .index vs .log.excalidraw|Open in Excalidraw]] — fetch(6195): rel = 80, largest indexed rel <= 80 is 77 at byte 8201, scan forward 3 records; the batch range row is empty on purpose because the index knows nothing about batches

%% excalidraw-spec
{"kind": "grid", "title": "Segment 00000000000000006115: sparse .index vs .log", "col_labels": ["", "entry 0", "entry 1", "entry 2", "entry 3"], "row_labels": ["", "rel. offset", "byte position", "batch range"], "rows": [ [0, 0, 0, 0, 0], [0, 0, 38, 77, 119], [0, 0, 4096, 8201, 12290], [0, 0, 0, 0, 0] ], "highlight": [ [1, 3], [2, 3] ], "caption": "fetch(6195): rel = 80, largest indexed rel <= 80 is 77 at byte 8201, scan forward 3 records; the batch range row is empty on purpose because the index knows nothing about batches"}
%%

Prediction answer: finding the segment is an in-memory lookup; the `.index` is memory-mapped, so the binary search touches a page or two; then one forward scan inside the `.log`. The broker deserialises **zero** records — it validates nothing on read and ships the batch as stored.

## Configuration that matters

| Property | Default | Choose | Why |
|---|---|---|---|
| `log.segment.bytes` | 1 GiB | 256 MiB – 1 GiB | Smaller segments = finer retention/compaction granularity, more files and index memory |
| `log.roll.ms` | 7 d | default | Time-based roll keeps low-volume partitions from holding stale data in the active segment |
| `log.index.interval.bytes` | 4096 | default | Denser index → more memory, slightly shorter forward scans |
| `log.index.size.max.bytes` | 10 MiB | default | Caps index; segment rolls when full |
| `log.flush.interval.messages` | Long.MAX | leave | Do **not** fsync per message; rely on `acks=all` + `min.insync.replicas` |
| `log.message.timestamp.type` | CreateTime | `LogAppendTime` for audit topics | Monotonic time index, honest "when did the broker see it" |
| `compression.type` (broker/topic) | producer | `producer` | Keeps the producer's ZSTD batches intact; `zstd` here would recompress |
| `num.recovery.threads.per.data.dir` | 1 | cores / dirs | Faster log recovery after an unclean shutdown |
| `remote.storage.enable` (topic) | false | true for long-retention topics | KIP-405 tiered storage |
| `message.max.bytes` | 1 MiB | match producer `max.request.size` | Batch size cap after compression |

## Code

The whole read path in miniature: a sparse index, a binary search for the floor entry, and a forward scan. This is what `OffsetIndex.lookup` plus `LogSegment.read` do, minus the memory mapping.

```java
import java.util.*;

/** One segment: records (offset -> size in bytes) and a sparse index built every INDEX_INTERVAL bytes. */
class SegmentReader {
    static final int INDEX_INTERVAL = 4096;
    record IndexEntry(int relativeOffset, int position) {}

    final long baseOffset;
    final List<Integer> sizes = new ArrayList<>();      // size of each record, in offset order
    final List<IndexEntry> index = new ArrayList<>();   // sparse: relativeOffset -> byte position
    private int bytesSinceIndex = 0, position = 0;

    SegmentReader(long baseOffset) { this.baseOffset = baseOffset; index.add(new IndexEntry(0, 0)); }

    void append(int size) {                             // the broker appends bytes; we only track positions
        sizes.add(size);
        position += size;
        bytesSinceIndex += size;
        if (bytesSinceIndex >= INDEX_INTERVAL) {        // sparse index entry for the *next* record
            index.add(new IndexEntry(sizes.size(), position));
            bytesSinceIndex = 0;
        }
    }

    /** Byte position of the record at absolute offset `target`, like OffsetIndex.lookup + forward scan. */
    int positionOf(long target) {
        int rel = (int) (target - baseOffset);
        if (rel < 0 || rel >= sizes.size()) throw new NoSuchElementException("offset " + target);
        int lo = 0, hi = index.size() - 1;              // floor entry: largest relativeOffset <= rel
        while (lo < hi) {
            int mid = (lo + hi + 1) >>> 1;
            if (index.get(mid).relativeOffset() <= rel) lo = mid; else hi = mid - 1;
        }
        IndexEntry e = index.get(lo);
        int pos = e.position();
        for (int i = e.relativeOffset(); i < rel; i++) pos += sizes.get(i);   // forward scan
        return pos;
    }
}
```

**Time** O(log(index entries) + records per 4 KB) · **Space** O(bytes / 4 KB) for the index

Reading a topic's on-disk layout on a broker (or an MSK broker via `kafka-dump-log`):

```bash
# snippet
kafka-dump-log.sh --files /var/kafka/ledger-sync-3/00000000000000006115.log --print-data-log | head
kafka-dump-log.sh --files /var/kafka/ledger-sync-3/00000000000000006115.index
```

## Failure modes

> [!warning] Storage pitfalls
> - **Many small partitions** multiply open file handles (3 files per segment per partition) and mmap'd index memory; thousands of partitions per broker need `ulimit -n` raised and `vm.max_map_count` checked.
> - **Page cache starvation.** A JVM heap sized to "use all the RAM" leaves nothing for the page cache; brokers want a modest heap (6–8 GB) and most of the box for the cache. A consumer reading old data (a replay) evicts hot pages for everyone — that is why lagging consumers hurt healthy ones.
> - **`compression.type=zstd` on the broker/topic** with a producer that already sends ZSTD recompresses nothing but costs CPU to check; set it to `producer` and let the client decide.
> - **Record batches larger than `message.max.bytes`** are rejected after compression size, so a 5 MB JSON that compresses to 900 KB passes and a 1.2 MB one fails — size limits are post-compression.
> - **`CreateTime` with skewed producer clocks** makes time-based retention and `offsetsForTimes` unreliable; a producer 3 days in the future makes a segment immortal under `retention.ms`.
> - **Unclean shutdown** triggers log recovery: every segment after the last clean checkpoint is CRC-scanned on startup, which on a big broker is minutes of unavailability — hence the `num.recovery.threads.per.data.dir` tuning.

## How it shows up at work

The MSK migration with ZSTD is really a storage decision: ZSTD batches from the API and worker modules are stored as-is, replicated as-is and fetched as-is, so the compression ratio you measured on the producer is the ratio you pay for in EBS and in cross-AZ replication traffic (which MSK bills). Two consequences worth knowing for the interview: `compression.type=producer` on the topics is what keeps the broker out of the loop, and the broker's `message.max.bytes` applies to the compressed batch, which is why the bulk transaction sync on the ledger service can push larger logical batches than a 1 MiB limit suggests. The HLD vault's Kafka note covers the system-level view; this note is the bytes-on-disk view behind it.

## Interview questions

1. **Why is Kafka fast on disk?** Sequential appends into the page cache, no per-message fsync, sparse indexes, zero-copy `sendfile` reads, and no (de)serialisation on the broker.
2. **What files make up a segment?** `.log` (record batches), `.index` (relative offset → byte position), `.timeindex` (timestamp → relative offset), plus `.snapshot`/`.txnindex` where applicable.
3. **Why are index offsets relative and 4 bytes?** They are measured from the segment base offset in the file name, halving index size; it limits a segment to 2^31 records.
4. **How does a fetch for an arbitrary offset work?** Segment lookup by base offset, binary search in the index for the floor entry, forward scan in the log to the batch.
5. **Does the broker decompress batches?** Not for the read path; on the write path it validates headers and, for most codecs, does not recompress when `compression.type=producer`.
6. **What is the page cache's role?** It is Kafka's cache; reads of recent data never hit disk, and the broker heap stays small.
7. **What breaks when the active segment never rolls?** Retention cannot delete it; a low-volume topic keeps old data until `log.roll.ms` fires.
8. **Where does zero-copy stop working?** When the broker must transform bytes: TLS without kernel TLS, down-conversion for very old client message formats (removed in 4.0, KIP-724), or broker-side recompression.

## Related
### Prerequisites
- [[Topics, Partitions & Replication]]
- [[Retention, Compaction & Log Segments]]
### Builds on this
- [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
- [[KRaft & Kafka 4.x]]
- [[Kafka Producers]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw a segment's three files and trace a fetch on a whiteboard
- [ ] I can name when NOT to rely on the page cache (replays, oversized heaps)
- [ ] I can explain why `compression.type=producer` matters for our ZSTD setup
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What `log.segment.bytes` and `message.max.bytes` are set on our MSK cluster configuration, and are any topics overriding them?
- [ ] Is tiered storage enabled on MSK for the long-retention audit topics, and what is `local.retention.ms`?

Sources:
- https://kafka.apache.org/documentation/#log
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-405%3A+Kafka+Tiered+Storage
- https://kafka.apache.org/blog/2025/03/18/apache-kafka-4.0.0-release-announcement/
