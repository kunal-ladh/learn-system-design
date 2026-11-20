---
title: Kafka Transactions & Idempotent Producer
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Transactional producer, PID, Producer epoch, Transaction coordinator]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "The idempotent producer is a (producer id, epoch, per-partition sequence) stamp that lets the broker drop retried batches; transactions add a coordinator, a transactional.id for fencing, and commit/abort markers so a set of writes across partitions plus an offset commit becomes atomic for read_committed readers."
related: ["[[Kafka Producers]]", "[[Delivery Semantics & Exactly-Once in Kafka]]", "[[Offsets & Commit Strategies]]", "[[Spring Kafka Essentials]]", "[[Kafka Streams Basics]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Kafka Transactions & Idempotent Producer

> [!abstract] In one sentence
> Idempotence is per-partition sequence numbering so a retry is recognised and discarded; a transaction is a coordinator-tracked set of partitions that all receive a COMMIT or ABORT control record at the end, which `read_committed` consumers use to hide the aborted ones — and `transactional.id` is what makes a restarted producer safe by fencing its predecessor.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Two pods start with the same `transactional.id`. The first is mid-transaction when the second calls `initTransactions()`. What happens to the first pod's open transaction, and what exception does it see on its next `send()`?

## Definition

**Idempotent producer** (`enable.idempotence=true`, default since 3.0): on first use the producer obtains a **producer id (PID)** and **epoch** from a broker; every batch to a partition carries a monotonically increasing **sequence number**. The partition leader stores the last five (PID, sequence) pairs per partition and treats a repeat as a duplicate (acknowledged, not appended) and a gap as `OutOfOrderSequenceException`.

**Transactional producer** (`transactional.id` set): the producer registers with a **transaction coordinator** (leader of a `__transaction_state` partition chosen by hashing the id), which persists the transaction's state and participating partitions. `commitTransaction()` makes the coordinator write a **control record** (COMMIT or ABORT marker) to every partition in the transaction and to `__consumer_offsets` if offsets were included. Consumers with `isolation.level=read_committed` buffer records until they see the marker and skip aborted ones; their fetch is capped at the **last stable offset (LSO)**.

## Problem solved

Retries create duplicates; multi-partition writes can half-succeed; a crashed-and-restarted producer can resume and double-write what its previous incarnation already wrote. Idempotence solves the first within a session, transactions solve the second, and `transactional.id` fencing solves the third — together they make "read from Kafka, write to Kafka, commit offsets" an atomic unit, which is what Kafka Streams' `processing.guarantee=exactly_once_v2` is built on.

## How it works

```mermaid
sequenceDiagram
    participant P as Producer (txn id T)
    participant TC as Txn coordinator
    participant L1 as Leader P0
    participant L2 as Leader P1
    participant GC as Group coordinator
    P->>TC: InitProducerId(T)
    TC-->>P: PID=42, epoch=7 (fences epoch 6)
    P->>TC: AddPartitionsToTxn(P0,P1)
    P->>L1: produce (PID 42, seq 0..3)
    P->>L2: produce (PID 42, seq 0..1)
    P->>TC: AddOffsetsToTxn + TxnOffsetCommit
    P->>TC: EndTxn(commit)
    TC->>TC: write PREPARE_COMMIT
    TC->>L1: COMMIT marker
    TC->>L2: COMMIT marker
    TC->>GC: COMMIT marker
    TC-->>P: committed
```

1. **PID and epoch.** `initTransactions()` (or the first send, for a plain idempotent producer) obtains a PID. For a transactional producer the coordinator maps `transactional.id` → PID and bumps the **epoch**; any producer with the same PID and an older epoch gets `ProducerFencedException` on its next request. Since KIP-360 the epoch is also bumped on certain fatal errors so the producer can recover without a new PID.
2. **Sequences.** Per partition, starting at 0 for each new PID/epoch. The broker's five-deep window matches `max.in.flight.requests.per.connection ≤ 5`; a retried batch within the window is deduplicated, outside it is `UnknownProducerId`/`OutOfOrderSequence`. Since Kafka 4.0 idempotent producers also obtain PIDs more cheaply and the broker expires idle PIDs after `producer.id.expiration.ms` (24 h).
3. **Partition registration.** The first `send()` to a partition in a transaction triggers `AddPartitionsToTxn` so the coordinator knows where to write markers. 3.6+ (KIP-890 part 1) lets the broker do this implicitly and verify the partition is really in a transaction, closing a hanging-transaction bug.
4. **Offsets in the transaction.** `sendOffsetsToTransaction(offsets, consumer.groupMetadata())` writes the offsets to `__consumer_offsets` as transactional records; the group metadata lets the coordinator fence a zombie consumer whose generation moved on.
5. **Commit.** Two-phase: coordinator logs PREPARE_COMMIT, writes markers to all partitions, logs COMPLETE_COMMIT. A crash mid-way is finished by the next coordinator. Abort is the same with ABORT markers; the data records stay in the log but are invisible to `read_committed`.
6. **Last stable offset.** The LSO of a partition is the first offset of its oldest open transaction. `read_committed` consumers fetch only below it, so a long-running or hung transaction (producer died without abort, until `transaction.timeout.ms`) stalls every reader of that partition.

Prediction answer: the second pod's `initTransactions()` bumps the epoch; the coordinator aborts the first pod's open transaction; the first pod's next `send()` or commit throws `ProducerFencedException`, which is fatal — close the producer and exit.

## Configuration that matters

| Property | Default | Choose | Why |
|---|---|---|---|
| `enable.idempotence` | true | true | Requires `acks=all`, `retries>0`, in-flight ≤ 5 |
| `transactional.id` | null | `<app>-<pod-ordinal>` or `<app>-<partition>` | Stable per instance for fencing; unique across live instances |
| `transaction.timeout.ms` | 60000 | ≥ longest batch, < broker max | Hung transactions are aborted after this |
| `transaction.max.timeout.ms` (broker) | 900000 | default | Upper bound on the above |
| `transactional.id.expiration.ms` (broker) | 604800000 | default | Idle ids forgotten after 7 days |
| `producer.id.expiration.ms` (broker) | 86400000 | default | Idle PIDs dropped |
| `isolation.level` (consumer) | read_uncommitted | read_committed | Hide aborted records |
| `max.in.flight.requests.per.connection` | 5 | 5 | Sequence window |
| Spring `spring.kafka.producer.transaction-id-prefix` | — | `tx-${app}-` | Enables `KafkaTransactionManager` and transactional `KafkaTemplate` |

## Code

A compiling model of the broker-side sequence check that makes idempotence work: per (PID, partition), accept the next sequence, acknowledge-but-drop a repeat, reject a gap.

```java
import java.util.*;

class SequenceWindow {
    enum Outcome { APPENDED, DUPLICATE, OUT_OF_ORDER }
    private static final int WINDOW = 5;
    private final Map<String, Deque<Integer>> lastSeqs = new HashMap<>();   // "pid:partition" -> last 5 sequences

    Outcome offer(long pid, int partition, int sequence) {
        Deque<Integer> seen = lastSeqs.computeIfAbsent(pid + ":" + partition, k -> new ArrayDeque<>());
        if (seen.contains(sequence)) return Outcome.DUPLICATE;             // retried batch: ack, do not append
        int expected = seen.isEmpty() ? 0 : seen.peekLast() + 1;
        if (sequence != expected) return Outcome.OUT_OF_ORDER;             // gap or stale: client must resend in order
        seen.addLast(sequence);
        if (seen.size() > WINDOW) seen.pollFirst();
        return Outcome.APPENDED;
    }
}
```

**Time** O(1) per batch (window of 5) · **Space** O(partitions × 5)

Spring Kafka transactional publish — one `KafkaTransactionManager`, one `@Transactional`, and `read_committed` on the consumers that care:

```java
// snippet — spring-kafka
@Bean
KafkaTransactionManager<String, String> kafkaTxManager(ProducerFactory<String, String> pf) {
    return new KafkaTransactionManager<>(pf);   // requires spring.kafka.producer.transaction-id-prefix
}

@Service
class EnrichmentService {
    private final KafkaTemplate<String, String> template;
    EnrichmentService(KafkaTemplate<String, String> template) { this.template = template; }

    @Transactional("kafkaTxManager")
    void enrich(ConsumerRecord<String, String> in) {
        template.send("ledger.enriched", in.key(), enrich(in.value()));
        template.send("ledger.audit", in.key(), audit(in.value()));
        // the listener container adds sendOffsetsToTransaction when its transaction manager is the Kafka one
    }
}
```

## Failure modes

> [!warning] Transaction pitfalls
> - **Shared `transactional.id` across replicas** — fencing storms; each instance needs its own stable id, and it must be the *same* id after a restart of that instance so zombies are fenced.
> - **Hung transaction stalls readers.** A producer that dies without abort holds the LSO until `transaction.timeout.ms`; every `read_committed` consumer on that partition waits.
> - **Mixing a JDBC transaction and a Kafka transaction with one `@Transactional`** — Spring can chain them (`ChainedKafkaTransactionManager` is deprecated; use nested `@Transactional` or an outbox) but it is not 2PC: a crash between the two commits still leaks.
> - **`read_uncommitted` downstream** silently consumes aborted writes.
> - **Small transactions** — the coordinator round trips dominate; commit every N records or every 100 ms.
> - **Catching `ProducerFencedException` and retrying** — it is fatal by design; the only correct response is to close the producer.

## How it shows up at work

You most likely do not run transactional producers today — your paths are Kafka → DB (ledger) and Kafka → HTTP (NSDL), where transactions do not help and the idempotent consumer does. The idempotent producer, though, is already on in every Boot 3 service because it is the client default, and it is what made "publish retries" on NSDL safe to turn up aggressively. If a Kafka → Kafka enrichment stage ever appears (for example a ledger-event normaliser feeding the inventory manager), that is the moment for `transaction-id-prefix` plus `read_committed`, and for Kafka Streams with `exactly_once_v2` if the stage is stateful.

## Interview questions

1. **What three fields make the idempotent producer work?** Producer id, epoch, per-partition sequence number.
2. **Why five in flight?** The broker keeps the last five sequences per partition, so up to five outstanding batches can be reordered or deduplicated correctly.
3. **What is `transactional.id` for?** Mapping a logical producer to a PID across restarts and fencing older instances via the epoch.
4. **What does a commit actually write?** Control records (markers) to every participating partition and to `__consumer_offsets`; data records were already written.
5. **What is the last stable offset?** The offset below which no transaction is open; the `read_committed` fetch ceiling.
6. **Does a transaction span a database?** No. Kafka transactions cover Kafka partitions and offsets only; use an outbox or an idempotent consumer for external effects.
7. **How does Kafka Streams get exactly-once?** `exactly_once_v2`: one transactional producer per Streams thread, offsets committed inside the transaction, state-store changelogs transactional too; 4.4's KIP-892 makes the state stores themselves transactional so a crash does not require a changelog restore.

## Related
### Prerequisites
- [[Kafka Producers]]
- [[Delivery Semantics & Exactly-Once in Kafka]]
### Builds on this
- [[Offsets & Commit Strategies]]
- [[Spring Kafka Essentials]]
- [[Kafka Streams Basics]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the two-phase commit with markers on a whiteboard
- [ ] I can name when NOT to use transactions (external effects, tiny batches)
- [ ] I can explain fencing with PID and epoch
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Does any of our topics have `read_committed` consumers that would stall on a hung transaction?
- [ ] What `transaction.max.timeout.ms` does our MSK cluster set?

Sources:
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-98+-+Exactly+Once+Delivery+and+Transactional+Messaging
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-360%3A+Improve+reliability+of+idempotent%2Ftransactional+producer
- https://cwiki.apache.org/confluence/display/KAFKA/KIP-890%3A+Transactions+Server-Side+Defense
- https://kafka.apache.org/blog/2026/10/22/apache-kafka-4.4.0-release-announcement/
