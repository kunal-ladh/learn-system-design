---
title: A Time You Improved a Process
type: question
category: Generic
themes: ["Ownership", "Reliability & Incidents"]
stories: ["[[Security Remediation Waves]]", "[[Observability Uplift with Datadog and OpenTelemetry]]", "[[Facets Cloud Migration of Agent Onboarding]]"]
tags: [question, generic, ownership, reliability-incidents]
summary: "Changing how the team works, not just what you shipped — security scanning in every pipeline, correlation IDs in every log, one deployment model across services — with the before and after."
related: ["[[Going Beyond Your Role]]", "[[How You Ensure Code Quality]]", "[[Influencing Without Authority]]", "[[Ownership]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# A Time You Improved a Process

> [!abstract] What they are really asking
> "Do you fix the system that produces the bugs, or only the bugs?" — a leverage question: SDE-2s change defaults for everyone.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a "process" that was really a tool you installed for yourself.)

## What they are really assessing
Whether you noticed a recurring cost, whether you measured or at least characterised it, whether the change stuck without you enforcing it, and whether other people adopted it. The best answers have a before/after and a reason the change was durable (it lives in the pipeline, not in a wiki).

## Best stories
- [[Security Remediation Waves]] — from ad-hoc vulnerability fixes to scanning in every pipeline (Sonar, Trivy, OSV, secret scan) with manual promotion gates.
- [[Observability Uplift with Datadog and OpenTelemetry]] — correlation IDs via AsyncLocalStorage and MDC, OTel annotations, so incidents are traced instead of guessed.
- [[Facets Cloud Migration of Agent Onboarding]] — one deployment and secrets model across five services instead of hand-maintained Kubernetes YAML per repository.

## Answer outline
1. The recurring pain, with a cost (15 s).
2. The change you made and where it lives (20 s).
3. How you got others to adopt it (15 s).
4. Before/after (15 s).
5. What you would improve next (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

On the Utkarsh services in 2023 I set up the build pipelines, and I used that to change how the services reach production rather than only to automate what already existed.

I made the pipeline the process. Each service got the same stages in Bitbucket Pipelines: tests, SonarQube with a quality gate, image scanning in ECR and git secret scanning. Later, on the Bharat and NSDL repositories, I added Trivy and OSV scanning, manual promotion gates from UAT to beta to production, and authentication to AWS through OIDC, so that there are no static credentials in a pipeline to leak.

The point of putting it in the pipeline is that nobody has to remember a checklist: a change cannot reach production without passing. The cost of a finding moves from release day, where it is expensive, to the pull request, where it is cheap `<add the "before": what used to happen when a finding turned up late>`.

On Bharat VAS alone that work resolved more than fifty findings across Sonar, Trivy and OSV. `<Add what changed for releases — for example, fewer held up at approval.>`

The next improvement I would make is automatic dependency-update pull requests, so that findings arrive as patches rather than alerts — and a shared pipeline template, so that the stages are defined once rather than copied into each repository.

## Traps
> [!warning] What a weak answer sounds like
> "I introduced daily standups", a tool with no adoption story, or an improvement nobody else uses. Also weak: no "before" — if you cannot say what it cost before, you cannot claim improvement.

## Follow-ups
1. "How did you handle false positives without people disabling the gate?" — explicit exceptions with a reason, reviewed; Sonar exclusions for generated code.
2. "Did the gates slow delivery?" — honestly: yes at first; the trade is release-day surprises for PR-time fixes.
3. "What metric moved?" — `<add metric>`: findings cleared, blocked releases; have at least one number.
4. "Who owns it now?" — if it is still you, say so and what you would do about that.

## Related
### Themes
- [[Ownership]] · [[Reliability & Incidents]]
### Other questions
- [[Going Beyond Your Role]]
- [[How You Ensure Code Quality]]
- [[Influencing Without Authority]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Were the pipeline stages a company standard you implemented, or your initiative? Phrase ownership accordingly.
- [ ] A number for "blocked releases before" or "time to clear findings" (`<add metric>`).
