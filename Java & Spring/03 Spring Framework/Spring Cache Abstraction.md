---
title: Spring Cache Abstraction
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: ["@Cacheable", "@CacheEvict", "@CachePut", CacheManager, Redis cache]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[Spring AOP & Proxies]]", "[[@Transactional Internals]]", "[[Serialization]]", "[[Jackson 3 in Spring Boot 4]]", "[[Testing Spring Applications]]", "[[Performance Tuning a Spring Boot Service]]"]
summary: "@Cacheable/@CachePut/@CacheEvict are proxy advice (CacheInterceptor) over a CacheManager of named Cache instances — Caffeine per pod or Redis shared — keyed by a SpEL expression over the arguments; know the default key rules, that null is cached unless unless='#result == null', that sync=true stops a stampede only per JVM, that eviction and the write are not atomic, and that the Redis serializer decides whether a deploy breaks your cache."
created: 2026-11-04
updated: 2026-11-04
---

# Spring Cache Abstraction

> [!abstract] In one sentence
> A method annotated `@Cacheable` is wrapped by a proxy that computes a key from the arguments, looks it up in a named `Cache` from the `CacheManager`, and only invokes the method on a miss — the abstraction fixes the *interface*, and the provider (Caffeine in-JVM, Redis across pods) fixes the consistency, TTL and serialization semantics you actually have to reason about.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `@Cacheable("corp") CorporateDTO find(String code, boolean includeLimits)` — what is the default cache key? Then `@CacheEvict("corp", key = "#code")` — does it evict the entry `find("C1", true)` created?

## Definition

`@EnableCaching` registers `CacheInterceptor`, an AOP advice ([[Spring AOP & Proxies]]) driven by `CacheOperationSource`, which reads `@Cacheable` (read-through: skip the method on a hit), `@CachePut` (always run, then store), `@CacheEvict` (remove one key or `allEntries`), and `@Caching` (several on one method). Keys come from a `KeyGenerator` — default `SimpleKeyGenerator`: single argument → the argument itself, several → a `SimpleKey` of all of them, none → `SimpleKey.EMPTY` — or from a SpEL `key` expression. Storage is a `CacheManager` resolving names to `Cache` objects; Boot auto-configures one from the classpath or `spring.cache.type`: `caffeine`, `redis`, `simple` (`ConcurrentHashMap`, no eviction), `jcache`, `none`.

## Problem solved

Removes the "check map, call, put" boilerplate and, more importantly, centralises TTL, eviction and serialization decisions in configuration instead of in each service. Changing from per-pod Caffeine to shared Redis is a property change plus a serializer, not a rewrite.

## How it works

```mermaid
flowchart TD
    c["caller.find(code, true)"] --> p["Proxy: CacheInterceptor"]
    p --> k["key = SimpleKey(code, true)<br/>or SpEL #code"]
    k --> cond{"condition true?"}
    cond -->|"no"| inv["invoke method, no caching"]
    cond -->|"yes"| get["cache 'corp'.get(key)"]
    get --> hit{"hit?"}
    hit -->|"yes"| ret["return cached value<br/>(method body never runs)"]
    hit -->|"no"| sync{"sync = true?"}
    sync -->|"yes"| lock["cache.get(key, loader)<br/>one loader per JVM"]
    sync -->|"no"| run["invoke method"]
    lock --> put["unless? -> put(key, result)"]
    run --> put
    put --> ret2["return result"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Spring Cache Abstraction — How it works.excalidraw]]
> [[Spring Cache Abstraction — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Expression context.** `#code` / `#p0` / `#a0` for arguments (names need the `-parameters` compiler flag, which Boot's build plugins set), `#root.methodName`, `#root.target`, `#result` (only in `unless`, `@CachePut` key, and `@CacheEvict(beforeInvocation = false)`). `condition` is evaluated *before* the call and gates everything; `unless` is evaluated *after* and vetoes only the put.

**Null handling.** A `null` result is cached by default (Caffeine and the simple cache store a `NullValue` marker; Redis stores it too, so a missing corporate is remembered until TTL). `unless = "#result == null"` prevents that. `Optional` results are unwrapped: an empty Optional caches as null.

**Eviction ordering.** `@CacheEvict` runs *after* a successful invocation by default; `beforeInvocation = true` evicts first, so a failing method still clears the stale entry. Neither is atomic with the database write: between commit and evict another pod can read and re-cache the old value. With `spring.cache.type=redis` the `RedisCacheManager` can be made transaction-aware (`transactionAware()`), deferring puts/evicts to `afterCommit` ([[@Transactional Internals]]) — which closes that window from the inside of this JVM but not across pods.

**Stampede.** `@Cacheable(sync = true)` uses `Cache.get(key, Callable)` so that concurrent misses in one JVM run the loader once; across pods there is no coordination unless the provider offers it. `sync` cannot be combined with `unless` or other cache operations on the same method.

**Serialization on Redis.** Default `RedisCacheConfiguration` serializes keys as strings and values with `JdkSerializationRedisSerializer` — the class must be `Serializable`, and *any* field change breaks deserialization of entries written by the previous deploy. Configure `GenericJackson2JsonRedisSerializer` (Spring Data Redis 4 / Boot 4 ships a Jackson 3 variant, `GenericJackson3JsonRedisSerializer` — check the exact name in the Data Redis 4 docs) with a type hint, or version the cache name (`corp-v2`) on each incompatible change ([[Serialization]]).

## Self-invocation

A `@Cacheable` method called from a sibling method in the same bean never reaches `CacheInterceptor` — your own notes on `CorporateServiceImpl.getCorporateForPayouts` describe exactly this. Move the cached method to its own bean, or inject the bean into itself with `@Lazy`.

## Code

The `SimpleKeyGenerator` contract and the read-through-with-`sync` behaviour reproduced without Spring, including the stampede difference.

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.function.Supplier;

/** SimpleKeyGenerator: one arg -> the arg; several -> SimpleKey(all); none -> EMPTY. */
record SimpleKey(Object... parts) {
    static final SimpleKey EMPTY = new SimpleKey();
    static Object of(Object... args) { return args.length == 1 && args[0] != null ? args[0] : args.length == 0 ? EMPTY : new SimpleKey(args); }
    @Override public boolean equals(Object o) { return o instanceof SimpleKey k && Arrays.deepEquals(parts, k.parts); }
    @Override public int hashCode() { return Arrays.deepHashCode(parts); }
    @Override public String toString() { return "SimpleKey" + Arrays.toString(parts); }
}

/** A Cache with get(key, loader) — the primitive behind @Cacheable(sync = true). */
class SyncCache<K, V> {
    private final ConcurrentHashMap<K, V> store = new ConcurrentHashMap<>();
    final List<String> loads = Collections.synchronizedList(new ArrayList<>());
    V get(K key, Supplier<V> loader) {                    // ConcurrentHashMap.computeIfAbsent: one loader per key per JVM
        return store.computeIfAbsent(key, k -> { loads.add("load " + k); return loader.get(); });
    }
    V getNoSync(K key, Supplier<V> loader) {              // sync = false: check, then load, then put — races on a miss
        V v = store.get(key);
        if (v == null) { loads.add("load " + key); v = loader.get(); store.put(key, v); }
        return v;
    }
}

class Demo {
    public static void main(String[] args) throws Exception {
        System.out.println(SimpleKey.of("C1") + " | " + SimpleKey.of("C1", true) + " | " + SimpleKey.of());
        System.out.println("evict key 'C1' hits the 2-arg entry? " + SimpleKey.of("C1").equals(SimpleKey.of("C1", true)));

        SyncCache<String, String> cache = new SyncCache<>();
        ExecutorService pool = Executors.newFixedThreadPool(8);
        Supplier<String> slowDb = () -> { try { Thread.sleep(50); } catch (InterruptedException e) { } return "corp"; };
        List<Future<String>> fs = new ArrayList<>();
        for (int i = 0; i < 8; i++) fs.add(pool.submit(() -> cache.getNoSync("C1", slowDb)));
        for (var f : fs) f.get();
        System.out.println("sync=false, 8 concurrent misses -> loads: " + cache.loads.size());
        cache.loads.clear(); fs.clear();
        for (int i = 0; i < 8; i++) fs.add(pool.submit(() -> cache.get("C2", slowDb)));
        for (var f : fs) f.get();
        System.out.println("sync=true,  8 concurrent misses -> loads: " + cache.loads.size());
        pool.shutdown();
    }
}
```

The annotations as you should write them:

```java
// snippet
@Service
public class CorporateLookup {                                   // separate bean: no self-invocation
    @Cacheable(cacheNames = "corp", key = "#code", unless = "#result == null", sync = true)
    public CorporateDTO find(String code) { return repo.findByCode(code).map(mapper::toDto).orElse(null); }

    @CachePut(cacheNames = "corp", key = "#result.code")       // write-through after an update
    public CorporateDTO update(UpdateCorporate cmd) { return mapper.toDto(repo.save(apply(cmd))); }

    @CacheEvict(cacheNames = "corp", key = "#code", beforeInvocation = true)
    public void deactivate(String code) { repo.deactivate(code); }

    @Caching(evict = { @CacheEvict(cacheNames = "corp", allEntries = true), @CacheEvict(cacheNames = "limits", allEntries = true) })
    public void reloadAll() { }
}
```

## Configuration

```yaml
spring:
  cache:
    type: redis
    cache-names: [corp, limits]
    redis:
      time-to-live: 10m
      cache-null-values: false      # equivalent of unless='#result == null' for every cache
      key-prefix: "customer-svc:"
      use-key-prefix: true
  data:
    redis:
      host: ${REDIS_HOST}
      timeout: 200ms
```

Per-cache TTLs need a `RedisCacheManagerBuilderCustomizer` bean (`withCacheConfiguration("limits", defaultCacheConfig().entryTtl(Duration.ofMinutes(1)))`).

## What changed in Spring 6 → 7

Framework 6.1 added `CompletableFuture` and reactive return types in `@Cacheable` (`Cache.retrieve`), so an async method can be cached without blocking. Boot 4 moves Redis cache auto-configuration into the modular `spring-boot-data-redis` jar and switches the JSON serializer helpers to Jackson 3 (`tools.jackson`), which is a wire-format change if you used `GenericJackson2JsonRedisSerializer` with default typing — plan a cache-name bump during the 3→4 migration ([[Jackson 3 in Spring Boot 4]]). Boot 4.1 adds `@RedisListener` auto-configuration (pub/sub), unrelated to caching but often confused with it.

## Pitfalls

> [!warning] Common mistakes
> - **Self-invocation** — the `getCorporateForPayouts` case.
> - **Mismatched keys.** `@Cacheable` with the default key on two arguments and `@CacheEvict(key = "#code")` never evict the same entry; always state `key` explicitly on both.
> - **Caching `null`** for "not found" — a new corporate stays invisible for one TTL.
> - **Mutable cached objects with Caffeine.** The cache returns the *same instance*; a caller that mutates it poisons the cache for everyone in the pod.
> - **JDK serialization on Redis.** Field changes break old entries; use JSON and version cache names.
> - **Per-pod Caffeine with evict-on-write.** Only the writing pod evicts; the others serve stale data until TTL — the caveat in your own notes.
> - **`allEntries = true` on Redis with `KEYS`.** Clears by scanning the key prefix; on a large keyspace it blocks Redis. Keep caches small or evict by key.

## How it shows up at work

The customer service caches `corporate-single` with `key = "#p0"` and evicts it in a sibling method; when the evict runs through a self-call the stale entry survives, which is the bug pattern to describe. Moving the cache to Redis (already in use for other things) fixes cross-pod staleness but introduces TTL + serializer decisions and a round trip (~1 ms) per hit — for hot, rarely-changing data a two-level approach (Caffeine in front of Redis with a short local TTL) is the usual compromise. In the inventory manager a `@Cacheable` on stock levels would be wrong: stock changes every reservation, so the cache would be mostly invalidations; cache the SKU catalogue, not the counts.

## Interview questions

1. **How does `@Cacheable` work?** Proxy advice computes a key, checks the named cache, invokes the method only on a miss, stores the result; the body does not run on a hit.
2. **Default key?** The single argument, a `SimpleKey` of all arguments, or `SimpleKey.EMPTY`.
3. **`@CachePut` vs `@Cacheable`?** Put always runs the method and updates the cache; Cacheable skips it on a hit.
4. **`condition` vs `unless`?** Before the call, gates caching; after the call, vetoes storing, can see `#result`.
5. **How to avoid caching null?** `unless = "#result == null"` or `spring.cache.redis.cache-null-values=false`.
6. **Is cache update consistent with the DB write?** No; use `beforeInvocation`, transaction-aware cache manager, short TTLs, or accept staleness.
7. **What does `sync = true` guarantee?** One loader per key per JVM; nothing across pods.
8. **Why can a deploy break a Redis cache?** JDK-serialized values are tied to the class shape; JSON plus versioned cache names avoids it.

## Related

### Prerequisites
- [[Spring AOP & Proxies]]

### Builds on this
- [[@Transactional Internals]] — transaction-aware eviction
- [[Serialization]] · [[Jackson 3 in Spring Boot 4]] — the Redis value format
- [[Testing Spring Applications]] — `spring.cache.type=none` in tests
- [[Performance Tuning a Spring Boot Service]]

### Questions it answers
- [[Spring Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard
- [ ] I can name when NOT to use it
- [ ] I have solved three problems with it without hints
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which caches in the customer service have an evict path that runs through self-invocation?
- [ ] What serializer do the Redis caches use today, and did the last entity change break old entries silently?
