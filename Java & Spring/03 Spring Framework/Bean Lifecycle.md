---
title: Bean Lifecycle
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [Bean initialisation order, BeanPostProcessor, "@PostConstruct"]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[IoC Container & Dependency Injection]]", "[[Bean Scopes]]", "[[ApplicationContext vs BeanFactory]]", "[[Spring AOP & Proxies]]", "[[@Configuration, @Bean & CGLIB Proxies]]", "[[Circular Dependencies]]"]
summary: "A bean goes definition → instantiation → injection → Aware callbacks → BeanPostProcessor.before → @PostConstruct → afterPropertiesSet → initMethod → BeanPostProcessor.after (where AOP proxies are created) → in use → @PreDestroy → destroy → destroyMethod; knowing the order tells you why @Transactional does not work inside @PostConstruct and why a BeanFactoryPostProcessor sees definitions but never instances."
created: 2026-11-04
updated: 2026-11-04
---

# Bean Lifecycle

> [!abstract] In one sentence
> Every singleton passes through a fixed sequence of hooks — construct, inject, Aware callbacks, post-process-before, the three init callbacks in a fixed order, post-process-after, then at shutdown the three destroy callbacks — and the single most useful fact is that proxies are attached in the *last* post-processing step, after your init code has already run.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A `@Service` has a `@PostConstruct` method that calls its own `@Transactional` method to warm a cache. Does the warm-up run inside a transaction? Decide, then check "The proxy trap" below.

## Definition

The bean lifecycle is the ordered set of callbacks the container invokes between reading a `BeanDefinition` and discarding the instance. Two families of extension points act on it: `BeanFactoryPostProcessor` (BFPP) runs **once, over definitions**, before any ordinary bean exists; `BeanPostProcessor` (BPP) runs **per bean instance**, before and after initialisation. Your own hooks — `@PostConstruct`, `InitializingBean`, `@Bean(initMethod)` and their destroy counterparts — are invoked from inside the BPP phase.

## Problem solved

Objects often need work that cannot happen in a constructor: open a connection with injected configuration, register with a scheduler, warm a cache, validate that two injected values agree. At shutdown they need the reverse: flush a Kafka producer, close a pool, deregister. The lifecycle gives these a defined slot, and gives the framework its own slots to rewrite definitions (`${placeholders}`, `@Configuration` parsing) and wrap instances (AOP, `@Async`, validation, metrics) without touching your code.

## How it works

```mermaid
flowchart TD
    n1["BeanDefinitions loaded<br/>(scan, @Bean, @Import)"] --> n2["BeanFactoryPostProcessor<br/>(edits definitions, no instances)"]
    n2 --> n3["Instantiate: constructor<br/>(constructor args injected)"]
    n3 --> n4["Populate: @Autowired fields,<br/>setters, @Value"]
    n4 --> n5["Aware callbacks:<br/>BeanNameAware, BeanFactoryAware,<br/>ApplicationContextAware"]
    n5 --> n6["BPP.postProcessBeforeInitialization"]
    n6 --> n7["1. @PostConstruct"]
    n7 --> n8["2. InitializingBean<br/>.afterPropertiesSet()"]
    n8 --> n9["3. @Bean(initMethod)"]
    n9 --> n10["BPP.postProcessAfterInitialization<br/>(AOP proxy created here)"]
    n10 --> n11(["Bean in use"])
    n11 --> n12["1. @PreDestroy"]
    n12 --> n13["2. DisposableBean.destroy()"]
    n13 --> n14["3. @Bean(destroyMethod)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Bean Lifecycle — How it works.excalidraw]]
> [[Bean Lifecycle — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Phase by phase.**

1. **Definitions.** Scanning and `@Bean` methods produce `BeanDefinition`s in a `BeanDefinitionRegistry`. Nothing is instantiated.
2. **`BeanFactoryPostProcessor`.** `ConfigurationClassPostProcessor` (parses `@Configuration`, `@Import`, `@ComponentScan`, `@Bean`), `PropertySourcesPlaceholderConfigurer` (resolves `${...}`), Boot's `ConfigurationPropertiesBeanDefinitionValidator`. A BFPP may add, remove or edit definitions; it must not call `getBean` on ordinary beans or it triggers premature instantiation (the "not eligible for getting processed by all BeanPostProcessors" warning). Because a BFPP is itself a bean and must exist before everything else, declare `@Bean` methods that return one as `static` so the enclosing `@Configuration` class need not be instantiated early.
3. **`BeanPostProcessor` registration.** All BPPs are instantiated next, ordered by `PriorityOrdered`, `Ordered`, then the rest. `AutowiredAnnotationBeanPostProcessor` (injection), `CommonAnnotationBeanPostProcessor` (`@PostConstruct`/`@PreDestroy`/`@Resource`), `AnnotationAwareAspectJAutoProxyCreator` (AOP), `AsyncAnnotationBeanPostProcessor`, `MethodValidationPostProcessor`.
4. **Instantiate.** The autowiring constructor runs; its arguments are resolved first, which is what drives dependency order. `SmartInstantiationAwareBeanPostProcessor.getEarlyBeanReference` is registered now for cycle resolution ([[Circular Dependencies]]).
5. **Populate.** Fields and setters are injected; `@Value` is resolved. This is why field-injected dependencies are `null` in the constructor.
6. **Aware interfaces.** `BeanNameAware.setBeanName`, `BeanClassLoaderAware`, `BeanFactoryAware`, then via `ApplicationContextAwareProcessor`: `EnvironmentAware`, `ApplicationEventPublisherAware`, `ApplicationContextAware`.
7. **Initialisation.** `postProcessBeforeInitialization` for each BPP (this is where `CommonAnnotationBeanPostProcessor` invokes `@PostConstruct`), then `afterPropertiesSet()` if the bean implements `InitializingBean`, then the `initMethod` named on `@Bean`. The order **`@PostConstruct` → `afterPropertiesSet` → `initMethod`** is fixed and is a standard interview question.
8. **`postProcessAfterInitialization`.** `AbstractAutoProxyCreator` decides whether any advisor applies and, if so, returns a proxy *instead of* the bean. The container caches whatever the last BPP returned. From now on every injection point receives the proxy.
9. **In use.** `SmartInitializingSingleton.afterSingletonsInstantiated()` fires once all singletons exist; then `ContextRefreshedEvent`, then Boot's `ApplicationStartedEvent` / `ApplicationReadyEvent` ([[Spring Events]]).
10. **Destruction** on `close()` (Boot registers a JVM shutdown hook): `@PreDestroy` → `DisposableBean.destroy()` → `destroyMethod`. If `destroyMethod` is left at its default `(inferred)`, Spring calls a public no-arg `close()` or `shutdown()` if one exists — which is why a `@Bean HikariDataSource` or `KafkaProducer` is closed without you writing anything. Prototype beans receive **no** destroy callbacks; the container forgets them after creation ([[Bean Scopes]]).

## The proxy trap

The proxy is created in step 8, after `@PostConstruct` in step 7. Inside `@PostConstruct`, `this` is the raw object; a call to its own `@Transactional`, `@Cacheable` or `@Async` method runs without the advice. If initialisation work needs a transaction, listen for `ApplicationReadyEvent` (by then you are called *through* the proxy from outside) or use `TransactionTemplate` explicitly ([[@Transactional Internals]]).

## Code

The whole order, reproduced without Spring on the classpath so you can run it and watch the console. The interfaces mirror Spring's names.

```java
import java.util.*;
import java.util.function.UnaryOperator;

interface InitializingBean { void afterPropertiesSet(); }
interface DisposableBean { void destroy(); }
interface BeanPostProcessor {
    default Object before(Object bean) { return bean; }
    default Object after(Object bean) { return bean; }
}

/** The container's per-bean initialisation routine, in Spring's order. */
class LifecycleRunner {
    private final List<BeanPostProcessor> bpps = new ArrayList<>();
    private final Deque<Runnable> destroyers = new ArrayDeque<>();
    void addPostProcessor(BeanPostProcessor p) { bpps.add(p); }

    <T> Object initialize(T bean, Runnable postConstruct, Runnable initMethod, Runnable preDestroy) {
        Object current = bean;
        for (BeanPostProcessor p : bpps) current = p.before(current);
        postConstruct.run();                                           // 1. @PostConstruct
        if (bean instanceof InitializingBean ib) ib.afterPropertiesSet(); // 2. afterPropertiesSet
        initMethod.run();                                              // 3. initMethod
        for (BeanPostProcessor p : bpps) current = p.after(current);   // proxy may replace bean
        destroyers.push(() -> {                                        // LIFO: last created, first destroyed
            preDestroy.run();                                          // 1. @PreDestroy
            if (bean instanceof DisposableBean db) db.destroy();       // 2. destroy()
        });
        return current;
    }
    void close() { while (!destroyers.isEmpty()) destroyers.pop().run(); }
}

class CacheWarmer implements InitializingBean, DisposableBean {
    public void afterPropertiesSet() { System.out.println("2 afterPropertiesSet"); }
    public void destroy() { System.out.println("d2 destroy"); }
    void warm() { System.out.println("warm (raw object, no proxy yet)"); }
}

class Demo {
    public static void main(String[] args) {
        LifecycleRunner c = new LifecycleRunner();
        c.addPostProcessor(new BeanPostProcessor() {
            public Object after(Object bean) {                         // like AbstractAutoProxyCreator
                System.out.println("BPP.after -> wrapping in proxy");
                return (UnaryOperator<String>) s -> "proxied " + s;
            }
        });
        CacheWarmer w = new CacheWarmer();
        Object exposed = c.initialize(w,
                () -> { System.out.println("1 @PostConstruct"); w.warm(); },
                () -> System.out.println("3 initMethod"),
                () -> System.out.println("d1 @PreDestroy"));
        System.out.println("other beans receive the proxy: " + (exposed instanceof UnaryOperator));
        c.close();
    }
}
```

The Spring equivalent of the three init hooks on one bean:

```java
// snippet
@Configuration
class WarmupConfig {
    @Bean(initMethod = "start", destroyMethod = "stop")      // 3rd init, 3rd destroy
    Poller poller() { return new Poller(); }
}

class Poller implements InitializingBean, DisposableBean {
    @PostConstruct void init() { }                           // 1st
    @Override public void afterPropertiesSet() { }           // 2nd
    void start() { }                                         // 3rd
    @PreDestroy void drain() { }                             // 1st at shutdown
    @Override public void destroy() { }                      // 2nd
    void stop() { }                                          // 3rd
}
```

## What changed in Spring 6 → 7

Nothing in the order. Framework 7 adds `BeanRegistrar` as a cleaner alternative to writing a `BeanDefinitionRegistryPostProcessor`, and the AOT engine (used for native images and for Spring Data AOT repositories) runs BFPP-equivalent processing at build time, which is one more reason to keep BFPPs free of side effects. `@PostConstruct`/`@PreDestroy` come from `jakarta.annotation` (Jakarta EE 11 in Boot 4); the `javax.annotation` variants have not been recognised since Boot 3.

## Pitfalls

> [!warning] Common mistakes
> - **Heavy I/O in `@PostConstruct`.** It runs on the main thread during `refresh()`; a slow or failing remote call delays or kills startup and shows up as a failed Kubernetes readiness probe. Prefer `ApplicationReadyEvent` or lazy initialisation.
> - **`@PostConstruct` on a `@Configuration` class that calls a `@Bean` method.** Works (CGLIB routes it to the singleton) but hides an ordering dependency; use `@DependsOn` or inject the bean instead.
> - **A `BeanPostProcessor` that depends on ordinary beans.** Those beans are then created before other BPPs exist and skip their processing — AOP silently stops working for them. Keep BPP dependencies minimal and `static`-create BFPPs.
> - **Expecting `@PreDestroy` on prototypes.** Never called; manage their resources yourself.
> - **Assuming `@PreDestroy` runs on `kill -9`.** Only on a clean `SIGTERM` with the shutdown hook; Kubernetes sends `SIGTERM` first, then `SIGKILL` after `terminationGracePeriodSeconds` ([[Graceful Shutdown & Kubernetes Probes]]).

## How it shows up at work

Your `KafkaConfig` fetches the SASL secret from AWS Secrets Manager in `@PostConstruct` and builds the JAAS string — correct placement, because `@Value` and `@Inject` fields are only set by step 5. The `@PreDestroy` that flushes the `KafkaTemplate` before shutdown is step 10 and only matters if the pod receives `SIGTERM` with enough grace period. During the Boot 2→3 migration, `javax.annotation.PostConstruct` imports that were still present simply stopped being invoked — no error, just missing initialisation — which is the kind of silent lifecycle failure to list in your migration story ([[Spring Boot 2 to 3 Migration]]).

## Interview questions

1. **Order of `@PostConstruct`, `afterPropertiesSet` and `initMethod`?** Exactly that order; destroy mirrors it: `@PreDestroy`, `destroy()`, `destroyMethod`.
2. **`BeanPostProcessor` vs `BeanFactoryPostProcessor`?** BFPP runs once over definitions before any bean exists; BPP runs around each bean instance's initialisation and may replace the instance (proxies).
3. **Where are AOP proxies created?** In `postProcessAfterInitialization` of the auto-proxy creator — after your init callbacks.
4. **Why is a field-injected dependency null in the constructor?** Injection (populate) happens after instantiation.
5. **What are the Aware interfaces for?** Giving a bean its own name, the `BeanFactory`, `Environment` or `ApplicationContext`; prefer injecting those as constructor parameters today.
6. **Why declare a BFPP `@Bean` method static?** So the configuration class is not instantiated early, before placeholders and other BPPs are ready.
7. **How does Spring know to call `close()` on a `DataSource` bean?** `destroyMethod` defaults to inferred: a public `close()` or `shutdown()` is invoked at shutdown.
8. **What is `SmartInitializingSingleton`?** A callback after *all* singletons exist — the right place for work that needs the whole graph, e.g. registering every `@KafkaListener`.

## Related

### Prerequisites
- [[IoC Container & Dependency Injection]]

### Builds on this
- [[Spring AOP & Proxies]] — the wrapper created in the after-initialisation step
- [[@Configuration, @Bean & CGLIB Proxies]] — where `initMethod` / `destroyMethod` are declared
- [[Bean Scopes]] — prototypes skip destruction
- [[Circular Dependencies]] — early references during populate
- [[ApplicationContext vs BeanFactory]] — the `refresh()` that drives all of this
- [[SpringApplication Startup Sequence]] — Boot's events around the lifecycle

### Questions it answers
- [[Spring Interview Questions]]
- [[Coding Exercises — Java & Spring]] — custom annotation + `BeanPostProcessor`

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
- [ ] Which `@PostConstruct` methods in the ledger service do network I/O, and how long do they add to startup?
- [ ] Do our pods' `terminationGracePeriodSeconds` cover the Kafka flush in `@PreDestroy`?
