---
title: Memento
type: pattern
category: Behavioral
tier: skip
tags: [pattern, behavioral, skip]
aliases: [Memento pattern, Snapshot, Checkpoint and restore]
summary: "Memento captures an object's internal state in an opaque snapshot that only the object itself can read back, so a caretaker (undo history, checkpoint manager, transaction) can store and restore it without breaking encapsulation — the alternative to per-command inverses in undo/redo, cheaper to write and costlier in memory; in Java the snapshot is an immutable record of the fields, and the pattern matters in one LLD problem, the text editor, where you choose between Command inverses and Memento snapshots."
related: ["[[Design Patterns Overview]]", "[[Command]]", "[[Immutability & Value Objects]]", "[[Design a Text Editor with Undo Redo]]", "[[Design Chess]]"]
priority: low
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Memento

> [!abstract] In one sentence
> Let the object produce a snapshot of itself (`save()` → an immutable `Memento`) and accept one back (`restore(memento)`), while the history that stores snapshots never looks inside them — undo becomes "restore the previous snapshot", which costs no inverse logic per operation but copies state on every save; use it when operations are many and state is small, and Command inverses when state is large and operations are few.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A 10 MB document with 500 edits: snapshots per edit or inverse commands? A 200-byte chess board with 80 moves? Decide by the arithmetic, then read the trade-offs.

## Intent

Without violating encapsulation, capture and externalise an object's internal state so the object can be restored to that state later.

## Problem it solves (the smell)

Undo implemented by exposing every field with getters and setters so a history class can copy them back — encapsulation gone, and every new field is a new line in the history code. Or no undo at all because writing an inverse for every operation is too much work.

## Structure and Java

```mermaid
classDiagram
    class Editor {
        -text: StringBuilder
        -cursor: int
        +type(s)
        +save() Memento
        +restore(Memento)
    }
    class Memento {
        <<record>>
        -text: String
        -cursor: int
    }
    class History {
        -stack: Deque~Memento~
        +push(Memento)
        +pop() Memento
    }
    Editor ..> Memento : creates and reads
    History o-- Memento : stores, never reads
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Memento — Structure and Java.excalidraw]]
> [[Memento — Structure and Java.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



```java
import java.util.*;

final class Editor {                                                 // the originator
    private final StringBuilder text = new StringBuilder();
    private int cursor;

    record Memento(String text, int cursor) {}                       // immutable snapshot; the caretaker only stores it

    void type(String s) { text.insert(cursor, s); cursor += s.length(); }
    void moveCursor(int to) { cursor = Math.max(0, Math.min(to, text.length())); }
    Memento save() { return new Memento(text.toString(), cursor); }
    void restore(Memento m) { text.setLength(0); text.append(m.text()); cursor = m.cursor(); }
    @Override public String toString() { return text + "|" + cursor; }
}

final class History {                                                // the caretaker: opaque snapshots, bounded
    private final Deque<Editor.Memento> undo = new ArrayDeque<>();
    private final int limit;
    History(int limit) { this.limit = limit; }
    void checkpoint(Editor e) { undo.push(e.save()); if (undo.size() > limit) undo.removeLast(); }
    boolean undo(Editor e) { if (undo.isEmpty()) return false; e.restore(undo.pop()); return true; }
}

class Demo {
    static void run() {
        Editor e = new Editor(); History h = new History(50);
        h.checkpoint(e); e.type("hello");
        h.checkpoint(e); e.type(" world");
        h.checkpoint(e); e.moveCursor(0); e.type(">> ");
        System.out.println(e);          // >> hello world|3
        h.undo(e); System.out.println(e);   // hello world|11
        h.undo(e); System.out.println(e);   // hello|5
    }
}
```

The snapshot is a nested record so only `Editor` constructs and reads it; the history's type parameter is `Editor.Memento` but it never calls `text()`. For a large state, snapshot *diffs* or persistent data structures keep the cost down — at which point you are back at Command inverses by another route.

## Where you meet it

> [!example] In Spring and the JDK
> `Serializable` snapshots; `ByteBuffer.mark()`/`reset()`; `java.util.prefs`; database savepoints (`Connection.setSavepoint`) are mementos the driver stores; Spring's `TransactionStatus.createSavepoint()`; browser history state; game save files.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Undo without inverse logic per operation; encapsulation intact | Memory proportional to state × checkpoints; copying cost on every save |
| Simple caretaker | Snapshots of objects that reference others need deep copies or ids |

## Related patterns

- [[Command]] — inverses per operation; a command may *store a memento* to undo cheaply.
- [[Immutability & Value Objects]] — the memento is a value; immutable originators make saving free (the object is its own memento).
- [[Prototype]] — a memento is a copy that only the originator understands.

## Interview script

In the text-editor problem only: "undo can be per-command inverses or state snapshots; with small state and many operations I would snapshot — the editor returns an opaque `Memento`, the history stores them, and `restore` puts one back — and I would cap the history. With large documents I would use command inverses or diff snapshots." Say both and pick by the arithmetic.

## Related

### Builds on this
- [[Command]], [[Immutability & Value Objects]], [[Prototype]]

### Problems that use it
- [[Design a Text Editor with Undo Redo]] — a `Snapshot` record for save points, beside command-based undo · [[Design Chess]] — deliberately *not* used: takeback is the move command's `undo`, cheaper than a board snapshot

## Personal understanding

> [!question] Explain it without the note
> Explain why the history must not read the memento's fields, and when snapshots beat inverse commands.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can write originator, memento and caretaker in five minutes
- [ ] I can decide snapshots versus inverses from the state size and operation count

## Open questions
- [ ] How do you snapshot an object graph (editor with embedded images) without deep-copying everything each time?
