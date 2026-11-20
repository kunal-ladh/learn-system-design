---
title: "JWT Resource Server & Method Security"
type: concept
category: Spring Security
tags: [concept, spring-security, jwt, oauth2, method-security, pre-authorize]
aliases: [OAuth2 Resource Server, BearerTokenAuthenticationFilter, JwtDecoder, NimbusJwtDecoder, JwtAuthenticationConverter, "@PreAuthorize", "@EnableMethodSecurity", "@PostAuthorize", Annotation templates, "@AuthorizeReturnObject"]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[Spring Security Architecture]]", "[[Spring AOP & Proxies]]", "[[Spring Boot Testing]]", "[[Exception Handling & ProblemDetail]]", "[[Profiles, Properties & @ConfigurationProperties]]", "[[HTTP Clients — RestClient, WebClient, RestTemplate]]", "[[Spring Cache Abstraction]]"]
summary: "spring-boot-starter-oauth2-resource-server turns a bearer JWT into an Authentication in four steps — BearerTokenAuthenticationFilter extracts it, NimbusJwtDecoder checks the signature against the issuer's JWKS and the exp/nbf/iss claims, a JwtAuthenticationConverter maps claims to authorities (scope → SCOPE_, your roles claim → ROLE_), and the JwtAuthenticationToken lands in the SecurityContextHolder; from there @EnableMethodSecurity lets @PreAuthorize/@PostAuthorize SpEL on service methods, through an AOP proxy, decide per call. Validate aud, keep tokens short-lived, map authorities yourself, and remember the proxy trap."
created: 2026-11-10
updated: 2026-11-10
---

# JWT Resource Server & Method Security

> [!abstract] In one sentence
> A resource server never talks to the identity provider per request — it verifies the token's signature with the issuer's published keys (`jwk-set-uri`, cached by `kid`), checks the time and issuer claims, converts claims into `GrantedAuthority`s, and stores a `JwtAuthenticationToken` for the request; method security then wraps your beans in an AOP proxy whose interceptor evaluates `@PreAuthorize("hasRole('OPS') or #id == authentication.name")` before (and `@PostAuthorize` after) each call — so the two things to get right are the claim validation you add (`aud`, your `roles` claim) and the proxy you must not bypass.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A token signed by your issuer, not expired, with `aud: ["payments-api"]`, is sent to the ledger service. Does Spring Security's default resource-server configuration accept it? Then: `@PreAuthorize("hasRole('ADMIN')")` on `AccountService.close()`, called from `AccountService.closeAll()` in the same class — is the check evaluated?

## Definition

- **JWT** — `base64url(header).base64url(payload).base64url(signature)`. The header names the algorithm (`RS256`/`ES256` asymmetric: the issuer signs with a private key, you verify with the public one from its JWKS; `HS256` symmetric: both sides share a secret) and the key id `kid`. The payload is claims: `iss`, `sub`, `aud`, `exp`, `nbf`, `iat`, `jti`, plus whatever the issuer adds (`scope`, `roles`, tenant ids). The signature covers header and payload; it proves origin and integrity, not secrecy — a JWT is readable by anyone who holds it.
- **Resource server** — the service that accepts bearer tokens. `spring-boot-starter-oauth2-resource-server` + `http.oauth2ResourceServer(o -> o.jwt(...))` installs `BearerTokenAuthenticationFilter` (extracts the `Authorization: Bearer …` header through a `BearerTokenResolver`), `JwtAuthenticationProvider`, and a `JwtDecoder` built from `spring.security.oauth2.resourceserver.jwt.issuer-uri` (OIDC discovery → `jwks_uri`, plus an issuer validator), `jwk-set-uri`, or `public-key-location`.
- **`NimbusJwtDecoder`** — parses, verifies the signature with the JWK matching `kid` (the JWK set is cached and refreshed when an unknown `kid` arrives, so key rotation is transparent), then runs an `OAuth2TokenValidator<Jwt>` chain: `JwtTimestampValidator` (`exp`/`nbf` with a default 60-second clock skew) and `JwtIssuerValidator` when the issuer is known. **Audience is not validated unless you add a validator.** 7.0 adds a custom `JwkSource` option and a builder for `NimbusJwtEncoder` on the issuing side.
- **`JwtAuthenticationConverter`** — turns the `Jwt` into a `JwtAuthenticationToken`: principal = the `Jwt`, name = `sub`, authorities from `JwtGrantedAuthoritiesConverter` (the `scope`/`scp` claim, prefixed `SCOPE_`). A custom converter maps your own claim (`roles`) to `ROLE_…`, or reads a nested claim from an IdP such as Keycloak's `realm_access.roles`.
- **Method security** — `@EnableMethodSecurity` (`prePostEnabled = true` by default; `securedEnabled`, `jsr250Enabled` opt-in) registers AOP interceptors: `AuthorizationManagerBeforeMethodInterceptor` for `@PreAuthorize`/`@PreFilter`, `AuthorizationManagerAfterMethodInterceptor` for `@PostAuthorize`/`@PostFilter`. Expressions are SpEL with `hasRole`, `hasAuthority`, `hasAnyRole`, `authentication`, `principal`, method parameters as `#name`, the return value as `returnObject`, and beans as `@beanName.method(...)`. Since 6.3: meta-annotations with templates (`@PreAuthorize("hasRole('{role}')")` + `AnnotationTemplateExpressionDefaults`), `@AuthorizeReturnObject` (authorisation proxies around returned domain objects) and `@HandleAuthorizationDenied`.
- **Opaque tokens** — the alternative when you need revocation: `oauth2ResourceServer(o -> o.opaqueToken(...))` calls the issuer's introspection endpoint per request (7.1 adds `RestClientOpaqueTokenIntrospector`); slower, revocable, no claims parsing on your side.

## Problem solved

Session cookies do not cross services, and asking an identity provider "is this user allowed?" on every call makes the IdP the bottleneck and the single point of failure. A signed token lets each service authenticate a caller locally, with nothing but the issuer's public keys, and carry the caller's identity and coarse rights (scopes, roles) to every service it touches. Method security solves the other half: URL rules cannot express "only the owner of this account" or "only if the returned record belongs to the caller"; a SpEL check on the service method, with access to the arguments and the return value, can — and it protects the method whoever calls it (controller, listener, scheduled job), not just one HTTP route.

## How it works

```mermaid
flowchart TD
    req["Authorization: Bearer eyJ..."] --> btf["BearerTokenAuthenticationFilter<br/>BearerTokenResolver"]
    btf --> prov["JwtAuthenticationProvider"]
    prov --> dec["NimbusJwtDecoder"]
    dec --> kid{"JWK for kid cached?"}
    kid -->|"no"| jwks["fetch jwk-set-uri<br/>(cache, refresh on unknown kid)"]
    kid -->|"yes"| sig["verify signature"]
    jwks --> sig
    sig --> val["validators: exp / nbf (60 s skew),<br/>iss, your aud check"]
    val -->|"invalid"| ep["entry point -> 401<br/>WWW-Authenticate: Bearer error=invalid_token"]
    val -->|"valid Jwt"| conv["JwtAuthenticationConverter<br/>claims -> GrantedAuthority list"]
    conv --> tok["JwtAuthenticationToken in SecurityContextHolder"]
    tok --> url["AuthorizationFilter: requestMatchers rules"]
    url --> ctl["controller -> service proxy"]
    ctl --> pre["@PreAuthorize SpEL<br/>AuthorizationManager for the method"]
    pre -->|"granted"| body["method body"]
    pre -->|"denied"| ade["AccessDeniedException -> 403"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[JWT Resource Server & Method Security — How it works.excalidraw]]
> [[JWT Resource Server & Method Security — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**What the decoder trusts, and what it does not.** Signature, `exp`, `nbf` and (with `issuer-uri`) `iss` are checked for you. `aud` is yours to check — without it, any token the issuer minted for *another* API is accepted by this one, which is the first question in the predict box. The `alg` header is not trusted blindly: Nimbus only verifies with the algorithms you configured (`RS256` by default; `jwsAlgorithms(...)` to add `ES256`), so an attacker cannot downgrade to `HS256` with your public key as the "secret" or to `none`.

> [!example] The three parts of a JWT and what each one is for
> ![[JWT Resource Server & Method Security — The three parts of a JWT and what each one is for.excalidraw]]
> [[JWT Resource Server & Method Security — The three parts of a JWT and what each one is for.excalidraw|Open in Excalidraw]] — base64url-encoded, dot-separated; readable by anyone, forgeable by no one without the private key

%% excalidraw-spec
{"kind": "array", "title": "The three parts of a JWT and what each one is for", "values": ["header: alg=RS256, kid=k1, typ=JWT", "payload: iss, sub, aud, exp, nbf, iat, jti, scope, roles", "signature: RSA(private key, header.payload)"], "pointers": {"verified with JWKS[kid]": 2, "validated": 1}, "highlight": [2], "caption": "base64url-encoded, dot-separated; readable by anyone, forgeable by no one without the private key"}
%%

**From claims to authorities.** Authorities are plain strings; what matters is that the issuer's claim and your rule agree on the prefix and the case:

> [!example] Claim to authority to rule
> ![[JWT Resource Server & Method Security — Claim to authority to rule.excalidraw]]
> [[JWT Resource Server & Method Security — Claim to authority to rule.excalidraw|Open in Excalidraw]] — the default converter only knows scope/scp; everything else is a converter you write

%% excalidraw-spec
{"kind": "grid", "title": "Claim to authority to rule", "col_labels": ["", "claim in the token", "converter", "GrantedAuthority", "rule that matches"], "row_labels": ["", "scopes", "custom roles claim", "Keycloak realm roles", "tenant id"], "rows": [ ["scope: ledger:read ledger:write", "JwtGrantedAuthoritiesConverter (default)", "SCOPE_ledger:read", "hasAuthority('SCOPE_ledger:read')"], ["roles: [OPS, ADMIN]", "your converter, prefix ROLE_", "ROLE_OPS", "hasRole('OPS')"], ["realm_access.roles: [admin]", "your converter, upper-case + ROLE_", "ROLE_ADMIN", "hasRole('ADMIN')"], ["tenant: niyo-in", "not an authority: read from principal.claims", "-", "#tenant == principal.claims['tenant']"] ], "highlight": [ [1, 2], [1, 3] ], "caption": "the default converter only knows scope/scp; everything else is a converter you write"}
%%

**Method security is AOP.** `@EnableMethodSecurity` registers advisors; beans with annotated methods become proxies (JDK or CGLIB); the interceptor evaluates the expression against a `MethodSecurityExpressionRoot` holding the `Authentication` from the `SecurityContextHolder` and the invocation. Consequently the check runs only on calls that pass through the proxy: external callers yes, `this.close()` from another method of the same class no, private methods never ([[Spring AOP & Proxies]]). The `@PreAuthorize` interceptor is ordered before `@Transactional`'s, so a denied call never opens a transaction.

```mermaid
sequenceDiagram
    participant C as AccountController
    participant P as AccountService proxy
    participant I as AuthorizationManagerBeforeMethodInterceptor
    participant S as AccountService (target)
    C->>P: close(accountId)
    P->>I: invoke(MethodInvocation)
    I->>I: SpEL: hasRole('OPS') or #accountId == authentication.name
    alt granted
        I->>S: close(accountId)
        S-->>C: result (then @PostAuthorize, if any)
    else denied
        I-->>C: AccessDeniedException -> ExceptionTranslationFilter -> 403
    end
    Note over P,S: S.closeAll() calling this.close() skips P and I entirely
```

## Code

Resource-server configuration with the two things the defaults leave to you — audience validation and a roles claim:

```java
// snippet — Boot 4 / Spring Security 7 (also 6.x); properties: spring.security.oauth2.resourceserver.jwt.issuer-uri=https://auth.example.com/realms/niyo
import org.springframework.context.annotation.*;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.authority.SimpleGrantedAuthority;
import org.springframework.security.oauth2.core.*;
import org.springframework.security.oauth2.jwt.*;
import org.springframework.security.oauth2.server.resource.authentication.*;
import org.springframework.security.web.SecurityFilterChain;
import java.util.*;

@Configuration
@EnableMethodSecurity                                   // @PreAuthorize & co. do nothing without this
class ResourceServerConfig {

    @Bean
    SecurityFilterChain api(HttpSecurity http, JwtAuthenticationConverter converter) throws Exception {
        http.securityMatcher("/api/**")
            .authorizeHttpRequests(a -> a
                .requestMatchers("/api/public/**").permitAll()
                .requestMatchers("/api/ops/**").hasRole("OPS")                   // coarse rules at the URL level
                .anyRequest().hasAuthority("SCOPE_ledger:read"))
            .oauth2ResourceServer(o -> o.jwt(j -> j.jwtAuthenticationConverter(converter)))
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.STATELESS))
            .csrf(c -> c.disable());
        return http.build();
    }

    @Bean
    JwtDecoder jwtDecoder(@org.springframework.beans.factory.annotation.Value("${spring.security.oauth2.resourceserver.jwt.issuer-uri}") String issuer) {
        NimbusJwtDecoder decoder = JwtDecoders.fromIssuerLocation(issuer);        // discovery -> jwks_uri, issuer validator, timestamps
        OAuth2TokenValidator<Jwt> audience = new JwtClaimValidator<List<String>>(
            "aud", aud -> aud != null && aud.contains("ledger-api"));             // the check the defaults do not make
        decoder.setJwtValidator(new DelegatingOAuth2TokenValidator<>(JwtValidators.createDefaultWithIssuer(issuer), audience));
        return decoder;
    }

    @Bean
    JwtAuthenticationConverter jwtAuthenticationConverter() {
        JwtGrantedAuthoritiesConverter scopes = new JwtGrantedAuthoritiesConverter();   // scope -> SCOPE_x (default behaviour, kept)
        JwtAuthenticationConverter converter = new JwtAuthenticationConverter();
        converter.setJwtGrantedAuthoritiesConverter(jwt -> {
            List<GrantedAuthority> out = new ArrayList<>(scopes.convert(jwt));
            List<String> roles = jwt.getClaimAsStringList("roles");                   // your claim, your prefix
            if (roles != null) for (String r : roles) out.add(new SimpleGrantedAuthority("ROLE_" + r.toUpperCase(Locale.ROOT)));
            return out;
        });
        converter.setPrincipalClaimName("sub");
        return converter;
    }
}
```

Method security in a service: a role check, an ownership check against a method argument, a bean-backed check for anything SpEL cannot express well, and a post-check on the return value. The class is a proxy at runtime, so `closeAll` must go through the proxy (self-injection, or move `close` to another bean) for the check to apply:

```java
// snippet
import org.springframework.security.access.prepost.*;
import org.springframework.security.core.Authentication;
import org.springframework.stereotype.*;
import java.util.*;

record Account(String id, String ownerSub, String status) {}

@Component("accountGuard")
class AccountGuard {
    private final AccountRepository repo;
    AccountGuard(AccountRepository repo) { this.repo = repo; }
    public boolean owns(Authentication auth, String accountId) {
        return repo.findById(accountId).map(a -> a.ownerSub().equals(auth.getName())).orElse(false);
    }
}

@Service
class AccountService {
    private final AccountRepository repo;
    private final AccountService self;                                        // proxy-aware self reference (@Lazy to break the cycle)
    AccountService(AccountRepository repo, @org.springframework.context.annotation.Lazy AccountService self) {
        this.repo = repo; this.self = self;
    }

    @PreAuthorize("hasRole('OPS') or @accountGuard.owns(authentication, #accountId)")
    public void close(String accountId) {
        repo.updateStatus(accountId, "CLOSED");
    }

    @PostAuthorize("returnObject.ownerSub == authentication.name or hasRole('OPS')")   // decide after loading: owner or ops
    public Account get(String accountId) {
        return repo.findById(accountId).orElseThrow();
    }

    @PreAuthorize("hasRole('OPS')")
    public void closeAll(List<String> ids) {
        for (String id : ids) self.close(id);                                    // through the proxy: each close() is checked
    }

    @PreFilter("filterObject.ownerSub == authentication.name")                   // drops accounts the caller does not own
    public void archive(List<Account> accounts) { /* ... */ }
}

interface AccountRepository {
    Optional<Account> findById(String id);
    void updateStatus(String id, String status);
}
```

A meta-annotation with a template (6.3+), so the expression lives in one place:

```java
// snippet
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.security.core.annotation.AnnotationTemplateExpressionDefaults;
import org.springframework.context.annotation.Bean;
import java.lang.annotation.*;

@Retention(RetentionPolicy.RUNTIME)
@PreAuthorize("hasRole('{role}') and principal.claims['tenant'] == #tenant")
@interface TenantRole { String role(); }

class TemplateConfig {
    @Bean static AnnotationTemplateExpressionDefaults templateDefaults() { return new AnnotationTemplateExpressionDefaults(); }
}

class LimitsService {
    @TenantRole(role = "OPS")
    public void raiseLimit(String tenant, String accountId, long paise) { /* ... */ }
}
```

Testing without a real issuer — the `jwt()` post-processor fabricates an authenticated `Jwt`; the decoder is mocked so no network is touched:

```java
// snippet — @SpringBootTest + @AutoConfigureMockMvc, or @WebMvcTest with @Import(ResourceServerConfig.class)
import static org.springframework.security.test.web.servlet.request.SecurityMockMvcRequestPostProcessors.jwt;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

@org.springframework.test.context.bean.override.mockito.MockitoBean
JwtDecoder jwtDecoder;                                                           // never built from issuer-uri in tests

@Test
void opsCanReadAnyAccount() throws Exception {
    mvc.perform(get("/api/accounts/7").with(jwt()
            .jwt(j -> j.subject("ops-1").claim("roles", java.util.List.of("OPS")))
            .authorities(new SimpleGrantedAuthority("ROLE_OPS"), new SimpleGrantedAuthority("SCOPE_ledger:read"))))
       .andExpect(status().isOk());
}

@Test
void customerCannotReadOthers() throws Exception {
    mvc.perform(get("/api/accounts/7").with(jwt().jwt(j -> j.subject("cust-9")).authorities(new SimpleGrantedAuthority("SCOPE_ledger:read"))))
       .andExpect(status().isForbidden());
}
```

Issuing tokens, when your service is also the authority (an internal auth service, or service-to-service tokens): `NimbusJwtEncoder` with an RSA key, short expiry, `aud` set to the target API, and the `kid` published on a JWKS endpoint so consumers rotate without redeploys:

```java
// snippet — 7.0 adds NimbusJwtEncoder.withKeyPair(...) builders; this form works on 6.x too
import com.nimbusds.jose.jwk.*;
import com.nimbusds.jose.jwk.source.ImmutableJWKSet;
import org.springframework.security.oauth2.jwt.*;
import java.time.*;
import java.util.List;

class TokenIssuer {
    private final JwtEncoder encoder;
    TokenIssuer(RSAKey rsaKey) { this.encoder = new NimbusJwtEncoder(new ImmutableJWKSet<>(new JWKSet(rsaKey))); }

    String issue(String subject, List<String> roles) {
        Instant now = Instant.now();
        JwtClaimsSet claims = JwtClaimsSet.builder()
            .issuer("https://auth.internal").subject(subject).audience(List.of("ledger-api"))
            .issuedAt(now).expiresAt(now.plus(Duration.ofMinutes(10)))             // short-lived: revocation = expiry + refresh
            .id(java.util.UUID.randomUUID().toString())                              // jti for a denylist, if you need one
            .claim("roles", roles).build();
        return encoder.encode(JwtEncoderParameters.from(claims)).getTokenValue();
    }
}
```

## Configuration

| Property / bean | Effect |
|---|---|
| `spring.security.oauth2.resourceserver.jwt.issuer-uri` | OIDC discovery at startup (`/.well-known/openid-configuration`), issuer validation; the app fails to start if the issuer is unreachable unless you build the decoder lazily |
| `…jwt.jwk-set-uri` | JWKS only, no discovery call; combine with `…jwt.issuer-uri` for issuer validation without the startup dependency |
| `…jwt.public-key-location` | one static PEM key; no rotation |
| `…jwt.audiences` | Boot's built-in audience validator (list) — the property form of the validator above |
| `…jwt.jws-algorithms` | allowed signature algorithms (default `RS256`) |
| `…opaquetoken.introspection-uri` / `client-id` / `client-secret` | switches to introspection instead of local verification |
| `JwtDecoder` bean | replaces the auto-configured one entirely; add validators here |
| `JwtAuthenticationConverter` / `Converter<Jwt, AbstractAuthenticationToken>` bean | claim → authority mapping; Boot picks it up when you pass it to `jwt(...)` |
| `@EnableMethodSecurity(securedEnabled = true, jsr250Enabled = true)` | adds `@Secured` and `@RolesAllowed` on top of `@PreAuthorize` |
| `AnnotationTemplateExpressionDefaults` bean | enables `{placeholders}` in meta-annotation expressions |

## What changed in Spring 6 → 7

Spring Security 6 made `@EnableMethodSecurity` the replacement for `@EnableGlobalMethodSecurity` (now removed), switched method security to `AuthorizationManager`s, and added annotation templates, `@AuthorizeReturnObject` and `@HandleAuthorizationDenied` in 6.3. Spring Security 7.0 keeps the resource-server API, adds a custom `JwkSource` on `NimbusJwtDecoder` (Nimbus `JwkSourceBuilder`: caching, rate limits, outage tolerance under your control), a builder for `NimbusJwtEncoder` (EC/RSA key pair or secret), OAuth2 support for HTTP service clients (bearer tokens on `@ImportHttpServices` interfaces), type-level `@ClientRegistrationId`, `AuthorizationManager#authorize` replacing `#check` (custom managers must return an `AuthorizationResult`), and removes the OAuth2 password grant. Spring Authorization Server is now part of Spring Security proper, with PKCE on by default — relevant if you ever stand up your own issuer.

## Pitfalls

> [!warning] What goes wrong
> - **No audience check.** Any token from the shared issuer, minted for any API, is accepted. Add the `aud` validator or `…jwt.audiences`.
> - **Trusting a claim you did not map.** A `roles` claim from an external IdP is only as trustworthy as that IdP's admin console; map explicitly, upper-case, prefix, and do not grant `ROLE_ADMIN` from a claim a user can self-register.
> - **Prefix and case mismatch.** `hasRole('admin')` versus `ROLE_ADMIN`; `hasAuthority('ledger:read')` versus `SCOPE_ledger:read`. Print the authorities once in a test.
> - **Long-lived tokens with no revocation.** A JWT cannot be invalidated; use 5–15-minute access tokens with refresh tokens, or a `jti` denylist in Redis checked by a validator, or opaque tokens where immediate revocation is a requirement.
> - **`exp` in milliseconds** (issuer bug) — every token looks valid for 50,000 years; the timestamp validator only checks that the instant is in the future.
> - **JWKS outage at startup.** `issuer-uri` discovery runs when the context starts; a down IdP keeps the service from booting. Use `jwk-set-uri` + `issuer-uri`, or a lazily built decoder, and keep the Nimbus cache so a brief outage does not turn into 401s for everyone.
> - **Self-invocation and private methods**: `@PreAuthorize` never runs ([[Spring AOP & Proxies]]). Also no check on `final` methods with CGLIB proxies.
> - **`@PostAuthorize` after side effects**: the method already ran; use it only on pure reads. `@PostFilter` on large lists loads everything then filters in memory — push the predicate into the query.
> - **`@PreAuthorize` SpEL typos** (`principal.claim['x']`, `authentication.nme`) fail at runtime on the first call, not at startup; cover every annotated method with a test.
> - **Tokens in URLs or logs.** Query-string bearer tokens land in access logs and referrers; `BearerTokenResolver` ignores them by default — keep it that way, and redact `Authorization` in request logging.
> - **Where the client stores the token** is not your concern as the resource server, but it decides the threat model: `localStorage` is readable by XSS; an `HttpOnly` cookie needs CSRF protection again.

## How it shows up at work

- **Customer-facing services** accept the mobile app's access token: issuer validation from `issuer-uri`, an `aud` validator per service, a converter that turns the IdP's `roles` into `ROLE_` authorities and keeps `scope` as `SCOPE_`, 10-minute access tokens with refresh handled by the auth service, `ProblemDetail` bodies for 401/403.
- **Service-to-service calls** use client-credentials tokens (the caller's `RestClient` attaches a bearer token obtained from the auth service, cached until near expiry — see [[HTTP Clients — RestClient, WebClient, RestTemplate]]); the callee treats `sub = service name` and a `SCOPE_internal` authority, with `@PreAuthorize("hasAuthority('SCOPE_internal')")` on the handful of internal endpoints.
- **Dual authentication on an internal tool**: operators log in through the IdP (JWT) while a legacy integration sends an API key — two chains in the same app ([[Spring Security Architecture]]) and method security rules that accept either authority (`hasAnyAuthority('ROLE_OPS', 'ROLE_PARTNER')`), so the service layer does not care which door the caller used.
- **Maker-checker** on a risk engine: `@PreAuthorize("hasRole('MAKER')")` on `propose`, `@PreAuthorize("hasRole('CHECKER') and #proposal.makerSub != authentication.name")` on `approve` — the rule that the checker is not the maker is a method-security expression, not an `if` buried in the service.

## Interview questions

1. **How does a resource server validate a JWT without calling the identity provider?** It fetches the issuer's JWKS (public keys) once, caches them by `kid`, verifies the signature locally, and checks `exp`/`nbf`/`iss` (and `aud`, if configured). Only key rotation (an unknown `kid`) triggers a refetch.
2. **What does Spring Security validate by default, and what is left to you?** Signature, timestamps (60-second skew) and, with `issuer-uri`, the issuer. Audience and any custom claims are yours (`JwtClaimValidator`, `…jwt.audiences`).
3. **Where do authorities come from?** `JwtAuthenticationConverter` → `JwtGrantedAuthoritiesConverter`: the `scope`/`scp` claim with the `SCOPE_` prefix. Anything else — a `roles` claim, nested Keycloak roles — needs a custom converter, usually adding `ROLE_`.
4. **JWT versus opaque token?** JWT: stateless, fast, no revocation except expiry. Opaque: introspection per request (cacheable), revocable immediately, the IdP sees all traffic. Short-lived JWT + refresh is the usual compromise; opaque where revocation is a hard requirement.
5. **How does `@PreAuthorize` work and when does it not?** An AOP interceptor on the bean's proxy evaluates the SpEL against the `SecurityContextHolder` and the method arguments before invoking the target. It does not run on self-invocation, private or final methods, or without `@EnableMethodSecurity`.
6. **`@PreAuthorize` versus `authorizeHttpRequests` — where does each rule belong?** URL rules for coarse, route-level access (public, authenticated, role per area); method rules for data-dependent decisions (ownership, maker ≠ checker) and for code paths reachable from non-HTTP callers.
7. **How do you test a secured endpoint without the issuer?** Mock the `JwtDecoder` bean and use `SecurityMockMvcRequestPostProcessors.jwt()` (or `@WithMockUser` for role-only checks) to inject an `Authentication`; assert 200/403 per rule.
8. **How do you revoke a JWT?** You do not; you let it expire. Mitigations: short expiry plus refresh tokens, a `jti` denylist checked by a custom validator (with the Redis dependency that implies), or switch that use case to opaque tokens.

## Related

### Prerequisites
- [[Spring Security Architecture]] — the filter chain the bearer filter lives in, the entry point, `SecurityContextHolder`
- [[Spring AOP & Proxies]] — why method security needs the proxy and what self-invocation breaks

### Builds on this
- [[Spring Boot Testing]] — `jwt()`, `@WithMockUser`, importing the security config into test slices
- [[Exception Handling & ProblemDetail]] — 401/403 as `ProblemDetail`
- [[HTTP Clients — RestClient, WebClient, RestTemplate]] — attaching client-credentials tokens on outbound calls
- [[Spring Cache Abstraction]] — caching introspection results or a `jti` denylist lookup
- [[Profiles, Properties & @ConfigurationProperties]] — per-environment issuer and audience settings

### Questions it answers
- [[Spring Interview Questions]] — the Security block
- [[Coding Exercises — Java & Spring]] — the resource-server exercise

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed. Start by naming the four components between the `Authorization` header and `@PreAuthorize`.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the token path from header to `JwtAuthenticationToken` on a whiteboard
- [ ] I can name when NOT to use JWTs (immediate revocation, very large claims, tokens that must stay secret)
- [ ] I have written the audience validator, a roles converter and one `@PreAuthorize` test from memory
- [ ] I can explain maker-checker as a method-security expression to a colleague

## Open questions
- [ ] Which of our services validate `aud`? Grep for `JwtClaimValidator` and `audiences`; list the ones that accept any token from the issuer.
- [ ] What is the actual clock skew between our pods and the IdP, and has the 60-second default ever caused a 401 storm after an NTP drift?
- [ ] Try `@AuthorizeReturnObject` on the `Account` read model: what does the proxy look like, and what happens with records?

Sources: https://docs.spring.io/spring-security/reference/servlet/oauth2/resource-server/jwt.html · https://docs.spring.io/spring-security/reference/servlet/authorization/method-security.html · https://docs.spring.io/spring-security/reference/7.0/whats-new.html · https://docs.spring.io/spring-boot/reference/web/spring-security.html#web.security.oauth2.server · https://datatracker.ietf.org/doc/html/rfc7519
