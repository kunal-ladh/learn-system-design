# Jira and Confluence evidence: Kunal Ladhani, 2024-12-01 to 2026-12-29

Source: Atlassian plugin MCP, site niyoninja.atlassian.net, account 63a2cf6815d69a40aa171178, read on 2026-12-29. Read-only.
Tags: [V] read directly from Jira/Confluence. [I] inferred.
Jira shows ticket state, not code authorship. "PR" facts here come from Jira's development panel (Jira marks it `isStale: true`) or from ticket text; check them against git.

## 0. Read this first

1. **Savings Jar is NOT released to production per Jira.** Story GO-39349 is "Product Review In progress"; backend GO-39350 and GO-50457 are "Ready for QA - Prod"; target app release is 4.5.0, dated 2027-01-11, flagged `released: false`. [V]
2. **YBL SOR migration is NOT live.** His build tickets BHAR-1097 and BHAR-1098 are "DEV IN PROGRESS"; the login and customer-migration ticket BHAR-1100 is "In Backlog". No customer has been migrated according to these tickets. [V for status, I for "no customer migrated"]
3. The SOR design pages (Plans 1, 2, 3) were **created by Rakshith D**, not Kunal. Kunal reviewed Plan 1's design, built it, and is its latest editor. [V]
4. KrisFlyer (GO-50979): Kunal is the assigned developer; status is "Ready for Tech". Do not call it launched. [V]
5. Raw ticket totals mislead: 565 tickets match the query, but 92 are old Utkarsh (USFBX2) tickets, 91 of them touched by one bulk edit on 2026-05-14, and 148 are deployment approvals, security exceptions and DevOps requests. Use **325** product/engineering tickets. [V]

## 1. Totals

JQL: `assignee = currentUser() AND (updated >= 2024-12-01 OR resolved >= 2024-12-01)`: **565**. All rows outside USFBX2 (473) were read; of USFBX2, all 92 were read (first page of the full query). [V]

| Project | Count | What it is |
| --- | --- | --- |
| BHAR (Bharat) | 302 | Engineering work |
| GO (One App / DCB / platform) | 16 | Engineering work |
| NMB | 6 | Engineering work (audit to CAM, statements) |
| MCCF (Forex) | 1 | MCCF-7141 pincode API |
| **Engineering subtotal** | **325** | |
| IS | 69 | SDLC security-scan exception requests |
| ICR | 53 | Facets production change requests |
| NDT | 26 | DevOps requests |
| USFBX2 (Utkarsh) | 92 | Created 2023-08 to 2024-06, outside the window; 91 bulk-updated 2026-05-14 10:08; the other is USFBX2-268, updated 2025-04-23 |

Of the 325, 42 were created before 2024-12-01 (mostly mid-2024 NSDL/IMS work, touched by a project-wide update on 2024-12-12). About 283 were therefore created inside the window. [V, arithmetic]

### The 325 by status

| Status | Count |
| --- | --- |
| Done | 245 |
| Public Release (NMB) | 6 |
| Won't Do | 37 |
| Rejected | 11 |
| Still open | 26 |

### The 325 by type

| Type | Count |
| --- | --- |
| Sub-task | 124 |
| Task | 120 |
| Bug | 49 |
| Story | 28 |
| Improvement / Production Issue | 4 |

### Resolved per quarter (same four projects, by Jira resolution date)

| Period | Resolved |
| --- | --- |
| Dec 2024 + Q1 2025 | 21 |
| Q2 2025 | 24 |
| Q3 2025 | 33 |
| Q4 2025 | 10 |
| Q1 2026 | 16 |
| Q2 2026 | 32 |
| Q3 2026 | 28 |
| Q4 2026 (to 29 Dec) | 50 |
| Total | 214 |

Caveats: 36 BHAR tickets are Done with no resolution date, so they are missing here. Resolution dates are when someone closed the ticket; several Aug-Nov tickets were closed together on 2026-12-22. [V]

### Work hidden by reassignment

The team reassigns tickets to QA after development, so "assignee" undercounts him.

- **87** more tickets have "Dev Assigned" = Kunal but another current assignee (64 have a resolution date in the window). [V]
- 8 more BHAR/GO tickets were once assigned to him without that field. The dev could be either person. [V]
- 325 + 87 = **412** engineering tickets as assignee or named developer. [V, arithmetic; the sets do not overlap by query construction]
- He is the reporter of **201** BHAR/GO tickets created since 2024-12-01. [V]

## 2. Savings Jar (DCB)

| Ticket | What | Status | Assignee / Dev Assigned | Dates |
| --- | --- | --- | --- | --- |
| GO-39348 | Epic: Savings Jars Story Stack | In Backlog | Umang Agarwal / Sonu Kumar | due 2027-01-06 |
| GO-39349 | Story: Savings Jar, lien-backed flow | Product Review In progress | **Kunal / Kunal** | created 2025-08-12, due 2027-01-06 |
| GO-39350 | Backend | Ready for QA - Prod | Vignesh Jayavelu / **Kunal** | dev started 2026-06-17, handed to QA 2026-08-07 |
| GO-50457 | Move Jar backend to monorepo | Ready for QA - Prod | Vignesh Jayavelu / **Kunal** | 2026-10-12 to 2026-10-21 (dev) |
| GO-39351, GO-50458 | Frontend | Ready for QA - Prod | Divyam Aggarwal | |
| GO-51526 | Frontend move to NG3 | Done 2026-12-29 | Divyam Aggarwal | |

All rows [V].

**Released to production?** No, per Jira.

- Fix version is `11-Jan-2027-4.5.0`, `released: false`. [V]
- GO-39350's changelog shows 15 successive release targets, from 30-June-2026 3.77.0 to 11-Jan-2027 4.5.0: moved 14 times. The reason is not recorded in the ticket. [V]
- "Ready for QA - Prod" is a queue state. On GO-39350 the QA owner clicked UAT through Beta to Prod-ready within one minute on 2026-08-11, and GO-50457 likewise on 2026-10-26, so the intermediate states do not prove separate test rounds. [V for timestamps, I for meaning]
- GO-39350's development panel shows a successful **Staging** deployment on 2026-10-13. No production deployment is shown. [V]
- NDT-970 (Kunal, 2026-12-02) asks for 12 production indexes on `jar`, `jar_history` and `jar_reminder`. It is "To Do", and the matching DBCR-15680 to DBCR-15691 tickets were "In Backlog" on 2026-12-21. [V]
- Dark-launched backend code in prod cannot be ruled out from Jira; check deployment or git evidence.

**His part (all sub-tasks assigned to him, Done 2026-07-08):** [V]

- GO-48034 data layer: Jar, JarHistory and JarReminder repositories
- GO-48035 InstallmentEngine and CoinsService
- GO-48036 LienApiService, the wrapper over DCB's lien API
- GO-48037 JarService and controller: CRUD, money flows, audit, access control
- GO-48038 scheduled jobs: reminders, cleanup, reconciliation, recovery

**Design facts for the interview (GO-39350, NDT-970):** [V]

- The money stays in the savings account; a lien holds it. Create and add raise the lien, remove releases part of it, break releases all.
- 11 endpoints under `/v1/jars`, including transaction-status polling and total-lien for the balance tile.
- Three collections. `jar_history` is the operation ledger for idempotency, crash recovery and user history.
- Unique partial index on `{user_id, client_reference_id}` gives idempotency for money operations.
- Unique partial index on `{jar_id, due_date}` for missed instalments lets the nightly cron re-run safely.
- One bank lien key per jar (`lien_country`, unique). A daily job alerts on operations still PENDING after the retry ladder.

**Bugs:** the 2026-08-04 QA round raised a set of jar bugs. Kunal is the named developer on 7: GO-49055, 49057, 49061, 49064, 49067, 49078, 49079 (all "Ready for QA - Prod"). Three more, GO-49056, 49065 and 49073, were assigned to him and Rejected. [V]

**Business numbers (PRD targets and context, not results):** GO-39349 cites a Rs 820 Cr DCB savings book, 441,978 active holders and about Rs 12.3 Cr yearly income at 1.5%. These are product-manager figures describing the opportunity. **Do not present them as impact.** [V that the ticket says this]

## 3. YBL SOR migration

**What it is.** YES Bank becomes the system of record for the YBL RuPay prepaid (PPI) programme. New customers onboard through YES Bank's PPI APIs and SDK, and existing customers move onto that path. Tracking story: BHAR-1014 "YBL SOR Migration", owner Umesh, status "Business Approved", under epic BHAR-847 "Yes Bank Bharat (Prepaid)". The bank shared the revised SDK on 22 Oct 2026. On 2026-12-29 Umesh wrote that it is a critical project tracked by both managements and that integration is in progress. [V]

| Ticket | Scope | Status | Developer | Target dates |
| --- | --- | --- | --- | --- |
| BHAR-1048 (Plan 1) | Multi-bank pre-onboarding | Done 2026-12-15 (see conflict below) | **Kunal** | due 2026-11-12 |
| BHAR-1097 (Plan 2) | Pre-onboarding start API, Kafka status event | DEV IN PROGRESS | **Kunal** | due 2026-12-18, go-live 2026-12-22, both passed |
| BHAR-1098 | New post-onboarding service, `bharat-ybl-pb-customer-service` | DEV IN PROGRESS | **Kunal** | due 2026-12-18, go-live 2026-12-22, both passed |
| BHAR-1100 (Plan 3) | NiyoBlue login lookup, weir changes, migration of existing customers | In Backlog | **Kunal** | none set |
| BHAR-1051, BHAR-1052 | Move IMS and lambda callers to the new path (his comment: the lambda needed no change) | Done 2026-11-11 | **Kunal** | |
| BHAR-1015 | YES Bank PPI client library | Ready for QA - UAT | Rakshith D | due 2026-12-31 |
| BHAR-1095, 1096, 1090 | Gateway and test harnesses | In progress / in progress / Done | Rakshith D | |
| BHAR-1016, 1099 | Agent-app SDK, NiyoBlue frontend | DEV IN PROGRESS | Divyam Aggarwal | |
| BHAR-1017 | Workbench | In Backlog | unassigned | |

All rows [V]. BHAR-1014's own go-live field says 2026-11-30, also passed. [V]

**His role:** lead backend developer for the three backend services/tickets above. [I, from assignment; Jira does not use the word "lead"] The PPI client, gateway and written plans are Rakshith's.

**Conflict to know about, BHAR-1048:** Jira says Done, but the Plan 1 page (last edited by Kunal, 2026-12-14) says PR #106 was awaiting approval and not in production, and backfill and old-index drop had not started. Jira's panel showed the PR as DRAFT on 2026-12-23. A production change request for the new route (ICR-6617) was approved on 2026-12-14; approval is not proof of deployment. Say "UAT-verified", not "in production", unless git shows otherwise. [V]

**Plan 1, what he built:** [V]

- `partnerBank` on every customer row and every mobile, email or PAN query scoped to a bank. Unscoped repository methods were deleted so missed callers fail to compile, backed by a reflection guard test.
- Compound unique index `{hashedMobileNumber, partnerBank}`; phased release, backfill, then drop of the old index.
- 30-day cross-bank rule extracted into `CrossBankEligibilityPolicy`.
- Context path renamed to `/bharat-onboarding/cs` while the old prefix still works through a Tomcat rewrite; encoded legacy paths are refused.
- He first built an adapter/registry/orchestrator framework, then removed it on 2026-12-14 when it became clear only one service would call it. A good "simplified my own design" story.
- 299 tests at `f32d9a4` and 304 later, with a 95% line and branch gate on new classes (figures from his comment and the page).

**Post-onboarding service, state per his comment of 20 Dec, updated 28 Dec:** [V that he wrote it]

- All agent operations are built on branch `BHAR-1098-onboarding-journey` (PR #2, head `d3263c5`): mobile verify through kit tagging and card activation, plus status, three jobs and the SDK session. Unit tests pass. Jira shows its PRs as DRAFT on 2026-12-28.
- Java 25 on Elastic Beanstalk in a dedicated AWS account; the only Niyo component that talks to YES Bank for this journey.
- Design points: idempotency keys on every call; unknown outcomes return 202 and are settled by a status check before any resend; the e-collect number is saved before the first send; Kafka status events with a republish job; agent identity taken from the JWT `uid` claim.
- He fixed a hole where a caller-supplied phone header could have opened another customer's session (his finding F14).
- Open: gateway route, the weir call, YES Bank's production URL, merging with the Terraform branch, and several bank clarifications.

**Plan 3, planned only:** one-time full switch in a downtime window, idempotent migration job keyed by CIN, reconciliation report, stop if counts differ, fix-forward after cutover. Several questions remain open, including auth scheme, dates and the migration job's owner. [V]

## 4. Specific tickets asked about

| Ticket | What | Status | Dates | Notes |
| --- | --- | --- | --- | --- |
| BHAR-1059 | Manual settlement flow for YES Bank fund transfers | Done | 2026-11-17 to 2026-12-09 | Built because YES Bank's payout API was rejecting every payout (E403). Export/upload of one XLSX, batch claim by compare-and-set, no automatic refund for manual transfers (prevents double payout), per-row audit. The per-row bank status check was blocked on bank confirmation; whether it shipped is not stated. Frontend BHAR-1061 Done 2026-11-27 (Divyam). |
| BHAR-1100 | SOR login and migration | In Backlog | created 2026-12-14 | Two DRAFT PRs shown 2026-12-29 |
| BHAR-1103 | Correlation id lost between four hops | Done | 2026-12-16 to 2026-12-22 | He reported it and it was assigned to him. One ticket, four repos |
| BHAR-1108 | Prod: account status change failing (500, non-unique result) | Done | 2026-12-24, same day | About 3 hours from report to close; QA confirmed working. Root cause not in the ticket |
| BHAR-1112 | PAN provider switch, FRSLABS to Karza | **Blocked** | created 2026-12-28 | His comment 2026-12-29: Karza API returning 503 |
| BHAR-1032 | customer-service: API key leaking to audit topic, other header defects | **In Backlog** | created 2026-10-28 | Self-reported security finding. Do not claim it as fixed from Jira |
| BHAR-1054 | Intermittent 401s for Workbench users | Done | 2026-11-12 to 2026-11-27 | He disproved the JWT theory: the 7 users lacked a permission. Same-day analysis. Led to BHAR-1085 |
| BHAR-1085 | Return 403, not 401, for permission denials | Done | 2026-11-27, same day | Tested in prod by QA |

All rows [V].

**KrisFlyer**

- GO-50979 "Niyo x SIA KrisFlyer - Coins-to-Miles Conversion": status **Ready for Tech**; assignee Anurag Agrawal (product), Dev Assigned **Kunal**; go-live field 2026-11-25, passed; in the active sprint ending 2027-01-06. [V]
- Its PR is DRAFT as of 2026-12-21. The panel also lists a "Production" deployment on 2026-12-16; with a draft PR and this status, that is ambiguous and is not evidence of launch. [V facts, I reading]
- Coins are reserved at redemption and committed only after SIA confirms. SIA's response file format and FTP details were listed as blockers when the ticket was written. [V]
- GO-51551 reward-engine upgrade to Spring Boot 4.2.0, Dev Assigned Kunal: Ready for QA - UAT (PR #265 per ticket). [V]
- NDT-987 index request for the KrisFlyer flow, raised by Kunal: To Do. [V]

## 5. Real features and programmes

Owner = assignee or Dev Assigned. All [V] unless marked.

| Theme | Tickets | State |
| --- | --- | --- |
| Agent digital onboarding (epic BHAR-153): invites, login, risk engine, search, IAM, business approval, BGV selfie, activity status, reactivation | BHAR-11, 13, 29, 36, 70, 82, 92, 255, 258, 307, 316, 323, 756 | Done. Several were built in Q4 2024 |
| Self-managed Kafka in UAT across services | BHAR-336 to 344, 346 | Done, Mar-May 2025. UAT only per titles |
| EOL runtime upgrades | BHAR-391, 429 to 436 | Done, May-Nov 2025 |
| Zstandard Kafka compression | BHAR-490 and sub-tasks | Done 2025-09-23 |
| Facets/Graviton move, x2-core account | BHAR-567, 573, 574, 575; parent BHAR-566 | 4 services Done; 6 sub-tasks Won't Do. Not "all services" |
| weir to the Bharat AWS account through Facets | BHAR-1104 | Done 2026-12-28; ICR-6729 approved 2026-12-24 |
| YES Bank statement changes, audit findings | BHAR-588, 592, 593, 616 | Done, Nov 2025 to Jan 2026 |
| Observability: OpenTelemetry, Prometheus, dashboards, Datadog removal | BHAR-689, 696 to 701, 738 to 748, 763, 785 to 788, 811 to 819 | Done, Apr-Jul 2026 |
| Zero-downtime deployment rollout | BHAR-865 and 12 sub-tasks (866 to 877) | Done 2026-09-28 |
| AWS SDK v2; customer KYC bucket out of Singapore | BHAR-896, 962 | Done, Oct 2026 |
| Session revocation across auth, IAM, SME, agent, gateway | BHAR-1033, 1034, 1040 to 1044, 1047 | Done, Oct-Dec 2026 |
| Spring Boot 4 / Java 25 | BHAR-988 Done; 985 Ready for QA - Prod; 991, 992, 994, 995, 997 Ready for QA - UAT; 993 in review | Mostly not in prod per Jira |
| NestJS 11 port | BHAR-986 | DEV IN PROGRESS |
| Manual settlement for YES Bank payouts, refunds, revokes | BHAR-1058, 1059, 1062, 1091 | Done 2026-12-09 |

## 6. Bugs and incidents

49 bug-type tickets are currently assigned to him: 14 from Jul-Aug 2024 (before the window) and 35 created inside it. 11 of the 49 were Rejected. [V]

**Production issues, tracker BHAR-161 and similar (created to resolved):** [V]

| Ticket | Issue | Dates |
| --- | --- | --- |
| BHAR-507 | Statement download for long date ranges | 2025-07-14 to 07-15 |
| BHAR-512 | SME invoice screen not loading | 2025-07-15 to 07-22 |
| BHAR-517 | Customers unable to change ATM PIN | 2025-07-17 to 07-21 |
| BHAR-518 | NSDL PUT API not working | 2025-07-17, same day |
| BHAR-524 | SME revoke to source failing | 2025-07-22 to 07-23 |
| BHAR-526 | SME scheduled payouts failing at approval | 2025-07-23, same day |
| BHAR-529 | SME bulk passbook download | 2025-07-25 to 07-30 |
| BHAR-531 | Revoke time shown in UTC | 2025-07-30 to 07-31 |
| BHAR-649 | Employee download in SME prod | 2026-01-23, same day |
| BHAR-759 | IFSC fetch failing during refund | 2026-05-04 to 05-05 |
| BHAR-822 | YBL inactive refund issue | 2026-06-02, same day |
| BHAR-1108 | Account status change failing in prod | 2026-12-24, same day |

BHAR-510 in the same tracker was closed Won't Do.

**Other in-window bugs:**

- Agent onboarding: BHAR-284, 333, 351, 352, 354, 355, 360 Done (Jan-Mar 2025); 297, 353 Rejected
- BHAR-606, 622 Done (Jan 2026); BHAR-879 Done (2026-08-05); BHAR-535, 878 Rejected
- BHAR-967 refresh token returning 429: Done 2026-10-15
- BHAR-990 archival statement failure: Done 2026-10-22
- BHAR-1076, 1077 manual settlement: Done 2026-12-10
- BHAR-1013 credentials and PII in ledger logs: Ready for QA - UAT
- BHAR-1087 vas Kafka consumers dying while the pod stays Ready: In Backlog
- GO-52203, GO-52214 nc-node-logger ReDoS and unmasked errors: In Backlog

**Two strong incident stories:**

1. **weir out-of-memory restarts.** Pods restarted about every 75 minutes. Causes: an axios instance per request, leaking context libraries, no V8 heap cap, un-awaited Redis writes. Fix: shared client, native AsyncLocalStorage, heap cap. RCA authored by Kunal (Confluence 4690018318); ticket BHAR-783 Done 2026-05-19, Dev Assigned Kunal. The page says "Stable" after; it gives no measured figure. [V]
2. **Weekly event replay, BHAR-971.** An undated query re-flagged every account without a kit each Sunday, replaying about 95,600 Kafka events over about 48 hours and wrongly marking 2,000 to 3,300 agents active per day. He reported and diagnosed it; Dev Assigned Kunal; Done 2026-10-15. Post-fix volumes are not in the description. [V]

## 7. Confluence

**Authored by him, relevant to the window** (search `creator = currentUser()`, 15 pages in total; 5 are personal-space templates from 2022): [V]

| Page id | Title |
| --- | --- |
| 4690018318 | Bharat-weir: Resolving OOM Restarts and GC Issues |
| 4446978057 | Facets Migration for Niyo-Bharat (niyopay to x2-core; old and new clusters, domains) |
| 4447928330 | Bharat Agent Onboarding service facets migration changes |
| 4448944147 | NSDL pre-onboarding service facets migration changes |
| 4723081219 | Bharat Services Observability Dashboard: slow query analysis |
| 3559292945, 4821811204, 4821483531, 4821155862, 4821188625 | IMS and SME Swagger/API docs |

**Savings Jar:** I found **no HLD or design doc authored by him**. The PRD is page 4718362635 by Varun Garg (v16, marked Draft); Kunal is listed as a contributor by search, extent unknown. It covers the lien mechanism, coin rules, travel estimate, 14 requirements, error states and audit. The earlier page is 3712253979 (Travel Jars). His design record in Jira is GO-39350 and NDT-970. [V]

**SOR migration:** [V]

| Page id | Title | Author | Last editor |
| --- | --- | --- | --- |
| 5043322891 | Plan 1: multi-bank pre-onboarding foundation (v13) | Rakshith D | **Kunal**, 2026-12-14 |
| 5055676417 | Plan 2: YES Bank PPI pre-onboarding (v8) | Rakshith D | Rakshith D, 2026-12-14 |
| 5106958340 | Plan 3: NiyoBlue login and customer migration (v8) | Rakshith D | Rakshith D, 2026-12-28 |

Plan 1 records that corrections from Kunal's design review (2026-11-11) were applied; his Jira comment says all 18 corrections and deviations were accepted. That is his provable design contribution.

## 8. Safe and unsafe claims

| Safe | Not supported by Jira |
| --- | --- |
| "Built the backend for a lien-backed savings jar; it is scheduled for the January 2027 release" | "Launched Savings Jar", or any user, balance or revenue impact |
| "Building the YES Bank system-of-record migration: multi-bank foundation tested in UAT, new onboarding service in development" | "Migrated customers", "completed the migration", a customer count |
| "Reviewed and corrected the multi-bank design, then implemented it" | "Authored the SOR architecture" |
| "Built the manual settlement flow when the bank's payout API failed" | Amounts settled or number of transfers |
| "Developer on the KrisFlyer miles conversion, in progress" | "Launched KrisFlyer" |

## 9. Not determined

- Whether any Jar code runs in production behind a flag.
- Why the Jar release moved 14 times.
- Number of YBL RuPay customers to migrate: not in the tickets or plans read.
- New SOR go-live date after 2026-12-22 passed.
- Whether PR #106 has merged since 2026-12-23.
- Changelogs were read only for GO-39350 and GO-50457; other date histories rely on created and resolution dates.
- Dev Assigned tickets (87) were listed, not individually opened.
