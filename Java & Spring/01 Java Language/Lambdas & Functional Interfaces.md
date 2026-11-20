---
title: "Lambdas & Functional Interfaces"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Lambda expressions, Method references, "@FunctionalInterface", invokedynamic, LambdaMetafactory, java.util.function]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 8]]", "[[Java 11]]", "[[Streams API]]", "[[Collectors]]", "[[Optional]]", "[[Interface Evolution — default, static & private methods]]", "[[Generics & Wildcards]]", "[[Exceptions & Error Handling]]", "[[var & Local Type Inference]]", "[[Boxing, Integer Cache & Numeric Pitfalls]]", "[[JIT, Bytecode & the Interpreter]]", "[[Comparable & Comparator]]"]
summary: "A lambda is an expression that the compiler turns into an instance of a functional interface (an interface with exactly one abstract method) using an invokedynamic call site and LambdaMetafactory rather than an anonymous class; java.util.function supplies the forty-odd shapes (Function, Predicate, Supplier, Consumer, the Bi- and primitive variants) and the traps are capturing non-effectively-final locals, checked exceptions, boxing through the generic shapes, and lambdas that are too long to name."
created: 2026-11-04
updated: 2026-11-04
---

# Lambdas & Functional Interfaces

> [!abstract] In one sentence
> A lambda is a nameless block of behaviour that the compiler converts into an instance of whatever single-method interface the surrounding code expects, bound lazily at the first call through `invokedynamic`, so you can pass behaviour as data without the ceremony or the class-file cost of an anonymous class.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `Runnable r = () -> System.out.println("hi");` — how many `.class` files does this produce, and what is `r.getClass()` at runtime? Is `r == r2` if the same line runs twice?

## Definition

A **functional interface** is an interface with exactly one abstract method (default, static and private methods do not count, nor do methods that override `Object`'s public methods such as `equals`). `@FunctionalInterface` is optional and only makes the compiler enforce the rule. A **lambda expression** `(params) -> body` is converted by the compiler to an instance of the functional interface that the context demands — assignment, method argument, return, cast — which is why `x -> x + 1` on its own has no type: it needs a *target type*. A **method reference** (`String::length`, `this::handle`, `ArrayList::new`) is a lambda whose body is a single call, in four shapes: static, bound instance (`obj::m`), unbound instance (`Type::m`, the receiver becomes the first parameter), and constructor. All of this landed in [[Java 8]] together with `java.util.function`, whose core shapes are `Function<T,R>`, `Predicate<T>`, `Supplier<T>`, `Consumer<T>`, `UnaryOperator<T>`, `BinaryOperator<T>`, the `Bi*` two-argument variants, and primitive specialisations such as `IntPredicate`, `ToLongFunction` and `IntBinaryOperator`.

## Problem solved

Before 8, passing behaviour meant an anonymous inner class: six lines for one expression, a synthetic `Outer$1.class` per site, a captured `this` whether you wanted it or not, and no composition (`Comparator` had no `thenComparing`). Lambdas make the *intent* the only text left (`list.sort(comparing(Txn::paise))`), the collections library gains a functional surface ([[Streams API]], `Map.computeIfAbsent`, `removeIf`, `forEach`), and interfaces gain default methods so that `andThen`, `negate` and `thenComparing` can live on the interface itself ([[Interface Evolution — default, static & private methods]]).

## How it works

The compiler does **not** emit an inner class. It desugars the lambda body into a private synthetic method on the enclosing class (`lambda$main$0`) and emits an `invokedynamic` instruction at the lambda site whose bootstrap method is `LambdaMetafactory.metafactory`. The first time the site runs, the metafactory spins a tiny hidden class implementing the interface, links it into the call site, and returns a `CallSite`; every later execution just reads the linked target. A **non-capturing** lambda (no locals, no `this`) is therefore allocated once and reused, which is why `r == r2` can be `true`; a **capturing** lambda allocates a new instance per evaluation because it carries the captured values. Method references take the same route, with the target method passed as a `MethodHandle`.

```mermaid
flowchart TD
    src["lambda in source<br/>x -> x + base"] --> jc["javac: private synthetic<br/>method lambda$0"]
    jc --> indy["invokedynamic call site<br/>bootstrap = LambdaMetafactory"]
    indy --> first{"first execution<br/>of this site?"}
    first -->|"yes"| spin["spin hidden class<br/>implementing the interface"]
    spin --> link["link CallSite to<br/>its constructor / instance"]
    first -->|"no"| link
    link --> cap{"captures<br/>locals or this?"}
    cap -->|"no"| single["one shared instance"]
    cap -->|"yes"| fresh["new instance per<br/>evaluation, holds captures"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Lambdas & Functional Interfaces — How it works.excalidraw]]
> [[Lambdas & Functional Interfaces — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Captured locals must be **effectively final** because the lambda receives a *copy* of the value (the synthetic method takes it as an extra parameter); allowing reassignment would silently diverge the two copies. `this` inside a lambda is the enclosing instance, not the lambda — the opposite of an anonymous class, and one reason lambdas never leak a surprise reference to an outer object unless they use its members. Type inference works from the target type outward, which is why you sometimes need a cast or an explicit type witness (`(Function<Integer, Integer>) x -> x + 1`) when there is no context, and why `var` cannot be the type of a lambda ([[var & Local Type Inference]]).

## Code

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

class LambdaFacts {
    // a functional interface: exactly one abstract method; default and static methods are allowed
    @FunctionalInterface
    interface Validator<T> {
        Optional<String> validate(T value);                           // the single abstract method
        default Validator<T> and(Validator<T> next) {                 // composition through a default method
            return v -> validate(v).or(() -> next.validate(v));
        }
        static <T> Validator<T> ok() { return v -> Optional.empty(); }
    }

    record Customer(String name, int age) {}

    static final Validator<Customer> NAME_PRESENT =
        c -> c.name() == null || c.name().isBlank() ? Optional.of("name missing") : Optional.empty();
    static final Validator<Customer> ADULT =
        c -> c.age() < 18 ? Optional.of("must be 18+") : Optional.empty();

    // the four method-reference shapes
    static Function<String, Integer> parse = Integer::parseInt;        // static method
    static Function<String, String> upper = String::toUpperCase;      // instance method of an arbitrary object
    static Supplier<List<String>> fresh = ArrayList::new;             // constructor
    static Consumer<Object> out = System.out::println;                // bound instance method

    // composition on the built-in interfaces
    static Function<Integer, Integer> plusOneThenDouble =
        ((Function<Integer, Integer>) x -> x + 1).andThen(x -> x * 2);
    static Predicate<String> notBlank = Predicate.not(String::isBlank); // Java 11
    static BinaryOperator<Integer> max = BinaryOperator.maxBy(Comparator.naturalOrder());

    // checked exceptions do not fit Function: wrap them once, at the edge
    @FunctionalInterface interface ThrowingFunction<T, R> { R apply(T t) throws Exception; }
    static <T, R> Function<T, R> unchecked(ThrowingFunction<T, R> f) {
        return t -> {
            try { return f.apply(t); }
            catch (RuntimeException e) { throw e; }
            catch (Exception e) { throw new RuntimeException(e); }
        };
    }

    public static void main(String[] args) {
        Validator<Customer> v = NAME_PRESENT.and(ADULT);
        System.out.println(v.validate(new Customer("", 30)));         // Optional[name missing]
        System.out.println(v.validate(new Customer("Kunal", 17)));    // Optional[must be 18+]
        System.out.println(plusOneThenDouble.apply(3));               // 8
        int base = 10;                                                // effectively final: never reassigned
        IntUnaryOperator addBase = x -> x + base;
        System.out.println(addBase.applyAsInt(5));                    // 15
        // primitive specialisations avoid boxing: IntPredicate, ToIntFunction, IntBinaryOperator ...
        IntBinaryOperator sum = Integer::sum;
        System.out.println(IntStream.rangeClosed(1, 4).reduce(0, sum)); // 10
        System.out.println(Stream.of("a", " ", "b").filter(notBlank)
            .map(unchecked(String::toUpperCase)).toList());           // [A, B]
    }
}
```

**Spot the bug:** `int count = 0; list.forEach(x -> count++);` does not compile — `count` is reassigned, so it is not effectively final. The fix is not `int[] count = {0}` (it compiles and is a classic smell); it is `list.size()`, or a stream with `count()` / a [[Collectors|collector]], or an `AtomicInteger` when the loop is genuinely concurrent.

## Pitfalls

> [!warning] Common mistakes
> - **Capturing a mutable local.** The compiler rejects it; people route around the error with a one-element array or an `AtomicInteger` in single-threaded code. Reach for a reduction instead.
> - **Checked exceptions.** `Function.apply` declares none, so `path -> Files.readString(path)` will not compile inside `map`. Wrap once (`unchecked` above), or do the I/O in a plain loop. Do not sprinkle try/catch bodies through every lambda.
> - **Boxing through the generic shapes.** `Function<Integer, Integer>` boxes on every call; `IntUnaryOperator` does not. In hot loops the difference is allocation per element ([[Boxing, Integer Cache & Numeric Pitfalls]]).
> - **Long lambdas.** A body longer than three lines has no name, no stack frame of its own in a readable trace (`lambda$process$3`), and cannot be unit-tested. Extract a method and reference it.
> - **`this` confusion.** In a lambda `this` is the enclosing object; in an anonymous class it is the anonymous instance. Converting one to the other changes what `this::handle` means.
> - **Overload ambiguity.** `submit(() -> work())` on an `ExecutorService` picks `Callable` if `work()` returns a value and `Runnable` otherwise; `() -> { work(); }` forces `Runnable`. Resolution failures produce confusing "reference is ambiguous" errors — add a cast.
> - **Identity and equality.** Lambdas have no useful `equals`; two evaluations of a capturing lambda are different objects. Never use them as map keys or as listener tokens to remove later.
> - **Serialisation.** A lambda is serialisable only if its target interface is, and the serialised form depends on compiler-generated names — do not persist them ([[Serialization]]).

## Performance notes

The first execution of a lambda site pays for class spinning (microseconds; thousands of sites add up to measurable startup, which is why `-XX:+ArchiveClassesAtExit`/CDS and the AOT work in [[Java 24]] onward cache the generated classes). After linking, a non-capturing lambda costs nothing to obtain and a capturing one costs a small allocation that escape analysis in the JIT often removes when the lambda does not escape the method ([[JIT, Bytecode & the Interpreter]]). Calling through the interface is a normal interface call; the JIT inlines it when the call site is monomorphic (one lambda class seen) and devirtualises up to two targets, so a `Function` field assigned many different lambdas becomes a megamorphic call and stops inlining. The practical rule: lambdas are free in business code, and the only place to think about them is a per-element hot loop, where primitive shapes and avoiding capture matter more than the lambda itself.

## How it shows up at work

In the Boot 3 services almost every lambda you write is a target for a Spring or library API: `RestClient` request customisers, `Retry` policies, `KafkaTemplate.send(...).whenComplete((r, ex) -> ...)` on a [[CompletableFuture]], `Caffeine` loaders, `Comparator.comparing` in sort endpoints, `Map.computeIfAbsent(key, k -> new ArrayList<>())` in aggregation code, and `@KafkaListener` containers whose `RecordInterceptor` and error handlers are functional interfaces. The checked-exception wrapper above is the pattern for calling a partner SDK inside `stream().map(...)`; the Kafka consumer that wraps an `IOException` into a `RuntimeException` so that `DefaultErrorHandler` can retry it is the same idea ([[Spring Kafka Error Handling, Retries & DLT]]). In the ledger-style code, `BinaryOperator<Money>` for merging balances and `Predicate<Txn>` chains built from request filters keep the filtering logic out of the SQL.

## Interview questions

1. **What makes an interface functional?** Exactly one abstract method; default/static methods and `Object` method redeclarations do not count. `@FunctionalInterface` only enforces it.
2. **How is a lambda compiled?** As a private synthetic method plus an `invokedynamic` site bootstrapped by `LambdaMetafactory`, which spins a hidden class at first call — no `Outer$1.class`.
3. **Why must captured locals be effectively final?** The lambda receives a copy; mutation would make the two diverge silently, so the language forbids it.
4. **Lambda versus anonymous class?** Lambda: no new class file, `this` is the enclosing instance, non-capturing instances are shared, cannot have state or multiple methods. Anonymous class: its own `this`, can have fields, can implement several methods.
5. **Name the four method-reference kinds.** Static (`Integer::parseInt`), bound (`obj::m`), unbound (`String::length`), constructor (`ArrayList::new`).
6. **How do you call a method that throws a checked exception inside a stream?** Define a throwing functional interface and a wrapper that rethrows as unchecked, or handle it inside the lambda; `Function` cannot declare it.
7. **What is `Predicate.not` and when did it arrive?** Java 11; it turns a method reference into a negated predicate, `filter(Predicate.not(String::isBlank))`.
8. **Does a lambda allocate on every call?** Only a capturing one allocates per evaluation (not per call); non-capturing lambdas are singletons per site.

## Related

### Prerequisites
- [[Interface Evolution — default, static & private methods]] — why `andThen` and `thenComparing` can live on the interface
- [[Generics & Wildcards]] — reading `Function<? super T, ? extends R>` signatures

### Builds on this
- [[Streams API]] and [[Collectors]] — the main consumers of lambdas
- [[Optional]] — `map`, `flatMap`, `or` all take functional interfaces
- [[Comparable & Comparator]] — `Comparator.comparing` and friends
- [[CompletableFuture]] — every `thenApply` is a lambda target
- [[Exceptions & Error Handling]] — the checked-exception mismatch
- [[Java 8]] — where it all landed; [[Java 11]] — `Predicate.not` and `var` in lambda parameters

Sources: https://openjdk.org/jeps/126 · https://docs.oracle.com/javase/8/docs/api/java/util/function/package-summary.html · https://docs.oracle.com/javase/8/docs/api/java/lang/invoke/LambdaMetafactory.html

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw lambda → synthetic method → invokedynamic → hidden class on a whiteboard
- [ ] I can name the four method-reference shapes and the main `java.util.function` types without looking
- [ ] I can explain effectively final, `this`, and the checked-exception mismatch and the fix for each
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our hot Kafka deserialisation paths use `Function<Integer, ...>` where a primitive specialisation would remove boxing?
- [ ] Does our CDS / AppCDS archive include the spun lambda classes, and does it measurably cut pod startup?
