---
title: Spring Interview Questions
type: guide
category: Interview
tags: [guide, interview]
aliases: [Spring Q&A, Spring Framework interview prep, Spring interview questions]
summary: "Sixty Spring questions grouped the way interviews run — container and bean lifecycle, proxies and AOP, transactions, MVC and HTTP clients, Spring Data and JPA, Security and JWT, events, caching, async and resilience, testing, and what changed in Spring 6 → 7 — each answered in 2–5 lines with the note that holds the follow-up."
related: ["[[Core Java Interview Questions]]", "[[Spring Boot Internals Interview Questions]]", "[[Bean Lifecycle]]", "[[@Transactional Internals]]", "[[Spring Security Architecture]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Spring Interview Questions

> [!abstract] In one sentence
> Sixty questions where the right answer always names the mechanism — the `BeanPostProcessor`, the proxy, the `TransactionInterceptor`, the filter chain — because every Spring interview is really one question asked sixty ways: "do you know what the annotation does when it runs?"

**Map:** [[Interview Prep MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Before reading any answer, say what happens when a `@Transactional` method calls another `@Transactional` method on `this`. If you got it, half of this guide is revision; if not, start with the proxy block.

> [!tip] How to use this guide
> Spring interviewers chain: annotation → proxy → where it breaks → how you found it in production. Give the mechanism, then the trap, then stop; the linked note has the production story.

```mermaid
flowchart LR
    c["Container &<br/>lifecycle"] --> p["Proxies &<br/>AOP"]
    p --> t["Transactions"]
    t --> w["MVC & HTTP<br/>clients"]
    w --> d["Data & JPA"]
    d --> s["Security"]
    s --> x["Events, cache,<br/>async, resilience"]
    x --> te["Testing"]
    te --> v["Spring 6 → 7"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Interview Questions — Spring Interview Questions.excalidraw]]
> [[Spring Interview Questions — Spring Interview Questions.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Container and bean lifecycle

1. **What is inversion of control, concretely?** The container instantiates and wires objects from bean definitions instead of your code calling `new`; dependencies are declared (constructor parameters) and resolved by type, then by qualifier, then by name. → [[IoC Container & Dependency Injection]]
2. **`BeanFactory` vs `ApplicationContext`?** The factory is lazy instantiation and lookup; the context adds eager singleton creation, `BeanPostProcessor` auto-registration, events, i18n, resource loading and environment. Always the context in applications. → [[ApplicationContext vs BeanFactory]]
3. **Walk through the bean lifecycle.** Definition loaded → `BeanFactoryPostProcessor`s (e.g. property placeholder) → instantiation → dependency injection → `Aware` callbacks → `BeanPostProcessor.postProcessBeforeInitialization` → `@PostConstruct` / `afterPropertiesSet` / init-method → `postProcessAfterInitialization` (proxies created here) → in use → `@PreDestroy` / `destroy`. → [[Bean Lifecycle]]
4. **What is a `BeanPostProcessor` and name three built-in ones.** A hook that can wrap or replace every bean after creation: `AutowiredAnnotationBeanPostProcessor` (injection), `CommonAnnotationBeanPostProcessor` (`@PostConstruct`), `AnnotationAwareAspectJAutoProxyCreator` (AOP proxies). → [[Bean Lifecycle]]
5. **Bean scopes and the prototype-in-singleton trap?** singleton (default), prototype, request, session, application, websocket. A prototype injected into a singleton is created once; use `ObjectProvider`, a scoped proxy or `@Lookup`. → [[Bean Scopes]]
6. **Constructor vs field injection?** Constructor: mandatory dependencies, immutability, testable without the container, circular dependencies fail fast. Field injection hides dependencies and needs reflection. Setter for optional ones. → [[Constructor vs Field Injection]]
7. **How does Spring resolve two beans of the same type?** `@Primary`, then `@Qualifier`, then parameter name as a fallback; otherwise `NoUniqueBeanDefinitionException`. Collections of the type inject all beans, ordered by `@Order`. → [[IoC Container & Dependency Injection]]
8. **What is a circular dependency and why did Boot 2.6 start rejecting them?** A needs B needs A. Spring could resolve it for singletons via early references (field/setter injection only); Boot 2.6 disabled that by default because it hides design problems and breaks with proxies. Fix with `@Lazy`, `ObjectProvider` or a refactor. → [[Circular Dependencies]]
9. **`@Component` vs `@Bean`?** `@Component` on your class, picked up by scanning; `@Bean` on a method in a `@Configuration`, for third-party types or when construction needs logic. Stereotypes (`@Service`, `@Repository`, `@Controller`) are `@Component` with meaning: `@Repository` adds exception translation. → [[Component Scanning & Stereotypes]]
10. **Why is `@Configuration` proxied with CGLIB?** So that calling one `@Bean` method from another returns the singleton instead of a new object; `proxyBeanMethods = false` ("lite" mode) skips it and makes inter-method calls plain Java calls. → [[@Configuration, @Bean & CGLIB Proxies]]
11. **`@PostConstruct` vs `InitializingBean` vs `@Bean(initMethod)`?** Same phase, called in that order; `@PostConstruct` is the usual choice; none of them run inside the proxy, so `@Transactional` on an init method does nothing. → [[Bean Lifecycle]]
12. **How do profiles and `@ConfigurationProperties` interact with the container?** `@Profile` filters bean definitions at registration; `@ConfigurationProperties` beans are bound by a `BeanPostProcessor` after creation, validated with `@Validated`. → [[Profiles, Properties & @ConfigurationProperties]]

## Proxies and AOP

13. **JDK dynamic proxy vs CGLIB — which does Spring use?** JDK proxies implement interfaces; CGLIB subclasses the class. Boot defaults to CGLIB (`proxyTargetClass=true`), so final classes and final methods cannot be advised, and the proxy calls the real constructor only once (the subclass constructor runs with null fields via Objenesis). → [[Spring AOP & Proxies]]
14. **What is the self-invocation problem?** `this.method()` bypasses the proxy, so `@Transactional`, `@Cacheable`, `@Async`, `@Retryable` on the called method are ignored. Fix: move the method to another bean, inject yourself via `ObjectProvider`, or use `AopContext.currentProxy()` with `exposeProxy`. → [[Spring AOP & Proxies]]
15. **Which AOP pointcuts does Spring support and what can it not advise?** Method execution on Spring beans only: no field access, no constructors, no `private` methods, no calls within the same object. Full AspectJ weaving removes those limits. → [[Spring AOP & Proxies]]
16. **Advice types and the order of execution?** `@Around` wraps `@Before`, `@AfterReturning` / `@AfterThrowing`, `@After`; multiple aspects order by `@Order`, lowest first on the way in. → [[Spring AOP & Proxies]]
17. **How would you implement a custom annotation that times a method?** An `@Aspect` with `@Around("@annotation(Timed)")`, or a `BeanPostProcessor` that wraps annotated beans in a proxy — the second shows you understand what the first does. → [[Reflection & Annotations]]

## Transactions

18. **What does `@Transactional` do when it runs?** The `TransactionInterceptor` on the proxy asks the `PlatformTransactionManager` for a transaction per the propagation, binds the connection/`EntityManager` to the thread (`TransactionSynchronizationManager`), invokes the method, commits on return, rolls back on `RuntimeException`/`Error` by default. → [[@Transactional Internals]]
19. **Why does a checked exception not roll back by default?** Historical EJB rule: checked exceptions are "business outcomes". Use `rollbackFor = Exception.class` or throw unchecked. → [[@Transactional Internals]]
20. **Propagation levels — explain `REQUIRED`, `REQUIRES_NEW`, `NESTED`, `MANDATORY`, `NOT_SUPPORTED`.** Join or create; always create and suspend the outer; savepoint inside the outer (JDBC only); must already exist; run without a transaction (suspend). `REQUIRES_NEW` takes a second connection — watch the pool. → [[Transaction Propagation & Isolation]]
21. **What is `UnexpectedRollbackException`?** An inner `REQUIRED` method threw, marked the shared transaction rollback-only, the outer caught the exception and tried to commit. Catching inside the same transaction does not un-mark it. → [[Transaction Propagation & Isolation]]
22. **Isolation levels and the default?** `DEFAULT` = the database's (Postgres: read committed). `READ_COMMITTED`, `REPEATABLE_READ`, `SERIALIZABLE`; choose per use case and prefer optimistic locking (`@Version`) for lost-update protection. → [[Transaction Propagation & Isolation]]
23. **`@Transactional(readOnly = true)` — what does it actually do?** Hint to the driver/Hibernate: flush mode `MANUAL`, possible routing to a replica, Postgres read-only transaction. It does not prevent writes everywhere. → [[@Transactional Internals]]
24. **Where should the transaction boundary be?** The service method that owns the use case; not controllers (serialisation inside a transaction), not repositories (too small to be atomic). Keep remote calls and message publishing outside or use an outbox. → [[Messaging Reliability Patterns]]
25. **How do transactions interact with `@Async` or a new thread?** They do not: the transaction is thread-bound; the async method runs with no transaction unless annotated itself, and the caller's commit is independent. → [[Scheduling & @Async]]

## MVC and HTTP clients

26. **Trace a request through Spring MVC.** Servlet container → filter chain → `DispatcherServlet` → `HandlerMapping` (`RequestMappingHandlerMapping`) → `HandlerAdapter` → argument resolvers → controller → return value handler / `HttpMessageConverter` → `ViewResolver` or response body → `HandlerExceptionResolver` on error. → [[Spring MVC Request Lifecycle]]
27. **Filter vs interceptor vs `@ControllerAdvice`?** Servlet-level, before Spring (auth, logging); Spring-level around handler execution with access to the handler; cross-cutting controller concerns (exception handling, binding). → [[Spring MVC Request Lifecycle]]
28. **How does `@RequestBody` become an object?** `RequestResponseBodyMethodProcessor` picks an `HttpMessageConverter` by content type — Jackson for JSON (Jackson 3 in Boot 4); validation via `@Valid` runs after conversion. → [[Argument Resolvers & Message Converters]]
29. **How do you return RFC 9457 problem details?** `ProblemDetail` return type or `ResponseEntityExceptionHandler` with `spring.mvc.problemdetails.enabled=true`; `ErrorResponseException` for custom errors. → [[Exception Handling & ProblemDetail]]
30. **Bean Validation — where do `@Valid` and `@Validated` differ?** `@Valid` cascades on a parameter or field; `@Validated` on a class enables method validation (constraints on parameters) through a proxy, and supports groups. → [[Bean Validation]]
31. **`RestTemplate` vs `RestClient` vs `WebClient`?** Legacy blocking template (maintenance mode); the fluent blocking client since Framework 6.1 — use this; the reactive client for WebFlux or streaming. → [[HTTP Clients — RestClient, WebClient, RestTemplate]]
32. **What are HTTP interface clients and how are they wired in Boot 4?** A Java interface with `@GetExchange`-style methods implemented by a proxy over `RestClient`/`WebClient`; Boot 4's `@ImportHttpServices` groups them with shared base URLs and client settings. → [[HTTP Interface Clients & API Versioning]]
33. **How does API versioning work in Framework 7?** `configureApiVersioning` in `WebMvcConfigurer` chooses the resolver (header, query, path, media type); `@RequestMapping(version = "1.0")` selects handlers; clients send the version through `RestClient`'s `apiVersion`. → [[HTTP Interface Clients & API Versioning]]
34. **Where do you put timeouts and retries on an HTTP client?** Connect and read timeouts on the request factory (`JdkClientHttpRequestFactory`, Apache); retries at the call site with Framework 7's `@Retryable`/`RetryTemplate` or Resilience4j, only for idempotent calls. → [[Resilience — @Retryable & @ConcurrencyLimit]]

## Data and JPA

35. **How does Spring Data derive a query from a method name?** Parses `findByAccountIdAndStatusOrderByCreatedAtDesc` into a JPQL criteria; `@Query` for anything non-trivial; projections and `Pageable`/`Slice` for paging. → [[Spring Data JPA Repositories]]
36. **What is the N+1 problem and three fixes?** One query for the parents, one per child collection. `JOIN FETCH` / `@EntityGraph`, batch fetching (`default_batch_fetch_size`), or a DTO projection query. → [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]
37. **`LazyInitializationException` — cause and the wrong fix?** Accessing a lazy association after the persistence context closed. The wrong fix is Open Session in View (`spring.jpa.open-in-view=true`, the default); the right one is fetching in the transaction or mapping to DTOs. → [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]
38. **`save()` vs `persist()` vs `merge()`?** `save` calls `persist` for new entities and `merge` for detached ones (by id/version), returning a managed copy; dirty checking makes explicit saves unnecessary inside a transaction. → [[Spring Data JPA Repositories]]
39. **Optimistic vs pessimistic locking in JPA?** `@Version` with `OptimisticLockException` on stale updates (retry); `@Lock(PESSIMISTIC_WRITE)` issues `SELECT ... FOR UPDATE`; prefer optimistic for low contention like account balances with retries. → [[Transaction Propagation & Isolation]]
40. **What does `@Repository` do beyond `@Component`?** `PersistenceExceptionTranslationPostProcessor` translates provider exceptions into Spring's `DataAccessException` hierarchy. → [[Component Scanning & Stereotypes]]
41. **How do Spring Data AOT repositories in Framework 7 help?** Repository query derivation is done at build time, generating code instead of runtime proxies — faster startup and native-image friendliness. → [[Spring Data JPA Repositories]]

## Security

42. **Walk through the Spring Security filter chain.** `DelegatingFilterProxy` → `FilterChainProxy` → the `SecurityFilterChain` matching the request → filters in order (`SecurityContextHolderFilter`, CORS, CSRF, authentication filters, `ExceptionTranslationFilter`, `AuthorizationFilter`); the `SecurityContext` holds the `Authentication`. → [[Spring Security Architecture]]
43. **How is a JWT validated in a resource server?** `BearerTokenAuthenticationFilter` extracts the token; `JwtDecoder` (Nimbus) checks signature against the JWK set or a shared secret, `exp`, `iss`, `aud` via `OAuth2TokenValidator`; a `JwtAuthenticationConverter` maps claims to authorities. → [[JWT Resource Server & Method Security]]
44. **`@PreAuthorize` vs URL rules?** URL rules (`authorizeHttpRequests`) protect endpoints coarsely; method security (`@EnableMethodSecurity`, `@PreAuthorize("hasRole('ADMIN') or #id == principal.id")`) protects service methods with SpEL — and runs through a proxy, so self-invocation applies. → [[JWT Resource Server & Method Security]]
45. **Why disable CSRF on a stateless JWT API, and when must you not?** CSRF defends cookie-based sessions; a bearer token in a header is not sent automatically by the browser. If the token is in a cookie, keep CSRF on. → [[Spring Security Architecture]]
46. **Where do you store the security context in a virtual-thread or async handler?** `SecurityContextHolder` is thread-local by default; use `MODE_INHERITABLETHREADLOCAL` carefully or the `DelegatingSecurityContextExecutor`; Boot 4.1 propagates context for `@Async`. → [[JWT Resource Server & Method Security]]
47. **How do you issue and validate tokens between your own services?** Your IAM service signs (RS256/ES256), publishes a JWK set; resource servers cache the JWKs and validate locally; rotate keys with `kid`; keep lifetimes short and use audience per service. → [[JWT Resource Server & Method Security]]

## Events, caching, async and resilience

48. **How do Spring events work and when are listeners called?** `ApplicationEventPublisher.publishEvent` dispatches synchronously on the caller's thread to `@EventListener` methods; `@TransactionalEventListener(phase = AFTER_COMMIT)` defers until the transaction commits — the in-process outbox-lite. → [[Spring Events]]
49. **`@Async` — what does it need and what breaks it?** `@EnableAsync`, a `TaskExecutor` bean (Boot provides `applicationTaskExecutor`), a public method on a proxied bean called from another bean, a return type of `void`, `Future` or `CompletableFuture`; exceptions on `void` methods go to `AsyncUncaughtExceptionHandler`. → [[Scheduling & @Async]]
50. **`@Scheduled` — fixed rate vs fixed delay vs cron, and on Kubernetes?** Rate ignores run time, delay waits after completion, cron is wall-clock; with several pods every pod runs it — use ShedLock or a leader, or a Kubernetes CronJob. → [[Scheduling & @Async]]
51. **`@Cacheable`, `@CachePut`, `@CacheEvict` — the mechanics and the trap?** Proxy-based: cache key from parameters (`KeyGenerator` or `key = "#id"`), `CacheManager` backed by Caffeine or Redis; self-invocation and caching `null`/exceptions are the traps; `sync = true` collapses stampedes per key. → [[Spring Cache Abstraction]]
52. **What do `@Retryable` and `@ConcurrencyLimit` in Framework 7 add?** Core retry (`@EnableResilientMethods`) with backoff and `includes`/`excludes`, and a per-method concurrency cap (a semaphore around the proxy) — the virtual-thread-era replacement for pool sizes. → [[Resilience — @Retryable & @ConcurrencyLimit]]

## Testing

53. **`@SpringBootTest` vs slice tests?** Full context (slow, cached across tests with the same configuration) vs `@WebMvcTest`, `@DataJpaTest`, `@JsonTest` loading only one layer; mock the rest with `@MockitoBean` (Boot 3.4+, replacing `@MockBean`). → [[Testing Spring Applications]]
54. **How do you test against a real database or broker?** Testcontainers with `@ServiceConnection` (Boot 3.1+) so the container's URL is injected; `@DynamicPropertySource` before that. Reuse containers across the suite. → [[Spring Boot Testing]]
55. **Why is the test context cached and when does it break?** One context per unique configuration (profiles, properties, mocks); `@MockitoBean` and `@DirtiesContext` create new contexts, so a suite with many different mock sets starts many contexts. → [[Testing Spring Applications]]
56. **How do you test a `@Transactional` rollback?** Not with `@Transactional` on the test (it rolls back everything and hides the behaviour); call the service from a non-transactional test and assert the state, or use `TransactionTemplate`. → [[Testing Spring Applications]]

## Spring 6 → 7

57. **What did JSpecify null-safety change?** Spring's APIs are `@NullMarked`; parameters and returns are non-null unless `@Nullable`; IDEs and NullAway flag misuse; your own code can adopt the same annotations at package level. → [[Null Safety with JSpecify]]
58. **What is `BeanRegistrar`?** A programmatic, AOT-friendly way to register beans from a `@Configuration` via `@Import(MyRegistrar.class)`, replacing many `ImportBeanDefinitionRegistrar` uses with a typed `BeanRegistry` API. → [[IoC Container & Dependency Injection]]
59. **Which removals in Framework 7 are likely to hit a Boot 3 service?** Deprecated `RestTemplate` conveniences and XML config paths remain, but Jackson 2 support in Spring Web, `javax.annotation` compatibility shims, and older `HttpMessageConverter` constructors are gone or replaced; test with the last 6.2 first and fix every deprecation warning. → [[Spring Boot 3 to 4 Migration]]
60. **`RestTestClient` — what is it for?** A `RestClient`-based test client (Framework 7) that works against MockMvc or a running server, replacing `WebTestClient` for servlet apps that do not want the reactive dependency. → [[Testing Spring Applications]]

## Related
### Prerequisites
- [[Core Java Interview Questions]]
- [[Bean Lifecycle]]
- [[Spring AOP & Proxies]]
### Builds on this
- [[Spring Boot Internals Interview Questions]]
- [[Java & Spring Readiness Checklist]]
- [[Coding Exercises — Java & Spring]]
### Notes this guide draws on
- [[IoC Container & Dependency Injection]]
- [[Bean Scopes]]
- [[Constructor vs Field Injection]]
- [[Circular Dependencies]]
- [[@Configuration, @Bean & CGLIB Proxies]]
- [[@Transactional Internals]]
- [[Transaction Propagation & Isolation]]
- [[Spring MVC Request Lifecycle]]
- [[HTTP Clients — RestClient, WebClient, RestTemplate]]
- [[HTTP Interface Clients & API Versioning]]
- [[Spring Data JPA Repositories]]
- [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]
- [[Spring Security Architecture]]
- [[JWT Resource Server & Method Security]]
- [[Spring Events]]
- [[Spring Cache Abstraction]]
- [[Scheduling & @Async]]
- [[Resilience — @Retryable & @ConcurrencyLimit]]
- [[Testing Spring Applications]]
- [[Null Safety with JSpecify]]

## Personal understanding

> [!question] Explain it without the note
> Pick five questions at random, answer them aloud, then check. Write the ones you missed here with the date.

### Mastery checklist
- [ ] I can explain the proxy mechanism once and apply it to `@Transactional`, `@Cacheable`, `@Async` and `@PreAuthorize`
- [ ] I can draw the bean lifecycle and the MVC request path from memory
- [ ] I can state every propagation level and the `UnexpectedRollbackException` scenario
- [ ] I can describe JWT validation in our IAM setup end to end
- [ ] I can name three Framework 7 changes and their migration impact

## Open questions
- [ ] Which five of these did I miss on the first pass, and which notes did that point to?

Sources:
- https://docs.spring.io/spring-framework/reference/
- https://github.com/spring-projects/spring-framework/wiki/What's-New-in-Spring-Framework-7.x
- https://docs.spring.io/spring-security/reference/servlet/oauth2/resource-server/jwt.html
