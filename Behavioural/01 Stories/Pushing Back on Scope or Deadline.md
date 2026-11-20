---
title: Pushing Back on Scope or Deadline
type: story
project: To fill in
period: ""
themes: [Ambiguity & Prioritisation, Conflict & Disagreement, Communication & Stakeholders]
verified: false
tags: [story, ambiguity-prioritisation, conflict-disagreement, communication-stakeholders, template]
aliases: [Pushback story, Scope negotiation story, Saying no template, Missed deadline story]
priority: medium
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Disagreeing with a Product Decision]]", "[[Bulk Transaction Sync with Rate Limiting]]", "[[Ambiguity & Prioritisation]]", "[[Communication & Stakeholders]]"]
summary: "A template, not a finished story: prompts for the real time Kunal said 'not like this' or 'not by then' and offered a re-cut instead — with seeds from his record (Kafka workers held back in production until validated, a bulk endpoint capped after a rollback, migrations that ran alongside feature work, a service built in phases) and the structure that turns a refusal into a negotiated plan."
created: 2026-11-19
updated: 2026-11-19
---

# Pushing Back on Scope or Deadline

> [!abstract] What this note is
> A template for the pushback story: a scope or a date you believed was unsafe or unrealistic, and the alternative you offered. A good pushback is never "no" — it is "here are two versions I can stand behind; which matters more to you?".

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "I was asked for `<scope>` by `<date>`. I did not think both were possible safely, so instead of a no I brought `<two options with what each cost>` — and we shipped `<the re-cut>`."

## Seeds from your record

Real situations where a "not yet" or "not all of it" appears in your history. Only you know the conversation behind each.

- **Inventory manager**: Kafka workers were disabled in production at launch and enabled only after validation. Did someone want everything live on day one?
- **Ledger bulk sync**: after the rollback you re-shipped with a cap per request — 2,000, then 100. Limiting what a caller may ask for is a pushback on scope.
- **Lending offers service**: delivered in phases — core API, then deployment, then refinement, then consent capture months later. Was the phasing your proposal?
- **Migrations beside features**: the Spring Boot upgrades, Facets migrations and security rounds all ran while feature work continued. How did you negotiate time for work nobody had asked for?
- **Ledger pipeline**: the test step was removed from the master pipeline for deployment speed. Was that your call under deadline pressure, and would you make it again?
- **Sole developer on agent onboarding**: 544 commits over seventeen months with a growing feature list — where did you say "that goes in the next release"?

## Situation

> [!todo] Fill in
> The ask, the date, and who was asking. Why was the date fixed — a partner bank launch, an audit, a marketing commitment? What made it unsafe or unrealistic: unknowns, dependencies on another team, test coverage, your other commitments?

## Task

> [!todo] Fill in
> What you were accountable for: the delivery itself, its correctness in production, or both. What would have happened if you had simply said yes?

## Action

> [!todo] Fill in, as numbered steps
> 1. How early you raised it — the day you knew, or the week before the date?
> 2. The estimate behind your view: what you broke the work into, where the uncertainty was.
> 3. The options you brought (usually: smaller scope by the date; full scope later; full scope by the date with a named risk someone senior accepts).
> 4. What you recommended and why.
> 5. The decision, and how you protected it — a flag, a phased roll-out, a written note of what was deferred.
> 6. How you kept the stakeholder informed until it shipped.

```mermaid
flowchart TD
    ask["Ask: scope X<br/>by date D"] --> est["Break it down:<br/>estimate + unknowns"]
    est --> gap{"Fits safely?"}
    gap -->|"yes"| go["Commit and deliver"]
    gap -->|"no"| opt["Bring options:<br/>less by D, all later,<br/>or all by D with named risk"]
    opt --> dec["Owner chooses;<br/>write down what moved"]
    dec --> ship["Ship the re-cut,<br/>report progress early"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Pushing Back on Scope or Deadline — Action.excalidraw]]
> [[Pushing Back on Scope or Deadline — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Fill in |
|---|---|
| What shipped on the date, and what moved | `<add>` |
| Whether the deferred part shipped later, and when | `<add metric>` |
| What the risk you named would have cost — or did cost | `<add>` |
| The stakeholder's reaction then and later | `<add>` |

## Reflection

> [!todo] Fill in
> Did you raise it early enough? Was your estimate right? Is there a version where you should have just said yes — or should have refused harder?

## 30-second version

"`<Stakeholder>` needed `<scope>` by `<date>` for `<reason>`. My breakdown showed `<gap>`. I brought three options with their costs and recommended `<option>`. We shipped `<re-cut>` on the date and `<the rest>` `<when>`. What I learnt: `<one line>`."

## Follow-up probes

- **"How did you estimate?"** → Your actual method: break down, add the unknowns explicitly, compare with a similar piece of past work.
- **"What if they had insisted on everything by the date?"** → Who accepts the risk, in writing; what you would cut from quality last (tests, security checks: never) and first (polish, secondary flows).
- **"Have you missed a deadline?"** → A real one, how early you flagged it, what you re-cut.
- **"How do you say no to someone senior?"** → With options and a recommendation; once, clearly; then you commit.
- **"How do you prioritise when everything is urgent?"** → Impact, reversibility, who is blocked; one sentence each.

## Questions this story answers

- [[A Time You Pushed Back]]
- [[A Time You Said No]]
- [[A Time You Missed a Deadline]]
- [[Prioritising When Everything Is Urgent]]
- [[How You Estimate Work]]
- [[A Difficult Stakeholder]]
- [[Deciding What Not to Build]]
- [[Delivering Under Pressure]]
- [[A Conflict With a Teammate]]
- [[A Disagreement With Your Manager]]

## Evidence to confirm

- [ ] One real episode: the ask, the date, the person
- [ ] The options you actually offered
- [ ] What shipped when
- [ ] That the stakeholder would agree with your account

## Related

- Themes: [[Ambiguity & Prioritisation]], [[Conflict & Disagreement]], [[Communication & Stakeholders]]
- Stories: [[Disagreeing with a Product Decision]], [[Bulk Transaction Sync with Rate Limiting]], [[Dual-Auth System for Inventory Manager]], [[Greenfield Lending Offers Service]], [[Building Bharat Agent Onboarding from Scratch]]
- Frameworks: [[STAR Method for SDE-2]], [[Answer Timing & Structure]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Which seed is the real pushback? 
- [ ] What is my honest answer to "tell me about a time you should have pushed back and did not"?
