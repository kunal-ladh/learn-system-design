---
title: Facets Cloud Migration of Agent Onboarding
type: story
project: Bharat Agent Onboarding
period: "Sep 2025 – Jan 2026"
themes: [Migrations & Modernisation, Reliability & Incidents]
verified: false
tags: [story, migrations-modernisation, reliability-incidents]
aliases: [Facets migration story, BHAR-575 story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Building Bharat Agent Onboarding from Scratch]]", "[[Lambda to Kubernetes Consolidation]]", "[[Migrations & Modernisation]]", "[[Reliability & Incidents]]"]
summary: "Kunal moved the agent-onboarding service from hand-maintained Kubernetes YAML to Facets Cloud orchestration (sixty-plus commits, September 2025 to January 2026), bringing Datadog APM, AWS Secrets Manager and a separate metrics port for health checks with it — and then led the same migration on four more services."
created: 2026-11-04
updated: 2026-11-20
---

# Facets Cloud Migration of Agent Onboarding

> [!abstract] Headline result
> I migrated the agent-onboarding service from raw Kubernetes manifests to Facets Cloud — sixty-plus commits between September 2025 and January 2026 — with Datadog APM, secrets in AWS Secrets Manager and a pipeline that deploys through facetsctl; fixed the readiness and liveness failures by separating the metrics port; and then led the same migration on VAS, the NSDL customer service, the inventory manager and the ledger service.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The migration I would point to is moving a live banking service from hand-written Kubernetes YAML to a platform — Facets Cloud — without a maintenance window, and using the move to fix secrets, observability and health checks at the same time."

## Situation

The agent-onboarding service was deployed from raw Kubernetes YAML, one set per environment. The Bharat services were moving to Facets Cloud for deployment orchestration `<confirm who decided that, and why>`. This service's migration (BHAR-575) ran from September 2025 to January 2026 on a live service, with a Bitbucket pipeline that pushes to ECR using OIDC. Datadog APM came in with the same move.

## Task

I did this service's migration — the pipeline, the container build, the Facets project and service configuration, secrets, observability and the releases — and then led the same migration on VAS, the NSDL customer service, the inventory manager and the ledger service. `<Add who provisioned the Facets environments and who you worked with.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Moved configuration to Facets-managed config and secrets to AWS Secrets Manager**, behind an `AwsSecretManagerInfoRegistry` loader. Kafka credentials come from Secrets Manager rather than from Facets, and the long-codes API key moved there too.
2. **Rewrote the Bitbucket pipeline**: multi-arch images with Google Jib (amd64 and arm64), push to ECR with OIDC and no static credentials, deployment with the `facetsctl` CLI, separate manually triggered UAT and production steps, and a Facets release sync for each.
3. **Introduced Datadog APM** — the Java agent, the API client and a small metrics service — and **separated the metrics port (8081) from the application port**, which is what fixed the readiness and liveness check failures.
4. **Updated the base URLs of every dependent service** — JWT, the PDF converter, the NSDL Lambda and others — and configured VPC endpoints for internal calls.
5. **Fixed what the move surfaced**: an image-tag issue in the Facets deployment pipeline and a Secrets Manager ARN issue.
6. **Deleted the legacy Kubernetes files** once the service was on Facets — which also resolved Sonar hotspots that the manifests had been raising.
7. **Led the same migration on four more services**: VAS (BHAR-568, BHAR-569), the NSDL customer service (BHAR-566), the inventory manager (BHAR-574) and the ledger service (BHAR-592).

One thing to own: while debugging secret loading I logged the loaded secrets, and removed that logging afterwards.

```mermaid
flowchart LR
    yaml["Raw Kubernetes YAML<br/>per environment"] --> cfg["Config to Facets;<br/>secrets to Secrets Manager"]
    cfg --> pipe["Pipeline: Jib multi-arch,<br/>ECR by OIDC, facetsctl"]
    pipe --> dd["Datadog APM;<br/>metrics on port 8081"]
    dd --> uat["UAT release"]
    uat --> prod["Production release"]
    prod --> del["Delete legacy<br/>Kubernetes files"]
    del --> more["Same migration on<br/>four more services"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Facets Cloud Migration of Agent Onboarding — Action.excalidraw]]
> [[Facets Cloud Migration of Agent Onboarding — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Scope | 60+ commits, Sep 2025 – Jan 2026 (BHAR-575) |
| Platform outcome | Service on Facets Cloud with Datadog APM, secrets in ASM, legacy YAML removed |
| Reliability | Readiness/liveness failures resolved by metrics-port separation; no customer-facing outage recorded in the sources |
| Beyond this service | The same migration led on 4 more services (VAS, NSDL CS, inventory manager, ledger) |
| Downtime during cut-over | `<add metric>` |
| Deploy lead time before vs after | `<add metric>` |

## Reflection

> [!todo] Fill in from memory
> In what order did the environments move, and how long did each run before the next? Was there any downtime at cut-over? When exactly were the old manifests deleted? Was the sequence written down for the other four services?

Two things the record supports. Health checks failed on the new platform until metrics had their own port — something I would now separate before a migration rather than discover through restarting pods. And I logged loaded secrets to debug the Secrets Manager loader and removed it later; logging a key's name would have answered the same question, and that kind of debugging should never reach a shared branch.

## 30-second version

I moved the live agent-onboarding service from hand-maintained Kubernetes YAML to Facets Cloud — sixty-plus commits over about five months — bringing in Datadog APM and AWS Secrets Manager, and fixing the health-check failures that appeared by putting metrics on a separate port. Then I led the same migration on four more services.

## 2-minute version

Between September 2025 and January 2026 I migrated the agent-onboarding service, which was live, from per-environment Kubernetes YAML to Facets Cloud.

Configuration moved to Facets-managed config, and secrets — Kafka credentials, API keys — to AWS Secrets Manager behind a central loader. I rewrote the Bitbucket pipeline to build multi-arch images with Jib, push to ECR using OIDC, and deploy with facetsctl in separate, manually triggered UAT and production steps.

The same move introduced Datadog APM, and that is where the first real problem appeared: readiness and liveness checks failed until I moved metrics onto their own port, 8081. I also updated the base URLs of every service this one depends on, set up VPC endpoints for internal calls, and fixed two pipeline problems — an image tag and a Secrets Manager ARN.

Once the service was running on Facets I deleted the old manifests, which also cleared the Sonar hotspots they had been raising.

Then I led the same migration on VAS, the NSDL customer service, the inventory manager and the ledger service `<what carried over, and what was different each time>`.

`<Result: downtime, deploy lead time before and after.>` One thing I got wrong: I logged loaded secrets while debugging and removed it afterwards. I treat any debugging in security-sensitive code as something that needs its own review now.

## Follow-up probes

- **"Why not Facets env vars for secrets?"** → Uniform secret source across environments and rotation without redeploy; mention the trade-off (an extra runtime dependency on ASM at startup).
- **"What exactly broke the probes?"** → Metrics and app traffic on one port under the new ingress; the fix was a dedicated management port. Be able to name the probe paths.
- **"How did you avoid downtime?"** → Say what actually happened at cut-over, in order, and what the rollback would have been. Do not claim a soak or a rehearsal you did not do.
- **"What was your role versus the platform's owners?"** → I did the service-side changes and the releases; say exactly who provisioned the environments.
- **"Did anything else change in the same move?"** → Base URLs for every dependency, including JWT. Say whether any authentication change was bundled in, and whether you would separate it.
- **"How did you decide the service order across the five migrations?"** → `<add metric>` — recall the actual order and reason (risk, traffic, team availability).
- **"What did the logged-secrets slip teach you?"** → Debug logging of credentials must never merge. Know whether the secrets were rotated, and what check exists now.

## Questions this story answers

- [[A Migration You Led]]
- [[A Time You Improved a Process]]
- [[Taking Ownership of Something Broken]]
- [[Handling On-Call and Incidents]]
- [[How You Estimate Work]]
- [[Influencing Without Authority]]
- [[Prioritising When Everything Is Urgent]]

## Evidence to confirm

- [ ] 60+ commits on BHAR-575 between Sep 2025 and Jan 2026
- [ ] The order in which the five services were migrated and roughly how long each took
- [ ] Whether there was any customer-visible downtime at cut-over (sources say none recorded)
- [ ] Metrics port 8081 and the exact probe paths
- [ ] That legacy K8s files were deleted after PROD stability, not before
- [ ] Deploy frequency or lead time before vs after Facets
- [ ] The order and timing of the UAT and production moves, and when the old manifests were deleted
- [ ] Whether the logged secrets were rotated
- [ ] Whether the migration steps were written down for the other services
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Migrations & Modernisation]], [[Reliability & Incidents]]
- Stories: [[Building Bharat Agent Onboarding from Scratch]], [[Lambda to Kubernetes Consolidation]], [[Observability Uplift with Datadog and OpenTelemetry]], [[Security Remediation Waves]], [[Ledger Service Java 8 to 17 Migration]]
- Frameworks: [[Follow-up Probes and How to Handle Them]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I explain in one sentence what Facets Cloud adds over plain Helm/K8s to someone who has never used it?
- [ ] What was the rollback plan, in concrete steps, and did I ever exercise it?
