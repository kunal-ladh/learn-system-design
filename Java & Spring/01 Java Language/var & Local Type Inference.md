---
title: "var & Local Type Inference"
type: concept
category: Java Language
tags: [concept, java]
aliases: [var, Local variable type inference, JEP 286]
priority: medium
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 10]]", "[[Java 11]]", "[[Generics & Wildcards]]", "[[Lambdas & Functional Interfaces]]", "[[Records]]", "[[Streams API]]"]
summary: "var (JEP 286, Java 10) lets the compiler infer the static type of a local variable from its initialiser — it is a reserved type name, not a keyword, it changes nothing at runtime, it cannot be used for fields, parameters, return types or null/array initialisers, and its real value is readability of long generic types plus the ability to hold non-denotable types such as anonymous classes and intersection types."
created: 2026-11-04
updated: 2026-11-04
---

# var & Local Type Inference

> [!abstract] In one sentence
> `var` asks `javac` to write the declared type of a local variable for you from its initialiser; the variable is exactly as statically typed as before, the bytecode is identical, and the trade is less noise on the left-hand side against less information for the reader when the right-hand side does not say what it returns.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `var list = new ArrayList<>();` — what is the inferred type of `list`, and why does `list.add("x"); list.add(1);` compile? Also: does `var x = null;` compile?

## Definition

Local variable type inference (JEP 286, [[Java 10]]) lets you write `var` in place of the type in four places: local variables with initialisers, enhanced-`for` variables, the index variable of a classic `for`, and the resource of try-with-resources. [[Java 11]] (JEP 323) added `var` for the parameters of implicitly typed lambdas so that you can annotate them (`(@NonNull var x) -> …`). `var` is a *reserved type name*, not a keyword: `var var = 1;` compiles, a variable or method named `var` is legal, but you cannot name a class, interface or enum `var`. The compiler infers the type from the initialiser using the same rules as for any expression, with one adjustment: it *upward-projects* non-denotable types (captured wildcards) to a denotable supertype.

## Problem solved

Java's declarations repeat information: `Map<String, List<Order>> byCustomer = new HashMap<>();` says the type once usefully and once ceremonially, and `Map.Entry<String, List<Order>> e : byCustomer.entrySet()` is pure noise. `var` removes the repetition where the initialiser already names the type — constructor calls, factory methods, casts, literals — and brings Java in line with C#, Kotlin, Go and Scala. It also makes three previously awkward things possible: holding an anonymous class instance and calling its extra members, holding an intersection type produced by a generic method, and keeping a long stream pipeline's intermediate result in a named variable without spelling out `Collector<…>`.

## How it works

Inference happens entirely in `javac` during attribution. The initialiser is type-checked first; its static type becomes the variable's declared type; the class file then contains that concrete type, so a reader of the bytecode, a debugger, or reflection sees no difference. Because the type is fixed at the declaration, `var s = "x"; s = 1;` fails the same way `String s` would.

```mermaid
flowchart TD
    decl["var x = expr"] --> attr["javac attributes expr<br/>static type T"]
    attr --> chk{"T denotable?"}
    chk -->|"yes"| fix["declared type of x := T"]
    chk -->|"captured wildcard"| proj["upward projection<br/>to denotable supertype"]
    proj --> fix
    fix --> bc["class file holds T<br/>no runtime trace of var"]
    attr --> err{"expr is null, lambda,<br/>method ref, array init?"}
    err -->|"yes"| fail["compile error:<br/>cannot infer"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[var & Local Type Inference — How it works.excalidraw]]
> [[var & Local Type Inference — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Three consequences follow. First, `var` picks the *most specific* type of the initialiser, not the interface you would have written: `var list = new ArrayList<String>();` is an `ArrayList<String>`, not a `List<String>`, so later code can call `ensureCapacity` and a future switch to `LinkedList` is a bigger diff. Second, the diamond on the right with `var` on the left leaves nothing to infer from, so `var list = new ArrayList<>();` is `ArrayList<Object>` — the predict question's trap. Third, expressions that need a *target* type cannot initialise a `var`: `null`, lambdas, method references and array initialisers (`{1, 2}`) all fail, because there is no type to infer from; `var a = new int[]{1, 2};` works.

Where `var` genuinely adds power: `var anon = new Object() { int hits; };` keeps the anonymous type, so `anon.hits++` compiles; with an explicit `Object anon` the field is unreachable. Likewise a generic method returning `<T extends Runnable & AutoCloseable> T` can be captured as `var r` and both `run()` and `close()` are available — an intersection type you could never write by hand.

## Code

```java
import java.util.*;
import java.util.stream.*;

class VarFacts {
    record Order(String customer, long paise) {}

    static Map<String, Long> totals(List<Order> orders) {
        var byCustomer = new HashMap<String, List<Order>>();      // explicit args on the right
        for (var o : orders) byCustomer.computeIfAbsent(o.customer(), k -> new ArrayList<>()).add(o);
        var result = new HashMap<String, Long>();
        for (var e : byCustomer.entrySet()) {                     // Map.Entry<String, List<Order>> without the noise
            var sum = e.getValue().stream().mapToLong(Order::paise).sum();
            result.put(e.getKey(), sum);
        }
        return result;
    }

    static int anonymousWithState(List<String> words) {
        var counter = new Object() { int longWords; };            // non-denotable type kept
        words.forEach(w -> { if (w.length() > 5) counter.longWords++; });
        return counter.longWords;
    }

    static List<String> topTwo(Map<String, Long> totals) {
        var top = totals.entrySet().stream()                      // Stream<Map.Entry<String, Long>>
                .sorted(Map.Entry.<String, Long>comparingByValue().reversed())
                .limit(2)
                .collect(Collectors.toList());
        return top.stream().map(Map.Entry::getKey).toList();
    }

    static void rawDiamondTrap() {
        var list = new ArrayList<>();                             // ArrayList<Object>
        list.add("x");
        list.add(1);                                              // compiles: Object accepts anything
    }
}
```

```java
// snippet — things that do NOT compile
var n = null;                 // cannot infer type
var f = () -> 42;             // lambda needs a target type
var m = String::length;       // method ref needs a target type
var arr = {1, 2, 3};          // array initialiser needs a declared element type
var x;                        // no initialiser
class C { var field = 1; }    // fields cannot use var
void m(var p) {}              // parameters cannot use var
```

**Spot the bug:** `var amount = 1_00_000;` then later `amount = amount * 1_000_000_000L;` — `amount` was inferred as `int`, the multiplication overflows before the assignment fails to compile. The literal decided the type; with money in paise use `long` explicitly.

## Pitfalls

> [!warning] Common mistakes
> - `var` with the diamond: `var m = new HashMap<>();` is `HashMap<Object, Object>`. Put the type arguments on the right.
> - `var` hiding the fact that an initialiser returns a *concrete* type: `var ids = repo.findIds();` where the method returns `Set<Long>` is fine; `var client = builder.build();` where `build()` returns an implementation class ties you to it.
> - Numeric literals: `var x = 1;` is `int`, `var y = 1L;` is `long`, `var z = 1.0;` is `double`. A `var` initialised from a method returning `Integer` is the boxed type, and `==` on it is the trap in [[Boxing, Integer Cache & Numeric Pitfalls]].
> - Readability: `var result = service.process(request);` tells the reviewer nothing. The rule of thumb from the JEP's style guide: use `var` when the right-hand side names the type or the variable name carries it, and keep the explicit type when the initialiser is a method call with a vague name.
> - `var` in lambdas is all-or-nothing: `(var a, b) -> …` and `(var a, int b) -> …` are both errors.
> - It is not dynamic typing. `var o = "s"; o = 1;` is a compile error; the type is fixed at the declaration.

## Performance notes

None at runtime: the class file is byte-for-byte the type you would have written, so there is nothing for the JIT to see. The only cost is compile-time attribution order, which is negligible. The one *indirect* effect is the concrete-type capture: `var list = new ArrayList<>(...)` lets the JIT see an exact class at the call site, which is slightly friendlier to inlining than an interface-typed local, but you should never choose `var` for that reason.

## How it shows up at work

In a Boot 3 service the places `var` earns its keep are the ones with long generic types: `Map<String, List<ConsumerRecord<String, Payload>>>` from a batch `@KafkaListener`, `ResponseEntity<Page<CustomerDto>>` from a `RestClient` call, and `Map.Entry` loops over grouped DTOs. The places to avoid it are DTO-mapping methods where the explicit type documents the contract (`CustomerDto dto = mapper.toDto(entity)`) and anything a reviewer must verify for money arithmetic. Lombok users: `var` from Lombok (`lombok.var`) predates Java 10 and is now redundant; `lombok.val` is the `final var` your codebase may still use. Checkstyle and Sonar have rules for "var with non-obvious initialiser"; configure rather than ban.

## Interview questions

1. **Is `var` a keyword?** No, a reserved type name. You can have a variable called `var`, but not a class called `var`.
2. **Does `var` make Java dynamically typed?** No. The type is inferred once at compile time and fixed; the bytecode is identical to an explicit declaration.
3. **Where can and cannot `var` be used?** Locals with initialisers, `for` variables, try-with-resources, lambda parameters (11). Not fields, method parameters, return types, or with `null`/lambda/array-initialiser initialisers.
4. **What is the type of `var list = new ArrayList<>();`?** `ArrayList<Object>`: the diamond has no target type to infer from.
5. **What is a non-denotable type and why does `var` matter for it?** A type you cannot write in source — an anonymous class, an intersection type, a captured wildcard. `var` can hold the first two, so their extra members stay callable.
6. **When would you not use `var` even though it compiles?** When the initialiser's name does not reveal the type, when the variable type documents an API contract, and for numeric literals where the width matters.
7. **Why can `var` not initialise with a lambda?** A lambda has no type of its own; it takes the type of its target. With `var` there is no target.

## Related

### Prerequisites
- [[Generics & Wildcards]] — what the compiler infers and why wildcards get projected
- [[Java 10]] — the release that introduced it

### Builds on this
- [[Java 11]] — `var` in lambda parameters
- [[Lambdas & Functional Interfaces]] — why lambdas need a target type
- [[Records]] — the other place where the compiler writes boilerplate for you
- [[Streams API]] — pipelines whose intermediate types `var` hides

Sources: https://openjdk.org/jeps/286 · https://openjdk.org/jeps/323

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can list where `var` is allowed and the four initialisers that fail
- [ ] I can explain the diamond trap and the anonymous-class capture
- [ ] I can say why there is no runtime cost
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our services still use Lombok `val`/`var`, and is there a reason not to migrate to plain `var`?
- [ ] Does our Checkstyle config flag `var` with method-call initialisers, and should it?
