---
title: Bridge
type: pattern
category: Structural
tier: skip
tags: [pattern, structural, skip]
aliases: [Bridge pattern, Abstraction-implementation split, Two-dimensional variation]
summary: "Bridge separates an abstraction (what a notification is: alert, digest, marketing) from its implementation (how it is delivered: SMS, email, push) so the two vary independently through composition instead of a class per combination — it is Strategy applied to a second axis of variation; recognise 'a class explosion of A×B' as the cue, and in an interview say 'compose the two dimensions' rather than naming the pattern."
related: ["[[Design Patterns Overview]]", "[[Strategy]]", "[[Adapter]]", "[[Composition over Inheritance]]", "[[Design a Notification System]]"]
priority: low
status: not-started
confidence: 1
week: 8
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Bridge

> [!abstract] In one sentence
> When two things vary independently — the *kind* of notification and the *channel* it goes through, the *shape* and the *renderer*, the *report* and the *format* — do not subclass every combination (`AlertSms`, `AlertEmail`, `DigestSms`…); give each axis its own hierarchy and let the abstraction hold an implementation by composition, so the matrix becomes two short lists.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Three notification kinds and four channels: how many classes with inheritance per combination, and how many with a bridge? What does a new channel cost in each?

## Intent

Decouple an abstraction from its implementation so the two can vary independently.

## Problem it solves (the smell)

A class hierarchy that multiplies: `Alert`, `Digest`, `Marketing` × `Sms`, `Email`, `Push` = nine leaf classes, each repeating the formatting of one kind and the sending of one channel. Adding a channel adds three classes.

## Structure and Java

```mermaid
classDiagram
    class Notification {
        <<abstract>>
        #channel: Channel
        +send(user) String
    }
    class Alert
    class Digest
    class Channel {
        <<interface>>
        +deliver(address, text) String
    }
    class SmsChannel
    class EmailChannel
    Notification <|-- Alert
    Notification <|-- Digest
    Channel <|.. SmsChannel
    Channel <|.. EmailChannel
    Notification o-- Channel : bridge
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Bridge — Structure and Java.excalidraw]]
> [[Bridge — Structure and Java.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



```java
import java.util.*;

interface Channel { String deliver(String address, String text); }           // implementation axis
final class SmsChannel implements Channel { public String deliver(String a, String t) { return "sms(" + a + "): " + t; } }
final class EmailChannel implements Channel { public String deliver(String a, String t) { return "email(" + a + "): " + t; } }

abstract class Notification {                                                  // abstraction axis, holds a channel
    protected final Channel channel;
    Notification(Channel channel) { this.channel = channel; }
    abstract String compose(String user);
    String send(String user) { return channel.deliver(user, compose(user)); }
}
final class Alert extends Notification {
    private final String what;
    Alert(Channel c, String what) { super(c); this.what = what; }
    String compose(String user) { return "ALERT " + what; }
}
final class Digest extends Notification {
    private final List<String> items;
    Digest(Channel c, List<String> items) { super(c); this.items = items; }
    String compose(String user) { return "Your week: " + String.join(", ", items); }
}

class Demo {
    static void run() {
        System.out.println(new Alert(new SmsChannel(), "login from new device").send("+91-98"));
        System.out.println(new Digest(new EmailChannel(), List.of("3 payments", "1 refund")).send("k@x.in"));
    }
}
```

In Java 21 the abstraction side is often a sealed interface with records and the implementation side a functional interface — "compose the two dimensions" is the whole pattern.

## Where you meet it

> [!example] In Spring and the JDK
> JDBC: `java.sql.Connection`/`Statement` (abstraction) over driver implementations; AWT's peer architecture; SLF4J (the API) over Logback/Log4j (the bridge is the binding); Spring's `PlatformTransactionManager` abstraction over JDBC/JPA/JTA implementations used by the same `@Transactional` abstraction.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| A + B classes instead of A × B | Two hierarchies to understand; the "which is the abstraction" question |
| Either axis extended without touching the other | Over-design when one axis has a single member — then it is just Strategy |

## Related patterns

- [[Strategy]] — Bridge is a Strategy on an axis that is itself a hierarchy.
- [[Adapter]] — makes things fit after the fact; Bridge is designed up front.
- [[Composition over Inheritance]] — the principle in full.

## Interview script

Never by name. "Kinds and channels vary independently, so `Notification` holds a `Channel` and each side is its own small hierarchy — three kinds plus four channels instead of twelve classes." If the interviewer says "that's the Bridge pattern", agree.

## Related

### Builds on this
- [[Strategy]], [[Adapter]], [[Composition over Inheritance]]

### Problems that use it
- [[Design a Notification System]] — kinds × channels

## Personal understanding

> [!question] Explain it without the note
> Draw the two hierarchies for kinds and channels and count the classes with and without the bridge.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can spot the A×B class explosion
- [ ] I can explain why it is "Strategy on a second axis"

## Open questions
- [ ] When both axes are single-method, is a pair of lambdas the whole bridge?
