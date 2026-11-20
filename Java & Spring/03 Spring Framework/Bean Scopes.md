---
title: Bean Scopes
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [Singleton scope, Prototype scope, Request scope, Scoped proxy]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[IoC Container & Dependency Injection]]", "[[Bean Lifecycle]]", "[[Spring AOP & Proxies]]", "[[Spring MVC Request Lifecycle]]", "[[Java Memory Model]]"]
summary: "Singleton (one instance per container, the default) covers almost everything; prototype gives a new instance per lookup but is injected only once into a singleton unless you go through ObjectProvider, @Lookup or a scoped proxy; request/session/application scopes exist only inside a web request and reach singletons through a proxy that resolves the current instance on every call."
created: 2026-11-04
updated: 2026-11-04
---

# Bean Scopes

> [!abstract] In one sentence
> A scope answers "how many instances, and who owns their lifetime": singleton means one per `ApplicationContext` and is the default, prototype means a fresh object on every `getBean` that the container then forgets, and the web scopes mean one per request or session — with the recurring trap that injecting a narrower scope into a singleton freezes a single instance unless a provider or proxy stands in between.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A singleton `ReportService` has a constructor parameter `ReportBuilder builder`, and `ReportBuilder` is `@Scope("prototype")`. How many `ReportBuilder` instances exist after 1,000 calls to `ReportService.generate()`?

## Definition

A **scope** is a strategy, keyed by name, that decides whether `getBean` returns a cached instance or creates one, and who is responsible for destroying it. Built-in scopes: `singleton`, `prototype`, and — in a web `ApplicationContext` — `request`, `session`, `application` (one per `ServletContext`) and `websocket`. Custom scopes implement `org.springframework.beans.factory.config.Scope` and are registered with `ConfigurableBeanFactory.registerScope` (`SimpleThreadScope` ships as an example; a tenant scope or a Kafka-record scope are typical custom ones).

## Problem solved

Most beans are stateless services and should be shared: one connection pool, one `KafkaTemplate`, one `RestClient`. Some objects are inherently per-use (a builder accumulating state, a parser with internal buffers) or per-request (the current user's correlation id, the authenticated principal, a per-request cache). Scopes let the container own all of these without the service layer knowing which is which — and the scoped proxy lets a singleton hold a reference to "the current one" without a `ThreadLocal` of its own.

## How it works

```mermaid
flowchart TD
    g(["getBean('x')"]) --> d1{"scope of x?"}
    d1 -->|"singleton"| s1{"in singletonObjects?"}
    s1 -->|"yes"| s2["return cached"]
    s1 -->|"no"| s3["create, run full lifecycle,<br/>cache, return"]
    d1 -->|"prototype"| p1["create, run init callbacks,<br/>return — not cached,<br/>no destroy callbacks"]
    d1 -->|"request / session"| r1["Scope.get(name, factory):<br/>look in current request or<br/>session attributes"]
    r1 --> r2{"present?"}
    r2 -->|"yes"| r3["return it"]
    r2 -->|"no"| r4["create, store as attribute,<br/>register destruction callback"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Bean Scopes — How it works.excalidraw]]
> [[Bean Scopes — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Singleton** is one instance *per container*, not per JVM or per class loader — two `ApplicationContext`s (parent/child, or two test contexts) hold two instances. Singletons are created eagerly on `refresh()` unless `@Lazy`. Because one instance serves every thread, a singleton must be stateless or guard its state ([[Java Memory Model]], [[Locks & Atomics]]).

**Prototype** creates on every `getBean` or every injection point resolution. The container runs construction, injection and init callbacks, then drops the reference: `@PreDestroy` is never called, so a prototype holding a resource must be closed by whoever asked for it.

**The prototype-in-singleton problem.** Injection happens once, when the singleton is created. The constructor parameter in the predict question is resolved exactly once; all 1,000 calls share one `ReportBuilder`. Four fixes, in order of preference:

1. **`ObjectProvider<ReportBuilder>`** (or `ObjectFactory`, or `Provider` from `jakarta.inject`): call `provider.getObject()` per use. Explicit and testable.
2. **`@Lookup`**: declare `abstract ReportBuilder builder();` (or a concrete method whose body is ignored); Spring subclasses the bean with CGLIB and overrides the method to call `getBean`. Works only on CGLIB-proxiable classes.
3. **Scoped proxy**: `@Scope(value = "prototype", proxyMode = ScopedProxyMode.TARGET_CLASS)` injects a proxy that creates a new target on *every method call* — usually too fine-grained for prototypes, exactly right for request scope.
4. `ApplicationContext.getBean(ReportBuilder.class)` — works, but it is a service locator; avoid in business code.

**Request and session scope.** `RequestContextHolder` binds the current `HttpServletRequest` to the thread in `DispatcherServlet`/`RequestContextFilter`; `RequestScope.get` stores the instance as a request attribute. Injecting a request-scoped bean into a singleton requires `proxyMode` (the `@RequestScope` shortcut sets `TARGET_CLASS` for you): the singleton holds a proxy, and each call looks up the bean for the thread's current request. Outside a request — a Kafka listener thread, an `@Async` method, a `@Scheduled` job — the lookup throws `ScopeNotActiveException` (formerly a `BeanCreationException` with "No thread-bound request found").

## Code

The two strategies side by side, without Spring. `Scope` decides caching; the caller never knows which one it hit.

```java
import java.util.*;
import java.util.function.Supplier;

interface Scope { Object get(String name, Supplier<Object> factory); }

class SingletonScope implements Scope {
    private final Map<String, Object> cache = new HashMap<>();
    public Object get(String name, Supplier<Object> factory) {
        return cache.computeIfAbsent(name, k -> factory.get());
    }
}

class PrototypeScope implements Scope {
    public Object get(String name, Supplier<Object> factory) { return factory.get(); }
}

/** Request scope: one instance per "request", stored on the request itself. */
class RequestScope implements Scope {
    static final ThreadLocal<Map<String, Object>> CURRENT_REQUEST = new ThreadLocal<>();
    public Object get(String name, Supplier<Object> factory) {
        Map<String, Object> attrs = CURRENT_REQUEST.get();
        if (attrs == null) throw new IllegalStateException("ScopeNotActive: no request bound to thread");
        return attrs.computeIfAbsent(name, k -> factory.get());
    }
}

class Demo {
    static int created = 0;
    public static void main(String[] args) {
        Supplier<Object> factory = () -> "builder#" + (++created);
        Scope singleton = new SingletonScope(), prototype = new PrototypeScope(), request = new RequestScope();

        singleton.get("b", factory); singleton.get("b", factory);        // created = 1
        prototype.get("b", factory); prototype.get("b", factory);        // created = 3

        RequestScope.CURRENT_REQUEST.set(new HashMap<>());               // a request begins
        request.get("b", factory); request.get("b", factory);            // created = 4, same object
        RequestScope.CURRENT_REQUEST.remove();                           // request ends
        try { request.get("b", factory); }
        catch (IllegalStateException e) { System.out.println(e.getMessage()); }
        System.out.println("created = " + created);                      // 4
    }
}
```

The Spring spellings:

```java
// snippet
@Component @Scope("prototype")
class ReportBuilder { private final StringBuilder sb = new StringBuilder(); }

@Service
class ReportService {
    private final ObjectProvider<ReportBuilder> builders;          // fix 1
    ReportService(ObjectProvider<ReportBuilder> builders) { this.builders = builders; }
    String generate() { return builders.getObject().toString(); }  // new builder per call
}

@Component @RequestScope                                            // = @Scope("request", proxyMode = TARGET_CLASS)
class RequestContext { String correlationId; }

@Service
class AuditService {
    private final RequestContext ctx;                              // actually a CGLIB proxy
    AuditService(RequestContext ctx) { this.ctx = ctx; }
    void log(String msg) { System.out.println(ctx.correlationId + " " + msg); } // resolved per request
}
```

## Pitfalls

> [!warning] Common mistakes
> - **Mutable fields on a singleton.** A `HashMap` cache, a `SimpleDateFormat`, a "current user" field — shared by every request thread. Use `ConcurrentHashMap`, thread-safe formatters (`DateTimeFormatter`), or a request-scoped bean.
> - **Request-scoped beans used from Kafka listeners or `@Async`.** No request is bound to that thread; the proxy throws. Pass context explicitly (method parameters, headers, MDC) — this is what your worker modules do.
> - **Prototype with `@PreDestroy`.** It is never called. Either manage the resource in the caller or do not make it a bean.
> - **`@Lookup` on a `final` class or `final` method.** CGLIB cannot override it; Spring fails at startup or silently returns the dummy body.
> - **Session scope in a stateless JWT API.** You disabled sessions (`SessionCreationPolicy.STATELESS`); a session-scoped bean would create one. Keep state in the token or in Redis.
> - **Singleton means per context, not per JVM.** In a `@SpringBootTest` suite with different configurations, each cached context has its own singletons — and its own connection pool.

## How it shows up at work

Everything in the customer, ledger and inventory services is a singleton: `@Service`, `@Repository`, `KafkaTemplate`, `RestClient`/Retrofit clients, `CacheManager`. Correlation ids travel through the MDC filter rather than a request-scoped bean, which is why the same logging works for HTTP requests and Kafka workers. If you ever introduce a request-scoped `TenantContext` for the dual-auth setup, remember that it will not be visible inside `@Async` notification sends or `@KafkaListener` methods; the S2S path and the Kafka path need the tenant passed explicitly.

## Interview questions

1. **Default scope?** Singleton — one instance per `ApplicationContext`, created eagerly on refresh unless lazy.
2. **Is a Spring singleton the same as the Singleton pattern?** No: one per container, enforced by the container, not by a private constructor; two contexts give two instances.
3. **Prototype injected into a singleton — how many instances?** One, resolved at injection. Use `ObjectProvider`, `@Lookup`, or a scoped proxy for a fresh one per use.
4. **How does a request-scoped bean get into a singleton?** Through a scoped proxy (`proxyMode = TARGET_CLASS`); each method call resolves the bean of the current request.
5. **Are singletons thread-safe?** Only if you make them so; the container guarantees nothing about concurrent access.
6. **What happens to a prototype at shutdown?** Nothing; the container does not track it.
7. **When would you write a custom scope?** Per-tenant or per-message-processing contexts; implement `Scope` and register it in a `BeanFactoryPostProcessor`.
8. **What does `@Lazy` on a singleton change?** Creation moves from `refresh()` to first use; errors surface later, startup is faster.

## Related

### Prerequisites
- [[IoC Container & Dependency Injection]]
- [[Bean Lifecycle]] — why prototypes skip destruction

### Builds on this
- [[Spring AOP & Proxies]] — scoped proxies are CGLIB proxies
- [[Spring MVC Request Lifecycle]] — where the request is bound to the thread
- [[Circular Dependencies]] — `ObjectProvider` as a cycle-breaker too
- [[Virtual Threads in Spring Boot]] — thread-bound scopes still work per virtual thread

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
- [ ] Do any singletons in the inventory manager keep per-request state in fields?
- [ ] Would a Kafka-record scope (one bean per consumed record) simplify the worker modules' context passing?
