<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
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
- <mark class="revision">An informal, optional human walk may confirm table
  density, scrolling, and narrow/mobile cards; these automated measurements are
  diagnostic only.</mark>

## 3. Follow-ups

1. <mark class="revision">The human role walk is optional and informal; if run,
   observations may be recorded in [volume-fixtures.md](volume-fixtures.md),
   without gating acceptance.</mark>
2. Read-model query-count and scaling findings are tracked in
   [bugs-009](../delivery/phase-2/bugs-009.md).
3. Re-run `make volume-baseline` after any read-model or fixture change and
   compare the diagnostic artifacts.
4. Keep the volume stack and its baseline harness out of the default CI gate
   unless a separate performance-test programme is ordered.
