---
title: Background Verification with Face Match and PDF Reports
type: story
project: Bharat Agent Onboarding
period: "Dec 2024 – Feb 2025"
themes: [Security & Compliance, Customer & Business Impact, Technical Trade-offs]
verified: false
tags: [story, security-compliance, customer-business-impact, technical-trade-offs]
aliases: [BGV story, Digio face match story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Building Bharat Agent Onboarding from Scratch]]", "[[Security & Compliance]]", "[[Customer & Business Impact]]", "[[Technical Trade-offs]]"]
summary: "Kunal built the end-to-end background-verification (BGV) flow for NSDL PB agents — document collection, Digio face match, officer selfie and shop photos, a PDFBox report generated from HTML templates with PAN masked, and a dedicated BGV-officer role — so that no agent could onboard customers until verified."
created: 2026-11-04
updated: 2026-11-20
---

# Background Verification with Face Match and PDF Reports

> [!abstract] Headline result
> I delivered the complete BGV workflow — documents → Digio face match → officer field capture → generated PDF report with PII masking → `isBackgroundVerified` gate — in roughly three months, so that an agent cannot onboard customers until a BGV officer has a verifiable report on file.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "The feature where compliance and engineering met most directly was background verification for field agents: a face match, a field visit, and a PDF report an auditor can open — and a flag that blocks customer onboarding until it exists."

## Situation

In an agent-led model the agent deals with customers directly, so each agent is background-verified before being allowed to onboard anyone `<confirm whose requirement this was: the bank's, a regulator's or Niyo's>`. When this work started (BHAR-148, December 2024) the agent-onboarding service had login, invite, risk assessment and IAM provisioning. What it needed was a face match through Digio, document storage in S3, a report generated from HTML with PDFBox, and APIs for the back-office where verification officers work.

## Task

I built the whole flow in the service — about fifty commits between December 2024 and February 2025: the steps, the report and its masking rule, the officer permission, and the flags that gate what an agent may do. `<Add who decided what the report must contain, and who built the officers' screens.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Built the flow end to end** — document collection, face match, report generation — with activity logging throughout.
2. **Integrated Digio's face-match API** for identity verification. A null-pointer exception in this flow came from the face-match score arriving as a string instead of a number (BHAR-148); I fixed the handling, and later added a check before report generation (BHAR-200).
3. **Checked that documents exist in S3 before processing them**, with a `checkFileExistsForS3Key` utility.
4. **Generated the report from an HTML template** with dynamic fields — the agent's photos, the verification status, the face-match score, Verified and Unverified labels — converted to PDF with PDFBox. A template keeps layout and wording out of drawing code.
5. **Masked the PAN in the report**, added the officer's selfie to the PDF (BHAR-202), and built APIs to capture shop photographs for the field verification.
6. **Restricted access** with a `BHARAT_BGV_OFFICER` permission on search by mobile number.
7. **Gated the outcome with two flags** — `isBackgroundVerified` and `isCustomerOnboardingAllowed` (BHAR-41, BHAR-175) — initialised to false for new agents and exposed through the back-office and app APIs.
8. **Moved report generation into a dedicated `BgvService`.**
9. **Reverted a Digio bypass that had been left in from UAT testing** (BHAR-175) `<know how far it had travelled before it was reverted>`.

```mermaid
flowchart TD
    docs["Documents collected,<br/>stored in S3"] --> chk["Check the files exist"]
    chk --> face["Digio face match:<br/>score saved"]
    face --> rep["Report from an HTML template:<br/>photos, score, officer selfie,<br/>PAN masked, PDF by PDFBox"]
    rep --> flags["Flags: background verified,<br/>customer onboarding allowed"]
    flags --> ok["Agent may<br/>onboard customers"]
    face --> log["Activity log<br/>at every step"]
    rep --> log
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Background Verification with Face Match and PDF Reports — Action.excalidraw]]
> [[Background Verification with Face Match and PDF Reports — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Delivered | End-to-end BGV: documents, face match, officer capture, PDF report, RBAC, flags, activity log (~50+ commits, Dec 2024 – Feb 2025) |
| Compliance posture | PAN masked in reports; officer permission on search by mobile; `isCustomerOnboardingAllowed` gate |
| Reliability fixes | Face-match score type bug fixed; S3 existence check added; a Digio bypass left in from UAT testing reverted |
| Agents verified through the flow | `<add metric>` |
| Time from invite to verified | `<add metric>` |
| Audit findings on the report | `<add metric>` |

## Reflection

> [!todo] Fill in from memory
> Did the report's wording or layout change after launch, and what did a change cost? Has the report been used in an audit or a dispute? How far did the UAT bypass travel, and who noticed it?

Two lessons the record supports. A partner's response is untrusted input: the score that arrived as a string caused a null-pointer exception, and defensive parsing from the first day would have prevented it. And a test shortcut in compliance code needs an owner and an expiry — a bypass added for UAT was still there later and had to be reverted.

## 30-second version

I built the background-verification flow for NSDL Payments Bank agents: documents in S3, a Digio face match, and a PDF report generated from an HTML template with the PAN masked and the verifying officer's selfie included. An officer permission controls access, and two flags that start as false gate customer onboarding until verification is done. The lesson was to treat a partner's response as untrusted, after a score arrived as a string and broke the flow.

## 2-minute version

Agents in our NSDL Payments Bank model deal with customers directly, so each one is background-verified before being allowed to onboard anyone. Between December 2024 and February 2025 I built that flow inside the agent-onboarding service.

It runs from document collection, through a face match, to a generated report, with an activity-log entry at each step. The face match goes through Digio; I save the score — and I fixed a null-pointer exception that came from the score arriving as a string where the code expected a number. Before any processing, a utility checks that the document actually exists in S3.

The report is an HTML template with dynamic fields — the agent's photos, the status, the score — converted to PDF with PDFBox, so layout and wording are not drawing code. The PAN is masked in it. I later added the verifying officer's selfie to the PDF, and APIs to capture photographs of the shop.

Access is restricted by an officer permission. The outcome is two flags — background verified, and customer onboarding allowed — that start as false for every new agent, so the default is that an unverified agent cannot onboard customers.

One thing I had to fix: a Digio bypass added for UAT testing had been left in, and I reverted it `<how far it had travelled>`.

`<Result: agents verified, time from invite to verified.>` What I would do differently is to distrust the partner's schema from the first line of the integration.

## Follow-up probes

- **"Why not store the report fields and render on demand?"** → Know the real reason a stored PDF was wanted; the usual argument is an unchanging artefact that a reviewer can open. Say which fields are also saved on the agent record.
- **"What is a face-match threshold and who set it?"** → Be ready with the threshold and whether it was Digio's default or product's choice: `<add metric>`.
- **"How is PAN masked and where else does PAN appear unmasked?"** → Masked in the report; say where the raw value lives (PII Vault / agent document) and who can read it.
- **"What happens if Digio is down?"** → Say what the code does today — the error raised, what is logged, whether the agent simply stays unverified — and whether you would add a retry.
- **"How did you test the PDF?"** → Say how it was actually checked and by whom; name the gap if there was no automated comparison.
- **"What was your role versus the team's?"** → I built the flow in the service. Say exactly who built the officers' screens and who decided the report's content.
- **"What did the Digio bypass teach you?"** → A test shortcut in compliance code needs an owner and an expiry. Know how far it travelled before you tell this.

## Questions this story answers

- [[Handling PII and Compliance]]
- [[Designing for Auditability]]
- [[A Compliance Constraint That Changed Your Design]]
- [[Working With a Banking Partner API]]
- [[A Project You Are Most Proud Of]]
- [[Simplifying Something Complex]]
- [[A Time You Failed]]
- [[The Hardest Bug You Debugged]]

## Evidence to confirm

- [ ] ~50+ commits across BHAR-148 / BHAR-175 / BHAR-202 between Dec 2024 and Feb 2025
- [ ] Face-match threshold value and who defined it
- [ ] Whether the report is stored in S3 and for how long (retention)
- [ ] Number of agents verified and the median time from invite to verified
- [ ] That the Digio bypass was reverted before any prod deploy (not after)
- [ ] Which roles besides `BHARAT_BGV_OFFICER` can view BGV status
- [ ] Whose requirement background verification was, in one accurate sentence
- [ ] How far the UAT Digio bypass travelled (branch, UAT, beta, production) and who noticed
- [ ] Which other endpoints the officer permission guards
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Security & Compliance]], [[Customer & Business Impact]], [[Technical Trade-offs]]
- Stories: [[Building Bharat Agent Onboarding from Scratch]], [[Configurable Risk Engine with Maker-Checker]], [[Account Opening Form PDF Pipeline]]
- Frameworks: [[STAR Method for SDE-2]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Do I know the regulatory source of the BGV requirement (RBI BC guidelines vs NSDL internal policy)?
- [ ] Could I sketch the data model of the agent document's BGV section on a whiteboard?
