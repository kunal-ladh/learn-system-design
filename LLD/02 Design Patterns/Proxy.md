---
title: Proxy
type: pattern
category: Structural
tier: recognise
tags: [pattern, structural, recognise]
aliases: [Proxy pattern, Virtual proxy, Protection proxy, Caching proxy, Remote proxy]
summary: "Proxy stands in for an object with the same interface and controls access to it — lazily creating it (virtual), checking permissions (protection), caching results (caching), or talking to a remote one (remote) — without the caller knowing; it is structurally a Decorator, the difference being that a proxy controls access the caller did not ask for, and it is the mechanism behind Spring AOP, JPA lazy loading, RMI and every mock."
related: ["[[Design Patterns Overview]]", "[[Decorator]]", "[[Adapter]]", "[[Singleton]]", "[[Design an LRU Cache]]", "[[Design a Key-Value Store]]", "[[Design Stack Overflow]]"]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Proxy

> [!abstract] In one sentence
> Put an object with the same interface in front of the real one and let it decide when and whether the real one is called — create it on first use, refuse callers without permission, answer from a cache, or forward over the network — so the caller's code stays identical and the policy lives in the proxy; say "proxy" when the wrapper is about *access*, "decorator" when it is about *added behaviour*.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `@Transactional` on a Spring bean, a JPA `@ManyToOne(fetch = LAZY)` field, and a `Mockito.mock(Repo.class)` — all three are proxies. Which kind is each (virtual, protection, remote, caching, or "interception"), and what is the one thing all three need from the real class to work?

## Intent

Provide a surrogate or placeholder for another object to control access to it.

## Problem it solves (the smell)

Callers sprinkled with `if (report == null) report = load()` (laziness), `if (!user.isAdmin()) throw` (protection) or `if (cache.contains(k)) return cache.get(k)` (caching) around calls to an object; or remote calls built by hand at every call site. The proxy centralises the access policy behind the same interface, so callers do not change.

## Structure

```mermaid
classDiagram
    class Report {
        <<interface>>
        +render() String
    }
    class HeavyReport {
        +render() String
    }
    class LazyReport {
        -real: HeavyReport
        +render() String
    }
    class GuardedReport {
        -delegate: Report
        -role: Supplier~String~
        +render() String
    }
    class CachedReport {
        -delegate: Report
        -cached: String
        +render() String
    }
    Report <|.. HeavyReport
    Report <|.. LazyReport
    Report <|.. GuardedReport
    Report <|.. CachedReport
    LazyReport --> HeavyReport : creates on first use
    GuardedReport --> Report
    CachedReport --> Report
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Proxy — Structure.excalidraw]]
> [[Proxy — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Subject** (the interface), **RealSubject**, **Proxy** (same interface, holds or creates the real subject, applies the access policy).

## Java implementation

```java
import java.util.*;
import java.util.function.*;

interface Report { String render(); }

final class HeavyReport implements Report {
    static int built = 0;
    HeavyReport() { built++; }                                        // expensive: imagine a 20-second query
    public String render() { return "report#" + built; }
}

final class LazyReport implements Report {                            // virtual proxy: build on first use, once
    private volatile HeavyReport real;
    public String render() {
        HeavyReport r = real;
        if (r == null) { synchronized (this) { r = real; if (r == null) real = r = new HeavyReport(); } }
        return r.render();
    }
}

final class GuardedReport implements Report {                         // protection proxy: policy before delegation
    private final Report delegate; private final Supplier<String> currentRole;
    GuardedReport(Report delegate, Supplier<String> currentRole) { this.delegate = delegate; this.currentRole = currentRole; }
    public String render() {
        if (!"ADMIN".equals(currentRole.get())) throw new SecurityException("admin only");
        return delegate.render();
    }
}

final class CachedReport implements Report {                          // caching proxy: same interface, answers from memory
    private final Report delegate; private String cached;
    CachedReport(Report delegate) { this.delegate = delegate; }
    public synchronized String render() { if (cached == null) cached = delegate.render(); return cached; }
}

class Demo {
    static void run() {
        String[] role = {"USER"};
        Report report = new GuardedReport(new CachedReport(new LazyReport()), () -> role[0]);   // policies stacked, caller unchanged
        try { report.render(); } catch (SecurityException e) { System.out.println(e.getMessage() + ", built=" + HeavyReport.built); }   // admin only, built=0
        role[0] = "ADMIN";
        System.out.println(report.render() + " " + report.render() + " built=" + HeavyReport.built);   // report#1 report#1 built=1
    }
}
```

The dynamic form — one proxy class for every interface, which is how frameworks do it:

```java
import java.lang.reflect.*;
import java.util.*;

interface AccountRepo { Optional<String> find(String id); void delete(String id); }

final class Audited {
    @SuppressWarnings("unchecked")
    static <T> T audit(T target, Class<T> iface, List<String> log) {             // interception proxy: records every call
        return (T) Proxy.newProxyInstance(iface.getClassLoader(), new Class<?>[]{iface}, (proxy, method, args) -> {
            log.add(method.getName() + Arrays.toString(args));
            return method.invoke(target, args);
        });
    }
    static void demo() {
        List<String> log = new ArrayList<>();
        AccountRepo real = new AccountRepo() {
            public Optional<String> find(String id) { return Optional.of("acct-" + id); }
            public void delete(String id) {}
        };
        AccountRepo repo = audit(real, AccountRepo.class, log);
        repo.find("7"); repo.delete("7");
        System.out.println(log);                                                   // [find[7], delete[7]]
    }
}
```

## A real example from fintech/backend

A `LedgerClient` proxy that checks the caller's scope before forwarding (protection), a `CustomerProfile` loaded lazily from a slow partner only when a field is read (virtual), a `RateCardProxy` serving cached rates with a TTL (caching), and every Feign/HTTP-interface client (remote: the interface is yours, the proxy does the HTTP). Spring's `@PreAuthorize` is a protection proxy on your bean; `@Cacheable` a caching proxy; `@Transactional` an interception proxy that opens and commits around the call.

> [!example] Where Spring and the JDK use it
> `java.lang.reflect.Proxy` and CGLIB subclass proxies are what Spring AOP builds; JPA/Hibernate lazy associations are virtual proxies (`HibernateProxy`); RMI stubs are remote proxies; `Collections.unmodifiableList` is a protection proxy over mutation; Mockito mocks are proxies that record and stub.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Access policy in one place; caller code unchanged | Indirection that is invisible: `instanceof`/`getClass()` and `equals` on proxies surprise |
| Laziness and caching without touching the real class | Lifecycle questions: when is the real object created, invalidated, closed? |
| One dynamic proxy handles every interface | Self-invocation bypasses the proxy (the Spring trap); final classes and methods cannot be proxied by subclassing |

## Related patterns and how to tell them apart

- [[Decorator]] — same structure; added behaviour the caller wants versus access control the caller does not see. In an interview, the sentence you say is the difference.
- [[Adapter]] — changes the interface; Proxy keeps it.
- [[Singleton]] — a virtual proxy to a Singleton defers its creation.
- [[Facade]] — simplifies many classes; Proxy fronts one.

## LLD problems that use it

**In the design:** [[Design an LRU Cache]] (`getOrLoad` is a caching proxy over the loader; the per-key future is what makes it a proxy and not a race).

**As a follow-up:** [[Design a Key-Value Store]] (a client library is a remote proxy for the store) and [[Design an In-Memory File System]] (permission checks in front of nodes — a protection proxy). Mostly it is the answer to "how would you add access logging or caching without touching the class?".

## Interview script

"The report is expensive and admin-only, so the caller gets a `Report` that is actually a guard in front of a cache in front of a lazy loader; the caller's code is `report.render()` either way. Structurally these are decorators; I call them proxies because they control *whether and when* the real render runs. Spring builds the same thing with dynamic proxies — which is why `@Transactional` on a self-invoked method does nothing."

## Spot the misuse

```java
// snippet — a "proxy" that changes the interface and a lazy proxy that is not thread-safe
class ReportProxy { String renderAsHtml() { return "<p>" + real.render() + "</p>"; } }     // different interface: callers must change -> this is an Adapter at best
class LazyReport implements Report { HeavyReport real; public String render() { if (real == null) real = new HeavyReport(); return real.render(); } }   // two threads build two reports
```

> [!example]- The fix
> Keep the subject's interface exactly; guard lazy creation with a lock or the holder idiom ([[Double-Checked Locking & Safe Publication]]).

## Related

### Prerequisites
- [[Decorator]] — the twin

### Builds on this
- [[Adapter]], [[Facade]], [[Singleton]] — the neighbours above
- [[Double-Checked Locking & Safe Publication]] — the lazy proxy's correctness

### Problems that use it
- [[Design an LRU Cache]] · [[Design a Key-Value Store]] · [[Design Stack Overflow]]

## Personal understanding

> [!question] Explain it without the note
> Name the four proxy kinds with a Spring example each, and explain the self-invocation trap in one sentence.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can tell Proxy from Decorator in one sentence
- [ ] I can name when NOT to use it (a value object; a class that is cheap and public)
- [ ] I can write a dynamic proxy with `java.lang.reflect.Proxy` from memory

## Open questions
- [ ] Why does `equals` between a proxy and its target usually return false, and what does Spring do about `hashCode`/`equals` on AOP proxies?
