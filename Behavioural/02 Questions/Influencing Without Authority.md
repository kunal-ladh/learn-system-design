---
title: Influencing Without Authority
type: question
category: Generic
themes: ["Leadership Without Authority", "Communication & Stakeholders"]
stories: ["[[Security Remediation Waves]]", "[[Facets Cloud Migration of Agent Onboarding]]", "[[Mentoring and Code Review]]", "[[Disagreeing with a Product Decision]]"]
tags: [question, generic, leadership-without-authority, communication-stakeholders]
summary: "Other people changed what they do because of something you built or argued, and you were nobody's manager — told on making the pipeline, not a checklist, carry the standard; needs one real adopter to be complete."
related: ["[[Going Beyond Your Role]]", "[[A Time You Improved a Process]]", "[[Working With Another Team]]", "[[Leadership Without Authority]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Influencing Without Authority

> [!abstract] What they are really asking
> "Can you change what other engineers do when you cannot tell them to?" — the core SDE-2 to senior signal.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: describing something you standardised across your own services. Influence means someone else changed their behaviour.)

## What they are really assessing
How you move people: by making the right thing the easy thing, by showing rather than asserting, by doing the unglamorous first instance yourself. They listen for a named other party (role is enough), their initial objection, and what they do differently today.

## Best stories
- [[Security Remediation Waves]] — a standard that lives in the pipeline: a pull request cannot reach production without passing, so nobody has to be persuaded twice.
- [[Facets Cloud Migration of Agent Onboarding]] — a migration sequence written down after the first service and reused on four more.
- [[Mentoring and Code Review]] — influence one engineer at a time — or the review feedback that influenced you.
- [[Disagreeing with a Product Decision]] — changing a decision owner's mind with options and costs.

> [!note] What your record does and does not show
> The sources show you applying the same pipeline stages, Kafka config split and migration sequence across many services — but they were mostly services you owned. Before you use this question, find the adopter: an engineer or team who took your template, logger, checklist or notes and used it without you.

## Answer outline
1. What I wanted to change, and why I had no authority to mandate it (15 s).
2. The first instance I did myself, so there was something to point at (20 s).
3. The mechanism that made adoption cheap (20 s).
4. The objection I met, and how it was settled (15 s).
5. Who does it now without me (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

The clearest example is how security checks became standard on the services I worked on, without my having authority to require them of anyone `<confirm this was not simply a mandate you implemented>`.

On the Utkarsh services in 2023 I set up the build pipelines, and I put the standard into them rather than into a document: tests, a Sonar quality gate, image scanning and secret scanning as stages, with manual promotion from UAT to beta to production after them. `<add: which service went first, and who copied it>` — a working pipeline is something concrete to copy; a proposal is something to argue with.

The mechanism mattered more than the argument. A checklist has to be remembered and defended; a pipeline stage simply runs. A pull request could not reach production without passing, so the standard did not depend on me reminding anyone.

The objection was the predictable one — the gates slow us down — `<add: who raised it, and what you said>`. My answer was that the cost had not gone away; it had moved from release day, where it is expensive, to the pull request, where it is cheap.

The same stages now run on the Bharat and NSDL services as well. `<add: one engineer or team other than you who adopted the template, and what they did with it>`. What I would do earlier next time is turn it into a shared pipeline template after the second service instead of copying it into each repository.

## Traps
> [!warning] What a weak answer sounds like
> "I convinced the team to use X" with no account of who objected or who uses it now. Or influence by escalation — "I got my manager to make it mandatory" is authority, borrowed. Also weak: standardising only your own repositories and calling it influence.

## Follow-ups
1. "Who pushed back, and why?" — their best argument, in their words.
2. "What if they had refused?" — you keep it on your services, show the results, and try again with data.
3. "How do you know they adopted it rather than tolerated it?" — they extended it, or defended it to someone else.
4. "Tell me about a time you failed to influence someone." — have one; what you learnt about timing or framing.
5. "How is this different from just doing it yourself?" — scale: you are one person; a default reaches everyone.

## Related
### Themes
- [[Leadership Without Authority]] · [[Communication & Stakeholders]]
### Other questions
- [[Going Beyond Your Role]]
- [[A Time You Improved a Process]]
- [[Working With Another Team]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Who, other than me, adopted something I built? Name the role and what they adopted.
- [ ] Was the pipeline standard my initiative or a company requirement I implemented? Phrase accordingly.
- [ ] One objection I actually heard, and what I said.
- [ ] A time I tried to influence and failed.
