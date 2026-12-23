<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 6 | 2026-12-23 | Applied Amendment 001 text categories to CSV columns: references 80, codes 32, names 32, login 80, ID-card 32, department 140, reasons/notes 320; teacher-onboarding `degree_codes` keeps its multi-value list with each code at 32. | — |
| 5 | 2026-11-30 | Replaced `eligibility-v1` with `eligibility-v2`: eligibility is a standing thesis decision and no longer carries `term_code`. | — |
| 4 | 2026-11-29 | Added `inscription-v1`, recorded task-keyed bulk inscription, made candidate prefills optional, removed synthetic academic import task headers, and restricted corrections to the individual action point. | `b68f918` |
| 3 | 2026-11-19 | Split the P2.2 documentation: kept the public CSV exchange contract here and moved the internal bus, storage, API, onboarding apply, and package planning to spec-002 and `plan.md`. | — |
| 2 | 2026-11-19 | Clarified that template names and column sets are reversible package-local details. Non-key columns may be revised on clerk feedback; versioning, external-reference idempotency, checksums, row outcomes, and the no-silent-drop rule remain fixed. | — |
| 1 | 2026-11-19 | New document. P2.2 kickoff: freezes the registrar task/item bus, the four CSV templates, dry-run and apply semantics, row outcomes, idempotency, retention, and authorization. | `4d28b3e` |

# Spec 001 — CSV exchange contract

- **Phase:** 2
- **Type:** Spec
- **Status:** Active — public CSV contract; five templates; corrections singular
- **Opened:** 2026-11-19
- **Package:** [P2.2 Registrar bus and CSV](plan.md#p22--registrar-bus-and-csv)
- **Owner:** Project owner
- **Related:** [Plan §2.1 CSV exchange](plan.md#21-csv-exchange-d4), [spec-002 — registrar import bus](spec-002-registrar-import-bus.md), [detail register Q-001](detail-register.md#1-open-items), [architecture §10.1](../../architecture.md#101-registrar-bridge)



## 1. Scope and audience

This is the public CSV contract for clerks and administrators who produce or
consume registrar files. It defines the template names, columns, file rules,
validation outcomes, dry-run/apply semantics, idempotency, and reversibility.

The internal task, item, batch, and event storage, the import API, onboarding
apply, and retention implementation are in
[spec-002](spec-002-registrar-import-bus.md). Eligibility and enrolment domain
application belongs to P2.3. Clerk-console screens belong to P2.7.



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



## 3. Template registry

Templates are code-defined and versioned. There is no runtime template editor.
The current registry is closed: only the five entries below are accepted.

| Template ID | File name | Purpose | Permission |
|---|---|---|---|
| `inscription-v1` | `tfemngr-inscription-v1.csv` | Complete existing inscription tasks | `REGISTRAR_TASK_COMPLETE` |
| `eligibility-v2` | `tfemngr-eligibility-v2.csv` | Standing Registrar eligibility result | `ELIGIBILITY_IMPORT` |
| `enrolment-v1` | `tfemngr-enrolment-v1.csv` | Registrar enrolment confirmation | `ENROLMENT_IMPORT` |
| `student-onboarding-v1` | `tfemngr-student-onboarding-v1.csv` | Student onboarding | `PEOPLE_IMPORT` |
| `teacher-onboarding-v1` | `tfemngr-teacher-onboarding-v1.csv` | Teacher onboarding | `PEOPLE_IMPORT` |

The template ID is also the value of the `template_version` column. A file that
mixes template IDs is rejected. A future version adds a new template ID and
column set; historical batches keep the version that produced them.

A template download returns the exact header row only. It contains no example
rows that could be applied by accident. Downloads are UTF-8 with LF endings.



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
- `external_reference` is required on every row, <mark class="revision">is at most 80 characters (`reference`)</mark>, and is the row idempotency key within its template. `inscription-v1` additionally requires `task_id` and `task_version`; its row key is `task_id`.
- `supersedes_external_reference` is not accepted by bulk eligibility or enrolment. Those rows fail with `ROW_CORRECTION_REQUIRES_SINGULAR` and point to the individual Registrar actions resource.

A file checksum is the SHA-256 of the raw uploaded bytes. The checksum is
compared before parsing for re-upload idempotency.

## 5. Column sets

### 5.1 Eligibility — `eligibility-v2`

| # | Column | Required | Rules |
|---|---|---|---|
| 1 | `template_version` | Yes | Literal `eligibility-v2`. |
| 2 | `external_reference` | Yes | Registrar decision reference; row idempotency key. |
| 3 | `academic_year_code` | Yes | Existing active `AcademicYear.code`; decision context, not validity scope. |
| 4 | `student_registrar_user_id` | Yes | Existing `Student.registrar_user_id`. |
| 5 | `thesis_registrar_reference` | Yes | Existing inscribed `Thesis.registrar_reference` for that student. |
| 6 | `result` | Yes | `ELIGIBLE` or `NOT_ELIGIBLE`. |
| 7 | `reason_code` | Conditional | Required for `NOT_ELIGIBLE`; one of `NOT_ENROLLED`, `ACADEMIC_STATE`, `MISSING_REQUIREMENTS`, `OTHER`; forbidden for `ELIGIBLE`. |
| 8 | `reason_text` | Conditional | Required when `reason_code` is `OTHER`; <mark class="revision">at most 320 characters (`paragraph`)</mark>. |
| 9 | `decided_on` | Yes | ISO date of the Registrar's Office decision. |
| 10 | `supersedes_external_reference` | No | Earlier eligibility row for the same thesis. |
| 11 | `notes` | No | <mark class="revision">At most 320 characters (`paragraph`).</mark> |

Eligibility is a standing right attached to the inscribed thesis/student. It is
not valid only for one term. The student may use any future ordinary call whose
close is on or after the decision time, including a call already open when the
decision is recorded. A second official result for the same thesis must
supersede the earlier reference. A correction or revocation is a new row with a
new `external_reference`; reusing a reference with different content is a
conflict.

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
| 10 | `late_reason` | Conditional | Required for `LATE_ORDINARY`; forbidden otherwise; <mark class="revision">at most 320 characters (`paragraph`)</mark>. |
| 11 | `supersedes_external_reference` | No | Earlier enrolment row for the same thesis, term, and call. |
| 12 | `notes` | No | <mark class="revision">At most 320 characters (`paragraph`).</mark> |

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
| 3 | `user_id` | Yes | Corporate `UserId`; becomes the account `login_id`; <mark class="revision">at most 80 characters (`reference`)</mark>. |
| 4 | `first_name` | Yes | <mark class="revision">At most 32 characters (`code`).</mark> |
| 5 | `last_name` | Yes | <mark class="revision">At most 32 characters (`code`).</mark> |
| 6 | `email` | Yes | Valid corporate email; at most 320 characters; unique `Person.email`. |
| 7 | `id_card_number` | No | <mark class="revision">At most 32 characters (`code`); informative only.</mark> |
| 8 | `registrar_user_id` | Yes | Unique student registrar ID; at most 80 characters. |
| 9 | `degree_code` | Yes | Existing active `Degree.code`. |
| 10 | `notes` | No | <mark class="revision">At most 320 characters (`paragraph`).</mark> |

### 5.4 Teacher onboarding — `teacher-onboarding-v1`

| # | Column | Required | Rules |
|---|---|---|---|
| 1 | `template_version` | Yes | Literal `teacher-onboarding-v1`. |
| 2 | `external_reference` | Yes | Registrar onboarding reference; row idempotency key. |
| 3 | `user_id` | Yes | Corporate `UserId`; becomes the account `login_id`; <mark class="revision">at most 80 characters (`reference`)</mark>. |
| 4 | `first_name` | Yes | <mark class="revision">At most 32 characters (`code`).</mark> |
| 5 | `last_name` | Yes | <mark class="revision">At most 32 characters (`code`).</mark> |
| 6 | `email` | Yes | Valid corporate email; at most 320 characters; unique `Person.email`. |
| 7 | `id_card_number` | No | <mark class="revision">At most 32 characters (`code`); informative only.</mark> |
| 8 | `employee_id` | No | Unique teacher employee ID when present; at most 80 characters. |
| 9 | `full_time` | Yes | `YES` or `NO`; stored as the committee full-time flag. |
| 10 | `department` | No | <mark class="revision">At most 140 characters (`line`).</mark> |
| 11 | `area_codes` | No | Semicolon-separated `KnowledgeArea.code` values; at most 50; each must be active and <mark class="revision">at most 32 characters (`code`)</mark>. |
| 12 | `degree_codes` | Yes | Semicolon-separated `Degree.code` values; at least one; at most 50; each must be active and <mark class="revision">at most 32 characters (`code`)</mark>. |
| 13 | `notes` | No | <mark class="revision">At most 320 characters (`paragraph`).</mark> |

A teacher with no areas remains onboarded but is not eligible for committee
assignment until an administrator adds areas.

### 5.5 Inscription — `inscription-v1`

| # | Column | Required | Rules |
|---|---|---|---|
| 1 | `template_version` | Yes | Literal `inscription-v1`. |
| 2 | `task_id` | Yes | Existing pending `THESIS_INSCRIPTION` task. Row key. |
| 3 | `task_version` | Yes | Positive integer matching the task version at export. |
| 4 | `outcome` | Yes | `CONFIRMED` or `REJECTED`. |
| 5 | `academic_year_code` | Yes | Existing active `AcademicYear.code`. |
| 6 | `external_reference` | Yes | Registrar reference, <mark class="revision">at most 80 characters (`reference`)</mark>. |
| 7 | `rejection_reason` | Rejected only | Closed reason set used by the individual path. |
| 8 | `notes` | Rejected only | Required when rejecting; <mark class="revision">at most 320 characters (`paragraph`)</mark>. |
| 9 | `student_registrar_user_id` | No | If present, must match the task thesis student. |
| 10 | `thesis_id` | No | If present, must match the task thesis. |

A successful row calls the same inscription command as the individual task
form. It completes exactly one existing task and emits one event. The batch has
no task header. A stale, non-pending, or missing task fails the row. Bulk
rejection is restricted to clerk administrators.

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
| `ROW_CURRENT_DECISION_EXISTS` | A current decision exists; use the individual correction mode. |
| `ROW_CORRECTION_REQUIRES_SINGULAR` | The row attempts a correction in bulk. |
| `ROW_REJECTION_REQUIRES_ADMIN` | The bulk inscription row rejects without a clerk administrator. |
| `ROW_STALE` | The inscription task version changed after export. |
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
- Each applied academic row writes its event, domain change, and audit in the same transaction. Bulk inscription also completes its existing task. Academic eligibility and enrolment batches create no task header or task item.
- An unexpected failure rolls back the whole apply; the batch becomes `FAILED`
  and no row is partially applied.
- A row that was valid at dry-run but became invalid is recorded `INVALID`; it
  does not roll back the batch.
- A row that was valid and is now identical to an applied row becomes `NO_OP`.

Batch status is `APPLIED` after a successful apply, `FAILED` after an
unexpected rollback, `DISCARDED` after an explicit discard, or `REJECTED` after
a file-level failure. Row counts and per-row outcomes remain visible in every
terminal state.

A missing apply handler is a batch-level apply error, not
a file error: the request returns `409 IMPORT_HANDLER_NOT_READY` and the
validated batch stays unchanged.

### 7.3 Re-upload and row idempotency

- The same template and checksum returns the existing batch, including its
  outcome, without reparsing or creating a second batch.
- A changed file is a new batch.
- A row with the same template and `external_reference` as an applied row is a
  `NO_OP` when its normalized payload is identical.
- The same reference with a different normalized payload is
  `ROW_REFERENCE_CONFLICT` and creates a reconciliation item; it never
  overwrites the earlier event.



## 8. Contract verification

The CSV contract is verified by contract tests for:

1. all five template downloads matching the registered headers;
2. clean dry runs for each template without domain writes;
3. rejection of mixed or unknown template versions at file level;
4. duplicate rows marked `ROW_DUPLICATE_IN_FILE`;
5. unknown year, term, call, student, thesis, degree, area, account, and inscription task references producing `ROW_UNKNOWN_REFERENCE` with the correct field;
6. mismatched records producing `ROW_MISMATCH`,
   `ROW_SUPERSEDES_REQUIRED`, or `ROW_WINDOW_CLOSED` as applicable;
7. a valid row applying while an invalid row is recorded in the same batch;
8. re-upload of identical bytes returning the same batch and creating no
   second event;
9. raw files being deleted after apply, discard, and rejection while metadata and row outcomes remain;
10. academic batches creating no task header, and bulk inscription completing existing tasks without creating new ones.

## 9. Out of contract

This spec does not define the internal task/item/event model, storage, import
API, onboarding apply, or retention implementation; those are in
[spec-002](spec-002-registrar-import-bus.md). It also does not define
eligibility and enrolment domain application (P2.3) or clerk-console screens
(P2.7).
