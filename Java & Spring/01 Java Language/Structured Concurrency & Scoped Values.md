---
title: "Structured Concurrency & Scoped Values"
type: concept
category: Java Language
tags: [concept, java]
aliases: [StructuredTaskScope, ScopedValue, JEP 505, JEP 506, Project Loom]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Virtual Threads]]", "[[Java 21]]", "[[Java 25]]", "[[Java 26]]", "[[Java 27]]", "[[CompletableFuture]]", "[[Executors & Thread Pools]]", "[[Exceptions & Error Handling]]"]
summary: "Structured concurrency (StructuredTaskScope; preview since Java 21, still preview in 25/26/27 as JEP 505/525/533) makes a group of forked subtasks a single unit with one lifetime, one join point and one cancellation path, so a request's fan-out cannot leak threads or outlive its caller; scoped values (ScopedValue, final in Java 25 as JEP 506) replace ThreadLocal for passing immutable per-request context down a call stack and into those subtasks — both exist because virtual threads make threads cheap enough to use as the unit of concurrency."
created: 2026-11-04
updated: 2026-11-04
---

# Structured Concurrency & Scoped Values

> [!abstract] In one sentence
> Structured concurrency treats forked subtasks like nested blocks — they all finish or get cancelled before the enclosing scope exits — and scoped values give those subtasks and the whole call stack read-only access to per-request context without `ThreadLocal`'s mutability, leaks and copying costs.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A handler forks "fetch customer" and "fetch ledger balance" with `CompletableFuture.supplyAsync`, and the customer call throws after 10 ms. What happens to the ledger call, and what does the thread dump look like while the client waits for the timeout?

## Definition

**Structured concurrency** is a programming model where the lifetime of concurrent subtasks is confined to a lexical scope. The API, `java.util.concurrent.StructuredTaskScope`, lets a task `fork` subtasks, `join` them, and leaves the scope by closing it — which cancels anything still running. It appeared as an incubator in Java 19 (JEP 428) and 20 (JEP 437), a preview in [[Java 21]] (JEP 453), was redesigned in [[Java 25]] (JEP 505, fifth preview: `StructuredTaskScope.open()` with pluggable `Joiner`s), and remains a preview in [[Java 26]] (JEP 525) and [[Java 27]] (JEP 533, where `join()` throws `ExecutionException` and the exception type became a type parameter). It is **not final** in any released JDK: every use needs `--enable-preview`.

A **scoped value** (`java.lang.ScopedValue`, JEP 506, **final in Java 25**; previews 446/464/481/487 in 21–24) is an immutable binding of a value to a key for the dynamic extent of a `run`/`call`, readable by any code on that call stack and automatically inherited by subtasks forked inside a `StructuredTaskScope`. It is the designed replacement for `ThreadLocal` as a context carrier.

## Problem solved

Unstructured concurrency — `ExecutorService.submit`, `CompletableFuture.supplyAsync` — detaches a task from the code that started it. The predict question shows the three failures: the ledger subtask keeps running after the customer subtask fails (wasted work, no cancellation), the exception from one branch does not cancel the other (the client waits for the slowest timeout), and a thread dump shows a worker thread with no visible owner. `StructuredTaskScope` restores the call-tree shape: subtasks are children of the scope's owner, failure or success policy is explicit, the thread dump nests them, and the scope's close guarantees no subtask outlives it.

`ThreadLocal` has three defects as a context carrier: it is mutable from anywhere (a value set deep in a library leaks upward), it has an unbounded lifetime (pooled threads keep stale values, the classic MDC leak), and child threads get a *copy* of each inheritable value (expensive with millions of virtual threads). `ScopedValue` is immutable, bounded by the `run` call, and shared by reference with child subtasks.

## How it works

The owner thread opens a scope and forks subtasks; each runs in a new (by default virtual) thread. `join()` waits for the policy's completion condition; on `close()` any still-running subtask is interrupted and the owner waits for it to finish before leaving. A scope can only be used by its owner thread, and scopes nest like stack frames.

```mermaid
flowchart TD
    open["owner opens scope"] --> f1["fork: customer"]
    open --> f2["fork: ledger"]
    f1 --> j["join with policy"]
    f2 --> j
    j --> ok{"policy satisfied?"}
    ok -->|"all succeeded"| res["read Subtask results"]
    ok -->|"one failed"| cancel["cancel remaining subtasks<br/>(interrupt)"]
    cancel --> rethrow["join throws<br/>cause attached"]
    res --> close["close: no subtask<br/>outlives the scope"]
    rethrow --> close
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Structured Concurrency & Scoped Values — How it works.excalidraw]]
> [[Structured Concurrency & Scoped Values — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Scoped values bind by building a carrier and running a body: `ScopedValue.where(REQUEST_ID, id).run(() -> handle())`. Inside `handle()` and everything it calls, `REQUEST_ID.get()` returns `id`; outside, `get()` throws `NoSuchElementException` and `isBound()` is false. Rebinding inside the extent creates a nested binding that is undone on exit. Subtasks forked in a `StructuredTaskScope` within the extent see the same binding without copying.

The 25 redesign matters for what you say in an interview: in 21 you chose a subclass (`ShutdownOnFailure`, `ShutdownOnSuccess`) and called `throwIfFailed()`; in 25 you call `StructuredTaskScope.open(Joiner.allSuccessfulOrThrow())` (or `anySuccessfulResultOrThrow()`, `awaitAll()`, a custom `Joiner`) and `join()` returns the joiner's result directly.

## Code

Both APIs need `--enable-preview` on 21 (scoped values are final only from 25), so everything here is a snippet. The first block is the Java 21 preview API, the second the Java 25 shape.

```java
// snippet — Java 21 (preview): StructuredTaskScope.ShutdownOnFailure
record Profile(Customer customer, Balance balance) {}

Profile load(String id) throws InterruptedException, ExecutionException {
    try (var scope = new StructuredTaskScope.ShutdownOnFailure()) {
        StructuredTaskScope.Subtask<Customer> c = scope.fork(() -> customers.fetch(id));
        StructuredTaskScope.Subtask<Balance>  b = scope.fork(() -> ledger.balance(id));
        scope.join().throwIfFailed();          // first failure cancels the other fork
        return new Profile(c.get(), b.get());
    }                                          // close(): nothing outlives this block
}
```

```java
// snippet — Java 25 (JEP 505, preview) and ScopedValue (JEP 506, final)
static final ScopedValue<String> TENANT = ScopedValue.newInstance();

Profile load(String id) throws InterruptedException {
    try (var scope = StructuredTaskScope.open(StructuredTaskScope.Joiner.<Object>allSuccessfulOrThrow())) {
        var c = scope.fork(() -> customers.fetch(id));   // inherits TENANT binding
        var b = scope.fork(() -> ledger.balance(id));
        scope.join();                                    // throws FailedException on first failure
        return new Profile(c.get(), b.get());
    }
}

void handle(Request req) {
    ScopedValue.where(TENANT, req.header("X-Tenant"))   // bound for the dynamic extent only
               .run(() -> service.process(req));        // TENANT.get() works anywhere below
}
```

What you *can* compile on 21 without preview is the fallback pattern — a virtual-thread executor whose `close()` joins and a manual cancel of the sibling on failure — which is what structured concurrency formalises.

```java
import java.util.*;
import java.util.concurrent.*;

class ManualStructure {
    record Customer(String id) {}
    record Balance(long paise) {}
    record Profile(Customer customer, Balance balance) {}

    static Profile load(Callable<Customer> fetchCustomer, Callable<Balance> fetchBalance)
            throws InterruptedException, ExecutionException {
        try (ExecutorService ex = Executors.newVirtualThreadPerTaskExecutor()) {
            Future<Customer> c = ex.submit(fetchCustomer);
            Future<Balance> b = ex.submit(fetchBalance);
            try {
                return new Profile(c.get(), b.get());
            } catch (ExecutionException e) {
                c.cancel(true);              // the part StructuredTaskScope does for you
                b.cancel(true);
                throw e;
            }
        }                                    // close() waits for both to finish
    }
}
```

**Spot the bug:** `ScopedValue.where(TENANT, t).run(() -> executor.submit(task))` — the task runs later on a pool thread, outside the dynamic extent, so `TENANT.get()` throws. Scoped values cross only into subtasks forked by a `StructuredTaskScope` (or code that runs inside the `run`).

## Pitfalls

> [!warning] Common mistakes
> - Treating structured concurrency as final. It is a preview in 21 through 27; an interviewer who asks "is it in 21?" expects "preview, under `--enable-preview`, API changed in 25".
> - Using a scope from a thread other than its owner (`WrongThreadException`), or forking after `join()`.
> - Expecting cancellation to stop a subtask that ignores interrupts. Cancellation is `Thread.interrupt()`; blocking JDK calls respond, a CPU loop or a library that swallows `InterruptedException` does not.
> - Rebinding a scoped value as if it were a mutable slot. There is no `set`; you create a nested binding with another `where(...).run(...)`.
> - Reading a scoped value from a thread outside the extent (pool threads, `CompletableFuture` continuations): `NoSuchElementException`.
> - Putting large mutable objects in scoped values: they are shared by reference with subtasks, so they must be immutable or thread-safe.

## Performance notes

Forking a subtask creates a virtual thread (microseconds, a few hundred bytes), so fan-out of ten calls per request is cheap. Scoped value lookup is a short walk of the current bindings with a small cache; it is designed to be faster than `ThreadLocal.get()` for the common case and far cheaper than `InheritableThreadLocal` copying under heavy fan-out. The join point adds one synchronisation per scope, comparable to `CompletableFuture.allOf`.

## How it shows up at work

Today your fan-out code is `CompletableFuture` on a custom executor ([[CompletableFuture]]) and request context rides in MDC and `SecurityContextHolder`, both `ThreadLocal`-based and both needing a `TaskDecorator` to propagate across pools. On Java 21 with virtual threads the practical move is the manual pattern above: a per-request virtual-thread executor in try-with-resources, so no subtask outlives the request. When you move to 25, scoped values become a drop-in for read-only context such as tenant, request id and the parsed JWT claims — Spring Framework 7 and Micrometer context propagation are moving in that direction, but check the release notes of the exact versions before assuming MDC is scoped-value backed. Structured concurrency itself stays behind `--enable-preview`, which most teams will not enable in production; know it for the interview and for reading JDK code.

## Interview questions

1. **What problem does structured concurrency solve?** Subtasks that outlive, fail independently of, or hide from the task that started them; it ties their lifetime to a lexical scope with one join and one cancellation path.
2. **Is it final in Java 21? 25? 27?** No: preview in 21 (JEP 453), redesigned preview in 25 (JEP 505), still preview in 26 (525) and 27 (533).
3. **What is a scoped value and how does it differ from `ThreadLocal`?** An immutable, lexically bounded binding readable down the call stack and inherited by structured subtasks; `ThreadLocal` is mutable, unbounded in lifetime and copied to children.
4. **When did scoped values become final?** Java 25, JEP 506.
5. **What happens when one subtask fails under `allSuccessfulOrThrow`?** The scope cancels (interrupts) the others, `join()` throws with the failure as cause, and `close()` waits for all to finish.
6. **How do you cancel a subtask?** You do not directly; the scope interrupts it, so the subtask must be interruptible.
7. **Why do both features depend on virtual threads?** Forking a thread per subtask and binding context per request only make sense when threads are cheap and numerous.

## Related

### Prerequisites
- [[Virtual Threads]] — the cheap threads both APIs assume
- [[Exceptions & Error Handling]] — `ExecutionException`, interruption, suppressed exceptions

### Builds on this
- [[CompletableFuture]] — the unstructured alternative and how to bound it
- [[Executors & Thread Pools]] — `ExecutorService` as `AutoCloseable` since 19
- [[Java 21]], [[Java 25]], [[Java 26]], [[Java 27]] — the JEP trail

Sources: https://openjdk.org/jeps/453 · https://openjdk.org/jeps/505 · https://openjdk.org/jeps/506 · https://openjdk.org/jeps/525 · https://openjdk.org/jeps/533

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw fork / join / cancel / close for a two-branch fan-out
- [ ] I can state the preview/final status per version without looking
- [ ] I can explain three ways `ThreadLocal` fails that `ScopedValue` fixes
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which request-context values in our services are read-only after the filter chain and could become scoped values on 25?
- [ ] Does our Micrometer/Datadog context propagation already support scoped values, or does it still rely on `ThreadLocal` accessors?
