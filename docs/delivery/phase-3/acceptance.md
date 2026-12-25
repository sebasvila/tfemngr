<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 4 | 2026-12-25 | Recorded final closure scope at schema head `0047_defence_calendar_agenda` (base P3.1–P3.6, Amendments 001–003, resolved bugs-001–003, and post-amendment fixes through `97b2981`), final local/CI verification evidence, and Project owner acceptance on 2026-12-25; removed pending-acceptance and reserved-tag wording. | — |
| 3 | 2026-12-20 | Corrected acceptance status: owner acceptance has not been recorded; reverted Phase 3/P3.5/P3.6 status and release handoff to pending owner review (`v0.4.0` remains reserved). | — |
| 2 | 2026-12-20 | Recorded owner acceptance of Phase 3 and closed P3.5/P3.6; completed the sign-off and release/tag handoff. | — |
| 1 | 2026-12-20 | New document. Phase 3 technical acceptance evidence at schema head `0043_dossier_access_deadlines_reminders`, mapped to spec-005, plan §9, planning brief D1–D7, and the definition of done. | — |

# Phase 3 acceptance record

**Date:** <mark class="revision">2026-12-25</mark><br />
**Status:** <mark class="revision">Accepted — Project owner accepted Phase 3 on 2026-12-25; Phase 3 is closed.</mark><br />
**Phase status:** <mark class="revision">Closed at schema head `0047_defence_calendar_agenda`; final gates and CI passed on code commit `97b2981`. [handoff.md](handoff.md) is ready for Phase 4.</mark><br />
**Accepted baseline:** Phase 2 accepted 2026-12-17 (tag `v0.3.0`) at schema head `0039_topic_request_access`.<br />
**Schema head:** <mark class="revision">`0047_defence_calendar_agenda` (linear chain from `0039_topic_request_access` through `0040_term_enrolment_lifecycle`, `0041_submission_storage_versioning`, `0042_checks_advisor_evaluation`, `0043_dossier_access_deadlines_reminders`, `0044_co_advisor_and_oversight_access`, `0045_review_text_limits`, `0046_text_length_categories`, and `0047_defence_calendar_agenda`).</mark><br />
**Plan:** [Phase 3 plan](plan.md) · [README](README.md) · [spec-005](spec-005-fixtures-volume-acceptance.md)<br />
**Amendments:** <mark class="revision">[Amendment 001](amend-001.md) · [Amendment 002](amend-002.md) · [Amendment 003](amend-003.md)</mark><br />
**Handoff:** [Phase 3 handoff](handoff.md)<br />
**Architecture:** [Architecture source](../../architecture.md)

## 1. Scope verified

Phase 3 implements the accepted D1–D7 contracts: term-enrolment and
call-level attempt lifecycle; immutable submission storage/versioning and
authorized downloads; checks, advisor rubrics/evaluations, private notice, and
normal/exceptional approval; committee dossier, access grants/log, notifications,
and reminders; role-scoped bilingual UI surfaces; and P3.6 quality evidence,
fixtures, volume baseline, and documentation.

P3.6 itself is tests, fixture/fixture data, and documentation only. It adds no
domain tables, migrations, production routes, production fixture controls,
evaluation clock/`--at`, or standalone upload/deadline benchmark.

<div class="revision">

**Closure scope (frozen 2026-12-25 through code commit `97b2981`).** Phase 3
acceptance covers the base P3.1–P3.6 contracts plus Amendment 001 (shared
six-category text-length policy and migration `0046_text_length_categories`),
Amendment 002 (normative iconography register and shared `Icon` migration),
Amendment 003 (teacher TFE duty agenda and authenticated iCalendar export,
migration `0047_defence_calendar_agenda`), all items in resolved bug reports
[bugs-001](bugs-001.md), [bugs-002](bugs-002.md), and [bugs-003](bugs-003.md)
(including migrations `0044_co_advisor_and_oversight_access` and
`0045_review_text_limits`, automatic display filenames, co-advisor and
oversight dossier access, dossier credits, `/me/committees` other members,
simplified Agenda rows, and the restored Committee column), and the closure
verification fixes `9218a39` (clock-independent fixture tests) and `97b2981`
(submission-read query ceilings). No further Phase 3 code or UI changes are in
scope. The detail register is closed with no open items.

</div>

## 2. Technical evidence

### <mark class="revision">2.1 P3.6 baseline evidence (2026-12-20, schema head `0043_dossier_access_deadlines_reminders`)</mark>

| Check | Result |
|---|---|
| Backend suite | 451 passed, 2 skipped, 5 load tests deselected; 87.84% coverage |
| Frontend suite | 372 tests passed (59 test files); lint, typecheck, audit (0 vulnerabilities), and production build passed |
| Visual regression | 53 passed, 3 project-specific skips at 390 and 1440 px |
| Static checks | Ruff, format check, mypy (249 source files), ESLint, and TypeScript passed |
| Build | Vite production build passed |
| API contract | `make api-check` passed; `docs/openapi.json` and generated TypeScript client are current |
| Schema | `make schema-check` passed on a fresh SQLite database reaching `0043_dossier_access_deadlines_reminders` with no Alembic drift; populated `0039`→`0043` upgrade/downgrade/re-upgrade chain tested |
| Authorization | `tests/test_p36_authorization.py` asserts the Phase 3 permission matrix across all seven roles, representative endpoint statuses, and object-level denials (other student, non-approver, revoked grant, non-current committee, non-`VICEDEAN` exceptional approval, clerk mutations); existing P3.1–P3.4 authorization suites cover endpoint-specific cases |
| Phase 3 domain/E2E | `tests/test_phase3_e2e.py` covers single-degree enrolment→upload/replacement→checks/rubric/notice→approval→dossier/download/access-log and DDST ordinary upload/expiry→additional-call calendar visibility→Registrar-confirmed additional enrolment→committee reuse→approval→dossier distribution |
| Migrations | `tests/test_p36_migrations.py` asserts linear chain from `0039_topic_request_access` through `0043_dossier_access_deadlines_reminders`, stepwise populated upgrade, populated downgrade to `0039`, and re-upgrade head preserving Phase 2 thesis data |
| Query counts | `tests/test_p36_query_counts.py` measures all spec-005 §5.1 endpoints with absolute ceilings and one-vs-many growth (`many <= one + 2`); existing `tests/test_query_counts.py` P2 ceilings retained |
| Backup/restore | `tests/test_p36_backup_restore.py` verifies multi-version manuscript+auxiliary backup manifest/SHA-256 checksums, restore to clean DB/file root, integrity rehash, API download byte equality, and tamper detection without restore; existing `tests/test_submission_operations.py` storage failure/metrics/cleanup tests remain green |
| PostgreSQL portability | `tests/test_postgres_smoke.py` validated locally against an ephemeral PostgreSQL 16 container: `2 passed` (migration head, authenticated API, Phase 3 upload/review/approval/dossier/access-log/reminder flow, concurrent active-version winner/loser, and idempotent replay/dedupe); plain SQLite `make check` skips these two tests unless `TFEM_TEST_POSTGRES_URL` is set, and CI supplies PostgreSQL 16 |
| Retained load baseline | `make test-load` passed unchanged: `3 passed, 2 skipped, 453 deselected` (SQLite 224-target committee/scheduling load tests; PostgreSQL variants skipped locally because `TFEM_TEST_POSTGRES_URL` was unset); no standalone upload/deadline benchmark added |
| Fixtures | `tests/test_p36_fixtures.py`, `tests/test_cli_fixture_scenarios.py`, and `tests/test_human_verification_fixture.py` cover all 23 P2.9 scenarios including the four new service-first Phase 3 scenarios, exact synthetic file SHA-256/size/metadata, storage verification, idempotent re-apply, expiry `deadline-1s`/`deadline`/`deadline+1s` probes, and dossier visibility/checks/evaluation exclusion |
| Per-file limits | `tests/test_p36_limits.py` covers manuscript `limit-1`/`limit`/`limit+1` and auxiliary `limit-1`/`limit`/`limit+1` with `413 SUBMISSION_FILE_TOO_LARGE`, previous active version preservation, no orphan/temp files, and exact stored size/SHA-256 |
| Volume fixture | `make volume-up` + `make volume-verify`: `92/92 checks passed` at scale 1; scale 2 full apply/verify and scale 2–4 count properties covered in `tests/test_cli_volume.py` |
| Volume baseline | `make volume-baseline` passed with 29 API probes and 13 browser routes under fixed thresholds; artifacts `build/volume/api-baseline.json`, `ui-baseline.json`, `manifest.json`; measured values recorded in [volume-baseline.md](../../operations/volume-baseline.md) |
| Fixture/volume docs | [human-verification-fixtures.md](../../operations/human-verification-fixtures.md), [volume-fixtures.md](../../operations/volume-fixtures.md), [volume-baseline.md](../../operations/volume-baseline.md), [runbook.md](../../operations/runbook.md), [ci-policy.md](../../guides/ci-policy.md), and [volume-walk-record.md](../../operations/volume-walk-record.md) updated |
| Production fixture routes | None added; fixture CLIs remain development/test-only guarded |

Local gate commands:

```bash
make check
make visual
make schema-check
make api-check
make volume-up          # applies fixture and runs volume-verify (92/92)
make volume-baseline
```

### <mark class="revision">2.2 Final closure verification (2026-12-25, code commit `97b2981`, schema head `0047_defence_calendar_agenda`)</mark>

| Check | Result |
|---|---|
| <mark class="revision">Final code commit</mark> | <mark class="revision">`97b2981`; `main` matches `origin/main`; working tree clean</mark> |
| <mark class="revision">Backend suite</mark> | <mark class="revision">492 passed, 2 skipped, 5 load tests deselected; 88.10% coverage</mark> |
| <mark class="revision">Frontend suite</mark> | <mark class="revision">500 tests passed (69 test files); lint, typecheck, audit (0 vulnerabilities), and production build passed</mark> |
| <mark class="revision">Visual regression</mark> | <mark class="revision">91 passed, 7 project-specific skips at 390 and 1440 px, including 768 px tablet coverage from Amendment 002</mark> |
| <mark class="revision">Static checks</mark> | <mark class="revision">Ruff, format check, mypy (258 source files), ESLint, and TypeScript passed</mark> |
| <mark class="revision">API contract</mark> | <mark class="revision">`make api-check` passed; `docs/openapi.json` and generated TypeScript client are current</mark> |
| <mark class="revision">Schema</mark> | <mark class="revision">`make schema-check` reached `0047_defence_calendar_agenda` on a fresh SQLite database with no Alembic drift; `tests/test_p36_migrations.py` covers the linear `0039`→`0047` chain and populated upgrade/downgrade/re-upgrade</mark> |
| <mark class="revision">CI and secret scan</mark> | <mark class="revision">CI run `51774315341` passed Backend, PostgreSQL, Frontend, and Containers; Secret scan run `51774315399` passed, both on `97b2981`</mark> |
| <mark class="revision">Closure regression coverage</mark> | <mark class="revision">`tests/test_cli_fixture_scenarios.py` and `tests/test_cli_fixtures.py` freeze the fixture clock for fixed anchors (`9218a39`); `tests/test_p36_query_counts.py` asserts teacher submission status/versions ceilings and `97b2981` restores `15/15` queries</mark> |
| <mark class="revision">Retained load baseline</mark> | <mark class="revision">`make test-load`: 3 passed, 2 PostgreSQL variants skipped locally, 494 deselected (5 load tests selected; 5:26); no standalone upload/deadline benchmark added</mark> |
| <mark class="revision">Volume fixture</mark> | <mark class="revision">`make volume-up` + `make volume-verify` on the rebuilt final image: `92/92 checks passed` at scale 1 (seed `20261217`, anchor `2026-12-25`)</mark> |
| <mark class="revision">Volume baseline</mark> | <mark class="revision">`make volume-baseline` passed with all 29 API probes and 13 browser routes within fixed budgets; `teacher.submission.status` and `teacher.submission.versions` at `15/15` queries; artifacts `build/volume/api-baseline.json`, `ui-baseline.json`, `manifest.json`</mark> |
| <mark class="revision">Architecture build</mark> | <mark class="revision">`make architecture-html` built successfully (16 Mermaid blocks)</mark> |
| <mark class="revision">Amendments and bug records</mark> | <mark class="revision">Amendments 001–003 implemented and verified; all items in bugs-001, bugs-002, and bugs-003 resolved; `detail-register.md` closed with no open items</mark> |
| <mark class="revision">Production fixture routes</mark> | <mark class="revision">None added; fixture and volume CLIs remain development/test-only guarded</mark> |

<mark class="revision">Final gate commands:</mark>

```bash
make check
make visual
make schema-check
make api-check
make test-load
make volume-up
make volume-baseline
make architecture-html
```

## 3. Spec-005 §6 phase-wide verification matrix

| Area | Evidence |
|---|---|
| Migrations | <mark class="revision">`tests/test_p36_migrations.py` (linear chain and populated stepwise chain `0039`→`0047`, downgrade to `0039`, re-upgrade head); `tests/test_term_enrolment_migration.py`, `tests/test_submission_operations.py`, `tests/test_reviews_schemes.py`, `tests/test_p34_migration.py`, `tests/test_text_limits.py`, `tests/test_defence_agenda.py`; `make schema-check` green at `0047_defence_calendar_agenda`</mark> |
| Authorization / object access | `tests/test_p36_authorization.py` (seven-role permission matrix, endpoint statuses, other student/non-approver/revoked grant/non-current committee/non-`VICEDEAN`/clerk mutation denials) plus package suites (`tests/test_authorization_matrix.py`, `tests/test_term_enrolment_lifecycle.py`, `tests/test_submissions_flow.py`, `tests/test_reviews_contract.py`, `tests/test_reviews_exceptional.py`, `tests/test_p34_dossier.py`) and Phase 2 management-read restrictions retained |
| Invariants/failures/concurrency | Existing `tests/test_submissions_flow.py` (concurrent active-version/replacement winner/loser, idempotent retry/dedupe, failure injection, cleanup, deadlines/locks), `tests/test_deadline_worker.py`, `tests/test_reviews_flow.py`, `tests/test_p34_dossier.py`, `tests/test_p34_notifications.py`, `tests/test_p34_reminders.py`; PostgreSQL extension in `tests/test_postgres_smoke.py` |
| Query counts | `tests/test_p36_query_counts.py` covers all nine spec-005 §5.1 endpoints with hard ceilings and growth rules; `tests/test_query_counts.py` retains P2 ceilings; `make volume-baseline` reports P3 probe query counts within ceilings |
| Single-degree E2E | `tests/test_phase3_e2e.py::test_single_degree_phase3_e2e_from_enrolment_to_dossier_and_access_log` |
| DDST/additional/expiry E2E | `tests/test_phase3_e2e.py::test_ddst_phase3_e2e_expiry_additional_call_reuse_and_dossier` |
| Backup/restore | `tests/test_p36_backup_restore.py` (multi-version manuscript+auxiliary, manifest checksums, clean restore, API byte equality, rehash, tamper rejection); `tests/test_submission_operations.py::test_backup_restore_includes_submission_files` |
| Fixtures/volume | `tests/test_p36_fixtures.py`, `tests/test_p36_limits.py`, `tests/test_cli_volume.py`, `tests/test_cli_fixture_scenarios.py`, `tests/test_human_verification_fixture.py`; `make volume-verify` 92/92; `make volume-baseline` thresholds green; measured baseline in [volume-baseline.md](../../operations/volume-baseline.md) |
| Visual/frontend | <mark class="revision">`make visual` 91 passed, 7 project-specific skips at 390 and 1440 px (including 768 px tablet coverage), frontend 500 tests across 69 files; lint, typecheck, tests, build, and `ProblemAlert` primary-copy tests green</mark> |
| Contracts/docs | `make check`, `make api-check`, `make schema-check` green; operations/guides/delivery docs updated; no production fixture routes |

### <mark class="revision">3.1 Amendments, resolved bugs, and final closure delta (2026-12-25)</mark>

| <mark class="revision">Area</mark> | <mark class="revision">Evidence</mark> |
|---|---|
| <mark class="revision">Migrations to `0047_defence_calendar_agenda`</mark> | <mark class="revision">`tests/test_p36_migrations.py` asserts the linear chain `0039`→`0047` and populated upgrade/downgrade/re-upgrade; migrations `0044_co_advisor_and_oversight_access`, `0045_review_text_limits`, `0046_text_length_categories`, and `0047_defence_calendar_agenda`; `make schema-check` green at `0047_defence_calendar_agenda`</mark> |
| <mark class="revision">Amendment 001 — text-length categories</mark> | <mark class="revision">`tests/test_text_limits.py` covers shared category maxima (`code` 32, `reference` 80, `line` 140, `paragraph` 320, `page` 2500, `file` 255), schema/OpenAPI alignment, legacy truncation with unique-collision abort, and `degree_code` rename; frontend shared text primitives/page coverage and visual checks; [amend-001.md](amend-001.md)</mark> |
| <mark class="revision">Amendment 002 — iconography</mark> | <mark class="revision">`frontend/src/components/Icon.test.tsx` verifies every typed registry entry, guardrails rejecting inline `<svg>` and direct Lucide imports, migrated control/state glyphs and accessible labels, and visual coverage at 390/768/1440 px; [iconography guide](../../guides/iconography.md) and [amend-002.md](amend-002.md)</mark> |
| <mark class="revision">Amendment 003 — teacher agenda and `.ics`</mark> | <mark class="revision">`tests/test_defence_agenda.py` (13 tests, including parser-based iCalendar validation/client-style re-import, teacher-duty scope, past window, provisional exclusion, reschedule/stale snapshot, cancellation/tombstone expiry, deadline expiry, replacement old/new teacher, and `0047` migration backfill/downgrade); frontend Agenda/Committee-participation tests and visual screenshots; [amend-003.md](amend-003.md)</mark> |
| <mark class="revision">bugs-001 items</mark> | <mark class="revision">All 10 items resolved in [bugs-001.md](bugs-001.md): nginx/submission limit alignment (`tests/test_security.py`), Catalan terminology, VICEDEAN exceptional-approval discovery (`tests/test_reviews_exceptional.py`), approval form/text limits (`tests/test_reviews_schemes.py`), teacher home counters/cards, display filenames (`tests/test_submission_titles.py`), submission stamp dates, SUPERUSER scheme administration, co-advisor/oversight access (`tests/test_visibility_access.py`), and scheme-detail presentation</mark> |
| <mark class="revision">bugs-002 and bugs-003 items</mark> | <mark class="revision">All items resolved; required/optional marking and text-field policy closed through Amendment 001; field/table/panel/dropdown follow-ups implemented with shared `SelectField`, `SearchableCombobox`, and `SlotPickerField`, server search/paging, frontend/backend tests, and visual coverage; see [bugs-002.md](bugs-002.md) and [bugs-003.md](bugs-003.md)</mark> |
| <mark class="revision">Post-amendment fixes</mark> | <mark class="revision">Dossier `credits` metadata (`tests/test_p34_dossier.py`, `P35Surfaces.test.tsx`), plain Agenda rows and restored Committee column with `other_members` (`tests/test_scheduling.py`, `MyDefenceAgenda.test.tsx`, `P27.test.tsx`, `HomePage.test.tsx`), and submission-read query ceiling restoration (`tests/test_p36_query_counts.py`, volume baseline `15/15`)</mark> |
| <mark class="revision">Closure reliability fixes</mark> | <mark class="revision">`9218a39` freezes fixture clocks for date-sensitive tests; `97b2981` resolves supervisor roles in one query; final `make check`, `make visual`, `make test-load`, `make volume-up`/`volume-verify`, `make volume-baseline`, and CI run `51774315341` all green on `97b2981`</mark> |

## 4. Plan §9 verification evidence

| Plan verification item | Evidence |
|---|---|
| Unit and integration tests for every package contract | P3.1 `tests/test_term_enrolment_lifecycle.py`, `tests/test_attempt_lifecycle.py`, `tests/test_deadline_worker.py`; P3.2 `tests/test_submissions_flow.py`, `tests/test_submission_operations.py`; P3.3 `tests/test_reviews_schemes.py`, `tests/test_reviews_contract.py`, `tests/test_reviews_flow.py`, `tests/test_reviews_exceptional.py`; P3.4 `tests/test_p34_dossier.py`, `tests/test_p34_notifications.py`, `tests/test_p34_reminders.py`; P3.5 frontend suites and `make visual`; P3.6 suites listed in §2 |
| Migration from `0039_topic_request_access` on fresh and populated databases; linear Alembic chain | `tests/test_p36_migrations.py`, `tests/test_term_enrolment_migration.py`, `tests/test_submission_operations.py`, `tests/test_reviews_schemes.py`, `tests/test_p34_migration.py`; `make schema-check` |
| Authorization matrix and object-level access for every Phase 3 role and endpoint; Phase 2 management-read restrictions preserved | `tests/test_p36_authorization.py` plus existing `tests/test_authorization_matrix.py` and package authorization/object-access tests; P3.5 role guard tests; `tests/test_visibility_access.py` |
| Invariant, concurrency, storage-failure, checksum, durability, idempotency, failure-injection tests | Existing P3.1–P3.4 concurrency/failure suites; `tests/test_p36_backup_restore.py`; `tests/test_p36_limits.py` |
| Mandatory automated thesis-upload concurrency tests in fast suite, SQLite and PostgreSQL portability | `tests/test_submissions_flow.py` concurrency/failure tests (SQLite fast lane); `tests/test_postgres_smoke.py` concurrent winner/loser and replay/dedupe checks under `TFEM_TEST_POSTGRES_URL`; final CI PostgreSQL job green on `97b2981` |
| Q-012 deadline/calendar tests, expiry/approval serialization, late worker/restart, bounded backfill | `tests/test_deadline_worker.py`, `tests/test_term_calendar.py`, `tests/test_attempt_lifecycle.py`, `tests/test_term_enrolment_lifecycle.py`, `tests/test_phase3_e2e.py` DDST expiry path, `tests/test_p36_fixtures.py` expiry clock probes |
| Bounded-read/query-count tests; no per-row fan-out | `tests/test_p36_query_counts.py` (all §5.1 ceilings and growth comparisons plus teacher submission status/versions), `tests/test_query_counts.py` (P2), `make volume-baseline` query counts (`15/15` for both teacher submission probes) |
| Single-degree and DDST E2E paths from enrolment through approval, dossier, deadline expiry/additional-call hand-off | `tests/test_phase3_e2e.py` (both paths); `tests/test_p36_fixtures.py` scenario coverage |
| Extended P2.9 and volume fixtures, synthetic files/metadata, limit boundaries, cleanup/verification, backup/restore checksum | `tests/test_p36_fixtures.py`, `tests/test_p36_limits.py`, `tests/test_cli_volume.py`, `tests/test_p36_backup_restore.py`; `make volume-verify` 92/92; `make volume-baseline` passed on 2026-12-25 |
| No standalone upload/deadline load benchmark; retain 224-target `make test-load` | No new load target added; existing `tests/test_committee_load.py`/`tests/test_scheduling_load.py` and `make test-load` retained; final result `3 passed, 2 skipped, 494 deselected` |
| Visual checks at 390/1440 px; human role walk optional/informal | <mark class="revision">`make visual` 91 passed, 7 project-specific skips at 390 and 1440 px (including 768 px tablet coverage); walk remains optional/informal and is documented as such in the fixture guides</mark> |
| `make check`, `make visual`, `make schema-check`, `make api-check`, OpenAPI/client drift, docs freshness | All passed; see §2.2 and the updated operations/guides/delivery docs |
| Acceptance record written after implementation evidence; handoff and tag policy | This record is written after the evidence above; [handoff.md](handoff.md) records stable contracts, commands, accounts, deferred boundaries, and tag handoff; <mark class="revision">Project owner acceptance recorded 2026-12-25; release record and annotated `v0.4.0` tag finalization follow [release-versioning.md](../../guides/release-versioning.md)</mark> |

## 5. Definition-of-done mapping

| Planning brief §13 item | Evidence |
|---|---|
| `TermEnrolment` aggregate, one-active invariant, call-level attempts, transitions, hooks, outcome linkage, privileged corrections | `tests/test_term_enrolment_lifecycle.py`, `tests/test_attempt_lifecycle.py`, `tests/test_term_enrolment_migration.py`, `tests/test_deadline_worker.py`; `tests/test_p36_migrations.py` |
| Immutable submission versions, mandatory PDF/optional auxiliary, durable content-addressed storage, authorized logged downloads, replacement window, validation failures, superseded downloads, no hard cap/auto-delete, budgets | `tests/test_submissions_flow.py`, `tests/test_submission_operations.py`, `tests/test_p36_limits.py`, `tests/test_phase3_e2e.py`; `tests/test_p34_dossier.py` for access logging/download scope |
| Approver checks/evaluation/private notice/approval, current-approver-only declarations, clerk denial, no request-changes, freeze/lock/no reopen, scheme administration API/UI | `tests/test_reviews_schemes.py`, `tests/test_reviews_contract.py`, `tests/test_reviews_flow.py`, `tests/test_reviews_exceptional.py`, `tests/test_p36_authorization.py`, `frontend/src/pages/EvaluationSchemes.test.tsx`, `frontend/src/pages/Approver*.test.*` (P3.5 suites) |
| Committee dossier composition, advisor evaluation excluded, current-committee grants, private notice visibility, committee replacement revoke/regrant history | `tests/test_p34_dossier.py`, `tests/test_phase3_e2e.py`, `tests/test_p36_fixtures.py`, `tests/test_p36_authorization.py`, `tests/test_phase3_e2e.py` dossier assertions |
| Exceptional `VICEDEAN` approval with reuse/record-missing, reason/audit/deadline override, `EXPIRED`/later-attempt rules, post-deadline eligibility/appointment reconciliation, no reversal | `tests/test_reviews_exceptional.py`, `tests/test_reviews_contract.py`, `tests/test_p34_dossier.py`, `tests/test_p36_authorization.py` (non-`VICEDEAN` denial) |
| Submission/review/approval/expiry/deadline notifications and reminders: bilingual, actor-silent, idempotent worker | `tests/test_p34_notifications.py`, `tests/test_p34_reminders.py`, `tests/test_phase3_e2e.py`, `tests/test_p36_fixtures.py`, `tests/test_postgres_smoke.py` |
| Ordinary deadline expiry sets deadline-instant `additional_call_eligible_at`, calendar/process use it, approved/CANCELLED/no-attempt rules, appointment cancellation/scheduling exclusion/committee reuse, extra deadline no new flag, serialized worker, bounded backfill | `tests/test_deadline_worker.py`, `tests/test_term_calendar.py`, `tests/test_term_enrolment_lifecycle.py`, `tests/test_phase3_e2e.py`, `tests/test_p36_fixtures.py`; backfill CLI tests in `tests/test_deadline_worker.py` |
| D6 evaluation-time proposal outside phases; no evaluation clock/simulation/production bypass | Design assertion in frozen Phase 3 contracts; P3.6 scenarios use anchor/injectable seams only; no `--at`/runtime clock control added (verified in fixture/volume code and docs) |
| D7 fixture/volume/concurrency/backup/query-count/visual/no-human-walk evidence | `tests/test_p36_fixtures.py`, `tests/test_p36_limits.py`, `tests/test_p36_query_counts.py`, `tests/test_p36_backup_restore.py`, `tests/test_submissions_flow.py`, `tests/test_postgres_smoke.py`, `tests/test_cli_volume.py`, `tests/test_cli_fixture_scenarios.py`, `tests/test_p36_volume_baseline.py`; <mark class="revision">`make visual` 91 passed, 7 project-specific skips at 390 and 1440 px; `make volume-verify` 92/92; `make volume-baseline` passed</mark> |
| Migrations from `0039` fresh/populated; authorization, invariants, concurrency, storage failure, Q-012, E2E, query-count, fixture/volume tests pass | §2–§4 above |
| Frontend surfaces and visual checks pass at 390/1440 px in CA/EN | <mark class="revision">`make visual` 91 passed, 7 project-specific skips at 390 and 1440 px; frontend suite 500 tests passed (69 test files); lint, typecheck, audit (0 vulnerabilities), and production build passed; P3.5 screen/role/copy tests, Agenda/Committee participation, iconography, and text-length tests</mark> |
| OpenAPI/client, architecture, authorization, API, database, operations docs reflect implemented behavior | `make api-check`; Phase 3 guides/operations docs and this acceptance/handoff record; P3.6 operations docs updated |
| <mark class="revision">Amendments 001–003 and resolved bugs-001–003</mark> | <mark class="revision">See §3.1 and the amendment/bug records; migrations `0044`–`0047`, shared text limits, iconography guardrails, teacher agenda/iCalendar, display filenames, dossier credits, co-advisor/oversight access, and restored Committee participation details verified in final gates</mark> |
| `make check`, `make visual`, `make schema-check`, `make api-check`, D7 evidence pass; acceptance and handoff written before `v0.4.0` | §2.2 results; [handoff.md](handoff.md); <mark class="revision">Project owner accepted Phase 3 on 2026-12-25; release record and annotated `v0.4.0` tag are finalized next</mark> |

## 6. Accepted decisions D1–D7 mapping

| Decision | Evidence |
|---|---|
| D1 Term-enrolment/attempt lifecycle | `tests/test_term_enrolment_lifecycle.py`, `tests/test_attempt_lifecycle.py`, `tests/test_term_enrolment_migration.py`, `tests/test_deadline_worker.py`; E2E DDST ordinary cancellation/additional attempt in `tests/test_phase3_e2e.py` |
| D2 Advisor rubric/evaluation-scheme boundary | `tests/test_reviews_schemes.py`, `tests/test_reviews_contract.py`, `tests/test_reviews_flow.py`; P3.5 scheme admin UI tests |
| D3 Submission/file policy | `tests/test_submissions_flow.py`, `tests/test_submission_operations.py`, `tests/test_p36_limits.py`, `tests/test_p36_backup_restore.py`, `tests/test_p36_query_counts.py` |
| D4 Approval, dossier, visibility | `tests/test_reviews_flow.py`, `tests/test_p34_dossier.py`, `tests/test_phase3_e2e.py`, `tests/test_p36_fixtures.py` |
| D4 addendum Exceptional Academic Administration approval | `tests/test_reviews_exceptional.py`, `tests/test_reviews_contract.py`, `tests/test_p34_dossier.py`, `tests/test_p36_authorization.py` |
| D5 Q-012 deadline worker/expiry | `tests/test_deadline_worker.py`, `tests/test_term_calendar.py`, `tests/test_phase3_e2e.py`, `tests/test_p36_fixtures.py` before/at/after deadline probes |
| D6 Evaluation-time proposal outside phases | Maintained: no evaluation clock/simulation/`--at`/production fixture route introduced; injectable test seams and fixture anchor probes only |
| D7 Fixtures, performance, volume and verification scope | `tests/test_p36_*`, `tests/test_phase3_e2e.py`, fixture/volume suites; `make volume-verify` 92/92; `make volume-baseline` passed with 29 API + 13 browser probes and recorded measurements; `make test-load` unchanged |

### <mark class="revision">6.1 Amendment and resolved follow-up mapping</mark>

| <mark class="revision">Record</mark> | <mark class="revision">Accepted scope and evidence</mark> |
|---|---|
| <mark class="revision">[Amendment 001](amend-001.md) — text-length categories</mark> | <mark class="revision">Six shared categories (`code` 32, `reference` 80, `line` 140, `paragraph` 320, `page` 2500, `file` 255), full-stack/OpenAPI/frontend enforcement, shared textarea/counter/read-only primitives, migration `0046_text_length_categories` with truncation/collision checks and singular `registrar_task.degree_code`; `tests/test_text_limits.py`, frontend tests, and visual coverage.</mark> |
| <mark class="revision">[Amendment 002](amend-002.md) — iconography</mark> | <mark class="revision">Normative iconography guide and typed Lucide-backed `Icon` registry; all inline SVGs and control/state text glyphs migrated; D3/D6 glyph, tooltip, accessible-label, and action-style rules; ESLint/static guardrails and 390/768/1440 px visual coverage.</mark> |
| <mark class="revision">[Amendment 003](amend-003.md) — teacher agenda and `.ics`</mark> | <mark class="revision">Confirmed teacher-duty agenda with upcoming plus past-30-days window and explicit past marking; migration `0047_defence_calendar_agenda` with stable event keys/monotonic revisions and bounded `STATUS:CANCELLED` tombstones; deterministic authenticated RFC 5545 download with ETag/304 and no subscription/feed/capability URL; parser/re-import coverage in `tests/test_defence_agenda.py`.</mark> |
| <mark class="revision">[bugs-001](bugs-001.md)</mark> | <mark class="revision">All 10 items resolved: proxy/API submission limit alignment, Catalan **Memòria** / **Material complementari**, VICEDEAN exceptional-approval overview action, approval-page form semantics/300/300/2,500 limits/migration `0045_review_text_limits`, teacher home composition and rail counter, automatic display filenames, submission stamp dates, SUPERUSER-only scheme administration/navigation, co-advisor and oversight access/migration `0044_co_advisor_and_oversight_access`, and scheme-detail hierarchy.</mark> |
| <mark class="revision">[bugs-002](bugs-002.md) and [bugs-003](bugs-003.md)</mark> | <mark class="revision">All items resolved: shared required/optional markers, text-field policy completed through Amendment 001, panel/table/dossier/scheme UI refinements, shared selection controls with server search/paging, and follow-up Agenda/Committee-participation refinements.</mark> |
| <mark class="revision">Closure follow-ups and fixes</mark> | <mark class="revision">Dossier metadata shows snapshotted `credits`; `/me/committees` exposes `other_members` and the Committee column shows other members' short names with full-name tooltips; Agenda rows are a plain chronological schedule while Committee participation retains issue/dossier access; fixture tests are clock-independent (`9218a39`); submission reads stay within the 15-query ceiling (`97b2981`).</mark> |

## 7. Deferred items and limitations

- **Owner acceptance:** <mark class="revision">recorded 2026-12-25 by the Project owner (see §8); Phase 3 is accepted and closed. The release record and annotated tag are finalized next under [release-versioning.md](../../guides/release-versioning.md).</mark>
- **PostgreSQL local run:** `tests/test_postgres_smoke.py` passed `2 passed` against an ephemeral PostgreSQL 16 container during P3.6 verification; <mark class="revision">the final CI PostgreSQL job also passed on `97b2981` (run `51774315341`)</mark>. The default local SQLite `make check` skips those tests when `TFEM_TEST_POSTGRES_URL` is unset, and the CI PostgreSQL 16 job supplies the URL for the same migration/API/Phase 3/concurrency checks.
- **Human role walk:** optional and informal; automated `make visual` and `make volume-baseline` are the required evidence. No standalone upload/deadline load benchmark was added; `make test-load` remains the committee/scheduling benchmark.
- **Later phases:** defence acts, incidence minutes, committee rubrics/results, `NP`, honours, grade transfer, public directory/KPIs, retention exports/purge (Phases 4–5), and object storage/automated check adapters/OIDC/PostgreSQL replacement (Phase 6) remain deferred per the handoff. D6 evaluation time remains outside all phases.
- **Known limits:** P3.6 baseline timings are host/container-dependent acceptance/diagnostic measurements, not an SLA; pre-Phase-3 past-deadline attempts require the explicit owner-approved bounded backfill.

## 8. Sign-off

| Responsibility | Name | Result | Date |
|---|---|---|---|
| Implementation and technical verification | Implementation agent | Passed | 2026-12-20 |
| <mark class="revision">Closure verification (final gates and CI on `97b2981`)</mark> | <mark class="revision">Implementation agent</mark> | <mark class="revision">Passed</mark> | <mark class="revision">2026-12-25</mark> |
| <mark class="revision">Owner / school acceptance</mark> | <mark class="revision">Project owner</mark> | <mark class="revision">Accepted</mark> | <mark class="revision">2026-12-25</mark> |

<mark class="revision">Owner acceptance is recorded. Finalize the release record and annotated `v0.4.0` tag from `main` per [handoff.md](handoff.md) and [release-versioning.md](../../guides/release-versioning.md).</mark>
