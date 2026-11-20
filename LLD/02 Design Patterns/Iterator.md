---
title: Iterator
type: pattern
category: Behavioral
tier: recognise
tags: [pattern, behavioral, recognise]
aliases: [Iterator pattern, Iterable, Cursor, Lazy traversal]
summary: "Iterator gives sequential access to the elements of a structure without exposing how it is stored — a file-system tree walked depth-first, a paginated API read page by page, a sparse matrix's non-zero cells — through hasNext/next; in Java every collection already is one, so the pattern shows up when you design your own structure (implement Iterable, write a lazy Iterator, or return a Stream) and when you must make traversal safe against modification; recognise it, implement it in five minutes when a problem has a custom container."
related: ["[[Design Patterns Overview]]", "[[Composite]]", "[[Design an In-Memory File System]]", "[[Design an LRU Cache]]", "[[Design a Key-Value Store]]", "[[Generics for LLD]]"]
priority: medium
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Iterator

> [!abstract] In one sentence
> Hide a structure's layout behind `hasNext()`/`next()` so callers can walk it in a for-each loop without knowing it is a tree, a ring buffer, a linked list or a remote paginated resource — and because Java's `Iterable` makes any class loop-able, the design decisions are the traversal order, laziness (compute the next element on demand), and what happens when the structure changes mid-walk.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> You implement `Iterable<Node>` on a directory so `for (Node n : dir)` walks the subtree depth-first. What does the iterator hold between `next()` calls, and why is a stack of iterators better than a stack of nodes when the tree is wide?

## Intent

Provide a way to access the elements of an aggregate object sequentially without exposing its underlying representation.

## Problem it solves (the smell)

A structure that exposes its internal list (`getChildren()`, `getBuckets()`) so callers write the traversal themselves — differently in each caller, with knowledge of the layout that then cannot change; or a traversal that materialises the whole result into a list before anyone reads the first element. The iterator moves the traversal into the structure and makes it lazy.

## Structure

```mermaid
classDiagram
    class Iterable~T~ {
        <<interface>>
        +iterator() Iterator~T~
    }
    class Iterator~T~ {
        <<interface>>
        +hasNext() boolean
        +next() T
    }
    class Directory {
        -children: List~Node~
        +iterator() Iterator~Node~
    }
    class DepthFirst {
        -stack: Deque~Iterator~
        +hasNext() boolean
        +next() Node
    }
    Iterable~T~ <|.. Directory
    Iterator~T~ <|.. DepthFirst
    Directory ..> DepthFirst : creates
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Iterator — Structure.excalidraw]]
> [[Iterator — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Aggregate** (`Iterable`), **Iterator** (the cursor), **ConcreteIterator** (holds the traversal state), **Client** (the for-each loop).

## Java implementation

```java
import java.util.*;

sealed interface Node permits Leaf, Dir { String name(); }
record Leaf(String name) implements Node {}

final class Dir implements Node, Iterable<Node> {                   // the aggregate: loop-able, layout hidden
    private final String name;
    private final List<Node> children = new ArrayList<>();
    Dir(String name) { this.name = name; }
    public String name() { return name; }
    Dir add(Node n) { children.add(n); return this; }
    List<Node> children() { return Collections.unmodifiableList(children); }

    @Override public Iterator<Node> iterator() { return new DepthFirst(this); }   // pre-order, lazy

    private static final class DepthFirst implements Iterator<Node> {            // state = a stack of child iterators, not of nodes
        private final Deque<Iterator<Node>> stack = new ArrayDeque<>();
        DepthFirst(Dir root) { stack.push(List.<Node>of(root).iterator()); }
        @Override public boolean hasNext() {
            while (!stack.isEmpty() && !stack.peek().hasNext()) stack.pop();      // discard exhausted levels
            return !stack.isEmpty();
        }
        @Override public Node next() {
            if (!hasNext()) throw new NoSuchElementException();
            Node n = stack.peek().next();
            if (n instanceof Dir d) stack.push(d.children().iterator());         // descend lazily: only when the dir is reached
            return n;
        }
    }
}

final class Pages implements Iterable<String> {                     // a remote paginated resource as one lazy sequence
    private final int pageSize, total;
    Pages(int pageSize, int total) { this.pageSize = pageSize; this.total = total; }
    private List<String> fetchPage(int page) {                      // imagine an HTTP call
        List<String> out = new ArrayList<>();
        for (int i = page * pageSize; i < Math.min(total, (page + 1) * pageSize); i++) out.add("item-" + i);
        return out;
    }
    @Override public Iterator<String> iterator() {
        return new Iterator<>() {
            int page = 0; Iterator<String> current = fetchPage(0).iterator();
            public boolean hasNext() {
                while (!current.hasNext() && (page + 1) * pageSize < total) current = fetchPage(++page).iterator();
                return current.hasNext();
            }
            public String next() { if (!hasNext()) throw new NoSuchElementException(); return current.next(); }
        };
    }
}

class Demo {
    static void run() {
        Dir root = new Dir("root").add(new Leaf("a")).add(new Dir("src").add(new Leaf("b")).add(new Dir("util").add(new Leaf("c")))).add(new Leaf("d"));
        List<String> names = new ArrayList<>();
        for (Node n : root) names.add(n.name());
        System.out.println(names);                                   // [root, a, src, b, util, c, d]
        int count = 0; for (String s : new Pages(3, 8)) count++;
        System.out.println(count);                                   // 8, fetched in three pages
    }
}
```

## A real example from fintech/backend

Reading a partner's paginated statement API as one `Iterable<Transaction>` so the reconciliation loop never sees pages; walking a Kafka topic's records from a `Consumer` as a stream; cursor-based scans over a key-value store's sorted index (`range(from, to)` returns an iterator, never a list); a ledger's immutable entries exposed as `Iterable` rather than as the backing `ArrayList`.

> [!example] Where Spring and the JDK use it
> `Iterable`/`Iterator`, the enhanced `for`, `Spliterator` and `Stream` (an iterator with laziness and combinators), `ListIterator`, `Scanner`, `ResultSet` (a cursor), `DirectoryStream`/`Files.walk`; Spring Data's `Streamable`, `Page`/`Slice` with `Pageable` for paginated iteration, `Window`/`ScrollPosition` for keyset scrolling; Kafka's `ConsumerRecords`.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Layout hidden; traversal written once; for-each works | A stateful cursor that is not thread-safe and is invalidated by modification (`ConcurrentModificationException`, or a snapshot) |
| Laziness: first element without materialising all | Harder to debug than a list; `size()` unknown without walking |
| Several traversal orders as several iterators | Remove-during-iteration semantics must be designed (`Iterator.remove`, snapshot, copy-on-write) |

## Related patterns and how to tell them apart

- [[Composite]] — the structure an iterator most often walks.
- [[Visitor]] — applies an operation per element type; an iterator only sequences elements.
- [[Generics for LLD]] — `Iterable<T>` and wildcards in traversal APIs.

## LLD problems that use it

**In the design:** [[Design an In-Memory File System]] (`Directory` yields its subtree depth-first with an explicit stack; `find` is a filter over the iterator and never touches the child map).

**As a follow-up:** [[Design an LRU Cache]] (iteration in recency order), [[Design a Key-Value Store]] (range scans over a skip list), [[Design a Pub-Sub System]] (a subscription's offset is an external iterator over the log).

## Interview script

"The directory implements `Iterable<Node>`, so `find` and `du` are for-each loops; the iterator keeps a stack of child iterators and descends only when it reaches a directory, so it is lazy and uses memory proportional to depth, not size. If the tree is modified during a walk I either fail fast with a modification count or iterate over a snapshot — for a file system I would snapshot." For a paginated API: "one `Iterable` that fetches the next page inside `hasNext`, so the caller writes a plain loop."

## Spot the misuse

```java
// snippet
class Dir { List<Node> children; List<Node> getChildren() { return children; } }   // layout exposed: callers mutate and traverse by hand
List<Node> all(Dir d) { List<Node> out = new ArrayList<>(); for (Node n : d.getChildren()) { out.add(n); if (n instanceof Dir) out.addAll(all((Dir) n)); } return out; }   // eager, copied in every caller
```

> [!example]- The fix
> `Dir implements Iterable<Node>` with the lazy depth-first iterator above; `children()` unmodifiable or absent.

## Related

### Prerequisites
- [[Generics for LLD]]

### Builds on this
- [[Composite]], [[Visitor]] — the neighbours above

### Problems that use it
- [[Design an In-Memory File System]] · [[Design an LRU Cache]] · [[Design a Key-Value Store]]

## Personal understanding

> [!question] Explain it without the note
> Write the depth-first iterator from memory and explain what `hasNext` must do before answering.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can implement `Iterable` for a tree lazily in five minutes
- [ ] I can name when NOT to write one (a `List` already is one; return a `Stream`)
- [ ] I can explain fail-fast versus snapshot iteration to a colleague

## Open questions
- [ ] Would `Stream<Node>` (via `Stream.iterate`/`flatMap`) be a cleaner API than `Iterable` for the file system? What do you lose for the for-each users?
