<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 4 | 2026-12-21 | Added automatic human-readable `display_filename` for submission files (student, truncated thesis title, call, version, validated extension; ASCII-safe, 100-character cap), with `original_filename` retained as immutable provenance and used no longer as the primary display/download name. | — |
| 3 | 2026-12-21 | Added read-only submission-file access for internal teacher co-advisors (`SUBMISSION_CO_ADVISOR_READ`, `co_advisor` access-log scope) without review/approval rights or dossier access; kept operational roles denied raw file content. | — |
| 2 | 2026-12-20 | Recorded the owner decision to set the default manuscript per-file limit to 200 MB and keep the 1 GB auxiliary limit, aligned with the proxy request-body allowance. | — |
| 1 | 2026-12-19 | New document. Frozen at P3.2 kickoff: submission/version/file models, content-addressed storage and validation ports, upload/download/read contract, durability, retry/idempotency, budgets, cleanup, and concurrency boundaries. | — |

# Spec 002 — Submission storage and versioning

- **Phase:** 3
- **Type:** Spec
- **Status:** Active — frozen at P3.2 kickoff; default manuscript limit revised 2026-12-20
- **Opened:** 2026-12-19
- **Package:** P3.2
- **Authoritative inputs:** [planning brief](planning-brief.md) D3 and D4 visibility/download rules; [plan](plan.md) §§2.1, 2.2, 2.6, 7; [spec-001](spec-001-term-enrolment-attempt-lifecycle.md) attempt transitions and migration order.
- **Related:** [Architecture §§7.6, 7.9, 8.3, 12.2, 12.5, 13.1](../../architecture.md), [detail register](detail-register.md) Q-105–Q-106, [authorization model](../../guides/authorization-model.md), [API conventions](../../guides/api-conventions.md).

This spec is a technical contract only. Package outcome, slices, acceptance ownership, and close-out stay in `plan.md`.

## 1. Scope

P3.2 owns:

1. the `Submission`, `SubmissionVersion`, and `FileObject` models and migration `0041_submission_storage_versioning`;
2. the storage port and local content-addressed volume;
3. the validation port and built-in manuscript/auxiliary validation;
4. streamed multipart upload, durable write ordering, idempotency/retry, failure cleanup, budgets, and capacity warnings;
5. student/current-approver submission, version, and file read/download endpoints with object-level authorization and sensitive-access logging;
6. the active-version/lock interface consumed by P3.3 and P3.4, plus temp/orphan cleanup and integrity verification.

Not in P3.2:

- `CheckResult`, evaluation scheme/rubrics/evaluations, private notice, approval actions, or exceptional approval (P3.3);
- `SubmissionAccessGrant`, committee dossier projection/download endpoints, access-log read/retention surfaces, or notification/reminder delivery (P3.4);
- archive inspection, antivirus/malware scanning, or external scanner integration (deferred behind the validation port);
- object-storage production cutover, public manuscript downloads, retention deletion, or any hard version-count cap (later phases; no automatic version deletion exists).

## 2. State vocabulary

### 2.1 Submission

`SubmissionStatus` in `backend.shared.domain`:

- `OPEN` — versions may be uploaded while the attempt is unapproved and before the submission deadline.
- `LOCKED` — a version is approved for defence; no further version can be uploaded and no reversal/reopen exists in Phase 3.

### 2.2 SubmissionVersion

`SubmissionVersionStatus`:

- `ACTIVE` — the single current version of the submission. It becomes the approved version in place when the submission locks.
- `SUPERSEDED` — an immutable earlier version retained for history and downloads.

`SubmissionVersion.approved_at` is null until approval locks the submission; `superseded_at` is set when a replacement supersedes the version. There is no persisted draft/validating version state: an upload exists only after validation, durable storage, and metadata commit.

### 2.3 FileObject

`SubmissionFileKind`: `MANUSCRIPT` (exactly one) and `AUXILIARY` (zero or one). A version is created only together with exactly one manuscript `FileObject` row; an auxiliary row is optional. No version, file row, or content-addressed object is deleted automatically.

## 3. Data model and migration (`0041_submission_storage_versioning`)

Table naming follows the entity names: `submission`, `submission_version`, `file_object`. All IDs are UUIDv7 text; timestamps are UTC; enums are text with `CHECK` constraints; binary content is never stored in the database.

### 3.1 `Submission` (`submission`)

Columns: `id`, `attempt_id` FK `thesis_attempt.id` restrict, `status` (`OPEN`/`LOCKED`, default `OPEN`), `locked_at` nullable UTC, `locked_by_user_id` nullable FK `auth_user.id` set-null, `version` optimistic (`>= 1`), `created_at`, `updated_at`.

Constraints/indexes:

- unique `uq_submission_attempt` on `attempt_id` (one submission per attempt);
- check `ck_submission_status_lock`: `OPEN` implies `locked_at IS NULL`; `LOCKED` implies `locked_at IS NOT NULL`;
- check `version >= 1`;
- index on `status`.

### 3.2 `SubmissionVersion` (`submission_version`)

Columns: `id`, `submission_id` FK `submission.id` restrict, `version_number` integer `>= 1`, `status` (`ACTIVE`/`SUPERSEDED`), `uploaded_by_user_id` nullable FK `auth_user.id` set-null, `upload_idempotency_key` string(128) non-null, `upload_fingerprint` string(64) non-null, `created_at`, `superseded_at` nullable UTC, `approved_at` nullable UTC.

Constraints/indexes:

- unique `uq_submission_version_number` on `(submission_id, version_number)`;
- partial unique `uq_submission_version_active` on `submission_id` where `status = 'ACTIVE'` (SQLite and PostgreSQL);
- partial unique `uq_submission_version_approved` on `submission_id` where `approved_at IS NOT NULL`;
- unique `uq_submission_version_idempotency` on `(uploaded_by_user_id, upload_idempotency_key)`;
- check `version_number >= 1`, status values, and `status <> 'SUPERSEDED' OR superseded_at IS NOT NULL`;
- indexes on `submission_id`, `(submission_id, status)`, and `approved_at`.

`version_number` starts at 1 and increases by one per committed replacement. Versions are immutable after commit; only the internal `ACTIVE -> SUPERSEDED` transition and the one-time `approved_at` set on lock mutate a version row.

### 3.3 `FileObject` (`file_object`)

Columns: `id`, `submission_version_id` FK `submission_version.id` restrict, `file_kind` (`MANUSCRIPT`/`AUXILIARY`), `original_filename` string(255), `media_type` string(100), `size_bytes` integer `> 0`, `sha256` string(64), `storage_key` string(255), `uploaded_by_user_id` nullable FK `auth_user.id` set-null, `created_at`.

Constraints/indexes:

- unique `uq_file_object_version_kind` on `(submission_version_id, file_kind)` (at most one file of each kind per version);
- check `file_kind` values, `size_bytes > 0`, and `length(sha256) = 64`;
- indexes on `submission_version_id`, `sha256`, and `storage_key`.

`storage_key` is the private content-addressed key defined in §4.2. It is never returned in API schemas, problem details, browser-facing headers, or audit JSON. File rows are immutable and never deleted by application code.

### 3.4 Migration

`0041_submission_storage_versioning` revises `0040_term_enrolment_lifecycle` (P3.1) and is the next linear revision after it in the merged chain. P3.1 and P3.2 may develop in parallel, but P3.2 never revises `0039_topic_request_access` directly or edits a prior migration.

The upgrade creates the three tables, indexes, and constraints above; there is no Phase 2 submission data to backfill and no change to `term_enrolment`, `thesis_attempt`, or `thesis_term_outcome`. Downgrade drops `file_object`, `submission_version`, and `submission` in dependency order and leaves P3.1 data intact. Fresh and populated upgrade/downgrade paths are covered by migration tests; metadata matches the migration (`make schema-check`).

## 4. Storage port and local content-addressed volume

### 4.1 Port boundary

`backend.modules.submissions.storage` defines a `StoragePort` protocol and a Phase 3 `LocalContentAddressedStorage(root=settings.files_root)` implementation. Domain and API code depend only on the port.

The port supports:

- creating/reserving a temporary path on the same filesystem as the object volume;
- finalizing a validated temporary file to its content-addressed key with `fsync` + atomic rename + parent-directory `fsync`;
- opening an existing object read-only as a stream;
- verifying an object's size and SHA-256 by re-hashing;
- removing a temporary file;
- iterating stored objects and deleting an unreferenced object for orphan cleanup only.

The local implementation:

- resolves `files_root`, creates `tmp/` and `objects/sha256/` lazily, uses restrictive permissions (files `0600`, directories `0700`), and refuses symlinks or non-regular files;
- streams to `<files_root>/tmp/<uuid7>.part` and stores finalized objects at `<files_root>/objects/sha256/<first-two-hex>/<remaining-62-hex>`;
- defines `storage_key = "objects/sha256/<first-two-hex>/<server-sha256>"` relative to `files_root`; keys are computed only from validated server-computed checksums, never from client filenames or paths;
- writes the temp file, verifies the streamed SHA-256/size, `fsync`s the file, atomically moves it to the object key (`os.replace` on the same filesystem), and `fsync`s the destination directory before returning;
- if an object already exists at the key, the verified replacement is idempotent and atomically becomes that key; content-addressed dedupe means identical bytes occupy one path;
- raises a storage failure (mapped to `SUBMISSION_STORAGE_UNAVAILABLE`) rather than leaving a partial object visible at a content key; the caller removes temp files on every failure path;
- never logs or returns `storage_key` in API responses or browser-facing output.

Download handlers check object presence and size before streaming. Integrity verification (§8) re-hashes stored objects and reports missing/size/checksum mismatches.

### 4.2 Durable write order

The upload path follows this order strictly:

1. validate request shape, permissions/relationship, and attempt/deadline/lock preconditions in a read transaction;
2. stream and hash each upload part to its temp file, enforcing per-file limits and built-in validations while streaming;
3. run the validation port (§5); on any failure remove both temp files and return the error with no database write;
4. `fsync` each temp file and atomically finalize each content-addressed object (file `fsync`, atomic rename, directory `fsync`);
5. open one `Database.write_session()`, re-lock/re-read and revalidate all state/preconditions, create the metadata, call the P3.1 attempt helper on first submission, write audit, and commit;
6. return success only after both files and the metadata transaction are durable.

If step 4 fails, no metadata is written. If step 5 fails or rolls back, the finalized objects become unreferenced orphan candidates for cleanup; no active version or file row exists and any previous active version is unchanged. A crash after step 4 and before step 5 leaves only cleanup-safe orphans. No file streaming or `fsync` occurs inside a database transaction.

## 5. Validation port, file rules, and limits (Q-105)

### 5.1 Built-in file rules

The upload accepts exactly one `manuscript` part and at most one `auxiliary` part; any other file part or repeated kind is rejected.

| Kind | Allowed extension | Accepted declared media type (stored normalized) | Content/signature check |
|---|---|---|---|
| `MANUSCRIPT` | `.pdf` (case-insensitive) | `application/pdf` | Non-empty; `%PDF-` header within the first 1,024 bytes and `%%EOF` within the last 1,024 bytes |
| `AUXILIARY` | `.zip` | `application/zip`, `application/x-zip-compressed` → `application/zip` | Non-empty; ZIP local/empty/spanned signature (`PK\x03\x04`, `PK\x05\x06`, or `PK\x07\x08`) |
| `AUXILIARY` | `.tar.gz` or `.tgz` | `application/gzip`, `application/x-gzip` → `application/gzip` | Non-empty; gzip signature `1f 8b` |

The auxiliary allowlist is the two archive families above (`.zip` and gzip-compressed tar). It is code-owned and fixed in Phase 3, not runtime-extensible; changing it requires a spec/contract update. Archive contents are not opened or extracted in Phase 3. Filenames are reduced to their basename (both `/` and `\` separators), must be non-empty after normalization, contain no NUL/control characters, and are stored at most 255 characters; the stored display name never determines a filesystem path.

### 5.2 Validation port for deferred archive/AV scanning

`backend.modules.submissions.validation` defines `FileInspectionPort.inspect(context)`, receiving kind, normalized filename, normalized media type, size, SHA-256, temp path, and attempt/thesis IDs. Built-in structural/media/size checks run first; an inspection rejection aborts the upload with a validation failure (no metadata and no active version change). Phase 3 injects `NoInspectionPort` only (`Settings.submission_inspection_provider = "none"`); no archive parser or AV scanner is implemented. Tests inject a rejecting/failing inspection adapter to prove the hook point and cleanup; future scanners plug in here without changing the upload API or storage port.

### 5.3 Limits, budgets, and configuration

All configuration is environment settings under the `TFEM_` prefix, validated at startup; P3.2 adds no admin API/UI for limits. Defaults and bounds:

| Setting | Default | Validation |
|---|---|---|
| `submission_manuscript_max_bytes` (`TFEM_SUBMISSION_MANUSCRIPT_MAX_BYTES`) | `200_000_000` | `>= 1` and `<= submission_manuscript_budget_bytes` |
| `submission_auxiliary_max_bytes` (`TFEM_SUBMISSION_AUXILIARY_MAX_BYTES`) | `1_000_000_000` | `>= 1` and `<= submission_auxiliary_budget_bytes` |
| `submission_manuscript_budget_bytes` (`TFEM_SUBMISSION_MANUSCRIPT_BUDGET_BYTES`) | `40_000_000_000` | `>= submission_manuscript_max_bytes` |
| `submission_auxiliary_budget_bytes` (`TFEM_SUBMISSION_AUXILIARY_BUDGET_BYTES`) | `60_000_000_000` | `>= submission_auxiliary_max_bytes` |
| `submission_capacity_warning_percent` (`TFEM_SUBMISSION_CAPACITY_WARNING_PERCENT`) | `80` | `1..100` |
| `submission_temp_ttl_minutes` (`TFEM_SUBMISSION_TEMP_TTL_MINUTES`) | `1440` | `1..10080` |
| `submission_orphan_grace_minutes` (`TFEM_SUBMISSION_ORPHAN_GRACE_MINUTES`) | `1440` | `1..10080` |
| `submission_cleanup_batch_size` (`TFEM_SUBMISSION_CLEANUP_BATCH_SIZE`) | `100` | `1..1000` |
| `submission_inspection_provider` (`TFEM_SUBMISSION_INSPECTION_PROVIDER`) | `"none"` | `none` only in Phase 3 |

The Compose web proxy sets `client_max_body_size 1200m;` (1,200 MiB = 1,258,291,200 bytes), above the combined 200 MB manuscript plus 1 GB auxiliary payload (1,200,000,000 bytes) plus multipart framing overhead, so the API per-file limits remain reachable through nginx.

Per-file limits are enforced while streaming and again in the write transaction; a file at or below the limit is accepted, one byte over is rejected with `SUBMISSION_FILE_TOO_LARGE` (413). Aggregate budgets are advisory: usage for each kind is the sum of `FileObject.size_bytes` for that kind (logical retained-version bytes; content dedupe may use less disk). Uploads are never rejected solely for exceeding an aggregate budget and versions are never auto-deleted. When post-upload usage is at or above `submission_capacity_warning_percent`, the service logs a structured capacity warning and exposes the metrics in §8. No hard version-count cap exists.

## 6. Upload API and idempotency (Q-106)

### 6.1 Endpoint and request

`POST /api/v1/attempts/{attempt_id}/submissions` — `multipart/form-data`, permission `SUBMISSION_UPLOAD`, CSRF/origin/authentication required.

Parts:

- `manuscript` file part (required, exactly one);
- `auxiliary` file part (optional, at most one);
- `expected_active_version_id` text part (required when an active version exists; omitted/blank on first submission).

Headers:

- `Idempotency-Key` required, `^[A-Za-z0-9._:-]{1,128}$`;
- normal session cookie, `X-CSRF-Token`, origin checks.

There is no resumable/chunked upload in Phase 3: one request carries the full file set, streamed to temp files without buffering the full body in memory. Streaming uses bounded chunks (1 MiB); the configured per-file limit aborts the stream as soon as exceeded.

Client-side request rules:

- student must own the attempt (same own-attempt relation as `SUBMISSION_READ_SELF`);
- first upload requires attempt `ENROLLED` and no active version; replacement requires `UNDER_REVIEW` and an active version whose id matches `expected_active_version_id`;
- server clock must satisfy `now < call.submission_deadline` strictly; equality/past returns `SUBMISSION_DEADLINE_PASSED`;
- locked submission returns `SUBMISSION_LOCKED`; `APPROVED_FOR_DEFENCE`, `EXPIRED`, `CANCELLED`, `CLOSED`, `DEFENDED`, or missing attempt status returns `ATTEMPT_NOT_SUBMITTABLE` (or `NOT_FOUND` for a missing attempt).

### 6.2 Idempotency, replay, and dedupe

The request fingerprint is a canonical SHA-256 over the attempt id, normalized `expected_active_version_id`, and each requested file's kind, normalized filename, normalized media type, size, and SHA-256. The idempotency key is scoped to the uploading actor with unique `(uploaded_by_user_id, upload_idempotency_key)`.

- New committed version → `201 Created`, `SubmissionUploadResultRead` with `replayed=false`.
- Same actor + same key + same fingerprint after a successful commit → `200 OK`, the existing version representation, `replayed=true`; no new version/file row/object/audit/hook call. Replay works even if the version was later superseded.
- Same actor + same key + different fingerprint or different attempt → `409 IDEMPOTENCY_KEY_CONFLICT`.
- A replacement with a new key whose file content (kinds, SHA-256, size, normalized media type) exactly equals the current active version and correct `expected_active_version_id` → `200 OK`, existing active version, `replayed=true`; no duplicate version or object metadata.
- Failed validation/storage requests write no idempotency record, so a corrected retry may reuse the key.

### 6.3 Transaction, concurrency, and attempt transition

The write transaction locks/re-reads the `thesis_attempt` row (`BEGIN IMMEDIATE` on SQLite; row lock/`FOR UPDATE` on PostgreSQL), then re-reads the call deadline, submission, active version, idempotency key, and budget usage. It rechecks authorization, status, lock, deadline, expected active version, validation result, and per-file limit.

- First committed version: create `Submission`, `SubmissionVersion` `version_number=1` `status=ACTIVE`, and its `FileObject` rows; call `backend.modules.enrolment.lifecycle.mark_under_review(session, attempt_id, at=now)` from [spec-001 §5](spec-001-term-enrolment-attempt-lifecycle.md#5-attempt-transition-service-contract) in the same transaction.
- Replacement: previous `ACTIVE` version becomes `SUPERSEDED` with `superseded_at=now`; new version gets `version_number = previous + 1`, `status=ACTIVE`; attempt remains `UNDER_REVIEW`; `Submission.version` and `updated_at` advance.
- Approval/deadline races serialize on the same attempt row and transaction: whichever commits first wins. A concurrent loser returns `SUBMISSION_LOCKED`/`SUBMISSION_DEADLINE_PASSED`/`ATTEMPT_NOT_SUBMITTABLE`/`STALE_VERSION` as applicable. Concurrent first uploads or replacements with the same expected active version yield exactly one new version; the other returns `409 STALE_VERSION` (or an idempotent replay as above). Unique constraints are the database backstop.
- No upload may follow an approved/locked submission or occur at/after the deadline, regardless of whether the deadline worker has run.
- A transactional hook `SubmissionLifecycleHook.on_version_uploaded(session, version, previous_version_id, actor_user_id, at)` is defined; its Phase 3 default is a no-op. It is invoked once per newly committed version inside the transaction, never on replay/conflict/failure; P3.4 installs its outbox notification hook without changing the upload contract. No email or other I/O occurs in the transaction.

### 6.4 Refresh and errors

After uploading a new version, earlier P3.3 check declarations and advisor evaluation belong to the superseded version only; P3.3 must require fresh review records for the new active version. The response returns `SubmissionUploadResultRead` (`version: SubmissionVersionRead`, `replayed: boolean`).

Validation errors use RFC 9457 with `errors[].field` (`body.manuscript`, `body.auxiliary`, `body.expected_active_version_id`, `header.Idempotency-Key`) and stable diagnostic messages. File failures:

| Condition | Status/code | Field message (diagnostic; UI maps localized copy) |
|---|---|---|
| Missing manuscript, repeated kind, or unexpected file part | `422 SUBMISSION_VALIDATION_FAILED` | `"A manuscript PDF is required."`, `"Only one manuscript file is allowed."`, `"Only one auxiliary file is allowed."`, `"Unexpected file part."` |
| Missing/invalid `Idempotency-Key` or missing required `expected_active_version_id` | `422 VALIDATION_ERROR` | `"Idempotency-Key is required."`, `"The active version must be specified."` |
| Empty file | `422 SUBMISSION_VALIDATION_FAILED` | `"The file is empty."` |
| Extension / declared type not allowed | `415 SUBMISSION_FILE_TYPE_NOT_ALLOWED` | `"The file extension is not allowed."`, `"The file type is not allowed."` |
| Signature/content mismatch or invalid PDF structure | `422 SUBMISSION_VALIDATION_FAILED` | `"The file content does not match its declared type."`, `"The manuscript is not a valid PDF."` |
| Per-file limit exceeded while streaming | `413 SUBMISSION_FILE_TOO_LARGE` | `"The file exceeds the configured size limit."` |
| Storage port failure | `503 SUBMISSION_STORAGE_UNAVAILABLE` | no primary UI detail; generic localized storage error |

P3.5 maps stable codes/field errors to localized `ProblemAlert` copy; raw `detail` is never the primary UI message.

## 7. Read/download API, authorization, and P3.3/P3.4 interfaces

### 7.1 Endpoints and permissions

New Phase 3 permissions added by P3.2: `SUBMISSION_READ_SELF`, `SUBMISSION_UPLOAD`, `SUBMISSION_DOWNLOAD_SELF`, `SUBMISSION_APPROVER_READ`, `SUBMISSION_OPERATIONAL_READ`; item 9 adds `SUBMISSION_CO_ADVISOR_READ` for internal teacher co-advisors. Role grants follow the Phase 3 matrix: `STUDENT` gets the three self permissions; `TEACHER` gets `SUBMISSION_APPROVER_READ` and `SUBMISSION_CO_ADVISOR_READ` (both object-scoped); `CLERK_PLAIN`, `CLERK_ADMIN`, `VICEDEAN`, and `SUPERUSER` get `SUBMISSION_OPERATIONAL_READ`. `DEGREE_COORDINATOR` gets no new P3.2 permission.

| Endpoint | Permission and object scope |
|---|---|
| `GET /api/v1/attempts/{attempt_id}/submission` | Student owner (`SUBMISSION_READ_SELF`), current approver (`SUBMISSION_APPROVER_READ`), co-advisor (`SUBMISSION_CO_ADVISOR_READ`), or operational reader (`SUBMISSION_OPERATIONAL_READ`, metadata only); `404` if the attempt has no submission yet |
| `GET /api/v1/submissions/{submission_id}` | Same scopes through submission → attempt |
| `GET /api/v1/submissions/{submission_id}/versions` | Same scopes; paginated (`limit` 1–100 default 25, `offset >= 0`), newest first (`version_number DESC, id DESC`) |
| `GET /api/v1/submission-versions/{version_id}` | Same scopes, including file metadata only |
| `GET /api/v1/submission-versions/{version_id}/files/{file_kind}` | Student owner (`SUBMISSION_DOWNLOAD_SELF`) for own active/superseded versions, current approver (`SUBMISSION_APPROVER_READ`) or internal teacher co-advisor (`SUBMISSION_CO_ADVISOR_READ`) for active/prior versions read-only; operational roles are denied raw file content |
| `POST /api/v1/attempts/{attempt_id}/submissions` | Student owner (`SUBMISSION_UPLOAD`) as in §6 |

Object-level rules: "student owner" means the attempt's student belongs to the authenticated actor; "current approver" is the internal teacher advisor (modality A) or teacher tutor (modality B) on the thesis; "co-advisor" is an internal teacher with a `CO_ADVISOR` supervisor link on the thesis (external co-advisors remain accountless); neither changes approver identity or approval rights. Co-advisors read metadata and download active/prior manuscript and optional auxiliary files read-only in both non-approved and approved states; they never receive review, check, evaluation, private-notice, approval, dossier, or access-log rights. Superuser operational metadata access does not bypass the approver/co-advisor/self file-download relationship. Committee members are denied direct P3.2 file downloads unless they also hold an approver or co-advisor relationship; P3.4 adds the approved-dossier route and grant checks, including read-only oversight dossier access for `VICEDEAN` and degree-scoped `DEGREE_COORDINATOR` (Phase 4 full defence-act results/evaluation views remain deferred). Every read is bounded and batches file metadata by version; no per-row query fan-out. Schemas never expose `storage_key`, filesystem paths, or binary content.

<div class="revision">

**Automatic display filename.** Every `SubmissionFileRead` exposes `display_filename` alongside the preserved `original_filename`. The display filename is a human-readable, ASCII-safe title composed as `<student>_<short-thesis-title>_<call>_v<version><extension>` from the current student display name, thesis title, call code, version number, and validated file extension; it is capped at 100 characters including the extension, with the student/call/title segments bounded and truncated deterministically, and falls back to `student_thesis_call_vN.<ext>` when context is blank. The file kind is conveyed by the canonical extension (`.pdf`, `.zip`, `.tar.gz`, `.tgz`) while the UI retains the adjacent localized **Manuscript/Memòria** or **Auxiliary file/Material complementari** label, avoiding locale-dependent words in stored/downloaded names. `original_filename` remains the immutable normalized client upload filename for provenance, upload audit, idempotency fingerprints, and API compatibility; it is not used as the primary display or download name. The display filename is derived on read from the version's context, so no schema migration or fixture filename change is required; file identity remains the `FileObject.id`/SHA-256.

</div>

<div class="revision">

Read schemas: `SubmissionRead` (`id`, `attempt_id`, `status`, `locked_at`, `version`, `active_version`, `version_count`, `created_at`, `updated_at`), `SubmissionVersionRead` (`id`, `submission_id`, `version_number`, `status`, `uploaded_by_user_id`, `created_at`, `superseded_at`, `approved_at`, `files`), `SubmissionFileRead` (`id`, `file_kind`, `original_filename`, `display_filename`, `media_type`, `size_bytes`, `sha256`, `created_at`), `SubmissionVersionList` (`items`, `total`, `limit`, `offset`), and `SubmissionUploadResultRead` (`version`, `replayed`). All file reads (`attempt/submission/version` endpoints, review and exceptional-review contexts, dossier projection, and access-log file rows) carry the same automatically formed `display_filename`.

</div>

### 7.2 Authorized download

Download resolves the `FileObject`, verifies its stored object exists and has the recorded size, records a sensitive-access audit event, then streams in 1 MiB chunks. Response headers: stored `Content-Type`, `Content-Length`, <mark class="revision">`Content-Disposition` using the automatically formed `display_filename` in both the ASCII fallback and UTF-8 `filename*` parameters,</mark> `Cache-Control: private, no-store`, and `X-Content-Type-Options: nosniff`. Requests for a missing kind (e.g. no auxiliary) return `404 NOT_FOUND`; missing/size-mismatched storage returns `500 SUBMISSION_FILE_INTEGRITY_ERROR`, and other storage I/O errors return `503 SUBMISSION_STORAGE_UNAVAILABLE`. No transaction is held while streaming.

Every successful download writes `submission.file.downloaded` in a short write transaction before opening the stream, with actor, request ID, IP, `file_object` entity id, and after-JSON `{attempt_id, submission_id, version_id, version_status, file_kind, role_scope}`; it never includes the private key or file bytes. `role_scope` is `student_owner`, `current_approver`, or `co_advisor`, matching the access-log row recorded for the download. Denied/invalid requests return `403 NOT_AUTHORIZED` or `404` as applicable without exposing file metadata or storage keys. P3.4 extends the same sensitive-access record/linkage into the committee dossier route and access-log reader.

### 7.3 Interfaces consumed by P3.3/P3.4

`backend.modules.submissions.lifecycle` (or service helpers) freezes:

- `get_submission_for_attempt(session, attempt_id) -> Submission | None`;
- `get_active_version(session, submission_id) -> SubmissionVersion | None`;
- `get_approved_version(session, submission_id) -> SubmissionVersion | None` (active version with `approved_at` set when locked);
- `get_version_files(session, version_id) -> dict[SubmissionFileKind, FileObject]`;
- `lock_submission_for_approval(session, *, attempt_id, version_id, at, actor_user_id) -> Submission` — validates submission `OPEN`, version belongs to it and is `ACTIVE`, sets version `approved_at=at` and submission `LOCKED`/`locked_at=at`/`locked_by_user_id`, advances `Submission.version`, and records audit `submission.locked`; any second lock/reversal or non-active version fails `409 SUBMISSION_LOCKED`/`SUBMISSION_VALIDATION_FAILED`. P3.3 normal and exceptional approval call this inside the same transaction as the attempt transition; P3.4 reads the approved version/files for the dossier. No approval decision, checks, evaluation, or notification is implemented here.

## 8. Cleanup, integrity, operations, and backup

- **Worker maintenance:** `Worker.run_maintenance()` gains a best-effort task `prune_submission_storage` bounded by `submission_cleanup_batch_size`. It removes temp files older than `submission_temp_ttl_minutes`, and content-addressed objects under `objects/sha256/` older than `submission_orphan_grace_minutes` whose `storage_key` has no `FileObject` reference. It never deletes referenced objects, version/file rows, or files outside its temp/object layout; failures are logged and isolated from other tasks.
- **CLI:** `python -m backend.cli.files status|verify|cleanup [--apply]` (database/files-root options default from settings). `status` reports usage/budget bytes, warning state, temp and unreferenced-object counts; `verify` re-hashes every referenced object against `FileObject` size/SHA-256 (and reports missing/extra/orphan objects) with non-zero exit on mismatch; `cleanup` is dry-run unless `--apply`, applying the same rules as the worker task. Verify does not modify stored files or metadata.
- **Metrics:** `/metrics` adds `tfemngr_submission_storage_bytes{kind=...}`, `tfemngr_submission_storage_budget_bytes{kind=...}`, and `tfemngr_submission_storage_warning{kind=...}` gauges from retained file metadata; warnings also log structured events on upload crossing/at threshold. Budgets never trigger deletion or hard refusal.
- **Integrity:** downloads check presence/size; `files verify` and tests re-hash stored content and detect corruption, missing files, and orphan content; storage failure paths are covered by injected failures.
- **Backup/restore:** content-addressed files live under `settings.files_root`, so existing backup/restore (`backend.cli.backup`) includes them in the manifest with SHA-256 and verifies/copies them on restore. P3.2 adds integration tests that upload files, create a backup, corrupt/replace the live volume, restore, verify the backup manifest/checksums, and download the restored bytes; no database schema/metadata restore changes are required. Operations must avoid concurrent file writes during backup (existing file-volume guard) and use the cleanup task for abandoned uploads.

## 9. Contract verification

- Migration tests on fresh `0040_term_enrolment_lifecycle` and populated P3.1-schema databases: table/constraint/index creation, linear chain, metadata parity, downgrade/upgrade preserves P3.1 rows, no Phase 2 data loss, schema-check green.
- Model/constraint tests: one submission per attempt, unique version number, single active and single approved version per submission, one manuscript + optional auxiliary per version, checksum/length/size/status checks; no update/delete API; no binary content in DB.
- Upload contract tests: first upload `ENROLLED -> UNDER_REVIEW` through P3.1 helper; replacement keeps `UNDER_REVIEW`, supersedes previous, preserves immutable history; strict deadline boundary `now < deadline` (exact equality rejected); locked/approved, expired, cancelled, closed, defended, non-owned/other-student, and wrong-role uploads rejected; CSRF/permission/object checks; multipart missing/duplicate/extra parts; PDF/ZIP/gzip extension/media-type/magic/structure/empty/size failures; prior active version remains unchanged and no version/file/object is created on failure; filename/path sanitization; <mark class="revision">display-filename composition, ASCII normalization, truncation and fallback, `original_filename` retention, and display names in read/download responses;</mark> `storage_key` absent from all responses/errors/logs/audit.
- Durability and failure injection: port ordering asserts `fsync` + atomic rename + directory `fsync` before metadata commit; response only after commit; simulated rename/fsync/DB-commit/storage-open failures leave no active version and preserve previous active; orphan file/temp cleanup; validation-port rejection/failure cleans temp files.
- Idempotency and concurrency (mandatory fast suite, SQLite and PostgreSQL portability where practical): same key replay returns existing version without duplicates; same key different fingerprint/attempt conflict; duplicate content with new key dedupes; concurrent first uploads, concurrent replacements with same expected active version, concurrent same-key retries, and concurrent upload vs approval/deadline expiry yield exactly one winner, loser stale/conflict/replay behavior, exactly one active version/file-row set, one content-addressed object per checksum, and no duplicate audit/hook/outbox/version rows. Include injectable lock/barrier tests and storage failure race coverage.
- Download/read tests: student own active/superseded download; current approver active/prior download; internal teacher co-advisor metadata and active/prior manuscript/auxiliary download in non-approved and approved states with `co_advisor` access scope, and denial of review/check/evaluation/private-notice/approval/dossier/access-log actions; other students/teachers/committee/operational roles denied file content; operational metadata read allowed without private content; missing auxiliary 404; headers/streaming; every successful download writes the access audit event with expected fields; denied access logs no key/content; bounded query-count/read batching tests.
- Limits/budget/cleanup/integrity/backup tests: streaming limit boundary (at limit accepted, +1 rejected); config validation; warning threshold/metrics/log; no automatic deletion or hard version cap; worker and CLI cleanup respect references/grace/bounds/dry-run; verify rehash detects corruption/missing/orphans; backup manifest includes files and restore checksums/downloads succeed.
- Integration: OpenAPI and generated client synchronized (`make openapi`, `make api-check`); `make check`, `make schema-check`, and targeted PostgreSQL smoke pass. P3.2 records package verification close-out in `plan.md`; defects go to `bugs-NNN`, scope changes to an amendment, not this spec.

## 10. Errors

Use existing RFC 9457/error-code conventions. Stable domain codes introduced or reused here: `SUBMISSION_LOCKED` (409), `SUBMISSION_DEADLINE_PASSED` (409), `ATTEMPT_NOT_SUBMITTABLE` (409), `STALE_VERSION` (409), `IDEMPOTENCY_KEY_CONFLICT` (409), `SUBMISSION_FILE_TOO_LARGE` (413), `SUBMISSION_FILE_TYPE_NOT_ALLOWED` (415), `SUBMISSION_VALIDATION_FAILED` (422), `VALIDATION_ERROR` (422), `NOT_FOUND` (404), `NOT_AUTHORIZED` (403), `SUBMISSION_FILE_INTEGRITY_ERROR` (500), `SUBMISSION_STORAGE_UNAVAILABLE` (503). Validation messages are field-level diagnostics; localized `ProblemAlert` copy belongs to the UI layer.
