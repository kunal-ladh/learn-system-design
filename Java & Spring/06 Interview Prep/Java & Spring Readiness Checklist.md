---
title: "Java & Spring Readiness Checklist"
type: guide
category: Interview
tags: [guide, interview, checklist, java, spring]
aliases: [Java readiness, Spring readiness, Java & Spring self-assessment]
summary: "74 yes/no items an SDE-2 Java/Spring interview actually probes — language, JVM and collections, concurrency, Spring container and proxies, MVC/Data/Security, Boot internals, Kafka, SQS, and the production stories — each phrased as something you can do without notes and linked to the note that teaches it; score it weekly, and treat 80% with no red item in the container, transactions or Kafka rows as ready."
related: ["[[Java & Spring 6-Week Plan]]", "[[Coding Exercises — Java & Spring]]", "[[Core Java Interview Questions]]", "[[Spring Interview Questions]]", "[[Spring Boot Internals Interview Questions]]", "[[Kafka Interview Questions]]", "[[SQS Interview Questions]]"]
created: 2026-11-10
updated: 2026-11-10
---

# Java & Spring Readiness Checklist

> [!abstract] In one sentence
> Readiness is not "I read the vault" but "I can do these 74 things cold" — explain a mechanism in two minutes, draw it, name the trap and the fix, and tell the production story — so score honestly, date the red items, and reread only the notes behind them.

**Map:** [[Interview Prep MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Before scoring, guess your percentage. Then score. A gap of more than fifteen points either way is itself a finding: over-confidence means you need the mock rounds, under-confidence means you need the explain-back blocks, not more reading.

> [!tip] How to score
> Tick an item only if you can do it *without* opening the linked note. Score weekly on Sunday during the [[Java & Spring 6-Week Plan]] review; record the percentage in the weekly review note. Ready = 80% overall **and** every item in the Container & proxies, Transactions, and Kafka groups ticked. Items marked ★ are the ones interviewers at product companies ask first.

```mermaid
flowchart TD
    s(["Sunday review"]) --> score["tick what you can do cold"]
    score --> pct{"80% and the three<br/>critical groups green?"}
    pct -->|"no"| red["date each red item,<br/>reread only its note"]
    red --> ex["redo the matching exercise"]
    ex --> s
    pct -->|"yes"| mock["three mock rounds<br/>(Java, Spring, messaging)"]
    mock --> miss{"misses?"}
    miss -->|"yes"| red
    miss -->|"no"| ready(["ready: book the interviews"])
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java & Spring Readiness Checklist — Java & Spring Readiness Checklist.excalidraw]]
> [[Java & Spring Readiness Checklist — Java & Spring Readiness Checklist.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Java language (10)

- [ ] ★ Name the LTS versions with years and one headline feature each, and say why the team is on 17/21 — [[Java Release Timeline]]
- [ ] Write a stream pipeline with `groupingBy` + downstream collector, `partitioningBy` and `teeing` without looking up signatures — [[Collectors]], [[Streams API]]
- [ ] Explain when a lambda captures and why the captured variable must be effectively final; name three functional interfaces beyond `Function` — [[Lambdas & Functional Interfaces]]
- [ ] Write a record with a compact constructor that validates, and say two things a record cannot do — [[Records]]
- [ ] Write a sealed hierarchy and an exhaustive pattern-matching `switch` with a guard — [[Sealed Classes]], [[Switch Expressions & Patterns]], [[Pattern Matching]]
- [ ] Explain `Optional`'s intended use and three misuses — [[Optional]]
- [ ] Explain generics erasure, `? extends` versus `? super` (PECS), and why `List<Integer>` is not a `List<Number>` — [[Generics & Wildcards]]
- [ ] Explain checked versus unchecked exceptions and when to wrap, and what try-with-resources does with suppressed exceptions — [[Exceptions & Error Handling]]
- [ ] Say what changed between Java 21 and 25 in one minute, and what 26/27 add — [[Java 21]], [[Java 25]], [[Java 26]], [[Java 27]]
- [ ] Explain default and private interface methods and the diamond resolution rule — [[Interface Evolution — default, static & private methods]]

## JVM, memory and collections (12)

- [ ] ★ Walk through class loading (delegation, the three built-in loaders) and where a `NoClassDefFoundError` differs from `ClassNotFoundException` — [[JVM Architecture & Class Loading]]
- [ ] Explain tiered compilation, inlining and escape analysis, and what a deoptimisation is — [[JIT, Bytecode & the Interpreter]]
- [ ] ★ Explain happens-before, `volatile` versus `synchronized`, and the double-checked-locking fix — [[Java Memory Model]]
- [ ] ★ Compare G1, ZGC and Shenandoah (pause goals, generations, when to pick which) and read a GC log line — [[Garbage Collection — G1, ZGC, Shenandoah]]
- [ ] Size a container JVM: `MaxRAMPercentage`, Metaspace, thread stacks, direct memory, and what `OOMKilled` without a heap dump means — [[JVM Flags & Tuning]]
- [ ] Find a leak from a heap dump: dominator tree, the usual suspects (static maps, listeners, `ThreadLocal`, unbounded caches) — [[Memory Leaks & Profiling]]
- [ ] Draw the bytes of `Integer`, `Long`, `String` and `HashMap.Node`, and say what compact object headers change — [[Object Layout & Compact Headers]]
- [ ] Explain the `Integer` cache, unboxing NPEs, the `remove(int)` overload and why `BigDecimal.equals` is wrong for money — [[Boxing, Integer Cache & Numeric Pitfalls]]
- [ ] ★ Walk `HashMap.put` and `get` including hash spreading, treeification and resize; state the `equals`/`hashCode` contract and one violation that loses entries — [[HashMap Internals]], [[equals & hashCode Contract]]
- [ ] Explain how `ConcurrentHashMap` achieves concurrency (CAS on empty bins, bin locks, `computeIfAbsent` atomicity and its pitfall) — [[ConcurrentHashMap Internals]]
- [ ] Choose between `ArrayList`, `LinkedList` and `ArrayDeque` with the memory numbers; explain `TreeMap`'s `floorKey`/`ceilingKey` uses — [[ArrayList, LinkedList & ArrayDeque]], [[TreeMap & Sorted Collections]]
- [ ] Explain compact strings, interning, `String.hashCode` caching and why `+` in a loop is fine now but `StringBuilder` still matters — [[String Internals & String Pool]]

## Concurrency (7)

- [ ] ★ Explain `ThreadPoolExecutor`'s core/max/queue interaction and why a bounded queue with max > core behaves the way it does; name the rejection policies — [[Executors & Thread Pools]]
- [ ] Compose three async calls with `CompletableFuture`, handle errors, add a timeout, and say which thread runs each stage — [[CompletableFuture]]
- [ ] Compare `synchronized`, `ReentrantLock`, `ReadWriteLock`, `StampedLock` and atomics; explain `LongAdder` — [[Locks & Atomics]]
- [ ] ★ Explain virtual threads: carrier threads, parking, pinning (and JEP 491), when they help and when they do not — [[Virtual Threads]]
- [ ] Explain structured concurrency and scoped values and their status (still preview through Java 27) — [[Structured Concurrency & Scoped Values]]
- [ ] Write a thread-safe LRU and say why `get` needs an exclusive lock — [[Coding Exercises — Java & Spring]]
- [ ] Explain why `@Async` and `SecurityContextHolder`/MDC lose context across threads and how to propagate it — [[Scheduling & @Async]]

## Spring container and proxies (8) — critical group

- [ ] ★ Narrate the bean lifecycle from `BeanDefinition` to destruction, naming `BeanFactoryPostProcessor`, `BeanPostProcessor`, `@PostConstruct`, `InitializingBean`, `SmartInitializingSingleton` — [[Bean Lifecycle]], [[IoC Container & Dependency Injection]]
- [ ] Explain singleton versus prototype versus request scope and how a prototype is injected into a singleton correctly — [[Bean Scopes]]
- [ ] ★ Explain JDK versus CGLIB proxies, the self-invocation trap, and which annotations depend on it — [[Spring AOP & Proxies]]
- [ ] Explain why `@Configuration` classes are subclassed and what `proxyBeanMethods = false` changes — [[@Configuration, @Bean & CGLIB Proxies]]
- [ ] Argue constructor injection over field injection with three concrete reasons — [[Constructor vs Field Injection]]
- [ ] Explain how a circular dependency is resolved for singletons, why it fails for constructor injection, and the `@Lazy` fix — [[Circular Dependencies]]
- [ ] Explain `ApplicationContext` versus `BeanFactory`, component scanning filters and stereotype semantics — [[ApplicationContext vs BeanFactory]], [[Component Scanning & Stereotypes]]
- [ ] Write a `BeanPostProcessor` that wraps annotated beans in a proxy — [[Coding Exercises — Java & Spring]]

## Transactions (4) — critical group

- [ ] ★ Explain `@Transactional` as an interceptor: `TransactionInterceptor`, `PlatformTransactionManager`, thread-bound resources, rollback rules (runtime versus checked) — [[@Transactional Internals]]
- [ ] ★ Explain every propagation level with a case where it matters (`REQUIRES_NEW` for audit, `NOT_SUPPORTED`, `NESTED`) and the four isolation levels with their anomalies — [[Transaction Propagation & Isolation]]
- [ ] Explain `readOnly = true` effects in Hibernate and why a `@Transactional` method calling `this.other()` has no transaction — [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]
- [ ] Explain `@TransactionalEventListener` phases and why publishing in a transaction needs `AFTER_COMMIT` — [[Spring Events]]

## MVC, Data and Security (9)

- [ ] ★ Walk a request through `DispatcherServlet`: handler mapping, argument resolvers, message converters, `@ControllerAdvice`, `ProblemDetail` — [[Spring MVC Request Lifecycle]], [[Argument Resolvers & Message Converters]], [[Exception Handling & ProblemDetail]]
- [ ] Explain Bean Validation groups, `@Valid` versus `@Validated`, and where validation runs for request bodies and service methods — [[Bean Validation]]
- [ ] Choose between `RestClient`, `WebClient` and `RestTemplate`; set timeouts correctly; explain idempotent retries — [[HTTP Clients — RestClient, WebClient, RestTemplate]], [[Resilience — @Retryable & @ConcurrencyLimit]]
- [ ] Explain how a Spring Data repository becomes a proxy, how derived queries are built, and what `save` does — [[Spring Data JPA Repositories]]
- [ ] ★ Explain N+1 with four fixes, `LazyInitializationException`, and the open-in-view trade-off — [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]
- [ ] Size a Hikari pool and read its `active`/`pending`/`timeout` metrics — [[HikariCP & Connection Pools]]
- [ ] ★ Walk a request through the security filter chain, naming the filter for 401 versus 403 — [[Spring Security Architecture]]
- [ ] Explain JWT validation on a resource server, what is not validated by default, and how `@PreAuthorize` works — [[JWT Resource Server & Method Security]]
- [ ] Explain HTTP interface clients and API versioning in Framework 7 — [[HTTP Interface Clients & API Versioning]]

## Spring Boot internals (8)

- [ ] ★ Explain auto-configuration end to end: the imports file, `@Conditional` evaluation order, `@ConditionalOnMissingBean`, the condition evaluation report — [[How Auto-Configuration Works]], [[Conditional Annotations]]
- [ ] Narrate `SpringApplication.run` from `SpringApplicationRunListeners` to `finishRefresh` and where the web server starts — [[SpringApplication Startup Sequence]]
- [ ] Recite the configuration precedence order top five and explain profile-specific files and `spring.config.import` — [[Externalised Configuration Precedence]], [[Profiles, Properties & @ConfigurationProperties]]
- [ ] Explain Boot 4 starters and modularisation, and what moved out of `spring-boot-autoconfigure` — [[Starters & Boot 4 Modularisation]]
- [ ] Explain Tomcat's thread model, the acceptor/poller/worker split, and what virtual threads change — [[Embedded Servers & Thread Pools]], [[Virtual Threads in Spring Boot]]
- [ ] Wire health groups, liveness/readiness and graceful shutdown to Kubernetes probes — [[Actuator, Health & Metrics]], [[Graceful Shutdown & Kubernetes Probes]]
- [ ] Explain Micrometer observations, trace/metric export to OpenTelemetry, and what `management.tracing.export.enabled` does — [[Observability — Micrometer & OpenTelemetry]]
- [ ] Write a custom auto-configuration with a conditional bean and test it with `ApplicationContextRunner` — [[Coding Exercises — Java & Spring]], [[Spring Boot Testing]]

## Kafka (7) — critical group

- [ ] ★ Explain topics, partitions, replication, ISR and `acks`/`min.insync.replicas` interaction — [[Kafka Architecture]], [[Topics, Partitions & Replication]]
- [ ] Explain producer batching, `linger.ms`, compression (ZSTD), idempotence and the ordering guarantees per partition — [[Kafka Producers]]
- [ ] ★ Explain consumer groups, offsets, commit strategies and what happens on a crash between processing and commit — [[Kafka Consumers & Consumer Groups]], [[Offsets & Commit Strategies]]
- [ ] ★ Explain eager versus cooperative-sticky versus KIP-848 rebalancing, the timeouts that trigger a rebalance, and static membership — [[Rebalancing Protocols]]
- [ ] Explain at-least-once, at-most-once, exactly-once, the idempotent producer and transactions, and the consumer-side idempotency table — [[Delivery Semantics & Exactly-Once in Kafka]], [[Kafka Transactions & Idempotent Producer]]
- [ ] Configure a Spring Kafka listener with manual acks, `DefaultErrorHandler`, back-off and a DLT; explain `@RetryableTopic` — [[Spring Kafka Essentials]], [[Spring Kafka Error Handling, Retries & DLT]]
- [ ] Say what KRaft changed, what Kafka 4.x removed, and what share groups are for — [[KRaft & Kafka 4.x]], [[Queues for Kafka (Share Groups)]]

## SQS and messaging patterns (5)

- [ ] ★ Explain standard versus FIFO, visibility timeout, long polling, DLQ redrive and `maxReceiveCount` with the numbers — [[SQS Fundamentals]], [[SQS Standard vs FIFO]], [[Visibility Timeout, DLQ & Redrive]]
- [ ] Explain the SQS + Lambda flow (batch size, partial batch failure, concurrency) and when SnapStart helps — [[SQS and AWS Lambda]]
- [ ] Write an idempotent consumer and explain the outbox pattern — [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]], [[Messaging Reliability Patterns]]
- [ ] Compare Kafka, SQS, RabbitMQ and Redis Streams on ordering, retention, replay, fan-out and operations — [[Kafka vs SQS vs RabbitMQ vs Redis Streams]]
- [ ] Configure SQS listeners with Spring Cloud AWS and explain acknowledgement modes — [[SQS with Spring Cloud AWS]]

## Production stories you can tell in two minutes (4)

- [ ] The Boot 2 → 3 migration: what broke, the order of operations, the rollback plan — [[Spring Boot 2 to 3 Migration]]
- [ ] What a Boot 3 → 4 migration would involve for your services and what you would gain — [[Spring Boot 3 to 4 Migration]], [[Spring Boot 4.0 — What Changed]], [[Spring Boot 4.1 — What Changed]]
- [ ] The consumer-rebalance incident, told as mechanism → symptom → fix → prevention — [[Rebalancing Protocols]], [[Kafka Operations — Lag, Hot Partitions & Monitoring]]
- [ ] A performance investigation on a Spring Boot service: what you measured first, what you changed, the number before and after — [[Performance Tuning a Spring Boot Service]]

## Score log

| Date | Score | Red items in critical groups | Next action |
|---|---|---|---|
| | /74 | | |

## Related

- [[Java & Spring 6-Week Plan]] — where each group is scheduled
- [[Coding Exercises — Java & Spring]] — the hands-on items referenced above
- Question banks: [[Core Java Interview Questions]], [[Spring Interview Questions]], [[Spring Boot Internals Interview Questions]], [[Kafka Interview Questions]], [[SQS Interview Questions]]

## Open questions
- [ ] Which three items would the hiring manager at your target company ask first? Tag them ★ if they are not already, and do those in week 1 regardless of the plan.
- [ ] After the first mock round: which group had the most misses, and does the plan's week order still make sense?
