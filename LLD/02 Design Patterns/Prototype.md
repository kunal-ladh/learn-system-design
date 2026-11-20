---
title: Prototype
type: pattern
category: Creational
tier: skip
tags: [pattern, creational, skip]
aliases: [Prototype pattern, Clone-based creation, Copy constructor]
summary: "Prototype creates new objects by copying a configured example instead of calling a constructor — useful when construction is expensive or the configuration is elaborate — but in Java it means Cloneable (broken by design) or copy constructors, and records with 'with' methods cover the practical need; recognise the name, say 'copy a template', and do not introduce it in an SDE-2 round."
related: ["[[Design Patterns Overview]]", "[[Builder]]", "[[Factory Method]]", "[[Immutability & Value Objects]]"]
priority: low
status: not-started
confidence: 1
week: 8
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Prototype

> [!abstract] In one sentence
> "Give me another one like this, but with the amount changed" — Prototype answers by copying an existing, fully configured object rather than rebuilding it; in Java the honest forms are a copy constructor or a record `with` method, `Cloneable` is the form to avoid, and the pattern's name is worth knowing only so you can say it when an interviewer brings it up.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A `NotificationTemplate` with twelve fields is configured once per tenant; each send needs a copy with the recipient and two placeholders changed. Would you clone, copy-construct, or make the template immutable and derive a message from it? Which one avoids the shallow-copy trap?

## Intent

Specify the kinds of objects to create using a prototypical instance, and create new objects by copying it.

## Problem it solves (the smell)

Rebuilding an elaborate object from scratch each time (parsing a template, loading defaults, computing derived fields) when an already-configured instance exists; or a factory that must know every field to construct variants.

## Structure and the Java reality

```mermaid
classDiagram
    class Prototype {
        <<interface>>
        +copy() Prototype
    }
    class MessageTemplate {
        -subject: String
        -placeholders: Map
        +copy() MessageTemplate
        +withRecipient(to) MessageTemplate
    }
    Prototype <|.. MessageTemplate
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Prototype — Structure and the Java reality.excalidraw]]
> [[Prototype — Structure and the Java reality.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



```java
import java.util.*;

record MessageTemplate(String subject, String body, Map<String, String> placeholders, List<String> tags) {
    MessageTemplate {
        placeholders = Map.copyOf(placeholders); tags = List.copyOf(tags);     // deep enough: the copies are immutable, sharing is safe
    }
    MessageTemplate with(String key, String value) {                           // the modern "prototype": derive a modified copy
        Map<String, String> next = new HashMap<>(placeholders); next.put(key, value);
        return new MessageTemplate(subject, body, next, tags);
    }
}

final class LegacyTemplate {                                                   // mutable class: a copy constructor, never Cloneable
    private final String subject; private final List<String> tags;
    LegacyTemplate(String subject, List<String> tags) { this.subject = subject; this.tags = new ArrayList<>(tags); }
    LegacyTemplate(LegacyTemplate other) { this(other.subject, other.tags); }  // copies the list: no shared mutable state
    void addTag(String t) { tags.add(t); }
    List<String> tags() { return List.copyOf(tags); }
}

class Demo {
    static void run() {
        MessageTemplate base = new MessageTemplate("OTP", "Your code is {code}", Map.of("brand", "Niyo"), List.of("auth"));
        MessageTemplate m1 = base.with("code", "4321"), m2 = base.with("code", "9876");
        System.out.println(m1.placeholders().get("code") + " " + m2.placeholders().get("code") + " " + base.placeholders().containsKey("code"));   // 4321 9876 false
        LegacyTemplate a = new LegacyTemplate("x", List.of("t1")), b = new LegacyTemplate(a);
        b.addTag("t2");
        System.out.println(a.tags() + " " + b.tags());                      // [t1] [t1, t2]
    }
}
```

Why `Cloneable` is avoided: `Object.clone()` is `protected`, `Cloneable` has no method, clones bypass constructors, and the default copy is shallow — the classic bug is two "copies" sharing one `List`. Effective Java's advice stands: copy constructors or static copy factories.

## Where you meet it

> [!example] In Spring and the JDK
> Spring's `prototype` bean scope (a new instance per injection — the name, not the GoF copy); `ArrayList(Collection)` and `HashMap(Map)` copy constructors; `Object.clone()` on arrays (the one place clone is fine); `BeanUtils.copyProperties`; `record`'s implicit "copy with" idiom; Jackson's `ObjectMapper.copy()`.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Variants from a configured instance without a factory knowing every field | Deep versus shallow copy is yours to get right for every mutable field |
| Cheap when construction is expensive | `Cloneable` in Java is a trap; the pattern mostly becomes "immutable + with" |

## Related patterns

- [[Builder]] — `toBuilder()` on a built object is Prototype with a builder in the middle.
- [[Factory Method]] — a registry of prototypes keyed by name is a factory that copies instead of constructs.
- [[Immutability & Value Objects]] — immutability removes the deep-copy problem entirely.

## Interview script

Only if asked: "Prototype means creating by copying a configured instance; in Java I would make the template immutable and give it `with` methods, which is the same idea without `Cloneable`'s shallow-copy hazard." Then move on.

## Related

### Builds on this
- [[Builder]], [[Factory Method]], [[Immutability & Value Objects]]

## Personal understanding

> [!question] Explain it without the note
> In one sentence, what is wrong with `Cloneable`, and what replaces it?

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can explain the shallow-copy trap
- [ ] I can name the modern replacement (immutable + with / copy constructor)

## Open questions
- [ ] Is Spring's `prototype` scope ever the right tool in a stateless service?
