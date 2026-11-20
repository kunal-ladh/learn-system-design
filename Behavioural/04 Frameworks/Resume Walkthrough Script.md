---
title: Resume Walkthrough Script
type: framework
tags: [framework, resume, introduction]
aliases: [Resume walkthrough, Career narrative, Two-minute introduction, Elevator pitch]
summary: "A two-minute chronological walkthrough in three chapters — a risk engine, a neobank on NestJS, production banking services on Java — each joined by a pivot sentence, closing on scope and what you want next; with 60-second and 3-minute variants and a table for tailoring it to the role."
related: ["[[Walk Me Through Your Resume]]", "[[Tell Me About Yourself]]", "[[Why SDE-2 Now]]", "[[Answer Timing & Structure]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Resume Walkthrough Script

> [!abstract] In one sentence
> Three chapters in order — a risk engine, a neobank, production ownership — with a pivot sentence between each and a close that names the scope you want next: two minutes, about 300 words.

**Map:** [[Frameworks MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> What single word links your three chapters? If you cannot name it, your walkthrough is a list. (One answer is at the end of the script.)

## The arc

```mermaid
flowchart LR
    a["BITS Pilani<br/>B.E. Electrical and Electronics"] --> b["Dec 2022<br/>joined Niyo"]
    b --> c["Chapter 1: risk engine<br/>Jan to Apr 2023<br/>Java, Spring Boot"]
    c --> d["Chapter 2: Utkarsh neobank<br/>Jun 2023 to Jul 2024<br/>five NestJS services"]
    d --> e["Chapter 3: Bharat and NSDL<br/>mid-2024 to now<br/>own, migrate, operate"]
    e --> f["Next:<br/>SDE-2 scope"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Resume Walkthrough Script — The arc.excalidraw]]
> [[Resume Walkthrough Script — The arc.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



| Chapter | What it proves | The story behind it |
|---|---|---|
| Risk engine | You were trusted with correctness in a regulated product from the start | [[Configurable Risk Engine with Maker-Checker]] |
| Utkarsh neobank | Breadth: a whole product, in a second language | [[Five Microservices for the Utkarsh Neobank]] |
| Bharat and NSDL | Depth: one service owned in full; live systems changed safely | [[Building Bharat Agent Onboarding from Scratch]], [[Ledger Service Java 8 to 17 Migration]] |

## The two-minute script

> I am a backend engineer. For nearly four years at Niyo I have built banking systems for three partner banks, mostly in Java and Spring Boot and for a stretch in TypeScript.
>
> I studied electrical and electronics engineering at BITS Pilani and joined Niyo in December 2022. `<One line: how you moved from electronics into software.>`
>
> My first project was a risk engine that scores customers during onboarding. In about four months I built its validators, an external digital-footprint integration and a maker-checker workflow, so that no risk rule changes without a second person's approval. It shipped in April 2023, and it taught me what correctness means in a regulated product.
>
> **That led to something larger — a whole product rather than a tool.** From mid-2023, for a little over a year, I was the primary developer on the five NestJS services behind a neobank for Utkarsh Small Finance Bank: onboarding with KYC, fund transfers with limits and duplicate protection, cards and statements, together with the pipelines and logging those services shared.
>
> **Once that was live, I moved from building new systems to owning ones in production.** Since mid-2024 I have worked on our Bharat banking products with Yes Bank and NSDL Payments Bank, back in Java. I built the agent-onboarding service from an empty repository, largely on my own. I led framework upgrades on live services — one of them from Java 8 to 17 — and moved several services to a new deployment platform and new Kafka clusters. When those services broke in production, I was the one who fixed them.
>
> **So the thread is scope:** features, then a platform, then production ownership. What I want next is `<SDE-2 scope at this company — larger scale, stronger design review, a particular domain>`.

The two bold pivot sentences carry the listener from one chapter to the next. Keep them even when you cut everything else.

## Three lengths

| Version | Use | What changes |
|---|---|---|
| **60 seconds** | Recruiter screen; "tell me about yourself" before a technical round | One sentence per chapter, both pivots, the close. Drop the education line unless asked. |
| **2 minutes** | "Walk me through your resume" | The script above. |
| **3 minutes** | Hiring-manager round | The script, with chapter three expanded into one story — choose it from the table below. |

## Tailor the third chapter to the role

| If the role is about | Lead chapter three with | Then mention |
|---|---|---|
| Payments, banking, fintech | Fund transfers and the bank integrations | Compliance work: verification, approvals, audit |
| Event-driven systems, Kafka | The Kafka cluster migration and the rebalancing incident | Real-time events to the app |
| Platform, infrastructure, reliability | The framework and platform migrations | Observability and security scanning |
| Product engineering, general backend | The agent-onboarding service end to end | The neobank's breadth |
| A Node or TypeScript team | The neobank chapter — give it more time | That you moved to Java afterwards and are productive in both |

## Leave out

- The list of repositories. Say "several services"; name one.
- Every technology you have touched. Name a stack per chapter.
- More than one commit count. If you use one, use the service you built alone.
- Why you are leaving — it is a separate question: [[Why Are You Leaving Niyo]].
- Anything that is not on the resume in front of them.

## Probes this invites

| They ask | Go to |
|---|---|
| "Which of those are you proudest of?" | [[A Project You Are Most Proud Of]] |
| "You have been at one company for nearly four years — why move now?" | [[Why Are You Leaving Niyo]], [[Why SDE-2 Now]] |
| "Why the switch from TypeScript back to Java?" | The honest reason `<add>`; then what each taught you |
| "Largely on your own — who else was there?" | Exact team shape; see [[A System You Own End to End]] |
| "Tell me more about the migrations." | [[A Migration You Led]] |
| "What is your current title and level?" | Exact; then scope, not tenure — [[Why SDE-2 Now]] |

> [!warning] Walkthrough faults
> - Speaking in a different order from the page.
> - A minute on the first project and ten seconds on the current one — spend time in proportion to recency.
> - Transitions that say nothing: "then I did some NSDL work".
> - Numbers spoken aloud that are not on the resume, or two different totals for the same thing.
> - Ending without saying what you want next.

## Evidence to confirm

- [ ] Graduation year, and the line about moving from electronics to software.
- [ ] Current title and level, exactly as HR records it.
- [ ] "Three partner banks": Utkarsh SFB, Yes Bank, NSDL Payments Bank — and that the resume says the same.
- [ ] Which commit total the resume uses, and what it counts. Three different totals appear in my own notes (about 2,200, 4,100-plus and 4,900); quote only one.
- [ ] Team shape for each chapter (how many engineers, my role among them).

## Related

- Questions: [[Walk Me Through Your Resume]], [[Tell Me About Yourself]], [[Why SDE-2 Now]], [[Why This Company]]
- Frameworks: [[Answer Timing & Structure]], [[Story Selection Matrix]], [[Behavioural Round Formats]]

## Open questions

- [ ] Record the two-minute version. Is it under 2:10?
- [ ] My one-line reason for each move between chapters — was it my choice, or the team's need?
