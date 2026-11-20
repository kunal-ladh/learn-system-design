---
title: SQS with Spring Cloud AWS
type: concept
category: SQS
tags: [concept, sqs]
aliases: [Spring Cloud AWS SQS, "@SqsListener", SqsTemplate, awspring]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "Spring Cloud AWS 3.x (io.awspring.cloud) wraps the SDK v2 SqsAsyncClient in SqsTemplate for sending and @SqsListener containers for receiving, with acknowledgement modes ON_SUCCESS / MANUAL / ALWAYS deciding when DeleteMessage happens, a Visibility handle for lease extension, FIFO headers for group and dedup ids, batch listeners, and LocalStack for tests — the same shape as Spring Kafka's listener containers, with the queue's lease replacing the consumer's offset."
related: ["[[SQS Fundamentals]]", "[[Visibility Timeout, DLQ & Redrive]]", "[[SQS Standard vs FIFO]]", "[[Spring Kafka Essentials]]", "[[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]", "[[Spring Boot Testing]]"]
created: 2026-11-04
updated: 2026-11-04
---

# SQS with Spring Cloud AWS

> [!abstract] In one sentence
> `spring-cloud-aws-starter-sqs` gives you a `SqsTemplate` (send, send batch, receive) and `@SqsListener` methods run by a `MessageListenerContainer` that long-polls with `SqsAsyncClient`, hands each message to your method, and then deletes it according to the acknowledgement mode — so the only decisions left are *when to delete*, *how many to process at once*, and *how long the lease should be*.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your `@SqsListener` method throws halfway through. With the default acknowledgement mode, is the message deleted? And if you switched the mode to `ALWAYS` to "stop the retry storm", what did you just turn your at-least-once queue into?

## Definition

Spring Cloud AWS is the `io.awspring.cloud` project (community-maintained since the Spring team handed it over in 2021). Version 3.x targets Spring Boot 3 and the AWS SDK v2; 4.x targets Spring Boot 4. The SQS module has three layers:

| Layer | Class | Role |
|---|---|---|
| Client | `SqsAsyncClient` (AWS SDK v2) | Auto-configured from `spring.cloud.aws.*` region and credentials; customise with a `SqsAsyncClientCustomizer` or your own bean |
| Sending | `SqsTemplate` | `send`, `sendMany`, `receive`, `receiveMany`; Jackson conversion; FIFO headers |
| Receiving | `@SqsListener` → `SqsMessageListenerContainer` via `SqsMessageListenerContainerFactory` | Polls, converts, invokes, acknowledges (deletes); options in `SqsContainerOptions` |

Dependencies: import the `spring-cloud-aws-dependencies` BOM and add `io.awspring.cloud:spring-cloud-aws-starter-sqs`.

## Problem solved

The raw SDK loop — `receiveMessage`, iterate, handle, `deleteMessage`, repeat, with threads, backoff, visibility extension, JSON conversion and graceful shutdown — is the same hundred lines in every service, and the version each team writes differs in exactly the places that matter (does it delete before or after the handler? does it stop polling on shutdown?). The listener container makes those decisions explicit options, the way `@KafkaListener` does in [[Spring Kafka Essentials]], and gives the handler method the same Spring Messaging conveniences (`@Header`, `Message<T>`, payload conversion) in both.

## How it works

```mermaid
sequenceDiagram
    participant C as Container (poller)
    participant S as SQS
    participant L as "@SqsListener method"
    participant A as Acknowledgement processor
    C->>S: ReceiveMessage (long poll, ≤10, waitTime 20 s)
    S-->>C: messages + receipt handles
    C->>L: invoke with converted payload (semaphore: maxConcurrentMessages)
    alt ON_SUCCESS and no exception
        L-->>A: ack
        A->>S: DeleteMessageBatch (interval / threshold)
    else exception
        L-->>C: ListenerExecutionFailedException → ErrorHandler
        Note over S: message reappears after the visibility timeout
    end
    C->>S: next ReceiveMessage
```

1. **Polling.** Each container runs a poller that calls `ReceiveMessage` with `maxMessagesPerPoll` (≤ 10) and `pollTimeout` (long polling, max 20 s) and keeps up to `maxConcurrentMessages` (default 10) in flight; `backPressureMode` decides whether it polls for 10 at once or only for the free slots. One container per `@SqsListener`; one method can listen on several queues.
2. **Conversion.** The body is converted to the method's parameter type with Jackson (`SqsMessagingMessageConverter`); SQS attributes become Spring Messaging headers (`SqsHeaders.*`), so `@Header("Sqs_ApproximateReceiveCount")`-style access works through the `SqsHeaders.MessageSystemAttributes` constants.
3. **Acknowledgement = delete.** `AcknowledgementMode.ON_SUCCESS` (default) deletes after the method returns normally; `ALWAYS` deletes even on exception; `MANUAL` deletes only when you call `Acknowledgement.acknowledge()` (or `acknowledgeAsync()`), the SQS counterpart of Spring Kafka's `MANUAL_IMMEDIATE`. Deletes are batched by `acknowledgementInterval` and `acknowledgementThreshold` for standard queues and sent immediately, in order, for FIFO.
4. **Visibility.** Inject `Visibility` and call `changeTo(seconds)` from a long-running handler, or set `messageVisibility` on the container to override the queue default for this consumer.
5. **FIFO.** The container detects a `.fifo` queue and processes messages of one group sequentially while groups run in parallel, mirroring the broker-side lock from [[SQS Standard vs FIFO]]. On the send side `SqsTemplate` reads `MessageGroupId` and `MessageDeduplicationId` from headers and generates UUIDs for both when you leave them out — which silently destroys your ordering key, so always set the group header.
6. **Batch mode.** `listenerMode(ListenerMode.BATCH)` delivers `List<Message<T>>` (up to `maxMessagesPerPoll`) with `BatchAcknowledgement` and `BatchVisibility`; useful for bulk inserts and for the "partial failure" pattern where you acknowledge only the messages that succeeded.
7. **Errors.** An exception becomes a `ListenerExecutionFailedException` passed to the container's `ErrorHandler`; nothing is deleted in `ON_SUCCESS`, so the message returns after the lease and the queue's redrive policy counts it ([[Visibility Timeout, DLQ & Redrive]]). There is no built-in retry topic machinery: retries are the queue's lease, backoff is `Visibility.changeTo`, the DLQ is the queue's.
8. **Shutdown.** On context close the container stops polling and waits for in-flight handlers up to the configured shutdown timeout, then stops; tune it to your Kubernetes `terminationGracePeriodSeconds` the same way as for Kafka ([[Graceful Shutdown & Kubernetes Probes]]).

Prediction answer: the message is *not* deleted; it comes back after the visibility timeout. `ALWAYS` deletes before you know the outcome — at-most-once.

## Configuration that matters

| Option (`SqsContainerOptions` / `@SqsListener`) | Default | Choose | Why |
|---|---|---|---|
| `acknowledgementMode` | `ON_SUCCESS` | `MANUAL` when the ack must follow a DB commit | Deleting is the only ack SQS has |
| `maxConcurrentMessages` | 10 | ≈ threads you can afford per pod | Each in-flight message holds a lease |
| `maxMessagesPerPoll` | 10 | 10 (API maximum) | Fewer polls per message |
| `pollTimeout` | 10 s | 20 s | Long polling, fewer empty receives |
| `messageVisibility` | queue default | p99 handler time × 1.5 | Override per consumer |
| `listenerMode` | `SINGLE_MESSAGE` | `BATCH` for bulk writes | One DB round trip per batch |
| `acknowledgementInterval` / `acknowledgementThreshold` | 1 s / 10 | keep; set interval 0 and threshold 0 for immediate | Batched deletes save API calls |
| `queueNotFoundStrategy` | `CREATE` | `FAIL` outside local dev | Services must not create queues |
| `backPressureMode` | `AUTO` | `ALWAYS_POLL_MAX_MESSAGES` for high volume | Fuller polls |
| `spring.cloud.aws.sqs.endpoint` | — | LocalStack URL in tests | Point the client elsewhere |
| `spring.cloud.aws.region.static` / credentials | from the default chain | leave on the chain on EKS (IRSA) | No static keys in Kubernetes |

Listener-level overrides on the annotation take strings (`maxConcurrentMessages = "5"`) so they can be property placeholders.

## Code

Sending, including a FIFO send with the two headers that matter:

```java
// snippet
@Service
class CallbackPublisher {
    private final SqsTemplate sqs;
    CallbackPublisher(SqsTemplate sqs) { this.sqs = sqs; }

    void publish(CallbackEvent e) {
        sqs.send(to -> to.queue("nsdl-callbacks").payload(e)
                .header("eventType", e.type()));                         // message attribute for routing/filtering
    }

    void publishOrdered(AccountEvent e) {
        sqs.send(to -> to.queue("account-events.fifo").payload(e)
                .header(SqsHeaders.MessageSystemAttributes.SQS_MESSAGE_GROUP_ID_HEADER, "account-" + e.accountId())
                .header(SqsHeaders.MessageSystemAttributes.SQS_MESSAGE_DEDUPLICATION_ID_HEADER, e.accountId() + "-" + e.eventId()));
    }

    void publishBatch(List<CallbackEvent> events) {
        SendResult.Batch<CallbackEvent> r = sqs.sendMany("nsdl-callbacks",
                events.stream().map(e -> MessageBuilder.withPayload(e).build()).toList());   // ≤ 10 per API call; the template splits larger lists
        r.failed().forEach(f -> log.warn("not sent: {}", f.errorMessage()));
    }
}
```

Receiving with manual acknowledgement after the durable side effect, lease extension for slow work, and a batch listener:

```java
// snippet
@Component
class CallbackConsumer {
    private final CallbackService service;
    CallbackConsumer(CallbackService service) { this.service = service; }

    @SqsListener(value = "nsdl-callbacks", acknowledgementMode = "MANUAL", maxConcurrentMessages = "20")
    void onCallback(CallbackEvent event, Acknowledgement ack, Visibility visibility,
                    @Header(SqsHeaders.MessageSystemAttributes.SQS_APPROXIMATE_RECEIVE_COUNT) String receiveCount) {
        if (service.isHeavy(event)) visibility.changeTo(300);     // extend the lease before starting
        service.apply(event);                                      // idempotent on the NSDL reference id
        ack.acknowledge();                                         // DeleteMessage only after the DB commit
    }

    @SqsListener(value = "ledger-sync", factory = "batchFactory")
    void onBatch(List<Message<LedgerLine>> lines, BatchAcknowledgement<LedgerLine> ack) {
        List<Message<LedgerLine>> done = service.applyAll(lines);   // returns the ones that succeeded
        ack.acknowledge(done);                                     // partial acknowledgement; the rest return after the lease
    }
}

@Configuration
class SqsConfig {
    @Bean
    SqsMessageListenerContainerFactory<Object> batchFactory(SqsAsyncClient client) {
        return SqsMessageListenerContainerFactory.builder()
                .sqsAsyncClient(client)
                .configure(o -> o.listenerMode(ListenerMode.BATCH)
                        .acknowledgementMode(AcknowledgementMode.MANUAL)
                        .maxMessagesPerPoll(10).pollTimeout(Duration.ofSeconds(20))
                        .queueNotFoundStrategy(QueueNotFoundStrategy.FAIL))
                .build();
    }

    @Bean
    SqsAsyncClientCustomizer sqsClientCustomizer() {              // SDK-level tuning
        return b -> b.overrideConfiguration(c -> c.retryStrategy(RetryMode.ADAPTIVE_V2))
                     .httpClientBuilder(NettyNioAsyncHttpClient.builder().maxConcurrency(100));
    }
}
```

A local test with LocalStack through Testcontainers; `@ServiceConnection` on the container sets the endpoint and credentials for you:

```java
// snippet
@SpringBootTest
@Testcontainers
class CallbackConsumerTest {
    @Container @ServiceConnection
    static LocalStackContainer localstack = new LocalStackContainer(DockerImageName.parse("localstack/localstack:4.0"));

    @Autowired SqsTemplate sqs;
    @Autowired CallbackRepository repo;

    @Test
    void consumesAndStores() {
        sqs.send(to -> to.queue("nsdl-callbacks").payload(new CallbackEvent("ref-1", "SETTLED")));
        await().atMost(Duration.ofSeconds(10)).untilAsserted(() -> assertThat(repo.findByRef("ref-1")).isPresent());
    }
}
```

(The queue has to exist: either create it in a `@BeforeAll` with the client or leave `queueNotFoundStrategy` at `CREATE` for the test profile only.)

## Failure modes

> [!warning] Spring Cloud AWS pitfalls
> - **`ALWAYS` acknowledgement** to silence retries: every failure is now a lost message.
> - **Forgetting the FIFO group header** on `SqsTemplate`: a random UUID group per message means no ordering at all, and content-based dedup off means no dedup either.
> - **`queueNotFoundStrategy = CREATE` in production**: a typo in a queue name creates a new, unmonitored queue with default attributes and your consumer happily listens to nothing.
> - **`maxConcurrentMessages` × pods > downstream capacity**: the lease model will keep handing you work; back-pressure is yours to configure (smaller concurrency, or a rate limiter in the handler).
> - **Visibility shorter than the handler** with `ON_SUCCESS`: the ack arrives after the lease expired, the delete may fail, and the message is processed again — see [[Visibility Timeout, DLQ & Redrive]].
> - **Blocking I/O inside an async acknowledgement callback** or in a `MessageInterceptor`: the container's threads are few; keep interceptors cheap.
> - **Testing against real SQS** from laptops with shared credentials; use LocalStack and `spring.cloud.aws.sqs.endpoint`.
> - **Mixing 2.x docs (`spring-cloud-starter-aws-messaging`, `@SqsListener(deletionPolicy = ...)`) with 3.x code**; the 3.x rewrite changed the package, the options and the acknowledgement vocabulary.

## How it shows up at work

Today the NSDL callback queue is consumed by Lambda, not Spring, so the comparison is the interesting part: the Lambda path has no code for polling, scaling or deletion but ties the lease to the function timeout and the retry story to `ReportBatchItemFailures` ([[SQS and AWS Lambda]]); a Spring consumer on Kubernetes would own all of that through container options and would extend leases itself, in exchange for a warm JVM, Datadog traces via the normal agent and the same deployment pipeline as the rest of the services. If the ledger ever needs an SQS consumer for bulk sync, the batch listener with `MANUAL` acknowledgement and partial `acknowledge(done)` is the design, and `maxConcurrentMessages` is the rate limiter.

## Interview questions

1. **What does `@SqsListener` create?** A `SqsMessageListenerContainer`: a poller doing long-poll `ReceiveMessage`, a conversion step, concurrent invocation of your method, and an acknowledgement processor that batches `DeleteMessage` calls.
2. **The three acknowledgement modes?** `ON_SUCCESS` (delete after a normal return, default), `MANUAL` (`Acknowledgement.acknowledge()`), `ALWAYS` (delete regardless — at-most-once).
3. **How do you handle a slow message?** Inject `Visibility` and `changeTo(seconds)`, or raise `messageVisibility` on the container.
4. **How do you send to a FIFO queue?** `SqsTemplate` with the `MessageGroupId` and `MessageDeduplicationId` headers from `SqsHeaders.MessageSystemAttributes`; the template generates UUIDs if you forget — which breaks ordering.
5. **How do you process in batches?** `ListenerMode.BATCH`, a `List<Message<T>>` parameter and `BatchAcknowledgement` for partial acks.
6. **Where are retries and DLQs configured?** On the queue (visibility timeout, redrive policy), not in Spring; the library has no retry topics.
7. **How do you test it?** LocalStack via Testcontainers with `@ServiceConnection`, or a mocked `SqsTemplate` for unit tests of the publisher.
8. **Spring Kafka analogue of `AcknowledgementMode.MANUAL`?** `AckMode.MANUAL_IMMEDIATE` — in both you ack after the durable write; Kafka commits an offset, SQS deletes a message.

## Related
### Prerequisites
- [[SQS Fundamentals]]
- [[Visibility Timeout, DLQ & Redrive]]
- [[SQS Standard vs FIFO]]
### Builds on this
- [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
- [[SQS and AWS Lambda]]
### Compare with
- [[Spring Kafka Essentials]]
- [[Spring Boot Testing]]
- [[Graceful Shutdown & Kubernetes Probes]]
### Questions that use it
- [[SQS Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw poll → invoke → acknowledge on a whiteboard
- [ ] I can name when NOT to use `ALWAYS`
- [ ] I can write a manual-ack listener with lease extension from memory
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which Spring Cloud AWS line matches our Boot version (3.4.x for Boot 3.4/3.5, 4.x for Boot 4), and what are the exact shutdown timeout defaults in that line?
- [ ] Would a Spring consumer on EKS with IRSA be cheaper than the Lambda for the NSDL volume, including the cold-start cost SnapStart removes?

Sources:
- https://docs.awspring.io/spring-cloud-aws/docs/3.4.0/reference/html/index.html#sqs-integration
- https://github.com/awspring/spring-cloud-aws
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html
