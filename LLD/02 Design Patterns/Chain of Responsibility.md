---
title: Chain of Responsibility
type: pattern
category: Behavioral
tier: core
tags: [pattern, behavioral, core]
aliases: [Chain of Responsibility pattern, CoR, Handler chain, Middleware chain]
summary: "Chain of Responsibility passes a request along a sequence of handlers where each decides to handle it, pass it on, or both — log levels, ATM denominations, request filters, approval ladders — so handlers stay independent, the order is configuration, and adding a step is a new handler; the two shapes are 'first handler that can, handles' and 'every handler touches and passes on' (a pipeline), and the modern Java form is a list of handlers walked with an index rather than linked next-pointers."
related: ["[[Design Patterns Overview]]", "[[Decorator]]", "[[Strategy]]", "[[Command]]", "[[Design a Logging Framework]]", "[[Design an ATM]]", "[[Design a Rate Limiter]]", "[[Design a Notification System]]"]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Chain of Responsibility

> [!abstract] In one sentence
> Line up handlers that share one interface, hand the request to the first, and let each one decide whether to deal with it, pass it along, or do its part and pass it along — so the sender knows none of the handlers, the order is data, and the two classic shapes are "stop at the first taker" (denominations, support escalation) and "everyone touches it" (filters, log appenders, middleware).

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> An ATM dispenses ₹3,700 from notes of 2000, 500, 100. Write the chain in your head: which handler gets the request first, what does each pass on, and what happens if the 100-note handler is asked for 70? Decide whether that last case is a handler's problem or the chain's.

## Intent

Avoid coupling the sender of a request to its receiver by giving more than one object a chance to handle the request; chain the receivers and pass the request along until one handles it (or all have).

## Problem it solves (the smell)

A method that knows every possible handler and the order to try them: `if (amount >= 2000) {...} if (amount >= 500) {...}`, `if (level >= WARN) fileAppender.write(...); if (level >= ERROR) alert(...)`, `if (isAuthenticated) if (isAuthorised) if (withinRateLimit) ...`. Each new case edits the method; the cases cannot be reordered or reused; testing one case means setting up all. The chain turns the method into a list.

## Structure

```mermaid
classDiagram
    class Handler {
        <<interface>>
        +handle(request, chain) Response
    }
    class Chain {
        -handlers: List~Handler~
        -index: int
        +proceed(request) Response
    }
    class AuthHandler
    class RateLimitHandler
    class LoggingHandler
    class Endpoint
    Handler <|.. AuthHandler
    Handler <|.. RateLimitHandler
    Handler <|.. LoggingHandler
    Handler <|.. Endpoint
    Chain o-- Handler : ordered list
    AuthHandler ..> Chain : proceed or stop
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Chain of Responsibility — Structure.excalidraw]]
> [[Chain of Responsibility — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Handler** (interface: handle, with a way to pass on), **ConcreteHandler**, **Chain/Client** (builds the sequence and starts it). The classic form stores `next` in each handler; the list-with-index form keeps handlers free of linkage and makes the order explicit in one place.

## Java implementation

Shape 1 — every handler touches the request and decides whether to continue (the servlet-filter shape), with the list form:

```java
import java.util.*;

record Request(String user, String path, boolean authenticated) {}
record Response(int status, String body) {}

interface Handler {
    Response handle(Request req, Chain chain);          // call chain.proceed(req) to continue, or return to stop
}

final class Chain {
    private final List<Handler> handlers;
    private final int index;
    Chain(List<Handler> handlers) { this(handlers, 0); }
    private Chain(List<Handler> handlers, int index) { this.handlers = handlers; this.index = index; }

    Response proceed(Request req) {
        if (index >= handlers.size()) return new Response(404, "no handler");
        return handlers.get(index).handle(req, new Chain(handlers, index + 1));   // immutable cursor: safe to reuse the chain concurrently
    }
}

final class AuthHandler implements Handler {
    public Response handle(Request req, Chain chain) {
        return req.authenticated() ? chain.proceed(req) : new Response(401, "login required");   // stops the chain
    }
}

final class RateLimitHandler implements Handler {
    private final Map<String, Integer> counts = new HashMap<>();
    private final int limit;
    RateLimitHandler(int limit) { this.limit = limit; }
    public Response handle(Request req, Chain chain) {
        int n = counts.merge(req.user(), 1, Integer::sum);
        return n > limit ? new Response(429, "slow down") : chain.proceed(req);
    }
}

final class LoggingHandler implements Handler {
    final List<String> log = new ArrayList<>();
    public Response handle(Request req, Chain chain) {
        Response r = chain.proceed(req);                 // touches on the way back too: wraps the rest, like a filter
        log.add(req.path() + " -> " + r.status());
        return r;
    }
}

final class Endpoint implements Handler {
    public Response handle(Request req, Chain chain) { return new Response(200, "hello " + req.user()); }
}

class Demo {
    static void run() {
        LoggingHandler logging = new LoggingHandler();
        Chain chain = new Chain(List.of(logging, new AuthHandler(), new RateLimitHandler(2), new Endpoint()));
        System.out.println(chain.proceed(new Request("k", "/a", false)));   // Response[status=401, body=login required]
        System.out.println(chain.proceed(new Request("k", "/a", true)));    // 200
        chain.proceed(new Request("k", "/a", true));
        System.out.println(chain.proceed(new Request("k", "/a", true)));    // Response[status=429, body=slow down]
        System.out.println(logging.log);                                    // [/a -> 401, /a -> 200, /a -> 200, /a -> 429]
    }
}
```

Shape 2 — stop at the first handler that can, each consuming part of the request (the ATM denominations):

```java
import java.util.*;

record Dispensed(Map<Integer, Integer> notes) {}

final class DenominationDispenser {
    private final int[] denominations;                                      // descending: 2000, 500, 100
    private final Map<Integer, Integer> available;

    DenominationDispenser(Map<Integer, Integer> available) {
        this.available = new TreeMap<>(Comparator.reverseOrder()); this.available.putAll(available);
        this.denominations = this.available.keySet().stream().mapToInt(Integer::intValue).toArray();
    }

    Optional<Dispensed> dispense(int amount) {                               // each denomination handles what it can, passes the rest
        Map<Integer, Integer> plan = new LinkedHashMap<>();
        int remaining = amount;
        for (int d : denominations) {
            int use = Math.min(remaining / d, available.getOrDefault(d, 0));
            if (use > 0) { plan.put(d, use); remaining -= use * d; }
        }
        if (remaining != 0) return Optional.empty();                          // nobody could handle the tail: the chain fails as a whole
        plan.forEach((d, n) -> available.merge(d, -n, Integer::sum));         // commit only when the whole request is handled
        return Optional.of(new Dispensed(plan));
    }
}

class AtmDemo {
    static void run() {
        DenominationDispenser atm = new DenominationDispenser(Map.of(2000, 10, 500, 10, 100, 10));
        System.out.println(atm.dispense(3700).map(Dispensed::notes).orElse(Map.of()));   // {2000=1, 500=3, 100=2}
        System.out.println(atm.dispense(70).isPresent());                              // false
    }
}
```

The denomination loop *is* the chain with the handlers inlined; in an interview, say "each denomination is a handler that takes what it can and passes the remainder down; I validate the whole plan before committing so a partial dispense cannot happen", and only split into handler classes if the interviewer asks for pluggable denominations.

## A real example from fintech/backend

Transaction screening: a payment passes through `VelocityCheck`, `SanctionsCheck`, `DeviceRiskCheck`, `AmountLimitCheck` — each can decline (stop) or annotate the risk score and continue; the order is configuration per product. Webhook ingestion: signature verification → idempotency check → schema validation → handler. Approval ladders: a credit-limit raise is handled by the first approver whose authority covers the amount (team lead → manager → risk committee).

> [!example] Where Spring and the JDK use it
> The servlet `FilterChain` and Spring Security's `SecurityFilterChain` (shape 1: every filter may stop or continue); Spring MVC `HandlerInterceptor`s; `HttpMessageConverter` selection ("first converter that can write this type"); Logback/Log4j appenders and `Filter` chains; `ClassLoader` parent delegation (ask the parent first, handle yourself if it cannot); exception handling itself walks the call stack as a chain of `catch` handlers.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Sender decoupled from handlers; order is data | A request can fall off the end unhandled — design the default explicitly |
| Each handler small and independently testable | Debugging means walking the chain; tracing which handler stopped it |
| Handlers added, removed, reordered without edits | Deep chains cost a call per handler on every request (fine for dozens, not thousands) |
| Both "first taker" and "pipeline" shapes with one structure | Handlers that depend on each other's side effects reintroduce hidden coupling |

## Related patterns and how to tell them apart

- [[Decorator]] — also wraps and delegates, but a decorator *always* delegates and adds behaviour; a chain handler may *stop*. Logging handlers are the overlap.
- [[Strategy]] — picks one algorithm up front; a chain lets the request find its handler at runtime.
- [[Command]] — the request object travelling the chain is often a command.
- [[Observer]] — delivers to all listeners regardless; a chain is ordered and may stop.
- [[Composite]] — a tree of handlers is a chain with branching.

## LLD problems that use it

**In the design:** [[Design a Logging Framework]] (the broadcast variant — a chain of handlers, each with its own threshold and appender) and [[Design an ATM]] (denominations: each takes what it can and passes the remainder; the plan is validated before any drawer opens).

**Considered and left out:** [[Design a Notification System]] — the dedupe → preference → rate-limit gates stay as three calls in the service until the sequence has to vary per channel. That sentence is the judgement interviewers listen for.

## Interview script

"Requests go through authentication, rate limiting and logging before the endpoint; each of those can grow or be reordered, so they are handlers in a chain — each gets the request and the rest of the chain, and either stops with a response or proceeds. Order lives in one list; a new check is a new class. For the ATM the chain is the denominations in descending order, each taking what it can; I compute the whole plan first and commit only if the remainder is zero, so we never dispense part of a withdrawal." If asked "why not Decorator?": "a decorator always calls through; my auth handler must be able to stop."

## Spot the misuse

```java
// snippet — three problems
class Approver {
    Approver next;
    void approve(Request r) {
        if (r.amount < 10_000) { System.out.println("approved by lead"); }
        else next.approve(r);                                     // 1: NPE at the end of the chain; no default
    }
}
class Manager extends Approver {
    @Override void approve(Request r) {
        if (r.amount < 100_000) { System.out.println("approved by manager"); return; }
        if (r.isUrgent()) { super.approve(r); return; }           // 2: inheritance between handlers: the chain order is baked into the class hierarchy
        next.approve(r);
    }
}
// 3: the client builds the chain by setting .next on each object in the right order, in three places in the code base
```

> [!example]- The fix
> A `List<Approver>` walked by a chain object with an explicit `Optional<Approval>` result when nobody can approve; handlers implement one interface without inheriting from each other; the list is built once in a factory or configuration.

## Related

### Prerequisites
- [[Strategy]] — handlers are strategies with the extra "pass it on" decision

### Builds on this
- [[Decorator]], [[Command]], [[Observer]], [[Composite]] — the neighbours above
- [[Exceptions Design]] — "unhandled at the end of the chain" as a result, not an exception

### Problems that use it
- [[Design a Logging Framework]] · [[Design an ATM]] · [[Design a Rate Limiter]] · [[Design a Notification System]]

## Personal understanding

> [!question] Explain it without the note
> Write the `Chain`/`Handler` pair from memory, then explain why the chain object is immutable and what that buys under concurrency.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can draw both shapes (first taker, pipeline)
- [ ] I can name when NOT to use it (a fixed sequence of all steps with no stopping → a loop)
- [ ] I can write the filter-style chain in five minutes
- [ ] I can tell it from Decorator to a colleague

## Open questions
- [ ] How would you make the ATM chain pluggable per currency without a class per denomination?
- [ ] In a pipeline where handlers annotate a mutable context object, what replaces immutability to keep it thread-safe?
