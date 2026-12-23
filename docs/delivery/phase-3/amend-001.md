<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 16 | 2026-12-23 | Implemented Amendment 001: shared category constants and constraints, migration `0046_text_length_categories` with truncation/collision checks and `degree_code` rename, schema/service/CSV alignment, OpenAPI/client regeneration, shared frontend primitives and page migrations, tests, and docs. | — |
| 15 | 2026-12-23 | Owner signed off the final classification tables and all pending decisions; amendment status set to Accepted (implementation pending). | — |
| 14 | 2026-12-23 | Resolved specification/document scope: update spec-001, spec-003, database conventions, frontend style guide, delivery records, copy, tests, and generated artifacts in the same change. | — |
| 13 | 2026-12-23 | Resolved system-generated error text: visible error fields use `page` (2500), capped at generation/persistence and rendered read-only without counters. | — |
| 12 | 2026-12-23 | Resolved `degree_codes` naming: migrate `registrar_task.degree_codes` to singular `degree_code` (`String(32)`, `code`) and remove comma/list-shaped API and UI plumbing. | — |
| 11 | 2026-12-23 | Resolved legacy-data policy: truncate all over-limit values during migration, aborting only if truncation would collide with a unique value; no production data exists yet. | — |
| 10 | 2026-12-23 | Resolved UI decision 4: minimum-length fields show visible guidance and validate inline on change/blur/submit; all frontend interaction decisions are settled. | — |
| 9 | 2026-12-23 | Resolved UI decision 3: preserve line breaks everywhere; details/notes use `pre-wrap` and dense tables use `pre-line` with wrapping, without clamping. | — |
| 8 | 2026-12-23 | Resolved UI decision 2: every free-text `paragraph`/`page` field uses a textarea; `code`/`reference`/`line` remain single-line, with the email and signature control exceptions. | — |
| 7 | 2026-12-23 | Resolved UI decision 1: always-visible live counters on textareas, presented compactly to avoid form clutter. | — |
| 6 | 2026-12-23 | Resolved coherence decision 4: all model, schema, service, CSV, OpenAPI, and frontend validation layers align to the shared category caps in the same change. | — |
| 5 | 2026-12-23 | Resolved coherence decision 3: `registrar_task_item.external_reference` is classified as `line` (140). | — |
| 4 | 2026-12-23 | Resolved coherence decision 2: `person.first_name` and `person.last_name` use `code` (32), and both Registrar task name snapshots use `line` (140). | — |
| 3 | 2026-12-23 | Resolved coherence decision 1: the title chain uses `line` (140) for topic, thesis, and Registrar task titles; `thesis.title` leaves `file`. | — |
| 2 | 2026-12-23 | Added the relationship/snapshot coherence assessment (§2.6), corrected `registrar_task_item.external_reference` to `line`, and added coherence decisions to the pending list/jobs. | — |
| 1 | 2026-12-23 | New document. Filed the integral text-length category redesign from bugs-002 item 2: current text-limit inventory, settled six-category policy, current field classification, backend/API/frontend/migration plan, and pending decisions and jobs. | — |

# Amendment 001 — Shared text-length categories and integral text-field redesign

- **Phase:** 3
- **Type:** Amendment
- **Status:** <mark class="revision">Implemented</mark>
- **Opened:** 2026-12-23
- **Applied:** <mark class="revision">2026-12-23</mark>
- **Supersedes:** the frontend-only bugs-002 item 2 assessment and seven-module draft
- **Related:** [bugs-002](bugs-002.md), [plan.md](plan.md), [spec-001](../phase-2/spec-001-csv-exchange.md), [spec-003](spec-003-checks-advisor-evaluation-approval.md), [database conventions](../../guides/database-conventions.md), [frontend style guide](../../guides/frontend-style-guide.md)
- **Commits:** —
- **Verification:** —

## 1. Proposal

`bugs-002` item 2 originally described inconsistent text-field controls, hints, `maxLength` values, and line-preserving read-only rendering across the application. The follow-up inventory showed that the underlying problem is wider than the UI: the data model exposes 19 distinct user-visible text lengths between 32 and 10,000 characters, and the same content is bounded inconsistently across SQLAlchemy models, Alembic constraints, Pydantic schemas, service validation, CSV import validation, OpenAPI, and frontend controls.

The owner directed an integral redesign rather than a frontend-only mirror of the existing limits:

- rationalize lengths into a small set of named categories;
- reduce many of the existing maxima;
- apply one policy from database constraints through the API contract to controls and read-only display; and
- record the full investigation, settled policy, open decisions, and implementation jobs in this amendment before implementation begins.

This amendment is the working record for that redesign. The field classification tables below remain open for owner refinement; implementation is not authorized until the pending decisions are confirmed.

## 2. Assessment

### 2.1 Current implementation and evidence

The previously reported user-visible fields used these 19 distinct character limits: `32`, `40`, `80`, `100`, `120`, `150`, `160`, `200`, `250`, `255`, `300`, `320`, `400`, `500`, `1000`, `2000`, `2500`, `4000`, and `10000`.

Current enforcement is split:

- Short scalar columns use SQLAlchemy `String(n)` for reference codes, identity/profile fields, titles, references, snapshots, and filenames.
- Long-form and note fields use `Text` with effective limits in Pydantic schemas or services (for example 300 for approval check notes/exceptional reason, 1,000–2,000 for most reasons, 2,500 for the private notice, 4,000 for Registrar notes, and 10,000 for abstracts and confidentiality justification).
- Only the review tables currently have explicit database length checks: `check_result.notes` ≤300, `exceptional_approval.reason` ≤300, and `private_approver_notice.content` ≤2,500 from migration `0045_review_text_limits`. SQLite does not enforce `VARCHAR(n)` lengths, so most `String(n)` bounds are application-level only.
- Pydantic declarations generate OpenAPI `maxLength` values, but service validators and CSV import validators repeat limits independently. `reviews/limits.py` and `frontend/src/pages/approver/approvalRules.ts` duplicate the 300/300/2,500 review limits; the admin signature limit is another local constant (`EMAIL_SIGNATURE_MAX_LENGTH = 200`).
- Frontend pages only partially mirror the backend limits. The approval pages and Settings signature field have explicit limits, counters, or read-only handling; most other forms lack `maxLength`, rows, live counters, minimum-length guidance, or line-preserving read-only rendering.

### 2.2 Settled length categories

The category names and exact maxima are settled:

| Category | Max chars | Normal-line estimate | Intended use |
|---|---:|---:|---|
| `code` | 32 | ~0.4 line | Reference codes, code snapshots, identity-card number, and person given/family names; single-line control |
| `reference` | 80 | ~1 line | Single-line identifiers, references, names, positions, and short labels; single-line control |
| `line` | 140 | ~2 lines | Single-line labels/titles/descriptions that may wrap in read-only display; single-line control |
| `paragraph` | 320 | ~4 lines (3–5) | Short free text, notes, reasons, descriptions, decision notes; textarea for free text. Email also uses 320 and remains a single-line `type="email"` input. |
| `page` | 2500 | ~31–35 lines (~350–420 words) | Long-form content: abstracts, justifications, private notice, longer notes, bounded system error text; textarea with internal scrolling |
| `file` | 255 | ~1 filename line (~3.4 wrapped prose lines) | Filenames only; category defines the length only, not a file upload control |

Decisions embedded in the table:

- A normal line is estimated at roughly 75–80 characters of prose; rendered lines vary with width and typography.
- `paragraph` is 320 rather than 300 so email addresses fit without a separate email category. Email fields remain single-line `type="email"` controls and do not become textareas.
- `line` was reduced from 200 to 140; `file` is a separate 255 category for filenames only; thesis and Registrar task titles stay in `line` alongside the topic title.
- `page` is 2,500 characters, roughly one form page rather than a dense printed page. The existing private-notice limit of 2,500 therefore stays `page`.
- The approval check-notes and exceptional-reason limits move from 300 to `paragraph` (320); this requires updating the approval copy and spec-003.
- The `paragraph`/`page` minimums so far are: confidentiality justification minimum 10, People-policy access reason minimum 3. Existing other minimums of 1 remain.

### 2.3 Current field classification (for owner review)

The tables below record the classification as refined so far. `↑`/`↓` compare the proposed category cap with the old cap; `=` means unchanged. This is the current draft for continued owner review, not yet a frozen decision.

#### People and access

| Field | Old cap | Category | Change |
|---|---:|---|---|
| `person.first_name` | 100 | `code` (32) | ↓ |
| `person.last_name` | 150 | `code` (32) | ↓ |
| `person.email` | 320 | `paragraph` (320) | = · single-line email |
| `person.id_card_number` | 40 | `code` (32) | ↓ |
| `staff.position` | 120 | `reference` (80) | ↓ |
| `staff.organisational_unit` | 160 | `reference` (80) | ↓ |
| `staff.employee_id` | 80 | `reference` (80) | = |
| `student.registrar_user_id` | 80 | `reference` (80) | = |
| `external_person.organisation` | 200 | `line` (140) | ↓ |
| `external_person.notes` | 2,000 | `paragraph` (320) | ↓ |
| `student_topic_request_access.reason` | 3–2,000 | `paragraph` (320) | ↓ · min 3 kept |
| `teacher_availability_exclusion.private_note` | 2,000 | `paragraph` (320) | ↓ |
| `auth_user.login_id` | 120 | `reference` (80) | ↓ |

#### Reference data and settings

| Field | Old cap | Category | Change |
|---|---:|---|---|
| `academic_year.code` | 32 | `code` (32) | = |
| `academic_year.name` | 200 | `reference` (80) | ↓ |
| `term.code` | 32 | `code` (32) | = |
| `term.name` | 200 | `reference` (80) | ↓ |
| `degree.code` | 32 | `code` (32) | = |
| `degree.name` | 200 | `line` (140) | ↓ |
| `knowledge_area.code` | 32 | `code` (32) | = |
| `knowledge_area.name` | 200 | `line` (140) | ↓ |
| `knowledge_area.description` | 2,000 | `paragraph` (320) | ↓ |
| `room.code` | 32 | `code` (32) | = |
| `room.name` | 200 | `reference` (80) | ↓ |
| `defence_call.code` | 32 | `code` (32) | = |
| `defence_call.name` | 200 | `reference` (80) | ↓ |
| `room_blackout.reason` | 500 | `reference` (80) | ↓ |
| `foundation_setting.value` | unbounded; signature keys 200 | `line` (140) for signature keys | ↓ · other keys unaffected |

#### Topics, theses, confidentiality

| Field | Old cap | Category | Change |
|---|---:|---|---|
| `thesis_topic.title` | 300 | `line` (140) | ↓ |
| `thesis_topic.abstract` | 10,000 | `page` (2,500) | ↓ |
| `confidentiality_request.justification` | 10–10,000 | `page` (2,500) | ↓ · min 10 kept |
| `confidentiality_request.decision_note` | 2,000 | `paragraph` (320) | ↓ |
| `thesis.title` | 300 | `line` (140) | ↓ |
| `thesis.abstract` | 10,000 | `page` (2,500) | ↓ |
| `thesis.registrar_reference` | 80 | `reference` (80) | = |
| `thesis_degree.code` | 32 | `code` (32) | = |
| `thesis_degree.name` | 200 | `line` (140) | ↓ |

#### Reviews and approvals

| Field | Old cap | Category | Change |
|---|---:|---|---|
| `rubric.title` | 200 | `line` (140) | ↓ |
| `rubric_dimension.title` | 200 | `line` (140) | ↓ |
| `rubric_dimension.description` | 2,000 | `paragraph` (320) | ↓ |
| `exceptional_approval.reason` | 300 | `paragraph` (320) | ↑ · +20 |
| `check_result.notes` | 300 | `paragraph` (320) | ↑ · +20 |
| `private_approver_notice.content` | 2,500 | `page` (2,500) | = |

#### Registrar, enrolment, and imports

| Field | Old cap | Category | Change |
|---|---:|---|---|
| `registrar_task.student_registrar_user_id` | 80 | `reference` (80) | = |
| `registrar_task.student_name` | 250 | `line` (140) | ↓ |
| `registrar_task.degree_code` | 400 | `code` (32) | ↓ · single primary degree code |
| `registrar_task.title` | 300 | `line` (140) | ↓ |
| `registrar_task.approver_name` | 250 | `line` (140) | ↓ |
| `registrar_task.external_reference` | 80 | `reference` (80) | = |
| `registrar_task.notes` | 4,000 | `paragraph` (320) | ↓ |
| `registrar_event.external_reference` | 80 | `reference` (80) | = |
| `registrar_event.notes` | 4,000 | `paragraph` (320) | ↓ |
| `csv_import_batch.file_name` | 255 | `file` (255) | = |
| `csv_import_batch.error_message` | unbounded | `page` (2,500) | cap added · system-generated |
| `csv_import_row.external_reference` | 80 | `reference` (80) | = |
| `csv_import_row.error_message` | unbounded | `page` (2,500) | cap added · system-generated |
| `eligibility_decision.external_reference` | 80 | `reference` (80) | = |
| `eligibility_decision.reason_text` | 1,000 | `paragraph` (320) | ↓ |
| `eligibility_decision.correction_reason` | 2,000 | `paragraph` (320) | ↓ |
| `thesis_attempt.late_reason` | 1,000 | `paragraph` (320) | ↓ |
| `thesis_attempt.cancellation_reason` | 2,000 | `paragraph` (320) | ↓ |

#### Committees and scheduling

| Field | Old cap | Category | Change |
|---|---:|---|---|
| `committee_issue.reason` | 2,000 | `paragraph` (320) | ↓ |
| `committee_issue.decision_reason` | 2,000 | `paragraph` (320) | ↓ |
| `committee_replacement.reason` | 2,000 | `paragraph` (320) | ↓ |
| `committee_replacement.decision_reason` | 2,000 | `paragraph` (320) | ↓ |
| `defence_appointment.cancel_reason` | 2,000 user input | `paragraph` (320) | ↓ · internal system reason codes unaffected |
| `scheduling_run.error_message` | unbounded | `page` (2,500) | cap added · system-generated |

#### Files and notifications

| Field | Old cap | Category | Change |
|---|---:|---|---|
| `file_object.original_filename` | 255 | `file` (255) | = |
| `outbox_event.last_error` | unbounded | `page` (2,500) | cap added · system-generated |

Additional model text fields not included in the earlier visible-field tables but to classify consistently if surfaced: `teacher.department` → `line` (140), `teacher.employee_id` → `reference` (80), `registrar_task_item.external_reference` → `line` (140; generated system references can reach ~96 characters). Internal IDs, enum/status codes, hashes, storage keys, tokens, JSON snapshots, audit payloads, encrypted secrets, password/token/MFA policy fields, and non-visible technical columns remain out of scope.

### 2.4 Important semantic detail: `registrar_task.degree_codes`

A thesis belongs to a single primary degree. `registrar_task.degree_codes` is a snapshot of that single degree code copied when the inscription task is created:

- `create_inscription_task_in_transaction` calls `repository.thesis_degree_codes()`, which selects `ThesisDegree` rows with `kind = PRIMARY` and returns their codes; the service stores them comma-separated.
- The API splits the stored string into `list[str]`, and the UI joins it with `·` in the Registrar queue, completion drawer, and home task metadata.
- The plural name, list API, and `String(400)` width are leftovers from the earlier model that could store double-degree/base-degree snapshots. Migration `0035_remove_thesis_base_degrees` normalized existing inscription tasks to the single primary degree and removed `BASE` snapshots; base degrees remain reference configuration only.
- Therefore the field is classified as `code` (32). Any historic row with more than one code is invalid against current semantics and must not drive sizing. Resolved — rename the column to `registrar_task.degree_code` (`String(32)`), expose `degree_code: str` in the task API instead of `degree_codes: list[str]`, remove comma splitting/joining and list UI joins, and update OpenAPI/client, fixtures, tests, and docs. Migration `0046_text_length_categories` handles the column rename/truncation alongside the category changes.

### 2.5 Frontend findings to carry into implementation

- **Control/limit gaps:** `TopicFormDrawer` lacks limits on title/abstract; `ConfidentialityDrawer`/`ConfidentialityPage` lack max/rows/minimum guidance; Directory create/edit lack limits on all editable text fields; People-policy and Availability textareas lack minimum validation/counters; Registrar complete/actions render 1,000–2,000-character reasons as single-line inputs and omit reference/notes limits; Scheduling/Slots/Committees/thesis replacement reasons lack limits/rows/counters; Evaluation scheme dimension descriptions and Foundation `CrudPanel` fields lack `maxLength`/`minLength` configuration; approval/Settings already have partial patterns to generalize.
- **Read-only line-break gaps:** confidentiality decision justification, committee review/replacement reason cells and drawers, availability private note, People-policy access-history reason, blackout reason, read-only rubric descriptions, cancellation reason, and area-description table text currently collapse line breaks where rendered as plain strings.
- **Existing baselines:** approval pages have `ReadOnlyNote`, `approvalRules.ts` constants, and pre-wrap CSS; Settings email signature uses API `max_length`, the `{{used}} of {{max}} characters` counter, and `<pre>` preview; dossier has its own pre-wrap class. These should become shared primitives rather than be duplicated.
- **Settled UI policy:** single-line inputs for `code`, `reference`, `line`, and name surfaces; every free-text `paragraph`/`page` field uses a textarea (rows 4 and 8–10 respectively, with CSS minimum height); `room_blackout.reason` and other `reference` fields remain single-line; email remains a single-line `type="email"` input despite `paragraph` 320; the email signature remains a multiline textarea despite `line` 140; system-generated error fields are read-only text; live muted character counter on every textarea, presented as compact helper-size field metadata (right-aligned when space permits, wrapping beneath help on narrow screens; no border, box, icon, or duplicate static limit copy) to avoid form clutter; no counters on single-line or secret fields; minimum-length fields show concise localized guidance (for example “At least 10 characters” / “Mínim 10 caràcters”) and validate inline on change/blur/submit with localized errors, `aria-invalid`, and `aria-describedby`; keep submit/activate enabled and validate inline rather than silently disabling it, with the server as final guard, and clear stale errors when conditional fields become optional or hidden; preserve line breaks everywhere: `pre-wrap`/`overflow-wrap: anywhere` in details and notes, `pre-line` plus wrapping in dense tables, with no line clamping; preserve Markdown rendering for abstracts and `<pre>` for signatures; shared `TextAreaField`, `ReadOnlyText`, `ReadOnlyNote`, and frontend limit module; CSRF/ARIA/required/help/error wiring preserved; auth/password/token and decimal fields remain governed by their existing policies.

### 2.6 Relationship and snapshot coherence assessment

**Conclusion.** Coherence does not yet fully hold. Most current source/snapshot pairs match, but the current model has an off-by-one name-snapshot defect, and the draft category mapping introduces relationship mismatches plus validation-layer mismatches that must be resolved before freezing.

**Current model.**

- `registrar_task.student_name` and `registrar_task.approver_name` snapshot `Person.display_name` (`first_name + " " + last_name`). Current maxima `100 + 1 + 150 = 251` characters exceed both `String(250)` columns. SQLite accepts the maximum, but PostgreSQL would reject it. This is an existing coherence defect.
- Coherent current pairs include: `degree.code` 32 ↔ `thesis_degree.code` 32; `degree.name` 200 ↔ `thesis_degree.name` 200; `thesis_topic.title` 300 ↔ `thesis.title` 300 ↔ `registrar_task.title` 300; `thesis_topic.abstract`/`thesis.abstract` (same 10,000-effective source); external references across inputs, task, event, thesis, eligibility, and CSV rows at 80; `student.registrar_user_id` ↔ `registrar_task.student_registrar_user_id` at 80; filenames at 255 with matching 255 validation/truncation; and email at 320.
- `registrar_task.degree_codes` is `String(400)`/list-shaped while current semantics are one primary degree code (32); this is legacy over-width/shape rather than a truncation risk. It is renamed to singular `degree_code` with the category change. `registrar_task_item.external_reference` is `String(200)` because generated run-item references can reach about 96 characters (for example `scheduling-run:{uuid}:attempt:{uuid}`); user references are 80.

**Draft mapping findings.**

| Relationship | Source | Derived/snapshot | Draft mapping | Finding |
|---|---|---|---|---|
| Thesis title chain | `thesis_topic.title` | `thesis.title` → `registrar_task.title` | `line` 140 → `file` 255 → `line` 140 | `thesis.title` has enough capacity but a different category; `registrar_task.title` (140) is smaller than its source (255), so a title of 141–255 characters would fail or truncate. |
| Full name snapshots | `person.first_name` + `person.last_name` | `registrar_task.student_name`; `registrar_task.approver_name` | each `code` 32 → max display name 65; both snapshots `line` 140 | Coherent: 65 ≤ 140. Historical name lengths were reviewed and fit `code` (32); no separate combined-name constraint is needed. |
| Degree code | `degree.code` | `thesis_degree.code`; `registrar_task.degree_code` | `code` 32 → `code` 32; `code` 32 | Coherent after enforcing single primary-degree semantics; the column/API are renamed to singular `degree_code` and comma/list plumbing is removed. |
| Degree name | `degree.name` | `thesis_degree.name` | `line` 140 → `line` 140 | Coherent once both limits are updated. |
| Abstract | `thesis_topic.abstract` | `thesis.abstract` | `page` 2500 → `page` 2500 | Coherent. |
| Registrar student ID | `student.registrar_user_id` | `registrar_task.student_registrar_user_id` | `reference` 80 → `reference` 80 | Coherent. |
| External references | input/CSV references | task, event, thesis, eligibility, CSV row, late confirmation | `reference` 80 | Coherent once every input and CSV validator is capped at 80. `registrar_task_item.external_reference` is settled as `line` (140), which fits the generated-reference maximum (~96). |
| Notes mirror | task notes and eligibility/enrolment reasons | `registrar_event.notes` | `paragraph` 320 | Coherent once all input and CSV validators are lowered to 320; they currently still allow 1,000–4,000 characters. |
| Filenames | upload validation / CSV filename | `file_object.original_filename`; `csv_import_batch.file_name` | `file` 255 | Coherent; both validators already cap/truncate at 255. |
| Email | `person.email` | `email_delivery.recipient` | `paragraph` 320 | Coherent; both use 320. |
| Signature setting | per-key signature value | `foundation_setting.value` (key-scoped) | `line` 140 | Not a cross-column relationship, but the per-key validator currently allows 200; it must be reduced to 140 with the category change. |

**Validation-layer coherence.** Every input schema, service validator, CSV validator, frontend `maxLength`, and OpenAPI constraint must use the same category cap as its stored column; otherwise a request can pass validation and fail at the database/on PostgreSQL. Current replicated limits that must change include: login ID 120→80; person first/last names 100/150→32; ID-card 40→32; staff position/organisational unit 120/160→80; external organisation 200→140; notes and reasons 1,000/2,000/4,000→`paragraph` 320; rubric titles 200→140 and dimension descriptions 2,000→320; reference names 200→140 and area descriptions 2,000→320; blackout reason 500→80; email signature 200→140; approval check notes/exceptional reason 300→320; and CSV spec notes 2,000/4,000→320. CSV values must also be validated before creating `CsvImportRow` so an over-limit reference cannot reach a narrow column.

**Coherence decisions required.**

1. **Title chain.** Resolved — Option A: `thesis_topic.title`, `thesis.title`, and `registrar_task.title` all use `line` (140). `file` (255) remains filename-only.
2. **Full-name snapshots.** Resolved — `person.first_name` and `person.last_name` use `code` (32), giving a maximum composed display name of 65 characters; both `registrar_task.student_name` and `registrar_task.approver_name` use `line` (140). Historical name lengths were reviewed and fit the 32-character name fields, so no separate combined-name constraint is needed.
3. **Generated task-item reference.** Resolved — Option A: `registrar_task_item.external_reference` uses `line` (140), fitting generated references and 80-character user/CSV references.
4. **Validation alignment.** Resolved — Option A: all model, schema, service, CSV, OpenAPI, and frontend validation layers align to the shared category caps in the same implementation, including the per-key signature validator and CSV pre-persistence validation.

## 3. Decision

### 3.1 Settled items

- The integral redesign supersedes the frontend-only item 2 assessment and the earlier seven-module proposal.
- The six categories and maxima are `code` 32, `reference` 80, `line` 140, `paragraph` 320, `page` 2500, and `file` 255. No separate email category is used.
- `paragraph = 320` keeps email addresses within a category without turning them into textareas.
- `registrar_task.degree_code` (formerly `degree_codes`) is `code` 32, represents one primary degree code, and is exposed as a singular string; comma/list-shaped storage, API, and UI plumbing is removed in migration `0046_text_length_categories`.
- Minimum-length requirements already identified for confidentiality justification (10) and People-policy access reason (3) are retained and must become visible/inline validated.
- The private-notice maximum stays 2,500 under `page`. Approval check notes and exceptional reason move from 300 to 320 under `paragraph`, requiring the corresponding spec/style-guide update.
- `page` is 2,500 characters (~350–420 words), treated as about one normal form page rather than a dense printed page.

### 3.2 Pending decisions (owner confirmation)

1. Final classification sign-off — resolved: owner accepted the §2.3 field-classification tables, the additional model fields, and the §2.6 coherence resolutions on 2026-12-23; amendment status is `Accepted` and implementation may proceed.
2. Frontend interaction policy — resolved in full: always-visible live compact counters on every textarea; all free-text `paragraph`/`page` fields use textareas with the email single-line and signature multiline exceptions; preserve line breaks everywhere with `pre-wrap` in details/notes and `pre-line` plus wrapping in dense tables without clamping; minimum-length fields show visible guidance and validate inline on change/blur/submit with localized errors and ARIA wiring, keeping submit enabled and clearing stale errors.
3. Legacy-data handling — resolved: truncate all over-limit values during the migration, including names, titles, references, descriptions, abstracts, justifications, notes, reasons, and filenames (preserving filename extensions where applicable). Abort only when truncation would collide with an existing unique value or otherwise violate a unique constraint. This is accepted because no production application is running; only dev/test data exists. Truncation is irreversible and must be covered by migration/truncation/collision-abort tests.
4. `registrar_task.degree_codes` naming — resolved: migrate to singular `registrar_task.degree_code` (`String(32)`, `code`), API `degree_code: str`, and remove comma/list-shaped storage and UI plumbing; update OpenAPI/client/tests/fixtures/docs and include the rename in migration `0046_text_length_categories`.
5. Visible system-generated error text — resolved: `scheduling_run.error_message`, `csv_import_batch.error_message`, `csv_import_row.error_message`, and `outbox_event.last_error` use `page` (2500), enforced when generating and persisting errors through the shared constant; replace the outbox dispatcher's separate 2,000 limit with 2,500; migration truncates longer existing values; render read-only with line preservation and no control/counter.
6. Specification/document updates — resolved: update spec-003 approval limits/copy (check notes and exceptional reason 300→320; private notice stays 2,500), spec-001 CSV field limits (onboarding and Registrar import columns aligned to categories; teacher-onboarding multi-degree list semantics preserved with each code at 32), database conventions (categories, constants, checks, migration policy), frontend style guide (controls, counters, read-only rules, minimum validation, exceptions, `degree_code` wording), delivery records, tests, and generated artifacts in the same implementation.
7. Resolved — all relationship/snapshot coherence decisions in §2.6 are settled (title chain, full-name snapshots, generated task-item reference, and same-change validation alignment).

### 3.3 Proposed implementation design (after confirmation)

**Backend and data model**

- Add `backend/shared/text_limits.py` (or equivalent shared module) holding the six category values and required minimums, used by SQLAlchemy models/constraints, Pydantic schemas, service validators, CSV import validation, and admin signature validation.
- Add portable database `CHECK` constraints for bounded content columns (`NULL OR length(col) <= N`, matching trimmed minimum semantics where applicable). Keep `String(module)` for `code`/`reference`/`line`/`file` and `Text` plus checks for `paragraph`/`page`, or another model/Alembic parity-equivalent scheme. SQLite length enforcement requires checks; `alembic check` and schema tests must remain green.
- Regenerate OpenAPI and the generated SPA schema; add contract tests asserting category limits are present and aligned.
- Add a linear migration (provisional name `0046_text_length_categories`) to reduce widths/add checks, with a preflight report and the settled truncation policy: all over-limit values are truncated, preserving filename extensions; the migration aborts only if truncation would collide with a unique value or violate a unique constraint. Update seed/fixtures/volume data and cover fresh/populated/truncation/collision-abort/downgrade paths. Document that truncation is irreversible.
- Align CSV import validation and `spec-001` column rules, including student/teacher onboarding identities, references, email, codes, and notes.

**Frontend**

- Add shared limit constants mirrored from the categories, `TextAreaField` with explicit rows/max/min/required/error/help/counter wiring, and shared `ReadOnlyText`/`ReadOnlyNote`; reuse `FieldLabel`/`RequirementTag`.
- Apply single-line vs textarea control rules, live counters for textareas, localized `form.characterCount`, minimum-length inline validation, conditional required/help behavior, and `pre-wrap`/`pre-line` read-only display across all affected pages.
- Use category constants in `CrudPanel.FieldConfig` (`maxLength`/`minLength`) and replace local approval/settings constants and duplicate static limit hints.
- Migrate in stages: shared primitives/approval/Settings; Topics/Confidentiality/Directory/People/Availability/Scheduling/Slots/MyDefence; Registrar/Committees/Evaluation/Foundation; final auth/outbox audit, tests, visual baselines, and docs.

**Verification and documentation**

- Backend tests for constants, schema/service/CSV boundaries, database checks, model/Alembic parity, OpenAPI limits, fixture validity, and migration paths.
- Frontend tests for control choices, category limits, counters, minimum validation, conditional help, and read-only line preservation; desktop/mobile visual coverage in both locales.
- Update this amendment's revision history and implementation record; update [database conventions](../../guides/database-conventions.md), [frontend style guide](../../guides/frontend-style-guide.md), spec-001, spec-003, and the affected delivery indexes. Run `make check`, `make schema-check`, `make api-check`, `make visual`, and migration/postgresql checks as applicable.

## 4. Implementation record

<div class="revision">

Implemented 2026-12-23.

**Backend, data model, and API.** Added `backend/shared/text_limits.py` as the single definition of `code` 32, `reference` 80, `line` 140, `paragraph` 320, `page` 2500, `file` 255, email 320, and the minimums (access reason 3, confidentiality justification 10). Updated SQLAlchemy models and Pydantic schemas, service/CSV validators, admin signature validation, and visible system-error truncation to the category caps; added portable `CHECK` constraints for paragraph/page fields and updated the review constraints to 320. Added migration `0046_text_length_categories` to truncate over-limit legacy values (with unique-collision preflight abort for login IDs and task-item references), backfill the access-gate default reason, truncate signature values, replace/add constraints, and rename `registrar_task.degree_codes` to `degree_code` (`String(32)`), with downgrade support. Regenerated `docs/openapi.json` and `frontend/src/api/schema.d.ts`; `RegistrarTaskRead` now exposes singular `degree_code`.

**Frontend.** Added `frontend/src/forms/textLimits.ts`, shared `TextAreaField` (rows, max/min, required/ARIA wiring, help/error, compact live character counter), and shared `ReadOnlyText`/`ReadOnlyNote`. Migrated Directory, Topics/Confidentiality, People policy/Availability, Registrar complete/actions/imports, Scheduling, Slots, My defence, Committees/replacements/thesis replacement, Evaluation schemes, Foundation reference data, approval pages, Settings, Outbox, and dossier surfaces to category limits, textarea conversion, counters, minimum-length validation, and line-preserving read-only rendering; removed duplicate static limit copy and the old `signatureCount` key. Added/updated component, i18n, page, stylesheet, and visual-fixture coverage.

**Tests and documentation.** Added `tests/test_text_limits.py` for category constants, schema boundaries, OpenAPI max lengths, migration truncation/rename, and unique-collision abort; updated review/signature/migration/existing tests and fixture data. Updated `docs/guides/database-conventions.md`, `docs/guides/frontend-style-guide.md`, `spec-001`, and `spec-003` with revision marks; updated Phase 3 indexes and bugs-002 tracking.

</div>

## 5. Verification

<div class="revision">

- Backend lint/format/typecheck: ruff check, ruff format --check, and mypy passed
- Backend tests: `pytest -n 4 --cov=backend --cov=worker --cov-report=term-missing --cov-fail-under=80` passed — 476 passed, 2 skipped, 87.85% coverage; targeted `tests/test_text_limits.py`, registrar import/action/bus, signature, and migration suites also passed after the final truncation edits
- `make schema-check`: passed (`0046_text_length_categories` matches SQLAlchemy metadata)
- `make api-check`: passed
- Frontend lint/typecheck/tests/build: passed — 467 tests across 64 files; production build passed; npm audit found 0 vulnerabilities
- `make visual`: passed — 83 passed, 3 skipped (existing mobile skips)
- Migration/PostgreSQL checks: SQLite fresh and populated upgrade, truncation, collision-abort, and downgrade tests pass; PostgreSQL CI profile remains the environment-specific check

</div>

## 6. Pending jobs

<div class="revision">

| Area | Job | Status |
|---|---|---|
| Policy | Field-classification tables signed off; amendment accepted | Done |
| Policy | Relationship/snapshot coherence findings in §2.6 resolved and implemented | Done |
| Policy | All policy decisions settled | Done |
| Backend | Shared category constants, model/schema/service/CSV alignment, DB checks | Done |
| Migration | Length-reduction migration with preflight, truncate-all/unique-collision-abort policy, `degree_code` rename, and tests | Done |
| API | OpenAPI/client regeneration and limit contract tests | Done |
| Frontend | Shared primitives/limit constants/counter/read-only components and page migrations | Done |
| Verification | Fixtures, unit/component/backend/migration/visual tests and baselines | Done |
| Docs | Database conventions, frontend style guide, spec-001, spec-003, and indexes | Done |
| Tracking | Link resolution from bugs-002 item 2 and update Phase 3 index | Done |

</div>
