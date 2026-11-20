---
title: "Spring MVC Request Lifecycle"
type: concept
category: Spring MVC
tags: [concept, spring-mvc]
aliases: [DispatcherServlet, Front controller, HandlerMapping, HandlerAdapter, HandlerInterceptor, Request lifecycle]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[Argument Resolvers & Message Converters]]", "[[Exception Handling & ProblemDetail]]", "[[Spring Security Architecture]]", "[[Embedded Servers & Thread Pools]]", "[[Virtual Threads in Spring Boot]]", "[[Bean Validation]]", "[[Testing Spring Applications]]"]
summary: "One servlet — DispatcherServlet — receives every request after the servlet filters, asks the HandlerMappings which handler matches, lets interceptors run, hands the handler to a HandlerAdapter that resolves arguments and writes the return value through message converters, and routes any exception through the HandlerExceptionResolver chain; knowing the order is how you know where a filter, interceptor, advice or converter belongs."
created: 2026-11-04
updated: 2026-11-04
---

# Spring MVC Request Lifecycle

> [!abstract] In one sentence
> Tomcat thread → servlet filters (Security lives here) → `DispatcherServlet.doDispatch` → `HandlerMapping` picks the `@RequestMapping` method → interceptors `preHandle` → `RequestMappingHandlerAdapter` resolves arguments, invokes, converts the return value → interceptors `postHandle` → `HandlerExceptionResolver`s if anything threw → `afterCompletion`; the response is written inside the adapter for `@ResponseBody`, so by the time an interceptor's `postHandle` runs the body is already gone.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> You add a `HandlerInterceptor` whose `postHandle` sets a response header on every JSON response. It never appears. Why? And where would the header have to be set instead — filter, interceptor `preHandle`, or `ResponseBodyAdvice`?

## Definition

Spring MVC is a front-controller framework: `DispatcherServlet` (a `jakarta.servlet.http.HttpServlet`, registered by Boot at `/`) owns the request and delegates to strategy beans discovered from the `WebApplicationContext` — `HandlerMapping` (which handler), `HandlerAdapter` (how to call it), `HandlerExceptionResolver` (what to do when it throws), `ViewResolver`/`LocaleResolver`/`MultipartResolver`. The handler for a `@RestController` method is a `HandlerMethod` wrapped in a `HandlerExecutionChain` together with the matching `HandlerInterceptor`s.

## Problem solved

Without it, every endpoint is a servlet repeating the same parsing, content negotiation, error mapping and binding. The dispatcher centralises the pipeline and makes each stage a replaceable bean: a new `HandlerMethodArgumentResolver` for `@CurrentCustomer`, a `HttpMessageConverter` for a masked-PAN media type, a `HandlerExceptionResolver` for partner errors — without touching the controllers.

## How it works

```mermaid
flowchart TD
    tc["Tomcat connector thread"] --> f["Servlet filters<br/>FilterChainProxy (Security), CORS, encoding"]
    f --> ds["DispatcherServlet.doDispatch"]
    ds --> hm["HandlerMapping<br/>RequestMappingHandlerMapping"]
    hm --> chain["HandlerExecutionChain<br/>handler + interceptors"]
    chain --> pre["interceptors.preHandle"]
    pre --> ha["HandlerAdapter<br/>RequestMappingHandlerAdapter"]
    ha --> ar["argument resolvers<br/>@PathVariable, @RequestBody ..."]
    ar --> ctrl["controller method"]
    ctrl --> rv["return value handlers<br/>HttpMessageConverters write body"]
    rv --> post["interceptors.postHandle"]
    post --> done["afterCompletion"]
    ctrl -.->|"throws"| her["HandlerExceptionResolver chain"]
    ar -.->|"throws"| her
    her --> done
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring MVC Request Lifecycle — How it works.excalidraw]]
> [[Spring MVC Request Lifecycle — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**The sequence in `doDispatch`, with the beans involved:**

1. **Before the servlet.** Tomcat's connector accepts the socket, a worker thread (`server.tomcat.threads.max`, default 200 — or a virtual thread with `spring.threads.virtual.enabled`) runs the servlet filter chain: `CharacterEncodingFilter`, `FormContentFilter`, `RequestContextFilter`, `ServerHttpObservationFilter` (metrics/traces), and Security's `DelegatingFilterProxy` → `FilterChainProxy` ([[Spring Security Architecture]]). A filter can short-circuit (401) before Spring MVC sees anything.
2. **Multipart check.** `MultipartResolver` wraps multipart requests.
3. **`getHandler`.** Each `HandlerMapping` in order — `RequestMappingHandlerMapping` (your `@RequestMapping` methods, matched by path pattern, method, params, headers, consumes/produces, and since Framework 7 the API version), `SimpleUrlHandlerMapping` (static resources), `RouterFunctionMapping` (functional endpoints), `WelcomePageHandlerMapping`. Path matching uses `PathPatternParser` (default since Framework 6; `AntPathMatcher` is legacy and trailing-slash leniency is gone). No match → `NoHandlerFoundException`/`NoResourceFoundException` → 404 through the resolver chain.
4. **`getHandlerAdapter`.** `RequestMappingHandlerAdapter` for `HandlerMethod`s; `HttpRequestHandlerAdapter` for resource handlers; `HandlerFunctionAdapter` for `RouterFunction` endpoints. The adapter is the only thing that knows how to *call* the handler, which is what keeps the dispatcher handler-type-agnostic.
5. **`preHandle`** on each interceptor; a `false` return stops the chain (the interceptor must have written the response).
6. **`handle`.** The adapter builds an `InvocableHandlerMethod`: runs `@InitBinder` and `@ModelAttribute` methods (controller and `@ControllerAdvice`), resolves each parameter via the `HandlerMethodArgumentResolverComposite`, invokes the method via reflection, then the `HandlerMethodReturnValueHandlerComposite` handles the return: `RequestResponseBodyMethodProcessor` selects a converter by `Accept` and writes the body ([[Argument Resolvers & Message Converters]]); `ResponseEntity` goes through `HttpEntityMethodProcessor`; a `String`/`ModelAndView` returns a view name for the view path; `Callable`/`DeferredResult`/`CompletableFuture` start async processing and exit `doDispatch` early (the request is re-dispatched when the result arrives).
7. **`postHandle`** — only for the synchronous path and with the body already committed for `@ResponseBody`.
8. **`processDispatchResult`.** If an exception was thrown anywhere from step 3 on, the `HandlerExceptionResolverComposite` runs: `ExceptionHandlerExceptionResolver` (`@ExceptionHandler` in the controller, then `@ControllerAdvice` beans in order), `ResponseStatusExceptionResolver` (`@ResponseStatus`, `ResponseStatusException`), `DefaultHandlerExceptionResolver` (Spring MVC's own exceptions → 400/404/405/415) ([[Exception Handling & ProblemDetail]]). An unresolved exception propagates to the container, which forwards to Boot's `/error` (`BasicErrorController`).
9. **`afterCompletion`** on interceptors in reverse, always — cleanup goes here. Then the filters unwind (observation stops, Security clears `SecurityContextHolder`), the connector flushes.

**Where things belong.** Cross-cutting *before* handler selection and for non-MVC requests → filter. Needs the chosen handler (`HandlerMethod` annotations, e.g. a rate-limit annotation) → interceptor `preHandle`. Needs the returned object → `ResponseBodyAdvice` (runs inside the converter write, before the body is committed). Needs the exception → `@ControllerAdvice`.

## Code

A dispatcher in forty lines: mapping, adapter with argument resolution, and an exception resolver chain. The same objects exist in Spring with longer names.

```java
import java.util.*;
import java.util.function.*;

record Request(String method, String path, Map<String, String> params) { }
record Response(int status, String body) { }

interface HandlerMapping { Optional<Handler> getHandler(Request r); }
interface Handler { Response handle(Request r); }
interface Interceptor { default boolean preHandle(Request r) { return true; } default void afterCompletion(Request r, Response res) { } }
interface ExceptionResolver { Optional<Response> resolve(Exception e); }

class Dispatcher {
    private final List<HandlerMapping> mappings = new ArrayList<>();
    private final List<Interceptor> interceptors = new ArrayList<>();
    private final List<ExceptionResolver> resolvers = new ArrayList<>();

    Dispatcher map(String method, String path, Function<Request, String> controller) {
        mappings.add(r -> r.method().equals(method) && r.path().equals(path)
                ? Optional.of(req -> new Response(200, controller.apply(req))) : Optional.empty());
        return this;
    }
    Dispatcher intercept(Interceptor i) { interceptors.add(i); return this; }
    Dispatcher onException(ExceptionResolver r) { resolvers.add(r); return this; }

    Response doDispatch(Request r) {                                    // DispatcherServlet.doDispatch
        Response res = null;
        try {
            Handler h = mappings.stream().map(m -> m.getHandler(r)).flatMap(Optional::stream)
                    .findFirst().orElseThrow(() -> new NoSuchElementException("404 " + r.path()));
            for (Interceptor i : interceptors) if (!i.preHandle(r)) return res = new Response(403, "");
            res = h.handle(r);                                          // adapter + converters in Spring
        } catch (Exception e) {
            res = resolvers.stream().map(x -> x.resolve(e)).flatMap(Optional::stream)
                    .findFirst().orElse(new Response(500, e.getMessage()));   // unresolved -> container /error
        } finally {
            for (int i = interceptors.size() - 1; i >= 0; i--) interceptors.get(i).afterCompletion(r, res);
        }
        return res;
    }
}

class Demo {
    public static void main(String[] args) {
        Dispatcher d = new Dispatcher()
            .map("GET", "/customers", req -> "customer " + req.params().get("id"))
            .map("GET", "/boom", req -> { throw new IllegalArgumentException("bad id"); })
            .intercept(new Interceptor() { public boolean preHandle(Request r) { return !r.path().startsWith("/admin"); } })
            .onException(e -> e instanceof IllegalArgumentException ? Optional.of(new Response(400, e.getMessage())) : Optional.empty())
            .onException(e -> e instanceof NoSuchElementException ? Optional.of(new Response(404, e.getMessage())) : Optional.empty());
        System.out.println(d.doDispatch(new Request("GET", "/customers", Map.of("id", "c1")))); // 200
        System.out.println(d.doDispatch(new Request("GET", "/boom", Map.of())));                // 400
        System.out.println(d.doDispatch(new Request("GET", "/nothing", Map.of())));             // 404
    }
}
```

The two hooks you register most often:

```java
// snippet
@Configuration
class WebConfig implements WebMvcConfigurer {
    @Override public void addInterceptors(InterceptorRegistry registry) {
        registry.addInterceptor(new HandlerInterceptor() {
            @Override public boolean preHandle(HttpServletRequest req, HttpServletResponse res, Object handler) {
                if (handler instanceof HandlerMethod hm && hm.hasMethodAnnotation(RateLimited.class)) {
                    if (!limiter.tryAcquire(req.getRemoteAddr())) { res.setStatus(429); return false; }
                }
                return true;
            }
        }).addPathPatterns("/api/**");
    }
}

@RestControllerAdvice
class MaskingAdvice implements ResponseBodyAdvice<Object> {          // sees the object before the converter writes
    @Override public boolean supports(MethodParameter rt, Class<? extends HttpMessageConverter<?>> c) { return true; }
    @Override public Object beforeBodyWrite(Object body, MethodParameter rt, MediaType mt,
            Class<? extends HttpMessageConverter<?>> c, ServerHttpRequest req, ServerHttpResponse res) {
        res.getHeaders().add("X-Masked", "true");                      // headers still writable here
        return body instanceof Customer cu ? cu.withPan(PanMasker.mask(cu.pan())) : body;
    }
}
```

## Configuration

```yaml
server:
  tomcat:
    threads:
      max: 200                 # one request = one platform thread unless virtual threads
    accept-count: 100
spring:
  threads:
    virtual:
      enabled: true            # Boot 3.2+: Tomcat uses a virtual thread per request
  mvc:
    servlet:
      path: /                  # DispatcherServlet mapping
    problemdetails:
      enabled: true
    async:
      request-timeout: 30s     # DeferredResult / Callable timeout
```

## What changed in Spring 6 → 7

- **Framework 6.0:** `PathPatternParser` as the only sensible default; trailing-slash matching off; `ProblemDetail`; observation filter (`ServerHttpObservationFilter`) replaces Boot's old metrics filter.
- **Framework 6.1:** built-in method validation in the adapter (`HandlerMethodValidationException`) ([[Bean Validation]]); `RestClient`.
- **Framework 7.0:** API versioning joins the mapping conditions (`@GetMapping(version = "1.0")`, resolved by `ApiVersionStrategy` before path matching ties are broken) ([[HTTP Interface Clients & API Versioning]]); Jackson 3 converters; JSpecify `@Nullable` on `resolveArgument` and friends; deprecated `WebMvcConfigurer` methods and `AntPathMatcher`-based options removed; `RestTestClient` for tests.
- **Boot 4.1:** nothing in the dispatcher itself; the `@Async` context propagation helps async controllers keep MDC and security context.

## Pitfalls

> [!warning] Common mistakes
> - **Setting headers in `postHandle` for `@ResponseBody`.** The body is already written and the response committed; use `ResponseBodyAdvice` or a filter.
> - **Expecting an interceptor to see non-Spring requests.** Interceptors only run for handlers the dispatcher found; static resources and `/error` go through their own mappings. Use a filter for "everything".
> - **Blocking in a `Callable` controller on a tiny `TaskExecutor`.** Async MVC moves work to `AsyncTaskExecutor`; without `spring.task.execution` tuning it is the default `SimpleAsyncTaskExecutor` — one thread per request.
> - **Reading the body twice.** `HttpServletRequest.getInputStream()` is single-shot; a logging filter that reads it starves `@RequestBody`. Wrap with `ContentCachingRequestWrapper`.
> - **Throwing from a filter and expecting `@ControllerAdvice`.** The advice is a `HandlerExceptionResolver` — it lives inside the dispatcher. Filter exceptions go to the container → `/error`. Security's `ExceptionTranslationFilter` handles its own.
> - **Assuming a request thread per client.** With virtual threads on, `ThreadLocal`-heavy code (MDC, `SecurityContextHolder`) still works per request but pools of `ThreadLocal` caches balloon.

## How it shows up at work

The customer service's PAN masking is best explained as a `ResponseBodyAdvice`: it runs after the controller returns the DTO and before Jackson writes it, so every endpoint masks consistently and the controllers know nothing about it. The dual-auth JWT + S2S check lives in the Security filter chain — *before* the dispatcher — which is why an invalid token never reaches a controller or a `@ControllerAdvice`, and why its 401 body is shaped by `BearerTokenAuthenticationEntryPoint`, not by your ProblemDetail advice ([[JWT Resource Server & Method Security]]). The request-id/MDC propagation you need for Datadog traces is a filter (needs to wrap the whole chain including Security); a per-partner rate limit keyed on a controller annotation is an interceptor (needs the `HandlerMethod`). In the ledger, a slow partner call inside a controller holds a Tomcat thread for its duration; the pool of 200 explains the observed saturation at ~200 concurrent slow calls ([[Embedded Servers & Thread Pools]]).

## Interview questions

1. **Walk through a request.** Filters → `DispatcherServlet.doDispatch` → `HandlerMapping` → `preHandle` → `HandlerAdapter` (resolvers, invoke, return-value handlers/converters) → `postHandle` → exception resolvers → `afterCompletion`.
2. **Filter vs interceptor?** Filter is servlet-level, before/after the whole servlet, sees every request; interceptor is Spring-level, knows the handler, runs only for dispatcher-mapped handlers.
3. **Where does `@ControllerAdvice` run?** As an `ExceptionHandlerExceptionResolver` inside `processDispatchResult`; it never sees filter exceptions.
4. **How does Spring choose between two `@GetMapping`s?** `RequestMappingInfo` conditions compared by specificity (path pattern, params, headers, consumes, produces, version); a tie is `IllegalStateException: Ambiguous handler methods`.
5. **What does `@ResponseBody` change?** The return value handler writes via message converters directly to the response instead of resolving a view.
6. **What thread runs the controller?** The Tomcat worker (or virtual thread) that ran the filters — unless async MVC hands off via `Callable`/`DeferredResult`.
7. **How does `MockMvc` test this without a server?** It calls `DispatcherServlet.service()` with mock servlet objects, so everything from step 3 on is real ([[Testing Spring Applications]]).
8. **Why did a trailing-slash URL stop matching after the Boot 3 upgrade?** Framework 6 defaults to `PathPatternParser` and removed implicit trailing-slash matching.

## Related

### Prerequisites
- [[IoC Container & Dependency Injection]] · [[Embedded Servers & Thread Pools]]

### Builds on this
- [[Argument Resolvers & Message Converters]] — step 6 in detail
- [[Exception Handling & ProblemDetail]] — step 8 in detail
- [[Spring Security Architecture]] — step 1, the filter chain
- [[Bean Validation]] · [[HTTP Interface Clients & API Versioning]] · [[Virtual Threads in Spring Boot]]

### Questions it answers
- [[Spring Interview Questions]] · [[Testing Spring Applications]]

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
- [ ] Which of our cross-cutting pieces (request-id, masking, rate limit, audit) are filters vs interceptors vs advice today, and are any in the wrong layer?
- [ ] Does the ledger run with virtual threads enabled, and what did it do to thread-pool saturation under slow partner calls?
