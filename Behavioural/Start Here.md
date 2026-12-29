---
title: Start Here
aliases: [Beginner Guide, Reading Guide, How to read this vault]
type: guide
category: Guides
tags: [guide]
summary: "How to use this vault for SDE-2 behavioural, hiring-manager and fintech rounds: what the story, question, theme and framework notes are, why every story starts unverified, the verify-then-rehearse routine the properties track, a two-week start, and what the vault cannot give you."
created: 2026-11-20
updated: 2026-12-07
---

# Start here — a reading guide for the Behavioural vault

> [!abstract] The short version
> 22 stories written from your own commit history and resume, 4 templates for the stories about people, 58 questions with draft answers, 12 themes and 9 method notes. The stories are the content; the method is in the [[Frameworks MOC]]; today's work is on the [[Behavioural Dashboard]]. Nothing here is ready to say aloud until you have checked it against what really happened.

**Map:** [[Behavioural Dashboard]] · [[Stories MOC]] · [[Questions MOC]] · [[Themes MOC]] · [[Workspace Guide]]

> [!warning] Three things to know before you read a story
> 1. **The facts are yours; the narrative is a draft.** What was built, when, and under which ticket comes from your documents. Why you did it, what you rejected, and who you worked with was reconstructed — some of it will be wrong. Each story says so under *Action* and lists what to check under *Evidence to confirm*.
> 2. **Numbers are missing on purpose.** Wherever a result needs a number that your documents do not contain, the note says `<add metric>`. Nothing was invented to fill the gap.
> 3. **This vault is private.** It is built from your employer's internal work. Keep it out of public repositories, and do not carry customer data, credentials, internal hostnames or partner commercial terms into an interview — see [[Red Flags to Avoid]].

## What is in the vault

| Folder | What | How many |
|---|---|---|
| `01 Stories` | STAR stories (`type: story`) by project, plus four fill-in templates | 22 + 4 |
| `02 Questions` | questions with what is assessed, best stories, outline, draft answer, traps, follow-ups (`type: question`) | 58 |
| `03 Themes` | what each theme means at SDE-2, what is listened for, your evidence and its gaps | 12 |
| `04 Frameworks` | the method: STAR, timing, selection matrix, rehearsal, probes, red flags, resume script, round formats, questions to ask | 9 |
| `05 Reviews` | your weekly review notes (from the template) | grows weekly |
| `06 Project Deep Dives` | technical drill-downs of your current projects for hiring-manager rounds: the picture, the zoom, concurrency and technology choices (`type: deep-dive`); start at [[Project Deep Dives MOC]] | 13 + a method note |
| `Excalidraw` | editable canvases: the vault map, stories by theme, and a twin of every flowchart | 78 |

## How to work a story (three sittings)

**Sitting one — verify (30 minutes, with your repositories or notes open).**

1. Read the story once, all the way through.
2. Go down **Evidence to confirm**. Tick what is true; correct what is not; replace each `<add metric>` you can find a number for; fill the `<…>` prompts in the text.
3. Rewrite the *Reflection* in your own words. If the note's reflection is not how you feel about it, yours is better.
4. Set `verified: true`.

**Sitting two — speak (20 minutes, note closed).**

5. Say the 30-second version, then the 90-second version, aloud against a timer. Record the second one.
6. Score it on the seven points in [[Rehearsal Protocol]]. Fix the weakest point and say it again.
7. Fill a row of the **Rehearsal log**; set `status: rehearsed`, `confidence`, `last_reviewed`, and `next_review`.

**Sitting three — get probed (with a person).**

8. Give your partner [[Follow-up Probes and How to Handle Them]] and the story's **Follow-up probes**. Two clean runs make it `polished`.

## How to work a question (15 minutes)

Answer the predict question; pick a story from **Best stories**; rewrite the **Answer outline** in your own words (`status: outlined`); then answer aloud in under 90 seconds without reading the sample. The sample answer is a draft to disagree with, not a script to memorise.

## The learning loop the properties track

| Stage | Stories (`status`) | Questions (`status`) |
|---|---|---|
| Exists | `draft`, `verified: false` | `not-started` |
| Checked | `draft`, `verified: true` | `outlined` — story chosen, outline yours |
| Spoken | `rehearsed`, `confidence: 3` | `rehearsed`, `confidence: 3` |
| Holds under probing | `polished`, `confidence: 4–5` | — |
| Slipped | `needs-revision` | `needs-revision` |

## A two-week start

**Week 1 — make it true.** Verify the eight stories in [[Story Selection Matrix]]. Fill one of the four templates — start with [[Disagreeing with a Product Decision]] or [[A Mistake I Owned]]. Read the first four notes in the [[Frameworks MOC]]. Record the 30- and 90-second versions of four stories.

**Week 2 — make it fluent.** Rehearse the other four. Outline the high-priority questions, then the twelve fintech ones. Rehearse the [[Resume Walkthrough Script]]. Do two mocks with someone who interrupts.

After that, twenty-five minutes a day from the Revision Queue is enough to keep it alive beside the DSA, LLD and Java plans.

## What this vault cannot give you

- **The people.** Who you disagreed with, who you mentored, what your manager said. The templates ask; only you can answer.
- **The numbers.** Volumes, rates, durations. Ask product or analytics colleagues while you still can.
- **How it felt.** Interviewers hear the difference between a lived story and a recited one. Use the notes to remember, then tell it your way.

## Related
- [[Workspace Guide]] — how the dashboard, Bases and templates work
- [[Plugins to Install]] — Excalidraw and Dataview, five minutes
- [[Frameworks MOC]] — the method, in reading order
