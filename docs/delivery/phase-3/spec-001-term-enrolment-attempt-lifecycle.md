<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-12-19 | New document. Frozen at P3.1 kickoff: term-enrolment lifecycle, migration/backfill, corrections, attempt transitions, Q-012 deadline worker/backfill, and Phase 4 hooks. | — |

# Spec 001 — Term-enrolment and attempt lifecycle

- **Phase:** 3
- **Type:** Spec
- **Status:** Active — frozen at P3.1 kickoff
- **Opened:** 2026-12-19
- **Package:** P3.1
- **Authoritative inputs:** [planning brief](planning-brief.md) D1, D4 addendum, D5 and D7; [plan](plan.md) §§2.1, 2.4, 7; `spec-002` and `spec-003` will consume the interfaces frozen here.
- **Related:** [Architecture §7.4, §7.9, §8.5, §7.10 I37–I43](../../architecture.md), [detail register](detail-register.md) Q-101–Q-103 and Q-104 (P3.1 portion).

This spec is a technical contract only. Package outcome, slices, acceptance ownership, and close-out stay in `plan.md`.

## 1. Scope

P3.1 owns:

1. the `TermEnrolment` aggregate and call-level `ThesisAttempt` reassessment;
2. migration and backfill from Phase 2 head `0039_topic_request_access`;
3. global one-active-term-enrolment enforcement and terminal slot release;
4. privileged term-enrolment removal/replacement corrections;
5. attempt pre-defence transitions, expiry, Phase 4 hooks, and exceptional-approval transition/later-attempt guard;
6. the Q-012 deadline worker, `additional_call_eligible_at`, ordinary appointment cancellation/scheduling exclusion, and the explicit bounded backfill job;
7. read/API updates for term enrolments, attempts, and the student term calendar.

## 2. State vocabulary

### 2.1 TermEnrolment

`TermEnrolmentStatus` in `backend.shared.domain`:

- `ACTIVE` — the student holds the active term-enrolment slot for the student–thesis–term aggregate.
- `CLOSED` — normal academic closure after a final attempt closes; terminal.
- `EXPIRED` — deadline/opportunity exhaustion without a qualifying approved/defended attempt; terminal.
- `CANCELLED` — correction cancellation/removal; terminal.

Only `ACTIVE` counts toward the global at-most-one-active-per-student constraint. `CLOSED`, `EXPIRED`, and `CANCELLED` are terminal and release the slot.

### 2.2 ThesisAttempt

Keep the existing `ThesisAttemptStatus` vocabulary: active/process states `ENROLLED`, `UNDER_REVIEW`, `APPROVED_FOR_DEFENCE`, `DEFENDED`; terminal `EXPIRED`, `CLOSED`, `CANCELLED`. `PASSED`, `FAILED`, and `NP` remain result outcomes, not attempt states.

Normal transitions:

| From | Command | To | Rule |
|---|---|---|---|
| `ENROLLED` | manuscript first submission | `UNDER_REVIEW` | Active submission version exists; sets `submitted_at` if null |
| `UNDER_REVIEW` | revised version upload | `UNDER_REVIEW` | Supersedes active version; transition state unchanged |
| `ENROLLED` / `UNDER_REVIEW` | normal approver approval | `APPROVED_FOR_DEFENCE` | Requires active version with complete checks/evaluation; `now < call.submission_deadline`; sets `approved_at` |
| `UNDER_REVIEW` / `EXPIRED` | exceptional `VICEDEAN` approval | `APPROVED_FOR_DEFENCE` | See §6; sets `approved_at`, records exception/deadline override in `ExceptionalApproval`/audit |
| `ENROLLED` / `UNDER_REVIEW` | deadline worker expiry | `EXPIRED` | `call.submission_deadline <= now` and `>=` cutover; sets `expired_at`, `expiry_reason` |
| `APPROVED_FOR_DEFENCE` | Phase 4 defence hook | `DEFENDED` | Internal hook only; no HTTP endpoint in Phase 3; sets `defended_at` |
| `DEFENDED` | Phase 4 consolidated result/closure hook | `CLOSED` | Internal hook only; sets `closed_at`, `close_reason` |
| `CANCELLED` | privileged re-enrolment correction | `ENROLLED` | Existing Phase 2 reactivation path; requires correction reason/permission/audit; reactivates owning `TermEnrolment` to `ACTIVE` if `CANCELLED` and no other active enrolment for the student |

`EXPIRED` is terminal except for the `VICEDEAN` exceptional-approval transition. `CLOSED` is terminal. Normal approval at or after the exact submission deadline is rejected.

### 2.3 ThesisTermOutcome

Keep `PENDING`, `EVALUATED`, `NO_DEFENCE`, `ADMINISTRATIVE_EXCEPTION`. Phase 3 maps:

- `PENDING`: default and while any active/approved/defended attempt or remaining additional-call opportunity exists.
- `NO_DEFENCE`: set by the deadline worker/closure path when the `TermEnrolment` becomes `EXPIRED` with no attempt ever reaching `APPROVED_FOR_DEFENCE` or `DEFENDED` and outcome is still `PENDING`; `decided_at` uses the effective expiry instant, `actor_user_id = null`, `reason = "NO_DEFENCE_AT_DEADLINE"`.
- `ADMINISTRATIVE_EXCEPTION`: never set automatically by the deadline worker. Phase 3 exposes an internal privileged hook that records it with a reason/actor/audit; Phase 4 owns academic result decisions.
- `EVALUATED`: Phase 4 only.

`ThesisTermOutcome` remains unique per `(thesis_id, term_id)` and keeps its existing `source_attempt_id`/`source_event_id`; the new `term_enrolment_id` is optional, set at creation/backfill, and is not reparented by correction or replacement.

## 3. Data model and migration/backfill (`0040_term_enrolment_lifecycle`)

### 3.1 `TermEnrolment` (`term_enrolment`)

Columns: `id`, `student_id` FK restrict, `thesis_id` FK restrict, `term_id` FK restrict, `status` check against `ACTIVE`/`CLOSED`/`EXPIRED`/`CANCELLED`, `terminal_at` nullable UTC, `terminal_reason` nullable text, `replaced_from_enrolment_id` nullable self-FK (set null/restrict; use restrict), `replaced_by_enrolment_id` nullable self-FK, `version` optimistic, `created_at`, `updated_at`.

Constraints/indexes:

- partial unique index `uq_term_enrolment_active_student` on `student_id` where `status = 'ACTIVE'` (SQLite and PostgreSQL);
- unique index on `replaced_from_enrolment_id` when not null (one replacement source row at most once);
- indexes on `student_id`, `thesis_id`, `term_id`, `status`, `replaced_by_enrolment_id`;
- `version >= 1`.

Service invariant: all `ThesisAttempt` children have matching `student_id`, `thesis_id`, and `term_id` with the owning `TermEnrolment`; those attempt fields are retained for Phase 2 compatibility and immutable after creation except through an explicit migration/repair.

### 3.2 `ThesisAttempt` reassessment

Add to `thesis_attempt`:

- `term_enrolment_id` FK `term_enrolment.id` restrict, non-null after backfill;
- `submitted_at`, `approved_at`, `expired_at`, `expiry_reason`, `defended_at`, `closed_at`, `close_reason`, `cancelled_at` (nullable UTC/text fields as appropriate);
- keep `additional_call_eligible_at`, `cancellation_reason`, existing `status`, `enrolment_source`, `enrolment_confirmed_at`, `registrar_event_id`, `version`;
- keep unique `(thesis_id, term_id, call_id)` and partial unique active attempt per `(thesis_id, term_id)`;
- index `term_enrolment_id`; service validates child/enrolment identity.

New `ThesisAttempt` rows are created only under an existing/resolved `TermEnrolment`; no orphan attempt is allowed. Legacy rows are linked by backfill.

### 3.3 `ThesisTermOutcome`

Add nullable `term_enrolment_id` FK `term_enrolment.id` restrict. Keep existing unique `(thesis_id, term_id)` and status/version fields. Backfill links each existing outcome to the matching `TermEnrolment` for the same student/thesis/term: prefer `ACTIVE`, otherwise the most recently created row. Later removal/replacement never rewrites this link.

### 3.4 Migration/backfill rules (Q-101)

`0040_term_enrolment_lifecycle` revises `0039_topic_request_access` and is linear/forward-only.

1. Preflight: query all Phase 2 `thesis_attempt` rows grouped by `(student_id, thesis_id, term_id)`. If any attempt lacks an existing thesis/student/term/call or has inconsistent `student_id`/`thesis_id`/`term_id`, abort with an actionable list; never guess.
2. Create one `TermEnrolment` per group with UUIDv7 and derived status by precedence:
   - any attempt in `ENROLLED`, `UNDER_REVIEW`, `APPROVED_FOR_DEFENCE`, or `DEFENDED` → `ACTIVE`;
   - else any attempt `CLOSED` → `CLOSED`;
   - else any attempt `CANCELLED` → `CANCELLED`;
   - else (`EXPIRED` only) → `EXPIRED`.
   `terminal_at` = latest attempt `updated_at` for terminal groups; `terminal_reason = "PHASE2_BACKFILL"`.
3. Before creating the partial unique active-student index, verify at most one `ACTIVE` `TermEnrolment` per student across all terms. If more than one would be active (for example active attempts in different terms), abort the migration with the conflicting student IDs/attempt IDs and an instruction to resolve the data through an owner-approved correction; never silently choose, merge, cancel, or expire a row.
4. Set `term_enrolment_id` on every attempt; populate `expired_at = call.submission_deadline` for existing `EXPIRED` attempts with `expiry_reason = "PHASE2_BACKFILL"`; set `cancelled_at = updated_at` for existing `CANCELLED` attempts; leave other inferred transition timestamps null when not recoverable. Preserve existing status/fields/`additional_call_eligible_at` exactly.
5. Link existing `ThesisTermOutcome` rows as in §3.3 without changing their status.
6. Alter `term_enrolment_id` on attempts to NOT NULL and create indexes/constraints.
7. Seed `admin_setting` key `phase3.deadline_cutover_at` with the migration UTC instant if absent. This is the default deployment cutover for the Q-012 worker/backfill contract (§7).
8. Create new status enum columns/checks and indexes for `TermEnrolment`. Downgrade drops the new table/columns/links and cutover setting after restoring Phase 2 attempt/outcome rows; it must not drop or alter Phase 2 attempt/outcome data.

## 4. Term-enrolment lifecycle and corrections

### 4.1 Creation and resolution

`confirm_enrolment_attempt` resolves/creates the aggregate transactionally before creating/reactivating the call attempt:

- **Ordinary/late ordinary:** find `TermEnrolment` for `(student_id, thesis_id, term_id)`. If none, require no other `ACTIVE` `TermEnrolment` for the student globally (service + partial unique; violation = `409 ACTIVE_TERM_ENROLMENT_EXISTS`), create `ACTIVE`, then create the attempt linked to it. If an `ACTIVE` enrollment exists, reuse it. If a `CANCELLED` enrollment exists and the existing attempt is being reactivated by the privileged re-enrolment correction (§4.3), reactivate the same enrollment to `ACTIVE` (clear terminal fields with audit) and require no other active enrollment; `CLOSED`/`EXPIRED` enrollment cannot be reactivated and returns `409 ATTEMPT_CLOSED`.
- **Additional:** resolve the existing `ACTIVE` `TermEnrolment` for the student/thesis/term; ordinary attempt must already be terminal (existing rule); attach the additional attempt to the same enrollment. If no active enrollment or it is terminal, reject `409 ACTIVE_TERM_ENROLMENT_REQUIRED`.
- One `TermEnrolment` spans the term's ordinary and additional-call attempts.
- Existing duplicate/external-reference idempotency and late-ordinary validation remain unchanged.

### 4.2 Terminal release and closure

- `TermEnrolment` stays `ACTIVE` while any attempt is in `ENROLLED`/`UNDER_REVIEW`/`APPROVED_FOR_DEFENCE`/`DEFENDED`, or while an additional-call opportunity remains.
- **Additional-call opportunity remains** when the term has an `ACTIVE` additional call, no additional-call attempt exists yet, and `additional.enrolment_closes_at > now` (or an additional-call attempt exists and is not terminal). If ordinary expires and an additional call exists with an open/upcoming enrolment window, the enrollment remains `ACTIVE`.
- When no active/approved/defended attempt remains and no additional opportunity remains:
  - deadline/opportunity exhaustion (ordinary and additional deadlines/enrolment close passed) → `EXPIRED`, `terminal_at = effective close instant`, `terminal_reason = "DEADLINE_EXHAUSTED"`; set `ThesisTermOutcome.status = NO_DEFENCE` only if still `PENDING` and no attempt ever approved/defended.
  - Phase 4 closure hook when final attempt becomes `CLOSED` → `CLOSED`, `terminal_at = now`, `terminal_reason` from closure; do not overwrite a Phase 4 outcome status.
- Terminal statuses release the slot; `replaced_by`/`replaced_from` history is never deleted.

### 4.3 Privileged removal and replacement corrections (Q-102)

Endpoints (new; permission `TERM_ENROLMENT_CORRECTION`, only `CLERK_ADMIN` and `SUPERUSER`, single actor, expected `version`, mandatory reason, audit):

- `POST /term-enrolments/{term_enrolment_id}/remove`
- `POST /term-enrolments/{term_enrolment_id}/replace`

Common rules:

- Allowed only while the target `TermEnrolment.status == ACTIVE`; stale `version` → `409 STALE_VERSION`.
- Allowed only while **no `Committee` row and no `DefenceAppointment` row exists for any child attempt** of the target enrollment (any state, including history); otherwise `409 TERM_ENROLMENT_CORRECTION_BLOCKED`. The command revalidates the gate inside the write transaction.
- Reason required/nonblank (max 2,000 chars); audit records actor, request ID/IP, reason, before/after statuses and links.
- **No automatic cascade outside the aggregate:** eligibility decisions, thesis inscription/status, Registrar events/tasks, committee/appointment history, and `ThesisTermOutcome` are not edited by the correction.
- Because a terminal `TermEnrolment` must not own active attempts, non-terminal child attempts of the corrected enrollment transition to `CANCELLED` in the same transaction with `cancelled_at=now`, `cancellation_reason` = the correction reason, an individual audit action, and a link to the correction audit; terminal attempts remain unchanged.
- **Remove:** sets target `status=CANCELLED`, `terminal_at=now`, `terminal_reason=reason`; leaves no replacement link.
- **Replace:** payload supplies the corrected `student_id`, `thesis_id`, `term_id`. Validate all exist and the thesis belongs to that student and is `INSCRIBED`; target must become terminal (`CANCELLED`) first; create a new `ACTIVE` `TermEnrolment` with `replaced_from_enrolment_id = old.id` and set `old.replaced_by_enrolment_id = new.id`, same `terminal_at`/`terminal_reason` on old. The global one-active constraint is rechecked. The replacement aggregate starts with no attempts; old attempts are not reparented or copied; `ThesisTermOutcome` stays on its original enrollment and is not reparented. If a requested replacement scope already has an active attempt/conflict that cannot satisfy existing uniqueness, reject `409 TERM_ENROLMENT_REPLACEMENT_CONFLICT`.
- **History visibility:** `GET /theses/{thesis_id}/term-enrolments` and `GET /term-enrolments/{term_enrolment_id}` return active and historical rows, status/terminal fields, replacement links, and child attempt summaries. Existing attempt history remains queryable and shows its `term_enrolment_id`.

## 5. Attempt transition service contract

`backend.modules.enrolment.lifecycle` owns transactional transition functions used by P3.1/P3.2/P3.3/P3.4; callers enter through these helpers inside their existing write transaction.

- `mark_under_review(session, attempt_id, *, at)` — only `ENROLLED`→`UNDER_REVIEW`; sets `submitted_at` if null; idempotent if already `UNDER_REVIEW` (return unchanged).
- `approve_normal(session, attempt_id, *, at)` — requires status `UNDER_REVIEW`; `at < call.submission_deadline` strictly; sets `approved_at=at`, status `APPROVED_FOR_DEFENCE`; otherwise `409 APPROVAL_DEADLINE_PASSED` (post-deadline or exact deadline) or `409 ATTEMPT_TRANSITION_INVALID`.
- `approve_exceptional(session, attempt_id, *, at, actor, reason, exceptional_record)` — see §6.
- `mark_defended(session, attempt_id, *, at)` and `close_after_result(session, attempt_id, *, at, reason)` — internal Phase 4 hooks; no HTTP endpoints. `mark_defended` only `APPROVED_FOR_DEFENCE`→`DEFENDED`; `close_after_result` only `DEFENDED`/`APPROVED_FOR_DEFENCE`? Phase 4 uses `DEFENDED`→`CLOSED`; end-of-window closure may close `APPROVED_FOR_DEFENCE`? Phase 4 accepted policy owns; hook accepts final closing transition from `DEFENDED` (and explicit Phase 4 closure from `APPROVED_FOR_DEFENCE` if the act window closes without a result; Phase 3 hook supports both with explicit reason), records timestamps/audit, and closes the owning `TermEnrolment` when no other active/approved/defended attempt or opportunity remains.
- Every transition checks optimistic `version`/current state, writes audit in the same transaction, and never deletes history.

Approval service P3.3 must validate active submission version, checks, rubric, and exceptional authority before calling these helpers in the same transaction; P3.1 helpers enforce attempt-state, deadline, later-attempt, and termination rules.

## 6. Exceptional approval transition boundary (D4 addendum)

- `approve_exceptional` accepts only actor with `Role.VICEDEAN` / `SUBMISSION_EXCEPTIONAL_APPROVAL` (P3.3 endpoint enforces permission; helper rechecks), mandatory nonblank reason, and an existing `ExceptionalApproval` record created by P3.3 in the same transaction.
- Target must be the active attempt's version: status `UNDER_REVIEW` (pre-deadline or post-deadline) or `EXPIRED`; target must have an active uploaded version (P3.3 checks); `CANCELLED`/`CLOSED`/`DEFENDED` rejected.
- **Later-attempt guard:** reject `409 EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS` if another attempt exists for the same thesis and term with a later `(created_at, id)` ordering than the target (for example an additional-call attempt). If a later attempt exists, exceptional approval must target that current attempt; an earlier expired attempt is never revived.
- Normal deadline is overridden and recorded; sets `approved_at=at` (actual approval time), status `APPROVED_FOR_DEFENCE`, preserves previous status/reason in `ExceptionalApproval`/audit. If target was `EXPIRED`, clear `additional_call_eligible_at` with audit of previous value and invoke the P3.4 appointment/eligibility reconciliation hook; if an additional-call attempt exists the guard prevents approving the earlier attempt.
- Same freeze/lock/no-reversal semantics as normal approval; no later version upload allowed.

## 7. Q-012 deadline worker, appointment handling, and backfill (Q-103/Q-104 P3.1 portion)

### 7.1 Configuration and worker integration

- Add `Settings.deadline_batch_size` (`TFEM_DEADLINE_BATCH_SIZE`, default `100`, range `1..1000`).
- `EnrollmentDeadlineWorker` (new module `backend/modules/enrolment/deadlines.py`) is invoked from `Worker.process_once()` as an independent best-effort task like scheduling/outbox. It uses `utc_now()` injectable for tests and bounded write transactions.
- Read durable cutover from `admin_setting` key `phase3.deadline_cutover_at` (seeded by migration, UTC ISO). If missing, log an error and skip deadline processing rather than process all history silently.

### 7.2 Due-case processing

The worker evaluates due attempts/opportunities in deterministic order (`deadline/submission_deadline`, id), bounded by `deadline_batch_size`. For each ordinary/additional attempt with status `ENROLLED` or `UNDER_REVIEW` and `call.submission_deadline <= now` and `call.submission_deadline >= cutover`:

1. In one write transaction, lock/re-read the attempt and call; if state changed, skip idempotently.
2. Set attempt `EXPIRED`, `expired_at = call.submission_deadline` (effective timestamp), `expiry_reason = "SUBMISSION_DEADLINE_PASSED"`.
3. If the call is `ORDINARY`, set `additional_call_eligible_at = call.submission_deadline` (exact deadline instant, never worker run time). If `ADDITIONAL`, leave null; do not create another flag.
4. Cancel any `PROVISIONAL`/`CONFIRMED` `DefenceAppointment` for the attempt: state `CANCELLED`, `cancelled_by_user_id=null`, `cancelled_at=now`, `cancel_reason="SUBMISSION_DEADLINE_EXPIRED"`; preserve committee rows/history; audit each appointment `defence.appointment.cancelled_on_expiry`.
5. Exclude the attempt from new ordinary appointments: P3.1 adds scheduling target/execution guards so scheduling run target selection and plan execution only schedule attempts in `ENROLLED`/`UNDER_REVIEW`/`APPROVED_FOR_DEFENCE`; an expired attempt in an active run snapshot is skipped with a diagnostics item `ATTEMPT_NOT_SCHEDULABLE` and no appointment created. Existing appointments are not restored.
6. Write audit `enrollment.attempt.expired` with effective deadline, prior status, ordinary/additional flag, and cancelled appointment IDs. Call optional `AttemptLifecycleNotifications.on_attempt_expired(session, attempt, cancelled_appointment_ids, effective_at, now, request_id=None)` hook; P3.1 default is a no-op, P3.4 installs the consolidated notification hook (exact templates/recipients/reminders are P3.4 spec).
7. **Term-enrolment closure:** if no active/approved/defended attempt remains under the enrollment and no additional-call opportunity remains (per §4.2), set enrollment `EXPIRED`/terminal fields and set outcome `NO_DEFENCE` if still `PENDING` and no attempt ever reached `APPROVED_FOR_DEFENCE`/`DEFENDED`; audit `term_enrolment.expired` and `thesis_term_outcome.no_defence`.

Also process active `TermEnrolment` rows whose opportunity window has closed without an attempt: if no active/approved/defended attempt exists, the latest ordinary/additional opportunity instant (`max(ordinary.submission_deadline, additional.enrolment_closes_at if additional exists)` when no additional attempt; or additional submission deadline when additional attempt terminal) is `>= cutover`, `<= now`, and no open additional opportunity remains → transition enrollment as in §4.2 (`EXPIRED`, outcome `NO_DEFENCE` if applicable). `CANCELLED` ordinary/additional attempts receive no new `additional_call_eligible_at`; existing field values remain visible and are not rewritten.

### 7.3 Serialization and idempotency

- Approval helpers check status/deadline/version inside the same write transaction; worker uses write transaction and re-reads rows; SQLite `BEGIN IMMEDIATE`/single-writer and PostgreSQL row locks/version checks make only one transition win.
- Repeated worker runs, late runs, and restarts are idempotent: already `EXPIRED`/terminal rows are skipped; audit/outbox dedupe keys prevent duplicate effects; no email I/O occurs in worker transaction.
- Deadline visibility uses server clock; browser clock never drives expiry.

### 7.4 `additional_call_eligible_at` and student term calendar (Q-012)

- `StudentTermCalendarRead` (`GET /me/term-calendar`) shows the additional call only when the relevant ordinary attempt has `additional_call_eligible_at` set; remove `now >= ordinary.submission_deadline` inference. Approved-before-deadline attempts keep null and hide the additional call; never-enrolled/no-ordinary students show no additional call; cancelled attempts with pre-existing field remain visible per Q-012.
- `ThesisAttemptRead`/history expose `additional_call_eligible_at`, `term_enrolment_id`, and transition timestamps/reasons so My Thesis/process displays can use the same field. Existing pagination/object scoping/query-count standards remain.
- Additional-call attempts are created only by Registrar-confirmed additional enrolment under the same active enrollment; no additional-call flag is created on additional expiry.

### 7.5 Explicit owner-approved bounded backfill job

- CLI only (no HTTP endpoint): `python -m backend.cli.deadlines backfill --before <UTC ISO> --dry-run|--apply [--limit N] [--call-code CODE|--term-code CODE]`; `--apply` requires `--confirm-apply`; default is dry-run; `limit` 1..1000 default 100. `--before` must be UTC and `<= cutover`.
- Dry run prints/JSON-reports matching attempts/enrollments, effective deadline/opportunity instant, prior status, and planned transitions/outcome/appointment cancellation; writes nothing.
- Apply calls the same transition path with **notification hook disabled/suppressed** and audit action `enrollment.deadline.backfill_applied` including operator identifier/environment, bound, counts, and IDs; it is idempotent and bounded per run. It never processes deadlines `>= cutover` and requires explicit owner approval before execution.

## 8. API, reads, and permissions

- New permissions: `TERM_ENROLMENT_READ`, `TERM_ENROLMENT_CORRECTION` in the Phase 3 matrix; corrections are `CLERK_ADMIN`/`SUPERUSER` only; existing `ENROLMENT_READ`/`ENROLMENT_CANCEL` permissions/endpoints remain where already used and are object-scoped.
- New endpoints:
  - `GET /theses/{thesis_id}/term-enrolments` — bounded paginated history (active and terminal, links, child attempt summaries), object-scoped `TERM_ENROLMENT_READ`.
  - `GET /term-enrolments/{term_enrolment_id}` — aggregate detail with replacement links and child attempts/outcomes, object-scoped.
  - `POST /term-enrolments/{term_enrolment_id}/remove` — payload `{reason, version}`.
  - `POST /term-enrolments/{term_enrolment_id}/replace` — payload `{reason, version, student_id, thesis_id, term_id}`.
- Extend `ThesisAttemptRead`/`ThesisAttemptHistoryRead` and list responses with `term_enrolment_id`, transition timestamps/reasons, and preserved fields. Existing `/theses/{thesis_id}/attempts`, `/attempts/{attempt_id}`, `/attempts/{attempt_id}/cancel` remain compatible.
- `GET /me/term-calendar` keeps response shape and adds/fixes Q-012 visibility rule; no raw API detail becomes primary UI copy (P3.5 copy).
- All mutations use CSRF/origin, expected version, audit, transaction outbox; errors use existing RFC 9457/stable codes plus the codes named in this spec.

## 9. Contract verification

- Migration tests on fresh `0039` database and populated Phase 2 fixture DBs: derived statuses/links/timestamps, cutover setting seeded, global active-student conflict aborts with actionable report, downgrade/upgrade preserves Phase 2 attempt/outcome history.
- `TermEnrolment` service tests: create/resolve ordinary/late/additional sharing; global one-active concurrency (SQLite + PostgreSQL); previous-term active blocks new; terminal release; reactivation after cancellation with audit; additional opportunity keeps enrollment active after ordinary expiry.
- Correction tests: permission matrix (CLERK_ADMIN/SUPERUSER allowed; student/teacher/clerk plain/vice-dean denied), mandatory reason/expected version, pre-committee/pre-appointment gate, no cascade to eligibility/inscription/Registrar events/outcome, non-terminal child attempt cancellation, replacement links/history, global active check/conflict rejection, audit.
- Transition tests: submission→review, revised version unchanged, normal approval strict boundary (`now < deadline`, exact deadline rejected), exceptional-only post-deadline/EXPIRED, later-attempt guard/targeting, status/terminal rejection, optimistic conflict, Phase 4 defended/closed/term-enrolment closure hooks, outcome mapping NO_DEFENCE/ADMINISTRATIVE_EXCEPTION/Phase4 EVALUATED untouched.
- Deadline worker/backfill tests: bounded batch, late worker uses deadline instant, reason/timestamp/audit, approved-before-deadline keeps flag null/hides additional call, CANCELLED no new flag preserving existing visibility, expiry cancel appointment/audit, scheduling run excludes expired attempt, repeated runs/restarts/idempotency, serialization approval-versus-expiry, cutover skip, explicit backfill dry-run/apply/notification suppression/audit, additional deadline no new flag.
- Read tests: `/me/term-calendar` uses `additional_call_eligible_at` only, no time-only fallback; term-enrolment endpoints pagination/object scoping/subject permissions; bounded query-count tests.
- OpenAPI/client updated and synchronized; `make check`, `make schema-check`, and `make api-check` pass.

## 10. Errors

Use existing RFC 9457/error-code conventions; stable domain codes named here: `ACTIVE_TERM_ENROLMENT_EXISTS` (409), `ACTIVE_TERM_ENROLMENT_REQUIRED` (409/422), `TERM_ENROLMENT_CORRECTION_BLOCKED` (409), `TERM_ENROLMENT_REPLACEMENT_CONFLICT` (409), `STALE_VERSION` (409), `APPROVAL_DEADLINE_PASSED` (409), `ATTEMPT_TRANSITION_INVALID` (409), `EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS` (409), `ATTEMPT_CLOSED` (409), `STALE_ATTEMPT` (409), `VALIDATION_ERROR` (422). Validation messages are field-level; UI uses localized `ProblemAlert` copy (P3.5).
