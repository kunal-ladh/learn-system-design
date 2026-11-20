---
title: "Null Safety with JSpecify"
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [JSpecify, "@NullMarked", "@Nullable", NullAway, Null safety in Spring 7]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Optional]]", "[[Spring Boot 3 to 4 Migration]]", "[[Spring Boot 4.0 — What Changed]]", "[[Argument Resolvers & Message Converters]]", "[[Spring Data JPA Repositories]]", "[[Exceptions & Error Handling]]"]
summary: "Spring Framework 7 declares nullness with the JSpecify annotations: every package is @NullMarked, so a type is non-null unless written @Nullable on the type use — the compiler still does nothing, but NullAway, IntelliJ and Kotlin now read the same contract as Spring's own code, which is how you stop guessing whether getBody() can be null."
created: 2026-11-04
updated: 2026-11-04
---

# Null Safety with JSpecify

> [!abstract] In one sentence
> JSpecify is a four-annotation standard (`@NullMarked`, `@NullUnmarked`, `@Nullable`, `@NonNull`) that turns "may this be null?" into a type-level statement checkers can verify; Spring Framework 7 adopted it wholesale (every `org.springframework` package is `@NullMarked`), so the default is non-null and `@Nullable` is the exception you must handle.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `@Nullable String[] names` and `String @Nullable [] names` are both legal JSpecify. Which one says "the array itself may be null"? And why can a type-use annotation not go on a package, while `@NullMarked` can?

## Definition

JSpecify 1.0 (July 2024) is a vendor-neutral set of nullness annotations in `org.jspecify.annotations`, backed by Google, JetBrains, Uber, Oracle, Spring and others. Two are *scope* annotations — `@NullMarked` (everything in this package/class/module is non-null unless stated) and `@NullUnmarked` (opt a region out) — and two are *type-use* annotations — `@Nullable` and `@NonNull` — which attach to a type, not to a declaration, so they can annotate array components, type arguments and wildcards. Spring Framework 7 replaced its own `org.springframework.lang.@Nullable`/`@NonNull`/`@NonNullApi` (deprecated now) with these, and Spring Boot 4, Spring Data and Spring Security followed.

## Problem solved

Before 7 the Spring annotations were declaration annotations with no standard semantics: IntelliJ understood them, Kotlin half-understood them, NullAway needed custom configuration, and nothing could express `List<@Nullable String>`. The result was defensive `if (x != null)` everywhere and NPEs in the places nobody guarded — `ResponseEntity.getBody()`, `Environment.getProperty`, `JdbcTemplate.queryForObject`. With one standard, the same annotation drives the Kotlin compiler (`-Xjspecify-annotations=strict` turns violations into errors), IntelliJ inspections and NullAway, and Spring itself builds with NullAway so its declared contracts are checked, not aspirational.

## How it works

```mermaid
flowchart TD
    pkg["package-info.java<br/>@NullMarked"] --> def["default: every type use<br/>is non-null"]
    def --> ann{"type use annotated<br/>@Nullable?"}
    ann -->|"no"| nn["caller may dereference<br/>callee must not return null"]
    ann -->|"yes"| nl["caller must check<br/>callee may return null"]
    nn --> tool["NullAway / IntelliJ / Kotlin<br/>verify both sides"]
    nl --> tool
    tool --> javac["javac: no checking at all<br/>annotations are only metadata"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Null Safety with JSpecify — How it works.excalidraw]]
> [[Null Safety with JSpecify — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Three rules carry the whole scheme:

1. **Scope sets the default.** `@NullMarked` on `package-info.java` (or a class, or `module-info.java`) makes every unannotated type use in that scope non-null. Outside any marked scope nullness is *unspecified*, which checkers treat leniently — so a project that forgets the package annotation gets no checking and no warnings.
2. **`@Nullable` is a type-use annotation.** It annotates the *type* it precedes. For `String[]`, the component type is `String` and the array type is `String[]`, so `@Nullable String[] a` means "array of possibly-null strings" and `String @Nullable [] a` means "possibly-null array of strings". Likewise `Map<String, @Nullable Long>`, `@Nullable T` on a type variable, and `List<? extends @Nullable Foo>`.
3. **Local variables are inferred.** JSpecify annotations go on fields, parameters, return types and type arguments; checkers infer locals from flow (`if (x != null)` narrows), so you never annotate `var`.

What Spring 7 declares as `@Nullable` is the useful part for you: `ResponseEntity.getBody()`, `HttpEntity.getBody()`, `Environment.getProperty(String)`, `BeanFactory.getBean` never (it throws), `JdbcTemplate.queryForObject` return (one row, column may be null), `CrudRepository.findById` returns `Optional` instead, `@RequestParam(required = false)` parameters you must mark `@Nullable` yourself or the resolver's contract is wrong, and `HandlerMethodArgumentResolver.resolveArgument` returns `@Nullable Object`. Controller `@Nullable` parameters are also honoured by Spring MVC: a missing optional param binds `null` only if the parameter is `@Nullable` or `Optional`.

## Code

The placement rule is pure Java, so it compiles without the JSpecify jar: a `TYPE_USE` annotation of your own behaves exactly like `org.jspecify.annotations.Nullable`. Read where `@Maybe` lands in each declaration.

```java
import java.lang.annotation.*;
import java.lang.reflect.*;
import java.util.*;

/** Stand-in for org.jspecify.annotations.Nullable: TYPE_USE, not a declaration annotation. */
@Target(ElementType.TYPE_USE)
@Retention(RetentionPolicy.RUNTIME)
@interface Maybe { }

class Placement {
    @Maybe String[] componentsMayBeNull;       // array non-null, each element may be null
    String @Maybe [] arrayMayBeNull;           // array may be null, elements non-null
    Map<String, @Maybe Long> valuesMayBeNull;  // keys non-null, values may be null
    List<? extends @Maybe CharSequence> wild;  // wildcard bound annotated

    /** Return type annotated: callers must check. */
    @Maybe String lookup(Map<String, String> m, String key) { return m.get(key); }

    /** Parameter annotated: callee must check, caller may pass null. */
    int length(@Maybe String s) { return s == null ? 0 : s.length(); }

    /** Generic method: T may be instantiated with a nullable type, so the return follows T. */
    <T> T firstOr(List<T> list, T fallback) { return list.isEmpty() ? fallback : list.get(0); }
}

class Demo {
    public static void main(String[] args) throws Exception {
        // Type-use annotations are visible via reflection on the annotated type, not on the field.
        AnnotatedType t = Placement.class.getDeclaredField("arrayMayBeNull").getAnnotatedType();
        System.out.println(t.isAnnotationPresent(Maybe.class));                           // true: the array type
        AnnotatedType comp = ((AnnotatedArrayType) t).getAnnotatedGenericComponentType();
        System.out.println(comp.isAnnotationPresent(Maybe.class));                        // false: String is non-null
        AnnotatedType t2 = Placement.class.getDeclaredField("componentsMayBeNull").getAnnotatedType();
        System.out.println(t2.isAnnotationPresent(Maybe.class));                          // false: the array itself
        System.out.println(((AnnotatedArrayType) t2).getAnnotatedGenericComponentType().isAnnotationPresent(Maybe.class)); // true
    }
}
```

The Spring-side shape: mark the package, then annotate only the exceptions.

```java
// snippet
// src/main/java/com/niyo/ledger/package-info.java
@org.jspecify.annotations.NullMarked
package com.niyo.ledger;

// src/main/java/com/niyo/ledger/LedgerController.java
@RestController
class LedgerController {
    private final RestClient partner;
    LedgerController(RestClient partner) { this.partner = partner; }

    @GetMapping("/balance")
    Balance balance(@RequestParam(required = false) @Nullable String currency) {   // null allowed only because annotated
        ResponseEntity<Balance> r = partner.get().uri("/balance").retrieve().toEntity(Balance.class);
        Balance body = r.getBody();                   // declared @Nullable in Framework 7
        if (body == null) throw new IllegalStateException("empty body");           // NullAway forces this branch
        return body.withCurrency(currency == null ? "INR" : currency);
    }
}
```

## Configuration

NullAway rides on Error Prone; the build is where the checking happens, not in Spring. Gradle:

```yaml
# build.gradle.kts, shown as the equivalent settings
errorprone: "com.google.errorprone:error_prone_core:2.x"
nullaway:   "com.uber.nullaway:nullaway:0.12.x"
options:
  -XepOpt:NullAway:AnnotatedPackages: "com.niyo"
  -XepOpt:NullAway:JSpecifyMode: "true"          # type-use semantics, generics, @NullMarked scopes
  -XepOpt:NullAway:OnlyNullMarked: "true"        # check only @NullMarked code (recommended during adoption)
```

There is no Spring property for null-safety; `spring-core` simply declares `org.jspecify:jspecify:1.0.0` as a compile dependency, so the annotations are on your classpath in Boot 4 without adding anything.

## What changed in Spring 6 → 7

| Spring 6.x | Spring 7 |
|---|---|
| `org.springframework.lang.@Nullable` (declaration annotation), `@NonNullApi` on packages | JSpecify `@Nullable` (type use), `@NullMarked` on every Spring package; old annotations deprecated |
| Nullness of generics and arrays inexpressible | `List<@Nullable T>`, `String @Nullable []`, `@Nullable` type variables |
| Spring built with its own checks | Spring built with NullAway in JSpecify mode; public API contracts are verified |
| Kotlin saw Spring types as platform types in places | Kotlin reads JSpecify in strict mode: `String?` vs `String` end-to-end |
| `ResponseEntity.getBody()` undocumented | Declared `@Nullable`; many signatures tightened |

Migration impact in [[Spring Boot 3 to 4 Migration]]: nothing fails at runtime, but if you already run NullAway or Kotlin strict mode, Framework 7's stricter declarations surface new errors — mostly places you dereferenced a body or a property without a check.

## Pitfalls

> [!warning] Common mistakes
> - **Forgetting `package-info.java`.** Without `@NullMarked` the package is unspecified and NullAway (in `OnlyNullMarked` mode) checks nothing; the annotations look present and do nothing.
> - **Putting `@Nullable` in the wrong position.** `@Nullable String[]` is about the elements. Checkers will tell you the array can never be null and let you dereference it.
> - **Annotating locals or `var`.** Allowed by the spec but pointless; flow analysis decides. Annotate the contract (parameters, returns, fields).
> - **Treating `@NonNull` as a validation.** It is a hint to tools; a `null` passed from un-annotated code still arrives. Keep `Objects.requireNonNull` or Bean Validation at the boundary ([[Bean Validation]]).
> - **Mixing old and new.** `org.springframework.lang.Nullable` still compiles in 7 (deprecated); a mix confuses NullAway's `AnnotatedPackages`. Migrate per package with an IDE structural replace.
> - **Optional as a field type** to dodge annotations. `Optional` is for return values; `@Nullable` fields are the designed answer ([[Optional]]).

## How it shows up at work

Your Boot 3 services have no nullness annotations, and the typical NPE is a partner-API `ResponseEntity` whose body was empty on a 204 or a timeout mapped to an empty response. The move is: add `package-info.java` with `@NullMarked` per module during the Boot 4 upgrade, enable NullAway in `OnlyNullMarked` mode so the build does not go red everywhere, and fix the handful of `getBody()`/`getProperty` sites it flags. The PAN-masking helper is a good first `@NullMarked` package: `mask(@Nullable String pan)` documents that a missing PAN is legal input and returns a non-null string, which is the contract the callers assumed anyway. For the inventory manager's Kotlin-free codebase the gain is purely static analysis; for the agent-onboarding service where DTOs are shared with Kotlin consumers it also removes the platform-type ambiguity.

## Interview questions

1. **Why did Spring 7 switch to JSpecify?** A cross-vendor standard with type-use semantics (generics, arrays) that NullAway, IntelliJ and Kotlin all read, replacing Spring's declaration-only annotations.
2. **What does `@NullMarked` do?** Sets the default for a scope: every unannotated type use is non-null; `@Nullable` marks the exceptions. Without it nullness is unspecified.
3. **Difference between `@Nullable String[]` and `String @Nullable []`?** Elements nullable vs array nullable — type-use annotations bind to the type immediately following.
4. **Does the JVM enforce any of this?** No. javac stores the annotations; enforcement is by static analysis (NullAway/Error Prone, IDE) or Kotlin's compiler.
5. **What is NullAway?** Uber's Error Prone plugin that checks nullness at compile time; `JSpecifyMode` enables type-use and generic handling; Spring itself builds with it.
6. **How does it interact with Optional?** Complementary: `Optional` for "maybe absent" return values in APIs; `@Nullable` for fields, parameters and performance-sensitive returns. Spring Data returns `Optional` from `findById` and `@Nullable` from `getBody()`.
7. **What breaks when upgrading if you already use NullAway?** Framework 7's tighter signatures flag dereferences that were silent before; nothing breaks at runtime.

## Related

### Prerequisites
- [[Optional]] · [[Exceptions & Error Handling]] · [[Reflection & Annotations]] — type-use annotations and `AnnotatedType`

### Builds on this
- [[Spring Boot 4.0 — What Changed]] · [[Spring Boot 3 to 4 Migration]]
- [[Argument Resolvers & Message Converters]] — `@Nullable` controller parameters
- [[Spring Data JPA Repositories]] — `Optional` vs `@Nullable` returns
- [[Bean Validation]] — runtime checks where static ones stop

### Questions it answers
- [[Spring Interview Questions]] · [[Java & Spring Readiness Checklist]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard
- [ ] I can name when NOT to use it
- [ ] I have solved three problems with it without hints
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which service has the most `getBody()` call sites without a null check — is that the one to mark first?
- [ ] Does our Gradle build already run Error Prone, or does NullAway need the plugin added from scratch?

Sources: https://jspecify.dev/docs/user-guide/ · https://github.com/spring-projects/spring-framework/wiki/Spring-Framework-7.0-Release-Notes · https://github.com/uber/NullAway/wiki/JSpecify-Support
