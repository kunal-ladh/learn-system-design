---
title: Actuator, Health & Metrics
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Actuator, Health endpoint, Health groups, Liveness and readiness endpoints]
summary: "Actuator turns operational state into HTTP endpoints — health (aggregated HealthIndicators, with groups such as liveness and readiness that Kubernetes probes), metrics and prometheus (Micrometer MeterRegistry), info, env, conditions, loggers, threaddump — exposed only when you list them in management.endpoints.web.exposure.include, and the health group design is what separates 'the pod is alive' from 'the pod can take traffic'."
related: ["[[Observability — Micrometer & OpenTelemetry]]", "[[Graceful Shutdown & Kubernetes Probes]]", "[[Externalised Configuration Precedence]]", "[[Logging in Spring Boot]]"]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Actuator, Health & Metrics

> [!abstract] In one sentence
> Actuator is a set of endpoints that read the application's state at runtime, of which `health` is the one Kubernetes acts on — and the single most important configuration decision is that the *readiness* group must include only what the pod needs to serve a request, never every `HealthIndicator` Boot auto-detects.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your readiness probe hits `/actuator/health`. Redis (used only for a rate-limit cache) goes down for 90 seconds. What happens to every pod of the service, and what single line of YAML would have prevented it?

## Definition

`spring-boot-starter-actuator` registers **endpoints** (`@Endpoint` beans with `@ReadOperation`/`@WriteOperation`) and exposes them over HTTP under `/actuator` (or JMX). The important ones: `health`, `info`, `metrics`, `prometheus` (with the Micrometer Prometheus registry), `env`, `configprops`, `conditions`, `beans`, `mappings`, `loggers` (change a level at runtime), `threaddump`, `heapdump`, `startup`, `sbom`, `shutdown` (disabled by default). Boot 2+ exposes only `health` over HTTP by default; everything else must be included explicitly.

**Health** is an aggregation: every `HealthIndicator` bean (auto-configured for DataSource, Mongo, Redis, Kafka admin is *not* auto-configured, disk space, ping, SSL cert expiry) contributes a `Health` with a `Status`; a `StatusAggregator` reduces them (`DOWN` > `OUT_OF_SERVICE` > `UP` > `UNKNOWN`); an `HttpCodeStatusMapper` maps `DOWN`/`OUT_OF_SERVICE` to 503. **Health groups** are named subsets of indicators with their own path, aggregator and detail settings.

## Problem solved

Operators need to ask a running service three different questions — *are you alive?*, *can you take traffic?*, *what are you doing?* — through a uniform interface across dozens of services written by different teams. Actuator standardises the URL, the JSON shape, the status codes and the security model so that Kubernetes probes, Datadog agents and runbooks work the same for the ledger service and for inventory manager. Health groups solve the specific problem that one aggregate "health" conflates liveness with readiness and makes an optional dependency outage into a fleet-wide outage.

## How it works

```mermaid
flowchart TD
    k["kubelet probe GET /actuator/health/readiness"] --> ep["HealthEndpointWebExtension"]
    ep --> g{"group 'readiness' defined?"}
    g -->|"no"| d["default: ReadinessStateHealthIndicator only"]
    g -->|"yes"| s["run each included HealthIndicator"]
    s --> i1["readinessState"]
    s --> i2["db"]
    s --> i3["mongo"]
    i1 --> agg["StatusAggregator: worst wins"]
    i2 --> agg
    i3 --> agg
    d --> agg
    agg --> m["HttpCodeStatusMapper"]
    m -->|"UP"| r200["200 + JSON"]
    m -->|"DOWN / OUT_OF_SERVICE"| r503["503 + JSON"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Actuator, Health & Metrics — How it works.excalidraw]]
> [[Actuator, Health & Metrics — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Liveness and readiness: `management.endpoint.health.probes.enabled=true` (auto-enabled when Boot detects Kubernetes via `KUBERNETES_SERVICE_HOST`) registers two groups. `liveness` contains `LivenessStateHealthIndicator`, which reads `ApplicationAvailability.getLivenessState()` — `CORRECT` after `ApplicationStartedEvent`, `BROKEN` only if you publish it. `readiness` contains `ReadinessStateHealthIndicator` — `ACCEPTING_TRAFFIC` after `ApplicationReadyEvent`, `REFUSING_TRAFFIC` once graceful shutdown begins ([[Graceful Shutdown & Kubernetes Probes]]). You *add* indicators to readiness; you almost never add any to liveness, because a liveness failure restarts the pod and a database outage does not get better by restarting your JVM.

Indicators run on the request thread, sequentially, every probe period; a slow indicator makes the probe slow. Boot caches the result for `management.endpoint.health.cache.time-to-live` (default 1000 ms). Details (`"components": {...}`) are shown only when `show-details` allows it; `show-details: when-authorized` plus a `roles` list is the safe production default.

**Metrics** are Micrometer `Meter`s in a `MeterRegistry`. Boot auto-configures JVM (memory, GC, threads), system (CPU, uptime), Tomcat, HikariCP, Kafka client, Spring MVC `http.server.requests`, `RestClient` `http.client.requests`, cache, and `@Timed`/`@Counted` metrics. `/actuator/metrics/http.server.requests?tag=uri:/v1/ledger` drills in; `/actuator/prometheus` renders the whole registry in text exposition for scraping. Export to Datadog is a *push* registry (`micrometer-registry-datadog` or OTLP), not the Prometheus endpoint ([[Observability — Micrometer & OpenTelemetry]]).

## Code

```java
// snippet — a readiness-grade indicator for a dependency you cannot serve without
@Component("ledgerDb")
class LedgerDbHealthIndicator implements HealthIndicator {
    private final JdbcTemplate jdbc;
    LedgerDbHealthIndicator(JdbcTemplate jdbc) { this.jdbc = jdbc; }

    @Override
    public Health health() {
        try {
            jdbc.queryForObject("select 1", Integer.class);       // with a statement timeout set on the pool
            return Health.up().build();
        } catch (DataAccessException e) {
            return Health.down(e).withDetail("pool", "ledger").build();
        }
    }
}

// Flipping readiness yourself, e.g. when a Kafka consumer is permanently stuck
@Component
class ConsumerWatchdog {
    private final ApplicationEventPublisher events;
    ConsumerWatchdog(ApplicationEventPublisher events) { this.events = events; }
    void onStuck() { AvailabilityChangeEvent.publish(events, this, ReadinessState.REFUSING_TRAFFIC); }
}

// A custom endpoint
@Component
@Endpoint(id = "kafkalag")
class KafkaLagEndpoint {
    @ReadOperation public Map<String, Long> lag() { return Map.of("ledger-events", 42L); }
}
```

The aggregation rule is tiny and worth having in your head; it is also the model for "why did the whole endpoint go 503".

```java
import java.util.*;

class HealthAggregatorModel {
    enum Status { DOWN, OUT_OF_SERVICE, UP, UNKNOWN }      // declaration order = severity order

    static Status aggregate(Collection<Status> components) {
        return components.stream().min(Comparator.comparingInt(Enum::ordinal)).orElse(Status.UNKNOWN);
    }

    static int httpCode(Status s) {
        return switch (s) {
            case DOWN, OUT_OF_SERVICE -> 503;
            case UP, UNKNOWN -> 200;
        };
    }

    public static void main(String[] args) {
        Map<String, Status> all = new LinkedHashMap<>();
        all.put("readinessState", Status.UP);
        all.put("db", Status.UP);
        all.put("redis", Status.DOWN);               // optional cache, included by mistake
        System.out.println(httpCode(aggregate(all.values())));                                   // 503
        System.out.println(httpCode(aggregate(List.of(all.get("readinessState"), all.get("db"))))); // 200
    }
}
```

**Time** O(indicators) · **Space** O(1)

## Configuration

```yaml
management:
  server:
    port: 9090                      # separate port: not reachable through the ingress
  endpoints:
    web:
      exposure:
        include: health,info,prometheus,metrics,loggers,conditions
      base-path: /actuator
  endpoint:
    health:
      probes:
        enabled: true               # /actuator/health/liveness and /readiness
      show-details: when-authorized
      group:
        readiness:
          include: readinessState,ledgerDb,mongo
          show-details: always
        liveness:
          include: livenessState
      cache:
        time-to-live: 2s
  health:
    redis:
      enabled: false                # or leave enabled but out of the readiness group
    diskspace:
      enabled: false
  metrics:
    tags:
      service: ${spring.application.name}
      env: ${ENV:local}
```

```yaml
# Kubernetes Deployment excerpt
livenessProbe:
  httpGet: { path: /actuator/health/liveness, port: 9090 }
  initialDelaySeconds: 20
  periodSeconds: 10
  failureThreshold: 3
readinessProbe:
  httpGet: { path: /actuator/health/readiness, port: 9090 }
  periodSeconds: 5
  failureThreshold: 3
```

`management.endpoint.health.probes.add-additional-paths=true` also serves the probes at `/livez` and `/readyz` on the *main* port, for environments whose probes cannot reach the management port.

## Pitfalls

> [!warning] Common mistakes
> - **Probing `/actuator/health` instead of `/readiness`** makes every auto-detected indicator a readiness condition. One optional dependency down → every pod unready → total outage from a partial one.
> - **Putting a dependency in the liveness group.** Kubernetes restarts the pod; the dependency is still down; now you have a restart storm on top of the outage.
> - **Indicators without timeouts.** A hung JDBC validation blocks the probe for the socket timeout; the kubelet's `timeoutSeconds` (default 1 s) fires first and the probe fails. Set statement/connection timeouts on the pool used by the indicator.
> - **Exposing `env`, `heapdump`, `beans` through the ingress.** They leak configuration and memory contents; use a management port that the ingress does not route and Spring Security rules on `EndpointRequest.toAnyEndpoint()`.
> - **`show-details: always` on a public health endpoint** reveals hostnames and versions of every dependency.
> - **High-cardinality tags on metrics** (`uri` with path variables unresolved, `userId`): Boot's MVC metrics use the *pattern* (`/v1/ledger/{id}`), but a `@Timed` with a dynamic tag or a `Counter` named per customer will explode the registry and the Datadog bill.

## How it shows up at work

Facets wires `livenessProbe`/`readinessProbe` into every service's Deployment from the chart, so the path is the same across the fleet and the per-service decision is only *which indicators are in the readiness group*. For the ledger service that is the Postgres pool and nothing else; Kafka producer health is deliberately excluded because a broker blip should not pull the API out of rotation — the producer buffers and retries. Datadog scrapes nothing; the Micrometer Datadog registry pushes every 10 s with the `service`/`env` common tags above, which is what makes the `http.server.requests` p99 dashboards comparable across services.

## What changed in Boot 4

- `spring-boot-actuator-autoconfigure` split into modules; health contributors for each technology live in that technology's module (so `management.health.redis.enabled` only exists if `spring-boot-data-redis` is present).
- `management.tracing.enabled` → `management.tracing.export.enabled`; SSL health no longer reports `WILL_EXPIRE_SOON`.
- `spring-boot-starter-opentelemetry` provides OTLP export of metrics, traces and logs; Boot 4.1 adds `management.opentelemetry.enabled` as a single switch and OTLP exemplars.

## Interview questions

1. **Which endpoints are exposed over HTTP by default?** Only `health` (and `health` returns no details by default). Everything else needs `management.endpoints.web.exposure.include`.
2. **Liveness vs readiness in Boot terms?** Two health groups backed by `ApplicationAvailability` states: liveness `CORRECT`/`BROKEN`, readiness `ACCEPTING_TRAFFIC`/`REFUSING_TRAFFIC`; readiness flips on `ApplicationReadyEvent` and on graceful shutdown.
3. **How does Boot aggregate health?** Worst status wins by default order `DOWN > OUT_OF_SERVICE > UP > UNKNOWN`; `DOWN` and `OUT_OF_SERVICE` map to HTTP 503.
4. **Should the database be in the liveness group?** No; a restart cannot fix a database outage. Put it in readiness only if the pod cannot serve without it.
5. **How do you expose Prometheus metrics?** `micrometer-registry-prometheus` on the classpath plus `prometheus` in the exposure list; Datadog instead uses a push registry or OTLP.
6. **How do you secure actuator?** Management port not routed by the ingress; Spring Security `requestMatchers(EndpointRequest.toAnyEndpoint()).hasRole("OPS")`; `show-details: when-authorized`.
7. **How do you change a log level without a restart?** `POST /actuator/loggers/com.niyo.ledger {"configuredLevel":"DEBUG"}`.
8. **How would you expose consumer lag as an endpoint?** A `@Endpoint` bean with a `@ReadOperation`, or better a Micrometer gauge so it is in the same pipeline as everything else.

## Related
### Prerequisites
- [[Externalised Configuration Precedence]]
- [[SpringApplication Startup Sequence]]
### Builds on this
- [[Graceful Shutdown & Kubernetes Probes]]
- [[Observability — Micrometer & OpenTelemetry]]
- [[Logging in Spring Boot]]
- [[Performance Tuning a Spring Boot Service]]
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
- [ ] Which indicators are in each of our services' readiness groups today? List them from `/actuator/health/readiness` with details.
- [ ] Is the management port routed anywhere outside the cluster?
