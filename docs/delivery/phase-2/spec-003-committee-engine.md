<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 6 | 2026-11-24 | Recorded plan-amend-006: P2.5 replacement handling is issue decision plus execution/retry, not a separate approval stage. | — |
| 5 | 2026-11-19 | Added the internal `REPLACEMENT` run trigger used by P2.5a replacement provenance; it is not accepted by the public run request. | — |
| 4 | 2026-11-19 | Recorded the synchronous committee-run execution decision and its measured rationale; no contract change. | — |
| 3 | 2026-11-19 | Clarified that P2.1 rejects overlapping active exclusions for the same teacher and term; the minimum-factor rule is defensive. Tightened the capacity formula to require the exclusion term to match the call term. | — |
| 2 | 2026-11-19 | Marked the Phase 2 fairness measure as interim and routed its rework to Phase 4 as detail-register Q-009. | — |
| 1 | 2026-11-19 | New document. P2.4 kickoff: freezes the committee policy, hard constraints, availability-adjusted fairness measure, service projection, planner port, run lifecycle, snapshots, diagnostics, API, and authorization. | `73a68c4` |

# Spec 003 — Committee engine and service contract

- **Phase:** 2
- **Type:** Spec
- **Status:** Active
- **Opened:** 2026-11-19
- **Package:** [P2.4 Committee engine](plan.md#p24--committee-engine)
- **Owner:** Project owner
- **Related:** [Plan §2.2 committee rules and fairness](plan.md#22-committee-rules-and-fairness-d6), [plan §2.6 availability capacity](plan.md#26-availability-capacity-d16), [plan §2.7 late and incremental runs](plan.md#27-late-and-incremental-runs-d17), [architecture §9](../../architecture.md#9-committee-appointment-engine), [detail register Q-004](detail-register.md#1-open-items), [detail register Q-009](detail-register.md#1-open-items)

## 1. Scope and audience

This spec defines the committee-engine contract:

- the code-defined committee policy and its version;
- candidate generation and hard constraints;
- the interim availability-adjusted fairness measure and the service projection;
- the deterministic planner port and planning objective;
- call-scoped and single-attempt run lifecycles;
- committee, member, run, and rule-trace snapshots;
- infeasibility diagnostics;
- additional-call committee reuse;
- the committee API and its authorization.

It is an internal contract for backend implementation and tests. Clerk-console
and student-facing screens belong to P2.7. Replacement and issue handling belong
to P2.5. Scheduling, rooms, slots, and appointments belong to P2.6.

## 2. Policy version and parameters

Committee rules are application requirements, not runtime-editable policy.

- **Policy version:** `COMMITTEE_POLICY_VERSION = "committee-policy-v1"`.
- There is no policy table, policy editor, per-term policy selection, or
  committee-policy administration permission.
- One policy version is active per deployment. Existing committees remain valid
  after a release changes the version; new runs use the current version and
  record it.
- The run and every committee it creates store the policy version actually used.
- The policy version, role definitions, fairness window, objective order, and
  capacity rules are application constants. A rule change is a code and
  requirements change, reviewed, tested, and recorded in release notes.

The evaluated parameters recorded on a run are:

- the fairness window (`2` academic years: the run term's academic year and the
  immediately preceding academic year by `AcademicYear.starts_on`);
- the role set (`PRESIDENT`, `FIRST_VOCAL`, `SECOND_VOCAL`);
- the service measure and capacity formula in §6;
- the objective and tie-break order in §7.

## 3. Inputs and target selection

A run is scoped to one `DefenceCall`; the term is derived from the call.

The target set is:

- `scope=CALL`: every attempt in the call whose status is an active attempt
  status and which has no active committee;
- `scope=SINGLE_ATTEMPT`: exactly the requested attempt, provided it is in the
  call, has an active attempt status, and has no active committee.

An attempt with an active committee is never replanned. For `CALL`, such attempts
are skipped. For `SINGLE_ATTEMPT`, the request fails with
`409 COMMITTEE_ALREADY_ASSIGNED`.

The run freezes its inputs at start:

- thesis identity, title, degree set, main and secondary area, modality, and
  student;
- every `ThesisSupervisor` link, including advisor, co-advisor, tutor, and an
  external advisor;
- the attempt, call, term, and enrolment source;
- every teacher's active status, `full_time`, area set, degree set, and current
  service measure;
- active availability exclusions over the fairness window.

The thesis area set `T` is `{main_area_id}` plus `secondary_area_id` when
present. The thesis main area is `m = main_area_id`.

## 4. Hard constraints

Hard constraints are never relaxed silently. A candidate triple must satisfy all
of them.

| Rule | Contract |
|---|---|
| No supervisor | No member has any `ThesisSupervisor` link to the thesis: advisor, co-advisor, or tutor. External advisors are never candidates. |
| Full-time | Every member has `full_time_snapshot = true` at run time. |
| Degree | The president and first vocal each have a `TeacherDegree` link to an accepted thesis degree. Accepted degrees are the thesis primary degree and, for a DDST, its base degrees. The second vocal has no degree rule. |
| President area | `P ∩ T ≠ ∅`. |
| First-vocal area | `V1 ∩ T ≠ ∅`. |
| Main-area coverage | `m ∈ P ∪ V1`. |
| Second-vocal area, undergraduate | `S ∩ T = ∅`. |
| Second-vocal area, master | `S ∩ T ≠ ∅`. |
| Distinct members | The three teachers are distinct. |
| Availability | Every member has a non-zero capacity factor for the run's call; a zero factor removes the teacher from candidate triples for that call. |
| One committee per attempt | An attempt has at most one active committee. |
| Service capacity | A teacher with zero total capacity units over the fairness window is not a candidate. |

The undergraduate/master distinction is the only level-specific second-vocal
rule. Any further level variation is a policy change, not an undocumented
interpretation.

Time-overlap constraints between committees belong to scheduling. P2.4 has no
appointments yet; it never assumes two committees overlap. P2.6 enforces that a
teacher is not appointed to two defences at overlapping times.

## 5. Availability exclusions

`TeacherAvailabilityExclusion` is a hard availability input, not an eligibility
decision.

- A term-scoped exclusion applies to both calls in the term.
- A call-scoped exclusion applies only to that call.
- P2.1 rejects a new active exclusion that overlaps an existing active exclusion
  for the same teacher and term: whole-term versus any same-term exclusion, the
  same call, or calls whose defence periods overlap. Different terms remain
  independent. A run therefore normally sees at most one applicable exclusion
  per teacher and call.
- The factor for a teacher and call is the minimum of `1` and every active
  exclusion's `capacity_factor` that matches the teacher and either the term or
  the call. The minimum rule is a defensive fallback for legacy or corrected
  data; it is not an expected normal input. Factors are never multiplied.
- A zero factor removes the teacher from that call's candidate triples.
- A cancelled exclusion has no effect on new runs. It does not rewrite a prior
  run's snapshot or an existing committee.
- The run stores the exclusion IDs, scope, reason category, and factor it used.
  Private notes never enter the snapshot, diagnostics, API, or student view.

## 6. Service measure and capacity

> **Interim measure.** This section freezes the Phase 2 measure only. P2.3
> supplies attempts and enrolment but no defence-act, attendance, or completed
> service data, so this measure cannot be treated as the final fairness model.
> [Detail-register Q-009](detail-register.md#1-open-items) routes the rework to
> Phase 4 planning, where completed service obligations and attendance are
> available and the committee policy version is bumped.

Phase 2 has no defence acts or attendance. The interim fairness measure uses
**current effective committee obligations**.

### 6.1 Raw service count

For a teacher `t` over the fairness window:

```text
service_count(t) = number of active committee memberships held by t
                   on attempts with an active status and a term inside the window
```

- Count every role once; role is not a fairness dimension.
- Include replacement members and additional-call committee members.
- Exclude replaced-out committees, superseded committees, cancelled committees,
  and committees on cancelled attempts.
- Do not create a mutable counter on `Teacher`.

### 6.2 Capacity units

For each call `c` in the window:

```text
factor(t, c) = min({1} ∪ {exclusion.capacity_factor |
                          exclusion is ACTIVE, matches t,
                          exclusion.term = c.term,
                          and (exclusion.call is null or exclusion.call = c)})

capacity_units(t) = Σ factor(t, c) over calls in the window
```

- Term-scoped exclusions affect both calls; call-scoped exclusions affect one.
- An exclusion from another term never applies. The term match is required even
  for call-scoped exclusions, whose call already implies a term.
- A call that does not exist contributes nothing.
- `capacity_units(t) = 0` means no assignment and no fairness target. The
  teacher is not carried forward as a debt on return.
- Historical exclusions in the window are included when their current status is
  `ACTIVE`. A cancellation affects future runs only.

### 6.3 Weighted load

```text
weighted_load(t) = service_count(t) / capacity_units(t)
```

Comparisons use exact arithmetic; the implementation must not depend on binary
floating-point rounding for ties.

### 6.4 Last service

`last_served_at` is the latest applicable service ordering point in the window,
using the attempt term's `starts_on` and the call's enrolment opening instant.
It is used only as a deterministic tie-break. It is not attendance.

### 6.5 Projection

The service measure is a rebuildable query over committees, members, attempts,
terms, and calls. It is not a stored counter and has no separate source of
truth. A run stores a snapshot of the measure it used so the assignment remains
explainable after later changes.

### 6.6 Future rework

Phase 4 replaces the interim measure with **completed service obligations** and
separately reported attendance, rebuilds the service projection for historical
terms, and bumps the committee policy version. The Phase 2 projection shape,
run snapshots, policy-version field, and rule-trace contract are intended to
survive that change; the measure definition and policy version do not. The
rework is owned by [Q-009](detail-register.md#1-open-items), not P2.4.

## 7. Planning objective and planner port

### 7.1 Objective

For a complete plan, the engine compares outcomes lexicographically:

1. minimize the maximum `weighted_load` across assignable teachers after the
   assignments;
2. minimize the variance of `weighted_load` across assignable teachers;
3. prefer members with older `last_served_at`;
4. use ascending stable teacher ID.

The variance and tie-break stages never override a strict improvement in the
maximum weighted load. Role assignment is not a fairness dimension.

### 7.2 Planner port

The domain service depends on a pure planner port:

```text
CommitteePlanner.plan(CommitteePlanRequest) -> CommitteePlanResult
```

The request contains the frozen targets, candidate teachers, policy version,
service snapshot, availability snapshot, and evaluated parameters. The result
contains one assignment or one infeasibility diagnostic per target. The planner
does not open database sessions, write audit records, or send notifications.

The default implementation is deterministic backtracking with
most-constrained-first ordering and repair. Its output is stable for identical
inputs. OR-Tools for committees is an escalation path and requires a plan
amendment; it is not a Phase 2 default.

## 8. Run lifecycle, scope, and idempotency

### 8.1 Scope and trigger

| Scope | Trigger | Target |
|---|---|---|
| `CALL` | `MAIN` | All active attempts in the call without an active committee. |
| `SINGLE_ATTEMPT` | `LATE_ENROLMENT` | One late ordinary attempt after the main run. |
| `SINGLE_ATTEMPT` | `ADDITIONAL_CALL` | One additional-call attempt. |
| `SINGLE_ATTEMPT` | `REPLACEMENT` | Internal provenance for a P2.5a replacement; not accepted by the public run request. |

`ADDITIONAL_CALL` is the incremental trigger for additional-call continuity. It
does not change the rule that `LATE_ENROLMENT` is reserved for late ordinary
enrolment; it is a committee-run trigger, not a registrar task-item type.
`REPLACEMENT` is an internal trigger written by the P2.5a replacement flow; a
client submitting it to the public run endpoint is rejected as
`COMMITTEE_TRIGGER_INVALID`.

A `SINGLE_ATTEMPT` request carries `attempt_id`. The attempt must belong to the
call and match the trigger: `LATE_ENROLMENT` requires an ordinary-call attempt
with `enrolment_source = LATE_ORDINARY`; `ADDITIONAL_CALL` requires an
additional-call attempt. An invalid combination is `422
COMMITTEE_TRIGGER_INVALID`.

### 8.2 Status

`CommitteeRun.status` is one of:

- `PENDING` — persisted, not started;
- `RUNNING` — claimed and executing;
- `COMPLETED` — every target assigned;
- `PARTIAL` — at least one target assigned or reused and at least one diagnostic,
  or only diagnostics with no unexpected failure;
- `FAILED` — unexpected failure; the run transaction rolls back and no committee
  or diagnostics from that run are committed.

The current API runs synchronously and returns a terminal status. The statuses
remain explicit for future worker execution.

<mark class="revision">The synchronous choice is deliberate for Phase 2. The
224-attempt peak-call benchmark records 1.5 s for the pure planner and 2.6–3.2 s
end to end at about 200 MiB peak RSS, so worker execution would add a job queue,
polling, and retry semantics without a measured need. Revisit when a production
run exceeds roughly 10 s or approaches the 60 s review trigger, when it
measurably delays other writes or requests, when concurrent call runs require
isolation, or when the OR-Tools escalation path is enabled.</mark>

### 8.3 Idempotency

- A run never mutates an existing active committee.
- Repeating a `CALL` run after success finds no targets without an active
  committee and returns `COMPLETED` with zero assignments.
- A repeated `SINGLE_ATTEMPT` run returns `409 COMMITTEE_ALREADY_ASSIGNED`.
- A run is one transaction: committees, members, diagnostics task, audit, and
  run status commit together.

## 9. Additional-call reuse

For an additional-call target, the engine first attempts continuity:

1. find the current active committee on the ordinary attempt for the same
   thesis and term;
2. revalidate every member against the current policy, current teacher data, and
   call-scoped availability for the additional call;
3. if all members remain valid, create a new committee for the additional
   attempt with the same three roles and `reused_from_committee_id` set to the
   ordinary committee;
4. if any member is unavailable or no longer eligible, create no committee and
   record a `COMMITTEE_REUSE_REJECTED` diagnostic listing the failed member and
   rules.

A rejected reuse is not silently repaired by choosing a different member. P2.5
owns the replacement flow. The ordinary committee is never modified.

A `CALL` run that contains an additional attempt applies the same reuse rule
before considering the planner. Ordinary attempts are planned normally.

## 10. Data model and snapshots

### 10.1 `CommitteeRun`

One row per run.

| Field | Rule |
|---|---|
| `id` | UUIDv7. |
| `call_id`, `term_id` | Call scope and derived grouping term. |
| `scope` | `CALL` or `SINGLE_ATTEMPT`. |
| `trigger` | `MAIN`, `LATE_ENROLMENT`, `ADDITIONAL_CALL`, or the internal `REPLACEMENT`. |
| `status` | §8.2. |
| `policy_version` | `committee-policy-v1` at run time. |
| `parameters_json` | Fairness window, role set, objective order, and evaluated constants. |
| `service_snapshot_json` | Per-teacher `service_count`, `capacity_units`, `weighted_load`, `last_served_at`, and contributing committee IDs. |
| `availability_snapshot_json` | Exclusion IDs, teacher, term/call scope, reason category, factor, and capacity units. No private notes. |
| `diagnostics_json` | Per-target diagnostics mirroring the registrar task items. No private notes. |
| `requested_by_user_id`, `created_at`, `started_at`, `completed_at` | Actor and timestamps. |
| `version` | Optimistic concurrency. |

### 10.2 `Committee`

One row per active assignment.

| Field | Rule |
|---|---|
| `id` | UUIDv7. |
| `run_id`, `attempt_id` | Run and attempt. |
| `term_id`, `call_id` | Derived scope, stored for query and snapshots. |
| `status` | `ACTIVE`, `SUPERSEDED`, or `CANCELLED`. P2.4 creates `ACTIVE`. |
| `policy_version` | Copied from the run. |
| `reused_from_committee_id` | Set only for additional-call continuity. |
| `superseded_by_id` | Nullable self-link for P2.5; always null in P2.4. |
| `version`, `created_at`, `updated_at` | Standard concurrency and timestamps. |

Constraints:

- one active committee per attempt;
- one committee row per attempt per run;
- an active committee is immutable in P2.4.

### 10.3 `CommitteeMember`

One row per member.

| Field | Rule |
|---|---|
| `id` | UUIDv7. |
| `committee_id`, `teacher_id` | Parent and member. |
| `role` | `PRESIDENT`, `FIRST_VOCAL`, or `SECOND_VOCAL`. |
| `full_time_snapshot` | Boolean at run time. |
| `area_ids_snapshot`, `degree_ids_snapshot` | Teacher sets at run time. |
| `service_count_snapshot`, `weighted_load_snapshot` | Fairness measure at run time. |
| `rule_trace_json` | Rules checked, area intersections, degree match, availability, supervisor exclusion, and service values. |
| `version`, `created_at`, `updated_at` | Standard concurrency and timestamps. |

Constraints: unique `(committee_id, role)` and unique `(committee_id,
teacher_id)`.

### 10.4 Immutability

Once a run is terminal, its policy version, snapshots, diagnostics, committees,
and members are not edited. A later correction or replacement creates new rows
under P2.5 and preserves the old committee.

## 11. API and authorization

All endpoints are under `/api/v1`. Mutations use the existing CSRF, origin,
no-store, optimistic-version, audit, and problem-detail conventions.

| Method and path | Permission | Behaviour |
|---|---|---|
| `POST /defence-calls/{call_id}/committee-runs` | `COMMITTEE_RUN` | Create and synchronously execute a run; `201` with the terminal run. |
| `GET /committee-runs/{run_id}` | `COMMITTEE_READ` | Run detail with counts, diagnostics, and committees. |
| `GET /committees/{committee_id}` | `COMMITTEE_READ` | Committee detail with members and rule traces. |

Request body:

```json
{"scope": "CALL", "trigger": "MAIN"}
```

```json
{"scope": "SINGLE_ATTEMPT", "trigger": "LATE_ENROLMENT", "attempt_id": "..."}
```

Response schemas expose `CommitteeRunRead`, `CommitteeRead`, and
`CommitteeMemberRead` with the fields in §10. Counts are `target_count`,
`assigned_count`, `reused_count`, and `diagnostic_count`.

Errors:

- `404` for a missing call, attempt, run, or committee;
- `403` for a missing permission or failed object-level check;
- `409 COMMITTEE_ALREADY_ASSIGNED` for a repeated single-attempt run;
- `422 COMMITTEE_TRIGGER_INVALID` for an invalid scope/trigger/attempt
  combination.

Permissions:

- `COMMITTEE_RUN` is granted to `CLERK_PLAIN`, `CLERK_ADMIN`, and `SUPERUSER`.
- `COMMITTEE_READ` is granted to those roles plus `VICEDEAN`,
  `DEGREE_COORDINATOR`, `TEACHER`, and `STUDENT`.
- Object-level checks: a student reads only a committee on their own thesis; a
  teacher reads only a committee on which they serve; a degree coordinator reads
  only committees inside their degree scope; clerks, vice-dean, and superuser
  read all.
- Committee assignment alone sends no notification and creates no outbox event.
  The notification set belongs to firm appointment confirmation in P2.6.

## 12. Diagnostics and registrar task

An infeasible target creates no committee. The run records a diagnostic and
creates one registrar reconciliation task for the run.

- Task type: `RECONCILIATION`; dedupe key `committee-run:{run_id}`.
- One `RegistrarTaskItem` per diagnostic with type `RECONCILIATION`, status
  `PENDING`, and external reference `committee-run:{run_id}:attempt:{attempt_id}`.
- The item links the thesis, student, term, and call.
- Error codes: `COMMITTEE_INFEASIBLE` when no triple satisfies the hard rules;
  `COMMITTEE_REUSE_REJECTED` when additional-call continuity fails.
- The message lists the blocking rule codes and a human-readable summary. It
  never includes availability private notes or unrelated teacher data.
- The task is visible to clerks under the existing registrar task permissions.

Hard constraints are never auto-relaxed. P2.4 has no waiver endpoint. A
privileged waiver is a later replacement or correction action that must carry a
reason, be audited, and be visible on the run.

## 13. Audit

The run transaction records at least:

- `committee.run.requested`;
- `committee.run.completed` with counts and status;
- `committee.created` per committee, with run, attempt, and member roles;
- `committee.reuse.accepted` or `committee.reuse.rejected` for additional-call
  continuity;
- `committee.diagnostics.created` when a reconciliation task is created.

Audit payloads contain identifiers and counts, not private availability notes.

## 14. Contract verification

The contract is verified by tests for:

1. the policy version is a code constant and is stored on every run and
   committee;
2. every hard constraint in §4, including supervisor exclusion, full-time,
   degree, the area set rules, main-area coverage, the second-vocal level rule,
   distinct members, and zero availability;
3. capacity factors use the minimum across defensively overlapping exclusions,
   require the exclusion term to match, honour term versus call scope, and
   ignore calls that do not exist in the window;
4. zero capacity removes a teacher from assignment and is not carried as debt;
5. the service projection counts current effective obligations, excludes
   replaced-out and cancelled assignments, includes replacement and
   additional-call members, is role-neutral, and is not a stored counter;
6. the objective minimizes the maximum weighted load, then variance, then
   recency and stable teacher ID;
7. a `CALL` run plans only active attempts without an active committee and a
   repeated run is a no-op for existing committees;
8. `SINGLE_ATTEMPT` late and additional triggers enforce their target type;
9. additional-call reuse copies roles and members and sets
   `reused_from_committee_id`; a failed revalidation creates a diagnostic and no
   committee;
10. an infeasible target creates no committee, creates the reconciliation task,
    records diagnostics, and never relaxes a hard rule;
11. rule traces and snapshots contain the policy version, teacher snapshots,
    rules checked, service counts, capacity units, and weighted loads;
12. authorization and object-level access cover every role for run, run read,
    and committee read;
13. SQLite and PostgreSQL migrations create the new tables and constraints
    without altering prior revisions;
14. the OpenAPI document and generated frontend client include the three
    endpoints and schemas;
15. a synthetic 224-attempt peak-call run completes on the reference CI runner;
    record elapsed time and peak memory. A run above 60 seconds or 1 GiB is a
    stop-and-review trigger for the OR-Tools escalation path, not an automatic
    failure;
16. the run records the interim Phase 2 measure and policy version, so the
    Phase 4 rework can identify historical runs without rewriting them.

## 15. Out of scope

This spec does not define:

- committee issue decisions, replacement execution, retry/reject, or
  post-scheduling revalidation (P2.5; plan-amend-006);
- scheduling runs, rooms, slots, blackouts, appointments, or firm notifications
  (P2.6);
- clerk-console or student-facing committee screens and copy (P2.7);
- committee-policy administration, a policy table, or a mutable service counter;
- the completed-service and attendance fairness rework owned by Phase 4 and
  [Q-009](detail-register.md#1-open-items).
