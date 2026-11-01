# User model to be applied

## Vocabulary

- *Physical user*: A real person that talks and walks.
- *Person*: A data model entity that represents a Physical user.
- *Account*: A data model entity that represents a Person that can
  login the application. Not all Persons have an Account but an
  Account always is related to a single Person.
- *Profile*: A data model concept that specializes a Person. A single
  person can have more that one profile. A single person must have at
  least one profile.
- *Role*: A profile attribute. 


## Rationale

1. Application must deal with Persons of different kinds that have
   different potential roles and attributes. Profile is the concept
   that represents the different Person kinds.
2. There are four profiles: Staff, Teacher, Student, External. Every
   profile represents a person that belongs to this collectivity.
3. A single Person can have more that one profile. For instance, a
   single Person can be both a Student and Staff. This is inusual but
   not imposible.
4. Every Person with at least one Staff, Teacher, or Student profile
   has exactly one account. An account belongs to exactly one Person.
   Person with an account can access the application. These are the
   active persons.
5. A Person with External profile has no account. These Persons can be
   TFE advisors but don't have access to the application. They are
   passive.
6. Specific Persons of a Profile can have specific Roles.
7. Roles mainly determine the capabilities and permisions of this
   particular person.
8. A Person with two o more profiles have access to the workspaces
   corresponding to each profile and their roles.



## Account

### Account lifecycle

States:
- PENDING_FIRST_LOGIN
- ACTIVE
- DISABLED

Transitions:
- PENDING_FIRST_LOGIN → ACTIVE
- ACTIVE → DISABLED
- DISABLED → PENDING_FIRST_LOGIN   or   ACTIVE

Rules:
- first login sets the password and moves the account to ACTIVE;
- disabled accounts cannot sign in, complete first login, or perform MFA;
- disabling an account preserves profiles and history;
- re-enabling an account does not automatically re-enable disabled profiles;
- a Person with only an External profile has no account.
- re-enabling a disabled account does not re-enable disabled profiles;
- re-enabling a disabled account does not restore effective roles for disabled profiles;
- an account with no active profile cannot become fully usable;
- pending first-login accounts count as enabled accounts but cannot access the application.


## Profiles of a Person 

### Cardinality properties

1. A Person has at least one profile.
2. A Person may have multiple profiles.
3. A Person has at most one profile of each type: one Staff, one
   Teacher, one Student, one External.
4. Profile combinations are allowed unless explicitly forbidden.
5. External is an exclusive profile.
6. Each profile has its own lifecycle status.

### Lifecicle

- When a Person is created with one or more Staff, Teacher, or Student profile,
  create exactly one account in first-login-pending state and attach
  it atomically.
- Adding another profile: reuse the same account.
- Profiles are never physically deleted. They have an ACTIVE or
  DISABLED status. "Removing" a profile means disabling it.
- Disabling an account: keep profiles and history; remove sign-in.
- Disabling a profile: removes its workspace and capabilities but
  leaves the account and other profiles unchanged. Historical
  relationships remain intact.
- A Person may not be left with zero enabled profiles. Disabling the
  last non-External profile is rejected; the account may be disabled
  instead.

- One account, one login ID.
- Multiple profiles share the same login.
- All active profile workspaces are available.
- The UI shows the active workspace context and allows switching
  between workspaces if necessary.
- Disabling one profile does not disable the account or other
  profiles.
- Disabling the account disables all workspaces.

### Profile status

- ACTIVE: workspace available.
- DISABLED: workspace unavailable; row retained for history.
- Initial status: ACTIVE.
- Re-enabling is an audited administrative action.
- Optional roles are not effective while disabled.




### Attributes

- Staff
  - position; optional;
  - organisational unit; optional;
  - employee id; unique within Staff profile + optional;
  - status; 
- Teacher
  - department; optional;
  - full-time/part-time; required;
  - knowledge areas; 
  - degrees taught;
  - employee id; unique within Teacher profile + optional;
  - status
- Student
  - registrar user ID; unique within Student profile + optional;
  - degree; required;
  - status
- External
  - organisation; required;
  - status

Staff+Teacher profiles maintain different employee id for each profile.


### Profiles and Workspaces

A Person’s account gains the workspaces of all active profiles. A
disabled profile removes that workspace without disabling the account
or other profiles.

Examples:

Staff + Student:
  clerk workspace + student portal

Teacher + Student:
  teacher workspace + student portal

External only:
  no account, no interactive workspace


### External Profile Details

- External is an exclusive profile.
- Cannot coexist with other profiles.
- External profiles are global Person relationships; TFE participation
  is a separate relationship/record.
- External profiles are so distinct of other Person profiles that
  could be better to show in a specific directory.
- External-only Person: no account.
- External-only Persons never become internal Persons. If an external
  person later needs internal access, create a new internal Person and
  account. 
  - The External Person remains global and historical;
  - The new internal Person gets a new account;
  - The two Persons must not be merged;
  - If the same human needs both an External and an internal
    relationship, that is handled as two Persons, not a profile
    conversion.


  
## Roles

- Students have no specific roles.
- Externals have no specific roles.
- Staff profile: at most one of SUPERUSER and CLERK_ADMIN.
- Teacher profile: at most one of VICEDEAN and DEGREE_COORDINATOR.
- DEGREE_COORDINATOR requires one or more active degree scopes.
- VICEDEAN is global and has no degree scopes.
- SUPERUSER and CLERK_ADMIN are global.
- A new role assignment cannot be created unless the corresponding
  profile is ACTIVE. <mark class="revision">Disabling a profile permanently deletes its optional role assignments and degree scopes. Re-enabling the profile restores only its computed baseline role; optional responsibilities must be assigned again.</mark>
- <mark class="revision">Disabling a Teacher profile removes TEACHER and permanently deletes VICEDEAN or DEGREE_COORDINATOR.</mark>
- <mark class="revision">Disabling a Staff profile removes CLERK_PLAIN and permanently deletes CLERK_ADMIN or SUPERUSER.</mark>
- <mark class="revision">Disabling a Student profile removes STUDENT.</mark>

- SUPERUSER automatically includes all CLERK_ADMIN capabilities. 
- CLERK_ADMIN includes the plain clerk baseline.


### Baseline roles

Baseline roles should be computed effective roles, not stored
assignments.
 
- Staff profile:   CLERK_PLAIN baseline
- Teacher profile: TEACHER baseline
- Student profile: STUDENT baseline
- External profile: no account role

TEACHER, CLERK_PLAIN, and STUDENT should not be independently
assignable roles.

### Semantics of role combinations

A Person can have, for instance, Staff and Teacher profiles.

Staff + Teacher roles are:

Effective:
    CLERK_PLAIN
    TEACHER
    plus optional staff role
    plus optional teacher role

For example:

Staff + CLERK_ADMIN
Teacher + VICEDEAN

In this case, the resulting access is:
- clerk workspace;
- teacher workspace;
- clerk administration;
- vice-dean responsibilities.

Any combination that respects the per-profile role rules is allowed,
although combinations such as SUPERUSER + VICEDEAN may be
operationally unusual.

A combination of profiles without additional roles makes sense because
combines the corresponding baseline roles.

### Role implementation details

- optional roles are attached to a specific profile;
- SUPERUSER and CLERK_ADMIN cannot exist without a Staff profile;
- VICEDEAN and DEGREE_COORDINATOR cannot exist without a Teacher profile;
- disabling a profile removes its roles from effective access;
- <mark class="revision">disabling a profile permanently deletes its optional role assignments and scopes;
- re-enabling a profile restores only the baseline role, not optional roles.</mark>
- a Staff+Teacher Person may have one staff role and one teacher role;
- role validation happens in the domain service, not only the API.


## Account and Profile 

- account disabled → no sign-in and no workspace;
- account active + one profile disabled → remaining active profile
  workspaces are available;
- account active + all profiles disabled → invalid;
- account disabled + profiles active → no sign-in;
- account disabled cannot complete first login or MFA.


## Permission/workspace matrix


| Profile/role                 | Workspace/capabilities                         |
|------------------------------|------------------------------------------------|
| Staff baseline               | Clerk workspace                                |
| Staff + CLERK_ADMIN          | Clerk workspace + account administration       |
| Staff + SUPERUSER            | All system capabilities                        |
| Teacher baseline             | Teacher workspace                              |
| Teacher + VICEDEAN           | Teacher workspace + vice-dean responsibilities |
| Teacher + DEGREE_COORDINATOR | Teacher workspace + degree-scoped coordination |
| Student                      | Student portal                                 |
| External                     | No account/workspace                           |


## Role+Profile Validation and Audit

- Role assignments must be validated against the profile set.
- Reject role/profile mismatches at the API and service layer.
- Audit profile creation and status changes; role changes; account
  creation, disablement, and re-enablement; and first-login events.
- Version profile and account records for optimistic concurrency.
- Reject duplicate profiles of the same type for one Person.
- Database/service validation, not only API validation.
- Effective-role computation after each profile/role change.
- Audit before/after effective workspace access.
- Optimistic concurrency for profile creation/status chages and role changes.
- Rejection of:
  - duplicate profile types;
  - roles without profiles;
  - profileless accounts;
  - accounts for External-only Persons;
  - External profiles with other profiles;
  - multiple accounts for one Person.


##  Person/account/profile identifiers

- Corporate login ID is unique across accounts.
- Person email is the single email address used for contact and
  notifications. For Staff/Teacher/Student it should be the University
  corporate address. For External it may be their external contact
  address; there is no separate External email field.
- Email is unique among all Persons and mandatory, including Externals.
- Student registrar ID is globally unique across all Student profiles;
- Degree scopes for DEGREE_COORDINATOR;
- Staff/Teacher employee identifiers are unique if they exist.
- DEGREE_COORDINATOR scopes must reference active degrees.
- A Person with multiple profiles still has one email and one login
  account.


##  MFA policy

MFA is an account-level security requirement for eligible accounts. It
is not selected per profile, and each Person has at most one MFA state
through their account.

Student-only accounts are outside MFA entirely. They have no MFA
status, card, requirement, setup action, recovery note, or other MFA
reference in their account pages.

### Requirement by account type

| Account type | MFA policy |
|---|---|
| Superuser | Always required. It cannot be disabled. |
| Clerk administrator | Always required. It cannot be disabled. |
| Staff without `CLERK_ADMIN` | Not required by default. A superuser may require it for an individual account. |
| Teacher, including `VICEDEAN` and `DEGREE_COORDINATOR` | Not required by default. A superuser may require it for an individual account. |
| Student-only | Outside MFA. No MFA state or action is shown. |
| Staff or Teacher with a Student profile | The Staff/Teacher rule applies. The Student profile does not exempt the account from MFA. |
| External | No account, therefore no MFA. |

Any active Staff or Teacher profile makes an account eligible for MFA.
A Student profile suppresses MFA only when the account has no active
Staff or Teacher profile.

`CLERK_ADMIN` is a deliberate exception to the optional Staff policy
because it can manage accounts, roles, reference data, and the outbox.

### Student-only accounts

For a student-only account:

- the Security page does not show an MFA card;
- the account summary does not show an MFA field;
- the directory does not offer an MFA requirement control;
- no setup, enable, disable, recovery, or reset-MFA action is shown;
- the backend rejects MFA setup and enrolment.

The internal account state may record that MFA is not enabled, but that
state is not exposed to the account holder. Student-only accounts must
not display “MFA not required” or “MFA not used”, because those messages
unnecessarily introduce MFA into the account.

### Required, enrolled, and not required

These states apply only to eligible Staff and Teacher accounts:

- **Required**: the account must use MFA to sign in.
- **Enrolled**: a TOTP secret is configured for the account.
- **Not required**: the account may sign in without MFA and cannot
  self-enrol.

The superuser controls the requirement. Ordinary users cannot enable or
disable MFA themselves. They only complete initial enrolment when the
account requires it.

When a superuser enables the requirement for an eligible account:

- existing sessions are revoked;
- the account must complete TOTP setup at the next sign-in;
- no application access is allowed until enrolment is complete.

When a superuser disables the requirement for an eligible account:

- existing sessions are revoked;
- any stored TOTP secret and enrolment state are removed;
- the account returns to password-only authentication.

Resetting MFA removes the current enrolment and revokes sessions, but
does not change the requirement. If the account still requires MFA, the
user must enrol again at the next sign-in. MFA reset remains
superuser-only; a user cannot reset an existing MFA secret themselves.

A disabled account cannot complete MFA, first login, or any
authentication step.

### Administration

- Only a superuser may change another account’s MFA requirement.
- A superuser cannot disable MFA for their own account or for another
  superuser.
- A superuser cannot disable MFA for a Clerk administrator.
- The MFA requirement control is available only for accounts with an
  active Staff or Teacher profile.
- Student-only accounts expose no MFA control or MFA status.
- Directory account actions are the administrative location for
  changing the requirement. The account holder’s Security page shows
  the resulting state only for eligible accounts.
- Every change records an audit event with actor, target account,
  before/after requirement, and request context.

### Profile and role changes

- If an account becomes student-only, MFA is cleared, all MFA
  references are removed from its account UI, and the account becomes
  password-only.
- If a Clerk administrator loses that role but keeps another Staff or
  Teacher profile, the account remains eligible for MFA. Existing
  enrolment is not silently removed; a superuser decides whether to
  keep it.
- If an account gains a Staff or Teacher profile, it becomes eligible
  for the per-account MFA requirement and the MFA UI becomes available.
- If an account loses all active Staff and Teacher profiles, the MFA
  requirement no longer applies and the MFA UI is removed.

### Relationship to previous policy

This replaces the global clerk-cohort MFA policy. There is no
`clerks_required` audience policy and no role-cohort MFA calculation.
Eligibility is derived from active Staff/Teacher profiles; the
requirement is controlled per account by a superuser.

Student-only accounts remain completely outside the MFA experience:
the system must not advertise an MFA feature that the account cannot
use.
