---
title: ThreadLocal & Context Propagation
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [ThreadLocal, MDC, Request context, ScopedValue, Context propagation]
priority: medium
status: not-started
confidence: 1
week: 7
last_reviewed:
next_review:
related: ["[[Threads & Executors]]", "[[CompletableFuture]]", "[[Virtual Threads]]", "[[Java Memory Model & Happens-Before]]", "[[Design a Logging Framework]]"]
summary: "A ThreadLocal gives each thread its own copy of a variable, which is how request id, tenant, locale and security principal travel through a call stack without being parameters — but the copy belongs to the thread, not the request, so on a pooled thread it must be removed in finally and on a hand-off to another thread it must be copied explicitly, or the next request inherits the previous one's identity."
created: 2026-11-04
updated: 2026-11-04
---

# ThreadLocal & Context Propagation

> [!abstract] In one sentence
> `ThreadLocal` is implicit context keyed by the current thread: perfect while one request equals one thread from start to finish, and a leak or a wrong-tenant bug the moment a thread is reused without `remove()` or the work hops to another thread without copying the context across.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A filter sets `TenantContext.set("acme")` and the handler throws before the filter's `remove()` (which the author forgot to put in `finally`). The Tomcat thread goes back to the pool. Which tenant does the next request on that thread see, and what does the audit log say?

## Definition

`ThreadLocal<T>` stores one value per thread in that thread's own `ThreadLocalMap` (a map inside `Thread`, keyed by weak references to the `ThreadLocal` object). `get()`, `set(v)`, `remove()`, and `withInitial(supplier)`. `InheritableThreadLocal` copies the parent's value into a child thread at `Thread` construction — useful for `new Thread`, useless for pools (the pool threads were created long ago). Well-known instances: SLF4J's `MDC` (request id in every log line), Spring's `SecurityContextHolder`, `RequestContextHolder`, `TransactionSynchronizationManager` (the current JDBC connection for `@Transactional`), `LocaleContextHolder`.

Java 21 previews `ScopedValue` (JEP 446, preview; still preview in 22–24, finalised in Java 25): an immutable, lexically scoped binding (`ScopedValue.where(KEY, v).run(task)`) that is inherited by structured-concurrency child tasks and cannot leak because it ends with the scope.

## Problem solved

Threading the request id, tenant and principal through every method signature is noise, and most of the code that needs them (logging, auditing, data-source routing) is cross-cutting. `ThreadLocal` makes them ambient: set once at the edge, read anywhere, cleared at the edge. Spring's entire request-scoped machinery — transactions, security, locale — is built on it, which is why those features silently stop working the moment your code changes threads.

## How it works

```mermaid
sequenceDiagram
    participant F as Filter (edge)
    participant TL as ThreadLocal on thread W1
    participant H as Handler
    participant P as Pool thread W2
    F->>TL: set(requestId, tenant)
    F->>H: proceed()
    H->>TL: get() → tenant acme
    H->>P: executor.submit(task)
    P->>TL: get() on W2 → null (different thread)
    H-->>F: return
    F->>TL: remove() in finally
    Note over F,P: the value lives on W1 only — W2 must receive a copy explicitly
```

Propagation therefore has two halves: **cleanup** at the edge (`try { … } finally { remove(); }`) and **capture-and-restore** at every hand-off (wrap the `Runnable` so it captures the context on the submitting thread and sets/removes it on the executing thread).

## The race

Not an interleaving on shared memory but a reuse-in-time race on a pooled thread — two requests, one thread, one forgotten `remove()`:

```mermaid
sequenceDiagram
    participant T1 as T1 (request A)
    participant S as shared: pool thread W1's ThreadLocal
    participant T2 as T2 (request B, later, same W1)
    T1->>S: set(tenant = acme)
    T1->>S: handler throws, remove() skipped
    Note over S: W1 returns to pool still holding acme
    T2->>S: get() before its own filter ran → acme
    T2->>S: queries routed to acme's schema with B's parameters
    Note over T1,T2: cross-tenant data read — nothing threw
```

## Fix it

```java
import java.util.*;
import java.util.concurrent.*;

final class RequestContext {
    record Ctx(String requestId, String tenant) {}

    private static final ThreadLocal<Ctx> CURRENT = new ThreadLocal<>();

    private RequestContext() {}

    static Optional<Ctx> current() { return Optional.ofNullable(CURRENT.get()); }

    /** Edge: bind for the duration of 'work', always unbind. */
    static <T> T runWith(Ctx ctx, Callable<T> work) throws Exception {
        Ctx previous = CURRENT.get();          // support nesting
        CURRENT.set(ctx);
        try {
            return work.call();
        } finally {
            if (previous == null) CURRENT.remove(); else CURRENT.set(previous);
        }
    }

    /** Hand-off: capture now, restore on the executing thread. */
    static Runnable propagate(Runnable task) {
        Ctx captured = CURRENT.get();
        return () -> {
            Ctx before = CURRENT.get();
            if (captured == null) CURRENT.remove(); else CURRENT.set(captured);
            try {
                task.run();
            } finally {
                if (before == null) CURRENT.remove(); else CURRENT.set(before);
            }
        };
    }
}

class ContextExecutor implements Executor {
    private final Executor delegate;
    ContextExecutor(Executor delegate) { this.delegate = delegate; }
    @Override public void execute(Runnable r) { delegate.execute(RequestContext.propagate(r)); }
}
```

**Time** O(1) per get/set · **Space** one entry per live thread. `runWith` makes the forgotten-`remove` bug impossible by construction; `ContextExecutor` makes every submit carry the context, which is exactly what Spring's `TaskDecorator` and Micrometer's `ContextExecutorService` do.

## Java example

MDC-style logging context plus a pitfall-free `withInitial` for a per-thread, non-thread-safe helper (the classic legitimate use: `SimpleDateFormat`, or a reusable buffer).

```java
import java.util.*;
import java.text.*;

class LogContext {
    private static final ThreadLocal<Map<String, String>> MDC =
            ThreadLocal.withInitial(HashMap::new);

    static void put(String k, String v) { MDC.get().put(k, v); }
    static String format(String msg) { return MDC.get() + " " + msg; }
    static void clear() { MDC.remove(); }      // remove, not get().clear(): frees the map
}

class Formats {
    // SimpleDateFormat is not thread-safe; one per thread is the standard workaround
    private static final ThreadLocal<SimpleDateFormat> ISO =
            ThreadLocal.withInitial(() -> new SimpleDateFormat("yyyy-MM-dd'T'HH:mm:ss"));

    static String iso(Date d) { return ISO.get().format(d); }
    // Java 8+: prefer the immutable, thread-safe DateTimeFormatter and drop the ThreadLocal
}
```

**Time** O(1) · **Space** one map / formatter per thread. On a platform-thread pool that is cheap; on a million virtual threads it is a million maps — the reason JEP 446 exists.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Ambient context without parameter threading | Invisible coupling: a method's behaviour depends on who set what, where |
| Per-thread instances of non-thread-safe helpers | Memory per thread; with virtual threads, per *task* |
| Spring's request/transaction/security scopes work "for free" | They silently break on `@Async`, `CompletableFuture`, parallel streams, Kafka hand-offs |
| Zero contention: nothing is shared | Leaks on pooled threads: wrong tenant, retained large objects, classloader leaks on redeploy |

## Pitfalls

> [!warning] Common mistakes
> - **`set` without `finally { remove() }`.** The reuse race above. Also a memory leak: the value is retained as long as the thread lives.
> - **`InheritableThreadLocal` with a pool.** Children inherit at thread creation, pool threads were created at startup; you inherit whatever was set then, or nothing.
> - **Parallel streams.** `list.parallelStream()` runs on the common pool: the `SecurityContext` and MDC are absent in the worker lambdas.
> - **`@Transactional` across threads.** The connection is bound to the calling thread; work on another thread runs outside the transaction (and holds another HikariCP connection, which can deadlock the pool).
> - **Large objects in a `ThreadLocal` on virtual threads.** Each virtual thread gets its own copy; caches belong in a shared structure, not a thread-local.
> - **Static `ThreadLocal` in a library loaded by a web app classloader.** Classic Tomcat redeploy leak.

## How it shows up in Spring Boot services

- `MDC.put("requestId", …)` in a `OncePerRequestFilter`, `MDC.clear()` in `finally`; every log line in that request carries it. For `@Async`, set a `TaskDecorator` on the `ThreadPoolTaskExecutor` that copies `MDC.getCopyOfContextMap()` and the `SecurityContext`.
- Kafka: the listener thread has no request; set MDC from record headers (`traceparent`, your request id) at the top of the listener and clear at the end. Spring Kafka's observation support with Micrometer Tracing does this for traces automatically.
- `SecurityContextHolder` strategy `MODE_INHERITABLETHREADLOCAL` is a trap with pools; prefer `DelegatingSecurityContextExecutor` or Micrometer context-propagation.
- `spring.threads.virtual.enabled=true`: one virtual thread per request means `ThreadLocal` works as before for the request itself, but now each hand-off creates a new virtual thread, so propagation must be explicit everywhere. Boot 3.2+ and Micrometer's `context-propagation` library cover the framework's own hand-offs; your own `Executors.newVirtualThreadPerTaskExecutor()` needs the wrapper above. JDK 21's `ScopedValue` is preview — do not propose it as production in an interview, mention it as the direction.

## Interview script

"Request id and tenant are set once at the boundary in a filter and cleared in `finally`; the domain classes read them through a small `RequestContext` facade rather than passing them everywhere. Any time I hand work to another thread — the notification executor, the audit writer — I wrap the task so the context is captured on submit and restored on run, because a `ThreadLocal` belongs to the thread, not the request. Logging uses the same mechanism via MDC." Checked: you know the cleanup rule, the hand-off rule, and that Spring scopes depend on it. Follow-ups: "What happens on a pooled thread without `remove`?", "How do you get the context into an `@Async` method?", "Why is `InheritableThreadLocal` not the answer?"

## Spot the bug

```java
// snippet
public void doFilter(req, res, chain) {
    TenantContext.set(resolveTenant(req));
    chain.doFilter(req, res);
    TenantContext.clear();                 // bug: skipped when doFilter throws
}
// and later, in a service:
CompletableFuture.runAsync(() -> audit.write(TenantContext.get()));   // bug: null on the pool thread
```

Fix: `try { chain.doFilter(req, res); } finally { TenantContext.clear(); }`, and `runAsync(RequestContext.propagate(() -> …), executor)` or a `TaskDecorator` on the executor.

## Related

### Prerequisites
- [[Threads & Executors]] — why pooled threads are reused

### Builds on this
- [[CompletableFuture]] — callbacks on unknown threads lose the context
- [[Virtual Threads]] — thread-per-task changes the cost model of `ThreadLocal`

### Problems that use it
- [[Design a Logging Framework]]
- [[Design a Notification System]]
- [[Design a Job Scheduler]]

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
- [ ] Which filters in my services set a `ThreadLocal` and clear it outside a `finally`?
- [ ] Does my `@Async` executor have a `TaskDecorator` that copies MDC and the security context, and do the Kafka listeners set MDC from headers?
