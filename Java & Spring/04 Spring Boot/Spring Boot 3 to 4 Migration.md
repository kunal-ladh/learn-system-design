---
title: Spring Boot 3 to 4 Migration
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Boot 4 migration, Spring Boot 4 upgrade, Agent onboarding migration plan]
summary: "Boot 3.5 → 4.0 keeps Java 17 as the floor and the jakarta namespace, but swaps Jackson 2 for Jackson 3 (tools.jackson.*), splits the auto-configure jar into per-technology modules so raw libraries no longer self-configure, removes every 3.x deprecation (@MockBean, Undertow, .and() in Security), and moves to Framework 7 / Security 7 / Jakarta EE 11 — the staged plan is: latest 3.5 with zero deprecation warnings, then 4.0 with spring-boot-jackson2 as a bridge, then the Java 21 / virtual thread / RestClient improvements from Kunal's guide as separate releases."
related: ["[[Spring Boot 2 to 3 Migration]]", "[[Spring Boot 4.0 — What Changed]]", "[[Jackson 3 in Spring Boot 4]]", "[[Starters & Boot 4 Modularisation]]", "[[Virtual Threads in Spring Boot]]", "[[HTTP Clients — RestClient, WebClient, RestTemplate]]", "[[Spring Boot Testing]]"]
priority: high
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Spring Boot 3 to 4 Migration

> [!abstract] In one sentence
> The 3 → 4 move is smaller than 2 → 3 in code and larger in classpath: no namespace rename, but Jackson 3, modular starters and the removal of every deprecated API mean the build breaks before the code does — so the migration is "get to 3.5 with no warnings, bump, fix the dependency graph, then modernise".

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your migration guide for agent onboarding says Boot 4 requires Java 21, turns virtual threads on by default and removes `RestTemplate`. Which of those three is true?

## Definition

None of them. Spring Boot 4.0 (GA 2025-11-20) with Spring Framework 7.0: **Java 17 baseline** (21/25 recommended), Jakarta EE 11 (Servlet 6.1, Validation 3.1), Jackson 3 (`tools.jackson.*`), Spring Security 7, Spring Data 2025.1, Hibernate 7, Kotlin 2.2, Gradle 8.14+/9, Maven 3.6.3+. Virtual threads remain opt-in via `spring.threads.virtual.enabled` (since 3.2). `RestTemplate` still exists in maintenance mode; `RestClient` is the recommended synchronous client ([[HTTP Clients — RestClient, WebClient, RestTemplate]]). The things that actually break:

| Change | Effect on a 3.5 service |
|---|---|
| Jackson 3 default | `com.fasterxml.jackson.databind.*` imports fail; `ObjectMapper` → `JsonMapper`; serialization defaults changed; `spring-boot-jackson2` bridge available |
| Modularised auto-configuration | a library on the classpath without its starter no longer auto-configures; auto-configuration class packages renamed |
| Deprecations removed | `@MockBean`/`@SpyBean`, Undertow, `.and()` and `antMatchers` in Security, `RestTemplateBuilder` details, many property names |
| Security 7 | `PathPatternRequestMatcher` default; lambda DSL only; `@EnableGlobalMethodSecurity` gone |
| Test modules split | slice annotations come from `spring-boot-<tech>-test` modules via the starters |
| `spring-boot-starter-opentelemetry` | replaces hand-assembled `micrometer-tracing-bridge-otel` + exporters |
| Framework 7 | `@NullMarked` JSpecify; `RestTestClient`; API versioning; `@ImportHttpServices`; `@Retryable`/`@ConcurrencyLimit` |

OSS support: 3.5 ended 2026-06-30, 4.0 runs to 2026-12-31, 4.1 (GA 2026-06-10) to about 2027-07 — so a service moving today should land on **4.1**, not 4.0 ([[Spring Boot 4.1 — What Changed]]).

## Problem solved

Your `spring-boot-4-migration-guide.md` bundles two different projects: the Boot upgrade, and a modernisation (virtual threads, RestClient over Retrofit/OkHttp, Resilience4j, records, `@ConfigurationProperties`, ProblemDetail, structured logging). The upgrade is a compatibility change you must ship once and can roll back; the modernisation is a series of behaviour changes you *want* to ship separately so each can be measured. Mixing them is how a Jackson default change gets blamed on virtual threads. The order below keeps them apart.

## How it works

```mermaid
flowchart TD
    s0(["Boot 3.5.x, Java 17"]) --> s1["Stage 0: 3.5 latest<br/>-Xlint:deprecation = 0 warnings<br/>@MockBean -> @MockitoBean"]
    s1 --> s2["Stage 1: JDK 21 on 3.5<br/>no code change"]
    s2 --> s3["Stage 2: Boot 4.1 + OpenRewrite<br/>jackson2 bridge, starters,<br/>auto-config packages"]
    s3 --> s4["Stage 3: Jackson 3 proper<br/>drop jackson2 bridge"]
    s4 --> s5["Stage 4+: modernise<br/>RestClient, virtual threads,<br/>Resilience, records"]
    s1 -->|"deploy and soak each"| ob[("errors, p99,<br/>serialization diffs")]
    s2 --> ob
    s3 --> ob
    s4 --> ob
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Boot 3 to 4 Migration — How it works.excalidraw]]
> [[Spring Boot 3 to 4 Migration — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Stage 0 — 3.5 with zero deprecation warnings.** Boot 4 removed everything 3.x deprecated, so `-Xlint:deprecation` on 3.5 is the complete list of compile errors you will get. `@MockBean` → `@MockitoBean` is the bulk of it in tests ([[Spring Boot Testing]]). Security: ensure lambda DSL only, `requestMatchers`, `@EnableMethodSecurity` — the agent onboarding config already is. Run `spring-boot-properties-migrator` to catch renamed properties (`management.tracing.enabled` → `management.tracing.export.enabled`).

**Stage 1 — JDK 21 on Boot 3.5.** Optional but cheap: Boot 3.5 fully supports 21, nothing in your code changes, and you get the JVM improvements before the Boot change. This is where `synchronized` pinning does *not* matter yet because virtual threads are still off.

**Stage 2 — Boot 4.1.** Bump the parent; run the OpenRewrite recipe `org.openrewrite.java.spring.boot4.UpgradeSpringBoot_4_0` for the mechanical parts. Then the build tells you: (a) auto-configuration `exclude =` class names moved to `org.springframework.boot.<tech>.autoconfigure` packages — `MongoAutoConfiguration` is now in `org.springframework.boot.mongodb.autoconfigure`; (b) a raw library that used to self-configure needs its starter ([[Starters & Boot 4 Modularisation]]); (c) Jackson 2 imports. For (c) add `spring-boot-jackson2` as a bridge **only if** a third-party library still needs a Jackson 2 `ObjectMapper` bean (springdoc, older AWS SDK integrations, Resilience4j's Boot 3 artefact) — both Jackson generations can coexist because the packages differ. Deploy with `spring.jackson.*` unchanged and compare serialized payloads against 3.5 using the contract tests from `@JsonTest`.

**Stage 3 — Jackson 3 proper.** Replace `com.fasterxml.jackson.databind.ObjectMapper` with `tools.jackson.databind.json.JsonMapper`, `Jackson2ObjectMapperBuilderCustomizer` with `JsonMapperBuilderCustomizer`, re-check the changed defaults (`FAIL_ON_UNKNOWN_PROPERTIES` now off, dates as ISO-8601 strings by default), drop the bridge ([[Jackson 3 in Spring Boot 4]]).

**Stage 4 and after — the modernisation from your guide, one release each**, in this order because each later step depends on an earlier one: RestClient/`@HttpExchange` with per-client timeouts replacing Retrofit/OkHttp (also required before virtual threads, because OkHttp 4 pins on `synchronized`); `spring-boot-starter-opentelemetry` with OTLP to the Datadog agent; `spring.threads.virtual.enabled=true` **with** a sized Mongo pool and `@ConcurrencyLimit` bulkheads ([[Virtual Threads in Spring Boot]]); Resilience4j circuit breakers; records and `@ConfigurationProperties`; ProblemDetail; structured logging via `logging.structured.format`.

**Rollback plan.** Identical to 2 → 3: image `N-1`, `rollout undo`, readiness-gated rollout with `maxUnavailable: 0`. Two Boot-4-specific guards: keep Jackson behaviour pinned via explicit `spring.jackson.*` properties in Stage 2 so a rollback does not change wire formats, and keep Mongo document mapping untouched (Spring Data 2025.1 changes nothing on disk, but your custom converters are compiled against new APIs — test them against a UAT snapshot).

## Code

```java
// snippet — Stage 2: what the exclude list looks like after the package moves
@SpringBootApplication(exclude = {
    org.springframework.boot.mongodb.autoconfigure.MongoAutoConfiguration.class,
    org.springframework.boot.data.mongodb.autoconfigure.MongoDataAutoConfiguration.class
})
public class AgentOnboardingApplication { }
```

```java
// snippet — Stage 3: a Jackson 3 customiser (replaces Jackson2ObjectMapperBuilderCustomizer)
@Configuration
class JsonConfig {
    @Bean
    JsonMapperBuilderCustomizer agentJson() {
        return builder -> builder
            .changeDefaultPropertyInclusion(incl -> incl.withValueInclusion(JsonInclude.Include.NON_NULL))
            .enable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES);   // 3.x default is off; decide explicitly
    }
}
```

```java
// snippet — Stage 4: the HTTP interface client from your guide, Boot 4 style (@ImportHttpServices, Framework 7)
@Configuration
@ImportHttpServices(group = "iam", types = IamApiClient.class)
class HttpClientsConfig {
    @Bean
    RestClientHttpServiceGroupConfigurer iamGroup(IamClientInterceptor interceptor) {
        return groups -> groups.filterByName("iam").forEachClient((group, builder) -> builder
            .baseUrl("${services.iam}")
            .requestInterceptor(interceptor)
            .requestFactory(ClientHttpRequestFactoryBuilder.jdk().build(
                ClientHttpRequestFactorySettings.defaults()
                    .withConnectTimeout(Duration.ofSeconds(3)).withReadTimeout(Duration.ofSeconds(5)))));
    }
}
```

## Configuration

```yaml
# Stage 2: pin behaviour so 4.x and 3.5 images produce identical JSON during the rollout window
spring:
  jackson:
    default-property-inclusion: non_null
    serialization:
      write-dates-as-timestamps: false   # was already false in Boot 3 (Boot set it); Jackson 3 default agrees
    deserialization:
      fail-on-unknown-properties: false  # Boot 3 default; Jackson 3 default also false
  threads:
    virtual:
      enabled: false                     # explicit: Stage 4 flips it, not the Boot bump
management:
  tracing:
    export:
      enabled: true                      # renamed from management.tracing.enabled
```

```xml
<!-- Stage 2 bridge, removed in Stage 3 -->
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-jackson2</artifactId>
</dependency>
```

## Pitfalls

> [!warning] Common mistakes
> - **Believing the guide's hard requirements table.** Java 17 compiles fine; Jakarta EE is 11, not 10; virtual threads are not default; `RestTemplate` is not removed; `spring.factories` was already dead in 3.0. Each wrong "requirement" would have pushed unrelated work into the upgrade PR.
> - **Bumping to 4.0 instead of 4.1.** 4.0 OSS support ends 2026-12-31; 4.1 adds `@Async` context propagation and `InetAddressFilter`, both of which the agent onboarding service wants anyway.
> - **Removing `@Async` because "blocking is fine on virtual threads".** `@Async` is about *returning early*, not about threads; fire-and-forget SMS still needs it. Delete the custom `ThreadPoolTaskExecutor`, keep the annotation.
> - **Switching to virtual threads in the same release as the Boot bump.** If p99 moves you cannot say why. Separate releases.
> - **Jackson 3 default changes hidden by the bridge.** With `spring-boot-jackson2` the *MVC* converters still use Jackson 3; only beans asking for the Jackson 2 `ObjectMapper` get Jackson 2. Compare payloads, do not assume.
> - **Resilience4j and other `-spring-boot3` artefacts.** Check each library has a Boot 4 line before Stage 2; a Boot-3 artefact may reference the old auto-configuration packages or Jackson 2 and fail at startup, not compile time.
> - **`@Nullable` from `jakarta.annotation` vs JSpecify.** Framework 7 is `@NullMarked`; IDE and NullAway warnings appear in bulk. They are warnings — do not fix them inside the upgrade PR.

## How it shows up at work

The agent onboarding service (Boot 3.5, Java 17, Mongo, Retrofit/OkHttp, Kafka, AWS) is the live example, and your guide's phases map onto the stages above with the corrections: Phase 1 becomes Stages 0–2 (with `@MockBean` renames and auto-configuration package moves it did not anticipate), Phase 2 (virtual threads) moves *after* the HTTP client migration because OkHttp pins, and the Mongo pool sizing (`maxSize`, `maxWaitTime 5 s`) must land in the same release as the flag. The expected-results table in the guide (p95 800–1200 ms → 300–500 ms) comes almost entirely from the parallel IAM/NSDL checks and the 3 s/10 s timeouts replacing 2-minute ones — those are Stage 4 wins and would be true on Boot 3.5 too. Say that in an interview: it shows you can separate a platform upgrade from a performance project.

## What changed in Boot 4

This note is the migration; the catalogue of changes is [[Spring Boot 4.0 — What Changed]] and [[Spring Boot 4.1 — What Changed]].

## Interview questions

1. **Is Java 21 required for Boot 4?** No — Java 17 is the baseline; 21/25 are recommended for virtual threads and GC improvements.
2. **What is the single largest change in Boot 4?** Jackson 3 (`tools.jackson.*`, `JsonMapper`, changed defaults); the modularised starters are second.
3. **Why get to 3.5 with zero deprecation warnings first?** Boot 4 removed every 3.x deprecation, so the warning list is the compile-error list, fixable on a version you can still ship.
4. **How can Jackson 2 and 3 coexist?** Different Maven coordinates and packages; `spring-boot-jackson2` auto-configures a Jackson 2 `ObjectMapper` for libraries that still need one while MVC uses Jackson 3.
5. **Why did a bean stop being created after the bump?** The library's auto-configuration now lives in a Boot module the raw dependency does not pull in; add the starter or module ([[Starters & Boot 4 Modularisation]]).
6. **What replaced `@MockBean`?** Framework's `@MockitoBean`/`@MockitoSpyBean` (6.2), after a deprecation in Boot 3.4.
7. **Would you turn on virtual threads during the upgrade?** No: after the HTTP client migration, with pools sized and bulkheads in place, as its own release.
8. **What tooling do you use?** OpenRewrite `UpgradeSpringBoot_4_0`, `spring-boot-properties-migrator`, `-Xlint:deprecation`, `@JsonTest` contract tests to diff payloads between 3.5 and 4.x.

## Related
### Prerequisites
- [[Spring Boot 2 to 3 Migration]]
- [[Spring Boot 4.0 — What Changed]]
- [[Starters & Boot 4 Modularisation]]
### Builds on this
- [[Jackson 3 in Spring Boot 4]]
- [[Virtual Threads in Spring Boot]]
- [[HTTP Clients — RestClient, WebClient, RestTemplate]]
- [[Spring Boot 4.1 — What Changed]]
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
- [ ] Which of our third-party libraries (springdoc, Resilience4j, Spring Cloud AWS, MapStruct) publish a Boot 4 / Jackson 3 line today? Make the table before Stage 2.
- [ ] Do any services serialize with a shared Jackson 2 `ObjectMapper` bean from a platform library? That decides whether the bridge is needed.

Sources: https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes · https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.1-Release-Notes · https://www.danvega.dev/blog/spring-boot-4-is-here · https://www.herodevs.com/blog-posts/spring-boot-versions-eol-dates-and-latest-releases-april-2026
