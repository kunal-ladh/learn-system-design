---
title: Plugins to Install
aliases: [Plugins, Obsidian plugins, Setup checklist]
type: guide
category: Guides
tags: [guide, setup]
summary: "The plugins this vault uses — Excalidraw and Dataview as community plugins, Bases/Templates/Properties/Bookmarks as core — with the install steps, the settings that matter and three checks that everything works; the same setup as the HLD, DSA, LLD and Java & Spring vaults."
created: 2026-11-20
updated: 2026-11-20
---

# Plugins to Install

> [!abstract] Five minutes if you set up one of the other vaults already
> Same two community plugins: **Excalidraw** (the maps and the canvas twin of every flowchart live in `Excalidraw/`) and **Dataview** (the numbers panels on the dashboard and the automatic sections of weekly reviews). Everything else is a core plugin that only needs to be on. `community-plugins.json` already lists both, so once installed they are enabled.

**Map:** [[Behavioural Dashboard]] · [[Workspace Guide]]

## Checklist

- [ ] Settings → **Community plugins** → *Turn on community plugins*
- [ ] Install **Excalidraw** (Browse → search Excalidraw → Install → Enable) — or copy `.obsidian/plugins/obsidian-excalidraw-plugin/` from another vault into this vault's `.obsidian/plugins/`
- [ ] Install **Dataview** the same way (or copy `.obsidian/plugins/dataview/`)
- [ ] Settings → Appearance → CSS snippets → `behavioural-workspace` is enabled
- [ ] Core plugins on: Bases, Templates, Properties view, Bookmarks, Outline, Backlinks, Graph view, Page preview
- [ ] Run the three checks below

## Settings that matter

| Plugin | Setting |
|---|---|
| Excalidraw | *Excalidraw folder* = `Excalidraw`; *Links → Ctrl/Cmd-click to open links* on; *Match Obsidian theme* if you use dark mode; leave *Compress JSON* on (the plugin rewrites files on first save, expected) |
| Dataview | *Enable JavaScript queries* and *Enable inline JavaScript queries* on |
| Templates (core) | folder `Templates`, date format `YYYY-MM-DD` (preset in `.obsidian/templates.json`) |

## Check that everything works

1. **Excalidraw** — open the [[Behavioural Dashboard]] and click *Stories by theme (canvas)*: twelve frames, one per theme, with templates drawn dashed; Ctrl/Cmd-click any box to open its note. Then open [[Kafka Consumer Rebalancing Incident]] and expand the canvas callout under the flowchart.
2. **Dataview** — on the dashboard, expand *Coverage by theme*: a table of counts, not a code block.
3. **Bases** — the *Stories to verify* table at the top of the dashboard lists the written stories with an unticked `verified` box.

If a drawing opens as text, the Excalidraw plugin is not enabled. If the graph view is crowded, filter it with `-path:Excalidraw`.

## Related
- [[Workspace Guide]] · [[Start Here]]
