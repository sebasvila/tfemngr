<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 6 | 2026-12-20 | Recorded the measured P3.6 baseline at schema head `0043_dossier_access_deadlines_reminders` (29 API probes, 13 browser routes, hard thresholds, artifacts); retained P2 timings as historical. | — |
| 5 | 2026-12-17 | Made the human role walk informal and optional rather than a formal step or acceptance prerequisite. | — |
| 4 | 2026-12-17 | Fixed the UI baseline visibility measurement, added rail chunk/data prefetch, added combined committee/scheduling console endpoints, and refreshed API and browser data. | — |
| 3 | 2026-12-17 | Refreshed the diagnostic baseline after the read-model query fixes and 50-row overview pages; updated API, browser, and findings data. | — |
| 2 | 2026-12-17 | Linked the read-model query and scaling findings to bugs-009; the human walk remains a Phase 2 acceptance prerequisite. | — |
| 1 | 2026-12-17 | New document. Recorded the first diagnostic API and browser baseline for the realistic-volume stack. | — |

# Volume baseline record — 2026-12-17

- **Type:** Diagnostic baseline, not a pass/fail gate
- **Stack:** isolated `tfemngr-volume`, generated with default seed `20261217`, anchor `2026-12-17`, scale `1`
- **Schema head:** `0039_topic_request_access`
- **Data:** 320 theses, 224 peak call, 60 teachers, 360 students, 500 topics, 432 requests, 324 committees, 320 active appointments; SQLite database file about 6.1 MB
- **Commands:** `make volume-baseline`
- **Raw artifacts (not committed):** `build/volume/api-baseline.json`, `build/volume/ui-baseline.json`, `build/volume/manifest.json`
- **Related:** [volume fixture guide](volume-fixtures.md); [plan-amend-007](../delivery/phase-2/plan-amend-007-volume-fixture.md); [bugs-009](../delivery/phase-2/bugs-009.md)

## P3.6 measured baseline — 2026-12-20

<div class="revision">

- **Type:** P3.6 acceptance baseline with fixed hard thresholds (a probe error, query-ceiling breach, or latency/browser-budget breach exits non-zero)
- **Stack:** isolated `tfemngr-volume`, default seed `20261217`, anchor `2026-12-20`, scale `1`
- **Schema head:** `0043_dossier_access_deadlines_reminders`
- **Data:** 320 theses, 224 peak call, 60 teachers, 360 students, 500 topics, 432 requests, 324 attempts/committees, 42 submissions, 52 versions, 62 stored file objects, 24 active dossier grants, 316 active appointments, 8 cancelled appointments; SQLite database `6,836,224` bytes
- **Commands:** `make volume-up`; `make volume-verify` (`92/92 checks passed`); `make volume-baseline`
- **Raw artifacts (not committed):** `build/volume/api-baseline.json`, `build/volume/ui-baseline.json`, `build/volume/manifest.json`
- **Thresholds:** every API probe HTTP 200, median ≤ 1000 ms, max of three repetitions ≤ 3000 ms, query counts within spec-005 ceilings (P2 probes ≤ 40); browser route time ≤ 2000 ms, total long-task duration ≤ 500 ms, max single long task ≤ 300 ms, JS heap observation ≤ 100 MiB, and no page/HTTP errors

### API probes (29)

| Probe | Median | Max (3 reps) | Queries / ceiling | Result | Status |
|---|---:|---:|---:|---|---|
| `vice.overview.topics.first-page` | 53 ms | 367 ms | 18 / 40 | 100 of 140 | passed |
| `vice.overview.topics.second-page` | 38 ms | 38 ms | 18 / 40 | 40 of 140 | passed |
| `vice.overview.topics.filtered` | 36 ms | 38 ms | 18 / 40 | 4 of 4 | passed |
| `vice.overview.theses.first-page` | 128 ms | 166 ms | 36/39 / 40 | 100 of 320 | passed |
| `vice.overview.theses.search` | 110 ms | 312 ms | 36 / 40 | 87 of 87 | passed |
| `vice.overview.committee-defence.first-page` | 123 ms | 139 ms | 28 / 40 | 100 of 316 | passed |
| `vice.overview.committee-defence.later-page` | 112 ms | 144 ms | 28 / 40 | 100 of 316 | passed |
| `vice.committee.issues` | 29 ms | 40 ms | 18 / 40 | 14 of 14 | passed |
| `clerk.committees.calls` | 15 ms | 18 ms | 7 / 40 | 3 | passed |
| `clerk.committees.runs` | 18 ms | 23 ms | 10 / 40 | 1 of 1 | passed |
| `clerk.committees.first-page` | 40 ms | 48 ms | 15 / 40 | 50 of 224 | passed |
| `clerk.committees.second-page` | 40 ms | 44 ms | 15 / 40 | 50 of 224 | passed |
| `clerk.scheduling.runs` | 27 ms | 32 ms | 9 / 40 | 1 of 1 | passed |
| `clerk.scheduling.appointments.first-page` | 38 ms | 50 ms | 15 / 40 | 50 of 224 | passed |
| `clerk.scheduling.appointments.provisional` | 39 ms | 41 ms | 15 / 40 | 50 of 140 | passed |
| `clerk.scheduling.rooms` | 18 ms | 23 ms | 8 / 40 | 7 of 7 | passed |
| `teacher.topics` | 63 ms | 88 ms | 28 / 40 | 25 of 53 | passed |
| `teacher.inbox.pending` | 28 ms | 31 ms | 17 / 40 | 12 of 12 | passed |
| `teacher.my-committees` | 32 ms | 37 ms | 22 / 40 | 11 of 11 | passed |
| `teacher.my-defence` | 35 ms | 41 ms | 20 / 40 | 27 of 27 | passed |
| `student.catalogue` | 43 ms | 45 ms | 25 / 40 | 25 of 73 | passed |
| `student.my-thesis` | 36 ms | 48 ms | 20 / 40 | — | passed |
| `student.my-defence` | 33 ms | 35 ms | 19 / 40 | 1 of 1 | passed |
| `teacher.approver.queue` | 37 ms | 61 ms | 15 / 25 | 25 of 30 | passed |
| `teacher.approver.review` | 32 ms | 42 ms | 25 / 35 | — | passed |
| `teacher.submission.status` | 25 ms | 32 ms | 15 / 15 | — | passed |
| `teacher.submission.versions` | 20 ms | 21 ms | 15 / 15 | 2 of 2 | passed |
| `teacher.dossier` | 39 ms | 82 ms | 32 / 35 | — | passed |
| `vice.access-log` | 29 ms | 31 ms | 14 / 20 | 3 of 3 | passed |

### Browser routes (13, 1440×900)

| Route | Route time | Table rows | Long tasks | Max long task | JS heap | Status |
|---|---:|---:|---:|---:|---:|---|
| `vice.overview` | 479 ms | 50 | 0 ms | 0 ms | ~9.5 MiB | passed |
| `vice.committee-defence` | 563 ms | 50 | 164 ms | 88 ms | ~9.5 MiB | passed |
| `clerk.committees` | 557 ms | 5 | 0 ms | 0 ms | ~9.5 MiB | passed |
| `clerk.scheduling` | 586 ms | 52 | 55 ms | 55 ms | ~9.5 MiB | passed |
| `teacher.requests` | 318 ms | 24 | 0 ms | 0 ms | ~9.5 MiB | passed |
| `teacher.theses-in-progress` | 390 ms | 53 | 0 ms | 0 ms | ~9.5 MiB | passed |
| `teacher.my-defence` | 511 ms | 10 | 0 ms | 0 ms | ~9.5 MiB | passed |
| `student.catalogue` | 324 ms | 25 | 0 ms | 0 ms | ~9.5 MiB | passed |
| `student.my-thesis` | 107 ms | 0 | 0 ms | 0 ms | ~9.5 MiB | passed |
| `teacher.approver-queue` | 298 ms | 25 | 0 ms | 0 ms | ~9.5 MiB | passed |
| `teacher.approver-review` | 293 ms | 0 | 0 ms | 0 ms | ~9.5 MiB | passed |
| `teacher.dossier` | 281 ms | 0 | 0 ms | 0 ms | ~9.5 MiB | passed |
| `vice.access-log` | 312 ms | 0 | 0 ms | 0 ms | ~9.5 MiB | passed |

### Findings

- All 29 API probes returned HTTP 200 and stayed within the configured query
  ceilings and latency budgets; the P2 theses overview probe reached 39
  queries against the 40-query P2 ceiling (the measured P2 maximum was 36 with
  +4 headroom), leaving one query of headroom in this run.
- The Phase 3 probes stayed within their ceilings: approver queue 15/25,
  approver review 25/35, submission status 15/15, submission versions 15/15,
  dossier 32/35, and access log 14/20.
- All 13 browser routes (including approver queue/review, committee dossier,
  and access log) completed below 2000 ms with long-task and heap observations
  within budget and no page/HTTP errors.
- No baseline threshold was raised and no new baseline defect was opened.

</div>

<mark class="revision">The remaining sections preserve the 2026-12-17 P2
diagnostic timing record; those timings are historical and are not the P3.6
thresholds.</mark>

This refreshed run is diagnostic. It was executed after the read-model query
fixes, 50-row overview pages, UI baseline measurement fix, rail prefetch, and
combined console endpoints. Timings depend on the host and container cache;
compare repeat runs as trends rather than enforcing the numbers below as
thresholds.

## 1. API baseline

Median wall-clock latency from the host through the web edge to the API, with
SQL statement counts measured per request by the development/test query-count
header. Three repetitions per probe. API probes request 100 rows (`limit=100`);
the browser overview pages request 50 rows per page.

| Probe | Median | Queries | Result |
|---|---:|---:|---|
| `vice` `/tfe-overview/topics` first page | 39 ms | 18 | 100 of 140 |
| `vice` `/tfe-overview/topics` second page | 34 ms | 18 | 40 of 140 |
| `vice` `/tfe-overview/topics` degree+confidentiality filter | 33 ms | 18 | 4 of 4 |
| `vice` `/tfe-overview/theses?scope=ALL` first page | 116 ms | 36 | 100 of 320 |
| `vice` `/tfe-overview/theses?scope=ALL&search=sistemes` | 118 ms | 36 | 87 of 87 |
| `vice` `/tfe-overview/committee-defence` first page | 136 ms | 28 | 100 of 320 |
| `vice` `/tfe-overview/committee-defence` later page | 116 ms | 28 | 100 of 320 |
| `vice` `/committee-issues` | 31 ms | 18 | 14 of 14 |
| `clerk` `/committee-calls` | 16 ms | 7 | 3 calls |
| `clerk` `T2-ORD` committee runs | 18 ms | 10 | 1 run |
| `clerk` `T2-ORD` committees first/second page | 40 / 40 ms | 15 | 50 of 224 |
| `clerk` `T2-ORD` scheduling runs | 16 ms | 9 | 1 run |
| `clerk` `T2-ORD` appointments first page | 37 ms | 15 | 50 of 224 |
| `clerk` `T2-ORD` provisional appointments | 40 ms | 15 | 50 of 140 |
| `clerk` `/rooms` | 15 ms | 8 | 7 rooms |
| `teacher` `/topics` | 46 ms | 28 | 25 of 53 |
| `teacher` teacher inbox pending requests | 32 ms | 17 | 12 of 12 |
| `teacher` `/me/committees` | 29 ms | 22 | 13 of 13 |
| `teacher` `/me/defence-appointments` | 34 ms | 20 | 14 of 14 |
| `student` open catalogue | 40 ms | 25 | 25 of 73 |
| `student` `/my-thesis` | 27 ms | 20 | — |
| `student` `/me/defence-appointments` | 20 ms | 19 | 1 of 1 |

### Findings

- The server-side pagination and filtering added in the UI truncation
  remediation hold their bounded response shapes and counts at the baseline
  dataset; no endpoint exceeded the 500-row API cap or silently truncated a
  returned page. The overview browser pages now request 50 rows per page.
- **Scheduling appointment reads remain bounded:** the 50-row appointment page
  uses 15 SQL statements instead of 309, including the provisional probe;
  median latency is about 37–40 ms.
- **Teacher request inbox and self-scoped reads remain bounded:** the 12-row
  pending inbox uses 17 statements, `/my-thesis` uses 20 queries, and teacher
  `/me/defence-appointments` uses 20; `/me/committees` (22) and teacher
  `/topics` (28) remain bounded constants.
- Overview reads now push filtering, totals, options, and page slicing into SQL
  and load related context only for the returned page: theses first page is
  116 ms (36 queries), search is 118 ms, and committee-defence first/later pages
  are 136 ms and 116 ms (28 queries).
- **Initial console reads are combined:** `/api/v1/committee-console` and
  `/api/v1/scheduling-console` return the call/room lists and default-call
  panels in one request (20 queries each; measured about 23–27 ms and 34–37 ms
  directly on the volume stack), removing the browser call-list waterfall.

## 2. Browser baseline

Playwright Chromium at 1440×900, logged in as each walk persona against the
built web edge. Route time is from navigation start until the target table or
main content is actually visible, measured with `page.waitForFunction` instead
of Playwright locator polling. Rail links prefetch their route chunk and console
data on hover/focus.

| Route / persona | Route time | Table rows visible | Actions | Long tasks | JS heap |
|---|---:|---:|---|---:|---:|
| `volvice` `/overview` | 492 ms | 50 (of 140 topics) | load more 196 ms (50→100 rows); topic filter 701 ms (38 rows); Theses tab 137 ms (50 rows) | 0 | ~10 MB |
| `volvice` `/committee-defence` | 538 ms | 50 (of 320) | history drawer 231 ms | 2 (157 ms) | ~10 MB |
| `volclerk` `/committees` | 573 ms | 5 (runs + committees) | — | 0 | ~10 MB |
| `volclerk` `/scheduling` | 566 ms | 52 (runs + appointment page) | — | 0 | ~10 MB |
| `volteacher` `/requests` | 326 ms | 24 | — | 0 | ~10 MB |
| `volteacher` `/theses-in-progress` | 415 ms | 31 | — | 0 | ~10 MB |
| `volteacher` `/my-defence` | 372 ms | 12 | — | 0 | ~10 MB |
| `volstud3` `/topics` catalogue | 365 ms | 25 (of 73) | — | 0 | ~10 MB |
| `volstud1` `/my-thesis` | 138 ms | 0 (workspace view) | — | 0 | ~10 MB |

### Findings

- First-render route times are now about 0.33–0.57 s; all routes are well below
  one second. `/committees` and `/scheduling` are about 0.57 s, down from the
  previously reported ~0.91–0.96 s. Part of that change is corrected
  measurement (the old locator wait added roughly 0.4 s of polling latency);
  the combined console endpoint also removes the initial call-list waterfall.
- Load-more, tab switch, filter, and history-drawer interactions complete in
  roughly 0.1–0.7 s; two long tasks totaling 157 ms were recorded on
  committee-defence.
- The student catalogue and request flows show bounded pages rather than a full
  catalogue render; `/my-thesis` renders in about 0.14 s.
- An informal, optional human walk may confirm table
  density, scrolling, and narrow/mobile cards; these automated measurements are
  diagnostic only.

## 3. Follow-ups

1. The human role walk is optional and informal; if run,
   observations may be recorded in [volume-fixtures.md](volume-fixtures.md),
   without gating acceptance.
2. Read-model query-count and scaling findings are tracked in
   [bugs-009](../delivery/phase-2/bugs-009.md).
3. Re-run `make volume-baseline` after any read-model or fixture change and
   compare the diagnostic artifacts.
4. Keep the volume stack and its baseline harness out of the default CI gate
   unless a separate performance-test programme is ordered.
