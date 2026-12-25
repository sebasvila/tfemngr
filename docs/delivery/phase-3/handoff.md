<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 4 | 2026-12-25 | Recorded Project owner acceptance, refreshed the schema head to `0047_defence_calendar_agenda` and migration chain through `0047`, added Amendments 001–003 and resolved-bug stable contracts, final local/CI verification counts, and the updated release/tag handoff. | — |
| 3 | 2026-12-20 | Corrected handoff status: owner acceptance and release tagging remain pending; `v0.4.0` is reserved and not tagged. | — |
| 2 | 2026-12-20 | Recorded owner acceptance of Phase 3 and updated the release/tag handoff note. | — |
| 1 | 2026-12-20 | New document. Phase 3 technical handoff at schema head `0043_dossier_access_deadlines_reminders`, including stable contracts, fixtures/volume commands and accounts, verification commands, deferred boundaries, and release/tag handoff. | — |

# Phase 3 handoff — Submission, approver review, and term-enrolment lifecycle

**Date:** <mark class="revision">2026-12-25</mark><br />
**Status:** <mark class="revision">Accepted — Phase 3 closed by the Project owner on 2026-12-25; handoff to Phase 4 ready.</mark><br />
**Accepted baseline:** Phase 2 accepted 2026-12-17 (tag `v0.3.0`) at schema head `0039_topic_request_access`.<br />
**Phase 3 schema head:** <mark class="revision">`0047_defence_calendar_agenda` (linear chain from `0039_topic_request_access` through `0040_term_enrolment_lifecycle`, `0041_submission_storage_versioning`, `0042_checks_advisor_evaluation`, `0043_dossier_access_deadlines_reminders`, `0044_co_advisor_and_oversight_access`, `0045_review_text_limits`, `0046_text_length_categories`, and `0047_defence_calendar_agenda`).</mark><br />
**Release target:** <mark class="revision">`v0.4.0` — Submission accepted 2026-12-25; finalize the release record and annotated tag from `main` under [release-versioning.md](../../guides/release-versioning.md).</mark><br />
**Acceptance:** [Phase 3 acceptance record](acceptance.md)<br />
**Plan:** [Phase 3 plan](plan.md) · [README](README.md) · [specs](README.md#21-delivery-records)

## 1. Handoff scope

Phase 3 implements the accepted D1–D7 contracts for confirmed term enrolment and

- call-level attempts with global one-active term-enrolment invariants, lifecycle corrections, deadline expiry, additional-call eligibility, and post-defence hooks;
- immutable submission versions with one mandatory PDF and optional auxiliary file, content-addressed storage, validation/limits, budgets, cleanup, authorized logged downloads, and upload concurrency controls;
- approver check declarations, versioned advisor evaluation schemes/rubrics/evaluations, optional private notice, normal approval, and `VICEDEAN` exceptional Academic Administration approval;
- approval freeze/lock, current-committee dossier projection/downloads, access grants and revocation history, append-only sensitive access logging, actor-silent notifications, and idempotent reminders;
- role-scoped bilingual UI surfaces, evaluation-scheme administration, visual checks at 390/1440 px, and localized primary error copy;
- P3.6 quality evidence: migration/authorization/invariant/E2E/query-count/limit/backup tests, extended P2.9 and isolated realistic-volume fixtures, deterministic synthetic files, volume verification and baseline thresholds, and operations documentation.

P3.6 is tests, fixture data, and documentation only. It adds no domain table,
migration, production route, production fixture control, evaluation clock,
`--at` switch, or standalone upload/deadline load benchmark.

<div class="revision">

**Closure delta (2026-12-25).** The accepted Phase 3 scope additionally
includes Amendment 001 (shared six-category text-length policy and migration
`0046_text_length_categories`), Amendment 002 (normative iconography register
and shared `Icon` migration), Amendment 003 (teacher TFE duty agenda and
authenticated iCalendar export, migration `0047_defence_calendar_agenda`), all
items in resolved bugs-001, bugs-002, and bugs-003 (including migrations
`0044_co_advisor_and_oversight_access` and `0045_review_text_limits`), the
post-amendment dossier-credits and `/me/committees` `other_members`/Agenda/
Committee-participation changes, and the closure fixes `9218a39` and `97b2981`.
The scope is frozen through `97b2981`; the detail register is closed with no
open items.

</div>

## 2. Stable Phase 3 contracts and interfaces

| Area | Stable contract |
|---|---|
| Term enrolment and attempts | `TermEnrolment` aggregate (`ACTIVE`, `CLOSED`, `EXPIRED`, `CANCELLED`), one active enrolment per student globally, call-level `ThesisAttempt` children, `additional_call_eligible_at` set to the deadline instant, expiry/approval serialization, appointment/committee reconciliation, and explicit owner-approved bounded backfill CLI (`backend.cli.deadlines`). `ThesisTermOutcome` stays thesis+term with optional enrolment link; Phase 4 owns result triggers. |
| Submission storage and versions | `Submission` (`OPEN`/`LOCKED`), immutable `SubmissionVersion` (`ACTIVE`/`SUPERSEDED`), `FileObject` metadata, `StoragePort`/`ValidationPort` with local content-addressed storage under `settings.files_root`, per-file and aggregate budget settings, upload idempotency/content dedupe, authorized student/current-approver downloads, integrity rehash, and worker/CLI cleanup (`backend.cli.files`). <mark class="revision">Read surfaces expose deterministic `display_filename` titles composed from student, truncated thesis title, call, version, and validated extension while retaining `original_filename` as provenance/audit metadata; `SUBMISSION_CO_ADVISOR_READ` grants read-only co-advisor metadata and active/prior file access.</mark> |
| Checks, review, approval | `CheckResult` normal declarations (both affirmative checks mandatory), versioned `EvaluationScheme`/`Rubric`/`RubricDimension`, advisor `Evaluation` draft→completed→frozen snapshot, optional `PrivateApproverNotice`, `ExceptionalApproval`, approver queue/review endpoints, binary normal approval, and `VICEDEAN`-only exceptional approval with reason/audit/later-attempt rules. <mark class="revision">Shared text limits and form/acknowledgement rules govern both approval pages; evaluation-scheme administration writes and navigation are restricted to `SUPERUSER`.</mark> |
| <mark class="revision">Text-length categories (Amendment 001)</mark> | <mark class="revision">`backend/shared/text_limits.py` and `frontend/src/forms/textLimits.ts` define six shared categories: `code` 32, `reference` 80, `line` 140, `paragraph` 320, `page` 2500, and `file` 255. Database checks, Pydantic/OpenAPI, service/CSV validation, and frontend controls must stay aligned. Migration `0046_text_length_categories` applies the categories, truncates over-limit legacy values with unique-collision abort, adds portable paragraph/page checks, and renames `registrar_task.degree_code` to a singular `String(32)`. Phase 4 text fields must reuse these categories and shared controls.</mark> |
| <mark class="revision">Iconography (Amendment 002)</mark> | <mark class="revision">`frontend/src/components/Icon.tsx` and `iconRegistry.ts` provide the curated Lucide-backed typed registry; all app icons use the shared `Icon` component and `icon-action`/token styles, with no inline `<svg>` or direct Lucide imports outside the registry. The normative register and accessible-label/tooltip standard are in [iconography.md](../../guides/iconography.md); preserve the registry and guardrails when adding UI.</mark> |
| <mark class="revision">Teacher duty agenda and calendar export (Amendment 003)</mark> | <mark class="revision">Migration `0047_defence_calendar_agenda` adds `DefenceCalendarEvent` (stable `event_key`, monotonic `revision`, `last_modified_at`) and `DefenceCalendarParticipant` (bounded cancellation/removal tombstones). `GET /api/v1/me/defence-agenda` returns confirmed teacher-duty appointments in the upcoming plus past-30-days window with role context and `is_past`; `GET /api/v1/me/defence-agenda.ics` returns the deterministic authenticated `text/calendar` export with stable UID/`SEQUENCE`, ETag/304, and no subscription, feed, capability URL, or token route. Event content is standard only; provisional appointments and a dual-profile user's own student defence are excluded.</mark> |
| Dossier, access, notifications, reminders | `SubmissionAccessGrant` with revoke/regrant history, `SubmissionAccessLog` append-only access events, dossier projection/downloads (approved files, frozen private notice, committee, available appointment; never checks/evaluation), transactional outbox templates, actor-silent/consolidated recipients, and idempotent reminder worker/per-entity-deadline dedupe keys. <mark class="revision">Dossier metadata includes snapshotted thesis `credits`; `VICEDEAN` (all degrees) and degree-scoped `DEGREE_COORDINATOR` have read-only approved-dossier access with explicit oversight audit scopes; `/me/committees` exposes `other_members` short/full names and roles excluding the caller.</mark> |
| Read models and ceilings | Paginated/bounded reads for term calendar, My Thesis, thesis detail, submission/status/versions, approver queue/review, dossier, access log, and oversight surfaces. P3 read ceilings are fixed in [spec-005 §5.1](spec-005-fixtures-volume-acceptance.md#51-bounded-read-query-count-ceilings) and tested in `tests/test_p36_query_counts.py` and the P2 query-count suite. <mark class="revision">Supervisor-role scope resolution is combined so teacher submission status/versions remain within the 15-query ceiling; final volume baseline records `15/15` for both.</mark> |
| UI surfaces | Student submission/workspace, approver queue/review, exceptional-approval screen restricted to `VICEDEAN`, evaluation-scheme admin, committee dossier, oversight/access-log/reminder surfaces, role/navigation guards, CA/EN copy, and `ProblemAlert` localized primary-copy boundary. <mark class="revision">Teacher `/my-defence` exposes a plain chronological **Agenda** tab with direct rail entry, past marking, and `.ics` download, and a **Committee participation** tab retaining the **Committee / Tribunal** other-members column and issue/dossier access; dossier metadata displays degree, level, and credits.</mark> |
| P2.9 fixture tool | Dev/test-only CLI and `fixture-verify`; L0–L2 base pack and 23 scenarios including `submission-review`, `submission-approved`, `submission-expired`, and `submission-ddst-additional`; deterministic synthetic PDF/ZIP files under configured `files_root`; scenario manifests expose submission/version/file/private-notice IDs. |
| Isolated volume profile | Separate `tfemngr-volume` Compose project/ports/volumes; default 320 theses/224 peak/60 teachers plus Phase 3 scale-1 dataset (42 submissions, 52 versions, 62 file objects, 16 checks, 8 frozen evaluations, 4 private notices, 24 active grants, 316 active/8 cancelled appointments), scale 1–4, 92 verification checks, and P3.6 baseline probes/thresholds. |

## 3. Fixture and volume commands and accounts

### 3.1 Human verification fixtures

```bash
make human-verify-up
make human-verify-fixtures FIXTURE_SCENARIO=submission-review
make fixture-status
make fixture-verify
make human-verify-accounts
make human-verify-reset
```

The shared password is `test-0000-ppp`; `admin` and `clerkadmin` require MFA
and `make human-verify-accounts` prints their dev-only TOTP secrets. The new
Phase 3 scenarios are documented in
[human-verification-fixtures.md](../../operations/human-verification-fixtures.md)
§4.12:

- `submission-review` — GINF `stud1`/`teacher1`; under-review v2 with manuscript +
  auxiliary, superseded v1, one check, draft evaluation/notice, no dossier.
- `submission-approved` — GINF `stud1`/`teacher1` and committee; approved/locked
  version, frozen review/notice, confirmed appointment, dossier grants.
- `submission-expired` — GINF `stud1`/`teacher1` and committee; expired at the
  `HV-ORD` deadline, cancelled appointment, additional-call eligible, no dossier.
- `submission-ddst-additional` — DDST `stud4`/`teacher1`; cancelled ordinary
  predecessor and approved/locked `HV-ADD` additional attempt with reused
  committee and dossier.

All scenarios are deterministic and idempotent at one anchor; verification
re-hashes stored objects and checks metadata/temporary-file cleanup.

### 3.2 Realistic volume profile

```bash
make volume-up
make volume-fixture VOLUME_SEED=20261217 VOLUME_SCALE=1
make volume-verify
make volume-status
make volume-accounts
make volume-baseline
make volume-down
```

Default scale 1 uses seed `20261217`; `VOLUME_SCALE=1..4` supports multiplied
counts. The volume accounts use `vol.` logins and the shared password
`test-0000-ppp`; MFA is mandatory for `voladmin` and `volclerkadmin`. Relevant
Phase 3 walk/persona accounts are `volteacher` (approver queue/review),
`volteacher2` (approved dossier committee member), `volvice` (access log), and
`volstud1`/`volstud3` (student views). `make volume-verify` reports `92/92
checks passed` at default scale, and `make volume-baseline` records
`build/volume/api-baseline.json`, `ui-baseline.json`, and `manifest.json`.
The measured baseline, thresholds, and fixtures are recorded in
[volume-fixtures.md](../../operations/volume-fixtures.md) and
[volume-baseline.md](../../operations/volume-baseline.md). <mark class="revision">The final closure re-run on 2026-12-25 at schema head `0047_defence_calendar_agenda` and anchor `2026-12-25` also passed `92/92` checks and all baseline budgets.</mark>

## 4. Verification commands

Run from the repository root:

```bash
make check          # backend lint/types/tests/coverage, frontend lint/typecheck/tests/audit/build, schema-check, api-check
make visual         # Playwright visual checks at 390 and 1440 px (including 768 px tablet coverage)
make schema-check   # fresh Alembic upgrade to 0047_defence_calendar_agenda + alembic check
make api-check      # OpenAPI document and generated TypeScript client drift
make test-load      # retained 224-target committee/scheduling load baseline
make volume-up      # isolated volume apply + volume-verify (92/92)
make volume-baseline
make architecture-html
```

<mark class="revision">Final closure verification on code commit `97b2981`
(2026-12-25): `make check` passed (backend 492 passed, 2 skipped, 5 deselected,
88.10% coverage; frontend 500 tests across 69 files; lint/typecheck/audit/build,
schema-check, and api-check green); `make visual` passed 91 with 7
project-specific skips; `make test-load` passed 3 with 2 PostgreSQL variants
skipped (`494 deselected`); `make volume-up`/`volume-verify` passed 92/92;
`make volume-baseline` passed all 29 API and 13 browser probes; CI run
`51774315341` passed Backend, PostgreSQL, Frontend, and Containers; Secret scan
run `51774315399` passed.</mark>

PostgreSQL portability runs when `TFEM_TEST_POSTGRES_URL` is configured in CI:
`tests/test_postgres_smoke.py` verifies migration head, the Phase 3
upload/review/approval/dossier/access-log/reminder flow, and concurrent
active-version/replay checks. It was also run locally against ephemeral
PostgreSQL 16 (`2 passed`); default local SQLite runs skip that matrix test when
the variable is unset, while the full SQLite suite remains mandatory in the
fast lane. <mark class="revision">The final CI PostgreSQL job passed on
`97b2981`.</mark>
Detailed counts and evidence paths are in [acceptance.md](acceptance.md).

The mandatory 224-target committee/scheduling `make test-load` target remains
unchanged; P3.6 adds no standalone upload/deadline benchmark. Automated
visual/baseline evidence is required; a human role walk remains optional and
informal.

## 5. Deferred Phase 4/5/6 boundaries

- **Phase 4 — Defence and results:** consume the approved-for-defence state,
  dossier, hooks, and audit/outbox records to implement defence acts,
  attendance/incidence minutes, committee evaluations/rubrics, global
  weights/final calculation, results/`NP`, honours, grade transfer, and
  end-of-defence-window closure. Do not infer approval from uploads or results
  from appointments, and keep private notices out of student/public surfaces.
- **Phase 5 — Public information and retention:** public directory/KPIs,
  confidentiality expiry, retention exports/purge, and corrections console;
  preserve frozen review/dossier/access history and never expose private
  notices or advisor evaluations through public projections.
- **Phase 6 — Evolution and scale:** object storage behind the storage port,
  automated plagiarism/format adapters behind the validation port, malware
  scanning if required, corporate OIDC, direct registrar integration, and the
  PostgreSQL replacement path without changing the Phase 3 domain contracts.
- **D6 evaluation time:** the evaluation-time/simulation proposal remains
  outside all current phases. Do not add an evaluation clock, simulation time,
  `--at` switch, or production fixture/test bypass without an explicit owner
  decision and plan amendment.
- **Known operational limits:** the P3.6 baseline is diagnostic/acceptance
  evidence, not an SLA; event delivery and reminders run through the existing
  outbox/worker pipeline; pre-Phase-3 past-deadline attempts require the
  explicit owner-approved backfill rather than silent worker processing.

## 6. Release and tag handoff

<div class="revision">

Follow [release-versioning.md](../../guides/release-versioning.md):

1. Project owner acceptance is recorded in [acceptance.md](acceptance.md) on
   2026-12-25.
2. Final gates and CI are green on the accepted code commit `97b2981`; keep
   `make check`, `make visual`, `make schema-check`, `make api-check`,
   `make test-load`, `make volume-verify`, and `make volume-baseline` green.
3. Update [releases.md](../releases.md) to move `v0.4.0` from Reserved tags to
   Tagged releases, recording the release commit, schema head
   `0047_defence_calendar_agenda`, and acceptance record. Then create the
   annotated tag `v0.4.0` from `main` on the release-record commit and push it
   explicitly with `git push origin v0.4.0` (never `git push --tags`). The tag
   annotation must include the phase outcome, schema head
   `0047_defence_calendar_agenda`, acceptance record path, verification
   commands/counts, image tag `tfemngr-api:v0.4.0`, and the forward-only
   migration/verified-backup rollback note for the linear `0039`→`0047` chain.
4. Never move or delete a published tag; use a new patch tag for
   post-acceptance fixes. Create the tag only from a green release-record commit
   on `main`.

</div>
