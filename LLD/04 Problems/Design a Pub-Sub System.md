---
title: Design a Pub-Sub System
type: problem
category: Scheduling & Concurrency
tier: core
week: 7
patterns: [Observer, Strategy]
tags: [problem, lld, scheduling-concurrency]
aliases: [Pub sub LLD, Message broker design, In-memory Kafka, Event bus design]
summary: "An in-memory broker where each Topic is an append-only log guarded by a ReentrantLock and a Condition, publishers append and signal, and every Subscription is a pull consumer with its own offset and its own worker thread that reads the next message, delivers it to a handler with bounded retries, dead-letters on final failure and only then advances — publishers never block on slow consumers, replay is 'set the offset', ordering is per topic, delivery is at-least-once, and retention trims the log from the front. The pull-from-a-log choice versus push-into-per-subscriber-queues is the design decision to argue."
related: ["[[Observer]]", "[[Strategy]]", "[[Blocking Queues & Producer-Consumer]]", "[[ReentrantLock & Conditions]]", "[[Virtual Threads]]", "[[Design a Notification System]]", "[[Design a Job Scheduler]]", "[[Design a Logging Framework]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design a Pub-Sub System

> [!abstract] In one sentence
> `Topic.publish` appends a `Message` with the next offset under the topic lock and signals the condition; `Subscription.run` loops `topic.read(offset, timeout)` which waits on that condition until a message exists at the offset, delivers it through a `MessageHandler` with `maxAttempts` retries, dead-letters on exhaustion and advances the offset only after handling — so consumers are independent, slow ones just lag, replay is one assignment, and the publisher's cost is O(1) regardless of how many subscribers exist.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Ten subscribers, one of them 100× slower than the rest. In a push design with one queue per subscriber, what happens to the publisher and to memory? In a pull-from-log design, what happens instead, and what bounds memory?

## Requirements

**Functional**

1. Publishers publish messages to named topics; subscribers subscribe to topics with a handler.
2. Every subscriber receives every message on its topic, in publish order, exactly once *in the happy path* and at least once under failure.
3. A failing handler is retried a bounded number of times; a message that still fails goes to a dead-letter sink and the subscriber moves on.
4. A subscriber can start from the earliest retained message, the latest, or a specific offset (replay).
5. A slow subscriber never slows the publisher or other subscribers.
6. Topics retain a bounded number of messages; older ones are dropped.
7. Partitions and consumer groups, persistence, exactly-once, filtering by key: extensions.

**Non-functional**: publish O(1) under contention; per-topic ordering; no unbounded memory from slow consumers; graceful shutdown drains in-flight deliveries; the core testable with virtual threads and no network.

**Out of scope, say it out loud**: durability across restarts, network protocol, cluster replication, schema registry.

## Clarifying questions

| Ask | Assume |
|---|---|
| Push or pull? | Pull from a log, like Kafka; say why (independence, replay, backpressure for free). |
| Delivery guarantee? | At-least-once with retries, dead letters; handlers should be idempotent. |
| Ordering? | Per topic (per partition once partitions exist). |
| Retention? | Last N messages per topic; a consumer behind the trim is reset to earliest. |
| Threading? | One worker per subscription (a virtual thread). |
| Fan-in from many publishers? | Yes; the topic lock serialises appends only. |

## Entities & relationships

Nouns: *broker, topic, message, offset, publisher, subscriber, subscription, handler, retry, dead letter, retention, consumer group, partition*. Verbs: *publish, subscribe, read, deliver, retry, dead-letter, commit, replay, trim*.

`Message` is a value (topic, offset, key, payload). `Topic` owns the log, the lock/condition and retention. `Subscription` owns an offset, a handler, a retry budget, a dead-letter sink and a worker loop. `Broker` owns topics and the executor and creates subscriptions. `RetryPolicy` and `RetentionPolicy` are strategies (fixed attempts and max-size in the core).

## Class diagram

```mermaid
classDiagram
    class Broker {
        -topics: Map~String, Topic~
        -workers: ExecutorService
        +topic(name) Topic
        +publish(topic, key, payload) Message
        +subscribe(topic, id, handler, fromOffset) Subscription
        +shutdown()
    }
    class Topic {
        -name: String
        -log: ArrayDeque~Message~
        -base: long
        -lock: ReentrantLock
        -appended: Condition
        -retention: int
        +publish(key, payload) Message
        +read(offset, timeoutMs) Message
        +earliest() long
        +latest() long
    }
    class Message {
        <<record>>
        +topic: String
        +offset: long
        +key: String
        +payload: String
    }
    class Subscription {
        -id: String
        -topic: Topic
        -offset: AtomicLong
        -handler: MessageHandler
        -maxAttempts: int
        -deadLetters: Consumer~Message~
        -running: boolean
        +run()
        +seek(offset)
        +stop()
    }
    class MessageHandler {
        <<interface>>
        +handle(message)
    }
    Broker "1" o-- "*" Topic
    Broker "1" o-- "*" Subscription
    Topic "1" *-- "*" Message : log
    Subscription --> Topic : reads
    Subscription --> MessageHandler
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Pub-Sub System — Class diagram.excalidraw]]
> [[Design a Pub-Sub System — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Observer]] — the whole system is Observer with a twist: subscribers are *pulling* observers with their own cursors, which decouples their speed from the subject's. The naive push Observer (subject calls every listener synchronously) is the smell this design fixes.
- [[Strategy]] — retry policy (fixed, exponential backoff), retention (count, age, size), start position (earliest/latest/offset), dead-letter sink.
- Producer–consumer with a lock and condition rather than a `BlockingQueue` per subscriber, because the log is shared and consumers index into it ([[Blocking Queues & Producer-Consumer]], [[ReentrantLock & Conditions]]).
- Not used: Singleton for the broker (inject it), Command (messages are data, not actions), Mediator (the topic is simpler than a mediator).

## Key flows

```mermaid
sequenceDiagram
    participant P as Publisher
    participant T as Topic (lock + condition)
    participant S1 as Subscription fast (offset 3)
    participant S2 as Subscription slow (offset 0)
    S1->>T: read(3, 100ms) waits on condition
    P->>T: publish(key, payload)
    T->>T: lock, append offset 3, trim if over retention, signalAll, unlock
    T-->>S1: Message(offset 3)
    S1->>S1: handler.handle, retries on failure, then offset = 4
    S2->>T: read(0, 100ms)
    T-->>S2: Message(offset 0) immediately, no waiting
    Note over S2: lag = 4, nobody waits for it
```

## API

```java
// snippet
interface BrokerApi {
    Topic topic(String name);                                                  // creates on first use
    Message publish(String topic, String key, String payload);                 // returns the assigned offset
    Subscription subscribe(String topic, String subscriberId, MessageHandler handler, long fromOffset);   // -1 = latest
    void unsubscribe(String subscriberId);                                     // stops the worker after the in-flight delivery
    long lag(String subscriberId);                                             // latest - offset
    void shutdown();                                                           // stops workers, drains in-flight
}
```

## Concurrency

The **log** is the only shared mutable structure, guarded by one `ReentrantLock` per topic with a `Condition` that `publish` signals and `read` awaits — the textbook producer–consumer, except consumers don't remove anything, they index by offset. Publish holds the lock for an append and a trim: O(1), so a thousand subscribers cost the publisher nothing. **Each subscription's offset** is touched only by its own worker (plus `seek`, which is why it's an `AtomicLong`). **Retries** happen inside the worker, so a poison message delays that subscriber only. **Shutdown** flips a `volatile running` flag and the worker exits after the current delivery completes — never mid-handler. **Retention** can trim a message a slow consumer hasn't read; `read` then throws, and the worker resets to `earliest()` — say this out loud, it is the honest failure mode of bounded logs. Say: immutable (`Message`), locked (log + condition), atomic (offsets), confined (each worker's loop).

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.*;
import java.util.function.*;

record Message(String topic, long offset, String key, String payload) {}
interface MessageHandler { void handle(Message m) throws Exception; }

final class Topic {
    final String name; private final int retention;
    private final ArrayDeque<Message> log = new ArrayDeque<>();                  // offsets base .. base + size - 1
    private long base = 0;
    private final ReentrantLock lock = new ReentrantLock(); private final Condition appended = lock.newCondition();
    Topic(String name, int retention) { this.name = name; this.retention = retention; }

    Message publish(String key, String payload) {
        lock.lock();
        try {
            Message m = new Message(name, base + log.size(), key, payload);
            log.addLast(m);
            if (log.size() > retention) { log.pollFirst(); base++; }           // bounded memory: drop the oldest
            appended.signalAll();                                               // wake every waiting consumer
            return m;
        } finally { lock.unlock(); }
    }
    Message read(long offset, long timeoutMs) throws InterruptedException {     // null on timeout; throws if trimmed away
        lock.lock();
        try {
            long deadline = System.nanoTime() + timeoutMs * 1_000_000;
            while (offset >= base + log.size()) {                               // nothing there yet: wait, re-check (spurious wakeups)
                long left = deadline - System.nanoTime();
                if (left <= 0) return null;
                appended.awaitNanos(left);
            }
            if (offset < base) throw new NoSuchElementException("offset " + offset + " trimmed; earliest is " + base);
            Iterator<Message> it = log.iterator(); for (long i = base; i < offset; i++) it.next();   // O(n) walk; an array ring buffer makes this O(1)
            return it.next();
        } finally { lock.unlock(); }
    }
    long earliest() { lock.lock(); try { return base; } finally { lock.unlock(); } }
    long latest() { lock.lock(); try { return base + log.size(); } finally { lock.unlock(); } }
}

final class Subscription implements Runnable {
    final String id; private final Topic topic; private final MessageHandler handler; private final int maxAttempts; private final Consumer<Message> deadLetters;
    private final AtomicLong offset; private volatile boolean running = true;
    Subscription(String id, Topic topic, MessageHandler handler, int maxAttempts, Consumer<Message> deadLetters, long fromOffset) {
        this.id = id; this.topic = topic; this.handler = handler; this.maxAttempts = maxAttempts; this.deadLetters = deadLetters;
        this.offset = new AtomicLong(fromOffset < 0 ? topic.latest() : fromOffset);
    }
    @Override public void run() {
        while (running) {
            try {
                Message m = topic.read(offset.get(), 100);
                if (m == null) continue;                                        // timeout: loop and re-check running
                deliver(m);
                offset.incrementAndGet();                                       // advance only after handling (at-least-once)
            } catch (NoSuchElementException trimmed) { offset.set(topic.earliest()); }
              catch (InterruptedException e) { Thread.currentThread().interrupt(); return; }
        }
    }
    private void deliver(Message m) {
        for (int attempt = 1; attempt <= maxAttempts; attempt++) {
            try { handler.handle(m); return; }
            catch (Exception e) { if (attempt == maxAttempts) deadLetters.accept(m); }   // poison: park it, move on
        }
    }
    void seek(long newOffset) { offset.set(newOffset); }
    long offset() { return offset.get(); }
    long lag() { return topic.latest() - offset.get(); }
    void stop() { running = false; }
}

final class Broker {
    private final Map<String, Topic> topics = new ConcurrentHashMap<>();
    private final Map<String, Subscription> subs = new ConcurrentHashMap<>();
    private final ExecutorService workers = Executors.newVirtualThreadPerTaskExecutor();
    private final int retention, maxAttempts; private final Consumer<Message> deadLetters;
    Broker(int retention, int maxAttempts, Consumer<Message> deadLetters) { this.retention = retention; this.maxAttempts = maxAttempts; this.deadLetters = deadLetters; }
    Topic topic(String name) { return topics.computeIfAbsent(name, n -> new Topic(n, retention)); }
    Message publish(String topic, String key, String payload) { return topic(topic).publish(key, payload); }
    Subscription subscribe(String topic, String id, MessageHandler handler, long fromOffset) {
        Subscription s = new Subscription(id, topic(topic), handler, maxAttempts, deadLetters, fromOffset);
        subs.put(id, s); workers.submit(s); return s;
    }
    void unsubscribe(String id) { Subscription s = subs.remove(id); if (s != null) s.stop(); }
    void shutdown() { subs.values().forEach(Subscription::stop); workers.close(); }   // close() waits for the loops to exit
}

class Demo {
    static void run() throws Exception {
        List<Message> dead = new CopyOnWriteArrayList<>();
        Broker broker = new Broker(100, 2, dead::add);
        List<String> fast = new CopyOnWriteArrayList<>(), flaky = new CopyOnWriteArrayList<>();
        Subscription s1 = broker.subscribe("orders", "fast", m -> fast.add(m.payload()), 0);
        Subscription s2 = broker.subscribe("orders", "flaky", m -> { if (m.payload().equals("poison")) throw new RuntimeException("boom"); flaky.add(m.payload()); }, 0);
        for (String p : List.of("a", "b", "poison", "c", "d")) broker.publish("orders", "k", p);
        while (s1.lag() > 0 || s2.lag() > 0) Thread.sleep(10);                 // both caught up; nobody waited for anybody
        List<String> late = new CopyOnWriteArrayList<>();
        Subscription s3 = broker.subscribe("orders", "late", m -> late.add(m.payload()), 0);   // replay from the start
        while (s3.lag() > 0) Thread.sleep(10);
        broker.shutdown();
        System.out.println("fast=" + fast + " flaky=" + flaky + " dead=" + dead.stream().map(Message::payload).toList() + " late=" + late.size());
        // fast=[a, b, poison, c, d] flaky=[a, b, c, d] dead=[poison] late=5
    }
}
```

## Extensions & follow-ups

- **Partitions**: a topic becomes N logs; `publish` hashes the key to a partition; ordering is per partition; a consumer group assigns partitions to members — the `Topic` class above is one partition.
- **Consumer groups**: several workers share one offset per partition; rebalancing moves partitions between members ([[Observer]] on membership).
- **Backoff**: `RetryPolicy` returning a delay per attempt; the worker sleeps (virtual threads make this cheap).
- **Persistence**: append the log to a file with an index of offset → position; `read` becomes a file read; offsets are committed to a store.
- **Exactly-once**: idempotent handlers keyed by offset, or transactional offset commits alongside the handler's own writes — say that "exactly-once delivery" is really "effectively-once processing".
- **Filtering**: a `Predicate<Message>` per subscription applied before delivery; the offset still advances.
- **Ring buffer**: replace the deque walk in `read` with an array indexed by `offset % capacity`.

> [!question] What changes if…
> …a subscriber must process keys in order but can parallelise across keys? (Partition by key and run one worker per partition per subscriber — the log and the worker loop don't change, the fan-out does.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Pull from a shared log | publisher O(1), replay for free, backpressure as lag | consumers poll (with a condition, so cheap) and retention can outrun them |
| Per-subscription worker | isolation of slow or failing subscribers | one thread per subscription (virtual threads make it fine) |
| Advance offset after handling | at-least-once | duplicates after a crash mid-handler; handlers must be idempotent |
| Dead-letter and move on | one poison message cannot stall a topic | someone must drain the dead letters |

## Red flags to avoid

> [!warning] What loses points here
> - The topic calling every handler inline on `publish` (one slow subscriber blocks the publisher; one exception loses the message for the rest).
> - Per-subscriber unbounded queues with no overflow policy.
> - Advancing the offset *before* the handler runs ("at-most-once by accident").
> - Retrying forever on a poison message.
> - `Thread.sleep` polling without a condition.
> - Claiming exactly-once delivery without saying what it means.

## Interview script

- **Minute 0–4**: "Topics, publish, subscribe with handlers; per-topic order; at-least-once with bounded retries and dead letters; replay from an offset; slow subscribers don't affect others; bounded retention; in-memory."
- **Minute 5–14**: nouns; `Topic` as a log with lock + condition; `Subscription` as a pull worker with an offset; `Broker`; strategies for retry/retention; justify pull over push.
- **Minute 15–19**: the API; ask about ordering and delivery guarantees.
- **Minute 20–24**: concurrency — "one lock per topic for append/trim/signal; consumers index into the log; offsets atomic; retries inside the worker; shutdown via a volatile flag."
- **Minute 25–40**: code `publish`, `read` with the await loop, the worker loop with `deliver`.
- **Minute 41–45**: partitions and consumer groups, persistence, exactly-once semantics, backoff.

## Related

### Patterns
- [[Observer]] — the pulling observer · [[Strategy]] — retry, retention, start position

### Concurrency
- [[Blocking Queues & Producer-Consumer]] — the shape underneath · [[ReentrantLock & Conditions]] — `awaitNanos` and `signalAll` · [[Virtual Threads]] — one worker per subscription

### Similar problems
- [[Design a Notification System]] — a consumer of this broker
- [[Design a Job Scheduler]] — workers pulling from a queue with retries
- [[Design a Logging Framework]] — async appenders are tiny pub-sub systems

### Framework
- [[Concurrency in LLD Interviews]] — how to narrate the lock and the condition · [[45-Minute LLD Framework]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `Topic.read` with the condition loop from memory, then explain why the offset advances after `deliver` and what that implies for handlers.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] `signalAll` wakes every subscriber on every publish — when does that become the bottleneck, and what replaces it?
- [ ] If retention trims a message a subscriber hasn't read, should the subscriber reset to earliest, skip to latest, or fail loudly? Who decides?
