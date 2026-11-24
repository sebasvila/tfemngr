<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 3 | 2026-11-24 | Recorded plan-amend-006: post-scheduling replacement is executed by clerk administration with retry/reject; there is no separate replacement approval. | — |
| 2 | 2026-11-20 | Clarified scheduling read access for teacher-profile roles: a degree coordinator inherits the teacher baseline read permission and remains object-filtered; run detail stays staff-only. | — |
| 1 | 2026-11-20 | New document. P2.6 kickoff: freezes the scheduling policy, slots, rooms, blackouts, appointment states, `K`, supervisor conflicts, the CP-SAT planner port, worker execution, diagnostics, API and authorization, resource locks, notifications, image-delta measurement, and load contract. | — |

# Spec 004 — Scheduling and CP-SAT contract

- **Phase:** 2
- **Type:** Spec
- **Status:** Active
- **Opened:** 2026-11-20
- **Package:** [P2.6 Scheduling engine](plan.md#p26--scheduling-engine)
- **Owner:** Project owner
- **Related:** [Plan §2.4 scheduling and solver](plan.md#24-scheduling-and-solver-d9d10), [planning brief D9](planning-brief.md#d9-scheduling-resources-appointment-states-and-moves), [planning brief D10](planning-brief.md#d10-scheduling-solver), [architecture §9.7](../../architecture.md#97-defence-appointment-scheduling), [spec-003 committee engine](spec-003-committee-engine.md), [detail register Q-002](detail-register.md#1-open-items)

## 1. Scope and audience

This spec defines the scheduling contract:

- the code-defined scheduling policy and its parameters;
- the schedulable target set, run scope, and run triggers;
- slot, room, blackout, and appointment semantics;
- all hard scheduling constraints, including room concurrency, committee and
  supervisor conflicts, and the consecutive-service limit `K`;
- the CP-SAT planner port and deterministic objective;
- asynchronous worker execution, run lifecycle, leases, retries, and the
  no-partial-plan rule;
- provisional and firm appointment states, confirmation, moves, reschedules,
  cancellations, pinning, and history;
- run and appointment snapshots, diagnostics, registrar tasks, audit, and
  notification intents;
- resource-configuration locks that protect firm appointments;
- the API, permissions, and object-level access;
- the OR-Tools image-delta measurement and the 320-thesis annual-ceiling load
  contract.

It is an internal contract for backend implementation and tests. Clerk-console
and student-facing screens and final notification copy belong to P2.7.
Committee assignment, committee replacement, and committee fairness belong to
P2.4 and P2.5. Post-scheduling committee replacement belongs to P2.5b. The
defence act, attendance, and evaluation begin in Phase 4.

## 2. Policy version, parameters, and defaults

Scheduling policy is application code, not runtime-editable policy.

- **Policy version:** `SCHEDULING_POLICY_VERSION = "scheduling-policy-v1"`.
- There is no scheduling-policy table, policy editor, or per-term policy
  selection. The policy version and all constants are recorded on every run.
- Existing appointments and terminal runs remain valid after a release changes
  the version; new runs use the current version and record it.

Application defaults:

| Parameter | Constant | Default |
|---|---|---|
| Consecutive-service limit | `DEFAULT_CONSECUTIVE_SERVICE_LIMIT` | `3` slots |
| Solver time limit | `DEFAULT_SOLVER_TIME_LIMIT_SECONDS` | `300` seconds |
| Solver seed | `SCHEDULING_SOLVER_SEED` | `20261116` |
| Solver workers | `SCHEDULING_SOLVER_WORKERS` | `1` |
| Relative optimality gap | `SCHEDULING_RELATIVE_GAP_LIMIT` | `0.01` |
| Maximum run attempts | `SCHEDULING_MAX_ATTEMPTS` | `3` |

Effective per-call values:

- `K = call.consecutive_service_limit` when set, otherwise the policy default.
  `K >= 1` is already enforced by the call model.
- `solver_time_limit_seconds = call.solver_time_limit_seconds` when set,
  otherwise the policy default. The value is a wall-clock upper bound, not a
  minimum.
- `max_simultaneous_defences = call.max_simultaneous_defences`. Null means room
  capacities alone cap concurrency.
- Room capacity is `Room.concurrent_defences`; the default is `1`.
- The objective stage order in §7 is a policy constant.

The run snapshots the policy version, seed, solver name and version, worker
count, relative gap, effective `K`, effective time limit, call concurrency cap,
objective stage order, and maximum attempts. The persisted plan and diagnostics
are authoritative even when a wall-clock-limited solver could produce a
different plan on another run.

## 3. Inputs, targets, and run scope

A run is scoped to one `DefenceCall`; the term is derived from the call.

### 3.1 Schedulable attempts

An attempt is schedulable when its status is `ENROLLED`, `UNDER_REVIEW`, or
`APPROVED_FOR_DEFENCE`. `DEFENDED`, `EXPIRED`, `CLOSED`, and `CANCELLED`
attempts are never scheduling targets.

The target set is:

- `scope=CALL`, `trigger=MAIN`: every schedulable attempt in the call that
  either has no appointment or whose latest appointment is `PROVISIONAL`.
  Attempts whose latest appointment is `CONFIRMED` are pinned and excluded.
  Attempts whose latest appointment is `CANCELLED` are intentionally
  unscheduled and excluded. Attempts without an active committee are included
  and produce a diagnostic, so a call run cannot silently schedule a partial
  call.
- `scope=SINGLE_ATTEMPT`, `trigger=LATE_ENROLMENT`: the requested attempt,
  provided it is in the call, is schedulable, has `enrolment_source =
  LATE_ORDINARY`, belongs to an ordinary call, does not already have a
  `CONFIRMED` appointment, and has an active committee.
- `scope=SINGLE_ATTEMPT`, `trigger=ADDITIONAL_CALL`: the requested attempt,
  provided it is in the call, is schedulable, has `enrolment_source =
  ADDITIONAL`, belongs to an additional call, does not already have a
  `CONFIRMED` appointment, and has an active committee.

The call must be active and have a current slot pattern, generated slots, and
at least one active room; otherwise the request fails with
`409 SCHEDULING_CONFIGURATION`.

A public request with an invalid scope/trigger/attempt combination fails with
`422 SCHEDULING_TRIGGER_INVALID`.

A `CALL` run with no targets fails with `409 SCHEDULING_NO_TARGETS`. A
`SINGLE_ATTEMPT` run whose attempt has no active committee fails with
`409 COMMITTEE_MISSING` at request time. A single-attempt request for an
attempt outside the call is `422 SCHEDULING_TRIGGER_INVALID`; one for a
non-schedulable attempt or an attempt that already has a `CONFIRMED`
appointment is `409 SCHEDULING_NO_TARGETS`. A `CALL` run treats a missing
committee as a per-target diagnostic and commits no plan.

### 3.2 Frozen inputs

At request time, the run resolves and stores the target attempt IDs. At worker
start, the run freezes the current data for those targets and their
dependencies:

- the call, its defence period, and effective scheduling parameters;
- the current slot pattern and every generated `DefenceSlot` in the call;
- every active room, its `concurrent_defences`, and its version;
- every room blackout for the call;
- every target attempt, thesis, student, active committee, and committee member;
- every internal and external thesis supervisor link;
- every active teacher availability exclusion that applies to the call or term;
- every existing appointment for the call, and every active appointment in
  another call whose slot time overlaps the call's defence period, with state,
  slot, room, and version;
- the scheduling policy version and constants.

The run stores an `input_fingerprint` over these inputs. The worker reloads and
recomputes the fingerprint inside the commit transaction; a mismatch discards
the plan and retries under §8.5.

## 4. Slots, rooms, blackouts, and appointment shape

- The call has one current `DefenceSlotPattern`. Slots are generated by P2.1
  from the pattern and the call's defence period.
- All slots have the same size, equal to one defence act.
- A `DefenceAppointment` references exactly one `DefenceSlot` and one `Room`. It
  has no continuous start/end range, no slot set, and no station or table.
- A room may host up to `Room.concurrent_defences` active appointments in the
  same slot. A limit of `1` preserves exclusivity. Room capacity is evaluated
  by physical date and start/end time across calls, so two calls cannot
  double-book the same room at the same time.
- The optional call cap applies across all rooms: no slot may contain more than
  `max_simultaneous_defences` active appointments when the cap is set. The cap
  is call-scoped.
- A room blackout removes that room from one slot. It is slot-based; there is no
  continuous-time blackout.
- An inactive room or a room without a current row is never used.
- Provisional and confirmed appointments both occupy resources for planning;
  only confirmed appointments are pinned as fixed inputs.
- Cancelled and superseded appointments occupy no resources but remain in
  history.

### 4.1 Resource-configuration locks

Firm appointments are protected from configuration edits that would invalidate
them:

- A slot pattern cannot be created, replaced, or regenerated when any
  appointment exists for the call, or when a scheduling run for the call is
  `PENDING` or `RUNNING`. The attempt fails with `409 SLOT_PATTERN_LOCKED`.
  This preserves slot history; a future pattern-versioning change is a separate
  additive amendment.
- A room blackout cannot be created for a room/slot pair with a `CONFIRMED`
  appointment. The attempt fails with `409 BLACKOUT_CONFLICTS_CONFIRMED`.
  Blackouts over provisional appointments are allowed; confirmation then fails
  revalidation until the appointment is moved.
- Reducing `Room.concurrent_defences` below the number of confirmed
  appointments in any slot fails with `409 ROOM_CAPACITY_CONFLICTS_CONFIRMED`.
- Deactivating a room with any confirmed appointment fails with
  `409 ROOM_IN_USE`.
- Changing a call's defence period fails with `409 CALL_SCHEDULING_LOCKED`
  when any appointment exists for the call or a run is `PENDING` or `RUNNING`;
  the generated slots cannot be regenerated after history exists. Changing
  `consecutive_service_limit` or `max_simultaneous_defences` fails with the
  same code while the call has a confirmed appointment. The solver time limit
  may still change.
- Appointment confirmation, move, reschedule, and cancellation fail with
  `409 SCHEDULING_RUN_IN_PROGRESS` while a run for the call is `PENDING` or
  `RUNNING`. This prevents a manual edit racing a solver snapshot.

Other configuration changes are allowed. If they occur while a run is pending
or running, the fingerprint check replans or rejects the run under §8.5.

## 5. Hard constraints

Hard constraints are never relaxed silently. A complete plan satisfies all of
them for every target.

| Rule | Contract |
|---|---|
| Complete assignment | Every target has exactly one provisional appointment after a successful run. |
| Call slot | The appointment slot exists, belongs to the same call, and matches the run's slot snapshot. |
| Room | The room exists, is active, and has at least one capacity unit in the slot. |
| Blackout | No appointment uses a room/slot pair covered by a blackout. |
| Room capacity | In every room and physical date/start/end time, active appointments across all calls do not exceed `Room.concurrent_defences`. |
| Call concurrency | In every slot, active appointments do not exceed `max_simultaneous_defences` when set; the cap is call-scoped. |
| Committee conflict | A committee member is in at most one active appointment at the same physical date and overlapping start/end time, across all calls. |
| Supervisor conflict | An internal supervisor of a thesis is in at most one active appointment at the same physical date and overlapping start/end time, whether as a committee member or as a supervisor of another thesis, across all calls. |
| Consecutive service | No committee member exceeds `K` consecutive slots on one date; §6. |
| Active committee | Every target has exactly one active committee with its three required roles and distinct teachers. |
| Committee validity | Every member is active, still has a non-zero availability capacity factor for the call, and still satisfies the committee hard rules. |
| Pinned appointments | `CONFIRMED` appointments are fixed inputs and are never moved by a scheduling run. |
| No duplicate active appointment | An attempt has at most one `PROVISIONAL` or `CONFIRMED` appointment. |
| Distinct target | One attempt appears at most once in a target set. |

External supervisors have no teacher identity and cannot be conflict-checked by
the application. They still receive the confirmed-appointment notification. An
external supervisor is never used as a committee member or as a conflict key.

A target that is no longer schedulable, or no longer belongs to the call,
produces a `TARGET_NOT_SCHEDULABLE` diagnostic. A target whose committee
contains a teacher with a zero availability factor for the call produces a
`TEACHER_UNAVAILABLE` diagnostic. A target with a missing or incomplete active
committee produces a `COMMITTEE_MISSING` diagnostic. A target whose committee
no longer satisfies the committee hard rules produces a `COMMITTEE_INVALID`
diagnostic. Other blocked targets receive the most specific diagnostic code
available; when the whole model is infeasible without a single attributable
cause, every unscheduled target receives `SCHEDULING_INFEASIBLE` with
`RESOURCE_CONFLICT`.

## 6. Consecutive-service limit `K`

- `K` applies to committee members only. Supervisors are constrained by the
  conflict rule, not by `K`.
- Consecutive slots are adjacent generated slots on the same defence date.
  A date boundary resets the count, and a slot in which the member has no
  appointment resets the count.
- A confirmed appointment counts toward `K` and is fixed.
- A provisional appointment counts toward `K` while it exists and is replanned
  by a later run.
- In the model, for every committee member and every same-date window of `K+1`
  adjacent slots, the number of that member's appointments in the window is at
  most `K`.
- If fixed confirmed appointments already violate `K`, the run is
  `INFEASIBLE` with `CONSECUTIVE_LIMIT_FIXED`. Existing confirmed appointments
  are not invalidated retroactively; the call configuration lock in §4.1
  prevents a silent `K` reduction.
- `K` is per call. The committee service fairness window and the committee
  policy version are unrelated to `K`.

## 7. Objective and planner port

### 7.1 Objective

For a complete plan, the objective is lexicographic in this order:

1. minimize the number of movable provisional appointments whose slot or room
   changes; a change of either field counts once;
2. minimize the number of distinct rooms with at least one appointment;
3. minimize unnecessary gaps, defined as, for every room and date, the number
   of empty slots between the first and last appointment in that room/date;
   empty room-days contribute nothing;
4. prefer earlier slots by minimizing the sum of the chronological slot index
   over all appointments;
5. break remaining ties deterministically with the stable tuple of target
   ordinal, slot ordinal, and room ordinal.

Pinned confirmed appointments are constants in all five stages. New targets
have no change penalty. The plan is serialized in stable target order.

- The objective stage order is a policy constant. The reference implementation
  optimizes the stages sequentially under one shared wall-clock budget:
  solve stage 1, constrain its objective to the best value found, then solve
  stage 2, and so on, using the previous plan as a hint. If the budget expires
  during a stage, the best complete plan from the last completed stage is
  retained. If no complete plan exists, the run is `UNKNOWN`.
- A single weighted objective is allowed only when the weights are proven not to
  trade a lower stage for a higher one at the 320-thesis annual ceiling. The
  chosen form and weights are persisted in `parameters_json`.

### 7.2 Planner port

The domain service depends on a pure planner port:

```text
SchedulingPlanner.plan(SchedulingPlanRequest) -> SchedulingPlanResult
```

The request contains:

- the policy version and effective parameters;
- every target with thesis, attempt, committee, member teacher IDs, and
  internal supervisor teacher IDs;
- every slot with a stable ordinal, date, start, and end;
- every active room with capacity and a stable ordinal;
- the blackout set;
- fixed confirmed appointments, movable provisional appointments, and active
  appointments in overlapping calls;
- zero-capacity teacher exclusions.

The result contains one assignment or one diagnostic per target, the solver
status, objective value, solver name/version, seed, time limit, and solve
duration. The planner does not open database sessions, write audit records,
create tasks, or send notifications.

The only Phase 2 implementation is OR-Tools CP-SAT. There is no fallback
solver. A missing or unusable OR-Tools installation is a deployment failure,
not an `UNKNOWN` result and not a reason to commit a partial plan.

## 8. Run lifecycle and worker execution

### 8.1 Status

`SchedulingRun.status` is one of:

| Status | Meaning |
|---|---|
| `PENDING` | Persisted and waiting for a worker claim. |
| `RUNNING` | Claimed by a worker and inside its lease. |
| `COMPLETED` | A complete plan is persisted; solver status is `OPTIMAL` or `FEASIBLE`. |
| `INFEASIBLE` | CP-SAT proved that no complete plan exists; no appointments were committed. |
| `UNKNOWN` | The time limit expired without a feasible complete plan; no appointments were committed. |
| `FAILED` | An unexpected failure, invalid model, stale snapshot after retries, or missing solver; no appointments were committed. |

`solver_status` is `OPTIMAL`, `FEASIBLE`, `INFEASIBLE`, or `UNKNOWN`, and is
null only while `PENDING`/`RUNNING` or after an unexpected `FAILED`. A
`COMPLETED` run has `assigned_count = target_count` and `diagnostic_count = 0`.
Terminal runs and their snapshots are immutable.

### 8.2 Request and claim

- `POST /defence-calls/{call_id}/scheduling-runs` writes a `PENDING` run and an
  audit event in one transaction, then returns `202 Accepted`.
- At most one `PENDING` or `RUNNING` run may exist per call. The database
  enforces this with a partial unique index. A second request fails with
  `409 SCHEDULING_RUN_IN_PROGRESS`.
- The worker claims a `PENDING` run atomically, sets `RUNNING`, `claimed_by`,
  `started_at`, and a lease. The claim itself does not increment `attempts`;
  `attempts` counts failed or abandoned executions under §8.3 and §8.5.
- Scheduling execution is serialized per deployment. A worker must hold the
  database scheduling lock before claiming a run. This prevents two calls from
  planning against the same room or teacher time simultaneously. PostgreSQL
  uses a session advisory lock; SQLite relies on its single-writer transaction.
  A worker that cannot acquire the lock leaves runs `PENDING` for the next
  iteration.
- The lease is `effective_solver_time_limit + 120` seconds.
- On PostgreSQL the claim uses `FOR UPDATE SKIP LOCKED`; on SQLite it uses an
  immediate transaction and a conditional update. Both produce one winner.

### 8.3 Execution

- The worker loads the frozen inputs, computes the fingerprint, and runs the
  solver outside a database write transaction.
- The worker touches its heartbeat before, during, and after a solve. During a
  long solve a watchdog updates the heartbeat at least every 10 seconds so the
  existing 45-second container health check remains green.
- A graceful shutdown stops the current search within 5 seconds, discards any
  uncommitted plan, and returns the run to `PENDING` without counting the stop
  as a failed attempt. A hard kill is recovered by lease expiry.
- Expired `RUNNING` leases increment `attempts` and return to `PENDING` while
  `attempts < SCHEDULING_MAX_ATTEMPTS`; otherwise the run becomes `FAILED` with
  `LEASE_EXPIRED`.
- A solver result is validated against the frozen inputs before persistence.
  An invalid assignment or a model-invalid result is `FAILED` immediately; no
  appointment is written. An unexpected execution exception increments
  `attempts`, clears the claim, and returns the run to `PENDING` while
  `attempts < SCHEDULING_MAX_ATTEMPTS`; otherwise the run is `FAILED`.
- On `INFEASIBLE` or `UNKNOWN`, the run stores diagnostics, creates the
  reconciliation task, and commits no appointment.
- `FAILED` stores a sanitized error code and message. It creates no plan and,
  for a deployment-level solver failure, no clerk task.

### 8.4 Commit

The following commit in one transaction, or none of it:

- the terminal run status and solver metadata;
- `plan_snapshot_json`, diagnostics, counts, and `input_fingerprint`;
- every new provisional appointment;
- supersession of every changed provisional appointment;
- the registrar reconciliation task and items for `INFEASIBLE`/`UNKNOWN`;
- audit events.

The commit verifies that the run is still `RUNNING`, still claimed by this
worker, and still inside its lease. Otherwise the worker discards the plan and
writes nothing. Existing provisional appointments that the plan preserves are
not rewritten. Existing confirmed appointments are never rewritten. On any
failure, all previous provisional appointments remain exactly as they were.

### 8.5 Stale snapshots

`input_fingerprint` is a SHA-256 over stable JSON containing:

- the call version and effective scheduling parameters;
- the slot pattern version and sorted slot IDs, dates, and times;
- every room ID, version, status, and capacity;
- every blackout room/slot pair;
- every target attempt version and status;
- every active committee ID, version, member teacher ID, and role;
- every supervisor teacher ID per thesis;
- active availability exclusions that apply to the call;
- every existing appointment for the call, and every active appointment in
  another call that overlaps the call's period, with ID, version, state, slot,
  room, and physical date/time;
- the policy version and constants.

Inside the commit transaction the worker recomputes the fingerprint. If it
differs, the plan is discarded, `attempts` is incremented, and the run returns
to `PENDING` for an immediate retry. After `SCHEDULING_MAX_ATTEMPTS`, the run
becomes `FAILED` with `SNAPSHOT_STALE`. A stale plan is never partially
committed.

Confirmation and manual appointment operations always revalidate against
current rows, not the run snapshot; §9.4 and §13.

### 8.6 Idempotency and recovery

- A repeated `CALL` run after every attempt is confirmed fails with
  `409 SCHEDULING_NO_TARGETS`; it does not create an empty run. A repeated
  `SINGLE_ATTEMPT` run for an attempt that already has a `CONFIRMED`
  appointment fails with the same code.
- A successful run never changes a confirmed appointment.
- A failed or infeasible run changes no appointment.
- There is no public retry endpoint. The worker lease and attempt counter
  recover transient failures. A `FAILED` run is superseded by a new run after
  the operator fixes the cause.
- `SUPERUSER` recovery is the audited ability to trigger a new run after
  inspecting the failed run; it is not an override of scheduling constraints.

## 9. Appointment states and operations

### 9.1 States

`DefenceAppointment.state` is one of:

| State | Meaning |
|---|---|
| `PROVISIONAL` | A planning record produced by a run or a provisional move. It occupies resources for planning but is not a firm defence date. |
| `CONFIRMED` | A firm appointment. It is pinned against later runs and is visible to its student, committee, and supervisors. |
| `CANCELLED` | No replacement. The slot and room are released. A reason is stored. |
| `SUPERSEDED` | Replaced by a later appointment, move, reschedule, or committee replacement. History is preserved through `superseded_by_id`. |

Unknown state values fail closed. A row with an unknown state is never treated
as provisional or confirmed.

Allowed transitions:

| From | To | Operation |
|---|---|---|
| `PROVISIONAL` | `CONFIRMED` | Individual or bulk confirmation |
| `PROVISIONAL` | `SUPERSEDED` | Provisional move or a later run's changed plan |
| `PROVISIONAL` | `CANCELLED` | Provisional cancellation |
| `CONFIRMED` | `SUPERSEDED` | Confirmed reschedule or P2.5b committee replacement |
| `CONFIRMED` | `CANCELLED` | Confirmed cancellation |
| `CANCELLED`, `SUPERSEDED` | — | Terminal |

### 9.2 Confirmation

- `POST /defence-appointments/{appointment_id}/confirm` confirms one
  provisional appointment. `CLERK_PLAIN`, `CLERK_ADMIN`, and `SUPERUSER` may
  perform it.
- `POST /scheduling-runs/{run_id}/confirm` bulk-confirms every appointment that
  is recorded as the current appointment in that run's `plan_snapshot_json`,
  is still `PROVISIONAL`, and is still the active appointment for its attempt.
  A preserved appointment from an earlier run is included by its recorded ID.
  `CLERK_ADMIN` and `SUPERUSER` may perform it; `CLERK_PLAIN` may not.
- A bulk confirmation is atomic. If any appointment fails revalidation, no
  appointment is confirmed and the response is `409 APPOINTMENT_STALE` with the
  first failing appointment ID and blocking codes.
- Confirmation sets `state=CONFIRMED`, `pinned=true`, `confirmed_by_user_id`,
  and `confirmed_at`, and records audit and notification intents in the same
  transaction.
- A run must be `COMPLETED` before its bulk confirmation. Confirming a run in
  any other terminal status fails with `409 SCHEDULING_RUN_NOT_COMPLETED`. If
  the run's plan has no remaining `PROVISIONAL` appointment, bulk confirmation
  fails with `409 APPOINTMENT_NOT_PROVISIONAL`.
- Confirming an appointment outside `PROVISIONAL` fails with
  `409 APPOINTMENT_NOT_PROVISIONAL`.
- A provisional appointment is never presented as a confirmed defence date to
  its student, committee, or supervisors.

### 9.3 Provisional move

- `POST /defence-appointments/{appointment_id}/move` changes the slot of a
  provisional appointment.
- The request carries `version`, `slot_id`, and an optional reason.
- `SCHEDULING_MOVE` is granted to `CLERK_PLAIN`, `CLERK_ADMIN`, and
  `SUPERUSER`.
- The operation creates a successor `PROVISIONAL` appointment, marks the old
  row `SUPERSEDED`, and sets `superseded_by_id`. It does not notify the student,
  committee, or supervisors.
- It revalidates every constraint in §5 against all active appointments,
  excluding the old row. A conflict fails with
  `409 APPOINTMENT_CONSTRAINT_VIOLATED` and blocking codes.
- The service keeps the current room when it remains valid for the new slot;
  otherwise it selects the active room with the fewest active appointments in
  the target slot, breaking ties by stable room code and then room ID. If no
  room is valid, the operation fails with blocking code `NO_ROOM_SLOT`.
- Moving a `CONFIRMED` appointment is rejected; use reschedule.

### 9.4 Confirmed reschedule

- `POST /defence-appointments/{appointment_id}/reschedule` changes the slot of
  a confirmed appointment.
- The request carries `version`, `slot_id`, and a mandatory reason.
- `SCHEDULING_RESCHEDULE` is granted to `CLERK_ADMIN` and `SUPERUSER` only.
- The operation creates a successor `CONFIRMED` appointment with
  `pinned=true`, `confirmed_by_user_id`, and `confirmed_at`, marks the old row
  `SUPERSEDED`, and preserves the old slot and room in history.
- It revalidates every constraint in §5 against all active appointments,
  excluding the old row. Room selection follows the same rule as §9.3.
- It records audit and queues the reschedule notification set. The student,
  committee, internal supervisors, and external supervisors are notified.
- Rescheduling a provisional appointment is rejected; use move.

### 9.5 Cancellation

- `POST /defence-appointments/{appointment_id}/cancel` cancels a provisional or
  confirmed appointment. The request carries `version` and a mandatory reason.
- Cancelling a provisional appointment requires `SCHEDULING_MOVE`; cancelling a
  confirmed appointment requires `SCHEDULING_RESCHEDULE`.
- The row becomes `CANCELLED`. It remains in history and releases its slot and
  room. No successor is created.
- Confirmed cancellation records audit and queues the cancellation notification
  set. Provisional cancellation records audit only.
- Cancelling a terminal appointment fails with `409 APPOINTMENT_TERMINAL`.

### 9.6 Confirmation revalidation

Confirmation of one appointment counts `CONFIRMED` appointments plus that
appointment. Bulk confirmation counts `CONFIRMED` appointments plus every
appointment in the batch. Other provisional appointments are planning records
and do not block confirmation; a later confirmation of a conflicting provisional
appointment fails until it is moved.

Revalidation checks:

- the appointment is still `PROVISIONAL` and its version matches;
- the attempt is still schedulable and in the call;
- the committee is still active and complete, with active teachers and non-zero
  availability factors for the call;
- the slot still exists in the call and matches the recorded date and time;
- the room still exists and is active;
- no blackout covers the room/slot pair, and no active appointment in another
  call uses the same room at the same physical date/time;
- room capacity and the call concurrency cap are not exceeded;
- no committee member or internal supervisor has another active appointment at
  the same physical date and overlapping time in any call;
- `K` is not exceeded;
- no other active appointment for the attempt exists.

A failure returns `409 APPOINTMENT_STALE` with a diagnostic code list and
commits nothing.

### 9.7 History and P2.5b boundary

- Every move, reschedule, and committee replacement preserves the old
  appointment row and links it through `superseded_by_id`.
- The `source` field is `SCHEDULING_RUN`, `MANUAL_MOVE`, `MANUAL_RESCHEDULE`, or
  `REPLACEMENT`.
- P2.5b owns the post-scheduling replacement transaction. It may create a
  `REPLACEMENT` successor, keep the same slot and room for a fixed replacement,
  and link `CommitteeReplacement` to the old and new appointments. P2.6 exposes
  the appointment model, revalidation rules, and history needed for that flow;
  it does not implement committee replacement.
- While an active `PROVISIONAL` or `CONFIRMED` appointment exists, the
  pre-scheduling P2.5a replacement creation or retry is rejected with
  `409 COMMITTEE_REPLACEMENT_REQUIRES_POST_SCHEDULING`. It must not orphan an
  appointment or supersede a committee without the post-scheduling path. P2.5b
  owns that path.

## 10. Data model and snapshots

### 10.1 `SchedulingRun`

One row per run. Key fields:

- identity and scope: `id`, `call_id`, `term_id`, `scope`, `trigger`;
- lifecycle: `status`, `solver_status`, `requested_by_user_id`, `created_at`,
  `started_at`, `completed_at`;
- worker control: `claimed_by`, `lease_expires_at`, `available_at`, `attempts`,
  `max_attempts`, `error_code`, `error_message`;
- policy and parameters: `policy_version`, `parameters_json`;
- targets: `targets_json` (attempt and thesis IDs resolved at request);
- snapshots: `slot_snapshot_json`, `room_snapshot_json`,
  `blackout_snapshot_json`, `availability_snapshot_json`,
  `fixed_appointments_snapshot_json`, `plan_snapshot_json`;
- results: `diagnostics_json`, `target_count`, `assigned_count`,
  `created_count`, `changed_count`, `diagnostic_count`, `objective_value`;
  `created_count` counts new provisional rows, `changed_count` counts existing
  provisional rows the plan moved, and `assigned_count` equals `target_count`
  on a completed run;
- reproducibility: `input_fingerprint`;
- concurrency: `version`.

Indexes cover `call_id`, `term_id`, `status`, `created_at`, and the partial
unique `call_id` where `status IN ('PENDING', 'RUNNING')`.

### 10.2 `DefenceAppointment`

One row per appointment or history entry. Key fields:

- identity and links: `id`, `attempt_id`, `committee_id`, `call_id`, `slot_id`,
  `room_id`, `run_id`, `superseded_by_id`;
- lifecycle: `state`, `source`, `pinned`, `confirmed_by_user_id`,
  `confirmed_at`, `cancelled_by_user_id`, `cancelled_at`, `cancel_reason`;
- concurrency: `version`, `created_at`, `updated_at`.

Foreign keys to attempts, committees, slots, and rooms use `RESTRICT` so
history cannot be deleted. A partial unique index on `attempt_id` where
`state IN ('PROVISIONAL', 'CONFIRMED')` enforces at most one active appointment
per attempt. `run_id` is null for manual successors and replacement successors.

### 10.3 Snapshots

| Snapshot | Contents |
|---|---|
| `targets_json` | Target attempt and thesis IDs resolved at request; the student is derived from the attempt. |
| `slot_snapshot_json` | Pattern ID/version, and every slot ID, date, start, end, and stable ordinal. |
| `room_snapshot_json` | Room ID, code, name, capacity, status, version, and stable ordinal. |
| `blackout_snapshot_json` | Room ID, slot ID, and reason. |
| `availability_snapshot_json` | Teacher ID, exclusion ID, term ID, call ID, and capacity factor. |
| `fixed_appointments_snapshot_json` | Confirmed appointments in the call, plus active appointments in overlapping calls, with ID, attempt, committee, slot, room, and version. |
| `plan_snapshot_json` | Target attempt, thesis, committee, appointment, slot, room, previous appointment, and changed flag. |
| `diagnostics_json` | Diagnostic code, attempt, thesis, message, and blocking rules. |

Snapshots contain IDs and scheduling facts only. They never contain private
availability notes, teacher comments, or unrelated personal data.

### 10.4 Immutability

A terminal run's status, snapshots, diagnostics, and solver metadata are not
edited. Appointment history rows are not deleted. Corrections create new
appointments and preserve old rows.

## 11. API and authorization

All endpoints are under `/api/v1`. Mutations use the existing CSRF, origin,
no-store, optimistic-version, audit, and problem-detail conventions.

| Method and path | Permission | Behaviour |
|---|---|---|
| `POST /defence-calls/{call_id}/scheduling-runs` | `SCHEDULING_RUN` | Validate scope/trigger/targets and create a `PENDING` run; `202` with the run. |
| `GET /scheduling-runs/{run_id}` | `SCHEDULING_READ` | Staff-only run detail with status, snapshots summary, counts, diagnostics, and appointments. |
| `POST /scheduling-runs/{run_id}/confirm` | `SCHEDULING_CONFIRM` | Bulk-confirm the run's provisional appointments atomically. |
| `GET /defence-calls/{call_id}/appointments` | `SCHEDULING_READ` | Read the call schedule; teacher and student results are object-filtered and confirmed-only. |
| `POST /defence-appointments/{appointment_id}/confirm` | `SCHEDULING_CONFIRM` | Confirm one provisional appointment. |
| `POST /defence-appointments/{appointment_id}/move` | `SCHEDULING_MOVE` | Move a provisional appointment to a slot. |
| `POST /defence-appointments/{appointment_id}/reschedule` | `SCHEDULING_RESCHEDULE` | Reschedule a confirmed appointment to a slot with a reason. |
| `POST /defence-appointments/{appointment_id}/cancel` | `SCHEDULING_MOVE` or `SCHEDULING_RESCHEDULE` | Cancel a provisional or confirmed appointment with a reason. |

Request bodies:

```json
{"scope": "CALL", "trigger": "MAIN"}
```

```json
{"scope": "SINGLE_ATTEMPT", "trigger": "LATE_ENROLMENT", "attempt_id": "..."}
```

```json
{"version": 1, "slot_id": "...", "reason": "..."}
```

Confirmation and cancellation use `{"version": 1}`, and cancellation adds a
mandatory `reason`. Move and reschedule take a single `slot_id`; the service
selects the room under §9.3.

Run detail exposes `SchedulingRunRead`, `SchedulingDiagnosticRead`, and
appointment summaries with `attempt_id`, `thesis_id`, `student_id`,
`committee_id`, `slot_id`, slot date/time, `room_id`, room code/name, `state`,
`pinned`, `source`, `run_id`, confirmation/cancellation fields,
`superseded_by_id`, and `version`. It returns the appointment rows recorded in
the run's `plan_snapshot_json`, with their current state; a later run does not
rewrite an earlier run's detail. The run detail includes `target_count`,
`assigned_count`, `created_count`, `changed_count`, `diagnostic_count`, and,
for a failed run, the sanitized `error_code` and `error_message`.

The appointment list accepts `slot_date`, `state`, `room_id`, `limit`, and
`offset`. Without a `state` filter, staff receive active appointments
(`PROVISIONAL` and `CONFIRMED`). With a filter, staff may select any state.
Teacher and student requests always return only `CONFIRMED` appointments,
regardless of the requested state filter.

Errors:

- `404` for a missing call, attempt, run, or appointment;
- `403` for a missing permission or a failed object-level check;
- `409 SCHEDULING_RUN_IN_PROGRESS` when a call already has a pending or running
  run, or when an appointment mutation races one;
- `409 SCHEDULING_NO_TARGETS` for a call run with no schedulable target;
- `409 SCHEDULING_CONFIGURATION` when the call is not active, has no current
  slot pattern or slots, has no active room, or has no usable slot/room pair;
- `409 COMMITTEE_MISSING` for a single-attempt run without an active committee;
- `409 SLOT_PATTERN_LOCKED`, `BLACKOUT_CONFLICTS_CONFIRMED`,
  `ROOM_CAPACITY_CONFLICTS_CONFIRMED`, `ROOM_IN_USE`, or
  `CALL_SCHEDULING_LOCKED` for the resource locks in §4.1;
- `409 SCHEDULING_RUN_NOT_COMPLETED` for bulk confirmation of a run that is not
  `COMPLETED`;
- `409 APPOINTMENT_NOT_PROVISIONAL`, `APPOINTMENT_NOT_CONFIRMED`, or
  `APPOINTMENT_TERMINAL` for invalid state transitions;
- `409 APPOINTMENT_STALE` or `APPOINTMENT_CONSTRAINT_VIOLATED` for a failed
  revalidation, with a diagnostic code list;
- `422 SCHEDULING_TRIGGER_INVALID` for an invalid scope/trigger/attempt
  combination.

Permissions by role:

| Permission | Roles |
|---|---|
| `SCHEDULING_READ` | `CLERK_PLAIN`, `CLERK_ADMIN`, `VICEDEAN`, `SUPERUSER`, `TEACHER`, `STUDENT` |
| `SCHEDULING_RUN` | `CLERK_PLAIN`, `CLERK_ADMIN`, `SUPERUSER` |
| `SCHEDULING_CONFIRM` | `CLERK_PLAIN`, `CLERK_ADMIN`, `SUPERUSER` |
| `SCHEDULING_MOVE` | `CLERK_PLAIN`, `CLERK_ADMIN`, `SUPERUSER` |
| `SCHEDULING_RESCHEDULE` | `CLERK_ADMIN`, `SUPERUSER` |

`VICEDEAN` has read-only oversight. <mark class="revision">A
`DEGREE_COORDINATOR` carries the `TEACHER` profile baseline and therefore
inherits the teacher read permission; the access is object-filtered and never
grants staff-wide run detail or any mutation.</mark> `SUPERUSER` is the audited
override role, but it still cannot relax a hard constraint or commit a partial
plan.

Object-level access:

- clerks, vice-dean, and superuser read every run and appointment;
- a teacher reads only confirmed appointments where they are a committee member
  or an internal supervisor of the thesis;
- a student reads only confirmed appointments on their own attempt;
- teacher and student responses never expose provisional, cancelled, or
  superseded appointments, run diagnostics, private availability data, or other
  students' records;
- run detail is staff-only. A teacher or student with `SCHEDULING_READ` receives
  `403` on the run endpoint.

## 12. Diagnostics, registrar task, notifications, and audit

### 12.1 Diagnostics

Diagnostic codes include:

| Code | Meaning |
|---|---|
| `COMMITTEE_MISSING` | The target has no active committee, or the committee is incomplete. |
| `COMMITTEE_INVALID` | The active committee no longer satisfies the committee hard rules. |
| `TARGET_NOT_SCHEDULABLE` | The target attempt is no longer schedulable or no longer belongs to the call. |
| `TEACHER_UNAVAILABLE` | A committee member is inactive or has a zero availability factor for the call. |
| `NO_SLOT` | The call has no current generated slots. |
| `NO_ROOM` | The call has no active room. |
| `NO_ROOM_SLOT` | No slot/room pair is usable after blackouts and capacities. |
| `ROOM_CAPACITY` | Room capacity cannot accommodate the target set. |
| `CALL_CAPACITY` | The call concurrency cap cannot accommodate the target set. |
| `COMMITTEE_CONFLICT` | Committee members cannot be placed without overlap. |
| `SUPERVISOR_CONFLICT` | Internal supervisors cannot attend without overlap. |
| `CONSECUTIVE_LIMIT` | `K` cannot be satisfied. |
| `CONSECUTIVE_LIMIT_FIXED` | Existing confirmed appointments already exceed `K`. |
| `RESOURCE_CONFLICT` | The complete model is infeasible without a single attributable cause. |
| `SCHEDULING_INFEASIBLE` | The run is infeasible. |
| `SOLVER_UNKNOWN` | The time limit expired without a complete plan. |
| `SOLVER_UNAVAILABLE` | OR-Tools is missing or unusable. |
| `MODEL_INVALID` | CP-SAT rejected the model; a deployment or implementation failure. |
| `SNAPSHOT_STALE` | The inputs changed on every retry. |
| `LEASE_EXPIRED` | The worker lease expired after the maximum attempts. |

Diagnostic messages are human-readable and list blocking rule codes. They never
include private availability notes or unrelated teacher data.

### 12.2 Registrar task

An `INFEASIBLE` or `UNKNOWN` run creates one reconciliation task:

- task type `RECONCILIATION`; dedupe key `scheduling-run:{run_id}`;
- one `RegistrarTaskItem` per target diagnostic, type `RECONCILIATION`, status
  `PENDING`, external reference
  `scheduling-run:{run_id}:attempt:{attempt_id}`;
- item links to the thesis, student, term, and call;
- task and items commit in the same transaction as the terminal run status;
- the task is visible under the existing registrar task permissions.

An unexpected `FAILED` run does not create a clerk task when the cause is a
deployment failure (`SOLVER_UNAVAILABLE` or a model-invalid result). A failure
after the maximum attempts with `SNAPSHOT_STALE` or `LEASE_EXPIRED`, or an
unexpected execution failure that exhausts attempts, creates a reconciliation
task so an operator can inspect the cause.

### 12.3 Notifications

Confirming an appointment queues one outbox intent per recipient in the same
transaction:

- the student on the thesis;
- every committee member;
- every internal supervisor;
- every external supervisor.

Rescheduling a confirmed appointment queues the same set with the reschedule
template. Cancelling a confirmed appointment queues the same set with the
cancellation template. Provisional moves and cancellations queue no
notification. The confirming, rescheduling, or cancelling actor is excluded from
the recipient set by the existing actor-silent notification helper.

Frozen template keys and versions:

- `defence-appointment-confirmed`, version `1`;
- `defence-appointment-rescheduled`, version `1`;
- `defence-appointment-cancelled`, version `1`.

Variables: `thesis_title`, `call_name`, `defence_date`, `start_time`,
`end_time`, `room_name`, and, for reschedule and cancellation,
`previous_defence_date`, `previous_start_time`, and `previous_room_name`.
P2.7 owns the final Catalan and English copy; P2.6 freezes the keys, versions,
variables, trigger points, and recipient set.

Dedupe keys include the appointment and recipient, for example
`defence-appointment-confirmed:{appointment_id}:{person_id}`. Retries cannot
send a duplicate.

### 12.4 Audit

The transaction records at least:

- `scheduling.run.requested`;
- `scheduling.run.claimed`;
- `scheduling.run.completed` with status, solver status, counts, and duration;
- `scheduling.run.failed` with a sanitized error code;
- `scheduling.diagnostics.created` when a reconciliation task is created;
- `defence.appointment.created` per new provisional appointment;
- `defence.appointment.moved` with old and new slot/room;
- `defence.appointment.confirmed` per individual or bulk confirmation;
- `defence.appointment.rescheduled` with old and new slot/room and reason;
- `defence.appointment.cancelled` with reason.

Audit payloads contain identifiers, slot/room facts, counts, and reasons. They
never contain private availability notes.

## 13. Stale data and confirmation revalidation

The run snapshot explains the plan; current rows decide whether it may become
firm.

- A run plans against the rows it loaded and commits only after the fingerprint
  check.
- Confirmation revalidates every constraint in §9.6 against current rows.
- A room, slot, blackout, committee, teacher, availability, or call change that
  invalidates a provisional appointment makes confirmation fail with
  `APPOINTMENT_STALE`. It does not silently move the appointment.
- A change that does not invalidate the appointment, such as a room name or an
  unrelated thesis, does not block confirmation.
- A manual move, reschedule, or cancellation revalidates against all active
  appointments, so the persisted provisional plan stays conflict-free.
- A confirmed appointment is never retroactively changed by a later run. It can
  only be rescheduled or cancelled through the privileged operations in §9.

## 14. Image delta and load

### 14.1 OR-Tools image delta

P2.6 measures the compressed image increase caused by OR-Tools:

1. build the API/worker image at the pre-P2.6 baseline;
2. build the same image with the OR-Tools dependency at P2.6 head;
3. measure both with `docker save <image> | gzip -9 | wc -c`;
4. record both sizes and the delta in the P2.6 close-out evidence.

A compressed delta above `400 MB` is a stop-and-review trigger, not an
automatic failure. The review decides whether to accept the increase, split the
worker image, or amend the plan. A missing OR-Tools installation remains a
deployment failure regardless of image size.

### 14.2 Load contract

The P2.6 load benchmark uses the annual ceiling of 320 theses, expressed as the
existing 224-target peak term:

- 224 schedulable targets in one call;
- 60 active teachers and valid committees from the peak-call scenario;
- generated slots covering the defence period;
- multiple rooms with realistic capacities and at least one multi-defence room;
- default `K`, a realistic call concurrency cap, and the production solver
  parameters.

The benchmark runs the pure planner and the authenticated API path on SQLite
and, when configured, PostgreSQL, as the committee benchmark does. It asserts a
complete plan for all 224 targets, no diagnostics, and a total solve within the
effective solver time limit. A run above `300` seconds is a load-test failure; a
run above `2 GiB` peak RSS is a stop-and-review trigger. Tune the model or amend
the plan rather than committing a partial plan. Elapsed time, solver status,
objective value, and peak RSS are recorded in CI output.

## 15. Contract verification

The contract is verified by tests for:

1. the policy version and constants are code-defined and stored on every run;
2. effective `K`, time limit, concurrency cap, seed, gap, and objective stage
   order honour call overrides and policy defaults;
3. target selection for `CALL`, `LATE_ENROLMENT`, and `ADDITIONAL_CALL`, and
   rejection of invalid scope/trigger/source combinations;
4. a complete plan assigns exactly one slot and one room to every target;
5. room concurrency `1` and `N`, the call concurrency cap, inactive rooms, and
   blackouts are enforced;
6. committee-member and internal-supervisor conflicts are enforced across all
   calls; external supervisors are notified but not conflict-checked;
7. `K` counts adjacent same-date slots, resets on a free slot and date
   boundary, applies to committee members only, and counts fixed confirmed
   appointments;
8. confirmed appointments are pinned and unchanged by later runs; provisional
   appointments are movable and the objective prefers preserving them;
9. the objective order is change, distinct rooms, gaps, earlier slots, and
   stable tie-break;
10. the appointment state machine accepts only the transitions in §9.1 and
    fails closed on unknown states;
11. individual and bulk confirmation revalidate current rows, and bulk
    confirmation is atomic;
12. provisional move and confirmed reschedule take a single slot, keep a valid
    current room or select a deterministic replacement room, preserve history,
    enforce permissions and reasons, and revalidate all constraints; provisional
    and confirmed cancellation preserve history and release resources;
13. provisional operations queue no notification; confirmation, reschedule, and
    confirmed cancellation queue the correct recipient set and dedupe keys;
14. `INFEASIBLE` and `UNKNOWN` commit no appointment, record per-target
    diagnostics, create one reconciliation task, and preserve existing
    provisional appointments;
15. a fingerprint change discards the plan, retries, and eventually fails
    `SNAPSHOT_STALE` without a partial commit;
16. worker claim, global scheduling execution lock, lease expiry, maximum
    attempts, graceful shutdown, and one-active-run-per-call are enforced on
    SQLite and PostgreSQL;
17. missing OR-Tools is a deployment failure with no fallback and no plan;
18. the resource locks in §4.1 reject invalid slot-pattern, blackout, room, and
    call changes;
19. the API, OpenAPI document, and generated frontend client include every
    endpoint and schema in §11;
20. authorization and object-level access cover every role, including
    teacher/student confirmed-only visibility and staff-only run detail;
21. SQLite and PostgreSQL migrations create the new tables, foreign keys, and
    partial indexes without altering prior revisions;
22. the OR-Tools image delta is measured and recorded, with the `400 MB` review
    trigger applied;
23. the 224-target peak-call benchmark completes within the effective time
    limit and records solver status, objective, and peak memory;
24. audit events cover requested, claimed, completed/failed, diagnostics,
    created, moved, confirmed, rescheduled, and cancelled transitions;
25. the foundation E2E path runs a scheduling run, confirms appointments, and
    presents only firm appointments to the student and teachers.

## 16. Out of scope

This spec does not define:

- committee assignment, fairness, issues, or pre-scheduling replacement (P2.4,
  P2.5a);
- post-scheduling committee replacement and its execution/retry workflow (P2.5b);
- clerk-console, teacher, and student screens, final notification copy, and
  visual checks (P2.7);
- defence acts, attendance, evaluations, results, honors, public directory,
  retention, and grade transfer (Phase 4–5);
- a fallback solver, a policy table, or a mutable scheduling-policy editor;
- slot-pattern versioning after appointments exist, stations/tables, or
  multi-room cascading reschedules.
