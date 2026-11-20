---
title: Stories MOC
aliases: [Story bank, STAR stories, Stories]
type: moc
tags: [moc]
cssclasses: [wide]
summary: "The story bank: 22 stories written from Kunal's commit history and resume, grouped by project in career order, and 4 templates for the stories about people that the record cannot supply — with the eight to master first."
created: 2026-11-20
updated: 2026-11-20
---

# Stories MOC

**Map:** [[Behavioural Dashboard]] · [[Questions MOC]] · [[Themes MOC]] · [[Story Selection Matrix]] · Canvas: [[Stories by Theme Map.excalidraw|Stories by theme]]


> [!abstract] 22 written stories and 4 templates
> Every story is in the same shape — Situation, Task, Action, Result, Reflection, a 30-second and a 2-minute script, follow-up probes and an evidence checklist. Every one starts as `verified: false`: the facts come from your documents, the reasoning is a draft. Work through **Evidence to confirm** before you rehearse a story.

## The eight to master first

1. [[Building Bharat Agent Onboarding from Scratch]]
2. [[Five Microservices for the Utkarsh Neobank]]
3. [[Ledger Service Java 8 to 17 Migration]]
4. [[Kafka Consumer Rebalancing Incident]]
5. [[Background Verification with Face Match and PDF Reports]]
6. [[Fund Transfers with Limits, OTP and Duplicate Prevention]]
7. [[Bulk Transaction Sync with Rate Limiting]]
8. [[Disagreeing with a Product Decision]] *(template — fill first)*

Why these eight, and which question each one answers first: [[Story Selection Matrix]].

## By project, in career order

### Risk Engine

- [[Configurable Risk Engine with Maker-Checker]] · Jan 2023 – Apr 2023 · *Technical Trade-offs, Security & Compliance, Failure & Learning* — Kunal's first-project story: on Niyo's risk engine — a rule-based service that scores customers during onboarding from identity, financial and digital-footprint data — he built the configuration APIs (lines of…

### Utkarsh Banking Platform

- [[Five Microservices for the Utkarsh Neobank]] · Jun 2023 – Jul 2024 · *Ownership, Technical Trade-offs, Communication & Stakeholders* — Kunal was primary developer on the NestJS/TypeScript backend of Niyo's neobanking product with Utkarsh Small Finance Bank — Customer Service, BFF, Transaction Service, Card Service and a minor Bank Connector…
- [[Fund Transfers with Limits, OTP and Duplicate Prevention]] · Jun 2023 – Jul 2024 · *Security & Compliance, Technical Trade-offs, Customer & Business Impact* — Kunal built the Utkarsh fund-transfer system — NEFT/IMPS/IFT initiate → OTP authorise → bank callback — with a ₹5 lakh daily cap, duplicate clientTxnRefId and duplicate-confirm prevention, beneficiary cooldown…
- [[Account Opening Form PDF Pipeline]] · Jun 2023 – Jul 2024 · *Reliability & Incidents, Technical Trade-offs* — Kunal replaced a manual account-opening-form process with an asynchronous pipeline — account opening publishes to Kafka, a separate worker renders an HTML template to PDF through the converter service, uploads…
- [[Real-Time Events with Kafka MSK and SSE]] · Jun 2023 – Jul 2024 · *Technical Trade-offs, Customer & Business Impact* — Kunal built the real-time update path for the Utkarsh app: the transaction service publishes fund-transfer and beneficiary events through a Kafka MSK producer, and a Server-Sent Events service in the customer…

### Bharat VAS

- [[Kafka Consumer Rebalancing Incident]] · Jul 2025 – Aug 2025 · *Reliability & Incidents, Failure & Learning* — Kunal's production-debugging story: the Kafka consumers in the VAS worker, on KafkaJS, were rebalancing repeatedly and delaying message processing; the cause was in the consumer configuration and the Node base…
- [[AWS SDK v2 to v3 Migration]] · Mar 2026 – Apr 2026 · *Migrations & Modernisation* — Kunal migrated Bharat VAS from the monolithic AWS SDK v2 to modular @aws-sdk v3 clients (S3, Secrets Manager, presigner), deleted the v2 code paths and an unused Kafka admin, added ESLint/Prettier and fixed…

### Bharat Customer Service

- [[Spring Boot 3 Migration with Zero Downtime]] · Jul 2024 – present · *Migrations & Modernisation, Reliability & Incidents, Ownership* — Kunal led the Spring Boot 3 migration of the Bharat YBL customer service (BHAR-433) — 20+ dependency upgrades across Kafka, MongoDB drivers, JPA/Hibernate, Swagger, Datadog, OkHttp/HttpClient5, Docker base…
- [[Template-Based SMS Notification System]] · Jul 2024 – present · *Customer & Business Impact, Technical Trade-offs* — Kunal moved the Bharat YBL customer service's SMS onto template IDs — fifteen-plus notification types covering phone updates, deactivation and warnings, collect-request settlement, linked-account and card…

### Bharat Customer Service & VAS

- [[Kafka Migration from Confluent to AWS MSK]] · Feb 2025 – May 2025 · *Migrations & Modernisation, Technical Trade-offs* — Kunal moved the Kafka connectivity of six-plus Bharat and NSDL services, in Java and Node, to new clusters — refactoring each service's Kafka configuration, setting security per environment, validating with…

### NSDL Payments Bank

- [[NSDL Payments Bank Services and S2S Callbacks]] · Jun 2024 – Mar 2026 · *Communication & Stakeholders, Security & Compliance, Technical Trade-offs* — Kunal built and maintained the four services behind Niyo's NSDL Payments Bank integration — the K8s customer service, the Lambda customer service, an NSDL Lambda and a from-scratch cron Lambda with three…
- [[Lambda to Kubernetes Consolidation]] · Feb 2025 – Jan 2026 · *Technical Trade-offs, Migrations & Modernisation* — Kunal's serverless-versus-containers story: the NSDL customer service ran as a Spring Boot application on a 7 GB AWS Lambda with SnapStart; he led its consolidation onto Kubernetes through Facets Cloud as…
- [[NSDL Error Handling and Kafka Retry Hardening]] · Jan 2026 – Feb 2026 · *Reliability & Incidents, Failure & Learning* — Kunal's integration-edge story: on the NSDL Payments Bank services he fixed a Kafka consumer configuration that was losing messages in production, rebuilt the error handling around the bank's…

### Bharat Agent Onboarding

- [[Building Bharat Agent Onboarding from Scratch]] · Oct 2024 – present · *Ownership, Technical Trade-offs, Ambiguity & Prioritisation* — The anchor story: Kunal built the NSDL Payments Bank agent-onboarding microservice end to end over 17 months as effectively the sole developer (544 commits) — login/OTP, invite, risk, IAM, BGV, approvals,…
- [[Background Verification with Face Match and PDF Reports]] · Dec 2024 – Feb 2025 · *Security & Compliance, Customer & Business Impact, Technical Trade-offs* — Kunal built the end-to-end background-verification (BGV) flow for NSDL PB agents — document collection, Digio face match, officer selfie and shop photos, a PDFBox report generated from HTML templates with PAN…
- [[Facets Cloud Migration of Agent Onboarding]] · Sep 2025 – Jan 2026 · *Migrations & Modernisation, Reliability & Incidents* — Kunal moved the agent-onboarding service from hand-maintained Kubernetes YAML to Facets Cloud orchestration (sixty-plus commits, September 2025 to January 2026), bringing Datadog APM, AWS Secrets Manager and a…

### Ledger Service

- [[Ledger Service Java 8 to 17 Migration]] · May 2025 – Jul 2025 · *Migrations & Modernisation, Reliability & Incidents* — Kunal's deepest migration story: the Bharat ledger service — the service behind transaction statements — moved from Java 8 and Spring Boot 2 on Jetty to Java 17 and Spring Boot 3 on Tomcat in 60+ commits over…
- [[Bulk Transaction Sync with Rate Limiting]] · Jun 2025 – Aug 2025 · *Technical Trade-offs, Reliability & Incidents* — Kunal's 'I shipped it unbounded and learnt' story: a bulk transaction-sync API on the ledger service that publishes one Kafka event per customer; the first release accepted unlimited entries and the work was…

### Inventory Manager

- [[Dual-Auth System for Inventory Manager]] · Jan 2026 – Mar 2026 · *Security & Compliance, Technical Trade-offs, Ownership* — Kunal's security-design story: for the inventory manager's move to Facets he built the service's authentication layer on Spring Security — 19 files and 1,400+ lines: a filter, a custom provider that accepts…

### OA Lending Offers Service

- [[Greenfield Lending Offers Service]] · Nov 2024 – Jun 2025 · *Ownership, Ambiguity & Prioritisation, Customer & Business Impact* — Kunal's whole-lifecycle story: a personal-loan offers service for the Aditya Birla Finance partnership that he created from an empty repository — project skeleton, CSV offer ingestion from S3, offer-expiry…

### Platform-wide

- [[Security Remediation Waves]] · 2023 – 2026 · *Ownership, Security & Compliance* — Kunal's unglamorous-ownership story: across the Utkarsh, Bharat and NSDL services he repeatedly took the security findings nobody schedules — scanning gates in every pipeline (Sonar, ECR and secret scans,…
- [[Observability Uplift with Datadog and OpenTelemetry]] · Nov 2023 – Apr 2026 · *Reliability & Incidents, Ownership* — Kunal's 'make incidents traceable' story: correlation IDs carried through Node services with AsyncLocalStorage and through Java services with MDC filters and task decorators, structured JSON logs, Datadog APM…

## Templates to fill from a real episode

These four cover the themes about people. Each has seeds from your record and prompts; none is a finished story until you have filled it.

- [[Mentoring and Code Review]] · *Mentoring & Growth, Leadership Without Authority* — A template, not a finished story: prompts for the real time Kunal helped another engineer grow or changed how a team reviews code — with seeds from his record (pipelines and test frameworks he set up for…
- [[Disagreeing with a Product Decision]] · *Conflict & Disagreement, Communication & Stakeholders* — A template, not a finished story: prompts for the real time Kunal disagreed with what was being built or how it should behave — with seeds from his record (dropping CSV for Excel-only in the risk engine,…
- [[A Mistake I Owned]] · *Failure & Learning, Ownership* — A template, not a finished story: prompts for the one real mistake Kunal is willing to tell in full — with six seeds from his record (a verification bypass left in after UAT, a consumer deleted during a…
- [[Pushing Back on Scope or Deadline]] · *Ambiguity & Prioritisation, Conflict & Disagreement, Communication & Stakeholders* — A template, not a finished story: prompts for the real time Kunal said 'not like this' or 'not by then' and offered a re-cut instead — with seeds from his record (Kafka workers held back in production until…

## Live status

![[Stories.base#All]]

## Related
- [[Story Selection Matrix]] — story against theme, and question type to story
- [[STAR Method for SDE-2]] · [[Rehearsal Protocol]] · [[Follow-up Probes and How to Handle Them]]
- [[Questions MOC]] · [[Themes MOC]] · [[Behavioural Dashboard]]
