<div class="revision-legend">

<mark class="revision">New document.</mark> This security baseline was introduced with WP8 and has no previous revision.

</div>

<div class="revision-legend">

<mark class="revision">Revision:</mark> the authorization section now links to the current authorization-model guide, includes the foundation-settings write permission, and records the host-only break-glass MFA recovery path and its residual risk.

</div>

# Security and quality baseline

**Date:** <mark class="revision">2026-11-04</mark>
**Scope:** <mark class="revision">Phase 0 foundation and Phase 1 topics/theses, including identity, sessions, roles, topic and thesis object-level authorization, registrar operations, administration, reference data, people, outbox, email, containers, and operational surfaces.</mark>
**Status:** <mark class="revision">Baseline accepted for Phase 0 and extended for Phase 1; revisit at each phase handover and whenever a dependency or base image changes.</mark>

## 1. Assets and trust boundaries

Protected assets:

- Account credentials, MFA secrets, session tokens, CSRF tokens, and first-login/reset tokens.
- Audit history and academic reference/people records.
- Outbox payloads, delivery attempts, and backups.
- The SQLite database, reserved file volume, backups, and TLS private key.
- Administrative capabilities: bootstrap, role assignment, account disablement and re-enablement, <mark class="revision">superuser-only in-app MFA reset, per-account MFA requirement changes, host-only break-glass MFA recovery, temporary-password fallback, and reference/people mutation, and outbox resend</mark>.

Trust boundaries:

- Browser ↔ TLS reverse proxy.
- Reverse proxy ↔ internal API network.
- API ↔ SQLite and the reserved file volume.
- Worker ↔ SMTP provider.
- Backup sidecar ↔ live data volumes and backup volume.
- Operator ↔ Docker/Compose host and secret store.

The API is not published to the host; only the unprivileged web edge is exposed.

## 2. Threat review and controls

| Threat | Control | Evidence |
|---|---|---|
| Credential stuffing / brute force | <mark class="revision">Per-login-ID sliding-window limiter, per-account lockout, identical generic failure response</mark> | `test_login_rate_limit`, `test_account_lockout_and_successful_login`, `test_rate_limiter_window` |
| Session theft via JavaScript | HttpOnly session cookie; opaque random token stored only as SHA-256 | `test_session_cookie_flags_and_csrf_cookie_is_readable` |
| CSRF on cookie-authenticated mutation | Session-bound double-submit token required on every mutation; unsafe browser requests must also name an allowed `Origin`/`Referer` | Matrix and identity/reference/outbox tests; `test_cross_origin_unsafe_request_is_rejected`; `require_permission_mutation` |
| Privilege escalation | <mark class="revision">Code-defined permission matrix and degree-scoped coordinator assignments; clerk admins cannot manage superusers or clerk admins; only superusers grant sensitive roles; global roles cannot carry degree scopes</mark> | `test_role_permissions_and_last_superuser_guard`, `test_authorization_matrix`, <mark class="revision">scope validation tests</mark> |
| Orphaning the system | Last active superuser cannot be disabled or lose the role | `test_role_permissions_and_last_superuser_guard` |
| Stolen MFA device | <mark class="revision">A superuser can reset MFA and revoke sessions; the requirement is unchanged, so the next login re-enters setup when MFA is still required. If the only active superuser is locked out, a designated host operator may use the audited break-glass CLI described in the <a href="../operations/mfa-recovery-break-glass.md">MFA recovery runbook</a>.</mark> | Identity tests, admin UI, and break-glass recovery tests |
| TOTP secret exposure | Fernet encryption with a key derived from `TFEM_SECRET_KEY`; no plaintext in responses | `test_mfa_secret_is_encrypted_at_rest`, projection security test |
| Password guessing via MFA path | Password and TOTP failures share account failure state; five TOTP failures revoke the pending session | `test_mfa_verification_and_attempt_limit`, lockout tests |
| <mark class="revision">MFA scope bypass</mark> | <mark class="revision">Superusers and clerk administrators are mandatory; staff and teachers use a superuser-controlled per-account requirement; student-only accounts are outside MFA and have no MFA UI; self-enable and self-disable are rejected.</mark> | <mark class="revision">MFA account-requirement and role/profile tests</mark> |
| <mark class="revision">First-login link abuse</mark> | <mark class="revision">Generic reset response, rate limiting, one-time tokens stored as digests, short expiry, outbox delivery, and no reset for disabled accounts.</mark> | <mark class="revision">Directory and password-reset tests</mark> |
| <mark class="revision">Dormant student access</mark> | <mark class="revision">TFE access expiry disables the account and revokes sessions; re-enablement clears the password and starts a fresh first-login flow.</mark> | <mark class="revision">`test_expired_student_access...` and directory access tests</mark> |
| <mark class="revision">Clerk-admin account misuse</mark> | <mark class="revision">Clerk administrators can only manage non-sensitive accounts; plain clerks cannot manage accounts or re-enable students.</mark> | <mark class="revision">Directory permission tests</mark> |
| Admin endpoint abuse | Read/manage permissions plus target-role checks; mutations require CSRF | `test_role_permissions_and_last_superuser_guard`, matrix |
| Unauthorized foundation reads/writes | Explicit `REFERENCE_*` and `PEOPLE_*` permissions on every route and service | `test_authorization_matrix`, `test_reference_and_people_permissions` |
| Unauthorized outbox/account access | `OUTBOX_*`, `USERS_*`, and `ROLES_*` permissions; outbox/account UI hidden for non-admin roles | Matrix, `test_worker_loop_dispatches_test_email_and_permissions` |
| SQL injection / unsafe raw SQL | SQLAlchemy parameter binding; raw SQL limited to migration/test infrastructure | Code review; persistence tests |
| Stored secret leakage in logs | Logs contain IDs, routes, status, and actor references, never passwords, TOTP secrets, or CSRF/session tokens | Logging review and correlation tests |
| Error detail leakage | RFC 9457 problem details with safe messages; unexpected errors log stack traces server-side only | `test_unexpected_error_does_not_leak_details` |
| Cross-origin browser abuse | Explicit CORS allow-list; credentials only for configured origins | `test_cors_allow_list_allows_configured_origin_and_rejects_other_origins`; Compose smoke |
| Clickjacking / MIME sniffing / transport downgrade | CSP, frame denial, MIME-sniff prevention, HSTS, referrer and permissions policy | `test_reverse_proxy_security_configuration_is_present`; Compose smoke |
| Public metrics exposure | `/metrics` is internal API-only and explicitly returns `404` at the public edge | Compose smoke and Nginx configuration |
| Stale schema or lost database | Readiness checks database and exact schema; backups verified before restore | `test_readiness_fails_when_database_is_unavailable`, `test_readiness_fails_when_schema_is_stale`, backup tests |
| Duplicate/lost email side effects | Transactional outbox, dedupe key, delivery attempts, retry, dead-letter view | WP5 tests |
| Supply-chain compromise | Pinned images, dependency audits, Trivy, SBOMs, secret scan | CI and section 6 |
| Over-privileged containers | Non-root UIDs, internal network, no host API port, no-new-privileges | Compose smoke |

## 3. Authorization matrix

The code-defined role matrix is:

<div class="revision">

The [authorization model](authorization-model.md) is the current end-to-end reference for profile-derived baseline roles, effective-role resolution, the complete permission-to-data mapping, target-account safeguards, and implementation limitations.

</div>

<mark class="revision">`VICEDEAN` is school-wide. `DEGREE_COORDINATOR` grants require one or more active degree scopes; no other role accepts scopes. Student registrar user IDs are student-only, and ID-card numbers are optional, non-unique, and never used for authentication or authorization.</mark>

| Permission | Superuser | Clerk admin | Clerk | Vice-dean | Teacher | Coordinator | Student |
|---|---:|---:|---:|---:|---:|---:|---:|
| `USERS_READ` / `USERS_MANAGE` | yes | yes | no | no | no | no | no |
| `ROLES_MANAGE` | yes | yes | no | no | no | no | no |
| <mark class="revision">`MFA_POLICY_MANAGE`</mark> | <mark class="revision">yes</mark> | <mark class="revision">no</mark> | <mark class="revision">no</mark> | <mark class="revision">no</mark> | <mark class="revision">no</mark> | <mark class="revision">no</mark> | <mark class="revision">no</mark> |
| `REFERENCE_READ` | yes | yes | yes | no | no | no | no |
| `REFERENCE_WRITE` | yes | yes | no | no | no | no | no |
| `PEOPLE_READ` | yes | yes | yes | no | no | no | no |
| `PEOPLE_WRITE` | yes | yes | no | no | no | no | no |
| `OUTBOX_READ` / `OUTBOX_MANAGE` | yes | yes | no | no | no | no | no |
| `AUDIT_READ` | yes | yes | no | no | no | no | no |
| `FOUNDATION_SETTINGS_READ` | yes | yes | <mark class="revision">no</mark> | no | no | no | no |
| <mark class="revision">`TOPIC_READ`</mark> | yes | yes | yes | yes | yes | no | yes |
| <mark class="revision">`TOPIC_WRITE`</mark> | yes | no | no | no | yes | no | no |
| <mark class="revision">`TOPIC_DECIDE`</mark> | yes | no | no | no | yes | no | no |
| <mark class="revision">`TOPIC_REQUEST`</mark> | yes | no | no | no | no | no | yes |
| <mark class="revision">`THESIS_READ`</mark> | yes | yes | yes | yes | yes | no | yes |
| <mark class="revision">`THESIS_ACCEPT`</mark> | yes | no | no | no | yes | no | yes |
| <mark class="revision">`CONFIDENTIALITY_REQUEST`</mark> | yes | no | no | no | yes | no | no |
| <mark class="revision">`CONFIDENTIALITY_DECIDE`</mark> | yes | no | no | yes | no | no | no |
| <mark class="revision">`REGISTRAR_TASK_READ` / `REGISTRAR_TASK_COMPLETE`</mark> | yes | yes | yes | no | no | no | no |
| <mark class="revision">`REGISTRAR_EVENT_APPLY`</mark> | yes | yes | yes | no | no | no | no |
| <mark class="revision">`FOUNDATION_SETTINGS_WRITE`</mark> | <mark class="revision">yes</mark> | <mark class="revision">no</mark> | <mark class="revision">no</mark> | <mark class="revision">no</mark> | <mark class="revision">no</mark> | <mark class="revision">no</mark> | <mark class="revision">no</mark> |

`test_authorization_matrix.py` exercises every role against:

- all eight foundation list endpoints;
- the nested term-call endpoint;
- account, role, and outbox event lists;
- academic-year and teacher creation;
- person/account creation through the profile compatibility flow and directory read access;
- test-email enqueue;
- missing-CSRF mutation rejection;
- anonymous rejection.

It also verifies the superuser path after MFA completion, rather than relying only on the permission table. <mark class="revision">Phase 1 object-level tests cover teacher ownership, co-advisor read-only access, student own-request visibility, vice-dean confidentiality queue access, clerk registrar access, approver acceptance, and superuser operational access.</mark>

## 4. Security control results

| Control | Result |
|---|---|
| Session cookies | Production session cookie is `Secure`, `HttpOnly`, and `SameSite=Lax`; CSRF cookie is readable and Secure. |
| CSRF | Missing or mismatched token returns `403 CSRF_INVALID`; matrix checks mutations with and without the header. Unsafe browser requests with a disallowed Origin/Referer are rejected before CSRF dependency resolution. |
| Authentication failures | <mark class="revision">Generic message, timing-equalized unknown-login-ID path, rate limit, and account lockout are covered.</mark> |
| Role escalation | Clerk admins cannot manage superusers or other clerk admins, cannot grant `SUPERUSER`/`CLERK_ADMIN`, and cannot remove the last superuser. |
| Projection safety | Session and admin responses contain no password hash, MFA secret, token hash, or plaintext password. |
| CORS | Configured origin receives `Access-Control-Allow-Origin`; an attacker origin does not. |
| Headers | HSTS, CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, referrer and permissions policies are set at the TLS edge. |
| Secrets | `.env` and real credentials are not committed; `.env.example` contains placeholders; image inspection found no application secret values. |
| OpenAPI | `tools/openapi/build.py --check` and the generated-client check run in CI. |
| Audit | State changes write actor/request/entity before/after records in the same transaction; audit rows are database-immutable. |
| Outbox | Dedupe, retry, dead-letter, and correlation handling are covered by WP5/WP7 tests. |

## 5. SQLite concurrency baseline

`tests/test_sqlite_concurrency.py` runs the documented Phase 0 topology:

- one writer using `BEGIN IMMEDIATE` through `Database.write_session`;
- eight concurrent readers using query-only sessions;
- 40 committed writes and 1,600 reads per run;
- final writer value and reader shape verified.

Result: **no lock errors or failed reads** in the local and CI test configuration. This is a baseline for the supported single-API-process, single-worker topology, not a capacity guarantee. Increase the writer count only after re-running the drill and reviewing the SQLite/PostgreSQL decision.

## 6. Scans and accepted findings

### Passed gates

- `pip-audit --skip-editable`: no known Python vulnerabilities.
- `npm audit`: 0 vulnerabilities.
- Gitleaks: no leaks after allowlisting only synthetic test passwords and documentation placeholders in `.gitleaks.toml`.
- <mark class="revision">Trivy fixable HIGH/CRITICAL gate: 0 on the shared API runtime and web images.</mark>
- <mark class="revision">SBOMs: CycloneDX 1.7 generated for the shared API runtime (API, worker, migrate, and backup) and web images by `tools/security/scan.sh`; CI uploads them as the `tfemngr-sboms` artifact.</mark>
- Compose smoke: dependency-free stack startup, non-root users, internal API, TLS/headers, CORS, metrics, backup/restore, and E2E foundation flow.

### Accepted findings

| Finding | Severity | Decision and rationale | Owner / review |
|---|---|---|---|
| <mark class="revision">Debian 13.7 base utilities report 44 HIGH, 0 CRITICAL, unfixed findings in the shared API runtime image</mark> (`util-linux`/`libblkid`/`mount`, `ncurses`, `perl-base`, `libsystemd`, `libacl1`) | High, unfixed | Accepted for the Phase 0 foundation. Trivy reports no fix available in the pinned Debian slim base; the affected utilities are not part of the application request path. The CI gate blocks fixable HIGH/CRITICAL findings and will flag these when Debian publishes fixes. | Phase 0 maintainers; review at every base-image refresh and WP9 handover |
| In-process login rate limiter | Medium | Accepted for the documented single-API-process topology. Per-account lockout still protects an account; a shared limiter is required before horizontally scaling the API. | Phase 0 maintainers; revisit before multi-process deployment |
| Development TLS certificate | Low | Self-signed and generated locally; production must mount a real certificate. | Operations; verify at production handover |
| Mailpit image uses a development `latest` tag | Low | Mailpit is excluded from production by Compose profile and by application configuration. | Phase 0 maintainers; pin a digest before any non-development use |
| Backup volume is not application-encrypted | Medium | Accepted for local Phase 0. Protect host/volume encryption and copy verified backups to the school’s encrypted off-host store; application-level encryption is deferred. | Operations; required before production data |
| `TFEM_SECRET_KEY` rotation requires MFA re-enrolment | Medium | Documented as planned maintenance in the runbook; no key-ring/online re-encryption in Phase 0. | Security owner; revisit before Phase 1 |
| <mark class="revision">API docs are restricted to superusers</mark> | <mark class="revision">Resolved</mark> | <mark class="revision">`/api/docs` and `/api/openapi.json` require a fully authenticated superuser session. Public and non-superuser access is rejected by the application.</mark> | <mark class="revision">Identity tests cover unauthenticated, clerk, and superuser access.</mark> |
| <mark class="revision">Field-level API validation messages are server-authored English</mark> | <mark class="revision">Low</mark> | <mark class="revision">Resolved in the SPA: stable problem codes, known field messages, dynamic validation messages, and unknown field errors are translated or replaced by a localized fallback. The API payload remains English for non-browser clients.</mark> | <mark class="revision">Product/UX; keep translation coverage under review</mark> |

No HIGH or CRITICAL finding is unresolved without an explicit acceptance above. The 44 unfixed Debian findings are the only accepted HIGH set; there are no accepted CRITICAL findings.

<mark class="revision">Authentication records are pruned by the worker maintenance loop and by `tfemngr-maintenance`: sessions expired or revoked, and tokens expired or used, older than 30 days by default. Outbox/delivery records and audit events follow the school records policy. Audit events remain append-only; export them before any future archive or deletion. Automatic deletion of outbox or audit data is intentionally not enabled.</mark>

## 7. End-to-end and CI gates

`tools/e2e/foundation_smoke.py` is committed and runs in the Compose CI job. It covers:

1. bootstrap superuser sign-in, forced password change, and TOTP enrolment;
2. clerk-admin and teacher account creation, activation, and role assignment;
3. CSRF rejection and plain-teacher authorization denial;
4. academic year, degree, knowledge area, term, defence call, teacher, student, and external-person creation;
5. audit rows for every created entity;
6. test-email enqueue, worker completion through Mailpit, replay deduplication, and message count;
7. rejected cross-origin request.

`make e2e-smoke` runs the same script against a running stack; CI bootstraps the superuser and invokes it automatically.

CI gates now include:

- backend lint, type check, tests (including authorization matrix and SQLite concurrency), OpenAPI drift, dependency audit;
- frontend generated-client drift, lint, type check, tests, build, production dependency audit;
- Gitleaks secret scan with the reviewed allowlist;
- Trivy fixable HIGH/CRITICAL image gates;
- CycloneDX SBOM artifact generation;
- <mark class="revision">Compose config, TLS/header/CORS/health checks, non-root checks, live metrics/heartbeats, verified backup/restore, and the foundation E2E smoke.</mark>

<mark class="revision">CI runs two lanes: fast backend/frontend checks on every code push, and the container integration lane on pull requests, `main`, and manual runs. Documentation-only changes run the secret scan but skip code jobs. The image is built once, cached, scanned, and reused by Compose with `--no-build`; see the [CI policy](ci-policy.md).</mark>

## 8. Residual risks and follow-up

- PostgreSQL portability remains a smoke-profile exercise, not a supported production database yet.
- <mark class="revision">The host-only break-glass MFA recovery command is available to designated operators when the last active superuser loses an authenticator. It does not create a new boundary because container/database access is already privileged, but it lowers the friction of an MFA bypass; the controls and residual risks are documented in the MFA recovery runbook.</mark>
- No WebAuthn, recovery codes, device/session management, or email delivery of activation/reset tokens in Phase 0.
- Backups are local-volume artifacts until the operator copies them off-host; encryption and retention policy must be applied operationally.
- <mark class="revision">API docs are protected by superuser authentication; deployment policy may still disable the routes entirely.</mark>
- <mark class="revision">The remote GitHub Actions workflow passed all jobs on run `40410652469`; local checks, Compose verification, scans, and SBOM generation also passed.</mark>
