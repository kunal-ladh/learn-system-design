---
title: "String Internals & String Pool"
type: concept
category: Java Internals
tags: [concept, java-internals]
aliases: [String pool, intern, Compact strings, String concatenation]
priority: high
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Immutability in Java]]", "[[equals & hashCode Contract]]", "[[HashMap Internals]]", "[[Text Blocks & String Methods]]", "[[JIT, Bytecode & the Interpreter]]", "[[Object Layout & Compact Headers]]", "[[Java 9]]"]
summary: "A String is an immutable object over a byte[] with a coder flag (LATIN1 or UTF16, compact strings since Java 9) and a cached hash; string literals are interned in a JVM-wide pool so == works for literals and only literals; intern() canonicalises at runtime; and since Java 9 the + operator compiles to an invokedynamic call that the JVM links to the best concatenation strategy — the facts behind every == vs equals question, every StringBuilder-in-a-loop review comment and the memory profile of a service full of IDs."
created: 2026-11-04
updated: 2026-11-04
---

# String Internals & String Pool

> [!abstract] In one sentence
> Strings are immutable so they can be shared, pooled, cached-hashed and used as keys without defensive copies; the pool is a hash table of canonical instances that the class loader fills with literals and `intern()` extends at runtime; and the representation (one byte per Latin-1 character since Java 9) plus the compile-time strategy for `+` decide how much memory and CPU a string-heavy service spends.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `String a = "ab"; String b = "a" + "b"; String c = "a"; String d = c + "b";` — which of `a == b`, `a == d`, `a == d.intern()` are true, and which one changes if `c` is declared `final`?

## Definition

`java.lang.String` is a `final` class holding a `private final byte[] value`, a `private final byte coder` (0 = LATIN1, 1 = UTF16), and a `private int hash` cache (plus `hashIsZero` since Java 13 so that a genuinely zero hash is not recomputed). The **string pool** (string table) is a native hash table inside the JVM, holding one canonical `String` per distinct character sequence; since Java 7 the `String` objects it references live on the normal heap (before that in PermGen). The compiler puts every string literal and every compile-time constant expression into the class file's constant pool; when the class is resolved, each becomes a pool entry, so two literals with the same content anywhere in the JVM are the same object. `String.intern()` returns the pool's canonical instance for a runtime string, adding it if absent.

## Problem solved

Strings are the most common object in almost every Java heap (20–40 % of a Spring service's live set), used as keys, identifiers, log lines and wire formats. Immutability makes them safe to share across threads without synchronisation and lets `hashCode` be computed once and cached — which is what makes `HashMap<String, …>` fast ([[HashMap Internals]]). The pool removes duplicate literals; compact strings (JEP 254, [[Java 9]]) halved the footprint of ASCII-only strings, which is most of them; and `invokedynamic` concatenation (JEP 280, Java 9) let the JVM pick the fastest strategy per call site without recompiling the world.

## How it works

**Layout.** A Latin-1 `"ledger-42"` on a 64-bit JVM with compressed oops is a `String` object (12-byte header + 4-byte `value` reference + 4-byte `hash` + 1 byte `coder` + 1 byte `hashIsZero` + padding = 24 bytes) plus a `byte[9]` (16-byte header + 9 + padding = 32 bytes): 56 bytes for nine characters. Before Java 9 it was a `char[]` at two bytes per character. A string containing one non-Latin-1 character (an emoji, `₹`) switches the *whole* string to UTF16 at two bytes per `char`. `-XX:-CompactStrings` disables it; nobody should.

**The pool.** `-XX:StringTableSize` (65536 buckets by default since 7u40) sizes the table; it rehashes under load. `jcmd <pid> VM.stringtable` prints its statistics. Interning everything is a classic mistake: a service that interns every request ID fills the pool with values that are never equal to anything, and pool entries are only collected when the `String` is unreachable, so the table grows and lookups slow down.

**Concatenation.** Before Java 9, `javac` turned `a + b + c` into `new StringBuilder().append(a).append(b).append(c).toString()`. Since Java 9 it emits a single `invokedynamic` to `StringConcatFactory.makeConcatWithConstants`, which at link time generates a `MethodHandle` that computes the exact final length and writes the bytes once. The upshot: a single `+` expression is now as fast as or faster than a hand-written `StringBuilder`; a `+=` **in a loop** still allocates a new string per iteration and is still O(n²). See [[JIT, Bytecode & the Interpreter]] for the `invokedynamic` mechanism.

```mermaid
flowchart LR
    lit["literal 'ab' in class file"] -->|"class resolution"| pool[("String pool<br/>native hash table")]
    fold["'a' + 'b' folded by javac"] --> lit
    rt["c + 'b' at runtime<br/>invokedynamic concat"] --> heap["new String on heap"]
    heap -->|"intern()"| lookup{"in pool?"}
    lookup -->|"yes"| pool
    lookup -->|"no: add"| pool
    pool --> same["== compares references:<br/>pool entries are shared"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[String Internals & String Pool — How it works.excalidraw]]
> [[String Internals & String Pool — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Answering the predict question.** `a == b` is true: `"a" + "b"` is a compile-time constant, folded to `"ab"` and pooled. `a == d` is false: `c` is a variable, so `c + "b"` runs at runtime and allocates. `a == d.intern()` is true. If `c` is `final String c = "a";` it becomes a constant variable, `c + "b"` folds at compile time, and `a == d` becomes true — the kind of detail that explains why `==` on strings "sometimes works".

**Hashing.** `hashCode` is `s[0]*31^(n-1) + … + s[n-1]`, computed lazily and cached; `"Aa"` and `"BB"` collide (both 2112), and the function is weak enough that attacker-chosen keys can collide deliberately, which is why `HashMap` treeifies long bins ([[HashMap Internals]]).

## Code

Behaviour you should be able to predict without running it: identity vs equality, interning, the cost of `+=` in a loop, and compact-string footprint.

```java
import java.util.*;

class StringFacts {
    static boolean[] identity() {
        String a = "ab";
        String b = "a" + "b";              // constant expression: folded, pooled
        String c = "a";
        String d = c + "b";                // runtime concat: new object
        final String e = "a";
        String f = e + "b";                // constant variable: folded, pooled
        return new boolean[] { a == b, a == d, a == d.intern(), a == f, a.equals(d) };
        // {true, false, true, true, true}
    }

    static String joinSlow(List<String> parts) {   // O(n^2): a new String per iteration
        String s = "";
        for (String p : parts) s += p;
        return s;
    }

    static String joinFast(List<String> parts) {   // O(n): one buffer, one copy at the end
        StringBuilder sb = new StringBuilder(parts.size() * 8);
        for (String p : parts) sb.append(p);
        return sb.toString();
    }

    static String joinIdiomatic(List<String> parts) { return String.join("", parts); }

    static String line(String id, long amountPaise, String currency) {
        return "ledger[" + id + "] " + amountPaise + " " + currency;  // one indy call: do not "optimise" this
    }

    static boolean isLatin1(String s) {            // what compact strings decide per string
        return s.chars().allMatch(ch -> ch < 256);
    }
}
```

**Spot the bug:** `if (status == "ACTIVE")` on a value read from the database or Kafka — never pooled, always false, and the test suite passes because the fixture uses a literal. Use `equals`, or an enum.

## Performance characteristics

| Operation | Cost | Note |
|---|---|---|
| `equals` | O(min length) with early exit on length and identity | compares `coder` then bytes |
| `hashCode` | O(n) once, then O(1) | cached in the object |
| `intern()` | hash lookup in a native table, O(1) average | table rehashes; unbounded growth hurts |
| `+` expression (Java 9+) | one allocation of exact size | `invokedynamic`, length computed first |
| `+=` in loop | O(n²) total | use `StringBuilder` or `String.join` |
| `substring` | O(k) copy since 7u6 | no shared backing array any more |
| Latin-1 footprint | 1 byte/char + 56 bytes overhead for short strings | UTF16 doubles the array for one non-Latin-1 char |
| String deduplication | background, G1/ZGC/Shenandoah | `-XX:+UseStringDeduplication` shares `byte[]`s of equal strings, not the `String`s |

## Pitfalls

> [!warning] Common mistakes
> - `==` on strings that are not both literals. It is right only by accident, and the accident ends when a value arrives from I/O.
> - `intern()` as a memory optimisation for unbounded data: it turns a GC-managed problem into a native-table problem. Prefer `-XX:+UseStringDeduplication` (G1 since 8u20, ZGC and Shenandoah since 18) which deduplicates the backing arrays of long-lived equal strings without touching your code.
> - Rewriting `a + b + c` into `StringBuilder` chains "for performance": since Java 9 the compiler's `invokedynamic` is at least as good and far more readable. The only loop case matters.
> - Treating `length()` as character count: it is the number of UTF-16 code units; an emoji is two. Use `codePointCount` for user-visible length.
> - `String.format` in a hot path: ~10–50× slower than concatenation (parses the format each call). Fine for logs that are filtered out *before* formatting (use SLF4J `{}` placeholders), terrible inside a loop.
> - `new String("x")` is never useful; it only defeats the pool.

## How it shows up at work

Your services are string-heavy in a specific way: UUID request IDs, account numbers, JSON keys in Jackson, Kafka record keys and headers, MDC values, and the SQL text HikariCP hands to the driver. In a heap dump of a Boot 3 service, `byte[]` under `String` is the largest class by retained size, and most of them are Latin-1 — compact strings is why upgrading from 8 to 11/17 cut heap by 10–20 % with no code change. Jackson 2 and 3 intern JSON field names by default (`InternCanonicalFieldNames`), which is good for a fixed schema and harmful for maps keyed by user data; Jackson 3 ([[Jackson 3 in Spring Boot 4]]) keeps the canonicalisation but disables interning by default. For log lines, SLF4J's `log.debug("order {} ok", id)` defers concatenation until the level check passes; `log.debug("order " + id + " ok")` concatenates first. Enabling `-XX:+UseStringDeduplication` on a consumer service whose records carry the same tenant and currency strings millions of times is a free win worth measuring in `jcmd VM.stringdedup_statistics` (Java 18+).

## Interview questions

1. **Why is `String` immutable?** Safe sharing across threads, safe use as a map key and in the pool, cacheable hash, and security (a path or class name cannot be changed after validation).
2. **What is the string pool and where does it live?** A JVM-wide table of canonical `String` instances for literals and interned strings; the table is native, the objects are on the heap since Java 7.
3. **When is `==` true for two strings?** When both references point to the same object: both literals or compile-time constants, or both interned. Otherwise use `equals`.
4. **What are compact strings?** Since Java 9 a `byte[]` plus a `coder` byte stores Latin-1 text at one byte per character and switches to UTF-16 only if needed, halving the footprint of most strings.
5. **How is `+` compiled?** Before 9: `StringBuilder` chain. Since 9: one `invokedynamic` to `StringConcatFactory`, linked to an exact-size strategy at runtime.
6. **Why is `+=` in a loop slow and what do you use?** Each iteration copies the whole accumulated string: O(n²). Use `StringBuilder`, `String.join` or `Collectors.joining`.
7. **How does `hashCode` work and why does it matter for `HashMap`?** Polynomial with base 31, cached after first use; weak collisions are why `HashMap` treeifies long bins ([[HashMap Internals]]).
8. **What is string deduplication?** A GC feature that makes equal long-lived strings share one `byte[]`; enabled with `-XX:+UseStringDeduplication`, no code change.

## Related

### Prerequisites
- [[Immutability in Java]] — why immutable objects can be shared and cached
- [[Object Layout & Compact Headers]] — the 12/16-byte headers in the footprint arithmetic

### Builds on this
- [[HashMap Internals]] — strings as keys, cached hashes, treeified bins
- [[equals & hashCode Contract]] — the contract `String` implements
- [[Text Blocks & String Methods]] — the API surface added in 11–15
- [[JIT, Bytecode & the Interpreter]] — `invokedynamic`
- [[Boxing, Integer Cache & Numeric Pitfalls]] — the other famous `==` trap
- [[Java 9]] — compact strings and indy concatenation

Sources: https://openjdk.org/jeps/254 · https://openjdk.org/jeps/280

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can predict `==` results for literals, constants, runtime concatenation and `intern()`
- [ ] I can explain compact strings and compute a string's footprint
- [ ] I can say what `+` compiles to in Java 8 and in Java 9+
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] In a heap dump of the customer service, what fraction of `byte[]` bytes are Latin-1 strings, and how much would `UseStringDeduplication` save?
- [ ] Which of our Jackson `ObjectMapper`s have field-name interning on, and do any deserialise user-controlled keys into maps?
