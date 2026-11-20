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

## What I learned

-

## What I can now do without the note

-

## What surprised me

-

## What remains unclear

-

## Mock this week

| Date | Problem | 1 Scope | 2 Model | 3 Patterns | 4 Code | 5 Extend | 6 Concurrency | 7 Comms | Weakest → action |
|---|---|---|---|---|---|---|---|---|---|
| | | /5 | /5 | /5 | /5 | /5 | /5 | /5 | |

## Three priorities for the coming week

1.
2.
3.

---

## Automatic progress (Dataview)

> [!info]- Problems worked this period
> ```dataview
> TABLE category, tier, status, confidence, last_worked
> FROM "04 Problems"
> WHERE type = "problem" AND last_worked >= this.period_start AND last_worked <= this.period_end
> SORT last_worked DESC
> ```

> [!info]- Patterns and concepts read this period
> ```dataview
> TABLE type, category, status, confidence, last_reviewed
> FROM "01 Foundations" OR "02 Design Patterns" OR "03 Concurrency"
> WHERE (type = "concept" OR type = "pattern") AND last_reviewed >= this.period_start AND last_reviewed <= this.period_end
> SORT last_reviewed DESC
> ```

> [!info]- Still due
> ```dataview
> TABLE type, category, status, confidence, next_review
> FROM "01 Foundations" OR "02 Design Patterns" OR "03 Concurrency" OR "04 Problems"
> WHERE next_review <= this.period_end AND status != "applied" AND status != "reviewed"
> SORT next_review ASC
> ```

> [!info]- Rubric
> Copy this week's mock row into the self-score table in [[LLD Interview Rubric]]; weighted score: __ / 5 · weakest dimension: __
