<div class="revision-legend">

<mark class="revision">New document.</mark> This Phase 1 handoff note was introduced with WP9 and has no previous revision.

</div>

# Phase 1 handoff note

**Date:** <mark class="revision">2026-10-27</mark>
**Phase 0 status:** Technical acceptance passed, including the remote GitHub Actions run; formal owner signature remains the governance item.  
**Acceptance record:** [Phase 0 acceptance record](../phase-0/acceptance.md)<br />
**Reviewer demo:** [Demo script](../../operations/demo-script.md)

<div class="revision">

**Foundation amendment implemented:** the [Phase 1 identity plan amendment](plan-amend-001-identity.md) is implemented on the shared-Person design. <mark class="revision">Migrations `0007_person_identity_scopes`, `0008_mfa_policy`, `0009_user_management_model`, `0010_teacher_role_name`, `0011_user_profiles`, `0012_external_profile_active`, `0013_mfa_account_requirement`, and `0014_discard_disabled_profile_roles` add the shared Person model, corporate login ID, person links, student registrar user ID, degree-scoped coordinator assignments, the person-centric directory with automatic first-login accounts, the `TEACHER` role name, explicit four-profile Staff/Teacher/Student/External identity, the per-account MFA requirement, and destructive optional-role cleanup when profiles are disabled.</mark> <mark class="revision">The local `make check`, fresh Compose foundation E2E, delivery/restore smoke, and populated-database migration test pass. Remote CI is green in run [`40785251493`](https://github.com/sebasvila/tfemngr/actions/runs/40785251493) on commit `6a8124e`; human signatures remain the handoff evidence to collect.</mark>

</div>

## 1. What Phase 1 can rely on

| Area | Stable foundation |
|---|---|
| Runtime | FastAPI API, background worker, React SPA, SQLite, and Docker Compose edge topology. The API is internal; `web` is the only published edge. |
| Database | SQLite WAL, separate read/write engines, `BEGIN IMMEDIATE` writes, UUIDv7 IDs, UTC timestamps, optimistic `version` columns, Alembic, and idempotent synthetic seed. <mark class="revision">Current head: `0020_topic_request_closed_reason` after the implemented Phase 1 topics-and-theses work.</mark> |
| Identity | <mark class="revision">Shared canonical `person` records, corporate `login_id` authentication, Argon2id passwords, throttling, lockout, one-time activation/reset tokens, server-side opaque sessions, CSRF double-submit, mandatory superuser MFA, account/role administration, and last-superuser protection.</mark> |
| Authorization | <mark class="revision">Code-defined roles and permissions. Superuser and clerk-admin administration; plain clerks have read-only foundation access; `VICEDEAN` is school-wide; `DEGREE_COORDINATOR` grants carry active degree scopes; other roles have no Phase 0 foundation access. Every role is covered by the HTTP matrix test.</mark> |
| Audit | Append-only `audit_event` records with actor, request ID, entity, before/after JSON, IP, and timestamp; database triggers reject updates/deletes. |
| Side effects | Transactional outbox, unique dedupe keys, claim leases, retry/backoff, dead-letter state, delivery-attempt history, Mailpit and Google SMTP adapters, and a visible outbox administration screen. |
| UI | Catalan/English catalogues, account locale persistence, role-aware navigation/home, accessible keyboard flows, school-time formatting, loading/empty/forbidden/not-found states, and an axe smoke baseline. |
| Delivery | Versioned non-root images, internal backend network, TLS Nginx edge, security headers, CORS/origin checks, health/metrics, JSON logs, verified SQLite/file backups, daily backup sidecar, and restore/rollback runbook. |
| Quality | <mark class="revision">91 backend tests, 31 frontend tests, Ruff, mypy, ESLint, TypeScript, OpenAPI/client drift, Gitleaks, pip-audit, npm audit, Trivy, SBOM generation, Compose E2E, populated-migration/backfill coverage, and delivery/restore smoke.</mark> |

## 2. Contracts Phase 1 must preserve

- Use `/api/v1` for new endpoints and keep RFC 9457 problem details, request IDs, and stable error codes.
- Update `tools/openapi/build.py` artifacts whenever the API changes; `make api-check` is a gate.
- Keep reads query-only and writes inside `Database.write_session`; do not introduce ad-hoc SQLite connections.
- Keep UUIDv7 IDs, UTC timestamps, optimistic versions, and the existing migration chain. Add forward-only migrations; do not edit shipped migrations.
- Write an audit event in the same transaction as any privileged state change.
- Write side effects to the outbox in the same transaction as the domain change; never send email inside a database transaction.
- Reuse `require_permission`, `require_permission_mutation`, and the existing CSRF/origin protections for new mutations.
- Add new permissions to the code-defined catalogue and cover them in the authorization matrix; do not create a user-editable role table.
- Keep `SUPERUSER`/`CLERK_ADMIN` grants restricted to superusers and preserve the last-active-superuser invariant.
- <mark class="revision">Add Catalan and English resource keys together; keep the client copy localized. API field messages remain English in the problem payload, but the SPA translates stable codes, known field messages, and a localized fallback before display.</mark>
- <mark class="revision">Follow the [frontend style guide](../../guides/frontend-style-guide.md) for all new screens and shared components. Page-specific information architecture can be discussed; visual tokens, responsive rules, and shared primitives are fixed.</mark>
- Keep new runtime configuration under the documented `TFEM_` names. `TFEM_RUNTIME_DIR` now correctly maps to `Settings.runtime_dir`; do not reintroduce the old field-name mismatch.
- Keep the API off the host and route browser traffic through `web`.
- Keep Mailpit development-only; production must use the Google SMTP configuration.
- Keep backups verified before restore and preserve the restore-first rule for incompatible schema rollbacks.
- Add new Phase 1 domain concepts without changing Phase 0 audit/outbox semantics.

## 3. Deliberately deferred

The following are not missing Phase 0 work; they are planned Phase 1 or later scope:

- topic catalogue, thesis requests, agreements, and inscription;
- thesis and attempt lifecycles;
- committees, replacements, rooms, slots, blackout dates, and OR-Tools scheduling;
- manuscript and auxiliary-file uploads, storage budgets, checksums, and retention;
- plagiarism and format checks;
- advisor and committee evaluation, results, `NP`, honors, and grade transfer;
- WebAuthn/recovery codes/device/session management;
- automatic activation/reset email notifications (the transport is ready; templates and identity workflows are not wired);
- PostgreSQL as a supported production database;
- shared/distributed login rate limiting;
- application-level backup encryption and a secret key-ring;
- full browser-based accessibility and visual regression testing;
- registrar import/export, notifications to registrar, and scheduling dashboards.

See the [security baseline](../../guides/security-baseline.md) and the plan’s Appendix C for the full list.

## 4. Traceability to architecture

| Phase 0 work | Architecture anchor |
|---|---|
| WP0 project setup and CI | A1, A2; §6.4 layout; §14.1 container delivery; §15.3 CI gates |
| WP1 walking skeleton | A1, A2; §6.1 layers; §11.1 API design |
| WP2 persistence and migrations | A3, A6, A10; §5.3 SQLite rules; §12.1 database conventions |
| WP3 identity, sessions, roles | A8, A18; §11.3 authentication and authorization |
| WP4 reference data and people | §2.3 assumptions; §7.1 core entities; §12.1 data conventions |
| WP5 audit, outbox, worker, email | A4, A11; §10.2 email; §12.5 backup and recovery |
| WP6 UI shell and i18n | §11.2 frontend architecture |
| WP7 container delivery, backup, observability | §12.5 backup; §14.1 container deployment; §14.2 observability |
| WP8 security and quality | §13 security and privacy; §15 testing and quality |
| WP9 acceptance and handover | §16 delivery roadmap; §17 risks |
| <mark class="revision">Identity amendment (implemented)</mark> | <mark class="revision">A18, A20; §11.3.1 identity and role amendment</mark> |

## 5. Recommended Phase 1 start

1. Hold the Phase 0 handoff review using the [demo script](../../operations/demo-script.md), now including the identity amendment checks.
2. Collect the pending independent-reviewer and owner signatures in the acceptance record; the remote CI workflow is already green.
3. <mark class="revision">Review the implemented [Phase 1 identity plan amendment](plan-amend-001-identity.md) evidence and record the current schema head `0020_topic_request_closed_reason` in the handoff decision.</mark>
4. <mark class="revision">Add the Phase 1 domain model and migrations behind the amended permissions, audit, and outbox boundaries, following the [Phase 1 plan](plan.md).</mark>
5. <mark class="revision">Extend the authorization matrix with domain permissions, including explicit cross-degree coordinator checks.</mark>
6. <mark class="revision">Reuse the generated API client and bilingual resource catalogue for every new screen.</mark>
7. <mark class="revision">Add notification templates to the existing outbox rather than bypassing it.</mark>
8. <mark class="revision">Keep the Phase 0 restore drill in the release checklist; do not begin Phase 1 data work without a current verified backup.</mark>

## 6. Operational handoff

| Need | Command or reference |
|---|---|
| Start development stack | `make up` |
| Bootstrap first superuser | `docs/operations/demo-script.md` §3, or the README bootstrap command |
| Run foundation E2E | `make e2e-smoke` |
| Run delivery/backup/restore smoke | `make delivery-smoke` |
| Run all local checks | `make check` |
| Run dependency/image scans and SBOMs | `make security-scan` |
| Backup and restore details | [Runbook](../../operations/runbook.md) §5 |
| Rollback and secret rotation | [Runbook](../../operations/runbook.md) §6–7 |
| Accepted security risks | [Security baseline](../../guides/security-baseline.md) |

<mark class="revision">The amended stack was verified on fresh volumes with the foundation E2E and delivery/restore smoke. Local volumes remain disposable development data; Phase 1 can start from a clean `make up`.</mark>
