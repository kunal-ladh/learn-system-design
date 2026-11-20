---
title: Spring AOP & Proxies
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [AOP, JDK dynamic proxy, CGLIB proxy, Aspects, Pointcuts, Self-invocation]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Bean Lifecycle]]", "[[@Configuration, @Bean & CGLIB Proxies]]", "[[@Transactional Internals]]", "[[Spring Cache Abstraction]]", "[[Scheduling & @Async]]", "[[JWT Resource Server & Method Security]]", "[[Reflection & Annotations]]"]
summary: "Spring AOP is proxy-based: the container hands every other bean a wrapper (JDK dynamic proxy for interfaces, CGLIB subclass otherwise — Boot defaults to CGLIB) whose interceptor chain runs advice around public method calls; everything that annotation-driven Spring does — @Transactional, @Cacheable, @Async, @PreAuthorize, @Retryable — is this one mechanism, and its one blind spot is a call that never passes through the proxy: self-invocation, private/final methods, and calls inside @PostConstruct."
created: 2026-11-04
updated: 2026-11-04
---

# Spring AOP & Proxies

> [!abstract] In one sentence
> An aspect is a reusable "around" wrapper; Spring applies it by replacing the bean with a proxy that runs an interceptor chain before delegating to the target, which is why advice only fires on calls that enter through the proxy from *outside* the object.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `class LedgerService implements Ledger` has a `@Transactional public void post(...)`. Boot 3, no extra config. Is the injected `Ledger` a JDK proxy or a CGLIB subclass? Can you inject it as `LedgerService` (the class) rather than `Ledger`?

## Definition

Aspect-oriented programming separates a cross-cutting concern (transactions, caching, security checks, retries, metrics) from the business code it wraps. The vocabulary: a **join point** is a point in execution — in Spring AOP always a *method execution on a Spring bean*; a **pointcut** selects join points (`execution(* com.niyo.ledger..*Service.*(..))`, `@annotation(org.springframework.transaction.annotation.Transactional)`, `within`, `bean(*Repository)`, `args`); **advice** is the code run there (`@Before`, `@AfterReturning`, `@AfterThrowing`, `@After`, `@Around`); an **aspect** bundles pointcuts and advice; **weaving** is how they are attached — Spring AOP weaves at runtime by proxying, AspectJ weaves bytecode at compile or load time.

## Problem solved

Without it, every service method repeats "begin transaction, try, commit, catch, rollback" or "check cache, call, put". AOP moves that into one place and lets an annotation mark where it applies. The framework's own features are implemented exactly this way: `TransactionInterceptor`, `CacheInterceptor`, `AsyncExecutionInterceptor`, `AuthorizationManagerBeforeMethodInterceptor`, and Framework 7's retry interceptor are all `MethodInterceptor`s in a proxy's advice chain.

## How it works

```mermaid
sequenceDiagram
    participant C as Caller bean
    participant P as Proxy (CGLIB subclass)
    participant I1 as TransactionInterceptor
    participant I2 as Your @Around aspect
    participant T as Target (real LedgerService)
    C->>P: post(entry)
    P->>I1: invoke(MethodInvocation)
    I1->>I1: begin tx
    I1->>I2: proceed()
    I2->>T: proceed() -> post(entry)
    T->>T: this.audit(entry) (no proxy!)
    T-->>I2: return
    I2-->>I1: return (timing logged)
    I1->>I1: commit (or rollback)
    I1-->>P: return
    P-->>C: return
```

**Proxy creation.** `AnnotationAwareAspectJAutoProxyCreator` (a `BeanPostProcessor`, see [[Bean Lifecycle]]) checks every bean against all `Advisor`s. If any pointcut matches any method, it returns a proxy from `postProcessAfterInitialization`; the container caches and injects the proxy. Each call builds a `ReflectiveMethodInvocation` with the list of interceptors matching *that* method and walks it with `proceed()`.

**Two proxy kinds.**

| | JDK dynamic proxy | CGLIB proxy |
|---|---|---|
| Mechanism | `java.lang.reflect.Proxy` implementing the bean's interfaces | runtime subclass (`org.springframework.cglib`) overriding methods |
| Requires | at least one interface | non-`final` class; `final` methods are *not* advised |
| Inject as | interface only; injecting the class fails with `BeanNotOfRequiredTypeException` | class or interface |
| Constructor | not called on the proxy | subclass constructed via Objenesis, so no second constructor run |
| Chosen when | `proxyTargetClass=false` and interfaces exist | `proxyTargetClass=true` (Boot default: `spring.aop.proxy-target-class=true`) or no interfaces |

Framework default is interface-based; Boot's `AopAutoConfiguration` sets `proxyTargetClass=true` so that class injection works everywhere. Only `public` methods are advised through JDK proxies; CGLIB also advises `protected` and package-private methods (relevant for `@Transactional` since 6.0), never `private` or `final`.

**Ordering.** Several aspects on one method run in `@Order` order (lowest first = outermost). The transaction interceptor sits at `Ordered.LOWEST_PRECEDENCE` unless `@EnableTransactionManagement(order=...)` moves it, so a custom `@Around` aspect runs *outside* the transaction by default — your retry aspect therefore retries with a fresh transaction each attempt, which is usually what you want.

## Self-invocation

Inside the target, `this` is the raw object. `this.audit(entry)` on the diagram goes straight to the method; no interceptor sees it. So an inner `@Transactional`, `@Cacheable`, `@Async`, `@Retryable` or `@PreAuthorize` method called from a sibling method of the same class is plain Java. Fixes: move the method to another bean (correct), inject the bean into itself with `@Lazy` (works, odd), or `((LedgerService) AopContext.currentProxy()).audit(entry)` with `@EnableAspectJAutoProxy(exposeProxy = true)` (ugly, thread-local). The same applies to calls made from `@PostConstruct`, because the proxy does not exist yet at that point.

## Code

A JDK dynamic proxy with a two-interceptor chain, written without Spring; this *is* `JdkDynamicAopProxy` in miniature, and the self-invocation case is demonstrated at the end.

```java
import java.lang.reflect.*;
import java.util.*;

interface Ledger { void post(String entry); void audit(String entry); }

class LedgerService implements Ledger {
    public void post(String entry) { System.out.println("  post " + entry); audit(entry); } // this.audit: bypasses proxy
    public void audit(String entry) { System.out.println("  audit " + entry); }
}

/** Spring's MethodInterceptor, simplified: wrap the rest of the chain. */
interface Interceptor { Object invoke(Method m, Object[] args, Chain next) throws Throwable; }
interface Chain { Object proceed() throws Throwable; }

class ProxyFactory {
    @SuppressWarnings("unchecked")
    static <T> T proxy(Class<T> iface, T target, List<Interceptor> interceptors) {
        InvocationHandler h = (proxy, method, args) -> invokeChain(target, method, args, interceptors, 0);
        return (T) Proxy.newProxyInstance(iface.getClassLoader(), new Class<?>[]{iface}, h);
    }
    private static Object invokeChain(Object target, Method m, Object[] args, List<Interceptor> chain, int i) throws Throwable {
        if (i == chain.size()) return m.invoke(target, args);                 // end of chain: the real method
        return chain.get(i).invoke(m, args, () -> invokeChain(target, m, args, chain, i + 1));
    }
}

class Demo {
    public static void main(String[] args) {
        Interceptor tx = (m, a, next) -> {
            System.out.println("[tx] begin " + m.getName());
            try { Object r = next.proceed(); System.out.println("[tx] commit"); return r; }
            catch (Throwable t) { System.out.println("[tx] rollback"); throw t; }
        };
        Interceptor timing = (m, a, next) -> {
            long t0 = System.nanoTime();
            try { return next.proceed(); }
            finally { System.out.println("[timing] " + m.getName() + " " + (System.nanoTime() - t0) / 1000 + "us"); }
        };
        Ledger ledger = ProxyFactory.proxy(Ledger.class, new LedgerService(), List.of(tx, timing));
        ledger.post("debit 100");          // tx + timing wrap post; the inner audit() is NOT wrapped
        System.out.println("proxy class: " + ledger.getClass().getSimpleName() + ", is Proxy: " + Proxy.isProxyClass(ledger.getClass()));
    }
}
```

A real aspect:

```java
// snippet
@Aspect @Component @Order(10)
class TimingAspect {
    @Around("execution(public * com.niyo.ledger..*Service.*(..)) && !@annotation(NoTiming)")
    Object time(ProceedingJoinPoint pjp) throws Throwable {
        long t0 = System.nanoTime();
        try { return pjp.proceed(); }
        finally { metrics.timer("svc", "method", pjp.getSignature().getName()).record(System.nanoTime() - t0, NANOSECONDS); }
    }
}
```

`@Aspect` needs `spring-boot-starter-aop` (AspectJ weaver for pointcut parsing); `@Transactional`/`@Cacheable` alone do not — Boot's `ClassProxyingConfiguration` enables class proxies without AspectJ.

## Configuration

```yaml
spring:
  aop:
    auto: true                 # register the auto-proxy creator (default)
    proxy-target-class: true   # CGLIB even when interfaces exist (Boot default)
```

## What changed in Spring 6 → 7

Framework 6.0 widened `@Transactional` to protected/package-private methods on class-based proxies. Framework 7 adds first-party interceptors for `@Retryable` and `@ConcurrencyLimit` ([[Resilience — @Retryable & @ConcurrencyLimit]]), so one more thing rides this chain. CGLIB stays repackaged inside `spring-core`; on Java 21+ it relies on `ClassLoader.defineClass` via Spring's own lookup, which is why `--add-opens` hacks of the Java 17 era are gone. GraalVM native images require proxies to be known at build time; the AOT engine records every JDK proxy interface set and every CGLIB class during AOT processing.

## Pitfalls

> [!warning] Common mistakes
> - **Self-invocation** (above) — the single most common "my annotation does nothing" bug.
> - **`final` class or method.** CGLIB cannot subclass a `final` class (context fails); a `final` method is silently not advised. Lombok `@Value` makes classes final.
> - **Injecting the class when the proxy is a JDK proxy.** Only when someone set `proxy-target-class=false`; the error names `$Proxy42`.
> - **Field access in the proxy.** `proxy.field` reads the subclass instance's *uninitialised* field, not the target's. Never read fields on an injected bean.
> - **`@Around` that swallows the exception.** `@Transactional` outside it never sees the failure and commits; rethrow.
> - **Pointcut on a non-bean.** AOP only applies to Spring beans created by the container; `new LedgerService()` has no proxy.
> - **Expecting constructor advice or field interception.** Spring AOP is method-execution only; that is AspectJ territory.

## How it shows up at work

The `@Cacheable` in your `CorporateServiceImpl` works for callers in other beans and silently misses the cache when a sibling method inside the same class calls `getCorporateForPayouts` — your own notes flag it. The `@Secured` checks on `LoanController` are also proxy advice: they run because `DispatcherServlet` calls the controller through its proxy; a helper method on the controller that calls a `@Secured` sibling would skip the check. For the Boot 2→3 migration the relevant change was proxy visibility in 6.0 — a package-private `@Transactional` method that was silently non-transactional on Boot 2 became transactional on Boot 3, which can change rollback behaviour.

## Interview questions

1. **JDK proxy vs CGLIB?** Interface-implementing `Proxy` vs runtime subclass; JDK needs an interface, CGLIB needs a non-final class; Boot defaults to CGLIB via `proxy-target-class=true`.
2. **Why does `@Transactional` on a private method do nothing?** The proxy cannot override it; Spring never sees the call.
3. **Why does self-invocation bypass advice?** The target calls `this.method()`; `this` is the raw object, not the proxy.
4. **Where is the proxy created?** `postProcessAfterInitialization` of the auto-proxy creator, after `@PostConstruct`.
5. **Spring AOP vs AspectJ?** Runtime proxies on bean methods vs bytecode weaving of any join point including constructors, fields, private methods, `this` calls.
6. **How do multiple aspects order?** `@Order`/`Ordered` on the aspect bean; lower value is outermost; the transaction advisor defaults to lowest precedence (innermost).
7. **What happens if advice throws?** The exception propagates to the caller through outer interceptors; `@Transactional` outside sees it and may roll back.
8. **How would you prove a bean is proxied?** `AopUtils.isAopProxy(bean)`, `AopUtils.isCglibProxy`, or `bean.getClass().getName()` containing `$$SpringCGLIB$$`.

## Related

### Prerequisites
- [[Bean Lifecycle]]
- [[Reflection & Annotations]]

### Builds on this
- [[@Transactional Internals]] — `TransactionInterceptor`
- [[Spring Cache Abstraction]] — `CacheInterceptor`
- [[Scheduling & @Async]] — `AsyncExecutionInterceptor`
- [[JWT Resource Server & Method Security]] — `@PreAuthorize` interceptors
- [[Resilience — @Retryable & @ConcurrencyLimit]]
- [[@Configuration, @Bean & CGLIB Proxies]] — the other CGLIB use, for `@Bean` singletons

### Questions it answers
- [[Spring Interview Questions]]
- [[Coding Exercises — Java & Spring]] — the `@Transactional` self-invocation demo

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
- [ ] Which services have `spring-boot-starter-aop` only for one `@Aspect`, and could that aspect be a `HandlerInterceptor` or a Micrometer `@Observed` instead?
- [ ] Are there Lombok `@Value`/`final` service classes in the inventory manager that AOP silently skips?
