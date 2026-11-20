---
title: "Optional"
type: concept
category: Java Language
tags: [concept, java]
aliases: [java.util.Optional, OptionalInt, Maybe type, orElseThrow, ifPresentOrElse]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 8]]", "[[Java 9]]", "[[Java 10]]", "[[Java 11]]", "[[Streams API]]", "[[Lambdas & Functional Interfaces]]", "[[Collectors]]", "[[Exceptions & Error Handling]]", "[[Sealed Classes]]", "[[Records]]", "[[Spring Data JPA Repositories]]", "[[Jackson 3 in Spring Boot 4]]", "[[Serialization]]"]
summary: "Optional<T> is a final, value-based container that is either empty or holds a non-null T, designed as a return type that forces callers to handle absence through map/flatMap/filter/or/orElse/orElseGet/orElseThrow/ifPresentOrElse rather than a null check; it is not Serializable, should not be a field, parameter or collection element, and get() without a presence check is the original null pointer exception wearing a different name."
created: 2026-11-04
updated: 2026-11-04
---

# Optional

> [!abstract] In one sentence
> `Optional` turns "this method may have nothing to give you" from a comment into a type, so that absence is handled where the value is used — by chaining `map`, `filter`, `or` and ending in `orElse`, `orElseGet`, `orElseThrow` or `ifPresentOrElse` — and it earns that role only as a return type: as a field, parameter or collection element it adds a wrapper and removes nothing.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `repo.findById(id).orElse(loadDefault())` versus `repo.findById(id).orElseGet(this::loadDefault)` — if the entity exists, which one still calls `loadDefault()`? Why does that matter when `loadDefault` hits the database?

## Definition

`java.util.Optional<T>` ([[Java 8]]) is an immutable, final, **value-based** class (identity operations on it are discouraged and may break under Valhalla) with exactly two states: empty (`Optional.empty()`, a shared singleton) or present with a non-null value (`Optional.of(v)` throws on null; `Optional.ofNullable(v)` maps null to empty). It offers *transformers* that keep you inside the type — `map` (null result becomes empty), `flatMap` (for mappers returning `Optional`), `filter`, `or` ([[Java 9]], lazy alternative `Optional`) — and *terminals* that leave it: `isPresent`, `isEmpty` ([[Java 11]]), `get` (throws `NoSuchElementException` when empty), `orElse(T)`, `orElseGet(Supplier)`, `orElseThrow(Supplier)`, the no-argument `orElseThrow()` ([[Java 10]], the readable replacement for `get`), `ifPresent`, `ifPresentOrElse` ([[Java 9]]) and `stream()` ([[Java 9]], zero-or-one elements). `OptionalInt`, `OptionalLong` and `OptionalDouble` exist for primitive streams and have `getAsInt` etc. but no `map`/`flatMap`.

## Problem solved

A method returning `T` cannot say in its signature that `T` may be absent; the caller either reads the Javadoc or finds out from a `NullPointerException` three frames away. `Optional` as a return type makes absence part of the contract and gives the caller a vocabulary that reads as the business rule (`findCustomer(id).map(Customer::address).filter(Address::isIndian).orElseThrow(...)`). The JDK authors were explicit that this is the *only* intended use: "a limited mechanism for library method return types where there needed to be a clear way to represent no result". It was never meant as a general null-safety mechanism, which is why it has no `Serializable`, no `equals`-based identity guarantees and no place in fields.

## How it works

The implementation is one field, `private final T value`, and the empty singleton. `map(f)` is `isPresent() ? Optional.ofNullable(f.apply(value)) : this` — so a mapper returning null silently produces empty, which is the feature that makes chains over nullable getters safe. `flatMap(f)` returns the mapper's `Optional` directly to avoid `Optional<Optional<T>>`. `orElse(x)` evaluates `x` before the call (it is an argument), while `orElseGet(s)` calls `s` only when empty; `or(s)` is `orElseGet` for the case where the fallback is itself an `Optional`. Every transformer allocates a new `Optional` when present (empty is reused), so a chain is a few small allocations that the JIT usually elides.

```mermaid
flowchart TD
    src["Optional.ofNullable(repo.get(id))"] --> p{"present?"}
    p -->|"no"| e["Optional.empty()<br/>shared singleton"]
    p -->|"yes"| m["map(Customer::address)<br/>null result -> empty"]
    m --> f["filter(a -> a.pin().length() == 6)"]
    f --> o["or(() -> fallback())<br/>lazy, only when empty"]
    e --> o
    o --> t{"terminal"}
    t -->|"orElse(x)"| v1["x evaluated eagerly"]
    t -->|"orElseGet(s)"| v2["s.get() only if empty"]
    t -->|"orElseThrow()"| v3["NoSuchElementException<br/>or your exception"]
    t -->|"ifPresentOrElse"| v4["two branches, no value out"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Optional — How it works.excalidraw]]
> [[Optional — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Code

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

class OptionalFacts {
    record Address(String city, String pin) {}
    record Customer(String id, Address address) {}

    static final Map<String, Customer> DB = Map.of(
        "c1", new Customer("c1", new Address("Bengaluru", "560001")),
        "c2", new Customer("c2", null));

    // return type: the honest signature for "may be absent"
    static Optional<Customer> find(String id) { return Optional.ofNullable(DB.get(id)); }

    // map for plain values (null result becomes empty), flatMap when the mapper returns Optional, filter to narrow
    static Optional<String> pin(String id) {
        return find(id)
            .map(Customer::address)                                   // null address -> empty, no NPE
            .map(Address::pin)
            .filter(p -> p.length() == 6);
    }

    static String cityOrDefault(String id) {
        return find(id).map(Customer::address).map(Address::city).orElse("unknown");
    }

    // orElseGet is lazy; orElse evaluates its argument eagerly even when the value is present
    static Customer getOrLoad(String id) {
        return find(id).orElseGet(() -> new Customer(id, null));
    }

    // orElseThrow(Supplier) since 8; the no-arg orElseThrow() (10) throws NoSuchElementException
    static Customer require(String id) {
        return find(id).orElseThrow(() -> new IllegalArgumentException("no customer " + id));
    }

    // Java 9: or (lazy alternative), ifPresentOrElse, stream
    static Optional<Customer> findWithFallback(String id) {
        return find(id).or(() -> find("c1"));
    }
    static List<String> presentPins(List<String> ids) {
        return ids.stream().flatMap(id -> pin(id).stream()).toList();  // drops the empties
    }

    public static void main(String[] args) {
        System.out.println(pin("c1"));                                // Optional[560001]
        System.out.println(pin("c2"));                                // Optional.empty
        System.out.println(cityOrDefault("zz"));                      // unknown
        System.out.println(getOrLoad("zz").id());                     // zz
        pin("c2").ifPresentOrElse(System.out::println, () -> System.out.println("no pin"));
        System.out.println(findWithFallback("zz").map(Customer::id).orElseThrow()); // c1
        System.out.println(presentPins(List.of("c1", "c2", "zz")));   // [560001]
        System.out.println(pin("c2").isEmpty());                      // true (Java 11)
        try { require("zz"); } catch (IllegalArgumentException e) { System.out.println(e.getMessage()); }
        // primitive flavours exist but have no map/flatMap: OptionalInt, OptionalLong, OptionalDouble
        OptionalInt max = IntStream.of(3, 9, 4).max();
        System.out.println(max.getAsInt());                           // 9
    }
}
```

The predict question's answer: `orElse(loadDefault())` calls `loadDefault()` every time, present or not, because arguments are evaluated before the call; `orElseGet` calls it only when empty. With a database call inside, `orElse` doubles the query cost on the happy path.

**Spot the bug:** `if (opt.isPresent()) { return opt.get(); } else { throw new NotFound(); }` — correct but it is the null check with extra steps. The idiom is `return opt.orElseThrow(NotFound::new);`.

## Pitfalls

> [!warning] Common mistakes
> - **`Optional` as a field.** It is not `Serializable`, JPA and Jackson need extra handling, it doubles the states to reason about (`null`, empty, present) and it says nothing a nullable field with a documented accessor does not. Keep fields plain and return `Optional` from the getter if you want ([[Serialization]]).
> - **`Optional` as a parameter.** Callers must write `Optional.ofNullable(x)` to call you, and inside you still handle both states. Overload the method or accept a nullable parameter with `@Nullable`.
> - **`Optional<List<T>>` or `Optional<Collection>`.** An empty collection already says "nothing"; return the empty collection.
> - **`get()` without a check.** It throws `NoSuchElementException`, which is the old NPE with a different name. Use `orElseThrow()` so the intent is visible, or a chaining method.
> - **`orElse` with a side-effecting or expensive argument.** Eager evaluation; use `orElseGet`.
> - **`isPresent()` + `get()`.** Almost always rewritable as `map`/`ifPresent`/`orElse*`; the pair is the sign that the author thinks of `Optional` as a nullable box.
> - **`Optional.of(x)` on a value that might be null.** It throws immediately; `ofNullable` is the safe constructor, and the exception from `of` is often *desired* as an assertion — choose deliberately.
> - **Identity comparisons.** `==` on `Optional` instances is meaningless (value-based class); compare with `equals` or unwrap.
> - **Optional in streams of entities.** `stream().map(repo::findById)` gives `Stream<Optional<T>>`; use `flatMap(Optional::stream)` (9) to drop the empties.

## Performance notes

An `Optional` is a 16-byte object (header + one reference; 12 bytes with compressed headers, see [[Object Layout & Compact Headers]]); `empty()` is a shared singleton, so only the present path allocates, and each `map` in a chain allocates another. In a request handler this is noise. In a per-element hot loop — a Kafka deserialiser, a tight `for` over a million rows — a chain of three `map` calls is three allocations per element, and that *is* measurable in allocation rate and GC pressure; the escape analysis in C2 removes some but not all of them. The primitive variants avoid the boxing of `Optional<Integer>` but have a poorer API. Rule: `Optional` at API boundaries and in business code; null checks or plain values inside data-plane loops.

## How it shows up at work

Spring Data's `CrudRepository.findById` returns `Optional<T>` ([[Spring Data JPA Repositories]]), so `findById(id).orElseThrow(() -> new NotFoundException(id))` mapped by a `@ControllerAdvice` to a 404 `ProblemDetail` is the standard controller line in the Boot 3 services. Derived queries can also return `Optional<T>` for single results. Jackson serialises an `Optional` field as an object (`{"present":true}`) unless the `jdk8` module is registered — Boot registers it, but it is still a reason to keep `Optional` out of DTOs; a `record` with a nullable component and `@JsonInclude(NON_NULL)` is cleaner ([[Records]], [[Jackson 3 in Spring Boot 4]]). In the partner-API code the pattern is `Optional` for "the partner may not have this field" and a [[Sealed Classes|sealed result type]] for "the call may fail in several ways" — `Optional` carries no *reason* for absence, so when the caller needs to know *why*, it is the wrong type. `Optional.or` chains two lookups (cache, then database) without nested ifs.

## Interview questions

1. **What is `Optional` for?** A return type that makes a possibly-absent result explicit and gives chaining methods for handling it; not a general null replacement.
2. **Where should you not use it?** Fields, method parameters, collection elements, and `Optional<Collection>`; also not in hot loops where allocation matters.
3. **`orElse` versus `orElseGet`?** `orElse` evaluates its argument eagerly; `orElseGet` calls the supplier only when empty.
4. **`map` versus `flatMap`?** `map` wraps the mapper's result (null becomes empty); `flatMap` is for mappers that already return `Optional`, avoiding `Optional<Optional<T>>`.
5. **Why is `get()` discouraged?** It throws `NoSuchElementException` when empty, reproducing the NPE problem; `orElseThrow()` (10) makes the throwing explicit.
6. **Is `Optional` serializable?** No, by design; that is one reason it is unsuitable as a field or in DTOs.
7. **What did 9, 10 and 11 add?** 9: `or`, `ifPresentOrElse`, `stream`; 10: no-argument `orElseThrow()`; 11: `isEmpty()`.
8. **How do you turn `Stream<Optional<T>>` into `Stream<T>`?** `flatMap(Optional::stream)`.

## Related

### Prerequisites
- [[Lambdas & Functional Interfaces]] — every chaining method takes one
- [[Exceptions & Error Handling]] — `orElseThrow` and the choice between absence and failure

### Builds on this
- [[Streams API]] — `findFirst`, `min`, `max`, `reduce` return `Optional`; `Optional.stream` joins the two
- [[Collectors]] — `minBy`/`maxBy` return `Optional`
- [[Sealed Classes]] — the type to use when absence has a reason
- [[Records]] — DTOs with nullable components instead of `Optional` fields
- [[Java 8]], [[Java 9]], [[Java 10]], [[Java 11]] — where each method landed

Sources: https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/util/Optional.html · https://openjdk.org/jeps/390

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the chain ofNullable → map → filter → or → terminal on a whiteboard
- [ ] I can name the four places not to use `Optional` and why
- [ ] I can explain `orElse` vs `orElseGet` and `map` vs `flatMap` with an example
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Do any of our DTOs or JPA entities still have `Optional` fields, and how does Jackson 3 serialise them after the Boot 4 move?
- [ ] Where do we use `orElse(expensiveCall())` on a repository lookup?
