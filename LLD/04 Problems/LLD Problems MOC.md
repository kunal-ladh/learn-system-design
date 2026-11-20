---
title: LLD Problems MOC
aliases: [LLD Problems, Machine coding problems, Design problems]
type: moc
tags: [moc]
cssclasses: [wide]
summary: "All twenty-five design problems in plan order — twenty core and five stretch — with category, week, the patterns each one uses and a one-line statement of what it teaches; every note follows the same anatomy from requirements to a compiling Java core."
created: 2026-11-19
updated: 2026-11-19
---

# LLD Problems MOC

**Map:** [[LLD Dashboard]] · [[Design Patterns MOC]] · [[Concurrency MOC]] · Canvas: [[LLD Map.excalidraw|Vault map]]


> [!abstract] One problem every two days, the same seven steps each time
> Design day: clarify, entities, class diagram, patterns, API, concurrency, code the heart — on paper, timed, *before* opening the note. Code day: implement in the IDE, then compare with the note and fill its *Design log*. Set `status` as you go (`exploring → designing → implementing → reviewed`) and `last_worked` to the date; the dashboard follows. The order below is the [[8-Week LLD Plan]].

| Week | Problem | Family | Tier | Patterns | The design in one line |
|---|---|---|---|---|---|
| 1 | [[Design a Logging Framework]] | Warm-up | core | [[Chain of Responsibility]], [[Singleton]], [[Strategy]] | A tiny domain that teaches three patterns cleanly: levels as an ordered enum, a Chain of Responsibility of handlers each with its own threshold and appender, Formatter and Appender as Strategies, … |
| 1 | [[Design a Rate Limiter]] | Warm-up | core | [[Strategy]], [[Factory Method]] | An in-process limiter where the algorithm (token bucket, sliding window) is a Strategy behind one `allow(key)` call, a registry creates one limiter per key through a factory, and every per-key … |
| 1 | [[Design a Notification System]] | Warm-up | core | [[Observer]], [[Strategy]], [[Decorator]], [[Factory Method]] | Domain events fan out through an Observer bus to a notification service that renders a template, picks a channel sender (Strategy via Factory Method), wraps it in retry and logging Decorators, and … |
| 2 | [[Design a Vending Machine]] | State Machines | core | [[State]] | The canonical State-pattern problem: Idle → HasMoney → Dispensing as explicit state classes that own the legal transitions, with coin and product inventories kept out of the states and inside the … |
| 2 | [[Design a Parking Lot]] | State Machines | core | [[Strategy]], [[Factory Method]], [[Singleton]] | The most-asked LLD problem in India: multi-floor lot, vehicle-to-spot sizing as a Strategy, ticket and fee as value objects, and a spot-allocation path that must not hand the same spot to two cars. |
| 2 | [[Design Tic Tac Toe]] | Games | core | [[Strategy]], [[State]] | The warm-up game problem: an N×N board as a value, players with symbols, a Move value validated by the board, a win-check Strategy that runs in O(N) per move using row/column/diagonal counters … |
| 3 | [[Design Snake and Ladder]] | Games | core | [[Factory Method]], [[Command]], [[Observer]], [[Strategy]] | A board of numbered cells with jumps (snakes down, ladders up) stored as a map from cell to cell, players taking turns rolling an injected dice, a Turn as a Command recorded in history, a … |
| 3 | [[Design an ATM]] | State Machines | core | [[State]], [[Chain of Responsibility]] | An ATM is a State machine (idle → card inserted → authenticated → transaction → dispensing → eject) whose actions are legal only in some states, a CashDispenser that resolves a withdrawal into … |
| 4 | [[Design an LRU Cache]] | Data Structures & Caches | core | [[Strategy]], [[Decorator]], [[Proxy]] | The cache everyone asks for: a hash map for O(1) lookup plus a doubly linked list for O(1) recency updates, capacity enforced on insert, then the production questions — thread safety (one lock, … |
| 4 | [[Design Splitwise]] | Booking & Money | core | [[Strategy]], [[Observer]] | Lead with the data model — users, groups, an immutable Expense with a payer and a split, and a balance ledger keyed by (debtor, creditor) in paise — then a SplitStrategy (equal, exact, percentage, … |
| 4 | [[Design BookMyShow]] | Booking & Money | core | [[Strategy]], [[Observer]], [[State]] | The big booking problem: cinemas, screens, shows and a seat layout; a Booking lifecycle (held → confirmed | expired | cancelled) as State; seat holds as atomic per-seat claims with a TTL so two … |
| 5 | [[Design an Elevator System]] | Scheduling & Concurrency | core | [[Strategy]], [[State]], [[Observer]] | Multiple elevators serving hall calls (floor + direction) and car calls (destination buttons): each Elevator is a State machine (idle, moving up, moving down, doors open) that keeps its stops in … |
| 5 | [[Design a Cab Booking System]] | Booking & Money | core | [[Strategy]], [[State]], [[Observer]] | Riders request trips, the service matches a driver through a pluggable MatchingStrategy (nearest available within a radius), the driver is reserved with one compareAndSet from AVAILABLE to ON_TRIP … |
| 5 | [[Design a Food Ordering System]] | Booking & Money | core | [[State]], [[Strategy]], [[Observer]] | Customers build a cart from a restaurant's menu, place an Order that walks a guarded state machine (placed, accepted, preparing, ready, picked up, delivered — or cancelled/rejected early), a … |
| 6 | [[Design a Text Editor with Undo Redo]] | Data Structures & Caches | core | [[Command]], [[Memento]], [[Composite]] | An Editor holds a TextBuffer and a cursor; every edit is an EditCommand (Insert, Delete, Macro) with execute and undo, pushed on an undo stack and moved to a redo stack when undone, with the redo … |
| 6 | [[Design a Library Management System]] | Booking & Money | core | [[State]], [[Observer]], [[Strategy]] | Separate the Book (catalog entry: ISBN, title, author) from the BookCopy (physical item with a barcode and a status), let Members check copies out into Loans with due dates, queue holds per ISBN … |
| 6 | [[Design a Hotel Booking System]] | Booking & Money | core | [[Strategy]], [[State]], [[Observer]] | Rooms belong to a RoomType, a Reservation holds a guest, a room and a half-open DateRange, availability is 'no active reservation on this room overlaps the range' checked and inserted atomically … |
| 6 | [[Design Stack Overflow]] | Warm-up | core | [[Observer]], [[Strategy]], [[Template Method]] | Question and Answer extend an abstract Post that owns comments, a per-voter vote map and an atomic score; Post.vote uses ConcurrentHashMap.compute so new, switched and retracted votes are one … |
| 7 | [[Design Chess]] | Games | core | [[Strategy]], [[Factory Method]], [[Command]] | A Board of Piece objects where each subclass (King, Queen, Rook, Bishop, Knight, Pawn) answers canMove(board, from, to) for its own geometry and path, a PieceFactory that builds the initial … |
| 7 | [[Design a Pub-Sub System]] | Scheduling & Concurrency | core | [[Observer]], [[Strategy]] | An in-memory broker where each Topic is an append-only log guarded by a ReentrantLock and a Condition, publishers append and signal, and every Subscription is a pull consumer with its own offset … |
| 8 | [[Design a Stock Exchange]] | Stretch | stretch | [[Strategy]], [[Observer]] | A per-symbol OrderBook keeps bids in a TreeMap descending by price and asks ascending, each price level a FIFO deque (price-time priority); submit matches an incoming order against the best … |
| 8 | [[Design a Concurrent HashMap]] | Stretch | stretch | Lock striping, Safe publication | Split the table into independently locked segments chosen by the high bits of the hash so writers to different segments never contend, make reads lock-free by publishing fully built nodes through … |
| 8 | [[Design an In-Memory File System]] | Stretch | stretch | [[Composite]], [[Iterator]] | A tree of Nodes where File holds content and Directory holds a sorted map of children (Composite), so size() and path() work uniformly on either; FileSystem resolves slash-separated paths … |
| 8 | [[Design a Key-Value Store]] | Stretch | stretch | [[Strategy]] | An in-memory store over a ConcurrentHashMap of immutable Stored(value, version, expiresAt) records: put and delete go through compute so each key changes atomically and the write-ahead log record … |
| 8 | [[Design a Job Scheduler]] | Stretch | stretch | [[Command]], [[Strategy]], [[Observer]] | Jobs are Commands registered with a Trigger strategy (once at a time, every period, cron) and a RetryPolicy strategy (exponential backoff with a cap); the Scheduler keeps a min-heap of runs … |

## By family

- **Warm-up** — [[Design a Logging Framework]] · [[Design a Rate Limiter]] · [[Design a Notification System]] · [[Design Stack Overflow]]
- **State Machines** — [[Design a Vending Machine]] · [[Design a Parking Lot]] · [[Design an ATM]]
- **Games** — [[Design Tic Tac Toe]] · [[Design Snake and Ladder]] · [[Design Chess]]
- **Data Structures & Caches** — [[Design an LRU Cache]] · [[Design a Text Editor with Undo Redo]]
- **Booking & Money** — [[Design Splitwise]] · [[Design BookMyShow]] · [[Design a Cab Booking System]] · [[Design a Food Ordering System]] · [[Design a Library Management System]] · [[Design a Hotel Booking System]]
- **Scheduling & Concurrency** — [[Design an Elevator System]] · [[Design a Pub-Sub System]]
- **Stretch** — [[Design a Stock Exchange]] · [[Design a Concurrent HashMap]] · [[Design an In-Memory File System]] · [[Design a Key-Value Store]] · [[Design a Job Scheduler]]

## Live status

![[Problems.base#All]]

## Related
- [[45-Minute LLD Framework]] — the seven steps · [[Clarifying Questions Bank]] — what to ask per family
- [[LLD Interview Rubric]] — how to score a mock · [[LLD Dashboard]]
