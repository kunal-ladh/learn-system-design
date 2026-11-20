---
title: Conditional Annotations
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [ConditionalOnClass, ConditionalOnMissingBean, ConditionalOnProperty, Conditions]
summary: "The @Conditional family (OnClass, OnMissingClass, OnBean, OnMissingBean, OnProperty, OnBooleanProperty, OnWebApplication, OnExpression, OnResource, OnJava, OnCloudPlatform) decides at parse or register time whether a configuration class or @Bean method is used; the trap is that OnBean/OnMissingBean only see beans registered so far, which is why they are safe in ordered auto-configurations and unreliable in user configuration."
related: ["[[How Auto-Configuration Works]]", "[[Profiles, Properties & @ConfigurationProperties]]", "[[Starters & Boot 4 Modularisation]]", "[[Spring Boot Testing]]"]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Conditional Annotations

> [!abstract] In one sentence
> A condition is a predicate the container evaluates while reading a configuration class — against the classpath, the `Environment`, the web type or the beans registered *so far* — and that last phrase is the whole reason `@ConditionalOnMissingBean` is a safe back-off in an auto-configuration and a coin toss in your own code.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Two of your own `@Configuration` classes each declare a `Clock` bean, both guarded by `@ConditionalOnMissingBean(Clock.class)`. How many `Clock` beans end up in the context, and what decides it?

## Definition

`@Conditional(SomeCondition.class)` is a Spring Framework annotation; a `Condition` has one method, `matches(ConditionContext, AnnotatedTypeMetadata)`. Boot ships a family of composed annotations built on `SpringBootCondition`, which adds a recorded outcome (`ConditionOutcome` with a message) for the conditions report. A condition can sit on a `@Configuration` class (skipping the whole class, including its `@Bean` methods and `@Import`s) or on a single `@Bean` method.

| Annotation | Evaluated against | Phase |
|---|---|---|
| `@ConditionalOnClass` / `@ConditionalOnMissingClass` | classpath (`value` as class literal or `name` as string) | parse |
| `@ConditionalOnBean` / `@ConditionalOnMissingBean` | bean definitions registered so far (by type, name or annotation) | register-bean |
| `@ConditionalOnSingleCandidate` | exactly one bean of the type, or one `@Primary` | register-bean |
| `@ConditionalOnProperty` | `Environment`: `prefix`, `name`, `havingValue`, `matchIfMissing` | parse |
| `@ConditionalOnBooleanProperty` (Boot 3.5+) | a boolean property, `havingValue = true/false` | parse |
| `@ConditionalOnExpression` | SpEL over the `Environment` | parse |
| `@ConditionalOnWebApplication(type = SERVLET/REACTIVE/ANY)` / `@ConditionalOnNotWebApplication` | the context type | parse |
| `@ConditionalOnResource` | a resource location exists | parse |
| `@ConditionalOnJava`, `@ConditionalOnCloudPlatform`, `@ConditionalOnThreading` | runtime facts | parse |
| `@Profile` | active profiles (it is a condition too) | parse |

## Problem solved

Auto-configuration must be *correct by default* on a classpath it cannot know in advance. Conditions let one jar carry configuration for many optional integrations without forcing the dependencies, and they let defaults yield to user intent with no explicit "override" API. They also give libraries a way to be switched off by a property, which is the knob you turn in tests and in incident mitigation.

## How it works

Conditions run inside `ConfigurationClassParser` and `ConfigurationClassBeanDefinitionReader`. The parser calls `ConditionEvaluator.shouldSkip` twice for every configuration class: once in `PARSE_CONFIGURATION` (for conditions that declare that phase — classpath, property, web type) and once in `REGISTER_BEAN` (for bean-presence conditions). Boot's `OnBeanCondition` runs only in the register phase because the bean registry is only trustworthy after every configuration class has been parsed. Even then, it can only see definitions registered *before the current class is read*; definitions created later by other configurations, by `BeanDefinitionRegistryPostProcessor`s, or by `@Bean` methods in a class parsed afterwards are invisible. That is why Boot evaluates auto-configurations last and orders them with `before`/`after`.

```mermaid
flowchart TD
    p1["Parse configuration class"] --> p2{"PARSE_CONFIGURATION<br/>OnClass, OnProperty, OnWeb"}
    p2 -->|"no match"| p3["Skip class and all @Bean methods"]
    p2 -->|"match"| p4["Collect @Bean methods and @Imports"]
    p4 --> p5["...all user classes, then auto-configs..."]
    p5 --> p6{"REGISTER_BEAN<br/>OnBean, OnMissingBean"}
    p6 -->|"bean already registered"| p7["Skip this @Bean"]
    p6 -->|"not registered yet"| p8["Register bean definition"]
    p7 --> p9["Outcome recorded in report"]
    p8 --> p9
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Conditional Annotations — How it works.excalidraw]]
> [[Conditional Annotations — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The order of evaluation among several conditions on the same element is `@Order`/`Ordered` on the condition classes; Boot's `OnClassCondition` is `HIGHEST_PRECEDENCE` so a missing class short-circuits before anything touches the bean registry.

## Code

```java
// snippet — the canonical shapes, as used in Boot's own code
@AutoConfiguration(after = DataSourceAutoConfiguration.class)
@ConditionalOnClass({ DataSource.class, JdbcTemplate.class })
@ConditionalOnSingleCandidate(DataSource.class)              // one DataSource, or one @Primary
public class JdbcTemplateAutoConfiguration {

    @Bean
    @Primary
    @ConditionalOnMissingBean(JdbcOperations.class)           // by interface, so any user impl backs it off
    JdbcTemplate jdbcTemplate(DataSource dataSource, JdbcProperties properties) { /* ... */ }
}

// A feature flag you can flip per environment; matchIfMissing makes the default "on".
@Configuration
@ConditionalOnBooleanProperty(name = "niyo.outbox.enabled", matchIfMissing = true)
class OutboxConfiguration { /* ... */ }

// Your own condition when the built-ins do not fit.
class OnKafkaBootstrapCondition extends SpringBootCondition {
    @Override
    public ConditionOutcome getMatchOutcome(ConditionContext ctx, AnnotatedTypeMetadata md) {
        boolean has = ctx.getEnvironment().containsProperty("spring.kafka.bootstrap-servers");
        return has ? ConditionOutcome.match("bootstrap servers set")
                   : ConditionOutcome.noMatch("spring.kafka.bootstrap-servers missing");
    }
}
```

The pure-Java version of the two-phase model shows why ordering matters: `OnMissingBean` only looks at what has been registered before it runs.

```java
import java.util.*;

class Registry {
    private final Set<String> types = new LinkedHashSet<>();
    boolean has(String type) { return types.contains(type); }
    void register(String type) { types.add(type); }
}

class TwoPhaseModel {
    // Each config: name, type it provides, whether it is guarded by OnMissingBean
    record Config(String name, String provides, boolean onMissingBean) {}

    static List<String> run(List<Config> parseOrder) {
        Registry registry = new Registry();
        List<String> registered = new ArrayList<>();
        for (Config c : parseOrder) {                        // REGISTER_BEAN phase, in parse order
            if (c.onMissingBean() && registry.has(c.provides())) continue;   // skipped
            registry.register(c.provides());
            registered.add(c.name());
        }
        return registered;
    }

    public static void main(String[] args) {
        var a = new Config("AlphaConfig", "Clock", true);
        var b = new Config("BetaConfig", "Clock", true);
        System.out.println(run(List.of(a, b)));   // [AlphaConfig]  — first one wins
        System.out.println(run(List.of(b, a)));   // [BetaConfig]   — order flips the result
    }
}
```

**Time** O(configs) · **Space** O(types)

## Configuration

```yaml
niyo:
  outbox:
    enabled: false          # flips OutboxConfiguration off in a test profile
spring:
  main:
    web-application-type: none   # makes @ConditionalOnWebApplication fail — worker pods
```

`spring.main.web-application-type=none` is how a Kafka-only worker built from the same codebase as the API runs without Tomcat: every `@ConditionalOnWebApplication` configuration (MVC, security filter chain, actuator web endpoints) drops out.

## Pitfalls

> [!warning] Common mistakes
> - **`@ConditionalOnMissingBean` in user configuration.** Two user classes with the same guarded bean: the one parsed first wins, and parse order is component-scan order (file-system order of the class files on most JVMs). Tests and prod can differ. If you need "default unless overridden" in your own code, make it an auto-configuration in a library or use a property.
> - **`@ConditionalOnBean` on a bean another auto-configuration creates** without `after = ThatAutoConfiguration.class`: the condition is evaluated before the bean exists and silently fails. The report says "did not find any beans".
> - **Class literals in `@ConditionalOnClass` on a `@Bean` method** can throw `NoClassDefFoundError` when the class is absent, because the method's annotations are read reflectively. On a class-level annotation Boot reads ASM metadata and it is safe; on methods use `name = "fully.qualified.Name"`.
> - **`havingValue` compares strings**: `havingValue = "true"` matches `TRUE` too (case-insensitive) but `matchIfMissing` defaults to `false`, so an unset property disables the feature unless you say otherwise.
> - **`@Profile` is also a condition**, and it composes with the others by AND. `@Profile("!prod")` is legal and often clearer than an expression.

## How it shows up at work

The agent-onboarding service runs two deployments from one artifact: the API (`web-application-type: servlet`) and a worker (`none`). Everything web-related disappears from the worker via `@ConditionalOnWebApplication`, which is why its `/actuator/health` is served through a tiny separate management port configuration rather than the main server. The SQS listener for NSDL S2S callbacks is behind `@ConditionalOnBooleanProperty(name = "niyo.sqs.listeners.enabled")` so that the same pod can be deployed as "consumer off" during an incident without a code change — exactly the flip you used when the consumer rebalancing incident needed one group drained ([[Kafka Consumers & Consumer Groups]]).

## What changed in Boot 4

- `@ConditionalOnBooleanProperty` (added in 3.5) is the preferred way to express a boolean flag; `@ConditionalOnProperty(havingValue = "true")` still works.
- Auto-configuration classes and the conditions that reference them moved into per-module packages (`org.springframework.boot.<tech>.autoconfigure`). The condition annotations themselves stayed in `org.springframework.boot.autoconfigure.condition`.
- `ConditionalOnEnabledTracing` was renamed `ConditionalOnEnabledTracingExport` alongside `management.tracing.export.enabled`.

## Interview questions

1. **What is the difference between `@ConditionalOnClass` and `@ConditionalOnBean`?** Classpath presence versus a bean definition already registered; the first is evaluated at parse time and is cheap, the second only at register time and only against beans registered so far.
2. **Why is `@ConditionalOnMissingBean` safe in auto-configuration but not in your `@Configuration`?** Auto-configurations are imported last through a deferred selector, so all user beans are known; user classes are parsed in scan order with no such guarantee.
3. **How do you make a library feature switchable by a property?** `@ConditionalOnProperty`/`@ConditionalOnBooleanProperty` on the configuration class with `matchIfMissing` chosen deliberately.
4. **What does `@ConditionalOnSingleCandidate` add over `@ConditionalOnBean`?** It also requires that exactly one bean of that type exists, or that one is `@Primary`, so an auto-configured `JdbcTemplate` is not built against an ambiguous `DataSource`.
5. **How would you write a custom condition?** Extend `SpringBootCondition` and return a `ConditionOutcome` with a message so it shows up in the report; or implement `Condition` directly for a plain Spring project.
6. **How does `@Profile` relate?** It is `@Conditional(ProfileCondition.class)`; it ANDs with any other condition on the same element.
7. **What happens to `@Bean` methods when their class-level condition fails?** The whole class is skipped: no beans, no imports, no `@EnableConfigurationProperties` from it.

## Related
### Prerequisites
- [[How Auto-Configuration Works]]
- [[Profiles, Properties & @ConfigurationProperties]]
### Builds on this
- [[Starters & Boot 4 Modularisation]]
- [[Spring Boot Testing]]
- [[Embedded Servers & Thread Pools]]
### Questions this answers
- [[Spring Boot Internals Interview Questions]]
- [[Coding Exercises — Java & Spring]]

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
- [ ] Do any of our services have `@ConditionalOnMissingBean` on user configuration classes? Grep and check whether test contexts depend on scan order.
- [ ] Which conditions guard the Datadog `MeterRegistry` in our platform library, and what does the worker profile see?
