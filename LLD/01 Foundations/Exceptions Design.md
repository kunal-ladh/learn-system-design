---
title: Exceptions Design
type: concept
category: Foundations
tags: [concept, foundations, java, exceptions]
aliases: [Exception design, Checked vs unchecked, Result types vs exceptions, Error handling in LLD]
summary: "Exceptions are for the caller who cannot continue — broken invariants, programming errors, infrastructure failures — while expected outcomes (seat taken, insufficient funds, not found) are return values: Optional for misses, a sealed result type for commands; a small domain hierarchy (one base, a handful of specific unchecked exceptions carrying codes and context) replaces checked exceptions in service code, and the boundary layer translates to HTTP or messages — so flow control never runs on try/catch."
related: ["[[Java Idioms for LLD]]", "[[Immutability & Value Objects]]", "[[Design a Vending Machine]]", "[[Design an ATM]]", "[[Design BookMyShow]]", "[[Design a Rate Limiter]]"]
priority: high
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Exceptions Design

> [!abstract] In one sentence
> Ask of every failure "can the caller reasonably handle this as a normal outcome?" — if yes it is a return value (`Optional`, a sealed result), if no it is an unchecked exception from a small domain hierarchy that carries a code and the context needed to act or log — and translate exceptions to transport errors only at the edge, so the domain never knows about HTTP 400s.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `withdraw(accountId, amount)` can fail because the account does not exist, because funds are insufficient, because the amount is negative, and because the database is down. Which of the four are exceptions, which are results, and which is a bug in the caller?

## Definition

- **Expected outcome** — a result the caller is prepared for in the normal course of business: insufficient funds, seat already held, item out of stock, no such key. Modelled as data: `Optional<T>` for a miss, a sealed result type for a command with several outcomes, a boolean when there are exactly two.
- **Exception** — the caller cannot continue meaningfully: a violated invariant (negative amount reached the domain), a programming error (`null` where a value was required), an environmental failure (I/O, timeouts, lost connection). Unchecked in domain code; checked only where the Java API forces it, then wrapped.
- **Domain exception hierarchy** — one base (`DomainException extends RuntimeException`) with a stable `code`, a few specific subclasses (`NotFound`, `InvalidTransition`, `Conflict`), each carrying the identifiers needed to log and to build a response. Depth of two, never a class per message.
- **Translation at the boundary** — the controller/handler maps codes to HTTP statuses or message replies (`ProblemDetail` in Spring); the domain never imports a transport type.
- **Fail fast** — validate at construction and at public method entry (`Objects.requireNonNull`, range checks) so invalid state cannot exist; the exception is thrown where the bug is, not three layers down.

## Problem solved

Two opposite failures. *Exceptions as control flow*: `try { book(seat) } catch (SeatTakenException e) { showTaken(); }` makes the common path (busy seats on a Friday) the slow, unreadable path and forces every caller to know the exception list. *Swallowing*: `catch (Exception e) { log.warn(...); return null; }` turns a crashed database into a `null` that surfaces as a `NullPointerException` two services later. A deliberate split — outcomes as data, failures as exceptions, translation at the edge — keeps the domain readable and the failures loud.

## How it works

```mermaid
flowchart TD
    f["something cannot proceed"] --> q{"can the caller treat it<br/>as a normal outcome?"}
    q -->|"yes: miss"| o["return Optional.empty()"]
    q -->|"yes: one of several"| r["return a sealed result<br/>Booked / SeatTaken / HoldExpired"]
    q -->|"no: invariant broken<br/>or caller bug"| iae["throw IllegalArgumentException /<br/>IllegalStateException at the boundary"]
    q -->|"no: domain rule violated"| de["throw DomainException subclass<br/>with code + context"]
    q -->|"no: infrastructure"| wrap["wrap the checked cause<br/>in an unchecked InfrastructureException"]
    de --> edge["edge layer: code -> HTTP status / reply"]
    iae --> edge
    wrap --> edge
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Exceptions Design — How it works.excalidraw]]
> [[Exceptions Design — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



The *edge* is the only place that knows about status codes, retry headers and user-facing messages. Inside, a `SeatTaken` result is a value the booking flow branches on; an `InvalidTransition` exception is a bug or a race the flow does not try to recover from.

## Example in Java

```java
import java.util.*;

abstract class DomainException extends RuntimeException {
    private final String code;
    protected DomainException(String code, String message) { super(message); this.code = code; }
    String code() { return code; }
}

final class NotFoundException extends DomainException {
    NotFoundException(String entity, String id) { super("NOT_FOUND", entity + " " + id + " not found"); }
}

final class InvalidTransitionException extends DomainException {
    InvalidTransitionException(String from, String to) { super("INVALID_TRANSITION", from + " -> " + to); }
}

sealed interface WithdrawResult permits WithdrawResult.Done, WithdrawResult.InsufficientFunds {
    record Done(long newBalancePaise) implements WithdrawResult {}
    record InsufficientFunds(long balancePaise, long requestedPaise) implements WithdrawResult {}
}

final class Account {
    private final String id;
    private long balancePaise;
    Account(String id, long balancePaise) {
        this.id = Objects.requireNonNull(id);
        if (balancePaise < 0) throw new IllegalArgumentException("opening balance < 0");   // invariant: never representable
        this.balancePaise = balancePaise;
    }
    WithdrawResult withdraw(long paise) {
        if (paise <= 0) throw new IllegalArgumentException("amount must be positive: " + paise);   // caller bug
        if (paise > balancePaise) return new WithdrawResult.InsufficientFunds(balancePaise, paise); // expected outcome
        balancePaise -= paise;
        return new WithdrawResult.Done(balancePaise);
    }
    String id() { return id; }
}

final class AccountService {
    private final Map<String, Account> accounts = new HashMap<>();
    AccountService(List<Account> seed) { for (Account a : seed) accounts.put(a.id(), a); }

    Optional<Account> find(String id) { return Optional.ofNullable(accounts.get(id)); }   // a miss is normal for a lookup

    WithdrawResult withdraw(String id, long paise) {
        Account a = find(id).orElseThrow(() -> new NotFoundException("account", id));   // for a command, a missing account is an error
        return a.withdraw(paise);
    }
}

final class Edge {                                   // the only layer that knows about status codes
    static int statusFor(DomainException e) {
        return switch (e.code()) {
            case "NOT_FOUND" -> 404;
            case "INVALID_TRANSITION" -> 409;
            default -> 400;
        };
    }
    static String render(WithdrawResult r) {
        return switch (r) {
            case WithdrawResult.Done d -> "200 balance=" + d.newBalancePaise();
            case WithdrawResult.InsufficientFunds f -> "422 insufficient: have " + f.balancePaise() + ", need " + f.requestedPaise();
        };
    }
}
```

## Before/after refactor

> [!example] Before: control flow by exception, and a swallow
> ```java
> // snippet
> try {
>     account.withdraw(amount);                       // throws InsufficientFundsException on a Friday evening, thousands of times
> } catch (InsufficientFundsException e) {
>     return Response.error("insufficient");
> } catch (Exception e) {
>     log.warn("withdraw failed", e);                 // database down becomes a warning and a null
>     return null;
> }
> ```
> After: `withdraw` returns `WithdrawResult`; the edge renders `InsufficientFunds` as a 422 without a stack trace; infrastructure failures propagate as unchecked `InfrastructureException` to a single handler that returns 503 and logs once with the cause.

## Class diagram

```mermaid
classDiagram
    class RuntimeException
    class DomainException {
        <<abstract>>
        -code: String
        +code() String
    }
    class NotFoundException
    class InvalidTransitionException
    class WithdrawResult {
        <<sealed interface>>
    }
    class Done {
        <<record>>
        +newBalancePaise: long
    }
    class InsufficientFunds {
        <<record>>
        +balancePaise: long
        +requestedPaise: long
    }
    RuntimeException <|-- DomainException
    DomainException <|-- NotFoundException
    DomainException <|-- InvalidTransitionException
    WithdrawResult <|.. Done
    WithdrawResult <|.. InsufficientFunds
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Exceptions Design — Class diagram.excalidraw]]
> [[Exceptions Design — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Use results when the outcome set is small, closed and business-meaningful (booking, payment, withdrawal, state transitions requested by users). Use exceptions for invariants, caller bugs and infrastructure. Do not build a result type for every method — a lookup that can miss is just `Optional`; a validation of input is just an `IllegalArgumentException` at the boundary. Do not use checked exceptions in domain code: they leak through every signature and get wrapped anyway; keep them where the JDK forces them (I/O) and convert immediately.

## Smells it fixes

- `catch (Exception e)` with `return null` or an empty collection.
- A class per message (`SeatTakenException`, `SeatAlreadyTakenException`, `SeatNotAvailableException`).
- Exceptions without context (`throw new RuntimeException("failed")`) — nothing to log, nothing to act on.
- HTTP status codes or `ResponseEntity` inside a service class.
- Boolean returns that mean three things (`false` = not found *or* insufficient *or* invalid).
- Throwing from constructors *after* partially assigning fields (the invariant check comes first).

## Interview script

"I split failures into outcomes and errors. `withdraw` returns a sealed `WithdrawResult` — `Done` or `InsufficientFunds` — because a declined withdrawal is normal business, not a stack trace. Negative amounts are a caller bug: `IllegalArgumentException` at the boundary. A missing account on a command is a `NotFoundException` from a two-level domain hierarchy with a code; the controller maps codes to statuses, so the service never imports HTTP. Infrastructure failures are unchecked, wrapped once, handled once at the edge."

## Spot the violation

```java
// snippet — three problems in one method
public boolean book(String seatId, String userId) throws Exception {
    try {
        Seat s = seats.get(seatId);
        if (s == null) throw new Exception("no seat");             // 1: a miss as a generic checked exception
        if (!s.hold(userId)) throw new SeatTakenException();       // 2: an expected outcome as an exception
        return true;
    } catch (SeatTakenException e) {
        return false;                                              // 3: caught immediately: exception used as a boolean
    }
}
```

> [!example]- The fix
> `Optional<Seat> find(seatId)` for the lookup; `hold` returns a sealed `HoldResult` (`Held`, `AlreadyHeld(by)`, `Expired`); the method signature has no `throws`. The edge turns `AlreadyHeld` into a 409 with the holder's expiry; nothing is thrown on the normal busy path.

## Related

### Prerequisites
- [[Immutability & Value Objects]] — result types are values

### Builds on this
- [[Java Idioms for LLD]] — the `Optional` / sealed-result idiom in one block
- [[Cohesion & Coupling]] — why the edge layer owns translation

### Problems that use it
- [[Design a Vending Machine]] and [[Design an ATM]] — invalid actions per state: result or exception?
- [[Design BookMyShow]] — `HoldResult` on the hot path
- [[Design a Rate Limiter]] — "rejected" is a result, never an exception

## Personal understanding

> [!question] Explain it without the note
> Take `withdraw` and list its four failure cases; classify each as result, caller bug, domain exception or infrastructure, then write the signature.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the decision diagram from memory
- [ ] I can name when NOT to use a result type
- [ ] I can write a two-level domain hierarchy with codes
- [ ] I can explain where translation to HTTP happens and why

## Open questions
- [ ] How does a sealed result interact with `@Transactional` rollback (which only rolls back on exceptions by default)? What do you do when `InsufficientFunds` must still roll back a partial write?
- [ ] When is a checked exception the right tool — is there any case in the domain layer?
