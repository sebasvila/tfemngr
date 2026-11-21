# bugs-006 — Scheduling navigation and teacher defence date missing

- **Phase:** 2
- **Type:** Bug report
- **Status:** Implemented
- **Opened:** 2026-11-21
- **Reported by:** Project owner
- **Related:** [route metadata](../../../frontend/src/app/routeMeta.ts); [layout](../../../frontend/src/components/Layout.tsx); [primary navigation](../../../frontend/src/components/layout/PrimaryNavigation.tsx); [layout model](../../../frontend/src/components/layout/layoutTypes.ts); [my defence page](../../../frontend/src/pages/MyDefencePage.tsx); [date formatting](../../../frontend/src/i18n/format.ts); [P2.7 tests](../../../frontend/src/pages/P27.test.tsx); [bugs-005](bugs-005.md); [plan.md](plan.md) §4 P2.7/P2.9
- **Applied:** 2026-11-21
- **Verification:** Frontend lint and typecheck pass; 260 frontend tests pass; visual suite 29 passed, 3 skipped at 390 and 1440 px; CI `44939293117` passed Backend, Frontend, PostgreSQL, and Containers; secret scan `44939293047` passed.

## Original report

> in fixture clerk-review, clerkadmin nor clerk have ant page to view or manage appointments. Check

> Using ordinary-single fixture, teacher3 /my-defence do not shows any date at all, but must show a confirmed defence.

> Using ordinary-single fixture, teacher1 /my-defence do not shows any date at all, but must show a confirmed defence for a thesis teacher1 advises.

> Using ordinary-single fixture, clerkadmin do not view any run neither appointment in /scheduling.

## Assessment

**Confirmed for the navigation entry, not for the page itself.** There are
four separate observations:

1. **`clerk-review` is implemented, but it is not the cause.** P2.9 now
   implements all catalogue scenarios, including `clerk-review`. The missing
   navigation entry affects the implemented pages and is independent of the
   fixture data.
2. **The implemented scheduling and committee-review pages have no rail
   entries.** The pages and routes exist, and authorized roles can open them by
   direct URL, but the navigation model never renders the links.
3. **`/my-defence` does not render the confirmed date for teachers.** The
   backend returns the appointment for both a committee member (`teacher3`) and
   an advisor (`teacher1`), but the page shows no date.
4. **`/scheduling` initially shows the additional call, which has no schedule.**
   The backend returns the ordinary-call run and confirmed appointment to
   `clerkadmin`, but the page defaults to the first call in the reference list.
   The list is ordered by submission deadline descending, so `HV-ADD` is first
   and `HV-ORD` is second.

### Route and access state

- `/scheduling` is registered in `frontend/src/app/routes.tsx`.
- Its access list is `CLERK_ADMIN`, `CLERK_PLAIN`, `VICEDEAN`,
  `DEGREE_COORDINATOR`, and `SUPERUSER`.
- Its `ROUTE_META` entry already has a `nav` block with the same roles.
- `/committee-review` is registered and its access list is `VICEDEAN` and
  `SUPERUSER`; its `ROUTE_META` entry also has a `nav` block.

### Why the links do not appear

`Layout` computes `overviewReader`, `confidentialityReader`, `registrarReader`,
`foundationReader`, `adminReader`, and `settingsReader`, but does not compute a
reader for `/scheduling` or `/committee-review`.

`LayoutNavModel` in `frontend/src/components/layout/layoutTypes.ts` has no
fields for those readers. `PrimaryNavigation` therefore renders the oversight
group with only `/overview` and `/confidentiality`; it never renders
`/scheduling` or `/committee-review`.

Impact:

- `CLERK_ADMIN` and `CLERK_PLAIN` can view and manage appointments at
  `/scheduling`, but cannot discover the page from the rail.
- `VICEDEAN` and `DEGREE_COORDINATOR` also cannot discover `/scheduling`.
- `VICEDEAN` and `SUPERUSER` cannot discover `/committee-review`.
- The `ordinary-single` fixture's clerk walkthrough is impaired because the
  planner page is not reachable through normal navigation.
- The implemented `clerk-review` scenario has the same discoverability problem
  until this is fixed.
- `teacher3` and `teacher1` cannot see the confirmed defence date in
  `/my-defence`, although the backend returns it.
- `clerkadmin` sees an empty schedule on first load because `/scheduling`
  defaults to `HV-ADD`, which has no run or appointment in `ordinary-single`.
  Selecting `HV-ORD` shows the expected run and confirmed appointment.

This is the same class of rail omission as [bugs-005](bugs-005.md): route
metadata exists, but the manual navigation model was not extended.

### Second observation: teacher3 `/my-defence` date missing

**The fixture data and the backend projection are present.** With
`ordinary-single`, `teacher3` is the committee president and
`SchedulingService.list_my_appointments` returns one `CONFIRMED` appointment
with `slot_date = 2026-12-21`, `start_time = 09:00`, and `end_time = 10:00`.
The missing date is therefore a frontend observation, not a fixture-data gap.

`/my-defence` renders the appointment table only from
`listMyDefenceAppointments`. When the endpoint returns the expected row, the
date cell calls `formatSchoolDate(appointment.slot_date, locale)` and the time
subtitle calls `formatClock(appointment.start_time)`. The existing P2.7 teacher
test checks that the thesis title appears, but it does not assert the formatted
date or time. The fault is likely in the teacher page path or in the date cell
rendering, and a regression test is missing.

### Third observation: teacher1 `/my-defence` date missing

**The backend projection also includes the supervisor view.** With
`ordinary-single`, `teacher1` is the thesis advisor. The
`SchedulingService.list_my_appointments` supervisor branch returns the same
`CONFIRMED` appointment with date `2026-12-21`, 09:00–10:00. The missing date is
therefore the same frontend rendering problem seen by a committee member, now
reproduced for an advising teacher.

This extends the second observation: the `/my-defence` appointment table must
render the date and time for both committee members and supervisors. The
existing P2.7 teacher test covers a committee member only, so the supervisor
projection path has no date assertion.

### Fourth observation: `/scheduling` defaults to the empty additional call

**The data is present for `clerkadmin`.** The ordinary-single fixture creates
`HV-ORD` and `HV-ADD`; the completed run and confirmed appointment belong to
`HV-ORD`. `SchedulingService.list_runs` and `list_appointments` return them to a
clerk administrator.

`SchedulingPage` chooses `calls[0]` when no call has been selected. The
reference list orders calls by submission deadline descending, so `HV-ADD`
(the later additional call) is first. `HV-ADD` has no scheduling run or
appointment in `ordinary-single`, so the page renders an empty schedule until
the user selects `HV-ORD`. This is a default-selection bug, not an access or
fixture-data bug.

## Resolution

- `Layout` now computes `schedulingReader` and `committeeReviewReader` from the
  existing route metadata, and `PrimaryNavigation` renders both links in the
  oversight group. The role contract is unchanged.
- `SchedulingPage` now defaults to the ordinary call when no call is selected,
  instead of the first reference row. The call selector still exposes the
  additional call.
- `MyDefencePage` query keys now include the signed-in user, and the page
  refetches on mount. This prevents an empty or stale projection from another
  account or an earlier fixture state being reused.
- P2.7 and shell tests now assert the scheduling rail links, the ordinary-call
  default, and the formatted defence date and time for teacher and student
  views.

## Fix

Do not change the route access lists. Restore the intended rail entries:

- Add `schedulingReader` and `committeeReviewReader` to `LayoutNavModel`.
- Compute them in `Layout` with `canSeeNav` against the existing route metadata.
- Render both links in the oversight group of `PrimaryNavigation`, including
  them in the group condition so the group label appears when only one of them
  is visible.
- Keep `/scheduling` visible to `CLERK_ADMIN`, `CLERK_PLAIN`, `VICEDEAN`,
  `DEGREE_COORDINATOR`, and `SUPERUSER`; keep `/committee-review` visible to
  `VICEDEAN` and `SUPERUSER`.
- Add route-metadata tests and a rail-rendering test covering clerk, clerk
  admin, vice-dean, coordinator, superuser, teacher, and student.
- Run `make check` and `make visual` at 390 and 1440 px.

For the `/my-defence` date:

- Do not change the fixture or the backend projection first; confirm the
  `/api/v1/me/defence-appointments` response for `teacher3` contains
  `slot_date`, `start_time`, and `end_time`.
- Inspect the teacher rendering path in `MyDefencePage` and the date/clock
  formatting helpers for a missing or malformed value.
- Add a P2.7 test that signs in as a committee-member teacher, returns the
  confirmed appointment, and asserts the formatted date and time cell.
- Add the same assertion for an advising teacher (`teacher1`), covering the
  supervisor projection branch.
- Keep the student and teacher projections distinct; do not expose provisional
  appointments to either role.
- Run `make check` and `make visual` at 390 and 1440 px.

For the `/scheduling` default:

- Confirm `/api/v1/defence-calls` returns both calls and that `HV-ORD` has the
  completed run and confirmed appointment for `clerkadmin`.
- Change the default call selection so `/scheduling` opens on the ordinary call,
  the call with an active/recent run, or the last selected call, rather than the
  first reference row. Do not hide the additional call from the selector.
- Add a P2.7 test that loads `/scheduling` as `clerkadmin` in the
  `ordinary-single` state and asserts the run and appointment are visible
  without manually changing the call.
- Keep the call selector so clerks can inspect the additional call.
- Run `make check` and `make visual` at 390 and 1440 px.

## Verification

Implemented 2026-11-21. Frontend lint and typecheck pass; the full frontend suite
passes 260 tests, including the new rail, scheduling-default, and defence-date
assertions. The visual suite passes 29 tests and skips 3 at 390 and 1440 px.
CI `44939293117` passed Backend, Frontend, PostgreSQL, and Containers; secret
scan `44939293047` passed.

## Follow-ups

- `clerk-review` is implemented, but its clerk walkthrough remains affected by
  this open bug. The scenario is not the cause and should not be used to block
  or expand the bug fix.
- This is a P2.7 rail regression. It does not add P2.9 scope, but the P2.9
  `ordinary-single` clerk walkthrough depends on the scheduling page being
  discoverable.
- No plan amendment is needed if the fix only restores the existing route
  contract.
- The `/my-defence` date observation is a P2.7 teacher-view regression. It is
  independent of the navigation omission but affects the same `ordinary-single`
  walkthrough. It affects both committee members (`teacher3`) and supervisors
  (`teacher1`). Keep the backend projection and fixture unchanged unless the
  response is proven wrong.
- The `/scheduling` empty-first-load observation is also a P2.7 UI defect. It
  does not require backend or fixture changes; it requires a better default call
  selection and a regression test.
