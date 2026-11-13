<div class="revision-legend">

<mark class="revision">New document.</mark> This document records the earlier person-centric user-management model. The current four-profile model supersedes it: migrations `0011_user_profiles` and `0012_external_profile_active` and [Phase 1 user model amendment](../../delivery/phase-1/plan-amend-002-user-model.md) make Staff explicit, make profiles statusful, allow multiple internal profiles per Person, and compute baseline roles instead of storing them.

</div>

<div class="revision-legend">

<mark class="revision">Revision:</mark> This document now describes the earlier implemented model and is retained for history. The current implementation is the four-profile model in `0011_user_profiles` and `0012_external_profile_active`.

</div>

# User management model

**Status:** <mark class="revision">Earlier model, superseded by `0011_user_profiles` and `0012_external_profile_active`</mark>
**Date:** 2026-10-28
**Related documents:** [Architecture](../../architecture.md), [Phase 1 identity amendment](../../delivery/phase-1/plan-amend-001-identity.md), [Frontend style guide](../../guides/frontend-style-guide.md), [Security baseline](../../guides/security-baseline.md)

## 1. Purpose

The previous administration UI exposed the internal identity model as separate top-level objects:

- **People** was a set of profile CRUD screens for teachers, students, and external persons.
- **Accounts and roles** was a separate CRUD screen for login identities and role assignments.

Administrators therefore had to understand `Person`, `User`, teacher/student profiles, role assignments, email matching, and account linkage. The implemented directory keeps that internal separation but presents one person-centric administration model.

This proposal keeps the internal separation, which is necessary for accountless external persons and independent academic records, but presents one person-centric administration model.

## 2. Decisions

### 2.1 One person, one administrative record

The primary administrative object is the **person**, not the account and not the profile.

A person may have:

- one optional account (sign-in identity);
- zero or more academic relationships: teacher, student, external person;
- one or more access roles/responsibilities attached to the account.

External persons are the only people who never have an account.

External persons use the same global `Person` model as everyone else. No separate TFE-scoped identity or external-to-internal conversion workflow is introduced. They remain accountless. The edge case of an external participant later needing internal access is not modelled as a special transition in this proposal.

### 2.2 Accounts are created automatically

Every non-external person receives an account when the person is created.

- No separate “create account” step.
- No “link this person to an account” selector.
- No matching accounts and profiles by email.
- The account is linked through the existing `Person`.

External persons never receive an account.

### 2.3 Accounts are enabled by default

A newly created account is **enabled**, but it is not yet active:

```text
Account created
  → first login pending
  → no password set
  → user completes the first-login password flow
  → active
```

“Enabled” means the account is allowed to complete first login. It does not mean the account already has a usable password or an active session.

### 2.4 No invitation workflow

There is no separate invitation object, invitation screen, or administrator-generated activation token.

The first login uses the same recovery entry point as a forgotten password:

```text
Login page
  → “First login or forgotten password”
  → enter corporate user ID or email
  → receive a one-time set/reset password link by email
  → set password
  → account active
```

The same flow is used when an active user loses their password.

The link sets the password directly. A temporary password is not emailed, and there is no separate forced-password-change step after the link. The password-change step is the link itself.

### 2.5 Account states

| State | Meaning | Can sign in? |
|---|---|---:|
| No account | External person only | No |
| First login pending | Account exists, enabled, no password set | No |
| Active | Password set and account usable | Yes |
| Password change required | Temporary password issued; must be changed | Limited |
| Disabled | Access explicitly disabled | No |

“Disabled” is not the same as “never had an account.” The account, identity, roles, and history remain.

### 2.6 Disabled accounts

- Disabling an account revokes active sessions.
- A disabled account cannot use the first-login or password-reset flow to re-enable itself.
- A disabled account cannot sign in.
- A clerk administrator may re-enable a disabled account they are allowed to manage; plain clerks cannot.
- Re-enabling access requires a new first-login/reset flow.
- Accounts are never deleted for normal lifecycle events; historical relationships and audit records remain.

The confirmed disable-reason labels are:

- `TFE_ENDED`
- `LEFT_UNIVERSITY`
- `LEAVE`
- `SECURITY`
- `ADMINISTRATIVE`

The reason is informational only. It is displayed in the directory and audit history; it does not by itself determine access, automation, or re-enable behaviour.

### 2.7 Student lifecycle

Student records are created by clerks when needed and always before the TFE process begins. Only students who are going to participate in a TFE are created. Creating the student record is the student onboarding event; there is no separate “not onboarded” state.

```text
Student created by a clerk
  → account created
  → enabled
  → first login pending
```

Because the account is enabled at creation, the student can complete first login before the TFE process begins. Early portal access is accepted; the student may see an empty or preparatory workspace until TFE activities begin.

The student account is disabled when the TFE process ends, subject to the closure/grace-period rule in section 2.8.

The student profile and thesis history remain after account disablement. “TFE access ended” is not the same as “student record deleted” or “student relationship ended.”

### 2.8 TFE closure and student access expiry

Confirmed decisions:

- the anchor is **result consolidation** when a result exists;
- a **single grace period** applies to every outcome;
- the grace period is an application parameter; the default value is six months;
- there is no read-only access after TFE ends; the account is disabled.

For outcomes without a result, the closure date is the withdrawal, cancellation, or expiry date:

| Outcome | Closure anchor |
|---|---|
| Passed | Result consolidation |
| Failed | Result consolidation |
| NP / no attendance | Result consolidation |
| Withdrawn or cancelled | Withdrawal/cancellation date |
| Expired or never defended | Expiry date |
| New TFE started | Cancel the pending disablement; retain access |
| Re-enrolment after disablement | Re-enable and require a fresh first-login/reset |

The implementation should store an access-expiry date and have a scheduled worker disable accounts when it passes. A disabled student who later needs access for an appeal, correction, or new TFE may be re-enabled by a clerk administrator and must use a fresh first-login/reset.

The current Phase 0 has no TFE lifecycle or defence/result records. Until that domain exists, student account disablement must be an explicit administrative action; the automatic expiry rule is a Phase 1 implementation dependency.

### 2.9 Email and identity requirements

Because account creation is automatic:

- every non-external person must have a verified corporate email;
- every account needs a unique corporate login ID;
- email delivery is required for first login and password recovery;
- first-login delivery failures must be visible to administrators so they can resend the message.

The system must not expose whether an account exists when processing a first-login or reset request. It should return the same generic response and apply rate limiting.

If email delivery fails, a superuser must be able to set a temporary password directly for the account. This is a fallback, not the normal flow. It must revoke sessions, audit the action, never reveal the previous password, and require the user to change the temporary password at next login. It must not set a permanent password.

### 2.10 Password reset and MFA

A password reset does not bypass MFA.

- Superusers remain subject to mandatory TOTP.
- The global clerk MFA policy remains superuser-controlled.
- Teachers and students never use MFA.
- MFA reset remains superuser-only.
- A user who loses both password and MFA device needs both a password reset and an administrative MFA reset.

## 3. User-facing information architecture

### 3.1 One directory

Replace the separate **People** and **Accounts and roles** destinations with one administration destination:

> **People & access**
> or **Directory**

There is one row per person, regardless of their profile or account state.

Suggested columns:

| Person | Relationship | Sign-in access | Responsibilities | Last activity |
|---|---|---|---|---|
| Anna Puig · anna@upc.edu | Teacher · full-time | Active · `anna.puig` | Vice-dean | 2 hours ago |
| Marc Soler · marc@upc.edu | Student · GEI | First login pending | Student portal | — |
| Laia Ferrer · laia@external.org | External advisor · Org X | No access by design | — | — |
| Jordi Mas · jordi@upc.edu | Staff | Disabled | Clerk administrator | — |

The table must not show:

- internal role enums such as `TEACHER` or `CLERK_PLAIN`;
- person IDs or account IDs;
- optimistic-lock versions;
- raw MFA configuration;
- implementation terms such as “linked account.”

Search covers name, email, corporate user ID, and student registrar ID.

Filters include teaching staff, students, external collaborators, administrative access, first login pending, active, and disabled.

### 3.2 Person detail

A person is opened for editing instead of editing a table row.

```
Anna Puig
Teacher · Active account · Vice-dean

Identity
  Name, corporate email, ID card, corporate user ID

Relationship
  Teacher profile: full-time, knowledge areas, degrees taught
  [Edit teacher profile]

Sign-in access
  Active
  Workspace access: Teacher
  Responsibilities: Vice-dean
  [Reset password] [Disable sign-in]

Security
  MFA: enabled / required / not required
  [Reset MFA]                         (superuser only)

Activity
  Last sign-in, access changes, audit history
```

For a student whose account is disabled:

```
Sign-in access
  Disabled — TFE ended
  [Re-enable access]
```

For an external person:

```
Relationship
  External advisor

Sign-in access
  No access by design
  External collaborators cannot sign in.
```

### 3.3 Add person

The primary creation flow is person-first:

1. **Identity**
   - First name
   - Surname
   - Corporate email
   - Optional ID-card number

2. **Relationship**
   - Teacher
   - Student
   - External collaborator
   - Staff only / no academic profile
   - Conditional fields: degree, registrar ID, knowledge areas, degrees taught, full-time status.

3. **Access**
   - The account is created automatically for non-external persons.
   - Select workspace access and responsibilities.
   - The account starts in first-login-pending state.

External persons skip account creation and receive no access.

### 3.4 Relationships, access, and responsibilities are separate

The UI must use three distinct concepts:

| Concept | Examples | Label |
|---|---|---|
| Relationship | Teacher, Student, External, Staff | **Relationship** |
| Account access | First login pending, Active, Disabled, No account | **Sign-in access** |
| Capability/responsibility | Teacher workspace, Student portal, Clerk, Clerk administrator, Vice-dean, Degree coordinator, System administration | **Access & responsibilities** |

Proposed mapping from internal roles to user-facing intents:

| Internal role | User-facing intent |
|---|---|
| `TEACHER` | Teacher workspace |
| `STUDENT` | Student portal |
| `CLERK_PLAIN` | Clerk |
| `CLERK_ADMIN` | Clerk administrator |
| `VICEDEAN` | Vice-dean |
| `DEGREE_COORDINATOR` | Degree coordinator, with degree scopes |
| `SUPERUSER` | System administration, superuser-only |

Confirmed workspace decisions:

- a Teacher relationship automatically gives access to the Teacher workspace;
- a Student relationship automatically gives access to the Student portal;
- no separate Teacher/Student workspace checkbox is needed in the UI;
- staff and administration access still comes from explicit access roles/responsibilities.

“Teacher” as a relationship and “Teacher workspace” as an access capability remain distinct concepts even though the policy links them automatically: the relationship says who the person is; the workspace says what the account can use. If a relationship is disabled or ended, the associated workspace access must be reviewed and ended as well.

Vice-deans and degree coordinators are academic staff. They retain a Teacher profile and Teacher workspace and may also act as advisors or committee members. This is both an academic relationship and an access responsibility, not a replacement for the Teacher relationship.

### 3.5 Permissions

The directory should expose data according to the actor’s permissions:

- `PEOPLE_READ` permits the person and relationship view.
- `USERS_READ` permits account/access fields.
- `PEOPLE_WRITE` permits relationship/profile changes.
- `USERS_MANAGE` and `ROLES_MANAGE` permit account and role changes.
- Clerk administrators may re-enable disabled non-sensitive accounts; plain clerks cannot. Re-enablement requires an account-management permission and must revoke any stale sessions.
- MFA reset and the global MFA policy remain superuser-only.
- Clerk administrators must not see or grant superuser-only/system-administration options.

The API must enforce these boundaries; hiding fields in the frontend is not sufficient.

## 4. Backend and API shape

The database keeps the current separation:

```text
Person
├── 0..1 User account
├── 0..1 Teacher profile
├── 0..1 Student profile
└── 0..1 External-person profile
```

This is necessary because:

- external persons never authenticate;
- academic records must survive account disablement;
- account roles and academic relationships have different lifecycles;
- audit and historical relationships must remain intact.

The change is an application/presentation aggregate, not a database merge.

### 4.1 Read model

Proposed person-centric read endpoints:

```text
GET /api/v1/admin/people
GET /api/v1/admin/people/{person_id}
```

The response should include:

- person identity;
- teacher/student/external relationships;
- account state and sign-in access;
- roles translated to access intents and scopes;
- last sign-in;
- only the security fields the actor may see.

The backend should compute effective access. The frontend should not infer it from account status, profile status, and role enums.

### 4.2 Commands

Admin commands:

```text
POST  /api/v1/admin/people
PATCH /api/v1/admin/people/{person_id}
POST  /api/v1/admin/people/{person_id}/resend-first-login
POST  /api/v1/admin/people/{person_id}/access/disable
POST  /api/v1/admin/people/{person_id}/access/enable
POST  /api/v1/admin/people/{person_id}/access/reset-mfa   (superuser only)
PATCH /api/v1/admin/people/{person_id}/relationships/{kind}
```

Public first-login and recovery commands:

```text
POST /api/v1/auth/password-reset/request    (generic response; sends the email)
POST /api/v1/auth/reset-password            (consumes the one-time link)
```

The same public flow handles first login and a forgotten password. The current activation endpoint becomes unnecessary after the transition, although it may need to remain temporarily for existing pending accounts.

Profile commands should accept a person reference and stop accepting duplicate identity fields or a manually linked `user_id`.

The existing account/profile APIs can remain internal during the transition. A person-level read model and creation command are required to avoid client-side joins.

### 4.3 Account provisioning

When a non-external person is created:

1. create or reuse the `Person`;
2. create the account with a unique corporate login ID;
3. set account state to first-login pending;
4. attach roles/responsibilities selected in the creation flow;
5. enqueue the first-login email;
6. audit the person, relationship, account, and role changes in one transaction.

An account must not be left without a workspace or responsibility. A Teacher or Student relationship supplies one automatically; a staff-only person must be given an administrative access intent. Creation must require at least one access intent rather than silently leaving a dead account.

## 5. Current implementation versus target

| Area | Current | Target |
|---|---|---|
| Primary admin object | Account or profile table | Person |
| Navigation | People + Accounts and roles | One Directory / People & access |
| Account creation | Separate invitation with activation token shown to administrator | Automatic account with first-login-pending state |
| First login | Activation token or administrator-issued reset token | Self-service first-login or forgotten-password link by email |
| Profile linkage | Manual linked-account selection and email matching | Derived from the person/account relationship |
| Role presentation | Raw role checkboxes and enum values | Grouped access and responsibilities |
| Status | Separate account and profile statuses | Explicit sign-in access plus relationship status |
| External persons | Accountless people profile | Accountless and clearly marked “No access by design” |
| Student end of TFE | Not defined | Configurable closure/grace period, then account disablement |
| Student onboarding | Not explicit in the UI | Clerk creates the student before TFE; the account is created enabled |

## 6. Confirmed decisions and remaining questions

### 6.1 Confirmed on 2026-10-28

| Topic | Decision |
|---|---|
| Student creation | Clerks create records only for students participating in a TFE, before the TFE begins |
| Student initial access | Account is enabled at student creation; no separate onboarded state |
| TFE closure anchor | Result consolidation when a result exists |
| Grace period | One grace period for every outcome; application parameter with a default of six months |
| Access after TFE | No read-only period; account is disabled |
| Teacher/Student workspace | Automatically available from the relationship; no separate workspace checkbox |
| Vice-dean / coordinator | Academic staff with Teacher profile/workspace; may also advise or serve on committees |
| Account access at creation | At least one workspace or responsibility is required |
| Disable reasons | `TFE_ENDED`, `LEFT_UNIVERSITY`, `LEAVE`, `SECURITY`, `ADMINISTRATIVE` |
| Email failure fallback | Superuser may set a temporary password directly; forced change and audit are mandatory |
| Corporate identity data | Corporate login IDs and emails are available for every non-external person at creation |
| External representation | Global `Person` model; no separate TFE-scoped identity or conversion workflow |
| Disabled student re-enablement | Clerk administrators may re-enable disabled accounts they can manage; plain clerks cannot |

### 6.2 Implementation notes

- External persons follow the global `Person` identity approach; no special TFE-scoped identity table or conversion workflow is required.
- Clerk administrators already hold account-management authority; plain clerks are denied account administration and re-enablement.
- The superuser fallback sets a temporary password only; it must force a password change at the next login.
- The single student grace period is an application parameter; the default is six months.
- Disable reasons are descriptive labels; they do not drive automatic behaviour.

## 7. Implementation status

Implemented in this amendment:

1. <mark class="revision">Migration `0009_user_management_model` added `disabled_reason`, `disabled_at`, and `access_expires_at`; it backfilled accounts for existing non-external people. Migration `0010_teacher_role_name` renamed the teaching role to `TEACHER`. The current four-profile amendment replaces the inferred Staff relationship and stored baseline roles with explicit Staff profiles, profile lifecycle status, and computed baseline roles.</mark>
2. The person-centric `/api/v1/admin/people` read model and directory UI replace the separate People and Accounts administration screens.
3. Non-external person creation provisions an enabled first-login-pending account automatically.
4. Self-service first-login and password reset use a one-time email link; no invitation UI remains.
5. Superuser-only temporary password fallback, clerk-admin account re-enablement, disable reasons, and account lifecycle metadata are implemented.
6. Teacher and Student workspaces are automatic; vice-dean and degree coordinator responsibilities are validated as teacher-scoped responsibilities.
7. The worker runs the account access-expiry hook for accounts whose `access_expires_at` date has passed.

Known Phase 1 dependency: the TFE domain does not exist in Phase 0. TFE result consolidation and the exact six-month expiry date must be connected to `access_expires_at` when the TFE lifecycle is implemented. Until then, expiry can only be exercised administratively or in tests.

Legacy compatibility: the earlier activation-token endpoints remain available for already-pending accounts and older clients, but the current administration UI and first-login flow do not use them.
