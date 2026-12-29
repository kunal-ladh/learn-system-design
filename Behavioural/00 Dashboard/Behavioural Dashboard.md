---
title: Behavioural Dashboard
aliases: [Dashboard, Home, Behavioural Home]
type: dashboard
tags: [dashboard]
cssclasses: [wide]
created: 2026-11-20
updated: 2026-12-07
---

# Behavioural Dashboard

> [!abstract] What this page answers
> **Which story do I verify or rehearse today? Which question is still unanswered? What is due again, and which theme is still resting on a template?** Every table is a live view over note properties (native Bases — no plugin). Update `verified`, `status`, `confidence`, `last_reviewed` and `next_review` on a note and the page follows.

> [!info] Quick navigation
> **Stories** [[Stories MOC]] · [[Story Selection Matrix]] · [[Stories by Theme Map.excalidraw|Stories by theme (canvas)]] — **Questions** [[Questions MOC]] · [[Themes MOC]] — **Project deep dives** [[Project Deep Dives MOC]] — **Method** [[Start Here]] · [[Frameworks MOC]] · [[Rehearsal Protocol]] — **Before an interview** [[Resume Walkthrough Script]] · [[Red Flags to Avoid]] · [[Questions to Ask the Interviewer]] · [[Behavioural Round Formats]] — **Vault** [[Behavioural Map.excalidraw|Vault map]] · [[Workspace Guide]] · [[Plugins to Install]]

**On this page:** [[#1. This week|This week]] · [[#2. Revision queue|Revision]] · [[#3. Stories|Stories]] · [[#4. Questions|Questions]] · [[#5. Themes and coverage|Themes]] · [[#6. Weekly progress|Weekly]] · [[#7. Progress overview|Progress]]

> [!warning] Every story starts unverified
> The stories were written from your commit history, resume and contribution notes. What was built, when and under which ticket is sourced; the reasoning, the alternatives and anything about other people is a draft. Tick a story's **Evidence to confirm** list and set `verified: true` before you rehearse it — an interviewer's follow-up will land exactly on the details you did not check.

> [!todo] Today's three moves *(edit by hand, keep it to three)*
> 1.
> 2.
> 3.

## The loop

*A story moves left to right; a probe you could not answer sends it back to Verify. Click a linked box to open the note.*

```mermaid
flowchart LR
    D["Draft<br/>the note exists"] --> V["Verify<br/>evidence confirmed"]
    V --> S["Speak<br/>aloud, timed"]
    S --> R["Record and score<br/>seven points"]
    R --> M["Mock<br/>someone who probes"]
    M --> P["Polished"]
    D -.- A["Story Selection Matrix"]
    S -.- B["STAR Method for SDE-2"]
    R -.- C["Rehearsal Protocol"]
    M -.- E["Follow-up Probes and How to Handle Them"]
    class A,B,C,E internal-link;
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Behavioural Dashboard — The loop.excalidraw]]
> [[Behavioural Dashboard — The loop.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

---

## 1. This week

### Stories to verify — high priority first
*Open the story, work through **Evidence to confirm**, replace each `<add metric>` you can, strike what was not true, then tick `verified`.*

![[Stories.base#To verify]]

### Templates to fill from a real episode
*Four stories about people that your documents cannot supply. One filled template changes the coverage table more than any other hour of work.*

![[Stories.base#Templates to fill]]

### Questions not yet started — high priority
*Choose a story, rewrite the outline in your own words, set `status: outlined`.*

![[Questions.base#High priority not started]]

---

## 2. Revision queue

### Due now
*Flagged `needs-revision`, `next_review` passed, confidence 2 or below, or untouched for 30 days. Clear this before starting something new.*

![[Revision Queue.base#Due now]]

### Scheduled

![[Revision Queue.base#Scheduled]]

---

## 3. Stories

### High priority

![[Stories.base#High priority]]

### By status
*`draft` → `rehearsed` (facts confirmed; told without the note) → `polished` (two clean mocks with follow-ups).*

![[Stories.base#By status]]

### All, by project

![[Stories.base#All]]

---

## 4. Questions

### By category

![[Questions.base#All]]

### Fintech

![[Questions.base#Fintech]]

### Hiring manager and bar raiser

![[Questions.base#Hiring manager]]

### Rehearsed — due again by date

![[Questions.base#Rehearsed]]

---

## 5. Themes and coverage

*Twelve themes; three of them — conflict, leadership without authority, mentoring — still have no written story. The [[Themes MOC]] has the static table; the panel below counts live.*

> [!example]- Coverage by theme (Dataview)
> ```dataviewjs
> const themes = ["Ownership", "Conflict & Disagreement", "Failure & Learning", "Leadership Without Authority", "Ambiguity & Prioritisation", "Mentoring & Growth", "Customer & Business Impact", "Technical Trade-offs", "Migrations & Modernisation", "Reliability & Incidents", "Security & Compliance", "Communication & Stakeholders"];
> const ss = dv.pages('"01 Stories"').where(p => p.type == "story");
> const qs = dv.pages('"02 Questions"').where(p => p.type == "question");
> const has = (p, t) => dv.array(p.themes ?? []).includes(t);
> const tmpl = p => p.file.tags.includes("#template");
> dv.table(["Theme", "Written", "Templates", "Verified", "Rehearsed or polished", "Questions", "Questions rehearsed"], themes.map(t => {
>   const s = ss.where(p => has(p, t)); const q = qs.where(p => has(p, t));
>   return [dv.fileLink(t), s.where(p => !tmpl(p)).length, s.where(p => tmpl(p)).length, s.where(p => p.verified === true).length,
>           s.where(p => p.status == "rehearsed" || p.status == "polished").length, q.length, q.where(p => p.status == "rehearsed").length];
> }));
> ```

![[Guides.base#Themes]]

---

## 6. Weekly progress

### Latest weekly reviews

![[Reviews.base#Latest]]

### Stories rehearsed this week

![[Stories.base#Rehearsed this week]]

### Questions rehearsed this week

![[Questions.base#Rehearsed this week]]

> [!tip] Create the weekly review from `Templates/Weekly Review Template.md` every Sunday — [[Reviews MOC]] explains the routine; the scoring rubric is in [[Rehearsal Protocol]].

---

## 7. Progress overview

### Numbers (Dataview)

> [!example]- Stories by status
> ```dataviewjs
> const ss = dv.pages('"01 Stories"').where(p => p.type == "story");
> const total = ss.length;
> const bar = n => "█".repeat(Math.round(30 * n / Math.max(total, 1))) + " " + n;
> dv.header(4, `${total} stories — ${ss.where(p => p.verified === true).length} verified`);
> dv.table(["Status", "Count", ""], ["draft", "rehearsed", "polished", "needs-revision"].map(s => { const n = ss.where(p => p.status == s).length; return [s, n, bar(n)]; }));
> ```

> [!example]- Questions by category and status
> ```dataviewjs
> const qs = dv.pages('"02 Questions"').where(p => p.type == "question");
> dv.header(4, `${qs.length} questions`);
> dv.table(["Category", "Questions", "Not started", "Outlined", "Rehearsed", "Avg confidence"], ["Generic", "Fintech", "Hiring Manager"].map(c => {
>   const q = qs.where(p => p.category == c);
>   const avg = (q.map(p => p.confidence ?? 1).array().reduce((a, b) => a + b, 0) / Math.max(q.length, 1)).toFixed(1);
>   return [c, q.length, q.where(p => p.status == "not-started").length, q.where(p => p.status == "outlined").length, q.where(p => p.status == "rehearsed").length, avg];
> }));
> ```

> [!example]- Placeholders still open in stories
> ```dataviewjs
> const files = dv.pages('"01 Stories"').where(p => p.type == "story").sort(p => p.file.name).array();
> const rows = [];
> for (const p of files) {
>   const text = await dv.io.load(p.file.path);
>   const metrics = (text.match(/<add metric/g) ?? []).length;
>   const open = (text.match(/^- \[ \]/gm) ?? []).length;
>   rows.push([p.file.link, metrics, open, p.verified === true ? "yes" : ""]);
> }
> dv.table(["Story", "Metrics to add", "Unticked checklist items", "Verified"], rows);
> ```

> [!example]- Recently rehearsed (last 20)
> ```dataviewjs
> const ps = dv.pages('"01 Stories" or "02 Questions"').where(p => p.last_reviewed).sort(p => p.last_reviewed, "desc").array().slice(0, 20);
> dv.table(["Note", "Type", "Status", "Confidence", "Rehearsed", "Next"], ps.map(p => [p.file.link, p.type, p.status, p.confidence, p.last_reviewed, p.next_review]));
> ```
