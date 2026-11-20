---
title: Abstract Factory
type: pattern
category: Creational
tier: recognise
tags: [pattern, creational, recognise]
aliases: [Abstract Factory pattern, Factory of factories, Product family factory]
summary: "Abstract Factory creates families of related objects that must be used together — all the pieces for one payment provider (client, webhook verifier, refund handler), all the widgets of one UI theme — through one interface with a method per product, so a client configured with one factory can never mix a Razorpay client with a Stripe verifier; recognise it, name it as 'a factory of related products', and reach for it only when there are two or more products that must match."
related: ["[[Design Patterns Overview]]", "[[Factory Method]]", "[[Builder]]", "[[Strategy]]", "[[Design a Notification System]]", "[[Design a Cab Booking System]]"]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Abstract Factory

> [!abstract] In one sentence
> When several products must come from the same family — the client, the webhook verifier and the refund handler of one payment provider — put their creation behind one interface with one method per product, implement it once per family, and let the application pick the factory; mixing families becomes impossible by construction, which is the only reason to prefer it over a plain [[Factory Method]] per product.

**Map:** [[Design Patterns MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A notification system has SMS and email; each has a sender and a delivery-status parser specific to the provider. Is that two Factory Methods or one Abstract Factory — and what would go wrong with two?

## Intent

Provide an interface for creating families of related or dependent objects without specifying their concrete classes.

## Problem it solves (the smell)

Products created separately from different factories drift out of step: a `StripeClient` paired with a `RazorpayWebhookVerifier` because two configuration values disagreed; a dark-theme button next to a light-theme dialog. The family constraint is invisible in code until one factory groups the products.

## Structure

```mermaid
classDiagram
    class PaymentProviderFactory {
        <<interface>>
        +client() PaymentClient
        +verifier() WebhookVerifier
        +refunds() RefundHandler
    }
    class RazorpayFactory
    class StripeFactory
    class PaymentClient {
        <<interface>>
    }
    class WebhookVerifier {
        <<interface>>
    }
    class RefundHandler {
        <<interface>>
    }
    PaymentProviderFactory <|.. RazorpayFactory
    PaymentProviderFactory <|.. StripeFactory
    PaymentProviderFactory ..> PaymentClient : creates
    PaymentProviderFactory ..> WebhookVerifier : creates
    PaymentProviderFactory ..> RefundHandler : creates
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Abstract Factory — Structure.excalidraw]]
> [[Abstract Factory — Structure.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



Roles: **AbstractFactory** (one method per product type), **ConcreteFactory** (one per family), **AbstractProduct**s, **ConcreteProduct**s, **Client** (holds one factory, uses only abstract products).

## Java implementation

```java
import java.util.*;

interface PaymentClient { String charge(long paise); }
interface WebhookVerifier { boolean verify(String payload, String signature); }
interface RefundHandler { String refund(String paymentRef); }

interface PaymentProviderFactory {                               // one family, three products
    PaymentClient client();
    WebhookVerifier verifier();
    RefundHandler refunds();
    String name();
}

final class RazorpayFactory implements PaymentProviderFactory {
    private final String secret;
    RazorpayFactory(String secret) { this.secret = secret; }
    public PaymentClient client() { return paise -> "rzp_pay_" + paise; }
    public WebhookVerifier verifier() { return (p, s) -> s.equals("rzp:" + secret + ":" + p.hashCode()); }   // provider-specific scheme
    public RefundHandler refunds() { return ref -> "rzp_rfnd_" + ref; }
    public String name() { return "razorpay"; }
}

final class StripeFactory implements PaymentProviderFactory {
    public PaymentClient client() { return paise -> "pi_" + paise; }
    public WebhookVerifier verifier() { return (p, s) -> s.startsWith("t=") && s.contains("v1="); }
    public RefundHandler refunds() { return ref -> "re_" + ref; }
    public String name() { return "stripe"; }
}

final class PaymentsModule {                                     // the client: configured with one family, cannot mix
    private final PaymentClient client; private final WebhookVerifier verifier; private final RefundHandler refunds;
    PaymentsModule(PaymentProviderFactory f) { client = f.client(); verifier = f.verifier(); refunds = f.refunds(); }
    String pay(long paise) { return client.charge(paise); }
    boolean webhook(String payload, String signature) { return verifier.verify(payload, signature); }
    String refund(String ref) { return refunds.refund(ref); }
}

class Demo {
    static void run() {
        Map<String, PaymentProviderFactory> families = Map.of("razorpay", new RazorpayFactory("s3cr3t"), "stripe", new StripeFactory());
        PaymentsModule payments = new PaymentsModule(families.get("razorpay"));   // one config key selects the whole family
        String ref = payments.pay(50_000);
        System.out.println(ref + " " + payments.refund(ref) + " " + payments.webhook("evt", "rzp:s3cr3t:" + "evt".hashCode()));
    }
}
```

## A real example from fintech/backend

Multi-provider payments (client + verifier + refunds + settlement-report parser per provider), cloud SDK families (an `S3Client` must pair with the same region's `SqsClient` credentials provider), test doubles: a `FakeProviderFactory` returns fakes for all three products so the module under test is consistent.

> [!example] Where Spring and the JDK use it
> `javax.xml.parsers.DocumentBuilderFactory` / `TransformerFactory` (abstract factories with provider lookup); JDBC's `DataSource` yields `Connection`s that yield `Statement`s of the same driver family; Spring's `BeanFactory` is an abstract factory at the level of "any bean"; `ClientHttpRequestFactory` implementations produce requests and responses of one HTTP library.

## Trade-offs

| You gain | You sacrifice |
|---|---|
| Families cannot be mixed; switching families is one wiring change | A new *product type* changes the factory interface and every concrete factory |
| Products share configuration (credentials) through the factory | More interfaces than most problems need — YAGNI below two matched products |

## Related patterns and how to tell them apart

- [[Factory Method]] — one product by key; Abstract Factory is several that must match. Each method of an abstract factory is a factory method.
- [[Builder]] — assembles one complex object; Abstract Factory creates several simple ones.
- [[Strategy]] — the products are often strategies; the factory ensures they come from one family.

## LLD problems that use it

**No problem in this vault uses it in its core.** As a follow-up only: [[Design a Notification System]] (a provider *family* — sender, delivery-status parser and template renderer chosen together per vendor) and [[Design a Cab Booking System]] (a region's pricing, matching and compliance rules chosen together). Name it in the follow-up and move on.

## Interview script

"Each provider ships a client, a webhook verifier and a refund handler that must match, so I group them behind `PaymentProviderFactory` and configure the module with one factory — a Razorpay client can never meet a Stripe verifier. With a single product I would not do this; it is one factory method." Say "factory of a family" and the interviewer has heard enough.

## Spot the misuse

```java
// snippet — an abstract factory with one product, and a client that still mixes families
interface ThemeFactory { Button button(); }                                         // one product: it is just a Factory Method
class Checkout { PaymentClient c = razorpayFactory.client(); WebhookVerifier v = stripeFactory.verifier(); }   // two factories held: the guarantee is gone
```

> [!example]- The fix
> Collapse the single-product factory into a factory method; make the client hold one factory and derive every product from it.

## Related

### Prerequisites
- [[Factory Method]] — each method of the abstract factory

### Builds on this
- [[Builder]], [[Strategy]] — the neighbours above

### Problems that use it
- [[Design a Notification System]] · [[Design a Cab Booking System]]

## Personal understanding

> [!question] Explain it without the note
> In two sentences: what makes Abstract Factory different from three Factory Methods, and when would you refuse to use it?

### Mastery checklist
- [ ] I can state the intent in one sentence
- [ ] I can name a JDK example
- [ ] I can name when NOT to use it (one product)
- [ ] I can tell it from Factory Method and Builder to a colleague

## Open questions
- [ ] When the family gains a fourth product, is adding a method to the factory interface acceptable, or is that the sign the family was wrong?
