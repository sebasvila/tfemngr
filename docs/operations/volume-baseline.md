<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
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

The first run is intentionally a diagnostic record. Timings depend on the
host and container cache; compare repeat runs as trends rather than enforcing
the numbers below as thresholds.

## 1. API baseline

Median wall-clock latency from the host through the web edge to the API, with
SQL statement counts measured per request by the development/test query-count
header. Three repetitions per probe.

| Probe | Median | Queries | Result |
|---|---:|---:|---|
| `vice` `/tfe-overview/topics` first page | 60 ms | 18 | 100 of 140 |
| `vice` `/tfe-overview/topics` second page | 36 ms | 18 | 40 of 140 |
| `vice` `/tfe-overview/topics` degree+confidentiality filter | 30 ms | 18 | 4 of 4 |
| `vice` `/tfe-overview/theses?scope=ALL` first page | 232 ms | 31 | 100 of 320 |
| `vice` `/tfe-overview/theses?scope=ALL&search=sistemes` | 189 ms | 31 | 87 of 87 |
| `vice` `/tfe-overview/committee-defence` first page | 234 ms | 26 | 100 of 320 |
| `vice` `/tfe-overview/committee-defence` later page | 228 ms | 26 | 100 of 320 |
| `vice` `/committee-issues` | 24 ms | 18 | 14 of 14 |
| `clerk` `/committee-calls` | 13 ms | 7 | 3 calls |
| `clerk` `T2-ORD` committee runs | 14 ms | 10 | 1 run |
| `clerk` `T2-ORD` committees first/second page | 41 / 38 ms | 15 | 50 of 224 |
| `clerk` `T2-ORD` scheduling runs | 18 ms | 9 | 1 run |
| `clerk` `T2-ORD` appointments first page | 202 ms | **309** | 50 of 224 |
| `clerk` `T2-ORD` provisional appointments | 182 ms | **309** | 50 of 140 |
| `clerk` `/rooms` | 14 ms | 8 | 7 rooms |
| `teacher` `/topics` | 42 ms | 28 | 25 of 53 |
| `teacher` teacher inbox pending requests | 64 ms | 72 | 12 of 12 |
| `teacher` `/me/committees` | 33 ms | 22 | 13 of 13 |
| `teacher` `/me/defence-appointments` | 56 ms | 46 | 14 of 14 |
| `student` open catalogue | 57 ms | 25 | 25 of 73 |
| `student` `/my-thesis` | 45 ms | 34 | — |
| `student` `/me/defence-appointments` | 22 ms | 17–20 | 1 of 1 |

### Findings

- The server-side pagination and filtering added in the UI truncation
  remediation hold their bounded response shapes and counts at the baseline
  dataset; no endpoint exceeded the 500-row API cap or silently truncated a
  returned page.
- **Scheduling appointment reads are the highest visible query fan-out:**
  ~309 SQL statements for one 50-row page (~6 per row), consistent across the
  unfiltered and state-filtered probes. This is a candidate follow-up after the
  human walk; it was not changed in this increment.
- The teacher inbox also shows elevated query count (72 for 12 pending rows),
  and `/my-thesis` has 34 queries; these are lower urgency read-model review
  candidates.
- Overview reads take 190–235 ms at this volume and use 26–31 statements; the
  `committee-defence` read still loads all scoped theses before Python-side
  filtering/slicing, as noted in Observation 6. The first baseline does not
  establish a defect; it records the measurement for comparison.

## 2. Browser baseline

Playwright Chromium at 1440×900, logged in as each walk persona against the
built web edge. Route time is from navigation start until the target table or
main content was visible.

| Route / persona | Route time | Table rows visible | Actions | Long tasks | JS heap |
|---|---:|---:|---|---:|---:|
| `volvice` `/overview` | 492 ms | 100 (of 140 topics) | load more 273 ms (100→140 rows); topic filter 708 ms (38 rows); Theses tab 150 ms (100 rows) | 0 | ~10 MB |
| `volvice` `/committee-defence` | 952 ms | 100 (of 320) | history drawer 248 ms | 1 | ~10 MB |
| `volclerk` `/committees` | 944 ms | 5 (runs + committees) | — | 0 | ~10 MB |
| `volclerk` `/scheduling` | 927 ms | 52 (runs + appointment page) | — | 0 | ~10 MB |
| `volteacher` `/requests` | 459 ms | 24 | — | 0 | ~10 MB |
| `volteacher` `/theses-in-progress` | 420 ms | 31 | — | 0 | ~10 MB |
| `volteacher` `/my-defence` | 366 ms | 12 | — | 0 | ~10 MB |
| `volstud3` `/topics` catalogue | 342 ms | 25 (of 73) | — | 0 | ~10 MB |
| `volstud1` `/my-thesis` | 126 ms | 0 (workspace view) | — | 0 | ~10 MB |

### Findings

- First-render route times are below one second on this host; the dense
  committees/scheduling pages and committee-defence overview are closest to
  one second (about 0.9–1.0 s).
- Load-more, tab switch, filter, and history-drawer interactions complete in
  roughly 0.15–0.7 s; no long-task spike was recorded on these paths in the
  first run (one long task on committee-defence).
- The student catalogue and request flows show bounded pages rather than a
  full catalogue render.
- The human walk should confirm table density, scrolling, and narrow/mobile
  cards; these automated measurements are diagnostic only.

## 3. Follow-ups

1. Run the human role walk in [volume-fixtures.md](volume-fixtures.md) and
   record findings.
2. <mark class="revision">Read-model query-count and scaling findings are tracked in
   [bugs-009](../delivery/phase-2/bugs-009.md).</mark>
3. Re-run `make volume-baseline` after any read-model or fixture change and
   compare the diagnostic artifacts.
4. Keep the volume stack and its baseline harness out of the default CI gate
   unless a separate performance-test programme is ordered.
