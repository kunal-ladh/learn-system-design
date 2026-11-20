---
title: Ambiguity & Prioritisation
type: theme
tags: [theme, ambiguity-prioritisation]
aliases: [Handling ambiguity, Prioritisation, Scoping]
summary: "Turning an unclear ask into a first slice and deciding, out loud, what waits — shown by a service that began with login alone and a greenfield bet whose success measure was never pinned down."
related: ["[[Communication & Stakeholders]]", "[[Conflict & Disagreement]]", "[[Technical Trade-offs]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Ambiguity & Prioritisation

> [!abstract] In one sentence
> Handling ambiguity is turning an unclear ask into a first slice you can ship; prioritising is deciding what waits and saying so out loud.

**Map:** [[Themes MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> On your largest project, what was the first thing you shipped, and why that and not something else? Your answer is your prioritisation method.

## What it means at SDE-2

| Level | What this theme looks like |
|---|---|
| SDE-1 | Needs a defined task; asks for clarification and waits for it. |
| SDE-2 | Takes a loosely defined problem, writes down what they think is being asked, picks a first slice, and re-plans as facts arrive; says what is being deferred. |
| Senior | Defines the problem for others; chooses between projects, not only within one. |

## What interviewers listen for
- What you did when the requirement was unclear: asked whom, assumed what, wrote down what.
- The first slice and the reason for it.
- What you explicitly did not do, and who knew.
- A re-plan: new information that changed the order.
- A rule for competing urgencies: impact, reversibility, who is blocked.

```mermaid
flowchart LR
    t0["Ambiguity and<br/>prioritisation"] --> s1["Write down what you<br/>think is being asked"]
    t0 --> s2["Find the narrowest<br/>useful slice"]
    t0 --> s3["Say what waits,<br/>and why"]
    t0 --> s4["Ask what success<br/>would look like"]
    s2 --> e1["Agent onboarding began<br/>with login and OTP"]
    s3 --> e2["Half a migration not done:<br/>callbacks stayed on Lambda"]
    s4 --> e3["Lending service: the number<br/>was never agreed"]
    s1 --> e4["Partner statuses stored raw<br/>and mapped explicitly"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Ambiguity & Prioritisation — What interviewers listen for.excalidraw]]
> [[Ambiguity & Prioritisation — What interviewers listen for.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Your evidence

> [!info] Coverage: partial
> Two real stories and one template. The onboarding story shows slicing; the lending story shows the cost of an unasked question. The human side — who you negotiated priorities with — is still to be filled in.

- [[Building Bharat Agent Onboarding from Scratch]] — an empty repository and a long feature list: the first feature shipped was login and OTP.
- [[Greenfield Lending Offers Service]] — partner data of uncertain shape handled explicitly — and a bet whose success measure was never pinned down.
- [[Pushing Back on Scope or Deadline]] — *template to fill:* a scope and a date that could not both be met, re-cut into options.

Also touches this theme (not tagged with it):
- [[Security Remediation Waves]] — security rounds that ran while feature work continued.
- [[Lambda to Kubernetes Consolidation]] — deciding which half of a migration not to do.

## Questions that probe it
- **Generic:** [[A Time You Missed a Deadline]] · [[A Time You Pushed Back]] · [[A Time You Said No]] · [[Delivering Under Pressure]] · [[Handling Ambiguous Requirements]] · [[How You Estimate Work]] · [[Prioritising When Everything Is Urgent]]
- **Hiring Manager:** [[Deciding What Not to Build]]

## Phrases that signal maturity
- "I wrote down what I thought was being asked and confirmed it before building."
- "The first slice was the smallest one that unblocked another team."
- "I said explicitly what would not be in the first release."
- "When that changed, I re-planned and told people the same day."
- "Before starting, I would now ask: what number makes this a success?"

## Anti-patterns
> [!warning] What loses points
> - Waiting for perfect requirements.
> - Building everything because nobody said what mattered most.
> - "Everything was urgent, so I worked harder."
> - Silent deprioritisation: dropping something without telling its owner.
> - A plan that never changed — real plans do.

## Gaps to close
- [ ] Who set priorities on agent onboarding, and how did I negotiate them?
- [ ] One real case of two urgent things at once: what I chose, what waited, who I told.
- [ ] Fill [[Pushing Back on Scope or Deadline]] from a real episode.

## Related
### Neighbouring themes
- [[Communication & Stakeholders]] · [[Conflict & Disagreement]] · [[Technical Trade-offs]]
### Frameworks
- [[STAR Method for SDE-2]] · [[Answer Timing & Structure]] · [[Story Selection Matrix]]
