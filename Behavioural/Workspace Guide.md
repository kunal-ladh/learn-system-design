---
title: Workspace Guide
aliases: [How this vault works, Vault machinery]
type: guide
category: Guides
tags: [guide]
summary: "The machinery of this vault: folders, note types and properties, the Bases on the dashboard, the Dataview panels, templates, the Excalidraw canvases, the privacy rule, and the conventions shared with the HLD, DSA, LLD and Java & Spring vaults."
created: 2026-11-20
updated: 2026-12-07
---

# Workspace Guide

> [!abstract] In one sentence
> The vault is two kinds of tracked notes (story, question) whose frontmatter properties feed native Bases tables on the dashboard, two kinds of reference notes (theme, framework), a few Dataview panels for the numbers, templates for new notes, and an Excalidraw folder with an editable canvas for every flowchart — the same design as the HLD, DSA, LLD and Java & Spring vaults.

**Map:** [[Behavioural Dashboard]] · [[Start Here]]

## Folders

```
Behavioural/
  00 Dashboard/     Behavioural Dashboard.md + Stories.base, Questions.base, Revision Queue.base, Reviews.base, Guides.base
  01 Stories/       22 stories + 4 templates-to-fill + Stories MOC
  02 Questions/     58 question notes + Questions MOC
  03 Themes/        12 theme notes + Themes MOC
  04 Frameworks/    9 framework notes + Frameworks MOC
  05 Reviews/       weekly reviews + Reviews MOC
  06 Project Deep Dives/  13 deep dives + Deep Dive Method + Project Deep Dives MOC + Deep Dives.base (kept out of git)
  Excalidraw/       Maps/ (vault map, stories by theme), Stories/, Questions/, Themes/, Guides/, Deep Dives/ (kept out of git)
  Templates/        Story, Question, Weekly Review
  Attachments/
  .obsidian/        app, appearance (snippet on), community-plugins, templates, types, graph colours, bookmarks, snippets/behavioural-workspace.css
```

## Note types and properties

| type | where | tracked properties | status vocabulary |
|---|---|---|---|
| `story` | 01 Stories | `project`, `period`, `themes`, `verified`, `priority`, `status`, `confidence`, `last_reviewed`, `next_review` | draft · rehearsed · polished · needs-revision |
| `question` | 02 Questions | `category` (Generic / Fintech / Hiring Manager), `themes`, `stories`, `priority`, `status`, `confidence`, `last_reviewed`, `next_review` | not-started · outlined · rehearsed · needs-revision |
| `deep-dive` | 06 Project Deep Dives | `project`, `period`, `lenses`, `verified`, `priority`, `status`, `confidence`, `last_reviewed`, `next_review` | draft · rehearsed · polished · needs-revision |
| `theme` | 03 Themes | none (reference) | — |
| `framework`, `guide` | 04 Frameworks, root | none (reference) | — |
| `moc` | one per folder | none | — |
| `review` | 05 Reviews | `week`, `period_start`, `period_end` | — |

Dates are `YYYY-MM-DD`; `confidence` is 1–5 and comes from the seven-point rubric in [[Rehearsal Protocol]]; `verified` is a checkbox that you tick once a story's **Evidence to confirm** list is done; a story that is still a fill-in template carries the tag `template`. `themes` on a story or question uses the twelve theme names exactly, which is what the theme notes, the [[Story Selection Matrix]] and the coverage panel read. `.obsidian/types.json` already types every property, so the date filters and the checkbox work.

## The Bases

- **Stories.base** — All (grouped by project), To verify, Templates to fill, By status, High priority, Rehearsed this week, Polished, Needs revision.
- **Questions.base** — All (grouped by category), High priority not started, Not started, Outlined, Rehearsed, Generic, Fintech, Hiring manager, Rehearsed this week, Needs revision.
- **Revision Queue.base** — Due now (flagged → due → low confidence → stale, 15 rows), Flagged, Low confidence, Scheduled; covers stories, questions and deep dives once they have left `draft` / `not-started`.
- **Reviews.base** — Latest, All. **Guides.base** — All, Frameworks, Themes.
- **Deep Dives.base** (in `06 Project Deep Dives`) — All, To verify, Due; embedded in [[Project Deep Dives MOC]].

Open a `.base` file directly to edit cells in place; the embeds on the dashboard (`![[Stories.base#To verify]]`) are the same views.

## Dataview panels

The folded panels on the dashboard — coverage by theme, counts by status, open placeholders per story — and the automatic sections of weekly reviews use Dataview (`dataviewjs`). Everything else works without the plugin.

## Templates

`Templates/` holds Story, Question and Weekly Review templates; the core Templates plugin is pointed at the folder. A new story → a new note in `01 Stories` → insert the Story template → fill `project`, `period`, `themes`. Keep the section headings: the dashboard panel counts `<add metric>` placeholders and unticked boxes by them.

## Excalidraw canvases

Every Mermaid flowchart in a note has an editable Excalidraw twin in a folded callout right under it (sequence diagrams stay Mermaid-only). Two maps are generated: the **vault map** — every note by folder — and **stories by theme**, one frame per theme listing its stories, with templates drawn dashed. There are 78 canvases, 16 of them for the deep dives and kept out of git with them; all are laid out with orthogonal arrows, and all can be edited freely — the Mermaid in the note stays the reference.

## Privacy

This vault is derived from employer-confidential working notes. In the repository it is listed in `.gitignore` so that it stays on your machine; remove that line only if you are sure the repository is private and you want it versioned. Notes use partner names that are public on your resume and nothing else: no customer data, credentials, key names or internal hostnames. Keep it that way when you edit.

## Conventions shared with the other vaults

Wikilinks only, unique note names, one abstract callout per note, a `**Map:**` line, a Related section, Mermaid with quoted labels. Notes in other vaults (HLD, DSA, LLD, Java & Spring) are referred to in plain text, never wikilinked. If you add notes, keep the properties above and the Bases keep working.

## Related
- [[Start Here]] · [[Plugins to Install]] · [[Behavioural Dashboard]]
