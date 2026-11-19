<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-11-19 | Clarified that template names and column sets are reversible package-local details. Non-key columns may be revised on clerk feedback; versioning, external-reference idempotency, checksums, row outcomes, and the no-silent-drop rule remain fixed. | — |
| 1 | 2026-11-19 | New document. P2.2 kickoff: freezes the registrar task/item bus, the four CSV templates, dry-run and apply semantics, row outcomes, idempotency, retention, and authorization. | `4d28b3e` |

# Spec 001 — Registrar bus and CSV exchange

- **Phase:** 2
- **Type:** Spec
- **Status:** <mark class="revision">Active — package-local detail; column sets are revisable on clerk feedback</mark>
- **Opened:** 2026-11-19
- **Package:** [P2.2 Registrar bus and CSV](plan.md#p22--registrar-bus-and-csv)
- **Owner:** Project owner
- **Related:** [Plan §2.1 CSV exchange](plan.md#21-csv-exchange-d4), [detail register Q-001](detail-register.md#1-open-items), [architecture §10.1](../../architecture.md#101-registrar-bridge)

## 1. Purpose and boundary

This spec closes the package-local decisions that D4 delegated to the P2.2
kickoff: the task/item bus shape, exact template names and column sets, row
outcomes, dry-run and apply semantics, idempotency, retention, and
authorization.

P2.2 owns:

- the generic `RegistrarTask` header and `RegistrarTaskItem` rows;
- the `CsvImportBatch` and `CsvImportRow` transport records;
- the code-defined template registry and downloadable headers;
- upload, dry-run, apply, error-report, and discard endpoints;
- student and teacher onboarding apply, including account provisioning;
- the event envelope, dedupe keys, audit records, and raw-file deletion.

P2.3 owns the domain application of eligibility and enrolment: candidate
computation, `EligibilityDecision`, `ThesisAttempt`, milestone notifications,
and the term calendar. P2.2 freezes their templates and validation rules and
exposes the apply-handler boundary. Until the P2.3 handlers are registered,
applying those two templates returns `409 IMPORT_HANDLER_NOT_READY`; the batch
stays validated and no domain state changes.

Out of scope: clerk-console screens (P2.7), candidate computation, attempts,
committees, scheduling, direct registrar API integration, and the grade-transfer
template (Phase 5). Additional-call eligibility is automatic under D18a and has
no template or task type.

<div class="revision">

### 1.1 Reversibility and clerk feedback

The template names, column sets, optional fields, and row error codes are
package-local details and deliberately reversible. Before a template is used in
operation, this spec may add, remove, rename, reorder, or relax non-key columns
on clerk feedback without a plan amendment. The change is recorded as a new
spec revision.

Once clerks have used a template, a changed column set replaces the active
version with a new template version ID for new uploads, so an old file is never
silently reinterpreted. Historical batches remain readable under the version
that produced them.

The following are not reversible without a plan amendment: the versioned
template requirement, `external_reference` idempotency, the checksum rule,
row-level outcomes, and the rule that no row is silently dropped.

Key subject identifiers and outcome fields stay resolvable across versions:
academic year, term, call, student, thesis, user, student registrar ID, teacher
employee ID, degree, eligibility result, enrolment source, and teacher
full-time flag. Free-text notes and optional identity or profile fields are the
first candidates for adjustment. A clerk request that changes only those
non-key fields is a spec revision, not a plan change.

</div>

## 2. Template registry

Templates are code-defined and versioned. There is no runtime template editor.
The current registry is closed: only the four entries below are accepted.

| Template ID | File name | Direction | Apply owner | Permission |
|---|---|---|---|---|
| `eligibility-v1` | `tfemngr-eligibility-v1.csv` | Inbound registrar result | P2.3 | `ELIGIBILITY_IMPORT` |
| `enrolment-v1` | `tfemngr-enrolment-v1.csv` | Inbound registrar confirmation | P2.3 | `ENROLMENT_IMPORT` |
| `student-onboarding-v1` | `tfemngr-student-onboarding-v1.csv` | Inbound people onboarding | P2.2 | `PEOPLE_IMPORT` |
| `teacher-onboarding-v1` | `tfemngr-teacher-onboarding-v1.csv` | Inbound people onboarding | P2.2 | `PEOPLE_IMPORT` |

The template ID is also the value of the `template_version` column. A file that
mixes template IDs is rejected. <mark class="revision">A future version adds a
new template ID and column set; historical batches keep the version that
produced them.</mark>

A template download returns the exact header row only. It contains no example
rows that could be applied by accident. Downloads are UTF-8 with LF endings.

## 3. File format

- UTF-8; an optional byte-order mark is accepted and stripped.
- Comma-separated with RFC 4180 quoting. Embedded commas, quotes, and line
  breaks must be quoted; doubled quotes represent a literal quote.
- Exactly one header row. LF and CRLF line endings are accepted.
- The header must match the registered column set exactly, in the registered
  order. Missing, extra, duplicated, or reordered columns are file-level errors.
- Empty files, files without a header, blank lines between data rows, and rows
  with the wrong field count are rejected as file-level errors.
- Limit: 10 MiB and 10,000 data rows per file. Exceeding either limit is a
  file-level error.
- Values are trimmed. Empty optional values become null. Empty required values
  are row errors.
- Enumerations and codes are matched case-insensitively and normalized to their
  canonical upper-case or registered code form. Emails are normalized to
  lower-case. Dates are ISO `YYYY-MM-DD`.
- `external_reference` is required on every row, is at most 80 characters, and
  is the row idempotency key within its template.
- `supersedes_external_reference`, when present, must name an earlier applied
  row in the same template for the same subject scope.

A file checksum is the SHA-256 of the raw uploaded bytes. The checksum is
compared before parsing for re-upload idempotency.

## 4. Column sets

### 4.1 Eligibility — `eligibility-v1`

| # | Column | Required | Rules |
|---|---|---|---|
| 1 | `template_version` | Yes | Literal `eligibility-v1`. |
| 2 | `external_reference` | Yes | Registrar decision reference; row idempotency key. |
| 3 | `academic_year_code` | Yes | Existing active `AcademicYear.code`. |
| 4 | `term_code` | Yes | Existing active `Term.code` inside that academic year. |
| 5 | `student_registrar_user_id` | Yes | Existing `Student.registrar_user_id`. |
| 6 | `thesis_registrar_reference` | Yes | Existing inscribed `Thesis.registrar_reference` for that student. |
| 7 | `result` | Yes | `ELIGIBLE` or `NOT_ELIGIBLE`. |
| 8 | `reason_code` | Conditional | Required for `NOT_ELIGIBLE`; one of `NOT_ENROLLED`, `ACADEMIC_STATE`, `MISSING_REQUIREMENTS`, `OTHER`; forbidden for `ELIGIBLE`. |
| 9 | `reason_text` | Conditional | Required when `reason_code` is `OTHER`; at most 1,000 characters. |
| 10 | `decided_on` | Yes | ISO date of the Registrar's Office decision. |
| 11 | `supersedes_external_reference` | No | Earlier eligibility row for the same student, thesis, and term. |
| 12 | `notes` | No | At most 2,000 characters. |

Eligibility is per student, thesis, and term, never per call. A second official
result for the same scope must supersede the earlier reference. A correction or
revocation is a new `NOT_ELIGIBLE` or `ELIGIBLE` row with a new
`external_reference`; reusing a reference with different content is a conflict.

### 4.2 Enrolment — `enrolment-v1`

| # | Column | Required | Rules |
|---|---|---|---|
| 1 | `template_version` | Yes | Literal `enrolment-v1`. |
| 2 | `external_reference` | Yes | Registrar confirmation reference; row idempotency key. |
| 3 | `academic_year_code` | Yes | Existing active `AcademicYear.code`. |
| 4 | `term_code` | Yes | Existing active `Term.code` inside that academic year. |
| 5 | `call_code` | Yes | Existing active `DefenceCall.code` inside that term. |
| 6 | `student_registrar_user_id` | Yes | Existing `Student.registrar_user_id`. |
| 7 | `thesis_registrar_reference` | Yes | Existing inscribed `Thesis.registrar_reference` for that student. |
| 8 | `enrolment_source` | Yes | `ORDINARY`, `LATE_ORDINARY`, or `ADDITIONAL`. |
| 9 | `enrolled_on` | Yes | ISO date of the Registrar's Office confirmation. |
| 10 | `late_reason` | Conditional | Required for `LATE_ORDINARY`; forbidden otherwise; at most 1,000 characters. |
| 11 | `supersedes_external_reference` | No | Earlier enrolment row for the same thesis, term, and call. |
| 12 | `notes` | No | At most 2,000 characters. |

`ORDINARY` requires an ordinary call and a confirmation inside that call's
enrolment window. `ADDITIONAL` requires an additional call and a confirmation
inside its window. `LATE_ORDINARY` requires an ordinary call, a confirmation
before the ordinary submission deadline, and a late reason. Additional-call
enrolment is never late. The P2.3 handler enforces attempt state, cancellation,
and re-enrolment rules; the P2.2 validator enforces every fact available from
reference data and rejects a row it cannot validate safely.

### 4.3 Student onboarding — `student-onboarding-v1`

| # | Column | Required | Rules |
|---|---|---|---|
| 1 | `template_version` | Yes | Literal `student-onboarding-v1`. |
| 2 | `external_reference` | Yes | Registrar onboarding reference; row idempotency key. |
| 3 | `user_id` | Yes | Corporate `UserId`; becomes the account `login_id`; at most 120 characters. |
| 4 | `first_name` | Yes | At most 100 characters. |
| 5 | `last_name` | Yes | At most 150 characters. |
| 6 | `email` | Yes | Valid corporate email; at most 320 characters; unique `Person.email`. |
| 7 | `id_card_number` | No | At most 40 characters; informative only. |
| 8 | `registrar_user_id` | Yes | Unique student registrar ID; at most 80 characters. |
| 9 | `degree_code` | Yes | Existing active `Degree.code`. |
| 10 | `notes` | No | At most 2,000 characters. |

### 4.4 Teacher onboarding — `teacher-onboarding-v1`

| # | Column | Required | Rules |
|---|---|---|---|
| 1 | `template_version` | Yes | Literal `teacher-onboarding-v1`. |
| 2 | `external_reference` | Yes | Registrar onboarding reference; row idempotency key. |
| 3 | `user_id` | Yes | Corporate `UserId`; becomes the account `login_id`; at most 120 characters. |
| 4 | `first_name` | Yes | At most 100 characters. |
| 5 | `last_name` | Yes | At most 150 characters. |
| 6 | `email` | Yes | Valid corporate email; at most 320 characters; unique `Person.email`. |
| 7 | `id_card_number` | No | At most 40 characters; informative only. |
| 8 | `employee_id` | No | Unique teacher employee ID when present; at most 80 characters. |
| 9 | `full_time` | Yes | `YES` or `NO`; stored as the committee full-time flag. |
| 10 | `department` | No | At most 160 characters. |
| 11 | `area_codes` | No | Semicolon-separated `KnowledgeArea.code` values; at most 50; each must be active. |
| 12 | `degree_codes` | Yes | Semicolon-separated `Degree.code` values; at least one; at most 50; each must be active. |
| 13 | `notes` | No | At most 2,000 characters. |

A teacher with no areas remains onboarded but is not eligible for committee
assignment until an administrator adds areas.

## 5. Validation and row outcomes

### 5.1 File-level outcomes

A file-level failure rejects the whole upload. No batch rows are evaluated and
no task, item, or event is created.

| Code | Meaning |
|---|---|
| `FILE_EMPTY` | No bytes, no header, or no data rows. |
| `FILE_TOO_LARGE` | Raw file exceeds 10 MiB. |
| `FILE_TOO_MANY_ROWS` | More than 10,000 data rows. |
| `FILE_ENCODING` | Not valid UTF-8. |
| `FILE_SYNTAX` | Invalid CSV quoting or field count. |
| `FILE_HEADER` | Header missing, duplicated, reordered, or not the registered set. |
| `FILE_TEMPLATE_UNKNOWN` | Missing or unknown `template_version`. |
| `FILE_TEMPLATE_MIXED` | More than one template ID in the file. |
| `IMPORT_HANDLER_NOT_READY` | Apply requested before the template's handler is registered. |

### 5.2 Row-level outcomes

Rows are evaluated independently. An invalid row never blocks a valid row.

| Code | Meaning |
|---|---|
| `ROW_REQUIRED` | A required value is missing. `field` names the column. |
| `ROW_INVALID` | A value is malformed, too long, or outside its closed set. |
| `ROW_UNKNOWN_REFERENCE` | A code or reference does not resolve. `field` names the column. |
| `ROW_MISMATCH` | Resolved records do not belong together, for example a thesis and student, a term and year, a call and term, or a degree set and profile. |
| `ROW_DUPLICATE_IN_FILE` | The same `external_reference` appears earlier in the file. The first occurrence is evaluated; later occurrences are invalid. |
| `ROW_REFERENCE_CONFLICT` | An earlier applied row reuses the same reference with different content. |
| `ROW_ALREADY_APPLIED` | The identical row was already applied. This is a successful no-op. |
| `ROW_SUPERSEDES_REQUIRED` | A prior decision or confirmation exists for the same scope and no superseding reference was supplied. |
| `ROW_WINDOW_CLOSED` | The confirmation is outside the call's enrolment window or after the late ordinary cutoff. |
| `ROW_REASON_REQUIRED` | A negative eligibility result, `OTHER` reason, or late ordinary enrolment lacks its required reason. |
| `ROW_PROFILE_CONFLICT` | An external-only person cannot receive the profile, or an identifier belongs to a different person. |
| `ROW_RECONCILIATION_REQUIRED` | Identifiers are ambiguous or the row needs a clerk decision. The item and event become `RECONCILIATION`. |

Every row outcome carries `row_number`, `external_reference` when available,
`status`, `error_code`, `field`, and `message`. `message` is diagnostic English
text; it is not the primary user-facing copy.

Row status is `VALID` after a clean dry run, `INVALID` after a failed
validation, `APPLIED` after a successful apply, or `NO_OP` for
`ROW_ALREADY_APPLIED`.

## 6. Dry run, apply, and idempotency

### 6.1 Dry run

Upload creates a batch and evaluates every row. It writes only transport
metadata: batch, rows, checksum, outcomes, and audit. It creates no task, item,
event, person, profile, account, or domain record.

A clean dry run leaves the batch `VALIDATED`. A file-level failure leaves it
`REJECTED`. A row-level failure leaves the batch `VALIDATED` with that row
`INVALID`; the remaining rows are still usable.

### 6.2 Apply

Apply revalidates the same rules in one transaction against current data.

- Valid rows are written. Invalid rows are recorded with reasons and do not
  block valid rows.
- Each applied row writes its item, event, domain change, and audit in the same
  transaction.
- An unexpected failure rolls back the whole apply; the batch becomes `FAILED`
  and no row is partially applied.
- A row that was valid at dry-run but became invalid is recorded `INVALID`; it
  does not roll back the batch.
- A row that was valid and is now identical to an applied row becomes `NO_OP`.

Batch status is `APPLIED` after a successful apply, `FAILED` after an
unexpected rollback, `DISCARDED` after an explicit discard, or `REJECTED` after
a file-level failure. Row counts and per-row outcomes remain visible in every
terminal state.

### 6.3 Re-upload and row idempotency

- The same template and checksum returns the existing batch, including its
  outcome, without reparsing or creating a second batch.
- A changed file is a new batch.
- A row with the same template and `external_reference` as an applied row is a
  `NO_OP` when its normalized payload is identical.
- The same reference with a different normalized payload is
  `ROW_REFERENCE_CONFLICT` and creates a reconciliation item; it never
  overwrites the earlier event.

## 7. Task, item, and event contract

`RegistrarTask` remains the durable console header. P2.2 makes the Phase 1
thesis-specific columns nullable for non-inscription task types and adds a check
that they remain present for `THESIS_INSCRIPTION`. Phase 1 rows are preserved.

New task types:

- `ELIGIBILITY_IMPORT`
- `ENROLMENT_IMPORT`
- `PEOPLE_IMPORT`
- `RECONCILIATION`

`ELIGIBILITY_EXPORT` and the Phase 3 grade-transfer type remain future
consumers of the same header.

`RegistrarTaskItem` is one row of bulk work:

| Field | Rule |
|---|---|
| `id` | UUIDv7. |
| `task_id` | Parent `RegistrarTask`. |
| `item_type` | `ELIGIBILITY_RESULT`, `ENROLMENT_CONFIRMATION`, `LATE_ENROLMENT`, `STUDENT_ONBOARDING`, `TEACHER_ONBOARDING`, or `RECONCILIATION`. |
| `status` | `PENDING`, `APPLIED`, `NO_OP`, `FAILED`, `SKIPPED`, or `CANCELLED`. |
| `external_reference` | Row idempotency key. |
| `csv_row_id` | Optional link to `CsvImportRow`. |
| `event_id` | Optional link to the resulting `RegistrarEvent`. |
| `thesis_id`, `student_id`, `teacher_id`, `person_id`, `term_id`, `call_id` | Nullable subject links; only the links that apply are set. |
| `error_code`, `error_message` | Present for failed or reconciliation items. |
| `version`, `created_at`, `updated_at` | Standard optimistic concurrency and timestamps. |

An apply creates one task per batch with type `ELIGIBILITY_IMPORT`,
`ENROLMENT_IMPORT`, or `PEOPLE_IMPORT`, and one item per row. The task dedupe key
is `csv-import:{batch_id}`. The task is `COMPLETED` when at least one item is
applied or a no-op and all items are terminal; `FAILED` when no item applied and
at least one failed; `CANCELLED` when the batch is discarded. Failed items remain
visible in a completed task.

`RegistrarEvent` keeps the Phase 1 inscription contract. P2.2 adds a nullable
`item_id`, nullable student, teacher, and person links, and allows null
`thesis_id` and `academic_year_id` for non-thesis event types. Phase 1 events
remain valid with their existing task, thesis, and academic-year links.

Event types added by P2.2:

- `STUDENT_ONBOARDED`
- `TEACHER_ONBOARDED`
- `ELIGIBILITY_RECORDED` (created by the P2.3 handler)
- `ENROLMENT_CONFIRMED` (created by the P2.3 handler)

The event dedupe key is `csv:{template_id}:{external_reference}`. Event status is
`APPLIED` for an applied row or `RECONCILIATION` for an ambiguous row. Invalid
rows do not create events. A no-op row does not create a second event.

## 8. Onboarding apply

Student and teacher onboarding apply end to end in P2.2.

Matching order is: corporate `user_id` (`login_id`), then email, then student
`registrar_user_id` or teacher `employee_id`. If two identifiers in the row
resolve to different people, the row is `ROW_PROFILE_CONFLICT`. An existing
account keeps its `login_id`; a supplied `user_id` that differs from the matched
account is also a profile conflict.

For a new person, apply creates the canonical `Person`, the student or teacher
profile, and a pending-first-login account with the supplied `user_id` as
`login_id`. It queues the existing activation flow. For a matched person, apply
updates the supplied identity fields and profile fields, links or reuses the
account, and replaces the teacher area and degree sets with the file values.
External-only people cannot receive an internal profile.

A student profile receives the default `StudentAcademicState` through the
existing onboarding helper. A teacher with no area codes is still created; the
row notes that committee eligibility remains false until areas are added.

## 9. Data model

P2.2 adds or changes:

- `RegistrarTask`: nullable generic fields; new task types; `call_id` remains on
  the item, not the header.
- `RegistrarTaskItem`: new table, unique `(task_id, external_reference)`.
- `CsvImportBatch`: id, template ID, file name, checksum, size, row counts,
  status, uploader, `task_id`, timestamps, and raw-file state.
- `CsvImportRow`: batch, row number, external reference, normalized payload,
  status, error code, field, message, entity links, and event link; unique
  `(batch_id, row_number)`.
- `RegistrarEvent`: nullable item and subject links; Phase 1 constraints relaxed
  only where needed; dedupe key remains globally unique.
- Permission catalogue: `ELIGIBILITY_IMPORT`, `ENROLMENT_IMPORT`, and
  `PEOPLE_IMPORT`, granted to `CLERK_PLAIN`, `CLERK_ADMIN`, and `SUPERUSER`.

Raw uploaded bytes are staged in the runtime data area with clerk-only access.
They are deleted immediately after a terminal apply, discard, or rejection, and
an abandoned dry run is deleted after 24 hours. Metadata, checksum, row
outcomes, and errors remain under the five-year D14 window. No endpoint serves
the raw file after deletion.

## 10. API surface

All endpoints are under `/api/v1/registrar`. Mutations use the existing CSRF,
origin, no-store, optimistic-version, audit, and problem-detail conventions.

| Method and path | Permission | Behaviour |
|---|---|---|
| `GET /import-templates` | Template import permission | List template IDs, columns, and versions. |
| `GET /import-templates/{template_id}` | Template import permission | Download the header-only CSV. |
| `POST /imports` | Template import permission | Multipart upload; runs the dry run and returns the batch. |
| `GET /imports` | Template import permission | List batches with filters and pagination. |
| `GET /imports/{batch_id}` | Template import permission | Batch detail with row outcomes. |
| `POST /imports/{batch_id}/apply` | Template import permission | Revalidate and apply; returns the batch. |
| `GET /imports/{batch_id}/errors` | Template import permission | Download an error-report CSV. |
| `DELETE /imports/{batch_id}` | Template import permission | Discard a validated batch and delete the raw file. |

The template permission is selected from the batch template:
`ELIGIBILITY_IMPORT`, `ENROLMENT_IMPORT`, or `PEOPLE_IMPORT`. Import listings
are filtered to the templates the actor may import. The task endpoints extend
`GET /registrar/tasks` and `GET /registrar/tasks/{task_id}` with item summaries
and item detail. A template handler that is not registered produces `409` with
code `IMPORT_HANDLER_NOT_READY`.

## 11. Acceptance tests

P2.2 is accepted when these tests pass:

1. All four template downloads match the registered headers exactly.
2. A clean file for each template passes dry run without domain writes.
3. A mixed or unknown template version is rejected at file level.
4. Duplicate rows mark later occurrences `ROW_DUPLICATE_IN_FILE`.
5. Unknown year, term, call, student, thesis, degree, area, and account
   references produce `ROW_UNKNOWN_REFERENCE` with the correct field.
6. Student/thesis, term/year, call/term, degree/profile, and supersession
   mismatches produce `ROW_MISMATCH`, `ROW_SUPERSEDES_REQUIRED`, or
   `ROW_WINDOW_CLOSED` as applicable.
7. A file with one valid and one invalid row applies the valid row, records the
   invalid one, and reports both outcomes.
8. Re-uploading the same bytes returns the same batch and creates no second
   event; reusing a reference with changed content is a reconciliation
   conflict.
9. Onboarding creates a person, profile, pending-first-login account with the
   supplied `user_id`, activation email intent, audit entries, task, item, and
   event.
10. Re-applying onboarding updates a matched person without duplicating the
    profile or account; conflicting identifiers produce `ROW_PROFILE_CONFLICT`.
11. Raw files are gone after apply, discard, and rejection; metadata and row
    outcomes remain.
12. The authorization matrix covers `ELIGIBILITY_IMPORT`,
    `ENROLMENT_IMPORT`, and `PEOPLE_IMPORT` for every role.
13. The migration preserves Phase 1 tasks and events, adds the item and batch
    tables, and leaves the task and event constraints valid on SQLite and
    PostgreSQL.
14. Eligibility and enrolment dry runs follow this spec; apply returns
    `IMPORT_HANDLER_NOT_READY` until P2.3 registers its handlers.
15. The OpenAPI document and generated frontend client include the new
    endpoints and schemas.

## 12. P2.2 slices

1. **Bus core and migration.** Task/item/event extensions, task types and item
   types, permissions, task read/detail items, audit, migration, and tests.
2. **Template registry and CSV engine.** Four templates, parser, upload and dry
   run, batch/row persistence, checksum idempotency, error report, raw-file
   retention and deletion, and tests.
3. **Onboarding apply.** Student and teacher handlers, account provisioning,
   matching and update rules, events and items, partial failure, and endpoint
   tests.
4. **Handoff and verification.** Register the apply-handler boundary for P2.3,
   return `IMPORT_HANDLER_NOT_READY` for eligibility and enrolment, regenerate
   OpenAPI/client, and complete the authorization, migration, and end-to-end
   tests.

UI for upload, dry-run results, error reports, and task items ships in P2.7.

## 13. Deferred details

- Grade-transfer template and task type: Phase 5.
- Eligibility and enrolment domain application: P2.3.
- Clerk-console screens and localized copy: P2.7.
- Raw-file malware scanning and object storage: future infrastructure change;
  the first release stores staged files outside the database and restricts
  access to clerks.
