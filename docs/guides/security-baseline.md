<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 5 | 2026-12-24 | Added the authenticated teacher duty agenda and iCalendar export controls: object-scoped confirmed teacher duty, provisional and dual-profile own-defence exclusion, authenticated download only with no subscription/feed/capability URL, bounded tombstones, and migration `0047_defence_calendar_agenda`. | — |
| 4 | 2026-12-21 | Recorded read-only co-advisor submission-file controls and grantless, scope-checked approved-dossier oversight for `VICEDEAN` and `DEGREE_COORDINATOR`, with explicit access-log scopes and Phase 4 result-view deferral. | — |
| 3 | 2026-12-20 | Extended scope and controls summary for implemented Phase 2/3 academic workflows: term lifecycle, file upload/storage and authorized downloads, review/approval and exceptional approval, dossier access grants, append-only access log, notifications, and reminders. | — |
| 2 | 2026-11-04 | Extended baseline through Phase 1 with authorization-model link, MFA/break-glass controls, and security control results. | f778ee0 |
| 1 | 2026-10-31 | New document. Introduced the WP8 security and quality baseline. | 5676dd5 |

# Security and quality baseline

**Date:** <mark class="revision">2026-12-24</mark>
**Scope:** Phase 0 foundation plus Phase 1 topics/theses, Phase 2 academic/enrolment/committee/scheduling workflows, and Phase 3 term-enrolment lifecycle, submission storage/versioning, checks and advisor evaluation, normal/exceptional approval, evaluation-scheme administration, dossier access grants, access logging, notifications/reminders, <mark class="revision">teacher duty agenda and authenticated iCalendar export,</mark> and operational surfaces.
**Status:** Baseline accepted through Phase 1 and extended for the implemented Phase 2/3 surfaces; revisit at each phase handover and whenever a dependency or base image changes.

## 1. Assets and trust boundaries

Protected assets:

- Account credentials, MFA secrets, session tokens, CSRF tokens, and first-login/reset tokens.
- Audit history and academic reference/people records.
- Submitted manuscript/auxiliary files, file metadata, advisor evaluations, private approver notices, check declarations, exceptional approval records, dossier access grants, and the append-only sensitive access log.
- <mark class="revision">Teacher duty agenda appointments and authenticated iCalendar exports (standard event content only, including thesis title, student name, role, room/time, and app link).</mark>
- Outbox payloads, delivery attempts, and backups.
- The SQLite database, reserved file volume, backups, and TLS private key.
- Administrative capabilities: bootstrap, role assignment, account disablement and re-enablement, superuser-only in-app MFA reset, per-account MFA requirement changes, host-only break-glass MFA recovery, temporary-password fallback, and reference/people mutation, and outbox resend.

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
| Credential stuffing / brute force | Per-login-ID sliding-window limiter, per-account lockout, identical generic failure response | `test_login_rate_limit`, `test_account_lockout_and_successful_login`, `test_rate_limiter_window` |
| Session theft via JavaScript | HttpOnly session cookie; opaque random token stored only as SHA-256 | `test_session_cookie_flags_and_csrf_cookie_is_readable` |
| CSRF on cookie-authenticated mutation | Session-bound double-submit token required on every mutation; unsafe browser requests must also name an allowed `Origin`/`Referer` | Matrix and identity/reference/outbox tests; `test_cross_origin_unsafe_request_is_rejected`; `require_permission_mutation` |
| Privilege escalation | Code-defined permission matrix and degree-scoped coordinator assignments; clerk admins cannot manage superusers or clerk admins; only superusers grant sensitive roles; global roles cannot carry degree scopes | `test_role_permissions_and_last_superuser_guard`, `test_authorization_matrix`, scope validation tests |
| Orphaning the system | Last active superuser cannot be disabled or lose the role | `test_role_permissions_and_last_superuser_guard` |
| Stolen MFA device | A superuser can reset MFA and revoke sessions; the requirement is unchanged, so the next login re-enters setup when MFA is still required. If the only active superuser is locked out, a designated host operator may use the audited break-glass CLI described in the <a href="../operations/mfa-recovery-break-glass.md">MFA recovery runbook</a>. | Identity tests, admin UI, and break-glass recovery tests |
| TOTP secret exposure | Fernet encryption with a key derived from `TFEM_SECRET_KEY`; no plaintext in responses | `test_mfa_secret_is_encrypted_at_rest`, projection security test |
| Password guessing via MFA path | Password and TOTP failures share account failure state; five TOTP failures revoke the pending session | `test_mfa_verification_and_attempt_limit`, lockout tests |
| MFA scope bypass | Superusers and clerk administrators are mandatory; staff and teachers use a superuser-controlled per-account requirement; student-only accounts are outside MFA and have no MFA UI; self-enable and self-disable are rejected. | MFA account-requirement and role/profile tests |
| First-login link abuse | Generic reset response, rate limiting, one-time tokens stored as digests, short expiry, outbox delivery, and no reset for disabled accounts. | Directory and password-reset tests |
| Dormant student access | TFE access expiry disables the account and revokes sessions; re-enablement clears the password and starts a fresh first-login flow. | `test_expired_student_access...` and directory access tests |
| Clerk-admin account misuse | Clerk administrators can only manage non-sensitive accounts; plain clerks cannot manage accounts or re-enable students. | Directory permission tests |
| Admin endpoint abuse | Read/manage permissions plus target-role checks; mutations require CSRF | `test_role_permissions_and_last_superuser_guard`, matrix |
| Unauthorized foundation reads/writes | Explicit `REFERENCE_*` and `PEOPLE_*` permissions on every route and service | `test_authorization_matrix`, `test_reference_and_people_permissions` |
| Unauthorized outbox/account access | `OUTBOX_*`, `USERS_*`, and `ROLES_*` permissions; outbox/account UI hidden for non-admin roles | Matrix, `test_worker_loop_dispatches_test_email_and_permissions` |
| Malicious or invalid manuscript upload | Streamed size/type/extension/magic validation, mandatory single PDF plus optional allowed auxiliary, no active version on failure, fsync/atomic content-addressed storage, SHA-256 verification, deferred AV/archive validation port, no binary content in DB or public file keys in responses | `test_submissions_flow.py`, `test_submission_operations.py` |
| Unauthorized manuscript, evaluation, notice, or dossier access | Code-defined Phase 3 permissions plus object checks: student ownership, current internal approver, internal teacher co-advisor read-only access, current active committee membership with unrevoked `SubmissionAccessGrant`, or approved-dossier oversight for `VICEDEAN` (all degrees) and degree-scoped `DEGREE_COORDINATOR` without a grant; co-advisors have no review/check/evaluation/notice/approval/dossier/access-log rights; private evaluation/checks/exceptional reason excluded from dossier; superseded versions hidden from committee; append-only access log with explicit role scopes and grant linkage; revoked grants deny access immediately | `test_reviews_contract.py`, `test_p34_dossier.py`, `test_visibility_access.py`, `test_authorization_matrix.py` |
| <mark class="revision">Unauthorized teacher duty agenda or iCalendar disclosure</mark> | <mark class="revision">Session-authenticated `SCHEDULING_READ` endpoints scoped to the active Teacher profile's committee service and `ADVISOR`/`CO_ADVISOR`/`TUTOR` theses; provisional appointments and a dual-profile user's own student defence excluded; `.ics` is an authenticated attachment only with no subscription, feed, capability URL, or token; deterministic standard content with no abstracts, private notices, evaluations, other emails, or invitations; private/no-cache responses and `nosniff`; bounded 30-day window and tombstone expiry</mark> | <mark class="revision">`tests/test_defence_agenda.py`</mark> |
| Unauthorized exceptional approval or review intervention | `SUBMISSION_EXCEPTIONAL_APPROVAL` reserved to `VICEDEAN` explicitly, mandatory reason/category/audit, later-attempt guard, active-version eligibility, same freeze/lock/no-reversal; clerks and stale-review overrides denied | `test_reviews_exceptional.py`, `test_reviews_flow.py` |
| Duplicate or self-notifying workflow email / reminder replay | Transactional outbox with unique dedupe keys, canonical-person actor-silent recipient resolution, one consolidated expiry/approval message, bounded state-derived reminder worker with outbox idempotency and no email I/O in transactions | `test_p34_notifications.py`, `test_p34_reminders.py` |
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


The [authorization model](authorization-model.md) is the current end-to-end reference for profile-derived baseline roles, effective-role resolution, the complete permission-to-data mapping, target-account safeguards, and implementation limitations.


`VICEDEAN` is school-wide. `DEGREE_COORDINATOR` grants require one or more active degree scopes; no other role accepts scopes. Student registrar user IDs are student-only, and ID-card numbers are optional, non-unique, and never used for authentication or authorization.

| Permission | Superuser | Clerk admin | Clerk | Vice-dean | Teacher | Coordinator | Student |
|---|---:|---:|---:|---:|---:|---:|---:|
| `USERS_READ` / `USERS_MANAGE` | yes | yes | no | no | no | no | no |
| `ROLES_MANAGE` | yes | yes | no | no | no | no | no |
| `MFA_POLICY_MANAGE` | yes | no | no | no | no | no | no |
| `REFERENCE_READ` | yes | yes | yes | no | no | no | no |
| `REFERENCE_WRITE` | yes | yes | no | no | no | no | no |
| `PEOPLE_READ` | yes | yes | yes | no | no | no | no |
| `PEOPLE_WRITE` | yes | yes | no | no | no | no | no |
| `OUTBOX_READ` / `OUTBOX_MANAGE` | yes | yes | no | no | no | no | no |
| `AUDIT_READ` | yes | yes | no | no | no | no | no |
| `FOUNDATION_SETTINGS_READ` | yes | yes | no | no | no | no | no |
| `TOPIC_READ` | yes | yes | yes | yes | yes | no | yes |
| `TOPIC_WRITE` | yes | no | no | no | yes | no | no |
| `TOPIC_DECIDE` | yes | no | no | no | yes | no | no |
| `TOPIC_REQUEST` | yes | no | no | no | no | no | yes |
| `THESIS_READ` | yes | yes | yes | yes | yes | no | yes |
| `THESIS_ACCEPT` | yes | no | no | no | yes | no | yes |
| `CONFIDENTIALITY_REQUEST` | yes | no | no | no | yes | no | no |
| `CONFIDENTIALITY_DECIDE` | yes | no | no | yes | no | no | no |
| `REGISTRAR_TASK_READ` / `REGISTRAR_TASK_COMPLETE` | yes | yes | yes | no | no | no | no |
| `REGISTRAR_EVENT_APPLY` | yes | yes | yes | no | no | no | no |
| `FOUNDATION_SETTINGS_WRITE` | yes | no | no | no | no | no | no |

`test_authorization_matrix.py` exercises every role against:

- all eight foundation list endpoints;
- the nested term-call endpoint;
- account, role, and outbox event lists;
- academic-year and teacher creation;
- person/account creation through the profile compatibility flow and directory read access;
- test-email enqueue;
- missing-CSRF mutation rejection;
- anonymous rejection.

It also verifies the superuser path after MFA completion, rather than relying only on the permission table. Phase 1 object-level tests cover teacher ownership, co-advisor read-only access, student own-request visibility, vice-dean confidentiality queue access, clerk registrar access, approver acceptance, and superuser operational access.

## 4. Security control results

| Control | Result |
|---|---|
| Session cookies | Production session cookie is `Secure`, `HttpOnly`, and `SameSite=Lax`; CSRF cookie is readable and Secure. |
| CSRF | Missing or mismatched token returns `403 CSRF_INVALID`; matrix checks mutations with and without the header. Unsafe browser requests with a disallowed Origin/Referer are rejected before CSRF dependency resolution. |
| Authentication failures | Generic message, timing-equalized unknown-login-ID path, rate limit, and account lockout are covered. |
| Role escalation | Clerk admins cannot manage superusers or other clerk admins, cannot grant `SUPERUSER`/`CLERK_ADMIN`, and cannot remove the last superuser. |
| Projection safety | Session and admin responses contain no password hash, MFA secret, token hash, or plaintext password. |
| CORS | Configured origin receives `Access-Control-Allow-Origin`; an attacker origin does not. |
| Headers | HSTS, CSP, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, referrer and permissions policies are set at the TLS edge. |
| Secrets | `.env` and real credentials are not committed; `.env.example` contains placeholders; image inspection found no application secret values. |
| OpenAPI | `tools/openapi/build.py --check` and the generated-client check run in CI. |
| Audit | State changes write actor/request/entity before/after records in the same transaction; audit rows are database-immutable. |
| Outbox | Dedupe, retry, dead-letter, and correlation handling are covered by WP5/WP7 tests. |
| File storage | Content-addressed under `files_root`, SHA-256 on write and integrity rehash, backup/restore includes/verifies files, access logged, no client-controlled paths or public storage keys. |
| Phase 3 lifecycle/review/access | Term-enrolment global one-active constraint and correction gates; approval prerequisites and freeze; commit-time hooks and outbox; dossier grant revocation history; access-log append-only triggers. Migration `0044_co_advisor_and_oversight_access` adds `co_advisor`, `vicdean_oversight`, and `degree_coordinator_oversight` scopes and preserves grant linkage for current-committee dossier rows. |
| Teacher agenda and calendar export | <mark class="revision">Authenticated teacher duty reads and `.ics` downloads are object-scoped and confirmed-only; projection UIDs and monotonic revisions are persisted by migration `0047_defence_calendar_agenda`; deterministic output supports ETag/304 and bounded `STATUS:CANCELLED` tombstones; no subscription, feed, capability URL, or token is issued.</mark> |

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
- Trivy fixable HIGH/CRITICAL gate: 0 on the shared API runtime and web images.
- SBOMs: CycloneDX 1.7 generated for the shared API runtime (API, worker, migrate, and backup) and web images by `tools/security/scan.sh`; CI uploads them as the `tfemngr-sboms` artifact.
- Compose smoke: dependency-free stack startup, non-root users, internal API, TLS/headers, CORS, metrics, backup/restore, and E2E foundation flow.

### Accepted findings

| Finding | Severity | Decision and rationale | Owner / review |
|---|---|---|---|
| Debian 13.7 base utilities report 44 HIGH, 0 CRITICAL, unfixed findings in the shared API runtime image (`util-linux`/`libblkid`/`mount`, `ncurses`, `perl-base`, `libsystemd`, `libacl1`) | High, unfixed | Accepted for the Phase 0 foundation. Trivy reports no fix available in the pinned Debian slim base; the affected utilities are not part of the application request path. The CI gate blocks fixable HIGH/CRITICAL findings and will flag these when Debian publishes fixes. | Phase 0 maintainers; review at every base-image refresh and WP9 handover |
| In-process login rate limiter | Medium | Accepted for the documented single-API-process topology. Per-account lockout still protects an account; a shared limiter is required before horizontally scaling the API. | Phase 0 maintainers; revisit before multi-process deployment |
| Development TLS certificate | Low | Self-signed and generated locally; production must mount a real certificate. | Operations; verify at production handover |
| Mailpit image uses a development `latest` tag | Low | Mailpit is excluded from production by Compose profile and by application configuration. | Phase 0 maintainers; pin a digest before any non-development use |
| Backup volume is not application-encrypted | Medium | Accepted for local Phase 0. Protect host/volume encryption and copy verified backups to the school’s encrypted off-host store; application-level encryption is deferred. | Operations; required before production data |
| `TFEM_SECRET_KEY` rotation requires MFA re-enrolment | Medium | Documented as planned maintenance in the runbook; no key-ring/online re-encryption in Phase 0. | Security owner; revisit before Phase 1 |
| API docs are restricted to superusers | Resolved | `/api/docs` and `/api/openapi.json` require a fully authenticated superuser session. Public and non-superuser access is rejected by the application. | Identity tests cover unauthenticated, clerk, and superuser access. |
| Field-level API validation messages are server-authored English | Low | Resolved in the SPA: stable problem codes, known field messages, dynamic validation messages, and unknown field errors are translated or replaced by a localized fallback. The API payload remains English for non-browser clients. | Product/UX; keep translation coverage under review |

No HIGH or CRITICAL finding is unresolved without an explicit acceptance above. The 44 unfixed Debian findings are the only accepted HIGH set; there are no accepted CRITICAL findings.

Authentication records are pruned by the worker maintenance loop and by `tfemngr-maintenance`: sessions expired or revoked, and tokens expired or used, older than 30 days by default. Outbox/delivery records and audit events follow the school records policy. Audit events remain append-only; export them before any future archive or deletion. Automatic deletion of outbox or audit data is intentionally not enabled.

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
- Compose config, TLS/header/CORS/health checks, non-root checks, live metrics/heartbeats, verified backup/restore, and the foundation E2E smoke.

CI runs two lanes: fast backend/frontend checks on every code push, and the container integration lane on pull requests, `main`, and manual runs. Documentation-only changes run the secret scan but skip code jobs. The image is built once, cached, scanned, and reused by Compose with `--no-build`; see the [CI policy](ci-policy.md).

## 8. Residual risks and follow-up

- PostgreSQL portability remains a smoke-profile exercise, not a supported production database yet.
- The host-only break-glass MFA recovery command is available to designated operators when the last active superuser loses an authenticator. It does not create a new boundary because container/database access is already privileged, but it lowers the friction of an MFA bypass; the controls and residual risks are documented in the MFA recovery runbook.
- No WebAuthn, recovery codes, device/session management, or email delivery of activation/reset tokens in Phase 0.
- Backups are local-volume artifacts until the operator copies them off-host; encryption and retention policy must be applied operationally.
- Archive inspection and antivirus/malware scanning remain deferred behind the validation port; Phase 3 stores validated PDF/archive payloads without deep content inspection. Access-log retention/pruning follows the later Phase 5 retention policy.
- API docs are protected by superuser authentication; deployment policy may still disable the routes entirely.
- The remote GitHub Actions workflow passed all jobs on run `40410652469`; local checks, Compose verification, scans, and SBOM generation also passed.
