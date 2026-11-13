# Phase 0 — Foundations: Implementation Plan

**Status:** <mark class="revision">Phase 0 complete; WP0–WP9 implemented and technically accepted; remote CI green</mark>  
**Date:** 2026-10-26  
**Source:** [Architecture proposal](../../architecture.md), §16 “Delivery roadmap”, Phase 0<br />
**Scope:** <mark class="revision">Phase 0 plan and WP0–WP9 implementation/acceptance record</mark>

<div class="revision-legend">

<mark class="revision">New document.</mark> All material is new; there is no previous revision to compare against. <mark class="revision">The WP0–WP9 implementation reports, the updated status, and the acceptance checklist are highlighted because they were added after the initial draft. Historical WP0–WP8 CI notes describe the state at their completion date; the final remote CI result is recorded in WP9.</mark>

</div>

<div class="revision">

**Post-acceptance identity amendment (2026-10-27):** the Phase 0 implementation record below remains historical. <mark class="revision">The current foundation head is `0014_discard_disabled_profile_roles`, which implements the [Phase 1 identity amendment](../phase-1/plan-amend-001-identity.md), the follow-on MFA policy, and destructive optional-role cleanup when profiles are disabled: shared `person` identity, corporate login IDs, student registrar user IDs, degree-scoped coordinator assignments, mandatory MFA for superusers and clerk administrators, per-account MFA for Staff and Teachers, and no retained optional roles on disabled profiles.</mark> The Phase 0 acceptance scenarios were rechecked on the amended stack.

</div>

## 1. Purpose

The architecture proposal defines Phase 0 as a deployable skeleton with local authentication, reference data, people, audit, outbox, worker, email, bilingual UI, CI, and backups. This document turns that outline into a plan that can be reviewed and approved before implementation starts.

Phase 0 is deliberately not a vertical slice of the thesis procedure. It builds the platform that later phases depend on: identity, data access, auditability, reliable side effects, deployment, and the quality gates that keep those foundations stable.

## 2. Goal

The goal is a running, secure, testable skeleton that can host Phase 1 modules without rework.

At the end of Phase 0 the team should be able to:

- start the API, worker, and web application from a clean checkout;
- create an empty database and migrate it to the current schema;
- bootstrap a superuser and exercise the role model;
- maintain the minimum academic reference data and people records;
- see every administrative change in an append-only audit trail;
- deliver a test email through the outbox and worker;
- deploy the stack on the target host and restore a backup;
- run the CI gates that will protect later phases.

Phase 0 does **not** need to demonstrate topic requests, thesis inscription, committees, scheduling, submissions, evaluations, results, or public information.

## 3. Planning assumptions

- One school, one deployment, and a small operations team.
- Delivery is containerized: Docker Compose on a single Linux host is the standard, with API, worker, web/reverse proxy, and backup run as containers. The host runs Docker Engine and Compose, not the application runtime.
- The architecture remains the source of truth. This plan sequences the work; it does not replace the architecture.
- SQLite is the initial database, behind portable repositories and Alembic migrations.
- Local accounts are the first identity implementation. A corporate OIDC adapter is a later phase.
- Google Education SMTP is the production email relay. A containerized Mailpit sink is used for development and tests.
- Phase 0 uses synthetic seed data only. No production personal data is loaded during the phase.
- The registrar remains external and human-mediated; Phase 0 does not implement the clerk console or CSV exchange.
- Estimates below are indicative developer-days for one experienced full-stack developer. Procurement, credentials, reviews, and organisational approvals are excluded.
- A reasonable range is **35–51 developer-days**: roughly **7–10 weeks with one developer**, or **4–6 weeks with a second frontend/operations contributor**. The plan is sequenced so frontend and operations work can overlap.

### 3.1 Workstation prerequisites

Before WP0 starts, confirm the development and deployment workstations have the following baseline. Delivery is container-first: Docker Compose is the supported delivery path, and Mailpit, the reverse proxy, and other services run as containers rather than host packages. Local development may use native Python and Node for fast feedback, but every deliverable must build and run as a container image.

| Component | Recommendation | Needed for |
|---|---|---|
| Git | 2.40 or newer | Source control and hooks. |
| Python | 3.12 or newer; 3.13 recommended | Local API, worker, migration, and test work; container builds use a pinned Python image. |
| Python environment | `venv` plus pip, or `uv`; install `python3-venv` when using the standard venv | Isolated local backend dependencies. |
| Node.js | 24 LTS recommended; 22 LTS minimum. Install locally with `nvm`, `fnm`, or a standalone binary; do not rely on the Debian `nodejs` package. | Local React/Vite work; container builds use a pinned Node image. |
| npm | Version bundled with the selected local Node LTS | Local frontend dependencies and scripts. |
| Make | Current distribution version | Documented task shortcuts. |
| Docker Engine and Compose plugin | Current stable; required | Building, running, and delivering the container stack. |
| SQLite CLI | 3.40 or newer | Optional local inspection; use the container or an application command for backups and recovery drills. |
| Mailpit | Container image only | Local SMTP sink for the outbox/email test path; no host package. |
| Caddy or Nginx | Container image only | TLS, static SPA, and API reverse proxy in the container stack. |
| Playwright browsers and system dependencies | Version pinned by the frontend project | End-to-end and accessibility smoke tests. |
| OpenSSL, CA certificates, tzdata | Baked into images; current distribution packages for local development | TLS, trust roots, and school-timezone rendering. |
| Build tools (`gcc`, `python3-dev`, `libffi-dev`) | Install only if a Python dependency has no wheel | Native dependency builds. |

**Not required for Phase 0:** PostgreSQL, OR-Tools, Redis/Celery, LaTeX/TeX Live, direct registrar tooling, a production identity provider, or native application delivery under systemd. Pandoc and a PDF toolchain are only for the architecture documents, not for the application.

The deployment host needs Docker Engine, the Compose plugin, a shell, and persistent storage. It does not need host Python, Node, Caddy, Nginx, Mailpit, or SQLite CLI packages; those are image or one-off container concerns. Native systemd units must not run the application processes; systemd may only supervise Docker.

Node.js is deliberately outside the Debian package baseline. The project must pin its Node version in `.nvmrc` or `.node-version` and declare the supported range in `package.json`; developers and CI install that version locally. The distro `nodejs` binary may remain for unrelated system tools, but the project must not use it.

The SQLite database and any future uploads must live on a local SSD, never on NFS or a network share. The delivery host needs enough disk for the database, backups, and the reserved file volume.

## 4. Scope

### 4.1 In scope

- Repository layout, development environment, configuration, and CI.
- FastAPI application skeleton, worker skeleton, and React/TypeScript shell.
- SQLite, SQLAlchemy, Alembic, transaction conventions, and initial schema.
- Local authentication, sessions, CSRF protection, role assignments, superuser bootstrap, and superuser MFA.
- Academic reference data: academic years, terms, degrees, knowledge areas, and defence calls.
- People records: students, teachers, and external persons; staff accounts; no bulk onboarding yet.
- Append-only audit log and transactional outbox.
- Worker dispatch, retries, dead-letter visibility, and a test email path.
- Catalan/English UI shell, role-based navigation, and accessibility baseline.
- Versioned container images and a Docker Compose delivery stack on a single host, including reverse proxy, health checks, structured logs, basic metrics, backup, and restore.
- Security and quality baseline: tests, authorization matrix, dependency scanning, migration checks, and a restore drill.
- Documentation and a Phase 0 acceptance script.

### 4.2 Out of scope

- Thesis topics, requests, agreements, inscription, and the thesis lifecycle.
- Committee appointment, committee replacement, defence scheduling, OR-Tools, rooms, and slots.
- Manuscript uploads, submission versions, checks, and approver review.
- Advisor and committee evaluations, rubrics, grade calculation, results, `NP`, and honors.
- Confidentiality workflows, public thesis directory, public KPIs, and teacher statistics.
- Registrar console, CSV import/export, eligibility, enrolment, and grade transfer.
- Retention exports, expunge, appeals, and privileged correction workflows.
- Full notification catalogue and templates for later workflows.
- Direct registrar, identity, plagiarism, or object-storage integrations.
- Multi-tenancy and multi-school operation.
- Native application delivery under systemd; systemd only supervises Docker.
- Production data migration.

### 4.3 Deliverables

| Deliverable | What it contains |
|---|---|
| Running skeleton | Containerized API, worker, and web application; the Compose stack starts locally and on the target host. |
| Database baseline | Initial Alembic migration, SQLite production pragmas, seed script, and migration checks. |
| Identity baseline | Superuser bootstrap, login/logout, sessions, CSRF, password policy, MFA, users, and role assignments. |
| Reference data | CRUD for academic years, terms, degrees, knowledge areas, and defence calls. |
| People baseline | Student, teacher, and external-person records; staff account management. |
| Audit and outbox | Append-only audit entries and transactional outbox dispatch. |
| Email path | Mailpit container and Google SMTP adapter, with one end-to-end test notification. |
| UI shell | Login, role-based home pages, foundation admin screens, Catalan/English strings, and accessible navigation. |
| Operations package | Versioned container images, Docker Compose stack, reverse proxy, health checks, logs, metrics, backup, restore, and runbook. |
| Quality package | CI pipeline, test suites, authorization matrix, OpenAPI contract check, and acceptance report. |

## 5. Definition of done

Phase 0 is complete only when all of the following are true:

1. A fresh checkout can build the container images and start the Docker Compose stack by following the README and the documented environment file.
2. The containerized API, worker, and web application start; liveness and readiness endpoints respond correctly.
3. An empty database migrates to the current schema with Alembic; no manual SQL is required.
4. A one-time bootstrap creates a superuser; login, logout, session revocation, CSRF protection, and superuser MFA work.
5. The role model is seeded, and authorization tests reject unauthorized access for every role.
6. Academic reference data and people records can be created, edited, and disabled through authorized screens or API calls.
7. Every foundation change writes an audit entry with actor, time, entity, before/after values, and request ID.
8. A test notification is written to the outbox in the same transaction as a state change and is delivered by the worker.
9. Outbox retries are idempotent; a duplicate event does not send a duplicate message; failed messages are visible for manual handling.
10. A backup of the database and the reserved file volume can be restored into a clean environment and verified.
11. CI passes: backend lint and type checks, unit/integration/API tests, migration test, frontend lint/type checks/build, end-to-end smoke, OpenAPI diff, dependency scan, container build, and image scan.
12. The UI shell is available in Catalan and English and has no untranslated Phase 0 strings.
13. The container stack deploys from versioned images on a clean host with only Docker Engine and Compose; TLS, security headers, restricted CORS, secrets outside the repository, and no debug mode are configured.
14. The runbook covers container start/stop, image update and rollback, migration, bootstrap, backup, restore, log inspection, and common failures.
15. No Phase 1 domain feature has been implemented.

## 6. Work breakdown

### 6.1 Dependency map

```mermaid
flowchart LR
    WP0[WP0<br/>Setup and CI] --> WP1[WP1<br/>Walking skeleton]
    WP0 --> WP2[WP2<br/>Persistence]
    WP1 --> WP3[WP3<br/>Identity and roles]
    WP2 --> WP3
    WP3 --> WP4[WP4<br/>Reference data and people]
    WP3 --> WP5[WP5<br/>Audit, outbox, email]
    WP2 --> WP5
    WP1 --> WP6[WP6<br/>UI shell and i18n]
    WP3 --> WP6
    WP4 --> WP7[WP7<br/>Container delivery and backup]
    WP5 --> WP7
    WP7 --> WP8[WP8<br/>Security and quality]
    WP8 --> WP9[WP9<br/>Acceptance and handover]
```

The critical path is `WP0 -> WP2 -> WP3 -> WP4 -> WP7 -> WP8 -> WP9`. WP1 and WP6 can progress in parallel with the persistence and identity work; WP5 starts once the database and identity foundations are stable.

### WP0 — Project setup and CI

**Goal:** Establish a reproducible engineering baseline.

**Tasks**

- Create the repository layout from the architecture's reference layout: `backend/`, `worker/`, `frontend/`, `deploy/`, and tests.
- Configure Python packaging, linting, formatting, type checking, and pytest.
- Configure the React/TypeScript project, linting, type checking, and component tests.
- Add `.env.example`, configuration loading, and secret handling rules.
- Add a CI pipeline with dependency caching, unit tests, migration test, frontend build, dependency/vulnerability scan, container build, and image scan.
- Create initial multi-stage Dockerfiles for the API, worker, and web container, with pinned base images, `.dockerignore`, non-root users, and health checks.
- Add a Compose skeleton with named volumes and health checks, and use it for the integration smoke path.
- Add a short README with local prerequisites and the expected commands.
- Verify the workstation prerequisites in §3.1 and record the actual versions and host-package steps in the README.
- Pin the local Node LTS in `.nvmrc` or `.node-version`, declare the supported range in `package.json`, and verify that the project uses that version rather than the Debian `nodejs` package.

**Outputs**

- A repository skeleton that builds in CI.
- Initial container images and a Compose skeleton.
- Documented local development commands.
- No committed secrets or environment-specific credentials.

**Acceptance**

- CI is green on the skeleton.
- Images build reproducibly and pass the image scan.
- The Compose skeleton starts with health checks.
- A new developer can install dependencies and run the documented checks.
- Secret scanning and dependency scanning are active.

**Estimate:** 3–4 developer-days  
**Depends on:** —

### WP0 implementation report (2026-10-25)

<div class="revision">

**Status:** WP0 foundation implemented and verified locally. The CI workflow is in place but has not run because this workspace is not a Git repository.

**Delivered**

- FastAPI application with `/health/live` and `/health/ready`, typed settings, CORS, and secret-placeholder handling.
- Background worker with a heartbeat, SIGTERM/SIGINT shutdown, and a container health check.
- React 19, TypeScript, and Vite shell with ESLint, Vitest component test, and production build.
- Multi-stage, digest-pinned Dockerfiles for API, worker, and web; API and worker run as UID 999, web as UID 101.
- Docker Compose stack with API, worker, Nginx web proxy, named data volume, health checks, and an optional Mailpit profile.
- GitHub Actions CI workflow with secret scanning, backend checks, frontend checks, dependency audits, image builds, Trivy scans, and a Compose smoke test.
- Local configuration, build, and documentation files, including `README.md`, `.env.example`, `.nvmrc`, `.python-version`, `.dockerignore`, `.gitignore`, and `Makefile`.

**Verification**

| Check | Result |
|---|---|
| `make check` | Passed: Ruff, mypy, pytest, ESLint, TypeScript, Vitest, and Vite build. |
| `pip-audit` | No known vulnerabilities. |
| `npm audit --omit=dev` | 0 vulnerabilities. |
| Gitleaks scan | No leaks found. |
| Compose configuration | Valid. |
| Compose smoke test | API, worker, and web healthy; `/health/ready`, `/api/docs`, and the SPA were reachable. |
| Trivy image scan | API, worker, and web images: 0 HIGH or CRITICAL findings. |
| Architecture HTML freshness | `docs/architecture.html` is up to date. |
| `docs/architecture.pdf` | Untouched. |

**Notes**

1. **Web proxy choice.** Caddy 2.11.7 currently has unpatched HIGH-severity Go vulnerabilities in its published image. The active web image therefore uses the unprivileged Nginx 1.31.7 image with `apk upgrade`. `deploy/Caddyfile` remains as an alternative configuration.
2. **Local Node.** Node.js 24.22.1 is installed locally under `~/.local/share/node` and linked into `~/.local/bin`; the system Node 20 is no longer used for this project.
3. **Python environment.** `uv` 0.13.5 was installed locally to create the virtual environment because Debian's `python3.13-venv` package is absent. `make install` supports both `uv` and the standard `venv` path.
4. **Docker group.** The current shell does not yet include the `docker` group. Verification used `sg docker`; normal use requires `newgrp docker` or a logout/login cycle.
5. **CI status.** The CI workflow has not been executed because there is no Git repository or remote in this workspace. The local checks, dependency audits, secret scan, image builds, and image scans passed. The first push should run the workflow end to end.
6. **Migration test.** The migration test was intentionally deferred to WP2, where the initial Alembic migration is introduced. <mark class="revision">Delivered in the WP1/WP2 report below.</mark>
7. **Cleanup.** The Compose stack was stopped and its volumes removed after verification.
8. **Documents.** The architecture source and generated HTML remain current; the PDF was not rebuilt.

</div>

### WP1 — Walking skeleton

**Goal:** Prove that the API, worker, and web shell run together before adding domain features.

**Tasks**

- Create the FastAPI application, `/api/v1` router, OpenAPI document, request-ID middleware, and RFC 9457 problem responses.
- Add liveness and readiness endpoints; readiness checks database access and schema version.
- Add the worker process with graceful shutdown and a placeholder job loop.
- Add the React/Vite application shell with routing, layout, error boundary, loading states, and generated API client.
- Add a thin health/version view in the SPA and a basic error page.
- Establish the API error code and response conventions in one place.

**Outputs**

- API, worker, and SPA start together.
- A documented local start command.
- A contract that later modules can extend.

**Acceptance**

- `GET /health/live` and `GET /health/ready` behave as expected.
- The SPA loads and can call the health endpoint.
- The worker starts and shuts down cleanly.
- OpenAPI generation is part of the build.

**Estimate:** 3–4 developer-days  
**Depends on:** WP0

### WP2 — Persistence and migrations

**Goal:** Make the database baseline explicit, portable, and testable.

**Tasks**

- Configure SQLAlchemy 2.x synchronous sessions and the transaction boundary used by application services.
- Enable SQLite production pragmas: WAL, foreign keys, `busy_timeout`, `synchronous=FULL`, and `BEGIN IMMEDIATE` for write transactions.
- Add UUIDv7 identifiers, UTC timestamps, optimistic-concurrency `version` columns, and the shared value-object conventions.
- Create the initial Alembic migration for the foundation tables.
- Add an idempotent synthetic seed script for development and tests.
- Add a migration test that starts from an empty database and reaches the current head.
- Add repository-level tests for transaction rollback and optimistic concurrency.

**Outputs**

- Initial schema and migration.
- Seed data for local development.
- Documented database and migration conventions.

**Acceptance**

- `alembic upgrade head` succeeds from an empty database.
- A failed transaction leaves no partial writes.
- SQLite pragmas are verified at connection time.
- The seed script can run twice without duplicating data.

**Estimate:** 3–5 developer-days  
**Depends on:** WP0

### WP1 and WP2 implementation report (2026-10-25)

<div class="revision">

**Status:** WP1 and WP2 implemented and verified locally. The CI workflow is ready but has not run because this workspace is not a Git repository.

**WP1 delivered**

- Application factory with `/api/v1`, `/api/v1/system/info`, and root `/health/live` and `/health/ready` probes.
- Request-ID middleware that preserves a safe caller ID or generates a UUIDv7, returns `X-Request-ID`, and attaches the same value to structured JSON logs.
- RFC 9457 `application/problem+json` responses with stable error codes, field errors, and trace IDs, plus handlers for validation, HTTP, deliberate, and unexpected failures.
- Readiness checks database access and the exact Alembic revision; API startup fails fast when the schema is missing or stale.
- OpenAPI 3.1 generation to `docs/openapi.json`, typed SPA client generation to `frontend/src/api/schema.d.ts`, and drift checks in `make check`.
- React 19 shell with routing, shared layout, class error boundary, route error page, 404 page, query provider, loading states, and a live health/version view.
- Worker schema validation, database heartbeat, placeholder loop, and SIGINT/SIGTERM shutdown.

**WP2 delivered**

- SQLAlchemy 2.x infrastructure with separate query-only read and write engines for SQLite.
- Connection-time pragmas: WAL, foreign keys, `busy_timeout=5000`, `synchronous=FULL`, `temp_store=MEMORY`, and `query_only` on reads.
- `BEGIN IMMEDIATE` write transactions and a `Database.write_session()` commit/rollback boundary that repositories cannot bypass.
- UUIDv7 identifiers, UTC-normalized timestamps, and optimistic-concurrency `version` columns.
- Initial `0001_foundation` migration creating `admin_setting`, with upgrade and downgrade paths.
- Idempotent synthetic seed for three foundation settings, refusing to run against a stale schema.
- Repository tests for commit, rollback, read-only enforcement, optimistic concurrency, schema refusal, and seed idempotency.
- Convention documents: `docs/guides/api-conventions.md` and `docs/guides/database-conventions.md`.

**Verification**

| Check | Result |
|---|---|
| `make check` | Passed: Ruff, mypy, 25 backend tests, ESLint, TypeScript, OpenAPI drift, generated-client drift, 5 frontend tests, and Vite build. |
| Empty-database migration | `alembic upgrade head` reached `0001_foundation`; downgrade to base removed the foundation table. |
| Seed idempotency | First Compose run created 3 rows; a second run created 0 and kept 3 rows. |
| Compose smoke test | API, worker, and web healthy; readiness, version, API docs, OpenAPI, SPA, and SPA history fallback were reachable. |
| Browser check | Headless Chromium loaded the SPA from the web container and rendered `Operational`, `Connected`, and `0001_foundation` from live API calls. |
| Request-ID and problem contract | Caller IDs were echoed; unknown routes returned `application/problem+json`, `NOT_FOUND`, and the same trace ID. |
| Pragma check in container | `journal_mode=wal`, `synchronous=2`, the migration row, and all three seed rows were present on the shared volume. |
| `pip-audit` | No known vulnerabilities. The local project package is skipped because it is not on PyPI. |
| `npm audit --omit=dev` | 0 vulnerabilities. |
| Trivy image scan | API, worker, and web images: 0 HIGH or CRITICAL findings. |
| Architecture HTML freshness | `docs/architecture.html` is up to date. |
| `docs/architecture.pdf` | Untouched. |

**Notes**

1. **Explicit migrations.** The API refuses to start unless the database is at the packaged head. Compose provides a one-off `migrate` service that runs `alembic upgrade head` and the development seed before the API and worker start. Production should run migration as a separate release step.
2. **Read/write split.** Read sessions use a `query_only` engine. A test proves that an accidental write through a read session fails instead of silently committing.
3. **Foundation scope.** `admin_setting` exists to prove the persistence conventions. Identity, reference data, audit, and outbox tables remain in WP3–WP5.
4. **Generated artifacts.** `docs/openapi.json` and `frontend/src/api/schema.d.ts` are committed for reproducible container builds and CI checks; they must be regenerated with `make openapi`, never hand-edited.
5. **CI status.** Local checks, migrations, Compose smoke, browser check, dependency audits, and image scans passed. The first push to a Git remote must run the workflow end to end.
6. **Docker access.** Docker commands were available directly in the verification shell; the WP0 group-membership caveat no longer applied.
7. **Cleanup.** The Compose stack and its volumes were removed after verification.

</div>

### WP3 — Identity, sessions, and roles

**Goal:** Provide a secure local identity and authorization baseline.

**Tasks**

- Create the `User`, `Session`, and `RoleAssignment` models and migration.
- Implement Argon2id password storage, password policy, rate limiting, lockout, and single-use activation/reset tokens.
- Implement server-side sessions with HttpOnly, Secure, SameSite cookies, CSRF protection, logout, and session revocation.
- Add a one-time superuser bootstrap command.
- Seed the roles `SUPERUSER`, `CLERK_ADMIN`, `CLERK_PLAIN`, `VICEDEAN`, `TEACHER`, `DEGREE_COORDINATOR`, and `STUDENT`.
- Require TOTP MFA for superusers; recommend it for clerk administrators and vice-deans.
- Add authorization dependencies and a permission matrix test suite.
- Add login, logout, password change, and user/role administration screens.

**Phase 0 permission baseline**

| Capability | SUPERUSER | CLERK_ADMIN | CLERK_PLAIN | Teacher roles | STUDENT |
|---|---|---|---|---|---|
| Foundation settings | full | read | read | — | — |
| User and role management | full | manage non-superusers | — | — | — |
| Reference data | full | edit | read | read own context | — |
| People records | full | edit | read | read own context | own placeholder only |
| Audit log | full | read | — | — | — |
| Role-specific home | all | clerk | clerk | teacher | student |

This baseline is intentionally small. Later modules add capabilities; they should not broaden these foundation permissions by default.

**Acceptance**

- Bootstrap creates exactly one superuser credential and forces a password change.
- Login, logout, and session revocation behave correctly.
- Superuser MFA is enforced.
- Unauthorized role/endpoint combinations return `403`.
- The last active superuser cannot be deactivated.
- Role changes are audited.

**Estimate:** 5–7 developer-days  
**Depends on:** WP1, WP2

### WP3 implementation report (2026-10-25)

<div class="revision">

**Status:** WP3 implemented and verified locally. The CI workflow is ready but has not run because this workspace is not a Git repository.

**WP3 delivered**

- Identity schema and `0002_identity` migration: `auth_user`, `auth_session`, `auth_role_assignment`, `auth_token`, and `audit_event`, with uniqueness, check constraints, foreign keys, and lookup indexes.
- Argon2id password storage, a 12–128 character policy with at least three character classes, a local common-password denylist, and safe rejection of a password equal to the current one.
- Per-email sliding-window sign-in throttling, failed-attempt counters, temporary account lockout, and generic authentication failures that do not reveal whether an email exists.
- Single-use activation and password-reset tokens. Only SHA-256 digests are stored; issuing a new token expires the previous unused token for the same purpose.
- Opaque server-side sessions with HttpOnly `tfemngr_session` and readable `tfemngr_csrf` cookies, SHA-256 session-token hashes, absolute and idle expiry, throttled last-seen updates, logout, and revocation on reset, password change (other sessions), disablement, and MFA reset.
- Double-submit CSRF protection bound to the session, with `X-CSRF-Token` required on cookie-authenticated mutations.
- Login gating through `next_step`: `CHANGE_PASSWORD`, `MFA_SETUP`, `MFA_VERIFY`, or `null`. Limited sessions can only read their state, log out, change the password, and complete the required MFA step.
- One-time `tfemngr-bootstrap` command that refuses when any superuser role exists, sets `must_change_password`, and writes a bootstrap audit event. The password comes from the environment, stdin, or a prompt, never a CLI argument.
- TOTP MFA with Fernet-encrypted secrets derived from `TFEM_SECRET_KEY`; superusers must enrol and verify before administration. Non-superusers may enrol from the account screen. Five invalid codes revoke the sign-in session, and MFA failures count toward the same account lockout as password failures.
- Code-defined roles and permission matrix: `SUPERUSER`, `CLERK_ADMIN`, `CLERK_PLAIN`, `VICEDEAN`, `TEACHER`, `DEGREE_COORDINATOR`, and `STUDENT`. Superusers manage all roles; clerk administrators manage only non-superuser, non-clerk-admin accounts. The last active superuser cannot be disabled or lose the role.
- Append-only audit events for bootstrap, login/logout, password and MFA changes, token issuance, user changes, and role replacement.
- Auth endpoints: login, logout, session, password change, activation, reset, MFA setup/enable/verify/disable. Administration endpoints: user list/create/read/update, role replacement, activation/reset token issuance, MFA reset, and the role catalogue.
- React screens for sign-in, activation, password reset, forced password change, MFA setup/verification, account security, account administration, and the role catalogue. Route guards, session navigation, logout, problem alerts, and responsive styles accompany them.
- Regenerated OpenAPI document and typed SPA client; API conventions now cover browser sessions, CSRF, gating, and identity error codes.

**Acceptance evidence**

| Criterion | Evidence |
|---|---|
| Bootstrap creates exactly one superuser credential and forces a password change. | `test_bootstrap_creates_one_superuser_and_audit_entry`; a second bootstrap attempt is rejected. Compose smoke showed `next_step=CHANGE_PASSWORD`. |
| Login, logout, and session revocation behave correctly. | `test_login_password_change_mfa_gate_logout`, `test_activation_and_reset_tokens_are_single_use`, and `test_idle_session_expiry`; Compose login/logout smoke passed. |
| Superuser MFA is enforced. | `test_mfa_verification_and_attempt_limit`, `test_mfa_secret_is_encrypted_at_rest`; admin access was `403` before verification and `200` after it, and five invalid codes locked the account. |
| Unauthorized role/endpoint combinations return `403`. | `test_permission_matrix` and `test_role_permissions_and_last_superuser_guard`; administrative endpoints require the relevant permission. |
| The last active superuser cannot be deactivated. | `test_role_permissions_and_last_superuser_guard` covers self-disable and role removal with `409 LAST_SUPERUSER`. |
| Role changes are audited. | `test_role_changes_write_audit_events` checks the actor, entity, and after JSON. |

**Verification**

| Check | Result |
|---|---|
| `make check` | Passed: Ruff, Ruff format, mypy (47 source files), <mark class="revision">42 backend tests at WP3 completion</mark>, ESLint, TypeScript, OpenAPI drift, generated-client drift, 9 frontend tests, and Vite build. |
| Migration lifecycle | `alembic upgrade head` reached `0002_identity` from an empty database; downgrade to base removed the identity schema. |
| Compose migration and seed | `migrate` applied `0002_identity` and the idempotent seed; API, worker, and web reached healthy state. |
| Compose bootstrap | `python -m backend.cli.bootstrap` created exactly one superuser on the shared volume. |
| Compose API flow | Readiness reported `schema_revision=0002_identity`; login gating, password change, MFA setup/enable, an authenticated admin list, CSRF rejection, single-use activation, clerk-admin restrictions, and logout passed. Login and admin responses carried `Cache-Control: no-store`. |
| Container restart | The rebuilt API image decrypted the existing TOTP secret and completed a fresh MFA verification, proving encryption compatibility after the dependency upgrade. |
| `pip-audit` | No known vulnerabilities after upgrading `cryptography` to 50.0.2. The local project package is skipped because it is not on PyPI. |
| `npm audit --omit=dev` | 0 vulnerabilities. |
| Trivy image scan | Web: 0 HIGH/CRITICAL. API and worker: 0 **fixable** HIGH/CRITICAL. Trivy reports 44 unfixed base-image findings in Debian 13.7 (`python:3.13-slim`); the pinned image is the current digest and Debian publishes no fixed versions yet. |
| Architecture HTML freshness | `docs/architecture.html` is up to date. |
| `docs/architecture.pdf` | Untouched. |

**Notes**

1. **Roles are code-defined.** WP3 creates `auth_role_assignment` but not a role table. The catalogue and permission matrix live in reviewed code and are exposed through `GET /api/v1/admin/roles`. This is a deliberate simplification: schema migrations should not be required to change a permission, and a static table would duplicate the code-defined enum. The assignment data remains in the database.
2. **Email delivery was deferred to WP5.** <mark class="revision">WP5 now provides the transactional outbox, worker, Mailpit/Google adapters, and test-email path. Activation and reset tokens are still returned once to the administrator and delivered out of band until identity notification templates are wired.</mark>
3. **Breach checking is local.** The password policy uses a maintained-in-code denylist for the Phase 0 baseline. A k-anonymity breached-password service can be added behind the same policy function when outbound network access is approved.
4. **MFA scope.** TOTP is mandatory for superusers and optional for other roles. Five invalid codes revoke the sign-in session, and password and MFA failures share the consecutive-failure account lockout so repeated password logins cannot multiply TOTP guesses. Recovery codes, WebAuthn, and device/session management screens are deferred; an administrator can reset a user's MFA.
5. **Throttling topology.** The sliding-window limiter is in-process and bounded to 10,000 active keys. It matches the supported one-API-process Phase 0 topology; a multi-process deployment needs a shared limiter behind the same interface.
6. **Unfixed base-image findings.** The security gate treats fixable findings as blocking. The remaining Debian findings are unfixed upstream and live in base utilities that the application does not invoke; they should be re-evaluated when the base image is refreshed.
7. **CI status.** Local checks, Compose smoke, dependency audits, image scans, and the browser-facing SPA check passed. The first push to a Git remote must run the workflow end to end.
8. **Cleanup.** The Compose stack and its volumes are removed after verification; locally built images remain.

</div>

### WP4 — Reference data and people

**Goal:** Provide the minimum academic and people data that Phase 1 needs.

**Tasks**

- Create models, validation, services, APIs, and administration screens for academic years, terms, degrees, knowledge areas, and defence calls.
- Create student, teacher, and external-person records; record full-time status, knowledge areas, degrees taught, and external-advisor email where applicable.
- Add staff account creation and role assignment on top of the identity baseline.
- Add synthetic seed data covering both degree levels and a small set of teachers and students.
- Add list/create/edit/disable flows with optimistic concurrency and audit.
- Add validation tests and authorization tests for each foundation resource.

Defence calls are created as the container for later work. Rooms, slots, blackout dates, and scheduling runs remain Phase 2, so Phase 0 does not implement a scheduling UI or planner.

**Outputs**

- Foundation reference-data APIs and screens.
- People records and staff account management.
- A reproducible demo dataset.

**Acceptance**

- An authorized clerk can create an academic year, term, degree, knowledge area, and defence call.
- A teacher and a student can be created and viewed according to the Phase 0 permission baseline.
- An external person can be recorded without receiving an account.
- Invalid dates, duplicate codes, and missing required fields are rejected.
- Every successful change appears in the audit log.

**Estimate:** 4–6 developer-days  
**Depends on:** WP3

### WP4 implementation report (2026-10-26)

<div class="revision">

**Status:** WP4 implemented and verified locally. The CI workflow is ready but has not run because this workspace is not a Git repository.

**WP4 delivered**

- Migration `0003_reference_people` creates `academic_year`, `term`, `degree`, `knowledge_area`, `defence_call`, `teacher`, `student`, `teacher_area`, `teacher_degree`, and `external_person` on top of the identity baseline.
- `backend/modules/reference` implements academic-year, term, degree, knowledge-area, and defence-call repositories, validation, application services, schemas, audit, and optimistic concurrency. `backend/modules/people` does the same for teachers, students, external persons, teacher area/degree links, and account linking.
- The API exposes top-level `/api/v1/academic-years`, `/terms`, `/degrees`, `/knowledge-areas`, `/defence-calls`, `/teachers`, `/students`, and `/external-persons` resources, plus `GET /api/v1/terms/{term_id}/calls`. List, read, create, and `PATCH` are available; there is no generic delete.
- Permissions are `REFERENCE_READ`, `REFERENCE_WRITE`, `PEOPLE_READ`, and `PEOPLE_WRITE`. Superusers and clerk administrators can write, plain clerks can read, and the remaining Phase 0 roles have no foundation read permission.
- Validation covers academic-year and term date containment, the enrolment window, one ordinary call per term, unique codes and term sequences, active parent degrees and knowledge areas, and account/profile email matching. Required fields reject blank or cleared values.
- Every successful create or update writes an `audit_event`; disabled rows remain queryable and keep their history.
- The seed creates the 2026–2027 academic year, two terms, both degree levels, three knowledge areas, one ordinary defence call, two teachers, two students, and one external advisor. It remains idempotent and leaves people unlinked from accounts.
- The SPA adds `/admin/reference` and `/admin/people` with a shared CRUD panel, tabbed resources, search, status filters, pagination, forms, inline validation, enable/disable actions, and optimistic-version handling.
- `tests/test_reference_people.py` covers reference and people CRUD, validation, authorization, account linking, date changes, required-field clearing, optimistic concurrency, and audit. The frontend adds administrator-screen tests in `frontend/src/pages/foundation/Foundation.test.tsx`.

**Acceptance evidence**

| Acceptance criterion | Evidence |
|---|---|
| An authorized clerk can create an academic year, term, degree, knowledge area, and defence call. | `test_reference_data_crud_validation_disable_and_audit`; the fresh Compose smoke created all five as a clerk administrator and listed the nested term calls. |
| A teacher and a student can be created and viewed according to the Phase 0 permission baseline. | `test_people_crud_account_link_validation_and_audit` and `test_reference_and_people_permissions`; the Compose smoke created and read both profiles as a clerk administrator. |
| An external person can be recorded without receiving an account. | `ExternalPersonRead` has no account field, the people screen has no account selector for external persons, and the Compose smoke confirmed that the response omits `user_id`. |
| Invalid dates, duplicate codes, and missing required fields are rejected. | `test_reference_data_crud_validation_disable_and_audit`, `test_future_records_cannot_be_orphaned_by_parent_date_changes`, and `test_required_fields_cannot_be_blank_or_cleared`; the Compose smoke received `422` for a term outside its year. |
| Every successful change appears in the audit log. | The reference and people tests query `audit_event`; the Compose smoke produced ten reference/people audit actions for the newly created and changed records. |
| Optimistic concurrency and disable flows work. | The API tests and Compose smoke return `409 STALE_VERSION` for a stale update; disable is a `PATCH` that preserves the row and increments `version`. |
| Teacher and student account linking is constrained. | The people tests reject mismatched emails, disabled accounts, and a second profile for the same account. |
| People responses are not cached by the browser or proxy. | The Compose smoke observed `Cache-Control: no-store` on a teacher response. |

**Verification**

| Check | Result |
|---|---|
| `make check` | Passed: Ruff, Ruff format, mypy (61 source files), 48 backend tests, ESLint, TypeScript, OpenAPI drift, generated-client drift, 11 frontend tests, and Vite build. |
| Migration lifecycle | `test_migration_reaches_head_from_empty_database` reached `0003_reference_people`; `test_migration_can_downgrade` removed the schema down to base. |
| Fresh Compose migration and seed | `0001_foundation -> 0002_identity -> 0003_reference_people`; the seed reported 9 reference rows and 5 people rows. API, worker, and web became healthy. |
| Compose bootstrap | `python -m backend.cli.bootstrap` created one superuser; the smoke changed the temporary password and enrolled TOTP. |
| Compose accounts | The superuser created, activated, and assigned `CLERK_ADMIN` and `TEACHER` accounts; the plain teacher was denied reference reads and writes with `403`. |
| Compose API flow | Created the year, term, degree, area, ordinary call, teacher, student, and external person; listed term calls; updated and disabled records; rejected a stale update and an out-of-year term; confirmed CSRF rejection. |
| Compose web flow | The unprivileged Nginx container served the SPA reference route and proxied `/health/ready` and `/api/v1/system/info`; readiness reported `0003_reference_people`. |
| `pip-audit` | No known vulnerabilities; the local `tfemngr` project is skipped because it is not on PyPI. |
| `npm audit --omit=dev` | 0 vulnerabilities. |
| Trivy image scan | Web: 0 HIGH/CRITICAL. API and worker: 0 **fixable** HIGH/CRITICAL. Trivy still reports 44 unfixed HIGH findings in Debian 13.7 base utilities on `python:3.13-slim`; CI uses `ignore-unfixed: true`. |
| Architecture HTML freshness | `docs/architecture.html` is up to date. |
| `docs/architecture.pdf` | Untouched. |

**Notes**

1. **Defence calls are containers.** WP4 stores the call kind, submission deadline, and defence period. Rooms, slots, blackout dates, scheduling runs, and the scheduling planner remain Phase 2.
2. **Module naming.** The implementation uses a `reference` module for academic reference data rather than the illustrative `academic` folder in §6.4 of the architecture; the boundary and responsibilities are the same.
3. **External persons are accountless by design.** The database table has no `user_id`; external advisors are recorded for later thesis roles and notifications but never receive interactive access.
4. **People are seeded without accounts.** Account creation, activation, and role assignment remain explicit through `/api/v1/admin/users` and the Accounts screen.
5. **Records are disabled, not deleted.** This keeps historical references resolvable for later thesis and audit work; there is no destructive endpoint.
6. **CI status.** Local checks, a fresh Compose smoke, dependency audits, image scans, and the browser-facing SPA check passed. The first push to a Git remote must run the workflow end to end.
7. **Cleanup.** The Compose stack and its volume are removed after verification; locally built images remain.

</div>

### WP5 — Audit, outbox, worker, and email

**Goal:** Make side effects reliable before later workflows depend on them.

**Tasks**

- Create the append-only audit table and a single audit-writing application service.
- Create the transactional outbox table and event contract.
- Implement worker claiming, retry with backoff, deduplication, and a dead-letter view.
- Define an email port; implement a containerized Mailpit adapter and a Google Education SMTP adapter.
- Add a minimal versioned test template and a bilingual test message.
- Ensure notifications are never sent inside the database transaction.
- Add integration tests for rollback, duplicate delivery, retry, and dead-letter handling.

**Outputs**

- Auditable foundation changes.
- Durable outbox and worker dispatch.
- A working test-email path.

**Acceptance**

- A reference-data change writes both the state change and the audit entry in one transaction.
- A rolled-back transaction leaves no outbox event.
- The worker sends a test email through Mailpit.
- Replaying the same event does not send a duplicate email.
- A forced failure reaches the dead-letter view with a visible reason.
- Email credentials are read from configuration, never from source code.

**Estimate:** 4–6 developer-days  
**Depends on:** WP2, WP3

### WP5 implementation report (2026-10-26)

<div class="revision">

**Status:** WP5 implemented and verified locally. The CI workflow is ready but has not run because this workspace is not a Git repository.

**WP5 delivered**

- Migration `0004_outbox_email` adds `outbox_event` and `email_delivery`. It also installs SQLite and PostgreSQL triggers that reject updates and deletes on `audit_event`, making the audit boundary append-only at the database level.
- `backend/modules/notifications` defines the versioned outbox contract, the `notification.email.requested` event, Catalan/English test templates, the admin/outbox service, and the worker dispatcher.
- `backend/platform/mail.py` defines the narrow email port and its adapters: a Mailpit adapter for the Compose stack, a Google Education SMTP adapter selected by configuration, and an in-memory adapter for tests. SMTP credentials are read from `TFEM_SMTP_USERNAME` and `TFEM_SMTP_PASSWORD` settings and are never hard-coded.
- `outbox_event` stores a unique dedupe key, JSON payload, lifecycle status, attempt counters, availability time, claim owner and lease, last error, and completion time. `email_delivery` records each provider attempt, including failed attempts.
- The worker claims due events with a short write transaction, sends email after the claim commits and before the completion transaction starts, records delivery attempts, retries with exponential backoff, and moves exhausted events to `DEAD_LETTER`.
- The API exposes `POST /api/v1/admin/outbox/test-email`, `GET /api/v1/admin/outbox/events`, `GET /api/v1/admin/outbox/events/{event_id}`, and `POST /api/v1/admin/outbox/events/{event_id}/retry`. The new permissions are `OUTBOX_READ` and `OUTBOX_MANAGE`; superusers and clerk administrators have both.
- The SPA adds `/admin/outbox`, with status filters, attempt counts, visible dead-letter reasons, manual retry, and a Catalan/English test-email form. Sending remains asynchronous; the page never claims the API delivered the message itself.
- Compose now starts Mailpit by default and configures the worker for the Mailpit transport. The Google Education transport is configuration-only and documented in `.env.example` and the README.
- `tests/test_outbox_notifications.py` covers transactional commit and rollback, append-only audit guards, dedupe replay, worker delivery outside the write transaction, exponential retry, dead-letter visibility, manual retry, permission checks, and both email transports.

**Acceptance evidence**

| Acceptance criterion | Evidence |
|---|---|
| A reference-data change writes both the state change and the audit entry in one transaction. | The WP4 reference tests assert both rows; the fresh Compose smoke created a reference row as a clerk, read the matching `reference.academic_year.created` audit event, and confirmed that an audit update is blocked by the append-only trigger. |
| A rolled-back transaction leaves no outbox event. | `test_enqueue_rolls_back_with_state_and_audit` raises after writing a degree, audit event, and outbox event; after rollback all three counts are zero. |
| The worker sends a test email through Mailpit. | The fresh Compose smoke queued a Catalan test email from the API, observed the worker complete the event with provider `mailpit`, and found the message in Mailpit. |
| Replaying the same event does not send a duplicate email. | `test_duplicate_enqueue_and_replay_do_not_send_twice` and the Compose smoke reuse the same dedupe key; the event is returned as deduplicated and Mailpit still contains one message. The worker also checks for an existing `SENT` delivery before sending. |
| A forced failure reaches the dead-letter view with a visible reason. | `test_retry_backoff_dead_letter_api_and_manual_retry` forces two SMTP failures and reads `last_error` through the API. The Compose smoke stopped Mailpit, observed a `DEAD_LETTER` event with a `gaierror` reason, restarted Mailpit, retried, and verified `FAILED` then `SENT` delivery history. |
| Email credentials are read from configuration, never from source code. | `test_google_and_mailpit_transports_are_configuration_driven` builds both adapters from `Settings`; passwords use `SecretStr` and are absent from the settings representation. `.env.example` contains placeholders, not credentials. |
| Notifications are never sent inside the database transaction. | `test_email_io_happens_outside_the_write_transaction` inspects the event from a separate read connection during `send` and observes `CLAIMED`, proving that the claim is committed and completion has not started. |
| The audit table is append-only. | The migration triggers are exercised by `test_audit_table_rejects_updates_and_deletes`; the Compose smoke also rejects an audit update. |

**Verification**

| Check | Result |
|---|---|
| `make check` | Passed: Ruff, Ruff format, mypy (72 source files), 59 backend tests, ESLint, TypeScript, OpenAPI drift, generated-client drift, 12 frontend tests, and Vite build. |
| Migration lifecycle | `test_migration_reaches_head_from_empty_database` reached `0004_outbox_email`; `test_migration_can_downgrade` removed the schema and audit triggers down to base. |
| Fresh Compose migration and seed | `0001_foundation -> 0002_identity -> 0003_reference_people -> 0004_outbox_email`; the seed reported 9 reference rows and 5 people rows. API, worker, web, and Mailpit became healthy. |
| Compose bootstrap and accounts | The bootstrap created one superuser; the smoke changed the password, enrolled TOTP, and created active `CLERK_ADMIN` and `TEACHER` accounts. The plain teacher was denied the outbox with `403`. |
| Compose outbox flow | Queued a test email with CSRF protection, observed worker completion with provider `mailpit`, and found the Catalan message in Mailpit. Reusing the dedupe key did not add a second message. Stopping Mailpit produced a dead letter with a visible reason; restarting Mailpit and retrying produced delivery attempts `FAILED, SENT` and one recovered message. |
| Compose web flow | The unprivileged Nginx container served `/admin/outbox` and proxied `/health/ready` and `/api/v1/system/info`; readiness reported `0004_outbox_email`. |
| `pip-audit` | No known vulnerabilities; the editable local project is skipped because it is not on PyPI. |
| `npm audit --omit=dev` | 0 vulnerabilities. |
| Trivy image scan | API, worker, and web: 0 fixable HIGH/CRITICAL with `ignore-unfixed: true`, matching the CI gate. |
| Architecture HTML freshness | `docs/architecture.html` is up to date; the architecture source did not need a revision for this package. |
| `docs/architecture.pdf` | Untouched. |

**Notes**

1. **Email transport is configuration-driven.** Compose uses Mailpit. Production sets `TFEM_EMAIL_TRANSPORT=google`, `TFEM_SMTP_SECURITY=starttls`, and credentials from the secret store. The application refuses to start with the Mailpit transport outside development/tests or with the Google transport when credentials are missing.
2. **Activation and reset emails are not wired yet.** Tokens are still returned to the administrator and delivered out of band. The outbox and template path are ready; identity-workflow notification templates belong to the follow-up notification work rather than this foundation package.
3. **Manual retry extends the attempt budget.** It preserves failed-attempt rows and appends the successful send, instead of resetting counters and colliding with the unique `(outbox_event_id, attempt)` key.
4. **At-least-once delivery.** The worker prevents duplicate sends with the dedupe key and the `SENT` delivery guard. A crash between SMTP acceptance and the completion commit can still produce a duplicate, which is the standard at-least-once trade-off described in the architecture; the idempotent guard covers replays and manual retries.
5. **Single worker topology.** SQLite remains the supported one-API-process, one-worker deployment. The claim uses `BEGIN IMMEDIATE`; the dispatcher adds `FOR UPDATE SKIP LOCKED` for PostgreSQL.
6. **CI status.** Local checks, a fresh Compose smoke, dependency audits, and image scans passed. The first push to a Git remote must run the workflow end to end.
7. **Cleanup.** The Compose stack and its volume are removed after verification; locally built images remain.

</div>

### WP6 — Role-based UI shell and internationalization

**Goal:** Make the skeleton usable by each role and ready for bilingual operation.

**Tasks**

- Add role-specific home pages and navigation with explicit loading, empty, forbidden, and not-found states.
- Extract Phase 0 strings into Catalan and English translation resources.
- Add a locale switcher and persist the user's language preference.
- Format dates and times in the school timezone while keeping UTC instants in the API.
- Add keyboard navigation, focus treatment, labels, and an accessibility smoke test.
- Add frontend tests for role rendering, form errors, and locale switching.

**Outputs**

- A coherent role-based shell.
- Catalan and English UI for all Phase 0 screens.
- An accessibility baseline for later screens.

**Acceptance**

- Every Phase 0 screen is available in both languages.
- No Phase 0 user-facing string is hardcoded outside the translation resources.
- A student, teacher, clerk, and superuser see the correct navigation.
- Keyboard-only navigation covers login and the foundation admin flows.
- The frontend test suite passes.

**Estimate:** 4–6 developer-days  
**Depends on:** WP1, WP3

### WP6 implementation report (2026-10-26)

<div class="revision">

**Status:** WP6 implemented and verified locally. The CI workflow is ready but has not run because this workspace is not a Git repository.

**WP6 delivered**

- Migration `0005_user_locale` adds a persisted `auth_user.locale` preference constrained to `ca` and `en`, defaulting to Catalan. Existing accounts receive the default.
- `UserRead` now exposes `locale`, and `PATCH /api/v1/auth/preferences` updates it with CSRF protection, returns the refreshed session state, and writes a `user.locale_changed` audit event in the same transaction.
- `frontend/src/i18n/resources.ts` contains the complete Catalan and English translation catalogue. TypeScript enforces that the two catalogues have exactly the same keys, and a frontend test asserts that every value is non-empty.
- All Phase 0 screens use the shared `I18nProvider`: sign-in, activation/reset, password change, MFA setup/verification, home, reference data, people, accounts and roles, outbox, forbidden, not-found, and route/error boundary states.
- The header has a keyboard-accessible locale switcher. Anonymous choices are mirrored in browser storage; authenticated choices are persisted on the account and restored on the next sign-in. The server value is authoritative when a session is restored.
- Role-specific home pages and navigation are driven by the code-defined roles. Students, teachers, vice-deans, and coordinators see their own workspace and no administration links; plain clerks see read-only reference data and people; clerk administrators and superusers see reference data, people, outbox, and accounts.
- Foundation routes now use a read-permission guard, and `CrudPanel` hides create/edit/disable actions for read-only clerks while showing an explicit read-only notice. Account and outbox routes retain the administrator guard.
- Dates and times remain UTC in API payloads and are formatted in `Europe/Andorra` with the selected locale. The school-time display, deadlines, token expiry, last sign-in, and outbox timestamps all use the shared formatter.
- The shell has a skip link, labelled navigation and form controls, visible focus treatment, translated loading/empty/forbidden/not-found states, and a reduced-motion-safe loading indicator.
- `frontend/src/Shell.test.tsx` covers role rendering, read-only clerk access, forbidden/not-found states, locale restoration, locale switching and persistence, anonymous locale storage, translated form errors, keyboard-only login, keyboard-only foundation creation, translation completeness, and axe checks on login and reference data.
- `@testing-library/user-event` and `axe-core` are development-only test dependencies.

**Acceptance evidence**

| Acceptance criterion | Evidence |
|---|---|
| Every Phase 0 screen is available in both languages. | Every screen renders through the shared translation provider. The resource-completeness test proves identical Catalan/English key sets and non-empty values; screen tests exercise English flows and Catalan home/login/error transitions. |
| No Phase 0 user-facing string is hardcoded outside the translation resources. | User-facing JSX and validation copy resolves through `t(...)`; only developer diagnostics such as the root-element guard and console logging remain literal. |
| A student, teacher, clerk, and superuser see the correct navigation. | `Shell.test.tsx` parameterizes student, teacher, vice-dean, degree coordinator, plain clerk, clerk administrator, and superuser sessions and asserts the exact administration links. Plain-clerk read-only access is tested separately. |
| Keyboard-only navigation covers login and the foundation admin flows. | Keyboard tests tab to the login fields and submit with Enter, then tab to the Degrees resource, fill the Code and Name fields, and submit with Enter. |
| The frontend test suite passes. | `make check` runs 29 frontend tests across five files. |
| Locale choice persists for the account. | Backend `test_locale_preference_persists_and_is_audited`; frontend locale restoration/switching tests; the fresh Compose smoke changed the superuser locale, logged out, logged back in, and observed `en` after MFA verification. |
| The accessibility baseline is explicit. | The axe smoke runs on the login and reference-data screens with no violations; the login and admin flows are also exercised with keyboard-only navigation. |

**Verification**

| Check | Result |
|---|---|
| `make check` | Passed: Ruff, Ruff format, mypy (73 source files), 60 backend tests, ESLint, TypeScript, OpenAPI drift, generated-client drift, 29 frontend tests, and Vite build. |
| Migration lifecycle | `test_migration_reaches_head_from_empty_database` reached `0005_user_locale` and found the `locale` column; `test_migration_can_downgrade` removed the schema down to base. |
| Fresh Compose migration and seed | `0001_foundation -> 0002_identity -> 0003_reference_people -> 0004_outbox_email -> 0005_user_locale`; the seed reported 9 reference rows and 5 people rows. API, worker, web, and Mailpit became healthy. |
| Compose locale flow | The bootstrap superuser changed the password and enrolled TOTP, changed locale to English, logged out, signed in again, and received `MFA_VERIFY` with `locale=en`; after verification the session still reported English. The database held one `user.locale_changed` audit event with `ca -> en`. |
| Compose validation | A locale change without CSRF returned `403 CSRF_INVALID`; an unsupported `fr` locale returned `422`. |
| Compose web flow | The unprivileged Nginx container served the reference, people, and outbox SPA routes and proxied `/health/ready`; readiness reported `0005_user_locale`. |
| Translation resources | The catalogue key sets are identical in both languages, and no value is blank. |
| Accessibility | The axe smoke on login and reference data reported no violations; keyboard-only login and degree creation passed. |
| `pip-audit` | No known vulnerabilities; the editable local project is skipped because it is not on PyPI. |
| `npm audit --omit=dev` | 0 vulnerabilities. The added axe/user-event packages are development-only. |
| Trivy image scan | API, worker, and web: 0 fixable HIGH/CRITICAL with `ignore-unfixed: true`, matching the CI gate. |
| Architecture HTML freshness | `docs/architecture.html` is up to date; the architecture source did not need a revision for this package. |
| `docs/architecture.pdf` | Untouched. |

**Notes**

1. **Catalan is the default.** The account and browser default to `ca`; `en` is available everywhere and is the fallback catalogue for missing strings.
2. **Two persistence layers.** Browser storage lets anonymous screens remember a choice, while an authenticated account stores the authoritative locale in `auth_user`. Restoring a session adopts the server value.
3. **Role precedence.** Multi-role accounts use an explicit precedence order for the home layout: superuser, clerk administrator, plain clerk, vice-dean, degree coordinator, teacher, student.
4. **Read-only clerks.** Plain clerks can inspect reference data and people but cannot open the outbox or account administration, and mutation controls are hidden as well as denied by the API.
5. <mark class="revision">**API problem messages.** The client localizes stable problem codes, known field-level validation messages, dynamic validation messages, and unknown field errors. The API payload remains English for non-browser clients; the SPA no longer renders raw server detail.</mark>
6. **Accessibility scope.** The axe smoke is a regression baseline, not a full manual WCAG audit. It covers structure, names, roles, labels, and common ARIA issues in jsdom; real-browser testing remains part of the end-to-end work.
7. **CI status.** Local checks, a fresh Compose smoke, dependency audits, and image scans passed. The first push to a Git remote must run the workflow end to end.
8. **Cleanup.** The Compose stack and its volume are removed after verification; locally built images remain.

</div>

### WP7 — Container delivery, backup, and observability

**Goal:** Make the skeleton deliverable as a versioned container stack and recoverable by a small team.

**Tasks**

- Build final multi-stage images for the API, worker, and web/reverse-proxy container; pin base images, run as non-root, and use a minimal runtime.
- Create the Docker Compose stack with the API, worker, reverse proxy, backup sidecar, named volumes for SQLite and the reserved file volume, and internal networks.
- Keep Mailpit in a development/test Compose profile; production uses the Google SMTP adapter.
- Configure TLS termination in the containerized reverse proxy, plus security headers and restricted CORS.
- Run migrations in a one-off container before the new version starts; fail fast on schema mismatch.
- Add structured JSON logs with request ID and actor reference, health/readiness checks, a basic metrics endpoint, and disk/database monitoring.
- Add containerized backup and restore commands for the database and reserved file volume; perform a restore into a clean environment.
- Document image update, rollback, and secret rotation in the operational runbook.

**Outputs**

- Versioned container images and a repeatable Docker Compose delivery.
- A tested backup and restore procedure.
- Observable health and failure signals.

**Acceptance**

- The stack starts on a clean host with only Docker Engine and Compose.
- No host Python, Node, Caddy, Nginx, Mailpit, or SQLite CLI is required to run the delivered stack.
- All application containers run as non-root, and no secret is baked into an image.
- Readiness fails when the database is unavailable or the schema is stale.
- A backup can be restored into a clean environment without manual repair.
- Logs correlate a request across API and worker where applicable.
- Image rollback and the runbook are sufficient for a second operator to recover the system.

**Estimate:** 5–7 developer-days  
**Depends on:** WP4, WP5

### WP7 implementation report (2026-10-26)

<div class="revision">

**Status:** WP7 implemented and verified locally. The CI workflow is ready but has not run because this workspace is not a Git repository.

**WP7 delivered**

- The API, worker, and web images are multi-stage, pinned-base, run as non-root (`app` UID 999 for Python services, `nginx` UID 101 for the web edge), and carry OCI title/version/revision labels. `TFEM_IMAGE_TAG` selects the release tag used by Compose.
- Compose now runs `migrate`, `api`, `worker`, `backup`, `tls-init`, `web`, and a development-only `mailpit` profile. The API is not published to the host; the internal `backend` network is the only path from the web edge to the API.
- Named volumes separate the SQLite database (`app-data`), reserved file volume (`file-data`), backups (`backup-data`), TLS material (`tls-certs`), and worker/backup heartbeats (`runtime-data`).
- The unprivileged Nginx edge terminates TLS on `8443`, serves HTTP on `8080`, proxies `/api` and `/health`, and adds HSTS, CSP, frame, MIME-sniffing, referrer, and permissions headers. A development self-signed certificate is generated into the TLS volume when empty; production certificates can be mounted over `/certs`.
- CORS remains an explicit allow-list through `TFEM_WEB_ORIGINS`; an unknown origin receives no `Access-Control-Allow-Origin`.
- The one-off `migrate` service applies Alembic and the idempotent seed before API and worker start. API readiness checks both database reachability and the exact schema head.
- `GET /metrics` exposes Prometheus text metrics for database/schema state, outbox counts and oldest age, disk free/total bytes, worker and backup heartbeat ages, and in-process request counters. It is not proxied by the public web edge.
- `0006_outbox_request_id` stores the originating API request ID on outbox events. API access logs include request ID and actor reference; worker delivery logs include the same request ID and event ID.
- `backend.cli.backup` provides `create`, `verify`, `restore`, and `sidecar` commands. The backup sidecar creates verified daily snapshots of the database and reserved file volume, keeps seven copies, and writes a heartbeat. Restore refuses existing destinations unless forced and verifies every checksum and SQLite integrity.
- `docs/operations/runbook.md` documents the service shape, development and production startup, TLS, health/metrics/logs, backup/restore, image update and rollback, secret rotation, and failure response.

**Acceptance evidence**

| Acceptance criterion | Evidence |
|---|---|
| The stack starts on a clean host with only Docker Engine and Compose. | Fresh `make up` created all containers, networks, and volumes from images and reached HTTP/HTTPS readiness. The smoke uses only Docker and host `curl`/Python verification clients; no host application runtime is used to serve the stack. |
| No host Python, Node, Caddy, Nginx, Mailpit, or SQLite CLI is required to run the delivered stack. | All application processes run in images. Migrations, backup, restore, TLS generation, and proxy work run in containers. |
| All application containers run as non-root, and no secret is baked into an image. | The smoke checked `id` in `api`, `worker`, `backup`, and `web`; image inspection showed no `TFEM_SECRET_KEY` or `TFEM_SMTP_PASSWORD` environment value and confirmed OCI labels. |
| Readiness fails when the database is unavailable or the schema is stale. | `test_readiness_fails_when_database_is_unavailable` and `test_readiness_fails_when_schema_is_stale` assert `503 NOT_READY`; the API healthcheck uses `/health/ready`. |
| A backup can be restored into a clean environment without manual repair. | `tests/test_backup.py` covers verified create/restore, tamper detection, and overwrite refusal. The Compose smoke created a backup containing a file-volume marker, restored it into fresh volumes, and verified schema `0006_outbox_request_id`, seed row counts, and file bytes. |
| Logs correlate a request across API and worker where applicable. | `test_access_logs_correlate_request_and_actor` parses the JSON access log and asserts request ID and actor. `test_worker_logs_outbox_request_id` asserts the outbox row and worker completion log share the originating request ID. |
| Image rollback and the runbook are sufficient for a second operator to recover the system. | Images are selected by `TFEM_IMAGE_TAG`; the runbook documents tag-based rollback, forward-only migration policy, restore-first recovery, TLS replacement, and SMTP/application secret rotation. |

**Verification**

| Check | Result |
|---|---|
| `make check` | Passed: Ruff, Ruff format, mypy (77 source files), 69 backend tests, ESLint, TypeScript, OpenAPI drift, generated-client drift, 29 frontend tests, and Vite build. |
| Migration lifecycle | `test_migration_reaches_head_from_empty_database` reached `0006_outbox_request_id` and found the outbox `request_id` column; downgrade to base passed. |
| Fresh Compose startup | `make up` started the development profile from empty volumes; migrations ran through `0006_outbox_request_id`, the seed created 9 reference and 5 people rows, and API/worker/backup/web/Mailpit reached healthy state. |
| TLS and headers | HTTP `8080` and HTTPS `8443` readiness both returned `0006_outbox_request_id`; the HTTPS response carried HSTS, CSP, `X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, and `Permissions-Policy`. |
| Non-root and internal network | `api`, `worker`, and `backup` ran as UID 999; `web` ran as UID 101. Host port `8000` was closed; only `web` and the development Mailpit ports were published. |
| CORS | The configured `https://localhost:8443` origin received an allow header; `https://evil.example` received none. |
| Metrics and health | `/metrics` reported database/schema up, outbox counts, disk capacity, request counters, and live worker/backup heartbeat ages. `/metrics` is not proxied by public Nginx. |
| Backup/restore drill | Backup sidecar created verified snapshots; a manual backup after writing a file-volume marker verified successfully; clean-volume restore reproduced schema and seed rows plus the marker file. |
| Image metadata | OCI labels were present and image configuration contained no application secret values. |
| Image tags and rollback | `TFEM_IMAGE_TAG=2026-10-26 docker compose config` selected `tfemngr-api`, `tfemngr-worker`, and `tfemngr-web` release tags; the runbook documents rollback and restore-first recovery. |
| `pip-audit` | No known vulnerabilities; the editable local project is skipped because it is not on PyPI. |
| `npm audit` | 0 vulnerabilities. |
| Trivy image scan | API, worker, and web: 0 fixable HIGH/CRITICAL with `ignore-unfixed: true`, matching the CI gate. |
| Architecture HTML freshness | `docs/architecture.html` is up to date; the architecture source did not need a revision for this package. |
| `docs/architecture.pdf` | Untouched. |

**Notes**

1. **Self-signed development TLS.** The TLS volume receives a generated localhost certificate for development. Production must mount the school certificate and key over `/certs`; the runbook covers replacement and private-key permissions.
2. **Mailpit is a development profile.** `make up` adds `--profile dev`. Production starts without the profile and must configure the Google Education SMTP transport; the application rejects Mailpit in staging/production.
3. **API is internal-only.** The old host port `8000` is intentionally removed. Operators use the `web` edge at `8080`/`8443`; API documentation remains available at `/api/docs` through the proxy, and metrics are internal to the API network.
4. **File volume is reserved.** Phase 0 does not yet store manuscripts, but `file-data` is mounted, backed up, and restored so Phase 1 inherits a tested durable path.
5. **Rollback is image-tag based.** Migrations are forward-only in production. The runbook requires a verified backup before an incompatible release and restore-first recovery rather than ad-hoc schema downgrade.
6. **Application-key rotation is disruptive.** `TFEM_SECRET_KEY` also protects TOTP secrets. The runbook treats its rotation as planned maintenance with MFA reset/re-enrolment; SMTP credentials rotate independently.
7. **CI status.** Local checks, a fresh Compose smoke, dependency audits, and image scans passed. The first push to a Git remote must run the workflow end to end.
8. **Cleanup.** The Compose stack and its volumes are removed after verification; locally built images remain.

</div>

### WP8 — Security and quality baseline

**Goal:** Close the foundation risks before domain work starts.

**Tasks**

- Review the authentication, session, CSRF, role-assignment, and admin threat surface.
- Verify security headers, CORS, cookie flags, rate limits, lockout, and secret handling.
- Run the authorization matrix across all roles and endpoints.
- Add an OpenAPI diff gate and a generated-client check.
- Add an end-to-end smoke test covering login, foundation data creation, audit, and test email.
- Run dependency, secret, and container scans; generate an SBOM; record accepted findings.
- Run a small concurrency smoke test for SQLite reads plus a single writer; document the result as a baseline, not a capacity guarantee.

**Outputs**

- Security checklist and test evidence.
- CI gates covering the foundation.
- A documented SQLite baseline.

**Acceptance**

- No high or critical unresolved security finding remains without an explicit acceptance.
- Authorization tests cover every Phase 0 role and foundation endpoint.
- The end-to-end smoke test passes in CI.
- The SQLite concurrency smoke test shows no lock errors under the documented baseline.

**Estimate:** 2–3 developer-days  
**Depends on:** WP7

### WP8 implementation report (2026-10-26)

<div class="revision">

**Status:** WP8 implemented and verified. The CI workflow later passed remotely in run `40410652469`.

**WP8 delivered**

- `docs/guides/security-baseline.md` records the threat model, controls, authorization matrix, scan results, accepted findings, CI gates, and residual risks.
- `tests/test_authorization_matrix.py` exercises every Phase 0 role against all foundation list endpoints, nested term calls, account/role/outbox lists, reference and people writes, account creation, test-email enqueue, missing-CSRF rejection, and anonymous rejection. The superuser case completes the MFA-gated session path.
- `tests/test_security.py` covers CORS allow/reject, unsafe cross-origin request rejection, production cookie flags, secret-free user projections, and the reverse-proxy security/header configuration.
- Unsafe browser requests with a disallowed `Origin` or `Referer` are rejected before mutation handling; non-browser clients that omit both headers remain supported.
- `tests/test_sqlite_concurrency.py` runs one `BEGIN IMMEDIATE` writer against eight query-only readers for 40 writes and 1,600 reads and asserts no lock or read failures.
- `tools/e2e/foundation_smoke.py` is a committed end-to-end flow: bootstrap sign-in, password change, TOTP enrolment, clerk/teacher provisioning, CSRF and role denial checks, all foundation resource creation, audit verification, test email through Mailpit, dedupe replay, and rejected-origin CORS.
- CI now runs the E2E flow after Compose startup, uses the reviewed `.gitleaks.toml` allowlist, audits dependencies with `pip-audit --skip-editable`, and generates/uploads CycloneDX SBOMs for API, worker, and web.
- `tools/security/scan.sh` provides a local repeatable dependency/image scan and SBOM generation command (`make security-scan`), writing ignored artifacts under `artifacts/`.

**Acceptance evidence**

| Acceptance criterion | Evidence |
|---|---|
| No high or critical unresolved security finding remains without explicit acceptance. | Trivy fixable gate is 0 on API/worker/web. Full scans report 44 HIGH, 0 CRITICAL unfixed Debian base-utility findings; `docs/guides/security-baseline.md` records the explicit acceptance, rationale, owner, and review point. |
| Authorization tests cover every Phase 0 role and foundation endpoint. | `test_authorization_matrix.py` parameterizes all seven roles across all eight foundation list endpoints, nested calls, admin/outbox reads, reference/people writes, admin mutations, and test-email enqueue. |
| The end-to-end smoke test passes in CI. | The committed E2E script ran successfully against a fresh Compose stack and is wired into the containers CI job. GitHub Actions run `40410652469` passed the Containers job. |
| The SQLite concurrency smoke test shows no lock errors under the documented baseline. | `test_sqlite_concurrency.py` passed with 1 writer, 8 readers, 40 writes, and 1,600 reads. |
| Security headers, CORS, cookie flags, rate limits, lockout, and secret handling are verified. | `test_security.py`, existing identity lockout/rate tests, and the WP7 Compose header/CORS/non-root smoke provide the evidence. |
| OpenAPI drift and generated-client checks are gates. | `make check` and CI run `tools/openapi/build.py --check` and `npm run api:check`. |
| Dependency, secret, and container scans pass and an SBOM is generated. | `pip-audit`, `npm audit`, Gitleaks, Trivy, and CycloneDX SBOM generation are recorded in the security baseline and wired into CI. |

**Verification**

| Check | Result |
|---|---|
| `make check` | Passed: Ruff, Ruff format, mypy (78 source files), 77 backend tests, ESLint, TypeScript, OpenAPI drift, generated-client drift, 29 frontend tests, and Vite build. |
| Security tests | CORS, cross-origin mutation rejection, production cookie flags, projection safety, reverse-proxy configuration, authorization matrix, lockout/rate limits, and concurrency passed. |
| E2E Compose smoke | Bootstrap, password change, TOTP, account provisioning, CSRF/role denial, all foundation resources, audit actions, test email through Mailpit, dedupe replay, and CORS rejection passed. |
| `pip-audit --skip-editable` | No known vulnerabilities. |
| `npm audit` | 0 vulnerabilities. |
| Gitleaks | No leaks after the reviewed allowlist for synthetic test passwords and documentation placeholders. |
| Trivy fixable gate | API, worker, and web: 0 fixable HIGH/CRITICAL. |
| Full Trivy scan | API/worker: 44 HIGH, 0 CRITICAL unfixed Debian base findings; web: 0. Explicitly accepted in `docs/guides/security-baseline.md`. |
| SBOMs | CycloneDX 1.7 generated for API, worker, and web: 123, 123, and 73 components; CI uploads the three artifacts. |
| SQLite baseline | 1 writer, 8 readers, 40 writes, 1,600 reads, no lock errors. |
| Architecture HTML freshness | `docs/architecture.html` is up to date; the architecture source did not need a revision for this package. |
| `docs/architecture.pdf` | Untouched. |

**Notes**

1. **Base-image findings are explicit.** The accepted HIGH findings are unfixed Debian base utilities, not application dependencies; the fixable gate remains blocking and the baseline lists the review trigger.
2. **Rate limiting is process-local.** The supported Phase 0 topology is one API process; a shared limiter is required before horizontal scaling.
3. **Backups are local and unencrypted at the application layer.** The baseline requires host/volume protection and an encrypted off-host copy before production data is stored.
4. **`TFEM_SECRET_KEY` rotation remains a planned maintenance operation** because it protects TOTP secrets; the runbook documents the re-enrolment procedure.
5. **CI status.** Local gates, E2E, scans, and SBOM generation passed, and the first remote GitHub Actions run passed all jobs.
6. **Cleanup.** The Compose stack and volumes are removed after verification; locally built images and ignored scan artifacts remain.

</div>

### WP9 — Acceptance and handover

**Goal:** Demonstrate that Phase 0 is complete and Phase 1 can start safely.

**Tasks**

- Run the acceptance scenarios in §8 on a clean environment.
- Record the results, deferred items, and accepted risks.
- Finalize the README, environment reference, runbook, and demo script.
- Map the delivered foundation to the architecture decisions in Appendix B.
- Produce a short Phase 1 handoff note listing what Phase 1 can rely on and what remains deferred.

**Outputs**

- Signed-off Phase 0 acceptance record.
- Up-to-date documentation.
- Phase 1 handoff note.

**Acceptance**

- A reviewer who did not implement the phase can follow the demo script.
- All Definition of Done items are checked or explicitly waived.
- No undocumented manual step is required to start or restore the system.

**Estimate:** 2–3 developer-days  
**Depends on:** WP8

### WP9 implementation report (2026-10-26)

<div class="revision">

**Status:** Phase 0 implementation and technical acceptance are complete. The [acceptance record](./acceptance.md) records the clean-environment results, quality gates, accepted risks, and the remaining human sign-off. GitHub Actions run `40410652469` is green.

**WP9 delivered**

- `docs/delivery/phase-0/acceptance.md` records all thirteen acceptance scenarios, quality-gate results, Definition of Done status, accepted risks, deferred work, and the sign-off block.
- `docs/operations/demo-script.md` is a reviewer-runnable path from clean startup through bootstrap, UI walkthrough, automated E2E, delivery/restore checks, destructive restore, and image-tag rollback.
- `docs/delivery/phase-1/handoff.md` lists the stable contracts Phase 1 must preserve, the deferred scope, traceability to the architecture decisions, and recommended first steps.
- `tools/e2e/delivery_smoke.py` is committed and wired into CI. It verifies TLS/headers, CORS, the internal API, non-root containers, live metrics/heartbeats, image metadata, verified backup, clean-volume restore, and restored schema/data/audit/file evidence.
- `tools/e2e/foundation_smoke.py` was expanded to cover both degree levels, duplicate and invalid-date validation, record edit/disable, external-person login denial, permitted-role people access, audit field evidence, and the role-change audit action.
- The worker/backup runtime directory was corrected from the undocumented `runtime_directory` field to `TFEM_RUNTIME_DIR`/`runtime_dir`. A regression test covers the environment mapping, and the delivery smoke now rejects stale heartbeat values instead of merely checking that the metric name exists.
- README, environment reference, runbook links, `/health` metrics documentation, and the acceptance checklist are finalized.

**Acceptance evidence**

| Acceptance criterion | Evidence |
|---|---|
| A reviewer who did not implement the phase can follow the demo script. | `docs/operations/demo-script.md` gives exact clean start, bootstrap, E2E, delivery, destructive restore, rollback, and teardown commands. An independent human dry run remains the pending governance sign-off because no second person was available in this environment. |
| All Definition of Done items are checked or explicitly waived. | The acceptance record and the marked Appendix A checklist show every item. Remote CI passed in run `40410652469`; role “seeding” is satisfied by the code-defined, tested role catalogue; live Google delivery was not attempted without school credentials. |
| No undocumented manual step is required to start or restore the system. | Clean startup is `make up`; bootstrap is documented; E2E and delivery scripts are committed; the destructive restore and rollback are in the demo script and runbook. |

**Acceptance scenarios**

| # | Scenario | Result |
|---|---|---|
| 1 | Clean bootstrap | Pass: fresh volumes, migration `0006_outbox_request_id`, seed, healthy stack. |
| 2 | Superuser bootstrap | Pass: initial password change, TOTP enrolment, full session. |
| 3 | Session and CSRF | Pass: production cookie flags, missing-token `403`, valid-token success, origin rejection. |
| 4 | Role enforcement | Pass: all seven roles and endpoint matrix; last-superuser guard. |
| 5 | Reference data | Pass: both degree levels, create/edit/disable, duplicate `409`, invalid dates `422`, all five resources. |
| 6 | People | Pass: teacher/student/external person, role assignment, no external login, plain-role denial. |
| 7 | Audit | Pass: actor, request ID, entity, before/after, timestamp; role-change and degree-edit evidence. |
| 8 | Outbox and email | Pass: Mailpit delivery, outbox completion, dedupe replay; forced failure/dead-letter covered by test. |
| 9 | Backup and restore | Pass: off-volume copy, `down -v`, restore into new volumes, schema/data/audit/file verification. |
| 10 | Bilingual shell | Pass by 29 frontend tests: locale catalogues, switching, translated errors, dates, states, keyboard, axe smoke. |
| 11 | Container delivery | Pass: images built, non-root, TLS/internal API, tag rollback and readiness. |
| 12 | Quality gates | Pass locally and remotely: `make check`, E2E, delivery smoke, audits, scans, SBOMs, OpenAPI/client, Compose config, and GitHub Actions run `40410652469`. |
| 13 | Scope check | Pass: no Phase 1 domain models or routes; only the Phase 0 defence-call container exists. |

**Verification**

| Check | Result |
|---|---|
| `make check` | Passed: Ruff, Ruff format (91 files), mypy (78 files), **78 backend tests**, ESLint, TypeScript, OpenAPI drift, generated-client drift, **29 frontend tests**, and Vite build. |
| Foundation E2E | Passed on a fresh stack after the heartbeat fix: bootstrap, MFA, provisioning, CSRF/origin/role denial, all foundation records, audit evidence, Mailpit delivery, dedupe replay. |
| Delivery smoke | Passed: TLS/headers, non-root, internal API, live worker/backup heartbeat ages, verified backup, clean-volume restore, schema/data/audit/file marker. |
| Destructive restore | Passed: backup copied off-volume, live volumes removed with `down -v`, restore into new `app-data`/`file-data`, stack started, schema `0006_outbox_request_id`, 2 years, 4 degrees, 5 areas, 3 teachers, 3 students, 2 external persons, 27 audit events, `wp9-evidence` marker. |
| Image rollback | Previous tag selected and health verified; current `local` tag restored and health verified. |
| Migration/seed | `alembic current` reports `0006_outbox_request_id (head)`; rerun seed creates zero duplicates. |
| Dependency audits | `pip-audit --skip-editable`: clean. Full `npm audit --audit-level=high`: 0 vulnerabilities. |
| Secret scan | Gitleaks: no leaks after the reviewed synthetic-test allowlist. |
| Container scan | Trivy fixable HIGH/CRITICAL: 0 on API, worker, web. Full scan: 44 HIGH, 0 CRITICAL unfixed Debian base findings, explicitly accepted in the security baseline. |
| SBOMs | CycloneDX 1.7 for API/worker/web: 123/123/73 components; uploaded by the successful CI run. |
| Remote CI | GitHub Actions run [`40410652469`](https://github.com/sebasvila/tfemngr/actions/runs/40410652469): Backend, Frontend, Secret scan, and Containers all passed on commit `1507802`. |
| Architecture HTML | `tools/architecture-html/build.sh --check` passes; PDF untouched. |

**Notes**

1. **Heartbeat defect.** The destructive drill exposed that `TFEM_RUNTIME_DIR` was documented but ignored by the settings field name. The worker had been logging heartbeat errors to `/tmp/tfemngr`; after the fix, both worker and backup heartbeats are live under `/run/tfemngr` and the delivery smoke rejects stale values.
2. **CI green.** The GitHub Actions workflow passed all four jobs on run `40410652469`. The initial run exposed an invalid Trivy action tag and a logout-state race; both were fixed before the green run.
3. **Sign-off.** Technical acceptance is complete. The product-owner and independent-reviewer signatures remain open governance items; the acceptance record leaves them explicitly blank rather than claiming a human signature.
4. **Cleanup.** The Compose stack and volumes are removed after acceptance; locally built images and ignored scan artifacts remain.
5. **Phase 1.** Phase 1 can start against the handoff note while the governance signatures are collected. It should not rework the Phase 0 contracts.

</div>

## 7. Milestones and sequencing

| Milestone | Work packages | Exit condition | Indicative duration |
|---|---|---|---|
| M0.1 Walking skeleton | WP0, WP1, WP2 | Fresh checkout starts API, worker, SPA, and an empty database migration. | 1–2 weeks |
| M0.2 Identity baseline | WP3 | Superuser login, MFA, sessions, roles, and authorization tests pass. | 1 week |
| M0.3 Foundation data | WP4, WP6 | Reference data, people, role-based shell, and bilingual UI work end to end. | 1–2 weeks |
| M0.4 Reliable side effects | WP5 | Audit, outbox, worker, retry, dead-letter, and test email are verified. | 1 week |
| M0.5 Operator-ready | WP7, WP8 | Container delivery, TLS, health, backup/restore, security checklist, and CI gates pass. | 2 weeks |
| M0.6 Accepted | WP9 | <mark class="revision">Technical acceptance and handoff complete; owner signature follows</mark> | 2–3 days |

The milestones overlap where dependencies allow. The sum of package estimates is not a calendar commitment; it is a basis for replanning once the team and external dependencies are known.

## 8. Acceptance scenarios

These scenarios are the review script for Phase 0.

1. **Clean bootstrap.** From a fresh checkout and empty volumes, follow the README, build the container images, start the Compose stack, run migrations, and reach a healthy readiness state.
2. **Superuser bootstrap.** Create the first superuser through the documented one-time command, log in, enrol TOTP, and change the initial password.
3. **Session and CSRF.** Log in, verify the session cookie flags, submit a state-changing request without a CSRF token and receive a rejection, then retry with a valid token.
4. **Role enforcement.** Log in as each seeded role and verify that the permitted screens work and the forbidden endpoints return `403`. Confirm that the last superuser cannot be deactivated.
5. **Reference data.** Create an academic year, term, degree for each level, knowledge area, and defence call; edit one record; disable another; verify validation errors for duplicates and invalid dates.
6. **People.** Create a teacher, a student, and an external person; assign a staff role; verify that the external person has no login and that personal data is shown only to permitted roles.
7. **Audit.** Perform a reference-data change and a role change; confirm append-only audit entries with actor, time, entity, before/after values, and request ID.
8. **Outbox and email.** Trigger the test notification, observe the outbox event and worker delivery in Mailpit, replay the event, and confirm that no duplicate message is sent; force a failure and inspect the dead-letter reason.
9. **Backup and restore.** Take a containerized backup, destroy the development volumes, restore into a clean environment, and verify the schema, reference data, people, and audit history.
10. **Bilingual shell.** Switch between Catalan and English; verify navigation, forms, validation messages, dates, and empty states. Run the accessibility smoke test.
11. **Container delivery.** Build images from a clean checkout, deploy on a host with only Docker Engine and Compose, verify that no host application runtime is used, and roll back to the previous image tag.
12. **Quality gates.** Run the CI pipeline and the local checks; confirm lint, types, tests, migration, frontend build, OpenAPI diff, dependency scan, image build, and image scan all pass.
13. **Scope check.** Confirm that no Phase 1 domain feature has been implemented and that all deferred items are recorded.

## 9. Decisions needed before implementation

| ID | Decision | Proposed default | Needed before |
|---|---|---|---|
| D01 | Deployment model | Docker Compose containers on one Linux host; systemd only supervises Docker. No native application delivery. | WP7 |
| D02 | Host, domain, and TLS | A staging host under the school domain with automated TLS in the containerized reverse proxy. | WP7 |
| D03 | Email transport | Mailpit container locally; Google Education SMTP in staging/production with a dedicated sender. | WP5 |
| D04 | Backup destination and retention | Containerized backup sidecar or one-off container; encrypted off-host copies; daily database snapshot; restore tested before acceptance. | WP7 |
| D05 | Superuser bootstrap | One-time CLI command; no default password in source or fixtures. | WP3 |
| D06 | UI component baseline | Small accessible component set; no custom design system in Phase 0. | WP6 |
| D07 | MFA scope | TOTP required for superusers; recommended for clerk administrators and vice-deans. | WP3 |
| D08 | Seed data | Synthetic demo data only; no production personal data. | WP4 |
| D09 | Role ownership | Superuser manages staff roles; degree-coordinator scopes arrive with the relevant module. | WP3 |
| D10 | CI and repository hosting | Existing organisational Git/CI service with branch protection and dependency scanning. | WP0 |
| D11 | Data protection review | Confirm that Phase 0 staging contains synthetic data only and document the boundary. | WP4 |
| D12 | Operational ownership | Named operator for deployment, backups, and restore drills during Phase 0. | WP7 |
| D13 | Image registry and tags | Organisational registry with immutable commit tags and retention for rollback. | WP7 |

## 10. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Scope creep into Phase 1 | Foundation work stalls and the skeleton becomes a partial product. | Enforce the out-of-scope list; reject domain features in Phase 0 reviews. |
| Authentication or session defects | Unauthorized access to foundation data. | Framework primitives, Argon2id, secure cookies, CSRF tests, rate limits, MFA, authorization matrix, security review. |
| SQLite lock contention | Intermittent write failures during tests or deployment. | WAL, `busy_timeout`, short transactions, one API process and one worker, `BEGIN IMMEDIATE`, concurrency smoke test, documented PostgreSQL path. |
| Outbox duplicates or lost events | Duplicate emails or missing notifications. | Transactional outbox, dedupe keys, idempotent handlers, retry/backoff, dead-letter view, replay tests. |
| SMTP credentials or deliverability failure | Test email path cannot be validated. | Mailpit container, dedicated Google sender, SPF/DKIM/DMARC check, credentials from the secret store, fallback adapter. |
| Backup exists but restore fails | False confidence in recoverability. | Restore drill is a hard acceptance criterion; checksum verification and runbook. |
| “Works locally” deployment drift | The skeleton cannot be operated. | Build once and promote the same images from development to staging and production; Compose parity; readiness checks; deploy from a clean Docker host before acceptance. |
| Container image supply chain or drift | Vulnerable or non-reproducible delivery. | Pinned base images, minimal runtime images, non-root users, image scanning, SBOM, immutable tags, and a tested rollback path. |
| Frontend overbuild | Time spent on screens that later modules replace. | Shell and foundation admin only; no thesis workflow UI. |
| Real personal data in development | Privacy and retention exposure. | Synthetic seed only; data-protection decision D11; no production imports. |
| Key-person dependency | Operations knowledge stays with one person. | Runbook, second-operator restore drill, documented decisions, handoff note. |

## 11. Quality and security baseline

### 11.1 CI gates

- Backend: lint, formatting check, type check, unit tests, integration tests, API tests, migration test.
- Frontend: lint, type check, unit tests, production build.
- End-to-end: login, foundation data creation, audit, and test email smoke.
- Contract: OpenAPI diff and generated-client freshness.
- Containers: image build, image scan, SBOM generation, and a Compose smoke test.
- Security: dependency scan and secret scan; fail on unresolved high or critical findings.
- Documentation: architecture HTML freshness check when the architecture changes.

### 11.2 Test coverage

- Authentication and session lifecycle, including expiry, revocation, and CSRF rejection.
- Authorization matrix for every Phase 0 role and foundation endpoint.
- Reference-data validation, uniqueness, optimistic concurrency, and audit.
- Outbox rollback, duplicate delivery, retry, and dead-letter handling.
- Migration from empty and seed idempotency.
- Backup and restore verification.
- Clean-host Compose deployment, image rollback, and container health checks.
- Frontend role rendering, form errors, locale switching, and accessibility smoke.
- A small SQLite concurrency smoke test; this is a baseline check, not a capacity test.

### 11.3 Security controls

- TLS at the reverse proxy; HSTS and standard security headers.
- Restricted CORS to the SPA origin.
- HttpOnly, Secure, SameSite session cookies; server-side revocation; CSRF tokens for mutations.
- Argon2id passwords, policy checks, rate limiting, lockout, and TOTP for superusers.
- Secrets from environment or a secret manager; no secrets in the repository or container images.
- Non-root containers, pinned base images, minimal runtime images, internal networks, and a read-only root filesystem where practical.
- ORM parameters only; no dynamic SQL.
- Append-only audit for foundation changes and sensitive administrative actions.
- Least-privilege role assignments and tested authorization policies.

## 12. Operational readiness

Before Phase 0 acceptance, the operator must be able to:

- start and stop the Compose stack;
- pull, promote, and roll back image tags;
- run migrations in a one-off container and confirm the schema version;
- bootstrap the superuser;
- inspect container logs and health/readiness;
- take a containerized backup and restore it into a clean environment;
- rotate the SMTP credential;
- identify and handle a stuck worker or dead-letter message;
- confirm that no debug mode, default password, development secret, or host application runtime is active.

The runbook should be short enough to follow under pressure and explicit about what is not yet automated.

## 13. Phase 1 handoff

Phase 1 can start when the Phase 0 exit criteria are met. It can rely on:

- the modular monolith layout and dependency rules;
- the authentication, session, role, and superuser baseline;
- academic reference data and people records;
- audit and outbox services with tested dispatch;
- the bilingual UI shell and generated API client;
- the versioned container images and Docker Compose delivery procedure;
- the backup, restore, image rollback, and operational runbook;
- the CI and security gates.

Phase 1 must still add its own domain policies, tables, migrations, tests, and screens. It should not need to rebuild the foundation or change the Phase 0 permission model by default.

Deferred items are expected: bulk registrar CSV, committee and scheduling engines, upload storage, evaluation and result workflows, public projections, retention, and the full notification catalogue.

## Appendix A — Phase 0 checklist

<div class="revision">

- [x] Workstation prerequisites verified, installed where needed, and documented.
- [x] Node LTS installed locally, pinned in the project, and not sourced from the Debian `nodejs` package.
- [x] Repository layout and local development commands documented.
- [x] CI pipeline green for backend, frontend, migrations, and contract checks. GitHub Actions run `40410652469` passed all jobs; local checks also pass.
- [x] API, worker, and SPA run together.
- [x] Health and readiness endpoints work.
- [x] Initial Alembic migration applies to an empty database.
- [x] Seed script is idempotent and synthetic.
- [x] Superuser bootstrap works without a default password.
- [x] Login, logout, session revocation, and CSRF protection work.
- [x] Superuser MFA works.
- [x] All Phase 0 roles are available and tested. The catalogue is code-defined; Phase 0 intentionally has no role database seed.
- [x] Authorization matrix tests pass.
- [x] Academic reference data can be maintained.
- [x] Student, teacher, and external-person records can be maintained.
- [x] Staff accounts and role assignments can be managed.
- [x] Audit entries are append-only and complete.
- [x] Outbox events are transactional and deduplicated.
- [x] Worker retries and dead-letter handling are visible.
- [x] Test email reaches Mailpit and the Google test path is configured. Live Google delivery was not attempted without school credentials.
- [x] Catalan and English UI strings are complete for Phase 0.
- [x] Accessibility smoke test passes. This is an automated axe baseline, not a full manual WCAG audit.
- [x] Container images build reproducibly, run as non-root, and pass image scanning. The pinned build path and image metadata were verified; no bit-for-bit differential build was run.
- [x] Docker Compose stack starts on a clean host with only Docker Engine and Compose.
- [x] No host Python, Node, Caddy, Nginx, Mailpit, or native application runtime is required for delivery. Host Python is used only by reviewer/test scripts.
- [x] Deployment, TLS, and security headers are verified.
- [x] Backup and restore drill succeeds using containerized commands.
- [x] Image promotion and rollback are documented and tested.
- [x] Runbook is complete.
- [x] Acceptance scenarios pass on a clean environment.
- [x] Phase 1 handoff note is written.

</div>

## Appendix B — Traceability to architecture

| Phase 0 work | Architecture anchor |
|---|---|
| WP0 Project setup and CI | A1, A2; §6.4 reference layout; §14.1 container delivery; §15.3 CI gates |
| WP1 Walking skeleton | A1, A2; §6.1 layers; §11.1 API design |
| WP2 Persistence and migrations | A3, A6, A10; §5.3 SQLite rules; §12.1 database conventions |
| WP3 Identity, sessions, roles | A8, A18; §11.3 authentication and authorization |
| WP4 Reference data and people | §2.3 assumptions; §7.1 core entities; §12.1 data conventions |
| WP5 Audit, outbox, worker, email | A4, A11; §10.2 email; §12.5 backup and recovery |
| WP6 UI shell and i18n | §11.2 frontend architecture |
| WP7 Container delivery, backup, observability | §12.5 backup; §14.1 container deployment; §14.2 observability |
| WP8 Security and quality | §13 security and privacy; §15 testing and quality |
| WP9 Acceptance and handover | §16 delivery roadmap; §17 risks |

## Appendix C — Deliberately deferred

The following are not Phase 0 deliverables and should not be used to expand the phase:

- topic catalogue, requests, agreements, and inscription;
- thesis and attempt lifecycles;
- committees, replacements, rooms, slots, and OR-Tools scheduling;
- manuscript and auxiliary-file uploads;
- plagiarism and format checks;
- advisor and committee evaluation;
- results, `NP`, honors, and grade transfer;
- confidentiality and public release;
- registrar console and CSV exchange;
- public directory, KPIs, and teacher statistics;
- retention and expunge;
- appeals and corrections;
- direct external-system integrations;
- object storage;
- multi-tenancy.

These belong to later roadmap phases and should be planned against the stable Phase 0 foundation.
