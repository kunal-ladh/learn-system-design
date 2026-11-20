---
title: Adapter
type: pattern
category: Structural
tier: core
tags: [pattern, structural, core]
aliases: [Adapter pattern, Wrapper for a foreign interface, Anti-corruption layer]
summary: "Adapter makes a class you do not control (a payment gateway SDK, a partner API, a legacy module) look like the interface your code wants, by wrapping it in a class that translates calls, types and errors — so the domain depends on its own PaymentGateway interface and a new provider is a new adapter; it differs from Decorator (same interface, added behaviour) and Facade (a simpler interface over many classes), and in a backend it is the anti-corruption layer between your model and every third party."
related: ["[[Design Patterns Overview]]", "[[Decorator]]", "[[Facade]]", "[[Dependency Inversion Principle]]", "[[Design a Notification System]]", "[[Design a Cab Booking System]]", "[[Design a Food Ordering System]]"]
priority: high
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Adapter

> [!abstract] In one sentence
> Define the interface your domain wants (`PaymentGateway.charge(Money, Card) → ChargeResult`), then write one small class per provider that implements it by calling the provider's SDK and translating its types, units, errors and quirks — so the SDK's `RazorpayClient.createPayment(Map<String,Object>)` never appears in your services, swapping providers is a new adapter, and the test suite runs against a fake implementation of your interface.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> Your `PaymentGateway` interface takes `Money` in paise and returns a sealed `ChargeResult`; the provider's SDK takes a `double` in rupees, returns a `Map` and throws a checked `ProviderException` with numeric codes. List the four translations the adapter must do, and say which of them is the one most often forgotten.

## Intent

Convert the interface of a class into another interface clients expect, letting classes work together that could not otherwise because of incompatible interfaces.

## Problem it solves (the smell)

SDK types in domain signatures (`void pay(RazorpayOrder order)`), provider error codes checked in services (`if (e.getCode() == 1023)`), unit conversions scattered (`amount * 100` in three places), and a provider swap that touches forty files. The adapter is the single place where "their world" becomes "our world".

## Structure

```mermaid
classDiagram
    class PaymentGateway {
        <<interface>>
        +charge(Money, CardToken) ChargeResult
    }
    class RazorpayAdapter {
        -client: RazorpaySdk
        +charge(Money, CardToken) ChargeResult
    }
    class StripeAdapter {
        -client: StripeSdk
        +charge(Money, CardToken) ChargeResult
    }
    class RazorpaySdk {
        +createPayment(Map) Map
    }
    class CheckoutService {
        -gateway: PaymentGateway
    }
    PaymentGateway <|.. RazorpayAdapter
    PaymentGateway <|.. StripeAdapter
    RazorpayAdapter --> RazorpaySdk : adaptee
    CheckoutService --> PaymentGateway : target
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Adapter — Structure.excalidraw]]
> [[Adapter — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **Target** (your interface), **Adaptee** (the foreign class), **Adapter** (implements Target, holds and calls the Adaptee), **Client** (your service, which sees only Target). Object adapter (composition, shown) over class adapter (inheritance from the adaptee) — always, in Java.

## Java implementation

```java
import java.util.*;

record Money(long paise) { double rupees() { return paise / 100.0; } }
record CardToken(String value) {}

sealed interface ChargeResult permits ChargeResult.Charged, ChargeResult.Declined, ChargeResult.Unavailable {
    record Charged(String providerRef) implements ChargeResult {}
    record Declined(String reason) implements ChargeResult {}
    record Unavailable(String cause) implements ChargeResult {}
}

interface PaymentGateway {                                               // the target: our words, our types, our units
    ChargeResult charge(Money amount, CardToken card);
}

// --- the adaptee: a third-party SDK we cannot change (simulated) ---
final class RazorpaySdk {
    static final class ProviderException extends Exception {
        final int code;
        ProviderException(int code, String msg) { super(msg); this.code = code; }
    }
    Map<String, Object> createPayment(Map<String, Object> request) throws ProviderException {   // rupees as double, a Map in, a Map out
        double amount = (Double) request.get("amount");
        if (amount > 100_000) throw new ProviderException(1023, "limit exceeded");
        if (amount == 13.0) return Map.of("status", "failed", "error_description", "card declined");
        return Map.of("status", "captured", "id", "pay_" + (long) (amount * 100));
    }
}

final class RazorpayAdapter implements PaymentGateway {                  // the only class that knows the SDK
    private final RazorpaySdk client;
    RazorpayAdapter(RazorpaySdk client) { this.client = client; }

    @Override public ChargeResult charge(Money amount, CardToken card) {
        Map<String, Object> req = Map.of("amount", amount.rupees(), "currency", "INR", "token", card.value());   // 1: units and shape
        try {
            Map<String, Object> res = client.createPayment(req);
            if ("captured".equals(res.get("status"))) return new ChargeResult.Charged((String) res.get("id"));   // 2: their status words -> our result type
            return new ChargeResult.Declined(String.valueOf(res.get("error_description")));
        } catch (RazorpaySdk.ProviderException e) {                                                              // 3: checked, numeric errors -> our outcomes
            return e.code == 1023 ? new ChargeResult.Declined("amount over provider limit") : new ChargeResult.Unavailable(e.getMessage());
        } catch (RuntimeException e) {                                                                            // 4: anything else the SDK throws stays contained
            return new ChargeResult.Unavailable(e.getClass().getSimpleName());
        }
    }
}

final class CheckoutService {
    private final PaymentGateway gateway;
    CheckoutService(PaymentGateway gateway) { this.gateway = gateway; }
    String checkout(long paise, String token) {
        return switch (gateway.charge(new Money(paise), new CardToken(token))) {
            case ChargeResult.Charged c -> "paid " + c.providerRef();
            case ChargeResult.Declined d -> "declined: " + d.reason();
            case ChargeResult.Unavailable u -> "try later: " + u.cause();
        };
    }
}

class Demo {
    static void run() {
        CheckoutService svc = new CheckoutService(new RazorpayAdapter(new RazorpaySdk()));
        System.out.println(svc.checkout(50_000, "tok"));        // paid pay_50000
        System.out.println(svc.checkout(1_300, "tok"));         // declined: card declined
        System.out.println(svc.checkout(20_000_000, "tok"));    // declined: amount over provider limit
        CheckoutService test = new CheckoutService((m, c) -> new ChargeResult.Charged("fake"));   // a fake: the interface is ours, so tests are trivial
        System.out.println(test.checkout(1, "x"));              // paid fake
    }
}
```

## A real example from fintech/backend

Every partner integration: the NSDL callback payload adapted into a domain `KycResult`; two SMS providers behind one `SmsSender`; a credit bureau's XML-over-HTTP behind `CreditReportProvider`; the bank's core-banking SOAP client behind `LedgerPostingPort`. The adapter is also where retries, idempotency keys and timeouts specific to that provider live (as decorators around it, or inside it when they are provider-specific). The domain tests use fakes of the port; the adapter tests use recorded provider responses.

> [!example] Where Spring and the JDK use it
> `Arrays.asList` adapts an array to `List`; `InputStreamReader` adapts bytes to chars; `Collections.enumeration`/`list` between `Enumeration` and `Iterator`; `java.nio.channels.Channels` between streams and channels. Spring: `HandlerAdapter` (`DispatcherServlet` calls many handler types through one interface), `WebMvcConfigurerAdapter` (historical), `ClientHttpRequestFactory` implementations adapting Apache/Jetty/JDK clients, Spring Data's `RestClientAdapter`/`WebClientAdapter` for HTTP interface clients, `MessageConverter`s between wire formats and objects.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| The domain depends on its own interface; providers are swappable | One class per provider, plus mapping code that must be maintained as the SDK changes |
| Units, errors and types translated once | Leaky abstractions when providers differ in capability (refund windows, partial captures) — the target interface must be designed for the lowest common denominator or expose capabilities |
| Tests against fakes of your interface | Hidden provider behaviour (rate limits, eventual consistency) still leaks through timing |
| Decorators (retry, metrics) stack on the target interface for every provider | Adapter-in-adapter chains when a legacy adapter is adapted again |

## Related patterns and how to tell them apart

- [[Decorator]] — same interface in and out, adds behaviour; Adapter *changes* the interface.
- [[Facade]] — a simpler interface over *several* classes you own; Adapter fits one foreign class to an interface you designed.
- [[Proxy]] — same interface, controls access; it is not about translation.
- [[Bridge]] — designed up front to separate abstraction and implementation; Adapter is applied after the fact.
- [[Dependency Inversion Principle]] — the port the adapter implements is the "abstraction owned by the high-level module".

## LLD problems that use it

**In the design:** [[Design an ATM]] (`BankService` is the interface the machine wants; the real implementation wraps the switch or core-banking client).

**Implied wherever a port exists:** [[Design a Notification System]] (each `Sender` wraps a provider SDK — a Strategy from the service's side, an Adapter from the SDK's side), [[Design a Food Ordering System]] and [[Design a Cab Booking System]] (the payment gateway behind a port), [[Design a Key-Value Store]] (`WriteAheadLog` with in-memory and file implementations), [[Design a Job Scheduler]] and [[Design a Rate Limiter]] (the injected clock — the test double adapts time itself).

## Interview script

"Checkout talks to `PaymentGateway`, an interface in our words — paise, a sealed result. The Razorpay adapter is the only class that imports the SDK: it converts units, maps their status strings and error codes to our result, and contains their exceptions. Switching provider is a new adapter; the service and its tests do not change. Retries and metrics wrap the interface as decorators, so they apply to any provider." If asked "why not use the SDK directly?": "its types would spread through forty signatures and its errors through every service; the adapter keeps the blast radius at one class."

## Spot the misuse

```java
// snippet — three problems
interface PaymentGateway { RazorpayPaymentResponse charge(RazorpayPaymentRequest req) throws RazorpayException; }   // 1: the "adapter" interface is the SDK's shape
class CheckoutService {
    void pay(Order o) {
        try { gateway.charge(new RazorpayPaymentRequest(o.total() / 100.0)); }        // 2: unit conversion in the service
        catch (RazorpayException e) { if (e.getCode() == 1023) retryLater(o); }       // 3: provider error codes in the domain
    }
}
```

> [!example]- The fix
> Design the interface from the domain's needs (`charge(Money, CardToken) → ChargeResult`), move the conversion and the error mapping into the adapter, and let the service switch on the sealed result.

## Related

### Prerequisites
- [[Dependency Inversion Principle]] — who owns the interface

### Builds on this
- [[Decorator]], [[Facade]], [[Proxy]], [[Bridge]] — the structural neighbours
- [[Exceptions Design]] — translating provider errors into results

### Problems that use it
- [[Design a Notification System]] · [[Design a Cab Booking System]] · [[Design a Food Ordering System]]

## Personal understanding

> [!question] Explain it without the note
> Write the `PaymentGateway` interface and the adapter's four translations from memory; then explain why the interface is designed before looking at the SDK.

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can draw target, adaptee, adapter, client
- [ ] I can name when NOT to use it (a class you own — change it)
- [ ] I can write an adapter with unit, type, status and error translation in five minutes
- [ ] I can tell it from Decorator and Facade to a colleague

## Open questions
- [ ] When two providers differ in capability (one supports partial refunds), does the target interface expose a capability flag, a sealed `Unsupported` result, or two interfaces?
- [ ] Where do provider-specific retries belong — inside the adapter or as a decorator outside it?
