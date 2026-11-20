---
title: Visitor
type: pattern
category: Behavioral
tier: skip
tags: [pattern, behavioral, skip]
aliases: [Visitor pattern, Double dispatch, Operations over a hierarchy]
summary: "Visitor lets you add a new operation over a fixed set of element types (export, price, validate over a tree of shapes, AST nodes, document parts) without editing the element classes, using double dispatch — each element accepts a visitor and calls back visit(this) — at the cost of making a new element type touch every visitor; in Java 21 a sealed interface with record patterns and an exhaustive switch gives the same open-operations/closed-types trade with far less ceremony, which is what you should write."
related: ["[[Design Patterns Overview]]", "[[Composite]]", "[[Iterator]]", "[[Strategy]]", "[[Design an In-Memory File System]]", "[[Design Stack Overflow]]"]
priority: low
status: not-started
confidence: 1
week: 8
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Visitor

> [!abstract] In one sentence
> When the set of element types is closed and the set of operations keeps growing — size, export, validate, render over files and directories — Visitor moves each operation into its own class that knows every element type, and elements only know how to `accept` a visitor; in modern Java the same shape is a `sealed` element hierarchy and one `switch` per operation, exhaustive by the compiler, with none of the `accept`/`visit` plumbing.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> You have `File` and `Directory` and need `totalSize`, `toJson` and `findLargest`. With methods on the classes, what does adding `toXml` cost? With Visitor? With a sealed interface and switches? Then: what does adding a `Symlink` type cost in each?

## Intent

Represent an operation to be performed on the elements of an object structure; define a new operation without changing the classes of the elements it operates on.

## Problem it solves (the smell)

Element classes that keep growing a method per cross-cutting operation (`toJson`, `toXml`, `size`, `validate`, `render`) so that a `File` class knows about every output format; or `instanceof` chains in every operation. The expression problem: you can make types easy to add *or* operations easy to add, and Visitor picks operations.

## Structure and Java

```mermaid
classDiagram
    class Node {
        <<interface>>
        +accept(Visitor~R~) R
    }
    class File
    class Directory
    class Visitor~R~ {
        <<interface>>
        +visitFile(File) R
        +visitDirectory(Directory) R
    }
    class SizeVisitor
    class JsonVisitor
    Node <|.. File
    Node <|.. Directory
    Visitor~R~ <|.. SizeVisitor
    Visitor~R~ <|.. JsonVisitor
    Node ..> Visitor~R~ : accept calls visitX(this)
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Visitor — Structure and Java.excalidraw]]
> [[Visitor — Structure and Java.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Classic form, then the Java 21 form that replaces it:

```java
import java.util.*;

// --- classic Visitor: double dispatch ---
interface Visitor<R> { R visitFile(File f); R visitDirectory(Directory d); }
interface Node { <R> R accept(Visitor<R> v); }
record File(String name, long bytes) implements Node { public <R> R accept(Visitor<R> v) { return v.visitFile(this); } }
record Directory(String name, List<Node> children) implements Node { public <R> R accept(Visitor<R> v) { return v.visitDirectory(this); } }

final class SizeVisitor implements Visitor<Long> {
    public Long visitFile(File f) { return f.bytes(); }
    public Long visitDirectory(Directory d) { long t = 0; for (Node n : d.children()) t += n.accept(this); return t; }
}

// --- Java 21: sealed types + exhaustive switch, same openness for operations, no plumbing ---
sealed interface Entry permits FileEntry, DirEntry {}
record FileEntry(String name, long bytes) implements Entry {}
record DirEntry(String name, List<Entry> children) implements Entry {}

final class Ops {
    static long size(Entry e) {
        return switch (e) {
            case FileEntry f -> f.bytes();
            case DirEntry d -> d.children().stream().mapToLong(Ops::size).sum();
        };
    }
    static String json(Entry e) {                                       // a new operation: a new method, no element touched
        return switch (e) {
            case FileEntry(String name, long bytes) -> "{\"file\":\"" + name + "\",\"bytes\":" + bytes + "}";
            case DirEntry(String name, List<Entry> children) -> "{\"dir\":\"" + name + "\",\"children\":[" +
                String.join(",", children.stream().map(Ops::json).toList()) + "]}";
        };
    }
}

class Demo {
    static void run() {
        Directory root = new Directory("root", List.of(new File("a", 100), new Directory("src", List.of(new File("b", 250)))));
        System.out.println(root.accept(new SizeVisitor()));           // 350
        DirEntry r = new DirEntry("root", List.of(new FileEntry("a", 100), new DirEntry("src", List.of(new FileEntry("b", 250)))));
        System.out.println(Ops.size(r) + " " + Ops.json(r));          // 350 {"dir":"root",...}
    }
}
```

Adding a `Symlink`: the classic visitor interface gains a method and every visitor must implement it; the sealed form adds a permitted type and every `switch` fails to compile until it handles it — the same cost, surfaced by the compiler, without `accept`.

## Where you meet it

> [!example] In Spring and the JDK
> `java.nio.file.FileVisitor` (`Files.walkFileTree`), `javax.lang.model.element.ElementVisitor` and the annotation-processing API, `javax.xml`/DOM traversals, ASM's `ClassVisitor`; Spring's `BeanDefinitionVisitor`; compilers and linters everywhere (AST visitors).

## Trade-offs

| You gain | You sacrifice |
|---|---|
| New operations without touching element classes; related logic grouped per operation | New element types touch every visitor; double dispatch is ceremony |
| Accumulating state across a traversal in one object | Elements must expose enough state for visitors (getters), weakening encapsulation |

## Related patterns

- [[Composite]] — the structure visitors walk.
- [[Iterator]] — sequencing only; Visitor dispatches by type.
- [[Strategy]] — an operation as an object; a visitor is a strategy that knows every element type.

## Interview script

Do not introduce it. If asked: "the element types are fixed and operations keep coming, so I would make `Entry` sealed and write each operation as an exhaustive switch — that is the Visitor trade-off with the compiler doing the dispatch; the classic `accept`/`visit` form is the same idea for languages without sealed types." That shows you know both.

## Related

### Builds on this
- [[Composite]], [[Iterator]], [[Strategy]]

### Problems that use it
- [[Design an In-Memory File System]] — considered and left out: worth it only once many unrelated operations (checksum, export, permission audit) must be added to the node classes · [[Design Chess]] and [[Design Stack Overflow]] — left out; no multi-type traversal to dispatch on

## Personal understanding

> [!question] Explain it without the note
> State the expression problem in one sentence and say which side Visitor and which side plain methods choose.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can explain double dispatch
- [ ] I can write the sealed-switch replacement in five minutes

## Open questions
- [ ] When would you still prefer the `accept`/`visit` form over sealed types — libraries with external implementors, or never?
