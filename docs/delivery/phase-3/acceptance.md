<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 3 | 2026-12-20 | Corrected acceptance status: owner acceptance has not been recorded; reverted Phase 3/P3.5/P3.6 status and release handoff to pending owner review (`v0.4.0` remains reserved). | — |
| 2 | 2026-12-20 | Recorded owner acceptance of Phase 3 and closed P3.5/P3.6; completed the sign-off and release/tag handoff. | — |
| 1 | 2026-12-20 | New document. Phase 3 technical acceptance evidence at schema head `0043_dossier_access_deadlines_reminders`, mapped to spec-005, plan §9, planning brief D1–D7, and the definition of done. | — |

# Phase 3 acceptance record

**Date:** 2026-12-20<br />
**Status:** <mark class="revision">Technical evidence complete — **owner acceptance pending**.</mark><br />
**Phase status:** <mark class="revision">Implementation and P3.6 verification complete; [handoff.md](handoff.md) is written and `v0.4.0` remains reserved in [releases.md](../releases.md) until owner acceptance.</mark><br />
**Accepted baseline:** Phase 2 accepted 2026-12-17 (tag `v0.3.0`) at schema head `0039_topic_request_access`.<br />
**Schema head:** `0043_dossier_access_deadlines_reminders` (linear chain `0040`→`0041`→`0042`→`0043`; P3.6 adds no migration or product behavior).<br />
**Plan:** [Phase 3 plan](plan.md) · [README](README.md) · [spec-005](spec-005-fixtures-volume-acceptance.md)<br />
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

## 2. Technical evidence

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

## 3. Spec-005 §6 phase-wide verification matrix

| Area | Evidence |
|---|---|
| Migrations | `tests/test_p36_migrations.py` (linear chain, populated `0039`→`0043`→`0039`→head); `tests/test_term_enrolment_migration.py`, `tests/test_submission_operations.py`, `tests/test_reviews_schemes.py`, `tests/test_p34_migration.py`; `make schema-check` green |
| Authorization / object access | `tests/test_p36_authorization.py` (seven-role permission matrix, endpoint statuses, other student/non-approver/revoked grant/non-current committee/non-`VICEDEAN`/clerk mutation denials) plus package suites (`tests/test_authorization_matrix.py`, `tests/test_term_enrolment_lifecycle.py`, `tests/test_submissions_flow.py`, `tests/test_reviews_contract.py`, `tests/test_reviews_exceptional.py`, `tests/test_p34_dossier.py`) and Phase 2 management-read restrictions retained |
| Invariants/failures/concurrency | Existing `tests/test_submissions_flow.py` (concurrent active-version/replacement winner/loser, idempotent retry/dedupe, failure injection, cleanup, deadlines/locks), `tests/test_deadline_worker.py`, `tests/test_reviews_flow.py`, `tests/test_p34_dossier.py`, `tests/test_p34_notifications.py`, `tests/test_p34_reminders.py`; PostgreSQL extension in `tests/test_postgres_smoke.py` |
| Query counts | `tests/test_p36_query_counts.py` covers all nine spec-005 §5.1 endpoints with hard ceilings and growth rules; `tests/test_query_counts.py` retains P2 ceilings; `make volume-baseline` reports P3 probe query counts within ceilings |
| Single-degree E2E | `tests/test_phase3_e2e.py::test_single_degree_phase3_e2e_from_enrolment_to_dossier_and_access_log` |
| DDST/additional/expiry E2E | `tests/test_phase3_e2e.py::test_ddst_phase3_e2e_expiry_additional_call_reuse_and_dossier` |
| Backup/restore | `tests/test_p36_backup_restore.py` (multi-version manuscript+auxiliary, manifest checksums, clean restore, API byte equality, rehash, tamper rejection); `tests/test_submission_operations.py::test_backup_restore_includes_submission_files` |
| Fixtures/volume | `tests/test_p36_fixtures.py`, `tests/test_p36_limits.py`, `tests/test_cli_volume.py`, `tests/test_cli_fixture_scenarios.py`, `tests/test_human_verification_fixture.py`; `make volume-verify` 92/92; `make volume-baseline` thresholds green; measured baseline in [volume-baseline.md](../../operations/volume-baseline.md) |
| Visual/frontend | `make visual` 53 passed, 3 project-specific skips at 390 and 1440 px at 390/1440 px including P3.5 surfaces; frontend lint/typecheck/tests/build green; `ProblemAlert` primary-copy tests in P3.5 frontend suites |
| Contracts/docs | `make check`, `make api-check`, `make schema-check` green; operations/guides/delivery docs updated; no production fixture routes |

## 4. Plan §9 verification evidence

| Plan verification item | Evidence |
|---|---|
| Unit and integration tests for every package contract | P3.1 `tests/test_term_enrolment_lifecycle.py`, `tests/test_attempt_lifecycle.py`, `tests/test_deadline_worker.py`; P3.2 `tests/test_submissions_flow.py`, `tests/test_submission_operations.py`; P3.3 `tests/test_reviews_schemes.py`, `tests/test_reviews_contract.py`, `tests/test_reviews_flow.py`, `tests/test_reviews_exceptional.py`; P3.4 `tests/test_p34_dossier.py`, `tests/test_p34_notifications.py`, `tests/test_p34_reminders.py`; P3.5 frontend suites and `make visual`; P3.6 suites listed in §2 |
| Migration from `0039_topic_request_access` on fresh and populated databases; linear Alembic chain | `tests/test_p36_migrations.py`, `tests/test_term_enrolment_migration.py`, `tests/test_submission_operations.py`, `tests/test_reviews_schemes.py`, `tests/test_p34_migration.py`; `make schema-check` |
| Authorization matrix and object-level access for every Phase 3 role and endpoint; Phase 2 management-read restrictions preserved | `tests/test_p36_authorization.py` plus existing `tests/test_authorization_matrix.py` and package authorization/object-access tests; P3.5 role guard tests |
| Invariant, concurrency, storage-failure, checksum, durability, idempotency, failure-injection tests | Existing P3.1–P3.4 concurrency/failure suites; `tests/test_p36_backup_restore.py`; `tests/test_p36_limits.py` |
| Mandatory automated thesis-upload concurrency tests in fast suite, SQLite and PostgreSQL portability | `tests/test_submissions_flow.py` concurrency/failure tests (SQLite fast lane); `tests/test_postgres_smoke.py` concurrent winner/loser and replay/dedupe checks under `TFEM_TEST_POSTGRES_URL` |
| Q-012 deadline/calendar tests, expiry/approval serialization, late worker/restart, bounded backfill | `tests/test_deadline_worker.py`, `tests/test_term_calendar.py`, `tests/test_attempt_lifecycle.py`, `tests/test_term_enrolment_lifecycle.py`, `tests/test_phase3_e2e.py` DDST expiry path, `tests/test_p36_fixtures.py` expiry clock probes |
| Bounded-read/query-count tests; no per-row fan-out | `tests/test_p36_query_counts.py` (all §5.1 ceilings and growth comparisons), `tests/test_query_counts.py` (P2), `make volume-baseline` query counts |
| Single-degree and DDST E2E paths from enrolment through approval, dossier, deadline expiry/additional-call hand-off | `tests/test_phase3_e2e.py` (both paths); `tests/test_p36_fixtures.py` scenario coverage |
| Extended P2.9 and volume fixtures, synthetic files/metadata, limit boundaries, cleanup/verification, backup/restore checksum | `tests/test_p36_fixtures.py`, `tests/test_p36_limits.py`, `tests/test_cli_volume.py`, `tests/test_p36_backup_restore.py`; `make volume-verify` 92/92; `make volume-baseline` |
| No standalone upload/deadline load benchmark; retain 224-target `make test-load` | No new load target added; existing `tests/test_committee_load.py`/`tests/test_scheduling_load.py` and `make test-load` unchanged; P3.6 uses targeted tests + volume baseline |
| Visual checks at 390/1440 px; human role walk optional/informal | `make visual` 53 passed, 3 project-specific skips at 390 and 1440 px; walk remains optional/informal and is documented as such in the fixture guides |
| `make check`, `make visual`, `make schema-check`, `make api-check`, OpenAPI/client drift, docs freshness | All passed; see §2 and the updated operations/guides/delivery docs |
| Acceptance record written after implementation evidence; handoff and tag policy | This record is written after the evidence above; [handoff.md](handoff.md) records stable contracts, commands, accounts, deferred boundaries, and tag handoff; <mark class="revision">`v0.4.0` remains reserved pending owner acceptance</mark> |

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
| D7 fixture/volume/concurrency/backup/query-count/visual/no-human-walk evidence | `tests/test_p36_fixtures.py`, `tests/test_p36_limits.py`, `tests/test_p36_query_counts.py`, `tests/test_p36_backup_restore.py`, `tests/test_submissions_flow.py`, `tests/test_postgres_smoke.py`, `tests/test_cli_volume.py`, `tests/test_cli_fixture_scenarios.py`, `tests/test_p36_volume_baseline.py`; `make visual` 53 passed, 3 project-specific skips at 390 and 1440 px; `make volume-verify` 92/92; `make volume-baseline` passed |
| Migrations from `0039` fresh/populated; authorization, invariants, concurrency, storage failure, Q-012, E2E, query-count, fixture/volume tests pass | §2–§4 above |
| Frontend surfaces and visual checks pass at 390/1440 px in CA/EN | `make visual` 53 passed, 3 project-specific skips at 390 and 1440 px; frontend suite 372 tests passed (59 test files); lint, typecheck, audit (0 vulnerabilities), and production build passed; P3.5 screen/role/copy tests |
| OpenAPI/client, architecture, authorization, API, database, operations docs reflect implemented behavior | `make api-check`; Phase 3 guides/operations docs and this acceptance/handoff record; P3.6 operations docs updated |
| `make check`, `make visual`, `make schema-check`, `make api-check`, D7 evidence pass; acceptance and handoff written before `v0.4.0` | §2 results; [handoff.md](handoff.md); <mark class="revision">`v0.4.0` reserved, not tagged pending owner acceptance</mark> |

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

## 7. Deferred items and limitations

- **Owner acceptance:** <mark class="revision">not yet recorded; this record and [handoff.md](handoff.md) are ready for owner review. `v0.4.0` remains reserved in [releases.md](../releases.md) and has not been tagged.</mark>
- **PostgreSQL local run:** `tests/test_postgres_smoke.py` passed `2 passed` against an ephemeral PostgreSQL 16 container during P3.6 verification; the default local SQLite `make check` skips those tests when `TFEM_TEST_POSTGRES_URL` is unset, and the CI PostgreSQL 16 job supplies the URL for the same migration/API/Phase 3/concurrency checks.
- **Human role walk:** optional and informal; automated `make visual` and `make volume-baseline` are the required evidence. No standalone upload/deadline load benchmark was added; `make test-load` remains the committee/scheduling benchmark.
- **Later phases:** defence acts, incidence minutes, committee rubrics/results, `NP`, honours, grade transfer, public directory/KPIs, retention exports/purge (Phases 4–5), and object storage/automated check adapters/OIDC/PostgreSQL replacement (Phase 6) remain deferred per the handoff. D6 evaluation time remains outside all phases.
- **Known limits:** P3.6 baseline timings are host/container-dependent acceptance/diagnostic measurements, not an SLA; pre-Phase-3 past-deadline attempts require the explicit owner-approved bounded backfill.

## 8. Sign-off

| Responsibility | Name | Result | Date |
|---|---|---|---|
| Implementation and technical verification | Implementation agent | Passed | 2026-12-20 |
| <mark class="revision">Owner / school acceptance</mark> | <mark class="revision">Project owner</mark> | <mark class="revision">Pending</mark> | <mark class="revision">—</mark> |

<mark class="revision">After owner acceptance is recorded here, follow the release/tag handoff in [handoff.md](handoff.md) and [release-versioning.md](../../guides/release-versioning.md).</mark>
