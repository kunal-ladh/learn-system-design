---
title: synchronized & Intrinsic Locks
type: concept
category: Concurrency
tags: [concept, concurrency]
aliases: [Monitor, Intrinsic lock, synchronized keyword, wait notify]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Java Memory Model & Happens-Before]]", "[[ReentrantLock & Conditions]]", "[[Atomics & CAS]]", "[[Deadlock, Livelock & Starvation]]", "[[Thread-Safe Class Design]]", "[[Virtual Threads]]"]
summary: "Every Java object carries a monitor; synchronized acquires it for a block or method, giving mutual exclusion, reentrancy and a happens-before edge from unlock to lock, which is enough to make a check-then-act compound atomic — the right default for small critical sections, with ReentrantLock reserved for timeouts, fairness, or multiple wait sets."
created: 2026-11-04
updated: 2026-11-04
---

# synchronized & Intrinsic Locks

> [!abstract] In one sentence
> `synchronized` turns a compound action into an atomic one by making every thread queue on the same object's monitor, and because the JMM pairs unlock with the next lock it also publishes everything the holder wrote — so one keyword fixes both halves of a race, provided every access to the state goes through the same monitor.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `synchronized int getBalance()` and a plain `void withdraw(int amt) { balance -= amt; }`. Is `balance` protected? What exactly does synchronising only the getter buy you?

## Definition

Each object (and each `Class` object) has an intrinsic lock, the **monitor**. `synchronized (obj) { … }` acquires it on entry and releases it on every exit path, including exceptions. `synchronized` on an instance method locks `this`; on a static method it locks `Foo.class`. The lock is **reentrant**: a thread that holds it can re-enter without deadlocking itself, and a count is kept. Monitors also carry one **wait set**: `obj.wait()` releases the lock and parks until `obj.notify()` / `notifyAll()`, then re-acquires it before returning. There is no `tryLock`, no timeout on acquisition, and no interruption while waiting for the lock.

## Problem solved

Most races are compound actions on shared state — read then write, check then act, iterate then modify. `synchronized` makes the whole compound happen as if alone, and the unlock → lock edge makes the writes visible to the next holder ([[Java Memory Model & Happens-Before]]). It is the cheapest correct tool for a short critical section: uncontended acquisition is a single CAS on the object header, and the JVM inflates to an OS mutex only under contention.

## How it works

```mermaid
flowchart TD
    e(["thread reaches synchronized(obj)"])
    d1{"monitor free?"}
    own["acquire: owner = me, count = 1"]
    d2{"owner == me?<br/>(reentrant)"}
    inc["count++"]
    park["park in entry queue"]
    body["run block"]
    dec["count--"]
    d3{"count == 0?"}
    rel["release: unlock edge,<br/>wake one waiter"]
    e --> d1
    d1 -->|"yes"| own
    d1 -->|"no"| d2
    d2 -->|"yes"| inc
    d2 -->|"no"| park
    park --> d1
    own --> body
    inc --> body
    body --> dec
    dec --> d3
    d3 -->|"yes"| rel
    d3 -->|"no"| body
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[synchronized & Intrinsic Locks — How it works.excalidraw]]
> [[synchronized & Intrinsic Locks — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



JVM detail worth one sentence in an interview: the lock lives in the object header (mark word) and goes through thin (CAS) → inflated (OS mutex with queues) states; biased locking was disabled in JDK 15 (JEP 374) and removed later, so there is no longer a "free" lock for single-threaded use.

## The race

Check-then-act on an account:

```mermaid
sequenceDiagram
    participant T1 as T1 (withdraw 80)
    participant S as shared: balance = 100
    participant T2 as T2 (withdraw 80)
    T1->>S: read balance → 100
    T2->>S: read balance → 100
    T1->>S: 100 >= 80, ok
    T2->>S: 100 >= 80, ok
    T1->>S: balance = 20
    T2->>S: balance = 20
    Note over T1,T2: 160 withdrawn from 100 — invariant balance >= 0 broken
```

## Fix it

```java
import java.util.*;

class Account {
    private final String id;
    private long balance;                 // guarded by this

    Account(String id, long opening) { this.id = id; this.balance = opening; }

    synchronized boolean withdraw(long amount) {
        if (amount <= 0) throw new IllegalArgumentException("amount must be positive");
        if (balance < amount) return false;      // check ...
        balance -= amount;                       // ... and act, atomically
        return true;
    }

    synchronized void deposit(long amount) {
        if (amount <= 0) throw new IllegalArgumentException("amount must be positive");
        balance += amount;
    }

    synchronized long balance() { return balance; } // reader needs the lock for the edge

    String id() { return id; }                      // final field: no lock needed
}
```

**Time** O(1) · **Space** O(1). The getter is synchronised too — not for atomicity (a `long` read under a lock is already atomic) but for the happens-before edge; without it a reader may see a stale balance.

## Java example

A private lock object instead of `this`, plus `wait`/`notifyAll` to implement a tiny bounded queue — the pattern [[Blocking Queues & Producer-Consumer]] generalises.

```java
import java.util.*;

class BoundedBuffer<T> {
    private final Object lock = new Object();     // private: callers cannot lock it
    private final Deque<T> items = new ArrayDeque<>();
    private final int capacity;

    BoundedBuffer(int capacity) { this.capacity = capacity; }

    void put(T item) throws InterruptedException {
        synchronized (lock) {
            while (items.size() == capacity) lock.wait();   // while, never if
            items.addLast(item);
            lock.notifyAll();                               // wake consumers
        }
    }

    T take() throws InterruptedException {
        synchronized (lock) {
            while (items.isEmpty()) lock.wait();
            T item = items.pollFirst();
            lock.notifyAll();                               // wake producers
            return item;
        }
    }
}
```

**Time** O(1) · **Space** O(capacity). A private lock means no caller can `synchronized (buffer)` and deadlock you, and the class's locking policy is encapsulated. `while` around `wait` handles spurious wakeups and the case where another thread consumed the slot first.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| One keyword gives atomicity, visibility, reentrancy and exception-safe release | No timeout, no `tryLock`, no interruptible acquisition |
| Cheapest uncontended lock the JVM has | One wait set per monitor: producers and consumers share `notifyAll` |
| Visible in thread dumps (`waiting to lock <0x…>`) | Lock scope is lexical; cannot hand a lock across methods |
| Hard to forget `unlock` | On JDK 21 a virtual thread blocking inside `synchronized` pins its carrier |

## Pitfalls

> [!warning] Common mistakes
> - **Locking on a `String` literal, boxed `Integer`, or `Boolean.TRUE`.** These are interned and shared JVM-wide; unrelated code may lock the same object. Lock on a `private final Object`.
> - **Locking `this` in a public class.** Any caller can take your monitor and starve you. Prefer a private lock unless the class is a `synchronizedList`-style wrapper that documents it.
> - **Synchronising the setter but not the getter.** Visibility needs the edge on both sides.
> - **`if (cond) wait()` instead of `while`.** Spurious wakeups and `notifyAll` racing a second waiter.
> - **Long work under the lock** (I/O, a Redis call, a DB query). Everyone queues behind a network round trip. Copy what you need out, release, then call.
> - **Two different monitors for one invariant.** `synchronized` on `accounts` while another method synchronises on `this` protects nothing.

## How it shows up in Spring Boot services

- Spring singletons are shared by every request thread. A `@Service` with a mutable field needs `synchronized`, an atomic, or — far better — no mutable field at all.
- `@Transactional` on a `synchronized` method does not do what people hope: the proxy opens the transaction *outside* the monitor, so two threads can commit conflicting updates after serialising only the Java code. Use database locking (`SELECT … FOR UPDATE`, `@Version`) for cross-instance invariants; `synchronized` only protects one JVM, and you run several pods.
- Kafka listeners: with `concurrency > 1` each consumer thread handles its own partitions, so per-key state is already single-threaded; shared caches across listeners still need a lock or a `ConcurrentHashMap`.
- `spring.threads.virtual.enabled=true` on JDK 21: a virtual thread that blocks (JDBC call, `wait`) inside `synchronized` pins its carrier thread; with HikariCP calls under a monitor you can exhaust carriers. JDK 24 (JEP 491) removes the pinning; until then prefer `ReentrantLock` around blocking calls ([[Virtual Threads]]).

## Interview script

"Where two operations must be atomic together — the seat availability check and the status change — I will guard them with one lock. For a small critical section I use `synchronized` on a private lock object, which also gives visibility to the next reader. If I need a timeout so a user does not wait forever for a seat, or separate wait queues for producers and consumers, I switch to `ReentrantLock`." The interviewer checks: do you know *what* you are locking (the invariant, not the method), do you keep I/O out of the critical section, and do you know `synchronized` is per-JVM and useless across pods. Follow-ups: "What does the getter need?", "Why a private lock?", "What if the lock is held during a database call?"

## Spot the bug

```java
// snippet
class SeatMap {
    private final Map<String, Boolean> taken = new HashMap<>();
    public synchronized boolean isFree(String seat) { return !taken.getOrDefault(seat, false); }
    public synchronized void book(String seat) { taken.put(seat, true); }
}
// caller:
if (seatMap.isFree("A1")) seatMap.book("A1");   // bug: the compound is not atomic
```

Each method is atomic; the *pair* is not — two users both see `A1` free. Fix: one method `synchronized boolean tryBook(String seat)` that checks and books under the same monitor, or `taken.putIfAbsent(seat, Boolean.TRUE) == null` on a `ConcurrentHashMap` ([[ConcurrentHashMap Internals]]).

## Related

### Prerequisites
- [[Java Memory Model & Happens-Before]] — why the getter needs the lock too

### Builds on this
- [[ReentrantLock & Conditions]] — the same semantics with timeouts and multiple conditions
- [[Atomics & CAS]] — when a single variable does not need a lock
- [[Deadlock, Livelock & Starvation]] — two monitors in opposite order
- [[Thread-Safe Class Design]] — choosing what the lock guards
- [[Double-Checked Locking & Safe Publication]] — `synchronized` lazy init done right

### Problems that use it
- [[Design BookMyShow]]
- [[Design a Vending Machine]]
- [[Design an ATM]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard
- [ ] I can name when NOT to use it
- [ ] I have solved three problems with it without hints
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which `synchronized` blocks in my services make a network or database call while holding the monitor?
- [ ] Where do I rely on `synchronized` for an invariant that actually spans several pods?
