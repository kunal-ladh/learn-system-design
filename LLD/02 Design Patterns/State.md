---
title: State
type: pattern
category: Behavioral
tier: core
tags: [pattern, behavioral, core]
aliases: [State pattern, State machine, Finite state machine in OOP]
summary: "State moves 'what does this action do right now' out of if/switch ladders on a status field into one object per state, each implementing every action and returning the next state — so an illegal action in a given state is a single method that refuses, transitions live in one place per state, and adding a state is a new class; the enum-with-transition-table is the first implementation and State objects are the upgrade once states need data or behaviour of their own."
related: ["[[Design Patterns Overview]]", "[[Strategy]]", "[[Enums with Behaviour]]", "[[UML & Mermaid Class Diagrams]]", "[[Design a Vending Machine]]", "[[Design an ATM]]", "[[Design an Elevator System]]", "[[Design a Food Ordering System]]"]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# State

> [!abstract] In one sentence
> Give each state of an entity its own class implementing the same action interface (`insertCoin`, `select`, `cancel`), let the context delegate every action to its current state object and let that object return the next state — so the state diagram becomes code one class per state, illegal actions are explicit refusals rather than forgotten branches, and the context never contains a `switch (status)`.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A vending machine has `IDLE`, `HAS_MONEY`, `DISPENSING`, `OUT_OF_SERVICE` and five actions. In the ladder version, how many `if (state == …)` checks exist across the five action methods, and which one is most likely to be missing? Then: what single sentence tells you whether an enum table or State objects is the right size?

## Intent

Allow an object to alter its behaviour when its internal state changes; the object appears to change its class.

## Problem it solves (the smell)

Every action method starts with a ladder: `if (state == IDLE) {...} else if (state == HAS_MONEY) {...}`; the same five states are checked in five methods; a new state means editing all five and nobody remembers the `cancel`-while-`DISPENSING` branch. Transitions are scattered assignments `state = …` in the middle of business logic, so the state diagram and the code drift apart. State turns the matrix (states × actions) inside out: one class per state holds its row.

## Structure

```mermaid
classDiagram
    class MachineState {
        <<interface>>
        +insertCoin(ctx, paise) MachineState
        +select(ctx, productId) MachineState
        +cancel(ctx) MachineState
    }
    class Idle
    class HasMoney
    class OutOfService
    class VendingMachine {
        -state: MachineState
        -balancePaise: long
        -inventory: Inventory
        +insertCoin(paise)
        +select(productId)
        +cancel()
    }
    MachineState <|.. Idle
    MachineState <|.. HasMoney
    MachineState <|.. OutOfService
    VendingMachine o-- MachineState : current
    Idle ..> HasMoney : returns
    HasMoney ..> Idle : returns
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[State — Structure.excalidraw]]
> [[State — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Context** (the entity; holds the current state and the data), **State** (the interface with every action), **ConcreteState** (one per state; stateless if the data lives on the context, so each can be a singleton or an enum constant).

## Java implementation

```java
import java.util.*;

record Product(String id, long pricePaise) {}

final class Inventory {
    private final Map<String, Product> products = new HashMap<>();
    private final Map<String, Integer> stock = new HashMap<>();
    void add(Product p, int qty) { products.put(p.id(), p); stock.merge(p.id(), qty, Integer::sum); }
    Optional<Product> available(String id) { return stock.getOrDefault(id, 0) > 0 ? Optional.ofNullable(products.get(id)) : Optional.empty(); }
    void take(String id) { stock.merge(id, -1, Integer::sum); }
}

interface MachineState {                                           // every action, every state: no forgotten branch
    MachineState insertCoin(VendingMachine m, long paise);
    MachineState select(VendingMachine m, String productId);
    MachineState cancel(VendingMachine m);
}

enum States implements MachineState {                              // stateless states: enum constants, one row each
    IDLE {
        public MachineState insertCoin(VendingMachine m, long paise) { m.credit(paise); return HAS_MONEY; }
        public MachineState select(VendingMachine m, String id) { m.say("insert money first"); return this; }
        public MachineState cancel(VendingMachine m) { return this; }
    },
    HAS_MONEY {
        public MachineState insertCoin(VendingMachine m, long paise) { m.credit(paise); return this; }
        public MachineState select(VendingMachine m, String id) {
            Optional<Product> p = m.inventory().available(id);
            if (p.isEmpty()) { m.say("out of stock"); return this; }
            if (m.balance() < p.get().pricePaise()) { m.say("need " + (p.get().pricePaise() - m.balance()) + " more"); return this; }
            m.dispense(p.get());                                      // the transition's side effects live with the transition
            return IDLE;
        }
        public MachineState cancel(VendingMachine m) { m.refund(); return IDLE; }
    },
    OUT_OF_SERVICE {
        public MachineState insertCoin(VendingMachine m, long paise) { m.say("out of service"); return this; }
        public MachineState select(VendingMachine m, String id) { m.say("out of service"); return this; }
        public MachineState cancel(VendingMachine m) { return this; }
    }
}

final class VendingMachine {                                       // the context: data + delegation, no switch anywhere
    private MachineState state = States.IDLE;
    private long balancePaise;
    private final Inventory inventory;
    private final List<String> output = new ArrayList<>();
    VendingMachine(Inventory inventory) { this.inventory = inventory; }

    public synchronized void insertCoin(long paise) { state = state.insertCoin(this, paise); }
    public synchronized void select(String id) { state = state.select(this, id); }
    public synchronized void cancel() { state = state.cancel(this); }

    void credit(long paise) { balancePaise += paise; }
    void refund() { say("refund " + balancePaise); balancePaise = 0; }
    void dispense(Product p) { inventory.take(p.id()); balancePaise -= p.pricePaise(); say("dispensed " + p.id()); if (balancePaise > 0) refund(); }
    void say(String s) { output.add(s); }
    long balance() { return balancePaise; }
    Inventory inventory() { return inventory; }
    MachineState state() { return state; }
    List<String> output() { return output; }
}

class Demo {
    static void run() {
        Inventory inv = new Inventory(); inv.add(new Product("cola", 2500), 1);
        VendingMachine m = new VendingMachine(inv);
        m.select("cola"); m.insertCoin(2000); m.select("cola"); m.insertCoin(1000); m.select("cola"); m.select("cola");
        System.out.println(m.output());   // [insert money first, need 500 more, dispensed cola, refund 500, insert money first]
        System.out.println(m.state());    // IDLE
    }
}
```

When a state needs its own data (a `DISPENSING` state tracking which product and a timeout; a `RESERVED` spot with an expiry), the enum constants stop being enough and each state becomes a class with fields, created at transition time (`return new Dispensing(product, clock.instant())`). That is the signal for the upgrade.

## A real example from fintech/backend

An order or a loan application is the fintech State machine: `CREATED → KYC_PENDING → APPROVED → DISBURSED → CLOSED` with `REJECTED` and `CANCELLED` branches, where `approve()` in `KYC_PENDING` checks documents and `approve()` in `DISBURSED` is illegal. With State objects, the maker-checker rule, the audit event and the notification live inside the transition that causes them, and the status column is the state's name. A workflow engine is the persisted, distributed version of the same idea.

> [!example] Where Spring and the JDK use it
> Spring Statemachine is the pattern as a library (states, events, guards, actions); `Thread.State` is the enum view of a JDK state machine whose transitions are inside the VM; `java.util.concurrent.FutureTask` tracks `NEW → COMPLETING → NORMAL/EXCEPTIONAL/CANCELLED` with CAS transitions; Kafka's consumer group coordinator runs an explicit member state machine.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Transitions and their side effects in one place per state | More classes; the flow is spread across them (draw the diagram) |
| Illegal actions are explicit, not forgotten | States that need shared data must reach the context's package-private API |
| Adding a state is additive | Adding an *action* touches every state (the matrix's other axis) |
| Matches the state diagram the interviewer draws | Over-kill for two states or a status with no behaviour |

## Related patterns and how to tell them apart

- [[Strategy]] — same structure; the client picks a strategy and it stays, while the state object replaces itself as events arrive.
- [[Enums with Behaviour]] — the enum table is State's small form; promote when states carry data.
- [[Observer]] — transitions are where domain events are published.
- [[Command]] — actions arriving as commands are fed to the state machine; undo of a transition is a reverse command, not a state concern.
- [[Memento]] — snapshotting the context for rollback.

## LLD problems that use it

**In the design:** [[Design a Vending Machine]] (the canonical one — sealed state objects for idle, has-money, dispensing), [[Design an ATM]] (session states that carry the card and the PIN attempts), [[Design Tic Tac Toe]] (a status enum with one rule), [[Design BookMyShow]] (booking lifecycle), [[Design an Elevator System]] (car states), [[Design a Cab Booking System]] (trip states; the driver's status flips by CAS), [[Design a Food Ordering System]] (a transition table in an `EnumMap`), [[Design a Hotel Booking System]] (reservation transitions), [[Design a Library Management System]] (copy status), [[Design Chess]] (game status, lightly).

**Deliberately left out:** [[Design a Parking Lot]] (a spot is a CAS-guarded reference, not two classes), [[Design Snake and Ladder]] (a boolean and a winner), [[Design Splitwise]] (expenses have no lifecycle), [[Design a Stock Exchange]] (an order status enum is enough), [[Design a Job Scheduler]] (three flags). The recurring judgement: enum with guarded transitions when states carry no data or behaviour, state classes when they do.

## Interview script

"The machine has four states and five actions, so instead of five methods each with a four-way ladder I give each state a class implementing all five; the machine delegates and stores whatever the state returns. `select` in `IDLE` refuses; in `HAS_MONEY` it checks stock and balance, dispenses and returns `IDLE`. Because my states carry no data, they are enum constants — if `DISPENSING` needs a product and a timer, it becomes a class. The state diagram on the board is the code, one class per box." When asked about concurrency: "actions are serialised on the machine; the state object is stateless, so it is safe to share."

## Spot the misuse

```java
// snippet — the ladder is back, and the transition is in the wrong place
class Order {
    String status;
    void ship() {
        if (status.equals("PAID") || status.equals("PACKED")) {          // ladder on strings
            status = "SHIPPED";
            if (status.equals("SHIPPED") && customer.isPremium()) notify();   // business branch after the transition
        } else if (status.equals("SHIPPED")) { /* ignore */ }
        // CANCELLED? REFUNDED? nothing happens, silently
    }
}
```

> [!example]- The fix
> An `OrderState` interface with `ship(order)` implemented by every state — `Paid`/`Packed` transition and publish `OrderShipped`, `Shipped` is idempotent, `Cancelled` throws `InvalidTransitionException`; the premium notification is an Observer of the event, not a branch in the transition.

## Related

### Prerequisites
- [[Enums with Behaviour]] — the small form
- [[UML & Mermaid Class Diagrams]] — the state diagram the classes implement

### Builds on this
- [[Strategy]], [[Observer]], [[Command]], [[Memento]] — the neighbours above
- [[Exceptions Design]] — refusing an illegal action: result or exception?

### Problems that use it
- [[Design a Vending Machine]] · [[Design an ATM]] · [[Design an Elevator System]] · [[Design a Food Ordering System]]

## Personal understanding

> [!question] Explain it without the note
> Draw the vending machine's state diagram, then write the `HAS_MONEY` state from memory; check that every action has an answer.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can draw the structure and map it to a state diagram
- [ ] I can name when NOT to use it (two states, no per-state behaviour)
- [ ] I can write the enum form and explain when to upgrade to classes
- [ ] I can tell it from Strategy to a colleague

## Open questions
- [ ] Where do guards that need external data (payment gateway response) live — inside the state's method, or in the context before delegating?
- [ ] How do you persist a State-pattern entity: the state's name as a column, and who rebuilds the object on load?
