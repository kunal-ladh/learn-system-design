---
title: Design Stack Overflow
type: problem
category: Warm-up
tier: core
week: 6
patterns: [Observer, Strategy, Template Method]
tags: [problem, lld, warm-up]
aliases: [Stack Overflow LLD, Q&A platform design, Quora LLD]
summary: "Question and Answer extend an abstract Post that owns comments, a per-voter vote map and an atomic score; Post.vote uses ConcurrentHashMap.compute so new, switched and retracted votes are one atomic step each and return a VoteChange that a ReputationPolicy turns into +10/−2/+15 deltas; accepting an answer is a getAndSet that un-rewards the previous one; PostEvents notify authors; tags index questions — a clean object model with one strategy, one observer and an atomic vote switch."
related: ["[[Observer]]", "[[Strategy]]", "[[Template Method]]", "[[ConcurrentHashMap Internals]]", "[[Atomics & CAS]]", "[[Design a Notification System]]", "[[Design Splitwise]]", "[[Object Modelling from Requirements]]"]
priority: high
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design Stack Overflow

> [!abstract] In one sentence
> `Question` and `Answer` extend an abstract `Post` that owns the body, comments, a vote map keyed by voter and an atomic score; `Post.vote(voter, type)` uses `ConcurrentHashMap.compute` so a new vote, a switched vote and a retracted vote are each one atomic step that returns the previous and current vote; a `ReputationPolicy` turns that change into reputation deltas for the author; `Question.accept` is a `getAndSet` on an `AtomicReference<Answer>` that un-rewards the previous accepted author; and `PostEvent`s notify authors — an object model with a clean abstract base, one strategy, one observer and an atomic vote switch.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> A user upvotes an answer, then clicks downvote. What is the net change to the answer's score, what is the net change to the author's reputation under +10/−2 rules, and what must be atomic so two fast clicks can't double count?

## Requirements

**Functional**

1. Users ask questions (title, body, tags), answer questions, and comment on either.
2. Users vote up or down on questions and answers (never on their own post); clicking the same vote again retracts it; clicking the other switches it.
3. The question's author accepts one answer; accepting another un-accepts the previous.
4. Reputation: +10 to the author per upvote, −2 per downvote, +15 for an accepted answer; retracting reverses it.
5. Search questions by tag and by title keyword.
6. Notifications: question author on new answer, answer author on accept, post author on comment.
7. Badges, bounties, edits with history, closing/duplicates, moderation: extensions.

**Non-functional**: voting and reputation exactly-once under concurrent clicks; tag search O(1) to the candidate set; the domain model testable without a database; no `double` anywhere (reputation is an integer).

**Out of scope, say it out loud**: ranking algorithms, full-text search engines, authentication, spam detection, rendering Markdown.

## Clarifying questions

| Ask | Assume |
|---|---|
| Can a user vote on their own post? | No. |
| Does switching a vote need two clicks (retract, then vote)? | No — one click switches; the model handles both. |
| Reputation floor? | Ignore (real SO floors at 1). |
| Can a question have multiple accepted answers? | One; accepting another replaces it. |
| Comments votable? | Upvote only, no reputation — treat as an extension. |
| Search scope? | Tag exact match, title substring; nothing fancier. |

## Entities & relationships

Nouns: *user, question, answer, comment, vote, tag, reputation, badge, notification, search*. Verbs: *ask, answer, comment, vote, retract, switch, accept, notify, search*.

`User` is an entity with atomic reputation. `Post` is the abstract base for `Question` and `Answer` (author, body, comments, votes, score). `Question` adds title, tags, answers and the accepted answer. `Comment` is a value. `ReputationPolicy` maps vote changes and accepts to deltas. `StackOverflow` is the service that owns users, questions, the tag index and listeners.

## Class diagram

```mermaid
classDiagram
    class Post {
        <<abstract>>
        -id: String
        -author: User
        -body: String
        -comments: List~Comment~
        -votes: Map~String, VoteType~
        -score: AtomicInteger
        +vote(voter, type) VoteChange
        +comment(author, text)
    }
    class Question {
        -title: String
        -tags: Set~String~
        -answers: List~Answer~
        -accepted: AtomicReference~Answer~
        +accept(answer) Answer
    }
    class Answer {
        -question: Question
    }
    class User {
        -id: String
        -name: String
        -reputation: AtomicLong
    }
    class Comment {
        <<record>>
        +author: User
        +text: String
    }
    class VoteChange {
        <<record>>
        +previous: VoteType
        +current: VoteType
    }
    class ReputationPolicy {
        <<interface>>
        +forVote(post, change) long
        +forAccept() long
    }
    class StackOverflow {
        -users: Map~String, User~
        -questions: Map~String, Question~
        -byTag: Map~String, Set~
        -policy: ReputationPolicy
        +ask(userId, title, body, tags) Question
        +answer(userId, questionId, body) Answer
        +vote(userId, postId, type)
        +accept(userId, answerId)
        +searchByTag(tag) List~Question~
    }
    Post <|-- Question
    Post <|-- Answer
    Post --> User : author
    Post "1" *-- "*" Comment
    Question "1" o-- "*" Answer
    StackOverflow "1" o-- "*" Question
    StackOverflow "1" o-- "*" User
    StackOverflow ..> ReputationPolicy
    Post ..> VoteChange
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design Stack Overflow — Class diagram.excalidraw]]
> [[Design Stack Overflow — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- **Abstract base** (`Post`) with [[Template Method]] flavour — voting, commenting and scoring are identical for questions and answers; the subclasses add title/tags/answers or the back-reference. The smell: duplicated vote maps in two classes.
- [[Strategy]] — `ReputationPolicy`: the numbers change (SO changed question upvotes from +5 to +10 in 2019) and differ per site; the model shouldn't.
- [[Observer]] — `PostEvent`s drive notifications and badges; the service never imports an email client.
- Not used: Composite (comments don't nest), Command (no undo beyond vote retraction, which is a domain operation), Visitor (no multi-type traversal), Singleton.

## Key flows

```mermaid
sequenceDiagram
    participant C as Chitra
    participant S as StackOverflow
    participant A as Answer (score 0)
    participant P as ReputationPolicy
    participant B as Bala (author, rep 0)
    C->>S: vote(chitra, answer, UP)
    S->>A: vote(chitra, UP)
    A->>A: compute: null to UP, score +1
    A-->>S: VoteChange(null, UP)
    S->>P: forVote(answer, change) = +10
    S->>B: reputation +10
    C->>S: vote(chitra, answer, DOWN)
    S->>A: vote(chitra, DOWN)
    A->>A: compute: UP to DOWN, score -2
    A-->>S: VoteChange(UP, DOWN)
    S->>P: forVote = (-2) - (+10) = -12
    S->>B: reputation -12 (net -2)
```

## API

```java
// snippet
interface QaApi {
    Question ask(String userId, String title, String body, Set<String> tags);
    Answer answer(String userId, String questionId, String body);
    void comment(String userId, String postId, String text);
    VoteChange vote(String userId, String postId, VoteType type);   // new, switch or retract — one call
    void accept(String userId, String answerId);                     // only the question's author
    List<Question> searchByTag(String tag);
    List<Question> searchByTitle(String keyword);
    void subscribe(Consumer<PostEvent> listener);
}
```

## Concurrency

The hot spot is **voting**: the same user double-clicking, or many users voting at once. Per post, votes live in a `ConcurrentHashMap<String, VoteType>` and `compute(voterId, …)` makes "read my previous vote, decide, write" atomic per voter, while `score` is an `AtomicInteger` adjusted by the delta the lambda computed ([[ConcurrentHashMap Internals]], [[Atomics & CAS]]). Reputation is an `AtomicLong` on the user; the delta is applied once per `VoteChange`, so a retried click after a timeout must carry an idempotency key at the API layer (the model itself is idempotent for "same vote again" because it retracts — say this out loud, it is a real pitfall). **Accepting** is `accepted.getAndSet(answer)`, which returns the previous answer so its author is un-rewarded exactly once. Lists of answers and comments are `CopyOnWriteArrayList`s — appended rarely, read often. Say: immutable (`Comment`, `VoteChange`, events), atomic (score, reputation, accepted), per-key atomic (vote map), copy-on-write (lists).

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.function.*;

enum VoteType { UP, DOWN }
record VoteChange(VoteType previous, VoteType current) {}
record Comment(User author, String text) {}
record PostEvent(String kind, String postId, String actorId) {}

final class User {
    final String id, name; final AtomicLong reputation = new AtomicLong();
    User(String id, String name) { this.id = id; this.name = name; }
}

abstract class Post {
    final String id; final User author; final String body;
    final List<Comment> comments = new CopyOnWriteArrayList<>();
    private final ConcurrentHashMap<String, VoteType> votes = new ConcurrentHashMap<>();
    private final AtomicInteger score = new AtomicInteger();
    Post(String id, User author, String body) { this.id = id; this.author = author; this.body = body; }

    VoteChange vote(User voter, VoteType type) {                                   // new vote, switch, or retract — atomic per voter
        if (voter.id.equals(author.id)) throw new IllegalArgumentException("cannot vote on your own post");
        VoteType[] prev = new VoteType[1];
        VoteType now = votes.compute(voter.id, (k, p) -> { prev[0] = p; return p == type ? null : type; });   // same again: retract (remove)
        score.addAndGet(weight(now) - weight(prev[0]));
        return new VoteChange(prev[0], now);
    }
    static int weight(VoteType t) { return t == null ? 0 : t == VoteType.UP ? 1 : -1; }
    int score() { return score.get(); }
    void comment(User by, String text) { comments.add(new Comment(by, text)); }
}

final class Answer extends Post {
    final Question question;
    Answer(String id, User author, String body, Question question) { super(id, author, body); this.question = question; }
}

final class Question extends Post {
    final String title; final Set<String> tags;
    final List<Answer> answers = new CopyOnWriteArrayList<>();
    private final AtomicReference<Answer> accepted = new AtomicReference<>();
    Question(String id, User author, String title, String body, Set<String> tags) { super(id, author, body); this.title = title; this.tags = Set.copyOf(tags); }
    Answer accept(Answer a) { if (a.question != this) throw new IllegalArgumentException("not an answer to this question"); return accepted.getAndSet(a); }   // returns the previously accepted answer
    Answer accepted() { return accepted.get(); }
}

interface ReputationPolicy { long forVote(Post target, VoteChange change); long forAccept(); }
final class StandardReputation implements ReputationPolicy {
    private static long worth(VoteType t) { return t == null ? 0 : t == VoteType.UP ? 10 : -2; }
    @Override public long forVote(Post target, VoteChange c) { return worth(c.current()) - worth(c.previous()); }   // switching UP to DOWN is -12
    @Override public long forAccept() { return 15; }
}

final class StackOverflow {
    private final Map<String, User> users = new ConcurrentHashMap<>();
    private final Map<String, Question> questions = new ConcurrentHashMap<>();
    private final Map<String, Post> posts = new ConcurrentHashMap<>();
    private final Map<String, Set<Question>> byTag = new ConcurrentHashMap<>();
    private final List<Consumer<PostEvent>> listeners = new CopyOnWriteArrayList<>();
    private final ReputationPolicy policy; private final AtomicInteger seq = new AtomicInteger();
    StackOverflow(ReputationPolicy policy) { this.policy = policy; }
    User register(String id, String name) { User u = new User(id, name); users.put(id, u); return u; }
    void subscribe(Consumer<PostEvent> l) { listeners.add(l); }

    Question ask(String userId, String title, String body, Set<String> tags) {
        Question q = new Question("Q" + seq.incrementAndGet(), users.get(userId), title, body, tags);
        questions.put(q.id, q); posts.put(q.id, q);
        for (String t : q.tags) byTag.computeIfAbsent(t, k -> ConcurrentHashMap.newKeySet()).add(q);
        return q;
    }
    Answer answer(String userId, String questionId, String body) {
        Question q = questions.get(questionId);
        Answer a = new Answer("A" + seq.incrementAndGet(), users.get(userId), body, q);
        q.answers.add(a); posts.put(a.id, a);
        publish(new PostEvent("answered", q.id, userId));                           // notifies the question's author
        return a;
    }
    void comment(String userId, String postId, String text) { posts.get(postId).comment(users.get(userId), text); publish(new PostEvent("commented", postId, userId)); }
    VoteChange vote(String userId, String postId, VoteType type) {
        Post p = posts.get(postId);
        VoteChange c = p.vote(users.get(userId), type);
        p.author.reputation.addAndGet(policy.forVote(p, c));                       // exactly once per change
        return c;
    }
    void accept(String userId, String answerId) {
        Answer a = (Answer) posts.get(answerId);
        if (!a.question.author.id.equals(userId)) throw new IllegalArgumentException("only the asker can accept");
        Answer prev = a.question.accept(a);
        if (prev == a) return;
        if (prev != null) prev.author.reputation.addAndGet(-policy.forAccept());    // un-reward the previous accepted author once
        a.author.reputation.addAndGet(policy.forAccept());
        publish(new PostEvent("accepted", a.id, userId));
    }
    List<Question> searchByTag(String tag) { return List.copyOf(byTag.getOrDefault(tag, Set.of())); }
    List<Question> searchByTitle(String keyword) { String k = keyword.toLowerCase(); return questions.values().stream().filter(q -> q.title.toLowerCase().contains(k)).toList(); }
    private void publish(PostEvent e) { for (Consumer<PostEvent> l : listeners) l.accept(e); }
}

class Demo {
    static void run() {
        StackOverflow so = new StackOverflow(new StandardReputation());
        so.subscribe(e -> System.out.print(e.kind() + ":" + e.actorId() + " "));
        User asha = so.register("asha", "Asha"), bala = so.register("bala", "Bala"); so.register("chitra", "Chitra");
        Question q = so.ask("asha", "Why is my Java stream lazy?", "It never prints", Set.of("java", "streams"));
        Answer a = so.answer("bala", q.id, "Streams run only on a terminal operation.");
        so.vote("chitra", q.id, VoteType.UP);                                        // asha +10
        so.vote("chitra", a.id, VoteType.UP); so.vote("chitra", a.id, VoteType.UP);  // bala +10 then retract: 0
        so.vote("chitra", a.id, VoteType.DOWN);                                      // bala -2, answer score -1
        so.accept("asha", a.id);                                                     // bala +15 -> 13
        System.out.println("| asha=" + asha.reputation.get() + " bala=" + bala.reputation.get() + " score=" + a.score() + " tag=" + so.searchByTag("java").size());   // answered:bala accepted:asha | asha=10 bala=13 score=-1 tag=1
    }
}
```

## Extensions & follow-ups

- **Badges**: an observer on reputation and post events ("first answer", "100 upvotes") — pure Observer, no model change.
- **Bounties**: a `Bounty(question, amount, expiresAt)` with reputation escrow; award moves reputation on accept.
- **Edits with history**: `Post` keeps a `List<Revision>`; the current body is the last revision — Memento-shaped.
- **Closing and duplicates**: a `QuestionStatus` enum with guarded transitions and a `duplicateOf` link; closed questions refuse new answers.
- **Search at scale**: an inverted index over title and body tokens; `searchByTitle` becomes a strategy.
- **Persistence**: votes as a table with a unique `(post_id, voter_id)` constraint; the `compute` becomes an upsert in a transaction with the score update.

> [!question] What changes if…
> …votes must be anonymous but still one-per-user? (Store a hash of `(postId, voterId, secret)` as the key — the model's `compute` is unchanged, the key derivation moves to the service.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Abstract `Post` base | one vote/comment implementation | inheritance; fine because the "is-a" is real |
| `compute` on the vote map + atomic score | lock-free per-voter atomicity | score and vote map are not updated in one atomic step — a reader can see a score one tick stale |
| Reputation as deltas from `VoteChange` | exactly-once and reversible | a replayed request double-counts without an idempotency key |
| Copy-on-write lists | fast reads for answers/comments | O(n) appends; fine at these sizes |

## Red flags to avoid

> [!warning] What loses points here
> - Separate `upvotes` and `downvotes` counters with no record of *who* voted (retract and switch become impossible).
> - A `User` class with `List<Question>`, `List<Answer>`, `List<Comment>`, `List<Vote>` — a god object.
> - Reputation computed by re-scanning all votes on every read.
> - `synchronized` on the whole service for a vote.
> - Voting on your own post allowed; two accepted answers.

## Interview script

- **Minute 0–4**: "Questions, answers, comments; up/down votes with retract and switch; one accepted answer; reputation +10/−2/+15; tag and title search; notifications; badges and bounties out of scope."
- **Minute 5–14**: nouns; abstract `Post`; `Question`/`Answer`; vote map plus atomic score; `ReputationPolicy`; events; justify the base class, Strategy, Observer.
- **Minute 15–19**: the API; ask about vote switching and multiple accepts.
- **Minute 20–24**: concurrency — "`compute` per voter, atomic score, atomic reputation, `getAndSet` for accept, idempotency at the API."
- **Minute 25–40**: code `Post.vote`, `Question.accept`, service `vote` and `accept`.
- **Minute 41–45**: badges as observers, bounties, revisions, closing, persistence with a unique constraint.

## Related

### Patterns
- [[Observer]] — notifications and badges · [[Strategy]] — reputation policy · [[Template Method]] — the abstract base · [[Composition over Inheritance]] — when the base class is still right

### Concurrency
- [[ConcurrentHashMap Internals]] — why `compute` is atomic per key · [[Atomics & CAS]] — score, reputation, accepted answer

### Similar problems
- [[Design a Notification System]] — what the observers do
- [[Design Splitwise]] — another model where integers and exact reversals matter
- [[Design a Logging Framework]] — the other warm-up

### Framework
- [[Object Modelling from Requirements]] — nouns to classes · [[45-Minute LLD Framework]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write `Post.vote` with `compute` from memory, then trace UP, UP, DOWN for one voter through score and reputation.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] Should score and the vote map be updated under one lock per post instead of two atomics? What does a reader observe in between?
- [ ] How would you make `vote` idempotent for a client that retries after a timeout?
