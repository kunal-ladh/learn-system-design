---
title: "Immutability in Java"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Immutable objects, Defensive copies, Unmodifiable collections, Value objects, final]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Records]]", "[[String Internals & String Pool]]", "[[Java Memory Model]]", "[[equals & hashCode Contract]]", "[[Date and Time API]]", "[[Java 9]]", "[[Java 10]]", "[[Collectors]]", "[[Locks & Atomics]]"]
summary: "An immutable object cannot change after construction — final class, final fields, no setters, defensive copies in and out, and immutable components — which buys thread safety without locks (the JMM guarantees final fields are visible after construction), safe sharing and caching, and correct map keys; Java supplies String, the boxed types, java.time, records and the unmodifiable List.of/Map.of/copyOf families, and the traps are shallow immutability, unmodifiable views over mutable sources, and the null-hostility of List.of."
created: 2026-11-04
updated: 2026-11-04
---

# Immutability in Java

> [!abstract] In one sentence
> If an object's state cannot change, every thread can read it without synchronisation, every map can key on it, every cache can hand it out, and every bug class involving "who modified this" disappears — so make value-like objects immutable by construction and treat `List.of`, records and `java.time` as the default, with the one price being that *change* means allocating a new object.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `record Order(String id, List<Item> items) {}` — is an `Order` immutable? What does `Collections.unmodifiableList(items)` in the constructor protect against, and what does it not?

## Definition

An object is **immutable** when its observable state cannot change after construction. The classic recipe (Bloch, *Effective Java* item 17): declare the class `final` (or make constructors private with static factories) so no subclass can add mutable state; make every field `private final`; provide no mutators; and ensure **exclusive access to mutable components** — copy any mutable argument on the way in (defensive copy) and never return a reference to a mutable field on the way out. **Shallow** immutability is when the fields are final but refer to mutable objects; **deep** immutability requires every component to be immutable as well. `final` on a *variable* only fixes the reference; `final` on a *class* only forbids subclassing; neither alone makes an object immutable.

**Unmodifiable** is weaker than immutable: `Collections.unmodifiableList(src)` is a read-only *view* of `src` that still changes when `src` changes; `List.of(...)` ([[Java 9]]) and `List.copyOf(src)` ([[Java 10]]) are genuinely immutable copies (and `copyOf` of an already-immutable list returns it unchanged). `Stream.toList()` (16) and `Collectors.toUnmodifiableList()` (10) produce immutable lists; `Collectors.toList()` makes no promise (it is an `ArrayList` today).

## Problem solved

Mutable shared state is the root of data races, of "the cache returned an object someone then modified", of `HashMap` keys whose hash changed after insertion, and of defensive copying everywhere "just in case". Immutability removes the whole category: an object that cannot change can be shared freely across threads, stored in a `HashSet`, returned from a cache, logged, and compared by value. The [[Java Memory Model]] gives immutable objects a specific guarantee — **final field semantics**: if an object is properly constructed (`this` does not escape during the constructor), any thread that obtains a reference to it sees the final fields' values as written in the constructor, even without `volatile` or locks. That is what makes `String` and `Integer` safe to publish through a data race and why `DateTimeFormatter` can live in a `static` field.

## How it works

The compiler enforces `final` assignment (exactly once, in the constructor or initialiser); the JVM inserts a *freeze* action at the end of a constructor that writes finals, ordering the field writes before the publication of the reference. Everything else is discipline: no setters, no leaked references, immutable components. For a *change*, you create a new object — the **wither** pattern (`withStatus(...)`) on records, or a builder with `toBuilder()`.

```mermaid
flowchart TD
    in["constructor receives<br/>mutable argument"] --> copy["defensive copy<br/>List.copyOf, clone, new Date"]
    copy --> fin["assign to private final field"]
    fin --> freeze["end of constructor:<br/>JMM freeze of final fields"]
    freeze --> pub["publish reference<br/>(any thread, no lock)"]
    pub --> read["readers see constructed state"]
    read --> out{"getter returns<br/>mutable component?"}
    out -->|"yes"| leak["caller can mutate:<br/>not immutable"]
    out -->|"no: copy or immutable type"| safe["immutable"]
    read --> change["need a change?"] --> wither["new object: with...()<br/>or builder.toBuilder()"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Immutability in Java — How it works.excalidraw]]
> [[Immutability in Java — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The predict question: `Order` is shallowly immutable. The record's fields are final and there are no setters, but `items()` returns the caller's own `ArrayList`, which the caller can keep mutating. A compact constructor `this.items = List.copyOf(items)` fixes it (copy in; `List.copyOf` is already immutable, so returning it is safe). `Collections.unmodifiableList(items)` without a copy protects against mutation *through the record* but not against the original list's owner.

What Java gives you ready-made: `String` ([[String Internals & String Pool]]), the boxed primitives, `BigDecimal`/`BigInteger`, every `java.time` type ([[Date and Time API]]), `Optional`, records ([[Records]]), `List.of`/`Set.of`/`Map.of`/`copyOf`, `Stream.toList()`. What is *not* immutable despite looking it: `java.util.Date`, arrays (always mutable, so `clone()` them on the way in and out), `StringBuilder`, every `java.util` collection constructor, `Collections.unmodifiable*` views, `Arrays.asList` (fixed-size but `set` works).

## Code

```java
import java.util.*;

final class Money {                                          // final class, final fields, no setters
    private final long paise;
    private final String currency;
    private Money(long paise, String currency) { this.paise = paise; this.currency = Objects.requireNonNull(currency); }
    static Money of(long paise, String currency) { return new Money(paise, currency); }
    Money plus(Money other) {                                // "mutation" returns a new object
        if (!currency.equals(other.currency)) throw new IllegalArgumentException("currency mismatch");
        return new Money(Math.addExact(paise, other.paise), currency);
    }
    long paise() { return paise; }
    @Override public boolean equals(Object o) {
        return o instanceof Money m && m.paise == paise && m.currency.equals(currency);
    }
    @Override public int hashCode() { return Objects.hash(paise, currency); }
}

record Order(String id, List<String> items, byte[] signature) {
    Order {                                                  // compact constructor: copy mutable inputs
        items = List.copyOf(items);                          // immutable copy; also rejects null elements
        signature = signature.clone();
    }
    @Override public byte[] signature() { return signature.clone(); }   // copy on the way out
    Order withItem(String item) {                            // wither
        List<String> next = new ArrayList<>(items);
        next.add(item);
        return new Order(id, next, signature);
    }
}

class ImmutabilityFacts {
    static final List<String> CURRENCIES = List.of("INR", "USD");   // safe static shared state

    static boolean unmodifiableIsAView() {
        List<String> src = new ArrayList<>(List.of("a"));
        List<String> view = Collections.unmodifiableList(src);
        src.add("b");                                        // the view now has two elements
        return view.size() == 2;
    }

    static boolean copyOfIsASnapshot() {
        List<String> src = new ArrayList<>(List.of("a"));
        List<String> copy = List.copyOf(src);
        src.add("b");
        return copy.size() == 1;
    }
}
```

```java
// snippet — what fails at runtime, not compile time
List<String> l = List.of("a");
l.add("b");                       // UnsupportedOperationException
List.of("a", null);               // NullPointerException: List.of is null-hostile
Map.of("k", 1, "k", 2);           // IllegalArgumentException: duplicate key
Set.of("a", "a");                 // IllegalArgumentException: duplicate element
```

**Spot the bug:** `private final Map<String, Config> cache = new HashMap<>();` in a singleton bean, populated lazily from several request threads. `final` fixes the reference, not the map; concurrent `put`s corrupt a `HashMap`. Either `ConcurrentHashMap`, or build the full map once and publish it as `Map.copyOf`.

## Pitfalls

> [!warning] Common mistakes
> - Shallow immutability: final fields holding `ArrayList`, `Date`, arrays or mutable DTOs. Copy in, copy out, or use immutable component types.
> - `Collections.unmodifiableList` as a "copy": it is a view; the source still leaks.
> - `List.of` with a possibly-null element — `NullPointerException` at construction; `Arrays.asList`/`ArrayList` accept nulls. `Map.of` also rejects null keys/values and duplicate keys.
> - `List.of` ordering surprises: `Set.of` and `Map.of` iterate in a *randomised* order per JVM run (deliberately, so code cannot depend on it).
> - Jackson and JPA need to construct your objects: records deserialise via the canonical constructor (Jackson 2.12+); JPA entities need a no-arg constructor and are therefore never immutable — keep entities and value objects separate.
> - `final` fields plus `this` escaping in the constructor (registering a listener, starting a thread) voids the JMM guarantee.
> - Reflection and `Unsafe` can mutate finals; with strong encapsulation ([[Modules (JPMS)]]) this is increasingly blocked, and Java 26's JEP 500 begins the road to making `final` mean final for reflection too.
> - Builders that reuse one instance: a builder is mutable by design; the built object must not share its collections.

## Performance notes

Immutability trades allocation for safety: each change allocates, which the JVM's TLAB bump allocation and young-generation collection make cheap (tens of nanoseconds) but not free in a tight loop — a `StringBuilder` or a mutable accumulator inside a method, published as an immutable result, is the normal pattern. `List.of` has compact implementations (`List12` for one or two elements, `ListN` otherwise) with lower overhead than `ArrayList`; `Map.of` uses a flat open-addressing array and is smaller than `HashMap` for the same entries. Immutable objects are also friendlier to the JIT (fields can be treated as constants after the freeze) and to escape analysis. The JMM freeze costs a memory barrier at the end of constructors on weakly-ordered CPUs (ARM), nothing on x86.

## How it shows up at work

DTOs as records with `List.copyOf` in the compact constructor are the right default for Kafka payloads and REST responses: a consumer that hands a record to three handlers cannot have one handler's mutation corrupt the others. `@ConfigurationProperties` classes in Boot 3 can be records (constructor binding), giving immutable config. Caches — Caffeine, Redis-backed `@Cacheable` — must return objects callers cannot mutate, or the next hit sees the mutation; returning records or `List.copyOf` solves it without defensive copies at every call site. `Money` as above (long paise plus currency) is the value object every ledger needs, and immutability is what lets you use it as a `Map` key for aggregation. Lombok `@Value` gives the recipe (final class, private final fields, all-args constructor) and `@Builder(toBuilder = true)` the wither; MapStruct maps into records via the canonical constructor. In [[Locks & Atomics]] the copy-on-write idiom (`AtomicReference<Map<...>>` swapped with an immutable map) is immutability used as a concurrency strategy.

## Interview questions

1. **What makes a class immutable?** Final class (or private constructors), private final fields, no mutators, defensive copies of mutable components in and out, immutable components.
2. **Why is immutability good for concurrency?** No writes means no data races; the JMM's final-field semantics guarantee visibility after construction without locks.
3. **`List.of` versus `Collections.unmodifiableList`?** `List.of` is an immutable copy (null-hostile); `unmodifiableList` is a read-only view that reflects changes to the source.
4. **Are records immutable?** Shallowly: fields are final, but components can be mutable. Copy them in the compact constructor.
5. **Does `final` make a field's object immutable?** No; it fixes the reference only.
6. **How do you "change" an immutable object?** Return a new instance (wither, builder `toBuilder`).
7. **Name immutable JDK types.** `String`, boxed primitives, `BigDecimal`, `java.time`, `Optional`, `List.of` family.
8. **Why must `HashMap` keys be immutable?** The hash is computed at insertion; a mutated key is filed in the wrong bucket and becomes unreachable ([[equals & hashCode Contract]]).

## Related

### Prerequisites
- [[Java Memory Model]] — final-field semantics and safe publication
- [[Java 9]] and [[Java 10]] — `List.of` and `List.copyOf`

### Builds on this
- [[Records]] — the language's immutable data carrier
- [[String Internals & String Pool]] — the canonical immutable type and what it enables
- [[equals & hashCode Contract]] — why keys must not change
- [[Date and Time API]] — immutable by design, unlike `Date`
- [[Collectors]] — `toUnmodifiableList` and `Stream.toList()`
- [[Locks & Atomics]] — copy-on-write with immutable snapshots

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can write the Bloch recipe and explain each rule's purpose
- [ ] I can explain final-field semantics and when they do not apply
- [ ] I can tell `List.of`, `copyOf`, `unmodifiableList` and `Arrays.asList` apart with their failure modes
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our DTO records return the caller's list unchanged, and has any handler mutated one?
- [ ] Do our `@Cacheable` methods return mutable objects that callers modify after a cache hit?
