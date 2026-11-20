---
title: "Boxing, Integer Cache & Numeric Pitfalls"
type: concept
category: Java Internals
tags: [concept, java-internals, numerics, boxing]
aliases: [Autoboxing, Integer cache, IntegerCache, Unboxing NPE, Integer overflow, BigDecimal pitfalls, Numeric promotion]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Object Layout & Compact Headers]]", "[[HashMap Internals]]", "[[String Internals & String Pool]]", "[[equals & hashCode Contract]]", "[[Comparable & Comparator]]", "[[Streams API]]", "[[Generics & Wildcards]]", "[[Core Java Interview Questions]]"]
summary: "Autoboxing is a compiler rewrite to Integer.valueOf / intValue, so every boxed number is an object with identity, allocation cost and a null state: == compares references except in the -128..127 cache, unboxing a null throws, overloads like List.remove(int) silently pick the primitive, int arithmetic wraps on overflow, and money in double or in BigDecimal.equals is a bug — the note collects the rules and the fixes (compare with equals/compareTo, Math.*Exact, long paise or scaled BigDecimal with HALF_EVEN)."
created: 2026-11-10
updated: 2026-11-10
---

# Boxing, Integer Cache & Numeric Pitfalls

> [!abstract] In one sentence
> `Integer i = 5` compiles to `Integer.valueOf(5)` and `int j = i` to `i.intValue()`; because the box is a real object, `==` is reference equality (true only inside the `-128..127` cache), a `null` box explodes the moment it is unboxed, overload resolution prefers the primitive, and every boxed element in a collection costs 16 bytes plus a pointer — while on the primitive side `int` wraps silently at `2³¹ − 1` and `double` cannot represent `0.1`, which is why money is `long` paise or a scaled `BigDecimal`.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `Integer a = 127, b = 127; Integer c = 128, d = 128;` — what do `a == b` and `c == d` print, and what single line of the JDK decides it? Then: `List<Integer> list = new ArrayList<>(List.of(10, 20, 30)); list.remove(1);` — which element is gone, and how would you remove the *value* 1?

## Definition

- **Boxing** converts a primitive to its wrapper (`int` → `Integer`, `long` → `Long`, `char` → `Character`, `boolean` → `Boolean`, …); **unboxing** goes back. The compiler inserts the calls (JLS §5.1.7/§5.1.8): boxing becomes `Integer.valueOf(x)`, unboxing becomes `x.intValue()`. Nothing in the JVM knows about autoboxing; it is pure `javac` sugar.
- **The caches.** `Integer.valueOf` returns a shared instance for `-128..127` (`IntegerCache`; only the upper bound is configurable, with `-XX:AutoBoxCacheMax=<n>`, which sets the `java.lang.Integer.IntegerCache.high` property the class reads at initialisation). `Long`, `Short` and `Byte` cache `-128..127` with no knob, `Character` caches `0..127`, `Boolean` has exactly two instances, `Float` and `Double` cache nothing. Outside the cache every `valueOf` allocates.
- **Constructors are gone in spirit.** `new Integer(5)` is `@Deprecated(forRemoval = true)` since Java 16 (deprecated since 9); it always allocates, bypassing the cache, which is why it was deprecated.
- **Where unboxing happens.** Arithmetic (`+ - * / %`, unary `-`, `++`), comparisons with a primitive operand (`<`, `==` when *one* side is primitive), `switch` on a wrapper, `if (Boolean)`, array index, the conditional operator `? :` when the branches are a primitive and a wrapper (binary numeric promotion), and assignment to a primitive variable. `==` between **two wrappers** does not unbox: it compares references.
- **Overload resolution** runs in three phases (JLS §15.12.2): first without boxing or varargs, then with boxing, then with varargs. A method with an `int` parameter therefore beats one with `Integer` or `Object` whenever an `int` argument is passed.
- **Primitive facts that bite.** `int` is 32-bit two's complement and wraps silently on overflow; `long` is 64-bit; `float`/`double` are IEEE 754 binary and cannot represent most decimal fractions exactly; integer division truncates toward zero and `%` takes the sign of the dividend; `Math.abs(Integer.MIN_VALUE)` is negative; narrowing casts truncate (`(int) 3.9e10` saturates to `Integer.MAX_VALUE`, `(byte) 200` is `-56`).

## Problem solved

Generics erase to `Object`, so `List<int>` cannot exist; boxing lets primitives flow into collections, streams, `Optional`, reflection and `Map` keys without hand-written `Integer.valueOf` everywhere. The wrapper also gives a number a third state — `null`, "absent" — which DTOs and JPA entities rely on. The cache exists so that the overwhelmingly common small values (loop counters, flags, status codes) do not allocate at all. The cost is that two concepts, *value* and *object*, now look identical in source, and the compiler quietly picks one of them for you.

## How it works

```mermaid
flowchart TD
    src["Integer i = 42;"] --> vo["Integer.valueOf(42)"]
    vo --> rng{"-128 <= 42 <= high?"}
    rng -->|"yes"| cache["IntegerCache.cache[42 + 128]<br/>shared instance"]
    rng -->|"no"| alloc["new Integer(42)<br/>fresh object, 16 bytes"]
    cache --> ref["reference stored in i"]
    alloc --> ref
    ref --> use{"how is i used?"}
    use -->|"i == j (both Integer)"| id["reference comparison<br/>true only inside the cache"]
    use -->|"i == 42 or i + 1"| unbox["i.intValue()<br/>NullPointerException if i is null"]
    use -->|"i.equals(j)"| eq["value comparison<br/>false if j is a Long"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Boxing, Integer Cache & Numeric Pitfalls — How it works.excalidraw]]
> [[Boxing, Integer Cache & Numeric Pitfalls — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The cache is filled once, when `Integer` is initialised: an `Integer[]` of 256 (or more) instances, indexed by `value + 128`. The lookup is a bounds check and an array read, which the JIT inlines; the allocation path is a normal `new` that escape analysis can eliminate when the box never leaves the compiled method — which is why a tight `for (Integer k = 0; k < n; k++)` loop is slower than `int` but not *allocating* per iteration once C2 compiles it. In a collection the box always escapes, so a `List<Integer>` of a million distinct values really holds a million objects.

Overflow is not a boxing matter but it lives in the same mental drawer. Two's complement makes the top bit a sign bit; adding one to the largest positive value carries into it:

> [!example] Byte overflow: 127 + 1 wraps to -128 in two's complement
> ![[Boxing, Integer Cache & Numeric Pitfalls — Byte overflow- 127 + 1 wraps to -128 in two's complement.excalidraw]]
> [[Boxing, Integer Cache & Numeric Pitfalls — Byte overflow- 127 + 1 wraps to -128 in two's complement.excalidraw|Open in Excalidraw]] — the carry lands in the sign bit; int and long wrap the same way at 2^31 and 2^63, and the JVM never throws

%% excalidraw-spec
{"kind": "bits", "title": "Byte overflow: 127 + 1 wraps to -128 in two's complement", "rows": [{"label": "127", "bits": "01111111"}, {"label": "+ 1", "bits": "00000001"}, {"label": "= -128", "bits": "10000000"}], "highlight_cols": [0], "caption": "the carry lands in the sign bit; int and long wrap the same way at 2^31 and 2^63, and the JVM never throws"}
%%

Floating point is the other silent one: `0.1` is stored as the nearest binary fraction (`0.1000000000000000055…`), so `0.1 + 0.2 == 0.3` is `false` and a running sum of amounts drifts. `BigDecimal` stores an unscaled `BigInteger` plus an `int` scale, which is exact but makes `equals` compare the scale too (`2.0` and `2.00` are not `equals`, yet `compareTo` returns 0).

## Code

The cache and the comparison rules, as a runnable demonstration:

```java
import java.util.*;

class BoxingDemo {
    public static void main(String[] args) {
        Integer a = 127, b = 127;        // Integer.valueOf(127) twice -> same cached object
        Integer c = 128, d = 128;        // outside the cache -> two objects
        System.out.println(a == b);      // true
        System.out.println(c == d);      // false  (reference comparison)
        System.out.println(c.equals(d)); // true   (value comparison)
        System.out.println(c == 128);    // true   (one side primitive -> c is unboxed)

        Long big = 128L;
        System.out.println(big.equals(128));      // false: Integer is never equal to a Long
        System.out.println(big.equals(128L));     // true
        System.out.println(big == 128);           // true: unboxed, then int widened to long

        Map<Long, String> byId = new HashMap<>();
        byId.put(1L, "ledger");
        System.out.println(byId.get(1));          // null: the key 1 boxes to Integer, which never equals Long(1)
        System.out.println(byId.get(1L));         // ledger

        List<Integer> list = new ArrayList<>(List.of(10, 20, 30, 1));
        list.remove(1);                           // overload remove(int index): removes 20
        list.remove(Integer.valueOf(1));          // remove(Object): removes the value 1
        System.out.println(list);                 // [10, 30]
    }
}
```

The unboxing `NullPointerException`, and the three idioms that avoid it:

```java
import java.util.*;

class Counters {
    private final Map<String, Integer> hits = new HashMap<>();

    int hitsForBuggy(String key) {
        return hits.get(key);                       // NPE when the key is absent: null.intValue()
    }

    int hitsFor(String key) {
        return hits.getOrDefault(key, 0);           // idiom 1: default on read
    }

    void record(String key) {
        hits.merge(key, 1, Integer::sum);           // idiom 2: merge instead of get-then-put
    }

    int total() {
        return hits.values().stream().mapToInt(Integer::intValue).sum();   // idiom 3: unbox once, sum primitives
    }

    static int pick(boolean flag, Integer fallback) {
        // the conditional operator promotes to int when one branch is int: NPE if fallback is null and flag is false
        return flag ? 1 : fallback;
    }
}
```

Overflow, saturation and the exact-arithmetic helpers:

```java
import java.util.*;

class Overflow {
    static int midpointBuggy(int lo, int hi) {
        return (lo + hi) / 2;                       // wraps negative when lo + hi > Integer.MAX_VALUE
    }

    static int midpoint(int lo, int hi) {
        return lo + (hi - lo) / 2;                  // or (lo + hi) >>> 1 for non-negative values
    }

    static long safeSum(int a, int b) {
        return (long) a + b;                        // widen *before* adding, not after
    }

    static int checkedSum(int a, int b) {
        return Math.addExact(a, b);                 // throws ArithmeticException instead of wrapping
    }

    static void facts() {
        System.out.println(Integer.MAX_VALUE + 1);          // -2147483648
        System.out.println(Math.abs(Integer.MIN_VALUE));    // -2147483648: still negative
        System.out.println((int) 3.9e10);                   // 2147483647: narrowing from double saturates
        System.out.println((byte) 200);                     // -56: narrowing between integral types truncates
        System.out.println(-7 / 2 + " " + -7 % 2);          // -3 -1: truncation toward zero, remainder keeps the sign
        System.out.println(Math.floorMod(-7, 2));           // 1: what you usually want for cyclic indices
        System.out.println(0.1 + 0.2 == 0.3);               // false
        System.out.println(1 << 32);                        // 1: shift distance is taken mod 32 for int
    }

    // the comparator trap: a - b overflows for far-apart values and breaks the sort contract
    static final Comparator<int[]> BY_START_BUGGY = (x, y) -> x[0] - y[0];
    static final Comparator<int[]> BY_START = (x, y) -> Integer.compare(x[0], y[0]);
}
```

Money, the fintech version. Either keep amounts as `long` minor units (paise) and convert at the edges, or use `BigDecimal` with an explicit scale and rounding mode — never `double`, and never `BigDecimal.equals` for "same amount":

```java
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.util.*;

record Money(long paise) {                                   // minor units: exact, cheap, sums with long arithmetic
    static Money ofRupees(String decimal) {
        return new Money(new BigDecimal(decimal).movePointRight(2).setScale(0, RoundingMode.HALF_EVEN).longValueExact());
    }
    Money plus(Money o) { return new Money(Math.addExact(paise, o.paise)); }
    BigDecimal toRupees() { return BigDecimal.valueOf(paise, 2); }   // unscaled value + scale, no double in between
}

class BigDecimalRules {
    static final BigDecimal GST = new BigDecimal("0.18");         // String constructor: exact

    static BigDecimal tax(BigDecimal amount) {
        return amount.multiply(GST).setScale(2, RoundingMode.HALF_EVEN);   // banker's rounding, scale fixed
    }

    static boolean sameAmount(BigDecimal a, BigDecimal b) {
        return a.compareTo(b) == 0;                              // 2.0 and 2.00: compareTo says equal, equals says not
    }

    static void traps() {
        System.out.println(new BigDecimal(0.1));                 // 0.1000000000000000055511151231257827…: the double, exactly
        System.out.println(BigDecimal.valueOf(0.1));             // 0.1: goes through Double.toString, usually what you meant
        System.out.println(new BigDecimal("2.0").equals(new BigDecimal("2.00")));   // false
        System.out.println(new BigDecimal("2.0").hashCode() == new BigDecimal("2.00").hashCode());   // false: never a HashMap key without stripTrailingZeros
        BigDecimal third = BigDecimal.ONE.divide(new BigDecimal("3"), 10, RoundingMode.HALF_EVEN);   // divide needs a scale or it throws on 0.333…
        System.out.println(third);
        Set<BigDecimal> keys = new TreeSet<>(List.of(new BigDecimal("2.0"), new BigDecimal("2.00")));   // TreeSet uses compareTo: one element
        System.out.println(keys.size());
    }
}
```

Boxing in streams and collections, and the locking trap:

```java
import java.util.*;
import java.util.stream.*;

class BoxingCost {
    static long sumBoxed(List<Integer> xs) {
        return xs.stream().reduce(0, Integer::sum);          // every partial sum is boxed again
    }

    static long sumPrimitive(List<Integer> xs) {
        return xs.stream().mapToInt(Integer::intValue).asLongStream().sum();   // IntStream/LongStream: no boxes after the first unbox
    }

    static int[] squares(int n) {
        return IntStream.range(0, n).map(i -> i * i).toArray();   // never leaves the primitive world
    }

    static List<Integer> boxedSquares(int n) {
        return IntStream.range(0, n).map(i -> i * i).boxed().toList();   // explicit boundary: boxes once, on purpose
    }

    private final Map<Long, Object> locks = new HashMap<>();

    void lockBuggy(Long accountId) {
        synchronized (accountId) {                             // boxes inside the cache are shared JVM-wide:
            // every caller with an id in -128..127 contends on the same object; ids > 127 are distinct per valueOf
        }
    }

    void lockProperly(Long accountId) {
        Object lock = locks.computeIfAbsent(accountId, k -> new Object());   // or a striped lock / Redis lock across pods
        synchronized (lock) {
            // critical section
        }
    }
}
```

## Performance characteristics

| Representation | Memory per element (compressed oops) | Arithmetic | Notes |
|---|---|---|---|
| `int` local / `int[]` | 4 bytes | native | `int[1_000_000]` ≈ 4 MB |
| `Integer` in `ArrayList<Integer>` | 16-byte object + 4-byte reference | unbox + box per op | ≈ 20 MB for a million values, plus GC pressure; still 16 bytes with compact headers because objects are 8-byte aligned ([[Object Layout & Compact Headers]]) |
| `Long` in `Map<Long, V>` key | 24-byte object (16 with compact headers) + entry | hash via unbox | `HashMap.Node` adds 32 bytes per entry ([[HashMap Internals]]) |
| `Stream<Integer>` reduce | one box per intermediate result | — | use `IntStream`/`LongStream`, `mapToInt`, `summingInt` |
| `BigDecimal` | ~40 bytes + `BigInteger` for large values | slow, exact | fine for amounts; not for a hot inner loop |
| `double` | 8 bytes | fast, inexact | never for money, fine for metrics and scores |

Escape analysis removes boxes that stay inside one compiled method, so micro-benchmarks that show "boxing is free" are measuring that. The cost appears where the box must exist: collection elements, map keys, fields, lambdas capturing boxed values, and any value returned through a generic signature.

## Pitfalls

> [!warning] What goes wrong
> - `==` on two wrappers. Works in tests with small numbers, fails in production at 128. Compare with `equals` or unbox deliberately with `intValue()`/`longValue()`.
> - `equals` across wrapper types: `Integer.valueOf(1).equals(1L)` is `false`. The JSON layer makes this real — Jackson gives you `Integer` for a small number and `Long` for a big one when the target is `Object`.
> - Unboxing `null`: `int x = map.get(k)`, `if (dto.getActive())`, `return cond ? 1 : nullableInteger`, `for (int v : listWithNulls)`. Read with `getOrDefault`, use `Boolean.TRUE.equals(flag)`, keep the branches of `? :` the same type.
> - Overload surprise: `list.remove(1)` is by index; `Set.remove(1)` on a `Set<Long>` removes nothing because `Integer(1)` never equals `Long(1)`; `map.get(1)` on `Map<Long, …>` is always `null`.
> - `a - b` comparators and `(lo + hi) / 2` midpoints overflow; use `Integer.compare` and `lo + (hi - lo) / 2`.
> - `Math.abs(Integer.MIN_VALUE)` is negative, so `Math.abs(hash) % n` can be negative; use `Math.floorMod(hash, n)` or mask with `& 0x7fffffff`.
> - `long total = count * price` where both are `int`: the multiplication wraps *before* the widening. Cast an operand first.
> - `new BigDecimal(double)`, `BigDecimal.equals`, `divide` without a scale, `double` for amounts, `Math.round` on a double that is already inexact.
> - `synchronized (someInteger)` or `synchronized (someString)`: shared cached instances make unrelated code contend on the same monitor.
> - Hashing boxed keys: `Long.hashCode` is `(int)(value ^ (value >>> 32))`, so sequential ids hash sequentially — fine for `HashMap`, but a bad choice if you derive a partition from it without mixing ([[HashMap Internals]] spreads the high bits for you).

## How it shows up at work

- **Ledger amounts.** Postgres `numeric(19,2)` maps to `BigDecimal`; the entity field is `BigDecimal` with `@Column(precision = 19, scale = 2)`, every arithmetic step calls `setScale(2, RoundingMode.HALF_EVEN)`, and equality checks use `compareTo`. Interest and GST are computed from `String`-constructed constants. A `double` anywhere in that path is a review-blocker.
- **JSON payloads into `Map<String, Object>`.** Jackson deserialises `42` as `Integer`, `4200000000` as `Long`, `4.2` as `Double` (or `BigDecimal` with `DeserializationFeature.USE_BIG_DECIMAL_FOR_FLOATS`). A `(Long) payload.get("accountId")` cast throws `ClassCastException` for small ids — read through `((Number) v).longValue()` or bind to a typed DTO.
- **DTO fields.** `Integer`/`Long`/`Boolean` mean "optional, may be absent"; `int`/`long`/`boolean` mean "always present, defaults to 0/false". A request DTO with `int limit` cannot tell "client sent 0" from "client sent nothing"; a `@NotNull Integer limit` can.
- **JPA ids.** `Long id` is `null` before the first `persist`; `long id` would be `0` and `isNew()` in Spring Data decides persist-versus-merge from it ([[Spring Data JPA Repositories]]).
- **Kafka and sharding.** A partition chosen as `Math.abs(key.hashCode()) % partitions` goes negative for `Integer.MIN_VALUE`; the Kafka client uses `murmur2` with a mask for exactly this reason.
- **Pod memory.** A cache of `Map<Long, Long>` with ten million entries is ~600 MB of boxes and nodes; an `Eclipse Collections` `LongLongHashMap` or two `long[]` arrays is ~160 MB. When the container limit is 1 GiB, this is the difference between a healthy pod and an `OOMKilled` restart loop.

## Interview questions

1. **Why is `Integer a = 127, b = 127; a == b` true but false for 128?** Autoboxing calls `Integer.valueOf`, which returns cached instances for `-128..127` and allocates otherwise; `==` on two references compares identity. Compare with `equals`.
2. **Can you change the cache range?** The upper bound of the `Integer` cache only: `-XX:AutoBoxCacheMax=1000` (or the `java.lang.Integer.IntegerCache.high` property). `Long`, `Short`, `Byte`, `Character` are fixed; `Double`/`Float` are not cached at all.
3. **Where can a `NullPointerException` come from in a line with no method call?** Any unboxing site: assignment to a primitive, arithmetic, comparison with a primitive, `if` on a `Boolean`, `switch` on a wrapper, the conditional operator, enhanced `for` over a collection with `null` elements.
4. **`list.remove(1)` on a `List<Integer>` — index or value?** Index: overload resolution picks `remove(int)` in phase one, before boxing is considered. Use `remove(Integer.valueOf(1))` or `removeIf`.
5. **How do you detect integer overflow?** Java never throws on `+`, `-`, `*`; use `Math.addExact`/`multiplyExact`/`toIntExact`, widen to `long` before the operation, or check the sign trick (`((a ^ r) & (b ^ r)) < 0` for addition).
6. **Why not `double` for money, and what is wrong with `BigDecimal.equals`?** Binary floating point cannot represent decimal fractions exactly, so sums drift and rounding is unpredictable; `BigDecimal` is exact but `equals` includes the scale (`2.0 ≠ 2.00`) — use `compareTo`, fix the scale with `setScale` and a `RoundingMode`, construct from `String` or `valueOf(long, scale)`.
7. **What does `Math.abs(Integer.MIN_VALUE)` return and why does it matter?** `Integer.MIN_VALUE` — there is no positive counterpart in two's complement. Anything that does `Math.abs(hash) % n` can go negative; use `floorMod`.
8. **What is the memory cost of `List<Integer>` versus `int[]`?** About five times: each `Integer` is a 16-byte object (8-byte alignment keeps it 16 even with compact headers) plus a 4-byte reference, versus 4 bytes per `int`, plus GC work for the objects. Prefer primitive arrays, `IntStream`, or a primitive-specialised collection library for large numeric data.

## Related

### Prerequisites
- [[String Internals & String Pool]] — the same identity-versus-value story for strings and the intern pool
- [[equals & hashCode Contract]] — why `equals` across wrapper types is false and why `BigDecimal` is a bad map key

### Builds on this
- [[Object Layout & Compact Headers]] — the exact bytes a boxed `Integer` or `Long` costs
- [[HashMap Internals]] — how boxed keys hash and why the high bits are spread
- [[Streams API]] and [[Collectors]] — `IntStream`, `mapToInt`, `summingInt`, `boxed()`
- [[Generics & Wildcards]] — why primitives cannot be type arguments
- [[Comparable & Comparator]] — `Integer.compare` instead of subtraction
- [[Immutability in Java]] — wrappers and `BigDecimal` are immutable value types

### Questions it answers
- [[Core Java Interview Questions]] — the boxing and numeric questions
- [[Coding Exercises — Java & Spring]] — the record-based DTO mapping exercise uses `Money`

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed. Start with what `Integer i = 5;` compiles to.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can list five places where unboxing happens implicitly
- [ ] I can name when NOT to use a wrapper (hot loops, large collections, map keys for numeric data)
- [ ] I can write the overflow-safe midpoint, comparator and sum from memory
- [ ] I can explain to a colleague why `BigDecimal.equals` is wrong for amounts and what to use instead

## Open questions
- [ ] Run `java -XX:AutoBoxCacheMax=1000` on the first demo and confirm `c == d` flips to true. Does the `Long` comparison change? (It should not.)
- [ ] Write the JMH benchmark for `sumBoxed` versus `sumPrimitive` on a million elements and note the allocation rate from `-prof gc`.
- [ ] Where in the ledger code base does an amount cross from `BigDecimal` to `double` or `float`? (Search for `.doubleValue()`.)

Sources: https://docs.oracle.com/javase/specs/jls/se21/html/jls-5.html#jls-5.1.7 · https://docs.oracle.com/javase/specs/jls/se21/html/jls-15.html#jls-15.12.2 · https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/Integer.html#valueOf(int) · https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/math/BigDecimal.html
