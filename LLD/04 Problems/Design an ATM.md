---
title: Design an ATM
type: problem
category: State Machines
tier: core
week: 3
patterns: [State, Chain of Responsibility]
tags: [problem, lld, state-machines]
aliases: [ATM LLD, ATM state machine]
summary: "An ATM is a State machine (idle → card inserted → authenticated → transaction → dispensing → eject) whose actions are legal only in some states, a CashDispenser that resolves a withdrawal into notes through a denomination chain (2000 → 500 → 100) and commits only if the whole amount can be dispensed, a BankService port for balance and debit with a reversal path when dispensing fails after the debit, and a Card/Session pair that expires — the problem where State and Chain of Responsibility both become obvious."
related: ["[[State]]", "[[Chain of Responsibility]]", "[[Exceptions Design]]", "[[Law of Demeter & Tell Don't Ask]]", "[[Design a Vending Machine]]", "[[Design a Parking Lot]]", "[[Design Splitwise]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design an ATM

> [!abstract] In one sentence
> The `Atm` delegates every action to its current `AtmState` object (idle, card inserted, authenticated, dispensing, out of service) and stores whatever state the action returns; a withdrawal asks the `BankService` to debit, then asks the `CashDispenser` — a chain of denomination handlers that plans the notes before touching the drawers — and reverses the debit if the dispense cannot complete; the whole design is two patterns plus the honesty to order the money steps correctly.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A user withdraws ₹3,700 and the machine has only ₹2,000 and ₹500 notes. In which order do you (a) check the balance, (b) plan the notes, (c) debit the account, (d) open the drawers — and what happens at each failure point? Decide before reading the flow.

## Requirements

**Functional**

1. Insert card → enter PIN (3 attempts, then retain the card) → choose: balance, withdraw, deposit (out of scope beyond acknowledging), change PIN → eject card.
2. Withdrawals are dispensed in notes of ₹2,000, ₹500, ₹100; the amount must be a multiple of ₹100 and dispensable from the current inventory; daily limit per card.
3. Illegal actions in a state are refused with a reason (withdraw before PIN; insert a second card).
4. The machine goes `OUT_OF_SERVICE` when cash is below a threshold or on a hardware fault; a technician can refill and restore.
5. Every transaction is recorded with an id; a failed dispense after a debit triggers a reversal.
6. Sessions time out after inactivity (card ejected).

**Non-functional**: never dispense more than debited or debit more than dispensed; the bank call is remote and slow; the ATM is one physical machine (single user at a time), but the bank service is shared.

**Out of scope, say it out loud**: card network protocols, receipt printing, cheque deposit, the bank's ledger itself (a port), UI.

## Clarifying questions

| Ask | Assume |
|---|---|
| Which denominations, and can the user choose? | 2000/500/100, machine chooses, largest first; make the chain order configurable. |
| Partial dispense allowed? | Never; all-or-nothing, planned before any drawer opens. |
| Debit before or after dispensing? | Debit first (authorisation holds funds), dispense, reverse on dispense failure — the bank's rule. |
| Multiple users concurrently? | One session per machine; the bank side is concurrent across ATMs. |
| PIN verification local or at the bank? | At the bank (`BankService.verifyPin`). |
| Timeouts? | Session timeout 60 s of inactivity; a clock is injected. |

## Entities & relationships

Nouns: *ATM, card, PIN, session, account, balance, withdrawal, deposit, note/denomination, cash drawer, dispenser, transaction, receipt, technician*. Verbs: *insert, authenticate, select, withdraw, dispense, debit, reverse, eject, refill*.

`Atm` is the context; `AtmState` the interface of actions; concrete states are classes (some carry data: the inserted `Card`, the attempt count). `CashDispenser` owns `CashDrawer`s (denomination, count) and plans with a denomination chain. `BankService` is a port (interface) with `verifyPin`, `balance`, `debit`, `reverse`. `Transaction` is a record. `Session` is the authenticated card plus a last-activity instant.

## Class diagram

```mermaid
classDiagram
    class AtmState {
        <<interface>>
        +insertCard(atm, card) AtmState
        +enterPin(atm, pin) AtmState
        +withdraw(atm, paise) AtmState
        +eject(atm) AtmState
    }
    class Idle
    class CardInserted {
        -card: Card
        -attempts: int
    }
    class Authenticated {
        -card: Card
    }
    class OutOfService
    class Atm {
        -state: AtmState
        -dispenser: CashDispenser
        -bank: BankService
        -log: List~Transaction~
        +insertCard(card)
        +enterPin(pin)
        +withdraw(paise)
        +eject()
    }
    class CashDispenser {
        -drawers: Map~Integer,Integer~
        +plan(paise) Optional~Map~
        +dispense(plan)
    }
    class BankService {
        <<interface>>
        +verifyPin(card, pin) boolean
        +balance(card) long
        +debit(card, paise) String
        +reverse(txnId)
    }
    AtmState <|.. Idle
    AtmState <|.. CardInserted
    AtmState <|.. Authenticated
    AtmState <|.. OutOfService
    Atm o-- AtmState : current
    Atm *-- CashDispenser
    Atm ..> BankService : port
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design an ATM — Class diagram.excalidraw]]
> [[Design an ATM — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[State]] for the **session flow** — the smell is four methods each starting with a five-way `if (state == …)` ladder; states carry data (the card, PIN attempts), so they are classes, not enum constants.
- [[Chain of Responsibility]] for **denominations** — each denomination takes what it can and passes the remainder; the plan is validated as a whole before any drawer opens, so a partial dispense is impossible.
- [[Adapter]] (implied) for the **bank** — `BankService` is our interface; the real one wraps the switch/core-banking client.
- Deliberately not used: Command for transactions (recorded as values; reversal is a bank call, not an undo), Singleton for the ATM (one per process by construction), Observer for the display (the state returns messages).

## Key flows

```mermaid
sequenceDiagram
    participant U as User
    participant A as Atm (Authenticated)
    participant B as BankService
    participant D as CashDispenser
    U->>A: withdraw(3700)
    A->>D: plan(3700)
    D-->>A: {2000:1, 500:3, 100:2} (or empty: cannot dispense)
    A->>B: balance(card) >= 3700 and within daily limit?
    A->>B: debit(card, 3700)
    B-->>A: txnId
    A->>D: dispense(plan)
    alt drawer fault
        A->>B: reverse(txnId)
        A-->>U: failed, amount reversed
    else ok
        A-->>U: notes + receipt
    end
```

The order matters: plan first (cheap, local, no side effects), debit second (the money is held), dispense third, reverse on failure. Planning after the debit would mean reversing for a reason you could have known for free.

## API

```java
// snippet
interface AtmActions {
    String insertCard(Card card);           // each returns a user-facing message; the state machine decides legality
    String enterPin(String pin);
    String withdraw(long paise);
    String balance();
    String eject();
}
```

## Concurrency

One physical ATM has one user: the state transitions are naturally serialised, and `Atm` methods are `synchronized` to make that true even if a session-timeout thread calls `eject()` while a user presses a key. The **shared** part is the bank: `debit` must be atomic on the account (the bank's lock or `UPDATE … WHERE balance >= ?`), and the **daily limit** is per card across all ATMs, so it is checked and recorded at the bank, not in the machine. The cash drawers are touched by one thread at a time (the machine's), so a plain map under the machine lock suffices; a technician refill goes through the same lock. Say: immutable (`Card`, `Transaction`), atomic (bank debit), locked (the machine).

## Java implementation

```java
import java.util.*;

record Card(String number, String accountId) {}
record Transaction(String id, String accountId, long paise, String kind) {}

interface BankService {                                                   // the port: the real one calls the switch
    boolean verifyPin(Card card, String pin);
    long balance(Card card);
    String debit(Card card, long paise);                                   // returns a transaction id; throws on insufficient funds / limit
    void reverse(String txnId);
}

final class CashDispenser {                                               // denomination chain, largest first, plan-then-commit
    private final TreeMap<Integer, Integer> drawers = new TreeMap<>(Comparator.reverseOrder());   // note value -> count
    CashDispenser(Map<Integer, Integer> initial) { drawers.putAll(initial); }

    Optional<Map<Integer, Integer>> plan(long paise) {
        long rupees = paise / 100;
        if (paise % 10_000 != 0) return Optional.empty();                  // multiples of 100 rupees only
        Map<Integer, Integer> plan = new LinkedHashMap<>();
        long remaining = rupees;
        for (var e : drawers.entrySet()) {                                 // each handler takes what it can, passes the rest
            int note = e.getKey(); int use = (int) Math.min(remaining / note, e.getValue());
            if (use > 0) { plan.put(note, use); remaining -= (long) use * note; }
        }
        return remaining == 0 ? Optional.of(plan) : Optional.empty();
    }
    void dispense(Map<Integer, Integer> plan) {                            // only after a successful plan and debit
        plan.forEach((note, n) -> drawers.merge(note, -n, Integer::sum));
    }
    long totalRupees() { long t = 0; for (var e : drawers.entrySet()) t += (long) e.getKey() * e.getValue(); return t; }
    void refill(int note, int count) { drawers.merge(note, count, Integer::sum); }
}

interface AtmState {
    default AtmState insertCard(Atm atm, Card card) { atm.say("not allowed now"); return this; }
    default AtmState enterPin(Atm atm, String pin) { atm.say("insert a card first"); return this; }
    default AtmState withdraw(Atm atm, long paise) { atm.say("authenticate first"); return this; }
    default AtmState eject(Atm atm) { return this; }
}

final class Idle implements AtmState {
    @Override public AtmState insertCard(Atm atm, Card card) { atm.say("enter PIN"); return new CardInserted(card, 0); }
}

final class CardInserted implements AtmState {                            // state with data: the card and the attempt count
    private final Card card; private final int attempts;
    CardInserted(Card card, int attempts) { this.card = card; this.attempts = attempts; }
    @Override public AtmState enterPin(Atm atm, String pin) {
        if (atm.bank().verifyPin(card, pin)) { atm.say("welcome"); return new Authenticated(card); }
        if (attempts + 1 >= 3) { atm.say("card retained"); return new Idle(); }
        atm.say("wrong PIN, " + (2 - attempts) + " attempts left"); return new CardInserted(card, attempts + 1);
    }
    @Override public AtmState eject(Atm atm) { atm.say("card ejected"); return new Idle(); }
}

final class Authenticated implements AtmState {
    private final Card card;
    Authenticated(Card card) { this.card = card; }
    @Override public AtmState withdraw(Atm atm, long paise) {
        Optional<Map<Integer, Integer>> plan = atm.dispenser().plan(paise);               // 1. plan: free, local
        if (plan.isEmpty()) { atm.say("cannot dispense that amount"); return this; }
        if (atm.bank().balance(card) < paise) { atm.say("insufficient funds"); return this; }
        String txn;
        try { txn = atm.bank().debit(card, paise); }                                        // 2. debit: funds held
        catch (RuntimeException e) { atm.say("declined: " + e.getMessage()); return this; }
        try { atm.dispenser().dispense(plan.get()); }                                       // 3. dispense
        catch (RuntimeException e) { atm.bank().reverse(txn); atm.say("hardware fault, amount reversed"); return new OutOfService(); }
        atm.record(new Transaction(txn, card.accountId(), paise, "WITHDRAW"));
        atm.say("take your cash: " + plan.get());
        return atm.dispenser().totalRupees() < 10_000 ? new OutOfService() : this;      // low-cash rule
    }
    @Override public AtmState eject(Atm atm) { atm.say("card ejected"); return new Idle(); }
}

final class OutOfService implements AtmState {
    @Override public AtmState insertCard(Atm atm, Card card) { atm.say("out of service"); return this; }
}

final class Atm {
    private AtmState state = new Idle();
    private final CashDispenser dispenser; private final BankService bank;
    private final List<Transaction> log = new ArrayList<>(); private final List<String> screen = new ArrayList<>();
    Atm(CashDispenser dispenser, BankService bank) { this.dispenser = dispenser; this.bank = bank; }

    synchronized void insertCard(Card c) { state = state.insertCard(this, c); }
    synchronized void enterPin(String pin) { state = state.enterPin(this, pin); }
    synchronized void withdraw(long paise) { state = state.withdraw(this, paise); }
    synchronized void eject() { state = state.eject(this); }
    synchronized void restore() { state = new Idle(); }                    // technician

    CashDispenser dispenser() { return dispenser; }
    BankService bank() { return bank; }
    void say(String s) { screen.add(s); }
    void record(Transaction t) { log.add(t); }
    List<String> screen() { return screen; }
    AtmState state() { return state; }
}

class Demo {
    static void run() {
        BankService bank = new BankService() {
            long balance = 1_000_000; int seq = 0;
            public boolean verifyPin(Card c, String pin) { return "1234".equals(pin); }
            public long balance(Card c) { return balance; }
            public String debit(Card c, long paise) { if (paise > balance) throw new IllegalStateException("insufficient"); balance -= paise; return "txn-" + (++seq); }
            public void reverse(String id) { balance += 370_000; }
        };
        Atm atm = new Atm(new CashDispenser(Map.of(2000, 10, 500, 10, 100, 10)), bank);
        Card card = new Card("4111", "acct-1");
        atm.withdraw(100_000); atm.insertCard(card); atm.enterPin("0000"); atm.enterPin("1234"); atm.withdraw(370_000); atm.eject();
        System.out.println(atm.screen());   // [authenticate first, enter PIN, wrong PIN, 2 attempts left, welcome, take your cash: {2000=1, 500=3, 100=2}, card ejected]
    }
}
```

## Extensions & follow-ups

- **Deposit**: a `Depositing` state with a note acceptor port; the bank `credit` call after the acceptor confirms.
- **Daily limit**: enforced by the bank (`debit` throws `LimitExceeded`) — the ATM shows the message; say why it cannot be local.
- **Session timeout**: a scheduler calls `atm.eject()` when `lastActivity + 60s < now`; the lock makes it safe.
- **Preferred denominations** ("give me 100s"): the chain order becomes a parameter of `plan`.
- **Multiple ATMs, one bank**: nothing changes in the ATM; the bank's `debit` is the contended operation (row lock / conditional update).

> [!question] What changes if…
> …the dispense hardware reports success per drawer, and the second drawer fails after the first opened? (Partial dispense happened: reverse only the undispensed part and alert — the all-or-nothing plan protects against *planning* failures, not hardware ones; say so.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| State classes with data | PIN attempts and card travel with the state; no fields on `Atm` that are valid only sometimes | more classes than an enum |
| Plan → debit → dispense → reverse | no partial dispense; funds held before cash leaves | a reversal path to implement and test |
| Bank as a port | testable with a fake; real client swappable | one more interface |
| `synchronized` on the ATM | trivially correct for one machine | would be wrong for a shared service object — say the bank is the shared part |

## Red flags to avoid

> [!warning] What loses points here
> - Dispensing before debiting, or debiting without a reversal path.
> - A greedy note loop that opens drawers while counting and discovers "cannot complete" halfway.
> - `withdraw()` that checks `if (state == AUTHENTICATED)` instead of delegating; states as strings.
> - Daily limit kept in the ATM's memory.
> - `double` amounts anywhere near money.

## Interview script

- **Minute 0–4**: "card, PIN with three attempts, balance and withdrawal in 2000/500/100 notes, all-or-nothing dispense, debit at the bank then reverse on failure, out-of-service on low cash; deposits and printing out of scope."
- **Minute 5–14**: nouns; `Atm` as context, `AtmState` with every action, states as classes carrying the card; `CashDispenser` with a denomination chain; `BankService` port. Justify State (ladder in four methods) and the chain (denominations).
- **Minute 15–19**: API — the five actions returning messages; `plan`/`dispense` on the dispenser.
- **Minute 20–24**: concurrency — "one user per machine, so the machine is locked; the bank debit is the shared atomic step; the daily limit lives there."
- **Minute 25–40**: code `plan`, `Authenticated.withdraw` with the three-step order and reversal, `CardInserted.enterPin`.
- **Minute 41–45**: extensions — deposit state, timeout, preferred denominations, partial hardware failure.

## Related

### Patterns
- [[State]] — the session flow · [[Chain of Responsibility]] — denominations · [[Adapter]] — the bank port

### Concurrency
- [[Concurrency in LLD Interviews]] — "the bank debit is the shared atomic step"

### Similar problems
- [[Design a Vending Machine]] — the smaller state machine with money
- [[Design a Parking Lot]] — ticket-before-charge ordering, the same money discipline
- [[Design Splitwise]] — balances and reversals as compensations

### Framework
- [[45-Minute LLD Framework]] · [[Exceptions Design]] — declined versus failed · [[Law of Demeter & Tell Don't Ask]] — the dispenser owns the note rule

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Draw the state diagram, then write `Authenticated.withdraw` from memory with the plan → debit → dispense → reverse order and say what each failure point does.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Should the low-cash transition to `OUT_OF_SERVICE` happen inside `withdraw` or be a separate check the machine runs after every transaction?
- [ ] Where would an idempotency key for `debit` come from, so a retried bank call cannot debit twice?
