---
title: LLD Dashboard
aliases: [Dashboard, Home, LLD Home]
type: dashboard
tags: [dashboard]
cssclasses: [wide]
created: 2026-11-19
updated: 2026-11-19
---

# LLD Dashboard

> [!abstract] What this page answers
> **Which problem do I design today? What do I read before it? What is due for revision, and which rubric dimension is still weak?** Every table is a live view over note properties (native Bases — no plugin). Update `status`, `confidence`, `last_worked`, `last_reviewed` and `next_review` inside a note and the dashboard follows. New here? Read [[Start Here]].

> [!info] Quick navigation
> **Learn** [[Start Here]] · [[Foundations MOC]] · [[Design Patterns MOC]] · [[Concurrency MOC]] — **Practise** [[LLD Problems MOC]] · [[8-Week LLD Plan]] · [[45-Minute LLD Framework]] · [[LLD Interview Rubric]] — **Cheat sheets** [[Design Patterns Overview]] · [[Class Diagram Cheat Sheet]] · [[Java Idioms for LLD]] · [[Clarifying Questions Bank]] · [[Red Flags & Golden Phrases]] · [[Concurrency in LLD Interviews]] — **Review** [[Reviews MOC]] · [[Workspace Guide]] — **Setup** [[Plugins to Install]] — **Canvas** [[LLD Map.excalidraw|Vault map]] · [[Patterns in Problems Map.excalidraw|Patterns in problems]]

**On this page:** [[#1. This week|This week]] · [[#2. Revision queue|Revision]] · [[#3. Problems|Problems]] · [[#4. Patterns|Patterns]] · [[#5. Foundations and concurrency|Concepts]] · [[#6. Weekly progress|Weekly]] · [[#7. Progress overview|Progress]]

> [!todo] Today's three moves *(edit by hand, keep it to three)*
> 1.
> 2.
> 3.

## Where you are in the plan

*Eight weeks, one problem every two days; click a linked box to open the note. The `week` property on every tracked note comes from the plan and drives the tables below.*

```mermaid
flowchart LR
    W1["W1 · pattern foundation<br/>logger, rate limiter, notifications"] --> W2["W2-3 · state machines<br/>vending, parking, games, ATM"]
    W2 --> W4["W4 · concurrency-heavy<br/>LRU, Splitwise, BookMyShow"]
    W4 --> W5["W5 · big domain models<br/>elevator, cab, food"]
    W5 --> W6["W6 · consolidation<br/>editor, library, hotel, Stack Overflow"]
    W6 --> W7["W7-8 · chess, pub-sub<br/>and the stretch five"]
    W1 -.- P["8-Week LLD Plan"]
    W4 -.- F["45-Minute LLD Framework"]
    W7 -.- R["LLD Interview Rubric"]
    class P,F,R internal-link;
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[LLD Dashboard — Where you are in the plan.excalidraw]]
> [[LLD Dashboard — Where you are in the plan.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

---

## 1. This week

### Problems not yet started, in plan order
*Take the first row. Design it on paper for 45 minutes before opening the note; then set `status: exploring` and `last_worked`.*

![[Problems.base#Not started]]

### Problems in progress
*`exploring` (read the note) → `designing` (your own diagram) → `implementing` (your own code) → `reviewed` (compared with the note, design log filled).*

![[Problems.base#In progress]]

### Patterns to read next

![[Patterns.base#Not started]]

### Foundations and concurrency to read next

![[Concepts.base#Not started]]

---

## 2. Revision queue

### Due now
*Flagged `needs-revision`, `next_review` passed, confidence ≤ 2, or untouched for 30 days. Clear this before a new problem.*

![[Revision Queue.base#Due now]]

### Scheduled

![[Revision Queue.base#Scheduled]]

---

## 3. Problems

### By week

![[Problems.base#By week]]

### Reviewed — redo one from scratch every week

![[Problems.base#Reviewed]]

### Stretch — pick by company

![[Problems.base#Stretch]]

---

## 4. Patterns

### Core tier — code these fluently

![[Patterns.base#Core]]

### Recognise tier

![[Patterns.base#Recognise]]

### All, by category

![[Patterns.base#All]]

---

## 5. Foundations and concurrency

### Concurrency — the three sentences

![[Concepts.base#Concurrency]]

### SOLID

![[Concepts.base#SOLID]]

### Low confidence

![[Concepts.base#Low confidence]]

### Everything, by category

![[Concepts.base#All]]

---

## 6. Weekly progress

### Latest weekly reviews

![[Reviews.base#Latest]]

### Worked this week

![[Problems.base#Worked this week]]

> [!tip] Create the weekly review from `Templates/Weekly Review Template.md` every Sunday — [[Reviews MOC]] explains the routine; the mock row goes into the self-score table in [[LLD Interview Rubric]].

---

## 7. Progress overview

### Numbers (Dataview)

> [!example]- Problems by status and family
> ```dataviewjs
> const ps = dv.pages('"04 Problems"').where(p => p.type == "problem");
> const total = ps.length;
> const bar = n => "█".repeat(Math.round(30 * n / Math.max(total, 1))) + " " + n;
> dv.header(4, `${total} problems`);
> dv.table(["Status", "Count", ""], ["not-started", "exploring", "designing", "implementing", "reviewed", "needs-revision"].map(s => { const n = ps.where(p => p.status == s).length; return [s, n, bar(n)]; }));
> const cats = [...new Set(ps.map(p => p.category))].sort();
> dv.table(["Family", "Problems", "Started", "Reviewed", "Avg confidence"], cats.map(c => { const q = ps.where(p => p.category == c); const started = q.where(p => p.status != "not-started").length; const done = q.where(p => p.status == "reviewed").length; const avg = (q.map(p => p.confidence ?? 1).array().reduce((a, b) => a + b, 0) / Math.max(q.length, 1)).toFixed(1); return [c, q.length, started, done, avg]; }));
> ```

> [!example]- Progress by plan week (problems and reading)
> ```dataviewjs
> const ps = dv.pages('"01 Foundations" OR "02 Design Patterns" OR "03 Concurrency" OR "04 Problems"').where(p => (p.type == "problem" || p.type == "pattern" || p.type == "concept") && p.week);
> const done = p => p.status == "reviewed" || p.status == "understood" || p.status == "applied";
> dv.table(["Week", "Problems", "Problems reviewed", "Reading notes", "Reading understood", "Avg confidence"], [1, 2, 3, 4, 5, 6, 7, 8].map(w => { const q = ps.where(p => p.week == w); const pr = q.where(p => p.type == "problem"); const rd = q.where(p => p.type != "problem"); const avg = (q.map(p => p.confidence ?? 1).array().reduce((a, b) => a + b, 0) / Math.max(q.length, 1)).toFixed(1); return [w, pr.length, pr.where(done).length, rd.length, rd.where(done).length, avg]; }));
> ```

> [!example]- Patterns by tier
> ```dataviewjs
> const ps = dv.pages('"02 Design Patterns"').where(p => p.type == "pattern");
> dv.table(["Tier", "Patterns", "Started", "Understood+", "Avg confidence"], ["core", "recognise", "skip"].map(t => { const q = ps.where(p => p.tier == t); const started = q.where(p => p.status != "not-started").length; const done = q.where(p => p.status == "understood" || p.status == "applied").length; const avg = (q.map(p => p.confidence ?? 1).array().reduce((a, b) => a + b, 0) / Math.max(q.length, 1)).toFixed(1); return [t, q.length, started, done, avg]; }));
> ```

> [!example]- Recently worked or reviewed (last 20)
> ```dataviewjs
> const ps = dv.pages('"01 Foundations" OR "02 Design Patterns" OR "03 Concurrency" OR "04 Problems"').where(p => p.last_worked || p.last_reviewed).sort(p => p.last_worked ?? p.last_reviewed, "desc").array().slice(0, 20);
> dv.table(["Note", "Type", "Status", "Confidence", "Worked", "Reviewed"], ps.map(p => [p.file.link, p.type, p.status, p.confidence, p.last_worked, p.last_reviewed]));
> ```
