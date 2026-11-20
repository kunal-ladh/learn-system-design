---
title: Design Tic Tac Toe
type: problem
category: Games
tier: core
week: 2
patterns: [Strategy, State]
tags: [problem, lld, games]
aliases: [Tic Tac Toe LLD, Noughts and Crosses design]
summary: "The warm-up game problem: an N×N board as a value, players with symbols, a Move value validated by the board, a win-check Strategy that runs in O(N) per move using row/column/diagonal counters instead of rescanning, and a game State (in progress, won, draw) that refuses moves once finished — small enough to finish in one sitting and shaped to grow into Chess."
related: ["[[Strategy]]", "[[State]]", "[[Template Method]]", "[[Immutability & Value Objects]]", "[[Design Snake and Ladder]]", "[[Design Chess]]", "[[Design a Vending Machine]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design Tic Tac Toe

> [!abstract] In one sentence
> A `Game` holds an immutable `Board` snapshot, two `Player`s and a `GameStatus`; each `Move` is validated by the board, applied to produce a new board, and checked by a `WinStrategy` that keeps per-row, per-column and diagonal counters so a win is detected in O(N) — the design is tiny on purpose, so every pattern in it must be justified by the N×N and "more players / AI later" requirements rather than by habit.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> After every move, do you rescan the whole board for a line (O(N²)) or can you know in O(1) whether *this* move completed a line? What state do you keep per player to make it O(1), and where does that state live — in the board, the player, or the win checker?

## Requirements

**Functional**

1. An N×N board (default 3); two players with distinct symbols, alternating turns.
2. A move places the current player's symbol on an empty cell; invalid moves (occupied, out of range, wrong player, game over) are rejected with a reason.
3. The game detects a win (N in a row, column or diagonal) and a draw (board full, no win).
4. The board and status can be printed/inspected at any time.
5. Players can be human now; a computer player later must plug in without changing the game.
6. A move history is kept (for replay, undo later).

**Non-functional**: win detection in O(N) or better per move; the board is a value (no hidden mutation between moves); clear separation so Chess can reuse the shape.

**Out of scope, say it out loud**: UI, networking, matchmaking, persistence, AI strategy itself (only its seam).

## Clarifying questions

| Ask | Assume |
|---|---|
| Fixed 3×3 or N×N? | N×N, N ≥ 3; win = N in a line. |
| Exactly two players? | Two now; keep `List<Player>` so three symbols on a bigger board is additive. |
| Who validates a move: the game, the board, or the player? | The board validates geometry/occupancy; the game validates turn and status. |
| Undo required? | Not now; keep history so undo is a stack pop later. |
| Draw rule? | Board full with no winner. |
| Concurrency? | One game is single-threaded; many games in a service are independent — one lock per game if exposed over HTTP. |

## Entities & relationships

Nouns: *game, board, cell, player, symbol, move, status, winner*. Verbs: *play, validate, check win, check draw, print*.

`Game` *has* a `Board` (value, replaced on every move), *has* players, *has* a status and a history. `Board` *is* an immutable grid of `Symbol`s (an enum: `X`, `O`, `EMPTY`). `Move` is a value (`row, col, symbol`). `WinStrategy` is the seam: given the board and the last move, says whether that move won. `Player` is a record with a symbol and a `MoveProvider` (human input, AI later) — the second seam. `GameStatus` is an enum with three values; it only becomes [[State]] objects if statuses gain behaviour.

## Class diagram

```mermaid
classDiagram
    class WinStrategy {
        <<interface>>
        +isWin(board, move) boolean
    }
    class CounterWinStrategy {
        -rows: int[][]
        -cols: int[][]
        -diag: int[]
        -anti: int[]
    }
    class Board {
        <<record>>
        +n: int
        +cells: Symbol[][]
        +at(row, col) Symbol
        +with(move) Board
        +isFull() boolean
    }
    class Move {
        <<record>>
        +row: int
        +col: int
        +symbol: Symbol
    }
    class Player {
        <<record>>
        +name: String
        +symbol: Symbol
    }
    class Game {
        -board: Board
        -players: List~Player~
        -turn: int
        -status: GameStatus
        -history: Deque~Move~
        +play(row, col) MoveResult
    }
    class GameStatus {
        <<enumeration>>
        IN_PROGRESS
        WON
        DRAW
    }
    WinStrategy <|.. CounterWinStrategy
    Game --> Board
    Game "1" o-- "2" Player
    Game ..> WinStrategy : uses
    Game --> GameStatus
    Board ..> Move : applies
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design Tic Tac Toe — Class diagram.excalidraw]]
> [[Design Tic Tac Toe — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] for the **win check** — the smell is a win-detection method that grows with board size and variants (N in a row, "four in a row anywhere", gomoku). `CounterWinStrategy` today; a brute-force `ScanWinStrategy` in tests to cross-check it.
- [[Strategy]] (as a functional interface) for **move provision** — `MoveProvider` returns the next move for a player; a human provider reads input, an AI provider computes. The game loop never changes.
- [[State]] as an **enum** — `IN_PROGRESS`/`WON`/`DRAW` with the one rule "no moves after the end"; promoted to classes only if statuses need behaviour (timers, rematch offers).
- Deliberately not used: Factory for players (two records), Observer for the display (print on demand), Command for moves (history is a `Deque<Move>`; undo later is one pop plus a board rebuild).

## Key flows

```mermaid
sequenceDiagram
    participant C as Caller
    participant G as Game
    participant B as Board
    participant W as WinStrategy
    C->>G: play(1, 1)
    G->>G: status == IN_PROGRESS? turn player = X
    G->>B: validate(move): in range, empty
    B-->>G: ok
    G->>B: with(move)
    B-->>G: new Board
    G->>W: isWin(newBoard, move)
    W-->>G: false
    G->>G: full? no -> next turn
    G-->>C: MoveResult.Continue(nextPlayer)
```

## API

```java
// snippet
interface TicTacToe {
    MoveResult play(int row, int col);          // the current player's move; result is Continue, Won(player), Draw, or Invalid(reason)
    Board board();                              // snapshot
    GameStatus status();
    Player currentPlayer();
}
```

## Concurrency

A single game is turn-based: moves are inherently sequential, so inside one `Game` there is nothing to protect *if* only one thread drives it. Exposed as a service (`POST /games/{id}/moves`), two requests for the same game can race on `play`: guard the game with one lock (`synchronized play`) or an `AtomicReference<GameSnapshot>` with CAS on an immutable snapshot (board + turn + status) — a lost CAS means "not your turn / stale board", which is the right answer for a double-submitted move. Games are independent: a `ConcurrentHashMap<GameId, Game>`. Say: immutable (`Board`, `Move`), atomic (snapshot CAS per game), locked (nothing across games).

## Java implementation

```java
import java.util.*;

enum Symbol { X, O, EMPTY }
enum GameStatus { IN_PROGRESS, WON, DRAW }

record Move(int row, int col, Symbol symbol) {}
record Player(String name, Symbol symbol) {}

record Board(int n, Symbol[][] cells) {                                  // immutable by convention: with() copies
    static Board empty(int n) {
        Symbol[][] c = new Symbol[n][n];
        for (Symbol[] r : c) Arrays.fill(r, Symbol.EMPTY);
        return new Board(n, c);
    }
    Symbol at(int r, int c) { return cells[r][c]; }
    boolean inRange(int r, int c) { return r >= 0 && r < n && c >= 0 && c < n; }
    Board with(Move m) {
        Symbol[][] copy = new Symbol[n][];
        for (int i = 0; i < n; i++) copy[i] = cells[i].clone();
        copy[m.row()][m.col()] = m.symbol();
        return new Board(n, copy);
    }
    boolean isFull() { for (Symbol[] r : cells) for (Symbol s : r) if (s == Symbol.EMPTY) return false; return true; }
    @Override public String toString() {
        StringBuilder sb = new StringBuilder();
        for (Symbol[] r : cells) { for (Symbol s : r) sb.append(s == Symbol.EMPTY ? '.' : s.name().charAt(0)); sb.append('\n'); }
        return sb.toString();
    }
}

interface WinStrategy { boolean isWin(Board board, Move move); }

final class CounterWinStrategy implements WinStrategy {                  // O(1) per move: counters per line per symbol
    private final int n;
    private final Map<Symbol, int[]> rows = new EnumMap<>(Symbol.class), cols = new EnumMap<>(Symbol.class);
    private final Map<Symbol, Integer> diag = new EnumMap<>(Symbol.class), anti = new EnumMap<>(Symbol.class);
    CounterWinStrategy(int n) { this.n = n; }

    @Override public boolean isWin(Board board, Move m) {
        Symbol s = m.symbol();
        int r = ++rows.computeIfAbsent(s, k -> new int[n])[m.row()];
        int c = ++cols.computeIfAbsent(s, k -> new int[n])[m.col()];
        int d = m.row() == m.col() ? diag.merge(s, 1, Integer::sum) : 0;
        int a = m.row() + m.col() == n - 1 ? anti.merge(s, 1, Integer::sum) : 0;
        return r == n || c == n || d == n || a == n;
    }
}

sealed interface MoveResult permits MoveResult.Continue, MoveResult.Won, MoveResult.Draw, MoveResult.Invalid {
    record Continue(Player next) implements MoveResult {}
    record Won(Player winner) implements MoveResult {}
    record Draw() implements MoveResult {}
    record Invalid(String reason) implements MoveResult {}
}

final class Game {
    private Board board;
    private final List<Player> players;
    private final WinStrategy win;
    private final Deque<Move> history = new ArrayDeque<>();
    private int turn = 0;
    private GameStatus status = GameStatus.IN_PROGRESS;
    private Player winner;

    Game(int n, List<Player> players, WinStrategy win) {
        if (players.size() < 2) throw new IllegalArgumentException("two players at least");
        this.board = Board.empty(n); this.players = List.copyOf(players); this.win = win;
    }

    synchronized MoveResult play(int row, int col) {                      // one lock per game: enough for a turn-based game
        if (status != GameStatus.IN_PROGRESS) return new MoveResult.Invalid("game is over: " + status);
        if (!board.inRange(row, col)) return new MoveResult.Invalid("out of range");
        if (board.at(row, col) != Symbol.EMPTY) return new MoveResult.Invalid("cell taken");
        Player p = currentPlayer();
        Move m = new Move(row, col, p.symbol());
        board = board.with(m);
        history.push(m);
        if (win.isWin(board, m)) { status = GameStatus.WON; winner = p; return new MoveResult.Won(p); }
        if (board.isFull()) { status = GameStatus.DRAW; return new MoveResult.Draw(); }
        turn = (turn + 1) % players.size();
        return new MoveResult.Continue(currentPlayer());
    }

    Player currentPlayer() { return players.get(turn); }
    Board board() { return board; }
    GameStatus status() { return status; }
    Optional<Player> winner() { return Optional.ofNullable(winner); }
    int movesPlayed() { return history.size(); }
}

class Demo {
    static void run() {
        Game g = new Game(3, List.of(new Player("Kunal", Symbol.X), new Player("Bot", Symbol.O)), new CounterWinStrategy(3));
        g.play(0, 0); g.play(1, 1); g.play(0, 1); g.play(2, 2);
        System.out.println(g.play(0, 2));           // Won[winner=Player[name=Kunal, symbol=X]]
        System.out.println(g.play(1, 0));           // Invalid[reason=game is over: WON]
        System.out.print(g.board());
    }
}
```

## Extensions & follow-ups

- **Undo**: pop the history, rebuild the board from the remaining moves (or keep a stack of boards — they are immutable values); the counters in `CounterWinStrategy` must be decremented too, which is the argument for making the strategy stateless (compute from the board along the move's lines in O(N)) — mention the trade.
- **AI player**: `MoveProvider` interface; minimax for 3×3, heuristics for larger boards; the game loop calls `provider.nextMove(board)`.
- **Three players / bigger board**: `players` is already a list; `Symbol` becomes a record with a char instead of an enum.
- **Timed moves**: a clock per player and a `TIMED_OUT` status — the point where `GameStatus` grows behaviour and [[State]] objects earn their place.
- **Replay / persistence**: the history *is* the game; store moves, rebuild the board.

> [!question] What changes if…
> …a win is "4 in a row on a 10×10 board"? (The counters no longer work — a line can be anywhere; the strategy becomes a directional scan from the last move, still O(1) in the win length.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Immutable `Board` with copy-on-move | snapshots for free, no aliasing bugs, undo by stack | O(N²) copy per move (irrelevant at N ≤ 20) |
| Counter-based win check | O(1) per move | strategy carries state; undo must reverse it |
| `GameStatus` enum, not State classes | three lines | if statuses gain behaviour, refactor to classes |
| `MoveResult` sealed type instead of exceptions | invalid moves are normal outcomes | one more type to explain |

## Red flags to avoid

> [!warning] What loses points here
> - A `checkWin()` that scans all rows, columns and diagonals after every move, with no mention of the O(1) alternative.
> - `Board` as a mutable `char[][]` passed around and modified by the game, the strategy and the printer.
> - Validation split three ways (some in `Game`, some in `Board`, some in `main`).
> - Five patterns in a 3×3 game: Factory for players, Observer for the console, Singleton for the game.
> - No sealed/enum result — `boolean play()` that cannot say *why* a move failed.

## Interview script

- **Minute 0–3**: "N×N, two players alternating, win on a full line, draw on a full board; invalid moves rejected with a reason; AI later; UI out of scope."
- **Minute 4–10**: nouns on the board; `Board` as an immutable value, `Move`/`Player` records, `Game` as the root; justify `WinStrategy` (variants of win rules) and the `MoveProvider` seam (AI later).
- **Minute 11–14**: the API — `play(row, col)` returning a sealed `MoveResult`; ask whether they want undo now.
- **Minute 15–18**: concurrency — "turn-based, so one lock per game when exposed as a service; games independent."
- **Minute 19–35**: code `Board.with`, `CounterWinStrategy.isWin`, `Game.play`; narrate the O(1) counters.
- **Minute 36–40**: extensions — undo and the counter trade-off, AI via `MoveProvider`, bigger board with "4 in a row".

## Related

### Patterns
- [[Strategy]] — win check, move provider · [[State]] — status enum, when to promote · [[Template Method]] — the game loop shape shared with other games

### Concurrency
- [[Concurrency in LLD Interviews]] — one lock per game, CAS snapshot alternative

### Similar problems
- [[Design Snake and Ladder]] — same loop, dice and board entities
- [[Design Chess]] — the same `Board`/`Move`/`Game` shape with piece strategies
- [[Design a Vending Machine]] — the State pattern in full

### Framework
- [[45-Minute LLD Framework]] · [[Clarifying Questions Bank]] · [[Java Idioms for LLD]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `CounterWinStrategy.isWin` from memory and explain why the anti-diagonal test is `row + col == n − 1`; then say what undo would require of it.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Stateless win check in O(N) from the last move versus stateful O(1) counters: which would you defend when undo is a requirement?
- [ ] How would the same `Game` support "best of three" without a new class?
