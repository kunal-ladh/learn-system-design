---
title: "Testing Spring Applications"
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [Spring test slices, "@SpringBootTest", "@WebMvcTest", "@DataJpaTest", MockMvcTester, "@MockitoBean", Testcontainers ServiceConnection]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[Spring Boot Testing]]", "[[IoC Container & Dependency Injection]]", "[[Spring MVC Request Lifecycle]]", "[[Spring Data JPA Repositories]]", "[[JWT Resource Server & Method Security]]", "[[@Transactional Internals]]", "[[HTTP Clients — RestClient, WebClient, RestTemplate]]"]
summary: "Spring tests are about choosing how much container to start: @SpringBootTest boots everything (and caches the context by its configuration key), slices like @WebMvcTest and @DataJpaTest boot one layer, @MockitoBean swaps a bean inside the cached context, Testcontainers @ServiceConnection wires a real database, and MockMvc/MockMvcTester drive the DispatcherServlet without a socket."
created: 2026-11-04
updated: 2026-11-04
---

# Testing Spring Applications

> [!abstract] In one sentence
> The Spring TestContext framework builds an `ApplicationContext` from your test's configuration (classes, properties, profiles, mocks), caches it by that exact key across the test run, and injects it into the test class — so the whole art is choosing the smallest context that still exercises the code path, and not accidentally forking a new one per test class.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Twenty `@SpringBootTest` classes, each adding one different `@MockitoBean`. How many application contexts start during the build? Then: a `@WebMvcTest(CustomerController.class)` fails with "no bean of type CustomerRepository" even though the controller only uses `CustomerService` — why?

## Definition

`spring-test` provides the TestContext framework: `SpringExtension` (JUnit 5) resolves a `MergedContextConfiguration` from the test class's annotations, asks the `ContextCache` for a matching context or builds one, injects fields, and runs `TestExecutionListener`s (dependency injection, `@Transactional` rollback, `@DirtiesContext`, mock reset, security context). Spring Boot adds `@SpringBootTest` (full auto-configuration), the **test slices** (`@WebMvcTest`, `@DataJpaTest`, `@JsonTest`, `@RestClientTest`, `@DataRedisTest`, `@JdbcTest` …), `@MockitoBean`/`@MockitoSpyBean` (Framework 6.2; the Boot-specific `@MockBean`/`@SpyBean` were deprecated in Boot 3.4 and removed in Boot 4.0), `@ServiceConnection` for Testcontainers (Boot 3.1), and `TestRestTemplate`/`WebTestClient`/`RestTestClient` for tests over a real port.

## Problem solved

Unit tests with mocks prove that your code calls what you think it calls; they do not prove that the bean wiring, the JSON mapping, the validation, the security filter chain, the SQL Hibernate generates or the transaction boundary work. Those live in the container, and starting the container per test is slow (a Boot 3 service with Kafka, JPA and Security takes 5–15 s). The framework answers both halves: slices start only one layer, and the context cache amortises a full start across every test class that shares a configuration key.

## How it works

```mermaid
flowchart TD
    t["Test class annotations"] --> key["MergedContextConfiguration<br/>classes + properties + profiles<br/>+ mocks + initializers"]
    key --> c{"ContextCache hit?"}
    c -->|"yes"| reuse["reuse ApplicationContext"]
    c -->|"no"| boot["build context<br/>(auto-config or slice)"]
    boot --> reuse
    reuse --> inject["inject fields, @MockitoBean"]
    inject --> run["run test"]
    run --> tx{"@Transactional test?"}
    tx -->|"yes"| rb["rollback after each test"]
    tx -->|"no"| done["done"]
    run --> dirty{"@DirtiesContext?"}
    dirty -->|"yes"| evict["evict from cache"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Testing Spring Applications — How it works.excalidraw]]
> [[Testing Spring Applications — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**The cache key.** Everything that could change bean definitions is in it: `@ContextConfiguration` classes, `@SpringBootTest(classes, properties, webEnvironment)`, `@ActiveProfiles`, `@TestPropertySource`, `@MockitoBean` targets, `@Import`, context initialisers, `@DynamicPropertySource`. Two test classes with identical keys share one context; add one `@MockitoBean` and you have a second context. Default cache size is 32 (`spring.test.context.cache.maxSize`); beyond that, least-recently-used contexts are closed. Log `org.springframework.test.context.cache` at DEBUG to see hits and misses.

**`@SpringBootTest` modes.** `webEnvironment = MOCK` (default: `WebApplicationContext` with a mock servlet environment, use `@AutoConfigureMockMvc`), `RANDOM_PORT`/`DEFINED_PORT` (real embedded server, `TestRestTemplate`/`RestTestClient` injected, `@LocalServerPort`), `NONE` (no web layer). The class is found via `@SpringBootConfiguration` search up the package tree.

**Slices.** `@WebMvcTest(CustomerController.class)` registers controllers, `@ControllerAdvice`, converters, `WebMvcConfigurer`, Security filters, and `MockMvc` — no `@Service`, `@Repository`, no JPA; anything the controller needs is `@MockitoBean`. `@DataJpaTest` registers JPA repositories and an `EntityManager`, wraps each test in a rolled-back transaction, and **replaces your DataSource with an embedded one** unless `@AutoConfigureTestDatabase(replace = NONE)` — pair it with Testcontainers for real Postgres. `@JsonTest` gives a `JacksonTester`; `@RestClientTest` a `MockRestServiceServer` bound to the auto-configured `RestClient.Builder`.

**MockMvc vs MockMvcTester.** Both call `DispatcherServlet.service` directly on a `MockHttpServletRequest` — the full [[Spring MVC Request Lifecycle]] runs, but no Tomcat, no connector thread, no real TCP. `MockMvc` uses the hamcrest-style `perform(...).andExpect(status().isOk())`; `MockMvcTester` (Framework 6.2) returns an AssertJ `MvcTestResult`: `assertThat(mvc.get().uri("/x")).hasStatusOk().bodyJson().extractingPath("$.id").isEqualTo(1)`. `MockMvcTester` also does not throw on unresolved exceptions; it exposes them via `.hasFailed()`/`.failure()`.

## The proxy trap

`@MockitoSpyBean` wraps the *target* in a spy before the AOP proxies are applied, so `@Transactional`, `@Cacheable` and `@PreAuthorize` still work; `@MockitoBean` replaces the whole bean definition, so a mocked service has no transaction and no security — fine, that is what you asked for. The reverse trap: stubbing a method the real bean calls on itself (`when(service.inner())`) has no effect on `service.outer()` because self-invocation bypasses proxies ([[Spring AOP & Proxies]]).

## Code

The cache rule, in pure Java: a context is built per distinct configuration key, not per test class. Run it in your head before the build does it for real.

```java
import java.util.*;

record ContextKey(Set<Class<?>> classes, Map<String, String> properties, Set<String> mockedBeans) { }

/** Mirrors org.springframework.test.context.cache.DefaultContextCache: key equality decides reuse. */
class ContextCache {
    private final Map<ContextKey, String> contexts = new LinkedHashMap<>();
    private int builds, hits;

    String contextFor(ContextKey key) {
        String ctx = contexts.get(key);
        if (ctx != null) { hits++; return ctx; }
        builds++;
        ctx = "context#" + builds;                       // in Spring: SpringApplication.run or a slice
        contexts.put(key, ctx);
        return ctx;
    }
    String stats() { return "builds=" + builds + " hits=" + hits; }
}

class Demo {
    public static void main(String[] args) {
        ContextCache cache = new ContextCache();
        ContextKey base = new ContextKey(Set.of(Demo.class), Map.of("spring.profiles.active", "test"), Set.of());
        cache.contextFor(base);                                                   // builds=1
        cache.contextFor(base);                                                   // hit: another class, same key
        cache.contextFor(new ContextKey(base.classes(), base.properties(), Set.of("PanMasker")));   // new context
        cache.contextFor(new ContextKey(base.classes(), Map.of("spring.profiles.active", "test",
                "feature.x", "true"), Set.of()));                                  // new context
        System.out.println(cache.stats());                                        // builds=3 hits=1
    }
}
```

The three test shapes you write most, Boot 3.4+ / Boot 4 syntax:

```java
// snippet
@WebMvcTest(CustomerController.class)                       // Boot 4: org.springframework.boot.webmvc.test.autoconfigure
@Import(SecurityConfig.class)
class CustomerControllerTest {
    @Autowired MockMvcTester mvc;
    @MockitoBean CustomerService service;                    // replaces the bean in this slice's context

    @Test @WithMockUser(roles = "OPS")
    void masksPan() {
        when(service.find("c1")).thenReturn(new Customer("c1", "ABCDE1234F"));
        assertThat(mvc.get().uri("/customers/{id}", "c1"))
            .hasStatusOk()
            .bodyJson().extractingPath("$.pan").isEqualTo("XXXXX1234F");
    }
}

@DataJpaTest
@AutoConfigureTestDatabase(replace = AutoConfigureTestDatabase.Replace.NONE)
@Testcontainers
class LedgerRepositoryTest {
    @Container @ServiceConnection                            // Boot 3.1+: no @DynamicPropertySource needed
    static PostgreSQLContainer<?> pg = new PostgreSQLContainer<>("postgres:16");
    @Autowired LedgerRepository repo;
    @Autowired TestEntityManager em;

    @Test void findsPostedEntries() {
        em.persistAndFlush(new Entry("acc1", Status.POSTED));
        em.clear();                                          // force a real SELECT, not a cache hit
        assertThat(repo.findByAccountAndStatus("acc1", Status.POSTED)).hasSize(1);
    }
}

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class LedgerApiIT {
    @Autowired RestTestClient client;                        // Framework 7; Boot 3: TestRestTemplate
    @Test void rejectsUnauthenticated() {
        client.get().uri("/ledger/1").exchange().expectStatus().isUnauthorized();
    }
}
```

## Configuration

```yaml
# src/test/resources/application-test.yml
spring:
  jpa:
    show-sql: true
    properties:
      hibernate.generate_statistics: true     # assert query counts in repository tests
  kafka:
    bootstrap-servers: ${spring.embedded.kafka.brokers:localhost:9092}
  test:
    context:
      cache:
        maxSize: 32
logging:
  level:
    org.springframework.test.context.cache: DEBUG   # "Spring test ApplicationContext cache statistics"
```

## What changed in Spring 6 → 7

- **Framework 6.2:** `@MockitoBean`/`@MockitoSpyBean` in `spring-test` (also usable in `@TestConfiguration` and on fields of `@Configuration` test classes), `MockMvcTester` (AssertJ), `@TestBean` for a factory-method override, `BeanOverride` SPI. Boot 3.4 deprecated `@MockBean`.
- **Framework 7 / Boot 4.0:** `RestTestClient` — the blocking twin of `WebTestClient`, bound to `MockMvc` or a live server with the same fluent assertions. `@MockBean`/`@SpyBean` removed. Test slice annotations moved into per-technology modules (`spring-boot-webmvc-test`, `spring-boot-data-jpa-test` …) with new packages; `spring-boot-starter-test` still pulls the common ones. Jackson 3 `JacksonTester`. `@ServiceConnection` gains more container types.
- **Boot 4.1:** nothing structural; `@Async` context propagation makes `@WithMockUser` reach async code more reliably when the security context strategy is inheritable.

## Pitfalls

> [!warning] Common mistakes
> - **Context explosion.** Each unique `@MockitoBean` set or `properties` value is a new context. Group mocks into a shared `@TestConfiguration` and reuse one `@SpringBootTest` base class.
> - **`@DataJpaTest` on H2 while production is Postgres.** Native queries, `jsonb`, sequences and `ON CONFLICT` pass on H2 and fail in prod. Use Testcontainers with `replace = NONE`.
> - **Rolled-back tests hide missing transactions.** A test marked `@Transactional` rolls back, so a service method that forgot `@Transactional` still "works". Assert with `TransactionSynchronizationManager.isActualTransactionActive()` or test over a real port.
> - **First-level cache false positives.** Persisting and querying in the same `EntityManager` returns the cached instance; `em.flush(); em.clear();` before the assertion.
> - **`@WebMvcTest` without security config.** The slice applies Security auto-configuration with a default user; your `SecurityFilterChain` bean is not scanned unless `@Import`ed — tests pass with the wrong rules.
> - **`@DirtiesContext` as a fix.** It works by throwing the context away; the build time doubles. Find the state leak instead (static singletons, Kafka topics, Redis keys).

## How it shows up at work

The customer service's PAN masking is a textbook `@WebMvcTest`: the controller plus the `@ControllerAdvice` plus Jackson serialiser, with the service mocked, asserting the JSON shows `XXXXX1234F` — a unit test of the masking helper would miss the serialiser being registered. The ledger needs `@DataJpaTest` on a Postgres container because its posting uses `INSERT … ON CONFLICT` and a sequence per account. The dual-auth (customer JWT + S2S) security config deserves one `@SpringBootTest(RANDOM_PORT)` class that hits every public route with no token, a customer token, and an S2S token and asserts 401/403/200 — that single test would have caught a mis-ordered `requestMatchers` chain ([[Spring Security Architecture]]). For partner APIs, `@RestClientTest` with `MockRestServiceServer` tests the retry and `onStatus` mapping without a sandbox ([[HTTP Clients — RestClient, WebClient, RestTemplate]]).

## Interview questions

1. **`@SpringBootTest` vs `@WebMvcTest`?** Full auto-configured context vs the web layer only (controllers, advice, converters, security filters, MockMvc); slices are faster and force mocking of collaborators.
2. **How does Spring avoid restarting the context per test class?** `ContextCache` keyed by the merged configuration; identical keys share a context; `@DirtiesContext` evicts.
3. **`@MockitoBean` vs Mockito `@Mock`?** `@MockitoBean` replaces a bean *in the context* so other beans receive the mock; `@Mock` is a plain field with no container involvement.
4. **Why does `@DataJpaTest` roll back?** Each test runs in a transaction that defaults to rollback (`@Transactional` + `TransactionalTestExecutionListener`), keeping tests independent; `@Commit` opts out.
5. **What does `@ServiceConnection` replace?** The `@DynamicPropertySource` boilerplate mapping container host/port to `spring.datasource.url` etc.; Boot derives the connection details from the container type.
6. **`MockMvc` vs `TestRestTemplate`?** MockMvc calls the `DispatcherServlet` in-process (no server, no filters outside Spring's); a real port exercises Tomcat, servlet filters, compression and the actual HTTP stack.
7. **How do you test a `@PreAuthorize` rule?** `@WithMockUser(roles=…)` or `jwt()` request post-processor with `@SpringBootTest`/`@WebMvcTest` + `@EnableMethodSecurity` imported; expect `AccessDeniedException` → 403.
8. **How do you assert there is no N+1 in a repository test?** Hibernate `Statistics.getPrepareStatementCount()` before/after, or a datasource proxy counting queries.

## Related

### Prerequisites
- [[IoC Container & Dependency Injection]] · [[Spring MVC Request Lifecycle]] · [[@Transactional Internals]]

### Builds on this
- [[Spring Boot Testing]] — Boot-specific annotations and Testcontainers setup in depth
- [[JWT Resource Server & Method Security]] — `jwt()` post-processor, `@WithMockUser`
- [[Spring Data JPA Repositories]] · [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]
- [[HTTP Clients — RestClient, WebClient, RestTemplate]] — `@RestClientTest`

### Questions it answers
- [[Spring Interview Questions]] · [[Coding Exercises — Java & Spring]]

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
- [ ] How many distinct contexts does the ledger build start today (enable the cache DEBUG log and count)?
- [ ] Which repository tests still run on H2, and which of them use Postgres-only SQL?
