---
title: Delivering Under Pressure
type: question
category: Generic
themes: ["Reliability & Incidents", "Ambiguity & Prioritisation"]
stories: ["[[NSDL Error Handling and Kafka Retry Hardening]]", "[[Kafka Consumer Rebalancing Incident]]", "[[Ledger Service Java 8 to 17 Migration]]", "[[Pushing Back on Scope or Deadline]]"]
tags: [question, generic, reliability-incidents, ambiguity-prioritisation]
summary: "What you protect and what you cut when time runs out — told on a production workaround for failing bank registrations that worked, was wrong in principle, and was removed two weeks later."
related: ["[[A Production Incident You Handled]]", "[[Prioritising When Everything Is Urgent]]", "[[A Time You Missed a Deadline]]", "[[Reliability & Incidents]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Delivering Under Pressure

> [!abstract] What they are really asking
> "When the clock is against you, what do you cut — and what do you refuse to cut?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a story where pressure made you heroic and nothing was compromised. Pressure always costs something; say what, and whether you would pay it again.)

## What they are really assessing
Judgement under stress: whether you separated the urgent from the important, made the shortcut deliberate rather than accidental, kept someone informed, and came back to clean up. The clean-up is the SDE-2 signal — most people's shortcuts stay.

## Best stories
- [[NSDL Error Handling and Kafka Retry Hardening]] — registrations blocked in production; a workaround shipped and then removed with the durable fix.
- [[Kafka Consumer Rebalancing Incident]] — a delayed-processing incident fixed below the application code, across three environments.
- [[Ledger Service Java 8 to 17 Migration]] — a two-month upgrade where a pipeline shortcut was taken for speed.
- [[Pushing Back on Scope or Deadline]] — the version where the right move was to re-cut the scope.
- Also usable: [[Spring Boot 3 Migration with Zero Downtime]].

## Answer outline
1. The pressure: who was blocked, and what the clock was (15 s).
2. The shortcut I chose, and why it was deliberate (20 s).
3. What I did not cut (10 s).
4. The durable fix and the clean-up (20 s).
5. What I would do differently under the same pressure (20 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

In February 2026, agent registrations with our partner bank were failing in production on the bank's business-correspondent registration API `<add: who was blocked, and how many registrations>`. I was already rebuilding the error handling on that path, because our code did not surface the bank's reason when a registration failed.

Under that pressure I did two things, and I am comfortable with one of them.

The first: I hard-coded a pincode in the registration request so that registrations could go through while the real fix was worked out `<confirm why the pincode was the blocker>`. It unblocked production. It was also the wrong kind of fix — a constant standing in for customer data in a request to a bank.

The second: I kept going on the durable change — an error extractor that maps the bank's responses onto our error model, so that a failure names its cause — and two weeks later I removed the hard-coded value in the same merge that completed the error handling.

What pressure taught me is to separate the decision from the speed. I would still ship a workaround to unblock production. But I would get it agreed explicitly with the product owner and the bank contact, put it behind configuration with an expiry rather than in code, and record which registrations went through with it so they could be corrected afterwards. Fast is fine. Unrecorded is not.

## Traps
> [!warning] What a weak answer sounds like
> "I work well under pressure" followed by long hours and a happy ending. No shortcut named, no cost, no clean-up. Also weak: defending the shortcut — say what it risked before the interviewer has to ask.

## Follow-ups
1. "Who approved the workaround?" — exact. If nobody did, that is the lesson; say it.
2. "How many registrations went through with the hard-coded value, and were they corrected?" — find out before you tell this story.
3. "What would you never cut under pressure?" — anything that makes money or identity data wrong; security checks; the record of what you did.
4. "How do you stop a temporary fix becoming permanent?" — an owner, an expiry, a ticket, and config instead of code.
5. "How do you look after yourself in a week like that?" — a real answer: what you drop, who you tell.

## Fintech angle
Lead with the data-integrity point: the workaround put a value into a bank request that was not the customer's. A fintech interviewer will respect that you saw this yourself, and will be alarmed if they have to point it out.

## Related
### Themes
- [[Reliability & Incidents]] · [[Ambiguity & Prioritisation]]
### Other questions
- [[A Production Incident You Handled]]
- [[Prioritising When Everything Is Urgent]]
- [[A Time You Missed a Deadline]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Why was the pincode the blocker, and what was the real fix?
- [ ] Who knew about and agreed to the workaround?
- [ ] How many registrations were affected, and were they corrected?
- [ ] My rule for when a production workaround is acceptable — one sentence.
