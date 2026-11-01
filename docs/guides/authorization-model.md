<div class="revision-legend">

<mark class="revision">New document.</mark> This guide records the authorization model implemented at schema head `0014_discard_disabled_profile_roles`. It has no previous revision.

</div>

# Authorization model

**Status:** Current
**Date:** 2026-11-01
**Scope:** The implemented Phase 0 foundation: profiles, effective roles, permissions, account administration, reference data, people, outbox, and MFA gating.
**Source of truth:** `backend/modules/identity/roles.py` defines the permission matrix and grant ceilings. `backend/modules/identity/repository.py` resolves effective roles and scopes. API and service code enforce the checks.

This document describes **current behaviour**, not the wider capabilities described by the product roadmap or the role descriptions shown in the UI.

## 1. Concepts

| Concept | Current meaning |
|---|---|
| Person | The canonical identity record. A person has at least one profile and may have several. |
| Account | The sign-in identity linked to exactly one internal person. External-only persons have no account. |
| Profile | Staff, Teacher, Student, or External. A person has at most one profile of each kind. |
| Role | An authorization label. `CLERK_PLAIN`, `TEACHER`, and `STUDENT` are effective baseline roles derived from profiles. The other roles are optional stored responsibilities. |
| Permission | A code-defined capability checked by API dependencies and some service commands. |
| Full session | A session that has completed password change and required MFA steps. Administrative endpoints require a full session. |
| Effective role | A role that currently contributes permissions. Optional roles exist only while their profile is active. |

Key invariants:

- Staff, Teacher, and Student profiles share one account.
- External is exclusive, accountless, and permanently `ACTIVE`.
- Internal profiles can be `ACTIVE` or `DISABLED`; a profile is never physically deleted.
- A person must keep at least one active internal profile. The account is disabled instead.
- Disabling a profile removes its baseline role and any optional roles attached to that profile from effective access.
- Disabling an account blocks sign-in independently of profile status.

## 2. From profiles to effective roles

### 2.1 Baseline roles

Baseline roles are computed from active profiles and are never stored as role assignments.

| Active profile | Baseline role |
|---|---|
| Staff | `CLERK_PLAIN` |
| Teacher | `TEACHER` |
| Student | `STUDENT` |
| External | None; External has no account |

`CLERK_PLAIN`, `TEACHER`, and `STUDENT` cannot be assigned through the role APIs. Attempting to store one returns `403 ROLE_NOT_ASSIGNABLE`.

### 2.2 Optional roles

Optional roles are stored as profile-scoped assignments:

| Optional role | Required active profile | Scopes | Who may grant it |
|---|---|---|---|
| `SUPERUSER` | Staff | Global only | Superuser |
| `CLERK_ADMIN` | Staff | Global only | Superuser |
| `VICEDEAN` | Teacher | Global only | Superuser, clerk administrator |
| `DEGREE_COORDINATOR` | Teacher | One or more active degree scopes | Superuser, clerk administrator |

A profile may hold at most one optional Staff role and at most one optional Teacher role. A person with Staff and Teacher profiles may therefore hold one optional role from each group.

<mark class="revision">Disabling a profile deletes its optional role assignments and degree scopes. Re-enabling the profile restores only its baseline role; optional responsibilities must be assigned again.</mark>

`DEGREE_COORDINATOR` requires every scope to reference an active degree. All other roles reject degree scopes. Scope assignments are validated and projected to the session as `role_grants`; they are not yet used to filter data queries.

### 2.3 Resolution

Effective roles are the union of:

```text
baseline roles from active profiles
+ stored optional roles whose required profile is active
```

Permissions are then the union of the permission sets of those effective roles:

```text
effective_roles = baseline(active profiles) ∪ active optional assignments
permissions     = ⋃ ROLE_PERMISSIONS[role] for role in effective_roles
```

There are no deny rules. An account with multiple profiles receives the union of all active profile baselines and all active optional roles.

Examples:

| Person has | Effective roles | Effective permission result |
|---|---|---|
| Active Staff | `CLERK_PLAIN` | Foundation read access |
| Active Staff + `CLERK_ADMIN` | `CLERK_PLAIN`, `CLERK_ADMIN` | Clerk administration |
| Active Teacher | `TEACHER` | No foundation/API permissions in this phase |
| Active Teacher + `VICEDEAN` | `TEACHER`, `VICEDEAN` | No additional permission bits in this phase |
| Active Teacher + `DEGREE_COORDINATOR` | `TEACHER`, `DEGREE_COORDINATOR` | No additional permission bits in this phase; degree scopes are stored but not enforced |
| Active Student only | `STUDENT` | No foundation/API permissions and no MFA |
| Active Staff + Student | `CLERK_PLAIN`, `STUDENT` | Foundation read access; Student adds no permission bits |
| External only | None | No account and no sign-in |

## 3. Permission matrix

The matrix below is exhaustive for the current `Permission` enum.

| Permission | Superuser | Clerk admin | Clerk | Vice-dean | Teacher | Coordinator | Student |
|---|---:|---:|---:|---:|---:|---:|---:|
| `USERS_READ` | yes | yes | no | no | no | no | no |
| `USERS_MANAGE` | yes | yes | no | no | no | no | no |
| `ROLES_MANAGE` | yes | yes | no | no | no | no | no |
| `FOUNDATION_SETTINGS_READ` | yes | yes | yes | no | no | no | no |
| `FOUNDATION_SETTINGS_WRITE` | yes | no | no | no | no | no | no |
| `AUDIT_READ` | yes | yes | no | no | no | no | no |
| `REFERENCE_READ` | yes | yes | yes | no | no | no | no |
| `REFERENCE_WRITE` | yes | yes | no | no | no | no | no |
| `PEOPLE_READ` | yes | yes | yes | no | no | no | no |
| `PEOPLE_WRITE` | yes | yes | no | no | no | no | no |
| `OUTBOX_READ` | yes | yes | no | no | no | no | no |
| `OUTBOX_MANAGE` | yes | yes | no | no | no | no | no |
| `MFA_POLICY_MANAGE` | yes | no | no | no | no | no | no |

`SUPERUSER` receives every permission because its role permission set is all permissions. `CLERK_ADMIN` does not receive `FOUNDATION_SETTINGS_WRITE` or `MFA_POLICY_MANAGE`.

The Vice-dean, Teacher, Coordinator, and Student roles currently have empty permission sets. Their UI role descriptions describe intended product responsibilities, not permissions granted by the current API.

## 4. Permission-to-data mapping

### 4.1 Foundation reference data

All reference-data endpoints under:

- `/api/v1/academic-years`
- `/api/v1/terms`
- `/api/v1/degrees`
- `/api/v1/knowledge-areas`
- `/api/v1/defence-calls`

use `REFERENCE_READ` for list/read operations and `REFERENCE_WRITE` for create/update operations. This includes `/api/v1/terms/{term_id}/calls`.

`REFERENCE_READ` exposes the full reference-data set; there is no per-degree or per-department filtering.

### 4.2 People and directory data

| Surface | Permission | Notes |
|---|---|---|
| `GET /api/v1/admin/people` | `PEOPLE_READ` | Person-centric directory, including account state, effective roles, and profile metadata. |
| `GET /api/v1/admin/people/{person_id}` | `PEOPLE_READ` | One directory person. |
| `POST /api/v1/admin/people` | `PEOPLE_WRITE` | Internal person creation additionally requires `USERS_MANAGE` because it creates an account. External-only creation does not. |
| `PATCH /api/v1/admin/people/{person_id}` | `PEOPLE_WRITE` | Common identity change; target-account guard applies. |
| `POST /api/v1/admin/people/{person_id}/profiles` | `PEOPLE_WRITE` | Internal profile creation additionally requires `USERS_MANAGE`; target-account guard applies. |
| `PATCH /api/v1/admin/people/{person_id}/profiles/STAFF` | `USERS_MANAGE` | Staff employment fields; target-account guard applies. |
| Profile enable/disable | `USERS_MANAGE` | Target-account guard applies; External cannot be disabled; the last active internal profile cannot be disabled. |
| `PUT /api/v1/admin/people/{person_id}/roles` | `ROLES_MANAGE` | Target-account guard applies; grants are also limited by the actor's grantable-role ceiling. |
| `PUT /api/v1/admin/people/{person_id}/mfa-requirement` | `MFA_POLICY_MANAGE` | Superuser only; student-only accounts are outside MFA. |
| Account access enable/disable | `USERS_MANAGE` | Target-account guard applies; disabling requires a reason. |
| First-login resend | `USERS_MANAGE` | Target-account guard applies. |
| Temporary password | `USERS_MANAGE` + superuser service guard | The route permission is not sufficient by itself; the service rejects non-superusers. |

The compatibility people endpoints `/api/v1/teachers`, `/api/v1/students`, and `/api/v1/external-persons` use `PEOPLE_READ` for reads and `PEOPLE_WRITE` for creates/updates. They return the full collection or the requested record; no row-level ownership filter is applied.

External-person projections deliberately contain no account field and cannot create or link an account.

### 4.3 Account administration

| Surface | Permission |
|---|---|
| `GET /api/v1/admin/users` | `USERS_READ` |
| `GET /api/v1/admin/users/{user_id}` | `USERS_READ` |
| `GET /api/v1/admin/roles` | `USERS_READ`; returns the optional-role catalogue with the actor's `grantable` flags |
| `POST /api/v1/admin/users` | `USERS_MANAGE` |
| `PATCH /api/v1/admin/users/{user_id}` | `USERS_MANAGE` |
| `PUT /api/v1/admin/users/{user_id}/roles` | `ROLES_MANAGE` |
| Activation and password-reset token issue | `USERS_MANAGE` |
| `POST /api/v1/admin/users/{user_id}/reset-mfa` | `MFA_POLICY_MANAGE` (superuser only) |

The legacy account endpoints remain available alongside the person-centric directory. They operate on the same account records and effective roles.

### 4.4 Outbox, settings, audit, and technical surfaces

| Surface | Permission or guard |
|---|---|
| `GET /api/v1/admin/outbox/events` | `OUTBOX_READ` |
| `GET /api/v1/admin/outbox/events/{event_id}` | `OUTBOX_READ` |
| `POST /api/v1/admin/outbox/test-email` | `OUTBOX_MANAGE` |
| `POST /api/v1/admin/outbox/events/{event_id}/retry` | `OUTBOX_MANAGE` |
| Foundation-settings read/write | Permissions exist in the matrix, but no current public API route uses them. |
| Audit read | The permission exists in the matrix, but no current public audit route uses it. Audit writes occur inside domain transactions. |
| `GET /api/v1/system/info` | Fully authenticated superuser |
| `/api/docs` and `/api/openapi.json` | Fully authenticated superuser |

## 5. Account-management safeguards

### 5.1 Target-account guard

`can_manage_user` combines effective and stored roles:

- A superuser can manage any account.
- A clerk administrator can manage ordinary accounts, but not an account that has, or retains, `SUPERUSER` or `CLERK_ADMIN`.
- A plain clerk cannot manage accounts.
- Reads are not blocked by this guard: a clerk administrator with `USERS_READ` or `PEOPLE_READ` can still read a sensitive account projection, but cannot mutate it.

The guard is applied by account update, role, token, and MFA-reset operations, and by directory identity, profile, role, and access commands.

### 5.2 Grant ceiling

`grantable_roles` is separate from `can_manage_user`:

- A superuser may grant any optional role.
- A clerk administrator may grant only `VICEDEAN` and `DEGREE_COORDINATOR`.
- A clerk administrator cannot grant `SUPERUSER` or `CLERK_ADMIN`, including to an ordinary account.
- Baseline roles cannot be granted by anyone.

Role replacement also enforces:

- every granted optional role requires its target profile to exist and be `ACTIVE`;
- at most one optional role per profile group;
- `DEGREE_COORDINATOR` needs at least one active degree;
- global roles reject degree scopes.

### 5.3 Last-superuser protection

The last active superuser cannot:

- lose the `SUPERUSER` role;
- have their account disabled;
- have their Staff profile disabled.

The active-superuser count requires an active account, an active Staff profile, and a stored `SUPERUSER` assignment. A superuser role on a disabled Staff profile is discarded with the profile.

### 5.4 Superuser-only commands beyond the matrix

Some operations have a service-level superuser check in addition to an ordinary permission:

- `MFA_POLICY_MANAGE` already restricts per-account MFA requirement changes and MFA resets to the superuser.
- Temporary-password generation is superuser-only even though its route uses `USERS_MANAGE`.

<mark class="revision">The host-only break-glass MFA recovery command is outside the HTTP permission matrix. It is limited to the sole active superuser, requires host/container access and explicit confirmation, and is documented separately in the [MFA break-glass recovery runbook](../operations/mfa-recovery-break-glass.md).</mark>

## 6. MFA gate

MFA is an access gate, not a permission source.

| Account roles or profiles | MFA policy |
|---|---|
| `SUPERUSER` or `CLERK_ADMIN` effective | Mandatory |
| Staff without a Staff admin role; Teacher, including Vice-dean and Coordinator | Optional per account, default off; controlled by a superuser |
| Student only | Outside MFA; no MFA UI or MFA reference |
| Staff/Teacher plus Student | Follows the Staff/Teacher rule |
| External only | No account, so no MFA |

A full session requires the password change and required MFA steps to be complete. A limited session can use authentication/self-service endpoints but cannot call permission-protected APIs.

If a profile change leaves no active Staff or Teacher role, the account becomes student-only or roleless; its MFA enrolment and requirement are cleared, and the MFA UI is no longer applicable.

## 7. Current limitations

The following are current implementation boundaries, not future policy:

- **No row-level data scoping.** `PEOPLE_READ` and `REFERENCE_READ` expose the full corresponding dataset. There is no filtering by degree, department, organisational unit, owned thesis, or teaching assignment.
- **Degree scopes are not enforced for data access.** `DEGREE_COORDINATOR` scopes are stored, validated, and projected, but no current endpoint uses them in a query or policy check. `VICEDEAN`, `TEACHER`, and `DEGREE_COORDINATOR` currently have no foundation permissions.
- **Student and Teacher workspaces have no foundation API access in this phase.** They can authenticate and use self-service endpoints; the foundation/admin routes reject them with `403`.
- **Some permission flags have no current route.** `FOUNDATION_SETTINGS_READ`, `FOUNDATION_SETTINGS_WRITE`, and `AUDIT_READ` are part of the code-defined matrix but are not exposed by a current public API surface.
- **No row-level authorization framework.** Permission checks and target-account checks are explicit in route dependencies and service commands. There is no generic policy engine or database row-security layer.
- **The SPA is not an authorization boundary.** Navigation and buttons mirror coarse role checks, but the API remains authoritative. Client-side hiding is a usability measure only.

## 8. Evidence and maintenance

The authorization model is exercised by:

- `tests/test_authorization_matrix.py` — HTTP matrix across roles and foundation endpoints;
- `tests/test_identity.py` — account administration, role grants, target guards, MFA, and last-superuser rules;
- `tests/test_profile_model.py` — profile lifecycle, effective roles, discarded profile roles, and profile role constraints;
- <mark class="revision">`tests/test_mfa_recovery.py` — host-only break-glass scope, MFA reset state, session revocation, and audit evidence.</mark>

When changing authorization:

1. Update `Permission` or `ROLE_PERMISSIONS` in `backend/modules/identity/roles.py`.
2. Update the route dependency and any service-level guard.
3. Add or update the authorization tests.
4. Update this guide and the summary in `docs/guides/security-baseline.md`.
5. Regenerate OpenAPI and the SPA client if request/response contracts change.

## 9. Related documents

- [Security baseline](security-baseline.md)
- [API conventions](api-conventions.md)
- [Architecture: authentication and authorization](../architecture.md#113-authentication-and-authorization)
- [Four-profile user-model amendment](../delivery/phase-1/user-model-amendment.md)
- [Phase 1 handoff](../delivery/phase-1/handoff.md)
- [Generated OpenAPI contract](../openapi.json)
