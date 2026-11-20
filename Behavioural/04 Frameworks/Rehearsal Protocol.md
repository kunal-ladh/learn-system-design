---
title: Rehearsal Protocol
type: framework
tags: [framework, rehearsal, practice]
aliases: [Practice protocol, Rehearsal plan, Mock interview routine, Spaced rehearsal]
summary: "Stories are a spoken skill: verify the facts, say each one aloud, time it, record it, score it on seven points, and bring it back on a widening schedule — tracked in each note's status, confidence and next_review so the dashboard shows what is due."
related: ["[[STAR Method for SDE-2]]", "[[Answer Timing & Structure]]", "[[Story Selection Matrix]]", "[[Follow-up Probes and How to Handle Them]]", "[[Red Flags to Avoid]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Rehearsal Protocol

> [!abstract] In one sentence
> Reading a story is not rehearsing it: confirm the facts, say it aloud against a timer, record and score it, and bring it back on a widening schedule — and let the note's properties tell the dashboard what is due.

**Map:** [[Frameworks MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> How many times do you need to say a story aloud before it stops sounding like a script? Your own notes give a number. Guess it.

## Why aloud

Your preparation notes already say it: speak each story out loud — the first two times will feel clunky, and by the third it flows. Written fluency does not transfer. The parts you stumble on when speaking are the parts you do not yet understand or do not yet believe.

## The loop

```mermaid
flowchart LR
    d["Draft:<br/>the note exists"] --> v["Verify:<br/>evidence confirmed"]
    v --> s["Speak:<br/>aloud, timed"]
    s --> r["Record and score:<br/>seven points"]
    r --> m["Mock:<br/>a person who probes"]
    m --> p["Polished"]
    r -->|"score below 4"| s
    m -->|"a probe I could not answer"| v
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Rehearsal Protocol — The loop.excalidraw]]
> [[Rehearsal Protocol — The loop.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



| Step | What you do | Property to set |
|---|---|---|
| Verify | Work through the story's **Evidence to confirm** list; replace every `<add metric>` you can; strike what was not true | `verified: true` |
| Speak | Say the 90-second version aloud with a timer; no reading after the first attempt | `status: rehearsed` when you can do it without the note |
| Record and score | Record on your phone; score with the rubric below | `confidence: 1–5` |
| Mock | Tell it to a person who interrupts and probes | `status: polished` after two clean mocks |
| Slip | A probe exposed a gap, or the facts changed | `status: needs-revision` |

## Status vocabulary

| Note type | Status | It means |
|---|---|---|
| Story | `draft` | Written, not yet verified or spoken |
| | `rehearsed` | Facts confirmed; you can tell the 90-second version without the note |
| | `polished` | Two clean mocks, including follow-ups to the third level |
| | `needs-revision` | Something broke — a fact, a probe, the timing |
| Question | `not-started` | You have not chosen a story for it |
| | `outlined` | Story chosen; the outline is in your own words |
| | `rehearsed` | Answered aloud, on time, at least twice |
| | `needs-revision` | Your answer no longer convinces you |

## The scoring rubric

Score each from 0 to 1 after listening to the recording; the total out of 7 maps to `confidence`.

| # | Point | Full mark when |
|---|---|---|
| 1 | Headline | The first sentence answers the question |
| 2 | "I" | A listener could write down what *you* did |
| 3 | Decisions | At least two actions come with a reason or a rejected alternative |
| 4 | Result | There is a number, or an honest bounded estimate |
| 5 | Reflection | One specific thing you would change, and the rule behind it |
| 6 | Time | Within ten seconds of the target length |
| 7 | Delivery | Steady pace, few fillers, no reading voice |

| Total | `confidence` |
|---|---|
| 0–2 | 1 |
| 3 | 2 |
| 4–5 | 3 |
| 6 | 4 |
| 7, twice in a row | 5 |

## One session — 25 minutes

1. **5 min** — open the Revision Queue on the dashboard; pick two stories and three questions that are due.
2. **10 min** — each story: 90-second version, recorded, scored. Repeat once if below 4.
3. **7 min** — each question: answer aloud in under 90 seconds using a story you did *not* just rehearse.
4. **3 min** — fill the **Rehearsal log** table in each note; set `last_reviewed`, `next_review`, `status`, `confidence`.

## Spacing

After each rehearsal, set `next_review` by how it went:

| Result | Next review |
|---|---|
| Stumbled, or score below 4 | In 2 days |
| Score 4–5 | In 1 week |
| Score 6 | In 2 weeks |
| Score 7 | In 1 month, or the night before an interview |

## The weekly rotation

| Day | Focus | Notes |
|---|---|---|
| Monday | [[Ownership]] and [[Migrations & Modernisation]] | Your strongest themes — polish the headline stories |
| Tuesday | [[Failure & Learning]] and [[Reliability & Incidents]] | The primary failure, an incident, the hardest bug |
| Wednesday | [[Conflict & Disagreement]] and [[Communication & Stakeholders]] | The templates: fill, then rehearse |
| Thursday | Fintech questions | Correctness, idempotency, partner APIs, compliance |
| Friday | [[Resume Walkthrough Script]] and the "why" questions | 60-second and 2-minute versions |
| Saturday | A 45-minute mock, with a person or recorded | Mixed questions, real follow-ups |
| Sunday | Weekly review | Create a note from the Weekly Review template; adjust next week |

## The first two weeks

**Week 1 — make it true.**
- [ ] Verify the top eight stories from [[Story Selection Matrix]]; set `verified: true` on each one you finish.
- [ ] Fill one conflict template and choose the primary failure.
- [ ] Record the 30-second and 90-second versions of four stories.

**Week 2 — make it fluent.**
- [ ] Rehearse the other four of the top eight.
- [ ] Outline all twelve fintech questions and the six hiring-manager questions.
- [ ] Two mocks with someone who will probe — give them [[Follow-up Probes and How to Handle Them]].

## How the vault tracks it

- **Stories** and **Questions** tables on the dashboard group notes by `status`; sort by `confidence` to see the weakest.
- **Revision Queue** lists every story and question whose `next_review` is today or earlier.
- **Reviews** lists your weekly review notes.
- Changing a property in a table updates the note, so you can set status and dates without opening it.

## The night before an interview

Your notes say to refresh the specifics the night before. In this vault that means:

- [ ] Re-read **Evidence to confirm** for the five stories you plan to use.
- [ ] Say the resume walkthrough once, timed.
- [ ] Re-read [[Red Flags to Avoid]] — only the checklist at the end.
- [ ] Choose three questions from [[Questions to Ask the Interviewer]] and write one that is specific to this company.
- [ ] Stop. Sleep is worth more than a sixth rehearsal.

> [!warning] Rehearsal faults
> - Re-reading notes and calling it practice.
> - Memorising sentences instead of facts — it sounds recited and collapses at the first interruption.
> - Rehearsing only the stories you already tell well.
> - Never practising with someone who interrupts.
> - Marking a story `polished` before its facts are verified.

## Related

- The shape you are rehearsing: [[STAR Method for SDE-2]]
- The lengths you are timing: [[Answer Timing & Structure]]
- What to rehearse first: [[Story Selection Matrix]]
- What a mock partner should ask: [[Follow-up Probes and How to Handle Them]]
- The pre-interview checklist: [[Red Flags to Avoid]]

## Open questions

- [ ] Who can I do a weekly mock with?
- [ ] Which time of day will I actually keep free for the 25-minute session?
