---
title: How You Ensure Code Quality
type: question
category: Generic
themes: ["Reliability & Incidents", "Mentoring & Growth"]
stories: ["[[Configurable Risk Engine with Maker-Checker]]", "[[Security Remediation Waves]]", "[[Ledger Service Java 8 to 17 Migration]]", "[[Mentoring and Code Review]]"]
tags: [question, generic, reliability-incidents, mentoring-growth]
summary: "Quality as layers, cheapest first — design that is testable, gates in the pipeline, review that looks for failure modes, and production signals — each with a real example and one honest gap."
related: ["[[A Time You Improved a Process]]", "[[Testing Financial Flows]]", "[[Giving Difficult Feedback]]", "[[Reliability & Incidents]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# How You Ensure Code Quality

> [!abstract] What they are really asking
> "Is quality something you do, or something you hope reviewers and QA will do for you?" — they want your system, not a list of tools.

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: reciting tools (Sonar, JUnit, code review) with no example and no gap. A believable answer includes the place where your own quality bar slipped.)

## What they are really assessing
Whether you have a repeatable approach and can tell which layer catches which class of defect. SDE-2 signals: you put checks where they are cheap (the pull request, not release day), you review for failure modes rather than style, and you can name a bug that got through and what you changed because of it.

## Best stories
- [[Configurable Risk Engine with Maker-Checker]] — ten validators as separate units with parameterised tests; a duplicate-approval bug that still got through.
- [[Security Remediation Waves]] — test, Sonar quality gate, image scan and secret scan in every pipeline, so quality is a gate rather than a habit.
- [[Ledger Service Java 8 to 17 Migration]] — a beta soak with its own configuration, and the honest note about removing the test step from the master pipeline.
- [[Mentoring and Code Review]] — how you review, and review feedback you took.
- Also usable: [[AWS SDK v2 to v3 Migration]], [[Kafka Migration from Confluent to AWS MSK]], [[Observability Uplift with Datadog and OpenTelemetry]].

## Answer outline
1. One sentence: quality is layers, and I put each check where it is cheapest (10 s).
2. Design: small units that can be tested in a table (15 s).
3. Pipeline: what cannot reach production without passing (15 s).
4. Review: what I look for first, and what I never block on (15 s).
5. Production: how a defect that escapes becomes visible (10 s).
6. The gap: where my bar slipped and what I changed (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I treat quality as four layers and try to catch each kind of defect at the cheapest one.

The first is design. On the risk engine I wrote the ten validators as separate units with parameterised tests, so a new case is one more row in a table rather than a new test method. The second is the pipeline. On the Utkarsh services I set up the builds so that tests, the Sonar quality gate, image scanning and secret scanning run on every change, and on the Bharat services Trivy and OSV as well — a pull request cannot reach production without them. The third is review: I read for failure modes first — what happens if this arrives twice, or the partner returns something unexpected — then tests, then naming. I give deletions more scrutiny than additions, because I once removed a Kafka consumer during a topic clean-up and had to restore it. The fourth is production: structured logs with a correlation ID, and health probes that tell the truth.

Where my bar has slipped is automated tests on greenfield work. On agent onboarding I validated much of the behaviour through temporary endpoints in UAT and deleted them before each production deploy; the repository has two test classes. It worked, but it does not protect the next change, and on a new service I would now put a contract-test harness in before the second feature.

## Traps
> [!warning] What a weak answer sounds like
> "We do code reviews and write unit tests." No layers, no example, no gap. Also weak: quoting a coverage percentage as if it were quality, or claiming nothing of yours ever broke.

## Follow-ups
1. "What do you look for in a review, in order?" — correctness and failure modes, tests, naming, then style; never block on taste.
2. "What coverage do you aim for?" — coverage is a floor, not a goal; say what you exclude (generated code, DTOs, config) and why.
3. "Tell me about a bug that got through." — the duplicate approval in the risk engine, or the face-match score that arrived as a string.
4. "How do you keep quality when the date is fixed?" — cut scope, not gates; name what you would cut first.
5. "Temporary test endpoints — is that not risky?" — yes: they have to be removed by hand, and one bypass stayed in a branch longer than it should have. Say what you do now.

## Related
### Themes
- [[Reliability & Incidents]] · [[Mentoring & Growth]]
### Other questions
- [[A Time You Improved a Process]]
- [[Testing Financial Flows]]
- [[Giving Difficult Feedback]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] What do I actually do differently about tests today? Write the concrete habit, not the intention.
- [ ] My real review order — do I follow the one I describe?
- [ ] A number: defects found in review or UAT versus production for one service (`<add metric>`).
