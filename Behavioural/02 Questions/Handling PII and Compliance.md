---
title: Handling PII and Compliance
type: question
category: Fintech
themes: ["Security & Compliance", "Customer & Business Impact"]
stories: ["[[NSDL Payments Bank Services and S2S Callbacks]]", "[[Background Verification with Face Match and PDF Reports]]", "[[Security Remediation Waves]]", "[[Building Bharat Agent Onboarding from Scratch]]"]
tags: [question, fintech, security-compliance, customer-business-impact]
summary: "The five places personal data leaks — storage, logs, URLs, generated documents, access — and what you did at each: a PII vault, headers out of logs, mobile numbers out of paths, masked PAN, encrypted and signed statement downloads, an officer-only role."
related: ["[[A Compliance Constraint That Changed Your Design]]", "[[Designing for Auditability]]", "[[A Security Finding You Fixed]]", "[[Security & Compliance]]"]
priority: high
status: not-started
confidence: 1
last_reviewed:
next_review:
created: 2026-11-19
updated: 2026-11-19
---

# Handling PII and Compliance

> [!abstract] What they are really asking
> "Do you treat customer data as a liability you are responsible for, and can you show it in code rather than in policy?"

**Map:** [[Questions MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Which story would you use, and what is the trap? (The trap: reciting regulations. Unless you can cite one accurately, talk about what you built and why it protects the customer.)

## What they are really assessing
Practical data-protection instincts: minimise what you collect, keep it in one guarded place, keep it out of logs and URLs, mask it in output, restrict who can see it, and notice when a convenience breaks one of those. They are also checking honesty — everyone has seen a leak; what did you do?

## Best stories
- [[NSDL Payments Bank Services and S2S Callbacks]] — new personal fields stored in the PII vault rather than in the service's own collections.
- [[Background Verification with Face Match and PDF Reports]] — PAN masked in the generated report; an officer permission on search by mobile number.
- [[Security Remediation Waves]] — request headers removed from access logs; KMS-encrypted uploads; secrets out of repositories.
- [[Building Bharat Agent Onboarding from Scratch]] — mobile numbers moved out of URL paths through versioned APIs.
- Also usable: [[Fund Transfers with Limits, OTP and Duplicate Prevention]].

## Answer outline
1. My model: five places it leaks (10 s).
2. Storage: one guarded place (15 s).
3. Logs and URLs (20 s).
4. Generated documents (15 s).
5. Access (10 s).
6. The principle (10 s).

## Sample answer
*Draft built from your commit history and resume — replace anything that is not how it happened.*

I think about personal data by asking where it can leak, and there are five places: where it is stored, logs, URLs, the documents we generate, and who can reach it.

Storage. On the NSDL Payments Bank integration we needed additional personal fields — a father's name, a supervisor's name. They are stored in the company's PII vault under a new schema version and fetched from there when needed `<confirm nothing is duplicated in the service's own database>`. On the Utkarsh platform, Aadhaar tokens went through an encryption integration.

Logs and URLs. On the Utkarsh services I changed the access-log middleware so that request headers are not written to logs. On agent onboarding I moved mobile numbers out of endpoint paths — paths end up in access logs and proxies — and did it with versioned APIs so that older app versions kept working.

Documents. The background-verification report masks the PAN. Account statements are password-protected, uploaded to S3 with KMS encryption, and downloaded through signed URLs rather than public links.

Access. Searching for an agent by mobile number in the verification flow needs a specific background-verification officer permission.

The principle behind all of it: collect less, keep it in one guarded place, and make the safe path the default one, so that protecting the customer does not depend on each engineer remembering to.

## Traps
> [!warning] What a weak answer sounds like
> "We follow all compliance requirements." No mechanism. Or naming a regulation and getting it wrong. Also weak: treating PII as only a storage problem — most real leaks are logs, URLs, exports and test environments.

## Follow-ups
1. "Have you ever leaked something sensitive?" — decide beforehand whether to tell the secrets-in-logs episode; if you do, lead with what you changed. See [[A Mistake I Owned]].
2. "What about non-production environments?" — what data UAT holds, whether OTPs are mocked, who has access; know the real answer.
3. "How do you debug a customer issue without seeing their data?" — correlation IDs and customer identifiers in logs rather than the data itself.
4. "Which fields do you consider PII?" — identity numbers, contact details, address, date of birth, biometrics and photos, account numbers; and combinations.
5. "Right to deletion versus audit retention?" — a real tension; say who decides (compliance) and how design can separate identity from records.

## Related
### Themes
- [[Security & Compliance]] · [[Customer & Business Impact]]
### Other questions
- [[A Compliance Constraint That Changed Your Design]]
- [[Designing for Auditability]]
- [[A Security Finding You Fixed]]

## Rehearsal log
| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions
- [ ] What exactly does the vault hold for NSDL, and does anything personal remain in the service's own database?
- [ ] What data lives in UAT and beta? Real, masked or synthetic?
- [ ] Which regulations applied to this work? Only cite ones I can explain.
- [ ] What does the Mongo client-side encryption dependency in the NSDL service actually encrypt?
