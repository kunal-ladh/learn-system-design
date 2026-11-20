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

| Date | Problem | Understanding | Approach | Code | Testing | Communication |
|---|---|---|---|---|---|---|
| | | /5 | /5 | /5 | /5 | /5 |

## Three priorities for the coming week

1.
2.
3.

---

## Automatic progress (Dataview)

> [!info]- Notes marked understood this period
> ```dataview
> TABLE category, status, confidence, last_reviewed
> FROM "01 Java Language" OR "02 Java Internals" OR "03 Spring Framework" OR "04 Spring Boot" OR "05 Messaging"
> WHERE (type = "concept" OR type = "version") AND last_reviewed >= this.period_start AND last_reviewed <= this.period_end
> SORT last_reviewed DESC
> ```

> [!info]- Still due
> ```dataview
> TABLE category, status, confidence, next_review
> FROM "01 Java Language" OR "02 Java Internals" OR "03 Spring Framework" OR "04 Spring Boot" OR "05 Messaging"
> WHERE next_review <= this.period_end AND status != "applied"
> SORT next_review ASC
> ```

> [!info]- Readiness
> Score from [[Java & Spring Readiness Checklist]] this week: __ / 74 · red items in critical groups: __
