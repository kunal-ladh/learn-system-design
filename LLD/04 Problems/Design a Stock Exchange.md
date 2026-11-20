---
title: Design a Stock Exchange
type: problem
category: Stretch
tier: stretch
week: 8
patterns: [Strategy, Observer]
tags: [problem, lld, stretch, order-book]
aliases: [Order book LLD, Matching engine design, Stock exchange LLD, Limit order book]
summary: "A per-symbol OrderBook keeps bids in a TreeMap descending by price and asks ascending, each price level a FIFO deque (price-time priority); submit matches an incoming order against the best opposite level while prices cross, fills at the resting order's price, records Trades, rests any limit remainder and cancels any market remainder; cancel removes by id; all mutation of one book is serialised (a monitor here, a single sequencer thread per symbol in real engines) and trade events fan out to observers — the stretch is getting price-time priority and partial fills exactly right in 25 minutes."
related: ["[[Strategy]]", "[[Observer]]", "[[Thread-Safe Class Design]]", "[[Blocking Queues & Producer-Consumer]]", "[[Design a Pub-Sub System]]", "[[Design Splitwise]]", "[[Design a Rate Limiter]]"]
priority: medium
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design a Stock Exchange

> [!abstract] In one sentence
> `OrderBook.submit(order)` loops while the order has quantity left and the best opposite price crosses it, filling against the head of that price level's deque at the *resting* price, popping filled orders and empty levels, emitting a `Trade` per fill; a limit remainder joins the back of its own price level, a market remainder is cancelled; every mutation of a symbol's book happens on one lock (or one thread), which is what makes the whole thing correct without any finer-grained cleverness.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A buy limit for 12 shares at 101 arrives when the asks are 10 @ 100 and 5 @ 101. List the trades, their prices, and what is left on the book.

## Requirements

**Functional**

1. Limit orders (price + quantity) and market orders (quantity) on both sides, per symbol.
2. Matching by price-time priority: best price first, earliest order first at the same price; trades execute at the resting order's price.
3. Partial fills; a limit remainder rests on the book; a market remainder is cancelled (no liquidity).
4. Cancel an open order by id; query best bid/ask and depth.
5. Trade and order-status events for participants, market data and the ledger.
6. Order validation (tick size, lot size, self-trade prevention), stop orders, auctions: extensions.

**Non-functional**: O(log levels) to find the best price, O(1) per fill; deterministic sequencing per symbol; no lost or duplicated trades; symbols independent so they scale across cores.

**Out of scope, say it out loud**: settlement and clearing, risk checks, market data distribution protocol, persistence beyond an event log.

## Clarifying questions

| Ask | Assume |
|---|---|
| Trade price when prices cross? | The resting order's price (price improvement goes to the taker). |
| Market order with no liquidity? | Cancel the remainder; never rest a market order. |
| Time priority within a level? | FIFO by arrival sequence. |
| One book per symbol? | Yes; books never interact. |
| Order ids? | Assigned by the exchange, globally unique. |
| Prices? | Integers in minor units (paise); quantities integers. |

## Entities & relationships

Nouns: *exchange, symbol, order book, order, side, price level, trade, fill, participant, sequence, market data*. Verbs: *submit, match, fill, rest, cancel, publish*.

`Order` is an entity (id, side, type, price, quantity, remaining, status, seq). `OrderBook` owns two `TreeMap<Long, ArrayDeque<Order>>` (bids descending, asks ascending), an id index and listeners. `Trade` is a value. `Exchange` maps symbols to books and assigns ids/sequence numbers.

## Class diagram

```mermaid
classDiagram
    class Exchange {
        -books: Map~String, OrderBook~
        -seq: AtomicLong
        +submit(symbol, side, type, price, qty) Order
        +cancel(symbol, orderId) boolean
        +subscribe(listener)
    }
    class OrderBook {
        -symbol: String
        -bids: TreeMap~Long, ArrayDeque~
        -asks: TreeMap~Long, ArrayDeque~
        -byId: Map~String, Order~
        +submit(order) List~Trade~
        +cancel(orderId) boolean
        +bestBid() Long
        +bestAsk() Long
    }
    class Order {
        -id: String
        -side: Side
        -type: OrderType
        -priceMinor: long
        -quantity: long
        -remaining: long
        -status: OrderStatus
    }
    class Trade {
        <<record>>
        +buyOrderId: String
        +sellOrderId: String
        +priceMinor: long
        +quantity: long
    }
    class Side {
        <<enumeration>>
        BUY
        SELL
    }
    class OrderType {
        <<enumeration>>
        LIMIT
        MARKET
    }
    Exchange "1" o-- "*" OrderBook
    OrderBook "1" o-- "*" Order
    OrderBook ..> Trade : emits
    Order --> Side
    Order --> OrderType
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Stock Exchange — Class diagram.excalidraw]]
> [[Design a Stock Exchange — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] — the crossing rule per order type (`LIMIT` crosses when the price allows, `MARKET` always) and, later, validation rules (tick size, self-trade prevention) as pluggable checks. A `switch` on type in three places is the smell.
- [[Observer]] — trades and status changes fan out to participants, market data and the ledger.
- The real pattern here is a **data structure**: sorted levels + FIFO per level. Name it and own it.
- Not used: Command (orders are data; cancel is a domain operation), State beyond a status enum, Singleton.

## Key flows

```mermaid
sequenceDiagram
    participant T as Trader
    participant B as OrderBook (one lock)
    participant A as Asks 10 at 100, 5 at 101
    participant L as Listeners
    T->>B: submit(BUY LIMIT 12 at 101)
    B->>A: best ask 100 crosses 101? yes
    B->>L: Trade 10 at 100 (resting price)
    B->>A: pop filled ask, level 100 empty, remove
    B->>A: best ask 101 crosses 101? yes
    B->>L: Trade 2 at 101
    B->>A: ask 101 now 3 remaining
    B-->>T: order FILLED, 2 trades
```

## API

```java
// snippet
interface ExchangeApi {
    Order submit(String symbol, Side side, OrderType type, long priceMinor, long quantity);   // returns the order with its fills applied
    boolean cancel(String symbol, String orderId);                                          // false if filled or unknown
    Long bestBid(String symbol);
    Long bestAsk(String symbol);
    List<Trade> tradesSince(String symbol, long sequence);                                  // for late consumers
    void subscribe(Consumer<Trade> listener);
}
```

## Concurrency

Each symbol's book is mutated by **exactly one thread at a time** — in the interview a `synchronized` book; in a real engine a single sequencer thread per symbol consuming a queue of commands (the LMAX / Disruptor shape), which gives determinism and no locks at all ([[Blocking Queues & Producer-Consumer]]). Symbols are independent, so throughput scales by sharding symbols across cores. Reads of top-of-book for market data come from a snapshot the matching thread publishes (a volatile reference to an immutable `TopOfBook`) rather than from the live maps. Trades are emitted after the book mutation completes; listeners must be fast or hand off to a queue. Say: locked/serialised (the book), immutable (`Trade`, snapshots), confined (the book's maps to the matching thread).

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;

enum Side { BUY, SELL }
enum OrderType { LIMIT, MARKET }
enum OrderStatus { OPEN, PARTIAL, FILLED, CANCELLED }
record Trade(String buyOrderId, String sellOrderId, long priceMinor, long quantity) {}

final class Order {
    final String id; final Side side; final OrderType type; final long priceMinor, quantity;
    long remaining; OrderStatus status = OrderStatus.OPEN;
    Order(String id, Side side, OrderType type, long priceMinor, long quantity) { this.id = id; this.side = side; this.type = type; this.priceMinor = priceMinor; this.quantity = quantity; this.remaining = quantity; }
    boolean crosses(long restingPrice) { return type == OrderType.MARKET || (side == Side.BUY ? priceMinor >= restingPrice : priceMinor <= restingPrice); }
    @Override public String toString() { return id + ":" + status + ":" + remaining; }
}

final class OrderBook {
    final String symbol;
    private final TreeMap<Long, ArrayDeque<Order>> bids = new TreeMap<>(Comparator.reverseOrder());   // best bid first
    private final TreeMap<Long, ArrayDeque<Order>> asks = new TreeMap<>();                              // best ask first
    private final Map<String, Order> byId = new HashMap<>();
    private final List<Consumer<Trade>> listeners = new CopyOnWriteArrayList<>();
    OrderBook(String symbol) { this.symbol = symbol; }
    void subscribe(Consumer<Trade> l) { listeners.add(l); }

    synchronized List<Trade> submit(Order o) {                                   // one thread mutates a book at a time
        TreeMap<Long, ArrayDeque<Order>> opposite = o.side == Side.BUY ? asks : bids;
        List<Trade> trades = new ArrayList<>();
        while (o.remaining > 0 && !opposite.isEmpty() && o.crosses(opposite.firstKey())) {
            Map.Entry<Long, ArrayDeque<Order>> level = opposite.firstEntry();
            Order resting = level.getValue().peekFirst();
            long qty = Math.min(o.remaining, resting.remaining);
            Trade t = o.side == Side.BUY ? new Trade(o.id, resting.id, level.getKey(), qty) : new Trade(resting.id, o.id, level.getKey(), qty);   // resting price
            fill(o, qty); fill(resting, qty); trades.add(t);
            if (resting.remaining == 0) { level.getValue().pollFirst(); byId.remove(resting.id); }
            if (level.getValue().isEmpty()) opposite.pollFirstEntry();
        }
        if (o.remaining > 0) {
            if (o.type == OrderType.LIMIT) { (o.side == Side.BUY ? bids : asks).computeIfAbsent(o.priceMinor, k -> new ArrayDeque<>()).addLast(o); byId.put(o.id, o); }   // rest at the back of its level
            else o.status = OrderStatus.CANCELLED;                                // market remainder: no liquidity
        }
        for (Trade t : trades) for (Consumer<Trade> l : listeners) l.accept(t);
        return trades;
    }
    private static void fill(Order o, long qty) { o.remaining -= qty; o.status = o.remaining == 0 ? OrderStatus.FILLED : OrderStatus.PARTIAL; }

    synchronized boolean cancel(String id) {
        Order o = byId.remove(id);
        if (o == null) return false;
        TreeMap<Long, ArrayDeque<Order>> side = o.side == Side.BUY ? bids : asks;
        ArrayDeque<Order> level = side.get(o.priceMinor);
        level.remove(o); if (level.isEmpty()) side.remove(o.priceMinor);
        o.status = OrderStatus.CANCELLED; return true;
    }
    synchronized Long bestBid() { return bids.isEmpty() ? null : bids.firstKey(); }
    synchronized Long bestAsk() { return asks.isEmpty() ? null : asks.firstKey(); }
}

final class Exchange {
    private final Map<String, OrderBook> books = new ConcurrentHashMap<>();
    private final AtomicLong seq = new AtomicLong();
    private final List<Consumer<Trade>> listeners = new CopyOnWriteArrayList<>();
    OrderBook book(String symbol) { return books.computeIfAbsent(symbol, s -> { OrderBook b = new OrderBook(s); b.subscribe(t -> listeners.forEach(l -> l.accept(t))); return b; }); }
    Order submit(String symbol, Side side, OrderType type, long priceMinor, long quantity) {
        Order o = new Order("O" + seq.incrementAndGet(), side, type, priceMinor, quantity);
        book(symbol).submit(o); return o;
    }
    boolean cancel(String symbol, String id) { return book(symbol).cancel(id); }
    void subscribe(Consumer<Trade> l) { listeners.add(l); }
}

class Demo {
    static void run() {
        Exchange x = new Exchange(); List<Trade> trades = new ArrayList<>(); x.subscribe(trades::add);
        x.submit("INFY", Side.SELL, OrderType.LIMIT, 100, 10);                  // O1: ask 10 @ 100
        x.submit("INFY", Side.SELL, OrderType.LIMIT, 101, 5);                   // O2: ask 5 @ 101
        Order buy = x.submit("INFY", Side.BUY, OrderType.LIMIT, 101, 12);       // O3: fills 10 @ 100, 2 @ 101 (resting prices)
        Order mkt = x.submit("INFY", Side.SELL, OrderType.MARKET, 0, 5);        // O4: no bids -> cancelled
        Order rest = x.submit("INFY", Side.BUY, OrderType.LIMIT, 99, 4);        // O5: rests
        x.submit("INFY", Side.SELL, OrderType.MARKET, 0, 2);                    // O6: 2 @ 99 against O5
        System.out.println(trades);                                               // three trades: O3 x O1 10 @ 100, O3 x O2 2 @ 101, O5 x O6 2 @ 99
        System.out.println(buy + " " + mkt + " " + rest + " bid=" + x.book("INFY").bestBid() + " ask=" + x.book("INFY").bestAsk() + " cancel=" + x.cancel("INFY", rest.id));   // O3:FILLED:0 O4:CANCELLED:5 O5:PARTIAL:2 bid=99 ask=101 cancel=true
    }
}
```

## Extensions & follow-ups

- **Sequencer thread per symbol**: replace `synchronized` with a single-consumer queue of commands; the matching thread owns the maps outright and publishes immutable snapshots — deterministic replay from the command log.
- **Self-trade prevention**: skip or cancel when the resting order's participant equals the taker's — a strategy with three policies (cancel newest, cancel oldest, decrement both).
- **Stop and stop-limit orders**: parked in a separate structure keyed by trigger price; promoted to market/limit orders when the last trade price crosses.
- **Opening auction**: collect orders, compute the price that maximises matched volume, then switch to continuous matching.
- **Market data**: level-2 depth snapshots as immutable arrays; incremental updates as events.
- **Fast levels**: an array of levels indexed by `(price − minPrice) / tick` instead of a `TreeMap` when the price range is bounded.

> [!question] What changes if…
> …iceberg orders (show 100, hide 900) are required? (The resting order has `visible` and `hidden` quantity; when `visible` fills, replenish from `hidden` and move to the *back* of the level — time priority is lost by design.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| `TreeMap` of FIFO levels | price-time priority with standard collections | O(log levels) best-price lookup; arrays are O(1) |
| One lock (or thread) per book | obviously correct, deterministic | no parallelism within a symbol (none is wanted) |
| Fill at resting price | standard market behaviour, taker gets improvement | explain it; candidates often fill at the taker's price |
| Cancel by id via a map | O(1) locate plus O(level) removal | a `LinkedHashMap` per level or node links make it O(1) |

## Red flags to avoid

> [!warning] What loses points here
> - A single `List<Order>` scanned for the best price on every submit.
> - Filling at the incoming order's price.
> - Resting a market order, or leaving a filled order on the book.
> - Emitting trades before the book is consistent.
> - Fine-grained locks inside one book — complexity for no benefit.
> - `double` prices.

## Interview script

- **Minute 0–4**: "Limit and market orders; price-time priority; trades at resting price; partial fills; limit remainders rest, market remainders cancel; cancel by id; per-symbol books; events."
- **Minute 5–14**: nouns; `OrderBook` with two `TreeMap`s of deques; `Order` with remaining/status; `Trade`; `Exchange`; justify Strategy (crossing rule, validation) and Observer; name the data structure.
- **Minute 15–19**: the API; ask about trade price and market remainders.
- **Minute 20–24**: concurrency — "one lock or one sequencer thread per symbol; immutable snapshots for readers; symbols shard across cores."
- **Minute 25–40**: code `submit` with the matching loop, `cancel`, the demo trace.
- **Minute 41–45**: sequencer and replay, self-trade prevention, stop orders, auctions, array levels.

## Related

### Patterns
- [[Strategy]] — crossing and validation rules · [[Observer]] — trade events

### Concurrency
- [[Thread-Safe Class Design]] — one monitor per aggregate · [[Blocking Queues & Producer-Consumer]] — the sequencer shape

### Similar problems
- [[Design a Pub-Sub System]] — how trades reach consumers
- [[Design Splitwise]] — integer money and exact accounting
- [[Design a Rate Limiter]] — the other "one data structure done right" problem

### Framework
- [[45-Minute LLD Framework]] · [[Java Idioms for LLD]] — `TreeMap` with a reversed comparator, `computeIfAbsent` with deques

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write the matching loop from memory, then trace a buy limit 12 @ 101 against asks 10 @ 100 and 5 @ 101.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] How does a single-threaded sequencer per symbol achieve millions of orders per second without locks — what does the queue look like?
- [ ] With self-trade prevention, which order is cancelled, and why do exchanges offer three different answers?
