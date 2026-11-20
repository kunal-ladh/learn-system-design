---
title: Dependency Inversion Principle
type: concept
category: SOLID
tags: [concept, solid]
aliases: [DIP, Dependency inversion]
summary: "DIP says high-level policy must not depend on low-level detail — both depend on an abstraction the policy owns — which in Java means your service takes interfaces in its constructor and never writes new RazorpayClient() inside; it is what makes code testable without a network, swappable without edits, and it is the principle Spring's dependency injection container exists to serve."
related: ["[[SOLID Principles]]", "[[Open-Closed Principle]]", "[[Strategy]]", "[[Adapter]]", "[[Singleton]]", "[[Cohesion & Coupling]]"]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Dependency Inversion Principle

> [!abstract] In one sentence
> Point every dependency arrow at an abstraction that the *policy* defines — the service declares the `PaymentGateway` interface it needs and the Razorpay adapter implements it — so that the important code never imports the replaceable code, and swapping or faking a detail is a constructor argument, not an edit.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> "Dependency inversion" and "dependency injection" are different things. One is a principle about *which direction the arrows point*; the other is a technique about *who calls the constructor*. Which is which, and can you have one without the other?

## Definition

Two statements. (1) High-level modules — the ones that hold business rules — must not depend on low-level modules — the ones that talk to databases, HTTP, files, clocks. Both depend on abstractions. (2) Abstractions must not depend on details; details depend on abstractions. The word *inversion* refers to the arrow: in naive layering `OrderService → PostgresOrderRepo`, the policy imports the detail. Under DIP, `OrderService → OrderRepository ← PostgresOrderRepo`: the detail now points *up* at an interface that lives next to the policy. The interface belongs to the consumer, not the implementer.

## Problem solved

A service that does `new RazorpayClient(apiKey)` in its constructor cannot be unit-tested without the network, cannot be run against a sandbox without a code change, and cannot be moved to a second gateway without editing the money path. The compile-time dependency also means the policy module needs the gateway SDK on its classpath. DIP removes all four problems with one interface and one constructor parameter. It is also what makes the [[Open-Closed Principle]] reachable: a closed module can only be extended if it depends on something open — an abstraction.

## How it works

1. In the policy class, write down what you *need* as an interface in the policy's own terms (`Money charge(CustomerId, Money)`), not the vendor's (`RazorpayOrderResponse createOrder(...)`).
2. Take that interface as a constructor parameter. No `new` of collaborators inside the class; no static singletons reached for from inside.
3. Implement the interface in a separate class in the infrastructure layer, translating to the vendor's API ([[Adapter]]).
4. Wire them together at the *composition root* — a `main`, a Spring `@Configuration`, a test setup. This is dependency *injection*: the technique that delivers DIP.

The direction test: draw the arrows from each class to what it imports. Every arrow from a policy class must land on an interface or a value type. If one lands on a class with I/O in it, DIP is broken.

```mermaid
flowchart TD
    subgraph policy["Policy (high level)"]
        svc["OrderService"] --> repo["OrderRepository<br/>(interface)"]
        svc --> gw["PaymentGateway<br/>(interface)"]
    end
    subgraph infra["Infrastructure (low level)"]
        pg["PostgresOrderRepository"] -.->|"implements"| repo
        rz["RazorpayGateway"] -.->|"implements"| gw
        fake["FakeGateway (tests)"] -.->|"implements"| gw
    end
    root["Composition root<br/>(Spring config / main)"] -->|"news and wires"| svc
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Dependency Inversion Principle — How it works.excalidraw]]
> [[Dependency Inversion Principle — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

A checkout policy that depends only on abstractions it owns; the fake gateway shows why this is testable with no mocking framework.

```java
import java.util.*;

record Money(long paise) {}
record Order(String id, String customerId, Money total) {}
record PaymentResult(boolean approved, String reference) {}

interface PaymentGateway {                                  // owned by the policy, in its vocabulary
    PaymentResult charge(String customerId, Money amount);
}
interface OrderRepository {
    void markPaid(String orderId, String paymentRef);
}

class CheckoutService {                                     // high level: no I/O, no vendor types
    private final PaymentGateway gateway;
    private final OrderRepository orders;
    CheckoutService(PaymentGateway gateway, OrderRepository orders) {
        this.gateway = Objects.requireNonNull(gateway);
        this.orders = Objects.requireNonNull(orders);
    }
    boolean checkout(Order order) {
        PaymentResult r = gateway.charge(order.customerId(), order.total());
        if (!r.approved()) return false;
        orders.markPaid(order.id(), r.reference());
        return true;
    }
}

class FakeGateway implements PaymentGateway {               // low level, test flavour
    private final boolean approve;
    FakeGateway(boolean approve) { this.approve = approve; }
    public PaymentResult charge(String c, Money m) { return new PaymentResult(approve, "fake-1"); }
}

class InMemoryOrders implements OrderRepository {
    final Map<String, String> paid = new HashMap<>();
    public void markPaid(String id, String ref) { paid.put(id, ref); }
}
```

A `RazorpayGateway implements PaymentGateway` would live in another package, import the SDK and translate; `CheckoutService` never learns its name.

## Before/after refactor

> [!example] Notification service that owns its clients
> **Before** — policy constructs detail, so tests send real SMS:
> ```java
> // snippet
> class OnboardingService {
>     private final SmsClient sms = new TwilioSmsClient(System.getenv("TWILIO_KEY"));
>     void welcome(User u) { sms.send(u.phone(), "Welcome"); }
> }
> ```
> **After** — the policy names what it needs; the composition root decides who provides it:
> ```java
> // snippet
> interface WelcomeNotifier { void welcome(User u); }
> class OnboardingService {
>     private final WelcomeNotifier notifier;
>     OnboardingService(WelcomeNotifier notifier) { this.notifier = notifier; }
>     void welcome(User u) { notifier.welcome(u); }
> }
> // Spring: @Bean WelcomeNotifier smsWelcome(TwilioSmsClient c) { return u -> c.send(u.phone(), "Welcome"); }
> ```
> Note the interface is `WelcomeNotifier`, not `SmsClient`: the abstraction is phrased in the *policy's* language.

## Class diagram

```mermaid
classDiagram
    class PaymentGateway {
        <<interface>>
        +charge(String customerId, Money amount) PaymentResult
    }
    class OrderRepository {
        <<interface>>
        +markPaid(String orderId, String ref) void
    }
    class CheckoutService {
        -PaymentGateway gateway
        -OrderRepository orders
        +checkout(Order) boolean
    }
    CheckoutService --> PaymentGateway
    CheckoutService --> OrderRepository
    PaymentGateway <|.. RazorpayGateway
    PaymentGateway <|.. FakeGateway
    OrderRepository <|.. PostgresOrderRepository
    OrderRepository <|.. InMemoryOrders
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Dependency Inversion Principle — Class diagram.excalidraw]]
> [[Dependency Inversion Principle — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Both detail arrows point upward at the interfaces; the policy has no arrow to any concrete class.

## When to apply / when not

Apply at every boundary with I/O or with a vendor: database, cache, message broker, HTTP client, clock, random, file system. These are the things you will fake in tests and swap in production. Do not apply to value types and pure domain classes — `Money`, `Order`, `Ticket` can be depended on directly; an `IOrder` interface is noise. Do not apply to stable JDK types (`List`, `Map`) either. The litmus test is "would I ever want a second implementation, including a fake?" If the answer is no, a concrete dependency is fine and the interviewer will respect the restraint.

## Smells it fixes

- `new` of a collaborator with I/O inside a constructor or method.
- Static access to a global (`ConfigManager.getInstance()`, `Redis.client()`) from inside policy code — a hidden dependency ([[Singleton]] misuse).
- Interfaces named and shaped after the vendor (`RazorpayService`), so swapping the vendor changes the interface.
- Tests that need Docker, network or sleeps to test a business rule.
- Policy modules whose build depends on SDK jars.

## Interview script

You demonstrate DIP every time you show a constructor: "`BookingService` takes `SeatInventory` and `PaymentGateway` — both interfaces — so in the interview I can show the booking flow with in-memory versions, and in production they'd be the Postgres and Razorpay implementations." Mention the composition root once: "wiring happens in configuration, not inside the classes". What the interviewer checks: that your services are constructed, not self-assembled; that the interfaces are in domain language. Follow-ups: "Is this just Spring DI?" — no, DI is how Spring *delivers* DIP; you can do it with `main`; "Why not a singleton for the gateway?" — a singleton is a hidden global dependency that defeats the point.

## Spot the violation

```java
// snippet
class LedgerService {
    private final KafkaProducer<String, String> producer = KafkaClients.defaultProducer();
    void post(Entry e) {
        ledgerRepo.save(e);
        producer.send(new ProducerRecord<>("ledger-events", e.id(), toJson(e)));
    }
}
```

`LedgerService` (policy) imports Kafka (detail) and reaches for a static factory. Fix: `interface LedgerEventPublisher { void published(Entry e); }` owned by the ledger package; `KafkaLedgerEventPublisher` implements it in infrastructure; inject it. Tests use a list-backed publisher and assert on it. The same move for the repository and the clock.

## Related

### Prerequisites
- [[SOLID Principles]]
- [[Interfaces vs Abstract Classes]]

### Builds on this
- [[Open-Closed Principle]] — DIP is how the closed module gets its open variants
- [[Strategy]] — injecting a behaviour is DIP applied to an algorithm
- [[Adapter]] — the infrastructure class that implements the policy's interface
- [[Singleton]] — the global that DIP tells you to inject instead
- [[Cohesion & Coupling]] — DIP lowers coupling to concrete details

### Problems that use it
- [[Design a Notification System]]
- [[Design BookMyShow]]
- [[Design a Job Scheduler]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can draw the inverted arrow and say who owns the interface
- [ ] I can separate dependency inversion from dependency injection in one sentence each
- [ ] I can name when NOT to introduce the abstraction
- [ ] I have refactored three self-constructing services without hints
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] In my services, which interfaces are shaped after the vendor rather than the policy — and what would renaming them reveal?
- [ ] Where does the clock come from in my domain code, and can I test a time-based rule without sleeping?
