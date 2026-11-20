---
title: Questions to Ask the Interviewer
type: framework
tags: [framework, questions-to-ask, interview-close]
aliases: [Reverse interview, Questions for the interviewer, End-of-interview questions]
summary: "Fifteen questions grouped by who is in front of you — engineer, hiring manager, senior from another team, recruiter — each with the reason it works and what a good or worrying answer sounds like, plus two fintech extras and five questions to avoid."
related: ["[[Do You Have Questions for Us]]", "[[Why This Company]]", "[[Your Ideal Team]]", "[[Behavioural Round Formats]]", "[[Red Flags to Avoid]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Questions to Ask the Interviewer

> [!abstract] In one sentence
> Your questions are the last graded answer and your only chance to interview them: ask three, chosen for the person in front of you, each one showing what you will care about in the job.

**Map:** [[Frameworks MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which single question would tell you most about whether you want to work on a team? Decide, then see whether it is in the list.

## How to use this bank

- Ask **three** per interview: one about the work, one from your own experience, one for the person.
- Choose by interviewer — a recruiter cannot tell you about on-call, and an engineer should not be asked about level.
- Listen to the answer and respond to it with one sentence from your own experience. It is a conversation.
- Write the answers down afterwards. They are how you will choose between offers.

```mermaid
flowchart TD
    w{"Who is in<br/>front of you?"}
    w -->|"engineer on the team"| e["How the work is done:<br/>incidents, deploys, review"]
    w -->|"hiring manager"| h["What success looks like:<br/>priorities, ownership, feedback"]
    w -->|"senior from another team"| b["How the company works:<br/>decisions, standards"]
    w -->|"recruiter"| r["The process:<br/>rounds, level, timeline"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Questions to Ask the Interviewer — How to use this bank.excalidraw]]
> [[Questions to Ask the Interviewer — How to use this bank.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## For an engineer on the team

| # | Question | Why it works | Listen for |
|---|---|---|---|
| 1 | "When a service has an incident, what happens in the week after?" | Shows you care about learning from failure; comes from your own experience. | A written review and follow-up actions — or "we fix it and move on". |
| 2 | "How does a change get from a pull request to production, and how long does that usually take?" | Reveals delivery maturity in one answer. | Automated checks, staged roll-out, hours or days — or manual steps and release trains. |
| 3 | "What does on-call look like — rotation, how often you are paged, and what usually pages you?" | You will live with the answer. | A rota with numbers; alerts that mean something. |
| 4 | "Which part of the codebase would you rewrite if you could, and why has it not happened?" | Invites honesty; shows you expect imperfection. | Self-awareness about debt and a reason for the priority. |
| 5 | "What do you look for when you review code here?" | Tells you the team's real standards. | Correctness and tests before style; reviews within a day. |

## For the hiring manager

| # | Question | Why it works | Listen for |
|---|---|---|---|
| 6 | "What would you want me to have taken off your plate six months from now?" | Makes them picture you succeeding, and tells you the real job. | Something specific. Vagueness means the role is not defined. |
| 7 | "How is work chosen — and who decides what the team does not do?" | Shows product sense; reveals who holds the priorities. | A named process and the ability to say no. |
| 8 | "How is a service owned here — by a person, a pair or a team — and how do hand-overs work?" | Yours to ask: you have been the only developer on a service. | Shared ownership with clear accountability. |
| 9 | "What distinguishes the people who do well at this level on your team from those who struggle?" | Tells you how you will be judged. | Behaviours you recognise in yourself — or do not. |
| 10 | "How do you give feedback, and how often?" | Signals that you want it. | Regular one-to-ones; examples. |

## For a senior engineer or bar raiser from another team

| # | Question | Why it works | Listen for |
|---|---|---|---|
| 11 | "Can you tell me about a technical decision here that engineers disagreed with, and how it was settled?" | Tests whether disagreement is safe. | A real example and a process — not "we all align". |
| 12 | "What makes someone succeed here in their first year?" | They have seen many people join. | Concrete behaviours rather than slogans. |
| 13 | "When two teams need different things from a shared service, how is that resolved?" | Shows you think beyond one team. | Ownership and a mechanism, not escalation by default. |

## For the recruiter

| # | Question | Why it works |
|---|---|---|
| 14 | "What are the rounds, what does each one assess, and who will I meet?" | You cannot prepare for a format you do not know — see [[Behavioural Round Formats]]. |
| 15 | "Which level is this role being considered at, and how is the level decided?" | Avoids a surprise at the offer stage. |

## Fintech extras

- "How do engineering and compliance work together — at design time, or at release time?" Design time is the good answer.
- "What happens on your side when a partner bank has an outage?" You know what a thoughtful answer sounds like; see [[Partner Bank Downtime]].

## Five to avoid

| Avoid | Why | Instead |
|---|---|---|
| Anything answered on the website or in the job description | Shows no preparation | Ask about something you read: "I saw that you…; how did that change…?" |
| Pay, leave and perks in a technical round | Wrong person, wrong moment | Ask the recruiter, after there is interest on both sides |
| "How did I do?" | Puts the interviewer in an awkward position | "Is there anything in my background you would like me to go deeper on?" |
| A negative framing: "I heard the hours are long here" | Sounds like an accusation | "What does a typical week look like when a release is close?" |
| A question designed to show off | It is obvious | A question you want the answer to |

> [!warning] At the end of the interview
> Never say "no, you have covered everything". If time has run out, ask the one question for the person — number 6, 9 or 12 — because it is the one they will remember.

## Answers that should make you think twice

- Incidents are fixed and never discussed.
- Nobody can say how work is prioritised.
- "Everyone owns everything."
- On-call with no numbers.
- A manager who cannot say what success looks like in six months.

## Related

- The question note that uses this bank: [[Do You Have Questions for Us]]
- Company-specific questions: [[Why This Company]]
- What you are looking for in the answers: [[Your Ideal Team]]
- Which interviewer is which: [[Behavioural Round Formats]]

## Open questions

- [ ] One company-specific question for each company I am interviewing with — written the night before.
- [ ] Which answers would make me turn down an offer?
