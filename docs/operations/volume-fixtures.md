<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

| # | Date | Change set | Commit |
|---|---|---|---|
| 5 | 2026-12-21 | Documented automatic human-readable display filenames on Phase 3 submission file surfaces while retaining stored volume `original_filename` metadata and verification unchanged. | — |
| 4 | 2026-12-20 | Extended the realistic-volume profile for Phase 3 submissions, reviews, approvals, dossiers, and expiry with deterministic synthetic files, 92 verification checks, scale-aware slot granularity, and P3.6 baseline probes/thresholds. | — |
| 3 | 2026-12-17 | Made the human role walk informal and optional rather than a formal step or Phase 2 acceptance prerequisite. | — |
| 2 | 2026-12-17 | Completed the human role-walk design: preconditions, pass structure, role matrix, observation checklist, severity model, completion criteria, and walk-record template. | — |
| 1 | 2026-12-17 | New document. Documented the realistic-volume fixture profile, isolated stack, accounts, dataset contract, bulk-insert exception, diagnostic baseline, and human role-walk script. | — |

# Realistic-volume fixture

- **Status:** Implemented — Phase 3 submission/review/dossier/expiry dataset, deterministic synthetic files, extended verification, and P3.6 diagnostic baseline thresholds available; the human role walk remains optional and informal.
- **Audience:** Developers, reviewers, and human testers using the disposable `tfemngr-volume` stack
- **Source of truth:** `backend.cli.volume` and `make volume-verify`
- **Related:** [plan-amend-007](../delivery/phase-2/plan-amend-007-volume-fixture.md); [plan-amend-003](../delivery/phase-2/plan-amend-003-human-fixture-tool.md); [human-verification fixtures](human-verification-fixtures.md); [volume baseline record](volume-baseline.md); [volume walk record](volume-walk-record.md)

## 1. Purpose

This profile populates a separate realistic-volume stack for observing system
performance and UI behaviour at the architecture baseline of **320 annual
theses, 224 in the peak call, and 60 teachers**. It is not a small HV scenario
and never shares volumes, manifests, or ports with `tfemngr-hv` or the normal
development stack.

The first profile is an acceptance/diagnostic baseline, not a pass/fail
benchmark gate. It supports a scale factor of 1–4 for optional stress runs.

## 2. Commands and isolation

```bash
make volume-up                 # clean reset, start stack, apply and verify the fixture
make volume-fixture            # apply the fixture profile (VOLUME_SEED=..., VOLUME_SCALE=1..4)
make volume-verify             # 92/92 read-only invariant and count checks
make volume-status             # manifest summary
make volume-accounts           # print walk accounts and MFA secrets
make volume-baseline           # record diagnostic API and browser baseline in build/volume/
make volume-down               # stop the stack, keeping its volumes
```

Defaults:

| Setting | Default |
|---|---|
| Compose project | `tfemngr-volume` |
| Application | `http://localhost:8082` |
| HTTPS | `https://localhost:8445` |
| Mailpit | `http://localhost:8027` |
| SMTP | `localhost:1027` |
| Fixture seed | `20261217` |
| Anchor | Current school date; override with `VOLUME_ANCHOR=YYYY-MM-DD` |
| Scale | `1` (supported `1–4`) |
| Manifest | `/run/tfemngr/volume/volume-manifest.json` inside the stack |
| Shared password | `test-0000-ppp` |

`volume-up` removes only the `tfemngr-volume` Compose project volumes and
recreates the stack. The profile is intentionally isolated from
`tfemngr-hv` (ports 8081/8444, Mailpit 8026) and from normal development data.

## 3. Walk accounts

All non-external accounts use the shared password `test-0000-ppp`. MFA is
mandatory only for `voladmin` and `volclerkadmin`; `make volume-accounts`
prints the current TOTP secrets.

| Login | Roles / profile | Locale | MFA | Walk purpose |
|---|---|---|---|---|
| `voladmin` | Staff, `SUPERUSER` | ca | yes | Technical checks and administration |
| `volclerkadmin` | Staff, `CLERK_ADMIN` | en | yes | Replacement queue and bulk confirmation |
| `volclerk` | Staff, `CLERK_PLAIN` | ca | no | `/committees`, `/scheduling`, day-to-day clerk work |
| `volvice` | Teacher, `VICEDEAN` | ca | no | `/overview`, `/committee-defence`, issue review |
| `volcoord` | Teacher, `DEGREE_COORDINATOR` scoped to `GINF` | en | no | Degree-scoped oversight |
| `volteacher` | Teacher, full-time | ca | no | Own topics, pending requests, supervised theses, committee service |
| `volteacher2` | Teacher, full-time | en | no | Second teacher persona and committee member |
| `volstud1` | Student, inscribed thesis | ca | no | Own thesis workspace and defence |
| `volstud2` | Student, pre-thesis with pending request | en | no | Request confirmation and pending state |
| `volstud3` | Student, pre-thesis with no active request | ca | no | Open catalogue browsing and request action |

All other teachers, students, and external advisors are profile-only records
without login accounts.

## 4. Dataset contract (scale 1)

The profile uses realistic-looking synthetic names, degrees, titles, abstracts,
and organisations. Synthetic markers (`vol.` emails/logins and `VOL-*`
references) stay out of user-visible names, titles, and abstracts. The
deterministic seed and anchor drive all content; `volume-up` is the clean reset
and a matching re-run of `apply` is a verified no-op.

| Data | Count / state mix |
|---|---|
| Academic years | 1 active year (`2026-2027` relative to the anchor), terms `T1`/`T2` |
| Calls | `T1-ORD` (96 cohort), `T2-ORD` (224 peak), `T2-ADD` (4 additional) |
| Degrees | `GINF`, `GTIC`, `DDST` (bases `GINF`/`GTIC`), `MINF` |
| Knowledge areas | 8: `CS`, `SE`, `DS`, `IA`, `XS`, `CSG`, `IHC`, `ROB` |
| Rooms | 6 active rooms (two capacity 2) + 1 disabled room; 2 blackouts |
| Teachers | 60 profiles: walk personas + profile-only teachers; 4 part-time; 4 reduced-load and 2 zero-capacity availability exclusions |
| Students | 360 profiles: 320 thesis-bearing + 40 pre-thesis |
| External advisors | 8 profile-only external advisors with plausible organisations |
| Topics | 500: 320 assigned, 140 open, 30 draft, 10 confidentiality approval |
| Topic requests | 432: 320 accepted, 32 pending (leaving 8 pre-thesis students active-request-free for catalogue browsing), 40 rejected, 24 cancelled on assignment, 16 withdrawn/cancelled |
| Confidentiality-requested topics | 28 requests: 12 approved (8 assigned + 4 open), 10 pending, 4 rejected, 2 withdrawn |
| Theses | 320 inscribed theses, including 4 DDST and mixed modality A/B examples |
| Attempts | 324: 320 active (224 `T2-ORD`, 92 `T1-ORD`, 4 `T2-ADD`) + 4 cancelled ordinary predecessors for additional-call theses; 4 late ordinary attempts |
| Term outcomes / eligibility | 324 pending outcomes; 320 current eligible standing decisions; 648 registrar events |
| Committees | 324: 320 active (three members each) + 4 superseded ordinary committees reused for the additional-call committees |
| Scheduling runs | 4 completed runs: `T1-ORD` bulk (95), representative single attempt (1), `T2-ORD` (224), `T2-ADD` (4); 324 assigned |
| Appointments | 324: 320 active (224 peak: 140 provisional + 84 confirmed; 92 T1 confirmed; 4 additional confirmed) + 4 cancelled historical appointments |
| Issues / replacements | 14 issues (4 open, 6 replacement pending, 4 dismissed); 10 replacements (6 pending, 4 rejected), including a pending replacement |

Every active committee is checked for role composition, full-time membership,
supervisor exclusion, degree/area rules, and no scheduling conflicts. Active
appointments use unique feasible slots, active rooms, no blackouts, and valid
committee links.


### 4.1 Phase 3 submission, review, dossier, and expiry extension

On non-representative active attempts, the profile adds a deterministic Phase 3
dataset at scale 1 (multiplied by `scale` for optional scale 2–4 runs):

| Dataset | Scale-1 count / state |
|---|---|
| Submissions | 42: 30 `UNDER_REVIEW`, 8 `APPROVED_FOR_DEFENCE`, 4 `EXPIRED`; the representative thesis remains the service-first late-enrolment `ENROLLED` path |
| Submission versions | 52: 42 active + 10 superseded; 10 under-review submissions have v1 superseded and v2 active |
| File objects | 62: 52 manuscript PDFs (one per version) + 10 auxiliary ZIPs on active versions (4 under review, 4 approved, 2 expired), written through the content-addressed storage port under the volume runtime `files_root` |
| Review records | 16 `NORMAL` checks, 8 frozen evaluations with snapshots, and 4 frozen private notices on the 8 approved submissions |
| Dossier grants | 24 active access grants (three current-committee grants per approved submission) |
| Expired effects | 4 expired `T1-ORD` attempts with active version unapproved, `additional_call_eligible_at` equal to the `T1-ORD` deadline, current appointment cancelled with `SUBMISSION_DEADLINE_EXPIRED`, and no dossier grants |
| Approver slice | All 30 under-review submissions use `volteacher` as current approver so `/api/v1/approver/submissions` returns a full 25-row first page (30 total) |
| Dossier walk slice | At least one approved submission's active committee includes `volteacher2`, recorded as `submission.dossier_login` in the manifest |

Files are synthetic and small: deterministic valid PDF/ZIP bytes derived from
the stable row key, with metadata (`sha256`, `size_bytes`, `media_type`,
`original_filename`, `storage_key`) matching the stored object. Verification
re-hashes every object and checks no temporary staging files or unreferenced
objects remain. <mark class="revision">Submission file reads and downloads derive the automatic human-readable display filename from the student, truncated thesis title, call, version, and extension; stored `original_filename` fixture metadata and verification remain unchanged.</mark>

The manifest summary adds `submissions=42*scale`, `submission_versions=52*scale`,
`active_versions=42*scale`, `superseded_versions=10*scale`, `file_objects=62*scale`,
`stored_file_bytes` (exact sum of generated file sizes),
`under_review_submissions=30*scale`, `approved_submissions=8*scale`,
`expired_submissions=4*scale`, `approved_checks=16*scale`,
`approved_evaluations=8*scale`, `private_notices=4*scale`,
`active_access_grants=24*scale`, `active_appointments=316*scale`, and
`cancelled_appointments=8*scale`; existing non-submission keys are unchanged.
Manifest IDs also include `submission.review_attempt_id`,
`submission.review_submission_id`, `submission.review_version_id`,
`submission.approved_attempt_id`, `submission.approved_version_id`,
`submission.expired_attempt_id`, and `submission.dossier_login` for the baseline
probes.

Scale 2–4 multiplies the new counts and passes the same verification. Slot
patterns retain the scale-1 date windows and use scale-aware slot granularity
(`60 / scale` minutes), keeping each scale's appointments feasible. A matching
re-run at the same anchor, seed, and scale is a verified no-op returning the same
manifest; a mismatched manifest requires `make volume-up` to reset.


## 5. Service-first exception and verification

The volume profile follows the accepted narrow exception in
[plan-amend-007](../delivery/phase-2/plan-amend-007-volume-fixture.md):

- Reference data, slot generation, walk persona accounts, and one
  representative end-to-end late-enrolment thesis are created through the real
  services. The representative thesis has its own completed committee and
  scheduling run and a confirmed appointment.
- High-volume profile rows use direct ORM bulk inserts without per-row user
  audit/outbox noise.
- `make volume-verify` checks 92 read-only invariants: the
  original 85 checks extended (not replaced) with Phase 3 submission totals and
  state mix, stored file objects/checksums/temporary-file cleanup, review
  records/frozen snapshots, dossier grants and walk-slice membership, expired
  effects/eligibility/appointment cancellation, and `volteacher` approver queue
  ownership. Reference data, account roles/scopes, realistic names/titles,
  topic/request/confidentiality counts, attempts, outcomes, eligibility,
  committee composition and rules, reused additional committees, appointment
  mix/scheduling constraints, issues/replacements, manifest summary, and the
  representative service path remain covered.

## 6. Diagnostic baseline


`make volume-baseline` records:

- `build/volume/api-baseline.json`: HTTP latency and per-request SQL query
  counts for 29 target read endpoints (the 23 P2 probes plus the Phase 3
  approver queue/review, submission status/versions, dossier, and access-log
  probes), plus response totals and database size. The query-count header is
  enabled only in development/test environments when explicitly requested.
- `build/volume/ui-baseline.json`: Playwright route timing, table row counts,
  load-more/filter/tab/history-drawer timings, long tasks, and JS heap
  observations at 1440×900, including the Phase 3 approver queue/review,
  committee dossier, and access-log routes.
- `build/volume/manifest.json`: volume manifest summary and baseline probe IDs
  from the stack.

Every API probe must return HTTP 200 with median latency ≤ 1000 ms, maximum of
three repetitions ≤ 3000 ms, and query counts within the endpoint ceiling
(Phase 3 ceilings from spec-005; existing P2 probes remain ≤ 40). Every browser
route must complete within 2000 ms with total long tasks ≤ 500 ms, maximum
single long task ≤ 300 ms, no page/HTTP errors, and JS heap ≤ 100 MiB. A probe
error or threshold breach exits non-zero; thresholds are not raised silently.
The measured Phase 3 baseline is recorded in
[volume-baseline.md](volume-baseline.md); the P2 diagnostic timings remain
historical.


## 7. Human role-walk design and script

A **human role walk** is an informal, optional manual diagnostic pass through
the UI as each role using the realistic-volume stack. It is not a formal step
or Phase 2 acceptance prerequisite. It complements `make volume-baseline` and
evaluates what automation cannot: table density, scanability, scrolling,
navigation, loading states, and whether the controls make sense with hundreds
of records.

It is not a pass/fail gate or acceptance condition. If useful, record
observations in the [volume walk record](volume-walk-record.md) and link them to
the relevant observation or issue; no walk record is required for acceptance.

### 7.1 Preconditions

1. Run `make volume-up` for a clean reset, fixture apply, and verification.
2. Confirm `make volume-verify` is green (92/92 at default scale).
3. Run `make volume-accounts` and keep the persona list and MFA secrets handy.
4. Record in the walk record:
   - commit and schema head;
   - fixture seed, anchor, and scale;
   - browser and operating system;
   - viewports;
   - stack URL.
5. Use the default dataset (`VOLUME_SCALE=1`) unless a stress run is ordered.
   If seed, anchor, or scale changes, derive expected counts from
   `make volume-status` instead of the default figures in §7.3.
6. Do not point the volume profile at `tfemngr-hv` or production data.

### 7.2 Passes

| Pass | Viewport | Purpose |
|---|---|---|
| **A — Desktop** | 1440×900 | Read-only walk through every mandatory persona and route; filters, pagination, load-more, tabs, drawers, and detail views. |
| **B — Mobile** | 390×844 | Spot-check the highest-risk surfaces: `/overview`, `/committee-defence`, `/committees`, `/scheduling`, `/topics`, and `/my-thesis`. |
| **C — Optional actions** | Either | Only after A/B and after a fresh `make volume-up`. Exercise state-changing actions or confirmation dialogs, then reset again. |

Keep Pass A read-only where possible so counts stay stable. In Pass C, avoid
irreversible bulk operations unless the owner explicitly asks for them.

### 7.3 Role matrix and expected checks

Expected counts below assume the default fixture and scale. Confirm them
against the manifest before starting.

| Persona | Routes | Walk checks |
|---|---|---|
| `volteacher` | `/topics`, `/requests`, `/theses-in-progress`, `/my-defence`, `/theses/{id}` | Confirm assigned/open topic counts and pagination; search realistic title/owner text; confirm pending requests (12 at default) and load more; open request detail; confirm supervised theses (31) and paginate/load more; confirm committee-service rows (baseline 12), dates, rooms, and open a defence issue form. |
| `volteacher2` | `/topics`, `/my-defence` | Second teacher view; confirm persona-specific counts, search, pagination, and layout. |
| `volvice` | `/overview`, `/committee-defence`, `/committee-review` | Topics first page 100 of 140, load more; Theses 100 of 320, load more, state/call filters; committee-defence 100 of 320, load more, filters, history drawer; 14 issues and filter/layout. |
| `volcoord` | `/overview`, `/committee-defence` | Confirm degree-scoped data excludes other degrees and filter options match the scope. |
| `volclerk` | `/committees`, `/scheduling` | Select `T2-ORD`: 224 committees and 224 appointments; page through at least two pages; open committee, run, and provisional-appointment details; exercise state/date/room filters. |
| `volclerkadmin` | `/committee-replacements`, `/admin/reference`, `/admin/people` | Confirm 6 pending replacements; check large reference/people lists, pagination, search, and layout. |
| `volstud1` | `/my-thesis`, thesis workspace | Confirm dates, status, committee, confirmed defence, process diagram, and navigation. |
| `volstud2` | `/topics`, `/requests` | Confirm pending request and catalogue redirect behaviour; inspect request detail. |
| `volstud3` | `/topics` | Page through the open catalogue (baseline 25 of 73), search, filter by degree, open an abstract. |
| `voladmin` | Login/MFA and `/admin/*` smoke | Confirm MFA login and at least one large administrative list; optional unless a security or administration question is part of the walk. |


Phase 3 surfaces are covered by the automated baseline as well:
`volteacher` approver queue/review, `volteacher2` committee dossier, and
`volvice` submission access log. The manual role walk remains optional and
informal.


### 7.4 Observation checklist

For each screen and interaction, check:

- **Counts:** loaded rows versus total, filtered result count, page range, and
  whether any rows are silently missing.
- **Navigation and interaction:** search, filters, tabs, pagination, load-more,
  drawers, forms, focus return, and preserved filter state.
- **Layout:** density, wrapping, truncation, overlap, horizontal scrolling,
  mobile cards, button crowding, and long titles/names.
- **Performance feel:** time to usable content, filter/load-more latency,
  jank, and waiting indicators. Compare with the automated baseline, but do not
  treat timings as a hard threshold.
- **Errors and states:** loading, empty, error, stale, and no-results states;
  browser console or failed requests.
- **Data quality:** plausible names, titles, abstracts, and organisations; no
  visible synthetic markers.
- **Accessibility:** keyboard order, visible focus, drawer close behaviour, and
  readable labels.

### 7.5 Findings and severity

Record every finding in the walk record with persona, route, step, expected
behaviour, observed behaviour, reproducibility, evidence, and follow-up.

| Severity | Meaning |
|---|---|
| **Blocker** | The page fails or a core flow cannot be completed. |
| **Major** | Wrong counts or data, missing rows, broken filtering/pagination, or unusable layout. |
| **Minor** | Cosmetic truncation, wording, density, or focus issue. |
| **Observation** | Performance, accessibility, or UX improvement idea without a clear defect. |

Use screenshots, short video, console logs, or network notes as evidence.
Positive checks and “no finding” results are useful too; record them in the
coverage table so the walk shows what was actually exercised.

### 7.6 Completion criteria

The walk is complete when:

- every mandatory persona and route in §7.3 has been exercised at desktop size;
- the mobile subset in §7.2 has been checked;
- expected counts and interactions were compared with the fixture;
- each route has either a recorded finding or a recorded “no finding”;
- findings are linked to [bugs-008](../delivery/phase-2/bugs-008.md) Observation 6
  or to new follow-up records;
- the volume stack is reset (`make volume-up`) or stopped (`make volume-down`)
  after any mutation pass.

Completing the walk does not require fixing every finding. The owner then
decides which findings become defects, follow-ups, or accepted observations.

### 7.7 Record

Use the [volume walk record](volume-walk-record.md) template. Copy it to a dated
record such as `volume-walk-2026-12-17.md` before the first run so the template
remains reusable.

## 8. Constraints and follow-ups

- Do not run the volume profile against `tfemngr-hv` or production data.
- Keep the normal `make test-load` planner/solver benchmark path unchanged.
- The human role walk is optional and informal; no
  completion record is required for Phase 2 or Phase 3 acceptance. The Phase
  3.6 automated baseline thresholds and measured values are recorded in
  [volume-baseline.md](volume-baseline.md).
- Baseline findings and candidate follow-ups, including measured read-model
  fan-out, are recorded in [volume-baseline.md](volume-baseline.md).
