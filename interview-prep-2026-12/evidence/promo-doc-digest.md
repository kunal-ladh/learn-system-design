# Digest: SDE2 promotion case (window 2025-10-01 to 2026-10-07)

Sources, both read in full:

- **P** = `/Users/kunal.ladhani/Developer/performance-review-2026/SDE2-Promotion-Case_Kunal-Ladhani_Oct2025-Oct2026.txt` (2,216 lines). `L123` = line in P.
- **K** = `/Users/kunal.ladhani/Developer/performance-review-2026/Keka-Answers_paste-ready.txt`. `K:12` = line in K.

**Tags are the document's own**, not re-verified here: `[V]` = the document says it was checked against a primary source, `[I]` = inferred. The document was prepared 8 Oct 2026; every "open", "in QA" or "scheduled" status is as of 7-8 Oct 2026 and may have changed by 29 Dec 2026.
**"Digest note"** marks an observation made while digesting (internal inconsistencies, gaps). These compare the document with itself; they add no outside facts.

---

## 0. Read first: five things that change what can be said

1. **There is no "YBL SOR migration" initiative in this document.** "SOR" appears only in connection with a *manual SOR transaction endpoint* for a YBL MasterCard reconciliation posting the bank requested, and the beta SOR signing key being aligned with prod (NDT-826, 2026-10-07) (L373-374, L715-716, L885, L1053, L1589, L1662, L2212). PR #312 for the endpoint was **open**; the incident row is graded **W (weak)**. If the SOR migration is a main interview topic, its evidence must come from elsewhere.
2. **Savings Jar was NOT in production** at 7 Oct 2026. Release was scheduled for 20 Oct 2026 (3.93.0). The document says "state this plainly" (L562) and asks him to confirm whether the release happened (L1579).
3. **"Zero downtime" was never measured before**; the document tells him not to repeat the older claim (L1624). The supportable statement is "0 of 38 image rollouts in 30 days overlapped a caller-facing 5xx" (L944-945).
4. **AI assistance**: "~40% of your commits since late June carry a Claude co-author trailer" (L1583-1584). Decide how to say this before an interviewer asks.
5. **Six of the 217 merged PRs contain only another developer's commits**: "cite 211 if asked for PRs containing my code" (L1605-1607).

---

## 1. Headline metrics (L138-180) - all [V] unless marked

| Metric | Value | Basis / caveat |
|---|---|---|
| Repositories with commits | 25 | git, all refs |
| Repositories first touched in window | 9 | includes 5 services new to him (L77) |
| Default-branch commits (non-merge) | 1,359 | across 16 repositories |
| + effective trunks / release-pending | ~259 | leap-auth 29, bedrock-iam 19, Jar: onboarding 151, bff 27, dcb-master 33 |
| Commits, all refs (non-merge) | 2,355 | includes cherry-pick duplicates |
| Unique commit subjects | 1,933 | |
| Previous year default-branch (Oct24-Sep25) | 1,174 | same method |
| YoY growth | +16% | +38% incl. trunks |
| PRs authored and merged | 217 | 211 with his own commits |
| PRs authored, open at window end | 39 | 36 raised in window |
| Lines changed, default branches | +206k / -174k | lockfile-heavy in weir/vas [I] |
| Jira resolved (assignee was him) | 236 | a ceiling; 165 still assigned to him is the floor (L1611) |
| - InfoSec exception requests | 57 | 17 Emergency Approved |
| - DevOps board requests | 33 | 31 raised by him |
| - engineering tickets | 146 | K:10 |
| Jira tickets filed | 171 | 90 Task, 49 Sub-task, 28 ICR, 4 other |
| - tech-debt labelled with measured evidence | 16 | all under BHAR-349; **0 Done** (L1545) |
| Change requests (ICR / DBCR) | 30 | |
| Open/planned items | 26 | 22 BHAR + 1 GO + 3 legacy NMB; 5 blocked |
| Bugs resolved (Bug / Production Issue) | 21 | 19 Bugs, median 33 d (QA batch-closed) + 2 Production Issues, 0.27 d and 1.17 d |
| Production issues investigated and resolved/mitigated | 26 | 7 strong / 13 medium / 6 weak |
| RCAs written | 4+ | weir OOM on Confluence; BHAR-963, BHAR-912..917, BHAR-971/910/929 |
| Confluence pages created | 9 | 7 substantive; plus 4 existing pages last-edited by him |
| OpenAPI operations documented | 496 | existing SME spec re-split and republished (L805) |
| Services onboarded to ZDD | 12 | BHAR-866..877 |
| Services migrated Datadog -> Prometheus/groundcover | 9+ | |
| Repos taken through Secure-SDLC gates | ~20 | |
| Test files touched, default branches | ~250 | ~130 newly added |
| Claude Code sessions (8 Sep - 7 Oct 2026) | 127 | 61 PRs raised in period |

### Per repository (L182-209): default-branch commits | all refs | previous year | PRs merged | first commit

| Repo | Window | All refs | Prev yr | PRs | First commit |
|---|---|---|---|---|---|
| customer-service | 208 | 307 | 189 | 35 | 2024-07-31 |
| sme-service | 192 | 252 | 65 | 27 | 2023-03-15 |
| bharat-vas | 149 | 288 | 101 | 25 | 2023-10-16 |
| weir | 139 | 188 | 83 | 29 | 2023-10-17 |
| transaction | 128 | 171 | 80 | 30 | 2024-09-19 |
| inventory-manager | 106 | 109 | 79 | 6 | 2024-07-15 |
| bharat-agent-onboarding | 102 | 122 | 354 (build-out year) | 7 | 2024-10-29 |
| niyo-nsdl-pb-customer-service | 97 | 105 | 45 | 16 | 2024-06-19 |
| unified-connectivity-services (UCS) | 65 | 105 | 29 | 10 | 2025-08-05 |
| ledger-service | 46 | 60 | 109 (Boot 3 upgrade) | 7 | 2024-09-16 |
| nsdl-pb-customer-service | 41 | 66 | 23 | 5 | 2025-02-27 |
| utils | 36 | 89 | 17 | 6 | 2024-08-20 |
| civic-data-hub (NEW) | 23 | 24 | 0 | 3 | 2025-11-11 |
| dcb-connector (NEW) | 15 | 15 | 0 | 3 | 2026-07-01 |
| niyo-nsdl-pb-lambda (NEW) | 11 | 11 | 0 | 1 | 2025-12-23 |
| s3-config-deployer (NEW) | 1 | 2 | 0 | 2 | 2026-01-21 |
| dcb-opb-onboarding (Jar, NEW) | 0 | 301 (151 distinct) | 0 | 0; 2 open | 2026-06-17 |
| dcb-opb-bff (Jar, NEW) | 0 | 27 | 0 | 0; #316 open | 2026-06-23 |
| dcb-master (Jar port, NEW) | 0 | 33 | 0 | 0; #555 open | 2026-09-30 |
| leap-auth-service (NEW) | 0 (29 on side trunk) | 40 | 0 | 3 | 2026-08-19 |
| bedrock-iam | 0 (19 on side trunk) | 19 | 0 | 2 | 2024-08-20 |
| support-service (NEW) | 0 | 3 | 0 | 0 | 2025-11-10 |
| nsdl-pb-cron-lambda | 0 | 4 | 0 | 0 | 2024-07-08 |
| pdf-convertor | 0 | 13 | 0 | 0 | 2024-04-12 |
| lambda-java | 0 | 1 | 0 | 0 | 2025-08-08 |

Share of merged PRs in window authored by him [V] (L1181-1183): bharat-vas 100%, customer-service 92.1%, inventory-manager 85.7%, sme-service 69.2%; sole non-merge author on vas and utils master.

### Live production metrics, measured 8 Oct 2026 [V] (L909-1008)

Retention: metrics/traces ~90 days, APM aggregates ~7 days. **No "before" numbers exist for incidents before July.**

- 23 Bharat workloads, 2 clusters. 23,510,672 inbound requests in 7 days excluding probes (29.8 M including), but **one batch burst on 1-2 Oct holds 67% of it**; post-burst mean 1,292,518 requests/day.
- Largest workload customer-service: 370,316 requests/day post-burst.
- Fleet errors: 0.0053% 5xx, 0.36% 4xx (non-probe). sme-api highest at 0.128% (431 of 453 are readiness-probe 503s).
- 34 app pods, 7.25 vCPU / 51.8 GiB requested.
- 10 container restarts in 90 days across all 23 workloads; 17 workloads had 0.

---

## 2. Major initiatives

### 2.1 Bharat platform migration to Facets / EKS, x2-core account (L384-431)

- **Scope** [V]: move the Yes Bank + NSDL fleet from the legacy niyopay account and raw Kubernetes manifests to Facets-managed EKS on Graviton: CI/CD, secrets to AWS Secrets Manager, new domains, VPC endpoints, per-service auth.
- **Dates** [V]: Oct 2025 - Mar 2026; cut-over 24 Feb - 19 Mar 2026. BHAR-566 Done 2026-03-31; BHAR-679 (domain change) Done 2026-03-26.
- **Role** [V]: migrated **4 services** (agent-onboarding, niyo-nsdl-pb-customer-service, inventory-manager, sme-service); pipeline/config/secret work on 7 more; wrote the migration documentation; raised 26 NDT tickets (25 High priority) and 7 ICR records (24-26 Feb).
- **Per service** [V]:
  - agent-onboarding: BHAR-575 PR #97 (62 commits), BHAR-574 PR #101
  - niyo-nsdl-pb-customer-service API + worker: BHAR-566, PR #82, 64 commits, 73 files, +1,641/-2,827 (PR opened 2025-09-23, L1628)
  - inventory-manager: BHAR-574/636, ~80 commits, PR #57 touching 122 files; auth rewrite (JWT-Visionary + S2S), 19 new files / 1,400+ lines
  - sme-service api + worker: BHAR-573/574/578
- **Live state 2026-10-08** [V]: 9 of 14 active Bharat app deployments (64%) and 13 of 21 desired pods (62%) on Facets, *counting Bharat-named namespaces only*; 6 of those 9 are services he migrated. Cluster: EKS 1.35, 3 x t4g.xlarge arm64.
- **Not finished**: customer-service, weir, bharat-vas, transaction, ledger, UCS remain on the legacy cluster. The bharat-vas Facets branch (106 commits) was superseded; the ledger branch is unmerged.
- Also [V]: multi-arch Jib builds, OIDC pipeline roles replacing static AWS keys, 34 InfoSec exceptions in Nov-Dec 2025.
- **Docs**: Confluence 4446978057, 4447928330, 4448944147 (the last is a stub).
- **Unknown**: cost and downtime numbers [NEEDS INPUT].

### 2.2 Observability: Datadog -> Prometheus / OpenTelemetry / groundcover (L434-465)

- **Tickets** [V]: BHAR-689 (OTel, 6 sub-tasks, Done 2026-04-03); BHAR-738 (scraping, Done 2026-05-05); BHAR-785 (custom metrics + Datadog removal, 3 sub-tasks, Done 2026-05-19); BHAR-811 (groundcover dashboards, 9 sub-tasks, Done 2026-07-23).
- **Role** [V]: created the BHAR-738/785/811 trees, implemented in Java and Node, wrote the proposal email to directors and tech team (14 May) and the dashboard spec.
- **Numbers** [V]: transaction fd22904d2 (38 files, +320/-424); bharat-vas 7c68f46f (32 files, +379/-640, call sites in 12 services); weir cc4930e6; dashboard spec with 12 panels (Confluence 4723081219, 2 Jun).
- **Outcome** [V]: 0 running Datadog pods in the Bharat clusters (leftover objects remain); all 23 workloads export Prometheus/OTel data.
- **Regression**: weir proxy-middleware broke after Datadog removal, fixed the same afternoon (BHAR-788, PRs #224/#225).
- **Unknown**: licence saving [NEEDS INPUT]. No database-latency monitor exists.

### 2.3 Zero-Downtime Deployment standard, 12 services (L467-501, L937-950)

- **Trigger** [V]: director mandate 2026-07-23 plus a Confluence standard (4524146697).
- **Role** [V]: gap plan; parent BHAR-865 and 12 sub-tasks created 2026-07-29; implemented all 12; parent Done 2026-09-28; posted a measured correction to the org standard (`@PreDestroy` vs `ContextClosedEvent` shutdown ordering).
- **Services / PRs** [V]: customer-service (866, 42 commits), weir (867, #226), bharat-vas (868, #505), UCS (869, #77/#78, 32 commits), ledger (870, #136/#137), transaction (871, #299/#302, 30 commits), agent-onboarding (872, #106, 13 tests), niyo-nsdl-pb-cs (873, #102/#103), bedrock-iam (874, #47, 20 tests), leap-auth (875, #12), inventory-manager (876, #63/#64, 25 commits), sme-service (877, #767).
- **Design** [V]: SmartLifecycle drain with bounded Kafka/SQS consumer drain; readiness/liveness/startup split; Node SIGTERM drain state; PDB maxUnavailable=1; topology spread; HPA parity.
- **Result** [V]: leap-auth readiness detection 600 s -> 20 s (UAT-verified). On the 12 prod API deployments: 12/12 all three probes, topology spread, maxUnavailable=0 and HPA. **0 of 38 image rollouts in 30 days overlapped a caller-facing 5xx.**
- **Traps found** [V]: Facets silently drops camelCase keys; probe failureThreshold fixed at 10, "so a '15-second' probe was really 50 seconds" (L1361). Verified in rendered pod specs, not config.
- **Still open / unverified**: PDB live state unverified (L942-943); preStop on 6/12 (Facets renders none); matchLabelKeys 9/12; 5 of 5 Facets rollouts followed by a 3-8 response probe-only 503 burst; sme-api readiness flapping (3,522 x 503 in 30 days).

### 2.4 DCB Savings Jar (L503-565, L985-992) - UAT, not production

- **Product** [V]: goal-based "jars" inside a DCB savings account, each backed by a **bank lien** on part of the balance; reminders, add/remove money, edit, break, Niyo Coins at creation/50%/100%. Epic GO-39348, story GO-39349, backend GO-39350.
- **PRD context** [V] (internal): DCB SA book Rs 820 Cr, ~441,978 holders, Rs 100 Cr lien target 6 months post-launch.
- **Role** [V]: backend owner. Self-assigned 2026-06-17, created GO-48034..48038 (all Done 2026-07-08); lead reassigned the story to him 2026-06-25.
- **Timeline** [V]: design 8 Jun; dev 17 Jun - 7 Aug; QA from 4 Aug; UAT 10 Aug; "Ready for QA - Prod" since 11 Aug; monorepo port from 30 Sep. Fix version moved **8 times** (4 in backend development, 4 in product/design review).
- **Size** [V]:
  - dcb-opb-onboarding: 151 distinct commits; 7,406 production TS lines; 9,820 spec lines; 666 `it()` tests in the jar module; 29 new spec files; PRs #681/#755 open
  - dcb-opb-bff: 14 routes, 30 tests, 27 commits, PR #316 open
  - dcb-connector: `lienCountry` + backward-compatible `newLien`, 19 tests, PR #103 **merged 2026-07-06**
  - dcb-master port: 33 commits, PR #555 open; Kafka -> Redis-streams retry ladder, SSE outbox
- **[I] from logs**: 1,464 + 626 + 1,183 tests passing, SIT 21/21, k6 ~95-100 req/s per pod; internal register of ~90 items; adversarial audits.
- **Hard part**: lien model per-jar -> one pot per customer (13 Jul) -> per-jar (22 Jul) on DCB's answers. Money-op executor rebuilt twice (CAS-before-bank, then bank-before-CAS; first rebuild 95252b48, net -495 production lines). Optimistic-concurrency executor shared by API, replays and retries, with idempotency keys and bank-first ordering, "designed so that a retry cannot move money twice" (L1385). ER055 terminal handling; Rs.500 minimum balance.
- **Infra** [V]: NDT-622 (SQS + 3 EventBridge rules), NDT-698 (fulfilled in 5h43m): specs his, execution DevOps. **No DLQ yet.**
- **UAT** [V]: reminder cron 16/16 days, missed-instalment 15/15, 0 error logs; read p95 25-58 ms; bank-backed POSTs 1.1-8 s. Small sample: 325 requests in 3 test bursts, 7 errors (502 upstream).
- **QA** [V]: 27 tickets on 4 Aug (18 FE, 6 backend, 3 to him); he rejected 3 with product-rule reasoning; 24 of 27 "Ready for QA - Prod".
- **Collaboration strength (document's own)**: QA strong; DevOps strong; PM medium-strong; FE medium; **DCB bank medium, self-attested [I]**; design/business NEEDS INPUT, "no interaction with me is recorded" (L1045).

### 2.5 Production reliability and RCAs (L567-622)

Full list in section 3. Best stories:

- **weir OOM (BHAR-783, PR #223)** [V]: restart every ~75 min at a 3Gi limit. Five causes: axios instance per request; cls-hooked/async-local-storage leaks; no V8 heap cap (-> 2048 MB); un-awaited Redis callbacks; heap-snapshot threshold. 42 files. RCA 4690018318. After-state over 91 days (9 Jul - 8 Oct): 0 restarts, 0 OOM, peak 241 MiB = 7.9% of limit; one pod ran 66.1 days. Pre-fix restart counts are beyond retention.
- **BHAR-907** [V]: inward credits stranded, refunds stuck; the sweep had thrown on every row since 2023. Force-retry, recheck-status and bulk status APIs replaced hand-run Mongo edits (PRs #300/#301).
- **BHAR-967 / RCA on BHAR-963** [V]: refresh-token 429 forever after device-limit eviction + re-bind (stale Redis ARCHIVED key); RCA 63 min; >= 5 customers in ~27 h. Fix in UAT; prod effect not distinguishable.
- **BHAR-971** [V]: weekly job replayed ~95,598 events; 99.6% of ERROR lines in 24 h. **Root-caused, not fixed** (PRs nsdl #92, bao #108 open).

### 2.6 Security, SDLC, residency (L624-683)

- **CVE/SCA** [V, quoted from commit/PR text]: utils 462 Trivy -> 0; UCS 120 OSV cleared (rerun independently); bedrock-iam 250 Trivy findings; agent-onboarding 10 CVEs incl. 4 CRITICAL (open PR #108 branch); sme-service 115 Trivy; ~850 Sonar bugs cleared on sme-service.
- **Defects found and fixed** [V]: weir auth bypass via client header (8e144ec0); weir credential headers logged in plaintext (d74f465b); bharat-vas mPIN check now fails closed (8b352284, #505); secrets at INFO removed from transaction.
- **After-state** [V]: 1,106,043 `x-api-key` log lines in 7 days, 0 unmasked. Cleartext Cognito JWTs in customer-service 778-1,647/h -> 0/h from 12 Aug.
- **Secrets out of git** [V]: BHAR-629, BHAR-663, bedrock-iam PR #48.
- **Data residency**: BHAR-934 UAT bucket move in progress (vas #512 merged); BHAR-962 prod write fix in QA. The legacy-bucket audit is [I] (contents not inspected). The Mumbai replication is "not part of my work" (L669).
- **InfoSec exceptions** [V]: 57 handled: 25 urgent prod fixes, 16 false-positive/design, 8 migration, 8 maintenance; 55 with a written reason.

### 2.7 Yes Bank Bharat Prepaid (L685-723) - all [V]

- Rs.499 card variant (BHAR-849; cs #284, UCS #76): backend done, **launch pending** in product review.
- Statement audit changes (BHAR-587/588/592/593/616; vas #484-#488).
- SMS quiet hours 21:00-10:00 IST (BHAR-731, PR #499); template fixes (BHAR-729/730).
- Minor onboarding with guardian (BHAR-834).
- Reversal SMS (BHAR-861; 20 commits; #295/#296/#298/#306/#307).
- Dormant corporate wallet block, ~350 corporates (BHAR-852).
- Audit closures same day 24 Sep (BHAR-942/944): FAQ contacts in 12 locales, 33 support-email occurrences, add-payee OTP header.
- YSE (card host) retirement: bypass flags (BHAR-806/822), hostless settlement (BHAR-937, cs #287, txn #304), **manual SOR posting endpoint** (7 Oct, NDT-826; PR #312 open).
- SME portal: refresh-token API (#748), payouts-report upload (BHAR-837), controller split with JWT-Visionary.

### 2.8 NSDL services (L725-751) - all [V]

- niyo-nsdl-pb-customer-service: 97 commits (prev 45), 16 PRs; internal customer-sync API (BHAR-615/620).
- nsdl-pb-customer-service Lambda: BHAR-713 fixed in 28 h (#86/#87); BC-agent error handling (BHAR-635, #84/#85).
- bharat-agent-onboarding: agent-invite edit API (BHAR-756/757, #104).
- niyo-nsdl-pb-lambda: 16 advisories, least-privilege IAM (PR #3).
- Worker at 95% memory (20 Jul): JVM flags, MaxRAMPercentage 75 -> 55, 2Gi limit.

### 2.9 Tech debt (L753-794) [V]

- 16 evidence-backed tickets; 45 tickets under BHAR-349.
- bharat-vas dead code: 281 files, ~28,900 deletions, routes 73 -> 46 (**PR #506 open**).
- Images in ECR: weir 701 -> 86 MB, vas 537 -> 79 MB. weir dependencies 72 -> 47.
- transaction log volume cut by ~670k lines/day (PR #297).
- 13 test back-fill PRs on 21 Sep covering 10 shipped tickets (3 were others' changes). UCS had zero tests, now 10 on master.
- Suites revived (counts from commit/PR text, not re-run, L1163-1164): weir 174 failing -> 354 passing; vas 0 -> 464; sme 0 -> 1,019; leap-auth 50 failing -> 0 of 224.
- In flight: CKYC with AES-256-GCM (BHAR-829, blocked on bank); Boot 4 / Java 25 (branches only). SIM binding (BHAR-935) built, then closed Won't Do.

### 2.10 Documentation and tooling (L796-827)

- [V] 9 Confluence pages; SME OpenAPI 461 paths / 496 operations / 426 schemas; in-repo docs in 16 repositories; `/review-pr` and `/raise-pr` skills.
- From session evidence: Kafka handbook (23 pages), device-binding explainer, WebFlux -> MVC proposal, System Atlas (273 pages).

### 2.11 Smaller repositories (L829-848) [V]

- civic-data-hub: pincode APIs (BHAR-585 #7; MCCF-7141 #8, 10 tests; #9).
- s3-config-deployer: E2EE public-key entries (#17/#18).
- Branch only, unmerged: support-service, nsdl-pb-cron-lambda (#10 open since Oct 2025), pdf-convertor, lambda-java.

---

## 3. Production issues (L850-906)

S = ticket + commits + recorded production confirmation; M = commits + ticket, no recorded confirmation; W = commit-only or UAT-scoped. All [V] unless marked.

| # | Date | Service | Issue -> action | Evidence | Time | Str |
|---|---|---|---|---|---|---|
| 1 | 2025-11-24..12-01 | customer-service worker | SMS-fee levy collect failing ~2 months -> requestId format | IS-5412/5413 | ~1 wk | M |
| 2 | 2025-12-18..22 | customer-service / DevOps | Cognito token denied by SCP -> escalated, fixed | NDT-50 | 4 d | M |
| 3 | 2025-12-24..01-09 | niyo-nsdl-pb-cs, agent-onb | Onboarding events published, not consumed -> sync API + flag | BHAR-615/620 | ~2 wk | M |
| 4 | 2026-01-23 | sme-service | P0: employee download failing, ~3,700-employee corporate -> per-row repo calls removed | BHAR-649, IS-5829/5830 | 5h48m merge, 6h27m closed | **S** |
| 5 | 2026-02-24..03-19 | cs, sme, others | Facets cut-over fallout | cs #255/#257; 7 ICRs | ~3 wk | W |
| 6 | 2026-04-09..10 | nsdl-pb-customer-service | Lambda not deployed since 2025-07-22 -> gates cleared, redeployed | BHAR-713 | 28 h | **S** |
| 7 | 2026-04-14..15 | weir | 503s/restarts from Cognito call in request path -> removed, pooling | 195ad3fb, #216 | 1 d | M |
| 8 | 2026-04-24..29 | sme-service | Error/5xx/p95/p99 sweep | BHAR-721 | 5 d | M |
| 9 | 2026-04-14..22 | vas, cs, transaction | Same sweep | BHAR-707/718/719 | ~1 wk | M |
| 10 | 2026-04-21..24 | vas, weir, notification | 3 SMS templates failing at volume | BHAR-729/730/731 | 3 d | M |
| 11 | 2026-04-14..05-15 | weir | OOM restart every ~75 min -> 5 causes | BHAR-783, #223, RCA page | ~31 d first mitigation to final merge | **S** |
| 12 | 2026-05-15 | weir | Proxy regression after Datadog removal | BHAR-788, #224/#225 | ~3 h | W [I] |
| 13 | 2026-05-22 | sme-service | Summary email wrong date | #750 | 3 d | W |
| 14 | 2026-05-21..28 | customer-service, utils | Calls to decommissioned YSE host -> bypass flag | BHAR-806, #272, utils #221/#222 | ~1 wk | M |
| 15 | 2026-06-02 | customer-service | YBL inactive refund 504 from YSE -> bypass | BHAR-822, 5f2148094 | 37 min merge | **S** |
| 16 | 2026-06-02..11 | vas, ims, nsdl | Mongo > 200 ms: N+1 (10 s query), 29 s outliers, indexes | BHAR-823; vas #504, nsdl #101, ims #59 (#60 open) | ~1 wk | M |
| 17 | 2026-07-16 | sme-service | Payouts-report upload 500 | BHAR-837 | same day | M |
| 18 | 2026-07-20 | niyo-nsdl-cs-worker | 95% memory over a 10 h batch | repo commit 08-17 | same day | W |
| 19 | 2026-07-24..27 | sme-service | Block transactions for ~350 dormant wallets (control change) | BHAR-852 | 3 d | M |
| 20 | 2026-08-04..05 | sme-service | Users with spaces in mobile number locked out | BHAR-879, #766 | 19h11m to prod-verified | **S** |
| 21 | 2026-08-05 | transaction | Reversal SMS: missing, duplicate ~100 ms apart, noise | BHAR-861, #296 | same day | **S** |
| 22 | 2026-08-14..17 | transaction | Inward remittances stuck, refunds stranded | BHAR-907, #300/#301 | 2 d 22 h | **S** |
| 23 | 2026-08-17, 09-29 | transaction, utils | Secrets at INFO -> removed (utils #226 open) | - | same day | W |
| 24 | 2026-09-24 | customer-service, weir | Yes Bank audit open points | BHAR-942/944, weir #235/#236/#238, cs #294 | same day | M |
| 25 | 2026-09-30..10-01 | leap-auth, weir | Refresh-token 429 loop | BHAR-967, auth #14, weir #239 | RCA 63 min; merge 24 h | M |
| 26 | 2026-10-07 | transaction (beta), DevOps | Manual SOR posting rejected R03 (beta lacked prod SOR key) | NDT-826 | <1 d | W |

**Found and filed, NOT resolved; do not count** [V] (L887-892): BHAR-971, 929 (push delivers nothing), 910 (correlation ids), 933 (OTP binding), 959, 900 (worker dead ~3 years), 898, 962/934, 931.

**Session-history only** [I] (L894-899): workbench 403 on payout upload; SME corporate lookup 401/403; transaction worker 5xx handed to the owning team.

---

## 4. Misses and lessons he wrote about himself (L1430-1485, K:49-79)

1. **Accepted an early Jar date without confirming the bank's lien behaviour.** First target (30 Jun) was under two weeks after a from-scratch start; release moved four times during backend development. *Lesson*: confirm partner behaviour before committing to a date; plan releasable slices.
2. **Too much work in progress.** 39 authored PRs open; the Jar PR (149 commits, opened July) is "too large to review in one pass". *Lesson*: "value is delivered when it is merged and deployed, not when it is coded." *Plan*: at most 10 open PRs.
3. **Fixed incidents but did not turn them into alerts.** No new monitor came out of the year's incidents. Late detections: worker dead since 2023, push never delivered, UCS balance endpoint failing 44 days. *Plan*: an RCA closes only when a monitor exists.
4. **His releases caused defects, and tests came late.** Reversal SMS: three production defects the day after launch, fixed the same day. weir Datadog removal: same-day follow-up. Tests back-filled for 10 shipped tickets (7 his own). CI does not run tests. 57 gate exceptions because recurring findings were not fixed at source.
5. **Reviewed far less than he wrote; no formal KT sessions.** "For an SDE2 role this is the most important gap to close."
6. **Platform migration unfinished.** Six services on the legacy cluster (standard support ends 2 Dec 2026); ~136 commits under placeholder key BHAR-200.

**Common factor (his words)**: ran production support, fleet programmes and the Jar build in parallel and "prioritised shipping fixes over closing the loop (merging, tests, alerts)". Marked [confirm or edit in your own words].

Other candid items: BHAR-649 missed the 4 h P0 line (5h48m) because ~850 Sonar fixes were needed to pass the gate, although the fix was committed in 6 min (L1148-1149); a P0 regression in txn PR #300 was caught by the reviewer before merge (L1071); leap-auth #12 and #15 were self-merged with no human reviewer (L1070).

---

## 5. Not verified, needs input, not in production, or sensitive

### 5a. NEEDS INPUT (L1566-1596 and inline)

- Datadog licence saving; Graviton/HPA cost delta; migration cost/downtime; all rupee figures.
- Customer counts behind BHAR-649/822/879/963.
- DCB contacts, dates and threads; PM/design/business meetings; examples of guiding the FE engineer.
- Mentorship, KT, interview panels: **none recorded**. Peer review of colleagues' PRs: **none found**.
- Stand-up / planning leadership. Manager feedback acted on. Team adoption of the AI review tooling.
- Whether the 20 Oct Jar release happened; prod deploy dates for BHAR-910, 934, 962.

### 5b. Flagged as unverified or [I]

- Jar monorepo tests, SIT, k6 [I]; Jar internal bug register and audits [I]; mutation checks not re-run.
- Before/after CVE and suite counts come from commit/PR text; only the UCS OSV rerun and dcb-connector's 19 tests were independently re-executed (L1626-1628).
- No coverage percentage exists for any Bharat service.
- PDB ALLOWED DISRUPTIONS; production effect and deploy date of the BHAR-967 fix; pre-July baselines.
- Residency audit (95+ buckets) [I]; Mumbai copy not proven complete.
- ~538 `@Operation` annotations: not re-counted.
- 17 days (21 Aug - 6 Sep 2026) have no recorded activity in any local source (L1621).

### 5c. Banned stale claims from the April 2026 write-up (L1623-1625)

"4,100+ commits across 14 repos"; "94% coverage"; "zero downtime"; "sole developer" (true only for agent-onboarding); "led 3 Spring Boot migrations".

### 5d. Not in production / not merged at 7 Oct 2026

- Savings Jar (#681, #755, #316, #555); only dcb-connector #103 merged.
- Rs.499 launch pending; BHAR-967 fix in UAT; BHAR-971 fixes open; BHAR-910 unmerged; BHAR-896, 932, 962 in UAT QA; BHAR-934 in progress; BHAR-933 on branch.
- vas dead code #506; utils log masking #226; CKYC (blocked); notification v2 #292/#743; Redis #303; SOR endpoint #312; Boot 4 / Java 25; support-service, pdf-convertor, lambda-java, cron-lambda.

### 5e. Sensitive: keep off an external resume

The document itself says not to attach the full PDF because it holds "the promotion and hike ask, secret names and open security gaps" (L1316-1318). The rest of this list is the digest's application of that warning:

- **Open security gaps**: OTP not bound to recipient (BHAR-933), SMS tenant leak (959), the 90-day audit's 4 CRITICAL findings (931), Singapore KYC storage and object counts (962/934), unmasked data in shared clients (utils #226), end-of-life Lambda counts.
- **Fixed vulnerabilities in detail**: header auth bypass, mPIN check, passbook cross-customer leak, credentials in logs/git, log volumes. Say "found and fixed authentication and log-hygiene defects" at most.
- **Credential questions** (L1586-1593): rotation status of exposed credentials, beta signing with the prod key, approval record for the temporary manual SOR endpoint, plaintext INFO logs, whether nsdl beta config points at prod.
- **Bank/business figures**: DCB book size, holder count, lien target; dormant-wallet balances; named-bank audit findings.
- **Internal identifiers**: account names, cluster and bucket names, ticket keys, page ids, colleague names, exact traffic volumes.
- InfoSec exception counts and the hike ask.

---

## 6. Digest notes: inconsistencies inside the document

Settle these before quoting a number:

- **"26 resolved"** includes row 25 (fix in UAT), row 26 (beta), row 23 (utils part open) and row 19 (a control change, not an incident). Safer: "investigated and resolved or mitigated 26, 7 strongly evidenced".
- **Ticket trees**: "created all programme ticket trees" (L1269) is too broad. The filed list (A.2) contains BHAR-679/738/785/811/865 but not BHAR-566 or BHAR-689.
- **BHAR-738** has 9 sub-tasks (L439) or 10 (L442); one was Won't Do.
- **Credential header rate**: ~11,400/h (commit body) vs 9,283/h (12 Aug live sample). The live sample is the measured one.
- **Image sizes**: local (weir 318 -> 244 MB, vas 411 -> 241 MB) vs ECR compressed (701 -> 86, 537 -> 79). Quote one basis and name it.
- **BHAR-962**: "fix in QA" (L666) but also "writer not yet identified" (L1543). The root cause may not be fully known.
- **BHAR-910**: 45%, 62.9%, 65.6% and ~75% are different samples/denominators.
- **Residency audit** is [I] at L661 but listed under [V] at L1187-1189.
- **InfoSec approvals**: 17 "Emergency Approved" vs "all approved through the InfoSec process" (L1464); different statements, do not merge them.
- **ZDD**: "0 of 38 overlapped a 5xx" is a 30-day overlap measurement, not proof of zero downtime.
- **Savings Jar "end to end"**: means PRD review to UAT, backend only.
