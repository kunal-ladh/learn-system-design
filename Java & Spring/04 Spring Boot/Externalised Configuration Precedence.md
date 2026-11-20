---
title: Externalised Configuration Precedence
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Property precedence, PropertySource order, spring.config.import, Relaxed binding]
summary: "Boot resolves a property by walking an ordered list of PropertySources and returning the first hit — command line, SPRING_APPLICATION_JSON, OS environment variables and system properties, then profile-specific config files, then application.yml, then @PropertySource, then SpringApplication defaults — so a value you cannot explain is almost always coming from a higher source you forgot, and the env endpoint shows you which one."
related: ["[[Profiles, Properties & @ConfigurationProperties]]", "[[SpringApplication Startup Sequence]]", "[[Conditional Annotations]]", "[[Actuator, Health & Metrics]]"]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Externalised Configuration Precedence

> [!abstract] In one sentence
> The `Environment` is a *list* of property sources, searched top-down with first-match-wins; command line beats environment variables, which beat profile-specific files, which beat `application.yml`, which beats `@PropertySource` and `setDefaultProperties` — learn the list and the three relaxed-binding spellings and you will never again lose an hour to "but I set it in the yml".

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `application.yml` has `server.port: 8080`, `application-prod.yml` has `server.port: 8081`, the Kubernetes manifest sets `SERVER_PORT=8082`, and the Dockerfile's `ENTRYPOINT` passes `--server.port=8083`. Prod profile is active. Which port is used, and how would you prove it without reading any of those files?

## Definition

Externalised configuration is Boot's term for taking the same jar through dev, UAT and prod with values supplied from outside. Every source is a `PropertySource` in the `Environment`'s `MutablePropertySources`; `Environment.getProperty("x")` iterates the sources in order and returns the first value found. Values are then available through `@Value("${x}")`, `@ConfigurationProperties` binding ([[Profiles, Properties & @ConfigurationProperties]]) and, for conditions, directly from the `Environment`.

## Problem solved

Twelve-factor deployment: config lives in the environment, not in the artifact. Boot's contribution is a single, documented precedence so that an operator can override anything at deploy time (an env var in a Helm chart, a flag in a `kubectl` debug session) without rebuilding, while developers keep sane defaults in the repo. The same ordering also answers the security question "can a config file in the image leak over a secret injected by the platform?" — it cannot, because the injected secret sits higher.

## How it works

From highest to lowest precedence (abridged to what matters in services):

1. Devtools global settings (`~/.config/spring-boot/`) — dev only.
2. `@TestPropertySource` and `@SpringBootTest(properties=…)` — tests only.
3. **Command-line arguments** (`--server.port=8083`).
4. **`SPRING_APPLICATION_JSON`** (inline JSON in an env var or system property).
5. `ServletConfig` / `ServletContext` init parameters, JNDI.
6. **Java system properties** (`-Dserver.port=`).
7. **OS environment variables** (`SERVER_PORT`).
8. `random.*` property source.
9. **Config data files**, in this order inside the group: profile-specific outside the jar (`config/application-prod.yml` next to the jar) > profile-specific inside the jar > non-specific outside > non-specific inside. `application.properties` and `application.yml` at the same level: properties wins.
10. `@PropertySource` on `@Configuration` classes — *loaded late*, after environment preparation, so useless for anything conditions or logging need.
11. `SpringApplication.setDefaultProperties`.

```mermaid
flowchart TD
    q["getProperty(server.port)"] --> s1["command line args"]
    s1 -->|"miss"| s2["SPRING_APPLICATION_JSON"]
    s2 -->|"miss"| s3["system properties"]
    s3 -->|"miss"| s4["OS environment variables"]
    s4 -->|"miss"| s5["application-{profile}.yml<br/>(outside jar, then inside)"]
    s5 -->|"miss"| s6["application.yml<br/>(outside jar, then inside)"]
    s6 -->|"miss"| s7["@PropertySource"]
    s7 -->|"miss"| s8["setDefaultProperties"]
    s8 -->|"miss"| s9["null / placeholder default"]
    s1 -->|"hit"| r["first hit wins"]
    s4 -->|"hit"| r
    s5 -->|"hit"| r
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Externalised Configuration Precedence — How it works.excalidraw]]
> [[Externalised Configuration Precedence — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Config data loading.** `ConfigDataEnvironmentPostProcessor` runs during environment preparation ([[SpringApplication Startup Sequence]]). It reads `spring.config.name` (default `application`) from `spring.config.location`/`spring.config.additional-location` (default `optional:classpath:/`, `optional:classpath:/config/`, `optional:file:./`, `optional:file:./config/`, `optional:file:./config/*/`), then follows `spring.config.import` directives, which can be files, directories, config trees (`configtree:/etc/secrets/` — one file per key, the Kubernetes secret-volume shape) or Spring Cloud sources (`aws-secretsmanager:`, `configserver:`). Imported sources are placed *above* the file that imported them. Prefix a location with `optional:` and a missing resource is skipped instead of failing startup.

**Profiles.** Profile files are added only for active profiles (`spring.profiles.active`, which itself can only be set in non-profile-specific sources). Multi-document YAML with `spring.config.activate.on-profile: prod` behaves like a profile file. Profile groups (`spring.profiles.group.prod: prod-db,prod-kafka`) expand one profile into several.

**Relaxed binding** means `server.port`, `SERVER_PORT`, `server-port`, `serverPort` resolve the same key for `@ConfigurationProperties`; for environment variables, dots become underscores, dashes are dropped and the name is upper-cased. For `@Value` only the canonical form is matched. Lists in env vars use `_0_`, `_1_` indices (`SPRING_KAFKA_BOOTSTRAP_SERVERS_0_`) or a comma-separated string for simple lists.

## Code

```java
// snippet — reading a property three ways
@Value("${niyo.ledger.batch-size:100}") int batchSize;            // placeholder with default

@ConfigurationProperties(prefix = "niyo.ledger")
record LedgerProperties(@DefaultValue("100") int batchSize, Duration settleAfter) {}

// Which source won? Programmatic answer, same as /actuator/env
@Component
class WhereFrom {
    WhereFrom(ConfigurableEnvironment env) {
        for (PropertySource<?> ps : env.getPropertySources()) {
            if (ps.containsProperty("server.port")) {
                System.out.println("server.port from " + ps.getName() + " = " + ps.getProperty("server.port"));
                break;   // first hit wins
            }
        }
    }
}
```

The resolution algorithm itself is a few lines of Java. Run this model with the question from the top of the note.

```java
import java.util.*;

class PropertyResolverModel {
    record Source(String name, Map<String, String> values) {}

    /** Sources are ordered highest precedence first; first hit wins. */
    static Optional<String> resolve(List<Source> sources, String key) {
        for (Source s : sources) {
            String v = s.values().get(key);
            if (v != null) return Optional.of(s.name() + " -> " + v);
        }
        return Optional.empty();
    }

    public static void main(String[] args) {
        List<Source> sources = List.of(
            new Source("commandLineArgs", Map.of("server.port", "8083")),
            new Source("systemEnvironment", Map.of("server.port", "8082")),
            new Source("application-prod.yml", Map.of("server.port", "8081")),
            new Source("application.yml", Map.of("server.port", "8080", "spring.application.name", "ledger")));
        System.out.println(resolve(sources, "server.port").orElse("unset"));              // commandLineArgs -> 8083
        System.out.println(resolve(sources, "spring.application.name").orElse("unset")); // application.yml -> ledger
        System.out.println(resolve(sources, "nope").orElse("unset"));                    // unset
    }
}
```

**Time** O(sources) per lookup · **Space** O(1)

## Configuration

```yaml
# application.yml — one file, several documents
spring:
  application:
    name: ledger-service
  config:
    import:
      - optional:configtree:/etc/ledger/secrets/      # k8s secret volume: one file per key
      - optional:aws-secretsmanager:/ledger/kafka      # Spring Cloud AWS; higher than this file
  profiles:
    group:
      prod: prod-db,prod-kafka
server:
  port: 8080
---
spring:
  config:
    activate:
      on-profile: prod
server:
  port: 8081
```

```yaml
# Kubernetes Deployment excerpt — env beats every file in the image
env:
  - name: SPRING_PROFILES_ACTIVE
    value: prod
  - name: SPRING_KAFKA_BOOTSTRAP_SERVERS
    valueFrom: { configMapKeyRef: { name: kafka, key: bootstrap } }
  - name: SPRING_APPLICATION_JSON
    value: '{"niyo":{"ledger":{"batch-size":500}}}'
```

To see the winning source: expose `env` (`management.endpoints.web.exposure.include=env`, keep it off the public network) and open `/actuator/env/server.port`; the response lists every source that has the key, in precedence order, with the active value first. Sanitisation hides values of keys matching password/secret/token patterns unless `management.endpoint.env.show-values=when-authorized`.

## Pitfalls

> [!warning] Common mistakes
> - **Setting `spring.profiles.active` inside a profile-specific file** is an error since Boot 2.4 — profiles decide which files load, so a file cannot decide profiles.
> - **`@PropertySource` for anything logging or conditions need**: it is processed with configuration classes, after the logging system and the environment are set up. Use `spring.config.import` instead.
> - **Env var case and dashes**: `NIYO_LEDGER_BATCH-SIZE` is not a legal variable name on most shells; the relaxed form is `NIYO_LEDGER_BATCHSIZE`. `@Value("${niyo.ledger.batch-size}")` still resolves it because the *lookup* is relaxed for system environment, but `@Value("${niyo.ledger.batchSize}")` does not.
> - **Placeholder defaults hide typos**: `${niyo.ledger.batch-sise:100}` silently uses 100 forever. Prefer `@ConfigurationProperties` with validation; a missing required key fails at startup with a `FailureAnalyzer` message.
> - **Secrets in `application.yml` committed to git** cannot be "overridden away" from the history; put the key in the file and the value in the platform.
> - **YAML `on`/`off`/`yes`/`no` are booleans in YAML 1.1**; a Kafka topic named `yes` must be quoted.

## How it shows up at work

Facets renders your Helm values into a Deployment whose `env` block is the real source of truth in prod; `application-prod.yml` in the jar is a fallback that is almost never the winner. During the Boot 2→3 ledger migration the renamed properties (`spring.redis.*` → `spring.data.redis.*`, `spring.kafka.listener.*` changes) bit twice: once in the yml, which the properties migrator flagged, and once in the Facets env vars (`SPRING_REDIS_HOST`), which nothing flagged because env vars are not visible to the migrator's class-path scan. Rule from that incident: when a property is renamed, grep the chart, not just the repo.

## What changed in Boot 4

- Precedence order unchanged. `management.tracing.enabled` renamed to `management.tracing.export.enabled`; several Mongo properties renamed; `spring.dao.exceptiontranslation.enabled` → `spring.persistence.exceptiontranslation.enabled`. Use `spring-boot-properties-migrator` to find the rest.
- Boot 4.1 added `spring.jackson.read.*` / `spring.jackson.write.*` and `spring.datasource.connection-fetch=lazy`.
- `logging.console.enabled` added in 4.0.

## Interview questions

1. **List the precedence order.** Command line > `SPRING_APPLICATION_JSON` > system properties > env vars > profile-specific files (outside jar then inside) > `application.yml` (outside then inside) > `@PropertySource` > `setDefaultProperties`.
2. **How do you find which source a value came from?** `/actuator/env/<key>` lists sources in order with the active value; or iterate `ConfigurableEnvironment.getPropertySources()`.
3. **What does `optional:` do in `spring.config.import`?** Missing resource is skipped instead of failing startup; without it a missing import is a fatal `ConfigDataResourceNotFoundException`.
4. **How are Kubernetes secrets mounted as files consumed?** `spring.config.import=optional:configtree:/etc/secrets/` — each file name becomes a key, the content the value.
5. **What is relaxed binding?** For `@ConfigurationProperties`, kebab, camel, underscore and upper-case forms map to the same property; env vars drop dashes and upper-case with underscores.
6. **Why cannot a profile file activate another profile?** Profiles determine which files load; allowing a loaded file to change the set would be circular, so Boot 2.4+ rejects it (profile groups are the replacement).
7. **Where does `@PropertySource` sit and why is it rarely right?** Below config files, loaded during context refresh; it cannot affect logging init or conditions evaluated earlier.
8. **How would you override one property for a single pod during an incident?** `kubectl set env deploy/ledger NIYO_LEDGER_BATCHSIZE=50` or a `SPRING_APPLICATION_JSON` env — both beat every file in the image.

## Related
### Prerequisites
- [[Profiles, Properties & @ConfigurationProperties]]
- [[SpringApplication Startup Sequence]]
### Builds on this
- [[Conditional Annotations]]
- [[Actuator, Health & Metrics]]
- [[Logging in Spring Boot]]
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
- [ ] Which of our services still commit real secrets in `application-*.yml`, and can they move to `configtree:` from a secret volume?
- [ ] Is `/actuator/env` exposed anywhere beyond the cluster network?
