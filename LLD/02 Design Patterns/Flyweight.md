---
title: Flyweight
type: pattern
category: Structural
tier: skip
tags: [pattern, structural, skip]
aliases: [Flyweight pattern, Shared intrinsic state, Interning]
summary: "Flyweight shares immutable 'intrinsic' state among many objects and keeps the per-object 'extrinsic' state outside — one Piece object per chess piece type and colour shared by every square, one Glyph per character — to cut memory when millions of similar objects exist; in Java it is interning via a cache keyed by the intrinsic fields (Integer.valueOf, String.intern, enum constants), and it matters in an LLD round only as a memory follow-up."
related: ["[[Design Patterns Overview]]", "[[Singleton]]", "[[Immutability & Value Objects]]", "[[Design Chess]]", "[[Design an In-Memory File System]]"]
priority: low
status: not-started
confidence: 1
week: 8
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Flyweight

> [!abstract] In one sentence
> When you would otherwise allocate a million objects that differ only in position, split each into the part that repeats (type, colour, glyph, style — intrinsic, immutable, shared through a cache) and the part that is unique (position, owner — extrinsic, passed in or stored in the container), so a chess board holds 32 references to 12 shared `Piece` instances rather than 32 objects, and a text editor holds a character code per position rather than a `Glyph` object per character.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> In a chess design, `Piece` has colour, type and move rules; the board is 8×8. Is `Piece` a flyweight already if it is an enum? What would make it stop being one?

## Intent

Use sharing to support large numbers of fine-grained objects efficiently.

## Problem it solves (the smell)

Millions of small objects whose fields mostly repeat: a `Cell` per spreadsheet cell with its own `Font`; a `Particle` with its own `Texture`; a `Tile` per map square with the same `Terrain` data copied. Memory and GC pressure, for state that could be shared because it never changes.

## Structure and Java

```mermaid
classDiagram
    class Piece {
        <<record>>
        +colour: Colour
        +type: PieceType
        +moves(from, board) List
    }
    class Pieces {
        -cache: Map
        +of(colour, type) Piece
    }
    class Board {
        -squares: Piece[][]
        +place(piece, row, col)
    }
    Pieces ..> Piece : shares
    Board --> Piece : 32 refs to 12 objects
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Flyweight — Structure and Java.excalidraw]]
> [[Flyweight — Structure and Java.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



```java
import java.util.*;
import java.util.concurrent.*;

enum Colour { WHITE, BLACK }
enum PieceType { KING, QUEEN, ROOK, BISHOP, KNIGHT, PAWN }

record Piece(Colour colour, PieceType type) {                      // intrinsic state only: immutable, shareable
    String symbol() { return (colour == Colour.WHITE ? "w" : "b") + type.name().charAt(0); }
}

final class Pieces {                                                // the flyweight factory: one instance per intrinsic key
    private static final ConcurrentHashMap<String, Piece> CACHE = new ConcurrentHashMap<>();
    static Piece of(Colour c, PieceType t) { return CACHE.computeIfAbsent(c + ":" + t, k -> new Piece(c, t)); }
    static int cached() { return CACHE.size(); }
}

final class Board {
    private final Piece[][] squares = new Piece[8][8];              // extrinsic state (position) lives in the container
    void place(Piece p, int row, int col) { squares[row][col] = p; }
    Piece at(int row, int col) { return squares[row][col]; }
}

class Demo {
    static void run() {
        Board b = new Board();
        for (int c = 0; c < 8; c++) { b.place(Pieces.of(Colour.WHITE, PieceType.PAWN), 1, c); b.place(Pieces.of(Colour.BLACK, PieceType.PAWN), 6, c); }
        System.out.println(b.at(1, 0) == b.at(1, 7));              // true: the same shared object
        System.out.println(Pieces.cached());                        // 2
    }
}
```

Enum constants are the purest flyweights (`PieceType.PAWN` exists once); a record cached by a factory is the general form; a mutable "flyweight" is a bug waiting for two owners to disagree.

## Where you meet it

> [!example] In Spring and the JDK
> `Integer.valueOf` (−128..127), `Boolean.TRUE`, `String.intern()` and the string pool, `Character` cache, `BigDecimal.ZERO/ONE/TEN`, `LocalTime` constants; enum constants; `java.awt.Font`/`Color` sharing; Spring's singleton beans are flyweights of behaviour.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Memory proportional to distinct intrinsic states, not to objects | Intrinsic state must be immutable; extrinsic state must be threaded through calls |
| Identity comparisons become valid for shared instances | A cache that never evicts is a leak if keys are unbounded |

## Related patterns

- [[Singleton]] — a flyweight factory with one key.
- [[Immutability & Value Objects]] — the precondition.
- [[Composite]] — leaves are often flyweights (one `Leaf` type shared across a huge tree).

## Interview script

Only as a follow-up: "pieces are immutable and there are twelve kinds, so the board stores references to shared `Piece` instances — enum-like flyweights — and position is the board's concern. That keeps a million boards (for search) cheap." Do not open with it.

## Related

### Builds on this
- [[Singleton]], [[Immutability & Value Objects]], [[Composite]]

### Problems that use it
- [[Design Chess]] — a `Piece` holds only its colour (the board holds positions), so the twelve distinct pieces *could* be shared instances; the note does not bother · [[Design an In-Memory File System]] — owner and permission objects shared across nodes would be the place, as an extension

## Personal understanding

> [!question] Explain it without the note
> Split `Piece` into intrinsic and extrinsic state out loud, then say why mutability breaks the pattern.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can name three JDK flyweights
- [ ] I can explain intrinsic versus extrinsic with the chess example

## Open questions
- [ ] When the intrinsic key space is unbounded (user-defined styles), what eviction policy keeps the cache a flyweight rather than a leak?
