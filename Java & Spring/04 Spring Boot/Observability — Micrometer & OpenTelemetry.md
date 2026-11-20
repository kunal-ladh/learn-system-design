---
title: Observability — Micrometer & OpenTelemetry
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Micrometer, Observation API, OpenTelemetry in Spring Boot, Micrometer Tracing, OTLP]
summary: "Boot's observability stack is Micrometer: the Observation API records one Observation per unit of work and fans it out to metrics (MeterRegistry), traces (Micrometer Tracing over the OpenTelemetry or Brave bridge) and logs (MDC trace ids), with exporters pushing to Datadog or OTLP collectors; Boot 4 adds spring-boot-starter-opentelemetry so one dependency gives OTLP for all three signals, and 4.1 adds management.opentelemetry.enabled as the master switch."
related: ["[[Actuator, Health & Metrics]]", "[[Logging in Spring Boot]]", "[[Spring Boot 4.0 — What Changed]]", "[[Spring Boot 4.1 — What Changed]]", "[[Spring Kafka Essentials]]"]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Observability — Micrometer & OpenTelemetry

> [!abstract] In one sentence
> Micrometer is to metrics and traces what SLF4J is to logging — a facade with an exporter per backend — and since Boot 3 the unit you instrument is an *Observation*, which becomes a timer, a span and a set of MDC fields at once, so you instrument once and choose Datadog, Prometheus or an OTLP collector in configuration.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A request to the customer service calls IAM over `RestClient` and publishes to Kafka. Without writing any instrumentation, how many spans does Datadog show for that request, and which header carries the trace across the Kafka hop?

## Definition

Three layers:

- **Micrometer core** — `MeterRegistry` with `Counter`, `Timer`, `Gauge`, `DistributionSummary`; registries per backend (`micrometer-registry-datadog`, `-prometheus`, `-otlp`), composed in a `CompositeMeterRegistry` when several are present.
- **Micrometer Observation** — `ObservationRegistry`; an `Observation` has a name, low-cardinality key-values (become metric tags *and* span attributes) and high-cardinality key-values (span-only). `ObservationHandler`s turn an observation into a `Timer` (`DefaultMeterObservationHandler`), a span (`TracingObservationHandler`) and log correlation (`TracingAwareMeterObservationHandler` + MDC).
- **Micrometer Tracing** — a tracer facade over **OpenTelemetry** (`micrometer-tracing-bridge-otel`) or **Brave**; exporters send spans over OTLP (`opentelemetry-exporter-otlp`), Zipkin or Wavefront. Spring Cloud Sleuth was retired in favour of this with Boot 3.0.

Boot 4's `spring-boot-starter-opentelemetry` bundles the OTel bridge, OTLP exporters for traces, metrics and logs, and the `OpenTelemetry` SDK auto-configuration (`management.otlp.*`). It does not replace Micrometer; it is the OTel-flavoured set of exporters behind it.

## Problem solved

Before Boot 3, metrics were Micrometer, traces were Sleuth with its own instrumentation, and the two disagreed about names and tags. Every library had to be instrumented twice. The Observation API gives a single instrumentation point that produces consistent names (`http.server.requests` as a timer and `http server requests` as a span with the same tags), and lets the backend be a deployment decision: Datadog today via the agent's OTLP receiver, a vendor-neutral collector tomorrow, without touching service code.

## How it works

```mermaid
flowchart LR
    w["Instrumented work<br/>MVC, RestClient, Kafka, @Observed"] --> o["Observation<br/>name + key-values"]
    o --> h1["DefaultMeterObservationHandler"]
    o --> h2["TracingObservationHandler"]
    o --> h3["MDC: traceId, spanId"]
    h1 --> mr["MeterRegistry"]
    mr --> dd["Datadog push /<br/>Prometheus scrape /<br/>OTLP metrics"]
    h2 --> tr["Micrometer Tracing<br/>over OTel SDK"]
    tr --> ot["OTLP exporter"]
    ot --> col["Collector / Datadog agent"]
    h3 --> lg["Logs with trace id"]
    lg --> col
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Observability — Micrometer & OpenTelemetry — How it works.excalidraw]]
> [[Observability — Micrometer & OpenTelemetry — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Propagation: the OTel bridge installs W3C `traceparent`/`tracestate` propagation by default (B3 optional via `management.tracing.propagation.type`). Spring's `RestClient`, `WebClient` and `RestTemplate` (when built from Boot's builders) inject the header; Spring MVC extracts it. Spring Kafka propagates it through record headers when `observationEnabled` is set on the template and container factories (`spring.kafka.template.observation-enabled`, `spring.kafka.listener.observation-enabled`), so a consumer span is a child of the producer span — that is the answer to the question above: one server span, one client span to IAM, one producer span, and on the worker a consumer span linked by `traceparent` in the record headers.

Sampling: `management.tracing.sampling.probability` (default 0.1). Metrics are never sampled. Context propagation across threads uses `io.micrometer:context-propagation` with `ContextSnapshot`; `@Async` executors need a `TaskDecorator` (Boot 4.1 does this automatically — [[Spring Boot 4.1 — What Changed]]).

## Code

```java
// snippet — three levels of custom instrumentation
@Observed(name = "ledger.post", contextualName = "post-entry",
          lowCardinalityKeyValues = {"entry.type", "debit"})           // needs ObservedAspect bean + AOP
public void post(Entry e) { /* ... */ }

// Programmatic, when the name or tags depend on data
Observation.createNotStarted("ledger.settle", observationRegistry)
    .lowCardinalityKeyValue("currency", e.currency())                   // metric tag + span attribute
    .highCardinalityKeyValue("entry.id", e.id())                        // span only, never a tag
    .observe(() -> settle(e));

// Plain Micrometer, for a gauge of something you already hold
Gauge.builder("kafka.consumer.lag.max", lagTracker, LagTracker::max)
     .tag("topic", "ledger-events").register(meterRegistry);

// Tag every metric once
@Bean MeterRegistryCustomizer<MeterRegistry> commonTags(@Value("${spring.application.name}") String svc) {
    return r -> r.config().commonTags("service", svc, "env", System.getenv().getOrDefault("ENV", "local"));
}
```

The cardinality distinction is the one most people get wrong, and it is not Spring-specific. The model below shows why a high-cardinality tag is a memory leak in disguise: a timer per distinct tag set.

```java
import java.util.*;

class CardinalityModel {
    // One "timer" (here: count) per distinct tag combination — exactly what a MeterRegistry does.
    static Map<Map<String, String>, Integer> timers = new HashMap<>();

    static void record(Map<String, String> tags) { timers.merge(tags, 1, Integer::sum); }

    public static void main(String[] args) {
        for (int i = 0; i < 10_000; i++) {
            record(Map.of("uri", "/v1/ledger/{id}", "status", "200"));          // low cardinality: 1 series
        }
        System.out.println("series with pattern uri: " + timers.size());
        timers.clear();
        for (int i = 0; i < 10_000; i++) {
            record(Map.of("uri", "/v1/ledger/" + i, "status", "200"));          // raw path: 10,000 series
        }
        System.out.println("series with raw uri: " + timers.size());
    }
}
```

**Time** O(records) · **Space** O(distinct tag sets)

## Configuration

```yaml
management:
  observations:
    annotations:
      enabled: true                    # @Observed
    key-values:
      env: ${ENV:local}                # added to every observation
  tracing:
    sampling:
      probability: 0.2
    export:
      enabled: true                    # Boot 4 name (was management.tracing.enabled)
  otlp:
    tracing:
      endpoint: http://${DD_AGENT_HOST:localhost}:4318/v1/traces
    metrics:
      export:
        url: http://${DD_AGENT_HOST:localhost}:4318/v1/metrics
        step: 10s
    logging:
      endpoint: http://${DD_AGENT_HOST:localhost}:4318/v1/logs
  opentelemetry:
    enabled: true                      # Boot 4.1 master switch
    resource-attributes:
      service.name: ${spring.application.name}
      deployment.environment: ${ENV:local}
  metrics:
    distribution:
      percentiles-histogram:
        http.server.requests: true     # enables p99 computed server-side, with exemplars in 4.1
spring:
  kafka:
    template:
      observation-enabled: true
    listener:
      observation-enabled: true
logging:
  pattern:
    correlation: "[%X{traceId:-}/%X{spanId:-}] "   # Boot default when tracing is present
```

The Datadog agent is deployed as a DaemonSet; `DD_AGENT_HOST` is the node IP via the downward API. Alternatively keep `micrometer-registry-datadog` for metrics (direct API push with `management.datadog.metrics.export.api-key`) and OTLP only for traces.

## Pitfalls

> [!warning] Common mistakes
> - **High-cardinality tags** (user id, raw URI, order id) on metrics. Use `highCardinalityKeyValue` so they go to spans only.
> - **Both the OTel Java agent and the Boot starter** instrumenting the same app: duplicate spans and double the export volume. Pick one; the Boot starter is in-process and configurable per service.
> - **Forgetting Kafka observation flags**: without `observation-enabled` on template *and* listener, traces end at the producer and the worker starts a new trace.
> - **Sampling at 1.0 in prod** on a high-QPS service floods the collector; 0.1–0.2 with tail sampling in the collector is the normal shape. Errors can be force-sampled in the collector.
> - **`@Observed` on a private or self-invoked method** — it is an AOP aspect, so the proxy rules apply (*Spring AOP & Proxies* in the Spring Framework section).
> - **Timers without histograms** give you averages only; p99 needs `percentiles-histogram` (or `percentiles`), which costs memory per series.

## How it shows up at work

Datadog APM on the customer and ledger services comes from Micrometer Tracing over the OTel bridge, exported OTLP to the agent DaemonSet, with Facets injecting `DD_AGENT_HOST` and `ENV`. The worker services had broken traces until the Kafka `observation-enabled` flags went in; after that the consumer rebalancing incident was diagnosable from a single trace showing the poll gap. The SQS + Lambda path (NSDL S2S callbacks) is not covered by Micrometer — Lambda uses the AWS SDK and X-Ray/OTel Lambda layers — so a trace that crosses SQS needs the trace id carried in a message attribute by hand and re-attached in the consumer via `Observation.createNotStarted(...).parentObservation(...)` or by creating a span from the extracted context.

## What changed in Boot 4

- `spring-boot-starter-opentelemetry`: OTel SDK auto-config plus OTLP exporters for traces, metrics and logs in one starter; `OpenTelemetry` bean available to inject.
- Property renames: `management.tracing.enabled` → `management.tracing.export.enabled`.
- Boot 4.1: `management.opentelemetry.enabled` master switch, OTLP exemplars on histograms, `@Async` context propagation out of the box, gRPC observation interceptor auto-config.
- Micrometer 1.16 / Tracing 1.6 lines; Sleuth is long gone (removed for Boot 3).

## Interview questions

1. **What is the Observation API?** One abstraction (`Observation`) that `ObservationHandler`s turn into metrics, spans and log correlation, so instrumentation is written once.
2. **Micrometer vs OpenTelemetry?** Micrometer is Spring's facade and instrumentation; OpenTelemetry is a vendor-neutral SDK and wire protocol. Boot uses Micrometer Tracing *over* the OTel SDK and exports OTLP.
3. **How does a trace cross a Kafka hop?** `traceparent` in record headers, injected by `KafkaTemplate` with observation enabled and extracted by the listener container.
4. **Low- vs high-cardinality key-values?** Low go to metric tags and span attributes; high go to spans only, to protect the metrics backend.
5. **How do you get p99 latency?** Enable `percentiles-histogram` for the timer; the backend computes quantiles from buckets. Averages alone cannot give percentiles.
6. **What replaced Sleuth?** Micrometer Tracing (Boot 3.0+), with Brave or OTel as the bridge.
7. **How do you push metrics to Datadog?** `micrometer-registry-datadog` (API push) or OTLP to the agent; Prometheus is pull and needs a scraper.
8. **What does `management.opentelemetry.enabled=false` do in 4.1?** Disables all OTel auto-configuration and export at once, useful in local and test profiles.

## Related
### Prerequisites
- [[Actuator, Health & Metrics]]
- [[Spring AOP & Proxies]]
### Builds on this
- [[Logging in Spring Boot]]
- [[Spring Kafka Essentials]]
- [[Performance Tuning a Spring Boot Service]]
- [[Spring Boot 4.1 — What Changed]]
### Questions this answers
- [[Spring Boot Internals Interview Questions]]
- [[Kafka Interview Questions]]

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
- [ ] What is our current sampling probability per service, and does the Datadog agent do tail sampling?
- [ ] How many distinct `http.server.requests` series does the customer service export — is any tag unbounded?

Sources: https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes · https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.1-Release-Notes
