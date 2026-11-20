---
title: Object Modelling from Requirements
type: concept
category: Foundations
tags: [concept, foundations, modelling]
aliases: [Nouns and verbs, Domain modelling, Entities from requirements, Seven-step derivation]
summary: "The repeatable way to get from a requirement sentence to a class diagram: underline nouns (candidate classes), underline verbs (candidate methods, homed on the noun that owns the data they change), classify each noun as entity, value, policy, or mere attribute, draw has-a/uses-a before is-a, find the aggregate root the caller talks to, locate the seams where requirements say 'may change', and only then name patterns — seven steps that take six minutes and produce the twelve boxes the rest of the round stands on."
related: ["[[45-Minute LLD Framework]]", "[[Class Diagram Cheat Sheet]]", "[[Composition over Inheritance]]", "[[Immutability & Value Objects]]", "[[Single Responsibility Principle]]", "[[Design a Parking Lot]]", "[[Design a Food Ordering System]]"]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Object Modelling from Requirements

> [!abstract] In one sentence
> Classes are not invented, they are extracted: the nouns in the requirements are the candidates, the verbs are the behaviours, each verb lives on the noun whose data it changes, each noun is classified as entity (identity and lifecycle), value (content, immutable), policy (a rule that varies — an interface) or attribute (a field on something else), and the diagram is finished when every requirement sentence can be pointed at a method on a box.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> "A customer places an order for several menu items from one restaurant; the restaurant accepts or rejects it; a delivery partner is assigned; the customer pays and can tip." Underline the nouns and decide, before reading on, which of them are entities, which are values, and which are not classes at all.

## Definition

The seven steps, each with its output:

1. **Nouns → candidates.** Underline every noun; write them in a column. Include the obvious ones (order, item) and the suspicious ones (price, status, time).
2. **Verbs → behaviours.** Underline verbs and verb phrases (place, accept, assign, pay, tip); each becomes a method or a flow.
3. **Classify every noun.** *Entity* (has identity and changes over time: order, restaurant, delivery partner), *value* (compared by content, immutable: money, address, time window, item line), *policy* (a rule that varies by requirement: pricing, assignment, discount — an interface), *attribute* (a field of another noun: status, price of an item), *actor* (a caller, not a class: customer may be an entity *and* the actor), *UI/transport noise* (screen, button, API — not domain classes).
4. **Home each verb.** The verb goes on the class whose data it changes: `Order.accept()` not `Restaurant.acceptOrder(order)` unless the restaurant's state changes too; `DeliveryAssignment` as a value produced by an `AssignmentPolicy`.
5. **Relationships: has-a and uses-a first.** Composition where the part dies with the whole (order → lines), association where it is shared (order → restaurant), dependency where it is passed in (service → policy). Reach for is-a only when behaviour genuinely substitutes ([[Composition over Inheritance]]).
6. **Find the aggregate root and the service.** The root is the entity the caller touches to do anything consistent (`Order`); the service orchestrates roots and policies (`OrderService.place(...)`), owns transactions and concurrency, and is the API you write in step 4 of the framework.
7. **Mark the seams, then name patterns.** Where the requirements say "may change", "several kinds of", "later we want" — a policy interface with a one-sentence justification. Patterns are named here, last ([[Design Patterns Overview]]).

## Problem solved

Without a derivation, candidates either produce a class per noun including `Screen` and `Button`, or one `OrderManager` that does everything; verbs end up on whichever class was nearest; prices become `double` fields; and the pattern is chosen before the model exists. The seven steps make the diagram follow from the requirements, which is what lets you point at requirement 7 when the interviewer asks why `PricingStrategy` exists.

## How it works

```mermaid
flowchart TD
    r["requirement sentences"] --> n["1 underline nouns"]
    r --> v["2 underline verbs"]
    n --> c{"3 classify each noun"}
    c -->|"identity + lifecycle"| e["entity: class with id"]
    c -->|"content, immutable"| val["value: record"]
    c -->|"rule that varies"| pol["policy: interface"]
    c -->|"field of another"| attr["attribute"]
    c -->|"caller / screen"| drop["not a class"]
    v --> h["4 home verbs on the class<br/>whose data they change"]
    e --> rel["5 has-a / uses-a, is-a last"]
    val --> rel
    pol --> rel
    h --> rel
    rel --> root["6 aggregate root + service API"]
    root --> seam["7 seams -> patterns, justified"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Object Modelling from Requirements — How it works.excalidraw]]
> [[Object Modelling from Requirements — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

The food-ordering sentence from the predict box, after the seven steps — entities with ids, values as records, one policy interface, verbs homed on the owner of the data:

```java
import java.time.Instant;
import java.util.*;

record Money(long paise) { Money plus(Money o) { return new Money(paise + o.paise); } Money times(int n) { return new Money(paise * n); } }
record MenuItem(String id, String name, Money price) {}                     // value: a line of a menu
record OrderLine(MenuItem item, int quantity) { Money total() { return item.price().times(quantity); } }
enum OrderStatus { PLACED, ACCEPTED, REJECTED, ASSIGNED, PAID }

interface DeliveryAssignmentPolicy { Optional<String> assign(Order order, List<String> availablePartners); }   // policy: a seam

final class Order {                                                          // entity and aggregate root
    private final String id;
    private final String restaurantId;
    private final List<OrderLine> lines;
    private OrderStatus status = OrderStatus.PLACED;
    private String partnerId;
    private Money tip = new Money(0);

    Order(String id, String restaurantId, List<OrderLine> lines) {
        this.id = Objects.requireNonNull(id); this.restaurantId = Objects.requireNonNull(restaurantId);
        if (lines.isEmpty()) throw new IllegalArgumentException("an order needs at least one line");
        this.lines = List.copyOf(lines);
    }
    void accept() { transition(OrderStatus.PLACED, OrderStatus.ACCEPTED); }       // the verb lives where the state changes
    void reject() { transition(OrderStatus.PLACED, OrderStatus.REJECTED); }
    void assign(String partnerId) { transition(OrderStatus.ACCEPTED, OrderStatus.ASSIGNED); this.partnerId = partnerId; }
    void pay(Money tip) { transition(OrderStatus.ASSIGNED, OrderStatus.PAID); this.tip = tip; }
    Money total() { Money t = new Money(0); for (OrderLine l : lines) t = t.plus(l.total()); return t.plus(tip); }
    OrderStatus status() { return status; }
    String id() { return id; }
    private void transition(OrderStatus from, OrderStatus to) {
        if (status != from) throw new IllegalStateException(status + " -> " + to);
        status = to;
    }
}

final class OrderService {                                                   // orchestration, the API the caller sees
    private final Map<String, Order> orders = new HashMap<>();
    private final DeliveryAssignmentPolicy assignment;
    OrderService(DeliveryAssignmentPolicy assignment) { this.assignment = assignment; }

    Order place(String restaurantId, List<OrderLine> lines) {
        Order o = new Order(UUID.randomUUID().toString(), restaurantId, lines);
        orders.put(o.id(), o);
        return o;
    }
    boolean assign(String orderId, List<String> partners) {
        Order o = orders.get(orderId);
        Optional<String> partner = assignment.assign(o, partners);
        partner.ifPresent(o::assign);
        return partner.isPresent();
    }
}
```

What the steps decided: *customer* is the actor (an id on the order would do; no class until it has behaviour), *restaurant* is an entity elsewhere (here just an id — association, not composition), *menu item* and *order line* are values, *status* is an attribute, *assignment* is a policy, `Order` is the root and `OrderService` the API.

## Before/after refactor

> [!example] Before: a class per noun and a manager that does everything
> ```java
> // snippet
> class Customer {} class Restaurant {} class MenuItem {} class Order {} class DeliveryPartner {} class Payment {} class Tip {}
> class OrderManager {
>     void placeOrder(Customer c, Restaurant r, List<MenuItem> items) { /* ... */ }
>     void acceptOrder(Order o) { o.status = "ACCEPTED"; }                 // the manager mutates everyone's state
>     void assignPartner(Order o, DeliveryPartner p) { /* nearest by distance, hard-coded */ }
>     double pay(Order o, double amount, double tip) { /* ... */ }           // money as double
> }
> ```
> After: `Order` owns its transitions, `Money`/`OrderLine` are records, `Tip` is a `Money` field, assignment is a policy behind an interface, and `OrderService` only orchestrates.

## Class diagram

```mermaid
classDiagram
    class DeliveryAssignmentPolicy {
        <<interface>>
        +assign(order, partners) Optional~String~
    }
    class OrderService {
        -orders: Map
        +place(restaurantId, lines) Order
        +assign(orderId, partners) boolean
    }
    class Order {
        -id: String
        -status: OrderStatus
        +accept()
        +reject()
        +assign(partnerId)
        +pay(tip)
        +total() Money
    }
    class OrderLine {
        <<record>>
        +item: MenuItem
        +quantity: int
    }
    class MenuItem {
        <<record>>
    }
    class Money {
        <<record>>
    }
    OrderService ..> DeliveryAssignmentPolicy : uses
    OrderService "1" --> "*" Order : manages
    Order "1" *-- "1..*" OrderLine
    OrderLine --> MenuItem
    OrderLine ..> Money
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Object Modelling from Requirements — Class diagram.excalidraw]]
> [[Object Modelling from Requirements — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Always, in the first six minutes; the steps are cheap. Skip the ceremony only for problems that are a single data structure (LRU cache, rate limiter), where step 3 yields one entity and one policy and you move on. Do not model what the requirements do not mention (no `Address` class if delivery addresses are out of scope) and do not model the UI.

## Smells it fixes

- A `Manager`/`Handler` class that mutates every other class's fields.
- Classes with no behaviour (noun-only classes) next to a service with all the verbs.
- Money, ids and times as primitives scattered across signatures.
- Inheritance chosen in step 1 (`Vehicle` → `Car`/`Bike`) before anyone asked whether behaviour differs.
- Patterns chosen before the model (a factory for a type with one implementation).

## Interview script

"Let me pull the nouns: order, line, menu item, restaurant, delivery partner, payment, tip, status. Entities: order — it has an id and a lifecycle; restaurant and partner are ids here. Values: money, menu item, order line. Status is a field. Assignment is a rule that may change, so an interface. Verbs: place, accept, reject, assign, pay — accept and reject change the order's state, so they live on `Order`; place and assign orchestrate, so `OrderService`. That gives us seven boxes; let me draw them."

## Spot the violation

```java
// snippet — three modelling mistakes
class Restaurant {
    List<Order> orders;
    void accept(Order o) { o.status = "ACCEPTED"; o.restaurantName = this.name; }   // verb homed on the wrong class, mutating foreign state
    double menuPrice(String item) { /* ... */ return 0; }                           // money as double
}
class Order { String status; String restaurantName; double total; List<String> items; }   // strings for everything, no behaviour
```

> [!example]- The fix
> `Order.accept()` guards and changes its own state; the restaurant is referenced by id; `Money` and `OrderLine` are records; `status` is an enum with a transition table. The restaurant class exists only if it has behaviour of its own (opening hours, menu management).

## Related

### Prerequisites
- [[Immutability & Value Objects]] — the entity/value split
- [[Single Responsibility Principle]] — why verbs are homed where the data lives

### Builds on this
- [[Class Diagram Cheat Sheet]] — drawing what the steps produce
- [[Composition over Inheritance]] — step 5's bias
- [[45-Minute LLD Framework]] — steps 2 and 3 of the round

### Problems that use it
- [[Design a Parking Lot]] — the worked nouns-and-verbs section
- [[Design a Food Ordering System]] — the full version of this example
- [[Design a Cab Booking System]] — trip as the root, pricing and matching as policies

## Personal understanding

> [!question] Explain it without the note
> Take "a library lends books to members for two weeks, charges fines for late returns, and lets members reserve books that are out" and run the seven steps on paper in six minutes.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can run the seven steps on an unseen sentence in six minutes
- [ ] I can name when NOT to create a class for a noun
- [ ] I can home a verb and defend the choice
- [ ] I can explain aggregate root versus service to a colleague

## Open questions
- [ ] When should an actor (customer) become an entity in the model — what behaviour tips it over?
- [ ] How do you handle a verb that changes two entities' state (transfer between accounts) — service, or a domain service object?
