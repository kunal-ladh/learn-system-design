---
title: Design a Library Management System
type: problem
category: Booking & Money
tier: core
week: 6
patterns: [State, Observer, Strategy]
tags: [problem, lld, booking-money]
aliases: [Library LLD, Book lending system, Library management design]
summary: "Separate the Book (catalog entry: ISBN, title, author) from the BookCopy (physical item with a barcode and a status), let Members check copies out into Loans with due dates, queue holds per ISBN so a returned copy goes ON_HOLD for the next member instead of back on the shelf, compute fines at return through a FinePolicy with an injected clock, and publish LibraryEvents for hold-ready and overdue notices — the Book/Copy split and the hold queue are what separate a thoughtful design from a CRUD sketch."
related: ["[[State]]", "[[Observer]]", "[[Strategy]]", "[[Object Modelling from Requirements]]", "[[Thread-Safe Class Design]]", "[[Design BookMyShow]]", "[[Design a Hotel Booking System]]", "[[Design a Parking Lot]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design a Library Management System

> [!abstract] In one sentence
> `Library.checkout(member, isbn)` checks the member's limit and fines, finds a `BookCopy` that is `AVAILABLE` or `ON_HOLD` for that member, flips it to `CHECKED_OUT` under the copy's monitor and records a `Loan` with a due date from the injected clock; `returnCopy` computes the fine through a `FinePolicy`, polls the ISBN's hold queue and either shelves the copy or parks it `ON_HOLD` for the next member and publishes a hold-ready event — a small state machine per copy, a FIFO per title, and money that is never a `double`.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Why must "Clean Code" and "the third copy of Clean Code, barcode 00042" be two different classes? List two bugs that appear if they are one.

## Requirements

**Functional**

1. Catalog of books (ISBN, title, author) with one or more physical copies each; search by title or author.
2. Members check out copies for a loan period, renew once if nobody is waiting, and return them.
3. A member may hold at most N loans and cannot borrow with fines above a threshold.
4. Holds: when no copy is available, a member joins a FIFO queue for the ISBN; a returned copy is reserved for the first in line and they are notified.
5. Overdue returns incur a fine (per day, capped); lost copies are charged and removed from circulation.
6. Librarians add/remove copies and members.
7. Multiple branches, inter-branch transfers, e-books: extensions.

**Non-functional**: no copy ever checked out twice; a hold is never skipped; fines reproducible (clock injected); the core testable without a database; search over tens of thousands of titles in memory.

**Out of scope, say it out loud**: payments for fines (an interface), barcode hardware, authentication, recommendation.

## Clarifying questions

| Ask | Assume |
|---|---|
| One library or many branches? | One; branch is a field on `BookCopy` later. |
| Loan period and renewals? | 14 days, one renewal, only if no holds on that ISBN. |
| How long is a held copy kept? | 3 days, then it goes to the next in queue (a scheduled job; model the state). |
| Fine policy? | Per day with a cap, behind a strategy. |
| Can a member hold a title they already have on loan? | No. |
| Search needs? | Exact ISBN plus substring on title/author over an in-memory index. |

## Entities & relationships

Nouns: *book, copy, barcode, member, loan, due date, hold, queue, fine, librarian, branch, catalog*. Verbs: *search, check out, return, renew, hold, notify, fine, mark lost*.

`Book` is a value (the catalog entry). `BookCopy` is an entity with `CopyStatus` and, when on hold, the member it is held for. `Member` has a loan limit and a fine balance. `Loan` is a value (copy, member, due). Holds are a `Deque<String>` of member ids per ISBN. `Library` orchestrates and publishes `LibraryEvent`s; `FinePolicy` is a strategy.

## Class diagram

```mermaid
classDiagram
    class Library {
        -catalog: Map~String, Book~
        -copies: Map~String, BookCopy~
        -members: Map~String, Member~
        -loans: Map~String, Loan~
        -holds: Map~String, Deque~
        -fines: FinePolicy
        +checkout(memberId, isbn) Optional~Loan~
        +returnCopy(barcode) long
        +placeHold(memberId, isbn) boolean
        +renew(barcode) boolean
        +search(predicate) List~Book~
    }
    class Book {
        <<record>>
        +isbn: String
        +title: String
        +author: String
    }
    class BookCopy {
        -barcode: String
        -book: Book
        -status: CopyStatus
        -holdFor: String
        +tryCheckout(memberId) boolean
        +returned(nextHolder)
    }
    class CopyStatus {
        <<enumeration>>
        AVAILABLE
        ON_HOLD
        CHECKED_OUT
        LOST
    }
    class Member {
        -id: String
        -maxLoans: int
        -loans: Set~String~
        -finesMinor: long
        +canBorrow() boolean
    }
    class Loan {
        <<record>>
        +barcode: String
        +memberId: String
        +due: LocalDate
    }
    class FinePolicy {
        <<interface>>
        +fineMinor(daysLate) long
    }
    class PerDayFine
    FinePolicy <|.. PerDayFine
    Library "1" o-- "*" BookCopy
    Library "1" o-- "*" Member
    Library "1" o-- "*" Loan
    Library ..> FinePolicy
    BookCopy --> Book
    BookCopy --> CopyStatus
    Loan ..> BookCopy
    Loan ..> Member
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Library Management System — Class diagram.excalidraw]]
> [[Design a Library Management System — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).




## Patterns used and why

- [[State]] — `CopyStatus` with guarded transitions on the copy (`tryCheckout`, `returned`, `lost`); the smell is `if (copy.isAvailable() && !copy.isLost() && copy.getHoldFor() == null …)` repeated in three services.
- [[Observer]] — hold-ready, overdue and lost events go to a notifier the library never imports.
- [[Strategy]] — `FinePolicy` (per day, capped, grace period, by member tier); loan period could be one too.
- Not used: Factory (copies are constructed by librarians), Singleton (inject the library), Command (no undo — returns are events, not reversals).

## Key flows

```mermaid
stateDiagram-v2
    [*] --> AVAILABLE : copy added
    AVAILABLE --> CHECKED_OUT : checkout
    CHECKED_OUT --> AVAILABLE : return, no holds
    CHECKED_OUT --> ON_HOLD : return, hold queue non-empty
    ON_HOLD --> CHECKED_OUT : held member checks out
    ON_HOLD --> AVAILABLE : hold expires, queue empty
    CHECKED_OUT --> LOST : reported lost
    LOST --> [*]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Design a Library Management System — Key flows.excalidraw]]
> [[Design a Library Management System — Key flows.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).




```mermaid
sequenceDiagram
    participant A as Member A
    participant B as Member B
    participant L as Library
    participant C as Copy 00042
    participant N as Notifier
    A->>L: checkout(A, isbn)
    L->>C: tryCheckout(A)
    C-->>L: true, CHECKED_OUT
    B->>L: checkout(B, isbn)
    L-->>B: empty (no copy)
    B->>L: placeHold(B, isbn)
    A->>L: returnCopy(00042) 5 days late
    L->>L: fine = policy(5)
    L->>C: returned(nextHolder = B)
    C-->>L: ON_HOLD for B
    L->>N: hold-ready(B, isbn)
    B->>L: checkout(B, isbn)
    L->>C: tryCheckout(B)
    C-->>L: true (held for B)
```

## API

```java
// snippet
interface LibraryApi {
    Optional<Loan> checkout(String memberId, String isbn);   // empty when no copy is available to this member or they can't borrow
    long returnCopy(String barcode);                          // returns the fine charged, in minor units
    boolean renew(String barcode);                            // false if someone is waiting or already renewed
    boolean placeHold(String memberId, String isbn);          // false if a copy is available right now (just check it out)
    void markLost(String barcode);
    List<Book> search(Predicate<Book> query);
    void subscribe(Consumer<LibraryEvent> listener);
}
```

## Concurrency

Two members at two counters try to check out the last copy: `BookCopy.tryCheckout` is `synchronized` on the copy and is the only place a copy becomes `CHECKED_OUT`, so one wins and the other gets `false` and is offered a hold. The **hold queue** per ISBN is mutated under the library's monitor for that ISBN (a `computeIfAbsent` on a `ConcurrentHashMap` plus a synchronized block on the deque) so "return polls the queue" and "member places a hold" cannot interleave into a skipped member. **Member** counters (`loans`, `finesMinor`) are guarded by the member's monitor. Lock order is always *copy, then member* — never both at once in the other direction ([[Deadlock, Livelock & Starvation]]). Fines use an injected `Supplier<LocalDate>` so tests pin the date. Say: immutable (`Book`, `Loan`, events), locked (copy status, hold deque, member counters), confined (search index rebuilt on write under a lock, read freely).

## Java implementation

```java
import java.time.*;
import java.time.temporal.ChronoUnit;
import java.util.*;
import java.util.concurrent.*;
import java.util.function.*;

enum CopyStatus { AVAILABLE, ON_HOLD, CHECKED_OUT, LOST }
record Book(String isbn, String title, String author) {}
record Loan(String barcode, String memberId, LocalDate due, boolean renewed) {}
record LibraryEvent(String kind, String memberId, String isbn) {}

final class BookCopy {
    final String barcode; final Book book;
    private CopyStatus status = CopyStatus.AVAILABLE; private String holdFor;
    BookCopy(String barcode, Book book) { this.barcode = barcode; this.book = book; }
    synchronized boolean tryCheckout(String memberId) {                        // the only transition to CHECKED_OUT
        boolean ok = status == CopyStatus.AVAILABLE || (status == CopyStatus.ON_HOLD && memberId.equals(holdFor));
        if (ok) { status = CopyStatus.CHECKED_OUT; holdFor = null; }
        return ok;
    }
    synchronized void returned(String nextHolder) { status = nextHolder == null ? CopyStatus.AVAILABLE : CopyStatus.ON_HOLD; holdFor = nextHolder; }
    synchronized void lost() { status = CopyStatus.LOST; holdFor = null; }
    synchronized CopyStatus status() { return status; }
}

final class Member {
    final String id; final int maxLoans; private final Set<String> loans = new HashSet<>(); private long finesMinor;
    Member(String id, int maxLoans) { this.id = id; this.maxLoans = maxLoans; }
    synchronized boolean canBorrow(long fineLimitMinor) { return loans.size() < maxLoans && finesMinor <= fineLimitMinor; }
    synchronized void lend(String barcode) { loans.add(barcode); }
    synchronized void giveBack(String barcode, long fine) { loans.remove(barcode); finesMinor += fine; }
    synchronized long finesMinor() { return finesMinor; }
}

interface FinePolicy { long fineMinor(long daysLate); }
final class PerDayFine implements FinePolicy {
    private final long perDayMinor, capMinor;
    PerDayFine(long perDayMinor, long capMinor) { this.perDayMinor = perDayMinor; this.capMinor = capMinor; }
    @Override public long fineMinor(long daysLate) { return Math.min(capMinor, Math.max(0, daysLate) * perDayMinor); }
}

final class Library {
    private final Map<String, Book> catalog = new ConcurrentHashMap<>();
    private final Map<String, List<BookCopy>> copiesByIsbn = new ConcurrentHashMap<>();
    private final Map<String, BookCopy> copies = new ConcurrentHashMap<>();
    private final Map<String, Member> members = new ConcurrentHashMap<>();
    private final Map<String, Loan> loans = new ConcurrentHashMap<>();
    private final Map<String, Deque<String>> holds = new ConcurrentHashMap<>();
    private final List<Consumer<LibraryEvent>> listeners = new CopyOnWriteArrayList<>();
    private final Supplier<LocalDate> today; private final FinePolicy fines; private final int loanDays; private final long fineLimitMinor;
    Library(Supplier<LocalDate> today, FinePolicy fines, int loanDays, long fineLimitMinor) { this.today = today; this.fines = fines; this.loanDays = loanDays; this.fineLimitMinor = fineLimitMinor; }

    void addCopy(Book book, String barcode) { catalog.put(book.isbn(), book); BookCopy c = new BookCopy(barcode, book); copies.put(barcode, c); copiesByIsbn.computeIfAbsent(book.isbn(), k -> new CopyOnWriteArrayList<>()).add(c); }
    void addMember(Member m) { members.put(m.id, m); }
    void subscribe(Consumer<LibraryEvent> l) { listeners.add(l); }

    Optional<Loan> checkout(String memberId, String isbn) {
        Member m = members.get(memberId);
        if (m == null || !m.canBorrow(fineLimitMinor)) return Optional.empty();
        for (BookCopy c : copiesByIsbn.getOrDefault(isbn, List.of())) {
            if (!c.tryCheckout(memberId)) continue;                              // AVAILABLE, or ON_HOLD for this member
            Loan loan = new Loan(c.barcode, memberId, today.get().plusDays(loanDays), false);
            loans.put(c.barcode, loan); m.lend(c.barcode);
            return Optional.of(loan);
        }
        return Optional.empty();
    }

    long returnCopy(String barcode) {
        Loan loan = loans.remove(barcode);
        if (loan == null) throw new IllegalArgumentException("not on loan: " + barcode);
        long fine = fines.fineMinor(ChronoUnit.DAYS.between(loan.due(), today.get()));
        members.get(loan.memberId()).giveBack(barcode, fine);
        BookCopy c = copies.get(barcode);
        String next = pollHold(c.book.isbn());                                   // first in line gets the copy before it touches the shelf
        c.returned(next);
        if (next != null) publish(new LibraryEvent("hold-ready", next, c.book.isbn()));
        if (fine > 0) publish(new LibraryEvent("fine", loan.memberId(), c.book.isbn()));
        return fine;
    }

    boolean placeHold(String memberId, String isbn) {
        if (copiesByIsbn.getOrDefault(isbn, List.of()).stream().anyMatch(c -> c.status() == CopyStatus.AVAILABLE)) return false;   // just check it out
        Deque<String> q = holds.computeIfAbsent(isbn, k -> new ArrayDeque<>());
        synchronized (q) { if (q.contains(memberId)) return false; q.addLast(memberId); return true; }
    }
    private String pollHold(String isbn) { Deque<String> q = holds.get(isbn); if (q == null) return null; synchronized (q) { return q.pollFirst(); } }

    boolean renew(String barcode) {
        Loan loan = loans.get(barcode);
        Deque<String> q = holds.get(copies.get(barcode).book.isbn());
        if (loan == null || loan.renewed() || (q != null && !q.isEmpty())) return false;   // someone is waiting: no renewal
        loans.put(barcode, new Loan(barcode, loan.memberId(), loan.due().plusDays(loanDays), true));
        return true;
    }
    List<Book> search(Predicate<Book> query) { return catalog.values().stream().filter(query).toList(); }
    private void publish(LibraryEvent e) { for (Consumer<LibraryEvent> l : listeners) l.accept(e); }
}

class Demo {
    static void run() {
        LocalDate[] clock = { LocalDate.of(2026, 1, 1) };
        Library lib = new Library(() -> clock[0], new PerDayFine(1_000, 10_000), 14, 5_000);   // ₹10/day capped at ₹100; can't borrow above ₹50 owed
        lib.subscribe(e -> System.out.print(e.kind() + ":" + e.memberId() + " "));
        Book cc = new Book("978-0132350884", "Clean Code", "Robert C. Martin");
        lib.addCopy(cc, "00042"); lib.addMember(new Member("A", 3)); lib.addMember(new Member("B", 3));
        Loan a = lib.checkout("A", cc.isbn()).orElseThrow();                                   // due 2026-01-15
        boolean bGotIt = lib.checkout("B", cc.isbn()).isPresent(), bHold = lib.placeHold("B", cc.isbn());   // false, true
        boolean renewed = lib.renew("00042");                                                   // false: B is waiting
        clock[0] = a.due().plusDays(5);
        long fine = lib.returnCopy("00042");                                                    // hold-ready:B fine:A -> 5000
        boolean bNow = lib.checkout("B", cc.isbn()).isPresent();                                // true: copy was ON_HOLD for B
        System.out.println("| " + a.due() + " " + bGotIt + " " + bHold + " " + renewed + " " + fine + " " + bNow);   // | 2026-01-15 false true false 5000 true
    }
}
```

## Extensions & follow-ups

- **Hold expiry**: a scheduled job that, three days after `hold-ready`, polls the next member or shelves the copy — the `ON_HOLD → AVAILABLE` edge already exists.
- **Branches**: `BookCopy.branch`; `checkout` prefers the member's branch; transfers are a `TRANSIT` status.
- **Overdue notices**: a daily job scanning `loans` for `due < today`, publishing `overdue` events; the notifier is already an observer.
- **Fine payment**: a `PaymentPort` with idempotent receipts; `Member.pay(amount)`.
- **E-books**: unlimited "copies" with licence counts — a `LicencePool` instead of `BookCopy`s; the loan model is the same.
- **Search at scale**: an inverted index on title/author tokens rebuilt on catalog writes.

> [!question] What changes if…
> …a member can hold a copy at a specific branch? (The hold carries a branch; the return path polls holds for that copy's branch first; the copy state machine is unchanged.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| `Book` vs `BookCopy` | copies have independent status, barcodes, branches | two classes where a naive model has one |
| Holds as a per-ISBN deque of member ids | FIFO fairness in five lines | no position queries beyond scanning; no per-copy holds |
| Fine computed at return via a policy | reproducible, testable with a fixed clock | accrued fines aren't visible until return (a nightly job fixes that) |
| Monitor per copy / per deque | fine-grained, no global lock | a strict lock order to remember |

## Red flags to avoid

> [!warning] What loses points here
> - One `Book` class with `quantity` — you cannot say *which* copy is overdue or lost.
> - `LocalDate.now()` inside `returnCopy` — untestable fines.
> - A returned copy going straight to `AVAILABLE` while members wait on holds.
> - Fines as `double`.
> - `renew` ignoring the hold queue.
> - A `Library` singleton with static maps.

## Interview script

- **Minute 0–4**: "Catalog of books with physical copies; members check out with limits and fines; holds queued FIFO per title; returns reserve for the next in line; fines per day capped; one branch; payments and hardware out of scope."
- **Minute 5–14**: nouns; `Book` vs `BookCopy` (say why); `Member`, `Loan`, hold deques, `FinePolicy`, events; justify State (copy transitions), Observer (notices), Strategy (fines).
- **Minute 15–19**: the API; ask about renewals and hold expiry.
- **Minute 20–24**: concurrency — "copy monitor for checkout; per-ISBN deque under its own lock; lock order copy then member; clock injected."
- **Minute 25–40**: code `BookCopy`, `checkout`, `returnCopy` with the hold poll, `placeHold`.
- **Minute 41–45**: hold expiry job, branches, overdue notices, e-book licences.

## Related

### Patterns
- [[State]] — copy status · [[Observer]] — notices · [[Strategy]] — fine policy

### Concurrency
- [[Thread-Safe Class Design]] — monitors per copy and per deque · [[Deadlock, Livelock & Starvation]] — the copy-then-member lock order

### Similar problems
- [[Design BookMyShow]] — holds with expiry on seats
- [[Design a Hotel Booking System]] — date-range availability instead of a single status
- [[Design a Parking Lot]] — allocating physical units

### Framework
- [[Object Modelling from Requirements]] — the entity-vs-value split that produces Book/BookCopy · [[45-Minute LLD Framework]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `returnCopy` from memory, including the hold poll and the fine, then explain why `tryCheckout` accepts an `ON_HOLD` copy only for the member it is held for.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] How would you represent fines accruing daily without a nightly batch — compute-on-read from the loan's due date?
- [ ] If two copies of the same ISBN are returned in the same second with two members waiting, is FIFO still guaranteed? Trace the locks.
