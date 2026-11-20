---
title: "Sealed Classes"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Sealed interfaces, JEP 409, permits, non-sealed, Algebraic data types, Sum types, Exhaustive switch]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 15]]", "[[Java 17]]", "[[Java 21]]", "[[Records]]", "[[Pattern Matching]]", "[[Switch Expressions & Patterns]]", "[[Enums]]", "[[Optional]]", "[[Exceptions & Error Handling]]", "[[Reflection & Annotations]]", "[[Jackson 3 in Spring Boot 4]]", "[[HTTP Clients — RestClient, WebClient, RestTemplate]]"]
summary: "A sealed class or interface (final in Java 17, JEP 409) names the complete set of classes allowed to extend it — each of which must be final, sealed or non-sealed — so the compiler knows every variant and a switch over the type can be checked for exhaustiveness without a default; together with records it gives Java algebraic data types, which is the right shape for result types, domain events and state, and the trap is a default branch that hides the compile error the feature exists to give you."
created: 2026-11-04
updated: 2026-11-04
---

# Sealed Classes

> [!abstract] In one sentence
> `sealed interface Result permits Ok, Err` tells the compiler "these are all the kinds of `Result` there will ever be", which turns a type hierarchy from an open extension point into a closed set of cases — so a `switch` over it must cover every case, and adding a case is a compile error at every site that forgot it rather than a runtime surprise.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You add `Refunded` to `sealed interface PaymentResult permits Success, Declined, Pending`. Which of your existing `switch` statements and expressions fail to compile, and which keep compiling and silently misbehave?

## Definition

A class or interface declared `sealed` lists its direct subtypes with `permits` (or omits the clause when every subtype is in the same compilation unit — same file — and lets the compiler infer them). Each permitted subtype must be in the same module (or same package in the unnamed module) and must itself choose one of three modifiers: `final` (no further subclasses; records and enums are implicitly final), `sealed` (another closed layer), or `non-sealed` (re-opens the hierarchy from that point down — unknown subclasses may exist below it). Previewed in [[Java 15]] (JEP 360) and [[Java 16]] (JEP 397), finalised in [[Java 17]] (JEP 409). Reflection exposes `Class.isSealed()` and `getPermittedSubclasses()`. The payoff arrives with [[Pattern Matching]] for `switch` in [[Java 21]] (JEP 441): a switch over a sealed type whose cases cover all permitted subtypes is **exhaustive** and needs no `default`.

## Problem solved

Before sealing, "this interface has exactly three implementations" was a comment, and the compiler had to assume a fourth could appear anywhere on the classpath — which is why every `switch` or `if-else` chain over types needed a `default`/`else` that threw or logged, and why adding a variant was a search-and-hope exercise. Enums solved this for *constants* without data ([[Enums]]); sealed types solve it for *variants with different data*: `Success(txnId, amount)`, `Declined(reason)`, `Pending(referenceId)`. With [[Records]] as the variants and pattern switches as the consumers, Java gets the sum type (tagged union, algebraic data type) that functional languages use for results, events and state machines — modelled in the type system rather than with a status enum plus nullable fields that are only valid for some statuses.

## How it works

The class file gains a `PermittedSubclasses` attribute; the JVM enforces it at class-load time (a class that claims to extend a sealed type it is not permitted to throws `IncompatibleClassChangeError`), so the guarantee survives separate compilation and reflection tricks. The compiler uses the attribute in two places: when checking that a subclass is allowed, and when computing exhaustiveness of a pattern `switch` — it walks the permitted subtypes recursively (a `sealed` subtype contributes its own permitted set; a `non-sealed` or `final` subtype is a leaf) and checks that the case labels, including record patterns and taking guards into account (a guarded case never counts toward exhaustiveness), cover every leaf. For a *switch statement* over a sealed type with patterns the same rule applies; for the old-style switch *statement* over an enum or constant it does not, which is the trap in the predict question. Generic sealed types work: `sealed interface Result<T> permits Ok, Err` with `record Ok<T>(T value)` lets a switch over `Result<Integer>` use `case Ok<Integer>(var v)`.

```mermaid
flowchart TD
    s["sealed interface PaymentResult<br/>permits Success, Declined, Pending, Failure"]
    s --> a["record Success<br/>implicitly final"]
    s --> b["record Declined<br/>implicitly final"]
    s --> c["record Pending<br/>implicitly final"]
    s --> d["non-sealed class Failure<br/>hierarchy open below"]
    d --> e["class TimeoutFailure<br/>any subclass allowed"]
    sw["switch (result)"] --> chk{"cases cover<br/>Success, Declined,<br/>Pending, Failure?"}
    chk -->|"yes"| ok["exhaustive: no default"]
    chk -->|"no"| err["compile error:<br/>the switch expression<br/>does not cover all input values"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Sealed Classes — How it works.excalidraw]]
> [[Sealed Classes — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Code

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

class SealedFacts {
    // a sealed interface fixes the set of direct implementations at compile time
    sealed interface PaymentResult permits Success, Declined, Pending, Failure {}
    record Success(String txnId, long paise) implements PaymentResult {}
    record Declined(String reason) implements PaymentResult {}
    record Pending(String referenceId) implements PaymentResult {}
    // every permitted subtype must be final (records are), sealed, or non-sealed (re-opens the hierarchy)
    static non-sealed class Failure implements PaymentResult {
        final Exception cause;
        Failure(Exception cause) { this.cause = cause; }
    }
    static class TimeoutFailure extends Failure { TimeoutFailure() { super(new RuntimeException("timeout")); } }

    // permits may be omitted when every subtype lives in the same compilation unit
    sealed interface Shape {}
    record Circle(double r) implements Shape {}
    record Square(double side) implements Shape {}

    // exhaustive switch: no default needed, and a new subtype breaks compilation here instead of failing at runtime
    static String message(PaymentResult r) {
        return switch (r) {
            case Success s -> "paid " + s.paise() + " ref " + s.txnId();
            case Declined d -> "declined: " + d.reason();
            case Pending p -> "pending, poll " + p.referenceId();
            case Failure f -> "error: " + f.cause.getMessage();       // covers TimeoutFailure too
        };
    }

    static double area(Shape s) {
        return switch (s) {
            case Circle c -> Math.PI * c.r() * c.r();
            case Square q -> q.side() * q.side();
        };
    }

    // a sealed hierarchy as a generic result type for a partner API call
    sealed interface Result<T> permits Ok, Err {}
    record Ok<T>(T value) implements Result<T> {}
    record Err<T>(String error) implements Result<T> {}
    static <T> Result<T> attempt(Supplier<T> s) {
        try { return new Ok<>(s.get()); } catch (RuntimeException e) { return new Err<>(e.getMessage()); }
    }

    public static void main(String[] args) {
        System.out.println(message(new Success("T1", 999)));          // paid 999 ref T1
        System.out.println(message(new TimeoutFailure()));            // error: timeout
        System.out.println(area(new Square(3)));                      // 9.0
        Result<Integer> r = attempt(() -> Integer.parseInt("x"));
        String text = switch (r) {
            case Ok<Integer>(var v) -> "ok " + v;
            case Err<Integer>(var e) -> "err " + e;
        };
        System.out.println(text);                                     // err For input string: "x"
        System.out.println(PaymentResult.class.isSealed());           // true
        System.out.println(Arrays.stream(PaymentResult.class.getPermittedSubclasses())
            .map(Class::getSimpleName).toList());                     // [Success, Declined, Pending, Failure]
    }
}
```

The predict question's answer: every pattern `switch` (expression or statement) over `PaymentResult` without a `default` fails to compile — good, those are the sites you need to visit. Any switch that *has* a `default`, and every `if (r instanceof Success s) … else if …` chain, keeps compiling and routes `Refunded` into the default or the final `else`. The feature only protects the code that declined to write `default`.

**Spot the bug:** `sealed interface Event permits OrderPlaced, OrderCancelled {}` with `switch (event) { case OrderPlaced p -> …; default -> log.warn("unknown"); }`. It compiles, it "handles" the future, and it is exactly the runtime surprise sealing was meant to remove. Delete the `default`; if you genuinely want a catch-all for *some* cases, list the ones you ignore explicitly (`case OrderCancelled c -> {}`).

## Pitfalls

> [!warning] Common mistakes
> - **`default` in a switch over a sealed type.** It silently absorbs new variants. Omit it and let the compiler find every site.
> - **`if-instanceof` chains.** They get no exhaustiveness check at all; convert to a pattern `switch` once you are on 21.
> - **Forgetting the subtype modifier.** Each permitted class must be `final`, `sealed` or `non-sealed`, or it does not compile; records and enums are implicitly final so they need nothing.
> - **`non-sealed` by reflex.** It re-opens the hierarchy, and a switch then matches *the non-sealed type*, not its unknown subclasses — which is fine, as long as you meant it. Prefer records and `final` unless a framework needs to subclass (JPA proxies, Mockito without inline mocking).
> - **Permitted subtypes in another package or module.** In the unnamed module they must share a package; in a named module they must share the module. The error message ("class is not allowed to extend sealed class") is clear but surprising when you split a hierarchy across packages.
> - **Jackson polymorphic deserialisation.** Sealing does not tell Jackson which variant a JSON document is; you still need `@JsonTypeInfo`/`@JsonSubTypes` (recent Jackson releases can infer the permitted subtypes from the sealed declaration so `@JsonSubTypes` may be omitted, but the type-id property in the JSON is still required) ([[Jackson 3 in Spring Boot 4]]).
> - **Sealing an interface that external code implements.** A library API that is sealed cannot be mocked by implementing it and cannot be extended by users; seal domain types, not SPI interfaces.
> - **Mixing exceptions and result variants.** A `Result` type that holds an `Exception` in an `Err` record and *also* throws is two error channels. Decide: exceptions for bugs and infrastructure failures, sealed results for expected business outcomes ([[Exceptions & Error Handling]]).

## Performance notes

Sealing has no runtime cost of its own; it is a class-file attribute and a compile-time check. A pattern `switch` over a sealed type compiles to an `invokedynamic` `typeSwitch` bootstrap (`java.lang.runtime.SwitchBootstraps`) that returns the index of the first matching case, so a switch over N record variants is a short sequence of `instanceof`-like checks, roughly comparable to an `if-else` chain; the JIT sees the permitted set and can devirtualise calls on the sealed type when only one or two implementations are loaded. Records as variants are small flat objects, so modelling a result as `Ok(value)` costs one allocation per call — the same as the `Optional` it often replaces ([[Optional]]).

## How it shows up at work

Partner-API responses are the natural case: a payment or KYC call can succeed, be declined with a reason, remain pending with a reference to poll, or fail technically. As a `sealed interface PartnerResponse permits Approved, Rejected, Pending, TechnicalFailure` with record variants, the `RestClient` adapter translates HTTP status plus body into one variant ([[HTTP Clients — RestClient, WebClient, RestTemplate]]) and the service layer switches exhaustively — adding `ManualReview` when the partner added it meant the compiler listed every handler that needed a decision. Domain events on Kafka follow the same shape: `sealed interface OrderEvent permits Placed, Paid, Shipped, Cancelled`, with the listener switching over the deserialised event and no `default` so an unhandled new event type is a build failure, not a dropped message. For state machines — an onboarding flow with `Started`, `KycPending(ref)`, `KycFailed(reason)`, `Active(accountId)` — a sealed state type carries only the data valid in that state, which removes the "status is ACTIVE but accountId is null" class of bug that a single entity with nullable columns invites. Keep the JPA entity as the persistence shape and map it into the sealed type at the boundary.

## Interview questions

1. **What does `sealed` do?** Restricts which classes may directly extend or implement a type, listed with `permits` (or inferred within one file); each permitted subtype must be `final`, `sealed` or `non-sealed`.
2. **Why combine sealed types with records?** Records give immutable variants with data; sealing closes the set; pattern switches consume them exhaustively — an algebraic data type.
3. **What is `non-sealed` for?** To re-open part of a hierarchy when a subtype must stay extensible (frameworks, plugins); a switch then matches that subtype and everything under it.
4. **How does exhaustiveness checking work?** The compiler walks the permitted subtypes recursively and checks that unguarded case labels cover every leaf; guarded cases do not count.
5. **Does a switch over a sealed type need `default`?** No, and adding one defeats the purpose: new variants would compile silently into it.
6. **Where can permitted subclasses live?** Same module, or same package in the unnamed module; the JVM enforces the list at class load.
7. **Sealed interface versus enum?** Enum: fixed set of constant *instances* with the same fields. Sealed: fixed set of *types*, each with its own data and possibly many instances.
8. **Which versions?** Preview in 15 and 16, final in 17 (JEP 409); exhaustive pattern switch over sealed types final in 21 (JEP 441).

## Related

### Prerequisites
- [[Records]] — the usual variants
- [[Enums]] — the constant-only cousin

### Builds on this
- [[Pattern Matching]] — type and record patterns that consume sealed hierarchies
- [[Switch Expressions & Patterns]] — exhaustiveness rules in detail
- [[Optional]] — what to use when absence has no reason, and what to use when it does
- [[Exceptions & Error Handling]] — exceptions versus result variants
- [[Java 15]], [[Java 17]], [[Java 21]] — preview, final, exhaustive switch

Sources: https://openjdk.org/jeps/409 · https://openjdk.org/jeps/441 · https://openjdk.org/jeps/360

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw a sealed hierarchy with final, sealed and non-sealed leaves and say what a switch must cover
- [ ] I can write a sealed result type with record variants and an exhaustive switch from memory
- [ ] I can name when NOT to seal (SPI interfaces, types frameworks subclass) and why `default` is a trap
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our partner-API adapters still return a status enum plus nullable fields that a sealed type would make impossible to misuse?
- [ ] Do any of our pattern switches over sealed events carry a `default` that would swallow a new event type?
