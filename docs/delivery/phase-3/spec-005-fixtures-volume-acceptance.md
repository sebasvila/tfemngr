<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-12-20 | Updated bounded-read ceilings for review context and dossier from the measured P3.6 query-count baseline (35 queries each). | — |
| 1 | 2026-12-20 | New document. Frozen at P3.6 kickoff: phase-wide verification, P2.9 fixture/volume extension, synthetic files and limit boundaries, query/volume thresholds, acceptance and handoff contracts. | — |

# Spec 005 — Quality, fixtures, and acceptance

- **Phase:** 3
- **Type:** Spec
- **Status:** Active — frozen at P3.6 kickoff
- **Opened:** 2026-12-20
- **Package:** P3.6
- **Authoritative inputs:** [planning brief](planning-brief.md) D7; [plan](plan.md) §§2.6, 4 P3.6, 9; [spec-001](spec-001-term-enrolment-attempt-lifecycle.md), [spec-002](spec-002-submission-storage-files.md), [spec-003](spec-003-checks-advisor-evaluation-approval.md), and [spec-004](spec-004-dossier-access-deadlines-reminders.md) frozen contracts.
- **Related:** [detail register](detail-register.md) Q-111–Q-113, [CI and verification policy](../../guides/ci-policy.md), [human verification fixtures](../../operations/human-verification-fixtures.md), [realistic-volume fixture](../../operations/volume-fixtures.md), [volume baseline](../../operations/volume-baseline.md), [release versioning](../../guides/release-versioning.md).

This spec is a technical contract only. Package outcome, slices, acceptance ownership, and close-out stay in `plan.md`.

## 1. Scope

P3.6 owns:

1. phase-wide verification evidence for the P3.1–P3.5 contracts: migrations, authorization/object access, invariants/concurrency/storage failures, SQLite/PostgreSQL portability, bounded-read query counts, single-degree/DDST E2E paths, backup/restore checksum verification, visual checks, OpenAPI/client drift, and documentation freshness;
2. extension of the P2.9 human fixture tool and isolated realistic-volume fixture with Phase 3 submission, review, approval, dossier, and expiry data, synthetic files, metadata, verification, and reset/cleanup rules;
3. exact bounded-read/query-count ceilings and volume API/browser thresholds (Q-111);
4. Phase 3 acceptance (`acceptance.md`) and handoff (`handoff.md`) records written only after the implementation evidence is green.

Not in P3.6:

- new product features, domain/state/API changes, permissions, or Alembic revisions; P3.6 adds tests, fixtures/fixture data, and documentation only;
- production-only fixture/test routes, clocks, or controls; fixture code remains restricted to development/test environments;
- an evaluation clock, `--at` switch, persisted simulation time, or training facilities (D6 remains outside all phases);
- a standalone upload/deadline load benchmark; the existing 224-target committee/scheduling `make test-load` remains unchanged;
- a formal human role walk or mandatory manual walk script; `make visual` and the automated volume baseline are the required evidence;
- a multi-GB file-size stress dataset; synthetic files stay small and limit boundaries use configured test limits and targeted generated/sparse files.

## 2. Fixture and test conventions (Q-112/Q-113)

### 2.1 Namespaces, determinism, and guards

- P2.9 fixtures keep the `HV-*` reference namespace, `[HV ...]` titles, persona accounts, shared password `test-0000-ppp`, and `--anchor YYYY-MM-DD` date anchor.
- The volume profile keeps its separate `tfemngr-volume` Compose project, ports/volumes, profile-scoped manifest, realistic synthetic names/titles, `vol.` logins/emails, `VOL-*` references, seed, anchor, and scale `1–4`.
- Fixture generation is deterministic from `(anchor, seed/scale, scenario name, stable record key)`. Re-applying the same scenario or volume profile at the same anchor/seed/scale is an idempotent no-op returning identical manifest IDs/counts and creating no duplicate submissions, versions, files, grants, or outbox events. A conflicting existing state raises `FixtureError`/`VolumeError` instead of being silently repaired.
- Both CLIs keep the existing development/test-only guard; no fixture route is added to the API.
- P3 fixture scenarios and E2E tests derive dates from the anchor/deadline and use existing injectable service clock/seam fixtures when a boundary instant is required. Tests may pin clocks at `deadline - 1s`, `deadline`, and `deadline + 1s`, or fixed anchor instants; no runtime CLI/API clock control is introduced.
- `FixtureContext` may be extended with the P3.2/P3.3/P3.4 services and fixture-only clock/helper seams needed to drive real upload/review/approval/expiry services. Production service constructors and settings remain unchanged.

### 2.2 Synthetic files and stored metadata

Add one deterministic fixture helper (for example `backend/cli/fixtures/files.py`) shared by P2.9 scenarios and the volume builder:

- **Manuscript PDF:** a minimal valid one-page PDF (starts `%PDF-1.4`, valid page/catalog, computed xref offsets, trailer, `%%EOF`), small (< 4 KiB), with deterministic content derived from the stable record key (for example an ASCII comment/text containing the key). No current timestamps, random IDs, or host-dependent bytes.
- **Auxiliary ZIP:** a valid deterministic archive (`ZIP_STORED` entries, fixed DOS timestamp `1980-01-01 00:00:00`, fixed attributes, stable entry names/content derived from the key), small (< 4 KiB). Auxiliary fixtures use `.zip` with `application/zip`; `.tar.gz`/`.tgz` remain covered by validation tests and are not required in fixture files.
- **Filenames and kinds:** deterministic sanitized names ending `.pdf`/`.zip`; `file_kind` `MANUSCRIPT`/`AUXILIARY`; one manuscript per version and zero or one auxiliary per version. Different fixture keys yield different bytes/SHA-256 so storage metadata is not accidentally deduplicated across fixture rows.
- **Persistence:** fixture files are written through the P3.2 storage port/content-addressed path under the configured `files_root`, and corresponding `Submission`, `SubmissionVersion`, and `FileObject` rows carry the exact `sha256`, `size_bytes`, `media_type`, `original_filename`, and `storage_key`. No fixture may insert a `FileObject` row without the matching stored object, leave a stored fixture object without metadata, or leave temporary staging files behind.
- **Manifest IDs:** P2.9 scenario manifests add `submission`, `version`, `manuscript_file`, optional `auxiliary_file`, and `private_notice` IDs to the existing bundle IDs. The volume manifest adds manifest IDs for the baseline probes: `submission.review_attempt_id`, `submission.review_submission_id`, `submission.review_version_id`, `submission.approved_attempt_id`, `submission.approved_version_id`, `submission.expired_attempt_id`, and `submission.dossier_login`.
- **Verification:** `fixture-verify`/`volume-verify` checks expected records, states, metadata/file linkage, stored object existence, size and SHA-256, and no duplicate active version/active grant. Re-applying a verified fixture must not add rows or outbox events.
- **Cleanup/reset:** fixture code only touches its configured `files_root` and manifest/runtime paths. `human-verify-reset` and `make volume-up` remain the clean resets (both remove their own volumes/files); tests use isolated temporary runtime/file roots. Existing P3.2 orphan-cleanup CLI/worker behavior remains the cleanup mechanism; fixtures add no automatic deletion.

### 2.3 Per-file-limit boundary tests

Targeted tests exercise configured per-file limits without committing large files:

- Configure small limits for the test instance (for example manuscript `8192` bytes and auxiliary `4096` bytes; a second case may use a `1 MiB` limit with targeted generated/sparse files). Use the synthetic file helper to produce structurally valid PDF/ZIP content padded to an exact byte size, or seek/truncate to an exact size for sparse boundary cases.
- For each file kind test exactly `limit - 1`, `limit`, and `limit + 1` bytes: at or below the limit uploads succeed and record the exact size/SHA-256; `limit + 1` returns `413 SUBMISSION_FILE_TOO_LARGE`, creates no active version, leaves any previous active version unchanged, and leaves no temp/orphan object.
- Keep the existing aggregate budget-warning/metrics assertions and storage port integrity/failure tests in the same suite; no new upload/deadline benchmark is added.

## 3. P2.9 fixture catalogue extension (Q-113)

Keep the existing L0–L2 levels and all 19 existing scenarios/ordinary-single behavior. Register four new service-first scenarios in `SCENARIO_REGISTRY` (CLI choices derive from the registry, so the catalogue and `test_cli_accepts_every_scenario` stay current):

| Scenario | Degree/call | Final state after apply | Coverage purpose |
|---|---|---|---|
| `submission-review` | GINF single-degree, `HV-ORD` | Attempt `UNDER_REVIEW`; submission `OPEN`; active v2 with manuscript + auxiliary ZIP and superseded v1; one affirmative check recorded by `teacher1`, one check missing, advisor evaluation `DRAFT`, private notice draft; no dossier | Student version history/replacement/download; approver queue/review; checks/evaluation/notice editing |
| `submission-approved` | GINF single-degree, `HV-ORD` | Active committee with confirmed appointment; active version uploaded (manuscript + auxiliary), both checks, completed/frozen advisor evaluation and frozen private notice, normal approval by `teacher1`; attempt `APPROVED_FOR_DEFENCE`, submission `LOCKED`, version frozen; active grants for current committee; approval + dossier notifications queued | Approval freeze/lock/audit; committee dossier read/download with private notice and appointment, never checks/evaluation; access grants |
| `submission-expired` | GINF single-degree, `HV-ORD` | Active committee with confirmed appointment; uploaded unapproved active version (manuscript), then expiry at `HV-ORD` deadline via existing injectable expiry seam; attempt `EXPIRED`, appointment `CANCELLED` with `SUBMISSION_DEADLINE_EXPIRED`, ordinary `additional_call_eligible_at = deadline`; consolidated expiry notification queued; no dossier grants; dossier returns not-available | Deadline expiry, student expired state, appointment cancellation, additional-call eligibility, no dossier before approval |
| `submission-ddst-additional` | DDST double-degree, ordinary predecessor + `HV-ADD` | Ordinary attempt cancelled/replaced; `HV-ADD` additional attempt `APPROVED_FOR_DEFENCE` with reused active committee and available dossier; uploaded active version (manuscript), checks/evaluation/notice, normal approval before `HV-ADD` deadline; grants for reused committee | DDST degree snapshot + additional call + submission/approval/dossier reuse |

Scenario contract details:

- Files use the synthetic helper; `submission-review` has two versions with distinct manuscript checksums and one auxiliary ZIP; the other scenarios have one active version (the approved/expired/additional-DDST scenarios include auxiliary only where validations allow and the catalogue states it).
- Scenario builds use real P3.1–P3.4 services for topic/thesis/enrolment/committee/appointment/upload/review/approval/expiry where the service path allows; no bypass that creates incoherent state. Approval occurs at the scenario anchor before the relevant call deadline; expiry uses the scenario's deadline instant (not wall time) through the existing injectable clock seam.
- `run_checks` adds scenario-specific verification for submission state/version/file metadata/checks/evaluation/notice/grants/appointment/outbox/dossier availability; the human fixture catalogue (`docs/operations/human-verification-fixtures.md`) documents each new scenario, account, ID, and expected UI/API checks.
- Existing scenario tests (`test_scenario_applies_and_reapplies`) automatically cover the new registry entries; add focused tests for idempotent re-apply, exact file checksums, metadata linkage, expiry clock probes (before/at/after deadline), and approved-dossier visibility/absence of checks/evaluation in the dossier.

## 4. Volume fixture extension (Q-112/Q-113)

Keep the existing 320-thesis / 224-peak-call / 60-teacher scale-1 baseline and existing 324 attempts/committees/scheduling runs, while extending the profile deterministically to scale `1–4` with the following base (scale-1) additions on non-representative active attempts:

| Dataset | Scale-1 count / state | Notes |
|---|---|---|
| Submissions total | 42 (`42 * scale`) | 30 `UNDER_REVIEW`, 8 `APPROVED_FOR_DEFENCE`, 4 `EXPIRED`; representative thesis remains the existing service-first late-enrolment `ENROLLED` path |
| Submission versions | 52 (`52 * scale`) | 42 active + 10 superseded (10 of the 30 under-review submissions have v1 superseded + v2 active) |
| File objects | 62 (`62 * scale`) | 52 manuscript PDFs (one per version) + 10 auxiliary ZIPs on active versions (4 under-review, 4 approved, 2 expired) |
| Review records | 16 checks, 8 frozen evaluations, 4 frozen private notices | Only on the 8 approved submissions; checks are valid current-approver normal declarations, evaluations frozen with snapshot, private notice optional on 4 |
| Dossier grants | 24 active access grants (`24 * scale`) | Three current-committee grants per approved submission |
| Expired effects | 4 expired `T1-ORD` attempts (`4 * scale`) | Active version unapproved, `additional_call_eligible_at` = `T1-ORD` deadline, current appointment cancelled with `SUBMISSION_DEADLINE_EXPIRED`, no dossier grants |
| Approver slice | All 30 under-review submissions use `volteacher` as current approver | Makes `/approver/submissions` return a full 25-row first page (30 total) for the volume baseline |
| Dossier walk slice | At least one approved submission's active committee includes `volteacher2` | `submission.dossier_login` records that walk login; `submission.approved_attempt_id`/`version_id` point to it for dossier/baseline probes |

Concrete rules:

- Choose deterministic non-representative `T2-ORD` attempts for the 30 under-review and 8 approved submissions (assigned to `volteacher` for review as needed), and non-representative `T1-ORD` attempts for the 4 expired ones. Preserve existing committee/policy invariants and the representative service path.
- Store every synthetic file via the storage port under the volume runtime `files_root`; insert matching `Submission`, `SubmissionVersion`, `FileObject`, `CheckResult`, `Evaluation`, `PrivateApproverNotice`, `SubmissionAccessGrant` rows with coherent statuses/versions/timestamps. Expired slice attempts move to `EXPIRED` and their active appointments to `CANCELLED` with `cancel_reason='SUBMISSION_DEADLINE_EXPIRED'`, `cancelled_by_user_id=null`; all other active appointments remain unchanged.
- Add summary fields to the profile-scoped manifest (`volume-manifest.json`) and expected-count verification: `submissions=42*scale`, `submission_versions=52*scale`, `active_versions=42*scale`, `superseded_versions=10*scale`, `file_objects=62*scale`, `stored_file_bytes` (exact sum of generated file sizes), `under_review_submissions=30*scale`, `approved_submissions=8*scale`, `expired_submissions=4*scale`, `approved_checks=16*scale`, `approved_evaluations=8*scale`, `private_notices=4*scale`, `active_access_grants=24*scale`, and adjusted appointment counts `active_appointments=316*scale`, `cancelled_appointments=8*scale` (324 total rows unchanged). Existing non-submission counts/summary keys stay unchanged.
- `volume-verify` adds checks for the counts/states above, attempts/versions/file metadata and content-addressed objects (`sha256`, size, existence), frozen review snapshots/grants, expired appointment cancellation/eligibility, `volteacher` queue ownership, dossier walk-slice committee membership, and no orphan temp files. The existing 85 checks are extended (not replaced); tests and `docs/operations/volume-fixtures.md` update the documented check count and dataset table.
- Scale `2–4` multiplies all new counts and passes the same verification; dry-run summary reflects scale. Re-applying with a matching seed/anchor/scale remains a verified no-op; mismatched manifest still requires reset.
- `make volume-up`/`volume-down` lifecycle is unchanged; files and manifests remain isolated from `tfemngr-hv` and development stacks. No production-only route is added.

## 5. Query-count, volume, and browser thresholds (Q-111)

### 5.1 Bounded-read query-count ceilings

Add `tests/test_query_counts.py` coverage for the P3 read models. List endpoints compare a one-row/one-item request with a 25-row/25-item request and require `many <= one + 2`; every listed endpoint must also stay at or below its absolute ceiling (hard assertions):

| Endpoint (representative) | Comparison | Growth rule | Absolute ceiling |
|---|---|---|---:|
| `GET /api/v1/me/term-calendar` | 1 vs 10 calls/attempts | `many <= one + 2` | 25 |
| `GET /api/v1/my-thesis` | fixed shape | no per-row fan-out | 30 |
| `GET /api/v1/theses/{thesis_id}` | 1 vs 25 attempts | `many <= one + 2` | 35 |
| `GET /api/v1/attempts/{attempt_id}/submission` | fixed shape | no per-row fan-out | 15 |
| `GET /api/v1/submissions/{submission_id}/versions` | 1 vs 25 versions | `many <= one + 2` | 15 |
| `GET /api/v1/approver/submissions` | 1 vs 25 rows | `many <= one + 2` | 25 |
| `GET /api/v1/submission-versions/{version_id}/review` | fixed shape | no per-row fan-out | <mark class="revision">35</mark> |
| `GET /api/v1/attempts/{attempt_id}/dossier` | fixed shape | no per-row fan-out | <mark class="revision">35</mark> |
| `GET /api/v1/submission-versions/{version_id}/access-log` | 1 vs 25 rows | `many <= one + 2` | 20 |

Existing P2 query-count tests retain their ceilings/rules. Any new Phase 3 list/read endpoint not listed here follows the same bounded rule and must be added to this table with its measured ceiling before acceptance. Access-log/dossier/download query counts include the short access-log/audit write transaction where applicable.

### 5.2 Volume baseline probes and thresholds

Extend `backend.cli.volume_baseline` and `tools/volume/baseline_ui.mjs` for P3 surfaces using the manifest IDs above:

- API probes added: `teacher.approver.queue` (`volteacher`, `/api/v1/approver/submissions`, limit 25), `teacher.approver.review` (`volteacher`, `/api/v1/submission-versions/{review_version_id}/review`), `teacher.submission.status` (`volteacher`, `/api/v1/attempts/{review_attempt_id}/submission`), `teacher.submission.versions` (`volteacher`, `/api/v1/submissions/{review_submission_id}/versions`), `teacher.dossier` (`submission.dossier_login`, `/api/v1/attempts/{approved_attempt_id}/dossier` once), and `vice.access-log` (`volvice`, `/api/v1/submission-versions/{approved_version_id}/access-log`, limit 25). Existing P2 probes remain.
- Browser probes added at 1440×900: `teacher.approver-queue`, `teacher.approver-review`, `teacher.dossier` (using `submission.dossier_login`), and `vice.access-log` (using `approved_version_id`). Existing P2 browser routes remain.
- Fixed hard thresholds for the P3.6 baseline execution (`make volume-baseline` at default seed/anchor/scale):
  - every API probe returns HTTP 200 and every query-count value is at or below the §5.1 ceiling for that endpoint (existing P2 probes remain at or below `40` queries, preserving the measured P2 maximum of 36 with +4 headroom);
  - API median latency `<= 1000 ms` and maximum of the three repetitions `<= 3000 ms` per probe;
  - browser route time `<= 2000 ms`, total long-task duration `<= 500 ms`, maximum single long task `<= 300 ms`, no page/HTTP errors, and no JS heap observation above `100 MiB`;
  - volume verification passes all extended checks at scale 1 and scale-2 dry-run counts remain correct.
- A probe error, query-count ceiling breach, or latency/browser-budget breach makes `volume-baseline` exit non-zero and is recorded as a P3.6 finding/bug; thresholds are not raised silently. Record the measured P3.6 baseline (actual values, stack, schema head, anchor/seed/scale, artifact paths) in `docs/operations/volume-baseline.md`; the P2 diagnostic timings remain historical.
- Do not turn `make test-load` into an upload/deadline benchmark; its existing committee/scheduling records and thresholds stay as defined in the CI policy.

## 6. Phase-wide verification matrix

P3.6 consolidates/extends the package tests into the following acceptance evidence (new tests may live in `tests/test_p36_*.py` or extend the named package suites):

| Area | Required evidence |
|---|---|
| Migrations | Fresh upgrade from `0039_topic_request_access` through `0043_dossier_access_deadlines_reminders`, populated upgrade/downgrade chain, `make schema-check` green, linear revision assertions |
| Authorization / object access | Consolidated Phase 3 permission matrix across all seven roles for P3.1–P3.4 endpoints plus object-level denials (other student, non-approver, replaced/non-current committee, revoked grant, non-`VICEDEAN` exceptional approval, clerk mutation denial); Phase 2 management-read restrictions unchanged |
| Invariants/failures/concurrency | Existing P3.1–P3.4 concurrency/failure-injection suites green; PostgreSQL portability coverage extended where `TFEM_TEST_POSTGRES_URL` is set to exercise migration head and a Phase 3 upload/review/approval/dossier/access-log/reminder flow plus concurrent active-version winner/loser and idempotent replay/dedupe checks; SQLite full suite remains mandatory in the fast lane |
| Query counts | §5.1 tests with one-row/full-page comparison and absolute ceilings; volume baseline query counts under ceiling |
| Single-degree E2E | `test_phase3_e2e.py` single-degree path from confirmed enrolment/committee through upload (manuscript + auxiliary), replacement/version history, checks, rubric draft/submit, private notice, normal approval, dossier list/download, and access-log record |
| DDST/additional/expiry E2E | `test_phase3_e2e.py` DDST path from ordinary attempt upload/unapproved expiry through additional-call eligibility/calendar visibility, appointment cancellation, Registrar-confirmed additional enrolment, committee reuse, upload/approval, and dossier distribution |
| Backup/restore | Real submitted manuscript + auxiliary (multiple versions) backup manifest/checksum verification, restore to clean database/file root, API download byte equality and integrity rehash; tamper detection fails without restoring silently |
| Fixtures/volume | §3/§4 scenarios and volume counts/files/checksums/cleanup/idempotent re-apply; `make volume-verify` green; `make volume-baseline` thresholds green and baseline recorded; `fixture-verify` green for each new scenario |
| Visual/frontend | `make visual` green at 390/1440 px (including P3.5 surfaces), frontend lint/typecheck/tests/build green, no raw API `detail` as primary copy (existing P3.5 tests) |
| Contracts/docs | `make api-check`/OpenAPI-client drift green, `make check` green, architecture/guides/operations docs updated where P3.6 changes fixtures/volume/verification; no production fixture routes |

## 7. Acceptance, handoff, and documentation

- `docs/delivery/phase-3/acceptance.md` is written only after the evidence above exists. It maps every Phase 3 definition-of-done item, plan §9 verification item, D1–D7 (with the D4 addendum; D6 outside phases), and D7 fixture/volume/concurrency/backup/query-count/visual evidence to concrete test files, commands, and recorded results (including test counts, visual pass/skip counts, volume-verify check count, baseline artifact paths/values, schema head). It records owner acceptance status/date once accepted.
- `docs/delivery/phase-3/handoff.md` is written with the accepted schema head, stable Phase 3 contracts/interfaces, fixture/volume commands and accounts, verification commands, deferred Phase 4/5/6 boundaries, and release/tag handoff. Follow `docs/guides/release-versioning.md`; update `docs/delivery/releases.md` when a tag is created/reserved; tag `v0.4.0` from `main` only after acceptance evidence and gates are green.
- Update `docs/operations/human-verification-fixtures.md` (new scenarios/accounts/IDs/files), `docs/operations/volume-fixtures.md` (extended counts/checks/baseline commands), `docs/operations/volume-baseline.md` (P3.6 measured baseline), and any changed verification/backup/runbook wording. Do not add production fixture controls or claim unmeasured values.
- Keep `docs/delivery/phase-3/plan.md`/`README.md` as the package status/close-out record under the revision-marking policy; `acceptance.md`/`handoff.md` follow the same revision-history format as delivery records.

## 8. Errors and constraints

P3.6 introduces no runtime API error codes or endpoints. Boundary/authorization/storage tests assert existing stable codes (`SUBMISSION_FILE_TOO_LARGE`, `STALE_VERSION`, `SUBMISSION_DEADLINE_PASSED`, `SUBMISSION_LOCKED`, `SUBMISSION_DOSSIER_NOT_AVAILABLE`, `SUBMISSION_FILE_INTEGRITY_ERROR`, etc.) and localized primary-copy behavior remains owned by P3.5. Fixture CLI errors remain development/test-only `FixtureError`/`VolumeError` messages, never production responses. Any defect found while implementing P3.6 is recorded in `bugs-NNN` rather than changing this spec; any scope/policy change requires a plan amendment.
