---
title: Visibility Timeout, DLQ & Redrive
type: concept
category: SQS
tags: [concept, sqs]
aliases: [Visibility timeout, Dead-letter queue, Redrive policy, maxReceiveCount, ChangeMessageVisibility]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "SQS never knows whether you processed a message — it only knows you received it; the visibility timeout (default 30 s, max 12 h total per receive) is the lease that hides a received message, ApproximateReceiveCount counts the leases, and a redrive policy moves a message to a dead-letter queue once the count passes maxReceiveCount, with redrive-to-source to put repaired messages back."
related: ["[[SQS Fundamentals]]", "[[SQS Standard vs FIFO]]", "[[SQS and AWS Lambda]]", "[[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]", "[[Messaging Reliability Patterns]]", "[[Spring Kafka Error Handling, Retries & DLT]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Visibility Timeout, DLQ & Redrive

> [!abstract] In one sentence
> A received SQS message is not removed, only hidden for the visibility timeout; if you do not call `DeleteMessage` before the lease runs out it comes back with `ApproximateReceiveCount` incremented, and a redrive policy says "after `maxReceiveCount` receives, move it to this dead-letter queue" — which is the whole retry, poison-message and recovery story in three knobs.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your consumer takes 45 s per message and the queue's visibility timeout is the default 30 s. Nothing crashes. What does the second consumer see at t = 31 s, and what does your DLQ fill up with after a busy hour?

## Definition

| Term | What it is | Default / limit |
|---|---|---|
| Visibility timeout | How long a received message is hidden from other consumers | 30 s default; 0 s minimum; 12 hours maximum counted from the first receive |
| `ReceiptHandle` | The token for *this receive* of a message; `DeleteMessage` and `ChangeMessageVisibility` take it, not the message id | New handle on every receive |
| `ChangeMessageVisibility` | Extend or shorten the current lease for one message | Cannot push the total past 12 h; 0 makes it visible at once |
| `ApproximateReceiveCount` | System attribute: how many times the message has been received | Returned when you ask for `AttributeNames=All` |
| Redrive policy | Queue attribute `{"deadLetterTargetArn": ..., "maxReceiveCount": n}` | DLQ must be the same account and region; FIFO source needs a FIFO DLQ |
| Dead-letter queue | A normal queue that receives messages the source gave up on | Set its retention longer than the source's |
| Redrive-to-source | Move DLQ messages back to the source (or another) queue after a fix | Console or `StartMessageMoveTask` API |
| Redrive allow policy | Which source queues may use this queue as a DLQ: `allowAll`, `byQueue` (≤ 10 ARNs), `denyAll` | `allowAll` |

## Problem solved

A message broker that deletes on delivery loses work when the consumer dies mid-way; one that keeps every message forever needs an explicit acknowledgement protocol. SQS chooses a *lease*: delivery hides the message for a while, deletion is explicit, and an expired lease is the signal that the consumer failed. This gives at-least-once delivery with no consumer registry and no broker-side state about who is alive ([[SQS Fundamentals]]). The cost is that *slow* and *dead* look the same to the queue, so the lease length has to be sized for the slow case, and infinite retries of a message that can never succeed have to be stopped by a counter — the redrive policy. The Kafka equivalent of this note is the error handler and dead-letter topic in [[Spring Kafka Error Handling, Retries & DLT]]; there the retry counter lives in the consumer, here it lives in the queue.

## How it works

```mermaid
flowchart TD
    q["message visible in queue"] --> rcv["ReceiveMessage<br/>ApproximateReceiveCount += 1"]
    rcv --> hid["hidden for VisibilityTimeout"]
    hid --> del{"DeleteMessage with<br/>this ReceiptHandle?"}
    del -->|"yes"| gone["removed for good"]
    del -->|"no, lease expired"| cnt{"ReceiveCount ><br/>maxReceiveCount?"}
    cnt -->|"no"| q
    cnt -->|"yes"| dlq["moved to DLQ<br/>(same enqueue timestamp)"]
    hid -->|"ChangeMessageVisibility"| hid
    dlq -->|"redrive to source"| q
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Visibility Timeout, DLQ & Redrive — How it works.excalidraw]]
> [[Visibility Timeout, DLQ & Redrive — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Receive takes a lease.** `ReceiveMessage` returns up to 10 messages, each with a fresh `ReceiptHandle`. From that instant the message is *in flight*: invisible to every other `ReceiveMessage` for the timeout. The in-flight cap is roughly 120,000 messages for a standard queue (long polling then returns nothing new; short polling returns `OverLimit`); for FIFO it depends on active message groups.
2. **Delete ends it.** `DeleteMessage(receiptHandle)` removes the message. Deleting with an old receipt handle from a previous receive is not guaranteed to work, which is why you must never cache handles across receives. A delete that fails because the handle expired means someone else may already be processing the same message.
3. **Expiry returns it.** When the lease ends without a delete, the message becomes visible again with `ApproximateReceiveCount` incremented. On a standard queue it goes roughly where it was; after 3 receives without deletion SQS moves it to the back of the queue so one bad message does not sit at the head (when `maxReceiveCount` > 3).
4. **Extending the lease.** A consumer that discovers the work is bigger than expected calls `ChangeMessageVisibility(handle, seconds)` — a heartbeat for long jobs. The new value replaces the remaining time rather than adding to it, and the total since first receive cannot exceed 12 hours. Setting it to 0 is the explicit "I give up, let someone else try now".
5. **Redrive counts leases, not failures.** `maxReceiveCount` compares against `ApproximateReceiveCount`. SQS has no idea *why* a lease expired — crash, timeout, exception, or a consumer that just forgot to delete — so a visibility timeout shorter than your processing time looks exactly like a failing consumer and fills the DLQ with messages that were processed fine. That is the prediction answer: at t = 31 s a second consumer receives the message and processes it in parallel; every message is handled twice, and after `maxReceiveCount` double-processings the survivors land in the DLQ.
6. **Retention follows the original enqueue time.** On a standard queue the message keeps its first `SentTimestamp` when it moves to the DLQ, so a 4-day DLQ retention gives you 4 days minus the time already spent in the source queue. Make the DLQ retention longer (14 days is the maximum). On FIFO the timestamp resets on the move.
7. **Redrive-to-source.** Fix the consumer, then move DLQ messages back with the console or `StartMessageMoveTask` (optionally rate-limited with `MaxNumberOfMessagesPerSecond`). The moved messages start with a fresh receive count. The DLQ's redrive allow policy decides which queues may use it as a DLQ at all.

Where a message spends its life when the consumer is slower than the lease — three receives before the redrive policy fires with `maxReceiveCount = 3`:

> [!example] One message, lease 30 s, processing 45 s, maxReceiveCount 3
> ![[Visibility Timeout, DLQ & Redrive — One message, lease 30 s, processing 45 s, maxReceiveCount 3.excalidraw]]
> [[Visibility Timeout, DLQ & Redrive — One message, lease 30 s, processing 45 s, maxReceiveCount 3.excalidraw|Open in Excalidraw]] — three consumers worked on the same message at once; the queue only saw three expired leases

%% excalidraw-spec
{"kind": "array", "title": "One message, lease 30 s, processing 45 s, maxReceiveCount 3", "values": ["rcv 1", "hidden 30 s", "rcv 2", "hidden 30 s", "rcv 3", "hidden 30 s", "DLQ"], "pointers": {"t=0": 0, "t=30": 2, "t=60": 4, "t=90": 6}, "highlight": [6], "caption": "three consumers worked on the same message at once; the queue only saw three expired leases"}
%%

## Configuration that matters

| Attribute | Default | Choose | Why |
|---|---|---|---|
| `VisibilityTimeout` (queue) | 30 s | p99 processing time × 1.5–2, plus client-side retries; with Lambda, ≥ 6 × function timeout | Slow must not look like dead |
| `VisibilityTimeout` (per receive) | queue value | Override on `ReceiveMessage` for a known-heavy consumer | Different consumers, different leases |
| `ChangeMessageVisibility` | — | Heartbeat every ~⅓ of the lease for long jobs | Keep the lease alive without a huge default |
| `RedrivePolicy.maxReceiveCount` | none (no DLQ) | 3–5 for idempotent work; ≥ 5 with Lambda | Enough retries for transient faults, finite for poison |
| DLQ `MessageRetentionPeriod` | 4 days | 14 days | Enqueue timestamp is inherited on standard queues |
| DLQ alarm | none | CloudWatch `ApproximateNumberOfMessagesVisible` > 0 on the DLQ | A DLQ nobody watches is a black hole |
| `RedriveAllowPolicy` on the DLQ | allowAll | `byQueue` with the known sources | Stops an unrelated queue dumping into your DLQ |
| `AttributeNames` on receive | none | `ApproximateReceiveCount`, `SentTimestamp` | Let the consumer react to a retry (back off, log) |
| Delete timing | — | After the side effect is durable, never before | Deleting first is at-most-once |

## Code

Receive, heartbeat a long job, delete on success, and shorten the lease on a *known* non-transient failure so the retry does not wait out the full timeout (SDK v2):

```java
// snippet
ReceiveMessageResponse res = sqs.receiveMessage(b -> b.queueUrl(url)
        .maxNumberOfMessages(10).waitTimeSeconds(20)
        .messageSystemAttributeNames(MessageSystemAttributeName.APPROXIMATE_RECEIVE_COUNT));

for (Message m : res.messages()) {
    int attempt = Integer.parseInt(m.attributes().get(MessageSystemAttributeName.APPROXIMATE_RECEIVE_COUNT));
    ScheduledFuture<?> heartbeat = scheduler.scheduleAtFixedRate(() ->
            sqs.changeMessageVisibility(c -> c.queueUrl(url).receiptHandle(m.receiptHandle()).visibilityTimeout(60)),
            20, 20, TimeUnit.SECONDS);                       // extend by 60 s every 20 s while working
    try {
        handler.handle(m.body(), attempt);                   // idempotent: attempt > 1 is normal
        sqs.deleteMessage(d -> d.queueUrl(url).receiptHandle(m.receiptHandle()));
    } catch (TransientException e) {
        int backoff = Math.min(900, 5 * (1 << attempt));     // retry sooner than the full lease, capped at 15 min
        sqs.changeMessageVisibility(c -> c.queueUrl(url).receiptHandle(m.receiptHandle()).visibilityTimeout(backoff));
    } finally {
        heartbeat.cancel(false);
    }
}
```

A compiling model of the lease and the redrive policy. It is enough to reproduce the prediction: run `receive` with a timeout shorter than the handler's duration and watch the message reach the DLQ with no failure ever thrown.

```java
import java.util.*;

/** A queue where receive = lease, delete = ack, and expired leases are counted against maxReceiveCount. */
class LeaseQueue {
    record Msg(String id, String body) {}
    private record Lease(Msg msg, String receiptHandle, long expiresAt) {}

    private final ArrayDeque<Msg> visible = new ArrayDeque<>();
    private final Map<String, Lease> inFlight = new HashMap<>();      // receiptHandle -> lease
    private final Map<String, Integer> receiveCount = new HashMap<>(); // msg id -> ApproximateReceiveCount
    private final List<Msg> deadLetter = new ArrayList<>();
    private final long visibilityMs;
    private final int maxReceiveCount;
    private int handleSeq;

    LeaseQueue(long visibilityMs, int maxReceiveCount) {
        this.visibilityMs = visibilityMs;
        this.maxReceiveCount = maxReceiveCount;
    }

    void send(Msg m) { visible.addLast(m); }

    /** Returns receipt handles; the messages stay in the queue, hidden until the lease expires. */
    List<String> receive(int max, long now) {
        expireLeases(now);
        List<String> handles = new ArrayList<>();
        while (handles.size() < Math.min(max, 10) && !visible.isEmpty()) {
            Msg m = visible.pollFirst();
            int count = receiveCount.merge(m.id(), 1, Integer::sum);
            if (count > maxReceiveCount) { deadLetter.add(m); continue; }  // redrive policy fires on receive
            String handle = "rh-" + (++handleSeq);
            inFlight.put(handle, new Lease(m, handle, now + visibilityMs));
            handles.add(handle);
        }
        return handles;
    }

    Msg peek(String handle) { Lease l = inFlight.get(handle); return l == null ? null : l.msg(); }

    /** Delete with a handle whose lease expired fails: someone else may have the message now. */
    boolean delete(String handle, long now) {
        Lease l = inFlight.get(handle);
        if (l == null || l.expiresAt() <= now) return false;
        inFlight.remove(handle);
        receiveCount.remove(l.msg().id());
        return true;
    }

    /** ChangeMessageVisibility: replaces the remaining time; 0 makes the message visible at once. */
    void changeVisibility(String handle, long seconds, long now) {
        Lease l = inFlight.get(handle);
        if (l == null) return;
        inFlight.put(handle, new Lease(l.msg(), handle, now + seconds * 1000));
        if (seconds == 0) expireLeases(now);
    }

    private void expireLeases(long now) {
        Iterator<Lease> it = inFlight.values().iterator();
        while (it.hasNext()) {
            Lease l = it.next();
            if (l.expiresAt() <= now) { visible.addFirst(l.msg()); it.remove(); }   // back near the head
        }
    }

    List<Msg> deadLetter() { return deadLetter; }
    int receiveCount(String id) { return receiveCount.getOrDefault(id, 0); }
}
```

**Time** O(in-flight) per receive (lease sweep) · **Space** O(messages + leases)

> [!question] Spot the bug
> A team sets `maxReceiveCount = 1` "so poison messages leave fast". A network blip between `handle()` and `deleteMessage()` happens to 0.1 % of calls. What is in the DLQ by evening, and what did the handler already do for each of those messages?

## Failure modes

> [!warning] Lease and DLQ pitfalls
> - **Timeout shorter than processing.** Duplicate processing on every message, then a DLQ full of successfully processed work. Measure p99, set the lease above it, heartbeat beyond it.
> - **Timeout far longer than processing.** A crash now costs the full lease before anyone retries; with FIFO it stalls the whole message group for that long. Size it, do not just set 12 hours.
> - **Delete before the side effect** (or `AcknowledgementMode.ALWAYS` in [[SQS with Spring Cloud AWS]]). Any failure after the delete loses the message; that is at-most-once dressed up as a queue.
> - **No DLQ at all.** A poison message is redelivered until retention expires (up to 14 days), burning consumer capacity and, on FIFO, blocking its group for the duration.
> - **DLQ with shorter retention than the source.** On standard queues the clock started at the original send; messages can expire from the DLQ almost immediately.
> - **Nobody watches the DLQ.** Alarm on visible messages > 0; a DLQ is only useful if it pages someone.
> - **Redriving without fixing the consumer.** The messages come straight back; redrive in a batch after the fix is deployed, and rate-limit the move so the source does not spike.
> - **Reusing an old receipt handle** after a redelivery: the delete silently fails and the message is processed a third time.
> - **Treating `ApproximateReceiveCount` as exact.** It is approximate under contention; use it for backoff decisions, not for correctness.

## How it shows up at work

The NSDL callback queue is drained by a Lambda ([[SQS and AWS Lambda]]), so the lease rules become: queue visibility timeout ≥ 6 × the function timeout, `maxReceiveCount` ≥ 5, partial batch responses so one bad callback does not re-queue nine good ones, and a DLQ with an alarm into the Datadog monitor that already watches the gateway. The question to be ready for is the one from the prediction: "a callback shows up twice in your audit table — why?" The answer is the lease model (at-least-once by design) plus the idempotency key on the NSDL reference id, not "SQS has a bug". If you ever moved this to a Spring consumer on Kubernetes, the same three knobs apply, with the heartbeat (`Visibility.changeTo`) replacing Lambda's fixed timeout.

## Interview questions

1. **What is the visibility timeout?** The lease a received message gets: hidden from other consumers until it is deleted or the timeout ends; default 30 s, 12 h maximum from first receive.
2. **What happens if you never delete?** The message reappears with `ApproximateReceiveCount + 1`; after `maxReceiveCount` receives the redrive policy moves it to the DLQ; with no DLQ it loops until retention ends.
3. **How do you handle a job that takes longer than the timeout?** `ChangeMessageVisibility` as a heartbeat, or a larger per-receive timeout; the 12-hour total is the ceiling.
4. **What does `maxReceiveCount` count?** Receives, not failures. A slow consumer with a short lease trips it without ever throwing.
5. **Why should the DLQ retention be longer than the source's?** The message keeps its original enqueue timestamp on standard queues, so time spent in the source counts against DLQ retention.
6. **How do you get messages out of the DLQ?** Fix the consumer, then redrive to source (console or `StartMessageMoveTask`), optionally rate-limited.
7. **Why is a DLQ dangerous on FIFO?** Moving the head of a message group out lets the rest proceed, breaking the order you chose FIFO for ([[SQS Standard vs FIFO]]).
8. **Receipt handle vs message id?** The handle identifies one *receive*; delete and visibility changes need it, and it changes on every redelivery.
9. **Can you shorten a timeout?** Yes, `ChangeMessageVisibility` to 0 releases the message immediately — useful when you know a retry elsewhere will do better.

## Related
### Prerequisites
- [[SQS Fundamentals]]
- [[SQS Standard vs FIFO]]
### Builds on this
- [[SQS and AWS Lambda]]
- [[SQS with Spring Cloud AWS]]
- [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
- [[Messaging Reliability Patterns]]
### Compare with
- [[Spring Kafka Error Handling, Retries & DLT]]
### Questions that use it
- [[SQS Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the lease → expiry → redrive flow on a whiteboard
- [ ] I can name when NOT to use a DLQ
- [ ] I can state the numbers (30 s / 12 h / 4 d / 14 d / 6× for Lambda) without looking
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What are the NSDL queue's current visibility timeout and `maxReceiveCount`, and were they derived from the Lambda timeout?
- [ ] Does the DLQ have an alarm today, and who receives it?

Sources:
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-visibility-timeout.html
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-dead-letter-queues.html
- https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/quotas-messages.html
- https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html
