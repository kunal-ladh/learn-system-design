---
title: Observability Uplift with Datadog and OpenTelemetry
type: story
project: Platform-wide
period: "Nov 2023 – Apr 2026"
themes: [Reliability & Incidents, Ownership]
verified: false
tags: [story, reliability-incidents, ownership]
aliases: [Observability story, Correlation ID story, OpenTelemetry story, Datadog story]
priority: medium
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Kafka Consumer Rebalancing Incident]]", "[[Facets Cloud Migration of Agent Onboarding]]", "[[Security Remediation Waves]]", "[[Reliability & Incidents]]", "[[Ownership]]"]
summary: "Kunal's 'make incidents traceable' story: correlation IDs carried through Node services with AsyncLocalStorage and through Java services with MDC filters and task decorators, structured JSON logs, Datadog APM with metrics kept to production, health-check noise removed and probe ports separated from metrics, and OpenTelemetry annotations added to VAS, ledger and the customer service — driven by a silent insurance-debit failure that took seven pull requests in two days to find by adding logs."
created: 2026-11-19
updated: 2026-11-20
---

# Observability Uplift with Datadog and OpenTelemetry

> [!abstract] Headline result
> Across the Bharat and NSDL services I made a request followable from the API through Kafka to the worker: correlation IDs propagated with AsyncLocalStorage in Node and MDC in Java, structured JSON logs, Datadog APM on the Java services, quieter and more honest health endpoints, and OpenTelemetry annotations on VAS, ledger and the customer service — so that the next silent failure is traced, not guessed.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "I once spent two days and seven pull requests adding log lines to find out why insurance payments were failing silently. Most of my observability work since then is making sure nobody has to debug that way again."

## Situation

The Bharat platform is a set of services — customer service, VAS, ledger, inventory manager, agent onboarding, the NSDL services — that talk over HTTP and Kafka, each with an API process and usually a separate worker. In August 2024 the Acko insurance debit worker in VAS was failing silently (NMB-375): payments were not going through and nothing in the logs said why. The Kafka payload did not carry a correlation ID, so a worker log line could not be tied back to the request that caused it. The same gap existed in different forms elsewhere: worker logs without request context, health checks flooding logs, metrics endpoints sharing a port with the application, and tracing that existed only where someone had added Datadog by hand.

## Task

Observability was not a project with an owner; it was a property of the services I owned. I took it on service by service: make a single customer action traceable across processes, make the logs and probes trustworthy, and move tracing towards a standard (OpenTelemetry) rather than one vendor's agent.

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Fixed the incident the slow way, then fixed the reason it was slow.** For the insurance-debit failure I added logging at each processing level until the fault was visible — the Kafka payload builder was not stringifying `payloadVal` correctly — and fixed the builder. In the same change I added the correlation ID to the payload, so the next failure in that path could be followed from request to worker.
2. **Made correlation IDs automatic in Node** (VAS, and the Utkarsh services before it): the internal logger (`nc-node-logger`) picks the ID from an explicit header first and from AsyncLocalStorage second, so handlers do not pass it by hand; later I fixed the worker context so Kafka-consumer logs carry the ID too.
3. **Did the equivalent in Java**: structured JSON logs through the Logstash encoder, an `MDCFilter` for request context and an `MDCTaskDecorator` so the context survives hand-offs to other threads; on the customer service the customer identifier (CIN) goes into MDC so every line for a customer can be pulled together.
4. **Added Datadog APM where the platform had it** — the Java agent, the API client and a small metrics service on agent onboarding during its Facets migration — and sent Datadog metrics only from production on the ledger and customer services, disabling the agent in UAT and beta on VAS, where it added cost and noise.
5. **Made health signals honest and quiet**: suppressed repetitive health-check log entries on VAS (which had hidden the real signal during the Kafka rebalancing incident), and separated the metrics port from the application port on the services where shared ports made readiness and liveness probes fail.
6. **Added traceability where it was cheap**: a log line before each publish in the ledger's bulk sync; response logging in the NSDL cron Lambda's sync jobs; API Gateway logs and a 30-day CloudWatch retention on the Lambdas — and reduced log volume where it was costing performance in the internal sync API.
7. **Moved towards a standard**: OpenTelemetry annotations on VAS (BHAR-696) and the ledger service (BHAR-700) in April 2026, and on the customer service, complementing the Datadog tracing rather than replacing it overnight; removed Graylog configuration as logging consolidated.

```mermaid
flowchart LR
    req["Request<br/>correlation ID header, or generated"] --> api["API process<br/>ALS (Node) / MDC (Java)"]
    api -->|"ID in payload"| kafka[("Kafka topic")]
    kafka --> wrk["Worker<br/>context restored"]
    api --> logs["Structured JSON logs"]
    wrk --> logs
    api --> tr["Traces: Datadog APM,<br/>OpenTelemetry annotations"]
    wrk --> tr
    logs --> find["One ID finds<br/>every line of a flow"]
    tr --> find
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Observability Uplift with Datadog and OpenTelemetry — Action.excalidraw]]
> [[Observability Uplift with Datadog and OpenTelemetry — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).


## Result

| What | Evidence from the sources |
|---|---|
| Trigger | Acko insurance debit worker failing silently (Aug 2024): 7+ PRs over 2 days to diagnose by adding logs; payload builder fixed, correlation ID added |
| Correlation | AsyncLocalStorage-based propagation in the Node logger (Nov 2023); worker log correlation fixed (Feb 2026); MDC filter and task decorator in Java services; CIN in MDC on the customer service |
| Tracing | Datadog APM on agent onboarding; metrics production-only on ledger and customer service; OpenTelemetry annotations on VAS, ledger, customer service (2026) |
| Signal quality | Health-check log noise suppressed; metrics port separated to fix probe failures |
| Time to diagnose a comparable failure before and after | `<add metric>` |
| Share of services with end-to-end correlation | `<add metric>` |
| Alerts that exist now and did not then (for example consumer lag) | `<add metric>` |

## Reflection

I built this reactively — each improvement followed an incident that needed it — which means the order was set by pain rather than by design. The better version is a short standard applied at service creation: correlation ID in every log line and every message, structured logs, a health endpoint on its own port, traces by default. I also added logs faster than I added alerts; a consumer-lag alert would have shortened the Kafka rebalancing incident more than any log line. And I should be honest that "OpenTelemetry annotations" is the first step of adoption, not the destination: the value arrives when context propagates across Kafka and into one backend.

## 30-second version

After a silent payment failure that took two days of adding log lines to find, I made requests followable across our services: correlation IDs carried automatically — AsyncLocalStorage in Node, MDC in Java — and through Kafka payloads to the workers, structured logs, Datadog APM, quieter health checks on their own port, and OpenTelemetry annotations on three services. The aim was simple: the next silent failure gets traced, not guessed.

## 2-minute version

In August 2024 an insurance-debit worker in our value-added-services backend was failing silently. Payments were not going through and the logs did not say why; the Kafka message carried no correlation ID, so I could not connect a worker log to the request that produced it. I found the cause — a payload builder stringifying a field wrongly — by adding logging level by level, across seven pull requests in two days. I fixed the builder, and in the same change put the correlation ID into the payload. That incident shaped the rest. In our Node services the logger now takes the ID from the request header, or from AsyncLocalStorage, so no handler passes it manually, and later I fixed the worker so consumer logs carry it as well. In the Java services I used structured JSON logs with an MDC filter and a task decorator so the context survives thread hand-offs, and on the customer service the customer identifier is in every line. Where Datadog APM was available I wired the agent in, and kept metrics to production so lower environments stayed cheap and quiet. I removed health-check log spam, which had hidden real signal during a Kafka incident, and separated metrics ports from application ports where probes were failing. This year I added OpenTelemetry annotations to three services as the first step towards vendor-neutral tracing. What I would do differently is start from a standard at service creation instead of improving after each incident — and add alerts as eagerly as I added logs.

## Follow-up probes

- **"What is AsyncLocalStorage and why use it?"** → Node's async context store: a value set at request entry is readable in every awaited call without passing it down; the logger reads it.
- **"How does context cross Kafka?"** → It does not by itself: the ID travels in the message (payload or header) and the consumer restores it into ALS or MDC before handling.
- **"What does `MDCTaskDecorator` solve?"** → MDC is thread-local; executors drop it. The decorator copies the context to the worker thread and clears it afterwards.
- **"Datadog or OpenTelemetry — why both?"** → Datadog was the existing backend; OTel is the instrumentation standard. Annotations first, exporter and propagation next; say where you are.
- **"Logs, metrics, traces — which found the bug?"** → Logs, slowly. A trace with the payload size or an error metric on the worker would have found it faster.
- **"What alerts did you add?"** → Be exact; if consumer-lag alerting is still missing, say it is next.
- **"Why was Datadog disabled in lower environments?"** → Cost and noise; the trade-off is that a problem visible only under tracing is not caught before production.
- **"Your role versus the platform's owners?"** → I instrumented and fixed the services; say exactly who ran Datadog and the collectors.

## Questions this story answers

- [[A Time You Improved a Process]]
- [[The Hardest Bug You Debugged]]
- [[Handling On-Call and Incidents]]
- [[Going Beyond Your Role]]
- [[A Production Incident You Handled]]
- [[How You Ensure Code Quality]]
- [[How You Keep Up With Technology]]
- [[Where You See Yourself in Three Years]]
- [[Your Biggest Weakness]]
- [[Your First 90 Days]]

## Evidence to confirm

- [ ] The insurance-debit incident: dates, duration, customer impact, and that the root cause was the payload builder
- [ ] Header name used for the correlation ID and the precedence rule (explicit header first, ALS second)
- [ ] Which Java services have `MDCFilter` and `MDCTaskDecorator` (sources name agent onboarding; NSDL customer service has MDC filter logging)
- [ ] What the OpenTelemetry annotations export to today, if anything
- [ ] Which alerts exist now (consumer lag, error rate) and who receives them
- [ ] Whether you were on call for these services and how incidents reach you
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Reliability & Incidents]], [[Ownership]]
- Stories: [[Kafka Consumer Rebalancing Incident]], [[Facets Cloud Migration of Agent Onboarding]], [[Bulk Transaction Sync with Rate Limiting]], [[NSDL Error Handling and Kafka Retry Hardening]], [[Security Remediation Waves]]
- Frameworks: [[STAR Method for SDE-2]], [[Follow-up Probes and How to Handle Them]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I explain W3C trace context (`traceparent`) and how it would replace the home-grown correlation ID?
- [ ] What are the four numbers I would alert on for a Kafka worker?
