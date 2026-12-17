# bugs-009 — Phase 2 read-model and oversight-navigation findings

- **Phase:** 2
- **Type:** Bug report (multi-observation)
- **Status:** Solved — observations 1–5 solved 2026-12-17.
- **Opened:** 2026-12-17
- **Reported by:** Volume baseline review
- **Related:** [bugs-008 observation 6](bugs-008.md#observation-6--realistic-volume-fixture-and-human-performance-test); [plan-amend-007](plan-amend-007-volume-fixture.md); [volume baseline record](../../operations/volume-baseline.md); [volume fixture guide](../../operations/volume-fixtures.md)
- **Applied:** 2026-12-17
- **Verification:** `make check`; `make visual`; `make volume-baseline`

<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 5 | 2026-12-17 | Closed bugs-009: marked observations 1, 4, and 5 solved with batched scheduling appointment reads, SQL-pushed overview and committee-defence projections, and the vice-dean/superuser Confidentiality rail counter; recorded regression coverage and refreshed volume baseline. | — |
| 4 | 2026-12-17 | Made the human role walk informal and optional rather than a formal step or acceptance prerequisite. | — |
| 3 | 2026-12-17 | Marked Observation 2 solved with the batched teacher request-inbox projection, regression coverage, and updated volume baseline. | — |
| 2 | 2026-12-17 | Marked Observation 3 solved with the shared batched single-thesis read model and bounded query-count regression coverage. | — |
| 1 | 2026-12-17 | New document. Recorded the Phase 2 read-model and oversight-navigation findings from the volume baseline. | — |

## Purpose

Collect the read-model query-count and read-performance findings from the first
realistic-volume diagnostic baseline, together with related oversight-navigation
gaps. These findings are separate from the Observation 6 fixture, UI-truncation
remediation, and informal optional human-walk
observations.

The baseline is diagnostic, not a pass/fail gate. Fixes require an explicit
owner order. The source measurements and full probe results are in
[volume-baseline.md](../../operations/volume-baseline.md).

## Observations

### Observation 1 — Scheduling appointment reads perform per-row queries

- **Status:** <mark class="revision">Solved — implemented 2026-12-17; scheduling appointment pages and run detail use batched reads with query-count regression coverage.</mark>
- **Reported by:** Volume baseline review
- **Surface:** `GET /api/v1/defence-calls/{call_id}/appointments`,
  `GET /api/v1/scheduling-runs/{run_id}`,
  `GET /api/v1/defence-calls/{call_id}/appointments?state=PROVISIONAL`, and the
  scheduling read helpers.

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

<div class="revision">

Implemented:

- Added batched appointment read helpers in `SchedulingService` that load
  attempts, theses, students/persons, committees, slots, rooms, and calls once
  per appointment page or run detail instead of once per row.
- Kept the response shape, filtering, pagination, and authorization behavior
  unchanged.
- Added query-count regression coverage comparing one-row and 50-row
  appointment pages, including the provisional filter and scheduling-run
  detail.

</div>

#### Verification

<div class="revision">

Verified 2026-12-17:

- Full backend test suite, Ruff, and Mypy passed.
- `make volume-baseline`: a 50-row appointment page uses **15 SQL statements**
  instead of **309**; median API latency is about 37–40 ms for the first page
  and provisional filter.
- `tests/test_query_counts.py` guards the bounded appointment and scheduling-run
  detail reads.

</div>

#### Follow-ups

<div class="revision">

- Keep the bounded query-count coverage when adding new scheduling read
  fields or embedded run details.
- The combined `/api/v1/scheduling-console` endpoint and rail chunk/data
  prefetch address the browser route waterfall separately from this query
  fan-out.

</div>

### Observation 2 — Teacher request inbox has query fan-out

- **Status:** Solved — implemented 2026-12-17; the teacher request inbox uses a batched page projection with query-count regression coverage.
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

Implemented:

- Added a batched `TopicRequestReadContext` and `_request_reads()` in
  `ThesisService.list_requests()` for topics, degrees, latest theses per
  `(topic_id, student_id)`, students/persons, and registrar rejections.
- Added batch helpers for degrees and latest theses per topic/student pair, and
  preserved single-row request responses and authorization behavior.
- Added query-count regression coverage comparing 1 vs 25 pending teacher-inbox
  rows.

#### Verification

Verified 2026-12-17:

- Full backend test suite, Ruff, and Mypy passed.
- `make volume-baseline`: teacher pending inbox **72 → 17 queries** for 12
  requests; query count is now constant for non-empty pages (0 rows = 12,
  1 row = 17, 12 rows = 17).
- Median API latency improved from about 54 ms to 29 ms.

#### Follow-ups

- The home teacher pending queue uses the same `/api/v1/topic-requests`
  endpoint and projection, so it shares the batched read path; no separate
  summary projection remains open.

### Observation 3 — `/my-thesis` and other self-scoped reads use high constant query counts

- **Status:** Solved — implemented 2026-12-17; `/my-thesis` and `/theses/{id}` now share the batched `ThesisReadContext` with regression coverage.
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

Implemented:

- Added a shared `ThesisReadContext` for `_thesis_read()` so `/my-thesis` and
  `/theses/{id}` batch supervisors and people, agreement, student/profile,
  areas, registrar events, attempts, committee members/teachers, defences,
  slots, rooms, and calls.
- Removed duplicate read paths and short-circuited `/theses/{id}` authorization
  lookups while preserving the response contract and role-based visibility.
- Added bounded query-count regression coverage for `/my-thesis` and
  `/theses/{id}`.
- Reassessed the related self-scoped reads after Observation 1:
  `/me/defence-appointments` is bounded at 19–20 queries and `/me/committees`
  at about 21–22 queries for expected teacher volumes; teacher `/topics` already
  had bounded query-count coverage.

#### Verification

Verified 2026-12-17:

- Full backend test suite, Ruff, and Mypy passed.
- `make volume-baseline`: `student.my-thesis` **34 → 20 queries**, median API
  latency about 45 ms → 26 ms.
- Query-count regression coverage: `GET /api/v1/my-thesis` 20 queries; student
  and teacher `GET /api/v1/theses/{id}` 20 and 23 queries.

#### Follow-ups

- `/api/v1/my-thesis` and `/api/v1/theses/{id}` now share the batched
  `ThesisReadContext`; keep the bounded query-count regression coverage when
  adding new thesis read sections.

### Observation 4 — Overview and committee-defence process full scopes per request

- **Status:** <mark class="revision">Solved — implemented 2026-12-17; filters, totals, summaries, options, sorting, and pages are pushed into SQL and related context loads only the returned page.</mark>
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

<div class="revision">

Implemented:

- Pushed overview search, degree, confidentiality, call/term, visible-state,
  committee, appointment, and coordinator degree-scope filters into database
  queries.
- Moved sorting, totals, summary counts, filter options, and page slicing to
  database queries or aggregates rather than deriving them from every row in
  Python.
- Loaded related overview context only for the returned page while preserving
  the response contracts and bounded query-count tests.
- Standardized UI overview pages on 50-row server-paged requests and regenerated
  the OpenAPI document and client.

</div>

#### Verification

<div class="revision">

Verified 2026-12-17:

- Full backend test suite, Ruff, Mypy, OpenAPI drift check, and frontend suite
  passed.
- Filtering and work-bound tests cover search, degree, confidentiality,
  call/term, visible-state, and committee-defence filters and later pages.
- `make volume-baseline`: topics overview 39 ms / 18 queries; theses overview
  first page 116 ms / 36 queries; filtered theses search 118 ms / 36 queries;
  committee-defence first and later pages 136 / 116 ms / 28 queries.
- Browser rows are now 50 per page; `/overview` measured 492 ms and
  `/committee-defence` 538 ms on the refreshed baseline.

</div>

#### Follow-ups

<div class="revision">

- Keep the automated volume baseline diagnostic; do not turn these timings into
  hard CI thresholds without a separate performance-programme decision.
- Revisit a materialized read model only if the bounded SQL projection no
  longer meets the target at larger history volumes.

</div>

### Observation 5 — Vice-dean rail Confidentiality link lacks the pending counter

- **Status:** <mark class="revision">Solved — implemented 2026-12-17; the Confidentiality rail entry shows the pending count for vice-deans and superusers.</mark>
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

<div class="revision">

Implemented:

- Added a minimal pending-confidentiality count query in `Layout.tsx` using
  `GET /api/v1/confidentiality-requests?status=PENDING&limit=1` when the
  confidentiality queue is available to the actor.
- Added the count to `LayoutNavModel` and rendered the shared `.nav-count`
  beside the `/confidentiality` rail label when the count is greater than zero.
- Reused the confidentiality query cache and invalidation so deciding a request
  updates the rail count.
- Added shell coverage for the vice-dean and superuser count, the hidden zero
  state, and denial for roles without the confidentiality queue.

</div>

#### Verification

<div class="revision">

Verified 2026-12-17:

- Full backend and frontend test suites, Ruff, Mypy, and frontend type check
  passed.
- `frontend/src/Shell.test.tsx` covers the visible count, hidden zero state, and
  role gating for the Confidentiality rail entry.

</div>

#### Follow-ups

<div class="revision">

- Keep the shared title-adjacent `.nav-count` placement used by the other rail
  counters.
- Superusers use the same confidentiality count because they share the same
  queue access.

</div>
