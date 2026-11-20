---
title: Follow-up Probes and How to Handle Them
type: framework
tags: [framework, follow-ups, probing]
aliases: [Follow-up questions, Probing questions, Drill-down, Depth ladder, I do not know protocol]
summary: "Behavioural rounds are decided in the follow-ups: each probe has a type — why, how exactly, what did you personally do, what if, what broke, how do you know, what was the number — and each type has a move; plus the protocol for the detail you do not remember."
related: ["[[STAR Method for SDE-2]]", "[[Answer Timing & Structure]]", "[[Red Flags to Avoid]]", "[[Rehearsal Protocol]]", "[[Behavioural Round Formats]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Follow-up Probes and How to Handle Them

> [!abstract] In one sentence
> The prepared answer gets you to the follow-ups, and the follow-ups decide the round: classify the probe, make the matching move, and never invent the detail you do not remember.

**Map:** [[Frameworks MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> The interviewer asks "which consumer setting did you change?" and you do not remember. What are the first five words you say?

## Why probes exist

A prepared story can be learnt. A follow-up cannot. Interviewers probe to find out three things: whether you were really the one who did it, whether you understood why it worked, and whether your judgement extends past the edge of the story.

## The taxonomy

| Probe | What it checks | Your move |
|---|---|---|
| **"Why did you do it that way?"** | Reasoning | The constraint, the alternative you considered, the factor that decided it. |
| **"How exactly?"** | Whether you were hands-on | Go one level more concrete: the mechanism, the class, the setting. If you do not remember, use the protocol below. |
| **"What did you personally do?"** | "I" versus "we" | Split it out loud: "I did X and Y; a colleague did Z; the bank's team owned W." |
| **"What if…?"** — ten times the load, the dependency down, they had said no | Judgement beyond the story | Think aloud: state the assumption, give the rule you would apply, name what you would measure first. |
| **"What went wrong?"** | Honesty | Have one real thing per story. "Nothing" is never the answer. |
| **"How do you know?"** — that it was zero downtime, that nothing was lost | Evidence | The graph, the log, the absence of alerts — or say that it is a claim you have not verified. |
| **"What was the number?"** | Impact | A number, a range or an order of magnitude with its source. Never invent one. |
| **"What would you do differently?"** | Reflection | One specific change and the general rule behind it. |
| **"Who disagreed?"** | Collaboration | Their position, stated fairly, and how it settled. |
| **"Tell me about another time."** | Breadth | A second, shorter story — see [[Story Selection Matrix]]. |
| **Silence, or "go on"** | Composure | Add one sentence if you have a real one. Otherwise wait. |

```mermaid
flowchart TD
    p["A follow-up arrives"] --> c{"What is it<br/>really checking?"}
    c -->|"reasoning"| m1["Constraint, alternative,<br/>deciding factor"]
    c -->|"depth"| m2["One level more concrete —<br/>or the protocol"]
    c -->|"your part"| m3["Split I from we,<br/>out loud"]
    c -->|"judgement"| m4["Assumption, rule,<br/>what to measure"]
    c -->|"honesty"| m5["The real thing<br/>that went wrong"]
    c -->|"evidence"| m6["How you know —<br/>or that you do not"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Follow-up Probes and How to Handle Them — The taxonomy.excalidraw]]
> [[Follow-up Probes and How to Handle Them — The taxonomy.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## The "I do not remember" protocol

You will be asked for a detail you cannot recall. The sequence:

1. **Say so plainly.** "I do not remember the exact property."
2. **Say what you do know.** "The fix was in the consumer configuration and the base image, and it involved upgrading the client library."
3. **Say how you would find out.** "It is in the commit for that ticket; I could tell you in two minutes with the repository open."
4. **Offer the principle.** "The settings that usually matter for rebalancing are the session timeout, the heartbeat interval and the maximum time between polls."

What you must not do is guess a number, a version or a configuration value. A wrong specific is worse than an honest gap, because it makes the interviewer doubt every other specific you have given.

> [!tip] Where your probes will land
> Every story note has an **Evidence to confirm** checklist. Those items are exactly the details a probe will reach. Confirm them before you use the story — or decide in advance to say "I do not remember" for that one.

## The depth ladder

A good interviewer goes down three or four levels on one story. Prepare your top eight stories to level three.

| Level | The question, on [[Kafka Consumer Rebalancing Incident]] | What it needs |
|---|---|---|
| 1 | "What happened?" | The story. |
| 2 | "What causes a consumer group to rebalance?" | The concept: members joining or leaving, missed heartbeats, exceeding the poll interval, partition changes. |
| 3 | "Which of those was it for you, and how did you establish that?" | Your evidence — or the honest statement that the record says only "consumer configuration and base image". |
| 4 | "How would you design the worker so that a rebalance does not delay processing?" | Design judgement: shorter handlers, cooperative rebalancing, static membership, lag alerting. |

Level two is knowledge; level three is your experience; level four is your judgement. Most candidates prepare level one.

## Pressure probes

Some follow-ups are deliberately sceptical:

- **"That does not sound very hard."** Do not defend. Add the constraint that made it hard: "The upgrade itself was mechanical; what made it risky was doing it on a live service that handles ledger entries."
- **"Why did that take two months?"** Give the breakdown, and concede what was slow.
- **"So you did not actually design it?"** Say exactly what you decided and what you inherited.
- **"Was that not just your job?"** Agree if it was, and move to what was beyond it.

The move is the same each time: concede what is true, add the fact they do not have, and stop.

## Probes on your weak points

Decide your answers to these before the interview, not during it:

| They ask | Because | Go to |
|---|---|---|
| "Who else was on the team?" | "Sole developer" and "from scratch" invite it | [[A System You Own End to End]] |
| "What was the customer impact?" | Most of your results have no number yet | [[Customer & Business Impact]] |
| "Did it reach production?" | Bypasses, workarounds and logged secrets appear in your record | [[A Mistake I Owned]] |
| "Who approved that?" | The hard-coded value in a bank request | [[Delivering Under Pressure]] |
| "Have you been on call?" | Your record shows incidents, not a rota | [[Handling On-Call and Incidents]] |
| "Have you mentored anyone?" | The mentoring story is a template | [[Mentoring & Growth]] |

> [!warning] What loses the round
> - Bluffing a detail.
> - Becoming defensive when the same point is probed twice.
> - Answering a different, easier question.
> - "We" when asked what you did.
> - A second story when the interviewer wanted depth on the first.

## Related

- The answer the probes follow: [[STAR Method for SDE-2]]
- Checking in to invite the probe you want: [[Answer Timing & Structure]]
- Signals probes are looking for: [[Red Flags to Avoid]]
- Practising with someone who probes: [[Rehearsal Protocol]]
- Which rounds probe hardest: [[Behavioural Round Formats]]

## Open questions

- [ ] For each of my top eight stories: the level-three question, and my answer.
- [ ] My own first sentence when I do not remember — say it aloud until it is comfortable.
