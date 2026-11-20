---
title: "Pattern Matching"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Pattern matching for instanceof, Record patterns, Type patterns, JEP 394, JEP 440, JEP 441, Guards, Flow scoping, Primitive patterns]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 14]]", "[[Java 16]]", "[[Java 17]]", "[[Java 19]]", "[[Java 21]]", "[[Java 22]]", "[[Java 23]]", "[[Java 25]]", "[[Records]]", "[[Sealed Classes]]", "[[Switch Expressions & Patterns]]", "[[var & Local Type Inference]]", "[[Generics & Wildcards]]", "[[Spring Kafka Essentials]]"]
summary: "Pattern matching lets a test and a destructuring happen in one step — a type pattern (`o instanceof String s`, final in 16, JEP 394) binds a typed variable when the test succeeds, a record pattern (`Point(int x, int y)`, final in 21, JEP 440) deconstructs a record and nests, and both work as case labels in switch (final in 21, JEP 441) with `when` guards and a `case null`; bindings use flow scoping, cases are checked for dominance and exhaustiveness, and the next step — primitive type patterns — has been in preview from 23 through 27."
created: 2026-11-04
updated: 2026-11-04
---

# Pattern Matching

> [!abstract] In one sentence
> A pattern is a test plus a set of bindings — "is this an `OrderPlaced(Customer(id, tier), amount)`? if so, here are `id`, `tier` and `amount`" — and once `instanceof` and `switch` accept patterns, the cast-after-check idiom disappears, nested data is pulled apart in one expression, and the compiler can verify that a switch over a sealed type handles every shape.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `if (!(o instanceof String s)) return; System.out.println(s.length());` — does `s` exist on the second line? And in `switch (o) { case CharSequence cs -> …; case String s -> …; }`, which line does the compiler reject and why?

## Definition

A **pattern** is a syntactic form that is matched against a value and, on success, introduces **pattern variables** (bindings). Java has three kinds as of 21: the **type pattern** `String s` (matches when the value is a non-null `String`; final in [[Java 16]], JEP 394, after previews in 14 and 15), the **record pattern** `Point(int x, int y)` (matches a record and recursively matches its components; final in [[Java 21]], JEP 440, after a [[Java 19]] preview), and the `var` pattern inside record patterns (`Point(var x, var y)`, type inferred). Patterns appear in two places: as the right operand of `instanceof`, and as **case labels** in `switch` ([[Java 21]], JEP 441, previewed from [[Java 17]]), where a case may carry a **guard** `when <boolean>` and where `case null` is allowed. Pattern variables use **flow scoping**: a binding is in scope exactly where the compiler can prove the pattern matched, including after an early `return` from a negated test. [[Java 22]] added unnamed pattern variables `_` (JEP 456). **Primitive type patterns** (`case int i`, `o instanceof byte b` with range checks) have been in preview since [[Java 23]] (JEP 455) and are still preview in 27 (JEPs 488, 507, 530, 532) — not usable on 21.

## Problem solved

The pre-16 idiom `if (o instanceof Foo) { Foo f = (Foo) o; … }` repeats the type, invites a mismatch between test and cast, and offers no help with nested data: reading `event.customer().address().pin()` needs three null-safe steps and a type check at each level if the types are open. Pattern matching makes the test *produce* the typed, destructured value, so the code says what shape it expects and the compiler checks the rest. With [[Sealed Classes]] and [[Records]] it gives Java the "define the data as a closed set of shapes, process it with exhaustive matches" style, in which adding a shape makes the compiler list every place that must change.

## How it works

`o instanceof String s` compiles to the same `instanceof` + `checkcast` as before; the novelty is in the compiler's scoping rules. A pattern variable is **definitely matched** in the true branch of the test, and the compiler tracks that through `&&`, `!`, `?:`, `if` without `else` plus an early exit — which is why `if (!(o instanceof String s)) return;` leaves `s` in scope afterwards. A record pattern is a type test followed by accessor calls and nested matches; a nested pattern that fails makes the whole pattern fail, and a `null` component matches only a nested `var` or type pattern that is total for the component type, never a nested record pattern. A pattern `switch` compiles to an `invokedynamic` `typeSwitch` call (`java.lang.runtime.SwitchBootstraps`) that returns the index of the first case whose type matches; guards are then evaluated in order and a failing guard falls to the next case. Three compile-time checks keep it honest: **dominance** (a case that can never match because an earlier unguarded case already covers it is an error — `case CharSequence cs` before `case String s`), **exhaustiveness** (a switch *expression*, and any switch using patterns or `null`, must cover all possible values: a `default`, a total type pattern, or every permitted subtype of a sealed type / every constant of an enum), and the rule that pattern variables cannot be assigned inside the case. A pattern switch over a selector that is `null` throws `NullPointerException` unless there is a `case null` (or `case null, default`).

```mermaid
flowchart TD
    v["value o"] --> n{"o == null?"}
    n -->|"yes"| cn{"case null present?"}
    cn -->|"yes"| nb["null branch"]
    cn -->|"no"| npe["NullPointerException"]
    n -->|"no"| ts["typeSwitch: first case<br/>whose type matches"]
    ts --> rp{"record pattern?<br/>deconstruct components,<br/>match nested"}
    rp -->|"nested fails"| ts
    rp -->|"ok"| g{"guard when ... true?"}
    g -->|"no"| ts
    g -->|"yes"| body["case body, bindings in scope"]
    ts -->|"none matched"| ex["impossible if exhaustive<br/>(MatchException for new variant)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Pattern Matching — How it works.excalidraw]]
> [[Pattern Matching — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Code

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

class PatternFacts {
    sealed interface Event permits OrderPlaced, OrderCancelled, Heartbeat {}
    record Customer(String id, String tier) {}
    record OrderPlaced(Customer customer, long paise) implements Event {}
    record OrderCancelled(String orderId, String reason) implements Event {}
    record Heartbeat() implements Event {}

    // type pattern in instanceof (16): the binding is in scope wherever the test is known to be true,
    // including after a negated early return (flow scoping)
    static int length(Object o) {
        if (!(o instanceof String s)) return -1;
        return s.length();
    }

    // record patterns (21), nested, with guards (when) and an explicit null case
    static String route(Event e) {
        return switch (e) {
            case null -> "ignored null";                              // without this, switch throws NPE
            case OrderPlaced(Customer(var id, var tier), long p) when p > 100_000 && tier.equals("GOLD")
                -> "priority " + id;
            case OrderPlaced(Customer c, long p) when p > 100_000 -> "manual review " + c.id();
            case OrderPlaced op -> "standard " + op.customer().id();  // the unguarded case must come last
            case OrderCancelled(String orderId, String reason) -> "cancel " + orderId + " (" + reason + ")";
            case Heartbeat h -> "alive";
        };
    }

    // dominance: a case for a subtype after its supertype is a compile error, so order specific -> general
    static String classify(Number n) {
        return switch (n) {
            case Integer i when i < 0 -> "negative int";
            case Integer i -> "int " + i;
            case Long l -> "long " + l;
            default -> "other " + n.getClass().getSimpleName();      // Number is not sealed: default required
        };
    }

    // patterns outside switch: deconstruct inside a loop condition
    static long goldRevenue(List<Event> events) {
        long total = 0;
        for (Event e : events) {
            if (e instanceof OrderPlaced(Customer(var ignoredId, var tier), var p) && tier.equals("GOLD")) total += p;
        }
        return total;
    }

    public static void main(String[] args) {
        System.out.println(length("abc") + " " + length(42));        // 3 -1
        Customer gold = new Customer("c1", "GOLD"), silver = new Customer("c2", "SILVER");
        System.out.println(route(new OrderPlaced(gold, 200_000)));    // priority c1
        System.out.println(route(new OrderPlaced(silver, 200_000)));  // manual review c2
        System.out.println(route(new OrderPlaced(silver, 10)));       // standard c2
        System.out.println(route(new OrderCancelled("o9", "fraud"))); // cancel o9 (fraud)
        System.out.println(route(null));                              // ignored null
        System.out.println(classify(-3) + ", " + classify(7L) + ", " + classify(2.5));
        System.out.println(goldRevenue(List.of(new OrderPlaced(gold, 5), new Heartbeat(), new OrderPlaced(silver, 9)))); // 5
    }
}
```

The predict question's answer: yes, `s` is in scope after the early return — flow scoping proves the pattern matched on every path that reaches the second line. The `case String s` after `case CharSequence cs` is rejected as *dominated*: a `String` is a `CharSequence`, so the second case could never run.

What 21 cannot do yet, for recognition:

```java
// snippet — Java 22 (JEP 456): unnamed pattern variables and nested unnamed patterns
if (e instanceof OrderPlaced(Customer(_, var tier), _)) { /* only tier matters */ }
// snippet — Java 23+ preview (JEP 455 -> 532): primitive type patterns with range checks
String size = switch (bytesRead) { case byte b -> "fits a byte"; case int i -> "needs an int"; };
```

## Pitfalls

> [!warning] Common mistakes
> - **Forgetting `null`.** A pattern switch throws `NullPointerException` on a null selector; the old constant switch did too, but people assume patterns changed that. Add `case null` only when null is a legitimate input, otherwise let it throw early.
> - **Guards and exhaustiveness.** A guarded case does not count towards covering a type; `case Ok<T> o when o.value() != null` still needs an unguarded `case Ok<T> o` (or `default`) for the switch to be exhaustive.
> - **Case order.** Specific before general: subtype before supertype, guarded before unguarded for the same type. Wrong order is a compile error (dominance) when it is detectable and a logic bug when guards hide it.
> - **Nested patterns and null components.** For `record Box(Shape content)`, `case Box(Circle c)` does not match `new Box(null)` (the nested pattern needs a `Circle`), but `case Box(Shape s)` and `case Box(var s)` do, binding `null` — a nested type pattern that is total for the component type accepts null. Pick the one you mean and null-check the binding.
> - **Mutating bindings.** Pattern variables are not final by default but should be treated as such; reassigning one inside a case is a readability trap and fails if the variable is used in a nested lambda.
> - **Side effects in guards.** Guards may run for cases that then do not match; keep them pure.
> - **`default` in a sealed switch.** Hides new variants; see [[Sealed Classes]].
> - **Generic record patterns.** `case Ok<Integer>(var v)` must be consistent with the selector type `Result<Integer>`; a raw `case Ok(var v)` is allowed and infers, but an unchecked mismatch (`case Ok<String>`) is rejected ([[Generics & Wildcards]]).
> - **Using `instanceof` patterns where a method on the type belongs.** A switch over `Shape` computing `area` is fine in a handler; spread across twenty call sites it is the visitor pattern without the discipline. Put behaviour that every variant needs on the interface.

## Performance notes

`instanceof` with a binding costs exactly what `instanceof` + cast cost before; the JIT treats them identically. A pattern `switch` goes through the `typeSwitch` bootstrap, which on first call builds a method handle that tests the case types in order — for a handful of record types that is a few `instanceof` checks per execution, comparable to an `if-else` chain and faster than a `Map<Class, Handler>` lookup. Record patterns call the accessors, which inline to field loads. Exhaustive switches over sealed types compile a hidden `default` that throws `MatchException` ([[Java 21]]) when a variant added after compilation shows up at runtime — a separate compilation hazard, not a cost. There is nothing here to avoid in hot code; the only allocation is yours (the bindings are locals).

## How it shows up at work

In the Kafka listeners, the event payload is a sealed interface of records and the handler is one pattern switch: `case OrderPlaced(var customer, var amount) when amount > threshold -> fraudCheck(customer)`, `case OrderCancelled(var id, _) -> …` (on 21, name the unused component) — no `instanceof` ladder, no `event.getType()` enum with casts, and the compiler reports every listener that misses a new event ([[Spring Kafka Essentials]]). In the partner-API adapters the same shape consumes a `PartnerResponse` sealed type, and a nested record pattern reads `Approved(Account(var id, _), var limit)` in one line where the old code did three null checks. The pre-16 idiom still litters the older services (`if (ex instanceof HttpClientErrorException) { var e = (HttpClientErrorException) ex; … }`) and is the first thing to clean up in a `@ControllerAdvice` after moving to 17/21: `if (ex instanceof HttpClientErrorException e && e.getStatusCode().is4xxClientError())`. Flow scoping makes guard clauses natural: `if (!(body instanceof Map<?, ?> map)) throw new BadRequest(); map.get(...)`.

## Interview questions

1. **What is a type pattern?** `Type name` after `instanceof` or as a case label: a test for non-null `Type` that binds a variable of that type when it matches (final in 16, JEP 394).
2. **What is a record pattern?** `RecordType(p1, p2, …)`: matches a record and recursively matches each component against a nested pattern; `var` infers component types (final in 21, JEP 440).
3. **What is flow scoping?** A pattern variable is in scope wherever the compiler can prove the pattern matched, including after `if (!(x instanceof T t)) return;`.
4. **What does a pattern switch do with `null`?** Throws `NullPointerException` unless the switch has `case null` (or `case null, default`).
5. **What is dominance?** A case label that could never match because an earlier case already covers it (supertype before subtype, unguarded before guarded) is a compile error.
6. **When is a pattern switch exhaustive?** When a `default`, a total type pattern, or all permitted subtypes of a sealed type / all enum constants are covered by unguarded cases; required for switch expressions and any switch with patterns.
7. **What are guards?** `case T t when condition ->` adds a boolean test evaluated after the type matches; a failed guard moves to the next case and guarded cases do not count for exhaustiveness.
8. **What is still in preview?** Primitive type patterns in `instanceof` and `switch` (JEP 455 in 23, still preview through 27); unnamed patterns `_` became final in 22.

## Related

### Prerequisites
- [[Records]] — what record patterns deconstruct
- [[Sealed Classes]] — what makes exhaustiveness checkable

### Builds on this
- [[Switch Expressions & Patterns]] — the switch side: expressions, `yield`, exhaustiveness, case label forms
- [[var & Local Type Inference]] — `var` inside record patterns
- [[Generics & Wildcards]] — generic record patterns and inference
- [[Java 16]], [[Java 21]], [[Java 22]], [[Java 23]], [[Java 25]] — instanceof patterns, record and switch patterns, unnamed variables, primitive patterns preview

Sources: https://openjdk.org/jeps/394 · https://openjdk.org/jeps/440 · https://openjdk.org/jeps/441 · https://openjdk.org/jeps/456 · https://openjdk.org/jeps/455

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw null check → type match → deconstruct → guard → body on a whiteboard
- [ ] I can explain flow scoping, dominance and exhaustiveness with one example each
- [ ] I can name what is final in 21 and what is still preview
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which `instanceof`-and-cast ladders in our `@ControllerAdvice` classes would collapse into one pattern switch?
- [ ] Do our sealed event switches use guards in a way that leaves an unguarded case for every variant?
