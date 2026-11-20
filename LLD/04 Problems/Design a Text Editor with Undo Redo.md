---
title: Design a Text Editor with Undo Redo
type: problem
category: Data Structures & Caches
tier: core
week: 6
patterns: [Command, Memento, Composite]
tags: [problem, lld, data-structures-caches]
aliases: [Text editor LLD, Undo redo design, Editor undo stack]
summary: "An Editor holds a TextBuffer and a cursor; every edit is an EditCommand (Insert, Delete, Macro) with execute and undo, pushed on an undo stack and moved to a redo stack when undone, with the redo stack cleared by any new edit; consecutive single-character inserts coalesce into one undo step; a Snapshot memento gives save points and crash recovery without replaying the command log — Command versus Memento is the trade-off the interviewer wants spelled out."
related: ["[[Command]]", "[[Memento]]", "[[Composite]]", "[[Immutability & Value Objects]]", "[[Design an LRU Cache]]", "[[Design Snake and Ladder]]", "[[Design an In-Memory File System]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design a Text Editor with Undo Redo

> [!abstract] In one sentence
> `Editor.apply(cmd)` executes an `EditCommand`, clears the redo stack and either merges the command into the top of the undo stack (typing coalesces into words) or pushes it; `undo()` pops, calls `cmd.undo(editor)` and pushes to redo; `redo()` does the reverse; `Macro` composes commands for replace-all and find-replace; and `Snapshot` (a Memento) captures the whole text plus cursor for save points — commands are cheap and incremental, snapshots are simple and complete, and a real editor uses both.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> You type "hello", undo, then type "x". What must happen to the redo stack, and why would keeping it be a bug rather than a feature?

## Requirements

**Functional**

1. Insert text at the cursor, delete (backspace / forward delete), replace a range, move the cursor.
2. Undo and redo any number of steps; a new edit after an undo discards the redo history.
3. Typing coalesces: consecutive single characters form one undo step per word.
4. Save points: snapshot the document and restore it later (crash recovery, "revert to saved").
5. Compound operations (find-and-replace-all) undo as a single step.
6. Selection, clipboard, undo tree, collaborative editing: extensions.

**Non-functional**: undo/redo in O(1) per step for inserts/deletes; memory proportional to edited text, not document × edits; the text structure replaceable (StringBuilder now, piece table later) without touching commands; single-threaded editing with safe background autosave.

**Out of scope, say it out loud**: rendering, syntax highlighting, file I/O formats, multi-user editing (name OT/CRDT and move on).

## Clarifying questions

| Ask | Assume |
|---|---|
| Plain text or rich text? | Plain text; rich text is a `TextBuffer` with runs. |
| Document size? | Up to a few MB; `StringBuilder` for the interview, note the piece table / rope. |
| Coalescing rule? | Consecutive single non-whitespace characters merge; whitespace starts a new step. |
| Unlimited undo? | Bounded by a configurable depth (drop the oldest). |
| Does restoring a snapshot clear undo history? | Yes; restoring as a command is an extension. |
| Threads? | One editing thread; autosave reads immutable snapshots. |

## Entities & relationships

Nouns: *document, buffer, cursor, edit, insert, delete, replace, undo stack, redo stack, snapshot, macro, selection*. Verbs: *type, delete, move, undo, redo, save, restore, coalesce*.

`Editor` owns a `TextBuffer` (interface: insert/delete/text) and the cursor, plus two stacks of `EditCommand`. `Insert` and `Delete` are the leaf commands (each remembers what it needs to reverse itself); `Macro` is a Composite of commands. `Snapshot` is an immutable value of text + cursor that only the editor creates and restores.

## Class diagram

```mermaid
classDiagram
    class Editor {
        -buf: TextBuffer
        -cursor: int
        -undo: Deque~EditCommand~
        -redo: Deque~EditCommand~
        +type(text)
        +backspace(n)
        +replace(pos, len, text)
        +undo() boolean
        +redo() boolean
        +save() Snapshot
        +restore(snapshot)
    }
    class EditCommand {
        <<interface>>
        +execute(editor)
        +undo(editor)
        +mergeWith(next) boolean
    }
    class Insert {
        -pos: int
        -text: String
    }
    class Delete {
        -pos: int
        -len: int
        -removed: String
    }
    class Macro {
        -steps: List~EditCommand~
    }
    class TextBuffer {
        <<interface>>
        +insert(pos, s)
        +delete(pos, len) String
        +text() String
    }
    class StringBuilderBuffer
    class Snapshot {
        <<record>>
        +text: String
        +cursor: int
    }
    EditCommand <|.. Insert
    EditCommand <|.. Delete
    EditCommand <|.. Macro
    Macro "1" o-- "*" EditCommand
    TextBuffer <|.. StringBuilderBuffer
    Editor --> TextBuffer
    Editor "1" o-- "*" EditCommand : undo and redo stacks
    Editor ..> Snapshot : creates and restores
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Text Editor with Undo Redo — Class diagram.excalidraw]]
> [[Design a Text Editor with Undo Redo — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Command]] — every edit is an object with `execute`/`undo`; the stacks hold commands, not diffs the editor has to interpret. The smell it fixes: `if (lastAction == INSERT) … else if (lastAction == DELETE) …` in `undo()`.
- [[Memento]] — `Snapshot` captures state without exposing the buffer's internals; the editor is the originator, a save manager the caretaker. Used for save points, not per-keystroke undo (too much memory).
- [[Composite]] — `Macro` makes "replace all" one undo step; the editor doesn't know whether it is undoing one command or forty.
- Not used: Observer (fine for a UI, not the core), Strategy for coalescing (a `mergeWith` hook is enough), Singleton for the editor.

## Key flows

```mermaid
sequenceDiagram
    participant U as User
    participant E as Editor
    participant C as Insert x
    participant S as undo stack
    participant R as redo stack
    U->>E: type("x")
    E->>C: execute(editor)
    E->>R: clear()
    E->>S: peek().mergeWith(C)?
    S-->>E: merged, or push(C)
    U->>E: undo()
    E->>S: pop()
    S-->>E: top command
    E->>C: undo(editor)
    E->>R: push(top)
    U->>E: redo()
    E->>R: pop()
    E->>C: execute(editor)
    E->>S: push(top)
```

## API

```java
// snippet
interface EditorApi {
    void type(String text);                    // insert at the cursor
    void backspace(int n);                     // delete n characters before the cursor
    void replace(int pos, int len, String s);  // one undo step (a Macro)
    void moveTo(int pos);
    boolean undo();                            // false when nothing to undo
    boolean redo();
    Snapshot save();                           // memento for save points
    void restore(Snapshot s);                  // clears undo/redo history
    String text();
}
```

## Concurrency

The editor is **single-threaded by design** — say it, then earn the point: all mutation goes through the editing thread (the UI thread), so commands and stacks need no locks. Background **autosave** must not read a buffer mid-edit, so it is handed a `Snapshot` — an immutable value created under the editor's monitor — and writes that ([[Immutability & Value Objects]]). If a product needs edits from several threads (plugins, macros), the boundary is `synchronized` on the editor's public methods, never on individual commands. Multi-*user* editing is a different problem (operational transforms or CRDTs), and naming it as out of scope is the right move. Say: immutable (`Snapshot`), confined (buffer, stacks, commands), locked (only if edits leave the UI thread).

## Java implementation

```java
import java.util.*;

interface TextBuffer { void insert(int pos, String s); String delete(int pos, int len); void replaceAll(String s); int length(); String text(); }

final class StringBuilderBuffer implements TextBuffer {                         // swap for a piece table or rope without touching commands
    private final StringBuilder sb = new StringBuilder();
    @Override public void insert(int pos, String s) { sb.insert(pos, s); }
    @Override public String delete(int pos, int len) { String out = sb.substring(pos, pos + len); sb.delete(pos, pos + len); return out; }
    @Override public void replaceAll(String s) { sb.setLength(0); sb.append(s); }
    @Override public int length() { return sb.length(); }
    @Override public String text() { return sb.toString(); }
}

interface EditCommand {
    void execute(Editor e);
    void undo(Editor e);
    default boolean mergeWith(EditCommand next) { return false; }               // coalescing hook; default: never
}

final class Insert implements EditCommand {
    private final int pos; private String text;
    Insert(int pos, String text) { this.pos = pos; this.text = text; }
    @Override public void execute(Editor e) { e.buffer().insert(pos, text); e.cursor(pos + text.length()); }
    @Override public void undo(Editor e) { e.buffer().delete(pos, text.length()); e.cursor(pos); }
    @Override public boolean mergeWith(EditCommand next) {                       // consecutive non-whitespace characters become one undo step
        if (!(next instanceof Insert n) || n.text.length() != 1 || n.pos != pos + text.length()) return false;
        if (Character.isWhitespace(n.text.charAt(0)) || Character.isWhitespace(text.charAt(text.length() - 1))) return false;
        text += n.text; return true;
    }
}

final class Delete implements EditCommand {
    private final int pos, len; private String removed;                          // remembers what it removed so it can put it back
    Delete(int pos, int len) { this.pos = pos; this.len = len; }
    @Override public void execute(Editor e) { removed = e.buffer().delete(pos, len); e.cursor(pos); }
    @Override public void undo(Editor e) { e.buffer().insert(pos, removed); e.cursor(pos + len); }
}

final class Macro implements EditCommand {                                       // Composite: one undo step for many edits
    private final List<EditCommand> steps;
    Macro(List<EditCommand> steps) { this.steps = List.copyOf(steps); }
    @Override public void execute(Editor e) { for (EditCommand c : steps) c.execute(e); }
    @Override public void undo(Editor e) { for (int i = steps.size() - 1; i >= 0; i--) steps.get(i).undo(e); }
}

record Snapshot(String text, int cursor) {}                                      // Memento: immutable, created and restored only by the editor

final class Editor {
    private final TextBuffer buf = new StringBuilderBuffer();
    private int cursor;
    private final Deque<EditCommand> undo = new ArrayDeque<>(), redo = new ArrayDeque<>();
    private final int maxDepth;
    Editor(int maxDepth) { this.maxDepth = maxDepth; }

    void type(String s) { apply(new Insert(cursor, s)); }
    void backspace(int n) { int len = Math.min(n, cursor); if (len > 0) apply(new Delete(cursor - len, len)); }
    void replace(int pos, int len, String s) { apply(new Macro(List.of(new Delete(pos, len), new Insert(pos, s)))); }
    void moveTo(int pos) { cursor = Math.max(0, Math.min(pos, buf.length())); }

    private void apply(EditCommand c) {
        c.execute(this);
        redo.clear();                                                            // a new edit after undo forks history: the old future is gone
        EditCommand top = undo.peek();
        if (top == null || !top.mergeWith(c)) undo.push(c);
        if (undo.size() > maxDepth) undo.removeLast();                           // bounded history: drop the oldest step
    }
    boolean undo() { EditCommand c = undo.poll(); if (c == null) return false; c.undo(this); redo.push(c); return true; }
    boolean redo() { EditCommand c = redo.poll(); if (c == null) return false; c.execute(this); undo.push(c); return true; }

    synchronized Snapshot save() { return new Snapshot(buf.text(), cursor); }  // autosave reads this, never the live buffer
    void restore(Snapshot s) { buf.replaceAll(s.text()); cursor = s.cursor(); undo.clear(); redo.clear(); }

    TextBuffer buffer() { return buf; }
    void cursor(int c) { cursor = c; }
    int undoDepth() { return undo.size(); }
    String text() { return buf.text(); }
    int length() { return buf.length(); }
}

class Demo {
    static void run() {
        Editor ed = new Editor(100);
        for (char ch : "hello world".toCharArray()) ed.type(String.valueOf(ch));       // 11 keystrokes coalesce into "hello", " ", "world"
        System.out.println("[" + ed.text() + "] steps=" + ed.undoDepth());             // [hello world] steps=3
        ed.undo(); System.out.println("[" + ed.text() + "]");                            // [hello ]
        ed.redo(); ed.replace(0, 5, "HELLO"); System.out.println("[" + ed.text() + "]"); // [HELLO world]
        Snapshot saved = ed.save();
        ed.moveTo(ed.length()); ed.backspace(6); System.out.println("[" + ed.text() + "]");   // [HELLO]
        ed.undo(); ed.restore(saved);
        System.out.println("[" + ed.text() + "] steps=" + ed.undoDepth());             // [HELLO world] steps=0
    }
}
```

## Extensions & follow-ups

- **Piece table / rope**: `StringBuilder.insert` is O(n) in the middle; a piece table keeps the original and an append-only add buffer with a list of spans, so inserts are O(spans) and snapshots are nearly free (share the buffers). The `TextBuffer` interface is the seam.
- **Undo tree**: instead of clearing redo, keep every branch (Vim's `:undolist`); each node is a command with children; "undo" moves to the parent, "redo" picks a child.
- **Selection and clipboard**: `cut` = `Macro(Delete)` plus a clipboard write; `paste` = `Insert`.
- **Restoring as a command**: wrap `restore` in a `RestoreCommand` that holds the previous snapshot, so reverting to saved is itself undoable.
- **Periodic snapshots + command log**: persist a `Snapshot` every N commands and replay the log after it for crash recovery — the Memento/Command combination event-sourcing uses.
- **Collaborative editing**: commands become operations with positions transformed against concurrent operations (OT) or a CRDT sequence; the local editor stays as is.

> [!question] What changes if…
> …the document is 500 MB of logs? (`StringBuilder` snapshots are untenable: the buffer becomes a piece table or rope, snapshots share structure, and coalescing matters more because each command is a span, not a copy.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Commands for undo (not snapshots) | memory proportional to edits; O(1) undo | each command must correctly reverse itself (Delete stores the removed text) |
| Snapshot memento for save points | trivial restore, no replay | O(document) memory per snapshot — hence *save points*, not per keystroke |
| Clearing redo on a new edit | the model every user expects | branch history is lost (undo tree extension) |
| Coalescing via `mergeWith` | word-level undo like real editors | merge rules are a product decision hidden in `Insert` |
| `StringBuilder` buffer | ten lines | O(n) middle inserts; the piece-table seam exists for a reason |

## Red flags to avoid

> [!warning] What loses points here
> - Storing a full copy of the text on every keystroke "for undo".
> - An `undo()` that switches on an action enum instead of asking the command.
> - Forgetting to clear redo on a new edit (undo, type, redo now corrupts the text).
> - Commands that compute what to undo from the *current* text instead of what they recorded.
> - Mutable snapshots that expose the `StringBuilder`.
> - Cursor left where it was after undo (the user types into the wrong place).

## Interview script

- **Minute 0–4**: "Insert/delete/replace at a cursor; unlimited-ish undo/redo; new edit clears redo; typing coalesces per word; snapshots for save points; macros undo as one; plain text; single editing thread."
- **Minute 5–14**: nouns; `EditCommand` with execute/undo; `Insert`/`Delete`/`Macro`; `TextBuffer` behind an interface; `Snapshot`; justify Command (object per edit beats an action switch), Memento (save points), Composite (replace-all).
- **Minute 15–19**: the API; ask about coalescing and snapshot semantics.
- **Minute 20–24**: concurrency — "single-threaded editing; autosave reads an immutable snapshot; synchronise the editor's public methods only if edits leave the UI thread; multi-user is OT/CRDT, out of scope."
- **Minute 25–40**: code `Insert`, `Delete`, `apply` with redo-clear and merge, `undo`/`redo`, `save`/`restore`.
- **Minute 41–45**: piece table, undo tree, snapshot + log recovery, collaborative editing.

## Related

### Patterns
- [[Command]] — execute/undo objects · [[Memento]] — snapshots · [[Composite]] — macros

### Concurrency
- [[Immutability & Value Objects]] — why `Snapshot` is a record

### Similar problems
- [[Design Snake and Ladder]] — Command for moves and replays
- [[Design an LRU Cache]] — another data-structure-centred design
- [[Design an In-Memory File System]] — Composite over a tree of nodes

### Framework
- [[45-Minute LLD Framework]] · [[Java Idioms for LLD]] — records as mementos, `instanceof` patterns in `mergeWith`

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `apply`, `undo` and `redo` from memory, then explain in two sentences when you would store a snapshot instead of a command.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] How does a piece table make snapshots cheap, and what does `Delete.undo` look like on top of one?
- [ ] In an undo tree, what does "redo" mean when a node has two children?
