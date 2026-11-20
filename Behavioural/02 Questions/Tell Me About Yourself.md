---
title: Tell Me About Yourself
type: question
category: Generic
themes: ["Ownership", "Customer & Business Impact"]
stories: ["[[Configurable Risk Engine with Maker-Checker]]", "[[Five Microservices for the Utkarsh Neobank]]", "[[Building Bharat Agent Onboarding from Scratch]]"]
tags: [question, generic, ownership, customer-business-impact]
summary: "The 90-second opener: three project blocks in chronological order, each with one number, ending on what you want next — it sets the agenda for every follow-up in the round."
related: ["[[Walk Me Through Your Resume]]", "[[Resume Walkthrough Script]]", "[[A Project You Are Most Proud Of]]", "[[Ownership]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-20
---

# Tell Me About Yourself

> [!abstract] What they are really asking
> "Give me the shape of your career in 90 seconds so I know which follow-ups are worth my time" — it is a pitch, not a biography.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (Hint: the trap is listing fourteen repos.)

## What they are really assessing
Whether you can summarise yourself at the right altitude, whether you know what your strongest evidence is, and whether your "why I am here" sentence matches the role. They are also deciding which of your projects to dig into, so every block you mention must survive a 10-minute probe.

## Best stories
- [[Configurable Risk Engine with Maker-Checker]] — the "I started with correctness in a regulated system" opener.
- [[Five Microservices for the Utkarsh Neobank]] — the architecture block: five services, a full neobank, a different stack.
- [[Building Bharat Agent Onboarding from Scratch]] — the ownership block: sole developer, 544 commits, from invite to activation.

## Answer outline
1. One-line identity (10 s): backend engineer, 3+ years, banking microservices at Niyo, Java + TypeScript.
2. Block 1 — Risk Engine (15 s): first project, what it was, one number.
3. Block 2 — Utkarsh (20 s): five services from scratch, what they did, the hardest part.
4. Block 3 — Bharat / NSDL / Ledger / Inventory (25 s): agent onboarding as the headline, migrations as the SDE-2 signal.
5. Now (15 s): what you own today and why you are looking for SDE-2 scope.

```mermaid
flowchart LR
  n1["Identity<br/>3+ yrs, fintech backend"] --> n2["Risk Engine<br/>Jan–Apr 2023"]
  n2 --> n3["Utkarsh<br/>5 services, NestJS"]
  n3 --> n4["Bharat / NSDL<br/>agent onboarding, migrations"]
  n4 --> n5["Now<br/>why SDE-2"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Tell Me About Yourself — Answer outline.excalidraw]]
> [[Tell Me About Yourself — Answer outline.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I am a backend engineer with more than three years at Niyo, where I have built banking microservices for three partner banks, mostly in Java and Spring Boot, with a year in TypeScript and NestJS.

I started on a configurable risk engine — a multi-module Spring Boot service with ten-plus validators and a maker-checker workflow for rule changes, where I learned to ship fast inside a regulated system without breaking correctness.

In mid-2023 I moved to the Utkarsh neobank, where I was the primary developer on five NestJS microservices: customer onboarding with eKYC and video KYC, fund transfers with daily limits and OTP, cards, a BFF, and an account-opening PDF pipeline that uploads to the bank over SFTP.

Since mid-2024 I have owned several production services on the Bharat and NSDL Payments Bank side. The headline is the agent onboarding service, which I built from an empty repository, effectively as its only developer — 544 commits — covering login, background verification with face match, approvals and Kafka-based activity tracking. Alongside that I led Spring Boot 3 and Java 8-to-17 upgrades without downtime, and Kafka and Facets Cloud migrations across several services.

I am looking for an SDE-2 role where I own system design decisions, not just services.

## Traps
> [!warning] What a weak answer sounds like
> A chronological list of tickets, no numbers, four minutes long, ending with "that's about it". Or starting with college. Or naming every one of the fourteen repos. Keep each block to one sentence of *what*, one of *why it was hard*, one number.

## Follow-ups
1. "Which of those was the hardest?" — pick agent onboarding or the Spring Boot 3 migration and have the 2-minute version ready.
2. "Why did you move from Java to NestJS and back?" — team need; frame as breadth, not drift.
3. "What did you personally do versus the team on Utkarsh?" — see the I-vs-we rule in [[STAR Method for SDE-2]].
4. "Why SDE-2?" — bridge to [[Why SDE-2 Now]].

## Fintech angle
Say "partner banks" and name them (Utkarsh SFB, Yes Bank, NSDL PB) — fintech interviewers immediately know what integration pain that implies. Mention one compliance detail (PAN masking, maker-checker) so they know you have lived inside RBI/partner-bank guidelines.

## Related
### Themes
- [[Ownership]] · [[Customer & Business Impact]]
### Other questions and frameworks
- [[Walk Me Through Your Resume]]
- [[A Project You Are Most Proud Of]]
- [[Resume Walkthrough Script]] · [[Answer Timing & Structure]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Confirm the exact current title (the contributions file says SDE-1) and how to say it without underselling.
