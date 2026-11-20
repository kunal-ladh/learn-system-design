---
title: Spring Boot 2 to 3 Migration
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Boot 3 migration, javax to jakarta, Spring Boot 3 upgrade, Ledger migration story]
summary: "Boot 3.0 (Nov 2022) raised the floor to Java 17, Spring Framework 6, Jakarta EE 9+ (javax.* to jakarta.*), Spring Security 6 (SecurityFilterChain + lambda DSL only), Hibernate 6, Micrometer Tracing instead of Sleuth and AutoConfiguration.imports instead of spring.factories — the migration that works is staged (Java 17 on Boot 2.7 first, then 3.0, then dependencies), each stage deployed behind readiness probes with a one-command rollback, and it is the story Kunal led on the ledger and customer services."
related: ["[[Spring Boot 3 to 4 Migration]]", "[[Java 17]]", "[[Spring Security Architecture]]", "[[How Auto-Configuration Works]]", "[[Circular Dependencies]]", "[[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]", "[[Graceful Shutdown & Kubernetes Probes]]"]
priority: high
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Spring Boot 2 to 3 Migration

> [!abstract] In one sentence
> Boot 2 → 3 is really three migrations stacked — JDK 8/11 → 17, `javax` → `jakarta`, and Spring 5 → 6 with Security 6 and Hibernate 6 — and the only way to do it with zero downtime is to separate them into independently deployable, independently reversible stages.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You bump `spring-boot-starter-parent` from 2.5 straight to 3.0 on a Java 8 service. Name the first three compile errors you will see, in order, and the one *runtime* failure that will only appear after the first deploy to UAT.

## Definition

Spring Boot 3.0 (GA 2022-11-24) is the release where every baseline moved at once:

| Area | Boot 2.7 | Boot 3.0 |
|---|---|---|
| Java | 8+ | **17+** |
| Spring Framework | 5.3 | 6.0 |
| Jakarta EE | 8 (`javax.*`) | 9/10 (`jakarta.*`) — Servlet 6, JPA 3.1, Validation 3 |
| Spring Security | 5.7 (`WebSecurityConfigurerAdapter` deprecated) | 6.0 (removed; `SecurityFilterChain` + lambda DSL) |
| Hibernate | 5.6 | 6.1 |
| Tracing | Spring Cloud Sleuth | Micrometer Tracing (Sleuth discontinued) |
| Auto-config registration | `spring.factories` (`.imports` since 2.7) | `.imports` only |
| HTTP client for RestTemplate | HttpClient 4 | HttpClient 5 |
| MVC path matching | trailing slash matched | trailing slash **not** matched |
| Spring Cloud AWS | 2.x (`org.springframework.cloud`) | 3.x (`io.awspring.cloud`, AWS SDK v2) |

Everything deprecated in 2.x was removed, and `spring-boot-properties-migrator` exists to report renamed properties at startup (`spring.redis.*` → `spring.data.redis.*`, `server.max-http-header-size` → `server.max-http-request-header-size`, `spring.jpa.hibernate.use-new-id-generator-mappings` gone).

## Problem solved

For you the problem was not "Boot 2.7 is EOL" (OSS support ended November 2023) — it was that the ledger service was on **Java 8** and Boot 2.x with a long tail of libraries, and every security patch, every new Kafka client and every Spring Cloud AWS feature assumed Boot 3. The business constraint was zero downtime for a service that posts money. The engineering answer is a migration shaped so that every stage ships through the normal pipeline, is observed, and can be reverted by redeploying the previous image.

## How it works

The order is forced by dependencies: Boot 3 needs Java 17, Java 17 breaks reflection-heavy libraries, and `jakarta` breaks every library that touches servlets, JPA or validation. So you move the floor first, on the *old* Boot, where only the JDK changed.

```mermaid
flowchart TD
    s0(["Boot 2.x on Java 8"]) --> s1["Stage 1: Boot 2.7.x<br/>same JDK, fix deprecations"]
    s1 --> s2["Stage 2: JDK 17 on Boot 2.7<br/>--add-opens, Lombok, Mockito, Gradle"]
    s2 --> s3["Stage 3: Boot 3.0<br/>jakarta imports, Security 6,<br/>Hibernate 6, properties"]
    s3 --> s4["Stage 4: ecosystem<br/>Spring Cloud AWS 3, springdoc,<br/>Micrometer Tracing, Kafka 3"]
    s4 --> s5["Stage 5: Boot 3.x latest<br/>cleanups, virtual threads later"]
    s1 -->|"deploy, soak,<br/>rollback = previous image"| d1[("observe: errors,<br/>p99, Kafka lag, pool")]
    s2 --> d1
    s3 --> d1
    s4 --> d1
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Boot 2 to 3 Migration — How it works.excalidraw]]
> [[Spring Boot 2 to 3 Migration — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Stage 1 — Boot 2.7 on the same JDK.** 2.7 is the bridge release: it already reads `AutoConfiguration.imports`, already deprecates `WebSecurityConfigurerAdapter`, and already has the 3.0 property names behind the migrator. This is where the customer service's *bean configuration and circular dependency issues* surfaced: Boot 2.6 made circular references fail fast (`spring.main.allow-circular-references=false`, `BeanCurrentlyInCreationException` at startup) and 2.1 had already disabled bean definition overriding — two services with field injection and `@Configuration` classes that redeclared each other's beans had been running on luck. Fix: break cycles with constructor injection plus `@Lazy` or an event, delete duplicate `@Bean`s rather than re-enable overriding ([[Circular Dependencies]]). 2.6 also switched MVC to `PathPatternParser`, which killed springfox; swap to springdoc.

**Stage 2 — JDK 17 on Boot 2.7.** What breaks is reflection and removed modules, not your code: Lombok < 1.18.22, Mockito/ByteBuddy, Jackson afterburner, anything using `sun.misc.Unsafe` or `setAccessible` on JDK internals (strong encapsulation, JEP 403 — `--add-opens java.base/java.lang=ALL-UNNAMED` as a temporary bridge), `javax.xml.bind` and `javax.annotation` which left the JDK in 11 (add `jakarta.xml.bind-api` + runtime), Nashorn removed in 15, Gradle 7.3+/Maven compiler plugin `release=17`. Run the suite, then deploy. Nothing in Spring changed, so the rollback is trivial and the JVM gains (G1 improvements, compact strings, better container awareness — [[Java 17]]) show up in the dashboards before you touch Boot.

**Stage 3 — Boot 3.0.** Now the mechanical part: `javax.persistence|servlet|validation|annotation|transaction` → `jakarta.*` (OpenRewrite's `org.openrewrite.java.spring.boot3.UpgradeSpringBoot_3_0` does the imports, pom bumps and property renames; the experimental Spring Boot Migrator wraps the same recipes), `WebSecurityConfigurerAdapter` → a `SecurityFilterChain` bean with `authorizeHttpRequests` and `requestMatchers` ([[Spring Security Architecture]]), `antMatchers` gone, `@EnableGlobalMethodSecurity` → `@EnableMethodSecurity`. Hibernate 6 is the runtime surprise from the prediction: `GenerationType.AUTO`/`SEQUENCE` now uses a per-entity `<table>_SEQ` sequence instead of the shared `hibernate_sequence` — on an existing schema inserts fail with "sequence does not exist" until you set `hibernate.id.db_structure_naming_strategy=legacy` or create the sequences; query semantics also tightened (`Instant` mapping, implicit joins, numeric types). Trailing-slash matching is off, so `/accounts/` returns 404 where it used to match — add `PathPatternParser.setMatchOptionalTrailingSeparator` or fix clients. Sleuth → Micrometer Tracing (`micrometer-tracing-bridge-otel`), with `traceId` keys in MDC unchanged.

**Stage 4 — ecosystem.** Spring Cloud AWS 3 is a rewrite (`io.awspring.cloud:spring-cloud-aws-starter-sqs`, `SqsTemplate`, `@SqsListener` on SDK v2) — this is where the SQS consumers needed real work. Spring Kafka 3.0 (Kafka clients 3.3), Resilience4j `-spring-boot3`, springdoc 2, Flyway 9, Testcontainers bump, MapStruct, Lombok. Twenty-plus coordinated bumps on the customer service is normal here; do them in the same PR as Boot 3 only where the old version cannot compile against `jakarta`.

**Rollback plan, every stage.** Image tag `N-1` is kept; `kubectl rollout undo` (or the Facets release revert) is the whole procedure. For that to be safe: no schema change ships in a migration stage (expand/contract separately), Kafka consumer group ids and serialisation formats are unchanged, offsets are committed by both versions the same way, and property renames are introduced with *both* keys present for one release so either image reads valid config. The readiness probe is the gate: `maxUnavailable: 0, maxSurge: 1`, a new pod takes traffic only after `ApplicationReadyEvent`, and the first pod is a canary you watch for 15 minutes ([[Graceful Shutdown & Kubernetes Probes]]).

## Code

```java
// snippet — the Security 6 shape every Boot 2 service ends up with
@Configuration
@EnableMethodSecurity
public class SecurityConfig {
    @Bean
    SecurityFilterChain api(HttpSecurity http, JwtAuthFilter jwt) throws Exception {
        return http
            .csrf(AbstractHttpConfigurer::disable)
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .authorizeHttpRequests(a -> a
                .requestMatchers("/actuator/health/**").permitAll()
                .requestMatchers(HttpMethod.POST, "/postings/**").hasRole("LEDGER_WRITE")
                .anyRequest().authenticated())
            .addFilterBefore(jwt, UsernamePasswordAuthenticationFilter.class)
            .build();
    }
}
```

```java
// snippet — Hibernate 6 id generation: keep the legacy shared sequence on an existing schema
// application.yml: spring.jpa.properties.hibernate.id.db_structure_naming_strategy: legacy
@Entity
public class Posting {
    @Id @GeneratedValue(strategy = GenerationType.SEQUENCE, generator = "posting_seq")
    @SequenceGenerator(name = "posting_seq", sequenceName = "hibernate_sequence", allocationSize = 1)
    private Long id;
}
```

```java
// snippet — breaking the customer service cycle without allow-circular-references
@Service
public class CustomerService {
    private final KycService kyc;
    public CustomerService(@Lazy KycService kyc) { this.kyc = kyc; }   // proxy resolved on first use
}
```

## Configuration

```yaml
# stage 3 safety net: both property names for one release, migrator reports what you missed
spring:
  data:
    redis:
      host: ${REDIS_HOST}
  redis:
    host: ${REDIS_HOST}          # old key, delete after the release that follows 3.0
  jpa:
    properties:
      hibernate:
        id:
          db_structure_naming_strategy: legacy
management:
  tracing:
    sampling:
      probability: 0.1
```

```xml
<!-- stage 3 only: remove after the first green deploy -->
<dependency>
  <groupId>org.springframework.boot</groupId>
  <artifactId>spring-boot-properties-migrator</artifactId>
  <scope>runtime</scope>
</dependency>
```

## Pitfalls

> [!warning] Common mistakes
> - **One big-bang PR.** Java + jakarta + Security + Hibernate in a single diff means a runtime failure cannot be attributed. The ledger migration was 60+ commits for a reason: each stage was bisectable.
> - **Forgetting non-Spring `javax`.** `javax.sql`, `javax.crypto`, `javax.net` stay in the JDK; only EE packages move. A blanket find-and-replace breaks the JDK imports.
> - **Hibernate sequences on an existing database.** See above — it passes every test on an empty H2 and fails on the first production insert.
> - **Trailing slash.** Mobile clients that call `/v1/accounts/` silently get 404 after deploy; grep access logs for trailing slashes before Stage 3.
> - **Spring Cloud AWS 2 → 3 is not a bump.** New group id, new annotations, SDK v2 clients, different retry/visibility semantics; budget it as a feature.
> - **`spring.factories` auto-configurations in internal libraries.** They silently contribute nothing on Boot 3 ([[How Auto-Configuration Works]]); the symptom is "bean not found" in the service, not an error in the library.
> - **Rolling back across a schema change.** If a stage shipped a migration, `N-1` may not start. Keep schema changes out of migration stages entirely.

## How it shows up at work

This is a prepared story. **Situation:** the ledger service, Boot 2.x on Java 8, posting money, no maintenance window. **Task:** reach Boot 3 on Java 17 with zero downtime and no duplicate or lost postings. **Action:** the five stages above, 60+ commits, each stage a separate deploy through the normal pipeline behind readiness probes with `maxUnavailable: 0`, soak on a canary pod with Datadog alerts on error rate, p99, Hikari `pending` and consumer lag, and `rollout undo` as the only rollback procedure — exercised once on purpose in UAT. The customer service added its own chapter: 20+ dependency upgrades, and a startup failure from circular dependencies plus bean overriding that had been masked on an older Boot; fixed with constructor injection, `@Lazy` on one edge and deleting duplicate `@Bean` definitions instead of flipping `allow-*` flags. **Result:** both services on Boot 3/Java 17, zero incidents attributable to the migration, and the suite and startup both faster. Have the numbers to hand (postings per day, pods, duration) — the interviewer will ask for one.

## What changed in Boot 4

Boot 4 is the same shape again with a smaller radius: Java 17 stays the floor (21 recommended), `jakarta` is already done, but Jackson 3 and the modularised starters play the role `jakarta` played here. Use the same staged plan — Boot 3.5 first, deprecations gone, then 4.0 ([[Spring Boot 3 to 4 Migration]]).

## Interview questions

1. **What were the headline breaking changes in Boot 3?** Java 17, `jakarta.*`, Spring Security 6 (no `WebSecurityConfigurerAdapter`), Hibernate 6, Micrometer Tracing replacing Sleuth, trailing-slash matching, `spring.factories` dropped for auto-configuration, removed deprecations.
2. **Why migrate Java before Boot?** Boot 3 requires 17, and the JDK jump breaks reflection-heavy libraries independently; doing it on Boot 2.7 isolates those failures and gives a trivial rollback.
3. **Why is Boot 2.7 the stepping stone?** It deprecates everything 3.0 removes, reads `.imports`, and the properties migrator maps renamed keys, so you fix warnings instead of errors.
4. **How did you guarantee zero downtime?** Stage-wise deploys with `maxUnavailable: 0`, readiness probes gating traffic, no schema changes in migration stages, consumer group and serialisation untouched, canary soak, `rollout undo` rehearsed.
5. **What is the Hibernate 6 sequence problem?** Per-entity `_SEQ` sequences replaced the shared `hibernate_sequence`; on an existing schema inserts fail unless you set the legacy naming strategy or create the sequences.
6. **How did circular dependencies show up and how did you fix them?** Boot 2.6 fails fast on cycles; replaced field injection with constructors, broke one edge with `@Lazy` (or an event), and never re-enabled `allow-circular-references`.
7. **Which tools helped?** OpenRewrite `UpgradeSpringBoot_3_0` for mechanical rewrites, `spring-boot-properties-migrator` for config, `--debug` conditions report for missing beans, the Testcontainers suite for Hibernate behaviour against real Postgres.
8. **What would you do differently?** Start on Boot 2.7 earlier so the migration is many small PRs over months, and write the Spring Cloud AWS 3 move as its own project.

## Related
### Prerequisites
- [[Java 17]]
- [[How Auto-Configuration Works]]
- [[Spring Security Architecture]]
### Builds on this
- [[Spring Boot 3 to 4 Migration]]
- [[Circular Dependencies]]
- [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]
- [[Graceful Shutdown & Kubernetes Probes]]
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
- [ ] Confirm the ledger numbers for the story: Boot and Java versions before/after, commit count, calendar duration, pods, daily posting volume.
- [ ] Which exact cycle broke the customer service start-up, and which fix did we ship — `@Lazy`, an event, or a split bean?
