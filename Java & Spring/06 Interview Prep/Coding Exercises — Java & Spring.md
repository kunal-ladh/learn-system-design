---
title: "Coding Exercises — Java & Spring"
type: guide
category: Interview
tags: [guide, interview, exercises, java, spring]
aliases: [Java & Spring exercises, Spring coding tasks, Hands-on Java & Spring]
summary: "Ten exercises that interviewers actually set for a Java/Spring SDE-2 — a BeanPostProcessor-driven annotation, a custom auto-configuration, a thread-safe LRU, the @Transactional self-invocation trap, a manual-ack Kafka consumer, a RestClient with retries, a virtual-thread executor, record-based DTO mapping, a sealed result type, and a collector pipeline — each with the task, what is being checked, a compiling solution (pure-Java ones compile standalone on Java 21; Spring ones are marked as snippets) and the note to reread when it goes wrong."
related: ["[[Java & Spring 6-Week Plan]]", "[[Java & Spring Readiness Checklist]]", "[[Core Java Interview Questions]]", "[[Spring Interview Questions]]", "[[Bean Lifecycle]]", "[[How Auto-Configuration Works]]", "[[@Transactional Internals]]", "[[Spring Kafka Essentials]]", "[[HTTP Clients — RestClient, WebClient, RestTemplate]]", "[[Virtual Threads]]", "[[Records]]", "[[Sealed Classes]]", "[[Collectors]]"]
created: 2026-11-10
updated: 2026-11-10
---

# Coding Exercises — Java & Spring

> [!abstract] In one sentence
> Interviewers test Java and Spring by making you *build* the mechanism you claim to understand — a post-processor, an auto-configuration, a lock-protected cache, a proxy trap — so each exercise here states the task, what the interviewer is really checking, and a solution you should be able to reproduce in twenty minutes; do them cold first, then compare.

**Map:** [[Interview Prep MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Which two of the ten exercises below can be solved without Spring at all, and which one cannot be demonstrated without running an actual Spring context? Decide before scrolling; it tells you which ones to rehearse in a plain `jshell`/`javac` session and which need a Boot project open.

> [!tip] How to use this guide
> One exercise per day in weeks 3–6 of the [[Java & Spring 6-Week Plan]]. Write the solution yourself in a scratch project *before* opening the solution block; time it; then read the "what is checked" list and the linked note. Tick the item in the [[Java & Spring Readiness Checklist]] only when you can do it without this page.

```mermaid
flowchart LR
    a["1 annotation +<br/>BeanPostProcessor"] --> b["2 auto-<br/>configuration"]
    b --> c["3 thread-safe<br/>LRU"]
    c --> d["4 @Transactional<br/>self-invocation"]
    d --> e["5 Kafka manual<br/>acks"]
    e --> f["6 RestClient<br/>+ retries"]
    f --> g["7 virtual-thread<br/>executor"]
    g --> h["8 record DTO<br/>mapping"]
    h --> i["9 sealed result<br/>type"]
    i --> j["10 collector<br/>pipeline"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Coding Exercises — Java & Spring — Coding Exercises — Java & Spring.excalidraw]]
> [[Coding Exercises — Java & Spring — Coding Exercises — Java & Spring.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

## 1. A custom annotation handled by a `BeanPostProcessor`

**Task.** Create `@Timed` for methods. Any bean with a `@Timed` method must log the call duration, without AOP annotations in the bean itself. **Checked:** you know that annotations do nothing by themselves, that the container exposes bean creation through `BeanPostProcessor`, and that the standard way to add behaviour is to return a proxy from `postProcessAfterInitialization` — plus the classic trap that a proxy changes the bean's class ([[Bean Lifecycle]], [[Spring AOP & Proxies]]).

```java
// snippet — Spring Framework; register TimedBeanPostProcessor as a static @Bean so it is created before other beans
import org.springframework.aop.framework.ProxyFactory;
import org.springframework.beans.factory.config.BeanPostProcessor;
import org.springframework.core.annotation.AnnotationUtils;
import java.lang.annotation.*;
import java.lang.reflect.Method;
import java.util.Arrays;

@Retention(RetentionPolicy.RUNTIME) @Target(ElementType.METHOD)
@interface Timed {}

class TimedBeanPostProcessor implements BeanPostProcessor {
    @Override
    public Object postProcessAfterInitialization(Object bean, String beanName) {
        boolean hasTimed = Arrays.stream(bean.getClass().getMethods())
            .anyMatch(m -> AnnotationUtils.findAnnotation(m, Timed.class) != null);
        if (!hasTimed) return bean;                                   // untouched beans pass through unchanged
        ProxyFactory pf = new ProxyFactory(bean);                     // JDK proxy if the bean has interfaces, else CGLIB
        pf.addAdvice((org.aopalliance.intercept.MethodInterceptor) inv -> {
            Method m = inv.getMethod();
            if (AnnotationUtils.findAnnotation(m, Timed.class) == null) return inv.proceed();
            long t0 = System.nanoTime();
            try { return inv.proceed(); }
            finally { System.out.printf("%s.%s took %d us%n", beanName, m.getName(), (System.nanoTime() - t0) / 1_000); }
        });
        return pf.getProxy(bean.getClass().getClassLoader());
    }
}
```

What to say while coding: "the post-processor runs for every bean after `@PostConstruct`; I return a proxy only when needed; anyone injecting the concrete class now gets a CGLIB subclass, so the class must not be `final`; the same mechanism is what `@Transactional` and `@Async` use."

## 2. A custom auto-configuration

**Task.** Ship a library that auto-registers a `GreetingService` bean, only if none exists and only when `greeting.enabled=true`, configurable through `greeting.prefix`. **Checked:** `@AutoConfiguration`, the `META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports` file, `@ConditionalOnMissingBean`, `@ConditionalOnProperty`, `@EnableConfigurationProperties`, and the ordering story — user `@Configuration` classes are processed before auto-configurations, which is why `ConditionalOnMissingBean` works ([[How Auto-Configuration Works]], [[Conditional Annotations]]).

```java
// snippet — in the library jar: src/main/resources/META-INF/spring/org.springframework.boot.autoconfigure.AutoConfiguration.imports
//   com.example.greeting.GreetingAutoConfiguration
import org.springframework.boot.autoconfigure.AutoConfiguration;
import org.springframework.boot.autoconfigure.condition.*;
import org.springframework.boot.context.properties.*;
import org.springframework.context.annotation.Bean;

@ConfigurationProperties("greeting")
record GreetingProperties(boolean enabled, String prefix) {
    GreetingProperties { if (prefix == null) prefix = "Hello"; }     // default via the compact constructor
}

interface GreetingService { String greet(String name); }

@AutoConfiguration
@ConditionalOnProperty(prefix = "greeting", name = "enabled", havingValue = "true", matchIfMissing = true)
@EnableConfigurationProperties(GreetingProperties.class)
class GreetingAutoConfiguration {
    @Bean
    @ConditionalOnMissingBean(GreetingService.class)                    // the application's own bean wins
    GreetingService greetingService(GreetingProperties props) {
        return name -> props.prefix() + ", " + name;
    }
}
```

Test it with `ApplicationContextRunner`: `.withConfiguration(AutoConfigurations.of(GreetingAutoConfiguration.class)).withPropertyValues("greeting.prefix=Namaste").run(ctx -> assertThat(ctx).hasSingleBean(GreetingService.class))`, and a second run with a user-defined bean to prove the back-off ([[Spring Boot Testing]]).

## 3. A thread-safe LRU cache

**Task.** `LruCache<K, V>` with `get`, `put`, capacity eviction, safe under concurrent access, O(1) operations. **Checked:** you know `LinkedHashMap` in access order with `removeEldestEntry`, that it is not thread-safe, that `get` *mutates* order (so a read lock is not enough), and when you would reach for Caffeine instead ([[ArrayList, LinkedList & ArrayDeque]], [[Locks & Atomics]], [[Spring Cache Abstraction]]).

```java
import java.util.*;
import java.util.concurrent.locks.*;

class LruCache<K, V> {
    private final int capacity;
    private final LinkedHashMap<K, V> map;
    private final ReentrantLock lock = new ReentrantLock();           // get() reorders entries, so even reads must be exclusive

    LruCache(int capacity) {
        this.capacity = capacity;
        this.map = new LinkedHashMap<>(16, 0.75f, true) {            // accessOrder = true: get() moves the entry to the tail
            @Override protected boolean removeEldestEntry(Map.Entry<K, V> eldest) {
                return size() > LruCache.this.capacity;              // called after every put: evict the head
            }
        };
    }

    V get(K key) {
        lock.lock();
        try { return map.get(key); } finally { lock.unlock(); }
    }

    void put(K key, V value) {
        lock.lock();
        try { map.put(key, value); } finally { lock.unlock(); }
    }

    V computeIfAbsent(K key, java.util.function.Function<? super K, ? extends V> loader) {
        lock.lock();
        try {
            V v = map.get(key);
            if (v == null) { v = loader.apply(key); map.put(key, v); }   // loader runs under the lock: fine for cheap loaders only
            return v;
        } finally { lock.unlock(); }
    }

    int size() {
        lock.lock();
        try { return map.size(); } finally { lock.unlock(); }
    }
}
```

Follow-ups they ask: "the loader is slow — now what?" (per-key futures in a `ConcurrentHashMap<K, CompletableFuture<V>>` so one thread loads and the rest wait; this is what Caffeine does), "no lock at all?" (the hand-rolled doubly linked list + `ConcurrentHashMap` from the LeetCode version is *not* thread-safe without a lock either; say so), "TTL?" (store `(value, expiresAt)` and check on `get`).

## 4. The `@Transactional` self-invocation trap

**Task.** Show, with a test, that a `@Transactional` method called from another method of the same bean runs *without* a transaction, then fix it two ways. **Checked:** the proxy mechanism, `TransactionSynchronizationManager.isActualTransactionActive()`, and that the fix is structural (another bean, or self-injection), not an annotation ([[@Transactional Internals]], [[Spring AOP & Proxies]]).

```java
// snippet — Spring Boot test with an embedded database; run and watch the two booleans
import org.springframework.context.annotation.Lazy;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.transaction.support.TransactionSynchronizationManager;

@Service
class LedgerService {
    private final LedgerService self;
    LedgerService(@Lazy LedgerService self) { this.self = self; }    // fix 2: inject the proxy of yourself

    public boolean postViaThis()  { return this.post(); }            // bypasses the proxy: no transaction
    public boolean postViaProxy() { return self.post(); }            // through the proxy: transaction

    @Transactional
    public boolean post() {
        return TransactionSynchronizationManager.isActualTransactionActive();
    }
}

// @SpringBootTest
// class LedgerServiceTest {
//     @Autowired LedgerService service;
//     @Test void selfInvocationHasNoTransaction() {
//         assertThat(service.postViaThis()).isFalse();
//         assertThat(service.postViaProxy()).isTrue();
//     }
// }
```

Fix 1, the one to recommend: move `post()` into a separate `LedgerPoster` bean and inject it. Mention the AspectJ mode (`@EnableTransactionManagement(mode = AdviceMode.ASPECTJ)` with load-time weaving) as the "it exists, nobody uses it" option.

## 5. A Kafka consumer with manual acknowledgement

**Task.** Consume `ledger.events`, process each record idempotently, acknowledge only after a successful write, and send poison records to a dead-letter topic after three attempts. **Checked:** `AckMode.MANUAL_IMMEDIATE`, why auto-commit is wrong for at-least-once, `DefaultErrorHandler` + `DeadLetterPublishingRecoverer`, idempotency keyed on the event id, and the rebalance implications of slow processing ([[Spring Kafka Essentials]], [[Spring Kafka Error Handling, Retries & DLT]], [[Offsets & Commit Strategies]]).

```java
// snippet — spring-kafka; properties: spring.kafka.consumer.enable-auto-commit=false, spring.kafka.listener.ack-mode=manual_immediate
import org.apache.kafka.clients.consumer.ConsumerRecord;
import org.springframework.context.annotation.Bean;
import org.springframework.kafka.annotation.KafkaListener;
import org.springframework.kafka.core.KafkaTemplate;
import org.springframework.kafka.listener.*;
import org.springframework.kafka.support.Acknowledgment;
import org.springframework.util.backoff.FixedBackOff;

class LedgerEventsConsumer {
    private final ProcessedEvents processed;                          // e.g. a table with a unique event_id: the idempotency guard
    private final LedgerWriter writer;
    LedgerEventsConsumer(ProcessedEvents processed, LedgerWriter writer) { this.processed = processed; this.writer = writer; }

    @KafkaListener(topics = "ledger.events", groupId = "ledger-service", concurrency = "3")
    public void onEvent(ConsumerRecord<String, LedgerEvent> rec, Acknowledgment ack) {
        LedgerEvent e = rec.value();
        if (!processed.markIfNew(e.id())) { ack.acknowledge(); return; }   // duplicate after a rebalance/redelivery: skip, still ack
        writer.apply(e);                                              // throws on failure -> error handler retries, then DLT
        ack.acknowledge();                                            // commit only after the write succeeded
    }

    @Bean
    DefaultErrorHandler errorHandler(KafkaTemplate<Object, Object> template) {
        var recoverer = new DeadLetterPublishingRecoverer(template);  // ledger.events.DLT by default, headers carry the exception
        var handler = new DefaultErrorHandler(recoverer, new FixedBackOff(1_000L, 2));   // 1 + 2 retries = 3 attempts
        handler.addNotRetryableExceptions(IllegalArgumentException.class);              // bad payloads go straight to the DLT
        return handler;
    }
}

record LedgerEvent(String id, String accountId, long paise) {}
interface ProcessedEvents { boolean markIfNew(String eventId); }
interface LedgerWriter { void apply(LedgerEvent e); }
```

Say out loud: "processing time must stay under `max.poll.interval.ms` or the consumer is kicked out and the partition rebalances; the DLT keeps the partition moving; the idempotency table is what makes at-least-once safe."

## 6. A `RestClient` with timeouts and retries

**Task.** Call a partner API with connect/read timeouts, retry idempotent calls on 5xx and I/O errors with exponential backoff, and never retry a POST that may have been applied. **Checked:** `RestClient` is the modern synchronous client, timeouts live in the request factory, `@Retryable` (Spring Framework 7) or a `RetryTemplate`, and the idempotency reasoning ([[HTTP Clients — RestClient, WebClient, RestTemplate]], [[Resilience — @Retryable & @ConcurrencyLimit]]).

```java
// snippet — Spring Framework 7 / Boot 4 (@Retryable moved into spring-core resilience; on Boot 3 use spring-retry's @Retryable + @EnableRetry)
import org.springframework.boot.web.client.RestClientCustomizer;
import org.springframework.context.annotation.*;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.resilience.annotation.*;
import org.springframework.web.client.*;
import java.time.Duration;

@Configuration
@EnableResilientMethods
class PartnerClientConfig {
    @Bean
    RestClient partnerClient(RestClient.Builder builder) {
        var factory = new SimpleClientHttpRequestFactory();
        factory.setConnectTimeout(Duration.ofSeconds(2));
        factory.setReadTimeout(Duration.ofSeconds(5));
        return builder.baseUrl("https://partner.example.com").requestFactory(factory).build();
    }
}

class PartnerGateway {
    private final RestClient client;
    PartnerGateway(RestClient client) { this.client = client; }

    @Retryable(includes = {ResourceAccessException.class, HttpServerErrorException.class},
               maxAttempts = 4, delay = 200, multiplier = 2, maxDelay = 2_000)   // 1 call + 3 retries: 200 ms, 400 ms, 800 ms
    public Balance balance(String accountId) {                                   // GET: idempotent, safe to retry
        return client.get().uri("/accounts/{id}/balance", accountId).retrieve().body(Balance.class);
    }

    public Receipt pay(String idempotencyKey, Payment p) {                       // POST: retry only with an idempotency key the partner honours
        return client.post().uri("/payments").header("Idempotency-Key", idempotencyKey).body(p).retrieve().body(Receipt.class);
    }
}

record Balance(long paise) {}
record Payment(String to, long paise) {}
record Receipt(String id) {}
```

## 7. A virtual-thread executor for fan-out I/O

**Task.** Fetch three downstream resources concurrently, with a 2-second overall deadline, using virtual threads; explain why this is not "parallel streams". **Checked:** `Executors.newVirtualThreadPerTaskExecutor()`, one task per blocking call, `CompletableFuture` composition with a timeout, no pooling of virtual threads, and the pinning caveats ([[Virtual Threads]], [[CompletableFuture]], [[Virtual Threads in Spring Boot]]). This one compiles and runs on Java 21:

```java
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;

class FanOut {
    record Profile(String name) {}
    record Limits(long dailyPaise) {}
    record Offers(List<String> ids) {}
    record Dashboard(Profile profile, Limits limits, Offers offers) {}

    static Profile loadProfile(String id) { sleep(300); return new Profile("user-" + id); }
    static Limits  loadLimits(String id)  { sleep(500); return new Limits(50_000_00L); }
    static Offers  loadOffers(String id)  { sleep(400); return new Offers(List.of("cashback", "fd")); }

    static Dashboard dashboard(String userId) throws Exception {
        try (ExecutorService vt = Executors.newVirtualThreadPerTaskExecutor()) {   // one virtual thread per task; close() waits
            var profile = CompletableFuture.supplyAsync(() -> loadProfile(userId), vt);
            var limits  = CompletableFuture.supplyAsync(() -> loadLimits(userId), vt);
            var offers  = CompletableFuture.supplyAsync(() -> loadOffers(userId), vt);
            return CompletableFuture.allOf(profile, limits, offers)
                .orTimeout(2, TimeUnit.SECONDS)                                  // overall deadline, not per call
                .thenApply(v -> new Dashboard(profile.join(), limits.join(), offers.join()))
                .join();
        }                                                                        // ~500 ms wall clock instead of 1200
    }

    static void sleep(long ms) {
        try { Thread.sleep(Duration.ofMillis(ms)); } catch (InterruptedException e) { Thread.currentThread().interrupt(); }
    }

    public static void main(String[] args) throws Exception {
        long t0 = System.currentTimeMillis();
        System.out.println(dashboard("42") + " in " + (System.currentTimeMillis() - t0) + " ms");
    }
}
```

Say: "virtual threads make blocking cheap, so I write blocking code per task and let the scheduler multiplex; a parallel stream would use the common ForkJoin pool, which is sized for CPU work, not for three 500 ms waits. On 21, `synchronized` around the blocking call would pin the carrier — use `ReentrantLock` or move to 24+ where JEP 491 fixes it. `StructuredTaskScope` is the next step but is still a preview API through Java 27."

## 8. Record-based DTO mapping

**Task.** Map a JPA-style entity graph to a response DTO with records: nested records, a derived field, a `Money` value type with validation, and a static factory that fails on bad input. **Checked:** compact constructors, immutability, `equals`/`hashCode`/`toString` for free, why records are DTOs and not entities, and Jackson's record support ([[Records]], [[Immutability in Java]], [[Jackson 3 in Spring Boot 4]]). Compiles standalone:

```java
import java.math.BigDecimal;
import java.time.Instant;
import java.util.*;

record Money(long paise) {
    Money {
        if (paise < 0) throw new IllegalArgumentException("negative amount: " + paise);
    }
    static Money ofRupees(String s) { return new Money(new BigDecimal(s).movePointRight(2).longValueExact()); }
    BigDecimal rupees() { return BigDecimal.valueOf(paise, 2); }
}

// the "entity" side: mutable, identity-based, what JPA hands you
class AccountEntity {
    Long id; String number; String ownerName; List<EntryEntity> entries = new ArrayList<>();
}
class EntryEntity {
    Long id; long paise; Instant at; String memo;
}

// the API side: immutable, value-based, shaped for the client
record EntryDto(long id, Money amount, Instant at, String memo) {
    static EntryDto from(EntryEntity e) { return new EntryDto(e.id, new Money(e.paise), e.at, e.memo == null ? "" : e.memo); }
}

record AccountDto(long id, String number, String owner, Money balance, List<EntryDto> recent) {
    AccountDto {
        recent = List.copyOf(recent);                                   // defensive copy: the record cannot be mutated through the list
        Objects.requireNonNull(number, "number");
    }
    static AccountDto from(AccountEntity a, int recentCount) {
        long balance = a.entries.stream().mapToLong(e -> e.paise).sum();
        List<EntryDto> recent = a.entries.stream()
            .sorted(Comparator.comparing((EntryEntity e) -> e.at).reversed())
            .limit(recentCount)
            .map(EntryDto::from)
            .toList();
        return new AccountDto(a.id, a.number, a.ownerName, new Money(balance), recent);
    }
}
```

Say: "records are nominal tuples with a canonical constructor I can validate in; they are final and shallowly immutable, so I copy collections; I keep them out of JPA because entities need identity and mutability; Jackson maps them by component name without annotations."

## 9. A sealed-interface result type

**Task.** Model the outcome of a payment attempt as a type the compiler can check exhaustively, and handle it with a pattern-matching `switch`. **Checked:** `sealed`/`permits`, records as cases, exhaustive `switch` without `default`, record deconstruction patterns, and why this beats exceptions for expected outcomes ([[Sealed Classes]], [[Pattern Matching]], [[Switch Expressions & Patterns]]). Compiles on Java 21:

```java
import java.util.*;

sealed interface PaymentResult permits PaymentResult.Success, PaymentResult.Declined, PaymentResult.Retry {
    record Success(String receiptId, long paise) implements PaymentResult {}
    record Declined(String reason, boolean permanent) implements PaymentResult {}
    record Retry(java.time.Duration after) implements PaymentResult {}
}

class PaymentHandler {
    static String describe(PaymentResult r) {
        return switch (r) {                                            // exhaustive: adding a fourth case breaks compilation here
            case PaymentResult.Success(String id, long paise) -> "paid " + paise + " paise, receipt " + id;
            case PaymentResult.Declined(String reason, boolean permanent) when permanent -> "declined for good: " + reason;
            case PaymentResult.Declined(String reason, boolean permanent) -> "declined, may retry: " + reason;
            case PaymentResult.Retry(var after) -> "retry after " + after.toMillis() + " ms";
        };
    }

    static PaymentResult attempt(long paise, Random rng) {
        int roll = rng.nextInt(10);
        if (roll < 6) return new PaymentResult.Success(UUID.randomUUID().toString(), paise);
        if (roll < 9) return new PaymentResult.Retry(java.time.Duration.ofSeconds(2));
        return new PaymentResult.Declined("insufficient funds", false);
    }
}
```

Say: "exceptions are for the unexpected; a declined payment is a normal outcome, so it is data. The sealed hierarchy makes the set of outcomes closed, the switch exhaustive, and the compiler the reviewer when someone adds a case."

## 10. A collector pipeline without gatherers

**Task.** From a list of ledger entries, produce per-account totals, the top three accounts by volume, a split into credits and debits, and the running balance per account — with the Streams API and `Collectors` only. **Checked:** `groupingBy` with downstream collectors, `partitioningBy`, `teeing`, `mapMulti`, when a stream is the wrong tool (running totals), and boxing awareness ([[Streams API]], [[Collectors]], [[Boxing, Integer Cache & Numeric Pitfalls]]). Compiles standalone:

```java
import java.util.*;
import java.util.function.*;
import java.util.stream.*;

class LedgerQueries {
    record Entry(String account, long paise) {}          // positive = credit, negative = debit

    static Map<String, Long> totals(List<Entry> es) {
        return es.stream().collect(Collectors.groupingBy(Entry::account, TreeMap::new, Collectors.summingLong(Entry::paise)));
    }

    static List<Map.Entry<String, Long>> topByVolume(List<Entry> es, int n) {
        return es.stream()
            .collect(Collectors.groupingBy(Entry::account, Collectors.summingLong(e -> Math.abs(e.paise()))))
            .entrySet().stream()
            .sorted(Map.Entry.<String, Long>comparingByValue().reversed())
            .limit(n)
            .toList();
    }

    static Map<Boolean, List<Entry>> creditsAndDebits(List<Entry> es) {
        return es.stream().collect(Collectors.partitioningBy(e -> e.paise() >= 0));   // always both keys, even when empty
    }

    record Stats(long count, long net) {}
    static Stats stats(List<Entry> es) {
        return es.stream().collect(Collectors.teeing(Collectors.counting(), Collectors.summingLong(Entry::paise), Stats::new));
    }

    // running balance per account: stateful -> a plain loop is clearer and faster than any stream trick
    static Map<String, List<Long>> runningBalances(List<Entry> es) {
        Map<String, List<Long>> out = new LinkedHashMap<>();
        Map<String, Long> running = new HashMap<>();
        for (Entry e : es) {
            long bal = running.merge(e.account(), e.paise(), Long::sum);
            out.computeIfAbsent(e.account(), k -> new ArrayList<>()).add(bal);
        }
        return out;
    }

    // mapMulti: one-to-many without the allocation of flatMap's inner streams
    static List<String> alerts(List<Entry> es, long debitLimit) {
        return es.stream().<String>mapMulti((e, sink) -> {
            if (e.paise() < -debitLimit) sink.accept(e.account() + ": large debit " + -e.paise());
            if (e.paise() == 0) sink.accept(e.account() + ": zero entry");
        }).toList();
    }

    public static void main(String[] args) {
        var es = List.of(new Entry("A", 500), new Entry("B", -200), new Entry("A", -700), new Entry("C", 0), new Entry("B", 900));
        System.out.println(totals(es));                 // {A=-200, B=700, C=0}
        System.out.println(topByVolume(es, 2));         // [A=1200, B=1100]
        System.out.println(creditsAndDebits(es).get(false).size());   // 2
        System.out.println(stats(es));                  // Stats[count=5, net=500]
        System.out.println(runningBalances(es));        // {A=[500, -200], B=[-200, 700], C=[0]}
        System.out.println(alerts(es, 600));            // [A: large debit 700, C: zero entry]
    }
}
```

Say: "`groupingBy` with a downstream collector is the workhorse; `teeing` combines two collectors in one pass; `partitioningBy` guarantees both keys; running state is a loop. Stream gatherers (`Stream.gather`, final in 24) would express the running balance as a `Gatherers.scan`, but on 21 the loop is the honest answer."

## Related

- Plan and tracking: [[Java & Spring 6-Week Plan]] (one exercise per day from week 3), [[Java & Spring Readiness Checklist]]
- Question banks the exercises feed: [[Core Java Interview Questions]], [[Spring Interview Questions]], [[Spring Boot Internals Interview Questions]], [[Kafka Interview Questions]]
- Mechanisms behind each exercise: [[Bean Lifecycle]], [[How Auto-Configuration Works]], [[Locks & Atomics]], [[@Transactional Internals]], [[Spring Kafka Error Handling, Retries & DLT]], [[Resilience — @Retryable & @ConcurrencyLimit]], [[Virtual Threads]], [[Records]], [[Sealed Classes]], [[Collectors]]
- The DSA vault holds the LeetCode version of the LRU cache (LC 146) with the hand-rolled list; this one is the production shape.

## Personal understanding

> [!question] Explain it without the note
> For each exercise, write the one-line "what is being checked" from memory before re-reading it; the ones you cannot name are the ones to redo.

### Mastery checklist
- [ ] 1, 2 and 4 done in a real Boot project with a passing test
- [ ] 3, 7, 8, 9, 10 written cold in under 20 minutes each and compiled first time
- [ ] 5 and 6 explained aloud with the failure modes (rebalance, duplicate, non-idempotent retry)
- [ ] Each "say out loud" paragraph rehearsed once

## Open questions
- [ ] Rewrite exercise 7 with `StructuredTaskScope` on a 25+ JDK with preview enabled and compare the cancellation behaviour on timeout.
- [ ] Exercise 3: measure the lock-based cache against Caffeine under 8 threads with JMH; at what read ratio does the single lock become the bottleneck?
- [ ] Exercise 10: express the running balance with `Gatherers.scan` on Java 24+ and decide whether it reads better than the loop.
