# LinkedIn profile: what to write in each section

Built from the same checked evidence as the resume and the prep pack. Text in quote blocks is ready to paste.

LinkedIn is public and your employer can see it, so this file is more careful than the resume:

- Partner banks are not named. Niyo's own product names are fine if you prefer them; internal ticket keys, colleague names and outage details are not.
- Nothing is described as "launched" or "migrated" that is not. In-progress work says so.
- No security detail. "Fixed authentication and logging defects" is enough.

---

## 1. Headline (220 characters max)

Recruiters search on this line, so it carries the title and the main keywords.

> Backend Engineer (SDE 2) at Niyo | Java, Spring Boot, Node.js, Kafka, AWS, Kubernetes | Banking and payments systems

Alternative, if you want the role you are aiming for to be visible:

> Senior Backend Engineer | Java, Spring Boot, Node.js, Kafka, MongoDB, AWS | Fintech: banking, payments, distributed systems

## 2. About (2,600 characters max; the first 3 lines show before "see more")

> I build backend systems for banking and payments, where a retry must never move money twice.
>
> Over four years at Niyo I have worked across 12+ production services in Java (Spring Boot) and Node.js (NestJS) on AWS and Kubernetes. The work I enjoy most is at the boundary with a bank's systems, where a call can time out after it has already taken effect and the answer has to be "unknown", never "failed".
>
> Recent work:
>
> • Designed and built the backend for a goal-based savings feature on bank liens: 14 APIs, an idempotent money core with optimistic concurrency and bank-verified retries, and 890+ automated tests. It is enabled in production behind an app-version gate.
>
> • Extended a live customer-onboarding service to support multiple partner banks, rolling a new data model across 1.79M production records with no maintenance window (expand, backfill, contract).
>
> • Built a manual settlement path for fund transfers in 8 days when a partner bank's transfer API became unavailable.
>
> • Standardized graceful rollouts across 12 Kubernetes services. None of the 38 production rollouts we measured overlapped a caller-facing 5xx.
>
> • Tracked down a Node.js API gateway that restarted every 75 minutes: 5 root causes fixed, then 91 days without a restart.
>
> I use AI-assisted development (Claude Code) every day and have adapted review and pull-request workflows for my team's Java and TypeScript codebase. I make the design decisions and own what ships.
>
> Stack: Java, Spring Boot, Node.js, NestJS, TypeScript, Kafka, MongoDB, MySQL, Redis, AWS (EKS, Lambda, S3, SQS), Kubernetes, Prometheus, OpenTelemetry.
>
> BITS Pilani, Goa. Based in Bengaluru.

## 3. Experience

### Niyo

**Title:** Software Development Engineer 2
**Employment type:** Full-time
**Dates:** Dec 2022 – Present
**Location:** Bengaluru, Karnataka, India

Add the promotion as a second position under the same company: Software Development Engineer from Dec 2022, then Software Development Engineer 2 from the September you were promoted. LinkedIn then shows the progression, which reads better than one long entry.

**Description:**

> Backend engineer on Niyo's banking and prepaid products: Java (Spring Boot) and Node.js (NestJS) microservices on AWS and Kubernetes, integrated with partner banks.
>
> • Designed and built the backend for a goal-based savings feature on bank liens: MongoDB schema, 14 APIs, and an idempotent, optimistic-concurrency money core with bank-verified retries so that retries and replays cannot apply twice. 890+ automated tests. Enabled in production behind an app-version gate.
>
> • Extended a live customer-onboarding service to support multiple partner banks, rolling out a new data model across 1.79M production records with no maintenance window.
>
> • Building a Java 25 / Spring Boot 4 onboarding service for a bank-as-system-of-record programme (in development): idempotency keys, recovery from unknown bank outcomes and field-level KMS encryption.
>
> • Built and merged a manual fund-transfer settlement path in 8 days when a partner bank's transfer API became unavailable: batched exports with an atomic claim per transfer, conditional-write result uploads and audit records.
>
> • Standardized graceful rollouts across 12 Kubernetes services (graceful shutdown, health probes, consumer drain, autoscaling). None of the 38 production rollouts measured overlapped a caller-facing 5xx.
>
> • Investigated 26 production issues in 12 months, including a P0 fix merged in under 6 hours and an API gateway restart loop (5 root causes, then 91 days with 0 restarts).
>
> • Migrated 4 services to EKS on Graviton with OIDC-based CI/CD, and moved observability from Datadog to Prometheus and OpenTelemetry.
>
> • Upgraded 8 services to Spring Boot 4 and Java 25; earlier moved 4 services to Java 17 and Spring Boot 3.
>
> • Co-developed the agent onboarding service for a payments-bank programme, including agent background verification with a geo-fenced location check and face match.
>
> • Implemented BFF, customer and transaction microservices in NestJS for a small-finance-bank integration: account opening, KYC, fund transfers and statements.

**Skills to attach to this role (LinkedIn allows 5):** Java, Spring Boot, Node.js, Apache Kafka, Amazon Web Services (AWS)

Two bullets from the resume are left out here. The agent-onboarding business numbers (7 days to 15 minutes, Rs. 12L+ MRR) and the Risk Engine figures could not be confirmed from the repositories. Add them back if you can name their source, because public numbers get questioned.

### Vinculum Solutions

**Title:** Software Development Engineer
**Dates:** Aug 2021 – Feb 2022
**Location:** Noida, Uttar Pradesh, India

> Worked on Vin-eRetail, a warehouse-management SaaS used by 2,000+ warehouses (Java 8, Struts2, MySQL). Optimized 15+ SQL queries, fixed backend bugs and improved application performance in an Agile Scrum team.

## 4. Skills (up to 100; pin the top 3)

Recruiter search matches on these, so use LinkedIn's standard names. Pin the first three.

**Pin:** Java, Spring Boot, Microservices

**Then, in this order:**

- Node.js, NestJS, TypeScript, JavaScript
- Apache Kafka, Distributed Systems, System Design, REST APIs
- MongoDB, MySQL, Redis, Hibernate
- Amazon Web Services (AWS), Amazon EKS, AWS Lambda, Amazon S3, Amazon SQS
- Kubernetes, Docker, CI/CD
- Prometheus, OpenTelemetry, Grafana
- JUnit, Mockito, Jest
- Back-End Web Development, Payments, FinTech

Leave out anything you would not want to be interviewed on.

## 5. Projects

**ParserEngine**
Dates: add your own.
Link: github.com/Kunal-Ladhani/parser-engine

> Built and delivered to a client a secure full-stack property-management platform: file processing, status tracking and searchable dashboards. Java, Spring Boot, Hibernate, MySQL and React/TypeScript, deployed on AWS EC2 behind an NGINX proxy with HTTPS, with S3-backed file storage.

## 6. Education

**Birla Institute of Technology and Science, Pilani (K K Birla Goa Campus)**
Bachelor of Engineering (Honors), Electronics and Instrumentation
Jul 2017 – Jun 2021

Activities and societies: add your own, if any.

## 7. Honors and awards

- **3rd place, Niyothon24** (Niyo): a CLI that scaffolds new Java and TypeScript services to org-wide standard practices.
- **Institute Merit Scholarship** (BITS Pilani): 25% tuition waiver for a top 10 percentile CGPA each semester.

## 8. Featured

Pin two or three items. Good candidates:

- Your site, kunal-ladhani.github.io.
- The ParserEngine repository.
- A short post on one engineering lesson, once you have written it (see section 11).

Do not feature anything from Niyo's internal repositories or documents.

## 9. Settings that matter

- **Custom URL:** you already have linkedin.com/in/kunal-ladhani. Keep it.
- **Location:** Bengaluru, Karnataka, India. Recruiters filter on it.
- **Industry:** Financial Services, or Software Development if you want to be found outside fintech.
- **Open to work:** choose "Recruiters only", not the public green frame. LinkedIn says it tries to hide this from recruiters at your current company but cannot guarantee it.
  - Job titles: Senior Backend Engineer, Backend Engineer, Software Engineer II, Senior Software Engineer.
  - Locations: Bengaluru; Remote (India).
  - Start date and job types: your call.
- **Profile photo and banner:** a clear headshot. A plain banner is fine.

## 10. Recommendations

Ask for two: one from a manager or senior engineer who reviewed your work, and one from someone in product or QA you delivered with. A specific request gets a better result, for example: "Could you write two or three lines about the savings feature backend or the gateway restart investigation?"

## 11. Optional: two post ideas

Posts make the profile look active and give recruiters something to read. Keep them general, with no employer or bank detail.

1. **"A timeout is not a failure."** What to do when a bank call times out after it may have taken effect: treat the outcome as unknown, read the state back, retry only what is safe.
2. **"Expand, backfill, contract."** How to change a unique index on a large live collection without a maintenance window, and where the point of no return really is.

## 12. Before you publish

1. Check your employment agreement and Niyo's social-media policy on naming products and partners.
2. Re-read the three "in development" and "behind an app-version gate" phrases. Update them when the work goes live; do not upgrade them before it does.
