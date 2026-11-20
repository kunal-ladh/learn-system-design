---
title: Composite
type: pattern
category: Structural
tier: recognise
tags: [pattern, structural, recognise]
aliases: [Composite pattern, Part-whole tree, Tree of components]
summary: "Composite lets a client treat a single object and a group of objects the same way — a file and a directory both answer size(), a comment and a thread both render(), a menu item and a sub-menu both price() — by giving leaves and containers one interface where the container implements each operation by delegating to its children; it is the pattern of every tree you model (file systems, comment threads, org charts, UI, nested offers) and the recognition cue is 'a whole made of parts that are themselves wholes'."
related: ["[[Design Patterns Overview]]", "[[Iterator]]", "[[Visitor]]", "[[Decorator]]", "[[Design an In-Memory File System]]", "[[Design Stack Overflow]]", "[[Design a Food Ordering System]]"]
priority: medium
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Composite

> [!abstract] In one sentence
> When "the whole" is made of parts that can themselves be wholes — directories of files and directories, comments with replies that have replies — define one interface (`Node`) for leaf and container, let the container keep `List<Node>` and implement each operation by folding over its children, and clients never ask "is this a file or a folder" again; the trade-off is where to put `add`/`remove` (on the container only, for type safety, or on the interface, for uniformity).

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `du`-style total size of a directory tree: with Composite, where does the recursion live, and what does `size()` on a file return? Then: should `addChild` be on the `Node` interface or only on `Directory`? Pick and defend before reading the trade-offs.

## Intent

Compose objects into tree structures to represent part–whole hierarchies; let clients treat individual objects and compositions uniformly.

## Problem it solves (the smell)

Code that walks a tree with `instanceof` at every level — `if (n instanceof Dir) for (child : dir.children) … else if (n instanceof File) …` — repeated for size, search, delete and render; or two separate hierarchies for leaves and groups that cannot be nested. Composite puts the recursion inside the container once per operation.

## Structure

```mermaid
classDiagram
    class Node {
        <<interface>>
        +name() String
        +size() long
        +find(predicate) List~Node~
    }
    class File {
        <<record>>
        +name: String
        +bytes: long
    }
    class Directory {
        -children: List~Node~
        +add(Node) Directory
        +size() long
        +find(predicate) List~Node~
    }
    Node <|.. File
    Node <|.. Directory
    Directory "1" *-- "*" Node : children
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Composite — Structure.excalidraw]]
> [[Composite — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Component** (the interface), **Leaf** (no children), **Composite** (holds children, delegates), **Client** (uses Component only).

## Java implementation

```java
import java.util.*;
import java.util.function.*;

sealed interface Node permits File, Directory {
    String name();
    long size();
    default List<Node> find(Predicate<Node> p) { return p.test(this) ? List.of(this) : List.of(); }   // leaf behaviour by default
}

record File(String name, long bytes) implements Node {
    public long size() { return bytes; }
}

final class Directory implements Node {                                 // the composite: add/remove live here (type-safe variant)
    private final String name;
    private final List<Node> children = new ArrayList<>();
    Directory(String name) { this.name = name; }
    public String name() { return name; }
    Directory add(Node child) { children.add(child); return this; }
    public long size() { long total = 0; for (Node c : children) total += c.size(); return total; }   // the recursion, once
    @Override public List<Node> find(Predicate<Node> p) {
        List<Node> out = new ArrayList<>();
        if (p.test(this)) out.add(this);
        for (Node c : children) out.addAll(c.find(p));
        return out;
    }
    String tree(String indent) {                                         // rendering also folds over children
        StringBuilder sb = new StringBuilder(indent + name + "/ (" + size() + ")\n");
        for (Node c : children) sb.append(c instanceof Directory d ? d.tree(indent + "  ") : indent + "  " + c.name() + " (" + c.size() + ")\n");
        return sb.toString();
    }
}

class Demo {
    static void run() {
        Directory root = new Directory("root")
            .add(new File("notes.md", 1200))
            .add(new Directory("src").add(new File("Main.java", 5400)).add(new Directory("util").add(new File("Str.java", 800))));
        System.out.println(root.size());                                                  // 7400
        System.out.println(root.find(n -> n.name().endsWith(".java")).stream().map(Node::name).toList());   // [Main.java, Str.java]
        System.out.print(root.tree(""));
    }
}
```

The comment-thread version is the same shape with `Comment` holding `List<Comment> replies` and operations like `countReplies()` and `render(depth)` folding over them; a flat `List<Comment>` with `parentId` is the alternative that trades uniform traversal for easy persistence — mention both in [[Design Stack Overflow]].

## A real example from fintech/backend

Nested offers and bundles in pricing (an offer made of offers with a combined cap), organisational hierarchies for approval limits (a department's limit is the sum or max of its teams'), product categories, rule groups in a risk engine (`AllOf(AnyOf(r1, r2), r3)` evaluated uniformly), account hierarchies (a corporate master with sub-accounts whose balance rolls up).

> [!example] Where Spring and the JDK use it
> `java.awt.Container`/`Component` and Swing; `java.io.File` trees; `org.w3c.dom.Node`; Spring's `CompositeHealthContributor`, `CompositeCacheManager`, `CompositePropertySource`, `CompositeMessageConverter`; Spring Security's `RequestMatcher` combinators (`AndRequestMatcher`, `OrRequestMatcher`) and `AuthorizationManager` compositions.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Uniform treatment of leaves and groups; recursion written once per operation | `add`/`remove` on the interface makes leaves lie (throw) — or on the composite only, so clients must know the type to mutate |
| Arbitrary depth for free | Operations that need the *shape* (depth limits, cycles) need extra care; parent pointers complicate moves |
| Pairs naturally with Iterator and Visitor | Persistence of trees (tables are flat) needs a mapping — adjacency list, path enumeration |

## Related patterns and how to tell them apart

- [[Decorator]] — a composite with exactly one child that adds behaviour.
- [[Iterator]] — walking a composite in a chosen order without exposing its structure.
- [[Visitor]] — operations over a composite added without changing the node classes; a sealed interface + switch does the same in Java 21.
- [[Chain of Responsibility]] — a linear composite of handlers.

## LLD problems that use it

**In the design:** [[Design an In-Memory File System]] (the showcase — file and directory are one `Node` type and `size()` recurses) and [[Design a Text Editor with Undo Redo]] (`Macro` is a command made of commands, undone in reverse).

**Deliberately left out:** [[Design Stack Overflow]] — comments do not nest in that design; threaded comments would be the extension that brings it in.

## Interview script

"Files and directories both have a name and a size, and a directory's size is the sum of its children's, so `Node` is the interface, `File` a leaf and `Directory` a composite holding `List<Node>`; `size()`, `find()` and `render()` recurse inside `Directory` once each. I keep `add` on `Directory`, not on `Node`, so a file cannot be asked to hold children — I would rather have the client cast once than have leaves throw." Then name the persistence trade-off if the problem is a product.

## Spot the misuse

```java
// snippet — the instanceof walk the pattern replaces, and a leaf that lies
long size(Object n) {
    if (n instanceof File f) return f.bytes;
    if (n instanceof Directory d) { long t = 0; for (Object c : d.children) t += size(c); return t; }   // repeated for every operation
    return 0;
}
record File(String name, long bytes) implements Node { public void add(Node n) { throw new UnsupportedOperationException(); } }   // add on the interface: leaves throw
```

> [!example]- The fix
> `size()` on the interface implemented by each class; `add` only on `Directory`.

## Related

### Prerequisites
- [[Interfaces vs Abstract Classes]] — the component as an interface with defaults

### Builds on this
- [[Iterator]], [[Visitor]], [[Decorator]] — the neighbours above

### Problems that use it
- [[Design an In-Memory File System]] · [[Design Stack Overflow]] · [[Design a Food Ordering System]]

## Personal understanding

> [!question] Explain it without the note
> Write `Node`, `File` and `Directory.size()` from memory, then defend where `add` lives.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can draw leaf, composite and the recursive association
- [ ] I can name when NOT to use it (a flat list; a tree that is only persisted and queried, never traversed in memory)
- [ ] I can write the file-system composite in five minutes

## Open questions
- [ ] How do you prevent cycles when `Directory.add` accepts any `Node`, and does the parent pointer belong on the node?
