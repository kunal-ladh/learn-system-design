---
title: Spring Kafka Essentials
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [KafkaTemplate, "@KafkaListener", ConcurrentKafkaListenerContainerFactory, AckMode, KafkaTransactionManager]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "Spring Kafka wraps the producer in KafkaTemplate and the consumer poll loop in a listener container; the things that decide correctness in production are the AckMode, the concurrency-to-partition ratio, batch vs record listeners, and whether you let Boot auto-create topics — everything else is a property."
related: ["[[Kafka Producers]]", "[[Kafka Consumers & Consumer Groups]]", "[[Offsets & Commit Strategies]]", "[[Spring Kafka Error Handling, Retries & DLT]]", "[[Kafka Transactions & Idempotent Producer]]", "[[Rebalancing Protocols]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Spring Kafka Essentials

> [!abstract] In one sentence
> `KafkaTemplate` is a thin, thread-safe facade over one `KafkaProducer`; `@KafkaListener` creates a `ConcurrentMessageListenerContainer` whose `concurrency` threads each own a `KafkaConsumer`, poll, and hand records to your method — and the container's `AckMode` decides when offsets are committed, which is the single property that decides whether a crash loses or duplicates messages.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A `@KafkaListener` with `concurrency = 6` on a topic with 3 partitions, default `AckMode`. How many threads do useful work, and if the handler throws on record 7 of a 10-record poll, which records are committed?

## Definition

Spring Kafka (`spring-kafka`, 3.x with Boot 3, 4.0 with Boot 4) provides: `ProducerFactory` → `KafkaTemplate<K,V>` for sending; `ConsumerFactory` → `MessageListenerContainer` (created by `ConcurrentKafkaListenerContainerFactory`) for consuming; `@KafkaListener` to bind a method to a container; `KafkaAdmin` to create `NewTopic` beans at startup; and `KafkaTransactionManager` to put the producer inside Spring's transaction abstraction. Boot auto-configures all of these from `spring.kafka.*` properties.

## Problem solved

The raw clients ([[Kafka Producers]], [[Kafka Consumers & Consumer Groups]]) force you to write the poll loop, the commit discipline, the thread model and the error handling yourself, and they make it easy to get `max.poll.interval.ms` or commit ordering wrong. Spring Kafka owns the loop and the commit, gives you a declarative place for concurrency and acknowledgement, plugs into Spring's transactions, observability (Micrometer) and lifecycle (graceful shutdown stops containers before the context closes), and exposes the error-handling chain described in [[Spring Kafka Error Handling, Retries & DLT]].

## How it works

```mermaid
flowchart TD
    kl["@KafkaListener method"] --> f["ConcurrentKafkaListenerContainerFactory"]
    f --> c["ConcurrentMessageListenerContainer"]
    c --> t1["KafkaMessageListenerContainer #1<br/>(thread, KafkaConsumer)"]
    c --> t2["KafkaMessageListenerContainer #2<br/>(thread, KafkaConsumer)"]
    t1 --> p1["poll()"]
    p1 --> inv["invoke listener per record<br/>or per batch"]
    inv -->|"ok"| ack["AckMode decides commit"]
    inv -->|"throws"| eh["CommonErrorHandler<br/>(DefaultErrorHandler)"]
    eh -->|"retry / recover"| ack
    ack --> p1
    svc["service code"] -->|"send()"| kt["KafkaTemplate"]
    kt --> pf["ProducerFactory<br/>(one KafkaProducer, cached)"]
    pf -->|"CompletableFuture<SendResult>"| svc
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Kafka Essentials — How it works.excalidraw]]
> [[Spring Kafka Essentials — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Producer side.** `DefaultKafkaProducerFactory` creates one `KafkaProducer` lazily and shares it (producers are thread-safe). `KafkaTemplate.send(topic, key, value)` returns `CompletableFuture<SendResult<K,V>>` (3.0+; `ListenableFuture` before). A `ProducerListener` (default `LoggingProducerListener`) gets `onSuccess`/`onError` for every send — the hook for metrics. With `transaction-id-prefix` set, the factory becomes transactional and the template refuses non-transactional sends unless `allowNonTransactional=true`.
2. **Consumer side.** `concurrency = n` creates *n* `KafkaMessageListenerContainer`s, each with its own consumer thread and `KafkaConsumer`; the group coordinator spreads partitions across them, so `n` above the partition count idles threads. Each container runs `poll()`, dispatches to the listener, then commits according to `AckMode`.
3. **Record vs batch listeners.** `@KafkaListener(batch = "true")` (or `factory.setBatchListener(true)`) hands the whole poll to a method taking `List<ConsumerRecord<K,V>>` or `List<V>` (+ `ConsumerRecords`). Record listeners take `ConsumerRecord<K,V>` (headers, partition, offset, timestamp) or the payload `V` with `@Header` arguments; prefer `ConsumerRecord` when you need the key or will nack.
4. **AckMode.** `RECORD` commits after each record; `BATCH` (default) after the poll's records are all processed; `TIME`/`COUNT`/`COUNT_TIME` commit on a timer/count threshold; `MANUAL` commits the `Acknowledgment.acknowledge()` calls in a batch at the end of the poll; `MANUAL_IMMEDIATE` commits at the moment of `acknowledge()`. `Acknowledgment.nack(Duration)` (manual modes) stops processing the remaining records and redelivers from the nacked offset after a pause.
5. **Threading rule.** Everything in the listener runs on the container thread; `max.poll.interval.ms` is counted from the start of the poll, so a slow handler plus a big poll is the [[Rebalancing Protocols]] incident. Offloading to an executor and acknowledging later needs `pause()`/`resume()` handling and is where `MANUAL_IMMEDIATE` plus the container's `pauseImmediate` option comes in.
6. **Observability.** `spring.kafka.template.observation-enabled=true` and `spring.kafka.listener.observation-enabled=true` emit Micrometer observations (spans in Datadog via OpenTelemetry) and propagate trace headers in record headers.
7. **Topics.** `KafkaAdmin` creates every `NewTopic` bean at startup when `spring.kafka.admin.auto-create=true` (the default). This is a different thing from the broker's `auto.create.topics.enable`, which creates a topic on first produce/subscribe with cluster defaults.

Prediction answer: 3 threads work, 3 idle. With `BATCH` the container stops at record 7; records 1–6 are not committed either (the commit happens after the batch), so the `DefaultErrorHandler` seeks back to record 7 and the next poll redelivers 7–10 — 1–6 were processed and will not be redelivered because the error handler commits the offsets before the failed record.

## Configuration that matters

| Property | Default | Choose | Why |
|---|---|---|---|
| `spring.kafka.listener.ack-mode` | BATCH | `MANUAL_IMMEDIATE` for money, `BATCH` for idempotent handlers | When offsets commit |
| `spring.kafka.listener.concurrency` | 1 | ≤ partitions / pods | Threads per pod |
| `spring.kafka.listener.type` | SINGLE | `BATCH` for bulk sync | Batch listener |
| `spring.kafka.consumer.max-poll-records` | 500 | 50–200 for slow handlers | Poll budget vs `max.poll.interval.ms` |
| `spring.kafka.consumer.enable-auto-commit` | false (Spring sets it) | leave false | Container commits |
| `spring.kafka.consumer.auto-offset-reset` | latest | `earliest` for new groups that must not skip | First start |
| `spring.kafka.consumer.isolation-level` | read_uncommitted | `read_committed` with transactional producers | Hide aborted records |
| `spring.kafka.producer.acks` | all (client ≥ 3.0 default) | `all` | Durability |
| `spring.kafka.producer.compression-type` | none | `zstd` | Your MSK setting; best ratio, cheap CPU |
| `spring.kafka.producer.properties.linger.ms` | 0 (5 in client 4.0+) | 5–20 | Batching |
| `spring.kafka.producer.properties.enable.idempotence` | true | true | No duplicates on retry |
| `spring.kafka.producer.transaction-id-prefix` | — | `<app>-tx-` only if you need transactions | Enables `KafkaTransactionManager` |
| `spring.kafka.admin.auto-create` | true | **false** in prod | Topics are infrastructure |
| `spring.kafka.listener.observation-enabled` | false | true | Datadog traces |
| `spring.kafka.consumer.properties.group.instance.id` | — | pod ordinal | Static membership |

## Code

Producer configuration and a template with a metrics `ProducerListener`:

```java
// snippet
@Configuration
class KafkaProducerConfig {
    @Bean
    ProducerFactory<String, LedgerEvent> producerFactory(KafkaProperties props) {
        Map<String, Object> cfg = props.buildProducerProperties(null);
        cfg.put(ProducerConfig.COMPRESSION_TYPE_CONFIG, "zstd");
        cfg.put(ProducerConfig.ENABLE_IDEMPOTENCE_CONFIG, true);
        cfg.put(ProducerConfig.ACKS_CONFIG, "all");
        cfg.put(ProducerConfig.LINGER_MS_CONFIG, 10);
        return new DefaultKafkaProducerFactory<>(cfg, new StringSerializer(), new JsonSerializer<>());
    }

    @Bean
    KafkaTemplate<String, LedgerEvent> kafkaTemplate(ProducerFactory<String, LedgerEvent> pf, MeterRegistry meters) {
        KafkaTemplate<String, LedgerEvent> t = new KafkaTemplate<>(pf);
        t.setProducerListener(new ProducerListener<>() {
            @Override public void onSuccess(ProducerRecord<String, LedgerEvent> r, RecordMetadata m) {
                meters.counter("kafka.send", "topic", r.topic(), "result", "ok").increment();
            }
            @Override public void onError(ProducerRecord<String, LedgerEvent> r, RecordMetadata m, Exception e) {
                meters.counter("kafka.send", "topic", r.topic(), "result", "error").increment();
            }
        });
        return t;
    }
}

// sending: never fire-and-forget money
CompletableFuture<SendResult<String, LedgerEvent>> f = kafkaTemplate.send("ledger-sync", accountId, event);
f.whenComplete((res, ex) -> { if (ex != null) log.error("send failed key={}", accountId, ex); });
```

Listener container factory with manual acks and a batch variant:

```java
// snippet
@Configuration
class KafkaConsumerConfig {
    @Bean
    ConcurrentKafkaListenerContainerFactory<String, LedgerEvent> manualAckFactory(
            ConsumerFactory<String, LedgerEvent> cf, CommonErrorHandler errorHandler) {
        var f = new ConcurrentKafkaListenerContainerFactory<String, LedgerEvent>();
        f.setConsumerFactory(cf);
        f.setConcurrency(3);                                          // == partitions / pods
        f.getContainerProperties().setAckMode(ContainerProperties.AckMode.MANUAL_IMMEDIATE);
        f.setCommonErrorHandler(errorHandler);
        return f;
    }

    @Bean
    ConcurrentKafkaListenerContainerFactory<String, LedgerEvent> batchFactory(ConsumerFactory<String, LedgerEvent> cf) {
        var f = new ConcurrentKafkaListenerContainerFactory<String, LedgerEvent>();
        f.setConsumerFactory(cf);
        f.setBatchListener(true);
        f.getContainerProperties().setAckMode(ContainerProperties.AckMode.BATCH);
        return f;
    }
}

@Component
class LedgerSyncListener {
    @KafkaListener(topics = "ledger-sync", groupId = "ledger-service", containerFactory = "manualAckFactory",
                   properties = {"max.poll.records=100", "max.poll.interval.ms=600000"})
    void onEvent(ConsumerRecord<String, LedgerEvent> rec, Acknowledgment ack) {
        ledger.apply(rec.key(), rec.value(), rec.offset());        // idempotent on (key, offset)
        ack.acknowledge();                                         // commit this offset now
    }

    @KafkaListener(topics = "txn-bulk", groupId = "ledger-bulk", containerFactory = "batchFactory", concurrency = "2")
    void onBatch(List<ConsumerRecord<String, LedgerEvent>> batch) {
        rateLimiter.acquire(batch.size());                         // bulk sync with rate limiting
        ledger.applyAll(batch);
    }
}
```

Transactions — the template and `@Transactional` share the `KafkaTransactionManager`; the consumer offsets are sent to the transaction so the "read-process-write" is atomic ([[Kafka Transactions & Idempotent Producer]]):

```java
// snippet
@Bean KafkaTransactionManager<String, LedgerEvent> kafkaTxManager(ProducerFactory<String, LedgerEvent> pf) {
    return new KafkaTransactionManager<>(pf);      // pf must have transaction-id-prefix set
}

@Transactional("kafkaTxManager")
public void process(ConsumerRecord<String, LedgerEvent> in) {
    kafkaTemplate.send("ledger-posted", in.key(), post(in.value()));
    // offsets are added to the transaction by the container when the factory is transactional
}
// one-off: kafkaTemplate.executeInTransaction(t -> { t.send(...); return null; });
```

A compiling model of the four `AckMode`s that matter, so you can predict what is committed after a failure at record *k* of a poll of *n*:

```java
import java.util.*;

class AckModeModel {
    enum AckMode { RECORD, BATCH, MANUAL, MANUAL_IMMEDIATE }

    /** Returns the committed offset (exclusive) after a poll of n records where record `failAt` throws (or -1 if none). */
    static long committedAfter(AckMode mode, long first, int n, int failAt, Set<Integer> acked) {
        long committed = first;
        for (int i = 0; i < n; i++) {
            if (i == failAt) {                                       // DefaultErrorHandler: commit the processed prefix, seek to i
                return mode == AckMode.MANUAL ? ackedPrefix(first, acked, i) : first + i;
            }
            switch (mode) {
                case RECORD -> committed = first + i + 1;             // commit per record
                case MANUAL_IMMEDIATE -> { if (acked.contains(i)) committed = first + i + 1; }
                case MANUAL, BATCH -> { /* nothing until the end of the poll */ }
            }
        }
        if (mode == AckMode.BATCH) return first + n;
        if (mode == AckMode.MANUAL) return ackedPrefix(first, acked, n);
        return committed;
    }

    /** MANUAL commits only the contiguous acknowledged prefix of the poll. */
    private static long ackedPrefix(long first, Set<Integer> acked, int limit) {
        int i = 0;
        while (i < limit && acked.contains(i)) i++;
        return first + i;
    }
}
```

**Time** O(n) · **Space** O(1)

## Failure modes

> [!warning] Spring Kafka pitfalls
> - **`concurrency` > partitions** idles threads; `concurrency × pods` > partitions idles pods. Size from the topic, not from CPU count.
> - **`NewTopic` beans in services** with `spring.kafka.admin.auto-create=true` create topics with whatever partitions/replication the bean says, on whichever cluster the service points at — including production from a misconfigured local run. Topic creation belongs in infrastructure code; remove the beans (you did).
> - **Default `BATCH` ack with a non-idempotent handler**: a crash mid-batch redelivers the processed prefix. Either make the handler idempotent or use `MANUAL_IMMEDIATE`.
> - **Blocking I/O in the listener with `max.poll.records=500`** overruns `max.poll.interval.ms` → the rebalance storm in [[Rebalancing Protocols]].
> - **`KafkaTemplate.send()` without inspecting the future** — the send can fail after the method returns (broker down, `delivery.timeout.ms`). Log or alert in `whenComplete`, or set a `ProducerListener`.
> - **JSON deserialisation failure** throws inside `poll()`, before the listener, and the container loops on it forever unless you use `ErrorHandlingDeserializer` ([[Spring Kafka Error Handling, Retries & DLT]]).
> - **`@Transactional` without `transaction-id-prefix`** silently runs without a Kafka transaction; the manager needs a transactional producer factory.

## How it shows up at work

Three of your production changes live in this note: removing the unsafe auto topic-creation beans (the `NewTopic` + `KafkaAdmin` trap above), the ZSTD compression switch across the API and worker modules (`spring.kafka.producer.compression-type=zstd`, with `compression.type=producer` on the MSK topics so the broker stores the batches as sent), and the bulk transaction sync with rate limiting on the ledger service, which is the batch-listener shape: `max.poll.records` bounds the batch, the rate limiter sits in front of `applyAll`, and `max.poll.interval.ms` is sized for the slowest batch. The Kafka publish retries on the NSDL services are the `ProducerListener` + future-inspection story plus `enable.idempotence=true` so retries never duplicate ([[Kafka Producers]]).

## Interview questions

1. **What does `KafkaTemplate` add over `KafkaProducer`?** A shared, lazily created producer, `CompletableFuture` results, a `ProducerListener`, Spring transaction integration and Micrometer observations.
2. **What does `concurrency` on `@KafkaListener` create?** That many container threads, each with its own `KafkaConsumer`; partitions are spread across them by the group coordinator.
3. **List the `AckMode`s and the default.** RECORD, BATCH (default), TIME, COUNT, COUNT_TIME, MANUAL, MANUAL_IMMEDIATE.
4. **MANUAL vs MANUAL_IMMEDIATE?** Both need `acknowledge()`; MANUAL queues the commits until the poll's records are processed, MANUAL_IMMEDIATE commits right away.
5. **When would you take `ConsumerRecord` instead of the payload?** When you need the key, offset, partition, timestamp or headers, or you will `nack` with the offset.
6. **How do batch listeners change error handling?** The whole batch is the unit; `DefaultErrorHandler` retries the batch, or with `BatchListenerFailedException` it can skip to the failing index.
7. **How do you enable a Kafka transaction in Spring?** `transaction-id-prefix` on the producer factory, a `KafkaTransactionManager`, `@Transactional` or `executeInTransaction`, and `read_committed` consumers.
8. **Why is `spring.kafka.admin.auto-create=true` risky?** Services create topics on whatever cluster they point to, with ad-hoc partition counts; topics are infrastructure.
9. **Where do you set ZSTD?** Producer `compression.type=zstd`; keep the topic at `producer` so brokers do not recompress.

## Related
### Prerequisites
- [[Kafka Producers]]
- [[Kafka Consumers & Consumer Groups]]
- [[Offsets & Commit Strategies]]
### Builds on this
- [[Spring Kafka Error Handling, Retries & DLT]]
- [[Kafka Transactions & Idempotent Producer]]
- [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
- [[Schema Registry & Serialization]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the container → thread → consumer → listener chain on a whiteboard
- [ ] I can name when NOT to use `BATCH` ack mode
- [ ] I can predict what is committed after a failure under each AckMode
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which services still run with `spring.kafka.admin.auto-create=true`, and is the broker's `auto.create.topics.enable` off on MSK?
- [ ] Is observation enabled on templates and listeners so Datadog traces cross the Kafka hop?

Sources:
- https://docs.spring.io/spring-kafka/reference/kafka/receiving-messages/message-listener-container.html
- https://docs.spring.io/spring-kafka/reference/kafka/sending-messages.html
- https://docs.spring.io/spring-kafka/reference/kafka/transactions.html
