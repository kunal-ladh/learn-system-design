---
title: Walk Me Through Your Resume
type: question
category: Generic
themes: ["Ownership", "Migrations & Modernisation"]
stories: ["[[Configurable Risk Engine with Maker-Checker]]", "[[Five Microservices for the Utkarsh Neobank]]", "[[Building Bharat Agent Onboarding from Scratch]]", "[[Spring Boot 3 Migration with Zero Downtime]]"]
tags: [question, generic, ownership, migrations-modernisation]
summary: "The chronological 90-second walk, project block by project block, with a pivot sentence between each — the interviewer is reading your resume while you talk, so your words must match the page."
related: ["[[Tell Me About Yourself]]", "[[Resume Walkthrough Script]]", "[[A Migration You Led]]", "[[Ownership]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# Walk Me Through Your Resume

> [!abstract] What they are really asking
> "Narrate the page in front of me in order, explain each transition, and tell me what you actually did in each block" — a chronology test, not a highlights reel.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: your spoken order differs from the resume order, and the interviewer gets lost.)

## What they are really assessing
Consistency between what you wrote and what you say; whether you can explain *why* each move happened (team need, growth, business); whether the scope grew over time. Hiring managers use this to pick the block they will drill into next.

## Best stories
- [[Configurable Risk Engine with Maker-Checker]] — the first block; proves you were trusted with correctness early.
- [[Five Microservices for the Utkarsh Neobank]] — the breadth block; a whole platform in a second stack.
- [[Building Bharat Agent Onboarding from Scratch]] — the depth block; end-to-end sole ownership.
- [[Spring Boot 3 Migration with Zero Downtime]] — the "SDE-2 signal" block; platform work across services.

## Answer outline
1. Header line (5 s): Niyo, Dec 2022 to present, backend engineer.
2. Risk Engine, Jan–Apr 2023 (15 s) → pivot: "that got me moved onto the new bank".
3. Utkarsh, Jun 2023–Jul 2024 (25 s) → pivot: "when that stabilised I moved to the Yes Bank and NSDL side".
4. Bharat CS / VAS, NSDL, Ledger, Inventory, Oct 2023–now (30 s) → pivot: "which is where the migrations came in".
5. Close (10 s): what you own now, what you are looking for.

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I joined Niyo in December 2022 as a backend engineer. My first project, January to April 2023, was the risk engine — a multi-module Spring Boot service with ten-plus validators, Sign3 integration for digital-footprint checks, and a maker-checker approval flow for rule changes. That is where I picked up the habit of parameterised tests and clean Sonar gates.

In June 2023 I moved to the Utkarsh Small Finance Bank neobank, where I was the primary developer on its NestJS services — a customer service with eKYC and video KYC, a BFF, a transaction service with NEFT, IMPS and internal transfers and a ₹5 lakh daily limit, and a card service, with a small fix in the bank connector. I also built the account-opening-form PDF pipeline that uploads to the bank over SFTP.

From late 2023 I also worked on the Bharat value-added-services backend in TypeScript, and from mid-2024 on the Java side: Bharat customer service, NSDL Payments Bank services including the Lambda-based S2S callback API, the ledger service, and the inventory manager. The headline there is the agent onboarding service, which I built from an empty repository, effectively on my own — 544 commits.

Across those I led the Spring Boot 2-to-3 and Java 8-to-17 migrations without downtime, the Kafka cluster migration, and the Facets Cloud migration across five services. Today I own those services end to end, and I am looking for SDE-2 scope.

## Traps
> [!warning] What a weak answer sounds like
> Jumping around in time, skipping the transitions ("then I did NSDL stuff"), or spending 60 seconds on the first job and 5 on the current one. The resume is one page: the walk must be proportional to it. Never say a number out loud that is not on the page.

## Follow-ups
1. "Why so many services in parallel — were you spread thin?" — ownership of a cluster, not fragments; see [[A System You Own End to End]].
2. "Which migration was hardest and why?" — bridge to [[A Migration You Led]].
3. "Who else was on the Utkarsh team?" — be honest about team size; own the five services' backend, not the whole product.
4. "What is the gap between Jul 2024 and Oct 2024 on agent onboarding?" — explain the NSDL and inventory work that overlaps.

## Related
### Themes
- [[Ownership]] · [[Migrations & Modernisation]]
### Other questions and frameworks
- [[Tell Me About Yourself]]
- [[A Migration You Led]]
- [[Resume Walkthrough Script]] · [[Behavioural Round Formats]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Confirm the final resume block order (the playbook recommends Agent Onboarding first on the page — decide whether to walk chronologically or page-order).
- [ ] Confirm team sizes per block so "I" vs "we" is defensible.
