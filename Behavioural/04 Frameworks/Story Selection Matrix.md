---
title: Story Selection Matrix
type: framework
tags: [framework, story-selection, matrix]
aliases: [Story matrix, Story bank matrix, Story by theme, Top eight stories]
summary: "All twenty-six stories against the twelve themes, the eight to master first, and a question-type lookup with a first choice and a back-up — generated from the stories' own properties, so it always matches the notes."
related: ["[[STAR Method for SDE-2]]", "[[Rehearsal Protocol]]", "[[Behavioural Round Formats]]", "[[Follow-up Probes and How to Handle Them]]", "[[Answer Timing & Structure]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Story Selection Matrix

> [!abstract] In one sentence
> Twenty-six stories against twelve themes: use it to pick the right story for a question, to see where your evidence is thin, and to decide which eight to master first.

**Map:** [[Frameworks MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which two themes have no real story behind them yet — only templates? Guess before you look at the coverage row.

## How to use it

- **Before an interview:** choose five or six stories that between them tick every theme the round is likely to probe.
- **During:** hear the theme behind the question, then pick the story — do not stretch one story to fit everything.
- **In one loop:** try not to use any story more than twice; interviewers compare notes.
- **When preparing:** the coverage row shows where a single new or filled story would help most.

## The matrix

Columns: **Own** [[Ownership]] · **Conf** [[Conflict & Disagreement]] · **Fail** [[Failure & Learning]] · **Lead** [[Leadership Without Authority]] · **Ambi** [[Ambiguity & Prioritisation]] · **Ment** [[Mentoring & Growth]] · **Cust** [[Customer & Business Impact]] · **Trade** [[Technical Trade-offs]] · **Migr** [[Migrations & Modernisation]] · **Reli** [[Reliability & Incidents]] · **Sec** [[Security & Compliance]] · **Comm** [[Communication & Stakeholders]].

| Story | Project | Own | Conf | Fail | Lead | Ambi | Ment | Cust | Trade | Migr | Reli | Sec | Comm |
|---|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| [[Configurable Risk Engine with Maker-Checker]] | Risk Engine |  |  | ✓ |  |  |  |  | ✓ |  |  | ✓ |  |
| [[Five Microservices for the Utkarsh Neobank]] | Utkarsh Banking Platform | ✓ |  |  |  |  |  |  | ✓ |  |  |  | ✓ |
| [[Fund Transfers with Limits, OTP and Duplicate Prevention]] | Utkarsh Banking Platform |  |  |  |  |  |  | ✓ | ✓ |  |  | ✓ |  |
| [[Account Opening Form PDF Pipeline]] | Utkarsh Banking Platform |  |  |  |  |  |  |  | ✓ |  | ✓ |  |  |
| [[Real-Time Events with Kafka MSK and SSE]] | Utkarsh Banking Platform |  |  |  |  |  |  | ✓ | ✓ |  |  |  |  |
| [[Kafka Consumer Rebalancing Incident]] | Bharat VAS |  |  | ✓ |  |  |  |  |  |  | ✓ |  |  |
| [[AWS SDK v2 to v3 Migration]] | Bharat VAS |  |  |  |  |  |  |  |  | ✓ |  |  |  |
| [[Spring Boot 3 Migration with Zero Downtime]] | Bharat Customer Service | ✓ |  |  |  |  |  |  |  | ✓ | ✓ |  |  |
| [[Template-Based SMS Notification System]] | Bharat Customer Service |  |  |  |  |  |  | ✓ | ✓ |  |  |  |  |
| [[Kafka Migration from Confluent to AWS MSK]] | Bharat Customer Service & VAS |  |  |  |  |  |  |  | ✓ | ✓ |  |  |  |
| [[NSDL Payments Bank Services and S2S Callbacks]] | NSDL Payments Bank |  |  |  |  |  |  |  | ✓ |  |  | ✓ | ✓ |
| [[Lambda to Kubernetes Consolidation]] | NSDL Payments Bank |  |  |  |  |  |  |  | ✓ | ✓ |  |  |  |
| [[NSDL Error Handling and Kafka Retry Hardening]] | NSDL Payments Bank |  |  | ✓ |  |  |  |  |  |  | ✓ |  |  |
| [[Building Bharat Agent Onboarding from Scratch]] | Bharat Agent Onboarding | ✓ |  |  |  | ✓ |  |  | ✓ |  |  |  |  |
| [[Background Verification with Face Match and PDF Reports]] | Bharat Agent Onboarding |  |  |  |  |  |  | ✓ | ✓ |  |  | ✓ |  |
| [[Facets Cloud Migration of Agent Onboarding]] | Bharat Agent Onboarding |  |  |  |  |  |  |  |  | ✓ | ✓ |  |  |
| [[Ledger Service Java 8 to 17 Migration]] | Ledger Service |  |  |  |  |  |  |  |  | ✓ | ✓ |  |  |
| [[Bulk Transaction Sync with Rate Limiting]] | Ledger Service |  |  |  |  |  |  |  | ✓ |  | ✓ |  |  |
| [[Dual-Auth System for Inventory Manager]] | Inventory Manager | ✓ |  |  |  |  |  |  | ✓ |  |  | ✓ |  |
| [[Greenfield Lending Offers Service]] | OA Lending Offers Service | ✓ |  |  |  | ✓ |  | ✓ |  |  |  |  |  |
| [[Security Remediation Waves]] | Platform-wide | ✓ |  |  |  |  |  |  |  |  |  | ✓ |  |
| [[Observability Uplift with Datadog and OpenTelemetry]] | Platform-wide | ✓ |  |  |  |  |  |  |  |  | ✓ |  |  |
| [[Mentoring and Code Review]] | *template* |  |  |  | ○ |  | ○ |  |  |  |  |  |  |
| [[Disagreeing with a Product Decision]] | *template* |  | ○ |  |  |  |  |  |  |  |  |  | ○ |
| [[A Mistake I Owned]] | *template* | ○ |  | ○ |  |  |  |  |  |  |  |  |  |
| [[Pushing Back on Scope or Deadline]] | *template* |  | ○ |  |  | ○ |  |  |  |  |  |  | ○ |
| **Real stories** | | **7** | **0** | **3** | **0** | **2** | **0** | **5** | **13** | **6** | **8** | **6** | **2** |
| **Templates** | | 1 | 2 | 1 | 1 | 1 | 1 |  |  |  |  |  | 2 |

✓ a written story · ○ a template still to be filled from a real episode.

## What the coverage row says

- **Strong (five or more real stories):** [[Ownership]], [[Customer & Business Impact]], [[Technical Trade-offs]], [[Migrations & Modernisation]], [[Reliability & Incidents]], [[Security & Compliance]].
- **Adequate:** [[Failure & Learning]], [[Ambiguity & Prioritisation]], [[Communication & Stakeholders]].
- **Templates only:** [[Conflict & Disagreement]], [[Leadership Without Authority]], [[Mentoring & Growth]] — the three themes about people. Your documents record what you built, not the conversations around it; one filled template in each would change the shape of this table.

## The eight to master first

Five of these are the stories your own preparation notes recommend; the other three cover fintech depth, failure and conflict.

| # | Story | What it signals | Use it first for |
|---|---|---|---|
| 1 | [[Building Bharat Agent Onboarding from Scratch]] | Ownership end to end | [[A System You Own End to End]], [[A Project You Are Most Proud Of]] |
| 2 | [[Five Microservices for the Utkarsh Neobank]] | Breadth: a whole product in a second stack | [[Walk Me Through Your Resume]], [[Your Strengths]] |
| 3 | [[Ledger Service Java 8 to 17 Migration]] | Changing a live system safely | [[A Migration You Led]], [[How You Estimate Work]] |
| 4 | [[Kafka Consumer Rebalancing Incident]] | Production debugging | [[A Production Incident You Handled]], [[Taking Ownership of Something Broken]] |
| 5 | [[Background Verification with Face Match and PDF Reports]] | A compliance feature delivered end to end | [[A Compliance Constraint That Changed Your Design]], [[Handling PII and Compliance]] |
| 6 | [[Fund Transfers with Limits, OTP and Duplicate Prevention]] | Fintech correctness | [[Money-Movement Correctness]], [[Idempotency in Payments]] |
| 7 | [[Bulk Transaction Sync with Rate Limiting]] | A failure, a rollback and a redesign | [[A Time You Failed]], [[A Time You Said No]] |
| 8 | [[Disagreeing with a Product Decision]] | Conflict — a template you must fill first | [[A Disagreement With Your Manager]], [[A Time You Pushed Back]] |

```mermaid
flowchart LR
    top["Eight to<br/>master first"] --> own["Ownership"]
    top --> live["Changing live<br/>systems"]
    top --> brk["When things<br/>break"]
    top --> fin["Fintech depth"]
    top --> ppl["People"]
    own --> o1["Agent onboarding"]
    own --> o2["Utkarsh neobank"]
    live --> l1["Ledger: Java 8 to 17"]
    brk --> b1["Kafka rebalancing"]
    brk --> b2["Bulk sync rollback"]
    fin --> f1["Fund transfers"]
    fin --> f2["Background verification"]
    ppl --> p1["A disagreement:<br/>template to fill"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Story Selection Matrix — The eight to master first.excalidraw]]
> [[Story Selection Matrix — The eight to master first.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Question type → story

| If they ask about | First choice | Back-up |
|---|---|---|
| Your proudest project; ownership | [[Building Bharat Agent Onboarding from Scratch]] | [[Five Microservices for the Utkarsh Neobank]] |
| A failure or a mistake | [[Bulk Transaction Sync with Rate Limiting]] | [[A Mistake I Owned]] |
| A production incident | [[Kafka Consumer Rebalancing Incident]] | [[NSDL Error Handling and Kafka Retry Hardening]] |
| The hardest bug | [[Observability Uplift with Datadog and OpenTelemetry]] | [[Kafka Consumer Rebalancing Incident]] |
| A migration | [[Ledger Service Java 8 to 17 Migration]] | [[Facets Cloud Migration of Agent Onboarding]] |
| A technical trade-off | [[Real-Time Events with Kafka MSK and SSE]] | [[Lambda to Kubernetes Consolidation]] |
| A disagreement or conflict | [[Disagreeing with a Product Decision]] | [[Pushing Back on Scope or Deadline]] |
| Ambiguous requirements | [[Building Bharat Agent Onboarding from Scratch]] | [[Greenfield Lending Offers Service]] |
| Going beyond your role; improving a process | [[Security Remediation Waves]] | [[Observability Uplift with Datadog and OpenTelemetry]] |
| Learning something quickly | [[Configurable Risk Engine with Maker-Checker]] | [[Spring Boot 3 Migration with Zero Downtime]] |
| Mentoring; feedback | [[Mentoring and Code Review]] | [[Greenfield Lending Offers Service]] |
| Correctness of money movement; idempotency | [[Fund Transfers with Limits, OTP and Duplicate Prevention]] | [[Configurable Risk Engine with Maker-Checker]] |
| Compliance, personal data, audit | [[Background Verification with Face Match and PDF Reports]] | [[Dual-Auth System for Inventory Manager]] |
| Working with a partner bank | [[NSDL Payments Bank Services and S2S Callbacks]] | [[Account Opening Form PDF Pipeline]] |
| A security problem | [[Security Remediation Waves]] | [[Dual-Auth System for Inventory Manager]] |
| Customer or business impact | [[Fund Transfers with Limits, OTP and Duplicate Prevention]] | [[Template-Based SMS Notification System]] |
| Deciding what not to build | [[Lambda to Kubernetes Consolidation]] | [[Greenfield Lending Offers Service]] |

> [!warning] Selection faults
> - One favourite story used for every question.
> - Choosing by how impressive the project was rather than by what the question is probing.
> - A template told as if it were a finished story.
> - Telling the same story to two interviewers in one loop with different details.

## Loop tally

Record which story you used where, so that you do not repeat one inside a loop.

| Company | Round | Question | Story used | How it went |
|---|---|---|---|---|
| | | | | |
| | | | | |

## Related

- Shape of each story: [[STAR Method for SDE-2]]
- What each round grades: [[Behavioural Round Formats]]
- Practising the eight: [[Rehearsal Protocol]]
- Depth on each: [[Follow-up Probes and How to Handle Them]]
- Lengths: [[Answer Timing & Structure]]

## Open questions

- [ ] Which template do I fill first, and from which real episode?
- [ ] Do my eight match the roles I am applying for? Swap in [[Kafka Migration from Confluent to AWS MSK]] for Kafka-heavy roles.
