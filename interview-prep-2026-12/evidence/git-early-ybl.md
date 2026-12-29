# Git evidence: early YBL period, 2024-12-01 to 2025-09-30

Engineer: Kunal Ladhani. Built 2026-12-29 from local clones (no `git fetch` was run, so remote state is as of the last fetch).

**Method.** Non-merge commits matching `--author='[Kk]unal'`, by author date, `git log --all`, base repos only. "Merged" means reachable from `origin/HEAD`. PR lists come from first-parent merge commits on the default branch where Kunal is the merge author. Bitbucket and Jira were not queried, so ticket meanings come from diffs and branch names, not ticket text.

**Tags.** [V] = read from git by me. [I] = inferred.

## 1. Headline numbers [V]

- 670 commits authored, 634 on default branches, 36 only on feature branches.
- 92 PR merges on default branches carry his name as merge author. This is a merge count, not proof he authored every PR, though the branch names match his commits. Several are repeat PRs from one branch.
- Commit count is a weak measure here. Many are one-line config, "refactor" or pipeline retries. Do not put it on the resume.

| Repo | Commits | Merged | PR merges | His share of non-merge commits on default branch |
|---|---|---|---|---|
| customer-service (Java) | 170 | 165 | 15 | 165 of 183 |
| ledger-service (Java) | 109 | 109 | 12 | 109 of 121 |
| bharat-vas (Node/TS) | 79 | 77 | 13 | 77 of 81 |
| weir (Node/TS) | 66 | 66 | 13 | 66 of 71 |
| sme-service (Java) | 65 | 65 | 16 | 65 of 119 |
| transaction (Java) | 65 | 65 | 11 | 65 of 79 |
| inventory-manager (Java) | 41 | 41 | 6 | 41 of 48 |
| recharge-and-billpay (Node/TS) | 29 | 0 | 0 | none merged |
| unified-connectivity-services, "UCS" (Java) | 29 | 29 | 3 | 29 of 29 |
| utils (Java libs) | 17 | 17 | 3 | 17 of 18 |
| lambda-java, support-service, bharat-ybl-pb-customer-service | 0 | - | - | - |
| bharat-iam-service, pdf-convertor, notifications, apisix | 0 | - | - | - |

Notes:
- He has commits in bharat-iam-service, pdf-convertor, lambda-java and support-service outside this window. He has none at all in notifications or apisix.
- Six sme-service "commits" are squash-style `Merged in ...` commits with a single parent.
- recharge-and-billpay: all 29 commits sit on `prod-BHAR-405-update-notif-domain`, `feature-migrate-uat-kafka-cluster` and related branches. Whether that branch was deployed directly is unknown.

### Commits per month [V]

| Month | Total | Main repos |
|---|---|---|
| 2024-12 | 0 | none in these repos |
| 2025-01 | 25 | weir 22, customer-service 3 |
| 2025-02 | 21 | bharat-vas 13, others 1-2 each |
| 2025-03 | 14 | bharat-vas 9 |
| 2025-04 | 54 | customer-service 19, inventory-manager 14, bharat-vas 9 |
| 2025-05 | 117 | ledger 42, recharge-and-billpay 28, inventory-manager 23 |
| 2025-06 | 129 | customer-service 49, ledger 32, sme 16, transaction 14 |
| 2025-07 | 174 | customer-service 56, sme 32, ledger 26, transaction 25 |
| 2025-08 | 71 | UCS 20, bharat-vas 18, weir 11 |
| 2025-09 | 65 | customer-service 30, transaction 18, UCS 9 |

## 2. Resume-worthy work

### 2.1 End-of-life Java / Spring Boot upgrades, four services (BHAR-432, 433, 435, 436, 503) - strongest item

Versions read from `pom.xml` on the default branch at each date [V]:

| Service | Before | After (2025-09-30) | Reached default branch |
|---|---|---|---|
| ledger-service | Java 11, Boot 2.7.1 | Java 17, Boot 3.4.7 | 2025-06-17, rolled back 06-19, again 07-04 (PR #115, #117) |
| customer-service | Java 11, Boot 2.1.8 | Java 17, Boot 3.5.5 | 2025-09-08 (PR #233) |
| transaction | Java 11, Boot 2.7.1 | Java 17, Boot 3.5.5 | 2025-09-17 (PR #267) |
| UCS | Java 8, Boot 2.7.1 | Java 17, Boot 3.5.5 | 2025-09-18 (PR #60, #62, #63) |

Net diff size [V]: customer-service 267 files, +7,677/-18,972 (`687667667`); transaction 327 files, +14,541/-17,072 (`ab79282fd`); UCS 216 files, +1,199/-10,301 (`c70b30ef..db4984c2`). These include formatting, deleted dead code and generated files.

What the work involved [V]:
- `javax` to `jakarta` across validation, servlet and JAXB: transaction `7429b52cc`, `bbbfc4a98`; UCS `70b20208`; the shared `bharat-yesbank-client` library in utils `c95c0d7b`.
- Spring Security rewrite, from `WebSecurityConfigurerAdapter` to the new style: transaction `3d847ed5d`; ledger authentication filter and downstream-context decoding `5313fc1e`.
- Swagger replacement (transaction `46c840a14`), Resilience4j for Boot 3 (`144dbbc9c`), Mongo driver and Hibernate config changes.
- Kubernetes readiness and liveness probes on actuator: ledger 07-04 commits, customer-service `8b2affc21`, UCS `6e6b6456`.
- Datadog Java agent fetched from Maven at build time instead of being committed as a jar: transaction `86b91afaf`, UCS `2b073881`.
- UCS: unused modules removed, including the old ICICI client (`71f27b97`, `e1c279d6`).

Not his: the sme-service upgrade (Boot 2.4.2 to 3.5.3) is Rakshith D's, `cc07750bc`, PR #710. He fixed issues after it (2.6). inventory-manager was already on Java 17; he only did 3.3.5 to 3.5.3 bumps (`a10e51dd`, `81627fae`, `27c89b65`, `a7fd07ad`).

### 2.2 Ledger rollback and recovery (BHAR-400), June 2025 - best "tell me about a failure" story

Timeline [V]:
1. 2025-06-17: his Spring Boot upgrade reached master in four PRs the same day (#105 to #108).
2. 2025-06-19 18:08 IST: he reverted to commit `1e1bc54`. Message: "Rolling back 50 commits for stability" (`2de6040e`, 159 files). `git rev-list` confirms 50.
3. Ten minutes later he changed the consumer group ID on the card-transaction callback worker, message "for reprocessing kafka topic" (`d2763db3`). Both merged in PR #110, branch `reprocess-old-records`.
4. 2025-06-20: he added `POST /v1/card-txn/_sync` (`8971c91b`, PR #111). It takes a CSV of customer reference numbers plus a date range and re-runs the transaction refresh for each. It has a configurable row cap (config set to 2,000, code default 100) and one bad row does not stop the batch.
5. 2025-07-04 and 07-07: upgrade re-landed as `spring-boot-upgrade-v2` (#115, #117), now with health probes.

[I] The upgraded worker failed to process or save card-transaction callbacks between 17 and 19 June, and steps 3 and 4 recovered them. Git does not state the symptom, the number of affected transactions or customer impact. **Kunal must supply these from memory.** The regression came from his own upgrade, so tell it that way.

### 2.3 Kafka UAT cluster migration, Confluent Cloud to self-hosted (BHAR-337, 339, 341 to 346)

- Moved **UAT only**. Seven services merged: customer-service, ledger, transaction, sme, inventory-manager, weir, bharat-vas. recharge-and-billpay was prepared (`9fd706c`) but not merged. [V]
- Broker changed from `*.confluent.cloud:9092` to the `base-uat-kafka` host on 9095, with SASL_PLAINTEXT, and per-environment security config in code (`98a79fc34`, `760b3951`, `703a91cb`, `abb0e7060`, `f6f1ddec`). [V]
- February to May 2025; PRs named `feature-migrate-uat-kafka-cluster` or `prod-migrate-uat-kafka-cluster`. [V]
- **Production and beta stayed on Confluent.** Configs at 2025-09-30 in all seven repos still point prod to `confluent.cloud`, and the prod configs I sampled at current HEAD (ledger, customer-service) do too. [V] Do not claim a production Kafka migration from this period.
- Who built the self-hosted cluster is not shown. Cost saving is not shown.

### 2.4 Kafka efficiency (BHAR-492, 495, 502, 503, 537)

- Producers set to zstd in six services: ledger (was gzip, `9ac74e10`), customer-service `4962b15b8`, transaction `fe860e30d`, inventory-manager `7372f8e0`, bharat-vas `31711999`, weir `fb449aea`. No size or cost figure exists in the repos. [V]
- bharat-vas consumer rebalancing (`86147439`): zstd codec registration moved from per-message to module load, message "resolved kafka rebalancing issue". [V] That registration caused the rebalances is his message's implication, not proven.
- Unused topics removed: distinct `com.bharat.vas.*` topic names in `src/constants/events.ts` went from 19 to 6 (`cc655ad6^` to `17bd8ca3`). Also four billpay topics in sme-service and one ICICI topic in ledger (`4f537f26`). [V]
- He removed too much at first: insurance topics and retry logic were restored a day later (`c6912291`, `4a8ac7b8`, `4e4f9dcbf`). [V]

### 2.5 Pod right-sizing, 2025-07-17 (BHAR-400)

Production API replicas [V]: bharat-vas 4 to 2 (`350d8042`), customer-service 3 to 2 (`ef7b0b403`), weir 3 to 2 (`e7c6433b`), ledger 2 to 1 (`93f5b131`). Total 12 to 7. No cost figure or load data in the repos. Ledger on one replica had no redundancy, so expect a question. Ledger and customer-service manifests today use an autoscaler instead of a fixed count.

### 2.6 Features and production fixes

- **IVR debit freeze (BHAR-210, January).** A caller can freeze debits through the Ameyo IVR: weir `PATCH .../debit-freeze-account` (`84b1f35f`) calls a new internal-only customer-service endpoint (`a9dabb7b8`). Also fixed ledger auth for the IVR mini statement and cut it from 10 to 5 transactions (`dcc2c85d`, `13174365`). [V] Weak point: the weir controller does not await the call (`AmeyoIVRController.ts:161` at `5348cd0b`), so the IVR gets success even if the freeze fails. I did not check whether this was fixed later.
- **SMS templates under the YES Bank tenant (BHAR-486, July).** Added a second notification client and moved templates across customer-service (14 commits), transaction (3) and weir (3): `f50739db8`, `c9d51d6db`, `4e1001b42`. [V] The regulatory or DLT reason is [I].
- **SMS-fee collect requests over Kafka (BHAR-523/529, July).** Replaced a synchronous call to the levy service with a publish to a topic (`94c07563f`). [V] The method now returns true once publish is called, so failure handling moved downstream.
- **Payout restriction (BHAR-473, June).** Blocks payouts to IFSC `AIRP0000001` in bulk and individual flows (`45f79f8b1`, `dd5351c47`). [V]
- **Refund note fix (BHAR-400, June).** Added a fallback lookup by transaction reference number (`2c521b44c`). [V]
- **Statement email fix (BHAR-391, June).** S3 key and file name were swapped (`8990948cd`). [V]
- **Post-upgrade sme-service fixes (July).** Date-time parsing on payout approval (BHAR-524: `1a32e57bc`, `c5008c3c6`), invoice listing mapper error (BHAR-512: `2a264e29d`), employee account list (BHAR-510), 31-day cap on bulk passbook generation (`4dec3cf5b`). [V] That the first three came from the upgrade is [I].
- **Bulk account status update (BHAR-500, September).** Code validated the upload, called `reset()` on the stream and reused it. He now reads the file once into bytes (`080bab4c9`, `33d15d523`, PR #245). The old code dated from 2023 (`a04d0f151`), so breakage from the September upgrade is [I].
- **Mailgun webhook and DTO validation (BHAR-435/500, September).** Upload limits and part count (`53320092a`), endpoint whitelist (`62b559c8f`), multipart fix (`913cbae66`), wrong validators removed (`bf5d61143`). [V]
- **Presigned S3 URLs.** inventory-manager asset-transfer payment proof (BHAR-428, PR #50) and customer-service (BHAR-560, PR #244). [V] The customer-service endpoint takes bucket and key from the caller and shows no `@Secured` on the method. Whether other auth covers it was not checked; avoid presenting it as a security win.
- **SMS fee change (BHAR-386).** Rs 10 to Rs 12 before GST (`725e5cc5e`). [V]
- **eKYC data (BHAR-200).** Stopped saving biometric device XML (`198e05301`). [V] Purpose (privacy or storage) is not stated.
- **AWS keys removed from weir manifests (NMB-418, January).** Replaced static keys with a service account (`49f3f003`, `2ee58362`). [V]
- **Notification base URL move (BHAR-399, 403 to 411, May).** Config change across seven services plus the unmerged billpay branch. [V]
- **Vulnerability fixes.** Recurring Trivy and OSV clean-up across most repos, plus Node base image upgrades. [V] No before/after counts in the repos.
- **workflow-engine library (BHAR-429, September).** Dependency upgrade in utils; customer-service tried newer versions and downgraded once (`fa4585f96`). [V]

## 3. Timeline

- **Jan:** IVR debit freeze; weir static AWS keys removed.
- **Feb-Mar:** UAT Kafka config started; bharat-vas log and dependency clean-up.
- **Apr:** UAT Kafka rollout; inventory-manager vulnerability fixes; fee change.
- **May:** Notification URL move; presigned URLs in inventory-manager; ledger upgrade built; billpay build work (unmerged).
- **Jun:** customer-service upgrade built; ledger upgrade shipped, rolled back and recovered; payout restriction.
- **Jul:** Ledger upgrade re-landed; YES Bank SMS templates; zstd; replica cuts; levy over Kafka; sme fixes.
- **Aug:** Unused topics removed; bharat-vas rebalancing and images; UCS upgrade built.
- **Sep:** customer-service, transaction and UCS upgrades merged 8 to 18 September, followed by fix PRs.

## 4. Draft resume lines (only what git supports)

- Upgraded four banking microservices from Java 8/11 and Spring Boot 2.x to Java 17 and Spring Boot 3.x, including the jakarta migration and Spring Security rewrite.
- Rolled back a faulty ledger release, then built a Kafka-based bulk re-sync API and re-released the upgrade in about two weeks.
- Migrated the UAT Kafka setup of seven services from Confluent Cloud to a self-hosted cluster.
- Cut fixed production API replicas from 12 to 7 across four services.
- Built the IVR debit-freeze flow across two services.

## 5. Gaps and cautions

- **Ask Kunal:** ledger incident symptom, transaction count and duration; cost effect of zstd, topic removal and replica cuts; why the Kafka move stopped at UAT.
- **Upgrade rollouts were bumpy.** customer-service needed three follow-up PRs within two days (#241 to #243, Datadog jar) and transaction had six upgrade PRs on 17 and 18 September. Have an answer ready on testing and staged rollout.
- **transaction JWT parsing** (`5a838f4cc`) strips the signature and reads the token as unsigned; the code before it was also unsigned. [V] Upstream verification is assumed, not checked. Do not claim this as security work.
- **Credential exposure to act on.** Plaintext AWS keys remain in weir git history (parent of `49f3f003`, kube manifests). One appeared in my tool output while reading that diff; it is not reproduced here. Confirm the keys were rotated. customer-service `KafkaConfig` also logged the Kafka secret at info level in the versions he edited (`98a79fc34`, `020a6279a`); current state not checked.
- **Jar / YBL SOR migration:** I saw no commit in this window that names it. Look in later periods.
