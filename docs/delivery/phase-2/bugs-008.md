# bugs-008 — Phase 2 post-acceptance follow-up observations

- **Phase:** 2
- **Type:** Bug report (multi-observation)
- **Status:** Open — collecting observations
- **Opened:** 2026-11-26
- **Reported by:** Project owner
- **Related:** [plan.md](plan.md); [bugs-007](bugs-007.md); [detail-register](detail-register.md); [frontend style guide](../../guides/frontend-style-guide.md)
- **Applied:** —
- **Verification:** —

## Purpose

This file collects new Phase 2 bugs and improvement requests after the
bugs-007 follow-up so they can be triaged together and implemented later.

Add each report as an `## Observation N` section with the same shape as
bugs-005, bugs-006, and bugs-007: original report, assessment, fix,
verification, and follow-ups. Keep independent observations separate even when
they touch the same screen.

Triage and any fix require an explicit owner order.

## Observations

### Observation 1 — Double-degree thesis shows its base degrees under **Degrees**

- **Status:** Open — assessment recorded; no fix ordered.
- **Reported by:** Project owner
- **Surface:** `/theses/{id}` and the student thesis workspace **Academic facts**; `ddst-additional` fixture.

#### Original report

> A student of a double degree is not a student of its base degrees. A
> double degree is a degree on its own. However, with `ddst-additional`
> fixture, `/theses/{id}` shows under field 'degrees' the double degree and the
> base degrees, which is confusing.

#### Assessment

**Confirmed.** The read model and the display disagree with the stated degree
rule.

- `ThesisRead.degrees` includes both the primary degree row and, for a double
  degree, the base-degree snapshot rows.
- The `ddst-additional` fixture creates a DDST thesis with `GINF` and `GTIC` as
  base-degree snapshots.
- `ThesisFactsPanel` renders every `thesis.degrees` row joined together under
  **Degrees**, so the field shows the double degree and both base degrees.
- The same panel is used by the staff thesis detail and the student thesis
  workspace, so the confusion affects both surfaces.
- The base-degree snapshots are needed internally for committee eligibility and
  rule traces; the problem is their presentation as the student's degrees, not
  their storage.

This is a display/read-contract issue. It does not necessarily require a
migration or a change to the stored snapshots.

#### Fix

Not ordered. Candidate direction:

- Show only the primary degree in the user-facing **Degrees** field. A double
  degree is one degree on its own.
- Keep base-degree snapshots internal for committee eligibility and rule
  traces.
- If base degrees must be visible in a staff or committee context, show them in
  a separately labelled **Base degrees** field, not as the student's degrees.
- Prefer a backend primary-degree projection so every consumer is protected
  from repeating the mistake; filtering `kind === "PRIMARY"` in the frontend is
  a smaller alternative.
- Add a regression check with `ddst-additional` and verify that single-degree
  theses are unchanged.

#### Verification

Pending. No fix has been applied.

#### Follow-ups

- Audit other consumers of `ThesisRead.degrees` for the same double-degree
  display assumption.
- Keep the base-degree snapshots available to committee eligibility and rule
  traces after the display change.

### Observation 2 — The cancelled ordinary attempt is not visible on the thesis detail

- **Status:** Open — behaviour confirmed; product decision pending; no fix ordered.
- **Reported by:** Project owner
- **Surface:** `/theses/{id}` and the student thesis workspace **Academic facts**; `ddst-additional` fixture.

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
  attempt with its status, enrolment source, call, timestamps, and
  `cancellation_reason`; the cancellation is also recorded in the audit log as
  `enrolment.attempt.cancelled`. Students and staff both hold
  `ENROLMENT_READ`, so this is a UI surfacing question rather than a data or
  permission gap.
- The fixture documentation states that the cancelled ordinary attempt remains
  in history. That is true in storage and through the attempts endpoint, but
  not on `/theses/{id}`.
- Whether thesis detail should remain a current-state view, with history in a
  separate surface, is a product decision.

#### Fix

Not ordered. No implementation direction is selected until the owner decides
whether current-state-only behaviour is correct. Decisions needed:

- whether thesis detail should show the attempt lineage or remain
  current-state-only;
- if history is shown, whether it belongs on `/theses/{id}`, the student
  workspace, or a dedicated attempt-history view;
- whether the current enrolment should state its source (`ORDINARY`,
  `LATE_ORDINARY`, `ADDITIONAL`) explicitly even when full history is not
  shown.

#### Verification

Pending. No fix has been applied.

#### Follow-ups

- If history is to be shown, decide whether to consume the existing
  `/theses/{id}/attempts` endpoint or extend `ThesisRead`.
- Apply the same decision to the staff detail and the student workspace so
  they do not diverge.
- Keep the current attempt clearly identified if past attempts are added.

### Observation 3 — Vice-dean access to `/committees` and `/scheduling` needs a policy decision

- **Status:** Open — policy proposal; confirmation pending; no fix ordered.
- **Reported by:** Project owner
- **Surface:** `/committees`, `/scheduling`, `/overview`; vice-dean role and navigation.

#### Original report

> vice view of /commitees and /scheduling is surely not needed. Vice can see
> definitive committees and schedules through /overview. This policy must be
> confirmed first.

#### Assessment

**The current access is confirmed; the policy is not yet confirmed.**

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
  table itself shows thesis status only; committee and defence facts appear in
  the linked thesis detail. For staff, that detail includes provisional
  defence data.
- The premise is therefore partly true: `/overview` is a path to per-thesis
  committee and schedule facts. It is not currently a definitive-only
  consolidated view, and it does not render committee or schedule columns in
  the table even though the overview read model carries them.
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

#### Fix

Not ordered. The policy must be confirmed before any change. Decisions needed:

- whether "not needed" removes the rail entries and page routes only, or also
  denies the all-records management reads at API level;
- what "definitive" means: only confirmed appointments and final committees,
  or current official records including provisional states;
- whether `/overview` should expose committee/schedule columns or whether the
  link to thesis detail is the intended path;
- confirmation that the vice-dean keeps `/overview`, `/theses/{id}`,
  `/committee-review`, and `/my-defence`;
- whether the degree-coordinator role is in scope; the report names only the
  vice-dean, and coordinator access is degree-scoped.

#### Verification

Pending. No fix has been applied.

#### Follow-ups

- If confirmed, update route metadata, the navigation model, and the shell role
  matrix together; add a regression check that the vice-dean still reaches
  overview, thesis detail, committee issues, and their own defence.
- Decide API-level enforcement separately from the page removal, because the
  current service checks are shared with legitimate vice-dean surfaces.
- Check whether `/overview` needs an explicit definitive-only presentation or
  filter before it can replace the management pages for this role.

### Observation 4 — Registrar actions need matching bulk and singular clerk paths

- **Status:** Open — gap confirmed; scope and priority pending; no fix ordered.
- **Reported by:** Project owner
- **Surface:** `/registrar`, `/registrar/imports`, `/theses/{id}`, registrar task/event bus, CSV templates, eligibility and enrolment services.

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

**Confirmed.** The registrar flows are asymmetric in both directions:

| Registrar action | Bulk import | Singular action |
|---|---|---|
| Thesis inscription | Missing | Yes — `/registrar` task completion |
| Official eligibility result | Yes — `eligibility-v1` | Missing |
| Enrolment confirmation | Yes — `enrolment-v1` | Missing |
| Student/teacher onboarding | Yes | Yes — `/admin/people` |

- Inscription is a Phase 1 task/event flow. A `RegistrarTask` is created per
  thesis when the agreement is completed
  (`create_inscription_task_in_transaction`), and `RegistrarService.complete_task`
  records confirmation or rejection with thesis status, topic/request reopening,
  notifications, reconciliation, and audit. There is no inscription CSV
  template and no export of pending inscription tasks.
- Eligibility and enrolment were added later on the Phase 2 CSV bus. Both have
  versioned templates and apply handlers, but neither has a singular clerk API
  or screen. `EnrolmentService` exposes eligibility runs and reads, attempt reads
  and cancellation, and term calendars; it has no confirmation command.
  `RegistrarService.complete_task` explicitly rejects non-inscription tasks with
  “completed through its import or reconciliation flow.”
- The documented intent is inconsistent with the implementation. The planning
  brief says the clerk “applies the enrolment CSV or records confirmations
  individually”; the architecture says individual actions use the clerk console;
  the architecture endpoint table still lists `POST
  /attempts/{id}/enrolment-confirmations`, which does not exist and cannot exist
  as written because the attempt is created by the confirmation.
- Onboarding is the only pair that already has both paths: CSV onboarding and
  the singular `/admin/people` create flow.
- Inscription is not just the same template in reverse. It completes existing
  tasks instead of creating batch tasks, so the file must carry a stable task
  reference; before inscription the thesis has no registrar reference to key
  on. `CsvImportBatch.task_id` is nullable, so a transport-only batch that
  completes existing inscription tasks is technically possible.
- Bulk inscription rejection is high-consequence: it cancels the thesis,
  reopens the topic, and reopens other pending requests. It needs the usual dry
  run, per-row failures, idempotency, and probably a stricter permission or
  second confirmation for rejections.

#### Fix

Not ordered. The confirmed requirement is that every registrar action supports
both a bulk transport and a singular clerk path. Candidate scope:

- Extract one shared domain command per action: `complete_inscription`,
  `record_eligibility`, and `confirm_enrolment`. Both the CSV handlers and the
  singular endpoints call the same command.
- Add singular enrolment and eligibility endpoints and a **Registrar actions**
  panel on `/theses/{id}` for clerk roles. The selected thesis supplies the
  student and degree; the clerk supplies term, call, registrar reference, dates,
  and any late reason or notes.
- Add a bulk inscription exchange: export pending inscription tasks with a
  stable task reference and student/thesis context, then import outcomes keyed
  by that reference. The batch is a transport record; the existing inscription
  tasks and events remain the durable work records.
- Do not implement singular actions by generating a one-row CSV; that creates
  import artifacts and duplicates transport concerns.
- Keep `ELIGIBILITY_IMPORT` and `ENROLMENT_IMPORT` for bulk. Decide whether
  singular actions reuse those permissions or add
  `ELIGIBILITY_RECORD`/`ENROLMENT_CONFIRM`.
- Decide how a singular action is represented in the task/event bus: a
  completed one-item task, or a direct event with a nullable task link.
- Because bulk inscription adds a CSV exchange type and a batch-without-task
  mode, treat it as a plan-level follow-up or plan amendment, not only a UI fix.

#### Verification

Pending. No fix has been applied.

#### Follow-ups

- Add parity tests proving that the CSV and singular paths produce the same
  attempt/decision, registrar event, audit, and notifications.
- Cover duplicate/replay idempotency, active-attempt conflicts, additional-call
  ordering, late ordinary enrolment, admin-only reactivation, and eligibility
  supersede/correction.
- Update the architecture endpoint table and the phase records when the
  transport and permission decisions are made.
- Decide whether attempt cancellation joins the same singular clerk panel.
- Prioritise the slices: singular enrolment, singular eligibility, and bulk
  inscription. Bulk inscription is the largest because it changes the import
  bus contract.

_No further observations recorded yet._

When adding one, use this structure:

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
