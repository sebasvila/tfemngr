<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 11 | 2026-12-24 | Documented the teacher duty agenda and authenticated iCalendar export under `SCHEDULING_READ`, scoped to committee service and existing supervision relationships, confirmed-only, teacher-duty-only for dual profiles, with no subscription or capability URL. | — |
| 10 | 2026-12-22 | Documented the overview `access_log_version_id` discovery field for authorized `SUBMISSION_ACCESS_LOG_READ` readers with an active submission version, batched and side-effect-free. | `6c9c02e` |
| 9 | 2026-12-22 | Documented the overview `dossier_attempt_id` discovery field for authorized VICEDEAN and in-scope degree-coordinator oversight, with approved-version, active-committee, and no-side-effect rules. | `60d35e1` |
| 8 | 2026-12-21 | Documented the VICEDEAN-only exceptional-approval overview row target indicator on `GET /tfe-overview/theses`; no new permission and superusers remain excluded. | — |
| 7 | 2026-12-21 | Added `SUBMISSION_CO_ADVISOR_READ` for internal teacher co-advisors and read-only approved-dossier access for `VICEDEAN` (all degrees) and degree-scoped `DEGREE_COORDINATOR`, with explicit oversight access-log scopes and Phase 4 deferral of full defence-act results. | — |
| 6 | 2026-12-20 | Restricted `EVALUATION_SCHEME_WRITE` to `SUPERUSER`, removing `CLERK_ADMIN` evaluation-scheme write access. | — |
| 5 | 2026-12-20 | Documented implemented Phase 3 surfaces: term-enrolment/attempt reads and corrections, submission/upload/download, review/evaluation/approval and exceptional approval, evaluation-scheme administration, dossier/access-log permissions, and object-level rules. | — |
| 4 | 2026-12-17 | Updated the scope through Phase 2; completed the exhaustive permission matrix; added the combined committee and scheduling console endpoints; documented Phase 2 registrar, eligibility/enrolment, committee, and scheduling surfaces and current limitations. | — |
| 3 | 2026-12-16 | Added `COMMITTEE_MANAGE_READ` and `SCHEDULING_MANAGE_READ` so the operative committee and scheduling APIs are clerk/superuser-only; vice-deans and degree coordinators keep their self-service and oversight surfaces. | — |
| 2 | 2026-11-24 | Added Phase 2 committee issue and replacement permissions, moved `COMMITTEE_REPLACE` to clerk administration, added `COMMITTEE_ISSUE_DECIDE` for the vice-dean, and documented the split issue and replacement surfaces. | — |
| 1 | 2026-11-14 | New document at schema head `0020_topic_request_closed_reason`; the Phase 1 amendment added topic, request, thesis, confidentiality, registrar, and topic-policy permissions. | — |

# Authorization model

**Status:** Current
**Date:** <mark class="revision">2026-12-24</mark>
**Scope:** The implemented Phase 0 foundation plus Phase 1 topics/theses, Phase 2 eligibility/enrolment, registrar actions and CSV imports, availability, rooms/slots/blackouts, committees, replacements, scheduling, notifications, and oversight surfaces, and Phase 3 term-enrolment lifecycle, submissions/files, checks and evaluation schemes, approval and exceptional approval, dossier access, and access-log surfaces. <mark class="revision">The teacher duty agenda and `.ics` export reuse `SCHEDULING_READ` with object-level teacher-duty scope.</mark>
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

Disabling a profile deletes its optional role assignments and degree scopes. Re-enabling the profile restores only its baseline role; optional responsibilities must be assigned again.

`DEGREE_COORDINATOR` requires every scope to reference an active degree, including a double degree. All other roles reject degree scopes. Scope assignments are validated and projected to the session as `role_grants`. Coordinator scopes now grant scoped read access to the TFE overview; honors screens remain deferred.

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
| Active Staff only | `CLERK_PLAIN` | Foundation read, registrar normal tasks; no settings read |
| Active Staff + `CLERK_ADMIN` | `CLERK_PLAIN`, `CLERK_ADMIN` | Foundation administration, registrar normal tasks, settings read, committee replacement execution |
| Active Teacher | `TEACHER` | Own topic management, request decisions, thesis read/acceptance; committee issue filing; no foundation access |
| Active Teacher + `VICEDEAN` | `TEACHER`, `VICEDEAN` | Teacher permissions plus confidentiality and committee issue decisions |
| Active Teacher + `DEGREE_COORDINATOR` | `TEACHER`, `DEGREE_COORDINATOR` | Teacher permissions plus degree-scoped TFE overview; honors actions deferred |
| Active Student only | `STUDENT` | Topic catalogue/request, own thesis read/acceptance, no foundation access, no MFA |
| Active Staff + Student | `CLERK_PLAIN`, `STUDENT` | Union of staff and student permissions |
| External only | None | No account and no sign-in |

## 3. Permission matrix

The matrix below is exhaustive for the current `Permission` enum.


| Permission | Superuser | Clerk admin | Clerk | Vice-dean | Teacher | Coordinator | Student |
|---|---:|---:|---:|---:|---:|---:|---:|
| `USERS_READ` | yes | yes | no | no | no | no | no |
| `USERS_MANAGE` | yes | yes | no | no | no | no | no |
| `ROLES_MANAGE` | yes | yes | no | no | no | no | no |
| `FOUNDATION_SETTINGS_READ` | yes | yes | no | no | no | no | no |
| `FOUNDATION_SETTINGS_WRITE` | yes | no | no | no | no | no | no |
| `AUDIT_READ` | yes | yes | no | no | no | no | no |
| `REFERENCE_READ` | yes | yes | yes | no | no | no | no |
| `REFERENCE_WRITE` | yes | yes | no | no | no | no | no |
| `PEOPLE_READ` | yes | yes | yes | no | no | no | no |
| `PEOPLE_WRITE` | yes | yes | no | no | no | no | no |
| `TEACHER_AVAILABILITY_READ` | yes | yes | yes | yes | yes | no | no |
| `TEACHER_AVAILABILITY_WRITE` | yes | yes | no | no | no | no | no |
| `ROOM_WRITE` | yes | yes | no | no | no | no | no |
| `SLOT_WRITE` | yes | yes | no | no | no | no | no |
| `BLACKOUT_WRITE` | yes | yes | no | no | no | no | no |
| `SCHEDULING_PARAMETER_WRITE` | yes | yes | no | no | no | no | no |
| `OUTBOX_READ` | yes | yes | no | no | no | no | no |
| `OUTBOX_MANAGE` | yes | yes | no | no | no | no | no |
| `MFA_POLICY_MANAGE` | yes | no | no | no | no | no | no |
| `TOPIC_READ` | yes | yes | yes | yes | yes | no | yes |
| `TOPIC_WRITE` | yes | no | no | no | yes | no | no |
| `TOPIC_DECIDE` | yes | no | no | no | yes | no | no |
| `TOPIC_REQUEST` | yes | no | no | no | yes | no | yes |
| `THESIS_READ` | yes | yes | yes | yes | yes | no | yes |
| `THESIS_ACCEPT` | yes | no | no | no | yes | no | yes |
| `REGISTRAR_TASK_READ` | yes | yes | yes | no | no | no | no |
| `REGISTRAR_TASK_COMPLETE` | yes | yes | yes | no | no | no | no |
| `INSCRIPTION_CORRECTION` | yes | yes | no | no | no | no | no |
| `REGISTRAR_EVENT_APPLY` | yes | yes | yes | no | no | no | no |
| `ELIGIBILITY_IMPORT` | yes | yes | yes | no | no | no | no |
| `ENROLMENT_IMPORT` | yes | yes | yes | no | no | no | no |
| `PEOPLE_IMPORT` | yes | yes | yes | no | no | no | no |
| `ELIGIBILITY_RECORD` | yes | yes | yes | no | no | no | no |
| `ELIGIBILITY_CORRECTION` | yes | yes | no | no | no | no | no |
| `ENROLMENT_CONFIRM` | yes | yes | yes | no | no | no | no |
| `ENROLMENT_CORRECTION` | yes | yes | no | no | no | no | no |
| `ELIGIBILITY_RUN` | yes | yes | yes | no | no | no | no |
| `ELIGIBILITY_READ` | yes | yes | yes | yes | no | no | no |
| `ENROLMENT_READ` | yes | yes | yes | yes | yes | no | yes |
| `ENROLMENT_CANCEL` | yes | yes | no | no | no | no | no |
| `TERM_CALENDAR_READ` | yes | no | no | no | no | no | yes |
| `TERM_ENROLMENT_READ` | yes | yes | yes | yes | yes | no | yes |
| `TERM_ENROLMENT_CORRECTION` | yes | yes | no | no | no | no | no |
| `SUBMISSION_READ_SELF` | yes | no | no | no | no | no | yes |
| `SUBMISSION_UPLOAD` | yes | no | no | no | no | no | yes |
| `SUBMISSION_DOWNLOAD_SELF` | yes | no | no | no | no | no | yes |
| `SUBMISSION_APPROVER_READ` | yes | no | no | no | yes | no | no |
| `SUBMISSION_CO_ADVISOR_READ` | yes | no | no | no | yes | no | no |
| `SUBMISSION_OPERATIONAL_READ` | yes | yes | yes | yes | no | no | no |
| `SUBMISSION_REVIEW` | yes | no | no | no | yes | no | no |
| `CHECK_RECORD` | yes | no | no | no | yes | no | no |
| `SUBMISSION_APPROVE` | yes | no | no | no | yes | no | no |
| `SUBMISSION_EXCEPTIONAL_APPROVAL` | yes* | no | no | yes | no | no | no |
| `EVALUATION_SCHEME_READ` | yes | yes | yes | yes | yes | no | no |
| `EVALUATION_SCHEME_WRITE` | yes | no | no | no | no | no | no |
| `SUBMISSION_DOSSIER_READ` | yes* | no | no | yes* | yes | yes* | no |
| `SUBMISSION_DOSSIER_DOWNLOAD` | yes* | no | no | yes* | yes | yes* | no |
| `SUBMISSION_ACCESS_LOG_READ` | yes | yes | no | yes | no | no | no |
| `COMMITTEE_READ` | yes | yes | yes | yes | yes | yes | yes |
| `COMMITTEE_MANAGE_READ` | yes | yes | yes | no | no | no | no |
| `COMMITTEE_RUN` | yes | yes | yes | no | no | no | no |
| `COMMITTEE_ISSUE` | yes | no | no | no | yes | no | no |
| `COMMITTEE_ISSUE_DECIDE` | yes | no | no | yes | no | no | no |
| `COMMITTEE_REPLACE` | yes | yes | no | no | no | no | no |
| `SCHEDULING_READ` | yes | yes | yes | yes | yes | no | yes |
| `SCHEDULING_MANAGE_READ` | yes | yes | yes | no | no | no | no |
| `SCHEDULING_RUN` | yes | yes | yes | no | no | no | no |
| `SCHEDULING_CONFIRM` | yes | yes | yes | no | no | no | no |
| `SCHEDULING_MOVE` | yes | yes | yes | no | no | no | no |
| `SCHEDULING_RESCHEDULE` | yes | yes | no | no | no | no | no |
| `CONFIDENTIALITY_REQUEST` | yes | no | no | no | yes | no | no |
| `CONFIDENTIALITY_DECIDE` | yes | no | no | yes | no | no | no |


`SUPERUSER` receives every permission because its role permission set is all permissions. `CLERK_ADMIN` does not receive `FOUNDATION_SETTINGS_WRITE` or `MFA_POLICY_MANAGE`; `CLERK_PLAIN` receives registrar completion and routine eligibility/enrolment/scheduling work but no settings or correction permissions. `COMMITTEE_ISSUE` and `TOPIC_REQUEST` come from the Teacher baseline, so effective Vice-dean and Coordinator accounts also hold them; the table lists the role contribution, not the combined baseline.

The Vice-dean, Teacher, Coordinator, and Student roles contribute the Phase 1, Phase 2, and Phase 3 permissions shown above. A person holding `DEGREE_COORDINATOR` also has the Teacher baseline because the role requires an active Teacher profile; the coordinator assignment adds the degree-scoped TFE overview read model, while honors remains deferred. `SUPERUSER` receives every permission, but `*` marks Phase 3 actions where the role matrix alone is not sufficient: `SUBMISSION_EXCEPTIONAL_APPROVAL` is reserved to `VICEDEAN` explicitly, and dossier read/download require either an active committee access grant and current committee membership, or the read-only oversight path (`VICEDEAN` for all degrees; `DEGREE_COORDINATOR` within active degree scopes); a superuser does not bypass these object checks. `SUBMISSION_CO_ADVISOR_READ` is object-scoped to the internal teacher co-advisor relationship on the thesis.

### 3.1 Committee and replacement surfaces

| Surface | Permission | Object scope |
|---|---|---|
| `GET /me/committees` | `COMMITTEE_READ` | Caller's own committee service or thesis |
| `POST /committees/{committee_id}/issues` | `COMMITTEE_ISSUE` | Caller's own active committee membership |
| `GET /committee-issues` | `COMMITTEE_ISSUE_DECIDE` | Vice-dean issue roster; no replacement actions |
| `POST /committee-issues/{issue_id}/accept` | `COMMITTEE_ISSUE_DECIDE` | Accepts the issue and executes its replacement |
| `POST /committee-issues/{issue_id}/dismiss` | `COMMITTEE_ISSUE_DECIDE` | Dismisses the issue and notifies the teacher |
| `POST /committees/{committee_id}/replacements` | `COMMITTEE_REPLACE` | Exceptional path only; no issue ID |
| `GET /committees/{committee_id}/replacement-candidates` | `COMMITTEE_REPLACE` | Clerk replacement candidate list for a specific member; object-scoped committee access. |
| `GET /committee-replacements` | `COMMITTEE_REPLACE` | Clerk queue; retry/reject/history |
| `POST /committee-replacements/{replacement_id}/retry` | `COMMITTEE_REPLACE` | Pending replacement; fixed-to-movable only |
| `POST /committee-replacements/{replacement_id}/reject` | `COMMITTEE_REPLACE` | Pending replacement; dismisses a linked issue |
| `GET /committee-replacements/{replacement_id}` | `COMMITTEE_REPLACE` | Clerk queue detail; object-scoped committee access |

The vice-dean cannot execute or reject a replacement. The clerk administrator cannot accept or dismiss an issue. `CLERK_PLAIN` receives neither surface. `SUPERUSER` retains technical access to both.

### 3.2 Committee and scheduling management reads

The operative **Committees** and **Scheduling** APIs are restricted to clerks and superusers. Vice-deans and degree coordinators are denied the management reads even though their Teacher baseline still carries the shared `COMMITTEE_READ` and `SCHEDULING_READ` permissions. These shared permissions remain required for `/me/committees`, `/me/defence-appointments`, <mark class="revision">`/me/defence-agenda`, `/me/defence-agenda.ics`,</mark> committee issue filing, and self-scoped teacher/student schedule reads.

| Surface | Permission | Access rule |
|---|---|---|
| `GET /api/v1/committee-calls` | `COMMITTEE_MANAGE_READ` | Superuser, clerk administrator, and clerk only. |
| `GET /api/v1/committee-console` | `COMMITTEE_MANAGE_READ` | Combined call list and default-call run/committee panel; superuser, clerk administrator, and clerk only. |
| `GET /api/v1/defence-calls/{call_id}/committee-runs` | `COMMITTEE_MANAGE_READ` | Superuser, clerk administrator, and clerk only. |
| `GET /api/v1/defence-calls/{call_id}/committees` | `COMMITTEE_MANAGE_READ` | Superuser, clerk administrator, and clerk only. |
| `GET /api/v1/committee-runs/{run_id}` | `COMMITTEE_MANAGE_READ` | Superuser, clerk administrator, and clerk only. |
| `GET /api/v1/committees/{committee_id}` | `COMMITTEE_READ` | Self-scoped members and thesis owner; vice-dean and degree coordinator need a staff management role to read it. |
| `GET /api/v1/scheduling-runs/{run_id}` | `SCHEDULING_MANAGE_READ` | Superuser, clerk administrator, and clerk only. |
| `GET /api/v1/scheduling-console` | `SCHEDULING_MANAGE_READ` | Combined call/room lists and default-call run/appointment panel; superuser, clerk administrator, and clerk only. |
| `GET /api/v1/defence-calls/{call_id}/scheduling-runs` | `SCHEDULING_MANAGE_READ` | Superuser, clerk administrator, and clerk only. |
| `GET /api/v1/defence-calls/{call_id}/appointments` | `SCHEDULING_READ` | All assignments and provisional states require `SCHEDULING_MANAGE_READ`; plain teachers and students see only their own confirmed appointments; vice-dean and degree coordinator are denied. |
| `GET /api/v1/me/defence-agenda` | `SCHEDULING_READ` | <mark class="revision">Self-scoped teacher duty only: an active Teacher profile and confirmed appointments where the caller is a committee member or has an existing `ADVISOR`, `CO_ADVISOR`, or `TUTOR` relationship; upcoming plus past 30 days, role context, and `is_past`; provisional appointments excluded; a dual-profile user's own student defence excluded; non-teachers receive an empty list.</mark> |
| `GET /api/v1/me/defence-agenda.ics` | `SCHEDULING_READ` | <mark class="revision">Same teacher-duty scope as the agenda; session-authenticated attachment only, with no subscription, feed, capability URL, or token route.</mark> |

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
| `GET /api/v1/admin/settings` and `/admin/settings/topic-inactivity` | `FOUNDATION_SETTINGS_READ`; only `SUPERUSER`/`CLERK_ADMIN` |
| `PUT /api/v1/admin/settings/topic-inactivity` | `FOUNDATION_SETTINGS_WRITE`; `SUPERUSER` only |
| `GET /api/v1/registrar/tasks` and detail | `REGISTRAR_TASK_READ`; both clerk roles and superuser |
| `POST /api/v1/registrar/tasks/{id}/complete` | `REGISTRAR_TASK_COMPLETE`; both clerk roles and superuser |
| Audit read | The permission exists in the matrix, but no current public audit route uses it. Audit writes occur inside domain transactions. |
| `GET /api/v1/system/info` | Fully authenticated superuser |
| `/api/docs` and `/api/openapi.json` | Fully authenticated superuser |

### 4.5 Phase 1 topic and thesis surfaces

All Phase 1 mutations require a full session and CSRF. The route permission is only the first gate; domain services apply ownership and relationship checks.

| Surface | Permission and object-level rule |
|---|---|
| `GET /api/v1/topics` | `TOPIC_READ`. Students see only published topics offered to their active degree; teachers, including the vice-dean, see only owned/co-advised topics (a tutor is the owner in modality B); clerks read operationally; the vice-dean sees the full landscape through the TFE overview; superuser all. |
| `GET /api/v1/topics/form-options` | `TOPIC_WRITE`; requires an active Teacher profile and returns only degrees the teacher can offer. |
| `POST/PATCH /api/v1/topics` | `TOPIC_WRITE`; only the owner may edit, and only while `DRAFT`. |
| Open/disable/confidentiality request | `TOPIC_WRITE` or `CONFIDENTIALITY_REQUEST`; only the owner for open/disable. |
| `GET /api/v1/topic-requests` | `TOPIC_READ`; students see their own requests, teachers only requests for owned topics, vice-dean/clerk operational read, superuser all. |
| Accept/reject request | `TOPIC_DECIDE`; only the topic owner; acceptance transactionally creates the thesis. |
| Thesis read/acceptance | `THESIS_READ`/`THESIS_ACCEPT`; student owner, advisor/tutor, operational readers, or superuser; co-advisors read only and cannot accept. A registrar-rejected thesis stays readable to those actors so the denial reason and registrar details remain visible. |
| Confidentiality queue/decision | `CONFIDENTIALITY_DECIDE`; vice-dean and superuser. |
| Registrar console | `REGISTRAR_TASK_READ`/`REGISTRAR_TASK_COMPLETE`; both clerk roles complete normal tasks. A rejected inscription is restarted from the topic, not corrected in place. |
| TFE overview topics | `TOPIC_READ`; vice-dean, staff, or degree coordinator. Returns requestable open topics without a current thesis; drafts, confidentiality-pending topics, and topics already in the Theses tab stay out. Coordinators see only exact degree scopes, including double-degree IDs. Read-only. |
| TFE overview theses | `THESIS_READ`; vice-dean, staff, or degree coordinator. Returns current theses excluding cancelled records. Coordinators see theses whose primary degree is in their exact scopes; base-degree scopes do not imply DDST access. Read-only. |
| Contact emails | Students see advisor/tutor, co-advisor, and external-advisor emails on published topics and their own thesis. Topic owners see requester student emails in their request inbox. Vice-dean and clerks see operational emails in thesis detail. Oversight tables show names only. |
| Topic inactivity settings | `FOUNDATION_SETTINGS_READ` for superuser/clerk admin; `FOUNDATION_SETTINGS_WRITE` for superuser only. |


### 4.6 Phase 2 surfaces

All Phase 2 mutations require a full session and CSRF. Route permissions are the first gate; services add object-level checks, ownership, and state rules.

| Surface | Permission and object-level rule |
|---|---|
| Rooms, slot patterns, slots, blackouts, per-call scheduling parameters | `REFERENCE_READ` for reads; `ROOM_WRITE`, `SLOT_WRITE`, `BLACKOUT_WRITE`, and `SCHEDULING_PARAMETER_WRITE` for superuser and clerk administrator writes. Slot patterns lock once appointments or an active run exist. |
| Teacher availability exclusions | `TEACHER_AVAILABILITY_READ` for staff and teachers (self-view via `/me/teacher-availability-exclusions` returns only the caller's active current exclusions); `TEACHER_AVAILABILITY_WRITE` for superuser and clerk administrator. |
| Registrar singular actions and corrections | Normal eligibility, enrolment, and inscription-task completion use the clerk roles and superuser; `ELIGIBILITY_CORRECTION`, `ENROLMENT_CORRECTION`, `INSCRIPTION_CORRECTION`, and `ENROLMENT_CANCEL` belong to clerk administrator and superuser. Corrections require reasons and are blocked once dependent records exist where applicable. |
| Registrar CSV templates and imports | `ELIGIBILITY_IMPORT`, `ENROLMENT_IMPORT`, and `PEOPLE_IMPORT` for both clerk roles and superuser; batch reads, downloads, and error reports use the import actor gate; corrections are rejected in bulk and use the singular actions. |
| Eligibility and term calendar | `ELIGIBILITY_RUN` for both clerk roles and superuser; `ELIGIBILITY_READ` for clerks, superuser, and vice-dean; `TERM_CALENDAR_READ` for the signed-in student; `ENROLMENT_READ` gives students and teachers self-scoped thesis/attempt reads with broader operational reads for clerks, vice-dean, and superuser. |
| Committee management | `COMMITTEE_RUN` for both clerk roles and superuser; `COMMITTEE_MANAGE_READ` for the operative console/run/committee list reads; `COMMITTEE_READ` for object-scoped detail (self/owner relationships) with vice-dean and coordinator oversight limited to the overview; `COMMITTEE_REPLACE` for clerk administrator and superuser; `COMMITTEE_ISSUE_DECIDE` for vice-dean and superuser. |
| Scheduling and appointments | `SCHEDULING_RUN` for both clerk roles and superuser; `SCHEDULING_MANAGE_READ` for console/run management reads; `SCHEDULING_CONFIRM` for individual confirmation by both clerk roles and superuser, with bulk run confirmation restricted to clerk administrator and superuser; `SCHEDULING_MOVE` for provisional moves and cancellation by both clerk roles and superuser; `SCHEDULING_RESCHEDULE` for clerk administrator and superuser; self-scoped confirmed appointments use `SCHEDULING_READ`. <mark class="revision">`GET /me/defence-appointments` returns role context for teachers and applies teacher-duty-only scope when the caller has a Teacher profile; `/me/defence-agenda` and `.ics` are object-scoped to teacher duty.</mark> |
| TFE overview and committee-defence oversight | Vice-dean, staff, and degree coordinators with exact degree scopes read the topics, theses, and committee-defence overviews; coordinators see only primary degrees in scope. Read-only. |


### 4.7 Phase 3 surfaces

Phase 3 adds authenticated term-enrolment, submission, review, dossier, and access-log surfaces. Route permissions are the first gate; services enforce ownership, current-approver/current-committee relationships, active access grants, deadline, lock, and optimistic-version rules. `SUPERUSER` holds every permission but does not bypass these object relationships.

| Surface | Permission and object-level rule |
|---|---|
| Term enrolments and attempts | `TERM_ENROLMENT_READ`: students read own, teachers/approvers read assigned relationships, clerks/vice-dean/superuser operational read, coordinators have no new override. `GET /me/term-calendar` uses Q-012 `additional_call_eligible_at`; `GET /theses/{thesis_id}/term-enrolments`, `GET /term-enrolments/{id}` return history. `POST /term-enrolments/{id}/remove` and `POST /term-enrolments/{id}/replace`: `TERM_ENROLMENT_CORRECTION`, `CLERK_ADMIN`/`SUPERUSER` only, mandatory reason/expected version, blocked once any committee or appointment exists, no cascade. |
| Teacher duty agenda and calendar export | <mark class="revision">`SCHEDULING_READ` plus an active Teacher profile and object scope: confirmed appointments where the caller is a committee member or has an existing `ADVISOR`, `CO_ADVISOR`, or `TUTOR` relationship; upcoming plus past 30 days; provisional appointments excluded; a dual-profile user's own student defence excluded; `.ics` download is authenticated only with no subscription, feed, capability URL, or token; standard event content contains no abstracts, private notices, evaluation data, other emails, or invitations.</mark> |
| Student submission reads/uploads/downloads | `SUBMISSION_READ_SELF`, `SUBMISSION_UPLOAD`, `SUBMISSION_DOWNLOAD_SELF`: student owner only; upload first/replacement only while unapproved and strictly before deadline; download own active/superseded versions; `Idempotency-Key` and active-version rules apply; never sees checks, evaluation, private notice, dossier, or other students' data. |
| Approver submission/review/download | `SUBMISSION_APPROVER_READ`, `SUBMISSION_REVIEW`, `CHECK_RECORD`, `SUBMISSION_APPROVE`: current internal teacher approver only (advisor modality A or tutor modality B); external advisors never authenticate or review. Active version plus prior history read-only/download; checks/evaluation/notice only on active version under review before deadline; approval freezes/locks; no request-changes action, reversal, reopen, clerk intervention, or stale-review override. |
| Co-advisor submission files | `SUBMISSION_CO_ADVISOR_READ`: internal teacher with a `CO_ADVISOR` supervisor link on the thesis; metadata and active/prior manuscript/auxiliary read/download read-only in both non-approved and approved states, recording `co_advisor` file-download scope. No review, check, evaluation, private-notice, approval, dossier, or access-log rights; external co-advisors remain accountless and do not change approver identity. |
| Exceptional Academic Administration approval | `SUBMISSION_EXCEPTIONAL_APPROVAL` is reserved to `VICEDEAN` explicitly (superuser does not gain it); mandatory reason/category/audit; eligible unapproved attempt with active version, pre/post deadline or `EXPIRED` while no later attempt exists; reuses valid current-approver records and records missing ones; same freeze/lock/dossier/no-reversal path. `GET /tfe-overview/theses` sets `exceptional_approval_version_id` only for eligible displayed attempts when the actor holds `Role.VICEDEAN` and `SUBMISSION_EXCEPTIONAL_APPROVAL`; non-vice-dean roles, including `SUPERUSER`, receive `null`, and the field contains no private review content. |
| Evaluation-scheme administration | `EVALUATION_SCHEME_READ` for teachers, vice-deans, both clerk roles, superuser; `EVALUATION_SCHEME_WRITE` for `SUPERUSER` only, with the `/admin/evaluation-schemes` editor route and rail entry restricted to superusers; active/retired schemes immutable, draft-only edits/activation, one active scheme per degree level. |
| Operational submission metadata | `SUBMISSION_OPERATIONAL_READ`: `CLERK_PLAIN`, `CLERK_ADMIN`, `VICEDEAN`, `SUPERUSER` metadata/status reads only; no file content, private notice, checks, advisor evaluation, dossier, or private exceptional records. `VICEDEAN` dossier access comes only from the separate oversight dossier path. |
| Committee dossier and file downloads | `SUBMISSION_DOSSIER_READ`/`SUBMISSION_DOSSIER_DOWNLOAD`: current `TEACHER` committee member with both a current active `ACTIVE` committee membership and an unrevoked active `SubmissionAccessGrant` for the approved version. Access begins on approval without waiting for an appointment; committee replacement revokes removed members and grants new members while preserving history; never sees checks, advisor evaluation, exceptional reason, or superseded versions; private notice is visible through the approved dossier to the current committee and authorized academic oversight, never student-visible. |
| Oversight dossier access | `SUBMISSION_DOSSIER_READ`/`SUBMISSION_DOSSIER_DOWNLOAD`: `VICEDEAN` for all degrees and `DEGREE_COORDINATOR` within existing active degree scopes (double-degree theses use their own degree scope) may read/download the approved dossier projection and files once approved, without a `SubmissionAccessGrant`, logging `vicdean_oversight` or `degree_coordinator_oversight` scope with no grant id. The projection requires an active committee and exposes no checks, advisor evaluation, exceptional reason, superseded versions, or storage keys. Full defence-act results and evaluations remain deferred to Phase 4. `GET /tfe-overview/theses` exposes nullable `dossier_attempt_id` only to these oversight scopes for the displayed attempt when an approved version and active committee exist; clerks, superusers without committee relation, and out-of-scope coordinators receive `null`, and overview listing writes no dossier access-log or audit row. |
| Sensitive access log | `SUBMISSION_ACCESS_LOG_READ`: `VICEDEAN`, `CLERK_ADMIN`, `SUPERUSER` only; paginated/filtered reads over append-only `submission_access_log` (including `co_advisor` and oversight role-scope filters); no file content/private notices/evaluations; read itself audited. `GET /tfe-overview/theses` exposes nullable `access_log_version_id` for these readers only when the displayed attempt has a submission with an active version; `CLERK_PLAIN`, degree coordinators, teachers, and students receive `null`, and overview listing writes no access-log or audit row. |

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

The host-only break-glass MFA recovery command is outside the HTTP permission matrix. It is limited to the sole active superuser, requires host/container access and explicit confirmation, and is documented separately in the [MFA break-glass recovery runbook](../operations/mfa-recovery-break-glass.md).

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
- **Degree scopes are enforced for the TFE overview and degree-scoped coordinator views.** They also scope coordinator approved-dossier oversight. Foundation reference and people data remain global; honors actions remain deferred. Phase 1–3 object-level access otherwise follows topic ownership, co-advisorship, thesis supervision, student ownership, current-approver relation, committee membership/active access grant, appointment relationships, and the read-only oversight dossier path.
- **Student and Teacher workspaces do not use foundation administration routes.** They authenticate and use the Phase 1/2 domain and self-service surfaces; foundation/admin routes still reject them with `403` unless another role grants access.
- **Settings writes are superuser-only.** `CLERK_ADMIN` may read the topic-inactivity policy; `CLERK_PLAIN` may not. `AUDIT_READ` still has no public route.
- **No row-level authorization framework.** Permission checks, target-account checks, and Phase 1/2 object relationships are explicit in route dependencies and service commands. There is no generic policy engine or database row-security layer.
- **The SPA is not an authorization boundary.** Navigation and buttons mirror coarse role checks, but the API remains authoritative. Client-side hiding is a usability measure only.

## 8. Evidence and maintenance

The authorization model is exercised by:

- `tests/test_authorization_matrix.py` — HTTP matrix across roles and foundation endpoints;
- `tests/test_identity.py` — account administration, role grants, target guards, MFA, and last-superuser rules;
- `tests/test_profile_model.py` — profile lifecycle, effective roles, discarded profile roles, and profile role constraints;
- `tests/test_mfa_recovery.py` — host-only break-glass scope, MFA reset state, session revocation, and audit evidence;
- `tests/test_topics.py` — teacher/student/co-advisor object access, confidentiality, request withdrawal, agreement acceptance and draft rejection, registrar completion, and notification outbox;
- `tests/test_topic_policy.py` — degree-disable cascade, inactivity setting, and worker expiry;
- `tests/test_registrar.py` — registrar clerk access, idempotent rejection, thesis removal, request/topic restoration, all-actor notification, and authorization;
- `tests/test_enrolment_flow.py`, `tests/test_eligibility_flow.py`, `tests/test_committees.py`, `tests/test_scheduling.py`, and `tests/test_phase2_e2e.py` — eligibility/enrolment, committee issue/replacement, scheduling object/role rules, and single-degree/DDST end-to-end paths.
- `tests/test_term_enrolment_lifecycle.py`, `tests/test_attempt_lifecycle.py`, `tests/test_deadline_worker.py`, `tests/test_submissions_flow.py`, `tests/test_submission_operations.py`, `tests/test_reviews_contract.py`, `tests/test_reviews_flow.py`, `tests/test_reviews_exceptional.py`, `tests/test_reviews_schemes.py`, `tests/test_p34_dossier.py`, `tests/test_p34_notifications.py`, `tests/test_p34_reminders.py`, and `tests/test_visibility_access.py` — Phase 3 term-enrolment/attempt permissions and object scopes, upload/download authorization, co-advisor read-only file access and denial of review/approval/dossier actions, oversight dossier access and degree scoping, current-approver review and exceptional authority, dossier/access-grant/access-log rules, actor-silent notifications, and reminder idempotency.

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
- [Four-profile user-model amendment](../delivery/phase-1/plan-amend-002-user-model.md)
- [Phase 1 handoff](../delivery/phase-1/handoff.md)
- [Phase 2 acceptance](../delivery/phase-2/acceptance.md) and [Phase 2 handoff](../delivery/phase-2/handoff.md)
- [Phase 3 plan](../delivery/phase-3/plan.md) and [Phase 3 specs](../delivery/phase-3/README.md#21-delivery-records)
- [Generated OpenAPI contract](../openapi.json)
