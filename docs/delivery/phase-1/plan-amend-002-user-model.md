<div class="revision-legend">

<mark class="revision">New document.</mark> <mark class="revision">MFA update 2026-11-01: migration `0013_mfa_account_requirement` supersedes the global clerk-cohort policy and adds the account-level MFA requirement described in section 7.5.</mark> <mark class="revision">Role-retention update 2026-11-01: migration `0014_discard_disabled_profile_roles` supersedes the retained-role model described below. Disabling a profile now permanently deletes its optional roles and scopes; re-enabling restores only the baseline role, and optional roles must be assigned again. The retained-role sections remain historical evidence.</mark> This implementation amendment for the model recorded in [user-model.orig.md](../../product/source/user-model.orig.md) was approved and implemented on migrations `0011_user_profiles` and `0012_external_profile_active`.

</div>

# Plan amendment 002 — Four-profile user model

**Phase:** 1<br />
**Type:** Plan amendment<br />
**Status:** Approved; implemented  
**Source model:** [user-model.orig.md](../../product/source/user-model.orig.md)  
**Implementation schema head:** <mark class="revision">`0013_mfa_account_requirement`; the later role-cleanup migration is `0014_discard_disabled_profile_roles`.</mark>

**Related documents:** [Architecture](../../architecture.md), [User management model](../../product/history/user-management-model.md), [Security baseline](../../guides/security-baseline.md), [API conventions](../../guides/api-conventions.md), [Database conventions](../../guides/database-conventions.md)

## 1. Purpose

Before the amendment, the identity model and the target model differed structurally:

- the earlier implementation had Teacher, Student, and External profile tables, plus a Staff category inferred from the absence of another profile;
- the target model has four explicit profiles: **Staff, Teacher, Student, and External**;
- the earlier implementation stored baseline roles such as `TEACHER`, `CLERK_PLAIN`, and `STUDENT`;
- the target model derives those baseline roles from active profiles;
- the earlier implementation did not enforce all profile/account invariants;
- the target model allows multiple internal profiles per Person with exactly one shared account;
- the target model uses `PENDING_FIRST_LOGIN`, while the earlier public account state was `PENDING_ACTIVATION`.

This amendment defines the schema, data migration, domain rules, API, frontend, test, and rollout changes needed to apply the target model.

## 2. Target model

```text
Person
├── 0..1 Account
└── 0..* Profiles
    ├── Staff
    ├── Teacher
    ├── Student
    └── External
```

Rules:

- every Person has at least one profile;
- every Person has at most one profile of each type;
- every Staff, Teacher, or Student Person has exactly one account shared by all of their internal profiles;
- an External-only Person has no account;
- External is exclusive and cannot coexist with another profile;
- multiple internal profiles share one login and one account;
- active profiles contribute their workspace and effective roles;
- profiles are never physically deleted; they are `ACTIVE` or `DISABLED`;
- an internal Person may not be left with zero enabled internal profiles; disabling the last one is rejected and the account should be disabled instead;
- an External profile is always `ACTIVE` and cannot be disabled; an External-only Person never has an account.

### 2.1 Profiles and baseline roles

| Profile | Baseline effective role | Workspace |
|---|---|---|
| Staff | `CLERK_PLAIN` | Clerk |
| Teacher | `TEACHER` | Teacher |
| Student | `STUDENT` | Student portal |
| External | none | None; accountless |

Baseline roles are computed, not stored.

### 2.2 Optional roles

| Profile | Optional roles | Constraints |
|---|---|---|
| Staff | `SUPERUSER`, `CLERK_ADMIN` | at most one |
| Teacher | `VICEDEAN`, `DEGREE_COORDINATOR` | at most one; `DEGREE_COORDINATOR` requires active degree scopes |
| Student | none | — |
| External | none | — |

`SUPERUSER` includes all `CLERK_ADMIN` capabilities. `CLERK_ADMIN` includes the plain clerk baseline.

### 2.3 Account states

```text
PENDING_FIRST_LOGIN → ACTIVE
ACTIVE → DISABLED
DISABLED → PENDING_FIRST_LOGIN or ACTIVE
```

- first login sets the password and moves the account to `ACTIVE`;
- a disabled account cannot sign in, complete first login, or perform MFA;
- pending first-login accounts count as enabled accounts but cannot access the application;
- disabling an account preserves profiles and history;
- re-enabling an account does not re-enable disabled profiles and does not restore roles from disabled profiles;
- an account with no enabled internal profile cannot become fully usable.

## 3. Resolved amendment decisions

These decisions resolve the ambiguities in the source model and are part of this amendment:

1. **Profiles are disabled, never deleted.** Re-enabling is an audited action.
2. **External profiles are always active.** They cannot be disabled or archived through the profile lifecycle. The zero-enabled-profile rule applies to internal profiles. An External-only Person never has an account.
3. **Email is mandatory and globally unique for every Person.** Internal people use their corporate address; External people use their external contact address in the same field. There is no separate external email column.
4. **Employee IDs are optional and unique within their profile type.** Staff and Teacher employee IDs are independent of each other.
5. **A new optional role requires an active corresponding profile.** Existing optional role rows are retained when the profile is disabled but are excluded from effective access. Re-enabling the profile requires an explicit review of those retained roles before they become effective again.
6. **Baseline roles are never stored.** `TEACHER`, `CLERK_PLAIN`, and `STUDENT` are computed effective roles.
7. **One account per Person.** No multiple-account-per-person model is introduced.
8. **External is exclusive and is not converted to internal.** If an External Person later needs internal access, create a new internal Person and account; do not merge the two Persons.
9. **Role assignments are profile-scoped.** Store the profile kind on each optional role assignment for validation and audit.
10. **`PENDING_ACTIVATION` is renamed to `PENDING_FIRST_LOGIN`** across the database, API, generated client, frontend, and tests.

## 4. Current implementation gap

| Area | Current implementation | Target |
|---|---|---|
| Staff profile | No `staff` table; Staff inferred when an account has no Teacher/Student/External profile | Explicit Staff profile |
| Profile cardinality | Teacher/Student/External exist; profileless Persons and profileless accounts can exist | At least one profile; at most one of each type |
| Account creation | Automatic for some flows; legacy account-only records remain | One account for every internal Person, created atomically with the first internal profile |
| Role storage | Baseline `TEACHER`, `CLERK_PLAIN`, and `STUDENT` are stored | Baseline roles computed |
| Role/profile validation | Partial; mostly relationship-based | Full profile/role matrix in the service |
| Profile status | Teacher/Student/External have status; no Staff profile | All profiles have status |
| Multiple profiles | Schema permits some combinations, but API/UI assumes one relationship | Supported throughout |
| Effective roles | Stored assignment set | Active profile baselines plus active optional roles |
| Directory | One relationship badge; Staff inferred by absence of another profile | One row per Person with one or more profile badges |
| MFA | Role-based | Effective profile/role based |
| Account state | `PENDING_ACTIVATION` | `PENDING_FIRST_LOGIN` |
| Legacy account admin | `/admin/users` can create accounts and assign baseline roles | Person/profile-oriented commands only; no account-only creation |

## 5. Database changes

Create migration `0011_user_profiles` after `0010_teacher_role_name`, followed by `0012_external_profile_active`.

### 5.1 New Staff profile

Add a `staff` table:

```text
staff
- id                         UUID string, primary key
- person_id                  unique, FK person, not null
- position                   nullable
- organisational_unit        nullable
- employee_id                nullable
- status                     ACTIVE / DISABLED, not null
- version                    optimistic-lock version
- created_at
- updated_at
```

`person_id` is unique. `employee_id` is unique within Staff profiles when present. Add `staff` to the `Person` ORM relationship set and to the directory eager-loading queries.

### 5.2 Existing profile fields

- Add `teacher.department` (nullable).
- Add `teacher.employee_id` (nullable, unique within Teacher profiles when present).
- Make `student.registrar_user_id` nullable, preserving global uniqueness when present.
- Make `external_person.organisation` required. The migration must not invent an organisation; a preflight query reports rows with NULL and aborts the migration for manual repair.
- Keep `teacher.status` and `student.status` with `ACTIVE`/`DISABLED`; `external_person.status` is constrained to `ACTIVE` only.
- Keep per-profile `version` columns and optimistic concurrency.
- Make `person.email` non-null after a preflight report for NULL emails.
- Add the Staff and Teacher employee-ID partial unique indexes.
- Add a partial unique index for non-null Student registrar IDs.

### 5.3 Role assignments

The database must allow only these stored optional roles:

```text
SUPERUSER
CLERK_ADMIN
VICEDEAN
DEGREE_COORDINATOR
```

`TEACHER`, `CLERK_PLAIN`, and `STUDENT` remain values of the application `Role` enum for effective access, but are not valid `auth_role_assignment` rows.

Add `auth_role_assignment.profile_type`:

- allowed values: `STAFF`, `TEACHER`;
- `SUPERUSER` and `CLERK_ADMIN` require `STAFF`;
- `VICEDEAN` and `DEGREE_COORDINATOR` require `TEACHER`;
- profile existence and active status are checked in the domain service;
- a Staff+Teacher Person may have one staff optional role and one teacher optional role.

The role uniqueness constraint should include `profile_type` for clarity, while `(user_id, profile_type, role)` still prevents duplicate grants.

The database check constraint on `auth_role_assignment.role` is changed to the four optional roles only.

### 5.4 Account status rename

Rename the stored and public account status:

```text
PENDING_ACTIVATION → PENDING_FIRST_LOGIN
```

Update:

- the `UserStatus` enum;
- the `auth_user.status` check constraint and server default;
- migration data;
- API request/response models;
- generated OpenAPI client;
- frontend labels and state rendering;
- test fixtures and CLI output.

`PENDING_FIRST_LOGIN` is the only initial state for a new internal Person.

### 5.5 Invariants

Application-level validation must enforce:

- every Person has at least one profile;
- at most one profile of each type;
- External cannot coexist with any other profile;
- every Staff/Teacher/Student Person has exactly one account;
- every account belongs to exactly one Person;
- no account exists for an External-only Person;
- no profileless account exists;
- no role exists without its corresponding profile;
- no new role assignment exists on a disabled profile;
- no internal Person is left with zero enabled internal profiles;
- no External profile is disabled or associated with an account;
- roles are evaluated against effective profiles, not cached assignment state.

Cross-table profile-combination rules are enforced by the domain service and migration preflight, not only by API validation.

## 6. Data migration and backfill

The migration runs in this order:

1. add nullable columns and the `staff` table;
2. preflight email, external organisation, duplicate-profile, and external-account conflicts;
3. create missing profiles from legacy role assignments;
4. create missing accounts for internal profiles;
5. remove baseline role assignments;
6. stamp `profile_type` on retained optional role assignments;
7. validate role/profile combinations;
8. apply non-null, check, and uniqueness constraints;
9. rename account status values.

### 6.1 Infer missing profiles

For each account:

| Existing state | Backfill action |
|---|---|
| Has a Teacher profile | Keep it |
| Has a Student profile | Keep it |
| Has `SUPERUSER`, `CLERK_ADMIN`, or `CLERK_PLAIN` | Create a Staff profile if absent |
| Has `TEACHER`, `VICEDEAN`, or `DEGREE_COORDINATOR` and no Teacher profile | Create a Teacher profile with `full_time = true` and `status = ACTIVE` |
| Has `STUDENT` and no Student profile | Abort with a report; a degree cannot be inferred safely |
| Has no profile and no role | Abort with a report; require explicit classification |
| Has an External profile and an account | Abort; report the conflicting Person |
| Has multiple profiles of one type | Abort; report the conflicting Person |

Existing Teacher/Student/External statuses are preserved. A new Staff profile starts `ACTIVE`.

### 6.2 Create missing internal accounts

For every Person with a Staff, Teacher, or Student profile and no account, create one account in `PENDING_FIRST_LOGIN` state, with a unique login derived from the mandatory email. Do not create an account for a Person whose only profile is External.

If an internal profile has no email, abort with a report.

### 6.3 Retire baseline role rows

After profiles exist:

- delete `CLERK_PLAIN` rows;
- delete `TEACHER` rows;
- delete `STUDENT` rows;
- delete any role row that has no corresponding profile;
- delete any optional role outside the allowed four-role set.

Effective access after migration must be:

```text
Staff active       → CLERK_PLAIN + stored Staff optional role
Teacher active     → TEACHER + stored Teacher optional role
Student active     → STUDENT + stored Student optional role
External only      → no account, no role
```

### 6.4 Retained optional roles

- Keep `SUPERUSER` or `CLERK_ADMIN` only on the Staff profile.
- Keep `VICEDEAN` or `DEGREE_COORDINATOR` only on the Teacher profile.
- If both roles exist in one profile, abort unless an explicit administrative resolution is recorded.
- Retain a role on a disabled profile, but exclude it from effective access.
- `DEGREE_COORDINATOR` requires at least one active degree scope; abort if missing.
- Do not silently convert a role to a different role.

### 6.5 Existing local/E2E data

Expected repairs:

| Account | Required result |
|---|---|
| `admin` | Staff profile + `SUPERUSER` |
| `clerk.e2e` | Staff profile + `CLERK_ADMIN` |
| `teacher.e2e` | Teacher profile; no stored `TEACHER` |
| `teacher.person.e2e` | Teacher profile; no stored `TEACHER` |
| seed teachers | Teacher profiles; no stored `TEACHER` |
| seed students | Student profiles; no stored `STUDENT` |
| external persons | External profile, no account |

The E2E setup should be changed to create one profile-backed teacher account rather than separate account-only and profile-only people.

## 7. Domain and authorization changes

### 7.1 Effective role resolver

Add profile-aware queries and a resolver:

```text
active_profiles(user_id) -> {STAFF?, TEACHER?, STUDENT?, EXTERNAL?}
effective_roles(active_profiles, stored_optional_roles) -> set[Role]
effective_scopes(active_profiles, stored_optional_scopes) -> mapping
```

Use effective roles and scopes for:

- permissions;
- workspace access;
- route guards;
- MFA policy;
- session state;
- directory projections;
- active-superuser calculations.

Use stored roles only for administrative review, retry-on-re-enable validation, and audit.

### 7.2 Repository changes

- `roles_for_user` / `roles_for_users` become effective-role queries.
- Add explicit stored-role queries for admin review and retained-role validation.
- Add `stored_role_grants_for_user` and `stored_scopes_for_user` for the profile editor.
- `scopes_for_user` / `scopes_for_users` return effective scopes only.
- `active_superuser_count` must join the Staff profile and require `staff.status = ACTIVE`; a retained `SUPERUSER` on a disabled profile must not count.
- `user_ids_with_roles` used by MFA policy must use effective roles, not retained rows.
- `can_manage_user` must consider effective roles plus retained sensitive roles to avoid a clerk administrator managing a dormant superuser.

### 7.3 Authentication and sessions

- The authenticated actor's roles are effective roles.
- Recompute effective roles after profile creation, profile status change, optional-role changes, and account re-enable.
- Revoke sessions when a profile status change or role change alters effective access.
- Account state `PENDING_FIRST_LOGIN` blocks application access until password setup is complete.
- A disabled account blocks sign-in, first login, and MFA regardless of profile state.

### 7.4 Permissions

Keep the existing permission matrix semantics but make them profile-aware:

- Staff baseline: clerk workspace and read access;
- Teacher baseline: teacher workspace;
- Student baseline: student portal;
- optional roles add the existing capabilities.

`SUPERUSER` remains all-powerful. `CLERK_ADMIN` remains non-superuser account administration. `VICEDEAN` and `DEGREE_COORDINATOR` retain their current capabilities.

### 7.5 MFA

<mark class="revision">The global clerk-cohort policy is superseded by the per-account policy in `0013_mfa_account_requirement`.</mark>

Compute MFA eligibility from effective roles and profiles:

- <mark class="revision">`SUPERUSER` and `CLERK_ADMIN` are always required;</mark>
- <mark class="revision">Staff without `CLERK_ADMIN` and Teacher accounts, including `VICEDEAN` and `DEGREE_COORDINATOR`, are optional and default to not required;</mark>
- <mark class="revision">a superuser controls the requirement per account;</mark>
- <mark class="revision">student-only accounts are outside MFA and show no MFA reference in their account UI;</mark>
- <mark class="revision">Staff/Teacher+Student accounts follow the Staff/Teacher rule;</mark>
- disabled profiles contribute no roles;
- disabled accounts cannot complete MFA or first login.

<mark class="revision">An account that becomes student-only loses MFA; an existing enrolment on an optional account is preserved when eligibility remains.</mark>

### 7.6 Profile and role commands

Profile creation:

- create one account atomically with the first internal profile;
- reuse the existing account when adding another internal profile;
- preserve one login ID;
- reject External combined with any other profile;
- reject conversion of an External-only Person; create a new Person instead.

Profile status:

- `disable`: requires optimistic version; rejects disabling the last enabled internal profile; retains profile and roles; revokes sessions; audits before/after effective access;
- `enable`: requires optimistic version and explicit review of retained roles; audits the action.

Role assignment:

- accept only optional roles;
- reject baseline roles;
- require an active corresponding profile for new assignments;
- require `profile_type` to match;
- enforce Staff at-most-one and Teacher at-most-one;
- require active degree scopes for `DEGREE_COORDINATOR`;
- allow removing retained roles while the profile is disabled;
- retain optional rows when disabling a profile, but exclude them from effective access.

## 8. API changes

### 8.1 Person directory read model

Replace the single `relationship` projection with a profile collection:

```text
DirectoryPersonRead
- identity fields
- profiles: list[DirectoryProfileRead]
- account: DirectoryAccountRead | null
- effective_roles
```

Each profile projection carries its own status, details, and version. The account projection carries effective roles, stored role grants, MFA state, state, and version.

`GET /api/v1/admin/people` filters by any profile type and profile status, not by inferred relationship.

### 8.2 Person commands

Keep the person resource and add profile resources:

```text
POST /api/v1/admin/people
PATCH /api/v1/admin/people/{person_id}
POST /api/v1/admin/people/{person_id}/profiles
PATCH /api/v1/admin/people/{person_id}/profiles/{profile_kind}
POST /api/v1/admin/people/{person_id}/profiles/{profile_kind}/disable
POST /api/v1/admin/people/{person_id}/profiles/{profile_kind}/enable
PUT  /api/v1/admin/people/{person_id}/roles
POST /api/v1/admin/people/{person_id}/access/disable
POST /api/v1/admin/people/{person_id}/access/enable
POST /api/v1/admin/people/{person_id}/first-login
POST /api/v1/admin/people/{person_id}/temporary-password
```

`POST /people` accepts identity, one or more profiles, optional role grants, and an optional login ID. Email is mandatory. External-only creation rejects login access.

`PUT /people/{id}/roles` accepts profile-scoped optional grants. Baseline roles are rejected. The request includes the account version.

Profile and role mutations include the relevant version and return `409 STALE_VERSION` when stale; the frontend refreshes and closes the stale editor.

### 8.3 Account re-enable

`POST /people/{id}/access/enable` supports the two transitions from the target model:

- `FIRST_LOGIN`: reset credentials and return to `PENDING_FIRST_LOGIN` (current behavior);
- `PRESERVE_PASSWORD`: return to `ACTIVE` if a password exists and all required profiles are enabled.

The default is `FIRST_LOGIN`. Re-enabling never re-enables disabled profiles.

### 8.4 Legacy account administration

`/admin/users` must no longer create profileless accounts or accept baseline roles.

- `GET /admin/users` may remain as a compatibility read view.
- `POST /admin/users` is removed or redirected to person creation with a Staff profile.
- `PUT /admin/users/{id}/roles` is deprecated in favour of the profile-scoped endpoint.
- `GET /admin/roles` returns only assignable optional roles, with their required profile kind.

## 9. Frontend changes

### 9.1 Directory and person detail

- Show one row per Person.
- Show all profile badges, not one inferred relationship.
- Show all effective workspaces.
- Show optional responsibilities grouped by Staff/Teacher profile.
- Show profile status separately from account status.
- Do not infer Staff from an absent profile.
- Do not display baseline roles as editable controls.
- Show a read-only baseline role for each active profile.
- Show an accountless External-only Person without sign-in actions.

Person detail sections:

- Identity;
- Staff profile, when present;
- Teacher profile, when present;
- Student profile, when present;
- External profile, when present;
- Account and effective access;
- Optional responsibilities;
- Security and MFA;
- Activity/audit.

Actions:

- add profile;
- edit profile;
- disable/enable profile;
- add/remove optional roles;
- disable/enable account;
- send first-login email;
- temporary password;
- reset MFA.

### 9.2 Creation flow

Replace the single relationship selector with a profile multi-select and per-profile forms:

- identity fields, including mandatory email;
- one or more internal profiles, or a single External profile;
- Staff fields: position, organisational unit, employee ID;
- Teacher fields: department, full-time, areas, degrees, employee ID;
- Student fields: optional registrar ID, required active degree;
- External fields: required organisation, notes;
- optional role grants grouped by profile.

The account is created automatically for internal profiles. No separate account-creation step is exposed.

### 9.3 Workspace switching

A multi-profile account must show all available workspaces and allow switching. The current single-primary-role home behavior must be extended; the active workspace context remains visible in the shell.

### 9.4 Localization and errors

- Replace `PENDING_ACTIVATION` labels with `PENDING_FIRST_LOGIN`.
- Keep Staff label `PAS` in Catalan and `Staff` in English.
- Keep frontend errors localized; never show raw API details.
- Do not display internal record `version` values.
- On `409 STALE_VERSION`, refresh the affected record and close the stale editor.

## 10. Tests

Add backend tests for:

- Staff profile creation and readback;
- one profile of each type maximum;
- every Person has at least one profile;
- External exclusivity and accountlessness;
- one account per Person;
- multiple internal profiles sharing one account;
- automatic account creation on first internal profile;
- no profileless accounts;
- profile disable/enable and last-enabled-internal-profile guard;
- retained optional roles on disabled profiles;
- explicit retained-role review on re-enable;
- baseline effective roles;
- optional role/profile validation and `profile_type`;
- Staff and Teacher optional-role mutual exclusion;
- degree-scoped coordinator validation;
- MFA behavior for all profile combinations;
- active-superuser count with a disabled Staff profile;
- account status transitions and `PENDING_FIRST_LOGIN`;
- re-enable with first-login and preserve-password modes;
- migration backfill and preflight failures;
- baseline role removal;
- legacy account-only records no longer being created;
- stale-version behavior.

Add frontend tests for:

- multiple profile badges;
- effective workspace display;
- profile status controls;
- role picker restricted to optional roles;
- baseline roles shown read-only;
- multi-profile account actions;
- External-only records;
- `PENDING_FIRST_LOGIN` labels and state;
- stale editor refresh/close behavior.

Update:

- OpenAPI and generated client;
- schema revision assertions;
- Compose E2E;
- seed data;
- `make dev-accounts`;
- architecture, database, API, security, and user-management docs.

## 11. Rollout

1. Add migration `0011_user_profiles` with the Staff table, profile fields, role-table changes, backfill, and status rename; follow with `0012_external_profile_active`.
2. Add profile/effective-role repositories and domain services.
3. Update authentication, sessions, permissions, active-superuser checks, and MFA gating.
4. Replace account/role commands with person/profile commands; deprecate account-only creation.
5. Update the SPA directory, creation flow, profile editors, workspace switching, and i18n.
6. Repair seed and E2E data; remove the `teacher.e2e` inconsistency.
7. Run migration tests, `make check`, Compose foundation E2E, delivery/restore smoke, and CI.

The migration must be tested against the populated local database and a fresh database. No production rollout should proceed until the preflight queries report zero unresolved conflicts and the E2E dataset uses profile-backed accounts only.

## 12. Approved checklist

1. Approve the explicit Staff profile and removal of inferred Staff.
2. Approve the account status rename to `PENDING_FIRST_LOGIN`.
3. Approve `profile_type` on role assignments.
4. Approve External profiles as permanently active and non-disableable.
5. Approve mandatory global Person email and optional per-profile employee IDs.
6. Approve retained-but-ineffective optional roles with review on profile re-enable.
7. Approve the multi-profile UI and workspace switcher.

## 13. Implementation status

Approved and implemented:

- migrations `0011_user_profiles` and `0012_external_profile_active` with explicit Staff, internal profile lifecycle, optional profile-scoped roles, account-state rename, and populated-database backfill;
- effective-role resolution and MFA/authorization integration;
- person create/detail/role/profile APIs with Staff/Teacher/Student/External profile handling;
- directory profile badges, profile status controls, baseline role display, profile creation, Staff fields, and workspace switching;
- seed, development inventory, E2E fixtures, OpenAPI/client, and regression tests;
- `make check` green with 102 backend and 33 frontend tests;
- populated `0010_teacher_role_name` migration to `0012_external_profile_active` verified against the development volume;
- fresh Compose foundation E2E and delivery/restore smoke pass at `0012_external_profile_active`.

The TFE-domain student expiry hook remains connected to the existing `access_expires_at` worker path; the TFE closure date itself is still a later-phase integration point.

<mark class="revision">Current role policy update: `0014_discard_disabled_profile_roles` removes retained optional roles from disabled profiles. The retained-role behavior described in sections 6.4, 7, 10, and 12 is historical and no longer active.</mark>
