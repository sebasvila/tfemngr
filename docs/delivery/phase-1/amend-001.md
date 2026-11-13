# Amendment 001: Global improvement of backend implementation

- **Phase:** 1
- **Type:** Amendment
- **Status:** Implemented
- **Opened:** 2026-11-11
- **Applied:** 2026-11-12
- **Commits:** see the implementation records below

<mark class="revision">New document:</mark> This amendment records the backend improvement plan and its implementation records.

I interpret “without modifying api” as preserving the HTTP contract:
no changes to endpoint paths, methods, request/response schemas,
status codes, or permissions. Nothing below requires changing
`backend/api/v1/*` route signatures.

## Highest-impact opportunities

| Priority | Area | Improvement | Effort |
|---|---|---|---|
| P0 | Auth | Stop authenticated reads from taking SQLite’s single-writer lock | M |
| P0 | Worker | Decouple expiry maintenance from the 2-second outbox poll | M |
| P1 | Read models | Remove per-row query fan-out in topic and thesis lists | L |
| P1 | Worker | Isolate maintenance failures from outbox delivery | S |
| P1 | Security | Enforce access expiry before the worker catches up | S |
| P2 | Audit/security | Trust the reverse proxy correctly for client IPs | S |
| P2 | Operations | Add session/token/outbox retention and backup hardening | M |
| P2 | Maintainability | Split oversized services and remove module cycles | M/L |
| P3 | Verification | Add coverage, query-count, PostgreSQL and schema-drift gates | M |

## 1. Authenticated reads currently take the write lock — P0

`AuthService.authenticate` opens `database.write_session()` for every
authenticated request (`backend/modules/identity/service.py:442`). For
SQLite, that engine issues `BEGIN IMMEDIATE`
(`backend/platform/db.py:64-71`), so even a simple `GET
/api/v1/topics` takes the single writer lock while it loads:

- the session,
- the user,
- active profiles,
- roles,
- scopes,
- student degree.

The route then opens a separate read session. This means read traffic
and write traffic are unnecessarily serialized through the same
writer.

There is a second cost: `roles_for_user` and `scopes_for_user` each
call `profile_statuses_for_users`, so the profile query is duplicated
(`backend/modules/identity/repository.py:113-145`, `175-214`). A
request can execute several queries before the route handler starts.

**Recommended internal change:** resolve the actor with
`read_session`, then touch `last_seen_at` in a short, separate write
only when the session is actually stale. Use a single `UPDATE
... WHERE revoked_at IS NULL` rather than loading and flushing the ORM
object. Revoke expired sessions in a cleanup job instead of doing it
inline on every read. Combine role and scope loading into one
repository call. Also move Argon2 verification/hashing outside the
write transaction in login and password change; CPU-heavy hashing
currently holds the write lock.

This should preserve API behavior while removing the largest source of
read/write contention.

### Implementation record — item 1

Implemented on 12 Nov 2026 in commit `ee246ff`:

- `AuthService.authenticate` now loads the session, user, active-profile check and effective access through `read_session`, so normal authenticated reads no longer issue `BEGIN IMMEDIATE`.
- Added `access_for_user` / `access_for_users` in the identity repository. They return roles and degree scopes from one profile-status query and one role-assignment/scope join, replacing the duplicate profile query in the authentication path.
- `last_seen_at` is now updated by a separate short `UPDATE auth_session ... WHERE revoked_at IS NULL` only when the configured touch interval has elapsed. The update is best-effort: a failed touch is logged and does not fail the request.
- Expired or invalid sessions are still denied, and their revocation remains a short best-effort write on the failing request. Bulk session cleanup remains part of item 7.
- Added identity tests showing that a fresh authenticated read opens no write session and a stale read performs exactly one touch update.
- Password-hash work inside login and password change remains unchanged; moving Argon2 outside those write transactions is a separate follow-up because it changes login transaction boundaries.

Verification: `pytest` passes with 141 backend tests; `ruff`, `mypy` and `make check` pass. `make check` also reports 220 frontend tests across 42 files.

## 2. Worker maintenance runs every two seconds — P0

The worker loop runs `process_once()` every
`outbox_poll_interval_seconds`, default 2 seconds
(`worker/main.py:90-110`, `backend/config.py:70`). Each iteration
performs:

1. `disable_expired_accounts` in a write transaction.
2. `expire_inactive_topics` in a write transaction.
3. `OutboxDispatcher._claim` in a write transaction, even when there
   is nothing to claim.

`expire_inactive_topics` loads every open topic and then runs a
pending-request count and a completed-term count per topic
(`backend/modules/topics/inactivity.py:49-80`). At a few hundred
active topics, that is an expensive query loop and a long-held write
transaction every two seconds.

**Recommended internal change:**

- Run maintenance on its own cadence, for example every 60–300
  seconds, independent from the outbox poll.
- Do a read-only preflight before opening the outbox claim transaction
  when no event is due.
- Make inactivity detection set-based: one query for candidate topics
  using `NOT EXISTS` for pending requests and a correlated
  completed-term count, then a write transaction only for the affected
  rows.
- Chunk expired-account processing if the table grows.
- Add duration metrics for each worker task.

This will reduce idle write-lock churn and make the outbox more
responsive.

### Implementation record — item 2

Implemented on 12 Nov 2026 in commit `3934e3b`:

- Added `TFEM_WORKER_MAINTENANCE_INTERVAL_SECONDS` (`worker_maintenance_interval_seconds`, default 300 seconds). Account and topic expiry now run on this cadence instead of every outbox poll.
- Added a read-only `_has_due_event` preflight to the outbox dispatcher. An idle poll now returns before opening the `BEGIN IMMEDIATE` claim transaction.
- Replaced the per-topic inactivity loop with one candidate query using `NOT EXISTS` for pending requests and a correlated completed-term count. Only the resulting topics are updated.
- Added file-backed worker task metrics at `worker-metrics.json` in the runtime directory. Each maintenance task records duration, completion time and failure count; `/metrics` now exposes `tfemngr_worker_task_duration_seconds`, `tfemngr_worker_task_completed_timestamp_seconds` and `tfemngr_worker_task_failures_total`.
- Added worker cadence, idle-outbox, pending-request inactivity and worker-metrics coverage.
- Maintenance failure isolation remains item 4; a failing task still propagates for the current iteration.

Verification: `pytest` passes with 144 backend tests; `ruff`, `mypy` and `make check` pass. `make check` also reports 220 frontend tests across 42 files.

## 3. Topic and thesis lists have N+1 query fan-out — P1

`TopicService.list_topics` calls `self._read(session, row)` for every
row (`backend/modules/topics/service.py:699-712`). `_read` performs
separate lookups for owner, areas, co-advisor, external advisor,
confidentiality, degrees, latest thesis, thesis
student/degrees/registrar state and supervisors (`:250-359`). A 25-row
page can become hundreds of SELECTs.

The oversight views are similar:

- `TopicService.list_overview` loops over topics and calls owner,
  area, accepted request, thesis, confidentiality, degrees and student
  lookups (`:744-786`).
- `ThesisService.list_overview` loops over theses, loads supervisors
  one by one, then queries confirmation, topic, confidentiality,
  agreement, degrees and student data
  (`backend/modules/theses/service.py:1214-1276`).
- `your_role` queries the supervisor list a second time
  (`:1250-1257`).

**Recommended internal change:** add repository methods that accept a
list of topic or thesis IDs and return maps for the related records in
a handful of queries. Build the response DTOs from those
maps. Alternatively, introduce explicit `selectinload` relationships,
but batch repository methods fit the existing architecture better.

This is the largest implementation item, but it is the one that will
most improve list latency and database load.

### Implementation record — item 3

Implemented on 12 Nov 2026 in commit `4ae0cc6`:

- Added bulk repository loaders for people, knowledge areas, topic degrees, co-advisors, external advisors, confidentiality requests, latest/active theses, thesis degrees, supervisors, agreements and registrar confirmations/rejections.
- `TopicService` now builds one `TopicReadContext` per list and uses it for both the normal topic list and the read-only topic overview. The confidentiality queue also batches its topic and owner lookups.
- `ThesisService.list_overview` now builds one `ThesisOverviewContext` with supervisors, teachers, external advisors, confirmations, topics, confidentiality, agreements, degree snapshots and students. `your_role` reuses the already-loaded supervisor rows instead of querying them again.
- Added `tests/test_query_counts.py`, which seeds 1 row and then 25 rows for the topic list and thesis overview and asserts that the SELECT count stays flat.
- Added a reusable `count_selects` helper to the test support module.

Verification: `pytest` passes with 146 backend tests; `ruff`, `mypy` and `make check` pass. `make check` also reports 220 frontend tests across 42 files.

## 4. One maintenance failure blocks outbox delivery — P1

`Worker.process_once` calls `disable_expired_accounts`, then
`expire_inactive_topics`, then the outbox dispatcher
(`worker/main.py:65-77`). If either maintenance task raises, the
dispatcher is never called for that iteration. A transient failure in
an expiry job therefore stops queued emails until the next successful
iteration.

**Recommended change:** isolate each maintenance task in its own
try/except, log the failure with metrics, and always run the outbox
batch. Maintenance should be best-effort; outbox delivery is the
worker’s primary responsibility.

Also consider the outbox’s at-least-once window: if the SMTP send
succeeds but the process dies before `_complete` records
`EmailDelivery`, the event is retried. A deterministic `Message-ID` or
provider idempotency key based on the outbox event ID would reduce
duplicate delivery risk.

### Implementation record — item 4

Implemented on 12 Nov 2026 in commit `06ecd7d`:

- Each maintenance task now runs independently. A failure records the task metric, logs the exception and returns without stopping the second maintenance task or the outbox batch.
- `process_once` always reaches `OutboxDispatcher.process_batch` after a maintenance failure.
- `EmailMessage` now carries an optional `message_id`. The dispatcher sets it to `<outbox-event-id@sender-domain>` and reuses it across retry attempts, giving the provider a stable identifier and reducing the risk of a duplicate send after a crash between SMTP delivery and completion.
- `MemoryEmailPort` now retains attempted messages separately from successfully sent messages so retry behaviour can be asserted.
- Added coverage for maintenance isolation and stable retry message IDs.

Verification: `pytest` passes with 148 backend tests; `ruff`, `mypy` and `make check` pass. `make check` also reports 220 frontend tests across 42 files.

## 5. Access expiry is enforced only by the worker — P1

Login checks `user.status` and active profiles
(`backend/modules/identity/service.py:358-365`), and `authenticate`
checks session expiry and profile activity (`:463-468`). Neither
checks `access_expires_at`. Expiry is applied only by
`disable_expired_accounts` in the worker
(`backend/modules/identity/access.py:27-67`). If the worker is delayed
or down, an expired account remains usable until the next successful
run.

**Recommended change:** check `access_expires_at <= now` in login and
`authenticate`, and revoke/disable the account through the existing
cleanup path. This is a policy enforcement fix, not an API shape
change.

### Implementation record — item 5

Implemented on 12 Nov 2026 in commit `2d33f98`:

- Extracted `is_access_expired` and `disable_expired_user` from the worker hook so the same policy path can run inside authentication transactions.
- Login now rejects an expired account with the generic `AUTHENTICATION_FAILED` response, disables it with reason `TFE_ENDED`, revokes its sessions and records the existing `user.access_expired` audit event.
- Existing-session authentication now checks `access_expires_at`; an expired account gets `401 NOT_AUTHENTICATED`, a short best-effort disable transaction, and all sessions are revoked.
- The worker’s bulk expiry pass now delegates to `disable_expired_user`, keeping the two enforcement points consistent.
- Added tests for expired-access login and existing-session revocation.

Verification: `pytest` passes with 150 backend tests; `ruff`, `mypy` and `make check` pass. `make check` also reports 220 frontend tests across 42 files.

## 6. Client IP auditing does not trust the proxy correctly — P2

Nginx sets `X-Real-IP` and `X-Forwarded-For`
(`deploy/nginx.conf:31-35`), and the API runs Uvicorn with
`--proxy-headers` (`backend/Dockerfile:66`). However, no
`FORWARDED_ALLOW_IPS` or trusted-proxy configuration is
present. Uvicorn’s default trust list is localhost only, while nginx
connects from another container address, so `request.client.host` may
be the nginx container IP rather than the real client. Audit records
and logs can therefore carry the wrong IP.

**Recommended change:** explicitly configure trusted proxy addresses
or a small proxy-header middleware, and add a test that verifies the
recorded client IP behind the nginx topology. Keep the direct API port
private.

### Implementation record — item 6

Implemented on 12 Nov 2026 in commit `0e19edd`:

- Added `FORWARDED_ALLOW_IPS: "*"` to the Compose API service only. The API has no published host port; nginx remains the only published entry point.
- Nginx now overwrites `X-Forwarded-For` with `$remote_addr` instead of appending a client-supplied forwarded chain. This keeps the single-proxy trust boundary explicit and prevents spoofing through a forged header.
- Access and failure log records now include `client_ip`.
- Added a Uvicorn proxy-header middleware test, configuration assertions for the Compose/nginx pair, an access-log correlation assertion, and a delivery-smoke check that a forged `X-Forwarded-For` does not replace the real client IP.
- `docker compose config` validates the merged API environment.

Verification: `pytest` passes with 151 backend tests; `ruff`, `mypy`, `make check` and `docker compose config` pass. `make check` also reports 220 frontend tests across 42 files.

## 7. Retention and backup hardening — P2

The following tables grow without a cleanup policy:

- `auth_session` rows are revoked but never deleted.
- `auth_token` rows expire but are not pruned.
- `outbox_event`, `email_delivery` and `audit_event` have no
  retention/export policy.

This is harmless at current volume but will affect query plans, backup
size and PII exposure over time. Add a maintenance job/CLI for session
and token retention, and define retention for operational/audit
data. Prefer archiving audit records over deleting them.

For backups, the SQLite snapshot is consistent, but files are copied
afterwards (`backend/cli/backup.py:141-162`); concurrent file changes
can make the database and file volume inconsistent. Restore also does
not compare the manifest’s schema revision with the packaged
application head. Consider quiescing writes during backup, or
snapshotting the file volume, and refusing/warning on
schema-incompatible restores. The backup sidecar also sleeps without
signal handling (`:309-323`), so it can exceed the Compose stop grace
period.

### Implementation record — item 7

Implemented on 12 Nov 2026 in commits `07df595` and `cad6023`:

- Added `backend/modules/identity/retention.py` with `prune_sessions`, `prune_tokens` and `prune_auth_retention`. Sessions expired or revoked and tokens expired or used beyond the configured window are deleted in one write transaction.
- Added `TFEM_SESSION_RETENTION_DAYS` and `TFEM_TOKEN_RETENTION_DAYS`, default 30 days.
- The worker maintenance loop now runs a `prune_auth` task; the new `tfemngr-maintenance` CLI and `make maintenance` target expose the same pass for manual or external scheduling. The CLI rejects non-positive retention windows at argument parsing.
- Outbox/delivery and audit retention remains a documented policy: automatic deletion is not enabled, and audit events remain append-only and must be exported before any future archive.
- Backups now hash the file volume before and after the SQLite snapshot and compare the copied file set with the verified source. If files change during the snapshot or copy, the backup fails rather than producing a mixed backup.
- Restore refuses a schema-revision mismatch by default. `--allow-schema-mismatch` permits the restore with a warning.
- The backup sidecar now uses an interruptible wait and installs SIGINT/SIGTERM handlers, so Compose can stop it within the grace period.

Verification: `pytest` passes with 155 backend tests; `ruff`, `mypy`, `make check` and `docker compose config` pass. `make check` also reports 220 frontend tests across 42 files.

## 8. Maintainability of the large service modules — P2

Several services are now large:

- `identity/service.py` — 1,646 lines
- `directory/service.py` — 1,586
- `theses/service.py` — 1,299
- `reference/service.py` — 1,266
- `topics/service.py` — 1,220
- `people/service.py` — 1,021

Specific improvements:

- `AuthService` and `UserAdminService` share one module; split
  authentication from account administration.
- `Actor` and `RequestContext` live in `identity/service.py`, causing
  a local import cycle in `identity/provisioning.py:134-136`. Move
  them to a small `identity/context.py` or shared module.
- `_forbidden`, `_not_found`, `_conflict`, `_validation` and `_stale`
  are repeated across topics, theses, directory, people and reference
  services. Extract shared problem builders.
- `PeopleService.create_teacher/create_student/create_external_person`
  and `DirectoryService.create_person` duplicate profile/account
  lifecycle logic. Extract a shared profile-provisioning service while
  keeping both endpoint families unchanged.
- The theses repository re-exports topic functions through local
  imports (`backend/modules/theses/repository.py:299-318`). Remove the
  cross-module facade and import the topic repository directly.

These are refactors only; they do not change the API contract.

### Implementation record — item 8

Implemented on 12 Nov 2026 in commit `4822703`:

- Moved `Actor` and `RequestContext` into `backend/modules/identity/context.py` and updated API, module and worker imports.
- Split `UserAdminService` into `backend/modules/identity/user_admin.py`; `identity/service.py` now contains authentication and shared projections only.
- Extracted shared `forbidden`, `not_found`, `conflict`, `stale` and `validation` builders into `backend/platform/problems.py` and adopted them across topics, theses, registrar, directory, people and reference services.
- Removed the unused topic/area facade functions from `backend/modules/theses/repository.py`.
- Removed the local import cycle in `identity/provisioning.py` now that notifications depend on `identity.context` rather than `identity.service`.

<div class="revision">

#### Follow-up — shared People/Directory profile lifecycle

The remaining duplication is concentrated in the write paths:

- `PeopleService.create_teacher`, `create_student` and `create_external_person` (`backend/modules/people/service.py:425`, `:684`, `:911`) create a Person plus one profile for profile-specific endpoints.
- `DirectoryService.create_person` (`backend/modules/directory/service.py:518`) creates one Person and can add several profiles in one call, with a login ID, optional access roles, and Staff/Teacher/Student/External inputs.

Both paths repeat email uniqueness checks, profile-free checks, active-profile invariants, teacher area/degree validation, student degree/registrar validation, Person creation, `provision_person_account`, the `user.created` audit and profile creation audit records.

They are not safely interchangeable today because they differ in:

- the order and payload of audit events;
- validation field names and error messages;
- allowed combinations of active and inactive profiles;
- account provisioning options and email side effects;
- external-profile rules and linkage to existing accounts.

Proposed behavior-preserving follow-up:

1. Add characterization tests for both endpoint families before changing code: response shapes, status codes, field errors, audit event order and payloads, account/provisioning side effects and email/outbox effects.
2. Extract shared primitives into a small `backend/modules/people/lifecycle.py` module: resolve/create Person, email availability, profile-free checks, active-profile invariants, profile constructors, and an account-provisioning wrapper around `provision_person_account` plus the `user.created` audit.
3. Keep endpoint-specific schema validation in `PeopleService` and `DirectoryService`; shared functions should accept primitive values and return the created rows or audit snapshots.
4. Migrate the two service paths one at a time, keeping the existing API routes and response models unchanged, then delete the duplicated helpers once parity is proven.

Acceptance: both endpoint families retain identical status codes, response shapes, validation behavior, audit order and account/email side effects; the profile/account creation logic exists once; and the characterization tests pass before and after the refactor.

This is a separate behavior-preserving refactor from commit `4822703`, which only performed the structural splits.

</div>

Verification: `pytest` passes with 155 backend tests; `ruff`, `mypy` and `make check` pass. `make check` also reports 220 frontend tests across 42 files.

## 9. Verification and observability gaps — P3

The existing gates are strong: Ruff, strict mypy, API drift,
pip-audit, Trivy and 139 backend tests. Missing pieces:

- No coverage threshold.
- No query-count tests to catch N+1 regressions.
- SQLite is the only tested database, although PostgreSQL is
  documented as supported.
- No `alembic check` against migrated metadata.
- Metrics only count requests (`backend/platform/metrics.py`); no
  latency histogram, DB wait time or worker task duration.
- `test_sqlite_concurrency.py` tests direct database sessions, not
  authenticated HTTP reads, so it does not detect the auth write-lock
  issue.

Add these in roughly this order:

1. A query-count test for the 25-row topic and thesis lists.
2. An HTTP-level concurrency test with authenticated reads and a
   concurrent writer.
3. `pytest-cov` with a modest fail-under threshold.
4. A PostgreSQL CI job for migrations and the main integration tests.
5. `alembic check` in the backend CI job.
6. Request latency and worker-job duration metrics.

### Implementation record — item 9

Implemented on 12 Nov 2026 in commit `78bfbb9`:

- Added query-count regression coverage for 25-row topic and thesis lists in `tests/test_query_counts.py`.
- Added an authenticated HTTP-read concurrency test that holds the SQLite write lock and proves the read path does not wait for it.
- Added `pytest-cov`; `make test` and CI now enforce 80% line coverage. The current suite reports 156 backend tests, 84.20% coverage, and one skipped PostgreSQL test locally.
- Added `make schema-check` and a CI SQLite `alembic check` step.
- Added a PostgreSQL 16 CI job that runs migrations, `alembic check` and `tests/test_postgres_smoke.py`. The smoke test covers login/MFA, reference-data creation, readiness and settings reads.
- Fixed migration portability uncovered by PostgreSQL: boolean defaults and updates use `true`/`false`, the version table is widened to 64 characters, SQLite-only batch recreation is guarded by dialect, and the duplicate registrar constraint is conditional.
- Added a request latency histogram (`tfemngr_http_request_duration_seconds`); worker maintenance task duration metrics were added in item 2.
- Updated the CI policy and database convention guides.

Verification: `make check` passes with 156 backend tests, one skipped local PostgreSQL test, 84.20% coverage, and 220 frontend tests. A local PostgreSQL 16 container passed migrations, `alembic check` and the authenticated smoke test.

## Recommended sequence

1. **Auth hot path** — move reads to `read_session`, separate the
   touch write, combine role/scope loading.
2. **Worker cadence** — schedule maintenance separately, preflight the
   outbox, make inactivity set-based.
3. **Read models** — batch the topic and thesis list projections, with
   query-count tests.
4. **Reliability** — isolate maintenance failures, enforce access
   expiry in auth, harden proxy IP handling.
5. **Operations** — retention, backup consistency, restore schema
   checks.
6. **Structure** — split services, extract shared context/errors,
   remove module cycles.
7. **Gates** — coverage, PostgreSQL, schema drift and latency metrics.

If only three things are done, do the auth read/write split, the
worker maintenance cadence, and the list-query batching. Those three
address the most likely production bottlenecks without touching the
API contract.
