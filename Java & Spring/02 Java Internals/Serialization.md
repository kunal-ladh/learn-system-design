---
title: "Serialization"
type: concept
category: Java Internals
tags: [concept, java-internals]
aliases: [Java serialization, Serializable, serialVersionUID, transient, readObject, ObjectInputFilter, Deserialization gadget, Externalizable]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Records]]", "[[Reflection & Annotations]]", "[[Immutability in Java]]", "[[Jackson 3 in Spring Boot 4]]", "[[Schema Registry & Serialization]]", "[[Spring Cache Abstraction]]", "[[JVM Architecture & Class Loading]]", "[[Java 9]]", "[[Java 16]]", "[[Java 17]]"]
summary: "Java serialization writes an object graph (with cycles and shared references preserved) as a stream of class descriptors and field values that ObjectInputStream rebuilds without calling constructors, controlled by serialVersionUID (mismatch = InvalidClassException), transient (skipped), and the readObject/writeObject/readResolve/writeReplace hooks — hooks that make deserializing untrusted bytes remote code execution (gadget chains), which is why JEP 290 (Java 9) added ObjectInputFilter and JEP 415 (Java 17) context-specific filter factories, why records (Java 16) deserialize through their canonical constructor, and why a Spring service should use JSON, Avro or Protobuf for anything that crosses a process boundary, including the RedisTemplate default serializer."
created: 2026-11-04
updated: 2026-11-04
---

# Serialization

> [!abstract] In one sentence
> Java serialization is a built-in, graph-preserving, constructor-bypassing object encoding whose stream names the classes to instantiate — which makes it convenient for same-JVM snapshots, brittle across class versions (`serialVersionUID`), and dangerous when the bytes come from outside (`readObject` gadget chains), so modern code confines it with `ObjectInputFilter` or avoids it with JSON/Avro/Protobuf.

**Map:** [[Java Internals MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A `Serializable` class has a `final transient Map<String, String> cache = new HashMap<>()` field and no custom `readObject`. After deserialization, what does `cache` hold, and why was the field initialiser not run?

## Definition

`java.io.Serializable` is a marker interface. `ObjectOutputStream.writeObject(o)` writes a stream (magic `0xACED`, version `5`) of **class descriptors** (`TC_CLASSDESC`: class name, `serialVersionUID`, flags, field names and types, then the superclass descriptor) followed by field values, with **handles** so that a reference seen before is written as a back-reference — cycles and shared sub-objects survive. `ObjectInputStream.readObject()` loads the named class, checks that the stream's `serialVersionUID` equals the class's (declared, or computed by SHA-1 over the class's name, modifiers, interfaces, fields and methods — so any recompilation can change it; mismatch throws `InvalidClassException`), allocates the instance **without calling its constructor** (the first non-`Serializable` superclass's no-arg constructor *is* called), and fills fields reflectively. `static` and `transient` fields are not written and come back as `null`/`0`/`false` — the predict question: `cache` is `null`, because field initialisers are part of the constructor that was bypassed. Hooks: `private void writeObject(ObjectOutputStream)` / `readObject(ObjectInputStream)` (call `defaultWriteObject`/`defaultReadObject` and add your own), `Object writeReplace()` / `readResolve()` (substitute another object — the singleton and serialization-proxy idioms), `Externalizable` (`writeExternal`/`readExternal`, public no-arg constructor *is* called), `@Serial` ([[Java 17]]) to have the compiler check hook signatures. Enums serialize by name only. [[Records]] ([[Java 16]]) serialize their components and deserialize **through the canonical constructor**, so invariants hold; custom `writeObject`/`readObject` are ignored for records, `writeReplace`/`readResolve` work, and `serialVersionUID` is `0L` and not checked unless declared.

## Problem solved

Serialization exists so a graph of Java objects can leave the heap: to a file, a socket (RMI, JMX), a session store, a cache, and come back as the same graph. Three design choices made it both powerful and the source of twenty years of CVEs: the stream is self-describing (it names classes, so the receiver needs no schema and will instantiate whatever is named), it bypasses constructors (so invariants are not enforced), and it runs code during decoding (`readObject`, `readResolve`, plus whatever `hashCode`/`compareTo` a `HashMap`/`TreeMap` in the stream triggers while rebuilding). An attacker who controls the bytes chains existing classes on the classpath — a *gadget chain*, e.g. the Apache Commons Collections `InvokerTransformer` chain — into arbitrary method calls. The remedies: filter what may be instantiated and how deep the graph may be (JEP 290, [[Java 9]], backported to 8u121; JEP 415, [[Java 17]]), or do not use it across trust boundaries at all — JSON, Avro and Protobuf describe *data*, not classes.

## How it works

**Writing.** `writeObject` walks the graph depth-first: for each new object write `TC_OBJECT`, its class descriptor (or a handle to one already written), then the field values of each class in the hierarchy from the top-most `Serializable` superclass down, calling a class's own `writeObject` hook if present; references already written become `TC_REFERENCE` + handle.

**Reading.** `readObject` reads the descriptor, resolves the class with `Class.forName(name, false, loader)` (the loader is the "latest user-defined" loader on the stack — the source of `ClassNotFoundException` in app servers and in [[JVM Architecture & Class Loading]] puzzles), compares `serialVersionUID`, creates the instance via a special constructor accessor that calls the nearest non-serializable superclass constructor, assigns fields, runs `readObject` hooks (which may call `defaultReadObject`), then `readResolve` if declared.

**Filtering (JEP 290 / 415).** An `ObjectInputFilter` sees every class about to be resolved, plus the array length, depth, reference count and stream size so far, and answers `ALLOWED`, `REJECTED` or `UNDECIDED`. Configure globally with `-Djdk.serialFilter="com.niyo.**;java.base/*;!*"` (pattern language: `maxdepth=`, `maxrefs=`, `maxbytes=`, `maxarray=`, class globs, `!` to reject), per stream with `ois.setObjectInputFilter(...)`, or — JEP 415 — with a **filter factory** (`ObjectInputFilter.Config.setSerialFilterFactory`) that combines the global filter with a context-specific one, and the helpers `ObjectInputFilter.allowFilter`, `rejectFilter`, `rejectUndecidedClass`. The rule for untrusted input is an allow-list ending in `!*`.

```mermaid
flowchart TD
    rd["ObjectInputStream.readObject()"] --> desc["read TC_CLASSDESC:<br/>name, SUID, fields"]
    desc --> filt{"ObjectInputFilter<br/>(JEP 290/415)"}
    filt -->|"REJECTED"| ice["InvalidClassException"]
    filt -->|"ALLOWED / UNDECIDED"| load["Class.forName via<br/>latest user loader"]
    load --> suid{"SUID matches?"}
    suid -->|"no"| ice
    suid -->|"yes"| alloc["allocate: call first<br/>non-Serializable superclass ctor"]
    alloc --> rec{"record?"}
    rec -->|"yes"| canon["read components,<br/>call canonical constructor"]
    rec -->|"no"| fill["assign fields reflectively<br/>transient/static skipped"]
    fill --> hook["readObject hook (if any)"]
    hook --> res["readResolve (if any)"]
    canon --> res
    res --> done["object graph with<br/>shared refs restored"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Serialization — How it works.excalidraw]]
> [[Serialization — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

The stream for a small object, field by field:

> [!example] Serialized Money(amount=100, currency=INR) stream layout
> ![[Serialization — Serialized Money(amount=100, currency=INR) stream layout.excalidraw]]
> [[Serialization — Serialized Money(amount=100, currency=INR) stream layout.excalidraw|Open in Excalidraw]] — flags 0x02 = SC_SERIALIZABLE; the class name is what a filter checks and what an attacker controls; the SUID is what breaks after a recompile

%% excalidraw-spec
{"kind": "array", "title": "Serialized Money(amount=100, currency=INR) stream layout", "values": ["AC ED 00 05", "TC_OBJECT", "TC_CLASSDESC", "\"Money\"", "SUID 8 bytes", "flags 0x02", "2 fields", "J amount", "L currency", "TC_ENDBLOCKDATA", "superclass: null", "values: 100, TC_STRING INR"], "highlight": [4, 11], "caption": "flags 0x02 = SC_SERIALIZABLE; the class name is what a filter checks and what an attacker controls; the SUID is what breaks after a recompile"}
%%

## Code

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.io.*;

class SerializationFacts {
    // a class that survives versioning and restores a transient field
    static final class Session implements Serializable {
        @Serial private static final long serialVersionUID = 1L;         // declare it, or every recompile may change it
        private final String userId;
        private final long createdAt;
        private transient Map<String, String> cache;                      // not written; null after readObject
        Session(String userId) { this.userId = userId; this.createdAt = System.currentTimeMillis(); this.cache = new HashMap<>(); }
        @Serial private void readObject(ObjectInputStream in) throws IOException, ClassNotFoundException {
            in.defaultReadObject();                                       // fields first
            if (userId == null) throw new InvalidObjectException("userId required");   // validate: no constructor ran
            cache = new HashMap<>();                                      // rebuild what transient dropped
        }
    }

    // a record: serialized as components, rebuilt through the canonical constructor
    record Money(long minor, String currency) implements Serializable {
        Money { if (currency == null || currency.length() != 3) throw new IllegalArgumentException("currency"); }
    }

    // singleton: readResolve returns the canonical instance instead of the deserialized copy
    static final class Registry implements Serializable {
        @Serial private static final long serialVersionUID = 1L;
        static final Registry INSTANCE = new Registry();
        private Registry() { }
        @Serial private Object readResolve() { return INSTANCE; }
    }

    static byte[] write(Object o) throws IOException {
        ByteArrayOutputStream bytes = new ByteArrayOutputStream();
        try (ObjectOutputStream out = new ObjectOutputStream(bytes)) { out.writeObject(o); }
        return bytes.toByteArray();
    }

    // reading with an allow-list filter (JEP 290); untrusted input must end with !*
    static Object readFiltered(byte[] data) throws IOException, ClassNotFoundException {
        try (ObjectInputStream in = new ObjectInputStream(new ByteArrayInputStream(data))) {
            in.setObjectInputFilter(ObjectInputFilter.Config.createFilter(
                "SerializationFacts$*;java.util.HashMap;java.lang.String;java.lang.Long;maxdepth=10;maxrefs=1000;maxbytes=65536;!*"));
            return in.readObject();
        }
    }

    // JEP 415: a process-wide factory that ANDs the global filter with a per-stream one
    static void installFilterFactory() {
        ObjectInputFilter.Config.setSerialFilterFactory((current, next) ->
            current == null ? next : ObjectInputFilter.merge(next, current));
    }

    // Spot the bug: deserializing bytes that came from the network with no filter
    static Object readTrusting(byte[] fromTheNetwork) throws IOException, ClassNotFoundException {
        try (ObjectInputStream in = new ObjectInputStream(new ByteArrayInputStream(fromTheNetwork))) {
            return in.readObject();                                       // any class on the classpath may be instantiated
        }
    }
}
```

**Spot the bug:** `readTrusting` — the bytes decide which classes are loaded and which `readObject`/`readResolve` hooks run. With a gadget-bearing library on the classpath (older Commons Collections, Commons BeanUtils, some Spring and Groovy versions) this is remote code execution. Set a filter (`readFiltered`), or better, never accept Java-serialized bytes from outside the process.

## Performance characteristics

| Aspect | Java serialization | Jackson JSON | Avro / Protobuf |
|---|---|---|---|
| size | large: class names, field names, 8-byte SUID per class, handles | medium: field names repeated per object | small: schema external, varints |
| speed | slow: reflection per field, descriptor lookups, synchronized `ObjectStreamClass` cache | fast: generated accessors, `ObjectMapper` caches | fastest: generated code |
| graph with cycles / shared refs | preserved via handles | not by default (`@JsonIdentityInfo`) | not supported |
| schema evolution | add fields: ok with same SUID; rename/retype: break | tolerant (`FAIL_ON_UNKNOWN_PROPERTIES=false`) | explicit rules, schema registry |
| cross-language | Java only | any | any |
| security of untrusted input | RCE unless filtered | safe by default (no polymorphic typing enabled) | safe |
| constructor / invariants | bypassed (records: enforced) | via constructors or setters | generated builders |
| memory on read | whole graph, plus a handle table | streaming parser possible | streaming |

## Pitfalls

> [!warning] Common mistakes
> - No declared `serialVersionUID`: a recompile (even adding a method) changes the computed one and old data fails with `InvalidClassException`. Declare `1L` and bump it only on incompatible changes.
> - Believing the constructor runs: it does not; `final` fields are set reflectively, field initialisers do not run, `transient` fields are default-valued. Validate in `readObject` or use a record.
> - A non-`Serializable` superclass without a no-arg constructor: `InvalidClassException: no valid constructor`.
> - A `Serializable` class with a non-`Serializable` field (a `Logger`, a `DataSource`, a lambda that captured one): `NotSerializableException` at runtime, not compile time. Mark it `transient`.
> - Lambdas: serializable only if the target interface is (`Runnable & Serializable` casts); the result is tied to the exact compiler output and class.
> - Deserializing untrusted bytes with no `ObjectInputFilter`: gadget chains. Allow-list, `!*`, and limits on depth/refs/bytes.
> - A `HashMap` or `TreeMap` in the stream calls `hashCode`/`compareTo` on keys during rebuild — code execution before your `readObject` ever runs.
> - `readResolve` without `writeReplace` on a non-final class: a subclass instance is replaced by the superclass singleton.
> - Using it for HTTP session or cache payloads that outlive a deployment: every class change becomes a session wipe or a cache miss storm.
> - `Externalizable` with a private constructor: `InvalidClassException`; it needs a public no-arg constructor.

## How it shows up at work

The place it hides in a Boot 3 service is Spring Data Redis: a `RedisTemplate<Object, Object>` without an explicit serializer uses `JdkSerializationRedisSerializer`, so the keys in Redis start with `\xac\xed\x00\x05`, the Node/NestJS services cannot read them, a class change invalidates the whole cache, and anyone who can write to that Redis can feed a gadget chain to every pod on its next `GET`. Use `StringRedisTemplate` plus `GenericJackson2JsonRedisSerializer` (`GenericJacksonJsonRedisSerializer` with Jackson 3 in Boot 4 — see [[Jackson 3 in Spring Boot 4]]), and the same for `@Cacheable` values through `RedisCacheConfiguration.serializeValuesWith` ([[Spring Cache Abstraction]]). Spring Session's JDBC/Redis stores default to JDK serialization of session attributes — a login with a changed `UserDetails` class after a deploy is the classic "everyone logged out". Kafka has a `JavaSerializer` that nobody should use; events go as JSON or Avro with a registry ([[Schema Registry & Serialization]]). JPA needs `Serializable` only for composite ids (`@EmbeddedId`, `@IdClass`) and for entities you put in a session or second-level cache. If you must keep JDK serialization anywhere (an in-JVM snapshot, a legacy RMI client), set `-Djdk.serialFilter` on the container's `JAVA_TOOL_OPTIONS` and treat the filter like a firewall rule.

## Interview questions

1. **What does `Serializable` do?** Marks a class as eligible for `ObjectOutputStream`; no methods; the stream carries class name, SUID, fields and shared-reference handles.
2. **What is `serialVersionUID` and why declare it?** The version stamp compared on read; computed from the class structure if absent, so any recompile can break compatibility.
3. **What does `transient` do?** Excludes the field from the stream; it comes back as its default value, not its initialiser value.
4. **Is the constructor called on deserialization?** No for `Serializable` classes (the first non-serializable superclass's no-arg constructor is); yes for `Externalizable` (public no-arg) and records (canonical constructor).
5. **Why is deserialization dangerous?** The stream names classes to instantiate and triggers `readObject`/`readResolve`/`hashCode`; gadget chains on the classpath turn that into RCE.
6. **How do you defend it?** `ObjectInputFilter` allow-list with `!*` and depth/refs/bytes limits (JEP 290), a filter factory for context-specific filters (JEP 415), or avoid Java serialization across trust boundaries.
7. **`readResolve` vs `writeReplace`?** `writeReplace` substitutes the object written; `readResolve` substitutes the object returned (singletons, serialization proxies).
8. **How do records serialize?** By components, deserialized through the canonical constructor so invariants hold; custom `readObject`/`writeObject` are ignored, SUID defaults to `0L` and is not checked unless declared.

## Related

### Prerequisites
- [[Reflection & Annotations]] — how fields are filled without a constructor
- [[JVM Architecture & Class Loading]] — which loader resolves the stream's class names

### Builds on this
- [[Records]] — canonical-constructor deserialization
- [[Immutability in Java]] — why bypassed constructors matter for invariants
- [[Jackson 3 in Spring Boot 4]] — the JSON replacement
- [[Schema Registry & Serialization]] — Avro/Protobuf on Kafka
- [[Spring Cache Abstraction]] — Redis cache value serializers
- [[Java 9]], [[Java 16]], [[Java 17]] — JEP 290, records, JEP 415 and `@Serial`

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the stream layout and the read path (filter, SUID, allocate, fill, hooks) on a whiteboard
- [ ] I can explain why constructors are bypassed and what records change
- [ ] I can write a JEP 290 filter pattern for an allow-list from memory
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our Redis keys still start with `ACED 0005`, and which service writes them?
- [ ] Is `jdk.serialFilter` set anywhere in our base image, and what would break if it were `!*`?

Sources: https://openjdk.org/jeps/290 · https://openjdk.org/jeps/415 · https://openjdk.org/jeps/395
