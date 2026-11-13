<div class="revision-legend">

<mark class="revision">New document.</mark> <mark class="revision">MFA update 2026-11-01: the global clerk-cohort policy described below is superseded by the per-account policy in migration `0013_mfa_account_requirement`; the rest of the identity amendment remains historical evidence.</mark> This identity-amendment plan was introduced after the revised `application.orig.md`. The shared-Person implementation, migration, API, client, UI, and tests are in place. The follow-on `0008_mfa_policy` migration adds the global clerk-cohort MFA policy, `0009_user_management_model` adds the person-centric directory and automatic first-login accounts, and `0010_teacher_role_name` renames the teaching role to `TEACHER`; the four-profile amendments `0011_user_profiles` and `0012_external_profile_active` make Staff explicit, compute baseline roles from profile status, and keep External profiles active.

</div>

# Plan amendment 001 — Identity model

**Phase:** 1<br />
**Type:** Plan amendment<br />
**Status:** <mark class="revision">Option B implemented and verified locally and in remote CI run [`40719909027`](https://github.com/sebasvila/tfemngr/actions/runs/40719909027).</mark><br />
**Source requirement:** [application.orig.md](../../product/source/application.orig.md) revision on 2026-10-27.<br />
**Architecture:** [Architecture §11.3.1](../../architecture.md#1131-identity-and-role-amendment).<br />
**Phase 0 baseline:** `0006_outbox_request_id`; <mark class="revision">the amendment migration is [`0007_person_identity_scopes`](../../../backend/alembic/versions/0007_person_identity_scopes.py).</mark><br />

## 1. Requirement delta

The revised application now requires:

1. A unique corporate `UserId` that is the usual login identifier and is shared with corporate services.
2. Account identity attributes: name, surname, unique corporate email, and an informative ID-card number.
3. A unique registrar user ID for students only.
4. A school-wide vice-dean role and degree-scoped coordinator assignments.
5. Clerk roles remain `CLERK_ADMIN` and `CLERK_PLAIN`.
6. Teacher advisor, co-advisor, tutor, tribunal president, and tribunal vocal remain contextual thesis/committee roles, not authentication roles.

## 2. Selected decisions

These decisions are confirmed and drive the implementation. <mark class="revision">The plan was approved and the implementation is complete as recorded below.</mark>

| Topic | Working decision |
|---|---|
| Internal vs external ID | Keep the internal UUID as the database key. Add a separate external corporate `login_id` for authentication. |
| Login | Sign in with `login_id` + password. Corporate email is not the login key; it is used for activation, reset, and notifications. |
| Email uniqueness | Keep corporate email unique. Changing it does not change `login_id`. |
| Name | Store `first_name` and `last_name`; keep `display_name` as a derived compatibility field for existing screens/audit projections. |
| ID-card number | Store an optional informative string. Do not use it as a login factor, authorization claim, or unique identity key. |
| Registrar user ID | Unique student-only field on `student`; projected into a linked student account. It is not used by faculty or staff. |
| Scoped roles | Only `DEGREE_COORDINATOR` requires one or more active degree scopes. `VICEDEAN` is school-wide and global. `SUPERUSER`, clerk roles, `TEACHER`, and `STUDENT` are also global. |
| Vice-dean scope | Confirmed school-wide: no degree scope. |
| Profile storage | **Selected: Option B, shared `Person`.** `person` is canonical for name, surname, email, and optional ID card; `auth_user` stores credentials/login ID and links to it. |
| Existing accounts | Backfill `login_id` from the normalized email local part, with a deterministic collision suffix. Phase 0 has synthetic data only. Production identifiers must come from corporate/registrar data. |
| API compatibility | This is a pre-Phase-1 breaking account-contract change. Update the OpenAPI client and all callers together; do not preserve email login indefinitely. |

### 2.1 Selected design: shared Person

**Option B is selected.** A single `person` row owns the common identity fields. Accounts, student profiles, teacher profiles, and external-person profiles link to it. This avoids maintaining four copies of name, email, and ID-card data and gives staff accounts a natural person record.

Why this option:

- Phase 0 contains only synthetic data, so the merge migration is still cheap.
- Identity is foundational for OIDC, registrar onboarding, and every later people-facing workflow.
- A person can be accountless during onboarding and gain an account later without copying data.
- External people and staff use the same identity model.
- It avoids a second migration once real registrar data exists.

The trade-off is a larger migration and projection code now. That cost is accepted before Phase 1 domain work.

### 2.2 Implementation status

<div class="revision">

| Work package | Status | Evidence |
|---|---|---|
| WP-A1 schema and migration | Implemented | `0007_person_identity_scopes` creates `person`, account/profile links, scoped assignments, backfills legacy data, derives login IDs, and keeps a downgrade path. A populated `0006` migration test covers merge and collision behavior. |
| WP-A2 authentication and account service | Implemented | Login, rate limiting, projections, bootstrap, admin invite, and seed use the corporate `login_id`; the generated client and login screen match. |
| WP-A3 scoped roles | Implemented | Role replacement uses `{role, degree_ids}` grants; only `DEGREE_COORDINATOR` accepts active degree scopes; `VICEDEAN` is global; actor projections carry scopes and expose `has_scoped_role`. |
| WP-A4 people and account linking | Implemented | Profiles share one `person`; account creation attaches an existing person by email; external persons remain accountless; ID-card numbers are optional and non-unique; registrar values are student-only. |
| WP-A5 API, frontend, and docs | Implemented | OpenAPI/client regenerated; login and admin forms updated; coordinator degree selectors and scope tags added; active docs updated. |
| WP-A6 verification | <mark class="revision">Locally and remotely verified</mark> | <mark class="revision">`make check` passes with 91 backend and 31 frontend tests; fresh-stack foundation E2E and delivery/restore smoke pass; populated migration/backfill test passes; remote CI run [`40785251493`](https://github.com/sebasvila/tfemngr/actions/runs/40785251493) passed Backend, Frontend, Secret scan, and Containers.</mark> |

</div>

## 3. Target data model

### 3.1 Person and account fields

Create `person`:

| Column | Type | Rule |
|---|---|---|
| `id` | UUIDv7 text | Internal person ID. |
| `first_name` | string | Required. |
| `last_name` | string | Required. |
| `email` | string, nullable | Unique when present; required for account-bearing persons, students, and teachers; optional for external-only people. |
| `id_card_number` | string, nullable | Optional informative value; no uniqueness and no authentication/authorization semantics. |
| `version` | integer | Optimistic concurrency for common identity edits. |
| `created_at`, `updated_at` | UTC timestamps | Standard metadata. |

Add to `auth_user`:

| Column | Type | Rule |
|---|---|---|
| `person_id` | string, unique, required | One-to-one link to `person`; one account per person. |
| `login_id` | string, unique | External corporate `UserId`; normalized lookup; immutable in normal operation. |

Remove the transitionally duplicated `auth_user.email` and `auth_user.display_name` after backfill. `display_name` becomes a derived projection from the person's names. Existing locale, status, password, MFA, lockout, and version fields remain on `auth_user`.

Links:

- `student.person_id` unique, required; `teacher.person_id` unique, required; `external_person.person_id` unique, required.
- A person may be accountless and may have the relevant student/teacher/external profile.
- `student.registrar_user_id` is unique and required for students; it is not stored on `person` or `auth_user`.

Indexes/constraints:

- unique `person.email` where not null;
- unique `auth_user.login_id`;
- unique `auth_user.person_id`;
- unique profile `person_id` links;
- unique `student.registrar_user_id`;
- no uniqueness constraint on `person.id_card_number`;
- do not use `id_card_number` in authentication or authorization.

### 3.2 Role scopes

Keep `auth_role_assignment` with one row per `(user_id, role)`. Add:

```text
auth_role_assignment_scope
  assignment_id  FK -> auth_role_assignment.id, cascade
  degree_id      FK -> degree.id, restrict
  unique(assignment_id, degree_id)
  index(degree_id)
```

A scoped role has one or more scope rows. Only `DEGREE_COORDINATOR` is scoped; `VICEDEAN` is school-wide and global. A global role has no scope rows. Migration must report or reject any existing coordinator assignment without a degree scope; there should be no production data.

### 3.3 Student profile

Rename the student-facing registrar column:

```text
student.registrar_reference -> student.registrar_user_id
```

Keep it unique and non-null in the student profile. The profile stores `person_id`, degree, registrar user ID, status, and version. Common name/email/ID-card values are read from `person`; student profile edits that change common fields update the linked person and profile version in one transaction.

## 4. Work packages

### WP-A1 — Schema and migration

- Add migration `0007_person_identity_scopes` after `0006_outbox_request_id`.
- Use Alembic batch operations for SQLite table/column changes.
- Create `person` and `auth_role_assignment_scope`.
- Add `auth_user.person_id` and `auth_user.login_id`.
- Add `person_id` to `student`, `teacher`, and `external_person`.
- Backfill:
  - create one `person` per distinct normalized email across existing accounts, students, teachers, and external persons;
  - merge an account and profile that share an email into the same person;
  - prefer the profile's name/ID-card/registrar data where present, otherwise split `display_name`;
  - backfill `login_id` from the normalized email local part, adding `-2`, `-3`, ... on collision;
  - rename `student.registrar_reference` to `student.registrar_user_id`;
  - leave conflicting email duplicates unresolved and fail with a report rather than silently merging different people.
- Drop the duplicated email/display-name/name/ID-card columns from `auth_user`, `student`, `teacher`, and `external_person` only after backfill and test coverage; keep `display_name` as a derived projection.
- Add `RoleAssignmentScope` for existing coordinator assignments; fail/report if a coordinator has no degree scope.
- Add migration tests for empty upgrade, populated merge/backfill, collision handling, duplicate-email conflicts, and downgrade-to-base where safe.
- Do not edit migrations `0001`–`0006`.

### WP-A2 — Authentication and account service

- Change login lookup from email to normalized `login_id`.
- Update `LoginRequest`, `LoginPage`, error copy, rate-limiter keys, and audit context.
- Change account creation to create/update a `Person` plus the linked `User` in one transaction; staff accounts get a person too.
- Add `login_id`, `person_id`, `first_name`, `last_name`, `email`, `id_card_number`, and student `registrar_user_id` to account read projections and create/update schemas as appropriate.
- Update bootstrap CLI to require the corporate user ID and name/surname; create the bootstrapping person.
- Update admin invite/update flows and validation:
  - unique login ID;
  - unique person email;
  - student-only registrar ID;
  - optional, non-unique ID-card number without authorization semantics.
- Update `UserRead` and the generated OpenAPI/client contracts.
- Update `README`, demo script, E2E bootstrap, and test credentials.

### WP-A3 — Scoped role assignments

- Add scope-aware actor projection: roles plus `scopes_by_role`.
- Extend role-management API from `roles: [Role]` to grants of `{role, degree_ids}`.
- Validate active degree scopes and global/scoped role rules: only `DEGREE_COORDINATOR` accepts scopes; `VICEDEAN` is global.
- Add `RoleAssignmentScope` repository operations and cascade behavior.
- Update `RoleOption` with `requires_scope`.
- Add policy helpers such as `has_scoped_role(actor, role, degree_id)`.
- Update admin UI with degree multi-selects for `DEGREE_COORDINATOR` only.
- Update i18n copy in Catalan and English.
- Extend authorization matrix tests for:
  - coordinator role grants;
  - missing/empty coordinator scope rejection;
  - scope on a global role (including `VICEDEAN`) rejection;
  - cross-degree permission denial;
  - multiple scopes for the coordinator role.

### WP-A4 — People and account linking

- Replace the duplicated name/email/ID-card fields in student, teacher, and external-person models with `person_id` joins.
- Rename student `registrar_reference` to `registrar_user_id` in model, schemas, service, seed, UI, and tests.
- Make the student ID-card number optional and non-unique, matching the person/account rule.
- Link accounts and profiles through `person_id`; account activation for a student/teacher attaches a `User` to the existing person.
- Require account/profile consistency when linking:
  - email match;
  - ID-card match where both are present;
  - student registrar ID match.
- Preserve pre-account profiles as `Person` + profile without an account.
- Keep external persons accountless.
- Add audit events for person identity, profile, account, and scope changes.

### WP-A5 — API, frontend, and documentation

- Update login UI label and autocomplete to the corporate user ID.
- Add account fields to admin create/edit screens.
- Add degree scope UI and display scopes in account lists.
- Update student/teacher forms and linked-account indicators.
- Regenerate `docs/openapi.json` and `frontend/src/api/schema.d.ts`.
- Update:
  - `docs/architecture.md`;
  - `docs/guides/database-conventions.md`;
  - `docs/guides/api-conventions.md`;
  - `docs/operations/runbook.md` bootstrap examples;
  - `docs/operations/demo-script.md` and E2E credentials;
  - `README.md`.
- Add a short migration note in the Phase 1 handoff.

### WP-A6 — Verification

- `alembic upgrade head` from empty and from a populated `0006` database.
- Backfill checks for login ID collisions and student registrar data.
- Login by corporate ID; email login rejection; email change without login change.
- Scoped role creation, cross-degree denial, and admin restrictions.
- Account/profile link consistency.
- Full `make check`, OpenAPI/client drift, Compose E2E, delivery smoke, scans, and CI.
- Update the Phase 0 acceptance record only if the amendment is treated as a new foundation acceptance; otherwise record it in the Phase 1 handoff.

## 5. Verification evidence

<div class="revision">

- `make check`: Ruff, Ruff format, mypy, 91 backend tests, ESLint, TypeScript, OpenAPI/client drift, 31 frontend tests, and the production build.
- <mark class="revision">Fresh Compose: `make up` reached readiness at `0012_external_profile_active`; foundation E2E passed with explicit Staff/Teacher profiles; delivery/restore smoke verified schema `0012_external_profile_active` and restored data. The four-profile model, computed baseline roles, and profile lifecycle are covered by the identity, profile-model, and directory test suites.</mark>
- Existing-data migration: an upgrade from a populated `0006` database merged accounts/profiles by email, copied the ID card into `person`, preserved the student registrar user ID, and generated `ada`/`ada-2` login IDs on collision.
- Security checks: coordinator grants without a degree and global-role grants with a degree are rejected; email is rejected as the login identifier; student ID cards are optional and reusable.

</div>

## 6. Expected affected files

Backend:

- `backend/modules/identity/models.py`
- `backend/modules/identity/schemas.py`
- `backend/modules/identity/repository.py`
- `backend/modules/identity/service.py`
- `backend/modules/identity/bootstrap.py`
- `backend/modules/people/models.py` (add `Person`; update profile links)
- `backend/modules/people/schemas.py`
- `backend/modules/people/service.py`
- `backend/api/v1/auth.py`
- `backend/api/v1/admin.py`
- `backend/api/v1/people.py`
- `backend/cli/bootstrap.py`
- `backend/cli/seed.py`
- `backend/alembic/versions/0007_person_identity_scopes.py`

Frontend and tests:

- `frontend/src/pages/LoginPage.tsx`
- `frontend/src/pages/AdminUsersPage.tsx`
- `frontend/src/pages/foundation/PeoplePage.tsx`
- `frontend/src/pages/foundation/ReferenceDataPage.tsx` if scoped degree selects reuse its API
- `frontend/src/i18n/resources.ts`
- `frontend/src/api/schema.d.ts` (generated)
- tests for identity, authorization, people, E2E, and migration.

## 6. Migration and rollout risks

- **Login ID backfill** can collide when email local parts are duplicated across domains. The migration must use a deterministic suffix and report the mapping.
- **Existing tests and E2E** log in by email today; they must move to login IDs.
- **Scope backfill** is ambiguous for existing coordinator assignments. There should be no production scoped assignments; the migration should fail clearly rather than silently granting or removing scope.
- **Person merge conflicts** arise when an account and multiple profiles share an email or carry different ID-card values. The migration must detect and report conflicts rather than choose silently.
- **Projection joins** mean account and people readers must load the person consistently; avoid N+1 queries and ensure one transaction covers person + profile + account changes.
- **ID-card semantics** are deliberately weak; do not add uniqueness or derive authorization from them.
- **API break:** CLI/UI/client artifacts must be updated in one change set; old email-login clients will receive a validation error.
- **Corporate identity:** a future OIDC adapter should map the corporate subject to `login_id`, not silently create a second account.

## 7. Acceptance criteria

- Every new account has a unique corporate login ID, first/surname, unique email, and the required registrar attribute where applicable.
- Login uses the corporate user ID; email remains the contact/activation address.
- Student registrar IDs are unique and cannot be assigned to faculty/staff.
- `DEGREE_COORDINATOR` grants require valid degree scopes; `VICEDEAN` is school-wide; cross-degree operations are denied for coordinators.
- ID-card numbers are optional and non-unique; they carry no authorization meaning.
- Existing accounts and their person/profile links have a tested merge/backfill.
- Account, person, and profile data remain consistent after migration and normal edits.
- Full local and remote CI pass, with updated OpenAPI/client artifacts and docs.
- Phase 1 domain work starts only after this amendment is accepted.
