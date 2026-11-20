---
title: Start Here
aliases: [Beginner Guide, Reading Guide, How to read this vault]
type: guide
category: Guides
tags: [guide]
summary: "How to use this vault for SDE-2 Java/Spring prep: what the version, theme, internals, Spring, Boot and messaging notes are, how to read one, the learning loop the properties track, the six-week order, and what to skip."
created: 2026-11-04
updated: 2026-11-04
---

# Start here — a reading guide for the Java & Spring vault

> [!abstract] The short version
> Twenty version notes to *consult*, nineteen theme notes and ninety-odd concept notes to *read*, five interview-prep notes that tell you what to do each week, and a canvas for every diagram. The order is [[Java & Spring 6-Week Plan]]; the weekly list is on the [[Java & Spring Dashboard]]; the measure of done is the [[Java & Spring Readiness Checklist]].

**Map:** [[Java & Spring Dashboard]] · [[Java Language MOC]] · [[Spring Framework MOC]] · [[Workspace Guide]]

## What is in the vault

| Folder | What | How many |
|---|---|---|
| `01 Java Language` | one note per Java version 8 → 27 (`type: version`) + the release timeline + nineteen theme notes (records, sealed classes, virtual threads, streams …) | 20 + 1 + 19 |
| `02 Java Internals` | JVM, memory and GC, collections internals, concurrency toolkit | 20 |
| `03 Spring Framework` | container and proxies, transactions, MVC, Data/JPA, Security | 28 |
| `04 Spring Boot` | auto-configuration, startup, configuration, servers, observability, testing, migrations, Boot 4.0/4.1 | 21 |
| `05 Messaging` | Kafka (17 + Q&A), SQS (6 + Q&A), comparison and reliability patterns | 27 |
| `06 Interview Prep` | question banks, readiness checklist, 6-week plan, coding exercises | 5 |
| `07 Reviews` | your weekly review notes (from the template) | grows weekly |
| `Excalidraw` | editable canvases: the vault map, every diagram, every data-layout trace | 174 |

## How to read a concept note (25–35 minutes)

1. Answer the **Predict before you read** callout in your head before reading further.
2. Read **Definition**, **Problem solved** and **How it works**; the diagram is the explanation — open the Excalidraw twin and trace the arrows.
3. Read **Code**; type the central snippet once yourself. Blocks marked `// snippet` need Spring on the class path; the rest compile standalone on Java 21.
4. Read **Pitfalls** and **How it shows up at work**; connect each pitfall to a service you own.
5. Answer the **Interview questions** aloud before reading the answers.
6. Write three sentences under **Personal understanding**; tick what you honestly can; set `status: reading` and `confidence: 2`, then `understood` and `3` when the explain-back matches.

Version notes are reference: read the **Headline** and **Migration notes**, skim the rest, and come back when a question names the version.

## The learning loop the properties track

| Stage | What it looks like | Property |
|---|---|---|
| Discover | know the term and its category | `status: not-started` |
| Learn | note read, three sentences written | `status: reading`, `confidence: 2` |
| Understand | explain-back matches, questions answered aloud | `status: understood`, `confidence: 3` |
| Apply | used or debugged it in a real service, or did the exercise | `status: applied`, `confidence: 4` |
| Retain | explained it again at +7 and +21 days | `confidence: 5` |
| Revisit | failed a mock question on it | `status: needs-revision`, lower `confidence` honestly |

## The six-week order

[[Java & Spring 6-Week Plan]] is the full table. In one line: W1 Java language and the LTS versions → W2 JVM, memory, collections → W3 concurrency and the Spring container → W4 MVC, Data, Security and Boot internals → W5 Kafka and SQS → W6 migrations, Boot 4, question banks and mock rounds. Four weeks only? Do W1 (LTS versions only), W3, W4 and W5, and read the Boot migration notes in W4.

## What to skip for now

- The non-LTS version notes until a question needs them; the [[Java Release Timeline]] table covers them.
- [[Modules (JPMS)]], [[Serialization]] and [[Kafka Streams Basics]] until the rest is green.
- Any "What changed in Spring 6 → 7" section if you are not on Boot 4 yet — read it once in week 6.

## A weekly routine that fits around a job

Four reading sessions of forty minutes, one exercise evening, one Sunday hour for the review and the readiness score. The DSA vault's plan runs alongside; the [[Java & Spring 6-Week Plan]] says how to split the days.

## Related
- [[Workspace Guide]] — how the dashboard, Bases and templates work
- [[Plugins to Install]] — Excalidraw and Dataview, five minutes
- [[Interview Prep MOC]] — the last two weeks before interviews
