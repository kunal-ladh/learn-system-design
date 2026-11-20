---
title: DRY, KISS & YAGNI
type: concept
category: Foundations
tags: [concept, foundations, principles]
aliases: [Don't Repeat Yourself, Keep It Simple, You Aren't Gonna Need It, Over-engineering]
summary: "Three brakes on a design: DRY removes duplicated knowledge (not duplicated lines) so a rule changes in one place; KISS keeps the simplest design that meets the stated requirements, measured by how many things a reader must hold in their head; YAGNI refuses abstractions for requirements nobody stated — together they are the antidote to the over-engineering that loses more LLD rounds than under-engineering, and they decide which patterns you leave out."
related: ["[[Design Patterns Overview]]", "[[Red Flags & Golden Phrases]]", "[[Cohesion & Coupling]]", "[[Single Responsibility Principle]]", "[[Open-Closed Principle]]", "[[Design a Logging Framework]]", "[[Design a Parking Lot]]"]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# DRY, KISS & YAGNI

> [!abstract] In one sentence
> DRY is about one source of truth per piece of knowledge (two methods that look alike but change for different reasons are *not* duplication), KISS is about the design with the fewest concepts that still meets every stated requirement, and YAGNI is the discipline of not building the abstraction until the second use arrives — in an interview they are the reasons you give for the patterns you did *not* use, which earns as much as the ones you did.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A parking lot has one vehicle type today. The candidate adds `VehicleFactory`, `AbstractVehicle`, `VehicleRegistry` and a `VehicleBuilder` "for extensibility". Which of the three principles does each class violate, and what is the one-line design that keeps the door open without building the house?

## Definition

- **DRY (Don't Repeat Yourself)** — every piece of *knowledge* (a rule, a format, a constant, a mapping) has a single authoritative representation. The unit is knowledge, not text: two `for` loops that compute different things are fine; a fee rule copied into the ticket and the report is not.
- **KISS (Keep It Simple)** — of the designs that meet the requirements, choose the one with the fewest moving parts: fewest classes, fewest indirections, fewest configuration knobs. Simplicity is measured by the reader's load, not by line count — a well-named strategy can be simpler than a switch with nine branches.
- **YAGNI (You Aren't Gonna Need It)** — do not add structure for a requirement that was not stated. Keep the *door* open (an interface where the second implementation is plausible) but do not build the *room* (the second implementation, the registry, the plugin loader). The cost of an unused abstraction is paid by every reader forever.

## Problem solved

Interviewers see two failure modes ([[Red Flags & Golden Phrases]]): under-engineering (public fields, one God class) and over-engineering (five patterns where two would do). The second is more common among prepared candidates, because preparation teaches patterns. DRY, KISS and YAGNI are the counterweight: they give you a *reason* to stop, and a sentence to say while stopping — "I'd keep pricing behind an interface because requirement 7 says it changes, but I would not add a factory for vehicles since there is one kind; if a second arrives it is a one-line enum change."

## How it works

```mermaid
flowchart TD
    q["candidate abstraction:<br/>class, interface, pattern"] --> r{"stated requirement<br/>or a second real use?"}
    r -->|"no"| y["YAGNI: leave it out,<br/>say what would trigger it"]
    r -->|"yes"| d{"does it remove a duplicated<br/>rule or a growing switch?"}
    d -->|"no"| k["KISS: the plain version<br/>is simpler for the reader"]
    d -->|"yes"| s{"is it the smallest form?<br/>enum/lambda before class/pattern"}
    s -->|"no"| shrink["use the smaller form"]
    s -->|"yes"| keep["keep it, justify in one sentence"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[DRY, KISS & YAGNI — How it works.excalidraw]]
> [[DRY, KISS & YAGNI — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Two tests settle most arguments. *The change test* (DRY): if this rule changed tomorrow, how many places would I edit? More than one → extract. *The second-use test* (YAGNI): is there a second implementation on the whiteboard or in the requirements? No → an interface at most, no factory, no registry.

## Example in Java

A logger with levels and appenders, built three ways. The first duplicates the level check in every method (DRY violation), the second adds a plugin registry nobody asked for (YAGNI), the third is the simplest design that meets "levels, several appenders, format once":

```java
import java.util.*;
import java.util.function.*;

enum Level { DEBUG, INFO, WARN, ERROR; boolean atLeast(Level min) { return ordinal() >= min.ordinal(); } }

interface Appender { void append(String line); }                     // the seam: requirement says "console, file, network"

final class Logger {
    private final Level min;
    private final List<Appender> appenders;
    private final BiFunction<Level, String, String> format;         // one place that knows the line format (DRY)

    Logger(Level min, List<Appender> appenders) {
        this(min, appenders, (lvl, msg) -> "[" + lvl + "] " + msg);
    }
    Logger(Level min, List<Appender> appenders, BiFunction<Level, String, String> format) {
        this.min = Objects.requireNonNull(min); this.appenders = List.copyOf(appenders); this.format = format;
    }

    void log(Level level, String msg) {                              // one method; debug/info/warn are conveniences, not copies
        if (!level.atLeast(min)) return;
        String line = format.apply(level, msg);
        for (Appender a : appenders) a.append(line);
    }
    void info(String msg) { log(Level.INFO, msg); }
    void error(String msg) { log(Level.ERROR, msg); }
}

final class ConsoleAppender implements Appender { public void append(String line) { System.out.println(line); } }
final class MemoryAppender implements Appender {
    final List<String> lines = new ArrayList<>();
    public void append(String line) { lines.add(line); }
}

class Demo {
    static void run() {
        MemoryAppender mem = new MemoryAppender();
        Logger log = new Logger(Level.INFO, List.of(new ConsoleAppender(), mem));
        log.log(Level.DEBUG, "hidden");
        log.error("db down");
        System.out.println(mem.lines);                               // [[ERROR] db down]
    }
}
```

What was left out, on purpose: an `AppenderFactory` (appenders are constructed by the composition root), an `AppenderRegistry` keyed by name (no requirement for runtime registration), a `LogEvent` class hierarchy (a level and a message are enough), a `Formatter` interface (a `BiFunction` is the smallest form). Each omission is a sentence in the interview.

## Before/after refactor

> [!example] Before: DRY violated by copying the level check, YAGNI violated by a registry
> ```java
> // snippet
> class Logger {
>     void debug(String m) { if (level.ordinal() <= 0) for (Appender a : registry.all()) a.append("[DEBUG] " + m); }
>     void info(String m)  { if (level.ordinal() <= 1) for (Appender a : registry.all()) a.append("[INFO] " + m); }
>     void warn(String m)  { if (level.ordinal() <= 2) for (Appender a : registry.all()) a.append("[WARN] " + m); }   // change the format: edit three places
> }
> class AppenderRegistry { static final Map<String, Supplier<Appender>> PLUGINS = new HashMap<>(); /* ... */ }      // nobody asked
> ```
> After: one `log(level, msg)`, the conveniences delegate to it, the format lives in one function, appenders are a list passed in.

## Class diagram

```mermaid
classDiagram
    class Appender {
        <<interface>>
        +append(line)
    }
    class Logger {
        -min: Level
        -appenders: List~Appender~
        -format: BiFunction
        +log(level, msg)
        +info(msg)
        +error(msg)
    }
    class ConsoleAppender
    class MemoryAppender
    class Level {
        <<enumeration>>
        +atLeast(min) boolean
    }
    Appender <|.. ConsoleAppender
    Appender <|.. MemoryAppender
    Logger "1" o-- "*" Appender
    Logger --> Level
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[DRY, KISS & YAGNI — Class diagram.excalidraw]]
> [[DRY, KISS & YAGNI — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Apply DRY to rules, formats and mappings; do not apply it to coincidental similarity — two classes that look alike today but serve different actors will diverge, and a shared base class will hurt. Apply KISS always, but remember that "simple" is for the reader six months later, not for the author now. Apply YAGNI to structure, not to *information*: writing down the extension you are not building ("a second appender type plugs in here") costs nothing and earns points.

## Smells it fixes

- Copy-pasted methods differing in a constant (`debug`/`info`/`warn`).
- Factories with one product, registries with one entry, strategies with one implementation and no second in sight.
- Abstract base classes that exist "in case".
- Configuration for things that never vary.
- A `Util` class holding the same helper as three other `Util` classes.

## Interview script

"I'm keeping appenders behind an interface because the requirement lists three kinds; I'm not adding a factory or a registry because they would be constructed in one place and nobody asked for runtime registration. The level check and the format live in one method so a format change is a one-line edit. If we later need per-package levels, that is a map lookup in `log`, nothing else changes."

## Spot the violation

```java
// snippet — name the principle each line breaks
class FeeCalculator {
    long hourly(Ticket t) { long h = (t.exitAt() - t.entryAt()) / 3600_000 + 1; return h * 50; }
    long report(Ticket t) { long h = (t.exitAt() - t.entryAt()) / 3600_000 + 1; return h * 50; }      // same rule, second copy
    interface FeeStrategy {}  class FeeStrategyFactory {}  class FeeStrategyRegistry {}               // one pricing rule exists
    double applyDiscount(double fee, String code) { if (code == null) return fee; return fee; }       // a knob that does nothing
}
```

> [!example]- The fix
> One `hours(Ticket)` method used by both callers (DRY); one `FeeStrategy` interface only if a second rule is stated, no factory or registry (YAGNI); delete `applyDiscount` until discounts are a requirement (KISS).

## Related

### Prerequisites
- [[Single Responsibility Principle]] — one reason to change is what makes DRY meaningful
- [[Open-Closed Principle]] — the seam you keep open under YAGNI

### Builds on this
- [[Design Patterns Overview]] — the "patterns to skip" list is YAGNI applied
- [[Cohesion & Coupling]] — simplicity measured as low coupling, high cohesion

### Problems that use it
- [[Design a Logging Framework]] — the example above, in full
- [[Design a Parking Lot]] — the predict-box question, answered

## Personal understanding

> [!question] Explain it without the note
> Explain the difference between duplicated text and duplicated knowledge with an example from your own code base, then name one abstraction you built that YAGNI would have stopped.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can apply the change test and the second-use test out loud
- [ ] I can name when NOT to de-duplicate (coincidental similarity)
- [ ] I can list three abstractions I left out of a design and why
- [ ] I can explain to a colleague why an unused interface has a cost

## Open questions
- [ ] Where is the line between "keep the door open" (an interface) and "build the room" (a second implementation) in a 45-minute round?
- [ ] Which of the patterns in this vault most often appears as a YAGNI violation in your own designs?
