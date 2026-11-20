---
title: Building Bharat Agent Onboarding from Scratch
type: story
project: Bharat Agent Onboarding
period: "Oct 2024 – present"
themes: [Ownership, Technical Trade-offs, Ambiguity & Prioritisation]
verified: false
tags: [story, ownership, technical-trade-offs, ambiguity-prioritisation]
aliases: [Agent Onboarding story, 544 commits story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Background Verification with Face Match and PDF Reports]]", "[[Facets Cloud Migration of Agent Onboarding]]", "[[Ownership]]", "[[Technical Trade-offs]]", "[[Ambiguity & Prioritisation]]"]
summary: "The anchor story: Kunal built the NSDL Payments Bank agent-onboarding microservice end to end over 17 months as effectively the sole developer (544 commits) — login/OTP, invite, risk, IAM, BGV, approvals, Kafka activity tracking — and chose a multi-channel controller layout that let agent, app and back-office APIs evolve independently."
created: 2026-11-04
updated: 2026-11-20
---

# Building Bharat Agent Onboarding from Scratch

> [!abstract] Headline result
> I built the entire agent-onboarding service for the NSDL Payments Bank partnership from an empty repo to production — 544 commits over 17 months as effectively the sole developer — covering login/OTP, agent invite, risk scoring, IAM provisioning, background verification, multi-level approvals and Kafka-based activity tracking, and it now runs the full agent lifecycle from invite to activation.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The project I own most completely is the agent-onboarding service for NSDL Payments Bank — I started it from an empty repository in October 2024 and have shipped every feature in it since, so I can talk about any layer of it."

## Situation

Niyo's partnership with NSDL Payments Bank needed a service to onboard agents — business correspondents who in turn onboard customers. The agent lifecycle had to be built: invitation by a distributor, OTP login, risk assessment, user provisioning, background verification, business approval, and activity tracking with dormancy. The service has three kinds of client with different permissions: agent-facing endpoints, the mobile app and a web back-office. Stack: Java 17, Spring Boot 3, MongoDB, Kafka, SQS, S3, and Retrofit clients to IAM, Digio, the risk engine, the notification service, the PII vault and the NSDL customer service. The first feature, the login module, dates from October 2024; the latest work is from March 2026.

## Task

I built the service — 544 commits, 426 excluding merges, over about seventeen months, as effectively its only developer: the architecture, the features, the pipeline, the deployment and the production fixes. `<Add who defined the business rules, who tested, and who reviewed your code.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Started with login.** The first feature (NSDL-98, NSDL-109) was generate, verify and resend OTP through the notification service, a JWT issued after verification, and OTP mocking in dev and UAT to unblock testing.
2. **Chose a multi-channel controller layout** — `/ag` for agents, `/app` for the mobile app, `/wb` for the web back-office — each with its own controllers and permissions, so that each channel's API can evolve independently. The alternative is a single API with role checks inside it.
3. **Layered it as service, DAO and repository on MongoDB**, with an `AgentSequence` collection for auto-incrementing agent codes and employee IDs, and compound indexes for the approval queries.
4. **Integrated the surrounding systems through Retrofit clients**, one API-client service per dependency: IAM (create user; uniqueness of mobile and email), the risk engine (assessment before activation, with its own exception type, and a 15-minute JWT expiry on that flow), Digio (face match), the PII vault, the PDF converter, long codes, and the NSDL customer service (penny drop).
5. **Built the compliance core**: background verification with a face match and a generated report (see [[Background Verification with Face Match and PDF Reports]]), and a business approval flow (BHAR-11, BHAR-337) with permission-based access, approver lookup through IAM, and activity logging with the current user and the approver.
6. **Made activity tracking event-driven** (BHAR-258, BHAR-199): a Kafka producer and consumers on internal topics, two workers, batch processing with parallelised publishing, an activity status of active, dormant or blocked, an SQS-based cron worker, and a grace period for dormant agents (BHAR-323).
7. **Versioned the API to take mobile numbers out of URL paths** (BHAR-392, April–May 2025): the old endpoints were kept for previous app versions and v2 endpoints added for new ones.
8. **Hardened it**: fixed every Sonar code smell (thirty-plus commits), removed temporary test endpoints before production, moved secrets to AWS Secrets Manager, replaced external IFSC calls with a local lookup, and later migrated the service to Facets Cloud (see [[Facets Cloud Migration of Agent Onboarding]]).

```mermaid
flowchart TD
    ag["/ag: agent-facing"] --> svc["Agent-onboarding service:<br/>service, DAO, repository"]
    appc["/app: mobile app"] --> svc
    wb["/wb: web back-office"] --> svc
    svc --> mongo[("MongoDB: agents,<br/>activity log, sequence")]
    svc --> ext["Retrofit clients: IAM, risk engine,<br/>Digio, PII vault, notification, NSDL"]
    svc --> kafka[("Kafka topics")]
    kafka --> wk["Workers: new-agent onboarding,<br/>onboarding activity"]
    sqs["SQS"] --> cron["Cron worker: active,<br/>dormant, blocked"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Building Bharat Agent Onboarding from Scratch — Action.excalidraw]]
> [[Building Bharat Agent Onboarding from Scratch — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Scope delivered | Login/OTP, invite, search & status, risk, IAM, BGV, approvals, activity tracking, app APIs, IFSC local lookup, penny drop, v2 APIs |
| Volume | 544 commits over ~17 months (426 non-merge) |
| Operational posture | Facets Cloud deployment, Datadog APM, secrets in ASM, Spring Boot 3.3.9 → 3.5.11 LTS |
| Business meaning | Agents can be onboarded with compliance checks (risk + BGV + approval) before they onboard customers |
| Agents onboarded / activation time | `<add metric>` |
| Production incidents attributable to the service | `<add metric>` |

## Reflection

> [!todo] Fill in from memory
> Which design decision would you make differently? Who else can run this service today? What did being the only developer cost — and what did it give you?

Two things the record supports. The repository has two test classes, and much of the validation went through temporary endpoints in UAT that were removed by hand before each production release — it worked, and it does not protect the next change. And a service with one developer is a risk to the team: the honest version of this story includes what you did, or would do, about hand-over.

## 30-second version

I built the agent-onboarding service for NSDL Payments Bank from an empty repository — 544 commits, effectively on my own — covering OTP login, invites, risk assessment, user provisioning, background verification with a face match, business approvals and Kafka-based activity tracking. The design decision I would point to is the split into `/ag`, `/app` and `/wb` channels, which lets the three kinds of client evolve their APIs independently.

## 2-minute version

In October 2024 Niyo needed to onboard field agents for its NSDL Payments Bank product, and there was no service for it. I built it from the first commit.

I started with login — OTP through our notification service, a JWT after verification, and OTP mocking in dev and UAT so that testing was not blocked. Then I set the structure: separate controller packages for agents, the mobile app and the web back-office, each with its own permissions, over a service, DAO and repository stack on MongoDB.

The surrounding systems — IAM, the risk engine, Digio, the PII vault, the PDF converter, NSDL's customer service — each got its own Retrofit client. The compliance core is background verification: document collection, a face match, a PDF report with the PAN masked. Approvals have permission checks and an activity log that records the user and the approver. Activity tracking is event-driven: Kafka workers, plus an SQS-triggered cron that moves agents between active, dormant and blocked, with a grace period.

When mobile numbers had to come out of URL paths, I added v2 endpoints and kept the old ones for older app versions. Later I moved the service to Facets Cloud with Datadog APM and Secrets Manager.

It now runs the agent lifecycle from invite to activation `<add metric>`. What I would change is to invest in automated tests earlier, instead of test endpoints removed by hand — and to bring a second engineer into it sooner.

## Follow-up probes

- **"Why three controller packages instead of one API with roles?"** → Independent evolution per client team and one permission model per channel; the cost is some duplicated DTOs, which I accepted.
- **"How did you generate unique agent codes in Mongo?"** → An explicit `AgentSequence` counter collection. Know how the increment is made atomic, and why the codes are sequential rather than random `<confirm the reason>`.
- **"What broke in production?"** → NPEs in the BGV face-match score handling (score arrived as a string), a circular dependency in the security config fixed with a separated config and lazy beans, readiness probes fixed by moving metrics to port 8081.
- **"How did you test?"** → Unit tests on activity log and cron services, OTP mocking in dev/UAT, temporary UAT endpoints for Kafka and grace-period flows, deleted before prod. Be honest that coverage was thin.
- **"What was your role versus the team's?"** → I wrote the service. Say exactly who defined the rules, who tested, who reviewed and who ran the shared infrastructure.
- **"Why Kafka plus SQS instead of one?"** → Kafka for event fan-out between workers; SQS as a simple scheduled trigger for the cron worker. Say whether you would simplify today.
- **"What would you do differently?"** → Tests earlier, a second engineer earlier, and fewer temporary endpoints.
- **"How many agents does it handle?"** → `<add metric>` — have the number ready.

## Questions this story answers

- [[A Project You Are Most Proud Of]]
- [[A System You Own End to End]]
- [[Going Beyond Your Role]]
- [[Handling Ambiguous Requirements]]
- [[Why SDE-2 Now]]
- [[Tell Me About Yourself]]
- [[A Compliance Constraint That Changed Your Design]]
- [[A Security Finding You Fixed]]
- [[A Technical Decision You Regret]]
- [[A Time You Mentored Someone]]
- [[Do You Have Questions for Us]]
- [[Handling PII and Compliance]]
- [[Walk Me Through Your Resume]]
- [[What Your Manager Would Say About You]]
- [[Where You See Yourself in Three Years]]
- [[Why Are You Leaving Niyo]]
- [[Working With Another Team]]
- [[Your Biggest Weakness]]
- [[Your Ideal Team]]
- [[Your Strengths]]

## Evidence to confirm

- [ ] 544 commits / 426 non-merge, first commit 2024-10-29, latest 2026-03-10
- [ ] "Effectively sole developer" — were there other contributors and how many commits did they have?
- [ ] Number of agents onboarded through the service, and time-to-activation
- [ ] JWT expiry of 15 minutes was for the risk flow specifically
- [ ] Which app versions kept the old (non-v2) endpoints and for how long
- [ ] Spring Boot version path 3.3.9 → 3.3.11 → 3.5.11
- [ ] Who reviewed my code on this service, and who else has committed to it
- [ ] What prompted moving mobile numbers out of URL paths (a review, an audit, my own initiative)
- [ ] What documentation or hand-over exists today
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Ownership]], [[Technical Trade-offs]], [[Ambiguity & Prioritisation]]
- Stories: [[Background Verification with Face Match and PDF Reports]], [[Facets Cloud Migration of Agent Onboarding]], [[Greenfield Lending Offers Service]], [[Five Microservices for the Utkarsh Neobank]]
- Frameworks: [[Resume Walkthrough Script]], [[Story Selection Matrix]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Which single number best conveys scale to an interviewer who does not know Niyo — agents, distributors, or transactions those agents enabled?
- [ ] Can I name one decision I would reverse, with a reason, in under 20 seconds?
