---
title: Mentoring and Code Review
type: story
project: To fill in
period: ""
themes: [Mentoring & Growth, Leadership Without Authority]
verified: false
tags: [story, mentoring-growth, leadership-without-authority, template]
aliases: [Mentoring story, Code review story, Feedback story template]
priority: medium
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[A Mistake I Owned]]", "[[Disagreeing with a Product Decision]]", "[[Mentoring & Growth]]", "[[Leadership Without Authority]]"]
summary: "A template, not a finished story: prompts for the real time Kunal helped another engineer grow or changed how a team reviews code — with seeds from his record (pipelines and test frameworks he set up for others to use, a migration sequence he reused across services, review feedback he received and adopted) and no invented people or outcomes."
created: 2026-11-19
updated: 2026-11-20
---

# Mentoring and Code Review

> [!abstract] What this note is
> A template for the story that proves you make *other* engineers better — the one thing your commit history cannot show. Nothing below the seeds is true until you fill it in from memory; the prompts tell you what an interviewer needs to hear.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The example I would pick is `<person's role, not name>` and `<the specific gap>` — and the reason I think it worked is that I changed how we worked, not just what they wrote."

## Seeds from your record

These are real and yours to build on; none of them is a mentoring story yet.

- You set up the Bitbucket pipelines, Jest test frameworks and the shared logger across the four Utkarsh NestJS services — infrastructure other engineers then worked inside. Who did you walk through it, and what did they do differently afterwards?
- You led the Spring Boot 3 upgrade on the customer service and then the same kind of upgrade on the ledger service. Was the sequence written down? Did anyone else use it? That is mentoring at scale if they did.
- You received review feedback that changed your defaults — on the lending service, making the Retrofit client a singleton and deleting unused methods and constants; on the NSDL work, changes "in accordance with code review". A story about *receiving* feedback well is a legitimate half of this note.
- You accidentally removed a consumer during the VAS topic clean-up and restored it. Who or what caught it, and what did that teach you about how you review deletions in other people's pull requests?
- As effectively the sole developer on agent onboarding you had no one to hand work to — if someone joined later, how did you onboard them?

## Situation

> [!todo] Fill in
> Who was it (role and experience level, not necessarily a name)? Which service? What was the gap you noticed — a repeated pattern in their code, how they handled an incident, how they tested, how they asked for help? Why was it yours to address when you were not their manager?

## Task

> [!todo] Fill in
> What did you decide was your responsibility — one review, a recurring pairing session, a written guide, changing the team's review checklist? What would "better" look like, concretely?

## Action

> [!todo] Fill in, as numbered steps
> 1. The first conversation: what you said, and what you asked rather than told.
> 2. What you did repeatedly (review style, pairing, a checklist, an example pull request).
> 3. The one comment or moment that changed something — quote it if you can.
> 4. How you made yourself unnecessary: what they owned alone by the end.
> 5. What you changed in *your* behaviour (review speed, tone, what you stopped nit-picking).

```mermaid
flowchart LR
    notice["Notice a specific,<br/>repeated gap"] --> ask["Ask before telling:<br/>their view of it"]
    ask --> agree["Agree one concrete<br/>goal and a time box"]
    agree --> work["Review, pair, or<br/>write the example"]
    work --> own["They own the next<br/>one without you"]
    own --> check["Check the outcome,<br/>then step back"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Mentoring and Code Review — Action.excalidraw]]
> [[Mentoring and Code Review — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).


## Result

| What | Fill in |
|---|---|
| What they could do afterwards that they could not before | `<add>` |
| A measurable sign (review round-trips, defects, time to first production change, an incident they handled alone) | `<add metric>` |
| What changed for the team (a checklist, a template, a habit) | `<add>` |
| What they said about it, if anything | `<add>` |

## Reflection

> [!todo] Fill in
> What did you get wrong first — too much detail in reviews, taking the keyboard, feedback in public? What would you do earlier next time? One sentence on what you learnt about your own code from reviewing theirs.

## 30-second version

"A `<role>` on my team was `<specific gap>`. Instead of fixing it in review each time, I `<the repeated action>`. Within `<time>` they `<observable change>`, and we kept `<the artefact or habit>` for the whole team. What I learnt was `<one line>`."

## Follow-up probes

- **"How did you know it was your place to give that feedback?"** → Relationship, permission, and that you asked first.
- **"What did they disagree with?"** → Have one real disagreement and how it settled; unanimous agreement sounds invented.
- **"How do you review code?"** → Your actual order: correctness and failure modes, tests, naming, then style — and what you never block on.
- **"Tell me about feedback you received."** → Use a seed above; say what you changed.
- **"What if they had not improved?"** → When you would involve the lead, and how you would say it.

## Questions this story answers

- [[A Time You Mentored Someone]]
- [[Giving Difficult Feedback]]
- [[Receiving Critical Feedback]]
- [[Influencing Without Authority]]
- [[How You Ensure Code Quality]]
- [[Underperformance in a Peer]]
- [[A Conflict With a Teammate]]
- [[Your Ideal Team]]

## Evidence to confirm

- [ ] A real person and episode — if you have none, say so in interviews and use the "receiving feedback" half
- [ ] Their consent, at least implicitly: tell it so they would recognise it as fair
- [ ] One observable outcome you can state without exaggeration
- [ ] Whether anyone used your migration notes or pipeline templates, and who

## Related

- Themes: [[Mentoring & Growth]], [[Leadership Without Authority]]
- Stories: [[A Mistake I Owned]], [[Disagreeing with a Product Decision]], [[Spring Boot 3 Migration with Zero Downtime]], [[Five Microservices for the Utkarsh Neobank]]
- Frameworks: [[STAR Method for SDE-2]], [[Rehearsal Protocol]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Which real episode is this note about? Write the person's role here: 
- [ ] If I truly have no mentoring example, which upcoming piece of work could become one in the next two months?
