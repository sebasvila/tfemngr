
<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 13 | 2026-12-24 | Added migration `0047_defence_calendar_agenda`: persisted per-defence calendar event identity and monotonic revision state plus teacher participation/removal tombstones, with confirmed/cancelled backfill and downgrade; advanced the head to `0047_defence_calendar_agenda`. | — |
| 12 | 2026-12-23 | Added the shared six-category text-length policy, migration `0046_text_length_categories`, portable paragraph/page check constraints, truncate-all/unique-collision-abort legacy handling, and the singular `registrar_task.degree_code` rename; advanced the head to `0046_text_length_categories`. | — |
| 11 | 2026-12-21 | Added `0045_review_text_limits` tightening check notes and exceptional reasons to 300 characters with pre-constraint truncation, raising the private notice limit to 2,500 characters, and advancing the packaged head to `0045_review_text_limits`. | — |
| 10 | 2026-12-21 | Added `0044_co_advisor_and_oversight_access` extending access-log role scopes and oversight grant linkage, and advanced the packaged head to `0044_co_advisor_and_oversight_access`. | — |
| 9 | 2026-12-20 | Added implemented Phase 3 schema conventions: term enrolment/attempt reassessment, submissions/files, checks/evaluation schemes/exceptional approval, access grants/access log, and head `0043_dossier_access_deadlines_reminders`. | — |
| 8 | 2026-12-17 | Added the implemented Phase 2 schema conventions: availability and rooms, slots and blackouts, registrar task items and CSV batches, standing eligibility, attempts and term outcomes, committees, issues and replacements, scheduling runs and appointments, and the `0039_topic_request_access` head. | — |
| 7 | 2026-11-14 | Covered the four-profile amendment, per-account MFA requirement, destructive optional-role cleanup on profile disable, and the implemented Phase 1 topics-and-theses schema at head `0020_topic_request_closed_reason`. | — |
| 6 | 2026-11-04 | Added the WP7 delivery baseline and shared-Person identity amendment: outbox request correlation, `person`, corporate login IDs, scoped coordinator roles, and the `0010_teacher_role_name` head. | — |
| 5 | 2026-11-04 | Added the WP6 role shell and internationalization baseline: persisted `auth_user.locale` and the `0005_user_locale` head. | — |
| 4 | 2026-11-04 | Added the WP5 outbox and email baseline: append-only database guards, `outbox_event`, `email_delivery`, claiming, retries, deduplication, and the extended schema head. | — |
| 3 | 2026-11-04 | Added the WP4 reference-data and people baseline: academic-year, term, degree, knowledge-area, defence-call, teacher, student, and external-person tables, relationships, and extended schema head. | — |
| 2 | 2026-11-01 | Added the WP3 identity baseline: identity tables, token and session storage, and extended schema head. | — |
| 1 | 2026-10-31 | New document. Introduced the database conventions in WP2. | — |

# Database and migration conventions

**Status:** Active for Phase 0 from WP2 and extended through Phase 3. Identity, reference data, outbox/email, locale, request correlation, four-profile identity, degree/double-degree, topic, request/thesis, agreement, registrar, availability and rooms, slots and blackouts, CSV import, standing eligibility, attempts and term outcomes, committees and replacements, scheduling, term enrolment/attempt lifecycle, submissions/files, checks/evaluation schemes/exceptional approval, access grants/access log, <mark class="revision">and teacher duty agenda/calendar event schema conventions are implemented at head `0047_defence_calendar_agenda`</mark>.
**Baseline:** SQLite through SQLAlchemy 2.x and Alembic, with a low-friction PostgreSQL replacement path.

## Runtime shape

- The API and worker each use one synchronous SQLAlchemy engine set. FastAPI endpoints that touch the database are synchronous `def` handlers so SQLite work runs in the threadpool.
- `Database` owns two engines for SQLite:
  - a **read engine** with `PRAGMA query_only=ON`, used for endpoint queries and readiness checks;
  - a **write engine** whose transactions start with `BEGIN IMMEDIATE`.
- Application services own transaction boundaries through `Database.write_session()`. Repositories never commit.
- Read sessions must not write; `query_only` turns an accidental write into a database error rather than a partial mutation.
- One API process and one worker process are the supported SQLite topology. More writers increase lock contention.

## SQLite pragmas

Every SQLite connection applies:

| Pragma | Value | Reason |
|---|---|---|
| `journal_mode` | `WAL` | Readers do not block the writer and the writer does not block readers. |
| `foreign_keys` | `ON` | Foreign-key rules are enforced; SQLite disables them by default. |
| `busy_timeout` | `5000` ms | Bounded wait instead of immediate lock failure under short contention. |
| `synchronous` | `FULL` | Academic-integrity writes survive power loss; the write cost is accepted. |
| `temp_store` | `MEMORY` | Avoids unnecessary temporary-file churn for small query sorts. |
| `query_only` | `ON` on reads | Read sessions cannot mutate the database. |

Pragmas live in `backend/platform/db.py`, not in repositories or domain code. PostgreSQL should not receive SQLite pragmas.

## Transactions

`Database.write_session()`:

1. opens a write session;
2. commits when the block completes;
3. rolls back on any exception;
4. closes the session.

```python
with database.write_session() as session:
    repository = SettingRepository(session)
    repository.create(key="example", value="value")
```

Rules:

- Keep transactions short.
- Never perform SMTP, HTTP, file streaming, or other network I/O inside a transaction.
- A failed block leaves no partial writes, including rows flushed before the exception.
- SQLite write transactions begin with `BEGIN IMMEDIATE`, removing deferred lock-upgrade surprises.
- Tests cover successful commit, rollback, and optimistic-concurrency rejection.

## Identifiers, time, and versioning

- **IDs:** application-generated UUIDv7, stored as `String(36)`. `backend/shared/ids.py` provides `new_uuid7()` and `new_uuid7_str()`. The generator preserves ordering within a process even when several IDs are created in one millisecond.
- **Time:** UTC instants are stored. `UTCDateTime` normalizes writes to UTC and reattaches UTC on reads, because SQLite drops timezone metadata. Human-facing dates render in the configured school timezone.
- **Optimistic concurrency:** user-editable aggregates carry a `version` column and use SQLAlchemy's `version_id_col`. A stale update raises `StaleDataError`; API layers map that to `409 STALE_VERSION` in later work.
- **Constraints:** text enumerations use `CHECK` constraints rather than database-specific enum types. Foundation settings validate a non-empty key and a version of at least one.

The first table, `admin_setting`, is intentionally small. It demonstrates the conventions without pre-empting the identity, reference-data, audit, and outbox schemas that followed in later work packages.


## Text length categories

All user-visible text fields use one of six shared character categories defined in `backend/shared/text_limits.py` and mirrored in `frontend/src/forms/textLimits.ts`:

| Category | Max chars | Storage / enforcement |
|---|---:|---|
| `code` | 32 | `String(32)`; reference codes, code snapshots, ID-card number, and person given/family names |
| `reference` | 80 | `String(80)`; identifiers, references, names, positions, and short labels |
| `line` | 140 | `String(140)`; names, titles, and short labels that may wrap in read-only display |
| `paragraph` | 320 | `Text` plus portable `CHECK` constraint; notes, reasons, corrections, descriptions, decision notes, and email addresses |
| `page` | 2500 | `Text` plus portable `CHECK` constraint; abstracts, justifications, private notice, longer notes, and visible system errors |
| `file` | 255 | `String(255)`; filenames only |

Minimum checks cover confidentiality justification (10, trimmed) and topic-request access reason (3, trimmed). Pydantic schemas, service/CSV validators, OpenAPI constraints, database constraints, and frontend controls must use the same category cap. Existing over-limit values are truncated during `0046_text_length_categories` (filenames preserve extensions where applicable); the migration aborts if truncation would collide on a unique value. `registrar_task.degree_code` is a singular `String(32)` snapshot of the thesis primary degree; the legacy comma-separated `degree_codes` shape is removed.

## Identity persistence

- `person` is the canonical identity record: first name, surname, optional non-unique ID-card number, and a mandatory unique email. It has its own optimistic version. `auth_user` links one-to-one through `person_id` and stores the external corporate `login_id` (the login identifier), interface locale (`ca` or `en`, default `ca`), status (`PENDING_FIRST_LOGIN`, `ACTIVE`, or `DISABLED`), password hash, temporary-password flag, failure/lockout state, and encrypted TOTP secret. Auth email and display name are no longer stored on `auth_user`.
- `auth_session` stores only a SHA-256 digest of the opaque session cookie plus the CSRF token, `next_step`, expiry, idle timestamp, revocation metadata, and request context. The raw cookie value is never stored.
- `auth_token` stores SHA-256 digests for activation and password-reset tokens. Each row records its purpose, expiry, and consumption time; consuming a token is a one-way update inside the same transaction as the password change.
- `auth_role_assignment` stores only optional, profile-scoped roles: `SUPERUSER`, `CLERK_ADMIN`, `VICEDEAN`, and `DEGREE_COORDINATOR`, with a `profile_type` of `STAFF` or `TEACHER`. Baseline `CLERK_PLAIN`, `TEACHER`, and `STUDENT` roles are computed from active profiles and are never stored. `auth_role_assignment_scope` adds one or more degree scopes; only `DEGREE_COORDINATOR` is scoped. `VICEDEAN` is school-wide and global. Disabling a profile deletes that profile's optional assignments and scopes; re-enabling restores only the computed baseline role. `auth_user.mfa_required` stores the per-account Staff/Teacher requirement; `auth_user.mfa_enabled` stores actual TOTP enrolment. The old `auth_mfa_policy` table is removed. `auth_user` also carries `disabled_reason`, `disabled_at`, and `access_expires_at`; migration `0009` backfills accounts for existing non-external people.
- `audit_event` is append-only. It records identity, session, MFA, bootstrap, user, role, reference-data, people, and outbox changes with actor, action, entity, request metadata, before/after JSON, and an occurrence time. Migration `0004_outbox_email` adds database triggers that reject `UPDATE` and `DELETE` on the table in SQLite and PostgreSQL.
- TOTP secrets are Fernet-encrypted with a key derived from `TFEM_SECRET_KEY`. TOTP verification values are never stored, and recovery codes are not part of the WP3 baseline.
- Sessions are revoked on password reset, account disablement, MFA reset, and password change (except the current session). Tokens are single-use; issuing a replacement expires any unused token for the same purpose. These updates share the write transaction with the triggering change, so a partial revocation cannot commit.
- The identity migration is `0002_identity`. `0007_person_identity_scopes` introduces `person`, corporate login IDs, the person link, student registrar user IDs, and scoped coordinator assignments. `0013_mfa_account_requirement` moves MFA requirement to `auth_user` and drops `auth_mfa_policy`. The packaged head is now <mark class="revision">`0047_defence_calendar_agenda`</mark>; both the API and the worker verify the head at startup.



## Reference data and people persistence

- `academic_year` is the top-level date and policy container. `code` is unique; `starts_on < ends_on`; `status` and `version` follow the shared foundation conventions.
- `term` belongs to one academic year. `(academic_year_id, code)` and `(academic_year_id, sequence)` are unique, foreign keys use `RESTRICT`, and the service keeps terms inside the parent year.
- `degree` stores the level (`UNDERGRADUATE` or `MASTER`) and a unique code. `knowledge_area` stores an optional description and a unique code.
- `defence_call` belongs to one term. `(term_id, code)` is unique. A term may have multiple additional calls but at most one ordinary call, enforced by the service. It records the call kind, submission deadline, enrolment window, defence period, per-call consecutive-service (`K`), room-concurrency, solver-time-limit, and issue-cutoff parameters.
- `staff`, `teacher`, `student`, and `external_person` link to `person` through a unique `person_id`. A Person has at least one profile and at most one of each type; Staff, Teacher, and Student profiles share one account, while External is exclusive and accountless. Profiles do not duplicate name, email, or ID-card data.
- `staff` records optional position, organisational unit, and employee ID. `teacher` records optional department and employee ID, plus full-time status. `student` requires a degree; registrar user ID is optional and globally unique when present. `external_person` requires an organisation, has no account, and is constrained to `ACTIVE` status.
- `teacher_area` and `teacher_degree` are join tables with `CASCADE` from the teacher and `RESTRICT` from the referenced reference row. They are replaced as a set when a teacher is edited.
- `external_person` has no account link by design. It is exclusive and cannot coexist with Staff, Teacher, or Student. External advisors are never provisioned with accounts by this module.
- Reference and people rows are disabled, not deleted. The API has no generic delete endpoint, so historical references remain resolvable.
- Every successful create or update writes an `audit_event` with the action (`reference.*` or `people.*`), entity type and ID, actor, request ID, IP address, and before/after JSON where applicable.
- The reference-and-people migration is `0003_reference_people`. The identity amendment `0007_person_identity_scopes` moves common identity fields to `person`, renames `student.registrar_reference` to `registrar_user_id`, and adds the scoped role table.



## Outbox and email persistence

- `outbox_event` is the durable side-effect queue. It stores the event type and schema version, aggregate reference, a unique `dedupe_key`, JSON payload, lifecycle status, attempt counters, availability time, claim owner/lease, last error, completion time, and UTC creation/update timestamps.
- Status is constrained to `PENDING`, `CLAIMED`, `COMPLETED`, or `DEAD_LETTER`. A dead letter is a terminal operational state, not a deletion; the visible `last_error` and attempt history remain queryable.
- The unique `dedupe_key` makes repeated domain commands and event replays idempotent. Enqueuing the same key returns the existing event instead of creating another row. The payload records the template key and version rather than a pre-rendered body.
- `email_delivery` records one row per email attempt, unique on `(outbox_event_id, attempt)`. It stores the recipient, template version, locale, provider, provider message ID, and provider error. A sent delivery row is the replay guard: if an event is replayed after a successful send, the worker completes it without sending again.
- Claiming is a short write transaction. Due pending events and expired claims are selected, the attempt counter is incremented, and a lease is assigned. The worker then performs SMTP I/O with no write transaction open. Completion or failure is recorded in a second transaction.
- Failures return the event to `PENDING` with exponential backoff, capped by the configured maximum. Once `attempts` reaches `max_attempts`, the event becomes `DEAD_LETTER`. The API's manual retry extends the attempt budget by the configured maximum and audits the action, preserving the earlier attempt rows.
- `outbox_event` stores the originating `request_id` so API access logs and worker delivery logs share a correlation key. The request ID is nullable for maintenance-generated events.
- The outbox-and-email migration is `0004_outbox_email`. It also installs the `audit_event` immutability triggers. SQLite and PostgreSQL trigger definitions are created in the migration; other database adapters must supply equivalent guards before production use.
- Migration `0006_outbox_request_id` adds the nullable outbox request-correlation column. Migration `0007_person_identity_scopes` adds the Person identity amendment. Migration `0008_mfa_policy` adds the global clerk-cohort MFA policy. Migration `0009_user_management_model` adds disabled-account metadata, access expiry, and accounts for existing non-external people. Migration `0010_teacher_role_name` renames the teaching role from `PLAIN` to `TEACHER`. Migration `0011_user_profiles` adds explicit Staff, profile lifecycle, and computed baseline roles. Migration `0012_external_profile_active` makes the External profile permanently active. Migration `0013_mfa_account_requirement` adds the account-level MFA requirement, preserves existing protected accounts, and removes the obsolete global policy table. Migration `0014_discard_disabled_profile_roles` deletes optional role assignments and scopes attached to disabled profiles and clears MFA for accounts left without an active Staff or Teacher profile. Phase 1 adds `0015_degree_double_degree` (degree kind, immutable TFE credits, and double-degree base links), `0016_topics` (topics, offered degrees, co-advisors, external advisors, and confidentiality requests), `0017_requests_theses` (requests, theses, degree/supervisor snapshots, and agreements), `0018_agreement_acceptance` (acceptance actors and thesis versions), `0019_registrar_inscription` (registrar tasks/events and the thesis registrar reference), and `0020_topic_request_closed_reason` (the reason a topic request was closed without an owner decision, and the closure of legacy pending requests on assigned topics). Phase 2 adds `0021_academic_state_availability` through `0039_topic_request_access`. Phase 3 adds `0040_term_enrolment_lifecycle`, `0041_submission_storage_versioning`, `0042_checks_advisor_evaluation`, `0043_dossier_access_deadlines_reminders`, `0044_co_advisor_and_oversight_access`, `0045_review_text_limits`, `0046_text_length_categories`, which applies the shared code/reference/line/paragraph/page/file length categories, truncates over-limit legacy values (aborting only on unique collisions), adds portable length checks for paragraph/page fields, and renames `registrar_task.degree_codes` to `degree_code` (`String(32)`), and <mark class="revision">`0047_defence_calendar_agenda`; `0047_defence_calendar_agenda` is the current head, adds `defence_calendar_event` (stable per-attempt `event_key`, monotonic `revision`, `last_modified_at`) and `defence_calendar_participant` (active participation and bounded removal tombstones), and backfills existing confirmed/cancelled appointments with committee and internal supervision participants.</mark> Database and reserved file-volume backups are coordinated by the backup CLI; the database is snapshotted with SQLite's online backup API and every backup carries checksums and a schema revision.



## PostgreSQL portability checks

- Alembic revision ids may exceed 32 characters. The migration runner widens `alembic_version.version_num` to `VARCHAR(64)` for PostgreSQL before applying migrations.
- Boolean columns and literal updates must use `true`/`false`, not `1`/`0`, so the same migration runs on SQLite and PostgreSQL.
- SQLite-only `batch_alter_table(..., recreate="always")` workarounds are guarded by dialect and replaced with direct DDL on PostgreSQL. Avoid recreating a table that has dependent foreign keys on PostgreSQL.
- CI uses PostgreSQL 16 for migrations, `alembic check`, and an authenticated API smoke test. `alembic check` also runs against SQLite in the fast lane.



## Account locale persistence

- `0005_user_locale` adds `auth_user.locale` as a non-null string with default `ca` and a check constraint limiting values to `ca` and `en`. Existing accounts receive Catalan, matching the documented default.
- The locale is part of `UserRead` and is persisted through `PATCH /api/v1/auth/preferences`. The update is audited as `user.locale_changed` with before/after values and shares the normal write transaction.
- The SPA also mirrors the current locale in browser storage so the login and recovery screens can render before a session exists. When an authenticated session is restored, the server value becomes authoritative.
- Dates and times remain UTC instants in the API and database; the frontend formats them in the school timezone with the selected locale.


## Topics and thesis persistence

Phase 1 keeps the same SQLite/PostgreSQL portability rules. The main tables and their critical constraints are:

| Table | Critical persistence rules |
|---|---|
| `degree`, `double_degree_base` | `kind` is `SINGLE`/`DOUBLE`; single `tfe_credits` is positive and immutable once set; double credits are computed from two distinct same-level single bases; base rows are immutable and positions are `1/2`. |
| `thesis_topic` | Statuses `DRAFT`, `CONFIDENTIALITY_APPROVAL`, `OPEN`, `ASSIGNED`; owner teacher FK; `last_interest_at` for the inactivity worker; optimistic `version`. |
| `thesis_topic_degree`, `thesis_topic_coadvisor`, `thesis_topic_external_advisor` | One offered-degree row per degree; at most one co-advisor and one external advisor per topic; a co-advisor has exactly one teacher or external-person reference. |
| `confidentiality_request` | One per topic; closed reason set; positive window; decision fields; optimistic `version`; approval is checked before opening. |
| `topic_request` | One pending request per student via a partial unique index; unique `(topic_id, student_id)`; request/assignment statuses; nullable `closed_reason` for system closures; no hard delete. |
| `thesis`, `thesis_degree`, `thesis_supervisor` | Thesis starts `DRAFT`; immutable source-topic reference; primary-degree and supervisor snapshots; registrar reference is nullable until confirmation; optimistic `version`. |
| `thesis_agreement` | One per thesis; separate student/approver timestamps, actor user IDs, and thesis versions; both are required for `AGREED`. |
| `registrar_task`, `registrar_event` | Unique dedupe keys; one event per task; structured rejection reason; task/event statuses; actor and academic-year references; no hard delete. |
| `admin_setting` | `topic.inactivity_terms` stores the default two completed academic terms; only superuser writes through the settings API. |

Phase 1 indexes support pending-request uniqueness, topic status/ownership, thesis status/student/source, and registrar task status/creation ordering. The migration chain is tested from a populated `0014` database to `0020` and from an empty database to head.


## Phase 2 academic, committee, and scheduling persistence

Phase 2 keeps the same SQLite/PostgreSQL portability rules and adds the following tables and constraints:

| Table | Critical persistence rules |
|---|---|
| `student_topic_request_access` | One access-gate row per student (`ALLOWED`/`BLOCKED`), replacing the former student academic-state table; access history and optimistic `version`. |
| `teacher_availability_exclusion` | Approved term- or call-scoped exclusions with `reason_category`, `capacity_factor` in `[0, 1]`, private note, status, approver, and optimistic `version`. |
| `room`, `defence_slot_pattern`, `defence_slot`, `room_blackout` | Room concurrency limit; one slot pattern per call with generated concrete slots unique by call/date/start; slot-based, day, or call-scoped blackouts with release history. |
| `registrar_task_item`, `csv_import_batch`, `csv_import_row` | Durable row-level task items, versioned CSV batch/row transport records, checksum idempotency, payload snapshots, and per-row error outcomes. |
| `eligibility_decision` | Standing thesis/student decision with `result`, `source`, external reference, decision date, notification state, superseding link, and optimistic `version`; no term scope. |
| `thesis_attempt`, `thesis_term_outcome` | One attempt per thesis/term/call and one active attempt per thesis/term via a partial unique index; source (`ORDINARY`, `LATE_ORDINARY`, `ADDITIONAL`), required registrar event, late/cancellation metadata, additional-call eligibility timestamp, and one term outcome per thesis/term. |
| `committee_run`, `committee`, `committee_member` | Run scope/trigger, policy version, frozen service/availability snapshots, diagnostics; one active committee per attempt, member role/teacher uniqueness, and full-time/area/degree/service/load rule-trace snapshots. |
| `committee_issue`, `committee_replacement` | Self-scoped issue evidence, issue decision fields, replacement mode/scope/status, old/new committee and appointment links, mandatory reason, revalidation and diagnostics JSON, and history preservation. |
| `scheduling_run`, `defence_appointment` | Run scope/trigger/status, solver status/objective, frozen slot/room/blackout/availability/fixed-appointment snapshots, plan and diagnostics, input fingerprint, lease/retry state; appointment state/source/pinning, slot/room/committee/call links, confirmation/cancellation metadata, supersession, and one active appointment per attempt via a partial unique index. |

`defence_call` carries nullable per-call `K`, room-concurrency, and solver time-limit overrides, plus the non-null issue-cutoff weeks. `teacher_availability_exclusion` and the scheduling tables use the same optimistic `version` convention as Phase 1. The migration chain is linear from `0020_topic_request_closed_reason`; tests cover a fresh database to head and a populated `0020` Phase 1 database upgraded to head without data loss.


## Phase 3 lifecycle, submission, review, and dossier persistence

Phase 3 keeps the same SQLite/PostgreSQL portability rules and adds the following tables and constraints through a linear migration chain from `0039_topic_request_access`:

| Table | Critical persistence rules |
|---|---|
| `term_enrolment` | Student–thesis–term aggregate (`ACTIVE`, `CLOSED`, `EXPIRED`, `CANCELLED`), optimistic `version`, replacement self-links, partial unique one active enrolment per student; `0040_term_enrolment_lifecycle` backfills from Phase 2 attempts and seeds `phase3.deadline_cutover_at`, aborting on inconsistent refs or multiple active groups. |
| `thesis_attempt`, `thesis_term_outcome` | `term_enrolment_id` link (attempt non-null after backfill; outcome optional), transition timestamps/reasons, preserved attempt/outcome uniqueness and active-attempt partial index; `ThesisTermOutcome` remains thesis+term and is not reparented. |
| `submission`, `submission_version`, `file_object` | One submission per attempt; monotonic version number per submission; partial unique active version per submission and one approved version; idempotency key/fingerprint per uploader; one file of each kind (`MANUSCRIPT`/`AUXILIARY`) per version with SHA-256/size/media type/filename and private `storage_key`; no binary content in SQLite/PostgreSQL. `0041_submission_storage_versioning` creates tables/indexes only. |
| `evaluation_scheme`, `rubric`, `rubric_dimension`, `check_result`, `evaluation`, `private_approver_notice`, `exceptional_approval` | Versioned level-specific schemes with seeded active undergraduate/master v1 advisor rubrics and Phase 4 fields null; partial unique active scheme per level; affirmative check type/outcome pairs and optional notes with no evidence columns; one advisor evaluation per version with exact integer hundredths and immutable frozen snapshot; optional notice max 2,500 characters (`page`) frozen at approval; immutable exceptional approval linked to attempt/version with reason/category/prior state/deadline override. `0042_checks_advisor_evaluation` creates and seeds these tables. `0045_review_text_limits` and `0046_text_length_categories` enforce `length(notes) <= 320` (`paragraph`), `length(reason) <= 320` (`paragraph`), and `length(content) BETWEEN 1 AND 2500` (`page`), with rubric/dimension titles at `line` 140 and descriptions at `paragraph` 320. |
| `defence_calendar_event`, `defence_calendar_participant` | <mark class="revision">One event row per attempt with unique `event_key` (`defence-<attempt_id>@tfemngr`), monotonic `revision >= 1`, and `last_modified_at`; one participant row per event/teacher with optional `last_appointment_id`, paired `removed_at`/`removed_revision`, and delete-cascade from the event. `0047_defence_calendar_agenda` creates these tables and backfills latest confirmed/cancelled appointments.</mark> |
| `submission_access_grant`, `submission_access_log` | Active grants per approved version/current committee teacher with the active partial unique guard, one-way revocation history; append-only access log with access kind, role scope, version-status snapshot, actor/file/grant links, and SQLite/PostgreSQL update/delete triggers. `0043_dossier_access_deadlines_reminders` backfills active grants for already-approved versions; no reminder table is added because outbox dedupe/available_at represent scheduled reminders. `0044_co_advisor_and_oversight_access` adds the `co_advisor`, `vicdean_oversight`, and `degree_coordinator_oversight` role scopes and requires null grant linkage for oversight dossier rows while keeping grant linkage for `current_committee` dossier rows. |

Content-addressed files live under `settings.files_root` (`tmp/` and `objects/sha256/<prefix>/<checksum>`) and are included in backup/restore manifests with SHA-256 verification. Fresh/populated migration tests cover upgrade/downgrade paths and metadata parity with `make schema-check`.

## Migrations

- Alembic configuration: `alembic.ini`; migration scripts: `backend/alembic/versions/`.
- Revision identifiers use a zero-padded sequence plus a short name, for example `0001_foundation`, `0002_identity`, `0003_reference_people`, `0004_outbox_email`, `0005_user_locale`, `0006_outbox_request_id`, and `0007_person_identity_scopes`, `0008_mfa_policy`, `0009_user_management_model`, `0010_teacher_role_name`, `0011_user_profiles`, `0012_external_profile_active`, `0013_mfa_account_requirement`, `0014_discard_disabled_profile_roles`, `0015_degree_double_degree`, `0016_topics`, `0017_requests_theses`, `0018_agreement_acceptance`, `0019_registrar_inscription`, `0020_topic_request_closed_reason`, `0021_academic_state_availability` through `0039_topic_request_access`, and `0040_term_enrolment_lifecycle` through <mark class="revision">`0047_defence_calendar_agenda`</mark>.
- Production is forward-only. Downgrades remain available where safe and are covered by tests.
- Application startup calls `require_current_schema()` and refuses to start when the database revision is not exactly the packaged head.
- Apply migrations as a one-off step before starting a new application version:

```bash
alembic -c alembic.ini upgrade head
```

- The Compose `migrate` service runs this command and the development seed before the API and worker start.
- A fresh empty database must reach head with no manual SQL. CI runs that path as part of the backend test suite.
- Schema changes must stay portable across SQLite and PostgreSQL. Keep backend-specific SQL in the database adapter and use Alembic batch mode for SQLite table alterations.

## Seed data

The seed command is:

```bash
python -m backend.cli.seed
```

- It is idempotent: running it twice leaves the same rows and does not bump versions when values are unchanged.
- It repairs a changed foundation value back to the expected synthetic value.
- It refuses to run against a database that is not at the current schema head.
- It contains synthetic foundation settings, reference data, and people records. The demo dataset covers the 2026–2027 academic year, both degree levels, knowledge areas, a defence call, teachers, students, and one external advisor. People records are created without accounts.
- It must never load production personal data.
- Reference and people records are inserted once; teacher area and degree links are repaired when missing. Running the seed repeatedly leaves the same counts (9 reference rows and 5 people rows) and does not bump versions.
- Tests assert idempotency and repair behaviour.

## PostgreSQL replacement path

The replacement is a configuration and migration exercise, not a repository rewrite:

- Keep models, Alembic revisions, and repositories free of `rowid`, `INSERT OR REPLACE`, backend-specific UUID/date functions, and SQLite-only SQL.
- Keep the read/write split behind `Database`; the PostgreSQL adapter can use one pool if the query-only constraint is not needed.
- Run the repository suite against SQLite in CI and add a PostgreSQL smoke profile before treating PostgreSQL as supported for a deployment.
- Cut over with dump/restore plus a short maintenance window; files remain behind the storage port.
