---
title: Starters & Boot 4 Modularisation
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Starters, Spring Boot starters, Boot 4 modules]
summary: "A starter is an empty jar whose only job is a curated, version-managed dependency list; Boot 4 split the monolithic spring-boot-autoconfigure and spring-boot-actuator-autoconfigure jars into per-technology modules (spring-boot-kafka, spring-boot-webmvc, spring-boot-jackson, ...) so a starter now pulls both the library and the auto-configuration that knows about it — which is why a raw library on the classpath no longer configures itself in Boot 4."
related: ["[[How Auto-Configuration Works]]", "[[Spring Boot 4.0 — What Changed]]", "[[Spring Boot 3 to 4 Migration]]", "[[Jackson 3 in Spring Boot 4]]"]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Starters & Boot 4 Modularisation

> [!abstract] In one sentence
> A starter contains no code — it is a `pom` that says "if you want web, you need Tomcat, MVC, Jackson and these versions" — and Boot 4 made each starter also carry the auto-configuration module for its technology, so the classpath finally mirrors what Boot will configure.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> In Boot 3, adding `flyway-core` alone ran migrations at startup. In Boot 4 it does not. What was removed from the classpath, and which artifact restores the Boot 3 behaviour wholesale?

## Definition

A **starter** is an artifact named `spring-boot-starter-<tech>` with no classes of its own: it declares the dependencies a technology needs so you do not hunt for compatible versions. Versions come from `spring-boot-dependencies`, the BOM that `spring-boot-starter-parent` imports (or that you import yourself with `dependencyManagement` when you cannot use the parent). Third-party starters follow the convention `<tech>-spring-boot-starter`.

An **auto-configuration module** in Boot 4 is a jar named `spring-boot-<tech>` (no `starter`) that contains the `@AutoConfiguration` classes, their properties classes and the `.imports` file for that technology. In Boot 3 all of those lived in one `spring-boot-autoconfigure` jar (and `spring-boot-actuator-autoconfigure` for actuator pieces) regardless of what you used.

## Problem solved

Two problems. First, dependency alignment: Spring, Jackson, Hibernate, Tomcat, Micrometer and the Kafka client each have their own release trains, and the BOM is the one place where "these versions work together" is asserted and tested. Second, in Boot 4, startup cost and clarity: with ~150 candidate auto-configurations in one jar, every service paid the metadata-filter cost for technologies it never used, and the dependency graph of `spring-boot-autoconfigure` pulled in optional compile dependencies that confused build tools and native-image analysis. Splitting the jar means a Kafka worker's classpath carries Kafka auto-configuration and nothing about MVC, Jackson or JPA.

## How it works

```mermaid
flowchart LR
    s1["spring-boot-starter-webmvc"] --> l1["spring-webmvc"]
    s1 --> l2["spring-boot-starter-tomcat"]
    s1 --> l3["spring-boot-starter-json<br/>(Jackson 3)"]
    s1 --> m1["spring-boot-webmvc<br/>(auto-config module)"]
    m1 --> m2["spring-boot-web-server"]
    m1 --> m3["spring-boot-http-converter"]
    s1 --> p1["spring-boot-starter<br/>(core, logging, yaml)"]
    p1 --> c1["spring-boot"]
    p1 --> c2["spring-boot-autoconfigure<br/>(core only in Boot 4)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Starters & Boot 4 Modularisation — How it works.excalidraw]]
> [[Starters & Boot 4 Modularisation — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Resolution is plain Maven/Gradle transitive dependency resolution: the starter's `pom` lists the modules, the BOM pins versions, and the `.imports` file inside each module is found on the classpath by `ImportCandidates` ([[How Auto-Configuration Works]]). The starter is an entry point to the graph; nothing in Boot checks "is starter X present".

Boot 4 naming, the pieces you will touch:

| Boot 3 | Boot 4 | Notes |
|---|---|---|
| `spring-boot-starter-web` | `spring-boot-starter-webmvc` | old name kept, deprecated |
| `spring-boot-starter-test` | `spring-boot-starter-test` + per-tech test starters such as `spring-boot-starter-webmvc-test`, `spring-boot-starter-data-jpa-test`, `spring-boot-starter-data-mongodb-test` | slice annotations moved to tech packages |
| `spring-boot-autoconfigure` (everything) | `spring-boot-autoconfigure` (core) + `spring-boot-kafka`, `spring-boot-data-mongodb`, `spring-boot-jackson`, `spring-boot-security`, `spring-boot-actuator`, `spring-boot-micrometer`, `spring-boot-opentelemetry`, … | `spring-boot-autoconfigure-classic` re-aggregates all for migration |
| `spring-boot-starter-actuator` | same, plus `spring-boot-starter-opentelemetry` for OTLP export | |
| `flyway-core` alone triggered Flyway | `spring-boot-starter-flyway` | raw library no longer enough |
| `h2` alone gave the console | `spring-boot-h2console` | |

## Code

```java
// snippet — a custom starter is just a pom plus a module jar
// 1. platform-audit-spring-boot-autoconfigure: @AutoConfiguration classes + .imports
// 2. platform-audit-spring-boot-starter: pom only
//    <dependency> platform-audit-core </dependency>
//    <dependency> platform-audit-spring-boot-autoconfigure </dependency>
//    <dependency> spring-boot-starter </dependency>
```

```xml
<!-- Maven: import the BOM without using the parent -->
<dependencyManagement>
  <dependencies>
    <dependency>
      <groupId>org.springframework.boot</groupId>
      <artifactId>spring-boot-dependencies</artifactId>
      <version>4.1.0</version>
      <type>pom</type>
      <scope>import</scope>
    </dependency>
  </dependencies>
</dependencyManagement>
```

To see what a starter actually brings: `./mvnw dependency:tree -Dincludes=org.springframework.boot` or `./gradlew dependencies --configuration runtimeClasspath`. Do this before you add a starter "just to try" — `spring-boot-starter-data-jpa` on a Mongo service drags in Hibernate and a `DataSource` auto-configuration that fails fast at startup without a URL.

## Configuration

```yaml
# Opting out of a technology a starter pulled in but you do not want configured
spring:
  autoconfigure:
    exclude:
      - org.springframework.boot.jdbc.autoconfigure.DataSourceAutoConfiguration
```

Boot 4 package names: the class lives in the module's package, not under `org.springframework.boot.autoconfigure.*`. The `spring-boot-properties-migrator` dependency reports renamed properties at startup; add it at runtime scope during an upgrade and remove it after.

## Pitfalls

> [!warning] Common mistakes
> - **Managing a version the BOM already manages** (`<jackson.version>` or an explicit `kafka-clients` version) silently breaks alignment. Override through the BOM's property names (`<kafka.version>`) if you must, and know you are off the tested path.
> - **Mixing Boot 3 and Boot 4 starters** (e.g. a third-party `-spring-boot-starter` built against `spring-boot-autoconfigure` 3.x) compiles but its `@ConditionalOnClass` references to moved classes fail. Check that the library has a Boot 4 line.
> - **`spring-boot-autoconfigure-classic` as a permanent fix.** It restores the monolith, including the "raw library triggers config" behaviour, but it is a migration aid; remove it once the starters are explicit.
> - **The old starter names in Boot 4 are deprecated aliases**, not removed; they will go in a later 4.x. Rename when you touch the build file.
> - **Test slices**: `@WebMvcTest` is now in `org.springframework.boot.webmvc.test.autoconfigure` and needs `spring-boot-starter-webmvc-test`; the umbrella `spring-boot-starter-test` no longer provides every slice.

## How it shows up at work

The "20+ dependency upgrades" on the customer service were largely a BOM-alignment exercise: once the parent moved to Boot 3, every version you had pinned by hand (Jackson, Hibernate validator, `kafka-clients`, Micrometer) conflicted with the managed one and had to be unpinned or deliberately overridden. The lesson that generalises: pin as little as possible, and let the BOM own the versions. For the Boot 4 move the inventory step is the same, with one addition — list every technology each service really uses (MVC, Mongo, Kafka, Redis, actuator, OTel) and add the explicit starter for each, because the classic jar's implicit behaviour is gone ([[Spring Boot 3 to 4 Migration]]).

## What changed in Boot 4

- Modularised auto-configuration and actuator jars; per-technology starters and test starters; `spring-boot-autoconfigure-classic` and `spring-boot-actuator-autoconfigure-classic` as the escape hatch.
- New starters: `spring-boot-starter-opentelemetry`, `spring-boot-starter-kotlin-serialization`, `spring-boot-starter-webmvc` (renamed), plus Boot 4.1's `spring-boot-starter-grpc` auto-configuration via Spring gRPC 1.1.
- Undertow support removed; Jetty and Tomcat remain.
- Jackson 2 lives in a separate, deprecated `spring-boot-jackson2` module ([[Jackson 3 in Spring Boot 4]]).

## Interview questions

1. **What is in a starter jar?** Nothing but a `pom` with dependencies; versions come from the `spring-boot-dependencies` BOM.
2. **How does Boot know a starter is present?** It does not; it only sees the classes and `.imports` files the starter transitively brought.
3. **What did Boot 4 change about auto-configuration packaging?** The monolithic jar split into per-technology modules, each with its own `.imports`; starters now carry the module, so a raw library no longer self-configures.
4. **A library has no Boot 4 starter yet; what are your options?** Add `spring-boot-autoconfigure-classic` temporarily, or write the small `@AutoConfiguration` yourself in your platform library.
5. **How do you override a managed version safely?** Set the BOM's version property (`<kafka.version>`), not a direct version on the dependency, and record why.
6. **Why would you import the BOM rather than use the parent?** When you already have a corporate parent; the BOM gives version management without the parent's plugin configuration.
7. **What is `spring-boot-properties-migrator`?** A runtime-scope helper that logs renamed/removed properties and temporarily remaps the renamed ones.

## Related
### Prerequisites
- [[How Auto-Configuration Works]]
- [[Conditional Annotations]]
### Builds on this
- [[Spring Boot 4.0 — What Changed]]
- [[Spring Boot 3 to 4 Migration]]
- [[Spring Boot Testing]]
- [[Jackson 3 in Spring Boot 4]]
### Questions this answers
- [[Spring Boot Internals Interview Questions]]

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
- [ ] Which versions in our services' build files are pinned outside the BOM today, and why?
- [ ] Does the ledger service's Flyway setup rely on `flyway-core` alone (it will stop running on Boot 4)?

Sources: https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes · https://www.danvega.dev/blog/spring-boot-3-to-4-migration
