---
title: Design a Logging Framework
type: problem
category: Warm-up
tier: core
week: 1
patterns: [Chain of Responsibility, Singleton, Strategy]
tags: [problem, lld, warm-up]
aliases: [Logger LLD, Design a Logger]
summary: "A tiny domain that teaches three patterns cleanly: levels as an ordered enum, a Chain of Responsibility of handlers each with its own threshold and appender, Formatter and Appender as Strategies, a Singleton LogManager, and an async appender built on a BlockingQueue."
related: ["[[Chain of Responsibility]]", "[[Singleton]]", "[[Strategy]]", "[[Blocking Queues & Producer-Consumer]]", "[[Design a Rate Limiter]]", "[[Design a Notification System]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Design a Logging Framework

> [!abstract] In one sentence
> `Logger.info(msg)` builds an immutable `LogEvent`, drops it if below the logger's level, then passes it down a chain of `LogHandler`s where each decides "mine or not" by its own threshold and hands the event to its `Appender`, formatted by its `Formatter` — and the async appender just puts the event on a `BlockingQueue` for a worker thread.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> The console handler is set to WARN and the file handler to DEBUG. A DEBUG event arrives. In a Chain of Responsibility, does the first handler that *doesn't* want it stop the chain? What does that imply for how you write `handle`?

## Requirements

**Functional**

1. Levels `DEBUG < INFO < WARN < ERROR < FATAL`; a logger has a threshold and drops lower events.
2. Several appenders (console, file, network) receive the same event, each with its own threshold.
3. Output format is pluggable (plain text, JSON) per appender.
4. Loggers are obtained by name (`Logger.get("payments")`) and are shared; configuration is central.
5. Appending must not block the caller when the sink is slow — an async mode.
6. A log call records timestamp, level, logger name, thread name and message.
7. Thresholds can change at runtime without restarting.

**Non-functional**: `log` on a disabled level costs one enum comparison and no allocation; events are never reordered within one thread; shutdown flushes the async queue.

**Out of scope**: file rotation, structured context (MDC), configuration file parsing, log sampling — say each as an extension.

## Clarifying questions

| Ask | Assume |
|---|---|
| Is it a library or a service? | A library used in-process, like Log4j/SLF4J. |
| Hierarchical loggers (`a.b` inherits `a`)? | Not in the core; mention how the registry would walk the name. |
| Guaranteed delivery for async? | No — bounded queue, drop-oldest or block on full; choose and say so. |
| One format for all appenders? | No, per appender. |
| Thread safety expectations? | Many threads log concurrently; the appender is the shared resource. |
| What goes in the event? | Timestamp, level, logger, thread, message, optional throwable. |

## Entities & relationships

Nouns: *logger, level, event, handler, appender, formatter, manager*. `LogManager` (one per JVM) *owns* the named `Logger`s and the handler chain they share. A `Logger` *has* a `Level` threshold and the head `LogHandler`. A `LogHandler` *has* a threshold, an `Appender`, and `next`. An `Appender` *has* a `Formatter` and a sink. `AsyncAppender` *wraps* another appender with a queue and a worker — a [[Decorator]] in shape, though you introduce it as "the async wrapper". `LogEvent` is a record; it is created once and shared read-only down the chain.

## Class diagram

```mermaid
classDiagram
    class LogManager {
        <<enumeration>>
        INSTANCE
        +getLogger(String) Logger
        +setChain(LogHandler)
    }
    class Logger {
        -Level threshold
        +log(Level, String)
        +info(String)
    }
    class Level {
        <<enumeration>>
        +atLeast(Level) boolean
    }
    class LogEvent {
        <<record>>
        +Instant at
        +Level level
        +String message
    }
    class LogHandler {
        -Level threshold
        -Appender appender
        -LogHandler next
        +handle(LogEvent)
    }
    class Appender {
        <<interface>>
        +append(LogEvent)
    }
    class Formatter {
        <<interface>>
        +format(LogEvent) String
    }
    class ConsoleAppender
    class AsyncAppender {
        -BlockingQueue~LogEvent~ queue
    }
    LogManager o-- Logger
    Logger --> LogHandler : head
    LogHandler --> LogHandler : next
    LogHandler --> Appender
    Appender <|.. ConsoleAppender
    Appender <|.. AsyncAppender
    AsyncAppender o-- Appender : wraps
    ConsoleAppender --> Formatter
    Logger ..> LogEvent
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Logging Framework — Class diagram.excalidraw]]
> [[Design a Logging Framework — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).




## Patterns used and why

- [[Chain of Responsibility]] — the smell is a `for (appender : appenders) if (event.level >= appender.level) ...` loop inside `Logger`, which then grows filters (rate, package, regex). Each handler owns its own decision and the logger only knows `head.handle(e)`. The twist to say aloud: this is the *broadcast* variant — every handler sees the event, and nobody "consumes" it.
- [[Strategy]] twice — `Formatter` (text vs JSON) and `Appender` (console vs file vs socket). Both vary independently; one interface each.
- [[Singleton]] — `LogManager` as an enum: loggers must be shared by name across the whole process, and an enum singleton is thread-safe at class-init with no double-checked locking to get wrong.
- Not used: [[Observer]] — appenders are not subscribers that come and go at runtime; the chain is configured once.

## Key flows

```mermaid
sequenceDiagram
    participant A as App thread
    participant L as Logger
    participant H1 as Handler(WARN, console)
    participant H2 as Handler(DEBUG, async file)
    participant Q as BlockingQueue
    participant W as Worker thread
    A->>L: info("paid")
    L->>L: INFO atLeast threshold? yes, build LogEvent
    L->>H1: handle(event)
    H1->>H1: INFO atLeast WARN? no, skip
    H1->>H2: next.handle(event)
    H2->>Q: offer(event)
    H2-->>A: returns immediately
    W->>Q: take()
    W->>W: file.append(event)
```

## API

```java
// snippet
interface Logging {
    Logger getLogger(String name);                 // shared, created on first use
    void setLevel(String loggerName, Level level); // runtime change
    void shutdown();                               // flush async queues
}
// Logger: debug(String), info(String), warn(String), error(String, Throwable), isEnabled(Level)
```

`isEnabled(Level)` exists so callers can skip expensive message building — the same reason SLF4J has it.

## Concurrency

Three shared things. **Logger threshold**: read on every call, written rarely — a `volatile Level` is enough ([[Java Memory Model & Happens-Before]]). **Appender sink**: a file or socket written by many threads; either `synchronized append` (simple, serialises callers) or route everything through the `AsyncAppender` so only the worker touches the sink — the better answer, because it also removes I/O latency from the caller. **The queue**: `ArrayBlockingQueue` bounded; `offer` with drop-on-full keeps the app alive under a logging storm, `put` keeps every line at the cost of back-pressure. Say which and why ([[Blocking Queues & Producer-Consumer]]). The worker loop is the standard consumer; shutdown uses a poison event or `interrupt` plus drain ([[Threads & Executors]]). The `LogManager` registry is a `ConcurrentHashMap` with `computeIfAbsent`.

## Java implementation

```java
import java.time.Instant;
import java.util.*;
import java.util.concurrent.*;

enum Level {
    DEBUG, INFO, WARN, ERROR, FATAL;
    boolean atLeast(Level other) { return ordinal() >= other.ordinal(); }
}

record LogEvent(Instant at, Level level, String logger, String thread, String message) {}

interface Formatter { String format(LogEvent e); }
interface Appender { void append(LogEvent e); default void close() {} }

final class TextFormatter implements Formatter {
    public String format(LogEvent e) { return e.at() + " [" + e.thread() + "] " + e.level() + " " + e.logger() + " - " + e.message(); }
}

final class ConsoleAppender implements Appender {
    private final Formatter fmt;
    ConsoleAppender(Formatter fmt) { this.fmt = fmt; }
    public synchronized void append(LogEvent e) { System.out.println(fmt.format(e)); }   // sink is shared: serialise
}

/** Wraps any appender; callers only pay for an offer(). Bounded queue, drop on full. */
final class AsyncAppender implements Appender {
    private static final LogEvent POISON = new LogEvent(Instant.EPOCH, Level.DEBUG, "", "", "");
    private final BlockingQueue<LogEvent> queue;
    private final Appender inner;
    private final Thread worker;
    AsyncAppender(Appender inner, int capacity) {
        this.inner = inner; this.queue = new ArrayBlockingQueue<>(capacity);
        this.worker = new Thread(this::drain, "log-async"); worker.setDaemon(true); worker.start();
    }
    public void append(LogEvent e) { if (!queue.offer(e)) { /* dropped: count it, never block the app */ } }
    private void drain() {
        try { for (LogEvent e; (e = queue.take()) != POISON; ) inner.append(e); }
        catch (InterruptedException ie) { Thread.currentThread().interrupt(); }
    }
    public void close() { queue.offer(POISON); try { worker.join(); } catch (InterruptedException ie) { Thread.currentThread().interrupt(); } inner.close(); }
}

/** Chain link: decides by its own threshold, then always passes on (broadcast chain). */
final class LogHandler {
    private volatile Level threshold;
    private final Appender appender;
    private final LogHandler next;
    LogHandler(Level threshold, Appender appender, LogHandler next) { this.threshold = threshold; this.appender = appender; this.next = next; }
    void handle(LogEvent e) {
        if (e.level().atLeast(threshold)) appender.append(e);
        if (next != null) next.handle(e);
    }
    void setThreshold(Level l) { threshold = l; }
}

final class Logger {
    private final String name;
    private volatile Level threshold;
    private final LogHandler head;
    Logger(String name, Level threshold, LogHandler head) { this.name = name; this.threshold = threshold; this.head = head; }
    boolean isEnabled(Level l) { return l.atLeast(threshold); }
    void log(Level l, String msg) {
        if (!isEnabled(l)) return;                               // cheap exit, no allocation
        head.handle(new LogEvent(Instant.now(), l, name, Thread.currentThread().getName(), msg));
    }
    void debug(String m) { log(Level.DEBUG, m); }   void info(String m) { log(Level.INFO, m); }
    void warn(String m) { log(Level.WARN, m); }     void error(String m) { log(Level.ERROR, m); }
    void setLevel(Level l) { threshold = l; }
}

enum LogManager {                                                 // singleton: one registry per JVM
    INSTANCE;
    private final Map<String, Logger> loggers = new ConcurrentHashMap<>();
    private volatile LogHandler chain = new LogHandler(Level.INFO, new ConsoleAppender(new TextFormatter()), null);
    private volatile Level defaultLevel = Level.INFO;
    void configure(LogHandler head, Level defaultLevel) { this.chain = head; this.defaultLevel = defaultLevel; }
    Logger getLogger(String name) {
        return loggers.computeIfAbsent(name, n -> new Logger(n, defaultLevel, chain));
    }
}
```

```java
// snippet
Appender file = new AsyncAppender(new ConsoleAppender(new TextFormatter()), 10_000);   // stand-in for a FileAppender
LogHandler chain = new LogHandler(Level.WARN, new ConsoleAppender(new TextFormatter()),
                   new LogHandler(Level.DEBUG, file, null));
LogManager.INSTANCE.configure(chain, Level.DEBUG);
LogManager.INSTANCE.getLogger("payments").info("captured 499 paise");   // file only; console threshold is WARN
```

**Time** O(handlers) per enabled event, O(1) per disabled event · **Space** O(queue capacity) per async appender

## Extensions & follow-ups

- **Hierarchical loggers**: `getLogger("a.b.c")` inherits the nearest configured ancestor's level — walk the name in the manager, cache the result.
- **Filters beyond level**: add a `Filter` to the handler (regex on logger name, rate limit per message) — the chain shape stays.
- **MDC / context**: a `ThreadLocal<Map<String,String>>` copied into `LogEvent` at creation ([[ThreadLocal & Context Propagation]]); with virtual threads, copy at submission.
- **File rotation**: a `RollingFileAppender` that swaps the sink by size/time — purely inside one appender.
- **Structured JSON**: another `Formatter`; nothing else changes — say it to prove the seam.

> [!question] What changes if…
> …the interviewer wants a handler that *stops* the chain (for example "drop everything from package X")? (Return a boolean from `handle`, or let a handler choose not to call `next` — now it is the classic consume-or-pass chain.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Broadcast chain (every handler sees the event) | Multiple sinks with their own thresholds | Not the textbook "first handler wins" chain; say so |
| Async with drop-on-full | App never blocks on logging | Lost lines under a storm; must count drops |
| Enum singleton manager | Thread-safe, trivial | Hard to have two configurations in one test JVM |
| Level check before event creation | Disabled logs are almost free | Message string is still built by the caller unless they check `isEnabled` |

## Red flags to avoid

> [!warning] What loses points here
> - Levels as `int` constants or strings compared with `equals`.
> - Formatting the message before checking the level.
> - An unbounded `LinkedBlockingQueue` with no mention of what happens when the sink is slower than the app.
> - A handler that forgets to call `next` on the skip path, silently dropping the event for later appenders.
> - Hand-rolled double-checked locking for the singleton when an enum does the job.

## Interview script

- **Minute 0–3**: confirm levels, multiple appenders with thresholds, pluggable format, async, named loggers; rotation and config files out of scope.
- **Minute 4–6**: nouns; split hot path (logger, event, chain) from configuration (manager).
- **Minute 7–14**: diagram; Chain of Responsibility with its broadcast twist, two Strategies, enum Singleton.
- **Minute 15–18**: API, including `isEnabled`.
- **Minute 19–24**: concurrency: volatile thresholds, serialised sink, bounded queue with a stated full-queue policy.
- **Minute 25–40**: code `Level`, `LogHandler`, `AsyncAppender`, `Logger.log`.
- **Minute 41–45**: extensions: MDC, hierarchical loggers, rolling files.

## Related

### Patterns
- [[Chain of Responsibility]] · [[Strategy]] · [[Singleton]] · [[Decorator]] — the async wrapper's real shape

### Concurrency
- [[Blocking Queues & Producer-Consumer]] · [[Java Memory Model & Happens-Before]] · [[Threads & Executors]] · [[ThreadLocal & Context Propagation]]

### Similar problems
- [[Design a Notification System]] — appenders and senders are the same seam
- [[Design a Rate Limiter]] — same week; add it as a handler filter
- [[Design a Pub-Sub System]] — the async queue, generalised

### Framework
- [[45-Minute LLD Framework]] · [[Java Idioms for LLD]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `LogHandler.handle` and `AsyncAppender.drain` from memory, then explain why the poison-pill shutdown is safe with a bounded queue.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Should the chain live on the logger or the manager, given runtime reconfiguration?
- [ ]
