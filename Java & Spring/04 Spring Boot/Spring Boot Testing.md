---
title: Spring Boot Testing
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [SpringBootTest, Slice tests, WebMvcTest, MockitoBean, ServiceConnection, Testcontainers in Spring Boot]
summary: "Boot's test support is a ladder: plain JUnit + Mockito for logic, slice tests (@WebMvcTest, @DataJpaTest, @JsonTest, @RestClientTest) that start one layer of auto-configuration, and @SpringBootTest that starts the whole context (webEnvironment MOCK by default, RANDOM_PORT for real HTTP) with Testcontainers wired in through @ServiceConnection and collaborators replaced by @MockitoBean — the trick to a fast suite is understanding that Spring caches contexts by configuration key, so every @MockitoBean or property override forks a new context."
related: ["[[Testing Spring Applications]]", "[[DevTools & Developer Experience]]", "[[How Auto-Configuration Works]]", "[[Spring MVC Request Lifecycle]]", "[[Spring Kafka Essentials]]", "[[Spring Boot 4.0 — What Changed]]"]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Spring Boot Testing

> [!abstract] In one sentence
> Choose the smallest context that proves the behaviour — no context for logic, a slice for one layer, the full `@SpringBootTest` for wiring — and keep that context *identical* across test classes so Spring's context cache starts it once instead of forty times.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Forty `@SpringBootTest` classes, each with a different `@MockitoBean`. The suite takes 12 minutes. Each context starts in 15 s. How many contexts started, and what single change makes it start once?

## Definition

`spring-boot-starter-test` brings JUnit 5, AssertJ, Mockito, Hamcrest, JSONassert, JsonPath, Awaitility and Spring Test. On top, `spring-boot-test` and `spring-boot-test-autoconfigure` add:

| Annotation | What starts | Use for |
|---|---|---|
| none (plain JUnit) | nothing | domain logic, mappers, pure functions |
| `@WebMvcTest(Controller.class)` | MVC infra, the controller, `@ControllerAdvice`, filters, converters; no services | request mapping, validation, status codes, JSON shape |
| `@DataJpaTest` / `@DataMongoTest` / `@DataRedisTest` | repositories + embedded or Testcontainers DB, transactional rollback per test | queries, mappings, constraints |
| `@JsonTest` | `JsonMapper` + `JacksonTester` | serialisation contracts |
| `@RestClientTest(Client.class)` | `RestClient.Builder` + `MockRestServiceServer` | outbound HTTP clients |
| `@SpringBootTest` | the full context; `webEnvironment` = `MOCK` (default, `MockMvc`/`MockMvcTester`), `RANDOM_PORT`/`DEFINED_PORT` (real Tomcat, `TestRestTemplate`/`RestTestClient`), `NONE` | end-to-end wiring, Kafka listeners, security |

Collaborators are replaced with `@MockitoBean` / `@MockitoSpyBean` (Spring Framework 6.2; Boot's `@MockBean`/`@SpyBean` were deprecated in 3.4 and **removed in 4.0**). Infrastructure comes from Testcontainers with `@ServiceConnection` (Boot 3.1), which replaces the `@DynamicPropertySource` dance.

## Problem solved

Spring tests are slow for one reason: context start-up. A test strategy is therefore a cost model. Unit tests cost microseconds, slices cost one small context (~2 s), full tests cost one large context (~10–20 s) — *per distinct context*. Boot's slices exist so that you can test a controller's HTTP contract without starting Kafka, and `@ServiceConnection` exists so that integration tests hit a real Postgres rather than an H2 whose SQL dialect lies to you.

## How it works

Spring Test's `ContextCache` keys a context by its `MergedContextConfiguration`: the configuration classes, active profiles, property overrides, `@MockitoBean` declarations, context customisers (Testcontainers, `@AutoConfigureMockMvc`) and more. Two test classes with the same key share one context for the whole JVM run (default cache size 32, `spring.test.context.cache.maxSize`). Any difference — one extra `@MockitoBean`, one `properties = "x=y"` — is a new key and a new context. `@DirtiesContext` evicts the context after the test.

The answer to the prediction: forty contexts, 40 × 15 s ≈ 10 minutes of the 12. Move the mocks into one shared `@TestConfiguration` (or one abstract base class with the complete `@MockitoBean` set) so that every class has the same key, and the suite starts one context.

```mermaid
flowchart TD
    q1{"Does the behaviour need<br/>Spring at all?"} -->|"no"| u1["plain JUnit + Mockito<br/>microseconds"]
    q1 -->|"yes"| q2{"One layer or<br/>the wiring between layers?"}
    q2 -->|"one layer"| s1["slice: @WebMvcTest,<br/>@DataJpaTest, @JsonTest,<br/>@RestClientTest"]
    q2 -->|"wiring"| q3{"Needs a real<br/>HTTP server?"}
    q3 -->|"no"| f1["@SpringBootTest MOCK<br/>+ MockMvcTester"]
    q3 -->|"yes"| f2["@SpringBootTest RANDOM_PORT<br/>+ RestTestClient"]
    s1 --> c1["context cache key"]
    f1 --> c1
    f2 --> c1
    c1 --> c2{"same key as<br/>previous class?"}
    c2 -->|"yes"| c3["reuse context"]
    c2 -->|"no"| c4["start a new one"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Boot Testing — How it works.excalidraw]]
> [[Spring Boot Testing — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Testcontainers lifecycle.** With `@Testcontainers` + `@Container static` the container lives for the test class; with a `@Bean @ServiceConnection` in a `@TestConfiguration` imported by every test, it lives as long as the cached context — one Postgres for the whole suite. `@ServiceConnection` publishes a `ConnectionDetails` bean (for example `JdbcConnectionDetails`) that the auto-configuration prefers over `spring.datasource.*` properties.

## Code

```java
// snippet — controller slice: HTTP contract only, service mocked, security filters included
@WebMvcTest(PostingController.class)
class PostingControllerTest {
    @Autowired MockMvcTester mvc;              // Boot 3.4+: AssertJ-style MockMvc
    @MockitoBean LedgerService ledger;

    @Test
    void rejectsNegativeAmount() {
        assertThat(mvc.post().uri("/postings").contentType(MediaType.APPLICATION_JSON)
                .content("""{"accountId":"A1","amount":-5}"""))
            .hasStatus(HttpStatus.BAD_REQUEST)
            .bodyJson().extractingPath("$.detail").asString().contains("amount");
        verifyNoInteractions(ledger);
    }
}
```

```java
// snippet — full context with real infrastructure, shared by every integration test class
@TestConfiguration(proxyBeanMethods = false)
class TestInfrastructure {
    @Bean @ServiceConnection
    PostgreSQLContainer<?> postgres() { return new PostgreSQLContainer<>("postgres:16"); }
    @Bean @ServiceConnection
    KafkaContainer kafka() { return new KafkaContainer("apache/kafka-native:3.9.0"); }
}

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
@Import(TestInfrastructure.class)
abstract class IntegrationTest {                 // one base class => one context key => one start-up
    @Autowired RestTestClient http;              // Framework 7 (Boot 4); TestRestTemplate still exists
    @MockitoBean RiskClient riskClient;          // every external HTTP dependency, declared once here
}

class PostingFlowIT extends IntegrationTest {
    @Autowired KafkaTemplate<String, Object> kafka;

    @Test
    void postingEventIsConsumedAndPersisted() {
        kafka.send("postings", new PostingEvent("A1", 100));
        await().atMost(Duration.ofSeconds(5)).untilAsserted(() ->
            http.get().uri("/accounts/A1/balance").exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.balance").isEqualTo(100));
    }
}
```

```java
// snippet — repository slice against the real database engine; each test rolls back
@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)   // keep Postgres, not H2
@Import(TestInfrastructure.class)
class PostingRepositoryTest {
    @Autowired PostingRepository repo;
    @Autowired TestEntityManager em;

    @Test
    void findsByAccountOrderedByCreatedAt() { /* ... */ }
}
```

## Configuration

```yaml
# src/test/resources/application-test.yml — activated with @ActiveProfiles("test") on the base class only
spring:
  kafka:
    consumer:
      auto-offset-reset: earliest     # listeners see records sent before subscription settles
  jpa:
    show-sql: false
  test:
    context:
      cache:
        max-size: 8                   # fail loudly when tests fork too many contexts
logging:
  level:
    org.springframework.test.context.cache: DEBUG   # prints cache hits/misses per class
```

Properties for one class go in `@SpringBootTest(properties = ...)` or `@TestPropertySource` — and fork the context. Prefer putting them in the shared profile.

## Pitfalls

> [!warning] Common mistakes
> - **One `@MockitoBean` per test class.** Each distinct mock set is a new context; the suite time is contexts × start-up. Centralise mocks in a base class or `@TestConfiguration`.
> - **`@SpringBootTest` for a controller's 400 response.** A full context, Kafka listeners subscribing, Hikari connecting — to assert a status code. `@WebMvcTest` does it in 2 s and fails faster.
> - **H2 standing in for Postgres.** `@DataJpaTest` swaps in an embedded DB by default (`replace = ANY`); JSONB, `ON CONFLICT`, sequences and lock semantics differ. `Replace.NONE` plus Testcontainers.
> - **`@Transactional` tests hiding bugs.** Slice tests roll back, so lazy-loading outside a transaction, `flush` ordering and constraint violations at commit never surface. Add one non-transactional integration test per aggregate.
> - **`@DirtiesContext` as a fix for shared state.** It works by throwing the context away — 15 s per use. Reset the state (truncate tables, `kafka` consumer seek) in `@BeforeEach` instead.
> - **`@MockBean` after Boot 4.** Removed. `@MockitoBean` has the same semantics but is a Framework annotation (`org.springframework.test.context.bean.override.mockito`) and can also target `@Bean` methods by name.
> - **Asserting Kafka listeners synchronously.** The listener thread is not the test thread; use Awaitility (`untilAsserted`) with a bound, never `Thread.sleep`.

## How it shows up at work

The customer service suite is the one that pays the forty-contexts tax: `@SpringBootTest` everywhere, a different `@MockBean` set per class, Mongo via embedded Flapdoodle, and no Kafka in tests at all because "it is too slow" — which is exactly backwards. The restructure that pays off: a single `IntegrationTest` base with Testcontainers Mongo and Kafka through `@ServiceConnection`, all external clients (IAM, PII vault, NSDL) mocked once, `@WebMvcTest` for every controller contract, and `@DataMongoTest(replace = NONE)` for the query-heavy repositories. The Boot 3 → 4 migration forces the `@MockBean` → `@MockitoBean` rename anyway ([[Spring Boot 3 to 4 Migration]]); do the consolidation in the same change and the migration PR ships with a faster suite as its visible win.

## What changed in Boot 4

- `@MockBean`/`@SpyBean` removed; `@MockitoBean`/`@MockitoSpyBean` only.
- `spring-boot-starter-test` and `spring-boot-test-autoconfigure` were modularised: slice annotations now live with their technology module (`spring-boot-webmvc-test`, `spring-boot-data-jpa-test`, …), pulled in by the matching starter.
- `RestTestClient` (Framework 7) is auto-configured for `RANDOM_PORT`/`DEFINED_PORT`; `TestRestTemplate` and `WebTestClient` remain.
- Jackson 3: `@JsonTest` injects `JsonMapper`; `JacksonTester` works unchanged ([[Jackson 3 in Spring Boot 4]]).
- `MockMvcTester` (3.4) is the recommended MockMvc API; the classic `MockMvc` remains.

## Interview questions

1. **Difference between `@WebMvcTest` and `@SpringBootTest`?** A slice starts only MVC infrastructure plus the named controllers; `@SpringBootTest` starts the whole context, optionally with a real server.
2. **How does the context cache work and what breaks it?** Contexts are cached by merged configuration; different mocks, properties, profiles or customisers create a new key and a new start-up.
3. **What does `@ServiceConnection` replace?** `@DynamicPropertySource` methods that copied container host/port into properties; it publishes typed `ConnectionDetails` instead.
4. **`webEnvironment = MOCK` vs `RANDOM_PORT`?** MOCK runs `DispatcherServlet` in-process through `MockMvc` with no socket; `RANDOM_PORT` starts Tomcat, so filters, compression, and real serialisation over HTTP are exercised.
5. **Why avoid H2 for JPA tests?** Dialect differences hide bugs; Testcontainers with the production engine costs seconds and finds them.
6. **How do you test a Kafka listener?** Real broker (Testcontainers or `@EmbeddedKafka`), send with `KafkaTemplate`, assert with Awaitility on the side effect; set `auto-offset-reset=earliest`.
7. **What happened to `@MockBean`?** Deprecated in Boot 3.4 in favour of Framework's `@MockitoBean`, removed in Boot 4.0.
8. **When is `@DirtiesContext` justified?** When a test mutates a singleton bean's state in a way you cannot reset — and it should be rare, because it discards a cached context.

## Related
### Prerequisites
- [[Testing Spring Applications]]
- [[How Auto-Configuration Works]]
### Builds on this
- [[DevTools & Developer Experience]]
- [[Spring Kafka Essentials]]
- [[Spring Boot 3 to 4 Migration]]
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
- [ ] How many distinct contexts does the customer service suite start? Turn on `org.springframework.test.context.cache` DEBUG once and count.
- [ ] Which repositories rely on Mongo features that Flapdoodle's embedded version does not match?
