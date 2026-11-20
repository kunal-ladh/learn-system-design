---
title: Command
type: pattern
category: Behavioral
tier: core
tags: [pattern, behavioral, core]
aliases: [Command pattern, Undoable operation, Action object, Task object]
summary: "Command turns an operation into an object with execute (and usually undo) so it can be queued, logged, scheduled, retried, batched or reversed — the text editor's undo stack, a job scheduler's tasks, a game's move history, a transactional script — and the invoker that runs commands knows nothing about what they do; in Java a command is a record implementing a one- or two-method interface, and the key design decisions are what state undo needs and whether the receiver or the command owns it."
related: ["[[Design Patterns Overview]]", "[[Memento]]", "[[Strategy]]", "[[Observer]]", "[[Design a Text Editor with Undo Redo]]", "[[Design a Job Scheduler]]", "[[Design Chess]]", "[[Design Snake and Ladder]]"]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Command

> [!abstract] In one sentence
> Wrap "do this to that receiver with these arguments" in an object with `execute()` and, when reversal matters, `undo()`, so an invoker can hold commands in a stack (undo/redo), a queue (scheduling), a log (replay, audit) or a batch (transactions) without knowing their types — and the thing that makes undo correct is that each command captures exactly the state it needs to reverse itself at execute time.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A text editor supports insert, delete and replace with undo/redo. For `delete(from, to)`, what must the command remember at execute time so that `undo` works, and what happens to the redo stack when a new command is executed after an undo?

## Intent

Encapsulate a request as an object, letting you parameterise clients with different requests, queue or log requests, and support undoable operations.

## Problem it solves (the smell)

An editor with `undo()` implemented as a giant `switch (lastAction.type)`; a scheduler whose `run()` knows every job class; a game whose move history is a list of strings re-parsed to replay. Each caller knows the receiver's API and its inverse; adding an operation touches the invoker, the undo logic and the log format. Command gives every operation one shape, so invokers are generic and the inverse lives next to the forward action.

## Structure

```mermaid
classDiagram
    class Command {
        <<interface>>
        +execute()
        +undo()
    }
    class InsertText {
        <<record>>
        +doc: Document
        +pos: int
        +text: String
    }
    class DeleteRange {
        -removed: String
        +execute()
        +undo()
    }
    class Document {
        -text: StringBuilder
        +insert(pos, text)
        +delete(from, to) String
    }
    class History {
        -undo: Deque~Command~
        -redo: Deque~Command~
        +run(cmd)
        +undo()
        +redo()
    }
    Command <|.. InsertText
    Command <|.. DeleteRange
    InsertText --> Document : receiver
    DeleteRange --> Document : receiver
    History o-- Command : stacks
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Command — Structure.excalidraw]]
> [[Command — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Command** (interface), **ConcreteCommand** (captures receiver + arguments + whatever undo needs), **Receiver** (the object the command acts on), **Invoker** (history, queue, scheduler — runs commands without knowing them), **Client** (creates commands and hands them to the invoker).

## Java implementation

```java
import java.util.*;

final class Document {                                     // the receiver: knows how to edit, nothing about undo
    private final StringBuilder text = new StringBuilder();
    void insert(int pos, String s) { text.insert(pos, s); }
    String delete(int from, int to) { String removed = text.substring(from, to); text.delete(from, to); return removed; }
    @Override public String toString() { return text.toString(); }
}

interface Command {
    void execute();
    void undo();
}

record InsertText(Document doc, int pos, String text) implements Command {   // stateless beyond its arguments: a record
    public void execute() { doc.insert(pos, text); }
    public void undo() { doc.delete(pos, pos + text.length()); }
}

final class DeleteRange implements Command {               // needs state captured at execute time: a class
    private final Document doc; private final int from, to;
    private String removed;                                 // what undo must put back
    DeleteRange(Document doc, int from, int to) { this.doc = doc; this.from = from; this.to = to; }
    public void execute() { removed = doc.delete(from, to); }
    public void undo() { doc.insert(from, removed); }
}

final class ReplaceRange implements Command {              // composite of two commands: undo runs them in reverse
    private final List<Command> steps;
    ReplaceRange(Document doc, int from, int to, String with) {
        steps = List.of(new DeleteRange(doc, from, to), new InsertText(doc, from, with));
    }
    public void execute() { for (Command c : steps) c.execute(); }
    public void undo() { for (int i = steps.size() - 1; i >= 0; i--) steps.get(i).undo(); }
}

final class History {                                      // the invoker: generic over commands
    private final Deque<Command> undo = new ArrayDeque<>();
    private final Deque<Command> redo = new ArrayDeque<>();
    private final int limit;
    History(int limit) { this.limit = limit; }

    void run(Command c) {
        c.execute();
        undo.push(c);
        if (undo.size() > limit) undo.removeLast();
        redo.clear();                                       // a new action after undo invalidates the redo branch
    }
    boolean undo() { if (undo.isEmpty()) return false; Command c = undo.pop(); c.undo(); redo.push(c); return true; }
    boolean redo() { if (redo.isEmpty()) return false; Command c = redo.pop(); c.execute(); undo.push(c); return true; }
}

class Demo {
    static void run() {
        Document doc = new Document(); History h = new History(100);
        h.run(new InsertText(doc, 0, "hello world"));
        h.run(new ReplaceRange(doc, 6, 11, "there"));
        System.out.println(doc);           // hello there
        h.undo();  System.out.println(doc); // hello world
        h.redo();  System.out.println(doc); // hello there
        h.undo(); h.run(new DeleteRange(doc, 0, 6));
        System.out.println(doc + " | redo possible: " + h.redo());   // world | redo possible: false
    }
}
```

The scheduling shape — commands as tasks with no undo, queued and executed later by an invoker that also owns retries:

```java
import java.util.*;
import java.util.concurrent.*;

interface Task { void run() throws Exception; String name(); }

record SendEmail(String to) implements Task {
    public void run() { System.out.println("email " + to); }
    public String name() { return "email:" + to; }
}

final class TaskQueue {                                    // invoker: order, retry, dead-letter; knows no task types
    private final BlockingQueue<Task> queue = new LinkedBlockingQueue<>();
    private final Map<String, Integer> attempts = new ConcurrentHashMap<>();
    private final List<String> deadLetter = new ArrayList<>();
    void submit(Task t) { queue.add(t); }
    void drain(int maxAttempts) {
        Task t;
        while ((t = queue.poll()) != null) {
            try { t.run(); }
            catch (Exception e) {
                int n = attempts.merge(t.name(), 1, Integer::sum);
                if (n < maxAttempts) queue.add(t); else deadLetter.add(t.name());
            }
        }
    }
}
```

## A real example from fintech/backend

A ledger posts *journal entries* as commands: `PostEntry(debit, credit, amount)` whose reversal is a compensating `PostEntry` with the sides swapped — the undo is not "delete" but a new command, which is how financial systems reverse anything. Batch jobs are commands with idempotency keys queued to SQS; the consumer is the invoker with retries and a dead-letter queue ([[Design a Job Scheduler]]). Maker-checker workflows store the *command* (raise limit to X) pending approval and execute it on the checker's confirmation.

> [!example] Where Spring and the JDK use it
> `Runnable` and `Callable` are commands; `ExecutorService` is the invoker; `java.util.concurrent.Future` is the handle. Spring Batch `Tasklet`, Quartz `Job`, `TransactionTemplate.execute(callback)` and `JdbcTemplate.execute(statementCallback)` wrap work as objects; Swing `Action` and `UndoableEdit` are the undo form. HTTP itself: a request is a command object the server dispatches.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Undo/redo, queuing, logging, replay fall out of one shape | A class or record per operation |
| Invokers are generic and testable | Undo state capture is subtle: commands must snapshot what they need at execute time |
| Composite commands (macros, transactions) for free | Memory: a history of commands holds their captured state |
| Commands can be serialised (audit, event sourcing) | Commands that reference live receivers cannot be stored across restarts without an id-based receiver lookup |

## Related patterns and how to tell them apart

- [[Memento]] — undo by snapshotting the whole state, instead of per-command inverses; cheaper to write, costlier in memory; the two combine (a command stores a memento).
- [[Strategy]] — "how to do it now" versus Command's "a thing to do later, maybe undo".
- [[Observer]] — events report the past; commands request the future.
- [[Chain of Responsibility]] — a command often travels the chain as the request.
- [[Template Method]] — a command's `execute` may use a template for validate → act → audit.

## LLD problems that use it

**In the design:** [[Design a Text Editor with Undo Redo]] (the canonical one — insert, delete and macro commands with `execute`/`undo` and two stacks), [[Design Chess]] (a move executed for real, and executed-then-undone to test whether it leaves the king in check), [[Design Snake and Ladder]] (the light form — turns recorded as values for replay), [[Design a Job Scheduler]] (a job is an action packaged to run later, be retried and be cancelled).

**Deliberately left out — and worth being able to say why:** [[Design an ATM]] (reversing a transaction is a bank call, not an undo), [[Design Splitwise]] (corrections are new expenses), [[Design BookMyShow]] (cancel is a transition with compensation), [[Design a Key-Value Store]] (log records are data, not objects with behaviour), [[Design Stack Overflow]] (retracting a vote is a domain operation), [[Design Tic Tac Toe]] (history is a deque of moves).

## Interview script

"Every edit is a command with `execute` and `undo`; the editor's history is two stacks. Insert undoes by deleting its own text; delete captures the removed text at execute time so it can put it back; replace is a composite that undoes in reverse. Running a new command clears the redo stack. The document knows how to edit and nothing about history; the history knows nothing about edits. The same shape with no `undo` is my job scheduler: tasks queued, retried, dead-lettered by an invoker that never sees a task's type."

## Spot the misuse

```java
// snippet — undo that cannot work, and a command that knows the invoker
record DeleteRange(Document doc, int from, int to) implements Command {
    public void execute() { doc.delete(from, to); }
    public void undo() { doc.insert(from, ""); }                       // 1: the removed text was never captured
}
class SaveCommand implements Command {
    History history;                                                   // 2: command depends on the invoker to clear its own stack
    public void execute() { file.write(doc); history.clear(); }
    public void undo() { }                                             // 3: silent no-op: an "undoable" save that is not
}
```

> [!example]- The fix
> Capture `removed` in `execute` (a class, not a record, or a record that returns a new undo command); keep history policy in the invoker (`run(cmd, clearsHistory = true)` or a marker interface `NonUndoable` the history checks); make non-undoable commands explicit rather than pretending.

## Related

### Prerequisites
- [[Immutability & Value Objects]] — command arguments are values; captured undo state is the exception

### Builds on this
- [[Memento]], [[Strategy]], [[Observer]], [[Chain of Responsibility]] — the neighbours above
- [[Blocking Queues & Producer-Consumer]] — the queue the scheduler's invoker runs on

### Problems that use it
- [[Design a Text Editor with Undo Redo]] · [[Design a Job Scheduler]] · [[Design Chess]] · [[Design Snake and Ladder]]

## Personal understanding

> [!question] Explain it without the note
> Write `History` and `DeleteRange` from memory, then explain what `redo.clear()` protects against with a concrete sequence of edits.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can draw the five roles
- [ ] I can name when NOT to use it (a single synchronous call with no history, queue or reversal)
- [ ] I can write undo/redo with two stacks in five minutes
- [ ] I can explain compensating commands versus deletion to a colleague

## Open questions
- [ ] How do you make the history survive a restart — serialise commands (needs receivers found by id) or mementos?
- [ ] For a collaborative editor, why does per-user undo break the two-stack model, and what replaces it?
