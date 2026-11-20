---
title: Behavioural Round Formats
type: framework
tags: [framework, interview-formats, leadership-principles]
aliases: [Round formats, Hiring manager round, Bar raiser round, Leadership principles round, Culture round]
summary: "The same stories are graded differently by round: a recruiter checks fit and motivation, a hiring manager grades scope and judgement, a principles or bar-raiser round grades values with evidence, and a peer round grades what you are like to work with — with Amazon's sixteen leadership principles mapped onto this vault's themes."
related: ["[[Story Selection Matrix]]", "[[STAR Method for SDE-2]]", "[[Follow-up Probes and How to Handle Them]]", "[[Questions to Ask the Interviewer]]", "[[Resume Walkthrough Script]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Behavioural Round Formats

> [!abstract] In one sentence
> Who is asking decides what is being graded: fit and motivation for a recruiter, scope and judgement for a hiring manager, principles with evidence in a values or bar-raiser round, and working style in a peer round — so the same story needs a different emphasis each time.

**Map:** [[Frameworks MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> You tell the agent-onboarding story to a hiring manager and to a bar raiser. What should be different about the two tellings?

## The rounds

| Round | Who | What they grade | Bring |
|---|---|---|---|
| Recruiter screen | Recruiter | Motivation, level fit, clear communication, logistics | The 60-second walkthrough, why this company, why now, your questions about the process |
| Hiring-manager round | Your likely manager | Scope you have owned, judgement, how you handle failure and conflict, whether they could give you a service | The 3-minute walkthrough, one project in depth, a failure, a disagreement |
| Project deep dive | A senior engineer | Whether you made the decisions you describe; depth three or four levels down | One system you can draw and defend; see [[A System You Own End to End]] |
| Principles or bar-raiser round | Someone outside the hiring team | Values with evidence; consistency across your answers; whether you raise the standard | Two stories per principle, numbers, and patience with follow-ups |
| Peer or culture round | Future teammates | What you are like in a review, an incident, a disagreement | Feedback given and received, a conflict, your questions about how the team works |

```mermaid
flowchart LR
    r["Recruiter screen:<br/>fit and motivation"] --> t["Technical rounds:<br/>coding and design"]
    t --> d["Project deep dive:<br/>did you decide it?"]
    d --> h["Hiring manager:<br/>scope and judgement"]
    h --> b["Principles or bar raiser:<br/>values with evidence"]
    b --> o["Decision"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Behavioural Round Formats — The rounds.excalidraw]]
> [[Behavioural Round Formats — The rounds.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



The order and the names vary by company, and loops change. Ask the recruiter: what are the rounds, what does each assess, and who will I meet?

## The hiring-manager round

The manager is asking one question: can I give this person a service and stop worrying about it?

- Expect "walk me through your resume", then a deep dive into whichever block they found most interesting.
- Expect "what was the hardest technical problem you solved?" — prepare the rebalancing incident, a framework migration and the platform migration.
- They grade judgement more than heroics: what you chose not to do, what you would change, how you handled being wrong.
- Have an answer about the person: what you want from a manager, and what your current one would say about you.

## The principles or bar-raiser round

Amazon is the reference case, and several other companies run something similar under their own names. Amazon describes its loop as two to seven interviewers, including a Bar Raiser — an objective third party, usually from another team — and recommends the STAR format. Its interviewers assess how your past work relates to the leadership principles.

How to prepare for it — this is advice, not Amazon's description:

- **Expect follow-ups to go deep.** "What exactly did you do?" "What was the number?" "Why that and not the alternative?" Prepare three or four layers on each story.
- **Assume the interviewers compare notes.** Use a different story with each interviewer where you can, and never tell two versions of the same one.
- **Say what you did.** "We" gives the interviewer nothing to write down.
- **Bring numbers.** A result without one will be asked for one.

### Amazon's sixteen leadership principles, mapped to this vault

| Principle | Theme here | Your first-choice story |
|---|---|---|
| Customer Obsession | [[Customer & Business Impact]] | [[Fund Transfers with Limits, OTP and Duplicate Prevention]] |
| Ownership | [[Ownership]] | [[Building Bharat Agent Onboarding from Scratch]] |
| Invent and Simplify | [[Technical Trade-offs]] | [[Template-Based SMS Notification System]] |
| Are Right, A Lot | [[Technical Trade-offs]] | [[Lambda to Kubernetes Consolidation]] |
| Learn and Be Curious | [[Mentoring & Growth]] | [[Configurable Risk Engine with Maker-Checker]] |
| Hire and Develop the Best | [[Mentoring & Growth]] | [[Mentoring and Code Review]] — template |
| Insist on the Highest Standards | [[Security & Compliance]] | [[Security Remediation Waves]] |
| Think Big | [[Leadership Without Authority]] | [[Facets Cloud Migration of Agent Onboarding]] |
| Bias for Action | [[Reliability & Incidents]] | [[Bulk Transaction Sync with Rate Limiting]] |
| Frugality | [[Technical Trade-offs]] | [[Lambda to Kubernetes Consolidation]] |
| Earn Trust | [[Failure & Learning]] | [[A Mistake I Owned]] — template |
| Dive Deep | [[Reliability & Incidents]] | [[Observability Uplift with Datadog and OpenTelemetry]] |
| Have Backbone; Disagree and Commit | [[Conflict & Disagreement]] | [[Disagreeing with a Product Decision]] — template |
| Deliver Results | [[Migrations & Modernisation]] | [[Ledger Service Java 8 to 17 Migration]] |
| Strive to be Earth's Best Employer | [[Mentoring & Growth]] | [[Mentoring and Code Review]] — template |
| Success and Scale Bring Broad Responsibility | [[Security & Compliance]] | [[Background Verification with Face Match and PDF Reports]] |

Four of your first choices are templates. For a principles-style loop, filling them is the most valuable preparation you can do: a disagreement and a mistake are staples of this kind of round.

## Other formats you may meet

- **A dedicated behavioural round under another name.** Large companies each have their own label for it; the content is the same themes. Ask what the round is called and what it grades.
- **Indian product companies.** Typically several technical rounds — problem solving, low-level design or machine coding, sometimes system design — and then a hiring-manager round that mixes a project deep dive with behavioural questions; some add a separate culture or values round. The mix varies by company and changes often. Ask.
- **Fintech companies.** Expect the fintech questions in this vault inside the hiring-manager round: correctness of money movement, working with a partner bank, compliance trade-offs.

## Same story, different telling

| Audience | Emphasise | In the agent-onboarding story |
|---|---|---|
| Recruiter | Scope in one line | "I built and own a service that takes an agent from invite to activation." |
| Hiring manager | Decisions, operations, what you would change | The channel layout, the production fixes, tests and hand-over as your gap |
| Bar raiser | The principle, the number, exactly what was yours | Ownership: what you did when it was nobody's job; `<add metric>` |
| Peer | How you work | How the app team consumed your APIs; how you took review |

> [!warning] Format mistakes
> - One story used for every question in a loop.
> - Telling the hiring manager a values-round answer: all principle, no technical depth.
> - Telling the bar raiser a deep-dive answer: all architecture, no "I", no result.
> - Not asking the recruiter what the rounds are.

## Sources

- [Amazon Leadership Principles](https://www.aboutamazon.com/working-at-amazon/our-leadership-principles) — sixteen principles, checked November 2026.
- [What's it like to interview at Amazon](https://www.aboutamazon.co.uk/news/working-at-amazon/whats-it-like-to-interview-at-amazon) — loop size, the Bar Raiser, STAR.

## Related

- Choosing stories per round: [[Story Selection Matrix]]
- The answer shape: [[STAR Method for SDE-2]]
- Layered follow-ups: [[Follow-up Probes and How to Handle Them]]
- What to ask each kind of interviewer: [[Questions to Ask the Interviewer]]
- Themes most probed: [[Ownership]], [[Conflict & Disagreement]], [[Failure & Learning]]

## Open questions

- [ ] For each company I am interviewing with: the round names, and what each assesses (ask the recruiter).
- [ ] Two stories per Amazon principle — which principles still have only one, or only a template?
