---
title: "HTTP Clients — RestClient, WebClient, RestTemplate"
type: concept
category: Spring MVC
tags: [concept, spring-mvc]
aliases: [RestClient, WebClient, RestTemplate, ClientHttpRequestFactory, RestClientResponseException, Spring HTTP clients]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[HTTP Interface Clients & API Versioning]]", "[[Argument Resolvers & Message Converters]]", "[[Resilience — @Retryable & @ConcurrencyLimit]]", "[[Observability — Micrometer & OpenTelemetry]]", "[[Virtual Threads in Spring Boot]]", "[[Exception Handling & ProblemDetail]]", "[[Testing Spring Applications]]"]
summary: "RestClient (Framework 6.1 / Boot 3.2) is the synchronous fluent client built on the same ClientHttpRequestFactory, message converters and observation as RestTemplate; retrieve() throws RestClientResponseException on 4xx/5xx unless onStatus overrides it, exchange() hands you the raw response; WebClient is the reactive one you only need for non-blocking stacks; RestTemplate stays in maintenance mode — still supported, no new features."
created: 2026-11-04
updated: 2026-11-04
---

# HTTP Clients — RestClient, WebClient, RestTemplate

> [!abstract] In one sentence
> All three clients are thin fluent layers over a pluggable transport (`ClientHttpRequestFactory` for the blocking two, `ClientHttpConnector` for WebClient) and the shared `HttpMessageConverter`s; `RestClient` is the one to write today — `retrieve()` for the common path with `onStatus` to map errors, `exchange()` when you need the response object — and the real decisions are the transport library, timeouts, connection pooling and what a 4xx should become.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `restClient.get().uri("/partner/kyc/{pan}", pan).retrieve().body(Kyc.class)` and the partner returns 404 with a JSON body. What does your code see — null, an exception, or a `Kyc` with null fields? And if the partner takes 90 seconds, which timeout fires, and what did you configure it to?

## Definition

| Client | Since | Style | Transport | Status |
|---|---|---|---|---|
| `RestTemplate` | Spring 3.0 | template methods (`getForObject`, `exchange`) | `ClientHttpRequestFactory` | maintenance mode: bug fixes, no new features, not deprecated |
| `WebClient` | 5.0 | reactive fluent (`Mono`/`Flux`) | `ClientHttpConnector` (Reactor Netty, JDK, Jetty) | the client for WebFlux stacks |
| `RestClient` | 6.1 (Boot 3.2) | synchronous fluent, same API shape as WebClient | `ClientHttpRequestFactory` | recommended blocking client |

`RestClient.create()`, `RestClient.create(baseUrl)`, `RestClient.create(restTemplate)` (reuse its factory, converters and interceptors), or `RestClient.builder()` with `baseUrl`, `defaultHeader`, `defaultUriVariables`, `requestFactory`, `messageConverters`, `requestInterceptor` (`ClientHttpRequestInterceptor` — auth, logging, retries), `requestInitializer`, `defaultStatusHandler`, `observationRegistry`. Boot auto-configures a `RestClient.Builder` prototype bean (with converters, the configured request factory and observation) plus `RestClientCustomizer` beans; inject the builder, not a shared `RestClient`, and build one client per downstream.

## Problem solved

`HttpURLConnection` and raw `java.net.http.HttpClient` give you bytes and status codes; every service then re-implements JSON mapping, URI templating with encoding, error-to-exception policy, header defaults, metrics and tracing propagation. The Spring clients give those once, and `RestClient` specifically fixes `RestTemplate`'s two usability flaws: the overload explosion (`exchange(url, method, entity, type, vars…)`) and the hidden error handler (`ResponseErrorHandler` set on the template instead of expressed at the call site).

## How it works

```mermaid
flowchart TD
    inv["restClient.get().uri(...).retrieve()"] --> req["build ClientHttpRequest<br/>URI template + default headers"]
    req --> ic["ClientHttpRequestInterceptors<br/>auth, logging, retry"]
    ic --> rf["ClientHttpRequestFactory<br/>Apache HC5 / Jetty / Reactor / JDK / Simple"]
    rf --> net["socket: connect timeout,<br/>read timeout, pool"]
    net --> resp["ClientHttpResponse"]
    resp --> st{"status handler?<br/>onStatus / default 4xx 5xx"}
    st -->|"matches"| err["handler runs:<br/>throw or return"]
    st -->|"ok"| conv["HttpMessageConverter.read<br/>by Content-Type"]
    conv --> body["body(T) / toEntity(T)"]
    inv -.->|"exchange()"| raw["your function gets<br/>request + response"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[HTTP Clients — RestClient, WebClient, RestTemplate — How it works.excalidraw]]
> [[HTTP Clients — RestClient, WebClient, RestTemplate — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**`retrieve()`.** Executes, then applies status handlers in order: your `onStatus(Predicate<HttpStatusCode>, ErrorHandler)` calls first, then the builder's `defaultStatusHandler`s, then the built-in one that throws `HttpClientErrorException` (4xx) or `HttpServerErrorException` (5xx) — both `RestClientResponseException`, carrying status, headers, the raw body (`getResponseBodyAsString`) and `getResponseBodyAs(Class)` to parse it (e.g. into `ProblemDetail`). `body(Class)`/`body(ParameterizedTypeReference)` read via converters; `toEntity` gives `ResponseEntity`; `toBodilessEntity` for 204s. A 404 therefore throws — never returns null — unless you say `.onStatus(s -> s == NOT_FOUND, (req, res) -> {})`, in which case `body` returns `null`.

**`exchange()`.** `exchange((request, response) -> …)` gives you the `ClientHttpRequest` and `ConvertibleClientHttpResponse`; no status handling is applied, the response is closed after your function returns (pass `false` as the second argument to keep it open for streaming). Use it when the body type depends on the status or headers.

**Transport.** Boot picks the `ClientHttpRequestFactory` from the classpath — Apache HttpComponents 5 → Jetty → Reactor Netty → JDK `HttpClient` → `SimpleClientHttpRequestFactory` — and from Boot 3.4 you can fix it with `spring.http.client.factory`. Only Apache HC5 and Jetty pool connections with full control (max per route, idle eviction, TTL); the JDK client pools internally with little configuration; the `Simple` factory has no pool. Timeouts: `connect-timeout` (TCP handshake) and `read-timeout` (socket idle while waiting for bytes — *not* a total request deadline; a slow-trickling response never fires it). A total deadline needs the library's response timeout (Apache `setResponseTimeout`), a `CompletableFuture.orTimeout` around the call, or the structured-concurrency deadline on a virtual thread.

**`WebClient`.** Same fluent surface, but `retrieve().bodyToMono(T)` returns a `Mono` that does nothing until subscribed; in an MVC app you end up calling `.block()`, which pins a thread and loses the benefit — use it only in WebFlux or when you genuinely compose many concurrent calls (`Flux.merge`) and want backpressure. `exchangeToMono` is its `exchange`.

**`RestTemplate`.** `getForObject`, `postForEntity`, `exchange(RequestEntity, Class)`; errors via `ResponseErrorHandler` (default throws the same exception hierarchy). Keep existing templates; for new code `RestClient.create(restTemplate)` shares configuration while you migrate.

## Code

A compiling miniature of the status-handling contract: `retrieve()` applies handlers in order and falls back to throwing; `exchange()` bypasses them. The transport is a function so no network is needed.

```java
import java.util.*;
import java.util.function.*;

record Request(String method, String uri) { }
record Response(int status, String body) { }
class ResponseException extends RuntimeException {
    final int status; final String body;
    ResponseException(int status, String body) { super("HTTP " + status); this.status = status; this.body = body; }
}

interface StatusHandler { void handle(Request req, Response res); }       // may throw, or do nothing

class MiniRestClient {
    private final Function<Request, Response> transport;                    // ClientHttpRequestFactory
    MiniRestClient(Function<Request, Response> transport) { this.transport = transport; }

    Spec get(String uri) { return new Spec(new Request("GET", uri)); }

    class Spec {
        private final Request req;
        private final List<Map.Entry<IntPredicate, StatusHandler>> handlers = new ArrayList<>();
        Spec(Request req) { this.req = req; }

        Spec onStatus(IntPredicate when, StatusHandler h) { handlers.add(Map.entry(when, h)); return this; }

        /** retrieve().body(): first matching handler decides; default throws on 4xx/5xx. */
        String retrieveBody() {
            Response res = transport.apply(req);
            for (var h : handlers) if (h.getKey().test(res.status())) { h.getValue().handle(req, res); return res.status() >= 400 ? null : res.body(); }
            if (res.status() >= 400) throw new ResponseException(res.status(), res.body());
            return res.body();
        }
        /** exchange(): no status handling, caller sees everything. */
        <T> T exchange(BiFunction<Request, Response, T> fn) { return fn.apply(req, transport.apply(req)); }
    }
}

class Demo {
    public static void main(String[] args) {
        Function<Request, Response> partner = r -> switch (r.uri()) {
            case "/kyc/ABCDE1234F" -> new Response(200, "{\"status\":\"VERIFIED\"}");
            case "/kyc/UNKNOWN"    -> new Response(404, "{\"type\":\"not-found\"}");
            default                -> new Response(503, "down");
        };
        MiniRestClient client = new MiniRestClient(partner);
        System.out.println(client.get("/kyc/ABCDE1234F").retrieveBody());                // body
        try { client.get("/kyc/UNKNOWN").retrieveBody(); } catch (ResponseException e) { System.out.println("threw " + e.status); }
        System.out.println(client.get("/kyc/UNKNOWN")
            .onStatus(s -> s == 404, (rq, rs) -> { }).retrieveBody());                   // null: 404 swallowed
        try { client.get("/kyc/X").onStatus(s -> s >= 500, (rq, rs) -> { throw new IllegalStateException("partner down: " + rs.body()); })
            .retrieveBody(); } catch (IllegalStateException e) { System.out.println(e.getMessage()); }
        String raw = client.get("/kyc/UNKNOWN").exchange((rq, rs) -> rs.status() + " " + rs.body().length());  // raw
        System.out.println(raw);
    }
}
```

The Spring version of a partner client, with the error mapping where it belongs:

```java
// snippet
@Configuration
class PartnerClients {
    @Bean RestClient kycClient(RestClient.Builder builder, PartnerProps props) {   // Boot's builder: converters, factory, observation
        return builder.baseUrl(props.kycBaseUrl())
            .defaultHeader("X-Api-Key", props.apiKey())
            .requestInterceptor((req, body, exec) -> {                            // S2S token per call
                req.getHeaders().setBearerAuth(tokens.current());
                return exec.execute(req, body);
            })
            .defaultStatusHandler(HttpStatusCode::is5xxServerError,
                (req, res) -> { throw new PartnerUnavailable(res.getStatusCode()); })
            .build();
    }
}

@Service
class KycService {
    private final RestClient kyc;
    KycService(RestClient kycClient) { this.kyc = kycClient; }

    Optional<Kyc> lookup(String pan) {
        Kyc body = kyc.get().uri("/kyc/{pan}", pan)
            .accept(MediaType.APPLICATION_JSON)
            .retrieve()
            .onStatus(s -> s == HttpStatus.NOT_FOUND, (req, res) -> { })          // 404 -> empty, not exception
            .onStatus(HttpStatusCode::is4xxClientError, (req, res) -> {
                ProblemDetail pd = res.bodyTo(ProblemDetail.class);              // partner speaks RFC 9457
                throw new PartnerRejected(pd == null ? "unknown" : pd.getDetail());
            })
            .body(Kyc.class);
        return Optional.ofNullable(body);
    }

    Kyc submit(KycRequest req) {
        return kyc.post().uri("/kyc").contentType(MediaType.APPLICATION_JSON).body(req)
            .exchange((request, response) -> switch (response.getStatusCode().value()) {   // body type depends on status
                case 201 -> response.bodyTo(Kyc.class);
                case 202 -> new Kyc(req.pan(), "PENDING");
                default  -> throw new PartnerRejected(response.getStatusText());
            });
    }
}
```

## Configuration

```yaml
spring:
  http:
    client:
      factory: http-components       # Boot 3.4+: http-components | jetty | reactor | jdk | simple
      connect-timeout: 2s
      read-timeout: 10s              # socket read idle, not a total deadline
      redirects: dont-follow
  threads:
    virtual:
      enabled: true                  # blocking RestClient calls stop costing a platform thread
partner:
  kyc:
    base-url: https://kyc.partner.example
# Apache HC5 pool sizing (programmatic): PoolingHttpClientConnectionManagerBuilder
#   .setMaxConnPerRoute(50).setMaxConnTotal(200).setDefaultConnectionConfig(... .setTimeToLive(...))
```

## What changed in Spring 6 → 7

- **Framework 6.1 / Boot 3.2:** `RestClient`; `JdkClientHttpRequestFactory` (Java 11+ `HttpClient`); HTTP interface clients can back onto `RestClientAdapter`.
- **Boot 3.4:** `spring.http.client.*` properties (factory, timeouts, redirects) and `ClientHttpRequestFactoryBuilder`; `RestClient.Builder` auto-configuration honours them. **Boot 3.5:** `spring.http.reactiveclient.*` for WebClient connectors.
- **Framework 7.0 / Boot 4.0:** `RestClient` gains `apiVersionInserter` / `.apiVersion(...)` ([[HTTP Interface Clients & API Versioning]]); Jackson 3 converters on the client side; `HttpMessageConverters.forClient()` builder; `RestTemplate` unchanged (still maintenance mode); `RestTestClient` for tests. Boot 4 regroups the HTTP client properties — check the renamed keys in the 4.0 release notes before copying the yaml above.
- **Boot 4.1:** `InetAddressFilter` — an SSRF mitigation that lets you block requests whose resolved address falls in private/loopback ranges, applied to the auto-configured client factories.

## Pitfalls

> [!warning] Common mistakes
> - **Building a `RestClient` per request.** Each build creates a factory and, with Apache HC, a pool. Build once per downstream, inject it.
> - **`read-timeout` as a deadline.** A partner streaming one byte every 9 s never trips a 10 s read timeout. Wrap with a total timeout or use the library's response timeout.
> - **Swallowing status with an empty `onStatus` and then dereferencing `body`.** `body` returns `null` for the handled error — the JSpecify-annotated return warns you in Boot 4 ([[Null Safety with JSpecify]]).
> - **Retrying non-idempotent POSTs blindly.** `@Retryable` around `submit` double-posts on a timeout after the partner committed; retry GETs, or POSTs with an idempotency key ([[Resilience — @Retryable & @ConcurrencyLimit]]).
> - **`WebClient.block()` in an MVC service.** Works, but you pulled Reactor Netty and its event loop into a blocking app for nothing; use `RestClient`.
> - **URI concatenation instead of templates.** `uri("/kyc/" + pan)` double-encodes or injects; `uri("/kyc/{pan}", pan)` encodes correctly. `UriComponentsBuilder` for query parameters.
> - **Logging request bodies with PANs.** A logging interceptor sees the raw body; mask before logging, and never log partner responses verbatim.
> - **Forgetting the pool runs out before the thread pool does.** 50 connections per route with 200 Tomcat threads means 150 threads queue inside the client on a slow partner.

## How it shows up at work

Your partner APIs (KYC, NSDL, bank rails) are the `RestClient` story: one client bean per partner built from Boot's `RestClient.Builder` with base URL, S2S bearer interceptor, `defaultStatusHandler` for 5xx → `PartnerUnavailable`, and call-site `onStatus` for the partner's 4xx semantics (404 = not found vs 422 = rejected). The `RestTemplate`s still in the customer service can be bridged with `RestClient.create(restTemplate)` so the migration is per call site, not per service. The read-timeout-is-not-a-deadline point is the one that explains a real incident shape: a partner that accepted the connection and trickled a response held ledger threads for minutes while every timeout "looked" configured. The dual-auth S2S token is an interceptor concern (refresh and retry once on 401), and the PAN-masking rule applies to the client-side logging interceptor as much as to responses. Observability comes free: Boot's builder registers `ClientRequestObservationConvention`, so `http.client.requests` timers and trace propagation headers appear in Datadog ([[Observability — Micrometer & OpenTelemetry]]).

## Interview questions

1. **RestClient vs WebClient vs RestTemplate?** Blocking fluent (6.1, recommended) vs reactive fluent (WebFlux) vs the old template (maintenance mode, still supported).
2. **What happens on a 404 with `retrieve()`?** `HttpClientErrorException.NotFound` (a `RestClientResponseException`) is thrown unless an `onStatus` handler matches.
3. **`retrieve()` vs `exchange()`?** `retrieve` applies status handlers and converts the body; `exchange` gives you request and response, no handlers, response closed after your function.
4. **How do timeouts work?** Connect and read timeouts on the factory (per socket operation); a total deadline needs the library's response timeout or an external timeout.
5. **How does Boot configure the client?** `RestClient.Builder` bean with converters, `ClientHttpRequestFactory` from the classpath or `spring.http.client.factory`, `RestClientCustomizer`s, observation.
6. **Why prefer Apache HttpComponents?** Connection pooling with per-route limits, idle eviction and TTL; the simple factory has no pool and the JDK client little control.
7. **How do you map a partner's error body?** `onStatus` + `res.bodyTo(ProblemDetail.class)` or catch `RestClientResponseException.getResponseBodyAs(…)`.
8. **How do you test a client?** `@RestClientTest` with `MockRestServiceServer` bound to the builder; or WireMock over a real port ([[Testing Spring Applications]]).

## Related

### Prerequisites
- [[Argument Resolvers & Message Converters]] — the converters are shared
- [[Exception Handling & ProblemDetail]]

### Builds on this
- [[HTTP Interface Clients & API Versioning]] — declarative clients on top of `RestClient`
- [[Resilience — @Retryable & @ConcurrencyLimit]] · [[Observability — Micrometer & OpenTelemetry]]
- [[Virtual Threads in Spring Boot]] — why blocking clients are fine again
- [[Testing Spring Applications]]

### Questions it answers
- [[Spring Interview Questions]] · [[Coding Exercises — Java & Spring]] — the RestClient-with-retries exercise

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
- [ ] Which partner clients still use `RestTemplate`, and which factory (pool or no pool) do they run on?
- [ ] Is there any total-deadline guard on partner calls, or only connect/read timeouts?
