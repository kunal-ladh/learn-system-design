---
title: "Resilience — @Retryable & @ConcurrencyLimit"
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: ["@Retryable", "@ConcurrencyLimit", "@EnableResilientMethods", RetryTemplate, Spring Retry, Exponential backoff]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Spring AOP & Proxies]]", "[[@Transactional Internals]]", "[[HTTP Clients — RestClient, WebClient, RestTemplate]]", "[[Spring Kafka Error Handling, Retries & DLT]]", "[[Messaging Reliability Patterns]]", "[[Spring Boot 3 to 4 Migration]]"]
summary: "Spring Framework 7 brings retry and concurrency limiting into the core (org.springframework.resilience): @Retryable re-invokes a method on matching exceptions with exponential backoff and jitter, @ConcurrencyLimit bounds concurrent invocations with a semaphore, both as proxy advice enabled by @EnableResilientMethods, and RetryTemplate/RetryPolicy give the same programmatically — replacing the separate Spring Retry project most Boot 3 services depend on, but still without a circuit breaker."
created: 2026-11-04
updated: 2026-11-04
---

# Resilience — @Retryable & @ConcurrencyLimit

> [!abstract] In one sentence
> Framework 7 makes "retry this call three times with backoff" and "never run more than N of these at once" first-party annotations backed by the same AOP proxy machinery as `@Transactional` — with the same self-invocation blind spot, and with the rule that a retry around a transaction must sit *outside* it to get a fresh attempt.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `@Retryable(maxAttempts = 4, delay = 100, multiplier = 2)` — what is the worst-case total wait before the final failure, ignoring jitter? And if the same method is also `@Transactional`, does the second attempt see a clean transaction or the rolled-back-only one from the first attempt?

## Definition

Two annotations in `org.springframework.resilience.annotation`, activated by `@EnableResilientMethods` on a configuration class (Boot 4 does not switch them on by itself — check `spring-boot-autoconfigure` if a later 4.x adds it):

- `@Retryable` — re-invokes the method when it throws an exception matching `includes`/`excludes`/`predicate`; `maxAttempts` (default 3 total), `delay` (default 1000 ms), `multiplier` (exponential factor), `maxDelay`, `jitter`; a `String` variant of each (`delayString = "${ledger.retry.delay}"`) for property placeholders. When attempts are exhausted the last exception is rethrown (wrapped in `RetryException` with the earlier ones suppressed when using the template). Works on reactive return types too (retries the publisher).
- `@ConcurrencyLimit(n)` — a semaphore of `n` permits around the method; callers over the limit block until a permit frees. `1` serialises the method.

The programmatic counterparts live in `org.springframework.core.retry`: `RetryTemplate` with a `RetryPolicy` built fluently (`RetryPolicy.builder().maxAttempts(5).delay(Duration.ofMillis(100)).multiplier(2).maxDelay(Duration.ofSeconds(2)).jitter(Duration.ofMillis(50)).includes(IOException.class).build()`), plus a `RetryListener`.

The pre-7 answer was the separate **Spring Retry** project (`org.springframework.retry`): `@EnableRetry`, `@Retryable(retryFor = …, backoff = @Backoff(...))`, `@Recover` fallback methods, `RetryTemplate` with `RetryPolicy`/`BackOffPolicy`, plus a stateful mode. Framework 7's version is deliberately smaller: no `@Recover`, no stateful retry, no circuit breaker — wrap the call in a `try` for a fallback, and use Resilience4j for circuit breaking.

## Problem solved

Transient failures — a Postgres serialization conflict, a 503 from the card host, a Kafka broker rebalance — succeed on a second try; retrying inline with backoff and jitter is the first line of resilience, and limiting concurrency protects a downstream (or your own pool) from a thundering herd. Having this in the framework avoids a dependency with its own release cycle and proxies that interact oddly with the core ones.

## How it works

```mermaid
flowchart TD
    c["caller -> proxy"] --> r["RetryInterceptor"]
    r --> a["attempt n = 1"]
    a --> inv["invoke target"]
    inv --> ok{"threw?"}
    ok -->|"no"| ret(["return result"])
    ok -->|"yes"| m{"exception matches<br/>includes/excludes/predicate?"}
    m -->|"no"| rethrow(["rethrow immediately"])
    m -->|"yes"| left{"n < maxAttempts?"}
    left -->|"no"| fail(["rethrow last exception"])
    left -->|"yes"| sleep["sleep min(maxDelay,<br/>delay * multiplier^(n-1)) ± jitter"]
    sleep --> a
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Resilience — @Retryable & @ConcurrencyLimit — How it works.excalidraw]]
> [[Resilience — @Retryable & @ConcurrencyLimit — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Backoff arithmetic.** With `delay=100, multiplier=2, maxAttempts=4`: waits of 100, 200, 400 ms between the four attempts, 700 ms total; `maxDelay` caps each wait; `jitter` adds a random ± amount so that ten pods failing together do not retry in lockstep. Full jitter (random between 0 and the computed delay) is the AWS recommendation; Spring's `jitter` is symmetric around the computed delay.

**Interceptor order.** The retry advice is just another interceptor in the proxy chain ([[Spring AOP & Proxies]]). For a `@Transactional` method, the transaction interceptor sits at lowest precedence (innermost) by default, so retry wraps it and each attempt gets a *new* transaction — correct for serialization failures. If you reorder the transaction advice outward (`@EnableTransactionManagement(order = 0)`), retries happen inside one transaction already marked rollback-only and every attempt fails with `UnexpectedRollbackException`.

**Concurrency limit.** `@ConcurrencyLimit` is a `Semaphore` held for the duration of the invocation; on a reactive return type it is held until the publisher completes. It is per JVM — with three pods, `@ConcurrencyLimit(10)` means thirty concurrent calls at the downstream.

## Self-invocation

Both annotations are proxy advice: a call from a sibling method in the same bean is neither retried nor limited. A `@Retryable` on a method that is only ever called from inside its own class is dead code that looks like protection.

## Code

The backoff schedule and the concurrency gate, in plain Java, so you can check the numbers in the predict question.

```java
import java.util.*;
import java.util.concurrent.*;

/** Delay schedule as Framework 7's RetryPolicy computes it (jitter shown symmetric). */
class Backoff {
    static List<Long> schedule(int maxAttempts, long delay, double multiplier, long maxDelay, long jitter, Random rnd) {
        List<Long> waits = new ArrayList<>();
        double d = delay;
        for (int attempt = 1; attempt < maxAttempts; attempt++) {           // no wait after the last attempt
            long base = Math.min((long) d, maxDelay);
            long j = jitter == 0 ? 0 : rnd.nextLong(-jitter, jitter + 1);
            waits.add(Math.max(0, base + j));
            d *= multiplier;
        }
        return waits;
    }
}

/** @ConcurrencyLimit as a semaphore around the invocation; permits are released even on failure. */
class ConcurrencyLimit {
    private final Semaphore permits;
    ConcurrencyLimit(int n) { permits = new Semaphore(n, true); }
    <T> T call(Callable<T> body) throws Exception {
        permits.acquire();
        try { return body.call(); } finally { permits.release(); }
    }
}

class Demo {
    public static void main(String[] args) throws Exception {
        List<Long> w = Backoff.schedule(4, 100, 2.0, 10_000, 0, new Random(1));
        System.out.println("waits " + w + " total " + w.stream().mapToLong(Long::longValue).sum() + " ms");
        System.out.println("with maxDelay=250, jitter=30: " + Backoff.schedule(5, 100, 2.0, 250, 30, new Random(1)));

        ConcurrencyLimit limit = new ConcurrencyLimit(2);
        ExecutorService pool = Executors.newFixedThreadPool(6);
        var inFlight = new java.util.concurrent.atomic.AtomicInteger();
        var peak = new java.util.concurrent.atomic.AtomicInteger();
        List<Future<?>> fs = new ArrayList<>();
        for (int i = 0; i < 6; i++) fs.add(pool.submit(() -> limit.call(() -> {
            int now = inFlight.incrementAndGet(); peak.accumulateAndGet(now, Math::max);
            Thread.sleep(50); inFlight.decrementAndGet(); return null;
        })));
        for (var f : fs) f.get();
        pool.shutdown();
        System.out.println("6 callers, @ConcurrencyLimit(2): peak in flight = " + peak.get());
    }
}
```

The Framework 7 annotations, with the fallback written by hand:

```java
// snippet
@Configuration @EnableResilientMethods
class ResilienceConfig { }

@Service
class CardHostClient {
    @Retryable(includes = { ResourceAccessException.class, HttpServerErrorException.class },
               maxAttempts = 4, delay = 100, multiplier = 2, maxDelay = 1000, jitter = 50)
    @ConcurrencyLimit(20)
    public DebitResponse debit(DebitRequest req) {
        return restClient.post().uri("/v1/debit").body(req).retrieve().body(DebitResponse.class);
    }
}

@Service
class PaymentService {
    public DebitResponse debitWithFallback(DebitRequest req) {
        try { return cardHost.debit(req); }                     // retried + limited through the proxy
        catch (HttpServerErrorException e) { return DebitResponse.deferred(req.id()); }   // the old @Recover
    }
    // programmatic, with the same policy:
    private final RetryTemplate retry = new RetryTemplate(RetryPolicy.builder()
            .maxAttempts(3).delay(Duration.ofMillis(200)).multiplier(2).includes(CannotSerializeTransactionException.class).build());
    public void post(Entry e) throws RetryException { retry.execute(() -> tx.execute(status -> ledger.post(e))); }
}
```

## Configuration

There are no Boot properties for the annotations themselves; use placeholders in the `*String` attributes.

```yaml
ledger:
  retry:
    max-attempts: 4
    delay: 100ms       # @Retryable(delayString = "${ledger.retry.delay}")
```

## What changed in Spring 6 → 7

Everything in this note is new in Framework 7.0: `org.springframework.core.retry` (`RetryTemplate`, `RetryPolicy`, `RetryListener`) and `org.springframework.resilience` (`@Retryable`, `@ConcurrencyLimit`, `@EnableResilientMethods`). Before 7, the same names came from Spring Retry (`spring-retry` + `spring-boot-starter-aop`), which still works on Boot 4 but is now the second choice. Migration from Spring Retry: `@EnableRetry` → `@EnableResilientMethods`, `retryFor` → `includes`, `@Backoff(delay, multiplier, maxDelay)` → attributes on `@Retryable`, `@Recover` → explicit `try/catch` in the caller. Mind the import: both annotations are called `Retryable`.

## Pitfalls

> [!warning] Common mistakes
> - **Retrying non-idempotent calls.** A debit that timed out may have succeeded; retry only with an idempotency key the downstream honours ([[Messaging Reliability Patterns]]).
> - **Retrying everything.** `includes` left empty retries any exception, including `IllegalArgumentException` and 4xx client errors; name the transient ones.
> - **Retry inside the transaction.** Reordered advice or a `RetryTemplate` *inside* a `@Transactional` method retries against a rollback-only transaction.
> - **No `maxDelay`.** `multiplier = 2` with 8 attempts reaches 128× the base delay; combined with a request thread this is a slow-loris on yourself.
> - **`@ConcurrencyLimit` on a request path without a timeout.** Blocked callers hold Tomcat threads; prefer a bulkhead that fails fast, or combine with a client timeout.
> - **Per-JVM limit mistaken for a global one.** Multiply by replica count when sizing against a downstream quota.
> - **Self-invocation**, as always.

## How it shows up at work

Your services use Spring Retry's `@EnableRetry`/`@Retryable` (it is in your own Spring notes) for the card-host and NSDL calls; the Boot 3→4 migration is the moment to swap to the framework annotations and drop `spring-retry`, rewriting each `@Recover` as an explicit fallback. In the ledger, the Postgres serialization-failure retry belongs on a `TransactionTemplate`-wrapped unit, not on the `@Transactional` method with reordered advice. For the S2S callback fan-out, `@ConcurrencyLimit` on the outbound client is a cheap bulkhead per pod — size it against the partner's rate limit divided by replicas.

## Interview questions

1. **What does Framework 7 add for resilience?** `@Retryable` and `@ConcurrencyLimit` (AOP, `@EnableResilientMethods`) plus `RetryTemplate`/`RetryPolicy` in core; no circuit breaker.
2. **Total wait for `maxAttempts=4, delay=100, multiplier=2`?** 100 + 200 + 400 = 700 ms, before jitter and `maxDelay`.
3. **Why jitter?** Correlated failures retry in lockstep otherwise and re-overload the dependency.
4. **How do retries interact with `@Transactional`?** Retry advice is outside the transaction by default, so each attempt is a fresh transaction; inside, every attempt fails.
5. **How do you provide a fallback without `@Recover`?** Catch the final exception in the caller; `@Recover` is Spring Retry only.
6. **Is `@ConcurrencyLimit` cluster-wide?** No, per JVM; it is a bulkhead, not a rate limiter.
7. **When should you not retry?** Non-idempotent operations without an idempotency key, 4xx errors, validation failures, and anything already retried by a lower layer (Kafka producer, HTTP client).

## Related

### Prerequisites
- [[Spring AOP & Proxies]]

### Builds on this
- [[@Transactional Internals]] — advice ordering with retry
- [[HTTP Clients — RestClient, WebClient, RestTemplate]] — the calls you retry
- [[Spring Kafka Error Handling, Retries & DLT]] — the consumer-side equivalent
- [[Messaging Reliability Patterns]] — idempotency keys
- [[Spring Boot 3 to 4 Migration]] — replacing Spring Retry

### Questions it answers
- [[Spring Interview Questions]]
- [[Coding Exercises — Java & Spring]] — RestClient with retries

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
- [ ] Which `@Retryable` methods in the customer service wrap non-idempotent calls, and do those downstreams accept an idempotency key?
- [ ] Does Boot 4.1 or 4.2 auto-enable `@EnableResilientMethods`? Check the release notes before the migration.
