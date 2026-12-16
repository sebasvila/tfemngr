<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 38 | 2026-11-29 | Aligned the registrar workflow with Observation 4: one Registrar actions resource for individual consignations and corrections, optional candidate CSV prefills, bulk inscription over existing tasks, transport-only academic batches, and singular-only corrections. | `b68f918` |
| 37 | 2026-11-24 | Recorded plan-amend-006 in D8: replacement approval is removed; the vice-dean decides issues, acceptance executes a single-member replacement, and clerk administrators own retry/reject and exceptional replacements. | — |
| 36 | 2026-11-21 | Recorded plan-amend-002: self-scoped committee issues and the call-scoped `K`-week filing cutoff. | — |
| 35 | 2026-11-19 | Recorded the documentation-placement rule: package planning stays in `plan.md`, specs are contract-only, and public exchange contracts are split from internal implementation contracts. Refreshed the stale plan pointers. | — |
| 34 | 2026-11-18 | Adopted the Phase 2 detail-control working agreement; froze D1–D18, D18a, and D18b as the phase contract; routed remaining plan/spec details to the detail register and just-in-time package specs. | `03f1bb8` |
| 33 | 2026-11-18 | Accepted D12; confirmed the TFE double-call `NO_DEFENCE`/`NP` rule, assigned the `NP` decision to the Academic Administration as a *sua sponte* decision, and aligned the responsible-evaluator exception. | `56e6598` |
| 32 | 2026-11-17 | Attempts are created only when the Registrar's Office confirms enrolment for their call; removed the pre-enrolment `PLANNED` state, made late ordinary enrolment a create when no attempt exists, and kept re-enrolment after cancellation as the only reactivation. | `Pending` |
| 31 | 2026-11-17 | Editorial cleanup: removed accumulated revision highlights, aligned Phase 2/Phase 3 ownership of automatic additional-call eligibility, reconciled accepted-decision details across the brief, reconciled D12 with the evaluation-results guide, clarified approved-for-defence wording, no thesis reuse, additional-call enrolment, term grouping, and recorded the pending TFE double-call NP decision. | `Pending` |
| 30 | 2026-11-17 | Simplified late ordinary enrolment to a single pre-deadline cutoff and made additional-call eligibility automatic from the ordinary attempt status; no separate Registrar's Office eligibility result. | `940ec96` |
| 29 | 2026-11-16 | Cleaned up accepted-decision wording: D1/D2/D4/D6/D8/D14 consistency, retention scope, and Registrar's Office terminology. | `adcdf13` |
| 28 | 2026-11-16 | Accepted D9: intensional slot patterns, one slot per defence appointment, slot-based blackouts, room concurrency, and per-call K. | `9901a81` |
| 27 | 2026-11-16 | Accepted D17: late ordinary enrolment cutoff at the ordinary submission deadline, eligibility reconciliation, incremental committee/scheduling runs, and no late or additional-call path after cutoff. | `a38be8f` |
| 26 | 2026-11-16 | Accepted D15: call-scoped student term calendar, `/me/term-calendar`, eligible-only email, and supersede on correction or revocation. | `250fd74` |
| 25 | 2026-11-16 | Documented the proposed D12 policy package: phase boundary, attempt lifecycle, term outcome, administrative cases, and actors; D12 remains pending. | `ae16401` |
| 24 | 2026-11-16 | Accepted D18a and D18b: additional-call enrolment is ordinary enrolment with a call-scoped window, and the term workflow is call-first. | `f7ca079` |
| 23 | 2026-11-16 | Accepted D13: dismissed bugs-003 item 1, pruned non-delivery working notes from the carry-over, and recorded pending proposals as owner-managed. | `6e0f575` |
| 22 | 2026-11-16 | Documented the proposed call-first term workflow and separated additional-call enrolment from late enrolment; model not accepted. | `cd6e88c` |
| 21 | 2026-11-16 | Documented D12 academic principles and open questions; D12 remains pending. | `216404e` |
| 20 | 2026-11-16 | Accepted D16 availability exclusions; added the availability-adjusted fairness conclusion to refine during phase planning. | `49a02fa` |
| 19 | 2026-11-16 | Accepted D14: one five-year academic/teacher-service window, no legal holds, and short notification/delivery retention. | `e4d761c` |
| 18 | 2026-11-15 | Accepted D6; updated the pending decision set to D9 and D12–D17. | `cee0535` |
| 17 | 2026-11-15 | Made historical service and attendance reporting role-neutral; roles remain for committee validity, rule trace, replacement, and act organization. | `08b403d` |
| 16 | 2026-11-15 | Annotated that the additional-call graft into the main workflow is a D17 blocker and must be decided before planning the phase. | `27d62e1` |
| 15 | 2026-11-15 | Added D17 for the late-enrolment policy and incremental runs; marked it pending deep study and confirmation. | `19d73d1` |
| 14 | 2026-11-15 | Clarified that committee assignment does not notify; actors are notified only when the defence appointment is confirmed (firm). | `1cf233e` |
| 13 | 2026-11-15 | Added term/call teacher availability exclusions for committee assignment and replacement, with privacy, authorization, snapshots, and diagnostics. | `ae6901c` |
| 12 | 2026-11-15 | Corrected the eligibility-run timing to after the inscription deadline and before the enrolment window opens. | `8a31645` |
| 11 | 2026-11-15 | Changed room scheduling from one defence per room to a configurable simultaneous-defence limit; removed seat capacity and clarified slot concurrency. | `92ed992` |
| 10 | 2026-11-15 | Accepted D1–D5, D7, D8, D10, and D11; recorded D6, D9, D12–D15 as pending. | `1950ee9` |
| 9 | 2026-11-15 | Added the student-safe term calendar and explicit inscription-deadline and enrolment-window visibility in My Thesis, the eligibility email, and the API. | `bba8b12` |
| 8 | 2026-11-15 | Recorded the student-facing official-eligibility milestone, thesis flowchart and events-list update, and email notification, including idempotency and correction handling. | `fdac351` |
| 7 | 2026-11-15 | Defined the Phase 2 service-obligation fairness measure and the Phase 4/5 transition to completed service obligations and participation reporting; added cross-phase obligations. | `dbad363` |
| 6 | 2026-11-15 | Defined provisional and confirmed (firm) appointment states, their visibility, notification and pinning rules, and the additive extension point for future states such as a committee-issue cutoff. | `f060eea` |
| 5 | 2026-11-14 | Split committee replacement into pre-scheduling and post-scheduling modes; post-scheduling replacement revalidates the existing appointment and does not reschedule other defences automatically. | `43bf178` |
| 4 | 2026-11-14 | Collapsed `ThesisEnrolment` into `ThesisAttempt`; enrolment is an attempt state linked to the inbound `RegistrarEvent`. | `1dfa173` |
| 3 | 2026-11-14 | Simplified committee policy to a code-defined rule set with a recorded version and rule trace; removed the persisted policy-version entity. | `6e18061` |
| 2 | 2026-11-14 | Defined eligibility and separated candidate eligibility, the Registrar's Office decision, and enrolment. | `db1e405` |
| 1 | 2026-11-14 | New document. | `ef197ac` |

# Phase 2 planning brief — Enrolment, committees, and scheduling

- **Phase:** 2
- **Type:** Planning brief
- **Status:** Phase-level decisions accepted and frozen; implementation follows the approved plan and package contracts.
- **Opened:** 2026-11-14
- **Baseline:** Phase 1 technically complete at schema head `0020_topic_request_closed_reason`
- **Plan:** [plan.md](plan.md) — approved 2026-11-18.
- **Related:** [Architecture §16](../../architecture.md#16-delivery-roadmap), §§7.4–7.5, §8.2, §9, §10.1; [application requirements](../../product/source/application.orig.md); [detail-control working agreement](detail-control.md), [detail register](detail-register.md)

## 1. Outcome

Phase 1 ends when a thesis is `INSCRIBED`. Phase 2 must carry that thesis
through term enrolment, committee appointment, and defence scheduling:

1. the application proposes candidate eligibility from its own data;
2. a clerk exports the candidate list and imports the
   Registrar's Office eligibility decisions, which update the student's
   timeline and trigger the eligibility email;
3. confirmed enrolments create thesis attempts for a term and call;
4. a committee run appoints a valid three-teacher committee, or reports why it
   cannot;
5. a scheduling run appoints a slot and room for each defence, or
   reports why it cannot;
6. every transition is authorized and audited, and the required notifications are queued.

The phase does not record the defence act, attendance, evaluations, or results.

### 1.1 Definition — eligibility

In this brief, **eligibility** is the Registrar's Office decision that a
specific student may enrol a specific inscribed thesis in a specific term. It is
an external academic decision; the application records it but does not grant
it.

| Concept | Owner | Meaning |
|---|---|---|
| **Candidate eligibility** | Application | A proposal that a thesis belongs on the term's eligibility export. It is computed from local facts and is not permission to enrol. |
| **Eligibility** | Registrar's Office | The official eligible/not-eligible result for a student, thesis, and term, with a reason and external reference. It is recorded as an inbound `RegistrarEvent`. |
| **Enrolment** | Registrar's Office | The confirmed registration of the student for a term and call. It creates the `ThesisAttempt`; eligibility alone never does. |

An official eligibility result is also a student-facing fact. When the Registrar's
Office marks the student eligible, the thesis flowchart and events list record the
milestone and the student receives an email with the next step: official
enrolment. Candidate eligibility never triggers the milestone or the email.

The student's term calendar shows the relevant inscription deadline and
official enrolment window in My Thesis and the eligibility email; see §9.1.2.

**Proposed candidate predicate.** A thesis is a candidate for a term when:

- its status is `INSCRIBED`;
- its primary degree is active; for a DDST this implies both base degrees are
  active under the Phase 1 degree-disable cascade;
- its effective inscription date is at or before the term's
  `inscription_deadline` (the inclusive boundary is the default);
- the student profile is `ACTIVE`;
- the student's academic state permits enrolment;
- no active attempt exists for the same thesis and term; D12 defines the
  active and terminal statuses.

Candidate eligibility is a proposal and can change while the term is open. The
Registrar's Office result is authoritative. A negative result prevents the
application from proposing that student for enrolment until a later result
changes it. A confirmed enrolment is the authoritative
registration fact; it creates the attempt and records its enrolled
state. It is not inferred from candidate eligibility.

Additional-call eligibility is automatic. A student with an ordinary attempt
and no approved submission by the ordinary submission deadline becomes eligible
to enrol in the additional call. No separate Registrar's Office eligibility
result is required; the Phase 3 worker sets the automatic eligibility at the
deadline. Additional-call enrolment remains a Registrar's Office confirmation.
Phase 2 exposes the additional call but does not infer the submission status
before Phase 3. Late ordinary enrolment and its incremental committee/scheduling
behaviour are governed by D17. The additional call is part of the call-first
general workflow accepted in D18b.

Attempt shape is settled by D3; cancellation and failure handling are
governed by D12.

## 2. Phase 1 close-out basis

Phase 1 is treated as finished for planning purposes:

- The last local gate passed with **168 backend tests**, one skipped PostgreSQL
  test, **239 frontend tests**, and **19 visual checks** with three
  project-specific skips.
- The [Phase 1 acceptance record](../phase-1/acceptance.md) records complete
  technical evidence; formal owner and reviewer signatures remain historical
  governance items.
- [bugs-003](../phase-1/bugs-003.md) item 1 is dismissed by the owner and
  cross-referenced to [bugs-005](../phase-1/bugs-005.md) item 5.
- The [confidentiality-reasons amendment](../pending/amend-confidentiality-reasons.md)
  remains proposed; pending proposals are owner-managed and do not block
  Phase 2.

The dismissed item and owner-managed proposals do not block Phase 2 planning.
The Phase 2 acceptance record revisits a pending proposal only if the owner
activates it; formal Phase 1 owner and reviewer signatures remain historical
governance items.

## 3. Current baseline and gaps

### 3.1 What already exists

| Area | Existing capability | Phase 2 gap |
|---|---|---|
| Academic reference | `AcademicYear`, `Term` as a logical grouping with inscription and enrolment windows, `DefenceCall` with ordinary/additional kind and submission/defence dates | Call-scoped enrolment windows, rooms, slot patterns, generated slots, slot-based blackouts, committee rule version constant, per-call scheduling parameters, and scheduling runs |
| People | Student and teacher profiles; teacher full-time flag, areas, and degrees taught; student academic record ID | Student academic state, teacher availability exclusions, teacher service projection, and bulk onboarding |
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
- No bulk `RegistrarTask` header/items.
- No student academic state; only the `ACTIVE`/`DISABLED` profile status exists.
- No fairness or service-history projection for teachers.
- No solver, scheduling worker job, or scheduling diagnostics.
- No committee or scheduling permissions in the authorization catalogue.

## 4. Proposed scope

### 4.1 In scope

- Student academic state and eligibility gates.
- Term candidate-eligibility computation,
  Registrar's Office export task, and inbound eligibility
  results.
- Student-facing official-eligibility milestone, thesis flowchart and events-list
  update, and email notification.
- Student-safe term calendar with the inscription deadline and enrolment
  window in My Thesis, Home, and the eligibility email.
- Enrolment confirmation through the clerk console or CSV,
  creating attempts idempotently and recording the linked
  `RegistrarEvent`.
- Versioned CSV templates, dry-run validation, apply, per-row outcomes, and
  audit for eligibility, enrolment, and student/teacher onboarding.
- Committee rules defined in code under a version constant,
  candidate generation, batch runs, rule traces,
  fairness service measure, and infeasibility diagnostics.
- Committee issue reporting, pre-scheduling and post-scheduling replacement
  modes, privileged approval, diagnostics, and history preservation.
- Term/call teacher availability exclusions for committee assignment and
  replacement.
- Room, call-scoped slot pattern, generated slot, and slot-based blackout reference data.
- Foundation scheduling policy, per-call K and concurrency caps, CP-SAT batch
  runs, provisional and confirmed (firm) appointments, provisional edits and
  confirmed reschedules, manual intervention, and diagnostics.
- Ordinary and additional call handling with call-scoped enrolment windows,
  including committee reuse where eligible.
- Role-specific UI for clerks, vice-deans, coordinators, teachers, and
  students.
- Notifications, authorization matrix, migrations, tests, OpenAPI/client,
  architecture and guide updates.

### 4.2 Out of scope

- Manuscripts, submission versions, checks, and approver approval.
- Defence acts, attendance, incidence minutes, evaluations, results, honors,
  public directory, retention purge/export, and grade transfer.
- Direct Registrar's Office API integration and automated eligibility
  decisions.
- Corporate OIDC, object storage, and the PostgreSQL replacement path.
- Appeals and general incidences beyond committee issues and replacement.
- Any change to Phase 1 confidentiality reasons except the separate pending
  proposal.

## 5. Proposed work packages

| Package | Deliverable | Depends on |
|---|---|---|
| P2.0 Policy record | Record the accepted decisions D1–D18, D18a, and D18b; adopt the detail-control working agreement; write `plan.md` as the package map and package contracts. Focused specs are written at package kickoff, not here. | — |
| P2.1 Academic state and reference data | Student academic state, teacher availability exclusions and administration, rooms and their simultaneous-defence limits, call-scoped slot patterns, generated slots, slot blackouts, per-call scheduling parameters, and administration UI/API. Committee rules are code-defined and need no reference-data UI. | P2.0 |
| P2.2 Registrar bus and CSV | Generic task header/items, ordinary eligibility/enrolment/onboarding task types, CSV template/dry-run/apply, idempotent events, audit and error reports; additional-call eligibility is automatic and needs no separate Registrar's Office task type or import | P2.0 |
| P2.3 Eligibility and enrolment | Candidate computation, ordinary eligibility export/import, student eligibility milestone and notification, student term calendar and deadline read model, attempts with confirmed enrolment state, additional-call eligibility field and Phase 3 worker hook, ordinary/additional call handling with call-scoped enrolment windows | P2.1, P2.2 |
| P2.4 Committee engine | Candidate generation, availability exclusions, hard constraints, fairness objective, call-scoped batch runs, rule traces, infeasibility tasks, and run console | P2.3 |
| P2.5a Committee issues and pre-scheduling replacement | Teacher issue filing, privileged review, committee-only replacement before a firm appointment, availability revalidation, supersession, notifications, and history | P2.4 |
| P2.5b Post-scheduling replacement | Fixed-appointment replacement first; optional single-defence move; availability revalidation; diagnostics task when no feasible replacement; no cascading reschedule | P2.5a, P2.6 |
| P2.6 Scheduling engine | CP-SAT port, slot-pattern snapshots, per-call K and concurrency caps, provisional and confirmed (firm) appointments, provisional edits and confirmed reschedules, diagnostics, and worker execution | P2.4, P2.1 |
| P2.7 UI and notifications | Registrar console, committee/scheduling dashboards, teacher availability admin, room concurrency/slot-pattern admin, student eligibility timeline and email, student term calendar and deadline display, student and teacher views, bilingual copy | P2.2–P2.6, P2.5b |
| P2.8 Quality and documentation | Migration from `0020`, invariant and authorization tests, E2E single/DDST flows, load checks, OpenAPI/client, architecture and guides | P2.1–P2.7 |

P2.1 and P2.2 can run in parallel after P2.0. Committee assignment (P2.4)
must precede scheduling (P2.6). Pre-scheduling replacement (P2.5a) can follow
P2.4; post-scheduling replacement (P2.5b) follows P2.6 and must not become a
batch rescheduling step. UI work can start once the first API contract is
stable, but each screen should ship with its API, tests, and copy in the same
increment.

## 6. Decision record

These decisions change the domain model or policy. All are accepted; D12 was accepted on 2026-11-18. D1–D18, D18a, and D18b are frozen as the phase contract. Details marked “plan/spec work” are implementation items, not open decisions; no new `D#` is added unless a phase contract term changes. Remaining cross-package or deferred details are tracked in the [detail register](detail-register.md); package-local details close in the package spec or test.

**Decision status (2026-11-18):**

| Decision | Status |
|---|---|
| D1 Student academic state | Accepted — Option A |
| D2 Eligibility source of truth | Accepted — recommended |
| D3 Attempt shape | Accepted — recommended |
| D4 Registrar bus and CSV contract | Accepted — recommended; CSV details remain plan/spec work |
| D5 People onboarding | Accepted — include |
| D6 Committee rules | Accepted — code-defined rules; role-neutral service and fairness |
| D7 Committee solver | Accepted — recommended |
| D8 Committee replacement | Accepted — recommended |
| D9 Scheduling resources and states | Accepted — slot-pattern model; one slot per appointment; room concurrency; per-call K |
| D10 Scheduling solver | Accepted — recommended |
| D11 Defence act boundary | Accepted — recommended |
| D12 Additional call and failure handling | Accepted — attempt creation, term outcome, and Academic Administration `NP` decision confirmed |
| D13 Phase 1 carry-over triage | Accepted — item 1 dismissed; pending proposals owner-managed |
| D14 Data retention and history | Accepted — five-year academic/service window; no legal holds; 30/60/90-day notification retention |
| D15 Student-facing term calendar | Accepted — call-scoped calendar; `/me/term-calendar`; eligible-only email; supersede on correction |
| D16 Teacher availability exclusions | Accepted — availability exclusions; fairness-capacity adjustment to refine in plan.md |
| D17 Late ordinary enrolments and incremental runs | Accepted — pre-deadline cutoff; automatic additional-call eligibility; incremental runs |
| D18a Additional-call enrolment model | Accepted — ordinary enrolment for the additional call; call-scoped window; no late path |
| D18b Call-first term workflow | Accepted — one call-parameterized term workflow |

### D1. Student academic state

**Decision (2026-11-15): Option A; revised 2026-12-16.**

<mark class="revision">Post-acceptance decision (2026-12-16): the six-state academic state was retired. The implementation keeps only a clerk-controlled **topic-request access** gate (`ALLOWED` / `BLOCKED`) for creating a new topic request. Existing work continues, Registrar facts remain authoritative, and no other action is gated. See [bugs-008 observation 5](bugs-008.md#observation-5--academic-state-needs-an-explicit-policy-and-consequence-model). The original Option A text below is retained as history.</mark>

Phase 2 implements the [student academic state proposal](../../product/student-academic-state-proposal.md).

- **Option A (selected):** add a small exclusive academic state on top of
  `RecordStatus`, with explicit transitions and capabilities used to gate
  requesting, assignment, acceptance, and enrolment. Keep inscription gated by
  the Registrar's Office.
- **Option B (not selected):** gate only enrolment and leave the earlier Phase 1 actions
  unchanged.
- **Option C (not selected):** defer the academic state and rely only on Registrar's Office
  eligibility results.

Decision affects: student model, authorization, UI copy, error messages, audit,
and eligibility tests.

### D2. Eligibility source of truth

**Decision (2026-11-15): Recommended option accepted.**

The definition in §1.1 applies: eligibility is the
Registrar's Office decision; the application only proposes candidate
eligibility. The official eligible result also drives the student
timeline milestone and email; candidate eligibility does not.

- **Recommended:** the application computes candidate eligibility with the
  predicate in §1.1; the Registrar's Office remains the official decision
  through an inbound eligibility result.
- Alternative: import the eligibility list without computing candidates.

Decision affects: task payloads, CSV columns, and
the stored official eligibility result.

### D3. Attempt shape

**Decision (2026-11-15): Recommended option accepted.**

- **Recommended:** one `ThesisAttempt` per thesis, term, and call.
  Enrolment is the attempt's effective enrolment state,
  with a link to the inbound `RegistrarEvent`; it is not a second entity.
  The ordinary and additional calls are separate attempts; an additional
  attempt reuses the ordinary committee where eligible.
- Alternative: one attempt spanning both calls.

Decision affects: statuses, uniqueness constraints, enrolment-state
transitions, scheduling, and failure handling.

### D4. Registrar bus and CSV contract

**Decision (2026-11-15): Recommended option accepted;
CSV columns, dry-run semantics, and partial-apply behaviour remain
plan/spec work. Retention follows D14.**

- **Recommended:** keep one `RegistrarTask` header with typed `RegistrarTaskItem`
  rows for bulk work; store parsed CSV batch/row outcomes and the file checksum,
  not the raw personal-data file; D14 governs retention.
- Alternative: one task per student (rejected because 320 students would create
  320 console entries) or separate tables per exchange type.
- Required sub-decisions: CSV column sets and template versions, dry-run/apply
  semantics, and all-or-nothing versus partial apply. Retention follows D14:
  raw files are deleted after apply and verification; metadata, checksum, row
  outcomes, and errors are kept.

### D5. People onboarding in Phase 2

**Decision (2026-11-15): Include student and teacher onboarding in Phase 2.**

Phase 2 includes student and teacher onboarding imports. The architecture lists
CSV onboarding as Phase 2, and eligibility and enrolment imports need reliable
student identity data.

### D6. Committee rules

**Decision (2026-11-15): Accepted.**

Committee rules are application requirements, not runtime-editable policy.
They live in code under a version constant, for example
`COMMITTEE_POLICY_VERSION = "committee-policy-v1"`. A rule change is a code and
requirements change: reviewed, tested, released, and recorded in the release
notes. Do not create a policy table, policy editor, per-term or per-level policy
selection, or committee-policy administration permission.

One policy version is active per deployment. Existing committees remain valid
after a version change; new runs use the new version and record it. Deploy rule
changes between terms where possible.

The plan must settle the exact rules for:

- the area rules for president, first vocal, and second vocal, including the
  undergraduate/master difference;
- the full-time-professor rule and its snapshot;
- the teacher-degree rule for president and first vocal;
- committee size and the no-supervisor rule;
- the fairness window and tie-breaking; role is not a service or fairness
  dimension;
- what counts as service for fairness: committee service obligations, not
  attendance; Phase 2 uses current effective obligations and Phase 4 switches
  to completed obligations; how absence is treated in reporting versus
  fairness;
- the policy version identifier and the rule-trace
  format.

The architecture contains the proposed rules; the plan must select one
interpretation and test it. The current text has an apparent first-vocal naming
typo and a deliberate master/undergraduate difference in the second-vocal area
rule.

The architecture's current "policy version for the term
and degree level" wording should be amended to this code-defined model in the
Phase 2 plan.

Role (president, first vocal, second vocal) remains a committee-validity,
rule-trace, replacement, and act-organization attribute. It is not a service,
workload, or fairness dimension. Teacher service and attendance statistics
aggregate by teacher across roles; do not add role-specific counters or
role-balance fairness.

The architecture's “fair distribution of president vs vocal roles” soft
constraint and any role-specific service reporting must be removed or amended.

### D7. Committee solver

**Decision (2026-11-15): Recommended option accepted.**

- **Recommended:** deterministic backtracking with most-constrained-first
  ordering and explicit repair for Phase 2, behind a `CommitteePlanner` port.
  Keep OR-Tools as the escalation path if the batch exceeds the measured
  ceiling.
- Alternative: use CP-SAT for committees as well as scheduling.

Decision affects: dependency size, determinism, diagnostics, and load tests.

### D8. Committee replacement policy and approval

**Decision (2026-11-15): Recommended option accepted; single-member versus full-committee replacement and old-appointment history remain plan/spec details.**

**Replacement modes:**

- **Pre-scheduling:** committee-only replacement; no appointment constraints.
- **Post-scheduling, fixed appointment (default):** the new member must meet
  the committee rules and be free at the existing slot; the new member must not
  be serving or supervising another defence at that time; check the
  per-call consecutive-slot limit `K`; if no candidate
  exists, create a diagnostics task.
- **Post-scheduling, movable appointment:** optionally move only the affected
  defence; revalidate room, slot, committee, supervisor, and the per-call
  consecutive-slot limit `K`; never reschedule other defences automatically.
- **No cascading reschedule:** moving other defences to make a replacement
  feasible is out of scope for Phase 2.

Approval is by the vice-dean or an explicitly designated chair, with a
mandatory reason, online revalidation, and a supersession record. A teacher may
file an issue but cannot approve its replacement.

Amended 2026-11-24 by
[plan-amend-006](../../delivery/phase-2/plan-amend-006-committee-issue-replacement-execution.md):
the separate replacement-approval step is removed. The vice-dean accepts or
dismisses issues; acceptance creates and executes a single-member replacement.
Clerk administrators own retry/reject and exceptional replacements. The
remaining replacement modes, revalidation, and supersession rules in this
decision still apply.

### D9. Scheduling resources, appointment states, and moves

**Decision (2026-11-16): Accepted.**

**Slot model.**

- Slots are defined intensionally by a call-scoped `DefenceSlotPattern`:
  start time, end time, slot size, and applicable dates. The pattern applies to
  each day in the call's defence period, with optional excluded dates. All
  slots have the same size, equal to one defence act.
- Concrete `DefenceSlot` rows are generated for the call from the pattern and
  snapshotted by the scheduling run.
- One defence appointment occupies exactly one slot. `DefenceAppointment`
  references one `DefenceSlot` and one `Room`; it has no continuous start/end
  range and no slot set.
- A room may host up to `Room.concurrent_defences` appointments in the same
  slot. Default 1. An optional per-call `max_simultaneous_defences` caps the
  call; null means room capacities only.
- Room blackouts are slot-based: a blackout selects slots for a room and call.
  No continuous-time blackout model.

**Consecutive-service limit `K`.**

- `K` is a per-call parameter measured in slots.
- A committee member may serve at most `K` consecutive slots in the call; a
  free slot resets the count.
- It applies to committee members, not supervisors. Supervisors are constrained
  by conflict checks.
- The foundation scheduling policy provides the default; the call may override.

**Teacher availability exclusions.**

Teacher availability exclusions are always term-scoped or term+call-scoped for
the whole scope. No date ranges, time windows, or partial-day exclusions; D16
is the only availability mechanism. Exclusions remain until cancelled;
cancellation affects future runs only.

**Scheduling policy.**

- `SCHEDULING_POLICY_VERSION` is a code-defined foundation policy for solver
  defaults, objective weights, and the default `K`.
- Per-call fields: `consecutive_service_limit`, optional
  `max_simultaneous_defences`, optional `solver_time_limit_seconds`.
- `SchedulingRun` snapshots the policy version and generated slot pattern.
- No `SchedulingPolicy` table or editor.

**Appointment states and moves.**

- States: `PROVISIONAL`, `CONFIRMED`, `CANCELLED`, `SUPERSEDED`.
  `CANCELLED` means no replacement; `SUPERSEDED` means replaced. Unknown
  states fail closed. No published-tentative state.
- `CLERK_PLAIN` confirms individual provisional appointments and moves
  provisional appointments as planning edits.
- `CLERK_ADMIN` bulk-confirms reviewed provisional appointments, reschedules
  confirmed appointments with a mandatory reason, and administers rooms, slots,
  blackouts, and per-call parameters.
- `SUPERUSER` handles stuck runs and audited overrides.
- `VICEDEAN` reads oversight.
- Confirmed appointments are pinned against later runs.
- No partial plan; infeasible or unknown runs produce diagnostics.

**Data model and API.**

- `DefenceSlotPattern`: call, start, end, slot size, days/dates, version.
- `DefenceSlot`: generated slot, call, pattern, date, start/end.
- `DefenceAppointment`: `slot_id`, `room_id`, state, confirmed_by/at, pinned,
  superseded_by, version; no start/end or slot set.
- `RoomBlackout`: room, call, slot or slot set, reason.
- `DefenceCall`: `consecutive_service_limit`, optional
  `max_simultaneous_defences`, optional `solver_time_limit_seconds`.
- `SchedulingRun`: policy version, slot-pattern snapshot, fixed appointments.
- API: `GET|POST /defence-calls/{call_id}/slot-patterns`;
  `GET /defence-calls/{call_id}/slots`; appointment payloads use `slot_id`.
  `/move` and `/reschedule` take a single `slot_id`.
- `POST /scheduling-runs/{run_id}/confirm` = bulk confirmation of reviewed
  provisional appointments; `POST /defence-appointments/{id}/confirm` =
  individual confirmation.

### D10. Scheduling solver

**Decision (2026-11-15): Recommended option accepted.**

- **Recommended:** add OR-Tools CP-SAT as a worker-only dependency, with a
  fixed seed, time limit, persisted model parameters, and diagnostics. The
  persisted plan is authoritative; no partial commit is allowed.
- Required answers: acceptable image-size increase, fallback behaviour when the
  solver is unavailable, and the maximum acceptable run time for the
  320-thesis annual ceiling.

### D11. Defence act boundary

**Decision (2026-11-15): Recommended option accepted.**

Phase 2 stops at a confirmed (firm) `DefenceAppointment`. It does **not**
create `DefenceAct`, attendance, evaluations, or result tables. Phase 4 owns the
act.

### D12. Additional call and failure handling

**Decision (2026-11-18): Accepted.**

**Academic principles.**

1. A student who enrols a thesis in a term must receive one final term outcome, even
   if the final evaluation value remains unrecorded.
2. A student enrolled in the term who has no ordinary manuscript approved for
   defence becomes automatically eligible to enrol in the additional call. No
   separate Registrar's Office eligibility result is required.
3. A student with no ordinary manuscript approved for defence who:
   - (a) does not enrol in the additional call; or
   - (b) does not obtain an additional manuscript approved for defence;

   fails the thesis procedure for the term. The term outcome is
   `NO_DEFENCE`; the final evaluation value is `NP`, recorded by the Academic
   Administration as a *sua sponte* decision.
4. A student whose ordinary manuscript is approved for defence is evaluated in
   the ordinary call; that evaluation is final, a failed ordinary defence ends
   the term procedure, and the additional call is unavailable.
5. A student whose additional manuscript is approved for defence is evaluated
   in the additional call; that evaluation is final and the student cannot
   return to the ordinary call.
6. A manuscript approved for defence fixes the final evaluation call. A defence
   held in that call is an evaluation; a failed defence is a final result. If
   the act cannot be evaluated, the responsible evaluator, or the
   Academic Administration in an exceptional *sua sponte* case, may record `NP`
   as the final evaluation value. In both cases there is no other call in
   the term.

**Definitions and rules.**

- “Approved for defence in a call” means the active manuscript is approved for
  defence before the call's approved-for-defence deadline. The call's deadline
  is the approved-for-defence deadline. A mere upload is not enough.
- If no ordinary manuscript is approved for defence by the deadline, the
  ordinary attempt expires and the student becomes automatically eligible to
  enrol in the additional call. Additional-call enrolment still requires the
  Registrar's Office confirmation; only eligibility is automatic.
- Additional-call enrolment is the same external process as ordinary enrolment:
  the student enrols in the external system, and the clerk records the
  Registrar's Office confirmation as evidence in the application. That record
  creates the additional attempt; the application does not perform
  the enrolment. The ordinary appointment is cancelled. The committee is reused
  where eligible and available; otherwise the normal replacement rules apply.
- Once the ordinary manuscript is approved for defence, the additional call is
  unavailable. A failed ordinary defence is the final evaluation for the term,
  ends the term procedure, and does not create another call.
- If the additional attempt is not created or no additional manuscript is
  approved for defence by the additional approved-for-defence deadline, the
  thesis procedure fails for the term; the term outcome is
  `NO_DEFENCE` and the final evaluation value is `NP`, recorded by the Academic
  Administration as a *sua sponte* decision.
- If a defence is held in the additional call, the result is the final
  evaluation for the term; a failed defence ends the term procedure and does not
  create another call.
- A failed thesis record is closed and is never reused in a new procedure. The
  student must begin a fully new procedure from the start in a later term; no
  honors carry over.
- Administrative non-evaluation is not academic failure: if no committee, room,
  or other institutional failure prevents the defence, reschedule within the
  call or term; do not fail the student.
- The final evaluation value or term outcome is recorded at the appropriate
  deadline or defence outcome by a defined actor or worker, with notification
  and audit.
- D18a and D18b govern the additional enrolment and its call-first workflow.

**D12 package.**

- **Phase boundary.** Phase 2 owns enrolment, attempt creation,
  committee, appointment, cancellation, and attempt expiry hooks. Phase 3 owns
  approval for defence, `APPROVED_FOR_DEFENCE`,
  approved-for-defence deadline expiry, and
  the automatic additional-call eligibility flip. The Phase 3 worker sets
  `ThesisAttempt.additional_call_eligible_at` at the ordinary deadline. Phase 4
  records final evaluation values (numeric or `NP`) and result consolidation. If Phase 2 must run approval-for-defence expiry itself, add
  a minimal approval-for-defence status event; otherwise the worker is Phase 3.
- **Attempt lifecycle.** Active statuses: `ENROLLED`, `UNDER_REVIEW`,
  `APPROVED_FOR_DEFENCE`, `DEFENDED`. Terminal statuses: `EXPIRED`, `CLOSED`,
  `CANCELLED`. `PASSED`, `FAILED`, and `NP` are result outcomes projected
  read-only onto the attempt; they are not attempt states. `UNRECORDED` means no
  final evaluation value has been recorded.
  **Creation.** An attempt is created only when the Registrar's Office
  confirms enrolment for its call; its initial status is `ENROLLED`. Candidate
  and official eligibility never create an attempt, and a never-enrolled
  candidate has no attempt row. Late ordinary enrolment creates the ordinary
  attempt when none exists. The additional call gets a new attempt row when
  additional-call enrolment is confirmed; the ordinary attempt must be terminal
  and the ordinary appointment cancelled first. Re-enrolment after cancellation
  in the same call is the only reactivation: it returns the same attempt to
  `ENROLLED` through a privileged correction. One active attempt per thesis and
  term; one attempt row per thesis, term, and call. `ThesisAttempt.kind` is
  removed or replaced by the call or attempt number; `DefenceCall.kind` remains
  the ordinary/additional source.
- **Term outcome.** Add `ThesisTermOutcome` per thesis and term with status
  `PENDING`, `EVALUATED`, `NO_DEFENCE`, or `ADMINISTRATIVE_EXCEPTION`.
  `NO_DEFENCE` means no defence act occurred; it is not an evaluation value.
  Ordinary attempt expiry alone does not fail the term. No additional enrolment
  or no additional manuscript approved for defence produces `NO_DEFENCE`; the
  final evaluation value is `NP`, recorded by the Academic Administration as a
  *sua sponte* decision. A defence held is an evaluation: a numeric pass
  or fail, or `NP` recorded for non-attendance, is the final value and the term
  outcome is `EVALUATED`.
- **Thesis after failure.** The failed thesis record is closed and is never
  reused. The student must begin a fully new procedure from the start in a later
  term. No honors carry over.
- **Administrative cases.** Administrative non-evaluation reschedules within the
  call or term; if that is impossible, record `ADMINISTRATIVE_EXCEPTION` and
  carry the attempt to the next available call or term. Suspension, degree
  disablement, and thesis cancellation cancel or suspend the attempt; they do
  not fail it.
- **Actors and notifications.** A worker records `EXPIRED` and, when applicable,
  the term outcome `NO_DEFENCE` at the deadline. Phase 4 records final
  evaluation values and result consolidation. A clerk may correct with a
  privileged, reasoned action. Notify the student and supervisors; notify the
  committee if a firm appointment is cancelled.
  Provisional appointment cancellation is a planning edit; confirmed
  cancellation is reasoned, audited, and notified.
- **Data-model addition.** `ThesisTermOutcome` records thesis, term, status,
  reason, source event or attempt, decided_at, actor, and notification/audit
  reference. It is the term-level academic outcome, separate from the attempt's
  enrolment state. Exact table name and fields remain plan/spec work.

**TFE double-call non-evaluation — confirmed.**

- If an ordinary attempt has no ordinary manuscript approved for defence and no
  additional enrolment occurs or no additional manuscript is approved for
  defence, the final evaluation value is `NP` and the term outcome is
  `NO_DEFENCE`.
- The Academic Administration records the `NP` as a *sua sponte*
  decision; the exact role and permission are plan/spec work.
- This is the exceptional case described in the
  [evaluation-results guide](../../guides/evaluation-results.md), which allows
  the Academic Administration to decide the final evaluation value as a
  *sua sponte* decision. Keep the plan and the guide aligned.

**Dependency.** D12 is accepted; D17, D18a, and D18b are accepted dependencies.

### D13. Phase 1 carry-over triage

**Decision (2026-11-16): Accepted.**

- `bugs-003` item 1 (`/admin/people` medium-width failure) is dismissed by the
  owner and cross-referenced to
  [bugs-005](../phase-1/bugs-005.md) item 5 (overview table layout). No
  reproduction or fix is required for Phase 2.
- Pending proposals remain in `docs/delivery/pending/` and are promoted only by
  the owner when needed. They do not block Phase 2 and are not treated as
  Phase 1 carry-over.
- No open Phase 1 technical carry-over remains for Phase 2 planning. The
  historical owner and reviewer signatures remain governance items in the
  [Phase 1 acceptance record](../phase-1/acceptance.md).

### D14. Data retention and history

**Decision (2026-11-16): Accepted.**

The application is a façade: legal academic records live in the Academic
Information System, not here. No legal-hold subsystem is required.

- Application academic-administration records, teacher service records,
  committee and scheduling history, diagnostics, and appointment changes share
  one five-academic-year window.
- Teacher service remains a role-neutral projection within that window. No
  durable service ledger outlives the academic record.
- Raw CSV files are deleted after apply and verification. Keep metadata,
  checksum, row outcomes, and errors.
- Notification content is kept for about 30 days. Delivery attempts and
  provider responses are kept for about 60 days. Failed or dead-letter
  notifications are kept for about 90 days or until resolved, whichever is
  shorter.
- Notification templates and aggregate delivery metrics contain no personal
  data and may be kept longer.
- Replay is limited to failed or dead-letter notifications while the intent and
  dedupe key remain. A delivered notification is not replayed; a new
  communication uses a new dedupe key and a resend reference.
- After the short notification window, the only option is a new resend from
  current data. If late duplicate sends become a real concern, keep only a
  minimal dedupe key record for up to one year.
- Committee and scheduling history remains explainable through policy version,
  rule trace, snapshots, and diagnostics for the academic window.
- A verified export is produced before expunge. No legal-hold workflow applies.
- Phase 2 records this policy and the data history needed for it; Phase 5
  implements the purge, verified export, and backup/restore checks.
- Backups have their own rotation. A restored backup must not resend completed
  notifications and must reapply the retention purge.

### D15. Student-facing term calendar

**Decision (2026-11-16): Accepted.**

- Expose a student-safe `StudentTermCalendar` read model with the academic
  year/term, `inscription_deadline`, and each call's `enrolment_opens_at`,
  `enrolment_closes_at`, submission deadline, defence period, and the current
  applicable call and next action.
- `GET /me/term-calendar` is the source. `GET /my-thesis` may include a summary.
  Do not grant `REFERENCE_READ` to students.
- The relevant term and call are those of the official eligibility result or
  active attempt. Before either exists, use the current or next term with an
  open enrolment window. If none is known, show “to be confirmed” and the
  Registrar's Office contact; do not guess.
- Show the ordinary and additional calls. The additional call becomes visible
  after the ordinary submission deadline only for a student with an ordinary
  attempt; a never-enrolled student does not get the additional call. The
  student must still enrol during the additional-call window.
- The additional-call enrolment window opens after the ordinary submission
  deadline. Enforce date ordering:
  `inscription_deadline <= ordinary.enrolment_opens_at <
  ordinary.enrolment_closes_at <= ordinary.submission_deadline`; the additional
  window closes before its own submission deadline. Terms are
  logical grouping units; their beginning or end does not constrain call
  windows or defence periods.
- Only an eligible result triggers the standard eligibility email. Initial
  negative results do not send email.
- Correction or revocation supersedes the eligibility milestone; it does not
  delete it. Keep the original event as superseded, add the correction or
  revocation event with the new status, reason, and date, and make the current
  state and next action reflect the latest result. If the student was already
  notified as eligible, send a correction notice; if not, no email.
- Show the dates in the My Thesis known-dates card, flowchart and events list,
  next-action card, Home, and the eligibility email. Dates use school time;
  deadline changes are reflected; sent emails remain historical.
- Students see only their own dates; no full reference-data access.

Decision affects: student API, My Thesis, Home, eligibility email,
authorization, and tests.

### D16. Teacher availability exclusions

**Decision (2026-11-16): Accepted.**

Allow an eligible teacher to be set aside for a term or a specific call because
of leave, sabbatical, reduced load, or another known reason.

Recommended model: `TeacherAvailabilityExclusion`

- `teacher_id`;
- `term_id`;
- `defence_call_id` nullable; null means the whole term;
- `reason_category` — leave, sabbatical, reduced load, other;
- `private_note` — optional and restricted;
- `status` — active or cancelled;
- `created_by`, `approved_by`, timestamps, version.

Scope:

- term only → excluded from all calls in that term;
- term and call → excluded only from that ordinary or additional call;
- no free-text date ranges in Phase 2; add date-range availability later only if
  needed.

Algorithm behaviour:

- the exclusion is a hard constraint in committee candidate generation and
  replacement candidate selection;
- excluded teachers are not candidate triples;
- no silent relaxation; if no valid committee remains, create the normal
  diagnostics task;
- the committee run stores the exclusion snapshot it used — teacher IDs, scope,
  and reason category, without private notes;
- scheduling uses the same exclusions; an unavailable teacher is not a valid
  committee member or replacement for that term/call.

Later changes:

- adding an exclusion after a committee exists does not mutate the committee
  silently; surface a committee issue or diagnostic and use the replacement flow;
- cancelling an exclusion affects future committee runs and replacements only;
  existing committees remain unchanged;
- excluded teachers receive no assignments; fairness must use available capacity
  rather than raw elapsed time, as described in the conclusion below.

Authorization and privacy:

- teachers can view their own exclusions and request one;
- `CLERK_ADMIN` records and approves operational exclusions;
- `CLERK_PLAIN` can see that a teacher is unavailable but not the private note;
- `VICEDEAN` can view for oversight;
- `SUPERUSER` can correct mistakes;
- every create, update, and cancellation is audited.

UI:

- a teacher-availability administration page scoped by term and optional call;
- the committee run console shows the number of excluded teachers and reason
  category only to authorized staff;
- scheduling diagnostics say that a teacher is set aside for the call.

A run-level one-off exclusion is a separate, later feature. It should not replace
the term/call availability record.

The architecture's committee inputs, hard constraints, replacement rules, and
scheduling tests should be amended to include availability exclusions.

**Fairness-capacity conclusion — to refine during phase planning.**

1. Reporting and assignment fairness are different:
   - reporting counts what actually happened: services, attendance,
     non-attendance, incompatibilities, and replacements;
   - assignment fairness compares service relative to available capacity over
     the rolling window.
2. Do not invent service counts for leave periods. A teacher returning from
   leave must not carry a fairness debt.
3. Add a fairness-capacity effect to the exclusion, for example a
   `capacity_reducing` flag or a capacity factor:
   - leave, sabbatical, reduced load, and long illness reduce capacity;
   - a call-scoped exclusion reduces capacity for that scope only;
   - conflict-of-interest or incompatibility exclusions do not reduce general
     capacity;
   - “other” requires an explicit choice by the approver.
4. The committee run must read historical exclusions over the fairness window,
   not only currently active exclusions.
5. Store the availability-adjusted denominator or target and the policy version
   in `CommitteeRun`, so the assignment remains explainable.
6. Keep teacher service reporting raw and role-neutral; only assignment fairness
   is adjusted.
7. Edge cases to settle in phase planning: zero capacity, one-call exclusions,
   reduced-load fractions, multiple overlapping exclusions, cancellation, and
   whether a boolean is sufficient or a capacity factor is needed.

The exact formula, whether the effect is a flag or a factor, and how historical
exclusions are represented remain to be refined when writing `plan.md`.

Decision affects: data model, committee and replacement algorithms, scheduling
inputs, authorization, privacy, UI, audit, and tests.

### D17. Late ordinary enrolments and incremental runs

**Decision (2026-11-17): Accepted — simplified.**

Late ordinary enrolment is allowed only before the ordinary call submission
deadline. That deadline is the approved-for-defence deadline defined in D12,
not a mere manuscript upload cutoff. After the deadline there is no late
ordinary path; the student is automatically eligible for the additional call if
an ordinary attempt exists, otherwise the later-term process applies. A student
who was never enrolled in the ordinary call does not get the additional call.

**Cutoff and acceptance.**

- `CLERK_PLAIN` may record a late ordinary confirmation before the cutoff; the
  late reason is mandatory.
- `CLERK_ADMIN` handles corrections and reprocessing.
- `SUPERUSER` is limited to data-error corrections; it is not a path for a new
  late enrolment.
- The Registrar's Office event is authoritative.

**Eligibility reconciliation.**

- If no official eligibility result exists, the application records an
  `EligibilityDecision` reconciliation linked to the enrolment event, with source
  `REGISTRAR_ENROLMENT_RECONCILIATION`. No clerk decision is required.
- The reconciliation does not create a student-facing eligibility milestone or
  send the standard eligibility email. The student sees the enrolment status
  and next action.
- A later negative or corrected result follows the D15 correction/revocation
  rules.

**Incremental committee and scheduling.**

- Before the main committee run: the late attempt joins the main call run.
- After the main committee run: run an incremental `CommitteeRun` scoped to the
  new attempt, with `trigger = LATE_ENROLMENT` and `scope = SINGLE_ATTEMPT`.
  Existing committees remain untouched. Fairness uses the current service
  snapshot and stores it. If no valid committee exists, create a diagnostics
  task.
- Before the main scheduling run: the attempt joins the normal run.
- After firm appointments exist: run a single-thesis scheduling pass with the
  existing firm appointments fixed and pinned. Never move them silently. If no
  feasible slot or room exists, create a diagnostics task. No partial plan and
  no cascading reschedule.

**Data model.**

- `ThesisAttempt.enrolment_source`: `ORDINARY`, `LATE_ORDINARY`, `ADDITIONAL`.
- `ThesisAttempt.late_reason` and `late_confirmation_reference`.
- `ThesisAttempt.additional_call_eligible_at` is set automatically by the
  Phase 3 worker at the ordinary submission deadline when no approved submission
  exists.
- `RegistrarEvent` and `RegistrarTaskItem` type `LATE_ENROLMENT`.
- `CommitteeRun.scope`: `CALL`, `SINGLE_ATTEMPT`; `trigger`: `MAIN`,
  `LATE_ENROLMENT`; `call_id`.
- `SchedulingRun.scope`: `CALL`, `SINGLE_ATTEMPT`; `trigger`: `MAIN`,
  `LATE_ENROLMENT`; fixed appointment IDs or snapshot.
- `EligibilityDecision` reconciliation source and linked event.
- UI: late flag and reason visible to clerks; the student sees “enrolment
  confirmed” and any pending committee or scheduling status; no provisional
  date is shown as confirmed.

**Notifications and audit.**

- The student is notified when late enrolment is accepted and when the
  appointment is confirmed. Committee assignment alone does not notify.
- The clerk gets a task for the incremental committee run and, where needed, the
  single-thesis scheduling pass.
- Audit the late flag, reason, actor, `RegistrarEvent`, and run IDs.
- No external notification for provisional scheduling.

**Dependency.** D18a and D18b are accepted. D17 no longer blocks `plan.md`.

### D18. Additional call and call-first term workflow

**Decision (2026-11-16): Accepted — D18a and D18b.**

#### D18a. Additional-call enrolment model

- Additional-call enrolment is ordinary enrolment for the additional call, not
  late enrolment.
- The additional call has its own call-scoped enrolment window; there is no
  late path.
- A student becomes automatically eligible when the ordinary attempt has no
  approved submission by the ordinary submission deadline. No separate
  Registrar's Office eligibility result is required. The Phase 3 worker sets
  `ThesisAttempt.additional_call_eligible_at` at the deadline.
- Additional-call enrolment still requires the Registrar's Office confirmation.
- The student enrols in the external system; the clerk records the Registrar's
  Office confirmation as evidence in the application.
- Additional enrolment creates a new attempt in the additional call.
- The ordinary attempt expires; its ordinary appointment is cancelled.
- The ordinary committee is reused where eligible and available; otherwise the
  normal replacement rules apply.
- Failure handling follows D12.

#### D18b. Call-first term workflow

- There is no separate additional-call workflow.
- The term workflow is call-parameterized: enrolment windows, submission
  deadlines, defence periods, attempts, committee and scheduling runs,
  notifications, student next actions, and failure or expiry all carry the
  call.
- One active attempt per thesis and term across calls; an expired ordinary
  attempt and a later active additional attempt are allowed.
- Only ordinary and additional calls are modelled; do not generalise to an
  unbounded number without a separate decision.

**Plan consequences.**

- `DefenceCall` gains `enrolment_opens_at` and `enrolment_closes_at`.
- `CommitteeRun` and `SchedulingRun` are scoped to the call; the term is derived
  from the call for grouping.
- The student term calendar and `GET /me/term-calendar` return the applicable
  call windows and next action.
- Registrar tasks and events, attempts, committees, notifications, and student
  views carry the call.
- Attempt uniqueness is enforced on active attempts; terminal attempts remain
  as history. D12 defines the exact statuses and failure transitions.
- The `Committee` record gains a `reused_from_committee_id`; the old committee
  remains as history.
- D17 covers late ordinary enrolment only. The additional call has no late
  path.

**Remaining plan/spec details.**

- Whether both calls are created for every term or on demand.
- The exact additional-call enrolment dates.
- The `RegistrarTask`/`RegistrarTaskItem` type and confirmation flow for
  additional-call enrolment.
- The exact Phase 3 worker timing for setting
  `ThesisAttempt.additional_call_eligible_at`.
- The student call-selection and visibility rules are settled by D15.
- Failure and expiry timing, under D12.
- Which committee is reused if the ordinary committee was superseded.
- D15 settles that terms are logical grouping units and their begin/end dates
  do not constrain call windows or defence periods.

D18a and D18b replace the earlier single D18 proposal. The call-first model is
no longer a blocker; D17 is accepted.

## 7. Phase 1 carry-over

| Item | State | Handling |
|---|---|---|
| [bugs-003](../phase-1/bugs-003.md) item 1 | Dismissed by the owner | Cross-referenced to [bugs-005](../phase-1/bugs-005.md) item 5; no Phase 2 action |
| [Confidentiality reasons](../pending/amend-confidentiality-reasons.md) | Proposed; owner-managed | Activate only if the owner requests it; not a Phase 2 dependency |
| Phase 1 owner/reviewer signatures | Pending governance | Keep historical; do not block Phase 2 planning |
| Phase 1 acceptance evidence | Technical complete | Reconfirm the final gate counts when Phase 2 planning is approved |

No open Phase 1 technical carry-over remains for Phase 2. Pending proposals stay
owner-managed and are promoted only by the owner.

## 8. Candidate data model

| Entity | Purpose | Key constraints to settle |
|---|---|---|
| <mark class="revision">`StudentTopicRequestAccess`</mark> | <mark class="revision">Clerk-controlled gate on creating new topic requests, separate from profile enablement and Registrar facts</mark> | <mark class="revision">Allowed/Blocked status, effective date, reason, version, actor, audit history</mark> |
| `EligibilityDecision` | Official per-student/term eligibility result returned by the Registrar's Office, or the application's enrolment reconciliation when no official result exists, not the application's candidate proposal | Source (including `REGISTRAR_ENROLMENT_RECONCILIATION`), status, reason, external reference, decided_at, notified_at, event_id, `reconciliation_event_id`, `superseded_by`, correction or revocation reason, student_visible; official results and reconciliation decisions are stored, candidate eligibility is computed |
| `StudentTermCalendar` | Student-safe projection of the relevant term and call dates | Academic year/term, calls and their `enrolment_opens_at`, `enrolment_closes_at`, submission deadline and defence period, current applicable call and next action, `inscription_deadline`; read-only; no reference access |
| `DefenceCall` | Ordinary or additional call inside a term | Kind, `enrolment_opens_at`, `enrolment_closes_at`, submission deadline, defence period, `consecutive_service_limit`, optional `max_simultaneous_defences`, optional `solver_time_limit_seconds`, slot patterns, and room restrictions; both calls per term or on demand is a plan detail |
| `ThesisAttempt` | One enrolment and defence cycle, created only when the Registrar's Office confirms enrolment for the call | Thesis, student, term, call (kind is derived from the call; no separate `kind` field), status (initial `ENROLLED`), academic record reference, enrolment confirmation timestamp, linked `RegistrarEvent`, enrolment source (`ORDINARY`/`LATE_ORDINARY`/`ADDITIONAL`), late reason, late confirmation reference, `additional_call_eligible_at` (set by Phase 3 at the ordinary deadline), cancellation reason, unique active attempt rule; no `PLANNED` or pre-enrolment state |
| `ThesisTermOutcome` | Term-level academic outcome, one per thesis and term | Thesis, term, status (`PENDING`/`EVALUATED`/`NO_DEFENCE`/`ADMINISTRATIVE_EXCEPTION`), reason, source event or attempt, decided_at, actor, notification/audit reference; separate from attempt state; `NO_DEFENCE` is not an evaluation value; `NP` in the confirmed double-call non-evaluation case is recorded by the Academic Administration as a *sua sponte* decision |
| `TeacherAvailabilityExclusion` | Term/call availability exclusion for an eligible teacher | Teacher, term, optional call, reason category, private note, status, actor, version; no free-text date ranges in Phase 2 |
| `CommitteeRun` | Batch appointment process | Call; term for grouping, scope (`CALL`/`SINGLE_ATTEMPT`), trigger (`MAIN`/`LATE_ENROLMENT`), `policy_version` constant and evaluated parameters, status, diagnostics, run actor |
| `Committee` | Three-teacher committee for an attempt | Run, attempt, status, superseded-by link, `reused_from_committee_id`, `policy_version` and rule snapshots |
| `CommitteeMember` | One role in a committee | Teacher, role, area/degree/full-time snapshots, rule trace |
| `CommitteeIssue` | Teacher-reported incompatibility | Committee/member, teacher, reason, status, resolution link |
| `CommitteeReplacement` | Replacement history | Old/new committee, mode (pre/post scheduling), old/new appointment, fixed/moved, reason, approver, revalidation evidence, diagnostics |
| `Room` | Defence venue | Code, name, `concurrent_defences` (positive integer, default 1), status; no seat capacity; room conditions are assumed adequate |
| `RoomBlackout` | Room unavailability | Room, call, slot or slot set, reason; slot-based, no continuous time |
| `DefenceSlotPattern` | Intensional slot definition for a call | Call, start, end, slot size, defence period days, optional excluded dates, version; all slots have the same size, equal to one defence act |
| `DefenceSlot` | Generated slot for a call | Call, pattern, date, start/end; one defence act per slot; concurrency derived from room capacities and the optional per-call cap |
| `SchedulingRun` | Batch appointment optimisation | Call, scope (`CALL`/`SINGLE_ATTEMPT`), trigger (`MAIN`/`LATE_ENROLMENT`), fixed appointment IDs or snapshot, policy version, slot-pattern snapshot, solver/version, parameters, seed, time limit, status, objective, diagnostics, room-concurrency snapshot |
| `DefenceAppointment` | Slot and room for a defence | Attempt, `slot_id`, `room_id`, committee, run, state enum (`PROVISIONAL`/`CONFIRMED`/`CANCELLED`/`SUPERSEDED`), confirmed_by/at, pinned, superseded_by, version, room occupancy/limit diagnostics, conflict diagnostics, manual-change reason; no continuous start/end or slot set |
| `RegistrarTaskItem` | One row of a bulk task | Task, item type (including `LATE_ENROLMENT`), call, payload, status, external reference, error |
| `CsvImportBatch` / `CsvImportRow` | Validated bulk exchange evidence | Template version, checksum, uploader, row count, dry-run/apply status, row errors |

The student flowchart and events list are a read projection from the eligibility
result, attempt, and `RegistrarEvent` records; it is not a second
mutable source of truth.

`EligibilityDecision` is the ordinary term eligibility result. Additional-call
eligibility is automatic from `ThesisAttempt.additional_call_eligible_at`;
there is no separate additional-call eligibility record or exchange.

Appointment state is an extensible enum, not a boolean. New states require explicit
service handling and fail closed.

There is no `CommitteePolicyVersion` table. The policy version is a code
constant recorded on committee runs and committees; rule changes ship as
application releases.

There is no separate `ThesisEnrolment` table. The confirmed
enrolment is the attempt's effective enrolment state plus the linked
`RegistrarEvent`; the event log is the external evidence and idempotency
record. The attempt is created by that confirmation; it is never pre-created
during eligibility.

The architecture's `ThesisEnrolment` references should be
amended to this model in the Phase 2 plan.

Fairness and reporting use a rebuildable `TeacherServiceProjection`, not a
mutable counter on `Teacher`. Phase 2 derives current committee service obligations
from committees and appointments; Phase 4 confirms completed obligations from
`DefenceAct` and adds participation reporting; Phase 5 exposes teacher statistics. See §9.2.1.
The projection is role-neutral: total services, attendance, non-attendance,
incompatibilities, and replacements; no president or vocal counters.

## 9. Workflows

### 9.1 Eligibility and enrolment

1. Before the enrolment window opens and after the inscription deadline, a clerk
   or authorized administrator starts a candidate-eligibility run for a term.
2. The application selects inscribed theses that satisfy the candidate
   predicate in §1.1.
3. <mark class="revision">The application exposes the term candidate run and may
   offer an optional prefilled eligibility CSV. It does not create one task per
   candidate. The clerk performs the check in the Registrar's Office.</mark>
4. <mark class="revision">The clerk records the result individually or uploads a bulk
   result file. A dry run validates columns, IDs, duplicates, term/degree
   membership, and values. The batch is transport, not a task.</mark>
5. Apply records official eligibility results per row. Invalid rows stay visible with
   reasons; the batch does not silently drop them.
   - On an eligible result, the same transaction updates the student's thesis
     flowchart and events list with an `Eligibility confirmed` milestone and queues one
     localized email to the student. Duplicate or replayed results do not
     duplicate the milestone or email.
6. <mark class="revision">The Registrar's Office confirms enrolments. The clerk records
   confirmations through the same individual Registrar actions resource or
   through a bulk enrolment file. Candidate downloads are optional. Late
   ordinary confirmations follow D17.</mark>
7. <mark class="revision">Each confirmed enrolment creates a `ThesisAttempt` and records
   the linked `RegistrarEvent`, idempotently. A never-enrolled candidate has no
   attempt row; a late ordinary confirmation creates the ordinary attempt when
   none exists. The attempt becomes active and eligible for committee
   assignment. Corrections are singular and append a new event without
   overwriting the previous fact.</mark>

### 9.1.1 Student-facing eligibility milestone and notification

The student's My Thesis flowchart and events list include an eligibility stage
after inscription and before enrolment. Only the official Registrar's Office result
drives it.

When an eligible result is applied:

- the flowchart and events list record `Eligibility confirmed` with the term or
  academic year and the date;
- the next-action card states that the student is officially eligible and must
  complete the official enrolment at the Registrar's Office, with the
  inscription deadline that determined eligibility, the official enrolment
  window, and the office contact;
- a localized email is queued in the outbox in the same transaction;
- duplicate or replayed results are idempotent and send no second email.

The email must state the term, that the student is officially eligible, the
inscription deadline, the official enrolment window, the next step, and
that the application does not perform the enrolment. It must not include
raw RegistrarEvent payloads or internal identifiers.

A negative result updates the student's status and next action but does not
create the eligible milestone and does not send the standard eligibility email.
Only an eligible result triggers that email.

If an eligible result is corrected or revoked, the timeline milestone is marked
superseded; the correction or revocation event records the new status, reason,
and date; the current state and next action reflect the latest result. If the
student was already notified as eligible, send a correction notice; if not, no
email is sent.

The architecture's student workspace and notification sections should be amended
to include this milestone and email.

### 9.1.2 Student-safe term calendar and deadlines

Students must see the dates that decide whether and when they can enrol, without
receiving the full reference-data catalogue.

The student-safe term calendar contains only:

- academic year and term name or code;
- `inscription_deadline`;
- each call's `enrolment_opens_at` and `enrolment_closes_at`, submission
  deadline, and defence period;
- the current applicable call and next action.

The additional-call enrolment window opens after the ordinary submission
deadline. The ordinary window closes at or before the ordinary submission
deadline; the additional window closes before its own submission deadline.
Terms are logical grouping units; their beginning or end does not constrain
call windows or defence periods.

It is shown in:

- the My Thesis known-dates card: inscription deadline and the applicable call
  enrolment window;
- the My Thesis flowchart and events list: the deadline that determined
  eligibility and the current call;
- the next-action card: the applicable call window and office contact;
- Home: the same next action and deadline for an inscribed thesis;
- the eligibility email: the exact inscription deadline and the applicable call
  enrolment window.

The relevant term and call are those of the official eligibility result or
active attempt. Before either exists, use the current or next term with an open
enrolment window. The additional call becomes visible after the ordinary
submission deadline only for a student with an ordinary attempt; a
never-enrolled student does not get the additional call. If no term or call is
known, show “to be confirmed” and the office contact; do not guess.

If the inscription deadline has passed and there is no active attempt,
show that the thesis cannot enrol in that term and point to the later-term
process and the Registrar's Office. Do not present a past deadline as an active
action.

Dates are localized and formatted in school time. Deadline changes in reference
data must be reflected in the student view; an already-sent email remains
historical and is not rewritten.

API: `GET /me/term-calendar` is the student-scoped source. `GET /my-thesis` may
include a summary. Do not grant `REFERENCE_READ` to students. The endpoint
returns only the dates above.

The architecture's term and student-workspace sections should be amended to
include this read model.

### 9.2 Committee appointment

1. After the enrolment period closes, a clerk starts a committee run for each
   call with confirmed attempts.
2. The engine loads the call's attempts without an
   active committee, the thesis snapshot, teachers, active term/call
   availability exclusions, the current code-defined committee rule set, and
   the current effective service-obligation history defined in §9.2.1.
3. Hard constraints filter candidates, including teacher availability exclusions;
   the solver optimizes fairness; role is assigned for committee validity, not
   balanced as a workload dimension.
4. Each committee stores the policy version, member snapshots, the
   availability-exclusion snapshot, and a human-readable rule trace.
5. A thesis with no valid committee produces a clerk task with blocking
   constraints, including unavailable-teacher exclusions. Hard rules are never
   relaxed silently; a waiver is privileged, reasoned, and audited.
6. Late ordinary enrolments follow D17: accept only before the ordinary
   submission deadline; before the main committee run, the attempt joins the
   main call run; after it, use a single-attempt incremental run; after firm
   appointments, use a single-thesis scheduling pass with firm appointments
   fixed. Additional-call enrolment is the ordinary enrolment for that call and
   is addressed by D18a.
7. Committee assignment alone does not notify members or the student. The
   notification is sent only when the defence appointment is confirmed (firm),
   under §9.4.1.

### 9.2.1 Service history for committee fairness

Phase 2 has no defence-act data. Committee fairness therefore uses **current
effective committee obligations**, not attendance.

Service and attendance aggregate by teacher across all committee roles. A
president, first vocal, second vocal, or acting president each counts once. Do
not store role-specific service counters.

- The Phase 2 measure counts the current effective committee membership for an
  active attempt. A confirmed appointment is not required: it confirms the
  schedule, not the committee obligation.
- Exclude replaced-out members and cancelled attempts; count the replacement
  member as the current obligation.
- Use the configured rolling window, for example the current and previous
  academic year.
- Record the measure and the committee policy version in each `CommitteeRun`.
- Do not create a mutable counter on `Teacher`; use a rebuildable query or
  projection.

Phase 4 adds `DefenceAct`, which confirms whether the defence took place and
records attendance, absence, and acting president. The fairness measure then
becomes **completed service obligations**:

- completed committee obligations for defences that took place;
- current effective committee obligations for attempts without an act;
- cancelled and replaced-out assignments excluded.

Attendance is not used to reduce the fairness service count; it is reported
separately. This avoids rewarding absence with additional future assignments.
Rebuild the projection for historical terms and bump the committee policy
version when the measure changes.

Phase 5 builds the teacher-facing `TeacherServiceProjection` from the same data,
exposing confirmed attendance, non-attendance, incompatibilities, and
replacements separately. Teacher service records share the five-academic-year
window in D14; no durable service ledger outlives the academic record.

Absence is counted as non-attendance for reporting. The fairness default is to
keep the completed obligation in the service count, so absence does not reward
additional future assignments; the exact absence treatment is plan/spec work.

The architecture's §9.5 and §12.3 fairness wording should be amended to this
measure and transition in the Phase 2 plan.

### 9.3 Committee issue and replacement

1. A teacher files an issue against a committee or member with a reason.
2. The vice-dean or designated chair reviews the issue.
3. A replacement request names the affected committee and requests a new member
   or full committee.
4. If no firm appointment exists, replace the committee only and revalidate all
   hard rules, current teacher data, teacher availability exclusions, and service
   limits.
5. If a firm appointment exists, apply the fixed-appointment default: revalidate
   the committee rules, teacher availability exclusions, availability at the
   existing slot, simultaneous committee service, supervisor attendance,
   room/slot fit, and the per-call consecutive-slot limit `K`.
   If no candidate exists, create a diagnostics task.
6. If policy allows moving the defence, re-solve only the affected committee and
   appointment; revalidate the same constraints. Never reschedule other
   defences automatically.
7. Approval supersedes the old committee and, where applicable, the old
   appointment, preserves history, and notifies the directly involved staff.
   Student and committee-wide appointment notices wait until the appointment is
   confirmed (firm).
8. The replacement history feeds the teacher service statistics.

Phase 2 does not define a final cutoff after which a committee member may no
longer file an issue. Issues and replacements are allowed while the appointment
is provisional or confirmed. A later amendment may add an explicit
issue-cutoff state or timestamp; the appointment and committee state model must
be extended additively.

### 9.4 Scheduling

1. Clerks configure rooms, call-scoped slot patterns, blackouts, and per-call
   parameters.
2. A scheduling run loads the call, generated slots, committees, supervisors,
   existing appointments, room limits, active term/call availability
   exclusions, and policy.
3. CP-SAT builds the model with hard constraints and the objective.
   A teacher set aside for the term/call is not a valid committee member; a
   committee containing one produces a diagnostic instead of an appointment.
   Each appointment occupies exactly one slot. A room may host up to its
   `concurrent_defences` appointments in the same slot; a limit of 1 preserves
   exclusivity. No committee member exceeds the per-call consecutive-slot limit
   `K`; a free slot resets the count.
4. A feasible run produces provisional appointments with diagnostics; a clerk
   reviews and confirms appointments into the firm (`CONFIRMED`) state.
5. Infeasible or unknown runs produce per-thesis diagnostics and a clerk task.
   No partial plan is committed.
6. Manual moves of provisional appointments are planning edits; manual
   reschedules of confirmed appointments are privileged, reasoned,
   revalidated, audited, and notified.
7. A provisional appointment is never presented as a confirmed defence date.
8. Confirmed appointments are pinned against later runs; a run may
   propose a reschedule but cannot silently replace them.
9. A late ordinary enrolment accepted under D17 after firm appointments uses a
   single-thesis scheduling pass with the existing firm appointments fixed; no
   cascading reschedule.

Room concurrency is a pool limit: the scheduler does not assign a table or
station in Phase 2. Add an optional station label later only if operations need
to tell committees where to sit.

### 9.4.1 Appointment states and visibility

A **provisional** appointment is a proposed planning record produced by a
scheduling run or by manual editing. It occupies exactly one slot and has a
room but is not the official defence appointment.
Provisional appointments are visible in the clerk console only; they are not
sent to students, committees, or supervisors and are never presented as
confirmed dates. Editing or replacing a provisional appointment is a planning
change, not a reschedule notification.

The architecture sentence that moving a provisional appointment notifies actors
should be amended to this policy.

A **firm** appointment is the confirmed official appointment for the call. The
persisted state is `CONFIRMED`; “firm” remains the planning term. `CLERK_PLAIN`
confirms individual provisional appointments; `CLERK_ADMIN` may bulk-confirm
reviewed provisional appointments.
A confirmed appointment is visible to the student,
committee, supervisors, and configured external advisors; confirmation sends
the notification set. Changing a confirmed appointment is a reschedule: the old
record is preserved as `SUPERSEDED`, a reason is required, all hard scheduling
constraints are revalidated, and affected actors are notified.

A confirmed appointment is pinned against later scheduling runs. A run treats
it as a fixed input; if a run proposes a change, that is a reschedule proposal
requiring clerk confirmation, never a silent replacement.

“Firm” does not mean the defence has happened, the act is recorded, or the
committee is final. Those are later lifecycle facts.

**Future state extension.** Do not model firmness as a boolean. Use an
appointment-state value (`PROVISIONAL`, `CONFIRMED`, `CANCELLED`,
`SUPERSEDED`) and handle states explicitly. Later amendments or phases may add
states or time-based frontiers, for example the point after which a committee
member may no longer file a replacement issue. Phase 2 does not define that
cutoff. Unknown or newly added states must fail closed: code must not treat an
unrecognized state as provisional or confirmed by implication.

### 9.5 Additional call

The additional call uses the call-first term workflow accepted in D18b. It has
its own enrolment window, submission deadline, defence period, slots, and room
restrictions; it is not a separate workflow.

- The new attempt is created when the Registrar's Office confirms
  additional-call enrolment; the ordinary attempt must already be terminal.
- The ordinary attempt expires and the ordinary appointment is cancelled; a
  confirmed ordinary appointment is cancelled with a reason, audit, and
  notification.
- The ordinary committee is reused where members remain eligible and available;
  otherwise the normal replacement rules apply.
- The additional call has its own slots and room restrictions.

## 10. Authorization proposal

| Actor | Phase 2 responsibilities |
|---|---|
| `CLERK_PLAIN` | Run and complete normal eligibility, enrolment, committee, and scheduling tasks; record late ordinary confirmations before the cutoff; confirm individual provisional appointments and move provisional appointments as planning edits; upload CSVs; view operational teacher availability without private notes |
| `CLERK_ADMIN` | Same as plain clerk, plus bulk confirmation of reviewed provisional appointments, scheduling reference and per-call parameter administration, teacher-availability administration, import reprocessing, and privileged corrections |
| `VICEDEAN` | Approve committee replacement/waiver decisions; read oversight dashboards; view teacher availability |
| `DEGREE_COORDINATOR` | Read committees and service summaries for the degrees in scope; no scheduling edits |
| `TEACHER` | File committee issues; view own committee service and appointments; request and view own availability exclusions |
| `STUDENT` | View own eligibility, enrolment, attempt, committee, appointment, and relevant term calendar/deadlines |
| `SUPERUSER` | Perform audited overrides, correct availability exclusions, and recover stuck runs |

Proposed permission families:

```text
ELIGIBILITY_RUN, ELIGIBILITY_READ, ELIGIBILITY_IMPORT
ENROLMENT_READ, ENROLMENT_IMPORT
PEOPLE_IMPORT   # student and teacher onboarding
TERM_CALENDAR_READ   # student-scoped own term dates
TEACHER_AVAILABILITY_READ, TEACHER_AVAILABILITY_WRITE
COMMITTEE_READ, COMMITTEE_RUN, COMMITTEE_ISSUE, COMMITTEE_REPLACE
SCHEDULING_READ, SCHEDULING_RUN, SCHEDULING_CONFIRM, SCHEDULING_MOVE
ROOM_WRITE, SLOT_WRITE, BLACKOUT_WRITE, SCHEDULING_PARAMETER_WRITE
SCHEDULING_RESCHEDULE
```

`PEOPLE_IMPORT` covers student and teacher onboarding; `BLACKOUT_WRITE` and
`SCHEDULING_RESCHEDULE` cover room blackouts and confirmed reschedules;
`SLOT_WRITE` covers slot patterns and generated slots;
`SCHEDULING_PARAMETER_WRITE` covers per-call parameters. The foundation
scheduling policy has no editor.

Committee rules are code-defined; there is no
committee-policy administration permission.

Exact names may change, but object-level checks and the authorization matrix
must cover every role and every endpoint.

## 11. API surface (candidate)

Committee runs are call-scoped, and the term calendar returns
call-scoped enrolment windows.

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
GET  /me/term-calendar

POST /defence-calls/{call_id}/committee-runs
GET  /committee-runs/{run_id}
GET  /committees/{committee_id}
POST /committees/{committee_id}/issues
POST /committees/{committee_id}/replacements
GET  /committee-replacements/{replacement_id}
POST /committee-replacements/{replacement_id}/approve

GET|POST /rooms
GET|POST /defence-calls/{call_id}/slot-patterns
GET  /defence-calls/{call_id}/slots
GET|POST /defence-calls/{call_id}/blackouts
POST /defence-calls/{call_id}/scheduling-runs
GET  /scheduling-runs/{run_id}
POST /scheduling-runs/{run_id}/confirm
POST /defence-appointments/{appointment_id}/confirm
POST /defence-appointments/{appointment_id}/move
POST /defence-appointments/{appointment_id}/reschedule
POST /defence-appointments/{appointment_id}/cancel
```

Enrolment is represented on the attempt, so there is no separate
enrolment resource. Slot patterns are call-scoped;
appointments use a single `slot_id`; `/reschedule` is for confirmed
appointments; there are no start/end times.

Every mutation must use the existing CSRF/origin protection, optimistic
versions, audit, and outbox patterns. Batch apply and scheduling confirmation
must commit atomically or record per-item outcomes explicitly.

## 12. Invariants and test focus

- An enrolled attempt belongs to one thesis, one term, and one call.
- An attempt is created only when the Registrar's Office confirms enrolment for
  its call; candidate and official eligibility never create one, and a
  never-enrolled candidate has no attempt row. Late ordinary enrolment creates
  the ordinary attempt when none exists; re-enrolment after cancellation in the
  same call is the only reactivation, through a privileged correction.
- A student cannot have two active attempts for the same thesis and term.
- An additional-call attempt is a new attempt in the additional call, created
  only when additional-call enrolment is confirmed; an expired ordinary attempt
  remains terminal history and its ordinary appointment is cancelled first.
- Additional-call enrolment is ordinary enrolment for that call, has a
  call-scoped window, and has no late path.
- Committee and scheduling runs are scoped to a call; the term is derived from
  the call.
- A term outcome is recorded once per thesis and term; `NO_DEFENCE` means no
  defence act occurred and is not an evaluation value. The confirmed TFE
  double-call `NP` is recorded by the Academic Administration as a *sua sponte*
  decision.
- Candidate eligibility is not official eligibility; official eligibility is not enrolment.
- Only an eligible official result updates the student flowchart and events list
  and queues exactly one localized standard eligibility email; duplicate results
  create no duplicates. Candidate eligibility never triggers either. A negative
  or missing result never sends the standard eligibility email and never shows
  the eligible milestone.
- A correction or revocation supersedes the eligibility milestone; it never
  deletes it. The current state and next action reflect the latest official
  result.
- The additional-call enrolment window opens after the ordinary submission
  deadline; terms are logical grouping units and do not constrain
  call windows or defence periods.
- Late ordinary enrolment is accepted only before the ordinary submission
  deadline. After the deadline the student cannot enter the ordinary call; the
  student is automatically eligible for the additional call if an ordinary
  attempt exists, otherwise a later term applies. A never-enrolled student does
  not get the additional call.
- Additional-call eligibility is automatic from the ordinary attempt status at
  the ordinary submission deadline; the Phase 3 worker sets
  `ThesisAttempt.additional_call_eligible_at`; no separate Registrar's Office eligibility
  result or import is required.
- Incremental committee and scheduling runs are scoped to the late attempt and
  never modify existing committees or firm appointments.
- A reconciliation for a late enrolment does not create a student-facing
  eligibility milestone or send the standard eligibility email.
- Students can read only their own relevant term calendar; they never receive
  full reference-data access. The calendar returns the applicable term and call
  windows; deadlines use school time and reflect the current value.
- The student flowchart, events list, known-dates card, Home, and eligibility email
  show the inscription deadline and the applicable call enrolment window; a
  past deadline produces a later-term message, not an active deadline.
- The enrolment event and the attempt's enrolment state are idempotent by external reference/dedupe key.
- A committee has exactly three distinct eligible teachers and no supervisor.
- An active term/call availability exclusion removes the teacher from committee
  candidate triples and replacement candidates for that scope. It is an
  availability constraint, not an eligibility decision.
- The committee run stores the availability-exclusion snapshot; private notes are
  never exposed in run diagnostics or to students.
- An exclusion added after a committee exists creates a committee issue or
  diagnostic; it does not silently mutate the committee. Cancelling it affects
  future runs and replacements only.
- Committee assignment is not externally notified. The notification set is sent
  only when the `DefenceAppointment` is confirmed (firm).
- Hard committee rules are never relaxed without a reasoned audited waiver.
- The committee rule version recorded on a run, and the member snapshots, are immutable once used.
- Committee fairness uses a versioned service measure. Phase 2 counts current
  effective committee obligations; later phases add completed service
  obligations and participation reporting. Committee runs store the measure and
  the service snapshot. Cancelled and replaced-out assignments are excluded;
  replacement members are included.
- Service and attendance are role-neutral. President, first vocal, second vocal,
  and acting president each count once; roles remain for committee validity,
  rule trace, replacement, and act organization.
- Actual attendance is never inferred from a committee appointment;
  `DefenceAct` is the authoritative participation record.
- A replacement preserves the old committee and revalidates against current
  data.
- A post-scheduling replacement also revalidates the existing
  appointment: no simultaneous committee service or supervisor attendance,
  room/slot fit, and the per-call consecutive-slot limit `K`.
  If no feasible candidate exists, create a diagnostics task; do not reschedule
  other defences automatically.
- Slots are generated from the call's intensional slot pattern; all slots have
  the same size, equal to one defence act.
- A defence appointment occupies exactly one slot and one room. It never
  exceeds the room's simultaneous-defence limit, and a room limit of 1 means
  exclusive use. It never double-books a committee member or supervisor.
- Room concurrency applies to appointments in the same slot, and the scheduling
  run snapshots the room limits and generated slots it used.
- A committee member serves at most `K` consecutive slots in a call; a free slot
  resets the count. Supervisors are constrained by conflict checks, not `K`.
- Room blackouts select slots; no continuous-time blackout is used.
- A scheduling run commits no partial plan.
- A manual move of a provisional appointment is a planning edit; a reschedule
  of a confirmed appointment is revalidated, audited, and notified.
- An appointment is `CONFIRMED` only after an authorized clerk confirms the
  provisional appointment or reschedule.
- Provisional appointments are internal planning records; they are never
  presented as confirmed and their edits do not notify external actors.
- Confirmed appointments are pinned against later scheduling runs; a run may
  propose a reschedule but cannot silently replace them.
- Appointment states are explicit and extensible; unknown states fail closed.
- Additional-call reuse of a committee is revalidated.
- Every state change is audited and every notification is written to the
  outbox in the same transaction.

Test focus:

- migration from `0020` on fresh and populated databases;
- CSV template versions, dry-run, duplicate rows, unknown IDs, partial failure,
  and re-upload idempotency;
- eligibility deadline and degree-active rules;
- only an eligible official result updates the student flowchart and events list
  and queues one localized standard eligibility email; duplicate/replayed results
  are idempotent; candidate eligibility does not notify; a negative result does
  not create the milestone and does not send that email;
- correction/revocation supersedes the eligible milestone, leaves no stale
  eligible state, and sends a correction notice only if the student was already
  notified as eligible;
- student term-calendar access: own dates only, no reference access, localized
  school time, call-scoped windows, additional window after the ordinary
  submission deadline, deadline changes reflected, past deadline produces a
  later-term message, and the eligibility email includes the exact inscription
  deadline and applicable call window;
- attempt creation: no row before confirmed enrolment; ordinary and additional
  calls each create their own row; late ordinary enrolment creates when absent;
  re-enrolment after cancellation reactivates the same row; the additional
  attempt is created only on confirmed additional enrolment after the ordinary
  attempt is terminal; no `PLANNED` or pre-enrolment state exists;
- late ordinary enrolment: before the main committee run joins the main run;
  after it uses a single-attempt incremental run; after firm appointments uses a
  single-thesis scheduling pass with firm appointments fixed; after the ordinary
  submission deadline is rejected; a never-enrolled student does not get the
  additional call;
- additional-call eligibility field and Phase 3 hand-off: Phase 2 exposes the
  field and call window; Phase 3 sets it at the ordinary submission deadline
  from the ordinary attempt status; no separate Registrar's Office
  eligibility task or import; additional-call enrolment still requires a
  Registrar's Office confirmation;
- term outcome: one `ThesisTermOutcome` per thesis and term; `NO_DEFENCE` is
  not an evaluation value; the Academic Administration records the confirmed
  TFE double-call `NP` as a *sua sponte* decision; the Phase 3/4 hand-off is
  explicit;
- an eligibility reconciliation for a late enrolment creates no milestone and no
  standard eligibility email;
- the call-first additional-call workflow is accepted in D18b and must be tested
  as one call-parameterized path, not a separate additional-call flow;
- call-scoped additional-call path: ordinary and additional calls share the
  workflow, the additional window has no late path, the ordinary attempt
  expires, and committee reuse is revalidated;
- committee hard/soft constraints, fairness, and infeasibility;
- teacher availability exclusions: term-wide and call-specific, ordinary and
  additional calls, candidate and replacement exclusion, existing-committee
  issue/diagnostic, cancellation affecting future runs only, run snapshot,
  private-note privacy, and authorization;
- availability-adjusted fairness: leave, sabbatical, reduced load, and long
  illness reduce capacity; conflict exclusions do not; one-off call scope; zero
  capacity; historical exclusions; no fairness debt on return; denominator
  snapshot;
- Phase 2 service-obligation fairness: effective committees only,
  cancelled/replaced-out assignments excluded, replacement member included;
- role-neutral service and attendance counts: president, vocal, and acting
  president each count once; no role-balance objective; role-specific committee
  rules are still tested;
- projection rebuild from completed service obligations when `DefenceAct`
  becomes available; attendance and acting-president reporting separate from
  fairness; absence does not reduce the fairness count; no mutable counter on
  `Teacher`;
- pre-scheduling replacement, fixed-appointment post-scheduling
  replacement, no-candidate diagnostics, optional single-defence move, and no
  cascading reschedule;
- committee assignment sends no notification; confirming the appointment sends
  the notification set;
- provisional vs confirmed appointment states, visibility, notification,
  pinning, and unknown-state fail-closed behaviour;
- issue filing and replacement before and after confirmation while the
  issue-cutoff frontier remains undefined;
- slot patterns: generated slots have the same size as one defence act; one
  appointment occupies one slot; different rooms are independent;
- room concurrency: limit 1 rejects a second appointment in the same slot,
  limit N accepts N and rejects N+1, blackouts select slots, capacity is
  snapshotted in the run, and manual moves revalidate it;
- `K`: a committee member may serve `K` consecutive slots; a free slot resets
  the count; supervisors are not subject to `K`;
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

- inscribed theses can be proposed as candidates, exported, and confirmed as
  eligible and enrolled;
- only eligible official results trigger the standard eligibility email;
  negative results do not send it; corrections or revocations supersede the
  milestone and notify only if the student was already notified as eligible;
- students see the relevant inscription deadline and applicable call enrolment
  window in My Thesis, Home, and the eligibility email; the additional-call
  window opens after the ordinary submission deadline; a past deadline points to
  the later-term process;
- confirmed enrolments create attempts with idempotent RegistrarEvent evidence;
- attempts are created only by confirmed enrolment, start as `ENROLLED`, and
  never exist as a pre-enrolment proposal; late ordinary enrolment creates when
  absent, and re-enrolment after cancellation is an audited correction;
- late ordinary enrolments are accepted only before the ordinary submission
  deadline; after the main committee run they use a scoped incremental run;
  after firm appointments they use a single-thesis scheduling pass with existing
  firm appointments fixed; after the deadline there is no late ordinary
  path: an ordinary attempt becomes eligible for the additional call, and a
  never-enrolled student follows the later-term process; additional-call
  attempts follow the accepted D18a/D18b model;
- the additional-call eligibility field and Phase 3 worker hook
  exist; Phase 3 sets the value from the ordinary attempt status at the ordinary
  submission deadline; no separate Registrar's Office eligibility result
  or import is required; additional-call enrolment still requires Registrar's
  Office confirmation;
- the accepted D12 attempt lifecycle and term-outcome model are recorded; the
  `ThesisTermOutcome` data model and Phase 3/4 hand-off for automatic
  additional-call eligibility, attempt expiry, `NO_DEFENCE`, and the Academic
  Administration `NP` decision are recorded and tested where Phase 2 owns them;
- every enrolled attempt can receive a valid committee or an explicit
  diagnostics task;
- committee issues and replacements preserve history and revalidate all rules,
  including the existing appointment constraints after scheduling;
- teacher availability exclusions are administrable and enforced in committee
  and replacement runs; private notes remain restricted; later exclusions do not
  silently mutate committees;
- availability-adjusted fairness prevents leave from creating a fairness debt
  while service reporting remains raw and role-neutral;
- teacher service statistics are role-neutral; roles remain for committee
  validity, rule trace, replacement, and act organization;
- committee fairness uses a versioned, rebuildable service measure; Phase 2
  stores current committee obligations, and later phases add completed service
  obligations and participation reporting without a mutable counter;
- every committee can receive a confirmed (firm) defence appointment or an
  explicit diagnostics task;
- provisional appointments remain internal and are never presented as
  confirmed; confirmed appointments are pinned against later runs; reschedules
  preserve history and notify;
- appointment states are explicit and extensible; unknown states fail closed;
  committee issues are self-scoped, and new filings close
  at 00:00 school time `K` weeks before the defence period starts, with `K`
  call-scoped, default `2`, and range `0–52`;
- rooms and their simultaneous-defence limits, call-scoped slot patterns,
  generated slots, slot-based blackouts, per-call `K`, and concurrency caps are
  administrable;
- every defence appointment occupies exactly one slot, and all slots have the
  same size as one defence act;
- no hard constraint is relaxed silently, and manual intervention is audited;
- all affected actors are notified when the relevant state is confirmed;
  committee assignment alone does not notify;
- the migration chain works on fresh and populated databases;
- `make check` and `make visual` pass;
- architecture, authorization, API, database, and operational documentation
  reflect the implemented behaviour.

## 14. Planning sequence

1. Record the accepted decisions D1–D18, D18a, and D18b. **Done.**
2. Write `plan.md` as the package map: P2.0–P2.8 with one-page contracts,
   interfaces, dependencies, and acceptance tests.
3. Approve the plan and freeze plan scope.
4. Start P2.1 and P2.2 in parallel.
5. Write each focused spec at package kickoff: CSV for P2.2, committee rules and
   the service projection for P2.4, and scheduling/CP-SAT for P2.6. Do not write
   them all upfront.
6. Add the Phase 2 acceptance record only after implementation evidence exists.

### 14.1 Documentation placement

Apply this rule systematically to every package and to later phases:

- `plan.md` is the only home for package outcome, dependencies, boundaries,
  kickoff, slices, status, acceptance, out-of-scope, and close-out.
- A spec is a technical contract only. It does not carry package status,
  kickoff, slices, acceptance ownership, or close-out.
- Split specs by audience and contract boundary. A public or clerk-facing
  exchange contract, such as CSV templates and columns, stays separate from the
  internal implementation contract, such as task/item/event storage, APIs, and
  apply handlers.
- Keep one contract per spec. Link related specs instead of copying their
  content.
- A package may have no spec, one spec, or several specs. P2.1 has none; P2.2
  has the public CSV contract in `spec-001-csv-exchange.md` and the internal
  import-bus contract in `spec-002-registrar-import-bus.md`.
- When a package starts, record its slices in `plan.md`. When a spec is
  written, link it from the package block and the spec index.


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

## 16. Cross-phase obligations

These commitments are outside Phase 2 implementation but are required by the
Phase 2 design and must be carried into later plans and acceptance records.

| Phase | Obligation |
|---|---|
| 2 | Record current committee service obligations, replacement and issue history, and the service measure and policy version in committee runs. Do not store attendance or a mutable service counter. |
| 3 | Implement submission/approval, `APPROVED_FOR_DEFENCE`, the approved-for-defence deadline, deadline expiry, and the worker that sets `ThesisAttempt.additional_call_eligible_at`; test the Phase 2 hand-off. |
| 4 | Implement `DefenceAct`; record attendance, absence, and acting president; record final evaluation values (numeric or `NP`) and result consolidation, including the Academic Administration `NP` decision in the confirmed double-call non-evaluation case; confirm completed service obligations; rebuild `TeacherServiceProjection` for historical terms; switch fairness to completed service obligations plus outstanding current committee obligations; report attendance separately; bump the committee policy version; test the transition. |
| 5 | Build role-neutral teacher-facing service statistics from the same projection; expose confirmed attendance, non-attendance, incompatibilities, and replacements separately; implement the retention purge/export and apply the policy; do not duplicate the counter. |
| All later phases | Preserve committee, replacement, issue, and appointment history. Never infer attendance from an appointment. Keep the service measure and policy version snapshotted in every committee run. |
