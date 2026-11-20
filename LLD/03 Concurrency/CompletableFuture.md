---
title: CompletableFuture
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [CompletionStage, Async composition, Fan-out fan-in, Future chaining]
priority: medium
status: not-started
confidence: 1
week: 7
last_reviewed:
next_review:
related: ["[[Threads & Executors]]", "[[Virtual Threads]]", "[[ThreadLocal & Context Propagation]]", "[[Blocking Queues & Producer-Consumer]]", "[[Design a Notification System]]", "[[Design a Food Ordering System]]"]
summary: "CompletableFuture is a Future you can complete by hand and chain with callbacks — thenApply, thenCompose, thenCombine, allOf, exceptionally, orTimeout — so a fan-out to three services, a timeout and a fallback become one expression that never blocks a pool thread; the traps are the default common pool, callbacks that run on an unknown thread, and exceptions that vanish if nobody joins."
created: 2026-11-04
updated: 2026-11-04
---

# CompletableFuture

> [!abstract] In one sentence
> Describe the dependency graph of asynchronous steps as a chain of stages and let the framework run each stage when its inputs complete, so threads are only ever busy, never waiting — and always say which executor runs each stage, because the default is a tiny shared pool that one blocking call can starve.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `cf.thenApply(parse).exceptionally(fallback).thenApply(enrich)` — `enrich` throws. Does `fallback` run? Where does the exception go if nobody calls `join()`?

## Definition

`CompletableFuture<T>` implements `Future<T>` and `CompletionStage<T>`. It is completed either by the task given to `supplyAsync`/`runAsync` or explicitly by `complete(value)`/`completeExceptionally(ex)`. Transformations: `thenApply` (map), `thenCompose` (flatMap — the next step returns a future), `thenCombine` (zip two), `thenAccept`/`thenRun` (terminal side effects). Combinators: `allOf`, `anyOf`. Errors: `exceptionally`, `handle` (both result and error), `whenComplete` (observe only). Since Java 9: `orTimeout`, `completeOnTimeout`, `delayedExecutor`. Each `*Async` variant takes an `Executor`; without one it uses `ForkJoinPool.commonPool()`, which has `cores − 1` threads and is shared by every parallel stream and async call in the JVM.

Non-async methods run the callback **on the thread that completes the previous stage** — or on the caller's thread if the stage is already done — which is why "which thread am I on" is undefined unless you pass an executor.

## Problem solved

A request that must call three services and merge the results takes `t1 + t2 + t3` sequentially and `max(t1, t2, t3)` in parallel. With plain `Future`s you parallelise but then block a thread on each `get()`; with `CompletableFuture` the merge runs as a callback and no thread waits. The same API gives timeouts and fallbacks as stages, so partial failure ("show the order without the recommendations") is a line of code rather than a try/catch pyramid.

## How it works

```mermaid
flowchart LR
    s(["request"])
    a["supplyAsync(user, ioPool)"]
    b["supplyAsync(orders, ioPool)"]
    c["supplyAsync(offers, ioPool)<br/>.orTimeout(200ms)<br/>.exceptionally(empty)"]
    j["allOf(a, b, c)"]
    m["thenApply: merge into view"]
    r(["response"])
    s --> a
    s --> b
    s --> c
    a --> j
    b --> j
    c --> j
    j --> m --> r
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[CompletableFuture — How it works.excalidraw]]
> [[CompletableFuture — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Reading the graph: three stages start together on an I/O pool; the offers stage has its own timeout and fallback so it can never delay or fail the whole; `allOf` completes when all three do; the merge runs on whichever thread completed last. No stage blocks.

## The race

Fan-out with a shared mutable collector — the same `ArrayList` bug as in [[Threads & Executors]], now hidden inside callbacks that run on unknown threads:

```mermaid
sequenceDiagram
    participant T1 as T1 (callback of f1)
    participant S as shared: results = ArrayList
    participant T2 as T2 (callback of f2)
    T1->>S: thenAccept: results.add(r1) → read size 0
    T2->>S: thenAccept: results.add(r2) → read size 0
    T1->>S: elements[0] = r1, size = 1
    T2->>S: elements[0] = r2, size = 1
    Note over T1,T2: allOf completes — results has one element, no error anywhere
```

## Fix it

Keep results inside the futures and read them after `allOf` — no shared collector, no lock.

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.stream.*;

class FanOut {
    private final ExecutorService io;

    FanOut(ExecutorService io) { this.io = io; }

    List<String> fetchAll(List<String> ids) {
        List<CompletableFuture<String>> futures = ids.stream()
                .map(id -> CompletableFuture.supplyAsync(() -> load(id), io)
                        .orTimeout(500, TimeUnit.MILLISECONDS)
                        .exceptionally(ex -> "fallback-" + id))     // per-item fallback
                .collect(Collectors.toList());

        return CompletableFuture.allOf(futures.toArray(new CompletableFuture[0]))
                .thenApply(v -> futures.stream()
                        .map(CompletableFuture::join)                // all done: join is immediate
                        .collect(Collectors.toList()))
                .join();                                             // the only blocking point
    }

    private String load(String id) { return "row-" + id; }
}
```

**Time** wall-clock max over items · **Space** O(n) futures. `join()` after `allOf` cannot block on work: every element is already complete, so it is only unwrapping.

## Java example

A realistic composition: look up the user, then (depending on the user) fetch orders — `thenCompose` because the second call returns a future — combined with an independent offers call that has a timeout and fallback, merged with `thenCombine`, with one `handle` at the end for observability.

```java
import java.util.*;
import java.util.concurrent.*;

record User(String id, String tier) {}
record Offers(List<String> codes) {}
record View(User user, List<String> orders, Offers offers) {}

class OrderView {
    private final Executor io;

    OrderView(Executor io) { this.io = io; }

    CompletableFuture<View> build(String userId) {
        CompletableFuture<User> user = CompletableFuture.supplyAsync(() -> loadUser(userId), io);

        CompletableFuture<List<String>> orders =
                user.thenComposeAsync(u -> loadOrders(u), io);       // dependent call: compose

        CompletableFuture<Offers> offers =
                CompletableFuture.supplyAsync(() -> loadOffers(userId), io)
                        .completeOnTimeout(new Offers(List.of()), 200, TimeUnit.MILLISECONDS)
                        .exceptionally(ex -> new Offers(List.of())); // degrade, never fail

        return user.thenCombine(orders, Map::entry)                 // zip independent results
                   .thenCombine(offers, (uo, of) -> new View(uo.getKey(), uo.getValue(), of))
                   .whenComplete((v, ex) -> { if (ex != null) log(ex); });
    }

    private User loadUser(String id) { return new User(id, "gold"); }
    private CompletableFuture<List<String>> loadOrders(User u) {
        return CompletableFuture.supplyAsync(() -> List.of("o1", "o2"), io);
    }
    private Offers loadOffers(String id) { return new Offers(List.of("WELCOME10")); }
    private void log(Throwable t) { }
}
```

**Time** `t_user + t_orders` on the critical path, offers in parallel · **Space** O(1) futures. `whenComplete` observes without changing the outcome; `handle` would let you convert the exception to a value.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| No thread blocks while waiting for I/O | Stack traces are useless; debugging needs correlation ids |
| Timeouts and fallbacks as composable stages | The thread a callback runs on is undefined unless you pass an executor |
| Fan-out/fan-in in a few lines | `ThreadLocal` context (MDC, security) is lost across stages ([[ThreadLocal & Context Propagation]]) |
| Exceptions propagate through the chain | An unjoined chain swallows them; `CompletionException` wrapping is confusing |

## Pitfalls

> [!warning] Common mistakes
> - **Blocking I/O on `commonPool`.** `supplyAsync(() -> jdbcCall())` without an executor blocks one of `cores − 1` shared threads; a few concurrent requests stall every parallel stream in the JVM. Always pass an I/O executor.
> - **`exceptionally` placed too early.** It only catches failures *upstream* of it. Put it last, or per branch where you want a branch-local fallback.
> - **`get()` / `join()` inside a callback** that runs on the same pool as the awaited future: pool-within-pool deadlock.
> - **`thenApply` with a function returning a future.** You get `CompletableFuture<CompletableFuture<T>>`; use `thenCompose`.
> - **Not completing on all paths.** A hand-completed future that is never completed leaks every waiter. Use `orTimeout`.
> - **Ignoring interruption/cancellation.** `cancel(true)` does not interrupt the running task; it only completes the future exceptionally.

## How it shows up in Spring Boot services

- `@Async` methods may return `CompletableFuture<T>`; Spring completes it on the `applicationTaskExecutor`. Use `thenCombine` in the controller to merge several.
- `WebClient` / `RestClient` with `.toFuture()` or the reactive path: the composition idioms are the same; `CompletableFuture` is the bridge between blocking code and reactive clients.
- Kafka `KafkaTemplate.send` returns a `CompletableFuture<SendResult>` (Spring Kafka 3.x); `.whenComplete` is where you log or compensate on failure. Do not `join()` it on the listener thread for every record unless you need synchronous acks.
- Lettuce (Redis) exposes `RedisFuture`, a `CompletionStage`; pipelining several `GET`s and combining them with `allOf` is the pattern for batch lookups.
- MDC and `SecurityContext` do not follow callbacks: use a `TaskDecorator` or Micrometer's context-propagation ([[ThreadLocal & Context Propagation]]).
- `spring.threads.virtual.enabled=true`: with virtual threads, plain blocking code in a virtual thread per request achieves what `CompletableFuture` chains achieve, with readable stack traces. Keep `CompletableFuture` for genuine fan-out; drop it for "async for the sake of not blocking" ([[Virtual Threads]]).

## Interview script

"The notification service fans out to SMS, email and push. Each channel is a `CompletableFuture` on an I/O executor with its own timeout and fallback, `allOf` joins them, and the aggregate result records per-channel success. Nothing blocks a thread while waiting on a provider, and one slow provider cannot delay the others past its timeout. I would name the executor explicitly rather than use the common pool." Checked: you know the common-pool trap, you use `thenCompose` for dependent calls, you place error handling correctly, and you know what is lost (context, stack traces). Follow-ups: "How do you propagate the request id?", "What if one channel must succeed before another?" (compose), "Would virtual threads change this?"

## Spot the bug

```java
// snippet
CompletableFuture<Price> price = CompletableFuture.supplyAsync(() -> pricingClient.get(sku));  // bug 1: commonPool + blocking I/O
CompletableFuture<Stock> stock = CompletableFuture.supplyAsync(() -> stockClient.get(sku));
Price p = price.get();            // bug 2: no timeout; bug 3: blocks the request thread serially
Stock s = stock.get();
return new Quote(p, s);
```

Fix: pass an I/O executor to both, `price.thenCombine(stock, Quote::new).orTimeout(300, MILLISECONDS)`, and either return the future or `join()` once at the boundary.

## Related

### Prerequisites
- [[Threads & Executors]] — the executor each stage runs on

### Builds on this
- [[Virtual Threads]] — the alternative that keeps blocking style
- [[ThreadLocal & Context Propagation]] — carrying MDC across stages
- [[Blocking Queues & Producer-Consumer]] — when the work is a stream, not a request

### Problems that use it
- [[Design a Notification System]]
- [[Design a Food Ordering System]]
- [[Design a Cab Booking System]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard
- [ ] I can name when NOT to use it
- [ ] I have solved three problems with it without hints
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which `supplyAsync` calls in my services run without an explicit executor, and what else shares the common pool with them?
- [ ] How many `.get()` calls without a timeout exist on my request paths?
