<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-12-24 | New document. Completed the dropdown and selection-control inventory for bugs-003 item 8: all 69 production `<select>` occurrences across 26 files, routes and roles, option sources/API limits, fixture/volume/target cardinalities, classification, and required API changes. Replacement UI agreement remains pending. | — |

# Phase 3 — Dropdown and selection-control inventory

- **Status:** Completed inventory — precondition 1 for [bugs-003](bugs-003.md) item 8
- **Opened:** 2026-12-24
- **Related:** [bugs-003](bugs-003.md) item 8; [pending large-set selection report](../pending/bugs-ui-large-set-selection.md); [frontend style guide](../../guides/frontend-style-guide.md)
- **Scope:** Production frontend selection controls (`frontend/src`, excluding tests). No custom combobox/autocomplete or shared selection component exists today.
- **Count:** **69 native `<select>` elements across 26 files** (plus one generic `CrudPanel` select occurrence that renders 11 configured select fields across the six reference-data resources).

## 1. Purpose and method

This document is the step-1 inventory required before any implementation of
bugs-003 item 8. It lists every current native `<select>` occurrence with:

- route or surface and permitted role(s);
- controlling component and source line;
- current control and field purpose;
- option source, API endpoint, filters, and limits;
- expected option cardinality from the human-verification fixture (`HV`), the
  realistic-volume fixture at scale 1 (`VOL`), and the target real environment
  (`TARGET`, with estimates marked where no real count was reported);
- searchability/predictability and classification;
- required frontend/API change.

Nothing in this document authorizes implementation. It records the current
state and the classification proposal. The replacement UI still requires a
separate owner-agreed artifact.

### 1.1 Fixture and target cardinality basis

- **HV — human-verification fixture (L0–L2):** 9 teacher profiles (7 teachers
  plus vice-dean and coordinator), 5 students, 1 external person, 3 degrees,
  3 knowledge areas, 3 terms, 2 calls, 1 academic year, 3 rooms (2 active),
  2 seeded active evaluation schemes, and at most 5 code-defined CSV import
  templates.
- **VOL — realistic-volume fixture, scale 1:** 60 teachers, 360 students
  (320 thesis-bearing plus 40 pre-thesis), 8 external advisors, 4 degrees,
  8 knowledge areas, 2 terms, 3 calls, 1 academic year, 7 rooms (6 active),
  2 seeded active evaluation schemes, and at most 5 CSV templates. Scale 4
  multiplies the teacher/student/advisor counts and slot count.
- **TARGET — target real environment:** the pending large-set report and
  bugs-003 item 8 record approximately **180 teachers + 1,150 external
  persons** for the topic co-advisor source. Student count is not reported; the
  architecture ceiling is 320 theses/year (224 in the peak call) and the volume
  profile uses 360 student records, so treat students as hundreds. Other
  reference sets are small and bounded by the architecture fixture unless
  noted; accumulated terms, calls, academic years, degrees, and scheme
  versions remain growth-risk.

### 1.2 Working selector guidance (to confirm in the style guide)

- Use visible radio/segmented choices for roughly **1–5 always-visible form
  options** when that is clearer than a dropdown.
- A native select is comfortable up to roughly **10–15 predictable items**,
  borderline to about **25** only for known options in a stable order.
- Above **~25 items**, or whenever users must recall a name among many, use a
  searchable combobox.
- For hundreds or thousands of items, use **server-side search**, bounded
  pages, grouped/limited results, and keyboard navigation. Never render the
  full population into a native select.

### 1.3 Classification key

| Code | Meaning |
|---|---|
| `K-SF` | Keep native select through the shared `SelectField` primitive (short, predictable list/enum). |
| `K-SF-G` | Keep native select through the shared `SelectField` for now, but the list can grow: monitor against the count threshold and list completeness/cap before migration to searchable input. |
| `K-SHELL` | Keep native select as a shell/header exception (not a form field); optional segmented toggle is a separate design decision. |
| `C-SEARCH` | Replace with the shared accessible searchable combobox using server-side search and pagination. |
| `ALT-GROUP` | Use a different selector (date-grouped/filtered slot picker); server filtering/pagination recommended when candidates exceed the threshold. |

Summary of the 69 occurrences: **5 `C-SEARCH`**, **1 `ALT-GROUP`**, **21
`K-SF-G`**, **41 `K-SF`**, and **1 `K-SHELL`** (63 keep native overall).

## 2. High-risk selection controls (replace first)

These are the people pickers and the peak scheduling slot list. They map
directly to every problematic element named in the pending large-set report,
plus one additional high-volume slot selector found in this inventory.

| ID | Surface / role | Current control | Source dataset and limit | HV / VOL / TARGET options | Decision and required change |
|---|---|---|---|---|---|
| S68 | `/topics` create/prefill/edit drawer — teacher topic writers (`TOPIC_WRITE`) | Co-advisor `<select>` with internal/external `<optgroup>`s | `GET /api/v1/topics/form-options` → `coadvisor_teachers` (all active teachers except current, no limit/search) + `external_persons` (all active external persons ordered by organisation, no limit/search). | 9 (8 teachers + 1 external) / 67 (59 + 8) / **≈1,330** (≈179 teachers + ≈1,150 externals) | **`C-SEARCH`.** Shared searchable combobox, grouped internal/external, server search + pagination. Add a `TOPIC_WRITE`-authorized searchable options endpoint/query; do not grant `PEOPLE_READ` to teachers or call `/teachers` / `/external-persons` directly. Preserve current-teacher exclusion, active filtering, selected ID/label on edit, and optional `degree_ids` metadata. No schema migration expected. |
| S69 | `/topics` modality-B form — teacher topic writers | External advisor `<select>` | Same `GET /api/v1/topics/form-options` → all active `external_persons`, no limit/search. | 1 / 8 / **≈1,150** | **`C-SEARCH`.** Same `TOPIC_WRITE` search endpoint/combobox as S68; preserve selected external person and organisation label on edit. No schema migration expected. |
| S32 | `/admin/people-policy?tab=availability` drawer — `SUPERUSER`, `CLERK_ADMIN` | Teacher `<select>` | `listTeachersForPolicy()` → `GET /api/v1/teachers?limit=100&offset=0` (helper supports `search`/`limit`, but caller passes neither; no offset). Backend already supports `search`, `status`, `area_id`, `degree_id`, `limit` (max 100), `offset`, and returns `total`. | 9 / 60 / **≈180** | **`C-SEARCH`.** Shared combobox with debounced server search and bounded pagination. No backend contract change needed; add search/offset to the frontend query and preserve selected teacher label. Decide whether to filter `status=ACTIVE` explicitly. |
| S12 | `/admin/people-policy` — `SUPERUSER`, `CLERK_ADMIN` | Student `<select>` | `listStudentsForPolicy()` → `GET /api/v1/students?limit=100&offset=0` (no search/status). Backend supports `search`, `status`, `degree_id`, `limit` (max 100), `offset`, and returns `total`. | 5 / 360 / **hundreds** (320 theses/year ceiling; 360 student profiles in volume fixture) | **`C-SEARCH`.** Shared combobox with server search/pagination. No backend contract change needed; update frontend helper to pass search/offset and preserve selected student/details (existing `GET /students/{id}` if a selected record falls outside the current page). Do not silently default to only the first 100 records. |
| S63 | `/theses/{thesisId}` exceptional replacement drawer — `CLERK_ADMIN`, `SUPERUSER` | Requested-teacher `<select>` | `GET /api/v1/committees/{committee_id}/replacement-candidates?replaced_member_id=&mode=` returns the entire eligible candidate set, no search/limit/offset. Candidate resolution uses the committee planning pool. | ≤9 teachers / 60 teacher pool / **≈180 teacher population** | **`C-SEARCH`.** Shared combobox with server search/pagination. Add `search`, `limit`, `offset` and `total`/paging metadata to the replacement-candidates endpoint (or equivalent paged request); preserve eligibility rules, mode, replaced-member scope, and selected ID/label. No schema migration expected. |
| S18 | `/scheduling` move/reschedule drawer — authorized scheduling staff (`CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` as applicable) | Target-slot `<select>` | `GET /api/v1/defence-appointments/{appointment_id}/target-slots` returns every currently feasible candidate slot with no limit/filter. | HV calls: 12 + 9 slots; VOL call slots: T1 135, T2 288, T2-ADD 99 at scale 1 (up to 1,152 peak-call slots at scale 4), reduced by bookings/conflicts. TARGET peak call: potentially tens–hundreds of candidates. | **`ALT-GROUP`.** Replace the flat dropdown with a date-grouped/filterable picker (or searchable grouped list) that keeps slot date/time readable and does not dump hundreds of rows into one native select. For peak calls, extend the endpoint with optional `slot_date`/paging (or grouped response) so the client does not render the full candidate set. |

## 3. Complete inventory — all 69 production `<select>` occurrences

Line numbers are source locations in the current working tree. “All” means
localized fixed options from frontend constants/i18n with no option-list API.
Counts include the “all/none/select” placeholder where it is a fixed option;
where a select is permission-filtered the maximum is shown.

| ID | Route / surface | Component:line | Role(s) | Field | Option source, API, filter/limit | HV / VOL / TARGET | Classification and API change |
|---|---|---|---|---|---|---|---|
| S01 | Global shell topbar, all routes | `components/LocaleSwitcher.tsx:39` | All users | Interface language | Local options `ca`, `en` | 2 / 2 / 2 | `K-SHELL` — fixed two-option header control; no API change. Optional segmented toggle is a separate design decision. |
| S02 | `/submission-versions/{versionId}/access-log` | `pages/AccessLogPage.tsx:93` | `VICEDEAN`, `CLERK_ADMIN`, `SUPERUSER` | Access kind filter | Local `ACCESS_KINDS`: 5 + all | 6 / 6 / 6 | `K-SF` — fixed enum; no API change. |
| S03 | `/submission-versions/{versionId}/access-log` | `pages/AccessLogPage.tsx:110` | `VICEDEAN`, `CLERK_ADMIN`, `SUPERUSER` | Role-scope filter | Local `ROLE_SCOPES`: 7 + all | 8 / 8 / 8 | `K-SF` — fixed enum; no API change. |
| S04 | `/committee-replacements` | `pages/CommitteeReplacementsPage.tsx:238` | `CLERK_ADMIN`, `SUPERUSER` | Replacement status filter | Local `FILTERS`: 4 | 4 / 4 / 4 | `K-SF` — fixed enum; no API change. |
| S05 | `/committee-review` | `pages/CommitteeReviewPage.tsx:129` | `VICEDEAN`, `SUPERUSER` | Issue status filter | Local `ISSUE_FILTERS`: 6 | 6 / 6 / 6 | `K-SF` — fixed enum; no API change. |
| S06 | `/admin/evaluation-schemes` | `pages/EvaluationSchemesPage.tsx:545` | `SUPERUSER` | New-scheme level | Local `DegreeLevel`: 2 | 2 / 2 / 2 | `K-SF` — fixed enum; no API change. |
| S07 | `/admin/evaluation-schemes` | `pages/EvaluationSchemesPage.tsx:559` | `SUPERUSER` | Copy-from scheme source | `sources` derived from `listEvaluationSchemes({limit:100})` (`GET /api/v1/evaluation-schemes`), then client-filtered by selected level; no search; API max 100, default page 25 but page requests 100. | 1 per level (2 total) / 1 per level (2 total) / 2+ versions per level; expected <25 | `K-SF-G` — versioned list, predictable while small; API supports `level`, `status`, `limit`, `offset` but not search. Pass `level` to query and add search/raise cap only if versions exceed threshold. |
| S08 | `/admin/evaluation-schemes` | `pages/EvaluationSchemesPage.tsx:589` | `SUPERUSER` | List level filter | Local: all + 2 levels | 3 / 3 / 3 | `K-SF` — fixed enum; no API change. |
| S09 | `/admin/evaluation-schemes` | `pages/EvaluationSchemesPage.tsx:602` | `SUPERUSER` | List status filter | Local: all + `DRAFT`, `ACTIVE`, `RETIRED` | 4 / 4 / 4 | `K-SF` — fixed enum; no API change. |
| S10 | `/admin/outbox` | `pages/OutboxPage.tsx:158` | `SUPERUSER`, `CLERK_ADMIN` | Test-email language | Local `EmailLocale`: 2 | 2 / 2 / 2 | `K-SF` — fixed enum; no API change. |
| S11 | `/admin/outbox` | `pages/OutboxPage.tsx:185` | `SUPERUSER`, `CLERK_ADMIN` | Outbox status filter | Local `OUTBOX_STATUS_KEYS`: 4 + all | 5 / 5 / 5 | `K-SF` — fixed enum; no API change. |
| S12 | `/admin/people-policy` | `pages/PeoplePolicyPage.tsx:268` | `SUPERUSER`, `CLERK_ADMIN` | Student selector | `GET /api/v1/students?limit=100&offset=0`; no search; backend supports search/status/degree/limit max 100/offset | 5 / 360 / hundreds | `C-SEARCH` — searchable combobox + server search/pagination; frontend change only (helper/query + selected record lookup). |
| S13 | `/admin/people-policy` | `pages/PeoplePolicyPage.tsx:326` | `SUPERUSER`, `CLERK_ADMIN` | Topic-request access status | Local `ACCESS_OPTIONS`: 2 | 2 / 2 / 2 | `K-SF` — fixed enum; no API change. |
| S14 | `/scheduling` | `pages/SchedulingPage.tsx:388` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Call selector | `GET /api/v1/scheduling-console` → calls list (all statuses, fixed service limit 100, no query params) | 2 / 3 / ≈2–3/term + accumulated | `K-SF-G` — predictable codes while small; console endpoint has no search/paging. If active/retained calls exceed threshold, use searchable combobox and add query params or `/defence-calls` pagination. |
| S15 | `/scheduling` | `pages/SchedulingPage.tsx:402` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Run status filter | Local `RUN_STATUSES`: 6 + all | 7 / 7 / 7 | `K-SF` — fixed enum; no API change. |
| S16 | `/scheduling` | `pages/SchedulingPage.tsx:650` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Appointment state filter | Local `APPOINTMENT_STATES`: 4 + all | 5 / 5 / 5 | `K-SF` — fixed enum; no API change. |
| S17 | `/scheduling` | `pages/SchedulingPage.tsx:678` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Appointment room filter | `GET /api/v1/scheduling-console` → rooms list (fixed service limit 100, no query params), client-filtered to `ACTIVE` | 3 (2 active) / 7 (6 active) / small (~6–10 active) | `K-SF-G` — rooms predictable while small; `/rooms` supports search/status/limit/offset. If active room count exceeds threshold, use paginated/search endpoint or extend console. |
| S18 | `/scheduling` move/reschedule drawer | `pages/SchedulingPage.tsx:862` | Scheduling staff per action (`CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` as authorized) | Target slot | `GET /api/v1/defence-appointments/{id}/target-slots`, all feasible slots, no limit/search | HV calls: 12 + 9 total slots; VOL: 135/288/99 call slots; peak call risk | `ALT-GROUP` — date-grouped/filtered/searchable slot picker; add optional API `slot_date`/paging or grouping for peak calls. |
| S19 | `/admin/slots` | `pages/SlotsPage.tsx:511` | `SUPERUSER`, `CLERK_ADMIN` | Call selector | `GET /api/v1/defence-calls?limit=100&offset=0` (no status/search; first 100) | 2 / 3 / few accumulated | `K-SF-G` — predictable codes while small; backend supports search/status/limit/offset, frontend ignores total. Remove fixed-100 assumption or migrate to combobox if count exceeds threshold. |
| S20 | `/admin/slots` blackouts form | `pages/SlotsPage.tsx:760` | `SUPERUSER`, `CLERK_ADMIN` | Blackout room | `GET /api/v1/rooms?limit=100&offset=0`, client-filtered to `ACTIVE` | 3 (2 active) / 7 (6 active) / small | `K-SF-G` — predictable while small; endpoint supports search/status/limit/offset; no API change now. |
| S21 | `/submission-versions/{versionId}/exceptional-approval` | `pages/approver/ExceptionalApprovalPage.tsx:707` | `VICEDEAN` | Exceptional reason category | Local `REASON_CATEGORIES`: 4 | 4 / 4 / 4 | `K-SF` — fixed enum; no API change. |
| S22 | `/admin/people` disable-account dialog | `pages/directory/DirectoryAccountDialogs.tsx:173` | `SUPERUSER`, `CLERK_ADMIN` (directory managers) | Disable reason | Local `REASON_KEYS`: 5 | 5 / 5 / 5 | `K-SF` — fixed enum; no API change. |
| S23 | `/admin/people` create drawer | `pages/directory/DirectoryCreateDrawer.tsx:305` | `SUPERUSER`, `CLERK_ADMIN` | Profile kind | Local `RELATIONSHIP_KEYS`: 4 | 4 / 4 / 4 | `K-SF` — fixed enum; no API change. |
| S24 | `/admin/people` create drawer | `pages/directory/DirectoryCreateDrawer.tsx:424` | `SUPERUSER`, `CLERK_ADMIN` | Student degree | `GET /api/v1/degrees?limit=100&offset=0` via `listDirectoryDegrees()`; `DirectoryPage` loads first 100; no status/search passed | 3 / 4 / small (~4–20, not reported) | `K-SF-G` — degree codes predictable; API supports search/status/limit/offset and returns total; no change now, add pagination/search if >25 or >100. |
| S25 | `/admin/people` edit drawer | `pages/directory/DirectoryEditDrawer.tsx:835` | `SUPERUSER`, `CLERK_ADMIN` | Existing student degree | Same `degrees` list from `GET /api/v1/degrees?limit=100&offset=0` | 3 / 4 / small | `K-SF-G` — same as S24. |
| S26 | `/admin/people` edit drawer, add profile | `pages/directory/DirectoryEditDrawer.tsx:891` | `SUPERUSER`, `CLERK_ADMIN` | Add-profile kind | `missingProfileKinds(person)` — subset of 4 relationship kinds | ≤4 / ≤4 / ≤4 | `K-SF` — fixed bounded choices; no API change. |
| S27 | `/admin/people` edit drawer, add profile | `pages/directory/DirectoryEditDrawer.tsx:910` | `SUPERUSER`, `CLERK_ADMIN` | Add-profile student degree | Same `degrees` list from `GET /api/v1/degrees?limit=100&offset=0` | 3 / 4 / small | `K-SF-G` — same as S24. |
| S28 | `/admin/people` filters | `pages/directory/DirectoryFilters.tsx:43` | `SUPERUSER`, `CLERK_ADMIN`, `CLERK_PLAIN` | Relationship filter | Local `RELATIONSHIP_KEYS`: 4 + all | 5 / 5 / 5 | `K-SF` — fixed enum; no API change. |
| S29 | `/admin/people` filters | `pages/directory/DirectoryFilters.tsx:63` | `SUPERUSER`, `CLERK_ADMIN`, `CLERK_PLAIN` | Access-state filter | Local `STATE_KEYS`: 5 + all | 6 / 6 / 6 | `K-SF` — fixed enum; no API change. |
| S30 | `/admin/reference` all tabs | `pages/foundation/CrudPanel.tsx:333` | `SUPERUSER`, `CLERK_ADMIN`, `CLERK_PLAIN` (read-only for plain clerk) | Resource status filter | Local: all + `ACTIVE`, `DISABLED` | 3 / 3 / 3 | `K-SF` — fixed enum; no API change. |
| S31 | `/admin/reference` create/edit drawers — year, term, degree, area, room, call | `pages/foundation/CrudPanel.tsx:540` | `SUPERUSER`, `CLERK_ADMIN` | Generic `type: "select"` field (11 configured fields) | Fixed enums: statuses/statuses kinds/levels (2 each); reference selects: term `academic_year_id` from `GET /api/v1/academic-years?limit=100`, call `term_id` from `GET /api/v1/terms?limit=100`. Config in `ReferenceDataPage.tsx`: year status; term year + status; degree kind + level + status; area status; room status; call term + kind + status. | Years 1/1/few; terms 3/2/few; enums 2/2/2 | `K-SF-G` — fixed enum fields use `K-SF`; year/term reference fields are growth-risk small lists. API supports search/status/limit/offset; no API change now; if references exceed threshold, replace those reference selects with shared combobox/search and page them. |
| S32 | `/admin/people-policy?tab=availability` drawer | `pages/peoplePolicy/AvailabilityDrawer.tsx:186` | `SUPERUSER`, `CLERK_ADMIN` | Teacher selector | `GET /api/v1/teachers?limit=100&offset=0` via `listTeachersForPolicy()`; helper accepts `search`/`limit` but caller passes none; backend supports search/status/area/degree/limit max100/offset | 9 / 60 / ≈180 | `C-SEARCH` — searchable combobox + server search/pagination; backend contract already supports it; frontend helper/query change; preserve selected teacher label. |
| S33 | `/admin/people-policy?tab=availability` drawer | `pages/peoplePolicy/AvailabilityDrawer.tsx:201` | `SUPERUSER`, `CLERK_ADMIN` | Term selector | `GET /api/v1/terms?limit=100&offset=0` via `listTermsForPolicy()`; no status/search passed; backend supports search/status/limit/offset | 3 / 2 / few active/historical | `K-SF-G` — predictable active periods while small; no API change now; if >25 consider searchable/paged. |
| S34 | `/admin/people-policy?tab=availability` drawer | `pages/peoplePolicy/AvailabilityDrawer.tsx:219` | `SUPERUSER`, `CLERK_ADMIN` | Call selector (optional whole term) | `GET /api/v1/defence-calls?limit=100&offset=0` via `listCallsForPolicy()`, client-filtered by term; backend supports `term_id`, search, status, limit, offset | 2 / 3 / few per term + accumulated | `K-SF-G` — predictable codes; no API change now; pass `term_id`/`status` to avoid cap and revisit if >25. |
| S35 | `/admin/people-policy?tab=availability` drawer | `pages/peoplePolicy/AvailabilityDrawer.tsx:234` | `SUPERUSER`, `CLERK_ADMIN` | Availability reason category | Local `REASON_OPTIONS`: 4 | 4 / 4 / 4 | `K-SF` — fixed enum; no API change. |
| S36 | `/committee-defence` | `pages/tfe/CommitteeDefenceOverviewPage.tsx:284` | `VICEDEAN`, `DEGREE_COORDINATOR`, `SUPERUSER` | Degree filter | Response `degrees` from `GET /api/v1/tfe-overview/committee-defence` (aggregated distinct degree options over scoped theses; no option-list limit) | 3 / 4 / small (~4–20) | `K-SF-G` — predictable degree codes; no API change; option aggregation scans scoped theses but option cardinality stays small. |
| S37 | `/committee-defence` | `pages/tfe/CommitteeDefenceOverviewPage.tsx:300` | `VICEDEAN`, `DEGREE_COORDINATOR`, `SUPERUSER` | Call/term filter | Response `calls` from same endpoint (distinct call id/kind/term/year over scoped active attempts; no limit) | 2 / 3 / few current/retained | `K-SF-G` — predictable call/term combinations while small; no API change now; add search if accumulated combinations exceed threshold. |
| S38 | `/committee-defence` | `pages/tfe/CommitteeDefenceOverviewPage.tsx:317` | `VICEDEAN`, `DEGREE_COORDINATOR`, `SUPERUSER` | Committee filter | Local: `ANY`, `ASSIGNED`, `NONE` | 3 / 3 / 3 | `K-SF` — fixed enum; no API change. |
| S39 | `/committee-defence` | `pages/tfe/CommitteeDefenceOverviewPage.tsx:333` | `VICEDEAN`, `DEGREE_COORDINATOR`, `SUPERUSER` | Appointment filter | Local: `ANY`, `CONFIRMED`, `PROVISIONAL`, `CANCELLED`, `NONE` | 5 / 5 / 5 | `K-SF` — fixed enum; no API change. |
| S40 | `/committees` | `pages/tfe/CommitteesPage.tsx:208` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Call selector | `GET /api/v1/committee-console` → active calls (service fixed limit 100, no query params) | 2 / 3 / few active | `K-SF-G` — predictable codes while small; console/calls endpoint has no search/paging. If active calls exceed threshold, extend query params or reuse paginated `/defence-calls?status=ACTIVE`. |
| S41 | `/committees` | `pages/tfe/CommitteesPage.tsx:249` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Run status filter | Local `RUN_STATUSES`: 5 + all | 6 / 6 / 6 | `K-SF` — fixed enum; no API change. |
| S42 | `/committees` | `pages/tfe/CommitteesPage.tsx:365` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Committee status filter | Local `COMMITTEE_STATUSES`: 2 + all | 3 / 3 / 3 | `K-SF` — fixed enum; no API change. |
| S43 | `/overview` (topics and theses tabs) | `pages/tfe/OverviewPage.tsx:219` | `VICEDEAN`, `DEGREE_COORDINATOR`, `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Degree filter | Response `degrees` from `/api/v1/tfe-overview/topics` or `/theses` (distinct degree codes over scoped records; no explicit option cap) | 3 / 4 / small (~4–20) | `K-SF-G` — predictable degree codes; no API change. |
| S44 | `/overview?tab=theses` | `pages/tfe/OverviewPage.tsx:237` | Same as S43 | Call/term filter | Response `calls` from `/api/v1/tfe-overview/theses` (distinct call-kind/term/year combinations over scoped latest attempts; no explicit option cap) | 2 / 3 / few current/retained | `K-SF-G` — predictable combinations while small; no API change now; add search if accumulated combinations exceed threshold. |
| S45 | `/overview` both tabs | `pages/tfe/OverviewPage.tsx:257` | Same as S43 | Confidentiality filter | Local `CONFIDENTIALITY_VALUES`: 5 + all | 6 / 6 / 6 | `K-SF` — fixed enum; no API change. |
| S46 | `/overview?tab=theses` | `pages/tfe/OverviewPage.tsx:274` | Same as S43 | Visible-state filter | Local `VISIBLE_STATE_KEYS`: 8 + all | 9 / 9 / 9 | `K-SF` — fixed enum; no API change. |
| S47 | `/theses/{thesisId}` registrar actions panel | `pages/tfe/RegistrarActionsPanel.tsx:352` | Registrar-authorized staff (`CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` with read/complete permissions) | Eligibility result | Local: `ELIGIBLE`, `NOT_ELIGIBLE` | 2 / 2 / 2 | `K-SF` — fixed enum; no API change. |
| S48 | `/theses/{thesisId}` registrar actions panel | `pages/tfe/RegistrarActionsPanel.tsx:365` | Same as S47 | Eligibility reason code | Local `REASON_CODES`: 4 | 4 / 4 / 4 | `K-SF` — fixed enum; no API change. |
| S49 | `/theses/{thesisId}` registrar actions panel | `pages/tfe/RegistrarActionsPanel.tsx:447` | Same as S47 | Enrolment term | `context.terms` from `GET /api/v1/registrar/theses/{id}/actions`: active terms in active academic years, service limit 20, no query params | 3 / 2 / few active | `K-SF` — active-term list bounded by context limit 20; no API change; note cap if many active terms are ever retained. |
| S50 | `/theses/{thesisId}` registrar actions panel | `pages/tfe/RegistrarActionsPanel.tsx:464` | Same as S47 | Enrolment call | `context.calls` from same endpoint: active calls for those active terms, no limit | 2 / 3 / few active | `K-SF` — predictable active calls per term; no API change. |
| S51 | `/theses/{thesisId}` registrar actions panel | `pages/tfe/RegistrarActionsPanel.tsx:474` | Same as S47 | Enrolment source | Local conditional options: `ADDITIONAL` for additional call, else `ORDINARY`/`LATE_ORDINARY` | 1–2 / 1–2 / 1–2 | `K-SF` — fixed conditional enum; no API change. |
| S52 | `/registrar` complete-task drawer | `pages/tfe/RegistrarCompleteDrawer.tsx:115` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Registrar outcome | Local: `CONFIRMED`, `REJECTED` | 2 / 2 / 2 | `K-SF` — fixed enum; no API change. |
| S53 | `/registrar` complete-task drawer | `pages/tfe/RegistrarCompleteDrawer.tsx:126` | Same as S52 | Academic year | `useAcademicYears()` → `GET /api/v1/academic-years?limit=100&offset=0`; backend supports search/status/limit/offset | 1 / 1 / few accumulated | `K-SF-G` — years predictable while small; no API change now; paginate/search if accumulated count exceeds threshold. |
| S54 | `/registrar` complete-task drawer | `pages/tfe/RegistrarCompleteDrawer.tsx:151` | Same as S52 | Rejection reason | Local `REJECTION_REASONS`: 4 | 4 / 4 / 4 | `K-SF` — fixed enum; no API change. |
| S55 | `/registrar/imports` upload form | `pages/tfe/RegistrarImportsPage.tsx:303` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` with import permission | Import template | `GET /api/v1/registrar/import-templates` → code-defined `TEMPLATES` maximum 5, permission-filtered (1–5) | 1–5 max 5 / 1–5 max 5 / max 5 | `K-SF` — code-bounded fixed set; no API change. |
| S56 | `/registrar/imports` batch filter | `pages/tfe/RegistrarImportsPage.tsx:398` | Same as S55 | Template filter | Same templates list + all | max 6 / max 6 / max 6 | `K-SF` — code-bounded fixed set; no API change. |
| S57 | `/registrar/imports` batch filter | `pages/tfe/RegistrarImportsPage.tsx:412` | Same as S55 | Import status filter | Local `FILTER_STATUSES`: 5 + all | 6 / 6 / 6 | `K-SF` — fixed enum; no API change. |
| S58 | `/registrar` download panel | `pages/tfe/RegistrarPage.tsx:101` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Download term | `listTerms()` → `GET /api/v1/terms?limit=100&offset=0&status=ACTIVE`; backend supports search/status/limit/offset | 3 / 2 / few active | `K-SF-G` — active terms predictable while small; no API change now; paginate/search if many active terms accumulate. |
| S59 | `/registrar` download panel | `pages/tfe/RegistrarPage.tsx:122` | Same as S58 | Download call | `listCallsForTerm(termId)` → `GET /api/v1/terms/{term_id}/calls?limit=100&offset=0&status=ACTIVE`; backend supports search/status/limit/offset | 2 / 3 / few active | `K-SF-G` — active calls predictable while small; no API change now. |
| S60 | `/registrar` task list filter | `pages/tfe/RegistrarPage.tsx:174` | Same as S58 | Task status filter | Local `STATUS_FILTERS`: all + 4 | 5 / 5 / 5 | `K-SF` — fixed enum; no API change. |
| S61 | `/theses/{thesisId}` exceptional replacement drawer | `pages/tfe/ThesisPage.tsx:628` | `CLERK_ADMIN`, `SUPERUSER` | Replacement scope | Local: `SINGLE_MEMBER`, `FULL_COMMITTEE` | 2 / 2 / 2 | `K-SF` — fixed enum; no API change. |
| S62 | `/theses/{thesisId}` exceptional replacement drawer | `pages/tfe/ThesisPage.tsx:650` | Same as S61 | Replaced member | Current active committee members from thesis read: 3 standard roles | 3 / 3 / 3 | `K-SF` — fixed committee size; no API change. |
| S63 | `/theses/{thesisId}` exceptional replacement drawer | `pages/tfe/ThesisPage.tsx:674` | Same as S61 | Requested teacher | `listCommitteeReplacementCandidates()` → `GET /api/v1/committees/{committee_id}/replacement-candidates?replaced_member_id=&mode=`, all eligible candidates, no search/limit | ≤9 teacher pool / 60 teacher pool / ≈180 teacher population | `C-SEARCH` — searchable combobox + server search/pagination; add endpoint query params/limit/offset/total; preserve eligibility/mode. |
| S64 | `/topics` teacher confidentiality request drawer | `pages/tfe/topics/ConfidentialityDrawer.tsx:99` | Teacher topic writers (`TOPIC_WRITE`) | Confidentiality reason | Local `REASONS`: 3 | 3 / 3 / 3 | `K-SF` — fixed enum; no API change. |
| S65 | `/topics` create/prefill/edit drawer | `pages/tfe/topics/TopicFormDrawer.tsx:169` | Teacher topic writers | Modality | Local: `A`, `B` | 2 / 2 / 2 | `K-SF` — fixed enum; no API change. |
| S66 | `/topics` create/prefill/edit drawer | `pages/tfe/topics/TopicFormDrawer.tsx:185` | Teacher topic writers | Main knowledge area | `options.areas` from `GET /api/v1/topics/form-options`: all active `KnowledgeArea` rows, no limit/search | 3 / 8 / likely small (~8–20; not reported) | `K-SF-G` — reference list predictable while small; no API change now; if areas exceed threshold, add search/paging to the TOPIC_WRITE options endpoint. |
| S67 | `/topics` create/prefill/edit drawer | `pages/tfe/topics/TopicFormDrawer.tsx:201` | Teacher topic writers | Secondary knowledge area | Same `options.areas` + none | 4 / 9 / likely small | `K-SF-G` — same as S66. |
| S68 | `/topics` create/prefill/edit drawer | `pages/tfe/topics/TopicFormDrawer.tsx:246` | Teacher topic writers | Co-advisor (modality A) | `GET /api/v1/topics/form-options` → all active `coadvisor_teachers` (except current) + all active `external_persons`, grouped in two `<optgroup>`s, no search/limit | 9 (8 + 1) / 67 (59 + 8) / ≈1,330 (≈179 + ≈1,150) | `C-SEARCH` — shared searchable combobox with internal/external grouping; add TOPIC_WRITE server-search endpoint or query params; preserve exclusions/selected IDs. |
| S69 | `/topics` create/prefill/edit drawer | `pages/tfe/topics/TopicFormDrawer.tsx:294` | Teacher topic writers | External advisor (modality B) | Same `GET /api/v1/topics/form-options` → all active `external_persons`, no limit/search | 1 / 8 / ≈1,150 | `C-SEARCH` — same TOPIC_WRITE search endpoint/combobox as S68; preserve selected person/organisation. |

### 3.1 Configured selects inside `CrudPanel` (S31)

`CrudPanel.tsx:540` is one template occurrence but renders the following 11
configured select fields across `/admin/reference` tabs:

| Resource tab | Field | Options source | HV / VOL / TARGET | Classification |
|---|---|---|---|---|
| Academic years | `status` | Local `ACTIVE`/`DISABLED` | 2 / 2 / 2 | `K-SF` |
| Terms | `academic_year_id` | `GET /api/v1/academic-years?limit=100` | 1 / 1 / few accumulated | `K-SF-G` |
| Terms | `status` | Local `ACTIVE`/`DISABLED` | 2 / 2 / 2 | `K-SF` |
| Degrees | `kind` | Local `SINGLE`/`DOUBLE` | 2 / 2 / 2 | `K-SF` |
| Degrees | `level` | Local `UNDERGRADUATE`/`MASTER` | 2 / 2 / 2 | `K-SF` |
| Degrees | `status` | Local `ACTIVE`/`DISABLED` | 2 / 2 / 2 | `K-SF` |
| Knowledge areas | `status` | Local `ACTIVE`/`DISABLED` | 2 / 2 / 2 | `K-SF` |
| Rooms | `status` | Local `ACTIVE`/`DISABLED` | 2 / 2 / 2 | `K-SF` |
| Defence calls | `term_id` | `GET /api/v1/terms?limit=100` | 3 / 2 / few/accumulated | `K-SF-G` |
| Defence calls | `kind` | Local `ORDINARY`/`ADDITIONAL` | 2 / 2 / 2 | `K-SF` |
| Defence calls | `status` | Local `ACTIVE`/`DISABLED` | 2 / 2 / 2 | `K-SF` |

## 4. API and component change register

### 4.1 Required backend/API changes

1. **Searchable topic advisor options (S68/S69).** `GET /api/v1/topics/form-options`
   currently returns every active teacher and external person with no query
   parameters. Teachers do not hold `PEOPLE_READ`, so the frontend cannot call
   `/api/v1/teachers` or `/api/v1/external-persons` directly for them. Add a
   `TOPIC_WRITE`-authorized searchable contract, for example:
   - extend `form-options` with separate search/limit/offset parameters for
     internal and external groups, or
   - add a dedicated advisor-options endpoint accepting `group`
     (`teacher`/`external`), `search`, `limit`, `offset` and returning groups,
     `total`, and selected-option metadata.
   Keep active/current-teacher exclusions, degree metadata, and localization.
   The endpoint must not broaden people-directory visibility.
2. **Searchable/paged replacement candidates (S63).** Extend
   `GET /api/v1/committees/{committee_id}/replacement-candidates` (or replace
   its response contract) with `search`, `limit`, `offset`, and pagination
   metadata while preserving `replaced_member_id`, `mode`, eligibility rules,
   and selected label lookup. No schema migration is expected.
3. **Peak-call target slots (S18).** Either provide server-side
   `slot_date`/search/pagination on
   `GET /api/v1/defence-appointments/{id}/target-slots`, or return a
   date-grouped shape that the new picker can page/filter. This is optional at
   small calls but required to avoid rendering hundreds of candidate slots at
   the 224-thesis peak.
4. **No backend contract change required for S12/S32.** `/api/v1/students` and
   `/api/v1/teachers` already support `search`, selective filters, `limit`
   (max 100), `offset`, and `total`. The frontend helpers/callers must stop
   fetching only the first 100 records and preserve selected labels/details.
5. **Growth-risk endpoints to watch.** `/scheduling-console` (calls/rooms
   fixed at 100), `/committee-console` and `/committee-calls` (active calls
   fixed at 100), `/topics/form-options` (all areas/degrees/people), and
   `/registrar/theses/{id}/actions` (active terms fixed at 20, calls
   unbounded) have hard-coded or unbounded lists. They are below the threshold
   for expected data today; record their counts and add query parameters or
   move to the existing paginated endpoints if the count exceeds the agreed
   threshold or hits a cap. Existing paginated/searchable endpoints for
   terms, calls, degrees, areas, rooms, academic years, teachers, students,
   and external persons need no contract change for the current keep-native
   set.

### 4.2 Shared frontend component work

- Introduce the shared native `SelectField` used by `K-SF` and `K-SF-G`
  controls, including label, requirement marker, help/error association,
  disabled/conditional handling, localization, and compact filter variant.
- Introduce the shared accessible searchable combobox used by `C-SEARCH`
  controls: ARIA combobox/listbox, keyboard navigation, debounced server
  search, bounded pagination, clear/optional handling, internal/external
  grouping, loading/empty/error states, selected-value label preservation,
  and required/optional/help/invalid wiring.
- Build the date-grouped/filtered slot picker for `ALT-GROUP` on the shared
  combobox/list primitives; do not render a flat hundreds-row native select.
- Preserve every page’s existing permissions, payload keys, and fixed-enum
  labels while migrating the 69 occurrences.

## 5. Pending owner agreement

This inventory completes precondition 1 only. Still pending before
implementation:

1. **Replacement UI artifact:** visually agree the shared `SelectField`,
   searchable combobox (grouping, selected state, loading/empty/error,
   mobile), and slot picker using an artifact before code changes.
2. **Threshold confirmation:** confirm 1–5/radio or segmented guidance, ~10–15
   comfortable native-select range, ~25 boundary, and >25 searchable threshold.
3. **Scope confirmation:** confirm that `LocaleSwitcher` remains a shell native
   select exception and whether any 2–5 option form fields should use visible
   radios/segmented controls instead of the shared native field.
4. **API contract confirmation:** confirm the TOPIC_WRITE advisor-search
   endpoint shape and the replacement-candidates pagination additions before
   migrating S68/S69/S63; confirm whether peak target slots need server
   pagination in the same batch or can ship grouped client-side first.
5. **Growth-risk monitoring:** confirm the list-count thresholds/owners for the
   `K-SF-G` controls, especially terms/calls/degrees/areas/academic years and
   evaluation-scheme sources.
