---
title: Template-Based SMS Notification System
type: story
project: Bharat Customer Service
period: "Jul 2024 – present"
themes: [Customer & Business Impact, Technical Trade-offs]
verified: false
tags: [story, customer-business-impact, technical-trade-offs]
aliases: [SMS templates story, notification overhaul story, cross-sell story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Five Microservices for the Utkarsh Neobank]]", "[[Customer & Business Impact]]", "[[Technical Trade-offs]]"]
summary: "Kunal moved the Bharat YBL customer service's SMS onto template IDs — fifteen-plus notification types covering phone updates, deactivation and warnings, collect-request settlement, linked-account and card status, bulk card block, payee addition and balance — and built a cross-sell SMS system with per-product campaign IDs and UTM tracking, plus fee-collection listeners on Kafka."
created: 2026-11-04
updated: 2026-11-20
---

# Template-Based SMS Notification System

> [!abstract] Headline result
> I moved the Bharat customer service's SMS notifications onto template IDs — fifteen-plus types across the account lifecycle — and built the cross-sell notification system for a credit card and a personal loan product, with campaign IDs and UTM-tracked links, so that messages are defined in one place and campaign messages are attributable.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "Notifications sound trivial until every message has to match a template — I converted a production service's messaging to that model and built the cross-sell layer on top of it."

## Situation

The Bharat YBL customer service is a multi-module Java service on MongoDB, MySQL and Kafka. It sends SMS for many lifecycle events: old and new phone number updates, account deactivation and its warning, collect-request settlement, linked-account outcomes, channel and card status changes, bulk card block, replacement card, phone verification, balance, primary card activation and payee addition. The service's notifications were migrated to a template-based model for the Yes Bank programme. `<Confirm what drove it: in India, transactional SMS generally has to match a pre-registered template, which is the likely reason — but say only what you know was the requirement here, and how messages were built before.>` Separately, the business wanted cross-sell SMS for two products — a credit card and a personal loan (Paisa247) — and fee collection needed customer communication tied to events.

## Task

I did the notification overhaul in the customer service: template IDs for each notification type, placeholder handling including the support phone number, the integration with the shared notification service and its base URLs, the cross-sell API and its permission, and the Kafka listener and topics for fee events. `<Add who owned the wording and the templates themselves, and who supplied campaign IDs.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Gave every notification type a template ID** — more than fifteen of them — so that a message is identified by its ID and a set of placeholders rather than by text assembled at the point of sending.
2. **Sent through the shared notification service** with the template ID and placeholder values, and updated the notification base URLs when they changed.
3. **Made the support phone number a placeholder** in the templates, so that a change to the support line is one value.
4. **Built the cross-sell notification system**: product types (Credit Card, Personal Loan), a campaign ID per product, SMS template integration with the notification service, UTM-tagged links in the message so that clicks can be attributed, and the `VIEW_CUSTOMER` permission on the API.
5. **Wired fee communication to events**: a `CustomerAccountSMSFeeListener` for SMS-fee collection, the levy collect-requests API integrated through Retrofit, a subscription-fee API, monthly service and inactivity fee configuration, and Kafka topics for `COLLECT_REQUEST_CREATION` and `SETTLEMENT`.
6. **Tracked account activation as an activity**, alongside the lifecycle messages.

The design idea worth saying out loud is general: a message is an event plus a template ID plus placeholders. Text that lives at call sites has to be found and changed in code; a map from event to template can be read in one place.

```mermaid
flowchart TD
    ev["Lifecycle event:<br/>phone update, card status,<br/>deactivation warning"] --> map["Notification type to<br/>template ID + placeholders"]
    kafka["Kafka topics:<br/>COLLECT_REQUEST_CREATION,<br/>SETTLEMENT"] --> lst["Fee listener"]
    lst --> map
    xs["Cross-sell API<br/>with VIEW_CUSTOMER permission"] --> camp["Campaign ID per product<br/>+ UTM link"]
    camp --> map
    map --> ns["Shared notification service"]
    ns --> sms["Customer SMS"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Template-Based SMS Notification System — Action.excalidraw]]
> [[Template-Based SMS Notification System — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Delivered | 15+ template-based notification types covering the account lifecycle; cross-sell SMS with campaign IDs and UTM; fee listeners on Kafka |
| Templates | Every notification type has a template ID with placeholders, sent through the notification service |
| Measurability | Campaign messages attributable via UTM and campaign ID |
| SMS volume per day / delivery rate | `<add metric>` |
| Cross-sell click-through or conversion | `<add metric>` |
| Non-compliant sends after migration | `<add metric>` (target: zero) |

## Reflection

> [!todo] Fill in from memory
> The record shows what was built, not how it went. Useful prompts: Did a template or its wording change after launch, and what did that change cost? What failed in production — a wrong template ID, a base URL after a platform move? How long did it take to get a new template approved, and did that affect a date? Did anyone measure the cross-sell messages?

A reflection that would be true of most notification work, if it matches yours: the code is rarely the critical path — agreeing the wording and getting a template accepted is — so ask about that lead time before you estimate.

## 30-second version

I converted the Bharat customer service's SMS to template IDs — fifteen-plus lifecycle messages, each a template with placeholders — and built the cross-sell layer on top: a campaign ID per product, UTM-tracked links and a permission on the trigger API. I also wired fee communication to Kafka topics for collect-request creation and settlement. `<One line on the outcome: volume, a campaign result, or what became easier.>`

## 2-minute version

The Bharat customer service sends SMS across the whole account lifecycle — phone number changes, deactivation warnings, card status, bulk card block, payee addition, balance and more. I moved those notifications onto template IDs for the Yes Bank programme `<say why: the requirement that drove it>`. Each of the fifteen-plus notification types is now a template ID with placeholders, sent through our shared notification service, and things that repeat — the support phone number — are placeholders too, so a change is one value.

On top of that I built the cross-sell system for two products, a credit card and a personal loan: a campaign ID per product, UTM-tagged links in the message so that clicks can be attributed, and a `VIEW_CUSTOMER` permission on the API. For fees I integrated the levy collect-requests API, added a listener for SMS-fee collection, and set up Kafka topics for collect-request creation and settlement.

`<Result: SMS volume, a campaign number, or the time it now takes to change a message.>` What I would add is an alert when a send fails because of its template ID, with the notification type in it — and I now ask how long template approval takes before I estimate this kind of work `<keep only if true>`.

## Follow-up probes

- **"Why not put the templates in your own service?"** → Know where the templates actually live and who approves them; your side is the map from notification type to ID. Say what you would own if you had to.
- **"How do you handle a template change that needs a new placeholder?"** → Register new template, update map and placeholder builder, release; mention versioning two IDs during cut-over.
- **"How did you test SMS?"** → UAT with test numbers / sandbox; say honestly whether automated tests covered the mapping.
- **"What is UTM doing in an SMS?"** → Attribution of clicks to campaign and channel for the growth team; link shortening if any.
- **"What was your role versus the team's?"** → I built the template mapping, the send path, cross-sell and the fee listener; say exactly who owned wording, template approval and campaigns.
- **"What goes wrong in production?"** → The plausible failures are a wrong or unapproved template ID and a stale base URL after a platform move; say which you actually saw.
- **"How many SMS per day?"** → `<add metric>`.

## Questions this story answers

- [[A Time You Improved a Process]]
- [[A Compliance Constraint That Changed Your Design]]
- [[Simplifying Something Complex]]
- [[Working With Another Team]]
- [[Regulated-Environment Trade-offs]]

## Evidence to confirm

- [ ] The exact count of template IDs (sources say 15+) and the full list
- [ ] What required template-based sends (the bank, SMS template registration rules, or the notification service)
- [ ] Whether cross-sell SMS had measurable click-through and what it was
- [ ] SMS volume per day and delivery success rate
- [ ] That fee settlement SMS fires from the Kafka `SETTLEMENT` event
- [ ] The campaign IDs' owner (growth/marketing) and the products (Credit Card, Personal Loan / Paisa247)
- [ ] How SMS text was produced before the migration, and what required the move to templates
- [ ] Who owned template wording and approval, and how long approval took
- [ ] One production problem with notifications that I actually saw
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Customer & Business Impact]], [[Technical Trade-offs]]
- Stories: [[Five Microservices for the Utkarsh Neobank]], [[Spring Boot 3 Migration with Zero Downtime]], [[Greenfield Lending Offers Service]]
- Frameworks: [[Behavioural Round Formats]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I explain DLT template registration in one sentence to a non-Indian interviewer?
- [ ] If asked to design a notification system in the HLD round, does this story give me the retry/dedup/preference pieces, or only the template piece?
