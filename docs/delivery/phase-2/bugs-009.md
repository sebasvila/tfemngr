# bugs-009 — Phase 2 read-model and oversight-navigation findings

- **Phase:** 2
- **Type:** Bug report (multi-observation)
- **Status:** Open — findings recorded; no fix ordered
- **Opened:** 2026-12-17
- **Reported by:** Volume baseline review
- **Related:** [bugs-008 observation 6](bugs-008.md#observation-6--realistic-volume-fixture-and-human-performance-test); [plan-amend-007](plan-amend-007-volume-fixture.md); [volume baseline record](../../operations/volume-baseline.md); [volume fixture guide](../../operations/volume-fixtures.md)
- **Applied:** —
- **Verification:** —

## Purpose

Collect the read-model query-count and read-performance findings from the first
realistic-volume diagnostic baseline, together with related oversight-navigation
gaps. These findings are separate from the Observation 6 fixture, UI-truncation
remediation, and human walk closure.

The baseline is diagnostic, not a pass/fail gate. Fixes require an explicit
owner order. The source measurements and full probe results are in
[volume-baseline.md](../../operations/volume-baseline.md).

## Observations

### Observation 1 — Scheduling appointment reads perform per-row queries

- **Status:** Open — confirmed by the volume baseline; no fix ordered.
- **Reported by:** Volume baseline review
- **Surface:** `GET /api/v1/defence-calls/{call_id}/appointments`,
  `GET /api/v1/scheduling-runs/{run_id}`, and the scheduling read helpers.

#### Assessment

**Confirmed.** The baseline measured **309 SQL statements for one 50-row
appointment page** (about six per appointment). The count is consistent for the
unfiltered page and the state-filtered provisional page.

`SchedulingService._appointment_read()` performs per-appointment lookups for
the attempt, thesis, slot, room, and student, and student/person resolution can
issue additional reads. `list_appointments()` calls that helper once for every
returned row, and `_run_appointments()` uses the same helper for the
appointments embedded in a scheduling-run detail. The number of queries
therefore grows with the number of rows in the page or run snapshot.

The scheduling route was also among the slowest browser routes in the
diagnostic baseline (about 0.9 seconds first render); it is not safe to say the
query fan-out alone caused that time, but the fan-out is a concrete backend
improvement candidate.

#### Fix

Not ordered. Candidate scope:

- Load attempts, theses, slots, rooms, students, and their person rows in
  batched maps once per page or run instead of per appointment.
- Keep the response shape and authorization unchanged.
- Add a query-count regression test that compares one row with many rows and
  checks that the count does not grow proportionally to the page.
- Re-run `make volume-baseline` and compare the scheduling probes.

#### Verification

Pending. No fix has been applied.

#### Follow-ups

- Confirm whether there are additional per-row reads in `list_my_appointments`
  or other scheduling read surfaces.
- Keep the existing scheduling diagnostic baseline as the comparison record.

### Observation 2 — Teacher request inbox has query fan-out

- **Status:** Open — measured by the volume baseline; no fix ordered.
- **Reported by:** Volume baseline review
- **Surface:** Teacher request inbox and the related pending-request projection.

#### Assessment

**Confirmed.** The baseline measured **72 SQL statements for 12 pending
requests** on the teacher inbox probe. That is substantially more than a bounded
page read and suggests per-row subject or related-record resolution in the
request read path. The full query trace still needs to be inspected to pin the
exact helper.

This is lower severity than Observation 1, but it is a growth risk: the teacher
inbox currently returns a bounded page and still performs about six statements
per request.

#### Fix

Not ordered. Candidate scope:

- Profile the teacher request-inbox read path and identify the per-row queries.
- Batch student, degree, topic, owner, and related-record lookups where needed.
- Derive pending counts from the API total/status counts rather than making the
  page projection more expensive.
- Add a query-count regression test for the request inbox.

#### Verification

Pending. No fix has been applied.

#### Follow-ups

- Check the home pending-queue summary queries after the inbox path is
  optimized; they share the request data but may have a different projection.

### Observation 3 — `/my-thesis` and other self-scoped reads use high constant query counts

- **Status:** Open — measured by the volume baseline; no fix ordered.
- **Reported by:** Volume baseline review
- **Surface:** `/api/v1/my-thesis`, `/me/defence-appointments`,
  `/me/committees`, and teacher topic reads.

#### Assessment

**Confirmed.** The baseline measured **34 SQL statements for `/my-thesis`**,
46 for `/me/defence-appointments`, 22 for `/me/committees`, and 28 for the
teacher `/topics` probe.

`/my-thesis` is the clearest single-record case: `_thesis_read()` resolves
supervisors and people, agreement, student, areas, registrar rejection and
confirmation events, the current attempt, committee, and defence in a series of
separate reads. This is a constant per-thesis cost rather than a per-row fan-out,
but it is high for one record and will grow if more sections are added.

`/me/defence-appointments` may share some of the per-appointment read cost
described in Observation 1 and should be reassessed after that helper is
batched.

#### Fix

Not ordered. Candidate scope:

- Prefetch or batch the single-thesis projection into fewer reads while
  preserving the response contract and role-based visibility.
- Review the self-scoped defence and committee projections together with
  Observation 1.
- Add query-count regression coverage for `/my-thesis` and the self-scoped
  reads.
- Keep this lower priority than the scheduling appointment fan-out unless the
  human walk or later production measurements show user-visible impact.

#### Verification

Pending. No fix has been applied.

#### Follow-ups

- Decide whether `/api/v1/my-thesis` and `/api/v1/theses/{id}` should share the
  same prefetched read model in a later optimization.

### Observation 4 — Overview and committee-defence process full scopes per request

- **Status:** Open — measured by the volume baseline; no fix ordered.
- **Reported by:** Volume baseline review
- **Surface:** `/api/v1/tfe-overview/topics`,
  `/api/v1/tfe-overview/theses`, and
  `/api/v1/tfe-overview/committee-defence`.

#### Assessment

**Confirmed as a read-model scaling issue, not a query-count fan-out.**
Query counts are bounded and modest: about 18 statements for the topics
overview, 31 for the theses overview, and 26 for committee-defence.
`tests/test_query_counts.py` also asserts that the thesis overview query count
does not grow with the row count.

The issue is the amount of work performed per request:

- `ThesisService.list_overview()` loads **all** non-cancelled theses in scope
  with `limit=None` and `offset=0`, builds the full overview context and all
  row DTOs, then performs search, degree, confidentiality, call/term, and
  visible-state filtering in Python and slices the requested page at the end.
- `CommitteeDefenceService.list_overview()` selects all non-cancelled theses,
  filters by coordinator degree scope in Python, loads the full context for all
  of them, builds every row, filters/sorts and computes summaries in Python,
  then slices the requested page.

The page size therefore does not bound server work. Each request, filter, or
later page still processes the full scope. At the baseline 320 theses this
produced **190–235 ms API latency** and browser route times of roughly 0.5–1
second for `/overview` and `/committee-defence`. This is a scaling risk for
history or a larger dataset rather than a demonstrated failure at the current
volume.

#### Fix

Not ordered. Candidate scope:

- Push overview search, degree, confidentiality, call/term, visible-state,
  committee, appointment, and degree-scope filters into the database query.
- Push sorting, totals, summary counts, and filter options to database
  aggregates or a scoped projection rather than deriving them from all rows in
  Python.
- Load related context only for the returned page (or use a denormalized
  read-model projection if the joins remain expensive).
- Keep the response contracts and the current bounded query-count tests.
- Re-run `make volume-baseline` and compare API latency, query count, and
  browser route times, including later-page and filter probes.

#### Verification

Pending. No fix has been applied.

#### Follow-ups

- Decide whether the overviews should remain continuous-table endpoints with
  `limit`/`offset` or move to a materialized read model if database filtering
  alone does not meet the target.
- Keep the automated baseline diagnostic; do not turn these timings into hard
  CI thresholds without a separate performance-programme decision.

### Observation 5 — Vice-dean rail Confidentiality link lacks the pending counter

- **Status:** Open — confirmed against the current rail; no fix ordered.
- **Reported by:** Project owner
- **Surface:** Authenticated sidebar/rail link `/confidentiality` for vice-deans
  and the superuser; the pending confidentiality queue.

#### Assessment

**Confirmed.** `/confidentiality` is available to `VICEDEAN` and `SUPERUSER`,
and the page itself loads the pending queue through
`GET /api/v1/confidentiality-requests?status=PENDING`, whose response includes
`total`. The rail already shows pending counters for the request inbox,
committee service, committee review, and committee replacements, but the
confidentiality link renders only its icon and label.

`Layout.tsx` has no confidentiality pending-count query, `LayoutNavModel` has no
corresponding field, and `PrimaryNavigation.tsx` renders no `.nav-count` beside
`nav.confidentiality`. A vice-dean therefore cannot see from the rail that
pending confidentiality requests are waiting for review.

#### Fix

Not ordered. Candidate scope:

- Query the pending confidentiality total in `Layout.tsx` when
  `confidentialityReader` is enabled, using a minimal page (`limit=1`) or a
  dedicated count query.
- Add the count to `LayoutNavModel` and render the shared `.nav-count` beside the
  `/confidentiality` rail label when the count is greater than zero.
- Reuse the existing confidentiality query cache/invalidation so deciding a
  request updates the rail count.
- Add shell coverage for the vice-dean count, the hidden zero state, and denial
  for roles without the confidentiality queue.

#### Verification

Pending. No fix has been applied.

#### Follow-ups

- Keep the same title-adjacent counter placement used by the other rail
  counters.
- Confirm whether the superuser should see the same count; the current access
  matrix gives the superuser the same confidentiality queue access.
