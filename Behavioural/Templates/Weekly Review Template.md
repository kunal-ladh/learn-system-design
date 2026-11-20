---
title: {{date:GGGG-[W]WW}} Review
type: review
tags: [review]
week: {{date:GGGG-[W]WW}}
period_start:
period_end: {{date:YYYY-MM-DD}}
created: {{date:YYYY-MM-DD}}
---

# Week {{date:GGGG-[W]WW}} review

> [!tip] Fill `period_start` (the Monday) and `period_end` (today) in the properties above — the automatic sections below use them.

## Facts I confirmed this week

-

## What I learned

-

## What I can now do without the note

-

## What surprised me

-

## What remains unclear

-

## Mock this week

*Score each point 0 or 1 — the rubric is in [[Rehearsal Protocol]].*

| Date | Question | Story used | Headline | I | Decisions | Result | Reflection | Time | Delivery | Total /7 |
|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | |

## Three priorities for the coming week

1.
2.
3.

---

## Automatic progress (Dataview)

> [!info]- Stories rehearsed this period
> ```dataview
> TABLE project, status, confidence, verified, last_reviewed
> FROM "01 Stories"
> WHERE type = "story" AND last_reviewed >= this.period_start AND last_reviewed <= this.period_end
> SORT last_reviewed DESC
> ```

> [!info]- Questions rehearsed this period
> ```dataview
> TABLE category, status, confidence, last_reviewed
> FROM "02 Questions"
> WHERE type = "question" AND last_reviewed >= this.period_start AND last_reviewed <= this.period_end
> SORT last_reviewed DESC
> ```

> [!info]- Still due
> ```dataview
> TABLE type, status, confidence, next_review
> FROM "01 Stories" OR "02 Questions"
> WHERE next_review <= this.period_end AND status != "polished"
> SORT next_review ASC
> ```

> [!info]- Stories still unverified
> ```dataview
> TABLE project, priority, status
> FROM "01 Stories"
> WHERE type = "story" AND verified != true
> SORT priority ASC
> ```
