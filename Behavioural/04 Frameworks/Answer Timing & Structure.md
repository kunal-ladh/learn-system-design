---
title: Answer Timing & Structure
type: framework
tags: [framework, timing, answer-structure]
aliases: [Answer length, 30-90-180 rule, Timing, Headline first]
summary: "Every story exists in three lengths — 30 seconds, 90 seconds and 3 minutes; choose by the question, put the headline in the first sentence, check in instead of running on, and stop when the result and reflection are out."
related: ["[[STAR Method for SDE-2]]", "[[Follow-up Probes and How to Handle Them]]", "[[Resume Walkthrough Script]]", "[[Rehearsal Protocol]]", "[[Red Flags to Avoid]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Answer Timing & Structure

> [!abstract] In one sentence
> Keep every story in three lengths — 30 seconds, 90 seconds and 3 minutes — lead with the headline, check in rather than run on, and stop when the result is out.

**Map:** [[Frameworks MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> How many words is a 90-second answer at a normal speaking pace? Guess before you read the table — most written "short" answers are twice that.

## Three lengths

At a conversational pace of roughly 150 words a minute:

| Length | Words | Use it when | What is in it |
|---|---|---|---|
| **30 seconds** | 70–80 | A recruiter screen; "briefly"; a list question ("which projects…"); the second story in an answer | Headline, the one decision that mattered, the result |
| **90 seconds** | 200–230 | The default for "tell me about a time…" | Full STAR at 10/10/60/20 with one line of reflection |
| **3 minutes** | 400–450 | "Walk me through…", a hiring-manager deep dive, your proudest project | STAR with three or four decisions, each with its alternative, and signposts between them |

Every story note in this vault has a 30-second and a 2-minute script. The 90-second version is the 2-minute one with the second-best decision removed.

```mermaid
flowchart TD
    q{"What did they ask?"}
    q -->|"briefly, or a screen call"| a["30 seconds:<br/>headline, one decision, result"]
    q -->|"tell me about a time"| b["90 seconds:<br/>full STAR, then check in"]
    q -->|"walk me through,<br/>deep dive"| c["3 minutes:<br/>signposted, decisions with alternatives"]
    q -->|"how do you, why,<br/>what would you"| d["Not a story:<br/>use the structures below"]
    b --> e["Offer two directions<br/>to go deeper"]
    c --> e
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Answer Timing & Structure — Three lengths.excalidraw]]
> [[Answer Timing & Structure — Three lengths.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Headline first

Answer the question in your first sentence; then tell the story that proves it.

- Asked about a failure: "The mistake I learnt most from was shipping a bulk endpoint with no upper limit."
- Asked about a migration: "The largest was taking our ledger service from Java 8 to 17 with no maintenance window."
- Asked about a trade-off: "I chose Server-Sent Events over WebSockets, and what I gave up was a two-way channel."

If you are interrupted after one sentence, the interviewer already has the answer. Without a headline they have nothing.

## Check in, do not run on

After a 90-second answer, hand the choice back:

- "That is the short version. I can go into how I narrowed down the cause, or into the fix — which is more useful?"
- "I can go deeper on the design or on the roll-out."
- "Shall I say more about what I would do differently?"

A check-in is not a sign of uncertainty. It shows that you know the story has more depth and that you respect the interviewer's time.

## When to stop

Stop after the result and the reflection. Then be silent.

- Do not add a second example unprompted.
- Do not summarise what you have just said.
- Do not fill a pause — the interviewer is writing.
- If you notice you have passed two minutes on a 90-second question, finish the sentence, give the result, and stop.

## Structures for questions that are not stories

| Question type | Example | Structure |
|---|---|---|
| Process | "How do you ensure code quality?" | Principle in one sentence → three or four steps → one real example → the place where you fall short |
| Motivation | "Why this company?" "Why fintech?" | Reason → your evidence for it → what you want next |
| Hypothetical | "What would you do if a peer was underperforming?" | Clarify the situation → your order of operations → when you would escalate → what you would not do |
| Opinion | "What do you think of microservices?" | Position → two reasons → the case where you would say the opposite |
| Self-assessment | "Your biggest weakness?" | Name it → evidence and cost → the habit you have now → where you still slip |

## Signposts

Signposts let a listener follow a long answer:

- "Three things." (Then give three.)
- "There were two real options."
- "The short version is…"
- "The hardest part was…"
- "What I would do differently is…"

## Cutting an answer down

When a version is too long, cut in this order:

1. The Situation — it is almost always twice the length it needs to be.
2. Names of technologies that are not part of a decision.
3. The third-best decision.
4. Adjectives.

Never cut the result, the number or the reflection.

> [!warning] Timing faults
> - Starting with background: "So, at Niyo we have this service which…"
> - One long answer in which the interviewer cannot find a gap to ask anything.
> - A 30-second answer to "walk me through your proudest project".
> - Rushing: speaking faster is not the same as saying less.

## Related

- The shape inside each answer: [[STAR Method for SDE-2]]
- What happens after you stop: [[Follow-up Probes and How to Handle Them]]
- The two-minute introduction: [[Resume Walkthrough Script]]
- Timing drills: [[Rehearsal Protocol]]
- Over-long answers and other signals: [[Red Flags to Avoid]]

## Open questions

- [ ] Time my 90-second version of three stories. Which runs over, and what do I cut?
- [ ] Write my own check-in line for each of my top eight stories.
