
<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 21 | 2026-12-25 | Documented `other_members` on `GET /me/committees`: the other active committee members' teacher id, role, short name, and full name, excluding the calling teacher. | — |
| 20 | 2026-12-25 | Documented `credits`, the snapshotted thesis credit count, on the approved-dossier projection metadata alongside the primary degree code and level. | — |
| 19 | 2026-12-24 | Documented the authenticated teacher duty agenda read and `.ics` download, role context on `/me/defence-appointments`, confirmed-only/duty-only scope, ETag/304, bounded tombstones, and absence of any subscription or feed route. | — |
| 18 | 2026-12-24 | Documented selection-control API contracts: `TOPIC_WRITE` `GET /topics/advisor-options` search/paging and trimmed `/topics/form-options`; search/paging on replacement candidates and target slots; existing `/teachers`/`/students` paging reuse. | — |
| 17 | 2026-12-22 | Documented `ThesisEnrolmentRead` as current-call enrolment metadata (source, call kind/code/name, term/year, confirmation date) without attempt lifecycle status; `ThesisRead.attempts` remains the lifecycle source. | `0958dc5` |
| 16 | 2026-12-22 | Documented nullable `access_log_version_id` on the overview theses read for authorized access-log readers with an active version, batched and side-effect-free. | `6c9c02e` |
| 15 | 2026-12-22 | Documented nullable `dossier_attempt_id` on the overview theses read for authorized oversight dossier discovery and its batched, side-effect-free rules. | `60d35e1` |
| 14 | 2026-12-22 | Documented nullable `original_approver_display_name` on the exceptional-review context alongside the retained `original_approver_teacher_id` audit field. | `1b03ac1` |
| 13 | 2026-12-21 | Documented shared OpenAPI `ProblemDetail`/`ProblemFieldError`/`ErrorCode` components and `$ref` problem responses instead of repeated inline schemas. | — |
| 12 | 2026-12-21 | Documented automatic human-readable `display_filename` on submission/review/dossier/access-log file views and downloads, with `original_filename` retained for provenance. | — |
| 11 | 2026-12-21 | Documented the VICEDEAN-only `exceptional_approval_version_id` overview theses field used for exceptional-approval discovery. | — |
| 10 | 2026-12-21 | Documented co-advisor read-only submission file access and oversight dossier access for `VICEDEAN` and degree-scoped `DEGREE_COORDINATOR`. | — |
| 9 | 2026-12-20 | Documented implemented Phase 3 endpoint families: term-enrolment lifecycle, submissions/files, review/evaluation/approval and exceptional approval, evaluation schemes, dossier/access log, and stable error codes. | — |
| 8 | 2026-12-17 | Documented implemented Phase 2 endpoint families and behaviour: room/slot/blackout and availability administration, registrar singular actions and CSV imports, standing eligibility and enrolment, committees/issues/replacements, scheduling and appointments, and current status. | — |
| 7 | 2026-11-14 | Optional role assignments are discarded when a profile is disabled; the retained-role response and confirmation fields are removed. | — |
| 6 | 2026-11-04 | Added the WP7 delivery and observability baseline: internal metrics endpoint, request/actor log correlation, and outbox request IDs. | — |
| 5 | 2026-11-04 | Added the WP6 role shell and internationalization baseline: persisted account locale preference and its authenticated CSRF-protected update. | — |
| 4 | 2026-11-04 | Added the WP5 outbox and email baseline: outbox operations endpoints, asynchronous `202` responses, outbox permissions, and dead-letter recovery. | — |
| 3 | 2026-11-04 | Added the WP4 reference-data and people baseline and shared-Person identity amendment: corporate login IDs, Person-backed account projections, scoped coordinator grants, and student registrar user IDs. | — |
| 2 | 2026-11-01 | Added the WP3 identity baseline: browser sessions, CSRF, authentication gating, and new error codes. | — |
| 1 | 2026-10-31 | New document. Introduced the API conventions in WP1. | — |

# API conventions

**Status:** Active for Phase 0 from WP1 and extended through Phase 3. Identity, reference data, outbox, locale, delivery/observability, topics/theses, registrar exchange and actions, eligibility/enrolment, committees and replacements, availability/rooms/slots, scheduling, topic-policy, term-enrolment lifecycle, submission storage/versioning, checks and advisor evaluation, approval/exceptional approval, evaluation-scheme administration, dossier/access-log, Phase 3 reminder conventions, and the teacher duty agenda and iCalendar export are implemented.
**Source of truth:** the generated OpenAPI document at [`docs/openapi.json`](../openapi.json), produced from the FastAPI application.

## Versioning and routes

- Domain endpoints live under `/api/v1`.
- Operational probes stay outside the versioned namespace so container orchestration does not depend on API versioning: `GET /health/live` and `GET /health/ready`.
- `GET /api/v1/system/info` requires a fully authenticated superuser; the public landing does not call it and exposes no runtime metadata.
- The API serves OpenAPI at `GET /api/openapi.json` and interactive documentation at `GET /api/docs` only to a fully authenticated superuser. Other accounts receive `403 NOT_AUTHORIZED`; unauthenticated requests receive `401 NOT_AUTHENTICATED`.
- The OpenAPI document is generated, never hand-edited. `make openapi` regenerates both the document and the typed SPA client.
- `make api-check` fails when either generated artifact differs from the application.

Phase 1 adds the following authenticated families: `GET/POST/PATCH /topics`; `GET /topics/form-options`; topic open/disable/re-enable and confidentiality requests; `GET /topic-requests` and accept/reject; `GET /theses/{id}` and agreement accept/withdraw; `GET /confidentiality-requests` and decide; `GET /registrar/tasks`, task detail, and complete; and `GET/PUT /admin/settings/topic-inactivity`. List endpoints are paginated. Mutations use the session CSRF token; versioned aggregates carry `version` in the body and return `409 STALE_VERSION`. Registrar completion records its external reference and dedupe key transactionally; duplicate confirmations return the existing task/event state.


Phase 2 adds these authenticated families:

- **Availability and scheduling reference data:** `GET/POST/PATCH /rooms`; `GET/POST /defence-calls/{call_id}/slot-patterns`; `GET /defence-calls/{call_id}/slots`; `GET/POST /defence-calls/{call_id}/blackouts` and `POST /defence-calls/{call_id}/blackouts/{blackout_id}/release`; `GET/POST /teacher-availability-exclusions`, `GET/PATCH .../{exclusion_id}`, and `GET /me/teacher-availability-exclusions`; per-call parameters on `PATCH /defence-calls/{call_id}`.
- **Registrar exchange and actions:** `GET /registrar/import-templates`, template download and header, `GET/POST /registrar/imports`, batch detail/apply/discard/errors, candidate CSV downloads, `GET /registrar/theses/{thesis_id}/actions`, `POST /registrar/theses/{thesis_id}/eligibility`, `POST /registrar/theses/{thesis_id}/enrolment-confirmations`, and `POST /registrar/theses/{thesis_id}/uninscription`. Singular and bulk consignations share domain commands; corrections are singular-only.
- **Eligibility and enrolment:** `POST /terms/{term_id}/eligibility-runs`, `GET /eligibility`, `GET /me/term-calendar`, `GET /theses/{thesis_id}/attempts`, `GET /attempts/{attempt_id}`, and `POST /attempts/{attempt_id}/cancel`. Attempts are created only by confirmed enrolment; standing eligibility has no term scope and an additional call uses a new attempt.
- **Committees and replacements:** `POST/GET /defence-calls/{call_id}/committee-runs`, `GET /committee-runs/{run_id}`, `GET /committee-calls`, `GET /committee-console`, `GET /defence-calls/{call_id}/committees`, `GET /committees/{committee_id}`, `GET /me/committees`, `POST /committees/{committee_id}/issues`, `GET /committee-issues`, `POST /committee-issues/{issue_id}/accept` and `/dismiss`, `GET /committees/{committee_id}/replacement-candidates`, `POST /committees/{committee_id}/replacements`, and `GET /committee-replacements` with detail/retry/reject. <mark class="revision">`GET /me/committees` includes `other_members` with each other active committee member's `teacher_id`, `role`, `short_name`, and `full_name`, excluding the calling teacher where applicable.</mark>
- **Scheduling and appointments:** `POST/GET /defence-calls/{call_id}/scheduling-runs`, `GET /scheduling-runs/{run_id}`, `POST /scheduling-runs/{run_id}/confirm`, `GET /scheduling-console`, `GET /defence-calls/{call_id}/appointments`, `GET /me/defence-appointments`, and `POST /defence-appointments/{appointment_id}/confirm`, `/move`, `/reschedule`, `/cancel`, plus `GET /defence-appointments/{appointment_id}/target-slots`.
- **Oversight:** `GET /tfe-overview/topics`, `/theses`, and `/committee-defence` with per-thesis history. Lists are paginated; overlays such as `committee-console` and `scheduling-console` provide the initial call/room panels without a request waterfall.

Phase 3 adds these authenticated families:

- **Term enrolment and attempts:** `GET /me/term-calendar` now uses `additional_call_eligible_at` only (Q-012); `GET /theses/{thesis_id}/term-enrolments`, `GET /term-enrolments/{term_enrolment_id}`, `POST /term-enrolments/{term_enrolment_id}/remove`, and `POST /term-enrolments/{term_enrolment_id}/replace` expose lifecycle history and privileged `CLERK_ADMIN`/`SUPERUSER` corrections with mandatory reason and expected version. Existing attempt reads/cancel remain compatible and include transition timestamps/reasons and `term_enrolment_id`. `GET /theses/{id}` and `GET /my-thesis` expose `enrolment` as current-call enrolment metadata (`attempt_id`, `source`, `enrolment_confirmed_at`, `call_code`, `call_name`, `call_kind`, `term_code`, `term_name`, `academic_year_code`) without attempt lifecycle status; the full `attempts` history remains the sole source of `ThesisAttemptStatus`.
- **Submissions and files:** `POST /attempts/{attempt_id}/submissions` accepts streamed multipart `manuscript` (mandatory PDF), optional `auxiliary` (`.zip`/`.tar.gz`/`.tgz`), optional `expected_active_version_id`, and required `Idempotency-Key`; new versions return `201`, replay/content-dedupe returns `200` with `replayed=true`. Reads: `GET /attempts/{attempt_id}/submission`, `GET /submissions/{submission_id}`, `GET /submissions/{submission_id}/versions`, `GET /submission-versions/{version_id}`, and streamed authorized download `GET /submission-versions/{version_id}/files/{file_kind}` (`MANUSCRIPT`/`AUXILIARY`). Validation failures create no active version and leave the previous active version unchanged; `storage_key` is never exposed. File reads (including review, dossier, and access-log file rows) carry a `display_filename` derived from the student, truncated thesis title, call, version, and validated extension (ASCII-safe, at most 100 characters), alongside the immutable `original_filename`; streamed downloads use `display_filename` in `Content-Disposition`. Internal teacher co-advisors (`SUBMISSION_CO_ADVISOR_READ`) also read metadata and download active/prior versions read-only without review, approval, or dossier rights; operational roles remain denied raw file content.
- **Checks, advisor evaluation, and review:** `POST /submission-versions/{version_id}/checks`; `PUT /submission-versions/{version_id}/evaluation`; `POST /submission-versions/{version_id}/evaluation/submit`; `PUT /submission-versions/{version_id}/private-notice`; `GET /approver/submissions`; `GET /submission-versions/{version_id}/review`; and `POST /submission-versions/{version_id}/approve` (current internal approver, strictly before deadline). Checks are affirmative declarations only, with no evidence file/report/external-reference field or endpoint; advisor evaluation and optional notice freeze at approval; there is no request-changes action, not-approved decision, reversal, or reopen.
- **Exceptional Academic Administration approval:** `GET /submission-versions/{version_id}/exceptional-review` and `POST /submission-versions/{version_id}/exceptional-approval` are `VICEDEAN`-only, with mandatory reason/category, reuse of valid current-approver records, later-attempt guard, `UNDER_REVIEW`/`EXPIRED` eligibility, deadline override/audit, and the same freeze/lock/no-reversal path. `GET /tfe-overview/theses` includes nullable `exceptional_approval_version_id` only for eligible displayed attempts when the caller is `VICEDEAN` with `SUBMISSION_EXCEPTIONAL_APPROVAL`; all other roles receive `null`, and the field carries no private review content. The exceptional-review read keeps `original_approver_teacher_id` for audit and adds nullable `original_approver_display_name` resolved from the linked teacher/person for display.
- **Evaluation schemes:** `GET /evaluation-schemes`, `GET /evaluation-schemes/{scheme_id}`, `POST /admin/evaluation-schemes`, `PATCH /admin/evaluation-schemes/{scheme_id}`, and `POST /admin/evaluation-schemes/{scheme_id}/activate`; draft-only edits/activation, one active scheme per level, immutable active/retired versions, and the bilingual `/admin/evaluation-schemes` admin UI.
- **Dossier, access grants, and access log:** `GET /attempts/{attempt_id}/dossier`, `GET /attempts/{attempt_id}/dossier/files/{file_kind}`, `GET /defence-appointments/{appointment_id}/dossier`, `GET /defence-appointments/{appointment_id}/dossier/files/{file_kind}`, and `GET /submission-versions/{version_id}/access-log` (paginated/filterable, `VICEDEAN`/`CLERK_ADMIN`/`SUPERUSER` only; file rows include `display_filename` plus the preserved `original_filename`). Dossier reads require current committee membership and an active `SubmissionAccessGrant` or, for approved versions, the read-only oversight path (`VICEDEAN` for all degrees with `vicdean_oversight` scope; `DEGREE_COORDINATOR` within active degree scopes with `degree_coordinator_oversight` scope; no grant required); they expose approved version/file metadata, frozen private-notice content, current committee, and available appointment details, never checks, advisor evaluation, exceptional reason, superseded versions, full Phase 4 defence-act results/evaluations, or storage keys. `GET /tfe-overview/theses` exposes nullable `dossier_attempt_id` only for authorized oversight rows (`VICEDEAN` or in-scope `DEGREE_COORDINATOR`) whose displayed attempt has an approved version and active committee; the read is batched and writes no access-log or audit row and exposes no dossier content. It also exposes nullable `access_log_version_id` only when the caller holds `SUBMISSION_ACCESS_LOG_READ` (`VICEDEAN`, `CLERK_ADMIN`, `SUPERUSER`) and the displayed attempt has a submission with an active version; all other roles and rows without an active version receive `null`. The lookup shares the bounded overview batch reads, writes no access-log or audit row, and exposes no file content, private notice, checks, or evaluation. The dossier projection also carries `credits`, the snapshotted thesis credits, for display with the primary degree code and level.
- **Reminders and notifications:** submission upload/approval/dossier/expiry notifications and deadline/review reminders are queued through the existing transactional outbox with dedupe keys; they are not HTTP mutation endpoints. Mutations retain CSRF/full-session, audit, transactional outbox, and RFC 9457 conventions.
- **Teacher duty agenda and iCalendar export:** `GET /api/v1/me/defence-agenda` returns the caller's confirmed teacher-duty appointments in the upcoming plus past-30-days window, paginated (`items`, `total`, `limit`, `offset`) and ordered chronologically, with `attempt_id`, `role_kind` (`COMMITTEE` or `SUPERVISION`), `role`, and `is_past`. Scope is committee service plus theses with an existing `ADVISOR`, `CO_ADVISOR`, or `TUTOR` relationship; provisional appointments are excluded. A dual-profile teacher/student receives teacher-duty scope only, excluding their own student defence; students receive an empty agenda. `GET /api/v1/me/defence-appointments` adds the same role context and applies the same teacher-duty-only scope when the caller has a teacher profile. `GET /api/v1/me/defence-agenda.ics` requires the same authenticated `SCHEDULING_READ` session and returns a deterministic RFC 5545 `text/calendar` attachment (`tfe-duty-agenda.ics`) with stable per-defence UID, monotonic `SEQUENCE`, school-timezone-serialized UTC times, bounded `STATUS:CANCELLED` tombstones, and `ETag`/`If-None-Match` returning `304`. Both endpoints are session-authenticated; there is no subscription, feed, capability URL, or token route.
- **Selection-control support:** `GET /api/v1/topics/advisor-options` requires `TOPIC_WRITE`, accepts required `group=teacher|external`, optional `search` (up to 200 characters), `limit` (1–100, default 20), and `offset`, and returns `items`, `total`, `limit`, and `offset`. Teacher results stay active and exclude the calling teacher; external results stay active and search name, email, and organisation; each item carries `id`, `display_name`, `email`, `organisation`, and `degree_ids` as applicable. `GET /api/v1/topics/form-options` no longer embeds the unbounded `coadvisor_teachers` or `external_persons` lists. `GET /api/v1/committees/{committee_id}/replacement-candidates` adds optional `search`, `limit` (1–100, default 20), and `offset`, preserving existing eligibility/mode rules and returning `total`. `GET /api/v1/defence-appointments/{appointment_id}/target-slots` adds optional `slot_date` and `limit` (1–100, default 100) and `offset`, preserving candidate-slot eligibility and returning `total`, `limit`, and `offset`. Existing `/teachers` and `/students` list search/paging contracts are reused unchanged.

## Request IDs

Every request receives a request ID:

- A caller-supplied `X-Request-ID` is preserved when it matches `^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$`.
- Otherwise the API generates a UUIDv7.
- The value is returned in the `X-Request-ID` response header and included in application logs.
- Problem responses expose the same value as `trace_id`.

The SPA does not need to generate request IDs. Reverse proxies may supply one for correlation across systems.

## Errors

Errors use RFC 9457 problem details with `Content-Type: application/problem+json`. Example:

```json
{
  "type": "urn:tfemngr:problem:not-found",
  "title": "Not Found",
  "status": 404,
  "detail": "Not Found",
  "instance": "/api/v1/missing",
  "code": "NOT_FOUND",
  "trace_id": "0192f0c4-2f2a-7c3a-9e5e-4b5f2c8f0f31",
  "errors": []
}
```

Fields:

| Field | Meaning |
|---|---|
| `type` | Stable URI identifying the problem class. |
| `title` | Short human-readable summary; safe to show in a generic error page. |
| `status` | HTTP status code. |
| `detail` | Diagnostic explanation for logs and support. It may contain data-model language and must not be rendered as the SPA's primary user message. |
| `instance` | Request path that produced the problem. |
| `code` | Stable machine-readable code for clients and tests. |
| `trace_id` | Request ID for logs and support. |
| `errors` | Field-level issues; empty for non-validation problems. |

Validation errors use `VALIDATION_ERROR` and populate `errors` with `field` and `message`. Fields include their location prefix, for example `query.count` or `body.email`.

Error-copy boundary: the API owns stable `code`, `status`, `trace_id`, and precise diagnostic text. The UI owns the localized primary message, written from the user's intent and next action. `ProblemAlert` must not render `detail` directly; field `message` values are mapped to localized user guidance, with a generic fallback for unknown messages. Raw detail may appear only in an optional secondary technical disclosure. This is a permanent frontend policy documented in the [frontend style guide](frontend-style-guide.md#error-messages-and-technical-diagnostics).

### Error codes in Phase 0

| Code | Typical status | Use |
|---|---|---|
| `VALIDATION_ERROR` | 400 / 422 | Malformed request or invalid field. |
| `NOT_AUTHENTICATED` | 401 | Missing or invalid authentication. |
| `NOT_AUTHORIZED` | 403 | Authenticated but not permitted. |
| `AUTHENTICATION_FAILED` | 401 | Email/password or re-authentication check failed; deliberately generic. |
| `ACCOUNT_LOCKED` | 429 | The account is temporarily locked after repeated failures. |
| `CSRF_INVALID` | 403 | Missing or mismatched session-bound CSRF token. |
| `MFA_REQUIRED` | 403 | The session is authenticated but the required TOTP step is incomplete. |
| `MFA_INVALID` | 401 | The TOTP code is invalid, expired, or the attempt limit was exceeded. |
| `MFA_NOT_REQUIRED` | 403 | MFA setup is not available because the account is not required to use MFA; student-only accounts are always outside MFA. |
| `PASSWORD_CHANGE_REQUIRED` | 403 | The account must replace a temporary password before continuing. |
| `PASSWORD_POLICY` | 422 | The proposed password violates policy; `errors` lists the reasons. |
| `INVALID_TOKEN` | 400 | An activation or reset token is unknown, expired, or already used. |
| `LAST_SUPERUSER` | 409 | The operation would remove the last active superuser. |
| `ROLE_NOT_ASSIGNABLE` | 403 | The actor cannot grant one of the requested roles. |
| `NOT_FOUND` | 404 | Unknown route or resource. |
| `METHOD_NOT_ALLOWED` | 405 | Unsupported method for a known route. |
| `CONFLICT` | 409 | State or uniqueness conflict. |
| `STALE_VERSION` | 409 | Optimistic-concurrency failure. |
| `RATE_LIMITED` | 429 | Authentication or request-rate limit. |
| `NOT_READY` | 503 | Database or schema is not ready. |
| `INTERNAL_ERROR` | 500 | Unexpected failure; details stay in logs. |

### Error codes in Phase 3

| Code | Typical status | Use |
|---|---|---|
| `ACTIVE_TERM_ENROLMENT_EXISTS` | 409 | Student already has another active term enrolment. |
| `ACTIVE_TERM_ENROLMENT_REQUIRED` | 409 | Additional-call attempt needs an active term enrolment. |
| `TERM_ENROLMENT_CORRECTION_BLOCKED` | 409 | Enrolment correction blocked by status or existing committee/appointment. |
| `TERM_ENROLMENT_REPLACEMENT_CONFLICT` | 409 | Replacement enrolment conflicts with existing active scope. |
| `APPROVAL_DEADLINE_PASSED` | 409 | Normal approval at or after the submission deadline. |
| `ATTEMPT_TRANSITION_INVALID` | 409 | Attempt state does not allow the requested transition. |
| `EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS` | 409 | Exceptional approval target is not the current attempt. |
| `ATTEMPT_CLOSED`, `STALE_ATTEMPT` | 409 | Closed/expired attempt or optimistic attempt conflict. |
| `SUBMISSION_LOCKED` | 409 | Submission already approved/locked or review frozen. |
| `SUBMISSION_DEADLINE_PASSED` | 409 | Upload/check review attempted at or after deadline. |
| `ATTEMPT_NOT_SUBMITTABLE` | 409 | Upload attempted on a non-submittable attempt state. |
| `IDEMPOTENCY_KEY_CONFLICT` | 409 | Same idempotency key reused with a different request fingerprint. |
| `SUBMISSION_FILE_TOO_LARGE` | 413 | Streamed file exceeds configured per-file limit. |
| `SUBMISSION_FILE_TYPE_NOT_ALLOWED` | 415 | File extension/declared media type not allowed. |
| `SUBMISSION_VALIDATION_FAILED` | 422 | Missing/duplicate/empty/invalid file structure or signature. |
| `SUBMISSION_FILE_INTEGRITY_ERROR` | 500 | Stored object missing or size/checksum mismatch. |
| `SUBMISSION_STORAGE_UNAVAILABLE` | 503 | Storage port/filesystem temporarily unavailable. |
| `SUBMISSION_REVIEW_INCOMPLETE` | 409 | Required checks/evaluation missing or invalid for approval. |
| `EXCEPTIONAL_APPROVAL_NOT_ELIGIBLE` | 409 | Target does not satisfy exceptional-approval rules. |
| `PRIVATE_NOTICE_EXISTS` | 409 | Exceptional request attempted to replace a reusable draft notice. |
| `NO_ACTIVE_EVALUATION_SCHEME` | 409 | No active scheme for the thesis level. |
| `EVALUATION_SCHEME_NOT_EDITABLE`, `EVALUATION_SCHEME_INCOMPLETE` | 409 | Active/retired scheme mutation or incomplete activation. |
| `SUBMISSION_VERSION_NOT_ACTIVE` | 409 | Review action targets a superseded version. |
| `REVIEW_RECORD_ALREADY_EXISTS` | 409 | Exceptional path attempted to replace a reusable record. |
| `SUBMISSION_DOSSIER_NOT_AVAILABLE` | 404 | Attempt has no approved dossier/version. |

Unhandled exceptions never return stack traces or implementation details. The generic handler logs the exception and returns `INTERNAL_ERROR` with a trace ID.

## Authentication and browser sessions


- Authentication endpoints live under `/api/v1/auth`. Person and account administration live under `/api/v1/admin/people`; compatibility account endpoints remain under `/api/v1/admin/users`.
- `POST /auth/login` accepts `{"login_id": "...", "password": "..."}`. The corporate `login_id`, not email, is the login identifier. The response body returns the current user, the CSRF token, and `next_step`: `CHANGE_PASSWORD`, `MFA_SETUP`, `MFA_VERIFY`, or `null`.
- A limited session can read `/auth/session`, log out, change its password, and complete MFA. Other protected endpoints return `403 PASSWORD_CHANGE_REQUIRED` or `403 MFA_REQUIRED` until the required step is complete.
- `tfemngr_session` is HttpOnly; `tfemngr_csrf` is readable by the SPA. Both use `Path=/`, `SameSite=Lax`, and `Secure` in staging/production (or when `TFEM_COOKIE_SECURE=true`).
- Every cookie-authenticated mutation requires `X-CSRF-Token` matching both the readable cookie and the session-bound value in the database. Missing or mismatched values return `403 CSRF_INVALID`.
- Unsafe browser requests (`POST`, `PUT`, `PATCH`, `DELETE`) that carry a disallowed `Origin` or `Referer` are rejected with `403 CSRF_INVALID` before mutation handling. Non-browser clients that omit both headers remain supported.
- Sessions have an absolute lifetime and an idle timeout. Logout revokes the current session; password reset, account disablement, MFA reset, and password change revoke sessions as documented in the repository service. Five invalid TOTP codes revoke the MFA-pending session, and password and MFA failures share the account lockout.
- Auth, administration, people, and outbox responses carry `Cache-Control: no-store`.
- `POST /api/v1/auth/password-reset/request` accepts a corporate user ID or corporate email and always returns a generic `204`. For an existing, non-disabled account it sends a one-time first-login/reset link through the outbox. The link is consumed by `POST /api/v1/auth/reset-password`; only token digests are stored. Reuse and expired tokens return `400 INVALID_TOKEN`.
- Every `UserRead` projection includes `login_id`, `person_id`, first name, surname, derived display name, email, optional ID-card number, optional student registrar user ID, `role_grants`, `locale`, `mfa_enabled`, `mfa_required`, `disabled_reason`, `disabled_at`, `access_expires_at`, and both account/person versions. Email is for first-login/reset/notifications; it is not accepted as the login ID.
- `PATCH /api/v1/auth/preferences` with `{"locale":"ca"}` or `{"locale":"en"}` persists the account preference, returns the refreshed `SessionState`, requires the CSRF token, and audits the change as `user.locale_changed`. A limited session may update its locale.
- Superusers and clerk administrators must enrol and verify TOTP before administration. Staff and Teacher accounts use a superuser-controlled per-account requirement; student-only accounts are outside MFA. TOTP secrets are encrypted with a key derived from `TFEM_SECRET_KEY`.
- `PUT /api/v1/admin/people/{person_id}/mfa-requirement` is superuser-only and changes the per-account requirement for eligible Staff/Teacher accounts. `POST /api/v1/admin/users/{id}/reset-mfa` is also superuser-only and clears enrolment without changing the requirement. Both use optimistic account versions; a stale update returns `409 STALE_VERSION`. Student-only and mandatory-role accounts cannot be toggled.
- `GET /api/v1/admin/people` is the person-centric directory. It returns one row per person with relationships, account state, and responsibilities when the actor has `USERS_READ`. `POST /api/v1/admin/people` creates the person, relationship, account, automatic workspace, and first-login email in one transaction. `POST .../{id}/access/disable`, `.../enable`, `.../first-login`, and `.../temporary-password` control the account lifecycle. `temporary-password` is superuser-only; clerks cannot re-enable accounts unless they hold `USERS_MANAGE`. Disabling a Staff or Teacher profile permanently deletes that profile’s optional role assignments and scopes; enabling it restores only the baseline role. `stored_role_grants` and `confirm_retained_roles` no longer exist.


## Reference data and people


- Reference data lives under `/api/v1/academic-years`, `/api/v1/terms`, `/api/v1/degrees`, `/api/v1/knowledge-areas`, and `/api/v1/defence-calls`. `GET /api/v1/terms/{term_id}/calls` returns the defence-call containers for one term.
- People profiles live under `/api/v1/teachers`, `/api/v1/students`, and `/api/v1/external-persons` as compatibility resources. They expose person-backed name/email/ID-card fields and `person_id`; `user_id` is the linked account when one exists. External-person reads deliberately have no account field, and writes cannot assign one. New administration flows use `/api/v1/admin/people`; creating a teacher or student through the compatibility endpoints also provisions the automatic account.
- Student registrar values use `registrar_user_id`, replacing `registrar_reference`. The registrar ID is unique to students; ID-card numbers are optional and non-unique.
- Every resource supports list, read, create, and `PATCH`. Lists accept `search`, `status`, `limit`, and `offset`; terms also accept `academic_year_id`, teachers accept `area_id` and `degree_id`, students accept `degree_id`, and defence calls accept `term_id`.
- Updates carry the record's current `version`. A mismatch returns `409 STALE_VERSION`; disabling is a `PATCH` with `status=DISABLED`. There is no generic delete.
- Permissions are `REFERENCE_READ`, `REFERENCE_WRITE`, `PEOPLE_READ`, and `PEOPLE_WRITE`. Superusers and clerk administrators can write; plain clerks can read; teacher, vice-dean, coordinator, and student roles have no foundation read permission in Phase 0.
- Dates are validated against the parent academic year or term. Duplicate codes, duplicate term sequences, multiple ordinary calls in one term, blank required fields, and clearing required fields return `409 CONFLICT` or `422 VALIDATION_ERROR`.
- A teacher or student profile links to one `person`, and an account links to at most one person. Account creation for an existing person attaches to that person rather than creating a duplicate. Staff and student/teacher accounts are managed through `/api/v1/admin/users`.
- Role replacement uses `{"grants": [{"role": "...", "degree_ids": [...]}], "version": ...}`. `DEGREE_COORDINATOR` requires at least one active degree; all other roles reject degree scopes. `VICEDEAN` is school-wide.
- Defence calls belong to a term and carry their enrolment window, submission deadline, defence period, and optional per-call `K`, concurrency, solver, and issue-cutoff settings. Rooms, slot patterns/generated slots, blackouts, availability exclusions, scheduling runs, and appointments are implemented through their own families below.


## Outbox and email operations


- Email and other side effects are written to `outbox_event` inside the same transaction as the domain change. The API never sends email inline.
- `POST /api/v1/admin/outbox/test-email` accepts `recipient`, `locale` (`ca` or `en`), and an optional `dedupe_key`. It returns `202 Accepted` with the queued event and a `deduplicated` flag. Reusing a dedupe key returns the existing event and does not enqueue another message.
- `GET /api/v1/admin/outbox/events` returns a paginated operational list with `status`, `event_type`, `limit`, and `offset` filters. `GET /api/v1/admin/outbox/events/{event_id}` includes the JSON payload and recorded email attempts.
- `POST /api/v1/admin/outbox/events/{event_id}/retry` returns a dead-letter event to `PENDING` with additional attempts and audits the manual resend. Retrying a non-dead-letter event returns `409 CONFLICT`.
- Permissions are `OUTBOX_READ` and `OUTBOX_MANAGE`. Superusers and clerk administrators have both; plain clerks and the remaining roles have neither in Phase 0.
- Dead-letter responses expose `last_error` so the operations screen can show a visible reason. Delivery attempts are recorded in `email_delivery` with the provider result or error.
- Outbox events are claimed with a lease. A worker increments `attempts` when it claims an event, retries with exponential backoff after failures, and moves the event to `DEAD_LETTER` after `max_attempts`. Email network I/O happens after the claim transaction commits and before the completion transaction starts.


## Delivery and observability


- `GET /metrics` returns Prometheus text metrics for database reachability, schema currency, outbox backlog, disk capacity, and worker/backup heartbeat ages, plus in-process request counters. It is kept on the internal API network and is deliberately not proxied by the public `web` service.
- API access logs are JSON and include the request ID, route, status, duration, and `actor_user_id` when an authenticated actor was resolved. The client-facing `X-Request-ID` header remains the correlation key.
- Outbox events store the originating request ID. Worker completion/failure logs include both `event_id` and `request_id`, so an API request can be followed into the email delivery path.
- The raw metrics endpoint is operational data, not a versioned business API; its metric names may gain additive fields. It is excluded from OpenAPI.


## OpenAPI and the SPA client

Generation pipeline:

1. `backend.main:app` produces the OpenAPI 3.1 document.
2. `tools/openapi/build.py` writes the deterministic, sorted `docs/openapi.json`.
3. `openapi-typescript` writes `frontend/src/api/schema.d.ts`.
4. `frontend/src/api/client.ts` wraps the generated types with a small typed fetch client.

Do not edit `docs/openapi.json` or `frontend/src/api/schema.d.ts` by hand. Both are versioned so container builds and CI checks can run without a Python toolchain in the frontend image.

- Problem responses reference the reusable `components.schemas.ProblemDetail` component through `#/components/schemas/ProblemDetail` instead of repeating the inline schema on every operation and status. `ProblemDetail` references the shared `ProblemFieldError` and `ErrorCode` components, which are registered during application OpenAPI generation; the operation-level media type and custom response descriptions (such as health `503` and system-info `500`) remain on the individual responses. `components.responses` deduplication is deferred.

## Headers and future conventions

- JSON is the default transport; registrar CSV uploads and submission uploads use multipart (`Idempotency-Key` is required for submission upload), and downloads stream through authorized endpoints.
- `X-Request-ID` is accepted and echoed as described above.
- Mutating endpoints introduced in later phases will use `Idempotency-Key` where retries are safe, require `If-Match` or an expected version for versioned aggregates, and return `409 STALE_VERSION` with the current representation.
- The CORS allow-list is configured through `TFEM_WEB_ORIGINS`; do not use wildcard origins with credentials.
