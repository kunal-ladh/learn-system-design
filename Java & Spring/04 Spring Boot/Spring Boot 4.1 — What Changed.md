---
title: Spring Boot 4.1 — What Changed
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Spring Boot 4.1, Boot 4.1 release notes, InetAddressFilter, RedisListener]
summary: "Spring Boot 4.1 (GA 2026-06-10, Framework 7.0.8) is the feature release on top of 4.0: Spring gRPC 1.1 auto-configuration, InetAddressFilter SSRF mitigation for HTTP clients, Kotlin 2.3, spring.datasource.connection-fetch=lazy, @Async context propagation, management.opentelemetry.enabled as a master switch, OTLP exemplars, @RedisListener auto-configuration, spring.jackson.read.* / write.* feature properties, layertools removed, and Derby, Dynatrace V1 and DevTools LiveReload deprecated — OSS-supported to about July 2027, which makes it the version to land on."
related: ["[[Spring Boot 4.0 — What Changed]]", "[[Spring Boot 3 to 4 Migration]]", "[[HikariCP & Connection Pools]]", "[[Scheduling & @Async]]", "[[Observability — Micrometer & OpenTelemetry]]", "[[HTTP Clients — RestClient, WebClient, RestTemplate]]", "[[Jackson 3 in Spring Boot 4]]"]
priority: medium
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Spring Boot 4.1 — What Changed

> [!abstract] In one sentence
> 4.1 adds no new baseline and no namespace moves — it is the release that fixes the things 4.0 users hit first (lost MDC in `@Async`, pools held for whole transactions, no SSRF guard on `RestClient`, hand-wired gRPC and Redis listeners) and trims the build (`layertools` gone, LiveReload deprecated).

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A `RestClient` takes a user-supplied callback URL. On 4.0 you had to validate the host yourself. What does 4.1 let you configure instead, and at which layer does it reject the call — DNS resolution, TCP connect, or request building?

## Definition

GA 2026-06-10, on Spring Framework 7.0.8, Spring Security 7.0.x, Spring Data 2025.1.x, Spring gRPC 1.1, Kotlin 2.3 baseline. Headline list from the release notes:

| Area | 4.1 change |
|---|---|
| gRPC | Spring gRPC 1.1 auto-configuration: server and client, `@GrpcAdvice` exception handling, observation interceptor for traces/metrics, `ConnectionDetails` for Testcontainers/Compose |
| HTTP clients | `InetAddressFilter` for auto-configured `RestClient`/`WebClient`/`RestTemplate` request factories: reject private, loopback, link-local or listed ranges to mitigate SSRF |
| Data | `spring.datasource.connection-fetch=lazy` wraps the pool in `LazyConnectionDataSourceProxy` |
| Async | `@Async` propagates context (MDC, security, observation) through Micrometer context propagation, no `TaskDecorator` needed |
| Observability | `management.opentelemetry.enabled` master switch; OTLP exemplars (trace ids attached to histogram buckets) |
| Redis | `@RedisListener` auto-configuration via Spring Data Redis message listener containers |
| Jackson | `spring.jackson.read.*` and `spring.jackson.write.*` for `JsonReadFeature`/`JsonWriteFeature` (stream-level features) |
| Build | `layertools` jar mode removed (use `tools` jar mode: `java -Djarmode=tools -jar app.jar extract --layers`) |
| Deprecated | Derby support, Dynatrace V1 metrics export, DevTools LiveReload |
| Kotlin | 2.3 baseline |

OSS support runs to approximately 2027-07-31. Boot 4.2 is expected November 2026 (milestones exist; not GA as of the sources used here).

## Problem solved

Each item closes a gap that Boot 4.0 adopters reported. `@Async` losing the MDC has been a decade-old FAQ answered with a custom `TaskDecorator` in every codebase (your agent onboarding service has `MDCTaskDecorator`); 4.1 makes the default executor propagate. Lazy connection fetch has been a `LazyConnectionDataSourceProxy` bean you declared by hand since Spring 2. SSRF via a user-controlled URL is a standard finding in fintech pen tests, and the only guard was a hand-written host allow-list. gRPC and Redis listeners needed boilerplate containers. And `layertools` duplicated the newer `tools` jar mode.

## How it works

```mermaid
flowchart TD
    r1["RestClient.get().uri(userUrl)"] --> dns["JDK HttpClient resolves host"]
    dns --> f1{"InetAddressFilter<br/>address allowed?"}
    f1 -->|"private / loopback / blocked"| rej["rejected before connect"]
    f1 -->|"public"| tcp["TCP connect, request sent"]
    a1["@Async method call"] --> snap["snapshot MDC, SecurityContext,<br/>Observation (4.1 automatic)"]
    snap --> exec["applicationTaskExecutor"]
    exec --> restore["restore on worker,<br/>clear after"]
    t1["@Transactional begin"] --> lazy{"connection-fetch=lazy?"}
    lazy -->|"yes"| first["borrow at first SQL"]
    lazy -->|"no"| now["borrow at begin"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Boot 4.1 — What Changed — How it works.excalidraw]]
> [[Spring Boot 4.1 — What Changed — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**`InetAddressFilter`.** The filter runs after name resolution and before the socket connects — it needs the resolved `InetAddress` to decide, so the answer to the prediction is "after DNS, before TCP". Configured on the auto-configured request factory (`spring.http.client.*`), it rejects loopback, private (RFC 1918), link-local and any extra CIDR you list, which stops `http://169.254.169.254/` (cloud metadata) and `http://10.x` reach-ins through a callback URL. It does not replace input validation; it is defence in depth at the layer that cannot be bypassed by a DNS rebinding trick, because it sees the final address.

**`@Async` context propagation.** Boot's `applicationTaskExecutor` (`ThreadPoolTaskExecutor` or the virtual-thread `SimpleAsyncTaskExecutor`) is wrapped so that a `ContextSnapshot` is captured at submission and restored on the worker. Everything registered with Micrometer's `ContextRegistry` travels: SLF4J MDC, Micrometer `Observation` (so the async span is a child of the request span), Spring Security's context. Your own `ThreadLocal` needs a `ThreadLocalAccessor` registration.

**Lazy connection fetch.** `LazyConnectionDataSourceProxy` returns a connection *handle* on `getConnection()` and only borrows from Hikari on the first `Statement`. With it, read-only transactions can also be routed (`setReadOnlyDataSource`) and `@Transactional` methods that return early hold nothing ([[HikariCP & Connection Pools]]).

**`management.opentelemetry.enabled`.** One switch for the OTel SDK auto-configuration (resource, tracer, meter, logger providers). With exemplars on, Prometheus/OTLP histograms carry a sample `trace_id` per bucket, so a Datadog latency outlier links to the trace that caused it ([[Observability — Micrometer & OpenTelemetry]]).

## Code

```java
// snippet — Redis pub/sub listener without a hand-built RedisMessageListenerContainer
@Component
class CacheInvalidationListener {
    @RedisListener(topics = "customer.invalidate")        // Boot 4.1 auto-configures the container
    void onInvalidate(String customerId) { cache.evict(customerId); }
}
```

```java
// snippet — @Async keeps the request's MDC and trace in 4.1; the TaskDecorator bean is deleted
@Service
class NotificationService {
    @Async
    public void sendInvitationSms(String agentCode, String mobile) {
        log.info("sending invitation sms");             // correlationId and traceId are present on the worker
        smsClient.send(mobile, template(agentCode));
    }
}
```

```java
// snippet — gRPC: an exception advice, the server-side equivalent of @RestControllerAdvice
@GrpcAdvice
class GrpcErrors {
    @GrpcExceptionHandler(DataNotFoundException.class)
    StatusException notFound(DataNotFoundException e) {
        return Status.NOT_FOUND.withDescription(e.getMessage()).asException();
    }
}
```

## Configuration

```yaml
spring:
  http:
    client:
      inet-address-filter:               # applied to every auto-configured RestClient/WebClient/RestTemplate
        deny-private: true               # 10/8, 172.16/12, 192.168/16
        deny-loopback: true
        deny-link-local: true            # 169.254.0.0/16 — cloud metadata
        denied-ranges: ["100.64.0.0/10"] # CGNAT / internal mesh
  datasource:
    connection-fetch: lazy
  jackson:
    read:
      allow-trailing-comma: false        # JsonReadFeature.*
    write:
      escape-non-ascii: false            # JsonWriteFeature.*
  task:
    execution:
      shutdown:
        await-termination: true
management:
  opentelemetry:
    enabled: true
  otlp:
    metrics:
      export:
        exemplars: true
```

Property names under `inet-address-filter` are the release-note concept; verify the exact keys against the 4.1 reference before copying into a service.

```bash
# layertools is gone: the tools jar mode is the one command for layered images
java -Djarmode=tools -jar app.jar extract --layers --launcher --destination build/extracted
```

## Pitfalls

> [!warning] Common mistakes
> - **Dockerfiles still using `-Djarmode=layertools`.** They fail on 4.1. Switch to `tools extract --layers`; the output layout is slightly different (`application/`, `dependencies/`), so update the `COPY` lines too.
> - **Two context propagators.** If you kept a custom `MDCTaskDecorator` and the 4.1 propagation is on, MDC is restored twice; harmless at best, confusing on clear. Delete the decorator.
> - **`InetAddressFilter` as the only SSRF control.** It filters resolved addresses; a redirect to an internal host is still followed by the client unless redirects are disabled. Validate URLs, disable redirects on callback clients, and filter.
> - **Lazy fetch with code that casts the connection.** `LazyConnectionDataSourceProxy` returns a proxy; native unwrap (`connection.unwrap(PgConnection.class)`) before the first statement throws. Rare, but LOB and COPY code does it.
> - **Deprecated Derby in tests.** Tests that relied on an embedded Derby print warnings now and break in 4.2+; move to H2 or Testcontainers.
> - **Assuming Boot 4.2 facts.** 4.2 is expected November 2026 and not GA in the sources used here; do not quote 4.2 features in an interview as shipped.

## How it shows up at work

Three immediate wins for the agent onboarding service: delete `MDCTaskDecorator` and the custom executor (4.1 propagation), add `connection-fetch` on the ledger service's Postgres (and measure `hikaricp.connections.usage` before/after), and put `InetAddressFilter` on the NSDL/Digio clients where partner-supplied URLs are followed — a pen-test finding closed with configuration. `@RedisListener` replaces the hand-built container the customer service uses for cache invalidation; gRPC matters only if the platform team's gRPC pilot proceeds. Drop the `layertools` Dockerfile stage during the same change.

## What changed in Boot 4

This is the 4.1 delta; the 4.0 baseline is [[Spring Boot 4.0 — What Changed]].

## Interview questions

1. **Name four Boot 4.1 features.** gRPC auto-configuration, `InetAddressFilter`, lazy connection fetch, `@Async` context propagation (also: `@RedisListener`, exemplars, `management.opentelemetry.enabled`).
2. **How does `InetAddressFilter` mitigate SSRF?** It rejects requests whose resolved address is private, loopback, link-local or in denied ranges — after DNS, before connect — so a user-supplied URL cannot reach internal services or cloud metadata.
3. **What did `@Async` context propagation replace?** The custom `TaskDecorator` that copied MDC and security context to the executor thread; 4.1 uses Micrometer context propagation on the default executor.
4. **What does `spring.datasource.connection-fetch=lazy` do?** Auto-configures `LazyConnectionDataSourceProxy`, so a transaction borrows a pooled connection at its first statement rather than at begin.
5. **What was removed and what was deprecated?** Removed: `layertools` jar mode. Deprecated: Derby, Dynatrace V1 exporter, DevTools LiveReload.
6. **Which version should a new migration target and why?** 4.1: 4.0 OSS support ends 2026-12-31, 4.1 runs to about July 2027, and the 4.1 features remove boilerplate you would otherwise write.
7. **What are OTLP exemplars?** Trace-id samples attached to metric histogram buckets, linking a latency bucket to a concrete trace.

## Related
### Prerequisites
- [[Spring Boot 4.0 — What Changed]]
- [[Observability — Micrometer & OpenTelemetry]]
### Builds on this
- [[Spring Boot 3 to 4 Migration]]
- [[HikariCP & Connection Pools]]
- [[Scheduling & @Async]]
- [[HTTP Clients — RestClient, WebClient, RestTemplate]]
- [[Jackson 3 in Spring Boot 4]]
- [[DevTools & Developer Experience]]
### Questions this answers
- [[Spring Boot Internals Interview Questions]]
- [[Spring Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard
- [ ] I can name when NOT to use it
- [ ] I have debugged or configured this in a real service
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Exact property keys for the `InetAddressFilter` configuration in the 4.1 reference (the names above are a reconstruction).
- [ ] Which Dockerfiles in our repos still use `layertools`?

Sources: https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.1-Release-Notes · https://www.infoq.com/news/2026/06/spring-boot-4-1/ · https://www.herodevs.com/blog-posts/spring-boot-versions-eol-dates-and-latest-releases-april-2026
