---
title: Questions MOC
aliases: [Question bank, Behavioural questions, Questions]
type: moc
tags: [moc]
cssclasses: [wide]
summary: "The question bank: 40 generic behavioural questions, 12 fintech questions and 6 hiring-manager questions, each with what is really being assessed, the best stories, an outline, a draft answer, traps and follow-ups."
created: 2026-11-20
updated: 2026-11-20
---

# Questions MOC

**Map:** [[Behavioural Dashboard]] · [[Stories MOC]] · [[Themes MOC]] · [[Behavioural Round Formats]]


> [!abstract] 58 questions in three groups
> Each note names the question behind the question, the trap, two or three stories with the angle each gives, a timed outline and a draft answer. The draft answers are built from your commit history and resume; anything in angle brackets is yours to fill in. Mark a question `outlined` when you have chosen a story and rewritten the outline in your own words, and `rehearsed` when you have answered it aloud, on time, twice.

## Start with these — high priority

[[Tell Me About Yourself]] · [[Walk Me Through Your Resume]] · [[Why Are You Leaving Niyo]] · [[A Project You Are Most Proud Of]] · [[A Time You Failed]] · [[A Production Incident You Handled]] · [[A Conflict With a Teammate]] · [[Handling Ambiguous Requirements]] · [[How You Ensure Code Quality]] · [[A Time You Made a Trade-off]] · [[A Migration You Led]] · [[Your Biggest Weakness]] · [[Taking Ownership of Something Broken]] · [[Do You Have Questions for Us]] · [[Money-Movement Correctness]] · [[Handling PII and Compliance]] · [[Working With a Banking Partner API]] · [[Idempotency in Payments]] · [[Partner Bank Downtime]] · [[The Hardest Bug You Debugged]] · [[A System You Own End to End]]

## Generic — 40

### Introductions and motivation

- [[Tell Me About Yourself]] · **high** — The 90-second opener: three project blocks in chronological order, each with one number, ending on what you want next — it sets the agenda for every follow-up in the… *First story:* [[Configurable Risk Engine with Maker-Checker]].
- [[Walk Me Through Your Resume]] · **high** — The chronological 90-second walk, project block by project block, with a pivot sentence between each — the interviewer is reading your resume while you talk, so your… *First story:* [[Configurable Risk Engine with Maker-Checker]].
- [[Why Are You Leaving Niyo]] · **high** — A growth-framed, two-sentence answer: Niyo gave you end-to-end ownership of banking services; you now want SDE-2 scope — design ownership and a larger system — that the… *First story:* [[Building Bharat Agent Onboarding from Scratch]].
- [[Why This Company]] — A fill-in template plus research checklist: name one thing about their product, one about their engineering, one about the role, and tie each to something you have… *First story:* [[Five Microservices for the Utkarsh Neobank]].
- [[Why SDE-2 Now]] — Prove you already operate at SDE-2 scope — end-to-end service ownership, cross-service migrations, production accountability — so the title is a recognition, not a bet. *First story:* [[Building Bharat Agent Onboarding from Scratch]].
- [[Your Strengths]] — Three strengths, each with one piece of evidence and one sentence on why it matters to this team — end-to-end ownership, changing live systems safely, and range across… *First story:* [[Building Bharat Agent Onboarding from Scratch]].
- [[Your Biggest Weakness]] · **high** — One real weakness with evidence, its cost, and the specific thing you now do about it — with four candidates drawn from your own record so that you pick the true one… *First story:* [[A Mistake I Owned]].
- [[Where You See Yourself in Three Years]] — A direction, not a title: the engineer a team goes to for reliability and architecture decisions — with what you have already done towards it, what you still need, and… *First story:* [[Building Bharat Agent Onboarding from Scratch]].
- [[What Your Manager Would Say About You]] — Two strengths in your manager's words with the evidence they would cite, one real piece of feedback and what you did about it — a scaffold, because only you know what… *First story:* [[Building Bharat Agent Onboarding from Scratch]].
- [[How You Keep Up With Technology]] — Learning through the work first — upgrades, proofs of concept — then deliberate study, with a filter for what is worth your time and one example of something you tried… *First story:* [[AWS SDK v2 to v3 Migration]].
- [[Do You Have Questions for Us]] · **high** — Not a courtesy — the last graded answer. Three questions chosen for the person in front of you, each showing how you think about ownership, reliability and growth, with… *First story:* [[Building Bharat Agent Onboarding from Scratch]].

### Ownership and delivery

- [[A Project You Are Most Proud Of]] · **high** — Your flagship story — agent onboarding, built solo from invite to activation — told as architecture decisions plus business outcome, with the hardest part named before… *First story:* [[Building Bharat Agent Onboarding from Scratch]].
- [[Going Beyond Your Role]] — A gap nobody owned, what it was costing, and what you did about it without dropping your own work — told on the correlation-ID work that followed a two-day silent… *First story:* [[Observability Uplift with Datadog and OpenTelemetry]].
- [[Taking Ownership of Something Broken]] · **high** — Something was failing or neglected and it was not obviously yours — you made it yours, fixed the layer nobody claims, and followed through — told on a consumer group… *First story:* [[Kafka Consumer Rebalancing Incident]].
- [[A Time You Improved a Process]] — Changing how the team works, not just what you shipped — security scanning in every pipeline, correlation IDs in every log, one deployment model across services — with… *First story:* [[Security Remediation Waves]].
- [[A Migration You Led]] · **high** — Inventory, remove dead weight, change one layer at a time, soak, cut over, delete the old path last — told on the ledger service's Java 8 to 17 and Spring Boot 2 to 3… *First story:* [[Ledger Service Java 8 to 17 Migration]].
- [[How You Ensure Code Quality]] · **high** — Quality as layers, cheapest first — design that is testable, gates in the pipeline, review that looks for failure modes, and production signals — each with a real… *First story:* [[Configurable Risk Engine with Maker-Checker]].
- [[How You Estimate Work]] — A method you actually use — break down, separate the unknowns, compare with a similar past piece, pick a milestone that cannot lie, re-estimate out loud — with the… *First story:* [[Spring Boot 3 Migration with Zero Downtime]].
- [[Delivering Under Pressure]] — What you protect and what you cut when time runs out — told on a production workaround for failing bank registrations that worked, was wrong in principle, and was… *First story:* [[NSDL Error Handling and Kafka Retry Hardening]].
- [[Handling Ambiguous Requirements]] · **high** — Turning a one-line ask — 'we need agent onboarding for NSDL' — into a shipped system by finding the real constraints, building the stable core first and designing the… *First story:* [[Building Bharat Agent Onboarding from Scratch]].
- [[Prioritising When Everything Is Urgent]] — Owning a cluster of production services means feature work, security findings, migrations and incidents compete daily — show the rule you use to order them and one week… *First story:* [[Security Remediation Waves]].
- [[A Time You Learned Something Quickly]] — Switching from Java to NestJS in mid-2023 and shipping production services within weeks — the answer shows your learning method, not just that you managed. *First story:* [[Five Microservices for the Utkarsh Neobank]].

### Failure, incidents and judgement

- [[A Time You Failed]] · **high** — A real, bounded failure you owned — a verification bypass left in after UAT testing, or a bulk-sync release that was rolled back — told with the fix, the systemic change… *First story:* [[A Mistake I Owned]].
- [[A Production Incident You Handled]] · **high** — Detect, diagnose, mitigate, fix, prevent — told on the Kafka consumer rebalancing incident in Bharat VAS, with the root cause and the permanent change, not just the… *First story:* [[Kafka Consumer Rebalancing Incident]].
- [[Handling On-Call and Incidents]] — Your order of operations when production breaks — stabilise, tell people, diagnose with evidence, fix, prevent — illustrated with three real incidents and an honest… *First story:* [[Kafka Consumer Rebalancing Incident]].
- [[A Technical Decision You Regret]] — A call that was reasonable at the time and wrong in hindsight — removing a pipeline test step for speed during a migration, or, if it was your decision, a Spring Boot… *First story:* [[Ledger Service Java 8 to 17 Migration]].
- [[A Time You Made a Trade-off]] · **high** — Two real options, what each cost, the one you chose, what you gave up and the signal that would have told you it was wrong — told on Server-Sent Events versus WebSockets… *First story:* [[Real-Time Events with Kafka MSK and SSE]].
- [[Simplifying Something Complex]] — Either making a system simpler or making an idea simpler for a listener — answer the one they mean. The system version is told on moving fifteen-plus SMS message types… *First story:* [[Template-Based SMS Notification System]].
- [[A Time You Missed a Deadline]] — A slipped date you saw coming, flagged early with options, and landed with a smaller scope — they grade the early warning and the re-plan, not the miss. *First story:* [[Pushing Back on Scope or Deadline]].

### People

- [[A Conflict With a Teammate]] · **high** — A technical disagreement with a peer, resolved by making the trade-off explicit and agreeing on how to decide — the interviewer grades the process, not who was right. *First story:* [[Disagreeing with a Product Decision]].
- [[A Disagreement With Your Manager]] — Disagreeing upward with evidence and a proposal, then committing to the call — the test is whether you can be candid with authority without being insubordinate. *First story:* [[Pushing Back on Scope or Deadline]].
- [[A Time You Disagreed With a Product Decision]] — Engineering pushing on a product call with customer or risk evidence, offering a cheaper alternative, and accepting the business owner's final decision — product sense… *First story:* [[Disagreeing with a Product Decision]].
- [[A Time You Pushed Back]] — Saying 'not like this' to a request with a concrete reason and a smaller alternative — caps on bulk sync, a deploy freeze during an incident — and owning the consequence… *First story:* [[Pushing Back on Scope or Deadline]].
- [[A Time You Said No]] — A refusal with a reason and an alternative — told on an endpoint that learnt to say no after a rollback (a hard cap per request), with a scaffold for the human half of… *First story:* [[Bulk Transaction Sync with Rate Limiting]].
- [[A Difficult Stakeholder]] — Someone whose needs, pace or style made the work harder — what they actually needed, what you changed in how you worked with them, and the outcome — with a scaffold to… *First story:* [[Disagreeing with a Product Decision]].
- [[Working With Another Team]] — A dependency on people you do not manage — the contract you agreed, how you kept both sides unblocked, and what you did when the timelines differed — told on API… *First story:* [[NSDL Payments Bank Services and S2S Callbacks]].
- [[Influencing Without Authority]] — Other people changed what they do because of something you built or argued, and you were nobody's manager — told on making the pipeline, not a checklist, carry the… *First story:* [[Security Remediation Waves]].
- [[A Time You Mentored Someone]] — One person, one gap, one method, one visible change — the shape of a credible mentoring story; the template story must be filled from a real relationship before this is… *First story:* [[Mentoring and Code Review]].
- [[Giving Difficult Feedback]] — Telling a peer something they did not want to hear — about a design, a pull request or a habit — privately, specifically, with the impact named and a way forward, and… *First story:* [[Mentoring and Code Review]].
- [[Receiving Critical Feedback]] — Feedback you did not enjoy, what you did with it in the following month, and the evidence it changed your work — the interviewer is checking coachability, not humility… *First story:* [[Mentoring and Code Review]].

## Fintech — 12

Asked by fintech and payments companies inside the hiring-manager or design rounds. Several have a diagram; all say plainly where your record stops.

- [[Money-Movement Correctness]] · **high** — Start from what must never happen — a transfer twice, over the limit, to an unintended payee, or in an unexplained state — and map each to the code that prevents it on… *First story:* [[Fund Transfers with Limits, OTP and Duplicate Prevention]].
- [[Handling PII and Compliance]] · **high** — The five places personal data leaks — storage, logs, URLs, generated documents, access — and what you did at each: a PII vault, headers out of logs, mobile numbers out… *First story:* [[NSDL Payments Bank Services and S2S Callbacks]].
- [[Designing for Auditability]] — An audit trail answers who, what, when and on whose authority without anyone having to remember — shown through maker-checker on risk rules, an activity log with… *First story:* [[Configurable Risk Engine with Maker-Checker]].
- [[Working With a Banking Partner API]] · **high** — Five assumptions you now start every partner integration with — their schema is a claim, their errors are information, their vocabulary stays at the edge, be called… *First story:* [[NSDL Payments Bank Services and S2S Callbacks]].
- [[Idempotency in Payments]] · **high** — Why retries are certain and what makes a request safe to repeat — the key, where it is enforced, what the duplicate gets back — with three levels you have built: API… *First story:* [[Fund Transfers with Limits, OTP and Duplicate Prevention]].
- [[A Compliance Constraint That Changed Your Design]] — A rule you did not choose that reshaped what you built — told on background verification, where 'no agent onboards a customer until verified' became two default-false… *First story:* [[Background Verification with Face Match and PDF Reports]].
- [[Approaching Reconciliation]] — Say plainly that you have not built a settlement reconciliation system, show the reconciliation-shaped things you have built — scheduled sync with the bank, an… *First story:* [[NSDL Payments Bank Services and S2S Callbacks]].
- [[Testing Financial Flows]] — Four rings from cheapest to most realistic — rules as tables, edges with mocked partner failures, the partner's UAT with retries and duplicates, a beta soak — plus the… *First story:* [[Fund Transfers with Limits, OTP and Duplicate Prevention]].
- [[A Security Finding You Fixed]] — A specific finding, the choice between making the scanner quiet and fixing the cause, and the process that surfaced it — told on a critical Tomcat vulnerability resolved… *First story:* [[Security Remediation Waves]].
- [[Partner Bank Downtime]] · **high** — Split by whether the customer is waiting: off the request path, queue it and keep a replayable copy; on the request path, treat a timeout as unknown and make retries… *First story:* [[Account Opening Form PDF Pipeline]].
- [[Why Fintech]] — A personal reason, an engineering reason and a who-it-is-for reason — the engineering one evidenced by nearly four years of banking backends; the personal one is yours… *First story:* [[Five Microservices for the Utkarsh Neobank]].
- [[Regulated-Environment Trade-offs]] — Speed against control is resolved by making the controlled path cheap, not by choosing — shown with maker-checker plus bulk tooling, template IDs for SMS, scanned… *First story:* [[Configurable Risk Engine with Maker-Checker]].

## Hiring manager and bar raiser — 6

- [[Your First 90 Days]] — Learn, deliver, improve — one verb per month — with what you would do in each, how you ramped up the last time you were new, and an agreement in week one about what good… *First story:* [[Configurable Risk Engine with Maker-Checker]].
- [[Deciding What Not to Build]] — Three sizes of not-building — a second file format removed, half a migration deliberately left where it was, and a whole service that in hindsight was more surface than… *First story:* [[Lambda to Kubernetes Consolidation]].
- [[Your Ideal Team]] — Three things you want from a team and why your experience makes you want them — ownership with a second pair of eyes, things written down, directness without drama —… *First story:* [[Building Bharat Agent Onboarding from Scratch]].
- [[Underperformance in a Peer]] — Check your own read, talk privately and start with a question, offer something concrete, give it time, and escalate only with specifics and only after telling them — a… *First story:* [[Mentoring and Code Review]].
- [[The Hardest Bug You Debugged]] · **high** — Why it was hard, how you narrowed it, the cause, the fix, and what you changed so the next one is easier — told on insurance debits that failed silently for two days… *First story:* [[Observability Uplift with Datadog and OpenTelemetry]].
- [[A System You Own End to End]] · **high** — Ownership told as the stages of a service's life — design, build, ship, run, evolve — on the agent-onboarding service, ending with the part you did worst: making… *First story:* [[Building Bharat Agent Onboarding from Scratch]].

## Live status

![[Questions.base#All]]

## Related
- [[Story Selection Matrix]] — which story for which kind of question
- [[Behavioural Round Formats]] — who asks what
- [[Answer Timing & Structure]] · [[Follow-up Probes and How to Handle Them]] · [[Red Flags to Avoid]]
- [[Stories MOC]] · [[Themes MOC]] · [[Behavioural Dashboard]]
