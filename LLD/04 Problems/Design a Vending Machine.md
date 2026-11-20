---
title: Design a Vending Machine
type: problem
category: State Machines
tier: core
week: 2
patterns: [State]
tags: [problem, lld, state-machines]
aliases: [Vending Machine LLD]
summary: "The canonical State-pattern problem: Idle → HasMoney → Dispensing as explicit state classes that own the legal transitions, with coin and product inventories kept out of the states and inside the machine."
related: ["[[State]]", "[[Enums with Behaviour]]", "[[Design an ATM]]", "[[Design a Parking Lot]]", "[[Concurrency in LLD Interviews]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Design a Vending Machine

> [!abstract] In one sentence
> A `VendingMachine` delegates every button press to its current `VendingState`; each state class answers "what does this action mean right now" and hands back the next state, so the `if (state == IDLE && ...)` ladder never exists.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> The user has inserted ₹20, selects a ₹15 item, and the dispensing motor jams. Which state are you in, who owns the ₹20 now, and which single method decides whether the money is refunded?

## Requirements

**Functional**

1. Products sit in slots with a code, price and count.
2. The user inserts coins/notes of fixed denominations; the machine tracks the running balance.
3. The user selects a product by code; if balance ≥ price and stock > 0 the machine dispenses and returns change.
4. The user can cancel at any point before dispensing and get a full refund.
5. Insufficient balance or sold-out product gives a clear message and keeps the money inserted.
6. Change is returned in the fewest coins the machine actually has; if exact change is impossible, refuse the sale before dispensing.
7. An operator can restock products and coins.

**Non-functional**: every action is valid in every state (no "undefined" button press — each state answers it, even if the answer is "ignored"); the machine must never dispense without being paid, nor keep money without dispensing.

**Out of scope**: card/UPI payment (mention a `PaymentMethod` seam), telemetry, multiple machines, physical hardware drivers.

## Clarifying questions

| Ask | Assume |
|---|---|
| Which denominations? | Coins ₹1, ₹2, ₹5, ₹10; notes ₹20, ₹50 — an enum with a value. |
| Can the user insert more after selecting? | Yes: selection with insufficient balance stays in HasMoney and prompts. |
| Does the machine need to give exact change? | Yes; if it cannot, refuse the sale and refund. |
| One product per transaction? | Yes; multi-item carts are an extension. |
| Concurrent users? | One physical panel, so one actor at a time — but say what you would lock if two threads could call it. |
| Does the operator interact through the same states? | Restocking is allowed only in Idle. |

## Entities & relationships

Nouns: *machine, state, product, slot, coin, balance, inventory, change*. The `VendingMachine` is the context: it *has* an `Inventory` (slot code → product and count), a `CoinInventory` (denomination → count), a running balance and the current `VendingState`. States are stateless singletons where possible (`IdleState` needs nothing) and carry transaction data only when they must (`HasMoneyState` could carry the selected code, but simpler is to keep balance on the machine and let states read it). `Product` is a record. Change-making is a function over the coin inventory, not a state concern.

## Class diagram

```mermaid
classDiagram
    class VendingMachine {
        -VendingState state
        -int balancePaise
        +insert(Coin)
        +select(String code)
        +cancel()
    }
    class VendingState {
        <<interface>>
        +insert(VendingMachine, Coin) VendingState
        +select(VendingMachine, String) VendingState
        +cancel(VendingMachine) VendingState
    }
    class IdleState
    class HasMoneyState
    class DispensingState
    class Coin {
        <<enumeration>>
        +int paise
    }
    class Product {
        <<record>>
        +String code
        +int pricePaise
    }
    class Inventory {
        +available(String) boolean
        +take(String) Product
        +restock(Product, int)
    }
    class CoinInventory {
        +add(Coin)
        +makeChange(int) Optional~List~Coin~~
    }
    VendingState <|.. IdleState
    VendingState <|.. HasMoneyState
    VendingState <|.. DispensingState
    VendingMachine --> VendingState
    VendingMachine *-- Inventory
    VendingMachine *-- CoinInventory
    Inventory o-- Product
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Vending Machine — Class diagram.excalidraw]]
> [[Design a Vending Machine — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[State]] — the smell is a `switch (state)` inside every method of `VendingMachine`, with the same three cases repeated and growing each time a state is added (`MAINTENANCE`, `OUT_OF_SERVICE`). With State, adding a state is one new class and zero edits to existing ones. Each state returns the next state rather than mutating the machine, so transitions are visible in one place per state.
- [[Enums with Behaviour]] for `Coin` — the denomination knows its value; no `Map<String,Integer>` lookup.
- A `sealed interface VendingState permits Idle, HasMoney, Dispensing` lets the compiler tell you when you forgot a state in a `switch` — a Java 21 idiom worth saying out loud.
- Not used: [[Strategy]] for payment — say "a `PaymentMethod` seam would sit next to `CoinInventory` if cards arrive", and stop there.

## Key flows

```mermaid
sequenceDiagram
    participant U as User
    participant M as VendingMachine
    participant S as HasMoneyState
    participant I as Inventory
    participant C as CoinInventory
    U->>M: insert(TEN)
    M->>M: balance += 1000, state = HasMoney
    U->>M: select("A1")
    M->>S: select(machine, "A1")
    S->>I: available("A1")?
    S->>C: makeChange(balance - price)
    C-->>S: Optional[coins]
    S->>I: take("A1")
    S-->>M: next = Idle (dispensed, change returned)
    M-->>U: Product + change
```

The ordering inside `select` is the whole design: check stock, then check change **before** taking the product, then take, then reset balance. Reverse any two steps and you can either dispense without payment or keep money without dispensing.

## API

| Method | Returns | Notes |
|---|---|---|
| `insert(Coin coin)` | `void` | Valid in Idle and HasMoney; ignored while Dispensing |
| `select(String code)` | `Optional<Product>` | Empty with a displayed reason on failure |
| `cancel()` | `List<Coin>` | Refunds inserted coins; empty list in Idle |
| `restock(Product p, int n)` | `void` | Only in Idle, else `IllegalStateException` |
| `display()` | `String` | Last message — makes the state machine observable in tests |

## Concurrency

A physical machine has one panel, so the honest answer is "one actor at a time; I would `synchronized` the three public methods and move on". If the interviewer insists on multiple callers (a networked machine), the invariant to protect is *balance and state change together*: make `VendingMachine`'s public methods `synchronized` or guard them with one `ReentrantLock` ([[ReentrantLock & Conditions]]). Inventory counts are then touched only under that lock, so they need no atomics. Say it in the words of [[Concurrency in LLD Interviews]]: one coarse lock is correct here and the throughput argument for finer locks does not exist at one transaction per few seconds.

## Java implementation

```java
import java.util.*;

enum Coin {
    ONE(100), TWO(200), FIVE(500), TEN(1000), TWENTY(2000);
    final int paise;
    Coin(int paise) { this.paise = paise; }
}

record Product(String code, String name, int pricePaise) {}

final class Inventory {
    private final Map<String, Product> products = new HashMap<>();
    private final Map<String, Integer> counts = new HashMap<>();
    void restock(Product p, int n) { products.put(p.code(), p); counts.merge(p.code(), n, Integer::sum); }
    Optional<Product> available(String code) {
        return counts.getOrDefault(code, 0) > 0 ? Optional.of(products.get(code)) : Optional.empty();
    }
    Product take(String code) { counts.merge(code, -1, Integer::sum); return products.get(code); }
}

final class CoinInventory {
    private final Map<Coin, Integer> counts = new EnumMap<>(Coin.class);
    void add(Coin c) { counts.merge(c, 1, Integer::sum); }
    /** Greedy over descending denominations, bounded by what we hold; empty if exact change is impossible. */
    Optional<List<Coin>> makeChange(int paise) {
        List<Coin> change = new ArrayList<>();
        Coin[] desc = Coin.values(); Arrays.sort(desc, Comparator.comparingInt((Coin c) -> c.paise).reversed());
        Map<Coin, Integer> tentative = new EnumMap<>(counts);
        for (Coin c : desc)
            while (paise >= c.paise && tentative.getOrDefault(c, 0) > 0) { change.add(c); paise -= c.paise; tentative.merge(c, -1, Integer::sum); }
        if (paise != 0) return Optional.empty();
        counts.putAll(tentative);                      // commit only when exact change exists
        return Optional.of(change);
    }
}

sealed interface VendingState permits IdleState, HasMoneyState, DispensingState {
    default VendingState insert(VendingMachine m, Coin c) { m.show("Not accepting coins now"); return this; }
    default VendingState select(VendingMachine m, String code) { m.show("Insert money first"); return this; }
    default VendingState cancel(VendingMachine m) { m.show("Nothing to cancel"); return this; }
}

final class IdleState implements VendingState {
    public VendingState insert(VendingMachine m, Coin c) { m.credit(c); return new HasMoneyState(); }
}

final class HasMoneyState implements VendingState {
    public VendingState insert(VendingMachine m, Coin c) { m.credit(c); return this; }
    public VendingState select(VendingMachine m, String code) {
        Optional<Product> p = m.inventory().available(code);
        if (p.isEmpty()) { m.show("Sold out: " + code); return this; }
        int due = m.balance() - p.get().pricePaise();
        if (due < 0) { m.show("Insert " + (-due) + " more"); return this; }
        Optional<List<Coin>> change = m.coins().makeChange(due);     // check change BEFORE taking the product
        if (change.isEmpty()) { m.show("Exact change unavailable"); return this; }
        return new DispensingState(m.inventory().take(code), change.get());
    }
    public VendingState cancel(VendingMachine m) { m.refund(); return new IdleState(); }
}

final class DispensingState implements VendingState {
    private final Product product; private final List<Coin> change;
    DispensingState(Product product, List<Coin> change) { this.product = product; this.change = change; }
    VendingState finish(VendingMachine m) {            // called by the motor callback
        m.dispensed(product, change); return new IdleState();
    }
}

final class VendingMachine {
    private VendingState state = new IdleState();
    private final Inventory inventory = new Inventory();
    private final CoinInventory coins = new CoinInventory();
    private final Deque<Coin> inserted = new ArrayDeque<>();
    private int balance; private String display = "";

    synchronized void insert(Coin c) { state = state.insert(this, c); }
    synchronized void select(String code) {
        state = state.select(this, code);
        if (state instanceof DispensingState d) state = d.finish(this);   // motor is synchronous here
    }
    synchronized void cancel() { state = state.cancel(this); }
    synchronized void restock(Product p, int n) {
        if (!(state instanceof IdleState)) throw new IllegalStateException("Busy");
        inventory.restock(p, n);
    }
    void credit(Coin c) { inserted.push(c); coins.add(c); balance += c.paise; show("Balance " + balance); }
    void refund() { show("Refunded " + balance); inserted.clear(); balance = 0; }   // coins already in CoinInventory; simplified
    void dispensed(Product p, List<Coin> change) { balance = 0; inserted.clear(); show("Enjoy " + p.name() + ", change " + change); }
    void show(String msg) { display = msg; }
    Inventory inventory() { return inventory; }  CoinInventory coins() { return coins; }
    int balance() { return balance; }  String display() { return display; }
}
```

**Time** O(denominations) per select · **Space** O(products + denominations)

## Extensions & follow-ups

- **Card / UPI**: a `PaymentMethod` interface; `HasMoneyState` becomes `PaidState` holding a `PaymentAuthorization` instead of coins, and refund becomes a reversal call.
- **Maintenance / OutOfService states**: one new class each; `insert` returns the coin, `select` shows "out of service". Nothing else changes — this is the sentence that proves State earned its place.
- **Multi-item cart**: `HasMoneyState` accumulates selections; dispensing becomes a loop with partial-failure handling.
- **Telemetry**: wrap `VendingMachine` in an [[Observer]]-emitting decorator (`StockLow`, `SaleCompleted`).

> [!question] Spot the bug
> `refund()` above clears `inserted` but does not remove those coins from `CoinInventory`. Where should the refund coins come from, and why did the design put inserted coins into the inventory on insert at all? (Answer: keep inserted coins in an escrow deque until the sale completes; move them into inventory only in `dispensed`.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| States return the next state | Transitions readable per state, machine stays dumb | Slight allocation per transition (irrelevant here) |
| Balance lives on the machine, not the state | States stay stateless, easy to test | A state can read a balance it did not produce |
| Default methods on the sealed interface | Each state overrides only what it accepts | A forgotten override silently "ignores" instead of failing |
| Greedy change-making | Four lines | Fails for coin systems where greedy is not optimal (not INR) |

## Red flags to avoid

> [!warning] What loses points here
> - An enum `State { IDLE, HAS_MONEY }` plus `switch` in every method — that is the problem State solves; it is fine for two states, not for five.
> - Taking the product before confirming change; dispensing before confirming payment.
> - Putting inventory maps inside the state classes — states should be swappable without moving data.
> - Not being able to say what "cancel" does in each state.

## Interview script

- **Minute 0–4**: confirm denominations, exact-change rule, single transaction, operator restock, no cards. Say "I will model this as a state machine with explicit state classes."
- **Minute 5–8**: nouns; separate *context data* (balance, inventories) from *behaviour that varies by state*.
- **Minute 9–15**: draw the state diagram first (Idle → HasMoney → Dispensing → Idle, Cancel edges), then the class diagram; one sentence on why State beats a switch.
- **Minute 16–20**: API table; show that `cancel()` returns coins and `select()` returns `Optional<Product>`.
- **Minute 21–24**: concurrency: one coarse lock, say why finer locks buy nothing here.
- **Minute 25–40**: code `VendingState`, `HasMoneyState.select` with its ordering, and `CoinInventory.makeChange`.
- **Minute 41–45**: offer Maintenance state and card payment as extensions; name the escrow bug and fix it.

## Related

### Patterns
- [[State]] — the pattern this problem teaches · [[Enums with Behaviour]] — `Coin` · [[Strategy]] — the payment seam you mention but do not build

### Concurrency
- [[Concurrency in LLD Interviews]] · [[ReentrantLock & Conditions]] · [[synchronized & Intrinsic Locks]]

### Similar problems
- [[Design an ATM]] — the same skeleton plus Chain of Responsibility for cash
- [[Design a Parking Lot]] — same week; a case where State is *not* worth it
- [[Design an Elevator System]] — State plus a scheduling Strategy

### Framework
- [[45-Minute LLD Framework]] · [[Class Diagram Cheat Sheet]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `HasMoneyState.select` from memory. Then list the three checks in order and explain what breaks if you swap any two.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Should `DispensingState` exist at all when the motor is synchronous, or only once dispensing is asynchronous?
- [ ]
