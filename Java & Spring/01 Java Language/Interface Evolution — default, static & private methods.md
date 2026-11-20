---
title: "Interface Evolution — default, static & private methods"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Default methods, Static interface methods, Private interface methods, Diamond problem]
priority: medium
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 8]]", "[[Java 9]]", "[[Lambdas & Functional Interfaces]]", "[[Sealed Classes]]", "[[Streams API]]", "[[Comparable & Comparator]]", "[[Modules (JPMS)]]"]
summary: "Default methods (Java 8) let an interface ship an implementation so that adding a method no longer breaks every implementor — the trick that retrofitted forEach, stream and sort onto Collection without touching a single implementing class; static interface methods (8) give interfaces factory homes like Comparator.comparing, and private interface methods (9) let defaults share code; the cost is a resolution rule set (class wins, then the most specific interface, else you must override) that every interviewer asks about as the diamond problem."
created: 2026-11-04
updated: 2026-11-04
---

# Interface Evolution — default, static & private methods

> [!abstract] In one sentence
> Since Java 8 an interface can carry behaviour — `default` methods with bodies, `static` factories, and (since 9) `private` helpers — so that APIs can grow without breaking implementors and so that functional interfaces can offer combinators like `andThen`; the compiler settles conflicts by preferring class implementations, then the most specific interface, and otherwise forcing you to choose with `Iface.super.m()`.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `interface A { default String who() { return "A"; } }`, `interface B extends A { default String who() { return "B"; } }`, `class C implements A, B {}`. Does `C` compile, and what does `new C().who()` return? Now make `B` *not* extend `A` — what changes?

## Definition

Before Java 8 an interface held only abstract methods and constants. [[Java 8]] added two kinds of concrete method: a **default method** (`default` modifier, has a body, inherited by implementors unless overridden) and a **static method** (callable only as `Iface.m()`, not inherited). [[Java 9]] (JEP 213) added **private** methods (instance or static) so that defaults can share code without exposing it. Interfaces still have no state (fields are implicitly `public static final`), no constructors, and all non-private members are implicitly `public`. A default method can be re-abstracted by a sub-interface (`String who();` in `B` removes `A`'s default), and `Object`'s methods (`equals`, `hashCode`, `toString`) cannot be given defaults.

## Problem solved

The motivating case was lambdas: `Collection` needed `forEach`, `stream`, `removeIf`, and `List` needed `sort`, but adding an abstract method to `Collection` would break every implementation in existence, including the ones in your own code and in every library jar. Default methods made the addition binary-compatible: old classes gain the method from the interface, and anyone can override it. The same mechanism is what lets `Map` offer `getOrDefault`, `computeIfAbsent`, `merge` and `forEach` — the methods you keep forgetting — as defaults implemented over `get`/`put`, with `HashMap` overriding them for speed. Static methods gave factories a natural home (`Comparator.comparing`, `List.of`, `Function.identity`) instead of the `Collections`/`Arrays` utility-class pattern. Private methods removed the hack of putting shared helper code in a package-private companion class.

## How it works

Dispatch for a default method is ordinary virtual dispatch: the JVM's `invokeinterface` finds the most specific implementation along the class hierarchy, then the interface hierarchy. The compiler enforces three rules when two defaults collide:

1. **Class wins.** A method inherited from a superclass (even an abstract one) beats any interface default.
2. **More specific interface wins.** If `B extends A` and both define `who()`, `B`'s default wins; `A`'s is hidden.
3. **Otherwise, you must resolve.** Two unrelated interfaces with the same default make the class uncompilable until it overrides the method; inside the override it may delegate with `A.super.who()` or `B.super.who()`.

```mermaid
flowchart TD
    call["c.m() where C implements A, B"] --> cls{"does a superclass<br/>of C define m?"}
    cls -->|"yes"| useCls["class method wins<br/>(even if abstract-then-concrete)"]
    cls -->|"no"| spec{"is one interface a<br/>subtype of the other?"}
    spec -->|"yes"| useSub["more specific default wins"]
    spec -->|"no"| both{"do both declare<br/>a default m?"}
    both -->|"yes"| err["compile error:<br/>C must override m"]
    err --> choose["override may call<br/>A.super.m() or B.super.m()"]
    both -->|"only one"| useOne["that default is inherited"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Interface Evolution — default, static & private methods — How it works.excalidraw]]
> [[Interface Evolution — default, static & private methods — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The predict question: with `B extends A`, `C` compiles and `who()` returns `"B"` (rule 2). With unrelated `A` and `B`, `C` fails to compile ("class C inherits unrelated defaults") until it overrides `who()`. Note what is *not* a diamond problem: state. Interfaces have no instance fields, so there is no C++-style duplicated-base ambiguity; only method selection needs rules.

Static interface methods are not inherited by implementing classes or sub-interfaces, which keeps `List.of` from leaking into `ArrayList`'s API. Private interface methods are invoked with `invokeinterface` from the defaults in the same interface and are invisible elsewhere.

**Interface versus abstract class** after Java 8: an abstract class can hold state, constructors, non-public members and a template method with `final` steps; an interface can be implemented by a class that already extends something, which is the only form of multiple inheritance Java has. Choose the abstract class when implementations share *state*, the interface when they share *contract* (and some reusable behaviour). [[Sealed Classes]] later added the ability to close an interface's set of implementors, which abstract classes always had through package-private constructors.

## Code

```java
import java.util.*;
import java.util.function.*;

class InterfaceFacts {
    interface Priced {
        long paise();                                              // abstract
        default String display() { return format(paise()); }      // default using a private helper
        default Priced withDiscount(int percent) {                 // returns a lambda-free anonymous impl
            long discounted = paise() * (100 - percent) / 100;
            return () -> discounted;
        }
        static Priced of(long paise) { return () -> paise; }       // static factory, not inherited
        private static String format(long p) { return "₹" + (p / 100) + "." + String.format("%02d", p % 100); }
    }

    interface Audited { default String who() { return "audited"; } }
    interface Logged  { default String who() { return "logged"; } }

    // unrelated defaults with the same signature: the class must resolve
    static class Transfer implements Priced, Audited, Logged {
        public long paise() { return 150_00; }
        @Override public String who() { return Audited.super.who() + "+" + Logged.super.who(); }
    }

    // class wins over interface default
    static class Base { public String who() { return "base"; } }
    static class Child extends Base implements Audited {}          // who() is "base"

    // a functional interface may carry defaults and still be a lambda target: one abstract method
    @FunctionalInterface
    interface Validator<T> {
        boolean test(T t);
        default Validator<T> and(Validator<? super T> other) { return t -> test(t) && other.test(t); }
        static <T> Validator<T> nonNull() { return Objects::nonNull; }
    }

    static boolean demo() {
        Validator<String> v = Validator.<String>nonNull().and(s -> !s.isBlank());
        return v.test("ok") && new Child().who().equals("base") && new Transfer().who().equals("audited+logged");
    }
}
```

**Spot the bug:** adding `default boolean equals(Object o) { … }` to an interface. It does not compile: `Object` methods cannot be defaulted, because every class already inherits them (rule 1 would always win) and because `equals` semantics belong to the class.

## Pitfalls

> [!warning] Common mistakes
> - Treating a default method as a safe addition in every case: if an implementor already has a method with the same signature but a different return type, the upgrade breaks at compile time; if it has the same signature and *different semantics*, it silently wins (rule 1).
> - Expecting static interface methods to be inherited: `MyList.of(...)` does not exist even though `List.of` does.
> - Using defaults to simulate traits with state via `ThreadLocal` or maps keyed by `this` — fragile and leaks.
> - Forgetting that a default method on a functional interface is fine but a second *abstract* method breaks every lambda.
> - `super.m()` inside an interface default refers to nothing; the form is `Iface.super.m()`, and only for *direct* super-interfaces.
> - A default that calls an abstract method the implementor forgot to make efficient (`Map.getOrDefault` on a `Map` whose `get` is O(n)) — defaults assume the abstract primitives are cheap.

## Performance notes

A default method is an ordinary virtual method; `invokeinterface` sites that see one implementation are inlined by the JIT like any monomorphic call, and bimorphic sites get a guarded inline. Megamorphic interface calls (`Collection.forEach` over many collection classes at one site) pay an itable lookup, the same as before Java 8. Static interface methods are `invokestatic` and free. There is no per-call cost for a method being a default rather than a class method.

## How it shows up at work

Spring's own interfaces lean on defaults: `WebMvcConfigurer` is entirely default methods, so your config class overrides only `addCorsMappings`; `HandlerInterceptor`, `ErrorHandler`, `ConsumerAwareRebalanceListener` in Spring Kafka, and `BeanPostProcessor` (`postProcessBeforeInitialization` defaults to returning the bean) all let you implement one method. Your own service layer can use defaults for *contract-level* helpers — a `Mapper<E, D>` interface with `default List<D> toDtos(List<E> es)` over the abstract `toDto` — which is what MapStruct generates. The `Comparator` combinators (`thenComparing`, `reversed`) you use for ordering DTOs are defaults ([[Comparable & Comparator]]). When you upgrade a library and a class of yours "accidentally overrides" a new default with different semantics, rule 1 applies without warning; `@Override` on everything you intend to override makes the intent visible.

## Interview questions

1. **Why were default methods added?** To let interfaces like `Collection` gain methods (`forEach`, `stream`) without breaking existing implementations — binary-compatible API evolution for lambdas.
2. **State the conflict resolution rules.** Superclass method beats interface default; more specific interface beats less specific; otherwise the class must override and may call `A.super.m()`.
3. **Does Java now have multiple inheritance?** Of behaviour, yes, via defaults; not of state — interfaces still have no instance fields.
4. **Can a default method override `equals` or `toString`?** No; `Object` methods cannot be defaulted.
5. **Are static interface methods inherited?** No; call them on the interface name.
6. **What did Java 9 add and why?** Private (and private static) interface methods so that defaults can share helpers without exposing them.
7. **Interface or abstract class?** Abstract class for shared state and constructors; interface for a contract a class can add to any hierarchy.
8. **Can a functional interface have default methods?** Yes, any number; it needs exactly one abstract method.

## Related

### Prerequisites
- [[Java 8]] — defaults and statics arrived with lambdas
- [[Lambdas & Functional Interfaces]] — why one abstract method matters

### Builds on this
- [[Java 9]] — private interface methods
- [[Streams API]] — `Collection.stream()` is a default
- [[Comparable & Comparator]] — `Comparator`'s default combinators
- [[Sealed Classes]] — closing the implementor set
- [[Modules (JPMS)]] — `uses`/`provides` services over interfaces

Sources: https://openjdk.org/jeps/213

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can recite the three resolution rules and the `A.super.m()` syntax
- [ ] I can name three JDK methods that exist only because of defaults
- [ ] I can say when an abstract class is still the right choice
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our interfaces have grown default methods that implementors unknowingly override?
- [ ] Would a `default` helper on our `Mapper` interfaces remove the duplicated list-mapping code across services?
