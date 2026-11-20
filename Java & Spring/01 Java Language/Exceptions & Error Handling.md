---
title: "Exceptions & Error Handling"
type: concept
category: Java Language
tags: [concept, java]
aliases: [Checked exceptions, Unchecked exceptions, try-with-resources, Suppressed exceptions, Stack trace cost]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Exception Handling & ProblemDetail]]", "[[@Transactional Internals]]", "[[Spring Kafka Error Handling, Retries & DLT]]", "[[Sealed Classes]]", "[[Optional]]", "[[JIT, Bytecode & the Interpreter]]", "[[Java 14]]", "[[CompletableFuture]]", "[[Executors & Thread Pools]]"]
summary: "Java's exception model separates recoverable checked exceptions (declared, enforced by the compiler) from unchecked RuntimeExceptions and Errors; the mechanics that matter in practice are try-with-resources with suppressed exceptions, the cost of fillInStackTrace, the JIT's stackless fast-throw optimisation, interruption discipline, and the framework rules built on top — Spring rolls back only on unchecked exceptions by default, translates persistence exceptions, and maps the rest to ProblemDetail — plus the modern alternative of sealed result types for expected outcomes."
created: 2026-11-04
updated: 2026-11-04
---

# Exceptions & Error Handling

> [!abstract] In one sentence
> An exception unwinds the stack to the nearest matching `catch`, carrying a stack trace captured at construction; checked exceptions make callers acknowledge recoverable failures, unchecked ones signal bugs and infrastructure faults, and the engineering is in the edges — resources closed in the right order, interrupts preserved, causes chained, stack-trace cost kept out of hot paths, and transaction/retry rules that key on exception type.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `@Transactional public void transfer() throws InsufficientFundsException { debit(); credit(); }` — `credit()` throws the checked `InsufficientFundsException`. Is the debit rolled back? And what does `finally { return; }` do to an exception in flight?

## Definition

Every throwable extends `Throwable`, which splits into `Error` (JVM-level: `OutOfMemoryError`, `StackOverflowError`, `NoClassDefFoundError` — do not catch), `Exception` and its subclass `RuntimeException`. **Checked** exceptions are `Exception` subtypes that are not `RuntimeException`: a method must declare them with `throws` or handle them, enforced by the compiler. **Unchecked** exceptions (`RuntimeException` subtypes and `Error`s) propagate without declaration. A `Throwable` carries a message, a **cause** (chaining, `initCause` or the constructor), a **stack trace** captured by `fillInStackTrace()` in the constructor, and since Java 7 a list of **suppressed** exceptions. Java 7 also added **try-with-resources** (any `AutoCloseable`, closed in reverse order, close exceptions suppressed under the primary) and **multi-catch** (`catch (IOException | SQLException e)`, where `e` is effectively final). [[Java 14]] (JEP 358) added helpful `NullPointerException` messages that name the null variable.

## Problem solved

Return codes get ignored and conflated with values; exceptions make failure impossible to ignore silently and keep the happy path linear. Checked exceptions encode "this can fail in a way a correct caller should handle" (a file missing, a network partition) into the method's type, which is valuable for a library and expensive for a layered application, where every layer re-declares or wraps them — the reason Spring converted JDBC's checked `SQLException` into the unchecked `DataAccessException` hierarchy and why most modern Java code uses unchecked exceptions for everything except API boundaries that genuinely expect the caller to recover. For *expected* outcomes (validation failed, insufficient funds) the current alternative is a sealed result type ([[Sealed Classes]]) that the compiler forces the caller to switch over, keeping exceptions for the exceptional.

## How it works

`throw` creates (usually) and raises the object; the JVM walks the current method's exception table for a handler covering the current bytecode index; if none matches, it pops the frame and repeats. `finally` blocks compile to duplicated code on every exit path plus a catch-all handler that rethrows. The expensive part is *constructing* the exception: `fillInStackTrace` walks the whole stack (1–20 µs depending on depth), not the throw itself. The JIT exploits that: when a compiled method throws the same implicit exception (`NullPointerException`, `ArrayIndexOutOfBoundsException`, `ArithmeticException`, `ClassCastException`) repeatedly, it substitutes a preallocated, **stackless** instance — the "fast throw" optimisation (`-XX:-OmitStackTraceInFastThrow` disables it), which is why production logs sometimes show an NPE with no stack trace ([[JIT, Bytecode & the Interpreter]]).

```mermaid
flowchart TD
    t["throw e (construct:<br/>fillInStackTrace)"] --> tbl{"handler in this<br/>frame's exception table?"}
    tbl -->|"yes"| run["run catch block"]
    tbl -->|"no"| fin{"finally in frame?"}
    fin -->|"yes"| runfin["run finally, then rethrow"]
    fin -->|"no"| pop["pop frame, unwind"]
    runfin --> pop
    pop --> tbl
    run --> after["continue after try"]
    pop -->|"no frames left"| ueh["Thread.UncaughtExceptionHandler<br/>thread dies"]
    twr["try-with-resources"] --> close["close() in reverse order"]
    close -->|"close throws while<br/>body threw"| supp["addSuppressed on primary"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Exceptions & Error Handling — How it works.excalidraw]]
> [[Exceptions & Error Handling — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The predict question's first half: `@Transactional` ([[@Transactional Internals]]) rolls back for `RuntimeException` and `Error` only; a checked exception *commits* the debit unless you add `rollbackFor = InsufficientFundsException.class` or make it unchecked. The second half: a `return` (or `throw`) in `finally` discards the exception in flight — the method returns normally and the failure vanishes; never exit a `finally` abruptly.

**Interruption** is a cooperative mechanism, not an exception per se: `Thread.interrupt()` sets a flag; blocking JDK methods check it and throw `InterruptedException`, *clearing* the flag. If you catch it and cannot propagate, call `Thread.currentThread().interrupt()` to restore the flag so the pool or `StructuredTaskScope` above you can see the cancellation ([[Executors & Thread Pools]]). `ExecutionException` (from `Future.get`) and `CompletionException` (from `CompletableFuture.join`) wrap the task's exception; unwrap with `getCause()` ([[CompletableFuture]]).

**Sneaky throws**: because `throws T` on a generic method erases, `static <E extends Throwable> void sneaky(Throwable t) throws E { throw (E) t; }` throws a checked exception without declaring it. Lombok's `@SneakyThrows` does this. Useful in lambdas, surprising to callers.

## Code

```java
import java.io.*;
import java.util.*;
import java.util.concurrent.*;

class ExceptionFacts {
    // domain exception: unchecked, carries data, and skips the stack trace when thrown in bulk
    static final class InsufficientFunds extends RuntimeException {
        final long shortfallPaise;
        InsufficientFunds(long shortfallPaise) {
            super("short by " + shortfallPaise, null, false, false);   // no suppression, no stack trace
            this.shortfallPaise = shortfallPaise;
        }
    }

    // expected outcome as a sealed result instead of an exception
    sealed interface Debit permits Debit.Ok, Debit.Declined {
        record Ok(long newBalance) implements Debit {}
        record Declined(String reason) implements Debit {}
    }

    static Debit debit(long balance, long amount) {
        return amount <= balance ? new Debit.Ok(balance - amount) : new Debit.Declined("insufficient");
    }

    // try-with-resources: both closed in reverse order; a close() failure is suppressed under the primary
    static String firstLine(File f) throws IOException {
        try (var in = new FileInputStream(f); var r = new BufferedReader(new InputStreamReader(in))) {
            return r.readLine();
        }
    }

    // wrap with cause, never swallow; restore the interrupt flag
    static <T> T awaitQuietly(Future<T> f) {
        try {
            return f.get(2, TimeUnit.SECONDS);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();                         // keep the cancellation visible
            throw new IllegalStateException("interrupted while waiting", e);
        } catch (ExecutionException e) {
            throw new IllegalStateException("task failed", e.getCause());  // unwrap the real failure
        } catch (TimeoutException e) {
            f.cancel(true);
            throw new IllegalStateException("timed out", e);
        }
    }

    @SuppressWarnings("unchecked")
    static <E extends Throwable> void sneaky(Throwable t) throws E { throw (E) t; }

    static Optional<Integer> parse(String s) {                 // exceptions are not control flow
        try { return Optional.of(Integer.parseInt(s)); }
        catch (NumberFormatException e) { return Optional.empty(); }
    }

    static int finallyTrap() {
        try { throw new IllegalStateException("lost"); }
        finally { return 42; }                                  // compiles; the exception is discarded
    }
}
```

**Spot the bug:** `catch (Exception e) { log.error("failed"); throw new ServiceException("failed"); }` — the cause is dropped, so the stack trace points at the catch block and the original `SQLException` message is gone. Always pass `e` as the cause, and log *or* throw, not both (double logging is how one error becomes four pages).

## Pitfalls

> [!warning] Common mistakes
> - Catching `Exception` or `Throwable` broadly and continuing: `OutOfMemoryError` and `InterruptedException` get swallowed. Catch what you can handle.
> - Swallowing `InterruptedException` without restoring the flag — the thread pool or scope never learns it was cancelled.
> - Logging and rethrowing at every layer; one failure, five stack traces.
> - Using exceptions for expected flow (`parseInt` in a loop over user input, `NoSuchElementException` as "not found"). Each throw costs a stack walk; use `Optional`, a result type or a check.
> - `finally` with `return`/`throw`: hides the real exception.
> - Closing resources manually in `finally` and losing the primary exception when `close()` throws — try-with-resources handles the ordering and suppression.
> - `@Transactional` with checked exceptions: commits. Declare `rollbackFor` or use unchecked.
> - Custom exceptions without a cause constructor; later you cannot chain.
> - Catching `NullPointerException` to handle "missing" — fix the null, and read the helpful NPE message (`Cannot invoke "String.length()" because "name" is null`).

## Performance notes

Throwing an exception whose stack trace was captured is ~1 000–10 000× slower than a normal return because of the stack walk, roughly linear in stack depth (Spring stacks are deep). The *throw and catch* without construction is cheap, and the stackless constructor (`writableStackTrace=false`) makes a domain exception nearly free, at the cost of debuggability — appropriate for high-frequency expected failures like rate-limit rejections. The JIT's fast-throw substitution kicks in only for implicit JVM exceptions. `try` blocks cost nothing on the happy path: exception tables are consulted only when something is thrown.

## How it shows up at work

In a Boot 3 service the exception flow is: repository throws Hibernate/JDBC exceptions → Spring translates to `DataAccessException` subtypes (`DataIntegrityViolationException` for a unique-key clash) → `@Transactional` marks rollback → `@ControllerAdvice` maps to `ProblemDetail` with a status ([[Exception Handling & ProblemDetail]]). For Kafka consumers the exception type decides retry versus dead-letter: `DefaultErrorHandler` retries with backoff and `addNotRetryableExceptions(DeserializationException.class, ValidationException.class)` sends poison records straight to the DLT ([[Spring Kafka Error Handling, Retries & DLT]]). The `InsufficientFunds`-style stackless exception matters in the ledger where a declined debit is a normal event thousands of times a minute, and the sealed `Debit` result is the cleaner design. For SQS + Lambda, an uncaught exception returns the message to the queue after the visibility timeout; a caught-and-logged one deletes it — the exception *is* the retry signal. Datadog's error tracking groups by exception type and top frame, which is another reason to keep causes attached.

## Interview questions

1. **Checked versus unchecked — when do you use each?** Checked for recoverable conditions a caller should handle at an API boundary; unchecked for programming errors and infrastructure faults; most application code uses unchecked plus explicit result types.
2. **What does try-with-resources guarantee?** Resources closed in reverse order whether or not the body throws; exceptions from `close()` are attached as suppressed to the primary.
3. **Why is throwing expensive?** `fillInStackTrace` walks the stack at construction; disable it with the four-argument `Throwable` constructor for high-frequency domain exceptions.
4. **What is the fast-throw optimisation?** The JIT replaces repeatedly thrown implicit exceptions (NPE, AIOOBE, …) with a preallocated stackless instance; `-XX:-OmitStackTraceInFastThrow` turns it off.
5. **What does `@Transactional` do on a checked exception?** Commits by default; rollback only for `RuntimeException`/`Error` unless `rollbackFor` says otherwise.
6. **How do you handle `InterruptedException`?** Propagate it, or restore the interrupt flag and throw/return.
7. **What happens with `return` in `finally`?** It overrides any exception or return value in flight — the exception is lost.
8. **How does "sneaky throw" work?** A generic `throws E` erases, so a checked exception can be thrown without declaration via an unchecked cast.

## Related

### Prerequisites
- [[JIT, Bytecode & the Interpreter]] — exception tables and fast-throw
- [[Java 14]] — helpful NullPointerExceptions

### Builds on this
- [[Sealed Classes]] and [[Optional]] — alternatives for expected outcomes
- [[@Transactional Internals]] — rollback rules keyed on exception type
- [[Exception Handling & ProblemDetail]] — mapping to HTTP responses
- [[Spring Kafka Error Handling, Retries & DLT]] — retryable versus fatal
- [[CompletableFuture]] and [[Executors & Thread Pools]] — wrapped exceptions and interruption

Sources: https://openjdk.org/jeps/358

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can explain try-with-resources ordering and suppression on a whiteboard
- [ ] I can say what `@Transactional` and Spring Kafka do with each exception kind
- [ ] I can explain why construction, not throwing, is the cost and how to avoid it
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our `@Transactional` methods declare checked exceptions without `rollbackFor`?
- [ ] Do any of our Kafka error handlers retry on exceptions that can never succeed (deserialisation, validation)?
