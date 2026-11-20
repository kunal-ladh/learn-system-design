---
title: Concurrency in LLD Interviews
type: concept
category: Concurrency
tags: [concept, concurrency, interview]
aliases: [Talking about concurrency, The three sentences, Concurrency step of the LLD framework]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
related: ["[[Thread-Safe Class Design]]", "[[45-Minute LLD Framework]]", "[[Atomics & CAS]]", "[[ConcurrentHashMap Internals]]", "[[ReentrantLock & Conditions]]", "[[Deadlock, Livelock & Starvation]]", "[[Design BookMyShow]]", "[[Design a Parking Lot]]", "[[Design an LRU Cache]]"]
summary: "The concurrency step of an LLD round is five minutes and three sentences — what is immutable, what is atomic, what is locked (and how small the lock is) — preceded by pointing at the exact method where two threads collide and followed by the alternative you rejected and its cost; this note gives the script, the per-problem-family answers (seat holds, spot allocation, cache reorders, counters, queues), the distributed follow-up (database versions, TTL holds, Redis), and the mistakes that turn an SDE-2 answer into an SDE-1 one."
created: 2026-11-10
updated: 2026-11-10
---

# Concurrency in LLD Interviews

> [!abstract] In one sentence
> Interviewers do not want a lecture on the memory model; they want to hear that you found the race ("two gates read the same free spot in `tryAcquire`"), that you know the three levers (immutable, atomic, locked) and chose the smallest one that keeps the invariant, that you can cost the alternative ("a floor lock serialises every gate"), and that you know what changes when the problem spans pods ("the database row's version or a TTL hold in Redis") — five minutes, three sentences, every problem.

**Map:** [[Concurrency MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Say the three sentences for BookMyShow's seat booking right now, out loud, before reading the family table. Then compare: did you name the method, the TTL, and the alternative?

## Definition

The script, in order:

1. **Point at the race.** One sentence naming the method and the interleaving: "two users call `hold(seat)` after both reading it free."
2. **Immutable** — what never changes after construction and therefore needs no protection: tickets, events, value objects, configuration snapshots.
3. **Atomic** — single-variable or per-key invariants handled without a lock: `AtomicReference.compareAndSet` for "claim this resource", `AtomicLong` counters, `ConcurrentHashMap.compute*` for one-entry-per-key.
4. **Locked** — multi-variable invariants, with the lock's scope and owner named: "one lock per LRU covering get-and-reorder", "the bucket's monitor for refill-and-consume"; and the contention remedy if asked (striping, read/write locks, shorter critical sections).
5. **The rejected alternative and its cost** — "`synchronized park()` on the whole lot also works but serialises every gate", "optimistic CAS retries under contention".
6. **The distributed sentence**, when the resource outlives one process — "across pods this becomes a `version` column with optimistic locking, or a Redis `SET NX PX` hold with a TTL."

Say "single-threaded this works; for concurrent `<X>` we'd use `<Y>`" once; it is the golden phrase from [[Red Flags & Golden Phrases]].

## Problem solved

Most candidates either skip concurrency (SDE-1) or wrap everything in `synchronized` (also SDE-1, with a keyword). The rubric row ([[LLD Interview Rubric]]) rewards naming the race precisely and choosing proportionate protection. Having a script means the five minutes are spent on *this* design's race rather than on remembering vocabulary.

## How it works

```mermaid
flowchart TD
    r["name the race: method + interleaving"] --> im["immutable: values, events, config"]
    im --> at["atomic: CAS for claims,<br/>counters, compute* per key"]
    at --> lk["locked: multi-variable invariants,<br/>scope and owner named"]
    lk --> alt["rejected alternative + cost"]
    alt --> dist{"resource shared across pods?"}
    dist -->|"yes"| db["DB version / SELECT FOR UPDATE /<br/>Redis SET NX PX with TTL"]
    dist -->|"no"| done["done in five minutes"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Concurrency in LLD Interviews — How it works.excalidraw]]
> [[Concurrency in LLD Interviews — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## The race

The one every booking problem contains — two buyers, one seat, check-then-act:

```mermaid
sequenceDiagram
    participant A as User A
    participant S as BookingService
    participant B as User B
    A->>S: isFree(A12)? yes
    B->>S: isFree(A12)? yes
    A->>S: hold(A12)
    B->>S: hold(A12)
    Note over A,B: both holds succeed because "free" was read before either wrote — the fix is to make read-and-claim one atomic step
```

## Fix it

The claim as a single atomic step, the hold with a TTL, and the confirm that only the holder can perform — the shape you reuse for seats, rooms, spots and stock:

```java
import java.time.*;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;

final class Seat {
    record Hold(String userId, Instant expiresAt) {}
    private final String id;
    private final AtomicReference<Hold> hold = new AtomicReference<>();     // null = free
    private volatile boolean booked;
    Seat(String id) { this.id = id; }

    boolean tryHold(String userId, Clock clock, Duration ttl) {               // read-and-claim in one CAS
        Instant now = clock.instant();
        Hold current = hold.get();
        if (booked) return false;
        if (current != null && current.expiresAt().isAfter(now) && !current.userId().equals(userId)) return false;   // held by someone else, unexpired
        Hold mine = new Hold(userId, now.plus(ttl));
        return hold.compareAndSet(current, mine);                             // loses if anyone changed it since we read it: caller retries or reports taken
    }

    boolean confirm(String userId, Clock clock) {                             // only the live holder can confirm
        Hold h = hold.get();
        if (h == null || !h.userId().equals(userId) || !h.expiresAt().isAfter(clock.instant())) return false;
        synchronized (this) {                                                 // booked + hold change together: a tiny lock
            if (booked) return false;
            booked = true; hold.set(null);
            return true;
        }
    }
    boolean booked() { return booked; }
    String id() { return id; }
}

class Demo {
    static void run() throws Exception {
        Seat seat = new Seat("A12");
        Clock clock = Clock.fixed(Instant.EPOCH, ZoneOffset.UTC);
        ExecutorService pool = Executors.newFixedThreadPool(16);
        AtomicInteger wins = new AtomicInteger();
        List<Future<?>> fs = new ArrayList<>();
        for (int i = 0; i < 1000; i++) { String user = "u" + i; fs.add(pool.submit(() -> { if (seat.tryHold(user, clock, Duration.ofMinutes(5))) wins.incrementAndGet(); })); }
        for (Future<?> f : fs) f.get();
        pool.shutdown();
        System.out.println(wins.get());                                       // 1: exactly one holder
    }
}
```

## Java example

The sentences for each problem family, with the mechanism named:

| Family | The race (point at it) | Immutable | Atomic | Locked | Distributed version |
|---|---|---|---|---|---|
| Booking (seat, room, slot) — [[Design BookMyShow]], [[Design a Hotel Booking System]] | two holds after both read free | `SeatId`, `Booking` once confirmed | `AtomicReference` hold with CAS and TTL | confirm: `booked` + `hold` together | `UPDATE seat SET holder=? WHERE holder IS NULL`, or Redis `SET NX PX` |
| Allocation (parking spot, elevator) — [[Design a Parking Lot]], [[Design an Elevator System]] | two gates, one spot | `Vehicle`, `Ticket` | `tryOccupy` CAS per spot; ticket map `remove` | nothing global; per-floor counters as atomics | row per spot with version |
| Cache — [[Design an LRU Cache]] | `get` reorders while `put` evicts | keys, loaded values | — | one lock per cache (reads mutate); stripe if hot | not shared; Redis is the shared cache |
| Counters, limits — [[Design a Rate Limiter]] | refill and consume interleave | config | `AtomicLong` for fixed window; per-key bucket objects | bucket monitor for refill+consume | Redis Lua token bucket |
| Money — [[Design Splitwise]], [[Design an ATM]] | two withdrawals pass the balance check | `Money`, `Expense` | — | account monitor around check-and-debit | `SELECT … FOR UPDATE` or optimistic version |
| Queues, pub-sub, scheduler — [[Design a Pub-Sub System]], [[Design a Job Scheduler]] | two consumers take one job | events, job definitions | `BlockingQueue.poll`, `ConcurrentLinkedQueue` | `Condition` for waiting consumers | visibility timeout (SQS), consumer groups (Kafka) |
| Games — [[Design Chess]], [[Design Tic Tac Toe]] | two moves submitted at once | `Move`, `Board` snapshots | `AtomicReference<GameState>` with CAS per move | — | server-authoritative turn id |

## Trade-offs

| Choice to voice | You gain | You sacrifice |
|---|---|---|
| CAS per resource (optimistic) | no blocking, contention per resource | retries under heavy contention; a loser must re-read |
| One coarse lock (pessimistic) | trivially correct, easy to reason about | serialises everything; the interviewer will ask what it costs |
| Per-key locks / striping | contention only where keys collide | memory per key; lock ordering if two keys are taken together |
| Database-level locking | correct across pods | round trips; `FOR UPDATE` holds connections; deadlocks between rows |
| TTL holds | stale holds expire without a sweeper | clock skew; the TTL is a product decision (5–10 minutes) |

## Pitfalls

> [!warning] What loses the five minutes
> - "I'd make it synchronized" with no method named and no cost stated.
> - "ConcurrentHashMap makes it thread-safe" when the invariant spans a map and a list or two maps.
> - Describing the memory model instead of the race.
> - Locking in the controller or over I/O (the payment call under the seat lock).
> - Forgetting the TTL on holds — the seat is locked forever by a user who closed the tab.
> - Ignoring the distributed follow-up when the problem obviously runs on many pods (bookings, inventory).
> - Nested locks with no order → [[Deadlock, Livelock & Starvation]]; say "I take locks in a fixed order" if you must take two.

## How it shows up in Spring Boot services

Every `@Service` is a singleton shared by all request threads, so the analysis is real: the seat hold above becomes a `@Version` column and `OptimisticLockException` handling, or a Redis `SET key value NX PX 300000` from a `StringRedisTemplate`; the rate limiter becomes Bucket4j with a Redis backend; the queue becomes SQS with a visibility timeout. The in-memory answer is still what the LLD round grades; the distributed sentence shows you know where it goes next.

## Interview script

"The race is in `hold`: two users read the seat free and both write. I make the read-and-claim one CAS on an `AtomicReference<Hold>` with an expiry, so exactly one wins and the loser gets `SeatTaken`. `Seat` and `Booking` are immutable values once confirmed. `confirm` flips `booked` and clears the hold under a tiny lock because they change together. Single-threaded this would be a boolean; across pods it becomes a conditional `UPDATE` on the seat row or a Redis `SET NX PX` with the same TTL. A `synchronized` booking service would also be correct but serialises every screen's sales." Five sentences, under a minute; the rest of the five minutes is answering follow-ups.

## Spot the bug

```java
// snippet — the concurrency step gone wrong in three ways
@Service
class BookingService {
    private final Map<String, String> holds = new HashMap<>();                       // 1: plain HashMap in a singleton bean
    public synchronized boolean book(String seat, String user, PaymentGateway gw) {  // 2: lock held across the payment call
        if (holds.containsKey(seat)) return false;
        holds.put(seat, user);
        return gw.charge(user, seat);                                                // 3: no TTL, no release on payment failure: seat stuck forever
    }
}
```

> [!example]- The fix
> Per-seat `AtomicReference<Hold>` (or `ConcurrentHashMap.putIfAbsent` with an expiry), the payment call outside any lock, release on failure, and a sweeper or lazy expiry for holds.

## Related

### Prerequisites
- [[Thread-Safe Class Design]] — the analysis that produces the three sentences
- [[Atomics & CAS]] — the claim primitive
- [[ConcurrentHashMap Internals]] — per-key atomicity

### Builds on this
- [[45-Minute LLD Framework]] — step 5
- [[Deadlock, Livelock & Starvation]] — when two locks are needed
- [[ReentrantLock & Conditions]] — waiting consumers in queues

### Problems that use it
- [[Design BookMyShow]] · [[Design a Parking Lot]] · [[Design an LRU Cache]] · [[Design a Rate Limiter]] · [[Design a Pub-Sub System]]

## Personal understanding

> [!question] Explain it without the note
> Pick a problem you have not done and say the six-step script for it in under a minute; record it and listen for a named method, a named lock scope and the distributed sentence.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can say the script for five problem families without notes
- [ ] I can name when NOT to lock (immutable, confined, single atomic)
- [ ] I can write the CAS hold with TTL in five minutes
- [ ] I can give the distributed version for bookings, counters and queues

## Open questions
- [ ] When the interviewer asks "what if Redis is down" after the distributed sentence, what is the honest answer for a seat hold?
- [ ] Which of the family rows needs *two* locks at once, and what order rule prevents the deadlock?
