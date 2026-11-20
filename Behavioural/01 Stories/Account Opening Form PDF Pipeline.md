---
title: Account Opening Form PDF Pipeline
type: story
project: Utkarsh Banking Platform
period: "Jun 2023 – Jul 2024"
themes: [Reliability & Incidents, Technical Trade-offs]
verified: false
tags: [story, reliability-incidents, technical-trade-offs]
aliases: [AOF story, SFTP PDF story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Five Microservices for the Utkarsh Neobank]]", "[[Background Verification with Face Match and PDF Reports]]", "[[Reliability & Incidents]]", "[[Technical Trade-offs]]"]
summary: "Kunal replaced a manual account-opening-form process with an asynchronous pipeline — account opening publishes to Kafka, a separate worker renders an HTML template to PDF through the converter service, uploads it to the bank's SFTP server with SSH-key authentication and backs it up to S3 — and stabilised the sibling statement PDF flow, whose converter dependencies had caused environment drift and defects."
created: 2026-11-04
updated: 2026-11-20
---

# Account Opening Form PDF Pipeline

> [!abstract] Headline result
> I automated delivery of the bank-mandated Account Opening Form: account opening publishes a Kafka event, a dedicated worker renders customer data into an HTML template, converts it to PDF, uploads it to Utkarsh's SFTP server with SSH-key authentication and backs it up to S3 — eliminating the manual process and keeping the customer-facing request path fast.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "A good example of taking a slow, failure-prone step off the request path is the account-opening form: the bank needed a PDF on their SFTP server for every account, and I moved that whole job into a Kafka-fed worker."

## Situation

Utkarsh SFB needed an Account Opening Form for each account opened through the app, delivered to the bank's SFTP server, and the process had been manual `<confirm what the manual process was, and who did it>`. The form had to be populated from the customer record, rendered as a PDF and delivered. The open-account API sits on the customer's path and already involves the bank — registration and account opening — so adding PDF rendering and a file transfer to it would have tied account opening to the availability of an SFTP server. In the same period the account-statement flow had its own problem: statement generation and its converter dependencies were producing environment drift and defects.

## Task

I built the form feature in the customer service — the template, the rendering, the delivery, the stored copy, the Kafka publisher and consumer, and the worker process — and, in the transaction service, the statement generator and the fixes that stabilised it. `<Add who owned the SFTP server and the form's content, and who validated the output.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Took the work off the request path.** The open-account method publishes an account-opening-form event to Kafka; a consumer in a separate worker process, with its own Dockerfile, does the rendering and delivery. The reasoning: a synchronous call would tie account opening to the availability of the bank's SFTP server.
2. **Rendered from an HTML template** populated with customer data and converted through the PDF converter service, so that layout is a template rather than drawing code.
3. **Delivered to the bank's SFTP server with SSH-key authentication, and wrote the same file to S3 as a backup.** A stored copy means a delivery can be repeated without regenerating the form.
4. **Set up Confluent Kafka in the service and refactored the publisher and consumer**, so the form consumer sits beside the service's other asynchronous work.
5. **Built the statement pipeline's pieces in the same style** on the transaction side: an HTML template with header, footer and QR code, a transaction-list generator, conversion with puppeteer-core and chromium, password-protected PDFs, S3 upload with KMS encryption, and signed URLs for download.
6. **Tuned the build**: Docker image memory in the pipeline.

`<From memory: how it was validated against the bank's test SFTP, and whether a delivery ever had to be repeated from the stored copy.>`

## Result

| What | Evidence from the sources |
|---|---|
| Outcome | AOF generation and delivery automated; manual process eliminated |
| Design | Async via Kafka worker; template-based rendering; SFTP + S3 dual write |
| Statement flow | More stable statement generation, fewer recurring staging/prod issues after refactor |
| Forms delivered / failure rate | `<add metric>` |
| Open-account latency impact | `<add metric>` (expected: none, since rendering is off-path) |
| Replays from S3 needed | `<add metric>` |

## Reflection

> [!todo] Fill in from memory
> Did the stored copy ever get used — a failed or disputed delivery? What happened when the bank's server was unavailable? How would a stuck worker have been noticed?

In general terms: the dual write is the decision to defend — it turns "the bank says it did not arrive" into a re-send. What this design needs and the record does not show is a dead-letter path and an alert on consumer lag, so that a stuck worker is noticed by a dashboard rather than by the bank.

## 30-second version

The bank needed a PDF account-opening form on its SFTP server for each account. I moved that off the customer's request path: account opening publishes a Kafka event, and a separate worker fills an HTML template, converts it to PDF, uploads it over SFTP with SSH-key authentication and writes a backup to S3. It replaced a manual process `<add metric: forms delivered, failures>`.

## 2-minute version

Utkarsh Small Finance Bank needed an Account Opening Form as a PDF on its SFTP server for each account opened through our app, and that had been a manual process. The open-account API already involves the bank and sits on the customer's path, so I did not want rendering and a file transfer inside it.

Instead, the open-account method publishes an event to Kafka, and a consumer in a separate worker process — with its own Dockerfile — does the heavy work. The worker populates an HTML template with the customer's data and converts it through our PDF converter service; a template means that layout is not drawing code. Delivery is an SFTP upload with SSH-key authentication, and the same file is written to S3 as a backup, so a delivery can be repeated without regenerating the form.

In the same period the statement PDF flow in the transaction service was unreliable: statement generation and its converter dependencies had drifted between environments. I refactored the statement services, the formatter and the configuration handling, and fixed the staging defects. That flow renders an HTML template through puppeteer and chromium, protects the PDF with a password, uploads it to S3 with KMS encryption and serves it through a signed URL.

The result was an automated form path and a steadier statement flow `<add metric>`. What I would add is a dead-letter path and an alert on consumer lag, so that a stuck worker is seen before the bank notices.

## Follow-up probes

- **"Why Kafka rather than a simple job queue?"** → Kafka was already the platform's event bus; durability and replay. Say when SQS would have been enough.
- **"What happens when SFTP is down?"** → Consumer error, S3 copy still written, replay later; be precise about retry behaviour — `<add metric>` for retries/DLQ.
- **"What is in the S3 copy and who can read it?"** → Same PDF; access via signed URLs and KMS encryption on the statement side; say whether AOF used KMS too.
- **"How did you make sure the PDF matched the bank's format?"** → Say how it was actually checked, and by whom; if there was no automated comparison, say so.
- **"Why a separate worker image?"** → Heavier dependencies (chromium) and independent scaling; API image stays small.
- **"What was your role versus the team's?"** → I built the pipeline and the worker; say exactly who owned the SFTP server, the form's content and the validation.
- **"What broke in staging on statements?"** → Converter dependencies and configuration that differed between environments; fixed by refactoring the statement services, the formatter and the configuration handling. Have one concrete defect ready.

## Questions this story answers

- [[Simplifying Something Complex]]
- [[Working With a Banking Partner API]]
- [[A Time You Improved a Process]]
- [[Partner Bank Downtime]]
- [[A Time You Made a Trade-off]]
- [[Approaching Reconciliation]]

## Evidence to confirm

- [ ] That the AOF process was manual before (sources: "eliminating manual process")
- [ ] Retry / dead-letter behaviour of the AOF consumer
- [ ] Whether the AOF S3 copy was KMS-encrypted like statements
- [ ] Number of forms delivered and failure rate
- [ ] That the worker had its own Dockerfile and deployment (sources: "Worker process with separate Dockerfile")
- [ ] What exactly drifted in the statement converter config between staging and prod
- [ ] How the pipeline was validated with the bank before production
- [ ] Whether a form was ever re-sent from the S3 copy
- [ ] What the manual process was before, and who did it
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Reliability & Incidents]], [[Technical Trade-offs]]
- Stories: [[Five Microservices for the Utkarsh Neobank]], [[Real-Time Events with Kafka MSK and SSE]], [[Background Verification with Face Match and PDF Reports]]
- Frameworks: [[Answer Timing & Structure]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] If asked to redesign with an outbox pattern, can I explain why the current publish-after-commit might lose an event?
- [ ] What was the SFTP retry policy, concretely?
