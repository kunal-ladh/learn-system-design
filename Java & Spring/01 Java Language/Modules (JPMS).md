---
title: "Modules (JPMS)"
type: concept
category: Java Language
tags: [concept, java]
aliases: [JPMS, Java Platform Module System, Project Jigsaw, module-info, JEP 261]
priority: medium
status: not-started
confidence: 1
week: 2
last_reviewed:
next_review:
related: ["[[Java 9]]", "[[Java 16]]", "[[Java 17]]", "[[Java 25]]", "[[Reflection & Annotations]]", "[[JVM Architecture & Class Loading]]", "[[Starters & Boot 4 Modularisation]]", "[[Serialization]]"]
summary: "The Java Platform Module System (JEP 261, Java 9) adds a module-info.java that declares what a jar requires, exports and opens, enforced at compile time and by the JVM; the JDK itself is modular and strongly encapsulated since Java 16/17, which is why --add-opens flags appear in Spring Boot and Kafka start scripts — while most applications still run on the classpath as the unnamed module and get the benefits (jlink, reliable configuration) only if they opt in."
created: 2026-11-04
updated: 2026-11-04
---

# Modules (JPMS)

> [!abstract] In one sentence
> A module is a jar with a `module-info.class` that names its dependencies (`requires`), its public API (`exports`) and what reflection may touch (`opens`); the JVM checks those declarations at startup and at every access, so missing dependencies fail early and library internals stop being reachable by accident — the mechanism behind the `--add-opens` lines in your Kafka and Boot start scripts.

**Map:** [[Java Language MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your Boot 3 service on Java 21 has no `module-info.java` anywhere. Why does a library that calls `setAccessible(true)` on `java.lang.ClassLoader` fields still throw `InaccessibleObjectException`, and what does the fix tell you about who the module system protects?

## Definition

JPMS (Project Jigsaw, JEP 261, [[Java 9]]) introduces the **module** as a unit above the package. A module is declared in `module-info.java` at the root of a source tree:

```java
// snippet — module-info.java (its own compilation unit, no class inside)
module com.niyo.ledger {
    requires java.sql;                     // compile + run dependency
    requires transitive com.niyo.common;   // re-exported to whoever requires us
    requires static lombok;                // compile-time only
    exports com.niyo.ledger.api;           // public types visible to other modules
    exports com.niyo.ledger.spi to com.niyo.plugins;
    opens com.niyo.ledger.model;           // deep reflection allowed (Jackson, JPA)
    opens com.niyo.ledger.config to spring.core;
    uses com.niyo.ledger.spi.RateProvider;            // ServiceLoader consumer
    provides com.niyo.ledger.spi.RateProvider with com.niyo.ledger.rates.RbiRateProvider;
}
```

Three kinds of module exist at runtime. **Named** (explicit) modules have a descriptor. **Automatic** modules are plain jars placed on the module path; their name comes from the `Automatic-Module-Name` manifest entry or the file name, they export everything and read every other module. The **unnamed** module is the classpath: every class on `-cp` belongs to it, it reads all modules and exports and opens all its packages, which is why a classpath application behaves as before Java 9. The JDK itself is ~70 modules (`java.base`, `java.sql`, `java.net.http`, `jdk.jfr` …) and `java --list-modules` prints them.

## Problem solved

Before 9 the JDK was one 60 MB `rt.jar`, every public class was reachable by every other, and `sun.misc.Unsafe`-style internals became de-facto APIs that blocked JDK evolution. On the application side, the classpath was a flat list with no notion of "missing" — a `NoClassDefFoundError` surfaced at the first call, in production, and two jars could silently contribute the same package. Modules fix both: **reliable configuration** (the module graph is resolved at startup; a missing `requires` fails before `main`) and **strong encapsulation** (non-exported packages are invisible, non-opened packages reject deep reflection). The payoff for the platform is `jlink` (custom runtime images with only the modules you need) and the ability to change JDK internals; the payoff for applications is mostly a smaller, verifiable dependency surface, which few Spring services have cashed in.

## How it works

At startup the launcher builds the **module graph**: starting from the root module (`--module`/`-m`, or the unnamed module for a classpath launch) it resolves `requires` edges transitively against the module path and the system modules, checks that no two modules export the same package (split packages are an error), and records a **readability** relation (M reads N). Access to a type `N.p.T` from M requires three things: M reads N, N exports `p` (to M or to everyone), and `T` is public. Reflection adds a fourth: `setAccessible` on a non-public member requires N to *open* `p` to M.

```mermaid
flowchart TD
    launch["java -p mods -m app<br/>or -cp (unnamed)"] --> resolve["resolve requires<br/>transitively"]
    resolve --> split{"split package or<br/>missing module?"}
    split -->|"yes"| fail["fail before main"]
    split -->|"no"| mg["module graph:<br/>readability edges"]
    mg --> access{"M calls N.p.T"}
    access -->|"M reads N and<br/>N exports p"| ok["allowed"]
    access -->|"not exported"| iae["IllegalAccessError"]
    mg --> refl{"setAccessible on N.p.T"}
    refl -->|"N opens p to M"| ok2["allowed"]
    refl -->|"not opened"| ioe["InaccessibleObjectException"]
    flags["--add-exports / --add-opens<br/>--add-modules / --add-reads"] -.-> mg
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Modules (JPMS) — How it works.excalidraw]]
> [[Modules (JPMS) — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Strong encapsulation of the JDK** arrived in steps. In 9–15 the `--illegal-access=permit` default let classpath code reflect into JDK internals with a warning. [[Java 16]] (JEP 396) switched the default to `deny`; [[Java 17]] (JEP 403) removed the switch, so only explicit `--add-opens java.base/java.lang=ALL-UNNAMED` lets your classpath code (the unnamed module) call `setAccessible` on `java.lang` internals. That is the answer to the predict question: the module system protects the *JDK's* modules from *your* code even when your code is not modular, and the fix names the target module, package and the unnamed module as the grantee.

**Services** replace classpath scanning for plug-ins: a module `uses` an interface, providers `provides … with`, and `ServiceLoader.load(Iface.class)` resolves them from the module graph — the same `ServiceLoader` mechanism that JDBC drivers and Boot's `META-INF/spring/*.imports` files predate.

[[Java 25]] added **module import declarations** (JEP 511): `import module java.base;` imports every package the module exports, which is what compact source files (JEP 512) use to avoid import lists.

## Code

The runtime API lets you inspect the graph; this compiles on Java 21 and runs on the classpath, where every class reports the unnamed module.

```java
import java.lang.module.ModuleDescriptor;
import java.util.*;

class ModuleFacts {
    static String describe(Class<?> c) {
        Module m = c.getModule();
        if (!m.isNamed()) return c.getName() + " is in the unnamed module (classpath)";
        ModuleDescriptor d = m.getDescriptor();
        var exports = new TreeSet<String>();
        d.exports().forEach(e -> exports.add(e.source()));
        return c.getName() + " is in " + d.name() + ", exports " + exports;
    }

    static boolean canDeepReflect(Class<?> target, Class<?> caller) {
        // the same question the JVM asks before setAccessible(true)
        return target.getModule().isOpen(target.getPackageName(), caller.getModule());
    }

    static List<String> jdkModules() {
        return ModuleLayer.boot().modules().stream()
                .map(Module::getName).filter(n -> n.startsWith("java.")).sorted().toList();
    }
}
```

```java
// snippet — the flags you see in start scripts and surefire/argLine
// --add-opens   java.base/java.lang=ALL-UNNAMED      (CGLIB/ByteBuddy proxies, Mockito inline)
// --add-opens   java.base/java.nio=ALL-UNNAMED       (Netty direct buffers)
// --add-exports java.base/sun.nio.ch=ALL-UNNAMED     (Kafka, Hadoop, some JNI libs)
// --add-modules jdk.incubator.vector                 (incubator modules are not resolved by default)
// -Dio.netty.tryReflectionSetAccessible=true
```

**Spot the bug:** a team adds `module-info.java` to a Boot service, declares `requires spring.boot;` and `exports com.niyo.ledger;` and the app fails at startup with "Unable to make field private … accessible". They exported the package; Jackson and Hibernate need it *opened*. `exports` is for compile-time access to public members, `opens` is for runtime deep reflection, and framework-heavy code needs the latter (or `open module`).

## Pitfalls

> [!warning] Common mistakes
> - Confusing `exports` with `opens`. Exported-but-not-opened packages break every reflection-based framework (Jackson, JPA, Spring's field injection).
> - Automatic module names derived from jar file names are unstable (`commons-lang3-3.12.0.jar` becomes `commons.lang3`); only rely on jars that declare `Automatic-Module-Name` in their manifest.
> - Split packages: two jars containing classes in the same package cannot both be named/automatic modules. Old `javax.annotation` and `jakarta` jars are the usual offenders.
> - Assuming a classpath app is "not using modules". It is: it is the unnamed module, and the JDK's encapsulation applies to it since 16.
> - `--add-opens` copied forever. Each one is a library reaching into JDK internals; check whether the current library version still needs it (ByteBuddy and Netty dropped most).
> - `requires transitive` everywhere "to be safe" leaks your dependencies into your consumers' API.
> - Reflection on JDK internals in tests only: put the flags in `argLine`, not in the production launcher.

## Performance notes

Module resolution adds a few milliseconds to startup and is cached in the CDS archive (`-XX:SharedArchiveFile`); the access checks are performed once per call site at link time, not on every call, so there is no steady-state cost. `jlink` images are smaller (a `java.base`-only image is ~30 MB versus a ~300 MB JDK) which matters for container image size and cold start on Lambda; Boot's layered jars and `jlink` are complementary. Class loading itself is unchanged — see [[JVM Architecture & Class Loading]].

## How it shows up at work

Your services are classpath applications: the Boot fat jar is launched with `-cp`/`-jar`, so everything is in the unnamed module and JPMS shows up only as the `--add-opens` lines in the container `ENTRYPOINT`, in the surefire `argLine`, and in the Kafka broker's `kafka-run-class.sh`. Spring Framework jars ship `Automatic-Module-Name` (`spring.core`, `spring.context` …) rather than full descriptors, so a modular Boot app is possible but needs `open module` or many `opens … to` lines; Boot 4's modularised starters ([[Starters & Boot 4 Modularisation]]) are about splitting *jars*, not about `module-info`. Where JPMS bites in practice: upgrading from Java 11 to 17 exposed Mockito inline, Netty, and an old XStream dependency that reflected into `java.util`; the fix was upgrading the libraries, with `--add-opens` as a temporary bridge. The `jdk.incubator.vector` and `jdk.jfr` style of module name is also what you pass to `--add-modules` when a tool complains that a module is not resolved.

## Interview questions

1. **What does `module-info.java` declare?** `requires` (dependencies, with `transitive`/`static`), `exports` (public API), `opens` (reflection), `uses`/`provides` (services).
2. **What is the difference between `exports` and `opens`?** `exports` grants compile- and run-time access to public members; `opens` additionally allows deep reflection (`setAccessible`) on all members — frameworks need `opens`.
3. **What are the three kinds of module?** Named (has a descriptor), automatic (plain jar on the module path, exports everything), unnamed (the classpath, reads everything).
4. **Why do Boot apps need `--add-opens` even without modules?** Since Java 16/17 the JDK's own modules are strongly encapsulated against everyone, including the unnamed module; libraries reflecting into `java.base` need an explicit grant.
5. **What did JEP 396 and JEP 403 change?** 396 (16): `--illegal-access` defaults to `deny`. 403 (17): the switch is removed; only `--add-opens`/`--add-exports` remain.
6. **What is a split package and why is it an error?** The same package in two modules; the module graph must map each package to exactly one module, so it is rejected at startup.
7. **What is `jlink` for?** Building a minimal runtime image containing only the modules you need — smaller images and faster startup.
8. **What is a module import declaration?** `import module java.base;` (JEP 511, Java 25) imports every package the module exports.

## Related

### Prerequisites
- [[JVM Architecture & Class Loading]] — class loaders, the layer the module graph sits on
- [[Java 9]] — the release that introduced JPMS

### Builds on this
- [[Java 16]] and [[Java 17]] — strong encapsulation by default, `--illegal-access` removed
- [[Java 25]] — module import declarations
- [[Reflection & Annotations]] — why `opens` exists
- [[Serialization]] — deserialisation filters and reflection into JDK types
- [[Starters & Boot 4 Modularisation]] — jar modularisation versus JPMS

Sources: https://openjdk.org/jeps/261 · https://openjdk.org/jeps/396 · https://openjdk.org/jeps/403 · https://openjdk.org/jeps/511

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can write a `module-info.java` with requires, exports, opens, uses and provides
- [ ] I can explain the difference between exports and opens and why frameworks need opens
- [ ] I can explain every `--add-opens` line in our start scripts
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which `--add-opens` flags in our container entrypoints are still required after the last dependency upgrade?
- [ ] Would a `jlink` runtime image shrink our base image enough to matter for pod start-up time?
