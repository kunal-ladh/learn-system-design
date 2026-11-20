---
title: Dual-Auth System for Inventory Manager
type: story
project: Inventory Manager
period: "Jan 2026 – Mar 2026"
themes: [Security & Compliance, Technical Trade-offs, Ownership]
verified: false
tags: [story, security-compliance, technical-trade-offs, ownership]
aliases: [Dual auth story, BHAR-574 story, Custom Spring Security story, JWT plus S2S auth]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Ledger Service Java 8 to 17 Migration]]", "[[Facets Cloud Migration of Agent Onboarding]]", "[[Security Remediation Waves]]", "[[Security & Compliance]]", "[[Technical Trade-offs]]"]
summary: "Kunal's security-design story: for the inventory manager's move to Facets he built the service's authentication layer on Spring Security — 19 files and 1,400+ lines: a filter, a custom provider that accepts both user JWTs (JWT-Visionary) and service-to-service calls, a JWT claims package, role mapping with the ROLE_ prefix, and a downstream-context filter that carries the caller's identity to other services — then rolled it out with Kafka workers disabled in production until the new identity path was validated."
created: 2026-11-19
updated: 2026-11-20
---

# Dual-Auth System for Inventory Manager

> [!abstract] Headline result
> I designed and built the inventory manager's authentication layer on Spring Security — 19 new files, 1,400+ lines — so that one filter chain authenticates both user requests carrying JWT-Visionary tokens and service-to-service calls, maps permissions to roles, and propagates the caller's identity downstream; it went to production with the Facets migration, with the Kafka workers held back until the new identity path was proven.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The piece of security design I am proudest of is a small one: one authentication path for two kinds of caller — a person with a JWT and another service — so that every request ends up as the same kind of principal with explicit authorities."

## Situation

The inventory manager tracks card kits for the Bharat programme: asset transfers between hubs and agents, partner-agent kit requests, damage and loss marking, Excel reports. It is called by two kinds of client — back-office and agent users, whose requests carry a JWT issued by the platform's identity service (JWT-Visionary), and other backend services, which call it server to server. In early 2026 the service was moving to Facets Cloud (BHAR-574) at the same time as the platform's auth and IAM domains were changing, so the old way of trusting callers had to be replaced, not ported. Getting it wrong in one direction locks out agents in the field; in the other it lets an unauthenticated caller move card inventory.

## Task

I owned the authentication and authorisation layer of the service — design, implementation, tests, and the production roll-out — as part of owning the Facets migration for it (about fifty commits between late January and early March 2026).

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Chose one chain with two credential types over two parallel mechanisms.** A single `AuthenticationFilter` extracts the credential; a custom `NiyoAuthenticationProvider` validates either a JWT-Visionary token or an S2S call; both produce the same `AuthenticationToken` with a `CurrentUser` and authorities. Rejected alternative: a separate path (or a network-only trust rule) for internal calls — it is how "internal" endpoints end up unauthenticated.
2. **Wrote the JWT handling as a small, testable package** — `Claims`, `JwtClaims`, `JwtMap`, `ClaimsMutator` — and a `SecurityUtils` class, so claim extraction lives in one place: user login from the token subject, user id from the email claim, authorities from the token.
3. **Mapped permissions to Spring roles explicitly**: authorities taken from the JWT get the `ROLE_` prefix so `hasRole`-style checks on the resources behave predictably (a missing prefix makes role checks fail closed, which is the safe direction to be wrong in).
4. **Propagated identity downstream** with a `DownstreamContextFilter`: the caller's user context travels to the services the inventory manager calls, and an actor is set in the context when one is missing, so audit trails downstream show who did what rather than "inventory-manager".
5. **Built the outbound side to match**: a Retrofit `CustomerServiceApiClient` with a header-injecting interceptor and a `RestTemplate` header modifier, so outbound calls carry the context and keys consistently instead of each call site assembling headers.
6. **Made failures explicit**: a custom `InventoryAuthenticationFailureHandler` returns a consistent error body, and the `WebSecurityConfig` holds the short, explicit list of endpoints that are public.
7. **Integrated IAM for user identity** where the token alone was not enough — a call to the IAM service to fetch the user id — and fixed the Jackson serialisation and token-decode issues that appeared with real tokens.
8. **Rolled out conservatively**: Kafka workers were disabled in production at first, so background processing could not run under a half-validated identity path, and were enabled after validation (BHAR-665).

```mermaid
flowchart TD
    u["User request<br/>JWT-Visionary token"] --> f["AuthenticationFilter"]
    s["Service call<br/>S2S credential"] --> f
    f --> p["NiyoAuthenticationProvider"]
    p --> ok{"Valid?"}
    ok -->|"no"| fail["Failure handler<br/>consistent 401"]
    ok -->|"yes"| tok["AuthenticationToken<br/>CurrentUser + ROLE_ authorities"]
    tok --> ctx["DownstreamContextFilter<br/>user context, actor"]
    ctx --> res["Resources<br/>role checks"]
    res --> out["Outbound clients<br/>header interceptors"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Dual-Auth System for Inventory Manager — Action.excalidraw]]
> [[Dual-Auth System for Inventory Manager — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Delivered | Custom authentication system: 19 new files, 1,400+ lines (BHAR-574) |
| Capability | Dual authentication — JWT-Visionary user tokens and S2S API calls — with role-based access and downstream context propagation |
| Roll-out | Shipped with the Facets deployment; Kafka workers disabled in prod initially, enabled after validation |
| Issues fixed on the way | Token decode logic, Jackson serialisation with IAM responses, test configuration |
| Reuse | The same filter/provider shape is used in the agent-onboarding service |
| Auth-related incidents after release | `<add metric>` |
| Number of endpoints moved from implicit trust to explicit authorisation | `<add metric>` |

## Reflection

The design I would defend hardest is collapsing two caller types into one principal model — it made authorisation rules about roles, not about where a request came from. What I would do differently: this code now exists in more than one service, which means it should have been a shared library with its own tests and release notes rather than nineteen files copied and adapted; I built it under migration pressure and did not stop to extract it. I would also write the authorisation matrix (endpoint × role × caller type) as a test from the start — a table-driven test of that matrix would have put the `ROLE_` prefix decision in front of a reviewer instead of leaving it implicit.

## 30-second version

Our inventory service is called by people with JWTs and by other services. When it moved platforms I built its authentication on Spring Security: one filter and a custom provider that accept either credential and produce the same principal with explicit roles, a small JWT claims package, and a filter that passes the caller's identity to downstream services. It is nineteen files and about 1,400 lines, and I rolled it out with background workers switched off in production until the identity path was validated.

## 2-minute version

The inventory manager tracks card kits — transfers, agent requests, loss and damage — so who is calling matters. Two kinds of caller hit it: back-office and agent users with a JWT from our identity service, and other backend services calling server to server. During its move to Facets the platform's auth domains were changing too, so I owned replacing the authentication layer. The main decision was one chain for both callers. A single filter extracts the credential, and a custom authentication provider validates either a user JWT or a service credential; both become the same token type with a current user and authorities. The alternative — a separate, softer path for internal calls — is how internal endpoints become unauthenticated ones. I wrote JWT handling as a small package so claims are read in one place: login from the subject, id from the email claim, authorities from the token, prefixed with `ROLE_` so role checks behave predictably. A downstream-context filter carries the caller's identity to the services we call and sets an actor if one is missing, so their audit logs name a person, not our service. Outbound clients got interceptors so headers are added consistently. Where the token did not carry what we needed, I called IAM for the user id, and fixed the serialisation and decode issues that real tokens exposed. For roll-out I kept Kafka workers off in production until the identity path was validated, then enabled them. In hindsight the code belongs in a shared library — it now lives in more than one service — and the authorisation matrix should have been a table-driven test.

## Follow-up probes

- **"How does an S2S call authenticate?"** → Say precisely what the credential is (API key header, signed context, mTLS) and where it is validated — confirm against the code before you tell this.
- **"Why not use Spring's resource-server support?"** → It covers the JWT half; the S2S half and the platform's token format needed a custom provider. Say what you would reuse from `spring-security-oauth2-resource-server` if you rebuilt it.
- **"How are tokens verified?"** → Signature, expiry, issuer/audience — know which keys and where they come from.
- **"What stops a caller forging the downstream context header?"** → It must only be trusted from authenticated internal callers; explain the trust boundary.
- **"What is the `ROLE_` prefix about?"** → `hasRole("X")` checks for authority `ROLE_X`; `hasAuthority` does not add it. Mixing them fails closed.
- **"How did you test it?"** → Spring Security Test, integration tests with embedded MongoDB, real tokens in UAT; what you did not automate.
- **"Why disable the Kafka workers?"** → Workers act without a user request; until identity and authorities were validated in production, background writes were the riskiest path.
- **"Your role versus the team's?"** → Design and implementation were mine; say who reviewed and who owned IAM.

## Questions this story answers

- [[A System You Own End to End]]
- [[A Compliance Constraint That Changed Your Design]]
- [[A Security Finding You Fixed]]
- [[A Time You Made a Trade-off]]
- [[Designing for Auditability]]
- [[Going Beyond Your Role]]
- [[A Technical Decision You Regret]]

## Evidence to confirm

- [ ] File and line counts (sources: 19 new files, 1,400+ lines) and the commit range (27 Jan – 5 Mar 2026)
- [ ] The exact S2S credential and how it is validated
- [ ] How JWT-Visionary tokens are verified (keys, issuer) and where the keys come from
- [ ] Which endpoints are whitelisted and why
- [ ] That the agent-onboarding service uses the same classes (`AuthenticationFilter`, `NiyoAuthenticationProvider`) and which was written first
- [ ] The date Kafka workers were re-enabled in production and what "validated" meant
- [ ] Whether a shared library now exists or is planned
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Security & Compliance]], [[Technical Trade-offs]], [[Ownership]]
- Stories: [[Ledger Service Java 8 to 17 Migration]], [[Facets Cloud Migration of Agent Onboarding]], [[Security Remediation Waves]], [[Building Bharat Agent Onboarding from Scratch]]
- Frameworks: [[STAR Method for SDE-2]], [[Follow-up Probes and How to Handle Them]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I draw the Spring Security filter chain and say where my filter sits and why?
- [ ] If this became a shared library, what is its public API in five lines?
