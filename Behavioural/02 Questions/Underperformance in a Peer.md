---
title: Underperformance in a Peer
type: question
category: Hiring Manager
themes: ["Mentoring & Growth", "Conflict & Disagreement"]
stories: ["[[Mentoring and Code Review]]"]
tags: [question, hiring-manager, mentoring-growth, conflict-disagreement]
summary: "Check your own read, talk privately and start with a question, offer something concrete, give it time, and escalate only with specifics and only after telling them — a scaffold, because your record holds no such episode."
related: ["[[Giving Difficult Feedback]]", "[[A Conflict With a Teammate]]", "[[A Time You Mentored Someone]]", "[[Mentoring & Growth]]"]
priority: low
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Underperformance in a Peer

> [!abstract] What they are really asking
> "A colleague is not pulling their weight. Do you ignore it, complain about it, quietly cover for it, or deal with it like an adult?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: jumping to "I would tell my manager". They want to see that you try the direct, kind conversation first.)

## What they are really assessing
Maturity with peers: fairness (is your read right?), courage (will you raise it?), care (do you look for the cause?), and proportion (when does it become the lead's problem?). If you have a real episode, tell it; if not, say so and answer as a principle — inventing a colleague is easy to detect.

## Best stories
- [[Mentoring and Code Review]] — the template to fill if you have a real episode — and the seed about feedback you received.

> [!note] This note is a scaffold
> Your documents contain no episode of this kind. If you have one, write it into [[Mentoring and Code Review]] and tell it here. If you do not, say "I have not had to deal with this directly; here is how I would" — that is a perfectly good answer at SDE-2.

```mermaid
flowchart TD
    n["I notice a pattern"] --> c{"Is my read fair?<br/>Pattern or one bad week?"}
    c -->|"not sure"| w["Watch a little longer;<br/>check my own bar"]
    c -->|"yes"| t["Talk privately:<br/>start with a question"]
    t --> o["Offer something concrete:<br/>pair, earlier review, context"]
    o --> g["Give it time;<br/>notice improvement aloud"]
    g --> r{"Better?"}
    r -->|"yes"| done["Step back"]
    r -->|"no, and it affects delivery"| e["Tell them first,<br/>then raise it with specifics"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Underperformance in a Peer — Best stories.excalidraw]]
> [[Underperformance in a Peer — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. Whether I have a real episode (5 s).
2. Check my own read (10 s).
3. The private conversation, starting with a question (20 s).
4. Something concrete to help (15 s).
5. When and how I would escalate (15 s).
6. What I would not do (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

`<If you have a real episode, tell it here in this order and delete the next sentence.>` I have not managed anyone, and I have not had a serious case of this with a peer, so I will tell you how I would handle it.

First I would check my own read. Is it a pattern or one bad week? Is the bar I am applying the team's, or only mine?

Then I would talk to them privately, starting with a question rather than a verdict: "the last three changes to this service came back from review with the same kind of issue — what is getting in the way?" Often the cause is fixable: unclear requirements, an unfamiliar codebase, something outside work.

Third, I would offer something concrete — pair on the next change, review earlier and smaller, show how I test that kind of thing. Then give it time, and say so when I see it improve.

Only if it does not change, and it is affecting delivery or other people, would I raise it with our lead — and I would tell my colleague first that I was going to. I would bring specifics and what I had tried, not a judgement of character.

What I would not do is quietly redo their work, complain to others, or let it slide until a review cycle surprises them.

I know the receiving side of this. Review feedback I was given on one service changed my defaults, and it landed because it was specific and came with a reason. That is the standard I would hold myself to.

## Traps
> [!warning] What a weak answer sounds like
> "I would report it to the manager." Or "I would just do their part myself." Or an invented colleague whose flaws are suspiciously convenient. Also weak: diagnosing laziness — you rarely know the cause.

## Follow-ups
1. "What if they get defensive?" — stay with specifics and the effect on the work; come back another day.
2. "What if they are senior to you?" — the same conversation, with more questions and fewer conclusions.
3. "What if the cause is personal?" — it is theirs to share; you offer flexibility and tell them who can help.
4. "How long do you give it?" — long enough for one or two pieces of work; you set a point at which you will look again.
5. "Have you ever been the underperformer?" — an honest example of a bad stretch and what got you out of it.

## Related
### Themes
- [[Mentoring & Growth]] · [[Conflict & Disagreement]]
### Other questions
- [[Giving Difficult Feedback]]
- [[A Conflict With a Teammate]]
- [[A Time You Mentored Someone]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Do I have a real episode? If so, write it in the mentoring story first.
- [ ] A stretch when I was the one underperforming — what happened, and who helped?
- [ ] The exact first sentence I would use in that private conversation.
