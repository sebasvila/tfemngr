<div class="revision-legend">

<mark class="revision">Revision 2026-11-14: split committee replacement into pre-scheduling and post-scheduling modes; post-scheduling replacement revalidates the existing appointment and does not reschedule other defences automatically.</mark>

</div>

# Phase 2 planning brief — Enrolment, committees, and scheduling

- **Phase:** 2
- **Type:** Planning brief
- **Status:** Draft for review
- **Opened:** 2026-11-14
- **Baseline:** Phase 1 technically complete at schema head `0020_topic_request_closed_reason`
- **Plan:** Not written yet; this brief precedes `plan.md`
- **Related:** [Architecture §16](../../architecture.md#16-delivery-roadmap), §§7.4–7.5, §8.2, §9, §10.1; [application requirements](../../product/source/application.orig.md)

## 1. Outcome

Phase 1 ends when a thesis is `INSCRIBED`. Phase 2 must carry that thesis
through term enrolment, committee appointment, and defence scheduling:

1. the application proposes candidate eligibility from its own data;
2. a clerk exports the candidate list and imports the
   Registrar's Office eligibility decisions;
3. confirmed enrolments create thesis attempts for a term and call;
4. a committee run appoints a valid three-teacher committee, or reports why it
   cannot;
5. a scheduling run appoints a date, time, room, and slot for each defence, or
   reports why it cannot;
6. every transition is authorized, audited, and notified.

The phase does not record the defence act, attendance, evaluations, or results.

### 1.1 Definition — eligibility

In this brief, **eligibility** is the Registrar's Office decision that a
specific student may enrol a specific inscribed thesis in a specific term. It is
an external academic decision; the application records it but does not grant
it.

| Concept | Owner | Meaning |
|---|---|---|
| **Candidate eligibility** | Application | A proposal that a thesis belongs on the term's eligibility export. It is computed from local facts and is not permission to enrol. |
| **Eligibility** | Registrar's Office | The official eligible/not-eligible result for a student, thesis, and term, with a reason and external reference. It is recorded as an inbound registrar event. |
| **Enrolment** | Registrar's Office | The confirmed registration of the student for a term and call. It creates or activates the `ThesisAttempt`; eligibility alone never does. |

**Proposed candidate predicate.** A thesis is a candidate for a term when:

- its status is `INSCRIBED`;
- its primary degree is active; for a DDST this implies both base degrees are
  active under the Phase 1 degree-disable cascade;
- its effective inscription date is at or before the term's
  `inscription_deadline` (the inclusive boundary is the proposed default;
  confirm in D2);
- the student profile is `ACTIVE`;
- if D1 adopts an academic state, that state permits enrolment;
- no non-cancelled attempt exists for the same thesis and term.

Candidate eligibility is a proposal and can change while the term is open. The
Registrar's Office result is authoritative. A negative result prevents the
application from proposing that student for enrolment until a later result
changes it. A confirmed enrolment is the authoritative
registration fact; it creates the attempt if necessary and records its enrolled
state. It is not inferred from candidate eligibility.

Additional-call eligibility is a separate result for the additional call. It
uses the same definition plus the call-specific rules selected in D12; Phase 2
does not infer submission-based additional-call eligibility before the
submission phase exists.

Cross-term and cancelled-attempt rules are settled by D3.

## 2. Phase 1 close-out basis

Phase 1 is treated as finished for planning purposes:

- The last local gate passed with **168 backend tests**, one skipped PostgreSQL
  test, **239 frontend tests**, and **19 visual checks** with three
  project-specific skips.
- The [Phase 1 acceptance record](../phase-1/acceptance.md) records complete
  technical evidence; formal owner and reviewer signatures remain historical
  governance items.
- [bugs-003](../phase-1/bugs-003.md) item 1 is still awaiting reproduction.
- The working notes in `docs/product/source/TOTHINK.md` contain untriaged UI
  observations from human testing.
- The [confidentiality-reasons amendment](../pending/amend-confidentiality-reasons.md)
  remains proposed and unapplied.

These carry-overs do not block Phase 2 planning, but they must be triaged before
the Phase 2 acceptance record is written.

## 3. Current baseline and gaps

### 3.1 What already exists

| Area | Existing capability | Phase 2 gap |
|---|---|---|
| Academic reference | `AcademicYear`, `Term` with inscription and enrolment windows, `DefenceCall` with ordinary/additional kind and submission/defence dates | Rooms, defence slots, blackouts, committee rule version constant, scheduling policy, and scheduling runs |
| People | Student and teacher profiles; teacher full-time flag, areas, and degrees taught; student registrar ID | Student academic state, teacher service counters, and bulk onboarding |
| Thesis | Inscribed thesis, supervisors, degree snapshots, confidentiality status | Attempts with enrolment evidence, and eligibility decisions |
| Registrar | Durable inscription task/event console with idempotency and audit | Generic task items, eligibility/enrolment tasks, inbound batch events, CSV import |
| Authorization | Code-defined permissions and object-level checks | New permission families and role split for committee and scheduling operations |
| Audit/outbox | Transactional audit and notification outbox | New events and bilingual templates |
| Frontend | Shared drawers, tabs, tables, feedback primitives, and visual checks | Registrar bus expansion, committee/scheduling dashboards, room/slot administration |
| Dependencies | No solver dependency | OR-Tools CP-SAT or an approved equivalent for scheduling |

### 3.2 What does not exist

- No `ThesisAttempt`, `Committee`, `Room`, `DefenceSlot`, or
  `DefenceAppointment` table.
- No CSV import/template infrastructure.
- No bulk registrar task header/items.
- No student academic state; only the `ACTIVE`/`DISABLED` profile status exists.
- No fairness or service-history projection for teachers.
- No solver, scheduling worker job, or scheduling diagnostics.
- No committee or scheduling permissions in the authorization catalogue.

## 4. Proposed scope

### 4.1 In scope

- Student academic state and eligibility gates, if decision D1 is accepted.
- Term candidate-eligibility computation, registrar export task, and inbound eligibility
  results.
- Enrolment confirmation through the registrar console or CSV,
  creating or activating attempts idempotently and recording the linked
  `RegistrarEvent`.
- Versioned CSV templates, dry-run validation, apply, per-row outcomes, and
  audit for eligibility, enrolment, and student/teacher onboarding.
- Committee rules defined in code under a version constant,
  candidate generation, batch runs, rule traces, fairness counters, and
  infeasibility diagnostics.
- Committee issue reporting, <mark class="revision">pre-scheduling and post-scheduling replacement modes, privileged approval, diagnostics, and history preservation.</mark>
- Room, slot, and blackout reference data.
- Scheduling policy, CP-SAT batch runs, provisional and firm appointments,
  manual intervention, and diagnostics.
- Ordinary and additional call handling, including committee reuse where
  eligible.
- Role-specific UI for clerks, vice-deans, coordinators, teachers, and
  students.
- Notifications, authorization matrix, migrations, tests, OpenAPI/client,
  architecture and guide updates.

### 4.2 Out of scope

- Manuscripts, submission versions, checks, and approver approval.
- Defence acts, attendance, incidence minutes, evaluations, results, honors,
  public directory, retention, and grade transfer.
- Direct registrar API integration and automated eligibility decisions.
- Corporate OIDC, object storage, and the PostgreSQL replacement path.
- Appeals and general incidences beyond committee issues and replacement.
- Any change to Phase 1 confidentiality reasons except the separate pending
  proposal.

## 5. Proposed work packages

| Package | Deliverable | Depends on |
|---|---|---|
| P2.0 Policy record | Settle D1–D14, write `plan.md`, and create focused specs for CSV and solver policy | — |
| P2.1 Academic state and reference data | Student academic state (if approved), rooms, slots, blackouts, scheduling policy, and administration UI/API. Committee rules are code-defined and need no reference-data UI. | P2.0 |
| P2.2 Registrar bus and CSV | Generic task header/items, eligibility/enrolment/onboarding task types, CSV template/dry-run/apply, idempotent events, audit and error reports | P2.0 |
| P2.3 Eligibility and enrolment | Candidate computation, eligibility export/import, attempts with confirmed enrolment state, ordinary/additional call handling | P2.1, P2.2 |
| P2.4 Committee engine | Candidate generation, hard constraints, fairness objective, batch runs, rule traces, infeasibility tasks, and run console | P2.3 |
| <mark class="revision">P2.5a Committee issues and pre-scheduling replacement</mark> | <mark class="revision">Teacher issue filing, privileged review, committee-only replacement before a firm appointment, supersession, notifications, and history</mark> | P2.4 |
| <mark class="revision">P2.5b Post-scheduling replacement</mark> | <mark class="revision">Fixed-appointment replacement first; optional single-defence move; diagnostics task when no feasible replacement; no cascading reschedule</mark> | <mark class="revision">P2.5a, P2.6</mark> |
| P2.6 Scheduling engine | CP-SAT port, call snapshots, provisional/firm appointments, manual moves, diagnostics, and worker execution | P2.4, P2.1 |
| P2.7 UI and notifications | Registrar console, committee/scheduling dashboards, room/slot admin, student and teacher views, bilingual copy | <mark class="revision">P2.2–P2.6, P2.5b</mark> |
| P2.8 Quality and documentation | Migration from `0020`, invariant and authorization tests, E2E single/DDST flows, load checks, OpenAPI/client, architecture and guides | P2.1–P2.7 |

P2.1 and P2.2 can run in parallel after P2.0. <mark class="revision">Committee assignment (P2.4)
must precede scheduling (P2.6). Pre-scheduling replacement (P2.5a) can follow
P2.4; post-scheduling replacement (P2.5b) follows P2.6 and must not become a
batch rescheduling step.</mark> UI work can start once the first API contract is
stable, but each screen should ship with its API, tests, and copy in the same
increment.

## 6. Decisions needed before plan approval

These decisions change the domain model or policy. They must be settled in
`plan.md` before implementation.

### D1. Student academic state

Should Phase 2 implement the [student academic state proposal](../../product/student-academic-state-proposal.md)?

- **Option A (recommended):** add a small exclusive academic state on top of
  `RecordStatus`, with explicit transitions and capabilities used to gate
  requesting, assignment, acceptance, and enrolment. Keep inscription gated by
  the Registrar's Office.
- **Option B:** gate only enrolment and leave the earlier Phase 1 actions
  unchanged.
- **Option C:** defer the academic state and rely only on registrar eligibility
  results.

Decision affects: student model, authorization, UI copy, error messages, audit,
and eligibility tests.

### D2. Eligibility source of truth

The definition in §1.1 applies: eligibility is the
Registrar's Office decision; the application only proposes candidate
eligibility.

- **Recommended:** the application computes candidate eligibility with the
  predicate in §1.1; the Registrar's Office remains the official decision
  through an inbound eligibility result.
- Alternative: import the eligibility list without computing candidates.

Decision affects: task payloads, CSV columns, and whether the application stores
an eligibility decision per student/term.

### D3. Attempt shape

- **Recommended:** one `ThesisAttempt` per thesis, term, and call.
  Enrolment is the attempt's effective enrolment state,
  with a link to the inbound `RegistrarEvent`; it is not a second entity.
  The ordinary and additional calls are separate attempts; an additional
  attempt reuses the ordinary committee where eligible.
- Alternative: one attempt spanning both calls.

Decision affects: statuses, uniqueness constraints, enrolment-state
transitions, scheduling, and failure handling.

### D4. Registrar bus and CSV contract

- **Recommended:** keep one `RegistrarTask` header with typed `RegistrarTaskItem`
  rows for bulk work; store parsed CSV batch/row outcomes and the file checksum,
  not the raw personal-data file unless retention rules require it.
- Alternative: one task per student (rejected because 320 students would create
  320 console entries) or separate tables per exchange type.
- Required sub-decisions: CSV column sets and template versions, dry-run/apply
  semantics, all-or-nothing versus partial apply, and the retention period for
  import evidence.

### D5. People onboarding in Phase 2

The architecture lists CSV onboarding as Phase 2. Confirm whether Phase 2
includes student and teacher onboarding imports, or whether Phase 2 only
imports eligibility and enrolment and leaves onboarding to a later maintenance
item. **Recommended:** include it, because eligibility and enrolment imports
need reliable student identity data.

### D6. Committee rules

Committee rules are application requirements, not runtime-editable policy.
They live in code under a version constant, for example
`COMMITTEE_POLICY_VERSION = "committee-policy-v1"`. A rule change is a code and
requirements change: reviewed, tested, released, and recorded in the release
notes. Do not create a policy table, policy editor, per-term or per-level policy
selection, or committee-policy administration permission.

One policy version is active per deployment. Existing committees remain valid
after a version change; new runs use the new version and record it. Deploy rule
changes between terms where possible.

Settle the exact rules for:

- the area rules for president, first vocal, and second vocal, including the
  undergraduate/master difference;
- the full-time-professor rule and its snapshot;
- the teacher-degree rule for president and first vocal;
- committee size and the no-supervisor rule;
- the fairness window, role balance, and tie-breaking;
- the policy version identifier and the rule-trace
  format.

The architecture contains the proposed rules; the plan must select one
interpretation and test it. The current text has an apparent first-vocal naming
typo and a deliberate master/undergraduate difference in the second-vocal area
rule.

The architecture's current "policy version for the term
and degree level" wording should be amended to this code-defined model in the
Phase 2 plan.

### D7. Committee solver

- **Recommended:** deterministic backtracking with most-constrained-first
  ordering and explicit repair for Phase 2, behind a `CommitteePlanner` port.
  Keep OR-Tools as the escalation path if the batch exceeds the measured
  ceiling.
- Alternative: use CP-SAT for committees as well as scheduling.

Decision affects: dependency size, determinism, diagnostics, and load tests.

### D8. <mark class="revision">Committee replacement policy and approval</mark>

<div class="revision">

**Recommended:** split replacement into two modes:

- **Pre-scheduling:** committee-only replacement; no appointment constraints.
- **Post-scheduling, fixed appointment (default):** the new member must meet
  the committee rules and be free at the existing slot; the new member must not
  be serving or supervising another defence at that time; check the
  consecutive-service limit; if no candidate exists, create a diagnostics task.
- **Post-scheduling, movable appointment:** optionally move only the affected
  defence; revalidate room, slot, committee, supervisor, and
  consecutive-service constraints; never reschedule other defences
  automatically.
- **No cascading reschedule:** moving other defences to make a replacement
  feasible is out of scope for Phase 2.

Also settle whether a single member or the full committee may be replaced, and
how the old appointment is preserved or superseded.

</div>

Who approves a replacement: the vice-dean, a designated chair, or a clerk
administrator with privileged permission? **Recommended:** vice-dean or an
explicitly designated chair, with a mandatory reason, online revalidation, and
a supersession record. A teacher may file an issue but cannot approve its
replacement.

### D9. Scheduling resources and policy

Settle:

- who creates and disables rooms, slots, and blackouts;
- whether slots belong to a call or a term;
- the maximum consecutive defence acts `K`, availability windows, and whether
  they are global or per call;
- whether appointments are provisional until a clerk confirms the run;
- who may move an appointment manually and what reason is required.

### D10. Scheduling solver

- **Recommended:** add OR-Tools CP-SAT as a worker-only dependency, with a
  fixed seed, time limit, persisted model parameters, and diagnostics. The
  persisted plan is authoritative; no partial commit is allowed.
- Required answers: acceptable image-size increase, fallback behavior when the
  solver is unavailable, and the maximum acceptable run time for the
  320-thesis annual ceiling.

### D11. Defence act boundary

Confirm that Phase 2 stops at a firm `DefenceAppointment` and does **not**
create `DefenceAct`, attendance, evaluations, or result tables. **Recommended:**
stop at appointment; Phase 4 owns the act.

### D12. Additional call and failure handling

Confirm that a failed ordinary submission or a missed call creates a new
attempt, cancels the ordinary appointment, reuses the committee where eligible,
and requires a new enrolment. Confirm what happens to an attempt when a student
suspends, a degree is disabled, or a thesis is cancelled after inscription.

### D13. Phase 1 carry-over triage

Decide whether the open Phase 1 items are fixed before P2.1 or handled as a
small maintenance track during Phase 2:

- bugs-003 item 1 (`/admin/people` medium-width failure) needs the real payload
  and console;
- the untriaged UI notes in `TOTHINK.md` need bug/amendment classification;
- the confidentiality-reasons proposal remains pending and is not required for
  Phase 2 unless the plan reopens confidentiality configuration.

**Recommended:** triage before P2.1, fix the reproducible items, and record the
rest as deferred with a clear owner.

### D14. Data retention and history

Settle retention for CSV imports, committee/scheduling runs, diagnostics,
teacher service history, and appointment changes. Committee and scheduling
history must remain explainable even after a replacement or re-run.

## 7. Phase 1 carry-over

| Item | State | Proposed handling |
|---|---|---|
| [bugs-003](../phase-1/bugs-003.md) item 1 | Open; needs reproduction | Carry into Phase 2 triage; fix when the real payload/console is available |
| `TOTHINK.md` human-testing notes | Untriaged working notes | Classify as bugs or amendments before Phase 2 acceptance |
| [Confidentiality reasons](../pending/amend-confidentiality-reasons.md) | Proposed; unapplied | Keep pending; not a Phase 2 dependency |
| Phase 1 owner/reviewer signatures | Pending governance | Keep historical; do not block Phase 2 planning |
| Phase 1 acceptance evidence | Technical complete | Reconfirm the final gate counts when Phase 2 planning is approved |

## 8. Candidate data model

| Entity | Purpose | Key constraints to settle |
|---|---|---|
| `StudentAcademicState` | Academic condition separate from profile enablement | States, transitions, effective dates, who may change it, reason, version |
| `EligibilityDecision` | Official per-student/term eligibility result returned by the Registrar's Office, not the application's candidate proposal | Source, reason, external reference, whether computed only or stored |
| `ThesisAttempt` | One enrolment and defence cycle, including the effective enrolment state | Thesis, student, term, call, kind, status, registrar reference, enrolment confirmation timestamp, linked `RegistrarEvent`, enrolment source, cancellation reason, unique active attempt rule |
| `CommitteeRun` | Batch appointment process | Term, `policy_version` constant and evaluated parameters, status, diagnostics, run actor |
| `Committee` | Three-teacher committee for an attempt | Run, attempt, status, superseded-by link, `policy_version` and rule snapshots |
| `CommitteeMember` | One role in a committee | Teacher, role, area/degree/full-time snapshots, rule trace |
| `CommitteeIssue` | Teacher-reported incompatibility | Committee/member, teacher, reason, status, resolution link |
| `CommitteeReplacement` | Replacement history | Old/new committee, <mark class="revision">mode (pre/post scheduling), old/new appointment, fixed/moved, reason, approver, revalidation evidence, diagnostics</mark> |
| `Room` | Defence venue | Code, name, capacity, status |
| `RoomBlackout` | Room unavailability | Room, call or time range, reason |
| `DefenceSlot` | Bookable defence time range | Call, starts/ends, capacity or concurrency rule |
| `SchedulingRun` | Batch appointment optimisation | Call, solver/version, parameters, seed, time limit, status, objective, diagnostics |
| `DefenceAppointment` | Date/time/room/slot for a defence | Attempt, committee, run, state, conflict diagnostics, manual-change reason |
| `RegistrarTaskItem` | One row of a bulk task | Task, item type, payload, status, external reference, error |
| `CsvImportBatch` / `CsvImportRow` | Validated bulk exchange evidence | Template version, checksum, uploader, row count, dry-run/apply status, row errors |

There is no `CommitteePolicyVersion` table. The policy version is a code
constant recorded on committee runs and committees; rule changes ship as
application releases.

There is no separate `ThesisEnrolment` table. The confirmed
enrolment is the attempt's effective enrolment state plus the linked
`RegistrarEvent`; the event log is the external evidence and idempotency
record.

The architecture's `ThesisEnrolment` references should be
amended to this model in the Phase 2 plan.

`TeacherServiceCounter` should start as a derived projection from committees and
appointments; do not create a mutable counter until the fairness query is
measured.

## 9. Workflows

### 9.1 Eligibility and enrolment

1. After the enrolment window opens, a clerk or authorized administrator starts
   a candidate-eligibility run for a term.
2. The application selects inscribed theses that satisfy the candidate
   predicate in §1.1.
3. A bulk registrar task is created with one item per candidate; the clerk
   exports the template CSV and performs the check in the Registrar's Office.
4. The clerk uploads the result. A dry run validates columns, IDs, duplicates,
   term/degree membership, and values.
5. Apply records official eligibility results per row. Invalid rows stay visible with
   reasons; the batch does not silently drop them.
6. The registrar confirms enrolments. The clerk applies the enrolment CSV or
   records confirmations individually.
7. Each confirmed enrolment creates or activates a `ThesisAttempt` and records
   the linked `RegistrarEvent`, idempotently. The attempt enters the committee-ready
   state.

### 9.2 Committee appointment

1. After the enrolment period closes, a clerk starts a committee run for the
   term.
2. The engine loads attempts without an active committee, the thesis snapshot,
   teachers, the current code-defined committee rule set, and service history.
3. Hard constraints filter candidates; the solver optimizes fairness and role
   balance.
4. Each committee stores the policy version, member snapshots, and a
   human-readable rule trace.
5. A thesis with no valid committee produces a clerk task with blocking
   constraints. Hard rules are never relaxed silently; a waiver is privileged,
   reasoned, and audited.
6. Late and additional enrolments trigger incremental runs with the same rules.
7. All members and the student are notified.

### 9.3 Committee issue and replacement

<div class="revision">

1. A teacher files an issue against a committee or member with a reason.
2. The vice-dean or designated chair reviews the issue.
3. A replacement request names the affected committee and requests a new member
   or full committee.
4. If no firm appointment exists, replace the committee only and revalidate all
   hard rules, current teacher data, and service limits.
5. If a firm appointment exists, apply the fixed-appointment default: revalidate
   the committee rules, availability at the existing slot, simultaneous
   committee service, supervisor attendance, room/slot fit, and the
   consecutive-service limit. If no candidate exists, create a diagnostics
   task.
6. If policy allows moving the defence, re-solve only the affected committee and
   appointment; revalidate the same constraints. Never reschedule other
   defences automatically.
7. Approval supersedes the old committee and, where applicable, the old
   appointment, preserves history, and notifies all affected actors.
8. The replacement history feeds the teacher service statistics.

</div>

### 9.4 Scheduling

1. Clerks configure rooms, slots, blackouts, and the call policy.
2. A scheduling run loads the call, committees, supervisors, existing
   appointments, and policy.
3. CP-SAT builds the model with hard constraints and the objective.
4. A feasible run produces provisional appointments with diagnostics; a clerk
   reviews and confirms the run into firm appointments.
5. Infeasible or unknown runs produce per-thesis diagnostics and a clerk task.
   No partial plan is committed.
6. Manual moves are privileged, reasoned, revalidated, audited, and notified.
7. A provisional appointment is never presented as a confirmed defence date.

### 9.5 Additional call

- A new attempt is created in the additional call.
- The ordinary appointment is cancelled.
- The ordinary committee is reused where members remain eligible and available;
  otherwise an online replacement runs.
- The additional call has its own slots and room restrictions.

## 10. Authorization proposal

| Actor | Phase 2 responsibilities |
|---|---|
| `CLERK_PLAIN` | Run and complete normal eligibility, enrolment, committee, and scheduling tasks; upload CSVs |
| `CLERK_ADMIN` | Same as plain clerk, plus scheduling-policy/reference administration, import reprocessing, and privileged corrections |
| `VICEDEAN` | Approve committee replacement/waiver decisions; read oversight dashboards |
| `DEGREE_COORDINATOR` | Read committees and service summaries for the degrees in scope; no scheduling edits |
| `TEACHER` | File committee issues; view own committee service and appointments |
| `STUDENT` | View own eligibility, enrolment, attempt, committee, and appointment |
| `SUPERUSER` | Configure scheduling policy, perform audited overrides, and recover stuck runs |

Proposed permission families:

```text
ELIGIBILITY_RUN, ELIGIBILITY_READ, ELIGIBILITY_IMPORT
ENROLMENT_READ, ENROLMENT_IMPORT
COMMITTEE_READ, COMMITTEE_RUN, COMMITTEE_ISSUE, COMMITTEE_REPLACE
SCHEDULING_READ, SCHEDULING_RUN, SCHEDULING_CONFIRM, SCHEDULING_MOVE
ROOM_WRITE, SLOT_WRITE, SCHEDULING_POLICY_WRITE
```

Committee rules are code-defined; there is no
committee-policy administration permission.

Exact names may change, but object-level checks and the authorization matrix
must cover every role and every endpoint.

## 11. API surface (candidate)

```text
POST /terms/{term_id}/eligibility-runs
GET  /terms/{term_id}/eligibility
GET  /registrar/tasks
POST /registrar/tasks/{task_id}/claim
POST /registrar/tasks/{task_id}/complete
POST /registrar/tasks/{task_id}/items/{item_id}/complete
GET  /registrar/imports
POST /registrar/imports
POST /registrar/imports/{import_id}/validate
POST /registrar/imports/{import_id}/apply

GET  /theses/{thesis_id}/attempts
GET  /attempts/{attempt_id}
POST /attempts/{attempt_id}/cancel

POST /terms/{term_id}/committee-runs
GET  /committee-runs/{run_id}
GET  /committees/{committee_id}
POST /committees/{committee_id}/issues
<mark class="revision">POST /committees/{committee_id}/replacements
GET  /committee-replacements/{replacement_id}</mark>
POST /committee-replacements/{replacement_id}/approve

GET|POST /rooms
GET|POST /defence-calls/{call_id}/slots
GET|POST /defence-calls/{call_id}/blackouts
POST /defence-calls/{call_id}/scheduling-runs
GET  /scheduling-runs/{run_id}
POST /scheduling-runs/{run_id}/confirm
POST /defence-appointments/{appointment_id}/move
POST /defence-appointments/{appointment_id}/cancel
```

Enrolment is represented on the attempt, so there is no separate
enrolment resource.

Every mutation must use the existing CSRF/origin protection, optimistic
versions, audit, and outbox patterns. Batch apply and scheduling confirmation
must commit atomically or record per-item outcomes explicitly.

## 12. Invariants and test focus

- An enrolled attempt belongs to one thesis, one term, and one call.
- A student cannot have two active attempts for the same thesis and term.
- Candidate eligibility is not official eligibility; official eligibility is not enrolment.
- The enrolment event and the attempt's enrolment state are idempotent by external reference/dedupe key.
- A committee has exactly three distinct eligible teachers and no supervisor.
- Hard committee rules are never relaxed without a reasoned audited waiver.
- The committee rule version recorded on a run, and the member snapshots, are immutable once used.
- A replacement preserves the old committee and revalidates against current
  data.
- <mark class="revision">A post-scheduling replacement also revalidates the existing
  appointment: no simultaneous committee service or supervisor attendance,
  room/slot fit, and the consecutive-service limit. If no feasible candidate
  exists, create a diagnostics task; do not reschedule other defences
  automatically.</mark>
- A defence appointment fits one slot and one room and never double-books a
  committee member or thesis supervisor.
- A scheduling run commits no partial plan.
- A manual move is revalidated, audited, and notified.
- An appointment is not firm until the run or move is confirmed.
- Additional-call reuse of a committee is revalidated.
- Every state change is audited and every notification is written to the
  outbox in the same transaction.

Test focus:

- migration from `0020` on fresh and populated databases;
- CSV template versions, dry-run, duplicate rows, unknown IDs, partial failure,
  and re-upload idempotency;
- eligibility deadline and degree-active rules;
- attempt enrolment-state tests;
- committee hard/soft constraints, fairness, and infeasibility;
- <mark class="revision">pre-scheduling replacement, fixed-appointment post-scheduling
  replacement, no-candidate diagnostics, optional single-defence move, and no
  cascading reschedule;</mark>
- scheduling constraints, stale snapshot revalidation, solver time limit,
  infeasible/unknown status, and no partial commit;
- authorization matrix and object-level access for all roles;
- one single-degree and one DDST end-to-end path through scheduling;
- frontend unit and visual checks at 390 and 1440 px;
- load test at the 320-thesis annual ceiling;
- `make check`, `make visual`, OpenAPI/client drift, and documentation
  freshness.

## 13. Definition of done (draft)

Phase 2 is complete when:

- inscribed theses can be proposed as candidates, exported, and confirmed as eligible and
  enrolled;
- confirmed enrolments create attempts with idempotent registrar evidence;
- every enrolled attempt can receive a valid committee or an explicit
  diagnostics task;
- committee issues and replacements preserve history and revalidate all rules<mark class="revision">, including the existing appointment constraints after scheduling</mark>;
- every committee can receive a firm defence appointment or an explicit
  diagnostics task;
- rooms, slots, blackouts, and scheduling policy are administrable;
- no hard constraint is relaxed silently, and manual intervention is audited;
- all affected actors are notified;
- the migration chain works on fresh and populated databases;
- `make check` and `make visual` pass;
- architecture, authorization, API, database, and operational documentation
  reflect the implemented behavior.

## 14. Proposed planning sequence

1. Review this brief and settle D1–D14.
2. Write `plan.md` with the selected policies and work packages.
3. Write focused specs for:
   - the CSV/task contract and template versions;
   - the committee rules and rule trace;
   - the scheduling model and CP-SAT constraints.
4. Approve the plan and add its work packages to the delivery index.
5. Start P2.1 and P2.2 in parallel.
6. Add the Phase 2 acceptance record only after implementation evidence exists.

## 15. Source traceability

| Phase 2 concern | Source |
|---|---|
| Eligibility, enrolment, attempts | [Architecture §7.4, §8.2](../../architecture.md#74-enrolment-and-committees); [application requirements, Thesis Enrolment](../../product/source/application.orig.md) |
| Registrar bus and CSV | [Architecture §10.1](../../architecture.md#101-registrar-bridge) |
| Committee rules | [Architecture §9](../../architecture.md#9-committee-appointment-engine); [application requirements, About the Committee](../../product/source/application.orig.md) |
| Scheduling | [Architecture §7.5, §9.7](../../architecture.md#75-defence-scheduling-and-act); [application requirements, Defence appointment](../../product/source/application.orig.md) |
| Student academic state | [Student academic state proposal](../../product/student-academic-state-proposal.md) |
| Phase 1 baseline | [Phase 1 plan](../phase-1/plan.md); [Phase 1 acceptance](../phase-1/acceptance.md) |
| Style and UI rules | [Frontend style guide](../../guides/frontend-style-guide.md) |
| Authorization | [Authorization model](../../guides/authorization-model.md) |
