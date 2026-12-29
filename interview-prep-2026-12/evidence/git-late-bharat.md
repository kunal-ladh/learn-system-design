# Niyo Bharat git evidence, 2026-10-01 to 2026-12-29

Tags: **[V]** verified from git, code or Jira; **[I]** inferred. Short shas are in the repo named in that section.
Repos are under `/Users/kunal.ladhani/Developer/niyo-bharat/`.

## 0. How to read the numbers

- Non-merge commits, author matching `[Kk]unal`, since 2026-10-01 00:00. "Merged" means reachable from the local copy of the default branch. The last fetch was 28-29 Dec depending on the repo, so a merge after that is missed. [V]
- "Unmerged" is the count of unique commit subjects not on the default branch (this removes rebased copies and stash entries). Some unmerged subjects are older versions of work that later merged, so do not add the two columns. [V]
- "PRs" are PR merge commits on the default branch authored by Kunal. That is who pressed merge; the branch content being his is checked from the log, not PR by PR. [V/I]
- `sme-service` squashes: one commit can be a whole PR. Commit counts are not comparable across repos. [V]
- **Merged is not the same as live in prod.** Production is claimed only where stated.
- **AI assistance is visible in the history.** Most of his commits carry a `Co-Authored-By: Claude` trailer (e.g. transaction 149 of 153 on all refs, ledger-service 48 of 50, bharat-iam-service 56 of 58). Be ready to explain every design choice, and do not use commit or line counts as an effort measure. [V]

## 1. Totals

| Repo | Merged commits | Unmerged unique subjects | PRs merged | Main themes |
|---|---:|---:|---:|---|
| ybl/transaction | 138 | 14 | 11 | Boot 4 / Java 25, manual FT settlement, actuator lockdown, correlation header |
| ybl/bharat-ybl-pb-customer-service | 86 | 44 | 1 | New YES Bank PPI service (see section 5) |
| bharat-iam-service | 58 | 0 | 3 (as bedrock-iam #49, #50, #51) | Boot 4 / Java 25, user CSV export, logout revoke |
| ybl/ledger-service | 50 | 0 | 5 | Boot 4 / Java 25, secrets and PII out of logs |
| niyo-bharat-facets | 48 | 0 | none (Facets UI) | APISIX routes, weir and other service config |
| nsdl/niyo-nsdl-pb-customer-service | 43 | 34 | 4 | Boot 4, multi-bank foundation, YES Bank PPI start |
| ybl/weir | 41 | 133 | 8 | Node images, Facets move, NestJS port (open) |
| ybl/inventory-manager | 32 | 0 | 3 | Boot 4 / Java 25, context-carrying parallel tasks |
| nsdl/nsdl-pb-customer-service | 31 | 0 | 1 | Boot 4 / Java 25 Lambda, encryption fails closed |
| nsdl/bharat-agent-onboarding | 29 | 20 | 3 | Boot 4 / Java 25, event noise fix, token revoke |
| ybl/utils | 22 | 66 | 5 | Shared clients, auth bank list, log redaction |
| nsdl/nsdl-pb-cron-lambda | 21 | 0 | 1 | Java 25, UAT 403 fix |
| ybl/bharat-vas | 17 | 37 | 4 | Distroless Node, Kafka cleanup, correlation header |
| ybl/sme-service | 15 (some are squashed PRs) | 7 | 7 | SME manual settlement, whitelist account, payout PDF |
| ybl/customer-service | 12 | 25 | 6 | 403 vs 401, cross-sell link, s2s headers (open) |
| civic-data-hub | 11 | 0 | 1 | Boot 4 / Java 25 |
| bharat-s3-config-deployer | 4 | 0 | 1 | Cross-sell copy and config |
| ybl/unified-connectivity-services | **0** | 52 | 0 | Boot 4 / Java 25 (open) |
| **Total** | **658** | not summed | **64** | |

No commits by him in the period: apisix, bharat-auth-service, all `client/*` repos, nc-central-audit-management-v2, notifications, niyo-nsdl-pb-lambda, pdf-convertor, lambda-java, recharge-and-billpay, support-service. [V]

**Team share on default branches in the period** (`git shortlog -sn --no-merges`) [V]: transaction 138 vs Rakshith D 4; weir 41 vs 9; ledger-service, inventory-manager, bharat-vas, civic-data-hub, agent-onboarding and niyo-nsdl-pb-customer-service are all his; customer-service 12 vs Rakshith 23; sme-service 15 vs 24; utils 22 vs 37; facets 48 vs 102.

## 2. BHAR-1059: manual fund-transfer settlement (deep dive)

### 2.1 Why it was needed

- YES Bank (YBL) suspended API connectivity. Every payout was rejected with `ns:E403 Forbidden`. [V: Jira BHAR-1058, BHAR-1059]
- The replacement: Ops exports pending transfers to a file, Finance pays them on the YBL NEFT portal, and the filled file is uploaded back. [V: BHAR-1059]
- **The core risk was double payout.** Existing jobs treat a `TRANSFER_IN_PROGRESS` transfer with no bank record as "never paid" and refund it after a day. A transfer already paid on the portal would then also be refunded. [V: BHAR-1059, "Guards"]
- It is described as temporary until the YBL SOR migration. [V: commit `9a705f021`]

### 2.2 Timeline (IST)

| When | What | Evidence |
|---|---|---|
| 16 Nov | Downtime banner merged by **Rakshith** | weir PR #241 |
| 17 Nov | Tickets created; decisions finalised | Jira BHAR-1058 / 1059 |
| 18 Nov 12:55 | Direct YBL calls stopped (BHAR-1062, PR #318, merged same day) | `ee00130e3` |
| 18 Nov 18:13 | First BHAR-1059 commit | `7b47018d4` |
| 24 Nov 19:12 | Main PR #319 merged (approved by Rakshith) | `11a307420` |
| 25 Nov 12:25 | Follow-up PR #320 merged | `6e5ea06ec` |
| 30 Nov | Dedicated permissions added by **Rakshith**, PR #323 | `5f80ffe40` |
| 1 Dec | "Fund transfer is restored": prod banner switched off by **Rakshith** | weir PR #246, `5a55980b` |
| 3 Dec | Inward refunds added to the flow by **Rakshith**, BHAR-1089, PR #324 | `a21c98646` |
| 4 Dec | Jira shows a successful PROD-API deployment | BHAR-1059 development field |

- **Duration: first commit to final merge was 18 to 25 Nov, 8 calendar days or 6 weekdays.** [V]
- Exact first prod deployment date: not determined. The 1 Dec "restored" commit suggests it was live by then. [I]
- Size: PR #319 is 93 files, +9,040 / -122, of which test files are +5,637. PR #320 is 9 files, +36 / -61. [V]
- 198 `@Test` methods in the `*ManualSettlement*Test` classes at `6e5ea06ec`. Last full run quoted in a commit: 841 service, 241 api (8 skipped), 97 worker, 40 commons, 0 failures (`e2dee6db6`; taken from the message, not re-run). [V count / I run]

### 2.3 Final design (at merge `6e5ea06ec`)

State on the transfer: `PENDING_EXPORT` -> `EXPORTED` -> `SETTLED` or `DECLINED`. The main status stays `TRANSFER_IN_PROGRESS`, because a new main status would have needed coordinated releases in utils, sme-service and Workbench. [V: BHAR-1059 decisions]

1. **Stop.** One guard in `BankTransferServiceImpl` blocks YBL transfer and status calls. The flag defaults to off in code, so a missing property makes no call. A blocked status check leaves the record alone, so a transfer the bank may have paid is never marked declined. (`ee00130e3`)
2. **Park.** After the customer debit, a `YBL_RUPAY` transfer is parked by one conditional write instead of calling the bank. (`FundTransferFlowServiceImpl.java:372-374`, `943157848`)
3. **Export.** Each transfer is claimed with its own `findAndModify` (`PENDING_EXPORT` -> `EXPORTED` + batch id), so two exports cannot take the same transfer. Oldest first, 500 per file. The batch record is written before any claim, so a crash does not strand one. (`FundTransferManualSettlementServiceImpl.java:481-497`)
4. **File handling.** XLSX in S3, moved by presigned URLs limited to the settlement folders. IDs, account numbers and UTR are text cells, because Excel damages long numbers.
5. **Upload.** Whole-file checks first (folder, 256 KB, exact header, 500 rows). Then each row: status value, batch, CRN, amount, account and IFSC must match our record; UTR required on SUCCESS and not used on another transfer; reason required on FAILED.
6. **Apply.** One conditional write per row. SUCCESS -> `PROCESSED` with the UTR. FAILED -> `DECLINED` + `REVERSE_DEBIT` together, which starts the existing refund.
7. **Audit.** A per-transfer Action record (who, when, upload id) plus file events to central audit.
8. **Alerts.** Three Prometheus gauges for items over 24 hours old: not exported, no result, refund not finished. A failed Mongo read turns into NaN after 15 minutes rather than showing an old zero. (`e2dee6db6`, `3e15a58cf`)

### 2.4 Guards against double payout and double refund

- Automated paths that skip or refuse a manual transfer: dispatcher, stuck-transfer job, status check, both reverse-debit validators, IMPS / YBL mail / bank-statement reversals, inward-refund service, and the internal modify-transfer API. [V: `isManualSettlement()` / `awaitingManualSettlement()` call sites at `6e5ea06ec`]
- Only an uploaded FAILED row can refund. An earlier version could still have refunded a SETTLED transfer through a forced statement reversal; review caught it. (`07a41577f`)
- **Refund race (F47).** The existing helper published the refund message even when its own status update matched nothing, so two callers could each publish. He added `claimAndPublishRefund`, which publishes only if its claim wins. (`fd1093c94`; `ManualSettlementResultUploadServiceImpl.java:656`)
- Re-upload is safe: an already-applied row reports `ALREADY_APPLIED` and repairs missing follow-up steps. A row that disagrees with a final result is skipped, not applied.
- Bank reversals skipped on manual transfers are counted, so a NEFT return is visible. (`25d038bca`)

### 2.5 Good interview details

- **Memory:** a 2 MB XLSX (50,000 rows) exhausted a 200 MB heap in his local test. Hence the byte cap before parsing. (`77a85b8b6`, measurement quoted from the commit)
- **UAT failure:** reading the upload by S3 version needed `s3:GetObjectVersion`, which the role lacked, so every UAT upload failed with 500. He switched to a plain GET. (`62f31e97d`, BHAR-1076)
- **Silent audit loss:** central audit drops events without a principal; he found this and set the Workbench user. (`e025f539c`)
- **Metrics not collected:** prod worker scrapes were redirected to a login page (302), so the new gauges would never have alerted. Fixed in BHAR-1069. (`0af63f1f6`, FINDINGS F63)

### 2.6 Do not claim these

- **A bank status cross-check on upload.** It was in the ticket but blocked on the bank; the code has only a placeholder comment ("rule 14").
- **A unique UTR index.** Dropped (`85d6339e4`). A duplicate-UTR check exists in code; a concurrent-upload race is an accepted risk.
- **Maker-checker.** The ticket chose one Ops user plus audit.
- Removed during development: download-time banner row, cron/EventBridge alert, version-pinned reads, write-once export.
- **Dedicated permissions and inward refunds in transaction** are Rakshith's. The Workbench screens are a separate ticket (BHAR-1061), author not checked.
- **Volumes, rupee value or time saved.** Not determined from git.

### 2.7 BHAR-1091: the same pattern in sme-service (his)

- PR #783, merged 4 Dec: 63 files, +5,808 / -22. Covers salary revokes, wallet refunds and inward refunds. (`fb7679249`) [V]
- Same hold, export, upload, gauges and idempotent repair, across three flows with different outcome handling.
- `sme.manual-settlement.enabled: true` was set for sme-worker in Facets on 4 Dec (`acf6fbe`). Which environment picks that up was not determined.
- UAT found that the audit service requires an old value, so every audited row failed; fixed, and the tests now run the real field checks. [V: commit body]

## 3. Cross-repo themes

### 3.1 Spring Boot 4 / Java 25 upgrades

| Repo | Ticket | Merged? |
|---|---|---|
| transaction | BHAR-985 | Yes, PR #313 on 18 Nov; clean-up #314-#316 |
| ledger-service | BHAR-992 | Yes, PR #139, 28 Oct |
| inventory-manager | BHAR-991 | Yes, PR #65, 29 Oct |
| civic-data-hub | BHAR-994 | Yes, PR #10, 2 Nov |
| bharat-iam-service | BHAR-988 | Yes, bedrock-iam PR #49, 21 Oct |
| bharat-agent-onboarding | BHAR-971, BHAR-1028 | Yes, PRs #108 and #110 |
| niyo-nsdl-pb-customer-service | BHAR-995 | Yes, PR #104, 29 Oct |
| nsdl-pb-customer-service (Lambda) | BHAR-971 | Yes, PR #92, 9 Oct |
| nsdl-pb-cron-lambda | BHAR-997 | Yes, PR #11. **Java 25 only; the repo has no Spring** |
| unified-connectivity-services | BHAR-993 | **No, branch only** |

- **Eight Spring Boot services merged, plus one Java 25 Lambda; one more open.** [V]
- customer-service (#298), sme-service (#774) and utils (#229) were upgraded by **Rakshith**. Some of Kunal's Jackson code is ported from Rakshith's sme-service work and says so (`dc5fa1d`). Say "led or shared the programme", not "upgraded everything". [V/I]
- Method: golden JSON tests recorded on the old stack before the move to Jackson 3, so the wire format is proven unchanged (ledger `181a1389`, agent-onboarding `7c119f6`, IAM `64f962c`, UCS `a18f3d05`).
- Production issue after the move: a 10 MB header-buffer setting made Tomcat keep about 10 MB per peak concurrent request. Local reproduction at 40 connections: 503 MB retained vs 45 MB at 64 KB. (niyo-nsdl `543e220`, BHAR-1000, PR #105; figures quoted from the commit)

### 3.2 BHAR-1103: correlation id across services. **Merged**

- transaction sent the wrong HTTP header name to customer-service, and its Kafka header could override the caller's id. bharat-vas read a different Kafka header name, so each message got a new id. Traces broke at each hop.
- Fixed in transaction (#325), bharat-vas (#522) and ledger-service (`2a661b67`, in #144), all merged 21 Dec. The customer-service commit (`4a040bc88`) is on the open BHAR-1032 branch.
- The bharat-vas PR also fixed job openings never being reduced on hire (`f99af8e9`, `1055442f`).

### 3.3 BHAR-1032: service-to-service headers and log masking. **Not merged**

- customer-service branch: sends the missing `x-api-key` to SME, keeps credentials out of the audit topic, stops losing Kafka events when there is no request context, and gives each HTTP client its own builder (a shared one leaked headers between clients). (`8e7128fac`, `45e61c9ac`, `4b180e48a`, `34f6ca31a`)
- utils branch: masks Aadhaar, PAN, card and account data in logged bodies. A shared masking interceptor from Rakshith replaced Kunal's own `LogBodyMasker` (`dea206bf`).

### 3.4 Secrets and PII out of logs. **Merged parts**

- ledger-service: Kafka secret, AWS keys, header maps and user dump removed, with a guard test (BHAR-1013, PR #141).
- utils ucs-client 3.0.2 redacts credential headers after transaction's service key was found in prod logs; transaction adopted it (BHAR-1069, utils PR #238, transaction PR #322).
- transaction exposes only health and Prometheus endpoints (BHAR-1069, PR #321).
- IAM stopped logging issued tokens (`3d09dbb`); weir stopped logging Kafka credentials (`549e5a61`).

### 3.5 BHAR-1054: auth library bank list. **Merged**

- A user with a bank missing from the shared enum got 401 on every endpoint. The two missing banks were added, and unknown banks are now dropped unless none is known, which still fails. (utils `76b7920b`, `5f49e454`, PR #237)
- Adopted in inventory-manager (#67) and ledger-service (#144), both 21 Dec. The customer-service bump is only on the BHAR-1032 branch.
- inventory-manager #67 also replaced parallel streams that lost the user and correlation id. The commit says half of prod's NSDL kit calls carried a bad id. (`50e113c3`)

### 3.6 Session revoke on login (BHAR-1028, 1033, 1041, 1043). **Merged**

- Revoking the previous session did not work in agent-onboarding (18 of 18 prod calls failed in 7 days, per `58ec8f2`) or sme-service (401 every time, per `80eb8b3e4`). Both were fixed; auth-service now does the block for agent-onboarding.

### 3.7 Kafka clean-up (BHAR-1055). **Merged**

- Code for deleted topics removed from transaction (#317), ledger-service (#143) and bharat-vas (#515).

## 4. Remaining work by repo

**ybl/weir**
- Merged: distroless Node images (BHAR-1019 #240; Node 26, BHAR-930 #242), per-service base URLs (BHAR-1100 #247), Docker build (#248), Facets config and ARM build (BHAR-1104 #250, 28 Dec), downtime version gate (BHAR-1056 #245).
- Open: **BHAR-986**, the port from typescript-rest to NestJS (130 handlers per `880ccd9d`). An October attempt was a new NestJS 12 app; the current December branch converts in place. It includes real bug fixes, e.g. a debit freeze that worked but returned 500 (`cbcd6701`).
- Open: **v2 semi-auth with SIM binding. The commits use BHAR-1115**; the worktree is named BHAR-1100. Dated 29 Dec.

**ybl/sme-service**
- Merged: Workbench whitelist account with maker-checker (BHAR-976 #776), payout PDF reading archived transactions (GO-50753 #779), archive date mapping (BHAR-990 #777), auth and IAM clients (BHAR-1033 #782).
- Open: **BHAR-1112**, PAN check through Karza first with FRS as fallback. A rejected PAN is final; only a VALID status is accepted. Dated 28-29 Dec. (`1e6ba38fd`, `231a7284a`)
- Open: BHAR-750, email addressing for notification v2.

**ybl/utils**
- Merged: BHAR-1098 (PR #242), one attempt per bank or inventory call so a retry cannot repeat a non-idempotent action; BHAR-1009 module rename.
- Open: **BHAR-1108**, take the workflow lock before looking up a pending request. Without it, simultaneous calls could create duplicates and block later approvals (`6a1ce6da`).
- Open: **BHAR-1010**, dependency sweep and Boot 4.2.1.

**ybl/customer-service**
- Merged: BHAR-1085 (#306), 403 instead of 401 when a permission is missing, because Workbench logged users out on 401; YES Bank credit card link (GO-50590, GO-51289).

**ybl/bharat-vas**
- Merged: distroless Node 24 (BHAR-1020 #514), statement contact (BHAR-942 #520).
- Open: **BHAR-1087**. In UAT a roughly 1-second Kafka outage stopped every consumer while the pod stayed Ready for two weeks, so statements were not generated. The fix restarts the worker (`467054b7`).
- Open: BHAR-930 tooling, BHAR-1100 CI image.

**ybl/unified-connectivity-services**
- All open (BHAR-993, including moving a YES Bank UPI private key from the repo to a Kubernetes secret, `374aab10`). The commit says the key is still in git history and must be rotated.

**nsdl/niyo-nsdl-pb-customer-service**
- Merged: **BHAR-1048** (#106, #107, 14 Dec). Every customer query now requires a bank; unique index is mobile plus bank; one Maven module per bank; the 30-day cross-bank rule is one policy; old and new URL prefixes both served. An adapter/orchestrator layer was built and then **removed** when scope changed (`f32d9a4`), a good "deleted my own abstraction" story.
- Open: **BHAR-1097**, YES Bank PPI start endpoint and status listener. Eligibility fails closed. Commit `8cb48db` says its route was released in UAT.

**nsdl/bharat-agent-onboarding**
- Merged: unknown agents no longer raise errors. They caused 21,886 of 21,978 prod error lines on 5 Oct, per `c02d6fb`. Replayed events no longer reset an agent's dormancy clock (`5be3f4e`).
- The unmerged BHAR-971 commits are mostly an alternative Jackson 3 / MapStruct line; Jackson 3 later merged under BHAR-1028.

**nsdl/nsdl-pb-customer-service:** also refuses to start when encryption key setup fails (`fc44bf6`), and bounds a weekly query by `_id` instead of a new index (local test: 200,000 documents scanned down to 6,200, `fdd72a5`).

**nsdl/nsdl-pb-cron-lambda:** also fixed a UAT sync job that got 403 on every run because of a deleted API id (`f7a36ae`).

**bharat-iam-service:** also added the active-user CSV export with formula-injection protection (BHAR-987, bedrock-iam #50). Rakshith imported the history into this repo on 24-26 Nov, so his PRs are numbered in the old repo.

**bharat-s3-config-deployer:** cross-sell text and Category A agent visibility (GO-50590 #3).

**niyo-bharat-facets:** 48 commits made through the Facets UI with generic messages. Mostly APISIX routes for bharat-onboarding and weir, plus settings for weir, sme, IAM, inventory and network policy. No ticket keys, so attribution to tickets is by date and content only. [I]

## 5. ybl/bharat-ybl-pb-customer-service (summary only)

New Java 25 service for YES Bank PPI onboarding (BHAR-1098), called by the agent app from mobile verification to card activation. His count is 86 commits on `main` plus 44 unmerged subjects; the only other default-branch commit is the repo template. PR #1 merged 21 Dec and is **project setup only**: the README on `main` says "No onboarding operation exists yet". The onboarding steps, field encryption, idempotency and kit tagging are on unmerged branches. Architecture is covered by another agent.

## 6. Context from NOTES and Postman

- `NOTES/BHAR-934-*.md` (Sept): survey and plan for moving UAT customer S3 buckets. It found that weir's UAT role had no policies and that KYC objects were missing from the new bucket. Mostly before this period.
- `NOTES/NIYO_BHARAT_HLD_NOTES.md` has an interview-style "why each layer exists" section, useful for prep. `RESEARCH_NOTES.md` section C.1 lists corrections to it, so read both. Only headings were read here.
- `NOTES/kunal-open-tickets-2026-10-13.txt` is empty. The system atlas was not read.
- Postman: collections for BHAR-1059 (happy path and negative checks), BHAR-1091 and weir on Facets.

## 7. Safe resume statements from this period

1. Designed and built a manual settlement flow within 8 days (6 weekdays) after YES Bank suspended its payout API, with per-transfer atomic claims, idempotent uploads and guards against double payout and refund; then extended the pattern to three SME payout flows.
2. Upgraded eight Spring Boot services to Boot 4 and Java 25, using recorded JSON tests to prove unchanged wire formats.
3. Restored end-to-end tracing across four services by fixing correlation id headers. **Say three until customer-service merges.**
4. Removed credentials and personal data from service logs and limited management endpoints.
5. Made NSDL onboarding multi-bank ready with bank-scoped data access and a two-release index migration.

## 8. Not determined

- Transfer counts, rupee value or customer impact for BHAR-1059 / 1091.
- Production status of most merged PRs.
- Current state of open branches after the last fetch; Bitbucket was not queried.
- PR review work he did for others (git does not show it).
- Commit messages were the main source for section 4; diffs were read closely for BHAR-1059 only.
