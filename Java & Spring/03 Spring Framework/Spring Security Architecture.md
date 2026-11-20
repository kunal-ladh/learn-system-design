---
title: "Spring Security Architecture"
type: concept
category: Spring Security
tags: [concept, spring-security, filter-chain, authentication, authorization]
aliases: [SecurityFilterChain, FilterChainProxy, DelegatingFilterProxy, SecurityContextHolder, AuthenticationManager, ProviderManager, ExceptionTranslationFilter, AuthorizationFilter, Spring Security 7]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[JWT Resource Server & Method Security]]", "[[Spring MVC Request Lifecycle]]", "[[Spring AOP & Proxies]]", "[[Exception Handling & ProblemDetail]]", "[[How Auto-Configuration Works]]", "[[Spring Boot Testing]]", "[[Scheduling & @Async]]", "[[Spring Boot 3 to 4 Migration]]"]
summary: "Spring Security is one servlet filter (DelegatingFilterProxy → FilterChainProxy) that picks the first SecurityFilterChain whose matcher fits the request and runs its ordered filters: context loading, CSRF/CORS/headers, an authentication filter that hands credentials to an AuthenticationManager (ProviderManager → providers → UserDetailsService + PasswordEncoder, or a JwtDecoder), ExceptionTranslationFilter turning failures into 401/403, and AuthorizationFilter asking an AuthorizationManager built from authorizeHttpRequests. The result lives in SecurityContextHolder (a ThreadLocal) for the request. Spring Security 7 (Boot 4) removed the old DSL, and(), authorizeRequests and the Ant/Mvc matchers — only the lambda DSL and PathPatternRequestMatcher remain."
created: 2026-11-10
updated: 2026-11-10
---

# Spring Security Architecture

> [!abstract] In one sentence
> Every request passes through `FilterChainProxy`, which selects one `SecurityFilterChain` by request matcher and runs its filters in a fixed order — load the `SecurityContext`, apply CSRF/CORS/headers, authenticate (filter → `AuthenticationManager` → `AuthenticationProvider`s), translate `AuthenticationException`/`AccessDeniedException` into 401/403, and finally authorise through an `AuthorizationManager` — leaving the `Authentication` in a `ThreadLocal` (`SecurityContextHolder`) that controllers, `@PreAuthorize` and your services read; everything you configure with `http.…` is just a different arrangement of those filters.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A request hits `GET /api/accounts/7` with no credentials on a stateless API. Name the filter that notices there is no `Authentication`, the filter that decides the response must be 401 rather than 403, and the component that writes the `WWW-Authenticate` header. Then: you add a `@Component` class extending `OncePerRequestFilter` and also call `http.addFilterBefore(myFilter, …)` — how many times does it run per request?

## Definition

- **`DelegatingFilterProxy`** — a plain servlet `Filter` registered with the container (Boot does it in `SecurityFilterAutoConfiguration`, at order `spring.security.filter.order`, default `-100`) that delegates to the Spring bean named `springSecurityFilterChain`, a **`FilterChainProxy`**. That proxy holds an ordered list of **`SecurityFilterChain`** beans, each with a `RequestMatcher` (`securityMatcher(...)`) and its own filter list; the *first* chain whose matcher accepts the request runs, the others are ignored. Chains are ordered with `@Order`; a chain without `securityMatcher` matches everything, so it must be last.
- **The filters in a chain**, in order (Spring Security 6/7 defaults): `DisableEncodeUrlFilter`, `WebAsyncManagerIntegrationFilter`, `SecurityContextHolderFilter` (loads the context from the `SecurityContextRepository`, lazily), `HeaderWriterFilter`, `CorsFilter`, `CsrfFilter`, `LogoutFilter`, the authentication filters you enabled (`UsernamePasswordAuthenticationFilter` for form login, `BasicAuthenticationFilter`, `BearerTokenAuthenticationFilter` for OAuth2 resource server, `OAuth2LoginAuthenticationFilter`, your own), `RequestCacheAwareFilter`, `SecurityContextHolderAwareRequestFilter`, `AnonymousAuthenticationFilter`, `ExceptionTranslationFilter`, `AuthorizationFilter`. `@EnableWebSecurity(debug = true)` prints the list per request.
- **`SecurityContextHolder`** — holds the `SecurityContext` (and its `Authentication`) for the current thread via a `SecurityContextHolderStrategy` (`MODE_THREADLOCAL` default, `MODE_INHERITABLETHREADLOCAL`, `MODE_GLOBAL`). Since 5.8/6 the strategy is injectable, and saving the context back to the repository is explicit (`requireExplicitSave`): a filter that authenticates must call `securityContextRepository.saveContext(...)` if it wants the session to remember it.
- **`Authentication`** — principal, credentials, `Collection<GrantedAuthority>`, `isAuthenticated()`, details. Before authentication it is a request token (`UsernamePasswordAuthenticationToken.unauthenticated(...)`, `BearerTokenAuthenticationToken`); after, a fully populated one (`UsernamePasswordAuthenticationToken.authenticated(...)`, `JwtAuthenticationToken`). `AnonymousAuthenticationToken` is what unauthenticated requests carry after `AnonymousAuthenticationFilter`, which is why "`getAuthentication() != null`" never means "logged in".
- **`AuthenticationManager`** → **`ProviderManager`** → list of **`AuthenticationProvider`**s, each answering `supports(Class)` and `authenticate(...)`: `DaoAuthenticationProvider` (`UserDetailsService` + `PasswordEncoder`), `JwtAuthenticationProvider` (`JwtDecoder` + `JwtAuthenticationConverter`), `OpaqueTokenAuthenticationProvider`, LDAP, your own. The first provider that supports the token and returns non-null wins; a parent manager is consulted when none does.
- **`AuthorizationManager<T>`** — `authorize(Supplier<Authentication>, T)` returns an `AuthorizationResult` (7.0 removed the older `check`). `authorizeHttpRequests` builds a `RequestMatcherDelegatingAuthorizationManager` used by `AuthorizationFilter`; method security builds `AuthorizationManager<MethodInvocation>` for `@PreAuthorize`. `GrantedAuthority` strings follow the `ROLE_` convention: `hasRole("ADMIN")` means the authority `ROLE_ADMIN`; `hasAuthority("SCOPE_ledger:read")` is literal.
- **`ExceptionTranslationFilter`** — catches `AuthenticationException` (→ `AuthenticationEntryPoint`: 401 with `WWW-Authenticate`, or a redirect to the login page) and `AccessDeniedException` (→ `AccessDeniedHandler`: 403, unless the user is anonymous, in which case it starts authentication instead). It only sees exceptions thrown by filters *after* it in the chain.
- **`PasswordEncoder`** — `DelegatingPasswordEncoder` from `PasswordEncoderFactories.createDelegatingPasswordEncoder()`: hashes are prefixed `{bcrypt}`, `{argon2}`, `{scrypt}`, `{pbkdf2}`, so the algorithm can be rotated per user. 7.0 adds Password4j-backed encoders (`BcryptPassword4jPasswordEncoder`, `Argon2Password4jPasswordEncoder`, …).

## Problem solved

Authentication and authorisation cut across every endpoint, so putting them in controllers means duplicated, inconsistent and forgettable checks. A filter chain in front of the `DispatcherServlet` gives one place where the request is identified and accepted or rejected before any controller code runs, one `ThreadLocal` from which any layer can read "who is calling", and a declarative language (`requestMatchers(...).hasRole(...)`, `@PreAuthorize`) for the rules — while the mechanics (session fixation, CSRF tokens, security headers, password hashing, token validation) come from the framework and get patched with it.

## How it works

```mermaid
flowchart TD
    req["HTTP request"] --> dfp["DelegatingFilterProxy<br/>(servlet filter)"]
    dfp --> fcp["FilterChainProxy"]
    fcp --> pick{"first SecurityFilterChain<br/>whose matcher accepts?"}
    pick -->|"/actuator/** chain"| act["basic auth chain"]
    pick -->|"/api/** chain"| ctx["SecurityContextHolderFilter<br/>load context lazily"]
    ctx --> hdr["HeaderWriterFilter, CorsFilter, CsrfFilter"]
    hdr --> auth["authentication filter<br/>e.g. BearerTokenAuthenticationFilter"]
    auth -->|"credentials present"| am["AuthenticationManager<br/>ProviderManager -> providers"]
    am -->|"success: Authentication in SecurityContextHolder"| anon["AnonymousAuthenticationFilter<br/>(skipped: already authenticated)"]
    am -->|"failure"| ep["AuthenticationEntryPoint -> 401"]
    auth -->|"no credentials"| anon2["AnonymousAuthenticationFilter<br/>anonymous token"]
    anon --> etf["ExceptionTranslationFilter"]
    anon2 --> etf
    etf --> az["AuthorizationFilter<br/>AuthorizationManager.authorize"]
    az -->|"granted"| ds["DispatcherServlet -> controller"]
    az -->|"denied, anonymous"| ep
    az -->|"denied, authenticated"| adh["AccessDeniedHandler -> 403"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Security Architecture — How it works.excalidraw]]
> [[Spring Security Architecture — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Authentication, in sequence.** The authentication filter extracts credentials and builds an unauthenticated token; the manager delegates to the first provider that supports it; the provider verifies (hash compare, signature + claims check) and returns an authenticated token with authorities; the filter stores it in the `SecurityContextHolder` and, for session-based chains, saves it through the `SecurityContextRepository`; later filters and the controller read it.

```mermaid
sequenceDiagram
    participant F as BasicAuthenticationFilter
    participant PM as ProviderManager
    participant P as DaoAuthenticationProvider
    participant U as UserDetailsService
    participant E as PasswordEncoder
    participant H as SecurityContextHolder
    F->>PM: authenticate(unauthenticated token)
    PM->>P: supports(token.getClass())? authenticate(token)
    P->>U: loadUserByUsername(name)
    U-->>P: UserDetails (hash, authorities, flags)
    P->>E: matches(rawPassword, hash)
    E-->>P: true
    P-->>PM: authenticated token + authorities
    PM-->>F: Authentication
    F->>H: setContext(context) and repository.saveContext(...)
    Note over F,H: failure: AuthenticationException -> entry point (401). On success the credentials are erased from the token
```

**Boot's part.** With `spring-boot-starter-security` on the class path and no `SecurityFilterChain` bean of your own, `SpringBootWebSecurityConfiguration` installs a default chain — every request authenticated, form login and HTTP Basic — and `UserDetailsServiceAutoConfiguration` creates one user (`user`, random password printed at startup, overridable with `spring.security.user.name`/`password`) unless you define a `UserDetailsService`, `AuthenticationManager` or `AuthenticationProvider` (or, in Boot 3.x+, resource-server JWT/opaque-token properties). Define one `SecurityFilterChain` bean and all of that backs off, except the servlet-filter registration, which is what you want. Method security is **not** enabled by default: `@PreAuthorize` does nothing until `@EnableMethodSecurity` is present ([[JWT Resource Server & Method Security]]).

## Code

Two chains — a basic-auth chain for actuator (probes stay unauthenticated, the rest needs the ops user) and a stateless API chain — plus the beans around them. All of this needs Spring Security on the class path:

```java
// snippet — Spring Security 7 / Boot 4; also compiles on 6.x
import org.springframework.context.annotation.*;
import org.springframework.core.annotation.Order;
import org.springframework.http.HttpMethod;
import org.springframework.security.config.Customizer;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.userdetails.*;
import org.springframework.security.crypto.factory.PasswordEncoderFactories;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.provisioning.InMemoryUserDetailsManager;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.HttpStatusEntryPoint;
import org.springframework.http.HttpStatus;

@Configuration
class SecurityConfig {

    @Bean @Order(1)
    SecurityFilterChain actuatorChain(HttpSecurity http) throws Exception {
        http.securityMatcher("/actuator/**")                                   // without this the chain would match everything
            .authorizeHttpRequests(a -> a
                .requestMatchers("/actuator/health/**", "/actuator/info").permitAll()   // kubelet probes
                .anyRequest().hasRole("OPS"))
            .httpBasic(Customizer.withDefaults())
            .csrf(c -> c.disable())                                            // no browser session here
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS));
        return http.build();
    }

    @Bean @Order(2)
    SecurityFilterChain apiChain(HttpSecurity http, ApiKeyFilter apiKeyFilter) throws Exception {
        http.securityMatcher("/api/**")
            .authorizeHttpRequests(a -> a
                .requestMatchers(HttpMethod.GET, "/api/public/**").permitAll()
                .requestMatchers("/api/admin/**").hasRole("ADMIN")
                .anyRequest().authenticated())
            .oauth2ResourceServer(o -> o.jwt(Customizer.withDefaults()))      // BearerTokenAuthenticationFilter + JwtAuthenticationProvider
            .addFilterBefore(apiKeyFilter, org.springframework.security.oauth2.server.resource.web.authentication.BearerTokenAuthenticationFilter.class)
            .exceptionHandling(e -> e.authenticationEntryPoint(new HttpStatusEntryPoint(HttpStatus.UNAUTHORIZED)))
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .csrf(c -> c.disable())                                            // stateless bearer tokens: no CSRF surface
            .cors(Customizer.withDefaults());                                  // uses the CorsConfigurationSource bean
        return http.build();
    }

    @Bean
    PasswordEncoder passwordEncoder() {
        return PasswordEncoderFactories.createDelegatingPasswordEncoder();      // {bcrypt} by default, upgradeable per user
    }

    @Bean
    UserDetailsService opsUsers(PasswordEncoder encoder) {                      // replaces Boot's generated user
        return new InMemoryUserDetailsManager(
            User.withUsername("ops").password(encoder.encode("change-me")).roles("OPS").build());
    }
}
```

A custom filter that authenticates partner calls by API key and hands the result to the context — note that it is *not* a `@Component` (that would register it with the servlet container as well and run it twice), it clears the context on failure, and it never saves to a session:

```java
// snippet
import jakarta.servlet.*;
import jakarta.servlet.http.*;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.authority.AuthorityUtils;
import org.springframework.security.core.context.*;
import org.springframework.web.filter.OncePerRequestFilter;
import java.io.IOException;

class ApiKeyFilter extends OncePerRequestFilter {
    private final PartnerKeys keys;                                   // your lookup: key hash -> partner id + roles
    private final SecurityContextHolderStrategy strategy = SecurityContextHolder.getContextHolderStrategy();

    ApiKeyFilter(PartnerKeys keys) { this.keys = keys; }

    @Override
    protected void doFilterInternal(HttpServletRequest req, HttpServletResponse res, FilterChain chain)
            throws ServletException, IOException {
        String key = req.getHeader("X-Api-Key");
        if (key != null) {
            var partner = keys.lookup(key);                           // constant-time compare of a hash, never the raw key
            if (partner == null) { res.sendError(401); return; }      // before ExceptionTranslationFilter: respond yourself
            var auth = UsernamePasswordAuthenticationToken.authenticated(
                partner.id(), null, AuthorityUtils.createAuthorityList("ROLE_PARTNER"));
            SecurityContext ctx = strategy.createEmptyContext();
            ctx.setAuthentication(auth);
            strategy.setContext(ctx);                                 // stateless: no SecurityContextRepository.saveContext
        }
        chain.doFilter(req, res);
    }
}

record Partner(String id) {}
interface PartnerKeys { Partner lookup(String rawKey); }
```

Reading the caller downstream, and keeping it across threads — the `ThreadLocal` does not follow work into `@Async` methods or executor tasks unless the executor is wrapped:

```java
// snippet
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.core.annotation.AuthenticationPrincipal;
import org.springframework.security.concurrent.DelegatingSecurityContextExecutorService;
import org.springframework.security.oauth2.jwt.Jwt;
import org.springframework.web.bind.annotation.*;
import java.util.concurrent.*;

@RestController
class MeController {
    @GetMapping("/api/me")
    String me(@AuthenticationPrincipal Jwt jwt, Authentication authentication) {   // both resolved from the SecurityContextHolder
        return jwt.getSubject() + " " + authentication.getAuthorities();
    }
}

class AuditService {
    private final ExecutorService pool =
        new DelegatingSecurityContextExecutorService(Executors.newVirtualThreadPerTaskExecutor());   // copies the context per task

    void audit(String action) {
        pool.submit(() -> {
            Authentication caller = SecurityContextHolder.getContext().getAuthentication();          // present thanks to the wrapper
            System.out.println(caller.getName() + " " + action);
        });
    }
}
```

## Configuration

| Property / bean | What it does |
|---|---|
| `spring.security.filter.order` (`-100`), `spring.security.filter.dispatcher-types` | where `DelegatingFilterProxy` sits among servlet filters and for which dispatches (REQUEST, ERROR, ASYNC, …) it runs |
| `spring.security.user.name` / `.password` / `.roles` | the generated single user — only until you define a `UserDetailsService` |
| `spring.security.oauth2.resourceserver.jwt.issuer-uri` / `.jwk-set-uri` / `.public-key-location` | builds the `JwtDecoder` for the resource server ([[JWT Resource Server & Method Security]]) |
| `SecurityFilterChain` beans with `securityMatcher` + `@Order` | the chains; first match wins |
| `CorsConfigurationSource` bean | consumed by `http.cors(withDefaults())`; Spring MVC's `@CrossOrigin` runs too late for preflight on protected URLs |
| `AuthenticationEntryPoint`, `AccessDeniedHandler` | the 401/403 bodies — return `ProblemDetail` JSON for APIs ([[Exception Handling & ProblemDetail]]) |
| `SecurityContextHolderStrategy` | inject it instead of the static holder when you write filters; `MODE_INHERITABLETHREADLOCAL` only as a last resort |
| `@EnableWebSecurity(debug = true)` | logs the chain and the filters per request — never in production |

## What changed in Spring 6 → 7

Spring Security 6 (Boot 3) already removed `WebSecurityConfigurerAdapter`, made `authorizeHttpRequests` + `AuthorizationManager` the model, moved CSRF to `XorCsrfTokenRequestAttributeHandler` (BREACH protection) and `requireExplicitSave`, and deprecated the chained DSL. Spring Security 7.0 (GA November 2025, shipped by Boot 4.0; 7.1 is current) finishes the job: `and()` and the non-lambda DSL are gone, `authorizeRequests` is gone, `AntPathRequestMatcher` and `MvcRequestMatcher` are removed in favour of `PathPatternRequestMatcher` (`requestMatchers("/api/**")` builds them; patterns must be absolute and `**` only at the end), `AuthorizationManager#check` is replaced by `#authorize`, the legacy access API (`AccessDecisionManager`, voters) moved to a separate `spring-security-access` module, the OAuth2 password grant is removed, and OpenSAML 4 support is dropped. New: multi-factor authentication support with `AuthorizationManagerFactory` and `AllAuthoritiesAuthorizationManager`, `http.csrf(c -> c.spa())` for single-page apps, Password4j encoders, `Authentication.Builder`, custom `JwkSource` for `NimbusJwtDecoder` and a `NimbusJwtEncoder` builder, and Spring Authorization Server and the Kerberos extension folded into the main project (PKCE on by default in the authorization server). Migration mechanics: upgrade to 6.5 first for the deprecation warnings, then the `UpgradeSpringSecurity_7_0` OpenRewrite recipe handles the DSL and matcher rewrites ([[Spring Boot 3 to 4 Migration]]).

## Pitfalls

> [!warning] What goes wrong
> - A chain without `securityMatcher` ordered first swallows every request; the API chain after it never runs. Order chains from most to least specific and give every non-final chain a matcher.
> - A filter declared as a `@Component` **and** added with `addFilterBefore` runs twice (Boot registers every `Filter` bean with the container). Either keep it a plain object, or register a `FilterRegistrationBean` with `setEnabled(false)`.
> - `hasRole("ROLE_ADMIN")` — the prefix is added for you; the check becomes `ROLE_ROLE_ADMIN`. `hasAuthority` takes the literal string.
> - Treating `getAuthentication() != null` or `isAuthenticated()` as "logged in": anonymous requests carry an `AnonymousAuthenticationToken` whose `isAuthenticated()` is `true`. Use the authorisation rules, or check `instanceof AnonymousAuthenticationToken`.
> - Exceptions thrown by filters placed *before* `ExceptionTranslationFilter` (yours, CORS, CSRF) do not become 401/403 — they surface as 500 unless the filter writes the response itself.
> - Stateless APIs without `SessionCreationPolicy.STATELESS`: a session is created, `JSESSIONID` cookies appear, and the context is saved per request. Also set it when every request carries a token so `SecurityContextHolderFilter` has nothing to load.
> - CSRF disabled on a session-based browser app "because it broke the SPA": use `csrf.spa()` (7.0) or `CookieCsrfTokenRepository.withHttpOnlyFalse()` + the `XorCsrfTokenRequestAttributeHandler`, and send the `X-XSRF-TOKEN` header.
> - Manually authenticating in a session-based chain and wondering why the next request is anonymous: since 6, save explicitly with `SecurityContextRepository.saveContext`.
> - `@Async`, `CompletableFuture.supplyAsync`, scheduled jobs and Kafka listeners have an empty context. Wrap executors (`DelegatingSecurityContextExecutor`), pass the identity explicitly, or treat those as system calls with their own principal.
> - `@PreAuthorize` silently ignored: no `@EnableMethodSecurity`, or self-invocation through `this` ([[Spring AOP & Proxies]]).
> - `User.withDefaultPasswordEncoder()` and `NoOpPasswordEncoder` outside tests; a `PasswordEncoder` bean missing while `DaoAuthenticationProvider` is in play gives `There is no PasswordEncoder mapped for the id "null"`.
> - `@WebMvcTest` applies security auto-configuration but not your `SecurityFilterChain` unless you `@Import` the config — tests pass with rules you never wrote ([[Spring Boot Testing]]).

## How it shows up at work

- **The customer service** is the stateless shape above: a JWT resource-server chain for `/api/**`, a basic-auth chain for actuator where `/actuator/health/**` is `permitAll` for the kubelet, `CorsConfigurationSource` for the web app's origins, and `ProblemDetail` bodies from the entry point and access-denied handler so the mobile client can parse 401 and 403 the same way as other errors.
- **Partner callbacks** (NSDL S2S, payment gateways) arrive with an API key or a signature, not a JWT: a `OncePerRequestFilter` before the bearer filter authenticates them with a `ROLE_PARTNER` authority, and the `requestMatchers("/api/callbacks/**").hasRole("PARTNER")` line keeps a valid customer token from calling a callback URL.
- **Security remediation.** Pen-test findings about headers (HSTS, `X-Content-Type-Options`, frame options), verbose 401 bodies and missing rate limits map to `HeaderWriterFilter` defaults, the entry point, and a filter in the chain — most "remediation" is enabling what the chain already offers rather than writing code.
- **Debugging a 403.** Turn on `logging.level.org.springframework.security=DEBUG` for one request: it prints which chain matched, the authentication result and which `requestMatchers` rule denied — faster than reading the config.

## Interview questions

1. **Walk a request through Spring Security.** `DelegatingFilterProxy` → `FilterChainProxy` picks the first `SecurityFilterChain` by matcher → `SecurityContextHolderFilter` loads any saved context → headers/CORS/CSRF → the authentication filter builds a token and calls `AuthenticationManager` (`ProviderManager` → provider) → result stored in `SecurityContextHolder` → `ExceptionTranslationFilter` wraps the rest → `AuthorizationFilter` asks the `AuthorizationManager` → controller.
2. **Difference between `AuthenticationManager`, `ProviderManager` and `AuthenticationProvider`?** Interface, its default implementation, and the pluggable strategy per credential type; `ProviderManager` iterates providers that `supports` the token and falls back to a parent manager.
3. **401 versus 403 — who decides?** `ExceptionTranslationFilter`: `AuthenticationException` or `AccessDeniedException` for an anonymous user → `AuthenticationEntryPoint` (401); `AccessDeniedException` for an authenticated user → `AccessDeniedHandler` (403).
4. **Why is `SecurityContextHolder` a `ThreadLocal`, and when does that bite?** Request-scoped identity without passing it through every signature; it bites on thread hops (`@Async`, executors, reactive, message listeners) where the context is empty unless propagated.
5. **How do you run two different security models in one app?** Two `SecurityFilterChain` beans with `securityMatcher` and `@Order`: for example basic auth for `/actuator/**` and JWT for `/api/**`.
6. **What changed in Spring Security 7?** Lambda DSL only (`and()` removed), `authorizeRequests` removed, `PathPatternRequestMatcher` replaces Ant/Mvc matchers, `AuthorizationManager#authorize` replaces `check`, legacy access API moved out, password grant removed; new MFA support, `csrf.spa()`, Password4j encoders, authorization server merged in.
7. **Where does CSRF protection belong and where not?** Session-cookie-authenticated browser apps need it (the browser attaches cookies automatically); stateless bearer-token APIs do not, because the attacker's site cannot attach the token.
8. **How would you authenticate a partner with an API key?** A `OncePerRequestFilter` before the bearer filter that looks up the key (hashed, constant-time compare), sets an authenticated token with a partner authority into the `SecurityContextHolderStrategy`, and lets `authorizeHttpRequests` restrict the callback URLs to that authority.

## Related

### Prerequisites
- [[Spring MVC Request Lifecycle]] — where the security filter runs relative to `DispatcherServlet`
- [[How Auto-Configuration Works]] — why your `SecurityFilterChain` bean switches Boot's default chain off
- [[Spring AOP & Proxies]] — method security is an AOP interceptor with the usual self-invocation trap

### Builds on this
- [[JWT Resource Server & Method Security]] — the bearer-token chain, `JwtDecoder`, authorities from claims, `@PreAuthorize`
- [[Exception Handling & ProblemDetail]] — consistent 401/403 bodies
- [[Scheduling & @Async]] — context propagation across threads
- [[Spring Boot Testing]] — `@WithMockUser`, `jwt()` request post-processors, importing the security config into slices
- [[Spring Boot 3 to 4 Migration]] — the Security 6 → 7 steps and the OpenRewrite recipe

### Questions it answers
- [[Spring Interview Questions]] — the Security block
- [[Coding Exercises — Java & Spring]] — the custom filter and resource-server exercises

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed. Start by listing the filters in order for a stateless JWT chain.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the filter chain and the authentication sequence on a whiteboard
- [ ] I can name when NOT to use a `ThreadLocal` context (thread hops) and what to do instead
- [ ] I have written a two-chain configuration and a custom filter from memory
- [ ] I can explain the Security 6 → 7 changes to a colleague in two minutes

## Open questions
- [ ] Run one request through the customer service with `@EnableWebSecurity(debug = true)` locally and write down the exact filter list for the `/api/**` chain.
- [ ] Which of our filters are `@Component`s *and* added to the chain? Check for double execution with a counter.
- [ ] What does `csrf.spa()` configure, concretely, compared with the 6.x cookie-repository recipe?

Sources: https://docs.spring.io/spring-security/reference/servlet/architecture.html · https://docs.spring.io/spring-security/reference/7.0/whats-new.html · https://docs.spring.io/spring-security/reference/whats-new.html · https://github.com/spring-projects/spring-boot/wiki/Spring-Boot-4.0-Release-Notes · https://docs.spring.io/spring-boot/reference/web/spring-security.html
