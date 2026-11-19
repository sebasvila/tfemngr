<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 3 | 2026-11-19 | Split the P2.2 documentation: kept the public CSV exchange contract here and moved the internal bus, storage, API, onboarding apply, and package planning to spec-002 and `plan.md`. | — |
| 2 | 2026-11-19 | Clarified that template names and column sets are reversible package-local details. Non-key columns may be revised on clerk feedback; versioning, external-reference idempotency, checksums, row outcomes, and the no-silent-drop rule remain fixed. | — |
| 1 | 2026-11-19 | New document. P2.2 kickoff: freezes the registrar task/item bus, the four CSV templates, dry-run and apply semantics, row outcomes, idempotency, retention, and authorization. | `4d28b3e` |

# Spec 001 — CSV exchange contract

- **Phase:** 2
- **Type:** Spec
- **Status:** <mark class="revision">Active — public CSV contract; non-key columns revisable on clerk feedback</mark>
- **Opened:** 2026-11-19
- **Package:** [P2.2 Registrar bus and CSV](plan.md#p22--registrar-bus-and-csv)
- **Owner:** Project owner
- **Related:** [Plan §2.1 CSV exchange](plan.md#21-csv-exchange-d4), [spec-002 — registrar import bus](spec-002-registrar-import-bus.md), [detail register Q-001](detail-register.md#1-open-items), [architecture §10.1](../../architecture.md#101-registrar-bridge)

<div class="revision">

## 1. Scope and audience

This is the public CSV contract for clerks and administrators who produce or
consume registrar files. It defines the template names, columns, file rules,
validation outcomes, dry-run/apply semantics, idempotency, and reversibility.

The internal task, item, batch, and event storage, the import API, onboarding
apply, and retention implementation are in
[spec-002](spec-002-registrar-import-bus.md). Eligibility and enrolment domain
application belongs to P2.3. Clerk-console screens belong to P2.7.

</div>

## 2. Reversibility and clerk feedback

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

<div class="revision">

## 3. Template registry

Templates are code-defined and versioned. There is no runtime template editor.
The current registry is closed: only the four entries below are accepted.

| Template ID | File name | Purpose | Permission |
|---|---|---|---|
| `eligibility-v1` | `tfemngr-eligibility-v1.csv` | Registrar eligibility result | `ELIGIBILITY_IMPORT` |
| `enrolment-v1` | `tfemngr-enrolment-v1.csv` | Registrar enrolment confirmation | `ENROLMENT_IMPORT` |
| `student-onboarding-v1` | `tfemngr-student-onboarding-v1.csv` | Student onboarding | `PEOPLE_IMPORT` |
| `teacher-onboarding-v1` | `tfemngr-teacher-onboarding-v1.csv` | Teacher onboarding | `PEOPLE_IMPORT` |

The template ID is also the value of the `template_version` column. A file that
mixes template IDs is rejected. A future version adds a new template ID and
column set; historical batches keep the version that produced them.

A template download returns the exact header row only. It contains no example
rows that could be applied by accident. Downloads are UTF-8 with LF endings.

</div>

## 4. File format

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

## 5. Column sets

### 5.1 Eligibility — `eligibility-v1`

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

### 5.2 Enrolment — `enrolment-v1`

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
and re-enrolment rules; the validator enforces every fact available from
reference data and rejects a row it cannot validate safely.

### 5.3 Student onboarding — `student-onboarding-v1`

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

### 5.4 Teacher onboarding — `teacher-onboarding-v1`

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

## 6. Validation and row outcomes

### 6.1 File-level outcomes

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

### 6.2 Row-level outcomes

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

## 7. Dry run, apply, and idempotency

### 7.1 Dry run

Upload creates a batch and evaluates every row. It writes only transport
metadata: batch, rows, checksum, outcomes, and audit. It creates no task, item,
event, person, profile, account, or domain record.

A clean dry run leaves the batch `VALIDATED`. A file-level failure leaves it
`REJECTED`. A row-level failure leaves the batch `VALIDATED` with that row
`INVALID`; the remaining rows are still usable.

### 7.2 Apply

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

<mark class="revision">A missing apply handler is a batch-level apply error, not
a file error: the request returns `409 IMPORT_HANDLER_NOT_READY` and the
validated batch stays unchanged.</mark>

### 7.3 Re-upload and row idempotency

- The same template and checksum returns the existing batch, including its
  outcome, without reparsing or creating a second batch.
- A changed file is a new batch.
- A row with the same template and `external_reference` as an applied row is a
  `NO_OP` when its normalized payload is identical.
- The same reference with a different normalized payload is
  `ROW_REFERENCE_CONFLICT` and creates a reconciliation item; it never
  overwrites the earlier event.

<div class="revision">

## 8. Contract verification

The CSV contract is verified by contract tests for:

1. all four template downloads matching the registered headers;
2. clean dry runs for each template without domain writes;
3. rejection of mixed or unknown template versions at file level;
4. duplicate rows marked `ROW_DUPLICATE_IN_FILE`;
5. unknown year, term, call, student, thesis, degree, area, and account
   references producing `ROW_UNKNOWN_REFERENCE` with the correct field;
6. mismatched records producing `ROW_MISMATCH`,
   `ROW_SUPERSEDES_REQUIRED`, or `ROW_WINDOW_CLOSED` as applicable;
7. a valid row applying while an invalid row is recorded in the same batch;
8. re-upload of identical bytes returning the same batch and creating no
   second event;
9. raw files being deleted after apply, discard, and rejection while metadata
   and row outcomes remain.

## 9. Out of contract

This spec does not define the internal task/item/event model, storage, import
API, onboarding apply, or retention implementation; those are in
[spec-002](spec-002-registrar-import-bus.md). It also does not define
eligibility and enrolment domain application (P2.3) or clerk-console screens
(P2.7).

</div>
