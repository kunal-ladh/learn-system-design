---
title: NSDL Error Handling and Kafka Retry Hardening
type: story
project: NSDL Payments Bank
period: "Jan 2026 – Feb 2026"
themes: [Reliability & Incidents, Failure & Learning]
verified: false
tags: [story, reliability-incidents, failure-learning]
aliases: [NSDL error handling story, BHAR-635 story, Missed messages story, Kafka retry story]
priority: medium
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[NSDL Payments Bank Services and S2S Callbacks]]", "[[Kafka Consumer Rebalancing Incident]]", "[[Lambda to Kubernetes Consolidation]]", "[[Reliability & Incidents]]", "[[Failure & Learning]]"]
summary: "Kunal's integration-edge story: on the NSDL Payments Bank services he fixed a Kafka consumer configuration that was losing messages in production, rebuilt the error handling around the bank's business-correspondent registration API so that failures are extracted and reported instead of swallowed, added retry to the Kafka publisher — and shipped, then removed, a hard-coded pincode workaround that he would handle differently today."
created: 2026-11-19
updated: 2026-11-20
---

# NSDL Error Handling and Kafka Retry Hardening

> [!abstract] Headline result
> In January and February 2026 I hardened the failure paths of the NSDL Payments Bank integration: a Kafka consumer configuration that was dropping messages in production was corrected, the error handling for the bank's business-correspondent (BC) registration API was rebuilt so the bank's failure reason reaches our logs and callers, and the Kafka publisher gained retry — with one temporary production workaround along the way that I later reverted.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The happy path of a bank integration is easy. This story is about the month I spent on the unhappy ones — messages that went missing, errors that said nothing, and a workaround I am not proud of."

## Situation

Niyo's NSDL Payments Bank integration is four services: a customer service on Kubernetes (API and worker), a customer service on AWS Lambda that handles the bank-facing paths, an NSDL Lambda and a cron Lambda. They exchange events over Kafka and call the bank's APIs — including the BC-registration API used when agents are registered with the bank. In early January 2026, under the internal-sync work (BHAR-615), a Kafka consumer in the customer service turned out to be missing messages in production. In the same period the BC-registration path was producing failures with weak diagnostics: our code did not extract the bank's errors well, so a failed registration was hard to explain from the response or the logs.

## Task

I owned both services' code and therefore both problems: stop the message loss, make registration failures diagnosable (BHAR-635, with related work under BHAR-665), and make publishing to Kafka resilient to transient broker errors — without holding up agent registrations that were waiting in production.

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Fixed the consumer first, because lost messages are silent.** I corrected the Kafka consumer configuration in the customer service so that messages are not skipped (7 January 2026). The lesson from the VAS rebalancing incident applied: check the client configuration before the business code.
2. **Made the bank's failures visible.** I rebuilt the error handling for the BC-registration call: an error extractor that pulls the bank's failure reason out of its response and maps it to our error model, so a failed registration returns a meaningful error and leaves a log line that names the cause. This took several iterations — five commits on the last day alone.
3. **Unblocked production with a workaround** (12 February): I hard-coded a pincode in the registration request so that registrations could proceed while the real fix was worked out `<confirm why the pincode was the blocker>`. It did its job and it was wrong in principle — a constant in place of customer data in a request to a bank.
4. **Added retry to the Kafka publisher** (25 February) for transient publish failures, with a temporary publish method to test it in UAT.
5. **Removed the temporary things before merging** (27 February): reverted the hard-coded pincode and the test Kafka changes, resolved review comments, and merged the error-handling work as one pull request.
6. **Used the pipeline's beta deploy step for validation**, then commented it out again once the change was merged.

```mermaid
flowchart TD
    reg["Agent registration<br/>request"] --> bcr["Call NSDL<br/>BC-registration API"]
    bcr --> ok{"Bank response"}
    ok -->|"success"| done["Persist + publish event"]
    ok -->|"error"| ext["Error extractor:<br/>bank reason to our error model"]
    ext --> log["Log the cause,<br/>return a meaningful error"]
    done --> pub["Kafka publisher<br/>with retry"]
    pub --> topic[("Kafka")]
    topic --> cons["Consumer with<br/>corrected configuration"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[NSDL Error Handling and Kafka Retry Hardening — Action.excalidraw]]
> [[NSDL Error Handling and Kafka Retry Hardening — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Message loss | Kafka consumer configuration fixed to prevent missed messages (BHAR-615, 7 Jan 2026) — recorded as a critical production issue |
| Error handling | BC-registration error handling improved and the error extractor refactored over several iterations (BHAR-635, 27 Jan – 27 Feb 2026; BHAR-665) |
| Publishing | Retry logic added to the Kafka publisher (25 Feb 2026) |
| Workaround | Pincode hard-coded for the NSDL registration API on 12 Feb; reverted on 27 Feb |
| Messages lost before the fix, and how they were recovered | `<add metric>` |
| Registration failure rate before and after | `<add metric>` |
| Time a typical registration failure took to diagnose, before and after | `<add metric>` |

## Reflection

The workaround is the part to be honest about. Hard-coding a pincode got registrations moving, but for two weeks our requests to a bank contained a value that was not the customer's. If I faced the same pressure again I would do three things differently: get the workaround agreed explicitly with the product owner and the bank contact, put it behind configuration with an expiry rather than in code, and record which registrations went through with it so they could be corrected. On the consumer side, recall how the loss was actually detected: if it surfaced during other work rather than through an alert, then lag and gap alerting on these topics is the real fix and the configuration change is only the repair — the same lesson as the rebalancing incident.

## 30-second version

On our NSDL bank integration I fixed three failure paths in about six weeks: a Kafka consumer that was silently missing messages, error handling around the bank's agent-registration API that hid the reason for failures, and a publisher with no retry. I also shipped a temporary hard-coded value to unblock production registrations and removed it two weeks later — and I would handle that workaround differently today: agreed, configurable and recorded.

## 2-minute version

Our NSDL Payments Bank integration is four services that exchange Kafka events and call the bank's APIs. In January 2026 a consumer in the customer service turned out to be missing messages in production. I corrected the consumer configuration first, because lost messages are the kind of failure nobody reports. Then I turned to agent registration. When the bank's business-correspondent registration API failed, our code did not extract the reason, so support and engineers saw a generic failure. I rebuilt that path around an error extractor that maps the bank's responses to our error model, logs the cause and returns something a caller can act on. It took several rounds to get right. Midway, registrations in production were failing in a way tied to the pincode, and to unblock them I hard-coded a pincode in the request. It worked, and it was the wrong kind of fix: a constant standing in for customer data in a call to a bank. I removed it two weeks later with the proper change. I also added retry to our Kafka publisher for transient failures, tested it in UAT with a temporary publish method, and deleted the test code before merging. What I learnt: a production workaround needs an owner, an expiry and a record of what it touched; and message loss should be found by an alert, not by chance.

## Follow-up probes

- **"What was wrong with the consumer configuration?"** → Know the exact setting (offset reset, auto-commit and acknowledgement mode, group id) before telling this — confirm.
- **"How did you know messages were lost, and did you recover them?"** → How the gap was detected, and whether a replay or re-sync was done — the internal sync API and "internally synced" flag are part of that answer.
- **"What did the retry look like?"** → Attempts, backoff, which errors are retried, and what happens after the last attempt (dead-letter, alert). If the publish is not idempotent, say how duplicates are handled.
- **"Why hard-code a value into a bank request?"** → State the pressure plainly, then the three things you would do now. Do not defend it.
- **"Who approved the workaround?"** → Be exact. If nobody did, that is the lesson.
- **"What did the error extractor change for users?"** → A specific example of a message before and after — prepare one.
- **"How do you test bank error paths?"** → Recorded responses as fixtures, a stub of the bank API in UAT, contract tests for known error shapes.
- **"Your role versus the team's?"** → I wrote and shipped the changes; reviewers and QA; the bank's team owned their API.

## Questions this story answers

- [[Partner Bank Downtime]]
- [[Working With a Banking Partner API]]
- [[A Production Incident You Handled]]
- [[A Time You Failed]]
- [[A Technical Decision You Regret]]
- [[Delivering Under Pressure]]
- [[Handling On-Call and Incidents]]
- [[Testing Financial Flows]]
- [[A Difficult Stakeholder]]
- [[Regulated-Environment Trade-offs]]

## Evidence to confirm

- [ ] The exact consumer configuration change in BHAR-615 and what symptom revealed the missing messages
- [ ] Whether lost messages were recovered, and how
- [ ] What PR #84 (27 Feb 2026) finally contained: the retry logic was added on 25 Feb and "kafka changes" were reverted on 27 Feb — confirm whether publisher retry is in production
- [ ] Why the pincode was failing and what the real fix was
- [ ] Who knew about and agreed to the hard-coded pincode; how many registrations went through with it
- [ ] One before/after example of an error message from the extractor
- [ ] What BHAR-665 covered relative to BHAR-635
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Reliability & Incidents]], [[Failure & Learning]]
- Stories: [[NSDL Payments Bank Services and S2S Callbacks]], [[Kafka Consumer Rebalancing Incident]], [[Lambda to Kubernetes Consolidation]], [[A Mistake I Owned]], [[Observability Uplift with Datadog and OpenTelemetry]]
- Frameworks: [[STAR Method for SDE-2]], [[Red Flags to Avoid]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I explain at-least-once delivery, offset commits and how a consumer "misses" a message, with the settings involved?
- [ ] What is my rule for when a production workaround is acceptable?
