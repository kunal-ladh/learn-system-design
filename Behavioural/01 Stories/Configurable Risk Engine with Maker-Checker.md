---
title: Configurable Risk Engine with Maker-Checker
type: story
project: Risk Engine
period: "Jan 2023 – Apr 2023"
themes: [Technical Trade-offs, Security & Compliance, Failure & Learning]
verified: false
tags: [story, technical-trade-offs, security-compliance, failure-learning]
aliases: [Risk engine story, Maker-checker story, nc-risk-engine story, First project story]
priority: medium
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Building Bharat Agent Onboarding from Scratch]]", "[[Background Verification with Face Match and PDF Reports]]", "[[A Mistake I Owned]]", "[[Security & Compliance]]", "[[Technical Trade-offs]]"]
summary: "Kunal's first-project story: on Niyo's risk engine — a rule-based service that scores customers during onboarding from identity, financial and digital-footprint data — he built the configuration APIs (lines of business, attributes, ordered sub-rules, preferences), ten validators with parameterised tests, the Sign3 integration, Excel bulk upload and download, and the maker-checker approval flow for rule changes, and fixed the bug that let a change request be approved twice."
created: 2026-11-19
updated: 2026-11-20
---

# Configurable Risk Engine with Maker-Checker

> [!abstract] Headline result
> In my first four months at Niyo I built major parts of the risk engine that scores customers during onboarding — configuration APIs with ordered sub-rules, ten validators with parameterised tests, the Sign3 digital-footprint integration, Excel bulk operations, and a maker-checker workflow so that no risk rule changes without a second person's approval — and it shipped to production in April 2023 for use across Niyo's banking products.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "My first project was a rule engine for customer risk, and the most important feature in it was not a rule — it was that nobody, including the person who wrote a rule, could put it live alone."

## Situation

I joined Niyo in December 2022 and started on `nc-risk-engine` in January 2023: a multi-module Maven service (API, worker, commons) on Java 17, Spring Boot 3, MongoDB and Kafka. It evaluates a customer's risk profile during onboarding using rules that the risk team configures, with data from third parties — Sign3 for digital and social footprint, CKYC for identity. Because the rules decide who may open an account, changing a threshold is a compliance-relevant act: it has to be attributable and reviewed before it takes effect. Bulk changes had to arrive and leave as files.

## Task

As a new SDE-1 I owned a large share of the service's implementation (215 commits between January and April 2023): the configuration APIs, the validators and their tests, the Sign3 integration and report download, the bulk upload and download paths, the preference approval workflow, and the quality work to get the codebase through the Sonar gate.

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Built the configuration model as APIs the risk team could drive**: lines of business (full CRUD), attributes for risk parameters, sub-rules with explicit ordering — the order rules run in is part of the rule — and utility endpoints for operations.
2. **Implemented maker-checker for preferences.** A change is created or updated as a request and only takes effect after approve; reject discards it. The person who makes a change cannot be the reason it is live. Rejected alternative: edit-in-place with an audit log — it records a bad change after it has already affected customers.
3. **Wrote ten validators as separate units** — address, CKYC, common, CRIF, device id, email, income, IP address, occupation, PIN code — each with parameterised unit tests, so a new case is one more row in a table rather than a new test method; plus the social-count gate, set at an 80% threshold.
4. **Integrated Sign3** for digital-footprint data — presence on WhatsApp, Google, LinkedIn and Skype — enriched the risk profile with it, and built a user-report download in Excel for the risk team.
5. **Built bulk operations for how the risk team actually works**: Excel upload and download and a bulk override for rules. I had built CSV as well and later removed it in favour of Excel only, for a cleaner experience — and one parser to keep correct instead of two.
6. **Fixed the failure modes that the approval flow exposed**: a change request could be approved twice (NIYOB-1703), which I fixed; bulk override accepted null rows (NIYOB-1704); a null-pointer in user CKYC details; an ordering bug in update-sub-rule; an auth gap on the user-details API.
7. **Paid the quality debt as I went**: service-layer tests, a separated data-access layer, Sonar code-smell fixes across the codebase.

```mermaid
flowchart TD
    maker["Maker: creates or<br/>updates a preference"] --> req["Change request<br/>PENDING"]
    req --> checker{"Checker decides"}
    checker -->|"approve"| live["Preference live<br/>rules use it"]
    checker -->|"reject"| drop["Request closed<br/>nothing changes"]
    live --> eval["Risk evaluation:<br/>ordered sub-rules"]
    eval --> val["Validators<br/>identity, financial, digital"]
    val --> score["Risk profile<br/>for onboarding"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Configurable Risk Engine with Maker-Checker — Action.excalidraw]]
> [[Configurable Risk Engine with Maker-Checker — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Shipped | Risk engine completed and in production, April 2023; used across products for customer risk scoring |
| Scope of my work | 215 commits; LOB, attribute, sub-rule and preference APIs; 10 validators; Sign3 integration; Excel bulk operations; maker-checker workflow |
| Quality | Parameterised unit tests across validators and services; Sonar fixes; separated DAL |
| Bugs fixed | Duplicate approval (NIYOB-1703), null rows in bulk override (NIYOB-1704), CKYC NPE, sub-rule ordering, auth on user details |
| Test coverage percentage at release | `<add metric>` |
| Number of products or onboarding flows using the engine | `<add metric>` |
| Rule changes handled through maker-checker per month | `<add metric>` |

## Reflection

The duplicate-approval bug is the part I learnt from (recall the real root cause before telling it). The lesson I took is general: an approval is a state transition — pending to approved, once — not an action that can be applied again. Since then I ask "what if this arrives twice?" before writing any approval, payment or dispatch handler; the same question applies to the duplicate-transfer prevention I built later on the Utkarsh platform. I would also be more careful with the phrase "built from scratch": I built a large share of this service as a new joiner, with a team and reviewers around me, and the accurate version of that sentence is stronger than the inflated one.

## 30-second version

My first project at Niyo was a risk engine that scores customers at onboarding. I built its configuration APIs, ten validators with parameterised tests, a third-party digital-footprint integration and Excel bulk operations. The feature that mattered most was maker-checker: a risk-rule change is a request that only goes live when a second person approves it. I also fixed a bug where a request could be approved twice — which taught me to treat approvals as state transitions, not repeatable actions.

## 2-minute version

I joined Niyo in December 2022 and my first project was the risk engine — the service that evaluates a customer's risk during onboarding from identity, financial and digital-footprint data, using rules the risk team configures. I built the configuration surface: lines of business, attributes, and sub-rules with explicit ordering, because the order rules run in is part of their meaning. I wrote ten validators — address, CKYC, CRIF, device, email, income, IP, occupation, PIN and a common one — each as its own unit with parameterised tests, so adding a case is adding a row. I integrated Sign3 for digital footprint and built the Excel report the risk team downloads. Since that team lives in spreadsheets, bulk upload and download were first-class; I started with CSV and Excel and deliberately dropped CSV to have one format and one set of parsing rules. The design decision I would highlight is maker-checker. A change to a risk preference is created as a request and has no effect until someone else approves it. An audit log alone would only tell you about a bad threshold after it had already blocked or admitted customers. The lesson came from a bug in exactly that flow: a change request could be approved twice. I fixed it, and the habit it left is to treat an approval as a state transition that can happen once, and to ask "what happens if this arrives twice?" about every approval or payment path since. It shipped in April 2023.

## Follow-up probes

- **"What exactly is maker-checker and why not just audit logs?"** → Dual control: prevention versus detection. Logs tell you after customers were affected.
- **"How did you fix the double approval?"** → Conditional update on the request's status (pending → approved) so the second attempt finds nothing to transition; be ready to say whether it was an atomic database update — confirm.
- **"Can a maker approve their own change?"** → Know the answer for this system and how it was enforced.
- **"How are rules ordered and evaluated?"** → Explicit order on sub-rules; say whether evaluation short-circuits.
- **"What does the 80% social-count gate do?"** → Say precisely; do not improvise the semantics.
- **"Why remove CSV?"** → One format, one parser, one set of bugs; the users were already in Excel.
- **"What was yours versus the team's?"** → New joiner owning large implementation areas with reviewers; do not claim the architecture if it predated you.
- **"What would you redesign now?"** → Versioned rule sets with effective dates, a dry-run of a change against recent applications before approval.

## Questions this story answers

- [[Tell Me About Yourself]]
- [[Walk Me Through Your Resume]]
- [[Designing for Auditability]]
- [[A Compliance Constraint That Changed Your Design]]
- [[How You Ensure Code Quality]]
- [[A Time You Failed]]
- [[A Time You Learned Something Quickly]]
- [[Deciding What Not to Build]]
- [[Idempotency in Payments]]
- [[Money-Movement Correctness]]
- [[Regulated-Environment Trade-offs]]
- [[Testing Financial Flows]]
- [[The Hardest Bug You Debugged]]
- [[Your First 90 Days]]

## Evidence to confirm

- [ ] Whether "built from scratch" is accurate or whether the service existed and you built major areas (the two source documents differ in tone)
- [ ] How the duplicate-approval fix was implemented (state check, atomic update, unique constraint)
- [ ] Whether a maker can approve their own request, and where that is enforced
- [ ] The meaning of the 80% social-count gate
- [ ] Which products used the engine at launch and whether it is still in use
- [ ] Java and Spring Boot versions in early 2023 (sources say Java 17, Spring Boot 3.x)
- [ ] Team size and who reviewed your work
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Technical Trade-offs]], [[Security & Compliance]], [[Failure & Learning]]
- Stories: [[Building Bharat Agent Onboarding from Scratch]], [[Fund Transfers with Limits, OTP and Duplicate Prevention]], [[Background Verification with Face Match and PDF Reports]], [[A Mistake I Owned]]
- Frameworks: [[Resume Walkthrough Script]], [[STAR Method for SDE-2]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I explain maker-checker to a non-fintech interviewer in two sentences?
- [ ] How would I add "preview the effect of this rule change" to the approval screen?
