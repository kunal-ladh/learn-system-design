# Verification of `jar-deep-dive.md`

Checked on 2026-12-29 against `dcb-master` `origin/master` = `62dba4e23`, plus `dcb-opb-onboarding`, `dcb-opb-bff`, `dcb-connector`, Jira, the PRD and groundcover. The original report was not edited.

**Tags.** [V] = I checked it in a primary source. [I] = inferred.
**Paths.** Short names (`executor`, `service`, `hist-repo`, `jar-repo`, `adapter`) are the ones the original report defines.

**Overall.** The report is mostly accurate: routes, indexes, commit share, line counts, SHAs and the core mechanisms all hold. The mistakes sit in the spoken interview answers (section 12) and the "Symptom" wording of the stories (section 11). Fix those before the interview.

**Not checked**

- Outcomes of the prod create calls. My query for sample prod `/create` spans was blocked by the session's permission check, so I did not pursue that data another way.
- Whether the tests pass. I counted them; I did not run them.
- Bitbucket PR pages. PR facts come from merge commits.

---

## 1. WRONG

| # | Report says | Correct fact | Evidence |
|---|---|---|---|
| W1 | Q6: jar and bank "can differ for **up to** about an hour" | It is **at least** 1 h. If later rungs also fail it lasts about 9 h, and after the ladder ends it stays until someone fixes it by hand. The report's own section 5.5 has it right; the Q6 answer contradicts it. | `executor:120-126`, `executor:1057-1089`; delays 1 h, 2 h, 6 h in `jar.constants.ts:160-164` [V] |
| W2 | Q4: in a double tap "the loser of the race gets the winner's result" | Usually not. Two first submits both find no row, so both run the OTP check. The OTP is single use, so the second normally gets a **400 at the OTP step** and never reaches the unique index. If it does reach the index, it gets the first row's *current status*, normally PENDING. Money is still not added twice. | `service:818-821`; `libs/domain/otp/src/services/otp.service.ts` `verifyOtp` (atomic `OTP_SENT` to `OTP_VERIFYING` claim); `docs/dcb-jar/jar-api-sequence-diagrams.md:1068` item 4 [V] |
| W3 | Q17: with the bank down, "remove and break create PENDING rows and ride the ladder" | Only if the lien API alone is down. In a full outage a new remove or break fails at the OTP check, which is itself a bank call, before any row is written. Create and add also hit the OTP check before the balance check. | `authorize()` at `service:200, 821, 877, 934`; balance check at `service:231, 829`; bank call inside `verifyOtp` [V] |
| W4 | Section 8: "There are no `.each` ... uses", counted as lines starting `it(` or `test(` | The total 893 is right but the method is not. Plain `it(` lines give **870**; the other **23** are `it.each(` blocks. There are also 2 `describe.each`. No `.skip`, `.only` or `.todo`. Each `.each` block runs several cases, so the executed count is higher than 893. | Recount over the same 35 files [V] |

W4 matters because anyone repeating the described count gets 870 (and 19 SIT, not 21).

---

## 2. OVERSTATED

| # | Report says | Problem | Safe wording |
|---|---|---|---|
| O1 | Section 5.1 step 9: one Mongo transaction covers the jar write and the stamp, for "one operation" | True for add, remove and break. **Create** finalizes with a plain CAS and then marks SUCCESS separately (`commitFixedSet`, `executor` from line 983; `markSuccess` after it). | "For add, remove and break, the jar write and the applied stamp commit in one transaction." |
| O2 | Section 11 "Symptom" lines read like things users hit | Several were found by review, bank probing or reasoning on an **unreleased** branch. The commits carry gap-register labels (N1, N71, N73, N75, N87) and test repros. | "While reviewing the design I found that two devices adding the same amount could..." |
| O3 | Story 9: "A customer with Rs 10,000 available and a Rs 50,000 jar saw -40,000" | `be16b84b` gives this as an example and an exact test repro. That branch never reached master in the old repo, so there was no such prod customer. | "A user with 10,000 available and a 50,000 jar would have seen -40,000. I caught it before release." |
| O4 | Story 2: "an operation retried for about 9 hours and then failed" | `24519480` describes the code path and a UAT probe of `ER055`. I found no record of a specific operation doing this. | "It would have retried for about 9 hours and then reported failure for money that had moved." |
| O5 | Story 4: "a refactor lost a `+ 1`" | True, but the refactor was his own (`9e6e2483`, 28 Jul). An interviewer will ask. | "I introduced it in my own refactor, and my tests hid it because they injected the rung." |
| O6 | Section 5.2: replay of SUCCESS "returns the stored result" | It returns the row's status with the jar **as it is now**, and `estimated_coins: 0`. It is not the original response. | "Returns the original transaction's outcome with no new bank call." |
| O7 | Q14: "ownership filter on every query" | User-facing reads are owner-scoped (`findByIdForUser`; transaction status compares the owner at `service:506`). The executor and jobs use `findById` with no user filter (`executor:193` and others). | "Every user-facing route is owner-scoped. Background work takes the owner from the ledger row." |
| O8 | Q14: "masked accounts in logs" | Account numbers are masked, but the bank customer ID (CIF) is logged in clear on 4 executor error lines, on purpose for support. | "Account numbers are masked. The CIF appears in a few reconciliation error logs." |
| O9 | Section 5.6: re-sending an absolute total is "safe in effect"; Q10: "harmless" | True only while no newer operation has settled. The code comments call the stronger claim false. Q10 does give the caveat, so keep it attached. | "Safe to repeat until a newer operation has moved the balance, which is why an applied row never calls the bank again." |
| O10 | Q19: "500 for everyone ... diagnosed, rewritten and merged the same day" | Supported, but this was a bug in his own feature on its enablement day, on a restricted rollout. | "The homepage I had just switched on returned 500. I merged a fix to master about five hours after the enabling merge." |
| O11 | Section 0: "switched on in the prod manifests on 22 Dec" | PR #923 merged to `uat-integration` on **21 Dec**. The flag reached master on 22 Dec, 07:42 UTC (#927). Deploy completion time is not verified. | "Reached master on 22 Dec." |
| O12 | Section 9: "99.8% of surviving lines" | Correct, but 13,508 of the 23,187 `.ts` lines are tests, and every one of his 94 commits has a Claude co-author trailer. | "I authored 94 of the 97 commits on the Jar paths." Avoid quoting lines of code. |

---

## 3. CONFIRMED

**Numbers and history [V]**

| Claim | Result |
|---|---|
| 14 routes: 9 GET, 4 POST, 1 PATCH | Confirmed from the decorators, `jar.controller.ts:57-317` |
| All four POSTs return HTTP 200 | Confirmed, `@HttpCode(HttpStatus.OK)` on each |
| 12 indexes, 4 unique | Confirmed: 4 on `jar`, 6 on `jar_history`, 2 on `jar_reminder` |
| 893 test blocks in 35 files; 872 unit and 21 SIT | Total confirmed, method wrong (W4) |
| 13,508 test lines; 9,679 source lines in 47 files | Confirmed |
| 94 of 97 commits; Umang 2, Lokesh 1 | Confirmed for files that exist today. A wider match that includes deleted Jar files gives him 102 |
| Blame 23,139 / 40 / 9 | Confirmed |
| All 94 commits carry a Claude trailer | Confirmed, 94 of 94 |
| Legacy branch: 667 cases in 20 files | Confirmed |
| Legacy branch: 114 commits by him | Confirmed on `GO-39350-jar-service`; the `-ONB` branch gives 115. All refs: 229, double counted |
| BFF 13 commits; transaction repo 0 | Confirmed |
| Seven Jar PRs: #555, #857, #871, #923, #928, #934, #939 | Confirmed as merge commits. He also merged the promotions #927, #935 and #941 |
| Connector PRs #101, #102, #103 | Confirmed, merged 1, 2 and 6 Jul to `development`, that repo's default branch |
| `4715d286` +188 / -1,094 | Confirmed |
| Unmerged `jar-simplify`: 18 commits, +3,019 / -5,934 | Confirmed |
| Executor is 1,393 lines | Confirmed |
| All SHAs in the timeline | Exist, authored by him unless the report says otherwise, with matching dates |

**Mechanisms [V]**

| Claim | Where confirmed |
|---|---|
| Unique partial index on user plus client reference is the idempotency guarantee | `jar-history.schema.ts:163-166`; duplicate-key handling in `createPendingOrReplay` |
| Reused key for a different operation gives 409 | `service` `assertSameOperation` |
| Replay lookup runs before the OTP check | `service:818-821`; `5968e3cb3` |
| Strict version reverted the same day | `6a40dcec1` 16:00, `6b7423012` 16:07 IST, so 7 minutes apart |
| PENDING replays capped at 3, counted atomically | `hist-repo` `incrementClientReplayCount` |
| Version CAS, one attempt for add and remove | `jar-repo:228-239`; `executor:314-331` |
| Row lease of 410 s; reclaim at 440 s | `jar.constants.ts:207`; `jar-retry.consumer.ts` |
| Bank first, then database | `executor:308`, then `:331` |
| Lien read-back accepts only an exact match | `executor:686-706` |
| Retry at 1 h, 2 h, 6 h, then FAILED plus a divergence check | `jar.constants.ts:160-164`; `executor:1057-1089` |
| LienID saved before the finalize write | `executor:830` |
| Break re-committed in process, up to 3 tries | `executor:342-369`, `:961-981` |
| Crash between ZREM and XADD loses a retry | `delayed-publish-poller.service.ts`. A plain XADD *error* is re-queued; only a crash, or a failed re-queue, loses it |
| Delayed poller is enabled in prod config | `.kube/kube-dcb-worker.yml:324` |
| Cron times 00:30, 03:00, 09:00 IST | UTC constants in the three cron files |
| Stale-PENDING job only alerts | `jar-stale-pending.cron.ts` |
| Idempotency lookup lacks the `$type` condition | `hist-repo:67-73`. The full-scan result is from a local explain in `.scratch/jar-query-optimization/PLAN.md` |
| No automated reconciliation; no audit events | Confirmed by absence in code, and by the repo docs |
| Not his: outbox, delayed poller, OTP service | Confirmed. He has no commits in `libs/shared/redis` or `libs/domain/otp` |

**Status [V]**

| Claim | Result |
|---|---|
| On master, flag `true` in three prod manifests | Confirmed |
| Jar never reached master in the two old repos | Confirmed |
| "Was working in production" before the port is unsupported | Confirmed, and the same plan contradicts itself: another line says the Jar collections "do not exist in production yet" |
| Prod is serving Jar requests | Confirmed. A sampled estimate for 22-29 Dec shows about 800 homepage 200s and about 100 403s, close to the report's figures |
| No release tags | Confirmed |
| Deploy on merge to master | The pipeline says so in text. I did not see a deployment record |
| QA status | Confirmed: GO-50457 and GO-39350 "Ready for QA - Prod"; GO-39349 "Product Review In progress". No comment gives a prod result |
| Rs 100 Cr target in 6 months | Confirmed in the PRD, as a target |

---

## 4. UNVERIFIABLE

| Claim | Why |
|---|---|
| About 9 prod creates on 24 Dec | Not re-checked (see "Not checked"). The report itself says outcomes are unknown |
| About 90 homepage 500s on 22 Dec | Not in my sample. `33f0c3a8c` does state that every prod homepage call returned 500 |
| Outcome and cause of the "prod jar lien failure" | Named only in the local `docs/FINDINGS.md` F1. No resolution found |
| 12 indexes Ready in prod Atlas | Stated in the HLD; not re-checked |
| SIT "21/21 green, three runs" | Stated in the migration plan for 5 Oct. The HLD still lists running the SIT suites as an open item |
| Rollout is a closed user group | Only a local note says so |
| Alerts wired to log tokens; loyalty campaigns set up in prod | No evidence either way |
| About 95-100 requests per second under k6 | No artefact. Do not use |

---

## 5. Gap the report missed

**A create can end FAILED while the bank still holds the money.** If the lien is placed but the jar write loses all 3 CAS attempts, the row is marked `DB_WRITE_FAILED_AFTER_LIEN` with no retry, and only a `LIEN_JAR_LAG` log line remains (`executor`, the `if (!committed)` branch in `executeCreate`) [V]. It is unlikely, because a new jar has few competing writers [I].

---

## (a) Safe to say

1. I designed and built the backend for a goal-savings feature on bank liens: 14 REST endpoints, 3 MongoDB collections, 3 scheduled jobs and 2 stream consumers.
2. I authored 94 of the 97 commits on the Jar code in the monorepo, across seven merged Jar PRs reviewed by teammates.
3. Money operations are idempotent through a client reference and a unique index, so a repeated request does not apply twice.
4. Concurrent writes are controlled by a version check on the jar, plus a lease on the transaction row.
5. For add, remove and break, the jar update and the applied marker commit in one MongoDB transaction.
6. An unclear bank answer is treated as unknown. The code reads the lien back, then retries at 1, 2 and 6 hours.
7. I moved the feature from two services into the NestJS monorepo and replaced Kafka retries with Redis streams.
8. The suite has 893 test blocks in 35 files, 21 of them integration tests.
9. It was merged switched off on 2 Dec 2026 and enabled in prod config on 22 Dec for app 5.1.1 and later. Prod QA is still open.
10. On enablement day the homepage failed because `$facet` is not supported under automatic field encryption. I merged the fix to master about five hours after the enabling merge.

**Resume line that holds up:** "Built the backend for a lien-backed savings-goal feature (14 APIs, NestJS, MongoDB, Redis Streams) with idempotent money operations, optimistic concurrency and bank-verified retries; enabled in production behind a version gate in Dec 2026."

## (b) Must NOT claim

- "Launched to customers", or any user count, jar count, rupee amount or revenue effect.
- That money operations are proven in prod, or that the 24 Dec creates succeeded.
- The Rs 100 Cr, Rs 820 Cr or 441,978 figures as his impact. They are the PRD's target and context.
- "Exactly once", "the jar and bank never disagree", or "they differ for at most an hour".
- "A double tap returns the same result to both requests."
- Automated reconciliation, an audit trail, or alerting that pages someone.
- That CI runs the tests, any Jar coverage figure, or that he ran all 893 tests recently.
- Any load-test or throughput number.
- That the design-review bugs in stories 1, 2, 3 and 9 hit real customers.
- That Jar ran in production on the old services.
- Ownership of the outbox, delayed-publish poller, OTP service or mobile app.
- Sole unaided authorship. Every one of the 94 commits records Claude as co-author.

## (c) Weak spots an interviewer will probe

| Question | Honest answer |
|---|---|
| Is it live? | "It is enabled in prod behind an app-version gate, and prod QA is still open. I don't have adoption numbers." |
| What happened on 24 Dec? | **Kunal must find this out first.** The only record is a note about a prod lien failure. Do not guess at a cause. |
| Two devices add at once. Are the figures ever wrong? | "Yes. The loser has already moved the bank, so they differ for at least an hour until its retry. If all retries fail, a person fixes it. A per-jar lock or a faster first retry would shrink that." |
| Why is the first retry an hour later? | "It matched the existing retry pattern. For a lost version check, a retry within seconds would be better." The code says only "same way as other apis" [V]; the improvement is a suggestion, not something built. |
| Real double tap? | "The money applies once. The second request usually gets an OTP error, because the OTP is single use. The unique index is the final guard." |
| Bank fully down? | "New operations fail at the OTP step, so nothing is written. If only the lien API is down, operations stay PENDING and retry." |
| Can you lose a retry? | "Yes, if the worker dies between two Redis commands. A daily alert finds the row; nothing repairs it automatically. I accepted that when moving off Kafka." |
| Does your idempotency lookup scale? | "Not yet. A local explain showed a full scan, because the partial index needs a type condition in the filter. The one-line fix is planned, not merged." |
| 893 tests, so why did prod break on day one? | "The tests did not run against an encrypted connection like prod's. I would add a prod-like encryption test." |
| Do tests gate merges? | "Only through a local pre-push hook. The pipeline builds and deploys but does not run them." |
| How much did AI write? | "I used Claude throughout, and it is in the commit trailers. I made the design calls." Be ready to explain bank-first, the applied marker and the reverted OTP change without notes. |
