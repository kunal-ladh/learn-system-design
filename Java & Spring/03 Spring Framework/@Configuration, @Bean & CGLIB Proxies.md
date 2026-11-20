---
title: "@Configuration, @Bean & CGLIB Proxies"
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [Java config, Full vs lite configuration, proxyBeanMethods]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[IoC Container & Dependency Injection]]", "[[Bean Lifecycle]]", "[[Component Scanning & Stereotypes]]", "[[Spring AOP & Proxies]]", "[[How Auto-Configuration Works]]", "[[Conditional Annotations]]"]
summary: "A @Configuration class is subclassed by CGLIB so that calling one @Bean method from another returns the container's singleton instead of a new object (full mode); proxyBeanMethods = false or @Bean on a plain @Component gives lite mode, where such calls are ordinary Java calls — faster to start, but every inter-bean call must go through method parameters."
created: 2026-11-04
updated: 2026-11-04
---

# @Configuration, @Bean & CGLIB Proxies

> [!abstract] In one sentence
> `@Bean` turns a method's return value into a bean, and `@Configuration` wraps the class in a CGLIB subclass whose overridden `@Bean` methods consult the container before running your body — which is the only reason `dataSource()` called twice from two other `@Bean` methods yields one pool — while `proxyBeanMethods = false` drops the subclass and makes you pass dependencies as parameters.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> In a `@Component` (not `@Configuration`) class, `@Bean A a()` and `@Bean B b() { return new B(a()); }` and `@Bean C c() { return new C(a()); }`. How many `A` instances exist — one, two or three?

## Definition

`@Bean` on a method inside a Spring-managed class registers the method as a factory: name = method name (or `@Bean("x")`), type = return type, scope singleton unless `@Scope`, with optional `initMethod`/`destroyMethod`, `@Lazy`, `@Primary`, `@Qualifier`, `@Profile`, `@Conditional*`. `@Configuration` marks a class whose purpose is to hold such methods and, by default (`proxyBeanMethods = true`), makes Spring enhance it with a CGLIB subclass — **full mode**. `@Bean` methods in a `@Component`, or in `@Configuration(proxyBeanMethods = false)`, are in **lite mode**: the methods are plain factories, nothing intercepts calls between them.

## Problem solved

Many beans you need are classes you cannot annotate: `HikariDataSource`, `KafkaTemplate`, `RestClient`, a third-party SDK client. `@Bean` registers them with normal Java code. The CGLIB enhancement solves the natural way people write such code — calling one factory method from another to express a dependency — by making those calls container lookups instead of constructor calls, so singleton semantics survive naive code. Lite mode exists because that enhancement costs startup time and memory across hundreds of auto-configuration classes.

## How it works

```mermaid
sequenceDiagram
    participant X as other @Bean method
    participant P as CGLIB subclass of AppConfig
    participant F as BeanFactory
    participant M as AppConfig.dataSource() body
    X->>P: dataSource()
    P->>F: is 'dataSource' currently being created by the container?
    alt yes (first creation)
        F-->>P: proceed
        P->>M: super.dataSource()
        M-->>P: new HikariDataSource
        P-->>X: instance (cached by container)
    else no (later call)
        F-->>P: getBean("dataSource")
        P-->>X: the cached singleton
    end
```

**The subclass.** `ConfigurationClassPostProcessor` (a `BeanFactoryPostProcessor`) rewrites the bean definition of every full-mode class to a generated subclass `AppConfig$$SpringCGLIB$$0`. Each `@Bean` method is overridden with an interceptor (`BeanMethodInterceptor`): if the container is currently invoking *this* method to create the bean, call `super`; otherwise return `beanFactory.getBean(name)`. A second interceptor handles `BeanFactoryAware` so the subclass can reach the factory.

**Consequences of the subclass.** The class cannot be `final`; `@Bean` methods cannot be `private` or `final` (CGLIB cannot override them — Spring fails fast with a clear message). The class needs a constructor CGLIB can call (Objenesis is used, so a no-arg constructor is not strictly required). Static `@Bean` methods are *not* intercepted — which is the point for `BeanFactoryPostProcessor` beans: `static @Bean PropertySourcesPlaceholderConfigurer` can be created before the configuration class itself is instantiated ([[Bean Lifecycle]]).

**Lite mode.** Without the subclass, `b()` calling `a()` is a Java call: a new `A` every time, unknown to the container, not proxied, not post-processed. The predict question's answer is three `A`s — one registered bean plus two orphans. The only safe way to express dependencies in lite mode is to declare them as **method parameters**: `@Bean B b(A a)`. Spring Boot's auto-configurations are all `@Configuration(proxyBeanMethods = false)` for startup speed, and the Spring team recommends the same for your own configuration classes once you adopt the parameter style.

**Other things a configuration class carries.** `@Import(Other.class)` pulls in another configuration (or an `ImportSelector`, `ImportBeanDefinitionRegistrar`, or in Framework 7 a `BeanRegistrar`); `@ImportResource` for XML; `@ComponentScan`; `@PropertySource`; `@EnableXxx` annotations are `@Import`s in disguise (`@EnableScheduling` imports `SchedulingConfiguration`). `@DependsOn("flyway")` forces ordering where no injection expresses it. `@Conditional*` on a `@Bean` is evaluated when the definition is registered ([[Conditional Annotations]]).

## Code

The CGLIB trick in pure Java: a subclass overrides the factory method and memoises through a registry. This is literally what the generated class does, minus the "currently creating" check.

```java
import java.util.*;
import java.util.function.Supplier;

class DataSource { static int created = 0; DataSource() { created++; } }
class Repo { final DataSource ds; Repo(DataSource ds) { this.ds = ds; } }
class Audit { final DataSource ds; Audit(DataSource ds) { this.ds = ds; } }

/** Written the "naive" way: inter-bean calls. */
class AppConfig {
    DataSource dataSource() { return new DataSource(); }
    Repo repo() { return new Repo(dataSource()); }
    Audit audit() { return new Audit(dataSource()); }
}

/** What CGLIB generates for @Configuration (full mode): overrides route through a registry. */
class AppConfig$$Enhanced extends AppConfig {
    private final Map<String, Object> singletons = new HashMap<>();
    @SuppressWarnings("unchecked")
    private <T> T lookup(String name, Supplier<T> superCall) {
        return (T) singletons.computeIfAbsent(name, k -> superCall.get());
    }
    @Override DataSource dataSource() { return lookup("dataSource", super::dataSource); }
    @Override Repo repo()             { return lookup("repo", super::repo); }
    @Override Audit audit()           { return lookup("audit", super::audit); }
}

class Demo {
    public static void main(String[] args) {
        AppConfig lite = new AppConfig();                 // proxyBeanMethods = false
        lite.repo(); lite.audit();
        System.out.println("lite mode: " + DataSource.created + " DataSources");   // 2

        DataSource.created = 0;
        AppConfig full = new AppConfig$$Enhanced();       // proxyBeanMethods = true
        System.out.println("same instance: " + (full.repo().ds == full.audit().ds));
        System.out.println("full mode: " + DataSource.created + " DataSources");   // 1
    }
}
```

The parameter style that works identically in both modes:

```java
// snippet
@Configuration(proxyBeanMethods = false)
public class AppConfig {
    @Bean(destroyMethod = "close")
    HikariDataSource dataSource(DataSourceProperties props) {
        return props.initializeDataSourceBuilder().type(HikariDataSource.class).build();
    }
    @Bean Repo repo(DataSource ds) { return new Repo(ds); }      // dependency as parameter
    @Bean Audit audit(DataSource ds) { return new Audit(ds); }   // same singleton, no CGLIB needed

    @Bean static PropertySourcesPlaceholderConfigurer placeholders() {  // static: BFPP, created early
        return new PropertySourcesPlaceholderConfigurer();
    }
}
```

## What changed in Spring 6 → 7

Framework 7 adds `BeanRegistrar` — a functional, AOT-friendly way to register beans in bulk (`registry.registerBean("repo", Repo.class, spec -> spec.supplier(ctx -> new Repo(ctx.bean(DataSource.class))))`), imported with `@Import`. It does not replace `@Bean` for ordinary cases, but it is the recommended replacement for `ImportBeanDefinitionRegistrar` and for conditional, loop-driven registration (one bean per configured Kafka topic, for instance). Spring's own CGLIB (`spring-core`'s repackaged fork) continues to be maintained; the Boot 4 baseline is Java 17, so there is no change in what can be subclassed.

## Pitfalls

> [!warning] Common mistakes
> - **`@Bean` methods in a `@Component` calling each other.** Lite mode: extra, unmanaged instances. Use parameters.
> - **Marking a `@Configuration` class or its `@Bean` methods `final`/`private`.** Startup error (`BeanDefinitionParsingException`: "@Bean method must not be private or final").
> - **Injecting `@Autowired` fields into a configuration class and reading them in a `@Bean` method called during BFPP time.** Fields are not yet set. Prefer method parameters.
> - **Returning a narrower declared type than you inject by.** The container determines the bean's type from the *method return type* until the bean is created; declare the most specific useful type (`HikariDataSource`, not `Object`) so `@ConditionalOnBean` and type matching work before instantiation.
> - **`@Bean` with the same name twice.** Bean definition overriding is disabled by default in Boot (since 2.1); you get `BeanDefinitionOverrideException`. Do not enable `spring.main.allow-bean-definition-overriding` to "fix" it; rename.
> - **Expecting `@Transactional` on a `@Bean` method.** The annotation applies to the returned bean's class/methods, not to the factory method.

## How it shows up at work

`KafkaConfig` in the SME service is a full-mode `@Configuration` whose `kafkaListenerContainerFactory()` and `retryListenerContainerFactory()` both call `consumerFactory()`; the CGLIB interceptor is why both factories share one `ConsumerFactory`. If someone sets `proxyBeanMethods = false` for startup speed without converting those calls to parameters, two consumer factories appear and the second one is not the bean other configuration sees — the kind of bean-configuration bug you tracked down during the Boot 2→3 move. `DatabaseConfiguration extends AbstractMongoClientConfiguration` overriding `mongoClient()` works because the parent class's `@Bean` methods are inherited and enhanced like your own.

## Interview questions

1. **What does `@Configuration` do that `@Component` does not?** CGLIB-enhances the class so `@Bean` method calls return container singletons (full mode).
2. **What is `proxyBeanMethods = false` for?** Lite mode: no subclass, faster startup; inter-bean dependencies must be method parameters. Boot's auto-configurations use it.
3. **Why can't a `@Bean` method be private or final?** CGLIB must override it to intercept the call.
4. **Why make a `BeanFactoryPostProcessor` `@Bean` static?** So it can be created before the configuration class instance, avoiding early instantiation warnings.
5. **How is a `@Bean`'s name determined?** The method name unless `@Bean("name")` or `name = {...}` aliases are given.
6. **How does Spring infer `destroyMethod`?** If unset, a public `close()` or `shutdown()` is called at shutdown.
7. **What is `@Import` for?** Pulling in other configuration classes, `ImportSelector`s, registrars or (7.0) `BeanRegistrar`s; every `@EnableXxx` is an `@Import`.
8. **Does `@Transactional` work on a `@Bean` method?** No; it applies to the returned object's class.

## Related

### Prerequisites
- [[IoC Container & Dependency Injection]]
- [[Component Scanning & Stereotypes]]

### Builds on this
- [[Bean Lifecycle]] — `initMethod` / `destroyMethod`, BFPP timing
- [[Spring AOP & Proxies]] — the other use of CGLIB in Spring
- [[How Auto-Configuration Works]] — hundreds of lite-mode configuration classes
- [[Conditional Annotations]] — `@ConditionalOnMissingBean` on `@Bean`

### Questions it answers
- [[Spring Interview Questions]]
- [[Coding Exercises — Java & Spring]] — a custom auto-configuration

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
- [ ] Which of our `@Configuration` classes still call `@Bean` methods directly, and could all of them switch to `proxyBeanMethods = false` with parameters?
- [ ] How much startup time would lite mode save across the ledger service's configuration classes? Measure with the startup Actuator endpoint.
