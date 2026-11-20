---
title: Conflict & Disagreement
type: theme
tags: [theme, conflict-disagreement]
aliases: [Disagree and commit, Pushback, Handling conflict]
summary: "Disagreeing well — check your own view, raise it early and privately with options and costs, state the other side fairly, commit once decided; the theme most often asked and least covered in your record, with two templates to fill."
related: ["[[Communication & Stakeholders]]", "[[Ambiguity & Prioritisation]]", "[[Leadership Without Authority]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Conflict & Disagreement

> [!abstract] In one sentence
> Disagreeing well means checking your own view, raising it early and privately with options and costs, and committing fully once the decision is made — whoever it goes to.

**Map:** [[Themes MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Think of a disagreement you lost. Can you argue the other person's side well enough that they would nod? If not, you are not ready to tell it.

## What it means at SDE-2

| Level | What this theme looks like |
|---|---|
| SDE-1 | Raises concerns when asked; accepts decisions; may stay silent and resent them. |
| SDE-2 | Disagrees with a peer, a product manager or a lead using evidence and an alternative; can lose the argument and still deliver the decision well. |
| Senior | Resolves disagreements between other people and shapes how the team disagrees. |

## What interviewers listen for
- The other side stated fairly — in words they would accept.
- Evidence rather than instinct: data, a prototype, a look at production.
- Private before public; early rather than at the deadline.
- An alternative with its cost, not only an objection.
- What you did after the decision — especially when it went against you.
- The state of the relationship afterwards.

```mermaid
flowchart LR
    t0["Conflict and<br/>disagreement"] --> s1["Check your own<br/>view first"]
    t0 --> s2["Raise it early,<br/>privately, with options"]
    t0 --> s3["State their<br/>strongest argument"]
    t0 --> s4["Commit once<br/>it is decided"]
    t0 --> s5["Know what is worth<br/>escalating"]
    s2 --> e1["Seed: bulk endpoint capped<br/>at 100 per request"]
    s3 --> e2["Seed: CSV dropped<br/>for Excel only"]
    s4 --> e3["Seed: Kafka workers held back<br/>until validated"]
    s5 --> e4["Seed: a hard-coded value<br/>in a bank request"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Conflict & Disagreement — What interviewers listen for.excalidraw]]
> [[Conflict & Disagreement — What interviewers listen for.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Your evidence

> [!warning] Coverage: thin — templates only
> Your documents record what you built, not who you disagreed with. Both stories here are templates with seeds. Fill at least one from a real episode before your first interview; this theme is asked in almost every loop.

- [[Disagreeing with a Product Decision]] — *template to fill:* a decision you thought was wrong — changed, or committed to with a guard rail.
- [[Pushing Back on Scope or Deadline]] — *template to fill:* a scope or a date you would not accept as given, and the re-cut you offered.

Also touches this theme (not tagged with it):
- [[Bulk Transaction Sync with Rate Limiting]] — a limit imposed on callers after a rollback — a disagreement with a requirement, encoded.
- [[NSDL Error Handling and Kafka Retry Hardening]] — a workaround under pressure: who wanted it, who agreed, what you would insist on now.
- [[Mentoring and Code Review]] — review comments you disagreed with, or that someone disagreed with you about.

## Questions that probe it
- **Generic:** [[A Conflict With a Teammate]] · [[A Difficult Stakeholder]] · [[A Disagreement With Your Manager]] · [[A Time You Disagreed With a Product Decision]] · [[A Time You Pushed Back]] · [[A Time You Said No]]
- **Hiring Manager:** [[Underperformance in a Peer]]

## Phrases that signal maturity
- "Their concern was reasonable: …"
- "Before raising it I checked whether I was right."
- "I wrote down two options and what each would cost."
- "We went with their approach, and I made sure it worked."
- "I was wrong about that; what I had not known was…"
- "I raised it once, clearly, and then committed."

## Anti-patterns
> [!warning] What loses points
> - A villain. If the other person sounds unreasonable, the interviewer assumes you are the difficult one.
> - A disagreement you always win.
> - Disagreeing in public first, or through a manager first.
> - Agreeing in the room and saying "I told you so" later.
> - "I avoid conflict" offered as a strength.

## Gaps to close
- [ ] One real disagreement with a named role, a neutral statement of the decision, and the outcome.
- [ ] One I lost and committed to.
- [ ] For each seed in the two templates: was there actually a disagreement? Strike the ones that were not.

## Related
### Neighbouring themes
- [[Communication & Stakeholders]] · [[Ambiguity & Prioritisation]] · [[Leadership Without Authority]]
### Frameworks
- [[STAR Method for SDE-2]] · [[Red Flags to Avoid]] · [[Story Selection Matrix]]
