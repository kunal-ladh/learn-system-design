---
title: Ledger Service Java 8 to 17 Migration
type: story
project: Ledger Service
period: "May 2025 – Jul 2025"
themes: [Migrations & Modernisation, Reliability & Incidents]
verified: false
tags: [story, migrations-modernisation, reliability-incidents]
aliases: [Ledger migration story, BHAR-432 story, Java 8 to 17 story, Spring Boot 2 to 3 on ledger]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Spring Boot 3 Migration with Zero Downtime]]", "[[Bulk Transaction Sync with Rate Limiting]]", "[[Kafka Migration from Confluent to AWS MSK]]", "[[Migrations & Modernisation]]", "[[Reliability & Incidents]]"]
summary: "Kunal's deepest migration story: the Bharat ledger service — the service behind transaction statements — moved from Java 8 and Spring Boot 2 on Jetty to Java 17 and Spring Boot 3 on Tomcat in 60+ commits over two months, including the Spring Security 5 to 6 rewrite, javax to jakarta, a swap of the authentication library to jwt-visionary-plugin, and new health probes for the worker — released without downtime."
created: 2026-11-19
updated: 2026-11-20
---

# Ledger Service Java 8 to 17 Migration

> [!abstract] Headline result
> I took the Bharat ledger service from Java 8 and Spring Boot 2 on Jetty to Java 17 and Spring Boot 3 on Tomcat — 60+ commits between May and July 2025 covering the Spring Security 5 → 6 rewrite, the javax → jakarta namespace change and a replacement of the authentication library — and released it to production with zero downtime.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The hardest migration I have led crossed three majors at once — Java 8 to 17, Spring Boot 2 to 3 and Spring Security 5 to 6 — on a live ledger service, released without downtime."

## Situation

The ledger service is a multi-module Maven application (API, worker and a shared base module) on MongoDB, Redis through Redisson, Kafka and Resilience4j, with Retrofit clients to the customer, card-host and transaction services. Other services, including VAS, read transaction statements through it. In May 2025 it was still on Java 8 and Spring Boot 2 with an embedded Jetty server, `slf4j-simple` for logging and an older internal `auth-utils` library `<add what was forcing the upgrade: findings that could not be patched on the old versions, a library that needed the new ones, a deadline>`. I had already upgraded the Bharat customer service to Spring Boot 3; this was the bigger jump (BHAR-432).

## Task

I owned the migration end to end: the build, the security configuration, the authentication change, the deployment files and pipeline for UAT, beta and production, and the release. `<Add who reviewed, and how regression was tested in UAT and beta.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Reused the sequence from the customer-service upgrade** — map every dependency and its Boot 3 compatible version first, remove dead code and unnecessary files before upgrading, treat "starts in UAT with the worker" as the first real milestone rather than "compiles".
2. **Moved the platform underneath**: Java 8 → 17, Spring Boot 2.x → 3.x, Jetty → Tomcat as the embedded server, `slf4j-simple` → Logback with the Logstash encoder so the service logged structured JSON like its neighbours.
3. **Rewrote security for Spring Security 6**: `WebSecurityConfigurerAdapter` is gone, so the configuration became bean-based with a `WebSecurityCustomizer`; I rebuilt the auth whitelist for the new matcher model and added the `/internal` paths to the authenticated set deliberately rather than by default.
4. **Replaced the authentication library**: swapped `auth-utils` for `jwt-visionary-plugin`, wrote a `SecurityUtils` class to extract JWT claims in one place, and decoded `x-downstream-context` for internal service-to-service calls so callers did not have to change.
5. **Did the namespace change** (`javax.*` → `jakarta.*`) across the modules and fixed the bean-instantiation failures that surfaced at start-up; where two definitions genuinely had to coexist during the transition I allowed bean-definition overriding and noted it as debt.
6. **Made the worker observable to Kubernetes**: Spring Actuator health for the worker module and readiness/liveness probes on its own `/lds-worker` path, so a rolling deployment would wait for a consumer that was actually ready.
7. **Created a beta deployment path** — a separate beta deployment file, beta app config and base URLs for every downstream service — and ran the new build there before production; Datadog metrics were sent only from production.
8. **Fixed the build pipeline while I was there**: Maven caching for faster builds, the Datadog agent jar excluded from JaCoCo, critical vulnerabilities cleared now that upgrades were possible.
9. **Released without downtime.** The new probes are what make a rolling deployment safe — old and new pods serving side by side `<confirm that this is how the release went, and what you watched>`.

```mermaid
flowchart TD
    plan["Dependency map +<br/>dead-code removal"] --> base["Java 17, Boot 3,<br/>Jetty to Tomcat, Logback"]
    base --> sec["Spring Security 6:<br/>bean config + whitelist"]
    sec --> auth["auth-utils to<br/>jwt-visionary-plugin"]
    auth --> ns["javax to jakarta,<br/>bean fixes"]
    ns --> start{"API + worker<br/>start in UAT?"}
    start -->|"no"| ns
    start -->|"yes"| probes["Worker Actuator health,<br/>probes on /lds-worker"]
    probes --> beta["Beta soak with<br/>its own config"]
    beta --> prod["Rolling prod release<br/>no downtime"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Ledger Service Java 8 to 17 Migration — Action.excalidraw]]
> [[Ledger Service Java 8 to 17 Migration — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).


## Result

| What | Evidence from the sources |
|---|---|
| Scope | BHAR-432, May – Jul 2025, 60+ commits — the largest piece of work on the service |
| Platform | Java 8 → 17, Spring Boot 2 → 3 (later kept current up to 3.5.x), Jetty → Tomcat, Logback |
| Security | Spring Security 5 → 6, `auth-utils` → `jwt-visionary-plugin`, critical vulnerabilities fixed |
| Release | Zero downtime (resume claim — confirm how it was verified) |
| Follow-on | The upgraded base made the later Facets move, OpenTelemetry annotations and routine Trivy fixes ordinary work |
| Regression defects found after release | `<add metric>` |
| Build time before and after Maven caching | `<add metric>` |
| Open critical/high CVEs before and after | `<add metric>` |

## Reflection

Three majors at once is not how I would choose to do it; the service had simply been left behind. The textbook route is staged — Java 17 on the last Boot 2 line, then Boot 3 — and I did it in one branch with a beta soak instead of two production releases; that is a judgement I should be ready to defend, not a rule. What I would do differently: I removed the test step from the master pipeline to speed up deployments during the migration `<confirm whether tests still ran on branch builds, and whether the step was restored>` — and it should have gone back the day the migration landed. I also allowed bean-definition overriding to get through the transition; that flag hides real conflicts and should have had a removal ticket on day one. The thing I would repeat is running the build in a beta environment with its own configuration before production `<add what it found, if anything>`.

## 30-second version

The Bharat ledger service was stuck on Java 8 and Spring Boot 2. I migrated it to Java 17 and Boot 3 in about two months: Jetty to Tomcat, the Spring Security 6 rewrite, javax to jakarta, and a new JWT library with claim extraction in one place. I added health probes for the worker, ran the build in a beta environment first, and released it without downtime.

## 2-minute version

In May 2025 the Bharat ledger service was on Java 8, Spring Boot 2 and Jetty, with an old internal auth library. `<Why it had to move.>` I had upgraded the customer service to Boot 3 earlier, so I led this larger one. I mapped every dependency to a Boot 3 compatible version and deleted dead code first, so the diff would be about the migration. Then the platform moved: Java 17, Boot 3, Tomcat, Logback with structured JSON. The security layer was the real work. Spring Security 6 removes `WebSecurityConfigurerAdapter`, so I rebuilt the configuration as beans, re-derived the whitelist, and made the internal paths authenticated on purpose. I replaced the auth library with the newer JWT plugin, put claim extraction in one `SecurityUtils` class, and decoded the downstream-context header so internal callers did not change. After the jakarta rename I fixed the start-up failures one by one, with "API and worker both start in UAT" as the milestone, not "it compiles". Because the worker consumes Kafka, I gave it Actuator health and its own readiness and liveness probes so a rolling deploy would wait for it. I ran the build in a beta environment with its own configuration, then released it without downtime `<how you know>`. Two things I would change: I dropped the test step from the master pipeline for speed and left it out too long, and I allowed bean overriding without a ticket to remove it.

## Follow-up probes

- **"Why not upgrade in smaller steps?"** → Boot 3 needs Java 17, so Java moves first or together. The staged route (Java 17 on Boot 2.7 with the Security 5.7 bean-style config, then Boot 3) is lower risk per release; say plainly whether you used an intermediate step and why — confirm.
- **"What actually breaks from Security 5 to 6?"** → No `WebSecurityConfigurerAdapter`, `authorizeRequests` → `authorizeHttpRequests`, matcher changes, lambda DSL; the whitelist must be re-derived, not copied.
- **"How do you know it was zero downtime?"** → Rolling deployment with readiness gating, old and new pods together; name the evidence you looked at (error rate, 5xx, consumer lag) — confirm.
- **"What was the riskiest part?"** → The authentication library swap: a claim read differently is an authorisation bug, not a crash. One class for claim extraction made it reviewable.
- **"What did you test, and how?"** → A beta environment with its own configuration is in the record; say what else was done — UAT with the API and worker together, regression — and what automated coverage existed.
- **"What is `x-downstream-context`?"** → The header carrying the caller's user context between internal services; decoding it kept S2S callers unchanged.
- **"Your role versus the team's?"** → I did the engineering and the release; say exactly who reviewed and who tested.
- **"Anything you rolled back?"** → Not this migration; the later bulk-sync feature on the same service was — see [[Bulk Transaction Sync with Rate Limiting]].

## Questions this story answers

- [[A Migration You Led]]
- [[A Project You Are Most Proud Of]]
- [[A Time You Made a Trade-off]]
- [[How You Ensure Code Quality]]
- [[Delivering Under Pressure]]
- [[A Technical Decision You Regret]]
- [[A System You Own End to End]]
- [[How You Estimate Work]]
- [[How You Keep Up With Technology]]
- [[Taking Ownership of Something Broken]]
- [[Testing Financial Flows]]
- [[Your Strengths]]

## Evidence to confirm

- [ ] Dates and commit count (sources: May – Jul 2025, 60+ commits, BHAR-432)
- [ ] The Spring Boot version before and immediately after the migration
- [ ] How "zero downtime" was verified, and by whom
- [ ] What was validated in beta and for how long before the production release
- [ ] Whether tests ran on PR branches after the step was removed from the master pipeline, and whether it was restored
- [ ] Whether `spring.main.allow-bean-definition-overriding` is still enabled
- [ ] Which downstream services call the ledger through `x-downstream-context`
- [ ] Order relative to the customer-service upgrade (BHAR-433) — which came first
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Migrations & Modernisation]], [[Reliability & Incidents]]
- Stories: [[Spring Boot 3 Migration with Zero Downtime]], [[Bulk Transaction Sync with Rate Limiting]], [[Dual-Auth System for Inventory Manager]], [[Security Remediation Waves]], [[Observability Uplift with Datadog and OpenTelemetry]]
- Frameworks: [[STAR Method for SDE-2]], [[Answer Timing & Structure]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I list five concrete breaking changes between Spring Boot 2 and 3 without notes?
- [ ] What would a canary or blue-green release have added over the rolling deployment here?
