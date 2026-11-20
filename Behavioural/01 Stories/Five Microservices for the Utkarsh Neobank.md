---
title: Five Microservices for the Utkarsh Neobank
type: story
project: Utkarsh Banking Platform
period: "Jun 2023 – Jul 2024"
themes: [Ownership, Technical Trade-offs, Communication & Stakeholders]
verified: false
tags: [story, ownership, technical-trade-offs, communication-stakeholders]
aliases: [Utkarsh platform story, 5 microservices story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Fund Transfers with Limits, OTP and Duplicate Prevention]]", "[[Account Opening Form PDF Pipeline]]", "[[Real-Time Events with Kafka MSK and SSE]]", "[[Ownership]]", "[[Technical Trade-offs]]"]
summary: "Kunal was primary developer on the NestJS/TypeScript backend of Niyo's neobanking product with Utkarsh Small Finance Bank — Customer Service, BFF, Transaction Service, Card Service and a minor Bank Connector contribution, ~1,698 commits — covering onboarding/KYC, fund transfers, cards, statements and the CI/CD and logging that tied them together."
created: 2026-11-04
updated: 2026-11-20
---

# Five Microservices for the Utkarsh Neobank

> [!abstract] Headline result
> Over thirteen months I was the primary developer across the NestJS services behind Niyo's neobank with Utkarsh Small Finance Bank — about 1,698 commits — building customer onboarding with eKYC, PAN and video KYC, NEFT, IMPS and internal transfers, card controls, account statements, and the pipelines, logging and test set-up those services shared.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "My biggest build by scope was the Utkarsh neobank backend — five NestJS services that I was primary developer on, from customer onboarding through fund transfers and cards — so the architecture questions I can answer come from having lived with the consequences."

## Situation

In mid-2023 Niyo launched a neobanking product with Utkarsh Small Finance Bank. The mobile app needed a backend that did not exist: onboarding with eKYC OTP, PAN verification and Video KYC; account opening against the bank; fund transfers with limits and OTP; beneficiary management; card controls; account statements; notifications; and real-time status updates. The stack was NestJS/TypeScript, MongoDB, Kafka (Confluent, later MSK), AWS (S3, KMS, SQS, Secrets Manager), Docker, Kubernetes and Bitbucket Pipelines. The services were `sa-utkarsh-customer-service` (638 commits), `sa-utkarsh-x2-bff` (450), `sa-utkarsh-transaction-service` (478), `sa-utkarsh-card-service` (130) and a two-commit fix in the bank connector.

## Task

I was the primary developer on the customer service, the BFF, the transaction service and the card service — the record calls me primary developer and architect of the customer service — with a two-commit fix in the bank connector. `<Add the real team shape: who led, who else committed to each service, who owned the connector and shared libraries, and how the mobile team worked with the BFF.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Put a BFF between the app and the services** (`x2-bff`): a validation layer with class-validator and class-transformer, a custom nested-DTO validator, standardised error messages, and aggregated views such as the customer hub summary. The reasoning: without it, validation and error wording would be repeated in every service and in the mobile client.
2. **Built the onboarding flow in the customer service**: registration, eKYC OTP, PAN verification, video-KYC initiation and status, open account, profile details — with existence and deduplication checks, nominee and guardian rules (a guardian is required by age), minor detection, pincode serviceability with branch mapping, Aadhaar token encryption, and the customer's city and state saved from GPS headers.
3. **Kept money movement in the transaction service** — NEFT, IMPS and internal transfers with limits, duplicate prevention, beneficiary cooldown and soft delete (see [[Fund Transfers with Limits, OTP and Duplicate Prevention]]).
4. **Made document generation asynchronous**: the account-opening form runs through a Kafka consumer in a worker process with its own Dockerfile, delivered by SFTP with a copy in S3 (see [[Account Opening Form PDF Pipeline]]).
5. **Added real-time status to the app** with an SSE service fed by Kafka events (see [[Real-Time Events with Kafka MSK and SSE]]).
6. **Set up the same operational layer on each service**: the `nc-node-logger` structured logger, an access-log middleware that does not write request headers, liveness and readiness probes, Jest with mocks for external APIs, and Bitbucket pipelines with test, Sonar quality-gate, image-scan and secret-scan steps.
7. **Debugged and pruned**: heap snapshots to chase a memory issue; a Datadog tracer and metrics integrated and later removed `<know why>`.
8. **Kept the rules visible in code**: the ₹5 lakh daily transfer cap, 35-character narration clipping, same-bank restrictions, and the AEPS toggle sent to the connector.
9. **Built the card and workbench pieces**: card details, PIN, channel lock and unlock for domestic and international use, limits; and an admin workbench module with customers by status, counts and video-KYC tracking.

```mermaid
flowchart TD
    app["Mobile app"] --> bff["x2-bff:<br/>validation, aggregation, errors"]
    bff --> cs["Customer service:<br/>onboarding, KYC, profile"]
    bff --> ts["Transaction service:<br/>transfers, beneficiaries, statements"]
    bff --> cards["Card service:<br/>PIN, channel locks, limits"]
    cs --> conn["Bank connector"]
    ts --> conn
    cards --> conn
    cs --> kafka[("Kafka:<br/>Confluent, then MSK")]
    ts --> kafka
    kafka --> worker["Worker and SSE:<br/>account-opening form, live status"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Five Microservices for the Utkarsh Neobank — Action.excalidraw]]
> [[Five Microservices for the Utkarsh Neobank — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Delivered | Onboarding, KYC, account opening, FT, beneficiaries, cards, statements, notifications, SSE, admin workbench |
| Volume | ~1,698 commits across 5 services (638 / 450 / 478 / 130 / 2) |
| Go-live | Platform live handling onboarding, fund transfers, card management and statements |
| Engineering baseline | Jest + Sonar quality gate + ECR/secret scanning on all Utkarsh services; structured logging everywhere |
| Customers onboarded / transfers per day | `<add metric>` |
| Incident count or p95 latency of FT | `<add metric>` |

## Reflection

> [!todo] Fill in from memory
> What would you change about the service boundaries? Where did the BFF take on more than validation? What was the hardest production problem, and what did the memory issue turn out to be?

One observation the record supports: the daily-limit logic appears in both the BFF and the transaction service. A rule in two places is a future inconsistency; "the BFF validates shape, services validate meaning" is the line I would draw on day one of the next platform.

## 30-second version

I was the primary developer on the NestJS services behind Niyo's Utkarsh neobank — about 1,700 commits over thirteen months — building onboarding with eKYC and video KYC, NEFT and IMPS transfers with limits and OTP, card controls, statements, and real-time updates over Kafka and SSE. I also set up the baseline they share: structured logging, probes, Jest, and pipelines with a Sonar quality gate and secret scanning.

## 2-minute version

In June 2023 Niyo began building a neobank with Utkarsh Small Finance Bank, and I was the primary developer on its backend for the next thirteen months.

There are five services. A BFF owns request validation, error wording and aggregation for the mobile app. A customer service holds onboarding — registration, eKYC OTP, PAN, video KYC, account opening, with nominee, guardian and minor rules and pincode serviceability. A transaction service holds money movement — NEFT, IMPS and internal transfers, a ₹5 lakh daily cap, duplicate-reference prevention, a cooldown for new beneficiaries. A card service handles card details, PIN and channel locks. And I made a small fix in the bank connector.

Document work runs asynchronously: the account-opening form is produced by a Kafka consumer in a separate worker, delivered to the bank by SFTP and copied to S3. Real-time status reaches the app through an SSE service fed by Kafka.

Alongside the features I put the same operational layer on each service: a structured logger, an access log that does not record headers, health probes, Jest with mocked external APIs, and Bitbucket pipelines with a Sonar quality gate, image scanning and secret scanning.

`<Result: go-live, customers onboarded, transfers per day.>` What I would change is to draw the line between BFF and services earlier: the daily-limit logic ended up in both.

## Follow-up probes

- **"Why a BFF? Isn't it an extra hop?"** → One place for validation and error wording for one client; the hop cost is small next to bank-connector latency. Say when you would not use one.
- **"How did you split the services — by what rule?"** → By risk and change rate: money movement isolated; onboarding changes often; cards talk to a different bank system.
- **"What did the bank constrain?"** → Narration length, same-bank NEFT/IMPS restrictions, AOF via SFTP, limits. Be ready to name which were bank rules vs product rules.
- **"What was your role versus the team's?"** → Primary developer on four services. State the real team shape exactly: who led, who owned the connector, who else committed.
- **"How did you test with a real bank?"** → Mocks for all externals in Jest; staging against the bank's UAT; demo-auth fix in the connector for staging.
- **"What about the Datadog add-then-remove?"** → Know the real reason it was removed; "we tried it and backed it out" is a fine answer if you can say why.
- **"Biggest production problem?"** → Memory issue chased with heap snapshots; pipeline memory tuning; environment-specific Kafka broker config failures.
- **"How many customers?"** → `<add metric>`.

## Questions this story answers

- [[Walk Me Through Your Resume]]
- [[A System You Own End to End]]
- [[Working With Another Team]]
- [[A Time You Made a Trade-off]]
- [[Your Strengths]]
- [[Why Fintech]]
- [[A Project You Are Most Proud Of]]
- [[A Time You Learned Something Quickly]]
- [[Prioritising When Everything Is Urgent]]
- [[Tell Me About Yourself]]
- [[Why Are You Leaving Niyo]]
- [[Why This Company]]

## Evidence to confirm

- [ ] Commit counts per service (638 / 450 / 478 / 130 / 2) and the ~1,698 total
- [ ] Who else contributed to each service and the tech lead's role in service boundaries
- [ ] Go-live date and which features were in the first release
- [ ] Customers onboarded and transfers per day at peak
- [ ] That Datadog tracer was removed for cost/value reasons (sources say "removed", not why)
- [ ] Whether the daily FT limit was enforced in both BFF and transaction service at the same time
- [ ] The team shape: lead, other engineers, who owned the connector
- [ ] What the memory issue was, and what the heap snapshots showed
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Ownership]], [[Technical Trade-offs]], [[Communication & Stakeholders]]
- Stories: [[Fund Transfers with Limits, OTP and Duplicate Prevention]], [[Account Opening Form PDF Pipeline]], [[Real-Time Events with Kafka MSK and SSE]], [[Building Bharat Agent Onboarding from Scratch]]
- Frameworks: [[Resume Walkthrough Script]], [[Answer Timing & Structure]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I draw the five-service diagram from memory in 60 seconds, with the Kafka worker?
- [ ] Which one decision here would I defend hardest, and which would I reverse?
