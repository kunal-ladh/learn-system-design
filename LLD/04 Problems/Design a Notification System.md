---
title: Design a Notification System
type: problem
category: Warm-up
tier: core
week: 1
patterns: [Observer, Strategy, Decorator, Factory Method]
tags: [problem, lld, warm-up]
aliases: [Notification Service LLD]
summary: "Domain events fan out through an Observer bus to a notification service that renders a template, picks a channel sender (Strategy via Factory Method), wraps it in retry and logging Decorators, and refuses duplicates and over-limit sends before touching a provider."
related: ["[[Observer]]", "[[Strategy]]", "[[Decorator]]", "[[Factory Method]]", "[[Design a Rate Limiter]]", "[[Design a Pub-Sub System]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# Design a Notification System

> [!abstract] In one sentence
> Producers publish events, the `NotificationService` subscribes, and for each event it renders a template, dedupes on an idempotency key, checks a per-recipient limit, and hands a `Message` to a channel `Sender` that is wrapped in retry and logging decorators — so adding WhatsApp is one class and adding "audit every send" is one wrapper.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> The same `OrderShipped` event is delivered twice because the producer retried. Which layer stops the second SMS, what is the key it uses, and what happens if that key store is per-instance in a Kubernetes deployment of three pods?

You have built the template-driven SMS piece of this at work; in the interview, say so once and then design it as if from scratch — interviewers reward the structure, not the war story.

## Requirements

**Functional**

1. Send a notification to a user over SMS, email or push; more channels will arrive.
2. Content comes from a template with placeholders, rendered per recipient.
3. Producers (order service, auth service) should not know which channel a user prefers.
4. Users have channel preferences and opt-outs.
5. Transient provider failures are retried with backoff; permanent failures are recorded.
6. The same logical notification must not be sent twice (producer retries, duplicate events).
7. A user receives at most N notifications per hour per channel.
8. Every attempt is logged with its outcome.

**Non-functional**: sending is asynchronous from the producer's point of view; one slow provider must not block the others; the core must be unit-testable with fake senders.

**Out of scope**: provider SDKs (Twilio, SES), delivery receipts webhooks, template authoring UI, scheduling for later.

## Clarifying questions

| Ask | Assume |
|---|---|
| Push model (producers call us) or event-driven? | Event-driven: producers publish domain events; we subscribe. |
| Where do preferences live? | A `PreferenceStore` interface; assume an in-memory map. |
| Must retries be durable across restarts? | No; in-memory retries, say that a queue is the durable version. |
| Retry policy? | 3 attempts, exponential backoff, only on `TransientSendException`. |
| What is "the same notification"? | Same `(eventId, recipient, channel)` — the idempotency key. |
| Rate limit scope? | Per recipient per channel; reuse the limiter from [[Design a Rate Limiter]]. |
| Priority / OTP fast lane? | Mention: OTPs skip the rate limit and get a dedicated pool. |

## Entities & relationships

Nouns: *event, subscriber, notification, template, channel, sender, recipient, preference, attempt*. An `EventBus` *has* subscribers per event type; `NotificationService` *is* a subscriber. A `Template` *renders* into a body given params. `Sender` is the channel abstraction (one per channel) and `SenderFactory` *creates* the right one. `RetryingSender` and `LoggingSender` *wrap* any `Sender` — they are senders too. `Dedupe` and `RateLimiter` are *gates* the service consults before sending. `Message` is the immutable thing a sender receives: recipient address, body, idempotency key.

## Class diagram

```mermaid
classDiagram
    class EventBus {
        +subscribe(Class, Consumer)
        +publish(Object event)
    }
    class NotificationService {
        +on(DomainEvent)
        +notify(String userId, String templateId, Map params)
    }
    class Template {
        +render(Map params) String
    }
    class Channel {
        <<enumeration>>
        SMS
        EMAIL
        PUSH
    }
    class Message {
        <<record>>
        +String idempotencyKey
        +Channel channel
        +String to
        +String body
    }
    class Sender {
        <<interface>>
        +send(Message)
    }
    class SmsSender
    class RetryingSender {
        -Sender inner
        -int maxAttempts
    }
    class LoggingSender {
        -Sender inner
    }
    class SenderFactory {
        +forChannel(Channel) Sender
    }
    class Dedupe {
        +firstTime(String key) boolean
    }
    EventBus o-- NotificationService : subscriber
    NotificationService --> Template
    NotificationService --> SenderFactory
    NotificationService --> Dedupe
    SenderFactory ..> Sender : creates
    Sender <|.. SmsSender
    Sender <|.. RetryingSender
    Sender <|.. LoggingSender
    RetryingSender o-- Sender : wraps
    LoggingSender o-- Sender : wraps
    Sender ..> Message
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Notification System — Class diagram.excalidraw]]
> [[Design a Notification System — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Observer]] — the smell is `OrderService` importing `SmsClient`. With an `EventBus`, producers publish `OrderShipped` and never learn who listens; the notification service is one subscriber, analytics is another.
- [[Strategy]] — `Sender` per channel. The smell is `switch (channel)` in the send path with provider calls inline.
- [[Factory Method]] — `SenderFactory.forChannel` builds the decorated sender; the service never does `new RetryingSender(new LoggingSender(new SmsSender()))` itself.
- [[Decorator]] — retry and logging are cross-cutting; as decorators they compose in any order and apply to every channel. The smell they remove is a retry loop copied into each sender.
- Not used: [[Chain of Responsibility]] for the gates (dedupe → preference → rate limit) is a reasonable alternative; say "three gates in sequence in the service is simpler until the chain changes per channel".

## Key flows

```mermaid
sequenceDiagram
    participant P as OrderService
    participant B as EventBus
    participant N as NotificationService
    participant D as Dedupe
    participant F as SenderFactory
    participant S as RetryingSender
    participant X as SmsSender
    P->>B: publish(OrderShipped)
    B->>N: on(event)
    N->>N: render template, pick channel from prefs
    N->>D: firstTime(eventId:user:SMS)?
    D-->>N: true
    N->>F: forChannel(SMS)
    F-->>N: Logging(Retrying(SmsSender))
    N->>S: send(message)
    S->>X: send (attempt 1 fails, transient)
    S->>X: send (attempt 2 ok)
```

## API

| Method | Returns | Notes |
|---|---|---|
| `EventBus.subscribe(Class<E>, Consumer<E>)` | `void` | Observer registration |
| `EventBus.publish(Object)` | `void` | Async dispatch to each subscriber |
| `NotificationService.notify(userId, templateId, params)` | `void` | Direct entry for non-event callers |
| `Sender.send(Message)` | `void` | Throws `TransientSendException` or `PermanentSendException` |
| `PreferenceStore.channelsFor(userId)` | `List<Channel>` | Ordered by preference, opt-outs removed |

## Concurrency

Events arrive from many producer threads, so the bus dispatches on an `ExecutorService` per subscriber (one slow subscriber cannot block the publisher — see [[Blocking Queues & Producer-Consumer]] and [[Threads & Executors]]). **Dedupe** is a check-then-act: use `ConcurrentHashMap.newKeySet().add(key)` whose boolean result is the atomic "first time" answer ([[ConcurrentHashMap Internals]]); with three pods this set must move to Redis `SET NX` with a TTL, which is the one distributed sentence worth saying. **Rate limit** is the per-key limiter from [[Design a Rate Limiter]], already thread-safe. **Senders** must be stateless or internally synchronised because the factory shares them; the retry decorator keeps its attempt counter on the stack, not in a field — a field would be a race across concurrent sends ([[Thread-Safe Class Design]]).

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.function.Consumer;

enum Channel { SMS, EMAIL, PUSH }
record Message(String idempotencyKey, Channel channel, String to, String body) {}
class TransientSendException extends RuntimeException { TransientSendException(String m) { super(m); } }

interface Sender { void send(Message m); }

final class SmsSender implements Sender {               // provider adapter; stateless
    public void send(Message m) { /* provider call */ }
}

final class RetryingSender implements Sender {          // decorator: attempts live on the stack, not in a field
    private final Sender inner; private final int maxAttempts;
    RetryingSender(Sender inner, int maxAttempts) { this.inner = inner; this.maxAttempts = maxAttempts; }
    public void send(Message m) {
        for (int attempt = 1; ; attempt++) {
            try { inner.send(m); return; }
            catch (TransientSendException e) {
                if (attempt == maxAttempts) throw e;
                try { Thread.sleep(100L << attempt); } catch (InterruptedException ie) { Thread.currentThread().interrupt(); throw e; }
            }
        }
    }
}

final class LoggingSender implements Sender {           // decorator
    private final Sender inner;
    LoggingSender(Sender inner) { this.inner = inner; }
    public void send(Message m) {
        try { inner.send(m); System.out.println("sent " + m.idempotencyKey()); }
        catch (RuntimeException e) { System.out.println("failed " + m.idempotencyKey() + ": " + e.getMessage()); throw e; }
    }
}

final class SenderFactory {                             // factory method: the only place the decorator stack is assembled
    private final Map<Channel, Sender> senders = new EnumMap<>(Channel.class);
    SenderFactory(Map<Channel, Sender> raw) {
        raw.forEach((ch, s) -> senders.put(ch, new LoggingSender(new RetryingSender(s, 3))));
    }
    Sender forChannel(Channel ch) {
        return Optional.ofNullable(senders.get(ch)).orElseThrow(() -> new IllegalArgumentException("No sender for " + ch));
    }
}

record Template(String text) {                          // {{name}} placeholders
    String render(Map<String, String> params) {
        String out = text;
        for (var e : params.entrySet()) out = out.replace("{{" + e.getKey() + "}}", e.getValue());
        return out;
    }
}

final class EventBus {                                  // observer: async per subscriber
    private final Map<Class<?>, List<Consumer<Object>>> subs = new ConcurrentHashMap<>();
    private final ExecutorService pool = Executors.newFixedThreadPool(4);
    <E> void subscribe(Class<E> type, Consumer<E> c) {
        subs.computeIfAbsent(type, k -> new CopyOnWriteArrayList<>()).add(o -> c.accept(type.cast(o)));
    }
    void publish(Object event) {
        subs.getOrDefault(event.getClass(), List.of()).forEach(c -> pool.submit(() -> c.accept(event)));
    }
}

record OrderShipped(String eventId, String userId, String orderId) {}

final class NotificationService {
    private final Map<String, Template> templates;
    private final Map<String, List<Channel>> prefs;            // PreferenceStore stand-in
    private final Map<String, String> addresses;               // userId -> address stand-in
    private final SenderFactory factory;
    private final Set<String> seen = ConcurrentHashMap.newKeySet();   // dedupe; Redis SET NX across pods

    NotificationService(Map<String, Template> templates, Map<String, List<Channel>> prefs,
                        Map<String, String> addresses, SenderFactory factory) {
        this.templates = templates; this.prefs = prefs; this.addresses = addresses; this.factory = factory;
    }
    void on(OrderShipped e) {
        notify(e.eventId(), e.userId(), "order-shipped", Map.of("order", e.orderId()));
    }
    void notify(String eventId, String userId, String templateId, Map<String, String> params) {
        String body = templates.get(templateId).render(params);
        for (Channel ch : prefs.getOrDefault(userId, List.of(Channel.EMAIL))) {
            String key = eventId + ":" + userId + ":" + ch;
            if (!seen.add(key)) continue;                     // atomic first-time check; duplicates stop here
            factory.forChannel(ch).send(new Message(key, ch, addresses.get(userId), body));
        }
    }
}
```

**Time** O(channels) per event · **Space** O(seen keys) — bound it with a TTL

## Extensions & follow-ups

- **Durable retries**: replace the in-process retry loop with a queue (SQS/Kafka) and a dead-letter topic; the `Sender` interface does not change.
- **Priority lanes**: OTPs on a separate executor and exempt from rate limits — a `Priority` on `Message` and a second factory.
- **Batching / digest**: an `AggregatingSender` decorator that buffers per user and flushes hourly.
- **Delivery receipts**: a webhook updates an `Attempt` record; the service becomes an observer of provider events too.
- **Rate limit gate**: insert `rateLimiter.allow(userId + ":" + ch)` before `send` — one line, because the limiter is already designed.

> [!question] Spot the bug
> `RetryingSender` retries even when the provider accepted the message but the response timed out. What makes that safe? (Only the provider-side idempotency key, which is why `Message` carries one.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Event bus instead of direct calls | Producers decoupled; new subscribers free | Harder to trace; at-least-once means dedupe is mandatory |
| Decorators for retry/logging | Composable, per-channel order possible | Stack order matters (retry inside logging, or logging per attempt) |
| In-memory dedupe set | Zero infrastructure | Per-pod; duplicates across pods until it moves to Redis |
| Factory assembles the stack | One place to change the policy | Every channel gets the same stack unless the factory grows |

## Red flags to avoid

> [!warning] What loses points here
> - One `NotificationService.send(user, text)` with `if (sms) ... else if (email)` and provider calls inline.
> - Retry counter as a field on a shared sender.
> - Dedupe with `if (!seen.contains(k)) { seen.add(k); send(); }` — two threads, two sends.
> - Forgetting opt-outs: sending marketing SMS to someone who opted out is a compliance issue, not a bug.
> - Describing Kafka for ten minutes; this is the in-process design.

## Interview script

- **Minute 0–4**: confirm channels, template model, event-driven entry, retries, dedupe, rate limit; put provider SDKs and delivery receipts out of scope.
- **Minute 5–8**: nouns; split into *bus*, *service with gates*, *senders*. Mention you shipped a template-based SMS flow and what broke (duplicates on producer retry) — one sentence.
- **Minute 9–15**: diagram; name Observer, Strategy, Decorator, Factory Method with one smell each.
- **Minute 16–19**: API table; show `Message` is immutable and carries the idempotency key.
- **Minute 20–25**: concurrency: executor per subscriber, `newKeySet().add` for dedupe, stateless senders, Redis `SET NX` for multi-pod.
- **Minute 26–40**: code `Sender`, `RetryingSender`, `SenderFactory`, `NotificationService.notify`.
- **Minute 41–45**: extensions: durable queue, OTP lane, digest decorator.

## Related

### Patterns
- [[Observer]] · [[Strategy]] · [[Decorator]] · [[Factory Method]] · [[Chain of Responsibility]] — the alternative for the gates

### Concurrency
- [[Blocking Queues & Producer-Consumer]] · [[Threads & Executors]] · [[ConcurrentHashMap Internals]] · [[Thread-Safe Class Design]]

### Similar problems
- [[Design a Rate Limiter]] — the gate you reuse
- [[Design a Pub-Sub System]] — the bus, done properly with offsets
- [[Design a Logging Framework]] — appenders are senders by another name

### Framework
- [[45-Minute LLD Framework]] · [[Clarifying Questions Bank]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Draw the decorator stack for SMS and say which layer sees a failed attempt first. Then write the dedupe line from memory.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Logging outside retry (one line per message) or inside (one line per attempt)? Which would on-call want?
- [ ]
