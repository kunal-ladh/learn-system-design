# Kunal Ladhani: reward-engine, other Niyo Global repos and tooling, 2026-06-01 to 2026-12-29

[V] = verified from git, Jira, code or production telemetry. [I] = inferred. "Notes" = his private design notes in `reward-engine/.docs/` (gitignored); they record what was decided, not independent proof.
Paths starting `R:` are on `origin/GO-50979-krisflyer` (tip fce6ae72) in `niyo-global/reward-engine`; `S/` = `reward-engine-service/src/main/java/com/niyo/rewardsengine/service`.

## 1. What to say and not to say

- **KrisFlyer miles redemption: built, NOT merged, NOT in production.** 27 of 27 non-merge commits on the branch are his [V]. PR #267 is a draft [V: Jira GO-50979 Development field shows one DRAFT PR, updated 2026-12-21; the number 267 comes from code comments and Notes]. The partner's file format is a placeholder and no real SFTP connection to Singapore Airlines (SIA) has been made. Say "designed and built, in review", never "launched".
- **Spring Boot 4.2.0 upgrade + DataDog to Micrometer: merged (PR #265) and running in production** [V].
- **Email-masking ReDoS fix in the shared Node logger: found, fixed and pushed, NOT merged** [V].
- **AI assistance:** 108 of his 109 reward-engine commit objects have Claude co-author trailers, as do all 5 logger commits [V]. Notes (`.docs/BOARD.md`) describe subagents building tasks and an orchestrating session reviewing and committing them. He must be able to defend every decision himself, and should be straightforward if asked how it was built.

## 2. Commit counts (non-merge, his, since 2026-06-01)

| Repo | On branches | On default branch | Note |
|---|---|---|---|
| reward-engine | **86** | **22** (master) | `git log --all` gives 109; the extra 23 are pre-rebase copies kept alive by a stash. Use 86. |
| dcb-connector | 15 | 15 (development) | 0 on `origin/master`; default is development |
| nc-node-logger | 5 | 0 | branch only |
| experience-service | 0 | 0 | no commits by him at any date |
| oa-travel-insurance-service | 0 | 0 | same |
| oa-travel-insurance-digit-mis-lambda | 0 | 0 | same |
| dcb-scc-card-control | 0 | 0 | same |
| dcb-opb-transaction | 0 | 0 | same |
| niyo-local-dev-harness | 0 | 0 | same |
| oa-banking-ai | 0 | 0 | same |
| docker | not a git repo | - | local folder |
| dcb-master (count only) | 185 | 147 (master) | commits dated 2026-09-30 to 2026-12-23 |
| dcb-opb-bff (count only) | 187 | 0 | 2026-06-23 to 2026-12-08 |
| dcb-opb-onboarding (count only) | 306 | 0 | 2026-06-17 to 2026-10-16 |

The 0 for bff and onboarding means his SHAs are not on origin/master or development. A squash merge would look the same; not investigated here (Savings Jar agent). `reward-engine-platform` is a worktree of reward-engine, not counted twice. All [V].

**His share of reward-engine** [V]
- Period, all branches: 86 of 345 (Rakshith D 126, Suraj Bhat 102, Rohit Singh 28, Sumit Kapoor 3).
- Period, master: 22 of 147 (Rakshith 94, Suraj 24, Rohit 6, Sumit 1). His first commit in the repo is 2026-11-30.
- KrisFlyer branch over master: 27 of 27.
- The redemption engine he built on (redeem, commit, cancel, ledger, Yes Bank split) is mostly teammates' code. Do not claim it.

## 3. KrisFlyer coins-to-miles (GO-50979)

Jira [V]: "Niyo x SIA KrisFlyer - Coins-to-Miles Conversion", Dev Assigned Kunal Ladhani, product owner Anurag Agrawal, status Ready for Tech, in the active sprint ending 2027-01-06.

**Size** [V]: 69 files, +9,559 / -103. Main sources +2,010 / -78 (42 files); test sources +7,536 / -25 (26 files). 216 `@Test`/`@ParameterizedTest` annotations added. Work dated 2026-11-30 to 2026-12-21.

### 3.1 Problem
Let a user convert Niyo Coins to KrisFlyer miles. SIA answers by file, possibly days later, so coins must be held, not spent, and then committed or returned exactly once.

### 3.2 End-to-end flow [V from code]

1. **Redeem (API, V2 and V3).** Requires a member number and coins that convert to a whole positive number of miles (BigDecimal, not double). Checks that the file can carry the values before reserving anything. Row becomes `BLOCKED`, coins are held, `reserved_at` is set once the hold is complete, and the usual auto-commit timer message is skipped. `R:S/impl/LoyaltyRewardServiceImpl.java` (`toWholePartnerPoints`, `isPartnerVendor`); commits 40b52a10, 74bd1137, 9c89ecfc.
2. **Trigger.** EventBridge to an SQS FIFO queue (planned infra, not yet requested per Notes). An SQS listener dispatches two jobs: daily request file, hourly response poll. It is off unless `partners.krisflyer.sqs.enabled=true`. `R:reward-engine-worker/.../sqs/PartnerJobSqsListener.java`; 7acb45fb.
3. **Request file.** Finish earlier unfinished files, then tonight's: claim a build lease, read reserved rows, write the file, store it in S3, tie rows to the file id, mark `PROCESSING`, upload over SFTP, mark `SUCCESS`. States: INITIATED, BUILDING, PROCESSING, SUCCESS. `R:S/impl/RewardWbFileProcessingServiceImpl.java` (`processPartnerRequestFile`); 8c4074eb, 403bd5c9, 7d14686c.
4. **Response poll.** For each request file still waiting, check one known SFTP path (no folder listing). Copy it to S3 only when its size is the same on two polls, then parse and settle each record. (`processPartnerResponsePoll`); 11d2a6c6, fce6ae72.
5. **Settlement.** One MongoDB transaction per record: a conditional claim (row still BLOCKED, same vendor, request file, points and member number), then the existing commit (success) or the existing cancel (failure, coins returned). (`settlePartnerResponse`, `settleInTransaction`).
6. **Kafka.** Inside a transaction, sends are held until after commit; outside one they go at once as before. `R:S/utils/KafkaUtils.java`.
7. **Status API** returns partnerPoints, partnerMemberId, submittedAt, resolvedAt, failureReason; c0fe4758.
8. **Observability.** Backlog gauges computed once per poll (a scrape costs no query), plus one ERROR line per failed try. Member numbers are kept out of logs and the Kafka payload; a948029c, 40b52a10.

### 3.3 Decisions and trade-offs

| Decision | Why | Cost / alternative |
|---|---|---|
| Reuse the booking redemption: BLOCKED, then existing commit or cancel | No new status, service or collection | Inherits existing defects, e.g. F24 (concurrent redeems can overdraw) and F11 (Yes Bank timeout can double-charge) |
| SQS FIFO redelivery as the retry, message group as the lock | A thrown error is the retry; no retry topic or attempts counter | Holds only while a run is shorter than the 15 min visibility timeout. The build lease (20 min, renewed at each step) was added to close that gap |
| Own listener, not the shared `BaseConsumer` | Per Notes, the shared one skips already-seen message ids and so would drop a redelivery | Another listener class |
| Business date from SQS `SentTimestamp` in IST (b80e4d8e) | Same on every redelivery, so a retry after midnight targets the same file | Request message without it is dropped and logged |
| File stored in S3 before SFTP | A retry sends the same bytes; audit copy | Files are never deleted; retention is undecided |
| Compare remote size before skipping an upload | An existence check would accept a half-uploaded file | Size is not a checksum |
| Response copied only after a stable size on two polls; re-fetch if unparseable (max 24) | Partner may still be writing | Adds up to an hour |
| One transaction per record, not per file | One bad record does not undo the rest; re-running skips final rows | More transactions |
| Retry (max 3) only on Mongo's transient / unknown-commit labels | Safe because the claim matches only a BLOCKED row | |
| Kafka after commit, not a transactional outbox | Small change; a rollback sends nothing | **Pod death between commit and send loses the message.** Notes: redeem-update has a recovery sweep (read from code, untested), the webhook has none. An outbox is the stronger answer |
| Park rows whose user or vendor is inactive (8fb11f12) | One such row no longer keeps the file failing on every poll | Needs manual ops resolution |
| Settle on stored `partner_points` (b9cd6d06) | Double arithmetic could disagree with what the partner was sent. Notes: 100 coins at 0.29 sent 29 but reported 28 | |
| `PartnerFileFormat` and `FileTransport` interfaces | Real SIA format, or a second partner, plugs in | Format is a stub today |
| SFTP: pinned host key, unknown hosts refused, fails closed if unconfigured, no connection at startup | Safe default | One session per operation |

**Best story: review changed the design.** Notes record Rakshith D's PR #267 review of 8 Dec and the fixes decided 21 Dec: truncated uploads, half-written responses, overlapping runs, a guard that trusted an editable vendor field, double arithmetic, and rows with no exit. Nine commits on 2026-12-21 implement them [V commits; review attribution from Notes]. He declined a DLQ for now, reasoning that the file record holds the state. Rakshith had asked for one, so expect a question.

### 3.4 Tests
- Unit and embedded-Mongo tests, plus an embedded SSH server for SFTP (`SftpFileTransportTest`) [V].
- Opt-in tests, not in a default run: `-Dkf.it=true` (end-to-end, FIFO listener, request-file on the AWS emulator, response-poll integration) and `-Dkf.tx.spike=true` (rollback spike) [V].
- Response-poll cases include crash mid-record then resume, Kafka only after commit, a record for another file's row, and Yes Bank share reversal with rollback [V: `PartnerResponsePollIntegrationTest`].
- Commit b80e4d8e states ledger 33, service 823, worker 106, 0 failures. **I did not run the tests**, and the 21 Dec commits are later than that figure.

### 3.5 Status and blockers
- No KrisFlyer code on `origin/master`, `feature-uat` or `feature/uat` [V]. No `rewards_partner_*` metric series exists in groundcover [V, 2026-12-29].
- `StubPartnerFileFormat` is marked "PLACEHOLDER ... Replace it with the real implementation before go-live" [V].
- Notes list as open: SIA's file spec, host details and cut-off; conversion ratio and limits; compliance sign-off (membership data to Singapore, DPDP; possible FEMA scope); infra request.
- Uncommitted work in his checkout (11 files, +173/-5): duplicate-response-line handling and a dropped-message counter [V].
- **Trap:** Jira shows a "Production DEPLOYED" entry (2026-12-16) on GO-50979. The merged platform commits carry the same key, so this is not evidence that KrisFlyer shipped.

## 4. Spring Boot 4.2.0 and Micrometer (GO-51551, PR #265): merged, in production

- 22 commits by him; merge a7f4e154 on 2026-12-01; 50 files, +733 / -538 [V].
- Boot 4.1.1 to 4.2.0, Spring Cloud 2026.0.0, spring-cloud-aws 4.2.0, AWS SDK v2 aligned on 2.47.4, SDK v1 removed (fb02dee6) [V].
- Found that Boot 4.2.0 dropped `ANT_PATH_MATCHER`, which would have stopped both apps starting (414f39cd) [V commit].
- Replaced the DataDog reporter with Micrometer counters. The commit says every production DataDog push was failing, so those metrics were being lost (454bd1c3).
- Stopped the Kafka SASL password being logged at startup (b087908b). FINDINGS F63 still lists credential rotation as open; mention with care.
- Fixed 23 stale API tests; the commit reports 212 passing (8feee235).
- **Production evidence** [V, groundcover, PROD-COMMON-PLATFORM]: Tomcat 10 startups last seen 2026-12-01 09:44 UTC; Tomcat 11.0.27 from 11:32 UTC, about an hour after the merge, through 2026-12-29. "API key is missing or invalid" log lines last seen 2026-12-01 09:52 UTC (sampled estimate). `rewards_generated_total` and `rewards_redeemed_total` are being scraped in prod.
- Jira GO-51551 still says "Ready for QA - UAT", which does not match production.

## 5. Platform clean-up branch (`GO-50979-platform-fixes`): in UAT branch, not on master

- 37 of 37 commits his, 191 files, +4,197 / -4,031 [V]. Merged into `feature-uat` by Suraj Bhat on 2026-12-17 (04a8932e) [V]; UAT deployment not checked.
- Jackson 2 to Jackson 3 with the wire format kept: 136 files; the commit reports golden-JSON comparison of 352 classes, 184 API DTOs and 28 worker payloads (ad3a181f).
- Removed unused Redis (76614640), dropped unused dependencies (bb6cc40a), AWS credentials only from the SDK default chain (399397c6), one S3 client instead of one per region (6db2ed21), worker fails fast on a missing queue (08b164ea).
- He also started a tracked defect log, `docs/FINDINGS.md` (741f6f2c), with 65 numbered rows on master.

## 6. nc-node-logger (GO-52203): pushed, not merged

- Shared JSON logger with PII masking for Niyo's Node services. Mostly others' work; he has 5 commits (2026-12-28 and 29), 7 files, +322 / -20 [V].
- **Bug 1:** the email regex took quadratic time, so one crafted 50 KB string blocked the event loop for about 4 s. Replaced with a linear scan: 3,963 ms to 0.8 ms [his measurement, CHANGELOG 1.2.3; not re-run].
- **Bug 2:** objects that link to each other were walked once per path (exponential). Now `[Circular]` plus a size budget: logging a Node HTTP response object 1,720 ms to 0.6 ms [same source].
- Added tests before publish to the pipeline (4382e3b). Test cases 51 to 56 [V].
- Jira (High, In Backlog, assigned to him) says 26 indexed repos pin an affected version and dcb-master is affected in production; it also says **no production incident is linked to it**. dcb-master's local package.json pins 1.2.0 [V].
- Not merged, so nothing is fixed in services yet. Each must upgrade.

## 7. dcb-connector: merged

- Shared connector library to the DCB bank APIs. 15 commits, 2026-07-01 to 07-03, all on development through PRs #101, #102 and #103 (approved by Lokesh Singal and Afzal Azad Sardar) [V]. In the period: Kunal 15, Afzal 11, Archit 5, Gagandeep 5.
- Added `lienCountry` (required for Travel liens) and `newLien` to the lien mark/modify APIs, with validation tests, for the jar work (branch `GO-39350-jar-service`). 7 of the 15 subjects are version bumps or version changes, so this is small.

## 8. Tooling folders

- **niyo-local-dev-harness:** E2E test framework for NestJS services (WireMock, Docker infra, YAML specs). Virender Bisht's work; **0 commits by Kunal**. Do not claim.
- **oa-banking-ai:** AI-assisted PR review workflows and MCP integrations. Mainly Tarun Sharma and Umang Agarwal; **0 commits by Kunal**. Do not claim.
- **docker:** shared local Compose stacks (Mongo, Redis, Kafka, MySQL, Postgres, AWS emulator) with README. **Not a git repo**, so authorship cannot be proved; on his machine, so likely his own setup [I].

## 9. Resume pointers (safe wording)

- Upgraded a production rewards platform to Spring Boot 4.2 and moved its business metrics from a failing DataDog integration to Micrometer/Prometheus; live in production since 1 Dec 2026.
- Designed and built (in review) a file-based airline-miles redemption flow: SFTP exchange, SQS FIFO jobs, leases for overlapping runs, and per-record MongoDB transactions with Kafka publishing held until commit.
- Diagnosed and fixed a quadratic-time regex in a shared Node.js logging library that could block the event loop for about 4 s on one 50 KB string (fix in review).

Do not add user counts, miles volumes, revenue or incident savings: none was found.

## 10. Likely HM questions on KrisFlyer

1. Worker dies mid-file? Each record is atomic; the next poll re-reads the S3 copy and skips final rows.
2. Why not an outbox? See 3.3; state the lost-message window before being asked.
3. Can SIA get a request twice? A row is tied to one file and the upload is skipped if the remote size matches. If SIA removes files after pickup, a retry could resend; that question is open with SIA.
4. FIFO already serialises, so why a lease? A run longer than the visibility timeout is redelivered while still running.
5. No answer from SIA? The row stays BLOCKED and the age gauge rises; no automatic refund, because SIA may have credited the miles.
6. No DLQ? See 3.3; be ready to concede the reviewer's point.

## 11. Not determined

- Bitbucket's API (workspace IP allowlist) and `git ls-remote` were refused, so PR state comes from local refs and Jira. Last fetches: reward-engine 2026-12-21, dcb-connector 2026-12-28, nc-node-logger 2026-12-29. A later merge of #267 would not show here.
- Whether the logger branch has an open PR.
- No tests or benchmarks were run.
