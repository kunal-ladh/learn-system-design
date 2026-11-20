---
title: "Java & Spring 6-Week Plan"
type: guide
category: Interview
tags: [guide, interview, plan, java, spring]
aliases: [Java & Spring study plan, Six-week Java plan, Java Spring schedule]
summary: "Six weeks, about ten hours each, that walk the vault in dependency order — Java language and versions, JVM internals and collections, concurrency and the Spring container, MVC/Data/Security and Boot internals, Kafka and SQS, then migration stories and mock rounds — with the notes to read in order, one exercise per week from the coding set, a milestone you can test, and the review habit that keeps earlier weeks alive."
related: ["[[Java & Spring Readiness Checklist]]", "[[Coding Exercises — Java & Spring]]", "[[Core Java Interview Questions]]", "[[Spring Interview Questions]]", "[[Java Release Timeline]]", "[[Spring Boot Internals Interview Questions]]", "[[Kafka Interview Questions]]", "[[SQS Interview Questions]]"]
created: 2026-11-10
updated: 2026-11-10
---

# Java & Spring 6-Week Plan

> [!abstract] In one sentence
> Read the vault in the order the concepts depend on each other — language before internals, internals before concurrency, the container before the annotations built on it, Boot after the framework it configures, messaging last — and turn every week into something testable: a coding exercise, a question-bank pass, and a two-minute explanation of the week's hardest mechanism to someone else.

**Map:** [[Interview Prep MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You have ten hours this week. Would you rather read all twenty version notes from [[Java 8]] to [[Java 27]], or three theme notes plus the [[Java Release Timeline]]? The plan below picks the second for week 1 and tells you why; decide whether you agree before reading it.

> [!tip] How the weeks work
> Each week has reading (in order; the first notes are prerequisites of the later ones), one exercise from [[Coding Exercises — Java & Spring]], a milestone, and a review slot. Mark notes `reading` → `understood` in their frontmatter as you go; the `Revision Queue` on the dashboard uses `next_review` to bring the older weeks back. If a week overruns, cut the "if time" items, never the exercise or the milestone.

```mermaid
flowchart LR
    w1["Week 1<br/>Java language<br/>& versions"] --> w2["Week 2<br/>JVM, memory,<br/>collections"]
    w2 --> w3["Week 3<br/>Concurrency &<br/>Spring container"]
    w3 --> w4["Week 4<br/>MVC, Data, Security,<br/>Boot internals"]
    w4 --> w5["Week 5<br/>Kafka & SQS"]
    w5 --> w6["Week 6<br/>Migrations, Boot 4,<br/>mock rounds"]
    w6 --> r["Readiness<br/>Checklist >= 80%"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java & Spring 6-Week Plan — Java & Spring 6-Week Plan.excalidraw]]
> [[Java & Spring 6-Week Plan — Java & Spring 6-Week Plan.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Week 1 — Java language and the release train (10 h)

The goal is to speak about Java versions with dates and JEP numbers, and to use the post-8 language fluently. Read in this order:

1. [[Java Release Timeline]] — the whole train on one page; memorise the LTS list (8, 11, 17, 21, 25) and the headline feature per LTS.
2. [[Lambdas & Functional Interfaces]] → [[Streams API]] → [[Collectors]] → [[Optional]] — the Java 8 core, which every later note assumes.
3. [[Records]] → [[Sealed Classes]] → [[Pattern Matching]] → [[Switch Expressions & Patterns]] — the 14–21 language arc, best learned together.
4. [[var & Local Type Inference]], [[Text Blocks & String Methods]], [[Interface Evolution — default, static & private methods]], [[Enums]], [[Generics & Wildcards]], [[Immutability in Java]], [[Exceptions & Error Handling]], [[Date and Time API]].
5. Version notes for the LTS releases only: [[Java 8]], [[Java 11]], [[Java 17]], [[Java 21]], [[Java 25]]; skim [[Java 26]] and [[Java 27]] for what is coming. If time: [[Java 9]] (modules) and [[Java 14]], [[Java 16]] for the previews that became final.

**Exercise:** 8 (record-based DTO mapping) and 9 (sealed result type). **Milestone:** explain, without notes, why your services are on 17 or 21 rather than 25, and what moving to 25 would buy ([[Java 25]] lists it). **Review:** none yet.

## Week 2 — JVM, memory, collections (10 h)

1. [[JVM Architecture & Class Loading]] → [[JIT, Bytecode & the Interpreter]] → [[Java Memory Model]].
2. [[Garbage Collection — G1, ZGC, Shenandoah]] → [[JVM Flags & Tuning]] → [[Memory Leaks & Profiling]].
3. [[Object Layout & Compact Headers]] → [[Boxing, Integer Cache & Numeric Pitfalls]] → [[String Internals & String Pool]].
4. [[equals & hashCode Contract]] → [[HashMap Internals]] → [[ConcurrentHashMap Internals]] → [[ArrayList, LinkedList & ArrayDeque]] → [[TreeMap & Sorted Collections]] → [[Comparable & Comparator]].
5. If time: [[Serialization]], [[Reflection & Annotations]], [[Modules (JPMS)]].

**Exercise:** 10 (collector pipeline) and 3 (thread-safe LRU, the single-lock version). **Milestone:** draw `HashMap.put` with treeification, and the bytes of an `Integer`, `Long` and `HashMap.Node` with and without compact headers. **Review:** week 1's LTS list from memory; redo any version note you cannot summarise in three lines.

## Week 3 — Concurrency and the Spring container (10 h)

1. [[Executors & Thread Pools]] → [[CompletableFuture]] → [[Locks & Atomics]] → [[Virtual Threads]] → [[Structured Concurrency & Scoped Values]].
2. [[IoC Container & Dependency Injection]] → [[Bean Lifecycle]] → [[Bean Scopes]] → [[ApplicationContext vs BeanFactory]] → [[Component Scanning & Stereotypes]].
3. [[@Configuration, @Bean & CGLIB Proxies]] → [[Constructor vs Field Injection]] → [[Circular Dependencies]] → [[Spring AOP & Proxies]].
4. [[@Transactional Internals]] → [[Transaction Propagation & Isolation]] → [[Spring Events]] → [[Scheduling & @Async]].
5. If time: [[Spring Cache Abstraction]], [[Resilience — @Retryable & @ConcurrencyLimit]], [[Null Safety with JSpecify]], [[Profiles, Properties & @ConfigurationProperties]].

**Exercise:** 1 (annotation + `BeanPostProcessor`), 4 (`@Transactional` self-invocation), 7 (virtual-thread fan-out). **Milestone:** narrate the bean lifecycle from `BeanDefinition` to `destroy`, and explain why `@Transactional` on a private method does nothing. **Review:** redo exercise 10 cold; `HashMap` whiteboard again.

## Week 4 — MVC, Data, Security and Boot internals (10 h)

1. [[Spring MVC Request Lifecycle]] → [[Argument Resolvers & Message Converters]] → [[Exception Handling & ProblemDetail]] → [[Bean Validation]].
2. [[HTTP Clients — RestClient, WebClient, RestTemplate]] → [[HTTP Interface Clients & API Versioning]].
3. [[Spring Data JPA Repositories]] → [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]] → [[HikariCP & Connection Pools]].
4. [[Spring Security Architecture]] → [[JWT Resource Server & Method Security]].
5. [[How Auto-Configuration Works]] → [[Conditional Annotations]] → [[Starters & Boot 4 Modularisation]] → [[SpringApplication Startup Sequence]] → [[Externalised Configuration Precedence]].
6. [[Embedded Servers & Thread Pools]] → [[Virtual Threads in Spring Boot]] → [[Actuator, Health & Metrics]] → [[Observability — Micrometer & OpenTelemetry]] → [[Graceful Shutdown & Kubernetes Probes]].
7. If time: [[Logging in Spring Boot]], [[DevTools & Developer Experience]], [[Spring Boot Testing]], [[Testing Spring Applications]], [[Performance Tuning a Spring Boot Service]].

**Exercise:** 2 (custom auto-configuration), 6 (`RestClient` with retries). **Milestone:** walk a request from the servlet filter chain through security, `DispatcherServlet`, the controller, the transaction and back, naming the component at each step; state the N+1 fixes and the OSIV trade-off. **Review:** [[Spring Interview Questions]] blocks 1–4 aloud.

## Week 5 — Kafka and SQS (10 h)

1. [[Kafka Architecture]] → [[Topics, Partitions & Replication]] → [[Kafka Producers]] → [[Kafka Consumers & Consumer Groups]] → [[Rebalancing Protocols]] → [[Offsets & Commit Strategies]].
2. [[Delivery Semantics & Exactly-Once in Kafka]] → [[Kafka Transactions & Idempotent Producer]] → [[Retention, Compaction & Log Segments]] → [[Kafka Storage Internals]] → [[KRaft & Kafka 4.x]] → [[Queues for Kafka (Share Groups)]].
3. [[Spring Kafka Essentials]] → [[Spring Kafka Error Handling, Retries & DLT]] → [[Kafka Operations — Lag, Hot Partitions & Monitoring]] → [[Schema Registry & Serialization]]; if time [[Kafka Streams Basics]].
4. [[SQS Fundamentals]] → [[SQS Standard vs FIFO]] → [[Visibility Timeout, DLQ & Redrive]] → [[SQS with Spring Cloud AWS]] → [[SQS Patterns — Fan-out, Batching, Idempotent Consumers]] → [[SQS and AWS Lambda]].
5. [[Kafka vs SQS vs RabbitMQ vs Redis Streams]] → [[Messaging Reliability Patterns]].

**Exercise:** 5 (manual-ack consumer with DLT). **Milestone:** tell the consumer-rebalance incident as a mechanism story (`max.poll.interval.ms`, `session.timeout.ms`, cooperative-sticky versus KIP-848) and the NSDL SQS/Lambda flow with visibility timeout and redrive numbers. **Review:** [[Kafka Interview Questions]] and [[SQS Interview Questions]], first pass.

## Week 6 — Migrations, Boot 4, mock rounds (10 h)

1. [[Spring Boot 2 to 3 Migration]] → [[Spring Boot 3 to 4 Migration]] → [[Spring Boot 4.0 — What Changed]] → [[Spring Boot 4.1 — What Changed]] → [[Jackson 3 in Spring Boot 4]].
2. [[Spring Boot Internals Interview Questions]] → [[Core Java Interview Questions]] → [[Spring Interview Questions]] — full passes, out loud, timed at two minutes per answer.
3. Three mock rounds (a colleague or a recorded self-interview): one Java internals, one Spring internals, one messaging; log the misses in the weekly review and reread only the notes behind them.
4. If time: [[Modules (JPMS)]], [[Serialization]], [[Kafka Streams Basics]], the non-LTS version notes.

**Exercise:** redo any exercise you could not finish in twenty minutes. **Milestone:** [[Java & Spring Readiness Checklist]] at 80% or better, with every "red" item having a date. **Review:** the two-minute explanations from weeks 2–5, one per day.

## Hours and sequencing

| Week | Reading | Exercise | Questions / mocks | Review |
|---|---|---|---|---|
| 1 | 7 h | 2 h | — | 1 h (predict boxes) |
| 2 | 6 h | 2 h | — | 2 h |
| 3 | 5 h | 3 h | — | 2 h |
| 4 | 6 h | 2 h | 1 h | 1 h |
| 5 | 6 h | 2 h | 1 h | 1 h |
| 6 | 3 h | 2 h | 4 h | 1 h |

The order is deliberate: week 2's internals are what make week 3's concurrency notes concrete (a `ConcurrentHashMap` bin lock means something once you have seen the node layout); the container comes before MVC/Data/Security because every one of those is "a filter or an interceptor around a bean"; Boot internals come after the framework because auto-configuration is only readable once `@Conditional` and `BeanFactoryPostProcessor` are familiar; messaging is last because it is self-contained and the questions are the most story-driven.

## Daily shape

Forty minutes of reading with the predict box answered first; twenty minutes of writing the explain-back block in your own words; the exercise on two evenings; the weekly review on Sunday with the [[Java & Spring Readiness Checklist]] open. The DSA plan runs in parallel in the DSA vault; when both compete for a day, DSA wins on weekdays and this plan wins on weekends until week 4, then the reverse.

## Related

- [[Java & Spring Readiness Checklist]] — the measure of done
- [[Coding Exercises — Java & Spring]] — the ten exercises referenced by number above
- [[Core Java Interview Questions]], [[Spring Interview Questions]], [[Spring Boot Internals Interview Questions]], [[Kafka Interview Questions]], [[SQS Interview Questions]] — the question banks for weeks 4–6
- [[Java Release Timeline]] — the week 1 anchor

## Open questions
- [ ] Which week is at risk given the interview dates? Compress by dropping the "if time" rows first, then merging weeks 5 and 6.
- [ ] After week 2, decide whether the non-LTS version notes are worth a pass or whether the timeline table is enough.
