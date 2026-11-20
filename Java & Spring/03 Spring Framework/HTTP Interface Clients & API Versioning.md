---
title: "HTTP Interface Clients & API Versioning"
type: concept
category: Spring MVC
tags: [concept, spring-mvc]
aliases: ["@HttpExchange", "@ImportHttpServices", HttpServiceProxyFactory, API versioning, ApiVersionConfigurer, Declarative HTTP clients]
priority: medium
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[HTTP Clients — RestClient, WebClient, RestTemplate]]", "[[Spring MVC Request Lifecycle]]", "[[Spring AOP & Proxies]]", "[[Spring Boot 4.0 — What Changed]]", "[[Exception Handling & ProblemDetail]]", "[[Reflection & Annotations]]"]
summary: "HTTP interface clients turn an annotated Java interface (@HttpExchange/@GetExchange) into a JDK proxy that routes each call through a RestClient, and Framework 7's @ImportHttpServices registers whole groups of them as beans; API versioning in Framework 7 adds a version condition to request mappings (version = \"1.0\" or baseline \"1.0+\") resolved from a header, path segment, query or media-type parameter you choose in configureApiVersioning — the client side inserts the same version automatically."
created: 2026-11-04
updated: 2026-11-04
---

# HTTP Interface Clients & API Versioning

> [!abstract] In one sentence
> Declare the partner API as an interface, let `HttpServiceProxyFactory` (or `@ImportHttpServices` in Framework 7) generate the implementation over your configured `RestClient`; declare versions on controller mappings and let `ApiVersionStrategy` pick the handler whose version matches the request — both are "annotation in, proxy or mapping condition out", and both only work if you know the mechanism behind the annotation.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Two handlers: `@GetMapping(value = "/accounts", version = "1.0+")` and `@GetMapping(value = "/accounts", version = "2.0")`. Requests arrive with `API-Version: 1.7`, `2.0`, and `2.5`. Which handler serves each? And what does a request with no version header get?

## Definition

**HTTP interface clients** (Framework 6.0): an interface whose methods carry `@HttpExchange` (or the shortcuts `@GetExchange`, `@PostExchange`, `@PutExchange`, `@PatchExchange`, `@DeleteExchange`) with `url`, `method`, `contentType`, `accept`, `headers`, and since 7.0 `version`. Parameters use `@PathVariable`, `@RequestParam`, `@RequestHeader`, `@RequestBody`, `@CookieValue`, `@RequestPart`, `UriBuilderFactory`, `URI`, `HttpMethod`, `MultiValueMap`; return types are `void`, `T`, `ResponseEntity<T>`, `HttpHeaders`, or reactive types. `HttpServiceProxyFactory.builderFor(HttpExchangeAdapter).build().createClient(Api.class)` builds a JDK dynamic proxy; adapters: `RestClientAdapter`, `RestTemplateAdapter`, `WebClientAdapter`. **Framework 7** adds `@ImportHttpServices(group = "kyc", types = …)` on a configuration class, `HttpServiceGroup`s, and `RestClientHttpServiceGroupConfigurer`/`WebClientHttpServiceGroupConfigurer` beans to configure each group's client — Boot 4 auto-configures the groups and binds per-group properties.

**API versioning** (Framework 7.0): `version` attribute on `@RequestMapping` and the composed annotations; `WebMvcConfigurer.configureApiVersioning(ApiVersionConfigurer)` chooses the `ApiVersionResolver` (`useRequestHeader`, `usePathSegment(index)`, `useQueryParam`, `useMediaTypeParam`), the parser (`SemanticApiVersionParser` default: `major.minor.patch`), supported versions (`addSupportedVersions` or detected from mappings), `setVersionRequired`, `setDefaultVersion`, and a deprecation handler (`StandardApiVersionDeprecationHandler` writes `Deprecation`, `Sunset` and `Link` headers). The version becomes a `VersionRequestCondition` on the `RequestMappingInfo`, matched alongside path, method and media types ([[Spring MVC Request Lifecycle]]).

## Problem solved

Hand-written client classes repeat the same `restClient.get().uri(...).retrieve().body(...)` per endpoint and drift from the partner's contract; an interface documents the contract once and a proxy executes it — the same idea as Spring Data repositories ([[Spring Data JPA Repositories]]) or Feign, but in Spring proper, on `RestClient`, with no extra dependency. Versioning without framework support means `/v1/...` and `/v2/...` controller duplication or `if (version…)` branches; a mapping condition lets one controller expose several versions of one path, with "baseline" semantics so a new version only needs handlers for what changed.

## How it works

```mermaid
flowchart TD
    subgraph c["Client side"]
        api["KycApi interface<br/>@GetExchange(version = 1.2)"] --> proxy["JDK proxy from<br/>HttpServiceProxyFactory"]
        proxy --> hsm["HttpServiceMethod<br/>argument resolvers build request"]
        hsm --> rc["RestClient<br/>apiVersionInserter adds header"]
    end
    rc --> net["HTTP"]
    subgraph s["Server side"]
        net --> res["ApiVersionResolver<br/>header / path / query"]
        res --> parse["ApiVersionParser -> 1.2.0<br/>validate supported"]
        parse --> cond["VersionRequestCondition<br/>on each RequestMappingInfo"]
        cond --> pick["pick handler:<br/>exact > highest baseline <= 1.2"]
    end
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[HTTP Interface Clients & API Versioning — How it works.excalidraw]]
> [[HTTP Interface Clients & API Versioning — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Client proxy.** `HttpServiceProxyFactory` builds one `HttpServiceMethod` per interface method: a list of `HttpServiceArgumentResolver`s (same idea as the MVC side) turns parameters into URI variables, headers, body; `HttpExchangeAdapter.exchange*` executes through the `RestClient`; the return type decides `body(T)` vs `toEntity(T)`. Errors are the underlying client's (`RestClientResponseException` for `RestClient`), so your `defaultStatusHandler`s on the builder apply. The proxy is a plain JDK `Proxy` — `toString`, `equals`, `hashCode` are handled, everything else goes to the network.

**Groups (Framework 7).** `@ImportHttpServices(group = "kyc", types = {KycApi.class, PanApi.class})` (repeatable; `basePackages` scanning also works) registers an `HttpServiceProxyRegistry` and a bean per interface. Each group gets its own `RestClient.Builder`; `RestClientHttpServiceGroupConfigurer.configureGroups(groups)` lets you call `groups.filterByName("kyc").forEachClient((group, builder) -> builder.baseUrl(...))` — base URL, auth interceptor, timeouts per partner in one place. Boot 4 applies its `RestClient.Builder` auto-configuration to every group and binds per-group properties, so a base URL can live in yaml. Without `@ImportHttpServices` you keep the 6.x builder code; it is not deprecated.

**Version matching.** For a request version *v* (parsed; `InvalidApiVersionException` if not among supported versions, `MissingApiVersionException` if required and absent — both 400 `ErrorResponse`s), a fixed `version = "2.0"` matches only `v == 2.0`; a baseline `version = "1.0+"` matches `v >= 1.0`. Among matches the condition's `compareTo` prefers the exact fixed version, then the highest baseline — so `1.7` → `1.0+`, `2.0` → `2.0`, `2.5` → `1.0+` (fixed 2.0 does not cover 2.5) — *provided each requested version is supported*: by default the supported set is detected from the mappings (`1.0`, `2.0` here), so `1.7` and `2.5` are rejected with 400 until you `addSupportedVersions("1.7", "2.5")`. A missing version gets `setDefaultVersion` or, if none and not required, matches handlers with no version. Paths: `usePathSegment(0)` reads `/1.0/accounts` and strips nothing — mappings still declare `/{version}/accounts` or a pattern, so prefer the header resolver for APIs you control.

## Code

The server-side selection rule as pure Java: parse semantic versions, match fixed vs baseline, prefer exact then highest baseline.

```java
import java.util.*;

record Version(int major, int minor) implements Comparable<Version> {
    static Version parse(String s) {                                   // SemanticApiVersionParser, simplified
        String[] p = s.split("\\.");
        return new Version(Integer.parseInt(p[0]), p.length > 1 ? Integer.parseInt(p[1]) : 0);
    }
    public int compareTo(Version o) { return major != o.major ? Integer.compare(major, o.major) : Integer.compare(minor, o.minor); }
    public String toString() { return major + "." + minor; }
}

/** VersionRequestCondition: "2.0" is fixed, "1.0+" is a baseline. */
record VersionCondition(Version version, boolean baseline, String handler) {
    static VersionCondition of(String spec, String handler) {
        boolean base = spec.endsWith("+");
        return new VersionCondition(Version.parse(base ? spec.substring(0, spec.length() - 1) : spec), base, handler);
    }
    boolean matches(Version v) { return baseline ? v.compareTo(version) >= 0 : v.compareTo(version) == 0; }
}

class VersionMapping {
    private final List<VersionCondition> conditions = new ArrayList<>();
    private final Set<Version> supported = new TreeSet<>();
    VersionMapping add(String spec, String handler) {
        VersionCondition c = VersionCondition.of(spec, handler);
        conditions.add(c); supported.add(c.version());                 // detectSupportedVersions = true
        return this;
    }
    VersionMapping supports(String... versions) {                      // addSupportedVersions
        for (String s : versions) supported.add(Version.parse(s));
        return this;
    }
    String route(String requested) {
        Version v = Version.parse(requested);
        if (!supported.contains(v)) throw new IllegalArgumentException("400 InvalidApiVersionException: " + v);
        return conditions.stream().filter(c -> c.matches(v))
            .min(Comparator.comparing((VersionCondition c) -> c.baseline())   // fixed (false) before baseline
                .thenComparing(c -> c.version(), Comparator.reverseOrder()))  // then highest baseline
            .map(VersionCondition::handler)
            .orElseThrow(() -> new IllegalStateException("404 no handler for " + v));
    }
}

class Demo {
    public static void main(String[] args) {
        VersionMapping accounts = new VersionMapping()
            .add("1.0+", "listAccountsV1")
            .add("1.5+", "listAccountsV1_5")
            .add("2.0",  "listAccountsV2")
            .supports("1.7", "2.5");                                    // versions with no handler of their own
        for (String v : List.of("1.0", "1.7", "2.0", "2.5")) System.out.println(v + " -> " + accounts.route(v));
        for (String bad : List.of("0.9", "1.2"))                       // 1.2 would be covered by 1.0+, but is not supported
            try { accounts.route(bad); } catch (IllegalArgumentException e) { System.out.println(e.getMessage()); }
    }
}
```

Both features in Spring, Framework 7 syntax:

```java
// snippet
@HttpExchange(url = "/kyc", accept = "application/json")
interface KycApi {
    @GetExchange("/{pan}")
    Kyc byPan(@PathVariable String pan);

    @PostExchange(version = "1.2")                          // client inserts the version per request
    ResponseEntity<Kyc> submit(@RequestBody KycRequest req, @RequestHeader("Idempotency-Key") String key);
}

@Configuration
@ImportHttpServices(group = "kyc", types = KycApi.class)    // Framework 7: beans for the group
class PartnerConfig {
    @Bean RestClientHttpServiceGroupConfigurer kycGroup(PartnerProps props, S2sTokens tokens) {
        return groups -> groups.filterByName("kyc").forEachClient((group, builder) -> builder
            .baseUrl(props.kycBaseUrl())
            .apiVersionInserter(ApiVersionInserter.useHeader("API-Version"))
            .requestInterceptor(tokens.bearerInterceptor())
            .defaultStatusHandler(HttpStatusCode::is5xxServerError, (rq, rs) -> { throw new PartnerUnavailable(); }));
    }
}

// Framework 6.x equivalent, still valid in 7:
// KycApi api = HttpServiceProxyFactory.builderFor(RestClientAdapter.create(restClient)).build().createClient(KycApi.class);

@Configuration
class VersioningConfig implements WebMvcConfigurer {
    @Override public void configureApiVersioning(ApiVersionConfigurer c) {
        c.useRequestHeader("API-Version")
         .addSupportedVersions("1.0", "1.5", "2.0")
         .setDefaultVersion("1.0")                            // missing header -> 1.0, never a 400
         .setDeprecationHandler(new StandardApiVersionDeprecationHandler()
             .configureVersion("1.0").setDeprecationDate(ZonedDateTime.parse("2026-12-31T00:00:00Z")).setSunsetDate(ZonedDateTime.parse("2027-06-30T00:00:00Z")));
    }
}

@RestController
@RequestMapping("/accounts")
class AccountController {
    @GetMapping(version = "1.0+") List<AccountV1> listV1() { ... }     // 1.0 .. 1.9
    @GetMapping(version = "2.0")  Page<AccountV2> listV2() { ... }     // exactly 2.0
}
```

## Configuration

```yaml
spring:
  mvc:
    apiversion:
      use:
        header: API-Version          # Boot 4: resolver choice without a WebMvcConfigurer
      default: "1.0"
      required: false
      supported: ["1.0", "1.5", "2.0"]
  http:
    client:
      service:
        group:
          kyc:
            base-url: https://kyc.partner.example     # Boot 4 per-group binding (check exact key in 4.0 notes)
            default-header:
              X-Api-Key: ${partner.kyc.api-key}
```

## What changed in Spring 6 → 7

- **Framework 6.0:** HTTP interface clients on `WebClient`; **6.1:** `RestClientAdapter` and `RestTemplateAdapter`, so blocking apps no longer need WebFlux; `@HttpExchange` can also be used on the server side as a mapping annotation (rarely wanted).
- **Framework 7.0 / Boot 4.0:** `@ImportHttpServices`, `HttpServiceGroup`, `HttpServiceProxyRegistry`, group configurers; Boot auto-configures groups and property binding. API versioning across MVC, WebFlux, `RestClient`, `WebClient` and HTTP interfaces (`version` on `@HttpExchange`, `ApiVersionInserter` on clients), with deprecation headers per RFC 9745 (`Deprecation`) and RFC 8594 (`Sunset`). `MissingApiVersionException`/`InvalidApiVersionException` are `ErrorResponse`s ([[Exception Handling & ProblemDetail]]).
- **Boot 4.1:** no changes to either feature beyond the `InetAddressFilter` applying to group clients.

## Pitfalls

> [!warning] Common mistakes
> - **Expecting retries or circuit breaking from the interface.** It is a thin proxy; put `@Retryable` on a wrapper service or an interceptor on the group's builder ([[Resilience — @Retryable & @ConcurrencyLimit]]).
> - **Mixing group configuration and a hand-built proxy.** If you both `@ImportHttpServices` and create the client manually, you get two beans of the interface type and an injection ambiguity.
> - **Fixed versions where you meant baselines.** `version = "2.0"` abandons `2.1` clients to the `1.0+` handler. Use `"2.0+"` for the current line and fixed versions only for a frozen contract.
> - **Path-segment versioning with existing `/v1` prefixes.** The resolver reads the segment but does not rewrite the path; mappings must still include it, which defeats the purpose. Header or media-type parameter for new APIs; keep `/v1` prefixes for legacy routes.
> - **`setVersionRequired(true)` on a public API with old clients.** Every unversioned request becomes a 400 on deploy day; set a default version first, then tighten.
> - **Interface method on the wrong thread model.** A `Mono` return type on a `RestClientAdapter`-backed proxy fails; blocking adapter → blocking return types.
> - **Version in the proxy but not in the server's supported list.** `addSupportedVersions` is validated on the server; a client sending `1.2` to a server that detects only `1.0`/`2.0` from mappings gets 400 even though `1.0+` would cover it — add the version explicitly.

## How it shows up at work

Partner APIs are the obvious interface-client candidates: `KycApi`, `NsdlApi`, bank-rail clients each as one interface per partner, grouped so the S2S bearer interceptor, base URL and 5xx mapping are configured once per group — a tidy replacement for the per-service `RestTemplate` wrappers in the customer service. Versioning matters for your *own* public API: the mobile app cannot update atomically, so the ledger's `/transactions` response shape change (paise as long instead of string) is a `version = "2.0+"` handler next to the `1.0+` one in the same controller, with the deprecation handler emitting `Sunset` so the app team sees a date in every response. Internally, S2S callers pinned to a version by the `apiVersionInserter` give you a crisp story for "how do you evolve an API without breaking consumers". None of this exists on Boot 3 — the migration to Boot 4 is the prerequisite ([[Spring Boot 3 to 4 Migration]]).

## Interview questions

1. **What is an HTTP interface client?** An annotated interface turned into a JDK proxy by `HttpServiceProxyFactory`; each method becomes a `RestClient`/`WebClient` exchange.
2. **What does `@ImportHttpServices` add?** Framework 7 bean registration of interface groups with per-group client configuration and Boot property binding.
3. **How does Spring choose between handlers with different `version` values?** `VersionRequestCondition`: fixed versions match exactly, baselines (`1.0+`) match that version and above; exact beats baseline, then highest baseline.
4. **Where does the version come from?** `ApiVersionResolver` configured in `configureApiVersioning`: header, query parameter, path segment, or media-type parameter.
5. **What happens with an unsupported version?** `InvalidApiVersionException` → 400; missing with `required` → `MissingApiVersionException` → 400; missing with a default → the default.
6. **How do clients send the version?** `apiVersionInserter` on the `RestClient` builder plus `.apiVersion(...)` per call, or `version` on `@HttpExchange`.
7. **Interface client vs Feign?** Same idea; Spring's is dependency-free, uses your `RestClient` config, and has no built-in resilience — add it via interceptors or `@Retryable`.

## Related

### Prerequisites
- [[HTTP Clients — RestClient, WebClient, RestTemplate]] · [[Spring MVC Request Lifecycle]] · [[Reflection & Annotations]] — JDK proxies

### Builds on this
- [[Spring Boot 4.0 — What Changed]] · [[Spring Boot 3 to 4 Migration]]
- [[Exception Handling & ProblemDetail]] — version exceptions as ProblemDetail
- [[Resilience — @Retryable & @ConcurrencyLimit]] · [[Spring AOP & Proxies]]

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
- [ ] Which of our public endpoints have ever needed a breaking change, and how was it handled — new path, new field, or a flag?
- [ ] Verify the Boot 4.0 property keys for HTTP service groups and `spring.mvc.apiversion.*` against the 4.0 release notes before using them.

Sources: https://github.com/spring-projects/spring-framework/wiki/Spring-Framework-7.0-Release-Notes · https://docs.spring.io/spring-framework/reference/web/webmvc-versioning.html · https://docs.spring.io/spring-framework/reference/integration/rest-clients.html
