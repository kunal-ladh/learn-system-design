---
title: ApplicationContext vs BeanFactory
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [refresh(), DefaultListableBeanFactory, Context hierarchy]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[IoC Container & Dependency Injection]]", "[[Bean Lifecycle]]", "[[Spring Events]]", "[[SpringApplication Startup Sequence]]", "[[Profiles, Properties & @ConfigurationProperties]]"]
summary: "BeanFactory is the minimal container contract (getBean, containsBean, lazy creation); ApplicationContext extends it with eager singleton creation, automatic BeanPostProcessor registration, events, Environment, i18n and resource loading, and its refresh() method is the twelve-step startup sequence that every Spring Boot application runs."
created: 2026-11-04
updated: 2026-11-04
---

# ApplicationContext vs BeanFactory

> [!abstract] In one sentence
> `BeanFactory` is the interface that can hand you a bean; `ApplicationContext` is the interface that runs an application — it wraps a `DefaultListableBeanFactory`, pre-instantiates singletons, registers post-processors by itself, publishes events, exposes the `Environment` and, in Boot, starts the embedded server inside `onRefresh()`.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Boot creates the embedded Tomcat during `refresh()`. Which step is it — before or after your singletons are instantiated? Think about what a `@Bean Filter` needs.

## Definition

`BeanFactory` (`org.springframework.beans.factory`) is the root interface of the container: `getBean`, `getBeanProvider`, `containsBean`, `isSingleton`, `getType`. `HierarchicalBeanFactory` adds a parent; `ListableBeanFactory` adds enumeration (`getBeansOfType`, `getBeanNamesForAnnotation`). The one concrete implementation you will meet is `DefaultListableBeanFactory`, which is also a `BeanDefinitionRegistry`.

`ApplicationContext` (`org.springframework.context`) extends `ListableBeanFactory`, `HierarchicalBeanFactory`, `EnvironmentCapable`, `MessageSource`, `ApplicationEventPublisher` and `ResourcePatternResolver`. `ConfigurableApplicationContext` adds `refresh()`, `close()`, `registerShutdownHook()` and `getBeanFactory()`. Every `ApplicationContext` *contains* a `DefaultListableBeanFactory` and delegates bean work to it.

## Problem solved

A bare `BeanFactory` is a lazy registry: it creates a bean when asked and nothing else. An application needs startup orchestration (create everything now so failures are immediate), extension registration (find and install every `BeanPostProcessor` without the user wiring them), configuration (`Environment`, profiles, property sources), a message bus between components ([[Spring Events]]), and resource access (`classpath:`, `file:`). `ApplicationContext` is the `BeanFactory` plus all of that. In practice you never instantiate a `BeanFactory` directly; the distinction matters because the interview question is common and because `refresh()` explains the order in which things happen at startup.

## How it works

`AbstractApplicationContext.refresh()` is a template method. Each step is a hook you may have touched without knowing it:

```mermaid
flowchart TD
    n1["prepareRefresh<br/>(Environment, start time)"] --> n2["obtainFreshBeanFactory<br/>(new DefaultListableBeanFactory,<br/>load definitions)"]
    n2 --> n3["prepareBeanFactory<br/>(class loader, Aware processor,<br/>resolvable dependencies)"]
    n3 --> n4["postProcessBeanFactory<br/>(web: request/session scopes)"]
    n4 --> n5["invokeBeanFactoryPostProcessors<br/>(ConfigurationClassPostProcessor,<br/>placeholders)"]
    n5 --> n6["registerBeanPostProcessors"]
    n6 --> n7["initMessageSource<br/>initApplicationEventMulticaster"]
    n7 --> n8["onRefresh<br/>(Boot: create embedded<br/>web server)"]
    n8 --> n9["registerListeners"]
    n9 --> n10["finishBeanFactoryInitialization<br/>(instantiate all non-lazy<br/>singletons)"]
    n10 --> n11["finishRefresh<br/>(LifecycleProcessor.start,<br/>ContextRefreshedEvent)"]
    n11 --> n12(["Boot: web server started,<br/>ApplicationStartedEvent,<br/>ApplicationReadyEvent"])
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[ApplicationContext vs BeanFactory — How it works.excalidraw]]
> [[ApplicationContext vs BeanFactory — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Where Boot plugs in.** `ServletWebServerApplicationContext.onRefresh()` creates the `WebServer` (Tomcat) with its `ServletContext`, but does not start it; `finishRefresh()` starts it after all singletons exist, so every `Filter`, `Servlet` and `SecurityFilterChain` bean is ready before the first socket is accepted. That answers the predict question: created *before* singletons, started *after*. The full Boot wrapper — `SpringApplication.run`, listeners, `Environment` preparation, failure analysers — is in [[SpringApplication Startup Sequence]].

**Context implementations you will see in stack traces.**

| Class | When |
|---|---|
| `AnnotationConfigApplicationContext` | Non-web Boot app, plain Spring tests, Kafka-only workers |
| `AnnotationConfigServletWebServerApplicationContext` | Boot with `spring-boot-starter-web` (Servlet stack) |
| `AnnotationConfigReactiveWebServerApplicationContext` | Boot with WebFlux |
| `GenericApplicationContext` | The programmatic base; AOT-generated contexts use it |
| `StaticApplicationContext` | Tests that register beans by hand |

**Parent and child contexts.** A child context can see its parent's beans; the parent cannot see the child's. Spring Cloud uses a bootstrap parent context; the classic Spring MVC deployment had a root context (services) and a `DispatcherServlet` child context (controllers). Boot normally runs a single context, which is why "singleton per context" and "singleton per JVM" coincide in your services — except in tests, where the context cache may hold several ([[Testing Spring Applications]]).

**Lazy vs eager.** `BeanFactory` creates on demand. `ApplicationContext` pre-instantiates non-lazy singletons in `finishBeanFactoryInitialization` so that misconfiguration fails at startup. `spring.main.lazy-initialization=true` turns the whole context lazy — faster startup, errors at first request; acceptable for local development, risky in production behind a readiness probe.

## Code

The programmatic form makes the delegation visible: the context owns a bean factory, registers definitions into it, and `refresh()` does the rest.

```java
// snippet
try (var ctx = new AnnotationConfigApplicationContext()) {
    ctx.getEnvironment().setActiveProfiles("local");
    ctx.register(AppConfig.class);                 // definitions only
    ctx.refresh();                                 // the twelve steps above
    DefaultListableBeanFactory bf = ctx.getDefaultListableBeanFactory();
    System.out.println(bf.getBeanDefinitionCount());
    Ledger ledger = ctx.getBean(Ledger.class);     // delegates to bf.getBean
}                                                  // close(): destroy callbacks, in reverse order
```

A lookup-only contract versus a lifecycle-owning one, in pure Java, to fix the shape of the two interfaces in your head:

```java
import java.util.*;
import java.util.function.Supplier;

/** The BeanFactory contract: lookup, lazy by nature. */
interface BeanFactory {
    <T> T getBean(Class<T> type);
    boolean containsBean(String name);
}

/** The ApplicationContext contract: a BeanFactory plus application services. */
interface ApplicationContext extends BeanFactory, AutoCloseable {
    void refresh();
    void publishEvent(Object event);
    Map<String, String> environment();
}

class SimpleContext implements ApplicationContext {
    private final Map<Class<?>, Supplier<?>> definitions = new LinkedHashMap<>();
    private final Map<Class<?>, Object> singletons = new HashMap<>();
    private final List<java.util.function.Consumer<Object>> listeners = new ArrayList<>();
    private final Map<String, String> env = new HashMap<>(Map.of("spring.profiles.active", "local"));

    <T> void register(Class<T> type, Supplier<T> factory) { definitions.put(type, factory); }
    void addListener(java.util.function.Consumer<Object> l) { listeners.add(l); }

    @Override public void refresh() {                       // eager: instantiate every singleton now
        definitions.forEach((type, factory) -> singletons.put(type, factory.get()));
        publishEvent("ContextRefreshedEvent");
    }
    @Override @SuppressWarnings("unchecked")
    public <T> T getBean(Class<T> type) {
        Object b = singletons.get(type);
        if (b == null) throw new NoSuchElementException("NoSuchBeanDefinitionException: " + type.getSimpleName());
        return (T) b;
    }
    @Override public boolean containsBean(String name) {
        return definitions.keySet().stream().anyMatch(c -> c.getSimpleName().equals(name));
    }
    @Override public void publishEvent(Object event) { listeners.forEach(l -> l.accept(event)); }
    @Override public Map<String, String> environment() { return env; }
    @Override public void close() { singletons.clear(); publishEvent("ContextClosedEvent"); }
}

class Demo {
    public static void main(String[] args) {
        try (SimpleContext ctx = new SimpleContext()) {
            ctx.addListener(e -> System.out.println("event: " + e));
            ctx.register(StringBuilder.class, StringBuilder::new);
            ctx.refresh();
            System.out.println(ctx.containsBean("StringBuilder") + " " + ctx.environment());
        }
    }
}
```

## What changed in Spring 6 → 7

The `refresh()` steps are unchanged. Framework 7 continues the AOT direction started in 6.0: `ApplicationContextAotGenerator` can turn the result of the definition phase into generated Java so that a native image (or a JVM app with AOT cache) skips scanning and `@Configuration` parsing at runtime. `BeanRegistrar` (7.0) is the new programmatic registration API that works in both modes ([[IoC Container & Dependency Injection]]).

## Pitfalls

> [!warning] Common mistakes
> - **Calling `getBean` from a `BeanFactoryPostProcessor`.** Instantiates the bean before `BeanPostProcessor`s are registered; it will never be proxied. Only touch definitions there.
> - **Holding a reference to the `ApplicationContext` as a service locator.** Hides dependencies; use injection or `ObjectProvider`.
> - **Assuming `ContextRefreshedEvent` means the server is accepting traffic.** In Boot it fires before the web server starts; wait for `ApplicationReadyEvent` for anything that needs the port open.
> - **Forgetting `registerShutdownHook()` in a hand-built context.** Boot does it for you; a plain `AnnotationConfigApplicationContext` in a CLI tool does not, so `@PreDestroy` never runs.
> - **Multiple `@SpringBootTest` configurations.** Each distinct configuration creates and caches a separate context; with a real database, each has its own pool. Reuse configurations to keep the cache small.

## How it shows up at work

Your API services run an `AnnotationConfigServletWebServerApplicationContext`; the Kafka worker modules without `spring-boot-starter-web` run a plain `AnnotationConfigApplicationContext`, which is why request-scoped beans are unavailable there ([[Bean Scopes]]). When a pod failed its readiness probe during the Boot 3 migration because a `@PostConstruct` was slow, the time was spent inside `finishBeanFactoryInitialization`; the Actuator startup endpoint (`management.endpoint.startup`) with `BufferingApplicationStartup` breaks that phase down per bean ([[Actuator, Health & Metrics]]).

## Interview questions

1. **Difference between `BeanFactory` and `ApplicationContext`?** `ApplicationContext` is a `BeanFactory` plus eager singleton instantiation, automatic BPP/BFPP detection, events, `Environment`, `MessageSource` and resource loading.
2. **Which is lazy?** `BeanFactory` creates on `getBean`; `ApplicationContext` pre-instantiates non-lazy singletons during `refresh()`.
3. **What does `refresh()` do?** Load definitions, run BFPPs, register BPPs, set up events, `onRefresh` (Boot creates the web server), instantiate singletons, `finishRefresh` (start lifecycle beans, publish `ContextRefreshedEvent`).
4. **When does Tomcat start listening?** In `finishRefresh`, after all singletons exist.
5. **Can one context see another's beans?** A child sees its parent's; not the other way round.
6. **Which concrete class actually stores beans?** `DefaultListableBeanFactory`, wrapped by every `ApplicationContext`.
7. **What is `spring.main.lazy-initialization`?** Makes all beans lazy; faster startup, failures deferred to first use.
8. **Where do `ApplicationStartedEvent` and `ApplicationReadyEvent` come from?** From `SpringApplication`, after `refresh()` returns — they are Boot events, not Framework ones.

## Related

### Prerequisites
- [[IoC Container & Dependency Injection]]

### Builds on this
- [[Bean Lifecycle]] — what happens inside `finishBeanFactoryInitialization`
- [[Spring Events]] — the multicaster set up in step 7
- [[Profiles, Properties & @ConfigurationProperties]] — the `Environment` the context exposes
- [[SpringApplication Startup Sequence]] — Boot's wrapper around `refresh()`
- [[Testing Spring Applications]] — context caching across tests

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
- [ ] How long does `finishBeanFactoryInitialization` take in the ledger service, and which five beans dominate it?
- [ ] Do our worker modules rely on any context feature that only the servlet context provides?
