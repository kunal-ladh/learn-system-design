---
title: Lambda to Kubernetes Consolidation
type: story
project: NSDL Payments Bank
period: "Feb 2025 – Jan 2026"
themes: [Technical Trade-offs, Migrations & Modernisation]
verified: false
tags: [story, technical-trade-offs, migrations-modernisation]
aliases: [Lambda to K8s story, NSDL consolidation, Serverless vs containers story]
priority: medium
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[NSDL Payments Bank Services and S2S Callbacks]]", "[[Facets Cloud Migration of Agent Onboarding]]", "[[NSDL Error Handling and Kafka Retry Hardening]]", "[[Technical Trade-offs]]", "[[Migrations & Modernisation]]"]
summary: "Kunal's serverless-versus-containers story: the NSDL customer service ran as a Spring Boot application on a 7 GB AWS Lambda with SnapStart; he led its consolidation onto Kubernetes through Facets Cloud as separate API and worker deployments, kept the Lambda for the two jobs it suits (the IP-whitelisted S2S callback and SQS processing), ran both in parallel through the transition, and fixed the probe and secrets problems the move surfaced."
created: 2026-11-19
updated: 2026-11-20
---

# Lambda to Kubernetes Consolidation

> [!abstract] Headline result
> I led the consolidation of the NSDL Payments Bank customer service from a Spring Boot application running on a 7 GB AWS Lambda onto Kubernetes via Facets Cloud — a multi-module service with separately deployed API and worker — while keeping the Lambda for the server-to-server callback and SQS processing where it still fits, and running both in parallel until the cut-over was safe.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The best trade-off story I have is moving a Java service off Lambda — not because serverless is bad, but because a 7 GB Spring Boot Lambda was the wrong shape for most of what it did, and the right shape for two things I deliberately left there."

## Situation

Niyo's NSDL Payments Bank integration ran across four repositories: a customer service on Kubernetes, a customer service on AWS Lambda (Spring Boot 3 on the AWS Serverless Java Container, 7,012 MB of memory, SnapStart enabled to cut cold starts, private and public API Gateways, VPC-attached), an NSDL Lambda and a cron Lambda. The Lambda customer service carried the bank-facing paths: the S2S callback behind an IP-whitelisted gateway and, from July 2025, SQS-driven processing with a 15-minute queue timeout. The rest of the platform was standardising on Facets Cloud for deployment, with secrets in AWS Secrets Manager and Datadog for observability. Two ways of running the same domain meant two pipelines, two secrets models and two sets of failure modes.

## Task

I owned the service-side work for the consolidation: the Kubernetes deployment shape for the customer service (API and worker), the Facets migration (BHAR-566, September 2025 to January 2026), the secrets and network changes, and what should stay on Lambda `<confirm whose decision that was — yours, your lead's, or a shared one — and who owned Facets and the cluster>`.

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Decided what the Lambda was actually good at.** A callback endpoint that the bank calls occasionally, behind an IP allow-list, and a queue consumer with bounded concurrency are a natural fit for Lambda. A long-lived Spring Boot API with Kafka consumers is not: Kafka consumers want a process that stays up, and a 7 GB function with SnapStart is a workaround for start-up cost, not a design. So the rule was: request/response API and Kafka workers go to Kubernetes; the S2S callback and SQS processing stay.
2. **Shaped the Kubernetes service as API + worker.** The Kubernetes customer service is a multi-module Maven build (application, commons, services, worker) deployed as two Facets services — `niyo-nsdl-cs-api` and `niyo-nsdl-cs-worker` — so the API and the background processing scale and fail independently.
3. **Made the pods honest about health** before trusting them with traffic: a health endpoint with readiness, liveness and startup probes (BHAR-536), a readiness probe that bypasses the Istio sidecar (BHAR-429), and — when probes still flapped after the Facets move — the metrics port split from the application port, which is what finally fixed the restarts.
4. **Moved the build and deploy** to Google JIB multi-arch images on a distroless Java 17 base, pushed to ECR from Bitbucket Pipelines with OIDC, and deployed with `facetsctl`; kept a separate pipeline path for `prod-` branches and a beta deploy step for testing production branches.
5. **Moved secrets and network paths**: Kafka credentials and API keys into AWS Secrets Manager (prod only at first, on purpose), removed keys from config files to satisfy the git secret scan, switched the PII Vault and customer-service calls to VPC endpoints, and sent `x-api-key` on the internal endpoint only in production.
6. **Ran both in parallel** through the transition, pointing the Kubernetes service at the Lambda's VPC endpoint for the paths that stayed there, and moved one environment at a time rather than in one step.
7. **Tuned what stayed on Lambda** instead of ignoring it: SQS listener with a 15-minute timeout, reserved concurrency of 3 in production (removed two days later — know why before you tell this), API Gateway logs, CloudWatch retention policy, and all sensitive values moved to Secrets Manager (BHAR-629).

```mermaid
flowchart LR
    bank["NSDL bank"] -->|"S2S callback<br/>IP allow-list"| gw["API Gateway"]
    gw --> lam["CS Lambda<br/>callback + SQS"]
    q[("SQS queue")] --> lam
    app["App / internal callers"] --> api["CS API pod<br/>Facets, K8s"]
    kafka[("Kafka")] --> wrk["CS worker pod<br/>Facets, K8s"]
    api -->|"VPC endpoint"| lam
    api --> mongo[("MongoDB")]
    wrk --> mongo
    lam --> mongo
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Lambda to Kubernetes Consolidation — Action.excalidraw]]
> [[Lambda to Kubernetes Consolidation — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).


## Result

| What | Evidence from the sources |
|---|---|
| Outcome | Customer service runs on Kubernetes via Facets as separate API and worker deployments; Lambda retained for S2S callbacks and SQS processing |
| Transition | Both versions maintained in parallel during the move |
| Cut-over order (UAT → beta → prod) and dates | `<add metric>` |
| Problems surfaced and fixed | Readiness/liveness failures (fixed by separating the metrics port), secret-scan findings, test failures after the architecture change |
| Scope | Facets migration BHAR-566 ran September 2025 – January 2026 across the Kubernetes service, the Lambda and the NSDL Lambda |
| Cold-start or latency change for the moved paths | `<add metric>` |
| Monthly cost before and after (7 GB Lambda vs pods) | `<add metric>` |
| Incidents during cut-over | `<add metric>` |

## Reflection

The lesson I took is that "serverless or containers" is a per-workload question, not a per-service one. The first shape — a whole Spring Boot service inside a large Lambda — optimised for not running servers and paid for it in memory, start-up tricks and a second operational model. What I would do differently is write the placement rule down at the start: event-shaped and spiky goes to Lambda, long-lived and connection-holding goes to pods. I would also have separated the metrics port before the migration rather than discovering it through restarting pods.

## 30-second version

Our NSDL customer service was a Spring Boot app on a 7 GB Lambda with SnapStart. I led moving it to Kubernetes through Facets as separate API and worker deployments, because Kafka consumers and a long-lived API want a process that stays up. I kept the Lambda for the two things it suits — the bank's IP-whitelisted callback and SQS processing — ran both in parallel, and fixed the probe and secrets issues the move exposed.

## 2-minute version

The NSDL integration had the same domain running two ways: a customer service on Kubernetes and another on AWS Lambda — Spring Boot inside a 7 GB function, with SnapStart to make cold starts tolerable. When the platform standardised on Facets Cloud, I owned the service side of consolidating them. I started with a placement rule rather than a migration plan: the bank's server-to-server callback, which arrives occasionally through an IP-whitelisted gateway, and SQS-driven processing with bounded concurrency are a good fit for Lambda; a long-lived API and Kafka consumers are not. So those two stayed, and everything else moved to a multi-module service deployed as an API and a worker that scale separately. Before sending traffic I made health honest — readiness, liveness and startup probes, a readiness check that bypasses the Istio sidecar — and when pods still restarted after the Facets move I found the metrics endpoint was sharing the application port and split it out, which fixed it. I moved builds to JIB multi-arch distroless images, secrets to AWS Secrets Manager in production first, and network paths to VPC endpoints. We ran both versions in parallel and cut over one environment at a time. What I learnt is that the serverless decision is per workload, and that I should have written the placement rule down on day one.

## Follow-up probes

- **"Why was it on Lambda in the first place?"** → Say what you know and no more: the bank-facing callback and scheduled sync jobs were Lambda-shaped and the service grew around them. Confirm the history before the interview.
- **"Why not move everything to Kubernetes?"** → The callback is spiky, isolated and already behind an IP-whitelisted API Gateway; moving it adds an always-on ingress path for no gain. SQS with reserved concurrency gives back-pressure for free.
- **"What does SnapStart do, and why was 7 GB needed?"** → Snapshot of the initialised JVM restored on cold start; memory sized for Spring context plus crypto and Mongo client — and CPU scales with memory on Lambda.
- **"How did you cut over safely?"** → Parallel run, per-environment, the Kubernetes service calling the Lambda through its VPC endpoint for retained paths; health probes before traffic.
- **"What broke?"** → Readiness/liveness flapping until the metrics port was separated; secret-scan findings; tests after the module split.
- **"What was your role versus the platform's owners?"** → I did the service side: modules, probes, pipeline, secrets wiring, cut-over. Say exactly who owned Facets and the cluster.
- **"How do you decide Lambda versus pods today?"** → Event-shaped, spiky, short-lived → Lambda; long-lived connections, consumers, steady load → pods.

## Questions this story answers

- [[A Time You Made a Trade-off]]
- [[A Migration You Led]]
- [[A Technical Decision You Regret]]
- [[Simplifying Something Complex]]
- [[A Time You Learned Something Quickly]]
- [[Deciding What Not to Build]]
- [[A Time You Said No]]

## Evidence to confirm

- [ ] Which service existed first and which paths actually moved from the Lambda to Kubernetes (the two repos' histories overlap)
- [ ] The real drivers discussed at the time: cost, cold starts, operational consistency, Kafka consumers
- [ ] Lambda memory (7,012 MB) and that SnapStart was enabled in production
- [ ] Reserved concurrency: set to 3 for prod on 15 July 2025, removed on 17 July 2025 — and why
- [ ] Cost and latency before/after, if anyone measured them
- [ ] Cut-over dates per environment and whether any incident occurred
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Technical Trade-offs]], [[Migrations & Modernisation]]
- Stories: [[NSDL Payments Bank Services and S2S Callbacks]], [[Facets Cloud Migration of Agent Onboarding]], [[NSDL Error Handling and Kafka Retry Hardening]], [[Security Remediation Waves]]
- Frameworks: [[STAR Method for SDE-2]], [[Follow-up Probes and How to Handle Them]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I state Lambda's limits from memory (15-minute timeout, concurrency model, cold starts) and what SnapStart restores?
- [ ] If asked "would you put a new Java API on Lambda today?", what is my one-sentence rule?
