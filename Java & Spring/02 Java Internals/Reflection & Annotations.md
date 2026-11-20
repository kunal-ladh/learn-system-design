---
title: "Reflection & Annotations"
type: concept
category: Java Internals
tags: [concept, java-internals]
aliases: [Reflection, Annotations, setAccessible, --add-opens, Strong encapsulation, Retention, Annotation processor, MethodHandle, Dynamic proxy]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Modules (JPMS)]]", "[[JVM Architecture & Class Loading]]", "[[Spring AOP & Proxies]]", "[[IoC Container & Dependency Injection]]", "[[Component Scanning & Stereotypes]]", "[[Serialization]]", "[[Records]]", "[[Generics & Wildcards]]", "[[Java 16]]", "[[Java 17]]"]
summary: "Reflection lets code inspect and call classes, fields, methods and constructors it did not know at compile time (Class, Field.set, Method.invoke, Constructor.newInstance, dynamic Proxy) and annotations attach metadata that reflection can read only if retained at RUNTIME; since JDK 16/17 strong encapsulation makes setAccessible fail with InaccessibleObjectException for JDK internals unless --add-opens is passed, Method.invoke runs on method handles since JDK 18, Spring sees meta-annotations that plain reflection does not, and annotation processors generate code at compile time — the machinery under dependency injection, Jackson, Hibernate, Lombok and MapStruct."
created: 2026-11-04
updated: 2026-11-04
---

# Reflection & Annotations

> [!abstract] In one sentence
> Reflection is the JVM's runtime mirror of the class file — enumerate and invoke members by name, create instances without `new`, break `private` with `setAccessible` (unless a module says no) — and annotations are structured metadata that survives to runtime only with `@Retention(RUNTIME)`; together they are how a framework finds your `@Service`, injects its `private final` fields, proxies its `@Transactional` methods and maps its JSON, at a cost in speed, type safety and, since JDK 17, in `--add-opens` flags.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You write `@interface Audited {}` with no meta-annotations and annotate a method with it. At runtime `method.isAnnotationPresent(Audited.class)` returns what, and where did the annotation go?

## Definition

`java.lang.reflect` exposes `Class<?>` (from `obj.getClass()`, `Foo.class`, `Class.forName(name)` which also initialises the class unless told not to), `Field`, `Method`, `Constructor`, `Parameter`, `RecordComponent` ([[Java 16]]), `Modifier`, and generic signatures (`ParameterizedType`, `TypeVariable` — the erased generics are still in the class file's `Signature` attributes, which is how Jackson's `TypeReference` works, see [[Generics & Wildcards]]). `getFields()`/`getMethods()` return public members including inherited; `getDeclaredFields()`/`getDeclaredMethods()` return all members of that class only. `Method.invoke(target, args...)` boxes arguments and wraps any exception the method throws in `InvocationTargetException`. `AccessibleObject.setAccessible(true)` disables Java-language access checks, subject to module rules: within the unnamed module (the classpath) everything is open; into a named module, a package must be `opens` to you, and the JDK's own modules open nothing by default. JDK 9–15 permitted illegal access with a warning; [[Java 16]] (JEP 396) switched the default to deny, [[Java 17]] (JEP 403) removed `--illegal-access` entirely, leaving `--add-opens <module>/<package>=ALL-UNNAMED` (or `Add-Opens` in a jar manifest) as the only door. `InaccessibleObjectException` is the error. `java.lang.reflect.Proxy` creates an implementation of interfaces whose calls go to an `InvocationHandler` — the JDK dynamic proxy Spring uses for interface-typed beans. `MethodHandle` and `VarHandle` (`java.lang.invoke`) are the typed, faster alternative; since JDK 18 (JEP 416) `Method.invoke` and `Field.get/set` are implemented on method handles.

An **annotation** is an interface declared with `@interface`, with elements (methods) that may have defaults and whose types are limited to primitives, `String`, `Class`, enums, annotations and arrays of those. Meta-annotations: `@Retention(SOURCE | CLASS | RUNTIME)` — **the default is `CLASS`**, in the class file but invisible to reflection (the predict question: `false`, it is in the `.class` but not loaded); `@Target(ElementType…)` including `TYPE_USE`, `TYPE_PARAMETER`, `RECORD_COMPONENT`; `@Inherited` (subclasses see a class-level annotation; never methods or fields); `@Repeatable(Container.class)`; `@Documented`. At runtime an annotation instance is a `Proxy` with `equals`/`hashCode`/`toString` defined over its elements. Plain reflection does **not** see meta-annotations (an annotation on an annotation); Spring's `MergedAnnotations`/`AnnotatedElementUtils` do, which is what makes `@RestController` behave as `@Controller` + `@ResponseBody`. **Annotation processors** (`javax.annotation.processing.Processor`, registered via `META-INF/services`) run inside `javac`, see the source model (`javax.lang.model`) and can generate new files — MapStruct, Immutables, Dagger, Boot's `spring-boot-configuration-processor` — but cannot modify existing classes (Lombok does, by reaching into `javac`'s AST, which is why it needs `-proc` setup and breaks on compiler changes).

## Problem solved

A framework cannot `new` your classes or call your methods by name at compile time, because it was compiled before your code existed. Reflection closes that gap: discover classes (Spring scans the classpath with ASM, *without* loading classes, then loads the matches), read their metadata (annotations, constructor parameters, generic types), instantiate them, inject their dependencies, and wrap them in proxies — all driven by names and annotations rather than by code you wrote. Annotations replace the XML of 2005 with metadata that lives next to the code and is checked for spelling by the compiler. The costs: no compile-time safety (a typo in a `@Value("${...}")` is a runtime error), slower calls than direct ones (less so since JDK 18), opacity to the JIT (inlining across `invoke` is harder), and a design that assumes the JVM will let you in — which strong encapsulation ended for JDK internals, and which GraalVM native image ends for everything unless you declare reflection hints up front (Spring 6 AOT, `RuntimeHints`).

## How it works

**Reading members.** `Class` caches its `ReflectionData` (arrays of `Field`/`Method`, weakly referenced) and every `getDeclaredMethods()` call returns *copies* — cache the `Method` objects you look up repeatedly. `Method.invoke` checks access (once per `Method` object if `setAccessible(true)` was called — hence `setAccessible` being a performance trick, not just an access trick), adapts arguments, and dispatches through a `MethodHandle` (JDK 18+) or, earlier, through a generated accessor after `inflation` (15 calls through native, then a bytecode-generated class).

**Access checks and modules.** `setAccessible(true)` succeeds when: the member is public in an exported package; or the caller is in the same module; or the target package is `opens` (unconditionally or to the caller's module). The unnamed module (classpath) is open to everyone, which is why Spring can inject your `private` fields; `java.base` is not, which is why `Field.set` on `String.value` throws `InaccessibleObjectException` since 16 unless `--add-opens java.base/java.lang=ALL-UNNAMED`.

**Annotation retention.** `SOURCE` annotations vanish after `javac` (`@Override`, `@SuppressWarnings`, Lombok's); `CLASS` annotations are in the `RuntimeInvisibleAnnotations` attribute (bytecode tools and ASM see them; reflection does not); `RUNTIME` annotations are in `RuntimeVisibleAnnotations` and are parsed into proxy instances lazily on first `getAnnotation`.

> [!example] Where an annotation lives, by @Retention
> ![[Reflection & Annotations — Where an annotation lives, by @Retention.excalidraw]]
> [[Reflection & Annotations — Where an annotation lives, by @Retention.excalidraw|Open in Excalidraw]] — the default CLASS is the trap: present in the class file, invisible to isAnnotationPresent

%% excalidraw-spec
{"kind": "grid", "title": "Where an annotation lives, by @Retention", "col_labels": ["", "in .java", "in .class", "reflection", "ASM / bytecode tools", "annotation processor"], "row_labels": ["SOURCE", "CLASS (default)", "RUNTIME"], "rows": [ ["", "yes", "no", "no", "no", "yes"], ["", "yes", "RuntimeInvisibleAnnotations", "no", "yes", "yes"], ["", "yes", "RuntimeVisibleAnnotations", "yes", "yes", "yes"] ], "highlight": [ [1, 3], [2, 3] ], "caption": "the default CLASS is the trap: present in the class file, invisible to isAnnotationPresent"}
%%

```mermaid
flowchart TD
    sa["field.setAccessible(true)"] --> pub{"public member in an<br/>exported package?"}
    pub -->|"yes"| ok["allowed"]
    pub -->|"no"| same{"caller in the same module?"}
    same -->|"yes"| ok
    same -->|"no"| unnamed{"target in the unnamed<br/>module (classpath)?"}
    unnamed -->|"yes"| ok
    unnamed -->|"no"| opens{"package opened to caller?<br/>opens / --add-opens"}
    opens -->|"yes"| ok
    opens -->|"no (JDK 16+)"| ioe["InaccessibleObjectException"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Reflection & Annotations — How it works.excalidraw]]
> [[Reflection & Annotations — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Spring's use, end to end.** `ClassPathScanningCandidateComponentProvider` reads class files with ASM and filters by `@Component` meta-annotations; `BeanDefinition`s record constructor and annotation metadata; instantiation is `Constructor.newInstance` (or a CGLIB subclass for `@Configuration`); `@Autowired` fields are `Field.set` after `setAccessible(true)`; `@Transactional`, `@Cacheable`, `@Async` are honoured by a JDK `Proxy` (interfaces) or CGLIB/ByteBuddy subclass (classes) — see [[Spring AOP & Proxies]] and [[IoC Container & Dependency Injection]].

## Code

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.lang.annotation.*;
import java.lang.reflect.*;

class ReflectionFacts {
    // an annotation that reflection can see: RUNTIME retention, method target
    @Retention(RetentionPolicy.RUNTIME) @Target(ElementType.METHOD)
    @interface Audited { String action() default ""; boolean sensitive() default false; }

    // Spot the bug: the default retention
    @Target(ElementType.METHOD)
    @interface Traced { }

    static class PaymentService {
        @Audited(action = "debit", sensitive = true) public String debit(long minor) { return "debited " + minor; }
        @Traced public void ping() { }
        private String secret = "s3cr3t";
    }

    // a tiny dependency injector: constructor + private field injection
    static <T> T instantiate(Class<T> type, Map<Class<?>, Object> beans) throws ReflectiveOperationException {
        Constructor<?> ctor = type.getDeclaredConstructors()[0];
        Object[] args = Arrays.stream(ctor.getParameterTypes()).map(beans::get).toArray();
        ctor.setAccessible(true);                                          // fine: same module / classpath
        T instance = type.cast(ctor.newInstance(args));
        for (Field f : type.getDeclaredFields()) {
            if (beans.containsKey(f.getType())) { f.setAccessible(true); f.set(instance, beans.get(f.getType())); }
        }
        return instance;
    }

    // reading annotations, caching Method objects, unwrapping InvocationTargetException
    static final Map<Method, Audited> AUDITED = new ConcurrentHashMap<>();
    static Object invokeAudited(Object target, String name, Object... args) throws Exception {
        Method m = Arrays.stream(target.getClass().getMethods()).filter(x -> x.getName().equals(name)).findFirst().orElseThrow();
        Audited a = AUDITED.computeIfAbsent(m, x -> x.getAnnotation(Audited.class));   // null if absent: nothing cached
        try { return m.invoke(target, args); }
        catch (InvocationTargetException e) { throw (Exception) e.getCause(); }    // the real exception
    }
    static boolean tracedVisible() throws NoSuchMethodException {
        return PaymentService.class.getMethod("ping").isAnnotationPresent(Traced.class);   // false: CLASS retention
    }

    // a JDK dynamic proxy: what Spring builds for interface-typed @Transactional beans
    interface Ledger { String post(String entry); }
    static Ledger logged(Ledger real, List<String> log) {
        return (Ledger) Proxy.newProxyInstance(Ledger.class.getClassLoader(), new Class<?>[]{Ledger.class},
            (proxy, method, margs) -> {
                log.add(method.getName());
                try { return method.invoke(real, margs); } catch (InvocationTargetException e) { throw e.getCause(); }
            });
    }

    // strong encapsulation: this throws InaccessibleObjectException on JDK 16+ without --add-opens
    static boolean canOpenString() {
        try { Field v = String.class.getDeclaredField("value"); v.setAccessible(true); return true; }
        catch (InaccessibleObjectException | NoSuchFieldException e) { return false; }
    }

    // records: components are reflective too
    record Transfer(String from, String to, long minor) {}
    static List<String> componentNames() {
        return Arrays.stream(Transfer.class.getRecordComponents()).map(RecordComponent::getName).toList();
    }
}
```

**Spot the bug:** `@Traced` has no `@Retention`, so it defaults to `CLASS`; `tracedVisible()` returns `false` and any aspect keyed on it silently never fires. Every annotation a framework must read needs `@Retention(RetentionPolicy.RUNTIME)`.

## Performance characteristics

| Operation | Cost | Note |
|---|---|---|
| `Class.forName(name)` | class loading + linking + initialisation on first call; then a lookup | `forName(name, false, loader)` skips initialisation |
| `getDeclaredMethods()` | copies an array each call | cache `Method` objects |
| `Method.invoke` (JDK 18+) | method-handle dispatch, ~2–5× a direct call; boxing of primitives | JIT can inline a constant `MethodHandle`, not a `Method` |
| `Method.invoke` (≤ JDK 17) | native for the first 15 calls, then a generated accessor | `sun.reflect.inflationThreshold` |
| `setAccessible(true)` | one-time check; removes per-call access check | also a module check since JDK 9 |
| `getAnnotation` | parsed and proxied on first access, then cached on the `Class` | annotation proxies are cheap afterwards |
| JDK `Proxy` call | `InvocationHandler.invoke` + `Method.invoke` + boxing | CGLIB/ByteBuddy subclasses avoid the reflective call |
| annotation processing | compile time only | zero runtime cost: the reason for MapStruct over reflective mappers |
| native image / AOT | reflection must be declared ahead of time | missing hints fail at runtime, not build time |

## Pitfalls

> [!warning] Common mistakes
> - Forgetting `@Retention(RUNTIME)` — the single most common custom-annotation bug.
> - `@Inherited` expectations: it applies to class-level annotations on subclasses only; annotations on overridden methods are never inherited. Spring looks up the hierarchy itself for some (`@Transactional` on an interface is honoured for JDK proxies).
> - Catching the method's exception around `invoke`: it arrives as `InvocationTargetException`; unwrap `getCause()`.
> - Reflecting into `java.base` (`String.value`, `Unsafe`, `ClassLoader` internals) on JDK 17+: `InaccessibleObjectException`; the fix is `--add-opens`, the better fix is to stop (use `VarHandle`, `MethodHandles.privateLookupIn` on your own classes, or a supported API).
> - `Class.newInstance()` (deprecated): propagates checked exceptions unchecked; use `getDeclaredConstructor().newInstance()`.
> - Reading generic types from erased places: `List<String>` on a local variable is gone; on a field or method signature it survives (`getGenericType`).
> - Assuming `getMethods()` order or `getDeclaredFields()` order is declaration order — unspecified (HotSpot happens to keep declaration order for fields).
> - Reflection on `private` members of records or sealed classes to mutate them: records' fields are `final` and `Field.set` on them throws `IllegalAccessException` even after `setAccessible`.
> - Expecting plain reflection to see Spring's meta-annotations (`@RestController` is not `@Controller` to `isAnnotationPresent`); use `AnnotatedElementUtils`.
> - Lombok's annotations are `SOURCE`-retained; nothing of them exists at runtime, including for Jackson or Hibernate to read.

## How it shows up at work

Every `@Service` in a Boot 3 service is found by ASM scanning, built by `Constructor.newInstance`, and — if it has `@Autowired` fields rather than constructor injection — filled by `Field.set` after `setAccessible`; Jackson maps JSON with `BeanDescription`s built from reflection (and `ParameterNamesModule`/records for constructor binding), Hibernate sets entity fields the same way, and Micrometer, Spring Security's `@PreAuthorize` and Spring Kafka's `@KafkaListener` are all annotation lookups plus proxies. The JDK 17 upgrade is where strong encapsulation bit: libraries that poked `java.base` (older Groovy, Hazelcast, some Netty allocators reading `Unsafe`, Lombok's AST hooks) needed `--add-opens` in `JAVA_TOOL_OPTIONS` on the container or a version bump — the first thing to grep for in a Kubernetes manifest when a pod fails with `InaccessibleObjectException` after a base-image change. MapStruct and the `spring-boot-configuration-processor` are the annotation-processor side: generated mapping code and `spring-configuration-metadata.json` for `@ConfigurationProperties`, zero runtime reflection. A custom `@Audited` annotation plus a Spring AOP aspect ([[Spring AOP & Proxies]]) is the usual way to log sensitive ledger operations — and the usual way to discover the self-invocation and retention traps.

## Interview questions

1. **What is reflection and what does it cost?** Runtime inspection and invocation of members by name; slower than direct calls (boxing, dispatch, no inlining), no compile-time checks, and module access rules.
2. **`getMethods()` vs `getDeclaredMethods()`?** Public including inherited vs all declared on that class only.
3. **What does `setAccessible(true)` do and when does it fail?** Suppresses language access checks; fails with `InaccessibleObjectException` when the target package is in a named module not opened to the caller (JDK internals since 16/17).
4. **How do you fix `InaccessibleObjectException` on JDK 17?** `--add-opens module/package=ALL-UNNAMED`, or stop using the internal API.
5. **What are the retention policies, and the default?** `SOURCE`, `CLASS` (default), `RUNTIME`; only `RUNTIME` is visible to reflection.
6. **How does Spring see `@RestController` as `@Controller`?** Meta-annotations via `MergedAnnotations`; plain reflection does not look at annotations on annotations.
7. **What is an annotation processor?** A `javac` plugin that reads the source model and generates new files at compile time; cannot modify existing classes (Lombok hacks the AST).
8. **How does a JDK dynamic proxy work and what is its limit?** `Proxy.newProxyInstance` generates a class implementing the given interfaces, routing calls to an `InvocationHandler`; interfaces only — classes need CGLIB/ByteBuddy subclassing, so `final` methods and classes cannot be proxied.

## Related

### Prerequisites
- [[JVM Architecture & Class Loading]] — class objects, loaders and initialisation
- [[Modules (JPMS)]] — `opens`, `exports`, the unnamed module

### Builds on this
- [[Spring AOP & Proxies]] — JDK proxies vs CGLIB, self-invocation
- [[IoC Container & Dependency Injection]] and [[Component Scanning & Stereotypes]] — reflection-driven wiring
- [[Serialization]] — fields filled without constructors
- [[Records]] — `getRecordComponents`
- [[Generics & Wildcards]] — generic signatures in class files
- [[Java 16]] and [[Java 17]] — JEP 396 and JEP 403

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the setAccessible decision (module, opens, unnamed) on a whiteboard
- [ ] I can write a RUNTIME annotation and read it, unwrapping InvocationTargetException
- [ ] I can explain what strong encapsulation changed in 16/17 and how `--add-opens` works
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which `--add-opens` flags are in our container `JAVA_TOOL_OPTIONS`, and which library needs each one?
- [ ] Which of our custom annotations are read by aspects, and do all of them declare `RUNTIME` retention?

Sources: https://openjdk.org/jeps/396 · https://openjdk.org/jeps/403 · https://openjdk.org/jeps/416
