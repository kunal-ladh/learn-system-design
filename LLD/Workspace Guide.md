---
title: Workspace Guide
aliases: [How this vault works, Vault machinery]
type: guide
category: Guides
tags: [guide]
summary: "The machinery of this vault: folders, note types and properties, the Bases on the dashboard, the Dataview panels, templates, the Excalidraw canvases, and the conventions shared with the HLD, DSA and Java & Spring vaults."
created: 2026-11-19
updated: 2026-11-19
---

# Workspace Guide

> [!abstract] In one sentence
> The vault is three kinds of tracked notes (problem, pattern, concept) whose frontmatter properties feed native Bases tables on the dashboard, a few Dataview panels for the numbers, templates for new notes, and an Excalidraw folder with an editable canvas for every class diagram, flowchart and state machine — the same design as the HLD, DSA and Java & Spring vaults.

**Map:** [[LLD Dashboard]] · [[Start Here]]

## Folders

```
LLD/
  00 Dashboard/        LLD Dashboard.md + Problems.base, Patterns.base, Concepts.base, Revision Queue.base, Reviews.base, Guides.base
  01 Foundations/      19 concept notes + Foundations MOC
  02 Design Patterns/  22 pattern notes, Design Patterns Overview + Design Patterns MOC
  03 Concurrency/      16 concept notes + Concurrency MOC
  04 Problems/         25 problem notes + LLD Problems MOC
  05 Framework/        7 framework notes + Framework MOC
  06 Reviews/          weekly reviews + Reviews MOC
  Excalidraw/          Maps/ (vault map, patterns in problems), Foundations/, Patterns/, Concurrency/, Problems/, Guides/
  Templates/           Problem, Pattern, Concept, Weekly Review
  Attachments/
  .obsidian/           app, appearance (snippet on), community-plugins, templates, types, graph colours, bookmarks, snippets/lld-workspace.css
```

## Note types and properties

| type | where | tracked properties | status vocabulary |
|---|---|---|---|
| `problem` | 04 Problems | `category` (family), `tier` (core/stretch), `week`, `patterns`, `priority`, `status`, `confidence`, `last_worked`, `next_review` | not-started · exploring · designing · implementing · reviewed · needs-revision |
| `pattern` | 02 Design Patterns | `category` (Creational/Structural/Behavioral), `tier` (core/recognise/skip), `week`, `status`, `confidence`, `last_reviewed`, `next_review` | not-started · reading · understood · applied · needs-revision |
| `concept` | 01 Foundations, 03 Concurrency | `category` (Foundations/SOLID/Concurrency), `week`, `priority`, `status`, `confidence`, `last_reviewed`, `next_review` | not-started · reading · understood · applied · needs-revision |
| `framework`, `guide` | 05 Framework, 02, root | none (reference material) | — |
| `moc` | one per folder | none | — |
| `review` | 06 Reviews | `week`, `period_start`, `period_end` | — |

Dates are `YYYY-MM-DD`; `confidence` is 1–5; `week` (1–8) is stamped from the [[8-Week LLD Plan]] and drives the "By week" and "Not started" views; `patterns` on a problem is the list the [[Design Patterns MOC]] reads to fill its *Used in* column; `tags` carry the type and the category in kebab-case. `.obsidian/types.json` already types every property so the Bases date filters work.

## The Bases

- **Problems.base** — All (grouped by family), By week, Not started (plan order), In progress, Reviewed, Core, Stretch, Worked this week, Needs revision.
- **Patterns.base** — All (by category), By tier, Core, Recognise, Skip, Not started, Understood.
- **Concepts.base** — All (by category), By week, Not started, Reading, Understood, Concurrency, SOLID, High priority, Low confidence.
- **Revision Queue.base** — Due now (flagged → due → low confidence → stale, 15 rows), Flagged, Low confidence, Scheduled; covers problems, patterns and concepts once started.
- **Reviews.base** — Latest, All. **Guides.base** — All (framework and guide notes).

Open a `.base` file directly to edit cells in place; the embeds on the dashboard (`![[Problems.base#Not started]]`) are the same views.

## Dataview panels

The folded "Numbers" callouts on the dashboard and the automatic sections of weekly reviews use Dataview (`dataviewjs`). Everything else works without the plugin.

## Templates

`Templates/` holds Problem, Pattern, Concept and Weekly Review templates; the core Templates plugin is pointed at the folder. New problem → new note in `04 Problems` named `Design …` → insert the Problem template → fill `category`, `tier`, `week`, `patterns`. The weekly review's mock table uses the seven rubric dimensions.

## Excalidraw canvases

Every Mermaid **class diagram**, flowchart and state diagram in a note has an editable Excalidraw twin in a folded callout right under it (sequence diagrams stay Mermaid-only — they read best that way). Class diagrams are drawn as UML boxes with three compartments and the six arrow kinds from the [[Class Diagram Cheat Sheet]] (hollow triangle = inheritance, dashed hollow triangle = realisation, filled diamond = composition, hollow diamond = aggregation, arrow = association, dashed arrow = dependency); header colour marks interfaces, abstract classes, enums and records. Layout is done with ELK (layered, orthogonal routing) so arrows do not cross boxes. The canvases are generated from the notes; the Mermaid block stays the reference. Redrawing a problem's class diagram on a blank canvas from memory, then opening the generated one beside it, is the fastest diagram practice there is. See [[Plugins to Install]].

## Conventions shared with the other vaults

Wikilinks only, unique note names, one abstract callout per note, a `**Map:**` line, a Related section, Personal understanding + mastery checklist on every tracked note, Mermaid with quoted labels, Java 21 that compiles standalone unless marked `// snippet`. If you add notes, keep the properties above and the Bases keep working. Notes in other vaults (HLD, DSA, Java & Spring) are referred to in plain text, never wikilinked.

## Related
- [[Start Here]] · [[Plugins to Install]] · [[LLD Dashboard]]
