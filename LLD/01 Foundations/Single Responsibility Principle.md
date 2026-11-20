---
title: Single Responsibility Principle
type: concept
category: SOLID
tags: [concept, solid]
aliases: [SRP]
summary: "SRP says a class should have one reason to change — one stakeholder whose requests land there — which in practice means separating what a class computes from how it persists, formats, notifies or logs; it is the principle behind every service/repository/notifier split and the first thing an interviewer looks for in your class list."
related: ["[[SOLID Principles]]", "[[Cohesion & Coupling]]", "[[Open-Closed Principle]]", "[[Facade]]", "[[Design a Logging Framework]]"]
priority: high
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Single Responsibility Principle

> [!abstract] In one sentence
> A class should have exactly one reason to change — one kind of stakeholder whose requests land in it — so that a change in persistence, formatting or notification never forces you to reopen the class that holds the business rule.

**Map:** [[Foundations MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> `Invoice` has `computeTotal()`, `saveToDb()`, `toPdf()` and `emailToCustomer()`. How many reasons to change does it have, and which one method should stay?

## Definition

"Responsibility" does not mean "does one thing" — a class can do several related things. It means *one axis of change*: there is one group of people (finance, the DBA, the design team, the ops team) who would ask you to change it. Robert Martin's later phrasing is the useful one: *gather together the things that change for the same reasons; separate those that change for different reasons.* A class with one responsibility is highly cohesive ([[Cohesion & Coupling]]): every method touches most of the fields.

## Problem solved

A class that serves two stakeholders breaks for both. When finance changes the rounding rule in `Invoice.computeTotal()` and the DBA changes a column name in `Invoice.saveToDb()` in the same week, their changes collide in one file, their tests overlap, and a bug in PDF layout can block a tax fix. Worse, every class that needs the total now transitively depends on the PDF library and the JDBC driver. SRP splits the file so each change is small, reviewable by the right person and deployable alone.

## How it works

1. List the class's public methods and ask of each, "who requests changes to this?"
2. Group the methods by answer. Each group is a responsibility.
3. Keep the group that is the class's *identity* (for `Invoice`, the money arithmetic). Move every other group into a collaborator named after its job: `InvoiceRepository`, `InvoicePdfRenderer`, `InvoiceMailer`.
4. If a caller needed the old one-stop class, give it a thin orchestrator (`InvoiceService.finalise()`) that calls the collaborators in order. That orchestrator has *one* reason to change: the workflow.

The test for "did I split too far": if two classes always change together, they were one responsibility.

```mermaid
flowchart LR
    inv["Invoice<br/>(computeTotal, save, toPdf, email)"] --> q{"who asks for<br/>changes?"}
    q -->|"finance"| a["Invoice.computeTotal"]
    q -->|"DBA"| b["InvoiceRepository.save"]
    q -->|"design"| c["InvoicePdfRenderer.render"]
    q -->|"ops"| d["InvoiceMailer.send"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Single Responsibility Principle — How it works.excalidraw]]
> [[Single Responsibility Principle — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Example in Java

The split applied; note that `Invoice` keeps the domain arithmetic and nothing else, and the orchestrator has no logic of its own.

```java
import java.util.*;

record Money(long paise) {
    Money plus(Money o) { return new Money(paise + o.paise); }
    Money percent(int pct) { return new Money(paise * pct / 100); }
}

record LineItem(String sku, Money unitPrice, int qty) {
    Money total() { return new Money(unitPrice.paise() * qty); }
}

class Invoice {                                    // reason to change: billing rules
    private final String id;
    private final List<LineItem> items;
    private final int gstPercent;
    Invoice(String id, List<LineItem> items, int gstPercent) {
        this.id = id; this.items = List.copyOf(items); this.gstPercent = gstPercent;
    }
    String id() { return id; }
    Money subtotal() {
        Money sum = new Money(0);
        for (LineItem li : items) sum = sum.plus(li.total());
        return sum;
    }
    Money total() { return subtotal().plus(subtotal().percent(gstPercent)); }
}

interface InvoiceRepository { void save(Invoice invoice); }          // reason to change: storage
interface InvoiceRenderer { byte[] render(Invoice invoice); }        // reason to change: layout
interface InvoiceMailer { void send(String to, byte[] pdf); }        // reason to change: delivery

class InvoiceFinaliser {                            // reason to change: the finalisation workflow
    private final InvoiceRepository repo;
    private final InvoiceRenderer renderer;
    private final InvoiceMailer mailer;
    InvoiceFinaliser(InvoiceRepository repo, InvoiceRenderer renderer, InvoiceMailer mailer) {
        this.repo = repo; this.renderer = renderer; this.mailer = mailer;
    }
    void finalise(Invoice invoice, String customerEmail) {
        repo.save(invoice);
        mailer.send(customerEmail, renderer.render(invoice));
    }
}
```

## Before/after refactor

> [!example] The logger that also decides where logs go
> **Before** — one class formats, filters by level and writes to a file. Three reasons to change:
> ```java
> // snippet
> class Logger {
>     void log(Level lvl, String msg) {
>         if (lvl.ordinal() < threshold.ordinal()) return;          // filtering
>         String line = "[" + lvl + "] " + Instant.now() + " " + msg; // formatting
>         Files.writeString(path, line + "\n", APPEND);              // output
>     }
> }
> ```
> **After** — `Logger` decides *whether*; `Formatter` decides *what it looks like*; `Appender` decides *where*. This is the whole design of [[Design a Logging Framework]]:
> ```java
> // snippet
> class Logger {
>     void log(Level lvl, String msg) {
>         if (!filter.accepts(lvl)) return;
>         appender.append(formatter.format(lvl, msg));
>     }
> }
> ```

## Class diagram

```mermaid
classDiagram
    class Invoice {
        -String id
        -List~LineItem~ items
        +subtotal() Money
        +total() Money
    }
    class InvoiceRepository {
        <<interface>>
        +save(Invoice) void
    }
    class InvoiceRenderer {
        <<interface>>
        +render(Invoice) byte[]
    }
    class InvoiceMailer {
        <<interface>>
        +send(String to, byte[] pdf) void
    }
    class InvoiceFinaliser {
        +finalise(Invoice, String) void
    }
    InvoiceFinaliser --> InvoiceRepository
    InvoiceFinaliser --> InvoiceRenderer
    InvoiceFinaliser --> InvoiceMailer
    InvoiceFinaliser ..> Invoice : uses
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Single Responsibility Principle — Class diagram.excalidraw]]
> [[Single Responsibility Principle — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## When to apply / when not

Apply when a class mixes a *domain rule* with an *I/O concern* (database, HTTP, file, email, clock) — that split is always worth it because the I/O side is what you mock in tests. Apply when two unrelated features keep touching the same file. Do not apply when the "responsibilities" always change together (a `Money` record's `plus` and `minus` are one responsibility), and do not split a 30-line class into six 5-line classes to look principled; the interviewer will ask what the indirection bought, and the honest answer will be nothing. SRP at the *method* level is the same idea: a method with "and" in its name (`validateAndSave`) is two methods.

## Smells it fixes

- God class / manager class with dozens of unrelated methods.
- Entity that knows how to persist itself (`user.save()`), render itself (`toJson`) *and* enforce rules.
- Test setup that needs a database to test a tax calculation.
- Imports at the top of a domain class that include JDBC, HTTP clients and PDF libraries.

## Interview script

While listing classes, narrate the reasons to change: "`Ticket` owns entry/exit times and the duration; fee calculation changes for business reasons, so it lives in `FeePolicy`; persistence is a separate `TicketRepository` so the lot can be tested in memory." What they check: whether your entity is anaemic (all logic in a service) *or* bloated (entity does I/O) — the target is in between. Follow-ups: "Where does the notification on exit go?" (an observer or a mailer collaborator, not inside `Ticket`) and "Isn't `ParkingLot` doing too much?" (it orchestrates; if it also allocates spots and prices, extract `SpotAllocator` and `FeePolicy`).

## Spot the violation

```java
// snippet
class RateLimiter {
    boolean allow(String clientId) {
        long count = redis.incr("rl:" + clientId);                  // storage detail
        if (count == 1) redis.expire("rl:" + clientId, 60);
        if (count > limit) { metrics.increment("rl.rejected"); return false; }
        return true;
    }
}
```

The algorithm (fixed window), the store (Redis commands) and the metrics are tangled; changing to a sliding window means rewriting Redis calls. Fix: a `WindowCounter` interface the algorithm talks to (`incrementAndGet(key, ttl)`), a `RedisWindowCounter` implementation, and metrics emitted by a decorator or the caller — see [[Design a Rate Limiter]].

## Related

### Prerequisites
- [[SOLID Principles]]
- [[OOP Pillars]]

### Builds on this
- [[Cohesion & Coupling]] — SRP measured
- [[Open-Closed Principle]] — once responsibilities are separate, each can be extended alone
- [[Facade]] — the orchestrator that reassembles split responsibilities for callers
- [[Decorator]] — adding a cross-cutting concern (metrics, retries) without adding a reason to change

### Problems that use it
- [[Design a Logging Framework]]
- [[Design a Rate Limiter]]
- [[Design a Notification System]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can define "responsibility" as an axis of change, not "one thing"
- [ ] I can run the who-asks-for-changes test on a class
- [ ] I can name when NOT to split (things that change together)
- [ ] I have split three god classes without hints
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which class in my current service has the most distinct authors in git blame over the last year — is that an SRP signal?
- [ ] Where is the line between a cohesive entity and an anaemic one in a Spring service layer?
