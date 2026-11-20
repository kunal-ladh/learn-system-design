---
title: "equals & hashCode Contract"
type: concept
category: Collections
tags: [concept, collections]
aliases: [equals, hashCode, Identity hash, Objects.hash, Value equality, Entity equality]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[HashMap Internals]]", "[[Records]]", "[[Immutability in Java]]", "[[Comparable & Comparator]]", "[[Object Layout & Compact Headers]]", "[[Boxing, Integer Cache & Numeric Pitfalls]]", "[[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]]", "[[Pattern Matching]]"]
summary: "equals must be reflexive, symmetric, transitive, consistent and false for null, and hashCode must return the same int for equal objects and stay stable while the object is a key — the contract every HashMap, HashSet, record and JPA entity set depends on; the traps are overriding one without the other, instanceof vs getClass under inheritance, mutable fields in keys, Objects.hash boxing on hot paths, record arrays compared by identity, BigDecimal scale, and entities whose id is null until persisted."
created: 2026-11-04
updated: 2026-11-04
---

# equals & hashCode Contract

> [!abstract] In one sentence
> `equals` defines which objects are interchangeable and `hashCode` must agree with it (equal objects, equal hashes; unequal objects, hopefully different hashes) and must not change while the object sits in a hash-based collection — break either half and `HashMap` files the key under the wrong bucket, `HashSet` holds duplicates, and a Hibernate `Set` of children loses a child after `persist`.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You override `equals` on a `Point` class and forget `hashCode`. `new HashSet<>(List.of(new Point(1, 2), new Point(1, 2))).size()` — what does it return, and what does the default `hashCode` actually compute?

## Definition

The `Object.equals` contract (Javadoc): for non-null references, **reflexive** (`x.equals(x)`), **symmetric** (`x.equals(y) == y.equals(x)`), **transitive**, **consistent** (repeated calls return the same result while nothing used by `equals` changes), and `x.equals(null)` is `false`. The `hashCode` contract: consistent across calls while the object is unchanged, **equal objects must have equal hash codes**, and unequal objects *should* have different ones for performance. The defaults are identity: `Object.equals` is `==`, and `Object.hashCode` is the identity hash — a random number (Marsaglia xor-shift, `-XX:hashCode=5`) generated lazily on the first call and stored in the object's mark word (see [[Object Layout & Compact Headers]]). [[Records]] generate `equals`, `hashCode` and `toString` from all components via an `invokedynamic` bootstrap (`ObjectMethods`), comparing primitives by value, references by `equals`, and — the trap — arrays by identity. `String`, boxed numbers, `java.time`, `List`/`Set`/`Map` implementations, `Optional` and enums (identity, which is correct because instances are unique) all implement the contract.

## Problem solved

A hash-based collection locates a key in two steps: `hashCode` picks the bucket, `equals` confirms the match inside it ([[HashMap Internals]]). If equal objects can hash differently, a lookup searches the wrong bucket and misses; if hashes change after insertion, the key is filed under a bucket it no longer maps to. The contract is therefore not a style rule but the precondition of `HashMap.get`, `HashSet.contains`, `Collectors.groupingBy`, `distinct()`, Spring's cache keys, Kafka's key-based partitioning (which hashes serialised bytes, so it is unaffected by Java `hashCode` — but any in-process grouping by key is affected), and Hibernate's persistence context and `Set` associations. Defining `equals` is also the moment you decide what *identity* means for a type: value (two `Money(10, INR)` are the same), or entity (two `Customer` rows are the same only if they are the same row).

## How it works

A correct implementation pattern: check `this == o` (cheap and makes reflexivity obvious), check the type (`instanceof` with pattern matching, or `getClass()`), compare the significant fields using `==` for primitives (`Double.compare` for `double` to handle `NaN` and `-0.0`), `Objects.equals` for references and `Arrays.equals` for arrays. `hashCode` combines the same fields and no others: `31 * h + field` per field, or `Objects.hash(...)` when the call is not on a hot path (it boxes every primitive and allocates an `Object[]`). Cache the hash only if the object is immutable ([[Immutability in Java]]) — `String` does.

**`instanceof` vs `getClass()`.** With `instanceof`, a subclass instance can equal a superclass instance, which breaks symmetry once the subclass adds a field to `equals` (`Point.equals(ColorPoint)` is true, `ColorPoint.equals(Point)` is false). With `getClass()`, symmetry holds but a `Point` and a proxied `Point$$SpringCGLIB$$0` or a Hibernate proxy are never equal — the reason entity `equals` methods use `instanceof` (or Hibernate's `Hibernate.getClass`). The clean answer is Bloch's: prefer composition over inheritance for value types, and make value types `final` or records.

```mermaid
flowchart TD
    s["define equals/hashCode for a type"] --> kind{"value or entity?"}
    kind -->|"value: all fields matter"| rec{"can it be a record?"}
    rec -->|"yes"| r["record: generated equals/hashCode<br/>(arrays by identity!)"]
    rec -->|"no"| v["final class, all significant fields,<br/>cache hash if immutable"]
    kind -->|"entity: a database row"| id{"id assigned before persist?"}
    id -->|"yes (UUID, business key)"| bk["equals on id, hashCode on id"]
    id -->|"no (generated)"| gen["equals: same class and id != null<br/>and id equal; hashCode: constant<br/>or class-based"]
    v --> sub{"subclasses add state?"}
    sub -->|"yes"| comp["prefer composition;<br/>instanceof breaks symmetry"]
    sub -->|"no"| ok["instanceof pattern match is safe"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[equals & hashCode Contract — How it works.excalidraw]]
> [[equals & hashCode Contract — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

What the first half of the predict question looks like inside a `HashSet` (a `HashMap` underneath): two equal points with identity hashes land in different buckets, so the set never compares them.

> [!example] HashSet with equals overridden but hashCode left as identity
> ![[equals & hashCode Contract — HashSet with equals overridden but hashCode left as identity.excalidraw]]
> [[equals & hashCode Contract — HashSet with equals overridden but hashCode left as identity.excalidraw|Open in Excalidraw]] — size() == 2: equals is only called within a bucket, and the two equal points never share one

%% excalidraw-spec
{"kind": "grid", "title": "HashSet with equals overridden but hashCode left as identity", "col_labels": ["bucket", "0", "1", "2", "3", "4", "5", "6", "7"], "row_labels": ["identity hash", "Point(1,2) #a", "Point(1,2) #b"], "rows": [ ["", "", "", "", "", "", "", ""], ["", "", "x", "", "", "", "", ""], ["", "", "", "", "", "", "x", ""] ], "highlight": [ [1, 3], [2, 7] ], "caption": "size() == 2: equals is only called within a bucket, and the two equal points never share one"}
%%

The predict question, then: the set has size 2. The default `hashCode` is an identity hash assigned by the JVM on first call (not the address — objects move during GC) and stored in the object header, so two distinct `Point` instances almost never collide, and `equals` is never consulted.

## Code

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

class EqualityFacts {
    // value type by hand: instanceof pattern, Double.compare, hash cached because immutable
    static final class Money {
        private final long minor; private final String currency; private int hash;   // 0 = not computed
        Money(long minor, String currency) { this.minor = minor; this.currency = currency; }
        @Override public boolean equals(Object o) {
            return this == o || (o instanceof Money m && minor == m.minor && currency.equals(m.currency));
        }
        @Override public int hashCode() {
            int h = hash;
            if (h == 0) { h = 31 * Long.hashCode(minor) + currency.hashCode(); hash = h; }   // benign race, like String
            return h;
        }
    }

    // value type as a record: equals/hashCode/toString generated from the components
    record Coordinates(double lat, double lon) {}

    // Spot the bug: a record with an array component
    record Fingerprint(byte[] bytes) {}
    static boolean recordArrayTrap() {
        return new Fingerprint(new byte[]{1, 2}).equals(new Fingerprint(new byte[]{1, 2}));   // false: arrays by identity
    }
    record FingerprintFixed(byte[] bytes) {
        FingerprintFixed { bytes = bytes.clone(); }
        @Override public boolean equals(Object o) { return o instanceof FingerprintFixed f && Arrays.equals(bytes, f.bytes); }
        @Override public int hashCode() { return Arrays.hashCode(bytes); }
    }

    // JPA-style entity with a generated id: equal only when both persisted with the same id
    static class Customer {
        Long id; String email;
        @Override public boolean equals(Object o) {
            return this == o || (o instanceof Customer c && id != null && id.equals(c.id));
        }
        @Override public int hashCode() { return Customer.class.hashCode(); }   // stable across persist(); fine for small sets
    }

    // the mutable-key failure, measured
    static final class MutableKey {
        int v; MutableKey(int v) { this.v = v; }
        @Override public boolean equals(Object o) { return o instanceof MutableKey k && k.v == v; }
        @Override public int hashCode() { return Integer.hashCode(v); }
    }
    static boolean lostInSet() {
        Set<MutableKey> s = new HashSet<>();
        MutableKey k = new MutableKey(1);
        s.add(k);
        k.v = 2;
        return !s.contains(k) && s.size() == 1 && s.stream().anyMatch(x -> x == k);   // present but unreachable
    }

    // Objects.hash is convenient and allocates; the manual form does not
    static int hashBoxed(long a, int b) { return Objects.hash(a, b); }          // Object[] + two boxes per call
    static int hashManual(long a, int b) { return 31 * Long.hashCode(a) + b; }
}
```

**Spot the bug:** `Fingerprint` — a record compares reference components with `equals`, and `byte[].equals` is identity, so two fingerprints with the same bytes are unequal and hash differently. Override both (as `FingerprintFixed` does) or store a `List<Byte>`/`ByteBuffer`, or better a `HexFormat` string.

## Performance characteristics

| Implementation | Cost per `hashCode` | Cost per `equals` | Note |
|---|---|---|---|
| identity (default) | first call: generate and CAS into the mark word; then a header read | pointer compare | inflates/displaces the mark word under biased or thin locking — see [[Object Layout & Compact Headers]] |
| `String` | cached after first computation (`hash` field) | length check, then byte compare (intrinsic) | the reason `String` keys are cheap |
| record | one `invokedynamic` call site per class, then field-by-field | field-by-field, `equals` on references | arrays by identity |
| `Objects.hash(a, b, c)` | varargs `Object[]` + boxing per primitive | — | fine for DTOs, avoid in hot loops |
| manual `31 * h + f` | a few multiplies | — | what records and IDEs generate |
| `Objects.equals(a, b)` | — | null-safe `==` then `equals` | no allocation |
| `BigDecimal` | depends on scale | `2.0` and `2.00` are **not** equal | use `compareTo`, or `stripTrailingZeros` first |
| `URL` | DNS resolution of the host | DNS resolution | never use `URL` as a key; use `URI` |

## Pitfalls

> [!warning] Common mistakes
> - Overriding `equals` without `hashCode` (or the reverse): `HashSet` keeps duplicates, `HashMap.get` misses.
> - Mutable fields in `equals`/`hashCode` of a key: the entry becomes unreachable after mutation. Keys should be immutable, or the fields used must be.
> - `instanceof` in a non-final class whose subclasses add fields: symmetry breaks. `getClass()` instead breaks equality against proxies (CGLIB, Hibernate).
> - Lombok `@Data`/`@EqualsAndHashCode` on JPA entities: every field, including lazy collections and back-references, so `hashCode` triggers lazy loading and bidirectional relationships recurse into `StackOverflowError`. Use `@EqualsAndHashCode(onlyExplicitlyIncluded = true)` or write it.
> - Entity `hashCode` based on a generated id: `0` before `persist`, something else after; a child added to a `Set` before flush is lost after. Use a constant or class hash, a business key, or assign UUIDs in the constructor.
> - `record` with an array component; `record` with a mutable component (a `List` you later modify) — the hash moves.
> - `double` fields compared with `==`: `NaN != NaN` breaks reflexivity, `0.0 == -0.0` breaks consistency with `Double.equals`. Use `Double.compare`.
> - `BigDecimal.equals` includes scale: `new BigDecimal("2.0").equals(new BigDecimal("2.00"))` is false — see [[Boxing, Integer Cache & Numeric Pitfalls]].
> - `equals(Point o)` overload instead of `equals(Object o)` override: silently never called by collections. Always `@Override`.
> - `hashCode` returning a constant is *legal* and turns every map into a list (or a tree, after treeify). Tests that check "contract holds" pass; latency does not.

## How it shows up at work

In a Boot 3 service the contract is exercised in places you do not write: `@Cacheable` builds a `SimpleKey` from the method arguments, so a DTO parameter without `equals`/`hashCode` means every call is a cache miss; `Collectors.groupingBy` and `distinct()` over response objects need it; Spring Security compares `GrantedAuthority`s with `equals`; and Micrometer `Tags` are deduplicated by `equals`. Hibernate is where it bites hardest: `@OneToMany Set<Order>` with Lombok `@Data` on `Order` makes `persist` change the child's hash (`id` from `null` to a value), so `customer.getOrders().contains(order)` turns false while the order is still in the set — the "missing child" bug in the [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]] note. In a Kafka consumer, deduplicating events by an `EventKey(tenantId, eventId)` record is the correct use of a record; grouping by a key that includes a `byte[]` payload hash is the array trap above. Under a memory limit, the `hash` cache field in `Money` costs 4 bytes per instance; worth it for keys, not for every DTO.

## Interview questions

1. **State the `equals`/`hashCode` contract.** Reflexive, symmetric, transitive, consistent, false for null; equal objects have equal hash codes; hash stable while unchanged.
2. **What happens if you override `equals` only?** Equal objects land in different buckets: `HashSet` keeps both, `HashMap.get` misses, `contains` lies.
3. **What does the default `hashCode` return?** A lazily generated random identity hash stored in the object header — not the address, since objects move.
4. **`instanceof` or `getClass()` in `equals`?** `instanceof` allows subclass equality and can break symmetry when subclasses add state; `getClass()` is strict and breaks against proxies. Prefer final value types or records.
5. **How do records implement `equals`?** All components, primitives by value, references by `equals`, arrays by identity, via an `invokedynamic` bootstrap.
6. **How would you implement `equals` on a JPA entity?** Same class (`instanceof`), `id != null`, ids equal; `hashCode` constant or class-based so it does not change on persist, or assign the id client-side.
7. **Why is `Objects.hash` slower than a manual hash?** Varargs array allocation and boxing of primitives on every call.
8. **Can two unequal objects share a hash code?** Yes; that is a collision and the map resolves it with `equals` in the bucket. The reverse (equal objects, different hashes) is the contract violation.

## Related

### Prerequisites
- [[Object Layout & Compact Headers]] — where the identity hash lives
- [[Records]] — the generated implementation and its array trap

### Builds on this
- [[HashMap Internals]] — the two-step lookup the contract enables
- [[Comparable & Comparator]] — the ordering contract that should agree with `equals`
- [[Immutability in Java]] — why keys should not change
- [[Boxing, Integer Cache & Numeric Pitfalls]] — `BigDecimal.equals` and boxed `==`
- [[JPA & Hibernate Pitfalls — N+1, Lazy Loading, OSIV]] — entity equality and `Set` associations
- [[Pattern Matching]] — `o instanceof Money m` in `equals`

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can write a correct equals/hashCode pair for a value class on a whiteboard without an IDE
- [ ] I can explain the instanceof vs getClass trade-off with the Point/ColorPoint example
- [ ] I can explain the JPA entity equality problem and two fixes
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our entities use Lombok `@Data`, and has the "child missing from set after persist" bug happened?
- [ ] Are any `@Cacheable` keys DTOs without `equals`, making the cache a no-op?
