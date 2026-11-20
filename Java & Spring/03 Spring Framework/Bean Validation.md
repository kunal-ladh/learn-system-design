---
title: "Bean Validation"
type: concept
category: Spring MVC
tags: [concept, spring-mvc]
aliases: [Jakarta Validation, Hibernate Validator, "@Valid vs @Validated", Validation groups, ConstraintValidator, Method validation]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[Exception Handling & ProblemDetail]]", "[[Argument Resolvers & Message Converters]]", "[[Spring AOP & Proxies]]", "[[Null Safety with JSpecify]]", "[[Records]]", "[[Spring MVC Request Lifecycle]]", "[[Testing Spring Applications]]"]
summary: "Jakarta Bean Validation declares constraints on fields, parameters and return values; Spring runs them in two different engines — the DataBinder/argument-resolver path for @Valid on @RequestBody (MethodArgumentNotValidException, 400) and AOP method validation for @Validated classes (ConstraintViolationException, 500 unless mapped) — and since Framework 6.1 the MVC adapter validates parameters itself (HandlerMethodValidationException), so which exception you get depends on where the constraint sits."
created: 2026-11-04
updated: 2026-11-04
---

# Bean Validation

> [!abstract] In one sentence
> Constraints are annotations (`@NotBlank`, `@Size`, your own `@Constraint(validatedBy=…)`), a `jakarta.validation.Validator` evaluates them into `ConstraintViolation`s, and Spring triggers the validator from three places — the argument resolver for `@Valid` bodies, the MVC adapter for annotated parameters, and an AOP interceptor for `@Validated` beans — each raising a different exception with a different default status.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Controller method `get(@PathVariable @Size(min = 10, max = 10) String pan)`. With no class-level annotation, does the constraint run at all on Boot 3.2? What exception, what status? Now add `@Validated` on the controller class — what changes?

## Definition

- **Jakarta Bean Validation** (3.0 in EE 10 / Boot 3; 3.1 in EE 11 / Boot 4) is the spec; **Hibernate Validator** (8.x in Boot 3, 9.x in Boot 4) is the implementation `spring-boot-starter-validation` brings. Built-in constraints: `@NotNull`, `@NotBlank`, `@NotEmpty`, `@Size`, `@Min/@Max`, `@Positive`, `@Email`, `@Pattern`, `@Past/@Future`, `@Digits`, `@DecimalMin`; Hibernate adds `@Length`, `@Range`, `@URL`, `@UniqueElements`.
- **`@Valid`** (`jakarta.validation`) — cascade: validate this object (and nested `@Valid` members, `List<@Valid Item>`). No groups.
- **`@Validated`** (`org.springframework.validation.annotation`) — on a parameter: validate with these *groups*; on a class: enable AOP method validation for that bean (`MethodValidationPostProcessor` → `MethodValidationInterceptor`).
- **Groups** — marker interfaces selecting which constraints apply (`@NotNull(groups = OnCreate.class)`); `@GroupSequence` orders them and stops at the first failing group. Default group is `jakarta.validation.groups.Default`.
- **Custom constraint** — an annotation meta-annotated with `@Constraint(validatedBy = PanValidator.class)` and a `ConstraintValidator<Pan, String>` with `isValid(value, context)`; cross-field rules go on the class with `ConstraintValidator<ValidTransfer, TransferRequest>`.

## Problem solved

Input checks scattered through controllers and services, each throwing its own exception with its own message, and no way to say "the same DTO is valid for create but must have an id for update". Declarative constraints put the rule next to the field, the engine collects *all* violations (not just the first), messages are externalised (`ValidationMessages.properties`, interpolated with `{min}`), and groups express lifecycle-specific rules on one type.

## How it works

```mermaid
flowchart TD
    c["constraint on ..."] --> b{"@RequestBody @Valid<br/>(or @ModelAttribute)"}
    c --> p{"@RequestParam / @PathVariable<br/>with @Size, @Min ..."}
    c --> s{"@Validated service bean<br/>method params / return"}
    b --> br["argument resolver runs<br/>DataBinder.validate"]
    br --> e1["MethodArgumentNotValidException<br/>-> 400 ProblemDetail"]
    p --> cls{"controller class<br/>@Validated?"}
    cls -->|"no (6.1+)"| mv["adapter: HandlerMethodValidator"]
    mv --> e2["HandlerMethodValidationException<br/>-> 400"]
    cls -->|"yes"| aop["MethodValidationInterceptor<br/>(AOP proxy)"]
    s --> aop
    aop --> e3["ConstraintViolationException<br/>-> 500 unless mapped"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Bean Validation — How it works.excalidraw]]
> [[Bean Validation — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Path 1 — body objects.** `RequestResponseBodyMethodProcessor` (and `ModelAttributeMethodProcessor`) check for `@Valid`/`@Validated` on the parameter, create a `WebDataBinder`, call `binder.validate(groups)`; the binder delegates to `LocalValidatorFactoryBean` (Spring's adapter over Hibernate Validator). Errors land in a `BindingResult`; if the next parameter is a `BindingResult`/`Errors` you handle them yourself, otherwise `MethodArgumentNotValidException` is thrown — an `ErrorResponse` with a 400 `ProblemDetail`, carrying `getFieldErrors()` ([[Exception Handling & ProblemDetail]]).

**Path 2 — scalar parameters (Framework 6.1+).** If a `Validator` bean exists and any handler-method parameter or return has a constraint annotation (and the controller is *not* `@Validated`), `RequestMappingHandlerAdapter` applies `HandlerMethodValidator` after argument resolution: it validates the parameter values as a group through `Validator.forExecutables()` and throws `HandlerMethodValidationException` — also a 400 `ErrorResponse`, with `getParameterValidationResults()`. Before 6.1 those constraints were silently ignored without `@Validated`.

**Path 3 — AOP method validation.** `@Validated` on a class makes `MethodValidationPostProcessor` wrap the bean in a proxy ([[Spring AOP & Proxies]]); `MethodValidationInterceptor` validates parameters before and the return value after, throwing `ConstraintViolationException` (a plain `jakarta.validation` exception, *not* an `ErrorResponse`): in a controller it yields 500 unless you map it; in a service it propagates as any runtime exception. All the proxy rules apply: self-invocation skips it, private methods are not validated, and constraints must be on the interface or the class consistently (Hibernate Validator rejects parameter constraints redefined in an override).

**Cascade and containers.** `@Valid` on a field or type argument (`List<@Valid LineItem>`, `Map<String, @Valid Address>`) descends; without it nested objects are never checked. Records: constraints go on the components (they become fields and accessors); `@Valid` cascades through them like any class.

## The proxy trap

`@Validated` validation is AOP. A `@Validated` service calling its own annotated method internally, a `private` method, or a `final` class with CGLIB all run unvalidated. If you need validation inside a method, inject the `Validator` and call `validator.validate(obj)` explicitly ([[@Transactional Internals]] has the same trap with the same fix).

## Code

A validator engine in fifty lines: constraint annotations are discovered via a meta-annotation, each resolved to a `ConstraintValidator`, and all violations are collected — the shape of `jakarta.validation` without the jar.

```java
import java.lang.annotation.*;
import java.lang.reflect.*;
import java.util.*;

@Retention(RetentionPolicy.RUNTIME) @Target(ElementType.ANNOTATION_TYPE)
@interface Constraint { Class<? extends ConstraintValidator<?, ?>> validatedBy(); }

interface ConstraintValidator<A extends Annotation, T> {
    default void initialize(A a) { }
    boolean isValid(T value);
}

@Retention(RetentionPolicy.RUNTIME) @Target({ElementType.FIELD, ElementType.RECORD_COMPONENT})
@Constraint(validatedBy = NotBlankValidator.class) @interface NotBlank { String message() default "must not be blank"; }
class NotBlankValidator implements ConstraintValidator<NotBlank, String> {
    public boolean isValid(String v) { return v != null && !v.isBlank(); }
}

/** Custom constraint: Indian PAN is 5 letters, 4 digits, 1 letter. Null is valid (pair with @NotBlank). */
@Retention(RetentionPolicy.RUNTIME) @Target({ElementType.FIELD, ElementType.RECORD_COMPONENT})
@Constraint(validatedBy = PanValidator.class) @interface Pan { String message() default "invalid PAN"; }
class PanValidator implements ConstraintValidator<Pan, String> {
    public boolean isValid(String v) { return v == null || v.matches("[A-Z]{5}[0-9]{4}[A-Z]"); }
}

record Violation(String field, String message) { }

class Validator {
    @SuppressWarnings("unchecked")
    List<Violation> validate(Object bean) throws ReflectiveOperationException {
        List<Violation> out = new ArrayList<>();
        for (Field f : bean.getClass().getDeclaredFields()) {
            f.setAccessible(true);
            Object value = f.get(bean);
            for (Annotation a : f.getAnnotations()) {
                Constraint c = a.annotationType().getAnnotation(Constraint.class);
                if (c == null) continue;                                             // not a constraint
                ConstraintValidator<Annotation, Object> v =
                    (ConstraintValidator<Annotation, Object>) c.validatedBy().getDeclaredConstructor().newInstance();
                v.initialize(a);
                if (!v.isValid(value)) {
                    String msg = (String) a.annotationType().getMethod("message").invoke(a);
                    out.add(new Violation(f.getName(), msg));                       // collect all, do not stop
                }
            }
        }
        return out;
    }
}

record CreateCustomer(@NotBlank String name, @NotBlank @Pan String pan) { }

class Demo {
    public static void main(String[] args) throws Exception {
        Validator validator = new Validator();
        System.out.println(validator.validate(new CreateCustomer("Asha", "ABCDE1234F")));   // []
        System.out.println(validator.validate(new CreateCustomer(" ", "abc")));             // name blank, pan invalid
    }
}
```

The three Spring usages side by side:

```java
// snippet
interface OnCreate { }  interface OnUpdate { }

record CustomerRequest(
    @Null(groups = OnCreate.class) @NotNull(groups = OnUpdate.class) String id,
    @NotBlank String name,
    @NotBlank @Pan String pan,
    @Valid @NotNull Address address) { }

@RestController
@RequestMapping("/customers")
class CustomerController {
    @PostMapping                                              // path 1: MethodArgumentNotValidException -> 400
    Customer create(@RequestBody @Validated(OnCreate.class) CustomerRequest req) { return service.create(req); }

    @GetMapping("/{pan}")                                     // path 2 (6.1+): HandlerMethodValidationException -> 400
    Customer byPan(@PathVariable @Pan @Size(min = 10, max = 10) String pan) { return service.byPan(pan); }
}

@Service
@Validated                                                    // path 3: ConstraintViolationException from the proxy
class LedgerService {
    public Entry post(@NotNull @Valid PostingRequest req, @Positive long amountPaise) { ... }
}

@Component
class PanValidator implements ConstraintValidator<Pan, String> {   // constraint validators are Spring beans:
    private final PanRegistry registry;                            // injection works (SpringConstraintValidatorFactory)
    PanValidator(PanRegistry registry) { this.registry = registry; }
    @Override public boolean isValid(String v, ConstraintValidatorContext ctx) { return v == null || registry.isFormatValid(v); }
}
```

## Configuration

```yaml
spring:
  mvc:
    problemdetails:
      enabled: true                 # validation failures as RFC 9457 bodies
  web:
    locale: en_IN                   # message interpolation locale
  messages:
    basename: ValidationMessages    # {customer.pan.invalid} keys resolved from this bundle
# Hibernate Validator fail-fast (first violation only) is set programmatically:
#   Validation.byProvider(HibernateValidator.class).configure().failFast(true)
```

## What changed in Spring 6 → 7

- **Framework 6.0 / Boot 3.0:** `javax.validation` → `jakarta.validation` (the biggest mechanical change of the Boot 2→3 migration); Hibernate Validator 8.
- **Framework 6.1:** built-in method validation in Spring MVC/WebFlux (`HandlerMethodValidator`, `HandlerMethodValidationException`); `@Validated` on controllers is no longer needed for parameter constraints; when the adapter validates, a `@Valid @RequestBody` failure is still raised as `MethodArgumentNotValidException` for a single body parameter, but mixed failures across several parameters come as one `HandlerMethodValidationException`. `ResponseEntityExceptionHandler` handles both.
- **Framework 7.0 / Boot 4.0:** Jakarta Validation 3.1 and Hibernate Validator 9; `MethodValidationPostProcessor` adapts to JSpecify — a `@NonNull` parameter is still not a runtime constraint ([[Null Safety with JSpecify]]); Kotlin and record support unchanged. `spring-boot-starter-validation` remains a separate starter (web starter does not include it).

## Pitfalls

> [!warning] Common mistakes
> - **Missing starter.** Without `spring-boot-starter-validation` the annotations compile and do nothing — the most common "validation does not work".
> - **`@Validated` on the controller plus parameter constraints.** You now get `ConstraintViolationException` (500) instead of the 400 the adapter would have produced. Drop class-level `@Validated` on controllers unless you need groups on scalars.
> - **No `@Valid` on nested objects or list elements.** `List<LineItem>` without `List<@Valid LineItem>` validates the list's `@Size`, not the items.
> - **`BindingResult` parameter swallowing errors.** Declaring it after `@Valid` means no exception; forgetting to check `hasErrors()` lets invalid data through.
> - **Constraints on the wrong target for records/Lombok.** `@NotBlank` on a Lombok-generated getter vs field matters for `@Valid` property access; records are safe (component annotations propagate to field and accessor).
> - **Validation inside `@Transactional`.** A `ConstraintViolationException` from a `@Validated` service inside a transaction rolls it back (unchecked) — intended, but it means the DB round trips were wasted; validate at the edge.
> - **`@NotNull` on a primitive.** Always passes; use `@Min`/`@Positive`. And `@NotEmpty` on `String` does not reject whitespace — that is `@NotBlank`.

## How it shows up at work

The customer service's PAN rule is a custom `@Pan` constraint with a bean-injected validator (so the format table can live in config), applied on the create DTO under the `OnCreate` group and on the `@PathVariable` of the lookup endpoint through the 6.1 adapter path — both produce 400 ProblemDetails with the same `errors` extension. In the ledger, `PostingRequest` carries cross-field rules (debit account ≠ credit account, amount in paise `@Positive`), which is a class-level constraint, and the service is `@Validated` so internal callers (Kafka consumers, not just HTTP) are checked too — that is where you have been bitten by self-invocation. The inventory manager's partner-sync job calls `validator.validate` explicitly per record and collects violations into a report instead of throwing, which is the right pattern for batch input. In interviews, the "`@Valid` vs `@Validated`" question is really "do you know there are two engines and three exceptions".

## Interview questions

1. **`@Valid` vs `@Validated`?** `@Valid` is the Jakarta cascade marker (no groups); `@Validated` is Spring's — supports groups on parameters and enables AOP method validation on a class.
2. **Which exception for an invalid `@RequestBody`?** `MethodArgumentNotValidException` (400, `ErrorResponse`), raised by the argument resolver via `DataBinder`.
3. **And for `@RequestParam @Min(1) int page`?** Since 6.1, `HandlerMethodValidationException` (400) from the adapter; with `@Validated` on the class, `ConstraintViolationException` (500 unless mapped).
4. **How do you write a custom constraint?** Annotation with `@Constraint(validatedBy=…)`, `message`, `groups`, `payload`; a `ConstraintValidator<A, T>`; validators can be Spring beans.
5. **How do groups work?** Constraints declare `groups`; `@Validated(OnCreate.class)` selects; unlisted constraints belong to `Default`, which is *not* run when you name another group unless included.
6. **Why does `@Validated` not fire for an internal call?** It is an AOP proxy; self-invocation bypasses it.
7. **How do you validate a collection of DTOs?** `List<@Valid Dto>` for cascade, or `@Validated` on the controller for `@Valid List<Dto>` parameters; element violations carry an index in the property path.
8. **Where do messages come from?** `ValidationMessages.properties` with `{key}` interpolation; Boot wires its `MessageSource` as the interpolator so `messages.properties` works too.

## Related

### Prerequisites
- [[Argument Resolvers & Message Converters]] · [[Spring AOP & Proxies]] · [[Records]]

### Builds on this
- [[Exception Handling & ProblemDetail]] — the three exceptions mapped to bodies
- [[Null Safety with JSpecify]] — static nullness vs runtime `@NotNull`
- [[Testing Spring Applications]] — `@WebMvcTest` is the right slice for validation tests
- [[Spring MVC Request Lifecycle]]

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
- [ ] Which controllers still carry class-level `@Validated`, and do their scalar-parameter failures return 500 today?
- [ ] Is the PAN format rule duplicated between the constraint validator and the masking helper?
