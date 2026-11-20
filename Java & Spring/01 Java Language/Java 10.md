---
title: Java 10
type: version
category: Java Language
java_version: 10
lts: false
released: "2018-03"
tags: [version, java]
aliases: [JDK 10]
priority: medium
status: not-started
confidence: 1
week: 6
last_reviewed:
next_review:
related: ["[[var & Local Type Inference]]", "[[Immutability in Java]]", "[[Java 9]]", "[[Java 11]]", "[[Java Release Timeline]]"]
summary: "Java 10 (March 2018), the first six-month release, added var for local variables (JEP 286), List/Set/Map.copyOf and the toUnmodifiable collectors, Application Class-Data Sharing, parallel full GC for G1, and the time-based version scheme — small, but var changed how everyday Java reads."
created: 2026-11-04
updated: 2026-11-04
---

# Java 10

> [!abstract] In one sentence
> Java 10 is the first release of the six-month train: `var` for local variables, `copyOf` factories and `toUnmodifiable*` collectors, Application CDS for faster startup, and G1's full GC made parallel — a short list, which is the point of the new cadence.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `var list = new ArrayList<>();` compiles. What is the static type of `list`, and why is that almost never what you wanted?

## Headline

1. **`var`** (JEP 286): local-variable type inference. Not a keyword (you can still name a variable `var`), not dynamic typing — the compiler infers the declared type from the initializer, once.
2. **Time-based release versioning** (JEP 322): feature releases every March and September, updates quarterly, version strings `10.0.1`.
3. **Application Class-Data Sharing** (JEP 310): archive your application's loaded classes for faster startup and shared memory across JVMs on the same host — the ancestor of the AOT cache in [[Java 24]] and [[Java 25]].

## Language changes

`var` is allowed for local variables with initializers, enhanced-`for` variables and `try`-with-resources variables. Not allowed: fields, method parameters, return types, `var x = null`, `var x = {1, 2}`, lambda targets (`var f = () -> 1` has no type to infer). The inferred type is the *initializer's* static type, so `var list = new ArrayList<String>()` is `ArrayList<String>`, not `List<String>`. See [[var & Local Type Inference]].

```java
import java.util.*;
import java.util.stream.*;

class Java10Language {
    public static void main(String[] args) {
        var topics = new ArrayList<String>();            // ArrayList<String>, not List<String>
        topics.add("ledger.events");
        var byLength = topics.stream().collect(Collectors.groupingBy(String::length));
        for (var entry : byLength.entrySet()) {          // Map.Entry<Integer, List<String>>
            System.out.println(entry.getKey() + " -> " + entry.getValue());
        }
        var copy = List.copyOf(topics);                  // Java 10: immutable copy
        topics.add("payments.events");
        System.out.println(copy.size() + " vs " + topics.size());   // 1 vs 2
    }
}
```

## Library & API changes

- `List.copyOf`, `Set.copyOf`, `Map.copyOf` — immutable copies that return the same instance if the argument is already one of the immutable collections ([[Immutability in Java]]).
- `Collectors.toUnmodifiableList/Set/Map`.
- `Optional.orElseThrow()` with no argument — the readable alternative to `get()`.
- Additional Unicode language-tag extensions (JEP 314).
- Root certificates in OpenJDK builds (JEP 319) — before this, OpenJDK shipped an empty `cacerts`, which broke TLS on fresh containers.

## JVM & GC changes

- **Parallel full GC for G1** (JEP 307): until 10, a G1 full GC (the fallback when concurrent cycles fail to keep up) was single-threaded; now it uses `ParallelGCThreads`. Full GCs are still the thing you tune to avoid.
- **Application CDS** (JEP 310): `-XX:ArchiveClassesAtExit` came later (13); in 10 you generate a class list and dump an archive, then `-XX:SharedArchiveFile`.
- **Thread-local handshakes** (JEP 312): the VM can run a callback on a single thread without a global safepoint — cheaper biased-lock revocation and stack sampling.
- **Garbage-collector interface** (JEP 304): internal clean-up that made adding ZGC and Shenandoah possible.
- **Experimental Graal JIT** (JEP 317): `-XX:+UnlockExperimentalVMOptions -XX:+UseJVMCICompiler`; removed from the JDK in 17 (JEP 410), returned as a separate Graal distribution.
- Heap allocation on alternative memory devices such as NV-DIMM (JEP 316).
- Single-repository JDK (JEP 296) — a build change, not a runtime one.

## Previews & incubators

| JEP | Status | What it is |
|---|---|---|
| 317 | Experimental | Graal as a Java-based JIT compiler, behind `-XX:+UseJVMCICompiler` |

No language previews yet — the preview mechanism (JEP 12) arrives in [[Java 12]].

## Removed or deprecated

- `javah` removed (JEP 313) — use `javac -h`.
- `java.security.acl` and `java.security.{Certificate, Identity, IdentityScope, Signer}` deprecated for removal.
- Policy file format: `policytool` removed.

## Migration notes

Almost nothing breaks between 9 and 10. Two things to know:

1. `var` conflicts: a class named `var` is now illegal; a variable named `var` is fine.
2. Version string `"10"`; `Runtime.version().feature()` is the right call.
3. Teams rarely ran 10 in production — it was out of support six months later. If you are on 10 today you are on an unsupported build; go to [[Java 11]] or [[Java 17]].

## Interview questions on this version

**Q1. Is `var` dynamic typing?**
No. The type is inferred at compile time from the initializer and is fixed; `var x = 1; x = "a";` fails. It is purely syntactic sugar for the declared type.

**Q2. Why is `var` not allowed for fields or parameters?**
Fields and parameters are API: their types must be readable from the declaration without an initializer, and inference across compilation units would make binary compatibility depend on implementation details.

**Q3. When does `var` hurt readability?**
When the initializer does not name the type: `var result = service.process(request);` tells the reader nothing. Fine with constructors, factories whose name says the type, and `for (var entry : map.entrySet())`.

**Q4. What does `List.copyOf` guarantee that `Collections.unmodifiableList` does not?**
`copyOf` makes a snapshot — later changes to the source are invisible. `unmodifiableList` is a read-only *view* over the live list, so the source can still change underneath it.

**Q5. What is Class-Data Sharing and why does it matter in containers?**
CDS maps pre-parsed class metadata from an archive file into memory at startup instead of loading and verifying classes, cutting startup time and letting multiple JVMs on one host share the pages. AppCDS extends that from JDK classes to your own. In Kubernetes it mostly buys faster pod startup; the AOT cache in [[Java 24]] and [[Java 25]] is the mature form.

## The road to `var`

```mermaid
flowchart LR
    n1["Java 7: diamond<br/>operator"] --> n2["Java 8: lambda<br/>parameter inference"]
    n2 --> n3["JEP 286 survey:<br/>var vs val vs auto"]
    n3 --> n4["Java 10 GA 2018-03<br/>var for locals"]
    n4 --> n5["Java 11 (JEP 323):<br/>var in lambda params"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Java 10 — The road to var.excalidraw]]
> [[Java 10 — The road to var.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).


## Related
### Prerequisites
- [[Java 9]] — the factories that `copyOf` complements
### Builds on this
- [[var & Local Type Inference]] · [[Immutability in Java]] · [[Collectors]]
### Next version
- [[Java 11]] — the LTS that most teams actually jumped to

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard
- [ ] I can name when NOT to use it
- [ ] I have solved three problems with it without hints
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Does our team have a `var` style rule, and do I agree with it?

Sources: https://openjdk.org/projects/jdk/10/ · https://openjdk.org/jeps/286 · https://openjdk.org/jeps/310 · https://openjdk.org/jeps/322
