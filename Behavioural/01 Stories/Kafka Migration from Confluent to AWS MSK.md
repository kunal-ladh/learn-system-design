---
title: Kafka Migration from Confluent to AWS MSK
type: story
project: Bharat Customer Service & VAS
period: "Feb 2025 – May 2025"
themes: [Migrations & Modernisation, Technical Trade-offs]
verified: false
tags: [story, migrations-modernisation, technical-trade-offs]
aliases: [Kafka cluster migration story, MSK story, ZSTD story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Kafka Consumer Rebalancing Incident]]", "[[Bulk Transaction Sync with Rate Limiting]]", "[[Migrations & Modernisation]]", "[[Technical Trade-offs]]"]
summary: "Kunal moved the Kafka connectivity of six-plus Bharat and NSDL services, in Java and Node, to new clusters — refactoring each service's Kafka configuration, setting security per environment, validating with temporary test APIs that were removed afterwards — and standardised ZSTD compression across producers; the ledger service's migration is recorded as having no message loss."
created: 2026-11-04
updated: 2026-11-20
---

# Kafka Migration from Confluent to AWS MSK

> [!abstract] Headline result
> Across the Bharat customer service, VAS, the ledger service, the inventory manager, agent onboarding and the NSDL services I moved Kafka connectivity to the new clusters — refactoring each service's Kafka configuration, validating with temporary test APIs that were deleted afterwards — and then standardised ZSTD compression across producers.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "A migration where the risk was invisible until it bit you: moving six services from Confluent Kafka to AWS MSK, in two languages, without losing a message — the work was mostly in configuration discipline and validation, not in code."

## Situation

In early 2025 the Kafka clusters behind the Bharat and NSDL services changed; my resume describes the move as Confluent to AWS MSK `<confirm the old and new set-up for each service>`. Every service I worked on produced or consumed on Kafka: the Java services — customer service, ledger service, inventory manager, agent onboarding, the NSDL customer services — and the TypeScript VAS service on KafkaJS. Each carried its own Kafka configuration. The migration (BHAR-337, 339, 342, 344) ran service by service between February and May 2025 while feature work continued, and consumers that handle customer-facing work could not drop messages.

## Task

I did the service-side migration for those services, in Java and in Node: the configuration refactor, the security settings, the validation, and the roll-out by environment. `<Add who provisioned the clusters and topics, and how cut-over timing was agreed.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Refactored each service's Kafka configuration** — the common config beans in the customer service, the config file structure in the inventory manager, config files and constants in VAS, the ledger and the NSDL services — so that the new cluster was a contained change.
2. **Set security per environment**: SASL_PLAINTEXT for UAT and PLAINTEXT for local development on the inventory manager; SSL turned on for VAS.
3. **Migrated UAT first**, and added a beta deploy step to pipelines that lacked one so that the change could be tested there before production.
4. **Validated with temporary test APIs** that published to the new cluster, and removed them after validation — on VAS, the ledger service and others.
5. **Set replica counts per environment on the ledger service**: three for production and beta, one for UAT `<confirm whether this was topic replication or pod replicas>`.
6. **Standardised ZSTD compression across producers in July 2025** — customer service, VAS, ledger, inventory manager, agent onboarding, the NSDL services — and changed the customer service's Kafka serialisation to String.
7. **Cleaned up afterwards**: removed unused topics, removed the topic auto-creation beans from the ledger service, and restored a policy-renewal consumer in VAS that had been removed by accident during the clean-up.

Two shortcuts to be ready for: on VAS an authorisation annotation was temporarily disabled for UAT testing, and the temporary test APIs existed in the codebase until they were removed.

```mermaid
flowchart LR
    cfg["Refactor each service's<br/>Kafka configuration"] --> sec["Security per environment:<br/>SASL, SSL, plaintext"]
    sec --> uat["UAT on the new cluster,<br/>temporary test APIs"]
    uat --> chk{"Consumers healthy?"}
    chk -->|"no"| fix["Fix configuration"]
    fix --> uat
    chk -->|"yes"| beta["Beta"]
    beta --> prod["Production"]
    prod --> clean["Remove test APIs,<br/>unused topics, auto-creation"]
    clean --> zstd["ZSTD compression and<br/>String serialisation"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Kafka Migration from Confluent to AWS MSK — Action.excalidraw]]
> [[Kafka Migration from Confluent to AWS MSK — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Scope | Kafka migrations across 6+ services (Java + Node), UAT → beta → prod |
| Reliability | Zero message loss recorded (ledger service); consumers stable post-migration |
| Standardisation | Kafka configuration refactored per service; ZSTD compression on producers; String serialisation in customer service |
| Hygiene | Test endpoints removed; unused topics and auto-create beans deleted |
| Throughput or bandwidth change from ZSTD | `<add metric>` |
| Cut-over windows per service | `<add metric>` |

## Reflection

> [!todo] Fill in from memory
> How did you know no messages were lost — what did you compare? In what order did producers and consumers switch, and what happened to messages still on the old cluster? Who or what noticed the consumer you removed by accident?

In general terms: the configuration refactor is the real migration — once a service has one place to change, the broker address is trivial. And the accidental removal of a consumer is a reminder that a deletion deserves at least as much review as an addition. A consumer-lag dashboard before the first cut-over is the thing I would insist on now.

## 30-second version

I moved six-plus services — Java on Spring Kafka and Node on KafkaJS — to new Kafka clusters. The work was refactoring each service's Kafka configuration, setting security per environment, validating in UAT with temporary test APIs that I removed afterwards, then beta and production. I then standardised ZSTD compression across producers and cleaned up unused topics. The ledger service's migration is recorded with no message loss `<how it was measured>`.

## 2-minute version

In early 2025 the Kafka clusters behind our Bharat and NSDL services changed, and I did the service side of the move for the ones I worked on — customer service, VAS, ledger, inventory manager, agent onboarding and the NSDL services — in both Java and Node.

Each service carried its own Kafka configuration, so the first step was a refactor: common config beans, a cleaner file structure, constants. Security was set per environment — SASL for UAT, plaintext locally, SSL where it was needed.

Then the roll-out. UAT went first, with temporary test APIs to prove that publishing worked on the new cluster; where a pipeline had no beta step I added one; then production. The test APIs were removed after validation.

Afterwards I removed unused topics and the beans that created topics automatically, and in July standardised ZSTD compression on every producer.

One mistake: during the topic clean-up I removed a policy-renewal consumer and its retry logic, and had to restore them `<who or what noticed>`.

`<Result: how message loss was checked, cut-over dates.>` What I took forward is to have consumer-lag dashboards up before the first cut-over, and to review deletions as carefully as additions.

## Follow-up probes

- **"How did you know you lost no messages?"** → Consumer offsets and lag on both clusters during overlap; test endpoints; say honestly what you measured — `<add metric>`.
- **"Why ZSTD?"** → Better compression ratio for JSON payloads at acceptable CPU; mention the Node codec dependency and image rebuild.
- **"Did producers and consumers switch at the same time?"** → Describe the order per service and how in-flight messages on the old cluster were drained.
- **"What was your role versus the platform's owners?"** → I migrated the services' configuration and ran their cut-overs; say exactly who provisioned clusters, topics and access.
- **"What went wrong?"** → The accidental consumer removal during clean-up is in the record; add any configuration problem you actually hit.
- **"Why remove auto-topic creation?"** → Prevents a typo creating a prod topic; topics are provisioned, not discovered.
- **"How did this relate to the rebalancing incident?"** → Different cause (KafkaJS/base image), but same lesson about lag visibility.

## Questions this story answers

- [[A Migration You Led]]
- [[Working With Another Team]]
- [[A Time You Improved a Process]]
- [[How You Ensure Code Quality]]

## Evidence to confirm

- [ ] That the old clusters were Confluent-hosted and the new ones AWS MSK (resume wording)
- [ ] The list of services migrated and their cut-over dates
- [ ] How message loss was measured (lag, offsets, counts)
- [ ] ZSTD effect on bandwidth/throughput
- [ ] That the BIMA policy-renewal consumer removal was caught before production impact
- [ ] Whether String serialisation change was customer-service only
- [ ] Whether "replica count 3 for prod and beta, 1 for UAT" was topic replication or pod replicas
- [ ] Who or what noticed the removed consumer, and whether anything was affected
- [ ] Who provisioned the clusters and how cut-overs were coordinated
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Migrations & Modernisation]], [[Technical Trade-offs]]
- Stories: [[Kafka Consumer Rebalancing Incident]], [[Bulk Transaction Sync with Rate Limiting]], [[Spring Boot 3 Migration with Zero Downtime]], [[NSDL Error Handling and Kafka Retry Hardening]]
- Frameworks: [[Story Selection Matrix]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I explain consumer-group offset behaviour when switching clusters (fresh group vs copied offsets)?
- [ ] Do I have the ZSTD vs LZ4 vs Snappy trade-off ready in two sentences?
