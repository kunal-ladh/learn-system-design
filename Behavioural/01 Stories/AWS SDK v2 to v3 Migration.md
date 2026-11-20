---
title: AWS SDK v2 to v3 Migration
type: story
project: Bharat VAS
period: "Mar 2026 – Apr 2026"
themes: [Migrations & Modernisation]
verified: false
tags: [story, migrations-modernisation]
aliases: [SDK v3 story, BHAR-663 story]
priority: high
status: draft
confidence: 1
last_reviewed:
next_review:
related: ["[[Kafka Consumer Rebalancing Incident]]", "[[Security Remediation Waves]]", "[[Migrations & Modernisation]]"]
summary: "Kunal migrated Bharat VAS from the monolithic AWS SDK v2 to modular @aws-sdk v3 clients (S3, Secrets Manager, presigner), deleted the v2 code paths and an unused Kafka admin, added ESLint/Prettier and fixed the codebase against them, and worked through the Mongoose and build breakages that a major dependency change exposed — six-plus pipeline iterations — in a live service."
created: 2026-11-04
updated: 2026-11-20
---

# AWS SDK v2 to v3 Migration

> [!abstract] Headline result
> I moved the live Bharat VAS service from AWS SDK v2 to the modular v3 clients for S3, Secrets Manager and URL presigning, deleted the v2 files and dead code with them, introduced linting and formatting, and fixed the breakages the dependency change surfaced — Mongoose errors, build failures, and a Dockerfile change that I reverted.

**Map:** [[Stories MOC]] → [[Behavioural Dashboard]]

> [!tip] Lead with
> "A small-sounding migration that is a good test of discipline: replacing AWS SDK v2 with v3 in a production Node service, where the real work was everything the dependency change dragged with it."

## Situation

Bharat VAS (TypeScript, Node 22, Express) used AWS SDK v2 for S3, presigned URLs and Secrets Manager. The older SDK had become a maintenance and security burden: version 2 is a single large package that AWS no longer develops, while version 3 is split into per-service clients. In March 2026 (BHAR-663) the migration ran inside an SDLC-compliance and hardening effort on the same service — an API key on the auth and IAM endpoints, secrets moved to Kubernetes secrets, passwords removed from manifests. `<Confirm what triggered the SDK move itself: a scanner finding, the compliance work, or your own initiative.>`

## Task

I did the whole migration: replacing the clients, removing version 2, the build and pipeline changes, the lint and format baseline, and the release. `<Add who reviewed, and how the S3-dependent flows were tested.>`

## Action

> [!caution] Reconstructed from your commit history
> What was built, when and under which ticket comes from your documents. The reasoning, the alternatives and anything about other people are a first draft: keep what is true, rewrite what is not, then work through **Evidence to confirm**.

1. **Enumerated every AWS call site** (S3 get/put, presigned URL generation, Secrets Manager reads) and replaced each with the v3 modular client and command pattern (`@aws-sdk/client-s3`, `@aws-sdk/client-secrets-manager`, `@aws-sdk/s3-request-presigner`). Rejected alternative: a thin compatibility wrapper around v2 — it would have kept the bundle and the scanner findings.
2. **Deleted the v2 files and dead code in the same change** — including an unused Kafka admin client — so there was no second cleanup PR to forget.
3. **Introduced ESLint and Prettier** and fixed the lint and format issues across the codebase, because the migration touched enough files that a baseline was cheaper now than later.
4. **Fixed what the dependency change broke**: Mongoose errors from updated transitive dependencies and build failures; iterated the Bitbucket pipeline six-plus times to get the build green with the new dependency tree.
5. **Reverted a Dockerfile change that caused issues** rather than pushing through `<what the change was, and what it broke>`. Keeping a runtime change out of a dependency migration is the principle worth stating.
6. **Handled an environment-specific config**: beta should not subscribe to certain ("Leap") topics, so the worker's subscriptions became environment-aware instead of a beta-only hack.
7. **Fixed an error-logging issue** found along the way (the last commit on the ticket, April 2026).

```mermaid
flowchart LR
    enum["Enumerate AWS call sites:<br/>S3, presigner, ASM"] --> rep["Replace with v3<br/>modular clients"]
    rep --> del["Delete v2 files +<br/>unused Kafka admin"]
    del --> lint["Add ESLint / Prettier,<br/>fix codebase"]
    lint --> brk{"Build / Mongoose<br/>errors?"}
    brk -->|"yes"| fix["Fix deps, iterate pipeline"]
    fix --> brk
    brk -->|"no"| roll["UAT → beta → prod"]
    roll --> rev["Revert risky Dockerfile<br/>change"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[AWS SDK v2 to v3 Migration — Action.excalidraw]]
> [[AWS SDK v2 to v3 Migration — Action.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Result

| What | Evidence from the sources |
|---|---|
| Outcome | AWS SDK v2 → v3 migration completed; v2 files deleted; v3's per-service clients replace the single v2 package |
| Baseline | ESLint + Prettier introduced and enforced |
| Stability | Mongoose/build breakages resolved; risky Dockerfile change reverted; error-logging fix |
| Bundle size / image size change | `<add metric>` |
| Scanner findings closed by the migration | `<add metric>` |
| Pipeline iterations | 6+ |

## Reflection

> [!todo] Fill in from memory
> What did the Mongoose error turn out to be? Why did the Dockerfile change cause issues? Was anything broken in production during the roll-out?

Reflections that fit the record, if they match your view: deleting version 2 in the same change was right, because a compatibility layer is how migrations stall; introducing lint and formatting in the same change made the diff larger and the review harder, and a lint-only change first would have been cleaner; and reverting the Dockerfile change kept a runtime change out of a dependency migration — one kind of change per release.

## 30-second version

I migrated the live VAS service from AWS SDK v2 to the modular v3 clients for S3, presigning and Secrets Manager — deleting the v2 code and an unused Kafka admin client in the same change, adding ESLint and Prettier, and working through the Mongoose and build breakages the dependency change exposed. A Dockerfile change in the same work caused issues, and I reverted it rather than push it through.

## 2-minute version

Bharat VAS used AWS SDK v2 for S3, presigned URLs and Secrets Manager. Version 2 is one large package that AWS no longer develops; version 3 is a set of per-service clients. In March 2026 I migrated the service, as part of a wider compliance and hardening effort on it.

I replaced every AWS call site — S3, the presigner, Secrets Manager — with the v3 client and command style, and deleted the v2 files and an unused Kafka admin client in the same change, so there was nothing left to clean up later. Because the change touched so many files I also added ESLint and Prettier and fixed the codebase against them; in hindsight that should have been a change of its own.

The dependency change broke things that had nothing to do with AWS: Mongoose errors from updated dependencies, and build failures. It took six-plus iterations of the pipeline to get it green. A Dockerfile change in the same work caused issues, and I reverted it rather than push it through.

I also made the worker's topic subscriptions environment-aware, so that beta stopped subscribing to topics it should not, and fixed an error-logging problem found along the way.

`<Result: image or bundle size, scanner findings closed.>` The lesson: keep a cosmetic baseline, a dependency migration and a runtime change in three separate releases.

## Follow-up probes

- **"Why v3 — what does modular actually buy?"** → Tree-shakeable clients, smaller bundle and image, maintained SDK, fewer transitive findings; say the measured change — `<add metric>`.
- **"What broke and why?"** → Transitive dependency updates affecting Mongoose; build config; be concrete about one error.
- **"How did you test S3 paths?"** → Statement and document flows in UAT; presigned URL generation verified; say whether unit tests mock the v3 clients.
- **"Why lint in the same change?"** → Honest: pragmatic, but it inflated the diff; would split.
- **"What was your role versus the team's?"** → I did the migration and the pipeline changes; say exactly who reviewed and how the S3-dependent flows were tested.
- **"Why revert the Dockerfile change?"** → It caused issues; know what they were. The principle: one kind of change per release.
- **"Did anything reach production broken?"** → Error-logging issue fixed during rollout; say whether it was customer-visible.

## Questions this story answers

- [[A Migration You Led]]
- [[How You Ensure Code Quality]]
- [[A Time You Improved a Process]]
- [[How You Keep Up With Technology]]

## Evidence to confirm

- [ ] Bundle or image size before vs after
- [ ] Which scanner findings were closed by dropping v2
- [ ] That the Kafka admin client was genuinely unused
- [ ] The concrete Mongoose error and its cause
- [ ] Whether the error-logging issue was customer-visible
- [ ] Dates: Mar–Apr 2026 (BHAR-663)
- [ ] What triggered the SDK migration
- [ ] What the reverted Dockerfile change was and what it broke
- [ ] The reasoning and the rejected alternatives in this note are reconstructions — strike any I did not actually consider or decide

## Related

- Themes: [[Migrations & Modernisation]]
- Stories: [[Kafka Consumer Rebalancing Incident]], [[Security Remediation Waves]], [[Observability Uplift with Datadog and OpenTelemetry]]
- Frameworks: [[Story Selection Matrix]]

## Rehearsal log

| Date | Format | Went well | Fix |
|---|---|---|---|
| | | | |

## Open questions

- [ ] Can I describe the v3 command pattern (`client.send(new PutObjectCommand(...))`) without looking?
- [ ] Is this story strong enough on its own, or better as a supporting example inside a migration answer?
