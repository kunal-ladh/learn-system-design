---
title: Law of Demeter & Tell Don't Ask
type: concept
category: Foundations
tags: [concept, foundations, principles]
aliases: [Law of Demeter, LoD, Tell Don't Ask, Train wrecks, Feature envy]
summary: "Law of Demeter: a method talks only to its own fields, its parameters, objects it creates and its class's methods — never to the result of a result (a.getB().getC().doIt()) — and Tell Don't Ask: instead of pulling state out of an object to decide what to do with it, tell the object what you want and let it decide; together they move behaviour next to the data it needs, kill train-wreck navigation chains, and make the owner of a rule the only class that can break it."
related: ["[[Cohesion & Coupling]]", "[[Single Responsibility Principle]]", "[[Immutability & Value Objects]]", "[[Object Modelling from Requirements]]", "[[Design an ATM]]", "[[Design Splitwise]]"]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Law of Demeter & Tell Don't Ask

> [!abstract] In one sentence
> Talk to your immediate collaborators and tell them what you need done — `account.withdraw(amount)` rather than `if (account.getBalance().getPaise() >= amount) account.setBalance(...)` — because every `getX().getY()` chain couples you to the shape of two other classes and every "ask, decide, set" sequence copies a rule out of the object that owns the data into every caller that touches it.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `if (order.getCustomer().getWallet().getBalance() >= order.getTotal()) { order.getCustomer().getWallet().setBalance(...); order.setStatus(PAID); }` — count the classes this one line knows about, then rewrite it as two method calls. Which class gains a method, and which rule does it now protect?

## Definition

- **Law of Demeter** (for a method `m` of class `C`): `m` may call methods on (1) `C` itself, (2) `m`'s parameters, (3) objects `m` creates, (4) `C`'s fields (direct components). It may *not* call methods on objects returned by those calls — "only one dot", informally. Chains over **values** (`order.total().paise()`) and fluent builders/streams are exempt: the law is about objects with identity and state, not about data.
- **Tell, Don't Ask**: a caller should not query an object's state in order to make a decision that belongs to the object. `account.withdraw(amount)` returns a result; the caller does not inspect the balance, decide, and `setBalance`. The object that owns the data owns the rule.
- **Train wreck** — `a.getB().getC().getD().doIt()`: the shape of `B`, `C` and `D` is now part of the caller's contract; any refactor of the middle classes breaks it.
- **Feature envy** — a method that uses another object's getters more than its own fields; the fix is "move method" to the envied class.

## Problem solved

Train wrecks make the caller depend on three classes' internals, so changing how a customer holds a wallet means touching every payment path. Ask-decide-set copies invariants ("balance never negative", "status moves only from `HELD` to `PAID`") into each caller, where one of them will get it wrong, and it creates check-then-act races that a single method on the owner can guard with a lock or a CAS ([[Thread-Safe Class Design]]). In an LLD round, both show up as anaemic classes — all getters and setters — with a service that does everything; interviewers read that as "no object model".

## How it works

```mermaid
flowchart TD
    a["caller wants: pay the order"] --> ask{"ask-decide-set<br/>or tell?"}
    ask -->|"ask"| chain["order.getCustomer().getWallet().getBalance()"]
    chain --> dec["caller compares, computes,<br/>calls setBalance / setStatus"]
    dec --> dup["the rule now lives in every caller;<br/>check-then-act race"]
    ask -->|"tell"| tell["order.pay(wallet) or<br/>wallet.pay(order.total())"]
    tell --> own["the owner enforces the invariant once,<br/>can lock, returns a result"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Law of Demeter & Tell Don't Ask — How it works.excalidraw]]
> [[Law of Demeter & Tell Don't Ask — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

```java
import java.util.*;

record Money(long paise) {
    boolean atLeast(Money o) { return paise >= o.paise; }
    Money minus(Money o) { return new Money(paise - o.paise); }
    Money plus(Money o) { return new Money(paise + o.paise); }
}

sealed interface PaymentResult permits PaymentResult.Paid, PaymentResult.Insufficient {
    record Paid(Money remaining) implements PaymentResult {}
    record Insufficient(Money balance, Money needed) implements PaymentResult {}
}

final class Wallet {
    private Money balance;
    Wallet(Money opening) { this.balance = opening; }

    synchronized PaymentResult pay(Money amount) {              // tell: the wallet decides and guards its own invariant
        if (!balance.atLeast(amount)) return new PaymentResult.Insufficient(balance, amount);
        balance = balance.minus(amount);
        return new PaymentResult.Paid(balance);
    }
    Money balance() { return balance; }                          // a read for display is fine; a read to decide is not
}

enum OrderStatus { PLACED, PAID }

final class Order {
    private final String id;
    private final Money total;
    private OrderStatus status = OrderStatus.PLACED;
    Order(String id, Money total) { this.id = id; this.total = total; }

    PaymentResult pay(Wallet wallet) {                           // Demeter: talks to its field (total) and its parameter (wallet)
        if (status == OrderStatus.PAID) throw new IllegalStateException("already paid");
        PaymentResult r = wallet.pay(total);
        if (r instanceof PaymentResult.Paid) status = OrderStatus.PAID;
        return r;
    }
    OrderStatus status() { return status; }
}

final class CheckoutService {
    PaymentResult checkout(Order order, Wallet wallet) {
        return order.pay(wallet);                                // one dot, one tell; the service orchestrates only
    }
}

class Demo {
    static void run() {
        Order o = new Order("o1", new Money(50_000));
        Wallet w = new Wallet(new Money(80_000));
        System.out.println(new CheckoutService().checkout(o, w)); // Paid[remaining=Money[paise=30000]]
        System.out.println(o.status());                          // PAID
        System.out.println(new CheckoutService().checkout(new Order("o2", new Money(50_000)), w));   // Insufficient[...]
    }
}
```

## Before/after refactor

> [!example] Before: a train wreck and an ask-decide-set in the service
> ```java
> // snippet
> class CheckoutService {
>     void checkout(Order order) {
>         Wallet w = order.getCustomer().getWallet();                       // knows Customer and Wallet internals
>         if (w.getBalance().getPaise() >= order.getTotal().getPaise()) {   // the "enough money" rule, copied here
>             w.setBalance(new Money(w.getBalance().getPaise() - order.getTotal().getPaise()));   // race: two checkouts both pass the check
>             order.setStatus(OrderStatus.PAID);
>         } else throw new RuntimeException("insufficient");
>     }
> }
> ```
> After: `wallet.pay(amount)` owns the rule and the lock; `order.pay(wallet)` owns the status transition; the service makes one call and returns the result.

## Class diagram

```mermaid
classDiagram
    class CheckoutService {
        +checkout(Order, Wallet) PaymentResult
    }
    class Order {
        -total: Money
        -status: OrderStatus
        +pay(Wallet) PaymentResult
    }
    class Wallet {
        -balance: Money
        +pay(Money) PaymentResult
    }
    class PaymentResult {
        <<sealed interface>>
    }
    CheckoutService ..> Order : tells
    Order ..> Wallet : tells
    Wallet ..> PaymentResult : returns
    Order ..> PaymentResult : returns
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Law of Demeter & Tell Don't Ask — Class diagram.excalidraw]]
> [[Law of Demeter & Tell Don't Ask — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Apply whenever a caller reads state to make a decision the owner could make, and whenever a chain crosses two objects with state. Do not apply to value objects (`order.total().paise()` is reading data, not navigating identity), to fluent APIs and streams (one object, chained returns of itself), or to simple reads for display and serialisation (a DTO mapper legitimately asks). Do not create a method on an entity for every caller's whim either — if `Order` grows `payWithWalletAndNotifyAndLog`, the service was the right home for the orchestration and the entity should own only the rule.

## Smells it fixes

- Getter chains three deep; `set` calls on another object's fields after a `get`.
- Anaemic domain: classes with only getters/setters and a service with all the logic.
- Duplicated invariant checks across callers.
- Check-then-act races on shared state.
- Feature envy: a method with more foreign getters than own fields.

## Interview script

"The wallet owns the balance, so `withdraw`/`pay` lives on it and returns a result; the order owns its status, so `pay` on the order moves it; the service tells both and never navigates `order.customer.wallet`. That keeps the 'enough funds' rule in one place and lets the wallet guard it with one lock — tell, don't ask."

## Spot the violation

```java
// snippet — an ATM dispense flow written as questions
void dispense(Atm atm, long amount) {
    if (atm.getCashBox().getNotes(2000).getCount() * 2000 >= amount) {        // chain + the dispensing rule outside the cash box
        atm.getCashBox().getNotes(2000).setCount(atm.getCashBox().getNotes(2000).getCount() - (int) (amount / 2000));
    }
    atm.getSession().getAccount().setBalance(atm.getSession().getAccount().getBalance() - amount);   // two chains, no guard
}
```

> [!example]- The fix
> `cashBox.dispense(amount)` returns the notes or a `CannotDispense` result (the denomination logic is a chain of responsibility inside the box); `account.withdraw(amount)` guards the balance; the ATM state object calls both and transitions. See [[Design an ATM]].

## Related

### Prerequisites
- [[Cohesion & Coupling]] — navigation chains as content coupling
- [[Immutability & Value Objects]] — why chains over values are exempt

### Builds on this
- [[Single Responsibility Principle]] — the owner of data owns the rule
- [[Object Modelling from Requirements]] — homing verbs on the class whose data they change

### Problems that use it
- [[Design an ATM]] — cash box and account as rule owners
- [[Design Splitwise]] — balances updated by telling the group, not by editing maps from outside

## Personal understanding

> [!question] Explain it without the note
> Find one `a.getB().getC()` chain in code you wrote recently; rewrite the caller as a single tell and say which class gained the method.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can list the four things a method may talk to under Demeter
- [ ] I can name when NOT to apply it (values, fluent APIs, DTO mapping)
- [ ] I can convert an ask-decide-set into a tell that returns a result
- [ ] I can explain why tell-don't-ask removes a check-then-act race

## Open questions
- [ ] When the decision needs data from two objects (a transfer between wallets), who is told — a domain service, or one wallet given the other?
- [ ] Is `Optional.map(...).orElse(...)` chaining a Demeter violation? Why not?
