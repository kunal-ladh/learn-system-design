---
title: Concurrency MOC
aliases: [Concurrency, Java concurrency, Thread safety]
type: moc
tags: [moc]
cssclasses: [wide]
summary: "The sixteen concurrency notes in reading order — memory model and locks first, then atomics and concurrent collections, then coordination and async — each with the race drawn as a sequence diagram, the fix in compiling Java, and the problems where it appears."
created: 2026-11-19
updated: 2026-11-19
---

# Concurrency MOC

**Map:** [[LLD Dashboard]] · [[Foundations MOC]] · [[LLD Problems MOC]]


> [!abstract] Three sentences win the concurrency step
> What is immutable, what is atomic, what is locked — and how small the lock is. [[Concurrency in LLD Interviews]] is the note that teaches the talk; [[Thread-Safe Class Design]] is the note that teaches the code; the rest are the mechanisms those two draw on. Every note has a `## The race` diagram: read it first, predict the fix, then read on.

| Week | Note | Appears in | In one line |
|---|---|---|---|
| 1 | [[Atomics & CAS]] | [[Design a Rate Limiter]] · [[Design a Parking Lot]] · [[Design BookMyShow]] · [[Design a Cab Booking System]] · [[Design a Food Ordering System]] · [[Design Stack Overflow]] | Compare-and-swap is one hardware instruction that writes a new value only if the current value is what you expected, which lets a thread retry instead of wait; the jav… |
| 2 | [[ConcurrentHashMap Internals]] | [[Design a Rate Limiter]] · [[Design a Notification System]] · [[Design a Parking Lot]] · [[Design an LRU Cache]] · [[Design Stack Overflow]] · [[Design a Concurrent HashMap]] | ConcurrentHashMap (Java 8+) is a hash table whose reads are lock-free volatile loads and whose writes lock only the head of one bin |
| 3 | [[Java Memory Model & Happens-Before]] | [[Design a Logging Framework]] · [[Design a Concurrent HashMap]] | The Java Memory Model is the contract that says when a write by one thread is guaranteed visible to another: only along a happens-before chain (lock release to acquire… |
| 3 | [[Threads & Executors]] | [[Design a Logging Framework]] · [[Design a Notification System]] · [[Design a Job Scheduler]] | A thread is an OS-scheduled unit of execution costing about a megabyte of stack and a slow start; an executor decouples submitting work from the threads that run it, a… |
| 3 | [[synchronized & Intrinsic Locks]] | [[Design a Vending Machine]] | Every Java object carries a monitor; synchronized acquires it for a block or method, giving mutual exclusion, reentrancy and a happens-before edge from unlock to lock,… |
| 4 | [[ReentrantLock & Conditions]] | [[Design a Vending Machine]] · [[Design an LRU Cache]] · [[Design a Pub-Sub System]] · [[Design a Concurrent HashMap]] · [[Design a Job Scheduler]] | ReentrantLock is synchronized as an object: the same mutual exclusion and memory edge, plus tryLock with a timeout, interruptible acquisition, optional fairness and an… |
| 4 | [[ReadWriteLock & StampedLock]] | [[Design an In-Memory File System]] | A reader-writer lock lets any number of readers share the lock while a writer takes it exclusively, which pays off only when reads dominate and are long enough to amor… |
| 4 | [[Deadlock, Livelock & Starvation]] | [[Design Splitwise]] · [[Design an Elevator System]] · [[Design a Library Management System]] · [[Design an In-Memory File System]] | Deadlock is two threads each holding a lock the other needs (transfer A→B meets transfer B→A), livelock is two threads endlessly yielding to each other without progres… |
| 4 | [[Double-Checked Locking & Safe Publication]] | [[Design a Concurrent HashMap]] | An object is safely published when the thread that reads the reference is guaranteed to see the object fully constructed |
| 4 | [[Thread-Safe Class Design]] | [[Design a Rate Limiter]] · [[Design a Notification System]] · [[Design a Parking Lot]] · [[Design an LRU Cache]] · [[Design BookMyShow]] · [[Design a Cab Booking System]] | A class is thread-safe when its invariants hold under any interleaving of calls, and the design method is to list the invariants, find every compound action that could… |
| 4 | [[Concurrency in LLD Interviews]] | [[Design a Rate Limiter]] · [[Design a Vending Machine]] · [[Design a Parking Lot]] · [[Design Tic Tac Toe]] · [[Design Snake and Ladder]] · [[Design an ATM]] | The concurrency step of an LLD round is five minutes and three sentences |
| 5 | [[Blocking Queues & Producer-Consumer]] | [[Design a Logging Framework]] · [[Design a Notification System]] · [[Design a Pub-Sub System]] · [[Design a Stock Exchange]] · [[Design a Job Scheduler]] | A blocking queue is the hand-off point between threads that produce and threads that consume: put blocks when full, take blocks when empty, and the bound is the backpr… |
| 5 | [[Synchronizers — Latch, Barrier, Semaphore, Phaser]] | [[Design an Elevator System]] | The four coordination tools you reach for before writing wait/notify by hand |
| 7 | [[CompletableFuture]] | — | CompletableFuture is a Future you can complete by hand and chain with callbacks |
| 7 | [[ThreadLocal & Context Propagation]] | [[Design a Logging Framework]] | A ThreadLocal gives each thread its own copy of a variable, which is how request id, tenant, locale and security principal travel through a call stack without being pa… |
| 7 | [[Virtual Threads]] | [[Design a Pub-Sub System]] | Virtual threads (final in Java 21) are cheap JVM-scheduled threads that park instead of blocking a carrier, so 'one thread per task' becomes the right design for I/O-b… |

## Live status

![[Concepts.base#Concurrency]]

## Related
- [[Design a Concurrent HashMap]] · [[Design a Pub-Sub System]] · [[Design a Job Scheduler]] — the concurrency-first problems
- [[LLD Interview Rubric]] — dimension 6 · [[LLD Dashboard]]
