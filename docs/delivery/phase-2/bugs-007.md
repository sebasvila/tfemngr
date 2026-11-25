# bugs-007 — Phase 2 human-verification follow-up observations

- **Phase:** 2
- **Type:** Bug report (multi-observation)
- **Status:** Implemented — 2026-11-25; observations 1–3 and 5–10 implemented, observation 4 resolved by observation 3; observation 8 pending details recorded
- **Opened:** 2026-11-21
- **Reported by:** Project owner
- **Related:** [plan.md](plan.md) §4 P2.9; [human fixture data catalogue](../../operations/human-verification-fixtures.md); [bugs-006](bugs-006.md)
- **Applied:** Observations 1–3, 5, 9, and 10 — 2026-11-22 to 2026-11-23; observation 6 — 2026-11-24; observations 7 and 8 — 2026-11-25
- **Verification:** Observations 1–3, 5–10 verified 2026-11-22 to 2026-11-25; observation 4 resolved by observation 3; see each observation

## Purpose

This file collects multiple independent Phase 2 human-verification bugs so they
can be triaged together without opening one file per observation. Add each
report as an `## Observation N` section with the same shape as bugs-005 and
bugs-006: original report, assessment, fix, verification, and follow-ups.

Triage and any fix require an explicit owner order.

## Observations

### Observation 1 — Phase 1 fixture student registrar IDs are not reconciled

- **Status:** Implemented — 2026-11-21

#### Original report

> Run `make human-verify-up`; then run
> `make human-verify-fixtures FIXTURE_SCENARIO=ordinary-single`. Fails with
> message `Fixture error: The CSV batch 'hv-hv-el-001.csv' ended APPLIED: row 2:
> ROW_UNKNOWN_REFERENCE The student does not exist.`

#### Reproduction

1. Start from a fresh human-verification stack with `make human-verify-up`.
2. Apply the Phase 2 overlay with
   `make human-verify-fixtures FIXTURE_SCENARIO=ordinary-single`.
3. The apply stops while processing the eligibility CSV for `ordinary-single`.

Confirmed on a fresh migrated database by running the Phase 1
`backend.cli.human_verification fixture` command followed by
`backend.cli.fixtures apply --scenario ordinary-single`.

#### Assessment

**Confirmed.** The Phase 1 fixture and P2.9 do not agree on the student
registrar identifier.

- The Phase 1 fixture creates `stud1`–`stud4` with
  `registrar_user_id = REG-STUD1` … `REG-STUD4`.
- P2.9 L0 reuses the existing person by email but does not reconcile the
  existing `Student` profile. Its persona contract expects
  `HV-REG-STUD1` … `HV-REG-STUD5`.
- The `ordinary-single` eligibility CSV references `HV-REG-STUD1`.
  `EligibilityApply._scope` looks up the student by that registrar ID, finds
  none, and returns `ROW_UNKNOWN_REFERENCE — The student does not exist.`
- A database dump after the failure shows `stud1`–`stud4` still on
  `REG-STUDx`; `stud5` is on `HV-REG-STUD5` because P2.9 created that persona
  itself.

This is not a CSV-format problem. It is a cumulative-fixture reconciliation
gap: L0 must update the profiles of existing Phase 1 personas, not only create
missing ones. The existing P2.9 tests bootstrap only the `admin` account, so
they never exercise the Phase 1 → P2.9 transition.

The filename `hv-hv-el-001.csv` is a cosmetic double prefix from the fixture
helper (`hv-` plus the `HV-EL-001` reference). It is not the cause.

#### Fix

- In L0 persona reconciliation, when a student person already exists, update
  the existing student profile’s `registrar_user_id`, degree, and status to the
  P2.9 contract through the people/directory service.
- Add a regression test that applies the Phase 1 human-verification fixture
  first, then `ordinary-single`, and asserts the scenario completes and
  `verify` passes.
- Check the same transition for teacher profiles, roles, and credentials, even
  though the current failure stops earlier.

#### Verification

Implemented 2026-11-21. L0 now reconciles existing Phase 1 student profiles
(`registrar_user_id`, degree, and status) and teacher profiles (`full_time`,
area links, and degree links) through the people service. A partial
`ordinary-single` thesis is no longer treated as complete. A regression test
applies the Phase 1 fixture first, then `ordinary-single`, and asserts the
scenario, profile reconciliation, and catalogue checks. The full fixture suite
passes 29 tests, and a clean `human-verify-up` followed by
`human-verify-fixtures FIXTURE_SCENARIO=ordinary-single` now succeeds on the
HV stack. CI `44944024787` passed Backend, Frontend, PostgreSQL, and
Containers; secret scan `44944024881` passed.

The `hv-hv-el-001.csv` filename prefix remains cosmetic and does not affect the
fix.

### Observation 2 — Student thesis information must live in the thesis workspace

- **Status:** Implemented — 2026-11-22.
- **Design artifact:** [my-thesis-committee-defence-proposal.html](../../design/my-thesis-committee-defence-proposal.html) — approved 2026-11-22 and associated with this observation.

#### Original report

> With `ordinary-single`, `stud1` `/my-defence` shows a panel headed “confirmed
> appointment”, but instead of rendering the committee composition it shows a
> row in the wrongly named panel “My committee services” that adds the room but
> does not explain the committee members. What is expected is a single panel
> with what is known at every time: defence date and time, room, and committee
> members. The panel “Human fixture current term” makes no sense: known dates
> are shown to students in `/my-thesis`. In general, all thesis information for
> a student must be shown via `/my-thesis`.

#### Assessment

**Confirmed as an information-architecture problem.** `/my-defence` mixes
student and staff concepts, and it treats the defence as a separate object when
the student’s thesis is the real center of the experience.

- The term calendar panel repeats term dates and enrolment windows that belong
  to the thesis workflow.
- The “Confirmed defences” panel shows date, time, thesis, student, room, and
  state, but not the committee composition.
- The “My committee services” panel is staff-oriented. For a student it shows
  the appointment date, time, and room, but no member names or roles.
- The student `/my-thesis` workspace is the intended home for thesis
  information and already links to `/my-defence`.

#### Defined student experience

A student has one running thesis. The thesis workspace at
`/theses/{id}/workspace` is the **only** student surface for thesis, calendar,
committee, and defence information. `/my-defence` must not be available as a
separate student page.

**State and actions tab**

- **Known dates:** the calendar information currently shown on `/my-defence`
  (term dates, enrolment windows, deadlines) moves here.
- **Next action:** the next action currently derived from the term calendar is
  reflected in this panel.
- **Committee and defence:** a specific panel after “Next action” shows:
  - committee members and roles;
  - defence date, time, and place/room.
- **Thesis process:** the workflow diagram reflects the known dates and
  deadlines.

**Details tab**

- **Thesis work:** the existing title and abstract panel is retained at the top
  of the tab. The abstract is part of the thesis record and must not disappear
  when the committee and defence data are integrated.
- **Registered stamps:** every registered date is annotated here.
- **Academic facts:** the committee members/roles and the defence date, time,
  and place are shown compactly here.

**Other profiles**

The thesis workspace is shared with other authorized profiles. It becomes the
way supervisors, committee members, coordinators, vice-deans, and staff can see
a thesis’s committee and defence. The student-specific defence page is not a
separate route.

#### Implementation notes

- Remove the student `/my-defence` route and rail/navigation entries; keep the
  route only for teacher and oversight roles as defined in Observations 3 and 4.
- Extend the thesis detail read model/API with the active committee members and
  roles, and the confirmed defence slot/room. The current thesis read does not
  expose them, and `MyCommitteeRead` exposes only the caller’s own member row.
- Reuse the term-calendar data in the workspace rather than duplicating it.
- Show only confirmed defence data to students; provisional appointments remain
  staff-only.
- Add tests for the student workspace panels, removal of student `/my-defence`,
  and the shared thesis view for other authorized profiles.

#### Fix

Implemented 2026-11-22.

- `ThesisRead` now carries the latest enrolment attempt, the active committee
  with member names and roles, and the defence appointment. Students receive
  only `CONFIRMED` defence data; staff and oversight readers can also receive
  `PROVISIONAL` data.
- The student workspace integrates the term calendar into **Known dates**,
  reflects the calendar next action in **Next action**, and uses the calendar
  deadline and enrolment dates in the thesis process diagram.
- A **Committee and defence** panel follows **Next action** and shows committee
  members, roles, defence date, time, room, and call. The student view states
  that only confirmed data is shown.
- The Details tab keeps the thesis title and abstract in **Thesis work**, adds
  compact enrolment, committee, and defence rows to **Academic facts**, and
  annotates enrolment, committee, and defence in **Registered stamps**.
- The student `/my-defence` route, rail entry, and workspace link are removed.
  The route remains available to teachers and oversight roles, and the student
  Home defence card now opens the thesis workspace.
- Loose-end correction 2026-11-22: while the attempt is `ENROLLED`, the thesis
  submission is the current process step and the next action. A confirmed
  defence appointment is a scheduled future step, not the current step. When
  the attempt moves to `UNDER_REVIEW`, submission becomes done and the next
  action waits for the thesis review. `APPROVED_FOR_DEFENCE` moves the next
  action to defence preparation. The submission stamp moves from not reached to
  recorded once the attempt is under review. The defence stamp is named
  **Defence appointment** so it does not read as a completed defence.

#### Approval

Approved 2026-11-22. The artifact is the agreed target for the student thesis
workspace, including the retained thesis abstract, the known-dates and next-action
panels, the committee/defence panel, and the details-tab blocks. Implementation
was completed on 2026-11-22.

#### Decisions resolved

1. Student defence information lives in `/my-thesis`; `/my-defence` is removed
   for students.
2. Students see committee member names and roles, plus the defence date, time,
   and place.
3. The student term-date panel is removed; calendar data is integrated into the
   thesis workspace.

#### Remaining open details

- Whether `/my-defence` remains teacher-only or is shared by teacher and
  oversight roles after the Observation 3/4 redesign; this does not affect the
  student thesis workspace.
- The workflow style contract for the **Thesis process** panel is filed as
  [detail-register Q-011](detail-register.md#1-open-items) (deferred Phase 2
  detail; not started).

#### Verification

- Backend read-model tests cover the student confirmed defence, the student
  hidden provisional defence, staff provisional visibility, and the enrolment,
  committee, and defence payload.
- Frontend tests cover the workspace panels, calendar next action, process
  ordering (submission current, defence scheduled), the post-submission defence
  action, waiting states, removal of the student `/my-defence` link and route,
  and the student Home link to the thesis workspace.
- Visual checks capture the desktop and mobile workspace in **State and
  actions** and **Details**, and the teacher `/my-defence` page.
- A rebuilt HV stack with `ordinary-single` returned the `ENROLLED` enrolment,
  the active three-member committee, and the `CONFIRMED` defence from
  `/api/v1/my-thesis` for `stud1` (`HV-ORD`, `2026-12-22`, `HV-R1`).
- `make check` passed: 301 backend tests (1 skipped) and the full frontend
  suite, with OpenAPI/client drift, schema checks, lint, typecheck, and the
  frontend build clean.
- The loose-end correction added post-submission review and defence tests and
  brings the frontend suite to 267 passing tests. Desktop and mobile visual
  checks show submission as the current stage and the confirmed defence as
  scheduled.
- CI `45026210704` passed Backend, Frontend, PostgreSQL, and Containers;
  secret scan `45026210703` passed for the initial implementation.
- CI `45032622726` passed Backend, Frontend, PostgreSQL, and Containers for
  the loose-end correction; secret scan `45032622723` passed.

No implementation has been started.

#### Verification

Pending. No fix has been applied.

### Observation 3 — `/my-defence` committee service lacks navigation, row actions, and an exclusions panel after the service table

- **Status:** Implemented — 2026-11-23.
- **Design artifact:** [my-defence-committee-service-proposal.html](../../design/my-defence-committee-service-proposal.html) — `/my-defence` accepted design, 2026-11-23.

#### Original report

> Teachers should see `/my-defence` through the left rail with a suitable name
> and a counter of the number of active services endorsed.

#### Additional report — 2026-11-23

> Active committee memberships must open access to current thesis data. The
> committee needs it to evaluate. Access must be an icon at the end of the row,
> bringing the user to a page like `/theses/{id}`.

The `/theses-in-progress` part of the 2026-11-23 report is tracked separately in
Observation 9.

#### Owner direction — 2026-11-23

> `/my-defence` should include a panel to inform of committee service
> availability exclusions. Current approved exclusions should be shown after the
> committee services.

#### Assessment

**Confirmed for the rail entry, counter, committee row actions, and
availability context.** The 2026-11-22 owner assessment and the 2026-11-23
direction refocus the observation:

- advisor/co-advisor committee and defence details are informative and are
  already exposed through `/theses/{id}`, reached from `/theses-in-progress`;
- `/my-defence` should show only the committees the teacher serves on;
- `/my-defence` needs an explicit rail entry;
- active committee rows need a trailing thesis-access icon that opens
  `/theses/{id}`;
- while the issue window is open, active rows also need the condensed issue
  action and its deadline;
- approved, current availability exclusions need to be visible after the
  committee service table.

Current findings:

- `/my-defence` is registered with access for `TEACHER`, `VICEDEAN`,
  `DEGREE_COORDINATOR`, and `SUPERUSER`, and its `ROUTE_META` entry has a `nav`
  block in the `tfe` group. `PrimaryNavigation` renders topics, requests, thesis,
  and oversight links, but never renders `/my-defence`. Teachers and oversight
  roles can only reach the page by direct URL.
- The page lists committee services, but no navigation badge counts them. The
  only existing badge is the pending topic-decision count on the requests link.
- `GET /me/committees` returns the caller's teacher committee memberships and,
  when the caller also has a student profile, the caller's own thesis committee.
- `GET /me/defence-appointments` returns the caller's own student appointments,
  committee memberships, and supervised-thesis appointments. This is why
  supervised theses currently appear on `/my-defence`.
- The current page already loads `/me/teacher-availability-exclusions?current_only=true`
  and renders a **My availability** panel, but the panel precedes the committee
  table and does not state that cancelled and past exclusions are filtered.

#### Accepted design — 2026-11-23

The owner accepted this design on 2026-11-23. The artifact is the reference for
the implementation below.

##### `/my-defence` — Committee service

- Rename the surface to **Committee service**.
- Show only committees where the caller serves as a member.
- Exclude supervised and co-advised theses, and the caller's own student
  thesis committee.
- Remove the separate **Confirmed appointments** panel; each committee row
  carries its appointment.
- Remove the student term-calendar and student defence code from the page.
- Add an explicit rail entry for teachers only. No oversight entry for now;
  the oversight view is deferred.
- Counter: **active committee memberships**.
- Every active committee membership row ends with a document icon that opens the
  current thesis at `/theses/{id}`. The row itself is not a link; the thesis page
  is the place for the full data needed to evaluate.
- While the committee issue window is open, the same final action column also
  carries a condensed **Report issue** button with its closing date (for
  example, *Closes 15 Dec*). It is not a separate panel or column. The date is
  the call-scoped cutoff defined by Q-010; when the window closes, neither the
  button nor the date is shown.
- Teachers, co-advisors, vice-deans, and coordinators see only confirmed
  appointments. Provisional appointments remain visible to `CLERK_ADMIN`,
  `CLERK_PLAIN`, and `SUPERUSER` only.

##### Availability exclusions

- Show a read-only exclusions panel immediately after the committee service
  table.
- Show only approved, current exclusions: status `ACTIVE` whose term, or call
  defence period, has not ended before today. Cancelled and past exclusions are
  omitted.
- Each row shows the term code, whether it covers the whole term or a call code,
  the reason category, the capacity factor, and the teacher's private note.
- Empty state: **No current approved exclusions.**
- Academic Administration manages exclusions. The panel has no edit action and
  does not expose other teachers' exclusions.
- Reuse `GET /me/teacher-availability-exclusions?current_only=true` from Q-008;
  no new endpoint is required.

##### Deferred

- The oversight roles' rail entry and page shape remain deferred.

#### Implementation — 2026-11-23

- Added the teacher-only **Committee service** rail entry and the active-membership counter. The count reuses `/me/committees` and excludes student, supervised, superseded, and past rows.
- `/my-defence` now lists only active committees where the caller is a member, with thesis, student, role, committee, member count, confirmed appointment, and a final action column.
- Each row carries the condensed **Report issue** action with its cutoff date while the window is open, and a thesis-access icon to `/theses/{id}`. A teacher serving on an active committee can read the thesis detail; unrelated teachers remain denied.
- The committee read model now carries the short and full student name, thesis modality, member count, and an `is_past` flag.
- Approved, current availability exclusions appear in a read-only panel after the committee table, using `/me/teacher-availability-exclusions?current_only=true`.
- Removed the student term-calendar and student defence panels from `/my-defence`; students remain denied.
- Renamed the route label and teacher home card to **Committee service**.

#### Verification

- `make check` passed: 301 backend tests (1 skipped), 87.56% coverage; 270
  frontend tests across 47 files; lint, typecheck, schema, OpenAPI/client drift,
  and the production build are clean.
- `make visual` passed 29 tests at 390 px and 1440 px; 3 desktop-only tests were
  skipped on mobile as designed.
- No database migration is required; the new read fields are computed from
  existing committee, attempt, thesis, student, call, slot, and room data.
- Backend coverage includes a committee member reading the thesis and an
  unrelated teacher being denied; the thesis back link returns to Committee
  service when opened from the committee table.

### Observation 4 — Redesign `/my-defence` around the teacher's role and thesis access

- **Status:** Resolved — 2026-11-23; superseded by Observation 3's accepted Committee service design.

#### Resolution — 2026-11-23

Observation 3 now settles the redesign. No separate implementation is required.

| Decision | Resolution |
|---|---|
| Role matrix | Supervisors use `/theses-in-progress` and `/theses/{id}` for supervision context. Committee members use **Committee service** with only their active memberships. Oversight roles keep direct page access; their broader view remains deferred. |
| Thesis access | Every active committee row opens `/theses/{id}`. Active committee members may read the thesis detail; unrelated teachers remain denied. The thesis page carries the evaluation data. |
| Page shape | A separate Committee service page, not one role-adaptive page. Supervisors keep the existing list and detail. |
| Relationship to `/my-thesis` | `/my-thesis` remains the student workspace. Supervisors use My theses; committee members use Committee service. |
| Rail entry and counter | Teacher-only **Committee service** rail entry with the active-membership count; no oversight entry yet. |

The assessment and decision list below remain as the historical design brief.

#### Original report

> `/my-defence` must be redesigned with the objective of rendering the
> information in the best way for teachers, depending on their role over the
> thesis. One important detail to improve is access to the thesis data. This
> improvement needs previous discussion.

#### Assessment

**Confirmed as a design-level improvement, not a narrow defect.**

The current page presents the same panels to every teacher and does not adapt
to the teacher’s relationship with the thesis:

- A **supervisor** (advisor, co-advisor, or tutor) needs the thesis context,
  supervision relationship, defence date/time, room, and committee composition.
- A **committee member** needs the defence logistics, their role, the other
  members, the issue window, and the actions allowed for that role. Observation
  3's accepted design illustrates the issue window as a condensed
  **Report issue** action and deadline in the active row.
- Oversight roles (`VICEDEAN`, `DEGREE_COORDINATOR`, `SUPERUSER`) may need a
  broader read-only view or a different landing point.

The page currently shows the thesis title and student, but the thesis title is
not an obvious link to the thesis data. The “My committee services” panel is
staff-oriented and does not explain committee composition, while the
“Confirmed defences” panel does not expose thesis details. The term calendar
panel also competes for attention without helping the teacher’s immediate task.

A proper redesign needs a role matrix and a decision on what thesis data a
teacher may see in each relationship. Observation 2 now defines the student
route removal; this observation covers the remaining teacher and oversight
experience, together with Observation 3’s rail entry and service counter.

#### Decision needed

1. Role matrix: what should a supervisor, committee member, and oversight role
   see on `/my-defence`?
2. Thesis access: which thesis fields and actions may each role open, and should
   the thesis title link to `/theses/{id}`?
3. Page shape: one role-adaptive page, separate supervisor and committee views,
   or a summary panel with drill-down?
4. Relationship to `/my-thesis`: should supervisors use `/my-thesis` for thesis
   context and `/my-defence` only for defence logistics?
5. Counter and rail entry: settle Observation 3’s label and count at the same
   time as the redesign.

The role matrix and thesis-access policy are settled by the resolution above.

#### Verification

Resolved by Observation 3; implementation and verification are recorded there.

### Observation 5 — Scheduling run detail panel cannot be closed

- **Status:** Implemented — 2026-11-23.

#### Original report

> As `clerkadmin`, in `/scheduling`, if you open the scheduling run using the
> “Open” button, a new panel opens that cannot be closed. It should be possible
> to close it.

#### Assessment

**Confirmed.** The “Open” action sets `selectedRunId`, and the run detail panel
renders whenever `selectedRun` is present. The panel has a heading, status,
facts, diagnostics, and a bulk-confirm action, but no close button, dismiss
control, or keyboard route back to the runs table.

The only current way to clear the panel is to change the selected defence call,
which resets `selectedRunId`. A clerk who wants to dismiss the diagnostics and
return to the schedule must reload the page or switch calls.

#### Fix — implemented 2026-11-23

- The run detail panel has a clearly labelled **Close** control.
- Closing it clears the selected run, cancels an open confirmation dialog,
  returns focus to the originating **Review plan** button, and leaves the runs
  table and selected call unchanged.
- The close control is keyboard-accessible and works at 390 and 1440 px.
- The row trigger exposes `aria-expanded` and `aria-controls` while its panel is
  open.
- The run summary uses the shared `thesis-facts` grid, matching the academic
  facts panel on `/theses/{id}`.
- A regression test opens a run, closes it, and asserts the panel is removed and
  focus returns to the trigger.

#### Verification

Verified by the P27 close/focus regression and `make visual` at 390 px and 1440 px; `make check` passed: 303 backend tests (1 skipped), 87.60% coverage, and 272 frontend tests across 47 files.

### Observation 6 — `/committee-review` lacks issue count, wording, and actions

- **Status:** Implemented — verified 2026-11-24 in [plan-amend-006](plan-amend-006-committee-issue-replacement-execution.md).

#### Original report

> In the vice-dean profile, `/committee-review`: (1) the rail must have a
> counter of unresolved issues; (2) in Catalan the rail entry must be labelled
> “Incidences tribunals” (consider English too); (3) a vice can see an open
> issue in the first tab but there is nothing actionable to resolve it.

#### Assessment

**All three points are confirmed.**

1. **No unresolved-issue counter.** `PrimaryNavigation` renders the
   `/committee-review` link but has no issue count. The issues query lives
   inside `CommitteeReviewPage` and is not shared with the layout.
2. **Wording is wrong.** The Catalan `nav.committeeReview` label is
   “Revisió de tribunals”. The requested wording is “Incidences tribunals”.
   The English label “Committee review” is also broader than the page’s
   issue/replacement content; possible alternatives are “Committee issues” or
   “Tribunal issues”.
3. **Issues are visible but not actionable.** The first tab lists open issues
   with columns for committee, member, reason, date, and status, but no action
   column. The frontend exposes `requestCommitteeReplacement` and translations
   for “Request replacement” (`p27.review.newReplacement*`), but
   `CommitteeReviewPage` never uses them. Backend replacement creation accepts
   an `issue_id`, and approving a linked replacement resolves the issue. There
   is no dismiss/resolve endpoint for an issue without a replacement.

The gap is therefore UI and product-flow, not just a missing button. The
reviewer needs a defined action set.

#### Recorded decision — 2026-11-23

**Status:** Design accepted in
[plan-amend-006](plan-amend-006-committee-issue-replacement-execution.md);
implementation not started. The UI surface split and required changes are
recorded in [§4.3](plan-amend-006-committee-issue-replacement-execution.md#43-ui-surfaces).

The kickoff's `OPEN`-only counter, manual replacement approval, and optional
dismissal are superseded. The accepted flow is:

**Authority**

- `VICEDEAN` decides issues with **Accept** and **Dismiss** through
  `COMMITTEE_ISSUE_DECIDE`.
- `CLERK_ADMIN` owns replacement execution with `COMMITTEE_REPLACE`: retry,
  fixed-to-movable retry, rejection, and exceptional replacements.
- `CLERK_PLAIN` has no replacement management and no issue decisions.
- `SUPERUSER` retains technical access but is not the operational replacement
  owner.

**Issue lifecycle**

- `OPEN → REPLACEMENT_PENDING` when the vice accepts and the linked replacement
  is created.
- Acceptance immediately attempts execution. Success stores the issue
  `RESOLVED`; diagnostics or infeasibility keep it `REPLACEMENT_PENDING` with
  the replacement `PENDING`.
- `REPLACEMENT_PENDING` is durable and read-only in the vice roster. Clerk
  administration can retry or reject; diagnostics never auto-dismiss the issue.
- A successful retry resolves the issue. Clerk rejection dismisses it and
  notifies the reporting teacher. Direct vice dismissal also notifies the
  teacher and accepts an optional reason.
- Acceptance before replacement creation fails and leaves the issue `OPEN`; no
  partial decision is stored.

**Counter and wording**

- The vice rail counter and roster count `OPEN + REPLACEMENT_PENDING` using one
  unresolved count or filter.
- The label change remains in scope: Catalan “Incidències de tribunals” and
  English “Committee issues”, with the final Catalan grammatical form confirmed
  at implementation.

**Replacement semantics**

- Statuses become `PENDING`, `COMPLETED`, and `REJECTED`; approval fields and
  audit copy become completion fields and copy; the approval endpoint is
  removed.
- Issue-linked replacements are single-member, use the issue's filing member
  and reason, infer `POST_SCHEDULING_FIXED` when an active appointment exists,
  and require no second approval.
- Exceptional replacements are `CLERK_ADMIN`-only, execute immediately, notify
  the affected committee and supervisors on success, and notify nobody when
  rejected.
- Successful replacements notify affected people even when pre-scheduling or
  otherwise unscheduled.

**UI actions**

- `OPEN`: **Accept** and **Dismiss**.
- `REPLACEMENT_PENDING`: read-only, showing the linked replacement state and
  clerk ownership.
- Terminal states: read-only.
- Clerk replacement queue: **Retry**, **Reject**, and exceptional replacement
  creation.

**Closed decision list**

1. Counter: `OPEN + REPLACEMENT_PENDING`.
2. Counter source: one unresolved count or filter; no heavy list request.
3. Labels: the wording above, subject to final Catalan copy review.
4. Issue actions: both **Accept** and **Dismiss**.
5. Replacement flow: acceptance uses the system-derived single-member
   replacement; the vice does not choose mode or scope. Clerk retry may change
   fixed to movable.

The original report and assessment above are retained as history. The
superseded kickoff outline and decision list are replaced by this summary and
the amendment. The design was accepted on 2026-11-23 and implemented on
2026-11-24.

#### Implementation — 2026-11-24

- `/committee-review` is the issue-only vice queue with the unresolved counter,
  **Accept**/**Dismiss**, read-only `REPLACEMENT_PENDING` rows, and no approval
  tab.
- `/committee-replacements` is the clerk queue with **Retry**/**Reject**,
  diagnostics, history, and a pending counter.
- Issue acceptance creates and executes a single-member replacement
  immediately; diagnostics leave the issue `REPLACEMENT_PENDING`.
- Exceptional replacements start from the thesis committee block and execute
  immediately.
- `/my-defence` shows `REPLACEMENT_PENDING` and dismissal outcomes and no
  longer blocks a new member because the committee has replacement history.
- Migration `0034_committee_issue_decisions`, the permission split, completion
  field renames, and the confirmed/unscheduled/dismissal notifications are in
  place.

#### Verification

`make lint`, `make typecheck`, `make test` (309 passed, 1 skipped, 5
deselected, 87.50% coverage), `make schema-check`, `make api-check`,
`make frontend-build-only`, and `make visual` (33 passed, 3 skipped) passed on
2026-11-24. Observation 6 is resolved.

### Observation 7 — Bulk CSV import has no clerk-facing UI

- **Status:** Implemented — 2026-11-25.

#### Original report

> I did not find any UI element to manage the submission of bulk CSV files.
> Where is this functionality?

#### Assessment

**Confirmed: the functionality is backend-only.** The CSV exchange was
implemented in P2.2, but no clerk-facing screen was added in P2.7.

Backend routes already exist in `backend/api/v1/registrar.py`:

- `GET /api/v1/registrar/import-templates`
- `GET /api/v1/registrar/import-templates/{template_id}`
- `POST /api/v1/registrar/imports` — upload and dry-run
- `GET /api/v1/registrar/imports` — batch list
- `GET /api/v1/registrar/imports/{batch_id}` — batch and row outcomes
- `POST /api/v1/registrar/imports/{batch_id}/apply`
- `DELETE /api/v1/registrar/imports/{batch_id}` — discard
- `GET /api/v1/registrar/imports/{batch_id}/errors` — row-outcome report

The generated OpenAPI schema in `frontend/src/api/schema.d.ts` contains them,
but the frontend has no wrappers, route, page, or components for imports. The
`/registrar` page (`frontend/src/pages/tfe/RegistrarPage.tsx`) only lists
registrar tasks and completes thesis inscription tasks.

The P2.2 plan records that “UI for import results ships in P2.7”, but the P2.7
screen list covers committee, scheduling, and student surfaces and does not
include CSV import screens. The P2.9 fixture CLI exercises the import service
directly, which is why the functionality works without a UI.

#### Fix requirements

1. Decide placement: an **Imports** tab on `/registrar` or a dedicated
   `/registrar/imports` route linked from the registrar console. A dedicated
   route is preferable because rows and error reports need space.
2. Add frontend API wrappers for templates, upload/dry-run, batch list, batch
   detail, apply, discard, and error-report download.
3. Gate the screen by `ELIGIBILITY_IMPORT`, `ENROLMENT_IMPORT`, and
   `PEOPLE_IMPORT`.
4. Show:
   - template selection and header download;
   - CSV upload and dry-run outcome;
   - batch list with status, row counts, and idempotency state;
   - per-row valid/invalid outcomes and error codes;
   - apply and discard actions with confirmation;
   - the downloadable row-outcome report.
5. Add tests for clerk/clerk-admin access, invalid rows, partial apply, discard,
   re-upload idempotency, unauthorized roles, and desktop/mobile layouts.
6. Update the P2.2/P2.7 acceptance records and the registrar runbook.

No backend change appears necessary; the API and service are already present.

#### Fix — implemented 2026-11-25

- Added the dedicated `/registrar/imports` screen and linked it from the
  Registrar's Office task console. The route is limited to `CLERK_ADMIN`,
  `CLERK_PLAIN`, and `SUPERUSER`; the backend template list still filters by
  `ELIGIBILITY_IMPORT`, `ENROLMENT_IMPORT`, and `PEOPLE_IMPORT`.
- Added frontend wrappers for template listing and header download, CSV
  upload/dry run, batch list and detail, apply, discard, and row-outcome report
  download.
- The screen shows template selection and header download, file upload with a
  dry-run result, batch filters and counts, per-row valid/invalid outcomes with
  error codes, and apply/discard actions with confirmation.
- Identical files reuse their existing batch; the screen reports that reuse
  explicitly and shows the checksum on each batch.
- The application applies valid rows and leaves invalid rows unapplied; the
  applied counts and row outcomes remain visible in the batch drawer.
- No backend or migration change was required.

#### Verification

- Frontend tests cover upload and dry-run outcomes, partial apply, discard,
  reused-batch reporting, clerk access, and denial for teachers.
- Route metadata tests cover clerk, clerk-admin, and superuser access.
- Visual checks cover `/registrar/imports` and the batch detail drawer at 390
  and 1440 px.
- `make check` and `make visual` are green; exact counts are recorded in
  [plan.md](plan.md). `make check` passed with 314 backend tests (1 skipped)
  and 305 frontend tests; `make visual` passed 37 checks with 3 skips.

### Observation 8 — Committee runs and committees have no management UI

- **Status:** Implemented — 2026-11-25; call-scoped first slice.

#### Original report

> I did not find any UI to manage committees (create, modify, etc.). Check it.

#### Assessment

**Confirmed: there is no committee management UI.** The backend exposes the
committee lifecycle, but the frontend only exposes the reviewer queues.

Backend routes already exist:

- `POST /api/v1/defence-calls/{call_id}/committee-runs`
- `GET /api/v1/committee-runs/{run_id}`
- `GET /api/v1/committees/{committee_id}`
- issue and replacement routes

Frontend state:

- `/committee-review` lists issues and replacement requests only.
- `/my-defence` shows the caller’s own committee service.
- `/scheduling` shows scheduling runs and appointments, not committee runs.
- There is no frontend API wrapper for committee runs, no committee list/detail,
  and no create/edit form.

Committee assignment is deliberately algorithmic and code-owned. Direct member
editing is not an existing backend capability. The supported modification path
is the issue → replacement → execution workflow.

#### Recorded decision

**Option A — committee run and inspection console, no manual member editing.**

Add a staff-facing `/committees` oversight page (separate from
`/scheduling`):

- select a defence call;
- trigger main, late-enrolment, and additional-call committee runs;
- show run status, target/assigned counts, diagnostics, and reconciliation
  tasks;
- list committees with members, roles, rule traces, and active/superseded
  state;
- link to the existing replacement review flow for changes.

No manual add/remove/change-member action. Replacements remain the only
modification path.

#### Open details

1. Role split: clerks and clerk administrators trigger runs; vice-deans and
   degree coordinators read-only; superuser full access. Confirm before
   implementation.
2. Whether the page also lists the service/fairness projection or only
   committees and runs.
3. Whether the existing `/scheduling` page should link to `/committees` and vice
   versa.
4. Whether a new navigation entry is required for read-only oversight roles.

#### Implementation outline

1. Add frontend API wrappers for committee run creation, run detail, and
   committee detail.
2. Add the `/committees` route and oversight rail entry with permission-aware
   actions.
3. Add run and committee tables with diagnostics and member/rule-trace detail.
4. Add tests for run triggering, diagnostics, role visibility, read-only access,
   and desktop/mobile layouts.
5. Update the Phase 2 screens/acceptance record. No domain or API change is
   expected.

#### Verification

Pending. No implementation has been started.

#### Fix — implemented 2026-11-25

- Added the staff `/committees` console in the Oversight navigation group for
  `CLERK_ADMIN`, `CLERK_PLAIN`, `VICEDEAN`, `DEGREE_COORDINATOR`, and
  `SUPERUSER`.
- The console selects an active defence call and starts a call-scoped
  `MAIN` committee run only for `CLERK_ADMIN`, `CLERK_PLAIN`, and `SUPERUSER`;
  the run requires confirmation. Vice-deans and degree coordinators are
  read-only.
- Added call-scoped committee-run and committee read endpoints, plus a
  committee-call selector endpoint. Committee members now include display
  names.
- Run history shows scope, trigger, status, target/assigned/reused/diagnostic
  counts, and completion time. The run drawer shows diagnostics and the
  scope-limited notice.
- The committee table shows the thesis, student, active/superseded state, and
  members with roles. Each row links to the thesis and opens a committee detail
  drawer with snapshots and rule traces.
- Degree coordinators see only committees in their degree scope. Their run
  detail is filtered to the same scope, while run counts remain call-wide and
  the UI labels the limitation.
- No manual member editing was added; exceptional replacements and issue-linked
  replacements remain the modification path.

#### Pending details

- Single-attempt late-enrolment and additional-call runs are deferred; the
  first slice is call-scoped `MAIN` only.
- The service/fairness projection is not exposed in this slice.
- A run filter on the committee table and a direct committee filter on the
  replacement queue remain optional follow-ups.
- The committee-to-scheduling link is shown only to roles that can read
  scheduling calls; the oversight cross-link remains a follow-up.

#### Verification

- Backend tests cover display names, call/run/committee lists, coordinator
  degree scoping including an empty scope, staff authorization, and run-detail
  scoping.
- Frontend tests cover clerk run creation with confirmation, run and committee
  drawers, thesis access, the read-only coordinator view, and teacher denial.
- The shell role matrix verifies the **Committees** rail entry for clerks,
  vice-deans, degree coordinators, and superusers; teachers and students do not
  see it.
- Visual checks cover the console, run drawer, and committee drawer at 390 and
  1440 px.
- `make check` and `make visual` are green; exact counts are recorded in
  [plan.md](plan.md). `make check` passed with 314 backend tests (1 skipped)
  and 305 frontend tests; `make visual` passed 37 checks with 3 skips.

### Observation 9 — `/theses-in-progress` lacks thesis access and disagrees with the thesis detail state

- **Status:** Implemented — 2026-11-23.
- **Design artifact:** [theses-in-progress-proposal.html](../../design/theses-in-progress-proposal.html) — `/theses-in-progress` accepted design, 2026-11-23.

This observation was split out of the former combined Observation 3 on
2026-11-23.

#### Report — 2026-11-23

> The same thesis-access icon must also be available at the end of every row in
> `/theses-in-progress`.

This is the `/theses-in-progress` part of the 2026-11-23 report; the
`/my-defence` part is tracked in Observation 3.

#### Assessment

**Confirmed for thesis access and a state review.** The 2026-11-22 owner
assessment refocuses the observation:

- `/theses-in-progress` needs a trailing thesis-access icon that opens
  `/theses/{id}`;
- the list needs a state review because its rendered state does not match
  `/theses/{id}`.

Current findings:

- `/theses-in-progress` derives its own group and stage labels
  (`holdsBall` / `stageLabel`) while `/theses/{id}` renders the raw thesis
  status. The two surfaces therefore describe the same thesis differently.
- The backend overview query excludes `CANCELLED`, so the frontend
  “Cancelled or rejected” group is unreachable. The Registrar's Office rejection
  path sets the thesis to `CANCELLED`; `REGISTRAR_INSCRIPTION_REJECTED` is in the
  enum but is not the persisted rejection state.
- Co-advisor rows collapse every non-inscribed thesis to “Waiting for the
  student”, regardless of the real state.
- No branch of `holdsBall` returns `NEEDS_YOU`, so that group and its counter are
  currently dead.
- `ThesisOverviewRead` carries the thesis lifecycle status and agreement
  timestamps, but not the active attempt, committee, or defence progress. For
  `ordinary-single`, the thesis status remains `INSCRIBED` while the attempt is
  `ENROLLED`; the list says “Inscribed” while the detail stamps show
  “Enrolment confirmed”.

#### Accepted design — 2026-11-23

The owner accepted this design on 2026-11-23. The artifact is the reference for
the implementation below.

##### Row thesis access

- Every row ends with a document icon that opens the current thesis at
  `/theses/{id}`. The row itself is not a link, and no other row action is added;
  the visible state and the thesis title remain unchanged.

##### Single visible state

Use one visible state per thesis across `/theses-in-progress` and
`/theses/{id}`. Committee and defence are parallel facts, not states.

| Visible state | Meaning |
|---|---|
| **Student agreement pending** | Draft; the student has not accepted |
| **Awaiting inscription** | Agreement complete; the Registrar's Office is pending |
| **Enrolment pending** | Inscribed; no active attempt |
| **Submission pending** | Attempt `ENROLLED` |
| **Under review** | Attempt `UNDER_REVIEW` |
| **Approved for defence** | Attempt `APPROVED_FOR_DEFENCE` |
| **Defended** | Completed; retained temporarily |
| **Closed** | Cancelled, rejected, or expired; not shown |

Committee designation and defence scheduling run in parallel once the thesis is
enrolled. A confirmed appointment does not replace the visible state; it is
shown in the Defence column.

##### Groups and columns

| Group | Visible states |
|---|---|
| Agreement and inscription | Student agreement pending; Awaiting inscription |
| Enrolment and submission | Enrolment pending; Submission pending |
| Under review | Under review |
| Approved for defence | Approved for defence |
| Defended | Defended — temporary |
| Closed | Cancelled/rejected/expired — not shown |

Each row shows separate **Committee** and **Defence** columns:

- Committee: **Appointed / Not appointed**.
- Defence: **Not scheduled / Confirmed**, with date, time, and room when known.
  Provisional appointments are not shown to teachers.
- Co-advisors use the real visible state; the role label distinguishes them.

##### Defended retention

- All defended theses use the same retention rule.
- Start: the confirmed defence appointment date.
- End: defence date + `theses.defended_retention_days`.
- Default `30`; range `0–365`; `0` removes at the defence date.
- Fallback when no appointment date exists: the call's defence window end plus
  the same period.
- After retention: remove from `/theses-in-progress`; the thesis remains
  reachable through the original topic/thesis path.
- The setting is a system setting in the existing foundation settings surface
  and is audited.

##### Deferred

- The future action to allow the defence of a submitted thesis and any
  **Needs your action** group belong to the defence phase.

#### Implementation — 2026-11-23

- Added one `visible_state` to the thesis detail and progress read models: Student agreement pending, Awaiting inscription, Enrolment pending, Submission pending, Under review, Approved for defence, Defended, or Closed.
- `/theses-in-progress` now groups by Agreement and inscription, Enrolment and submission, Under review, Approved for defence, and Defended. Closed theses are omitted from the teacher list.
- Replaced the raw-status and inscription columns with the visible state, Committee, and Defence columns; each row ends with a thesis-access icon to `/theses/{id}`.
- The progress read model now batches the current attempt, active committee and member count, and confirmed defence appointment.
- Added the `theses.defended_retention_days` foundation setting, default 30, range 0–365, audited through the settings surface. A defended thesis remains visible until the confirmed defence date plus the retention period; the call defence-window end is the fallback.
- Updated the shared thesis detail state badge and note to use the same visible state.

#### Verification

- `make check` passed: 303 backend tests (1 skipped), 87.59% coverage; 271 frontend tests across 47 files; lint, typecheck, schema, OpenAPI/client drift, and the production build are clean.
- `make visual` passed 31 tests at 390 px and 1440 px; 3 desktop-only tests were skipped on mobile as designed.
- No database migration is required; the overview fields are computed from existing attempts, committees, appointments, slots, rooms, and calls, and the retention value is stored as a foundation setting.

### Observation 10 — Opening a scheduling run silently unlocks **Confirm plan**

- **Status:** Implemented — 2026-11-23.

#### Original report

> In `/scheduling` → “Scheduling runs”, pressing **Open** makes **Confirm plan**
> available. Does it make sense?

#### Assessment

**Confirmed: the dependency is confusing and the current behaviour does not
express a clear review gate.**

- A completed run row already shows **Confirm plan**, but the button is
  disabled until that row has been opened and its detail has loaded:
  `run.id === selectedRunId && selectedRun`.
- Nothing explains why the row action is disabled or that **Open** is the
  prerequisite. **Open** reads as a view action, not as a state change.
- The opened run panel shows a second **Confirm plan** button for the same
  operation. The duplication makes the row action look like a shortcut that is
  broken.
- Opening the run does not prove that the plan was reviewed. A clerk can press
  **Open** and confirm immediately.
- The run summary already carries the run `version`, and the confirmation
  endpoint only needs the run id and version, so loading the detail is not a
  technical prerequisite for confirmation.
- The row condition only checks `COMPLETED`. It does not check that the run
  still has provisional appointments to confirm, so the action can remain
  visible when the backend will reject it with
  `APPOINTMENT_NOT_PROVISIONAL`.
- The selected-run detail query does not follow the run-list polling. A run can
  show `COMPLETED` in the list while its opened detail still says `PENDING` or
  `RUNNING`, leaving **Confirm plan** disabled or using a stale version.

#### Accepted direction — 2026-11-23

Option 1 was chosen: the review gate becomes explicit.

Two options were considered:

1. **Make the review gate explicit — preferred.** Rename **Open** to
   **Review plan**. Remove **Confirm plan** from the run row. Show the confirm
   action only inside the opened detail, for completed runs with at least one
   provisional appointment, with a short note to review the provisional
   appointments and diagnostics first. When there is nothing to confirm, state
   that explicitly.
2. **Make it a direct row action.** Keep **Confirm plan** in the row and enable
   it for completed runs without requiring **Open**. Fetch the latest detail
   and version when the action is chosen, then show the existing confirmation
   dialog. Explain any unavailable state.

Either option should:
- refresh or invalidate the selected run while it is `PENDING` or `RUNNING`;
- avoid two competing confirmation entry points;
- use the latest run version;
- hide or explain the action when no provisional appointments remain.

#### Implementation — 2026-11-23

- Renamed **Open** to **Review plan** and removed **Confirm plan** from the run
  row.
- **Confirm plan** now appears only inside the opened detail, for completed runs
  with at least one provisional appointment, with a review hint.
- Pending or running runs state that confirmation becomes available when they
  complete; failed or infeasible runs state that only a completed run can be
  confirmed; completed runs with no provisional appointments say so explicitly.
- The confirmation dialog counts the provisional appointments that will become
  firm, not all assigned appointments.
- The selected run detail refreshes while it is pending or running, so its
  status and version track the run list.

#### Decision

The review-gated detail action was chosen. Opening the detail is the review
step; no additional acknowledgement is required.

#### Verification

Verified by the P27 confirmation regression and `make visual`; `make check` passed: 303 backend tests (1 skipped), 87.60% coverage, and 272 frontend tests across 47 files.
