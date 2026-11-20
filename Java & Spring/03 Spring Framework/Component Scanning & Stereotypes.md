---
title: Component Scanning & Stereotypes
type: concept
category: Spring Core
tags: [concept, spring-core]
aliases: ["@Component", "@Service", "@Repository", "@ComponentScan", Stereotype annotations]
priority: medium
status: not-started
confidence: 1
week: 3
last_reviewed:
next_review:
related: ["[[IoC Container & Dependency Injection]]", "[[@Configuration, @Bean & CGLIB Proxies]]", "[[Reflection & Annotations]]", "[[How Auto-Configuration Works]]", "[[Conditional Annotations]]"]
summary: "Component scanning walks the classpath under given packages, reads class metadata with ASM without loading the classes, and registers a BeanDefinition for every class carrying @Component or an annotation meta-annotated with it; @Service, @Repository, @Controller and @Configuration are such stereotypes, and only @Repository and @Configuration change behaviour beyond naming."
created: 2026-11-04
updated: 2026-11-04
---

# Component Scanning & Stereotypes

> [!abstract] In one sentence
> `@ComponentScan` turns packages into bean definitions by reading bytecode for `@Component`-derived annotations, and the stereotypes are mostly documentation — except `@Repository`, which adds exception translation, and `@Configuration`, which gets a CGLIB subclass — so the questions worth knowing are where the scan starts, how beans are named, and how to write your own composed annotation.

**Map:** [[Spring Framework MOC]] → [[Java & Spring Dashboard]]

> [!question] Predict before you read
> `@SpringBootApplication` lives in `com.niyo.ledger`. A `@Service` sits in `com.niyo.common.audit`. Is it a bean? What is the smallest change that makes it one without listing packages?

## Definition

**Component scanning** is the process by which `ClassPathScanningCandidateComponentProvider` finds classes under one or more base packages, filters them, and registers a `ScannedGenericBeanDefinition` for each candidate. The default include filter matches any class annotated with `@Component` **or with an annotation that is itself meta-annotated with `@Component`** (plus Jakarta's `@ManagedBean` and `@Named`). A **stereotype** is one of those meta-annotated annotations: `@Service`, `@Repository`, `@Controller`, `@RestController` (`@Controller` + `@ResponseBody`), `@Configuration`, and anything you compose yourself.

## Problem solved

Explicit registration of hundreds of classes — XML in 2005, `@Bean` methods today — is repetitive and drifts from the code. Scanning makes "a class with this annotation in this package" the registration, so adding a service is one file. The stereotypes give readers (and tools like Boot's `@WebMvcTest`, which only scans `@Controller`s) a vocabulary for *layer*, and give the framework a hook to attach layer-specific behaviour.

## How it works

```mermaid
flowchart TD
    n1["@ComponentScan basePackages<br/>(default: annotated class's package)"] --> n2["Resolve classpath*:<br/>com/niyo/ledger/**/*.class"]
    n2 --> n3["Read each .class with ASM<br/>(MetadataReader, class NOT loaded)"]
    n3 --> d1{"include filter matches?<br/>@Component or meta-@Component"}
    d1 -->|"no"| n2
    d1 -->|"yes"| d2{"exclude filters,<br/>@Conditional, @Profile pass?"}
    d2 -->|"no"| n2
    d2 -->|"yes"| n4["Register BeanDefinition<br/>name = decapitalised simple name"]
    n4 --> n5["Scope, @Lazy, @Primary,<br/>@DependsOn read from metadata"]
    n5 --> n2
```

> [!example]- Excalidraw version — the same diagram as an editable canvas
> ![[Component Scanning & Stereotypes — How it works.excalidraw]]
> [[Component Scanning & Stereotypes — How it works.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).

**Where the scan starts.** `@SpringBootApplication` carries `@ComponentScan` with no base package, so the scan root is the package of the annotated class, recursively downward. Classes in a sibling package (`com.niyo.common`) are invisible — the answer to the predict question is to move the application class up to `com.niyo` (or add `scanBasePackages`). Boot also excludes auto-configuration classes and `@TestConfiguration`s from the scan via `TypeExcludeFilter` and `AutoConfigurationExcludeFilter` so that auto-configurations are only loaded through the `AutoConfiguration.imports` mechanism ([[How Auto-Configuration Works]]).

**How the scan reads classes.** It uses ASM to read annotation metadata from the `.class` bytes, so candidates are not loaded or initialised until they are instantiated; static initialisers do not run during scanning. This is also why scanning can evaluate `@Conditional` conditions on classes whose dependencies are absent.

**Bean naming.** `AnnotationBeanNameGenerator`: the `value` of the stereotype if given (`@Service("ledgerPoster")`), otherwise the simple class name with its first letter lower-cased — `LedgerService` → `ledgerService`. The decapitalisation follows JavaBeans property rules: when the first *two* characters are upper case the name is left alone, so `URLService` stays `URLService` — give acronym-first classes an explicit name rather than guessing. Two classes with the same simple name in different packages collide (`ConflictingBeanDefinitionException`) unless named explicitly.

**What each stereotype actually does.**

| Annotation | Meta-annotated with | Extra behaviour |
|---|---|---|
| `@Component` | — | Candidate for scanning |
| `@Service` | `@Component` | None; documents the service layer |
| `@Repository` | `@Component` | `PersistenceExceptionTranslationPostProcessor` wraps it in a proxy that translates `SQLException`/`PersistenceException` into Spring's `DataAccessException` hierarchy |
| `@Controller` / `@RestController` | `@Component` | Detected by `RequestMappingHandlerMapping`; `@RestController` adds `@ResponseBody` |
| `@Configuration` | `@Component` | Parsed by `ConfigurationClassPostProcessor`; CGLIB-enhanced unless `proxyBeanMethods = false` |

**Filters.** `includeFilters`/`excludeFilters` take `FilterType.ANNOTATION`, `ASSIGNABLE_TYPE`, `REGEX`, `ASPECTJ` or `CUSTOM` (`TypeFilter`). `useDefaultFilters = false` plus an include filter gives you a scan for your own marker annotation only — Spring Data does exactly this for repository interfaces, and `@WebMvcTest` does it for controllers.

**Composed (meta-) annotations.** Because the include filter follows meta-annotations, you can define `@Target(TYPE) @Retention(RUNTIME) @Service @Transactional(readOnly = true) public @interface ReadOnlyService {}` and use it as a single stereotype. Spring's `MergedAnnotations` API resolves attributes through the whole meta-annotation chain, including `@AliasFor`.

## Code

Meta-annotation resolution is plain Java reflection; this is the core of what the scanner's include filter does, minus ASM.

```java
import java.lang.annotation.*;
import java.util.*;

@Retention(RetentionPolicy.RUNTIME) @Target(ElementType.TYPE)
@interface Component { String value() default ""; }

@Retention(RetentionPolicy.RUNTIME) @Target(ElementType.TYPE)
@Component                                     // @Service is meta-annotated with @Component
@interface Service { String value() default ""; }

@Retention(RetentionPolicy.RUNTIME) @Target(ElementType.TYPE)
@Service                                       // a composed stereotype of your own
@interface ReadOnlyService { }

@ReadOnlyService class RateLookup { }
@Service("ledgerPoster") class LedgerService { }
class NotABean { }

class Scanner {
    /** True if the class carries @Component directly or through any depth of meta-annotation. */
    static boolean isCandidate(Class<?> c) {
        return hasMeta(c.getAnnotations(), new HashSet<>());
    }
    private static boolean hasMeta(Annotation[] anns, Set<Class<?>> seen) {
        for (Annotation a : anns) {
            Class<? extends Annotation> t = a.annotationType();
            if (t == Component.class) return true;
            if (t.getName().startsWith("java.lang.annotation")) continue;   // skip @Retention, @Target
            if (seen.add(t) && hasMeta(t.getAnnotations(), seen)) return true;
        }
        return false;
    }
    static String beanName(Class<?> c) {                                     // AnnotationBeanNameGenerator, roughly
        Service s = c.getAnnotation(Service.class);
        if (s != null && !s.value().isEmpty()) return s.value();
        String n = c.getSimpleName();
        return Character.toLowerCase(n.charAt(0)) + n.substring(1);
    }
    public static void main(String[] args) {
        for (Class<?> c : List.of(RateLookup.class, LedgerService.class, NotABean.class))
            System.out.println(c.getSimpleName() + " candidate=" + isCandidate(c)
                    + (isCandidate(c) ? " name=" + beanName(c) : ""));
    }
}
```

The Spring spellings for the cases above:

```java
// snippet
@SpringBootApplication(scanBasePackages = {"com.niyo.ledger", "com.niyo.common"})
public class LedgerApplication { }

@ComponentScan(basePackages = "com.niyo.ledger",
    excludeFilters = @ComponentScan.Filter(type = FilterType.REGEX, pattern = ".*\\.legacy\\..*"))
@Configuration class ScanConfig { }

@Target(ElementType.TYPE) @Retention(RetentionPolicy.RUNTIME)
@Service @Transactional(readOnly = true)
public @interface ReadOnlyService { @AliasFor(annotation = Service.class) String value() default ""; }
```

## What changed in Spring 6 → 7

The scanning mechanism is unchanged. Two adjacent facts matter: Boot 4 modularised its starters and auto-configurations into more, smaller jars, which does not change what *your* packages contribute to the scan; and AOT processing (Framework 6+) performs the scan at build time for native images, so anything that relies on runtime classpath differences between environments must be expressed with `@Conditional`/`@Profile`, which AOT can evaluate, rather than with reflection in a `BeanFactoryPostProcessor`.

## Pitfalls

> [!warning] Common mistakes
> - **Application class in a deep package.** Siblings are not scanned; beans are "missing" with `NoSuchBeanDefinitionException`. Put the main class at the root package.
> - **Scanning too wide (`com`).** Picks up `@Component`s from libraries you did not intend to enable, and slows startup; the `@ComponentScan({"com.niyo.sme.commons.*", "com.niyo*"})` style in the SME service relies on Ant-style resource matching and is hard to reason about — prefer explicit packages.
> - **Two classes with the same simple name.** `ConflictingBeanDefinitionException`; name one explicitly.
> - **Expecting `@Service` to add transactions.** It adds nothing; `@Transactional` is separate.
> - **Scanning auto-configuration classes.** Doing so bypasses their conditions and ordering; they must be imported via `AutoConfiguration.imports`.
> - **`@Component` on a class with `@Bean` methods and expecting inter-bean singletons.** That is lite mode; see [[@Configuration, @Bean & CGLIB Proxies]].

## How it shows up at work

The multi-module SME service needed `@ComponentScan` with extra packages because the commons module lived outside the application's package — the same root cause as the predict question. During the Boot 2→3 migration a `@Repository` that was secretly relied upon for exception translation (catching `DataIntegrityViolationException` on duplicate UTRs) kept working because Spring Data repositories are translated regardless of the stereotype; a hand-written DAO without `@Repository` would have thrown the raw driver exception.

## Interview questions

1. **Difference between `@Component`, `@Service`, `@Repository`?** All register a bean; `@Repository` adds persistence exception translation; `@Service` is purely semantic.
2. **How does Spring find `@Component` classes?** `@ComponentScan` reads class files under the base packages with ASM and registers definitions for classes carrying `@Component` or a meta-annotation of it.
3. **Why don't classes outside the main package become beans?** `@SpringBootApplication` scans only its own package tree.
4. **How is a bean named?** Annotation `value`, else the decapitalised simple class name.
5. **What is a composed annotation?** An annotation meta-annotated with Spring annotations so one marker applies several (`@RestController`, your own `@ReadOnlyService`).
6. **Are classes loaded during scanning?** No — metadata is read from bytecode; loading happens at instantiation.
7. **How does `@WebMvcTest` load only controllers?** A custom include filter on the scan, with default filters disabled.
8. **`@Component` vs `@Bean`?** `@Component` is class-level and discovered by scanning; `@Bean` is method-level and lets you register third-party classes you cannot annotate.

## Related

### Prerequisites
- [[IoC Container & Dependency Injection]]
- [[Reflection & Annotations]] — meta-annotations, `RUNTIME` retention

### Builds on this
- [[@Configuration, @Bean & CGLIB Proxies]] — the stereotype with behaviour
- [[How Auto-Configuration Works]] — the registration path that deliberately avoids scanning
- [[Conditional Annotations]] — filters evaluated during the scan
- [[Spring Data JPA Repositories]] — interfaces found by their own scan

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
- [ ] Which packages do our services actually scan, and how many library `@Component`s come along for the ride?
- [ ] Would a composed `@ReadOnlyService` annotation remove repeated `@Transactional(readOnly = true)` in the customer service?
