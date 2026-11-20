---
title: Spring Kafka Error Handling, Retries & DLT
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [DefaultErrorHandler, DeadLetterPublishingRecoverer, "@RetryableTopic", Dead letter topic, Poison message]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "When a listener throws, DefaultErrorHandler seeks back and retries in place with a BackOff (blocking the partition), then hands the record to a recoverer such as DeadLetterPublishingRecoverer; @RetryableTopic moves the retries to delayed retry topics so the partition keeps flowing — choosing between them, marking non-retryable exceptions and handling batch failures are the whole art."
related: ["[[Spring Kafka Essentials]]", "[[Offsets & Commit Strategies]]", "[[Messaging Reliability Patterns]]", "[[Visibility Timeout, DLQ & Redrive]]", "[[Rebalancing Protocols]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Spring Kafka Error Handling, Retries & DLT

> [!abstract] In one sentence
> A thrown exception in a `@KafkaListener` goes to the container's `CommonErrorHandler`: `DefaultErrorHandler` retries the record in place according to a `BackOff` and then calls a recoverer (log it, or `DeadLetterPublishingRecoverer` to `<topic>.DLT`), while `@RetryableTopic` turns retries into hops across `<topic>-retry-N` topics with real delays and a `@DltHandler` — in-place retries hold the partition, topic retries reorder it, and a poison message is any record for which neither helps.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your handler calls a downstream HTTP API that is down for 10 minutes. With the default `DefaultErrorHandler` (no configuration), how many times is each record attempted, how long does the partition stall per record, and what happens to the record afterwards?

## Definition

- **`CommonErrorHandler`**: the container-level strategy; `DefaultErrorHandler` (2.8+) replaces the older `SeekToCurrentErrorHandler`/`RecoveringBatchErrorHandler`. It takes a `BackOff` (`FixedBackOff`, `ExponentialBackOff`, `ExponentialBackOffWithMaxRetries`) and a `ConsumerRecordRecoverer`. Default: `FixedBackOff(0L, 9L)` — 10 attempts, no delay, then **log and skip**.
- **`DeadLetterPublishingRecoverer`**: a recoverer that publishes the failed record to a dead-letter topic (default `<original>.DLT`, same partition number) with `kafka_dlt-*` headers carrying the exception class, message, stack trace, original topic/partition/offset/timestamp.
- **`@RetryableTopic`** (non-blocking retries, 2.7+): the framework creates `<topic>-retry-0 … -retry-N` and `<topic>-dlt` topics, each with its own listener; a failure republishes the record to the next retry topic with a due-time header, and the retry listener pauses the partition until that time; `@DltHandler` receives what is left.
- **Non-retryable exceptions**: a list on the handler (`addNotRetryableExceptions`) or the annotation (`exclude`) for which the recoverer runs immediately. Defaults already include `DeserializationException`, `MessageConversionException`, `ConversionException`, `MethodArgumentResolutionException`, `NoSuchMethodException`, `ClassCastException`.
- **Poison message**: a record that fails deterministically (bad payload, schema mismatch, violated invariant). Retrying it is pure cost; the correct handling is to dead-letter it on the first failure.

## Problem solved

Kafka itself has no retry, no per-message acknowledgement and no DLQ ([[Queues for Kafka (Share Groups)]] changes that in 4.x); a consumer group just has a committed offset per partition. So "one bad record" means either the partition stalls forever (seek back and retry) or you skip it (commit past it) and lose it. Spring Kafka's error handling gives you the three honest options — retry in place for short outages, retry out of band for long ones, dead-letter for poison — and makes the choice explicit per exception type.

## How it works

```mermaid
flowchart TD
    rec["listener throws"] --> nr{"non-retryable<br/>exception?"}
    nr -->|"yes"| rv["recoverer<br/>(log or publish to DLT)"]
    nr -->|"no"| bo{"BackOff attempts<br/>left?"}
    bo -->|"yes"| seek["seek partition to<br/>failed offset, sleep backoff"]
    seek --> poll["next poll redelivers<br/>same record"]
    poll --> rec
    bo -->|"no"| rv
    rv -->|"recovered"| commit["commit offset, continue"]
    rv -->|"recoverer throws"| seek2["seek back, retry recovery<br/>(resetStateOnRecoveryFailure)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Kafka Error Handling, Retries & DLT — How it works.excalidraw]]
> [[Spring Kafka Error Handling, Retries & DLT — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Blocking retries (`DefaultErrorHandler`).** On exception the handler commits the offsets of the records that succeeded before the failing one, *seeks* the partition back to the failed offset, sleeps for the back-off interval, and lets the next `poll()` redeliver. Nothing else on that partition moves; other partitions on the same thread do (the container pauses only the failed partition's progress by seeking). Retry state is keyed by topic-partition-offset, so a rebalance in the middle resets the attempt count. When attempts are exhausted the recoverer runs; if it succeeds the offset is committed, if it throws the record is retried from scratch (unless `setResetStateOnRecoveryFailure(false)`).
2. **Non-blocking retries (`@RetryableTopic`).** The listener on the main topic fails → the record (with headers: attempt number, original topic/offset, due timestamp, exception) is published to `<topic>-retry-0`. A framework listener on that topic reads it, sees the due time is in the future, pauses that partition and resumes when due, then invokes your method again. Exhausted → `<topic>-dlt` → `@DltHandler`. The main partition is committed immediately after the republish, so other records flow. Cost: ordering is gone for retried records, and you now own N extra topics per listener (`topicSuffixingStrategy = SUFFIX_WITH_INDEX_VALUE` vs delay values, `sameIntervalTopicReuseStrategy = SINGLE_TOPIC` to reuse one topic for equal delays).
3. **Dead-letter publishing.** `DeadLetterPublishingRecoverer(kafkaTemplate)` sends to `<topic>.DLT`, same partition as the source (so the DLT needs at least as many partitions, or supply a `BiFunction<ConsumerRecord, Exception, TopicPartition>` resolver that returns partition `-1` to let Kafka choose). If the DLT is unreachable the recoverer throws and the record is retried, which is right: dropping money because the DLT was down is not acceptable.
4. **Deserialisation failures.** They happen inside `poll()`, before any listener; the container cannot skip the record and will spin. `ErrorHandlingDeserializer` wraps the real deserializer, catches the exception and delivers a record whose value is null plus a `DeserializationException` header; `DefaultErrorHandler` treats it as non-retryable and the recoverer publishes the raw bytes to the DLT.
5. **Batch listeners.** A thrown exception from a batch listener retries the *whole batch* (the handler seeks all partitions back). Throw `BatchListenerFailedException(message, index)` instead: records before `index` are committed and only `index` onwards are retried — and after retries, only the failing record is recovered. Without the index, retries are capped by the BackOff but `max.poll.interval.ms` still applies to the sleep.
6. **Retry listeners and metrics.** `setRetryListeners((record, ex, attempt) -> …)` on the handler, and `@RetryableTopic`'s retry topics are visible as separate consumer lag, which is how you alert on "retries are piling up".

Prediction answer: default = 10 attempts with zero delay, so each record fails ten times in a few hundred milliseconds, is logged at ERROR and skipped (offset committed). After the outage the partition has moved on and every record from those ten minutes is gone unless you configured a `DeadLetterPublishingRecoverer`. That default is the single most important thing to change.

## Configuration that matters

| Setting | Where | Default | Choose | Why |
|---|---|---|---|---|
| `BackOff` | `DefaultErrorHandler` | `FixedBackOff(0, 9)` | `ExponentialBackOffWithMaxRetries(5)`, 1 s → 30 s | Zero-delay retries are useless against outages |
| Recoverer | `DefaultErrorHandler` | log and skip | `DeadLetterPublishingRecoverer` | Never silently drop |
| `addNotRetryableExceptions` | handler | deserialisation/conversion | + your validation/`IllegalArgumentException` | Poison → DLT on first failure |
| `setAckAfterHandle` | handler | true | true | Commit after recovery |
| `setResetStateOnRecoveryFailure` | handler | true | true | Retry recovery from scratch |
| `setSeekAfterError` | handler | true | false for very short backoffs | In-memory retry without re-poll (2.9+) |
| `@RetryableTopic(attempts)` | annotation | 3 | 4–6 | Includes the first attempt |
| `backoff = @Backoff(delay, multiplier, maxDelay)` | annotation | 1000 ms | `delay=2000, multiplier=2, maxDelay=60000` | Real delays without blocking |
| `dltTopicSuffix` / `retryTopicSuffix` | annotation | `-dlt` / `-retry` | defaults | Naming |
| `topicSuffixingStrategy` | annotation | `SUFFIX_WITH_DELAY_VALUE` | `SUFFIX_WITH_INDEX_VALUE` | Stable names when delays change |
| `sameIntervalTopicReuseStrategy` | annotation | `MULTIPLE_TOPICS` | `SINGLE_TOPIC` | Fewer topics for fixed delays |
| `autoCreateTopics` | annotation | true | false in prod | Topics are infrastructure |
| `spring.kafka.consumer.value-deserializer` | property | — | `ErrorHandlingDeserializer` with `spring.deserializer.value.delegate.class` | Poison bytes do not spin the container |
| `max.poll.interval.ms` | consumer | 300000 | > total blocking back-off per record | Blocking retries count against it |

## Code

Blocking retries with exponential back-off and a DLT, plus non-retryable classification:

```java
// snippet
@Bean
CommonErrorHandler errorHandler(KafkaOperations<Object, Object> template) {
    var recoverer = new DeadLetterPublishingRecoverer(template,
            (rec, ex) -> new TopicPartition(rec.topic() + ".DLT", -1));   // let Kafka pick the partition
    var backOff = new ExponentialBackOffWithMaxRetries(5);                 // 6 attempts in total
    backOff.setInitialInterval(1_000L);
    backOff.setMultiplier(2.0);
    backOff.setMaxInterval(30_000L);                                       // 1+2+4+8+16 = 31 s of blocking, max
    var handler = new DefaultErrorHandler(recoverer, backOff);
    handler.addNotRetryableExceptions(IllegalArgumentException.class, ValidationException.class);
    handler.setRetryListeners((rec, ex, attempt) ->
            log.warn("retry {} for {}-{}@{}: {}", attempt, rec.topic(), rec.partition(), rec.offset(), ex.getMessage()));
    return handler;
}

// Boot wires ErrorHandlingDeserializer from properties:
// spring.kafka.consumer.value-deserializer=org.springframework.kafka.support.serializer.ErrorHandlingDeserializer
// spring.kafka.consumer.properties.spring.deserializer.value.delegate.class=org.springframework.kafka.support.serializer.JsonDeserializer
```

Non-blocking retries with `@RetryableTopic`:

```java
// snippet
@Component
class NsdlCallbackListener {
    @RetryableTopic(attempts = "5",
            backoff = @Backoff(delay = 2_000, multiplier = 2.0, maxDelay = 60_000),
            topicSuffixingStrategy = TopicSuffixingStrategy.SUFFIX_WITH_INDEX_VALUE,
            exclude = {IllegalArgumentException.class, JsonProcessingException.class},   // straight to DLT
            autoCreateTopics = "false",
            kafkaTemplate = "kafkaTemplate")
    @KafkaListener(topics = "nsdl-callbacks", groupId = "nsdl-callback-worker")
    void onCallback(ConsumerRecord<String, NsdlCallback> rec,
                    @Header(name = KafkaHeaders.DELIVERY_ATTEMPT, required = false) Integer attempt) {
        nsdlClient.ack(rec.value());                       // throws on 5xx/timeout -> next retry topic
    }

    @DltHandler
    void onDlt(ConsumerRecord<String, NsdlCallback> rec,
               @Header(KafkaHeaders.EXCEPTION_FQCN) String exception,
               @Header(KafkaHeaders.ORIGINAL_OFFSET) long originalOffset) {
        alerts.page("nsdl-callbacks DLT", rec.key(), exception, originalOffset);   // a human looks
    }
}
```

Batch failure with an index, so the processed prefix is committed:

```java
// snippet
@KafkaListener(topics = "txn-bulk", containerFactory = "batchFactory")
void onBatch(List<ConsumerRecord<String, Txn>> batch) {
    for (int i = 0; i < batch.size(); i++) {
        try { ledger.apply(batch.get(i).value()); }
        catch (Exception e) { throw new BatchListenerFailedException("txn failed", e, i); }   // retry from i only
    }
}
```

The back-off arithmetic you will be asked to do on a whiteboard — how long a partition blocks for one record, and whether that fits inside `max.poll.interval.ms`. Compiles and runs standalone:

```java
import java.util.*;

/** Mirrors ExponentialBackOffWithMaxRetries: intervals grow by multiplier, capped at maxInterval, maxRetries retries. */
class BackOffBudget {
    static List<Long> intervals(long initialMs, double multiplier, long maxIntervalMs, int maxRetries) {
        List<Long> out = new ArrayList<>();
        double next = initialMs;
        for (int i = 0; i < maxRetries; i++) {
            out.add((long) Math.min(next, maxIntervalMs));
            next = next * multiplier;
        }
        return out;
    }

    /** Total blocking time for one record = sum of the sleeps; must be < max.poll.interval.ms with headroom. */
    static long totalBlockingMs(List<Long> intervals, long perAttemptMs) {
        long total = 0;
        for (long i : intervals) total += i + perAttemptMs;
        return total + perAttemptMs;                      // + the first attempt
    }

    static boolean fitsPollInterval(long totalBlockingMs, long maxPollIntervalMs) {
        return totalBlockingMs * 1.2 < maxPollIntervalMs;  // 20 % headroom for GC and the commit
    }

    static void main(String[] args) {
        var ivs = intervals(1_000, 2.0, 30_000, 5);        // [1000, 2000, 4000, 8000, 16000]
        long total = totalBlockingMs(ivs, 3_000);           // each attempt = a 3 s HTTP timeout
        System.out.println(ivs + " total=" + total + "ms fits=" + fitsPollInterval(total, 300_000));
    }
}
```

**Time** O(maxRetries) · **Space** O(maxRetries)

## Failure modes

> [!warning] Error-handling pitfalls
> - **The default handler drops records.** `FixedBackOff(0, 9)` + log-and-skip means an outage silently loses every record that arrived during it. Configure a recoverer before anything else.
> - **Blocking retries longer than `max.poll.interval.ms`** cause the heartbeat thread to leave the group mid-retry → rebalance → the record is redelivered to another pod which starts the same retry ladder ([[Rebalancing Protocols]]).
> - **DLT with fewer partitions than the source** fails the publish (`DeadLetterPublishingRecoverer` uses the same partition number by default); use the resolver returning `-1`.
> - **Retrying poison messages.** Validation and deserialisation errors are deterministic; every retry is wasted and blocks the partition. Classify them as non-retryable.
> - **`@RetryableTopic` and ordering.** A retried record is processed after records that arrived later; never use it for per-key state machines unless the handler tolerates reordering.
> - **Retry topics created with 1 partition by `autoCreateTopics`** become a bottleneck; create them in infrastructure with the source topic's partition count.
> - **DLT nobody reads.** A DLT without an alert and a replay tool is a slower way of losing data; add lag/size monitoring ([[Kafka Operations — Lag, Hot Partitions & Monitoring]]) and a documented redrive procedure, as you would for an SQS DLQ ([[Visibility Timeout, DLQ & Redrive]]).

## How it shows up at work

The "missed-message prevention on NSDL services" work is this note from the producer and consumer sides together: publish retries with an idempotent producer so retries never duplicate, and a consumer whose error handler never skips — exponential blocking retries for transient NSDL/network failures, non-retryable classification for malformed callbacks, a DLT with a Datadog monitor on its message count, and a redrive script. The interview follow-up is "why not `@RetryableTopic` for the NSDL path?" — the honest answer is that per-key ordering of callback states matters, so you took blocking retries sized well inside `max.poll.interval.ms`, and that the long-tail retries (minutes to hours) live on SQS + Lambda with its visibility timeout and DLQ instead ([[SQS and AWS Lambda]]).

## Interview questions

1. **What happens by default when a Spring Kafka listener throws?** `DefaultErrorHandler` with `FixedBackOff(0, 9)`: 10 immediate attempts, then log and skip.
2. **Blocking vs non-blocking retries?** `DefaultErrorHandler` seeks and retries in place, holding the partition; `@RetryableTopic` republishes to delayed retry topics and commits the main topic, trading ordering for throughput.
3. **What does `DeadLetterPublishingRecoverer` write?** The record to `<topic>.DLT` (same partition by default) with `kafka_dlt-*` headers: exception class/message/stack trace, original topic, partition, offset, timestamp.
4. **How do you stop retrying poison messages?** `addNotRetryableExceptions` / `exclude`; deserialisation errors are non-retryable already if you use `ErrorHandlingDeserializer`.
5. **Why does a deserialisation error spin the container?** It is thrown inside `poll()`, before the listener, so no offset can be committed past it; `ErrorHandlingDeserializer` converts it into a deliverable record with a header.
6. **How do batch listeners retry?** Whole batch by default; `BatchListenerFailedException(msg, index)` commits the prefix and retries from the index.
7. **How does `@RetryableTopic` implement a delay?** The retry-topic listener reads the due-time header, pauses the partition until then, resumes and invokes your method.
8. **What should a DLT come with?** An alert on its size/lag, the headers to diagnose, and a replay procedure that re-publishes to the source with idempotent consumers.

## Related
### Prerequisites
- [[Spring Kafka Essentials]]
- [[Offsets & Commit Strategies]]
### Builds on this
- [[Messaging Reliability Patterns]]
- [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
- [[Visibility Timeout, DLQ & Redrive]]
- [[Queues for Kafka (Share Groups)]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the seek-retry-recover loop and the retry-topic hop on a whiteboard
- [ ] I can name when NOT to use `@RetryableTopic` (ordering)
- [ ] I can compute a back-off budget against `max.poll.interval.ms`
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which NSDL consumers still run the default error handler, and what back-off and DLT did the fixed ones get?
- [ ] Is there a redrive tool for our DLTs, or is it a manual `kafka-console-producer` job?

Sources:
- https://docs.spring.io/spring-kafka/reference/kafka/annotation-error-handling.html
- https://docs.spring.io/spring-kafka/reference/retrytopic.html
- https://docs.spring.io/spring-kafka/reference/kafka/serdes.html#error-handling-deserializer
