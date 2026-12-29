# DCB Savings Jar backend: deep dive

Evidence date: 2026-12-29. Code read at `dcb-master` `origin/master` = `62dba4e23`.

**Tags.** [V] = I read it in code, git, Jira or prod telemetry. [V-doc] = a repo document or commit message says so; I did not re-prove it. [I] = inferred.

**Path shorthand** (all in `/Users/kunal.ladhani/Developer/niyo-global/dcb-master`):

| Short name | Path |
|---|---|
| `executor` | `libs/domain/customer/src/services/jar/jar-money-op.executor.ts` |
| `service` | `libs/domain/customer/src/services/jar/jar.service.ts` |
| `lien-client` | `libs/domain/customer/src/services/jar/jar-lien.client.ts` |
| `retry-svc` | `libs/domain/customer/src/services/jar/jar-lien-retry.service.ts` |
| `jar-repo` / `hist-repo` | `libs/domain/customer/src/repositories/jar/jar.repository.ts` / `jar-history.repository.ts` |
| `jar.schema`, `jar-history.schema`, `jar-reminder.schema` | `libs/domain/customer/src/schemas/*.ts` |
| `constants` | `libs/domain/customer/src/constants/jar.constants.ts` |
| `controller` / `adapter` / `guard` | `apps/savings-account-api/src/modules/jar/{jar.controller.ts, adapters/jar.adapter.ts, guards/jar-enabled.guard.ts}` |

---

## 0. Read this first: what to say and what not to say

| Topic | Safe statement | Do not say |
|---|---|---|
| Status | "Merged to master and switched on in the prod manifests on 22 Dec 2026, gated to app 5.1.1+. Prod is serving Jar traffic. Prod QA is still open." | "Fully launched", "used by N customers", any adoption or rupee figure |
| Money in prod | "Create calls reached prod on 24 Dec." | "Money operations are proven in prod." A finding from the same day refers to a "prod jar lien failure", and I found no evidence of how it ended |
| Tests | "893 test cases across 35 files, counted statically" | A Jar-specific coverage %. None is recorded |
| Business numbers | "The PRD targets Rs 100 Cr of lien in 6 months" | Presenting a target as a result |
| Reconciliation | "Detection and alert logs exist; there is no automated reconciliation job" | "We reconcile with the bank daily" |
| Concurrency | "Version CAS on the jar, plus a lease on the ledger row" | "The jar can never disagree with the bank." The code says that is false (`executor:120-126`) |
| AI use | Be ready for it: all 94 of his Jar commits on master carry a `Co-Authored-By: Claude` trailer [V]. Own the decisions, and be able to defend each one without notes | Denying or skipping over it |

**Repo documents that are now out of date.** `docs/dcb-jar/JAR-HLD.md:6` still says "built and reviewed, not live", and its line references have drifted. The migration plan (section 15) says Jar "was working in production" before the port. I found no support for that: Jar code never reached `origin/master` in `dcb-opb-onboarding` or `dcb-opb-bff` [V].

---

## 1. Problem and product in five lines

1. DCB savings customers had no way to set money aside for a goal, so it was spent or moved to other apps (GO-39349) [V].
2. A Jar is a named goal with a target amount, a target date and a weekly or monthly reminder. Users can add, remove, edit or break it.
3. The money never leaves the savings account. It is held there by a bank **lien**, keeps earning interest and cannot be spent.
4. Milestones (created, 50%, 100%) are announced to the loyalty engine, which decides the Niyo Coins.
5. Business reason: keep balances in the account. The ticket cites a Rs 820 Cr book and about 441,978 account holders, with Niyo earning 1.5% a year [V, from GO-39349; product's figures, not his results].

**What a lien is.** A hold the bank places on part of an account balance. The balance still belongs to the customer; the held part is not available to spend.

**Why a lien and not a transfer:**

- No second account or pooled wallet, and no money movement to reverse. A failed operation leaves a wrong hold, not lost money [I].
- Interest continues on the full balance [V, GO-39349].
- The bank stays the system of record for the held amount. Niyo stores the goal, schedule and ledger.
- Cost: correctness depends on a slow external API with ambiguous error codes. That is where most of the engineering went.

---

## 2. Architecture

```
App -> Kong (JWT) -> savings-account-api
        JarEnabledGuard -> AppAuthGuard -> JarController -> JAR_PORT -> JarAdapter (CIF, account status, OTP)
                                                                            |
                                              libs/domain/customer: JarService -> JarMoneyOpExecutor
                                                                            |
                    +-----------------------+-----------------------+-------+----------------+
                    v                       v                       v                        v
              JarLienClient             MongoDB             Redis delayed ZSET         Outbox -> SSE
              -> DCB lien scripts       jar, jar_history,   -> dcb:stream:jar:retry    Leap loyalty stream
              BalanceEnquiry -> DCB     jar_reminder        -> worker -> same executor
```

**Services involved [V]**

| Service | Role |
|---|---|
| `savings-account-api` | The 14 HTTP routes |
| `worker` | 3 crons and 2 Jar stream consumers, plus the Jar branch of the loyalty webhook consumer |
| `customer-api` | Reads the Jar total for the home balance tile (`apps/customer-api/src/modules/balance-check/adapters/balance-check.adapter.ts:225-260`) |
| `libs/domain/customer` | All domain logic, shared by the three apps |
| `libs/connector` | DCB bank client |

**History of the layout.** The first version was split across `dcb-opb-bff` (proxy and OTP), `dcb-opb-onboarding` (logic, Kafka retries) and `dcb-connector` (bank library). It was ported into the monorepo from 30 Sep 2026. The BFF hop collapsed into the adapter, and Kafka was replaced by Redis streams.

**Synchronous:** OTP check, balance enquiry, lien mark/modify/status, the transaction write, and the coin *estimate* (HTTP, capped at 3 s, `JAR_COIN_ESTIMATE_TIMEOUT_MS`).
**Asynchronous:** retries, coin *award* (Redis stream), SSE notifications (outbox), reminders, missed-installment scan.

**Bank APIs called [V]**

| Purpose | Bank operation | Where |
|---|---|---|
| Place a lien | `ESB_SCC_LIENMARKING_SCRIPTS_FIS` | `lien-client` `markLien` |
| Change or close a lien | `ESB_SCC_LIENMODIFY_SCRIPTS_FIS` | `lien-client` `modifyLien` |
| Read a lien | `ESB_SCC_GETLIENSTATUS_SCRIPTS_FIS` | `lien-client` `getLienStatus` |
| Available balance | balance inquiry (`balinq`) | `service:1129` |
| OTP verify | through `OtpService` | `adapter` `verifyOtp` |

Script names: `libs/connector/src/services/dcb-scc/lien/lien.service.ts` constructor. Payloads are encrypted by the connector.

**Background jobs [V]**

| Job | When (IST) | What |
|---|---|---|
| `JarMissedInstallmentCron` | 00:30 | Records missed periods and advances the schedule |
| `JarStalePendingCron` | 03:00 | Counts rows PENDING for more than 12 h and logs `JAR_PENDING_STALE`. Alert only |
| `JarReminderCron` | 09:00 | Finds users to remind, queues batches of 50 |
| `jar-retry` consumer | continuous | Lien and coin-award retries |
| `jar-reminder` consumer | continuous | Sends pushes, max 3 per user per day |

---

## 3. Data model

Three collections in the customer database.

**`jar`** (`jar.schema:28-232`)

| Field | Meaning |
|---|---|
| `user_id`, `cif_no`, `account_number` | Owner, and the account that carries the lien |
| `lien_id` | Bank's LienID, set once at creation |
| `lien_country` | Per-jar bank key, `<3 letters><epoch ms>`. Not really a country: the connector only forwards this field for the Travel lien type, so every jar uses that type |
| `status`, `target_amount`, `current_amount`, `filled_percentage` | State and progress |
| `next_installment_date`, `period_start_balance`, `on_track` | The schedule: one date and one anchor. Installment and amount due are derived when read |
| `coin_awards[]`, `coins_earned`, `coin_disqualified` | Loyalty state |
| `balance_at_break` | What was withdrawn when the jar was broken |
| `version` | Optimistic lock counter |

**`jar_history`** (`jar-history.schema:29-150`): ledger and idempotency store. Key fields: `operation_type`, `operation_status`, `amount`, `balance_after` (also the "applied" marker), `client_reference_id`, `client_replay_count`, `retry_lease_at`, `niyo_error_code`, `bank_response_code`, `ip_address_hash`, `device_id_hash`.

**`jar_reminder`** (`jar-reminder.schema:31-71`): one row per jar with frequency, day, enabled flag and `last_notified_at`. It deliberately holds no schedule.

**Indexes: 12, of which 4 are unique [V]**

| Id | Keys | Notes |
|---|---|---|
| J1 | `user_id, status` | |
| J2 | `status, next_installment_date, user_id` | |
| J3 | `status, target_date` | |
| **J4** | `lien_country` | Unique, partial |
| H1 | `jar_id, initiated_at desc` | |
| **H2** | `user_id, client_reference_id` | Unique, partial. The idempotency guarantee |
| **H3** | `jar_id, due_date` | Unique, partial on missed rows |
| H4 | `operation_type, created_at` | Partial |
| H5 | `user_id, created_at` | Partial |
| H6 | `operation_status, initiated_at` | Partial on PENDING |
| **R1** | `jar_id` | Unique |
| R2 | `user_id, last_notified_at` | |

All 12 were confirmed Ready in prod Atlas on 21 Dec 2026 [V-doc, HLD section 5].

**Jar state machine**

```
PENDING_LIEN --lien marked--> ACTIVE --100%--> COMPLETED
                                ^                  |
                                +--remove money----+
ACTIVE or COMPLETED --break (lien to 0)--> BROKEN (terminal)
```

A seed equal to the target goes straight from PENDING_LIEN to COMPLETED (`executor:886`).

**Money operation state machine**

```
PENDING --bank confirmed, jar written--> SUCCESS
   |--unclear or rejected--> stays PENDING, retry after 1h, 2h, 6h
   |--ladder spent, or no longer valid--> FAILED
```

---

## 4. APIs: exactly 14 routes

Counted from the decorators in `controller`. Base path `/dcb-bff/jars/v1` [V].

| # | Route | Purpose | OTP + client ref |
|---|---|---|---|
| 1 | GET `/metadata` | Countries and default amounts | |
| 2 | GET `/amount-estimate/travel` | Trip cost estimate (deprecated) | |
| 3 | GET `/transactions/:transactionId` | Poll one operation | |
| 4 | GET `/homepage` | Due, missed, active, pending, broken sections | |
| 5 | GET `/total-lien` | Total held, count, on-track flag | |
| 6 | GET `/customer-info` | Name, masked contacts, live balance | |
| 7 | POST `/create` | Create a jar and place its lien | Yes |
| 8 | GET `/list` | Paginated jars | |
| 9 | GET `/:jarId` | Jar detail | |
| 10 | PATCH `/:jarId` | Edit name, target, date, reminders | |
| 11 | POST `/:jarId/add` | Increase the lien | Yes |
| 12 | POST `/:jarId/remove` | Reduce the lien, leaving at least Rs 500 | Yes |
| 13 | POST `/:jarId/break` | Release the whole lien | Yes |
| 14 | GET `/:jarId/transactions` | Paginated history | |

By method: 9 GET, 4 POST, 1 PATCH. All four POSTs return HTTP 200 with a body `status` of SUCCESS, PENDING or FAILED.

---

## 5. The money core

### 5.1 One operation, in order

1. Guards: kill switch (404), platform and app version (403), then JWT.
2. Adapter: client reference present, CIF resolved, account must be ACTIVE. An unknown status fails closed (`adapter` `resolveCustomerForMoneyOp`).
3. Replay check: `replayIfDuplicate` (`service:1407`).
4. New reference only: `await authorize()` verifies the OTP (add: `service:818-821`).
5. Business checks, including the live bank balance for create and add.
6. Insert the `jar_history` row as PENDING with its lease already stamped (`service:1506-1525`).
7. Executor re-reads the jar and validates again (`executor:275`).
8. **Bank call** with the absolute new total (`executor:308`).
9. **One Mongo transaction:** jar CAS write plus the row's applied stamp (`executor:331`, `:940-954`).
10. Mark SUCCESS (`executor:404`), then coins and SSE.

### 5.2 Idempotency

| Mechanism | How | Where |
|---|---|---|
| Key | Client sends `x-client-reference-id`; scoped per user | `service:1412`, `hist-repo:67` |
| Storage | The ledger row itself. No separate table or Redis key | `jar-history.schema` H2 |
| Race between two first submits | Unique index rejects the second insert (11000), which then returns the first row's result | `service:1506-1525` |
| Same key, different operation | Type, jar and amount compared; mismatch is 409 | `service:1458-1470` |
| Replay of SUCCESS | Returns the stored result, no bank call | `service:1418-1421` |
| Replay of FAILED | Returned as is; the user needs a new key | `service:1448-1450` |
| Replay of PENDING | Claims the row and re-attempts it, max 3 client replays, then log only | `service:1427-1445`, `constants` `MAX_CLIENT_REPLAY_COUNT` |
| "Already applied?" | Presence of the row's own `balance_after`, never its value | `executor:425-439` |

Exception: a CREATE row is inserted with `balance_after` already set (`service:277`). CREATE uses jar status and `lien_id` as its markers instead (`executor:427`, `:791-795`).

### 5.3 Replay before OTP (PR #871, 8 Dec 2026)

- **Symptom:** a client that timed out and retried with the same reference got a 400 while its operation was in flight.
- **Cause:** the OTP was verified before the replay lookup. The first attempt had already spent it, so the bank answered `OTER036`. UAT hid this behind a test-OTP bypass.
- **Fix (`5968e3cb3`):** the OTP check is passed into the service as an `authorize` callback, which runs only for a new reference.
- **Follow-up debate:** `6a40dcec1` made replays never call the bank. `6b7423012` reverted that the same day, so a PENDING replay still re-attempts the lien. The amount and jar must match an operation that was already authorised.

### 5.4 Optimistic concurrency

- Conditional update: `findOneAndUpdate({_id, version: expected}, {$set, $inc: {version: 1}})` (`jar-repo` `applyMoneyUpdate`). A null result means another writer won.
- There is **one** CAS attempt for add and remove. The absolute value sent to the bank is stale once the version has moved, so recovery is a full re-drive through the ladder (`executor:314-320`).
- Second layer: `retry_lease_at` stops two executors running the same *row* (`hist-repo:108`). The lease is 410 s: two serial bank calls of up to 180 s each, plus 50 s (`constants` `LIEN_RETRY_LEASE_MS`).
- Version protects the jar across different operations. The lease protects one operation across duplicate executors.

### 5.5 Order: bank first, then the database

- If the bank fails, the jar is untouched and nothing needs undoing.
- If the bank succeeds and the write fails, the row stays PENDING and a retry converges it.
- **Known window:** two concurrent operations can leave the jar and bank different until the loser's rung runs, at least 1 h later. Worked example at `executor:120-126`.

### 5.6 Timeout or unknown outcome

`modifyLien` sends an absolute total, so re-sending is safe in effect. The bank, however, answers a no-op with `ER055`, the same code it uses for real rejections.

1. On any answer other than success, the executor reads the lien (`verifyLienAt`, `executor:686-706`).
2. If the held amount equals the target, the operation succeeded and the response was lost. It is recorded as `ER000_VERIFIED_BY_STATUS`.
3. Anything else means "unknown": stay PENDING and retry at 1 h, 2 h, 6 h (`constants` `LIEN_MARK_RETRY_DELAYS_MS`).
4. After 3 retries: FAILED, an SSE event, and a bank read to log a confirmed `LIEN_JAR_DIVERGENCE` (`executor:1057-1089`).

Error messages are never matched, because the bank changes the wording.

**Create is different.** Verifying a lost `markLien` needs the LienID that was lost. The LienID is therefore saved the moment it arrives (`executor:830`), before the finalize write. If the answer itself is lost, the ladder ends in `LIEN_CREATE_UNRESOLVED` for manual follow-up (`executor:661-672`).

**Break is different.** Setting a lien to 0 closes it permanently, so a retry would hit a dead lien. A break whose write fails is re-committed in process on a fresh read, up to 3 times (`executor:342-369`, `:961-981`).

### 5.7 Crash recovery

| Crash point | Recovery |
|---|---|
| After the transaction, before SUCCESS | Stamp present, so the row finishes without a bank call (`APPLIED_BEFORE_RESTART`, `executor:256-267`) |
| During a retry | The message stays in the stream's pending list and is reclaimed after 440 s, once the lease is free (`jar-retry.consumer.ts` `RECLAIM_MIN_IDLE_MS`) |
| Between the poller's ZREM and XADD | The retry is **lost**. The 03:00 alert finds the row after 12 h; a person settles it |
| Crash on the first attempt, before a retry is queued | No rung exists. A client replay after the lease expires, or the 03:00 alert, is what catches it [I, from the code path] |

### 5.8 Reconciliation

There is **no** automated reconciliation job. What exists: divergence checks when a ladder ends, searchable log tokens, and the stale-PENDING alert. I found no evidence that alert rules are wired to those tokens.

---

## 6. Design decisions and rejected alternatives

| Decision | Rejected | Why | Source |
|---|---|---|---|
| One lien per jar | One pooled lien per customer (built, then replaced) | The bank's answer changed. Per-jar maps each jar to one bank record, and a break touches only its own lien | `46a8cd24` then `296f4e28`; HLD ADR-1 |
| Bank first, then jar | Jar first with compensation (built, then replaced) | The revert logic was large and had its own bugs. The switch removed 1,094 lines and added 188 | `ebf5843d` then `4715d286` |
| Ask the bank for state | Classify the error code | `ER055` covers at least four situations | `24519480` |
| Presence of the row's own stamp | Compare jar balance with the row's target | Two equal adds collided, and one deposit was silently skipped | `6290141a` |
| CAS plus transaction | Per-jar lease on the jar document | The lease could expire mid-call and be released by the wrong holder | `95252b48`, `ffc46b25a` |
| One executor for API, replay and retry | Separate retry implementation | The two copies kept drifting apart | `95252b48`, `retry-svc:30-39` |
| One schedule anchor, figures derived | Stored installment and paid-so-far fields | 21 hand-synced write sites caused seven defects | `96d8ac89` |
| Redis streams for retries | Kafka delay queue | Monorepo standard. Accepted cost: at-most-once on one hop | Migration plan section 11; repo ADR 0003 |
| Rs 500 minimum on remove | Allow emptying | A zero lien is closed by the bank, which would leave an active jar with a dead lien | `a746fc4a`, `8b2dafc2` |
| No amounts on SSE | Include amounts | Sensitive data; the app reads figures over REST | HLD ADR-6 |
| No audit events | Shared audit library (built, then removed) | SSE and `jar_history` were judged enough. The PRD's audit trail is not built | `4fad4a593`, `fd0cb6583` |
| Loyalty owns coin rules | Rules in Jar | One owner for amounts and eligibility | HLD ADR-7 |

---

## 7. Failure modes, gaps and open findings

**Handled**

| Failure | Behaviour |
|---|---|
| Balance enquiry fails or is unparseable | 502, fails closed (`service:1129-1185`) |
| Bank slow or unclear | 200 with PENDING; ladder takes over |
| Mongo fails after the bank moved | Transaction writes nothing, retry queued (`APPLY_FAILED_AFTER_BANK`) |
| Second break of the same jar | FAILED `JAR_ALREADY_BROKEN`, no bank call |
| Loyalty down | Money operation succeeds; award retried separately |
| Duplicate coin confirmation | Guarded update matches nothing (`jar-repo` `creditCoinAward`) |

**Known gaps**

1. No automated reconciliation; divergences are settled by hand.
2. Lost lien response on create cannot be read back.
3. A break against an already closed lien runs the full ladder of about 9 h, then fails.
4. The ZREM/XADD hop can lose a retry; mitigation is an alert, not a repair.
5. **The idempotency lookup does not use its index.** A plan in `.scratch/jar-query-optimization/PLAN.md` ran `explain` locally: `findByClientRef` is a full collection scan, because H2 is partial on `$type: 'string'` and the filter lacks that condition. Uniqueness still holds. The proposed fix is **not on master** (`hist-repo:67-73`). [V-doc for the explain; V that the fix is absent]
6. Create writes the ledger row, the jar and the reminder as three separate inserts (`service:264-345`). A crash between them can leave a PENDING row with no jar [I, from reading the code].
7. Coins: no recovery after the award ladder ends.
8. IP and device hashes are unsalted (HLD section 13).
9. No recorded load test in the repo. HLD section 14 says 50,000 reminders is untested.
10. Large files: executor is 1,393 lines. A cleanup branch exists but is not merged.

**`docs/FINDINGS.md` (local file, not committed):** F1 (High, open) says the bank gateway's client secret is visible in tracing, noticed during "the prod jar lien failure" on 24 Dec. F2 (Low, open) is a documentation conflict about layering.

---

## 8. Testing

**Counting method.** On `origin/master`, every `*.spec.ts` and `*.sit.ts` file with "jar" in its path, counting lines that start with `it(` or `test(`. There are no `.each`, `.skip`, `.only` or `.todo` uses, so the count is not inflated or hidden by those. I did not run the tests.

| Group | Cases |
|---|---|
| Unit | 872 |
| System integration (SIT) | 21 |
| **Total, 35 files** | **893** |

Largest suites: `jar.service.spec.ts` 259, executor 120, reminder service 52, schedule `settle` 48.

- **Size:** 13,508 lines of test code against 9,679 lines of source (47 files) [V].
- **Tools:** Vitest for unit tests; Jest with Docker (Mongo, Redis, WireMock, Kong) for SIT.
- **SIT result:** "21/21 green, three consecutive runs" on 5 Oct 2026 [V-doc, migration plan section 15]. HLD section 16 says they are not run in CI.
- **Coverage gates:** `savings-account-api` 71/45/67/70 and `worker` 87/75/91/86 (statements/branches/functions/lines). `libs/domain/customer`, where the money core lives, has **no threshold**.
- **CI:** AGENTS.md says the pre-push hook is the only automated lint and test gate, and the pipeline only builds and deploys. Global rules here push with `--no-verify`, so do not claim that CI enforced these tests.
- **Legacy branch:** 667 cases in 20 files in `dcb-opb-onboarding`. This is the ancestor of the same suite, so do not add it to 893.

---

## 9. Timeline and contribution share

| Date (2026) | Event | Evidence |
|---|---|---|
| 17 Jun | First Jar commit: schemas and repositories | `f5a214ee` |
| 23 Jun | BFF routes | `cbacf419f` |
| 1-6 Jul | Connector: `lienCountry` and `newLien`; PRs #101, #102, #103 merged | `2a362ac`, `ce673f1`, `c31cd8e` |
| 13-22 Jul | Pooled lien model, then one lien per jar | `46a8cd24`, `296f4e28` |
| 28 Jul | Money core rebuilt on version CAS | `95252b48` |
| 4-7 Aug | Applied stamp, verify-by-read, bank-first, schedule anchor | `6290141a`, `24519480`, `4715d286`, `96d8ac89` |
| 30 Sep | Monorepo port starts | `6d1e4b8e5` |
| 12 Oct | CAS and stamp in one transaction | `ffc46b25a` |
| 2 Dec | PR #555 merged to `uat-integration`; reached master the same day via #856, switched off | `2c66e52b1`, `b66848aa0` |
| 8 Dec | Replay before OTP, PR #871; master via #873 | `be718d989` |
| 22 Dec | Switched on in prod manifests: PR #923, master via #927 | `6a5452fb9`, `7cd009a5f` |
| 22 Dec | Homepage 500 found and fixed: PR #934, master via #935 | `33f0c3a8c`, `0e6d9f8ad` |
| 23 Dec | Balance tile jar card: PR #939, master via #941 | `131f33431` |
| 28 Dec | Latest Jar-path commit, a teammate's rename | `2120891f5` |

July and August dates come from the originals or the commit list; many were cherry-picked onto a new branch on 17 Sep, so `git log` can show either date.

**Share on Jar paths in `dcb-master` master, non-merge commits [V]**

| Author | Commits | Surviving lines (blame, `.ts` files) |
|---|---|---|
| **Kunal Ladhani** | **94 of 97 (97%)** | **23,139 of 23,188 (99.8%)** |
| Umang Agarwal | 2 (mongoose upgrade, a rename) | 40 |
| Lokesh Singal | 1 (OTP purpose field) | 9 |

- `dcb-opb-onboarding`: 114 commits by him on the Jar branch's Jar paths. The all-refs figure of 229 double-counts cherry-picks.
- `dcb-opb-bff`: 13 commits by him on Jar paths on its UAT Jar branch, which also contains monorepo history.
- `dcb-opb-transaction`: no commits by him.

**Merged Jar PRs in `dcb-master`:** #555, #857, #871, #923, #928, #934, #939. Seven, read from merge commits. Reviewers recorded there: Lokesh Singal, Umang Agarwal, Afzal Azad Sardar and the `app-dev` group. Rakshith's five review items are cited in `bcc448b2d`.

**Not his:** the shared outbox, streams consumer, OTP service, delayed publisher, the lien connector's encryption change (GO-52146) and the mobile app.

---

## 10. Current status

| Question | Answer |
|---|---|
| On `dcb-master` master? | Yes [V] |
| On master in the old repos? | No. The onboarding and BFF Jar branches were never merged there [V] |
| Release tags? | None in the repo [V] |
| Prod config? | `JAR_FEATURE_ENABLED='true'` in the prod manifests: `.kube/kube-dcb-savings-account-api.yml:285`, `kube-dcb-customer-api.yml:311`, `kube-dcb-worker.yml:488` [V] |
| Deploy trigger? | Merge to master deploys through a CodeStar webhook (`bitbucket-pipelines.yml:478-516`) [V] |
| Running in prod? | **Yes** [V, groundcover, workload `prod-dcb-savings-account-api`, 22-29 Dec] |
| Who can use it? | Android and iOS app 5.1.1 or later (`constants` `JAR_MIN_APP_VERSION`). A local note says "CUG", a closed user group [V-doc] |
| QA signed off? | No. GO-50457 and GO-39350 are "Ready for QA - Prod"; story GO-39349 is "Product Review In progress" [V, Jira, 29 Dec] |

**Prod traffic, 22-29 Dec.** Counts are approximate, from bucketed telemetry:

| Request | Result | Count |
|---|---|---|
| GET `/homepage` | 200 | ~842 |
| GET `/homepage` | 500, only on 22 Dec before the fix | ~90 |
| GET `/homepage` | 403 (consistent with the version gate [I]) | ~75 |
| GET `/metadata` | 200 | ~151 |
| GET `/customer-info` | 200 | ~122 |
| POST `/create` | HTTP 200, all on 24 Dec | ~9 |
| POST add, remove, break; PATCH | None seen | 0 |

**Limits of this evidence.** HTTP 200 on create does not mean success: PENDING and FAILED also return 200. F1 mentions a prod lien failure that day, and a teammate had switched lien encryption for a bank cutover the evening before (`c8babbab7`). Any link between the two is unproven. I found no prod application logs for this workload, so outcomes are unknown. **Kunal should confirm what happened on 24 Dec before the interview.**

**Unmerged:** `GO-50457-jar-simplify` (18 commits; +3,019 / -5,934) and `GO-50457-jar-actor-app-user-id` (1 commit; an equivalent change reached master as `f6183ea31`).

---

## 11. Hard problems, as short stories

**1. Deposit reported as successful but never applied** (`6290141a`)
Symptom: two devices each add Rs 500, both show success, the balance rises once. Cause: "already applied?" compared the jar's balance with the row's expected balance, so the second row looked like the first. Fix: each row carries its own stamp, written only when its own write commits.

**2. The bank said "failed" but the money had moved** (`24519480`)
Symptom: after a lost response, an operation retried for about 9 hours and then failed. Cause: re-sending the same total returns `ER055`, which looks like a rejection. Fix: read the lien and accept only an exact match.

**3. Compensation logic that created its own bugs** (`ebf5843d`, `39b9cdfc`, `4715d286`)
Symptom: a failed bank call left the jar showing money the bank did not hold. First fix: revert the jar, which produced further edge cases. Final fix: call the bank first and delete the revert code (+188 / -1,094). Story 2 had to be fixed first.

**4. The retry ladder never climbed** (`b2e2bc60`)
Symptom: failing operations retried hourly for ever. Cause: a refactor lost a `+ 1`, so each retry published the same rung. The log always printed "attempt 1/3", and tests injected the rung. Fix: the increment, plus a test that feeds the executor its own output until it ends.

**5. A crash window that could apply money twice** (`ffc46b25a`)
Cause: the jar write and the applied stamp were separate writes. An error between them left an applied row unstamped. Fix: one Mongo transaction, with the bank call outside it.

**6. Every prod homepage call returned 500** (`33f0c3a8c`, PR #934)
Cause: the prod connection uses automatic field-level encryption, whose library rejects the `$facet` stage even though no Jar field is encrypted. Lower environments did not show it. Fix: five finds and three counts in parallel. The fix reached master the same day, about five hours after the enabling merge (07:42 to 12:46 UTC), and the 500s stopped.

**7. Retry failed because the OTP was already spent** (PR #871). See 5.3.

**8. Fields silently dropped during the port** (`347406a5e`)
Symptom: every add and remove was rejected by the bank in the monorepo. Cause: the connector port lost `newLien` and `lienCountry`, and `as any` casts hid it. Fix: restore the fields, remove the casts, and test the payload the bank actually receives.

**9. Balance tile went negative** (`be16b84b`)
A customer with Rs 10,000 available and a Rs 50,000 jar saw -40,000. Cause: Jar was a new lien source that the tile's arithmetic did not know about.

**10. A tap could kill the retry chain** (`0425f65e`, `139fe52b9`)
Cause: a failed client replay kept its lease, so the queued retry could not claim the row and was dropped. Fix: release the lease on failure, and keep the message for redelivery when the lease is held.

**11. Poison message on the coin consumer** (`101a4dd3`)
Cause: a class-level auth guard also ran for Kafka messages and rejected them, so they were redelivered for ever. No coins had ever been credited.

Stories 1-4 and 9-11 were found before prod, on the legacy branch or in the port. Only story 6 is a confirmed prod incident.

---

## 12. Twenty likely questions, with answer skeletons

**1. Describe the project in two minutes.**
Goal savings on bank liens; money stays in the account. I owned the backend: schema, 14 APIs, money core, retries, crons, port to the monorepo. The hard part was staying consistent with a bank API that can time out after acting. It is switched on in prod for app 5.1.1+, with prod QA in progress.

**2. Why liens and not a separate account?**
Interest continues, no money moves, and the bank remains the record. The trade-off is dependence on the bank's lien API and its quirks.

**3. What happens if the bank times out?**
The outcome is unknown, not failed. Read the lien; an exact match means success. Otherwise stay PENDING and retry at 1, 2 and 6 hours. Then fail loudly with a divergence check.

**4. How do you stop a double tap from adding money twice?**
A client reference per tap, a unique index on user plus reference, and a PENDING row inserted before the bank call. The loser of the race gets the winner's result. A reused key for a different operation is a 409.

**5. Why is the index the guarantee and not the lookup?**
Two requests can both find nothing. Only the unique index decides between them. Good moment to mention gap 5: the lookup itself currently scans.

**6. Two devices add money at the same time. Walk me through it.**
Both read version 5. Both call the bank with absolute totals. One CAS wins. The loser stays PENDING, re-reads later and drives the new total. Admit the window: jar and bank can differ for up to about an hour.

**7. Why not hold a distributed lock per jar?**
We had a lease on the jar and removed it. A lease can expire during a 180 s call, and a slow holder can release someone else's. CAS cannot be held incorrectly. A lock would close the divergence window, at the cost of blocking and fencing tokens.

**8. Why bank first?**
Failure leaves nothing to undo. We built the other order and its compensation became the largest source of bugs. Bank-first is only safe because we can read the lien back.

**9. Is this a saga or two-phase commit?**
Neither fully. The bank cannot join a transaction. It is a durable intent row, an idempotent external call, a local commit, and forward recovery. Compensation is avoided because every call is an absolute set.

**10. Why absolute totals and not deltas?**
Re-sending "hold 1,100" is harmless; re-sending "add 100" is not. The cost is that a stale absolute can overwrite newer state, which is why an applied row never calls the bank again.

**11. What if the process dies between the bank call and the write?**
The row is PENDING and unstamped. A later attempt re-drives the same total and the lien read confirms it. If the crash comes before a retry is queued, recovery depends on a client replay or the daily alert. That is a real gap.

**12. How do you know the jar and bank agree?**
Checks when an operation ends badly, plus alerts on stuck rows. There is no full reconciliation. I would build a daily job that compares `jar.current_amount` with lien status.

**13. Why Redis streams and not Kafka?**
It was the monorepo standard and other flows had already moved. We gave up at-least-once on the delayed hop, wrote that down, and added a stale-row alert. A Lua script or an outbox-style table would close it.

**14. How is it secured?**
JWT, ownership filter on every query, OTP on each money route, allow-list on account status, 404 for other people's jars, masked accounts in logs, no amounts on SSE. Retry messages are untrusted: the user, type and amount come from the ledger row.

**15. A replayed PENDING request calls the bank without a new OTP. Is that safe?**
It can only repeat an operation that was authorised once: same user, jar, type and amount, three times at most. I tried the stricter version and reverted it the same day. Either is defensible; the strict one is simpler to audit.

**16. How would this handle ten times the users?**
Bank calls are the limit, not Mongo. Fix the lookup scan first. Rate-limit retries so an outage does not produce a synchronised wave at 1 hour; add jitter. API pods and stream consumers scale horizontally. Per-jar CAS contention stays low because a user rarely acts on one jar in parallel.

**17. The bank is down for three hours. What happens?**
Create and add fail early with 502, because the balance check fails and no row is written. Remove and break create PENDING rows and ride the ladder. The 1 h and 3 h rungs fail, and the last runs at about 9 h. I would add a circuit breaker and jitter.

**18. How did you test it?**
893 cases, mostly unit tests with mocked repositories, and 21 integration tests. The lessons came from what tests missed: injected retry rungs, mocks above the layer that lost fields, and an encryption mode absent outside prod. I would add tests against real Mongo with encryption on, and property tests on interleavings.

**19. Tell me about a production problem.**
Story 6. Homepage returned 500 for everyone in the enabled group; the cause was `$facet` under automatic encryption. Diagnosed, rewritten and merged the same day. Follow-up: a documented query rule for that connection. Be ready to discuss 24 Dec as well.

**20. What would you do differently?**
- Probe the bank's real behaviour in week one. The lien model changed twice on the bank's answers.
- Start with bank-first and verify-by-read.
- Build reconciliation before launch.
- Test under prod-like encryption.
- Split the 1,393-line executor and run tests in CI.
- Put create's three inserts in one transaction.

---

## 13. What I could not determine

- PR descriptions and comments: Bitbucket returned 403 (IP allowlist). PR facts come from merge commits.
- Outcome of the ~9 prod creates, the cause of the 24 Dec lien failure, and the number of users or jars.
- Whether alerts exist for the log tokens.
- Whether the prod loyalty campaigns are configured. The HLD says UAT awards earned 0 coins.
- The k6 figure of about 95-100 requests per second in the October review notes. That note says it came from session logs, and I found no artefact for it.
