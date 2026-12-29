# YBL SOR deep-dive: verification

Checked 2026-12-29 against local clones, Jira, Confluence, the architecture page and live groundcover data. Report checked: `ybl-sor-deep-dive.md` (not edited).
Tags: **[V]** verified by me from a primary source, **[I]** inferred.
Repo names: `post-onb` = `niyo-bharat/ybl/bharat-ybl-pb-customer-service` (branch head `d3263c5`); `pre-onb` = `niyo-bharat/nsdl/niyo-nsdl-pb-customer-service` (main `60fd89c`, branch `d95aa47`).

**Overall.** The report is mostly accurate. Git counts, dates, the backfill number, PR states and attributions hold. Its honest status line holds with one addition: the background jobs have no scheduler yet. The errors are one wrong test count and several statements that go further than the code does.

---

## 1. WRONG

| # | Claim (report section) | Correct fact | Evidence |
|---|---|---|---|
| W1 | "277 test annotations (98 on `main`)" (4.2) | **271** test methods on the branch (266 `@Test` + 5 `@ParameterizedTest`), **95** on `main`. The 277 and 98 also counted `@TestConfiguration` and `@TestPropertySource`, which are not tests. | [V] `git grep` on `HEAD` and `origin/main` |
| W2 | 15 Dec index drop is the "point of no return" (4.1 table); "old images would try to rebuild the old unique index" (Q3) | The drop is not the point of no return. An old image rebuilds the index successfully while each mobile still has one row. It fails only **once some mobile has rows for two banks**. The point of no return is the first second-bank row, and none is written in prod yet. | [V] `pre-onb` `docs/RUNBOOK.md` "Points of no return"; Plan 1 page section 8: "The point of no return is the first YES Bank write" |

## 2. OVERSTATED

| # | Claim | Problem | Safe wording |
|---|---|---|---|
| O1 | Reconciliation and republish jobs are "Built" (3, 4.2, Q9, Q10) | The job logic and HTTP endpoints exist, but **nothing triggers them**. `JobController.java:13` says a Beanstalk daemon posts to them "from `cron.yaml`". No `cron.yaml` exists on `main`, the onboarding branch or Rakshith's infra branch, and there is no `@Scheduled`. | "I wrote and tested the three jobs; wiring the schedule is part of the deployment work still open." |
| O2 | Stuck wallets "after 24 hours go to operations" (Q10) | They are only written to a log line (`WalletCheckJob.java:57,68`). No ticket, alert or queue. | "After 24 hours they are listed in the logs for operations." |
| O3 | "Required a bank on every lookup" (4.1) | Every lookup by **mobile, email or PAN**, plus filter, bulk and date-range queries. Lookup by `customerId` is deliberately unscoped (`CustomerRepository.findOneByCustomerId`; Plan 1 section 3). | "Every lookup by mobile, email or PAN has to name a bank." |
| O4 | "Coverage gate of 95%" (4.1) | True, but only for named classes and only on local runs. **CI builds with `-DskipTests` and runs no tests** (`bitbucket-pipelines.yml`; FINDINGS F30). The new service's CI runs none either (ADR-0007). | "A 95% line and branch gate on the classes I added or rewrote, enforced in the local build. CI doesn't run tests yet." |
| O5 | "UAT passed 11 Nov" (7) | That run was on `4737489`, which contained the adapter framework removed on 14 Dec. The final code passed UAT on **14 Dec** at `ccc12c1`, the same day it went to prod. | "UAT passed in November, and again on the final code on release day." |
| O6 | "New path live and callers moved" (3) | Live, but the move is partial. In prod on 29 Dec, 11:30 to 14:30 IST: **924** requests on `/bharat-onboarding/cs`, **391** on `/niyo-nsdl/cs` (about 70/30). [I] The rest are probably older agent-app versions. | "Both prefixes are served; about 70% of traffic had moved in a sample I checked." |
| O7 | "Zero-downtime sequence", "without downtime" (4.1, Q3) | The method fits and I found no gap (section 4), but there is no recorded availability measurement. | "Rolled out with no maintenance window, using expand, backfill, contract." |
| O8 | "Idempotent, audited bank calls" (9) | The audit row is written **after** the call returns (`BankCallExecutor.java:89-102`), so a crash mid-call leaves no row. The idempotency key is also stored after. The SDK-session calls are not audited. | "Bank calls with idempotency keys, an audit record per completed call, and recovery for unknown outcomes" |
| O9 | "Unsigned success is treated as unknown", listed under his security work (Q14) | The signature check is in the bank client's `PpiClient`: 474 of 474 lines are Rakshith's by blame. Kunal's service maps the result and lets only a signed `00` decide the wallet (`InstrumentServiceImpl.java:116`). | "The client library rejects unsigned successes; my service treats that as unknown." |
| O10 | "Five personal fields encrypted with KMS" (Q14) | True for `customer_onboarding`. The **account (e-collect) number is stored in plaintext**, and the Kafka event carries mobile, name, account number and kit number unencrypted at field level (`OnboardingEventPublisher.java:66-79`). | Say five fields, then name those two gaps. |
| O11 | "The key handles retries" (Q7) | A **202 "unknown" answer is stored and replayed for 24 hours** (`OnboardingException` is replayable by default; ADR-0016). Retrying a timed-out wallet with the same key never reaches the bank. Recovery needs `/status`, the job, or a new key. | "The same key replays the same answer, including 'unknown'. To move on, the app calls status." |
| O12 | "Same reference makes a resend recognisable" (5) | True for the **wallet** step only. `/customer` and card activation make a new reference per attempt, saved only in the audit row after the call. | Limit the claim to wallet creation. |
| O13 | "Publish flag plus republish job: Kunal" (5) | He built it and wrote the ADR. The flags are in the schema agreed with Rakshith, and the jobs are in the architecture page (D12). | "I implemented it" |
| O14 | AI trailer: "all 131 commits in the new repo" (4.4) | Correct but incomplete. **All 33 BHAR-1048 commits** and 30 of 32 BHAR-1097 commits carry it too. | Expect the AI question about the production work as well. |
| O15 | Resume bullet 1 puts "a YES Bank programme" next to "1.79M production records" (9) | The 1,787,100 rows are existing **NSDL** customers' rows, not YES Bank customers. | See section 5. |

## 3. CONFIRMED

**Programme, status, attribution**

- BHAR-1014 is titled "YBL SOR Migration", status Business Approved. BHAR-1048 is Done; 1097 and 1098 are DEV IN PROGRESS; 1100 is In Backlog. [V]
- No customer has been migrated. Plan 3 is headed "proposal, decisions open"; the migration job is "owner to name". [V]
- Plans 1, 2 and 3 were created by Rakshith D, who is also the named author of the architecture page. Kunal's 18 corrections were accepted (BHAR-1048 comment 621891). [V]
- PRs #2, #108 and weir #253 are open drafts. [V, Bitbucket "my open PRs"]
- PRs #106 and #107 were approved by Rakshith D. [V, merge messages]
- Legacy stub `getYBLRupaySorResponse` makes no bank call and returns success (`customer-service` `CustomerRepositoryService.java:1745-1752`). Blame shows Kunal on two of its lines; that was a reformat (`32391c36b`), not new logic. [V]

**Numbers**

| Claim | Result |
|---|---|
| BHAR-1048: 33 commits, 100% his; 117 files, +3,704/-1,005 | Confirmed. Of the additions, production Java is **+969/-445**, tests +1,896, docs +329, and the rest is mostly build files and file moves. |
| `post-onb`: 131 of 155 commits (85%), Rakshith 23, automated 1 | Confirmed |
| PR #1: 89 files, +5,925/-32. PR #2: 45 commits, 128 files, +8,284/-226 | Confirmed |
| 73 main and 48 test Java files; about 4,400 and 5,900 lines | Confirmed (4,388 and 5,883) |
| PR #108: 32 commits, 57 files, +2,210/-97 | Confirmed |
| `utils` PR #242: 11 commits, all his | Confirmed; two of them are a change and its revert |
| weir PR #253: 5 commits, 18 files, +923/-21 | Confirmed |
| 304 tests on the multi-bank release | Confirmed as documented (Plan 1 page, `3e79e9b`). Not re-run. |

**Production rollout (14 to 15 Dec)**

- Merge times 17:43 and 18:47 IST; backfill result 18:25, matched and modified 1,787,100; index drop 11:44 on 15 Dec. [V, git, DBCR-15662, DBCR-15663]
- The backfill query was `updateMany({partnerBank: null}, {$set: {partnerBank: "NSDL_PB"}})`, which is safe to repeat. [V]
- **Extra evidence the report lacked:** the prod API and worker run image `main-*-60fd89c` today (release 2). [V, groundcover]

**Mechanisms, read in code**

- Release 1 matched `NSDL_PB` or null; release 2 is an exact match (diff `814b7a2..60fd89c`). The guard test exists and works by reflection.
- Wallet: e-collect number and `SENT` saved before the call; status asked first; resend only on `PPI109` with the same reference (`InstrumentServiceImpl.java:76-111`).
- Version claim before each bank call, then one re-read and re-apply if the save loses (`OnboardingGuard.java:68-99`).
- Key bound to path, agent and body; different body gives 409; TTL 24 h (`IdempotencyServiceImpl.java`).
- Event consumer: one conditional write, newer `eventTime` only, success is final (PR #108, `applyBankStatus`).
- weir SIM-binding proof is single use: only one of two parallel requests can delete it.
- Known gaps F14, F16, F17 and the kit event's repeated `eventTime` are as described.

## 4. UNVERIFIABLE

- **Customer impact of the rollout.** The API runs one replica with `maxUnavailable: 0`, and the deployment stayed Available throughout. The only 503s seen were readiness probes. HTTP 500s existed before and after at a similar level (1,701 from 1 to 28 Dec, no step up after 14 Dec). Two agent requests got 500 at 18:26 IST on 14 Dec from a JSON parsing error; I did not trace the cause. [V] This supports "no outage seen", not "zero impact".
- **Prod count of rows with no bank after the backfill** (the runbook wanted 0). No recorded result found.
- **YES Bank start in UAT.** The gateway route was released on 18 Dec, but on 23 Dec the UAT pods failed to start (fixed in `6903494`). I found no start traffic, from partial searches only. Do not say "tested end to end in UAT".
- **The new service on any environment.** No logs under its name from 22 to 29 Dec, and no deploy step on its branch. This agrees with "not deployed".
- PR review comments (Bitbucket refuses repository-level calls from this IP).
- "Management on both sides track it as critical" is the story owner's statement in Jira, not independent evidence.

---

## 5. (a) Safe to say

**Facts and numbers**

- Sole developer of the multi-bank change to a live onboarding service: 33 commits, 2 releases, in production since 14 Dec 2026.
- 1,787,100 existing records backfilled; old unique index removed the next day. The devops bot ran both on his change requests.
- Every lookup by mobile, email or PAN has to name a bank, enforced by the compiler and a guard test.
- New post-onboarding service: 131 of 155 commits. The skeleton is merged; the full agent journey is on a draft PR, not deployed.
- **299 test runs passed, 0 failures** (287 unit, 12 integration) in local reports dated 28 Dec. Use this instead of 277. The integration tests ran on local MongoDB and Kafka.
- Pre-onboarding start endpoint and status listener: draft PR, 32 commits, all his. Local reports show 389 passing test runs on 23 Dec, before the last two commits.
- Hardened the shared bank and inventory clients (`utils` PR #242, merged 28 Dec): no automatic resends, no secrets in logs.

**Resume wording**

- "Extended a live customer-onboarding service from one partner bank to many, rolling out a new data model across 1.79M production records with no maintenance window (expand, backfill, contract)."
- "Building a Java 25 / Spring Boot 4 onboarding service for a bank-as-system-of-record programme (in development): idempotency keys, recovery from unknown bank outcomes, and field-level KMS encryption."

**Status line.** "The multi-bank foundation is in production. The new onboarding service is code-complete for the agent journey on a draft PR, not deployed, and its job schedule is not wired. The customer migration and login cutover are designed, not built."

## 6. (b) Must NOT claim

1. That he migrated the system of record, or any YES Bank customer.
2. That the 1.79M records are YES Bank customers.
3. That the new service is live, launched, deployed, or tested against the bank. The 3 Dec bank UAT journey used a proof-of-concept backend.
4. That he designed the architecture, or built the bank client, its encryption or signature checks, or the gateway.
5. "Zero downtime", "no customer impact" or any uptime figure.
6. "277 tests", or that CI enforces tests or coverage.
7. "Exactly once", "no duplicate wallet possible", or "every bank call is audited".
8. That reconciliation runs. The jobs have no trigger yet.
9. That encryption is proven on DocumentDB, or that all customer data is encrypted.
10. That the old API path is retired.
11. That RBI ordered the migration.

## 7. (c) Weak spots an interviewer would probe

| Question | Honest answer |
|---|---|
| Can two wallets still be opened? | A second request can arrive while the first is still at the bank. It asks for status, may be told "not received", and resends with the same reference. Safety then depends on the bank treating that reference as one request. YES Bank told us on 29 Oct to resend with the same reference; I have not tested it. We accepted this risk instead of adding a lock. |
| What does that recovery rest on? | On `PPI109` meaning "never received". The bank spec PDF we hold doesn't list that code or the status API, so the current version is still to be obtained (his BHAR-1098 comment, item 7). |
| Retry with the same key after a timeout? | It replays "unknown" for 24 hours. The app has to call status. The client contract must say so. |
| The service crashes mid-call? | For a wallet, the reference and `SENT` are already saved, so it can be recovered. For customer creation and card activation the reference is lost, because audit is written after the call. I would write an "attempted" row first. |
| Can an event be lost? | Yes. The republish job covers failed sends only. If pre-onboarding's database write fails, it retries once and drops the event; there is no dead-letter topic. The row stays `IN_PROGRESS` until a later event. The planned status read has no caller yet. |
| Why does the kit event not update pre-onboarding? | It reuses the wallet event's time, so a "newer only" consumer skips it. The inventory consumer must not use that rule. |
| Personal data in Kafka? | Our plan said none. The current event carries mobile, name and account number, and Compliance has to agree before release. The two sides' event definitions have drifted; I would add a contract test. |
| Who runs your tests? | Developers, locally. CI skips them. That is a real gap, and I would fix it before go-live. |
| Final code went through UAT and prod on the same day? | Yes. I removed the framework that morning, re-ran the suite and UAT, then released in two steps. The API behaviour was meant to stay unchanged, and a rollback was a redeploy. |
| Why build a framework and delete it? | On 10 Dec we decided the agent app would never call this service for YES Bank, so nothing would use it. It was removed before the merge and only ever ran in UAT. I would confirm the caller earlier next time. |
| How much was written by AI? | Every commit in both pieces carries a Claude co-author line. Be ready to explain any class unaided, and name decisions you made: the idempotency key kept, no lock field, explicit encryption. |
| Did anything go wrong? | After the release, FINDINGS F39 recorded a prod Kafka consumer (credit freeze) that stops at startup on a missing permission. It was seen on both new worker pods; whether it predates the release is unverified. A Spring Boot 4.2 setting also broke UAT startup on 23 Dec, because no test loads the main config file. |

## 8. Limits of this check

- I did not run any tests; the pass counts come from existing local report files.
- Local clones were last fetched 28 to 29 Dec. Traffic figures cover one 3-hour window.
- The architecture page was read up to section 13 of 19. YES Bank's spec was not read.
