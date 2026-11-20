---
title: A Security Finding You Fixed
type: question
category: Fintech
themes: ["Security & Compliance", "Ownership"]
stories: ["[[Security Remediation Waves]]", "[[Building Bharat Agent Onboarding from Scratch]]", "[[Dual-Auth System for Inventory Manager]]"]
tags: [question, fintech, security-compliance, ownership]
summary: "A specific finding, the choice between making the scanner quiet and fixing the cause, and the process that surfaced it — told on a critical Tomcat vulnerability resolved by changing the Spring Boot version, not by overriding one jar."
related: ["[[Handling PII and Compliance]]", "[[Regulated-Environment Trade-offs]]", "[[A Time You Improved a Process]]", "[[Security & Compliance]]"]
priority: medium
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# A Security Finding You Fixed

> [!abstract] What they are really asking
> "When a scanner or a reviewer says your service is vulnerable, do you understand the finding, fix the cause, and stop it coming back?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: "I upgraded the library." Say what the finding was, where the vulnerable code actually came from, what options you had, and how you verified the fix.)

## What they are really assessing
Security as engineering rather than box-ticking: you can explain the finding, you fixed it at the right layer, you verified it, and you improved the process that found it. Bonus signal: you removed things instead of patching them.

## Best stories
- [[Security Remediation Waves]] — the Tomcat finding on the inventory manager, and scanning in every pipeline.
- [[Building Bharat Agent Onboarding from Scratch]] — mobile numbers in URL paths — a design-level finding fixed with versioned APIs.
- [[Dual-Auth System for Inventory Manager]] — internal calls authenticated through the same chain as user calls.

## Answer outline
1. The finding, in one sentence, and where it really came from (15 s).
2. The options: quiet the scanner, patch one jar, or fix where the version is decided (20 s).
3. What I did, and what I removed (20 s).
4. How I verified it (10 s).
5. The process around it (15 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

In April 2025 our image scanner reported a critical vulnerability on our inventory-manager service. It was in Tomcat — which we do not depend on directly; it arrives as the embedded server through Spring Boot.

There were three ways to make the finding go away: suppress it, override that one jar, or fix it where the version is actually decided. I fixed it there: I changed the service's Spring Boot version to 3.3.10, the release whose managed Tomcat did not carry the problem `<confirm the direction — your notes say both "changed" and "downgraded" — and why that version>`. My reasoning was that Spring Boot tests its dependency versions together, and overriding a single transitive jar gives you a combination nobody has tested.

In the same change I removed dependencies we were not using — logback and netty artefacts that were only adding findings — instead of patching them, and took a scan-results file out of the repository. Then I re-ran the scan to confirm the finding had closed, and released through the usual environments.

The wider point is the process. The finding came from the scanner in our build pipeline, not from an audit months later, because the pipelines I maintain scan images, dependencies and secrets on every build. I have since done the same rounds across our other services. What I would change is to do it once, in a shared parent build file, rather than service by service.

## Traps
> [!warning] What a weak answer sounds like
> "We ran the scanner and fixed all the issues." No finding named, no reasoning about the fix. Also weak: suppressing findings without a written reason, or not knowing whether the vulnerable code path was reachable.

## Follow-ups
1. "Was the vulnerability actually exploitable in your service?" — say what you checked; "I did not need to decide, the fix was cheap" is acceptable if true.
2. "Why 3.3.10 specifically?" — know the answer; if it was a downgrade, know what the newer version had brought in.
3. "How do you handle a finding with no fix available?" — a documented, time-boxed exception with a compensating control.
4. "How do you stop secrets getting into a repository?" — secret scanning in the pipeline, secrets in a manager, dummy defaults in config.
5. "Tell me about a security problem you caused." — have the answer ready; see [[A Mistake I Owned]].

## Fintech angle
Tie it to the release gate: in a regulated company an open critical finding can block a release or fail an audit. Finding it in the pull request rather than in the audit is the business value.

## Related
### Themes
- [[Security & Compliance]] · [[Ownership]]
### Other questions
- [[Handling PII and Compliance]]
- [[Regulated-Environment Trade-offs]]
- [[A Time You Improved a Process]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] Was it an upgrade or a downgrade to 3.3.10, and what was the vulnerability identifier?
- [ ] Was the vulnerable path reachable in our service?
- [ ] Open critical and high findings before and after, for one service (`<add metric>`).
- [ ] My example of a finding with no fix available — did I ever file an exception?
