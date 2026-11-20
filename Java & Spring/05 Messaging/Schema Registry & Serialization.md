---
title: Schema Registry & Serialization
type: concept
category: Kafka
tags: [concept, kafka]
aliases: [Schema Registry, Avro, Protobuf, JSON Schema, Serdes, Wire format]
priority: medium
status: not-started
confidence: 1
week: 5
last_reviewed:
next_review:
summary: "Kafka carries bytes; a serializer decides the contract between producer and consumer, and a schema registry turns that contract into a versioned, compatibility-checked artefact referenced by a 4-byte id in each record — which is how you evolve a payload without coordinating every deploy, and what plain JSON silently gives up."
related: ["[[Kafka Producers]]", "[[Spring Kafka Essentials]]", "[[Spring Kafka Error Handling, Retries & DLT]]", "[[Kafka Storage Internals]]", "[[Messaging Reliability Patterns]]"]
created: 2026-11-04
updated: 2026-11-04
---

# Schema Registry & Serialization

> [!abstract] In one sentence
> A serializer turns your object into the bytes Kafka stores and a deserializer must reverse it exactly; with a schema registry the producer registers the schema once, writes `[magic 0][schema id int32][payload]`, and the consumer fetches the schema by id — so the registry, not the deploy order, enforces that a new field, a removed field or a renamed enum will not break a consumer that has not been updated.

**Map:** [[Messaging MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your Node service adds a required field to a JSON event and deploys. The Java consumer was built last month. What happens at the consumer — and which of the three failure moments (produce, poll, handle) does it happen at?

## Definition

- **Serializer / deserializer (Serde)**: the `Serializer<T>`/`Deserializer<T>` pair configured on the producer (`key.serializer`, `value.serializer`) and consumer. Built-ins: `String`, `Long`, `ByteArray`; Spring adds `JsonSerializer`/`JsonDeserializer` (Jackson) and `ErrorHandlingDeserializer`.
- **Schema registry**: a service (Confluent Schema Registry, AWS Glue Schema Registry, Apicurio, Karapace) storing schemas under a **subject** (by default `<topic>-key` / `<topic>-value`) with a **version** and a global **id**, and enforcing a **compatibility mode** on registration.
- **Formats**: **Avro** (compact binary, schema required to read, rich evolution rules), **Protobuf** (binary, field numbers, forward-compatible by design), **JSON Schema** (text, validation only, weakest evolution).
- **Compatibility**: `BACKWARD` (new schema reads old data — consumers upgrade first; default), `FORWARD` (old schema reads new data — producers upgrade first), `FULL` (both), each with a `_TRANSITIVE` variant checking all versions, and `NONE`.

## Problem solved

With plain JSON, the contract is "whatever the producer's class looks like today". Removing a field, renaming an enum constant or changing a number to a string breaks consumers at *poll* time (deserialisation) or at *handle* time (`NullPointerException` on a missing field), and nothing stops the deploy. A registry moves the check to produce time: a producer with an incompatible schema fails to register and cannot send. It also shrinks payloads (Avro/Protobuf carry no field names) and gives you a catalogue of what each topic contains. [[Spring Kafka Error Handling, Retries & DLT]] handles the poll-time failure once it has happened; this note is about preventing it.

## How it works

```mermaid
sequenceDiagram
    participant P as Producer (KafkaAvroSerializer)
    participant R as Schema Registry
    participant K as Kafka
    participant C as Consumer (KafkaAvroDeserializer)
    P->>R: POST /subjects/txn-value/versions (schema)
    R->>R: compatibility check vs latest
    R-->>P: id = 17 (cached locally)
    P->>K: record bytes = 0x00 | 0x00000011 | avro payload
    C->>K: fetch
    K-->>C: record bytes
    C->>R: GET /schemas/ids/17 (once, then cached)
    R-->>C: writer schema
    C->>C: decode with writer schema,<br/>resolve to reader schema
```

1. **Wire format.** `[0x00][int32 schema id][payload]`. The magic byte lets a deserializer reject non-registry bytes; the id is global across subjects. Protobuf adds message-index bytes after the id for nested types. A consumer that receives bytes without the magic byte throws `SerializationException` — the classic symptom of a producer that was not switched over.
2. **Registration and caching.** The serializer registers (or looks up) the schema on first use per subject and caches the id in memory; `auto.register.schemas=false` in production makes the producer fail if the schema is not already registered by CI, which is how you keep schema changes in code review.
3. **Avro evolution.** The reader applies *schema resolution* between the writer's schema (from the registry) and its own: new fields need defaults to be backward compatible, removed fields need defaults in the old schema to be forward compatible, field renames are only safe with aliases, type promotions are limited (int → long → float → double, string ↔ bytes). Enums: adding a symbol is forward-incompatible unless the reader schema has a default symbol.
4. **Protobuf evolution.** Fields are identified by number; unknown fields are preserved; `required` does not exist in proto3 — so adding and removing fields is safe as long as numbers are never reused (`reserved`). Changing a field's type or number is a break.
5. **JSON Schema.** The registry validates the payload against the schema and checks compatibility in terms of `additionalProperties`, `required` and type constraints; it does not shrink the payload and the rules are weaker — a reasonable choice when Node consumers want readable JSON.
6. **Subject naming.** `TopicNameStrategy` (default: one schema per topic), `RecordNameStrategy` (schema per record type, many types per topic), `TopicRecordNameStrategy` (both). Event-sourced topics with several event types use the last one.
7. **Without a registry.** Spring's `JsonSerializer` writes type information in a `__TypeId__` header (configurable, `spring.json.add.type.headers`), and `JsonDeserializer` needs `spring.json.trusted.packages` or a type mapping. Keep classes tolerant: `@JsonIgnoreProperties(ignoreUnknown = true)`, never remove fields, only add optional ones — a hand-enforced `BACKWARD` mode.

Prediction answer: with plain JSON nothing happens at produce; at poll the Java `JsonDeserializer` ignores the unknown field (if configured to) or throws `UnrecognizedPropertyException` (if not), and the container spins unless `ErrorHandlingDeserializer` is in place. With a registry in `BACKWARD` mode a *required* field without a default would have been rejected at registration — the producer deploy fails, the consumer never sees it.

The bytes of one Avro-encoded record as the broker stores them:

> [!example] Registry wire format: magic byte, schema id, payload
> ![[Schema Registry & Serialization — Registry wire format- magic byte, schema id, payload.excalidraw]]
> [[Schema Registry & Serialization — Registry wire format- magic byte, schema id, payload.excalidraw|Open in Excalidraw]]

%% excalidraw-spec
{"kind": "bits", "title": "Registry wire format: magic byte, schema id, payload", "rows": [{"label": "magic", "bits": "00000000"}, {"label": "schema id = 17", "bits": "00000000000000000000000000010001"}, {"label": "payload (Avro, zig-zag varints)", "bits": "0010101001101101..."}], "highlight_cols": [0]}
%%

## Configuration that matters

| Property | Where | Default | Choose | Why |
|---|---|---|---|---|
| Compatibility (subject) | registry | BACKWARD | `BACKWARD_TRANSITIVE` for consumer-first shops, `FULL` for shared topics | Deploy-order independence |
| `auto.register.schemas` | producer | true | **false** in prod, register in CI | Schema changes are reviewed |
| `use.latest.version` | producer | false | false | Serialize with the schema in the code, not the registry's latest |
| `schema.registry.url` | both | — | the registry endpoint | Also `basic.auth.*` on Confluent Cloud |
| `value.subject.name.strategy` | both | `TopicNameStrategy` | `TopicRecordNameStrategy` for multi-type topics | Subject layout |
| `specific.avro.reader` | consumer | false | true | Generated classes instead of `GenericRecord` |
| `spring.json.trusted.packages` | Spring consumer | — | your package list | Deserialisation safety |
| `spring.json.add.type.headers` | Spring producer | true | false for cross-language topics | Node consumers ignore the header anyway |
| `spring.deserializer.value.delegate.class` | `ErrorHandlingDeserializer` | — | the real deserializer | Poison bytes do not spin the container |
| `max.schemas.per.subject` | registry | 1000 | default | Runaway registrations |

## Code

Spring Kafka with Confluent's Avro serde (the Glue Schema Registry serde has the same shape with `GlueSchemaRegistryKafkaSerializer`):

```yaml
spring:
  kafka:
    producer:
      key-serializer: org.apache.kafka.common.serialization.StringSerializer
      value-serializer: io.confluent.kafka.serializers.KafkaAvroSerializer
      properties:
        schema.registry.url: https://registry.internal:8081
        auto.register.schemas: false
    consumer:
      key-deserializer: org.apache.kafka.common.serialization.StringDeserializer
      value-deserializer: org.springframework.kafka.support.serializer.ErrorHandlingDeserializer
      properties:
        spring.deserializer.value.delegate.class: io.confluent.kafka.serializers.KafkaAvroDeserializer
        schema.registry.url: https://registry.internal:8081
        specific.avro.reader: true
```

```java
// snippet
@KafkaListener(topics = "txn-posted", groupId = "ledger-service")
void onTxn(ConsumerRecord<String, TxnPosted> rec) {     // TxnPosted generated from txn_posted.avsc by the avro-maven-plugin
    ledger.apply(rec.value().getAccountId(), rec.value().getAmountMinor());
}
```

The wire format, parsed and produced in compiling Java — small enough to memorise, and the thing to check first when a consumer logs "Unknown magic byte":

```java
import java.nio.ByteBuffer;
import java.util.*;

/** Confluent wire format: [magic 0x00][schema id int32 big-endian][payload]. */
class RegistryWireFormat {
    static final byte MAGIC = 0;
    record Framed(int schemaId, byte[] payload) {}

    static byte[] frame(int schemaId, byte[] payload) {
        ByteBuffer b = ByteBuffer.allocate(5 + payload.length);
        b.put(MAGIC).putInt(schemaId).put(payload);
        return b.array();
    }

    static Framed parse(byte[] bytes) {
        if (bytes == null || bytes.length < 5) throw new IllegalArgumentException("too short for registry framing");
        ByteBuffer b = ByteBuffer.wrap(bytes);
        byte magic = b.get();
        if (magic != MAGIC) throw new IllegalArgumentException("Unknown magic byte " + magic + " — producer not using the registry?");
        int id = b.getInt();
        byte[] payload = new byte[b.remaining()];
        b.get(payload);
        return new Framed(id, payload);
    }

    /** A tiny local cache like the serde keeps: id -> schema text, filled on first miss. */
    static class SchemaCache {
        private final Map<Integer, String> byId = new HashMap<>();
        private final java.util.function.IntFunction<String> fetch;   // GET /schemas/ids/{id}
        SchemaCache(java.util.function.IntFunction<String> fetch) { this.fetch = fetch; }
        String schemaFor(int id) { return byId.computeIfAbsent(id, fetch::apply); }
    }
}
```

**Time** O(payload) · **Space** O(payload)

## Failure modes

> [!warning] Serialization pitfalls
> - **Mixed producers on one topic** (one with the registry serde, one with plain JSON) give consumers "Unknown magic byte" on half the records; the fix is at the producers, not the consumer.
> - **`auto.register.schemas=true` in production** lets any pod register any schema; a developer's local run against prod can register version 12 of a subject.
> - **Avro field without a default** is not backward compatible; the registry rejects it in `BACKWARD` mode — but only if the subject's mode is set. `NONE` on a subject silently disables the safety.
> - **Reusing Protobuf field numbers** decodes old data into the wrong field with no error. Always `reserved`.
> - **Spring `__TypeId__` headers across languages**: a Node producer does not send them, so the Java `JsonDeserializer` needs an explicit target type (`spring.json.value.default.type`) or a `TypeMapper`.
> - **Timestamps as `long` without a logical type** lose their unit; use Avro logical types (`timestamp-millis`) or ISO strings in JSON and never mix within a topic.
> - **Registry down** blocks *new* schema lookups only; cached ids keep working, which is why a restart during a registry outage fails while running pods look fine.

## How it shows up at work

Your topics are JSON across Java and Node services, which is the common and defensible choice in a polyglot shop — the interview point is to show you know what it costs and how you compensate: tolerant readers (`ignoreUnknown`), additive-only changes, a `ErrorHandlingDeserializer` so a bad payload goes to the DLT rather than spinning the consumer, and a documented event contract per topic. On MSK, AWS Glue Schema Registry is the native option (IAM auth, Avro/Protobuf/JSON Schema, a serde that works with Spring Kafka); say that it would be the natural next step for topics that cross team boundaries such as the ledger events, and that the migration path is topic by topic with dual-reading consumers. The ZSTD change is related: compression already removes JSON's size penalty on the wire and on disk, so the case for Avro at Niyo is evolution safety, not bytes.

## Interview questions

1. **What is the registry wire format?** Magic byte 0, 4-byte schema id, payload; Protobuf adds message indexes.
2. **BACKWARD vs FORWARD compatibility?** Backward: new schema reads old data (upgrade consumers first). Forward: old schema reads new data (upgrade producers first). FULL is both.
3. **Why is adding a required Avro field a breaking change?** Old data has no value for it and there is no default; backward compatibility fails.
4. **Avro vs Protobuf vs JSON Schema?** Avro: smallest with rich evolution, needs the writer schema; Protobuf: numbered fields, forward-compatible by design, great cross-language; JSON Schema: readable, validation only.
5. **What does `auto.register.schemas=false` buy you?** Schema changes go through CI and review; a producer with an unregistered schema cannot start sending.
6. **How do you handle a poison payload at the consumer?** `ErrorHandlingDeserializer` delegates and converts failures into a header; the error handler dead-letters the raw bytes.
7. **How do you run several event types on one topic?** `TopicRecordNameStrategy` subjects, or a Protobuf `oneof` envelope.
8. **How does Spring's `JsonSerializer` convey the type?** A `__TypeId__` header; cross-language consumers need an explicit default type instead.

## Related
### Prerequisites
- [[Kafka Producers]]
- [[Spring Kafka Essentials]]
### Builds on this
- [[Spring Kafka Error Handling, Retries & DLT]]
- [[Kafka Storage Internals]]
- [[Messaging Reliability Patterns]]
### Questions that use it
- [[Kafka Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the register → id → fetch-by-id sequence on a whiteboard
- [ ] I can name when NOT to introduce a registry (single team, single language, short-lived topics)
- [ ] I can list the Avro evolution rules for add / remove / rename / type change
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our topics cross a team boundary and would benefit from Glue Schema Registry first?
- [ ] Do all Java consumers run `ErrorHandlingDeserializer` today, or can one malformed JSON event still stall a partition?

Sources:
- https://docs.confluent.io/platform/current/schema-registry/fundamentals/serdes-develop/index.html
- https://docs.confluent.io/platform/current/schema-registry/fundamentals/schema-evolution.html
- https://docs.aws.amazon.com/glue/latest/dg/schema-registry.html
- https://docs.spring.io/spring-kafka/reference/kafka/serdes.html
