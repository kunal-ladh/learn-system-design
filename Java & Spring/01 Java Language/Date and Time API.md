---
title: "Date and Time API"
type: concept
category: Java Language
tags: [concept, java]
aliases: [java.time, JSR 310, Instant, ZonedDateTime, Duration, DateTimeFormatter]
priority: medium
status: not-started
confidence: 1
week: 1
last_reviewed:
next_review:
related: ["[[Java 8]]", "[[Immutability in Java]]", "[[Jackson 3 in Spring Boot 4]]", "[[Spring Data JPA Repositories]]", "[[Testing Spring Applications]]", "[[Records]]", "[[Serialization]]"]
summary: "java.time (JSR 310, Java 8) replaces the mutable, zone-confused java.util.Date and Calendar with immutable, thread-safe types that separate the concepts people conflate — an Instant on the timeline, a LocalDateTime on a wall clock with no zone, a ZonedDateTime that knows DST rules, an OffsetDateTime that knows only a fixed offset, Duration for machine time and Period for calendar time — with a Clock abstraction that makes time testable; getting the type right is what prevents the IST-vs-UTC bugs that appear in every ledger and every scheduled job."
created: 2026-11-04
updated: 2026-11-04
---

# Date and Time API

> [!abstract] In one sentence
> `java.time` gives you one immutable type per *meaning* of time — a point on the timeline, a wall-clock reading, a zoned moment, a fixed-offset moment, an elapsed machine duration, a calendar period — so that the compiler, not a 2 a.m. incident, catches the moment you compare a Kolkata wall-clock reading with a UTC database timestamp.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A service stores `LocalDateTime.now()` in a `timestamp` column, runs in a pod whose TZ is UTC, and the ledger team reads it from a laptop in IST. By how much is every settlement time wrong, and which single type change fixes it?

## Definition

`java.time` ([[Java 8]], JSR 310, designed by the author of Joda-Time) is a package of immutable value types:

| Type | Represents | Has zone? | Use for |
|---|---|---|---|
| `Instant` | a point on the UTC timeline, nanosecond precision | no (always UTC) | timestamps, event times, persistence |
| `LocalDate` / `LocalTime` / `LocalDateTime` | a calendar date / wall-clock time / both, with **no** zone | no | birthdays, business dates, "9:00 every day" |
| `ZonedDateTime` | a local date-time plus a `ZoneId` with DST rules | yes (region) | scheduling in a region, display |
| `OffsetDateTime` | a local date-time plus a fixed `ZoneOffset` | offset only | ISO-8601 wire formats, JDBC `timestamptz` |
| `Duration` | elapsed machine time in seconds and nanos | — | timeouts, latencies, TTLs |
| `Period` | calendar amount in years, months, days | — | "30 days from invoice", subscriptions |
| `ZoneId` / `ZoneOffset` | a tz-database region (`Asia/Kolkata`) / a fixed `+05:30` | — | conversions |
| `Clock` | the source of `now()` | — | injecting time into services and tests |

Formatting and parsing go through `DateTimeFormatter`, which is immutable and thread-safe, unlike `SimpleDateFormat`. All arithmetic returns new objects; `plusDays`, `withHour`, `truncatedTo`, `atZone`, `toInstant` are the common verbs. `ChronoUnit.DAYS.between(a, b)` and `Duration.between(a, b)` measure.

## Problem solved

`java.util.Date` is a mutable millisecond count that pretends to be a date (its `getYear()` is offset by 1900 and its `toString()` applies the JVM default zone), `Calendar` has zero-based months, and `SimpleDateFormat` is not thread-safe, which produced the classic "shared formatter in a `static` field returns garbage under load" bug. More fundamentally the old API had one type for several meanings, so nothing stopped you storing a wall-clock reading as if it were an instant. `java.time` separates the meanings, makes everything immutable ([[Immutability in Java]]), uses the IANA tz database with DST rules, and adds `Clock` so that `now()` is injectable.

## How it works

The spine of the model: `Instant` is a count of seconds and nanos since the epoch; a `ZoneId` plus the tz rules converts that count to a local date-time and back; `LocalDateTime` is only coordinates on a calendar with no idea which timeline it belongs to. Conversion goes *through* a zone: `instant.atZone(zone)` adds a zone, `zoned.toInstant()` drops it, `local.atZone(zone)` resolves a wall-clock reading to a moment — and that resolution is where DST gaps (the hour that does not exist) and overlaps (the hour that happens twice) live. India has no DST, so `Asia/Kolkata` is always `+05:30`, but Europe and the US are not, and `ZonedDateTime` is what knows the rules; `OffsetDateTime` does not.

```mermaid
flowchart LR
    inst["Instant<br/>UTC timeline"] -->|"atZone(ZoneId)"| zdt["ZonedDateTime<br/>local + region rules"]
    zdt -->|"toInstant()"| inst
    zdt -->|"toLocalDateTime()"| ldt["LocalDateTime<br/>no zone, no timeline"]
    ldt -->|"atZone(ZoneId)<br/>resolves DST gap/overlap"| zdt
    zdt -->|"toOffsetDateTime()"| odt["OffsetDateTime<br/>local + fixed offset"]
    odt -->|"toInstant()"| inst
    inst -->|"Duration.between"| dur["Duration<br/>machine time"]
    ldt -->|"Period.between"| per["Period<br/>calendar time"]
    clock["Clock<br/>injected now()"] --> inst
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Date and Time API — How it works.excalidraw]]
> [[Date and Time API — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

Two distinctions trip people. `Duration` versus `Period`: adding `Duration.ofHours(24)` to a `ZonedDateTime` across a DST change lands on a different wall-clock hour; adding `Period.ofDays(1)` keeps the hour. `Instant` versus `LocalDateTime` persistence: `Instant` has one meaning everywhere; `LocalDateTime` means "whatever the JVM default zone was when written", which is the predict question — the pod wrote UTC wall-clock readings, the reader assumed IST, every time is off by 5 h 30 min, and the fix is to store `Instant` (or `OffsetDateTime` into `timestamptz`) and convert at the edge. Precision: `Instant.now()` is microsecond-resolution on Linux since Java 9 but databases often store microseconds or milliseconds, so round-trip equality tests need `truncatedTo(ChronoUnit.MILLIS)`.

## Code

```java
import java.time.*;
import java.time.format.*;
import java.time.temporal.*;
import java.util.*;

class TimeFacts {
    static final ZoneId IST = ZoneId.of("Asia/Kolkata");
    static final DateTimeFormatter RBI = DateTimeFormatter.ofPattern("dd-MM-uuuu HH:mm:ss");   // uuuu, not yyyy

    record Settlement(String id, Instant settledAt) {}

    // inject the clock: tests pass Clock.fixed(...), production passes Clock.systemUTC()
    static Settlement settle(String id, Clock clock) {
        return new Settlement(id, Instant.now(clock));
    }

    // business day in IST, regardless of the pod's default zone
    static LocalDate businessDate(Instant at) { return at.atZone(IST).toLocalDate(); }

    // "T+1 at 09:00 IST": a Period for the calendar step, then resolve the wall clock in a zone
    static Instant nextSettlementRun(Instant from) {
        return from.atZone(IST).toLocalDate().plus(Period.ofDays(1)).atTime(9, 0).atZone(IST).toInstant();
    }

    static String display(Instant at) { return RBI.format(at.atZone(IST)); }
    static Instant parse(String text) { return LocalDateTime.parse(text, RBI).atZone(IST).toInstant(); }

    static boolean withinTtl(Instant createdAt, Duration ttl, Clock clock) {
        return Duration.between(createdAt, Instant.now(clock)).compareTo(ttl) < 0;
    }

    // DST overlap: 01:30 happens twice in Europe/London on the last Sunday of October
    static List<Instant> ambiguous() {
        LocalDateTime wall = LocalDateTime.of(2026, 10, 25, 1, 30);
        ZoneId london = ZoneId.of("Europe/London");
        return List.of(
            wall.atZone(london).withEarlierOffsetAtOverlap().toInstant(),
            wall.atZone(london).withLaterOffsetAtOverlap().toInstant());    // one hour apart
    }

    static long daysBetween(LocalDate a, LocalDate b) { return ChronoUnit.DAYS.between(a, b); }
}
```

**Spot the bug:** `DateTimeFormatter.ofPattern("YYYY-MM-dd")` — capital `YYYY` is the *week-based* year, so 29 December 2025 prints as `2026-12-29` (it belongs to ISO week 1 of 2026). Use `uuuu` (proleptic year) or `yyyy` (year of era); the difference between those two only matters before year 1.

## Pitfalls

> [!warning] Common mistakes
> - Storing `LocalDateTime` for an event time. It records a wall clock without saying whose. Store `Instant`; map to `TIMESTAMP WITH TIME ZONE` in Postgres (which stores UTC) and avoid plain `TIMESTAMP`.
> - `ZonedDateTime` in a DTO. JSON has no zone-rules type; serialise as ISO-8601 with offset (`OffsetDateTime` or `Instant`) and convert on display.
> - Relying on the JVM default zone (`ZoneId.systemDefault()`, `LocalDate.now()`): containers run in UTC, laptops in IST, CI wherever. Pass a `ZoneId` or a `Clock`.
> - `Duration.ofDays(1)` for "tomorrow same time" across DST; use `Period.ofDays(1)` on a zoned value.
> - `java.sql.Timestamp` / `java.util.Date` at the boundary. JDBC 4.2 and JPA 2.2 map `java.time` directly; Jackson needs the `JavaTimeModule` (Boot registers it, and `spring.jackson.serialization.write-dates-as-timestamps=false` gives ISO strings instead of epoch arrays).
> - `Instant.equals` after a database round trip: nanos versus micros versus millis. Truncate before comparing.
> - Month constants: `Month.JANUARY` is 1 in `java.time`, 0 in `Calendar`; `LocalDate.of(2026, 1, 31).plusMonths(1)` is 28 February (clamped), not an error.
> - `SimpleDateFormat` in a static field. If you still have one, it is a latent concurrency bug.

## Performance notes

All types are small immutable objects; `Instant.now()` is a `clock_gettime` call, `ZonedDateTime` conversions look up cached `ZoneRules`, and `DateTimeFormatter` instances should be created once (they are thread-safe) because `ofPattern` parses the pattern. Formatting is slower than concatenating numbers but irrelevant outside tight loops; `Instant.toEpochMilli()` is the cheap path for metrics. Java 21 ships tzdata that is updated with each JDK patch release, so a stale JDK means stale zone rules — relevant when a country changes DST policy.

## How it shows up at work

The ledger stores `Instant` as `timestamptz`; the settlement job computes "T+1 09:00 IST" with the pattern above; NSDL S2S callbacks carry `dd-MM-yyyy HH:mm:ss` strings in IST that must be parsed with an explicit zone; Kafka record timestamps are epoch millis (`record.timestamp()`), converted with `Instant.ofEpochMilli`; Redis TTLs are `Duration`s (`redisTemplate.expire(key, Duration.ofMinutes(15))`); JWT `exp`/`iat` are epoch seconds (`Instant.getEpochSecond()`). In tests, services that take a `Clock` bean ([[Testing Spring Applications]]) are deterministic; `@MockBean`-ing time is not. JPA attributes of type `Instant`/`LocalDate` map without converters ([[Spring Data JPA Repositories]]); Hibernate's `hibernate.jdbc.time_zone=UTC` pins the JDBC conversion zone so the pod's TZ cannot leak in. With Boot 4's Jackson 3 ([[Jackson 3 in Spring Boot 4]]) the defaults changed towards ISO strings; verify the exact defaults for your version before relying on them.

## Interview questions

1. **Difference between `Instant`, `LocalDateTime`, `ZonedDateTime` and `OffsetDateTime`?** Point on the UTC timeline; wall-clock with no zone; wall-clock plus region with DST rules; wall-clock plus fixed offset.
2. **Which type do you persist and why?** `Instant` (or `OffsetDateTime` to a `timestamptz` column): it has one meaning regardless of JVM or database zone.
3. **`Duration` versus `Period`?** Machine time (seconds/nanos) versus calendar time (years/months/days); they differ across DST and month lengths.
4. **Why was `java.util.Date` replaced?** Mutable, zone-ambiguous, 1900-based years, zero-based months, thread-unsafe formatting.
5. **How do you make time testable?** Inject a `Clock`; use `Clock.fixed` or a mutable test clock.
6. **What is a DST gap/overlap and how does `java.time` resolve it?** A missing or repeated local hour; `atZone` shifts forward through a gap and picks the earlier offset in an overlap unless you call `withLaterOffsetAtOverlap`.
7. **Is `DateTimeFormatter` thread-safe?** Yes, immutable; `SimpleDateFormat` is not.
8. **What is wrong with pattern `YYYY`?** Week-based year; use `uuuu`/`yyyy`.

## Related

### Prerequisites
- [[Immutability in Java]] — why every `java.time` type is a value object
- [[Java 8]] — the release that introduced JSR 310

### Builds on this
- [[Records]] — DTOs carrying `Instant` fields
- [[Serialization]] and [[Jackson 3 in Spring Boot 4]] — wire formats for dates
- [[Spring Data JPA Repositories]] — mapping to `timestamptz`
- [[Testing Spring Applications]] — `Clock` injection

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can draw the Instant / Zoned / Local / Offset conversion diagram from memory
- [ ] I can say which type to persist, which to put in JSON, and which to schedule with
- [ ] I can explain the `YYYY` and `LocalDateTime.now()` bugs
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our tables still use `timestamp` without time zone, and which services write `LocalDateTime` into them?
- [ ] Do all our services set `hibernate.jdbc.time_zone`, and is the pod TZ pinned to UTC in the base image?
