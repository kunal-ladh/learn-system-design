---
title: "Exception Handling & ProblemDetail"
type: concept
category: Spring MVC
tags: [concept, spring-mvc]
aliases: [ProblemDetail, RFC 9457, RFC 7807, "@ControllerAdvice", "@ExceptionHandler", ResponseEntityExceptionHandler, HandlerExceptionResolver]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[Spring MVC Request Lifecycle]]", "[[Bean Validation]]", "[[Spring Security Architecture]]", "[[Argument Resolvers & Message Converters]]", "[[Exceptions & Error Handling]]", "[[HTTP Clients — RestClient, WebClient, RestTemplate]]", "[[Spring Boot 4.0 — What Changed]]"]
summary: "Exceptions thrown inside the DispatcherServlet go through a HandlerExceptionResolver chain — @ExceptionHandler methods in the controller, then @ControllerAdvice beans in @Order, matched by the closest exception type — and ProblemDetail (RFC 9457, application/problem+json) is the standard body; ResponseEntityExceptionHandler or spring.mvc.problemdetails.enabled maps all of Spring MVC's own exceptions to it, while anything thrown in a filter never reaches any of this."
created: 2026-11-04
updated: 2026-11-04
---

# Exception Handling & ProblemDetail

> [!abstract] In one sentence
> `ExceptionHandlerExceptionResolver` finds the `@ExceptionHandler` whose declared exception type is *closest* to the thrown one (controller-local first, then advices in order), invokes it like a controller method, and writes its return through the message converters — with `ProblemDetail` as the body type Spring now speaks natively, so a consistent error contract is one base class plus one property.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Advice A has `@ExceptionHandler(Exception.class)` and `@Order(1)`; advice B has `@ExceptionHandler(IllegalArgumentException.class)` and no order. An `IllegalArgumentException` is thrown. Which handler runs? Then the JWT filter rejects a token — which of them sees that?

## Definition

- **`HandlerExceptionResolver`** — `resolveException(request, response, handler, ex)` returning a `ModelAndView` (empty one = "handled, response written"). Three are registered by default, in order: `ExceptionHandlerExceptionResolver`, `ResponseStatusExceptionResolver`, `DefaultHandlerExceptionResolver`.
- **`@ExceptionHandler`** — a method on a controller or a `@ControllerAdvice`/`@RestControllerAdvice` bean; its parameters are resolved like a controller's (the exception, `WebRequest`, `HttpServletRequest`, `Locale`…), its return value handled the same way (`ResponseEntity`, `ProblemDetail`, `ErrorResponse`, a body with `@ResponseBody`).
- **`ProblemDetail`** (Framework 6.0) — the RFC 9457 (formerly 7807) "problem details" body: `type` (URI, default `about:blank`), `title`, `status`, `detail`, `instance` (request path), plus arbitrary extension `properties`. Written as `application/problem+json`. `ErrorResponse` is the interface for "an exception that carries a ProblemDetail"; `ErrorResponseException` the concrete base; all Spring MVC exceptions (`MethodArgumentNotValidException`, `HttpRequestMethodNotSupportedException`, `NoResourceFoundException`…) implement it.
- **`ResponseEntityExceptionHandler`** — an abstract `@ControllerAdvice` base with one `@ExceptionHandler` covering every Spring MVC exception and converting it to `ResponseEntity<Object>` with a `ProblemDetail` body; override `handleMethodArgumentNotValid` and friends to customise.

## Problem solved

Each controller catching and mapping its own exceptions produces a different error shape per endpoint, leaks stack traces (`server.error.include-stacktrace`), and makes clients parse free text. Boot's fallback (`BasicErrorController` at `/error`) is a whitelabel JSON `{timestamp, status, error, path}` with no detail. RFC 9457 gives clients a machine-readable `type` to switch on and humans a `detail`; Spring's resolver chain gives you one place to produce it.

## How it works

```mermaid
flowchart TD
    ex["exception leaves handler,<br/>resolver or converter"] --> r1["ExceptionHandlerExceptionResolver"]
    r1 --> local{"@ExceptionHandler<br/>in the controller?"}
    local -->|"closest type match"| h["invoke handler method<br/>write via converters"]
    local -->|"none"| adv{"@ControllerAdvice beans<br/>in @Order, first with a match"}
    adv -->|"match"| h
    adv -->|"none"| r2["ResponseStatusExceptionResolver<br/>@ResponseStatus / ResponseStatusException"]
    r2 -->|"none"| r3["DefaultHandlerExceptionResolver<br/>MVC exceptions -> 400/404/405/415"]
    r3 -->|"none"| cont["propagates to container<br/>Boot /error BasicErrorController"]
    h --> done["response"]
    r2 -->|"sendError"| done
    r3 -->|"sendError"| done
    cont --> done
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Exception Handling & ProblemDetail — How it works.excalidraw]]
> [[Exception Handling & ProblemDetail — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Matching.** Each advice's handlers are indexed by exception type in an `ExceptionHandlerMethodResolver`. For a thrown exception, candidates are the handlers whose declared type `isAssignableFrom` the exception class, sorted by `ExceptionDepthComparator` — the number of superclass hops from the thrown type to the declared type; depth 0 (exact) wins. If nothing matches the exception itself, the resolver retries with the **cause** chain (since Framework 5.3), so a `RuntimeException` wrapping your `LedgerException` still reaches the `LedgerException` handler. Controller-local handlers are tried before any advice; advices are consulted in bean order (`@Order`/`Ordered`, default lowest precedence), and the **first advice with any matching handler wins** — the depth comparison is within one advice, not across advices. That answers the predict question: advice A (`@Order(1)`, catch-all) runs, B never does.

**Scoping an advice.** `@ControllerAdvice(basePackages = …, assignableTypes = …, annotations = …)` restricts which controllers it applies to; without attributes it is global.

**ProblemDetail path.** Return `ProblemDetail` (or throw an `ErrorResponseException`) and `HttpEntityMethodProcessor`/`RequestResponseBodyMethodProcessor` set the status from `problem.getStatus()` and the content type to `application/problem+json` (unless the client only accepts `application/json`, which is also written). `instance` is filled with the request path if you leave it null. Messages can be externalised: `ErrorResponse` resolves `problemDetail.<fully-qualified exception class>` and `problemDetail.title.<class>` from your `MessageSource`.

**Boot's switch.** `spring.mvc.problemdetails.enabled=true` registers `ProblemDetailsExceptionHandler` — a `ResponseEntityExceptionHandler` subclass with `@ControllerAdvice` — so every Spring MVC exception already becomes RFC 9457 without code. It is conditional on there being no other `ResponseEntityExceptionHandler` bean, so your own subclass replaces it cleanly.

**Outside the dispatcher.** Exceptions in servlet filters (Security, your MDC filter) never meet a resolver: Security's `ExceptionTranslationFilter` turns `AuthenticationException` into the `AuthenticationEntryPoint` (401) and `AccessDeniedException` into the `AccessDeniedHandler` (403); other filter exceptions reach the container and Boot's `/error`. To get a ProblemDetail there, write the body in a custom entry point or forward to `/error` and customise `ErrorAttributes`.

## Code

The selection rule — closest declared type wins, within one advice — is plain Java. The comparator is a direct port of `ExceptionDepthComparator`.

```java
import java.util.*;

class LedgerException extends RuntimeException { LedgerException(String m) { super(m); } }
class InsufficientFunds extends LedgerException { InsufficientFunds() { super("insufficient funds"); } }

record Problem(int status, String title, String detail) { }
record Handler(Class<? extends Throwable> declared, java.util.function.Function<Throwable, Problem> body) { }

/** One @ControllerAdvice: handlers indexed by declared type, chosen by inheritance distance. */
class Advice {
    private final List<Handler> handlers = new ArrayList<>();
    Advice on(Class<? extends Throwable> type, java.util.function.Function<Throwable, Problem> body) {
        handlers.add(new Handler(type, body)); return this;
    }
    static int depth(Class<?> declared, Class<?> thrown) {          // ExceptionDepthComparator.getDepth
        int d = 0;
        for (Class<?> c = thrown; c != null; c = c.getSuperclass(), d++) if (c == declared) return d;
        return Integer.MAX_VALUE;                                   // not assignable
    }
    Optional<Problem> resolve(Throwable ex) {
        for (Throwable t = ex; t != null; t = t.getCause()) {       // retry with the cause chain
            Throwable thrown = t;
            Optional<Handler> best = handlers.stream()
                .filter(h -> h.declared().isAssignableFrom(thrown.getClass()))
                .min(Comparator.comparingInt(h -> depth(h.declared(), thrown.getClass())));
            if (best.isPresent()) return best.map(h -> h.body().apply(thrown));
        }
        return Optional.empty();
    }
}

class Demo {
    public static void main(String[] args) {
        Advice advice = new Advice()
            .on(Exception.class,          e -> new Problem(500, "Internal error", "unexpected"))
            .on(LedgerException.class,    e -> new Problem(409, "Ledger conflict", e.getMessage()))
            .on(InsufficientFunds.class,  e -> new Problem(422, "Insufficient funds", e.getMessage()));
        System.out.println(advice.resolve(new InsufficientFunds()));                       // 422: depth 0
        System.out.println(advice.resolve(new LedgerException("locked")));                 // 409: depth 0
        System.out.println(advice.resolve(new IllegalStateException("x")));                // 500: Exception, depth 2
        System.out.println(advice.resolve(new RuntimeException(new InsufficientFunds()))); // 422 via cause
    }
}
```

The production shape: one advice, one base class, ProblemDetail everywhere.

```java
// snippet
@RestControllerAdvice
@Order(Ordered.HIGHEST_PRECEDENCE)                       // beat any library advice
class ApiExceptionHandler extends ResponseEntityExceptionHandler {

    @ExceptionHandler(InsufficientFunds.class)
    ProblemDetail insufficientFunds(InsufficientFunds ex, HttpServletRequest req) {
        ProblemDetail pd = ProblemDetail.forStatusAndDetail(HttpStatus.UNPROCESSABLE_ENTITY, ex.getMessage());
        pd.setType(URI.create("https://api.niyo.example/problems/insufficient-funds"));
        pd.setTitle("Insufficient funds");
        pd.setProperty("accountId", ex.accountId());         // extension member
        pd.setProperty("traceId", MDC.get("trace_id"));
        return pd;                                           // status + application/problem+json set for you
    }

    @Override                                                // customise a built-in mapping
    protected ResponseEntity<Object> handleMethodArgumentNotValid(MethodArgumentNotValidException ex,
            HttpHeaders headers, HttpStatusCode status, WebRequest request) {
        ProblemDetail pd = ex.getBody();                     // already an ErrorResponse
        pd.setProperty("errors", ex.getFieldErrors().stream()
            .map(f -> Map.of("field", f.getField(), "message", String.valueOf(f.getDefaultMessage()))).toList());
        return ResponseEntity.status(status).headers(headers).body(pd);
    }

    @ExceptionHandler(Exception.class)                       // last resort: never leak the message
    ProblemDetail fallback(Exception ex) {
        log.error("unhandled", ex);
        return ProblemDetail.forStatusAndDetail(HttpStatus.INTERNAL_SERVER_ERROR, "Unexpected error");
    }
}
```

## Configuration

```yaml
spring:
  mvc:
    problemdetails:
      enabled: true            # RFC 9457 bodies for all Spring MVC exceptions (no code needed)
  web:
    resources:
      add-mappings: false      # unknown paths -> NoResourceFoundException -> 404 problem, not static lookup
server:
  error:
    include-message: never     # the /error fallback: never leak exception messages
    include-stacktrace: never
    include-binding-errors: never
    whitelabel:
      enabled: false
```

## What changed in Spring 6 → 7

- **Framework 6.0:** `ProblemDetail`, `ErrorResponse`, `ErrorResponseException`; all MVC exceptions become `ErrorResponse`s; `ResponseEntityExceptionHandler` rewritten around them; Boot 3.0 adds `spring.mvc.problemdetails.enabled` (default `false`).
- **Framework 6.1:** `HandlerMethodValidationException` (built-in method validation) handled by `ResponseEntityExceptionHandler`; `NoResourceFoundException` for unmatched paths instead of the static-resource 404 ([[Bean Validation]]).
- **Framework 6.2:** `@ExceptionHandler(produces = …)` lets one exception map to different bodies per requested media type (HTML page for browsers, problem JSON for APIs).
- **Framework 7.0 / Boot 4.0:** `ProblemDetail` serialised by the Jackson 3 converter (`ProblemDetailJacksonMixin` ported); RFC 9457 referenced in docs instead of 7807; `ApiVersion` exceptions (`InvalidApiVersionException`, `MissingApiVersionException`) are `ErrorResponse`s mapped to 400 ([[HTTP Interface Clients & API Versioning]]). Nothing changed in resolver order.

## Pitfalls

> [!warning] Common mistakes
> - **Two advices, one catch-all.** The first advice in order with *any* match wins; a catch-all `Exception` handler in a high-priority advice swallows everything. Keep one advice, or order the specific one first.
> - **Expecting advice to handle filter exceptions.** JWT failures, CORS rejections and your own filters are outside the dispatcher; customise `AuthenticationEntryPoint`/`AccessDeniedHandler` or `ErrorAttributes`.
> - **Returning `ResponseEntity<ProblemDetail>` with a status that disagrees with `problem.status`.** The entity's status wins; clients then see a 200 with a "500" body.
> - **Leaking `ex.getMessage()` into `detail`.** Hibernate and JDBC messages contain table names and values (PANs in a constraint violation). Map to fixed text; log the original.
> - **`@ResponseStatus` on an exception class *and* an `@ExceptionHandler`.** The handler wins (resolver order); the annotation becomes dead code that misleads readers.
> - **Handler method signature errors are silent.** An `@ExceptionHandler` with an unresolvable parameter fails only when first invoked — test every handler once.
> - **`spring.mvc.problemdetails.enabled` + your own `ResponseEntityExceptionHandler`.** Fine — yours replaces Boot's; but two subclasses create ambiguity. One per application.

## How it shows up at work

The customer service already returns a custom error envelope; the migration-safe way to RFC 9457 is a `ResponseEntityExceptionHandler` subclass that emits `ProblemDetail` with your old fields as extension properties (`code`, `traceId`), so existing clients keep parsing while new ones read `type`. In the ledger, `InsufficientFunds`, `AccountFrozen` and `DuplicatePosting` are domain exceptions that map to 422/423/409 with a `type` URI per problem — the interviewer wants to hear that the `type` is stable while `detail` is free text. The dual-auth JWT 401s are produced by `BearerTokenAuthenticationEntryPoint` with a `WWW-Authenticate` header, outside your advice; if you want them in ProblemDetail form, write a custom entry point that builds a `ProblemDetail` and writes it with the `ObjectMapper` ([[JWT Resource Server & Method Security]]). PAN masking must apply to error bodies too: a `DataIntegrityViolationException` detail can contain the offending PAN — one reason the fallback handler must never copy the message.

## Interview questions

1. **Order of exception resolution in Spring MVC?** Controller `@ExceptionHandler` → `@ControllerAdvice` beans in `@Order` → `@ResponseStatus`/`ResponseStatusException` → `DefaultHandlerExceptionResolver` → container `/error`.
2. **How is the handler chosen when several match?** Closest exception type by inheritance depth within one advice; the cause chain is tried if nothing matches the exception itself.
3. **What is `ProblemDetail`?** Spring's RFC 9457 model: `type`, `title`, `status`, `detail`, `instance`, extension properties; written as `application/problem+json`.
4. **What does `ResponseEntityExceptionHandler` give you?** Pre-built handling of all Spring MVC exceptions (binding, validation, 404, 405, 415…) into ProblemDetail, with overridable hooks.
5. **What does `spring.mvc.problemdetails.enabled` do?** Registers that handler as an advice automatically.
6. **Can `@ControllerAdvice` handle an exception thrown by Spring Security?** No — filters run before the `DispatcherServlet`; use `AuthenticationEntryPoint`/`AccessDeniedHandler`.
7. **How do you prevent information leakage?** Fixed `detail` text per problem type, `server.error.include-*=never`, log the exception with a trace id and return the id.
8. **`@ResponseStatus` vs `ResponseStatusException`?** Annotation on an exception class (static mapping, no body control) vs throwing with status and reason at the call site; both handled by `ResponseStatusExceptionResolver`.

## Related

### Prerequisites
- [[Spring MVC Request Lifecycle]] · [[Exceptions & Error Handling]]

### Builds on this
- [[Bean Validation]] — `MethodArgumentNotValidException` and `HandlerMethodValidationException` bodies
- [[Spring Security Architecture]] · [[JWT Resource Server & Method Security]] — the 401/403 path outside the dispatcher
- [[HTTP Clients — RestClient, WebClient, RestTemplate]] — consuming ProblemDetail from partners
- [[Argument Resolvers & Message Converters]]

### Questions it answers
- [[Spring Interview Questions]] · [[Spring Boot 4.0 — What Changed]]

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
- [ ] Which error fields do our mobile clients actually parse, and can they be carried as ProblemDetail extension properties?
- [ ] Does any handler today copy `ex.getMessage()` from a persistence exception into the response?

Sources: https://www.rfc-editor.org/rfc/rfc9457 · https://docs.spring.io/spring-framework/reference/web/webmvc/mvc-ann-rest-exceptions.html
