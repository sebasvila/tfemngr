<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 59 | 2026-12-17 | Recorded owner acceptance of Phase 2 and P2.9; updated acceptance, P2.8, and P2.9 statuses. | — |
| 58 | 2026-12-17 | Closed P2.8 and recorded Phase 2 technical acceptance evidence: added single-degree and DDST scheduling E2E paths, populated-0020 migration coverage, load-evidence review, OpenAPI/client and documentation refresh, acceptance and handoff records; marked P2.8 complete and the architecture `ThesisEnrolment` amendment complete. | — |
| 57 | 2026-11-25 | Added appointment-specific candidate target slots for provisional moves and confirmed reschedules, with a cheap active-room/blackout/capacity/conflict prefilter and final submit validation; consecutive-service limit remains final-check only. | — |
| 56 | 2026-11-25 | Implemented bugs-007 observation 8: the call-scoped `/committees` staff console with run creation, run history and diagnostics, committee inspection with member names and rule traces, degree-scoped coordinator visibility, and thesis/replacement links; single-attempt runs and the service projection remain pending. | — |
| 55 | 2026-11-25 | Implemented bugs-007 observation 7: the clerk-facing `/registrar/imports` screen for CSV template download, upload/dry-run, batch review, apply/discard, and error reports; updated the P2.2/P2.7 records and the registrar runbook. | — |
| 54 | 2026-11-24 | Implemented and verified plan-amend-006: committee issue accept/dismiss, automatic replacement execution, durable `REPLACEMENT_PENDING`, clerk retry/reject, exceptional replacements, migration `0034`, permissions, notifications, CLI fixtures, split issue/clerk queues, and teacher status display. | — |
| 53 | 2026-11-23 | Accepted plan-amend-006: committee issue acceptance executes a single-member replacement without a second approval, `REPLACEMENT_PENDING` is durable, clerk administrators own replacement retry and rejection, the issue-decision and replacement permissions split, the vice issue and clerk replacement surfaces split, and replacement statuses and completion fields are renamed. Supersedes the replacement-approval clauses in P2.5a, P2.5b, plan-amend-002, and planning-brief D8; implementation not started. | — |
| 52 | 2026-11-22 | Reclassified the thesis process workflow style contract from P2.10 to [detail-register Q-011](detail-register.md); removed the future package and plan amendment. No scope change. | — |
| 51 | 2026-11-22 | Filed P2.10 as a future Phase 2 task for the thesis process workflow style contract; no implementation. | — |
| 50 | 2026-11-21 | Completed P2.9: implemented all remaining scenarios, optional extensions, and issue-window probes, with service-first workflows, catalogue verification, idempotency, access checks, and tests. | — |
| 49 | 2026-11-21 | Corrected P2.9 scenario taxonomy: `clerk-review` is the required next scenario, not optional; cleaned the human verification fixture docs, commands, and coverage statuses. | — |
| 48 | 2026-11-21 | Implemented P2.9 slice 2: ordinary-single through topic, thesis, registrar, CSV eligibility/enrolment, committee, scheduling, and confirmed appointment, with scenario verification and idempotency. | — |
| 47 | 2026-11-21 | Implemented P2.9 slice 1: CLI/context/manifest/status/verify and L0–L2 through services, with Make targets and tests; ordinary-single follows in slice 2. | — |
| 46 | 2026-11-21 | Kicked off P2.9: froze the first increment for the CLI/context/manifest/status/verify scaffolding and L0–L2 through services; ordinary-single and tests follow in slice 2. | — |
| 45 | 2026-11-21 | Integrated plan-amend-003 as P2.9 and prepared its kickoff: CLI-only, service-first human fixture levels, data catalogue, interim time probes, and optional extensions; implementation not started. | — |
| 44 | 2026-11-21 | Implemented and verified P2.7: read-only projections and reviewer queues, staff scheduling and appointment actions, teacher/vice-dean committee screens, student/teacher My defence, availability self-view, bilingual copy, authorization, visual checks, E2E, and package close-out. | — |
| 43 | 2026-11-21 | Kicked off P2.7: froze the role-specific committee, scheduling, student calendar, notification, and visual contract; added the read-only projections and four slices. | — |
| 42 | 2026-11-21 | Implemented plan-amend-002 and resolved Q-010: self-scoped committee issue filing, linked single-member replacements replace the filer, call-scoped `K`-week cutoff with migration `0033`, API/client, frontend call settings, tests, and E2E. | — |
| 41 | 2026-11-20 | Closed P2.5b after slice 4: authorization reviewer roles, migration upgrade/downgrade verification, the foundation E2E post-scheduling replacement flow, OpenAPI/client verification, and package close-out. | — |
| 40 | 2026-11-20 | Implemented and verified P2.5b slice 3: movable replacement selection, single-defence moves, firm-appointment committee notifications, the approval-time active-run guard, and tests. | — |
| 39 | 2026-11-20 | Implemented and verified P2.5b slice 2: fixed post-scheduling replacement selection, full constraint revalidation, committee and appointment supersession, diagnostics tasks, audit, and tests. | — |
| 38 | 2026-11-20 | Implemented and verified P2.5b slice 1: shared appointment-constraint extraction, replacement appointment links, migration `0032_post_scheduling_replacement_links`, mode-aware create/read schemas, OpenAPI/client, and tests. | — |
| 37 | 2026-11-20 | Kicked off P2.5b: froze the post-scheduling replacement contract, mode selection, fixed and movable revalidation, supersession, notifications, diagnostics, migration, and slices. | — |
| 36 | 2026-11-20 | Closed P2.6 after slice 4: final authorization and migration review, scheduling E2E, image-delta measurement, 224-target peak-term load benchmark with status, objective, elapsed time, and peak RSS printed in CI, and package close-out. | — |
| 35 | 2026-11-20 | Implemented and verified P2.6 slice 3: individual and bulk confirmation, provisional moves, confirmed reschedules, cancellation, stale revalidation, resource locks, the pre-scheduling replacement guard, notification templates and recipients, and audit. | — |
| 34 | 2026-11-20 | Implemented and verified P2.6 slice 2: OR-Tools dependency, CP-SAT planner, room/blackout/committee/supervisor/`K` constraints, sequential objective, frozen snapshots and fingerprints, worker execution, complete-plan persistence, diagnostics, and no-partial-commit behaviour. | — |
| 33 | 2026-11-20 | Implemented and verified P2.6 slice 1: scheduling-run and appointment models, policy constants, permissions, migration `0031_scheduling_runs_appointments`, run request/read APIs, the call schedule read, the worker claim/lease boundary, OpenAPI/client, and tests. | — |
| 32 | 2026-11-20 | Kicked off P2.6, froze the scheduling and CP-SAT contract in spec-004, added the call schedule read to the package interfaces, and recorded the four package slices. | — |
| 31 | 2026-11-20 | Closed P2.5a after slice 4: final authorization and CSRF review, migration-chain verification, E2E issue/replacement flow, and package close-out. | — |
| 30 | 2026-11-19 | Implemented and verified P2.5a slice 3: pre-scheduling replacement request and approval, full revalidation, committee supersession, history, diagnostics, and audit. | — |
| 29 | 2026-11-19 | Implemented and verified P2.5a slice 2: committee issue filing with state, object-level, reason, CSRF, and audit checks. | — |
| 28 | 2026-11-19 | Implemented and verified P2.5a slice 1: issue and replacement models, permissions, migration, the internal replacement run trigger, and the replacement read surface. | — |
| 27 | 2026-11-19 | Recorded Q-010 for a possible committee-issue cutoff date after P2.5b; Phase 2 keeps no date cutoff. | — |
| 26 | 2026-11-19 | Kicked off P2.5a, froze the issue-filing and pre-scheduling replacement contract, and recorded the package slices. | `562b599` |
| 25 | 2026-11-19 | Closed P2.4 after slice 4: final authorization and CSRF review, migration-chain verification, foundation E2E committee run, and package close-out. | — |
| 24 | 2026-11-19 | Implemented and verified P2.4 slice 3: call-scoped and single-attempt runs, fairness orchestration, rule traces, diagnostics task, audit, idempotent reruns, additional-call reuse, availability snapshots, API/OpenAPI, the 224-attempt peak-call load benchmark with SQLite and PostgreSQL measurements, and the synchronous-execution decision with its measured rationale. | — |
| 23 | 2026-11-19 | Implemented and verified P2.4 slice 2: candidate generation, hard constraints, deterministic planner port, and single-attempt planning. | — |
| 22 | 2026-11-19 | Implemented and verified P2.4 slice 1: committee run, committee, and member models, policy constant, permissions, migration, service projection, and read APIs. | — |
| 21 | 2026-11-19 | Marked the Phase 2 fairness measure as interim and routed its completed-service and attendance rework to Phase 4 as Q-009. | — |
| 20 | 2026-11-19 | Kicked off P2.4, froze the committee and service contract in spec-003, and recorded the four package slices. | `73a68c4` |
| 19 | 2026-11-19 | Closed P2.3 after slices 1–4: student term calendar, authorization matrix, migrations, OpenAPI/client, `make check`, and foundation E2E smoke verified. | — |
| 18 | 2026-11-19 | Implemented and verified P2.3 slice 3: enrolment apply handler, attempt creation and cancellation, privileged re-enrolment, late ordinary, additional-call hand-off, eligibility reconciliation, and term outcome. | — |
| 17 | 2026-11-19 | Implemented and verified P2.3 slice 2: candidate eligibility run, official eligibility apply handler, eligibility milestone/email, and correction/revocation. | — |
| 16 | 2026-11-19 | Implemented and verified P2.3 slice 1: call-scoped enrolment windows, eligibility, attempt, and term-outcome models, permissions, migration, and read APIs. | — |
| 15 | 2026-11-19 | Kicked off P2.3, froze its package contract, and recorded the four slices. | `49ee5db` |
| 14 | 2026-11-19 | Closed P2.2 after slices 1–4: contract tests, authorization matrix, migrations, OpenAPI/client, and foundation E2E verified. | — |
| 13 | 2026-11-19 | Implemented and verified P2.2 slice 3: student and teacher onboarding apply, account provisioning, task/item/event creation, and idempotent apply behavior. | — |
| 12 | 2026-11-19 | Implemented and verified P2.2 slice 2: template registry, CSV parser/dry-run, batch/row persistence, checksum idempotency, error reports, and raw-file retention. | — |
| 11 | 2026-11-19 | Implemented and verified P2.2 slice 1: generic task/item/event bus, permissions, migration, and task detail items. | — |
| 10 | 2026-11-19 | Split the P2.2 documentation into a public CSV contract and an internal import-bus contract; moved package slices, status, and contract-test links into the package blocks and aligned the P2.1/P2.2 record fields. | — |
| 9 | 2026-11-19 | Clarified that CSV template names, column sets, and row error codes are reversible package-local details; key identifiers and transport invariants remain fixed. | — |
| 8 | 2026-11-19 | Kicked off P2.2, froze its contract, linked spec-001, and recorded the four slices. | `4d28b3e` |
| 7 | 2026-11-19 | Approved P2.1 after implementation and bugs-003; marked the package complete and moved the next step to P2.2. | — |
| 6 | 2026-11-18 | Accepted plan-amend-001 and added the room-blackout release action to the P2.1 contract and acceptance tests. | — |
| 5 | 2026-11-18 | Kicked off P2.1, froze its package contract, and recorded the initial package slices. | `3276574` |
| 4 | 2026-11-18 | Closed P2.0 after the plan-approval detail-register review. | `b8ffa6d` |
| 3 | 2026-11-18 | Clarified the committee area set definitions and constraints; approved the plan for implementation. | `f8beddb` |
| 2 | 2026-11-18 | Filled the plan: plan-level decisions, package contracts, data and API map, sequencing, specs, verification, and approval checklist. | `3f67141` |
| 1 | 2026-11-18 | New document. Skeleton for the Phase 2 package map; package contracts are not yet written or approved. | `03f1bb8` |

# Phase 2 plan — Enrolment, committees, and scheduling

- **Phase:** 2
- **Type:** Plan
- **Status:** Approved — 2026-11-18
- **Baseline:** Phase 1 technically complete at schema head `0020_topic_request_closed_reason`
- **Phase contract:** [Phase 2 README §3](README.md#3-phase-contract)
- **Working agreement:** [detail-control.md](detail-control.md)
- **Register:** [detail-register.md](detail-register.md)
- **Acceptance:** <mark class="revision">[acceptance.md](acceptance.md) — accepted 2026-12-17</mark>

## 1. Purpose

This plan turns the phase contract into a package map. It settles the choices
the planning brief delegated to `plan.md`, defines each package's interfaces,
dependencies, acceptance tests, and detail budget, and fixes the sequence in
which the packages are built.

It does not resolve package-local details. Those close in the package spec or
tests, under the [detail-control working agreement](detail-control.md). The plan
is the implementation contract; the planning brief is the accepted policy
record; the [Phase 2 README](README.md) is the phase contract summary.

## 2. Plan-level decisions

These decisions were delegated by the planning brief to this plan. They are
settled for Phase 2; changing one requires a plan amendment.

### 2.1 CSV exchange (D4)

- One template version per exchange type. The version is a required header
  field; an unknown version is rejected. Templates are code-defined and ship
  with the application. There is no runtime template editor.
- **Dry run** validates schema, version, required columns, IDs, duplicates,
  term/degree membership, and values. It writes nothing and returns per-row
  outcomes plus a batch summary.
- **Apply** revalidates the same rules in one transaction. Valid rows are
  written; invalid rows are recorded with reasons and do not block valid rows.
  An unexpected failure rolls back the batch. No row is silently dropped.
- Re-upload is idempotent by template version, checksum, and external reference.
  A duplicate checksum is a no-op; a changed file is a new batch.
- Raw files are deleted after apply and verification. Metadata, checksum, row
  outcomes, and errors are retained under D14.
- Student and teacher onboarding use the same batch model.
- Exact column sets and template names are in the [CSV exchange spec](spec-001-csv-exchange.md) (P2.2).
- Template names, column sets, optional fields, and row error codes are
  reversible package-local details. Clerk feedback may revise non-key columns
  through a spec revision without a plan amendment. The versioned-template
  requirement, `external_reference` idempotency, the checksum rule, row-level
  outcomes, and the no-silent-drop rule remain fixed. Changes after operational
  use ship as a new template version for new uploads, and historical batches
  keep the version that produced them.

### 2.2 Committee rules and fairness (D6)

- **Policy version:** `COMMITTEE_POLICY_VERSION = "committee-policy-v1"`,
  code-defined. No policy table or editor. Existing committees remain valid after
  a policy version change; new runs use the new version.
- **Composition:** exactly three distinct teachers, one president and two
  vocals. No supervisor (advisor, co-advisor, tutor, or external advisor) may
  serve.
- **Full-time:** every member has `full_time_snapshot = true`.
- **Degree:** the president and first vocal teach the thesis degree. For a DDST,
  a `TeacherDegree` link to either base degree counts.
- **Areas.** `T` is the set of knowledge areas of the thesis; `m ∈ T` is
  its main area; `P`, `V1`, and `S` are the area sets of the candidate
  president, first vocal, and second vocal. The president and first vocal must
  each share at least one area with the thesis: `P ∩ T ≠ ∅` and
  `V1 ∩ T ≠ ∅`. The thesis main area must be covered by the president or first
  vocal: `m ∈ P ∪ V1`. The second vocal must have no shared area for an
  undergraduate thesis (`S ∩ T = ∅`) and at least one shared area for a master's
  thesis (`S ∩ T ≠ ∅`). A teacher cannot serve in two committees at overlapping
  times.
- **Role is not a fairness dimension.** Service and attendance aggregate by
  teacher across roles; no role-specific counters or role-balance objective.
- **Fairness measure:** the Phase 2 formula in [spec-003 §6](spec-003-committee-engine.md#6-service-measure-and-capacity)
  is interim because P2.3 has no defence-act or attendance data. It counts
  current effective committee obligations over the current and previous academic
  year, excludes replaced-out and cancelled assignments, includes replacement
  members, and does not infer attendance. [Q-009](detail-register.md#1-open-items)
  owns the Phase 4 rework to completed service obligations and attendance
  reporting; that change bumps the policy version.
- **Objective:** minimize the maximum weighted service count, then variance;
  break ties by least-recently-served and stable teacher ID.
- **Additional-call reuse:** reuse the ordinary committee when every member
  remains eligible and available; otherwise use the replacement flow. Record
  `reused_from_committee_id`.
- **Rule trace:** per member, store full-time, area, and degree snapshots, the
  rules satisfied, and the service count used. The run stores the policy
  version, service snapshot, availability snapshot, and diagnostics.
- **No hard relaxation.** An infeasible thesis produces a diagnostics task. A
  privileged waiver requires a reason, is audited, and is visible on the run.
- **Algorithm:** deterministic backtracking with most-constrained-first ordering
  and repair behind a `CommitteePlanner` port. OR-Tools for committees is an
  escalation path, enabled only by a plan amendment if the P2.4 load test
  exceeds the measured ceiling.
- **Notification:** committee assignment alone does not notify. The notification
  set is sent only when the defence appointment is confirmed (firm).

### 2.3 Replacement modes (D8)

- **Default:** single-member replacement.
- **Full-committee replacement** is an exceptional clerk-administrator action
  with a reason; use it when the issue is committee-wide or no single member is
  feasible.
- **Pre-scheduling:** replace the committee only; no appointment constraints.
- **Post-scheduling, fixed appointment (default):** keep the existing slot and
  room; revalidate committee rules, availability, simultaneous committee
  service, supervisor conflicts at that time, room/slot fit, and `K`. If no
  candidate exists, create a diagnostics task.
- **Post-scheduling, movable:** move only the affected defence; revalidate all
  constraints. Never reschedule other defences automatically.
- Preserve the old committee and appointment; the new committee supersedes
  them; notify the directly involved staff when the appointment is firm.
- The issue window is self-scoped and call-scoped: a committee member may report only their own participation, and new filings close at 00:00 school time `K` weeks before the call's defence period starts. `K` defaults to 2 and is configurable per call in the range 0–52. Privileged replacements remain available after the cutoff.

### 2.4 Scheduling and solver (D9/D10)

- **Slots:** call-scoped `DefenceSlotPattern`; generated `DefenceSlot` rows; one
  appointment occupies exactly one slot and one room. Room concurrency defaults
  to 1 and may be configured per room. An optional per-call
  `max_simultaneous_defences` caps the call. Blackouts select slots. `K` is a
  per-call consecutive-service limit for committee members; supervisors are
  constrained by conflict checks, not `K`.
- **Solver:** OR-Tools CP-SAT in the worker only, with a fixed seed, persisted
  model parameters, and a time limit. Statuses are `OPTIMAL`, `FEASIBLE`,
  `INFEASIBLE`, and `UNKNOWN`. The persisted plan is authoritative. No partial
  plan is committed.
- **Time limit:** default 300 seconds per call; per-call override. The P2.6
  load test at the 320-thesis annual ceiling must complete within the limit;
  otherwise tune the model or amend the plan.
- **Image delta:** measure the OR-Tools image increase in P2.6. A delta above
  400 MB compressed is a stop-and-review trigger, not an automatic failure.
- **Fallback:** no alternative solver in Phase 2. A missing OR-Tools installation
  is a deployment failure; `INFEASIBLE` or `UNKNOWN` produces diagnostics. Clerks
  may still edit provisional appointments manually.
- **Appointment states:** `PROVISIONAL`, `CONFIRMED`, `CANCELLED`,
  `SUPERSEDED`; unknown states fail closed. Confirmed appointments are pinned.
  Provisional appointments are internal. Moving a provisional appointment is a
  planning edit; rescheduling a confirmed appointment is privileged, reasoned,
  revalidated, audited, and notified.
- **Notification:** confirming an appointment sends the notification set to the
  student, committee, supervisors, and configured external advisors. Rescheduling
  notifies the affected actors; provisional edits do not.
- **Roles:** `CLERK_PLAIN` confirms individual provisional appointments and
  moves provisional appointments; `CLERK_ADMIN` bulk-confirms reviewed
  provisional appointments and reschedules confirmed appointments; `SUPERUSER`
  recovers stuck runs and audited overrides; `VICEDEAN` reads oversight.

### 2.5 Term outcome and Phase 3/4 hand-off (D12)

- Add `thesis_term_outcome`: one row per thesis and term, with `thesis_id`,
  `term_id`, status, reason, `source_attempt_id`, `source_event_id`,
  `decided_at`, `actor_id`, notification/audit reference, and version. The
  unique key is `(thesis_id, term_id)`.
- Statuses: `PENDING`, `EVALUATED`, `NO_DEFENCE`, `ADMINISTRATIVE_EXCEPTION`.
- Attempt statuses: active `ENROLLED`, `UNDER_REVIEW`, `APPROVED_FOR_DEFENCE`,
  `DEFENDED`; terminal `EXPIRED`, `CLOSED`, `CANCELLED`. `PASSED`, `FAILED`, and
  `NP` are result outcomes projected read-only onto the attempt, not attempt
  states.
- Create `PENDING` when the first attempt for the thesis and term is created.
- Phase 2 owns the model and hand-off hooks. Phase 3 sets
  `ThesisAttempt.additional_call_eligible_at` and `NO_DEFENCE` at the deadlines.
  Phase 4 records the final evaluation value and `EVALUATED`.
- Phase 2 does not implement the Phase 3 worker.
- `NO_DEFENCE` is not an evaluation value. No `NP` is recorded in Phase 2.
- Institutional failure that prevents a defence uses `ADMINISTRATIVE_EXCEPTION`;
  it is not an academic failure.

### 2.6 Availability capacity (D16)

- `TeacherAvailabilityExclusion.capacity_factor` is a decimal in `[0, 1]`.
- Defaults: leave, sabbatical, and long illness use `0`; reduced load uses a
  configured fraction; `other` requires an explicit choice by the approver.
- A term-scoped exclusion applies to both calls; a call-scoped exclusion applies
  only to that call.
- Overlapping exclusions use the minimum factor for the overlap; do not
  multiply factors.
- Historical exclusions over the fairness window are included. Cancellation
  stops future effect and does not rewrite history without a privileged
  correction.
- Zero capacity means no fairness target and no assignment; the teacher is not
  penalized on return.
- The committee run stores the availability-adjusted denominator or target and
  the policy version. Private notes never enter the snapshot.
- The exact formula is in the committee and service spec (P2.4).

### 2.7 Late and incremental runs (D17)

- Late ordinary enrolment is accepted only before the ordinary submission
  (approved-for-defence) deadline. After it, there is no late ordinary path.
- Before the main committee run, the late attempt joins the main call run.
- After the main committee run, use `CommitteeRun(scope=SINGLE_ATTEMPT,
  trigger=LATE_ENROLMENT)`; existing committees remain untouched; fairness uses
  the current snapshot; if no committee is found, produce a diagnostics task.
- Before the main scheduling run, the attempt joins the normal run.
- After firm appointments, use `SchedulingRun(scope=SINGLE_ATTEMPT,
  trigger=LATE_ENROLMENT)` with the existing firm appointments fixed and
  pinned. No cascading reschedule; if no feasible plan exists, produce a
  diagnostics task.
- If no official eligibility result exists, record an `EligibilityDecision`
  reconciliation with source `REGISTRAR_ENROLMENT_RECONCILIATION`, linked to the
  enrolment event. It creates no milestone and sends no standard eligibility
  email.
- Attempt fields: `enrolment_source` (`ORDINARY`/`LATE_ORDINARY`/`ADDITIONAL`),
  `late_reason`, `late_confirmation_reference`, and
  `additional_call_eligible_at`. Run fields: `scope`, `trigger`, and the fixed
  appointment snapshot.
- Re-enrolment after cancellation in the same call returns the same attempt to
  `ENROLLED` through a privileged correction; no other reactivation is allowed.

### 2.8 Call model and additional call (D18)

- Both calls are created per term by default, configured in reference data.
  `(term, kind)` is unique. On-demand call creation requires a plan amendment.
- `DefenceCall` gains `enrolment_opens_at` and `enrolment_closes_at`. Date order:
  `inscription_deadline <= ordinary.enrolment_opens_at <
  ordinary.enrolment_closes_at <= ordinary.submission_deadline`; the additional
  window opens after the ordinary submission deadline and closes before its own
  submission deadline.
- Additional-call enrolment uses an `ENROLMENT` `RegistrarTaskItem` with
  `call_id`. `LATE_ENROLMENT` is only for late ordinary enrolment. There is no
  additional-call eligibility task or import.
- The Phase 3 worker sets `additional_call_eligible_at` at the ordinary
  submission deadline when no approved submission exists. Phase 2 exposes the
  field and the test hook.
- An additional attempt is created only on confirmed additional-call enrolment;
  the ordinary attempt must be terminal and the ordinary appointment cancelled
  first. One active attempt per thesis and term; one attempt row per thesis,
  term, and call.
- Reuse the current effective committee for the ordinary attempt. If the
  ordinary committee was superseded, use the current active committee; if none
  exists, run a single-attempt committee run. Record `reused_from_committee_id`.
- Exact additional-call dates are reference data, not plan constants.

## 3. Package map

| Package | Contract focus | Depends on | Spec kickoff | Plan status |
|---|---|---|---|---|
| P2.0 Policy record | Plan, package contracts, working agreement | — | — | Complete — 2026-11-18 |
| P2.1 Academic state and reference data | Academic state, availability, rooms, slots, per-call parameters | P2.0 | Package-local | Complete — approved 2026-11-19 |
| P2.2 Registrar bus and CSV | Task/event console, versioned CSV, idempotent events | P2.0 | CSV spec | Complete — approved 2026-11-19 |
| P2.3 Eligibility and enrolment | Candidate eligibility, eligibility import, enrolment, attempts, term outcome | P2.1, P2.2 | Uses CSV spec | Complete — approved 2026-11-19 |
| P2.4 Committee engine | Candidate generation, constraints, fairness, rule traces | P2.3 | Committee and service spec | Complete — approved 2026-11-19 |
| P2.5a Committee issues and pre-scheduling replacement | Issue filing, review, replacement before a firm appointment | P2.4 | Package-local | Complete — approved 2026-11-20 |
| P2.5b Post-scheduling replacement | Fixed-appointment replacement, revalidation, diagnostics | P2.5a, P2.6 | Package-local | Complete — approved 2026-11-20 |
| P2.6 Scheduling engine | CP-SAT, slots, rooms, provisional and firm appointments | P2.4, P2.1 | Scheduling and CP-SAT spec | Complete — approved 2026-11-20 |
| P2.7 UI and notifications | Role-specific screens, copy, notifications | P2.2–P2.6, P2.5b | Package-local | Complete — approved 2026-11-21 |
| P2.8 Quality and documentation | Invariants, authorization, E2E, load, OpenAPI, docs | P2.1–P2.7 | — | <mark class="revision">Complete — accepted 2026-12-17</mark> |
| P2.9 Human fixture tool | CLI levels, scenarios, data catalogue, verification | P2.1–P2.7 | Plan amendment | <mark class="revision">Complete — all scenarios implemented 2026-11-21; accepted 2026-12-17</mark> |

The Q-010 issue-window change is recorded in
[plan-amend-002](plan-amend-002-committee-issue-scope-and-cutoff.md); it refines
P2.5a filing and does not reopen the P2.5b appointment contract.

The project owner is the default owner of every package; a package may name a
delegate at kickoff. The delegate is recorded in this plan or the detail
register.

## 4. Package contracts

Every contract below is the package-level interface. A package-local detail that
is not an interface or an acceptance test belongs in the package spec or test,
not here.

### P2.0 — Policy record

- **Outcome:** the accepted decisions, working agreement, plan, and package
  contracts are recorded; the detail register is reviewed; the plan is approved.
- **Interfaces:** the planning brief, this plan, the phase contract, the working
  agreement, and the detail register.
- **Acceptance tests:** all D1–D18, D18a, and D18b are recorded; the plan
  approval checklist passes; no open phase-level item lacks an owner, milestone,
  and default.
- **Close-out:** plan approved 2026-11-18; detail register reviewed; no open
  phase-level items.
- **Out of scope:** implementation.
- **Detail budget:** none.
- **Spec:** none.

### P2.1 — Academic state and reference data

- **Outcome:** student academic state, teacher availability exclusions, rooms,
  call-scoped slot patterns, generated slots, slot blackouts, and per-call
  scheduling parameters are administrable and available to later packages.
- **Interfaces:** `StudentAcademicState`; `TeacherAvailabilityExclusion`;
  `Room.concurrent_defences`; `DefenceSlotPattern`; `DefenceSlot`;
  `RoomBlackout`; room-blackout release action;
  per-call `consecutive_service_limit`,
  `max_simultaneous_defences`, and `solver_time_limit_seconds`; admin APIs and
  screens.
- **Acceptance tests:** academic-state transitions and gates; availability scope,
  privacy, and cancellation; room concurrency limits; slot generation and
  one-defence-per-slot; blackout selection;
  blackout release and audit; per-call parameters;
  authorization; audit; migration; frontend checks.
- **Out of scope:** committee and scheduling algorithms; eligibility runs;
  student or clerk workflow screens beyond administration.
- **Detail budget:** UI layout, copy, and exact field names close in the package.
- **Spec:** none; package contract and tests.
- **Kickoff:** 2026-11-18; owner: Project owner; contract frozen. No separate spec.
- **Slices:** (1) student academic state and teacher
  availability exclusions; (2) rooms and per-call scheduling parameters;
  (3) slot patterns, generated slots, and slot blackouts. Each slice shipped
  its API/UI, authorization, audit, migration, and tests. P2.1 ran in parallel
  with P2.2.
- **Close-out:** approved 2026-11-19; all three slices and bugs-001–003 are implemented; `make check` and `make visual` are green.

### P2.2 — Registrar bus and CSV

- **Outcome:** a generic registrar task header with typed items, eligibility,
  enrolment, and onboarding exchange types, versioned CSV dry-run/apply,
  idempotent events, and audit and error reports.
- **Interfaces:** `RegistrarTask`, `RegistrarTaskItem`, `CsvImportBatch`,
  `CsvImportRow`; template versions; import endpoints; event dedupe keys; row
  outcomes.
- **Acceptance tests:** the §2.1 CSV decisions; duplicate rows; unknown IDs;
  partial failure; re-upload idempotency; raw-file deletion; onboarding;
  authorization; migration.
- **Out of scope:** candidate eligibility computation; committee and scheduling;
  direct registrar API integration.
- **Detail budget:** exact column sets, template names, and row error codes
  close in the CSV spec.
- **Spec:** [spec-001-csv-exchange.md](spec-001-csv-exchange.md)
  (public CSV contract) and [spec-002-registrar-import-bus.md](spec-002-registrar-import-bus.md)
  (internal bus and application).
- **Contract tests:** [spec-001 §8](spec-001-csv-exchange.md#8-contract-verification)
  and [spec-002 §9](spec-002-registrar-import-bus.md#9-contract-verification).
- **Kickoff:** 2026-11-19; owner: Project owner; contract frozen.
- **Slices:** (1) task/item/event bus, permissions,
  migration, and task reads; (2) template registry, CSV upload/dry-run,
  batches, rows, checksums, error reports, and raw-file retention; (3) student
  and teacher onboarding apply with account provisioning and idempotent events;
  (4) the eligibility and enrolment apply-handler boundary for P2.3 plus
  authorization, migration, OpenAPI, and end-to-end tests. UI for import
  results ships in P2.7.
- **Close-out:** complete and approved 2026-11-19; all
  four slices are implemented. Contract tests, authorization matrix, SQLite and
  PostgreSQL migration checks, OpenAPI/client drift, `make check`, and the
  foundation E2E smoke are green. CSV template names, non-key column
  sets, and row error codes are revisable package-local details under §2.1;
  the package contract and transport invariants remain frozen.
- **UI delivery:** the P2.7 `/registrar/imports` screen
  now exposes the P2.2 flow: template header download, upload and dry run,
  batch and row review, apply/discard with confirmation, and the row-outcome
  report download. No backend or migration change was required.

### P2.3 — Eligibility and enrolment

- **Outcome:** candidate eligibility, official eligibility import, the student
  eligibility milestone and email, the student term calendar, confirmed
  enrolment creating attempts, late ordinary handling, the additional-call
  eligibility field, and the term-outcome model and hand-off.
- **Interfaces:** `POST /terms/{term_id}/eligibility-runs`;
  `GET /terms/{term_id}/eligibility`; `GET /theses/{thesis_id}/attempts`;
  `GET /attempts/{attempt_id}`; `POST /attempts/{attempt_id}/cancel`;
  `GET /me/term-calendar`; `EligibilityDecision`; `ThesisAttempt`;
  `ThesisTermOutcome`; `RegistrarEvent`.
- **Acceptance tests:** candidate predicate; official result; milestone and
  email idempotency; correction/revocation; term calendar; attempt creation;
  attempt cancellation and privileged re-enrolment correction; late ordinary;
  additional-call field and Phase 3 hand-off; term outcome; authorization;
  migration.
- **Out of scope:** committee and scheduling; the Phase 3 worker; Phase 4
  evaluation and result consolidation.
- **Detail budget:** endpoint payloads and UI copy close in the package; the
  CSV spec owns the import columns.
- **Spec:** uses [spec-001-csv-exchange.md](spec-001-csv-exchange.md); no separate spec.
- **Kickoff:** 2026-11-19; owner: Project owner; contract
  frozen. P2.1 and P2.2 are complete; P2.3 reuses the frozen CSV contract and
  the registrar import bus.
- **Slices:** (1) data model, call-scoped enrolment
  windows, permissions, migration, and read surfaces for
  `EligibilityDecision`, `ThesisAttempt`, and `ThesisTermOutcome`; (2)
  candidate eligibility run, official eligibility apply handler, student
  milestone and email, correction and revocation; (3) enrolment apply handler,
  attempt creation and cancellation, privileged re-enrolment, late ordinary,
  additional-call eligibility field, and term outcome; (4) term calendar,
  authorization matrix, OpenAPI/client, migration and E2E verification, and
  package close-out.
- **Status:** Complete — approved 2026-11-19.
- **Close-out:** complete and approved 2026-11-19; all four slices are
  implemented. The student term calendar is student-scoped, call-scoped, and
  returns only the applicable dates and next action. Contract tests, the
  authorization matrix, SQLite and PostgreSQL migration checks, OpenAPI/client
  drift, `make check`, and the foundation E2E smoke are green. CSV template
  names, non-key columns, and row error codes remain revisable package-local
  details under §2.1; the package contract and transport invariants remain
  frozen.

### P2.4 — Committee engine

- **Outcome:** candidate generation, hard constraints, fairness, call-scoped
  batch runs, rule traces, diagnostics, and the service projection.
- **Interfaces:** `POST /defence-calls/{call_id}/committee-runs`;
  `GET /committee-runs/{run_id}`; `GET /committees/{committee_id}`;
  `CommitteeRun`; `Committee`; `CommitteeMember`; `CommitteePlanner` port.
- **Execution:** committee runs execute synchronously
  inside the API request. The 224-attempt peak-call benchmark records 1.5 s for
  the pure planner, 2.6 s end to end on SQLite, and 3.2 s on PostgreSQL at
  about 200 MiB peak RSS, so a worker task architecture is not justified for
  Phase 2. A worker would add a job-claim table, polling, and retry semantics
  without a measured need. Revisit if a production run exceeds roughly 10 s or
  approaches the 60 s review trigger, if it measurably delays other writes or
  requests, if concurrent call runs need isolation, or if the OR-Tools
  escalation path is enabled. The run statuses and
  `GET /committee-runs/{run_id}` keep a later worker switch open without a data
  model change.
- **Acceptance tests:** the §2.2 committee decisions; hard and soft constraints;
  fairness; availability exclusions; additional-call reuse; infeasibility and
  diagnostics; rule trace; policy version; service measure; load at the
  320-thesis ceiling.
- **Out of scope:** replacement (P2.5); scheduling (P2.6).
- **Detail budget:** exact tie-break weights, diagnostics text, and UI close in
  the package.
- **Spec:** [spec-003-committee-engine.md](spec-003-committee-engine.md)
  (committee rules, service measure, planner, run lifecycle, API, and
  diagnostics).
- **Contract tests:** [spec-003 §14](spec-003-committee-engine.md#14-contract-verification).
- **Kickoff:** 2026-11-19; owner: Project owner; contract frozen. P2.3 is
  complete; P2.4 consumes active attempts and thesis snapshots.
- **Slices:** (1) committee run, committee, and member models, policy constant,
  permissions, migration, service projection, and read surfaces; (2) candidate
  generation, hard constraints, deterministic planner port, and single-attempt
  planning; (3) call-scoped and single-attempt runs,
  fairness orchestration, rule traces, diagnostics task, audit, idempotent
  reruns, additional-call reuse, availability snapshots, API/OpenAPI, and the
  224-attempt peak-call load benchmark; (4) final authorization review,
  migration and E2E verification, and package close-out.
- **Status:** Complete — approved 2026-11-19.
- **Close-out:** complete and approved 2026-11-19; all four slices are
  implemented. The package delivers call-scoped and single-attempt committee
  runs, hard constraints, the interim fairness measure, deterministic planning,
  rule traces, additional-call reuse, diagnostics, audit, synchronous API,
  OpenAPI/client, and the peak-call benchmark. Authorization, CSRF,
  object-level access, SQLite and PostgreSQL migration checks, `make check`,
  load measurements, and the foundation E2E committee run are green. The
  measured 224-attempt run supports synchronous execution for Phase 2. The
  fairness measure remains interim under [Q-009](detail-register.md#1-open-items);
  Phase 4 owns the completed-service and attendance rework.

### P2.5a — Committee issues and replacement execution

- **Outcome:** a teacher can file a self-scoped issue; the vice-dean accepts or
  dismisses it; acceptance creates and immediately executes a single-member
  replacement; execution revalidates every rule and preserves history. A
  failed execution leaves a durable `REPLACEMENT_PENDING` case for clerk
  administration.
- **Interfaces:** `POST /committees/{committee_id}/issues`;
  `GET /committee-issues`; `POST /committee-issues/{issue_id}/accept`;
  `POST /committee-issues/{issue_id}/dismiss`;
  `POST /committees/{committee_id}/replacements` (exceptional path);
  `GET /committee-replacements/{replacement_id}`; `CommitteeIssue`;
  `CommitteeReplacement`.
- **Acceptance tests:** mandatory reason; self-scoped filing; call-scoped
  cutoff; one issue per teacher per committee service; accept and dismiss;
  automatic execution; durable pending on diagnostics; full revalidation; old
  committee preserved; notification rules; authorization; audit.
- **Out of scope:** post-scheduling appointment mechanics (P2.5b).
- **Detail budget:** issue reasons, queue UI, and replacement diagnostics close
  in the package.
- **Spec:** none; package contract, [plan-amend-002](plan-amend-002-committee-issue-scope-and-cutoff.md),
  and [plan-amend-006](plan-amend-006-committee-issue-replacement-execution.md).
- **Kickoff:** 2026-11-19; owner: Project owner; contract frozen. P2.4 is
  complete. The issue-decision and execution contract is amended by
  plan-amend-006.
- **Authorization and gates:** a `TEACHER` with `COMMITTEE_ISSUE` may file an
  issue only about their own participation in an `ACTIVE` committee; the issue
  is tied to their own committee-member row. A supervisor who is not a member
  cannot file, and a member cannot target another member. New filings close at
  00:00 school time `K` weeks before the call's defence period starts; `K` is
  call-scoped, defaults to 2, and is configurable in the range 0–52. Existing
  issues remain valid; exceptional replacements remain available after the
  cutoff. `COMMITTEE_ISSUE_DECIDE` covers the vice-dean's accept/dismiss
  decisions and the issue roster. `COMMITTEE_REPLACE` belongs to
  `CLERK_ADMIN`, with `SUPERUSER` as the audited technical override; the
  vice-dean and teachers cannot manage replacements.
- **State and provenance:** the issue is `OPEN`, `REPLACEMENT_PENDING`,
  `RESOLVED`, `DISMISSED`, or `WITHDRAWN`. Acceptance creates a single-member
  issue-linked replacement with the issue reason and filing member. The
  replacement is `PENDING`, then `COMPLETED` or `REJECTED`; completion records
  `completed_by_user_id` and `completed_at`. The old committee is preserved as
  history and marked `SUPERSEDED`; the replacement committee becomes `ACTIVE`.
  A replacement-scoped `CommitteeRun` with
  `scope=SINGLE_ATTEMPT, trigger=REPLACEMENT` provides internal provenance; the
  public run endpoint rejects that trigger.
- **Slices:** (1) models, permissions, migration, and replacement read surface;
  (2) issue filing with self-scope, committee-state, cutoff, duplicate, reason,
  and audit checks; (3) issue accept/dismiss, automatic execution, durable
  pending, committee supersession, diagnostics, and audit; (4) API/OpenAPI,
  authorization matrix, migration and E2E verification, and package close-out.
  Plan-amend-006 reworked slices 3–4 and added the clerk retry/reject and
  exceptional execution paths.
- **Status:** Complete — approved 2026-11-20; amended and verified 2026-11-24.
- **Close-out:** issue filing, acceptance, dismissal, automatic replacement
  execution, durable pending, committee supersession, diagnostics, audit, and
  the internal replacement run are covered. Authorization, CSRF, migration
  chains `0030_replacement_scope_and_targets` and
  `0034_committee_issue_decisions`, OpenAPI/client, `make check`, and the
  foundation E2E issue/replacement flow are green. Q-010 is resolved by
  plan-amend-002: filing is self-scoped, and the call-scoped `K`-week cutoff is
  enforced at issue filing.

### P2.5b — Post-scheduling replacement execution

- **Outcome:** a fixed-appointment replacement keeps the slot and room and
  revalidates every constraint; an optional single-defence move is available;
  no other defence is rescheduled. Clerk administration can retry a pending
  replacement, including fixed-to-movable, or reject it.
- **Interfaces:** `POST /committee-replacements/{replacement_id}/retry`;
  `POST /committee-replacements/{replacement_id}/reject`; appointment
  supersession; `CommitteeReplacement` with old/new appointment links;
  exceptional creation through `POST /committees/{committee_id}/replacements`.
- **Acceptance tests:** fixed slot and room; `K`; supervisor conflicts; no
  candidate produces diagnostics; only the affected defence moves; retry and
  reject; history and notifications.
- **Out of scope:** batch rescheduling or cascading changes.
- **Detail budget:** move UI and diagnostics close in the package.
- **Spec:** none; package contract and tests.
- **Kickoff:** 2026-11-20; owner: Project owner; contract frozen. P2.5a and
  P2.6 are complete. P2.5b consumes the appointment, move, revalidation,
  supersession, and notification contract frozen in spec-004.
- **Mode selection:** `POST /committees/{committee_id}/replacements` accepts an
  optional `mode`. Omitted, it resolves to `PRE_SCHEDULING` when no active
  appointment exists and `POST_SCHEDULING_FIXED` when one does. An explicit
  `PRE_SCHEDULING` request with an active appointment returns
  `409 COMMITTEE_REPLACEMENT_REQUIRES_POST_SCHEDULING`; a post-scheduling mode
  without one returns `422 VALIDATION_ERROR`. `POST_SCHEDULING_MOVABLE` is the
  only mode that may change the slot or room. Retry may change only
  `POST_SCHEDULING_FIXED` to `POST_SCHEDULING_MOVABLE`.
- **Authorization and gates:** replacement creation, retry, and rejection are
  gated by `COMMITTEE_REPLACE`; the operational owner is `CLERK_ADMIN`, with
  `SUPERUSER` as the audited technical override. The vice-dean decides the
  source issue but cannot execute a replacement. A `PENDING`/`RUNNING`
  scheduling run for the call blocks a post-scheduling create or retry with
  `409 SCHEDULING_RUN_IN_PROGRESS`. CSRF, stale-version, object access, and
  mandatory-reason rules match P2.5a.
- **Fixed revalidation:** keep the existing slot and room. Revalidate committee
  composition and snapshots, full-time, degree and area rules, supervisor
  exclusion, teacher active status, availability, simultaneous committee and
  supervisor conflicts, slot and room validity, blackouts, room and call
  capacity, target schedulability, and `K`. If no member or committee is
  feasible, the old committee and appointment remain untouched and a
  diagnostics task is created; the replacement stays `PENDING`.
- **Movable revalidation:** move only the affected defence. Prefer the existing
  slot and room, then the nearest chronological slot and an active room,
  revalidating every fixed-mode rule against all other appointments. Other
  defence rows are never changed. If no slot and room fit, create a diagnostics
  task and leave the old committee and appointment untouched.
- **State and provenance:** the old committee becomes `SUPERSEDED` and the new
  committee `ACTIVE`. The old appointment becomes `SUPERSEDED`; the successor
  preserves `PROVISIONAL` or `CONFIRMED`, uses
  `source=REPLACEMENT`, is pinned only when confirmed, and keeps the original
  confirmation actor and time. The replacement stores
  `old_appointment_id` and `new_appointment_id`, and its revalidation evidence
  records the mode, slot/room preservation, member rule traces, and passes.
  Completion records the executing actor and time.
- **Notifications:** a replacement whose successor appointment is `CONFIRMED`
  sends `defence-committee-replacement` version `1` to the replaced member, the
  new committee, and internal supervisors, excluding the actor. A
  pre-scheduling replacement sends the unscheduled committee-change template.
  A provisional successor sends nothing at replacement time; later
  confirmation uses the P2.6 confirmed set. No student notification is sent in
  P2.5b. Rejecting an issue-linked replacement notifies the reporting teacher;
  rejecting an exceptional replacement notifies nobody.
- **Audit:** request, completion, rejection, diagnostics, committee
  supersession, and appointment supersession/creation/replacement events carry
  the replacement, old/new committee and appointment IDs, mode, reason, and
  decision note.
- **Migration:** `0032_post_scheduling_replacement_links` adds the appointment
  links and their indexes. `0034_committee_issue_decisions` renames the
  completion fields and status values.
- **Slices:** (1) shared appointment-constraint extraction, appointment-link
  model and migration, mode-aware create/read schemas, OpenAPI/client, and
  tests. (2) fixed replacement execution, member selection, committee and
  appointment supersession, diagnostics, audit, and tests. (3) movable
  replacement selection, notifications, the active-run guard, and tests.
  (4) authorization matrix, migration and E2E verification, OpenAPI/client,
  documentation, and package close-out. Plan-amend-006 reworked execution,
  retry/reject, and notifications.
- **Status:** Complete — approved 2026-11-20; amended and verified 2026-11-24.
- **Close-out:** the package delivers mode-aware replacement creation,
  shared appointment-constraint validation, fixed and movable execution,
  clerk retry/reject, committee and appointment supersession, diagnostics
  tasks, the confirmed and unscheduled committee-change notifications, audit,
  migrations `0032_post_scheduling_replacement_links` and
  `0034_committee_issue_decisions`, OpenAPI/client, and the foundation E2E
  post-scheduling replacement flow. Authorization covers clerk administration,
  the `SUPERUSER` technical override, and teacher/vice denial; the migration
  chain upgrades, downgrades, and re-upgrades cleanly. No other defence is
  moved by a movable replacement. Q-009 remains a Phase 4 fairness item; Q-010
  is resolved by plan-amend-002.

### P2.6 — Scheduling engine

- **Outcome:** CP-SAT scheduling runs produce provisional appointments, clerks
  confirm them into firm appointments, and moves, reschedules, diagnostics, and
  worker execution are supported.
- **Interfaces:** `POST /defence-calls/{call_id}/scheduling-runs`;
  `GET /scheduling-runs/{run_id}`; `POST /scheduling-runs/{run_id}/confirm`;
  `GET /defence-calls/{call_id}/appointments`;
  `POST /defence-appointments/{appointment_id}/confirm`;
  `POST /defence-appointments/{appointment_id}/move`;
  `POST /defence-appointments/{appointment_id}/reschedule`;
  `POST /defence-appointments/{appointment_id}/cancel`; `SchedulingRun`;
  `DefenceAppointment`; `SchedulingPlanner` port; worker job.
- **Acceptance tests:** the §2.4 scheduling decisions; slots; room concurrency;
  `K`; supervisor conflicts; provisional and firm states; pinning; stale
  snapshots; infeasible and unknown results; no partial commit; solver
  availability; image delta measurement; load; authorization; migration.
- **Out of scope:** the defence act, attendance, and evaluation.
- **Detail budget:** solver parameter tuning and diagnostics text close in the
  scheduling spec.
- **Spec:** [spec-004-scheduling-cp-sat.md](spec-004-scheduling-cp-sat.md)
  (scheduling policy, slots, rooms, blackouts, appointment states, `K`, CP-SAT
  planner, worker lifecycle, diagnostics, notifications, API, and load).
- **Contract tests:** [spec-004 §15](spec-004-scheduling-cp-sat.md#15-contract-verification).
- **Kickoff:** 2026-11-20; owner: Project owner; contract frozen. P2.4 and
  P2.5a are complete; P2.6 consumes active committees and produces appointments
  for P2.5b and P2.7.
- **Contract decisions:** CP-SAT remains worker-only.
  Run creation returns `202`; one run may be pending or running per call; the
  worker uses a lease, fixed seed, persisted parameters, and a default
  300-second limit. The policy default is `K = 3`. A run commits a complete
  plan or nothing; `INFEASIBLE` and `UNKNOWN` produce diagnostics and a
  reconciliation task. Confirmed appointments are pinned; provisional moves
  are planning edits; confirmed reschedules are privileged, reasoned,
  revalidated, audited, and notified. Appointment history uses supersession
  links for P2.5b. Resource edits that would invalidate a firm appointment are
  rejected. P2.6 freezes the notification keys, recipient set, and variables;
  P2.7 owns the final copy.
- **Slices:** (1) scheduling-run and appointment models, policy constants,
  permissions, migration `0031_scheduling_runs_appointments`, run request/read
  APIs, the call schedule read, the worker claim/lease boundary,
  OpenAPI/client, and tests; implemented 2026-11-20. (2) the OR-Tools
  dependency, CP-SAT planner port and model for slots, rooms, blackouts,
  committee and supervisor conflicts, `K`, pinned appointments, the sequential
  objective, frozen snapshots and fingerprints, worker execution,
  complete-plan persistence, supersession, diagnostics, and no-partial-commit
  behaviour; implemented 2026-11-20. (3) individual and bulk confirmation,
  provisional moves, confirmed reschedules, cancellation, stale revalidation,
  resource locks, the pre-scheduling replacement guard, notification templates
  and recipients, and audit; implemented 2026-11-20. (4)
  authorization matrix, migration and E2E verification, image-delta
  measurement, the annual-ceiling load benchmark, and package close-out;
  implemented 2026-11-20.
- **Measurements:** the OR-Tools API/worker image
  increase is `70.0 MB` compressed (baseline `68.1 MB`, current `138.1 MB`),
  below the `400 MB` review trigger. The 224-target peak-term benchmark
  completed with 224 assigned appointments, no diagnostics, and no partial
  plan. SQLite: pure planner `121.4 s`, objective `2` (`CHANGED_APPOINTMENTS`
  `0`, `DISTINCT_ROOMS` `2`), API/worker `183.5 s`, objective `2`, peak RSS
  `889.8 MiB`. PostgreSQL: pure planner `121.4 s`, objective `4`
  (`CHANGED_APPOINTMENTS` `0`, `DISTINCT_ROOMS` `4`), API/worker `185.7 s`,
  objective `3`, peak RSS `975.5 MiB`. The per-call solver limit is `180 s`
  for the API/worker path and `120 s` for the pure planner; the benchmark
  fails only above the contract `300 s` limit and warns above the `195 s` /
  `135 s` review marks or `2 GiB` peak RSS. CI prints the `SCHEDULING_LOAD`
  JSON record, including status, objective, elapsed time, and peak RSS, for
  every dialect.
- **Status:** Complete — approved 2026-11-20.
- **Close-out:** complete and approved 2026-11-20; all
  four slices are implemented. The package delivers the CP-SAT worker planner,
  serialized worker execution, complete-plan persistence, provisional and firm
  appointment lifecycle, confirmation and moves, reschedules and cancellation,
  stale revalidation, resource locks, the P2.5a replacement guard, notification
  intents, audit, diagnostics, migration `0031`, OpenAPI/client, the foundation
  E2E scheduling flow, the image measurement, and the 224-target peak-term
  benchmark with its `SCHEDULING_LOAD` evidence printed in CI. Authorization,
  migration, Compose smoke, `make check`, and CI are green. The image delta and
  load measurements are recorded above. Q-009 remains a Phase 4 fairness item;
  Q-002 is resolved by spec-004.

### P2.7 — UI and notifications

- **Outcome:** role-specific screens for the committee and scheduling lifecycle;
  a student term calendar and confirmed defence appointment; the eligibility
  milestone and email surface; the call-scoped committee
  run and oversight console; the clerk-facing registrar
  CSV import screen; and the frozen notification set in Catalan and
  English, with provisional and internal data hidden from students.
- **Interfaces:** the existing P2.2–P2.6 APIs and P2.5b replacement contract; the
  frontend route/navigation metadata, i18n catalogue, and notification outbox.
  P2.7 adds read-only projections and list endpoints where the UI cannot work
  from id-only reads: the caller's committee services and defence appointments,
  a call's scheduling runs, and the reviewer queues for issues and replacements.
  No new writes, state transitions, or migrations.
- **Acceptance tests:** role visibility, object access, and list
  filtering/pagination; provisional versus firm presentation; student term
  calendar, deadline, and eligibility milestone;
  teacher self-scoped issue filing with the cutoff state; vice-dean replacement
  review and approval; clerk scheduling-run, confirmation, move, reschedule, and
  cancellation flows; candidate target-slot filtering for
  provisional moves and confirmed reschedules; coordinator read-only
  scoping; diagnostics visibility;
  registrar CSV upload and dry-run, row outcomes, partial
  apply, discard, reused-batch idempotency, and report download;
  committee call/run/committee listing, call-scoped run
  creation, diagnostics, and degree-scoped coordinator visibility;
  notification set and copy; bilingual strings; visual checks at 390 and
  1440 px; no raw API detail in primary error copy.
- **Out of scope:** new domain behavior, policy changes, planner or solver
  changes, new notification semantics beyond copy, and Phase 3/4 work.
- **Detail budget:** screen layout, empty/loading/error states, mobile behavior,
  and bilingual copy close in the package under the frontend style guide.
- **Spec:** none; package contract and tests.
- **Kickoff:** 2026-11-21; owner: Project owner; contract frozen. P2.2–P2.6,
  P2.5b, and plan-amend-002 are complete.
- **Read models:** `GET /me/committees` returns the caller's committee services
  with role, committee state, appointment summary, own member ID, the
  service-lineage issue and replacement state, decision outcome, and the call's
  cutoff date; it is scoped to the caller's membership or thesis.
  `GET /me/defence-appointments` returns the caller's confirmed appointments
  only. `GET /defence-calls/{call_id}/scheduling-runs` returns the call's runs
  for staff with `SCHEDULING_READ`, not for teachers or students.
  `GET /committee-issues` provides the `VICEDEAN`/`SUPERUSER` issue queue with
  decision and linked-replacement fields; `GET /committee-replacements`
  provides the `CLERK_ADMIN`/`SUPERUSER` execution queue with diagnostics,
  requested-teacher name, completion fields, and pagination filters. The
  existing committee, run, appointment, term-calendar, reference, and outbox
  reads are reused. The teacher's own availability exclusions use
  `GET /me/teacher-availability-exclusions?current_only=true`, filtered to
  active exclusions whose term or call defence end is not before today.
  All list reads enforce object and degree scoping.
- **Screens and routes:** students use My Thesis and Home for the term calendar,
  eligibility milestone, and confirmed defence appointment. Teachers use a
  self-scoped committee service view for their own participation, issue filing,
  `REPLACEMENT_PENDING`, and dismissal outcomes. Vice-deans use the issue-only
  queue at `/committee-review` with an unresolved counter and accept/dismiss
  actions; clerk administrators use `/committee-replacements` for retry/reject,
  diagnostics, and history, and create exceptional replacements from the
  thesis committee block. Clerks use scheduling-run and call-appointment screens
  for run request/detail/confirmation, provisional moves, confirmed reschedules,
  cancellation, and diagnostics. Move and Reschedule use
  appointment-specific candidate target slots; the final save still validates
  every rule. Coordinators receive read-only oversight
  scoped to their degrees; superusers receive every screen. The Registrar's Office console links to the dedicated
  `/registrar/imports` screen for CSV template download, upload and dry run,
  batch review, apply/discard, and error reports. The
  Oversight group adds `/committees` for call-scoped run creation, run history,
  diagnostics, committee inspection, and thesis/replacement links; coordinators
  see only their degree scope. Existing registrar,
  directory, reference, slots, people-policy, and outbox screens are reused.
  The shared `/my-defence` screen carries the student term calendar, confirmed
  appointments, teacher committee services, cutoff state, self-issue form, and
  the current availability self-view.
- **Presentation and privacy:** provisional appointments, internal diagnostics,
  and staff-only replacement detail never reach students. Students see only
  confirmed appointments and their own term data. Teachers see their own
  committee services and confirmed schedule; staff-only run detail remains
  staff-only.
- **Notifications:** P2.7 confirms the P2.6 `defence-appointment-confirmed`,
  `-rescheduled`, and `-cancelled` set, the P2.5b
  `defence-committee-replacement` and unscheduled committee-change templates,
  the issue-dismissed and issue-replacement-failed templates, and the P2.3
  eligibility email. Acceptance itself sends no teacher email; completion,
  direct dismissal, and clerk rejection carry the meaningful notification.
  Copy and locale polish remain in scope.
- **Slices:** (1) read-only projections and list endpoints, shared
  route/nav/access metadata, scheduling-run list/detail, run confirmation, and
  call appointment schedule/move/reschedule/cancel for clerks and superusers,
  with coordinator read-only oversight; (2) teacher self-scoped committee
  service, issue filing with cutoff state, and the split vice issue queue and
  clerk replacement queue; (3) student term calendar, confirmed defence
  appointment, eligibility milestone/email surface, teacher confirmed schedule,
  and Home cards; (4) notification and bilingual copy polish, authorization
  matrix, Playwright/E2E, visual checks at 390 and 1440 px, OpenAPI/client
  verification, and package close-out. Plan-amend-006 reworked slice 2 and the
  notification set.
- **Implementation:** all four slices implemented
  2026-11-21: the read-only projections and queues, staff scheduling screens,
  teacher and vice-dean committee screens, the student/teacher `/my-defence`
  surface, the availability self-view, bilingual copy, authorization coverage,
  the Playwright scenarios at 390 and 1440 px, and the foundation E2E
  assertions. Plan-amend-006 reworked the issue/replacement queues and
  notification set on 2026-11-24.
- **Status:** Complete — approved 2026-11-21; amended and verified 2026-11-24.
- **Close-out:** complete and approved 2026-11-21, amended by plan-amend-006.
  The package delivers `/me/committees`, `/me/defence-appointments`, the call
  scheduling-run list, the split issue and replacement queues, the staff
  scheduling page, the teacher/student My defence page, the current
  availability self-view, and the Home entry point. Existing P2.2–P2.6 screens
  are reused. The bugs-007 observation-7 follow-up adds
  the `/registrar/imports` clerk screen for CSV template download, upload and
  dry run, batch review, apply/discard, and error reports. The observation-8 follow-up adds the `/committees` console
  for call-scoped runs, diagnostics, degree-scoped committee inspection, and
  thesis/replacement links. The scheduling follow-up adds
  appointment-specific candidate target slots with a cheap prefilter for Move
  and Reschedule; consecutive-service limit remains a final-check rule. The
  plan-amend-006 verification passed with 318 backend tests
  (1 skipped), 87.50% coverage, and 308 frontend
  tests; `make visual` passed 37 checks with 3 skips
  at 390 and 1440 px, and the foundation E2E smoke, OpenAPI/client, and CI are
  green. Q-008 is resolved by the active-only, past-filtered self-view; Q-010
  is resolved by plan-amend-002; Q-009 remains a Phase 4 fairness item.


### P2.8 — Quality and documentation

- **Outcome:** invariant and authorization tests, single-degree and DDST E2E
  paths, the 320-thesis load test, OpenAPI/client updates, architecture and guide
  updates, and the acceptance record.
- **Interfaces:** CI, the OpenAPI document, generated client, and documentation.
- **Acceptance tests:** `make check`; `make visual`; OpenAPI/client drift;
  migration on fresh and populated databases; load; documentation freshness;
  acceptance evidence mapped to the definition of done.
- **Out of scope:** new features or policy changes.
- **Detail budget:** none.
- **Spec:** none.
- **Kickoff:** 2026-12-17; owner: Project owner; complete.
- **Slices:** (1) invariant, populated-migration, and
  authorization coverage; (2) single-degree and DDST end-to-end scheduling
  paths and load-evidence review; (3) OpenAPI/client refresh, architecture and
  guide updates, acceptance record, and Phase 3 handoff.
- **Status:** <mark class="revision">Complete — accepted 2026-12-17; acceptance
  evidence recorded in [acceptance.md](acceptance.md).</mark>
- **Close-out:** complete 2026-12-17. Added
  `tests/test_phase2_e2e.py` (single-degree ordinary path and DDST additional-call
  path through scheduling) and populated `0020` → head migration coverage;
  reviewed the 224-target peak-call committee/scheduling load benchmarks and
  320-thesis volume fixture evidence; confirmed authorization matrix, OpenAPI
  and generated-client drift, and P2.9 fixture idempotency/verification
  evidence; refreshed architecture, authorization, API, and database guides;
  closed bugs-009 observations 1, 4, and 5; and wrote the Phase 2 acceptance and
  Phase 3 handoff records. The human role walk remains optional and informal,
  not a formal acceptance prerequisite. <mark class="revision">Owner acceptance was recorded 2026-12-17.</mark>

### P2.9 — Human fixture tool

- **Outcome:** a CLI-only, development/test-only fixture tool that populates
  the L0–L2 base pack and named L3–L5 scenarios for human testing, through real
  domain services and with a human-facing data catalogue.
- **Interfaces:** `python -m backend.cli.fixtures apply|status|verify|accounts`;
  Make fixture targets; the disposable human-verification Compose stack. No API,
  permission, migration, or frontend change.
- **Acceptance tests:** L0–L2 apply through services on a migrated database;
  all §4 and §12.1 scenarios apply, re-apply idempotently, and pass `verify`;
  `ordinary-single` reaches a completed committee and confirmed appointment;
  `clerk-review` leaves one provisional appointment and covers clerk
  confirmation, provisional move, bulk-confirm gating, and provisional-hidden
  projections; replacement, diagnostic, infeasibility, stale-resource,
  notification, import, eligibility, coordinator-scope, object-access, and
  room-capacity scenarios reach the catalogue states; `verify` matches the data
  catalogue; the tool refuses non-development/test environments; no direct
  domain-state inserts.
- **Out of scope:** an admin UI, a `Course` entity, production seeding, load
  data, per-level deletion, direct business inserts, standalone L3–L5 levels,
  and evaluation-time simulation.
- **Detail budget:** level data, scenario data, catalogue, and CLI details close
  in [plan-amend-003](plan-amend-003-human-fixture-tool.md) and the
  [human fixture data catalogue](../../operations/human-verification-fixtures.md).
- **Spec:** none; the plan amendment is the package contract. The separate
  [pending evaluation-time proposal](../pending/amend-evaluation-time-and-simulation.md)
  is not part of this package.
- **Kickoff:** 2026-11-21; owner: Project owner; complete.
- **Slices:** (1) CLI/context/manifest/status/verify scaffolding and L0–L2
  through services; implemented 2026-11-21. (2) `ordinary-single` through a
  confirmed appointment, with catalogue, status/verify, tests, and docs;
  implemented 2026-11-21. (3) `clerk-review` and all remaining §4 and §12.1
  scenarios, plus both issue-window probes; implemented 2026-11-21.
- **Status:** <mark class="revision">Complete — all catalogue scenarios
  implemented 2026-11-21; accepted 2026-12-17.</mark>

## 5. Interfaces and sequencing

- P2.0 precedes everything.
- P2.1 and P2.2 run in parallel.
- P2.3 follows both.
- P2.4 precedes P2.6.
- P2.5a follows P2.4; P2.5b follows P2.5a and P2.6.
- P2.7 starts when the first API contract is stable and ships each screen with
  its API, tests, and copy.
- P2.8 runs continuously and closes the phase.
- P2.9 follows P2.7 and is independent of P2.8; it starts only on an explicit
  owner order.

Cross-package interfaces to fix before the dependent package starts:

- **CSV and event contract** (P2.2 → P2.3): template versions, row outcomes,
  dedupe keys, and event application.
- **Attempt and committee contract** (P2.3 → P2.4): active attempts, thesis
  snapshots, supervisor sets, and term/call identity.
- **Committee and appointment contract** (P2.4 → P2.6): member sets, roles,
  availability snapshot, and reuse.
- **Scheduling and appointment contract** (P2.6 → P2.5b/P2.7): appointment
  states, pinning, supersession links, fixed-slot revalidation, schedule reads,
  notification keys and recipients, provisional-versus-firm visibility, and the
  P2.5a pre-scheduling replacement guard.
- **Notification and audit contract** (all → P2.7): every state change writes an
  audit event and every notification is queued in the same transaction.
- **Authorization and student-safe projection** (P2.3/P2.7): object-level
  checks, own-data access, and no reference-data access for students.

Freeze points: the phase contract freezes at plan approval; a package contract
freezes when the package starts. After a freeze, changes need evidence and the
appropriate amendment.

## 6. Data model and migration map

| Package | New or changed entities | Migration notes |
|---|---|---|
| P2.1 | `StudentAcademicState`, `TeacherAvailabilityExclusion`, `Room.concurrent_defences`, `DefenceSlotPattern`, `DefenceSlot`, `RoomBlackout`, per-call parameters on `DefenceCall` | New tables and columns; backfill `concurrent_defences = 1`; no destructive change |
| P2.2 | `RegistrarTaskItem` types and `call_id`, `CsvImportBatch`, `CsvImportRow` | Extend the existing registrar task/event tables; add item and batch tables; backfill defaults; retain Phase 1 rows |
| P2.3 | `EligibilityDecision`, `ThesisAttempt`, `ThesisTermOutcome` | Introduce `ThesisAttempt`; the architecture's `ThesisEnrolment` reference is removed, not migrated; no `PLANNED` state; unique active-attempt constraint; new tables |
| P2.4 | `CommitteeRun`, `Committee`, `CommitteeMember` snapshots and policy fields | New committee tables; no policy table; service projection is a query, not a counter |
| P2.5a/b | `CommitteeIssue`, `CommitteeReplacement`, appointment links | New tables and links; preserve old committees and appointments; migration `0034` adds issue decisions and execution fields |
| P2.6 | `SchedulingRun`, `DefenceAppointment`, slot and room snapshots | New tables `scheduling_run` and `defence_appointment`, appointment-state and source enums, partial unique indexes, and history links; no destructive change. Service-level resource locks protect firm appointments. |
| P2.7 | None | UI and notifications use existing outbox and audit tables |
| P2.8 | None | Documentation and tests only |
| P2.9 | None | CLI, Make, and documentation only; no migrations |

The migration chain is linear from `0020_topic_request_closed_reason`. Each
package adds its own Alembic revision; no package edits a prior revision. The
chain is tested on a fresh database and a populated Phase 1 database.

The architecture's `ThesisEnrolment` references <mark class="revision">were amended to `ThesisAttempt` and `ThesisTermOutcome` in P2.8 (complete 2026-12-17)</mark>. There is no `PLANNED` state and no pre-enrolment attempt row. The service projection is rebuildable; Phase 2 does not add a mutable counter on `Teacher`.

## 7. Authorization and API surface

The permission families in the [planning brief §10](planning-brief.md#10-authorization-proposal)
are the plan baseline. Exact names may change in implementation, but every
endpoint must have an object-level check and an authorization-matrix test.

| Package | Permission focus | Endpoint focus |
|---|---|---|
| P2.1 | `TEACHER_AVAILABILITY_READ/WRITE`, `ROOM_WRITE`, `SLOT_WRITE`, `BLACKOUT_WRITE`, `SCHEDULING_PARAMETER_WRITE` | rooms, slot patterns, slots, blackouts, availability, per-call parameters |
| P2.2 | `ELIGIBILITY_IMPORT`, `ENROLMENT_IMPORT`, `PEOPLE_IMPORT` | registrar tasks, imports, dry-run, apply |
| P2.3 | `ELIGIBILITY_RUN/READ`, `ENROLMENT_READ`, `TERM_CALENDAR_READ` | eligibility runs, attempts, own term calendar |
| P2.4 | `COMMITTEE_READ`, `COMMITTEE_RUN` | committee runs, committees, rule traces |
| P2.5a/b | `COMMITTEE_ISSUE`, `COMMITTEE_ISSUE_DECIDE`, `COMMITTEE_REPLACE` | issues, replacement execution, retry/reject |
| P2.6 | `SCHEDULING_READ/RUN/CONFIRM/MOVE/RESCHEDULE` | scheduling runs, appointments, moves, reschedules |
| P2.7 | Uses the package permissions above | UI and notification delivery |
| P2.8 | Test coverage only | authorization matrix and object-level checks |
| P2.9 | None | CLI/Make only; no API permissions |

Every mutation uses the existing CSRF/origin protection, optimistic versions,
audit, and outbox patterns. Batch apply and scheduling confirmation commit
atomically or record per-item outcomes explicitly.

## 8. Specs and detail closure

Focused specs are just-in-time:

| Spec | Package | Kickoff | Stop condition |
|---|---|---|---|
| [CSV exchange contract](spec-001-csv-exchange.md) and [registrar import bus](spec-002-registrar-import-bus.md) | P2.2 | P2.2 start — done 2026-11-19 | CSV and import-bus contract tests pass |
| [Committee engine and service contract](spec-003-committee-engine.md) | P2.4 | P2.4 start — done 2026-11-19 | Committee acceptance tests pass |
| [Scheduling and CP-SAT contract](spec-004-scheduling-cp-sat.md) | P2.6 | P2.6 start — done 2026-11-20 | Scheduling acceptance tests pass |

P2.9 has no spec; [plan-amend-003](plan-amend-003-human-fixture-tool.md) is its
package contract, with the fixture level/scenario detail in the
[data catalogue](../../operations/human-verification-fixtures.md).

A local detail closes in the package spec or test. It enters the
[detail register](detail-register.md) only if it crosses a package boundary or
must be deferred beyond the package. Defects go to `bugs-NNN`; scope changes go
to `plan-amend-NNN`.

Package planning and technical contracts have separate
homes. This plan records package outcome, boundaries, kickoff, slices, status,
acceptance, and close-out. Specs record only the technical contract. Split a
package's specs when a public exchange contract and an internal implementation
contract have different audiences; P2.2 keeps the CSV contract in spec-001 and
the bus/application contract in spec-002.

The term-outcome fields and the Phase 3/4 hand-off are settled in §2.5; they do
not need a separate spec. The replacement modes are settled in §2.3; the
replacement algorithm is package-local.

## 9. Verification and acceptance

- Unit and integration tests for every package contract.
- Migration from `0020` on fresh and populated databases.
- Authorization matrix and object-level access for every role and endpoint.
- One single-degree and one DDST end-to-end path through scheduling.
- Committee and scheduling load tests at the 320-thesis annual ceiling.
- Visual checks at 390 and 1440 px.
- P2.9 fixture levels and scenarios apply on a migrated database, re-apply idempotently, and pass the data-catalogue verification.
- `make check`, `make visual`, OpenAPI/client drift, and documentation
  freshness.
- The `acceptance.md` record is written only after implementation evidence
  exists and maps each definition-of-done item to evidence.

## 10. Risks, assumptions, and defaults

| Item | Plan default | Review trigger |
|---|---|---|
| CSV apply | Atomic batch with per-row outcomes; invalid rows do not block valid rows | CSV spec or first import test shows a need for all-or-nothing |
| Committee solver | Deterministic backtracking | P2.4 load test exceeds the measured ceiling |
| Scheduling solver | CP-SAT, 300-second default per call | P2.6 load test exceeds the limit |
| Solver image | OR-Tools worker dependency | Measured delta above 400 MB compressed |
| Solver fallback | No alternative solver; diagnostics and manual provisional edits | Operations cannot recover a stuck or unavailable run |
| Calls per term | Both calls created by default | Operations require on-demand creation |
| Availability capacity | `capacity_factor` in `[0, 1]`, minimum factor on overlap | The committee spec finds the factor insufficient |
| Term outcome | Phase 2 creates `PENDING`; Phase 3/4 transition | The Phase 3 hand-off cannot be tested |

## 11. Plan approval checklist

- The phase contract is unchanged, or each change is explicitly recorded.
- Every package has an owner, a contract, interfaces, dependencies, acceptance
  tests, and a detail budget.
- No open phase-level item lacks an owner, a decide-by milestone, and a default.
- Specs are scheduled at package kickoff, not all before approval.
- The [detail register](detail-register.md) has been reviewed and is small.
- The migration chain and the 320-thesis load assumption are accepted.
- The plan is approved by the owner before implementation starts.
