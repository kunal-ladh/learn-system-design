---
title: SQS Interview Questions
type: guide
category: SQS
tags: [guide, sqs]
aliases: [SQS Q&A, SQS interview prep]
summary: "Thirty SQS questions in interview order — fundamentals and quotas, standard vs FIFO, visibility timeout and DLQs, patterns, Spring Cloud AWS, Lambda, and the NSDL callback story — each with the one-breath answer and the note that carries the follow-up."
related: ["[[SQS Fundamentals]]", "[[SQS Standard vs FIFO]]", "[[Visibility Timeout, DLQ & Redrive]]", "[[SQS and AWS Lambda]]", "[[Kafka Interview Questions]]"]
created: 2026-11-04
updated: 2026-11-04
---

# SQS Interview Questions

> [!abstract] In one sentence
> Thirty questions with short answers, ordered the way an SQS conversation goes — what it is and its numbers, standard vs FIFO, the lease and the DLQ, the patterns around it, Spring and Lambda integration, then the comparison with Kafka and your own callback pipeline.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Cover the answers. Say each one aloud in one breath. Any question that needs a second breath marks a note to reread; any number you hesitate on goes on a flashcard (30 s / 12 h / 4 d / 14 d / 20 s / 10 / 15 min / 5 min / 1 MiB).

> [!tip] How to use this guide
> SQS interviews are about semantics, not APIs: at-least-once, the lease, ordering per group, and what you did in the consumer to cope. Answer with the mechanism, then the knob, then what you set it to at work.

```mermaid
flowchart LR
    f["Fundamentals<br/>queue, lease, quotas"] --> t["Standard vs FIFO<br/>groups, dedup"]
    t --> v["Visibility & DLQ<br/>retries, redrive"]
    v --> p["Patterns<br/>fan-out, idempotency"]
    p --> s["Spring & Lambda<br/>ack modes, batches"]
    s --> c["Comparison<br/>Kafka, RabbitMQ, Redis"]
    c --> st["Your story<br/>NSDL callbacks"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[SQS Interview Questions — SQS Interview Questions.excalidraw]]
> [[SQS Interview Questions — SQS Interview Questions.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Fundamentals

1. **What is SQS, in one sentence?** A fully managed, distributed, point-to-point queue: producers send, consumers poll, a received message is hidden for a visibility timeout and removed only when the consumer deletes it. → [[SQS Fundamentals]]
2. **Push or pull?** Pull: consumers call `ReceiveMessage`; long polling (`WaitTimeSeconds` up to 20 s) holds the call until a message arrives and cuts empty responses and cost. → [[SQS Fundamentals]]
3. **The numbers you should know?** Visibility timeout 30 s default, 12 h max; retention 4 days default, 60 s to 14 days; batch ≤ 10 messages; delay ≤ 15 min; long poll ≤ 20 s; message ≤ 1 MiB (since August 2025, 256 KiB before); FIFO dedup window 5 min; ~120,000 in-flight on standard. → [[SQS Fundamentals]]
4. **Is SQS at-least-once or exactly-once?** Standard: at-least-once with occasional duplicates and best-effort order. FIFO: exactly-once *processing* within the dedup window and strict order per group; consumer-side redelivery after a timeout still happens. → [[SQS Standard vs FIFO]]
5. **What is a delay queue vs a message timer?** Both postpone first delivery up to 15 minutes; the queue setting applies to every message, the per-message `DelaySeconds` overrides it (per-message timers are standard-only). → [[SQS Fundamentals]]
6. **Can SQS replay messages?** No; once deleted a message is gone, and there is no offset to rewind. Replay needs a copy elsewhere (SNS → second queue, S3, or a Kafka topic). → [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]
7. **How is SQS priced?** Per request (each API call, batched calls counting once per 64 KiB chunk), with a free tier; batching is the cost lever. → [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]

## Standard vs FIFO

8. **Three differences?** Ordering (best effort vs per message group), delivery (at-least-once vs exactly-once processing within 5 minutes), throughput (nearly unlimited vs 300 TPS per action, 3,000 batched, more in high-throughput mode). → [[SQS Standard vs FIFO]]
9. **What is `MessageGroupId`?** The ordering lane: messages in one group are delivered in order with one in flight at a time; groups are independent and parallel. Use the entity id, never a constant. → [[SQS Standard vs FIFO]]
10. **How does FIFO deduplication work?** `MessageDeduplicationId` (or a SHA-256 of the body with content-based dedup) is remembered for 5 minutes; a repeat send is accepted and dropped. It protects against producer retries, not consumer redelivery. → [[SQS Standard vs FIFO]]
11. **What is high-throughput FIFO?** Dedup scope and throughput quota per message group instead of per queue, so throughput scales with the number of groups (up to 70,000 TPS per action in the largest regions). → [[SQS Standard vs FIFO]]
12. **What are fair queues?** A 2025 feature for standard queues: send a `MessageGroupId` and SQS limits noisy-neighbour tenants by reordering delivery so other groups keep moving; no consumer change. → [[SQS Standard vs FIFO]]

## Visibility timeout and DLQs

13. **What is the visibility timeout?** The lease a received message gets: hidden from other consumers until deleted or until the timeout ends, then redelivered with `ApproximateReceiveCount + 1`. → [[Visibility Timeout, DLQ & Redrive]]
14. **What if the handler takes longer than the timeout?** The message is redelivered and processed twice; extend the lease with `ChangeMessageVisibility` (heartbeat) or size the timeout above p99. The 12-hour total from first receive is the ceiling. → [[Visibility Timeout, DLQ & Redrive]]
15. **How does a dead-letter queue work?** A redrive policy on the source names the DLQ and `maxReceiveCount`; when a message's receive count passes it, SQS moves the message. It counts receives, not failures. → [[Visibility Timeout, DLQ & Redrive]]
16. **Why set the DLQ retention longer than the source's?** On standard queues the message keeps its original enqueue timestamp, so time in the source counts against the DLQ's retention. → [[Visibility Timeout, DLQ & Redrive]]
17. **How do you get messages out of a DLQ?** Fix the consumer, then redrive to source (console or `StartMessageMoveTask`, rate-limited); the messages restart with a fresh receive count. → [[Visibility Timeout, DLQ & Redrive]]
18. **Why is a DLQ risky on a FIFO queue?** Moving a group's head out lets the rest proceed, breaking the order you chose FIFO for; without one, a poison message blocks its group. → [[SQS Standard vs FIFO]]

## Patterns

19. **How do you fan out to several consumers?** SNS topic (or EventBridge) in front with one queue per consumer, filter policies on message attributes, raw message delivery on. → [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
20. **How do you make a consumer idempotent?** A producer-set business key recorded atomically with the side effect (DB unique key in the same transaction) or claimed first with Redis `SET NX EX`, released on failure; duplicates are skipped and deleted. → [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
21. **Why not dedupe on `MessageId`?** A producer retry is a new send with a new id. → [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
22. **How do you back off on a transient failure?** `ChangeMessageVisibility` to an exponential delay from `ApproximateReceiveCount`, capped at 15 minutes; for a permanent failure set it to 0 so the DLQ counter advances fast. → [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
23. **How do you handle a 5 MiB payload?** SQS Extended Client Library (body in S3, pointer in the message) or send a reference. → [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]

## Spring Cloud AWS and Lambda

24. **What does `@SqsListener` do?** Creates a listener container that long-polls with `SqsAsyncClient`, converts the body, invokes your method concurrently and deletes per the acknowledgement mode: `ON_SUCCESS` (default), `MANUAL`, `ALWAYS`. → [[SQS with Spring Cloud AWS]]
25. **How do you extend a lease from a Spring listener?** Inject `Visibility` and call `changeTo(seconds)`, or set `messageVisibility` on the container. → [[SQS with Spring Cloud AWS]]
26. **How does Lambda consume SQS?** An event source mapping polls and invokes synchronously with a batch (10 default, up to 10,000 standard with a batching window, 10 FIFO); success deletes the batch, an exception returns it, `ReportBatchItemFailures` returns only the failed ids. → [[SQS and AWS Lambda]]
27. **Function timeout vs visibility timeout with Lambda?** Function timeout ≤ visibility timeout, recommended ≥ 6×; `maxReceiveCount` ≥ 5; the DLQ is the queue's redrive policy, not the Lambda DLQ. → [[SQS and AWS Lambda]]
28. **What is SnapStart?** A snapshot of the initialised Java execution environment of a published version, restored on cold start; regenerate seeds, credentials and connections in `afterRestore` hooks. → [[SQS and AWS Lambda]]

## Comparison and your story

29. **Kafka or SQS for a new workload?** Kafka for ordered, replayable, high-throughput streams read by many consumers; SQS for independent jobs with per-message retry, Lambda integration and nothing to operate; RabbitMQ for routing-heavy, low-latency work queues; Redis Streams when Redis is already there and the volume is modest. → [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]
30. **Tell me about a queue you run in production.** NSDL S2S callbacks: IP-whitelisted gateway → standard queue → Java Lambda with SnapStart; idempotent on the NSDL reference id; `ReportBatchItemFailures`, visibility ≥ 6× timeout, `MaximumConcurrency` sized to the DB, alarmed DLQ. Say why standard, why Lambda, what SnapStart changed, and what you would do differently (a Spring consumer when lease control or long work matters). → [[SQS and AWS Lambda]]

> [!example] Tell the story in symptom → decision → result
> - **Symptom**: bursty partner callbacks after NSDL batch runs, cold JVM latency, occasional duplicate callbacks from partner retries.
> - **Decision**: queue to decouple the gateway from processing, Lambda for burst scaling without idle pods, SnapStart for the cold start, idempotency key with the status write, partial batch responses.
> - **Result**: the numbers to recover from Datadog — cold-start p99 before/after, duplicate rate, DLQ count, max concurrency observed.

## Related
### Prerequisites
- [[SQS Fundamentals]]
- [[SQS Standard vs FIFO]]
- [[Visibility Timeout, DLQ & Redrive]]
### Builds on this
- [[Kafka Interview Questions]]
- [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]
### Notes this guide draws on
- [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
- [[SQS with Spring Cloud AWS]]
- [[SQS and AWS Lambda]]
- [[Messaging Reliability Patterns]]

## Personal understanding

> [!question] Explain it without the note
> Pick five questions at random, answer them aloud, then check. Write the ones you missed here with the date.

### Mastery checklist
- [ ] I can answer every fundamentals question in one breath
- [ ] I can draw the lease → redrive flow and the FIFO lanes from memory
- [ ] I can state the acknowledgement modes and the Lambda batch rules
- [ ] I can tell the NSDL story in under two minutes with numbers
- [ ] I can say when I would choose Kafka instead, and when Redis Streams

## Open questions
- [ ] Which NSDL pipeline numbers (cold start, duplicates, DLQ volume, concurrency) do I still need from Datadog?

Sources:
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html
- https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html
- https://aws.amazon.com/about-aws/whats-new/2025/07/amazon-sqs-introduces-fair/
