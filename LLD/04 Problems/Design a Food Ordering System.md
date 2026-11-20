---
title: Design a Food Ordering System
type: problem
category: Booking & Money
tier: core
week: 5
patterns: [State, Strategy, Observer]
tags: [problem, lld, booking-money]
aliases: [Swiggy LLD, Zomato LLD, Food delivery design, Online food ordering]
summary: "Customers build a cart from a restaurant's menu, place an Order that walks a guarded state machine (placed, accepted, preparing, ready, picked up, delivered — or cancelled/rejected early), a transition table in an EnumMap says which moves are legal, a DiscountStrategy prices coupons, a DeliveryAssignment strategy reserves a partner with a CAS, and OrderEvents fan out to the customer, the restaurant dashboard and the partner app — the order lifecycle plus the race between the restaurant accepting and the customer cancelling is the whole interview."
related: ["[[State]]", "[[Strategy]]", "[[Observer]]", "[[Enums with Behaviour]]", "[[Atomics & CAS]]", "[[Design a Cab Booking System]]", "[[Design BookMyShow]]", "[[Design a Notification System]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design a Food Ordering System

> [!abstract] In one sentence
> `Cart` collects `MenuItem` lines and prices them through a `DiscountStrategy`; `OrderService.place` turns the cart into an `Order` whose `transition(to)` consults an `EnumMap<OrderStatus, Set<OrderStatus>>` of legal moves under the order's monitor, so "restaurant accepts" and "customer cancels" arriving together resolve to exactly one winner; `assignPartner` reserves a `DeliveryPartner` with a CAS like a cab driver; and every transition publishes an `OrderEvent` to observers — State as a table, Strategy for money, Observer for fan-out.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> The restaurant taps "accept" at the same moment the customer taps "cancel" on a `PLACED` order. Which should win, and what mechanism makes the outcome deterministic rather than "whoever's write lands last"?

## Requirements

**Functional**

1. Restaurants publish a menu (items, prices, availability); customers browse and build a cart from one restaurant.
2. Placing an order snapshots the cart's lines and prices, applies a coupon, and adds a delivery fee.
3. The order lifecycle: placed → accepted → preparing → ready → picked up → delivered; the restaurant may reject a placed order; the customer may cancel before preparation starts.
4. A delivery partner is assigned when the order is ready (or at accept, configurable) — nearest available, policy replaceable.
5. Customer, restaurant and partner are notified at every transition.
6. Payment is captured on placement and refunded on cancel/reject (through a port).
7. Ratings, scheduled orders, multi-restaurant carts: extensions.

**Non-functional**: no illegal transition ever persists; a partner is never on two deliveries; prices are snapshotted at placement (menu edits don't change placed orders); the core testable without threads or a database.

**Out of scope, say it out loud**: search/ranking, maps and ETAs, payment gateway internals, restaurant onboarding.

## Clarifying questions

| Ask | Assume |
|---|---|
| Can a cart span restaurants? | No — one restaurant per order (multi-cart is an extension). |
| When is the partner assigned? | When the order is `READY`; assigning at accept is a config flag. |
| Until when can the customer cancel? | While `PLACED` or `ACCEPTED`; not once `PREPARING`. |
| Coupons: percent, flat, both? | Both, behind a `DiscountStrategy` with a cap. |
| Do menu price changes affect open orders? | No — order lines snapshot the price. |
| Payment timing? | Authorise at placement, capture on delivery, refund on cancel; behind a port. |

## Entities & relationships

Nouns: *restaurant, menu, menu item, cart, cart line, order, order line, customer, delivery partner, coupon, payment, address, notification*. Verbs: *browse, add, place, accept, reject, prepare, ready, assign, pick up, deliver, cancel, refund, notify*.

`Restaurant` owns a `Menu` of `MenuItem`s (entity with price and availability). `Cart` holds `CartLine`s (item, quantity) and prices itself with a `DiscountStrategy`. `Order` snapshots lines as `OrderLine`s (immutable), carries totals, `OrderStatus`, and an optional `DeliveryPartner`. `OrderService` owns the transition table and publishes `OrderEvent`s. `DeliveryAssignment` picks a partner.

## Class diagram

```mermaid
classDiagram
    class OrderService {
        -orders: Map~String, Order~
        -partners: List~DeliveryPartner~
        -assignment: DeliveryAssignment
        +place(cart, coupon) Order
        +accept(orderId)
        +reject(orderId)
        +cancel(orderId) boolean
        +ready(orderId)
        +pickedUp(orderId)
        +delivered(orderId)
    }
    class Order {
        -id: String
        -restaurantId: String
        -lines: List~OrderLine~
        -totalMinor: long
        -status: OrderStatus
        -partner: DeliveryPartner
        +transition(to) boolean
    }
    class OrderStatus {
        <<enumeration>>
        PLACED
        ACCEPTED
        PREPARING
        READY
        PICKED_UP
        DELIVERED
        CANCELLED
        REJECTED
    }
    class Cart {
        -restaurantId: String
        -lines: List~CartLine~
        +add(item, qty)
        +subtotalMinor() long
    }
    class MenuItem {
        -id: String
        -name: String
        -priceMinor: long
        -available: boolean
    }
    class OrderLine {
        <<record>>
        +itemId: String
        +name: String
        +unitMinor: long
        +qty: int
    }
    class DiscountStrategy {
        <<interface>>
        +discountMinor(subtotalMinor) long
    }
    class PercentOff
    class FlatOff
    class DeliveryAssignment {
        <<interface>>
        +pick(partners, restaurant) Optional~DeliveryPartner~
    }
    class DeliveryPartner {
        -id: String
        -busy: AtomicBoolean
        +tryReserve() boolean
        +release()
    }
    DiscountStrategy <|.. PercentOff
    DiscountStrategy <|.. FlatOff
    Cart "1" *-- "*" CartLine
    CartLine --> MenuItem
    Order "1" *-- "*" OrderLine
    Order --> OrderStatus
    Order --> "0..1" DeliveryPartner
    OrderService "1" o-- "*" Order
    OrderService ..> DeliveryAssignment
    OrderService ..> DiscountStrategy
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Food Ordering System — Class diagram.excalidraw]]
> [[Design a Food Ordering System — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[State]] as a **transition table** — eight states and a dozen legal edges; a `switch` per method would scatter the rules across seven methods. `EnumMap<OrderStatus, Set<OrderStatus>>` keeps them in one place and `transition(to)` is the only mutator ([[Enums with Behaviour]]).
- [[Strategy]] for **discounts** (percent with cap, flat, free delivery) and for **partner assignment** (nearest, least-loaded, batched).
- [[Observer]] for **order events** — customer push, restaurant dashboard, partner app, analytics; the service knows none of them.
- Not used: Builder for orders (the cart *is* the builder), Command (no undo), Factory for discounts (a `Map<String, DiscountStrategy>` keyed by coupon code is enough).

## Key flows

```mermaid
stateDiagram-v2
    [*] --> PLACED : place
    PLACED --> ACCEPTED : restaurant accepts
    PLACED --> REJECTED : restaurant rejects
    PLACED --> CANCELLED : customer cancels
    ACCEPTED --> PREPARING : kitchen starts
    ACCEPTED --> CANCELLED : customer cancels
    PREPARING --> READY : kitchen done, partner assigned
    READY --> PICKED_UP : partner collects
    PICKED_UP --> DELIVERED : handed over
    DELIVERED --> [*]
    CANCELLED --> [*]
    REJECTED --> [*]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Design a Food Ordering System — Key flows.excalidraw]]
> [[Design a Food Ordering System — Key flows.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



```mermaid
sequenceDiagram
    participant C as Customer app
    participant R as Restaurant app
    participant S as OrderService
    participant O as Order (PLACED)
    participant N as Notifier
    par at the same instant
        R->>S: accept(order)
        C->>S: cancel(order)
    end
    S->>O: transition(ACCEPTED)
    O-->>S: true (PLACED to ACCEPTED is legal)
    S->>O: transition(CANCELLED)
    O-->>S: true (ACCEPTED to CANCELLED is legal) or false if PREPARING already
    S->>N: OrderEvent ACCEPTED, then CANCELLED
    N-->>R: order cancelled, stop cooking
    N-->>C: refund issued
```

## API

```java
// snippet
interface OrderApi {
    Order place(Cart cart, String couponCode);        // snapshots lines, applies discount, authorises payment
    void accept(String orderId);                      // restaurant
    void reject(String orderId);                      // restaurant; refunds
    boolean cancel(String orderId);                   // customer; false once PREPARING
    void startPreparing(String orderId);
    void ready(String orderId);                       // assigns a delivery partner
    void pickedUp(String orderId);
    void delivered(String orderId);                   // captures payment, frees the partner
    void subscribe(Consumer<OrderEvent> listener);
}
```

## Concurrency

The contended object is the **order**: accept and cancel race on `PLACED`. `transition(to)` runs under the order's monitor and consults the table, so the two calls serialise and the second sees the first's state — accept-then-cancel yields `CANCELLED` (legal from `ACCEPTED`), cancel-then-accept yields `false` for accept and the restaurant is told. Either order is correct; what matters is that no illegal edge is ever taken and both parties are notified of the final state. **Delivery partners** are reserved with a CAS on an `AtomicBoolean` exactly like a cab driver ([[Atomics & CAS]]). **Menu items** change availability from the restaurant side while customers read — a `volatile boolean`; a line for an item that went unavailable between cart and place is rejected at `place` (validate at the boundary, not continuously). Say: immutable (`OrderLine`, `OrderEvent`), atomic (partner busy flag), locked (order transitions). Events are published outside the order's monitor.

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;

enum OrderStatus { PLACED, ACCEPTED, PREPARING, READY, PICKED_UP, DELIVERED, CANCELLED, REJECTED }
record OrderLine(String itemId, String name, long unitMinor, int qty) { long totalMinor() { return unitMinor * qty; } }
record OrderEvent(String orderId, OrderStatus status) {}

final class MenuItem {
    final String id, name; final long priceMinor; volatile boolean available = true;
    MenuItem(String id, String name, long priceMinor) { this.id = id; this.name = name; this.priceMinor = priceMinor; }
}

interface DiscountStrategy { long discountMinor(long subtotalMinor); }
final class PercentOff implements DiscountStrategy {
    private final int percent; private final long capMinor;
    PercentOff(int percent, long capMinor) { this.percent = percent; this.capMinor = capMinor; }
    @Override public long discountMinor(long subtotal) { return Math.min(capMinor, subtotal * percent / 100); }
}
final class FlatOff implements DiscountStrategy {
    private final long offMinor, minSubtotalMinor;
    FlatOff(long offMinor, long minSubtotalMinor) { this.offMinor = offMinor; this.minSubtotalMinor = minSubtotalMinor; }
    @Override public long discountMinor(long subtotal) { return subtotal >= minSubtotalMinor ? offMinor : 0; }
}

final class Cart {
    final String restaurantId; private final Map<MenuItem, Integer> lines = new LinkedHashMap<>();
    Cart(String restaurantId) { this.restaurantId = restaurantId; }
    Cart add(MenuItem item, int qty) { lines.merge(item, qty, Integer::sum); return this; }
    List<OrderLine> snapshot() {                                             // prices frozen here; menu edits never touch placed orders
        List<OrderLine> out = new ArrayList<>();
        lines.forEach((item, qty) -> { if (!item.available) throw new IllegalStateException(item.name + " unavailable"); out.add(new OrderLine(item.id, item.name, item.priceMinor, qty)); });
        return List.copyOf(out);
    }
}

final class DeliveryPartner {
    final String id; private final AtomicBoolean busy = new AtomicBoolean();
    DeliveryPartner(String id) { this.id = id; }
    boolean tryReserve() { return busy.compareAndSet(false, true); }
    void release() { busy.set(false); }
}
interface DeliveryAssignment { Optional<DeliveryPartner> pick(List<DeliveryPartner> partners, String restaurantId); }

final class Order {
    static final Map<OrderStatus, Set<OrderStatus>> LEGAL = new EnumMap<>(Map.of(
        OrderStatus.PLACED, EnumSet.of(OrderStatus.ACCEPTED, OrderStatus.REJECTED, OrderStatus.CANCELLED),
        OrderStatus.ACCEPTED, EnumSet.of(OrderStatus.PREPARING, OrderStatus.CANCELLED),
        OrderStatus.PREPARING, EnumSet.of(OrderStatus.READY),
        OrderStatus.READY, EnumSet.of(OrderStatus.PICKED_UP),
        OrderStatus.PICKED_UP, EnumSet.of(OrderStatus.DELIVERED),
        OrderStatus.DELIVERED, EnumSet.noneOf(OrderStatus.class),
        OrderStatus.CANCELLED, EnumSet.noneOf(OrderStatus.class),
        OrderStatus.REJECTED, EnumSet.noneOf(OrderStatus.class)));
    final String id, restaurantId; final List<OrderLine> lines; final long subtotalMinor, discountMinor, deliveryMinor;
    private OrderStatus status = OrderStatus.PLACED; private DeliveryPartner partner;
    Order(String id, String restaurantId, List<OrderLine> lines, long discountMinor, long deliveryMinor) {
        this.id = id; this.restaurantId = restaurantId; this.lines = lines;
        this.subtotalMinor = lines.stream().mapToLong(OrderLine::totalMinor).sum(); this.discountMinor = discountMinor; this.deliveryMinor = deliveryMinor;
    }
    long totalMinor() { return subtotalMinor - discountMinor + deliveryMinor; }
    synchronized boolean transition(OrderStatus to) {                        // the only mutator: legal edges live in one table
        if (!LEGAL.get(status).contains(to)) return false;
        status = to; return true;
    }
    synchronized OrderStatus status() { return status; }
    synchronized void partner(DeliveryPartner p) { partner = p; }
    synchronized DeliveryPartner partner() { return partner; }
}

final class OrderService {
    private final Map<String, Order> orders = new ConcurrentHashMap<>();
    private final Map<String, DiscountStrategy> coupons = new ConcurrentHashMap<>();
    private final List<DeliveryPartner> partners = new CopyOnWriteArrayList<>();
    private final List<Consumer<OrderEvent>> listeners = new CopyOnWriteArrayList<>();
    private final DeliveryAssignment assignment; private final long deliveryFeeMinor; private final AtomicInteger seq = new AtomicInteger();
    OrderService(DeliveryAssignment assignment, long deliveryFeeMinor) { this.assignment = assignment; this.deliveryFeeMinor = deliveryFeeMinor; }
    void coupon(String code, DiscountStrategy d) { coupons.put(code, d); }
    void partner(DeliveryPartner p) { partners.add(p); }
    void subscribe(Consumer<OrderEvent> l) { listeners.add(l); }

    Order place(Cart cart, String couponCode) {
        List<OrderLine> lines = cart.snapshot();
        long subtotal = lines.stream().mapToLong(OrderLine::totalMinor).sum();
        long discount = couponCode == null ? 0 : coupons.getOrDefault(couponCode, s -> 0L).discountMinor(subtotal);
        Order o = new Order("O" + seq.incrementAndGet(), cart.restaurantId, lines, discount, deliveryFeeMinor);
        orders.put(o.id, o); publish(o); return o;
    }
    void accept(String id) { move(id, OrderStatus.ACCEPTED); }
    void reject(String id) { move(id, OrderStatus.REJECTED); }
    boolean cancel(String id) { return move(id, OrderStatus.CANCELLED); }
    void startPreparing(String id) { move(id, OrderStatus.PREPARING); }
    void ready(String id) {
        Order o = orders.get(id);
        if (!move(id, OrderStatus.READY)) return;
        for (int i = 0; i < 3; i++) {                                           // reserve a partner with a CAS; retry if someone grabbed ours
            Optional<DeliveryPartner> p = assignment.pick(partners, o.restaurantId);
            if (p.isEmpty()) break;
            if (p.get().tryReserve()) { o.partner(p.get()); break; }
        }
    }
    void pickedUp(String id) { move(id, OrderStatus.PICKED_UP); }
    void delivered(String id) { Order o = orders.get(id); if (move(id, OrderStatus.DELIVERED) && o.partner() != null) o.partner().release(); }

    private boolean move(String id, OrderStatus to) {
        Order o = orders.get(id);
        boolean ok = o.transition(to);                                          // serialised on the order; accept vs cancel resolves here
        if (ok) { publish(o); if (to == OrderStatus.CANCELLED && o.partner() != null) o.partner().release(); }
        return ok;
    }
    private void publish(Order o) { OrderEvent e = new OrderEvent(o.id, o.status()); for (Consumer<OrderEvent> l : listeners) l.accept(e); }
}

class Demo {
    static void run() {
        OrderService s = new OrderService((ps, r) -> ps.stream().findFirst(), 3_000);              // ₹30 delivery fee, in paise
        s.coupon("SAVE10", new PercentOff(10, 2_500)); s.partner(new DeliveryPartner("P1"));
        s.subscribe(e -> System.out.print(e.status() + " "));
        MenuItem dosa = new MenuItem("m1", "Masala Dosa", 12_000), coffee = new MenuItem("m2", "Filter Coffee", 4_000);
        Order o = s.place(new Cart("dosa-corner").add(dosa, 2).add(coffee, 1), "SAVE10");         // 28000 - min(2500, 2800) + 3000
        s.accept(o.id); s.startPreparing(o.id);
        boolean cancelled = s.cancel(o.id);                                                          // false: PREPARING has no edge to CANCELLED
        s.ready(o.id); s.pickedUp(o.id); s.delivered(o.id);
        System.out.println("| " + o.totalMinor() + " " + cancelled + " " + o.partner().id);     // PLACED ACCEPTED PREPARING READY PICKED_UP DELIVERED | 28500 false P1
    }
}
```

## Extensions & follow-ups

- **Payment port**: `authorize` at place, `capture` at delivered, `refund` on cancel/reject — each keyed by the order id for idempotency; failures move the order to a `PAYMENT_FAILED` state (one more row in the table).
- **Partner assignment timing**: a config flag chooses accept vs ready; the table gains no edge — only *when* `ready`'s loop runs changes.
- **Scheduled orders**: a `scheduledFor` instant and a scheduler that places them; the state machine is identical.
- **Multi-restaurant cart**: one `Order` per restaurant from one checkout; a `Checkout` aggregate groups them for payment.
- **Batching deliveries**: an assignment strategy that gives a partner two nearby orders; the partner's `busy` becomes a capacity counter.
- **Cancellation fees**: a `CancellationPolicy` strategy keyed on the state at cancel time.

> [!question] What changes if…
> …the restaurant must respond within two minutes or the order auto-rejects? (A deadline on `PLACED` orders and a scheduler that calls `reject` — `transition` already refuses if the restaurant accepted first; nothing in the model changes.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Transition table in an `EnumMap` | every rule in one place, trivially testable | state-specific behaviour (what *happens* on entry) lives in the service, not the state |
| Snapshot lines at placement | menu edits never change open orders | duplicated price data; by design |
| CAS-reserved partners | no lock across the partner pool | retries when contention is high |
| Monitor per order | accept vs cancel is deterministic | a hot order serialises its three actors (fine) |

## Red flags to avoid

> [!warning] What loses points here
> - Order status as a free-form `String`, or seven setters each checking its own precondition.
> - Order lines pointing at live `MenuItem` objects (a price edit retroactively changes totals).
> - Money as `double`.
> - Cancelling a `PREPARING` order without a policy ("the kitchen already started").
> - Assigning a partner by setting `busy = true` after checking it.
> - Notifications from inside `synchronized`.

## Interview script

- **Minute 0–4**: "One restaurant per cart; place snapshots prices; coupon via strategy; lifecycle placed→accepted→preparing→ready→picked up→delivered with reject/cancel early; partner assigned at ready; events for three apps; payments behind a port."
- **Minute 5–14**: nouns; `Order` with a transition table; `Cart` as the builder; `DiscountStrategy`, `DeliveryAssignment`; `OrderService` publishing events; justify State-as-table, Strategy, Observer.
- **Minute 15–19**: the API; ask about cancellation windows and assignment timing.
- **Minute 20–24**: concurrency — "accept vs cancel serialise on the order's monitor through the table; partners reserved by CAS; menu availability validated at place."
- **Minute 25–40**: code the `LEGAL` table, `transition`, `place`, `ready` with the reservation loop.
- **Minute 41–45**: payment states, scheduled orders, batching, cancellation fees.

## Related

### Patterns
- [[State]] — the transition table · [[Strategy]] — discounts and assignment · [[Observer]] — order events · [[Enums with Behaviour]] — tables keyed by enum

### Concurrency
- [[Atomics & CAS]] — partner reservation · [[Thread-Safe Class Design]] — the order monitor

### Similar problems
- [[Design a Cab Booking System]] — the same reservation shape for drivers
- [[Design BookMyShow]] — holds with expiry
- [[Design a Notification System]] — what the observers do with the events
- [[Design a Vending Machine]] — a smaller state machine

### Framework
- [[45-Minute LLD Framework]] · [[Clarifying Questions Bank]] — the booking family

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write the `LEGAL` table and `transition` from memory, then walk through accept-vs-cancel in both orders and say what each party is told.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] When would you switch from an enum transition table to State *classes* with `onEnter` behaviour?
- [ ] If the order lives in Postgres, how does `transition` become a single conditional `UPDATE`, and where does the event get published (outbox)?
