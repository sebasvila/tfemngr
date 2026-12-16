<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-11-29 | Aligned the internal bus with Observation 4: academic batches are transport-only, bulk inscription completes existing tasks, singular events may have no task link, and corrections are singular. | `b68f918` |
| 1 | 2026-11-19 | New document. Defines the internal registrar import bus, task/item/event contract, onboarding apply, storage, API, authorization, retention, and handler boundary. The public CSV contract remains in spec-001. | — |

# Spec 002 — Registrar import bus and application

- **Phase:** 2
- **Type:** Spec
- **Status:** Active
- **Opened:** 2026-11-19
- **Package:** [P2.2 Registrar bus and CSV](plan.md#p22--registrar-bus-and-csv)
- **Owner:** Project owner
- **Related:** [spec-001 — CSV exchange contract](spec-001-csv-exchange.md), [plan §2.1 CSV exchange](plan.md#21-csv-exchange-d4), [architecture §10.1](../../architecture.md#101-registrar-bridge)

## 1. Scope

This spec defines the internal transport and application contract behind the
CSV exchange:

- the `RegistrarTask` header and `RegistrarTaskItem` rows;
- the `CsvImportBatch` and `CsvImportRow` records;
- the import API and its authorization;
- student and teacher onboarding apply;
- <mark class="revision">the action, event, and transport envelope;</mark>
- raw-file retention and audit.

The public file contract — template names, columns, validation codes, and
dry-run/apply outcomes — is in [spec-001](spec-001-csv-exchange.md). Eligibility
and enrolment domain application belongs to P2.3. Clerk-console screens belong
to P2.7.

## 2. Batch and row lifecycle

The API and storage implement the lifecycle defined in
[spec-001 §7](spec-001-csv-exchange.md#7-dry-run-apply-and-idempotency):

- a batch is `VALIDATED`, `APPLIED`, `FAILED`, `DISCARDED`, or `REJECTED`;
- a row is `VALID`, `INVALID`, `APPLIED`, or `NO_OP`;
- file-level and row-level error codes are owned by spec-001 and are stored
  unchanged;
- apply is transactional; expected row failures do not roll back valid rows,
  and an unexpected failure rolls back the whole batch.

<mark class="revision">`CsvImportBatch` stores the template ID, original file name, SHA-256 checksum, raw size, row counts, status, uploader, timestamps, and raw-file state. Its task link is used by the simpler onboarding flow and historical batches; academic eligibility and enrolment batches leave it null. `CsvImportRow` stores the batch, row number, external reference, optional inscription task link, normalized payload, status, error code, field, message, subject links, and event link; `(batch_id, row_number)` is unique.</mark>

## 3. Task, item, and event contract

<mark class="revision">`RegistrarTask` is a durable work item for an external action. The thesis inscription task is created in the agreement transaction. Academic eligibility and enrolment batches do not create task headers; their candidate lists are runs or derived reads. `RegistrarTaskItem` remains available for the simpler onboarding and historical bulk-work flows.

A bulk inscription batch completes existing inscription tasks. Each row carries `task_id` and `task_version`, and a successful row calls the same completion command as the individual Registrar actions resource. The batch creates no task header.

`RegistrarEvent` is the consignation record. `task_id` is nullable: a direct singular event has no task link, a bulk inscription event links to its existing task, and an academic import event links to no task. Event types cover:

- `THESIS_INSCRIPTION_CONFIRMED` and `THESIS_INSCRIPTION_REJECTED`
- `ELIGIBILITY_RECORDED` and `ELIGIBILITY_CORRECTED`
- `ENROLMENT_CONFIRMED`, `ENROLMENT_REACTIVATED`, and `ENROLMENT_CANCELLED`
- `STUDENT_ONBOARDED` and `TEACHER_ONBOARDED`

The event dedupe key is stable across the individual and bulk transports. Event status is `APPLIED` for an applied fact or `RECONCILIATION` for an ambiguous row. Invalid rows do not create events. A no-op row does not create a second event.</mark>

## 4. Onboarding apply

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

A student profile receives the default `StudentTopicRequestAccess` through the
existing onboarding helper. A teacher with no area codes is still created; the
row notes that committee eligibility remains false until areas are added.

## 5. Data model and retention

P2.2 adds or changes:

- `RegistrarTask`: nullable generic fields; new task types.
- `RegistrarTaskItem`: new table, unique `(task_id, external_reference)`.
- `CsvImportBatch`: batch metadata, checksum, status, uploader, task link, and
  raw-file state.
- `CsvImportRow`: row number, external reference, normalized payload, outcome,
  subject links, and event link.
- `RegistrarEvent`: nullable item and subject links; Phase 1 constraints relaxed
  only where needed; dedupe key remains globally unique.
- Permission catalogue: `ELIGIBILITY_IMPORT`, `ENROLMENT_IMPORT`, and
  `PEOPLE_IMPORT`.

Raw uploaded bytes are staged in the runtime data area with clerk-only access.
They are deleted immediately after a terminal apply, discard, or rejection, and
an abandoned dry run is deleted after 24 hours. Metadata, checksum, row
outcomes, and errors remain under the five-year D14 window. No endpoint serves
the raw file after deletion.

## 6. API surface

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

<mark class="revision">The individual Registrar actions endpoints are `GET /theses/{id}/actions`, `POST /theses/{id}/eligibility`, and `POST /theses/{id}/enrolment-confirmations`. Candidate prefills are `GET /inscription-candidates.csv`, `GET /terms/{id}/eligibility-candidates.csv`, and `GET /terms/{id}/enrolment-candidates.csv`.</mark>

<mark class="revision">The template permission is selected from the batch template: `REGISTRAR_TASK_COMPLETE` for inscription, `ELIGIBILITY_IMPORT`, `ENROLMENT_IMPORT`, or `PEOPLE_IMPORT`. Import listings are filtered to the templates the actor may import. A template handler that is not registered produces `409` with code `IMPORT_HANDLER_NOT_READY`.</mark>

## 7. Authorization

The import permissions are granted to `CLERK_PLAIN`, `CLERK_ADMIN`, and
`SUPERUSER`:

- `REGISTRAR_TASK_COMPLETE` for inscription batches and templates;
- `ELIGIBILITY_IMPORT` for eligibility batches and templates;
- `ENROLMENT_IMPORT` for enrolment batches and templates;
- `PEOPLE_IMPORT` for student and teacher onboarding batches and templates.

<mark class="revision">`ELIGIBILITY_RECORD` and `ENROLMENT_CONFIRM` govern the individual academic actions. `ENROLMENT_CANCEL` remains the privileged correction permission. `REGISTRAR_TASK_READ` governs task and action-context reads. Import mutations also require the existing CSRF and origin checks.</mark>

## 8. Handler boundary

P2.2 registers the student and teacher onboarding apply handlers. The
eligibility and enrolment handlers are registered by P2.3 against the same
contract. Until a template's handler is registered, applying that template
returns `409 IMPORT_HANDLER_NOT_READY`; the validated batch remains unchanged
and no domain state is written.

<mark class="revision">A handler receives the validated batch and its rows, revalidates the current domain state, and writes its domain change, event, row outcome, and audit in the apply transaction. Academic eligibility and enrolment handlers create no task or item. The inscription handler completes existing tasks. Onboarding keeps its simpler task/item flow. The handler does not change the file contract.</mark>

## 9. Contract verification

The internal contract is verified by tests for:

1. onboarding creating a person, profile, pending-first-login account with the
   supplied `user_id`, activation email intent, audit entries, task, item, and
   event;
2. re-applying onboarding updating a matched person without duplicating the
   profile or account;
3. conflicting identifiers producing `ROW_PROFILE_CONFLICT`;
4. import authorization covering `ELIGIBILITY_IMPORT`, `ENROLMENT_IMPORT`, and
   `PEOPLE_IMPORT` for every role;
5. the migration preserving Phase 1 tasks and events and leaving the task and
   event constraints valid on SQLite and PostgreSQL;
6. eligibility and enrolment apply returning `IMPORT_HANDLER_NOT_READY` until
   P2.3 registers its handlers;
7. the OpenAPI document and generated frontend client including the endpoints
   and schemas;
8. task, item, and event idempotency by batch, external reference, and event
   dedupe key;
9. raw-file deletion and metadata retention after terminal batch states;
10. <mark class="revision">academic batches creating no task header, bulk inscription completing existing tasks, and correction rows rejected with the singular-action code.</mark>

## 10. Out of scope

This spec does not define the CSV column sets, file format, or row error codes;
those are in [spec-001](spec-001-csv-exchange.md). It also does not define
eligibility and enrolment domain application (P2.3) or clerk-console screens
(P2.7).
