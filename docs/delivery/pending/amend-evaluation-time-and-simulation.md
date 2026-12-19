# Pending amendment — Evaluation time and training simulation

- **Type:** Amendment
- **Status:** Proposed — design only; not accepted, not started<mark class="revision">; kept outside all current phases by owner direction (2026-12-19)</mark>
- **Opened:** 2026-11-21
- **Target phase:** <mark class="revision">None — no spike or package authorized; revisit later</mark>
- **Owner:** Project owner
- **Source:** Phase 2 human-testing fixture design review, 2026-11-21
- **Related:** [plan-amend-003](../phase-2/plan-amend-003-human-fixture-tool.md); [human fixture data catalogue](../../operations/human-verification-fixtures.md)

> **New document.** This proposal is not applied to any phase yet. It records a
> delicate cross-cutting design problem so it can be reviewed and improved
> before implementation.

<mark class="revision">## Owner direction (2026-12-19)

This proposal remains **Proposed** and outside all current phases; no design
spike, package, or implementation is authorized now. If revisited later, the
accepted scope constraints are:

- **Testing only, dev/test instances only:** hard environment allowlist and
  production refusal; no session-scoped time, no training facilities, and no
  interactive future-state preview in the evaluation-time capability.
- **Instance-wide runtime-adjustable evaluation time:** one persisted shared
  timestamp read by API and worker domain predicates; adjusted through a
  CLI-only command with audit and concurrency control, with no HTTP/admin UI
  control.
- **Forward-only monotonic adjustments:** new evaluation time must be greater
  than or equal to the current value; rewinding requires resetting the
  instance/data and re-anchoring fixtures.
- **Strict clock separation:** sessions, tokens, TOTP, outbox/leases, retries,
  rate limits, retention, maintenance, backups, metrics, UUIDv7, and
  model/audit timestamps remain on real system/monotonic clocks.
- **Visibility and safety:** visible dev banner, server-authoritative
  `effective_now`, audit marking, and explicit worker/CLI semantics before
  promotion.

This direction supersedes the request-scoped evaluation clock, future-state
preview, and training-sandbox parts of this proposal for any future promotion.
Remaining future design details—shared-setting storage, API/worker refresh and
locking, whether CLI advance triggers due transitions, worker behavior, audit
marker format, UI exposure, reset procedure, and exact in-scope domain
predicates—stay open until the proposal is promoted.</mark>

## 1. Summary

The fixture tool needs time-dependent states for human testing. Duplicating a
scenario for every window and deadline would create a combinatorial set of
fixtures. A global “move the clock forward” switch is not safe because many
components depend on real or monotonic time.

This proposal separates three concerns:

1. **Domain evaluation time** — the `now` used by business rules, windows,
   deadlines, and read models.
2. **System time** — used by sessions, tokens, TOTP, outbox leases, scheduling
   leases, retention, backups, metrics, and UUIDv7.
3. **Monotonic time** — used by rate limits, worker cadence, solver durations,
   and request timing.

The recommended direction is a request-scoped evaluation clock for domain
services, with the server authoritative for time-sensitive UI state. A
read-only future-state preview comes first; an interactive training simulation
comes later, preferably in an isolated training environment.

## 2. Problem

### 2.1 Human testing

A tester needs to observe states such as:

- an issue-filing window before and after its cutoff;
- an enrolment window opening or closing;
- an eligibility decision becoming visible;
- an additional-call window opening after the ordinary submission deadline;
- a scheduling or replacement action becoming stale;
- a future deadline or next action.

Creating a separate scenario snapshot for every pair is not scalable. A single
scenario should be replayable at different evaluation times.

### 2.2 End-user training

Training users to understand the consequences of their actions requires more
than a static “closed” screen. It requires showing:

- the current state;
- the user’s action;
- time passing;
- the resulting state and notifications;
- the next available action.

That is a product capability, not only a test helper.

### 2.3 Why a global process clock is unsafe

A process-wide clock jump would affect infrastructure that expects continuous
or real time:

- sessions and tokens would expire;
- outbox leases could be reclaimed mid-send;
- scheduling leases could be recovered mid-run;
- retry and backoff delays could be skipped;
- retention, access expiry, and maintenance could run unexpectedly;
- TOTP and rate limiting could break;
- audit/outbox timestamps and history ordering could become misleading;
- the browser has its own clock and would not move with the backend.

A forward jump is not a crash in most domain logic, but it can skip intermediate
transitions or trigger terminal actions in infrastructure.

## 3. Current time sources and consumers

| Source | Used by | Jump behaviour |
|---|---|---|
| `utc_now()` | Domain services, sessions, tokens, outbox, audit defaults, retention | Moves with a fake wall clock |
| `datetime.now(ZoneInfo(...))` | Availability current-only filtering | Would not move unless separately changed |
| `time.monotonic()` | Rate limiter, worker maintenance interval, solver duration | Continuous; must stay real |
| `time.perf_counter()` | Request and maintenance timing | Continuous; must stay real |
| `time.time()` and file mtimes | Heartbeats, metrics, backups | Real operational signals |
| `time.time_ns()` | UUIDv7 generation | Real ordering; should stay real |
| Browser `Date` | Greetings, formatting, input conversion, slot grid | Independent of the backend |

Consumer classes:

| Consumer | Jump sensitivity | Allowed to see evaluation time? |
|---|---|---|
| Committee issue cutoff and `issue_window_open` | Deadline predicate; safe but skips the transition | Yes |
| Term calendar and next action | Deadline predicate | Yes |
| Eligibility and enrolment windows | Deadline predicate | Yes |
| Current academic year | Date predicate | Yes |
| Availability current-only view | Date predicate | Yes |
| Topic inactivity | Term/date predicate; can mutate topics | Yes, but only through an explicit simulation runner |
| Session and token expiry | Interval and absolute deadline; logs users out | No |
| Access expiry | Can disable accounts | No |
| Outbox availability, lease, and backoff | Interval/lease semantics | No |
| Scheduling run lease and retry attempts | Interval/lease semantics | No |
| Rate limiter | Monotonic sliding window | No |
| Worker maintenance and retention | Monotonic cadence plus destructive actions | No |
| Backups, heartbeats, metrics | Real time | No |
| TOTP verification | Library/system time | No |
| Audit/outbox/model timestamps | Ordering and history | Keep real; mark simulation separately if needed |
| Frontend local formatting and greeting | Browser time | Cosmetic; use server `effective_now` where it matters |

Most domain consumers are deadline predicates, not continuous integrators. The
infrastructure consumers are the reason a single global clock port is not safe.

## 4. Options

### A. Snapshot scenarios

Create one scenario for each before/after state.

- **Pros:** no clock refactor; safe; uses real time.
- **Cons:** combinatorial; duplicates data; does not show the transition.
- **Use:** interim probes and regression fixtures.

### B. Global process clock

Move `utc_now()` or the process clock everywhere.

- **Pros:** simple concept; one switch.
- **Cons:** unsafe for sessions, leases, outbox, retention, TOTP, rate limits,
  metrics, UUIDv7, and the browser; high blast radius.
- **Decision:** rejected.

### C. Request-scoped evaluation clock

Pass an evaluation time into domain services for one request or command.

- **Pros:** infrastructure is untouched; safe discrete jumps; one scenario can
  be evaluated at many times; testable.
- **Cons:** requires service/context refactoring; UI must use server state.
- **Use:** foundation for both testing and training.

### D. Session-scoped simulation timeline

A training session has an evaluation time and can advance it.

- **Pros:** each trainee can move at their own pace; avoids one global clock.
- **Cons:** shared data can diverge between sessions; needs isolation and a
  simulation runner; multi-user complexity.

### E. Separate training sandbox

A dedicated training environment with synthetic data and one simulation
timeline.

- **Pros:** safest; no real data or email; easier instance-wide clock; reset is
  simple.
- **Cons:** infrastructure and operations cost; not suitable for every training
  cohort without planning.
- **Recommendation:** preferred home for interactive training.

### F. Read-only future-state preview

The server computes the state at `T+n` without mutating anything.

- **Pros:** safe; no simulation runner; useful for training, support, and
  “what happens next?” explanations.
- **Cons:** cannot show a user action and its consequences interactively.
- **Recommendation:** first training capability.

### G. Browser clock control

Use Playwright or system/browser time control.

- **Pros:** makes automated UI tests consistent.
- **Cons:** not suitable for manual training; does not change backend decisions.
- **Use:** automated UI tests only.

## 5. Recommended direction

1. **Evaluation-time foundation**
   - Introduce an `EvaluationClock` port for domain services.
   - Production uses `SystemEvaluationClock`.
   - Tests and development may use a fixed/scenario clock.
   - Infrastructure keeps system and monotonic clocks.

2. **Server-authoritative UI time**
   - Time-sensitive decisions remain server-side:
     `issue_window_open`, `next_action`, appointment and committee states.
   - Responses expose `effective_now` where useful.
   - The SPA uses server state for decision UI and a simulation banner.
   - Browser time remains cosmetic.

3. **Read-only future-state preview**
   - Let a trainer or support user ask “what will this look like at `T+n`?”
   - Reuse domain services with evaluation time, without mutation.

4. **Interactive training simulation**
   - Prefer a separate training sandbox.
   - Add `advance_to(t)` and a simulation runner that applies due domain
     transitions in chronological order.
   - Do not use production outbox, leases, or real notifications.

5. **Fixture integration**
   - The fixture tool can accept `--at` and pass evaluation time once the
     platform supports it.
   - Snapshot probes remain as regression fixtures, not the primary mechanism.

## 6. Design sketch

### 6.1 Clock types

```text
EvaluationClock
  SystemEvaluationClock   -> production
  ScenarioEvaluationClock -> test/development/training

SystemClock               -> sessions, tokens, TOTP, outbox, leases, retention
MonotonicClock            -> rate limits, worker cadence, durations
```

Only domain services receive `EvaluationClock`.

### 6.2 Services in scope

Initially:

- `CommitteeService` issue cutoff and `issue_window_open`;
- `EnrolmentService` term calendar and eligibility/enrolment windows;
- `RegistrarService` current academic year, where a preview needs it;
- scheduling eligibility checks that depend on “now”.

Explicitly out of scope:

- `AuthService` sessions, tokens, lockouts, MFA;
- outbox dispatcher and email delivery;
- scheduling worker leases and retries;
- rate limiter;
- worker maintenance, access expiry, retention;
- backups, heartbeats, metrics, UUIDv7;
- model `created_at`/`updated_at` defaults.

### 6.3 Request context

A development/test-only simulation context supplies the evaluation time:

- a signed simulation cookie or protected header;
- or a server-side simulation record read per request;
- or a restart-only environment value for snapshot runs.

The API resolves `effective_now` and passes it to domain services. Auth and
infrastructure ignore it.

### 6.4 Simulation runner

`advance_to(t)` should:

1. validate `t >= current`;
2. acquire a simulation lock;
3. run due domain transitions in chronological order;
4. update read models;
5. avoid real outbox delivery, leases, and external side effects;
6. commit atomically or record per-step outcomes;
7. be idempotent on retry.

A forward jump is a state transition, not a simulation of every instant. The
runner must explicitly apply the transitions that would have occurred.

## 7. Training requirements

- Use synthetic data only.
- Prefer a separate training environment/database.
- Route notifications to a training inbox or discard them.
- Mark or isolate simulation audit/outbox rows.
- Never send real email or call external services.
- Show a persistent simulation banner with `effective_now`.
- Provide reset and replay.
- Decide whether training time is per session or per training instance.
- Keep real reports, metrics, and retention untouched.
- Provide a read-only preview before interactive mutation.

## 8. Safety and security

- Development/test/training only; hard refusal in production.
- Feature flag and explicit environment allow-list.
- Signed or server-side simulation context; not a client-controlled arbitrary
  time header in production.
- Simulation lock to prevent concurrent advances.
- Audit simulation start, advance, reset, and exit.
- No real personal data.
- No real notifications.
- Clear UI marking.

## 9. Impact and risks

| Area | Impact |
|---|---|
| Service construction | Domain services gain an evaluation clock dependency |
| Tests | Existing monkeypatches of `utc_now` can migrate to injected clocks |
| Models | Timestamp defaults stay real; history ordering must be understood |
| Workers | Must not see evaluation time |
| API | Add `effective_now` and simulation metadata where needed |
| UI | Audit local date comparisons; use server state for decisions |
| Operations | Training environment, reset, notification sink, guards |
| Multi-user | Session-scoped vs instance-wide time decision |
| Data isolation | Separate database or marked simulation rows |

The change is larger than the fixture tool. It is a platform capability and
should not be folded into plan-amend-003.

## 10. Phased plan

1. **Design spike** on one boundary (committee issue cutoff), one read model,
   and one UI screen.
2. **Evaluation-clock foundation** for the selected domain services.
3. **Server-authoritative UI state** and `effective_now`.
4. **Read-only future-state preview**.
5. **Training sandbox** and interactive `advance_to`.
6. **Fixture integration** with `--at`.
7. **Broaden** to other domains only with evidence.

## 11. Open decisions

<mark class="revision">The 2026-12-19 owner direction resolves the training/deployment/production-data and session-vs-instance questions below; remaining transition, audit/outbox, worker/CLI, and domain-scope questions stay open until promotion.</mark>

- Is training a separate deployment, a separate database, or a mode in normal
  development?
- Is simulation time per session or per instance?
- Which transitions must actually run versus merely preview?
- Do simulation audit/outbox rows go to a separate store, get marked, or get
  discarded?
- What is the production policy for training data?
- Which future-phase deadlines (submission, additional-call eligibility,
  results) are required for the first training release?

## 12. Promotion criteria

Move this proposal into a phase only when:

- the owner accepts the scope and target phase;
- the evaluation-time boundary and excluded infrastructure are fixed;
- the training environment/isolation model is chosen;
- the UI contract for `effective_now` and simulation state is agreed;
- a security and data-isolation review is complete;
- the first design spike has evidence.

## 13. Revision history

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-12-19 | Recorded owner direction: proposal remains Proposed and outside all current phases; if promoted later, scope is dev/test-only instance-wide evaluation time, CLI-only runtime adjustment, forward-only monotonic changes, no session time or training/preview, and infrastructure on real clocks. | — |
| 1 | 2026-11-21 | New pending proposal. Recorded evaluation time, discrete-jump limits, UI authority, training simulation, options, and phased design. | — |
