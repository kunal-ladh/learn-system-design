---
title: Spring Boot 3 Migration with Zero Downtime
type: story
project: Bharat Customer Service
period: "Jul 2024 – present"
themes: [Migrations & Modernisation, Reliability & Incidents, Ownership]
verified: false
tags: [story, migrations-modernisation, reliability-incidents, ownership]
aliases: [BHAR-433 story, Spring Boot upgrade story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Ledger Service Java 8 to 17 Migration]]", "[[Kafka Migration from Confluent to AWS MSK]]", "[[Migrations & Modernisation]]", "[[Reliability & Incidents]]"]
summary: "Kunal led the Spring Boot 3 migration of the Bharat YBL customer service (BHAR-433) — 20+ dependency upgrades across Kafka, MongoDB drivers, JPA/Hibernate, Swagger, Datadog, OkHttp/HttpClient5, Docker base images — resolving circular-dependency and lazy-loading bean issues and removing a deprecated bank connector, with zero downtime on a live banking service."
created: 2026-11-04
updated: 2026-11-20
---

# Spring Boot 3 Migration with Zero Downtime

> [!abstract] Headline result
> I led the Spring Boot 3 upgrade of the live Bharat YBL customer service — a multi-module Maven service on MongoDB, MySQL with JPA, and Kafka — updating twenty-plus dependencies, fixing the bean-configuration breakages that surfaced, removing a deprecated bank connector along the way, and releasing it without downtime; I then led the same kind of upgrade on the ledger service.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The migration that taught me the most about risk was upgrading a live banking service to Spring Boot 3 — because the hard part was not the version number, it was the twenty dependencies and the bean graph that changed with it."

## Situation

In July 2024 I took ownership of the Bharat YBL customer service, a large production service: multi-module Maven (api-utility, repository, services, app_config, application, worker, coverage), Spring Boot on MongoDB plus MySQL through JPA, Hibernate and Liquibase, Kafka on AWS MSK, Retrofit clients, Datadog. The service needed to move to Spring Boot 3 (BHAR-433), and the upgrade touched Kafka, Swagger, the MongoDB drivers, JPA and Hibernate, the logger, the Datadog clients, the HTTP clients and the Docker images at once. `<Add what was forcing it: unpatched vulnerabilities, a library that needed the new version, a company deadline.>`

## Task

I led the migration: the dependency changes, the fixes, keeping the API and worker modules consistent, and the release to production without downtime. `<Add who reviewed, who tested, and whether a regression suite existed.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Worked through the dependency set**: Kafka, Swagger, MongoDB, the logger, JPA and Hibernate configuration, the Datadog API client and tracer, OkHttp, HttpClient5 and HttpCore5 — twenty-plus dependencies in all. The useful habit here is to list each one with its compatible target version before changing the parent, because a build that compiles can still fail when it starts.
2. **Removed before upgrading**: the deprecated DCB bank-connector client went, the old MongoDB driver was removed in favour of the starter alone, and the Yes Bank client was renamed for clarity — so the migration did not carry dead code across.
3. **Fixed the bean configuration**: circular dependencies and lazy-loading problems surfaced under the new version and had to be resolved.
4. **Updated the JPA and Hibernate configuration** for the new major version.
5. **Updated the Docker base and runner images**, and the Datadog API client and trace versions, in the same piece of work.
6. **Validated and released.** `<From memory: how it was validated — which environments, the API and the worker together, which flows — and how the release was done. The service has readiness and liveness probes for both the API and worker pods, which is what makes a rolling deployment safe; confirm that is how this one went and what you watched.>`
7. **Did it again**: the ledger service's larger jump from Java 8 to 17 followed (see [[Ledger Service Java 8 to 17 Migration]]), and later version bumps on agent onboarding and the inventory manager.

```mermaid
flowchart TD
    deps["List the dependencies<br/>and their target versions"] --> rm["Remove dead code first:<br/>DCB client, old Mongo driver"]
    rm --> bump["Move to Spring Boot 3:<br/>twenty-plus dependencies"]
    bump --> beans{"Starts cleanly?"}
    beans -->|"circular dependency,<br/>lazy loading"| fix["Fix the bean<br/>configuration"]
    fix --> beans
    beans -->|"yes"| jpa["JPA and Hibernate<br/>configuration"]
    jpa --> img["Docker base and runner images,<br/>Datadog client versions"]
    img --> rel["Validate, then release<br/>without downtime"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Boot 3 Migration with Zero Downtime — Action.excalidraw]]
> [[Spring Boot 3 Migration with Zero Downtime — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Scope | Spring Boot 3 migration of Bharat customer service (BHAR-433); 20+ dependencies updated |
| Fixes | Circular dependency and lazy-loading bean issues resolved; deprecated DCB client removed; MongoDB driver consolidated |
| Release | Zero downtime (resume claim — confirm) |
| Reuse | Pattern reused on ledger service (60+ commits) and later LTS bumps |
| Regression defects after release | `<add metric>` |
| Time from first commit to prod | `<add metric>` |

## Reflection

> [!todo] Fill in from memory
> What took longer than you expected? What broke that you did not predict? How did you know there was no downtime? What would you do in a different order?

In general terms, two things are worth saying if they match your experience: removing dead code first keeps the migration's diff about the migration; and "it compiles" is a misleading milestone for a framework upgrade — "it starts in a test environment with the worker running" is the first one that means anything.

## 30-second version

I led the Spring Boot 3 migration of the live Bharat customer service — twenty-plus dependencies across Kafka, MongoDB, JPA, Swagger, Datadog and the HTTP clients. I removed a deprecated bank client first, fixed the circular-dependency and lazy-loading problems the new version exposed, updated the images, and released without downtime `<how you know>`. I then led the ledger service's larger jump from Java 8 to 17.

## 2-minute version

In 2024 I took ownership of the Bharat customer service — a multi-module Spring Boot service on MongoDB, MySQL with JPA, and Kafka — and led its migration to Spring Boot 3 `<why it was needed>`.

A framework major is really a dependency migration, so I worked through the whole set: Kafka, Swagger, MongoDB, Hibernate, the logger, Datadog, OkHttp and HttpClient5 — more than twenty. Before upgrading I removed what should not cross: a deprecated bank-connector client and the old MongoDB driver.

The upgrade then exposed the bean configuration — circular dependencies and lazy-loading problems — which I fixed. I updated the JPA and Hibernate configuration, the Docker base and runner images, and the Datadog client versions so that tracing survived.

`<Validation and release, from memory: environments, API and worker together, how it was rolled out.>` It went to production without downtime `<evidence>`.

I went on to lead the same kind of upgrade on the ledger service, which was further behind — Java 8 to 17. What I took from the first one: remove dead code before you start, and do not treat "it compiles" as progress.

## Follow-up probes

- **"What actually broke?"** → The record shows circular dependencies, lazy-loading issues and the JPA and Hibernate configuration. Have one concrete example ready, with the class names.
- **"How did you guarantee zero downtime?"** → Say how it was actually released and what you watched; the usual mechanism is a rolling deployment behind readiness and liveness probes, with backward-compatible database changes. Say what the rollback was.
- **"Why not do it in smaller steps?"** → Spring Boot majors are coupled with Jakarta/Hibernate; say which parts you did split (dead-code removal first, images in same change) and why.
- **"How long did it take and how did you estimate?"** → `<add metric>`; say which part ran over, if one did.
- **"What was your role versus the team's?"** → I did the engineering and release; reviewers and QA verified.
- **"How did you test the Kafka consumers?"** → UAT with worker deployed, real topics; mention whether you had consumer-level tests.
- **"What about the MySQL and Liquibase side?"** → Say what you checked; know whether any schema or data change was needed.

## Questions this story answers

- [[A Migration You Led]]
- [[Taking Ownership of Something Broken]]
- [[How You Estimate Work]]
- [[Delivering Under Pressure]]
- [[A Time You Learned Something Quickly]]
- [[A Time You Missed a Deadline]]
- [[Walk Me Through Your Resume]]
- [[What Your Manager Would Say About You]]
- [[Why Are You Leaving Niyo]]
- [[Why SDE-2 Now]]

## Evidence to confirm

- [ ] Exact Spring Boot from → to versions and the month of the production release
- [ ] "Zero downtime" — was there any error spike at cut-over; what did Datadog show?
- [ ] The count "20+ dependencies" and the three hardest ones
- [ ] That DCB client removal happened as part of BHAR-433
- [ ] Reviewers / QA involved and whether a regression suite existed
- [ ] Time from first commit to production
- [ ] What forced the migration (vulnerabilities, a dependency, a deadline)
- [ ] How it was validated and released, step by step
- [ ] Whether the upgrade sequence was written down anywhere
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Migrations & Modernisation]], [[Reliability & Incidents]], [[Ownership]]
- Stories: [[Ledger Service Java 8 to 17 Migration]], [[Kafka Migration from Confluent to AWS MSK]], [[Facets Cloud Migration of Agent Onboarding]], [[Security Remediation Waves]]
- Frameworks: [[STAR Method for SDE-2]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I name the specific bean cycle (which two classes) and why it existed?
- [ ] If asked "javax → jakarta", does this service's migration include it or only the ledger one?
