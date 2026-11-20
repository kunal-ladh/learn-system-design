---
title: Security Remediation Waves
type: story
project: Platform-wide
period: "2023 – 2026"
themes: [Ownership, Security & Compliance]
verified: false
tags: [story, ownership, security-compliance]
aliases: [Security hardening story, Trivy and OSV story, Secrets migration story, SDLC compliance story]
priority: medium
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Dual-Auth System for Inventory Manager]]", "[[Facets Cloud Migration of Agent Onboarding]]", "[[Ledger Service Java 8 to 17 Migration]]", "[[Security & Compliance]]", "[[Ownership]]"]
summary: "Kunal's unglamorous-ownership story: across the Utkarsh, Bharat and NSDL services he repeatedly took the security findings nobody schedules — scanning gates in every pipeline (Sonar, ECR and secret scans, later Trivy and OSV), secrets moved out of repositories into Kubernetes secrets and then AWS Secrets Manager or Facets, and dependency vulnerabilities cleared by upgrades, base-image changes and deleting unused libraries, including pinning Spring Boot to fix a critical Tomcat vulnerability."
created: 2026-11-19
updated: 2026-11-20
---

# Security Remediation Waves

> [!abstract] Headline result
> Over three years and more than ten services I turned security findings from release blockers handled ad hoc into routine work: every pipeline I own scans code, images, dependencies and secrets; secrets live in AWS Secrets Manager or Facets instead of repositories; and scanner findings — including a critical Tomcat vulnerability — were cleared by upgrades, base-image changes and removing code rather than by suppressing the scanner.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "A lot of my ownership is work nobody puts on a roadmap: I am the person who took the scanner findings on our services — vulnerable dependencies, secrets in config files, Sonar hotspots — and made them boring."

## Situation

Niyo's services are banking backends under partner-bank and SDLC compliance checks: a release needs a clean Sonar quality gate, image and dependency scans (Snyk at first, then Trivy and OSV) and a git secret scan. Findings arrive in waves — a new scanner is introduced, a CVE is published against an embedded server, a platform migration changes where secrets must live — and they arrive on top of feature work, for whoever owns the repository. I owned or co-owned many of them: the four Utkarsh services, then the Bharat customer service, VAS, ledger, inventory manager, agent onboarding and the NSDL services.

## Task

Nobody assigned this as a project. For each service I owned, my job was to keep it releasable: fix the findings properly, without blocking the features queued behind them, and leave the pipeline so that the next finding surfaces at pull-request time instead of at release time.

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Wave one — put the gates in the pipeline (Utkarsh, 2023–24).** I set up Bitbucket Pipelines across the Utkarsh services with test, Sonar and quality-gate steps, then added ECR image scanning and secret scanning for SDLC compliance, and fixed the Snyk findings they produced. The principle: a finding should fail a branch build, not a release meeting.
2. **Stopped leaking through logs and headers** while I was there: the access-logger middleware no longer writes request headers to logs, API keys came out of headers, and S3 uploads of customer documents use KMS encryption.
3. **Wave two — get secrets out of repositories (2024–26).** On the Bharat customer service I removed secrets from the repo and moved them to Kubernetes secrets; with the Facets migrations they moved again, to AWS Secrets Manager or Facets-managed configuration — Kafka credentials, API keys and the NSDL callback encryption key among them — and the defaults left in config files became dummy values. Pipelines authenticate to AWS with OIDC roles rather than static keys.
4. **Wave three — dependencies and images (2025–26).** When Trivy reported a critical Tomcat vulnerability on the inventory manager I resolved it by moving Spring Boot to a version that carried the fixed Tomcat (3.3.10 at the time) rather than overriding one transitive jar; I removed unused logback and netty dependencies instead of patching them; moved services to maintained or distroless base images; and repeated OSV and Trivy rounds across VAS, ledger, the NSDL services, agent onboarding and the lending service.
5. **Treated Sonar hotspots as review, not noise**: resolved vulnerabilities, bugs and hotspots on the customer service, ledger, inventory manager and VAS (30+ smells on VAS alone during its platform migration), and configured exclusions only for generated code, DTOs and templates.
6. **Removed risky conveniences**: Kafka topic auto-creation beans came out of the ledger and inventory services so production topics are created deliberately; temporary test endpoints were deleted after use.
7. **Kept shipping features in parallel**: the remediation rounds ran alongside feature work on every service `<say how you made room for it, and how you sized each change>`.
8. **Left even the dying service clean**: before the lending-offers service was scaled to zero I upgraded it to clear its Trivy findings, so an unpatched artefact was not left in the registry.

```mermaid
flowchart LR
    f["Finding arrives<br/>Trivy, OSV, Sonar, secret scan"] --> t{"What kind?"}
    t -->|"secret in repo"| s["Move to Secrets Manager<br/>or Facets, dummy default"]
    t -->|"vulnerable dependency"| d["Upgrade parent, or<br/>remove the dependency"]
    t -->|"base image"| b["Maintained or<br/>distroless image"]
    t -->|"code hotspot"| c["Fix in code,<br/>exclude only generated"]
    s --> g["Gate in pipeline:<br/>fails the branch"]
    d --> g
    b --> g
    c --> g
    g --> r["Release without<br/>a security exception"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Security Remediation Waves — Action.excalidraw]]
> [[Security Remediation Waves — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Pipelines | Test, Sonar, quality gate, ECR scan and secret scan across the Utkarsh services; Trivy, OSV, Sonar and secret scans on the Bharat and NSDL services |
| Secrets | Removed from repositories; moved to Kubernetes secrets, then AWS Secrets Manager or Facets across customer service, VAS, ledger, agent onboarding and the NSDL services |
| Vulnerabilities | Critical Tomcat vulnerability resolved by a Spring Boot version change (inventory manager, BHAR-346); repeated Trivy/OSV rounds on every service |
| Code quality | Sonar vulnerabilities, bugs and hotspots resolved on customer service, ledger, inventory manager, VAS |
| Hygiene | Unused dependencies removed; topic auto-creation removed; lending service patched before shutdown |
| Open critical/high findings before and after, per service | `<add metric>` |
| Releases blocked by security findings per quarter, before and after | `<add metric>` |
| Mean time from finding to fix | `<add metric>` |

## Reflection

Two honest notes. First, I did this service by service as findings appeared; a shared parent POM and a shared pipeline template would have fixed most classes of finding once instead of ten times, and I should have proposed that after the second wave, not thought of it after the fourth. Second, during one Secrets Manager migration I temporarily logged the loaded secrets to debug loading and removed the logging afterwards — the wrong instinct in exactly the wrong place; logging a key name or a hash would have answered the same question. I now treat "temporary" debugging in security code as something that needs its own review comment.

## 30-second version

On every service I have owned I ended up owning its security findings too. I put Sonar, image, dependency and secret scanning into the pipelines so findings fail a branch instead of a release; moved secrets out of repositories into Kubernetes secrets and then AWS Secrets Manager; and cleared vulnerable dependencies by upgrading or deleting them — including a critical Tomcat issue fixed by moving the Spring Boot version. None of it was on a roadmap; all of it kept us releasable.

## 2-minute version

Our services are banking backends, so a release needs a clean quality gate, clean image and dependency scans, and a clean secret scan. Those findings land on whoever owns the repository, on top of feature work, and across about ten services that was often me. I think of it as three waves. The first was getting the gates into the pipeline: on the Utkarsh services I built pipelines with tests, Sonar and a quality gate, then added image scanning and secret scanning, so a finding fails a branch build rather than surprising us at release. The second wave was secrets. I took them out of the repositories — first into Kubernetes secrets, and then, as we moved to Facets, into AWS Secrets Manager or platform-managed configuration, with dummy defaults left in files and OIDC roles replacing static AWS keys in pipelines. The third was dependencies and images. When Trivy flagged a critical Tomcat vulnerability I fixed it by moving to a Spring Boot version with the patched Tomcat rather than overriding a single jar, and wherever a flagged library was not actually used I deleted it. I moved services to maintained or distroless base images and removed conveniences like Kafka topic auto-creation. I kept features moving by making each kind of fix its own small pull request. If I did it again I would push for a shared parent POM and pipeline template much earlier — I fixed the same classes of finding service by service for too long.

## Follow-up probes

- **"Give me one specific vulnerability."** → The Tomcat one on the inventory manager (BHAR-346): what was flagged, why a Boot version change beats a transitive override, what you verified afterwards. Know the CVE or say you do not remember the number.
- **"How do you decide fix now versus accept the risk?"** → Reachability, exposure (internet-facing?), severity, availability of a fixed version; who signs an exception.
- **"Where do secrets live now, and how does a pod get them?"** → Secrets Manager or Facets-injected environment; IAM role; rotation story — know what is true.
- **"What about secrets already in git history?"** → Removing from HEAD is not enough: rotate the secret; say whether rotation happened — confirm.
- **"Did you ever suppress a finding?"** → Be honest: exclusions for generated code and DTO coverage; a commented-out Snyk step while scanners were being replaced — explain why.
- **"How did you keep feature work going?"** → Small PRs per finding class; remediation in the same sprint as the finding.
- **"What was your role versus a security team's?"** → They set the gates and policy; I fixed the services and the pipelines.
- **"What would you automate?"** → Dependency update bots, a shared BOM, scheduled image rebuilds, alerts on new criticals.

## Questions this story answers

- [[A Security Finding You Fixed]]
- [[Going Beyond Your Role]]
- [[Taking Ownership of Something Broken]]
- [[A Time You Improved a Process]]
- [[How You Ensure Code Quality]]
- [[Handling PII and Compliance]]
- [[Regulated-Environment Trade-offs]]
- [[Prioritising When Everything Is Urgent]]
- [[Influencing Without Authority]]
- [[Why SDE-2 Now]]

## Evidence to confirm

- [ ] The Tomcat vulnerability: CVE id, affected and fixed versions, and what "3.3.10" replaced
- [ ] Whether secrets that had been committed were rotated, not only removed
- [ ] Which scanners run in which pipelines today (Snyk was replaced — by what, when)
- [ ] The secret-logging episode in agent onboarding: how long it existed, in which environments, and whether those secrets were rotated — decide whether to tell it
- [ ] Any number that shows the effect: findings before/after, blocked releases, time to fix
- [ ] Which services you owned alone and which you shared
- [ ] The Tomcat fix: the record says both "changed" and "downgraded" to Spring Boot 3.3.10 — which, and why that version
- [ ] Whether overriding the single Tomcat dependency was considered
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Ownership]], [[Security & Compliance]]
- Stories: [[Dual-Auth System for Inventory Manager]], [[Facets Cloud Migration of Agent Onboarding]], [[Ledger Service Java 8 to 17 Migration]], [[Observability Uplift with Datadog and OpenTelemetry]], [[Lambda to Kubernetes Consolidation]]
- Frameworks: [[STAR Method for SDE-2]], [[Red Flags to Avoid]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I explain what Trivy, OSV-scanner, Sonar and a secret scanner each look at, in one line each?
- [ ] What is my answer to "why were secrets in the repository in the first place"?
