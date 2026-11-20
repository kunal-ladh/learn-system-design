---
title: IoC Container & Dependency Injection
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [Inversion of Control, DI, Spring container]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Bean Lifecycle]]", "[[Bean Scopes]]", "[[ApplicationContext vs BeanFactory]]", "[[Constructor vs Field Injection]]", "[[Circular Dependencies]]", "[[Component Scanning & Stereotypes]]", "[[@Configuration, @Bean & CGLIB Proxies]]"]
summary: "The IoC container reads bean definitions (from scanning, @Bean methods or registrars), builds a dependency graph, instantiates each bean once by default and hands every bean the collaborators it declares — by constructor, setter or field — so that classes never construct their own dependencies and can be tested, replaced and proxied."
created: 2026-11-04
updated: 2026-11-04
---

# IoC Container & Dependency Injection

> [!abstract] In one sentence
> Inversion of Control means your classes declare what they need and a container decides how and when to build it; dependency injection is the mechanism (constructor, setter or field) by which the container hands those collaborators over — and everything else in Spring (proxies, transactions, security, auto-configuration) only works because the container, not your code, creates the objects.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Two beans of type `PaymentGateway` exist and a third bean has a constructor parameter `PaymentGateway razorpay`. In what order does Spring try to pick one — and at which step does the parameter *name* matter?

## Definition

A **bean** is any object whose lifecycle the Spring container manages. A **bean definition** (`BeanDefinition`) is the recipe: class, scope, constructor arguments, property values, init/destroy callbacks, whether it is lazy, which qualifiers it carries. The **container** (`BeanFactory`, in practice an `ApplicationContext`) collects definitions from component scanning, `@Bean` methods, `@Import`, XML or a programmatic `BeanRegistrar`, orders them by dependency and creates instances on `refresh()`. **Dependency injection** is how a bean's collaborators arrive: as constructor arguments (recommended), through setter methods, or written straight into fields by reflection.

The inversion is about *who calls whom*: in a plain program `PaymentService` calls `new LedgerClient()`; under IoC the container calls `new PaymentService(ledgerClient)`. Your class loses control of construction and gains the ability to be assembled differently in a test, decorated by a proxy, or swapped by configuration.

## Problem solved

Hard-wired construction couples every class to concrete implementations and to the configuration needed to build them (URLs, pool sizes, credentials). It makes testing a matter of reflection hacks, makes shared resources (connection pools, Kafka producers) easy to duplicate by accident, and leaves no single place to apply cross-cutting behaviour. A container solves all four at once: dependencies are interfaces resolved by type, configuration lives outside the class, singletons are shared by construction, and because the container hands out the reference it can hand out a proxy instead ([[Spring AOP & Proxies]]).

## How it works

Startup is two separate passes over two separate things — definitions first, instances second. Keep the two apart in your head and most "why is my bean null / wrong / created twice" questions answer themselves.

```mermaid
flowchart TD
    s1(["refresh()"]) --> n1["Scan classes, read @Bean methods<br/>→ BeanDefinition registry"]
    n1 --> n2["BeanFactoryPostProcessors run<br/>(placeholders, @Configuration parsing)"]
    n2 --> n3["Register BeanPostProcessors"]
    n3 --> n4["For each non-lazy singleton,<br/>in dependency order"]
    n4 --> n5["Resolve constructor args<br/>(create dependencies first)"]
    n5 --> n6["Instantiate"]
    n6 --> n7["Inject fields and setters"]
    n7 --> n8["Init callbacks, BPP wrapping<br/>(proxies appear here)"]
    n8 --> n9["Cache in singletonObjects"]
    n9 --> d1{"more beans?"}
    d1 -->|"yes"| n4
    d1 -->|"no"| n10["ContextRefreshedEvent, app ready"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[IoC Container & Dependency Injection — How it works.excalidraw]]
> [[IoC Container & Dependency Injection — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Resolution order for an injection point.** Spring collects all beans assignable to the required type. If exactly one, done. If several: a bean marked `@Primary` wins; otherwise a `@Qualifier` on the injection point must match a qualifier on the candidate; otherwise the *parameter or field name* is matched against bean names as a last resort (this is why renaming a constructor parameter can silently change which bean you get); otherwise `NoUniqueBeanDefinitionException`. Zero candidates throws `NoSuchBeanDefinitionException` unless the dependency is `Optional<T>`, `ObjectProvider<T>`, a `List<T>`/`Map<String, T>` (which simply come back empty) or annotated `@Autowired(required = false)` / `@Nullable`.

**Collection injection.** `List<HealthCheck>` injects every bean of that type, ordered by `@Order` / `Ordered`. `Map<String, HealthCheck>` keys them by bean name. This is the idiom for strategy registries — a `Map<String, PaymentChannel>` keyed by channel name replaces a hand-written factory.

**Lazy and provider-style access.** `ObjectProvider<T>` resolves on demand (`getIfAvailable()`, `getIfUnique()`, `orderedStream()`), which both breaks eager cycles and expresses optional dependencies without `null`. `@Lazy` on an injection point injects a proxy that resolves the real bean on first call ([[Circular Dependencies]]).

**The three injection styles.** Constructor injection is what the Spring team recommends: a single constructor needs no `@Autowired` at all (since 4.3), fields can be `final`, and a cycle fails at startup instead of lurking. Field injection (`@Autowired`/`@Inject` on a field) works by reflection, hides dependencies and cannot be `final`. Setter injection is for genuinely optional collaborators. Details and the test-time consequences are in [[Constructor vs Field Injection]].

## Code

A container in forty lines makes the mechanism concrete: definitions are classes, injection is by constructor, resolution is recursive and singletons are cached. This compiles and runs on plain Java 21.

```java
import java.lang.reflect.Constructor;
import java.util.*;

/** A toy IoC container: constructor injection, singletons, cycle detection. */
class TinyContainer {
    private final Map<Class<?>, Class<?>> bindings = new HashMap<>();   // interface -> impl
    private final Map<Class<?>, Object> singletons = new HashMap<>();
    private final Set<Class<?>> inCreation = new HashSet<>();

    <T> void bind(Class<T> type, Class<? extends T> impl) { bindings.put(type, impl); }

    @SuppressWarnings("unchecked")
    <T> T get(Class<T> type) {
        Class<?> impl = bindings.getOrDefault(type, type);
        Object cached = singletons.get(impl);
        if (cached != null) return (T) cached;
        if (!inCreation.add(impl))
            throw new IllegalStateException("circular dependency at " + impl.getSimpleName());
        try {
            Constructor<?> ctor = impl.getDeclaredConstructors()[0];      // single constructor rule
            Object[] args = Arrays.stream(ctor.getParameterTypes()).map(this::get).toArray();
            Object bean = ctor.newInstance(args);
            singletons.put(impl, bean);                                    // singleton scope
            return (T) bean;
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e);
        } finally {
            inCreation.remove(impl);
        }
    }
}

interface Ledger { void post(String entry); }
class InMemoryLedger implements Ledger {
    final List<String> entries = new ArrayList<>();
    public void post(String entry) { entries.add(entry); }
}
class PaymentService {
    private final Ledger ledger;
    PaymentService(Ledger ledger) { this.ledger = ledger; }      // injected, never constructed here
    void pay(String id) { ledger.post("PAY " + id); }
}

class Demo {
    public static void main(String[] args) {
        TinyContainer c = new TinyContainer();
        c.bind(Ledger.class, InMemoryLedger.class);
        c.get(PaymentService.class).pay("ord-1");
        System.out.println(c.get(Ledger.class) == c.get(Ledger.class));   // true: singleton
    }
}
```

The real `DefaultListableBeanFactory` does the same job with `BeanDefinition`s instead of classes, `getBean` instead of `get`, and a three-level singleton cache instead of one map — see [[Circular Dependencies]] for why three.

What the same wiring looks like in Spring:

```java
// snippet
@Service
public class PaymentService {
    private final Ledger ledger;
    private final ObjectProvider<FraudCheck> fraudCheck;        // optional, resolved lazily
    private final Map<String, PaymentChannel> channels;         // every PaymentChannel by bean name

    public PaymentService(Ledger ledger, ObjectProvider<FraudCheck> fraudCheck,
                          Map<String, PaymentChannel> channels) {
        this.ledger = ledger; this.fraudCheck = fraudCheck; this.channels = channels;
    }

    public void pay(String channel, String id) {
        fraudCheck.ifAvailable(f -> f.screen(id));
        channels.get(channel).send(id);
        ledger.post("PAY " + id);
    }
}
```

## What changed in Spring 6 → 7

- **`BeanRegistrar`** (Framework 7): a programmatic, type-safe way to register beans — `registry.registerBean(Ledger.class, spec -> spec.supplier(ctx -> new InMemoryLedger()))` — imported with `@Import(MyRegistrar.class)`. It replaces ad-hoc `BeanDefinitionRegistryPostProcessor` code and is AOT-friendly.
- **JSpecify null-safety**: injection points declared `@Nullable` are optional by contract rather than by `required = false` ([[Null Safety with JSpecify]]).
- Everything above about resolution order is unchanged since Spring 4.3; what changed in Boot 2.6 is that circular references are rejected by default.

## Pitfalls

> [!warning] Common mistakes
> - **Using the dependency in the constructor of a field-injected class.** Fields are populated *after* the constructor returns; the field is `null` there. Use constructor injection or `@PostConstruct`.
> - **Two candidates, no qualifier, and a parameter name that happens to match.** Works until someone renames the parameter. Add `@Primary` or `@Qualifier` deliberately.
> - **`new`-ing a class that has `@Autowired` fields.** The container never sees that instance; nothing is injected. If you need a fresh object per call, use `ObjectProvider` or a prototype ([[Bean Scopes]]).
> - **Injecting the `ApplicationContext` and calling `getBean` in business code.** It is a service locator in disguise: it hides dependencies and defeats the point of DI. Acceptable only in framework-style code.
> - **Expecting a `@Component` outside the main package to be found.** `@SpringBootApplication` scans downward from its own package only ([[Component Scanning & Stereotypes]]).

## How it shows up at work

Your Boot 3 services (customer service, ledger service, inventory manager) use `@Inject` on fields in many workers and services — Jakarta's `@Inject` and Spring's `@Autowired` behave identically for resolution, but the field style is why `ReflectionTestUtils.setField` appears in your unit tests. When you added a second `KafkaListenerContainerFactory` for the retry topic, the `@Primary` on the default factory and `containerFactory = "retryListenerContainerFactory"` on the listener were exactly the resolution-order rules above in action. The circular-dependency failures you resolved during the Boot 2→3 migration were the container refusing a cycle that field injection had silently tolerated before Boot 2.6 ([[Spring Boot 2 to 3 Migration]]).

## Interview questions

1. **What is the difference between IoC and DI?** IoC is the principle (the framework controls object creation and wiring); DI is the technique that implements it (dependencies are supplied from outside through constructors, setters or fields).
2. **How does Spring choose among several beans of the same type?** By type, then `@Primary`, then `@Qualifier`, then the injection point's name against bean names; otherwise `NoUniqueBeanDefinitionException`.
3. **Why does a single constructor need no `@Autowired`?** Since 4.3 Spring treats a class with exactly one constructor as the autowiring constructor; with several, one must be annotated.
4. **How do you inject all implementations of an interface?** Declare `List<T>` or `Map<String, T>`; order with `@Order`.
5. **What is `ObjectProvider` for?** Lazy, optional or multi-candidate access without `null` checks or `ApplicationContext.getBean`; also a cycle-breaker.
6. **What happens if a required dependency is missing?** `NoSuchBeanDefinitionException` wrapped in `UnsatisfiedDependencyException` at startup — fail fast, which is the point.
7. **Can Spring inject into a `static` field?** No; the injection point must belong to an instance the container created.
8. **Where does the proxy get injected instead of the raw object?** At any injection point whose target bean was wrapped by a `BeanPostProcessor` (AOP, `@Transactional`, `@Async`); callers never notice unless they cast to the concrete class.

## Related

### Prerequisites
- [[Reflection & Annotations]] — the container is reflection plus a registry

### Builds on this
- [[Bean Lifecycle]] — what happens between instantiation and "ready"
- [[Bean Scopes]] — how many instances the container keeps
- [[ApplicationContext vs BeanFactory]] — the two container interfaces
- [[Constructor vs Field Injection]] — which injection style and why
- [[Circular Dependencies]] — the cycle the container cannot resolve
- [[@Configuration, @Bean & CGLIB Proxies]] — definitions from Java config
- [[Component Scanning & Stereotypes]] — definitions from scanning
- [[How Auto-Configuration Works]] — Boot's definitions, added conditionally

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
- [ ] In the ledger service, which injection points rely on parameter-name matching rather than an explicit qualifier?
- [ ] Which of our `@Inject` field injections would fail if converted to constructors because of a hidden cycle?
