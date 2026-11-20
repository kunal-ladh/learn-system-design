---
title: Observer
type: pattern
category: Behavioral
tier: core
tags: [pattern, behavioral, core]
aliases: [Observer pattern, Publish-subscribe, Listener, Event listener]
summary: "Observer lets a subject announce that something happened to any number of listeners it does not know by name — a booking confirmed, a spot freed, a price changed — so notifications, audit, metrics and caches attach without the subject changing; the modern Java shape is a typed event bus with Consumer<Event> subscribers, and the questions that matter are synchronous or asynchronous delivery, delivery order, failure isolation, and how listeners unsubscribe without leaking."
related: ["[[Design Patterns Overview]]", "[[Mediator]]", "[[Command]]", "[[Generics for LLD]]", "[[Design a Notification System]]", "[[Design BookMyShow]]", "[[Design a Pub-Sub System]]", "[[Design Stack Overflow]]"]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Observer

> [!abstract] In one sentence
> The subject keeps a list of listeners and calls each one when an event happens, so new reactions (send an email, update a dashboard, invalidate a cache) are new listeners rather than new lines in the subject — and the design questions are not the pattern but its delivery: on which thread, in what order, what happens when a listener throws, and how a listener leaves.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `BookingService.confirm()` notifies an `EmailListener`, a `MetricsListener` and an `InventoryListener`, synchronously, in that order. The email provider times out after 30 seconds. What does the user see, what happens to inventory, and which two changes to the delivery fix both?

## Intent

Define a one-to-many dependency so that when one object changes state, all its dependents are notified automatically, without the subject depending on the dependents' concrete types.

## Problem it solves (the smell)

A `confirm()` method that ends with `emailService.send(...)`, `metrics.increment(...)`, `inventory.decrement(...)`, `cache.evict(...)` — the booking service now depends on four unrelated services, changes whenever any of them does, and cannot be tested without all four. Every new reaction is another edit to `confirm()`. Observer inverts the dependency: the service publishes `BookingConfirmed`; reactions subscribe.

## Structure

```mermaid
classDiagram
    class EventBus {
        -handlers: Map
        +subscribe(type, handler) Subscription
        +publish(event)
    }
    class Handler~E~ {
        <<interface>>
        +handle(E)
    }
    class Subscription {
        +cancel()
    }
    class BookingService {
        -bus: EventBus
        +confirm(bookingId)
    }
    class EmailOnConfirm
    class MetricsOnConfirm
    class BookingConfirmed {
        <<record>>
        +bookingId: String
        +userId: String
    }
    Handler~E~ <|.. EmailOnConfirm
    Handler~E~ <|.. MetricsOnConfirm
    EventBus o-- Handler~E~
    EventBus ..> Subscription : returns
    BookingService --> EventBus : publishes
    BookingService ..> BookingConfirmed : creates
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Observer — Structure.excalidraw]]
> [[Observer — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Subject/Publisher** (owns the listener list or delegates to a bus), **Observer/Listener** (the interface), **ConcreteObserver**, **Event** (a value carrying what happened — prefer a record over passing the subject itself).

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.function.*;

interface Handler<E> { void handle(E event); }

interface Subscription { void cancel(); }

final class EventBus {
    private final Map<Class<?>, List<Handler<?>>> handlers = new ConcurrentHashMap<>();
    private final Executor executor;                                  // null = synchronous; otherwise async delivery
    private final BiConsumer<Object, Exception> onError;

    EventBus(Executor executor, BiConsumer<Object, Exception> onError) { this.executor = executor; this.onError = onError; }

    <E> Subscription subscribe(Class<E> type, Handler<E> handler) {
        handlers.computeIfAbsent(type, k -> new CopyOnWriteArrayList<>()).add(handler);   // iteration-safe while subscribing
        return () -> handlers.getOrDefault(type, List.of()).remove(handler);              // the way out: no leaks
    }

    @SuppressWarnings("unchecked")
    <E> void publish(E event) {
        for (Handler<?> h : handlers.getOrDefault(event.getClass(), List.of())) {
            Runnable deliver = () -> {
                try { ((Handler<E>) h).handle(event); }
                catch (Exception e) { onError.accept(event, e); }                           // one failing listener never stops the rest
            };
            if (executor == null) deliver.run(); else executor.execute(deliver);
        }
    }
}

record BookingConfirmed(String bookingId, String userId, long paise) {}

final class BookingService {
    private final EventBus bus;
    private final Set<String> confirmed = ConcurrentHashMap.newKeySet();
    BookingService(EventBus bus) { this.bus = bus; }

    void confirm(String bookingId, String userId, long paise) {
        if (!confirmed.add(bookingId)) return;                          // idempotent: a retry publishes nothing twice
        bus.publish(new BookingConfirmed(bookingId, userId, paise));   // the service knows the event, never the listeners
    }
}

class Demo {
    static void run() {
        List<String> log = new ArrayList<>();
        EventBus bus = new EventBus(null, (ev, e) -> log.add("failed: " + e.getMessage()));
        Subscription email = bus.subscribe(BookingConfirmed.class, e -> log.add("email " + e.userId()));
        bus.subscribe(BookingConfirmed.class, e -> { throw new IllegalStateException("metrics down"); });
        bus.subscribe(BookingConfirmed.class, e -> log.add("inventory -1 for " + e.bookingId()));
        BookingService svc = new BookingService(bus);
        svc.confirm("b1", "u9", 25000);
        svc.confirm("b1", "u9", 25000);                                 // duplicate: no second delivery
        email.cancel();
        svc.confirm("b2", "u9", 25000);
        System.out.println(log);   // [email u9, failed: metrics down, inventory -1 for b1, failed: metrics down, inventory -1 for b2]
    }
}
```

The classic in-object form — a subject with its own listener list — is the same thing without the bus; use it when there is one subject and one event type (a `Spot` telling its floor it was freed):

```java
import java.util.*;
import java.util.function.*;

final class ParkingSpot {
    private final List<Consumer<ParkingSpot>> onFreed = new ArrayList<>();
    private boolean occupied;
    void onFreed(Consumer<ParkingSpot> l) { onFreed.add(l); }
    void occupy() { occupied = true; }
    void release() { occupied = false; for (Consumer<ParkingSpot> l : List.copyOf(onFreed)) l.accept(this); }   // copy: listeners may unsubscribe
    boolean occupied() { return occupied; }
}
```

## A real example from fintech/backend

A ledger service publishes `EntryPosted`; a notification service emails the customer, a reporting service updates balances, a fraud service scores the transaction. In-process this is the bus above; across services it is Kafka or SQS with the same shape — a topic per event type, consumers that subscribe, at-least-once delivery and idempotent handlers. The in-memory design decisions (sync vs async, ordering, failure isolation, idempotency) are the same ones you make for the message broker, which is why interviewers push on them.

> [!example] Where Spring and the JDK use it
> Spring's `ApplicationEventPublisher` + `@EventListener` (synchronous by default, `@Async` for off-thread, `@TransactionalEventListener` to fire after commit); `PropertyChangeListener`/`PropertyChangeSupport` in `java.beans`; `java.util.concurrent.Flow` (reactive publish–subscribe with backpressure); Swing listeners; Kafka consumer groups are Observer across processes.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| The subject never changes when reactions are added | Control flow becomes invisible: "who reacts to this?" needs a search |
| Reactions are independently testable | Ordering between listeners is unspecified unless you design it |
| Async delivery decouples latency and failures | Async means the caller cannot see listener failures; you need retries, dead letters, idempotency |
| Listeners can be added at runtime | Forgotten unsubscribes leak the listener and everything it references |

## Related patterns and how to tell them apart

- [[Mediator]] — colleagues talk *through* a hub that knows them; Observer broadcasts to anyone who subscribed.
- [[Command]] — an event says "this happened"; a command says "do this". Events are past tense and immutable.
- [[Chain of Responsibility]] — passes a request until one handler takes it; Observer delivers to all.
- [[State]] — often *publishes* on transitions (`OrderShipped`); the two combine naturally.

## LLD problems that use it

**In the design:** [[Design a Notification System]] (the event bus producers publish to), [[Design Snake and Ladder]] (game events to console, statistics, replay), [[Design Splitwise]] (balance changes), [[Design BookMyShow]] (booking confirmed, seats released), [[Design an Elevator System]] (arrivals to displays and the dispatcher), [[Design a Cab Booking System]] (trip events), [[Design a Food Ordering System]] (order events to customer, restaurant and partner), [[Design a Hotel Booking System]] (reservation events), [[Design a Library Management System]] (hold-ready and fine notices), [[Design Stack Overflow]] (answered, accepted, commented), [[Design a Pub-Sub System]] (the pattern as the product, with pulling subscribers), [[Design a Stock Exchange]] (trades), [[Design a Job Scheduler]] (job lifecycle events).

**As a follow-up:** [[Design a Parking Lot]] (display board), [[Design a Vending Machine]] (telemetry), [[Design a Key-Value Store]] (change feed), [[Design an In-Memory File System]] (directory watchers).

**Deliberately left out:** [[Design a Logging Framework]] (appenders are configured once, not subscribed at runtime), [[Design an LRU Cache]] (one removal callback is enough), [[Design Tic Tac Toe]], [[Design an ATM]], [[Design Chess]], [[Design a Text Editor with Undo Redo]] — a UI can poll or wrap the model.

## Interview script

"Confirming a booking must trigger email, metrics and inventory, and that list will grow, so the service publishes a `BookingConfirmed` event and knows nothing about who listens. Delivery is synchronous for inventory — it must be consistent with the booking — and asynchronous for email and metrics so a slow provider cannot hold the request. Each listener is isolated: an exception is logged and the rest still run. Handlers are idempotent because retries will redeliver. Subscriptions return a handle so a listener can leave without leaking."

## Spot the misuse

```java
// snippet — four problems
class Booking {
    static List<Object> listeners = new ArrayList<>();                      // 1: static global list: leaks across tests and tenants
    void confirm() {
        status = CONFIRMED;
        for (Object l : listeners) ((BookingListener) l).onConfirmed(this); // 2: passes the mutable subject; 3: a throw stops the rest
        emailService.sendConfirmation(this);                                // 4: still hard-wired: the pattern is decoration
    }
}
```

> [!example]- The fix
> An injected `EventBus`, an immutable `BookingConfirmed` record as the payload, per-listener try/catch (or async delivery with retries), and the email service as a subscriber like everyone else.

## Related

### Prerequisites
- [[Generics for LLD]] — the typed bus and its one justified cast
- [[Immutability & Value Objects]] — events are values

### Builds on this
- [[Mediator]], [[Command]], [[Chain of Responsibility]] — the neighbours above
- [[Blocking Queues & Producer-Consumer]] — async delivery's machinery

### Problems that use it
- [[Design a Notification System]] · [[Design BookMyShow]] · [[Design a Pub-Sub System]] · [[Design Stack Overflow]]

## Personal understanding

> [!question] Explain it without the note
> Write the bus from memory, then answer: on which thread do listeners run, what happens when one throws, and how does a listener unsubscribe?

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can draw the structure with subject, listener and event
- [ ] I can name when NOT to use it (one fixed reaction, ordering-critical steps)
- [ ] I can write a typed bus with failure isolation in five minutes
- [ ] I can explain sync vs async delivery trade-offs to a colleague

## Open questions
- [ ] How do you guarantee that `BookingConfirmed` is published only if the booking's transaction committed? (Transactional outbox, `@TransactionalEventListener`.)
- [ ] When ordering between listeners matters (inventory before email), is it still Observer, or a pipeline?
