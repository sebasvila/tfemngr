<div class="revision-legend">

<mark class="revision">New document.</mark> This acceptance record was introduced with WP9 and has no previous revision.

</div>

# Phase 0 acceptance record

**Date:** 2026-10-26  
**Status:** <mark class="revision">Technical acceptance passed, including the remote GitHub Actions run; formal product-owner signature pending.</mark>  
**Scope:** Phase 0 foundation, WP0–WP9.  
**Plan:** [Phase 0 implementation plan](plan.md)<br />
**Handoff:** [Phase 1 handoff note](../phase-1/handoff.md)<br />
**Demo:** [Reviewer demo script](../../operations/demo-script.md)<br />
**Security:** [Security and quality baseline](../../guides/security-baseline.md)

<div class="revision">

**Post-acceptance identity amendment (2026-10-27):** the accepted Phase 0 foundation has been advanced by the [Phase 1 identity amendment](../phase-1/plan-amend-001-identity.md). <mark class="revision">Migration `0014_discard_disabled_profile_roles` is now the current schema head. The Phase 0 scenarios were rechecked locally on fresh volumes: `make check` passes with the profile-backed identity tests, foundation E2E passes with explicit Staff/Teacher profiles, and delivery/restore smoke passes at `0014_discard_disabled_profile_roles`. The newer role-cleanup migration also removes optional roles and scopes from profiles that were already disabled.</mark> The historical evidence below records the original `0006_outbox_request_id` acceptance run; human signatures remain the governance item.

</div>

## 1. Environment under test

| Component | Value |
|---|---|
| Host | Debian 13, Linux 6.12.113+deb13-amd64, x86_64 |
| Docker Engine | 26.1.5 |
| Docker Compose | 2.26.1 |
| Local Python | 3.13.5 |
| Local Node | 24.22.1 |
| npm | 11.19.1 |
| Image tag | `local` (`tfemngr-api:local`, `tfemngr-worker:local`, `tfemngr-web:local`) |
| App version | 0.1.0 |
| Schema revision | `0006_outbox_request_id` |
| Runtime | Development Compose profile with Mailpit; production-shaped settings covered by automated tests |

The delivered stack itself needs only Docker Engine and Compose. Host Python, Node, and npm are used for the repository checks and the reviewer smoke scripts, not to serve the application.

## 2. Result summary

**Phase 0 technical acceptance: PASS.**

All thirteen acceptance scenarios in §8 of the plan passed on a clean environment or were covered by an equivalent automated acceptance check. The following governance items remain explicitly open:

1. **Remote CI passed.** GitHub Actions run [`40410652469`](https://github.com/sebasvila/tfemngr/actions/runs/40410652469) completed successfully for Backend, Frontend, Secret scan, and Containers on commit `1507802`.
2. **Independent human sign-off is pending.** The demo script is complete and reproducible, but no second human reviewer was available in this environment. The signature block at the end is the remaining governance step.
3. **Phase 0 roles are code-defined, not database-seeded.** The plan’s “all roles are seeded” wording is satisfied by the code-defined `Role` catalogue and the seven-role authorization matrix; Phase 0 deliberately has no mutable role table.

One defect was found during acceptance and fixed before the final pass:

- The worker and backup heartbeat configuration accepted `TFEM_RUNTIME_DIR` in documentation but the settings field was named `runtime_directory`, so the environment override was ignored and the worker attempted `/tmp/tfemngr/worker-heartbeat`. It was renamed to `runtime_dir`, references were updated, a configuration regression test was added, and the delivery smoke now asserts live worker and backup heartbeat ages rather than only metric presence. The final destructive restore and delivery smoke passed after the fix.

## 3. Acceptance scenarios

| # | Scenario | Result | Evidence |
|---|---|---|---|
| 1 | Clean bootstrap | Pass | `make up` from removed volumes built the images, ran `migrate` through `0006_outbox_request_id`, seeded 9 reference rows and 5 people rows, and reached healthy API/worker/backup/web/Mailpit. |
| 2 | Superuser bootstrap | Pass | The one-time bootstrap created `admin@example.com`; the E2E flow forced the initial password change, completed TOTP setup and verification, and reached a full-access session. |
| 3 | Session and CSRF | Pass | Production-cookie test verifies `Secure`, `HttpOnly`, and `SameSite=Lax`; the E2E flow receives `403 CSRF_INVALID` without a token and succeeds with it; unsafe cross-origin requests are rejected. |
| 4 | Role enforcement | Pass | `tests/test_authorization_matrix.py` covers all seven roles against foundation, people, admin, and outbox endpoints. The last-superuser invariant is covered by the identity tests. The E2E flow confirms a plain teacher receives `403` for administration and people data. |
| 5 | Reference data | Pass | The E2E flow creates an academic year, both degree levels, knowledge areas, a term, and a defence call; edits one degree; disables one area; rejects a duplicate year with `409 CONFLICT`; rejects invalid dates with `422 VALIDATION_ERROR`. |
| 6 | People | Pass | The E2E flow creates a teacher, student, and external person; assigns clerk-admin and plain-teacher roles; confirms the external person has no account/login (`401`); confirms plain teachers receive `403` for all people lists. External-person responses do not expose a `user_id`. |
| 7 | Audit | Pass | The E2E flow verifies 19 distinct audit actions, including `reference.degree.updated` and `user.roles_replaced`, with actor, request ID, entity ID, before JSON, after JSON, and timestamp. Database triggers reject audit updates/deletes. |
| 8 | Outbox and email | Pass | The E2E flow queues a test message, observes outbox `COMPLETED`, receives it in Mailpit, replays the same dedupe key without a second message, and checks the outbox event history. Forced SMTP failure, retry, dead-letter reason, and manual retry are covered by `test_retry_backoff_dead_letter_api_and_manual_retry`. |
| 9 | Backup and restore | Pass | `delivery_smoke.py` verifies a containerized backup, restores into clean replacement volumes, and checks schema, reference rows, people rows, audit history, and a file-volume marker. A stronger drill copied the backup off-volume, ran `down -v`, restored into brand-new `tfemngr_app-data` and `tfemngr_file-data` volumes, started the stack, and verified `0006_outbox_request_id`, 2 years, 4 degrees, 5 areas, 3 teachers, 3 students, 2 external persons, 27 audit events, and `wp9-evidence`. |
| 10 | Bilingual shell | Pass | 29 frontend tests cover complete Catalan/English catalogues, locale switching and persistence, translated client errors, school-time dates, empty/forbidden/not-found states, keyboard-only flows, and the axe accessibility smoke on login and reference data. |
| 11 | Container delivery | Pass | Images were built from the repository, all application containers run non-root, the API has no host port, TLS/security headers and CORS pass, and a previous/current tag switch (`acceptance-prev` → `local`) was exercised with readiness checks. |
| 12 | Quality gates | Pass | Local gates and GitHub Actions run [`40410652469`](https://github.com/sebasvila/tfemngr/actions/runs/40410652469) passed. Backend, Frontend, Secret scan, and Containers jobs completed successfully. |
| 13 | Scope check | Pass | No thesis, topic, agreement, committee, room, slot, evaluation, or scheduling models or routes exist. The only defence-related entity is the Phase 0 `DefenceCall` container. Deferred items are listed in the plan and handoff note. |

## 4. Quality gates

| Gate | Final result |
|---|---|
| `make check` | Passed: Ruff, Ruff format (91 files), mypy (78 files), **78 backend tests**, ESLint, TypeScript, OpenAPI drift, generated-client drift, **29 frontend tests**, and Vite production build. |
| Authorization matrix | Passed for all seven roles and all listed foundation endpoints. |
| SQLite concurrency | Passed: one `BEGIN IMMEDIATE` writer, eight query-only readers, 40 writes, 1,600 reads, no lock errors. |
| E2E foundation | Passed: bootstrap, MFA, provisioning, CSRF, roles, reference/people data, audit evidence, Mailpit delivery, dedupe replay, CORS. |
| Delivery smoke | Passed: TLS/headers, CORS, internal API, non-root containers, live metrics/heartbeats, verified backup, clean-volume restore, schema/data/audit/file checks. |
| Migration | `alembic current` reports `0006_outbox_request_id (head)`; fresh `make up` migrated and seeded successfully; seed is idempotent (`records_created: 0` on rerun). |
| Dependency audits | `pip-audit --skip-editable`: no known vulnerabilities. Full `npm audit --audit-level=high`: 0 vulnerabilities. |
| Secret scan | Gitleaks: no leaks after the reviewed `.gitleaks.toml` allowlist for synthetic test passwords and documentation placeholders. |
| Container scan | Trivy fixable HIGH/CRITICAL: 0 on API, worker, and web. Full scan: 44 HIGH, 0 CRITICAL unfixed Debian base-utility findings; explicitly accepted in the security baseline. |
| SBOM | CycloneDX 1.7 generated for API, worker, and web (123, 123, and 73 components); CI uploads the artifacts. |
| OpenAPI | `docs/openapi.json` and `frontend/src/api/schema.d.ts` are current. |
| Architecture HTML | `tools/architecture-html/build.sh --check` passes; PDF untouched. |
| Compose | Base and `dev` profiles validate with `docker compose config -q`. |
| GitHub Actions | Run [`40410652469`](https://github.com/sebasvila/tfemngr/actions/runs/40410652469) passed all four jobs on commit `1507802`. |

## 5. Definition of Done

The plan’s Appendix A checklist is marked in the plan. The only wording adjustments are:

- “All Phase 0 roles are seeded” is interpreted as the code-defined role catalogue being available and tested; there is intentionally no role database seed.
- “CI pipeline green” is satisfied by the successful remote GitHub Actions run; the local equivalents also pass.
- “Google test path is configured” is satisfied by the validated Google adapter configuration and settings tests; a live Google mailbox send was not attempted because no school credentials were provided.

No undocumented manual step is required to start or restore the system. The bootstrap is deliberately explicit and documented, and the restore/rollback commands are in the runbook and demo script.

## 6. Accepted risks and deferred work

Accepted risks are recorded in the [security baseline](../../guides/security-baseline.md). The main Phase 0 carry-overs are:

- The 44 unfixed HIGH Debian base-utility findings in API/worker; no fix is available in the pinned base, no CRITICAL findings, and the fixable gate remains blocking.
- Process-local login rate limiting, appropriate for the supported single-API-process topology.
- Application-level backup encryption is deferred; the operator must protect the host and copy verified backups to encrypted off-host storage.
- `TFEM_SECRET_KEY` rotation requires planned MFA re-enrolment.
- Development Mailpit uses a `latest` tag and is excluded from production.
- API docs are reachable through the web edge; deployment policy may restrict them.
- <mark class="revision">Field-level API validation text remains English in the problem payload, but the SPA translates stable problem codes, known field messages, and a localized fallback before display.</mark>
- Remote CI is green; independent human sign-off remains a governance follow-up.

Deferred product work is listed in Appendix C of the plan: thesis/topic workflows, agreements and inscription, committees and scheduling, uploads, plagiarism/format checks, evaluation and results, and the later reporting surfaces. Phase 1 should not rework the Phase 0 foundations.

## 7. Sign-off

| Responsibility | Name | Result | Date |
|---|---|---|---|
| Implementation and technical verification | Implementation agent | Passed | 2026-10-26 |
| Independent reviewer / demo dry run | ______________________________ | Pending | __________ |
| Product owner / school acceptance | ______________________________ | Pending signature | __________ |

The technical acceptance is complete. Phase 1 may begin against the handoff note while the two pending governance signatures are collected.
