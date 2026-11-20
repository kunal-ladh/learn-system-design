---
title: Facade
type: pattern
category: Structural
tier: recognise
tags: [pattern, structural, recognise]
aliases: [Facade pattern, Service facade, Simplified entry point]
summary: "Facade gives a messy subsystem — inventory, pricing, payment, notification, each with its own API — one simple entry point (checkout(cart)) that orchestrates them in the right order, so callers depend on one class and the subsystem can be rearranged behind it; it is what an application service is, it adds no behaviour of its own, and it differs from Adapter (which changes one foreign interface) and Mediator (which routes between colleagues that call back)."
related: ["[[Design Patterns Overview]]", "[[Adapter]]", "[[Mediator]]", "[[Law of Demeter & Tell Don't Ask]]", "[[Design a Food Ordering System]]", "[[Design BookMyShow]]", "[[Design a Library Management System]]"]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Facade

> [!abstract] In one sentence
> When a use case touches five classes in a fixed order — reserve stock, price, charge, confirm, notify — give the caller one method on one class that does the sequence, keep the five classes behind it, and the controller or test depends on `CheckoutFacade.checkout(cart)` alone; you already write these and call them services, so recognise the name, say "a facade over the ordering subsystem", and do not add a second layer of them.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A controller calls `inventory.reserve`, `pricing.price`, `gateway.charge`, `orders.confirm`, `notifier.send` in sequence, and a Kafka listener does the same five calls for offline orders. What is duplicated, and which pattern removes it in one move?

## Intent

Provide a unified, higher-level interface to a set of interfaces in a subsystem, making the subsystem easier to use.

## Problem it solves (the smell)

Callers (controllers, listeners, batch jobs) each orchestrate the same sequence of subsystem calls, so the order of steps, the error handling between them and the transaction boundary are copied. A reader of the controller sees inventory internals. The facade gives the sequence one home.

## Structure

```mermaid
classDiagram
    class CheckoutFacade {
        +checkout(cart) CheckoutResult
    }
    class InventoryService {
        +reserve(items) Reservation
        +release(Reservation)
    }
    class PricingService {
        +price(items) long
    }
    class PaymentGateway {
        <<interface>>
        +charge(paise) boolean
    }
    class Notifier {
        +orderConfirmed(orderId)
    }
    class OrderController
    OrderController --> CheckoutFacade
    CheckoutFacade --> InventoryService
    CheckoutFacade --> PricingService
    CheckoutFacade --> PaymentGateway
    CheckoutFacade --> Notifier
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Facade — Structure.excalidraw]]
> [[Facade — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Facade** (the entry point), **Subsystem classes** (unchanged; still usable directly by code that needs more control), **Client**.

## Java implementation

```java
import java.util.*;

record Item(String sku, int qty) {}
record Reservation(String id, List<Item> items) {}

final class InventoryService {
    private final Map<String, Integer> stock = new HashMap<>(Map.of("sku-1", 5, "sku-2", 0));
    Optional<Reservation> reserve(List<Item> items) {
        for (Item i : items) if (stock.getOrDefault(i.sku(), 0) < i.qty()) return Optional.empty();
        for (Item i : items) stock.merge(i.sku(), -i.qty(), Integer::sum);
        return Optional.of(new Reservation(UUID.randomUUID().toString(), items));
    }
    void release(Reservation r) { for (Item i : r.items()) stock.merge(i.sku(), i.qty(), Integer::sum); }
}

final class PricingService { long price(List<Item> items) { long p = 0; for (Item i : items) p += 19_900L * i.qty(); return p; } }
interface PaymentGateway { boolean charge(long paise); }
final class Notifier { final List<String> sent = new ArrayList<>(); void orderConfirmed(String id) { sent.add("confirmed " + id); } }

sealed interface CheckoutResult permits CheckoutResult.Confirmed, CheckoutResult.OutOfStock, CheckoutResult.PaymentFailed {
    record Confirmed(String orderId, long paise) implements CheckoutResult {}
    record OutOfStock() implements CheckoutResult {}
    record PaymentFailed() implements CheckoutResult {}
}

final class CheckoutFacade {                                      // the one entry point; the sequence and its compensation live here
    private final InventoryService inventory; private final PricingService pricing;
    private final PaymentGateway gateway; private final Notifier notifier;
    CheckoutFacade(InventoryService i, PricingService p, PaymentGateway g, Notifier n) { inventory = i; pricing = p; gateway = g; notifier = n; }

    CheckoutResult checkout(List<Item> cart) {
        Optional<Reservation> r = inventory.reserve(cart);
        if (r.isEmpty()) return new CheckoutResult.OutOfStock();
        long paise = pricing.price(cart);
        if (!gateway.charge(paise)) { inventory.release(r.get()); return new CheckoutResult.PaymentFailed(); }   // compensation in one place
        String orderId = "ord-" + r.get().id().substring(0, 8);
        notifier.orderConfirmed(orderId);
        return new CheckoutResult.Confirmed(orderId, paise);
    }
}

class Demo {
    static void run() {
        CheckoutFacade f = new CheckoutFacade(new InventoryService(), new PricingService(), paise -> paise < 50_000, new Notifier());   // the gateway declines anything from 500 rupees
        System.out.println(f.checkout(List.of(new Item("sku-1", 2))));      // Confirmed[orderId=ord-..., paise=39800]
        System.out.println(f.checkout(List.of(new Item("sku-2", 1))));      // OutOfStock[]
        System.out.println(f.checkout(List.of(new Item("sku-1", 3))));      // PaymentFailed[]: 59700 paise declined, reservation released
    }
}
```

## A real example from fintech/backend

An application service per use case (`LoanApplicationService.submit`, `CheckoutService.checkout`, `OnboardingService.complete`) is a facade over repositories, policies, gateways and publishers; the controller, the Kafka listener and the scheduled retry all call the same method. A "client library" that wraps five internal endpoints behind `KycClient.verify(customer)` is a facade for other teams.

> [!example] Where Spring and the JDK use it
> `JdbcTemplate` (connections, statements, result sets, exception translation behind `query`/`update`), `RestTemplate`/`RestClient`, `JavaMailSender`, `TransactionTemplate`; `java.util.concurrent.Executors` (a facade of factory methods over `ThreadPoolExecutor`'s constructor); `javax.crypto.Cipher` over providers.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| One entry point; the sequence and compensation in one place | A God facade if every use case lands in the same class — one facade per use case or per subsystem |
| Subsystem can change behind it | The facade can hide capabilities callers need; keep the subsystem reachable for those |

## Related patterns and how to tell them apart

- [[Adapter]] — makes one foreign class fit an interface you designed; Facade simplifies many classes you own.
- [[Mediator]] — colleagues call the mediator and it calls back; a facade's subsystem does not know the facade exists.
- [[Law of Demeter & Tell Don't Ask]] — the facade is the "tell" for the whole subsystem.

## LLD problems that use it

**By shape rather than by name:** every `…Service` class in the problems is a facade over its collaborators — [[Design BookMyShow]] (`BookingService` over holds, payment and confirmation), [[Design a Food Ordering System]] (`OrderService` over cart snapshot, discounts, partner assignment and events), [[Design a Library Management System]] (`Library` over copies, members, holds and fines), [[Design a Hotel Booking System]] (`HotelService` over inventory, pricing and cancellation). You rarely say "Facade" in the round; you say "one entry point so callers never orchestrate four objects".

## Interview script

"`CheckoutFacade.checkout` is the one method the controller and the listener call; inside, it reserves, prices, charges, confirms and notifies, and releases the reservation if payment fails. The subsystem classes stay independently testable; the facade is where the sequence and the compensation live." That is also how you describe any service class without inventing a new word for it.

## Spot the misuse

```java
// snippet
class SystemFacade {                                         // one facade for everything: a God class with twenty dependencies
    CheckoutResult checkout(Cart c) { /* ... */ }  void refund(String id) { /* ... */ }  void onboard(User u) { /* ... */ }  Report monthly() { /* ... */ }
}
```

> [!example]- The fix
> One facade per use case or bounded subsystem (`CheckoutFacade`, `RefundFacade`, `OnboardingFacade`), each with the dependencies that use case needs.

## Related

### Prerequisites
- [[Law of Demeter & Tell Don't Ask]]

### Builds on this
- [[Adapter]], [[Mediator]] — the neighbours above

### Problems that use it
- [[Design a Food Ordering System]] · [[Design BookMyShow]] · [[Design a Library Management System]]

## Personal understanding

> [!question] Explain it without the note
> Name one facade in your current service and the five calls it hides; then say what would be duplicated without it.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can tell it from Adapter and Mediator
- [ ] I can name when NOT to use it (a second layer over a service that is already a facade)
- [ ] I can point at a facade in Spring

## Open questions
- [ ] Where does the transaction boundary belong — on the facade method, or inside each subsystem call? What changes with a remote payment call in the middle?
