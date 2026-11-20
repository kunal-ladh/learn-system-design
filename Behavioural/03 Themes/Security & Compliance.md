---
title: Security & Compliance
type: theme
tags: [theme, security-compliance]
aliases: [Security, Compliance, Regulated engineering, Data protection]
summary: "Building so that the safe, evidenced path is the default — fail-closed gates, least data in one guarded place, approvals that are their own record, findings fixed at the cause; six real stories and three lapses to be ready to discuss."
related: ["[[Technical Trade-offs]]", "[[Reliability & Incidents]]", "[[Customer & Business Impact]]", "[[Story Selection Matrix]]"]
created: 2026-11-20
updated: 2026-11-20
---

# Security & Compliance

> [!abstract] In one sentence
> Security and compliance work is building systems in which the safe, evidenced path is the default one — and noticing when a convenience breaks that.

**Map:** [[Themes MOC]] → [[Behavioural Dashboard]]

> [!question] Predict before you read
> Name one control you built that fails closed, and one shortcut you took that went around a control. A fintech interviewer wants both.

## What it means at SDE-2

| Level | What this theme looks like |
|---|---|
| SDE-1 | Follows the security checklist; fixes findings when told. |
| SDE-2 | Designs controls into features — authentication, authorisation, audit, data handling — fixes findings at the cause, and understands the intent behind a rule. |
| Senior | Shapes the security model across services; works with compliance and auditors directly. |

## What interviewers listen for
- Defaults that deny: a gate that starts closed, a role that must be granted.
- Data minimised and kept in one guarded place; out of logs and URLs.
- Evidence produced by the mechanism itself.
- A finding understood and fixed where the cause is.
- Controls made cheap, so that people use them.
- A lapse of your own, told without flinching.

```mermaid
flowchart LR
    t0["Security and<br/>compliance"] --> s1["Deny by<br/>default"]
    t0 --> s2["Least data, one<br/>guarded place"]
    t0 --> s3["Evidence by<br/>construction"]
    t0 --> s4["Fix the cause,<br/>not the scanner"]
    t0 --> s5["Know your own<br/>lapses"]
    s1 --> e1["Verification flags<br/>start as false"]
    s2 --> e2["PII vault; masked PAN;<br/>numbers out of URLs"]
    s3 --> e3["Maker-checker: the approval<br/>is the record"]
    s4 --> e4["Critical Tomcat finding fixed<br/>by the framework version"]
    s5 --> e5["A bypass left in; secrets logged;<br/>a hard-coded value"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Security & Compliance — What interviewers listen for.excalidraw]]
> [[Security & Compliance — What interviewers listen for.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Your evidence

> [!success] Coverage: strong
> Six real stories across authentication, data protection, approvals and remediation. Decide in advance how you will talk about the three lapses in the diagram — a fintech interviewer will ask for one.

- [[Background Verification with Face Match and PDF Reports]] — a gate that fails closed, a masked PAN, and evidence that is generated rather than typed.
- [[Configurable Risk Engine with Maker-Checker]] — no risk rule changes without a second person's approval.
- [[Dual-Auth System for Inventory Manager]] — internal calls authenticated like user calls, with the caller's identity carried downstream.
- [[Fund Transfers with Limits, OTP and Duplicate Prevention]] — OTP authorisation, a limit enforced on the server, and a cooldown for new payees.
- [[NSDL Payments Bank Services and S2S Callbacks]] — an IP-allow-listed callback with logged requests, personal fields in a vault, keys in a secrets manager.
- [[Security Remediation Waves]] — scans in every pipeline, secrets out of repositories, findings fixed at the cause.

Also touches this theme (not tagged with it):
- [[Building Bharat Agent Onboarding from Scratch]] — mobile numbers moved out of URL paths through versioned APIs.
- [[Template-Based SMS Notification System]] — every message tied to an approved template ID.

## Questions that probe it
- **Fintech:** [[A Compliance Constraint That Changed Your Design]] · [[A Security Finding You Fixed]] · [[Approaching Reconciliation]] · [[Designing for Auditability]] · [[Handling PII and Compliance]] · [[Idempotency in Payments]] · [[Money-Movement Correctness]] · [[Regulated-Environment Trade-offs]]

## Phrases that signal maturity
- "Both flags start as false, so nothing has to remember to block it."
- "The approval is the record, not a log beside it."
- "I fixed it where the version is decided rather than overriding one jar."
- "Paths end up in logs and proxies, so the number had to leave the path."
- "That was my lapse, and what I changed is…"
- "Accept the control, then engineer its cost down."

## Anti-patterns
> [!warning] What loses points
> - "We follow all compliance requirements."
> - Naming a regulation you cannot explain.
> - Treating compliance as an obstacle you got around.
> - Suppressing scanner findings without a written reason.
> - Pretending you have never made a security mistake.

## Gaps to close
- [ ] How is the bank callback authenticated beyond the IP allow-list?
- [ ] The Tomcat fix: upgrade or downgrade to 3.3.10, and the vulnerability's identifier.
- [ ] How far did the face-match bypass travel? Were the logged secrets rotated? Who agreed to the hard-coded value?
- [ ] Which rules were the bank's, the regulator's, or internal — one accurate sentence each.

## Related
### Neighbouring themes
- [[Technical Trade-offs]] · [[Reliability & Incidents]] · [[Customer & Business Impact]]
### Frameworks
- [[Red Flags to Avoid]] · [[Follow-up Probes and How to Handle Them]] · [[Story Selection Matrix]]
