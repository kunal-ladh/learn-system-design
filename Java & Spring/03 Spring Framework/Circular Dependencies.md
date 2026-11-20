---
title: Circular Dependencies
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [Circular references, BeanCurrentlyInCreationException, Three-level cache]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[IoC Container & Dependency Injection]]", "[[Constructor vs Field Injection]]", "[[Bean Lifecycle]]", "[[Spring AOP & Proxies]]", "[[Spring Events]]", "[[Spring Boot 2 to 3 Migration]]"]
summary: "Two beans that need each other cannot both be fully built first; Spring can break a field/setter cycle by handing out a half-built early reference (the three-level singleton cache) but never a constructor cycle, and since Boot 2.6 it refuses all cycles unless spring.main.allow-circular-references=true — the real fix is a redesign, with @Lazy or ObjectProvider as the tactical escape."
created: 2026-11-04
updated: 2026-11-04
---

# Circular Dependencies

> [!abstract] In one sentence
> A cycle A → B → A is resolvable only when at least one edge is injected *after* construction (field or setter), because Spring can then expose a half-initialised A to B from an early-reference cache; a constructor cycle has no such gap and always fails, and Boot 2.6+ fails all cycles by default so that you fix the design instead of relying on the cache.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `OrderService` field-injects `PaymentService`, which field-injects `OrderService`. Both are `@Transactional`. On Boot 3 the context fails to start; you add `spring.main.allow-circular-references=true` and it starts. Does `PaymentService` now hold the *proxy* of `OrderService` or the raw object? Decide, then read "The proxy trap".

## Definition

A circular dependency exists when the dependency graph of singleton beans contains a cycle: A needs B to be created, and B needs A. Spring distinguishes two shapes. A **constructor cycle** (both edges are constructor parameters) cannot be satisfied by any ordering and is rejected with `BeanCurrentlyInCreationException`. A **field/setter cycle** can be satisfied by creating A, injecting a reference to the *unfinished* A into B, finishing B, then finishing A. The machinery for the second case is the three-level singleton cache in `DefaultSingletonBeanRegistry`.

## Problem solved

The cache exists so that legacy XML/setter-injected applications with tangled graphs could still start. Modern guidance treats it as a smell detector: Spring Boot 2.6 flipped the default to `allowCircularReferences = false` so that a cycle fails fast with a readable `FailureAnalyzer` report ("The dependencies of some of the beans in the application context form a cycle") instead of working by accident and breaking later when someone switches a field to a constructor parameter or adds a proxy.

## How it works

```mermaid
flowchart TD
    n1["getBean(A)"] --> n2["Instantiate A (constructor)"]
    n2 --> n3["Register A's early-reference<br/>factory in singletonFactories"]
    n3 --> n4["Populate A: needs B"]
    n4 --> n5["getBean(B) -> instantiate B"]
    n5 --> n6["Populate B: needs A"]
    n6 --> d1{"A in singletonObjects?"}
    d1 -->|"no, in creation"| n7["Call early factory:<br/>raw A or early proxy of A"]
    n7 --> n8["Store in earlySingletonObjects"]
    n8 --> n9["Finish B, inject B into A"]
    n9 --> n10["Initialise A; if a BPP wraps A now<br/>and B holds raw A -> exception"]
    n10 --> n11(["A and B in singletonObjects"])
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Circular Dependencies — How it works.excalidraw]]
> [[Circular Dependencies — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The three maps, in `DefaultSingletonBeanRegistry`:

| Level | Map | Holds | Purpose |
|---|---|---|---|
| 1 | `singletonObjects` | fully initialised beans | normal lookups |
| 2 | `earlySingletonObjects` | half-built instances already handed out | so every consumer in the cycle gets the *same* early object |
| 3 | `singletonFactories` | `ObjectFactory` per bean in creation | lets `SmartInstantiationAwareBeanPostProcessor.getEarlyBeanReference` wrap the early object in a proxy if AOP applies |

Why three and not two: level 3 defers the decision "does this bean need a proxy?" until someone actually asks for the early reference. The AOP auto-proxy creator implements `getEarlyBeanReference` and creates the proxy *early* in that case, then recognises in `postProcessAfterInitialization` that it already proxied this bean and does not wrap it twice. That is what keeps B holding the proxy, not the raw object, in the common case.

**Constructor cycle.** Step 2 cannot even run: resolving A's constructor arguments calls `getBean(B)`, whose constructor calls `getBean(A)`, and `beforeSingletonCreation` finds A already in `singletonsCurrentlyInCreation`. The exception message is "Requested bean is currently in creation: Is there an unresolvable circular reference?". No flag changes this; constructor injection turns a cycle into a startup error, which is one of the arguments in [[Constructor vs Field Injection]].

**Prototype cycle.** Prototypes are not cached, so a prototype → prototype cycle always fails too.

## The proxy trap

The failure that surprises people after enabling `allow-circular-references`: "Bean with name 'orderService' has been injected into other beans [paymentService] in its raw version as part of a circular reference, but has eventually been wrapped." It happens when a `BeanPostProcessor` that does **not** implement `getEarlyBeanReference` wraps A after B already received the raw A. B then holds an object that bypasses the advice — `@Transactional` on `OrderService` would silently not apply when called from `PaymentService`. Spring detects the mismatch and refuses to start rather than letting it be silent. The AOP creator handles this correctly; some third-party post-processors do not.

## Code

A minimal container that reproduces the two outcomes without Spring: a constructor cycle is detected by the in-creation set, a setter cycle resolves through an early-reference map.

```java
import java.util.*;
import java.util.function.*;

/** Toy singleton registry with Spring's in-creation guard and early references. */
class TinyRegistry {
    private final Map<String, Object> singletons = new HashMap<>();
    private final Map<String, Object> early = new HashMap<>();
    private final Set<String> inCreation = new HashSet<>();
    private final Map<String, Function<TinyRegistry, Object>> constructors = new HashMap<>();
    private final Map<String, BiConsumer<Object, TinyRegistry>> setters = new HashMap<>();

    void define(String name, Function<TinyRegistry, Object> ctor, BiConsumer<Object, TinyRegistry> populate) {
        constructors.put(name, ctor);
        setters.put(name, populate);
    }

    Object getBean(String name) {
        if (singletons.containsKey(name)) return singletons.get(name);
        if (early.containsKey(name)) return early.get(name);          // level 2 hit: half-built bean
        if (!inCreation.add(name))                                     // beforeSingletonCreation
            throw new IllegalStateException("Requested bean '" + name
                    + "' is currently in creation: unresolvable circular reference");
        Object bean = constructors.get(name).apply(this);             // may recurse into getBean
        early.put(name, bean);                                         // expose before populate
        setters.get(name).accept(bean, this);                          // field/setter injection
        early.remove(name);
        inCreation.remove(name);
        singletons.put(name, bean);
        return bean;
    }
}

class OrderService { PaymentService payment; }
class PaymentService { OrderService orders; }

class Demo {
    public static void main(String[] args) {
        // 1. setter cycle: resolves, both sides end up wired
        TinyRegistry ok = new TinyRegistry();
        ok.define("order", r -> new OrderService(), (b, r) -> ((OrderService) b).payment = (PaymentService) r.getBean("payment"));
        ok.define("payment", r -> new PaymentService(), (b, r) -> ((PaymentService) b).orders = (OrderService) r.getBean("order"));
        OrderService o = (OrderService) ok.getBean("order");
        System.out.println("setter cycle wired: " + (o.payment.orders == o));

        // 2. constructor cycle: each constructor needs the other bean first
        TinyRegistry bad = new TinyRegistry();
        bad.define("order", r -> { r.getBean("payment"); return new OrderService(); }, (b, r) -> { });
        bad.define("payment", r -> { r.getBean("order"); return new PaymentService(); }, (b, r) -> { });
        try { bad.getBean("order"); }
        catch (IllegalStateException e) { System.out.println(e.getMessage()); }
    }
}
```

The four Spring-level ways out, from best to worst:

```java
// snippet
// 1. Redesign: extract what both need, or replace one edge with an event
@Service class OrderService { OrderService(PaymentService p) { } }
@Service class PaymentService { PaymentService(ApplicationEventPublisher events) { } } // publishes OrderPaid

// 2. @Lazy on one constructor parameter: injects a lazy-resolution proxy, resolved on first call
@Service class PaymentService { PaymentService(@Lazy OrderService orders) { } }

// 3. ObjectProvider: look the bean up when you need it, not at construction
@Service class PaymentService {
    private final ObjectProvider<OrderService> orders;
    PaymentService(ObjectProvider<OrderService> orders) { this.orders = orders; }
    void refund() { orders.getObject().cancel(); }
}

// 4. Setter/field injection plus spring.main.allow-circular-references=true (last resort)
```

## Configuration

```yaml
spring:
  main:
    allow-circular-references: false   # Boot 2.6+ default; true restores the pre-2.6 behaviour
```

Set it only while migrating; Boot prints the cycle in the failure analysis so you know exactly which edge to cut.

## What changed in Spring 6 → 7

Nothing in the cache mechanism. The Boot 2.6 default (`allowCircularReferences = false` on `SpringApplication`) carried into Boot 3 and 4 unchanged. Framework 7's `BeanRegistrar` registers definitions programmatically but does not change how cycles are resolved; AOT processing (native images, Spring Data AOT repositories) evaluates the graph at build time and surfaces the same cycle earlier.

## Pitfalls

> [!warning] Common mistakes
> - **`@Lazy` on a `final` class or on a bean with no interface and a `final` method.** The lazy proxy is a CGLIB subclass; a `final` class cannot be proxied and `final` methods on it are called on an empty target ([[Spring AOP & Proxies]]).
> - **`@Lazy` on both sides.** Pointless and confusing; one lazy edge breaks the cycle.
> - **Switching a `@Lazy` dependency to `@Autowired` field injection to "simplify".** You have reintroduced the cycle; it works only because of the flag.
> - **Cycles through `@Configuration` classes.** A `@Bean` method parameter that needs a bean defined in a configuration that itself injects the first configuration is still a cycle; Boot's report names the configuration classes.
> - **Thinking `@DependsOn` helps.** It only orders creation; it does not remove the dependency.
> - **Cycles that only exist in tests.** A `@MockitoBean` replaces a bean definition but keeps its injection points; a cycle hidden by a mock in one test reappears in another ([[Testing Spring Applications]]).

## How it shows up at work

When you led the Boot 2→3 migration the services were also crossing the 2.6 line, which is where several contexts stopped starting with "form a cycle". Field injection with `@Inject` across `CorporateService` ↔ a notification/email service is the classic shape. The lasting fix you applied — moving the notification call behind an `ApplicationEventPublisher` so the inbound edge disappears — is the one to describe in interviews, because it also decouples the transaction boundary ([[Spring Events]]). Keep `allow-circular-references=true` out of `application.yml` in the ledger: a ledger service with a hidden raw-object edge can lose `@Transactional` on one path and that bug only appears under a failure.

## Interview questions

1. **Can Spring resolve a constructor circular dependency?** No. Resolving A's constructor arguments requires B fully constructed, which requires A; the in-creation guard throws `BeanCurrentlyInCreationException`.
2. **How does it resolve a field or setter cycle?** Through the three-level singleton cache: the instance is registered as an early reference right after instantiation, before population, so the other bean in the cycle can receive it half-built.
3. **Why three levels and not two?** The third level holds a factory so that AOP can wrap the early reference in a proxy only if something actually asks for it, ensuring the other bean holds the proxy and not the raw object.
4. **What changed in Boot 2.6?** Circular references are prohibited by default (`spring.main.allow-circular-references=false`); a cycle fails startup with a failure analysis.
5. **What is the "has eventually been wrapped" error?** A bean handed out raw as an early reference was later wrapped by a post-processor that does not participate in early referencing; the holders would bypass the proxy, so Spring refuses to start.
6. **Fixes, in order of preference?** Redesign (extract a third bean, or invert one edge with an event); `@Lazy` on one constructor parameter; `ObjectProvider`/`Provider` lookup; setter injection with the flag.
7. **Does `@Lazy` delay the whole bean?** On an injection point it injects a proxy that resolves the target on first method call; on a class or `@Bean` it delays creation of that bean until first request.
8. **Can prototype beans be in a cycle?** No; they are never cached, so the cycle cannot be broken.

## Related

### Prerequisites
- [[IoC Container & Dependency Injection]]
- [[Bean Lifecycle]] — instantiate → populate is the gap the early reference exploits

### Builds on this
- [[Constructor vs Field Injection]] — why constructor injection turns cycles into startup errors
- [[Spring AOP & Proxies]] — early proxies via `getEarlyBeanReference`
- [[Spring Events]] — the redesign that removes an edge
- [[Spring Boot 2 to 3 Migration]] — the 2.6 flag in your migration story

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
- [ ] Which of our services still carry `allow-circular-references: true`, and which cycle does each one hide?
- [ ] For the event-based fix, which listeners must be `@TransactionalEventListener` so they do not fire on a rolled-back order?
