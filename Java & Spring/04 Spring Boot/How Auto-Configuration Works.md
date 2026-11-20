---
title: How Auto-Configuration Works
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Auto-configuration, AutoConfiguration.imports, EnableAutoConfiguration]
summary: "Auto-configuration is a list of candidate @Configuration classes read from META-INF/spring/...AutoConfiguration.imports, filtered by @Conditional checks against the classpath, existing beans and properties, and registered after your own configuration so @ConditionalOnMissingBean lets your beans win — understand the import-then-filter-then-order mechanism and every 'why did Boot do X' question becomes a lookup in the conditions report."
related: ["[[Conditional Annotations]]", "[[Starters & Boot 4 Modularisation]]", "[[SpringApplication Startup Sequence]]", "[[@Configuration, @Bean & CGLIB Proxies]]", "[[Spring Boot 4.0 — What Changed]]"]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# How Auto-Configuration Works

> [!abstract] In one sentence
> Auto-configuration is not magic and not scanning: Boot reads a plain text list of candidate configuration classes from every jar, throws away the ones whose `@Conditional` checks fail, sorts the survivors, and registers them *after* your own beans so that `@ConditionalOnMissingBean` lets anything you declared take precedence.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You add `spring-kafka` to the classpath and nothing else. A `KafkaTemplate` bean appears. Where exactly is the list that told Boot to consider `KafkaAutoConfiguration`, and at what point in startup is the decision made that your own `KafkaTemplate` bean (if you had one) wins over Boot's?

## Definition

Auto-configuration is a set of ordinary `@Configuration` classes shipped inside Boot's jars (and in any library that wants to plug in), each guarded by conditions. `@EnableAutoConfiguration` — which `@SpringBootApplication` includes — registers a *deferred import selector* (`AutoConfigurationImportSelector`) that loads the candidate class names from `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports` on the classpath, applies exclusions and the fast `@ConditionalOnClass` filter, and hands the remaining classes to the container as imports. The container then evaluates the remaining conditions per class and per `@Bean` method as it parses them.

`@SpringBootApplication` = `@SpringBootConfiguration` (a `@Configuration`) + `@EnableAutoConfiguration` + `@ComponentScan` (with filters that exclude other `@SpringBootConfiguration` classes and anything registered through `AutoConfigurationExcludeFilter`).

## Problem solved

Pre-Boot Spring required you to declare a `DataSource`, a `PlatformTransactionManager`, an `EntityManagerFactory`, a `DispatcherServlet`, message converters and a Tomcat connector by hand, in the correct order, for every service. Auto-configuration encodes those defaults once, keyed on what is on the classpath, so a new service needs a starter and a `main` method. The crucial design decision is that defaults *back off*: the moment you declare your own bean, Boot's version is skipped. That is what lets your `DatabaseConfiguration` replace Boot's `MongoClient` without touching Boot.

## How it works

1. `SpringApplication.run` creates the `ApplicationContext` and registers your main class as a bean definition.
2. `ConfigurationClassPostProcessor` parses your class. It sees `@ComponentScan` and scans your packages first — *your* configuration classes and components are now known.
3. It sees the `@Import(AutoConfigurationImportSelector.class)` behind `@EnableAutoConfiguration`. Because the selector is a `DeferredImportSelector`, it runs **after** all user configuration has been parsed.
4. The selector reads `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports` from every jar (via `ImportCandidates.load`), removes duplicates, removes classes listed in `exclude`/`excludeName`/`spring.autoconfigure.exclude`, then runs the `AutoConfigurationImportFilter`s — `OnClassCondition`, `OnBeanCondition`, `OnWebApplicationCondition` — using the pre-computed `META-INF/spring-autoconfigure-metadata.properties` so that jars which are not present are discarded without loading a class.
5. Survivors are sorted: alphabetically first, then by `@AutoConfigureOrder`, then by the `@AutoConfiguration(before=, after=)` graph.
6. Each class is parsed. Class-level `@Conditional`s are evaluated in the `PARSE_CONFIGURATION` phase; `@ConditionalOnBean` / `@ConditionalOnMissingBean` are deliberately evaluated later, in the `REGISTER_BEAN` phase, when all user bean definitions already exist.
7. Every condition outcome is recorded in `ConditionEvaluationReport`, which `--debug` prints and `/actuator/conditions` exposes.

```mermaid
flowchart TD
    a1["@SpringBootApplication"] --> a2["@ComponentScan: user beans parsed"]
    a2 --> a3["DeferredImportSelector runs last"]
    a3 --> a4["Read AutoConfiguration.imports<br/>from every jar"]
    a4 --> a5["Remove excludes"]
    a5 --> a6{"OnClass / OnBean / OnWeb<br/>metadata filter"}
    a6 -->|"fails"| a7["Dropped, class never loaded"]
    a6 -->|"passes"| a8["Sort: alpha, order, before/after"]
    a8 --> a9["Parse class, evaluate<br/>class-level conditions"]
    a9 --> a10{"@ConditionalOnMissingBean<br/>at REGISTER_BEAN phase"}
    a10 -->|"user bean exists"| a11["Boot bean skipped"]
    a10 -->|"none"| a12["Boot bean registered"]
    a11 --> a13["ConditionEvaluationReport"]
    a12 --> a13
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[How Auto-Configuration Works — How it works.excalidraw]]
> [[How Auto-Configuration Works — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The thing to internalise: the ordering guarantee between *user configuration* and *auto-configuration* exists only because of the deferred import. Within auto-configurations, ordering among each other is only what `before`/`after` declares.

## Code

```java
// snippet — a minimal auto-configuration as you would ship it in a shared library
@AutoConfiguration(after = KafkaAutoConfiguration.class)
@ConditionalOnClass(KafkaTemplate.class)
@ConditionalOnProperty(prefix = "niyo.audit", name = "enabled", havingValue = "true", matchIfMissing = true)
@EnableConfigurationProperties(AuditProperties.class)
public class AuditAutoConfiguration {

    @Bean
    @ConditionalOnMissingBean            // the service can replace it with its own bean
    public AuditPublisher auditPublisher(KafkaTemplate<String, Object> template, AuditProperties props) {
        return new KafkaAuditPublisher(template, props.topic());
    }
}
```

```text
# src/main/resources/META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports
com.niyo.platform.audit.AuditAutoConfiguration
```

The library's auto-configuration class must **not** live in a package your service component-scans, otherwise it is picked up as a normal `@Configuration` *before* the deferred import, loses its ordering guarantee, and `@ConditionalOnMissingBean` can fire too early. Keep auto-configurations out of scanned packages and let the imports file find them.

The pure-Java model below is what the selector does, stripped of Spring — a list of candidates, a set of exclusions, a predicate per candidate, and a report of why each one was dropped.

```java
import java.util.*;
import java.util.function.Predicate;

class Candidate {
    final String name;
    final Predicate<Set<String>> condition;   // evaluated against the "classpath"
    Candidate(String name, Predicate<Set<String>> condition) { this.name = name; this.condition = condition; }
}

class ImportSelectorModel {
    static Map<String, String> select(List<Candidate> imports, Set<String> excludes, Set<String> classpath) {
        Map<String, String> report = new LinkedHashMap<>();
        for (Candidate c : imports) {
            if (excludes.contains(c.name)) { report.put(c.name, "excluded"); continue; }
            report.put(c.name, c.condition.test(classpath) ? "matched" : "did not match");
        }
        return report;
    }

    public static void main(String[] args) {
        List<Candidate> imports = List.of(
            new Candidate("KafkaAutoConfiguration", cp -> cp.contains("KafkaTemplate")),
            new Candidate("MongoAutoConfiguration", cp -> cp.contains("MongoClient")),
            new Candidate("RabbitAutoConfiguration", cp -> cp.contains("RabbitTemplate")));
        Set<String> classpath = Set.of("KafkaTemplate", "MongoClient");
        System.out.println(select(imports, Set.of("MongoAutoConfiguration"), classpath));
        // {KafkaAutoConfiguration=matched, MongoAutoConfiguration=excluded, RabbitAutoConfiguration=did not match}
    }
}
```

**Time** O(candidates) · **Space** O(candidates)

## Configuration

```yaml
spring:
  autoconfigure:
    exclude:
      - org.springframework.boot.autoconfigure.mongo.MongoAutoConfiguration
debug: true   # same as --debug: prints the CONDITIONS EVALUATION REPORT at startup
management:
  endpoints:
    web:
      exposure:
        include: health,info,conditions
```

Reading the report: *Positive matches* lists what activated and which condition passed; *Negative matches* lists what did not and the first failing condition; *Exclusions* and *Unconditional classes* are listed separately. When a bean you expected is missing, search the negative matches for its auto-configuration before touching code.

## Pitfalls

> [!warning] Common mistakes
> - **`spring.factories` is dead for auto-configuration.** Boot 2.7 introduced the `.imports` file; Boot 3.0 stopped reading `EnableAutoConfiguration` entries from `spring.factories`. A library that still only has `spring.factories` silently contributes nothing on Boot 3 or 4. Other `spring.factories` keys (listeners, `EnvironmentPostProcessor`) still work.
> - **`@ConditionalOnMissingBean` on a user `@Configuration` is a bug**, not a feature: user classes are parsed in scan order, not after everything else, so whether "the bean is missing" depends on class-name ordering. Only auto-configurations may rely on it ([[Conditional Annotations]]).
> - **`@ComponentScan` reaching into an auto-configuration package** promotes it to user config; see above.
> - **Boot 4 split the auto-configure jar.** A raw library on the classpath (`flyway-core`, `h2`) no longer triggers configuration by itself; you need the matching starter or module (`spring-boot-starter-flyway`, `spring-boot-h2console`). `spring-boot-autoconfigure-classic` restores the monolith as a migration aid ([[Starters & Boot 4 Modularisation]]).
> - **Excluding by class name string** (`excludeName`) survives a missing jar; excluding by class literal does not compile without the jar.

## How it shows up at work

Your `SmeApplication` excludes `MongoAutoConfiguration`, `MongoDataAutoConfiguration` and `MongoReactiveAutoConfiguration` because `DatabaseConfiguration` builds a `MongoClient` with `WriteConcern.MAJORITY` and custom converters. Strictly, the exclusion is belt and braces: `@ConditionalOnMissingBean(MongoClient.class)` would already have backed off once your bean existed. The exclusion is still worth keeping because it makes intent explicit in the conditions report and stops `MongoDataAutoConfiguration` from registering a second `MappingMongoConverter` with different settings. On the ledger and customer services the same mechanism is what lets a shared `platform-observability` library ship a `MeterRegistryCustomizer` that tags every metric with `service` and `env` for Datadog, while any service can override it with its own bean.

## What changed in Boot 4

- The single `spring-boot-autoconfigure` jar is split into per-technology modules (`spring-boot-kafka`, `spring-boot-jackson`, `spring-boot-webmvc`, …); each module carries its own `.imports` file. Package names of auto-configuration classes changed accordingly (for example `org.springframework.boot.kafka.autoconfigure.KafkaAutoConfiguration`), so `exclude = …` references need updating.
- Public members of auto-configuration classes (other than constants) were removed — auto-configurations are not an API to extend.
- `EnvironmentPostProcessor` moved to `org.springframework.boot`.
- Nothing changed in the mechanism itself: `.imports` file, deferred import, conditions, report.

## Interview questions

1. **What does `@SpringBootApplication` expand to?** `@SpringBootConfiguration` (a `@Configuration`), `@EnableAutoConfiguration`, and `@ComponentScan` with filters excluding other Boot configurations and auto-configuration classes.
2. **Where does Boot find auto-configuration classes?** From `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports` in every jar, loaded through `ImportCandidates`; `spring.factories` stopped being consulted for this in 3.0.
3. **Why does my bean win over Boot's?** `AutoConfigurationImportSelector` is a `DeferredImportSelector`, so it runs after user configuration is parsed, and `@ConditionalOnMissingBean` is evaluated in the register-bean phase when user definitions already exist.
4. **Is auto-configuration component scanning?** No. Scanning walks packages for stereotypes; auto-configuration reads an explicit list and filters it. Nothing in Boot's jars is ever scanned.
5. **How do you find out why a bean was not created?** `--debug` or `/actuator/conditions`; look in negative matches for the auto-configuration and read the first failing condition.
6. **How do you ship your own auto-configuration?** `@AutoConfiguration` class guarded by conditions, listed in your jar's `.imports` file, in a package that is not component-scanned, with `@ConditionalOnMissingBean` on each `@Bean` so consumers can override.
7. **What does the `after`/`before` attribute do, and when is it required?** It orders auto-configurations relative to each other so that `@ConditionalOnBean` on a bean created by another auto-configuration sees it; required whenever your condition depends on another auto-configuration's beans.
8. **What is `spring-autoconfigure-metadata.properties`?** An annotation-processor-generated file that lets the import filters evaluate `@ConditionalOnClass` without loading the candidate class, which keeps startup fast when most of the ~150 candidates do not apply.

## Related
### Prerequisites
- [[IoC Container & Dependency Injection]]
- [[@Configuration, @Bean & CGLIB Proxies]]
- [[Component Scanning & Stereotypes]]
### Builds on this
- [[Conditional Annotations]]
- [[Starters & Boot 4 Modularisation]]
- [[SpringApplication Startup Sequence]]
- [[Spring Boot 4.0 — What Changed]]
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
- [ ] Which auto-configurations does the customer service actually activate? Run it with `--debug` once and count the positive matches.
- [ ] Does the shared platform library we depend on have a `.imports` file or only `spring.factories`?
