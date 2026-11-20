---
title: Greenfield Lending Offers Service
type: story
project: OA Lending Offers Service
period: "Nov 2024 – Jun 2025"
themes: [Ownership, Ambiguity & Prioritisation, Customer & Business Impact]
verified: false
tags: [story, ownership, ambiguity-prioritisation, customer-business-impact]
aliases: [Lending offers story, ABFL offers story, Greenfield service story, Service decommissioning story]
priority: medium
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Building Bharat Agent Onboarding from Scratch]]", "[[Real-Time Events with Kafka MSK and SSE]]", "[[Five Microservices for the Utkarsh Neobank]]", "[[Ownership]]", "[[Ambiguity & Prioritisation]]"]
summary: "Kunal's whole-lifecycle story: a personal-loan offers service for the Aditya Birla Finance partnership that he created from an empty repository — project skeleton, CSV offer ingestion from S3, offer-expiry rules, loan status tracking, an EMI-date calculation, consent capture with SSE and Kafka, pipelines and Kubernetes for three environments — took to production, and seven months later shut down cleanly when the business need changed."
created: 2026-11-19
updated: 2026-11-20
---

# Greenfield Lending Offers Service

> [!abstract] Headline result
> I built the personal-loan offers service for the Aditya Birla Finance (ABFL) partnership from an empty repository to production — offer ingestion from partner CSV files in S3, offer and loan-status APIs, an EMI-date calculation, consent capture with SSE and Kafka, and the full pipeline and Kubernetes set-up for UAT, beta and prod — and later decommissioned it gracefully when the business need changed.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "I have taken one service through its entire life — first commit, production, and switch-off — in seven months, and the switch-off taught me as much as the build."

## Situation

In November 2024 Niyo needed to show pre-approved personal-loan offers from a lending partner, ABFL, to its customers. The partner's side of the contract was a file: offers arrive as CSV, with the partner's own column names, status values and expiry rules. There was no existing service for it, the file format and statuses were not fully pinned down, and the feature needed to exist in three environments with the same compliance gates (Sonar, Trivy, secret scanning) as every other service. I was building the agent-onboarding service at the same time.

## Task

I owned the service end to end (GO-28314, GO-28430, GO-34312, GO-37835): choosing the stack, the project skeleton, the ingestion and APIs, the deployment for UAT, beta and production, later the consent-capture flow — and, in June 2025, shutting it down.

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Started with a skeleton that could pass review on day one**: Spring Boot 3 on Java 17, MongoDB for the flexible offer documents, S3 for the partner files, Retrofit for outbound calls, structured JSON logging, Swagger, Spring Security, an exception-handler framework, Docker. Review feedback shaped two defaults I kept — the Retrofit client as a singleton, and deleting unused methods and constants rather than leaving them "for later".
2. **Separated the partner's vocabulary from ours.** CSV column names live in one mapping; the domain model uses our names, so a change in the partner's headers touches one class. It is the decision in the service I would repeat everywhere.
3. **Handled the ambiguity in the data explicitly rather than optimistically**: raw partner status is stored as received and mapped to our status (defaulting to `PENDING` at first; incorrect values later defaulted to `ACTIVE` — know the business rule behind that), offer-expiry rules are a named function, empty or malformed rows fail with a file-parse error and the right status code instead of a 500.
4. **Built the customer-facing read path** — the "get personal loan details" API with offered and availed loan fields, a work-bench response for operations — and an EMI-date calculation, implemented and tested, using `LocalDateTime` rather than `Instant` for the partner's dates (be ready to say why).
5. **Stood up delivery from nothing**: Bitbucket pipeline with UAT → beta → prod stages, Kubernetes manifests per environment, OIDC role for AWS access instead of static keys, environment-specific S3 configuration, liveness and readiness probes on `/public/v1/health`, and a first production deploy step.
6. **Added consent capture when the product needed it** (March 2025): a consent API, Server-Sent Events for the real-time update to the app — reusing the pattern from the Utkarsh platform — and a Kafka producer for the consent event.
7. **Decommissioned deliberately** (June 2025): scaled every deployment to zero replicas rather than deleting anything in a hurry, and upgraded Spring Boot to clear the open Trivy findings first, so the repository was not left as a known-vulnerable artefact that someone might redeploy.

```mermaid
flowchart LR
    abfl["ABFL offer file<br/>CSV"] --> s3[("S3 bucket")]
    s3 --> ing["Ingestion<br/>CSV mapping + rules"]
    ing --> db[("MongoDB<br/>offers, status")]
    app["Customer app"] --> api["Loan details API<br/>EMI dates"]
    api --> db
    app --> consent["Consent capture API"]
    consent --> sse["SSE update"]
    consent --> kafka[("Kafka<br/>consent event")]
    wb["Work-bench"] --> api
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Greenfield Lending Offers Service — Action.excalidraw]]
> [[Greenfield Lending Offers Service — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Delivered | Greenfield service, ~100–121 commits, Nov 2024 – Jun 2025; live in production |
| Core | CSV offer ingestion from S3, offer expiry rules, loan status tracking, EMI-date calculation, loan details and work-bench APIs |
| Later | Consent capture with SSE and Kafka (Mar 2025) |
| Delivery | Pipeline and Kubernetes for UAT, beta, prod; OIDC; probes |
| End of life | Replicas set to zero for all pods; Spring Boot upgraded for Trivy compliance before shutdown (Jun 2025) |
| Offers ingested / customers shown an offer | `<add metric>` |
| Loans taken through the flow | `<add metric>` |
| Time from first commit to first production deploy | `<add metric>` |

## Reflection

The uncomfortable part of this story is that the service was switched off seven months after it started. I do not think the engineering was wasted — the habits carried into other services — but it is fair to ask whether three environments, a full pipeline and Kafka were more surface than the outcome justified. Before the first commit of the next greenfield service I would ask two questions: what number makes this a success, and what is the cheapest version that tells us. I would still decommission the same way: scale to zero, clear the vulnerabilities, leave it boring.

## 30-second version

I built a personal-loan offers service for a lending partnership from an empty repo: partner CSV files from S3, offer and status APIs, an EMI-date calculation, consent capture with SSE and Kafka, and the pipeline and Kubernetes for three environments. It went to production, and seven months later the business changed direction, so I shut it down properly — scaled to zero, vulnerabilities cleared first. It is the one service I have owned from first commit to switch-off.

## 2-minute version

In late 2024 Niyo wanted to show pre-approved personal-loan offers from a lending partner, Aditya Birla Finance. The partner's interface was a CSV file with their own column names, statuses and expiry rules, and not all of that was settled. I owned the service from the first commit. I chose a conventional stack — Spring Boot 3, MongoDB for the offer documents, S3 for the files — and made one structural decision early: the partner's vocabulary stays at the edge. CSV field names are mapped in one place and the domain uses our names, so when a header changed, one class changed. I was explicit about the unknowns: the raw partner status is stored as received and mapped by a named rule, expiry is a function with tests, and a malformed file returns a parse error with the right status code rather than a 500. On top of that sits the loan-details API with an EMI-date calculation. I also built the delivery path from nothing: a three-stage pipeline, Kubernetes manifests, OIDC instead of static AWS keys, health probes. In March I added consent capture with Server-Sent Events and a Kafka event. In June the business need changed and the service was retired. I scaled it to zero rather than deleting it and upgraded Spring Boot first so nothing vulnerable was left lying around. My honest reflection is about scope: next time I ask what success looks like before building three environments' worth of service.

## Follow-up probes

- **"Why was it shut down?"** → "Business needs changed" is what the record says; know the real reason and say it without blaming anyone.
- **"What would you have built instead, knowing that?"** → A scheduled job and one read API inside an existing service; no Kafka until there was a consumer.
- **"Why MongoDB and not a relational store for loan data?"** → Offer documents with partner-defined, changing fields; no cross-entity transactions in scope. Say what would change your mind (repayments, ledgers).
- **"How did you handle a bad file?"** → Parse error with a specific status code, no partial ingestion surprises; say exactly whether ingestion is all-or-nothing — confirm.
- **"Why default an unknown status to ACTIVE?"** → Know the business rule behind it and who agreed it; an unexplained default on loan status is a red flag.
- **"What did review change?"** → Singleton HTTP client; removal of unused code — small things that set the service's defaults.
- **"How do you decommission a service?"** → Confirm no callers, scale to zero, keep data per retention rules, clear security findings, remove alerts and pipelines, document.
- **"Your role versus the team's?"** → Sole developer on the service; PM and partner owned the contract; reviewers on PRs.

## Questions this story answers

- [[Handling Ambiguous Requirements]]
- [[A System You Own End to End]]
- [[Deciding What Not to Build]]
- [[A Technical Decision You Regret]]
- [[Going Beyond Your Role]]
- [[Working With a Banking Partner API]]
- [[A Time You Learned Something Quickly]]
- [[A Time You Disagreed With a Product Decision]]
- [[Receiving Critical Feedback]]

## Evidence to confirm

- [ ] Commit count (the two source documents say ~100+ and 121) and dates (26 Nov 2024 – 13 Jun 2025)
- [ ] Why the service was decommissioned, in one honest sentence
- [ ] Usage numbers: offers ingested, customers reached, loans availed
- [ ] The agreed rule behind "default incorrect loan status to ACTIVE" and who agreed it
- [ ] Whether ingestion was all-or-nothing per file
- [ ] What happened to stored data and consent records at decommissioning
- [ ] Whether consent capture reached production
- [ ] Whether anyone else committed to the service ("sole developer" must be exactly true)
- [ ] Why `LocalDateTime` was chosen over `Instant`
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Ownership]], [[Ambiguity & Prioritisation]], [[Customer & Business Impact]]
- Stories: [[Building Bharat Agent Onboarding from Scratch]], [[Real-Time Events with Kafka MSK and SSE]], [[Five Microservices for the Utkarsh Neobank]], [[Pushing Back on Scope or Deadline]]
- Frameworks: [[STAR Method for SDE-2]], [[Story Selection Matrix]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] What is my one-sentence answer to "was it a failure?"
- [ ] Which two questions would have changed the scope if I had asked them in week one?
