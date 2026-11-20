---
title: Mentoring & Growth
type: theme
tags: [theme, mentoring-growth]
aliases: [Mentoring, Coaching, Growth mindset, Feedback]
summary: "Making other engineers better and showing you are still getting better yourself — the growth half is well evidenced (new stack in four months, two languages, feedback adopted); the mentoring half is one unfilled template."
related: ["[[Leadership Without Authority]]", "[[Failure & Learning]]", "[[Communication & Stakeholders]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Mentoring & Growth

> [!abstract] In one sentence
> This theme has two halves: making other engineers better, and showing that you are still getting better yourself.

**Map:** [[Themes MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which is easier for you to evidence — a time you taught someone, or a time feedback changed how you work? Start with the one you can prove.

## What it means at SDE-2

| Level | What this theme looks like |
|---|---|
| SDE-1 | Learns quickly; takes feedback; asks good questions. |
| SDE-2 | Helps newer engineers become productive, reviews code so that people learn from it, seeks feedback and visibly acts on it. |
| Senior | Grows other engineers deliberately; raises the team's bar. |

## What interviewers listen for
- A specific person (role, not name) and a specific gap.
- Asking before telling; teaching rather than fixing.
- What they could do afterwards without you.
- Feedback you received, and the observable change you made.
- How you learn: through work, small experiments, deliberate study.
- Honesty if you have not mentored yet — and what you are doing about it.

```mermaid
flowchart LR
    t0["Mentoring and<br/>growth"] --> s1["Teach by asking"]
    t0 --> s2["Review so that<br/>people learn"]
    t0 --> s3["Take feedback<br/>and change"]
    t0 --> s4["Keep learning<br/>in the open"]
    s1 --> e1["To fill: a real person<br/>and a real gap"]
    s2 --> e2["Your review order:<br/>failure modes first"]
    s3 --> e3["Review feedback adopted:<br/>singleton client, delete unused code"]
    s4 --> e4["New stack in four months;<br/>upgrades and proofs of concept"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Mentoring & Growth — What interviewers listen for.excalidraw]]
> [[Mentoring & Growth — What interviewers listen for.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Your evidence

> [!warning] Coverage: thin on mentoring, good on growth
> The only story is a template. Your record shows learning — a risk engine as a new joiner, Node and Java, review feedback acted on — but no mentoring episode. If you have none, say so in interviews and answer from the growth half.

- [[Mentoring and Code Review]] — *template to fill:* prompts for the real time you helped someone grow — or received feedback that changed your defaults.

Also touches this theme (not tagged with it):
- [[Configurable Risk Engine with Maker-Checker]] — growth: major parts of a production service built in your first four months.
- [[Greenfield Lending Offers Service]] — feedback taken: review comments that became your defaults.
- [[Spring Boot 3 Migration with Zero Downtime]] — a sequence reused on later migrations — mentoring at scale if it was written down and someone else used it.
- [[AWS SDK v2 to v3 Migration]] — learning by upgrading a live service.

## Questions that probe it
- **Generic:** [[A Time You Learned Something Quickly]] · [[A Time You Mentored Someone]] · [[Giving Difficult Feedback]] · [[How You Ensure Code Quality]] · [[How You Keep Up With Technology]] · [[Receiving Critical Feedback]] · [[What Your Manager Would Say About You]] · [[Where You See Yourself in Three Years]] · [[Why Are You Leaving Niyo]] · [[Your Biggest Weakness]]
- **Hiring Manager:** [[Underperformance in a Peer]] · [[Your Ideal Team]]

## Phrases that signal maturity
- "I asked what they thought the problem was before I said what I thought."
- "By the end they did the next one without me."
- "The feedback was that I…, and what I changed was…"
- "I have not formally mentored anyone yet; the closest example is…"
- "I learn it by using it on something small first."

## Anti-patterns
> [!warning] What loses points
> - "I mentored juniors" with no person, gap or outcome.
> - Mentoring described as doing their work for them.
> - Defensiveness about feedback, or an example where the feedback was wrong.
> - An invented mentee.
> - Learning described as a reading list.

## Gaps to close
- [ ] Fill [[Mentoring and Code Review]] from one real episode — or decide that my honest answer is the feedback half.
- [ ] Feedback from my last review, in my manager's words.
- [ ] One thing I could start mentoring on in the next two months.

## Related
### Neighbouring themes
- [[Leadership Without Authority]] · [[Failure & Learning]] · [[Communication & Stakeholders]]
### Frameworks
- [[STAR Method for SDE-2]] · [[Rehearsal Protocol]] · [[Story Selection Matrix]]
