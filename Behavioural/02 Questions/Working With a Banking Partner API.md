---
title: Working With a Banking Partner API
type: question
category: Fintech
themes: ["Communication & Stakeholders", "Reliability & Incidents"]
stories: ["[[NSDL Payments Bank Services and S2S Callbacks]]", "[[NSDL Error Handling and Kafka Retry Hardening]]", "[[Background Verification with Face Match and PDF Reports]]", "[[Greenfield Lending Offers Service]]"]
tags: [question, fintech, communication-stakeholders, reliability-incidents]
summary: "Five assumptions you now start every partner integration with — their schema is a claim, their errors are information, their vocabulary stays at the edge, be called rather than poll, keep a replayable copy — each learnt on a real integration."
related: ["[[Partner Bank Downtime]]", "[[Working With Another Team]]", "[[Testing Financial Flows]]", "[[Communication & Stakeholders]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Working With a Banking Partner API

> [!abstract] What they are really asking
> "Banks and partners are slow, strict and sometimes wrong. How do you build on top of them without inheriting their problems?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: complaining about the partner. Every fintech interviewer has a difficult partner; they want to hear your design response, not your frustration.)

## What they are really assessing
Integration maturity: defensive parsing, preserved error detail, an anti-corruption boundary, secure and verifiable callbacks, replay, and awareness that the partner's calendar is part of the estimate. Specific scars are the evidence.

## Best stories
- [[NSDL Payments Bank Services and S2S Callbacks]] — a callback API the bank calls, behind an IP-allow-listed gateway, with request and response logged.
- [[NSDL Error Handling and Kafka Retry Hardening]] — the bank's failure reasons extracted and surfaced instead of swallowed.
- [[Background Verification with Face Match and PDF Reports]] — a partner's score arriving as a string and breaking production.
- [[Greenfield Lending Offers Service]] — a lending partner's CSV vocabulary kept in one mapping class.
- Also usable: [[Account Opening Form PDF Pipeline]].

## Answer outline
1. Which partners, in one line (10 s).
2. Their schema is a claim, not a fact (15 s).
3. Their errors are information (15 s).
4. Their vocabulary stays at the edge (10 s).
5. Be called, verifiably, and keep a replayable copy (20 s).
6. The calendar is part of the integration (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I have integrated with a payments bank, a small finance bank, a KYC provider and a lending partner, and I now start every partner integration with the same five assumptions.

One: the partner's schema is a claim, not a fact. A face-match score from our KYC provider arrived as a string where our code expected a number, and caused a null-pointer in production. I parse partner fields defensively now.

Two: their errors are information, and our job is to keep it. On the bank's agent-registration API our code was losing the bank's failure reason, so I rebuilt that path around an error extractor that maps their responses onto our error model.

Three: their vocabulary stays at the edge. On the lending service the partner's CSV column names live in one mapping, and the rest of the code uses our names — a header change on their side touches one class.

Four: prefer being called to polling, and make the call verifiable. For the payments bank I built a server-to-server callback API behind an IP-allow-listed gateway that logs each request and response.

Five: keep a copy you can replay. The account-opening forms we delivered to a bank's SFTP server were also written to S3, so "we did not receive it" becomes a re-send rather than an investigation.

The non-technical half is the calendar. Partner test environments, allow-lists and approvals have lead times, so I ask about them before I estimate.

## Traps
> [!warning] What a weak answer sounds like
> "Their API was badly documented and kept changing." True everywhere, and not an answer. Also weak: trusting partner responses, retrying non-idempotent calls blindly, or no way to prove what you sent and what they returned.

## Follow-ups
1. "The partner changes a field without telling you. How do you find out?" — contract tests against recorded responses; alerts on parse failures; defensive defaults.
2. "How do you test against a bank?" — their UAT, recorded fixtures for error shapes, a stub for failure injection; see [[Testing Financial Flows]].
3. "How do you secure a callback?" — allow-list, authentication or signature, encryption where the partner supports it, replay protection, and logging.
4. "What do you do when the partner is down?" — see [[Partner Bank Downtime]].
5. "Where was the encryption key kept?" — first in environment variables, later in Secrets Manager; say you would start with the second.

## Fintech angle
Add the audit sentence: for every partner call you can show what you sent, what came back and when. In a dispute between a fintech and a bank, the side with the logs wins.

## Related
### Themes
- [[Communication & Stakeholders]] · [[Reliability & Incidents]]
### Other questions
- [[Partner Bank Downtime]]
- [[Working With Another Team]]
- [[Testing Financial Flows]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] How is the callback authenticated beyond the IP allow-list? Know the full answer.
- [ ] One before-and-after example of a bank error message from the extractor.
- [ ] Was an S3 copy of an account-opening form ever actually replayed?
- [ ] The lead times that have really delayed me — list them.
