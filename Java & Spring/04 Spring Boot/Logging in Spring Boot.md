---
title: Logging in Spring Boot
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Logback in Spring Boot, Structured logging, MDC, logging.structured.format]
summary: "Boot logs through SLF4J to Logback by default, configures it from logging.* properties (levels, patterns, files, groups) before the ApplicationContext exists, and since 3.4 can emit ECS/Logstash/GELF JSON with logging.structured.format.console — the MDC carries traceId/spanId and your correlation id into every line, and the hard part is keeping that MDC populated across Kafka listeners, @Async and virtual threads."
related: ["[[Observability — Micrometer & OpenTelemetry]]", "[[Actuator, Health & Metrics]]", "[[SpringApplication Startup Sequence]]", "[[Spring Kafka Essentials]]", "[[Scheduling & @Async]]", "[[Spring Boot 4.1 — What Changed]]"]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Logging in Spring Boot

> [!abstract] In one sentence
> Boot wires SLF4J to Logback, configures it from `logging.*` properties before the context starts, and can emit structured JSON without a third-party encoder since 3.4 — so logging is a configuration and an MDC-discipline problem, not a library choice.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `logging.level.root=DEBUG` lives in `application.yml`, yet the very first lines of startup (banner, "Starting LedgerApplication") never print at DEBUG. Why, and which lines of startup *can* a property influence?

## Definition

Three layers: your code calls **SLF4J** (`LoggerFactory.getLogger`, `log.info`, the 2.0 fluent `log.atInfo().addKeyValue(...)`); SLF4J binds to **Logback** (`spring-boot-starter-logging`, pulled in by every starter) or Log4j2 if you swap the starter; **Boot** sits in front with `LoggingSystem` (`LogbackLoggingSystem`), which translates `logging.*` properties into Logback configuration and installs bridges (`jul-to-slf4j`, `log4j-to-slf4j`) so libraries that log through `java.util.logging` or Log4j end up in the same appenders.

Defaults: console appender, pattern with timestamp / level / PID / thread / logger / message, root level `INFO`, colour when the terminal supports it, no file output. `logging.file.name` adds a rolling file appender (10 MB, 7 days history by default). `logging.group.*` names groups (`web`, `sql` are predefined) so `logging.level.sql=DEBUG` covers `org.springframework.jdbc.core`, `org.hibernate.SQL` and friends.

## Problem solved

A single process produces thousands of lines per second from dozens of libraries using four logging APIs. Without a central binding you get duplicated output, lost lines and five different formats. Boot's job is to funnel everything into one backend, give you one place to set levels per environment, and — the part that matters in Kubernetes — make the output machine-readable so Datadog can index `traceId`, `level` and `service` as fields rather than regex-parsing text. The MDC (`Mapped Diagnostic Context`, a per-thread map) is what lets every line of one request carry the same correlation id without passing it through every method signature.

## How it works

Logging is initialised **before** the `ApplicationContext` exists, by `LoggingApplicationListener` reacting to `ApplicationStartingEvent` (defaults) and then `ApplicationEnvironmentPreparedEvent` (your `logging.*` properties) — see [[SpringApplication Startup Sequence]]. That is the answer to the prediction: the banner and "Starting ..." line are logged at INFO before the environment is read; nothing you put in `application.yml` can change them, only `-Dlogging.level.root` or `LOGGING_LEVEL_ROOT` as a system/environment property, which exist before the JVM starts Boot.

If `logback-spring.xml` (preferred over `logback.xml`, because the `-spring` variant is loaded by Boot and understands `<springProfile>` and `<springProperty>`) is on the classpath, Boot hands configuration to it and only contributes the `logging.level.*` overrides and the `LOG_*` variables (`CONSOLE_LOG_PATTERN`, `FILE_LOG_PATTERN`, `LOG_FILE`) you can reference. Otherwise Boot's own `base.xml` defaults apply.

```mermaid
flowchart TD
    c1["log.info(...) via SLF4J"] --> l1["Logback Logger<br/>level filter per name"]
    j1["java.util.logging<br/>(JDK, Mongo driver)"] -->|"jul-to-slf4j bridge"| l1
    l2["Log4j API users"] -->|"log4j-to-slf4j"| l1
    l1 --> a1["ConsoleAppender"]
    l1 --> a2["RollingFileAppender<br/>(logging.file.name)"]
    a1 --> e1{"encoder"}
    e1 -->|"pattern"| t1["text line"]
    e1 -->|"logging.structured.format"| t2["ECS / logstash / GELF JSON"]
    t2 --> k1["stdout -> container runtime<br/>-> Datadog agent"]
    m1["MDC: traceId, spanId,<br/>correlationId"] -.-> e1
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Logging in Spring Boot — How it works.excalidraw]]
> [[Logging in Spring Boot — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**MDC lifecycle in one request.** A filter (or Micrometer Tracing's `Slf4jEventListener`) puts `traceId`/`spanId` into the MDC when the span opens and removes them when it closes. Because the MDC is a `ThreadLocal`, it follows the thread, not the request: when work hops to another thread (`@Async`, a `CompletableFuture` on a different executor, a Kafka listener thread) the map is empty unless something copies it. Virtual threads have their own `ThreadLocal`s too, so a one-request-per-virtual-thread model keeps the MDC fine; it is executor hand-offs that lose it.

## Code

```java
// snippet — a correlation-id filter: read or mint the id, expose it on the response, clean the MDC
@Component
@Order(Ordered.HIGHEST_PRECEDENCE)
public class CorrelationIdFilter extends OncePerRequestFilter {
    static final String HEADER = "X-Correlation-Id";

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
            throws ServletException, IOException {
        String id = Optional.ofNullable(req.getHeader(HEADER)).orElseGet(() -> UUID.randomUUID().toString());
        try (MDC.MDCCloseable ignored = MDC.putCloseable("correlationId", id)) {
            res.setHeader(HEADER, id);
            chain.doFilter(req, res);
        }                                   // closeable removes the key even when the chain throws
    }
}
```

```java
// snippet — Kafka: the listener thread has no MDC; restore it from a record header
@Component
public class CorrelationRecordInterceptor implements RecordInterceptor<String, Object> {
    @Override
    public ConsumerRecord<String, Object> intercept(ConsumerRecord<String, Object> record, Consumer<String, Object> consumer) {
        Header h = record.headers().lastHeader("correlationId");
        MDC.put("correlationId", h == null ? "kafka-" + record.topic() + "-" + record.offset() : new String(h.value(), StandardCharsets.UTF_8));
        return record;
    }
    @Override
    public void afterRecord(ConsumerRecord<String, Object> record, Consumer<String, Object> consumer) { MDC.clear(); }
}
```

```java
// snippet — SLF4J 2 fluent API: key-value pairs become JSON fields with structured logging
log.atInfo().addKeyValue("agentCode", agentCode).addKeyValue("action", "editInvite").log("Agent invite edited");
```

The pure-Java model below is the MDC pattern itself: a thread-local map, a closeable `put`, and a copy step for hand-off to another thread — the three operations every "why is traceId missing in this log line" investigation ends at.

```java
import java.util.*;
import java.util.concurrent.*;

class Mdc {
    private static final ThreadLocal<Map<String, String>> CTX = ThreadLocal.withInitial(HashMap::new);

    static AutoCloseable put(String key, String value) {
        CTX.get().put(key, value);
        return () -> CTX.get().remove(key);
    }
    static String get(String key) { return CTX.get().get(key); }
    static Map<String, String> copy() { return new HashMap<>(CTX.get()); }
    static void restore(Map<String, String> snapshot) { CTX.set(new HashMap<>(snapshot)); }
    static void clear() { CTX.remove(); }

    // what a TaskDecorator / context-propagation does: snapshot on submit, restore on run, clear after
    static Runnable propagating(Runnable task) {
        Map<String, String> snapshot = copy();
        return () -> { restore(snapshot); try { task.run(); } finally { clear(); } };
    }

    public static void main(String[] args) throws Exception {
        ExecutorService pool = Executors.newFixedThreadPool(1);
        try (AutoCloseable ignored = put("correlationId", "req-42")) {
            pool.submit(() -> System.out.println("naked:       " + get("correlationId"))).get();        // null
            pool.submit(propagating(() -> System.out.println("propagated:  " + get("correlationId")))).get(); // req-42
        }
        System.out.println("after close: " + get("correlationId"));                                   // null
        pool.shutdown();
    }
}
```

**Time** O(1) per put/get · **Space** O(keys) per thread

## Configuration

```yaml
spring:
  application:
    name: ledger
logging:
  level:
    root: INFO
    com.niyo.ledger: DEBUG
    org.apache.kafka.clients.consumer.internals: WARN   # rebalance chatter
  group:
    kafka: org.apache.kafka, org.springframework.kafka
  structured:
    format:
      console: ecs                 # Boot 3.4+: ecs | logstash | gelf, or a StructuredLogFormatter class name
    ecs:
      service:
        name: ledger
        environment: prod
    json:
      add:
        team: payments
      exclude: [process.thread.name]
  include-application-name: false  # name is already a JSON field
```

```xml
<!-- logback-spring.xml: only when you need appenders Boot does not configure; profiles are first-class -->
<configuration>
  <include resource="org/springframework/boot/logging/logback/defaults.xml"/>
  <springProperty scope="context" name="app" source="spring.application.name"/>
  <springProfile name="local">
    <include resource="org/springframework/boot/logging/logback/console-appender.xml"/>
    <root level="INFO"><appender-ref ref="CONSOLE"/></root>
  </springProfile>
  <springProfile name="!local">
    <appender name="JSON" class="ch.qos.logback.core.ConsoleAppender">
      <encoder class="org.springframework.boot.logging.logback.StructuredLogEncoder">
        <format>ecs</format>
      </encoder>
    </appender>
    <root level="INFO"><appender-ref ref="JSON"/></root>
  </springProfile>
</configuration>
```

Runtime changes: `/actuator/loggers/com.niyo.ledger` with `POST {"configuredLevel":"DEBUG"}` flips a level on one pod without a restart — the fastest incident tool you have ([[Actuator, Health & Metrics]]). With Micrometer Tracing on the classpath Boot adds `[app,traceId,spanId]` to the default pattern through `logging.pattern.correlation`; with structured logging the same values become top-level fields.

## Pitfalls

> [!warning] Common mistakes
> - **`logback.xml` instead of `logback-spring.xml`.** Logback loads the former itself, before Boot; `<springProfile>` silently does nothing and `logging.*` properties are partly ignored.
> - **Logging to a file inside the container.** Kubernetes collects stdout; a file appender fills the ephemeral layer and is invisible to Datadog. Log to console, let the agent ship.
> - **MDC leaks on pooled threads.** `MDC.put` without `remove` leaves last request's id on the thread; the next request on that Tomcat thread logs with a stale `correlationId`. Use `putCloseable` or clear in `finally`.
> - **Keeping `logstash-logback-encoder` after moving to Boot 3.4+.** It still works, but two JSON encoders on the same appender means double-encoded lines; pick Boot's `StructuredLogEncoder` or the library, not both.
> - **String concatenation in log calls.** `log.debug("payload " + json)` serialises even when DEBUG is off; use placeholders or `isDebugEnabled`. With the fluent API the same goes for `addKeyValue` values that are expensive to compute.
> - **PII in `toString()`.** Lombok `@Data` on a DTO dumps every field into the log; records do the same. Override `toString` or log ids only — a fintech log line with a PAN is an audit finding.

## How it shows up at work

Every service logs JSON to stdout, the Datadog agent on the node tails the container logs, and the `service`/`env` tags come from the pod labels Facets applies, so the application only has to emit `traceId` and `correlationId`. The agent onboarding service already uses `LoggingEventCompositeJsonEncoder` with `%mdc{correlationId}` in the pattern; the migration guide's plan to add `<keyValuePairs/>` is right, and the Boot 3.4+ alternative is to delete the encoder configuration and set `logging.structured.format.console=logstash`, which produces the same field names Datadog's pipeline already parses. The Kafka side is where correlation breaks: the producer must copy `correlationId` into a record header (a `ProducerInterceptor` or the `KafkaTemplate` call site) and the listener must restore it (`RecordInterceptor` above); otherwise a trace that starts at an HTTP request ends at the publish and the consumer-side failure is unsearchable.

## What changed in Boot 4

- Logback remains the default; Log4j2 via `spring-boot-starter-log4j2` still supported.
- Structured logging (3.4) gained in 3.5: `logging.structured.json.stacktrace.*` (max length, root-first, printer), `logging.structured.json.context.include` for context properties.
- Boot 4.0: logging auto-configuration moved into the `spring-boot` core jar's `org.springframework.boot.logging` packages; `LogbackLoggingSystem` unchanged.
- Boot 4.1: `@Async` context propagation carries the MDC into async executions without a custom `TaskDecorator` ([[Spring Boot 4.1 — What Changed]]).

## Interview questions

1. **Why can't `application.yml` change the log level of the banner?** Logging is initialised by `LoggingApplicationListener` on `ApplicationStartingEvent`, before the `Environment` is built; only system/environment properties exist at that point.
2. **What is the MDC and why does it break across threads?** A per-thread map that the pattern/encoder reads; `ThreadLocal` does not follow a task to another executor, so you must snapshot and restore (TaskDecorator, Micrometer context propagation, Boot 4.1 `@Async` propagation).
3. **How do you get traceId into every log line?** Micrometer Tracing on the classpath; Boot adds the correlation pattern automatically, and structured logging emits `traceId`/`spanId` as fields.
4. **`logback.xml` vs `logback-spring.xml`?** The `-spring` one is loaded by Boot, so `<springProfile>`, `<springProperty>` and the `LOG_*` variables work.
5. **How do you turn on DEBUG for one package in production without a restart?** `POST /actuator/loggers/{name}` with `configuredLevel`; remember to set it back to `null` (inherit).
6. **What does `logging.structured.format.console=ecs` give you?** JSON in Elastic Common Schema with `@timestamp`, `log.level`, `message`, `service.name`, MDC and key-value pairs as fields — no third-party encoder.
7. **Why log to stdout in Kubernetes?** The runtime captures it, agents tail it, rotation is the node's problem, and nothing fills the container filesystem.
8. **How does a correlation id cross a Kafka boundary?** As a record header set by the producer; a `RecordInterceptor` or the listener restores it into the MDC and clears it after the record.

## Related
### Prerequisites
- [[SpringApplication Startup Sequence]]
- [[Externalised Configuration Precedence]]
### Builds on this
- [[Observability — Micrometer & OpenTelemetry]]
- [[Actuator, Health & Metrics]]
- [[Scheduling & @Async]]
- [[Spring Kafka Essentials]]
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
- [ ] Does the Datadog pipeline for our services key on `logstash` field names (`@timestamp`, `logger_name`) or ECS names? Decide before switching to `logging.structured.format`.
- [ ] Which producer call sites publish without a `correlationId` header today?
