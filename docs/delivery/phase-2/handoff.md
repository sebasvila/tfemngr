<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-12-17 | Recorded owner acceptance of Phase 2 and P2.9 and updated the release/tag handoff note. | — |
| 1 | 2026-12-17 | New document. Phase 2 handoff to Phase 3 at schema head `0039_topic_request_access`. | — |

# Phase 2 handoff note

**Date:** 2026-12-17<br />
**Phase 2 status:** <mark class="revision">Accepted — Project owner accepted Phase 2 and P2.9 on 2026-12-17.</mark><br />
**Acceptance record:** [Phase 2 acceptance record](acceptance.md)<br />
**Plan:** [Phase 2 plan](plan.md)<br />
**Architecture:** [Architecture](../../architecture.md)

## 1. What Phase 3 can rely on

| Area | Stable foundation |
|---|---|
| Runtime | FastAPI API, background worker, React SPA, SQLite WAL, Docker Compose edge topology, and the existing backup/restore path. |
| Database | Single-writer `Database.write_session()` transactions, read-only read sessions, UUIDv7 IDs, UTC timestamps, optimistic `version` columns, and Alembic. Current schema head: `0039_topic_request_access`; the migration chain from Phase 1 head `0020_topic_request_closed_reason` is linear and tested on fresh and populated databases. |
| Identity and authorization | Four-profile person-backed identities, scoped coordinator grants, code-defined permission matrix, full-session/CSRF/origin safeguards, and object-level checks across Phase 1 and Phase 2 surfaces. Authoritative guide: [authorization model](../../guides/authorization-model.md). |
| Registrar bridge | Durable `RegistrarTask`/`RegistrarTaskItem` work, singular Registrar actions, versioned CSV transports and batches, idempotent `RegistrarEvent` consignations, corrections, and onboarding. |
| Eligibility and enrolment | Standing official eligibility decisions with correction history, term calendar, call-scoped ordinary/additional enrolment, `ThesisAttempt` lifecycle, `ThesisTermOutcome`, late ordinary path, and privileged re-enrolment corrections. |
| Committees and replacements | Call-scoped and single-attempt runs, deterministic planner port, frozen service/availability snapshots, rule traces, self-scoped issues, issue decisions, pre/post-scheduling replacements, additional-call reuse, and diagnostics tasks. |
| Scheduling | CP-SAT worker planner, frozen input snapshots and fingerprints, room/slot/blackout/concurrency/`K` constraints, provisional and firm appointments, move/reschedule/cancel, stale validation, resource locks, target-slot filtering, and diagnostics. |
| Oversight and UI | Role-specific committees/scheduling consoles, combined console reads, self-service committee/defence views, TFE overview, committee-defence overview/history, bilingual CA/EN resources, and 390/1440 px visual checks. |
| Quality and fixtures | Authorization matrix, single-degree and DDST scheduling E2E tests, populated-migration coverage, 224-target peak-call committee/scheduling load benchmarks, P2.9 human fixtures, and the 320-thesis/224-peak volume fixture with automated API/browser baseline. |

## 2. Contracts Phase 3 must preserve

- Use `/api/v1`, RFC 9457 problem details, stable error codes, request IDs, generated OpenAPI/client artifacts, and `make api-check`.
- Keep all schema changes forward-only from `0039_topic_request_access`; add a new Alembic revision, update metadata and tests, and preserve the fresh and populated migration paths.
- Keep writes inside `Database.write_session()` and reads query-only. Never perform network or file I/O inside a database transaction.
- Preserve audit, outbox, actor-silent notification, and recipient-consolidation rules; never send email inside a transaction and never email the actor who performed the action.
- Attempts are created only by confirmed enrolment and start `ENROLLED`; no pre-enrolment attempt row or `PLANNED` state. Preserve one active attempt per thesis and term and one attempt per thesis, term, and call.
- Preserve standing eligibility semantics, correction history, rule traces, committee/appointment history, supersession links, and snapshots. Hard constraints are never relaxed silently; any manual override is reasoned and audited.
- Preserve committee and scheduling management authorization: operative management reads and mutations remain restricted to clerks/superusers where implemented; self-scoped teacher/student reads and oversight surfaces remain separate.
- Keep list endpoints bounded/paginated or explicitly load-more; do not reintroduce full-scope Python processing or per-row query fan-out.
- Follow the [frontend style guide](../../guides/frontend-style-guide.md), [terminology guide](../../guides/terminology.md), and the localized error-copy boundary (`ProblemAlert` must not render API `detail` as the primary message).
- Add Catalan and English resource keys together for every user-facing change.
- Keep the P2.9 fixture tool and the volume fixture isolated from production; direct bulk inserts remain a fixture-only exception defined by plan-amend-007 and never an application path.

## 3. Deliberately deferred and Phase 3 starting points

- **Manuscript submission and approver review:** manuscripts, versions, checks, approvals, access grants, and reminders.
- **Q-012 — additional-call visibility:** Phase 3 must set `additional_call_eligible_at` from the ordinary attempt status at the ordinary submission deadline and use it in `StudentTermCalendarRead`; do not rely on the Phase 2 time-only submission-deadline check.
- **Q-013 — `TermEnrolment` lifecycle:** Phase 3 adopts the `TermEnrolment` aggregate, reassesses `ThesisAttempt`/`ThesisTermOutcome` and related reads, and implements global one-active-term-enrolment enforcement, attempt closure/expiry, and enrolment removal/replacement corrections. Phase 2 intentionally has no partial mechanism.
- **Q-009 — fairness rework (Phase 4):** Phase 2 keeps the interim current-obligation committee fairness measure; Phase 4 moves to completed-service and attendance reporting and bumps the committee policy version.
- **Q-011 — workflow panel style contract:** deferred Phase 2 detail with no implementation order; keep the current panel states until ordered.
- **Later phases:** defence acts, attendance, evaluations, results/honors, public directory/KPIs, retention, corporate OIDC, direct registrar integration, object storage, and PostgreSQL production cutover remain outside Phase 2.
- **Acceptance:** <mark class="revision">Phase 2 and P2.9 are accepted (2026-12-17); the Phase 2 human role walk remains optional and informal.</mark>

## 4. Traceability to architecture

| Phase 2 package | Architecture anchor |
|---|---|
| P2.1 Academic state and reference data | §7.1 academic structure and people; §7.5 scheduling reference; §11.1 reference endpoints; §12.1 persistence |
| P2.2 Registrar bus and CSV | §10.1 registrar bridge; §7.3 registrar tasks/events; A5/A12 |
| P2.3 Eligibility and enrolment | §7.4 eligibility, attempts, term outcomes; §8.2 enrolment; §7.9 attempt lifecycle; I37–I38 |
| P2.4 Committee engine | §7.4 committees; §9 committee engine; I06–I09; spec-003 |
| P2.5a/P2.5b Committee issues and replacements | §7.4 issues/replacements; §9.8 replacement; I30; plan-amend-002/006 |
| P2.6 Scheduling engine | §7.5 scheduling and appointments; §9.7 CP-SAT; A16; spec-004 |
| P2.7 UI and notifications | §11.2 frontend architecture; §11.3 authorization; notification policy; frontend style guide |
| P2.8 Quality and documentation | §15 testing and quality; §12.1 persistence; CI policy; release versioning |
| P2.9 Human fixture tool | [plan-amend-003](plan-amend-003-human-fixture-tool.md) and [human verification fixtures](../../operations/human-verification-fixtures.md) |

## 5. Recommended Phase 3 start

1. <mark class="revision">Start from the accepted [Phase 2 acceptance record](acceptance.md) without reopening accepted Phase 2 scope.</mark>
2. Start Phase 3 planning around manuscript submission and approver review, treating Q-012 and Q-013 as named Phase 3 design inputs rather than hidden Phase 2 work.
3. Use the P2.9 fixture tool and the isolated volume stack for development and performance diagnostics; keep the 320-thesis/224-peak dataset as the baseline reference.
4. Keep `make check`, `make visual`, `make test-load`, `make schema-check`, and `make api-check` green before any phase tag; follow the [release versioning policy](../../guides/release-versioning.md).
5. Preserve the Phase 2 read-model improvements and bounded query-count tests when adding submission and review projections.

## 6. Operational handoff

| Need | Command or reference |
|---|---|
| Run all local fast checks | `make check` |
| Run Playwright visual checks | `make visual` |
| Run annual-ceiling load benchmarks | `make test-load` |
| Check migrations and model metadata | `make schema-check` |
| Check OpenAPI and generated client | `make api-check` |
| Apply or verify P2.9 human fixtures | `make fixture FIXTURE_LEVEL=2`; `make fixture-status`; `make fixture-verify` |
| Create/inspect the realistic volume stack | `make volume-up`; `make volume-verify`; `make volume-baseline`; `make volume-down` |
| Render architecture HTML | `make architecture-html` |
| Backup, restore, and rollback | [Runbook](../../operations/runbook.md) §5–6 |
| Release tags and policy | [Release record](../releases.md) and [release versioning](../../guides/release-versioning.md) |

<mark class="revision">The Phase 2 baseline is tagged `v0.3.0` from `main` after acceptance (2026-12-17); post-acceptance fixes use patch tags.</mark>
