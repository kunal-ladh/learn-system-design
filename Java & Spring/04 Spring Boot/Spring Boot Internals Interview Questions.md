---
title: Spring Boot Internals Interview Questions
type: guide
category: Spring Boot
tags: [guide, spring-boot]
aliases: [Spring Boot Q&A, Boot internals interview prep, Spring Boot interview questions]
summary: "Forty Spring Boot questions grouped the way interviewers probe — auto-configuration, the startup sequence, configuration precedence, Actuator and observability, embedded servers and threads, data access, and the 2 → 3 → 4 migrations — each with the one-breath answer and the note that goes deeper."
related: ["[[How Auto-Configuration Works]]", "[[SpringApplication Startup Sequence]]", "[[Externalised Configuration Precedence]]", "[[Spring Boot 3 to 4 Migration]]", "[[Spring Interview Questions]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Spring Boot Internals Interview Questions

> [!abstract] In one sentence
> Forty questions that test whether you know what Boot *does* rather than what it hides — how `@EnableAutoConfiguration` picks beans, what `SpringApplication.run` does in order, which property wins, what Actuator exposes to Kubernetes and Datadog, how Tomcat threads and HikariCP connections are sized, and what actually broke when you moved 2 → 3 and what will break 3 → 4.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Cover the answers. Say each one in one breath. For every question you answer with "Boot handles that", stop — the interviewer wants the mechanism, and the linked note has it.

> [!tip] How to use this guide
> Boot questions are follow-up machines: "how does Boot know to create a `DataSource`?" leads to conditions, then to ordering, then to "how would you override it?". Answer with the mechanism and the class name, then volunteer the override — that ends the chain on your terms.

```mermaid
flowchart LR
    a["Auto-configuration<br/>imports, conditions"] --> s["Startup<br/>run(), events, refresh"]
    s --> c["Configuration<br/>precedence, binding"]
    c --> o["Actuator<br/>health, metrics, OTel"]
    o --> t["Servers & threads<br/>Tomcat, virtual threads"]
    t --> d["Data<br/>Hikari, JPA, tests"]
    d --> m["Migration<br/>2 → 3 → 4"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Boot Internals Interview Questions — Spring Boot Internals Interview Questions.excalidraw]]
> [[Spring Boot Internals Interview Questions — Spring Boot Internals Interview Questions.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Auto-configuration

1. **What does `@SpringBootApplication` expand to?** `@SpringBootConfiguration` (a `@Configuration`), `@EnableAutoConfiguration` and `@ComponentScan` on the annotated class's package; the package is therefore the scan root, which is why the main class sits at the top. → [[How Auto-Configuration Works]]
2. **How does Boot find auto-configuration classes?** `AutoConfigurationImportSelector` reads `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports` from every jar on the classpath (the `spring.factories` key was removed in 3.0), filters them by conditions, sorts them, and imports the survivors as `@Configuration`. → [[How Auto-Configuration Works]]
3. **Why does `@ConditionalOnMissingBean` work for user overrides?** Auto-configuration is processed as a deferred import, after the application's own `@Configuration` classes, so your bean already exists when the condition is evaluated. The reverse — a user class conditional on an auto-configured bean — is unreliable. → [[Conditional Annotations]]
4. **Name the conditions you use and when they are evaluated.** `@ConditionalOnClass` / `OnMissingClass` (configuration-class parsing, checked via ASM so the class need not load), `OnBean` / `OnMissingBean` (registration phase), `OnProperty`, `OnBooleanProperty` (3.5), `OnWebApplication`, `OnResource`, `OnExpression`, `OnThreading`. → [[Conditional Annotations]]
5. **How do you see why a bean was or was not created?** Run with `--debug` or `debug=true` for the condition evaluation report, or hit the Actuator `conditions` endpoint; positive and negative matches with the failing condition. → [[How Auto-Configuration Works]]
6. **How do you turn one auto-configuration off?** `@SpringBootApplication(exclude = ...)` or `spring.autoconfigure.exclude`; or define your own bean so the `OnMissingBean` condition backs off; or remove the starter. → [[How Auto-Configuration Works]]
7. **How do you order auto-configurations?** `@AutoConfiguration(before = / after = )` (or `@AutoConfigureOrder`); needed when one configuration's `OnBean` depends on another's bean. Ordering among user `@Configuration` classes is not guaranteed by annotation and should not be relied upon. → [[How Auto-Configuration Works]]
8. **What is a starter?** A dependency-only artifact pulling the library plus Boot's auto-configuration for it; in Boot 4 the auto-configuration lives in per-technology modules (`spring-boot-<tech>`) instead of one `spring-boot-autoconfigure` jar, so a starter brings exactly the module it needs. → [[Starters & Boot 4 Modularisation]]
9. **How would you write your own auto-configuration?** A `@AutoConfiguration` class with conditions, `@EnableConfigurationProperties` for its properties, registered in the `.imports` file of its jar, with `@ConditionalOnMissingBean` on every bean so applications can override. → [[How Auto-Configuration Works]]

## Startup

10. **What does `SpringApplication.run` do, in order?** Create the `SpringApplication` (deduce web type, load initializers and listeners), publish `ApplicationStartingEvent`, prepare the `Environment` (`ApplicationEnvironmentPreparedEvent`, config data loaded here), print the banner, create the context, apply `ApplicationContextInitializer`s, load sources, `ApplicationPreparedEvent`, `refresh()`, `ApplicationStartedEvent`, run `ApplicationRunner`/`CommandLineRunner` beans, `ApplicationReadyEvent`. → [[SpringApplication Startup Sequence]]
11. **Where in `refresh()` does the web server start?** `onRefresh()` creates the embedded server (`ServletWebServerApplicationContext`), beans are instantiated, then `finishRefresh()` starts it — so the port opens after all singletons exist, and before `ApplicationStartedEvent`. → [[SpringApplication Startup Sequence]]
12. **`ApplicationStartedEvent` vs `ApplicationReadyEvent`?** Started: context refreshed, runners not yet run. Ready: runners finished; this is the "accept traffic" moment, and the readiness probe state flips to `ACCEPTING_TRAFFIC` on it. → [[Graceful Shutdown & Kubernetes Probes]]
13. **How do you hook into startup before the context exists?** `EnvironmentPostProcessor` (registered in `spring.factories`) to add property sources, `ApplicationContextInitializer`, `SpringApplicationRunListener`, or a `BootstrapRegistryInitializer`. → [[SpringApplication Startup Sequence]]
14. **What is a `FailureAnalyzer`?** A component that turns a known startup exception (port in use, missing bean, bad property) into the readable "APPLICATION FAILED TO START" report; you can add your own. → [[SpringApplication Startup Sequence]]
15. **How do you find out what is slow at startup?** `BufferingApplicationStartup` plus the Actuator `startup` endpoint for per-step timings; `spring.main.lazy-initialization=true` to defer bean creation (with the cost of first-request latency and late failures); CDS / AOT in Boot 3.3+ to cut class loading and JIT warm-up. → [[Performance Tuning a Spring Boot Service]]

## Configuration

16. **Which property source wins?** Highest first: devtools global settings, test annotations (`@TestPropertySource`, `@DynamicPropertySource`, `@SpringBootTest(properties)`), command-line arguments, `SPRING_APPLICATION_JSON`, servlet parameters, JNDI, Java system properties, OS environment variables, `random.*`, config data files (`application-{profile}` outside the jar, `application` outside, profile inside, `application` inside), `@PropertySource`, defaults. → [[Externalised Configuration Precedence]]
17. **How does `SPRING_DATASOURCE_URL` map to `spring.datasource.url`?** Relaxed binding: environment variables are upper-cased with dots replaced by underscores; the reverse mapping applies on read. Lists use `_0_`, `_1_`. → [[Externalised Configuration Precedence]]
18. **`@Value` vs `@ConfigurationProperties`?** `@Value` injects one property with SpEL; `@ConfigurationProperties` binds a prefix to a typed, validated (`@Validated`), relaxed-bound object with metadata for IDE completion — use it for anything with more than two properties. → [[Profiles, Properties & @ConfigurationProperties]]
19. **How are profiles activated and grouped?** `spring.profiles.active` (not settable from a profile-specific file), `spring.profiles.group` to expand one profile into several, `spring.config.activate.on-profile` in a `---` document; later documents override earlier ones. → [[Profiles, Properties & @ConfigurationProperties]]
20. **How do you load a Kubernetes ConfigMap or Secret mounted as files?** `spring.config.import=optional:configtree:/etc/config/` turns each file into a property named after its path; environment-variable injection is the simpler alternative. → [[Externalised Configuration Precedence]]
21. **Constructor binding in `@ConfigurationProperties`?** A single-constructor class or record binds through the constructor automatically (immutable properties); `@ConstructorBinding` is only needed to pick among several constructors; `@DefaultValue` fills gaps. → [[Profiles, Properties & @ConfigurationProperties]]

## Actuator and observability

22. **Which endpoints are exposed by default and how do you change it?** Over HTTP only `health` (and `info` if configured); `management.endpoints.web.exposure.include` opens more; from 3.4 `management.endpoint.<id>.access` (`none` / `read-only` / `unrestricted`) replaces `enabled`. Put the management port on a separate `management.server.port` so it is not routed from the internet. → [[Actuator, Health & Metrics]]
23. **How do liveness and readiness probes work?** On Kubernetes Boot enables `/actuator/health/liveness` (`LivenessState`: `CORRECT` / `BROKEN`) and `/readiness` (`ReadinessState`: `ACCEPTING_TRAFFIC` / `REFUSING_TRAFFIC`); readiness flips on `ApplicationReadyEvent` and back during graceful shutdown; you can publish `AvailabilityChangeEvent` yourself. Do not put the database in the liveness group. → [[Graceful Shutdown & Kubernetes Probes]]
24. **How do you add a health check?** A `HealthIndicator` (or `ReactiveHealthIndicator`) bean returning `Health.up()/down().withDetail(...)`; assign it to a group with `management.endpoint.health.group.<name>.include`. → [[Actuator, Health & Metrics]]
25. **How do metrics reach Datadog?** Micrometer `MeterRegistry` with a Datadog registry (push) or via Prometheus scrape / OTLP export; `http.server.requests`, JVM, Hikari and Kafka client meters come auto-configured; add `@Timed`/`@Counted` or the `Observation` API for your own. Boot 4 adds `spring-boot-starter-opentelemetry`, and 4.1 `management.opentelemetry.enabled`. → [[Observability — Micrometer & OpenTelemetry]]
26. **Tracing in Boot 3 — what replaced Sleuth?** Micrometer Tracing with a Brave or OpenTelemetry bridge; `ObservationRegistry` produces both metrics and spans from one `Observation`; `traceId`/`spanId` land in MDC for logs. → [[Observability — Micrometer & OpenTelemetry]]
27. **`env`, `beans`, `configprops`, `conditions`, `loggers` — what is each for?** Resolved properties with their source; every bean and its dependencies; bound `@ConfigurationProperties`; the auto-configuration report; change a logger level at runtime (`POST /actuator/loggers/<name>`). Expose `env` and `heapdump` only on an internal port. → [[Actuator, Health & Metrics]]

## Servers and threads

28. **What are Tomcat's thread defaults and what do they mean?** `server.tomcat.threads.max=200` worker threads, `min-spare=10`, `max-connections=8192` sockets kept open, `accept-count=100` backlog beyond that. 200 blocked threads is the throughput ceiling for a blocking service; requests beyond `max-connections + accept-count` are refused. → [[Embedded Servers & Thread Pools]]
29. **What does `spring.threads.virtual.enabled=true` change?** Since Boot 3.2 on Java 21: Tomcat/Jetty request handling, the application task executor (`@Async`), the scheduler and several messaging listener containers run on virtual threads, so blocked I/O no longer holds a platform thread; pool sizes stop being the limit and downstream capacity becomes it. → [[Virtual Threads in Spring Boot]]
30. **What still pins a virtual thread?** Before Java 24, `synchronized` blocks around blocking calls and native frames; since JDK 24 (JEP 491) `synchronized` no longer pins. Watch `jdk.VirtualThreadPinned` JFR events and driver code that uses `synchronized`. → [[Virtual Threads in Spring Boot]]
31. **How does graceful shutdown work?** `server.shutdown=graceful` stops accepting new connections, waits up to `spring.lifecycle.timeout-per-shutdown-phase` (30 s) for in-flight requests, then stops; combine with a readiness probe going down first and a `terminationGracePeriodSeconds` larger than the Boot timeout. → [[Graceful Shutdown & Kubernetes Probes]]
32. **Tomcat vs Jetty vs Undertow in Boot 4?** Tomcat is the default; Jetty is supported; Undertow support was removed in Boot 4.0, so services on it must switch before upgrading. → [[Spring Boot 4.0 — What Changed]]

## Data

33. **What does `DataSourceAutoConfiguration` create and what are Hikari's defaults?** A `HikariDataSource` when HikariCP is on the classpath (it is, via `spring-boot-starter-data-jpa`/`jdbc`): `maximum-pool-size=10`, `connection-timeout=30 s`, `idle-timeout=10 min`, `max-lifetime=30 min`, `minimum-idle=max`. Size the pool from the database's connection budget divided by pods, not from thread counts. → [[HikariCP & Connection Pools]]
34. **Why is `spring.jpa.open-in-view` a problem and what is the default?** Default `true` (with a startup warning): the `EntityManager` stays open for the whole request, so lazy loading works in the controller — and a connection is held through serialisation and remote calls. Set it to `false` and fetch what you need in the transaction. → [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]
35. **How are schema migrations run?** Flyway or Liquibase auto-configuration runs migrations on startup before JPA validation (`spring.jpa.hibernate.ddl-auto=validate` or `none` in production; `create-drop` is the default only for embedded databases); `spring.flyway.*` for locations and baseline. → [[Spring Data JPA Repositories]]
36. **How do you test data access without the production database?** `@DataJpaTest` (slice, transactional, rolled back) with Testcontainers and `@ServiceConnection` on the container (3.1+) so no URL wiring is needed; `@AutoConfigureTestDatabase(replace = NONE)` stops Boot swapping in an embedded database. → [[Spring Boot Testing]]
37. **What does `spring.datasource.connection-fetch=lazy` do?** New in Boot 4.1: the transaction manager fetches the JDBC connection only when the first statement runs, so a transactional method that does a remote call first does not hold a pooled connection for the call's duration. → [[Spring Boot 4.1 — What Changed]]

## Migration 2 → 3 → 4

38. **What broke moving from Boot 2 to 3?** Java 17 baseline; `javax.*` → `jakarta.*` (Servlet, JPA, Validation — every import and every library that still used `javax`); Spring Security 6 (`SecurityFilterChain` bean, `authorizeHttpRequests`, lambda DSL); Sleuth replaced by Micrometer Tracing; auto-configuration registration moved from `spring.factories` to `.imports`; `spring.redis.*` → `spring.data.redis.*`; Hibernate 6 query and id-generation changes; trailing-slash matching off by default. The order of operations: upgrade to the last 2.7, fix deprecations with `spring-boot-properties-migrator`, then jump. → [[Spring Boot 2 to 3 Migration]]
39. **What breaks moving from Boot 3 to 4?** Spring Framework 7 and Jakarta EE 11 (Servlet 6.1); Jackson 3 under `tools.jackson.*` with changed defaults and a transitional Jackson 2 module; modularised jars (new coordinates for test slices and auto-configuration); `@MockBean`/`@SpyBean` removed in favour of `@MockitoBean`/`@MockitoSpyBean`; Undertow removed; JSpecify null-safety annotations surfacing nullability warnings; `spring.jackson.read.*`/`write.*` property split in 4.1; Gradle 9 for Gradle builds. Stop on the last 3.5 first, run the OpenRewrite recipe, then upgrade. → [[Spring Boot 3 to 4 Migration]]
40. **What are the support dates you should know?** Boot 3.4 OSS support ended 2025-12-31; 3.5 ended 2026-06-30 (last 3.5.16); 4.0 (GA 2025-11-20) is supported until 2026-12-31; 4.1 (GA 2026-06-10) until mid-2027; 4.2 is expected in November 2026. The interview framing: "we are on 3.x because the Jackson 3 and modularisation changes touch every service; the plan is 3.5 → 4.1 in one step per service with the OpenRewrite recipe". → [[Spring Boot 4.1 — What Changed]]

## Related
### Prerequisites
- [[How Auto-Configuration Works]]
- [[SpringApplication Startup Sequence]]
### Builds on this
- [[Spring Interview Questions]]
- [[Java & Spring Readiness Checklist]]
### Notes this guide draws on
- [[Conditional Annotations]]
- [[Starters & Boot 4 Modularisation]]
- [[Externalised Configuration Precedence]]
- [[Profiles, Properties & @ConfigurationProperties]]
- [[Actuator, Health & Metrics]]
- [[Observability — Micrometer & OpenTelemetry]]
- [[Embedded Servers & Thread Pools]]
- [[Virtual Threads in Spring Boot]]
- [[Graceful Shutdown & Kubernetes Probes]]
- [[HikariCP & Connection Pools]]
- [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]
- [[Spring Boot Testing]]
- [[Performance Tuning a Spring Boot Service]]
- [[Spring Boot 2 to 3 Migration]]
- [[Spring Boot 3 to 4 Migration]]
- [[Spring Boot 4.0 — What Changed]]
- [[Spring Boot 4.1 — What Changed]]
- [[Jackson 3 in Spring Boot 4]]

## Personal understanding

> [!question] Explain it without the note
> Pick five questions at random, answer them aloud, then check. Write the ones you missed here with the date.

### Mastery checklist
- [ ] I can answer every auto-configuration question with the class or file name
- [ ] I can recite the `run()` sequence and say where the port opens
- [ ] I can order the property sources from memory
- [ ] I can state Tomcat's and Hikari's defaults and say how I size them
- [ ] I can tell the 2 → 3 migration as a story and the 3 → 4 plan as a plan

## Open questions
- [ ] Which Boot and Java versions is each of our services on today, and which is the first candidate for 4.1?

Sources:
- https://docs.spring.io/spring-boot/reference/features/external-config.html
- https://docs.spring.io/spring-boot/reference/features/developing-auto-configuration.html
- https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes
- https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.1-Release-Notes
- https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-3.0-Migration-Guide
