---
title: Red Flags to Avoid
type: framework
tags: [framework, red-flags, anti-patterns]
aliases: [Red flags, Interview anti-patterns, What not to say, Golden phrases]
summary: "Interviewers rarely reject for a missing story; they reject for a signal — blame, vagueness, inflation, bitterness, bluffing — so each red flag here comes with what the interviewer hears and the sentence to use instead, including the ones your own documents invite."
related: ["[[STAR Method for SDE-2]]", "[[Follow-up Probes and How to Handle Them]]", "[[Answer Timing & Structure]]", "[[Why Are You Leaving Niyo]]", "[[A Mistake I Owned]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Red Flags to Avoid

> [!abstract] In one sentence
> A behavioural round is lost on signals rather than content — blame, vagueness, inflation, bitterness, bluffing — and every one of them has a specific, truthful replacement.

**Map:** [[Frameworks MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which red flag are you personally most at risk of? Pick one before reading — then check whether the note agrees.

## The general ones

| Red flag | What it sounds like | What the interviewer hears | Say instead |
|---|---|---|---|
| **Blame** | "The other team was slow." "QA missed it." | "You will blame us too." | The constraint, neutrally, and your part: "Their release cycle was monthly, so I kept the old endpoints alive." |
| **"We" everywhere** | "We migrated, we fixed, we decided." | "I cannot tell what you did." | "I" for decisions; "we" for delivery. |
| **Vagueness** | "It improved performance significantly." | "There is no number, or you do not know it." | A number, a range, or a before and after — see the ladder in [[STAR Method for SDE-2]]. |
| **No result** | "…and then it went live." | "You do not know whether it worked." | What changed for a user or the business, and how you know. |
| **Over-long** | Three minutes before the first action | "You cannot summarise." | Headline first; 90 seconds; check in — [[Answer Timing & Structure]]. |
| **Negativity about your employer** | "The management has no vision." | "You will say this about us." | What you are moving towards — [[Why Are You Leaving Niyo]]. |
| **The fake failure** | "I work too hard." "I took on too much." | "You are hiding the real ones." | A real mistake and the change it caused — [[A Mistake I Owned]]. |
| **Technology recital** | "We used Kafka, Redis, Kubernetes and Mongo." | "Tools, not decisions." | One decision and its reason. |
| **Bluffing** | A confident answer to a detail you do not remember | "What else was made up?" | "I do not remember that exactly; what I do know is…" — [[Follow-up Probes and How to Handle Them]]. |
| **Defensiveness** | Irritation when a point is probed twice | "Hard to give feedback to." | Concede what is true, add the missing fact, stop. |
| **No questions** | "No, I think that covers it." | "Not curious, or not serious." | Three prepared questions — [[Questions to Ask the Interviewer]]. |
| **Recital** | A memorised script delivered at speed | "Rehearsed, not lived." | Know the facts, not the sentences. |

## The ones your own material invites

These come from the language in your resume and preparation notes. Each is defensible if said precisely and damaging if said loosely.

| Phrase | The risk | The precise version |
|---|---|---|
| "Built from scratch" | True where you started from an empty repository. For the risk engine — your first four months — be sure whether others were building it with you. | "From an empty repository" where it was; "I built major parts of it" where it was shared. |
| "Sole developer" | Invites "so nobody reviewed your code?" and "what happens when you leave?" | "Effectively the only developer for most of it; reviews came from `<who>`." Then raise the hand-over gap yourself. |
| Commit counts | Output, not outcome. Your notes also contain three different totals (about 2,200, 4,100-plus and 4,900), counted over different sets of repositories. | Use one count, once, as scale ("544 commits over seventeen months"), then say what was built. Know what your resume's total counts. |
| "Zero downtime" | A claim that invites "how do you know?" | "A rolling deployment with no maintenance window; what I watched was `<evidence>`." |
| "Seven-plus services" and "fourteen repositories" | A list, and the interviewer hears "spread thin". | "Several production services; the one I would talk about is…" |
| "Led" | Implies people followed. | "I led the work" if you planned and executed it; "I led the team" only if there was a team. |
| "Nobody asked me to" | Unverifiable, and it sounds like a complaint if repeated. | Say it once, where it is true, and say who you told. |

## Fintech-specific red flags

| Red flag | Why it alarms a fintech interviewer | Say instead |
|---|---|---|
| Being casual about a workaround in a bank request | Data sent to a bank was not the customer's | Lead with the risk yourself and what you would require now. |
| "We never had a duplicate transaction." | Unprovable as stated | "There are two independent checks; I am not aware of one getting through `<confirm>`." |
| "Kafka gives us exactly-once." | Shows a misunderstanding | "At-least-once delivery with idempotent handlers." |
| Contempt for compliance | They work with compliance every day | "The control is the point; my job is to make it cheap." |
| Retrying a money call "three times" | Double debits | "Retries only with an idempotency key; a timeout is unknown, not failed." |
| Describing test shortcuts in production paths lightly | Bypasses and disabled checks | Say what the shortcut was, how far it travelled, and the rule you have now. |

## Confidentiality

A different kind of red flag: saying too much.

- No customer data, account numbers or real names of customers or colleagues.
- No credentials, key names, internal hostnames, IP ranges or exact security configuration.
- No commercial terms with partner banks.
- Partner names that are public on your resume are fine. When unsure, say "a partner bank".

An interviewer who hears you share your employer's secrets assumes you will share theirs.

## Golden replacements

Short sentences that reliably help:

- "That part was mine."
- "The alternative I considered was…"
- "What I gave up was…"
- "I reverted first and diagnosed afterwards."
- "I do not have the exact figure; the order of magnitude is…"
- "I do not remember that detail; here is what I do know."
- "Their concern was reasonable."
- "What I would do differently is…"
- "That is the short version — shall I go deeper on the design or the roll-out?"

## Before each interview

- [ ] I can say what *I* did in each of today's stories without "we".
- [ ] Each story has a number, or an honest "I do not have it".
- [ ] I know which details I will not guess.
- [ ] My reason for leaving contains no criticism.
- [ ] My failure is a real one.
- [ ] I have three questions for this interviewer.
- [ ] I am not carrying anything confidential into the room.

## Related

- The shape that prevents most of these: [[STAR Method for SDE-2]]
- Timing: [[Answer Timing & Structure]]
- Under questioning: [[Follow-up Probes and How to Handle Them]]
- Questions where the flags appear most: [[Why Are You Leaving Niyo]], [[A Time You Failed]], [[A Conflict With a Teammate]], [[Your Biggest Weakness]]

## Open questions

- [ ] Record one mock answer and count the "we"s.
- [ ] Which commit total does my resume use, and what exactly does it count?
- [ ] Who reviewed my code on the agent-onboarding service? Have the answer ready.
