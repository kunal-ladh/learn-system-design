---
title: The Hardest Bug You Debugged
type: question
category: Hiring Manager
themes: ["Reliability & Incidents", "Failure & Learning"]
stories: ["[[Observability Uplift with Datadog and OpenTelemetry]]", "[[Kafka Consumer Rebalancing Incident]]", "[[Background Verification with Face Match and PDF Reports]]", "[[Configurable Risk Engine with Maker-Checker]]"]
tags: [question, hiring-manager, reliability-incidents, failure-learning]
summary: "Why it was hard, how you narrowed it, the cause, the fix, and what you changed so the next one is easier — told on insurance debits that failed silently for two days because nothing joined the worker's logs to the request."
related: ["[[A Production Incident You Handled]]", "[[Handling On-Call and Incidents]]", "[[Taking Ownership of Something Broken]]", "[[Reliability & Incidents]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# The Hardest Bug You Debugged

> [!abstract] What they are really asking
> "Show me how you think when you do not know the answer." — a method question wearing a war-story costume.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: a bug that was hard only because it was long. Say what made it hard — invisible, intermittent, in a layer you did not own — and how you got visibility.)

## What they are really assessing
Your debugging method: forming hypotheses, getting evidence, narrowing the search space, and not guessing. The cause matters less than the path to it. SDE-2 answers end with what you changed so that the same class of bug is cheaper next time.

## Best stories
- [[Observability Uplift with Datadog and OpenTelemetry]] — a silent failure: seven-plus pull requests over two days to find one mis-serialised field.
- [[Kafka Consumer Rebalancing Incident]] — a failure below the application: client library and base image.
- [[Background Verification with Face Match and PDF Reports]] — a null-pointer in production from a partner sending a number as a string.
- [[Configurable Risk Engine with Maker-Checker]] — a logic bug: a change request that could be approved twice.

```mermaid
flowchart LR
    a["API request"] --> b["Kafka payload builder:<br/>one value not<br/>stringified correctly"]
    b --> k[("Kafka topic")]
    k --> w["Insurance-debit worker:<br/>fails without a trace"]
    w --> x["No correlation ID:<br/>worker logs cannot be<br/>joined to the request"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[The Hardest Bug You Debugged — Best stories.excalidraw]]
> [[The Hardest Bug You Debugged — Best stories.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Answer outline
1. The symptom, and why it was hard (15 s).
2. How I got visibility (20 s).
3. The cause (10 s).
4. The fix (10 s).
5. What I changed so the next one is easier (15 s).
6. What I would do differently (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

The hardest was a silent one. In August 2024, insurance premium debits processed by a Kafka worker in our VAS service were failing in production — quietly. Nothing was obviously down; the payments simply were not completing.

What made it hard was not the bug. It was that I could not see. A request entered through the API, was published to Kafka and was picked up by a worker, and there was no identifier that tied the worker's logs back to the request. So I debugged the slow way: add logging at one level of the processing, release it, look; add the next level, release, look. It took seven-plus pull requests over two days.

The logs finally showed the fault at the boundary. The Kafka payload builder was not stringifying one value in the payload correctly, so what the worker received was not what the handler expected. I refactored the builder and the debits went through.

Then I fixed what had made it hard. In the same piece of work I added a correlation ID to the payload, so a request can be followed across Kafka into the worker.

Two things I would do differently. While debugging I temporarily disabled an authorisation annotation `<confirm where, and that it was restored>`; changing a security control to make debugging easier is a habit I have dropped. And two days of release-and-look in production tells me the failure should have been reproducible in a lower environment — I would invest in that reproduction first now.

## Traps
> [!warning] What a weak answer sounds like
> "It took days but I finally found a typo." No method, no hypotheses, no change afterwards. Also weak: a bug someone else found, or guessing fixes until one works and calling it debugging.

## Follow-ups
1. "Why could you not reproduce it outside production?" — the real reason: data, configuration, or the partner; and what you would build to make it reproducible.
2. "Why was it silent — why no error?" — where the failure was swallowed; what should have alerted.
3. "What did customers experience, and were the failed debits recovered?" — find this out before telling the story.
4. "How did you choose where to add logs?" — bisecting the path: halve the search space each time.
5. "Tell me about a bug you never solved." — have one; what you did to contain it.

## Fintech angle
A payments interviewer will ask what happened to the money. Know whether premiums went undebited, for how many customers, and how they were collected afterwards — and say that the first thing you established was that nobody had been debited twice.

## Related
### Themes
- [[Reliability & Incidents]] · [[Failure & Learning]]
### Other questions
- [[A Production Incident You Handled]]
- [[Handling On-Call and Incidents]]
- [[Taking Ownership of Something Broken]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Impact: how many debits failed, over what period, and how were they recovered?
- [ ] Where was the authorisation annotation disabled, and for how long?
- [ ] Why did the failure produce no error? Where was it swallowed?
- [ ] Could it have been reproduced in UAT? What was different there?
