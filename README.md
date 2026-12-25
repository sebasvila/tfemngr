# OficinaTFE

Degree and master thesis management system. This repository contains the **Phase 0 foundation, Phase 1 topics and theses, Phase 2 eligibility, enrolment, committees, and scheduling, and Phase 3 submission, approver review, and term-enrolment lifecycle**: a versioned FastAPI API, a persistent SQLite baseline with Alembic migrations, local identity with server-side sessions and MFA, academic reference data, first-class single and double degrees, topic lifecycle and confidentiality, student requests, thesis acceptance, registrar-confirmed inscription, eligibility and confirmed enrolment attempts, committee assignment and replacement, rooms/slots/blackouts, CP-SAT scheduling and defence appointments, term-enrolment lifecycle, immutable submissions and file storage, checks/evaluation schemes and approvals, dossier access and reminders, teacher duty agenda and authenticated iCalendar export, a transactional outbox with a background email worker, a bilingual role-aware React application, a TLS reverse proxy, verified backups, operational metrics, security and quality gates, container images, a Compose stack, and tested acceptance/demo paths. The current schema head is `0047_defence_calendar_agenda`; Phase 3 is accepted (2026-12-25), with evidence in [docs/delivery/phase-3/acceptance.md](docs/delivery/phase-3/acceptance.md).

Defence acts, evaluation, results, honors, public directory, retention, and direct registrar integration remain later phases. Phase records are in [docs/delivery/](docs/delivery/README.md); the architecture is in [docs/architecture.md](docs/architecture.md).

## What is implemented

- FastAPI application with `/api/v1` routing, liveness/readiness probes, request-ID middleware, and RFC 9457 problem responses.
- OpenAPI 3.1 contract generated from the application, with a typed SPA client generated from that contract.
- React 19 shell with routing, layout, error boundary, loading/error states, and a system health/version view.
- SQLAlchemy 2.x sessions with explicit read/write transaction boundaries, SQLite WAL and pragma configuration, and `BEGIN IMMEDIATE` write transactions.
- UUIDv7 identifiers, UTC timestamps, and optimistic-concurrency `version` columns.
- Shared canonical people, corporate user-ID login (email is not the login key), Argon2id password hashing, a 12–128 character password policy, login throttling, and per-account lockout shared by password and MFA failures.
- Single-use activation and password-reset tokens stored only as SHA-256 digests.
- Server-side sessions with HttpOnly session cookies, readable CSRF cookies, double-submit protection, idle/absolute expiry, logout, and revocation on password reset, password change, account disablement, and MFA reset.
- One-time superuser bootstrap, forced temporary-password change, mandatory TOTP for superusers and clerk administrators, per-account MFA for eligible Staff and Teacher accounts, and a person-centric directory with automatic first-login accounts. Student-only accounts are outside MFA.
- Code-defined role catalogue and permission matrix; school-wide vice-dean and degree-scoped coordinator assignments; delegated account administration; last-active-superuser protection.
- Person-centric directory, self-service first-login and password-reset links, account enablement, password changes, MFA setup/verification, and role administration.
- Append-only audit events for identity, role, reference-data, people, and outbox actions, with database triggers that reject updates and deletes on `audit_event`.
- Transactional outbox events written in the same transaction as domain changes, with a unique dedupe key, claim leases, exponential retry, completion records, and a dead-letter view.
- Containerized Mailpit email delivery for development and a Google Education SMTP adapter selected by configuration. Test messages are rendered from a versioned Catalan/English template.
- Background worker that validates the schema, claims outbox events, sends email outside database transactions, records attempts, and exposes a heartbeat and graceful shutdown.
- Outbox administration screen with queue filters, visible dead-letter reasons, manual retry, and a bilingual test-email form.
- Role-specific home pages and navigation for students, teachers, clerks, coordinators, vice-deans, and superusers, with explicit loading, empty, forbidden, and not-found states.
- Catalan and English translation resources covering all Phase 0 screens, a header locale switcher, account-level locale persistence, and UTC-to-school-timezone date formatting.
- Keyboard-navigation coverage for sign-in and foundation administration, visible focus treatment, labelled controls, a skip link, and an axe accessibility smoke test.
- Academic reference data for academic years, terms, degrees, knowledge areas, defence calls, rooms, call-scoped slot patterns/generated slots, room blackouts, and per-call scheduling parameters, with validated date windows, disable flows, optimistic concurrency, and audit events.
- Phase 1 topics and theses: topic lifecycle, confidentiality, requests, agreements, immutable primary-degree/supervisor snapshots, registrar tasks/events, degree-disable cancellation, and topic-inactivity policy.
- Phase 2 eligibility and enrolment: standing official eligibility decisions, candidate runs, versioned eligibility/enrolment CSV imports, Registrar actions and singular corrections, term calendar, confirmed `ThesisAttempt` rows, cancellation and privileged re-enrolment, and `ThesisTermOutcome`.
- Phase 2 committees and replacements: teacher availability exclusions, call-scoped and single-attempt committee runs, deterministic planning with frozen service/availability snapshots and rule traces, self-scoped issues, pre/post-scheduling replacements, and diagnostics tasks.
- Phase 2 scheduling: OR-Tools CP-SAT worker planning, provisional and firm appointments, confirmation, moves, reschedules, cancellation, resource locks, stale-snapshot validation, target slots, and diagnostics.
- Phase 2 role surfaces: committee/scheduling consoles, review and replacement queues, teacher/student defence self-service, TFE overview, committee-defence overview and history, and bilingual Catalan/English copy.
- P2.9 human fixture tool and realistic 320-thesis/224-peak volume profile with verification, diagnostics, and an isolated volume stack.
- Phase 3 term enrolment and attempts: `TermEnrolment` aggregate with call-level attempts and corrections, submission deadline worker and additional-call handoff, appointment/committee reconciliation, transactional notifications, and idempotent reminders.
- Phase 3 submissions and review: immutable manuscript/auxiliary versions in content-addressed storage, authorized logged downloads, display filenames, checks, versioned evaluation schemes/rubrics, advisor evaluation, private notice, normal approval, and `VICEDEAN` exceptional approval.
- Phase 3 dossier and oversight: current-committee dossier access with grants/history, `VICEDEAN` and degree-coordinator approved-dossier oversight, append-only access log, co-advisor read-only access, and dossier credits metadata.
- Phase 3 teacher and quality surfaces: two-tab teacher defence page with confirmed **Agenda** and authenticated `.ics` export plus **Committee participation**, shared iconography and text-length categories, P2.9/volume extensions, and expanded browser/visual coverage.
- Student, teacher, and external-person records; teachers carry full-time status, knowledge areas, and degrees taught, while students carry their degree and registrar identifiers. External advisors never receive an account.
- Reference-data and people administration screens with list, create, edit, enable/disable, search, and pagination flows.
- Alembic migrations, idempotent synthetic seed, migration tests, rollback tests, and concurrency tests.
- Multi-stage Dockerfiles for the API, worker, and web container; all application containers run as non-root.
- Docker Compose delivery with an internal backend network, TLS edge, one-off migration/seed service, health checks, Mailpit development profile, persistent data/file/backup volumes, and verified daily backups.
- Operational health, Prometheus metrics for database/schema/outbox/disk/heartbeats, structured JSON logs with request/actor correlation, and a backup sidecar.
- An operations runbook covering deployment, TLS, backup/restore, image updates and rollback, secret rotation, and failure response.
- A security baseline with a full role/endpoint authorization matrix, cookie/CSRF/CORS/header checks, a 1-writer/8-reader SQLite concurrency drill, an explicit accepted-finding register, and a committed end-to-end foundation smoke test.
- CI gates for dependency audits, Gitleaks, Trivy, CycloneDX SBOM generation, OpenAPI/client drift, and the Compose end-to-end flow.
- GitHub Actions CI for tests, OpenAPI drift, generated-client drift, Compose smoke, secret scanning, dependency scanning, and image scanning.

## Prerequisites

| Component | Verified on 2026-10-26 | Notes |
|---|---|---|
| Debian | 13 (trixie) | Host bootstrap: `tools/dev/bootstrap-debian.sh`. |
| Python | 3.13.5 | Python 3.12+ is supported. |
| uv | 0.13.5 | Installed under `~/.local/bin` by the bootstrap; the Makefile uses it when available. |
| Docker Engine | 26.1.5 | Installed from Debian packages. |
| Docker Compose | 2.26.1 | `docker compose` and `docker-compose` are available. |
| Node.js | 24.22.1 local | Installed under `~/.local/share/node`; the system Node 20 is not used. |
| npm | 11.19.1 | Bundled with the local Node 24. |
| Make | 4.4.1 | Used for the documented shortcuts. |

The host needs Docker Engine and Compose for delivery. Python and Node are needed for local development only; the delivered images contain their own runtimes. Nginx, Mailpit, OpenSSL, and SQLite tooling are container/one-off-container concerns.

### Debian host bootstrap

On Debian 13 (trixie), install the host packages and local runtimes with:

```bash
tools/dev/bootstrap-debian.sh
```

Use `--with-project` to also run `make install` and `make frontend-install`. Use `--check` to audit an existing machine without changing it. The script installs Debian packages with apt, installs Node.js 24.22.1 and uv 0.13.5 under `~/.local`, and adds your user to the `docker` group. Log out and back in after the first run so Docker permissions apply.

Run it as a normal user with sudo access, not with `sudo`. The script is intentionally pinned to Debian 13 and refuses other distributions. The fuller host-tool and reset notes are in [development tooling](tools/dev/README.md).

Node is pinned in `.nvmrc` and by `engines` in `frontend/package.json`. The local installation is not a Debian package:

```bash
node --version   # v24.22.1
npm --version    # 11.19.1
```

If Docker commands fail with a permission error, refresh the group membership:

```bash
newgrp docker
# or log out and back in
```

## Local development

Create the Python environment, install backend dependencies, and install the frontend lockfile:

```bash
make install
make frontend-install
```

Apply the database migration and synthetic seed before starting the API:

```bash
make migrate
make seed
```

The seed is idempotent. It creates the foundation settings plus the 2026–2027 academic year, two terms, undergraduate and master degrees, three knowledge areas, an ordinary defence call, two teachers, two students, and one external advisor. People records are created without accounts so account creation and role assignment remain explicit in the administration screens.

Create the one-time superuser after the schema is current:

```bash
# Prompts for the password; set TFEM_BOOTSTRAP_PASSWORD for automation.
make bootstrap EMAIL=admin@example.com NAME="System administrator"  # derives login ID admin
```

The bootstrap command refuses to run when a superuser already exists. The
first sign-in forces a password change and then TOTP enrolment. The TOTP secret
is shown once during setup and is encrypted at rest with a key derived from
`TFEM_SECRET_KEY`.

The application refuses to start when the database is not at the packaged Alembic head. This is intentional: migrations are an explicit deployment step, not an implicit side effect of application startup.

Run the API:

```bash
make backend-run
```

In another terminal, run the worker. It needs a reachable SMTP endpoint; for local development use the Compose Mailpit service described below, or point `TFEM_SMTP_HOST` at another sink:

```bash
make worker-run
```

In a third terminal, start the frontend:

```bash
make frontend-dev
```

Open <http://localhost:5173>. Vite proxies `/api` and `/health` to the API on port 8000. The public landing is anonymous and does not request runtime metadata; superusers see the system status inside the authenticated shell.

Copy the environment template if you need local overrides:

```bash
cp .env.example .env
```

The development secret in `.env.example` is a placeholder. Do not use it outside local development.

## Database and API conventions

- [Documentation index](docs/README.md): organization, starting points, status labels, and generated-file guidance.
- [Database conventions](docs/guides/database-conventions.md): SQLite pragmas, transaction boundaries, UUIDv7, UTC timestamps, versioning, migrations, and seed rules.
- [API conventions](docs/guides/api-conventions.md): versioning, request IDs, RFC 9457 problem details, error codes, OpenAPI artifacts, and client generation.
- [Operations runbook](docs/operations/runbook.md): container delivery, TLS, health, metrics, backup/restore, updates, rollback, and secret rotation.
- [Security baseline](docs/guides/security-baseline.md): threat review, authorization matrix, control tests, scan results, accepted findings, and SQLite baseline.
- [CI policy](docs/guides/ci-policy.md): fast-lane and integration-lane rules, image reuse, caching, documentation-only skips, and local verification expectations.
- [Notification policy](docs/guides/notification-policy.md): actor-silent workflow email, recipient rules, consolidation, and the event matrix.
- [Terminology](docs/guides/terminology.md): central English/Catalan register for identity, academic structure, topics and theses, committees, scheduling, evaluation, and UI labels.
- [Phase 0 acceptance](docs/delivery/phase-0/acceptance.md): clean-environment scenario results, quality gates, waivers, and sign-off status.
- [Reviewer demo script](docs/operations/demo-script.md): reproducible start, E2E, delivery, restore, and rollback walkthrough.
- [Phase 1 handoff](docs/delivery/phase-1/handoff.md): stable contracts, deferred scope, and recommended next steps.
- [Phase 2 plan](docs/delivery/phase-2/plan.md), [acceptance record](docs/delivery/phase-2/acceptance.md), and [handoff](docs/delivery/phase-2/handoff.md): implementation evidence, verification, deferred Q-012/Q-013 items, and Phase 3 starting points.
- [Phase 3 plan](docs/delivery/phase-3/plan.md), [acceptance record](docs/delivery/phase-3/acceptance.md), and [handoff](docs/delivery/phase-3/handoff.md): submission, approver review, term-enrolment lifecycle, Amendments 001–003, resolved bugs, final verification, and Phase 4 starting points.
- [Authorization model](docs/guides/authorization-model.md): current roles, permissions, object access, and Phase 2/Phase 3 management and submission/dossier surfaces.
- [Delivery documents](docs/delivery/README.md): phase, plan-amendment, iteration, and pending-record conventions.
- [Phase 1 plan amendment 001 — identity model](docs/delivery/phase-1/plan-amend-001-identity.md): implemented account, login, registrar-ID, and scoped-role changes required by the revised requirements.
- [User management model](docs/product/history/user-management-model.md): earlier person-centric directory model, retained for history.
- [Phase 1 plan amendment 002 — four-profile user model](docs/delivery/phase-1/plan-amend-002-user-model.md): explicit Staff/Teacher/Student/External profiles, computed baseline roles, profile lifecycle, and the `0011_user_profiles` through `0014_discard_disabled_profile_roles` implementation.
- [Frontend style guide](docs/guides/frontend-style-guide.md): accepted OficinaTFE visual direction, tokens, responsive rules, and shared component directives; includes the [visual reference](docs/design/frontend-style-reference.html).
- [Markdown to PDF](tools/docs/README.md): on-demand readable PDF rendering with Pandoc and Chromium.
- [Development tooling](tools/dev/README.md): Debian host bootstrap and guarded data-reset targets.
- [Architecture proposal](docs/architecture.md): system-level decisions and module boundaries.

Useful commands:

```bash
make migrate                              # alembic upgrade head
make seed                                 # idempotent synthetic seed
make openapi                              # regenerate docs/openapi.json and frontend/src/api/schema.d.ts
make api-check                            # fail when generated artifacts are stale
make dev-accounts                         # list local accounts and known synthetic passwords
make human-verify-up                      # fresh isolated HV stack for the human verification plan
make human-verify-continue                # resume the existing HV stack without reset
make human-verify-accounts                # print fixture accounts and MFA secrets
make human-verify-reset                   # explicit clean-start alias
make human-verify-down                    # stop the HV stack, keeping its volumes
make volume-up                            # fresh isolated realistic-volume stack (320 theses)
make volume-verify                        # run the 92 volume invariant checks
make volume-baseline                      # record diagnostic API/browser baseline
make test-load                            # committee and scheduling peak-call load benchmarks
make visual                               # Playwright checks at 390 and 1440 px
.venv/bin/alembic -c alembic.ini current  # inspect the current revision
.venv/bin/alembic -c alembic.ini history  # inspect the migration chain
```

The human verification stack is described in
[docs/operations/workflow-human-verification-plan.md](docs/operations/workflow-human-verification-plan.md).
It runs in the separate `tfemngr-hv` Compose project on ports 8081/8444,
with Mailpit on 8026, is recreated from empty volumes by `human-verify-up`,
skips the normal development seed, and does not alter the normal development
volumes.

The current schema revision is `0047_defence_calendar_agenda`. It builds on the four-profile identity model, Phase 1 topics/theses, and Phase 2 availability/rooms, slots/blackouts, registrar tasks/imports, standing eligibility, attempts/outcomes, committees/replacements, scheduling/appointments, and topic-request access gate, and adds the Phase 3 term-enrolment lifecycle, submissions/files, checks/evaluations/approvals, dossier grants/access log, review text limits, shared text-length categories, and teacher agenda/calendar event state. The API and worker verify this head at startup. Defence acts, evaluation, results, honors, public directory, retention, and direct registrar integration remain later work.

## Container delivery

```bash
make docker-build
make up
```

Use `make dev-accounts` to inspect the local account inventory. It shows status, roles, relationship/profile, MFA state, last sign-in, and known synthetic development passwords. Custom passwords appear as `(set; unknown)`; password hashes are never printed. Accounts without a password use the first-login/forgot-password flow; local email is available at Mailpit.

Open <http://localhost:8080> or the self-signed development TLS endpoint at <https://localhost:8443>. The API is intentionally not published directly; Nginx at the `web` service proxies `/api` and `/health` over the internal backend network. The API documentation is restricted to an authenticated superuser at <http://localhost:8080/api/docs>.

Create the first superuser inside the Compose network after the migration service finishes:

```bash
docker compose -f deploy/compose.yaml run --rm \
  -e TFEM_BOOTSTRAP_PASSWORD='Change-Me-Initial-2026!' \
  api python -m backend.cli.bootstrap \
  --login-id admin --email admin@example.com \
  --first-name System --last-name Administrator
```

Replace the example password before running the command. The bootstrap is intentionally not part of `migrate`: it needs a human-chosen password and must remain an explicit operator step.

The Compose stack includes:

- `migrate`: a one-off service that applies Alembic migrations and the development seed before the API and worker start;
- `api` and `worker` on the internal backend network;
- `backup`: a sidecar that creates verified daily database and file-volume backups with retention;
- `tls-init`: generates a development certificate into the TLS volume when needed;
- `web`: an unprivileged Nginx edge with TLS, security headers, SPA assets, API/health proxying, and HTTP/HTTPS listeners;
- `mailpit`, the local SMTP sink and inbox, available only through the `dev` Compose profile.

The development stack (including Mailpit) is started with `make up`, which adds `--profile dev`. Production starts the same file without the profile and must set the Google SMTP configuration. See the [operations runbook](docs/operations/runbook.md) for the exact production command, TLS mounting, image rollback, and secret rotation.

Mailpit UI: <http://localhost:8025>. Queue a test message from the Outbox administration screen after signing in as a clerk administrator or superuser. The worker sends it through Mailpit outside the database transaction; the dead-letter view shows the failure reason and supports manual retry.

Backups run automatically in the `backup` sidecar. Create and verify one manually:

```bash
make backup
make backup-verify BACKUP=/backups/tfemngr-backup-...
```

The backup volume is `tfemngr_backup-data`. See the runbook for the verified clean-environment restore drill and in-place recovery procedure.

Stop the stack:

```bash
make down
```

## Checks

```bash
make lint          # Python and frontend lint
make typecheck     # mypy and TypeScript
make test          # backend tests with coverage, migrations, rollback, and concurrency
make schema-check  # verify migrations match the SQLAlchemy metadata
make api-check     # OpenAPI and generated-client freshness
make frontend-test # frontend component tests
make frontend-build
make e2e-smoke     # foundation E2E against a running stack with a bootstrapped admin
make delivery-smoke # TLS, non-root, metrics/heartbeats, backup, and restore checks
make security-scan # dependency/image scans and CycloneDX SBOM generation
make pdf DOC=docs/operations/runbook.md  # readable PDF in build/pdf/runbook.pdf
make architecture ARCHITECTURE_FORMAT=both # architecture HTML/PDF in build/
TFEM_ENVIRONMENT=development make dev-reset       # remove all dev data
TFEM_ENVIRONMENT=development make dev-reset-data  # keep backups and TLS
make check         # all local checks
```

## Configuration

Settings are read from environment variables with the `TFEM_` prefix. See `.env.example` for the current set. The main values are:

- `TFEM_ENVIRONMENT`
- `TFEM_DATABASE_URL`
- `TFEM_RUNTIME_DIR` (worker/backup heartbeat directory; `/run/tfemngr` in Compose)
- `TFEM_WEB_ORIGINS`
- `TFEM_SECRET_KEY` (at least 32 characters outside development; also derives the MFA encryption key)
- `TFEM_SESSION_COOKIE_NAME`, `TFEM_CSRF_COOKIE_NAME`, `TFEM_CSRF_HEADER_NAME`
- `TFEM_COOKIE_SECURE`, `TFEM_COOKIE_SAMESITE` (Secure defaults to true in staging and production)
- `TFEM_SESSION_TTL_MINUTES`, `TFEM_SESSION_IDLE_MINUTES`, `TFEM_SESSION_TOUCH_SECONDS`
- `TFEM_PASSWORD_MIN_LENGTH`, `TFEM_PASSWORD_MAX_LENGTH`
- `TFEM_LOGIN_RATE_LIMIT_ATTEMPTS`, `TFEM_LOGIN_RATE_LIMIT_WINDOW_SECONDS`
- `TFEM_LOGIN_MAX_FAILURES`, `TFEM_ACCOUNT_LOCKOUT_MINUTES`
- `TFEM_ACTIVATION_TOKEN_MINUTES`, `TFEM_PASSWORD_RESET_TOKEN_MINUTES`
- `TFEM_EMAIL_TRANSPORT` (`mailpit` for development and tests; `google` for Google Education SMTP; Mailpit is rejected in staging/production)
- `TFEM_SMTP_HOST`, `TFEM_SMTP_PORT`, `TFEM_SMTP_FROM`, `TFEM_SMTP_SECURITY`
- `TFEM_SMTP_USERNAME`, `TFEM_SMTP_PASSWORD` (required for the Google transport; read from the environment or secret store)
- `TFEM_SMTP_TIMEOUT_SECONDS`
- `TFEM_FILES_ROOT` (reserved file volume; `/files` in Compose)
- `TFEM_BACKUP_ROOT`, `TFEM_BACKUP_RETENTION`, `TFEM_BACKUP_INTERVAL_SECONDS`
- `TFEM_OUTBOX_POLL_INTERVAL_SECONDS`, `TFEM_WORKER_MAINTENANCE_INTERVAL_SECONDS`, `TFEM_OUTBOX_BATCH_SIZE`, `TFEM_OUTBOX_MAX_ATTEMPTS`
- `TFEM_OUTBOX_RETRY_BASE_SECONDS`, `TFEM_OUTBOX_RETRY_MAX_SECONDS`, `TFEM_OUTBOX_CLAIM_LEASE_SECONDS`
- `TFEM_SESSION_RETENTION_DAYS`, `TFEM_TOKEN_RETENTION_DAYS` (authentication retention; also runnable with `tfemngr-maintenance` or `make maintenance`)
- `TFEM_IMAGE_TAG` (Compose image release tag; default `local`)

The default local database URL is `sqlite:///./data/tfemngr.db`. The Compose stack uses `sqlite:////data/tfemngr.db` on the named volume.

The bootstrap command also reads `TFEM_BOOTSTRAP_PASSWORD` or prompts. That variable is not an application setting and should not be stored in `.env`.

Do not commit `.env`, real credentials, or production secrets. The Compose
setup uses container environment variables and a local development placeholder
only.

For staging or production, set `TFEM_ENVIRONMENT=production` (or `staging`), use a unique `TFEM_SECRET_KEY` of at least 32 characters, set `TFEM_COOKIE_SECURE=true`, restrict `TFEM_WEB_ORIGINS`, and use the Google SMTP transport. The delivered `web` service terminates TLS, but the development self-signed certificate must be replaced with a school certificate. Keep secrets in the environment or a secret store; never build them into images. The development Compose defaults are not a production deployment.

## Scope boundary

Phase 0 delivered the deployable foundation, security baseline, backup/restore path, and CI/container pipeline. Phase 1 delivered topics and theses through registrar-confirmed inscription; Phase 2 delivered eligibility, confirmed enrolment, committees, replacements, scheduling, and defence appointments through the worker; and Phase 3 delivered the term-enrolment lifecycle, immutable submissions and review/approval, dossier access and reminders, and the teacher duty agenda/iCalendar export. Phase 3 is accepted (2026-12-25) at schema head `0047_defence_calendar_agenda`; see the [Phase 3 acceptance record](docs/delivery/phase-3/acceptance.md) and [handoff](docs/delivery/phase-3/handoff.md) for the Phase 4 starting points and deferred scope. The architecture HTML is generated from `docs/architecture.md`; the PDF is not rebuilt automatically.
