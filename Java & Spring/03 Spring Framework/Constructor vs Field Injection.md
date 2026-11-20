---
title: Constructor vs Field Injection
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: [Injection styles, Setter injection, "@Autowired on fields"]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[IoC Container & Dependency Injection]]", "[[Circular Dependencies]]", "[[Immutability in Java]]", "[[Testing Spring Applications]]", "[[Null Safety with JSpecify]]"]
summary: "Constructor injection makes dependencies explicit, final and testable with plain new, and turns a circular dependency into a startup error; field injection hides dependencies behind reflection, forbids final, needs ReflectionTestUtils in tests and tolerated cycles until Boot 2.6 — which is why the Spring team recommends constructors, setters for optional collaborators, and fields for nothing new."
created: 2026-11-04
updated: 2026-11-04
---

# Constructor vs Field Injection

> [!abstract] In one sentence
> Prefer constructor injection because it makes the dependency list a compile-time contract — immutable, visible, mockable with `new`, and impossible to cycle silently — and reserve setters for genuinely optional collaborators; field injection is reflection writing into private state, which is why your tests need `ReflectionTestUtils` and why cycles stayed hidden in your Boot 2 services.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A class has two constructors, neither annotated. Which does Spring use? Now add `@Autowired` to one — and what if you add it to both?

## Definition

Spring supports three injection styles. **Constructor injection** passes dependencies as constructor arguments; with a single constructor no annotation is needed (Framework 4.3+), with several you mark one `@Autowired`. **Setter injection** calls `@Autowired` setters after construction. **Field injection** writes directly into `@Autowired`/`@Inject`/`@Resource` fields via reflection, after construction and before any init callback ([[Bean Lifecycle]]). All three are resolved by `AutowiredAnnotationBeanPostProcessor` (`@Resource` by `CommonAnnotationBeanPostProcessor`, which matches by *name* first).

## Problem solved

The question is not "does injection work" — all three do — but what the class promises to the reader, the test and the container. A constructor promises "I cannot exist without these"; the compiler enforces it, so a unit test cannot forget a dependency and a `null` collaborator cannot appear. Fields promise nothing: the class compiles and instantiates with every dependency `null`, and the failure surfaces as an NPE in the first method that needs one, often in a test that was never meant to need Spring.

## How it works

```mermaid
flowchart TD
    s(["Choose injection style"]) --> d1{"Is the dependency<br/>required?"}
    d1 -->|"yes"| c["Constructor parameter<br/>(final field, no annotation<br/>with one constructor)"]
    d1 -->|"optional"| d2{"Can a default<br/>stand in?"}
    d2 -->|"yes"| s1["Constructor with<br/>ObjectProvider or<br/>@Nullable param"]
    d2 -->|"no, set later"| st["Setter with<br/>@Autowired(required=false)"]
    c --> d3{"Too many parameters?"}
    d3 -->|"> 5 or so"| r["Split the class — the<br/>constructor exposed a<br/>design problem"]
    d3 -->|"no"| ok(["Done"])
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Constructor vs Field Injection — How it works.excalidraw]]
> [[Constructor vs Field Injection — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Constructor selection.** With one constructor Spring uses it. With several and none annotated, Spring uses the no-arg constructor if present (and injects nothing), otherwise fails. `@Autowired` on exactly one constructor selects it; on several, all but one must be `@Autowired(required = false)` and Spring picks the one with the most satisfiable parameters. That answers the predict question: with two `@Autowired(required = true)` constructors startup fails.

**What each style gives you.**

| | Constructor | Setter | Field |
|---|---|---|---|
| `final` fields, immutable object | Yes | No | No |
| Dependencies visible in the API | Yes | Partly | No |
| Plain `new` in unit tests | Yes | Yes | Needs reflection |
| Cycle detection | Fails at startup | Resolved via early reference (if allowed) | Resolved via early reference (if allowed) |
| Works without Spring (CDI, manual wiring) | Yes | Yes | Only with a container |
| Boilerplate | Lombok `@RequiredArgsConstructor` or a record-like constructor | A setter per dependency | One annotation per field |

**Why cycles differ.** The container needs a *reference* to the half-built bean to break A→B→A. With fields and setters, the object exists after the constructor returns, so an early reference can be handed to B before A is fully populated. With constructor injection A does not exist until B exists, so there is nothing to hand out: `BeanCurrentlyInCreationException` ([[Circular Dependencies]]). Since Boot 2.6 even the field-based resolution is off by default, so the practical difference today is the *clarity* of the failure, not whether it fails.

**Optional dependencies.** `ObjectProvider<T>` (preferred), `Optional<T>`, `@Autowired(required = false)` on a setter or field, `@Nullable` parameter (JSpecify in Framework 7 — [[Null Safety with JSpecify]]), or a `List<T>` that may be empty. Any of these is better than a setter that is "sometimes called".

**`@Autowired` vs `@Inject` vs `@Resource`.** `@Autowired` (Spring) and `@Inject` (`jakarta.inject`) resolve by type then qualifier; `@Autowired` adds `required`. `@Resource` (`jakarta.annotation`) resolves by *name* first (field name or `name` attribute), then type — which is why a renamed field changes the injected bean. In Boot 3/4 only the `jakarta.*` forms are recognised; `javax.inject.Inject` is ignored silently, a known Boot 2→3 migration trap.

## Code

The testability argument, demonstrated: constructor-injected code is unit-tested with `new` and a hand-written fake; the field-injected version needs reflection to even construct.

```java
import java.lang.reflect.Field;
import java.util.*;

interface LedgerClient { boolean post(String entry); }

/** Constructor injection: explicit, final, testable with new. */
class PaymentServiceCtor {
    private final LedgerClient ledger;
    PaymentServiceCtor(LedgerClient ledger) { this.ledger = Objects.requireNonNull(ledger); }
    boolean pay(String id) { return ledger.post("PAY " + id); }
}

/** Field injection: compiles with ledger == null; only a container (or reflection) can fix that. */
class PaymentServiceField {
    private LedgerClient ledger;                 // would carry @Autowired / @Inject in Spring
    boolean pay(String id) { return ledger.post("PAY " + id); }
}

class Demo {
    public static void main(String[] args) throws Exception {
        List<String> posted = new ArrayList<>();
        LedgerClient fake = e -> posted.add(e);                      // a fake, no Mockito needed

        System.out.println(new PaymentServiceCtor(fake).pay("1") + " " + posted);

        PaymentServiceField f = new PaymentServiceField();
        try { f.pay("2"); } catch (NullPointerException e) { System.out.println("NPE: nothing injected"); }

        Field field = PaymentServiceField.class.getDeclaredField("ledger");   // ReflectionTestUtils.setField
        field.setAccessible(true);
        field.set(f, fake);
        System.out.println(f.pay("2") + " " + posted);
    }
}
```

The recommended Spring form, with Lombok and with an optional collaborator:

```java
// snippet
@Service
@RequiredArgsConstructor                       // generates the constructor from final fields
public class PaymentService {
    private final LedgerClient ledger;
    private final ObjectProvider<FraudCheck> fraudCheck;   // optional: may be absent in some profiles

    public void pay(String id) {
        fraudCheck.ifAvailable(f -> f.screen(id));
        ledger.post("PAY " + id);
    }
}
```

## What changed in Spring 6 → 7

Framework 7's JSpecify adoption makes `@Nullable` on a constructor parameter the idiomatic way to say "optional" — Spring treats a `@Nullable` parameter as not required, the same as `Optional<T>`, and NullAway can check that you handle the `null`. The recommendation itself has been constant since Spring 4.3 and is stated in the reference documentation: constructor injection for mandatory dependencies, setter injection for optional ones.

## Pitfalls

> [!warning] Common mistakes
> - **Using an injected field in the constructor.** It is `null` there; injection happens after construction.
> - **`@Autowired` on two constructors without `required = false`.** Startup failure.
> - **Fifteen constructor parameters.** The constructor did not create the problem, it revealed it — the class does too much. Split by responsibility.
> - **`@Value` on a `final` field.** Cannot be set by reflection after construction; move it to a constructor parameter (`@Value("${x}") String x`).
> - **`@Inject` from `javax.inject` on Boot 3+.** Ignored; dependencies silently `null`. Only `jakarta.inject` is scanned.
> - **Mixing `@Resource` and type-based thinking.** It matches the *field name* to a bean name first; rename the field and you may inject a different bean.
> - **`@InjectMocks` papering over field injection in tests.** It works, but it reproduces the hidden-dependency problem inside the test; a constructor makes the test tell you what the class needs.

## How it shows up at work

Your workers and several services use `@Inject private X x;` on fields, which is why `ReflectionTestUtils.setField` shows up in tests for `@Value` fields and why `@InjectMocks` is common. The cycles you hit when Boot 2.6+ refused circular references were between field-injected services — they had always been cycles, just tolerated. Converting the involved classes to constructor injection made the cycle a compile-time-shaped problem (the constructor signature showed it) and the fix was extracting the shared piece into a third bean. New code in the ledger and inventory services uses `@RequiredArgsConstructor`; the backlog item is converting the older field-injected classes as they are touched.

## Interview questions

1. **Which injection style does Spring recommend and why?** Constructor: mandatory dependencies explicit, `final`, testable without the container, cycles fail fast.
2. **When is `@Autowired` unnecessary on a constructor?** When the class has exactly one constructor (Framework 4.3+).
3. **When is setter injection appropriate?** Optional dependencies that may be reconfigured, or legacy classes; prefer `ObjectProvider` for optional ones.
4. **What is wrong with field injection?** Hidden dependencies, no `final`, needs reflection, untestable without Spring, historically hid circular dependencies.
5. **`@Autowired` vs `@Inject` vs `@Resource`?** First two by type (then qualifier); `@Resource` by name first. Only `jakarta.*` forms work on Boot 3+.
6. **How do you inject an optional bean into a constructor?** `ObjectProvider<T>`, `Optional<T>` or a `@Nullable` parameter.
7. **Does constructor injection prevent circular dependencies?** It does not prevent them; it refuses them at startup with `BeanCurrentlyInCreationException`.
8. **How does Lombok help?** `@RequiredArgsConstructor` generates the constructor from `final` fields; no Spring annotation in the class body.

## Related

### Prerequisites
- [[IoC Container & Dependency Injection]]
- [[Immutability in Java]] — why `final` fields matter

### Builds on this
- [[Circular Dependencies]] — the failure mode each style produces
- [[Testing Spring Applications]] — `new` vs `@InjectMocks` vs `ReflectionTestUtils`
- [[Null Safety with JSpecify]] — `@Nullable` parameters as optional dependencies
- [[Spring Boot 2 to 3 Migration]] — the `javax.inject` trap

### Questions it answers
- [[Spring Interview Questions]]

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
- [ ] How many classes in the customer service still use field injection, and which of them have more than five dependencies?
- [ ] Is there any `@Resource` usage whose field name silently selects a bean?
