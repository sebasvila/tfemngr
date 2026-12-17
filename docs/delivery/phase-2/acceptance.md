<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-12-17 | Recorded owner acceptance of Phase 2 and P2.9, completed the sign-off, and removed pending-governance wording. | — |
| 1 | 2026-12-17 | New document. Phase 2 technical acceptance evidence at schema head `0039_topic_request_access`, mapped to the planning brief definition of done. | — |

# Phase 2 acceptance record

**Date:** 2026-12-17<br />
**Status:** <mark class="revision">Accepted — Project owner accepted Phase 2 and P2.9 on 2026-12-17.</mark><br />
**Phase status:** <mark class="revision">Accepted; the [Phase 3 handoff note](handoff.md) records the accepted boundary.</mark><br />
**Plan:** [Phase 2 plan](plan.md)<br />
**Handoff:** [Phase 2 handoff note](handoff.md)<br />
**Architecture:** [Architecture source](../../architecture.md) · render with `make architecture ARCHITECTURE_FORMAT=html\|pdf\|both`

## 1. Scope accepted

Phase 2 covers the implemented eligibility, enrolment, committee, and scheduling workflow:

- standing official eligibility decisions, candidate eligibility runs, versioned eligibility/enrolment CSV imports, singular Registrar actions, corrections, and uninscription windows;
- term enrolment windows, call-scoped ordinary and additional enrolment, confirmed `ThesisAttempt` creation linked to idempotent `RegistrarEvent` evidence, cancellation, privileged re-enrolment, and `ThesisTermOutcome`;
- the registrar task/item bus and person onboarding, with the Registrar actions resource and CSV transports sharing domain commands;
- teacher availability exclusions, rooms and simultaneous-defence limits, call-scoped slot patterns and generated slots, slot/day/call blackouts, and per-call `K`, concurrency, solver, and issue-cutoff parameters;
- call-scoped and single-attempt committee runs, deterministic candidate planning, service/availability snapshots, rule traces, committee issues, pre- and post-scheduling replacements, additional-call committee reuse, and diagnostics tasks;
- CP-SAT scheduling runs through the worker, provisional and firm appointments, bulk and individual confirmation, moves, reschedules, cancellation, stale snapshot and resource locks, target-slot filtering, diagnostics, and notifications;
- role-specific committee/scheduling consoles, scheduling and appointment actions, review queues, teacher/student self-service views, TFE overview, committee-defence overview and history, bilingual Catalan/English UI, and the P2.9 fixture tool;
- OpenAPI/client updates, the hardened read models and rail counters, the realistic 320-thesis/224-peak volume fixture and diagnostic baseline.

Manuscript submission, defence acts, evaluation, results, honors, public directory, retention, and direct registrar integration remain later phases.

## 2. Technical evidence

| Check | Result |
|---|---|
| Backend suite | 354 passed, 1 skipped, 5 load tests deselected; 87.53% coverage |
| Frontend suite | 348 tests passed |
| Visual regression | 43 checks passed, 3 project-specific skips at 390 and 1440 px |
| Static checks | Ruff, mypy (212 files), ESLint, and TypeScript passed |
| Build | Vite production build passed |
| API contract | OpenAPI document and generated TypeScript client current |
| Schema | Fresh migration reaches `0039_topic_request_access`; populated Phase 1 `0020` database upgrades to the same head; downgrade and replacement migration-cycle tests pass; `alembic check` reports no drift |
| Authorization | Full role/endpoint matrix including the Phase 2 console and management surfaces; object-level tests across enrolment, committees, replacements, scheduling, and oversight |
| Domain flows | Single-degree and DDST additional-call end-to-end paths reach confirmed appointments; all P2.9 scenarios apply, re-apply idempotently, and pass catalogue verification |
| Load | `make test-load` passed: SQLite 224-target committee run 2.16 s / 231.6 MiB; SQLite 224-target scheduling pure 121.58 s and API 183.56 s, objective 4, 224 assigned, 0 diagnostics, 977.1 MiB; PostgreSQL variants skipped locally because `TFEM_TEST_POSTGRES_URL` is unset and remain in CI |
| Volume fixture | `make volume-verify` 85/85 checks passed on the 320-thesis / 224-peak dataset; diagnostic baseline recorded in [volume-baseline.md](../../operations/volume-baseline.md) |
| P2.9 fixtures | L0–L2 levels, all catalogue scenarios, idempotent re-application, verification, and production guard covered by passing tests |
| Documentation | Architecture and database/API/authorization guides updated for the implemented Phase 2 behaviour; `build/architecture.html` renders from source |
| Human role walk | Optional and informal, not a formal acceptance prerequisite; diagnostic evidence comes from the automated volume baseline |

Run the local gates with:

```bash
make check
make visual
make test-load
make schema-check
make volume-verify   # while the isolated volume stack is running
```

## 3. Plan verification evidence

| Plan verification item | Evidence |
|---|---|
| Unit and integration tests for every package contract | Package tests for availability/reference data, registrar bus/imports, eligibility/enrolment, committees/issues/replacements, scheduling, notifications, and oversight |
| Migration from `0020` on fresh and populated databases | `tests/test_persistence.py::test_migration_reaches_head_from_empty_database` and `test_phase_two_upgrades_populated_0020_database` |
| Authorization matrix and object-level access | `tests/test_authorization_matrix.py` plus object-access tests in `tests/test_topics.py`, `tests/test_enrolment_flow.py`, `tests/test_committees.py`, `tests/test_scheduling.py`, and `tests/test_oversight.py` |
| One single-degree and one DDST end-to-end path through scheduling | `tests/test_phase2_e2e.py::test_single_degree_end_to_end_through_scheduling` and `test_ddst_additional_call_end_to_end_through_scheduling`; `tests/test_cli_fixtures.py` and `tests/test_cli_fixture_scenarios.py` also cover `ordinary-single` and `ddst-additional` |
| Committee and scheduling load at the 320-thesis annual ceiling | `tests/test_committee_load.py` and `tests/test_scheduling_load.py` use the 224 peak-call representation of the 320-thesis ceiling; `tests/load_scenario.py` documents the population; refreshed measurements are above |
| Visual checks at 390 and 1440 px | `make visual` passed 43 checks with 3 skips |
| P2.9 fixture levels and scenarios | `tests/test_cli_fixtures.py`, `tests/test_cli_fixture_scenarios.py`, `tests/test_cli_volume.py`, and `tests/test_human_verification_fixture.py` |
| `make check`, `make visual`, OpenAPI/client drift, documentation freshness | `make check`, `make visual`, `make api-check`, and the documentation updates recorded in [plan.md](plan.md) revision 58 and the guide revisions |
| Acceptance evidence mapped to the definition of done | §4 below |

## 4. Definition of done mapping

| Definition-of-done item | Evidence |
|---|---|
| Inscribed theses can be proposed as candidates, exported, confirmed eligible, and enrolled | `tests/test_eligibility_flow.py`, `tests/test_enrolment_flow.py`, `tests/test_enrolment_reads.py`, `tests/test_registrar_actions.py`, and the Phase 2 E2E paths |
| Only positive official eligibility triggers the eligibility email; negatives do not; corrections/revocations supersede and notify only when already notified | `tests/test_eligibility_flow.py` and `tests/test_enrolment_flow.py` outbox assertions |
| Students see inscription deadlines and call enrolment windows in My Thesis, Home, and eligibility email; additional-call timing and past-deadline guidance follow the policy | `tests/test_term_calendar.py`, `tests/test_my_thesis.py`, notification-template tests, and the frontend workspace/calendar tests |
| Confirmed enrolments create attempts with idempotent RegistrarEvent evidence | `tests/test_enrolment_flow.py` trial idempotency, reactivation, and event assertions; migration `0026`/`0036` tests |
| Attempts exist only from confirmed enrolment, start `ENROLLED`, have no pre-enrolment row; late ordinary creates when absent; re-enrolment after cancellation is an audited correction | `tests/test_enrolment_flow.py`, database partial unique index and migration tests, Phase 2 E2E attempt checks |
| Late ordinary, incremental committee/scheduling, deadline cutoffs, additional-call hand-off, and later-term handling | `tests/test_enrolment_flow.py`, `tests/test_committee_runs.py`, `tests/test_committees.py`, `tests/test_scheduling.py`, `tests/test_topics.py`, and `tests/test_cli_fixture_scenarios.py` |
| `additional_call_eligible_at` and the Phase 3 worker hook exist; no separate additional-call eligibility result/import; additional enrolment still requires Registrar confirmation | `backend/modules/enrolment/models.py` and commands, `tests/test_enrolment_flow.py`, and Phase 3 handoff Q-012 |
| D12 attempt lifecycle and term-outcome model recorded; Phase 3/4 hand-off for automatic additional-call eligibility, expiry, `NO_DEFENCE`, and `NP` recorded/tested where Phase 2 owns it | `ThesisTermOutcome` model/migration `0026`, `tests/test_enrolment_flow.py`, detail register Q-003/Q-012/Q-013, and the Phase 3 handoff |
| Every enrolled attempt can receive a valid committee or explicit diagnostics | `tests/test_committees.py`, `tests/test_committee_runs.py`, and `tests/test_committee_planner.py` |
| Committee issues and replacements preserve history and revalidate all rules including appointment constraints | `tests/test_committees.py`, `tests/test_scheduling.py` replacement/revalidation cases, and plan-amend-006 verification evidence |
| Availability exclusions are administrable/enforced in committee and replacement runs; private notes stay restricted; later exclusions do not silently mutate committees | `tests/test_academic_state_availability.py`, `tests/test_committees.py`, `tests/test_rooms_scheduling_params.py`, and authorization matrix tests |
| Availability-adjusted fairness prevents leave creating fairness debt while service reporting stays raw and role-neutral | `tests/test_committee_planner.py`, `tests/test_committee_runs.py`, and spec-003 interim contract |
| Teacher statistics are role-neutral; roles remain for validity traces and replacement | `tests/test_committee_planner.py`, `tests/test_committees.py`, and Phase 4 Q-009 handoff |
| Versioned rebuildable committee service measure; Phase 2 stores current obligations without mutable counter | `CommitteeMember` snapshots, `tests/test_committee_runs.py`, spec-003 §6, and Q-009 |
| Every committee can receive a confirmed firm appointment or explicit diagnostics | `tests/test_scheduling.py`, `tests/test_scheduling_load.py`, and the Phase 2 E2E confirmed appointments |
| Provisional appointments stay internal; confirmed appointments pin against later runs; reschedules preserve history and notify | `tests/test_scheduling.py` visibility, pinning, reschedule, notification, and history tests |
| Appointment states are explicit and unknown states fail closed; issues are self-scoped; `K`-week filing cutoff is call-scoped with default 2 and range 0–52 | `tests/test_scheduling.py`, `tests/test_committees.py` issue-cutoff tests, plan-amend-002, and API validation tests |
| Rooms/concurrency limits, call slot patterns, generated slots, blackouts, per-call `K`, and concurrency caps are administrable | `tests/test_rooms_scheduling_params.py`, `tests/test_academic_state_availability.py`, reference/API tests, and visual slots/administration checks |
| Every appointment occupies one slot and all slots have one defence-act size | Scheduling model/constraints, `tests/test_scheduling.py`, and planner tests |
| Hard constraints are never relaxed silently; manual intervention is audited | `tests/test_committee_runs.py`, `tests/test_scheduling.py`, audit assertions, and no-partial-commit stale-snapshot tests |
| Relevant actors are notified on confirmed state changes; committee assignment alone does not notify | `tests/test_scheduling.py`, `tests/test_committees.py`, `tests/test_outbox_notifications.py`, and notification-policy tests |
| Migration chain works on fresh and populated databases | §2 and `tests/test_persistence.py` |
| `make check` and `make visual` pass | §2 results |
| Architecture, authorization, API, database, and operational documentation reflect implemented behaviour | [architecture.md](../../architecture.md), [authorization-model.md](../../guides/authorization-model.md), [api-conventions.md](../../guides/api-conventions.md), [database-conventions.md](../../guides/database-conventions.md), [volume-baseline.md](../../operations/volume-baseline.md), and [volume-fixtures.md](../../operations/volume-fixtures.md) |

## 5. Deferred items

- **Q-009:** the committee fairness measure is interim in Phase 2; completed-service and attendance rework belongs to Phase 4.
- **Q-011:** the Thesis process workflow style contract remains a deferred Phase 2 detail with no implementation order.
- **Q-012:** Phase 3 must set `additional_call_eligible_at` and use it for student additional-call visibility instead of the time-only submission-deadline check.
- **Q-013:** Phase 3 owns the `TermEnrolment` aggregate, global one-active-term-enrolment enforcement, attempt closure/expiry, and enrolment removal/replacement lifecycle corrections.
- **Human role walk:** optional and informal, not a formal Phase 2 acceptance prerequisite.

## 6. Sign-off

| Responsibility | Name | Result | Date |
|---|---|---|---|
| Implementation and technical verification | Implementation agent | Passed | 2026-12-17 |
| <mark class="revision">Owner / school acceptance</mark> | <mark class="revision">Project owner (recorded by owner instruction)</mark> | <mark class="revision">Accepted</mark> | <mark class="revision">2026-12-17</mark> |

<mark class="revision">Phase 2 and P2.9 are accepted, and Phase 3 may start from the [handoff note](handoff.md).</mark>
