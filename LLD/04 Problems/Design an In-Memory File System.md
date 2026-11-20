---
title: Design an In-Memory File System
type: problem
category: Stretch
tier: stretch
week: 8
patterns: [Composite, Iterator]
tags: [problem, lld, stretch, tree]
aliases: [File system LLD, In-memory filesystem design, Unix file system design, LeetCode 588]
summary: "A tree of Nodes where File holds content and Directory holds a sorted map of children (Composite), so size() and path() work uniformly on either; FileSystem resolves slash-separated paths component by component and offers mkdir -p, write, append, read, ls, rm, mv, find and du; Directory exposes a depth-first Iterator so find never touches the internal TreeMap; a single ReadWriteLock makes reads shared and structural changes exclusive, and mv must refuse to move a directory into its own subtree."
related: ["[[Composite]]", "[[Iterator]]", "[[Visitor]]", "[[ReadWriteLock & StampedLock]]", "[[Interfaces vs Abstract Classes]]", "[[Design a Text Editor with Undo Redo]]", "[[Design a Key-Value Store]]", "[[Design an LRU Cache]]"]
priority: medium
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design an In-Memory File System

> [!abstract] In one sentence
> `Node` is the abstract component with a name, a parent and `size()`; `File` is the leaf holding text, `Directory` the composite holding `TreeMap<String, Node>` children (sorted `ls` for free) and a depth-first `Iterator<Node>`; `FileSystem.resolve(path)` walks the components from the root, every public operation runs under the read or write half of one `ReentrantReadWriteLock`, and `mv` is unlink-then-link guarded by a check that the destination is not inside the source.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `mv /a /a/b/c` — what must the file system do, and how do you detect the problem in O(depth) without scanning the subtree?

## Requirements

**Functional**

1. Hierarchical paths (`/a/b/c.txt`), absolute only; directories and files.
2. `mkdir` with intermediate directories; `write` (create or overwrite), `append`, `read`.
3. `ls` returns sorted names for a directory, or the single name for a file.
4. `rm` for files and empty directories; recursive `rm` for subtrees; the root cannot be removed.
5. `mv` renames or moves a file or directory; never into its own subtree; never over an existing entry.
6. `find` under a path by predicate (name pattern, type, size); `du` for total size.
7. Permissions, symlinks, hard links, quotas, file handles: extensions.

**Non-functional**: path resolution O(depth × log fan-out); `ls` O(children); many concurrent readers, exclusive structural writers; no cycles ever; errors are precise (not found vs not a directory vs already exists).

**Out of scope, say it out loud**: persistence, block storage, relative paths and `..`, large binary content (a `byte[]`-backed leaf is a drop-in).

## Clarifying questions

| Ask | Assume |
|---|---|
| Relative paths, `.` and `..`? | No — absolute, normalised by splitting on `/`. |
| Does `write` create parent directories? | No — parent must exist (like a shell redirect); `mkdir` is the `-p` operation. |
| `ls` ordering? | Lexicographic — a `TreeMap` per directory. |
| Content type? | Text in a `StringBuilder`; bytes are the same shape. |
| Concurrency level? | Many readers, few writers; one read-write lock for the tree. |
| Case sensitivity? | Case-sensitive names; no `/` in names. |

## Entities & relationships

Nouns: *file system, path, node, file, directory, root, child, content, size, iterator*. Verbs: *resolve, create, write, append, read, list, remove, move, find, measure*.

`Node` (abstract: name, parent, `size()`, `isDirectory()`, `path()`), `File` (content), `Directory` (children, iterator). `FileSystem` owns the root, the lock and path resolution; callers never hold `Node` references across calls.

## Class diagram

```mermaid
classDiagram
    class FileSystem {
        -root: Directory
        -lock: ReadWriteLock
        +mkdir(path)
        +write(path, content)
        +append(path, content)
        +read(path) String
        +ls(path) List~String~
        +rm(path, recursive) boolean
        +mv(from, to)
        +find(path, filter) List~String~
        +du(path) long
    }
    class Node {
        <<abstract>>
        -name: String
        -parent: Directory
        +size() long
        +isDirectory() boolean
        +path() String
    }
    class File {
        -content: StringBuilder
        +write(s)
        +append(s)
        +read() String
    }
    class Directory {
        -children: TreeMap~String, Node~
        +child(name) Node
        +add(node)
        +remove(name) Node
        +iterator() Iterator~Node~
    }
    Node <|-- File
    Node <|-- Directory
    Directory "1" o-- "*" Node : children
    FileSystem --> Directory : root
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design an In-Memory File System — Class diagram.excalidraw]]
> [[Design an In-Memory File System — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Composite]] — `size()`, `path()` and removal treat a file and a directory uniformly; `du` is one polymorphic call. The smell: `if (node instanceof Directory) recurse else add length` copied into every operation.
- [[Iterator]] — `Directory` yields its subtree depth-first without exposing the `TreeMap`; `find` is a filter over the iterator and survives a change of child storage.
- An **abstract class** rather than an interface for `Node`, because name, parent and `path()` are shared state and behaviour ([[Interfaces vs Abstract Classes]]).
- [[Visitor]] becomes reasonable only if many unrelated operations (checksum, export, permission audit) must be added without touching the node classes; two operations don't justify it.
- Not used: Singleton for the file system, Factory for nodes.

## Key flows

```mermaid
sequenceDiagram
    participant C as Caller
    participant FS as FileSystem
    participant L as write lock
    participant S as Directory /a
    participant D as Directory / (new parent)
    C->>FS: mv("/a/b", "/b2")
    FS->>L: lock (exclusive)
    FS->>FS: resolve("/a/b") gives node b, parent /a
    FS->>FS: resolve parent of "/b2" gives root, name b2
    FS->>FS: is root inside b? walk root's parents: no
    FS->>D: child("b2") exists? no
    FS->>S: remove("b")
    FS->>D: add(b renamed to b2)
    FS->>L: unlock
    FS-->>C: done, O(depth) and no subtree copied
```

## API

```java
// snippet
interface Fs {
    void mkdir(String path);                              // creates missing parents
    void write(String path, String content);              // create or overwrite; parent must exist
    void append(String path, String content);
    String read(String path);
    List<String> ls(String path);                         // sorted names, or the file's own name
    boolean rm(String path, boolean recursive);           // false for a non-empty directory without recursive
    void mv(String from, String to);                      // rename or move; destination must not exist
    List<String> find(String path, Predicate<Node> filter);
    long du(String path);                                 // total content size under path
}
```

## Concurrency

The tree is one shared structure with many readers and occasional structural writers, so the whole file system sits behind one `ReentrantReadWriteLock`: `read`, `ls`, `find`, `du` share the read lock; `mkdir`, `write`, `append`, `rm`, `mv` take the write lock ([[ReadWriteLock & StampedLock]]). That is the answer to give first, and it is correct. The refinement, if asked: a lock per directory with hand-over-hand acquisition down the path, and for `mv` — the only operation touching two directories — lock both parents in a global order (by path string) to avoid deadlock. Content-heavy workloads can add a lock per file so appends to different files don't contend. Iterators returned to callers are built under the read lock and drained into a list before unlocking, so no caller ever walks the live tree. Say: locked (read/write on the tree), confined (nodes never escape), immutable (returned lists and strings).

## Java implementation

```java
import java.util.*;
import java.util.concurrent.locks.*;
import java.util.function.*;

abstract class Node {
    String name; Directory parent;                                              // mutable only through FileSystem.mv
    Node(String name, Directory parent) { this.name = name; this.parent = parent; }
    abstract long size();                                                       // Composite: uniform for files and directories
    abstract boolean isDirectory();
    String path() { if (parent == null) return "/"; String p = parent.path(); return (p.equals("/") ? "" : p) + "/" + name; }
}

final class File extends Node {
    private final StringBuilder content = new StringBuilder();
    File(String name, Directory parent) { super(name, parent); }
    void write(String s) { content.setLength(0); content.append(s); }
    void append(String s) { content.append(s); }
    String read() { return content.toString(); }
    @Override long size() { return content.length(); }
    @Override boolean isDirectory() { return false; }
}

final class Directory extends Node implements Iterable<Node> {
    private final TreeMap<String, Node> children = new TreeMap<>();             // sorted ls for free
    Directory(String name, Directory parent) { super(name, parent); }
    Node child(String name) { return children.get(name); }
    void add(Node n) { children.put(n.name, n); n.parent = this; }
    Node remove(String name) { return children.remove(name); }
    List<String> names() { return List.copyOf(children.keySet()); }
    boolean isEmpty() { return children.isEmpty(); }
    @Override long size() { long total = 0; for (Node n : children.values()) total += n.size(); return total; }
    @Override boolean isDirectory() { return true; }
    @Override public Iterator<Node> iterator() {                                // depth-first, pre-order, without exposing the map
        Deque<Iterator<Node>> stack = new ArrayDeque<>(); stack.push(children.values().iterator());
        return new Iterator<>() {
            @Override public boolean hasNext() { while (!stack.isEmpty() && !stack.peek().hasNext()) stack.pop(); return !stack.isEmpty(); }
            @Override public Node next() {
                if (!hasNext()) throw new NoSuchElementException();
                Node n = stack.peek().next();
                if (n instanceof Directory d) stack.push(d.children.values().iterator());
                return n;
            }
        };
    }
}

final class FileSystem {
    private final Directory root = new Directory("", null);
    private final ReadWriteLock lock = new ReentrantReadWriteLock();

    private static List<String> parts(String path) {
        if (!path.startsWith("/")) throw new IllegalArgumentException("absolute paths only: " + path);
        List<String> out = new ArrayList<>(); for (String p : path.split("/")) if (!p.isEmpty()) out.add(p); return out;
    }
    private Node resolve(String path) {                                         // null when missing
        Node cur = root;
        for (String p : parts(path)) { if (!(cur instanceof Directory d)) return null; cur = d.child(p); if (cur == null) return null; }
        return cur;
    }
    private Directory dir(String path) { Node n = resolve(path); if (n instanceof Directory d) return d; throw new NoSuchElementException("no such directory: " + path); }
    private static String parentOf(String path) { int i = path.lastIndexOf('/'); return i <= 0 ? "/" : path.substring(0, i); }
    private static String nameOf(String path) { List<String> p = parts(path); if (p.isEmpty()) throw new IllegalArgumentException("the root has no name"); return p.get(p.size() - 1); }
    private <T> T shared(Supplier<T> body) { lock.readLock().lock(); try { return body.get(); } finally { lock.readLock().unlock(); } }
    private <T> T exclusive(Supplier<T> body) { lock.writeLock().lock(); try { return body.get(); } finally { lock.writeLock().unlock(); } }

    void mkdir(String path) { exclusive(() -> {
        Directory cur = root;
        for (String p : parts(path)) {
            Node next = cur.child(p);
            if (next == null) { Directory d = new Directory(p, cur); cur.add(d); cur = d; }
            else if (next instanceof Directory d) cur = d;
            else throw new IllegalArgumentException(next.path() + " is a file");
        }
        return null; }); }
    void write(String path, String content) { exclusive(() -> { file(path, true).write(content); return null; }); }
    void append(String path, String content) { exclusive(() -> { file(path, true).append(content); return null; }); }
    private File file(String path, boolean create) {
        Directory parent = dir(parentOf(path)); String name = nameOf(path); Node n = parent.child(name);
        if (n instanceof File f) return f;
        if (n != null) throw new IllegalArgumentException(path + " is a directory");
        if (!create) throw new NoSuchElementException("no such file: " + path);
        File f = new File(name, parent); parent.add(f); return f;
    }
    String read(String path) { return shared(() -> file(path, false).read()); }
    List<String> ls(String path) { return shared(() -> { Node n = resolve(path); if (n == null) throw new NoSuchElementException(path); return n instanceof Directory d ? d.names() : List.of(n.name); }); }
    long du(String path) { return shared(() -> { Node n = resolve(path); if (n == null) throw new NoSuchElementException(path); return n.size(); }); }
    List<String> find(String path, Predicate<Node> filter) { return shared(() -> { List<String> out = new ArrayList<>(); for (Node n : dir(path)) if (filter.test(n)) out.add(n.path()); return out; }); }

    boolean rm(String path, boolean recursive) { return exclusive(() -> {
        Node n = resolve(path);
        if (n == null || n == root) return false;
        if (n instanceof Directory d && !d.isEmpty() && !recursive) return false;   // like rmdir on a non-empty directory
        n.parent.remove(n.name); n.parent = null; return true; }); }

    void mv(String from, String to) { exclusive(() -> {
        Node n = resolve(from);
        if (n == null || n == root) throw new NoSuchElementException(from);
        Directory target = dir(parentOf(to)); String newName = nameOf(to);
        for (Directory d = target; d != null; d = d.parent) if (d == n) throw new IllegalArgumentException("cannot move " + from + " into itself");   // O(depth) cycle check
        if (target.child(newName) != null) throw new IllegalArgumentException(to + " already exists");
        n.parent.remove(n.name); n.name = newName; target.add(n);                  // unlink, rename, link — no subtree copy
        return null; }); }
}

class Demo {
    static void run() {
        FileSystem fs = new FileSystem();
        fs.mkdir("/a/b/c"); fs.write("/a/b/x.txt", "hello"); fs.append("/a/b/x.txt", " world"); fs.write("/a/notes.md", "# hi");
        System.out.println(fs.ls("/a") + " " + fs.read("/a/b/x.txt") + " " + fs.du("/a"));        // [b, notes.md] hello world 15
        System.out.println(fs.find("/", n -> n.name.endsWith(".txt")));                            // [/a/b/x.txt]
        fs.mv("/a/b", "/b2");
        System.out.println(fs.ls("/") + " " + fs.find("/", n -> !n.isDirectory()));                // [a, b2] [/a/notes.md, /b2/x.txt]
        boolean cycle; try { fs.mv("/a", "/a/inner"); cycle = false; } catch (IllegalArgumentException e) { cycle = true; }
        System.out.println(fs.rm("/b2", false) + " " + fs.rm("/b2", true) + " " + fs.ls("/") + " " + cycle);   // false true [a] true
    }
}
```

## Extensions & follow-ups

- **Permissions and owners**: `mode`, `owner`, `group` on `Node`; a `PermissionChecker` consulted in `resolve` for each component (execute on directories) and at the leaf.
- **Symbolic links**: a third `Node` subclass holding a target path; `resolve` follows with a hop limit to stop loops.
- **Hard links**: content moves to an `Inode` shared by several directory entries with a link count; `rm` decrements.
- **File handles**: `open` returns a handle with an offset; `read`/`write` go through it; `rm` of an open file defers reclamation until close.
- **Fine-grained locking**: per-directory locks with lock coupling; ordered double-lock for `mv`.
- **Watchers**: [[Observer]] on directories for create/modify/delete events (inotify).
- **Persistence**: a write-ahead log of operations plus periodic snapshots — the same shape as [[Design a Key-Value Store]].

> [!question] What changes if…
> …`du` on a huge tree is called every second? (Cache a `subtreeSize` on each directory and update the ancestors on every write/append/rm/mv — O(depth) per mutation, O(1) per `du`; the Composite interface is unchanged.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| `TreeMap` children | sorted `ls`, O(log n) lookup | slower than a `HashMap` for huge directories that never list |
| One read-write lock | simple, correct, good for read-heavy use | writers serialise across unrelated subtrees |
| `mv` relinks the node | O(depth), no copy | `name` and `parent` are mutable (confined to the write lock) |
| Abstract `Node` with shared `path()` | no duplication | a third node type must fit the same base |
| Iterator drained under the lock | callers never see live structure | `find` materialises results instead of streaming |

## Red flags to avoid

> [!warning] What loses points here
> - A flat `Map<String, String>` of full paths presented as a file system (`ls` and `mv` become O(n) scans).
> - `instanceof` checks scattered through every operation instead of polymorphic `size()`.
> - `mv` that copies the subtree, or allows a directory to move into itself.
> - Returning internal child maps or nodes to callers.
> - No distinction between "not found", "not a directory" and "already exists".
> - Recursion on user-controlled depth without thinking about stack depth (the iterator uses an explicit stack).

## Interview script

- **Minute 0–4**: "Absolute paths; mkdir -p, write/append/read, sorted ls, rm with recursive flag, mv with a cycle check, find by predicate, du; text content; permissions and links out of scope."
- **Minute 5–14**: nouns; abstract `Node`, `File`, `Directory` with a sorted map; `FileSystem` with `resolve`; justify Composite (uniform size/path) and Iterator (find without exposing storage).
- **Minute 15–19**: the API; ask about parent creation, relative paths, ordering.
- **Minute 20–24**: concurrency — "one read-write lock; reads shared, structural changes exclusive; refinement is per-directory locks with ordered locking for mv."
- **Minute 25–40**: code `resolve`, `mkdir`, `file(path, create)`, `mv` with the cycle check, the iterator.
- **Minute 41–45**: cached subtree sizes, symlinks with a hop limit, inodes and hard links, watchers.

## Related

### Patterns
- [[Composite]] — files and directories as one type · [[Iterator]] — depth-first traversal · [[Visitor]] — when operations multiply

### Concurrency
- [[ReadWriteLock & StampedLock]] — shared reads, exclusive writes · [[Deadlock, Livelock & Starvation]] — ordered locking for a two-directory `mv`

### Similar problems
- [[Design a Text Editor with Undo Redo]] — another structure-centred design
- [[Design a Key-Value Store]] — flat namespace, the same durability questions
- [[Design an LRU Cache]] — a map plus a second structure kept in sync

### Framework
- [[Interfaces vs Abstract Classes]] — why `Node` is abstract · [[45-Minute LLD Framework]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `resolve` and `mv` from memory, including the O(depth) cycle check, then explain why the iterator uses an explicit stack.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] With per-directory locks, in what order does `mv /a/x /b/y` take its locks, and what happens if another thread runs `mv /b/z /a/w` at the same time?
- [ ] How does introducing inodes change `Node`, and which operations become cheaper?
