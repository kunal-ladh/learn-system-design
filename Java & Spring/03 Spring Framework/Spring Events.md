---
title: Spring Events
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [ApplicationEventPublisher, "@EventListener", "@TransactionalEventListener", ApplicationReadyEvent]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[@Transactional Internals]]", "[[Scheduling & @Async]]", "[[Circular Dependencies]]", "[[SpringApplication Startup Sequence]]", "[[Bean Lifecycle]]", "[[Messaging Reliability Patterns]]", "[[Spring Kafka Essentials]]"]
summary: "ApplicationEventPublisher.publishEvent hands any object to every matching @EventListener synchronously on the publisher's thread (so inside its transaction) unless the multicaster has an executor or the listener is @Async; @TransactionalEventListener defers delivery to a transaction phase (AFTER_COMMIT by default, skipped entirely when no transaction is active) — the in-process tool for decoupling beans and for 'publish to Kafka only after commit'."
created: 2026-11-04
updated: 2026-11-04
---

# Spring Events

> [!abstract] In one sentence
> Spring events are an in-process observer pattern wired by the container — publish a POJO, every `@EventListener` whose parameter type matches is invoked, synchronously by default — and `@TransactionalEventListener` adds the one thing a plain observer lacks: "only after the surrounding transaction commits".

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A `@Transactional` service publishes `OrderPlaced`; a `@TransactionalEventListener` sends a Kafka message. The service then throws and rolls back. Was the message sent? Now the same listener is called from a `@Scheduled` job that has no transaction — is it invoked at all?

## Definition

`ApplicationEventPublisher` (the `ApplicationContext` implements it) delivers events through an `ApplicationEventMulticaster` — by default `SimpleApplicationEventMulticaster` — to `ApplicationListener` beans and to methods annotated `@EventListener`, matched by the event's type (generics included via `ResolvableType`). Since Spring 4.2 any object can be an event; non-`ApplicationEvent` objects are wrapped in `PayloadApplicationEvent`. `@TransactionalEventListener` is an `@EventListener` whose invocation is registered as a `TransactionSynchronization` and fired at a phase: `BEFORE_COMMIT`, `AFTER_COMMIT` (default), `AFTER_ROLLBACK`, `AFTER_COMPLETION`.

## Problem solved

Two problems. First, coupling: `OrderService` should not know that placing an order triggers an email, a loyalty update and an inventory reservation; it publishes `OrderPlaced` and the three listeners subscribe, which also removes a dependency edge and therefore a potential cycle ([[Circular Dependencies]]). Second, transactional side effects: the Kafka send that must happen only if the order row is committed cannot be a plain method call inside the transaction; the transactional listener defers it to after commit without the service knowing about transactions.

## How it works

```mermaid
flowchart TD
    p["publishEvent(OrderPlaced)"] --> m["SimpleApplicationEventMulticaster"]
    m --> d{"taskExecutor set?"}
    d -->|"no (default)"| s["invoke listeners in order,<br/>same thread, same transaction"]
    d -->|"yes"| a["submit each listener<br/>to executor"]
    s --> l1["@EventListener<br/>LoyaltyListener"]
    s --> l2["@EventListener @Async<br/>EmailListener -> executor"]
    s --> l3["@TransactionalEventListener<br/>KafkaPublisher"]
    l3 --> t{"transaction active?"}
    t -->|"yes"| reg["register TransactionSynchronization<br/>fire at AFTER_COMMIT"]
    t -->|"no"| skip["skipped unless<br/>fallbackExecution = true"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Events — How it works.excalidraw]]
> [[Spring Events — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Delivery.** `publishEvent` resolves listeners by event type (cached per type), sorts them by `@Order`, and calls each in turn. An exception in a synchronous listener propagates to the publisher — so a failing `EmailListener` rolls back the order unless it is asynchronous or catches. With `@Async` on the listener ([[Scheduling & @Async]]), the method runs on the task executor, exceptions go to the `AsyncUncaughtExceptionHandler`, and a return value cannot be published as a follow-up event (synchronous listeners may return an event or a collection of events to publish next).

**Conditions and generics.** `@EventListener(condition = "#event.amount > 100000")` uses SpEL; `@EventListener` on a method with a `ResultEvent<Order>` parameter matches only that generic shape if the event class implements `ResolvableTypeProvider`.

**Transactional phases.** The listener is registered through `TransactionSynchronizationManager.registerSynchronization` at publish time. `AFTER_COMMIT` runs after the data is durable but *still inside* the transaction resources' lifecycle: the connection is still bound, the transaction is complete, and **a new write in the listener is not committed** unless you open `REQUIRES_NEW` (REQUIRED would join the finished transaction and silently do nothing durable). `BEFORE_COMMIT` runs inside the transaction, can still veto by throwing. Boot's own startup events (`ApplicationReadyEvent`, `ContextRefreshedEvent`) are ordinary `ApplicationEvent`s through the same multicaster ([[SpringApplication Startup Sequence]]).

## The proxy trap

`@EventListener` is **not** proxy-based — `EventListenerMethodProcessor` registers an adapter that reflectively invokes the method on the bean (through its proxy if one exists), so a listener method may be package-private and self-invocation does not matter for delivery. But `@Async` and `@Transactional` on the listener method *are* proxy advice: they apply because the adapter calls through the proxy, and they would not apply if you called the listener method directly from another method in the same class.

## Code

A tiny event bus with the two behaviours that matter: synchronous delivery in registration order, and transaction-phase deferral that is skipped when no transaction is active.

```java
import java.util.*;
import java.util.function.Consumer;

enum Phase { BEFORE_COMMIT, AFTER_COMMIT, AFTER_ROLLBACK }

/** The thread-bound transaction: a list of synchronizations fired at commit/rollback. */
class TxContext {
    private static final ThreadLocal<TxContext> CURRENT = new ThreadLocal<>();
    private final List<Map.Entry<Phase, Runnable>> syncs = new ArrayList<>();
    static Optional<TxContext> current() { return Optional.ofNullable(CURRENT.get()); }
    void register(Phase p, Runnable r) { syncs.add(Map.entry(p, r)); }
    static void run(boolean commit, Runnable body) {
        TxContext tx = new TxContext(); CURRENT.set(tx);
        try {
            body.run();
            if (commit) { tx.fire(Phase.BEFORE_COMMIT); System.out.println("  COMMIT"); tx.fire(Phase.AFTER_COMMIT); }
            else { System.out.println("  ROLLBACK"); tx.fire(Phase.AFTER_ROLLBACK); }
        } finally { CURRENT.remove(); }
    }
    private void fire(Phase p) { for (var s : syncs) if (s.getKey() == p) s.getValue().run(); }
}

class EventBus {
    private final Map<Class<?>, List<Consumer<Object>>> listeners = new LinkedHashMap<>();

    <E> void on(Class<E> type, Consumer<E> l) { listeners.computeIfAbsent(type, k -> new ArrayList<>()).add(o -> l.accept(type.cast(o))); }

    /** @TransactionalEventListener: defer to a phase, skip when no transaction (fallbackExecution=false). */
    <E> void onTx(Class<E> type, Phase phase, Consumer<E> l) {
        on(type, e -> TxContext.current().ifPresentOrElse(
                tx -> tx.register(phase, () -> l.accept(e)),
                () -> System.out.println("  (no transaction: " + phase + " listener skipped)")));
    }
    void publish(Object event) {                                 // synchronous, publisher's thread
        for (var e : listeners.entrySet())
            if (e.getKey().isInstance(event)) e.getValue().forEach(l -> l.accept(event));
    }
}

record OrderPlaced(String id) { }

class Demo {
    public static void main(String[] args) {
        EventBus bus = new EventBus();
        bus.on(OrderPlaced.class, e -> System.out.println("  loyalty points for " + e.id() + " (sync, inside tx)"));
        bus.onTx(OrderPlaced.class, Phase.AFTER_COMMIT, e -> System.out.println("  kafka send " + e.id()));
        bus.onTx(OrderPlaced.class, Phase.AFTER_ROLLBACK, e -> System.out.println("  compensate " + e.id()));
        System.out.println("committed tx:");  TxContext.run(true,  () -> bus.publish(new OrderPlaced("o1")));
        System.out.println("rolled-back tx:"); TxContext.run(false, () -> bus.publish(new OrderPlaced("o2")));
        System.out.println("no tx:");          bus.publish(new OrderPlaced("o3"));
    }
}
```

The Spring shape:

```java
// snippet
@Service
class OrderService {
    private final ApplicationEventPublisher events;
    @Transactional
    public void place(Order o) { repo.save(o); events.publishEvent(new OrderPlaced(o.id())); }
}

@Component
class OrderListeners {
    @EventListener @Order(1)
    void loyalty(OrderPlaced e) { loyalty.credit(e.id()); }                  // same thread, same tx

    @Async @EventListener
    void email(OrderPlaced e) { mailer.send(e.id()); }                       // executor thread, failure isolated

    @TransactionalEventListener(phase = TransactionPhase.AFTER_COMMIT)       // default phase
    @Transactional(propagation = Propagation.REQUIRES_NEW)                   // needed for any DB write here
    void publishToKafka(OrderPlaced e) { kafka.send("orders", e.id(), e); outbox.markSent(e.id()); }
}
```

## Configuration

```yaml
spring:
  task:
    execution:
      pool:
        core-size: 8               # used by @Async listeners (applicationTaskExecutor)
        queue-capacity: 1000
```

To make *all* listeners asynchronous, define a bean named `applicationEventMulticaster` (`SimpleApplicationEventMulticaster` with `setTaskExecutor`); then no listener can veto a transaction, which is rarely what you want globally.

## What changed in Spring 6 → 7

Framework 6.1 relaxed `@TransactionalEventListener` to work with any `TransactionManager` through `TransactionSynchronizationManager`, including reactive ones. Boot 4.1's `@Async` context propagation (Micrometer `ContextSnapshot`) means an `@Async @EventListener` now carries the trace id and MDC of the publisher, which previously required a custom `TaskDecorator` ([[Observability — Micrometer & OpenTelemetry]]). Spring Modulith's `@ApplicationModuleListener` (async + transactional + event publication registry) is the external building block if you need durable delivery; Framework 7 itself still delivers in memory only.

## Pitfalls

> [!warning] Common mistakes
> - **Writing to the database in an `AFTER_COMMIT` listener with plain `@Transactional`.** The call joins the completed transaction; nothing is flushed. Use `REQUIRES_NEW`.
> - **Expecting the transactional listener to run without a transaction.** It is skipped silently; set `fallbackExecution = true` or restructure.
> - **A synchronous listener that throws.** It unwinds the publisher — the order fails because the email template was missing. Isolate with `@Async` or try/catch inside.
> - **Treating events as durable.** They live in memory; a pod killed between commit and the `AFTER_COMMIT` Kafka send loses the message. Durable delivery needs an outbox ([[Messaging Reliability Patterns]]).
> - **`@EventListener` on a `@Configuration` or on a prototype bean.** Works on singletons only; prototype listeners are never registered.
> - **Listening for `ContextRefreshedEvent` in a web app.** It can fire more than once (child contexts); use `ApplicationReadyEvent` for "the app is up".

## How it shows up at work

The cycle you broke during the Boot 2→3 migration — `CorporateService` needing the notification service which needed it back — is the canonical event refactor. In the ledger, "post entry, then publish `LedgerEntryPosted` to Kafka" is the `AFTER_COMMIT` listener plus an outbox row written in the same transaction, so a crash after commit is replayed by the outbox poller rather than lost. The warm-up logic in `@PostConstruct` that needs a transaction belongs in an `@EventListener(ApplicationReadyEvent.class)` method, because by then the bean's proxy exists ([[Bean Lifecycle]]).

## Interview questions

1. **Are Spring events synchronous?** By default yes, on the publisher's thread and inside its transaction; `@Async` on the listener or an executor on the multicaster makes them asynchronous.
2. **What does `@TransactionalEventListener` do?** Registers the invocation as a transaction synchronization and runs it at `AFTER_COMMIT` (default), `BEFORE_COMMIT`, `AFTER_ROLLBACK` or `AFTER_COMPLETION`; skipped when no transaction is active unless `fallbackExecution = true`.
3. **Why can't an `AFTER_COMMIT` listener write with `@Transactional`?** The outer transaction is complete; a REQUIRED call joins it and never commits. Use `REQUIRES_NEW`.
4. **Does an event need to extend `ApplicationEvent`?** Not since 4.2; POJOs are wrapped in `PayloadApplicationEvent`.
5. **How do you order listeners?** `@Order` on the methods; async listeners have no ordering guarantee.
6. **Events vs Kafka?** In-process, non-durable, same JVM; Kafka crosses services and survives crashes. Events are often the trigger that writes the outbox row for Kafka.
7. **Which Boot startup event means "ready for traffic"?** `ApplicationReadyEvent`, after `ApplicationStartedEvent` and the runners.

## Related

### Prerequisites
- [[Bean Lifecycle]]
- [[@Transactional Internals]]

### Builds on this
- [[Scheduling & @Async]] — asynchronous listeners
- [[Circular Dependencies]] — removing an edge with an event
- [[SpringApplication Startup Sequence]] — Boot's own events
- [[Messaging Reliability Patterns]] — outbox for durable publication
- [[Spring Kafka Essentials]]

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
- [ ] Which Kafka sends in the ledger happen inside the transaction rather than after commit, and is there an outbox?
- [ ] Do any synchronous listeners in the customer service make HTTP calls that can fail the main request?
