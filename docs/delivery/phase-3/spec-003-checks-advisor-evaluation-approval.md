<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 6 | 2026-12-23 | Applied Amendment 001 text categories: check notes and exceptional reason are paragraph (320), private notice stays page (2,500), rubric/dimension titles are line (140) and descriptions paragraph (320); migration `0046_text_length_categories` replaces the 300-character checks with 320. | — |
| 5 | 2026-12-22 | Added nullable `original_approver_display_name` to `ExceptionalReviewRead`, resolved from the linked teacher/person while retaining `original_approver_teacher_id` for audit, with missing-approver coverage. | `1b03ac1` |
| 4 | 2026-12-21 | Added VICEDEAN exceptional-approval discovery through the TFE overview theses row action: nullable `exceptional_approval_version_id` on `ThesisOverviewRead` for eligible displayed attempts only for `VICEDEAN`, and matching UI/verification coverage; Committee and defence overview remains read-only. | — |
| 3 | 2026-12-21 | Amended approval text limits: private notice 1,000→2,500 characters (existing values preserved); check notes and exceptional reason 2,000→300 characters (owner-approved truncation of pre-existing over-limit values before strict constraints); added migration `0045_review_text_limits` and its verification. | — |
| 2 | 2026-12-20 | Restricted evaluation-scheme administration writes and the `/admin/evaluation-schemes` screen to `SUPERUSER` only, removing `CLERK_ADMIN` write access. | — |
| 1 | 2026-12-20 | New document. Frozen at P3.3 kickoff: check declarations, versioned advisor evaluation schemes/rubrics/dimensions, advisor evaluation draft/freeze and snapshots, private notice, approver queue/review, normal approval, VICEDEAN exceptional approval, scheme administration API/UI, validation, audit, and P3.4 interfaces. | — |

# Spec 003 — Checks, advisor evaluation, and approver approval

- **Phase:** 3
- **Type:** Spec
- **Status:** Active — frozen at P3.3 kickoff
- **Opened:** 2026-12-20
- **Package:** P3.3
- **Authoritative inputs:** [planning brief](planning-brief.md) D2, D4, and the D4 exceptional Academic Administration approval addendum; [plan](plan.md) §§2.1, 2.3, 2.7, 7; [spec-001](spec-001-term-enrolment-attempt-lifecycle.md) attempt transition/later-attempt contract; [spec-002](spec-002-submission-storage-files.md) submission lock/read contract.
- **Related:** [Architecture §§7.6, 7.9, 7.12, 8.3, 12.1, 12.2, 13.1](../../architecture.md), [detail register](detail-register.md) Q-107–Q-108, [authorization model](../../guides/authorization-model.md), [API conventions](../../guides/api-conventions.md), [database conventions](../../guides/database-conventions.md), [evaluation results guide](../../guides/evaluation-results.md), [frontend style guide](../../guides/frontend-style-guide.md).

This spec is a technical contract only. Package outcome, slices, acceptance ownership, and close-out stay in `plan.md`.

## 1. Scope

P3.3 owns:

1. `CheckResult`, `EvaluationScheme`, `Rubric`, `RubricDimension`, advisor `Evaluation`, `PrivateApproverNotice`, and `ExceptionalApproval`, plus their shared enums and migration `0042_checks_advisor_evaluation`;
2. the versioned evaluation-scheme administration API and functional administration UI, including the two seeded active level-specific schemes with advisor rubrics and empty Phase 4 fields;
3. current-approver plagiarism and format check declarations;
4. the mandatory advisor rubric evaluation (scheme binding, draft save/submit, editable until approval, exact arithmetic, freeze and snapshot at approval);
5. the optional private approver notice (draft save/clear, 2,500-character plain-text limit, freeze at approval, immutable afterwards);
6. the current-approver review queue and review context, normal approval strictly before the submission deadline, and the transaction/lock integration with P3.1 attempt transitions and the P3.2 submission lock;
7. the `VICEDEAN`-only exceptional Academic Administration approval command, reason/audit/eligibility/later-attempt rules, reuse of valid current-approver records, recording of missing records by exception, and the exceptional snapshot path;
8. freeze/snapshot/read interfaces and approval/reconciliation hook boundaries consumed by P3.4.

Not in P3.3:

- active committee rubrics, global advisor/committee weights, final note calculation, result consolidation, defense acts, committee evaluations, honors, or public results (Phase 4); the schema reserves the committee-rubric kind and Phase 4 fields but Phase 3 leaves them empty and rejects their use;
- submission upload/storage/version internals, file downloads, or P3.2 storage cleanup (P3.2);
- dossier projection, `SubmissionAccessGrant`, sensitive access-log reader, notification/reminder templates or delivery, and appointment/eligibility reconciliation effects (P3.4);
- a request-changes action, state, reason field, notification, or endpoint; an explicit not-approved decision; approval reversal or reopen; clerk review intervention/reassignment/reset; general supervisor/approver substitution or delegation;
- student or committee access to checks, the advisor evaluation, private-notice drafts, or exceptional reason records; P3.4 exposes only the frozen private notice through the approved-dossier projection;
- archive/AV scanning or automated check adapters; checks remain approver declarations with no evidence file, report, external reference, or evidence endpoint.

## 2. State vocabulary

Shared enums live in `backend.shared.domain`:

### 2.1 Check declarations

- `SubmissionCheckType`: `PLAGIARISM`, `FORMAT`.
- `CheckOutcome`: `PASSED`, `NO_ISSUE`.
- Only affirmative declarations exist. The only valid type/outcome pairs are `PLAGIARISM` + `NO_ISSUE` and `FORMAT` + `PASSED`; any other pair is rejected. There is no negative, failed, pending, or not-applicable outcome.
- `ReviewRecordingMode`: `NORMAL`, `EXCEPTIONAL` — identifies whether a review value was recorded under the ordinary current-approver path or the `VICEDEAN` exceptional path.
- Notes are optional, plain text, trimmed, <mark class="revision">at most 320 characters (`paragraph`)</mark>; blank notes become null. There are no evidence fields, file rows, upload endpoints, or external-reference fields. The declaration record itself is the only evidence.

### 2.2 Evaluation schemes and rubrics

- `EvaluationSchemeStatus`: `DRAFT`, `ACTIVE`, `RETIRED`.
  - `DRAFT` is editable and not usable for advisor evaluations.
  - `ACTIVE` is the one current scheme for its degree level; immutable.
  - `RETIRED` is a formerly active historical version; immutable.
- `RubricKind`: `ADVISOR`, `COMMITTEE_MEMBER`. The schema supports both; Phase 3 seeds, creates, and exposes only `ADVISOR` rubrics. Attempting to create or update a `COMMITTEE_MEMBER` rubric in Phase 3 is rejected.
- Each scheme has one `ADVISOR` rubric. Dimension weights are positive integer percentages summing to exactly 100.
- Phase 4-only scheme fields (`advisor_weight_percent`, `committee_weight_percent`, `honors_threshold`, `rounding_rule`) exist in the schema but are null in Phase 3 and are not accepted by Phase 3 create/update payloads.

### 2.3 Advisor evaluation

- `EvaluationStatus`: `DRAFT`, `COMPLETED`, `FROZEN`.
  - `DRAFT`: editable, may contain a partial subset of rubric-dimension scores; incomplete and not valid for approval.
  - `COMPLETED`: every dimension of the bound rubric has a valid score; valid for normal approval and reusable by exceptional approval. Saving an edit to a `COMPLETED` evaluation returns it to `DRAFT` until submitted again.
  - `FROZEN`: set only when the submission is approved; immutable, with a non-null rubric/score snapshot. No edit, reopen, or reversal exists.
- Dimension scores are two-decimal numeric values in `0.00–10.00` inclusive. `NP` is a final-result value and is never a dimension or advisor score.

### 2.4 Private approver notice

- One optional notice per submission version: normalized plain text, <mark class="revision">at most 2,500 characters (`page`)</mark>.
- An unfrozen notice is editable or clearable by the current approver while the version is active, the attempt is under review, and the submission deadline has not passed.
- At approval (normal or exceptional) an existing notice is frozen with the approved version. A frozen notice is immutable and cannot be edited, cleared, or re-opened. A new submission version starts with no notice; an earlier version's notice remains history only.

### 2.5 Approval kinds and exceptional reasons

- `ApprovalKind`: `NORMAL`, `EXCEPTIONAL`.
- `ExceptionalApprovalReasonCategory`: `APPROVER_UNAVAILABLE` (illness, leave, or absence), `CONFLICT_OF_INTEREST`, `ADMINISTRATIVE_CONTINGENCY` (delay or failure in the ordinary review process), `OTHER`.
- A mandatory free-text `reason` (trimmed, <mark class="revision">1–320 characters (`paragraph`)</mark>) accompanies every category. No evidence file or attachment is required, accepted, or stored by the exceptional path.

## 3. Data model and migration (`0042_checks_advisor_evaluation`)

Table names follow the entity names: `evaluation_scheme`, `rubric`, `rubric_dimension`, `check_result`, `evaluation`, `exceptional_approval`, and `private_approver_notice`. IDs are UUIDv7 text (`String(36)`), timestamps are UTC, enums are text with `CHECK` constraints, and SQLite/PostgreSQL portability rules apply. Migration `0042_checks_advisor_evaluation` revises `0041_submission_storage_versioning` and is the next linear revision; it does not edit P3.1/P3.2 migrations or tables.

Migration `0045_review_text_limits` revises `0044_co_advisor_and_oversight_access` and replaces the review text-length constraints: it first truncates pre-existing `check_result.notes` and `exceptional_approval.reason` values longer than 300 characters with portable `substr`/`trim` SQL (the owner-approved destructive legacy-data step, since no populated Phase 3 environments exist), then replaces `ck_check_result_notes` and `ck_exceptional_approval_reason` with strict 300-character checks and `ck_private_approver_notice_content` with a 1–2,500-character check without truncating notices. <mark class="revision">`0046_text_length_categories` later raises the check-notes and exceptional-reason checks to 320 (`paragraph`) and keeps the private notice at 2,500 (`page`).</mark> Downgrade restores the older constraints; the note/reason truncation is intentionally irreversible.

### 3.1 `EvaluationScheme` (`evaluation_scheme`)

Columns: `id`, `level` (`UNDERGRADUATE`/`MASTER`), `version_number` integer `>= 1`, `status` (`DRAFT`/`ACTIVE`/`RETIRED`, default `DRAFT`), `advisor_weight_percent` nullable integer, `committee_weight_percent` nullable integer, `honors_threshold` nullable `Numeric(4,2)`, `rounding_rule` nullable string (`HALF_UP`/`HALF_EVEN`), `version` optimistic `>= 1`, `created_by_user_id` nullable FK `auth_user.id` set-null, `activated_by_user_id` nullable FK set-null, `retired_by_user_id` nullable FK set-null, `created_at`, `updated_at`, `activated_at` nullable, `retired_at` nullable.

Constraints/indexes:

- unique `uq_evaluation_scheme_level_version` on `(level, version_number)`; `version_number` increases per level and is never reused;
- partial unique `uq_evaluation_scheme_active_level` on `level` where `status = 'ACTIVE'` (SQLite and PostgreSQL);
- check `ck_evaluation_scheme_status` (`DRAFT`/`ACTIVE`/`RETIRED`);
- check `ck_evaluation_scheme_status_times`: `DRAFT` implies both activation/retirement timestamps null; `ACTIVE` implies `activated_at IS NOT NULL` and `retired_at IS NULL`; `RETIRED` implies both timestamps non-null;
- checks for `version_number >= 1`, `version >= 1`, weights null or `0..100`, `honors_threshold` null or `0.00..10.00`, and `rounding_rule` values;
- indexes on `level` and `status`.

### 3.2 `Rubric` (`rubric`) and `RubricDimension` (`rubric_dimension`)

`rubric` columns: `id`, `evaluation_scheme_id` FK `evaluation_scheme.id` restrict, `kind` (`ADVISOR`/`COMMITTEE_MEMBER`), <mark class="revision">`title` string(140)</mark>, `version` optimistic `>= 1`, `created_at`, `updated_at`. Constraints: unique `uq_rubric_scheme_kind` on `(evaluation_scheme_id, kind)`; kind check; index on `evaluation_scheme_id`.

`rubric_dimension` columns: `id`, `rubric_id` FK `rubric.id` restrict, `position` integer `>= 1`, <mark class="revision">`title` string(140), `description` text with length check,</mark> `weight_percent` integer, `created_at`, `updated_at`. Constraints: unique `uq_rubric_dimension_position` on `(rubric_id, position)`; check `weight_percent` between 1 and 100; index on `rubric_id`. Positions are contiguous `1..n` in list order. <mark class="revision">Title is trimmed 1–140 characters (`line`), description trimmed 1–320 characters (`paragraph`)</mark>, and normalized titles must be unique within a rubric (service validation).

Only a `DRAFT` scheme's advisor rubric/dimensions may be changed; replacing them updates the rubric row and replaces its dimension rows in the same transaction. Active/retired rubric and dimension rows are immutable.

### 3.3 `CheckResult` (`check_result`)

Columns: `id`, `submission_version_id` FK `submission_version.id` restrict, `check_type`, `outcome`, `notes` nullable text, `recorded_by_user_id` nullable FK `auth_user.id` set-null, `recorded_at` UTC, `recording_mode` (`NORMAL`/`EXCEPTIONAL`, default `NORMAL`), `exceptional_approval_id` nullable FK `exceptional_approval.id` restrict, `version` optimistic `>= 1`, `created_at`, `updated_at`.

Constraints/indexes:

- unique `uq_check_result_version_type` on `(submission_version_id, check_type)`;
- check `ck_check_result_type_outcome`: only `('PLAGIARISM','NO_ISSUE')` or `('FORMAT','PASSED')`;
- <mark class="revision">check notes null or `length(notes) <= 320` (`paragraph`);</mark>
- check `ck_check_result_exception`: `recording_mode = 'EXCEPTIONAL'` implies `exceptional_approval_id IS NOT NULL`; a `NORMAL` row may have a null ID (ordinary approval) or a non-null ID (current-approver record reused during exceptional approval, preserving its original recorder/mode);
- checks `version >= 1`, enum values, and indexes on `submission_version_id` and `exceptional_approval_id`.

There are no evidence columns, attachment tables, or upload endpoints. Rows are per version: a superseded version's declarations remain history only, and a new active version has no check rows until fresh declarations are recorded.

### 3.4 `ExceptionalApproval` (`exceptional_approval`)

Columns: `id`, `attempt_id` FK `thesis_attempt.id` restrict, `submission_version_id` FK `submission_version.id` restrict, `approved_by_user_id` nullable FK `auth_user.id` set-null, `original_approver_teacher_id` nullable FK `teacher.id` set-null, `reason_category`, `reason` text, `previous_attempt_status` (`UNDER_REVIEW`/`EXPIRED`), `previous_additional_call_eligible_at` nullable UTC, `submission_deadline` UTC snapshot, `deadline_override` boolean, `approved_at` UTC, `created_at`.

Constraints/indexes:

- unique `uq_exceptional_approval_attempt` on `attempt_id`; unique `uq_exceptional_approval_version` on `submission_version_id`;
- <mark class="revision">check reason nonblank and `length(reason) <= 320` (`paragraph`);</mark> reason-category and previous-status checks; `deadline_override` boolean;
- indexes on `attempt_id`, `submission_version_id`, and `approved_at`.

The exceptional record is immutable; it links the attempt, active version, actor, reason/category, prior attempt state, prior eligibility value, submission-deadline snapshot, and deadline-override flag. The matching `audit_event` references this record as its entity ID plus the reused/created check, evaluation, and notice IDs.

### 3.5 advisor `Evaluation` (`evaluation`)

Columns: `id`, `submission_version_id` FK `submission_version.id` restrict, `evaluation_scheme_id` FK `evaluation_scheme.id` restrict, `rubric_id` FK `rubric.id` restrict, `status` (`DRAFT`/`COMPLETED`/`FROZEN`, default `DRAFT`), `scores_json` text non-null default `'{}'` (canonical JSON map of dimension ID to integer hundredths), `computed_score_hundredths` nullable integer, `snapshot_json` nullable text, `created_by_user_id` nullable FK `auth_user.id` set-null, `updated_by_user_id` nullable FK set-null, `completed_by_user_id` nullable FK set-null, `frozen_by_user_id` nullable FK set-null, `exceptional_approval_id` nullable FK `exceptional_approval.id` restrict, `completed_at` nullable UTC, `frozen_at` nullable UTC, `version` optimistic `>= 1`, `created_at`, `updated_at`.

Constraints/indexes:

- unique `uq_evaluation_submission_version` on `submission_version_id` (one advisor evaluation per version);
- check status values; `computed_score_hundredths` null or `0..1000`; `status = 'DRAFT' OR computed_score_hundredths IS NOT NULL`; `status = 'DRAFT' OR completed_at IS NOT NULL`; `status <> 'FROZEN' OR (snapshot_json IS NOT NULL AND frozen_at IS NOT NULL)`; `version >= 1`;
- indexes on `evaluation_scheme_id`, `rubric_id`, `status`, and `exceptional_approval_id`.

`snapshot_json` is written only at freeze and is immutable afterwards. `exceptional_approval_id` is set when the evaluation is recorded/completed by the `VICEDEAN` exceptional path or frozen under exceptional approval; reused records keep their original `completed_by_user_id` and authoring timestamps.

### 3.6 `PrivateApproverNotice` (`private_approver_notice`)

Columns: `id`, `submission_version_id` FK `submission_version.id` restrict, `content` text, `created_by_user_id` nullable FK `auth_user.id` set-null, `updated_by_user_id` nullable FK set-null, `recording_mode` (`NORMAL`/`EXCEPTIONAL`), `exceptional_approval_id` nullable FK `exceptional_approval.id` restrict, `frozen_at` nullable UTC, `frozen_by_user_id` nullable FK `auth_user.id` set-null, `version` optimistic `>= 1`, `created_at`, `updated_at`.

Constraints/indexes:

- unique `uq_private_approver_notice_version` on `submission_version_id` (at most one notice row per version);
- check content nonblank and `length(content) BETWEEN 1 AND 2500`;
- check `recording_mode = 'EXCEPTIONAL'` implies `exceptional_approval_id IS NOT NULL`; a `NORMAL` notice reused during exceptional approval may carry the exceptional approval ID while keeping its original author/mode;
- check `version >= 1`; index on `submission_version_id`.

Unfrozen drafts may be updated or cleared. Clearing deletes only the unfrozen draft row (with audit before/after); a frozen row is never deleted or updated. No notice content is ever returned to students, committee members, clerks, or operational readers in P3.3.

### 3.7 Seed content and migration rules (Q-107)

The upgrade creates the tables/indexes/constraints above, then seeds exactly two `ACTIVE` schemes with `version_number = 1`, `activated_at` set to the migration UTC instant, creator/activator user IDs null, and all Phase 4 fields (`advisor_weight_percent`, `committee_weight_percent`, `honors_threshold`, `rounding_rule`) null. No committee rubric rows are seeded.

**Undergraduate scheme v1 — rubric title `"Undergraduate advisor rubric"`**

| Pos | Dimension title | Description | Weight % |
|---:|---|---|---:|
| 1 | Problem definition and objectives | Defines the problem, scope, and objectives clearly and relates them to the project context. | 15 |
| 2 | Methodology and technical work | Applies an appropriate methodology and demonstrates sound technical execution. | 25 |
| 3 | Results and analysis | Presents verifiable results and analyses them critically against the objectives. | 20 |
| 4 | Conclusions and contribution | Draws justified conclusions and explains the contribution and limitations of the work. | 15 |
| 5 | Autonomy and professional competence | Shows initiative, planning, independence, and professional responsibility throughout the project. | 15 |
| 6 | Written report | Communicates the work in a clear, structured, and coherent written report. | 10 |

**Master scheme v1 — rubric title `"Master advisor rubric"`**

| Pos | Dimension title | Description | Weight % |
|---:|---|---|---:|
| 1 | Problem contextualisation and objectives | Situates the problem in the state of the art and formulates precise, relevant objectives. | 15 |
| 2 | Methodology and technical rigour | Designs and justifies a rigorous methodology and applies it with technical depth. | 30 |
| 3 | Results, validation, and analysis | Validates and interprets results rigorously, including limitations and uncertainty. | 20 |
| 4 | Contribution and impact | Articulates the original contribution, its significance, and potential impact. | 15 |
| 5 | Autonomy and project management | Plans and manages the project independently, making sound decisions and communicating progress. | 10 |
| 6 | Written report and communication | Presents the work in a rigorous, clear, and well-structured written report. | 10 |

Each seeded rubric has `kind = 'ADVISOR'`, title as above, dimensions at positions 1–6 with the exact titles, descriptions, and integer weights; each weight sum is 100. The migration is linear from `0041_submission_storage_versioning`; downgrade drops the seven new tables in dependency order and preserves all P3.1/P3.2 rows. Metadata parity is covered by `make schema-check`.

## 4. Evaluation scheme administration (Q-107)

### 4.1 Permissions and reads

P3.3 adds `EVALUATION_SCHEME_READ` and `EVALUATION_SCHEME_WRITE`. Grants: `EVALUATION_SCHEME_READ` to `TEACHER`, `VICEDEAN`, `CLERK_PLAIN`, and `CLERK_ADMIN`; `EVALUATION_SCHEME_WRITE` to `SUPERUSER` only (through its all-permissions grant; `CLERK_ADMIN` keeps read access only). `STUDENT` and `DEGREE_COORDINATOR` receive neither. Reads are available for all statuses (`DRAFT`, `ACTIVE`, `RETIRED`); writes are allowed only on `DRAFT` schemes.

- `GET /api/v1/evaluation-schemes` — permission `EVALUATION_SCHEME_READ`; filters `level` (`UNDERGRADUATE`/`MASTER`), `status`, `limit` 1–100 default 25, `offset >= 0`; deterministic order `level ASC, version_number DESC, id DESC`. Returns `EvaluationSchemeList` (`items`, `total`, `limit`, `offset`) with `EvaluationSchemeSummaryRead`: `id`, `level`, `version_number`, `status`, `advisor_rubric_title`, `advisor_dimension_count`, `version`, `created_at`, `updated_at`, `activated_at`, `retired_at`.
- `GET /api/v1/evaluation-schemes/{scheme_id}` — permission `EVALUATION_SCHEME_READ`; returns `EvaluationSchemeRead` with all summary fields plus `created_by_user_id`, `activated_by_user_id`, `retired_by_user_id`, `advisor_weight_percent`/`committee_weight_percent` (null in Phase 3), `honors_threshold`/`rounding_rule` (null in Phase 3), `advisor_rubric` (`RubricRead`: `id`, `kind`, `title`, `version`, `dimensions`), and `committee_rubric` (null in Phase 3). Reads batch-load rubrics/dimensions without per-row fan-out.

### 4.2 Draft validation

Every create/update payload validates the complete draft:

- `level` is one of `DegreeLevel`; it cannot be changed after creation.
- `advisor_rubric.title` is trimmed <mark class="revision">1–140 characters (`line`)</mark>, `dimensions` has 1–20 entries, positions follow list order, dimension titles/descriptions are trimmed and nonblank <mark class="revision">(1–140 / 1–320 characters)</mark>, titles are unique after whitespace/case normalization, and each `weight_percent` is an integer 1–100; all weights sum to exactly 100.
- Phase 4-only fields are not accepted; `COMMITTEE_MEMBER` rubrics are rejected.
- Creating a scheme assigns `version_number = max(version_number for level) + 1`; existing versions are never modified or deleted.
- Invalid input returns `422 VALIDATION_ERROR` with `errors[].field` paths such as `body.advisor_rubric.dimensions` and/or `body.advisor_rubric.dimensions[i].weight_percent`.

### 4.3 Workflow and endpoints

- `POST /api/v1/admin/evaluation-schemes` — permission `EVALUATION_SCHEME_WRITE`, CSRF/full session; body `EvaluationSchemeCreate`:
  - `level`;
  - exactly one of `advisor_rubric` (full `AdvisorRubricInput`) or `copy_from_scheme_id` (source scheme of the same level in any status; copies its advisor rubric and dimensions into new rows). Supplying both or neither is `422 VALIDATION_ERROR`.
  Creates a `DRAFT` with the next level version; returns `201 Created` `EvaluationSchemeRead`; audit `evaluation_scheme.created` with level/version/rubric/dimension after-JSON.
- `PATCH /api/v1/admin/evaluation-schemes/{scheme_id}` — permission `EVALUATION_SCHEME_WRITE`, CSRF/full session; body `{version: int, advisor_rubric: AdvisorRubricInput}`. Requires the scheme's current optimistic `version`; mismatch is `409 STALE_VERSION`. Only `DRAFT` is editable; active/retired schemes return `409 EVALUATION_SCHEME_NOT_EDITABLE`. Replaces the rubric title and dimension rows atomically, advances scheme/rubric versions, returns `200` `EvaluationSchemeRead`, audit `evaluation_scheme.updated` with before/after JSON.
- `POST /api/v1/admin/evaluation-schemes/{scheme_id}/activate` — permission `EVALUATION_SCHEME_WRITE`, CSRF/full session; body `{version: int}`. Requires current optimistic version (else `409 STALE_VERSION`) and `DRAFT` status (active/retired -> `409 EVALUATION_SCHEME_NOT_EDITABLE`); revalidates the advisor rubric/dimension rules (otherwise `409 EVALUATION_SCHEME_INCOMPLETE`). In one transaction, retires the current `ACTIVE` scheme for that level (status `RETIRED`, `retired_at`/`retired_by_user_id`, version advance; audit `evaluation_scheme.retired`) and activates the draft (status `ACTIVE`, `activated_at`/`activated_by_user_id`, version advance; audit `evaluation_scheme.activated`). The partial unique index backstops concurrency; a concurrent loser returns `409 STALE_VERSION` or re-reads current state and fails activation. Returns `200` `EvaluationSchemeRead`. Existing evaluations bound to the retired scheme remain valid and bound to their original scheme/rubric; only new evaluations bind the new active scheme.

## 5. Check declarations (Q-108)

Endpoint: `POST /api/v1/submission-versions/{version_id}/checks` — permission `CHECK_RECORD`, CSRF/full session, current-approver object scope on the version's thesis.

Request `CheckDeclarationUpsert`: `check_type` (`PLAGIARISM`/`FORMAT`), `outcome` (`PASSED`/`NO_ISSUE`), `notes` optional string (trimmed; <mark class="revision">max 320 (`paragraph`)</mark>; blank becomes null), `expected_version` optional integer. Response `200` `CheckResultRead`: `id`, `submission_version_id`, `check_type`, `outcome`, `notes`, `recorded_by_user_id`, `recorded_at`, `recording_mode`, `exceptional_approval_id`, `version`, `created_at`, `updated_at`.

Rules:

- Only the current internal teacher approver may record/alter declarations: the teacher advisor in modality A or the teacher tutor in modality B (same relation as P3.2 current approver); external advisors never authenticate, and other teachers, co-advisors, candidates, clerks, coordinators, and non-approver roles are `403 NOT_AUTHORIZED`. `VICEDEAN` has no normal `CHECK_RECORD` grant; missing declarations under exceptional approval are recorded only through §7.4.
- The version must exist (404 otherwise), be the submission's `ACTIVE` version (else `409 SUBMISSION_VERSION_NOT_ACTIVE`), the submission must be `OPEN` (locked -> `409 SUBMISSION_LOCKED`), the attempt must be `UNDER_REVIEW` (else `409 ATTEMPT_TRANSITION_INVALID`), and server time must satisfy `now < call.submission_deadline` strictly (else `409 SUBMISSION_DEADLINE_PASSED`). Clerks cannot record or alter checks and have no stale/abandoned review intervention.
- To serialize with upload/replacement/approval/expiry, the write transaction re-locks/re-reads the attempt row (`BEGIN IMMEDIATE` on SQLite; row lock/`FOR UPDATE` on PostgreSQL), then re-reads version/submission/call and revalidates all gates.
- First declaration for a check type requires `expected_version` omitted/null; providing a version when no row exists, or a missing/mismatched version when a row exists, returns `409 STALE_VERSION`. Updates require `expected_version` equal to the existing row's optimistic `version`; mismatch returns `409 STALE_VERSION`. On create/update set `recorded_by_user_id` to the actor, `recorded_at` to `now`, `recording_mode = NORMAL`, `exceptional_approval_id = null`, advance `version`/`updated_at`, and write audit `submission.check.recorded` (first) or `submission.check.updated` with before/after JSON.
- Only the valid type/outcome pair in §2.1 is accepted; any other outcome returns `422 VALIDATION_ERROR` (`body.outcome`). Missing `check_type`/`outcome`, <mark class="revision">notes over 320 characters</mark>, or unknown fields are rejected as validation errors. No evidence value is required, accepted, or stored.
- Reads happen through the review context §7.2. Once the version is superseded or the submission is locked, records remain fixed history; a new version requires fresh declarations (no copying).

## 6. Advisor evaluation and private notice (Q-107/Q-108)

### 6.1 Scheme binding and level

An advisor evaluation binds to the thesis's primary-degree level (`thesis.degree_id` → `degree.level`, `UNDERGRADUATE` or `MASTER`), not to a double-degree base. On first creation the server selects the single `ACTIVE` scheme for that level (else `409 NO_ACTIVE_EVALUATION_SCHEME`) and stores its `evaluation_scheme_id` and advisor `rubric_id`. The evaluation remains bound to that scheme/rubric version if a newer scheme is later activated; existing drafts remain editable and valid under their bound rubric. New evaluations bind the then-current active scheme.

### 6.2 Scores and exact arithmetic

Request score entries are `{dimension_id, score}` where `score` is a decimal string or JSON decimal with at most two fractional digits in `0.00–10.00` inclusive; values with more than two decimals, negative values, values over 10, `NaN`, `NP`, or non-numeric strings are rejected. The service normalizes each score to an integer number of hundredths `0..1000` and stores only the canonical map in `scores_json`. Dimension IDs must belong to the bound rubric; duplicates and unknown IDs are rejected (`422 VALIDATION_ERROR`). Partial score subsets are allowed for `DRAFT`; `COMPLETED`/`FROZEN` require every bound-rubric dimension, no extras, and no duplicate.

The advisor score is computed with exact integer arithmetic, never floating point:

```text
weighted_hundredths = floor((Σ(score_hundredths_i × weight_percent_i) + 50) / 100)
```

This is the weighted mean quantized to two decimals with half-up rounding (`HALF_UP`); the result is an integer in `0..1000` stored in `computed_score_hundredths` and returned as a two-decimal string. Phase 3 uses this fixed rounding for the advisor note and records `"HALF_UP"` in the frozen snapshot; the scheme `rounding_rule` field remains null until Phase 4.

### 6.3 Save, submit, freeze, and snapshot

The candidate `approver-review` action path in the planning brief is frozen here as the explicit evaluation save/submit and private-notice endpoints below. Endpoints (both permission `SUBMISSION_REVIEW`, CSRF/full session, current-approver object scope; same state/deadline/lock gates and attempt-row lock as §5):

- `PUT /api/v1/submission-versions/{version_id}/evaluation` — body `{expected_version?: int, scores: [{dimension_id, score}]}`. If no evaluation exists, `expected_version` must be omitted and creates a `DRAFT` bound to the current active scheme; if it exists, `expected_version` must equal the evaluation's optimistic `version` (else `409 STALE_VERSION`) and status must not be `FROZEN` (locked -> `409 SUBMISSION_LOCKED`). Saving updates `scores_json`, sets status to `DRAFT`, clears `computed_score_hundredths`/`completed_at`/`completed_by_user_id`/`frozen_*`, sets `updated_by_user_id`, advances `version`, and audits `submission.evaluation.saved` with before/after scores. A save always leaves a draft even if all dimensions are present.
- `POST /api/v1/submission-versions/{version_id}/evaluation/submit` — body `{expected_version: int}`. Requires an existing evaluation with matching version; `FROZEN` is `409 SUBMISSION_LOCKED`; `COMPLETED` with matching version is an idempotent `200` returning the current representation without a new audit; `DRAFT` must contain a score for every bound-rubric dimension (else `409 SUBMISSION_REVIEW_INCOMPLETE` with field `body.scores`), computes the exact score, sets `COMPLETED`, `completed_at`/`completed_by_user_id`, advances `version`, audits `submission.evaluation.submitted`, and returns `AdvisorEvaluationRead`.

`AdvisorEvaluationRead`: `id`, `submission_version_id`, `evaluation_scheme_id`, `scheme_level`, `scheme_version_number`, `rubric_id`, `status`, `dimensions` (bound dimensions in position order, each with `dimension_id`, `position`, `title`, `description`, `weight_percent`, `score` nullable two-decimal string), `score` nullable two-decimal string, `created_by_user_id`, `updated_by_user_id`, `completed_by_user_id`, `frozen_by_user_id`, `exceptional_approval_id`, `version`, `completed_at`, `frozen_at`, `created_at`, `updated_at`.

At normal or exceptional approval, the evaluation must be `COMPLETED`; approval sets status `FROZEN`, `frozen_at = now`, `frozen_by_user_id` to the approval actor, `exceptional_approval_id` to the exceptional record when applicable, advances `version`, and writes `snapshot_json` with canonical JSON containing: `scheme_id`, `level`, `scheme_version_number`, `rubric_id`, `rubric_title`, `rubric_kind` (`ADVISOR`), `dimensions` in position order (`id`, `position`, `title`, `description`, `weight_percent`, `score_hundredths`, `score` two-decimal string), `computed_score_hundredths`, `computed_score` two-decimal string, and `rounding_rule: "HALF_UP"`. The snapshot and frozen status are immutable; audit `submission.evaluation.frozen` records evaluation ID, version, and score (no change after freeze). A new submission version has no evaluation; earlier values remain linked to the superseded version only.

### 6.4 Private approver notice

Endpoint: `PUT /api/v1/submission-versions/{version_id}/private-notice` — permission `SUBMISSION_REVIEW`, CSRF/full session, current-approver object scope, same state/deadline/lock gates and attempt-row lock as §5.

Request `{expected_version?: int, content: string | null}`. Before storage, normalize CRLF/CR to LF, trim outer whitespace, reject NUL and control characters other than `\n`/`\t`, and enforce <mark class="revision">at most 2,500 characters (`page`)</mark>; empty/null content means clear. For a missing row, `expected_version` must be omitted; for an existing row it must equal the row's optimistic `version` (else `409 STALE_VERSION`). If a row is frozen, reject with `409 SUBMISSION_LOCKED`.

- Non-empty content creates/updates the single row with `created_by_user_id`/`updated_by_user_id`, `recording_mode = NORMAL`, `exceptional_approval_id = null`, advances `version`, and audits `submission.private_notice.saved` with before/after content.
- Null/blank content removes the unfrozen draft row (audit `submission.private_notice.cleared` with before content) or is an idempotent no-op if no row exists. Frozen notices are never deleted.
- Response `PrivateNoticeUpdateRead`: `{notice: PrivateApproverNoticeRead | null}`. `PrivateApproverNoticeRead`: `id`, `submission_version_id`, `content`, `created_by_user_id`, `updated_by_user_id`, `recording_mode`, `exceptional_approval_id`, `frozen_at`, `frozen_by_user_id`, `version`, `created_at`, `updated_at`.

At approval, if a notice row exists, approval sets `frozen_at = now`, `frozen_by_user_id` to the approval actor, advances `version`, and audits `submission.private_notice.frozen`; the content/author/recording mode remain as recorded. After approval the notice cannot be edited/cleared/reopened. It is visible only to the current approver before approval and, after approval, consumed by P3.4's committee-only dossier projection; it is never returned to students, clerks, operational readers, or non-committee teachers by P3.3.

## 7. Approver queue, review context, normal approval, and exceptional approval

All mutations use existing authentication, CSRF/origin, full-session, audit, and RFC 9457 conventions. Every action endpoint re-reads state in a write transaction and rechecks authorization and optimistic versions.

### 7.1 Approver queue

`GET /api/v1/approver/submissions` — permission `SUBMISSION_APPROVER_READ`, current-approver object scope. Bounded paginated query `limit` 1–100 default 25, `offset >= 0`, optional `call_id`; deterministic order `call.submission_deadline ASC, attempt.id ASC`. Returns only attempts whose current approver is the signed-in internal teacher (advisor modality A or tutor modality B), whose status is `UNDER_REVIEW`, whose submission is `OPEN`, whose active submission version exists, and where server time satisfies `now < call.submission_deadline` strictly. Response `ApproverSubmissionList` (`items`, `total`, `limit`, `offset`) with `ApproverSubmissionRead`: `attempt_id`, `submission_id`, `submission_version_id`, `version_number`, `thesis_id`, `thesis_title`, `student_id`, `student_display_name`, `degree_code`, `degree_level`, `call_id`, `call_code`, `call_kind`, `submission_deadline`, `checks_complete` (bool), `evaluation_status` (`DRAFT`/`COMPLETED`/null), `private_notice_present` (bool). It never includes check notes, evaluation scores, or notice content. Reads are batched with bounded query counts; no per-row fan-out.

### 7.2 Review context and sensitive read logging

`GET /api/v1/submission-versions/{version_id}/review` — permission `SUBMISSION_REVIEW`, current-approver object scope on the version's thesis. Allowed for the active version and for prior versions of the same submission as read-only history; an unknown version is `404 NOT_FOUND`, and a non-approver is `403 NOT_AUTHORIZED`. Returns `ApproverReviewRead`: `attempt_id`, `submission_id`, `attempt_status`, `submission_status`, `submission_deadline`, `version` (`SubmissionVersionRead` from P3.2), `checks` (rows for this version sorted by check type), `evaluation` (`AdvisorEvaluationRead | None` for this version), `private_notice` (`PrivateApproverNoticeRead | None` for this version), `can_edit` (bool: active version, submission open, attempt under review, `now < deadline`, current approver), `can_approve` (bool: `can_edit` plus both valid declarations and a `COMPLETED` evaluation). Missing records are null/empty; never carry values from another version.

Each successful review-context read writes sensitive-access audit `submission.review.viewed` (actor, request ID/IP, version ID, role scope `current_approver`; no score/notes/notice content) in a short transaction; denied reads write no audit.

### 7.3 Normal approval

`POST /api/v1/submission-versions/{version_id}/approve` — permission `SUBMISSION_APPROVE`, CSRF/full session, current-approver object scope. Body `{expected_attempt_version: int}`. In one write transaction:

1. Lock/re-read the attempt row (§5), check `expected_attempt_version == attempt.version` (else `409 STALE_VERSION`), current approver relation, submission `OPEN` (locked -> `409 SUBMISSION_LOCKED`), version belongs to the submission and is `ACTIVE` (else `409 SUBMISSION_VERSION_NOT_ACTIVE`), attempt status `UNDER_REVIEW` (else `409 ATTEMPT_TRANSITION_INVALID`), and `now < call.submission_deadline` strictly (else `409 APPROVAL_DEADLINE_PASSED`).
2. Validate both check declarations for this version: present, required affirmative outcomes, `recording_mode = NORMAL`, and recorded by the current approver's account (else `409 SUBMISSION_REVIEW_INCOMPLETE` with field errors naming missing/invalid `checks.PLAGIARISM`/`checks.FORMAT`). Validate the advisor evaluation exists, is `COMPLETED`, is bound to a valid advisor rubric of the thesis level, has all dimensions scored, and its stored computed score matches recomputation (else `409 SUBMISSION_REVIEW_INCOMPLETE` field `body.evaluation`). Notice is optional.
3. Freeze the evaluation and notice as in §6 using `now` and the actor, call `backend.modules.submissions.lifecycle.lock_submission_for_approval(session, attempt_id=attempt.id, version_id=version.id, at=now, actor_user_id=actor.user_id)` from P3.2, then call `backend.modules.enrolment.lifecycle.approve_normal(session, attempt.id, at=now, actor_user_id=actor.user_id, request_id=context.request_id, ip_address=context.ip_address)` from P3.1. Map P3.1/P3.2 lifecycle errors to the matching stable codes (`APPROVAL_DEADLINE_PASSED`, `ATTEMPT_TRANSITION_INVALID`, `SUBMISSION_LOCKED`, `SUBMISSION_VALIDATION_FAILED`, `STALE_VERSION`).
4. Write audit `submission.version.approved` (version, attempt, prior status, approval kind `NORMAL`, checks/result IDs, evaluation ID/score, notice ID if any), invoke the approval hook once with `ApprovalKind.NORMAL`, and return `200 ApprovalResultRead`.

No other version can be uploaded after the lock; no approval reversal/reopen, explicit not-approved decision, or request-changes state/endpoint exists. Not approving records nothing; the attempt remains `UNDER_REVIEW` until a new active version or deadline expiry. Repeated approval returns `409 SUBMISSION_LOCKED`/`ATTEMPT_TRANSITION_INVALID`. Approval, replacement upload, and deadline expiry serialize on the same attempt row; the concurrent loser gets a stale/locked/deadline/transition error.

`ApprovalResultRead`: `submission_id`, `attempt_id`, `version_id`, `approval_kind`, `approved_at`, `previous_attempt_status`, `attempt_status`, `submission_status`, `version` (`SubmissionVersionRead`), `checks` (all version check rows), `evaluation` (`AdvisorEvaluationRead`, frozen), `private_notice` (`PrivateApproverNoticeRead | null`), `exceptional_approval` (`ExceptionalApprovalRead | null`).

### 7.4 Exceptional Academic Administration approval

#### Exceptional review context

`GET /api/v1/submission-versions/{version_id}/exceptional-review` — permission `SUBMISSION_EXCEPTIONAL_APPROVAL` and `Role.VICEDEAN` explicitly (superusers, clerks, coordinators, teachers, and vice-deans without the permission are denied). Object scope: the version must be the active version of an eligible unapproved attempt with no later attempt for the same thesis/term enrolment; a missing version returns `404 NOT_FOUND` (an attempt with no submission has no targetable version), and inactive/cancelled/non-reviewable states return `409 EXCEPTIONAL_APPROVAL_NOT_ELIGIBLE` or `409 EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS` without returning private content. Eligible `UNDER_REVIEW` (before or after deadline) and `EXPIRED` (no later attempt) targets return `ExceptionalReviewRead`: `attempt_id`, `attempt_status`, `attempt_version`, `submission_id`, `version` (`SubmissionVersionRead`), `submission_deadline`, `deadline_override` (whether `now >= submission_deadline`), `checks` (existing rows for this version), `missing_check_types` (invalid/missing types under §7.3 validity), `evaluation` (`AdvisorEvaluationRead | null`), `evaluation_reusable` (bool: `COMPLETED` valid evaluation by the current approver), `private_notice` (`PrivateApproverNoticeRead | null`), `private_notice_reusable` (bool: unfrozen draft exists), `original_approver_teacher_id`, `original_approver_display_name` (resolved from the linked teacher/person for display; `null` when no approver is recorded), and `can_approve`. Successful reads write audit `submission.exceptional_review.viewed` (actor, request, version, scope `vicdean_exceptional`, no private content).

**Overview discovery.** `GET /api/v1/tfe-overview/theses` includes nullable `exceptional_approval_version_id` on each `ThesisOverviewRead` only for callers holding both `Role.VICEDEAN` and `SUBMISSION_EXCEPTIONAL_APPROVAL`. It is populated for the displayed attempt only when that attempt is `UNDER_REVIEW` or `EXPIRED`, its submission is `OPEN` with an `ACTIVE` version, and no later attempt exists for the same thesis/term; every other caller and row receives `null`. The eligibility status/later-attempt rules are shared with the exceptional-review context. The overview field exposes no check notes, evaluation scores, notice content, or exceptional reasons and performs no exceptional-review access-log/audit write; opening the action target invokes the existing exceptional page and its audit. The TFE overview theses table renders a conditional exceptional-approval row action alongside the thesis-detail link only for this field, while the Committee and defence overview remains a read-only projection without the action.

#### Exceptional approval command

`POST /api/v1/submission-versions/{version_id}/exceptional-approval` — permission `SUBMISSION_EXCEPTIONAL_APPROVAL` and `Role.VICEDEAN` explicitly; CSRF/full session. Body `ExceptionalApprovalRequest`:

- `reason_category`: enum §2.5;
- `reason`: mandatory nonblank string, trimmed <mark class="revision">1–320 characters (`paragraph`);</mark>
- `expected_attempt_version`: integer `>= 1`;
- `checks`: list of `{check_type, outcome, notes?}` for missing/invalid check types only (may be empty);
- `evaluation`: optional `{scores: [{dimension_id, score}]}` required (with a complete valid score set) when no reusable completed evaluation exists; must be omitted/null when reusable;
- `private_notice`: optional string (same normalization/limit as §6.4), permitted only when no unfrozen notice draft exists; null/omitted otherwise.

In one write transaction, lock/re-read the attempt row and apply:

1. Check `expected_attempt_version == attempt.version` (else `409 STALE_VERSION`). Require `Role.VICEDEAN` and permissions (else `403 NOT_AUTHORIZED`); `SUBMISSION_EXCEPTIONAL_APPROVAL` is reserved to `VICEDEAN` even for superusers. Require an active uploaded version belonging to the attempt, attempt status `UNDER_REVIEW` or `EXPIRED`, not `CANCELLED`, and no later attempt (P3.1 later-attempt guard; if one exists return `409 EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS` and target that attempt). Missing/ineligible target returns `409 EXCEPTIONAL_APPROVAL_NOT_ELIGIBLE`.
2. Validate reason/category (fields `body.reason_category`, `body.reason`; length/required errors). Determine `previous_attempt_status`, `previous_additional_call_eligible_at`, `submission_deadline`, `deadline_override = now >= call.submission_deadline`, and `original_approver_teacher_id` (current advisor/tutor teacher if present).
3. Create and flush the immutable `ExceptionalApproval` row with actor/reason/category/prior state/prior eligibility/deadline snapshot/override/approved_at=`now` before linking exception records.
4. For checks: existing valid current-approver declarations (required pair, `NORMAL`, recorded by the current approver) are reused with their original actor/time/mode preserved and linked to the exceptional approval via `exceptional_approval_id = exception.id`; they must not appear in `checks` (else `409 REVIEW_RECORD_ALREADY_EXISTS`). Missing or invalid types must be present in `checks` (else `409 SUBMISSION_REVIEW_INCOMPLETE` with `checks.<TYPE>`). Create/update each missing/invalid declaration with actor, `recorded_at = now`, `recording_mode = EXCEPTIONAL`, `exceptional_approval_id = exception.id`, audit `submission.check.recorded`/`updated` including exception ID/reason. Confirm all required affirmative declarations are then valid.
5. For the advisor evaluation: if a valid `COMPLETED` evaluation by the current approver exists, reuse its scores, bound rubric, completion actor, and authoring timestamps and reject a supplied `evaluation` with `409 REVIEW_RECORD_ALREADY_EXISTS`. Otherwise `evaluation` must supply a complete valid score set for every dimension of the bound rubric (if a `DRAFT` exists, its bound scheme/rubric is preserved and its scores are replaced; if none exists, bind the active scheme for the thesis level). Create/update to `COMPLETED`, set `updated_by_user_id`/`completed_by_user_id` to the vice-dean and `completed_at = now`, preserve prior draft in audit before-JSON, and audit `submission.evaluation.submitted` with exception ID/reason.
6. For the private notice: if an unfrozen notice draft exists, reuse its content/author/recording mode, link `exceptional_approval_id = exception.id`, and reject supplied `private_notice` with `409 PRIVATE_NOTICE_EXISTS`; if none exists and `private_notice` is nonblank, create a row with `recording_mode = EXCEPTIONAL`, `exceptional_approval_id = exception.id`, actor IDs, audit `submission.private_notice.saved` with exception ID/reason; null/omitted creates no notice. Then freeze the evaluation (link `exceptional_approval_id` at freeze), freeze the notice if present, set `frozen_by_user_id` to the vice-dean, write `submission.evaluation.frozen`/`submission.private_notice.frozen`.
7. Call `lock_submission_for_approval` from P3.2 and `approve_exceptional` from P3.1 in the same transaction, passing `exceptional_record=exception`, `reason=clean_reason`, actor, request/IP, and `reconciliation_hook=self.reconciliation_hook`. P3.1 enforces `UNDER_REVIEW`/`EXPIRED`, `Role.VICEDEAN`/permission, later-attempt guard, sets `APPROVED_FOR_DEFENCE`/`approved_at`, clears `additional_call_eligible_at` and reactivates an expired term enrolment/outcome when the previous status was `EXPIRED`, and invokes the reconciliation hook for expired targets. P3.3 records audit `submission.exceptional_approval.recorded` and `submission.version.approved` with approval kind `EXCEPTIONAL`, exception ID, reason/category, previous status, deadline override, reused and newly created record IDs, and invokes the approval hook once with `ApprovalKind.EXCEPTIONAL`. Return `200 ApprovalResultRead`.
8. No path creates a normal approval, reversal, reopen, general substitution/delegation, or clerk reassignment. The same freeze, lock, no-reversal, dossier/access/notification hooks, and visibility rules apply as normal approval. Post-deadline/`EXPIRED` eligibility clearing, enrollment reactivation, calendar visibility, and appointment reconciliation effects belong to P3.1/P3.4 hooks, not P3.3; P3.3 only records the override/exception and invokes the hooks inside the transaction with no email I/O.

## 8. Authorization, visibility, audit, and P3.4 interfaces

### 8.1 Permissions and roles

P3.3 adds to `backend.modules.identity.roles`:

- `SUBMISSION_REVIEW` — current approver saves/submits advisor evaluation and private notice, and reads review context;
- `CHECK_RECORD` — current approver records/updates affirmative check declarations;
- `SUBMISSION_APPROVE` — current approver approves before deadline;
- `EVALUATION_SCHEME_READ`, `EVALUATION_SCHEME_WRITE`.

Role grants: `TEACHER` receives `SUBMISSION_REVIEW`, `CHECK_RECORD`, `SUBMISSION_APPROVE`, `EVALUATION_SCHEME_READ`; `VICEDEAN` receives `EVALUATION_SCHEME_READ` (and retains only its existing `SUBMISSION_EXCEPTIONAL_APPROVAL`, `SUBMISSION_OPERATIONAL_READ`, etc.); `CLERK_PLAIN` receives `EVALUATION_SCHEME_READ`; `CLERK_ADMIN` receives `EVALUATION_SCHEME_READ` only; `DEGREE_COORDINATOR` and `STUDENT` receive no new P3.3 permission; `SUPERUSER` receives all permissions through the role matrix but `SUBMISSION_EXCEPTIONAL_APPROVAL` remains `VICEDEAN`-only and normal review/approval still requires the current-approver relation. `VICEDEAN` obtains no normal approver/check/review permission from that role; a person who is also the actual current approver may act normally only through the Teacher baseline and object relationship, never through the exceptional permission.

Object-level authorization is required on every endpoint. A student never sees checks, advisor evaluation, private notice, or exceptional records; committee members/other teachers never see them through P3.3; operational roles keep metadata-only reads without private evaluation, notice content, or file content. External advisors never authenticate or act. Clerks/coordinators cannot record checks or intervene in stale/abandoned reviews. All denials return `403 NOT_AUTHORIZED` (or `404` for missing resources) without leaking review content.

### 8.2 Audit and sensitive-access logging

All writes in §4–§7 write audit inside the same transaction with actor, request ID/IP, before/after JSON where applicable, and stable actions: `evaluation_scheme.created|updated|activated|retired`, `submission.check.recorded|updated`, `submission.evaluation.saved|submitted|frozen`, `submission.private_notice.saved|cleared|frozen`, `submission.review.viewed`, `submission.exceptional_review.viewed`, `submission.exceptional_approval.recorded`, and `submission.version.approved`. Exceptional audit includes reason/category, previous attempt state, prior eligibility, deadline override, actor, original approver context, exception ID, and reused/created record IDs. No email, outbox delivery, or other network I/O occurs inside these transactions; no evaluation/notice content is logged in generic application logs or problem responses.

### 8.3 Frozen interfaces consumed by P3.4

`backend.modules.reviews.lifecycle` freezes these helpers (ORM returns, valid only for authorized server-side callers; API serializers still enforce projection/visibility):

- `get_check_results(session, version_id) -> list[CheckResult]` (ordered by check type);
- `get_advisor_evaluation(session, version_id) -> Evaluation | None`;
- `get_frozen_advisor_evaluation(session, version_id) -> Evaluation | None` (only `FROZEN` with snapshot);
- `get_private_notice(session, version_id) -> PrivateApproverNotice | None`;
- `get_frozen_private_notice(session, version_id) -> PrivateApproverNotice | None` (only `frozen_at` non-null);
- `get_exceptional_approval(session, version_id) -> ExceptionalApproval | None`.

`backend.modules.reviews.lifecycle.ApprovalLifecycleHook` defines:

```python
class ApprovalLifecycleHook:
    def on_approved(
        self,
        session: Session,
        *,
        attempt: ThesisAttempt,
        version: SubmissionVersion,
        approval_kind: ApprovalKind,
        exceptional_approval: ExceptionalApproval | None,
        actor_user_id: str | None,
        at: datetime,
        request_id: str | None = None,
        ip_address: str | None = None,
    ) -> None: ...
```

The P3.3 default is a no-op. It is invoked exactly once per newly committed normal/exceptional approval, after the review records are frozen, the submission is locked, the attempt transitioned, and audits are written, inside the same transaction. P3.4 installs dossier/access-grant/notification effects through this hook without changing P3.3 contracts; it must not add evaluation/checks to the dossier. `ReviewService` accepts injected `approval_hook`, `reconciliation_hook` (P3.1 `ReconciliationHook` type), and `clock`; the default reconciliation hook is a no-op and is passed to `approve_exceptional`. P3.4 reads the approved version/files via P3.2 helpers, the frozen private notice via `get_frozen_private_notice`, and the exception record via `get_exceptional_approval`; P3.3 implements no dossier projection, access grants, notifications, reminders, or appointment/eligibility reconciliation.

## 9. Evaluation-scheme administration UI contract

P3.3 includes a functional bilingual administration screen at `/admin/evaluation-schemes` in the existing `admin` navigation group, route-guarded to `SUPERUSER` only and linked from the administration rail for `SUPERUSER` (API enforces permissions regardless of UI). It follows the [frontend style guide](../../guides/frontend-style-guide.md) and existing shared components/styles; no one-off palette, navigation pattern, or raw API `detail` as primary copy is introduced.

- Lists schemes with level/status filters, active/retired/draft status, version number, rubric title, dimension count, and created/activated/retired timestamps; active scheme for each level is visually identified.
- Supports creating a draft (with a complete valid advisor rubric or copied from an existing scheme), editing a draft's rubric title and ordered dimensions (add/remove/reorder, title, description, integer weight), showing a live weight sum and action-specific validation when it is not 100 or fields are invalid, saving with optimistic `version` (stale conflict prompts refresh via `ProblemAlert`), and activating a draft with confirmation; after activation the previous active version is shown as retired.
- Active/retired schemes are read-only: no edit, delete, or Phase 4-field controls. Validation/conflict/authorization errors use stable codes mapped to localized Catalan/English `ProblemAlert` copy; raw `detail` stays secondary/opt-in. P3.3 supplies functional UI tests (list, create, edit, validation, stale conflict, activate, role guard); P3.5 integrates the screen into phase-wide role-surface and 390/1440 px visual checks without changing this contract.

## 10. Contract verification

- Migration tests on fresh `0041_submission_storage_versioning` and populated P3.1/P3.2-schema databases: seven tables, constraints/indexes, partial unique active-level index, seed schemes/rubrics/dimensions exact content/weights/Phase 4 null fields, linear chain, downgrade/upgrade preserves P3.1/P3.2 rows, metadata parity/schema-check. Migration `0045_review_text_limits` tests create pre-0045 over-limit check notes and exceptional reasons and verify truncation to 300 characters, preservation of an existing notice, strict 300/2,500 constraints, and downgrade/upgrade behavior. <mark class="revision">Amendment 001/`0046_text_length_categories` supersedes the 300 limits with 320 (`paragraph`) and keeps the private notice at 2,500 (`page`); tests cover the new checks and truncation/collision policy.</mark>
- Scheme administration tests: role/permission matrix; read filters/pagination; create/copy/update validation (weights sum 100, integer 1–100, 1–20 dimensions, duplicate normalized titles, length bounds, Phase 4 fields/committee rubric rejected); draft-only edit/activate; one active per level; activation retires old atomically; concurrent activation loser; immutable active/retired; audits; existing evaluations remain bound after activation.
- Check tests: advisor modality A and tutor modality B allowed; other teacher/co-advisor/student/clerk/vice-dean non-exceptional denied; no evidence endpoint/field exists; only affirmative pairs; notes limit/trim; only active current version under review before deadline; stale expected version; fresh per-version rows after replacement; audit.
- Evaluation tests: level scheme binding; draft partial save/reopen; submit completeness; two-decimal bounds/rejection; exact integer half-up arithmetic examples; editing completed resets draft; freeze snapshot exact content/immutability; new scheme doesn't alter existing evaluation; missing active scheme fails closed; stale/validation errors; audits.
- Notice tests: optional draft, normalization/2,500 limit, clear draft, freeze/immutable at approval, no student/committee/operational content, exceptional reuse/conflict.
- Normal approval tests: both valid declarations + completed evaluation required; missing/invalid prerequisites `SUBMISSION_REVIEW_INCOMPLETE`; strict `now < submission_deadline` (exact equality rejected with `APPROVAL_DEADLINE_PASSED`); current-approver and role/object checks; freezes evaluation/notice, calls P3.2 lock and P3.1 approval, audit/hook once, response; upload after approval rejected; no reversal/reopen/not-approved/request-changes endpoint/state/reason; stale/repeated/concurrent upload vs approval vs expiry serialization.
- Exceptional tests: `VICEDEAN`-only (clerk/coordinator/approver/superuser-without-vice-dean denied); mandatory reason/category/no evidence fields; eligible pre/post-deadline `UNDER_REVIEW` and no-later-attempt `EXPIRED`; no submission/CANCELLED/invalid status denial; later-attempt guard/target; reuse valid current-approver checks/completed evaluation/draft notice; missing checks/evaluation/notice recorded by vice-dean with exception/actor links; payload conflicts; active version requirement; deadline override/previous state/eligibility/audit; same freeze/lock/attempt effects; P3.1 clears expired eligibility/reactivates enrollment and calls reconciliation hook; hook once; no normal/exceptional path emails in transaction; immutable record. Overview discovery tests cover the `VICEDEAN`-only `exceptional_approval_version_id` for eligible, expired, locked, and later-attempt rows, `null` for non-`VICEDEAN` callers including superusers, bounded batched reads, and the overview theses row action for the `submission-review` fixture. Exceptional-context coverage also verifies `original_approver_display_name` resolves from the linked person and is `null` when no internal approver is present.
- Read/queue tests: queue scope/filter/order/pagination/readiness and bounded query count; review context active/prior, no cross-version leakage, sensitive read audit; operational metadata contains no private fields; scheme list/detail bounded.
- UI tests for `/admin/evaluation-schemes` role guard, list/create/edit/validation/stale/activate, Catalan/English copy keys and localized `ProblemAlert` errors; OpenAPI/client synchronized; `make check`, `make schema-check`, `make api-check` pass.
- P3.3 records package verification/close-out in `plan.md`; defects go to `bugs-NNN`, scope changes to an amendment, not this spec.

## 11. Errors

Use existing RFC 9457/error-code conventions. Stable codes introduced or reused by P3.3: `SUBMISSION_REVIEW_INCOMPLETE` (409), `EXCEPTIONAL_APPROVAL_NOT_ELIGIBLE` (409), `PRIVATE_NOTICE_EXISTS` (409), `NO_ACTIVE_EVALUATION_SCHEME` (409), `EVALUATION_SCHEME_NOT_EDITABLE` (409), `EVALUATION_SCHEME_INCOMPLETE` (409), `SUBMISSION_VERSION_NOT_ACTIVE` (409), `REVIEW_RECORD_ALREADY_EXISTS` (409), `SUBMISSION_LOCKED` (409), `SUBMISSION_DEADLINE_PASSED` (409), `APPROVAL_DEADLINE_PASSED` (409), `ATTEMPT_TRANSITION_INVALID` (409), `EXCEPTIONAL_APPROVAL_LATER_ATTEMPT_EXISTS` (409), `STALE_VERSION` (409), `VALIDATION_ERROR` (422), `NOT_AUTHORIZED` (403), `NOT_FOUND` (404). Validation messages are field-level diagnostics; P3.5 maps stable codes/field errors to localized `ProblemAlert` copy.
