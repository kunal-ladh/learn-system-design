---
title: Design Snake and Ladder
type: problem
category: Games
tier: core
week: 3
patterns: [Factory Method, Command, Observer, Strategy]
tags: [problem, lld, games]
aliases: [Snakes and Ladders LLD, Snake & Ladder design]
summary: "A board of numbered cells with jumps (snakes down, ladders up) stored as a map from cell to cell, players taking turns rolling an injected dice, a Turn as a Command recorded in history, a GameEvent stream for observers (UI, stats), and a Factory that builds boards from configuration — the step up from tic-tac-toe where randomness must be injectable for tests and the board is data, not a grid."
related: ["[[Factory Method]]", "[[Command]]", "[[Observer]]", "[[Strategy]]", "[[Design Tic Tac Toe]]", "[[Design Chess]]", "[[Java Idioms for LLD]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design Snake and Ladder

> [!abstract] In one sentence
> The board is a `Map<Integer, Integer>` of jumps over `size` cells (a snake is a jump down, a ladder a jump up — the same type), the dice is an injected `IntSupplier` so tests are deterministic, each turn is a `Turn` command that rolls, moves, resolves one jump and is appended to history, and the game publishes `GameEvent`s so a console, a stats collector or a replay can watch without the loop knowing them.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A player on 97 rolls a 5 on a 100-cell board. Does the player move, bounce, or stay — and who decides, the board or the game? Then: a ladder's top is the head of a snake; do you resolve one jump or chain them, and how do you prevent an infinite chain?

## Requirements

**Functional**

1. A board of `size` cells (default 100) with snakes (head → tail, down) and ladders (bottom → top, up); no two jumps start on the same cell; no jump starts or ends on the last cell.
2. 2–N players take turns rolling one die (1–6); a player moves by the roll, then resolves a jump if they land on one.
3. Exact landing on the last cell wins; overshooting means no move that turn (configurable).
4. The game announces each turn (roll, from, to, jump taken) and the winner.
5. Boards come from configuration (size, jumps) or a random generator with validity rules.
6. History of turns for replay.

**Non-functional**: O(1) move resolution; deterministic under test (injected dice); the board immutable after creation.

**Out of scope**: UI, networking, persistence beyond the turn list, multiple dice/variants (say they are a `DiceStrategy`).

## Clarifying questions

| Ask | Assume |
|---|---|
| Exact landing required to win? | Yes; overshoot = stay. Make it a rule object so "overshoot bounces back" is a swap. |
| Can jumps chain (ladder top on a snake head)? | Forbid at board creation; resolve exactly one jump per turn. |
| Extra turn on a six? | No by default; it is a `TurnRule` extension. |
| Number of players? | 2–4; list-based, no limit baked in. |
| Dice: one die, fair? | One die; injectable for tests. |
| Does the board start at cell 1 or 0 (off-board)? | Players start off-board at 0; cell 1 is the first square. |

## Entities & relationships

Nouns: *board, cell, snake, ladder, jump, player, piece/position, dice, turn, game, winner*. Verbs: *roll, move, climb, slide, win, announce*.

`Board` *has* `size` and a map of `Jump`s (a snake and a ladder are one record `Jump(from, to)`; direction is derived). `Player` has a name; the *position* is game state, kept in the `Game` (map player → cell) rather than on the player (a player can be in several games). `Dice` is an `IntSupplier`. `Turn` is a value produced by playing (who, roll, from, to, jump) — the Command's record. `Game` orchestrates and publishes `GameEvent`s. `BoardFactory` builds boards from a spec or randomly with the validity rules.

## Class diagram

```mermaid
classDiagram
    class Board {
        <<record>>
        +size: int
        +jumps: Map~Integer,Integer~
        +resolve(cell) int
    }
    class BoardFactory {
        +standard() Board
        +random(size, snakes, ladders, seed) Board
    }
    class Dice {
        <<interface>>
        +roll() int
    }
    class Player {
        <<record>>
        +name: String
    }
    class Turn {
        <<record>>
        +player: Player
        +roll: int
        +from: int
        +to: int
    }
    class GameEvent {
        <<sealed interface>>
    }
    class Game {
        -board: Board
        -positions: Map~Player,Integer~
        -history: List~Turn~
        -listeners: List~Consumer~
        +playTurn() Turn
        +playUntilWinner() Player
    }
    BoardFactory ..> Board : creates
    Game --> Board
    Game ..> Dice : rolls
    Game "1" o-- "2..*" Player
    Game ..> Turn : records
    Game ..> GameEvent : publishes
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design Snake and Ladder — Class diagram.excalidraw]]
> [[Design Snake and Ladder — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Factory Method]] for **boards** — the smell is board construction logic (validity rules, random placement) sitting in the game or in `main`; `BoardFactory.standard()` / `random(...)` is the one place that knows the rules.
- [[Command]] (light) for **turns** — each turn is recorded as a `Turn` value with everything needed to replay; undo is possible by rebuilding positions from history. The command's `execute` is `Game.playTurn`; we keep the data, not an object per turn with `undo()`, because turns are never reversed in play.
- [[Observer]] for **events** — console output, statistics and a replay recorder subscribe to `GameEvent`s; the game loop never prints.
- [[Strategy]] (as an interface) for the **dice** and the **overshoot rule** — the two things the interviewer varies ("two dice", "bounce back").
- Not used: State (the game is `IN_PROGRESS` or `FINISHED`; a boolean plus a winner), Singleton for the board.

## Key flows

```mermaid
sequenceDiagram
    participant G as Game
    participant D as Dice
    participant B as Board
    participant L as Listeners
    G->>D: roll()
    D-->>G: 4
    G->>G: from = 23, target = 27
    G->>B: resolve(27)
    B-->>G: 27 is a ladder bottom -> 56
    G->>G: positions[player] = 56, history += Turn
    G->>L: Moved(player, 4, 23, 56, ladder)
    G->>G: 56 == size? no -> next player
```

## API

```java
// snippet
interface SnakeAndLadder {
    Turn playTurn();                      // current player rolls and moves; returns the turn record
    Player playUntilWinner();             // loops playTurn until someone wins
    Optional<Player> winner();
    int positionOf(Player p);
    void subscribe(Consumer<GameEvent> listener);
    List<Turn> history();
}
```

## Concurrency

Turn-based and sequential: no two players move at once by the rules, so a game is driven by one thread (or guarded by one lock when exposed as a service). Many games run independently in a `ConcurrentHashMap<GameId, Game>`. The one real concurrency point is **listeners**: if a listener is slow (writes to a socket), deliver events asynchronously through a queue so the loop is not blocked, and copy the listener list before iterating so a listener can unsubscribe during delivery ([[Observer]]). Say: immutable (`Board`, `Turn`, events), atomic (nothing needed), locked (the game, if remote).

## Java implementation

```java
import java.util.*;
import java.util.function.*;

record Board(int size, Map<Integer, Integer> jumps) {                     // immutable: a map copy and validity rules at creation
    Board {
        if (size < 10) throw new IllegalArgumentException("size");
        jumps = Map.copyOf(jumps);
        for (var e : jumps.entrySet()) {
            int from = e.getKey(), to = e.getValue();
            if (from == to || from <= 1 || from >= size || to < 1 || to > size) throw new IllegalArgumentException("bad jump " + from + "->" + to);
            if (jumps.containsKey(to)) throw new IllegalArgumentException("chained jump at " + to);   // no chains: exactly one jump per turn
        }
    }
    int resolve(int cell) { return jumps.getOrDefault(cell, cell); }       // O(1): a snake is a jump down, a ladder a jump up
}

final class BoardFactory {                                                   // the one place that knows how boards are built
    static Board standard() {
        return new Board(100, Map.of(16, 6, 47, 26, 49, 11, 56, 53, 62, 19, 64, 60, 87, 24, 93, 73, 95, 75, 4, 25));
    }
    static Board random(int size, int snakes, int ladders, long seed) {
        Random rnd = new Random(seed);
        Map<Integer, Integer> jumps = new HashMap<>();
        Set<Integer> used = new HashSet<>();
        for (int i = 0; i < snakes + ladders; i++) {
            boolean ladder = i >= snakes;
            int from, to;
            do {
                from = 2 + rnd.nextInt(size - 2);                                 // never the first or last cell
                to = 2 + rnd.nextInt(size - 2);
            } while (from == to || (ladder ? to < from : to > from) || used.contains(from) || used.contains(to));
            jumps.put(from, to); used.add(from); used.add(to);                   // endpoints unique: no chains possible
        }
        return new Board(size, jumps);
    }
}

record Player(String name) {}
record Turn(Player player, int roll, int from, int to, boolean jumped) {}

sealed interface GameEvent permits GameEvent.Moved, GameEvent.Won {
    record Moved(Turn turn) implements GameEvent {}
    record Won(Player player, int turns) implements GameEvent {}
}

interface OvershootRule { int target(int from, int roll, int size); }       // the rule the interviewer changes

final class Rules {
    static final OvershootRule STAY = (from, roll, size) -> from + roll > size ? from : from + roll;
    static final OvershootRule BOUNCE = (from, roll, size) -> from + roll > size ? size - (from + roll - size) : from + roll;
}

final class Game {
    private final Board board;
    private final List<Player> players;
    private final IntSupplier dice;                                          // injected: tests pass () -> 6
    private final OvershootRule overshoot;
    private final Map<Player, Integer> positions = new HashMap<>();          // position is game state, not player state
    private final List<Turn> history = new ArrayList<>();
    private final List<Consumer<GameEvent>> listeners = new ArrayList<>();
    private int turn = 0;
    private Player winner;

    Game(Board board, List<Player> players, IntSupplier dice, OvershootRule overshoot) {
        if (players.size() < 2) throw new IllegalArgumentException("players");
        this.board = board; this.players = List.copyOf(players); this.dice = dice; this.overshoot = overshoot;
        for (Player p : players) positions.put(p, 0);                          // off-board start
    }

    void subscribe(Consumer<GameEvent> l) { listeners.add(l); }

    Turn playTurn() {
        if (winner != null) throw new IllegalStateException("finished");
        Player p = players.get(turn);
        int roll = dice.getAsInt();
        int from = positions.get(p);
        int target = overshoot.target(from, roll, board.size());
        int to = board.resolve(target);                                        // exactly one jump
        positions.put(p, to);
        Turn t = new Turn(p, roll, from, to, to != target);
        history.add(t);
        publish(new GameEvent.Moved(t));
        if (to == board.size()) { winner = p; publish(new GameEvent.Won(p, history.size())); }
        else turn = (turn + 1) % players.size();
        return t;
    }

    Player playUntilWinner() { while (winner == null) playTurn(); return winner; }
    Optional<Player> winner() { return Optional.ofNullable(winner); }
    int positionOf(Player p) { return positions.get(p); }
    List<Turn> history() { return List.copyOf(history); }
    private void publish(GameEvent e) { for (Consumer<GameEvent> l : List.copyOf(listeners)) l.accept(e); }   // copy: listeners may unsubscribe
}

class Demo {
    static void run() {
        Random rnd = new Random(42);
        Game g = new Game(BoardFactory.standard(), List.of(new Player("Kunal"), new Player("Bot")), () -> 1 + rnd.nextInt(6), Rules.STAY);
        g.subscribe(e -> { if (e instanceof GameEvent.Won w) System.out.println(w.player().name() + " won after " + w.turns() + " turns"); });
        g.playUntilWinner();

        Game fixed = new Game(BoardFactory.standard(), List.of(new Player("A"), new Player("B")), () -> 4, Rules.BOUNCE);   // deterministic dice for a test
        fixed.playTurn(); fixed.playTurn();
        System.out.println(fixed.history());    // A: 0->4 then the ladder 4->25 (jumped=true); B: 0->4->25
    }
}
```

## Extensions & follow-ups

- **Two dice / special dice**: the `IntSupplier` becomes `() -> d1.getAsInt() + d2.getAsInt()`; a "crooked dice" that only rolls even numbers is another supplier.
- **Extra turn on six**: a `TurnRule` that decides the next player index given the turn — one more strategy, the loop unchanged.
- **Ladders and snakes with behaviour** (a snake that sends you to start): `Jump` gets a `Function<Integer, Integer>` or a small hierarchy; the board still resolves one jump.
- **Undo a turn**: positions rebuilt from `history` minus the last turn — the Command record pays off.
- **Networked play**: the game behind a lock, events over a socket from an async listener.

> [!question] What changes if…
> …jumps may chain (ladder top on a snake head)? (Resolve in a loop with a visited set, or forbid at creation; say which and why — forbidding keeps `resolve` O(1) and the board validity rule explicit.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Jumps as a map, snakes and ladders the same type | O(1) resolve, trivial board data | a `Snake` and `Ladder` class pair the interviewer may expect — explain they differ only in direction |
| Positions in the game, not on the player | players reusable across games; immutable `Player` | one map lookup per move |
| Injected dice | deterministic tests | one more constructor argument |
| Events for output | loop testable without a console | listener failure handling needed |

## Red flags to avoid

> [!warning] What loses points here
> - `new Random()` inside `playTurn` — untestable; the first thing a good interviewer asks about.
> - A 10×10 grid of `Cell` objects for a board whose only structure is "cell number → jump".
> - `Snake extends Jump`, `Ladder extends Jump` with no behaviour difference.
> - Printing inside the game loop.
> - No validation of boards (a jump chain or a jump from cell 100).

## Interview script

- **Minute 0–3**: "100 cells, snakes and ladders as jumps, one die, exact landing to win, 2–4 players, deterministic for tests, UI out."
- **Minute 4–10**: nouns; `Board` as a value with a jump map; `Player` immutable, positions in the game; `Turn` records; justify the dice as an injected supplier and the overshoot rule as a strategy.
- **Minute 11–14**: API — `playTurn()` returning a `Turn`, `subscribe(listener)`, `history()`.
- **Minute 15–18**: concurrency — "turn-based; one lock per game if remote; listeners delivered off-thread if slow."
- **Minute 19–35**: code `Board` validation, `resolve`, `playTurn`; narrate why a chain is forbidden at creation.
- **Minute 36–40**: extensions — two dice, extra turn, undo from history, random board generation rules.

## Related

### Patterns
- [[Factory Method]] — boards · [[Command]] — turns as records · [[Observer]] — events · [[Strategy]] — dice, overshoot

### Concurrency
- [[Concurrency in LLD Interviews]] — the "one lock per game" answer

### Similar problems
- [[Design Tic Tac Toe]] — the smaller loop
- [[Design Chess]] — the bigger one

### Framework
- [[45-Minute LLD Framework]] · [[Java Idioms for LLD]] — injected `Clock`/`Supplier`

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `Board`'s validation and `playTurn` from memory; then explain where the overshoot rule lives and why.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] If snakes and ladders must be separate types for the interviewer's comfort, what is the smallest honest difference you would give them?
- [ ] How would you make `random(...)` generate only "fair" boards (no snake from 99)?
