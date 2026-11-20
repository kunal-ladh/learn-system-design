---
title: Design a Key-Value Store
type: problem
category: Stretch
tier: stretch
week: 8
patterns: [Strategy]
tags: [problem, lld, stretch, storage]
aliases: [KV store LLD, In-memory Redis design, Key value database design]
summary: "An in-memory store over a ConcurrentHashMap of immutable Stored(value, version, expiresAt) records: put and delete go through compute so each key changes atomically and the write-ahead log record is appended in the same step, compareAndSet gives optimistic concurrency on the version, TTLs expire lazily on read and actively in a sweep, an EvictionPolicy strategy (LRU here) bounds the size, and recovery is a replay of the log — durability, expiry, eviction and per-key atomicity in about a hundred lines."
related: ["[[Strategy]]", "[[ConcurrentHashMap Internals]]", "[[Atomics & CAS]]", "[[Immutability & Value Objects]]", "[[Design an LRU Cache]]", "[[Design a Concurrent HashMap]]", "[[Design an In-Memory File System]]", "[[Design a Rate Limiter]]"]
priority: medium
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design a Key-Value Store

> [!abstract] In one sentence
> `KeyValueStore.put` runs `data.compute(key, …)` which builds a new immutable `Stored` with the next version and appends `PUT key version expiresAt value` to the `WriteAheadLog` before the map entry changes hands; `get` returns the value unless its expiry has passed, in which case it removes exactly that record; `compareAndSet` succeeds only if the version still matches; an `EvictionPolicy` picks a victim when the store exceeds capacity; and `recover` rebuilds the map by replaying the log, skipping records already expired.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A key is written with a 30-second TTL and then never read again. Lazy expiry alone never removes it. What second mechanism do you need, and does an expiry need its own record in the write-ahead log?

## Requirements

**Functional**

1. `get`, `put` (with optional TTL), `delete`, `size`.
2. Optimistic concurrency: every write bumps a per-key version; `compareAndSet(key, expectedVersion, value)` fails if someone else wrote first.
3. Expiry: expired keys are invisible immediately and reclaimed eventually.
4. Bounded size with a replaceable eviction policy (LRU, LFU, none).
5. Durability: every mutation is appended to a write-ahead log; a restart replays it.
6. Range/prefix scans, transactions, replication, snapshots with log truncation: extensions.

**Non-functional**: reads lock-free; writes atomic per key; log order per key equals apply order; recovery deterministic; clock injected; values opaque strings (bytes in real life).

**Out of scope, say it out loud**: the on-disk format (an interface here), fsync policy, clustering and consensus, secondary indexes.

## Clarifying questions

| Ask | Assume |
|---|---|
| Durable or cache only? | Durable via a WAL interface; in-memory implementation for the interview. |
| TTL semantics? | Absolute expiry computed at write time; overwrite resets it. |
| Eviction when full? | LRU by default behind a strategy; eviction is a delete (logged). |
| Concurrent writers to one key? | Last writer wins unless they use `compareAndSet`. |
| Value size? | Small strings; large values would be stored out of line. |
| Scans needed? | No — a `ConcurrentSkipListMap` if ordered scans are required. |

## Entities & relationships

Nouns: *store, key, value, version, expiry, entry, write-ahead log, record, eviction policy, clock, snapshot*. Verbs: *get, put, delete, compare-and-set, expire, sweep, evict, append, replay*.

`Stored` is an immutable record (value, version, expiresAt). `KeyValueStore` owns the map and orchestrates. `WriteAheadLog` (interface) appends and replays records. `EvictionPolicy` (interface) tracks use and nominates victims. The clock is a `LongSupplier`.

## Class diagram

```mermaid
classDiagram
    class KeyValueStore {
        -data: ConcurrentHashMap~String, Stored~
        -wal: WriteAheadLog
        -eviction: EvictionPolicy
        -clock: LongSupplier
        -capacity: int
        +get(key) Optional~String~
        +put(key, value, ttlMillis) long
        +compareAndSet(key, expectedVersion, value) boolean
        +delete(key) boolean
        +sweep() int
        +recover(wal, eviction, clock, capacity) KeyValueStore
    }
    class Stored {
        <<record>>
        +value: String
        +version: long
        +expiresAt: long
        +expired(now) boolean
    }
    class WriteAheadLog {
        <<interface>>
        +append(record)
        +records() List~String~
    }
    class InMemoryWal
    class EvictionPolicy {
        <<interface>>
        +touched(key)
        +removed(key)
        +victim() Optional~String~
    }
    class LruPolicy
    WriteAheadLog <|.. InMemoryWal
    EvictionPolicy <|.. LruPolicy
    KeyValueStore --> WriteAheadLog
    KeyValueStore --> EvictionPolicy
    KeyValueStore "1" o-- "*" Stored
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Key-Value Store — Class diagram.excalidraw]]
> [[Design a Key-Value Store — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] — `EvictionPolicy` (LRU, LFU, FIFO, none) and `WriteAheadLog` (memory, file with fsync-per-write, file with group commit). Both vary independently of the store's logic; hard-coding either is the smell.
- **Immutable records swapped atomically** — a `Stored` is never mutated; a write replaces it inside `compute`. Readers see the old or the new record, never a mix ([[Immutability & Value Objects]]).
- **Write-ahead logging** — log first, then apply; recovery is replay. It is a technique, not a GoF pattern, and naming it correctly matters.
- Not used: Singleton for the store, Observer (a change feed is an extension), Command (log records are data).

## Key flows

```mermaid
sequenceDiagram
    participant C as Client
    participant S as KeyValueStore
    participant M as ConcurrentHashMap (bin lock for this key)
    participant W as WriteAheadLog
    participant E as EvictionPolicy
    C->>S: put("user:1", "asha", ttl 0)
    S->>M: compute("user:1", fn)
    M->>W: append PUT user:1 v1 0 asha
    M-->>S: Stored(asha, v1, 0) installed
    S->>E: touched("user:1")
    S->>S: size over capacity? evict victim, append DEL
    C->>S: compareAndSet("user:1", v1, "asha k")
    S->>M: computeIfPresent: version still v1? install v2, append PUT
    S-->>C: true
    C->>S: compareAndSet("user:1", v1, "stale")
    S-->>C: false (version is v2)
```

## API

```java
// snippet
interface KvApi {
    Optional<String> get(String key);
    long put(String key, String value, long ttlMillis);                 // returns the new version; ttl 0 = no expiry
    boolean compareAndSet(String key, long expectedVersion, String value);
    boolean delete(String key);
    Optional<Long> version(String key);
    int sweep();                                                        // remove expired keys; run on a schedule
    int size();
}
```

## Concurrency

**Per-key atomicity** comes from `ConcurrentHashMap.compute` / `computeIfPresent`: the remapping function runs while the map holds that key's bin lock, so "read the old record, build the new one, append to the log, install" is one step per key and the log's order for a key always equals the order of applied writes ([[ConcurrentHashMap Internals]]). Cross-key order in the log is arbitrary and that is fine — recovery only needs each key's last record. **Reads** are lock-free; expiry on read uses `remove(key, sameRecord)` so it can't delete a value that was just rewritten. **`compareAndSet`** is optimistic concurrency on the version, the building block for read-modify-write without locks ([[Atomics & CAS]]). The honest caveat: appending to the log inside `compute` holds a bin lock across I/O; a production store uses a single writer thread or group commit instead. The eviction policy is a small synchronized structure — approximate LRU (sampling, like Redis) avoids even that. Say: immutable (`Stored`), per-key atomic (compute), lock-free (reads), synchronized (log append, LRU order).

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.function.*;

record Stored(String value, long version, long expiresAt) {
    boolean expired(long now) { return expiresAt != 0 && now >= expiresAt; }    // 0 = never expires
}

interface WriteAheadLog { void append(String record); List<String> records(); }
final class InMemoryWal implements WriteAheadLog {                              // a file with fsync is the same interface
    private final List<String> lines = new ArrayList<>();
    @Override public synchronized void append(String record) { lines.add(record); }
    @Override public synchronized List<String> records() { return List.copyOf(lines); }
}

interface EvictionPolicy { void touched(String key); void removed(String key); Optional<String> victim(); }
final class LruPolicy implements EvictionPolicy {
    private final LinkedHashSet<String> order = new LinkedHashSet<>();          // least recently used first
    @Override public synchronized void touched(String key) { order.remove(key); order.add(key); }
    @Override public synchronized void removed(String key) { order.remove(key); }
    @Override public synchronized Optional<String> victim() { return order.stream().findFirst(); }
}

final class KeyValueStore {
    private final ConcurrentHashMap<String, Stored> data = new ConcurrentHashMap<>();
    private final WriteAheadLog wal; private final EvictionPolicy eviction; private final LongSupplier clock; private final int capacity;
    KeyValueStore(WriteAheadLog wal, EvictionPolicy eviction, LongSupplier clock, int capacity) { this.wal = wal; this.eviction = eviction; this.clock = clock; this.capacity = capacity; }

    Optional<String> get(String key) {
        Stored s = data.get(key);                                               // lock-free read
        if (s == null) return Optional.empty();
        if (s.expired(clock.getAsLong())) { if (data.remove(key, s)) eviction.removed(key); return Optional.empty(); }   // lazy expiry of exactly this record
        eviction.touched(key);
        return Optional.of(s.value());
    }
    long put(String key, String value, long ttlMillis) {
        long expiresAt = ttlMillis <= 0 ? 0 : clock.getAsLong() + ttlMillis;
        Stored written = data.compute(key, (k, old) -> {                        // atomic per key: log, then install
            Stored s = new Stored(value, old == null ? 1 : old.version() + 1, expiresAt);
            wal.append("PUT\t" + k + "\t" + s.version() + "\t" + expiresAt + "\t" + value);
            return s;
        });
        eviction.touched(key); evictIfNeeded();
        return written.version();
    }
    boolean compareAndSet(String key, long expectedVersion, String value) {     // optimistic concurrency on the version
        boolean[] swapped = { false };
        data.computeIfPresent(key, (k, old) -> {
            if (old.version() != expectedVersion || old.expired(clock.getAsLong())) return old;
            Stored s = new Stored(value, old.version() + 1, old.expiresAt());
            wal.append("PUT\t" + k + "\t" + s.version() + "\t" + s.expiresAt() + "\t" + value);
            swapped[0] = true; return s;
        });
        if (swapped[0]) eviction.touched(key);
        return swapped[0];
    }
    boolean delete(String key) {
        boolean[] removed = { false };
        data.computeIfPresent(key, (k, old) -> { wal.append("DEL\t" + k); removed[0] = true; return null; });
        if (removed[0]) eviction.removed(key);
        return removed[0];
    }
    int sweep() {                                                               // active expiry for keys nobody reads
        long now = clock.getAsLong(); int n = 0;
        for (Map.Entry<String, Stored> e : data.entrySet()) if (e.getValue().expired(now) && data.remove(e.getKey(), e.getValue())) { eviction.removed(e.getKey()); n++; }
        return n;
    }
    private void evictIfNeeded() {
        while (data.size() > capacity) {
            Optional<String> victim = eviction.victim();
            if (victim.isEmpty()) return;
            delete(victim.get()); eviction.removed(victim.get());               // an eviction is a logged delete
        }
    }
    Optional<Long> version(String key) { Stored s = data.get(key); return s == null ? Optional.empty() : Optional.of(s.version()); }
    int size() { return data.size(); }

    static KeyValueStore recover(WriteAheadLog wal, EvictionPolicy eviction, LongSupplier clock, int capacity) {
        KeyValueStore store = new KeyValueStore(wal, eviction, clock, capacity);
        long now = clock.getAsLong();
        for (String line : wal.records()) {                                     // replay without re-logging
            String[] f = line.split("\t", 5);
            if (f[0].equals("DEL")) { store.data.remove(f[1]); eviction.removed(f[1]); continue; }
            Stored s = new Stored(f[4], Long.parseLong(f[2]), Long.parseLong(f[3]));
            if (s.expired(now)) { store.data.remove(f[1]); eviction.removed(f[1]); } else { store.data.put(f[1], s); eviction.touched(f[1]); }
        }
        return store;
    }
}

class Demo {
    static void run() {
        long[] now = { 1_000 };
        InMemoryWal wal = new InMemoryWal();
        KeyValueStore kv = new KeyValueStore(wal, new LruPolicy(), () -> now[0], 2);
        long v1 = kv.put("user:1", "asha", 0);
        kv.put("session:9", "token", 500);                                        // expires at 1500
        boolean first = kv.compareAndSet("user:1", v1, "asha k"), stale = kv.compareAndSet("user:1", v1, "lost update");   // true, false
        now[0] = 1_600;
        int swept = kv.sweep();                                                   // session:9 reclaimed
        kv.put("a", "1", 0); kv.get("user:1"); kv.put("b", "2", 0);              // capacity 2: "a" is least recently used -> evicted
        KeyValueStore again = KeyValueStore.recover(wal, new LruPolicy(), () -> now[0], 2);
        System.out.println(v1 + " " + first + " " + stale + " " + swept + " " + kv.get("a").isPresent() + " " + kv.get("b").orElse("?")
            + " | " + again.get("user:1").orElse("?") + " " + again.version("user:1").orElse(0L) + " " + again.size() + " wal=" + wal.records().size());
        // 1 true false 1 false 2 | asha k 2 2 wal=6
    }
}
```

## Extensions & follow-ups

- **Snapshots and log truncation**: periodically write the whole map to a snapshot file with the log position, then drop older log segments; recovery = load snapshot + replay the tail.
- **Group commit**: a single writer thread drains a queue of mutations, appends a batch, fsyncs once, then completes the callers' futures — durability without an fsync per write.
- **Ordered scans**: `ConcurrentSkipListMap` for prefix and range queries.
- **Transactions**: multi-key compare-and-set by locking keys in sorted order, or optimistic validation of versions at commit.
- **Approximate LRU / LFU**: sample K random keys and evict the best candidate (Redis), removing the global order structure.
- **Replication**: ship the log to followers; the log record already carries the version.
- **Change feed**: [[Observer]] over applied log records.

> [!question] What changes if…
> …values are 10 MB blobs? (Store them out of line — the map holds a pointer and a checksum, the log holds the blob once; eviction and TTL logic are untouched.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Immutable `Stored` + `compute` | per-key atomicity without your own locks | an allocation per write |
| Log append inside `compute` | log order per key equals apply order | a bin lock held across (simulated) I/O — hence group commit in real stores |
| Lazy + active expiry | invisible immediately, reclaimed eventually | a sweeper to run and tune |
| Expiry not logged | fewer log records; replay recomputes it from `expiresAt` | recovery needs a sane clock |
| Exact LRU in a synchronized set | simple, correct | one more contended structure; approximate LRU scales better |

## Red flags to avoid

> [!warning] What loses points here
> - `if (map.containsKey(k)) map.put(k, f(map.get(k)))` called atomic.
> - Mutating a stored object in place while readers hold it.
> - Applying to the map and *then* logging (a crash in between loses an acknowledged write).
> - TTL implemented only on read (memory leak for cold keys) or with a timer per key.
> - `System.currentTimeMillis()` inside the store — untestable expiry.
> - Eviction that silently skips the log (the key resurrects after restart).

## Interview script

- **Minute 0–4**: "Get/put/delete with TTL; versions and compare-and-set; bounded with pluggable eviction; write-ahead log and replay; scans, transactions and replication as extensions."
- **Minute 5–14**: nouns; immutable `Stored`; `KeyValueStore` over a `ConcurrentHashMap`; `WriteAheadLog` and `EvictionPolicy` as strategies; injected clock.
- **Minute 15–19**: the API; ask about durability and scans.
- **Minute 20–24**: concurrency — "`compute` per key, log-then-install inside it, lock-free reads, `remove(key, value)` for expiry, CAS on versions; caveat about I/O under the bin lock and group commit."
- **Minute 25–40**: code `put`, `get` with lazy expiry, `compareAndSet`, `sweep`, `recover`.
- **Minute 41–45**: snapshots and truncation, group commit, skip list for scans, approximate LRU, replication from the log.

## Related

### Patterns
- [[Strategy]] — eviction and the log implementation

### Concurrency
- [[ConcurrentHashMap Internals]] — why `compute` is atomic per key · [[Atomics & CAS]] — versions as optimistic locks · [[Immutability & Value Objects]] — `Stored` as a record

### Similar problems
- [[Design an LRU Cache]] — the eviction half in depth
- [[Design a Concurrent HashMap]] — the map underneath
- [[Design an In-Memory File System]] — hierarchical namespace, same durability questions
- [[Design a Rate Limiter]] — per-key atomic counters

### Framework
- [[Concurrency in LLD Interviews]] · [[45-Minute LLD Framework]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `put` and `compareAndSet` from memory, then explain why the log append sits inside `compute` and what a production store does instead.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] With group commit, when exactly may the store acknowledge a write to the client, and what does a reader see before the fsync completes?
- [ ] How does a snapshot stay consistent while writes continue — copy-on-write of the map, or a log position plus idempotent replay?
