---
title: Disagreeing with a Product Decision
type: story
project: To fill in
period: ""
themes: [Conflict & Disagreement, Communication & Stakeholders]
verified: false
tags: [story, conflict-disagreement, communication-stakeholders, template]
aliases: [Product disagreement story, Disagree and commit story, PM disagreement template]
priority: medium
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Pushing Back on Scope or Deadline]]", "[[Mentoring and Code Review]]", "[[Conflict & Disagreement]]", "[[Communication & Stakeholders]]"]
summary: "A template, not a finished story: prompts for the real time Kunal disagreed with what was being built or how it should behave — with seeds from his record (dropping CSV for Excel-only in the risk engine, removing over-validation and a mandatory filter from the kit-request APIs, the lending service that was later switched off, a hard-coded workaround he did not like) and a structure that ends in either a changed decision or a clean disagree-and-commit."
created: 2026-11-19
updated: 2026-11-19
---

# Disagreeing with a Product Decision

> [!abstract] What this note is
> A template for the disagreement story interviewers ask for in three different wordings — with your manager, with a product manager, with "a decision you did not agree with". Fill it with one real episode. The structure matters more than who won.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "I disagreed with `<the decision>` because `<the cost I could see and they could not>`. I took it to `<person>` with `<data or a trade-off table>`, and we ended up `<outcome>` — and here is what I did after that."

## Seeds from your record

Real episodes that may hide a disagreement. Only you know whether there was one.

- **Risk engine**: CSV upload and download were built and then removed in favour of Excel only. Whose idea was it, and did someone want to keep both?
- **Inventory manager, kit requests**: you removed the "at least one filter" requirement and the agent validation from the get-kit-requests API, and simplified a permission. Were these your pushback on an over-specified requirement, or product's pushback on your over-validation?
- **Lending offers service**: built for a partnership and switched off seven months later. Did you question the scope or the bet at the time? If you did not, the honest story is "what I would have challenged".
- **NSDL registration**: a hard-coded pincode shipped as a production workaround and was later reverted. Did you argue against it, or propose it? Either is a story if you tell it straight.
- **Ledger bulk sync**: the first version was unbounded; the caps of 2,000 and then 100 entries per request came later. Was limiting it a disagreement with whoever used the endpoint?
- **Kafka workers in production (inventory manager)**: disabled first, enabled after validation. Did someone want them on at launch?

## Situation

> [!todo] Fill in
> The decision, in one neutral sentence — as its owner would describe it. Who owned it (PM, manager, partner bank, another team)? What was the deadline or pressure behind it? Why did you have standing to object?

## Task

> [!todo] Fill in
> What was at stake that was *yours*: correctness, customer impact, operational load, security, a date you had committed to?

## Action

> [!todo] Fill in, as numbered steps
> 1. How you checked your own position first (data, a prototype, a look at production, a second opinion).
> 2. How and where you raised it — privately first? In writing? With what artefact (trade-off table, risk list, two options with costs)?
> 3. The strongest version of *their* argument, in your words.
> 4. What you proposed instead — a smaller version, a flag, a time-boxed experiment.
> 5. The decision, who made it, and what you did next: if it went your way, how you kept the relationship; if it did not, how you committed and what you built in to limit the downside.

```mermaid
flowchart TD
    d["A decision you<br/>think is wrong"] --> v["Verify your view:<br/>data, not instinct"]
    v --> r["Raise it privately,<br/>with options and costs"]
    r --> o{"Outcome"}
    o -->|"changed"| c["Deliver the new plan,<br/>credit the owner"]
    o -->|"not changed"| k["Commit fully,<br/>add a guard rail"]
    c --> f["Follow up with<br/>what actually happened"]
    k --> f
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Disagreeing with a Product Decision — Action.excalidraw]]
> [[Disagreeing with a Product Decision — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Fill in |
|---|---|
| The decision in the end, and who made it | `<add>` |
| What happened in production afterwards — did the risk you named materialise? | `<add>` |
| A number that shows the outcome | `<add metric>` |
| The state of the relationship afterwards | `<add>` |

## Reflection

> [!todo] Fill in
> Were you right? Partly? What did you not know at the time that the other person did? What would you raise earlier, or let go, next time?

## 30-second version

"We were about to `<decision>`. I thought `<specific risk>` because `<evidence>`. I wrote up two options with their costs and took it to `<owner>`. We `<outcome>`. Afterwards `<what happened>` — and what I took from it is `<one line>`."

## Follow-up probes

- **"What was their side?"** → You must be able to argue it well; if you cannot, you did not understand the decision.
- **"What if they had said no?"** → Disagree and commit, with the guard rail you would add; when you would escalate (safety, compliance, money movement) and when you would not.
- **"Did you go over their head?"** → If yes, how you told them first.
- **"Were you right?"** → Answer with what production showed, not with how you felt.
- **"How do you disagree with someone senior?"** → Privately, early, with an alternative — and then you stop.

## Questions this story answers

- [[A Time You Disagreed With a Product Decision]]
- [[A Disagreement With Your Manager]]
- [[A Conflict With a Teammate]]
- [[A Time You Pushed Back]]
- [[A Difficult Stakeholder]]
- [[Influencing Without Authority]]
- [[A Time You Said No]]
- [[Giving Difficult Feedback]]

## Evidence to confirm

- [ ] One real episode with a named owner (role is enough) and a decision you can state neutrally
- [ ] What you actually said and showed — not what you wish you had
- [ ] The outcome in production
- [ ] That the other person would recognise your account as fair

## Related

- Themes: [[Conflict & Disagreement]], [[Communication & Stakeholders]]
- Stories: [[Pushing Back on Scope or Deadline]], [[Bulk Transaction Sync with Rate Limiting]], [[Greenfield Lending Offers Service]], [[NSDL Error Handling and Kafka Retry Hardening]]
- Frameworks: [[STAR Method for SDE-2]], [[Red Flags to Avoid]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Which seed above is the real one? 
- [ ] Do I have one disagreement I lost and committed to? Interviewers value that version more.
