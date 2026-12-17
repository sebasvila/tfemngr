# bugs-008 — Phase 2 post-acceptance follow-up observations

- **Phase:** 2
- **Type:** Bug report (multi-observation)
- **Status:** Solved — all 16 observations solved or implemented; Observation 16 lifecycle work deferred to Phase 3 as Q-013
- **Opened:** 2026-11-26
- **Reported by:** Project owner
- **Related:** [plan.md](plan.md); [bugs-007](bugs-007.md); [detail-register](detail-register.md); [frontend style guide](../../guides/frontend-style-guide.md)
- **Applied:** —
- **Verification:** —

<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-12-17 | Made the human role walk informal and optional rather than a formal Phase 2 acceptance prerequisite. | — |
| 1 | 2026-12-17 | Existing Phase 2 post-acceptance bug report covering observations 1–16. | — |

## Purpose

This file collects new Phase 2 bugs and improvement requests after the
bugs-007 follow-up so they can be triaged together and implemented later.

Add each report as an `## Observation N` section with the same shape as
bugs-005, bugs-006, and bugs-007: original report, assessment, fix,
verification, and follow-ups. Keep independent observations separate even when
they touch the same screen.

Triage and any fix require an explicit owner order.

## Observations

### Observation 1 — Double-degree thesis records and shows its base degrees

- **Status:** Solved — implemented 2026-11-28; migration `0035`.
- **Reported by:** Project owner
- **Surface:** Thesis degree snapshots and every user-facing **Degrees** field: `/theses/{id}`, the student thesis workspace, the student home summary/task metadata, `/my-theses`, and the Registrar's Office task detail/list; `ddst-additional` fixture.

#### Original report

> A student of a double degree is not a student of its base degrees. A
> double degree is a degree on its own. However, with `ddst-additional`
> fixture, `/theses/{id}` shows under field 'degrees' the double degree and the
> base degrees, which is confusing.

#### Owner clarification

> Nobody requires the base degrees but to compute total credits, and to know who
> teaches in the double degree. Other than that a double degree is a first-class
> degree with a single name, code, students, etc. A student of a double degree is
> not a student of a base degree. This must drive the UI details.

> A double degree student enrolls into a double degree, not in base degrees.
> Additionally, it seems that double degree thesis have no need to record base
> degrees.

#### Assessment

**Confirmed, with a stronger conclusion: the `BASE` rows should not be stored on
the thesis at all.**

The domain rule is:

- The double degree is the student's degree: one code, one name, one cohort.
- A double-degree student enrols in the double degree, not in either base
  degree.
- Base degrees are reference/configuration data used only to compute the double
  degree's total credits and to match teachers who teach in it.
- User-facing **Degrees** fields show only the primary degree.
- The thesis's primary degree snapshot already carries the double degree's code,
  name, level, and **total** TFE credits. The base rows add no durable value.

Before the fix:

- `create_thesis()` writes a `PRIMARY` row and, for a double degree, two `BASE`
  rows.
- `ThesisRead.degrees` therefore contains three rows for a double degree, with
  `BASE` ordered before `PRIMARY`.
- `ThesisFactsPanel` joins every row under **Degrees**.
- `HomePage` and `homeView.thesisDegreeCodes()` join every row for the student
  home summary/task metadata.
- `ThesisOverviewRead.degree_codes` contains every row; `/my-theses` renders
  them under **Degrees** and `homeView` uses them for teacher task metadata.
- `RegistrarTaskRead.degree_codes` is built from primary plus base codes and is
  rendered under **Degrees** in the task detail and table.
- `ThesisPanels` only shows the grade level when `degrees.length === 1`; a
  double degree has three rows and loses the level line.

Internal uses that currently depend on the rows, and how they should work after
the change:

- `_degree_credits()` sums the two base-degree credits when creating the thesis.
  Keep that calculation, but store the total on the primary degree snapshot.
- Committee targeting uses the set of degree IDs to match teachers. After
  removing base rows, resolve the base-degree IDs from
  `DoubleDegreeBase`/`base_degrees_for_double_degree()` at the point of teacher
  matching.
- Enrolment eligibility currently checks the active status of every degree row.
  After removing base rows, the primary double degree is the enrolment unit; if
  the project still requires both base degrees to be active, resolve that from
  reference data explicitly and document the rule.
- Topic eligibility already uses reference base degrees rather than thesis
  snapshots and needs no change.

This is a data-model simplification plus a display fix. It requires a data
migration to remove existing `BASE` snapshot rows; no new thesis columns are
needed because the primary snapshot already stores the total credits.

#### Fix

Implemented:

- Stopped creating `ThesisDegree` rows with `kind = BASE` in
  `create_thesis()`. The primary row continues to store the double degree's
  code, name, level, and total TFE credits.
- Added migration `0035_remove_thesis_base_degrees`:
  - normalizes existing `registrar_task.degree_codes` for thesis-inscription
    tasks to the primary code;
  - deletes existing `thesis_degree` rows where `kind = 'BASE'`.
- `ThesisRead.degrees` returns the primary row only, even if a legacy base row
  survives.
- `ThesisOverviewRead.degree_codes` returns the primary code only.
- `thesis_degree_codes()` and Registrar task creation return/store the primary
  code only.
- Committee targeting resolves base-degree IDs from
  `DoubleDegreeBase`/`base_degrees_for_double_degrees()` for teacher matching,
  instead of reading thesis snapshots.
- Enrolment eligibility evaluates the primary double degree; base-degree active
  status no longer gates enrolment.
- Tests cover primary-only thesis reads, primary-only overview and Registrar
  task data, DDST topic/thesis creation, and DDST committee/teacher matching.
  `ThesisDegreeKind.BASE` remains in the enum/check constraint temporarily for
  compatibility, but no new base rows are written.

#### Verification

Verified 2026-11-28:

- `make check` — passed. Backend: 325 tests passed, 1 skipped, 5 deselected,
  87.62% coverage. Ruff, format, mypy, migration chain/schema check, OpenAPI
  checks, frontend lint/typecheck, 315 frontend tests, and the production build
  all passed.
- `tests/test_overview_scope.py` asserts that the double-degree thesis read and
  overview expose only `SC-DDST`.
- `tests/test_topics.py` asserts the DDST thesis exposes only `DD-DOUBLE`, keeps
  the 24-credit total, and creates a Registrar task with only `DD-DOUBLE`.
- The DDST CLI fixture scenarios pass, covering committee matching from
  reference base degrees.

#### Follow-ups

- `ThesisDegreeKind.BASE` and the `kind` check constraint can be retired in a
  later cleanup once no historical tooling depends on the enum value.
- The primary degree snapshot remains authoritative for historical code, name,
  level, and total credits.
- Base degrees remain reference configuration for credits, teacher matching,
  enrolment policy, and rule traces; they are not displayed as the student's
  degrees.

### Observation 2 — Cancelled ordinary attempt and additional-call lineage are not visible

- **Status:** Solved — implemented and applied 2026-11-28, including the approved continuous-fork process diagram.
- **Reported by:** Project owner
- **Surface:** `/theses/{id}` registered stamps and academic facts, `/overview`, `/theses-in-progress`, the student thesis workspace known dates/process diagram, and the shared thesis read models; `ddst-additional` fixture.

#### Original report

> under fixture ddst-additional, stud4 didn't submit for ordinary call and,
> thus, jumped to additional call. However, there is no trace in /theses/{id} of
> this fact. This could be right but I need to think about first.

#### Assessment

**Confirmed as a display fact; whether it is a defect is undecided.**

- In the fixture, the DDST thesis first receives an ordinary attempt through
  `_ddst_bundle` → `apply_enrolment`, and the ordinary committee is run. The
  attempt is then cancelled with the reason `Replaced by the additional-call
  enrolment.`, and an additional attempt is enrolled in `HV-ADD`. The fixture
  therefore records an ordinary enrolment that was cancelled before
  submission, not merely a student who never appeared in the ordinary call.
- `ThesisService._current_attempt` returns only the active attempt, falling
  back to the latest. `ThesisRead` carries one `enrolment`, one `committee`,
  and one `defence`; for this thesis all three resolve to the additional
  attempt.
- `/theses/{id}` and the student workspace render that single current
  enrolment in the **Academic facts** panel and the stamps panel. They do not
  show the ordinary attempt, its `CANCELLED` status, the cancellation reason,
  or the ordinary committee history. The additional call is only inferable
  from the displayed `HV-ADD` call code and name.
- The history is not lost. `GET /theses/{thesis_id}/attempts` returns every
  attempt with its status, enrolment source, `call_id`, timestamps, and
  `cancellation_reason`; the cancellation is also recorded in the audit log as
  `enrolment.attempt.cancelled`. Students and staff both hold
  `ENROLMENT_READ`. The endpoint does not currently include the call code, call
  name, call kind, or appointment history, so a history-aware UI needs an
  enriched read.
- The fixture documentation states that the cancelled ordinary attempt remains
  in history. That is true in storage and through the attempts endpoint, but
  not on `/theses/{id}`.
- Whether thesis detail should remain a current-state view, with history in a
  separate surface, is a product decision.

**Reassessment — 2026-11-28.** The code and fixture are unchanged since the
original audit. `ThesisService._current_attempt` still returns only the active
attempt, `ThesisRead` still carries one enrolment, committee, and defence, and
neither `/theses/{id}` nor the student workspace consumes
`GET /theses/{id}/attempts`.

The gap is narrower than the original report suggests. `ThesisEnrolmentRead`
already exposes the current attempt's `source` (`ORDINARY`, `LATE_ORDINARY`,
`ADDITIONAL`), but the UI ignores it. The additional call is visible through the
call code and name; what is missing is the provenance of that enrolment and the
fact that an ordinary attempt preceded it.

Initial recommendation: keep the **Academic facts** fact list and the student
**Committee and defence** panel current-only. The owner proposal below
supersedes the earlier idea of limiting the whole detail to current-state-only:
it keeps history in the registered stamps, known dates, and process diagram,
while the two current-state panels remain unchanged.

This is not a data-loss or permission gap. `GET /theses/{id}/attempts` remains
authorized and returns the cancelled ordinary attempt, its source, `call_id`,
timestamps, and cancellation reason; the audit event
`enrolment.attempt.cancelled` remains recorded.

**Owner proposal — 2026-11-28.** The owner proposes four related changes. They
are assessed here as design direction, not as an ordered fix. The owner also
clarified that “submission failed” means the ordinary manuscript was **not
approved for defence** by the ordinary approved-for-defence deadline; it is not
limited to a missing submission.

| Hint | Assessment | Work required |
|---|---|---|
| 1. Registered stamps: keep one enrolment stamp per call and one defence-appointment stamp per call; label the ordinary and additional rows explicitly; keep Academic facts current-only. | Feasible and consistent with the stored attempt and appointment history. It requires a thesis-history read that includes call labels and appointment history; `ThesisRead` currently carries only the current attempt. | Enrich `GET /theses/{id}/attempts` or add an equivalent history read with call code/name/kind and per-attempt appointments. Render one row per call, including the cancelled ordinary call when the additional call exists; collapse superseded reschedules within a call to one row. Decide the late-ordinary label and the tone for a cancelled ordinary appointment. |
| 2. TFE overview: add a **call** column with `-`, ordinary, or additional. | Feasible. It applies to the **Theses** tab and shows the current attempt's call; a thesis with no attempt shows `-`. The **Topics** tab has no attempt or call, so a call column there would always be `-`. `_overview_context` already loads attempts and calls, so the backend addition is small. | Add `call_kind` (and optionally call code/name) to `ThesisOverviewRead`; render the column in the theses table only; map late ordinary to ordinary. |
| 3. My theses: add the call as a second line in the **state** column. | Feasible with the same `call_kind` field; the overview and progress lists share `ThesisOverviewRead`. The line shows the current attempt's call. | Add the subline under the state badge; keep the co-advisor note readable; show `-` when there is no attempt. |
| 4. Student thesis workspace: keep **Committee and defence** current-only; show both calls' known dates; mark failed process steps; show additional-call stages only after the ordinary manuscript is not approved for defence. | The Committee and defence panel is already current-only. Known dates can use `StudentTermCalendarRead.calls`, which already contains the visible ordinary and additional calls. The process diagram is the largest gap: it is six fixed stages for the current attempt and has no failed state or second-call branch. | Render known dates per call. Add a failed stage state and an additional-call stage group. Trigger the additional branch when the ordinary manuscript is not approved for defence by the ordinary approved-for-defence deadline, not merely when the submission deadline passes. Mark the ordinary submission/approval stage as failed or not approved; do not show an ordinary defence stage as current. |

The proposal does not require changing the current **Academic facts** or
**Committee and defence** panels. It does require a history read and a
terminology addition for the compound stamp labels.

**Accepted decisions — 2026-11-28.**

1. **Call column and state subline.** Show the current/latest attempt's call;
   use `-` when there is no attempt. The **Call** column belongs to the
   **Theses** tab only. Late ordinary is shown as ordinary; no separate late
   label or detail is required.
2. **Registered stamps.** One row per call, ordinary first and additional
   second. Collapse superseded reschedules within a call. Keep the cancelled
   ordinary row when the additional call starts. If the ordinary call has no
   appointment, show **Not scheduled**. The committee stamp remains
   current-only.
3. **Cancelled and not-approved states.** The cancelled ordinary appointment is
   shown as **Cancelled**. The process step reads **Not approved for defence**.
   No separate late-ordinary detail is required.
4. **Known dates.** Keep academic year, term, and inscription deadline once.
   Show the ordinary call's enrolment, submission, and defence windows. Add the
   additional call's set only once the student becomes eligible because the
   ordinary manuscript was not approved. Keep the ordinary set visible.
5. **Process diagram.** Use a common request/agreement/inscription stem, then
   branch into ordinary and additional call-specific stages. Add an explicit
   **Approved for defence** stage. Show the additional-call branch at automatic
   eligibility, before additional enrolment; additional enrolment is
   current/future and becomes done when confirmed. Mark the ordinary approval
   stage as **Not approved for defence**. Show additional steps only after
   eligibility.
6. **Visibility.** Staff and students see the same stamps and known dates.
   Staff and the Registrar's Office see the full cancellation reason; students
   see a short neutral explanation.
7. **Short labels.** Accepted wording:
   - **Ordinary call enrolment**: **Ordinary enrolment** / **Matrícula ordinària**
   - **Additional call enrolment**: **Additional enrolment** / **Matrícula addicional**
   - **Ordinary call defence appointment**: **Ordinary defence appointment** / **Cita de defensa ordinària**
   - **Additional call defence appointment**: **Additional defence appointment** / **Cita de defensa addicional**
   - **Call** column: **Call / Convocatòria**; values **Ordinary/Additional** or **Ordinària/Addicional**.
8. **Phase 2/Phase 3 boundary.** Do not add a temporary Phase 2 hook or a
   read-time derived eligibility field. Use `additional_call_eligible_at`
   populated by the Phase 3 worker; the additional branch and additional known
   dates will be verified in Phase 3.

#### Fix

Implemented 2026-11-28.

**History read**

- `ThesisRead.attempts` now returns every attempt with its call id, code, name,
  kind, status, enrolment source, eligibility timestamp, cancellation reason,
  and appointment history.
- `ThesisOverviewRead.call_kind` now carries the current attempt's call kind.
- The OpenAPI document and typed SPA client were regenerated.

**Thesis detail — Registered stamps**

- Registered stamps show one enrolment and one defence-appointment row per
  call, ordinary before additional.
- Reschedules are collapsed to one row per call. Cancelled and expired attempts
  use the failed tone; a missing appointment reads **Not scheduled**.
- Staff and the Registrar's Office see the full cancellation reason; students
  see a short neutral explanation.
- The committee stamp, the submission stamp, and **Academic facts** remain
  current-only.
- The compact labels are **Ordinary enrolment**, **Additional enrolment**,
  **Ordinary defence appointment**, and **Additional defence appointment**, with
  the accepted Catalan forms.

**Overview and My theses**

- The **Theses** tab has a **Call** column with `-`, ordinary, or additional.
- The **My theses** state cell has the same call as a second line.
- Late ordinary maps to ordinary; no separate late label is shown.

**Student thesis workspace**

- The process diagram is one continuous circuit, not labeled lanes. The common
  request/agreement/inscription stem continues into the ordinary call stages.
  When the additional call applies, a dashed fork drops to a second row for its
  stages; the ordinary path stays on the main line. The call is identified only
  by the top-right **Additional call** chip, never by labels inside the diagram.
  Diagram dates use `dd/mm/yyyy`.
- On phones, the common stages run down a single vertical spine; the fork then
  opens two columns, with the ordinary path continuing on the left and the
  additional path branching to the right through explicit connectors.
- An explicit **Approved for defence** stage was added. When the ordinary
  manuscript misses the approved-for-defence deadline, the ordinary approval
  step reads **Not approved for defence** and a cancelled ordinary appointment
  reads **Cancelled**. Failed stage text is slightly larger than the other
  stage text.
- The additional branch appears only when the ordinary attempt has
  `additional_call_eligible_at`; additional enrolment is current/future until
  confirmed, then done.
- **Known dates** keeps the academic year, term, and inscription deadline once,
  repeats the call-scoped enrolment/submission/defence windows per call, and
  adds the additional set only when the eligibility timestamp is present.
- **Committee and defence** remains current-only.

#### Verification

Verified 2026-11-28:

- `make check` — passed; backend 325 tests passed, 1 skipped, 5 deselected,
  87.66% coverage; schema/OpenAPI checks, frontend lint/typecheck, 317 tests,
  and the production build passed.
- `npm --prefix frontend run visual` — 39 passed, 3 skipped at 390 and 1440 px.
- New coverage includes the multi-call stamps, overview **Call** column, My
  theses call subline, per-call known dates, failed approval/cancelled stages,
  the continuous desktop fork, the two-column phone fork, numeric diagram dates,
  the panel-level **Additional call** chip, thesis attempt/appointment history,
  and overview call kind.
- The Phase 2 fixture does not populate `additional_call_eligible_at`, so the
  additional branch is exercised with mocked history; Phase 3 supplies the real
  field. No Phase 2 fallback was added.

#### Follow-ups

- Phase 3 must apply the calendar correction in Q-012: use
  `additional_call_eligible_at` instead of the time-only submission-deadline
  check.
- The standalone `GET /theses/{id}/attempts` endpoint remains unchanged; the
  detail uses `ThesisRead.attempts` as the equivalent history read.
- Keep the staff/full-reason and student/neutral-reason split if role semantics
  change.
- The approved visual reference remains
  [thesis-process-fork-proposal.html](../../design/thesis-process-fork-proposal.html).
  The production diagram now implements it; keep the artifact as the design
  record rather than a pending proposal.

#### Phase 3 hand-off

Phase 3 must correct the student term calendar when it implements the automatic
eligibility worker:

- Populate `ThesisAttempt.additional_call_eligible_at` at the ordinary
  approved-for-defence deadline when the ordinary manuscript is not approved.
- Change `StudentTermCalendarRead` additional-call visibility from the
  time-only `now >= ordinary.submission_deadline` check to
  `additional_call_eligible_at`. An ordinary manuscript approved by the
  deadline must not expose the additional call.
- Keep the same signal for the additional branch in the process diagram and
  the additional dates in **Known dates**. Do not add a Phase 2 fallback.
- Add tests for: approved at the deadline (additional call hidden); under
  review at the deadline with eligibility set (visible); no submission with
  eligibility set (visible); cancelled or expired ordinary attempt with
  eligibility set (visible); and no ordinary attempt (no additional call).
- Record the change in the Phase 3 plan and link it back to this observation.

### Observation 3 — Vice-dean access to `/committees` and `/scheduling` needs a policy decision

- **Status:** Solved — committee and defence overview implemented 2026-11-29; operative console routes/navigation and management APIs restricted for vice-deans and coordinators 2026-12-16.
- **Reported by:** Project owner
- **Surface:** `/committees`, `/scheduling`, `/overview`, and the proposed `/committee-defence`; vice-dean and degree-coordinator roles and navigation.

#### Original report

> vice view of /commitees and /scheduling is surely not needed. Vice can see
> definitive committees and schedules through /overview. This policy must be
> confirmed first.

#### Assessment

**The current access is confirmed; the replacement design decisions are now recorded, but operational-console access remains open.**

- `routeMeta.ts` grants `VICEDEAN` access to both `/scheduling` and
  `/committees`, and includes both in the Oversight rail. `/overview` is also
  available to the role. The shell role matrix currently asserts that a
  vice-dean sees the scheduling and committee rail links.
- Both management pages are read-only for a vice-dean: the role has
  `COMMITTEE_READ` and `SCHEDULING_READ`, but not the run, confirm, move, or
  replacement permissions. The read scope is broad, however:
  - `/committees` exposes all call-scoped runs and diagnostics plus both active
    and superseded committees.
  - `/scheduling` treats a vice-dean as a run reader and exposes run history,
    diagnostics, and all appointments for the call, including `PROVISIONAL`
    appointments.
- A vice-dean is also a global overview reader. `/overview` lists all current
  (non-cancelled) theses, and each row links to `/theses/{id}`. The overview
  table now shows call, term, and visible state, but not committee or defence
  columns; committee and defence facts are reached through the linked thesis
  detail. For staff, that detail includes provisional defence data.
- The premise is therefore partly true: `/overview` is a path to per-thesis
  committee and schedule facts. It is not a definitive-only consolidated view,
  and it does not render committee or schedule columns in the table even though
  the overview read model carries a committee summary and confirmed defence
  data.
- If the policy removes the pages, the shared permissions must not be removed
  blindly. A vice-dean needs `COMMITTEE_READ` for `/my-defence`; the committee
  issue queue uses the separate `COMMITTEE_ISSUE_DECIDE` permission.
  `SCHEDULING_READ` gates the management scheduling reads; the policy must
  decide whether to narrow the role or the endpoints. The management read
  endpoints currently authorize any all-records overview reader, so a UI-only
  removal would leave direct API access in place.
- Tests that encode the current policy would need to change, notably the
  vice-dean row in `Shell.test.tsx` and any coverage that expects the
  management pages to be reachable.

#### Recorded design decisions

On 2026-11-29 the owner confirmed the design of a read-only **Committee and
defence overview** at `/committee-defence`, documented in
[committee-defence-oversight-proposal.html](../../design/committee-defence-oversight-proposal.html):

- **Access:** the vice-dean sees all enrolled theses school-wide. The degree
  coordinator sees only the theses in the corresponding degree scope(s), using
  the same exact degree-scope rule already applied by `/overview`. A double
  degree is its own scope; its base degrees do not grant access. The superuser
  sees all. Clerks keep the operative `/committees` and `/scheduling` consoles.
- **Rows:** enrolled theses only, with one current/latest enrolled attempt per
  thesis.
- **Committee and appointment:** show the active committee and its members,
  and the current defence appointment. Provisional appointments are included
  and labelled.
- **History:** a history icon on each row opens a right drawer with committee
  history (new committees, member replacements, superseded assignments) and
  appointment history (provisional creation, confirmation, moves, reschedules,
  cancellations).
- **Counts:** the summary counts respect the current filtered set.
- **Read-only:** the only row actions are the history icon and the thesis-access
  icon to `/theses/{id}`.

#### Implementation

Implemented 2026-11-29:

- Added `GET /api/v1/tfe-overview/committee-defence` with server-side search,
  degree, call, committee, and appointment filters, filtered summary counts,
  and filter options derived from the accessible scope.
- Added `GET /api/v1/tfe-overview/committee-defence/{thesis_id}/history` for
  committee versions, member replacements, and appointment changes.
- Added `/committee-defence` and the **Committee and defence overview /
  Visió general de tribunals i defenses** Oversight rail entry for the
  vice-dean, degree coordinators, and the superuser. Coordinator access uses
  the exact degree IDs from `overview_access`, including double-degree scopes.
- The table is one row per enrolled thesis with student and degree, call and
  term, active committee members, and the current confirmed, provisional, or
  cancelled appointment. History opens in a right drawer from each row.
- The thesis-detail back link recognizes `from=committee-defence` and returns
  to `/committee-defence`.
- The mobile layout uses stacked record cards; the history and thesis-access
  icons remain visible.
- `/committees` and `/scheduling` are removed from the vice-dean and degree
  coordinator routes and navigation. Clerks and the superuser retain both
  operative consoles.
- Backend permissions are unchanged: `COMMITTEE_READ` and `SCHEDULING_READ`
  still support `/my-defence` and other shared surfaces. Whether to deny the
  all-records management API reads is a separate least-privilege decision.

#### Fix

**API-level enforcement implemented 2026-12-16.**

- Added `COMMITTEE_MANAGE_READ` and `SCHEDULING_MANAGE_READ` permissions,
  granted to `SUPERUSER`, `CLERK_ADMIN`, and `CLERK_PLAIN` only. They are not
  granted to `VICEDEAN`, `DEGREE_COORDINATOR`, `TEACHER`, or `STUDENT`.
- Committee management reads now require `COMMITTEE_MANAGE_READ`:
  `GET /api/v1/committee-calls`,
  `GET /api/v1/defence-calls/{call_id}/committee-runs`,
  `GET /api/v1/defence-calls/{call_id}/committees`, and
  `GET /api/v1/committee-runs/{run_id}`.
- `GET /api/v1/committees/{committee_id}` remains object-scoped for committee
  members and thesis owners, but vice-deans and degree coordinators are denied
  unless they also hold a staff management role.
- Scheduling management reads now require `SCHEDULING_MANAGE_READ`:
  `GET /api/v1/scheduling-runs/{run_id}` and
  `GET /api/v1/defence-calls/{call_id}/scheduling-runs`.
- `GET /api/v1/defence-calls/{call_id}/appointments` keeps self-scoped
  confirmed appointments for plain teachers and students, but all-record access
  requires `SCHEDULING_MANAGE_READ`; vice-deans and degree coordinators are
  denied.
- Shared `COMMITTEE_READ` and `SCHEDULING_READ` remain for `/me/committees`,
  `/me/defence-appointments`, committee issue filing, and self-scoped
  teacher/student reads.
- Updated the authorization guide and regression tests, including the CLI
  fixture verification and authorization matrix. No schema, migration, or
  OpenAPI change was needed.

The vice-dean keeps `/overview`, `/theses/{id}`, `/committee-defence`,
`/committee-review`, and `/my-defence`. The degree coordinator keeps
`/overview`, `/theses/{id}`, and `/committee-defence`; coordinator scoping uses
the exact degree IDs from `overview_access`, including double-degree scopes.

#### Verification

Verified 2026-12-16:

- `make check` — passed. Backend: 339 tests passed, 1 skipped, 5 deselected,
  87.56% coverage. Ruff, formatting, mypy, schema/OpenAPI checks, frontend
  lint/typecheck, 337 frontend tests, and the production build passed.
- Backend authorization and object-access tests assert that vice-deans,
  degree coordinators, teachers, and students cannot reach the committee and
  scheduling management reads, while clerks and superusers retain them.
- Tests assert that `GET /api/v1/committees/{committee_id}` still serves
  self-scoped committee members and thesis owners, while vice-deans and
  coordinators are denied.
- Tests assert that `GET /api/v1/defence-calls/{call_id}/appointments` still
  serves plain teachers and students their own confirmed appointments, while
  vice-deans and coordinators are denied.
- The CLI fixture verification confirms that the coordinator keeps thesis
  access within their degree scope and loses committee management access.
- The authorization guide documents the new management-read permissions and
  surfaces. No schema, migration, or OpenAPI change was needed.

#### Follow-ups

- Keep the regression checks that the vice-dean still reaches overview, thesis
  detail, committee and defence overview, committee issues, and their own
  defence.
- Check whether `/overview` needs an explicit definitive-only presentation or
  filter before it can replace the management pages for this role.
- Add regression coverage for the double-degree coordinator scope in the new
  view; the current tests cover exact single-degree scope and an empty scope.
- The consolidated read-only view is
  [committee-defence-oversight-proposal.html](../../design/committee-defence-oversight-proposal.html).
  It is implemented and remains the design reference.

### Observation 4 — Registrar actions need matching bulk and singular clerk paths

- **Status:** Solved — implemented 2026-11-29; migration `0036`; singular actions, bulk inscription, optional candidate prefills, and singular-only corrections.
- **Reported by:** Project owner
- **Surface:** `/registrar`, `/registrar/imports`, `/theses/{id}`, registrar task/event bus, CSV templates, eligibility and enrolment services.
- **Related:** [planning brief](planning-brief.md); [architecture endpoint table](../../architecture.md#111-api-design).
- **Artifact:** [Registrar action circuits](../../design/registrar-action-circuits.html).

#### Original report

> clerkadmin has no UI surface to do some singular actions. Say declare a
> student enrolled. Is this missing?
>
> It must be possible to do these actions via a bulk import, but sometimes
> singular cases arise that require a single action. In these cases, a path
> must exist for clerks.
>
> One detail more to improve this issue: inscription has no bulk path
> available. MAybe because appeared early in phase-1 has a different
> consideration than, say, eligibility. This should be reconsidered also.

#### Assessment

**Confirmed, with a sharper scope.** The registrar flows are asymmetric, but the
gap is not a missing set of official registrar actions. It is missing symmetric
**consignation transport** for actions that happen outside the application.

The academic flows follow one pattern:

- **A — Candidate.** The application derives, from its own state and rules, who
  or what is a candidate for a registrar action. A is provisional: it is not an
  official result and may be a durable task/queue or an explicit read model.
- **B — External action.** The official act happens in the academic information
  system or the Registrar's Office process. The actor varies: a clerk for thesis
  inscription, the Registrar's Office for eligibility, the student for
  enrolment. The application does not perform B.
- **C — Consignation.** The application records that B happened, with the
  external reference, effective date, evidence, actor, and outcome. C is
  idempotent and drives the local transition, audit, and notifications.

Bulk import and singular clerk form are two **transports for C**. They are not
different registrar actions, and neither changes B. A singular screen must
capture the clerk's verification of an external act, not pretend that the
application is performing the official act.

| Academic action | A — candidate | B — external action | C — consignation | Current transport |
|---|---|---|---|---|
| Thesis inscription confirmed | Agreement fully accepted; thesis `PENDING_REGISTRAR_INSCRIPTION`; inscription task exists | Clerk registers the thesis in the academic information system | Complete the task as confirmed; record a registrar event; thesis becomes `INSCRIBED`; audit and notifications | Singular yes; bulk missing |
| Thesis inscription rejected | Same pending task | Registrar's Office rejects the inscription | Complete the task as rejected; cancel the thesis, reopen the topic and other pending requests; audit and notifications | Singular yes; bulk missing; high consequence |
| Official eligibility result | Inscribed thesis, active student and degree, term/call context, no current official decision; `run_candidates` computes a candidate list but does not create a durable queue | Registrar's Office determines official eligibility | Store the `EligibilityDecision` and registrar event; do not create an attempt | Bulk yes — `eligibility-v1`; singular missing |
| Eligibility correction or supersede | A current official decision needs correction | Registrar's Office corrects or reissues the external decision | Record the replacement with `supersedes_external_reference`; preserve the previous decision and audit chain | Correction currently possible in bulk; target is singular only |
| Ordinary enrolment confirmed | Official eligible decision, open call, inside the ordinary enrolment window, no attempt for that call | Student enrols in the academic information system | Record the confirmation; create an `ENROLLED` attempt, registrar event, audit, and notification | Bulk yes — `enrolment-v1`; singular missing |
| Late ordinary enrolment confirmed | Same candidate, inside the late-enrolment window defined by policy | Student or Registrar's Office completes the late enrolment externally | Record the confirmation with late reason and reference; create the ordinary attempt | Bulk yes; singular missing |
| Additional-call enrolment confirmed | Ordinary attempt not approved or not eligible for the additional call; additional call open; no additional attempt yet | Student enrols for the additional call externally | Record the confirmation; create the additional attempt and registrar event | Bulk yes; singular missing |
| Enrolment cancellation or same-call re-enrolment | Active attempt, or a cancelled attempt eligible for privileged correction | Registrar's Office cancels or corrects the external enrolment | Cancellation is an administrative correction; re-enrolment returns the same attempt to `ENROLLED`, with event and audit | Cancellation singular admin yes; same-call re-enrolment currently through CSV; target is singular correction only |

**Onboarding is not part of this academic pattern.** Student and teacher
onboarding already have bulk and singular transports, but the operation is
simpler local provisioning or reconciliation of person/profile data. It may
reflect an external roster, but it does not need the candidate → official
academic act → consignation sequence. The symmetry requirement still applies as
a usability expectation because both transports exist; it should not drive the
domain model for inscription, eligibility, or enrolment.

#### What the pattern reveals

1. **The missing capability is mostly C-side parity.** Inscription has a
   singular C transport but no bulk one. Eligibility and enrolment have bulk C
   transports but no singular one. Onboarding is the only complete pair, and it
   is outside this pattern.

2. **Candidate logic is not consistently durable.** Inscription creates a
   durable task at A. Eligibility `run_candidates` returns a candidate list and
   an audit record but does not create a durable task or queue. Enrolment has no
   candidate queue before confirmation because the attempt does not exist until
   C. This is not necessarily wrong, but A must be distinguishable from B and
   from the C record.

3. **Tasks and events currently blur A and C.** Import batches create
   `RegistrarTask` headers after the fact to hold items and events. Operationally
   useful, but semantically these are consignations, not outbound work. The
   cleaner model is a task for A when the application needs a clerk to act, and
   an event for C with an optional task link. A task header created only to hold
   an import batch makes a consignation look like pending external work.

4. **B remains external and authoritative.** A singular “confirm enrolment”
   screen records the clerk's verification of an external enrolment; it does not
   enrol the student. The same applies to eligibility and inscription. The
   external reference and effective date belong to the consignation record, not
   to a local pretence that the application performed B.

5. **Local gates and external facts can disagree.** If the Registrar's Office
   confirms an action that local state considered blocked, C should record the
   external fact and flag the conflict for reconciliation rather than silently
   discard the clerk's evidence. The current inscription path hard-blocks on
   `be_inscribed`; that is defensible as a policy gate, but the product needs an
   explicit exception path if external facts can precede local eligibility.

6. **Bulk and singular must share the same domain command.** The transport
   decides how rows or fields arrive; it must not decide the resulting attempt,
   decision, event, audit, or notification. A one-row CSV import is not a
   substitute for a singular action because it confuses transport with the
   domain event.

7. **The documented intent is stale.** The planning brief says the clerk
   “applies the enrolment CSV or records confirmations individually”; the
   architecture says individual actions use the clerk console. The architecture
   endpoint table also still lists `POST
   /attempts/{id}/enrolment-confirmations`, which does not exist and cannot exist
   as written because the attempt is created by C.

#### Task generation and bulk transport

**A task is one external work item, not one CSV row or one batch.** Inscription
already behaves correctly: when the student accepts the agreement and the owner
acceptance exists, the same transaction moves the thesis to
`PENDING_REGISTRAR_INSCRIPTION` and creates one `THESIS_INSCRIPTION` task.
Hundreds of agreements produce hundreds of independently addressable tasks. That
is the intended scale; it is not a reason to replace them with one batch task.

**A bulk inscription is an operation over existing tasks.**

1. The clerk filters the pending inscription worklist by term, call, degree, or
   date.
2. The clerk exports `inscription-v1`, with one row per existing task and a
   stable `task_id` plus the task version.
3. The clerk performs B for each thesis in the academic information system.
4. The clerk uploads the completed file. Dry-run validates each row; apply calls
   the same completion command used by the singular path.

One batch may cover hundreds of tasks, but each row references exactly one
existing task. A successful row completes that task and emits its own registrar
event. The batch records transport provenance and per-row outcomes; it is not a
work item and it does not create tasks. Do not create a synthetic task header
for the batch or one task per CSV row.

**Model consequences.**

- `CsvImportBatch.task_id` is a single foreign key and cannot represent a batch
  of inscription tasks. For `inscription-v1`, leave it null and add
  `CsvImportRow.task_id` so each row points to its existing task. The rows are
  the batch-to-task association; a separate join table is unnecessary.
- Export `task_id` and `version`, and reject a row whose task is missing, not
  pending, or stale. Transport must not create or reopen a task.
- Reject duplicate `task_id` rows in one batch. Each task completes once; replay
  is idempotent and returns the original outcome.
- For inscription, a `RegistrarTaskItem` is unnecessary: the task itself is the
  unit of external work. A term-level eligibility task with candidate items is a
  different case and may still use items.
- Hundreds of tasks and rows are normal. Paginate the worklist, stream or page
  the export, cap one batch at a documented size, and apply rows with partial
  results rather than one all-or-nothing transaction.

#### How A starts

A is a candidate state, not a registrar event. The registrar event bus records
C. Different academic actions need different candidate activation:

| Action | Activation | Durable work item | Recommendation |
|---|---|---|---|
| Thesis inscription | Automatic, in the agreement-acceptance transaction | One task per thesis | Keep; already implemented |
| Official eligibility | Explicit candidate run for a term, by a clerk or the Registrar's Office; a scheduler may trigger the same run later | A persisted candidate run and candidate rows; at most one term-level task if an external request needs tracking | Persist the run; do not create one task per student by default |
| Ordinary, late, and additional enrolment | No activation event; derive candidates from official eligibility, open call, deadlines, and absence of an attempt | None | Show an expected-enrolment worklist/report; C creates the attempt |
| Eligibility correction and enrolment cancellation | Discovered externally; no candidate queue | None | Record the correction directly as C, with reason and reference |

- **Inscription is automatic.** The clerk does not query the model to create
  tasks; the task appears as a side effect of the completed agreement. This is
  the existing `create_inscription_task_in_transaction` behaviour and it should
  remain the only task-creation path for inscription.
- **Eligibility is a run, not a per-student task.** `run_candidates` currently
  returns a computed list and writes an audit record, but the run is not
  durable. A term-level snapshot is the right unit because the Registrar's
  Office returns a term-level result set, candidates change as inscriptions and
  corrections arrive, and hundreds of student tasks would not correspond to
  hundreds of external clerk actions. Persist the run, its generation time, and
  its candidate rows so the export and later comparison are reproducible.
- **Enrolment is derived.** The application is not asking the student to act
  inside the application; the student enrols externally. A clerk can query
  expected enrolments versus confirmed attempts, but there is no task to file.
  The confirmation is C.
- **Corrections do not need A.** When an official fact is corrected, the
  candidate is the existing decision or attempt. The clerk records the external
  correction as C with a reason, reference, and supersede semantics.

If `/registrar` needs one operational surface, show separate sections or tabs
for **Inscription tasks**, **Eligibility candidates**, and **Expected
enrolments**. Do not force every candidate set into `RegistrarTask`; that would
make reports look like pending external work and would generate hundreds of
tasks that no clerk will complete individually.

#### Candidate exports

Eligibility and enrolment do not need a candidate task to support bulk C, but a
prefilled candidate CSV is useful. It is a convenience view of A, not a new
registrar action and not C.

- The eligibility and expected-enrolment worklists may offer **Download for C**
  for the current filter.
- The download is optional. Import accepts any valid file, including an
  Academic Information System file or a manually prepared file. It must not
  require a prior export, snapshot id, or export token.
- The file uses the same columns as `eligibility-v1` or `enrolment-v1`, not a
  separate format.
- It prefills what the application knows: template version, academic year, term,
  call, student registrar id, thesis registrar reference, and the context fields
  the template already carries. Outcome fields such as `result`,
  `external_reference`, `decided_on`, `enrolled_on`, and `late_reason` stay
  blank. Deterministic fields such as `enrolment_source` may be defaulted where
  the call type makes them unambiguous.
- The clerk can edit, add, or remove rows. The upload is validated as a
  standalone C batch; it is not required to match the exported snapshot, and
  editing the file changes no application state.
- An Academic Information System file is mapped to, or already uses, the same
  import template. The candidate export is for the manually prepared case;
  both end at the same validation and apply path.
- The export is a snapshot. Re-downloading shows the current candidates; an
  older file is not invalidated by later candidate changes, but stale or
  conflicting rows fail at apply.
- Only outstanding work should be prefilled: eligibility candidates have no
  current decision for the term; enrolment candidates have a current eligible
  decision and no active attempt for the call. Already-consigned cases are not
  offered as C work.

This keeps the candidate export from becoming a second source of truth. The
uploaded file remains transport; the registrar event and local decision or
attempt remain the consignation. No bulk path may require a candidate download
as a precondition.

Bulk inscription still requires each row to carry a valid `task_id`. The export
is the normal way to obtain it, but an existing file that already carries valid
task ids is accepted; there is no export token or prior-download gate.

#### Corrections are singular

Bulk transport is for the **first consignation** of an official result or
confirmation. It is not a correction channel for a fact that has already been
consigned.

Corrections are a **mode of the same individual C action point**, not a separate
screen. Here, **action point** means one UI resource, not one domain command.
The **Registrar actions** panel shows the current C fact and its history, and
offers the valid mode: first consignation when no current fact exists,
correction when one does. A correction appends a new event or decision with a
supersede link; it does not overwrite the previous C. At the domain level the
commands remain distinct; the panel dispatches to the correct one. A generic
upsert must not turn a duplicate first consignation into a silent correction,
because correction has different permissions, reason, evidence, and supersede
requirements.

- Eligibility supersede/correction, enrolment cancellation, and same-call
  re-enrolment after cancellation are corrections. They use singular endpoints
  with reason, external reference, evidence, and audit.
- High-consequence corrections remain administrator-gated where policy already
  requires it. Every correction must be individually visible, not hidden inside
  a large file.
- Bulk validation rejects a row that would supersede a current decision or
  reactivate a cancelled attempt, and points the clerk to the singular
  correction action.
- The existing `supersedes_external_reference` column and the bulk re-enrolment
  branch are transitional. The column may remain for template compatibility,
  but a non-empty value must fail in bulk; the same applies to reactivation.
- Inscription rejection is not a correction. It is the initial external outcome
  for a pending inscription task and may remain available in bulk, with the
  high-consequence permission or second-confirmation control.
- Do not add a bulk correction template. If a future correction volume becomes
  operationally significant, revisit this rule explicitly rather than
  overloading the import bus.

#### Fix

**Implemented 2026-11-29.** The academic registrar actions now support the
candidate → external action → consignation model through one individual UI
resource and versioned bulk transports.

- **Shared commands.** `backend/modules/enrolment/commands.py` owns
  `record_eligibility_decision` and `confirm_enrolment_attempt`. The singular
  endpoints and the CSV apply handlers call the same commands.
- **Direct singular events.** Migration `0036` makes `RegistrarEvent.task_id`
  nullable and adds `CsvImportRow.task_id` for bulk inscription. A direct
  singular event has no task link; a bulk inscription event links to its
  existing task.
- **One Registrar actions resource.** `/theses/{id}` shows the current facts,
  history, and the valid mode: first consignation or correction. The panel
  dispatches to distinct commands and appends corrections without overwriting
  the previous fact.
- **New API.**
  - `GET /registrar/theses/{id}/actions`
  - `POST /registrar/theses/{id}/eligibility`
  - `POST /registrar/theses/{id}/enrolment-confirmations`
  - `GET /registrar/inscription-candidates.csv`
  - `GET /registrar/terms/{id}/eligibility-candidates.csv`
  - `GET /registrar/terms/{id}/enrolment-candidates.csv`
- **Bulk inscription.** `inscription-v1` completes existing pending tasks keyed
  by `task_id` and `task_version`. The batch has no task header; each row
  completes its own task and records its own event.
- **Transport-only academic batches.** Eligibility and enrolment imports no
  longer create synthetic task headers or task items. Each row records its
  event directly. Onboarding keeps its simpler existing provisioning flow.
- **Candidate prefills.** Eligibility and expected-enrolment worklists can
  download the matching import template prefilled with identity and context.
  The download is optional, editable, and inert; AIS or manually prepared files
  import without a prior download.
- **Singular corrections.** Eligibility supersede, cancellation, and same-call
  re-enrolment use the individual resource. Bulk rows that would supersede or
  reactivate fail with `ROW_CORRECTION_REQUIRES_SINGULAR`.
- **Permissions.** `ELIGIBILITY_RECORD` and `ENROLMENT_CONFIRM` are granted to
  both clerk roles. Cancellation remains `ENROLMENT_CANCEL`, administrator-only.
- **UI.** The Registrar actions panel is available to clerks and superusers on
  `/theses/{id}`. `/registrar` exposes optional candidate and inscription
  downloads. `/registrar/imports` lists `inscription-v1`.

#### Verification

Verified 2026-11-29:

- `make check`: 332 backend tests passed, 1 skipped, 5 deselected; frontend
  tests passed; schema, OpenAPI, client drift, and production build green.
  After the date-formatting fix, the frontend suite has 332 passing tests.
- `npm run visual`: 41 passed, 3 skipped.
- New coverage includes singular eligibility and correction, singular enrolment
  and idempotency, cancellation/reactivation events, candidate exports, bulk
  inscription export/apply, bulk correction rejection, transport-only academic
  batches, and the single Registrar actions UI resource.
- Post-implementation fix: the Registrar actions history uses the datetime
  formatter for `decided_at`; `/theses/{id}` now loads when an eligibility
  decision exists. A regression test renders the decision history.

#### Follow-ups

- No open implementation item remains for Observation 4.
- Deferred: persist term eligibility candidate runs as reproducible snapshots.
  The current candidate export is computed on demand and does not create a
  durable queue.
- Onboarding remains outside the academic A/B/C model as a simpler provisioning
  flow.
- If correction volume becomes operationally significant, revisit the
  singular-only rule explicitly rather than overloading the import bus.

### Observation 5 — Academic state needs an explicit policy and consequence model

- **Status:** Solved — reduced to a clerk-controlled topic-request access gate; implemented 2026-12-16; migration `0039`.
- **Reported by:** Project owner
- **Surface:** `/admin/people-policy` **Topic requests**, student topic-request creation, and the student progress gate formerly called academic state.
- **Related:** [student academic state proposal](../../product/student-academic-state-proposal.md); [topic-request access](../../../backend/modules/people/topic_access.py); [people policy service](../../../backend/modules/people/service.py); [people policy page](../../../frontend/src/pages/PeoplePolicyPage.tsx); [planning brief D1](planning-brief.md#d1-student-academic-state).

#### Original report

> On clerkadmin*/admin/people-policy the panel 'academic state' allows to change
> the student academic state. I don't fully undestand (a) consequences (b) if
> changing state have some lateral efects

#### Assessment

**Confirmed.** The panel is a manual capability gate, not a lifecycle engine.
It writes one exclusive state row per student, separate from the profile
`RecordStatus` (account/login enablement).

Current capability map:

| State | Request topic | Be assigned | Accept agreement | Registrar inscription | Enrolment candidate |
|---|---|---|---|---|---|
| `ENROLLED` | yes | yes | yes | yes | yes |
| `TFE_PENDING_ENROLMENT` | yes | yes | yes | **no** | yes |
| `SUSPENDED` | no | no | no | no | no |
| `ON_LEAVE` | no | no | no | no | no |
| `GRADUATED` | no | no | no | no | no |
| `NOT_ELIGIBLE` | no | no | no | no | no |

**Direct effects**

- Only `CLERK_ADMIN` and `SUPERUSER` can change it; `CLERK_PLAIN` is read-only.
- A reason is mandatory, but the form pre-fills the previous reason, so a
  change can silently reuse an old justification.
- The update uses optimistic locking: a stale version returns
  `409 STALE_VERSION`.
- Each change writes one audit event with before/after state, reason, actor,
  and timestamp.
- `effective_at` is set to “now”; it is not a start or end date and does not
  expire.
- There are no transition rules; any state can move to any other state.
- No notification or email is sent to the student.

**Where the state is checked**

- Creating a topic request (`request_topic`).
- A teacher accepting a request (`be_assigned`).
- The student accepting the thesis agreement (`accept_agreement`).
- The registrar confirming inscription (`be_inscribed`).
- Candidate eligibility generation (`enrol`).

**Where it is not checked**

- Login and thesis reads. A suspended or graduated student can still sign in
  and view their thesis, committee, and defence.
- Official eligibility import. `NOT_ELIGIBLE` is a local label; it does not
  create or supersede an `EligibilityDecision`, and the Registrar's Office
  result remains authoritative.
- Actual CSV enrolment confirmation. The validator and apply handler do not
  consult the academic state, so a suspended or graduated student can still be
  enrolled if the row is otherwise valid. This is inconsistent with
  inscription, which is hard-blocked.
- Existing attempts, committees, appointments, and defences. The state change
  does not cancel, freeze, or reschedule them.

**Lateral effects on work already in flight**

- A pending topic request stays pending. The teacher cannot accept it while
  assignment is blocked, but the request is not automatically closed.
- A draft thesis stays draft. The student cannot accept the agreement; if both
  parties had already accepted, the inscription task is created but its
  confirmation is blocked.
- An inscribed or enrolled thesis stays inscribed or enrolled. Its committee
  and defence remain active.
- `GRADUATED` does not close or archive the thesis; it only blocks the gated
  actions.

`TFE_PENDING_ENROLMENT` is the surprising state: it still allows requesting,
assignment, agreement acceptance, and candidate inclusion, but blocks registrar
inscription. Because the state is manual and never expires, a pending
inscription task can remain stuck until a clerk changes it.

**Why the panel is unclear**

- It shows only student, state, reason, and Save. It does not state which
  actions each state blocks.
- It does not show `effective_at`, who last changed the state, or the audit
  history.
- It has no confirmation step; the selected state is applied immediately.
- The previous reason is pre-filled, so the audit reason can be stale.
- The student can read `/me/academic-state`, but no student-facing screen shows
  the state, its effective date, or the next step.
- `NOT_ELIGIBLE` and `TFE_PENDING_ENROLMENT` sound like official eligibility
  states, but they are local operational labels.

**Owner decisions — 2026-12-16.**

- The real student academic condition is represented by internal relations
  (thesis, inscription, eligibility, attempts, committees, and defence), so the
  manual academic-lifecycle states are retired.
- Keep one clerk-controlled use case: marking an onboarded student **not allowed
  to request a topic**. This is the only gate; existing pending requests can
  still be accepted.
- Remove the assignment, agreement acceptance, Registrar inscription, and
  enrolment-candidate gates. Registrar eligibility, inscription, enrolment
  facts, and privileged corrections remain authoritative.
- Existing work continues unchanged.
- No student-facing visibility or student notification.
- The staff panel shows **Topic requests: Allowed / Blocked**, requires a fresh
  reason, confirms blocking, and shows the current `since` date, reason, last
  actor, and audit history.

#### Fix

Implemented 2026-12-16:

- Replaced `StudentAcademicState` with `StudentTopicRequestAccess` and migration
  `0039_topic_request_access`. The new table keeps one row per student with
  statuses `ALLOWED` and `BLOCKED`; existing rows migrate preserving the old
  request-topic behaviour:
  - `ENROLLED` and `TFE_PENDING_ENROLMENT` become `ALLOWED`;
  - `SUSPENDED`, `ON_LEAVE`, `GRADUATED`, and `NOT_ELIGIBLE` become `BLOCKED`.
- Added staff endpoints `GET/PUT /api/v1/students/{student_id}/topic-request-access`
  and removed `/api/v1/me/academic-state`. Responses include the current status,
  effective date, reason, updater display name, version, and audit history.
- Removed the `be_assigned`, `accept_agreement`, `be_inscribed`, and eligibility
  candidate `enrol` gates. Only `ThesisService.create_request` calls
  `require_topic_request_access`; blocked students still receive a clear
  forbidden response when creating a new topic request.
- The People policy **Topic requests** tab now shows a simple Allowed/Blocked
  control, current access summary, `Since`, reason, last actor, and audit
  history. The reason starts empty, blocking requires confirmation, and a fresh
  reason is required for every change.
- Official eligibility candidates, Registrar inscription, actual enrolment
  confirmation, privileged manual enrolment/corrections, and all existing work
  are unaffected by the local gate.
- Updated terminology, documentation, OpenAPI and typed client, tests, and the
  visual test.

#### Verification

Verified 2026-12-16:

- `make check` — passed. Backend: 340 tests passed, 1 skipped, 5 deselected,
  87.59% coverage. Ruff, formatting, mypy, migration/schema checks,
  OpenAPI/client drift checks, frontend lint/typecheck, 337 frontend tests, and
  the production build passed.
- `npm --prefix frontend run visual` — 43 passed, 3 skipped at 390 and 1440 px.
- Backend coverage asserts the default `ALLOWED` row, update, history, stale
  version, permission denial, removal of `/me/academic-state`, and that a
  blocked student cannot create a new topic request while existing pending
  request acceptance, agreement acceptance, Registrar inscription, and
  eligibility candidate listing continue.
- Frontend coverage asserts the **Topic requests** tab, Allowed/Blocked control,
  current access summary, fresh reason, confirmation before blocking, audit
  history, and request payload.
- Migration `0039_topic_request_access` upgrade/downgrade and schema checks
  passed; OpenAPI and the typed SPA client were regenerated.

#### Follow-ups

- The gate is intentionally limited to creating topic requests. A future
  workflow gate needs an explicit owner decision and a new capability rather
  than reviving the retired academic states.
- Keep official Registrar facts separate from the local staff gate.
- No student-facing visibility or notification is planned.

### Observation 6 — Realistic-volume fixture and human performance test

- **Status:** Solved — reassessed 2026-12-16; UI truncation remediation, realistic-volume fixture, isolated stack, verification, diagnostic baseline, and human role-walk design implemented 2026-12-17; read-model performance findings moved to [bugs-009](bugs-009.md); <mark class="revision">the human role walk is optional and informal, not a formal acceptance prerequisite.</mark>
- **Reported by:** Project owner
- **Surface:** human-verification fixture tool, `/overview`, `/committee-defence`, `/committees`, `/scheduling`, student catalogue, requests, backend read models, UI tables.

#### Original report

> At some time I would like to make human tests with a realistic number of entities
> in the system. Two things must be discovered: performance of the system with more
> realistic volumes of data, and how UI performs when data volume is close to real
> one. Specially in UI I guess some elements will not be apropriate for realistic
> volumes of data. Is it possible to generate and apply a specific fixture of this
> kind?

#### Assessment

**Feasible, but the current fixture tool cannot provide it as-is.**

- `backend.cli.fixtures` is a small, deterministic, service-first human-verification
  tool. It supports levels 0–2 and individual scenarios, not hundreds of records.
- `tests/load_scenario.py` already seeds the peak shape — 224 theses/attempts in one
  call and 60 teachers across eight areas with reduced availability — but it is
  pytest-only and does not create the full UI data set. Requests, committees,
  appointments, issues, and a realistic annual spread are missing.
- The UI already shows likely volume pressure points:
  - `/overview` loads up to 500 topics and theses and filters them client-side.
  - `/committees` loads 50 committees per call.
  - `/scheduling` loads 100 appointments per call.
  - The student catalogue loads at most 100 topics.
  - These four surfaces have no pagination or “load more”.
  - `/admin/people` and `/admin/outbox` already use pagination and provide the
    pattern to reuse.
- At 224–320 rows, raw React rendering may still be acceptable; the larger risk is
  truncation and unsuitable table design. The test must measure both performance and
  fitness for the volume.

**Proposed fixture.** A dedicated volume profile on an isolated stack, not another
small scenario.

| Data | Recommended realistic volume |
|---|---|
| Academic years / terms / calls | One current year, two terms, ordinary and additional calls |
| Teachers | 60 |
| Students | 320 |
| Topics | 320 across draft, open, and assigned states |
| Requests | 400–600 across pending, accepted, rejected, and withdrawn |
| Theses | 320, with a peak term of 224 |
| Attempts | 224 in the peak call, plus 96 elsewhere |
| Committees | 224 in the peak call, three members each |
| Appointments | 224 in the peak call, mixed provisional and confirmed |
| Issues / replacements | 10–20 each, including one pending replacement |
| Personas | Teacher, coordinator/vice-dean, clerk, clerk-admin, student |

Generation approach:

1. Reuse the deterministic peak shape from `tests/load_scenario.py`.
2. Add the missing requests, committees, appointments, issues, and representative
   states.
3. Use services for representative end-to-end records and bulk inserts for the
   high-volume records, followed by a verification pass for invariants and counts.
4. Keep a deterministic seed and anchor.
5. Use a separate Compose project (`tfemngr-volume`) with separate ports and
   volumes, so the normal human-verification stack is untouched.
6. Provide `volume-up`, `volume-fixture`, `volume-verify`, and `volume-down`.

Use realistic-looking synthetic data wherever possible: plausible personal names, degree codes and names, topic titles, abstracts, organisation names, and varied lengths and accents. Do not use labels such as `Teacher0`, `Student0`, or `Peak thesis 0` in user-visible fields; those are appropriate for automated benchmark data but make a human UI evaluation harder. Keep any synthetic marker in emails, login IDs, metadata, or an internal reference instead.

**Reassessment — 2026-12-16.**

The report is confirmed and feasible, but the work is still not implemented. The
current codebase makes the UI pressure points sharper and exposes two count
inconsistencies in the illustrative volume table above.

**Current tooling and coverage**

- `backend.cli.fixtures` remains the small service-first catalogue: L0–L2 plus
  19 scenarios, with `--level` or `--scenario`, a single runtime manifest,
  anchor support, and an HV-specific `verify` catalogue. It has no volume
  profile or synthetic person/name generator. `backend.cli.human_verification`
  separately creates the 10-account minimum Phase 1 fixture used by the HV
  stack.
- `tests/load_scenario.py` seeds only the 224-target peak call: 60 teachers,
  eight areas, two degrees, 224 assigned topics/theses/attempts, and matching
  Registrar tasks/events. It does **not** create requests, committees,
  appointments, issues, replacements, scheduling/committee runs, the remaining
  annual theses, an additional-call population, or walk personas. It uses
  direct ORM inserts in one transaction, `Teacher0`/`Student0`/`Peak thesis 0`
  visible names, and callers pass a random prefix.
- `make test-load` runs `tests/test_committee_load.py` and
  `tests/test_scheduling_load.py`. They measure the committee planner/run and
  scheduling planner/worker on SQLite and PostgreSQL when configured; they do
  not benchmark read endpoints or UI rendering. `tests/test_query_counts.py`
  guards query-count growth only for `/topics` and `/tfe-overview/theses`.
- The HV stack pattern in the Makefile is reusable: a separate Compose project
  (`tfemngr-hv`), separate ports, an overlay file, and project-scoped volumes.
  A `tfemngr-volume` project can follow the same pattern without touching HV
  or development data.

**Current read-model and frontend volume behaviour**

| Surface | Current request/limit | Current behaviour at realistic volume |
|---|---|---|
| `/overview` | `OVERVIEW_LIMIT = 500` for both topics and theses; API max 500; tabs show API `total` | Filters run client-side over the loaded arrays; no pagination or load-more. The first 320 records fit, but any history or headroom above 500 shows rows truncated while the tab count remains larger. |
| `/committee-defence` | Server-side filters/summary, `limit: 500`, API max 500; no pagination | The service loads all non-cancelled theses, builds context for all of them, then filters/sorts/summarises in Python and slices the result. The 224 peak fits the limit, but work scales with the full thesis table and rows above 500 are hidden while the summary still counts the full filtered set. |
| `/committees` | Runs `limit: 25`, committees `limit: 50`; API max 100; `TitleWithCount` uses API `total` | At 224 peak committees the counter can report 224 while only 50 rows render. Runs also have a fixed first page. Filters are status-only and there is no pagination/load-more control. |
| `/scheduling` | Runs `limit: 50`, appointments `limit: 100`; API max 100; no UI paging | At 224 peak appointments only the first 100 render, silently; the UI does not show the API `total`. The endpoint already supports `state`, `slot_date`, and `room_id` filters, but the page sends only the call id and has no appointment filters. |
| `/topics` catalogue and teacher topics | `useStudentTopics`/`useTopics` default `limit: 100`; API max 100; no pagination | A catalogue with more than 100 open topics silently hides the rest; there is no search/filter or load-more control. |
| `/requests` and home pending queues | `useTopicRequests` default `limit: 100`; API max 100; no pagination | Teacher inbox and home pending-request counts are derived from the first page only; a high-volume owner can silently lose pending requests. |
| `/theses-in-progress`, `/my-defence` | Default `limit: 100`; API max 100; no pagination | Lower risk per persona at the proposed shape, but still a fixed page with no total indicator. |

Existing `Pagination` (`frontend/src/pages/foundation/shared.tsx`) is used by
Directory, Outbox, and reference-data CRUD with a page size of 25. Most list
API responses already include `total`, `limit`, and `offset`, so several
frontend truncations can be fixed without new API contracts. `/overview` needs
server-side filters if it is to page beyond 500; `/committee-defence` already
has server-side filters but should move filtering/slicing into the query if the
volume run shows the in-memory pass is too costly.

**Inventory corrections to settle before generation**

- **Topics, students, and requests cannot all be 320 / 320 / 400–600 as
  written.** A normal thesis originates from an accepted topic. If 320 theses
  exist, at least 320 assigned topics exist; adding open and draft topics makes
  the total larger than 320. Likewise, 320 students all holding theses leaves
  no pre-thesis cohort for open-topic catalogue browsing and pending requests.
  A coherent baseline needs explicit cohorts, for example 320 thesis-bearing
  students plus about 40 pre-thesis students (360 student profiles), 320
  assigned topics plus roughly 140 open and 40 draft/in-approval topics, and
  requests split into accepted (the thesis-producing requests), pending, and
  closed/rejected/withdrawn.
- **Additional-call attempts break a 1:1 thesis-to-attempt count.** An
  additional attempt is a second attempt for a thesis whose ordinary attempt
  was cancelled/expired. If 320 theses each have one ordinary attempt, the
  total is 320 attempts and there are no additional attempts. Including an
  additional-call exception mix requires extra attempts beyond 320 and a
  corresponding predecessor ordinary attempt; the peak call can still contain
  224 ordinary targets.
- Align the peak with the architecture: approximately 224 targets in the
  second term's first call, with the remaining annual theses spread across the
  first term or other calls. A realistic baseline should have an explicit
  state matrix (active/cancelled attempts, committee status, provisional and
  confirmed appointments, pending replacement) rather than only totals.
- Keep **60 teachers**, mixed areas/degrees, about 10% reduced availability and
  a small zero-capacity subset, reusing the deterministic peak shape. Create
  login accounts only for the walk personas (superuser, vice-dean, coordinator,
  clerk, clerk-admin, representative teachers and students); other people can
  be profile-only records so generation does not hash 380 development
  passwords and the directory still shows realistic names.

**Recommended implementation split**

1. **Fixture and verification.** Add a dedicated volume profile with
   deterministic seed/anchor, curated plausible names and varied topic
   titles/abstracts, stable `VOL-*` namespace, and a separate
   `volume-manifest.json` or profile-scoped manifest so it never overwrites the
   HV manifest. Use services for representative end-to-end records and a
   documented fast path for high-volume rows; because plan-amend-003 is
   service-first, a volume bulk-insert exception must be recorded explicitly
   and followed by a strong invariant/count verification pass. Avoid per-row
   audit/outbox noise unless the walk specifically inspects it.
2. **Isolated stack.** Add `tfemngr-volume` with separate port defaults and a
   `deploy/compose.volume.yaml` (or equivalent) plus `volume-up`,
   `volume-fixture`, `volume-verify`, and `volume-down`. Keep it out of
   `make check`, HV, and production defaults; `volume-up` should be the clean
   reset.
3. **Automated baseline.** Capture API latency/query counts for the target read
   endpoints and browser metrics (route load, table render, filtering, drawer
   open, long tasks, memory) against the volume stack. Save a baseline record;
   treat the first run as a diagnostic baseline rather than a hard pass/fail
   gate. Extend query-count coverage to the read models touched by the volume
   test where useful.
4. **Human role walk.** Provide a concise script for teacher, coordinator/
   vice-dean, clerk/clerk-admin, and student, including expected counts,
   searches, filters, and actions to try. Compare findings with the automated
   baseline.
5. **Fix confirmed issues.** Expect pagination/load-more or server-side
   filtering for `/committees`, `/scheduling`, `/overview`, the student
   catalogue, request queues, and any measured backend fan-out. Capture
   baseline timings and table counts before changing these surfaces.

**Decisions accepted — 2026-12-17**

- **Volume:** the architecture baseline **320 theses / 224 peak targets** is
  the default acceptance dataset; a generator scale factor (`1–4`, default 1)
  is available for stress exploration.
- **Exception mix:** the moderate first-version set is included:
  provisional/confirmed/cancelled appointments, issues, pending and rejected
  replacements, late/additional enrolments, DDST/coordinator scope,
  confidentiality states, and reduced/zero availability.
- **First objective:** fixture + verification + automated diagnostic baseline
  first. <mark class="revision">The human role walk is informal and optional,
  not a formal step or gate;</mark> the baseline is diagnostic, not a hard gate.
- **Scope:** one-off local volume tooling increment with repeatable baseline
  artifacts, not a new CI/performance-test programme. The existing
  planner/solver `make test-load` path is unchanged.
- **Bulk insert exception:** accepted and recorded in
  [plan-amend-007](plan-amend-007-volume-fixture.md): the volume profile may
  use direct ORM bulk inserts for high-volume records, with service-built
  reference data, walk personas, and one representative end-to-end thesis path,
  plus a strong read-only verification pass. HV scenarios remain service-first.

**UI truncation remediation options — annotation 2026-12-17.**

This annotation records the solution options for the truncation risks identified
above. It remains part of Observation 6 and does not order an implementation by
itself.

| Option | Assessment |
|---|---|
| **Server-side filtering + server-side pagination or load-more** | **Recommended.** Solves truncation, keeps payload and DOM size bounded, and reuses the existing `limit`/`offset`/`total` contracts and shared `Pagination` component. Requires wiring missing filters and controls. |
| Raise fixed limits or fetch everything | Temporary only for strictly bounded lists; still truncates later, increases payload and render cost, and masks the volume problem. |
| Client-side filtering over the first page | Avoid once a list can exceed its limit; filters and counts become wrong for unloaded rows. |
| Virtualized list | Defer until profiling shows DOM rendering is the bottleneck after server-side paging; adds dependency, responsive-card, grouping, and accessibility complexity. |
| Cursor/keyset pagination | Not needed at 320–500 rows; offset/limit and total counters fit the current APIs. Revisit only for much larger dynamic datasets. |

**Recommended per-surface treatment**

- **Flat operational lists — `/committees`, `/scheduling`, student catalogue:**
  use server-side filters with the shared `Pagination` component and page sizes
  of 25–50 (100 maximum). `/scheduling` should wire the filters the API already
  supports (`state`, `slot_date`, `room_id`); `/committees` should page runs and
  committees and keep the title counter aligned with the API `total`; the
  student catalogue needs server-side search plus pagination or load-more.
- **Continuous oversight tables — `/overview`, `/committee-defence`:** keep the
  continuous table style from the frontend style guide, but replace the hard
  500-row fetch with server-side filters and incremental **Load more** chunks
  (for example 100 rows at a time), showing “Showing X of Y”. `/committee-defence`
  should move filtering/sorting/slicing into the database query if volume
  measurement shows the in-memory pass is costly. `/overview` needs server-side
  thesis filters (search, degree, confidentiality, call/term, visible state) and
  topic filters (degree, confidentiality) before it can page safely.
- **Grouped/incremental lists — teacher request inbox, home queues,
  `/my-theses`, `/my-defence`:** use filtered API requests plus explicit
  **Load more** where preserving topic groups matters. Derive counts and pending
  summaries from API `total` or filtered count queries, never from `items.length`
  of a capped first page. Auto-only infinite scroll is not recommended because
  of keyboard/footer/return-state accessibility issues; an explicit button is
  preferable. `/my-defence` is lower risk per user but must also avoid silent
  truncation.

**Implementation guardrails**

- Keep `limit`/`offset`/`total` contracts; add missing server-side filters rather
  than raising caps as the primary fix.
- Include filters, limit, and offset in React Query keys; reset offset when
  filters change.
- Show real loading, empty, and “Showing X of Y” or page-range states. Never
  render fewer rows than `total` without a visible explanation and way to load
  more.
- On mutations, refetch the current page and clamp the offset if the last row was
  removed.
- Capture the Observation 6 volume baseline before changing these surfaces, then
  fix the confirmed truncation issues in the candidate fix step below.

#### Fix

**UI truncation remediation implemented 2026-12-17.**

- Added server-side filters to the TFE overview reads:
  - `/api/v1/tfe-overview/topics` accepts `degree_code` and `confidentiality`
    (`NOT_CONFIDENTIAL`, `APPROVED`, `PENDING`, `REJECTED`, `WITHDRAWN`), keeps
    search on title/abstract/owner, and returns the available `degrees`.
  - `/api/v1/tfe-overview/theses` accepts `search`, `degree_code`,
    `confidentiality`, `call_kind`, `academic_year_code`, `term_code`, `no_call`,
    and `visible_state`, and returns `degrees`, `calls`, and `has_no_call` filter
    options.
  - `/api/v1/topics` search now includes the owner, accepts `assigned=true|false`
    for the teacher offers/assigned tabs, and returns `status_counts` for exact
    home counters. `/api/v1/topic-requests` accepts `topic_status` and `active`
    filters.
- `/overview` now uses server-side filters with incremental **Load more** pages
  of 100 and shows the loaded/total count; `/committee-defence` uses the same
  incremental load-more pattern and shows loaded/total.
- `/committees` pages runs (25) and committees (50) with the shared
  `Pagination` component, resetting offsets on call/filter changes and keeping
  title counts from API `total`.
- `/scheduling` wires appointment `state`, `slot_date`, and `room_id` filters and
  pages runs (50) and appointments (50), showing page ranges instead of
  silently truncating.
- The student catalogue and teacher topics use server-side search with 25-row
  pagination; teacher topic tabs keep counts from `status_counts`.
- The teacher request inbox sends pending/open filters to the server and uses
  loaded/total **Load more**; home queues derive pending counts and topic counts
  from API totals/status counts; `/my-theses` and `/my-defence` load further
  pages with the shared `LoadMore` control and show loaded/total.
- Added shared `LoadMore` support and English/Catalan count labels. Empty and
  error states distinguish no records from no filter results; filter changes
  reset offsets.

**Volume fixture, isolated stack, and diagnostic baseline implemented 2026-12-17 — plan-amend-007.**

- Added `python -m backend.cli.volume` with `apply`, `status`, `verify`, and
  `accounts`; deterministic seed `20261217`, configurable anchor and scale
  `1–4`, separate `runtime_dir/volume/volume-manifest.json`, and shared dev
  walk password.
- Generated realistic baseline data: 60 teachers, 360 students (320
  thesis-bearing + 40 pre-thesis), 8 external advisors, 500 topics, 432
  requests, 320 inscribed theses, 324 attempts, 324 committees, 4 completed
  committee/scheduling runs, 324 appointments (320 active; 224 peak with 140
  provisional + 84 confirmed), 14 issues, 10 replacements (6 pending), 28
  confidentiality requests, 4 late and 4 additional enrolments, and 6
  availability exclusions.
- Used services for reference data, rooms/slots, walk persona accounts, and
  one representative late-enrolment thesis through inscription, enrolment,
  committee run, scheduling run, and confirmed appointment; used the accepted
  direct-ORM bulk exception for high-volume rows; separated the volume manifest
  from the HV manifest.
- Added `deploy/compose.volume.yaml` and the isolated `tfemngr-volume` stack
  (`volume-up`, `volume-fixture`, `volume-verify`, `volume-status`,
  `volume-accounts`, `volume-baseline`, `volume-down`) on ports 8082/8445/8027.
- Added 85 read-only verification checks for counts, state mix, realistic
  names/titles, account roles/scopes, committee composition and rules,
  appointment scheduling conflicts, replacements, manifest, and the
  representative service path.
- Added a diagnostic baseline harness: `backend.cli.volume_baseline` (HTTP
  latency plus dev-only per-request SQL counts) and Playwright UI baseline
  (`tools/volume/baseline_ui.mjs`); first record is documented in
  [volume-baseline.md](../../operations/volume-baseline.md). The baseline
  read-model query and scaling findings are tracked in
  [bugs-009](bugs-009.md).
- Documented the fixture and human script in
  [volume-fixtures.md](../../operations/volume-fixtures.md), including the
  completed human role-walk design and reusable
  [walk record](../../operations/volume-walk-record.md) template.

The human role walk is <mark class="revision">informal and optional; it is not
a formal step, acceptance prerequisite, or separate bug observation</mark>.
Read-model query-count and scaling work from the baseline belongs to
[bugs-009](bugs-009.md).

Decisions were accepted on 2026-12-17 as recorded above.

#### Verification

UI truncation remediation verified 2026-12-17:

- `make check` — passed. Backend: 341 tests passed, 1 skipped, 5 deselected,
  87.63% coverage. Ruff, formatting, mypy, schema/OpenAPI checks,
  OpenAPI/client drift checks, frontend lint/typecheck, 346 frontend tests, and
  the production build passed.
- `npm --prefix frontend run visual` — 43 passed, 3 skipped at 390 and 1440 px.
- Backend coverage asserts overview topic filters (degree, confidentiality,
  search, filter options), thesis filters (degree, confidentiality, search, no
  call, visible state, options), topic search/assigned/status counts, and
  request topic-status filtering.
- Frontend coverage asserts server-side student catalogue search and pagination,
  committee run/committee pagination with offsets, overview and
  committee-defence load-more appends, request load-more preserving prior rows,
  scheduling appointment filters and page offsets, and existing queued/list
  behaviour.

Volume fixture and diagnostic baseline verified 2026-12-17:

- `make check` — passed. Backend: 346 tests passed, 1 skipped, 5 deselected,
  87.51% coverage; Ruff, formatting, mypy, schema/OpenAPI checks,
  OpenAPI/client drift, frontend lint/typecheck, 346 frontend tests, and the
  production build passed.
- `npm --prefix frontend run visual` — 43 passed, 3 skipped at 390 and 1440 px.
- `make volume-up` — isolated `tfemngr-volume` stack reset, started, and
  fixture applied with default seed/anchor/scale.
- `make volume-verify` — 85/85 checks passed (reference, accounts/scopes,
  realistic content, topic/request/confidentiality counts, attempts, outcomes,
  eligibility, committee rules, reused committees, appointment scheduling
  invariants, issues/replacements, representative path, manifest).
- `make volume-baseline` — generated `build/volume/api-baseline.json` (23
  diagnostic probes; HTTP latency + SQL counts) and
  `build/volume/ui-baseline.json` (9 routes plus load-more/filter/tab/history
  actions); summary recorded in
  [volume-baseline.md](../../operations/volume-baseline.md).
- Volume unit tests cover apply + read-only verification, matching re-run
  idempotency, separate manifest, dry-run counts, scale-2 counts, and
  production guard.

The human role walk is <mark class="revision">optional and informal, not a
formal acceptance prerequisite or separate bug observation.</mark>

#### Follow-ups

- Read-model query-count and read-scaling findings from the diagnostic baseline
  are tracked in [bugs-009](bugs-009.md).
- The human role-walk design and record template are completed in
  [volume-fixtures.md §7](../../operations/volume-fixtures.md#7-human-role-walk-design-and-script);
  <mark class="revision">running the walk is optional and informal, not a formal
  acceptance prerequisite or separate bug observation.</mark>
- Keep the volume stack separate from `tfemngr-hv` and from production data;
  keep the normal `tests/load_scenario.py` / `make test-load` planner-solver
  path unchanged.
- Re-run `make volume-baseline` after fixture or read-model changes and compare
  the diagnostic artifacts; keep it out of the default CI gate unless a
  broader performance-test programme is ordered.

### Observation 7 — Catalan UI terminology needs revision

- **Status:** Solved — items 1–4 and 5b implemented 2026-11-28; item 5a retained as **Incidència** by owner decision.
- **Reported by:** Project owner
- **Surface:** Catalan UI copy across `/topics`, `/theses/{id}`, `/overview`, `/committees`, `/scheduling`, `/my-defence`, reference data, and shared navigation.

#### Original report

> In Catalan locale, some strings of UI must be changed (1) 'àrea/àrees' (of a
> topic/thesis) must be named 'àmbi/àmbits' (2) English 'term' must be translated
> to Catalan UI as 'període acadèmic' (3) Instead of 'servei al tribunal' must
> use 'participació en tribunals' (4) English (time) window must be translated to
> Catalan as 'Període' (ex: Període de matrícula) (5) Catalan 'incidència'
> referred to a committee member that cannot attend the defence act in
> /my-defence (5) 'Execució' (for English run) as Catalan 'tongada.'

#### Assessment

**Confirmed as a copy-only terminology change.** It does not require a schema or
API change; the English UI and the internal identifiers remain as they are.

The report contains two item 5s, so they are recorded here as **5a** and **5b**.

| Item | Current Catalan | Requested Catalan | Current examples |
|---|---|---|---|
| 1 | **Àrea / àrees** | **Àmbit / àmbits** | `tfe.form.mainArea`, `tfe.form.secondaryArea`, `tfe.detail.mainArea`, `tfe.detail.secondaryArea`, `tfe.committees.memberAreas` |
| 2 | **Terme / Semestre** | **Període acadèmic** | `tfe.myThesis.knownTerm`, `p27.myDefence.term`, `reference.term.*`, `reference.field.term`, availability copy |
| 3 | **Servei al tribunal** | **Participació en tribunals** | `nav.committeeService`, `p27.home.staffTitle`, `p27.committees.noCommittees`, `tfe.thesis.backCommitteeService` |
| 4 | **Finestra** (time window) | **Període** | `tfe.myThesis.actionWindowTitle`, `tfe.myThesis.knownEnrolment`, `tfe.myThesis.knownDefenceWindow`, `p27.committees.issueCutoff`, `reference.term.description` |
| 5a | **Incidència** | **Impediment / Impediments** | `/my-defence`: `p27.committees.issue`, `p27.committees.fileIssue`, `p27.committees.fileIssueTitle`, `p27.committees.issueCutoff`; vice-dean queue: `p27.review.*`, `nav.committeeReview`, `tfe.thesis.backCommitteeReview` |
| 5b | **Execució** (run) | **Tongada** | `tfe.committees.runsTitle`, `tfe.committees.runDetailKicker`, `p27.scheduling.runsTitle`, `p27.scheduling.runDetailTitle` |

Decisions and points to settle:

- **Item 1:** the report explicitly scopes “àrea” to a topic/thesis. The
  reference-data catalogue and teacher profiles also use “Àrees de
  coneixement”. Decide whether the reference entity is renamed too or only the
  topic/thesis-facing labels.
- **Item 2:** Catalan currently mixes “Terme” and “Semestre”. Both should become
  “Període acadèmic”; the backend `Term` identifier and the English “Term”
  label stay unchanged.
- **Item 3:** some copy uses the verb “serveixiu” rather than the noun “servei”.
  The whole teacher-facing phrase should become “participeu” / “participació en
  tribunals”, not just the navigation label.
- **Item 4:** “finestra” is also used for a daily time range and an issue-reporting
  period. “Període” is the requested generic translation; check each phrase for
  natural Catalan rather than replacing mechanically.
- **Item 5a:** owner decision superseded the earlier impediment direction:
  keep **Incidència** for the committee-member issue and **Incidències de
  tribunals** for the vice-dean queue. Do not introduce **Impediment**.
  Backend `CommitteeIssue` identifiers stay unchanged.
- **Item 5b:** “Execució” also appears in non-run contexts such as
  `home.runtimeStatus` (“Estat d'execució”) and in the verb “executar la
  substitució”. Only the committee/scheduling run noun should become
  “tongada”; “tongada” is feminine, so articles and adjectives need adjustment
  (“la tongada”, “les tongades”).

The teacher manual added in `docs/manuals/teacher.ca.md` also uses “àrea”,
“servei al tribunal”, and “execució”; it must be aligned if the terminology is
accepted.

#### Applied changes — 2026-11-28

Items 1–4 and 5b are applied. Item 5a remains **Incidència**.

| Term | Applied change |
|---|---|
| **Àmbit / àmbits** | Topic/thesis labels, committee member areas, and replacement reasons now use **Àmbit**: `tfe.form.mainArea`, `secondaryArea`, `tfe.detail.mainArea`, `secondaryArea`, `tfe.committees.memberAreas`, and the committee replacement diagnostics. Reference-data **Àrea de coneixement** and teacher-profile **Àrees de coneixement** remain unchanged pending a separate decision. |
| **Període acadèmic** | All Catalan UI occurrences of **Terme** and **Semestre** are replaced, including `/my-defence`, `/my-theses`, reference-data Terms, call forms, settings, availability, and validation copy. Internal `Term` identifiers and the English UI remain unchanged. |
| **Participació en tribunals** | Navigation, home, committee headings, back links, replacement copy, and the teacher manual now use **Participació en tribunals** or natural verb forms such as **participeu**. The full label is retained; no abbreviation was necessary. |
| **Període** (time window) | Enrolment, defence, issue-reporting, and daily slot windows now use **Període**; **Finestra** is removed from the Catalan catalogs. |
| **Incidència** | Retained unchanged in the application and vice-dean queue. The teacher manual's stray **impediment** sentence is now **incidència**. |
| **Tongada** | Committee and scheduling run nouns now use **Tongada / Tongades**. **Execució** remains for system runtime state and the verb **executar**. |
| **Abbreviations** | **Període complet** is used for the whole-period availability scope. **Participació en tribunals** wraps to two lines in the 218 px rail but remains legible; **Període acadèmic** fits its reference tab on one line. No abbreviation was needed. |

The teacher manual is aligned. The academic terminology guide now records the
accepted UI terms and the reference-data **Àrea de coneixement** exception.

#### Fix

Implemented in the Catalan catalogs under `frontend/src/i18n/messages/ca/`, the
teacher manual, and the academic terminology guide. The English catalog and
backend identifiers are unchanged. `incidència` is retained.

#### Verification

Verified 2026-11-28:

- `npm --prefix frontend run test` — 52 files, 315 tests passed.
- `npm --prefix frontend run lint` — passed.
- `npm --prefix frontend run typecheck` — passed.
- `npm --prefix frontend run build` — passed.
- Catalog audit: no Catalan UI occurrences of **Terme**, **Semestre**,
  **Finestra**, **Servei al tribunal**, or run-context **Execució** remain.
  **Estat d'execució** is retained as a runtime status, not a run noun.
- Temporary Playwright layout pass at 1440×900 and 390×844 on `/my-defence`,
  `/admin/reference`, and `/admin/slots`: no horizontal overflow; the
  **Períodes acadèmics** tab stays on one line; the
  **Participació en tribunals** rail label wraps to two lines but remains
  legible.

The committed visual suite remains English-only; the Catalan layout pass was
run ad hoc.

#### Follow-ups

- Decide separately whether the reference-data and teacher-profile entity
  **Àrea de coneixement** should also become **Àmbit de coneixement**.
- Add a permanent Catalan visual assertion if the suite stops being
  English-only. The one-off layout pass found no blocking wrap.
- Rebuild the Catalan teacher manual PDF and recapture its four screenshots when
  requested; the Markdown source is aligned, but the existing PDF and images
  predate the copy change.

### Observation 8 — `/admin/slots` needs bulk blocking and a more compact pattern form

- **Status:** Solved — implemented 2026-12-16.
- **Reported by:** Project owner
- **Surface:** `/admin/slots`; **Slot pattern** and **Block a room** panels.

#### Original report

> /admin/slots, needs a UI improvement. (1) panel 'Block a room' needs a button
> to block a room for all day, and another to block the room for all the dates.
> (2) in 'slot patten' panel input fields are too long and waste too much space
> for the content. (3) The text 'Saving a replacement deletes the current slots
> and their room blackouts.' should be merged with the panel subtitle.

#### Assessment

**Confirmed.**

1. **Bulk room blocking is missing.** The current **Block a room** form requires
   selecting one defence date and individual slots for one room. There is no
   “all slots on this day” or “all active dates” action. “All dates” is assumed
   to mean all active defence dates of the selected call, not every calendar
   date.
   - The backend accepts one `RoomBlackoutCreate` with a `slot_ids` list capped
     at 200 entries. A call can generate more than 200 slots, so a client-only
     “block all dates” request cannot be implemented reliably within the current
     API contract. It needs a server-side scope/date mode or batched requests.
   - Existing blackouts are skipped visually for the selected day, but the
     create service rejects the whole request if any selected slot is already
     blocked or has a confirmed appointment. The bulk actions need a clear
     policy for partial conflicts.
2. **Slot-pattern inputs are oversized.** The three fields (`Window starts`,
   `Window ends`, `Slot length`) use a two-column `form-grid`; the third field
   occupies a full second row, and the time/number inputs stretch to the full
   column width. A compact three-field row, or constrained widths for time and
   number inputs, would remove the empty space without changing the form logic.
3. **Replacement warning is separated from the subtitle.** `slots.replaceWarning`
   (“Saving a replacement deletes the current slots and their room blackouts.”)
   is rendered as a separate field-help at the top right of the panel heading.
   It belongs in `slots.patternLede`, either as a permanent sentence or as a
   pattern-present variant. Remove the separate heading element after merging.

#### Fix

Implemented 2026-12-16.

- Added `RoomBlackoutScope` (`SLOTS`, `DAY`, `CALL`; `SLOTS` remains the default
  for existing clients) and optional `slot_date` to `RoomBlackoutCreate`.
  `DAY` targets every generated slot on the selected date; `CALL` targets every
  generated slot of the selected call, which is every active defence date.
  Bulk scopes are resolved server-side, so the 200-slot `slot_ids` limit is not
  exposed to **Block all day** or **Block all dates**.
- Bulk conflict policy: `DAY` and `CALL` skip slots that already have a blackout
  for the room and skip slots with a confirmed appointment. Confirmed defences
  are never blacked out. The create response reports `created`,
  `already_blocked`, and `conflicted` counts alongside the created items.
  `SLOTS` keeps the existing strict behaviour and rejects the whole selected-slot
  request on a duplicate or confirmed-appointment conflict.
- Added **Block all day** and **Block all dates** actions to **Block a room**.
  Both require the selected room and a reason and open the shared confirmation
  dialog; **Block all dates** uses the destructive treatment. Bulk results show
  all three counts, with warning emphasis when confirmed-defence slots were
  skipped.
- Changed the slot-pattern fields to the compact `.form-grid-compact` three-field
  desktop row, collapsing to one column on mobile. Merged the replacement
  warning into the **Slot pattern** subtitle and removed the separate heading
  note.
- Updated English and Catalan copy, OpenAPI and the typed client, backend and
  component tests, and visual coverage. Room blackouts remain room+slot based; no
  room-specific slot model or migration was added.

#### Verification

Verified 2026-12-16:

- `make check` — passed. Backend: 341 tests passed, 1 skipped, 5 deselected,
  87.60% coverage. Ruff, formatting, mypy, migration/schema checks,
  OpenAPI/client drift checks, frontend lint/typecheck, 340 frontend tests, and
  the production build passed.
- `npm --prefix frontend run visual` — 43 passed, 3 skipped at 390 and 1440 px.
  Visual coverage asserts the merged subtitle, bulk actions, confirmation dialog,
  and three-column desktop / one-column mobile pattern row.
- Backend coverage asserts bulk `DAY` and `CALL` creation, all-dates scope,
  repeat calls skipping already-blocked slots, confirmed-defence conflicts being
  skipped and counted, validation of scope fields, empty date/call rejection,
  permissions, and preserved strict `SLOTS` conflict behaviour.
- Component coverage asserts day and all-dates confirmation payloads, result
  counts, warning treatment on skipped confirmed defences, and the merged
  subtitle with the compact class.

#### Follow-ups

- None. “All dates” now means every active defence date of the selected call,
  already-blocked and confirmed-defence slots are reported rather than silently
  treated as conflicts, and room blackouts remain room+slot based.

### Observation 9 — Reference tables omit academic-year and term context

- **Status:** Solved — implemented 2026-12-16.
- **Reported by:** Project owner
- **Surface:** `/admin/reference` → **Terms** and **Defence calls** tables.

#### Original report

> (1) /admin/reference > term : table do not shows the corresponding academic
> year of each term; (2) /admin/reference > defence calls : table do not shows
> academic year and term. File in bugs-008

#### Assessment

**Confirmed.** Both tables omit the parent context that the forms already ask for.

- **Terms table:** `termConfig.columns` renders the term code/name, term dates,
  and inscription deadline. It does not render `academic_year_id`. The page
  already loads academic years and builds a `yearCodes` map for the form and
  term options, but the table never uses it.
- **Defence calls table:** `callConfig.columns` renders the call code/name,
  submission deadline, defence period, and issue cutoff. It does not render
  `term_id`, and therefore cannot show the term or its academic year. The page
  already builds `termOptions` with the term code and academic-year code for the
  form, but the table does not use that context.
- The read models expose only IDs: `TermRead.academic_year_id` and
  `DefenceCallRead.term_id`. The parent codes/names are not embedded in those
  list responses.
- The existing option queries load up to 100 academic years and 100 terms.
  That is ample for the current reference volumes, so a frontend mapping is the
  smallest fix. If reference history grows beyond those limits, parent labels
  should be projected by the API instead of relying on option lists.
- The table columns need to remain readable on mobile; a combined
  **Academic year · Term** cell in the calls table may be better than two very
  narrow columns. For terms, a single **Academic year** column is enough.

#### Fix

Implemented 2026-12-16. The calls table uses one combined **Term · Academic
year** column instead of two narrow columns.

- The Terms table adds an **Academic year** column after the term identity. It
  shows the year code as the primary value and the year name as a subtitle from
  the existing academic-year lookup. Missing parents read **Unknown year /
  Curs desconegut**. No raw UUID is rendered.
- The Defence calls table adds one combined **Term · Academic year / Període
  acadèmic · Curs acadèmic** column after the call identity. The term code and
  name are primary; the academic year code and name are the subtitle. Missing
  terms read **Unknown term / Període acadèmic desconegut**; a term with a
  missing year keeps the term and shows the unknown-year fallback.
- Added the localized `reference.unknownTerm` and `reference.call.termYear`
  entries in English and Catalan. Catalan uses **Període acadèmic** and **Curs
  acadèmic**, consistent with observation 7.
- Reused the page's 100-record academic-year and term option lookups; no API or
  schema change was needed.

#### Verification

Verified 2026-12-16:

- `make check` — passed. Backend: 339 tests passed, 1 skipped, 5 deselected,
  87.64% coverage. Ruff, formatting, mypy, schema/OpenAPI checks, frontend
  lint/typecheck, 336 frontend tests, and the production build passed.
- `npm --prefix frontend run visual` — 43 passed, 3 skipped at 390 and 1440 px.
  New coverage asserts the academic-year and term context on the Terms and
  Defence calls tables and captures both widths without overflow.
- Component coverage asserts both tables, localized missing-parent fallbacks,
  and that raw parent IDs are not rendered.
- Date-sensitive test isolation fixed during verification so the suite remains
  stable as the wall clock moves: `ThesisService` exposes `_today()`, patched in
  the scheduling tests; eligibility and enrolment setup records a fixed
  inscription timestamp; and fixture scenario tests pin the committee clock to
  their anchor date.

#### Follow-ups

- If the parent option lists are ever paginated, move the parent labels into the
  list read models rather than doing client lookups.
- The Catalan labels already follow observation 7 (`Període acadèmic`, `Curs
  acadèmic`).

### Observation 10 — Font stacks prioritise free faces and ela geminada

- **Status:** Solved — CSS-only option B implemented 2026-11-28.
- **Reported by:** Project owner
- **Surface:** Global frontend typography: `frontend/src/styles/tokens.css`, inline monospace rules, the style guide, and the visual reference.

#### Original report

> Css cascade list of fonts define mostly privative fonts usual in Apple. I would
> add in a priority place some equivalent free fonts that addionally work on
> Linux machines and Samsung phones. Assess

> And a last consideration: how render fonts of these stacks 'ela geminada'? It
> is a delicate Catalan trigraph that not all fonts render as expected. Remember
> that aspect of el-middle dot-el must be close to el-el with a 0-width middle
> dot inserted between els.

#### Assessment

**Confirmed.** The old stacks were platform-biased and did not deliver the
advertised `Inter` face:

- `--sans` named `Inter` first but shipped no font file. Linux normally fell
  through to `system-ui`, Cantarell, or DejaVu Sans.
- `--serif` named Iowan Old Style and Palatino Linotype first. Linux Chromium
  resolved the remainder to Tinos, which renders `l·l` with a full-width dot.
  Firefox may resolve Palatino Linotype to P052, which is also full-width.
- `--mono` had no Android/Samsung-specific fallback. Three component rules used
  a separate `ui-monospace, SFMono-Regular, Menlo, monospace` stack.
- The SamsungOne 600/800 webfont published by Samsung Internet has a Catalan
  language system but still renders `0.88–0.89` of a dot at semibold/bold.

Measured `l·l` extra advance as a fraction of the normal dot advance, at
100 px. `0.00` is the requested zero-width dot:

| Face | 400 | 600 | 700 | 800 |
|---|---:|---:|---:|---:|
| Public Sans | 0.00 | 0.00 | 0.00 | 0.00 |
| Noto Sans | 0.04 | 0.18 | 0.25 | 0.31 |
| Inter | 0.41 | 0.50 | 0.55 | 0.60 |
| Source Serif 4 | −0.08 | 0.00 | 0.08 | 0.08 |
| Noto Serif | 0.24 | 0.32 | 0.41 | 0.45 |
| Noto Sans Mono | 0.00 | 0.00 | 0.00 | 0.00 |
| Georgia / P052 / Tinos | 1.00 | — | 1.00 | — |
| Roboto / DejaVu Sans / Liberation Sans | 1.00 | — | — | — |
| SamsungOne 600/800 webfont | — | 0.88 | — | 0.89 |

Public Sans is the best measured sans and Source Serif 4 the best serif, but
neither is normally installed on Linux or Samsung. The applied CSS-only stacks
therefore use the widely available Noto faces first and keep the stronger faces
as optional installed fallbacks. The full method, per-weight tables, proxy
caveats, and the deferred bundled option are in
[Font stacks and ela geminada](../../guides/font-stacks.md).

#### Fix

Implemented option B:

- `--sans`: `-apple-system`, `BlinkMacSystemFont`, **Noto Sans**, `Inter`,
  `Segoe UI`, `system-ui`, `Roboto`, `DejaVu Sans`, `Liberation Sans`, `Arial`,
  `sans-serif`.
- `--serif`: `Iowan Old Style`, **Source Serif 4**, **Noto Serif**,
  `Palatino Linotype`, `Palatino`, `Book Antiqua`, `Georgia`, `DejaVu Serif`,
  `Liberation Serif`, `serif`.
- `--mono`: `SFMono-Regular`, **Noto Sans Mono**, `Consolas`,
  `Cascadia Mono`, `Roboto Mono`, `DejaVu Sans Mono`, `Liberation Mono`,
  `Menlo`, `monospace`.
- Replaced the three inline `ui-monospace, SFMono-Regular, Menlo, monospace`
  declarations in `components.css` with `var(--mono)`.
- Updated the style guide, the visual reference, and the new font-stack record.

Apple and Windows keep their native faces because Noto is normally absent.
Linux gets Noto instead of Tinos, P052, or DejaVu. The result is not guaranteed
on a Samsung device without Noto; the bundled option in the font-stack record
is the deferred path to that guarantee.

#### Verification

Verified 2026-11-28:

- `npm run test` — 51 test files, 310 tests passed.
- `npm run lint` — passed.
- `npm run typecheck` — passed.
- `npm run build` — passed.
- `npm run visual` — 37 passed, 3 skipped at 390 and 1440 px, with no
  horizontal overflow.
- `frontend/src/styles.test.ts` now guards the Noto-before-platform order and
  the `var(--mono)` consolidation.

The visual suite still forces the English locale; the Catalan `locl` path was
verified in the temporary font harness, not in the committed visual suite.

#### Follow-ups

- Test the applied stacks on a real Samsung device. If it falls back to
  SamsungOne or Roboto with a wide dot, decide whether to implement the bundled
  option A.
- Test actual Segoe UI, Palatino Linotype, Iowan Old Style, SFMono, and Consolas
  on native Windows/macOS devices.
- Add a Catalan-specific visual check; the existing visual suite forces the
  English locale.
- Review the existing `-0.035em` heading tracking with the new zero-width-dot
  faces. If the dot becomes too tight at 800, retune the tracking rather than
  adding per-word CSS.
- Catalan content rendered under `lang="en"` needs `lang="ca"` on the run or it
  loses the tight `locl` form.

### Observation 11 — Title counters drift to the right margin

- **Status:** Solved — implemented 2026-11-28.
- **Reported by:** Project owner
- **Surface:** Panel headings, rail rows, and Outbox totals across the application, including `/committees` for clerk administrators.

#### Original report

> In several UI surfaces, counter appear in the right margin. General policy must
> be to put them (when exist) next to the corresponding titles. This is a
> recurrent bug when new surfaces are implemented. Detect where this bug is
> present; solve it; do what is needed to avoid repeating the bug in the future.

> Said solved, but /committees for clerkadmin still suffers the bug. Did you scan
> all the surfaces to catch all places where the bug emerges?

#### Assessment

**Confirmed.** The recurring pattern had two causes:

- `.panel-heading` uses `justify-content: space-between`, so a `CountChip` placed
  as a direct child of the heading was pushed to the right margin.
- `.nav-count` used `margin-left: auto`, so rail counters sat at the far right of
  the navigation row instead of after their labels.

The complete affected inventory was:

| Surface | Counter |
|---|---|
| `/committees` → **Committee runs** | `CountChip` |
| `/committees` → **Committees** | `CountChip` — the second clerk-admin instance |
| `/registrar/imports` → **Import batches** | `CountChip` |
| `/my-defence` → **Approved availability exclusions** | `CountChip` |
| `/outbox` → **Events** | “N total” `status-badge` |
| Rail → **Request inbox** | `nav-count` |
| Rail → **Committee service** | `nav-count` |
| Rail → **Committee issues** | `nav-count` |
| Rail → **Committee replacements** | `nav-count` |

The following already followed the desired title-adjacent pattern and were used
as references: Home pending actions, TFE overview and teacher-topic tabs,
My-theses progress groups, request topic groups, slots blackout groups, and
counts embedded in Directory/reference-data headings.

Counts in table cells, run/committee detail facts, page-range badges, page-size
badges, and status badges are not title counters and were left in place. The
general rule is recorded in the
[frontend style guide](../../guides/frontend-style-guide.md#status-and-metadata).

#### Fix

- Added the shared `TitleWithCount` component and `.title-with-count` layout.
  Panel titles now render the count in the same line as the `h2`.
- Applied it to both `/committees` panels, Import batches, and availability
  exclusions.
- Converted the Outbox total from a status badge to a `CountChip` beside
  **Events**.
- Removed `margin-left: auto` from `.nav-count`; rail counts now follow their
  labels. The compact 88px icon rail keeps the corner badge as the documented
  exception; the mobile text-row override places it after the label.
- Added the `.panel-heading > .count-chip` safety rule so a future direct use
  cannot drift horizontally.
- Added a visual-suite invariant that fails when a panel count is a direct child
  of `.panel-heading`, or when a full-rail count is more than 24 px from its
  label.

#### Verification

Verified 2026-11-28:

- `npm run test` — 52 test files, 314 tests passed.
- `npm run lint` — passed.
- `npm run typecheck` — passed.
- `npm run build` — passed.
- `npm run visual` — 37 passed, 3 skipped at 390 and 1440 px; the new counter
  invariant passed on every captured page.
- Component coverage: `TitleWithCount.test.tsx`, `styles.test.ts`, the
  Committees clerk-admin test, My defence availability, Registrar imports,
  Outbox, and the rail counter test in `Shell.test.tsx`.

#### Follow-ups

- Review new panel headings and rail items against the style-guide rule before
  merging. Use `TitleWithCount` rather than a direct `CountChip` sibling.
- The compact icon rail is the only deliberate corner-badge exception; revisit
  it only if the stacked label can accommodate an inline count without
  crowding.
- Page ranges and page sizes remain controls metadata, not title counters.

### Observation 12 — Past defence slots remain selectable and accepted

- **Status:** Solved — implemented 2026-11-28.
- **Reported by:** Project owner
- **Surface:** `/scheduling` appointment move/reschedule target picker and API; scheduling-run snapshots; appointment and run confirmation.

#### Original report

> Is it sure that when changing an appointment it cannot be reprogrammed to a past
> data? Are past dates filtered from picker?

#### Assessment

**Confirmed.** A past slot could be selected and accepted:

- `list_target_slots()` skipped the current appointment’s slot but did not
  compare the slot date with today.
- `move_appointment()` and `reschedule_appointment()` only checked that the
  target slot existed and belonged to the same call.
- The frontend rendered every slot returned by the API in its `<select>`.
- Slot patterns generated slots for the whole call period and did not remove
  dates after they passed.
- Scheduling runs loaded all call slots, and individual/run confirmation did not
  reject a past appointment.
- The existing `is_past` flag in the committee-service read was display-only.

A direct API call could therefore bypass the picker and move or reschedule into a
past slot. Same-day slots whose start time had already passed were also
accepted.

#### Fix

- Added the configured school timezone to `SchedulingService` and a single
  `_is_past_slot()` check based on the slot start in that timezone.
- The candidate target-slot response now omits past slots.
- Move and reschedule reject a direct past-slot request with
  `APPOINTMENT_CONSTRAINT_VIOLATED` and field rule `SLOT_PAST`.
- Individual and bulk confirmation reject an appointment whose slot has passed
  with `APPOINTMENT_STALE` and field rule `SLOT_PAST`.
- Scheduling snapshots exclude past slots; the executor preserves the snapshot
  time so the frozen fingerprint remains stable.
- The worker, API bootstrap, and CLI fixture context pass the configured
  timezone.
- The picker help text now says that only future slots are shown, and the SPA
  renders a specific “that slot has already started” message for `SLOT_PAST`.

#### Verification

Verified 2026-11-28:

- `make check` — passed; backend 325 tests passed, 1 skipped, 5 deselected,
  87.61% coverage; schema/OpenAPI checks, frontend lint/typecheck, 315 tests,
  and the production build passed.
- `npm --prefix frontend run visual` — 37 passed, 3 skipped at 390 and 1440 px.
- Backend coverage includes target-slot exclusion, direct move/reschedule
  rejection, individual and bulk confirmation rejection, and scheduling-run slot
  exclusion. The scheduling tests use a fixed evaluation instant so the
  fixed-date fixture remains stable.

#### Follow-ups

- The same rule should be used by any future scheduling surface that selects a
  slot.
- Keep the school timezone configured once; do not compare against the browser
  clock or a UTC date.
- If a past appointment is already confirmed, it remains historical; users can
  cancel or move it to a future slot according to its state.

### Observation 13 — Terminology deviations from the central register

- **Status:** Solved — implemented 2026-12-16.
- **Reported by:** Project owner
- **Surface:** Catalan and English UI copy, shared status labels, and documentation; `/`, `/admin/reference`, `/my-defence`, `/committee-review`, `/admin/people`, `/theses/{id}`, and the central terminology register.

#### Original report

> file in bugs-008 to solve deviations in terminilogy as stated in
> @docs/guides/terminology.md

#### Assessment

**Confirmed.** The central register records six known deviations in
`docs/guides/terminology.md` §8. Five need a change or an explicit decision; the
profile filter entry is a deliberate internal identifier and needs no UI change.

| # | Deviation | Current | Required or decision | Surface |
|---|---|---|---|---|
| 1 | Vice-dean | `home.scope.VICEDEAN` says **Vicerectorat**. | Confirm whether the role is a vice-dean or a vice-rector. If vice-dean, use **Vicedegà** and align the role labels. | Home role scope |
| 2 | Committee | `reference.call.consecutiveServiceHelp` and `people.policy.lede` say **comissió**. | Use **tribunal**. | Reference call help, people policy |
| 3 | Approved for defence | `status.APPROVED_FOR_DEFENCE` says **Aprovat per a la defensa**. | Use **Aprovat per a defensa**, matching the visible-state label. | Shared status label |
| 4 | Committee participation | English UI says **Committee service** in `nav.committeeService`, `p27.home.staffTitle`, and related back links. | Decide whether to align English to **Committee participation** or retain **Committee service** in English. Catalan is already **Participació en tribunals**. | Teacher navigation, home, back links |
| 5 | Unrecorded evaluation | No Catalan UI label is adopted; **Sense valor registrat** is proposed. | Confirm the Catalan label in the evaluation-results guide. There is no current UI string to change. | Evaluation guide and future result UI |
| 6 | Profile filter | API query is `relationship`; UI is **Profile / Perfil**. | No change. Keep `relationship` as the internal API query and do not expose it as a label. | `/admin/people` |

The deviations are copy and decision issues, not schema or API changes. The
internal identifiers in the register remain unchanged.

**Owner decisions — 2026-12-16.**

- `VICEDEAN` is a vice-dean; Catalan uses **Vicedegà**, including the MFA policy
  copy that said **el vicerectorat**.
- Catalan committee copy uses **tribunal** everywhere; **comissió** is replaced.
- **Approved for defence** is **Autoritzat per a defensa** everywhere, including
  the negative **No autoritzat per a defensa** and process/help copy.
- English teacher-facing copy aligns to **Committee participation**; internal
  keys and API identifiers remain unchanged.
- Unrecorded evaluation uses **Pendent d'avaluar** in the evaluation-results
  guide and terminology register.
- The profile filter keeps the internal API query `relationship`; no UI change.

#### Fix

Implemented 2026-12-16:

- Catalan UI copy now uses **Vicedegà** in `home.scope.VICEDEAN` and in
  `adminUsers.mfaPolicyHelp`, and **tribunal** in
  `reference.call.consecutiveServiceHelp` and `people.policy.lede`.
- Replaced the approved-for-defence wording everywhere in Catalan UI and
  documentation: **Autoritzat per a defensa** for the status, visible state,
  progress group, process stage, and thesis note; **No autoritzat per a
  defensa** for the failed process stage and related notes.
- Aligned English teacher-facing copy to **Committee participation** across the
  rail, home card and actions, back link, empty/loading/issue copy, and the
  approved-for-defence note. Internal keys such as `nav.committeeService` and
  API identifiers remain unchanged.
- Updated `docs/guides/terminology.md` to accept **Vicedegà**, **tribunal**,
  **Autoritzat per a defensa**, **No autoritzat per a defensa**, **Committee
  participation**, and **Pendent d'avaluar**, and removed the resolved §8
  deviations.
- Updated `docs/guides/evaluation-results.md` with **Pendent d'avaluar** as the
  Catalan label for an unrecorded evaluation.
- Updated `docs/manuals/teacher.ca.md` to **Autoritzat per a defensa** and
  aligned its revision marks.
- Updated the affected frontend tests and visual test title.

#### Verification

Verified 2026-12-16:

- `npm --prefix frontend run test` — 53 files, 337 tests passed.
- `npm --prefix frontend run lint` — passed.
- `npm --prefix frontend run typecheck` — passed.
- `npm --prefix frontend run build` — passed.
- `npm --prefix frontend run visual` — 43 passed, 3 skipped at 390 and 1440 px.
- New translation coverage asserts the Catalan **Vicedegà**, **tribunal**,
  **Autoritzat per a defensa**, and **No autoritzat per a defensa** copy, plus
  the English **Committee participation** copy, and guards against reintroducing
  the retired labels.
- **Pendent d'avaluar** is recorded in `docs/guides/evaluation-results.md` and
  `docs/guides/terminology.md`.
- Backend code and API contracts are unchanged; no migration or OpenAPI change
  was needed.

#### Follow-ups

- Keep the profile API query `relationship`; it is an internal identifier.
- Keep internal `Committee` and `VICEDEAN` identifiers unchanged; only
  user-facing Catalan and English copy changed.
- Do not introduce **Impediment** for **Incidència**.
- Historical design artifacts that predate this decision remain unchanged.

### Observation 14 — TFE overview shows raw status and lacks a visible-state filter

- **Status:** Solved — implemented 2026-11-29; filter coverage and Catalan labels corrected 2026-11-29.
- **Reported by:** Project owner
- **Surface:** `/overview`, Theses tab state column and filter row.

#### Original report

> in /overview table, state column value should be visible state (heading
> 'state' is fine, only values must be changed). Additionally, filter fields
> 'degree' and 'confidentiality' should be reduced in width, a new filter on
> state added.

#### Assessment

**Confirmed.** The Theses tab rendered `ThesisOverviewRead.status`, the
persisted workflow status, instead of the shared teacher-facing
`visible_state`. The overview read already returns `visible_state`, and My
theses uses the same field and labels. A row could therefore read **Awaiting
Registrar's Office** in the overview while the same thesis read **Awaiting
inscription** elsewhere.

The filter row offered degree and confidentiality only. Both selects used
flexible widths that let them grow as much as the search field, and there was
no way to narrow the theses by visible state.

#### Fix

- The Theses tab **Status** column now renders `visible_state` through
  `StatusText` and the shared `VISIBLE_STATE_KEYS` labels. The heading is
  unchanged.
- Added a **Status** filter to the Theses tab with the eight visible states and
  an **All statuses** option. It filters client-side together with the existing
  degree and confidentiality filters.
- The confidentiality filter now includes **Not confidential**, so every value
  shown in the column can be selected: not confidential, confidential, pending,
  rejected, and withdrawn.
- The Catalan all-options are shortened to **Totes** for degree and **Tots els
  estats** for confidentiality so they fit the compact selects.
- The Topics tab keeps degree and confidentiality only; topics have no visible
  state.
- The degree and confidentiality selects now use compact fixed bases, and the
  search field takes the remaining width. Below 760 px the filter row remains
  one column.
- No API, schema, or backend change: `ThesisOverviewRead.visible_state` already
  carries the value.

#### Verification

Verified 2026-11-29:

- `make check` — passed; backend 325 tests passed, 1 skipped, 5 deselected,
  87.65% coverage; schema/OpenAPI checks, frontend lint/typecheck, 318 tests,
  and the production build passed.
- `npm --prefix frontend run visual` — 39 passed, 3 skipped at 390 and 1440 px.
- The Catalan filter row was checked at 1440 px: **Totes** and **Tots els
  estats** fit the compact selects without clipping.
- New coverage asserts that the Theses tab renders the localized visible-state
  value, that the Status filter narrows the table by visible state, and that the
  confidentiality filter can select **Not confidential**.
- The backend fixture suite now freezes the `eligibility-review` calendar to its
  fixture anchor, so the later-term guidance check no longer depends on the
  wall-clock date.

#### Follow-ups

- The overview filters remain client-side over the first 500 records. If the
  realistic-volume work introduces pagination or a larger limit, revisit
  server-side state filtering together with the other overview filters.

### Observation 15 — Overview theses need term context and a call/term filter

- **Status:** Solved — implemented 2026-11-29.
- **Reported by:** Project owner
- **Surface:** `/overview`, Theses tab call column and filter row.

#### Original report

> In /overview > thesis table, there can coexist distinct theses enroled in
> distinct terms. Thus it is important to add the term to each row. Given the
> small space, I suggest to put it between parenthesis followin the call. Call
> values can be abbreviated to make them shorter. Additionally some headings
> maybe can be also abbreviated if longer than longest value.

> Agree with recommendations. Additionally, shorten the filter boxes 'degree',
> 'confidentiality' and 'status' and add a new box to filter by call+term+year.

#### Assessment

**Confirmed.** The overview call column showed only `call_kind`, and the read
model did not expose the attempt's term or academic year. A term code is unique
only within an academic year, so the academic year is needed as context for
cross-year records.

The existing call column is 9% wide at desktop and 10% at the 1200 px
breakpoint. `Additional (T1)` would truncate there, while `Add. (T1)` fits. A
fixed table layout means abbreviating headings does not create width; only the
column percentages do. The headings shorter than their longest value do not
need abbreviation.

#### Fix

- `ThesisOverviewRead` now exposes `term_code`, `term_name`, and
  `academic_year_code`.
- `_overview_context` loads the displayed call's term and academic year in
  batched queries, so the term follows the same call used for `call_kind`.
- The overview call cell shows **Ord. (T1)** or **Add. (T1)**; the tooltip
  carries the full call, academic year, term code, and term name.
- Below 980 px, the compact call/term line appears under the thesis title
  because the call column is hidden.
- Added a **Call and term** filter whose options combine call, term, and
  academic year. It includes **No call** when any loaded thesis has no attempt
  and remains client-side with the other overview filters.
- Shortened the degree, confidentiality, and status filter widths. Search takes
  the remaining space. The English confidentiality all-option is now **All
  states**; Catalan keeps **Tots els estats**.
- No heading was abbreviated: with the fixed table layout, heading text does
  not determine column width, and only **Advisor/Tutor** was longer than its
  displayed short names.

#### Verification

Verified 2026-11-29:

- `make check` — passed; backend 325 tests passed, 1 skipped, 5 deselected,
  87.66% coverage; schema/OpenAPI checks, frontend lint/typecheck, 319 tests,
  and the production build passed.
- `npm --prefix frontend run visual` — 39 passed, 3 skipped at 390 and 1440 px.
- Backend coverage asserts `term_code`, `term_name`, and `academic_year_code` on
  the overview read.
- Frontend coverage asserts the `Ord. (T1)`/`Add. (T2)` cells and filtering by
  the combined call, term, and academic-year option.
- The Catalan filter row was checked at 1440 px: **Totes**, **Tots els estats**,
  and **Convocatòria i període** fit the compact controls without clipping.

#### Follow-ups

- The overview filters remain client-side over the first 500 records. If
  pagination or a larger limit arrives, revisit server-side call/term filtering
  together with the other overview filters.
- If term codes are reused across academic years in a way that makes the
  visible `T1` ambiguous, consider surfacing the academic year in the cell
  rather than only the tooltip.

### Observation 16 — Registrar eligibility and term-enrolment rules are not modelled

- **Status:** Implemented — standing eligibility, correction windows, privileged manual enrolment, and uninscription implemented 2026-11-30; Q-013 lifecycle work deferred.
- **Reported by:** Project owner
- **Surface:** Registrar actions, eligibility and enrolment commands, `EligibilityDecision`, `ThesisAttempt`, term calendar, eligibility/enrolment CSV contracts, thesis detail.
- **Related:** [Observation 4](#observation-4--registrar-actions-need-matching-bulk-and-singular-clerk-paths) (transport and corrections), [Observation 5](#observation-5--academic-state-needs-an-explicit-policy-and-consequence-model) (academic state), [plan.md](plan.md) §2.7–§2.8, [architecture.md](../../architecture.md) §8.2–§8.6, [Registrar actions panel](../../../frontend/src/pages/tfe/RegistrarActionsPanel.tsx).

#### Original report

> Not sure if these rules are considered when designing clerk's individual/correction registrar operations.
>
> (a) A thesis declared as inscribed, is inscribed forever unless some error has
> been made (by humans) and needs to be “uninscribed”.
>
> (b) A student declared eligible for enrolment is eligible for enrolment at any
> future term, it is not eligible for a particular term.
>
> (c) A student enrolled in a term ends defending the thesis in this term or
> fails and must begin again; thus, a student enrolled in a term cannot be
> simultaneously enrolled in another term.
>
> (d) The concept of “term enrolment” is confusing: a student enrols in a term
> by first enrolling in the ordinary call of this term, and if the thesis is not
> approved for defence in the first call, the student has the opportunity to
> enrol within the same term in the additional call.

Clarification of (b):

> Once a student with an agreed thesis is declared eligible for enrolment, the
> student owns the right to enrol in any term first call that opens after being
> declared eligible. Most students will enrol at the first opportunity, but some
> can decide to enrol in the following term or a future one.

Correction:

> Inscribed is the gate.

Ordinary-enrolment boundary:

> Enrolment confirmation for an ordinary call should require a decision
> effective before the call closes, to give more freedom for exceptions.

Privileged correction:

> Reconciliation could exist only as a privileged correction. If a clerk
> manually declares an enrolment for a student, it can be understood that the
> eligibility status is granted at the same time.

#### Assessment

**Confirmed.** Observation 4 solved the registrar transport asymmetry; this
observation addresses the domain rules behind those individual and correction
actions.

| Rule | Finding |
|---|---|
| Inscription permanence | Normal flow respects it: only a Registrar's Office confirmation sets `INSCRIBED`, and later steps do not unset it. There is no explicit uninscription correction for human error. |
| Standing eligibility | Not modelled. `EligibilityDecision` requires `term_id`; individual recording requires an active term; corrections only supersede within the same thesis and term; the CSV requires `term_code`; candidate runs are term-scoped. Only the student-calendar read looks across terms. |
| One active term enrolment per student | Not enforced across terms. The partial unique index covers one active attempt per thesis and term; the service check is also thesis/term-scoped. `ThesisAttemptStatus.EXPIRED` exists, but no production transition was found that sets it; `ThesisTermOutcome` is created as `PENDING` and has no closure path. |
| Term-enrolment concept | Ordinary and additional calls are separate attempts with the correct sequencing, but there is no student–thesis–term parent record. Corrections target the call attempt, which makes term-level rules and audit harder to express. |

The specific conflict in eligibility is that writes and corrections are
term-scoped while the read model already treats the latest non-superseded
decision as a standing decision across terms. Candidate eligibility for a term
is a legitimate term-specific projection; official eligibility is not.

#### Agreed direction for eligibility

These decisions are agreed but not implemented:

- Eligibility is a standing right attached to the inscribed thesis/student.
- Inscription is the gate.
- The right applies to any ordinary call whose close is at or after the
  decision time, including a call already open when the decision is recorded.
- The student may skip terms; the right remains until corrected or the thesis
  closes.
- Additional call creates no new eligibility right.
- Normal ordinary enrolment requires a current positive standing decision and
  no active term enrolment.
- Bulk CSV and ordinary confirmation reject missing eligibility.
- Reconciliation is a privileged correction only.
- The eligibility decision carries no `term_id`, not even as audit context.
  History comes from `decided_at`, the registrar event, and the audit record.
- No role beyond `CLERK_ADMIN` and `SUPERUSER` receives eligibility or
  correction powers.

##### Candidate pool

- The candidate unit is a **thesis**; each thesis has a single student.
- The pool is a standing worklist of inscribed theses that are not currently
  declared eligible.
- A thesis leaves the pool when it receives a positive standing eligibility
  decision; it remains eligible for future ordinary calls until the decision is
  corrected or the thesis closes.
- Every other thesis remains in the pool. That includes theses with no decision
  and theses whose current decision is negative; a negative decision must be
  corrected or superseded for the thesis to leave.
- The pool is expected to drain over time as all remaining candidates are
  eventually declared eligible.
- It is not a per-term official eligibility list and does not require yearly
  re-declaration.
- Term and call context may filter an operational export, but it does not define
  the candidate condition.
- A term-specific candidate run may remain as a planning snapshot, but it is not
  the source of official eligibility.

##### Privileged manual ordinary enrolment

- Allowed for `CLERK_ADMIN`; `SUPERUSER` retains it through its global
  permission.
- Explicit, singular correction with a mandatory reason and audit.
- Creates or supersedes the standing eligibility decision in the same
  transaction as the enrolment.
- If a negative decision exists, the clerk must explicitly confirm “grant
  eligibility and supersede the negative decision”.
- The implied eligibility is dated at the manual action time.
- No duplicate standard eligibility email; record a correction notice instead.
- Still blocked by an active term enrolment elsewhere.

#### Agreed invariants

- At most one active term enrolment per student across all terms must be
  enforced by the service layer and by a database constraint where practical.
  The privileged manual enrolment path must enforce the same invariant.
- The policy is settled, but closure, expiry, result transitions, and the
  global invariant are Phase 3 work tracked as
  [Q-013](detail-register.md#1-open-items). Phase 2 must not add a partial
  timer or enforcement path.
- Phase 3 adopts a `TermEnrolment` aggregate as the explicit
  student–thesis–term entity. `ThesisAttempt` becomes a call-level child; the
  change requires reassessing `ThesisTermOutcome`, eligibility consumption,
  term calendar/overview reads, registrar actions/corrections, audit, and tests.
- Inscription and eligibility corrections remain decision-gate corrections.
  Enrolment removal/replacement is a lifecycle correction owned by Q-013, not a
  generic attempt cancellation: it needs a reason, version, permission, audit,
  no automatic cascade, and its own dependency window.
- An attempt occupies the term while it is `ENROLLED`, `UNDER_REVIEW`, or
  `APPROVED_FOR_DEFENCE`, and while `DEFENDED` until the result is
  consolidated.
- A consolidated pass closes the attempt and moves the thesis to `COMPLETED`.
  When the pass is consolidated at the defence, the attempt ends there.
- A consolidated fail or `NP` closes the attempt and the thesis; the student must
  begin a new procedure.
- A missed submission deadline moves the attempt to `EXPIRED`.
- `CLOSED`, `EXPIRED`, and `CANCELLED` attempts do not block a new term
  enrolment.
- Closure of the attempt is the release of the term-enrolment slot; the global
  invariant counts only attempts that still occupy the term.

#### Open design

- `TermEnrolment` aggregate design, attempt closure/expiry, result transitions,
  global active-enrolment enforcement, and enrolment removal/replacement are
  tracked in [Q-013](detail-register.md#1-open-items).

#### Fix — implemented 2026-11-30

- Migration `0037_standing_eligibility` removes `term_id` from
  `EligibilityDecision`, migrates existing current decisions to a single
  standing decision per thesis, and keeps the decision history.
- `eligibility-v2` replaces `eligibility-v1`. It removes `term_code`; official
  eligibility is standing and no longer requires a term.
- The candidate pool is a standing list of inscribed theses without a current
  standing decision. Term and call context remain optional operational filters.
- Normal ordinary enrolment now requires a current positive standing decision
  effective before the call closes. Bulk CSV cannot bypass the gate.
- Privileged manual ordinary enrolment is available to `CLERK_ADMIN` and
  `SUPERUSER` through `ENROLMENT_CORRECTION`. It creates or supersedes the
  standing decision atomically with the enrolment, requires a correction
  reason, records the implied decision as student-visible, and sends no
  duplicate eligibility email.
- Added `GET /eligibility` for the standing decision list and the correction
  permission flags to the Registrar actions read.
- The reconciliation path is no longer automatic: missing eligibility is a
  conflict on the normal path and a privileged correction only.
- Added administrator-only `ELIGIBILITY_CORRECTION` and
  `INSCRIPTION_CORRECTION` permissions. `CLERK_PLAIN` keeps initial eligibility
  recording but cannot correct a decision or uninscribe.
- Eligibility recording and correction are blocked once any attempt exists.
- Added the audited uninscription correction at
  `POST /registrar/theses/{id}/uninscription`. It blocks if eligibility,
  enrolment, committee, or appointment exists; returns the thesis to
  `PENDING_REGISTRAR_INSCRIPTION`; appends a
  `THESIS_INSCRIPTION_CORRECTED` event; opens a new pending inscription task;
  and notifies the thesis recipients.
- Migration `0038_inscription_correction_event` extends the registrar event
  check constraint.
- Q-013 still owns attempt closure, expiry, result transitions, the global
  one-active-term-enrolment invariant, and enrolment removal/replacement.

#### Verification

Implemented 2026-11-30:

- Full backend suite passed with `make check`; migration upgrade/downgrade and
  schema check passed.
- Frontend typecheck, lint, full Vitest suite, OpenAPI/client drift, and the
  production build passed.
- Added coverage for missing-eligibility rejection, privileged grant, standing
  decision correction, candidate pool, CSV v2, the Registrar actions UI,
  correction windows, and uninscription task/event creation.
- `make check` passed; full backend suite passed (1 skipped), frontend 334
  tests passed, and migration `0038` upgrade/downgrade passed.
- CI `46524647908` passed Backend, Frontend, PostgreSQL, and Containers;
  secret scan `46524648093` passed.
- CI `46515576085` passed Backend, Frontend, PostgreSQL, and Containers;
  secret scan `46515575838` passed.

#### Follow-ups

- Link the eventual implementation to Observations 4 and 5.
- Keep bulk eligibility/enrolment as first-consignation transport; privileged
  corrections remain singular.
- Preserve the current term-scoped candidate projection until it is renamed or
  replaced.
- Phase 3 hand-off: [Q-013](detail-register.md#1-open-items) owns attempt
  closure, expiry, result transitions, and the global active-enrolment
  invariant.

When adding another observation, use this structure:

### Observation N — Short title

- **Status:** Open.

#### Original report

> The owner's report, quoted verbatim.

#### Assessment

Confirm or reject the report, identify the affected surface and data, and
record any product or design decision required.

#### Fix

Record the agreed change and its scope. Leave this section empty until the
owner orders a fix.

#### Verification

Record tests, visual checks, migration/API checks, and the final evidence.
Leave this section pending until the fix is implemented.

#### Follow-ups

Record deferred details separately so they are not lost. Link an existing
delivery record when the follow-up already belongs elsewhere.

## Deferred items from earlier records

These are not new observations; they remain tracked in
[bugs-007 observation 8](bugs-007.md#observation-8--committee-runs-and-committees-have-no-management-ui):

- single-attempt late-enrolment and additional-call committee runs;
- the committee service/fairness projection;
- a run filter on the committee table and a direct committee filter on the
  replacement queue;
- the oversight committee-to-scheduling cross-link.
