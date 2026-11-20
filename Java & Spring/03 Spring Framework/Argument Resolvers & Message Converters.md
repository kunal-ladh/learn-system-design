---
title: "Argument Resolvers & Message Converters"
type: concept
category: Spring MVC
tags: [concept, spring-mvc]
aliases: [HandlerMethodArgumentResolver, HttpMessageConverter, "@RequestBody", "@ResponseBody", Content negotiation, Data binding]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[Spring MVC Request Lifecycle]]", "[[Jackson 3 in Spring Boot 4]]", "[[Bean Validation]]", "[[Exception Handling & ProblemDetail]]", "[[Records]]", "[[Null Safety with JSpecify]]", "[[Reflection & Annotations]]"]
summary: "Inside RequestMappingHandlerAdapter each controller parameter is filled by the first HandlerMethodArgumentResolver that supports it (annotation first, then type, then your custom ones, then the catch-all that binds any POJO from query params), and @RequestBody/@ResponseBody go through the first HttpMessageConverter whose media type and class match — which is why a String return is never JSON-quoted and why your custom resolver cannot override @RequestBody."
created: 2026-11-04
updated: 2026-11-04
---

# Argument Resolvers & Message Converters

> [!abstract] In one sentence
> The adapter walks a fixed list of `HandlerMethodArgumentResolver`s per parameter (`supportsParameter` → `resolveArgument`) and a fixed list of `HttpMessageConverter`s per body (`canRead`/`canWrite` by class and media type), both first-match-wins, with your custom resolvers inserted *after* the built-in ones — so the order explains every "why did Spring bind that?" question.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `@PostMapping("/x") String ok() { return "ok"; }` with `produces = "application/json"`. Is the body `ok` or `"ok"`? And a method parameter `CustomerFilter filter` with no annotation — does Spring throw, inject null, or build the object from `?status=ACTIVE&limit=10`?

## Definition

Two strategy lists inside `RequestMappingHandlerAdapter`:

- **`HandlerMethodArgumentResolver`** — `boolean supportsParameter(MethodParameter)` and `@Nullable Object resolveArgument(MethodParameter, ModelAndViewContainer, NativeWebRequest, WebDataBinderFactory)`. One implementation per source: `RequestParamMethodArgumentResolver`, `PathVariableMethodArgumentResolver`, `RequestHeaderMethodArgumentResolver`, `RequestResponseBodyMethodProcessor` (`@RequestBody`), `ServletModelAttributeMethodProcessor` (`@ModelAttribute` and the catch-all), `PrincipalMethodArgumentResolver`, and Security's `AuthenticationPrincipalArgumentResolver`.
- **`HttpMessageConverter<T>`** — `canRead/read` and `canWrite/write` for a class and `MediaType`. Boot registers `ByteArrayHttpMessageConverter`, `StringHttpMessageConverter`, `ResourceHttpMessageConverter`, form converters, then JSON (`JacksonJsonHttpMessageConverter` for Jackson 3 in Boot 4; `MappingJackson2HttpMessageConverter` in Boot 3), XML if Jackson XML is present. The same converters are used by `RestClient`/`RestTemplate` on the client side.

The return-value side mirrors it: `HandlerMethodReturnValueHandler`s, of which `RequestResponseBodyMethodProcessor` (for `@ResponseBody`) and `HttpEntityMethodProcessor` (for `ResponseEntity`) are the ones that write through converters.

## Problem solved

A controller method signature *is* the request contract: path variables, query parameters, headers, cookies, the body, the principal. Resolvers let the framework fill that signature without the controller touching `HttpServletRequest`, and converters let the body format be a deployment decision (JSON today, Protobuf for an internal client tomorrow) negotiated per request by `Content-Type` and `Accept` instead of coded in every handler.

## How it works

```mermaid
flowchart TD
    p["controller parameter"] --> a{"annotated?<br/>@RequestParam, @PathVariable,<br/>@RequestBody, @RequestHeader ..."}
    a -->|"yes"| ar["annotation resolver<br/>(first that supports)"]
    a -->|"no"| t{"well-known type?<br/>HttpServletRequest, Principal,<br/>Model, Errors, HttpEntity"}
    t -->|"yes"| tr["type resolver"]
    t -->|"no"| c{"custom resolver<br/>supports it?"}
    c -->|"yes"| cr["your resolver"]
    c -->|"no"| s{"simple type?<br/>String, int, LocalDate, enum"}
    s -->|"yes"| rp["@RequestParam by name<br/>(catch-all)"]
    s -->|"no"| ma["@ModelAttribute binding<br/>from query/form params"]
    ar --> body{"@RequestBody?"}
    body -->|"yes"| conv["HttpMessageConverter.read<br/>by Content-Type + class"]
    body -->|"no"| bind["DataBinder + ConversionService<br/>String -> target type"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Argument Resolvers & Message Converters — How it works.excalidraw]]
> [[Argument Resolvers & Message Converters — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Resolver order** (`getDefaultArgumentResolvers`): annotation-based resolvers, then type-based, then **your `addArgumentResolvers` list**, then two catch-alls — `RequestParamMethodArgumentResolver(useDefaultResolution = true)` for simple types (so `String id` binds `?id=` without an annotation) and `ServletModelAttributeMethodProcessor(annotationNotRequired = true)` for everything else. That last one is why an unannotated `CustomerFilter filter` is constructed and populated from query parameters, never null — and why `@RequestBody` forgotten on a POST silently yields an empty object instead of an error.

**Binding path** (everything that is not `@RequestBody`): the raw `String[]` from the request → `WebDataBinder` → `FormattingConversionService` (`Converter<String, LocalDate>`, `@DateTimeFormat`, enums by name, your registered `Converter`s) → the target type; failures become `MethodArgumentTypeMismatchException` or `BindException` (400). `@InitBinder` methods customise the binder per controller; `setAllowedFields` is the mass-assignment guard.

**Body path** (`@RequestBody`): `RequestResponseBodyMethodProcessor.readWithMessageConverters` takes `Content-Type` (default `application/octet-stream` if absent), iterates converters, picks the first with `canRead(targetType, contentType)`, and calls `read`. No match → `HttpMediaTypeNotSupportedException` (415); malformed JSON → `HttpMessageNotReadableException` (400); then `@Valid` runs ([[Bean Validation]]). `RequestBodyAdvice` hooks run before and after the read.

**Write path**: the producible media types come from `produces` or the converters; the requested ones from `Accept` (`ContentNegotiationManager`, header strategy only by default — path extensions were removed in Framework 6); the first compatible pair with a converter that `canWrite(returnType, mediaType)` wins; nothing compatible → `HttpMediaTypeNotAcceptableException` (406). `ResponseBodyAdvice.beforeBodyWrite` runs just before `write`. Because `StringHttpMessageConverter` precedes JSON and `canWrite(String.class, application/json)` is true for it, a `String` return is written verbatim — `ok`, not `"ok"`.

## Code

A compiling miniature of the adapter: a resolver list, a JSON-to-record converter using the record's canonical constructor (what Jackson does for records), and the reflective invocation.

```java
import java.lang.annotation.*;
import java.lang.reflect.*;
import java.util.*;
import java.util.regex.*;

@Retention(RetentionPolicy.RUNTIME) @Target(ElementType.PARAMETER) @interface Body { }
@Retention(RetentionPolicy.RUNTIME) @Target(ElementType.PARAMETER) @interface Param { String value(); }

record CreateCustomer(String name, int age) { }

/** Flat JSON of strings and ints into a record via its canonical constructor. */
class JsonRecordConverter {
    private static final Pattern PAIR = Pattern.compile("\"(\\w+)\"\\s*:\\s*(?:\"([^\"]*)\"|(-?\\d+))");
    static <T> T read(String json, Class<T> type) throws ReflectiveOperationException {
        Map<String, String> fields = new HashMap<>();
        Matcher m = PAIR.matcher(json);
        while (m.find()) fields.put(m.group(1), m.group(2) != null ? m.group(2) : m.group(3));
        RecordComponent[] comps = type.getRecordComponents();
        Class<?>[] types = new Class<?>[comps.length];
        Object[] args = new Object[comps.length];
        for (int i = 0; i < comps.length; i++) {
            types[i] = comps[i].getType();
            String raw = fields.get(comps[i].getName());                  // missing -> null / NumberFormatException
            args[i] = types[i] == int.class ? Integer.parseInt(raw) : raw;
        }
        return type.getDeclaredConstructor(types).newInstance(args);
    }
}

interface ArgumentResolver {
    boolean supports(Parameter p);
    Object resolve(Parameter p, Map<String, String> query, String body) throws Exception;
}

/** InvocableHandlerMethod: first supporting resolver per parameter, then reflective invoke. */
class Invoker {
    private final List<ArgumentResolver> resolvers = List.of(
        new ArgumentResolver() {                                         // RequestResponseBodyMethodProcessor
            public boolean supports(Parameter p) { return p.isAnnotationPresent(Body.class); }
            public Object resolve(Parameter p, Map<String, String> q, String body) throws Exception {
                return JsonRecordConverter.read(body, p.getType());
            }
        },
        new ArgumentResolver() {                                         // RequestParamMethodArgumentResolver
            public boolean supports(Parameter p) { return p.isAnnotationPresent(Param.class); }
            public Object resolve(Parameter p, Map<String, String> q, String body) {
                String raw = q.get(p.getAnnotation(Param.class).value());
                if (raw == null) throw new IllegalArgumentException("missing param " + p.getAnnotation(Param.class).value());
                return p.getType() == boolean.class ? Boolean.parseBoolean(raw) : raw;   // ConversionService
            }
        });

    Object invoke(Object target, Method m, Map<String, String> query, String body) throws Exception {
        Parameter[] ps = m.getParameters();
        Object[] args = new Object[ps.length];
        for (int i = 0; i < ps.length; i++) {
            Parameter p = ps[i];
            args[i] = resolvers.stream().filter(r -> r.supports(p)).findFirst()
                .orElseThrow(() -> new IllegalStateException("no resolver for " + p)).resolve(p, query, body);
        }
        return m.invoke(target, args);
    }
}

class CustomerController {
    String create(@Body CreateCustomer c, @Param("dryRun") boolean dryRun) {
        return (dryRun ? "would create " : "created ") + c.name() + " (" + c.age() + ")";
    }
}

class Demo {
    public static void main(String[] args) throws Exception {
        Method create = CustomerController.class.getDeclaredMethod("create", CreateCustomer.class, boolean.class);
        System.out.println(new Invoker().invoke(new CustomerController(), create,
            Map.of("dryRun", "true"), "{\"name\":\"Asha\",\"age\":31}"));   // would create Asha (31)
    }
}
```

Registering your own resolver and converter in Spring:

```java
// snippet
@Configuration
class WebConfig implements WebMvcConfigurer {
    @Override public void addArgumentResolvers(List<HandlerMethodArgumentResolver> resolvers) {
        resolvers.add(new HandlerMethodArgumentResolver() {               // @CurrentCustomer Customer c
            public boolean supportsParameter(MethodParameter p) { return p.hasParameterAnnotation(CurrentCustomer.class); }
            public Object resolveArgument(MethodParameter p, ModelAndViewContainer mav, NativeWebRequest req, WebDataBinderFactory bf) {
                Jwt jwt = (Jwt) SecurityContextHolder.getContext().getAuthentication().getPrincipal();
                return customers.load(jwt.getSubject());
            }
        });
    }
    @Override public void extendMessageConverters(List<HttpMessageConverter<?>> converters) {
        converters.add(0, new ProtobufHttpMessageConverter());            // index 0: ahead of String/JSON
    }
}
```

## Configuration

```yaml
spring:
  mvc:
    format:
      date: iso                       # @RequestParam LocalDate without @DateTimeFormat
      date-time: iso
    contentnegotiation:
      favor-parameter: false          # ?format=json off (header strategy only)
  jackson:
    default-property-inclusion: non_null
    deserialization:
      fail-on-unknown-properties: false
    serialization:
      write-dates-as-timestamps: false
  # Boot 4.1 adds spring.jackson.read.* / spring.jackson.write.* for Jackson 3 feature groups
```

## What changed in Spring 6 → 7

- **Framework 6.0:** path-extension content negotiation removed; `HttpMessageConverter` for `ProblemDetail` (`application/problem+json`); Kotlin serialisation converters.
- **Framework 6.1:** `RestClient` reuses the same converters; built-in method validation runs after resolution.
- **Framework 7.0 / Boot 4.0:** Jackson 3 (`tools.jackson.databind.JsonMapper`, immutable, built via `JsonMapper.builder()`) becomes the default JSON converter — `JacksonJsonHttpMessageConverter`, `JacksonXmlHttpMessageConverter`, `JacksonCborHttpMessageConverter`, `JacksonSmileHttpMessageConverter`; `MappingJackson2*` deprecated but still auto-configured if Jackson 2 is on the classpath ([[Jackson 3 in Spring Boot 4]]). Jackson 3 defaults differ: `FAIL_ON_UNKNOWN_PROPERTIES` is off, dates serialise as ISO strings, `java.time` support is built in. `resolveArgument` is `@Nullable` under JSpecify ([[Null Safety with JSpecify]]). `HttpMessageConverters` builder in Framework 7 (`HttpMessageConverters.forServer()`/`forClient()`) replaces Boot's own `HttpMessageConverters` class.
- **Boot 4.1:** `spring.jackson.read.*`/`spring.jackson.write.*` property groups; `InetAddressFilter` on the client side does not touch converters.

## Pitfalls

> [!warning] Common mistakes
> - **`String` return with `produces = application/json`.** Written raw by `StringHttpMessageConverter`; return a record or `Map` for JSON, or move the JSON converter ahead of it.
> - **Custom resolver that never fires.** It is after the built-ins; a parameter already claimed by `@RequestParam`/`@RequestBody` or a simple-type catch-all never reaches it. Use a marker annotation on a non-simple type.
> - **Forgotten `@RequestBody`.** The catch-all `@ModelAttribute` builds an empty object from query params and `@Valid` then fails on every field — a confusing 400, not the 415 you expected.
> - **Mass assignment via `@ModelAttribute`.** Any settable property binds from the query string (`?admin=true`). Use `@InitBinder` `setAllowedFields` or a dedicated command record.
> - **Records with Jackson 2 and `-parameters` missing.** Jackson 2 reads record component names from the record itself, but plain constructor DTOs need `-parameters` or `@JsonCreator`/`@JsonProperty`; Boot's Gradle/Maven plugins add `-parameters` for you.
> - **Converter order after `extendMessageConverters`.** `add` appends; a new JSON converter after the default one never runs for JSON. Insert at the right index or replace.
> - **Ordering `@Nullable` and `required`.** `@RequestParam(required = false) int x` throws on absence (primitive cannot be null); use `Integer`, `Optional<Integer>`, or `defaultValue`.

## How it shows up at work

PAN masking in the customer service is a serialisation concern, not a controller concern: a Jackson `@JsonSerialize(using = PanMaskingSerializer.class)` on the DTO field, or a `ResponseBodyAdvice`, keeps every converter path (REST response, Kafka JSON payload via the same `ObjectMapper`) consistent — and the write path through converters is exactly where that serializer runs. For the dual-auth setup, a `@CurrentCustomer` resolver pulling the subject from the `Jwt` principal removes a dozen `SecurityContextHolder` calls from controllers, and the S2S path can resolve to a `ServiceIdentity` instead. Partner callbacks that arrive as `application/x-www-form-urlencoded` (NSDL-style) are not `@RequestBody` material: they bind via `@ModelAttribute`/`MultiValueMap`, which is the one place the catch-all resolver is the intended tool. The Jackson 3 switch in Boot 4 will change the default for unknown properties — the inventory manager relies on `fail-on-unknown-properties: false` explicitly today, so it is safe, but the serialisation of `Instant` fields in partner payloads must be re-verified ([[Spring Boot 3 to 4 Migration]]).

## Interview questions

1. **How does Spring fill controller parameters?** `RequestMappingHandlerAdapter` asks an ordered list of `HandlerMethodArgumentResolver`s; the first that supports the parameter resolves it; unannotated simple types bind as request params and other types as `@ModelAttribute`.
2. **`@RequestBody` vs `@ModelAttribute`?** Body read once by an `HttpMessageConverter` chosen by `Content-Type`; model attribute built by `DataBinder` from query/form parameters with the `ConversionService`.
3. **How is the response format chosen?** Intersection of `produces`/converter media types and the `Accept` header, first compatible converter wins; 406 if none.
4. **Why is a returned `String` not JSON?** `StringHttpMessageConverter` comes first and can write `application/json`.
5. **What is `ResponseBodyAdvice` for?** Mutating or wrapping the return value and setting headers before the converter writes — envelopes, masking, pagination metadata.
6. **What changed with Jackson 3?** New package `tools.jackson`, immutable `JsonMapper` built via builder, different defaults, new `JacksonJsonHttpMessageConverter`; annotations still `com.fasterxml.jackson.annotation`.
7. **How do you add a custom resolver and where does it sit in the order?** `WebMvcConfigurer.addArgumentResolvers`; after built-in annotation and type resolvers, before the catch-alls.

## Related

### Prerequisites
- [[Spring MVC Request Lifecycle]] · [[Reflection & Annotations]] · [[Records]]

### Builds on this
- [[Bean Validation]] — runs on the resolved argument
- [[Exception Handling & ProblemDetail]] — 400/415/406 mapping of resolver and converter failures
- [[Jackson 3 in Spring Boot 4]] · [[HTTP Clients — RestClient, WebClient, RestTemplate]] — same converters client-side
- [[Null Safety with JSpecify]]

### Questions it answers
- [[Spring Interview Questions]] · [[Coding Exercises — Java & Spring]] — record-based DTO mapping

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
- [ ] Do any of our controllers rely on unannotated POJO binding from query strings, and do they guard against mass assignment?
- [ ] Is the PAN masking serializer registered on the same `ObjectMapper` that Kafka producers use?
