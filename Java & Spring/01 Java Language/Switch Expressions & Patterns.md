---
title: "Switch Expressions & Patterns"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Switch expressions, JEP 361, yield, Arrow case, Pattern matching for switch, Exhaustiveness, Fall-through]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 12]]", "[[Java 14]]", "[[Java 17]]", "[[Java 21]]", "[[Pattern Matching]]", "[[Sealed Classes]]", "[[Records]]", "[[Enums]]", "[[String Internals & String Pool]]", "[[Exceptions & Error Handling]]", "[[Spring Kafka Essentials]]", "[[Exception Handling & ProblemDetail]]"]
summary: "Switch became an expression in Java 14 (JEP 361): the arrow form `case A, B -> value` has no fall-through, a block body returns with yield, and a switch expression must be exhaustive, which the compiler checks for enums; Java 21 (JEP 441) lets case labels be type and record patterns with when guards and an explicit case null, extends exhaustiveness to sealed hierarchies, and makes the old colon-with-fall-through statement a legacy form; the traps are default masking new enum constants and sealed variants, mixing arrow and colon forms, and forgetting that a switch statement over an enum is still not checked."
created: 2026-11-04
updated: 2026-11-04
---

# Switch Expressions & Patterns

> [!abstract] In one sentence
> The modern `switch` is an expression with arrow cases that cannot fall through, that must produce a value for every possible input (so the compiler checks enums and sealed types for completeness), and whose case labels since 21 can be types, deconstructed records, guarded conditions and `null` — which turns the dispatch-on-shape code that used to be an `if-else` chain into something the compiler can verify.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `int score = 0; switch (code) { case 1: case 2: score += 10; case 3: score += 1; break; default: score = -1; }` — what is `score` for `code = 1`? And why would `enum Status { NEW, PAID }` with `switch (s) { case NEW -> 1; case PAID -> 2; }` compile as an expression but `switch (s) { case NEW: … }` as a statement never complain when you add `CANCELLED`?

## Definition

[[Java 14]] (JEP 361, after previews in [[Java 12]] and 13) added two things to `switch`. First, the **arrow form** `case L -> expression | block | throw`, where several labels share a comma-separated case and execution never falls into the next case. Second, **switch as an expression** that yields a value: in arrow form the right-hand expression is the value; a block body uses `yield value;`; the colon form can also be used as an expression, with `yield` replacing `break`. A switch *expression* must be **exhaustive** — for an `int`, `String` or `char` selector that means a `default`; for an enum it may instead list every constant, and the compiler then inserts a hidden `default` that throws if a constant added later shows up at runtime. A switch *statement* in arrow form over an enum is still allowed to be incomplete. [[Java 21]] (JEP 441, previewed from [[Java 17]]) made case labels **patterns** — `case Circle c ->`, `case Point(var x, var y) ->`, with `when` guards — added `case null` and `case null, default`, allowed qualified enum constants as labels (`case Status.PAID`), and required exhaustiveness for any switch that uses patterns or `null`, statement or expression ([[Pattern Matching]]).

## Problem solved

The C-style switch had three problems: fall-through by default (the missing `break` bug), no value (every branch assigned to a variable declared above), and no completeness check (the `default: throw new IllegalStateException()` ritual). The expression form fixes all three for constants. Pattern labels then fix the fourth problem — that switch only worked on primitives, strings and enums — so dispatching on the *type* of a value no longer needs an `instanceof` ladder or a visitor, and with [[Sealed Classes]] the compiler verifies that every variant is handled.

## How it works

A switch over `int`/`char`/enum compiles to `tableswitch` or `lookupswitch` (enum via a synthetic ordinal-mapping array, so reordering enum constants does not break compiled callers); a `String` switch hashes the string, jumps on the hash, then compares with `equals` to resolve collisions ([[String Internals & String Pool]]). A pattern switch compiles to an `invokedynamic` `typeSwitch` (or `enumSwitch`) bootstrap in `java.lang.runtime.SwitchBootstraps` that takes the selector and a restart index and returns the index of the first matching case; the compiler then emits a jump table, evaluates the guard, and if it fails re-invokes the bootstrap with the next index. Arrow bodies are compiled as separate blocks that jump to the end, so there is no path between cases. Exhaustiveness is a compile-time computation over the selector type: enum constants, sealed permitted subtypes (recursively), total type patterns, record patterns whose component patterns are themselves exhaustive, and `default`. For an exhaustive switch without `default`, the compiler adds a synthetic default that throws `MatchException` (patterns) or `IncompatibleClassChangeError` (enums) for values that did not exist when the switch was compiled.

```mermaid
flowchart TD
    sel["selector value"] --> kind{"selector kind"}
    kind -->|"int / char / enum"| tab["tableswitch or<br/>lookupswitch on ordinal"]
    kind -->|"String"| hash["lookupswitch on hashCode<br/>then equals"]
    kind -->|"patterns / null"| indy["invokedynamic typeSwitch<br/>index of first matching case"]
    indy --> guard{"when guard true?"}
    guard -->|"no"| indy
    guard -->|"yes"| body
    tab --> body["arrow body: value, block + yield,<br/>or throw; no fall-through"]
    hash --> body
    body --> done["result of the expression"]
    indy -->|"no case"| syn["synthetic default:<br/>MatchException"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Switch Expressions & Patterns — How it works.excalidraw]]
> [[Switch Expressions & Patterns — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Code

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

class SwitchFacts {
    enum Status { NEW, PAID, SHIPPED, CANCELLED }

    // switch expression (14): arrow form, no fall-through, several labels per case, must be exhaustive
    static int slaHours(Status s) {
        return switch (s) {
            case NEW, PAID -> 24;
            case SHIPPED -> 72;
            case CANCELLED -> 0;
        };                                                            // no default: the compiler checks the enum
    }

    // yield returns a value from a block body (and from the old colon form used as an expression)
    static String label(Status s, int items) {
        return switch (s) {
            case NEW -> "new";
            case PAID -> {
                String base = items > 10 ? "bulk" : "single";
                yield base + " paid";
            }
            case SHIPPED, CANCELLED -> s.name().toLowerCase();
        };
    }

    // the statement form still falls through, and a switch statement over an enum need not be exhaustive
    static int legacy(int code) {
        int score = 0;
        switch (code) {
            case 1:
            case 2: score += 10;                                      // 1 falls into 2
            case 3: score += 1; break;                                // 2 falls into 3 as well
            default: score = -1;
        }
        return score;
    }

    // pattern switch (21): type patterns, guards, null, qualified enum constants
    sealed interface Cmd permits Deposit, Withdraw, Noop {}
    record Deposit(long paise) implements Cmd {}
    record Withdraw(long paise) implements Cmd {}
    record Noop() implements Cmd {}

    static long apply(long balance, Cmd cmd) {
        return switch (cmd) {
            case Deposit d -> balance + d.paise();
            case Withdraw w when w.paise() > balance -> throw new IllegalStateException("insufficient funds");
            case Withdraw w -> balance - w.paise();
            case Noop n -> balance;
        };
    }

    static String kind(Object o) {
        return switch (o) {
            case null -> "null";
            case Status.CANCELLED -> "cancelled status";              // qualified enum constant as a case label (21)
            case Status st -> "status " + st;
            case String s when s.isBlank() -> "blank";
            case String s -> "text";
            case Integer i -> "int";
            default -> "other";
        };
    }

    public static void main(String[] args) {
        System.out.println(slaHours(Status.PAID) + " " + label(Status.PAID, 20)); // 24 bulk paid
        System.out.println(legacy(1) + " " + legacy(3) + " " + legacy(9));        // 11 1 -1
        System.out.println(apply(100, new Deposit(50)));                           // 150
        try { apply(10, new Withdraw(50)); } catch (IllegalStateException e) { System.out.println(e.getMessage()); }
        System.out.println(kind(Status.CANCELLED) + ", " + kind(Status.NEW) + ", " + kind(" ") + ", " + kind(null));
    }
}
```

The predict question's answer: `score` is 11 for `code = 1` — case 1 falls into case 2 (+10) and case 2 falls into case 3 (+1) before the `break`. And the arrow *expression* over `Status` is exhaustive by construction, so adding `CANCELLED` breaks it at compile time, while a switch *statement* without patterns is allowed to ignore constants, so it compiles and does nothing for `CANCELLED`.

**Spot the bug:** `return switch (status) { case NEW -> "n"; case PAID -> "p"; default -> "?"; };` on an enum you own. It compiles today and tomorrow; when `REFUNDED` is added it returns `"?"` in production. Drop the `default` and list every constant — the compiler becomes your checklist.

## Pitfalls

> [!warning] Common mistakes
> - **`default` as insurance.** On enums and sealed types it hides new cases; omit it and let the compiler find every switch. Keep `default` only for genuinely open selectors (`int`, `String`, non-sealed types).
> - **Statement versus expression exhaustiveness.** A switch *statement* over an enum with arrow cases is not checked unless it uses patterns or `null`; an *expression* always is. If you want the check and no value, switch over the enum with a pattern-free expression assigned to a throwaway, or better, make the statement a pattern switch (`case Status s when …`) — or simply return a value.
> - **Mixing `->` and `:` in one switch.** Not allowed; the compiler rejects it, but copy-pasting an old case into a new switch is how you meet the error.
> - **`yield` versus `return`.** Inside a switch expression's block you `yield` a value; `return` would leave the method and is a compile error there. `yield` is a contextual keyword — a variable named `yield` still compiles in most positions, which makes the error messages confusing.
> - **Fall-through in the colon form still exists.** The 14 feature added a form; it did not remove the old one. A `switch` with `:` and no `break` behaves exactly as it did in 1995.
> - **Null selector.** Any switch — old or new — throws `NullPointerException` on a null selector unless a `case null` exists (21). A `String` switch on a nullable request field is a classic 500.
> - **Guards do not make a case total.** `case Withdraw w when …` plus nothing else for `Withdraw` leaves the switch non-exhaustive; the unguarded case must follow.
> - **Switch expressions as statements.** `switch (x) { … };` with arrow cases and no value is a statement; the trailing semicolon is harmless but a sign of confusion about which form you wrote.
> - **Heavy bodies in cases.** An expression switch is for dispatch; a 30-line block with `yield` at the bottom is a method call waiting to happen.

## Performance notes

A constant switch over `int` or an enum is a jump table — O(1), faster than an `if` chain of more than three branches. A `String` switch is one `hashCode()` (cached on the string) plus one `equals` per matching bucket. A pattern switch costs the `typeSwitch` call, which the JDK implements with a cached method handle chain of type tests; for a small number of cases it performs like an ordered `instanceof` ladder, and C2 inlines it after warm-up. Guards re-enter the bootstrap with a restart index, so a long list of guarded cases on the same type is a linear scan — fine for ten cases, not for a hundred. None of this is a reason to avoid switches; the reason to prefer them is correctness.

## How it shows up at work

In the Boot 3 services, `switch` expressions appear wherever a status becomes something else: `OrderStatus` → HTTP status, Kafka event type → handler, partner response code → domain outcome ([[Exception Handling & ProblemDetail]] maps exception types to `ProblemDetail` with a pattern switch over the exception, `case HttpClientErrorException e when e.getStatusCode().value() == 429 -> retryAfter(e)`). The enum-exhaustiveness check has caught real omissions: a new `Status.ON_HOLD` constant added for a compliance feature made four switch expressions fail the build — the four places that needed a decision — while the two `switch` *statements* on the same enum compiled silently and were found in code review. In the Kafka consumers a sealed `Event` plus a pattern switch replaced a `switch (event.getType())` over a string with a cast in every branch; the string version had once mis-routed an event with a typo in the type name for a week ([[Spring Kafka Essentials]]). When reviewing: any `default -> throw new IllegalStateException("unknown")` on an enum is a request to delete the `default`.

## Interview questions

1. **What did Java 14 add to switch?** Arrow cases without fall-through, multiple labels per case, switch as an expression, `yield`, and mandatory exhaustiveness for expressions (JEP 361).
2. **What is `yield`?** The statement that produces the value of a switch expression from a block body or from the colon form; it is a contextual keyword.
3. **When must a switch be exhaustive?** Always for a switch expression; for a switch statement only when it uses pattern or `null` labels (21). Enum constant lists and sealed subtype lists count as exhaustive without `default`.
4. **Why avoid `default` on an enum switch?** It stops the compiler from reporting new constants; the hidden synthetic default already throws for constants unknown at compile time.
5. **What did Java 21 add?** Pattern labels (type and record), `when` guards, `case null`, qualified enum constants, exhaustiveness over sealed types, dominance checks (JEP 441).
6. **How is a `String` switch compiled?** `lookupswitch` on `hashCode`, then `equals` to confirm, then a second switch on the resolved index.
7. **What happens if a new sealed variant appears at runtime in an exhaustive switch compiled earlier?** The synthetic default throws `MatchException` (or `IncompatibleClassChangeError` for enums).
8. **Can you mix arrow and colon cases?** No; one switch uses one form.

## Related

### Prerequisites
- [[Enums]] — the first exhaustively checkable selector type
- [[Pattern Matching]] — type and record patterns, guards, flow scoping

### Builds on this
- [[Sealed Classes]] — exhaustiveness over closed hierarchies
- [[Records]] — record patterns as case labels
- [[Exceptions & Error Handling]] — `throw` as a case body and `MatchException`
- [[Java 12]], [[Java 14]], [[Java 17]], [[Java 21]] — preview, final, pattern previews, pattern switch final

Sources: https://openjdk.org/jeps/361 · https://openjdk.org/jeps/441 · https://openjdk.org/jeps/325

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can write an exhaustive enum switch expression and a guarded pattern switch from memory
- [ ] I can explain when exhaustiveness is checked (expression vs statement, patterns vs constants)
- [ ] I can say why `default` on an enum or sealed switch is a bug and when it is legitimate
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] How many `default -> throw` cases on our own enums could be deleted to get the compiler check back?
- [ ] Which `switch` statements on `Status` enums in the order service would become expressions returning a result?
