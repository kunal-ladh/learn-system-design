---
title: How You Keep Up With Technology
type: question
category: Generic
themes: ["Mentoring & Growth", "Technical Trade-offs"]
stories: ["[[AWS SDK v2 to v3 Migration]]", "[[Ledger Service Java 8 to 17 Migration]]", "[[Observability Uplift with Datadog and OpenTelemetry]]"]
tags: [question, generic, mentoring-growth, technical-trade-offs]
summary: "Learning through the work first — upgrades, proofs of concept — then deliberate study, with a filter for what is worth your time and one example of something you tried and removed."
related: ["[[A Time You Learned Something Quickly]]", "[[Where You See Yourself in Three Years]]", "[[Why SDE-2 Now]]", "[[Mentoring & Growth]]"]
priority: low
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# How You Keep Up With Technology

> [!abstract] What they are really asking
> "Will you still be current in three years, and can you tell a useful new thing from a fashionable one?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a list of newsletters and podcasts. They want what you learnt recently, how, and what you did with it.)

## What they are really assessing
A learning habit with a filter. Signals: a recent, specific thing you learnt and applied; a way of evaluating before adopting (a proof of concept, a small service first); and scepticism — an example of something you tried and decided against.

## Best stories
- [[AWS SDK v2 to v3 Migration]] — learning a new client model by migrating a live service to it.
- [[Ledger Service Java 8 to 17 Migration]] — three major versions' worth of release notes and breaking changes, applied.
- [[Observability Uplift with Datadog and OpenTelemetry]] — adopting OpenTelemetry incrementally beside existing tracing.

## Answer outline
1. Through the work: what upgrades have taught me (20 s).
2. By trying: one proof of concept and what came of it (15 s).
3. Deliberately: what I am reading or building now (15 s).
4. My filter, and one thing I tried and dropped (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

Mostly through the work, and then deliberately.

The work forces it. In the last two years I have taken services through Spring Boot 2 to 3 and Java 8 to 17, moved a Node service from AWS SDK v2 to the modular v3 clients, and upgraded Kafka clients. Each of those means reading the release notes and migration guides properly, because the breaking changes are the curriculum — I understand Spring Security 6 because I had to rewrite a configuration for it.

I also try things small before I form an opinion. I led a proof of concept of an API record-and-replay testing tool on one of our services `<outcome: adopted or not, and why>`. I enabled Lambda SnapStart on a large Java function to see what it did for cold starts. More recently I added OpenTelemetry annotations to three services, alongside the tracing we already had rather than instead of it.

Deliberately: `<what you are actually reading — your plan lists Designing Data-Intensive Applications, Release It! and the Google SRE book; name the one you are in, and one idea from it you have used>`.

My filter is whether it would change a decision on a service I own. That is why I have gone deep on Kafka consumer behaviour and deployment platforms. And I am willing to back out: on the neobank's Node services we integrated a tracing library and later removed it `<confirm why>`. Trying something and removing it is a result too.

## Traps
> [!warning] What a weak answer sounds like
> "I read Hacker News and follow some blogs." No recent example, no application, no filter. Also weak: name-dropping technologies you could not answer two questions about.

## Follow-ups
1. "What is the last thing you learnt, and how?" — recent, specific, applied.
2. "Tell me about something you evaluated and rejected." — the proof of concept or the tracing library, with the reason.
3. "What do you think about `<current trend>`?" — an opinion with a reason, or "I have not used it enough to have one".
4. "How do you learn something you do not use at work?" — your current study routine, honestly.
5. "How do you share what you learn?" — a written note, a migration checklist, a walkthrough for a colleague.

## Related
### Themes
- [[Mentoring & Growth]] · [[Technical Trade-offs]]
### Other questions
- [[A Time You Learned Something Quickly]]
- [[Where You See Yourself in Three Years]]
- [[Why SDE-2 Now]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] What came of the record-and-replay testing proof of concept? Adopted, shelved, why?
- [ ] Why was the tracing library removed from the Node services?
- [ ] The book or course I am actually in the middle of, and one idea I have applied.
- [ ] A current trend I have a reasoned opinion on.
