---
title: "Generics & Wildcards"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Generics, Type erasure, PECS, Wildcards, Bounded types, Type tokens]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[var & Local Type Inference]]", "[[Lambdas & Functional Interfaces]]", "[[Comparable & Comparator]]", "[[Reflection & Annotations]]", "[[Collectors]]", "[[Records]]", "[[Sealed Classes]]", "[[Java 8]]"]
summary: "Generics give compile-time type safety over erased bytecode: List<String> and List<Integer> are the same class at runtime, generic types are invariant (List<Dog> is not a List<Animal>), and wildcards with the PECS rule (? extends for producers, ? super for consumers) restore the flexibility invariance removes — the facts behind every ClassCastException from a raw type, every Jackson TypeReference, and every Comparator<? super T> signature."
created: 2026-11-04
updated: 2026-11-04
---

# Generics & Wildcards

> [!abstract] In one sentence
> Generics let the compiler prove that a container holds what you say it holds and then erase the proof, so runtime sees only `List`; invariance keeps that proof sound, and `? extends T` / `? super T` let you write methods that accept the family of types the proof would otherwise forbid.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Why does `List<Animal> a = new ArrayList<Dog>();` fail to compile while `Animal[] a = new Dog[1];` compiles — and which one blows up at runtime when you store a `Cat`?

## Definition

A **generic type** is a class or interface parameterised over types: `List<E>`, `Map<K, V>`, `Function<T, R>`. A **generic method** declares its own type parameters: `static <T extends Comparable<? super T>> T max(Collection<? extends T> c)`. Type parameters can have **bounds** (`T extends Number`, `T extends Number & Comparable<T>`). A **wildcard** `?` stands for an unknown type argument: unbounded `List<?>`, upper-bounded `List<? extends Number>` (any list of Numbers or subtypes), lower-bounded `List<? super Integer>` (any list that can accept an Integer). Generics arrived in Java 5 and are implemented by **erasure**: the compiler checks everything, then replaces each type variable with its bound (`Object` if none) and inserts casts at use sites. `List<String>` and `List<Integer>` share one class file, one `Class` object and one `instanceof` answer.

## Problem solved

Before Java 5 every collection held `Object` and every read needed a cast that could fail far from the bug. Generics move the check to the declaration, so `List<String>` cannot receive an `Integer` and `get(0)` needs no cast. The design constraint was binary compatibility: Java 5 code had to run on the old JVM with old libraries, so types are erased instead of reified (C# reifies; Java chose migration compatibility). The arrays-versus-generics asymmetry in the predict question is the direct consequence: arrays are **covariant** and checked at runtime (`ArrayStoreException` when you put a `Cat` into a `Dog[]` seen as `Animal[]`), generics are **invariant** and checked at compile time, because after erasure there is nothing left to check at runtime.

## How it works

Invariance is what makes the proof sound: if `List<Dog>` were a `List<Animal>`, you could add a `Cat` through the `Animal` view and the `Dog` reader would fail later. Wildcards reopen the door in a controlled way. `List<? extends Animal>` is a list of *some* subtype of Animal: you may read `Animal`s out (every element is at least an Animal) but you may not `add` anything except `null` (the compiler does not know which subtype). `List<? super Dog>` is a list of *some* supertype of Dog: you may `add` a `Dog` (every supertype accepts one) but reading gives you `Object`. That is **PECS** — Producer Extends, Consumer Super — and it is why `Collections.copy(List<? super T> dest, List<? extends T> src)` and `Comparator<? super T>` look the way they do.

```mermaid
flowchart TD
    q{"does the method read T out<br/>or write T in?"}
    q -->|"reads only (producer)"| ext["? extends T<br/>get returns T, add forbidden"]
    q -->|"writes only (consumer)"| sup["? super T<br/>add(T) ok, get returns Object"]
    q -->|"both"| exact["exact type T<br/>no wildcard"]
    q -->|"neither (size, clear)"| unb["? (unbounded)<br/>equivalent to ? extends Object"]
    ext --> e1["src: Collection of ? extends Number"]
    sup --> e2["Comparator of ? super T"]
    exact --> e3["List of T: swap(i, j)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Generics & Wildcards — How it works.excalidraw]]
> [[Generics & Wildcards — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Erasure has visible side effects you must be able to explain. A `T` field erases to `Object`, so `new T()` and `new T[]` are illegal and `T.class` does not exist; the workaround is a **type token** (`Class<T> clazz` parameter) or a **super type token** (an anonymous subclass of a generic class whose superclass type argument survives erasure in the class's `Signature` attribute — this is Jackson's `TypeReference<List<Order>>`). Overloads `m(List<String>)` and `m(List<Integer>)` clash because they erase to the same descriptor. When a subclass narrows a generic method's signature, the compiler emits a synthetic **bridge method** with the erased signature that casts and delegates, which is what shows up in stack traces as `compareTo(Object)`. Mixing generic and raw types produces **heap pollution**: a `List<String>` that actually contains an `Integer`, with the `ClassCastException` thrown at the `get` site, not the `add` site. Varargs of a generic type always pollutes the heap, hence `@SafeVarargs`. `instanceof List<String>` is rejected; `instanceof List<?>` is allowed because it is reifiable. Static members cannot use the class's type parameter because there is one static per erased class.

Type inference improved in [[Java 8]] (target typing through method arguments, so `Collections.emptyList()` works as an argument) and is what makes `var` ([[var & Local Type Inference]]) and lambda typing ([[Lambdas & Functional Interfaces]]) possible.

## Code

```java
import java.util.*;
import java.util.function.*;

class GenericsFacts {
    sealed interface Animal permits Dog, Cat {}
    record Dog(String name) implements Animal {}
    record Cat(String name) implements Animal {}

    // PECS: src produces T, dest consumes T
    static <T> void copyInto(List<? super T> dest, List<? extends T> src) {
        for (T t : src) dest.add(t);
    }

    // recursive bound: T must be comparable to itself or a supertype (so Comparable<Animal> works for Dog)
    static <T extends Comparable<? super T>> T max(Collection<? extends T> items) {
        Iterator<? extends T> it = items.iterator();
        T best = it.next();
        while (it.hasNext()) { T next = it.next(); if (next.compareTo(best) > 0) best = next; }
        return best;
    }

    // type token: the only way to get T's class after erasure
    static <T> T firstOfType(List<?> mixed, Class<T> type) {
        for (Object o : mixed) if (type.isInstance(o)) return type.cast(o);
        return null;
    }

    // wildcard capture: the helper gives the unknown type a name
    static void swapFirstTwo(List<?> list) { swapHelper(list); }
    private static <E> void swapHelper(List<E> list) {
        E tmp = list.get(0); list.set(0, list.get(1)); list.set(1, tmp);
    }

    // generic array creation is illegal; this is the sanctioned unchecked workaround
    @SuppressWarnings("unchecked")
    static <T> T[] newArray(Class<T> type, int n) {
        return (T[]) java.lang.reflect.Array.newInstance(type, n);
    }

    static void whatCompiles() {
        List<? extends Animal> animals = new ArrayList<Dog>();   // ok: upper bound
        Animal a = animals.get(0);                               // ok: reading gives Animal
        // animals.add(new Dog("rex"));                          // error: capture of ? extends Animal
        List<? super Dog> sink = new ArrayList<Animal>();        // ok: lower bound
        sink.add(new Dog("rex"));                                // ok: writing a Dog
        Object o = sink.get(0);                                  // reading gives Object
        Function<? super Animal, ? extends String> f = x -> x.toString();
        String s = f.apply(new Cat("tom"));
    }
}
```

**Spot the bug:** `static <T> T fromJson(String json) { return mapper.readValue(json, (Class<T>) Object.class); }` — `T` is erased, the cast is unchecked, and the caller gets a `LinkedHashMap` where it expected an `Order`, failing at the first field access. Pass `Class<T>` or a `TypeReference<T>`.

## Pitfalls

> [!warning] Common mistakes
> - Raw types (`List list = …`) silently disable all checks and are the usual source of `ClassCastException` three stack frames away from the mistake.
> - Assuming `List<Dog>` is a `List<Animal>`. It is not; use `List<? extends Animal>` for read-only access.
> - Writing `? extends` on a parameter you add to — the compiler will reject `add`, and people "fix" it by removing the wildcard from a signature that should have been `? super`.
> - `Comparator<T>` where `Comparator<? super T>` was meant: `Comparator<Animal>` is then unusable for `List<Dog>`.
> - `Objects.equals(listOfInteger, listOfLong)` style mismatches compile fine because generics do not participate in `equals`; `List<Integer>.contains(1L)` is always false and compiles.
> - Generic varargs (`List<T>...`) without `@SafeVarargs` warns for a reason: the array is `List[]` and can be polluted.
> - `catch (T e)` and `throws T` are not allowed for class type parameters (exceptions must be reifiable), but a generic method may declare `<E extends Exception> void run() throws E` — the "sneaky throws" trick relies on it.
> - Jackson, Spring's `RestClient` and `ParameterizedTypeReference`: `List<Order>` must be given as a type reference or you get `List<LinkedHashMap>`.

## Performance notes

Erasure means generics have no runtime representation and no cost beyond the inserted `checkcast` instructions, which the JIT usually eliminates after profiling. The real cost is boxing: `List<Integer>` stores objects, `int[]` stores values; `Map<Long, …>` boxes every key ([[Boxing, Integer Cache & Numeric Pitfalls]]). Project Valhalla's value classes and generics over primitives are the long-term fix; until then use primitive streams and primitive-specialised collections in hot paths.

## How it shows up at work

DTO mapping is where generics meet erasure daily: `RestClient.get().retrieve().body(new ParameterizedTypeReference<List<CustomerDto>>() {})`, Jackson's `TypeReference`, and `@KafkaListener` payloads typed via `JsonDeserializer` with `TypeReference` or trusted-package type headers. A generic base repository (`CrudRepository<T, ID>`) works because Spring Data reads the type arguments from your interface's `Signature` attribute through reflection, the same super-type-token trick. Generic `ApiResponse<T>` envelopes need `? extends` on the service layer and a concrete type at the controller. In your Kafka consumers the `ConsumerRecord<String, Payload>` type parameters are erased, so a wrongly configured deserialiser produces a `ClassCastException` at the listener method, not at the consumer. `MapStruct` and `Spring Converter<S, T>` registries key on the erased class plus resolved type arguments (`ResolvableType`), which is why a converter for `List<String>` and one for `List<Integer>` cannot be distinguished by class alone.

## Interview questions

1. **What is type erasure and why did Java choose it?** Type arguments are checked at compile time and removed from bytecode for binary compatibility with pre-5 code; runtime sees raw types.
2. **Why are generics invariant and arrays covariant?** Arrays carry their element type at runtime and check stores (`ArrayStoreException`); generics cannot, so invariance keeps them sound at compile time.
3. **Explain PECS.** `? extends T` when you only read T from the structure (producer); `? super T` when you only write T into it (consumer); exact `T` for both.
4. **Why can you not do `new T()` or `T[]`?** `T` is erased; the constructor and array type do not exist at runtime. Use a `Class<T>` token or `Array.newInstance`.
5. **What is a bridge method?** A compiler-generated method with the erased signature that delegates to the specialised override, preserving polymorphism after erasure.
6. **What is heap pollution?** A parameterised variable referring to an object of the wrong type argument, via raw types, unchecked casts or generic varargs; the `ClassCastException` appears at a later read.
7. **How does Jackson's `TypeReference` survive erasure?** The anonymous subclass records its generic superclass in the class file's `Signature` attribute, readable by reflection.
8. **What does `<T extends Comparable<? super T>>` buy over `<T extends Comparable<T>>`?** It accepts types whose `compareTo` is defined on a supertype, e.g. a `Dog` that inherits `Comparable<Animal>`.

## Related

### Prerequisites
- [[Java 8]] — improved target typing that modern generic code relies on

### Builds on this
- [[var & Local Type Inference]] — inferring from generic initialisers
- [[Lambdas & Functional Interfaces]] — `Function<? super T, ? extends R>` everywhere
- [[Comparable & Comparator]] — the canonical recursive bound
- [[Collectors]] — the most wildcard-dense signatures in the JDK
- [[Reflection & Annotations]] — reading `Signature` attributes
- [[Records]] and [[Sealed Classes]] — generic records and sealed hierarchies
- [[Boxing, Integer Cache & Numeric Pitfalls]] — the cost of generics over primitives

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can explain invariance with the Dog/Cat example and derive PECS from it
- [ ] I can write `max` with the recursive bound from memory
- [ ] I can list five things erasure forbids and the workaround for each
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Where do our services still use raw types (`@SuppressWarnings("unchecked")` count per module)?
- [ ] Which of our Kafka consumers rely on type headers versus an explicit `TypeReference`, and what happens on a producer-side class rename?
