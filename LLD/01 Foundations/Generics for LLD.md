---
title: Generics for LLD
type: concept
category: Foundations
tags: [concept, foundations, java, generics]
aliases: [Generics in design, Bounded types, PECS, Type-safe registry]
summary: "Generics in an LLD answer are about expressing a design constraint in the type — a Repository<T, ID> that cannot return the wrong entity, an EventBus whose handlers only see their event type, a Cache<K, V> whose eviction strategy sees the same K — with bounded types for 'any comparable key', wildcards by PECS (producer extends, consumer super), and the one justified cast hidden behind a typed key; erasure explains why a Class<T> token is needed and why List<Integer> is not a List<Number>."
related: ["[[Java Idioms for LLD]]", "[[Strategy]]", "[[Observer]]", "[[Design an LRU Cache]]", "[[Design a Pub-Sub System]]", "[[Design a Key-Value Store]]"]
priority: medium
status: not-started
confidence: 1
week: 7
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Generics for LLD

> [!abstract] In one sentence
> A type parameter is a promise the compiler enforces for you — "this cache's eviction policy sees the same keys the cache stores", "this handler only receives `OrderPlaced`" — so use generics where a design has such a promise (repositories, caches, event buses, strategies over a payload), bound them (`K extends Comparable<K>`) only when the algorithm needs the bound, apply PECS at the method edges, and hide the single unavoidable cast behind a `Class<T>` key.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> An event bus stores handlers in `Map<Class<?>, List<Handler<?>>>`. Why can `publish(E event)` not avoid a cast when calling a handler, and what makes that single cast safe?

## Definition

- **Type parameter** (`class Cache<K, V>`) — a placeholder the user fixes; the class body may only do with `K` what every type can do (unless bounded).
- **Bounded type** (`<K extends Comparable<K>>`) — the body may call `compareTo`; use when the algorithm needs it (a sorted structure), not "just in case".
- **Wildcards** — `List<? extends Event>` is a *producer* you read from (you cannot add); `Consumer<? super OrderPlaced>` is a *consumer* you write to. PECS: Producer Extends, Consumer Super. A method signature uses wildcards; a field rarely does.
- **Invariance** — `List<Integer>` is not a `List<Number>`; arrays are covariant and generics are not, which is why `List<? extends Number>` exists.
- **Erasure** — at runtime a `List<Order>` is a `List`; you cannot do `new T()`, `instanceof T`, or recover `T` from an object. A `Class<T>` token passed in carries the type where erasure removed it.
- **Generic methods** (`<E> void subscribe(Class<E> type, Handler<E> h)`) tie parameters together so the compiler checks that the handler matches the key.

## Problem solved

Without generics an LLD design drowns in casts and `Object`: a repository returns `Object`, an event bus calls `handle(Object)` and every handler casts and hopes, a cache stores `Object` keys so an `Integer` and a `Long` with the same value silently become different entries. Generics make the design's contracts visible in the signatures the interviewer reads, and they make the "wrong type" bug impossible rather than caught at runtime.

## How it works

The compiler checks every use site against the declared parameter, then erases. Where a runtime decision depends on the type (which handler list for this event), the design keeps a `Class<T>` key, which is a real object. The cast from the heterogeneous container back to the typed handler is unchecked, but it is sound *because* the only way into the map was `subscribe(Class<E>, Handler<E>)`, which the compiler checked.

```mermaid
flowchart LR
    s["subscribe(Class of E, Handler of E)<br/>compiler ties the two"] --> m["Map of Class to List of Handler"]
    p["publish(event)"] --> k["key = event.getClass()"]
    k --> m
    m --> c["unchecked cast to Handler of E<br/>safe: only subscribe() inserted"]
    c --> h["handler.handle(event)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Generics for LLD — How it works.excalidraw]]
> [[Generics for LLD — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

```java
import java.util.*;
import java.util.function.*;

interface Entity<ID> { ID id(); }

interface Repository<T extends Entity<ID>, ID> {               // the ID type is tied to the entity's
    Optional<T> findById(ID id);
    T save(T entity);
    List<T> findAll(Predicate<? super T> filter);              // consumer of T: super
}

final class InMemoryRepository<T extends Entity<ID>, ID> implements Repository<T, ID> {
    private final Map<ID, T> store = new LinkedHashMap<>();
    @Override public Optional<T> findById(ID id) { return Optional.ofNullable(store.get(id)); }
    @Override public T save(T entity) { store.put(entity.id(), entity); return entity; }
    @Override public List<T> findAll(Predicate<? super T> filter) {
        List<T> out = new ArrayList<>();
        for (T t : store.values()) if (filter.test(t)) out.add(t);
        return out;
    }
}

record Booking(String id, String seat, long paise) implements Entity<String> {}

interface Handler<E> { void handle(E event); }

final class EventBus {
    private final Map<Class<?>, List<Handler<?>>> handlers = new HashMap<>();

    <E> void subscribe(Class<E> type, Handler<E> handler) {    // generic method: type and handler must agree
        handlers.computeIfAbsent(type, k -> new ArrayList<>()).add(handler);
    }

    @SuppressWarnings("unchecked")
    <E> void publish(E event) {
        for (Handler<?> h : handlers.getOrDefault(event.getClass(), List.of())) {
            ((Handler<E>) h).handle(event);                    // the one cast; justified by subscribe()
        }
    }
}

final class SortedIndex<K extends Comparable<K>, V> {          // bound because the algorithm orders keys
    private final TreeMap<K, V> map = new TreeMap<>();
    void put(K k, V v) { map.put(k, v); }
    Optional<V> floor(K k) { return Optional.ofNullable(map.floorEntry(k)).map(Map.Entry::getValue); }
}

final class Totals {
    static long sum(Collection<? extends Number> xs) {         // producer: extends, so List<Integer> and List<Long> both work
        long s = 0; for (Number n : xs) s += n.longValue(); return s;
    }
    static void fill(List<? super Integer> sink, int n) {      // consumer: super, so List<Number> and List<Object> both work
        for (int i = 0; i < n; i++) sink.add(i);
    }
}

record OrderPlaced(String orderId) {}

class Demo {
    static void run() {
        Repository<Booking, String> repo = new InMemoryRepository<>();
        repo.save(new Booking("b1", "A1", 25000));
        System.out.println(repo.findById("b1").map(Booking::seat).orElse("?"));   // A1

        EventBus bus = new EventBus();
        bus.subscribe(OrderPlaced.class, e -> System.out.println("placed " + e.orderId()));   // e is OrderPlaced, no cast
        bus.publish(new OrderPlaced("o-9"));

        System.out.println(Totals.sum(List.of(1, 2L, 3.5)));                          // 6
    }
}
```

## Before/after refactor

> [!example] Before: Object everywhere, casts in every handler
> ```java
> // snippet
> interface Handler { void handle(Object event); }
> class OrderHandler implements Handler {
>     public void handle(Object event) {
>         OrderPlaced e = (OrderPlaced) event;      // every handler repeats this; a mis-subscribed handler fails at runtime
>     }
> }
> ```
> After: `Handler<E>` plus `subscribe(Class<E>, Handler<E>)` — the mismatch is a compile error and handlers are lambdas on the real type.

## Class diagram

```mermaid
classDiagram
    class Entity~ID~ {
        <<interface>>
        +id() ID
    }
    class Repository~T~ {
        <<interface>>
        +findById(ID) Optional~T~
        +save(T) T
    }
    class InMemoryRepository~T~ {
        -store: Map
    }
    class Handler~E~ {
        <<interface>>
        +handle(E)
    }
    class EventBus {
        -handlers: Map
        +subscribe(type, handler)
        +publish(E)
    }
    Repository~T~ <|.. InMemoryRepository~T~
    Entity~ID~ <|.. Booking
    EventBus --> Handler~E~ : dispatches to
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Generics for LLD — Class diagram.excalidraw]]
> [[Generics for LLD — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Apply where the same structure serves several element types *and* the type carries a contract: repositories, caches, event buses, pipelines, strategies over a payload (`PricingRule<Order>`). Do not parameterise a class that has one concrete use (`ParkingLot<Vehicle>` when there is only `Vehicle`), do not add bounds the body does not use, and do not expose wildcards in fields or return types (return `List<T>`, accept `Collection<? extends T>`). In a 45-minute round, generics appear on two or three signatures at most; more than that reads as showing off.

## Smells it fixes

- `Object` parameters and casts in handlers, repositories, caches.
- Parallel classes `IntCache`, `StringCache`, `OrderRepository`, `UserRepository` with copied bodies.
- `instanceof` ladders that dispatch on event type (a typed registry does it).
- Raw types (`List list = new ArrayList();`) and `@SuppressWarnings` sprinkled everywhere instead of in one justified place.

## Interview script

"The repository is `Repository<T extends Entity<ID>, ID>` so the id type follows the entity and a `BookingRepository` cannot be asked for a `User`. The event bus keys handlers by `Class<E>` and ties the handler to it in `subscribe`, so the only cast is in `publish` and it is sound by construction. Method parameters follow PECS — `Collection<? extends Event>` in, `Consumer<? super Event>` out — and I keep fields and return types concrete."

## Spot the violation

```java
// snippet — why does this not compile, and what is the design mistake behind it?
class Cache<K, V> {
    private final Map<K, V> map = new HashMap<>();
    void putAll(Map<Object, Object> other) { map.putAll((Map<K, V>) other); }   // raw-ish cast of a foreign map
    List<Number> values(List<Integer> ints) { return ints; }                    // List<Integer> is not a List<Number>
}
```

> [!example]- The fix
> `void putAll(Map<? extends K, ? extends V> other)` — a producer of keys and values — and `List<? extends Number> values(List<Integer> ints)` or, better, copy into a `List<Number>`. The cast disappears because the signature now states what the method accepts.

## Related

### Prerequisites
- [[Java Idioms for LLD]] — the typed registry idiom

### Builds on this
- [[Strategy]] — `Strategy<I, O>` shapes and when a lambda is enough
- [[Observer]] — the typed event bus is Observer with generics

### Problems that use it
- [[Design an LRU Cache]] — `Cache<K, V>` with an `EvictionPolicy<K>`
- [[Design a Pub-Sub System]] — typed topics and handlers
- [[Design a Key-Value Store]] — `Store<K extends Comparable<K>, V>` for range scans

## Personal understanding

> [!question] Explain it without the note
> Write the `EventBus` from memory and explain, line by line, why the cast in `publish` is safe.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can explain PECS with one producer and one consumer example
- [ ] I can name when NOT to add a type parameter
- [ ] I can explain erasure and why `Class<T>` tokens exist
- [ ] I can write a bounded generic class and justify the bound

## Open questions
- [ ] How would you type a `Pipeline<I, O>` built from stages `Stage<A, B>` so that mismatched stages fail to compile?
- [ ] Where does a sealed interface beat a generic parameter for a closed set of event types?
