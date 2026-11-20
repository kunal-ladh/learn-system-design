---
title: Jackson 3 in Spring Boot 4
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [Jackson 3, tools.jackson, JsonMapper, spring-boot-jackson2]
summary: "Jackson 3 moves core and databind to tools.jackson.* (annotations stay in com.fasterxml.jackson.annotation), makes the mapper immutable and built through JsonMapper.builder(), turns exceptions unchecked (JacksonException), folds the Java 8 date/time, Optional and parameter-names modules into databind, and changes defaults — unknown properties ignored, dates as ISO-8601 strings, enums via toString — and Boot 4 adopts it as the default JSON stack with JsonMapperBuilderCustomizer beans, JacksonJsonHttpMessageConverter, spring.jackson.* properties, and a spring-boot-jackson2 module for libraries still on 2.x."
related: ["[[Spring Boot 4.0 — What Changed]]", "[[Spring Boot 3 to 4 Migration]]", "[[Argument Resolvers & Message Converters]]", "[[Records]]", "[[Date and Time API]]", "[[Spring Boot 4.1 — What Changed]]"]
priority: medium
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Jackson 3 in Spring Boot 4

> [!abstract] In one sentence
> Jackson 3 is Jackson 2 with the decisions its maintainers regretted reversed — new package so both can coexist, an immutable mapper so configuration cannot race, unchecked exceptions, sane date and unknown-property defaults — and Boot 4 makes it the default, so the migration question is "which of my payloads change shape" rather than "does it compile".

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A Boot 3.5 service serializes `Instant createdAt` and a consumer parses it as epoch milliseconds. After moving to Boot 4 with no Jackson configuration, does the consumer still work? And does `objectMapper.registerModule(new JavaTimeModule())` still compile?

## Definition

Jackson 3.0 (GA October 2025) changes four things at once:

| Jackson 2 | Jackson 3 |
|---|---|
| `com.fasterxml.jackson.core:jackson-databind`, packages `com.fasterxml.jackson.databind.*` | `tools.jackson.core:jackson-databind`, packages `tools.jackson.databind.*` |
| `com.fasterxml.jackson.annotation.*` | **unchanged** — annotations keep the old group and package |
| `ObjectMapper` mutable; `configure()` after construction | `JsonMapper` (format-specific `ObjectMapper` subclass) immutable; `JsonMapper.builder()...build()`, `mapper.rebuild()` for a modified copy |
| `JsonProcessingException` checked | `JacksonException` unchecked (`DatabindException`, `StreamReadException`, `StreamWriteException`) |
| `jackson-datatype-jsr310`, `-jdk8`, `-parameter-names` modules | built into databind: `java.time`, `Optional`, constructor parameter names work out of the box |
| `JsonParser.Feature` / `JsonGenerator.Feature` | split into `StreamReadFeature`/`StreamWriteFeature` (format-agnostic) and `JsonReadFeature`/`JsonWriteFeature` (JSON-specific) |
| `FAIL_ON_UNKNOWN_PROPERTIES` on, `WRITE_DATES_AS_TIMESTAMPS` on, enums by `name()` | unknown properties ignored, dates/durations as ISO-8601 strings, `READ/WRITE_ENUMS_USING_TO_STRING` on, `FAIL_ON_NULL_FOR_PRIMITIVES` on |

Boot 4 side: `spring-boot-jackson` module auto-configures a `JsonMapper` bean (from `spring.jackson.*` + `JsonMapperBuilderCustomizer` beans + `Module` beans + `@JsonComponent`s), Spring MVC uses `JacksonJsonHttpMessageConverter` (Jackson 2's `MappingJackson2HttpMessageConverter` is deprecated in Framework 7), and `spring-boot-jackson2` auto-configures a Jackson 2 `ObjectMapper` for libraries that still ask for one.

## Problem solved

Jackson 2's `ObjectMapper` was mutable and shared: a library calling `configure(FAIL_ON_UNKNOWN_PROPERTIES, false)` on the injected mapper changed JSON behaviour for the whole application, and configuring after the first use was a documented data race. Checked `JsonProcessingException` forced `try/catch` or wrapping in every caller. Timestamps-as-numbers defaulted to a format nobody wanted in 2025, and failing on unknown properties made every consumer brittle to producer evolution — the opposite of the tolerant-reader rule you want between services. Jackson 3 fixes these at the cost of a one-time migration, and the new package is what makes the migration incremental.

## How it works

Boot's auto-configuration builds the mapper in a fixed order so that overrides compose: `spring.jackson.*` properties → `JsonMapperBuilderCustomizer` beans in `@Order` → registered `Module` beans and `@JsonComponent` serializers → `build()`. The result is immutable; anything that needs a variant (a different inclusion rule for an audit log) calls `mapper.rebuild()` and builds its own.

```mermaid
flowchart TD
    p1["spring.jackson.* properties"] --> b1["JsonMapper.builder()"]
    c1["JsonMapperBuilderCustomizer beans<br/>(ordered)"] --> b1
    m1["Module beans, @JsonComponent"] --> b1
    b1 --> jm["immutable JsonMapper bean"]
    jm --> mvc["JacksonJsonHttpMessageConverter<br/>(MVC request/response)"]
    jm --> kafka["JsonSerializer / JsonDeserializer<br/>(Spring Kafka 4)"]
    jm --> rb["mapper.rebuild() for a variant"]
    j2["spring-boot-jackson2 module"] --> om2["Jackson 2 ObjectMapper bean<br/>for old libraries"]
    om2 -.->|"never used by MVC"| mvc
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Jackson 3 in Spring Boot 4 — How it works.excalidraw]]
> [[Jackson 3 in Spring Boot 4 — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Prediction answered.** Without configuration, Boot 3 already set `WRITE_DATES_AS_TIMESTAMPS=false` (Boot has done so since 2.x), so `Instant` was already an ISO string on 3.5 and nothing changes in Boot 4 — but a service that had explicitly enabled timestamps keeps that only if the property survives the migration. `registerModule(new JavaTimeModule())` does not compile: `JavaTimeModule` is gone (built-in) and `registerModule` is not on the immutable mapper — it lives on the builder as `addModule`.

**Coexistence.** Both generations can sit on one classpath because the packages differ. `spring-boot-jackson2` registers a Jackson 2 `ObjectMapper` bean (configured by the same `spring.jackson.*` properties where they map) so a library that injects `com.fasterxml.jackson.databind.ObjectMapper` still starts. MVC, `RestClient`, Spring Kafka 4's `JsonSerializer` and `@JsonTest` use Jackson 3 regardless.

## Code

```java
// snippet — Boot 4 customiser: decide the defaults you want rather than inherit the new ones silently
@Configuration
class JacksonConfig {
    @Bean
    JsonMapperBuilderCustomizer ledgerJson() {
        return builder -> builder
            .changeDefaultPropertyInclusion(incl -> incl.withValueInclusion(JsonInclude.Include.NON_NULL))
            .disable(DeserializationFeature.FAIL_ON_UNKNOWN_PROPERTIES)      // tolerant reader, now explicit
            .enable(SerializationFeature.WRITE_DATES_AS_TIMESTAMPS)          // only if a consumer truly needs epoch millis
            .addModule(new MoneyModule());                                   // your custom serializers
    }

    @Bean
    JsonMapper auditMapper(JsonMapper mapper) {                                 // a variant without rebuilding from scratch
        return mapper.rebuild().changeDefaultPropertyInclusion(i -> i.withValueInclusion(JsonInclude.Include.ALWAYS)).build();
    }
}
```

```java
// snippet — Jackson 2 vs 3 at the call site
// Jackson 2:  try { json = objectMapper.writeValueAsString(dto); } catch (JsonProcessingException e) { throw new UncheckedIOException(e); }
// Jackson 3:  String json = jsonMapper.writeValueAsString(dto);        // JacksonException is unchecked
PostingEvent event = jsonMapper.readValue(payload, PostingEvent.class); // records: canonical constructor, no annotations
```

The pure-Java block is the design change that matters most — an immutable configuration object built once and copied for variants — stripped of Jackson:

```java
import java.util.*;

final class MapperConfig {
    private final Set<String> enabled;          // immutable after build
    private MapperConfig(Set<String> enabled) { this.enabled = Set.copyOf(enabled); }

    boolean isEnabled(String feature) { return enabled.contains(feature); }
    Builder rebuild() { return new Builder(enabled); }
    static Builder builder() { return new Builder(Set.of("IGNORE_UNKNOWN", "DATES_AS_ISO")); }   // Jackson 3 style defaults

    static final class Builder {
        private final Set<String> features;
        Builder(Set<String> start) { features = new LinkedHashSet<>(start); }
        Builder enable(String f) { features.add(f); return this; }
        Builder disable(String f) { features.remove(f); return this; }
        MapperConfig build() { return new MapperConfig(features); }
    }

    public static void main(String[] args) {
        MapperConfig shared = builder().build();
        MapperConfig audit = shared.rebuild().disable("IGNORE_UNKNOWN").build();   // variant, shared untouched
        System.out.println(shared.isEnabled("IGNORE_UNKNOWN") + " " + audit.isEnabled("IGNORE_UNKNOWN")); // true false
        // there is no shared.configure(...) — a library cannot change the application's JSON behaviour behind your back
    }
}
```

**Time** O(1) lookups · **Space** O(features) per mapper

## Configuration

```yaml
spring:
  jackson:
    default-property-inclusion: non_null
    serialization:
      write-dates-as-timestamps: false
      indent-output: false
    deserialization:
      fail-on-unknown-properties: false
      fail-on-null-for-primitives: true        # Jackson 3 default; be explicit for consumers of ledger events
    mapper:
      accept-case-insensitive-enums: true
    read:                                      # Boot 4.1: JsonReadFeature
      allow-trailing-comma: false
    write:                                     # Boot 4.1: JsonWriteFeature
      escape-non-ascii: false
    time-zone: UTC
    locale: en_IN
```

```xml
<!-- only while a library still needs com.fasterxml.jackson.databind.ObjectMapper -->
<dependency><groupId>org.springframework.boot</groupId><artifactId>spring-boot-jackson2</artifactId></dependency>
```

## Pitfalls

> [!warning] Common mistakes
> - **Find-and-replace `com.fasterxml.jackson` → `tools.jackson`.** The annotations package did *not* move; the replace breaks every `@JsonProperty` import. Replace `com.fasterxml.jackson.databind` and `.core` only.
> - **Default drift across the migration.** Enum serialization switched to `toString()`; if an enum overrides `toString` for display, the wire value changes. Audit enums with a custom `toString` before the bump.
> - **`FAIL_ON_NULL_FOR_PRIMITIVES` now on.** A payload with `"amount": null` into an `int` field fails on Jackson 3 where Jackson 2 gave `0`. Either is defensible; decide and pin.
> - **Mutating the shared mapper.** There is no `configure()` on the built mapper; code that did `mapper.configure(...)` in a `@PostConstruct` must move into a `JsonMapperBuilderCustomizer`.
> - **Catching `JsonProcessingException`.** Compile error after the move; catch `JacksonException` or nothing. Grep for `UncheckedIOException` wrappers that existed only for Jackson.
> - **Assuming `spring-boot-jackson2` makes MVC use Jackson 2.** It does not; it only provides a Jackson 2 bean. Payload behaviour over HTTP is Jackson 3's.
> - **Kafka consumers on Jackson 2 reading Jackson 3 producers.** Same JSON, so fine — except for the date and enum defaults above. Pin producer behaviour until every consumer is on the tolerant settings.

## How it shows up at work

The agent onboarding guide's claim "records with Jackson need zero config" is right in both generations; the piece it misses is `BeanRegistry`'s global `objectMapper.configure(FAIL_ON_UNKNOWN_PROPERTIES, false)` — that line becomes a customiser, and on Jackson 3 it is redundant. The real risk is Kafka: ledger events carry `Instant` and enum fields consumed by services on different Boot versions; a `@JsonTest` contract test per event type, run against both the 3.5 and the 4.x branch, is the cheapest insurance, and pinning `spring.jackson.*` explicitly in every producer removes the dependence on defaults entirely. Where a platform library still injects the Jackson 2 `ObjectMapper` (older AWS SDK integrations, springdoc before its Jackson 3 line), the `jackson2` module keeps it alive until the library moves.

## What changed in Boot 4

- 4.0: Jackson 3 default, `JsonMapper` bean, `JsonMapperBuilderCustomizer`, `JacksonJsonHttpMessageConverter`, `spring-boot-jackson2` compatibility module, `spring.jackson.*` properties retargeted.
- 4.1: `spring.jackson.read.*` and `spring.jackson.write.*` for the JSON-specific stream features.

## Interview questions

1. **Why did Jackson 3 change its package?** So 2.x and 3.x can coexist on one classpath and libraries can migrate independently; annotations stayed put so model classes compile against both.
2. **What is immutable in Jackson 3 and why?** The mapper; configuration happens on the builder, which removes the shared-mutable-state race and the "library reconfigures my mapper" problem. `rebuild()` gives a variant.
3. **Which defaults changed?** Unknown properties ignored, dates/durations as ISO strings, enums via `toString`, null-for-primitives fails; Java time/Optional/parameter-names built in.
4. **Are exceptions still checked?** No — `JacksonException` is a `RuntimeException`.
5. **How does Boot 4 build the mapper?** `spring.jackson.*` → ordered `JsonMapperBuilderCustomizer`s → modules and `@JsonComponent`s → `build()`; MVC and Kafka use that bean.
6. **How do you keep a Jackson-2-only library working?** `spring-boot-jackson2`, which auto-configures a Jackson 2 `ObjectMapper` bean alongside the Jackson 3 `JsonMapper`.
7. **What is the safest way to migrate serialized contracts?** Contract tests (`@JsonTest`, `JacksonTester`) per DTO/event, explicit `spring.jackson.*` pins, and an audit of enums with custom `toString`.

## Related
### Prerequisites
- [[Argument Resolvers & Message Converters]]
- [[Records]]
- [[Date and Time API]]
### Builds on this
- [[Spring Boot 4.0 — What Changed]]
- [[Spring Boot 3 to 4 Migration]]
- [[Spring Boot 4.1 — What Changed]]
- [[Schema Registry & Serialization]]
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
- [ ] Which enums in ledger events override `toString`? List them before the Boot 4 bump.
- [ ] Does our springdoc version have a Jackson 3 release, or does it need the `jackson2` bridge?

Sources: https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes · https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.1-Release-Notes
