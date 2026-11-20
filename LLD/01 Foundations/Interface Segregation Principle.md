---
title: Interface Segregation Principle
type: concept
category: SOLID
tags: [concept, solid]
aliases: [ISP, Role interfaces]
summary: "ISP says no client should be forced to depend on methods it does not use — so interfaces are cut by the role a caller plays (Reader, Writer, Closeable) rather than by the object that implements them — which keeps implementations honest (no empty stubs), keeps callers decoupled from capabilities they never touch, and is why the JDK has Iterable, Comparable and Runnable rather than one fat Object contract."
related: ["[[SOLID Principles]]", "[[Single Responsibility Principle]]", "[[Liskov Substitution Principle]]", "[[Interfaces vs Abstract Classes]]", "[[Cohesion & Coupling]]"]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Interface Segregation Principle

> [!abstract] In one sentence
> Cut interfaces by the role a caller needs, not by the object that happens to implement them, so that no implementation has to stub a method it cannot honour and no caller is coupled to capabilities it never calls.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Your `Cache<K,V>` interface has `get`, `put`, `evict`, `stats`, `warmUp` and `persistToDisk`. A metrics dashboard needs one of those. Which, and what does it cost the dashboard to depend on all six?

## Definition

An interface is a *promise to a client*. ISP says to make that promise exactly as large as the client's need. Fat interfaces have two victims: the implementer, who must provide methods it cannot meaningfully support (hence empty bodies and `UnsupportedOperationException`, a [[Liskov Substitution Principle]] break), and the client, which now compiles against, mocks, and is recompiled for methods it never calls. The fix is *role interfaces*: small interfaces named after what a caller does with them (`Reader`, `Evictable`, `Closeable`). One class may implement several roles.

## Problem solved

Consider a `Worker` interface with `work()`, `eat()`, `sleep()` from the classic example — a `Robot` must stub `eat`. In backend terms: a `PaymentGateway` interface with `charge`, `refund`, `createMandate`, `fetchStatement`, `tokeniseCard` forces the UPI gateway to stub `tokeniseCard` and forces the refund service to mock five methods to test one. Every addition to the fat interface ripples to every implementation and every test. Segregating by role confines each change to the implementations that *can* do it and the callers that *need* it.

## How it works

1. List the callers of the interface and, for each, the methods it actually invokes.
2. Group methods by caller role. Each group is a candidate interface.
3. Name each by the role (`Refundable`, `Chargeable`), not by the implementer (`RazorpayOps`).
4. Have concrete classes implement the roles they genuinely support. A class that supports everything implements all of them; a composed interface (`interface FullGateway extends Chargeable, Refundable`) is fine for the few callers that need it all.
5. Make each caller take the narrowest role it needs in its constructor.

The ISP test on a method: "if I removed this method, which callers break?" If the answer is "none", it is in the wrong interface.

```mermaid
flowchart LR
    fat["PaymentGateway<br/>charge, refund, mandate, tokenise"] --> cut{"group by<br/>caller role"}
    cut --> c1["Chargeable<br/>charge()"]
    cut --> c2["Refundable<br/>refund()"]
    cut --> c3["MandateProvider<br/>createMandate()"]
    c1 --> upi["UpiGateway"]
    c2 --> upi
    c1 --> card["CardGateway"]
    c2 --> card
    c3 --> card
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Interface Segregation Principle — How it works.excalidraw]]
> [[Interface Segregation Principle — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

Role interfaces for payment gateways; the refund service depends only on `Refundable`, the UPI gateway implements only what it can.

```java
import java.util.*;

record Money(long paise) {}
record ChargeResult(String txnId, boolean success) {}

interface Chargeable { ChargeResult charge(String customerId, Money amount); }
interface Refundable { boolean refund(String txnId, Money amount); }
interface MandateProvider { String createMandate(String customerId, Money cap); }

class UpiGateway implements Chargeable, Refundable {          // no mandates: nothing to stub
    public ChargeResult charge(String customerId, Money amount) {
        return new ChargeResult("upi-" + UUID.randomUUID(), true);
    }
    public boolean refund(String txnId, Money amount) { return txnId.startsWith("upi-"); }
}

class CardGateway implements Chargeable, Refundable, MandateProvider {
    public ChargeResult charge(String customerId, Money amount) {
        return new ChargeResult("card-" + UUID.randomUUID(), true);
    }
    public boolean refund(String txnId, Money amount) { return txnId.startsWith("card-"); }
    public String createMandate(String customerId, Money cap) { return "mandate-" + customerId; }
}

class RefundService {                                          // depends on the narrowest role
    private final Map<String, Refundable> byPrefix;
    RefundService(Map<String, Refundable> byPrefix) { this.byPrefix = Map.copyOf(byPrefix); }
    boolean refund(String txnId, Money amount) {
        String prefix = txnId.substring(0, txnId.indexOf('-'));
        Refundable r = byPrefix.get(prefix);
        return r != null && r.refund(txnId, amount);
    }
}
```

Testing `RefundService` needs a one-method fake; adding `tokeniseCard` to `CardGateway` touches nothing here.

## Before/after refactor

> [!example] The cache interface everybody implements and nobody fully supports
> **Before**:
> ```java
> // snippet
> interface Cache<K, V> {
>     V get(K k); void put(K k, V v); void evict(K k);
>     CacheStats stats(); void warmUp(Collection<K> keys); void persistToDisk(Path p);
> }
> class RedisCache<K, V> implements Cache<K, V> {
>     public void persistToDisk(Path p) { throw new UnsupportedOperationException(); }   // Redis persists itself
> }
> ```
> **After** — roles the callers actually play:
> ```java
> // snippet
> interface CacheReader<K, V> { Optional<V> get(K k); }
> interface CacheWriter<K, V> { void put(K k, V v); void evict(K k); }
> interface CacheMetrics { CacheStats stats(); }
> interface Cache<K, V> extends CacheReader<K, V>, CacheWriter<K, V> {}
> class MetricsDashboard { MetricsDashboard(CacheMetrics m) { /* needs only stats() */ } }
> ```
> `persistToDisk` becomes an interface only the in-memory implementation offers; nobody else sees it.

## Class diagram

```mermaid
classDiagram
    class Chargeable {
        <<interface>>
        +charge(String customerId, Money amount) ChargeResult
    }
    class Refundable {
        <<interface>>
        +refund(String txnId, Money amount) boolean
    }
    class MandateProvider {
        <<interface>>
        +createMandate(String customerId, Money cap) String
    }
    class RefundService {
        -Map~String, Refundable~ byPrefix
        +refund(String txnId, Money amount) boolean
    }
    Chargeable <|.. UpiGateway
    Refundable <|.. UpiGateway
    Chargeable <|.. CardGateway
    Refundable <|.. CardGateway
    MandateProvider <|.. CardGateway
    RefundService --> Refundable : needs only this
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Interface Segregation Principle — Class diagram.excalidraw]]
> [[Interface Segregation Principle — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Apply when an interface has implementations that stub methods, when callers mock more than they use, or when two groups of methods have different callers. Apply it to the *interfaces you expose from a module*: they are your API, and a narrow API is a stable one. Do not shatter a cohesive interface into one-method fragments because a rule says so — `List` with `get`, `add`, `remove`, `size` is one role (a sequence), and splitting it would make every caller juggle four types. The unit is the *role*, and a role can have several methods that always travel together. ISP and [[Single Responsibility Principle]] are the same instinct applied to interfaces and classes respectively.

## Smells it fixes

- Empty method bodies or `UnsupportedOperationException` in implementations.
- Mocks in tests that set up ten methods to exercise one.
- Interfaces named after implementations (`RazorpayService`) rather than roles.
- "Header interfaces": one interface that mirrors every public method of one class, created only so the class "has an interface".
- Recompilation or redeploys of unrelated modules when a method is added.

## Interview script

Introduce roles when you draw the arrows: "`BookingService` only needs to *read* seat availability and *lock* a seat, so it depends on `SeatInventory` with those two methods; the admin tool that bulk-loads seats gets a separate `SeatLoader`." What the interviewer checks: do your interfaces have names that describe a capability, and do your consumers take the narrowest one? Follow-ups: "Isn't that a lot of interfaces?" — answer that each has at least one distinct consumer, and that you would merge any two that always travel together; "Where does the JDK do this?" — `Iterable` vs `Collection` vs `List`, `Readable`/`Appendable`, `AutoCloseable`.

## Spot the violation

```java
// snippet
interface Vehicle {
    String plate();
    SpotSize requiredSpot();
    void charge(int kwh);            // EV only
    int remainingRangeKm();          // EV only
}
class PetrolCar implements Vehicle {
    public void charge(int kwh) { /* nothing */ }
    public int remainingRangeKm() { return -1; }     // sentinel nobody documents
}
```

Fix: `interface Electric { void charge(int kwh); int remainingRangeKm(); }` implemented by `ElectricCar implements Vehicle, Electric`; the charging bay takes `Electric`, the lot takes `Vehicle`. The lot in [[Design a Parking Lot]] never asks about batteries.

## Related

### Prerequisites
- [[SOLID Principles]]
- [[Interfaces vs Abstract Classes]]

### Builds on this
- [[Single Responsibility Principle]] — ISP for classes
- [[Liskov Substitution Principle]] — what fat interfaces force you to break
- [[Cohesion & Coupling]] — ISP reduces afferent coupling to capabilities
- [[Adapter]] — often produces the narrow role interface a caller needs
- [[Facade]] — a deliberately *wide* convenience interface over narrow ones

### Problems that use it
- [[Design a Parking Lot]]
- [[Design an LRU Cache]]
- [[Design BookMyShow]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can define a role interface and name three from the JDK
- [ ] I can run the "remove this method — who breaks?" test
- [ ] I can name when NOT to split (methods that always travel together)
- [ ] I have refactored three fat interfaces without hints
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of my Spring `@Service` interfaces are header interfaces mirroring one class, and would deleting them lose anything?
- [ ] How do role interfaces interact with Spring's injection by type when a bean implements several roles?
