---
title: "Profiles, Properties & @ConfigurationProperties"
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: ["@Profile", "@Value", "@ConfigurationProperties", Relaxed binding, Profile groups]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Externalised Configuration Precedence]]", "[[Bean Validation]]", "[[Conditional Annotations]]", "[[Records]]", "[[Testing Spring Applications]]", "[[Spring Boot 2 to 3 Migration]]"]
summary: "The Environment is an ordered stack of PropertySources read through placeholders (@Value) or bound as typed, validated objects (@ConfigurationProperties); profiles switch which beans and which property documents are active — prefer constructor-bound records with @Validated over scattered @Value strings, and know the Boot 2.4 config-file rules that bit the migration."
created: 2026-11-04
updated: 2026-11-04
---

# Profiles, Properties & @ConfigurationProperties

> [!abstract] In one sentence
> `Environment` merges many `PropertySource`s in a fixed precedence, profiles decide which documents and which `@Profile` beans take part, and `@ConfigurationProperties` turns a prefix of that merged map into one immutable, validated, IDE-documented object instead of dozens of `@Value` strings.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `application.yml` sets `kafka.consumer.max-poll-records: 500`, the pod has env var `KAFKA_CONSUMER_MAXPOLLRECORDS=100`, and the record field is `int maxPollRecords`. Which value wins, and why does the env var with no separators still bind?

## Definition

Three cooperating pieces. **`Environment`** is the container-level view of properties (an ordered `MutablePropertySources`) and active profiles. **Profiles** are named string tags: `@Profile("prod")` beans and `spring.config.activate.on-profile: prod` YAML documents join the context only when `prod` is active. **`@ConfigurationProperties(prefix = "...")`** binds a subtree of the environment onto a Java object through Boot's `Binder`, with relaxed naming, type conversion (`Duration`, `DataSize`, lists, maps, nested objects) and optional Jakarta validation.

## Problem solved

`@Value("${kafka.consumer.max-poll-records}")` works but scatters stringly-typed keys across the codebase, gives no single place to document them, no startup validation, and no IDE metadata. A typed properties object fails fast at boot with every invalid key listed, is injectable like any bean, and is trivially unit-testable. Profiles solve the other half: the same jar must run locally against Docker Postgres and in production against RDS without a rebuild.

## How it works

```mermaid
flowchart TD
    n1["Command line --x=y"] --> m["Environment<br/>(ordered PropertySources)"]
    n2["OS env vars<br/>KAFKA_CONSUMER_MAXPOLLRECORDS"] --> m
    n3["application-prod.yml /<br/>on-profile: prod documents"] --> m
    n4["application.yml"] --> m
    n5["spring.config.import:<br/>aws-secretsmanager:, configtree:"] --> m
    m --> p1["@Value: placeholder resolution<br/>+ ConversionService"]
    m --> p2["Binder: @ConfigurationProperties<br/>relaxed binding, nested, @Validated"]
    p2 --> v{"constraint<br/>violations?"}
    v -->|"yes"| f(["BindValidationException<br/>context fails"])
    v -->|"no"| b(["typed properties bean"])
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Profiles, Properties & @ConfigurationProperties — How it works.excalidraw]]
> [[Profiles, Properties & @ConfigurationProperties — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Precedence** (highest first, abbreviated; full list in [[Externalised Configuration Precedence]]): command-line args → `SPRING_APPLICATION_JSON` → OS environment variables → profile-specific files (`application-{profile}.yml`, and `on-profile` documents) → `application.yml` outside the jar → inside the jar → `@PropertySource` → defaults. Profile-specific always beats non-specific regardless of location.

**Relaxed binding.** For `@ConfigurationProperties` only (not `@Value`), the same key may be written `max-poll-records`, `maxPollRecords`, `max_poll_records` or `MAXPOLLRECORDS`; environment variables map by upper-casing, replacing `.` with `_` and dropping `-`. Lists bind from `[0]`-indexed env vars or comma-separated values.

**Profiles.** Activate with `spring.profiles.active=prod,k8s` (property, env `SPRING_PROFILES_ACTIVE`, or `--spring.profiles.active`). `spring.profiles.include` adds to whatever is active; `spring.profiles.group.prod=prod-db,prod-kafka` (Boot 2.4+) expands one profile into several. Since Boot 2.4 a multi-document YAML file uses `---` and `spring.config.activate.on-profile`; the old `spring.profiles:` key is rejected. `@Profile("!local")` negates; `@Profile({"a","b"})` is OR; `@Profile("a & b")` expressions are supported since 5.1. Profile-specific documents cannot activate other profiles (`spring.profiles.active` in them is an error unless the file is not profile-specific).

**Binding styles.** JavaBean (setters, mutable) or constructor binding. For a record, or any class with exactly one constructor, Boot 3+ binds by constructor automatically; `@ConstructorBinding` is only needed to pick one of several constructors. Register the class with `@EnableConfigurationProperties(KafkaProps.class)` on a configuration, or scan with `@ConfigurationPropertiesScan`. Do not also annotate it `@Component` when using constructor binding.

## Code

The type-conversion rules the `Binder` applies, reproduced for `Duration` and relaxed key normalisation; run it to see why `KAFKA_CONSUMER_MAXPOLLRECORDS` lands on `maxPollRecords`.

```java
import java.time.Duration;
import java.util.*;

/** How Boot canonicalises keys: lower-case, strip '-' and '_', so all spellings meet. */
class RelaxedKeys {
    static String canonical(String key) {
        return key.toLowerCase(Locale.ROOT).replace("_", ".").replace("-", "");
    }
    /** Boot's Duration syntax: 10s, 500ms, 2m, 1h, 3d (and plain ISO-8601). */
    static Duration parseDuration(String s) {
        if (s.startsWith("P")) return Duration.parse(s);
        String digits = s.replaceAll("[a-z]+$", "");
        long n = Long.parseLong(digits);
        return switch (s.substring(digits.length())) {
            case "ms" -> Duration.ofMillis(n);
            case "s"  -> Duration.ofSeconds(n);
            case "m"  -> Duration.ofMinutes(n);
            case "h"  -> Duration.ofHours(n);
            case "d"  -> Duration.ofDays(n);
            default   -> throw new IllegalArgumentException("unit in " + s);
        };
    }
    public static void main(String[] args) {
        for (String k : List.of("kafka.consumer.max-poll-records", "kafka.consumer.maxPollRecords",
                "KAFKA_CONSUMER_MAXPOLLRECORDS", "kafka.consumer.max_poll_records"))
            System.out.println(k + " -> " + canonical(k));
        System.out.println(parseDuration("30s") + " " + parseDuration("250ms") + " " + parseDuration("PT2M"));
    }
}
```

The Boot shape you should write in new code:

```java
// snippet
@ConfigurationProperties(prefix = "ledger.kafka")
@Validated
public record LedgerKafkaProps(
        @NotBlank String bootstrapServers,
        @DefaultValue("500") @Min(1) @Max(5000) int maxPollRecords,
        @DefaultValue("30s") Duration pollTimeout,
        @DefaultValue Topics topics,                      // nested record, defaults applied
        List<String> trustedPrincipals) {
    public record Topics(@DefaultValue("ledger.events") String events, String deadLetter) { }
}

@Configuration
@EnableConfigurationProperties(LedgerKafkaProps.class)   // or @ConfigurationPropertiesScan on the app class
class KafkaConfig {
    @Bean @Profile("!local")
    KafkaSaslConfigurer sasl(LedgerKafkaProps props) { return new KafkaSaslConfigurer(props); }
}
```

## Configuration

```yaml
spring:
  profiles:
    group:
      prod: [prod-db, prod-kafka]         # activating prod activates both
  config:
    import:
      - optional:aws-secretsmanager:/niyo/ledger/   # Spring Cloud AWS; optional: = no failure if absent
ledger:
  kafka:
    bootstrap-servers: ${KAFKA_BOOTSTRAP:localhost:9092}
    max-poll-records: 500
    poll-timeout: 30s
    topics:
      events: ledger.events
---
spring:
  config:
    activate:
      on-profile: prod-kafka
ledger:
  kafka:
    bootstrap-servers: b-1.msk.ap-south-1.amazonaws.com:9098
```

Add `spring-boot-configuration-processor` as an annotation processor so `additional-spring-configuration-metadata.json` is generated and the IDE autocompletes and warns on unknown keys.

## What changed in Spring 6 → 7

`@ConstructorBinding` moved to `org.springframework.boot.context.properties.bind` in Boot 3 and became unnecessary for single-constructor classes and records. Boot 4 keeps the binder; the modularised starters mean the properties classes for a technology ship with that technology's module. JSpecify `@Nullable` on a record component documents an optional property for the null-checker ([[Null Safety with JSpecify]]). With Jakarta Validation 3.1 (EE 11) the constraints work unchanged; `@Validated` is still required to trigger them on a properties class.

## Pitfalls

> [!warning] Common mistakes
> - **`@Value` with relaxed names.** `@Value("${max-poll-records}")` will not find `maxPollRecords`; relaxed binding is a `Binder` feature. Use the canonical kebab-case key in `@Value`, or stop using `@Value`.
> - **Validation without `@Validated`.** Constraints on a `@ConfigurationProperties` class are ignored unless the class carries `@Validated`; `@Valid` on nested fields is needed for cascading.
> - **A `@Profile("prod")` on a `@Configuration` that also holds unrelated `@Bean`s.** All of them vanish in other profiles; put the annotation on the specific `@Bean` method.
> - **Missing profile on a test.** `@SpringBootTest` without `@ActiveProfiles` loads the default profile and therefore the local Kafka URL; prefer `@ServiceConnection` Testcontainers over profile juggling ([[Testing Spring Applications]]).
> - **Secrets in `application.yml`.** Import them (`spring.config.import`) or inject via env; the env var wins anyway, which is also why a stray `SPRING_DATASOURCE_URL` on a pod silently overrides the file.
> - **Boot 2.4 file processing.** Profile-specific documents in the same file now override earlier ones in declaration order and `spring.profiles` is gone; the legacy mode flag `spring.config.use-legacy-processing` was removed in Boot 3.

## How it shows up at work

Your Boot 2→3 migration crossed the 2.4 config-processing change: multi-document YAML with `spring.profiles:` had to become `spring.config.activate.on-profile`, and the order in which `local`/`dev`/`prod` documents overrode each other changed. Your `KafkaConfig` fetched the SASL secret in `@PostConstruct`; the cleaner Boot 3 shape is `spring.config.import: aws-secretsmanager:` so the secret is just a property and the JAAS string becomes a `@ConfigurationProperties` record validated at startup. On Kubernetes via Facets, the profile is set with `SPRING_PROFILES_ACTIVE` in the Deployment; a `configtree:/etc/config/` import maps mounted ConfigMap files to properties without a restart of the image.

## Interview questions

1. **`@Value` vs `@ConfigurationProperties`?** Single placeholder with SpEL vs typed, validated, relaxed-bound object for a whole prefix; the second gives startup validation and metadata.
2. **Precedence of env var vs `application.yml`?** Env var wins; profile-specific file beats non-specific; command line beats everything.
3. **How does `KAFKA_CONSUMER_MAXPOLLRECORDS` bind to `maxPollRecords`?** Relaxed binding canonicalises both to `kafka.consumer.maxpollrecords`.
4. **How do you make a properties class immutable?** Record or single-constructor class with constructor binding, `@DefaultValue` for defaults, registered via `@EnableConfigurationProperties`.
5. **What is a profile group?** `spring.profiles.group.prod=a,b` so that activating `prod` activates `a` and `b` too (Boot 2.4+).
6. **How do you validate properties at startup?** `@Validated` on the class plus Jakarta constraints; failure is a `BindValidationException` reported by a failure analyzer before any bean uses the values.
7. **Can a profile-specific file activate another profile?** No; `spring.profiles.active` is rejected in profile-specific documents. Use `spring.profiles.include` or groups in the base file.
8. **What does `spring.config.import` do?** Pulls extra property sources (files, config trees, Spring Cloud AWS Secrets Manager/Parameter Store, Config Server) into the environment with defined precedence.

## Related

### Prerequisites
- [[IoC Container & Dependency Injection]]

### Builds on this
- [[Externalised Configuration Precedence]] — the complete order
- [[Conditional Annotations]] — `@ConditionalOnProperty` as the other switch
- [[Bean Validation]] — the constraints used on properties classes
- [[Records]] — constructor binding target
- [[Spring Boot 2 to 3 Migration]]

### Questions it answers
- [[Spring Interview Questions]]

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
- [ ] How many `@Value` keys exist in the customer service, and which ones have no default?
- [ ] Does Facets inject `SPRING_PROFILES_ACTIVE` or a JVM arg, and which wins if both are set?
