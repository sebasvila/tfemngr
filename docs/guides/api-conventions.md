<div class="revision-legend">

<mark class="revision">New document.</mark> This convention was introduced with WP1 and has no earlier revision.

</div>

<div class="revision-legend">

<mark class="revision">Revision:</mark> highlighted material was added for the WP3 identity baseline. It covers browser sessions, CSRF, authentication gating, and the new error codes.

</div>

<div class="revision-legend">

<mark class="revision">Revision:</mark> highlighted material covers the WP4 reference-data and people baseline and the shared-Person identity amendment. It includes corporate login IDs, Person-backed account projections, scoped coordinator grants, and student registrar user IDs.

</div>

<div class="revision-legend">

<mark class="revision">Revision:</mark> highlighted material was added for the WP5 outbox and email baseline. It covers outbox operations endpoints, asynchronous `202` responses, outbox permissions, and dead-letter recovery.

</div>

<div class="revision-legend">

<mark class="revision">Revision:</mark> highlighted material was added for the WP6 role shell and internationalization baseline. It covers the persisted account locale preference and its authenticated CSRF-protected update.

</div>

<div class="revision-legend">

<mark class="revision">Revision:</mark> highlighted material was added for the WP7 delivery and observability baseline. It covers the internal metrics endpoint, request/actor log correlation, and outbox request IDs.

</div>

<div class="revision-legend">

<mark class="revision">Revision:</mark> optional role assignments are now discarded when a profile is disabled; the retained-role response and confirmation fields are removed.

</div>

# API conventions

**Status:** <mark class="revision">Active for Phase 0 from WP1 and extended for Phase 1 topics/theses. Identity, reference-data, outbox, locale, delivery/observability, topic, request, thesis-agreement, registrar, and topic-policy conventions are implemented.</mark>
**Source of truth:** the generated OpenAPI document at [`docs/openapi.json`](../openapi.json), produced from the FastAPI application.

## Versioning and routes

- Domain endpoints live under `/api/v1`.
- Operational probes stay outside the versioned namespace so container orchestration does not depend on API versioning: `GET /health/live` and `GET /health/ready`.
- <mark class="revision">`GET /api/v1/system/info` requires a fully authenticated superuser; the public landing does not call it and exposes no runtime metadata.</mark>
- <mark class="revision">The API serves OpenAPI at `GET /api/openapi.json` and interactive documentation at `GET /api/docs` only to a fully authenticated superuser. Other accounts receive `403 NOT_AUTHORIZED`; unauthenticated requests receive `401 NOT_AUTHENTICATED`.</mark>
- The OpenAPI document is generated, never hand-edited. `make openapi` regenerates both the document and the typed SPA client.
- `make api-check` fails when either generated artifact differs from the application.

<mark class="revision">Phase 1 adds the following authenticated families: `GET/POST/PATCH /topics`; `GET /topics/form-options`; topic open/disable/re-enable and confidentiality requests; `GET /topic-requests` and accept/reject; `GET /theses/{id}` and agreement accept/withdraw; `GET /confidentiality-requests` and decide; `GET /registrar/tasks`, task detail, complete, and reopen; and `GET/PUT /admin/settings/topic-inactivity`. List endpoints are paginated. Mutations use the session CSRF token; versioned aggregates carry `version` in the body and return `409 STALE_VERSION`. Registrar completion records its external reference and dedupe key transactionally; duplicate confirmations return the existing task/event state.</mark>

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
| `detail` | <mark class="revision">Diagnostic explanation for logs and support. It may contain data-model language and must not be rendered as the SPA's primary user message.</mark> |
| `instance` | Request path that produced the problem. |
| `code` | Stable machine-readable code for clients and tests. |
| `trace_id` | Request ID for logs and support. |
| `errors` | Field-level issues; empty for non-validation problems. |

Validation errors use `VALIDATION_ERROR` and populate `errors` with `field` and `message`. Fields include their location prefix, for example `query.count` or `body.email`.

<mark class="revision">Error-copy boundary: the API owns stable `code`, `status`, `trace_id`, and precise diagnostic text. The UI owns the localized primary message, written from the user's intent and next action. `ProblemAlert` must not render `detail` directly; field `message` values are mapped to localized user guidance, with a generic fallback for unknown messages. Raw detail may appear only in an optional secondary technical disclosure. This is a permanent frontend policy documented in the [frontend style guide](frontend-style-guide.md#error-messages-and-technical-diagnostics).</mark>

### Error codes in Phase 0

| Code | Typical status | Use |
|---|---|---|
| `VALIDATION_ERROR` | 400 / 422 | Malformed request or invalid field. |
| `NOT_AUTHENTICATED` | 401 | Missing or invalid authentication. |
| `NOT_AUTHORIZED` | 403 | Authenticated but not permitted. |
| <mark class="revision">`AUTHENTICATION_FAILED`</mark> | <mark class="revision">401</mark> | <mark class="revision">Email/password or re-authentication check failed; deliberately generic.</mark> |
| <mark class="revision">`ACCOUNT_LOCKED`</mark> | <mark class="revision">429</mark> | <mark class="revision">The account is temporarily locked after repeated failures.</mark> |
| <mark class="revision">`CSRF_INVALID`</mark> | <mark class="revision">403</mark> | <mark class="revision">Missing or mismatched session-bound CSRF token.</mark> |
| <mark class="revision">`MFA_REQUIRED`</mark> | <mark class="revision">403</mark> | <mark class="revision">The session is authenticated but the required TOTP step is incomplete.</mark> |
| <mark class="revision">`MFA_INVALID`</mark> | <mark class="revision">401</mark> | <mark class="revision">The TOTP code is invalid, expired, or the attempt limit was exceeded.</mark> |
| <mark class="revision">`MFA_NOT_REQUIRED`</mark> | <mark class="revision">403</mark> | <mark class="revision">MFA setup is not available because the account is not required to use MFA; student-only accounts are always outside MFA.</mark> |
| <mark class="revision">`PASSWORD_CHANGE_REQUIRED`</mark> | <mark class="revision">403</mark> | <mark class="revision">The account must replace a temporary password before continuing.</mark> |
| <mark class="revision">`PASSWORD_POLICY`</mark> | <mark class="revision">422</mark> | <mark class="revision">The proposed password violates policy; `errors` lists the reasons.</mark> |
| <mark class="revision">`INVALID_TOKEN`</mark> | <mark class="revision">400</mark> | <mark class="revision">An activation or reset token is unknown, expired, or already used.</mark> |
| <mark class="revision">`LAST_SUPERUSER`</mark> | <mark class="revision">409</mark> | <mark class="revision">The operation would remove the last active superuser.</mark> |
| <mark class="revision">`ROLE_NOT_ASSIGNABLE`</mark> | <mark class="revision">403</mark> | <mark class="revision">The actor cannot grant one of the requested roles.</mark> |
| `NOT_FOUND` | 404 | Unknown route or resource. |
| `METHOD_NOT_ALLOWED` | 405 | Unsupported method for a known route. |
| `CONFLICT` | 409 | State or uniqueness conflict. |
| `STALE_VERSION` | 409 | Optimistic-concurrency failure. |
| `RATE_LIMITED` | 429 | Authentication or request-rate limit. |
| `NOT_READY` | 503 | Database or schema is not ready. |
| `INTERNAL_ERROR` | 500 | Unexpected failure; details stay in logs. |

Unhandled exceptions never return stack traces or implementation details. The generic handler logs the exception and returns `INTERNAL_ERROR` with a trace ID.

## Authentication and browser sessions

<div class="revision">

- Authentication endpoints live under `/api/v1/auth`. Person and account administration live under `/api/v1/admin/people`; compatibility account endpoints remain under `/api/v1/admin/users`.
- <mark class="revision">`POST /auth/login` accepts `{"login_id": "...", "password": "..."}`. The corporate `login_id`, not email, is the login identifier. The response body returns the current user, the CSRF token, and `next_step`: `CHANGE_PASSWORD`, `MFA_SETUP`, `MFA_VERIFY`, or `null`.</mark>
- A limited session can read `/auth/session`, log out, change its password, and complete MFA. Other protected endpoints return `403 PASSWORD_CHANGE_REQUIRED` or `403 MFA_REQUIRED` until the required step is complete.
- `tfemngr_session` is HttpOnly; `tfemngr_csrf` is readable by the SPA. Both use `Path=/`, `SameSite=Lax`, and `Secure` in staging/production (or when `TFEM_COOKIE_SECURE=true`).
- Every cookie-authenticated mutation requires `X-CSRF-Token` matching both the readable cookie and the session-bound value in the database. Missing or mismatched values return `403 CSRF_INVALID`.
- <mark class="revision">Unsafe browser requests (`POST`, `PUT`, `PATCH`, `DELETE`) that carry a disallowed `Origin` or `Referer` are rejected with `403 CSRF_INVALID` before mutation handling. Non-browser clients that omit both headers remain supported.</mark>
- Sessions have an absolute lifetime and an idle timeout. Logout revokes the current session; password reset, account disablement, MFA reset, and password change revoke sessions as documented in the repository service. Five invalid TOTP codes revoke the MFA-pending session, and password and MFA failures share the account lockout.
- <mark class="revision">Auth, administration, people, and outbox responses carry `Cache-Control: no-store`.</mark>
- <mark class="revision">`POST /api/v1/auth/password-reset/request` accepts a corporate user ID or corporate email and always returns a generic `204`. For an existing, non-disabled account it sends a one-time first-login/reset link through the outbox. The link is consumed by `POST /api/v1/auth/reset-password`; only token digests are stored. Reuse and expired tokens return `400 INVALID_TOKEN`.</mark>
- <mark class="revision">Every `UserRead` projection includes `login_id`, `person_id`, first name, surname, derived display name, email, optional ID-card number, optional student registrar user ID, `role_grants`, `locale`, `mfa_enabled`, `mfa_required`, `disabled_reason`, `disabled_at`, `access_expires_at`, and both account/person versions. Email is for first-login/reset/notifications; it is not accepted as the login ID.</mark>
- <mark class="revision">`PATCH /api/v1/auth/preferences` with `{"locale":"ca"}` or `{"locale":"en"}` persists the account preference, returns the refreshed `SessionState`, requires the CSRF token, and audits the change as `user.locale_changed`. A limited session may update its locale.</mark>
- <mark class="revision">Superusers and clerk administrators must enrol and verify TOTP before administration. Staff and Teacher accounts use a superuser-controlled per-account requirement; student-only accounts are outside MFA. TOTP secrets are encrypted with a key derived from `TFEM_SECRET_KEY`.</mark>
- <mark class="revision">`PUT /api/v1/admin/people/{person_id}/mfa-requirement` is superuser-only and changes the per-account requirement for eligible Staff/Teacher accounts. `POST /api/v1/admin/users/{id}/reset-mfa` is also superuser-only and clears enrolment without changing the requirement. Both use optimistic account versions; a stale update returns `409 STALE_VERSION`. Student-only and mandatory-role accounts cannot be toggled.</mark>
- <mark class="revision">`GET /api/v1/admin/people` is the person-centric directory. It returns one row per person with relationships, account state, and responsibilities when the actor has `USERS_READ`. `POST /api/v1/admin/people` creates the person, relationship, account, automatic workspace, and first-login email in one transaction. `POST .../{id}/access/disable`, `.../enable`, `.../first-login`, and `.../temporary-password` control the account lifecycle. `temporary-password` is superuser-only; clerks cannot re-enable accounts unless they hold `USERS_MANAGE`. Disabling a Staff or Teacher profile permanently deletes that profile’s optional role assignments and scopes; enabling it restores only the baseline role. `stored_role_grants` and `confirm_retained_roles` no longer exist.</mark>

</div>

## Reference data and people

<div class="revision">

- Reference data lives under `/api/v1/academic-years`, `/api/v1/terms`, `/api/v1/degrees`, `/api/v1/knowledge-areas`, and `/api/v1/defence-calls`. `GET /api/v1/terms/{term_id}/calls` returns the defence-call containers for one term.
- <mark class="revision">People profiles live under `/api/v1/teachers`, `/api/v1/students`, and `/api/v1/external-persons` as compatibility resources. They expose person-backed name/email/ID-card fields and `person_id`; `user_id` is the linked account when one exists. External-person reads deliberately have no account field, and writes cannot assign one. New administration flows use `/api/v1/admin/people`; creating a teacher or student through the compatibility endpoints also provisions the automatic account.</mark>
- Student registrar values use `registrar_user_id`, replacing `registrar_reference`. The registrar ID is unique to students; ID-card numbers are optional and non-unique.</mark>
- Every resource supports list, read, create, and `PATCH`. Lists accept `search`, `status`, `limit`, and `offset`; terms also accept `academic_year_id`, teachers accept `area_id` and `degree_id`, students accept `degree_id`, and defence calls accept `term_id`.
- Updates carry the record's current `version`. A mismatch returns `409 STALE_VERSION`; disabling is a `PATCH` with `status=DISABLED`. There is no generic delete.
- Permissions are `REFERENCE_READ`, `REFERENCE_WRITE`, `PEOPLE_READ`, and `PEOPLE_WRITE`. Superusers and clerk administrators can write; plain clerks can read; teacher, vice-dean, coordinator, and student roles have no foundation read permission in Phase 0.
- Dates are validated against the parent academic year or term. Duplicate codes, duplicate term sequences, multiple ordinary calls in one term, blank required fields, and clearing required fields return `409 CONFLICT` or `422 VALIDATION_ERROR`.
- <mark class="revision">A teacher or student profile links to one `person`, and an account links to at most one person. Account creation for an existing person attaches to that person rather than creating a duplicate. Staff and student/teacher accounts are managed through `/api/v1/admin/users`.</mark>
- <mark class="revision">Role replacement uses `{"grants": [{"role": "...", "degree_ids": [...]}], "version": ...}`. `DEGREE_COORDINATOR` requires at least one active degree; all other roles reject degree scopes. `VICEDEAN` is school-wide.</mark>
- Defence calls are containers only. Creating a call records its deadline and defence period; rooms, slots, blackout dates, and scheduling runs remain Phase 2.

</div>

## Outbox and email operations

<div class="revision">

- Email and other side effects are written to `outbox_event` inside the same transaction as the domain change. The API never sends email inline.
- `POST /api/v1/admin/outbox/test-email` accepts `recipient`, `locale` (`ca` or `en`), and an optional `dedupe_key`. It returns `202 Accepted` with the queued event and a `deduplicated` flag. Reusing a dedupe key returns the existing event and does not enqueue another message.
- `GET /api/v1/admin/outbox/events` returns a paginated operational list with `status`, `event_type`, `limit`, and `offset` filters. `GET /api/v1/admin/outbox/events/{event_id}` includes the JSON payload and recorded email attempts.
- `POST /api/v1/admin/outbox/events/{event_id}/retry` returns a dead-letter event to `PENDING` with additional attempts and audits the manual resend. Retrying a non-dead-letter event returns `409 CONFLICT`.
- Permissions are `OUTBOX_READ` and `OUTBOX_MANAGE`. Superusers and clerk administrators have both; plain clerks and the remaining roles have neither in Phase 0.
- Dead-letter responses expose `last_error` so the operations screen can show a visible reason. Delivery attempts are recorded in `email_delivery` with the provider result or error.
- Outbox events are claimed with a lease. A worker increments `attempts` when it claims an event, retries with exponential backoff after failures, and moves the event to `DEAD_LETTER` after `max_attempts`. Email network I/O happens after the claim transaction commits and before the completion transaction starts.

</div>

## Delivery and observability

<div class="revision">

- `GET /metrics` returns Prometheus text metrics for database reachability, schema currency, outbox backlog, disk capacity, and worker/backup heartbeat ages, plus in-process request counters. It is kept on the internal API network and is deliberately not proxied by the public `web` service.
- API access logs are JSON and include the request ID, route, status, duration, and `actor_user_id` when an authenticated actor was resolved. The client-facing `X-Request-ID` header remains the correlation key.
- Outbox events store the originating request ID. Worker completion/failure logs include both `event_id` and `request_id`, so an API request can be followed into the email delivery path.
- The raw metrics endpoint is operational data, not a versioned business API; its metric names may gain additive fields. It is excluded from OpenAPI.

</div>

## OpenAPI and the SPA client

Generation pipeline:

1. `backend.main:app` produces the OpenAPI 3.1 document.
2. `tools/openapi/build.py` writes the deterministic, sorted `docs/openapi.json`.
3. `openapi-typescript` writes `frontend/src/api/schema.d.ts`.
4. `frontend/src/api/client.ts` wraps the generated types with a small typed fetch client.

Do not edit `docs/openapi.json` or `frontend/src/api/schema.d.ts` by hand. Both are versioned so container builds and CI checks can run without a Python toolchain in the frontend image.

## Headers and future conventions

- Callers send and receive JSON; file endpoints will use multipart in later phases.
- `X-Request-ID` is accepted and echoed as described above.
- Mutating endpoints introduced in later phases will use `Idempotency-Key` where retries are safe, require `If-Match` or an expected version for versioned aggregates, and return `409 STALE_VERSION` with the current representation.
- The CORS allow-list is configured through `TFEM_WEB_ORIGINS`; do not use wildcard origins with credentials.
