---
title: Communication & Stakeholders
type: theme
tags: [theme, communication-stakeholders]
aliases: [Communication, Stakeholder management, Collaboration, Cross-team work]
summary: "Getting the right information to the right person early, in their terms, and agreeing things in writing — the technical side of your collaborations is recorded (contracts, versioned APIs, app-version gates); the conversations are yours to add."
related: ["[[Conflict & Disagreement]]", "[[Ambiguity & Prioritisation]]", "[[Leadership Without Authority]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Communication & Stakeholders

> [!abstract] In one sentence
> Communication is getting the right information to the right person early and in their terms; stakeholder work is agreeing what will happen and keeping the agreement visible.

**Map:** [[Themes MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Think of the last time you delivered bad news about a date. How early was it, and what did you bring with it?

## What it means at SDE-2

| Level | What this theme looks like |
|---|---|
| SDE-1 | Reports status when asked; communicates within the team. |
| SDE-2 | Works directly with product, other teams and partners; agrees contracts in writing; raises risks early with options; adapts the message to the listener. |
| Senior | Aligns several teams; represents engineering to the business. |

## What interviewers listen for
- The listener's terms: what works, what does not, by when.
- Bad news early, with options.
- A written contract or agreement that removed argument.
- The other party's constraint, understood.
- The loop closed: you told them when it was done.
- Structure in the answer itself — this theme is also graded on how you speak.

```mermaid
flowchart LR
    t0["Communication and<br/>stakeholders"] --> s1["Their terms,<br/>not yours"]
    t0 --> s2["Bad news early,<br/>with options"]
    t0 --> s3["Agree it<br/>in writing"]
    t0 --> s4["Decouple the<br/>release clocks"]
    s1 --> e1["One error vocabulary<br/>for the app"]
    s2 --> e2["To fill: a real date<br/>you had to move"]
    s3 --> e3["Callback contract with<br/>the bank's team"]
    s4 --> e4["Old endpoints kept, v2 added;<br/>minimum app version raised"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Communication & Stakeholders — What interviewers listen for.excalidraw]]
> [[Communication & Stakeholders — What interviewers listen for.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Your evidence

> [!info] Coverage: partial — the conversations are missing
> Two real stories and two templates. Your documents show the artefacts of collaboration — contracts, versioned endpoints, error sheets — but not the people. Add who you worked with (roles) and one hard conversation.

- [[Five Microservices for the Utkarsh Neobank]] — one BFF contract and one error vocabulary for the app; a shared baseline across services.
- [[NSDL Payments Bank Services and S2S Callbacks]] — a contract with a bank's team: the callback, its allow-list, and app-version gates for mobile releases.
- [[Disagreeing with a Product Decision]] — *template to fill:* taking a disagreement to its owner with options and costs.
- [[Pushing Back on Scope or Deadline]] — *template to fill:* telling a stakeholder that scope and date cannot both be met — early.

Also touches this theme (not tagged with it):
- [[Building Bharat Agent Onboarding from Scratch]] — versioned APIs so the mobile team did not have to release with you.
- [[Template-Based SMS Notification System]] — templates that have to exist and be approved before code can send.
- [[Kafka Migration from Confluent to AWS MSK]] — a cut-over order across many services.

## Questions that probe it
- **Generic:** [[A Conflict With a Teammate]] · [[A Difficult Stakeholder]] · [[A Disagreement With Your Manager]] · [[Do You Have Questions for Us]] · [[Giving Difficult Feedback]] · [[Handling Ambiguous Requirements]] · [[How You Estimate Work]] · [[Influencing Without Authority]] · [[Simplifying Something Complex]] · [[What Your Manager Would Say About You]] · [[Why Are You Leaving Niyo]] · [[Why This Company]] · [[Working With Another Team]]
- **Fintech:** [[Working With a Banking Partner API]]
- **Hiring Manager:** [[Your First 90 Days]] · [[Your Ideal Team]]

## Phrases that signal maturity
- "I sent a short status in their terms: what works, what does not, when the next change lands."
- "I told them the day I knew, not the day it was due."
- "We wrote the contract down, so later disagreements were about the document."
- "Their constraint was…"
- "I kept the old endpoints so that they did not have to release on my date."
- "I closed the loop when it shipped."

## Anti-patterns
> [!warning] What loses points
> - Jargon to a non-technical listener.
> - Surprises: a missed date nobody heard about until the day.
> - "They kept changing the requirements."
> - Agreements that live only in a call.
> - Rambling answers — in this theme the delivery is the evidence.

## Gaps to close
- [ ] Roles of the people I worked with on each story: product, mobile, platform, the bank.
- [ ] One hard conversation: a date moved, a scope cut, a no.
- [ ] How I report status today — the real format and cadence.
- [ ] Fill one of the two templates.

## Related
### Neighbouring themes
- [[Conflict & Disagreement]] · [[Ambiguity & Prioritisation]] · [[Leadership Without Authority]]
### Frameworks
- [[Answer Timing & Structure]] · [[Questions to Ask the Interviewer]] · [[Story Selection Matrix]]
