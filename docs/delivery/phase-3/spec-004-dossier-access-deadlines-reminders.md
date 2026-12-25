<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 6 | 2026-12-25 | Added `credits` (snapshotted thesis credits) to the dossier projection metadata, displayed with the primary degree and level. | — |
| 5 | 2026-12-22 | Documented the `access_log_version_id` overview discovery field for authorized access-log readers and active-version rows, its batched/no-side-effect rules, and overview access-log verification. | `6c9c02e` |
| 4 | 2026-12-22 | Documented the `dossier_attempt_id` overview discovery field for authorized oversight readers and its batched, side-effect-free availability rules. | `60d35e1` |
| 3 | 2026-12-21 | Documented automatic human-readable `display_filename` on dossier and access-log file views and downloads while retaining `original_filename` as provenance metadata. | — |
| 2 | 2026-12-21 | Added read-only approved-dossier access for `VICEDEAN` (all degrees) and degree-scoped `DEGREE_COORDINATOR` without an access grant, with explicit oversight access-log scopes, `co_advisor` file-download scope, migration `0044_co_advisor_and_oversight_access`, and Phase 4 deferral of full defence-act results/evaluations. | — |
| 1 | 2026-12-20 | New document. Frozen at P3.4 kickoff: access grants, dossier projection/downloads, sensitive access log, approval/upload/expiry/replacement hooks, notifications, reminders, and post-deadline reconciliation. | — |

# Spec 004 — Dossier, access, deadlines, and reminders

- **Phase:** 3
- **Type:** Spec
- **Status:** Active — frozen at P3.4 kickoff
- **Opened:** 2026-12-20
- **Package:** P3.4
- **Authoritative inputs:** [planning brief](planning-brief.md) D3, D4, D5 and D7; [plan](plan.md) §§2.1, 2.5, 2.6, 7; [spec-001](spec-001-term-enrolment-attempt-lifecycle.md) expiry/reconciliation hooks; [spec-002](spec-002-submission-storage-files.md) file/storage/upload hooks; [spec-003](spec-003-checks-advisor-evaluation-approval.md) approval/freeze/notification hooks.
- **Related:** [Architecture §§7.6, 7.8, 8.3, 8.5, 10.2, 12.2, 13.1](../../architecture.md), [detail register](detail-register.md) Q-104 (P3.4 portion), Q-109–Q-110, [authorization model](../../guides/authorization-model.md), [notification policy](../../guides/notification-policy.md), [API conventions](../../guides/api-conventions.md).

This spec is a technical contract only. Package outcome, slices, acceptance ownership, and close-out stay in `plan.md`.

## 1. Scope

P3.4 owns:

1. `SubmissionAccessGrant` and `SubmissionAccessLog` models, shared enums, and migration `0043_dossier_access_deadlines_reminders`;
2. the approval/upload/expiry/replacement/committee lifecycle hook wiring that creates or revokes access grants, queues notifications, and reconciles post-deadline exceptional approval;
3. the approved-defence-dossier projection and read/download endpoints for current committee members, including the frozen private approver notice and available defence details;
4. the sensitive access log, its reader endpoint, fields, authorization, and Phase 3 retention rules;
5. transactional outbox notification templates, recipients, dedupe keys, and actor-silent/consolidated delivery for submission, approval, dossier, expiry, and exceptional-approval events;
6. the bounded, idempotent reminder worker for student deadline and approver wait reminders;
7. P3.1/P3.2/P3.3 integration wiring for expiry, upload, approval, and post-deadline eligibility/appointment reconciliation.

Not in P3.4:

- submission upload/storage/validation internals and student/approver file endpoints (P3.2);
- check declarations, evaluation schemes/evaluations, private notice authoring, normal/exceptional approval actions (P3.3);
- Phase 4 defence acts, committee evaluations, final results, honors, or evaluation-release visibility;
- public downloads, retention export/purge, archive inspection/AV scanning, or direct email-provider changes;
- new write endpoints or general committee/approver reassignment; all dossier/access-log endpoints are authorized reads only.

## 2. State vocabulary and policy records

Shared enums live in `backend.shared.domain`:

- `SubmissionAccessKind`: `FILE_DOWNLOAD` (student/approver/co-advisor submission file download), `REVIEW_VIEW` (current-approver review-context read), `EXCEPTIONAL_REVIEW_VIEW` (`VICEDEAN` exceptional-review read), `DOSSIER_VIEW` (approved dossier projection read), `DOSSIER_FILE_DOWNLOAD` (approved dossier file download).
- `SubmissionAccessRoleScope`: `STUDENT_OWNER` (`student_owner`), `CURRENT_APPROVER` (`current_approver`), `CO_ADVISOR` (`co_advisor`), `CURRENT_COMMITTEE` (`current_committee`), `VICEDEAN_EXCEPTIONAL` (`vicdean_exceptional`), `VICEDEAN_OVERSIGHT` (`vicdean_oversight`), `DEGREE_COORDINATOR_OVERSIGHT` (`degree_coordinator_oversight`).
- `AccessGrantRevocationReason`: `COMMITTEE_REPLACEMENT` (`COMMITTEE_REPLACEMENT`). Revocation is one-way and grants are never deleted.
- Access grants are active while `revoked_at IS NULL`; revoked grants remain historical and cannot authorize access.

A dossier is a derived projection; no mutable dossier table is stored. Its content is assembled from the approved submission version/files, frozen private notice, current active committee, and current available defence details.

## 3. Data model and migration (`0043_dossier_access_deadlines_reminders`)

Table names: `submission_access_grant` and `submission_access_log`. IDs are UUIDv7 text, timestamps UTC, enums text with `CHECK` constraints, SQLite/PostgreSQL portable. Migration `0043_dossier_access_deadlines_reminders` revises `0042_checks_advisor_evaluation` and is the next linear revision. Migration `0044_co_advisor_and_oversight_access` revises `0043_dossier_access_deadlines_reminders`, extends the access-log role-scope check with `co_advisor`, `vicdean_oversight`, and `degree_coordinator_oversight`, relaxes grant linkage for oversight dossier rows while retaining the required grant for `current_committee` dossier rows, and preserves the append-only SQLite/PostgreSQL triggers.

### 3.1 `SubmissionAccessGrant` (`submission_access_grant`)

Columns: `id`, `attempt_id` FK `thesis_attempt.id` restrict, `submission_version_id` FK `submission_version.id` restrict, `teacher_id` FK `teacher.id` restrict, `source_committee_id` FK `committee.id` restrict, `granted_at` UTC, `granted_by_user_id` nullable FK `auth_user.id` set-null, `revoked_at` nullable UTC, `revoked_by_user_id` nullable FK `auth_user.id` set-null, `revocation_reason` nullable string(32), `version` optimistic (`>= 1`), `created_at`, `updated_at`.

Constraints/indexes:

- partial unique `uq_submission_access_grant_active` on `(submission_version_id, teacher_id)` where `revoked_at IS NULL` (SQLite and PostgreSQL);
- checks: `revocation_reason` values; `(revoked_at IS NULL AND revocation_reason IS NULL AND revoked_by_user_id IS NULL) OR (revoked_at IS NOT NULL AND revocation_reason IS NOT NULL)`; `version >= 1`;
- indexes on `attempt_id`, `submission_version_id`, `teacher_id`, `source_committee_id`, and `revoked_at`.

### 3.2 `SubmissionAccessLog` (`submission_access_log`)

Columns: `id`, `occurred_at` UTC, `actor_user_id` nullable FK `auth_user.id` set-null, `attempt_id` FK `thesis_attempt.id` restrict, `submission_id` FK `submission.id` restrict, `submission_version_id` FK `submission_version.id` restrict, `file_object_id` nullable FK `file_object.id` restrict, `access_grant_id` nullable FK `submission_access_grant.id` restrict, `access_kind` (`FILE_DOWNLOAD`/`REVIEW_VIEW`/`EXCEPTIONAL_REVIEW_VIEW`/`DOSSIER_VIEW`/`DOSSIER_FILE_DOWNLOAD`), `role_scope` (`student_owner`/`current_approver`/`co_advisor`/`current_committee`/`vicdean_exceptional`/`vicdean_oversight`/`degree_coordinator_oversight`), `version_status` (`ACTIVE`/`SUPERSEDED`) snapshot at access time, `request_id` nullable string(128), `ip_address` nullable string(64).

Constraints/indexes:

- check `access_kind`, `role_scope`, `version_status` values; `file_object_id` required for `FILE_DOWNLOAD`/`DOSSIER_FILE_DOWNLOAD` and null for view kinds; `access_grant_id` required for `current_committee` `DOSSIER_VIEW`/`DOSSIER_FILE_DOWNLOAD`, required null for `vicdean_oversight`/`degree_coordinator_oversight` dossier rows and for all non-dossier kinds;
- indexes `(submission_version_id, occurred_at, id)` for the reader, `(attempt_id, occurred_at)`, `(actor_user_id, occurred_at)`, `(access_grant_id, occurred_at)`, `(file_object_id, occurred_at)`;
- append-only database triggers reject `UPDATE` and `DELETE` on `submission_access_log` (SQLite and PostgreSQL, same pattern as `audit_event`).

No `reminder_schedule` table is added: the existing `outbox_event` row, its unique `dedupe_key`, and its delivery state are the durable reminder schedule, dedupe guard, and retry record.

### 3.3 Migration and backfill

The upgrade creates both tables/indexes/constraints/triggers. For any already-approved active version in a populated P3.3 database, it backfills one active grant per member of the attempt's current `ACTIVE` committee with `granted_at = version.approved_at`, `granted_by_user_id = submission.locked_by_user_id`, `source_committee_id = committee.id`, deterministic order; no notifications or audits are emitted by the migration. If no active committee exists, no grant is fabricated. Downgrade drops `submission_access_log` then `submission_access_grant`, leaving P3.1–P3.3 rows intact; fresh/populated migration tests and `make schema-check` cover both paths.

## 4. Approval, grants, dossier, and committee lifecycle

### 4.1 Approval hook effects

`backend.modules.dossier.hooks.DossierApprovalHook` implements `ApprovalLifecycleHook.on_approved` ([spec-003 §8.3](spec-003-checks-advisor-evaluation-approval.md#83-frozen-interfaces-consumed-by-p34)) and is installed in `create_app`/`ReviewService`. It runs inside the same approval transaction, after the review freeze/lock/attempt transition and audits, for both `NORMAL` and `EXCEPTIONAL` approval:

1. resolve the attempt's current `ACTIVE` committee (`Committee.status = ACTIVE`) and its members;
2. if a committee exists, **sync grants** for every current member: create a grant for `(approved version, teacher_id)` only if no active grant exists, with `source_committee_id`, `granted_at=at`, `granted_by_user_id=actor_user_id`; audit `submission.access_grant.created` per created grant with version/attempt/teacher/committee/reason (`APPROVAL` or `EXCEPTIONAL_APPROVAL`); existing active grants are left unchanged;
3. queue the student approval notification and (when a committee exists) the committee dossier-availability notification as §6 specifies;
4. if no committee exists yet, create no grants and queue no committee dossier notice; the later committee-creation path (§4.2) completes grants and notification when the committee becomes active.

The hook is idempotent for grant rows (active unique index) and every notification dedupe key; a failed hook raises and rolls back the approval transaction (no partial grants/outbox). No email/network I/O occurs in the transaction.

### 4.2 Committee creation and replacement

P3.4 integrates grant synchronization into the existing committee lifecycle write transactions:

- **Committee becomes active** (committee run/single-attempt run/additional-call reuse creating a new `ACTIVE` committee): if the attempt is already approved and has an approved active version, call `sync_grants_for_committee` for each current member, audit `submission.access_grant.created` with reason `COMMITTEE_CREATED`, and queue `submission-dossier-available` to the newly current committee members (dedupe prevents duplicate if already notified). If the attempt is not yet approved, no grant/email is created; approval later handles it.
- **Committee replacement completes** (single-member or full replacement; old committee becomes `SUPERSEDED`, new committee becomes `ACTIVE`): inside `_execute_replacement`'s transaction after the new committee and members exist, if the attempt has an approved version:
  - for every active grant whose `teacher_id` is not in the new committee's members: set `revoked_at=at`, `revoked_by_user_id=actor_user_id`, `revocation_reason='COMMITTEE_REPLACEMENT'`, advance `version`/`updated_at`, audit `submission.access_grant.revoked` with replacement/old/new committee and teacher IDs; the row remains as history;
  - for every new-committee teacher without an active grant: create a new grant with `source_committee_id=new_committee.id` and audit `submission.access_grant.created` with replacement ID;
  - retained members keep their existing active grant unchanged; removed members lose access immediately; no extra dossier email is sent beyond the existing Phase 2 committee-replacement notification (consolidation);
  - failed/rejected/diagnostic replacements change no grants.
- Dossier and access-log authorization always re-check both an active grant and current active committee membership, so a stale/unrevoked grant can never grant access.

### 4.3 Dossier projection and visibility

`DossierRead` contains only:

- `attempt_id`, `thesis_id`, `thesis_title`, `student_id`, `student_display_name`, `primary_degree_code`, `degree_level`, <mark class="revision">`credits` (snapshotted thesis credits)</mark>;
- `call_id`, `call_code`, `call_name`, `call_kind`, `submission_deadline`, `term_id`, `term_code`, `term_name`;
- `submission_id`, `version` (`SubmissionVersionRead` from P3.2: approved active version, status, version number, approved_at, manuscript/optional auxiliary file metadata and checksums);
- `private_notice`: `DossierPrivateNoticeRead | null` with `content` and `frozen_at` only (frozen notice; no author/recording/exception fields; null if absent);
- `committee`: `{id, members: [{teacher_id, display_name, role}]}` for the current active committee (members sorted by committee role order);
- `appointment`: `DossierAppointmentRead | null` with `id`, `state` (`PROVISIONAL`/`CONFIRMED`), `slot_id`, `slot_date`, `start_time`, `end_time`, `room_id`, `room_code`, `room_name`, `confirmed_at`, when a current active appointment exists; null before scheduling or after cancellation/supersession.

It never contains check declarations, advisor evaluation, exceptional reason/category/deadline-override details, private-notice drafts, superseded submission versions, storage keys, or raw file bytes. Private notice is visible only through the approved dossier to the current committee and authorized academic oversight (`VICEDEAN` for all degrees and `DEGREE_COORDINATOR` within active degree scopes), and never to the student, operational clerks, co-advisors, or unrelated teachers; P3.5 renders it from this endpoint. Full defence-act results, committee evaluations, and final results are deliberately outside this item and remain deferred to Phase 4. The projection is read-only and reflects current committee/appointment data without duplicating mutable state.

### 4.4 Dossier endpoints and downloads

P3.4 adds `SUBMISSION_DOSSIER_READ` and `SUBMISSION_DOSSIER_DOWNLOAD` permissions. TEACHER access is object-scoped to the current active committee member with an active grant; `VICEDEAN` and `DEGREE_COORDINATOR` also hold the permissions for read-only approved-dossier oversight without a grant (all degrees for `VICEDEAN`, active degree scopes for `DEGREE_COORDINATOR`). Endpoints:

- `GET /api/v1/attempts/{attempt_id}/dossier` — either a current committee member with an active grant and current active committee membership, or an oversight actor (`VICEDEAN` all degrees; `DEGREE_COORDINATOR` when the thesis primary degree is in scope) for an approved version with an active committee projection; `404 SUBMISSION_DOSSIER_NOT_AVAILABLE` when the attempt has no approved version; `403 NOT_AUTHORIZED` for missing/revoked grant without oversight, non-member without oversight, out-of-scope coordinator, student, approver/co-advisor without grant, clerk, or superuser without committee relation.
- `GET /api/v1/attempts/{attempt_id}/dossier/files/{file_kind}` — same authorization; streams the approved version's `MANUSCRIPT` or optional `AUXILIARY` file through the P3.2 storage port with the same headers/streaming/integrity errors, including the automatic human-readable `display_filename` in `Content-Disposition` instead of the original client filename; `404 NOT_FOUND` if that file kind does not exist; never serves a superseded version or private-notice bytes as a file.
- `GET /api/v1/defence-appointments/{appointment_id}/dossier` and `GET /api/v1/defence-appointments/{appointment_id}/dossier/files/{file_kind}` — appointment-keyed aliases that resolve the appointment's attempt and return the same projection/download with the same current-committee/oversight authorization; unknown appointment is `404 NOT_FOUND`. The appointment path does not require a firm appointment and does not grant access on its own.
- Dossier reads work immediately after approval before scheduling: `appointment` is null until an active appointment exists, and later scheduling/confirmation is reflected by subsequent dossier reads without creating a new dossier record or grant. Current grant/committee validation and projection queries are bounded/batched; no per-member/per-version fan-out.

**Overview discovery.** `GET /api/v1/tfe-overview/theses` includes nullable `dossier_attempt_id` on `ThesisOverviewRead` only for callers holding `SUBMISSION_DOSSIER_READ` and dossier oversight scope (`VICEDEAN` for all degrees or `DEGREE_COORDINATOR` for the displayed thesis primary degree within exact active scope). It is populated for the displayed attempt only when an approved submission version exists (including the locked active approved version) and an active committee exists; clerks, plain teachers, superusers without committee relation, unauthorized coordinators, unapproved rows, and rows without an active committee receive `null`. The overview lookup is batched with bounded queries, exposes no private notice or file content, and performs no dossier access-log or audit write; opening the dossier keeps the existing log/audit side effects. The overview theses table renders the conditional direct dossier row action from this field.

**Overview access-log discovery.** `GET /api/v1/tfe-overview/theses` also includes nullable `access_log_version_id` only for callers holding `SUBMISSION_ACCESS_LOG_READ` (`VICEDEAN`, `CLERK_ADMIN`, `SUPERUSER`) when the displayed attempt has a submission with an active version. The target does not require an approved version or an active committee, unlike dossier discovery; unauthorized roles, attempts without a submission, and rows without an active version receive `null`. The lookup shares the bounded batched submission/version reads, exposes no file content, private notice, checks, evaluation, or access-log rows, and performs no access-log or audit write; the overview theses table renders the conditional direct access-log row action from this field.

Each successful dossier read writes `submission_access_log` kind `DOSSIER_VIEW` (grant id for current committee, null for oversight, version, role scope `current_committee`, `vicdean_oversight`, or `degree_coordinator_oversight`) and audit `submission.dossier.viewed`; each successful dossier file download writes `submission_access_log` kind `DOSSIER_FILE_DOWNLOAD` with file object, grant linkage, and role scope plus audit `submission.dossier.file.downloaded`, before streaming. The access-log write transaction revalidates the grant/committee or oversight authorization; storage streaming stays outside the transaction. Denied/unavailable requests log no access.

## 5. Access logging, reader, and retention (Q-109)

### 5.1 Recorded sensitive accesses

All sensitive submission/dossier reads append a `submission_access_log` row (and their existing audit event) in the same short write transaction:

| Path | `access_kind` | `role_scope` | Linkage |
|---|---|---|---|
| P3.2 student/approver/co-advisor file download | `FILE_DOWNLOAD` | `student_owner`, `current_approver`, or `co_advisor` | `file_object_id`, `access_grant_id = null` |
| P3.3 current-approver review context (`GET /submission-versions/{id}/review`) | `REVIEW_VIEW` | `current_approver` | version, no file/grant |
| P3.3 exceptional review context | `EXCEPTIONAL_REVIEW_VIEW` | `vicdean_exceptional` | version, no file/grant |
| P3.4 dossier projection read | `DOSSIER_VIEW` | `current_committee`, `vicdean_oversight`, or `degree_coordinator_oversight` | `access_grant_id` for `current_committee`; null for oversight; no file |
| P3.4 dossier file download | `DOSSIER_FILE_DOWNLOAD` | `current_committee`, `vicdean_oversight`, or `degree_coordinator_oversight` | `file_object_id`; `access_grant_id` for `current_committee`, null for oversight |

Each row records actor user, attempt/submission/version, access kind, role scope, version status snapshot, request ID, IP, optional file/grant IDs. It never stores file bytes, private notice/evaluation/check content, or `storage_key`. Denied/missing requests create no access-log row. Access-log recording is centralized in `backend.modules.dossier.access.record_submission_access` and is wired into the P3.2/P3.3 services by P3.4 without changing their endpoint contracts.

### 5.2 Reader endpoint and authorization

`GET /api/v1/submission-versions/{version_id}/access-log` — permission `SUBMISSION_ACCESS_LOG_READ`; granted to `VICEDEAN`, `CLERK_ADMIN`, and `SUPERUSER` (not `CLERK_PLAIN`, `DEGREE_COORDINATOR`, `TEACHER`, or `STUDENT`). Missing version `404 NOT_FOUND`. Query `access_kind` optional, `role_scope` optional, `limit` 1–100 default 25, `offset >= 0`; deterministic order `occurred_at DESC, id DESC`; response `SubmissionAccessLogList` (`items`, `total`, `limit`, `offset`) with `SubmissionAccessLogRead`: `id`, `occurred_at`, `actor_user_id`, `actor_display_name`, `access_kind`, `role_scope`, `version_status`, `file_object_id`, `file_kind` (nullable), `original_filename` (nullable), `display_filename` (nullable automatic human-readable title for files, with `original_filename` retained as provenance), `access_grant_id`, `request_id`, `ip_address`. Reads batch-load file/actor names with bounded query count; no file content or private evaluation/notice is returned. Each successful access-log read writes audit `submission.access_log.viewed` (actor, version, filters; no content) in a short write transaction; denied reads write no audit. Access-log reads are read-only (no CSRF mutation).

### 5.3 Retention and immutability

Access-log rows are append-only (database triggers reject UPDATE/DELETE), are never pruned automatically in Phase 3, and remain queryable after grants are revoked and committee replacements complete. Retention export/purge belongs to the Phase 5 retention policy; audit events remain append-only as in Phase 1. No worker task deletes access-log or grant rows.

## 6. Notifications (Q-104/Q-109)

All templates are version 1, registered in the existing `notifications.templates` catalogue with Catalan and English subjects/bodies and rendered by the existing outbox dispatcher; variables are strings (dates formatted in the school timezone). All events are written inside the state-change transaction, never send email inside a transaction, are consolidated to at most one message per canonical person per event/state change, and exclude the actor person (`exclude_person_id`).

### 6.1 Templates, triggers, recipients, and dedupe keys

| Template key / version | Trigger | Recipients (canonical person, exclude actor) | Variables | Dedupe key |
|---|---|---|---|---|
| `submission-submitted` v1 | P3.2 `SubmissionLifecycleHook.on_version_uploaded` once per newly committed first/replacement version; replay/failure/conflict never fires | Current internal teacher approver (advisor modality A / tutor modality B); none if absent/external | `thesis_title`, `call_name`, `version_number`, `submission_deadline` | `submission-submitted:{version_id}:{recipient_person_id}` |
| `submission-approved` v1 | P3.3 approval hook, normal or exceptional | Student owner of the approved attempt | `thesis_title`, `call_name`, `approved_at` | `submission-approved:{version_id}:{recipient_person_id}` |
| `submission-dossier-available` v1 | Approval hook current committee; also when a committee first becomes active for an already-approved attempt | Current active committee members' accounts (dedup per person; not external persons) | `thesis_title`, `call_name` | `submission-dossier-available:{version_id}:{committee_id}:{recipient_person_id}` |
| `submission-deadline-expired` v1 | P3.1 `AttemptLifecycleNotifications.on_attempt_expired`, installed by P3.4; includes additional-call expiry; disabled/suppressed in backfill | Affected canonical persons deduped across: student owner, current internal approver, current active committee members | `thesis_title`, `call_name`, `submission_deadline`, `appointment_note` | `submission-deadline-expired:{attempt_id}:{recipient_person_id}:{deadline_iso}` |
| `submission-deadline-reminder` v1 | Reminder worker student deadline threshold | Student owner of the active attempt | `thesis_title`, `call_name`, `submission_deadline` | `submission-deadline-reminder:{attempt_id}:{deadline_iso}:{lead_days}d` |
| `submission-review-reminder` v1 | Reminder worker approver wait/deadline threshold | Current internal teacher approver (if present) | `thesis_title`, `call_name`, `submission_deadline` | `submission-review-reminder:{version_id}:{deadline_iso}` |

Required body content (exact CA/EN copy lives in the template catalogue and is covered by localization tests):

- `submission-submitted`: version number and thesis title were submitted for the named call; show the submission deadline and ask the approver to review in OficinaTFE. No checks/evaluation/notice content.
- `submission-approved`: thesis title was approved for defence in the named call, with approval time; no reason, deadline override, checks, evaluation, or notice content. The same template/dedupe key is used for normal and exceptional approval.
- `submission-dossier-available`: the defence dossier for the thesis is available to the committee for the call; invite viewing/downloading in OficinaTFE. No dossier/private-notice content.
- `submission-deadline-expired`: the submission deadline for the call passed without approval and the attempt expired; include the cancelled appointment note when an appointment was cancelled, and point to call dates in OficinaTFE. Never include a separate cancellation email for expiry.
- `submission-deadline-reminder`: submission deadline for the call and thesis; remind the student to check their submission status and next action.
- `submission-review-reminder`: a version of the thesis is awaiting review for the call, with the submission deadline; remind the approver to review.

Exact CA/EN copy to register:

```text
submission-submitted
ca: "OficinaTFE — lliurament pendent de revisió: {thesis_title}" / "S'ha tramès la versió {version_number} del treball «{thesis_title}» per a la convocatòria {call_name}. La data límit de lliurament és {submission_deadline}. Reviseu el lliurament a OficinaTFE."
en: "OficinaTFE — submission awaiting review: {thesis_title}" / "Version {version_number} of the thesis “{thesis_title}” was submitted for the call {call_name}. The submission deadline is {submission_deadline}. Review the submission in OficinaTFE."

submission-approved
ca: "OficinaTFE — treball autoritzat per a defensa: {thesis_title}" / "El treball «{thesis_title}» ha estat autoritzat per a defensa a la convocatòria {call_name}. Data d'autorització: {approved_at}."
en: "OficinaTFE — thesis approved for defence: {thesis_title}" / "The thesis “{thesis_title}” was approved for defence in the call {call_name}. Approval time: {approved_at}."

submission-dossier-available
ca: "OficinaTFE — dossier de defensa disponible: {thesis_title}" / "El dossier de defensa del treball «{thesis_title}» ja és disponible per al tribunal a la convocatòria {call_name}. Podeu consultar-lo i descarregar-ne els fitxers a OficinaTFE."
en: "OficinaTFE — defence dossier available: {thesis_title}" / "The defence dossier for the thesis “{thesis_title}” is now available to the committee for the call {call_name}. View it and download its files in OficinaTFE."

submission-deadline-expired
ca: "OficinaTFE — data límit de lliurament superada: {thesis_title}" / "La data límit de lliurament de la convocatòria {call_name} per al treball «{thesis_title}» ha passat sense autorització per a defensa, i l'intent ha vençut. {appointment_note} Consulteu les dates de la convocatòria a OficinaTFE."
en: "OficinaTFE — submission deadline passed: {thesis_title}" / "The submission deadline for the call {call_name} for the thesis “{thesis_title}” passed without approval for defence, and the attempt has expired. {appointment_note} Check the call dates in OficinaTFE."

submission-deadline-reminder
ca: "OficinaTFE — recordatori de data límit de lliurament: {thesis_title}" / "La data límit de lliurament de la convocatòria {call_name} per al treball «{thesis_title}» és {submission_deadline}. Reviseu l'estat del vostre lliurament a OficinaTFE."
en: "OficinaTFE — submission deadline reminder: {thesis_title}" / "The submission deadline for the call {call_name} for the thesis “{thesis_title}” is {submission_deadline}. Check your submission status in OficinaTFE."

submission-review-reminder
ca: "OficinaTFE — revisió pendent: {thesis_title}" / "Hi ha una versió del treball «{thesis_title}» pendent de revisió per a la convocatòria {call_name}. La data límit de lliurament és {submission_deadline}."
en: "OficinaTFE — review pending: {thesis_title}" / "A version of the thesis “{thesis_title}” is awaiting review for the call {call_name}. The submission deadline is {submission_deadline}."
```

### 6.2 Expiry consolidation and actor-silence

`AttemptLifecycleNotifications` installed by P3.4 receives `on_attempt_expired(session, attempt, cancelled_appointment_ids, effective_at, now, request_id=None)`. It resolves recipients once per canonical person (student, current internal approver, current committee members), builds the localized `appointment_note` (for a cancelled appointment: CA “La defensa prevista per al {defence_date}, de {start_time} a {end_time}, a {room_name} ha estat cancel·lada.” / EN “The defence scheduled for {defence_date}, from {start_time} to {end_time}, in {room_name} was cancelled.”; empty when none), and enqueues one `submission-deadline-expired` event per person. If a person is both approver and committee member they receive one consolidated email. No separate `defence-appointment-cancelled` event is queued by expiry; existing Phase 2 cancellation templates remain only for manual cancellation endpoints. Backfill calls `expire_attempt(emit_notifications=False, notification_hook=None)` and creates no expiry outbox rows.

For approval, recipient consolidation is per canonical person: one student approval email; one dossier-available email per current committee person; if a person unexpectedly qualifies for both roles in the same approval transaction, one message is queued using `submission-approved` (student role wins) and the dossier remains accessible. Actor exclusion applies by canonical person for normal approver and `VICEDEAN` exceptional approval. No notification exists for leaving a version unapproved, request-changes, non-approval, or replacement of an approved version.

## 7. Reminders and worker (Q-104/Q-109)

### 7.1 Policy, lead times, and escalation

`ReminderPolicy` in `backend.modules.notifications.reminders` has configurable defaults validated by `Settings`:

| Setting | Default | Validation |
|---|---|---|
| `reminder_student_first_lead_days` (`TFEM_REMINDER_STUDENT_FIRST_LEAD_DAYS`) | `7` | `>= 1` |
| `reminder_student_second_lead_days` (`TFEM_REMINDER_STUDENT_SECOND_LEAD_DAYS`) | `2` | `>= 1` and `< reminder_student_first_lead_days` |
| `reminder_approver_wait_days` (`TFEM_REMINDER_APPROVER_WAIT_DAYS`) | `5` | `>= 1` |
| `reminder_approver_lead_days` (`TFEM_REMINDER_APPROVER_LEAD_DAYS`) | `2` | `>= 1` |
| `reminder_batch_size` (`TFEM_REMINDER_BATCH_SIZE`) | `100` | `1..1000` |

No automatic escalation to vice-deans, clerks, or other roles is added in Phase 3; reminders go only to the student owner or current internal approver, and deadline expiry is the terminal notification. Additional calls use the same reminder rules for their active attempts. No reminder is sent for approved, expired, cancelled, closed, defended, or after-deadline attempts; `now < call.submission_deadline` is strict.

### 7.2 Derivation, idempotency, and worker integration

`backend.modules.notifications.reminders.ReminderWorker` (or `enqueue_due_reminders`) runs as a bounded best-effort task from `Worker.process_once()` after deadline processing and uses server/injectable `now` (no browser clock). It scans at most `reminder_batch_size` candidates per category in deterministic order, derives reminders from current state, and writes only outbox intents inside short write transactions:

- **Student deadline reminder:** attempts in `ENROLLED`/`UNDER_REVIEW` with `now < deadline`; among configured student lead times where `deadline - now <= lead`, choose the tightest applicable lead (smallest duration); if its dedupe key `submission-deadline-reminder:{attempt_id}:{deadline_iso}:{lead_days}d` is not already in the outbox, enqueue `submission-deadline-reminder` to the student. A late/restarted worker therefore sends at most the tightest current reminder, not every missed threshold.
- **Approver review reminder:** attempts in `UNDER_REVIEW` with `Submission.status = OPEN`, an active version, and `now < deadline`; trigger when either `now >= version.created_at + reminder_approver_wait_days` or `now >= deadline - reminder_approver_lead_days`; enqueue once per active version/deadline (`submission-review-reminder:{version_id}:{deadline_iso}`) to the current internal approver when a recipient exists. A new active version receives a new key; superseded versions never remind.

The outbox unique `dedupe_key` is the idempotency guard across repeated/late worker runs, restarts, and replay; existing dispatcher retry/dead-letter rules deliver outside the transaction. Reminder rows have `request_id = null`, `aggregate_type = thesis_attempt` (student) or `submission_version` (approver), `aggregate_id` correspondingly. Worker metrics/logs summarize reminder counts with an independent best-effort task; a reminder task failure does not stop other worker tasks. No `ReminderSchedule` table or automatic reminder deletion is introduced.

## 8. Deadline expiry, appointment reconciliation, and exceptional approval (Q-104/Q-110)

### 8.1 Expiry hook and appointment/committee history

P3.1 remains the owner of the state transition in `expire_attempt`: `ENROLLED`/`UNDER_REVIEW` → `EXPIRED`, `expired_at = call.submission_deadline`, reason `SUBMISSION_DEADLINE_PASSED`, ordinary-call `additional_call_eligible_at = call.submission_deadline`, active `PROVISIONAL`/`CONFIRMED` appointments cancelled with `state=CANCELLED`, `cancelled_by_user_id=null`, `cancelled_at=now`, `cancel_reason='SUBMISSION_DEADLINE_EXPIRED'`, audit `defence.appointment.cancelled_on_expiry`, committee rows preserved, scheduling target/execution exclusion and active-run `ATTEMPT_NOT_SCHEDULABLE` diagnostics retained, and optional hook call. P3.4 installs `AttemptLifecycleNotifications` (expiry consolidated notification §6.2) in the worker's `EnrollmentDeadlineWorker`; backfill remains suppressed. The cancelled appointment retains history and is not restored; the committee remains reusable/replaceable for an additional-call attempt. No grant revocation is needed on expiry because only unapproved attempts expire and never have dossier grants.

### 8.2 Post-deadline exceptional approval reconciliation (Q-110)

P3.4 installs its `ReconciliationHook` in `ReviewService` and passes it to P3.1 `approve_exceptional` ([spec-003 §7.4](spec-003-checks-advisor-evaluation-approval.md#74-exceptional-academic-administration-approval)). P3.1 already clears `additional_call_eligible_at` for an `EXPIRED` target, reactivates an `EXPIRED` term enrolment/`NO_DEFENCE` outcome, and enforces the later-attempt guard; P3.3 records the exception/deadline override and audit. P3.4's hook `reconcile_exceptional_approval(session, attempt)` runs inside the same transaction after `approve_exceptional`:

- Locate the attempt's `ExceptionalApproval` record and cancelled appointment history (`state=CANCELLED`, `cancel_reason='SUBMISSION_DEADLINE_EXPIRED'` or any active residual appointment).
- Ensure `attempt.additional_call_eligible_at` is `None` (suppression/clearing of unexercised eligibility); if a value still exists, clear it with audit before/after; calendar/My Thesis/process visibility therefore hides the additional call because the attempt is `APPROVED_FOR_DEFENCE` and the flag is null (no time-only fallback). If a later attempt exists, P3.1/P3.3 reject targeting the earlier attempt; the current attempt is the exceptional target.
- If any `PROVISIONAL`/`CONFIRMED` appointment still exists for the attempt, cancel it with `cancelled_by_user_id=null`, `cancelled_at=now`, `cancel_reason='EXCEPTIONAL_APPROVAL_RECONCILIATION'` and audit `defence.appointment.cancelled_on_reconciliation`; preserve all cancelled/superseded appointment rows and committee history. Never restore a cancelled appointment; the approved attempt becomes schedulable again through existing scheduling/committee reuse rules, creating a new appointment row when scheduled.
- Write audit `submission.exceptional_approval.reconciled` with attempt ID, exceptional approval ID, previous attempt status/eligibility, current null eligibility, cancelled appointment IDs, and actor from the exceptional record (request ID may be null in the fixed hook signature; P3.1/P3.3 audits carry request correlation). The hook is idempotent and performs no email I/O; normal/exceptional approval notifications use the same approval hook path once.

## 9. API, permissions, schemas, and hook interfaces

### 9.1 Permissions and roles

P3.4 adds to `backend.modules.identity.roles`: `SUBMISSION_DOSSIER_READ`, `SUBMISSION_DOSSIER_DOWNLOAD`, `SUBMISSION_ACCESS_LOG_READ`. Grants:

- `TEACHER`: `SUBMISSION_DOSSIER_READ`, `SUBMISSION_DOSSIER_DOWNLOAD` — object-scoped to a current active committee member with an active grant for the approved version.
- `VICEDEAN`: `SUBMISSION_ACCESS_LOG_READ`, plus `SUBMISSION_DOSSIER_READ` and `SUBMISSION_DOSSIER_DOWNLOAD` — read-only oversight of approved dossiers for all degrees, without an access grant.
- `DEGREE_COORDINATOR`: `SUBMISSION_DOSSIER_READ` and `SUBMISSION_DOSSIER_DOWNLOAD` — read-only oversight of approved dossiers restricted to the thesis primary degree being in the coordinator's active degree scopes; double-degree theses use their own degree scope; no access grant or access-log read.
- `CLERK_ADMIN`: `SUBMISSION_ACCESS_LOG_READ`.
- `SUPERUSER`: all permissions through the role matrix, but dossier object checks still require current committee/active grant or an oversight role; `VICEDEAN` exceptional approval remains reserved as in P3.3.
- `STUDENT`, `CLERK_PLAIN`: no new P3.4 permission; `CLERK_PLAIN` gets no access-log read.
- Existing permission/object rules remain; P3.4 adds no write/mutation endpoint and no CSRF mutation surface.

### 9.2 Schemas and endpoints

Schemas: `DossierRead`, `DossierPrivateNoticeRead`, `DossierCommitteeRead`, `DossierCommitteeMemberRead`, `DossierAppointmentRead`, and `SubmissionAccessLogList`/`SubmissionAccessLogRead`. Dossier schemas use P3.2 `SubmissionVersionRead` for the approved version; no schema field exposes storage keys, excluded content, or raw bytes. Endpoint list: `/attempts/{attempt_id}/dossier`, `/attempts/{attempt_id}/dossier/files/{file_kind}`, `/defence-appointments/{appointment_id}/dossier`, `/defence-appointments/{appointment_id}/dossier/files/{file_kind}`, `/submission-versions/{version_id}/access-log` under `/api/v1`, all `Cache-Control: no-store`, RFC 9457 errors, bounded/paginated access-log reads, and OpenAPI/client updates.

### 9.3 Hook interfaces and wiring

P3.4 provides and installs:

- `DossierApprovalHook.on_approved(...)` implementing P3.3 `ApprovalLifecycleHook`;
- `SubmissionNotificationHook.on_version_uploaded(session, version, previous_version_id, actor_user_id, at)` implementing P3.2 `SubmissionLifecycleHook`;
- `AttemptLifecycleNotifications.on_attempt_expired(...)` implementing P3.1's notification hook;
- `reconcile_exceptional_approval(session, attempt)` implementing P3.1/P3.3 `ReconciliationHook`;
- committee lifecycle sync calls in committee creation/replacement write transactions;
- `SubmissionReminderWorker`/`enqueue_due_reminders` called from `Worker.process_once()`.

`create_app` wires the P3.4 implementations into `SubmissionService`, `ReviewService` (`approval_hook`, `reconciliation_hook`), and the worker wires deadline expiry notifications and reminders; direct service construction keeps injectable no-op defaults as frozen in prior specs. Hooks write only database rows/outbox inside the caller transaction, never network I/O; a hook failure rolls back the originating transition. No P3.1/P3.2/P3.3 contract signature changes are required.

## 10. Contract verification

- Migration tests on fresh `0042_checks_advisor_evaluation` and populated P3.3 data (including approved versions/committees): tables/constraints/triggers/indexes, grant backfill, linear chain, downgrade/upgrade preserves prior rows, metadata parity/`make schema-check`.
- Grant tests: normal/exceptional approval creates active grants for current active committee before appointment; no committee at approval then later committee creation grants/notifies; retained member keeps grant, removed member revoked immediately, new member granted; full/single replacement; failed/rejected replacement no change; grant history/revoked grant unusable; no duplicate active grants under concurrency; audit/backfill.
- Dossier/authorization tests: projection contains approved manuscript/auxiliary metadata, frozen private notice when present, current committee, appointment details before/after scheduling/confirmation, null appointment, <mark class="revision">and degree code, level and snapshotted thesis `credits`</mark>; never checks/advisor evaluation/exceptional reason/superseded versions/storage keys/private-notice drafts; authorized current committee can read/download immediately after approval without firm appointment; `VICEDEAN` reads/downloads approved dossiers for all degrees with `vicdean_oversight` scope, in-scope `DEGREE_COORDINATOR` reads/downloads within degree scope with `degree_coordinator_oversight` scope, and an out-of-scope coordinator or any non-oversight actor without committee membership/active grant is denied; Overview discovery tests cover `dossier_attempt_id` for VICEDEAN, in-scope and out-of-scope coordinators, clerks, superusers, unapproved and no-active-committee rows, and no listing side effects. oversight dossier rows carry null grant ids and current-committee rows retain grant ids; replaced member/student/approver/clerk/superuser without committee relation denied; appointment and attempt endpoint aliases; missing auxiliary/dossier/unknown appointment errors; bounded query counts; downloads log access with grant linkage/headers/streaming.
- Access-log tests: every sensitive path records expected kind/role/fields/version snapshot/grant/file links; co-advisor file downloads record `co_advisor` scope and oversight dossier reads/downloads record explicit oversight scopes without grant ids, while committee dossier rows keep grant linkage under migration `0044`; file rows expose the automatic `display_filename` while retaining `original_filename`; denied requests no row; reader permission matrix and filters/pagination/order/bounded queries; no content/storage key in response; read audit; append-only triggers reject update/delete; rows survive grant revocation/replacement; no automatic pruning. Overview discovery tests cover `access_log_version_id` for `VICEDEAN`, `CLERK_ADMIN`, `SUPERUSER`, `CLERK_PLAIN`, and `DEGREE_COORDINATOR`, rows with no submission or no active version, bounded query counts, no listing side effects, and the direct overview Theses back path from the row action.
- Notification tests: exact CA/EN template rendering/variables; upload hook once per committed version/replay not duplicate; approval normal/exceptional queues student + current committee dossier notices in same transaction; dossier notice when committee assigned after approval; actor-silent by canonical person including vice-dean/committee overlap; no self-confirmation; no not-approved/request-changes email; expiry consolidated per person with appointment note and no separate cancellation email; backfill suppression; outbox dedupe keys/idempotency/retry; no email I/O inside transactions.
- Reminder tests: student 7d/2d thresholds and tightest-only late-worker behavior; approver wait 5d/deadline 2d threshold, one per version/deadline, new version resets; exclusions for approved/expired/cancelled/closed/defended/at-or-after deadline/absent recipients; bounded batch/deterministic order; repeat/restart/replay idempotency via outbox dedupe; settings validation; worker integration/best-effort failure isolation; CA/EN templates; no escalation.
- Expiry/reconciliation tests: provisional and confirmed appointment cancellation on expiry with history/audit, committee preservation/reuse and scheduling exclusion/active-run diagnostics; consolidated expiry notification; exceptional approval from `EXPIRED` clears/suppresses `additional_call_eligible_at` visibility on calendar/My Thesis/process, retains cancelled appointment history, creates no restoration, allows new scheduling with existing committee, later-attempt guard targets later attempt, reconciliation audit/idempotency, same dossier/grant/notification path and no duplicate outbox; no notifications/emails inside transaction.
- Integration/authorization: P3.4 wiring in app/worker; Phase 3 permission matrix for new permissions; existing P3.1–P3.3 flows remain green; OpenAPI/client synchronized; `make check`, `make schema-check`, `make api-check` pass. P3.4 records package verification/close-out in `plan.md`; defects go to `bugs-NNN`, scope changes to an amendment, not this spec.

## 11. Errors

Use existing RFC 9457 conventions. P3.4 introduces `SUBMISSION_DOSSIER_NOT_AVAILABLE` (404) and reuses `NOT_FOUND` (404), `NOT_AUTHORIZED` (403), `VALIDATION_ERROR` (422), `SUBMISSION_FILE_INTEGRITY_ERROR` (500), `SUBMISSION_STORAGE_UNAVAILABLE` (503), `STALE_VERSION` (409), `SUBMISSION_ACCESS_LOG_READ` gating, and existing lifecycle codes (`ATTEMPT_NOT_SCHEDULABLE`, `EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS`, `SUBMISSION_LOCKED`, `SUBMISSION_DEADLINE_PASSED`, `APPROVAL_DEADLINE_PASSED`) where referenced. Reminder/configuration errors fail settings validation at startup; validation messages are field-level diagnostics mapped to localized `ProblemAlert` copy in P3.5.
