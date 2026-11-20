---
title: "Text Blocks & String Methods"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Text blocks, JEP 378, Multi-line strings, Incidental whitespace, String.formatted, stripIndent, String templates]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 11]]", "[[Java 12]]", "[[Java 13]]", "[[Java 15]]", "[[Java 21]]", "[[Java 23]]", "[[String Internals & String Pool]]", "[[Immutability in Java]]", "[[Streams API]]", "[[Lambdas & Functional Interfaces]]", "[[Spring Data JPA Repositories]]", "[[Testing Spring Applications]]"]
summary: "A text block (final in Java 15, JEP 378) is a multi-line string literal delimited by triple quotes whose incidental indentation is stripped by the compiler using the least-indented line (closing delimiter included), with trailing spaces removed and two new escapes — backslash-newline to join lines and backslash-s for a protected space; it ships with String.formatted, stripIndent and translateEscapes, on top of Java 11's strip/isBlank/lines/repeat and 12's indent/transform; the traps are trailing whitespace you cannot see, the position of the closing delimiter, and reaching for string concatenation where formatted or a parameterised query belongs."
created: 2026-11-04
updated: 2026-11-04
---

# Text Blocks & String Methods

> [!abstract] In one sentence
> A text block lets you paste JSON, SQL or HTML into Java source as it is, with the compiler removing the indentation that only exists because the text sits inside a method, so the literal reads like the document it represents — and the string methods added from 11 to 15 (`strip`, `isBlank`, `lines`, `repeat`, `indent`, `transform`, `formatted`, `stripIndent`, `translateEscapes`) give you the operations that `trim` and `+` never did.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> The text block below has its closing `"""` on its own line, indented four spaces less than the content. How many leading spaces does each content line keep, and does the string end with a newline? What changes if you move the closing `"""` to the end of the last content line?

## Definition

A **text block** is a string literal that begins with `"""` followed by a line terminator and ends with `"""`; its content is every line between. Previewed in [[Java 13]] (JEP 355) and 14 (JEP 368), final in [[Java 15]] (JEP 378). The compiler processes the raw content in three steps: (1) normalise line terminators to `\n`; (2) remove **incidental whitespace** — compute the minimum indentation over all non-blank lines *and* the closing-delimiter line, strip that many leading spaces from every line, and strip all trailing whitespace from every line; (3) interpret escape sequences last, which is what makes `\s` (a space that survives trailing-whitespace stripping) and `\<newline>` (join the next line, no newline emitted) useful; `\"""` escapes a triple quote inside the block. The result is an ordinary `String` — same type, same interning, same immutability ([[String Internals & String Pool]]). Three instance methods arrived with it: `formatted(args...)` (`String.format` with the receiver as the format), `stripIndent()` (the compile-time indentation algorithm at run time) and `translateEscapes()`.

The surrounding methods:

| Version | Method | What it does |
|---|---|---|
| [[Java 11]] | `strip()`, `stripLeading()`, `stripTrailing()` | Unicode-aware whitespace removal (`trim` only removes ≤ U+0020) |
| 11 | `isBlank()` | empty or only whitespace |
| 11 | `lines()` | `Stream<String>` split on line terminators, no trailing empty line |
| 11 | `repeat(n)` | concatenate `n` copies |
| [[Java 12]] | `indent(n)` | add (or, if negative, remove up to) `n` spaces per line, normalise terminators, ensure a trailing `\n` |
| 12 | `transform(f)` | apply a `Function<String, R>` in a chain |
| [[Java 15]] | `formatted(args)`, `stripIndent()`, `translateEscapes()` | text-block companions |
| [[Java 21]] | `indexOf(ch, from, to)`, `splitWithDelimiters`, `StringBuilder.repeat` | range search, keep delimiters, builder-level repeat |

**String templates** (`STR."Hello \{name}"`) were previewed in 21 and 22 (JEP 430, 459) and **withdrawn in [[Java 23]]**; do not plan on them.

## Problem solved

Before 15 a multi-line SQL statement or JSON fixture was a chain of `"..." +` with `\n` and escaped quotes, impossible to copy out and run, and a source of bugs every time someone forgot the space at the end of a line. Text blocks make the literal *look like the content*, and the incidental-whitespace rule means the content can be indented to match the surrounding code without the indentation leaking into the string. The 11/12 methods close long-standing gaps — `trim` not handling non-ASCII whitespace, no way to repeat or check blankness without Apache Commons, `split("\n")` returning a trailing empty string that `lines()` does not.

## How it works

The compiler reads the raw lines, drops the first (the one after the opening delimiter, which must be empty) and determines the *significant* lines: all non-blank content lines plus the last line if it holds the closing delimiter. The minimum leading whitespace across those lines is the incidental indentation; it is removed from every line, then trailing whitespace is removed, then lines are joined with `\n`. Because the closing delimiter counts, placing it at column 0 keeps all content indentation, and placing it under the content strips exactly that. A closing delimiter on its own line contributes a final `\n`; a closing delimiter at the end of the last content line does not. Only after this does escape processing run, which is why `\s` placed at the end of a line keeps its space and why `\<newline>` can continue a long line. Tabs and spaces are both "whitespace" for the algorithm but are not equated — a block indented with tabs on one line and spaces on another strips nothing, and javac warns about inconsistent indentation.

```mermaid
flowchart TD
    raw["raw lines between the delimiters"] --> lt["normalise line terminators to LF"]
    lt --> sig["significant lines: non-blank content<br/>plus the closing-delimiter line"]
    sig --> min["min leading whitespace = incidental"]
    min --> strip["remove it from every line;<br/>strip trailing whitespace"]
    strip --> join["join with LF; trailing LF only if<br/>the closing delimiter is on its own line"]
    join --> esc["interpret escapes last:<br/>backslash-s, backslash-newline, quotes"]
    esc --> str["ordinary String constant"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Text Blocks & String Methods — How it works.excalidraw]]
> [[Text Blocks & String Methods — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## Code

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

class TextFacts {
    // content starts on the line after the opening delimiter; the least-indented line (including the
    // closing delimiter's line) decides how much incidental indentation is stripped
    static final String JSON = """
        {
          "account": "%s",
          "amount": %d
        }
        """;                                                          // closing on its own line: trailing newline kept

    static final String SQL = """
        SELECT id, balance
          FROM accounts
         WHERE tenant = ?""";                                         // closing on the last line: no trailing newline

    // \<newline> joins lines; \s keeps a trailing space that would otherwise be stripped
    static final String ONE_LINE = """
        first part \
        second part""";
    static final String PADDED = """
        name:\s
        """;

    public static void main(String[] args) {
        System.out.print(JSON.formatted("acc9", 500));                // formatted (15) = String.format on the receiver
        System.out.println(SQL.lines().count());                      // 3   (lines, 11)
        System.out.println(ONE_LINE);                                 // first part second part
        System.out.println(PADDED.length());                          // 7 = "name: " + newline

        // 11: strip (Unicode-aware, unlike trim), isBlank, repeat
        System.out.println("  x ".strip().length() + " " + "  x ".trim().length()); // 1 2
        System.out.println("   ".isBlank() + " " + "-".repeat(5));    // true -----

        // 12: indent (adds n spaces, normalises line endings, always ends with \n), transform (apply in a chain)
        System.out.print("a\nb".indent(2));                           // "  a\n  b\n"
        System.out.println("42".transform(Integer::parseInt) + 1);    // 43

        // 15: stripIndent and translateEscapes do at runtime what the compiler does to a text block
        System.out.print("    x\n      y".stripIndent());             // "x\n  y": 4 spaces removed from each line
        System.out.println();
        System.out.println("    x\n".stripIndent().length());         // 6: the empty last line counts, nothing stripped
        System.out.println("tab\\tsep".translateEscapes());           // tab<TAB>sep

        // 21: indexOf with a range, StringBuilder.repeat
        System.out.println("banana".indexOf('a', 2, 4));              // 3
        System.out.println(new StringBuilder().repeat("ab", 2));      // abab
        // split with a negative limit keeps trailing empties; the default drops them
        System.out.println(Arrays.toString("a,b,,".split(",", -1)));  // [a, b, , ]
        System.out.println("a,b,,".split(",").length);                // 2
    }
}
```

The predict question's answer: with the closing delimiter four spaces *left* of the content, every content line keeps four leading spaces and the string ends with `\n`. Move the delimiter onto the last content line and the content lines become the only significant ones, so all common indentation is stripped and there is no trailing newline. (`JSON` and `SQL` above show both.)

**Spot the bug:** a text block holding a Markdown table where one row ends in two spaces to force a line break — the compiler strips trailing whitespace from every line, so the spaces are gone. Write `\s\s` at the end of that line (or `\040`), and remember `stripIndent()` at run time does the same thing with the extra wrinkle that an empty last line (a string ending in `\n`) counts as the least-indented line, so nothing is stripped.

## Pitfalls

> [!warning] Common mistakes
> - **Invisible trailing whitespace.** Stripped silently; use `\s` for a significant trailing space. Editors that trim on save and the compiler agree, so the bug only shows when the content *needed* the space (fixed-width formats, Markdown line breaks).
> - **Closing delimiter position.** On its own line → trailing `\n` and it participates in the indentation computation; at the end of the content → no trailing newline. People get an extra blank line in logs or an extra newline in a hash input because of this.
> - **Mixed tabs and spaces.** No common prefix means no stripping, and the indentation leaks into the string; javac warns, builds with `-Werror` fail.
> - **`+` inside a text block for parameters.** `"""…""" + id + """…"""` reintroduces the concatenation mess; use `formatted` for fixtures, and for SQL use a parameterised query — never `formatted` with user input ([[Spring Data JPA Repositories]]).
> - **`formatted` with `%` in the content.** A literal `%` in JSON or a URL-encoded string breaks `formatted`; escape as `%%` or use `replace`.
> - **Assuming platform line endings.** Content is always `\n`, regardless of the source file's line endings; a Windows-expecting consumer gets `\n` anyway. `indent` and `stripIndent` also normalise to `\n`.
> - **`trim()` versus `strip()`.** `trim` removes only characters ≤ U+0020, so a non-breaking or ideographic space survives; `strip` uses `Character.isWhitespace` (which still does *not* treat U+00A0 non-breaking space as whitespace).
> - **`split` dropping trailing empties.** `"a,b,,".split(",")` gives two elements; pass `-1` as the limit to keep them. `lines()` likewise omits a trailing empty line — by design.
> - **`repeat` with large counts.** `"x".repeat(Integer.MAX_VALUE)` throws `OutOfMemoryError`; validate counts that come from input.
> - **String templates.** Code written against the 21/22 preview (`STR."…"`) does not compile on 23+; the feature was withdrawn.

## Performance notes

A text block is a compile-time constant like any literal: one entry in the constant pool, interned, and (if the expression is constant) folded with adjacent concatenations. `formatted` is `String.format`, which parses the format string each call and is slow relative to concatenation or `StringBuilder` — fine for fixtures, error messages and logs that are not on the hot path, wrong for a per-record serialiser. `strip`, `isBlank` and `lines` are O(n) scans with no allocation beyond the result; `lines()` returns a lazy stream over the string. `repeat` allocates once at the final size. `indent` and `stripIndent` build through `lines()` and a `StringBuilder`; use them in test setup and templating, not in request handlers. Since [[Java 9]] strings are Latin-1 compact where possible, so a text block containing only ASCII takes one byte per character ([[String Internals & String Pool]]).

## How it shows up at work

Text blocks earn their keep in three places in the Boot 3 services. Test fixtures: a `@WebMvcTest` sends a JSON body written as a text block with `formatted` for the ids, and `JsonAssert`/`assertThatJson` compares against another ([[Testing Spring Applications]]). Native queries: `@Query(value = """ SELECT … """, nativeQuery = true)` on a repository method reads like SQL and diffs cleanly — with `?1` / `:param` placeholders, never `formatted`. Kafka test payloads and partner-API stubs in WireMock mappings are the same pattern. `isBlank` replaced `StringUtils.isBlank` from Commons in the validators; `strip` fixed a partner's non-breaking-space-padded names that `trim` passed through; `lines()` parses the multi-line responses one S2S callback returns; `repeat` builds the masked account numbers in logs (`"*".repeat(len - 4) + last4`). A multi-line log message is still better as structured fields than as a text block.

## Interview questions

1. **What is a text block and when did it arrive?** A multi-line string literal between `"""` delimiters with compile-time removal of incidental indentation; preview in 13/14, final in 15 (JEP 378).
2. **How is incidental whitespace determined?** The minimum leading whitespace across non-blank content lines plus the closing-delimiter line is stripped from every line; trailing whitespace is removed from every line.
3. **What do `\s` and `\<newline>` do?** `\s` is a space that survives trailing-whitespace stripping; backslash-newline joins the next line without a newline. Escapes are processed after stripping.
4. **Does the result end with a newline?** Only if the closing delimiter is on its own line.
5. **`trim` versus `strip`?** `trim` removes ≤ U+0020; `strip` uses `Character.isWhitespace` (Unicode-aware). Both are 11-era answers.
6. **What does `formatted` do?** `String.format(this, args)`; it arrived with text blocks in 15.
7. **Name the Java 11 and 12 string methods.** 11: `strip*`, `isBlank`, `lines`, `repeat`; 12: `indent`, `transform`.
8. **What happened to string templates?** Previewed in 21 and 22 (`STR."…"`), withdrawn in 23 pending a redesign.

## Related

### Prerequisites
- [[String Internals & String Pool]] — compact strings, interning, immutability
- [[Immutability in Java]] — why every method returns a new string

### Builds on this
- [[Streams API]] — `lines()` and `chars()` feed pipelines
- [[Lambdas & Functional Interfaces]] — `transform` takes a `Function`
- [[Java 11]], [[Java 12]], [[Java 13]], [[Java 15]], [[Java 21]], [[Java 23]] — the string methods, previews, final, 21 additions, templates withdrawn

Sources: https://openjdk.org/jeps/378 · https://openjdk.org/jeps/355 · https://openjdk.org/jeps/430 · https://docs.oracle.com/en/java/javase/21/docs/api/java.base/java/lang/String.html

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the strip-indent algorithm (significant lines, minimum indent, trailing strip, escapes last) on a whiteboard
- [ ] I can say what the closing delimiter position changes and what `\s` is for
- [ ] I can list the 11, 12 and 15 string methods and the `trim`/`strip` difference
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Do any of our native `@Query` text blocks use `formatted` or concatenation with request data?
- [ ] Which validators still use `trim().isEmpty()` where `isBlank()` or `strip()` is the correct Unicode-aware check?
