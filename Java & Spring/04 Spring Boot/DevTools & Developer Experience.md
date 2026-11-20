---
title: DevTools & Developer Experience
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [spring-boot-devtools, Restart classloader, Docker Compose support, Testcontainers at development time]
summary: "spring-boot-devtools speeds up the edit-run loop with a two-classloader restart (your classes reload, jars stay), development-friendly property defaults and LiveReload (deprecated in 4.1); alongside it Boot 3.1+ starts Docker Compose or Testcontainers services for you at development time and wires their connection details via @ServiceConnection — none of which should ever reach a production image."
related: ["[[Spring Boot Testing]]", "[[JVM Architecture & Class Loading]]", "[[Externalised Configuration Precedence]]", "[[Spring Boot 4.1 — What Changed]]", "[[Starters & Boot 4 Modularisation]]"]
priority: low
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# DevTools & Developer Experience

> [!abstract] In one sentence
> DevTools makes a restart cheap by splitting the classpath into a *base* loader for jars and a *restart* loader for your own classes, throws away only the second one when a class changes, and turns off production caches while it is there — and Boot's Docker Compose and Testcontainers support removes the "start Postgres and Kafka first" step entirely.

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> A DevTools restart takes 2 s where a cold start takes 12 s. Which part of startup is being skipped, and why does a class from a *jar* never get reloaded even if you rebuild the jar?

## Definition

`spring-boot-devtools` is an optional dependency (`optional=true` in Maven, `developmentOnly` in Gradle) that is active only when the application runs from an IDE or `mvn spring-boot:run`, and is automatically disabled when launched with `java -jar` or from a build-time packaged archive. It contributes: automatic restart on classpath change, LiveReload (a browser refresh server, deprecated in Boot 4.1), development property defaults, remote debugging support (`spring.devtools.remote.secret`), and global settings in `~/.config/spring-boot/spring-boot-devtools.yml`.

Around it, Boot has grown a set of "development-time" features that are not DevTools but solve the same problem: `spring-boot-docker-compose` (3.1) starts a `compose.yaml` on startup and injects the service connection details; `spring-boot-testcontainers` with `@ServiceConnection` (3.1) does the same with containers from a test class, and `SpringApplication.from(...).with(...)` lets you run the application against those containers from a `TestMain`.

## Problem solved

Startup cost is paid on every code change. A Boot service with Kafka, Mongo and Redis clients takes 8–15 s to boot, most of it in loading and linking ~10 000 classes from jars and refreshing the context. DevTools removes the first part: jars are loaded once and kept; only your classes (which are what changed) are reloaded. The dependency-services problem is the other half of the loop — a new teammate should be able to clone, run, and hit an endpoint without a README of `docker run` commands.

## How it works

1. `RestartApplicationListener` intercepts `ApplicationStartingEvent`, and on the first run re-launches `main` on a new thread with a `RestartClassLoader` whose parent is the normal application loader. Everything on the classpath that is a **directory** (your `target/classes`) goes to the restart loader; everything that is a **jar** goes to the base loader.
2. A file watcher polls the directories (`spring.devtools.restart.poll-interval`, quiet period `quiet-period`). On change, DevTools closes the `ApplicationContext`, discards the restart classloader, creates a fresh one and calls `main` again.
3. The base loader is untouched, so jar classes are already loaded, verified and JIT-warm; only your classes and the context refresh are redone — that is the 2 s.
4. A changed static resource (`/static`, `/templates`) triggers LiveReload instead of a restart (`spring.devtools.restart.exclude`).
5. `DevToolsPropertyDefaultsPostProcessor` registers a property source with caches off: `spring.thymeleaf.cache=false`, `spring.web.resources.cache.period=0`, `server.error.include-stacktrace=ALWAYS`, `spring.jpa.show-sql`-style conveniences, and `spring.h2.console.enabled=true`.

```mermaid
flowchart TD
    j1["jars on classpath<br/>Spring, Kafka, Mongo driver"] --> base["Base ClassLoader<br/>loaded once"]
    d1["target/classes<br/>your code"] --> rl["RestartClassLoader<br/>parent = base"]
    rl --> ctx["ApplicationContext"]
    w1["file watcher<br/>poll 1 s, quiet 400 ms"] -->|"class changed"| close["close context,<br/>drop RestartClassLoader"]
    close --> rl2["new RestartClassLoader"]
    rl2 --> ctx2["context refreshed again"]
    w1 -->|"static resource changed"| lr["LiveReload (deprecated 4.1)"]
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[DevTools & Developer Experience — How it works.excalidraw]]
> [[DevTools & Developer Experience — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Why jar changes are invisible.** A rebuilt jar lands in the base loader's domain, and that loader is never recreated. Tell DevTools to treat a jar as reloadable with `META-INF/spring-devtools.properties` (`restart.include.mylib=/mylib-[\\w\\d-.]+\\.jar`) — the fix when a multi-module build puts your own module in a jar.

**Trigger file.** With `spring.devtools.restart.trigger-file=.reloadtrigger`, restarts happen only when that file is touched, which stops IDE auto-compile from restarting the app mid-edit.

## Code

```java
// snippet — run the real application against Testcontainers from src/test, no Docker Compose file needed
@TestConfiguration(proxyBeanMethods = false)
class LocalInfrastructure {
    @Bean @ServiceConnection
    PostgreSQLContainer<?> postgres() { return new PostgreSQLContainer<>("postgres:16"); }

    @Bean @ServiceConnection
    KafkaContainer kafka() { return new KafkaContainer("apache/kafka-native:3.9.0"); }
}

class TestLedgerApplication {
    public static void main(String[] args) {
        SpringApplication.from(LedgerApplication::main).with(LocalInfrastructure.class).run(args);
    }
}
```

The pure-Java block is the classloader idea DevTools depends on: two loaders, parent-first delegation, and the fact that a class's identity is `(loader, name)` — the reason a reloaded `Posting` class is not the same type as the one the old context held.

```java
import java.nio.file.*;
import java.util.*;

class RestartDemo {
    // minimal loader that defines one class from bytes, delegating everything else to its parent
    static final class RestartLoader extends ClassLoader {
        private final Map<String, byte[]> classes;
        RestartLoader(ClassLoader parent, Map<String, byte[]> classes) { super(parent); this.classes = classes; }
        @Override protected Class<?> findClass(String name) throws ClassNotFoundException {
            byte[] b = classes.get(name);
            if (b == null) throw new ClassNotFoundException(name);
            return defineClass(name, b, 0, b.length);
        }
    }

    public static void main(String[] args) throws Exception {
        // reuse this very class's bytecode as "your code" (any class file works)
        String name = RestartDemo.class.getName();
        byte[] bytes;
        try (var in = RestartDemo.class.getResourceAsStream("RestartDemo.class")) { bytes = in.readAllBytes(); }
        ClassLoader base = RestartDemo.class.getClassLoader().getParent();   // jars live above us
        Class<?> v1 = new RestartLoader(base, Map.of(name, bytes)).loadClass(name);
        Class<?> v2 = new RestartLoader(base, Map.of(name, bytes)).loadClass(name);   // "restart"
        System.out.println(v1 == v2);                               // false: new loader, new class identity
        System.out.println(v1.getClassLoader() != v2.getClassLoader());  // true
        System.out.println(Files.exists(Path.of(".reloadtrigger"))); // the trigger-file idea
    }
}
```

**Time** O(classes reloaded) per restart · **Space** one extra loader generation until GC

## Configuration

```yaml
# application-local.yml
spring:
  devtools:
    restart:
      enabled: true
      trigger-file: .reloadtrigger
      exclude: static/**,public/**
      additional-paths: ../shared-lib/build/classes
    livereload:
      enabled: false          # deprecated in 4.1 anyway
  docker:
    compose:
      file: ./compose.yaml
      lifecycle-management: start-only   # keep containers between restarts
      skip:
        in-tests: true
```

```yaml
# compose.yaml — Boot reads the image names to pick the right ConnectionDetails
services:
  postgres:
    image: postgres:16
    ports: ["5432"]
    environment: { POSTGRES_PASSWORD: secret }
  redis:
    image: redis:7
    ports: ["6379"]
```

Global developer settings (`~/.config/spring-boot/spring-boot-devtools.yml`) apply to every project on your machine: a good place for `spring.devtools.restart.trigger-file`.

## Pitfalls

> [!warning] Common mistakes
> - **DevTools in the production image.** With `optional`/`developmentOnly` the plugin excludes it from the fat jar; a plain `implementation` dependency ships the restart loader, the H2 console default and `include-stacktrace=ALWAYS` to production. Check the jar's `BOOT-INF/lib`.
> - **Two classloaders, one class name.** Objects cached in a jar-level static (a `ThreadLocal`, a Caffeine cache in a library) survive restart and hold instances of the *old* `Posting` class; you get `ClassCastException: Posting cannot be cast to Posting`. Restart the JVM when that appears.
> - **`@Entity` scanning across modules.** A sibling module packaged as a jar is in the base loader; its entities do not reload. Use `restart.include` in `spring-devtools.properties`.
> - **Compose in CI.** `spring.docker.compose.skip.in-tests` is true by default; leave it, and use Testcontainers in tests, Compose for the running app.
> - **DevTools and Kubernetes dev loops.** Skaffold/Tilt rebuild the image; DevTools only helps when the JVM runs on your machine. For in-cluster loops rely on a trigger file plus remote devtools, or skip DevTools and use a fast JVM start (CDS).

## How it shows up at work

Facets gives every service a dev environment in the cluster, which is why nobody at Niyo runs the customer service locally with DevTools — the loop is commit, image build, deploy, 6–8 minutes. The faster local loop is Docker Compose support with a `compose.yaml` holding Mongo, Redis and a single-broker Kafka, plus a `local` profile that points IAM and PII vault URLs at UAT; DevTools then makes a code change a 2 s restart. Where a shared `platform-*` library is on the classpath as a jar, add it to `restart.include` or you will edit it and wonder why nothing changes.

## What changed in Boot 4

- Boot 4.0: `spring-boot-devtools` and `spring-boot-docker-compose` are unchanged in behaviour; auto-configuration packages moved with the modularisation ([[Starters & Boot 4 Modularisation]]).
- Boot 4.1: **LiveReload deprecated** — the embedded LiveReload server and `spring.devtools.livereload.*` are scheduled for removal; browser-side tooling (Vite, IDE plugins) has replaced it.
- Testcontainers and Docker Compose service connections continue to gain `ConnectionDetails` types with each release (gRPC in 4.1).

## Interview questions

1. **How does DevTools restart faster than a JVM restart?** Two classloaders: jars in a base loader that is kept, your classes in a restart loader that is thrown away and recreated; only your classes and the context refresh are redone.
2. **Why does DevTools switch itself off with `java -jar`?** It detects a packaged launch; restart only makes sense with directories on the classpath, and dev defaults must not reach production.
3. **What dev-time defaults does it set?** Template/resource caching off, `server.error.include-stacktrace=ALWAYS`, H2 console on, among others — reasons never to ship it.
4. **What is `@ServiceConnection`?** A Boot 3.1 annotation on a Testcontainers bean (or Compose service) that publishes `ConnectionDetails` so auto-configuration points at the container, replacing `@DynamicPropertySource` boilerplate.
5. **How do you run the app locally against Testcontainers without tests?** `SpringApplication.from(App::main).with(TestConfig.class).run(args)` in a `TestMain` under `src/test`.
6. **Why would you see `ClassCastException` between two classes of the same name after a restart?** Class identity is `(loader, name)`; an object cached by jar code holds the pre-restart class.

## Related
### Prerequisites
- [[JVM Architecture & Class Loading]]
- [[Externalised Configuration Precedence]]
### Builds on this
- [[Spring Boot Testing]]
- [[Spring Boot 4.1 — What Changed]]
### Questions this answers
- [[Spring Boot Internals Interview Questions]]

## Personal understanding

> [!question] Explain it without the note
> Write your own explanation here, from memory, then compare with the sections above and note what you missed.

### Mastery checklist
- [ ] I can state the idea in one sentence
- [ ] I can re-derive the mechanism on a whiteboard
- [ ] I can name when NOT to use it
- [ ] I have debugged or configured this in a real service
- [ ] I can explain it to a colleague in two minutes

## Open questions
- [ ] Which of our services can run fully locally with a `compose.yaml` today, and which still need UAT URLs for IAM/PII vault?
- [ ] Is `spring-boot-devtools` declared `optional` in every service's `pom.xml`? Check one fat jar's `BOOT-INF/lib`.
