<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 3 | 2026-12-20 | Updated the expected volume verification count for Phase 3 (`92/92`) and noted that the walk remains optional for Phase 3 acceptance. | — |
| 2 | 2026-12-17 | Noted that the human role walk is optional and informal, not a formal acceptance step. | — |
| 1 | 2026-12-17 | New document. Added the reusable human role-walk record template. | — |

# Volume human role-walk record

- **Status:** <mark class="revision">Template — optional informal record (Phase 3 surfaces covered by the automated baseline)</mark>
- **Walk date:** YYYY-MM-DD
- **Tester:** —
- **Stack:** `tfemngr-volume` · `http://localhost:8082`
- **Commit:** —
- **Schema head:** —
- **Fixture seed / anchor / scale:** `20261217` / — / `1`
- **Browser / OS:** —
- **Viewports:** 1440×900 desktop; 390×844 mobile
- **Guide:** [Realistic-volume fixture](volume-fixtures.md)
- **Automated baseline:** [Volume baseline record](volume-baseline.md)
- **Linked observation:** [bugs-008 Observation 6](../delivery/phase-2/bugs-008.md#observation-6--realistic-volume-fixture-and-human-performance-test)

> <mark class="revision">The human role walk is optional and informal; this
> record is not required for Phase 2 or Phase 3 acceptance.</mark> Copy this file to a
> dated record (for example `volume-walk-2026-12-17.md`) if you choose to run
> one. Keep this template unchanged. Record findings first; do not fix issues
> during the walk.

## 1. Setup evidence

- [ ] `make volume-up` completed
- [ ] `make volume-verify` green (expected <mark class="revision">`92/92`</mark> at scale 1)
- [ ] `make volume-accounts` run and MFA secrets available
- [ ] `make volume-baseline` run or existing baseline identified
- [ ] Default seed/anchor/scale confirmed, or expected counts derived from
  `make volume-status`
- [ ] Volume stack confirmed isolated from `tfemngr-hv` and production

Setup notes:

-

## 2. Coverage

Mark each route as `OK` (no finding), `F` (finding recorded), or `N/A`.
Add rows when a persona was checked at both viewports.

| Persona | Route | Desktop | Mobile | Notes |
|---|---|---|---|---|
| `volteacher` | `/topics` |  | — |  |
| `volteacher` | `/requests` |  | — |  |
| `volteacher` | `/theses-in-progress` |  | — |  |
| `volteacher` | `/my-defence` |  | — |  |
| `volteacher` | `/theses/{id}` |  | — |  |
| `volteacher2` | `/topics` |  | — |  |
| `volteacher2` | `/my-defence` |  | — |  |
| `volvice` | `/overview` |  |  |  |
| `volvice` | `/committee-defence` |  |  |  |
| `volvice` | `/committee-review` |  | — |  |
| `volcoord` | `/overview` |  | — |  |
| `volcoord` | `/committee-defence` |  | — |  |
| `volclerk` | `/committees` |  |  |  |
| `volclerk` | `/scheduling` |  |  |  |
| `volclerkadmin` | `/committee-replacements` |  | — |  |
| `volclerkadmin` | `/admin/reference` |  | — |  |
| `volclerkadmin` | `/admin/people` |  | — |  |
| `volstud1` | `/my-thesis` |  |  |  |
| `volstud1` | thesis workspace |  | — |  |
| `volstud2` | `/topics` |  | — |  |
| `volstud2` | `/requests` |  | — |  |
| `volstud3` | `/topics` |  |  |  |
| `voladmin` | login/MFA and one `/admin/*` page |  | — | optional |

Expected counts used for this run:

-

## 3. Findings

Each finding gets an ID, a severity, and enough evidence to reproduce it.

| ID | Severity | Persona / route | Step | Expected | Observed | Reproducible | Evidence | Follow-up |
|---|---|---|---|---|---|---|---|---|
| W-01 |  |  |  |  |  |  |  |  |

Severity key:

- **Blocker:** page fails or a core flow cannot be completed.
- **Major:** wrong counts/data, missing rows, broken filtering/pagination, or
  unusable layout.
- **Minor:** cosmetic truncation, wording, density, or focus issue.
- **Observation:** performance, accessibility, or UX improvement idea.

## 4. Walk notes

### Counts and filtering

-

### Layout and density

-

### Interaction and navigation

-

### Performance feel

-

### Errors and console/network observations

-

### Data quality and accessibility

-

## 5. Completion

- [ ] Every mandatory persona and route exercised at desktop size
- [ ] Mobile subset checked
- [ ] Expected counts compared with the fixture
- [ ] Every route has a finding or `OK` coverage entry
- [ ] Findings linked to `bugs-008` Observation 6 or new follow-up records
- [ ] Volume stack reset (`make volume-up`) or stopped (`make volume-down`)
- [ ] Walk record reviewed and committed

**Outcome:** —

**Blockers:** —

**Recommended next action:** —
