---
title: Design Splitwise
type: problem
category: Booking & Money
tier: core
week: 4
patterns: [Strategy, Observer]
tags: [problem, lld, booking-money]
aliases: [Splitwise LLD, Expense sharing design, Settle up algorithm]
summary: "Lead with the data model — users, groups, an immutable Expense with a payer and a split, and a balance ledger keyed by (debtor, creditor) in paise — then a SplitStrategy (equal, exact, percentage, shares) that must distribute every paisa without rounding loss, BalanceChanged events for notifications, and the settle-up algorithm that minimises transactions by pairing the largest debtor with the largest creditor; money is long paise, never double, and the hard interview question is who owes whom after a group of five shares three dinners."
related: ["[[Strategy]]", "[[Observer]]", "[[Immutability & Value Objects]]", "[[Equals, HashCode & Comparable]]", "[[Law of Demeter & Tell Don't Ask]]", "[[Deadlock, Livelock & Starvation]]", "[[Design an ATM]]", "[[Design a Food Ordering System]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design Splitwise

> [!abstract] In one sentence
> An `Expense` records who paid and how the amount is split (a `SplitStrategy` producing exact paise per participant that always sum to the total), the `Ledger` folds expenses into net balances per user (positive = is owed), pairwise "who owes whom" is derived from the ledger, and settling up is the greedy match of the biggest debtor against the biggest creditor; everything is `long` paise, expenses are immutable and corrections are new expenses, and balance updates publish events for notifications.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Three people split ₹100 equally — 33.33 each. Where does the extra paisa go, who decides, and how do you make the choice deterministic and testable? Then: with net balances A = +500, B = −300, C = −200, how many transactions settle everyone, and what rule produces them?

## Requirements

**Functional**

1. Users; groups of users; expenses within a group (or between two users) with a payer, an amount, a description and a split.
2. Splits: equal, exact amounts, percentages, shares (weights); every split must allocate the full amount with no paisa lost.
3. Balances: for any user, who they owe and who owes them; group totals.
4. Settle up: record a payment between two users; suggest the minimal set of payments that clears a group.
5. Expense history per group; an expense can be corrected (by adding a reversing/adjusting expense).
6. Notify participants when their balance changes.

**Non-functional**: amounts in minor units (`long` paise); deterministic rounding; O(1) balance update per participant; concurrency across groups.

**Out of scope, say it out loud**: real payments (UPI integration), currency conversion, recurring expenses, receipts/OCR, auth.

## Clarifying questions

| Ask | Assume |
|---|---|
| Single currency? | Yes (INR); a `Money(paise, currency)` value makes multi-currency additive. |
| Can the payer be excluded from the split? | Yes — the split's participants are explicit. |
| Multiple payers for one expense? | Not now; model as several expenses. |
| Edit/delete an expense? | Append a correction; keep history immutable. |
| Who gets the rounding remainder? | Deterministic: distributed one paisa at a time in participant order. |
| Settle-up: suggestion only or executed? | Suggestion; recording a settlement is itself an expense with a "settlement" kind. |

## Entities & relationships

Nouns: *user, group, expense, payer, participant, split, share, balance, settlement, notification*. Verbs: *add expense, split, compute balances, settle, notify*.

`User` and `Group` are entities (ids). `Expense` is an immutable value: id, group, payer, total, description, the computed `Map<User, long>` owed per participant, kind (`EXPENSE` or `SETTLEMENT`). `SplitStrategy` turns `(total, participants, parameters)` into that map. `Ledger` holds net balances per user per group and derives pairwise debts; it is the aggregate the service tells. `BalanceChanged` is the event. `Settler` is the algorithm behind an interface so "minimise transactions" can be swapped for "pay the group owner".

## Class diagram

```mermaid
classDiagram
    class SplitStrategy {
        <<interface>>
        +split(totalPaise, participants) Map~User,Long~
    }
    class EqualSplit
    class ExactSplit {
        -amounts: Map~User,Long~
    }
    class PercentSplit {
        -percents: Map~User,Integer~
    }
    class Expense {
        <<record>>
        +id: String
        +groupId: String
        +payer: User
        +totalPaise: long
        +owed: Map~User,Long~
    }
    class Ledger {
        -net: Map~User,Long~
        +apply(expense)
        +balanceOf(user) long
        +settlements() List~Settlement~
    }
    class Settlement {
        <<record>>
        +from: User
        +to: User
        +paise: long
    }
    class ExpenseService {
        -ledgers: Map~String,Ledger~
        -bus: EventBus
        +addExpense(...) Expense
        +settle(group, from, to, paise)
    }
    SplitStrategy <|.. EqualSplit
    SplitStrategy <|.. ExactSplit
    SplitStrategy <|.. PercentSplit
    ExpenseService ..> SplitStrategy : uses
    ExpenseService "1" --> "*" Ledger
    Ledger ..> Expense : applies
    Ledger ..> Settlement : suggests
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design Splitwise — Class diagram.excalidraw]]
> [[Design Splitwise — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] for **splits** — the smell is `switch (splitType)` inside `addExpense` growing with every split kind; each strategy owns its validation (percentages sum to 100, exact amounts sum to total) and its rounding.
- [[Observer]] for **balance changes** — notifications, activity feed and a cached summary subscribe; the service publishes `BalanceChanged` after the ledger updates.
- [[Strategy]] again for **settlement** — "minimise transactions" (greedy) today; "everyone pays the group owner" is a one-class change.
- Not used: Command for expenses (corrections are new expenses, so no undo object), State (expenses have no lifecycle beyond existing), Factory (strategies are chosen by an enum in the request).

## Key flows

```mermaid
sequenceDiagram
    participant C as Client
    participant S as ExpenseService
    participant P as SplitStrategy
    participant L as Ledger (group)
    participant B as EventBus
    C->>S: addExpense(group, payer=A, 10000, equal among A,B,C)
    S->>P: split(10000, [A,B,C])
    P-->>S: {A:3334, B:3333, C:3333}
    S->>L: apply(expense): A += 10000 - 3334, B -= 3333, C -= 3333
    L-->>S: net {A:+6666, B:-3333, C:-3333}
    S->>B: BalanceChanged(group, [A,B,C])
    S-->>C: Expense(id, owed)
```

## API

```java
// snippet
interface ExpenseService {
    Expense addExpense(String groupId, User payer, long totalPaise, String description, SplitStrategy split, List<User> participants);
    Expense settle(String groupId, User from, User to, long paise);          // recorded as a SETTLEMENT expense
    long balanceOf(String groupId, User user);                               // net: positive = is owed
    Map<User, Long> owedTo(String groupId, User creditor);                   // pairwise view derived from net balances
    List<Settlement> suggestSettlements(String groupId);
    void subscribe(Consumer<BalanceChanged> listener);
}
```

## Concurrency

Two expenses added to the same group at once both update the same balances: the `Ledger` is the unit of consistency, so `apply` is atomic per ledger (one lock per group, or `ConcurrentHashMap.merge` per user when net balances are independent — they are not, because one expense updates several users and a reader must not see half of it). Groups are independent: `ConcurrentHashMap<groupId, Ledger>`. A settlement between two users in two groups touches two ledgers — take them in group-id order ([[Deadlock, Livelock & Starvation]]). Events are published after the lock is released. Say: immutable (`Expense`, `Settlement`), atomic (nothing cross-group), locked (the group ledger).

## Java implementation

```java
import java.util.*;
import java.util.function.*;

record User(String id, String name) {}

interface SplitStrategy {
    Map<User, Long> split(long totalPaise, List<User> participants);        // must sum exactly to totalPaise
}

final class EqualSplit implements SplitStrategy {
    @Override public Map<User, Long> split(long total, List<User> ps) {
        Map<User, Long> out = new LinkedHashMap<>();
        long each = total / ps.size(), remainder = total % ps.size();
        for (int i = 0; i < ps.size(); i++) out.put(ps.get(i), each + (i < remainder ? 1 : 0));   // first `remainder` participants pay one paisa more
        return out;
    }
}

final class ExactSplit implements SplitStrategy {
    private final Map<User, Long> amounts;
    ExactSplit(Map<User, Long> amounts) { this.amounts = Map.copyOf(amounts); }
    @Override public Map<User, Long> split(long total, List<User> ps) {
        long sum = 0; for (User p : ps) sum += amounts.getOrDefault(p, 0L);
        if (sum != total) throw new IllegalArgumentException("exact amounts sum to " + sum + ", expected " + total);
        Map<User, Long> out = new LinkedHashMap<>(); for (User p : ps) out.put(p, amounts.getOrDefault(p, 0L));
        return out;
    }
}

final class PercentSplit implements SplitStrategy {
    private final Map<User, Integer> percents;                              // whole percents; basis points if finer
    PercentSplit(Map<User, Integer> percents) { this.percents = Map.copyOf(percents); }
    @Override public Map<User, Long> split(long total, List<User> ps) {
        int sum = 0; for (User p : ps) sum += percents.getOrDefault(p, 0);
        if (sum != 100) throw new IllegalArgumentException("percents sum to " + sum);
        Map<User, Long> out = new LinkedHashMap<>(); long allocated = 0;
        for (int i = 0; i < ps.size(); i++) {
            User p = ps.get(i);
            long share = i == ps.size() - 1 ? total - allocated : total * percents.getOrDefault(p, 0) / 100;   // last one absorbs rounding
            out.put(p, share); allocated += share;
        }
        return out;
    }
}

record Expense(String id, String groupId, User payer, long totalPaise, String description, Map<User, Long> owed, boolean settlement) {
    Expense { owed = Map.copyOf(owed); }
}
record Settlement(User from, User to, long paise) {}
record BalanceChanged(String groupId, Set<User> users) {}

final class Ledger {                                                        // one per group; the unit of consistency
    private final Map<User, Long> net = new HashMap<>();                     // positive: is owed; negative: owes
    private final List<Expense> history = new ArrayList<>();

    synchronized void apply(Expense e) {
        net.merge(e.payer(), e.totalPaise(), Long::sum);
        e.owed().forEach((u, paise) -> net.merge(u, -paise, Long::sum));
        history.add(e);
    }
    synchronized long balanceOf(User u) { return net.getOrDefault(u, 0L); }
    synchronized Map<User, Long> snapshot() { return new HashMap<>(net); }

    synchronized List<Settlement> suggestSettlements() {                     // greedy: largest debtor pays largest creditor
        PriorityQueue<Map.Entry<User, Long>> debtors = new PriorityQueue<>((a, b) -> Long.compare(a.getValue(), b.getValue()));      // most negative first
        PriorityQueue<Map.Entry<User, Long>> creditors = new PriorityQueue<>((a, b) -> Long.compare(b.getValue(), a.getValue()));    // most positive first
        for (var e : net.entrySet()) { if (e.getValue() < 0) debtors.add(Map.entry(e.getKey(), e.getValue())); else if (e.getValue() > 0) creditors.add(Map.entry(e.getKey(), e.getValue())); }
        List<Settlement> out = new ArrayList<>();
        while (!debtors.isEmpty() && !creditors.isEmpty()) {
            var d = debtors.poll(); var c = creditors.poll();
            long amount = Math.min(-d.getValue(), c.getValue());
            out.add(new Settlement(d.getKey(), c.getKey(), amount));
            long dLeft = d.getValue() + amount, cLeft = c.getValue() - amount;
            if (dLeft < 0) debtors.add(Map.entry(d.getKey(), dLeft));
            if (cLeft > 0) creditors.add(Map.entry(c.getKey(), cLeft));
        }
        return out;
    }
}

final class ExpenseService {
    private final Map<String, Ledger> ledgers = new java.util.concurrent.ConcurrentHashMap<>();
    private final List<Consumer<BalanceChanged>> listeners = new java.util.concurrent.CopyOnWriteArrayList<>();
    void subscribe(Consumer<BalanceChanged> l) { listeners.add(l); }

    Expense addExpense(String groupId, User payer, long total, String desc, SplitStrategy split, List<User> participants) {
        if (total <= 0) throw new IllegalArgumentException("amount");
        Map<User, Long> owed = split.split(total, participants);
        Expense e = new Expense(UUID.randomUUID().toString(), groupId, payer, total, desc, owed, false);
        ledgers.computeIfAbsent(groupId, g -> new Ledger()).apply(e);
        Set<User> affected = new HashSet<>(owed.keySet()); affected.add(payer);
        BalanceChanged event = new BalanceChanged(groupId, affected);
        for (Consumer<BalanceChanged> l : listeners) l.accept(event);        // after the ledger lock is released
        return e;
    }
    Expense settle(String groupId, User from, User to, long paise) {         // "from pays to": a settlement is an expense paid by `from` and owed entirely by `to`
        return addExpense(groupId, from, paise, "settlement", new ExactSplit(Map.of(to, paise)), List.of(to));
    }
    long balanceOf(String groupId, User u) { Ledger l = ledgers.get(groupId); return l == null ? 0 : l.balanceOf(u); }
    List<Settlement> suggestSettlements(String groupId) { Ledger l = ledgers.get(groupId); return l == null ? List.of() : l.suggestSettlements(); }
}

class Demo {
    static void run() {
        User a = new User("a", "Asha"), b = new User("b", "Bala"), c = new User("c", "Chitra");
        ExpenseService svc = new ExpenseService();
        svc.subscribe(ev -> System.out.println("changed: " + ev.users().size() + " users in " + ev.groupId()));
        svc.addExpense("trip", a, 10_000, "dinner", new EqualSplit(), List.of(a, b, c));          // 3334 / 3333 / 3333
        svc.addExpense("trip", b, 6_000, "cab", new PercentSplit(Map.of(a, 50, c, 50)), List.of(a, c));
        System.out.println(svc.balanceOf("trip", a) + " " + svc.balanceOf("trip", b) + " " + svc.balanceOf("trip", c));   // 3666 2667 -6333
        System.out.println(svc.suggestSettlements("trip"));   // [Settlement[from=c, to=a, 3666], Settlement[from=c, to=b, 2667]]
        svc.settle("trip", c, a, 3_666);
        System.out.println(svc.balanceOf("trip", c));          // -2667
    }
}
```

## Extensions & follow-ups

- **Pairwise view** ("A owes B 200"): keep a `Map<Pair, Long>` updated per expense alongside net balances, or derive from the suggestions; say the net ledger is the source of truth and the pairwise map a cache.
- **Multi-currency**: `Money(paise, currency)` on expenses; the ledger per currency; conversion is a separate concern.
- **Simplify debts toggle** (Splitwise's feature): pairwise versus greedy-minimal settlements — the `Settler` strategy.
- **Recurring expenses**: a scheduler creates expenses; nothing in the model changes.
- **Persistence**: expenses append-only; balances are a materialised view rebuilt from history — the event-sourcing shape.

> [!question] What changes if…
> …an expense must be *edited* (amount corrected)? (Append a reversing expense and a new one; the ledger stays append-only and auditable — never mutate a stored expense.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Net balances as the source of truth | O(1) update per participant; minimal settlements fall out | pairwise history must be derived or cached |
| Rounding by participant order | deterministic, testable, no lost paisa | the first participants pay a paisa more — document it |
| Append-only expenses | audit trail, corrections as data | balances must be recomputed or carefully maintained |
| Greedy settlement | minimal in practice, O(n log n) | not provably minimal in all cases (the exact problem is NP-hard); say so |

## Red flags to avoid

> [!warning] What loses points here
> - `double` amounts, or a split that returns 33.33 × 3 and loses a paisa.
> - Balances stored on the `User` (a user is in many groups).
> - Mutable `Expense` edited in place.
> - A `switch` on split type inside the service.
> - Settlement suggestions computed by pairwise netting only, with no mention of the minimal-transactions idea.

## Interview script

- **Minute 0–4**: "users, groups, expenses with a payer and a split; splits equal/exact/percent; balances and settle-up; single currency; payments out of scope."
- **Minute 5–14**: the data model first — `Expense` immutable with `owed` computed by a `SplitStrategy`, `Ledger` per group with net balances; justify Strategy (split kinds) and Observer (balance notifications); say why balances are per group, not per user.
- **Minute 15–19**: the API; ask about editing expenses and multi-currency.
- **Minute 20–24**: concurrency — "the ledger is the consistency unit; one lock per group; two groups in id order; events after the lock."
- **Minute 25–40**: code `EqualSplit` with the remainder rule, `Ledger.apply`, `suggestSettlements` with two heaps.
- **Minute 41–45**: corrections as reversing expenses, pairwise cache, "simplify debts" as a strategy.

## Related

### Patterns
- [[Strategy]] — splits, settlement · [[Observer]] — balance events

### Concurrency
- [[Concurrency in LLD Interviews]] — one lock per ledger · [[Deadlock, Livelock & Starvation]] — two groups in order

### Similar problems
- [[Design an ATM]] — money discipline (plan, debit, reverse)
- [[Design a Food Ordering System]] — orders with totals and offers
- [[Design BookMyShow]] — the other money-and-contention problem

### Framework
- [[45-Minute LLD Framework]] · [[Immutability & Value Objects]] · [[Equals, HashCode & Comparable]] — users as map keys

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `EqualSplit` and `suggestSettlements` from memory, then explain where the rounding paisa goes and why the greedy settlement is not always minimal.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Construct a case where the greedy settlement uses more transactions than the optimum.
- [ ] If the pairwise map is a cache of the net ledger, how do you keep it consistent under the group lock without doubling the work?
