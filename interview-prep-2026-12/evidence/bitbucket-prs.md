# Bitbucket pull requests authored by Kunal Ladhani, 2024-12-01 to 2026-12-29

Tags: [V] verified from the Bitbucket listing or local git, [I] inferred.

## Headline
- [V] **583 PRs created in the window: 438 MERGED, 30 OPEN (14 of them drafts), 115 DECLINED**, across 30 repositories.
- [V] 438 of the 553 closed PRs merged (79%). A declined PR is not necessarily rejected work; reasons were not checked.
- [V] Merged by creation year: December 2024 = 3, 2025 = 166, 2026 = 269.
- [V] Merged titles name 216 distinct Jira keys (BHAR/GO/NMB). PR count is therefore not a feature count: one ticket often has several PRs.
- [V] All-time totals: 800 merged, 150 declined, 49 open.

## Source and coverage
- Method: Atlassian plugin `listMyBitbucketPullRequests`, workspace `ninjafactory`, author account 63a2cf6815d69a40aa171178. It covers repos the account can access, so no per-repo iteration was needed.
- [V] Pages read: MERGED 8 of 8, DECLINED 2 of 2, OPEN 1 of 1.
- The window is by **creation date**. Two PRs created earlier were last updated inside it and are excluded: bharat-vas #460 and weir #184.
- **Blocked:** `getBitbucketRepoPullRequest` was tried once (utils #242) and returned 403, "workspace IP allowlist". It was not retried or worked around. The listing returns empty source and destination, so target branches, diff sizes and comments are not covered.
- **Merge dates** come from the local merge commit (412 of 438). (*) marks the listing's last-updated date, an upper bound on the merge date. Where both exist they agree for 402 of 412.
- [V] 410 merge commits are reachable from the default branch in the local clone (dcb-connector's is `development`). 2 are not: one each in nsdl-pb-customer-service and s3-config-deployer. 26 could not be checked: no clone of leap-auth-service, bedrock-iam or oa-lending-offers-service (20), or no matching merge commit (6). Merged does not prove deployed.

## By repository and by month created

| repo | merged | open | declined | total |
|---|---|---|---|---|
| customer-service | 55 | 1 | 22 | 78 |
| transaction | 52 | 0 | 8 | 60 |
| sme-service | 49 | 6 | 5 | 60 |
| weir | 48 | 2 | 12 | 62 |
| bharat-agent-onboarding | 43 | 0 | 3 | 46 |
| bharat-vas | 43 | 3 | 14 | 60 |
| niyo-nsdl-pb-customer-service | 26 | 1 | 2 | 29 |
| ledger-service | 24 | 1 | 13 | 38 |
| inventory-manager | 15 | 1 | 5 | 21 |
| utils | 14 | 3 | 5 | 22 |
| unified-connectivity-services | 13 | 2 | 2 | 17 |
| dcb-master | 12 | 0 | 6 | 18 |
| nsdl-pb-customer-service | 10 | 1 | 5 | 16 |
| oa-lending-offers-service | 8 | 0 | 1 | 9 |
| leap-auth-service | 7 | 1 | 1 | 9 |
| bedrock-iam | 5 | 0 | 1 | 6 |
| civic-data-hub | 4 | 0 | 0 | 4 |
| dcb-connector | 3 | 0 | 0 | 3 |
| s3-config-deployer | 2 | 0 | 0 | 2 |
| bharat-s3-config-deployer | 1 | 0 | 0 | 1 |
| bharat-ybl-pb-customer-service | 1 | 1 | 0 | 2 |
| niyo-nsdl-pb-lambda | 1 | 0 | 1 | 2 |
| nsdl-pb-cron-lambda | 1 | 0 | 1 | 2 |
| reward-engine | 1 | 1 | 2 | 4 |
| dcb-opb-bff | 0 | 0 | 3 | 3 |
| dcb-opb-onboarding | 0 | 1 | 2 | 3 |
| nc-node-logger | 0 | 1 | 0 | 1 |
| pdf-convertor | 0 | 1 | 0 | 1 |
| recharge-and-billpay | 0 | 2 | 1 | 3 |
| support-service | 0 | 1 | 0 | 1 |

| month | merged | open | declined | total |
|---|---|---|---|---|
| 2024-12 | 3 | 0 | 1 | 4 |
| 2025-01 | 16 | 0 | 1 | 17 |
| 2025-02 | 24 | 1 | 1 | 26 |
| 2025-03 | 7 | 0 | 3 | 10 |
| 2025-04 | 10 | 0 | 2 | 12 |
| 2025-05 | 14 | 1 | 2 | 17 |
| 2025-06 | 20 | 0 | 8 | 28 |
| 2025-07 | 28 | 1 | 6 | 35 |
| 2025-08 | 6 | 0 | 7 | 13 |
| 2025-09 | 18 | 0 | 1 | 19 |
| 2025-10 | 5 | 1 | 6 | 12 |
| 2025-11 | 7 | 1 | 2 | 10 |
| 2025-12 | 11 | 1 | 1 | 13 |
| 2026-01 | 16 | 0 | 7 | 23 |
| 2026-02 | 11 | 1 | 2 | 14 |
| 2026-03 | 14 | 0 | 6 | 20 |
| 2026-04 | 43 | 1 | 5 | 49 |
| 2026-05 | 26 | 1 | 2 | 29 |
| 2026-06 | 4 | 4 | 4 | 12 |
| 2026-07 | 14 | 3 | 2 | 19 |
| 2026-08 | 24 | 0 | 4 | 28 |
| 2026-09 | 38 | 0 | 14 | 52 |
| 2026-10 | 32 | 4 | 8 | 44 |
| 2026-11 | 26 | 1 | 8 | 35 |
| 2026-12 | 21 | 9 | 12 | 42 |

## Reviews
- [V] Formal reviewer in the window: **0** (0 open, 0 declined, 0 merged). All time: 2 merged PRs, both from 2023, neither marked approved by him (sa-utkarsh-customer-service #102, nc-risk-engine #128).
- [V] Also checked participants on 340 in-window PRs by two teammates (Rakshith D 279, Vishal Jamdade 61): he appears on none. Other authors' PRs were not checked, so informal comments or approvals elsewhere are possible.
- Do not claim a PR-review record from Bitbucket data.
- [V] Approvals on his 438 merged PRs: Rakshith D 394, Vishal Jamdade 24. He approved 70 of his own; on 3 his was the only approval, and 5 have none.

## Significant merged PRs
Selection is a judgement from titles [I]; the table data is [V].

### Savings Jar (dcb-master monorepo, dcb-connector)

| Merged | Repo | PR | Title | Merge commit |
|---|---|---|---|---|
| 2026-07-01 | dcb-connector | [#101](https://bitbucket.org/ninjafactory/dcb-connector/pull-requests/101) | GO-39350: added lienCountry field for mark lien api | c5676fa |
| 2026-07-02 | dcb-connector | [#102](https://bitbucket.org/ninjafactory/dcb-connector/pull-requests/102) | GO-39350: added lienCountry to lien-modify api | 7ba9898 |
| 2026-07-06 | dcb-connector | [#103](https://bitbucket.org/ninjafactory/dcb-connector/pull-requests/103) | GO-39350: added newLien field in lien modify api | c31cd8e |
| 2026-12-02 | dcb-master | [#555](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/555) | GO-50457: Jar on the monorepo, switched off (JAR_FEATURE_ENABLED) | 2c66e52b1 |
| 2026-12-02 | dcb-master | [#857](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/857) | GO-50457: jar review follow-ups from PR #856 (index ownership, stale-PENDING alert, stale comments) | a72371bdd |
| 2026-12-08 | dcb-master | [#871](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/871) | GO-50457: answer a known x-client-reference-id before the OTP check | be718d989 |
| 2026-12-21 | dcb-master | [#923](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/923) | GO-50457: switch Savings Jar on in prod, gated on app OS and version | 6a5452fb9 |
| 2026-12-22 | dcb-master | [#928](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/928) | GO-50457: Jar index docs match prod, and a coded 403 for unsupported apps | 30625e790 |
| 2026-12-22 | dcb-master | [#934](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/934) | GO-50457: Jar queries use find / countDocuments / distinct, no aggregate (prod CSFLE 500) | e002f488e |
| 2026-12-23 | dcb-master | [#939](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/939) | GO-50457: Show the live jar card on the balance tile and attribute jar writes to appUserId | 131f33431 |

### YES Bank (YBL): host retirement, fund-transfer settlement, PPI onboarding

| Merged | Repo | PR | Title | Merge commit |
|---|---|---|---|---|
| 2026-09-18 | customer-service | [#287](https://bitbucket.org/ninjafactory/customer-service/pull-requests/287) | BHAR-937: skip the card host call for banks routed to an unreachable switch host | bec84dc09 |
| 2026-09-21 | transaction | [#304](https://bitbucket.org/ninjafactory/transaction/pull-requests/304) | BHAR-937: settle YSE wallet-to-wallet transfers without calling the retired host | 01d99597d |
| 2026-09-21 | customer-service | [#291](https://bitbucket.org/ninjafactory/customer-service/pull-requests/291) | BHAR-937 bypass yse for account closure | 8c9d180bd |
| 2026-11-18 | transaction | [#318](https://bitbucket.org/ninjafactory/transaction/pull-requests/318) | BHAR-1062: Stop direct Yes Bank FT API calls (transfer and status check) | f7ac7cafb |
| 2026-11-24 | transaction | [#319](https://bitbucket.org/ninjafactory/transaction/pull-requests/319) | BHAR-1059: YBL manual fund-transfer settlement (export, upload, guards, alert) | 11a307420 |
| 2026-12-04 | sme-service | [#783](https://bitbucket.org/ninjafactory/sme-service/pull-requests/783) | BHAR-1091: manual settlement of YBL revoke, wallet refund and inward refund payouts | fb7679249 |
| 2026-12-14 | niyo-nsdl-pb-customer-service | [#106](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/106) | BHAR-1048: multi-bank pre-onboarding foundation (Plan 1) | 814b7a2 |
| 2026-12-14 | niyo-nsdl-pb-customer-service | [#107](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/107) | BHAR-1048: release 2 (P1-T14), remove the legacy-null partnerBank fallback | 60fd89c |
| 2026-12-21 | bharat-ybl-pb-customer-service | [#1](https://bitbucket.org/ninjafactory/bharat-ybl-pb-customer-service/pull-requests/1) | BHAR-1098: project setup, rulebook and Spring Boot skeleton for the YES Bank PPI post-onboarding service | f514f56 |
| 2026-12-28 | utils | [#242](https://bitbucket.org/ninjafactory/utils/pull-requests/242) | BHAR-1098: IMS and YES Bank PPI clients: no automatic resend, no secrets in logs, kit check | 5aaa6099 |

### Java and Spring Boot platform upgrades

| Merged | Repo | PR | Title | Merge commit |
|---|---|---|---|---|
| 2025-09-08 | customer-service | [#233](https://bitbucket.org/ninjafactory/customer-service/pull-requests/233) | BHAR-433: update java-17, spring boot 3.5.3 and remove dcb client. | 687667667 |
| 2025-07-04 | ledger-service | [#115](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/115) | BHAR-432: spring boot and java upgrade v2 | 95442b12 |
| 2025-09-17 | transaction | [#267](https://bitbucket.org/ninjafactory/transaction/pull-requests/267) | BHAR-435: upgrade EOL service to spring boot 3.5.3 and Java 17 | ab79282fd |
| 2025-09-18 | unified-connectivity-services | [#60](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/60) | BHAR-436: Java-17 and Spring-Boot-3.5.4 upgrade | ae457b37 |
| 2026-10-09 | nsdl-pb-customer-service | [#92](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/92) | BHAR-971: migrate to Spring Boot 4.1.1 to clear CVE-2026-47884 (spring-webmvc) | 6b6eece |
| 2026-10-21 (*) | bedrock-iam | [#49](https://bitbucket.org/ninjafactory/bedrock-iam/pull-requests/49) | BHAR-988: Spring Boot 4.1.1 + Java 25; drop auth-service-client and retrofit-connector | - |
| 2026-10-29 | inventory-manager | [#65](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/65) | BHAR-991 inventory manager boot4 java25 | c42bc162 |
| 2026-11-18 | transaction | [#313](https://bitbucket.org/ninjafactory/transaction/pull-requests/313) | BHAR-985: spring boot 4 java 25 upgrade | 2aedaa041 |
| 2026-10-28 | ledger-service | [#139](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/139) | BHAR-992: Spring Boot 4.1.2 / Java 25 / Jackson 3 / utils 2.x | c4eb5e2d |
| 2026-10-29 | niyo-nsdl-pb-customer-service | [#104](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/104) | BHAR-995: Spring Boot 4.1.2 and Java 25 (+ BHAR-1029 jib image labels) | e35e618 |
| 2026-11-02 | civic-data-hub | [#10](https://bitbucket.org/ninjafactory/civic-data-hub/pull-requests/10) | BHAR-994: upgrade civic-data-hub to Spring Boot 4.1.2, Java 25 and Jackson 3 | 071b934 |
| 2026-12-01 | reward-engine | [#265](https://bitbucket.org/ninjafactory/reward-engine/pull-requests/265) | GO-51551: upgrade to Spring Boot 4.2.0 and replace DataDog with Micrometer | a7f4e154 |

### Zero-downtime deployment

| Merged | Repo | PR | Title | Merge commit |
|---|---|---|---|---|
| 2026-08-12 | customer-service | [#282](https://bitbucket.org/ninjafactory/customer-service/pull-requests/282) | BHAR-866 zero downtime app level | b71ebc420 |
| 2026-08-13 | transaction | [#299](https://bitbucket.org/ninjafactory/transaction/pull-requests/299) | BHAR-871 zdd transaction service | 64878014b |
| 2026-08-13 | ledger-service | [#136](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/136) | BHAR-870 zdd ledger service | f01d4304 |
| 2026-08-13 | unified-connectivity-services | [#77](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/77) | BHAR-869: App-level zero-downtime deployment | 056ea2d1 |
| 2026-08-19 | sme-service | [#767](https://bitbucket.org/ninjafactory/sme-service/pull-requests/767) | BHAR-877: zero-downtime deploys for sme-api/sme-worker, test discovery fix, passbook error propagation | e9fe16213 |
| 2026-08-19 | inventory-manager | [#63](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/63) | BHAR-876: App-level zero-downtime deployment for IMS | 6b36dfa6 |
| 2026-08-20 (*) | leap-auth-service | [#12](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/12) | BHAR-875 bharat auth zdd | - |
| 2026-09-16 | weir | [#226](https://bitbucket.org/ninjafactory/weir/pull-requests/226) | BHAR-867: implement zero-downtime deployment (ZDD) for weir | f7c6da3b |
| 2026-09-16 (*) | bedrock-iam | [#47](https://bitbucket.org/ninjafactory/bedrock-iam/pull-requests/47) | BHAR-874 bedrock iam zdd | - |
| 2026-09-16 | bharat-vas | [#505](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/505) | BHAR-868 bharat vas zdd | 7ecde82d |

### Auth, reliability and data

| Merged | Repo | PR | Title | Merge commit |
|---|---|---|---|---|
| 2026-11-04 (*) | leap-auth-service | [#19](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/19) | BHAR-1040: auth-service blocks revoked tokens at the APISIX gateway (logout, re-login, new login) | - |
| 2026-11-04 (*) | leap-auth-service | [#20](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/20) | BHAR-1047: verify /jwt/refresh and /jwt/invalidate tokens by their kid | - |
| 2026-11-04 | sme-service | [#782](https://bitbucket.org/ninjafactory/sme-service/pull-requests/782) | BHAR-1033: auth-service calls on Retrofit; previous-session revoke moved to auth-service; logout fixes | 80eb8b3e4 |
| 2026-10-12 | bharat-agent-onboarding | [#108](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/108) | BHAR-971: make the customer-onboard consumer idempotent — skip unknown agents, credit activity at enrollmentAt, log failures once | 2eaee8f |
| 2026-08-17 | transaction | [#300](https://bitbucket.org/ninjafactory/transaction/pull-requests/300) | BHAR-903: add force retry API for inward credits stranded in IN_PROGRESS | ed41fda9e |
| 2026-10-23 | sme-service | [#776](https://bitbucket.org/ninjafactory/sme-service/pull-requests/776) | BHAR-976: Workbench whitelisted account for Classic/Standard corporates (maker-checker) | 8013530f9 |
| 2026-07-27 | sme-service | [#762](https://bitbucket.org/ninjafactory/sme-service/pull-requests/762) | BHAR-852: Block inward, payout & vendor transactions per corporate | 56c2d334b |
| 2026-04-28 | sme-service | [#741](https://bitbucket.org/ninjafactory/sme-service/pull-requests/741) | BHAR-721: added circuit breaker for karza api | becaa429c |
| 2026-10-01 (*) | customer-service | [#283](https://bitbucket.org/ninjafactory/customer-service/pull-requests/283) | BHAR-896: migrate off AWS SDK v1 to AWS SDK v2 | - |
| 2026-06-04 | bharat-vas | [#504](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/504) | BHAR-823: resolved n+1 queries issue in segment_users collection query | f713fe2a |
| 2026-04-14 | weir | [#214](https://bitbucket.org/ninjafactory/weir/pull-requests/214) | BHAR-716: migrate to civic-data-hub for IFSC and pincode APIs | d5814987 |
| 2026-12-28 | weir | [#250](https://bitbucket.org/ninjafactory/weir/pull-requests/250) | BHAR-1104: move weir to Facets (multi-arch build, Facets release, all settings from Facets) | 8ae4b8e2 |

### Agent onboarding, lending, Kafka (2024-12 to 2025)

| Merged | Repo | PR | Title | Merge commit |
|---|---|---|---|---|
| 2025-01-20 | bharat-agent-onboarding | [#41](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/41) | BHAR-148: agent bgv check | 14621b1 |
| 2025-02-04 | bharat-agent-onboarding | [#63](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/63) | BHAR-197: agent-invite and accompanying apis | c9b4114 |
| 2025-03-12 | bharat-agent-onboarding | [#76](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/76) | BHAR-11: apis added for business approval flow | ceb958a |
| 2024-12-19 (*) | oa-lending-offers-service | [#3](https://bitbucket.org/ninjafactory/oa-lending-offers-service/pull-requests/3) | Feature GO-28430 personal loan offer | - |
| 2025-05-12 | ledger-service | [#102](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/102) | BHAR-342: migrated kafka from confluent to self hosted in UAT | eb7ddb3e |
| 2025-05-14 | customer-service | [#220](https://bitbucket.org/ninjafactory/customer-service/pull-requests/220) | BHAR-341: updated the kafka config file | ec90f06df |
| 2025-08-19 | bharat-vas | [#478](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/478) | BHAR-502: updated kafka compression algo to zstd & remove datadog config from BETA, UAT | c4b37b1d |

## Interview cautions
- [V] Jar: #555 merged switched off on 2026-12-02 (122 non-merge commits in it, all his). #923, titled "switch Savings Jar on in prod", merged 2026-12-21, eight days before this report. Deployment and usage were not checked.
- [V] #934 (2026-12-22) names a prod CSFLE 500 on Jar queries, so expect a question on it.
- [V] dcb-master #927 and #941, titled "Uat integration", are promotions that include teammates' commits (7 of 15 and 5 of 10 are his). They count as his PRs but not as wholly his work.
- [V] Earlier Jar PRs in dcb-opb-onboarding and dcb-opb-bff did not merge (#652, #755, #289, #316 declined; onboarding #681 open).
- [V] **No PR title in the window mentions a "SOR migration".** In `transaction/docs/ARCHITECTURE.md:163-169`, SOR is the YES Bank leg reached through `YblSORServiceImpl`. The closest PR groups are the YSE host retirement (BHAR-937), stopping direct YBL fund transfers with manual settlement (BHAR-1062, BHAR-1059, BHAR-1091) and YES Bank PPI onboarding (BHAR-1048, BHAR-1097, BHAR-1098). Which one he means is [I]; ask him.
- [V] YES Bank PPI onboarding is unfinished: niyo-nsdl-pb-customer-service #108 and bharat-ybl-pb-customer-service #2 are OPEN.

## Open PRs
| Created | Repo | PR | Title | Draft |
|---|---|---|---|---|
| 2025-02-27 | recharge-and-billpay | [#61](https://bitbucket.org/ninjafactory/recharge-and-billpay/pull-requests/61) | BHAR-345: updated the kafka config file |  |
| 2025-05-13 | recharge-and-billpay | [#63](https://bitbucket.org/ninjafactory/recharge-and-billpay/pull-requests/63) | BHAR-405: updated notification service domain |  |
| 2025-07-15 | nsdl-pb-customer-service | [#77](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/77) | BHAR-505: decoupled the sync customer onboarding process using SQS |  |
| 2025-10-07 | bharat-vas | [#482](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/482) | BHAR-569: facets deployment |  |
| 2025-11-10 | support-service | [#16](https://bitbucket.org/ninjafactory/support-service/pull-requests/16) | BHAR-200: sonar, trivy, osv,git-secret-scan issues fixed |  |
| 2025-12-08 | ledger-service | [#127](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/127) | BHAR-592: facets deployment |  |
| 2026-02-23 | pdf-convertor | [#20](https://bitbucket.org/ninjafactory/pdf-convertor/pull-requests/20) | BHAR-665: updated pipeline | yes |
| 2026-04-29 | sme-service | [#743](https://bitbucket.org/ninjafactory/sme-service/pull-requests/743) | BHAR-750: notification migration from v1 -> v2 | yes |
| 2026-05-27 | sme-service | [#754](https://bitbucket.org/ninjafactory/sme-service/pull-requests/754) | BHAR-809: refactored DELETE method to POST |  |
| 2026-06-04 | inventory-manager | [#60](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/60) | BHAR-823: optimize MongoDB queries and reduce read latency | yes |
| 2026-06-05 | sme-service | [#755](https://bitbucket.org/ninjafactory/sme-service/pull-requests/755) | BHAR-825: added verifyOtp endpoint |  |
| 2026-06-08 | sme-service | [#757](https://bitbucket.org/ninjafactory/sme-service/pull-requests/757) | BHAR-823: mongodb query optimizations |  |
| 2026-06-29 | unified-connectivity-services | [#75](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/75) | BHAR-829: yes bank ckyc apis added |  |
| 2026-07-06 | utils | [#223](https://bitbucket.org/ninjafactory/utils/pull-requests/223) | BHAR-829 ckyc flow util update | yes |
| 2026-07-08 | dcb-opb-onboarding | [#681](https://bitbucket.org/ninjafactory/dcb-opb-onboarding/pull-requests/681) | GO-39350: jar service |  |
| 2026-07-21 | sme-service | [#760](https://bitbucket.org/ninjafactory/sme-service/pull-requests/760) | BHAR-834: add isMinorOnboardingAllowed corporate flag |  |
| 2026-10-22 | unified-connectivity-services | [#79](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/79) | BHAR-993: Spring Boot 4.2.1, Java 25, Jackson 3 and utils 2.0.x |  |
| 2026-10-23 | leap-auth-service | [#18](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/18) | BHAR-910 servlet mvc | yes |
| 2026-10-28 | utils | [#235](https://bitbucket.org/ninjafactory/utils/pull-requests/235) | BHAR-1010: dependency and plugin cleanup — downgrades, outdated pins, dead config, undeclared deps | yes |
| 2026-10-28 | customer-service | [#302](https://bitbucket.org/ninjafactory/customer-service/pull-requests/302) | BHAR-1032: s2s auth headers, and stop publishing credentials to the audit topic |  |
| 2026-11-27 | bharat-vas | [#521](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/521) | BHAR-1087: restart the worker when a Kafka consumer dies, gate startup and liveness on Mongo/Redis/Kafka, stop logging Kafka credentials | yes |
| 2026-12-03 | reward-engine | [#267](https://bitbucket.org/ninjafactory/reward-engine/pull-requests/267) | GO-50979: KrisFlyer coins-to-miles (redeem, status API, SFTP, SQS listener, request and response jobs, metrics) | yes |
| 2026-12-15 | niyo-nsdl-pb-customer-service | [#108](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/108) | BHAR-1097: YES Bank PPI start endpoint, status listener and cross-bank rule both ways | yes |
| 2026-12-19 | utils | [#240](https://bitbucket.org/ninjafactory/utils/pull-requests/240) | BHAR-1032 mask pii and secrets in logs | yes |
| 2026-12-19 | bharat-ybl-pb-customer-service | [#2](https://bitbucket.org/ninjafactory/bharat-ybl-pb-customer-service/pull-requests/2) | BHAR-1098: YES Bank PPI onboarding journey (every agent step, kit tagging, event, jobs) | yes |
| 2026-12-22 | bharat-vas | [#523](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/523) | BHAR-1100: Node 26, one Dockerfile, ECR CI image and a lint step | yes |
| 2026-12-26 | weir | [#251](https://bitbucket.org/ninjafactory/weir/pull-requests/251) | BHAR-986: port weir from typescript-rest to NestJS 12 on Express 5 | yes |
| 2026-12-28 | sme-service | [#784](https://bitbucket.org/ninjafactory/sme-service/pull-requests/784) | BHAR-1112: Verify PAN with Karza first, fall back to FRS |  |
| 2026-12-28 | nc-node-logger | [#13](https://bitbucket.org/ninjafactory/nc-node-logger/pull-requests/13) | GO-52203: fix two ways one log call can freeze a service (1.2.3) |  |
| 2026-12-29 | weir | [#253](https://bitbucket.org/ninjafactory/weir/pull-requests/253) | BHAR-1115: v2 semi-auth APIs with SIM binding instead of DOB and card last 4 | yes |

## Appendix: all 438 merged PRs, by creation date

| Merged | Repo | PR | Title | Merge commit |
|---|---|---|---|---|
| 2024-12-12 (*) | oa-lending-offers-service | [#2](https://bitbucket.org/ninjafactory/oa-lending-offers-service/pull-requests/2) | Feature GO-28430 personal loan details api | - |
| 2024-12-19 (*) | oa-lending-offers-service | [#3](https://bitbucket.org/ninjafactory/oa-lending-offers-service/pull-requests/3) | Feature GO-28430 personal loan offer | - |
| 2025-01-20 | bharat-agent-onboarding | [#41](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/41) | BHAR-148: agent bgv check | 14621b1 |
| 2025-01-20 | bharat-agent-onboarding | [#53](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/53) | BHAR-148: added validation if document exists on s3 | 9a74a8e |
| 2025-01-21 | customer-service | [#216](https://bitbucket.org/ninjafactory/customer-service/pull-requests/216) | BHAR-210: exposed debit freeze api | d413da8eb |
| 2025-01-21 | weir | [#187](https://bitbucket.org/ninjafactory/weir/pull-requests/187) | BHAR-210: created debit freeze ivr api | 670d5332 |
| 2025-01-20 | bharat-agent-onboarding | [#52](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/52) | BHAR-148: resolved NPE | 631bbbf |
| 2025-01-20 | bharat-agent-onboarding | [#51](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/51) | BHAR-148: resolved PR merge comments | d8b9bf4 |
| 2025-01-20 | bharat-agent-onboarding | [#50](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/50) | Feature BHAR-41 customer onboarding allowed flag | c73faba |
| 2025-01-23 | bharat-agent-onboarding | [#54](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/54) | Feature BHAR-214 biz category field | c3c3e6b |
| 2025-01-23 | weir | [#188](https://bitbucket.org/ninjafactory/weir/pull-requests/188) | BHAR-210: changed internal api key | 5348cd0b |
| 2025-01-22 | bharat-agent-onboarding | [#55](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/55) | BHAR-148: masking pan in bgv | 21c2ce2 |
| 2025-01-24 | weir | [#189](https://bitbucket.org/ninjafactory/weir/pull-requests/189) | BHAR-210: getting last 5 txns only in mini stmnt | d58ddf9e |
| 2025-01-27 | bharat-agent-onboarding | [#57](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/57) | BHAR-255: added agent invite api in app | 4d3f9a9 |
| 2025-02-12 | bharat-agent-onboarding | [#60](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/60) | BHAR-258: feature onboarding activity status and iam status change api | f3aecf6 |
| 2025-01-31 (*) | oa-lending-offers-service | [#4](https://bitbucket.org/ninjafactory/oa-lending-offers-service/pull-requests/4) | Feature GO-28430 personal loan offer | - |
| 2025-02-04 | bharat-agent-onboarding | [#63](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/63) | BHAR-197: agent-invite and accompanying apis | c9b4114 |
| 2025-01-31 (*) | oa-lending-offers-service | [#6](https://bitbucket.org/ninjafactory/oa-lending-offers-service/pull-requests/6) | GO-28430: incase recieved incorrect loan status defaulting to ACTIVE | - |
| 2025-04-17 (*) | oa-lending-offers-service | [#5](https://bitbucket.org/ninjafactory/oa-lending-offers-service/pull-requests/5) | GO-28430: changed the status code of file parse exception | - |
| 2025-02-26 | bharat-agent-onboarding | [#65](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/65) | BHAR-200: fixed sonar issues | 2ae788e |
| 2025-02-05 | bharat-agent-onboarding | [#64](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/64) | BHAR-197: added agent app details search api | e193be9 |
| 2025-02-06 | bharat-vas | [#464](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/464) | BHAR-200: build failure resolved | 6c78af12 |
| 2025-02-06 | bharat-vas | [#463](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/463) | BHAR-200: removed excess logs | f3af736a |
| 2025-02-12 | bharat-agent-onboarding | [#70](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/70) | BHAR-199: replicas set to 2 for prod | 23987ef |
| 2025-02-18 (*) | bharat-agent-onboarding | [#71](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/71) | Feature BHAR-70 use ifsc dump | - |
| 2025-03-03 | bharat-agent-onboarding | [#72](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/72) | BHAR-202: added capture officer photo, shop photo apis | 9b7b5a1 |
| 2025-03-06 | bharat-agent-onboarding | [#74](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/74) | BHAR-307: separated generate jwt token logic | d00335a |
| 2025-03-12 | bharat-agent-onboarding | [#75](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/75) | BHAR-323: added grace period logic for dormant agent | 9dfaefe |
| 2025-03-12 | bharat-agent-onboarding | [#76](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/76) | BHAR-11: apis added for business approval flow | ceb958a |
| 2025-02-26 | bharat-agent-onboarding | [#77](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/77) | BHAR-70: using ifsc dump | c21793d |
| 2025-02-26 | bharat-agent-onboarding | [#80](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/80) | Feature BHAR-298 S3Presigner Connection pool shut down fix | 32ea2d5 |
| 2025-03-18 | bharat-agent-onboarding | [#79](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/79) | BHAR-200: fixed sonar issues | 1e36261 |
| 2025-02-26 | bharat-agent-onboarding | [#78](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/78) | Feature fix sonar code smell issues | 3f70ccc |
| 2025-03-12 | bharat-vas | [#465](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/465) | BHAR-344: refactored the kafka config file | d7c96cbf |
| 2025-05-09 | nsdl-pb-customer-service | [#65](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/65) | BHAR-339: updated the kafka config file | cc62e6d |
| 2025-03-10 | niyo-nsdl-pb-customer-service | [#64](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/64) | BHAR-339: updated the kafka config file | 836bb57 |
| 2025-03-10 | inventory-manager | [#46](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/46) | BHAR-338: migrate kafka from conluent to self managed in UAT | 186067e2 |
| 2025-03-07 | bharat-agent-onboarding | [#82](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/82) | BHAR-337: refactored kafka config file | 89851ce |
| 2025-03-12 | weir | [#190](https://bitbucket.org/ninjafactory/weir/pull-requests/190) | BHAR-339: updated the kafka config file | 2fae95df |
| 2025-05-12 | ledger-service | [#102](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/102) | BHAR-342: migrated kafka from confluent to self hosted in UAT | eb7ddb3e |
| 2025-04-16 | sme-service | [#694](https://bitbucket.org/ninjafactory/sme-service/pull-requests/694) | BHAR-343: updated the kafka config file | a27e65f69 |
| 2025-05-09 | transaction | [#260](https://bitbucket.org/ninjafactory/transaction/pull-requests/260) | BHAR-343: updated the kafka config file | 511072e59 |
| 2025-05-14 | customer-service | [#220](https://bitbucket.org/ninjafactory/customer-service/pull-requests/220) | BHAR-341: updated the kafka config file | ec90f06df |
| 2025-03-04 | bharat-agent-onboarding | [#83](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/83) | BHAR-200: changed error message | 9bd5a4d |
| 2025-03-11 | bharat-agent-onboarding | [#84](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/84) | BHAR-200: resolved NPE due to errorous check | eba9a7c |
| 2025-03-24 | bharat-agent-onboarding | [#85](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/85) | BHAR-200: fixed trivy issues and activity log refactored | f9ae586 |
| 2025-04-28 | bharat-vas | [#466](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/466) | NMB-441: removed test archival statement api and fixed trivy issues | af9d9e5f |
| 2025-03-20 | bharat-agent-onboarding | [#86](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/86) | Prod trivy fixes | 430a57d |
| 2025-03-24 | bharat-agent-onboarding | [#87](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/87) | NMB-441: fixed spring-security-crypto dependency issue | a7cc1d3 |
| 2025-03-25 (*) | oa-lending-offers-service | [#8](https://bitbucket.org/ninjafactory/oa-lending-offers-service/pull-requests/8) | GO-34312: fixed osv vulnerabilities | - |
| 2025-04-16 | inventory-manager | [#47](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/47) | BHAR-338: refactor kafka config file | 39e0aede |
| 2025-04-22 (*) | bharat-vas | [#468](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/468) | Prod NMB-441 fix osv issues | - |
| 2025-04-16 | niyo-nsdl-pb-customer-service | [#68](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/68) | BHAR-339: refactored kafka config file | b18fe76 |
| 2025-04-16 | inventory-manager | [#48](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/48) | BHAR-346: changed dep to fix trivy issues | 9a580e6a |
| 2025-04-16 | sme-service | [#698](https://bitbucket.org/ninjafactory/sme-service/pull-requests/698) | BHAR-346: refactor the kafka config | df6dfaa7e |
| 2025-05-05 (*) | bharat-vas | [#469](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/469) | BHAR-344: refactored kafka config constants | - |
| 2025-04-24 | customer-service | [#226](https://bitbucket.org/ninjafactory/customer-service/pull-requests/226) | BHAR-200: not storing deviceDataXml in db | fc0ece472 |
| 2025-06-16 | weir | [#191](https://bitbucket.org/ninjafactory/weir/pull-requests/191) | BHAR-391: updated nodeJS version to v21.19.1 from 16.15.0 | 39c627d0 |
| 2025-04-30 | customer-service | [#227](https://bitbucket.org/ninjafactory/customer-service/pull-requests/227) | BHAR-386: updated inactivity and monthly service fee | 527026d6d |
| 2025-05-14 | bharat-agent-onboarding | [#88](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/88) | BHAR-392: removed mobileNo from api endpoint paths | b692f87 |
| 2025-05-05 | bharat-vas | [#470](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/470) | Prod migrate uat kafka cluster | 81ba9a89 |
| 2025-05-09 | inventory-manager | [#49](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/49) | BHAR-399: updated the notif service base url for all envs | 83160f5f |
| 2025-05-08 | bharat-agent-onboarding | [#89](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/89) | BHAR-392: changed notif base url in dev and uat, prod and beta were updated already | 680cc9f |
| 2025-05-15 | bharat-vas | [#471](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/471) | BHAR-404: changed notif base url in config files for all envs | 378df116 |
| 2025-05-12 (*) | niyo-nsdl-pb-customer-service | [#71](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/71) | Feature migrate uat kafka cluster | - |
| 2025-05-13 | nsdl-pb-customer-service | [#73](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/73) | BHAR-400: updated notif base url | e662964 |
| 2025-05-15 | sme-service | [#701](https://bitbucket.org/ninjafactory/sme-service/pull-requests/701) | BHAR-407: updated notif base url | 7afa25e3a |
| 2025-05-15 | transaction | [#262](https://bitbucket.org/ninjafactory/transaction/pull-requests/262) | BHAR-410: updated notif base url | 3ddacb036 |
| 2025-05-15 | customer-service | [#229](https://bitbucket.org/ninjafactory/customer-service/pull-requests/229) | BHAR-409: updated notif base url | 4f5fabc89 |
| 2025-05-15 | ledger-service | [#104](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/104) | BHAR-411: updated notif base url | 1e1bc540 |
| 2025-05-15 | weir | [#194](https://bitbucket.org/ninjafactory/weir/pull-requests/194) | BHAR-403: updated notif domain in config | e1b574e4 |
| 2025-06-17 | ledger-service | [#105](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/105) | BHAR-432: update spring boot version | 53493ece |
| 2025-05-26 | inventory-manager | [#50](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/50) | BHAR-428: updated assets transfer with payment API | a9e6fbc4 |
| 2025-06-11 | sme-service | [#702](https://bitbucket.org/ninjafactory/sme-service/pull-requests/702) | BHAR-444 update email notif api impl | e4c209840 |
| 2025-09-08 | customer-service | [#233](https://bitbucket.org/ninjafactory/customer-service/pull-requests/233) | BHAR-433: update java-17, spring boot 3.5.3 and remove dcb client. | 687667667 |
| 2025-06-13 | sme-service | [#704](https://bitbucket.org/ninjafactory/sme-service/pull-requests/704) | BHAR-391: fixed email send logic | 8990948cd |
| 2025-06-17 | bharat-vas | [#476](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/476) | BHAR-391 fix kafka worker setup in BETA | 175b79c6 |
| 2025-06-13 (*) | oa-lending-offers-service | [#10](https://bitbucket.org/ninjafactory/oa-lending-offers-service/pull-requests/10) | GO-37835: updated to spring boot 3.5.0 due to trivy issues | - |
| 2025-06-13 (*) | oa-lending-offers-service | [#9](https://bitbucket.org/ninjafactory/oa-lending-offers-service/pull-requests/9) | GO-37835: set replica zero for all pods | - |
| 2025-06-16 | weir | [#195](https://bitbucket.org/ninjafactory/weir/pull-requests/195) | BHAR-391: fix osv issues | e3a1ed35 |
| 2025-06-17 | ledger-service | [#108](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/108) | BHAR-433: refactored auth whitelist | f4e56e7f |
| 2025-06-17 | ledger-service | [#107](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/107) | BHAR-433: removed the test step from master pipeline | fd3ac679 |
| 2025-06-17 | ledger-service | [#106](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/106) | BHAR-391: added dd jar | b61c3047 |
| 2025-06-17 | bharat-vas | [#477](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/477) | BHAR-391: fixed osv issues | d52ba5d0 |
| 2025-06-18 | sme-service | [#705](https://bitbucket.org/ninjafactory/sme-service/pull-requests/705) | BHAR-400: added logs | f2b079a86 |
| 2025-06-19 | ledger-service | [#110](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/110) | BHAR-400: Revert to stable version (commit 1e1bc54) - Rolling back 50 commits for stability | 7b917a77 |
| 2025-06-19 | sme-service | [#706](https://bitbucket.org/ninjafactory/sme-service/pull-requests/706) | BHAR-400: added search using txnRefNo | 2c521b44c |
| 2025-06-20 | ledger-service | [#111](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/111) | BHAR-400: exposed one api for sync txn via publish to kafka topic | 4e34d1d9 |
| 2025-06-20 | sme-service | [#707](https://bitbucket.org/ninjafactory/sme-service/pull-requests/707) | BHAR-400: removed logs from getNoteFromPayoutsTransactionAndRevokeAndRefund | db447a5ec |
| 2025-06-27 | sme-service | [#708](https://bitbucket.org/ninjafactory/sme-service/pull-requests/708) | BHAR-473: restrict payouts for ifsc in bulk and individual payout | 20897025c |
| 2025-07-04 | ledger-service | [#115](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/115) | BHAR-432: spring boot and java upgrade v2 | 95442b12 |
| 2025-06-25 | bharat-agent-onboarding | [#94](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/94) | BHAR-400: NPE issue fix | 74660e3 |
| 2025-07-07 | utils | [#215](https://bitbucket.org/ninjafactory/utils/pull-requests/215) | BHAR-400: update bharat-yesbank-client | ea48bb48 |
| 2025-09-17 | transaction | [#267](https://bitbucket.org/ninjafactory/transaction/pull-requests/267) | BHAR-435: upgrade EOL service to spring boot 3.5.3 and Java 17 | ab79282fd |
| 2025-07-15 | customer-service | [#235](https://bitbucket.org/ninjafactory/customer-service/pull-requests/235) | BHAR-432: added new yesBank notification client | aacd6b9fa |
| 2025-07-11 | weir | [#196](https://bitbucket.org/ninjafactory/weir/pull-requests/196) | BHAR-486: changed notification template Id for card replaced | 60f5096c |
| 2025-07-11 | transaction | [#268](https://bitbucket.org/ninjafactory/transaction/pull-requests/268) | BHAR-486: added template-id for collect-request-debit-sms | 6da415289 |
| 2025-07-07 | ledger-service | [#117](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/117) | BHAR-432: added readiness and liveliness check | 9773dc37 |
| 2025-08-19 | weir | [#197](https://bitbucket.org/ninjafactory/weir/pull-requests/197) | BHAR-503: updated compression algo to zstd | f3d83a49 |
| 2025-08-19 | bharat-vas | [#478](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/478) | BHAR-502: updated kafka compression algo to zstd & remove datadog config from BETA, UAT | c4b37b1d |
| 2025-07-22 | nsdl-pb-customer-service | [#74](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/74) | BHAR-499: updated compression algo to zstd | 2d4765e |
| 2025-07-22 | niyo-nsdl-pb-customer-service | [#77](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/77) | BHAR-500: updated compression algo to zstd | d481e19 |
| 2025-07-21 | inventory-manager | [#51](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/51) | BHAR-495: changed kafka compression algo to zstd | fcbb4408 |
| 2025-07-21 | bharat-agent-onboarding | [#95](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/95) | BHAR-498: updated comp algo to zstd | a15b164 |
| 2025-07-14 | customer-service | [#237](https://bitbucket.org/ninjafactory/customer-service/pull-requests/237) | BHAR-486 change notification template id | 742c837f3 |
| 2025-07-15 | bharat-vas | [#479](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/479) | BHAR-507 add timeout to acc stmnt worker and lds archival api | 96c43e6c |
| 2025-07-17 | weir | [#198](https://bitbucket.org/ninjafactory/weir/pull-requests/198) | BHAR-400: reduced weir pod to 2 | d5099d5e |
| 2025-07-17 | customer-service | [#238](https://bitbucket.org/ninjafactory/customer-service/pull-requests/238) | BHAR-400: reduced cs-api pod to 2 | 28bc0e157 |
| 2025-07-17 | bharat-vas | [#480](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/480) | BHAR-400: reduced replicas in prod to 2 | 657d8ef1 |
| 2025-07-17 | nsdl-pb-customer-service | [#79](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/79) | BHAR-505: notification API issue resolved for UAT | a1ad62e |
| 2025-07-17 | niyo-nsdl-pb-customer-service | [#78](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/78) | BHAR-518: refactored request body of v2 update customer api | 959ff02 |
| 2025-08-18 | ledger-service | [#120](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/120) | BHAR-497: reduce pod to one & solved trivy osv issues & changed kafka compression algo to zstd & removed unused kafka topics | c3f61197 |
| 2025-07-30 | sme-service | [#717](https://bitbucket.org/ninjafactory/sme-service/pull-requests/717) | BHAR-523: bulk passbook generation flow fixed | 932af41bb |
| 2025-07-23 | sme-service | [#719](https://bitbucket.org/ninjafactory/sme-service/pull-requests/719) | BHAR-524: added serialization and deserialization util to resolve payouts and revoke api issues | 1a32e57bc |
| 2025-07-28 | customer-service | [#239](https://bitbucket.org/ninjafactory/customer-service/pull-requests/239) | BHAR-523: pushing to kafka topic instead of calling levy api | d98ce1e67 |
| 2025-07-22 | sme-service | [#718](https://bitbucket.org/ninjafactory/sme-service/pull-requests/718) | BHAR-512: added no args constructor to resolve model mapper error | 3a8521354 |
| 2025-08-20 | sme-service | [#720](https://bitbucket.org/ninjafactory/sme-service/pull-requests/720) | BHAR-528: hardcoded partnerBankMappingDTO | 9ce351a5a |
| 2025-07-28 | customer-service | [#240](https://bitbucket.org/ninjafactory/customer-service/pull-requests/240) | BHAR-523: excluded COLLECT_REQUEST_CREATION topic from container creation | ffd53596f |
| 2025-07-30 | sme-service | [#721](https://bitbucket.org/ninjafactory/sme-service/pull-requests/721) | BHAR-524: refactored date time deserialization util | b9a04ec69 |
| 2025-07-31 | weir | [#200](https://bitbucket.org/ninjafactory/weir/pull-requests/200) | BHAR-502: updated memory resources in kube-prod | 946b20e8 |
| 2025-07-31 | weir | [#199](https://bitbucket.org/ninjafactory/weir/pull-requests/199) | BHAR-532: removed banner from extended-profile api | aeeec025 |
| 2025-07-31 | sme-service | [#722](https://bitbucket.org/ninjafactory/sme-service/pull-requests/722) | BHAR-531: refactored date time serialization util | fab51dba2 |
| 2025-09-18 | unified-connectivity-services | [#60](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/60) | BHAR-436: Java-17 and Spring-Boot-3.5.4 upgrade | ae457b37 |
| 2025-08-14 | bharat-vas | [#481](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/481) | Prod BHAR-537 remove unused kafka topics | dbecc027 |
| 2025-08-18 | niyo-nsdl-pb-customer-service | [#80](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/80) | BHAR-536: updated kube file & added spring-boot-actuator, readiness, liveliness probe | 84b1800 |
| 2025-08-12 | bharat-agent-onboarding | [#96](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/96) | BHAR-536: updated kube files for beta and prod | 0203d5d |
| 2025-08-19 | sme-service | [#723](https://bitbucket.org/ninjafactory/sme-service/pull-requests/723) | Prod BHAR-537 remove unused kafka topics | ebe36d3cc |
| 2025-08-18 | ledger-service | [#123](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/123) | BHAR-400: fixed trivy issue | 04b04edb |
| 2025-09-10 | customer-service | [#243](https://bitbucket.org/ninjafactory/customer-service/pull-requests/243) | BHAR-429: fixed null pointer exp and upgraded workflow-engine to 1.4-RELEASE | c6b3e539b |
| 2025-09-08 | customer-service | [#242](https://bitbucket.org/ninjafactory/customer-service/pull-requests/242) | BHAR-433: updated workflow-engine version | 816e98f86 |
| 2025-09-08 | customer-service | [#241](https://bitbucket.org/ninjafactory/customer-service/pull-requests/241) | BHAR-433: added dd-java-agent.jar to resouces | 5ef12f15c |
| 2025-09-10 | utils | [#219](https://bitbucket.org/ninjafactory/utils/pull-requests/219) | BHAR-429: workflow engine trivy fix | 5f3106ff |
| 2025-09-09 | utils | [#218](https://bitbucket.org/ninjafactory/utils/pull-requests/218) | BHAR-429: upgraded workflow-engine version | b62c12e3 |
| 2025-09-30 | customer-service | [#244](https://bitbucket.org/ninjafactory/customer-service/pull-requests/244) | BHAR-560: added GET /v1/utility/presignedURL api | b427d869c |
| 2025-09-17 | transaction | [#273](https://bitbucket.org/ninjafactory/transaction/pull-requests/273) | BHAR-435: updated server.tomcat.max-part-count to 50 | 3c5b3f46e |
| 2025-09-17 | transaction | [#272](https://bitbucket.org/ninjafactory/transaction/pull-requests/272) | BHAR-435: removed unncessary tomcat dep | 2a20b04ae |
| 2025-09-17 | transaction | [#271](https://bitbucket.org/ninjafactory/transaction/pull-requests/271) | BHAR-435: resolved dd-java-agent.jar issue | 6fd12a2c2 |
| 2025-09-17 | transaction | [#270](https://bitbucket.org/ninjafactory/transaction/pull-requests/270) | BHAR-435: resolved trivy issues and bitbucket pipeline changes | e09e23977 |
| 2025-09-18 | transaction | [#274](https://bitbucket.org/ninjafactory/transaction/pull-requests/274) | BHAR-435: resolved prod issue | 1225ce5c2 |
| 2025-09-18 | unified-connectivity-services | [#63](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/63) | BHAR-436: fixed dd-java-agent.jar not found issue | db4984c2 |
| 2025-09-18 | unified-connectivity-services | [#62](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/62) | BHAR-436: fixed trivy and dd-agent jar issue | b9622ad5 |
| 2025-09-19 | transaction | [#275](https://bitbucket.org/ninjafactory/transaction/pull-requests/275) | BHAR-500: removed incorrect validations from dtos | ffb681741 |
| 2025-09-19 | customer-service | [#245](https://bitbucket.org/ninjafactory/customer-service/pull-requests/245) | BHAR-500: fixed prod issue - bulk account status update | 376939c60 |
| 2025-09-22 | transaction | [#276](https://bitbucket.org/ninjafactory/transaction/pull-requests/276) | BHAR-500: MultipartException for mailgun api fixed | 1c3daa4e7 |
| 2026-01-22 | niyo-nsdl-pb-customer-service | [#82](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/82) | BHAR-566: facets deployment and move to prod-bharat-facets cluster | e3ca2ce |
| 2026-01-22 | bharat-agent-onboarding | [#97](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/97) | BHAR-575: facets deployment | e9bd77a |
| 2025-10-14 | unified-connectivity-services | [#64](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/64) | BHAR-578: added log | e89bc53c |
| 2025-10-14 | transaction | [#277](https://bitbucket.org/ninjafactory/transaction/pull-requests/277) | BHAR-578: added log | ea5f5b256 |
| 2025-10-14 | sme-service | [#726](https://bitbucket.org/ninjafactory/sme-service/pull-requests/726) | BHAR-578: update ybl secrets | 727b7badb |
| 2025-10-28 | bharat-agent-onboarding | [#98](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/98) | BHAR-580: updated long-codes domain | c50ec97 |
| 2025-10-31 | customer-service | [#246](https://bitbucket.org/ninjafactory/customer-service/pull-requests/246) | BHAR-200 sms fee collect fix | de70616ac |
| 2025-11-12 | civic-data-hub | [#7](https://bitbucket.org/ninjafactory/civic-data-hub/pull-requests/7) | BHAR-585: added lat long fields in pincode resp dto | 5684938 |
| 2025-11-19 | bharat-vas | [#484](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/484) | BHAR-589: fixed trivy issues | 7a1886b3 |
| 2025-11-13 | niyo-nsdl-pb-customer-service | [#83](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/83) | BHAR-200: updated base image | db4036b |
| 2025-11-20 | transaction | [#278](https://bitbucket.org/ninjafactory/transaction/pull-requests/278) | BHAR-597: added virtual account wallet details API | ea5d33dc2 |
| 2025-11-25 | customer-service | [#247](https://bitbucket.org/ninjafactory/customer-service/pull-requests/247) | BHAR-200: added missing subscription fee API | 8aff97a31 |
| 2025-11-27 | customer-service | [#249](https://bitbucket.org/ninjafactory/customer-service/pull-requests/249) | BHAR-200: fix CustomerAccountSMSFeeListener | 2d24a01d0 |
| 2025-11-27 | customer-service | [#248](https://bitbucket.org/ninjafactory/customer-service/pull-requests/248) | BHAR-200: fix createAccountActivationTrackingActivity method | 4331a0cfb |
| 2025-12-01 | customer-service | [#250](https://bitbucket.org/ninjafactory/customer-service/pull-requests/250) | BHAR-600: added api to raise missing reg. fee | 695e56480 |
| 2025-12-02 | bharat-vas | [#485](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/485) | BHAR-592:  narration changes for account statement | 26d68497 |
| 2025-12-10 | bharat-vas | [#486](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/486) | BHAR-592: updated statement narration builder | 372db497 |
| 2025-12-11 | bharat-vas | [#487](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/487) | BHAR-592: updated statement narration builder | 55219a5b |
| 2025-12-18 | sme-service | [#727](https://bitbucket.org/ninjafactory/sme-service/pull-requests/727) | BHAR-608: updated http method to POST | fcce1b168 |
| 2025-12-24 | ledger-service | [#128](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/128) | BHAR-610: removed new topic creation bean | fbd87fb5 |
| 2026-01-22 | niyo-nsdl-pb-lambda | [#3](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-lambda/pull-requests/3) | BHAR-566: updated NIYO_NSDL_BASE_URL | de4b907 |
| 2025-12-24 | niyo-nsdl-pb-customer-service | [#85](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/85) | BHAR-615: resolved okkttp error | 249631f |
| 2025-12-24 | niyo-nsdl-pb-customer-service | [#84](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/84) | BHAR-615: created internal sync api | ada2a72 |
| 2025-12-26 | niyo-nsdl-pb-customer-service | [#87](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/87) | BHAR-615: refactor async flow | 09b1dc3 |
| 2025-12-26 | niyo-nsdl-pb-customer-service | [#86](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/86) | BHAR-615: update date range logic | 82a3bfb |
| 2026-01-06 | transaction | [#281](https://bitbucket.org/ninjafactory/transaction/pull-requests/281) | BHAR-612: aws postToS3 issue fix | 19dc13cf3 |
| 2026-01-06 | transaction | [#280](https://bitbucket.org/ninjafactory/transaction/pull-requests/280) | BHAR-612: aws postToS3 issue fix | 0217cc5fa |
| 2026-01-06 | transaction | [#279](https://bitbucket.org/ninjafactory/transaction/pull-requests/279) | BHAR-611: mailgun path whitelisted | fa925e6fb |
| 2026-01-06 | sme-service | [#728](https://bitbucket.org/ninjafactory/sme-service/pull-requests/728) | BHAR-611: DateTimeUtils changes done | 9aec83674 |
| 2026-01-09 | bharat-vas | [#488](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/488) | BHAR-616: acc statement changes | 7592c2b1 |
| 2026-01-07 | niyo-nsdl-pb-customer-service | [#90](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/90) | BHAR-620: fixed is-internally-synced query | 7361902 |
| 2026-01-07 | niyo-nsdl-pb-customer-service | [#89](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/89) | BHAR-620: added compound index on createdDate and internally-synced flag | 4c14857 |
| 2026-01-07 | niyo-nsdl-pb-customer-service | [#88](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/88) | BHAR-620: internal sync flag check added to internal-sync API | e6026cb |
| 2026-01-07 | transaction | [#282](https://bitbucket.org/ninjafactory/transaction/pull-requests/282) | BHAR-612: removed old impl of postToS3 method | 731ddd90a |
| 2026-01-22 | nsdl-pb-customer-service | [#82](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/82) | BHAR-566: updated url-shortner domain | 5255f5d |
| 2026-01-22 | inventory-manager | [#55](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/55) | BHAR-636: updated bh2 domains for niyo-nsdl | 0b75a5fd |
| 2026-01-21 | s3-config-deployer | [#18](https://bitbucket.org/ninjafactory/s3-config-deployer/pull-requests/18) | BHAR-200: added e2ee configs for prod | 0ed0f54 |
| 2026-01-21 | s3-config-deployer | [#17](https://bitbucket.org/ninjafactory/s3-config-deployer/pull-requests/17) | BHAR-200: added e2ee configs for uat | 2402850 |
| 2026-01-23 | sme-service | [#729](https://bitbucket.org/ninjafactory/sme-service/pull-requests/729) | BHAR-649: fix for emp list download api | 9037098d0 |
| 2026-01-29 | niyo-nsdl-pb-customer-service | [#93](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/93) | BHAR-653: app ver change and osv fixes | bb0e89b |
| 2026-01-29 | niyo-nsdl-pb-customer-service | [#92](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/92) | BHAR-568: app version change forced | 9898dac |
| 2026-02-04 | sme-service | [#731](https://bitbucket.org/ninjafactory/sme-service/pull-requests/731) | BHAR-200: osv scan fixed | 144dc9b49 |
| 2026-02-04 | sme-service | [#730](https://bitbucket.org/ninjafactory/sme-service/pull-requests/730) | BHAR-200: cors whitelisting | d4f4574a0 |
| 2026-02-05 | civic-data-hub | [#8](https://bitbucket.org/ninjafactory/civic-data-hub/pull-requests/8) | GO-44046: added pincode details api | a49bcdf |
| 2026-04-13 | sme-service | [#732](https://bitbucket.org/ninjafactory/sme-service/pull-requests/732) | BHAR-573: facets deployment | c72d907a6 |
| 2026-02-27 | weir | [#205](https://bitbucket.org/ninjafactory/weir/pull-requests/205) | BHAR-662: IMS domain updated and SDLC pipeline fixed | 50f1e3de |
| 2026-02-27 | nsdl-pb-customer-service | [#84](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/84) | BHAR-635: Refactored error handling logic for /bcregistration NSDL Bank API and pdf-converter UAT domain changed | 22132ff |
| 2026-02-25 | bharat-agent-onboarding | [#100](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/100) | BHAR-635: updated pdf-converter domain | 915fe88 |
| 2026-02-27 | weir | [#206](https://bitbucket.org/ninjafactory/weir/pull-requests/206) | BHAR-574: sending x-downstream-context to ims service | c29f7121 |
| 2026-02-27 | nsdl-pb-customer-service | [#85](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/85) | BHAR-635: commented out beta deploy step | 136d00e |
| 2026-02-27 | customer-service | [#253](https://bitbucket.org/ninjafactory/customer-service/pull-requests/253) | BHAR-574: updated IMS domain | c846f0513 |
| 2026-04-13 | inventory-manager | [#57](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/57) | BHAR-574 facet deployment | b2cc3d09 |
| 2026-03-06 | customer-service | [#255](https://bitbucket.org/ninjafactory/customer-service/pull-requests/255) | BHAR-573: internal ims call fixed | 5a556395a |
| 2026-03-09 | unified-connectivity-services | [#66](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/66) | BHAR-678: updated bharat-cardhost-client version | 976f1d2d |
| 2026-03-05 | utils | [#220](https://bitbucket.org/ninjafactory/utils/pull-requests/220) | BHAR-200: cardhost http method changed | e9f60350 |
| 2026-03-09 | customer-service | [#257](https://bitbucket.org/ninjafactory/customer-service/pull-requests/257) | Prod BHAR-574 fix ims internal call | 87a056b0f |
| 2026-03-11 | bharat-agent-onboarding | [#101](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/101) | BHAR-200: moved configs to facets | bdd35f9 |
| 2026-03-12 | niyo-nsdl-pb-customer-service | [#95](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/95) | BHAR-574: moved configs to facets | ac522f6 |
| 2026-03-17 | bharat-vas | [#489](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/489) | BHAR-663: Resolved SDLC issues and updated iam domain | f9d24100 |
| 2026-03-13 | customer-service | [#258](https://bitbucket.org/ninjafactory/customer-service/pull-requests/258) | BHAR-681: updated iam domain and set min app version 211 | d1de61cf6 |
| 2026-03-13 | weir | [#207](https://bitbucket.org/ninjafactory/weir/pull-requests/207) | BHAR-680: updated iam and auth domains | 945b6db7 |
| 2026-03-18 | transaction | [#284](https://bitbucket.org/ninjafactory/transaction/pull-requests/284) | BHAR-685: updated iam domain and resolved SDLC issues | c16eb4e94 |
| 2026-03-18 | transaction | [#285](https://bitbucket.org/ninjafactory/transaction/pull-requests/285) | BHAR-685: removed duplicate key from k8s file | 7b0d2ff92 |
| 2026-03-18 | ledger-service | [#129](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/129) | BHAR-684: domain change | dab89c24 |
| 2026-03-19 | customer-service | [#260](https://bitbucket.org/ninjafactory/customer-service/pull-requests/260) | BHAR-681: updated app version to 213 | 1b1647632 |
| 2026-04-02 | bharat-vas | [#492](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/492) | BHAR-663: lint and format issue fixed | e61e0807 |
| 2026-04-01 | bharat-vas | [#493](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/493) | BHAR-696: otel annotation added | 5c05f928 |
| 2026-04-01 | weir | [#208](https://bitbucket.org/ninjafactory/weir/pull-requests/208) | BHAR-697: otel annotation added | b5400667 |
| 2026-04-01 | unified-connectivity-services | [#67](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/67) | BHAR-701: otel annotation added and fixed trivy issues | 12d9f813 |
| 2026-04-01 | ledger-service | [#131](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/131) | BHAR-700: otel annotation added and fixed trivy issues | a6482e7a |
| 2026-04-01 | transaction | [#286](https://bitbucket.org/ninjafactory/transaction/pull-requests/286) | BHAR-699: otel annotation added and fixed trivy issues | 19ba24102 |
| 2026-04-01 | customer-service | [#261](https://bitbucket.org/ninjafactory/customer-service/pull-requests/261) | BHAR-698: added otel annotation | 13da274cc |
| 2026-04-07 | bharat-vas | [#494](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/494) | BHAR-663: updated aws-sdk from v2 to v3 | e6dbb5a6 |
| 2026-04-08 | weir | [#211](https://bitbucket.org/ninjafactory/weir/pull-requests/211) | BHAR-706: lint and formatter fix | 8f3e60c6 |
| 2026-04-08 (*) | weir | [#210](https://bitbucket.org/ninjafactory/weir/pull-requests/210) | BHAR-706: fixed noisy error logs and upgraded aws sdk v3 | - |
| 2026-04-07 | bharat-vas | [#495](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/495) | BHAR-663: aws sdk v3 fix | 682729a2 |
| 2026-04-10 | weir | [#213](https://bitbucket.org/ninjafactory/weir/pull-requests/213) | BHAR-707: refactored errorMW to not produce duplicate error logs & dropping pincode endpoint | 04a77796 |
| 2026-04-14 | bharat-vas | [#497](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/497) | BHAR-707: pdf-converter domain changed for UAT, deleted pincode APIs, error log MW fix | 5c5c6d0d |
| 2026-04-08 | weir | [#212](https://bitbucket.org/ninjafactory/weir/pull-requests/212) | BHAR-706: aws sdk v3 fix, rbp APIs removed | e92231fd |
| 2026-04-08 | bharat-vas | [#496](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/496) | BHAR-707: changed uat customer bucket | 4b115298 |
| 2026-04-09 | nsdl-pb-customer-service | [#87](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/87) | BHAR-713: updated aws role arn in pipeline | 508c234 |
| 2026-04-09 | nsdl-pb-customer-service | [#86](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/86) | BHAR-713: fixed trivy issues | 77d68b6 |
| 2026-04-10 | weir | [#215](https://bitbucket.org/ninjafactory/weir/pull-requests/215) | BHAR-706: added pincode api for bharat agent app | 5116a1b9 |
| 2026-04-14 | weir | [#214](https://bitbucket.org/ninjafactory/weir/pull-requests/214) | BHAR-716: migrate to civic-data-hub for IFSC and pincode APIs | d5814987 |
| 2026-04-14 | transaction | [#287](https://bitbucket.org/ninjafactory/transaction/pull-requests/287) | BHAR-716: removed ifsc api controller and added civic ifsc api | 8a73c62dd |
| 2026-04-15 | weir | [#218](https://bitbucket.org/ninjafactory/weir/pull-requests/218) | BHAR-706: added http conn pooling to mitigate service restarts | 43825b10 |
| 2026-04-14 | weir | [#217](https://bitbucket.org/ninjafactory/weir/pull-requests/217) | BHAR-706: added try catch in txn api | f0842ac0 |
| 2026-04-14 | weir | [#216](https://bitbucket.org/ninjafactory/weir/pull-requests/216) | BHAR-706: reduce duplicate http calls | 11ba3f38 |
| 2026-04-14 | sme-service | [#734](https://bitbucket.org/ninjafactory/sme-service/pull-requests/734) | BHAR-573: added missing payout api | c0b20f6df |
| 2026-04-14 | sme-service | [#733](https://bitbucket.org/ninjafactory/sme-service/pull-requests/733) | BHAR-573: added missing inward refund api | e5775a652 |
| 2026-04-15 | weir | [#219](https://bitbucket.org/ninjafactory/weir/pull-requests/219) | BHAR-706: refactored the error middleware | c42e263b |
| 2026-04-17 | bharat-vas | [#498](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/498) | BHAR-707: fixed stray axios clients | 35b15e11 |
| 2026-04-17 | customer-service | [#263](https://bitbucket.org/ninjafactory/customer-service/pull-requests/263) | BHAR-718: fixed cs worker error logs | 6d7aeb5a6 |
| 2026-04-17 | customer-service | [#262](https://bitbucket.org/ninjafactory/customer-service/pull-requests/262) | BHAR-718: error log fixes, civic-data-hub pincode api integration | f6307eb3c |
| 2026-04-22 | transaction | [#288](https://bitbucket.org/ninjafactory/transaction/pull-requests/288) | BHAR-719: updated date time format handler | d2a79cd17 |
| 2026-04-20 | customer-service | [#264](https://bitbucket.org/ninjafactory/customer-service/pull-requests/264) | BHAR-718: fixed noisy cs-worker error log | c2ff544f4 |
| 2026-04-22 | weir | [#220](https://bitbucket.org/ninjafactory/weir/pull-requests/220) | BHAR-730: not sending hindi sms | 689d3fe2 |
| 2026-04-22 | customer-service | [#266](https://bitbucket.org/ninjafactory/customer-service/pull-requests/266) | BHAR-718: business exp logged at warn level | 1a37387d3 |
| 2026-04-22 | customer-service | [#265](https://bitbucket.org/ninjafactory/customer-service/pull-requests/265) | BHAR-573: added new sme domain for cs to sme s2s calls | 3e44e8ce7 |
| 2026-04-27 | sme-service | [#735](https://bitbucket.org/ninjafactory/sme-service/pull-requests/735) | BHAR-721: removed unnecessary error logs | a3501ec60 |
| 2026-04-22 | bharat-vas | [#499](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/499) | BHAR-731: sending promo sms in promo time window only | 012e64a7 |
| 2026-04-28 | sme-service | [#741](https://bitbucket.org/ninjafactory/sme-service/pull-requests/741) | BHAR-721: added circuit breaker for karza api | becaa429c |
| 2026-04-27 | sme-service | [#740](https://bitbucket.org/ninjafactory/sme-service/pull-requests/740) | BHAR-721: resolved sme role issue | 2eb8b1439 |
| 2026-04-30 | ledger-service | [#132](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/132) | BHAR-747: enabled prometheus metrics for groundcover | 254d33ff |
| 2026-04-29 | niyo-nsdl-pb-customer-service | [#98](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/98) | BHAR-741: enabled prometheus scrapping | 8efde91 |
| 2026-04-30 | inventory-manager | [#58](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/58) | BHAR-742: enabled prometheus scrapping and deleted old files | ffc6aab4 |
| 2026-04-29 | bharat-agent-onboarding | [#103](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/103) | BHAR-740: enabled prometheus metrics scraping | 37dcfb1 |
| 2026-04-30 | transaction | [#289](https://bitbucket.org/ninjafactory/transaction/pull-requests/289) | Prod BHAR-746 enable prometheus scraping | 8687c17cd |
| 2026-04-30 | unified-connectivity-services | [#68](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/68) | BHAR-746: enabled prometheus scrapping | 3ad136ab |
| 2026-05-06 | bharat-agent-onboarding | [#104](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/104) | BHAR-726: agent invite edit api added | 6aa0f00 |
| 2026-05-05 | transaction | [#291](https://bitbucket.org/ninjafactory/transaction/pull-requests/291) | BHAR-759: added ifsc wb api | 3ec12c9ac |
| 2026-05-11 | unified-connectivity-services | [#69](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/69) | BHAR-763 remove dd and newrelic | 53688e62 |
| 2026-05-21 | sme-service | [#745](https://bitbucket.org/ninjafactory/sme-service/pull-requests/745) | BHAR-767: using civic-data-hub instead of karza for ifsc details retrieval | f443edd5f |
| 2026-05-11 | unified-connectivity-services | [#71](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/71) | BHAR-763: resolved kubernetes pod issue | c4e24f67 |
| 2026-05-11 | unified-connectivity-services | [#70](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/70) | BHAR-763: resolved kubernetes pod issue | 3a7a8a64 |
| 2026-05-12 | bharat-vas | [#501](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/501) | BHAR-774: resolved hpa naming issue | 7415b045 |
| 2026-05-12 | weir | [#222](https://bitbucket.org/ninjafactory/weir/pull-requests/222) | BHAR-775: added HPA for prod kube file | ab5fc676 |
| 2026-05-12 | bharat-vas | [#500](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/500) | BHAR-774: added autoscaling and updated resources in kube file | 4d323612 |
| 2026-05-12 | ledger-service | [#133](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/133) | BHAR-776: added auto-scaling setup and resource optimization | ae82cabe |
| 2026-05-13 | civic-data-hub | [#9](https://bitbucket.org/ninjafactory/civic-data-hub/pull-requests/9) | BHAR-779: Updated spring boot to 3.5.14, removed unused dependencies, enabled prometheus scrapping | 8e02fc2 |
| 2026-05-14 | bharat-vas | [#503](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/503) | BHAR-780: removed datadog and setup prometheus scrapping | c5b7b11c |
| 2026-05-14 | bharat-vas | [#502](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/502) | BHAR-778: upgraded mongoose and mongo driver | a9244468 |
| 2026-05-15 | weir | [#223](https://bitbucket.org/ninjafactory/weir/pull-requests/223) | BHAR-783: using nodejs async local storage | 1e90fef0 |
| 2026-05-15 | weir | [#225](https://bitbucket.org/ninjafactory/weir/pull-requests/225) | BHAR-788: resolved proxy middleware issues | a6a1f254 |
| 2026-05-15 | weir | [#224](https://bitbucket.org/ninjafactory/weir/pull-requests/224) | BHAR-788: removed datadog and impl prometheus metrics scrapping | 3966ec98 |
| 2026-05-25 | transaction | [#293](https://bitbucket.org/ninjafactory/transaction/pull-requests/293) | BHAR-787: removed datadog and impl prometheus metrics scrapping | cf8f11687 |
| 2026-05-25 | customer-service | [#270](https://bitbucket.org/ninjafactory/customer-service/pull-requests/270) | BHAR-786: removed datadog and impl prometheus metrics scrapping | fedb9dde9 |
| 2026-05-19 | sme-service | [#748](https://bitbucket.org/ninjafactory/sme-service/pull-requests/748) | BHAR-784: refresh token api implemented | faef044a6 |
| 2026-05-22 | sme-service | [#750](https://bitbucket.org/ninjafactory/sme-service/pull-requests/750) | BHAR-700: onboarding summary email date fix | 490f917c0 |
| 2026-05-25 | transaction | [#294](https://bitbucket.org/ninjafactory/transaction/pull-requests/294) | BHAR-800: removed dd constants | 74ac23488 |
| 2026-05-27 | utils | [#221](https://bitbucket.org/ninjafactory/utils/pull-requests/221) | BHAR-806: added field to avoid yse host call | 8c238c57 |
| 2026-05-27 | sme-service | [#751](https://bitbucket.org/ninjafactory/sme-service/pull-requests/751) | BHAR-808: added archival statement api | 690d8790c |
| 2026-05-28 | customer-service | [#272](https://bitbucket.org/ninjafactory/customer-service/pull-requests/272) | BHAR-806: added bypassYseHostCall field for account status update api | cbd1789a2 |
| 2026-05-27 | utils | [#222](https://bitbucket.org/ninjafactory/utils/pull-requests/222) | BHAR-806: refactored ActionRequest | e33a9e8b |
| 2026-05-27 | sme-service | [#753](https://bitbucket.org/ninjafactory/sme-service/pull-requests/753) | BHAR-808: allowing archival statement for 1 year | 2face4e5d |
| 2026-06-02 | customer-service | [#274](https://bitbucket.org/ninjafactory/customer-service/pull-requests/274) | BHAR-822: added field to bypass yse host call | 722fbe6c6 |
| 2026-06-04 | bharat-vas | [#504](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/504) | BHAR-823: resolved n+1 queries issue in segment_users collection query | f713fe2a |
| 2026-06-03 | inventory-manager | [#59](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/59) | BHAR-823: changed db config to use majority read concern | 08033d28 |
| 2026-06-04 | niyo-nsdl-pb-customer-service | [#101](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/101) | BHAR-823: resolved slower query issue | a9512a9 |
| 2026-07-01 | dcb-connector | [#101](https://bitbucket.org/ninjafactory/dcb-connector/pull-requests/101) | GO-39350: added lienCountry field for mark lien api | c5676fa |
| 2026-07-02 | dcb-connector | [#102](https://bitbucket.org/ninjafactory/dcb-connector/pull-requests/102) | GO-39350: added lienCountry to lien-modify api | 7ba9898 |
| 2026-07-06 | dcb-connector | [#103](https://bitbucket.org/ninjafactory/dcb-connector/pull-requests/103) | GO-39350: added newLien field in lien modify api | c31cd8e |
| 2026-09-24 | customer-service | [#276](https://bitbucket.org/ninjafactory/customer-service/pull-requests/276) | BHAR-834: expose guardian details in customer summary and kyc-details responses | 7a95acce4 |
| 2026-07-16 | sme-service | [#758](https://bitbucket.org/ninjafactory/sme-service/pull-requests/758) | BHAR-837 payout status wb api | 1e40f5ea7 |
| 2026-07-21 | customer-service | [#277](https://bitbucket.org/ninjafactory/customer-service/pull-requests/277) | BHAR-834 guardian details without sme check | 9ff648b3d |
| 2026-07-22 | customer-service | [#278](https://bitbucket.org/ninjafactory/customer-service/pull-requests/278) | BHAR-834: extract guardian pincode from line1 when blank | 401bebebd |
| 2026-07-22 | sme-service | [#761](https://bitbucket.org/ninjafactory/sme-service/pull-requests/761) | BHAR-751 corp location DELETE api changed to POST | c2bd3d382 |
| 2026-07-27 | sme-service | [#762](https://bitbucket.org/ninjafactory/sme-service/pull-requests/762) | BHAR-852: Block inward, payout & vendor transactions per corporate | 56c2d334b |
| 2026-07-24 | customer-service | [#279](https://bitbucket.org/ninjafactory/customer-service/pull-requests/279) | BHAR-834: require only line1 for guardian address | 805e5de02 |
| 2026-07-27 | sme-service | [#763](https://bitbucket.org/ninjafactory/sme-service/pull-requests/763) | BHAR-852: resolve inward-block corporate by CCRN at YBL validate callback | 0c01b24c6 |
| 2026-08-12 | customer-service | [#282](https://bitbucket.org/ninjafactory/customer-service/pull-requests/282) | BHAR-866 zero downtime app level | b71ebc420 |
| 2026-07-30 | sme-service | [#765](https://bitbucket.org/ninjafactory/sme-service/pull-requests/765) | BHAR-200: mirror Maven Central to work around Bitbucket CI 429 rate-limiting | 8bdbebaf5 |
| 2026-07-30 | sme-service | [#764](https://bitbucket.org/ninjafactory/sme-service/pull-requests/764) | BHAR-200: return non-empty 2xx body on app/auth APIs to fix Kong E2EE | c28085364 |
| 2026-08-04 | transaction | [#295](https://bitbucket.org/ninjafactory/transaction/pull-requests/295) | BHAR-861: txn reversal SMS notification | 716d31217 |
| 2026-08-05 | sme-service | [#766](https://bitbucket.org/ninjafactory/sme-service/pull-requests/766) | BHAR-879: strip whitespace from mobile_no before storing | 2d04e74de |
| 2026-08-06 | transaction | [#296](https://bitbucket.org/ninjafactory/transaction/pull-requests/296) | BHAR-861: fix reversal SMS suppressed by a retired kit id, plus duplicate SMS and ERROR noise | 2b326a913 |
| 2026-08-07 | transaction | [#298](https://bitbucket.org/ninjafactory/transaction/pull-requests/298) | BHAR-861: default the reversal SMS merchant slot to "fund transfer" | 600cc637b |
| 2026-08-17 | unified-connectivity-services | [#76](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/76) | BHAR-849 rupay 499 variant | ac191273 |
| 2026-08-13 | transaction | [#297](https://bitbucket.org/ninjafactory/transaction/pull-requests/297) | BHAR-200: fix misleading log statements across all modules | af0ce3185 |
| 2026-08-11 | utils | [#224](https://bitbucket.org/ninjafactory/utils/pull-requests/224) | BHAR-849: add PRODUCT_2_FREE_ATM tier, fix trivy CVEs, migrate tests to JUnit 5 | 7690a828 |
| 2026-08-19 | bharat-agent-onboarding | [#106](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/106) | BHAR-872 zdd app level | 9417286 |
| 2026-08-18 | niyo-nsdl-pb-customer-service | [#102](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/102) | BHAR-873 zdd app level | e763738 |
| 2026-08-13 | transaction | [#299](https://bitbucket.org/ninjafactory/transaction/pull-requests/299) | BHAR-871 zdd transaction service | 64878014b |
| 2026-08-13 | ledger-service | [#136](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/136) | BHAR-870 zdd ledger service | f01d4304 |
| 2026-08-13 | unified-connectivity-services | [#77](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/77) | BHAR-869: App-level zero-downtime deployment | 056ea2d1 |
| 2026-10-01 (*) | customer-service | [#283](https://bitbucket.org/ninjafactory/customer-service/pull-requests/283) | BHAR-896: migrate off AWS SDK v1 to AWS SDK v2 | - |
| 2026-08-19 | sme-service | [#767](https://bitbucket.org/ninjafactory/sme-service/pull-requests/767) | BHAR-877: zero-downtime deploys for sme-api/sme-worker, test discovery fix, passbook error propagation | e9fe16213 |
| 2026-09-15 | ledger-service | [#137](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/137) | BHAR-870: upgrade to Spring Boot 3.5.16 and clear trivy + osv-scanner findings | 873ea140 |
| 2026-09-16 | weir | [#226](https://bitbucket.org/ninjafactory/weir/pull-requests/226) | BHAR-867: implement zero-downtime deployment (ZDD) for weir | f7c6da3b |
| 2026-08-17 | transaction | [#300](https://bitbucket.org/ninjafactory/transaction/pull-requests/300) | BHAR-903: add force retry API for inward credits stranded in IN_PROGRESS | ed41fda9e |
| 2026-08-19 | inventory-manager | [#63](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/63) | BHAR-876: App-level zero-downtime deployment for IMS | 6b36dfa6 |
| 2026-08-25 | customer-service | [#284](https://bitbucket.org/ninjafactory/customer-service/pull-requests/284) | BHAR-849 new card variant | c552f90f3 |
| 2026-08-17 | transaction | [#301](https://bitbucket.org/ninjafactory/transaction/pull-requests/301) | BHAR-907 inward status update utility | d295d9e6b |
| 2026-08-20 (*) | leap-auth-service | [#12](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/12) | BHAR-875 bharat auth zdd | - |
| 2026-08-25 | utils | [#225](https://bitbucket.org/ninjafactory/utils/pull-requests/225) | BHAR-849 natureofbusiness wire name | 30b4bd3a |
| 2026-09-15 | unified-connectivity-services | [#78](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/78) | BHAR-869: PodDisruptionBudget, topology spread and HPA for ucs across prod, UAT and beta | 3572662a |
| 2026-09-15 | transaction | [#302](https://bitbucket.org/ninjafactory/transaction/pull-requests/302) | BHAR-871 zdd zone spread | f0b1a12c1 |
| 2026-09-09 | niyo-nsdl-pb-customer-service | [#103](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/103) | BHAR-873: correct the probe arithmetic and move the Facets contract into CLAUDE.md | 198ce44 |
| 2026-09-09 | inventory-manager | [#64](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/64) | BHAR-876 inventory manager zdd | fde24f4c |
| 2026-09-15 | customer-service | [#286](https://bitbucket.org/ninjafactory/customer-service/pull-requests/286) | BHAR-866 zero downtime app level | f28a8c492 |
| 2026-09-16 (*) | bedrock-iam | [#47](https://bitbucket.org/ninjafactory/bedrock-iam/pull-requests/47) | BHAR-874 bedrock iam zdd | - |
| 2026-09-16 | bharat-vas | [#505](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/505) | BHAR-868 bharat vas zdd | 7ecde82d |
| 2026-09-16 | weir | [#228](https://bitbucket.org/ninjafactory/weir/pull-requests/228) | BHAR-932: return an explicit verdict from email verify-otp, and split the OTP 409 | 634d806f |
| 2026-09-16 (*) | bedrock-iam | [#48](https://bitbucket.org/ninjafactory/bedrock-iam/pull-requests/48) | BHAR-874: remove hardcoded secrets flagged by the SDLC secret scan | - |
| 2026-09-18 | customer-service | [#287](https://bitbucket.org/ninjafactory/customer-service/pull-requests/287) | BHAR-937: skip the card host call for banks routed to an unreachable switch host | bec84dc09 |
| 2026-09-21 | transaction | [#304](https://bitbucket.org/ninjafactory/transaction/pull-requests/304) | BHAR-937: settle YSE wallet-to-wallet transfers without calling the retired host | 01d99597d |
| 2026-09-21 | transaction | [#310](https://bitbucket.org/ninjafactory/transaction/pull-requests/310) | BHAR-937: carry the billing amount on the synthetic callback | f1e271333 |
| 2026-09-21 | customer-service | [#291](https://bitbucket.org/ninjafactory/customer-service/pull-requests/291) | BHAR-937 bypass yse for account closure | 8c9d180bd |
| 2026-09-21 | transaction | [#309](https://bitbucket.org/ninjafactory/transaction/pull-requests/309) | BHAR-937 yse w2w noop | 337dbfed0 |
| 2026-09-21 | bharat-vas | [#511](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/511) | BHAR-731: cover the SMS quiet-hours window with real clock control | e7046564 |
| 2026-09-21 | weir | [#231](https://bitbucket.org/ninjafactory/weir/pull-requests/231) | BHAR-730: cover the device-binding SMS locale removal and phone masking | 3487a516 |
| 2026-09-21 | bharat-vas | [#510](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/510) | BHAR-592: add unit tests for statement fee narration | ea05a8e5 |
| 2026-09-21 | weir | [#230](https://bitbucket.org/ninjafactory/weir/pull-requests/230) | BHAR-716: cover the civic-data-hub IFSC and pincode migration | d9a48063 |
| 2026-09-21 | transaction | [#308](https://bitbucket.org/ninjafactory/transaction/pull-requests/308) | BHAR-716: test the Civic Data Hub IFSC lookup and its degradation path | 8952f1b31 |
| 2026-09-21 | transaction | [#307](https://bitbucket.org/ninjafactory/transaction/pull-requests/307) | BHAR-861: test the metrics path that guards OTP verification | eadee6bf9 |
| 2026-09-21 | bharat-vas | [#509](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/509) | BHAR-588: add unit tests for YBL statement address and PII masking | 4eca3929 |
| 2026-09-21 | transaction | [#306](https://bitbucket.org/ninjafactory/transaction/pull-requests/306) | BHAR-861: cover the reversal SMS branches the original suite left unreached | 78faea3c4 |
| 2026-09-21 | transaction | [#305](https://bitbucket.org/ninjafactory/transaction/pull-requests/305) | BHAR-486: add tests for the Yes Bank notification tenant routing | c43f35755 |
| 2026-09-21 | weir | [#229](https://bitbucket.org/ninjafactory/weir/pull-requests/229) | BHAR-486: cover the YES Bank SMS tenant routing and re-issued template payloads | c3d015e3 |
| 2026-09-21 | customer-service | [#290](https://bitbucket.org/ninjafactory/customer-service/pull-requests/290) | BHAR-432 / BHAR-486: add tests for the YES BANK notification client and support number | 53cb92bdd |
| 2026-09-21 | customer-service | [#289](https://bitbucket.org/ninjafactory/customer-service/pull-requests/289) | BHAR-792: add tests for the 16+ YBL onboarding age limit | 795ce2348 |
| 2026-09-21 | bharat-vas | [#508](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/508) | BHAR-616: add unit tests for account statement footer and card account label | 85644aa9 |
| 2026-09-28 | weir | [#234](https://bitbucket.org/ninjafactory/weir/pull-requests/234) | BHAR-934 weir uat irsa and bucket | f06482f5 |
| 2026-09-28 | bharat-vas | [#512](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/512) | BHAR-934: point UAT customer bucket at uat-bharat-customer-mum, declare AWS identity in manifests, fix statement-upload failure handling | 4a669d00 |
| 2026-09-24 | customer-service | [#292](https://bitbucket.org/ninjafactory/customer-service/pull-requests/292) | BHAR-942: point YBL customer care at the YES Bank contact details | 1a8d4839c |
| 2026-09-24 | weir | [#236](https://bitbucket.org/ninjafactory/weir/pull-requests/236) | BHAR-944: send the add-payee OTP under the YES Bank header | d749e40f |
| 2026-09-24 | weir | [#235](https://bitbucket.org/ninjafactory/weir/pull-requests/235) | BHAR-942: update customer care contact details in the app FAQ | fe1ccaa3 |
| 2026-09-25 | weir | [#238](https://bitbucket.org/ninjafactory/weir/pull-requests/238) | BHAR-942: correct the YBL support email to support.prepaid@yes.bank.in | 220c8a4d |
| 2026-09-25 | customer-service | [#294](https://bitbucket.org/ninjafactory/customer-service/pull-requests/294) | BHAR-942: correct the YBL support email to support.prepaid@yes.bank.in | 73b3be30b |
| 2026-10-01 | customer-service | [#295](https://bitbucket.org/ninjafactory/customer-service/pull-requests/295) | BHAR-934 customer service s3 bucket fixes | 3461b6aae |
| 2026-09-28 | sme-service | [#772](https://bitbucket.org/ninjafactory/sme-service/pull-requests/772) | BHAR-934: drop uat-niyopay-customer from the commons test fixtures | d6b1ef5ef |
| 2026-09-29 | utils | [#228](https://bitbucket.org/ninjafactory/utils/pull-requests/228) | BHAR-436 eol upgrade yse client | 7b050740 |
| 2026-10-01 (*) | leap-auth-service | [#14](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/14) | BHAR-963: refresh the device-binding cache when a client-based device is bound | - |
| 2026-10-01 | weir | [#239](https://bitbucket.org/ninjafactory/weir/pull-requests/239) | BHAR-963: log the proxied response status in weir's access log | bc13e938 |
| 2026-10-01 | sme-service | [#773](https://bitbucket.org/ninjafactory/sme-service/pull-requests/773) | BHAR-200 bump bouncycastle 1.85 | 17bffde8c |
| 2026-11-05 (*) | leap-auth-service | [#16](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/16) | BHAR-910: correlation id fix | - |
| 2026-10-01 (*) | leap-auth-service | [#15](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/15) | BHAR-963: mirror Central for transitive BOM imports too, via -gs | - |
| 2026-10-01 | customer-service | [#296](https://bitbucket.org/ninjafactory/customer-service/pull-requests/296) | BHAR-934: bump jackson-bom to 2.21.7 to clear blocking SDLC SCA findings | 093d5081d |
| 2026-12-02 | dcb-master | [#555](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/555) | GO-50457: Jar on the monorepo, switched off (JAR_FEATURE_ENABLED) | 2c66e52b1 |
| 2026-10-09 | nsdl-pb-customer-service | [#92](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/92) | BHAR-971: migrate to Spring Boot 4.1.1 to clear CVE-2026-47884 (spring-webmvc) | 6b6eece |
| 2026-10-12 | bharat-agent-onboarding | [#108](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/108) | BHAR-971: make the customer-onboard consumer idempotent — skip unknown agents, credit activity at enrollmentAt, log failures once | 2eaee8f |
| 2026-10-23 | sme-service | [#776](https://bitbucket.org/ninjafactory/sme-service/pull-requests/776) | BHAR-976: Workbench whitelisted account for Classic/Standard corporates (maker-checker) | 8013530f9 |
| 2026-10-16 | bharat-s3-config-deployer | [#3](https://bitbucket.org/ninjafactory/bharat-s3-config-deployer/pull-requests/3) | GO-50590: Copy fixes in YES BANK cross-sell v3 | cc4102f |
| 2026-10-21 (*) | bedrock-iam | [#49](https://bitbucket.org/ninjafactory/bedrock-iam/pull-requests/49) | BHAR-988: Spring Boot 4.1.1 + Java 25; drop auth-service-client and retrofit-connector | - |
| 2026-10-16 | customer-service | [#299](https://bitbucket.org/ninjafactory/customer-service/pull-requests/299) | GO-50590: use source=niyobharat in the Yes Bank unsecured credit card link in every environment | 0a37b63a6 |
| 2026-10-21 (*) | bedrock-iam | [#50](https://bitbucket.org/ninjafactory/bedrock-iam/pull-requests/50) | BHAR-987: export Workbench IAM users as CSV, with role, date and status filters | - |
| 2026-10-19 | sme-service | [#777](https://bitbucket.org/ninjafactory/sme-service/pull-requests/777) | BHAR-990: fix archival corporate statement failing on ZonedDateTime mapping | 3808cc46f |
| 2026-10-29 | inventory-manager | [#65](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/65) | BHAR-991 inventory manager boot4 java25 | c42bc162 |
| 2026-11-20 | transaction | [#316](https://bitbucket.org/ninjafactory/transaction/pull-requests/316) | BHAR-985: fix stale comments and add AI-native docs | b6fe00313 |
| 2026-11-23 | transaction | [#315](https://bitbucket.org/ninjafactory/transaction/pull-requests/315) | BHAR-985: remove unused dependencies and bump to latest stable | b9acf008b |
| 2026-11-23 | transaction | [#314](https://bitbucket.org/ninjafactory/transaction/pull-requests/314) | BHAR-985: remove config keys nothing reads | 0a1e4fb1e |
| 2026-11-18 | transaction | [#313](https://bitbucket.org/ninjafactory/transaction/pull-requests/313) | BHAR-985: spring boot 4 java 25 upgrade | 2aedaa041 |
| 2026-10-22 | utils | [#233](https://bitbucket.org/ninjafactory/utils/pull-requests/233) | BHAR-1009 hyphenate ybl yse client | 767f2afc |
| 2026-10-22 | utils | [#232](https://bitbucket.org/ninjafactory/utils/pull-requests/232) | BHAR-1009: rename ybl_client / yse_client modules to ybl-client / yse-client | 863c1663 |
| 2026-10-23 | sme-service | [#779](https://bitbucket.org/ninjafactory/sme-service/pull-requests/779) | GO-50753: read archived transactions for the payout PDF report | b5004aabf |
| 2026-10-26 | bharat-vas | [#514](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/514) | BHAR-1020: run bharat-vas on the distroless Node 24 base image | 1c6ad4f5 |
| 2026-10-26 | weir | [#240](https://bitbucket.org/ninjafactory/weir/pull-requests/240) | BHAR-1019 sdlc distroless | aee544f6 |
| 2026-10-28 | ledger-service | [#139](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/139) | BHAR-992: Spring Boot 4.1.2 / Java 25 / Jackson 3 / utils 2.x | c4eb5e2d |
| 2026-10-29 | niyo-nsdl-pb-customer-service | [#104](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/104) | BHAR-995: Spring Boot 4.1.2 and Java 25 (+ BHAR-1029 jib image labels) | e35e618 |
| 2026-10-28 | sme-service | [#781](https://bitbucket.org/ninjafactory/sme-service/pull-requests/781) | BHAR-1027: label Jib images, disable legacy root controllers, clean up root pom | 3f7df993c |
| 2026-10-28 | customer-service | [#301](https://bitbucket.org/ninjafactory/customer-service/pull-requests/301) | BHAR-1023: label jib images with source commit, branch and build; bump Spring Boot to 4.1.2 | 2beb55fbd |
| 2026-10-28 | ledger-service | [#141](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/141) | BHAR-1013: stop logging credentials, tokens and customer PII | ed449146 |
| 2026-10-28 | ledger-service | [#140](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/140) | BHAR-992: pin snappy-java 1.1.10.12 and label jib images | e39ae5e0 |
| 2026-10-30 | bharat-agent-onboarding | [#110](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/110) | BHAR-1028: OCI image labels, Spring Boot 4.1.2, Jackson 3, agent tokens via Retrofit and the APISIX gateway | 9ae5394 |
| 2026-11-02 | civic-data-hub | [#10](https://bitbucket.org/ninjafactory/civic-data-hub/pull-requests/10) | BHAR-994: upgrade civic-data-hub to Spring Boot 4.1.2, Java 25 and Jackson 3 | 071b934 |
| 2026-11-02 | nsdl-pb-cron-lambda | [#11](https://bitbucket.org/ninjafactory/nsdl-pb-cron-lambda/pull-requests/11) | BHAR-997: Java 25, Boot 4.1.2-managed deps, Jackson 3, UAT 403 fix, pipeline cleanup | 0aef173 |
| 2026-11-04 | sme-service | [#782](https://bitbucket.org/ninjafactory/sme-service/pull-requests/782) | BHAR-1033: auth-service calls on Retrofit; previous-session revoke moved to auth-service; logout fixes | 80eb8b3e4 |
| 2026-11-04 (*) | leap-auth-service | [#19](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/19) | BHAR-1040: auth-service blocks revoked tokens at the APISIX gateway (logout, re-login, new login) | - |
| 2026-11-04 | bharat-agent-onboarding | [#111](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/111) | BHAR-1043: stop calling the APISIX gateway; auth-service blocks the previous session on mint | 1f27a95 |
| 2026-11-04 (*) | bedrock-iam | [#51](https://bitbucket.org/ninjafactory/bedrock-iam/pull-requests/51) | BHAR-1041: send Workbench logout and re-login revocation to auth-service | - |
| 2026-11-03 | niyo-nsdl-pb-customer-service | [#105](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/105) | BHAR-1000: drop 10MB max-http-request-header-size (Tomcat per-processor buffer retention) | 95d2c6d |
| 2026-11-04 (*) | leap-auth-service | [#20](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/20) | BHAR-1047: verify /jwt/refresh and /jwt/invalidate tokens by their kid | - |
| 2026-11-09 (*) | leap-auth-service | [#21](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/21) | BHAR-1049: correlation id in the MDC field on the gateway-block callback and the rewrite line | - |
| 2026-12-15 | inventory-manager | [#66](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/66) | BHAR-1051: call niyo-nsdl-pb-customer-service on /bharat-onboarding/cs | 46c95d87 |
| 2026-12-14 | niyo-nsdl-pb-customer-service | [#106](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/106) | BHAR-1048: multi-bank pre-onboarding foundation (Plan 1) | 814b7a2 |
| 2026-11-13 | ledger-service | [#143](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/143) | BHAR-1055: remove bulk last-transaction fetch and its topic | f5b9da66 |
| 2026-11-23 | transaction | [#317](https://bitbucket.org/ninjafactory/transaction/pull-requests/317) | BHAR-1055: remove code for Kafka topics deleted from Confluent | 6408e3e56 |
| 2026-11-13 | bharat-vas | [#515](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/515) | BHAR-1055: remove wa.account.statement topic constant and clear SDLC dependency CVEs | 2c1086a4 |
| 2026-11-20 | weir | [#242](https://bitbucket.org/ninjafactory/weir/pull-requests/242) | BHAR-930: build and run weir on Node 26 | 680e87c1 |
| 2026-11-18 | transaction | [#318](https://bitbucket.org/ninjafactory/transaction/pull-requests/318) | BHAR-1062: Stop direct Yes Bank FT API calls (transfer and status check) | f7ac7cafb |
| 2026-11-19 | bharat-vas | [#520](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/520) | BHAR-942: align the YBL statement grievance contact with the app | dcacd0b7 |
| 2026-11-24 | transaction | [#319](https://bitbucket.org/ninjafactory/transaction/pull-requests/319) | BHAR-1059: YBL manual fund-transfer settlement (export, upload, guards, alert) | 11a307420 |
| 2026-11-20 | weir | [#243](https://bitbucket.org/ninjafactory/weir/pull-requests/243) | BHAR-1071: update the FT downtime banner to the new copy (v2 image) | 093e4671 |
| 2026-11-23 | customer-service | [#303](https://bitbucket.org/ninjafactory/customer-service/pull-requests/303) | GO-51289: point the Yes Bank unsecured credit card link at goniyo.com/credit-card | e5891159a |
| 2026-11-24 | weir | [#245](https://bitbucket.org/ninjafactory/weir/pull-requests/245) | BHAR-1056: apply the FT downtime only below app versionCode 251 | 16681e2e |
| 2026-12-21 | inventory-manager | [#67](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/67) | BHAR-1054: bump auth to 2.0.2; keep correlation id and user across outbound calls and fan-outs | bbb12232 |
| 2026-12-21 | ledger-service | [#144](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/144) | BHAR-1054: bump auth to 2.0.2-RELEASE; BHAR-1103: bulk-callback worker reads correlationId first | 6321a87d |
| 2026-11-25 | transaction | [#322](https://bitbucket.org/ninjafactory/transaction/pull-requests/322) | BHAR-1069: bump ucs-client to 3.0.2 so x-api-key is never logged by UCS calls | 2d64be768 |
| 2026-11-25 | utils | [#238](https://bitbucket.org/ninjafactory/utils/pull-requests/238) | BHAR-1069: ucs-client never logs credential headers (3.0.2-RELEASE) | 88cabd54 |
| 2026-12-16 | utils | [#237](https://bitbucket.org/ninjafactory/utils/pull-requests/237) | BHAR-1054: auth: read IAM users whose banks auth lacks; add ICICI_EA_CORPORATE and YBL_RUPAY_SYSTEM_WALLETS | f7de2803 |
| 2026-11-25 | transaction | [#321](https://bitbucket.org/ninjafactory/transaction/pull-requests/321) | BHAR-1069: expose only health and prometheus actuators; worker actuator chain | b108ad837 |
| 2026-11-25 | transaction | [#320](https://bitbucket.org/ninjafactory/transaction/pull-requests/320) | BHAR-1059: read the uploaded results file with a plain GET; summary file without Reason | 6e5ea06ec |
| 2026-11-27 | customer-service | [#306](https://bitbucket.org/ninjafactory/customer-service/pull-requests/306) | BHAR-1085: return 403, not 401, when an authenticated caller lacks a permission | 6ecf1abfb |
| 2026-12-01 | reward-engine | [#265](https://bitbucket.org/ninjafactory/reward-engine/pull-requests/265) | GO-51551: upgrade to Spring Boot 4.2.0 and replace DataDog with Micrometer | a7f4e154 |
| 2026-12-02 | dcb-master | [#857](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/857) | GO-50457: jar review follow-ups from PR #856 (index ownership, stale-PENDING alert, stale comments) | a72371bdd |
| 2026-12-04 | sme-service | [#783](https://bitbucket.org/ninjafactory/sme-service/pull-requests/783) | BHAR-1091: manual settlement of YBL revoke, wallet refund and inward refund payouts | fb7679249 |
| 2026-12-08 | dcb-master | [#871](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/871) | GO-50457: answer a known x-client-reference-id before the OTP check | be718d989 |
| 2026-12-14 | niyo-nsdl-pb-customer-service | [#107](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/107) | BHAR-1048: release 2 (P1-T14), remove the legacy-null partnerBank fallback | 60fd89c |
| 2026-12-21 | bharat-ybl-pb-customer-service | [#1](https://bitbucket.org/ninjafactory/bharat-ybl-pb-customer-service/pull-requests/1) | BHAR-1098: project setup, rulebook and Spring Boot skeleton for the YES Bank PPI post-onboarding service | f514f56 |
| 2026-12-21 | bharat-vas | [#522](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/522) | BHAR-1103: Kafka correlationId header, mongoose 9 upgrade and SDLC unblock | 5c02080b |
| 2026-12-21 | transaction | [#325](https://bitbucket.org/ninjafactory/transaction/pull-requests/325) | BHAR-1103: send x-correlation-id to customer-service; one correlationId Kafka header, caller's value wins | 0074ac3a4 |
| 2026-12-21 | dcb-master | [#923](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/923) | GO-50457: switch Savings Jar on in prod, gated on app OS and version | 6a5452fb9 |
| 2026-12-22 | dcb-master | [#927](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/927) | Uat integration | 7cd009a5f |
| 2026-12-21 | weir | [#247](https://bitbucket.org/ninjafactory/weir/pull-requests/247) | BHAR-1100: name internal base URLs per service and move path prefixes into config | 3242864e |
| 2026-12-22 | dcb-master | [#935](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/935) | Uat integration | 0e6d9f8ad |
| 2026-12-22 | dcb-master | [#934](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/934) | GO-50457: Jar queries use find / countDocuments / distinct, no aggregate (prod CSFLE 500) | e002f488e |
| 2026-12-22 | dcb-master | [#931](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/931) | GO-50457: Raise probe-image-size to 7.5.0 for CVE-2026-134164 (SDLC SCA block) | eeff86668 |
| 2026-12-22 | dcb-master | [#929](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/929) | GO-50457: Raise probe-image-size to 7.5.0 for CVE-2026-134164 (master SDLC block) | 368dd9906 |
| 2026-12-22 | weir | [#248](https://bitbucket.org/ninjafactory/weir/pull-requests/248) | BHAR-1100: corepack no-npm builder and nonroot runtime | 1b7d1d32 |
| 2026-12-22 | dcb-master | [#928](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/928) | GO-50457: Jar index docs match prod, and a coded 403 for unsupported apps | 30625e790 |
| 2026-12-28 | weir | [#250](https://bitbucket.org/ninjafactory/weir/pull-requests/250) | BHAR-1104: move weir to Facets (multi-arch build, Facets release, all settings from Facets) | 8ae4b8e2 |
| 2026-12-23 | dcb-master | [#941](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/941) | Uat integration | 70d65541e |
| 2026-12-23 | dcb-master | [#939](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/939) | GO-50457: Show the live jar card on the balance tile and attribute jar writes to appUserId | 131f33431 |
| 2026-12-28 | utils | [#242](https://bitbucket.org/ninjafactory/utils/pull-requests/242) | BHAR-1098: IMS and YES Bank PPI clients: no automatic resend, no secrets in logs, kit check | 5aaa6099 |

## Appendix: declined PRs (115)

- 2024-12-19 [bharat-agent-onboarding #40](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/40) 
- 2025-01-27 [bharat-agent-onboarding #59](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/59) 
- 2025-02-06 [bharat-vas #462](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/462) 
- 2025-03-03 [nsdl-pb-customer-service #67](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/67) 
- 2025-03-06 [oa-lending-offers-service #7](https://bitbucket.org/ninjafactory/oa-lending-offers-service/pull-requests/7) 
- 2025-03-24 [bharat-vas #467](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/467) 
- 2025-04-17 [transaction #261](https://bitbucket.org/ninjafactory/transaction/pull-requests/261) 
- 2025-04-22 [customer-service #224](https://bitbucket.org/ninjafactory/customer-service/pull-requests/224) 
- 2025-05-08 [recharge-and-billpay #62](https://bitbucket.org/ninjafactory/recharge-and-billpay/pull-requests/62) 
- 2025-05-08 [weir #192](https://bitbucket.org/ninjafactory/weir/pull-requests/192) 
- 2025-06-03 [customer-service #230](https://bitbucket.org/ninjafactory/customer-service/pull-requests/230) 
- 2025-06-09 [customer-service #232](https://bitbucket.org/ninjafactory/customer-service/pull-requests/232) 
- 2025-06-12 [bharat-vas #474](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/474) 
- 2025-06-13 [bharat-vas #475](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/475) 
- 2025-06-19 [ledger-service #109](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/109) 
- 2025-06-23 [ledger-service #114](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/114) BHAR-432: retry upgrade spring boot
- 2025-06-23 [ledger-service #113](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/113) Prod BHAR-432 fix txn sync issue
- 2025-06-23 [ledger-service #112](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/112) Prod BHAR-432 update spring boot version
- 2025-07-08 [transaction #269](https://bitbucket.org/ninjafactory/transaction/pull-requests/269) BHAR-493: updated compression algo to zstd
- 2025-07-08 [sme-service #709](https://bitbucket.org/ninjafactory/sme-service/pull-requests/709) BHAR-496: updated compression algo to zstd
- 2025-07-08 [ledger-service #118](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/118) BHAR-497: updated comp algo to zstd
- 2025-07-08 [customer-service #236](https://bitbucket.org/ninjafactory/customer-service/pull-requests/236) BHAR-492: updated comp algo to zstd
- 2025-07-16 [nsdl-pb-customer-service #78](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/78) BHAR-505: decoupled the sync customer onboarding process
- 2025-07-17 [ledger-service #119](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/119) BHAR-400: reduced lds pod to 1
- 2025-08-07 [utils #217](https://bitbucket.org/ninjafactory/utils/pull-requests/217) BHAR-436 eol upgrade yse client
- 2025-08-11 [unified-connectivity-services #61](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/61) BHAR-436 beta deployment
- 2025-08-12 [niyo-nsdl-pb-customer-service #79](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/79) BHAR-536: updated kube files for beta and prod
- 2025-08-13 [sme-service #724](https://bitbucket.org/ninjafactory/sme-service/pull-requests/724) BHAR-537 remove unused kafka topics
- 2025-08-13 [ledger-service #122](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/122) BHAR-537: removed topic icici.visa.transaction.event
- 2025-08-13 [ledger-service #121](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/121) BHAR-537: removed unused topic - icici.visa.transaction.event
- 2025-08-18 [sme-service #725](https://bitbucket.org/ninjafactory/sme-service/pull-requests/725) BHAR-496: updated compression algo to zstd
- 2025-09-08 [niyo-nsdl-pb-customer-service #81](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-customer-service/pull-requests/81) BHAR-429: added readiness probe to niyo-nsdl
- 2025-10-07 [weir #201](https://bitbucket.org/ninjafactory/weir/pull-requests/201) BHAR-568: facets deployment
- 2025-10-08 [bharat-vas #483](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/483) BHAR-569: facets deployment
- 2025-10-09 [weir #202](https://bitbucket.org/ninjafactory/weir/pull-requests/202) BHAR-568: facets deployment
- 2025-10-09 [nsdl-pb-cron-lambda #10](https://bitbucket.org/ninjafactory/nsdl-pb-cron-lambda/pull-requests/10) BHAR-200: refactored for sonar fix
- 2025-10-13 [ledger-service #124](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/124) BHAR-572: updated bitbucket pipeline for deployment to facets
- 2025-10-14 [ledger-service #125](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/125) BHAR-572: updated bitbucket pipeline for deployment to facets
- 2025-11-18 [ledger-service #126](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/126) BHAR-592: fee collection note changes
- 2025-11-20 [weir #203](https://bitbucket.org/ninjafactory/weir/pull-requests/203) BHAR-568: facets deployment
- 2025-12-15 [nsdl-pb-customer-service #81](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/81) BHAR-200: updated url shortner domain
- 2026-01-20 [inventory-manager #53](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/53) BHAR-636: updated to bh2 domain and fixed sdlc issues
- 2026-01-20 [inventory-manager #52](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/52) BHAR-566: facets domain change
- 2026-01-21 [inventory-manager #54](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/54) BHAR-636: updated bh2 domains for niyo-nsdl
- 2026-01-27 [transaction #283](https://bitbucket.org/ninjafactory/transaction/pull-requests/283) BHAR-571: facets deployment
- 2026-01-27 [inventory-manager #56](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/56) BHAR-574: facets deployment
- 2026-01-27 [nsdl-pb-customer-service #83](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/83) BHAR-635: improved error handling for bcregistration nsdl api
- 2026-01-29 [customer-service #251](https://bitbucket.org/ninjafactory/customer-service/pull-requests/251) BHAR-653: updated app version
- 2026-02-11 [customer-service #252](https://bitbucket.org/ninjafactory/customer-service/pull-requests/252) BHAR-573: updated SME domain
- 2026-02-12 [weir #204](https://bitbucket.org/ninjafactory/weir/pull-requests/204) BHAR-574: ims domain updated
- 2026-03-02 [customer-service #254](https://bitbucket.org/ninjafactory/customer-service/pull-requests/254) BHAR-574: added userid in downstream context in ims internal api
- 2026-03-05 [unified-connectivity-services #65](https://bitbucket.org/ninjafactory/unified-connectivity-services/pull-requests/65) BHAR-200: updated bharat-cardhost-client versiobn
- 2026-03-09 [customer-service #256](https://bitbucket.org/ninjafactory/customer-service/pull-requests/256) BHAR-573: added new sme and ims domain
- 2026-03-12 [customer-service #259](https://bitbucket.org/ninjafactory/customer-service/pull-requests/259) BHAR-574: IMS and SME domain change
- 2026-03-17 [bharat-vas #490](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/490) BHAR-663: file cleanup and formatting and linting fix
- 2026-03-18 [bharat-vas #491](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/491) BHAR-663: linting and formatting issues fixed across IDEs
- 2026-04-03 [weir #209](https://bitbucket.org/ninjafactory/weir/pull-requests/209) BHAR-706: changed log level from error to warn
- 2026-04-23 [customer-service #267](https://bitbucket.org/ninjafactory/customer-service/pull-requests/267) BHAR-718: business logic error and validation error logged at warn level
- 2026-04-29 [sme-service #744](https://bitbucket.org/ninjafactory/sme-service/pull-requests/744) BHAR-573: presigned url fixed
- 2026-04-29 [sme-service #742](https://bitbucket.org/ninjafactory/sme-service/pull-requests/742) BHAR-721: corporate email pending payouts email fixed
- 2026-04-30 [transaction #290](https://bitbucket.org/ninjafactory/transaction/pull-requests/290) BHAR-750: deleted notification v1 impl
- 2026-05-06 [transaction #292](https://bitbucket.org/ninjafactory/transaction/pull-requests/292) BHAR-764: removed notification v1 SMS, migrated to notification v2, and centralized configs
- 2026-05-07 [weir #221](https://bitbucket.org/ninjafactory/weir/pull-requests/221) BHAR-700: added heapsnapshot logic
- 2026-06-01 [customer-service #273](https://bitbucket.org/ninjafactory/customer-service/pull-requests/273) BHAR-812: MongoDB query-level metrics instrumentation
- 2026-06-19 [dcb-opb-onboarding #652](https://bitbucket.org/ninjafactory/dcb-opb-onboarding/pull-requests/652) GO-48034 jar service
- 2026-06-23 [dcb-opb-bff #289](https://bitbucket.org/ninjafactory/dcb-opb-bff/pull-requests/289) GO-48034: jar service apis added
- 2026-06-29 [customer-service #275](https://bitbucket.org/ninjafactory/customer-service/pull-requests/275) BHAR-829 ckyc flow cs apis
- 2026-07-27 [customer-service #280](https://bitbucket.org/ninjafactory/customer-service/pull-requests/280) BHAR-834 card exp date details
- 2026-07-28 [customer-service #281](https://bitbucket.org/ninjafactory/customer-service/pull-requests/281) BHAR-200 zero downtime app level
- 2026-08-04 [dcb-opb-bff #316](https://bitbucket.org/ninjafactory/dcb-opb-bff/pull-requests/316) GO-39350 jar service BFF APIs
- 2026-08-11 [inventory-manager #62](https://bitbucket.org/ninjafactory/inventory-manager/pull-requests/62) BHAR-876 zdd app level
- 2026-08-20 [ledger-service #138](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/138) BHAR-870 zdd pdb topology spread
- 2026-08-20 [customer-service #285](https://bitbucket.org/ninjafactory/customer-service/pull-requests/285) BHAR-866 zdd pdb topology spread
- 2026-09-10 [bedrock-iam #46](https://bitbucket.org/ninjafactory/bedrock-iam/pull-requests/46) BHAR-874 iam zdd
- 2026-09-17 [dcb-opb-onboarding #755](https://bitbucket.org/ninjafactory/dcb-opb-onboarding/pull-requests/755) GO-39350 jar service ONB
- 2026-09-18 [transaction #303](https://bitbucket.org/ninjafactory/transaction/pull-requests/303) BHAR-898: move Redis config to bharat.redis.*, drop dead config, fix env drift
- 2026-09-18 [bharat-vas #507](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/507) BHAR-930 lint format
- 2026-09-18 [bharat-vas #506](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/506) BHAR-200: remove approved + superseded features from bharat-vas
- 2026-09-18 [leap-auth-service #13](https://bitbucket.org/ninjafactory/leap-auth-service/pull-requests/13) BHAR-910 correlation id fix
- 2026-09-18 [customer-service #288](https://bitbucket.org/ninjafactory/customer-service/pull-requests/288) BHAR-935 sim binding
- 2026-09-21 [weir #232](https://bitbucket.org/ninjafactory/weir/pull-requests/232) BHAR-935: proxy the SIM binding endpoints to customer-service
- 2026-09-22 [weir #233](https://bitbucket.org/ninjafactory/weir/pull-requests/233) BHAR-933: bind OTP verification to the recipient, purpose and device it was issued for
- 2026-09-24 [customer-service #293](https://bitbucket.org/ninjafactory/customer-service/pull-requests/293) BHAR-834: check corp-level minor onboarding allowance via SME API
- 2026-09-24 [weir #237](https://bitbucket.org/ninjafactory/weir/pull-requests/237) BHAR-959: build the notification tenant per call, not on the instance
- 2026-09-24 [transaction #311](https://bitbucket.org/ninjafactory/transaction/pull-requests/311) BHAR-200: add the JAXB 2.x runtime so javax.xml.bind Narada calls resolve
- 2026-09-29 [utils #227](https://bitbucket.org/ninjafactory/utils/pull-requests/227) BHAR-600 upgrade levy client
- 2026-09-29 [utils #226](https://bitbucket.org/ninjafactory/utils/pull-requests/226) BHAR-200 utils PII data log removal fixes - ims-connector, auth client, bharat-cardhost-client, bharat-frs-client, bharat-yesbank-client, ybl_client
- 2026-10-01 [customer-service #297](https://bitbucket.org/ninjafactory/customer-service/pull-requests/297) BHAR-200 s2s auth headers
- 2026-10-06 [nsdl-pb-customer-service #91](https://bitbucket.org/ninjafactory/nsdl-pb-customer-service/pull-requests/91) BHAR-971: limit mark-for-sync to accounts created in the last 30 days
- 2026-10-07 [transaction #312](https://bitbucket.org/ninjafactory/transaction/pull-requests/312) BHAR-985: Spring Boot 4.1.1 / Java 25 / Jackson 3 (+ BHAR-898 Redis caches, BHAR-200 manual SOR endpoint)
- 2026-10-12 [bharat-agent-onboarding #109](https://bitbucket.org/ninjafactory/bharat-agent-onboarding/pull-requests/109) BHAR-971: spring boot 4.1.1 + java 25 upgrade
- 2026-10-16 [customer-service #300](https://bitbucket.org/ninjafactory/customer-service/pull-requests/300) GO-50590 ybl ucc cross sell whatsapp
- 2026-10-26 [bharat-vas #513](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/513) BHAR-1019: run bharat-vas on the distroless Node 24 base image
- 2026-10-28 [utils #236](https://bitbucket.org/ninjafactory/utils/pull-requests/236) BHAR-1032: keep PII and secrets out of the utils client logs
- 2026-10-28 [ledger-service #142](https://bitbucket.org/ninjafactory/ledger-service/pull-requests/142) BHAR-992: inject the OTel Java agent from the java25 Instrumentation
- 2026-11-11 [niyo-nsdl-pb-lambda #4](https://bitbucket.org/ninjafactory/niyo-nsdl-pb-lambda/pull-requests/4) BHAR-1052: NIYO_NSDL_BASE_URL on /bharat-onboarding/cs (UAT and prod)
- 2026-11-13 [bharat-vas #519](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/519) BHAR-930: apply Prettier across the repo and gate the pipeline on format:check
- 2026-11-13 [bharat-vas #518](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/518) BHAR-930: replace express-http-context with AsyncLocalStorage
- 2026-11-13 [bharat-vas #517](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/517) BHAR-930: upgrade to ESLint 10, TypeScript 6 and Jest 30
- 2026-11-13 [bharat-vas #516](https://bitbucket.org/ninjafactory/bharat-vas/pull-requests/516) BHAR-930: single multi-target Dockerfile and a full local run of API and worker
- 2026-11-25 [customer-service #305](https://bitbucket.org/ninjafactory/customer-service/pull-requests/305) BHAR-1054: bump auth to 2.0.2-RELEASE
- 2026-11-25 [customer-service #304](https://bitbucket.org/ninjafactory/customer-service/pull-requests/304) BHAR-1054: bump auth to 2.0.2-RELEASE
- 2026-11-30 [dcb-master #840](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/840) GO-50457: Jar on the monorepo, merged switched off (JAR_FEATURE_ENABLED)
- 2026-12-01 [reward-engine #266](https://bitbucket.org/ninjafactory/reward-engine/pull-requests/266) GO-50979: KrisFlyer coins-to-miles (redeem, status API, SFTP, SQS listener, request and response jobs, observability)
- 2026-12-01 [dcb-master #845](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/845) GO-51557: NODE_ENV=development, auth/scc-api test fixes and SDLC overrides
- 2026-12-02 [dcb-master #854](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/854) GO-51557: NODE_ENV=development and auth/scc-api test fixes
- 2026-12-02 [dcb-master #853](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/853) GO-51557: Node 26 everywhere (builder, runtime, pipeline runner)
- 2026-12-07 [reward-engine #269](https://bitbucket.org/ninjafactory/reward-engine/pull-requests/269) GO-50979: platform fixes - S3, one profile per env, Jackson 3, Redis and unused deps removed, dev on LocalStack via spring-boot:run
- 2026-12-08 [dcb-opb-bff #403](https://bitbucket.org/ninjafactory/dcb-opb-bff/pull-requests/403) GO-48705: route UAT onboarding to the monorepo customer-api (full cutover)
- 2026-12-16 [customer-service #307](https://bitbucket.org/ninjafactory/customer-service/pull-requests/307) BHAR-1103: forward the MDC correlation id to transaction
- 2026-12-18 [dcb-master #924](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/924) GO-50457: Simplify the Savings Jar code with no change to app-visible behaviour
- 2026-12-22 [weir #249](https://bitbucket.org/ninjafactory/weir/pull-requests/249) BHAR-1100: ECR CI image, lint step and @types/node 26
- 2026-12-23 [dcb-master #940](https://bitbucket.org/ninjafactory/dcb-master/pull-requests/940) GO-50457: Attribute jar writes to the appUserId, not the email
- 2026-12-24 [utils #241](https://bitbucket.org/ninjafactory/utils/pull-requests/241) BHAR-1108: Stop duplicate and double-run requests in workflow-engine
- 2026-12-28 [weir #252](https://bitbucket.org/ninjafactory/weir/pull-requests/252) BHAR-986: PR tooling check, please ignore
