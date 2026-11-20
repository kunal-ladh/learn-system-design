---
title: Design Chess
type: problem
category: Games
tier: core
week: 7
patterns: [Strategy, Factory Method, Command]
tags: [problem, lld, games]
aliases: [Chess LLD, Chess game design, Chess engine object model]
summary: "A Board of Piece objects where each subclass (King, Queen, Rook, Bishop, Knight, Pawn) answers canMove(board, from, to) for its own geometry and path, a PieceFactory that builds the initial position from a symbol string, a Move command with execute/undo that both records history and lets Game simulate a move to reject anything that leaves the mover's king in check, and a Game that derives CHECK, CHECKMATE and STALEMATE after every move by asking 'does the side to move have any legal move?' — polymorphic movement, a factory, and a command used for simulation are the three ideas."
related: ["[[Strategy]]", "[[Factory Method]]", "[[Command]]", "[[State]]", "[[Liskov Substitution Principle]]", "[[Design Tic Tac Toe]]", "[[Design Snake and Ladder]]", "[[Design a Text Editor with Undo Redo]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design Chess

> [!abstract] In one sentence
> `Game.move(from, to)` runs the validation pipeline — right turn, own piece, not capturing your own, `piece.canMove` for geometry and path — then executes a `Move` command, checks whether the mover's king is attacked and undoes the move if so, and finally classifies the opponent's position as ACTIVE, CHECK, CHECKMATE or STALEMATE by searching for any legal reply; pieces are polymorphic strategies, the factory builds the opening position, and the command's `undo` is what makes "simulate the move" cheap.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> How do you decide checkmate without hard-coding mating patterns? State the one question the engine asks after every move, and the two things that must both be true for it to be mate rather than stalemate.

## Requirements

**Functional**

1. Two players, standard 8×8 board and starting position, white moves first, turns alternate.
2. Each piece moves according to its rules; sliding pieces cannot jump; captures replace the target.
3. A move that leaves your own king in check is illegal.
4. After each move the game reports check, checkmate, stalemate, or continues; resignation ends the game.
5. Move history with undo (takeback by agreement).
6. Pawn promotion (auto-queen in the core; choice as an extension).
7. Castling, en passant, draw by repetition / fifty-move rule, clocks: extensions — name the hooks.

**Non-functional**: legality of a move in O(path) plus an O(64 × 64) worst-case legal-move search for mate detection — fine for a 45-minute design; the model independent of UI and networking; deterministic and testable from positions.

**Out of scope, say it out loud**: an AI opponent, opening books, ratings, matchmaking, PGN parsing (a thin adapter).

## Clarifying questions

| Ask | Assume |
|---|---|
| Full rules or a core subset? | Core: all piece moves, check, mate, stalemate, promotion to queen; castling/en passant as extensions. |
| Undo allowed? | Yes, as a takeback — the command stack exists for simulation anyway. |
| Timing? | Clocks are an extension; the model exposes `resign` and `timeout`. |
| Multiple games? | Yes — one `Game` aggregate per match; no shared state. |
| Input format? | `Position(row, col)` plus an algebraic helper. |
| Draw offers? | Out of scope. |

## Entities & relationships

Nouns: *game, board, square, piece (king, queen, rook, bishop, knight, pawn), colour, player, move, capture, check, checkmate, stalemate, history, promotion*. Verbs: *move, capture, attack, check, promote, undo, resign*.

`Board` holds an 8×8 `Piece[][]` and answers geometry questions (`pathClear`, `isAttacked`, `findKing`). `Piece` is abstract with `canMove`; subclasses per type. `Move` is a command (from, to, piece, captured, promoted) with `execute`/`undo`. `Game` owns the board, the turn, the history and the `GameStatus`. `PieceFactory` turns a symbol into a piece.

## Class diagram

```mermaid
classDiagram
    class Game {
        -board: Board
        -turn: Color
        -history: Deque~Move~
        -status: GameStatus
        +move(from, to) boolean
        +undo() boolean
        +resign(color)
        +inCheck(color) boolean
        +hasLegalMove(color) boolean
    }
    class Board {
        -grid: Piece 8x8
        +get(pos) Piece
        +set(pos, piece)
        +pathClear(from, to) boolean
        +isAttacked(pos, by) boolean
        +findKing(color) Position
    }
    class Piece {
        <<abstract>>
        -color: Color
        +canMove(board, from, to) boolean
        +symbol() char
    }
    class King
    class Queen
    class Rook
    class Bishop
    class Knight
    class Pawn
    class Move {
        -from: Position
        -to: Position
        -piece: Piece
        -captured: Piece
        -promoted: boolean
        +execute(board)
        +undo(board)
    }
    class PieceFactory {
        +create(symbol, color) Piece
    }
    class GameStatus {
        <<enumeration>>
        ACTIVE
        CHECK
        CHECKMATE
        STALEMATE
        RESIGNED
    }
    Piece <|-- King
    Piece <|-- Queen
    Piece <|-- Rook
    Piece <|-- Bishop
    Piece <|-- Knight
    Piece <|-- Pawn
    Game --> Board
    Game "1" o-- "*" Move : history
    Game --> GameStatus
    Board "1" o-- "*" Piece
    Move --> Piece
    PieceFactory ..> Piece : creates
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design Chess — Class diagram.excalidraw]]
> [[Design Chess — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Strategy]] via polymorphism — each `Piece` subclass *is* the movement strategy; the smell is a `switch (piece.type)` with six branches in `Board.isLegal`. Sliding pieces share `pathClear` from the board rather than duplicating it ([[Liskov Substitution Principle]]: any `Piece` answers `canMove` honestly, including the pawn's asymmetric capture rule).
- [[Factory Method]] — `PieceFactory.create('q', WHITE)` builds the opening position from `"rnbqkbnr"` and will build promoted pieces and FEN positions later.
- [[Command]] — `Move` with `execute`/`undo`: history, takebacks, and the cheap "make the move, test for check, unmake" that legality and mate detection rely on.
- [[State]] (light) — `GameStatus` guards `move` after the game ends.
- Not used: Observer (a UI can poll or wrap), Memento (undo via commands is cheaper than board snapshots), Visitor.

## Key flows

```mermaid
sequenceDiagram
    participant P as Player (white)
    participant G as Game
    participant Pc as Piece
    participant M as Move (command)
    participant B as Board
    P->>G: move(e1, f2)
    G->>G: turn is WHITE? own piece? target not own?
    G->>Pc: canMove(board, e1, f2)
    Pc-->>G: true (king steps one square)
    G->>M: execute(board)
    G->>B: isAttacked(findKing(WHITE), BLACK)?
    B-->>G: true (queen on h4 sees f2)
    G->>M: undo(board)
    G-->>P: false (illegal: leaves king in check)
```

## API

```java
// snippet
interface ChessGame {
    boolean move(Position from, Position to);   // false if illegal or the game is over
    boolean undo();                              // takeback of the last move
    void resign(Color color);
    GameStatus status();
    Color turn();
    Color winner();                              // null unless CHECKMATE or RESIGNED
    String render();                             // 8 lines, uppercase = white
}
```

## Concurrency

A chess game is a **single aggregate with two writers** (the two players' connections), so `move`, `undo` and `resign` are `synchronized` on the game — a move takes microseconds, so one lock per game is both correct and free; thousands of games run in parallel because nothing is shared between them ([[Thread-Safe Class Design]]). A clock thread calls `timeout(color)` under the same lock. The board is confined to the game; `render` returns a copy. Say: confined (board, history), locked (one monitor per game), immutable (`Position`, the `Move` once executed).

## Java implementation

```java
import java.util.*;

enum Color { WHITE, BLACK; Color other() { return this == WHITE ? BLACK : WHITE; } }
enum GameStatus { ACTIVE, CHECK, CHECKMATE, STALEMATE, RESIGNED }
record Position(int row, int col) { boolean inBounds() { return row >= 0 && row < 8 && col >= 0 && col < 8; } }

abstract class Piece {
    final Color color;
    Piece(Color color) { this.color = color; }
    abstract boolean canMove(Board b, Position from, Position to);          // geometry and path only; check rules live in Game
    abstract char symbol();
    char show() { return color == Color.WHITE ? Character.toUpperCase(symbol()) : symbol(); }
}
final class King extends Piece { King(Color c) { super(c); } boolean canMove(Board b, Position f, Position t) { return Math.max(Math.abs(t.row() - f.row()), Math.abs(t.col() - f.col())) == 1; } char symbol() { return 'k'; } }
final class Knight extends Piece { Knight(Color c) { super(c); } boolean canMove(Board b, Position f, Position t) { int dr = Math.abs(t.row() - f.row()), dc = Math.abs(t.col() - f.col()); return dr * dc == 2; } char symbol() { return 'n'; } }
final class Rook extends Piece { Rook(Color c) { super(c); } boolean canMove(Board b, Position f, Position t) { return (f.row() == t.row() || f.col() == t.col()) && b.pathClear(f, t); } char symbol() { return 'r'; } }
final class Bishop extends Piece { Bishop(Color c) { super(c); } boolean canMove(Board b, Position f, Position t) { return Math.abs(t.row() - f.row()) == Math.abs(t.col() - f.col()) && b.pathClear(f, t); } char symbol() { return 'b'; } }
final class Queen extends Piece { Queen(Color c) { super(c); } boolean canMove(Board b, Position f, Position t) { boolean line = f.row() == t.row() || f.col() == t.col() || Math.abs(t.row() - f.row()) == Math.abs(t.col() - f.col()); return line && b.pathClear(f, t); } char symbol() { return 'q'; } }
final class Pawn extends Piece {
    Pawn(Color c) { super(c); }
    boolean canMove(Board b, Position f, Position t) {
        int dir = color == Color.WHITE ? 1 : -1, start = color == Color.WHITE ? 1 : 6;
        int dr = t.row() - f.row(), dc = Math.abs(t.col() - f.col());
        if (dc == 0) return b.get(t) == null && (dr == dir || (dr == 2 * dir && f.row() == start && b.get(new Position(f.row() + dir, f.col())) == null));
        return dc == 1 && dr == dir && b.get(t) != null;                       // diagonal only when capturing (target colour checked by Game)
    }
    char symbol() { return 'p'; }
}

final class PieceFactory {                                                      // Factory Method: symbols to pieces, for setup, promotion and FEN
    static Piece create(char symbol, Color c) {
        return switch (symbol) { case 'k' -> new King(c); case 'q' -> new Queen(c); case 'r' -> new Rook(c); case 'b' -> new Bishop(c); case 'n' -> new Knight(c); case 'p' -> new Pawn(c); default -> throw new IllegalArgumentException("piece " + symbol); };
    }
}

final class Board {
    private final Piece[][] grid = new Piece[8][8];
    static Board initial() {
        Board b = new Board(); String back = "rnbqkbnr";
        for (int c = 0; c < 8; c++) { b.set(new Position(0, c), PieceFactory.create(back.charAt(c), Color.WHITE)); b.set(new Position(1, c), new Pawn(Color.WHITE)); b.set(new Position(6, c), new Pawn(Color.BLACK)); b.set(new Position(7, c), PieceFactory.create(back.charAt(c), Color.BLACK)); }
        return b;
    }
    Piece get(Position p) { return grid[p.row()][p.col()]; }
    void set(Position p, Piece piece) { grid[p.row()][p.col()] = piece; }
    boolean pathClear(Position f, Position t) {                                  // squares strictly between, for sliding pieces
        int dr = Integer.signum(t.row() - f.row()), dc = Integer.signum(t.col() - f.col());
        for (int r = f.row() + dr, c = f.col() + dc; r != t.row() || c != t.col(); r += dr, c += dc) if (grid[r][c] != null) return false;
        return true;
    }
    Position findKing(Color color) { for (int r = 0; r < 8; r++) for (int c = 0; c < 8; c++) if (grid[r][c] instanceof King k && k.color == color) return new Position(r, c); throw new IllegalStateException("no king"); }
    boolean isAttacked(Position target, Color by) {
        for (int r = 0; r < 8; r++) for (int c = 0; c < 8; c++) { Piece p = grid[r][c]; if (p != null && p.color == by && p.canMove(this, new Position(r, c), target)) return true; }
        return false;
    }
    String render() { StringBuilder sb = new StringBuilder(); for (int r = 7; r >= 0; r--) { for (int c = 0; c < 8; c++) sb.append(grid[r][c] == null ? '.' : grid[r][c].show()); sb.append('\n'); } return sb.toString(); }
}

final class Move {                                                               // Command: executed for real, and executed-then-undone to test legality
    final Position from, to; final Piece piece, captured; private boolean promoted;
    Move(Position from, Position to, Piece piece, Piece captured) { this.from = from; this.to = to; this.piece = piece; this.captured = captured; }
    void execute(Board b) {
        b.set(to, piece); b.set(from, null);
        if (piece instanceof Pawn && (to.row() == 7 || to.row() == 0)) { b.set(to, new Queen(piece.color)); promoted = true; }   // auto-queen
    }
    void undo(Board b) { b.set(from, piece); b.set(to, captured); }
}

final class Game {
    private final Board board = Board.initial();
    private Color turn = Color.WHITE; private GameStatus status = GameStatus.ACTIVE; private Color winner;
    private final Deque<Move> history = new ArrayDeque<>();

    synchronized boolean move(Position from, Position to) {
        if (status != GameStatus.ACTIVE && status != GameStatus.CHECK) return false;
        if (!from.inBounds() || !to.inBounds() || from.equals(to)) return false;
        Piece p = board.get(from), target = board.get(to);
        if (p == null || p.color != turn || (target != null && target.color == turn) || !p.canMove(board, from, to)) return false;
        Move m = new Move(from, to, p, target);
        m.execute(board);
        if (inCheck(turn)) { m.undo(board); return false; }                      // never leave your own king attacked
        history.push(m); turn = turn.other();
        boolean check = inCheck(turn), reply = hasLegalMove(turn);
        status = check ? (reply ? GameStatus.CHECK : GameStatus.CHECKMATE) : (reply ? GameStatus.ACTIVE : GameStatus.STALEMATE);
        if (status == GameStatus.CHECKMATE) winner = turn.other();
        return true;
    }
    synchronized boolean undo() { Move m = history.poll(); if (m == null) return false; m.undo(board); turn = turn.other(); status = inCheck(turn) ? GameStatus.CHECK : GameStatus.ACTIVE; winner = null; return true; }
    synchronized void resign(Color c) { status = GameStatus.RESIGNED; winner = c.other(); }
    boolean inCheck(Color c) { return board.isAttacked(board.findKing(c), c.other()); }
    boolean hasLegalMove(Color c) {                                              // the one question that decides mate vs stalemate
        for (int r = 0; r < 8; r++) for (int col = 0; col < 8; col++) {
            Position from = new Position(r, col); Piece p = board.get(from);
            if (p == null || p.color != c) continue;
            for (int r2 = 0; r2 < 8; r2++) for (int c2 = 0; c2 < 8; c2++) {
                Position to = new Position(r2, c2); Piece t = board.get(to);
                if ((t != null && t.color == c) || !p.canMove(board, from, to)) continue;
                Move m = new Move(from, to, p, t); m.execute(board); boolean ok = !inCheck(c); m.undo(board);
                if (ok) return true;
            }
        }
        return false;
    }
    GameStatus status() { return status; } Color winner() { return winner; } String render() { return board.render(); }
    static Position pos(String algebraic) { return new Position(algebraic.charAt(1) - '1', algebraic.charAt(0) - 'a'); }   // "e4" -> row 3, col 4
}

class Demo {
    static void run() {
        Game g = new Game();
        boolean a = g.move(Game.pos("f2"), Game.pos("f3")), b = g.move(Game.pos("e7"), Game.pos("e5"));
        boolean c = g.move(Game.pos("g2"), Game.pos("g4")), d = g.move(Game.pos("d8"), Game.pos("h4"));   // fool's mate
        System.out.println(a + " " + b + " " + c + " " + d + " " + g.status() + " " + g.winner());   // true true true true CHECKMATE BLACK
        System.out.println(g.move(Game.pos("e1"), Game.pos("f2")) + " " + g.undo() + " " + g.status());   // false true ACTIVE
        System.out.print(g.render());
    }
}
```

## Extensions & follow-ups

- **Castling**: a `CastleMove` command (moves king and rook, undoes both) plus `hasMoved` flags on king and rook and an "not through check" test using `isAttacked` on the crossed squares.
- **En passant**: the last move in `history` tells you whether a pawn just advanced two; an `EnPassantMove` captures the pawn beside, not the target square.
- **Promotion choice**: `Move` takes a `Piece promoteTo` built by the factory; the UI asks.
- **Draws**: fifty-move counter on the game; repetition via a `Map<String, Integer>` of position hashes (Zobrist later).
- **Clocks**: a `Clock` per colour, switched in `move`, with a timer thread calling `timeout`.
- **Notation**: a PGN/FEN adapter on top of `PieceFactory` and `pos`.
- **Performance**: cache attacked squares per position; a bitboard representation if an engine is ever the goal.

> [!question] What changes if…
> …you must support variants (Chess960, king-of-the-hill)? (Starting position comes from the factory with a different symbol string; the win condition becomes a `WinRule` strategy consulted after each move; piece rules stay as they are.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Polymorphic `canMove` per piece | each rule in one small class | special moves need command subclasses, not piece changes |
| `Move.execute`/`undo` for simulation | legality and mate detection in a few lines | the board is mutated during checks (single-threaded by the game lock) |
| Mate via "any legal move?" search | no mating-pattern code, always correct | O(64 × 64 × path) after each move — trivial at human speed |
| Auto-queen promotion | no UI round-trip in the core | under-promotion needs the extension |

## Red flags to avoid

> [!warning] What loses points here
> - A `Piece` class with a `type` enum and a giant `switch` in `isValidMove`.
> - Checking "is the king attacked" by hard-coding patterns, or forgetting the rule entirely (moving into check allowed).
> - Pawns that capture straight ahead, knights blocked by pieces in the way, sliders that jump.
> - Deciding checkmate when the king is in check without testing for blocks and captures.
> - Board coordinates mixed between (row, col) and (file, rank) in different methods.

## Interview script

- **Minute 0–4**: "Standard rules minus castling and en passant; check, mate, stalemate; promotion to queen; takeback; two players; no AI."
- **Minute 5–14**: nouns; `Board`, abstract `Piece` with `canMove`, `Move` command, `Game`; `PieceFactory`; justify Strategy-by-polymorphism, Factory, Command-for-simulation.
- **Minute 15–19**: the API; ask about special moves and clocks.
- **Minute 20–24**: concurrency — "one lock per game; nothing shared across games; clocks under the same lock."
- **Minute 25–40**: code `Pawn.canMove`, `pathClear`, `Game.move` with the check test, `hasLegalMove`.
- **Minute 41–45**: castling/en passant as command subclasses, draws, variants via a win-rule strategy.

## Related

### Patterns
- [[Strategy]] — movement by polymorphism · [[Factory Method]] — piece creation · [[Command]] — moves and simulation · [[State]] — game status

### Concurrency
- [[Thread-Safe Class Design]] — one monitor per aggregate

### Similar problems
- [[Design Tic Tac Toe]] — the small version: board, players, win check
- [[Design Snake and Ladder]] — Command for moves and replays
- [[Design a Text Editor with Undo Redo]] — command stacks

### Framework
- [[Liskov Substitution Principle]] — pieces as honest substitutes · [[45-Minute LLD Framework]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `Game.move` from memory, including the execute-check-undo step, then explain how `hasLegalMove` separates checkmate from stalemate.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Castling needs "king does not pass through an attacked square" — can `isAttacked` answer that for an *empty* square given the pawn's capture rule? What breaks?
- [ ] Where would you put the fifty-move and repetition counters so `undo` keeps them correct?
