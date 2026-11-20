---
title: Customer & Business Impact
type: theme
tags: [theme, customer-business-impact]
aliases: [Impact, Business impact, Customer obsession, Results]
summary: "Connecting what you built to someone it helped and a number that moved — five stories say what was delivered, almost none says how much; one metric per story is the single highest-value fix in this vault."
related: ["[[Technical Trade-offs]]", "[[Ownership]]", "[[Communication & Stakeholders]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Customer & Business Impact

> [!abstract] In one sentence
> Impact is the connection between what you built and someone it helped, expressed as a number that moved.

**Map:** [[Themes MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Pick your best story. What number would the business quote about it? If you do not know it, who does?

## What it means at SDE-2

| Level | What this theme looks like |
|---|---|
| SDE-1 | Knows what the feature does. |
| SDE-2 | Knows who uses it, why the business wanted it, and at least one number that describes its effect; makes design choices with that in mind. |
| Senior | Chooses what to build by its impact; challenges work that has none. |

## What interviewers listen for
- A person: the customer, agent or operator who benefits.
- The business reason — revenue, compliance, cost, trust.
- A number, or an honest bounded estimate, and where it came from.
- A design decision made because of the customer, not the technology.
- What happened afterwards — including when the bet did not pay off.

```mermaid
flowchart LR
    t0["Customer and<br/>business impact"] --> s1["Who uses it"]
    t0 --> s2["Why the business<br/>wanted it"]
    t0 --> s3["A number<br/>that moved"]
    t0 --> s4["What happened<br/>afterwards"]
    s1 --> e1["A customer asking:<br/>did my transfer go through?"]
    s2 --> e2["No agent onboards customers<br/>until verified"]
    s3 --> e3["Mostly missing:<br/>add metric placeholders"]
    s4 --> e4["Lending service retired<br/>when the need changed"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Customer & Business Impact — What interviewers listen for.excalidraw]]
> [[Customer & Business Impact — What interviewers listen for.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Your evidence

> [!info] Coverage: evidence without numbers
> Five real stories, and in every one the result table has placeholders where the numbers should be. Find one metric per story — volumes, rates, time saved — and this theme goes from adequate to strong.

- [[Background Verification with Face Match and PDF Reports]] — a business control — no customer onboarding until an agent is verified — delivered as a product flow.
- [[Fund Transfers with Limits, OTP and Duplicate Prevention]] — the feature customers judge a bank by, built so that it cannot debit twice.
- [[Greenfield Lending Offers Service]] — a revenue bet: offers shown, loans taken, and a service retired when the need changed.
- [[Real-Time Events with Kafka MSK and SSE]] — "did my transfer go through?" answered by push instead of polling.
- [[Template-Based SMS Notification System]] — every customer message on a template ID; every campaign message attributable through a campaign ID and UTM link.

Also touches this theme (not tagged with it):
- [[Account Opening Form PDF Pipeline]] — a manual process removed.
- [[Building Bharat Agent Onboarding from Scratch]] — the path by which every agent reaches the field.

## Questions that probe it
- **Generic:** [[A Project You Are Most Proud Of]] · [[A Time You Disagreed With a Product Decision]] · [[A Time You Made a Trade-off]] · [[Tell Me About Yourself]] · [[Why This Company]]
- **Fintech:** [[Handling PII and Compliance]] · [[Partner Bank Downtime]] · [[Why Fintech]]

## Phrases that signal maturity
- "The person on the other end of this is…"
- "The business wanted it because…"
- "I do not have the exact figure; the order of magnitude is…, and I know that from…"
- "I chose the simpler design because the customer only needed…"
- "It was switched off seven months later, and here is what I took from that."

## Anti-patterns
> [!warning] What loses points
> - Impact stated as output: "I wrote forty APIs", "544 commits".
> - Invented or rounded-up numbers — one probing question exposes them.
> - No customer anywhere in the story.
> - Claiming the business result of a whole team's work.
> - Hiding a bet that failed.

## Gaps to close
- [ ] One number per story: agents verified, transfers per day, SMS volume, offers shown, polling removed.
- [ ] Who at Niyo has these numbers (product, analytics)? Ask before leaving.
- [ ] One moment that made the customer real to me — a ticket, a call, a field visit.

## Related
### Neighbouring themes
- [[Technical Trade-offs]] · [[Ownership]] · [[Communication & Stakeholders]]
### Frameworks
- [[STAR Method for SDE-2]] · [[Story Selection Matrix]] · [[Story Selection Matrix]]
