---
title: Cohesion & Coupling
type: concept
category: Foundations
tags: [concept, foundations, principles]
aliases: [High cohesion low coupling, Coupling types, Cohesion types, Module boundaries]
summary: "Cohesion is how much a class's members belong together (one reason to change, one actor, data and the methods that use it in the same place); coupling is how much one class must know about another to work (its type, its fields, its construction, its timing); good designs maximise the first and minimise the second by depending on narrow interfaces, passing values not objects-with-state, and letting the owner of data do the work — the two words behind every SOLID principle and the first thing a reviewer feels when reading a class diagram."
related: ["[[Single Responsibility Principle]]", "[[Dependency Inversion Principle]]", "[[Law of Demeter & Tell Don't Ask]]", "[[Interface Segregation Principle]]", "[[DRY, KISS & YAGNI]]", "[[Design a Notification System]]", "[[Design a Cab Booking System]]"]
priority: high
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Cohesion & Coupling

> [!abstract] In one sentence
> A class is cohesive when everything in it changes for the same reason and uses the same data, and two classes are loosely coupled when each needs only a small, stable interface of the other — so the design move is always the same: move behaviour next to the data it uses, and replace knowledge of a concrete class, its fields or its construction with a narrow interface or a value passed in.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `NotificationService` builds an `SmsClient` with `new`, reads `user.getProfile().getPhone().getNumber()`, and also formats invoices because "it already has the user". Name the coupling in the first two and the cohesion problem in the third before reading on.

## Definition

**Cohesion** — the degree to which a class's fields and methods serve one purpose. From worst to best: *coincidental* (a `Utils` grab bag), *logical* (all the "handlers" in one class), *temporal* (things done at startup together), *procedural* (steps of one procedure), *communicational* (methods that use the same data), *functional* (one job, every member contributes). Aim for communicational or functional: the methods on `Order` all read or change the order's lines and status.

**Coupling** — what a class must know about another to compile and to work correctly. From worst to best: *content* (reaches into another's fields), *common* (shared mutable globals), *control* (passes a flag that tells the other what to do), *stamp* (passes a whole object when it needs one field), *data* (passes exactly the values needed), *message/interface* (talks through a small interface). Also *temporal* coupling: must call `init()` before `use()`. Aim for data and interface coupling; make construction somebody else's job (injection).

The two interact: a God class is "cohesive" only coincidentally and couples everyone to it; splitting it by reason-to-change raises cohesion and lowers coupling at once ([[Single Responsibility Principle]]).

## Problem solved

Every change in a system costs time proportional to the number of classes it touches times how much each one knows about the others. High cohesion means a change lands in one class; low coupling means the classes around it do not notice. In an interview, this is what "extensible" means when the interviewer adds a requirement: the follow-up lands in one box because the boxes were drawn around reasons to change and connected by interfaces.

## How it works

```mermaid
flowchart LR
    subgraph bad["tight: NotificationService knows everything"]
        ns["NotificationService"] -->|"new SmsClient()"| sms["SmsClient"]
        ns -->|"user.profile.phone.number"| u["User -> Profile -> Phone"]
        ns -->|"formatInvoice()"| inv["invoice formatting"]
    end
    subgraph good["loose: narrow interfaces and values"]
        ns2["NotificationService"] -->|"Channel.send(Recipient, Message)"| ch["Channel (interface)"]
        ch -.-> sms2["SmsChannel"]
        ch -.-> em["EmailChannel"]
        ns2 -->|"Recipient value"| rec["Recipient(phone, email)"]
    end
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Cohesion & Coupling — How it works.excalidraw]]
> [[Cohesion & Coupling — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



The transformation on the right has three moves: *construction out* (channels injected, so the service does not know `SmsClient` exists), *values in* (a `Recipient` record instead of a navigation chain, so a change to `Profile` cannot break the service), *behaviour home* (invoice formatting leaves, so the service changes only when notification rules change).

## Example in Java

```java
import java.util.*;

record Recipient(String phone, String email) {}
record Message(String subject, String body) {}

interface Channel {                                   // interface coupling: the service knows only this
    boolean supports(Recipient r);
    void send(Recipient r, Message m);
}

final class SmsChannel implements Channel {
    private final List<String> sent = new ArrayList<>();
    public boolean supports(Recipient r) { return r.phone() != null; }
    public void send(Recipient r, Message m) { sent.add(r.phone() + ": " + m.body()); }
    List<String> sent() { return sent; }
}

final class EmailChannel implements Channel {
    public boolean supports(Recipient r) { return r.email() != null; }
    public void send(Recipient r, Message m) { System.out.println("email " + r.email() + " " + m.subject()); }
}

final class NotificationService {                     // cohesive: only routing rules live here
    private final List<Channel> channels;
    NotificationService(List<Channel> channels) { this.channels = List.copyOf(channels); }   // construction is not its job

    int notify(Recipient r, Message m) {              // data coupling: values in, nothing reached into
        int delivered = 0;
        for (Channel c : channels) if (c.supports(r)) { c.send(r, m); delivered++; }
        return delivered;
    }
}

final class InvoiceFormatter {                        // the behaviour that did not belong in the service
    String format(String orderId, long paise) { return "Invoice " + orderId + ": " + paise / 100 + "." + String.format("%02d", paise % 100); }
}

class Demo {
    static void run() {
        SmsChannel sms = new SmsChannel();
        NotificationService svc = new NotificationService(List.of(sms, new EmailChannel()));
        int n = svc.notify(new Recipient("+91-98", null), new Message("Payment", "Received 500"));
        System.out.println(n + " " + sms.sent());     // 1 [+91-98: Received 500]
    }
}
```

## Before/after refactor

> [!example] Before: content coupling, construction coupling, low cohesion
> ```java
> // snippet
> class NotificationService {
>     SmsClient sms = new SmsClient("api-key");                             // knows the concrete class and its constructor
>     void notifyPayment(User user, Order order) {
>         String phone = user.getProfile().getPhone().getNumber();          // reaches three objects deep
>         sms.send(phone, "Paid " + order.getTotal());
>         String invoice = formatInvoice(order);                            // unrelated job, same class
>         emailClient.send(user.getProfile().getEmail(), invoice);
>     }
> }
> ```
> After: `Channel` interface injected, `Recipient` value passed in, `InvoiceFormatter` elsewhere (the code above).

## Class diagram

```mermaid
classDiagram
    class Channel {
        <<interface>>
        +supports(Recipient) boolean
        +send(Recipient, Message)
    }
    class NotificationService {
        -channels: List~Channel~
        +notify(Recipient, Message) int
    }
    class SmsChannel
    class EmailChannel
    class Recipient {
        <<record>>
    }
    class Message {
        <<record>>
    }
    Channel <|.. SmsChannel
    Channel <|.. EmailChannel
    NotificationService o-- Channel
    NotificationService ..> Recipient
    NotificationService ..> Message
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Cohesion & Coupling — Class diagram.excalidraw]]
> [[Cohesion & Coupling — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Split a class when its methods form two groups that use different fields or change for different actors; do not split a cohesive class just because it is long. Introduce an interface when a dependency is a *policy* or an *external system* (channels, pricing, gateways); do not wrap every value object or every collaborator in one — two classes in the same module that always change together may know each other directly. Pass values when the callee needs data; pass the object when the callee needs to *ask it to do something* ([[Law of Demeter & Tell Don't Ask]]).

## Smells it fixes

- `Utils`, `Helper`, `Manager` classes (coincidental cohesion).
- `new` of collaborators inside business classes (construction coupling; untestable).
- Navigation chains `a.getB().getC().getD()` (content coupling across three classes).
- Boolean parameters that select behaviour in the callee (control coupling): `send(msg, true)`.
- `init()`/`start()` that must precede use (temporal coupling) — make the constructor do it or make the invalid state unrepresentable.
- Feature envy: a method that uses another object's data more than its own — move it.

## Interview script

"`NotificationService` only decides *who gets what*; each `Channel` knows how to deliver; the service receives a `Recipient` value rather than navigating the user's profile, so profile changes cannot break it; channels are injected, so the test passes a recording channel. That is high cohesion in the service and interface coupling to the channels — a new channel is a new class and one line of wiring."

## Spot the violation

```java
// snippet — three coupling smells and one cohesion smell
class TripService {
    PricingEngine pricing = new PricingEngine(new ConfigLoader().load("pricing.yml"));   // construction + temporal coupling
    long fare(Trip t, boolean surge) {                                                    // control coupling: a flag that steers the callee
        return pricing.compute(t.getRoute().getSegments().get(0).getDistanceKm(), surge); // content coupling three levels deep
    }
    void sendReceiptEmail(Trip t) { /* SMTP code here */ }                                // unrelated responsibility
}
```

> [!example]- The fix
> Inject a `PricingPolicy` interface; pass `Distance` and a `PricingContext` value (surge is data the policy reads, not a flag that selects a branch in the caller); let `Trip` expose `distance()` so the chain disappears; move receipts to a `ReceiptSender` that subscribes to `TripCompleted`.

## Related

### Prerequisites
- [[Single Responsibility Principle]] — cohesion stated as "one reason to change"

### Builds on this
- [[Dependency Inversion Principle]] and [[Interface Segregation Principle]] — the interface side of coupling
- [[Law of Demeter & Tell Don't Ask]] — the navigation-chain rule
- [[DRY, KISS & YAGNI]] — simplicity as low coupling

### Problems that use it
- [[Design a Notification System]] — channels and routing, the example above
- [[Design a Cab Booking System]] — pricing, matching and trips as separately cohesive parts

## Personal understanding

> [!question] Explain it without the note
> Take one class from your current service and list its reasons to change and the concrete classes it constructs; then describe the two moves that would raise its cohesion and lower its coupling.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can name the coupling kinds from worst to best with an example each
- [ ] I can name when NOT to split a class or add an interface
- [ ] I can refactor a navigation chain into a value in two minutes
- [ ] I can explain feature envy and the "move method" fix to a colleague

## Open questions
- [ ] When two classes always change together, is an interface between them coupling reduction or ceremony?
- [ ] How does cohesion apply to a package or module in a Spring Boot service — what is the module's "one reason to change"?
