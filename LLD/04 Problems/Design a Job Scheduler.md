---
title: Design a Job Scheduler
type: problem
category: Stretch
tier: stretch
week: 8
patterns: [Command, Strategy, Observer]
tags: [problem, lld, stretch, scheduling]
aliases: [Task scheduler LLD, Cron scheduler design, Delayed job queue design]
summary: "Jobs are Commands registered with a Trigger strategy (once at a time, every period, cron) and a RetryPolicy strategy (exponential backoff with a cap); the Scheduler keeps a min-heap of runs ordered by fire time behind one lock and condition, a timer loop sleeps until the earliest run is due and hands it to a worker pool, completion reschedules from the trigger or retries from the policy, overlapping runs of one job are prevented with a running flag, and JobEvents report scheduled, started, succeeded, retrying, failed and cancelled — the heap plus 'await until the head is due, wake early if something earlier arrives' is the core."
related: ["[[Command]]", "[[Strategy]]", "[[Observer]]", "[[ReentrantLock & Conditions]]", "[[Threads & Executors]]", "[[Blocking Queues & Producer-Consumer]]", "[[Design a Pub-Sub System]]", "[[Design an Elevator System]]", "[[Design a Rate Limiter]]"]
priority: medium
status: not-started
confidence: 1
last_worked:
last_reviewed:
next_review:
created: 2026-11-10
updated: 2026-11-10
---

# Design a Job Scheduler

> [!abstract] In one sentence
> `Scheduler.schedule(id, job, trigger, retry)` asks the `Trigger` for the first fire time and pushes a `Run` onto a priority queue; `runDue()` pops every run whose time has come and submits it to the worker `Executor`; when a job finishes, success asks the trigger for the next fire time, failure asks the `RetryPolicy` for a delay or gives up; the timer loop `await`s on a condition until the head of the heap is due and is signalled whenever an earlier run is added — a heap, a lock, a condition and two strategies.

**Map:** [[LLD Problems MOC]] → [[LLD Dashboard]]

> [!question] Predict before you read
> The scheduler thread is asleep until a job due in ten minutes. A new job due in five seconds is scheduled. What must happen, and which primitive makes it happen without polling?

## Requirements

**Functional**

1. Schedule a job to run once at a time, repeatedly at a fixed period, or by a cron expression.
2. Run due jobs on a worker pool; never run two instances of the same job at once.
3. Retry failed runs with backoff up to a limit; then mark the run failed and keep the regular schedule.
4. Cancel a job; pause/resume as an extension.
5. Report lifecycle events (scheduled, started, succeeded, retrying, failed, cancelled).
6. Misfire handling: if the scheduler was busy or down when a run was due, skip to the next slot (default) or catch up.
7. Persistence, distributed execution with leases, priorities, dependencies between jobs: extensions.

**Non-functional**: O(log n) schedule/cancel/dispatch; no busy-waiting; a slow job never delays other jobs' dispatch; deterministic tests with an injected clock and a direct executor; clean shutdown.

**Out of scope, say it out loud**: cron parsing itself (a `Trigger` implementation), distributed consensus, UI.

## Clarifying questions

| Ask | Assume |
|---|---|
| Fixed rate or fixed delay? | Fixed rate on a grid (`start + k × period`); fixed delay is another trigger. |
| Overlapping runs of one job? | Not allowed; a firing that finds the job running is skipped. |
| Missed firings? | Skip to the next slot; "run once immediately" is a policy option. |
| Retry semantics? | Exponential backoff, bounded attempts; retries don't shift the regular schedule. |
| One process or many? | One process in the core; leases for many as an extension. |
| Do jobs need arguments or results? | A `Job` is a closure; results go to events. |

## Entities & relationships

Nouns: *scheduler, job, trigger, run, fire time, retry policy, attempt, worker, event, misfire, lease*. Verbs: *schedule, fire, dispatch, execute, retry, reschedule, cancel, skip*.

`Job` is a command (`run()`), `Trigger` and `RetryPolicy` are strategies, `Run` is a value (job id, fire time, attempt, sequence) living in the heap, `Registered` is the scheduler's record of a job (job, trigger, retry, flags). `Scheduler` owns the heap, the registry, the lock/condition, the clock and the executor, and publishes `JobEvent`s.

## Class diagram

```mermaid
classDiagram
    class Scheduler {
        -queue: PriorityQueue~Run~
        -jobs: Map~String, Registered~
        -lock: ReentrantLock
        -changed: Condition
        -clock: LongSupplier
        -workers: Executor
        +schedule(id, job, trigger, retry)
        +cancel(id) boolean
        +runDue() int
        +start()
        +stop()
        +subscribe(listener)
    }
    class Job {
        <<interface>>
        +run()
    }
    class Trigger {
        <<interface>>
        +next(after) OptionalLong
    }
    class OnceAt
    class Every
    class RetryPolicy {
        <<interface>>
        +delay(attempt) OptionalLong
    }
    class ExponentialBackoff
    class Run {
        <<record>>
        +jobId: String
        +fireAt: long
        +attempt: int
        +seq: long
    }
    class JobEvent {
        <<record>>
        +jobId: String
        +kind: String
        +at: long
        +attempt: int
    }
    Trigger <|.. OnceAt
    Trigger <|.. Every
    RetryPolicy <|.. ExponentialBackoff
    Scheduler "1" o-- "*" Run : heap
    Scheduler ..> Job : executes
    Scheduler ..> Trigger
    Scheduler ..> RetryPolicy
    Scheduler ..> JobEvent : publishes
```

> [!example]- Excalidraw version — the class diagram as an editable UML canvas
> ![[Design a Job Scheduler — Class diagram.excalidraw]]
> [[Design a Job Scheduler — Class diagram.excalidraw|Open in Excalidraw]] — needs the Excalidraw plugin (see [[Plugins to Install]]).



## Patterns used and why

- [[Command]] — a `Job` is an action packaged as an object so it can be queued, retried and executed later by someone else. Without it the scheduler would need a `switch` on job type.
- [[Strategy]] twice — `Trigger` (when next?) and `RetryPolicy` (how long to wait, when to give up). Cron, fixed delay, jittered backoff arrive without touching the scheduler.
- [[Observer]] — `JobEvent`s feed metrics, alerting and audit logs.
- The data structure is the design: a **min-heap by fire time** plus a condition variable. `ScheduledThreadPoolExecutor` is exactly this (a `DelayedWorkQueue`), and saying so is worth a sentence ([[Threads & Executors]]).
- Not used: Singleton, State classes (three flags suffice), Template Method for jobs (composition via closures).

## Key flows

```mermaid
sequenceDiagram
    participant C as Caller
    participant S as Scheduler (lock + condition)
    participant T as Timer loop
    participant W as Worker pool
    participant J as Job
    T->>S: await until head.fireAt (10 min away)
    C->>S: schedule(job due in 5 s)
    S->>S: push Run, signal changed
    S-->>T: wakes, recomputes wait = 5 s
    T->>S: runDue() pops the due Run
    S->>W: execute(run)
    W->>J: run()
    J-->>W: throws
    W->>S: retry.delay(attempt 1) = 20 ms, push Run(attempt 2)
    W->>J: run() again later
    J-->>W: ok
    W->>S: trigger.next(now), push next Run, publish succeeded
```

## API

```java
// snippet
interface SchedulerApi {
    void schedule(String id, Job job, Trigger trigger, RetryPolicy retry);
    boolean cancel(String id);                       // a running instance finishes; nothing is rescheduled
    int runDue();                                    // dispatch everything due now (the loop calls this; tests call it directly)
    void start();                                    // timer thread: await head, dispatch, repeat
    void stop();
    void subscribe(Consumer<JobEvent> listener);
}
```

## Concurrency

Three kinds of thread touch the scheduler: callers (`schedule`, `cancel`), the **timer loop**, and **workers** finishing jobs. One `ReentrantLock` guards the heap and the registry; a `Condition` lets the timer loop sleep exactly until the head's fire time and be woken early when a run with an earlier time is pushed or the scheduler stops ([[ReentrantLock & Conditions]]). Jobs execute on the worker pool **outside the lock** — holding it during `job.run()` would freeze scheduling for the duration of the slowest job. The `running` flag (read and written under the lock) prevents overlapping instances; a firing that finds it set is skipped and the next slot is scheduled. Cancellation sets a flag and removes queued runs; an in-flight run completes but is not rescheduled. Events are published after the lock is released. With several scheduler processes, the same job must be claimed through a lease (`UPDATE … WHERE next_run <= now AND locked_until < now`, or `SELECT … FOR UPDATE SKIP LOCKED`) and jobs must be idempotent because a lease can expire mid-run. Say: locked (heap, registry, flags), condition (timed wait with early wake-up), outside the lock (job execution, listeners).

## Java implementation

```java
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.locks.*;
import java.util.function.*;

interface Job { void run() throws Exception; }                                  // Command
interface Trigger { OptionalLong next(long after); }                            // Strategy: first fire time strictly after `after`
record OnceAt(long at) implements Trigger { public OptionalLong next(long after) { return at > after ? OptionalLong.of(at) : OptionalLong.empty(); } }
record Every(long start, long period) implements Trigger {
    public OptionalLong next(long after) { return after < start ? OptionalLong.of(start) : OptionalLong.of(start + ((after - start) / period + 1) * period); }   // stays on the grid: no drift, missed slots skipped
}
interface RetryPolicy { OptionalLong delay(int attempt); }                      // Strategy: empty = give up
record ExponentialBackoff(int maxAttempts, long baseMillis) implements RetryPolicy {
    public OptionalLong delay(int attempt) { return attempt >= maxAttempts ? OptionalLong.empty() : OptionalLong.of(baseMillis << (attempt - 1)); }
}
record JobEvent(String jobId, String kind, long at, int attempt) {}

final class Scheduler {
    private record Run(String jobId, long fireAt, int attempt, long seq) {}
    private static final class Registered {
        final Job job; final Trigger trigger; final RetryPolicy retry; boolean running, cancelled;
        Registered(Job job, Trigger trigger, RetryPolicy retry) { this.job = job; this.trigger = trigger; this.retry = retry; }
    }
    private final PriorityQueue<Run> queue = new PriorityQueue<>(Comparator.comparingLong(Run::fireAt).thenComparingLong(Run::seq));   // earliest first, FIFO among ties
    private final Map<String, Registered> jobs = new HashMap<>();
    private final ReentrantLock lock = new ReentrantLock(); private final Condition changed = lock.newCondition();
    private final List<Consumer<JobEvent>> listeners = new CopyOnWriteArrayList<>();
    private final LongSupplier clock; private final Executor workers;
    private long seq; private volatile boolean stopped;
    Scheduler(LongSupplier clock, Executor workers) { this.clock = clock; this.workers = workers; }
    void subscribe(Consumer<JobEvent> l) { listeners.add(l); }

    void schedule(String id, Job job, Trigger trigger, RetryPolicy retry) {
        lock.lock();
        try {
            jobs.put(id, new Registered(job, trigger, retry));
            trigger.next(clock.getAsLong() - 1).ifPresent(t -> queue.add(new Run(id, t, 1, seq++)));
            changed.signalAll();                                                // the timer loop may need to wake earlier
        } finally { lock.unlock(); }
        publish(new JobEvent(id, "scheduled", clock.getAsLong(), 0));
    }
    boolean cancel(String id) {
        lock.lock();
        try { Registered r = jobs.remove(id); if (r == null) return false; r.cancelled = true; queue.removeIf(run -> run.jobId().equals(id)); }
        finally { lock.unlock(); }
        publish(new JobEvent(id, "cancelled", clock.getAsLong(), 0)); return true;
    }

    int runDue() {                                                              // pop everything due; execute outside the lock
        List<Run> due = new ArrayList<>();
        lock.lock();
        try { long now = clock.getAsLong(); while (!queue.isEmpty() && queue.peek().fireAt() <= now) due.add(queue.poll()); }
        finally { lock.unlock(); }
        for (Run run : due) workers.execute(() -> execute(run));
        return due.size();
    }
    private void execute(Run run) {
        Registered r;
        lock.lock();
        try {
            r = jobs.get(run.jobId());
            if (r == null || r.cancelled) return;
            if (r.running) { reschedule(run, r); return; }                      // previous instance still running: skip this firing
            r.running = true;
        } finally { lock.unlock(); }
        publish(new JobEvent(run.jobId(), "started", clock.getAsLong(), run.attempt()));
        boolean ok;
        try { r.job.run(); ok = true; } catch (Exception e) { ok = false; }     // the job runs with no scheduler lock held
        JobEvent outcome;
        lock.lock();
        try {
            r.running = false;
            long now = clock.getAsLong();
            OptionalLong backoff = ok ? OptionalLong.empty() : r.retry.delay(run.attempt());
            if (r.cancelled) return;
            if (backoff.isPresent()) { queue.add(new Run(run.jobId(), now + backoff.getAsLong(), run.attempt() + 1, seq++)); outcome = new JobEvent(run.jobId(), "retrying", now, run.attempt()); }
            else { reschedule(run, r); outcome = new JobEvent(run.jobId(), ok ? "succeeded" : "failed", now, run.attempt()); }
            changed.signalAll();
        } finally { lock.unlock(); }
        publish(outcome);
    }
    private void reschedule(Run run, Registered r) {                            // caller holds the lock
        r.trigger.next(Math.max(clock.getAsLong(), run.fireAt())).ifPresent(t -> queue.add(new Run(run.jobId(), t, 1, seq++)));
    }

    void start() { Thread.ofPlatform().name("scheduler-timer").daemon(true).start(this::loop); }
    private void loop() {
        while (!stopped) {
            runDue();
            lock.lock();
            try {
                long wait = queue.isEmpty() ? 1_000 : queue.peek().fireAt() - clock.getAsLong();
                if (wait > 0) changed.await(wait, TimeUnit.MILLISECONDS);       // sleep until the head is due, or until something earlier arrives
            } catch (InterruptedException e) { Thread.currentThread().interrupt(); return; }
            finally { lock.unlock(); }
        }
    }
    void stop() { stopped = true; lock.lock(); try { changed.signalAll(); } finally { lock.unlock(); } }
    private void publish(JobEvent e) { for (Consumer<JobEvent> l : listeners) l.accept(e); }
}

class Demo {
    static void run() {
        long[] now = { 0 };
        Scheduler s = new Scheduler(() -> now[0], Runnable::run);                // fake clock + direct executor: fully deterministic
        List<String> log = new ArrayList<>();
        s.subscribe(e -> { if (!e.kind().equals("started") && !e.kind().equals("scheduled")) log.add(e.at() + ":" + e.jobId() + ":" + e.kind()); });
        int[] calls = { 0 };
        s.schedule("report", () -> {}, new Every(100, 100), new ExponentialBackoff(1, 0));                          // 100, 200, 300, ...
        s.schedule("sync", () -> { if (++calls[0] < 3) throw new IllegalStateException("upstream down"); }, new OnceAt(150), new ExponentialBackoff(3, 20));   // fails twice: retries after 20, then 40
        for (long t = 0; t <= 300; t += 10) { now[0] = t; s.runDue(); }
        s.cancel("report");
        System.out.println(log);
        // [100:report:succeeded, 150:sync:retrying, 170:sync:retrying, 200:report:succeeded, 210:sync:succeeded, 300:report:succeeded, 300:report:cancelled]
    }
}
```

## Extensions & follow-ups

- **Cron trigger**: a `Trigger` that parses five fields and computes the next matching instant in a time zone; the scheduler doesn't change. Daylight-saving gaps and overlaps are the trigger's problem — say so.
- **Distributed scheduling**: jobs in a table with `next_run` and `locked_until`; each node claims due rows with `FOR UPDATE SKIP LOCKED` or a conditional update (ShedLock, Quartz clustering); leases expire, so jobs must be idempotent.
- **Persistence and recovery**: store registrations and `next_run`; on restart apply the misfire policy to everything overdue.
- **Priorities**: a second comparator key on `Run`, or separate worker pools per class of job so slow batch jobs can't starve fast ones.
- **Timing wheel**: for millions of timers (Netty, Kafka purgatory), a hashed or hierarchical wheel makes insert and cancel O(1).
- **Fixed-delay trigger**: next = completion time + delay; needs the completion time, which `reschedule` already has.
- **Job dependencies**: a DAG where completion events ([[Observer]]) release downstream jobs.

> [!question] What changes if…
> …the same job must never run on two nodes even when a node pauses for a full GC longer than its lease? (Fencing tokens: the lease carries a monotonically increasing number and every side effect the job performs is rejected by the target unless the token is the newest — the scheduler alone cannot guarantee it.)

## Trade-offs

| Decision | You gain | You sacrifice |
|---|---|---|
| Min-heap + condition | O(log n) operations, no polling, early wake-up | cancel by id is O(n) on the heap (an index map or lazy deletion fixes it) |
| Jobs on a worker pool | slow jobs don't delay dispatch | pool sizing and back-pressure become real questions |
| Skip overlapping firings | at most one instance per job | a slow job silently loses firings — emit an event |
| Grid-aligned fixed rate | no drift | long runs cause skipped slots rather than a queue of catch-ups |
| Injected clock and executor | deterministic tests (the demo) | two more constructor parameters |

## Red flags to avoid

> [!warning] What loses points here
> - `while (true) { Thread.sleep(1000); checkAllJobs(); }` — polling, O(n) per tick, up to a second late.
> - Running the job on the timer thread.
> - Holding the scheduler lock while the job runs.
> - `Thread.sleep(untilHead)` without a way to wake when an earlier job arrives.
> - Rescheduling fixed-rate jobs as `now + period` (drift) without saying it is fixed-delay.
> - Unbounded retries, or retries with no backoff.
> - Assuming exactly-once execution in a distributed deployment.

## Interview script

- **Minute 0–4**: "One-shot, periodic and cron jobs; worker pool; no overlapping instances; bounded retries with backoff; cancel; events; skip missed firings; single process first, leases later."
- **Minute 5–14**: nouns; `Job` as Command; `Trigger` and `RetryPolicy` as strategies; `Run` in a min-heap; `Scheduler` with lock + condition; events; mention `ScheduledThreadPoolExecutor` as the JDK's version.
- **Minute 15–19**: the API; ask about fixed rate vs fixed delay and misfires.
- **Minute 20–24**: concurrency — "one lock for heap and registry; timed await on the head with early signal; jobs outside the lock; running flag; cancel flag."
- **Minute 25–40**: code `schedule`, `runDue`, `execute` with retry and reschedule, the timer loop.
- **Minute 41–45**: cron trigger, distributed leases and idempotency, timing wheels, priorities and separate pools.

## Related

### Patterns
- [[Command]] — jobs as objects · [[Strategy]] — triggers and retry policies · [[Observer]] — job events

### Concurrency
- [[ReentrantLock & Conditions]] — the timed wait with early wake-up · [[Threads & Executors]] — worker pools and `ScheduledThreadPoolExecutor` · [[Blocking Queues & Producer-Consumer]] — the dispatch shape

### Similar problems
- [[Design a Pub-Sub System]] — workers, retries and dead letters
- [[Design an Elevator System]] — scheduling requests onto resources
- [[Design a Rate Limiter]] — time as an injected dependency

### Framework
- [[Concurrency in LLD Interviews]] · [[45-Minute LLD Framework]]

## Design log

| Date | What I designed | What the reference did better |
|---|---|---|
| | | |

## Personal understanding

> [!question] Explain it without the note
> Write the timer loop and `execute` from memory, then explain what `signalAll` in `schedule` is for and what breaks without it.

### Mastery checklist
- [ ] Produced the class diagram in under 15 minutes
- [ ] Named every pattern with its smell
- [ ] Coded the core flow without the note
- [ ] Handled the concurrency question
- [ ] Answered two follow-ups

## Open questions
- [ ] How does `ScheduledThreadPoolExecutor`'s leader-follower pattern avoid waking every worker when the head becomes due?
- [ ] In a distributed deployment, which is worse for *your* jobs — running twice or not running — and how does that choose between at-least-once and at-most-once claiming?
