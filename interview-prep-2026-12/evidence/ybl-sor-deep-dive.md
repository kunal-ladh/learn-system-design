# YBL SOR Migration: evidence and interview deep-dive

Compiled 2026-12-29. Tags: **[V]** verified from a primary source (code, git, Jira, Confluence, PR metadata). **[I]** inferred.
Repo short names: `post-onb` = `niyo-bharat/ybl/bharat-ybl-pb-customer-service`; `pre-onb` = `niyo-bharat/nsdl/niyo-nsdl-pb-customer-service`.

## 0. Read this first

**The programme is real and is called exactly that.** Jira story BHAR-1014 "YBL SOR Migration": "tracking the SOR migration of the YBL Prepaid program... ongoing discussions to handle the migration of existing active users into their SOR system" [V]. **SOR = system of record** [V: Confluence Plan 3, "once YES Bank is the system of record for YBL RuPay"; architecture page, title "moving the system of record to the bank"].

**One sentence.** For the YBL RuPay prepaid (PPI) programme, the customer, KYC and wallet record moves from Niyo's own database to YES Bank; Niyo keeps the journey, a minimal status row and an audit trail.

**The honest status line.** "The groundwork is in production, including a 1.79M-row backfill. The new onboarding service is code-complete for the agent journey on a draft PR, not deployed. The customer migration and login cutover are designed, not built."

**Three claims to avoid**

1. "I migrated the system of record." No customer has been moved. The migration job has no code and no named owner (Plan 3, Q12) [V].
2. "I designed the architecture." The architecture page names Rakshith D as author, and Plans 1 to 3 were created by him [V]. Kunal reviewed Plan 1 (18 corrections and deviations accepted, BHAR-1048 comment 621891) and made the service-level decisions recorded in the ADRs [V].
3. "I built the YES Bank client/encryption." The PPI client is Rakshith's (PRs #234, #239) [V]. Kunal hardened it (PR #242).

**Terminology trap.** "SOR" also names an older thing in the code: the YES Bank "Sodel" SOR API used by `transaction` (`YblSORServiceImpl`: `loadFundToSor`, `reverseTransactionInSOR`, `notifySpendToSor`). That is a legacy integration, not this migration. Kunal's work there was small: a temporary manual posting endpoint (`6559406dd`, `9366e6077`, 2026-10-07; earlier notes in this folder record PR #312 as open).

## 1. What the migration is

| | Before | After |
|---|---|---|
| System of record | Niyo: `customer-service` MySQL [V, architecture page §2, §5] | YES Bank [V, same] |
| Bank registration for YBL_RUPAY | No bank call. `getYBLRupaySorResponse` returns success and uses the mobile number as the bank reference (`customer-service/services/.../repo/CustomerRepositoryService.java`, near line 1740) [V, read] | Customer, KYC and wallet created at YES Bank through its PPI APIs |
| Path | Janus agent app -> customer-service -> UCS -> mutual-TLS proxy -> bank | Janus SDK -> WAF -> APISIX -> post-onboarding service -> bank |
| Card | Registered on the Indra card host; failure is logged and swallowed | Activated at the bank with `ACTIVATE_PHYSICAL_CARD`; only a `00` means active |

- **YBL** = YES Bank Ltd. **PPI** = prepaid payment instrument (the wallet/card). **IMS** = `inventory-manager`, which holds card kits and allocates account numbers.
- **Drivers.** The bank supplied a revised onboarding SDK on 22 Oct and management on both sides track it as critical (BHAR-1014 description and 29 Dec comment) [V]. The architecture page's regulatory section describes "Full-KYC PPI through biometric Aadhaar eKYC, with the bank as the regulated system of record" under the RBI PPI and KYC directions [V]. No document states "RBI ordered this", so do not say it. That regulation is the main motive is [I].
- **Regulatory scope named in the docs** [V]: RBI PPI/KYC, Aadhaar Act (only SDK-encrypted Aadhaar, never stored), DPDP (a hashed mobile is still personal data), data localisation (ap-south-1), PCI-DSS to confirm.
- **Out of this release** [V]: the e-collect credit callback (phase 2, decided 16 Dec).

## 2. Architecture

**Services and what changes**

| Component | Role in the target | State |
|---|---|---|
| `post-onb` (new; Java 25, Spring Boot 4.2.1, DocumentDB) | Owns the journey: stage order, agent ownership, idempotency, bank calls, bank-call audit, status events | Skeleton on `main`; journey on draft PR #2 |
| `pre-onb` (existing NSDL service, made multi-bank) | Eligibility, one minimal row per (mobile, bank), status. No PII for YES Bank | Multi-bank: in prod. YES Bank start and listener: draft PR #108 |
| `utils/bharat-yesbank-client` | Only way to call the bank: AES-256-GCM, RSA-wrapped key, signed messages | Released (Rakshith); hardening released 28 Dec (Kunal) |
| `utils/ims-connector` | IMS client | 2.0.2 released 28 Dec (Kunal) |
| APISIX gateway on Elastic Beanstalk | Agent auth, body encryption, logout list | Rakshith, BHAR-1095, in progress |
| `weir` (customer app BFF) | Will merge accounts from the pre-onboarding lookup | Lookup merge not built; v2 semi-auth on draft PR #253 |
| `customer-service`, UCS | Old path; legacy data to stay read-only | No migration code found |
| `ledger-service`, `sme-service`, `bharat-vas` | No SOR-migration business change found. `bharat-vas` has BHAR-1100 commits, but they are build and CI only | n/a |

**Onboarding stages** [V, `OnboardingStage.java`]: `MOBILE_OTP_SENT` -> `MOBILE_VERIFIED` -> `CUSTOMER_CREATED` -> `KYC_INITIATED` -> `KYC_COMPLETED` -> `PROFILE_UPDATED` -> `INSTRUMENT_CREATED` -> `KIT_TAGGED` -> `CARD_ACTIVATED`.

**Flow in five lines**

1. The app calls `/mobile/verify`. Post-onboarding calls pre-onboarding's `start` (eligibility plus row) before any bank call.
2. OTP, customer create, Aadhaar biometric KYC and profile each map to one bank call.
3. `/instrument` gets an e-collect number from IMS, saves it, then opens the wallet at the bank.
4. The bank's status goes to Kafka; pre-onboarding's worker applies it only if newer.
5. Kit tagging checks custody in IMS, then card activation happens at the bank.

## 3. Migration strategy: designed, built, not started

| Concern | Approach | State |
|---|---|---|
| Schema readiness | Expand, backfill, contract on `aux_customers` (section 4.1) | **Done in prod** |
| Context path | `/niyo-nsdl/cs` -> `/bharat-onboarding/cs`; both served through a Tomcat rewrite | New path live and callers moved; old prefix deliberately kept (`f64782c`) |
| New onboarding path | New service, feature-switched | **Built, draft, not deployed** |
| Dual write | **None by design.** Bank first, then an event updates Niyo's status row | Producer and consumer built on branches |
| Existing customers | One-time idempotent copy keyed by CIN into `aux_customers` and post-onboarding; YES Bank migrates its own side and gives a mapping file | **Designed only** |
| Customer login (NiyoBlue) | `weir` reads the pre-onboarding lookup in parallel with customer-service | **Designed only** |
| Cutover | Single switch in a planned downtime window, forced app update, no legacy login kept | **Designed only** |
| Migration reconciliation | Counts per target against source, CRNs unique, skips with reasons, report kept as audit evidence; stop on any mismatch | **Designed only** |
| Operational reconciliation | Jobs: wallet check, stuck activation, republish events | **Built** (branch) |
| Rollback | Before the switch: leave it off, migrated rows are harmless. After customers use the bank's record: **no safe rollback, fix forward** | Designed |
| Kill switch for new starts | `onboarding.enabled-banks`; without `YBL_RUPAY`, start answers 422 | Built (branch); the property itself is in prod |

## 4. What Kunal built

### 4.1 In production: multi-bank foundation (BHAR-1048). The strongest story.

**Problem.** One row per mobile was enforced by a unique index, with no bank field. A second bank's customer could not be stored, and an NSDL lookup could have returned another bank's row.

**What he did** [V]: 33 commits, 100% his, in PRs #106 and #107, merged 14 Dec. 117 files, +3,704/-1,005.

- Added `partnerBank`, a compound unique index on (hashed mobile, bank), and required a bank on every lookup.
- Removed the unscoped repository methods, so a missing bank fails to compile; a reflection guard test backs this (`3fd8aa6`, `f0af9fb`).
- Moved the 30-day cross-bank rule into a policy (`e092d34`). Coverage gate of 95% line and branch on in-scope classes.
- 304 tests passed per the plan page (not re-run by me).

**Zero-downtime sequence, all timestamps primary** [V]

| Time (IST) | Step | Evidence |
|---|---|---|
| 14 Dec ~17:43 | PR #106 merged; release 1 reads `NSDL_PB` **or null** | `814b7a2` |
| 14 Dec ~17:55 | Release 1 pod seen in prod | `pre-onb` FINDINGS F39 |
| 14 Dec 18:25 | Prod backfill: **1,787,100 matched, 1,787,100 modified** | DBCR-15662, server `atlas-prod-bharat` |
| 14 Dec ~18:47 | PR #107 merged; null fallback removed | `60fd89c` |
| 14 Dec ~19:11 | Release 2 pod seen in prod | F39 |
| 15 Dec 11:44 | Old unique index dropped (point of no return) | DBCR-15663 |

The database steps were run by the devops bot on his change requests. "No customer impact" is not something I could verify, so do not claim it without a metric.

### 4.2 On draft PRs, not merged

**Post-onboarding service (BHAR-1098).**

- **131 of 155 non-merge commits (85%)**; Rakshith 23 (all gateway/infra on his own branch), 1 automated. On the onboarding branch he is the only human author [V].
- PR #1 (skeleton) **merged 21 Dec**: 89 files, +5,925/-32. PR #2 (journey) **open, draft**: 45 further commits, 128 files, +8,284/-226.
- Branch size: 73 main and 48 test Java files; about 4,400 and 5,900 lines; 277 test annotations (98 on `main`). I counted these; I did not run the tests.
- Built: every agent step from `/mobile/verify` to `/card/activate`, `/status`, three jobs, the customer SDK session, and field-level encryption.

**Pre-onboarding start and status listener (BHAR-1097).** PR #108, open draft. 32 commits ahead of `main`, all his (27 tagged BHAR-1097). 57 files, +2,210/-97. UAT gateway route released 18 Dec; prod not released [V, RUNBOOK and F38].

**weir v2 semi-auth (BHAR-1115).** PR #253, opened 29 Dec, draft. 5 commits, 18 files, +923/-21. Pin-create, bind-device and pin-reset without date of birth or card digits, requiring a one-time SIM binding. The worktree is named BHAR-1100 but the branch is BHAR-1115.

### 4.3 Merged supporting work

- `utils` PR #242 (28 Dec): 11 commits on the default branch. Turns off automatic HTTP resends for bank and IMS calls, keeps secrets and account numbers out of logs, adds the kit custody check.
- `weir` PRs #247 and #248 (21 and 22 Dec): per-service base URLs, hardened image. Preparation, not migration logic.
- `inventory-manager` PR #66 (BHAR-1051): moved to the new context path.

### 4.4 Who else

Rakshith D (architecture, plans, PPI client, gateway; reviewer), Divyam Aggarwal (Android SDK and customer app, BHAR-1016/1099), Vignesh Jayavelu (QA), Umesh (story owner), Vishal Jamdade (named reviewer), plus Platform, DevOps, InfoSec and YES Bank [V, Jira fields and text].

**Expect a question on AI use.** All 131 of his commits in the new repo carry a Claude co-author trailer [V]. Have a plain answer: what he decided, how he reviewed, what he rejected. The ADRs name him as decision maker, which helps.

## 5. Key decisions and rejected alternatives

| Decision | Rejected | Why | Whose |
|---|---|---|---|
| Bank first, then event | Dual write to Niyo DB and bank | No distributed transaction with a bank; one authority | Programme design |
| Timeout means **unknown**, never failed | Retry on timeout | A blind retry could open a second wallet | Programme; coded by Kunal |
| Save reference and e-collect number **before** sending; ask status first; resend only on `PPI109` | Resend with a new reference | Same reference makes a resend recognisable | Programme; coded by Kunal (`InstrumentServiceImpl`) |
| Version-guarded claim before the bank call (ADR-0016) | Lock field | Simpler; accepted residual risk | Kunal |
| Idempotency key stored **after** the step finishes (ADR-0016) | Key written first | A 5xx stores nothing, so the retry really runs | Kunal |
| Publish flag plus republish job | Blocking on Kafka | A Kafka outage must not fail a completed bank step | Kunal (ADR-0016) |
| Explicit field-level encryption with KMS (ADR-0006) | Automatic CSFLE; envelope encryption | DocumentDB has no automatic mode; equality lookups still needed | Kunal (mechanism); store choice was programme |
| Remove the adapter/registry framework (`f32d9a4`) | Keep generic multi-bank routing | No caller would use it after the re-scope | Plan re-scope; built and removed by Kunal |
| Elastic Beanstalk | Lambda; EKS | Lambda duplicated auth logic and has a 29 s limit against the client's 30 s; EKS adds patching | Rakshith/DevOps |
| One-time cutover | Gradual, both paths live | No legacy login path to maintain | Programme |

The adapter removal is a good "I deleted my own work" story.

## 6. Risks, failure modes, open questions

**Known gaps in his own code (raise them before the interviewer does)**

- A second request arriving while the first waits on the bank is not stopped by the claim; accepted risk (ADR-0016).
- F17: a pending card activation is not marked, so a new idempotency key can send another activation.
- F16: a handover during `/customer` can save agent A's data on a record agent B now owns.
- The kit event reuses the wallet event's `eventTime`. A consumer that applies "newer only" would skip it (noted in his BHAR-1098 comment).
- The encryption is proven on Mongo with an emulator, **not on real DocumentDB** (ADR-0006).
- Integration with Rakshith's branch is pending: different paths (`/bharat-ybl/cs/app/...` against `/v1/...`), clashing ADR and finding numbers, missing routes (his comment, item 6).

**Document drift to know about**

- Jira and Plan 2 say the status event has **no PII**. The code's event now carries mobile, name, account number and kit number (`OnboardingEventPublisher`); ARCHITECTURE §9 says Compliance must agree before release. Pre-onboarding's DTO still expects only the five non-PII fields.
- Jira still lists three "blockers". The old index was dropped in prod on 15 Dec; the other two (distinct 422 refusal, refusing live legacy customers) are coded in draft PR #108.
- Jira names the collection `ppi_onboardings`; the code uses `customer_onboarding`. Jira says the service holds bank step tokens; ADR-0016 has the app hold them.
- README on the branch still says no onboarding operation exists. It is stale.

**Open externally** [V]: production AWS account, production bank URLs and IP whitelisting, InfoSec approval for the KYC token on the agent device, OTP plus SIM binding sign-off, bank mapping file, downtime date, login block/freeze ownership (Plan 3, Q6), other readers of legacy data (Q9, "not traced").

## 7. Timeline and status

| Date | Event |
|---|---|
| 22 to 28 Oct | Bank shares SDK; BHAR-1014 raised 26 Oct; Rakshith starts the PPI client |
| 5 Nov | BHAR-1048 raised; Kunal's first commits 11 Nov; UAT passed 11 Nov |
| 13 Nov | InfoSec/architect review shrinks Niyo's stored data |
| 3 Dec | Full journey passes on bank UAT **with a POC backend**, not this service |
| 14 to 15 Dec | Multi-bank foundation, backfill and index drop in prod |
| 15 Dec | First commit in the new service (created 8 Dec) |
| 21 Dec | PR #1 merged |
| 28 Dec | Client libraries released; PR #2 head `d3263c5` |
| 29 Dec | weir v2 semi-auth draft PR; story still "Business Approved", BHAR-1097/1098 "DEV IN PROGRESS", BHAR-1100 "In Backlog" |

So his involvement began on **11 November**, not mid-December. The original 22 Dec go-live has passed; the architecture page shows a 31 Dec target. With the state above, 31 Dec looks unlikely [I].

**Readiness by part:** foundation, live. Bank client, released. Pre-onboarding start, draft with a UAT route. Post-onboarding, code-complete draft, never run against bank UAT as far as the evidence shows. Migration job, lookup, cutover: not started.

## 8. Fifteen questions with answer skeletons

Label: **LIVE** = in production, **BUILT** = on a draft PR, **DESIGN** = designed but not yet built.

1. **What is this and why?** Move the regulated record for a prepaid programme from our MySQL to the bank. Before, bank registration for this programme was a stub that returned success. Now the bank creates the customer, KYC and wallet; we keep journey, status and audit. State the honest status line.
2. **What was your part?** Sole developer of the multi-bank foundation (LIVE) and of the new service's application code (BUILT). A colleague owned the architecture, bank client and gateway.
3. **How did you change a 1.79M-row collection without downtime?** (LIVE) Expand: new field, new compound index, reads accept null. Backfill: idempotent filter `{partnerBank: null}`. Contract: remove the fallback, then drop the old index. Name the point of no return: old images would try to rebuild the old unique index.
4. **Why was order critical?** (LIVE) Backfill before release 2, or legacy rows vanish from lookups. Drop the index before the first YES Bank row, or an existing NSDL customer's insert fails.
5. **Dual writes?** (BUILT) We avoid them. The bank commits first, we save locally, then publish. Not a textbook outbox: a flag on the record plus a republish job. At-least-once, so consumers must tolerate duplicates.
6. **The bank times out while creating a wallet. What happens?** (BUILT) Reference and account number are already saved. Answer 202 unknown. Ask the status API; resend the same reference only if the bank says it never received it. Best technical story; draw it.
7. **Idempotency?** (BUILT) Key bound to agent, path and body hash. Same body replays; different body is 409; 24-hour TTL. The key handles retries, the version claim handles races. Admit the in-flight gap.
8. **Consistency between bank and Niyo?** (BUILT) Eventual, one direction. Conditional update only if `eventTime` is newer; success is final. The bank wins any conflict.
9. **Lost or out-of-order events?** (BUILT) Older events are ignored. Unconfirmed ones are resent after a 5-minute quiet period. Then raise the same-`eventTime` kit event problem yourself.
10. **Reconciliation?** Operational jobs BUILT: wallets quiet for 5 minutes are checked, and after 24 hours go to operations. Migration reconciliation DESIGN: source and target counts, unique CRNs, reasons for skips, stop on mismatch.
11. **How will you migrate existing customers?** (DESIGN) Idempotent job keyed by CIN, never overwrites, copies and does not move. Rehearse twice in UAT: the second run proves idempotency, the timed run sets the downtime. Logins carry over because the bank account number equals the legacy CIN.
12. **Zero downtime or a window, and why?** Foundation: zero-downtime pattern (LIVE). Customer cutover: a planned window (DESIGN), because both sides must agree on one authority. Offer the alternative: cohort rollout by programme or region, costing two live login paths.
13. **Rollback?** (DESIGN) Before the switch, leave it off. After customers transact on the bank's record, none; fix forward. So the effort goes into rehearsal, reconciliation gates and a sample login before opening.
14. **Security and compliance?** (BUILT unless noted) Encrypted Aadhaar only, never stored; five personal fields encrypted with KMS; unsigned success is treated as unknown; ownership check per step. Trade-off: deterministic encryption reveals equal values. Found and fixed an SDK-session flaw where a phone header could have named another customer (F14, before release). Not proven on DocumentDB yet.
15. **What would you do differently, or what worries you?** Built a generic adapter layer, then removed it when no caller remained. Contracts and code drifted; I would add contract tests on the event. Biggest risk is the untraced readers of legacy data and bank dependencies, not the code.

## 9. Resume-safe wording

- Led the backend groundwork for moving a YES Bank prepaid programme's system of record to the bank; shipped a multi-bank data model through an expand/backfill/contract rollout across 1.79M production records.
- Built a Java 25 / Spring Boot 4 onboarding service (in development) with idempotent, audited bank calls, unknown-outcome recovery and field-level KMS encryption.

"Led the backend groundwork" is supported for BHAR-1048 only. Keep "in development" until PR #2 is live. Do not add traffic, revenue or uptime figures; none were found.

## 10. Limits of this research

- Bitbucket's repository-level PR listing was refused by the workspace IP allowlist, and git fetch failed for the same reason. PR states come from workspace-level PR searches by title; git figures come from local clones, last fetched 28 to 29 Dec.
- Not read: PR review comments, the API contract pages, YES Bank's spec, live cluster state.
- Local `NOTES/` and `.remember/` hold nothing on the SOR design beyond the BHAR-1098 utils prompt and dev-stack patch.
- One command (`git merge-tree --write-tree`) may have written unreferenced objects to the `post-onb` object store. No branch, index or file changed.
- Only main design-page sections were used; figures quoted from docs (such as 304 tests) are the documents' own.
