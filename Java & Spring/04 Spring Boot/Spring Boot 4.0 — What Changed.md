---
title: Spring Boot 4.0 — What Changed
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Spring Boot 4, Boot 4.0 release notes, Spring Framework 7]
summary: "Spring Boot 4.0 (GA 2025-11-20, Spring Framework 7.0) is a platform reset without a namespace change: Java 17 baseline, Jakarta EE 11, Jackson 3 under tools.jackson with a spring-boot-jackson2 bridge, the auto-configure monolith split into per-technology modules and starters, JSpecify null-safety, every 3.x deprecation removed, spring-boot-starter-opentelemetry, Spring Security 7, and Framework 7's API versioning, HTTP interface client registration and built-in resilience annotations — supported in OSS until 2026-12-31."
related: ["[[Spring Boot 4.1 — What Changed]]", "[[Spring Boot 3 to 4 Migration]]", "[[Jackson 3 in Spring Boot 4]]", "[[Starters & Boot 4 Modularisation]]", "[[Null Safety with JSpecify]]", "[[HTTP Interface Clients & API Versioning]]", "[[Resilience — @Retryable & @ConcurrencyLimit]]"]
priority: high
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Spring Boot 4.0 — What Changed

> [!abstract] In one sentence
> Boot 4.0 is the release that pays down a decade of structure — one giant auto-configure jar, Jackson 2's mutable `ObjectMapper`, nullability by convention, deprecated APIs kept alive — and in exchange hands you a modular classpath, Jackson 3, JSpecify, OTLP out of the box and Framework 7's versioning, HTTP clients and resilience without Spring Retry or Resilience4j.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> In Boot 3, adding `flyway-core` to the classpath ran migrations at startup. In Boot 4 the same dependency does nothing. What structural change explains it, and what is the one-line fix?

## Definition

Released 2025-11-20 together with Spring Framework 7.0, Spring Security 7.0, Spring Data 2025.1, Spring Kafka 4.0, Spring Integration 7, Spring Batch 6, Spring Session 4 and Spring Cloud 2025.1. Baselines: Java 17 (21+ recommended), Jakarta EE 11 (Servlet 6.1, Bean Validation 3.1, JPA 3.2), Kotlin 2.2, Gradle 8.14+/9, Maven 3.6.3+, Tomcat 11, Jetty 12.1, Undertow dropped, Hibernate ORM 7, Jackson 3.0, Micrometer 1.16 / Tracing 1.6.

| Theme | What changed |
|---|---|
| Classpath | `spring-boot-autoconfigure` and `spring-boot-actuator-autoconfigure` split into ~70 technology modules (`spring-boot-kafka`, `spring-boot-webmvc`, `spring-boot-jackson`, `spring-boot-data-jpa`, …); starters pull the module + library; `spring-boot-autoconfigure-classic` restores the monolith as a crutch |
| JSON | Jackson 3 (`tools.jackson.*`, `JsonMapper`, immutable mapper, changed defaults); `spring-boot-jackson2` for compatibility |
| Null-safety | JSpecify `@NullMarked` on Framework and Boot APIs; `org.springframework.lang.Nullable` deprecated |
| Removals | all 3.x deprecations: `@MockBean`, Undertow, Security's `.and()`/`antMatchers`, `spring.factories` leftovers, older property names |
| Observability | `spring-boot-starter-opentelemetry` (OTLP for metrics, traces, logs); `management.tracing.export.enabled` |
| Web | Framework 7 API versioning, `@ImportHttpServices` for HTTP interface clients, `RestTestClient`, `ProblemDetail` refinements |
| Resilience | `@Retryable`, `@ConcurrencyLimit`, `@EnableResilientMethods` in Framework core (no Spring Retry) |
| Container | `BeanRegistrar` programmatic registration, Spring Data AOT repositories, GraalVM/AOT improvements |
| Build | Gradle 9, Maven plugin tweaks; layertools still present (removed in 4.1) |

## Problem solved

Three structural debts. **One jar for everything** meant every service loaded condition metadata for 150 technologies it did not use, and that any library on the classpath could trigger behaviour nobody asked for (the prediction: `flyway-core` ran because the monolith contained `FlywayAutoConfiguration`; now that class lives in `spring-boot-flyway`, so the fix is `spring-boot-starter-flyway`). **Jackson 2** had a mutable, thread-unsafe-to-configure `ObjectMapper` and 2010-era defaults (timestamps for dates, fail on unknown properties). **Nullability** was documentation, not a contract, so IDEs and NullAway could not check it. Boot 4 fixes each with a breaking change, and keeps the migration survivable with bridges (`-classic`, `jackson2`) that you remove once clean.

## How it works

```mermaid
flowchart LR
    subgraph sg1["Boot 3.x"]
        m1["spring-boot-autoconfigure<br/>one jar, ~150 auto-configs"]
        m2["spring-boot-actuator-autoconfigure"]
        j2["jackson-databind 2.x<br/>com.fasterxml.jackson"]
    end
    subgraph sg2["Boot 4.0"]
        k1["spring-boot-kafka"]
        k2["spring-boot-webmvc"]
        k3["spring-boot-flyway"]
        k4["actuator health/metrics<br/>inside each module"]
        j3["jackson-databind 3.x<br/>tools.jackson"]
        jb["spring-boot-jackson2 bridge"]
    end
    m1 -->|"split"| k1
    m1 -->|"split"| k2
    m1 -->|"split"| k3
    m2 -->|"split into each module"| k4
    j2 -->|"replaced"| j3
    j2 -.->|"kept for old libraries"| jb
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Boot 4.0 — What Changed — How it works.excalidraw]]
> [[Spring Boot 4.0 — What Changed — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Modules and starters.** `spring-boot-starter-kafka` now exists (3.x had none) and brings `spring-kafka` + `spring-boot-kafka`; the auto-configuration class moved to `org.springframework.boot.kafka.autoconfigure.KafkaAutoConfiguration`. Each module carries its own `AutoConfiguration.imports`, its own `ConfigurationProperties`, and its own actuator contributions (health, metrics) — the mechanism in [[How Auto-Configuration Works]] is unchanged ([[Starters & Boot 4 Modularisation]]).

**Jackson 3.** `JsonMapper` built once from `JsonMapper.builder()`; Boot's `JsonMapperBuilderCustomizer` beans contribute; `JacksonException` is unchecked; dates serialize as ISO-8601 by default; unknown properties are ignored by default. Annotations stay in `com.fasterxml.jackson.annotation` ([[Jackson 3 in Spring Boot 4]]).

**JSpecify.** Framework and Boot packages are `@NullMarked`; parameters and returns are non-null unless `@Nullable`. Your code is unaffected until you adopt NullAway or the IDE's inspection, at which point you get a real audit ([[Null Safety with JSpecify]]).

**Framework 7 features Boot auto-configures.** API versioning: `spring.mvc.apiversion.use.header=X-API-Version` (or path segment/query/media-type) plus `@GetMapping(version = "1.0")`, with deprecation hints. HTTP interface clients: `@ImportHttpServices(group = "iam", types = ...)` with per-group `RestClient` customisation — replaces the manual `HttpServiceProxyFactory` from your guide ([[HTTP Interface Clients & API Versioning]]). Resilience: `@EnableResilientMethods` + `@Retryable(maxAttempts, delay, multiplier)` and `@ConcurrencyLimit(n)` as AOP advice on any bean, with a `RetryTemplate` for programmatic use ([[Resilience — @Retryable & @ConcurrencyLimit]]). Testing: `RestTestClient` (fluent, like `WebTestClient` without WebFlux) auto-configured for `@SpringBootTest` with a port.

**Observability.** `spring-boot-starter-opentelemetry` bundles Micrometer's OTLP registry, Micrometer Tracing with the OTel bridge and the OTel logback appender: `management.otlp.*` endpoints for all three signals in one dependency ([[Observability — Micrometer & OpenTelemetry]]).

## Code

```java
// snippet — API versioning: two versions of one endpoint, header-selected
@RestController
@RequestMapping("/accounts")
class AccountController {
    @GetMapping(path = "/{id}", version = "1.0")
    AccountV1 v1(@PathVariable String id) { /* ... */ return null; }

    @GetMapping(path = "/{id}", version = "2.0")
    AccountV2 v2(@PathVariable String id) { /* ... */ return null; }
}
// application.yml: spring.mvc.apiversion.use.header: X-API-Version ; spring.mvc.apiversion.default: "1.0"
```

```java
// snippet — resilience without Spring Retry or Resilience4j (Framework 7)
@Configuration
@EnableResilientMethods
class ResilienceConfig { }

@Service
class NsdlClientService {
    @Retryable(maxAttempts = 3, delay = 500, multiplier = 2, includes = IOException.class)
    @ConcurrencyLimit(20)                       // bulkhead: at most 20 concurrent callers into NSDL
    CustomerDetails fetch(String mobile) { /* RestClient call */ return null; }
}
```

```java
// snippet — BeanRegistrar: programmatic registration that AOT understands (replaces BeanDefinitionRegistryPostProcessor hacks)
class TenantClientsRegistrar implements BeanRegistrar {
    @Override
    public void register(BeanRegistry registry, Environment env) {
        for (String tenant : env.getProperty("tenants", String[].class, new String[0])) {
            registry.registerBean(tenant + "Client", TenantClient.class, spec -> spec.supplier(ctx -> new TenantClient(tenant)));
        }
    }
}
// @Configuration @Import(TenantClientsRegistrar.class)
```

## Configuration

```yaml
spring:
  mvc:
    apiversion:
      use:
        header: X-API-Version
      default: "1.0"
  jackson:
    default-property-inclusion: non_null
management:
  otlp:
    tracing:
      export:
        endpoint: http://datadog-agent.monitoring:4318/v1/traces
    metrics:
      export:
        url: http://datadog-agent.monitoring:4318/v1/metrics
  tracing:
    export:
      enabled: true            # renamed from management.tracing.enabled
    sampling:
      probability: 0.1
```

```xml
<!-- migration crutches: both exist precisely so you can delete them later -->
<dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-autoconfigure-classic</artifactId></dependency>
<dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-jackson2</artifactId></dependency>
```

## Pitfalls

> [!warning] Common mistakes
> - **Treating `spring-boot-autoconfigure-classic` as the fix.** It restores the monolith and hides the missing starters; use it to get green, then remove it and add the modules the build reveals.
> - **Jackson 3 defaults silently changing payloads.** `FAIL_ON_UNKNOWN_PROPERTIES` off, dates as strings: usually harmless, but a consumer parsing epoch millis from your events will break. Pin via `spring.jackson.*` and diff payloads.
> - **Undertow.** Removed outright; `spring-boot-starter-undertow` does not exist. Tomcat or Jetty.
> - **`@MockBean` everywhere in tests.** Removed; the rename is mechanical but touches every test class ([[Spring Boot Testing]]).
> - **Assuming virtual threads or `RestTemplate` removal.** Neither happened; virtual threads are still `spring.threads.virtual.enabled`, `RestTemplate` is maintenance mode.
> - **`management.tracing.enabled`.** Renamed to `management.tracing.export.enabled`; the old key is ignored, not an error, so tracing silently continues or stops depending on defaults.
> - **Auto-configuration public members.** Public methods on auto-configuration classes were removed; code that subclassed or called them breaks.

## How it shows up at work

The agent onboarding migration guide was written for exactly this release; its real wins — HTTP interface clients with sane timeouts, OTLP in one starter, resilience annotations — are all here, and two of them no longer need third-party libraries: `@Retryable`/`@ConcurrencyLimit` from Framework 7 cover the retry and bulkhead cases the guide planned with Resilience4j (circuit breaking still needs Resilience4j). API versioning matters for the public `/public/wb/v1/...` routes that mobile clients pin: header versioning lets you ship `2.0` of an endpoint without a new path. Because 4.0's OSS support ends 2026-12-31, the practical target is 4.1 ([[Spring Boot 4.1 — What Changed]]).

## What changed in Boot 4

This note is that section. For the follow-on release see [[Spring Boot 4.1 — What Changed]]; for the upgrade procedure see [[Spring Boot 3 to 4 Migration]].

## Interview questions

1. **Give the three biggest changes in Boot 4.0.** Modularised auto-configuration and starters; Jackson 3; removal of all 3.x deprecations (with Framework 7's JSpecify, API versioning and resilience as the new features).
2. **Why does a raw library no longer auto-configure?** Its auto-configuration class now lives in a separate `spring-boot-<tech>` module that only the starter pulls in.
3. **What is the Java baseline?** 17; 21 or 25 recommended. Not 21 as commonly claimed.
4. **How do Jackson 2 and 3 coexist?** Different packages (`com.fasterxml` vs `tools.jackson`) and artefacts; `spring-boot-jackson2` auto-configures a Jackson 2 mapper for libraries that need it.
5. **What does JSpecify change for application code?** Nothing at runtime; it gives static tools a contract, and `org.springframework.lang.Nullable` is deprecated in favour of `org.jspecify.annotations.Nullable`.
6. **Which Framework 7 features does Boot wire up?** API versioning (`spring.mvc.apiversion.*`), `@ImportHttpServices` groups with `RestClient` customisers, `@EnableResilientMethods` support, `RestTestClient`, `BeanRegistrar`.
7. **What is `spring-boot-starter-opentelemetry`?** One starter for OTLP export of metrics, traces and logs, replacing the manual Micrometer registry + tracing bridge + appender assembly.
8. **How long is 4.0 supported?** OSS until 2026-12-31; commercial longer. 3.5 ended 2026-06-30.

## Related
### Prerequisites
- [[How Auto-Configuration Works]]
- [[Starters & Boot 4 Modularisation]]
### Builds on this
- [[Spring Boot 4.1 — What Changed]]
- [[Spring Boot 3 to 4 Migration]]
- [[Jackson 3 in Spring Boot 4]]
- [[Null Safety with JSpecify]]
- [[HTTP Interface Clients & API Versioning]]
- [[Resilience — @Retryable & @ConcurrencyLimit]]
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
- [ ] Which Boot 4 modules does the customer service actually need? Build the list from its 3.5 conditions report positive matches.
- [ ] Does Datadog's OTLP ingest accept the logs signal from the OTel logback appender in our agent version?

Sources: https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes · https://www.danvega.dev/blog/spring-boot-4-is-here · https://www.herodevs.com/blog-posts/spring-boot-versions-eol-dates-and-latest-releases-april-2026
