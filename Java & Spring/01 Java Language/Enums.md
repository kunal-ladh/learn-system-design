---
title: "Enums"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Enum, EnumMap, EnumSet, Enum singleton, Constant-specific methods]
priority: medium
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Sealed Classes]]", "[[Switch Expressions & Patterns]]", "[[Serialization]]", "[[Immutability in Java]]", "[[equals & hashCode Contract]]", "[[Spring Data JPA Repositories]]", "[[Jackson 3 in Spring Boot 4]]", "[[Java 21]]"]
summary: "A Java enum is a final class with a fixed set of singleton instances created at class initialisation, each with a name and an ordinal, optional fields, constructors and even per-constant method bodies; the JVM and the libraries exploit that fixed set — EnumSet is a bit vector, EnumMap an array, switch is exhaustive, serialization and reflection preserve identity — and the production traps are persisting ordinals, assuming values() is free, and letting unknown wire values crash a consumer."
created: 2026-11-04
updated: 2026-11-04
---

# Enums

> [!abstract] In one sentence
> An enum is a closed set of named singletons that the compiler turns into a class and the JVM instantiates exactly once each, which makes identity comparison, exhaustive switches, bit-vector sets and array-backed maps correct and fast — as long as you never persist the ordinal and never let an unknown value from the wire reach `valueOf` unguarded.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `@Enumerated` on a JPA field defaults to `ORDINAL`. A colleague inserts `PENDING_REVIEW` between `PENDING` and `ACTIVE` in the enum. What happens to every existing row, and why does the test suite still pass?

## Definition

`enum Status { PENDING, ACTIVE, CLOSED }` compiles to `final class Status extends java.lang.Enum<Status>` with a `private` constructor, one `public static final Status` field per constant (initialised in `<clinit>`, in declaration order), a hidden `$VALUES` array, and the synthetic methods `values()` (returns a *clone* of `$VALUES`) and `valueOf(String)` (throws `IllegalArgumentException` on unknown names). From `Enum` it inherits `name()`, `ordinal()`, `compareTo` (by ordinal), `toString` (defaults to the name, overridable), and `final` `equals`/`hashCode` (identity). Enums can declare fields, constructors (always private), methods, and implement interfaces; a constant may have its own **constant-specific class body** that overrides methods, which compiles to an anonymous subclass. Enums cannot extend classes, cannot be subclassed, and are implicitly `Serializable` and `Comparable`. The JVM guarantees exactly one instance per constant per class loader, which serialization, reflection and cloning all respect.

## Problem solved

Integer and string constants have no type (`setStatus(3)` compiles), no namespace, no safe iteration, and no way to carry data or behaviour. Enums give a *type*, a closed set the compiler can check for exhaustiveness, free identity-based `equals`, a natural ordering, and a place for per-constant data (`INR("₹", 2)`) and behaviour (`PLUS { int apply(int a, int b) { return a + b; } }`) — the strategy pattern without classes. Because the set is fixed and small, the JDK can give specialised collections: `EnumSet` as a `long` bit vector (up to 64 constants, `JumboEnumSet` beyond) and `EnumMap` as an array indexed by ordinal, both faster and smaller than hash-based collections.

## How it works

Class initialisation runs the constructors top to bottom; that is why a constructor cannot refer to static fields of the enum (they are not initialised yet) and why a static lookup `Map` must be built *after* the constants, in a static block or a lazy holder. `switch` on an enum compiles to a `tableswitch` over `ordinal()` through a synthetic `$SwitchMap$` array in the *using* class, which tolerates constants being added without recompilation; switch *expressions* ([[Switch Expressions & Patterns]]) must be exhaustive, and since [[Java 21]] case labels may be qualified (`case Status.ACTIVE`) and enums may be mixed with patterns.

```mermaid
flowchart TD
    src["enum Status with PENDING, ACTIVE"] --> cls["final class Status extends Enum"]
    cls --> clinit["clinit: new Status(PENDING,0)<br/>new Status(ACTIVE,1), $VALUES"]
    clinit --> single["one instance per constant<br/>per class loader"]
    single --> eq["== and equals identical"]
    single --> ser["serialization writes name,<br/>readResolve returns the constant"]
    single --> sw["switch: tableswitch on ordinal<br/>via synthetic SwitchMap"]
    single --> es["EnumSet: bit vector<br/>EnumMap: array by ordinal"]
    clinit --> vals["values() clones $VALUES<br/>every call"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Enums — How it works.excalidraw]]
> [[Enums — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Serialization** ([[Serialization]]) writes only the constant's name and resolves it with `valueOf` on read, so an enum survives class changes as long as the name exists — and so an enum is the one safe singleton: reflection refuses to call enum constructors, and deserialisation cannot create a second instance. **Sealed interfaces** ([[Sealed Classes]]) are the generalisation: when the variants need different *fields* (an `Ok(value)` and a `Declined(reason)`), a sealed interface with records replaces an enum; when they are a flat set of names with shared fields, the enum is simpler.

The predict question: `ORDINAL` stores 0, 1, 2; inserting a constant shifts every later ordinal, so existing `ACTIVE` rows (stored as 1) now read back as `PENDING_REVIEW`. Tests pass because they write and read with the same class. Always `@Enumerated(EnumType.STRING)`, and never reorder.

## Code

```java
import java.util.*;
import java.util.function.*;

class EnumFacts {
    enum Currency {
        INR("₹", 2), USD("$", 2), JPY("¥", 0);                    // constants with data
        final String symbol; final int minorDigits;
        Currency(String symbol, int minorDigits) { this.symbol = symbol; this.minorDigits = minorDigits; }

        private static final Map<String, Currency> BY_SYMBOL = new HashMap<>();
        static { for (Currency c : values()) BY_SYMBOL.put(c.symbol, c); }   // after constants exist
        static Optional<Currency> fromSymbol(String s) { return Optional.ofNullable(BY_SYMBOL.get(s)); }
    }

    enum Op implements IntBinaryOperator {                        // constant-specific bodies: strategy
        PLUS  { public int applyAsInt(int a, int b) { return a + b; } },
        TIMES { public int applyAsInt(int a, int b) { return a * b; } };
    }

    enum Status {
        PENDING, ACTIVE, CLOSED;
        static final Set<Status> OPEN = EnumSet.of(PENDING, ACTIVE);  // bit vector
        boolean canTransitionTo(Status next) {
            return switch (this) {                                   // exhaustive: no default needed
                case PENDING -> next == ACTIVE || next == CLOSED;
                case ACTIVE  -> next == CLOSED;
                case CLOSED  -> false;
            };
        }
    }

    // tolerant parsing for wire values: never let valueOf throw into a consumer
    static Status parseStatus(String raw, Status fallback) {
        if (raw == null) return fallback;
        try { return Status.valueOf(raw.trim().toUpperCase(Locale.ROOT)); }
        catch (IllegalArgumentException e) { return fallback; }
    }

    static Map<Status, Long> countByStatus(List<Status> statuses) {
        Map<Status, Long> counts = new EnumMap<>(Status.class);     // array indexed by ordinal
        for (Status s : statuses) counts.merge(s, 1L, Long::sum);
        return counts;
    }

    enum Registry {                                                  // the serialization-safe singleton
        INSTANCE;
        private final Map<String, Object> entries = new HashMap<>();
        Map<String, Object> entries() { return entries; }
    }

    static boolean identity() { return Status.ACTIVE == Status.valueOf("ACTIVE") && Op.PLUS.applyAsInt(2, 3) == 5; }
}
```

**Spot the bug:** `for (int i = 0; i < Status.values().length; i++) { … Status.values()[i] … }` in a hot loop — `values()` clones the array on *every* call (so callers cannot corrupt the shared one); cache it in a `private static final Status[] VALUES = values();` or iterate with the enhanced `for` once.

## Pitfalls

> [!warning] Common mistakes
> - Persisting or serialising `ordinal()`. Reordering or inserting a constant corrupts every stored value; use `name()` (`@Enumerated(EnumType.STRING)`, Jackson's default).
> - `valueOf` on untrusted input: a producer adds `SUSPENDED`, your consumer throws `IllegalArgumentException` on every record and the partition stalls. Parse tolerantly, or configure Jackson `READ_UNKNOWN_ENUM_VALUES_AS_NULL` / `READ_UNKNOWN_ENUM_VALUES_USING_DEFAULT_VALUE` with `@JsonEnumDefaultValue`.
> - Referring to static fields from the constructor: they are null during `<clinit>`.
> - `switch` statements without `default` silently doing nothing for a new constant; switch *expressions* fail to compile instead, which is the behaviour you want.
> - Comparing with `equals` across class loaders (plugin systems, hot reload): different loaders mean different instances; in a Boot service this is only an issue with DevTools restart.
> - Enum `hashCode` is the identity hash, different on every run: a `HashMap<Status, …>` iterates in a non-deterministic order. Use `EnumMap` for stable ordinal order.
> - Mutable fields in enum constants are global mutable state shared by every thread.
> - Overriding `toString` and then using it for persistence or parsing: `valueOf` matches `name()`, not `toString()`.

## Performance notes

Enum constants are ordinary objects allocated once; comparisons are reference comparisons; `switch` is a jump table. `EnumSet` operations (`contains`, `add`, `containsAll`) are single bitwise instructions for ≤ 64 constants; `EnumMap` is an array lookup with no hashing and no boxing of the key. `values()` allocates a new array per call (a few dozen nanoseconds plus GC pressure in loops). `valueOf` does a `HashMap` lookup in an `enumConstantDirectory` cached on the `Class` object, so it is fast but still a string hash and a possible exception.

## How it shows up at work

`@Enumerated(EnumType.STRING)` on every JPA entity ([[Spring Data JPA Repositories]]) and a database `CHECK` constraint or a lookup table for the allowed names. For Kafka payloads and REST DTOs, Jackson maps enums by name (or by `@JsonValue`/`@JsonCreator` for a different wire form); configure the unknown-value behaviour so that a producer's new constant does not stall a consumer ([[Jackson 3 in Spring Boot 4]] for the Boot 4 property names). State machines (`AccountStatus.canTransitionTo`) belong on the enum, not in a service `if` chain. Enums as `@ConfigurationProperties` values bind case-insensitively in Boot. `EnumMap<Channel, Handler>` is the natural registry for per-channel strategies, and `EnumSet` is the right type for feature flags and permission sets passed around in memory. A sealed interface with records replaces the enum the moment variants need different data, such as a `PaymentResult` with success and failure payloads.

## Interview questions

1. **What does an enum compile to?** A `final` class extending `java.lang.Enum` with private constructors, one static final instance per constant created in `<clinit>`, plus synthetic `values()` and `valueOf`.
2. **Why is the enum singleton considered the best singleton?** The JVM guarantees one instance per constant; serialization resolves to the constant and reflection refuses to construct enums.
3. **`ordinal()` or `name()` for persistence?** `name()`; ordinals change when constants are inserted or reordered.
4. **How do `EnumSet` and `EnumMap` work?** Bit vector over ordinals and an array indexed by ordinal — O(1), no hashing, no boxing.
5. **Can an enum have abstract methods?** Yes; each constant then provides a body (constant-specific class bodies), giving per-constant behaviour.
6. **What happens when `valueOf` meets an unknown name?** `IllegalArgumentException`; parse tolerantly at system boundaries.
7. **Enum or sealed interface?** Enum for a flat set of constants with shared shape; sealed interface with records when variants carry different data.
8. **Why does `values()` allocate?** It returns a clone of the internal array so callers cannot mutate the shared one.

## Related

### Prerequisites
- [[Immutability in Java]] — constants as shared immutable state
- [[equals & hashCode Contract]] — identity equality and its consequences

### Builds on this
- [[Sealed Classes]] — the generalisation with data-carrying variants
- [[Switch Expressions & Patterns]] — exhaustive switches, qualified labels in 21
- [[Serialization]] — name-based serialization and the singleton guarantee
- [[Spring Data JPA Repositories]] — `@Enumerated(EnumType.STRING)`
- [[Jackson 3 in Spring Boot 4]] — unknown-value handling
- [[Java 21]] — qualified enum constants in case labels

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can describe what an enum compiles to and why constructors cannot read statics
- [ ] I can explain the ordinal persistence bug and the unknown-value consumer stall
- [ ] I can say when a sealed interface replaces an enum
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Do any of our entities still use `EnumType.ORDINAL`, and which enums have been reordered since?
- [ ] How do our Kafka consumers react when a producer adds an enum constant — null, default, or stall?
