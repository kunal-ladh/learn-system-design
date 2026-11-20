---
title: Clarifying Questions Bank
type: framework
category: Framework
tags: [framework, lld, interview]
aliases: [LLD clarifying questions, Questions to ask in LLD, Requirement questions]
summary: "The questions worth the first four minutes of any LLD round, grouped by problem family — state machines, booking and money, games, caches and data structures, scheduling, marketplaces — each with the answer to assume if the interviewer shrugs and the design decision it unlocks; ask three to five, never ten."
related: ["[[45-Minute LLD Framework]]", "[[Object Modelling from Requirements]]", "[[Red Flags & Golden Phrases]]", "[[LLD Interview Rubric]]", "[[Design a Parking Lot]]", "[[Design BookMyShow]]", "[[Design an LRU Cache]]"]
created: 2026-11-10
updated: 2026-11-10
---

# Clarifying Questions Bank

> [!abstract] In one sentence
> A clarifying question earns its place only if its answer changes a class, a method or a lock — so this bank lists, per problem family, the questions whose answers do exactly that, the default to assume when the interviewer says "you decide", and the design consequence, so you ask three to five sharp ones instead of ten safe ones.

**Map:** [[Framework MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> For "design an elevator system", which single question most changes the design: the number of floors, the number of elevators, or whether requests come from inside the car and from the hallway? Decide, then check the Scheduling table.

## The three that always apply

| Ask | Default to assume | Why it matters |
|---|---|---|
| "Who are the actors and what are the three main flows?" | the interviewer's first sentence, restated as verbs | fixes the API surface and the sequence diagrams |
| "Single process and in-memory, or persisted and distributed?" | single process, in-memory, but say how persistence would attach | decides whether concurrency is JVM locks or database rows/versions |
| "How many concurrent users, and where do they contend?" | "many", contention on the obvious shared resource | the concurrency step writes itself |

Then one scope sentence of your own: "I will leave payments, authentication and the UI out and flag where they plug in."

## State machines (vending machine, ATM, order lifecycle, traffic light)

| Ask | Default | Design consequence |
|---|---|---|
| What are the states and which transitions are legal? | 4–6 states, a few illegal transitions (cannot dispense while idle) | [[State]] when transitions carry behaviour; an enum with a transition table when they do not |
| What happens on an invalid action in a state? | reject with a clear error, no state change | each state object implements every action, most as "not allowed" |
| Is there money involved, and is it refundable? | yes, exact change or refund on cancel | a `Money` value object and a refund path per state |
| Can the machine be refilled/serviced while in use? | no; maintenance is a separate state | one more state, not a flag |
| Do we persist state across restarts? | no | if yes: state stored as an enum column, transitions as events |

## Booking and money (BookMyShow, hotel, cab, food ordering, Splitwise)

| Ask | Default | Design consequence |
|---|---|---|
| Can two users try to book the same seat/room/slot at once? | yes — this is the question | hold with TTL, then confirm: CAS/lock per resource, or optimistic version in the database |
| How long is a seat held before payment? | 5–10 minutes | expiring holds need a sweeper or lazy expiry on read |
| Is pricing dynamic (time, demand, tier)? | yes, and it changes often | pricing is a [[Strategy]], never inside the booking |
| Partial failures: payment fails after the hold? | release the hold, keep the booking in `PAYMENT_FAILED` | explicit state and a compensation path |
| Cancellations and refunds? | allowed with a policy | policy = another strategy; the booking state machine gains `CANCELLED` |
| Currency and rounding? | one currency, minor units | `long` paise or scaled `BigDecimal`, never `double` |
| Who settles whom (Splitwise)? | minimise the number of transactions | balances graph; settlement is an algorithm behind an interface |

## Games (tic-tac-toe, chess, snake and ladder)

| Ask | Default | Design consequence |
|---|---|---|
| Board size fixed or variable? | variable N (tic-tac-toe), fixed 8×8 (chess) | win-check as a [[Strategy]]; board as a value, not a global |
| Two human players, or human vs computer? | two humans; AI later | a `Player` interface with `nextMove`; AI is a new implementation |
| Validate moves or trust input? | validate | `Move` value object + `isValid(board)` per piece/rule |
| Undo, replay, save? | not now, but likely | moves as [[Command]] objects in a history list |
| Draw/stalemate rules? | board full / no legal moves | the game-state check is a strategy too |

## Caches and data structures (LRU, key-value store, concurrent map, file system)

| Ask | Default | Design consequence |
|---|---|---|
| Capacity by count or by bytes? | count | by bytes needs a weigher and partial eviction |
| Eviction policy fixed? | LRU now, LFU/TTL later | [[Strategy]] for eviction; the data structure changes with it, so the interface is `onAccess/onInsert/evict` |
| Thread-safe, and what is the read/write ratio? | yes; reads dominate | a lock per cache is fine at first; discuss striping or `ConcurrentHashMap` + per-key futures |
| Get on a miss: return null, `Optional`, or load? | `Optional`; loading cache as an extension | `computeIfAbsent` semantics and the "one loader per key" guarantee |
| Persistence or in-memory only? | in-memory | a store interface so a disk-backed implementation is additive |
| Keys and values immutable? | assume yes; say why it matters | a mutable key breaks hashing |

## Scheduling and concurrency (elevator, job scheduler, pub-sub, rate limiter)

| Ask | Default | Design consequence |
|---|---|---|
| Requests from inside the car and from hallways? | both | two request types, one scheduling strategy consuming both |
| One elevator or many; how are requests assigned? | many; nearest idle, then direction-aware | assignment [[Strategy]] (SCAN/LOOK); elevator [[State]] |
| Jobs one-shot or recurring; retries? | both; retries with backoff | a `Schedule` abstraction and a retry policy |
| At-least-once or at-most-once delivery (pub-sub)? | at-least-once | ack and redelivery; idempotent consumers |
| Ordering guarantees? | per topic/partition, not global | one queue per topic; a consumer thread per partition |
| Rate limit per user, per API, global? | per key with a default | limiter keyed by a `String`, strategy per algorithm |
| Clock: wall-clock or injected? | injected (`Clock`) | testable time; the interviewer notices |

## Marketplaces and content (Stack Overflow, library, food ordering)

| Ask | Default | Design consequence |
|---|---|---|
| Which actions are allowed per role? | user, moderator, admin | a `Role` enum and a permission check in the service, not scattered `if`s |
| Nested comments or flat? | nested | [[Composite]] for the tree |
| Who is notified of what? | answer owners on new answers/comments | [[Observer]] with typed events |
| Search and ranking required? | simple filtering now; ranking strategy later | ranking as a [[Strategy]] |
| Inventory: can stock go negative? | never | decrement is atomic; reservation then confirmation |

## How to pick three

Choose one question from "the three that always apply", one that exposes the concurrency hotspot of the family, and one that decides the biggest seam (pricing, eviction, scheduling). Ask them, restate the answers as the requirement bullets, and move on. If the interviewer answers "you decide", take the default in the table and say it as a decision, not a question.

## Related
- [[45-Minute LLD Framework]] — step 1 is where these are spent
- [[Object Modelling from Requirements]] — turning the answers into entities
- [[Red Flags & Golden Phrases]] — "jumping in without clarifying" is the first red flag
- [[LLD Interview Rubric]] — requirements gathering is a graded dimension
- Problems that illustrate the families: [[Design a Vending Machine]], [[Design BookMyShow]], [[Design Chess]], [[Design an LRU Cache]], [[Design an Elevator System]], [[Design Stack Overflow]]
