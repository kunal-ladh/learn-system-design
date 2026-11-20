---
title: Composition over Inheritance
type: concept
category: Foundations
tags: [concept, foundations]
aliases: [Favour composition, Has-a over is-a]
summary: "Prefer building behaviour by holding collaborators (has-a) over extending a base class (is-a), because inheritance couples you to the parent's internals, fixes the choice at compile time and cannot combine two parents, while composition lets you swap, stack and test each part — the rule is to inherit only for a stable, genuine is-a used through the supertype, and to compose for everything that is 'shares code with'."
related: ["[[OOP Pillars]]", "[[Liskov Substitution Principle]]", "[[Strategy]]", "[[Decorator]]", "[[Interfaces vs Abstract Classes]]", "[[Template Method]]"]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Composition over Inheritance

> [!abstract] In one sentence
> Inheritance says "I am a kind of X and I am stuck with all of X forever"; composition says "I have an X and I can pick which one, swap it, stack another on top, and fake it in a test" — so reach for `extends` only when the is-a is real and stable, and build everything else from parts.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> You need a `RetryingNotifier`, a `LoggingNotifier`, and a `RetryingLoggingNotifier`. With inheritance from `SmsNotifier`, how many classes do you write for three channels? With composition?

## Definition

*Inheritance* reuses by making one class a specialisation of another: the subclass gets every field and method, can override, and is bound to the parent at compile time. *Composition* reuses by holding a reference to another object and delegating: the owner chooses the collaborator at runtime, through a constructor argument, and only sees the collaborator's interface. The rule "prefer composition" is not "never inherit"; it is "inheritance is the expensive tool, so justify it".

| | Inheritance | Composition |
|---|---|---|
| Relationship | is-a | has-a / uses-a |
| Binding | compile time, one parent | runtime, any number of parts |
| Coupling | to the parent's protected state and call order | to an interface |
| Combining behaviours | class explosion (one class per combination) | stack or swap parts |
| Testing | must instantiate the whole hierarchy | fake one collaborator |

## Problem solved

Three failures of inheritance-for-reuse. **Fragile base class**: a subclass that overrides `add` and `addAll` breaks when the parent changes `addAll` to call `add` (the `HashSet` example from *Effective Java*). **Combinatorial explosion**: features that vary independently (channel × retry × logging) multiply classes. **Single parent**: Java lets you extend one class, so the second axis of variation has nowhere to go. Composition fixes all three: the owner depends on an interface (no fragile internals), features stack as wrappers ([[Decorator]]) or plug in as parts ([[Strategy]]), and there is no limit on how many parts an object holds.

## How it works

1. When you feel the pull to `extends`, ask: is the subclass *substitutable* everywhere the parent is used ([[Liskov Substitution Principle]])? Will callers hold the parent type? Is the hierarchy stable? Three yeses: inherit. Any no: compose.
2. To compose, name the varying behaviour as an interface (`RetryPolicy`, `MessageFormatter`), hold it in a field, delegate to it.
3. To *add* behaviour around an existing object without touching it, wrap it in a class that implements the same interface and forwards ([[Decorator]]).
4. To share an algorithm skeleton with varying steps, you may use an abstract class ([[Template Method]]) — the one inheritance use that is usually fine, because the subclass is written *for* the parent and never used independently.

```mermaid
flowchart TD
    start["Want to reuse X's behaviour"] --> q1{"Is every Y truly an X,<br/>used through X?"}
    q1 -->|"no"| comp["Compose: Y has an X"]
    q1 -->|"yes"| q2{"Will the hierarchy<br/>stay stable?"}
    q2 -->|"no"| comp
    q2 -->|"yes"| q3{"Do features vary<br/>independently?"}
    q3 -->|"yes"| comp
    q3 -->|"no"| inh["Inherit: Y extends X"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Composition over Inheritance — How it works.excalidraw]]
> [[Composition over Inheritance — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

A notifier with retry and logging composed, not inherited: three channels, two cross-cutting features, five classes instead of twelve.

```java
import java.util.*;
import java.util.function.*;

record Message(String to, String body) {}

interface Notifier { void send(Message m); }

class SmsNotifier implements Notifier {
    public void send(Message m) { /* call SMS provider */ }
}
class EmailNotifier implements Notifier {
    public void send(Message m) { /* call SMTP */ }
}

class RetryingNotifier implements Notifier {               // composition: wraps any Notifier
    private final Notifier inner;
    private final int attempts;
    RetryingNotifier(Notifier inner, int attempts) { this.inner = inner; this.attempts = attempts; }
    public void send(Message m) {
        RuntimeException last = null;
        for (int i = 0; i < attempts; i++) {
            try { inner.send(m); return; } catch (RuntimeException e) { last = e; }
        }
        throw last;
    }
}

class LoggingNotifier implements Notifier {
    private final Notifier inner;
    private final Consumer<String> log;
    LoggingNotifier(Notifier inner, Consumer<String> log) { this.inner = inner; this.log = log; }
    public void send(Message m) {
        log.accept("sending to " + m.to());
        inner.send(m);
        log.accept("sent to " + m.to());
    }
}

class Wiring {
    static Notifier productionSms(List<String> logSink) {
        return new LoggingNotifier(new RetryingNotifier(new SmsNotifier(), 3), logSink::add);
    }
}
```

Swap `SmsNotifier` for `EmailNotifier` and nothing else changes; reorder the wrappers and you change whether retries are logged individually — a choice you make at wiring time.

## Before/after refactor

> [!example] Sharing a retry loop by inheritance
> **Before** — the retry loop lives in a base class; every channel must extend it; a channel that also needs auditing has nowhere to go:
> ```java
> // snippet
> abstract class RetryingNotifier {
>     void send(Message m) { for (int i = 0; i < 3; i++) { try { doSend(m); return; } catch (RuntimeException e) {} } }
>     protected abstract void doSend(Message m);
> }
> class SmsNotifier extends RetryingNotifier { protected void doSend(Message m) { /* sms */ } }
> ```
> **After** — the retry is a wrapper over the `Notifier` interface (the block above). `SmsNotifier` knows nothing about retries; the test for retry logic uses a `Notifier` lambda that throws twice.

## Class diagram

```mermaid
classDiagram
    class Notifier {
        <<interface>>
        +send(Message) void
    }
    class RetryingNotifier {
        -Notifier inner
        -int attempts
        +send(Message) void
    }
    class LoggingNotifier {
        -Notifier inner
        +send(Message) void
    }
    Notifier <|.. SmsNotifier
    Notifier <|.. EmailNotifier
    Notifier <|.. RetryingNotifier
    Notifier <|.. LoggingNotifier
    RetryingNotifier o-- Notifier : wraps
    LoggingNotifier o-- Notifier : wraps
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Composition over Inheritance — Class diagram.excalidraw]]
> [[Composition over Inheritance — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



The wrappers both *implement* and *hold* the interface — the composition shape.

## When to apply / when not

Compose when the relationship is "uses", "is configured with", "can be decorated by", or "shares an implementation detail with". Compose when two things vary independently. Inherit when there is a real taxonomy that callers exploit through the supertype (`Vehicle` in a parking lot, `Piece` in chess, `Shape`), the set of subtypes is stable, and subtypes do not override to *remove* behaviour. Abstract base classes with template methods are acceptable when the subclasses exist only to fill in the steps. Never inherit from a concrete class you do not own (`ArrayList`, a framework's service base) to add behaviour; wrap it.

## Smells it fixes

- Class names that are feature stacks: `CachedRetryingLoggingHttpClient`.
- `extends` used to get access to a helper method.
- Overrides that call `super` and then undo part of what it did.
- Deep hierarchies (more than two levels) where the leaves are almost identical.
- Protected fields mutated from subclasses.

## Interview script

The golden phrase from your plan is this note's title; say it with a reason attached. "I'll keep `Vehicle` as a small abstract class because the lot genuinely treats cars and trucks uniformly, but pricing and spot allocation are composed in as `FeePolicy` and `SpotAllocator` — they vary independently of the vehicle and I want to swap them without a new vehicle subclass." What they check: that you did not build a hierarchy to share code, and that you can defend the one hierarchy you kept. Follow-up: "Could `ElectricCar extends Car`?" — if the lot treats it as a car with one extra capability, prefer `Car` plus an `Electric` role interface ([[Interface Segregation Principle]]).

## Spot the violation

```java
// snippet
class AuditedHashMap<K, V> extends HashMap<K, V> {
    private int writes;
    @Override public V put(K k, V v) { writes++; return super.put(k, v); }
    @Override public void putAll(Map<? extends K, ? extends V> m) { writes += m.size(); super.putAll(m); }
}
```

If `HashMap.putAll` is implemented in terms of `put` (it is, in some versions), every `putAll` double-counts; the subclass depends on an internal detail it cannot see. Fix: compose — hold a `Map<K,V>` delegate, implement `Map` (or a narrower role interface) and forward, counting once in your own `put` and `putAll`. That is the forwarding-class idiom from *Effective Java* item 18.

## Related

### Prerequisites
- [[OOP Pillars]]
- [[Liskov Substitution Principle]]

### Builds on this
- [[Strategy]] — compose the algorithm
- [[Decorator]] — compose the cross-cutting behaviour
- [[Template Method]] — the inheritance use that is usually acceptable
- [[Interfaces vs Abstract Classes]] — which supertype to compose against
- [[Bridge]] — composition applied to two independent hierarchies

### Problems that use it
- [[Design a Notification System]]
- [[Design a Parking Lot]]
- [[Design an LRU Cache]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the three failures of inheritance-for-reuse
- [ ] I can run the three-question test before writing `extends`
- [ ] I can name when inheritance IS the right call
- [ ] I have replaced three hierarchies with composition without hints
- [ ] I can explain the fragile base class problem to a colleague in two minutes

## Open questions
- [ ] Which base classes in my services exist only to share a helper — and what would the composed version look like?
- [ ] Does Java 21's sealed hierarchy change the calculus for stable taxonomies?
