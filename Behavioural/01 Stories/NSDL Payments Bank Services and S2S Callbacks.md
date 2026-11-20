---
title: NSDL Payments Bank Services and S2S Callbacks
type: story
project: NSDL Payments Bank
period: "Jun 2024 – Mar 2026"
themes: [Communication & Stakeholders, Security & Compliance, Technical Trade-offs]
verified: false
tags: [story, communication-stakeholders, security-compliance, technical-trade-offs]
aliases: [NSDL services story, S2S callback story, cron lambda story]
priority: medium
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Lambda to Kubernetes Consolidation]]", "[[NSDL Error Handling and Kafka Retry Hardening]]", "[[Communication & Stakeholders]]", "[[Security & Compliance]]"]
summary: "Kunal built and maintained the four services behind Niyo's NSDL Payments Bank integration — the K8s customer service, the Lambda customer service, an NSDL Lambda and a from-scratch cron Lambda with three EventBridge schedules — including PII-Vault enrichment, an IP-whitelisted server-to-server callback API for the bank, SQS processing with Lambda SnapStart, and an internal sync API with compound indexes and an internally-synced flag."
created: 2026-11-04
updated: 2026-11-20
---

# NSDL Payments Bank Services and S2S Callbacks

> [!abstract] Headline result
> Over 21 months I built and ran the four services that connect Niyo to NSDL Payments Bank — a Kubernetes customer service, a Lambda customer service, an NSDL Lambda and a cron Lambda I created from scratch — delivering PII-Vault data enrichment, a server-to-server callback API behind an IP-whitelisted gateway, SQS-driven processing, three scheduled sync jobs, and an internal sync API that keeps customer onboarding data consistent with the bank.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The partner integration I have lived with longest is NSDL Payments Bank — four services, a bank that calls us back through an IP-allow-listed gateway, scheduled syncs, and a lot of work on the unhappy paths."

## Situation

Niyo's NSDL Payments Bank product needs customer onboarding data to reach the bank, the bank to report back, customer state to be synchronised with the bank on a schedule, and reports such as the Aadhaar-seeding MIS. I started on this track in June 2024. The estate is four repositories: `niyo-nsdl-pb-customer-service` on Kubernetes (182 commits), `nsdl-pb-customer-service` on Lambda (123 commits; a 7 GB Java function), `niyo-nsdl-pb-lambda` (12 commits) and `nsdl-pb-cron-lambda` (54 commits), which I built from scratch.

## Task

I built the cron Lambda end to end — handler, SAM templates, pipeline, schedules; the server-to-server callback API and the SQS integration in the Lambda customer service; the PII-vault enrichment and the internal sync API in the main service; and much of the operational hardening across all four. `<Add who owned the bank's APIs and the callback contract on the other side, and who owned the gateways and network set-up.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Enriched onboarding data through the PII Vault** (NSDL-39/43): new fields such as father's name and supervisor name stored in the vault under schema v2.0, fetched and forwarded to the SME service, with per-environment API Gateway IDs `<confirm whether any of it is also kept in the service's own database>`.
2. **Built the cron Lambda from scratch** (NSDL-45/83): handler, SAM templates for UAT and prod, pipeline, SSM permissions, three EventBridge schedules — mark-customer-for-sync weekly, sync-customer-with-bank every 15 minutes, sync-aadhaar-seeding-mis daily — with CloudWatch retention set to 30 days and memory right-sized to 256 MB. A timezone bug (8am UTC vs IST) was fixed by making the schedule explicit.
3. **Created the S2S callback API** (BHAR-350) so the bank could call Niyo: a separate callback event in API Gateway, IP whitelisting at the gateway, request/response logging for audit, and the encryption key first in environment variables and later moved to AWS Secrets Manager (BHAR-579). The alternative to being called is polling the bank for results.
4. **Added SQS processing** (BHAR-505): producer configuration, a listener in the Lambda handler, a 15-minute queue timeout, reserved concurrency of 3 in prod (later removed once behaviour was understood), download-URL implementation and API Gateway logs in beta/UAT.
5. **Built the internal sync API** (BHAR-615/620): async sync loop, compound indexes on `createdDate + corporateCode` and `createdDate + internallySynced`, an "internally synced" flag so reruns are idempotent, date validation, and a Kafka consumer configuration fix that stopped missed messages.
6. **Enabled Lambda SnapStart** on the 7 GB Java Lambda to cut cold starts, and used distroless base images and Jib multi-arch builds for the K8s service.
7. **Kept app-version gates** (minimum app version 202 → 204) so breaking API changes were coordinated with mobile releases rather than forced.
8. **Worked across boundaries** `<from memory: who you agreed the callback contract and IP ranges with, who handled gateways and VPC endpoints, and who consumed the enriched fields>`.

```mermaid
flowchart LR
    app["Onboarding (Niyo)"] --> cs["NSDL customer service<br/>(K8s / Facets)"]
    cs --> vault["PII Vault v2.0"]
    cs --> nsdl["NSDL Payments Bank APIs"]
    nsdl -->|"callback"| gw["API Gateway<br/>(IP-whitelisted)"]
    gw --> lam["CS Lambda (SnapStart)<br/>S2S callback + SQS"]
    eb["EventBridge schedules"] --> cron["Cron Lambda: 3 sync jobs"]
    cron --> nsdl
    cs --> sync["Internal sync API:<br/>internallySynced flag"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[NSDL Payments Bank Services and S2S Callbacks — Action.excalidraw]]
> [[NSDL Payments Bank Services and S2S Callbacks — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Delivered | 4 services maintained; cron Lambda built from scratch; S2S callback API; SQS integration; PII-Vault enrichment; internal sync API |
| Security | IP-whitelisted gateway, VPC-attached Lambdas, secrets in ASM, PII in vault, git secret scanning |
| Reliability | Missed-message consumer fix; SnapStart cold-start mitigation; probes fixed via metrics-port split |
| Sync lag / records reconciled per run | `<add metric>` |
| Callback volume and failure rate | `<add metric>` |
| Cold-start improvement from SnapStart | `<add metric>` |

## Reflection

Four repos for one partner was more surface than the problem needed; I later consolidated (see [[Lambda to Kubernetes Consolidation]]). The S2S callback was the right call over polling, but I should have moved the encryption key to Secrets Manager from the first release instead of environment variables. The timezone bug in the cron was small and embarrassing and taught me to write schedules in the business's timezone explicitly.

## 30-second version

I built and ran the four services behind Niyo's NSDL Payments Bank integration: PII-vault enrichment, a cron Lambda I created from scratch with three scheduled jobs, a server-to-server callback API behind an IP-allow-listed gateway, SQS processing, Lambda SnapStart for cold starts, and an internal sync API with an "internally synced" flag and the indexes to support it.

## 2-minute version

From mid-2024 I worked on the services that connect Niyo to NSDL Payments Bank. Customer onboarding data has to reach the bank, the bank has to report back, and state has to be synchronised on a schedule.

I enriched onboarding data through the PII vault — fields such as a father's name, under a new schema version, forwarded to the service that needs them. I built the cron Lambda from nothing: the handler, SAM templates, the pipeline, and three EventBridge jobs — marking customers for sync weekly, syncing with the bank every fifteen minutes, and a daily Aadhaar-seeding report — with 30-day log retention and memory sized at 256 MB. One of those schedules ran at 8 am UTC instead of 8 am IST until I corrected it, which taught me to write schedules in the business's time zone.

For the bank to reach us, I built a server-to-server callback API: a separate callback event in API Gateway, IP allow-listing, request and response logging, and an encryption key that began in environment variables and later moved to Secrets Manager. I added SQS processing with a fifteen-minute timeout, and enabled SnapStart on the large Java Lambda to reduce cold starts.

Later I built an internal sync API with compound indexes and an "internally synced" flag, and fixed a Kafka consumer configuration that had been missing messages in production.

`<Result: sync volumes, callback failure rate, cold-start change.>` What I would do differently: the key belonged in Secrets Manager from the first release, and four repositories was more surface than one partner needed.

## Follow-up probes

- **"Why a callback API rather than polling?"** → Lower latency and less load on the bank; the cost is exposing an endpoint, mitigated by IP allow-listing and logging. Say whose choice it was.
- **"How is the callback authenticated beyond IP?"** → Encryption key / signature; say what exactly — `<add metric>`.
- **"Why Lambda for some and K8s for others?"** → History and fit: callbacks and SQS suited Lambda; long-running sync suited K8s; later consolidated.
- **"What does the internally-synced flag solve?"** → Idempotent reruns and partial-failure recovery; compound index makes the "not yet synced since date" query cheap.
- **"What was the missed-message bug?"** → Consumer configuration; be ready to name the setting (e.g. offset reset / commit behaviour).
- **"What was your role versus the team's?"** → I built the pieces listed. Say exactly who owned the bank's side, the gateways and network, and the consumers of the data.
- **"How did you handle NSDL API errors?"** → See the error-handling story; point to the retry and extractor work.

## Questions this story answers

- [[Working With a Banking Partner API]]
- [[Handling PII and Compliance]]
- [[A Difficult Stakeholder]]
- [[Approaching Reconciliation]]
- [[Partner Bank Downtime]]
- [[Working With Another Team]]
- [[Handling Ambiguous Requirements]]
- [[Idempotency in Payments]]

## Evidence to confirm

- [ ] Commit counts per repo (170+ / 100+ / 12 / 50+) and the 21-month span
- [ ] The three cron schedules and the 256 MB / 7012 MB memory settings
- [ ] How the callback is authenticated beyond IP whitelisting (key, signature, mTLS?)
- [ ] The Kafka consumer setting that caused missed messages
- [ ] SnapStart cold-start improvement, if measured
- [ ] Records reconciled per sync run and typical sync lag
- [ ] Who I worked with on the bank's side and on gateways and networking (roles)
- [ ] Whether polling was ever considered, and who chose the callback design
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Communication & Stakeholders]], [[Security & Compliance]], [[Technical Trade-offs]]
- Stories: [[Lambda to Kubernetes Consolidation]], [[NSDL Error Handling and Kafka Retry Hardening]], [[Building Bharat Agent Onboarding from Scratch]]
- Frameworks: [[Behavioural Round Formats]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I draw the four-repo map and say in one line what each exists for?
- [ ] What is my answer if asked why there were two customer services for one bank?
