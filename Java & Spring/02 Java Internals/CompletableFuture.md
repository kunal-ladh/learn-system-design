---
title: "CompletableFuture"
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [CompletionStage, supplyAsync, thenCompose, thenCombine, allOf, CompletionException, orTimeout]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Executors & Thread Pools]]", "[[Virtual Threads]]", "[[Structured Concurrency & Scoped Values]]", "[[Exceptions & Error Handling]]", "[[Lambdas & Functional Interfaces]]", "[[Scheduling & @Async]]", "[[Spring Kafka Essentials]]", "[[HTTP Clients — RestClient, WebClient, RestTemplate]]", "[[Java 8]]", "[[Java 9]]"]
summary: "CompletableFuture is a Future you can complete by hand and chain: supplyAsync runs a supplier on an executor (the common ForkJoinPool with parallelism cores - 1 by default, or a new thread per task when that is 1), thenApply/thenCompose/thenCombine build a dependency graph whose non-Async stages run on whichever thread completes the previous one, exceptions travel down the chain wrapped in CompletionException until exceptionally/handle/whenComplete catch them, allOf/anyOf join fan-outs, join() throws unchecked and get() checked, and orTimeout/completeOnTimeout (Java 9) put a deadline on it — the right tool for fan-out I/O in a Java 17 service and the wrong place to block the common pool."
created: 2026-11-04
updated: 2026-11-04
---

# CompletableFuture

> [!abstract] In one sentence
> `CompletableFuture` turns "a value that will exist later" into something you can compose: each `then*` call registers a dependent stage that runs when the source completes — on the completing thread, or on an executor for the `*Async` variants — and exceptions propagate through the graph as `CompletionException` until a `handle`/`exceptionally` stage absorbs them, so fan-out I/O becomes a declarative pipeline instead of `Future.get()` calls, provided you give it an executor that can block.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `CompletableFuture.supplyAsync(() -> fetch()).thenApply(this::parse)` — on which thread does `parse` run: the caller's, the common pool's, or "it depends"? And what if `fetch` has already finished when `thenApply` is called?

## Definition

`java.util.concurrent.CompletableFuture<T>` ([[Java 8]]) implements `Future<T>` and `CompletionStage<T>`. It can be completed explicitly (`complete(v)`, `completeExceptionally(e)`, `cancel`) or by a task: `supplyAsync(Supplier)`, `runAsync(Runnable)`, each with an optional `Executor`. Without one the **default executor** is `ForkJoinPool.commonPool()` when its parallelism is greater than 1, otherwise a `ThreadPerTaskExecutor` that starts a new platform thread per task (relevant in a pod with a 1–2 CPU limit). Dependent stages: `thenApply` (map), `thenAccept`, `thenRun`, `thenCompose` (flatMap: the function returns another future), `thenCombine` (two futures, one function), `applyToEither`, `allOf(...)` (returns `CompletableFuture<Void>`; results are read from the inputs), `anyOf(...)`. Error stages: `exceptionally(fn)` (recover), `handle((v, ex) -> …)` (transform both outcomes), `whenComplete((v, ex) -> …)` (observe, outcome unchanged), `exceptionallyCompose` (Java 12). Each has an `…Async` twin that runs on the default or a given executor. Reading: `join()` (throws unchecked `CompletionException`), `get()` (checked `ExecutionException`/`InterruptedException`), `get(timeout, unit)`, `getNow(fallback)`, `isDone`, `isCompletedExceptionally`, `state()` (Java 19). Deadlines ([[Java 9]]): `orTimeout(d, unit)` fails with `TimeoutException`, `completeOnTimeout(v, d, unit)` substitutes a value; both are scheduled on a single shared daemon `Delayer` thread. Also from 9: `delayedExecutor`, `completeAsync`, `copy()`, `newIncompleteFuture()`, `defaultExecutor()`.

## Problem solved

Plain `Future` can only be polled or blocked on, so combining three remote calls meant three threads blocked in `get()`. `CompletableFuture` inverts control: you describe what should happen when the value arrives, and the arrival itself drives the continuation, so one thread can wait on nothing and a hundred in-flight calls cost a hundred small objects rather than a hundred blocked stacks. It also gives the composition a single place for errors — any stage's exception flows down the graph — and a single place for a deadline. The price is that *who runs what* becomes a property of the graph instead of the code's shape, which is where the subtle bugs live: blocking work in a non-async stage runs on the thread that completed the previous one (possibly a Netty event loop or a Kafka callback thread), and blocking work in a default-async stage runs on the common pool, where it starves parallel streams and every other `supplyAsync` in the JVM.

## How it works

**Completion and dependents.** A `CompletableFuture` holds a `volatile Object result` (null while incomplete; an `AltResult` wrapper for `null` values and exceptions) and a `volatile Completion stack` — a Treiber stack of dependent actions. `thenApply(f)` creates a `UniApply` completion and pushes it; if the source is *already* complete it runs `f` immediately on the calling thread instead. When the source completes, `postComplete` pops the stack and runs each dependent — on the completing thread. So the predict question's answer: `parse` runs on the common-pool thread that ran `fetch`, unless `fetch` was already done when `thenApply` was called, in which case it runs on the caller's thread. "It depends" is the correct answer, and the reason to use `thenApplyAsync(f, executor)` whenever `f` must not run on an arbitrary thread. Dependents pushed later run earlier (stack order) — do not rely on registration order.

**Exceptions.** A stage that throws completes exceptionally with a `CompletionException` wrapping the cause. Every `thenApply` downstream is skipped and completes with the same exception; `exceptionally`/`handle`/`whenComplete` receive it (unwrap with `ex.getCause()` when it is a `CompletionException`). `exceptionally` placed *before* the failing stage does nothing for it — placement in the chain is scoping. `join()` rethrows the `CompletionException`; `get()` wraps the cause in `ExecutionException`.

**allOf / anyOf.** `allOf(f1, f2, f3)` completes when all do (exceptionally if any did, after all finish); it returns `Void`, so the idiom is `allOf(...).thenApply(v -> futures.stream().map(CompletableFuture::join).toList())`, where the `join`s are non-blocking because everything is complete. `anyOf` completes with the first result *or* the first exception.

**Timeouts.** `orTimeout` registers a `Timeout` task on the shared `Delayer` `ScheduledThreadPoolExecutor`; if the future completes first the task is cancelled (Java 9+). The underlying work is **not** interrupted — the `Supplier` keeps running on its thread; a timeout only unblocks the waiter.

```mermaid
sequenceDiagram
    participant C as Caller thread
    participant P as ioPool thread
    participant D as Delayer thread
    C->>P: supplyAsync(fetchUser, ioPool)
    C->>C: thenCompose(u -> supplyAsync(fetchOrders(u), ioPool))
    C->>C: thenApply(merge) registered as dependent
    C->>D: orTimeout(2 s) schedules Timeout
    P-->>P: fetchUser completes, postComplete pops stack
    P->>P: fetchOrders submitted to ioPool
    P-->>P: fetchOrders completes, merge runs on this thread
    P-->>D: cancel Timeout
    P-->>C: result visible, join() returns
    Note over C,P: merge ran on the pool thread, not the caller
```

The dependency graph for a fan-out with recovery, as the completions see it:

> [!example] Stage graph: fan-out, combine, recover, deadline
> ![[CompletableFuture — Stage graph- fan-out, combine, recover, deadline.excalidraw]]
> [[CompletableFuture — Stage graph- fan-out, combine, recover, deadline.excalidraw|Open in Excalidraw]] — only fetchLimits has a local fallback; any other failure or the deadline reaches handle

%% excalidraw-spec
{"kind": "graph", "title": "Stage graph: fan-out, combine, recover, deadline", "directed": true, "nodes": [{"id": "u", "label": "supplyAsync fetchUser", "level": 0}, {"id": "o", "label": "supplyAsync fetchOrders", "level": 0}, {"id": "l", "label": "supplyAsync fetchLimits", "level": 0}, {"id": "lx", "label": "exceptionally -> default limits", "level": 1}, {"id": "all", "label": "allOf(u, o, lx)", "level": 2}, {"id": "m", "label": "thenApply merge (joins)", "level": 3}, {"id": "t", "label": "orTimeout 2s", "level": 4}, {"id": "h", "label": "handle -> response or 504", "level": 5}], "edges": [ ["u", "all", ""], ["o", "all", ""], ["l", "lx", "CompletionException"], ["lx", "all", ""], ["all", "m", "Void"], ["m", "t", ""], ["t", "h", "TimeoutException"] ], "highlight_nodes": ["lx", "h"], "caption": "only fetchLimits has a local fallback; any other failure or the deadline reaches handle"}
%%

## Code

```java
import java.util.*;
import java.util.function.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class FutureFacts {
    record User(String id) {}
    record Orders(List<String> ids) {}
    record Limits(long daily) {}
    record Profile(User user, Orders orders, Limits limits) {}

    // a dedicated pool for blocking I/O: never block the common ForkJoinPool
    static final ExecutorService IO = Executors.newFixedThreadPool(16, r -> new Thread(r, "io-" + r.hashCode()));

    static CompletableFuture<Profile> profile(String id, Function<String, User> fetchUser,
                                              Function<User, Orders> fetchOrders, Function<String, Limits> fetchLimits) {
        CompletableFuture<User> user = CompletableFuture.supplyAsync(() -> fetchUser.apply(id), IO);
        CompletableFuture<Orders> orders = user.thenComposeAsync(u -> CompletableFuture.supplyAsync(() -> fetchOrders.apply(u), IO), IO);
        CompletableFuture<Limits> limits = CompletableFuture.supplyAsync(() -> fetchLimits.apply(id), IO)
                .exceptionally(ex -> new Limits(0));                       // local fallback for one branch only
        return CompletableFuture.allOf(user, orders, limits)
                .thenApply(v -> new Profile(user.join(), orders.join(), limits.join()))   // joins are non-blocking here
                .orTimeout(2, TimeUnit.SECONDS);                            // Java 9: fails with TimeoutException
    }

    // fan-out over a list and collect in order
    static <T, R> CompletableFuture<List<R>> mapAll(List<T> items, Function<T, R> f, Executor ex) {
        List<CompletableFuture<R>> fs = items.stream().map(t -> CompletableFuture.supplyAsync(() -> f.apply(t), ex)).toList();
        return CompletableFuture.allOf(fs.toArray(CompletableFuture[]::new))
                .thenApply(v -> fs.stream().map(CompletableFuture::join).toList());
    }

    // handle vs whenComplete vs exceptionally, and unwrapping CompletionException
    static CompletableFuture<String> describe(CompletableFuture<Integer> source) {
        return source
            .whenComplete((v, ex) -> { /* metrics; outcome passes through unchanged */ })
            .handle((v, ex) -> {
                if (ex == null) return "ok:" + v;
                Throwable cause = ex instanceof CompletionException && ex.getCause() != null ? ex.getCause() : ex;
                return "failed:" + cause.getClass().getSimpleName();
            });
    }

    // join vs get: unchecked vs checked, same cause underneath
    static String read(CompletableFuture<String> f) {
        try { return f.get(500, TimeUnit.MILLISECONDS); }                   // ExecutionException wraps the cause
        catch (TimeoutException e) { return "timeout"; }
        catch (ExecutionException e) { return "failed: " + e.getCause(); }
        catch (InterruptedException e) { Thread.currentThread().interrupt(); return "interrupted"; }
    }

    // Spot the bug: blocking inside a default-async stage
    static CompletableFuture<String> slowReport(List<String> ids, Function<String, String> remote) {
        return CompletableFuture.supplyAsync(() -> {                         // common pool, parallelism = cores - 1
            StringBuilder sb = new StringBuilder();
            for (String id : ids) sb.append(remote.apply(id));              // sequential blocking HTTP calls
            return sb.toString();
        });
    }

    // completing by hand: adapt a callback API
    static CompletableFuture<String> fromCallback(Consumer<Consumer<String>> api) {
        CompletableFuture<String> cf = new CompletableFuture<>();
        api.accept(cf::complete);
        return cf.completeOnTimeout("fallback", 1, TimeUnit.SECONDS);       // Java 9: substitute instead of fail
    }
}
```

**Spot the bug:** `slowReport` — a blocking loop on the common pool. In a pod with 4 CPUs the common pool has 3 threads; three concurrent reports stall every parallel stream and every other default-async future in the JVM. Pass `IO` as the executor, and fan out the calls with `mapAll` instead of a loop.

## Performance characteristics

| Aspect | Cost / behaviour | Note |
|---|---|---|
| a stage object | ~32–48 B (`CompletableFuture` + `Completion`) | thousands in flight are cheap; blocked threads are not |
| `thenApply` on a completed source | runs inline on the caller | no thread hop; surprising if the function is slow |
| `thenApply` on an incomplete source | runs on the completing thread | may be an event-loop or callback thread |
| `thenApplyAsync(f)` | task on the common pool (or thread-per-task if parallelism ≤ 1) | a thread hop per stage |
| `thenApplyAsync(f, ex)` | task on `ex` | the deterministic choice |
| `allOf(n)` | O(n) `BiRelay` tree of completions | collect results via `join` after it |
| `orTimeout` | one scheduled task on a shared daemon thread | does not cancel or interrupt the work |
| `join()` / `get()` | parks the calling thread | fine on a virtual thread, bad on Tomcat/event-loop threads |
| `cancel(true)` | completes with `CancellationException` | never interrupts the running supplier |
| exception propagation | each downstream stage completes exceptionally in O(1) | wrapped in `CompletionException`, cause preserved |

## Pitfalls

> [!warning] Common mistakes
> - Blocking in `supplyAsync` with no executor: the common pool has `cores − 1` threads shared by the whole JVM; with ≤ 2 cores every async stage spawns a new platform thread instead.
> - Assuming `thenApply` runs on a known thread; it runs wherever the source completed, or inline. Use `*Async(fn, executor)` for anything heavy or context-sensitive.
> - `exceptionally` before the stage that fails: it only covers what is upstream of it. Put recovery where the failure is, or `handle` at the end.
> - Forgetting that `CompletionException` wraps the cause in `join()` and callbacks, while `get()` wraps it in `ExecutionException`.
> - `allOf(...).join()` then reading results with `get()` and swallowing `InterruptedException`; use `join()` after `allOf` and keep it non-blocking.
> - Expecting `orTimeout` or `cancel` to stop the work: it keeps running; add timeouts on the client (HTTP connect/read) as well.
> - Returning `CompletableFuture<CompletableFuture<T>>` from `thenApply` where `thenCompose` was meant.
> - Losing `ThreadLocal` context (MDC, `SecurityContextHolder`, tenant): the stage thread does not have it; wrap the executor (`TaskDecorator`, Micrometer `ContextSnapshot`).
> - `whenComplete` returning a value you expected to be used: it is ignored; the original outcome passes through. `handle` is the transformer.
> - Fire-and-forget `supplyAsync` without any error stage: the exception sits in the future and is never logged.
> - Using it for CPU parallelism of small tasks: the per-stage overhead and thread hops dominate; a parallel stream or a plain loop is faster.

## How it shows up at work

In a Java 17 Boot 3 service, aggregating a customer view from the customer service, the ledger and an external KYC provider is exactly `profile(...)` above: three calls in flight on a bounded I/O pool, one deadline, a per-branch fallback, and `handle` mapping failures to a `ProblemDetail`. `KafkaTemplate.send` returns a `CompletableFuture<SendResult>` (Spring Kafka 3.x), so a producer that must know whether the broker acknowledged (`acks=all`) does `send(...).whenComplete(...)` rather than blocking — and must not call `join()` on the Kafka callback thread. `@Async` methods can return `CompletableFuture` and Spring completes it from the executor's thread ([[Scheduling & @Async]]); `RestClient` is synchronous, so wrapping it in `supplyAsync(…, ioPool)` is the simple route to parallel calls without moving to `WebClient` ([[HTTP Clients — RestClient, WebClient, RestTemplate]]). Under a pod CPU limit of 1 or 2, the default executor silently becomes thread-per-task — a thread leak that looks like a memory leak in Datadog. On Java 21 with virtual threads, most of this collapses: `join()` on a virtual thread is cheap, and `StructuredTaskScope` ([[Structured Concurrency & Scoped Values]]) gives the same fan-out with cancellation and a stack trace that still makes sense.

## Interview questions

1. **`Future` vs `CompletableFuture`?** `Future` can only block or poll; `CompletableFuture` is composable (`thenApply`, `thenCompose`, `thenCombine`, `allOf`), manually completable, with exception stages and timeouts.
2. **Which executor does `supplyAsync` use by default?** `ForkJoinPool.commonPool()` (parallelism = cores − 1), or a new thread per task when that parallelism is 1.
3. **`thenApply` vs `thenApplyAsync`?** Same thread as the completing stage (or inline if already complete) vs a task on an executor.
4. **`thenApply` vs `thenCompose`?** Map vs flatMap; `thenCompose` takes a function returning a future and flattens it.
5. **`join` vs `get`?** `join` throws unchecked `CompletionException`; `get` throws checked `ExecutionException` and `InterruptedException` and supports a timeout.
6. **`exceptionally` vs `handle` vs `whenComplete`?** Recover from an exception; transform both value and exception; observe without changing the outcome.
7. **How do you wait for many futures and collect results?** `allOf(array)` then `thenApply(v -> list.stream().map(CompletableFuture::join).toList())`.
8. **What does `orTimeout` do to the running task?** Nothing; it completes the future exceptionally and leaves the work running.

## Related

### Prerequisites
- [[Executors & Thread Pools]] — the executor you must pass in
- [[Lambdas & Functional Interfaces]] — `Supplier`, `Function`, `BiFunction` in the API
- [[Exceptions & Error Handling]] — `CompletionException` and `ExecutionException` wrapping

### Builds on this
- [[Virtual Threads]] — blocking becomes cheap, pipelines become plain code
- [[Structured Concurrency & Scoped Values]] — fan-out with cancellation and scoping
- [[Scheduling & @Async]] — `@Async` returning `CompletableFuture`
- [[Spring Kafka Essentials]] — `KafkaTemplate.send` returns one
- [[HTTP Clients — RestClient, WebClient, RestTemplate]] — parallel calls with a synchronous client
- [[Java 8]] and [[Java 9]] — introduction and the timeout/delayed APIs

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw which thread runs each stage of a three-call fan-out on a whiteboard
- [ ] I can explain exception flow and where to place `exceptionally` vs `handle`
- [ ] I can explain the common-pool trap and the ≤ 2 CPU thread-per-task fallback
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which `supplyAsync` calls in our services run without an executor, and what is `availableProcessors()` in those pods?
- [ ] Do we propagate MDC/trace context into our futures, or do the Datadog spans break at the first `thenApplyAsync`?
