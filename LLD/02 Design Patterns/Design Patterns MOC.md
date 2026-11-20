---
title: Design Patterns MOC
aliases: [Design Patterns, GoF patterns, Patterns]
type: moc
tags: [moc]
cssclasses: [wide]
summary: "The twenty-two GoF patterns in three tiers — ten to code fluently, six to recognise, six to know by name — each with the problems in this vault that use it, plus the overview note that maps smells to patterns."
created: 2026-11-19
updated: 2026-11-19
---

# Design Patterns MOC

**Map:** [[LLD Dashboard]] · [[Foundations MOC]] · [[LLD Problems MOC]] · Canvas: [[Patterns in Problems Map.excalidraw|Patterns in problems]]


> [!abstract] Learn patterns through problems, in tiers
> Start with [[Design Patterns Overview]] (smell → pattern, and what to skip). **Core** patterns you must be able to code in five minutes and justify in one sentence; **recognise** patterns you should name when you see them and sketch; **skip** patterns need one paragraph of recognition. The *Used in* column lists the problem notes whose design uses the pattern — read the pattern, then do one of those problems.


## Core — code these fluently

Ten patterns. Each note has a full Java implementation, a fintech example and a *Spot the misuse* exercise.

| Pattern | Category | Week | Used in | In one line |
|---|---|---|---|---|
| [[Singleton]] | Creational | 1 | [[Design a Logging Framework]] · [[Design a Parking Lot]] · *mentioned in* [[Design a Rate Limiter]] | Singleton guarantees one instance per process and a global way to reach it |
| [[Factory Method]] | Creational | 1 | [[Design a Rate Limiter]] · [[Design a Notification System]] · [[Design a Parking Lot]] · [[Design Snake and Ladder]] · [[Design Chess]] | Factory Method puts object creation behind a method so callers ask for 'a vehicle for this string', 'a parser for this content type', 'a rate limiter for this config' … |
| [[Builder]] | Creational | 2 | — | Builder constructs an object with many optional or interdependent parts step by step and validates the whole thing once at build() |
| [[Adapter]] | Structural | 3 | *mentioned in* [[Design an ATM]] | Adapter makes a class you do not control (a payment gateway SDK, a partner API, a legacy module) look like the interface your code wants, by wrapping it in a class tha… |
| [[Decorator]] | Structural | 5 | [[Design a Notification System]] · [[Design an LRU Cache]] · *mentioned in* [[Design a Logging Framework]] · [[Design a Rate Limiter]] · [[Design a Parking Lot]] · [[Design a Hotel Booking System]] | Decorator wraps an object in another object of the same interface that adds behaviour before or after delegating |
| [[Strategy]] | Behavioral | 1 | [[Design a Logging Framework]] · [[Design a Rate Limiter]] · [[Design a Notification System]] · [[Design a Parking Lot]] · [[Design Tic Tac Toe]] · [[Design Snake and Ladder]] · [[Design an LRU Cache]] · [[Design Splitwise]] · [[Design BookMyShow]] · [[Design an Elevator System]] · [[Design a Cab Booking System]] · [[Design a Food Ordering System]] · [[Design a Library Management System]] · [[Design a Hotel Booking System]] · [[Design Stack Overflow]] · [[Design Chess]] · [[Design a Pub-Sub System]] · [[Design a Stock Exchange]] · [[Design a Key-Value Store]] · [[Design a Job Scheduler]] · *mentioned in* [[Design a Vending Machine]] | Strategy puts an algorithm behind an interface so the thing that uses it (a rate limiter, a parking lot, a pricing engine) never changes when a new variant arrives |
| [[Observer]] | Behavioral | 1 | [[Design a Notification System]] · [[Design Snake and Ladder]] · [[Design Splitwise]] · [[Design BookMyShow]] · [[Design an Elevator System]] · [[Design a Cab Booking System]] · [[Design a Food Ordering System]] · [[Design a Library Management System]] · [[Design a Hotel Booking System]] · [[Design Stack Overflow]] · [[Design a Pub-Sub System]] · [[Design a Stock Exchange]] · [[Design a Job Scheduler]] · *mentioned in* [[Design a Logging Framework]] · [[Design a Vending Machine]] · [[Design a Parking Lot]] · [[Design an In-Memory File System]] · [[Design a Key-Value Store]] | Observer lets a subject announce that something happened to any number of listeners it does not know by name |
| [[State]] | Behavioral | 2 | [[Design a Vending Machine]] · [[Design Tic Tac Toe]] · [[Design an ATM]] · [[Design BookMyShow]] · [[Design an Elevator System]] · [[Design a Cab Booking System]] · [[Design a Food Ordering System]] · [[Design a Library Management System]] · [[Design a Hotel Booking System]] · *mentioned in* [[Design a Parking Lot]] · [[Design Chess]] | State moves 'what does this action do right now' out of if/switch ladders on a status field into one object per state, each implementing every action and returning the… |
| [[Chain of Responsibility]] | Behavioral | 1 | [[Design a Logging Framework]] · [[Design an ATM]] · *mentioned in* [[Design a Notification System]] | Chain of Responsibility passes a request along a sequence of handlers where each decides to handle it, pass it on, or both |
| [[Command]] | Behavioral | 2 | [[Design Snake and Ladder]] · [[Design a Text Editor with Undo Redo]] · [[Design Chess]] · [[Design a Job Scheduler]] | Command turns an operation into an object with execute (and usually undo) so it can be queued, logged, scheduled, retried, batched or reversed |

## Recognise — know the shape

Six patterns. Shorter notes: structure, one example, how to tell it from its neighbours.

| Pattern | Category | Week | Used in | In one line |
|---|---|---|---|---|
| [[Abstract Factory]] | Creational | 5 | — | Abstract Factory creates families of related objects that must be used together |
| [[Facade]] | Structural | 5 | — | Facade gives a messy subsystem |
| [[Proxy]] | Structural | 4 | [[Design an LRU Cache]] | Proxy stands in for an object with the same interface and controls access to it |
| [[Composite]] | Structural | 6 | [[Design a Text Editor with Undo Redo]] · [[Design an In-Memory File System]] | Composite lets a client treat a single object and a group of objects the same way |
| [[Template Method]] | Behavioral | 6 | [[Design Stack Overflow]] · *mentioned in* [[Design Tic Tac Toe]] | Template Method fixes the skeleton of an algorithm in a base-class method (validate → authorise → execute → record) and lets subclasses fill in the steps that vary thr… |
| [[Iterator]] | Behavioral | 6 | [[Design an In-Memory File System]] | Iterator gives sequential access to the elements of a structure without exposing how it is stored |

## Skip — know the name

Six patterns. One page each, recognition only.

| Pattern | Category | Week | Used in | In one line |
|---|---|---|---|---|
| [[Prototype]] | Creational | 8 | — | Prototype creates new objects by copying a configured example instead of calling a constructor |
| [[Bridge]] | Structural | 8 | — | Bridge separates an abstraction (what a notification is: alert, digest, marketing) from its implementation (how it is delivered: SMS, email, push) so the two vary inde… |
| [[Flyweight]] | Structural | 8 | — | Flyweight shares immutable 'intrinsic' state among many objects and keeps the per-object 'extrinsic' state outside |
| [[Mediator]] | Behavioral | 5 | *mentioned in* [[Design an Elevator System]] | Mediator routes communication between a set of objects (colleagues) through one coordinator so they do not reference each other |
| [[Memento]] | Behavioral | 6 | [[Design a Text Editor with Undo Redo]] | Memento captures an object's internal state in an opaque snapshot that only the object itself can read back, so a caretaker (undo history, checkpoint manager, transact… |
| [[Visitor]] | Behavioral | 8 | *mentioned in* [[Design an In-Memory File System]] | Visitor lets you add a new operation over a fixed set of element types (export, price, validate over a tree of shapes, AST nodes, document parts) without editing the e… |

> [!tip] Reading the *Used in* column
> Plain links are problems whose design is built on the pattern (their `patterns` property); *mentioned in* marks problems that name it as a follow-up or as a pattern deliberately left out — each pattern note's *LLD problems that use it* section says which and why.

## Live status

![[Patterns.base#By tier]]

## Related
- [[Design Patterns Overview]] — the recognition table
- [[Red Flags & Golden Phrases]] — pattern overload is a red flag; how to introduce a pattern without naming it first
- [[LLD Problems MOC]] · [[LLD Dashboard]]
