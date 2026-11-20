---
title: SpringApplication Startup Sequence
type: concept
category: Spring Boot
tags: [concept, spring-boot]
aliases: [SpringApplication.run, Boot startup, ApplicationRunner, CommandLineRunner, SpringApplicationRunListener]
summary: "SpringApplication.run walks a fixed sequence — listeners and bootstrap context, Environment preparation (where config files are loaded), banner, context creation, context preparation (initializers, main class registration), refresh (bean creation, embedded server start), ready events and then ApplicationRunner/CommandLineRunner — and knowing which phase fires which event tells you where to hook startup work and why a bean cannot read a property that is loaded later."
related: ["[[How Auto-Configuration Works]]", "[[Externalised Configuration Precedence]]", "[[Bean Lifecycle]]", "[[Graceful Shutdown & Kubernetes Probes]]", "[[Spring Events]]"]
priority: high
status: not-started
confidence: 1
week: 4
last_reviewed:
next_review:
created: 2026-11-04
updated: 2026-11-04
---

# SpringApplication Startup Sequence

> [!abstract] In one sentence
> `SpringApplication.run` is a scripted sequence of phases, each announced by an event — environment prepared, context prepared, context loaded, started, ready — and the two things you must place correctly are configuration (it exists only after *environment prepared*) and "run this after the app is up" work (it belongs in an `ApplicationRunner`, after the readiness state flips).

**Map:** [[Spring Boot MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> Your Kubernetes readiness probe goes green and then, 3 seconds later, a `CommandLineRunner` that warms a cache throws and the pod exits. Which came first — the `ApplicationReadyEvent` or the runner — and what does that tell you about where warm-up code belongs?

## Definition

`SpringApplication` is the bootstrap class that turns a `main` method into a running `ApplicationContext`. `run(Class, String...)` constructs an instance (which already loads `BootstrapRegistryInitializer`s, `ApplicationContextInitializer`s and `ApplicationListener`s from `spring.factories`, and deduces the web application type from the classpath), then executes the phases below. A `SpringApplicationRunListener` — Boot ships `EventPublishingRunListener` — publishes one `SpringApplicationEvent` per phase to listeners registered on the `SpringApplication`, *before* the context exists; once the context is refreshed, later events go through the normal `ApplicationEventMulticaster` ([[Spring Events]]).

## Problem solved

Plain Spring gives you `new AnnotationConfigApplicationContext(Config.class)`: one step, no environment preparation, no embedded server, no hooks before beans exist. Boot needs to load `application.yml` and profiles *before* bean definitions are read (conditions depend on properties), start a server *after* beans exist, and report readiness only when the application can serve. The sequence separates those concerns and gives each a documented extension point so that libraries (Spring Cloud config import, Datadog agents, your platform library) can plug in without patching `main`.

## How it works

```mermaid
sequenceDiagram
    participant M as main()
    participant SA as SpringApplication
    participant L as RunListeners
    participant E as Environment
    participant C as ApplicationContext
    M->>SA: run(App.class, args)
    SA->>L: starting (bootstrap context)
    SA->>E: prepareEnvironment
    Note over E: ConfigDataEnvironmentPostProcessor loads<br/>application.yml, profiles, spring.config.import
    SA->>L: environmentPrepared
    SA->>C: create context, applyInitializers
    SA->>L: contextPrepared, then contextLoaded
    Note over C: main class registered as bean definition
    SA->>C: refresh()
    Note over C: BeanFactoryPostProcessors, auto-config,<br/>singletons, embedded server start
    SA->>L: started (ApplicationStartedEvent, liveness CORRECT)
    SA->>SA: callRunners (ApplicationRunner, CommandLineRunner)
    SA->>L: ready (ApplicationReadyEvent, readiness ACCEPTING_TRAFFIC)
```

Phase by phase:

1. **starting** — `ApplicationStartingEvent`. Nothing exists yet except the `BootstrapContext`; used by logging system initialisation.
2. **prepareEnvironment** — the `Environment` is created, command-line args become a property source, then `EnvironmentPostProcessor`s run. `ConfigDataEnvironmentPostProcessor` is the one that loads `application.yml`, profile files and `spring.config.import` ([[Externalised Configuration Precedence]]). `ApplicationEnvironmentPreparedEvent` fires after. This is the last point at which active profiles can be changed.
3. **print banner**, **create context** — the context type follows `WebApplicationType` (`SERVLET` → `AnnotationConfigServletWebServerApplicationContext`, `NONE` → `AnnotationConfigApplicationContext`).
4. **prepareContext** — `ApplicationContextInitializer`s run; `ApplicationContextInitializedEvent`; the main class is registered as a bean definition; `ApplicationPreparedEvent` (`contextLoaded`) fires. Listeners that were constructor-registered are now attached to the context.
5. **refresh** — the standard Spring `AbstractApplicationContext.refresh()`: `BeanFactoryPostProcessor`s (including `ConfigurationClassPostProcessor`, where component scanning and auto-configuration happen — [[How Auto-Configuration Works]]), `BeanPostProcessor` registration, singleton instantiation ([[Bean Lifecycle]]), then `onRefresh` creates and starts the embedded web server, and `finishRefresh` publishes `ContextRefreshedEvent` and starts `SmartLifecycle` beans (Kafka listener containers start here, phase `Integer.MAX_VALUE` by default).
6. **started** — `ApplicationStartedEvent`; Boot sets `LivenessState.CORRECT`.
7. **callRunners** — all `ApplicationRunner` and `CommandLineRunner` beans, in `@Order`. An exception here aborts startup with `exitCode`.
8. **ready** — `ApplicationReadyEvent`; Boot sets `ReadinessState.ACCEPTING_TRAFFIC`. Only now does `/actuator/health/readiness` return `UP` ([[Graceful Shutdown & Kubernetes Probes]]).

On any exception: `handleRunFailure` publishes `ApplicationFailedEvent`, runs `FailureAnalyzer`s (that is where the readable "APPLICATION FAILED TO START — Description / Action" box comes from), and closes the context.

## Code

```java
// snippet — the hooks, in the order they fire
public class App {
    public static void main(String[] args) {
        SpringApplication app = new SpringApplication(App.class);
        app.setDefaultProperties(Map.of("spring.profiles.default", "dev"));     // lowest precedence
        app.addListeners((ApplicationListener<ApplicationEnvironmentPreparedEvent>) e ->
            System.out.println("env ready, profiles=" + Arrays.toString(e.getEnvironment().getActiveProfiles())));
        app.run(args);
    }
}

@Component
class CacheWarmer implements ApplicationRunner {          // runs after started, before ready
    @Override public void run(ApplicationArguments args) { /* warm Redis keys; keep it bounded */ }
}

@Component
class OnReady {
    @EventListener(ApplicationReadyEvent.class)            // after readiness flips to ACCEPTING_TRAFFIC
    void ready() { /* announce, start a non-critical poller */ }
}
```

The ordering contract reduces to a sorted list of phases with listeners attached to phase names. The pure-Java model below is enough to reason about "what fires before what".

```java
import java.util.*;
import java.util.function.Consumer;

class StartupModel {
    enum Phase { STARTING, ENVIRONMENT_PREPARED, CONTEXT_PREPARED, CONTEXT_LOADED, REFRESHED, STARTED, RUNNERS, READY }

    private final Map<Phase, List<Consumer<Phase>>> hooks = new EnumMap<>(Phase.class);

    void on(Phase p, Consumer<Phase> hook) { hooks.computeIfAbsent(p, k -> new ArrayList<>()).add(hook); }

    List<Phase> run() {
        List<Phase> trace = new ArrayList<>();
        for (Phase p : Phase.values()) {                       // EnumMap/values(): declaration order
            trace.add(p);
            hooks.getOrDefault(p, List.of()).forEach(h -> h.accept(p));
        }
        return trace;
    }

    public static void main(String[] args) {
        StartupModel m = new StartupModel();
        m.on(Phase.ENVIRONMENT_PREPARED, p -> System.out.println("config loaded at " + p));
        m.on(Phase.RUNNERS, p -> System.out.println("warm-up at " + p));
        m.on(Phase.READY, p -> System.out.println("probe UP at " + p));
        System.out.println(m.run());
    }
}
```

**Time** O(phases + hooks) · **Space** O(hooks)

## Configuration

```yaml
spring:
  main:
    web-application-type: servlet     # servlet | reactive | none
    banner-mode: off
    lazy-initialization: false        # true defers singleton creation to first use; hides startup failures
    register-shutdown-hook: true
  application:
    name: ledger-service
```

Startup time is measurable: `management.endpoints.web.exposure.include=startup` plus `new SpringApplication(App.class).setApplicationStartup(new BufferingApplicationStartup(2048))` records every `StartupStep` (context refresh, each bean instantiation) and exposes it at `/actuator/startup`.

## Pitfalls

> [!warning] Common mistakes
> - **Doing blocking I/O in a `@PostConstruct`** (fetching a secret, warming a cache from a slow dependency) delays *refresh*, so the liveness state stays unset and Kubernetes may kill a slow-starting pod. Keep constructors and `@PostConstruct` cheap; move work to an `ApplicationRunner` or a `SmartLifecycle` with its own phase.
> - **Expecting `ApplicationRunner` to run before the server accepts connections.** The embedded server starts in `refresh()`, before runners. Readiness is `false` until `ready`, but the port is already open; a probe that hits the main port rather than `/actuator/health/readiness` sees a half-ready pod.
> - **Changing active profiles after `environmentPrepared`** has no effect on config files already loaded.
> - **A listener registered as a `@Bean` cannot receive `ApplicationStartingEvent` or `ApplicationEnvironmentPreparedEvent`** — the context does not exist yet. Register it through `SpringApplication.addListeners`, `spring.factories` (`org.springframework.context.ApplicationListener`), or `context.listener.classes`.
> - **`spring.main.lazy-initialization=true` to "speed up" startup** turns a boot-time failure into a first-request failure; acceptable in dev, not in prod.

## How it shows up at work

The customer service fetches the Kafka SASL secret from AWS Secrets Manager. Doing it in `KafkaConfig`'s `@PostConstruct` means the fetch runs during refresh; a Secrets Manager timeout (15 s on a bad day) stalls the whole context, and with a 10-second liveness `initialDelaySeconds` the pod gets restarted mid-startup — the loop you saw during the MSK migration. The cleaner shape is `spring.config.import: aws-secretsmanager:...` (Spring Cloud AWS), which loads the secret during *environment preparation* with its own timeout, before any bean exists, and fails fast with a readable `FailureAnalyzer` message instead of a stuck pod.

## What changed in Boot 4

- `EnvironmentPostProcessor` moved to `org.springframework.boot` (old interface deprecated).
- `BootstrapRegistryInitializer` and the bootstrap context are unchanged; Spring Cloud's config import still hooks `environmentPrepared`.
- Startup timing is unchanged; the `startup` actuator endpoint and `BufferingApplicationStartup` remain the tool.

## Interview questions

1. **What does `SpringApplication.run` do, in order?** Starting event → prepare environment (config loaded) → create context → prepare context (initializers, main class registered) → refresh (beans, auto-config, embedded server) → started → runners → ready.
2. **When are `application.yml` and profiles loaded?** During environment preparation by `ConfigDataEnvironmentPostProcessor`, before the context exists.
3. **`ApplicationRunner` vs `CommandLineRunner`?** Same timing; the first receives parsed `ApplicationArguments` (option names, non-option args), the second raw `String[]`.
4. **When does the embedded Tomcat start?** Inside `refresh()` (`onRefresh` creates it, `finishRefresh` starts it), before runners and before `ApplicationReadyEvent`.
5. **How do you run code only after the app is fully ready?** `@EventListener(ApplicationReadyEvent.class)`; readiness has already flipped to `ACCEPTING_TRAFFIC`.
6. **Why cannot a `@Bean` listener see `ApplicationEnvironmentPreparedEvent`?** No context yet; use `SpringApplication.addListeners` or `spring.factories`.
7. **Where does the "APPLICATION FAILED TO START" box come from?** `FailureAnalyzer`s invoked by `handleRunFailure`, e.g. for a port in use or a missing required property.
8. **How do you measure what is slow at startup?** `BufferingApplicationStartup` + `/actuator/startup`, or `debug` logging of `ConditionEvaluationReport` for configuration surprises.

## Related
### Prerequisites
- [[Bean Lifecycle]]
- [[ApplicationContext vs BeanFactory]]
- [[Spring Events]]
### Builds on this
- [[How Auto-Configuration Works]]
- [[Externalised Configuration Precedence]]
- [[Graceful Shutdown & Kubernetes Probes]]
- [[Embedded Servers & Thread Pools]]
### Questions this answers
- [[Spring Boot Internals Interview Questions]]
- [[Spring Interview Questions]]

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
- [ ] What is the customer service's refresh time in production (`/actuator/startup`), and which bean dominates?
- [ ] Does our Kubernetes readiness probe path point at `/actuator/health/readiness` or at the main port root?
