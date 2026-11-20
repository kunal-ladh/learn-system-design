---
title: Workspace Guide
aliases: [How this vault works, Vault machinery]
type: guide
category: Guides
tags: [guide]
summary: "The machinery of this vault: folders, note types and properties, the Bases on the dashboard, the Dataview panels, templates, the Excalidraw canvases, and the conventions shared with the HLD and DSA vaults."
created: 2026-11-04
updated: 2026-11-04
---

# Workspace Guide

> [!abstract] In one sentence
> The vault is three kinds of tracked notes (concept, version, guide) whose frontmatter properties feed native Bases tables on the dashboard, a few Dataview panels for the numbers, templates for new notes, and an Excalidraw folder with an editable canvas for every diagram — the same design as the HLD and DSA vaults.

**Map:** [[Java & Spring Dashboard]] · [[Start Here]]

## Folders

```
Java & Spring/
  00 Dashboard/        Java & Spring Dashboard.md + Concepts.base, Versions.base, Revision Queue.base, Reviews.base, Guides.base
  01 Java Language/    20 version notes, Java Release Timeline, 19 theme notes + Java Language MOC
  02 Java Internals/   20 notes + Java Internals MOC
  03 Spring Framework/ 28 notes + Spring Framework MOC
  04 Spring Boot/      21 notes + Spring Boot MOC
  05 Messaging/        27 notes + Messaging MOC
  06 Interview Prep/   5 notes + Interview Prep MOC
  07 Reviews/          weekly reviews + Reviews MOC
  Excalidraw/          Maps/ (vault map), Java/, Spring/, Messaging/, Guides/ — one canvas per diagram and per trace
  Templates/           Concept, Version, Weekly Review
  Attachments/
  .obsidian/           app, appearance (snippet on), community-plugins, templates, types, graph colours, bookmarks, snippets/java-workspace.css
```

## Note types and properties

| type | where | tracked properties | status vocabulary |
|---|---|---|---|
| `concept` | 01–05 | `category`, `week`, `priority`, `status`, `confidence`, `last_reviewed`, `next_review` | not-started · reading · understood · applied · needs-revision |
| `version` | 01 Java Language | `java_version`, `lts`, `released`, `week`, plus `status`, `confidence`, `next_review` | not-started · reading · understood · needs-revision |
| `guide` | 01, 04, 05, 06, root | none (reference material) | — |
| `moc` | one per folder | none | — |
| `review` | 07 Reviews | `week`, `period_start`, `period_end` | — |

Dates are `YYYY-MM-DD`; `confidence` is 1–5; `week` (1–6) is stamped from the [[Java & Spring 6-Week Plan]] and drives the "By week" views; `tags` carry the type and the category in kebab-case. `.obsidian/types.json` already types every property so the Bases date filters work.

## The Bases

- **Concepts.base** — All (grouped by category with averages), By week, Not started (plan order), Reading, Understood, High priority, Low confidence, Needs revision; covers concept and version notes.
- **Versions.base** — All (by version number), LTS only, Newer than 21.
- **Revision Queue.base** — Due now (flagged → due → low confidence → stale, 15 rows), Flagged, Low confidence, Scheduled.
- **Reviews.base** — Latest, All. **Guides.base** — All.

Open a `.base` file directly to edit cells in place; the embeds on the dashboard (`![[Concepts.base#Not started]]`) are the same views.

## Dataview panels

The folded "Numbers" callouts on the dashboard and the automatic sections of weekly reviews use Dataview (`dataviewjs`). Everything else works without the plugin.

## Templates

`Templates/` holds Concept, Version and Weekly Review templates; the core Templates plugin is pointed at the folder. New concept → new note in the right folder → insert the Concept template → fill `category`, `week`, `priority`, and fix the Map line's MOC.

## Excalidraw canvases

Every Mermaid flowchart and state diagram in a note has an editable Excalidraw twin in a folded callout right under it (sequence and class diagrams stay Mermaid-only); every data-layout trace (object headers, HashMap buckets, Kafka partitions and segments, consumer assignments) is a canvas embedded where the text explains it; the vault map links every MOC and note group. The canvases are generated from the notes; the Mermaid block stays the reference. Layout is done with ELK (layered, orthogonal routing) so arrows do not cross boxes. See [[Plugins to Install]].

## Conventions shared with the HLD and DSA vaults

Wikilinks only, unique note names, one abstract callout per note, a `**Map:**` line, a Related section, Personal understanding + mastery checklist on every tracked note, Mermaid with quoted labels, Java 21 that compiles standalone unless marked `// snippet`, a `Sources:` line on every version-specific note. If you add notes, keep the properties above and the Bases keep working.

## Related
- [[Start Here]] · [[Plugins to Install]] · [[Java & Spring Dashboard]]
