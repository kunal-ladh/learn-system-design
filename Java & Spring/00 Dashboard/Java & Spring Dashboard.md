---
title: Java & Spring Dashboard
aliases: [Dashboard, Home, Java Home, Spring Home]
type: dashboard
tags: [dashboard]
cssclasses: [wide]
created: 2026-11-04
updated: 2026-11-04
---

# Java & Spring Dashboard

> [!abstract] What this page answers
> **What do I read this week? What is due for revision? How far through the six weeks am I, and which areas are still red?** Every table is a live view over note properties (native Bases — no plugin). Update `status`, `confidence`, `last_reviewed` and `next_review` inside a note and the dashboard follows. New here? Read [[Start Here]].

> [!info] Quick navigation
> **Learn** [[Start Here]] · [[Java Language MOC]] · [[Java Internals MOC]] · [[Spring Framework MOC]] · [[Spring Boot MOC]] · [[Messaging MOC]] — **Prepare** [[Java & Spring 6-Week Plan]] · [[Java & Spring Readiness Checklist]] · [[Coding Exercises — Java & Spring]] — **Questions** [[Core Java Interview Questions]] · [[Spring Interview Questions]] · [[Spring Boot Internals Interview Questions]] · [[Kafka Interview Questions]] · [[SQS Interview Questions]] — **Review** [[Reviews MOC]] · [[Workspace Guide]] — **Setup** [[Plugins to Install]] — **Canvas** [[Java & Spring Map.excalidraw|Vault map]]

**On this page:** [[#1. This week|This week]] · [[#2. Revision queue|Revision]] · [[#3. Versions|Versions]] · [[#4. Concepts|Concepts]] · [[#5. Weekly progress|Weekly]] · [[#6. Progress overview|Progress]]

> [!todo] Today's three moves *(edit by hand, keep it to three)*
> 1.
> 2.
> 3.

## Where you are in the plan

*Six weeks; click a box to open the plan. The `week` property on every tracked note comes from the plan and drives the tables below.*

```mermaid
flowchart LR
    W1["W1 · Java language<br/>& versions"] --> W2["W2 · JVM, memory,<br/>collections"] --> W3["W3 · concurrency,<br/>Spring container"]
    W3 --> W4["W4 · MVC, Data,<br/>Security, Boot"] --> W5["W5 · Kafka<br/>& SQS"] --> W6["W6 · migrations,<br/>mocks"]
    W1 -.- P["Java & Spring 6-Week Plan"]
    W6 -.- C["Java & Spring Readiness Checklist"]
    class P,C internal-link;
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java & Spring Dashboard — Where you are in the plan.excalidraw]]
> [[Java & Spring Dashboard — Where you are in the plan.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

---

## 1. This week

### Not yet started, in plan order
*Pick the first rows of the current week; set `status: reading` when you open one.*

![[Concepts.base#Not started]]

### Being read

![[Concepts.base#Reading]]

---

## 2. Revision queue

### Due now
*Flagged `needs-revision`, `next_review` passed, confidence ≤ 2, or untouched for 30 days. Clear this before new reading.*

![[Revision Queue.base#Due now]]

### Scheduled

![[Revision Queue.base#Scheduled]]

---

## 3. Versions

### The release train
*LTS rows in bold on the [[Java Language MOC]]; here, everything by version number.*

![[Versions.base#All]]

### Newer than 21 — what you can talk about but do not run yet

![[Versions.base#Newer than 21]]

---

## 4. Concepts

### High priority first

![[Concepts.base#High priority]]

### Understood or applied — keep them alive

![[Concepts.base#Understood]]

### Low confidence

![[Concepts.base#Low confidence]]

### By category — count and average confidence

![[Concepts.base#All]]

---

## 5. Weekly progress

### Latest weekly reviews

![[Reviews.base#Latest]]

> [!tip] Create the weekly review from `Templates/Weekly Review Template.md` every Sunday — [[Reviews MOC]] explains the routine; the score goes in the [[Java & Spring Readiness Checklist]] log.

---

## 6. Progress overview

### By week

![[Concepts.base#By week]]

### Numbers (Dataview)

> [!example]- Notes by status and category
> ```dataviewjs
> const ps = dv.pages('"01 Java Language" OR "02 Java Internals" OR "03 Spring Framework" OR "04 Spring Boot" OR "05 Messaging"').where(p => p.type == "concept" || p.type == "version");
> const total = ps.length;
> const bar = n => "█".repeat(Math.round(30 * n / Math.max(total, 1))) + " " + n;
> dv.header(4, `${total} tracked notes`);
> dv.table(["Status", "Count", ""], ["not-started", "reading", "understood", "applied", "needs-revision"].map(s => { const n = ps.where(p => p.status == s).length; return [s, n, bar(n)]; }));
> const cats = [...new Set(ps.map(p => p.category))].sort();
> dv.table(["Category", "Notes", "Started", "Understood+", "Avg confidence"], cats.map(c => { const q = ps.where(p => p.category == c); const started = q.where(p => p.status != "not-started").length; const done = q.where(p => p.status == "understood" || p.status == "applied").length; const avg = (q.map(p => p.confidence ?? 1).array().reduce((a, b) => a + b, 0) / Math.max(q.length, 1)).toFixed(1); return [c, q.length, started, done, avg]; }));
> ```

> [!example]- Progress by plan week
> ```dataviewjs
> const ps = dv.pages('"01 Java Language" OR "02 Java Internals" OR "03 Spring Framework" OR "04 Spring Boot" OR "05 Messaging"').where(p => (p.type == "concept" || p.type == "version") && p.week);
> dv.table(["Week", "Notes", "Started", "Understood+", "Avg confidence"], [1, 2, 3, 4, 5, 6].map(w => { const q = ps.where(p => p.week == w); const started = q.where(p => p.status != "not-started").length; const done = q.where(p => p.status == "understood" || p.status == "applied").length; const avg = (q.map(p => p.confidence ?? 1).array().reduce((a, b) => a + b, 0) / Math.max(q.length, 1)).toFixed(1); return [w, q.length, started, done, avg]; }));
> ```

> [!example]- Recently reviewed (last 20)
> ```dataviewjs
> const ps = dv.pages('"01 Java Language" OR "02 Java Internals" OR "03 Spring Framework" OR "04 Spring Boot" OR "05 Messaging"').where(p => p.last_reviewed).sort(p => p.last_reviewed, "desc").array().slice(0, 20);
> dv.table(["Note", "Category", "Status", "Confidence", "Reviewed"], ps.map(p => [p.file.link, p.category, p.status, p.confidence, p.last_reviewed]));
> ```
