---
title: SQS and AWS Lambda
type: concept
category: SQS
tags: [concept, sqs]
aliases: [Lambda SQS trigger, Event source mapping, ReportBatchItemFailures, SnapStart, Lambda maximum concurrency]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "An event source mapping is a Lambda-owned poller that long-polls your queue, invokes the function synchronously with a batch (10 by default, up to 10,000 on standard queues with a batching window), deletes what succeeded and lets the rest return after the visibility timeout — so the function timeout, the queue's visibility timeout (≥ 6×), maxReceiveCount (≥ 5), ReportBatchItemFailures, maximumConcurrency (2–1,000) and SnapStart for Java cold starts are the six settings that decide whether the integration is correct, cheap and fast."
related: ["[[SQS Fundamentals]]", "[[Visibility Timeout, DLQ & Redrive]]", "[[SQS Standard vs FIFO]]", "[[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]", "[[SQS with Spring Cloud AWS]]", "[[JVM Architecture & Class Loading]]"]
created: 2026-11-04
updated: 2026-11-04
---

# SQS and AWS Lambda

> [!abstract] In one sentence
> With an SQS trigger you write no polling, scaling or deletion code — Lambda's event source mapping does all three — but you inherit its rules: the batch is one invocation, a thrown exception returns the *whole* batch unless you report partial failures, concurrency scales with the backlog (or with active message groups on FIFO) up to the cap you set, and a Java function pays a cold start on every new environment unless SnapStart restores it from a snapshot.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your function processes a batch of 10 callbacks, the ninth throws, and you have not configured partial batch responses. How many messages are redelivered, how many of them were already written to the database, and after `maxReceiveCount` attempts which messages reach the DLQ?

## Definition

| Term | What it is |
|---|---|
| Event source mapping (ESM) | A Lambda resource that polls the queue on your behalf and invokes the function synchronously with an `SQSEvent` |
| Batch size | Messages per invocation: default 10; max 10,000 for standard queues (with a batching window ≥ 1 s), max 10 for FIFO |
| Batching window | `MaximumBatchingWindowInSeconds`, 0 by default, up to 300 s; standard queues only |
| `ReportBatchItemFailures` | Function response type: return `batchItemFailures` with the `itemIdentifier`s that failed; only those are retried |
| Maximum concurrency | `ScalingConfig.MaximumConcurrency`, 2–1,000 per ESM: a cap on concurrent invocations from this queue |
| Event filtering | `FilterCriteria` patterns on body or attributes; non-matching messages are deleted without an invocation |
| Provisioned mode | 2–2,000 dedicated pollers, each ~1 MB/s and 10 concurrent invokes; faster scaling at extra cost |
| SnapStart | For Java managed runtimes (Corretto 11+): Lambda snapshots the initialised execution environment of a published version and restores it on cold start |

## Problem solved

A consumer on Kubernetes needs a pod that runs all the time, its own polling loop and a way to scale with the backlog; for a bursty, low-average workload like partner callbacks that is idle capacity most of the day. Lambda turns the consumer into a function and the polling into managed infrastructure that scales with the queue depth and bills per invocation. What it costs is control over the loop — you cannot extend a lease mid-batch, you cannot choose when to delete — and a cold start every time the fleet grows, which for a JVM is seconds. SnapStart exists for that second cost; `ReportBatchItemFailures` exists for the first.

## How it works

```mermaid
flowchart TD
    q["SQS queue"] --> esm["event source mapping<br/>long poll, batch ≤ size or window"]
    esm --> inv["invoke function<br/>(sync, SQSEvent)"]
    inv --> ok{"result?"}
    ok -->|"success"| del["delete all messages<br/>in the batch"]
    ok -->|"batchItemFailures"| part["delete the others,<br/>failed return after timeout"]
    ok -->|"exception"| all["nothing deleted,<br/>whole batch returns"]
    all --> cnt["ApproximateReceiveCount += 1<br/>redrive policy on the queue"]
    part --> cnt
    esm -->|"backlog grows"| scale["+ up to 300 invokes/min<br/>≤ maximumConcurrency"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[SQS and AWS Lambda — How it works.excalidraw]]
> [[SQS and AWS Lambda — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

1. **Polling and scaling.** The ESM starts with five pollers (five concurrent invocations), adds up to 300 concurrent invocations per minute while the backlog grows, and tops out at 1,250 per mapping — unless `MaximumConcurrency` caps it lower, which is the knob that stops a flood of callbacks from exhausting the account's concurrency or a downstream database. When the queue drains it scales back to five and can settle at two. Provisioned mode replaces this with a dedicated poller fleet you size.
2. **The batch is the invocation.** The function receives `Records` (body, `messageId`, `receiptHandle`, attributes including `ApproximateReceiveCount`, message attributes). The invocation payload limit (6 MB for synchronous invocations) is the practical cap long before 10,000 messages.
3. **Success deletes, failure returns.** A normal return deletes every message in the batch. An exception deletes nothing: all ten return after the visibility timeout, including the eight you already processed — the prediction's trap. With `ReportBatchItemFailures` the function returns the ids that failed and Lambda deletes the rest. An invalid response (bad JSON, unknown id, empty `itemIdentifier`) counts as a whole-batch failure.
4. **Timeouts.** The function timeout must be ≤ the queue's visibility timeout; the guide recommends the visibility timeout be at least six times the function timeout (plus the batching window), so throttled retries still fit inside one lease. Lambda cannot extend a lease for you.
5. **Retries live in the queue.** The function-level dead-letter queue and on-failure destinations apply to *asynchronous* invocations; the SQS trigger is synchronous polling, so the retry counter is `ApproximateReceiveCount` and the DLQ is the queue's redrive policy, `maxReceiveCount` ≥ 5 recommended ([[Visibility Timeout, DLQ & Redrive]]). When the function itself errors, Lambda also backs off by reducing the mapping's concurrency; with partial batch responses enabled it does not.
6. **FIFO.** Batch ≤ 10, no batching window, and concurrency ≤ the number of active message groups (or the cap, whichever is lower): one hot group means one invocation at a time. On failure, stop at the first failed record and report it *and every record after it* in `batchItemFailures`, otherwise later records are deleted and the group's order is broken.
7. **SnapStart.** On `PublishVersion` Lambda runs the init phase (static initialisers, constructor, your priming code), takes a Firecracker snapshot and restores from it on cold start instead of booting the JVM — typically sub-second instead of several seconds for a Spring-sized function. Two rules follow: anything that must be unique per instance (random seeds, temporary credentials, open connections) must be regenerated in an `afterRestore` runtime hook (CRaC `org.crac.Resource`), and it applies only to published versions and aliases, not `$LATEST`. Java SnapStart carries no extra charge; the later Python and .NET variants do. Provisioned concurrency is the alternative (always-warm environments, paid per hour).

How partial batch responses change what returns to the queue:

> [!example] Batch of 10, record 9 fails
> ![[SQS and AWS Lambda — Batch of 10, record 9 fails.excalidraw]]
> [[SQS and AWS Lambda — Batch of 10, record 9 fails.excalidraw|Open in Excalidraw]] — with ReportBatchItemFailures only record 9 returns; without it all 10 return and 1–8 are processed again

%% excalidraw-spec
{"kind": "array", "title": "Batch of 10, record 9 fails", "values": ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"], "pointers": {"fails": 8}, "highlight": [8], "labels": {"0": "deleted (partial)", "9": "deleted (partial)"}, "caption": "with ReportBatchItemFailures only record 9 returns; without it all 10 return and 1–8 are processed again"}
%%

## Configuration that matters

| Setting | Default | Choose | Why |
|---|---|---|---|
| Function timeout | 3 s | p99 batch time with margin | Hard kill at the limit |
| Queue `VisibilityTimeout` | 30 s | ≥ 6 × function timeout (+ batching window) | Throttled retries fit in one lease |
| `BatchSize` | 10 | 10 for callbacks; larger with a window for bulk | Payload and processing time per invoke |
| `MaximumBatchingWindowInSeconds` | 0 | 0 for latency, 1–300 s for bulk | Fuller batches, higher latency |
| `FunctionResponseTypes` | none | `ReportBatchItemFailures` | Stop re-processing the successful records |
| `ScalingConfig.MaximumConcurrency` | none (1,250) | ≤ downstream capacity (e.g. 20–50 for a DB) | Reserved concurrency must be ≥ the sum across mappings |
| Redrive `maxReceiveCount` | none | ≥ 5 | Retries before DLQ |
| `FilterCriteria` | none | pattern on body/attributes | Skipped messages are deleted, not invoked |
| SnapStart | off | `PublishedVersions` + alias; priming in init | Cold starts in the hundreds of milliseconds |
| Memory | 128 MB | 1–2 GB for a Spring function | CPU scales with memory; JIT and init need it |
| Runtime | — | Corretto 21 | SnapStart and current language features |

## Code

A Java handler returning partial batch failures (aws-lambda-java-events), with the FIFO rule of reporting everything after the first failure:

```java
// snippet
public class CallbackHandler implements RequestHandler<SQSEvent, SQSBatchResponse> {
    private final CallbackService service = Bootstrap.service();     // built in init, captured by SnapStart

    @Override
    public SQSBatchResponse handleRequest(SQSEvent event, Context ctx) {
        List<SQSBatchResponse.BatchItemFailure> failures = new ArrayList<>();
        boolean fifoStop = false;
        for (SQSEvent.SQSMessage m : event.getRecords()) {
            if (fifoStop) { failures.add(new SQSBatchResponse.BatchItemFailure(m.getMessageId())); continue; }
            try {
                int attempt = Integer.parseInt(m.getAttributes().get("ApproximateReceiveCount"));
                service.apply(m.getBody(), attempt);                 // idempotent on the NSDL reference id
            } catch (Exception e) {
                failures.add(new SQSBatchResponse.BatchItemFailure(m.getMessageId()));
                if (Bootstrap.isFifo()) fifoStop = true;             // keep the group's order
            }
        }
        return new SQSBatchResponse(failures);                       // empty list = whole batch deleted
    }
}

// SnapStart hook: regenerate what must be unique per restored environment
public class Bootstrap implements org.crac.Resource {
    static { org.crac.Core.getGlobalContext().register(new Bootstrap()); }
    @Override public void beforeCheckpoint(org.crac.Context<? extends org.crac.Resource> c) { Pools.closeAll(); }
    @Override public void afterRestore(org.crac.Context<? extends org.crac.Resource> c) { Pools.reopen(); Ids.reseed(); }
}
```

A compiling model of the batch contract. Feed it a batch and a set of failing ids with and without partial responses and count what the queue gets back — it reproduces the prediction answer in a unit test.

```java
import java.util.*;
import java.util.function.Predicate;

/** What Lambda's SQS event source mapping does with your function's outcome. */
class BatchOutcomeModel {
    record Result(List<String> deleted, List<String> returned) {}

    /**
     * @param batch          message ids in the invocation
     * @param fails          which ids the handler fails on
     * @param partialEnabled ReportBatchItemFailures configured on the mapping
     * @param fifo           stop at the first failure and return the rest, to keep order
     */
    static Result invoke(List<String> batch, Predicate<String> fails, boolean partialEnabled, boolean fifo) {
        List<String> failed = new ArrayList<>();
        boolean stop = false;
        for (String id : batch) {
            if (stop || fails.test(id)) {
                failed.add(id);
                if (fifo) stop = true;
            }
        }
        if (failed.isEmpty()) return new Result(new ArrayList<>(batch), List.of());
        if (!partialEnabled) return new Result(List.of(), new ArrayList<>(batch));   // exception: nothing deleted
        List<String> deleted = new ArrayList<>(batch);
        deleted.removeAll(failed);
        return new Result(deleted, failed);
    }

    /** Scaling rule of thumb: starts at 5, +300 per minute, capped by the mapping limit or maximumConcurrency. */
    static int concurrencyAfter(int minutes, Integer maximumConcurrency, int activeFifoGroups) {
        int cap = maximumConcurrency == null ? 1250 : maximumConcurrency;
        int n = Math.min(cap, 5 + 300 * Math.max(0, minutes));
        return activeFifoGroups > 0 ? Math.min(n, activeFifoGroups) : n;
    }
}
```

**Time** O(batch) · **Space** O(batch)

## Failure modes

> [!warning] Lambda + SQS pitfalls
> - **No partial batch responses.** One bad record re-queues the whole batch; after `maxReceiveCount` tries the *good* records go to the DLQ with it.
> - **Visibility timeout ≈ function timeout.** A throttled or slow invocation overruns the lease, another poller receives the batch, and you process everything twice; Lambda refuses a timeout larger than the lease but does not enforce the 6× margin.
> - **Returning `batchItemFailures` with the wrong id** (receipt handle, or a trimmed id): Lambda treats it as a total failure.
> - **FIFO function that continues after a failure** and reports only the failed record: the records after it are deleted and the group is now out of order.
> - **Unbounded concurrency into a relational database.** 1,250 invocations × a connection each; set `MaximumConcurrency`, use RDS Proxy or keep the pool to one connection per environment.
> - **SnapStart with shared randomness or cached credentials**: every restored environment starts with the same seed and the same expired token; reseed and reconnect in `afterRestore`.
> - **SnapStart on `$LATEST`**: it only applies to published versions; point the trigger at an alias.
> - **Relying on the Lambda DLQ setting.** It is for async invocations; SQS needs the queue's redrive policy.
> - **Event filtering as validation.** Filtered-out messages are deleted silently; if they matter, route them to another queue instead.

## How it shows up at work

The NSDL S2S integration is this note end to end: NSDL calls an IP-whitelisted gateway (static egress/ingress addresses NSDL has on file), the gateway validates and enqueues the callback on a standard queue, and a Java Lambda with SnapStart drains it, applying the status change idempotently on the NSDL reference id. The decisions to be able to defend: standard rather than FIFO (independent callbacks, scaling not bounded by groups — [[SQS Standard vs FIFO]]); SnapStart because callbacks arrive in bursts after NSDL batch runs and a cold JVM per burst added seconds of latency; `ReportBatchItemFailures` so a malformed callback does not re-queue the rest; `MaximumConcurrency` sized to the database; the DLQ alarmed in Datadog. The question you should expect: "why Lambda here and Kubernetes for everything else?" — bursty, low-average traffic, no always-on cost, and the gateway already isolates the partner; the trade is less control over leases and the SnapStart hooks you had to write ([[SQS with Spring Cloud AWS]] is the alternative).

## Interview questions

1. **How does Lambda consume from SQS?** An event source mapping polls with long polling and invokes the function synchronously with a batch; successful batches are deleted, failed ones return after the visibility timeout.
2. **What is the relationship between the function timeout and the visibility timeout?** Function timeout ≤ visibility timeout, recommended ≥ 6× (plus the batching window) so throttled retries fit in one lease.
3. **What does `ReportBatchItemFailures` do?** The function returns the ids that failed; only those are retried instead of the whole batch.
4. **How does it scale?** Five concurrent invocations to start, +300 per minute, up to 1,250 per mapping, capped by `MaximumConcurrency` (2–1,000); FIFO additionally by active message groups.
5. **Where is the DLQ?** On the SQS queue via the redrive policy (`maxReceiveCount` ≥ 5); the Lambda DLQ setting applies only to async invocations.
6. **What is SnapStart and what breaks with it?** A snapshot of the initialised environment of a published version, restored on cold start; uniqueness (seeds, credentials, connections) must be re-established in `afterRestore` hooks.
7. **FIFO queue with Lambda — what is special?** Batch ≤ 10, no batching window, concurrency ≤ active groups, and on failure report the failed record and all later ones.
8. **Why might you prefer a Spring consumer on Kubernetes?** Lease control (`changeMessageVisibility`), warm JVM, long-running work beyond 15 minutes, existing observability; Lambda wins on bursty, low-average traffic with no idle cost.

## Related
### Prerequisites
- [[SQS Fundamentals]]
- [[Visibility Timeout, DLQ & Redrive]]
- [[SQS Standard vs FIFO]]
### Builds on this
- [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]]
- [[SQS with Spring Cloud AWS]]
### Background
- [[JVM Architecture & Class Loading]]
### Questions that use it
- [[SQS Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw poll → invoke → delete/return on a whiteboard
- [ ] I can name when NOT to use Lambda as the consumer
- [ ] I can state the six settings (timeout, 6×, batch, partial failures, max concurrency, maxReceiveCount) from memory
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] What are the NSDL function's timeout, memory, batch size and `MaximumConcurrency`, and what cold-start p99 did SnapStart achieve against the pre-SnapStart number?
- [ ] Does the function have a CRaC `afterRestore` hook, and what does it reinitialise?

Sources:
- https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-parameters.html
- https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-scaling.html
- https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-errorhandling.html
- https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html
- https://docs.aws.amazon.com/lambda/latest/dg/snapstart.html
