<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-12-19 | New document. Proposed Phase 3 outcome, scope, packages, pending decisions, candidate model and workflows. | — |
| 2 | 2026-12-19 | Recorded owner direction: the approver approves for defence or not; removed the application request-changes workflow, state, notification, and endpoint; changes are channelled privately and revised versions remain possible before approval or deadline. | — |
| 3 | 2026-12-19 | Recorded that the corresponding architecture amendment is applied in architecture revision 19. | — |
| 4 | 2026-12-19 | Confirmed that the submission deadline and approved-for-defence deadline are the same deadline, named submission deadline, and recorded that a thesis is formally submitted for defence only after upload and approval before that deadline. | — |
| 5 | 2026-12-19 | Recorded that no evidence file, report, or external reference is required for the plagiarism or format checks; the approver's declaration for each check is the only evidence. | — |
| 6 | 2026-12-19 | Accepted D1 as recommended: TermEnrolment aggregate, call-level ThesisAttempt children, global one-active-term-enrolment rule, terminal slot release, and enrolment removal/replacement lifecycle corrections. | — |
| 7 | 2026-12-19 | Resolved D1 details: one TermEnrolment spans ordinary and additional calls; Active/terminal statuses; ThesisTermOutcome remains thesis-term with optional link; Phase 3 post-defence hooks only; CLERK_ADMIN/SUPERUSER single-actor corrections without four-eyes. | — |
| 8 | 2026-12-19 | Accepted D2 as recommended: Phase 3 includes only the minimal versioned advisor rubric/evaluation foundation needed for approval; committee rubrics, final calculation, result consolidation, honors, and public results remain Phase 4; advisor evaluation stays private until act closure. | — |
| 9 | 2026-12-19 | Resolved D2 details: full versioned scheme/rubric/dimension structure with advisor-only active data and admin API+UI; mandatory advisor evaluation frozen after editable draft; fresh review per active version; optional private notice immutable after approval. | — |
| 10 | 2026-12-19 | Applied simplified submission lock: once a thesis submission is uploaded and approved for defence, no other version can be uploaded; versions and fresh reviews apply only before approval, with no approval reversal/reopen in Phase 3. | — |
| 11 | 2026-12-19 | Accepted D3 as recommended: immutable submission versions with one PDF + optional auxiliary, durable content-addressed storage and budgets, authorized logged downloads, replacements only while unapproved before deadline, active-version-only declarations with validation failures creating no active version, and archive/AV scanning deferred behind validation port. | — |
| 12 | 2026-12-19 | Resolved D3 access/limit details: student can download own active and superseded versions; current approver active plus prior versions read-only; committee only approved dossier version; no hard version-count cap; per-file limits enforced, aggregate budgets warned, no automatic deletion. | — |
| 13 | 2026-12-19 | Accepted D4 as recommended: approver identity, mandatory check declarations and advisor evaluation, approve-or-leave-unapproved without a negative decision or change-request flow, dossier composition and current-committee access from approval, committee replacement access history, private-notice and advisor-evaluation visibility, and notification/reminder policy. | — |
| 14 | 2026-12-19 | Resolved D4 policy details: only the current approver may record affirmative passed/no-issue plagiarism and format check declarations with optional notes; both affirmative declarations are required before approval; clerks cannot record or alter checks and have no stale/abandoned review intervention or override beyond read-only operational visibility. | — |
| 15 | 2026-12-19 | Added exceptional Academic Administration approval: VICEDEAN-only reasoned and audited path to record missing check declarations and complete/record the advisor rubric by exception, reusing valid current-approver records, approving unapproved attempts with an active version including after deadline or from EXPIRED while no later attempt exists; same freeze, dossier, lock, and no-reversal effects, with post-deadline eligibility/appointment reconciliation. | — |
| 16 | 2026-12-19 | Accepted D5 as recommended: single submission deadline; ordinary deadline expiry with reason/timestamp/audit/notification and deadline-instant `additional_call_eligible_at`; approved attempts hide the additional call; Registrar-confirmed additional attempt; ordinary appointment/committee reconciliation and reuse; serialized approval/expiry and bounded idempotent worker; calendar/process use `additional_call_eligible_at`; additional-call deadline expiry without a new flag. | — |
| 17 | 2026-12-19 | Resolved D5 details: `CANCELLED` ordinary attempts receive no new automatic eligibility flag while existing flags remain visible; expiry immediately cancels provisional/firm ordinary appointments, blocks further ordinary scheduling, preserves committee reuse, excludes expired attempts from active scheduling runs, and sends consolidated notification; pre-Phase-3 past-deadline attempts require explicit owner-approved bounded dry-run/audited backfill, not silent worker processing. | — |
| 18 | 2026-12-19 | Recorded D6 direction: keep evaluation-time/training proposal outside all phases for now with no spike, package, or implementation; future constraints if revisited are dev/test-only instance-wide evaluation time, CLI-only runtime adjustment, forward-only monotonic changes, no session/training/future preview, and infrastructure on real clocks. | — |
| 19 | 2026-12-19 | Accepted D7 as recommended: extend P2.9 fixture tool and isolated volume fixture with submission/approval/dossier/expiry scenarios including single-degree/DDST and snapshot/time-control probes, no production-only routes; extend bounded-read/query-count and storage/deadline authorization/durability/checksum/concurrency/failure-injection/backup-restore tests; keep 390/1440 visual checks and optional human role walk. | — |
| 20 | 2026-12-19 | Resolved D7 details: no standalone upload/deadline load benchmark (extend volume baseline and targeted tests); 320-thesis volume fixture with small synthetic PDFs/auxiliary files/metadata and targeted per-file-limit tests, numeric thresholds from P3.6 baseline; no formal human walk/manual script while automated fixture catalogue stays current; mandatory automated thesis-upload concurrency tests covering version/replacement races, idempotent retries/content dedupe, upload vs approval/deadline expiry, durability/failure/orphan cleanup, validation bounds, and SQLite/PostgreSQL coverage. | — |
| 21 | 2026-12-19 | Closed Phase 3 planning: status frozen for phase-level decisions; planning complete; linked approved `plan.md`, `README.md`, `detail-control.md`, and `detail-register.md`; D1–D7 decisions and routed details frozen; implementation follows the approved plan and package contracts. | — |

# Phase 3 planning brief — Submission, approver review, and term-enrolment lifecycle

- **Phase:** 3
- **Type:** Planning brief
<mark class="revision">- **Status:** Phase-level decisions accepted and frozen; planning complete; implementation follows the approved plan and package contracts.</mark>
- **Opened:** 2026-12-19
- **Baseline:** Phase 2 accepted 2026-12-17 at schema head `0039_topic_request_access` (tag `v0.3.0`)
- **Release target:** `v0.4.0` — Submission accepted (reserved; see [releases.md](../releases.md))
- **Plan:** <mark class="revision">[plan.md](plan.md) — approved 2026-12-19.</mark>
- **Related:** <mark class="revision">[Phase 3 README](README.md), [detail-control.md](detail-control.md), [detail-register.md](detail-register.md),</mark> [Phase 2 handoff](../phase-2/handoff.md), [Phase 2 acceptance](../phase-2/acceptance.md), [Architecture §16](../../architecture.md#16-delivery-roadmap), §§7.6, 7.9, 8.3, 8.5, 12.2, [application requirements](../../product/source/application.orig.md), [evaluation-time proposal](../pending/amend-evaluation-time-and-simulation.md), [Phase 2 detail register](../phase-2/detail-register.md)

## 1. Outcome

Phase 2 ends with a confirmed attempt, committee, and defence appointment.
Phase 3 must carry that attempt through manuscript submission and approver
review, and put the revised term-enrolment lifecycle in place:

1. a student has a term enrolment for a thesis and term, with call-level
   attempts beneath it;
2. the enrolled student uploads an immutable submission version containing a
   mandatory PDF manuscript and an optional auxiliary file;
3. the approver declares the mandatory plagiarism and format checks (no supporting evidence file, report, or external reference is required; the approver declaration is the only evidence), completes
   the advisor rubric, optionally writes a private notice, and
   approves the version for defence before the call's
   submission deadline or does not approve it. In exceptional circumstances, VICEDEAN may exercise Academic Administration approval after the deadline or on an `EXPIRED` attempt under the exceptional path, using reason and audit and recording any missing checks or advisor rubric by exception. The thesis is formally
   submitted for defence only if its manuscript is uploaded and approved
   (normally before that deadline, or through exceptional Academic Administration approval). Any required changes are channelled privately, with
   no request-changes action or state in the application;
4. approval freezes the active version and grants the committee access to a
   defence dossier without exposing the advisor evaluation;
5. reminders and notifications accompany submission, review, approval, and
   deadlines;
6. when a call's submission deadline passes
   without approval, the attempt expires, the automatic additional-call
   eligibility is recorded, and the affected calendar and appointment state is
   reconciled;
7. privileged lifecycle corrections cover term-enrolment removal and
   replacement without cascading changes, while eligibility remains a separate
   standing fact;
8. every transition is authorized and audited, and every notification is
   written to the outbox in the same transaction.

The phase does not record defence acts, attendance, committee evaluations,
final results or honors, public files, or retention.

### 1.1 Definitions

| Concept | Owner | Meaning |
|---|---|---|
| **TermEnrolment** | Application, confirmed from Registrar evidence | Student–thesis–term registration aggregate that holds the active term registration and the call-level attempts beneath it. One TermEnrolment spans the term's ordinary and additional-call attempts; ordinary attempt expiry does not release the slot while an additional-call opportunity remains. Statuses are ACTIVE and terminal CLOSED, EXPIRED, and CANCELLED; only ACTIVE counts toward the global at-most-one-active-per-student rule, and an earlier ACTIVE enrolment blocks a new term enrolment until terminal. Removal/replacement is a privileged lifecycle correction for CLERK_ADMIN or SUPERUSER. |
| **ThesisAttempt** | Application | Call-level enrolment and defence cycle. Created only by confirmed Registrar enrolment; starts as `ENROLLED`; carries review, approval, expiry, and closure states. |
| **Submission** | Application | The submission record for an attempt. It groups immutable versions and exposes the active version. Once a version is approved for defence, the submission is locked: no further version can be uploaded for that attempt/thesis. |
| **SubmissionVersion** | Application | One immutable uploaded manuscript version: exactly one mandatory PDF, at most one optional auxiliary file, checksums, and review state. No version may be created after the submission is approved. |
| **Approver** | Relationship on the thesis | The teacher advisor in modality A and the teacher tutor in modality B. An external advisor in modality B is annotated but never reviews or approves in the application. In exceptional circumstances, VICEDEAN exercises Academic Administration approval; this does not change the normal approver relation. |
| **Checks** | Application; approver declaration only | Mandatory plagiarism and format check declarations made by the approver for the active submission version before approval. No uploaded report, external reference, or other supporting evidence is required or stored; the declaration record (approver, time, check type, outcome/notes) is the only evidence. Only the current approver may record or alter each declaration, except that in exceptional Academic Administration approval VICEDEAN may record missing declarations; each must record an affirmative passed/no-issue outcome with optional notes, both are required before approval, and clerks cannot record or alter them. |
| **Advisor evaluation** | Application | The approver's rubric application for the submission. It is required for approval and remains private to the approver until the later evaluation-release phase. In exceptional Academic Administration approval, VICEDEAN may complete or record the advisor rubric using the same rules, reusing a valid completed evaluation already recorded by the current approver. |
| **Approved for defence** | Application | The formal state reached when the plagiarism and format check declarations are recorded, the advisor rubric is complete, and the active version is approved for defence: normally by the current approver before the call's submission deadline, or exceptionally by VICEDEAN under Academic Administration approval, including after the deadline or from `EXPIRED` while no later attempt exists. Together with the uploaded version, this is what makes the thesis formally submitted for defence; upload alone is not enough. The attempt becomes `APPROVED_FOR_DEFENCE` and the version is frozen. Once approved, no further submission version can be uploaded for that thesis/attempt. |
| **Submitted for defence** | Application | A thesis is formally submitted for defence only after its manuscript is uploaded and approved for defence, either normally before the call's submission deadline or through exceptional Academic Administration approval under its own policy. An uploaded but unapproved version is not a formal submission for defence. |
| **Exceptional Academic Administration approval** | Application; VICEDEAN decision | VICEDEAN-only reasoned and audited exception allowing an unapproved attempt with an active uploaded version to be approved, including after the deadline or from `EXPIRED` while no later attempt exists for the same thesis/term enrolment. The vice-dean records any missing check declarations and completes/records the advisor rubric using the normal rules, reusing valid current-approver records; the same freeze, dossier, submission lock, and no-reversal rules apply, with the exception and any deadline override recorded in audit. |
| **Private approver notice** | Application | Optional short note from the approver to the committee. It is frozen with the approved version, immutable after approval, with no edit or reopen in Phase 3; it is visible only to the current committee after approval and never to the student. Storage shape and length limit are P3.3 spec details. |
| **Defence dossier** | Read projection and access-grant boundary | The approved manuscript, optional auxiliary file, private approver notice if present, and defence details including the appointment. It never includes the submitted advisor evaluation. |

**Submission deadline.** Each call has a single **submission deadline**,
stored as `DefenceCall.submission_deadline`. A thesis is formally **submitted
for defence** only after its manuscript is uploaded and approved for defence;
normally both must occur before the submission deadline, except that exceptional Academic Administration approval by `VICEDEAN` may approve after the deadline or from `EXPIRED` under the reasoned, audited exception and later-attempt limit. The same deadline governs
attempt expiry and Q-012 additional-call eligibility. There is no separate
approval deadline.

## 2. Phase 2 close-out basis

Phase 2 is accepted and tagged `v0.3.0` at schema head
`0039_topic_request_access`. The accepted evidence is recorded in the
[Phase 2 acceptance record](../phase-2/acceptance.md), and the stable
foundation and constraints for Phase 3 are in the
[Phase 2 handoff note](../phase-2/handoff.md).

The following Phase 2 inputs are not reopened as Phase 2 scope:

- **Q-012** is a named Phase 3 input: set
  `ThesisAttempt.additional_call_eligible_at` at the ordinary
  submission deadline and use it for student
  additional-call visibility instead of the time-only submission-deadline
  check.
- **Q-013** is a named Phase 3 input: adopt `TermEnrolment`, reassess
  `ThesisAttempt` and `ThesisTermOutcome`, enforce global one-active-term-
  enrolment, implement attempt closure and expiry, and add enrolment
  removal/replacement lifecycle corrections.
- **Q-009** (completed-service fairness) remains a Phase 4 obligation.
- **Q-011** (Thesis process workflow style contract) remains a deferred
  Phase 2 detail with no implementation order.
- **`amend-evaluation-time-and-simulation.md`** remains `Proposed` and
  owner-managed. <mark class="revision">D6 keeps it outside all current phases; no design spike, package, or evaluation-clock implementation is authorized now.</mark>

No accepted Phase 2 contract or policy is reopened by this brief.

## 3. Current baseline and gaps

### 3.1 What already exists

| Area | Existing capability | Phase 3 gap |
|---|---|---|
| Academic reference | `AcademicYear`, `Term` with inscription and enrolment windows, `DefenceCall` with ordinary/additional kind, call windows, and `submission_deadline` | Submission deadline enforcement and submission/approval reminders |
| Enrolment and attempts | Standing eligibility decisions, call-scoped enrolment, `ThesisAttempt` with status vocabulary including `APPROVED_FOR_DEFENCE`, `DEFENDED`, `EXPIRED`, `CLOSED`, and `CANCELLED`, `additional_call_eligible_at` field, `ThesisTermOutcome`, late ordinary and additional-call paths | `TermEnrolment` aggregate, global one-active-term-enrolment rule, review/approval/expiry transitions, closure/result hooks, enrolment removal/replacement corrections |
| Student calendar | `GET /me/term-calendar`, My Thesis known dates, workflow panel, and additional-call branch display | Q-012 correction: additional-call visibility must use `additional_call_eligible_at`, not the time-only check; submission/approval status and deadline next actions |
| Committees and scheduling | Committee runs, issues/replacements, appointments, firm appointment pinning, additional-call committee reuse | Submission-based approval gate, appointment interaction when an attempt expires, dossier access tied to the current committee |
| Submission and files | No submission models, file storage port, content-addressed files, download authorization/logging, versioning, or upload UI | `Submission`, `SubmissionVersion`, `FileObject`, durable storage, versions, checksums, authorized downloads, access logging |
| Checks and review | No `CheckResult`, evaluation scheme, rubric, advisor evaluation, or private notice implementation | Mandatory approver check declarations (no supporting evidence required), advisor rubric/evaluation boundary, private notice, approval decision, and replacement-version handling before approval or deadline; no in-app change-request workflow |
| Notifications and worker | Transactional outbox, worker job patterns, recipient consolidation, actor-silent notifications | Submission/approval/expiry templates, reminders, idempotent deadline worker |
| Authorization | Code-defined permission catalogue and object-level checks, including Phase 2 management-read boundaries | Submission, approver, dossier, checks, lifecycle-correction, and evaluation-scheme permission families |
| Frontend | Role shells, thesis workspace, workflow panel, shared drawers/tabs/tables, bilingual CA/EN resources, visual checks | Student submission and version history, approver review queue/form, committee dossier and download views, status/reminder copy |
| Quality and fixtures | Auth matrix, single-degree/DDST E2E paths, migrated-database tests, query-count tests, P2.9 fixture tool, isolated `tfemngr-volume` stack, 320-thesis/224-peak baseline | Submission/approval/expiry scenarios, file durability/backup checks, dossier authorization tests, new projection query-count and volume coverage |

### 3.2 What does not exist

- No `TermEnrolment` table or global one-active-term-enrolment constraint.
  `ThesisAttempt` currently carries both thesis and student/term/call
  references, and `ThesisTermOutcome` is keyed by thesis and term.
- No review, approval, expiry worker, attempt-closure, or result-transition
  enforcement for the existing attempt status vocabulary.
- No `Submission`, `SubmissionVersion`, `FileObject`, `CheckResult`,
  `EvaluationScheme`, `Rubric`, `RubricDimension`, `Evaluation`, private-notice
  storage, submission access grant, or reminder schedule.
- No durable file storage port or content-addressed upload path.
- No submission, approver, committee-dossier, or term-enrolment correction
  permissions, APIs, or UI.
- No evaluation clock boundary; the pending proposal is not implemented.
- No exceptional Academic Administration approval path for an unavailable or non-acting approver.

## 4. Proposed scope

### 4.1 In scope

- **Q-013 term-enrolment lifecycle:** `TermEnrolment` as the
  student–thesis–term aggregate; `ThesisAttempt` as a call-level child;
  global one-active-term-enrolment enforcement; reassessment of
  `ThesisTermOutcome`, eligibility consumption, term calendar, overview reads,
  Registrar actions/corrections, audit, and tests; attempt review, approval,
  expiry, and closure state transitions; result-transition hooks for Phase 4;
  privileged enrolment removal/replacement corrections with reason, expected
  version, audit, no automatic cascade, replacement link when applicable, and
  a pre-committee/pre-appointment limit.
- **Q-012 deadline and calendar correction:** set
  `additional_call_eligible_at` when the ordinary
  submission deadline passes without approval;
  expire unapproved attempts; use that timestamp in
  `StudentTermCalendarRead`, My Thesis, and process displays; hide the
  additional call for an ordinary attempt approved before the
  submission deadline; guard the
  no-ordinary-attempt case. Record reason, timestamp, audit, and notification on expiry; store the deadline instant rather than later worker-run time as the eligibility timestamp; serialize approval and expiry; and expire unapproved additional-call attempts at their own deadline without creating another eligibility flag. `CANCELLED` ordinary attempts receive no new automatic flag while existing field values remain visible; expiry immediately cancels provisional/firm ordinary appointments and blocks further ordinary scheduling; active scheduling runs exclude expired attempts; and pre-Phase-3 past-deadline attempts require explicit owner-approved bounded dry-run/audited backfill.
- **Submission storage and versioning:** `Submission`, immutable
  `SubmissionVersion`, `FileObject` metadata, content-addressed local storage
  behind a storage port, one mandatory PDF and at most one optional auxiliary
  file per version, checksums and durable write ordering, active-version
  selection, previous-version retention, retry/idempotency, authorized
  downloads, and access logging. Replacements are allowed only while the attempt is unapproved and before the submission deadline; once approved, no further version can be uploaded. Invalid uploads create no active version and leave any previous active version unchanged. Archive inspection and antivirus/malware scanning are deferred behind the validation port in Phase 3. Superseded versions are downloadable by the student for their own attempt and by the current approver as read-only history; committee members access only the approved dossier version. There is no hard version-count cap; per-file limits are enforced, aggregate budgets are monitored with capacity warnings, and versions are never automatically deleted.
- **Checks and approver review:** mandatory plagiarism and
  format check declarations by the approver, with the declarations themselves
  as the only evidence and no supporting file, report, or external reference
  required or stored; approver identity resolution; full versioned EvaluationScheme/Rubric/RubricDimension foundation with only advisor rubrics active for undergraduate and master schemes; a mandatory advisor evaluation editable as a draft until approval and then frozen/snapshotted with the approved version; fresh check declarations and advisor evaluation for a new version uploaded before approval; once approved, no other version can be uploaded; administration API+UI for versioned schemes/rubrics with permissions, validation, audit, and version management; optional private approver notice frozen with the approved version and immutable after approval; approval decision, including leaving the version unapproved without an application change-request action or state; approver inbox/queue and student replacement versions before approval or deadline; any change feedback remains private. Only the current approver may record or alter the plagiarism and format check declarations; each must record an affirmative passed/no-issue outcome with optional notes, and approval requires both affirmative declarations for the active submission version. Clerks cannot record or alter check declarations and have no stale/abandoned review intervention or override beyond read-only operational visibility. In exceptional circumstances, `VICEDEAN` may record missing check declarations and complete or record the advisor rubric by exception, reusing valid existing current-approver records, and approve an unapproved attempt with an active version before or after the deadline (including from `EXPIRED` while no later attempt exists for the same thesis/term enrolment), with mandatory reason and audit and the same freeze/lock/dossier/no-reversal effects.
- **Approval, dossier, access, and reminders:** freeze the approved version;
  create the committee defence dossier projection; grant and maintain access
  for current committee members; keep the private notice committee-only and
  the advisor evaluation out of the dossier; queue submission, review,
  approval, expiry, and deadline notifications/reminders. Committee access begins on approval without waiting for a firm appointment; appointment and defence details appear when available; committee replacement revokes old grants and grants the new current member access while preserving history. Exceptional Academic Administration approval uses the same dossier and notification path and records the exception, deadline override, and any post-deadline additional-call eligibility suppression or appointment reconciliation.
- **Lifecycle and deadline interactions:** cancel or reconcile ordinary
  appointments when an attempt expires under the policy decided in D5; preserve
  committee reuse rules for a later additional-call attempt; serialize approval
  and deadline expiry. Cancel any non-terminal ordinary appointment on expiry while preserving committee history and allowing the additional-call committee reuse/replacement rules to run against the new attempt; run the deadline worker as a bounded, idempotent batch safe after late runs or restarts without sending email inside the write transaction. Cancellation is immediate at expiry for provisional or firm appointments, blocks further ordinary scheduling, excludes expired attempts from active scheduling runs, and produces the consolidated expiry/cancellation notification; an unassigned/provisional committee does not delay expiry; pre-Phase-3 past-deadline attempts are excluded from normal worker processing until an explicit owner-approved bounded dry-run/audited backfill runs.
- **Role-specific UI:** student submission/version/history and status view;
  approver review queue, checks, rubric, private notice, and decision view;
  evaluation-scheme/rubric administration screens and version management;
  committee member dossier/download view; status, deadline, and reminder copy;
  Catalan and English resources; 390/1440 px visual coverage.
- **Quality, documentation, and fixtures:** forward-only migrations from
  `0039_topic_request_access` on fresh and populated databases; authorization
  matrix and object-level tests; invariant and concurrency tests; single-degree
  and DDST end-to-end paths; query-count/read-model coverage; fixture/volume
  extension per D7, including mandatory automated thesis-upload concurrency tests; OpenAPI/client; architecture and guides.

### 4.2 Out of scope

- Defence acts, attendance, incidence minutes, committee evaluations, final
  grade calculation, `NP` decisions, result consolidation, honors, grade
  transfer, public thesis directory/KPIs, confidentiality expiry, and
  retention purge/export.
- Direct Registrar's Office integration, automated eligibility decisions,
  corporate OIDC, object-storage production cutover, and the PostgreSQL
  replacement path.
- A general corrections console or arbitrary correction surface; only the
  explicit lifecycle corrections accepted in D1 are in scope. General supervisor/approver substitution, delegation, or clerk review reassignment remains out of scope; only the `VICEDEAN` exceptional Academic Administration approval path is in scope.
- Interactive training simulation, future-state previews, session-scoped time, or a production simulation clock. Evaluation-time work remains outside all current phases by D6; the pending proposal remains `Proposed` with future dev/test-only instance-wide CLI-forward-only constraints.
- Automated plagiarism/format tool integrations; Phase 3
  records only the approver's declarations, with no evidence upload or
  external reference, behind a future adapter boundary. Archive inspection and antivirus/malware scanning are deferred behind the validation port.
- Production-only fixture or test-control routes; fixtures remain development/test tooling and isolated-stack scenarios.

## 5. Draft work packages

| Package | Deliverable | Depends on |
|---|---|---|
| P3.0 Policy record | Record the resolved decisions D1–D7; adopt the Phase 3 detail-control working agreement; seed the detail register; write and approve `plan.md` as the package map and package contracts. Specs are written at package kickoff. | — |
| P3.1 Term-enrolment and attempt lifecycle | `TermEnrolment` aggregate and migration/backfill, global one-active-term-enrolment rule, call-level attempts, review/approval/expiry transitions, closure/result hooks, Q-012 deadline worker/calendar fix, enrolment removal/replacement corrections, post-deadline exceptional approval transition and later-attempt guard, and reassessment of reads/Registrar actions | P3.0 |
| P3.2 Submission storage and versioning | Submission, version, and file models; content-addressed storage port; upload/download API; validation, checksums, durability, idempotent retry/orphan cleanup; active-version-only declarations, validation failures create no active version, replacements only before approval/deadline, approved-submission lock, archive/AV scanning deferred behind validation port, superseded-version download policy, no hard version-count cap, warning-based budgets without automatic deletion, active version and history | P3.0 |
| P3.3 Checks and approver review | Approver plagiarism and format check declarations (no supporting evidence file, report, or external reference; the declaration is the only evidence), full versioned EvaluationScheme/Rubric/RubricDimension foundation with advisor-only active data, mandatory advisor evaluation draft/freeze and fresh per-version review before approval with approved-submission lock against further uploads, scheme/rubric administration API, administrable versions/rubrics, private notice, approver queue/API, approval decision (approved for defence or not), replacement-version handling, and the `VICEDEAN` exceptional Academic Administration approval path with reuse of valid records; no request-changes action, state, notification, or endpoint | P3.1, P3.2 |
| P3.4 Approval, dossier, access, and reminders | Frozen approved version, dossier projection, committee access grants and download logging, notification/reminder worker and templates, deadline-expiry coordination with appointments, including exceptional-approval dossier/notifications and post-deadline eligibility/appointment reconciliation | P3.1, P3.2, P3.3 |
| P3.5 UI and role surfaces | Student submission, approver review, evaluation-scheme/rubric administration UI and version management, committee dossier, status/deadline/reminder views, shared components, bilingual copy, authorization guards, visual checks | P3.2–P3.4 |
| P3.6 Quality, fixtures, and acceptance | Migration/authorization/invariant/E2E/query-count tests, fixture and volume extension per D7, including mandatory automated thesis-upload concurrency tests, 320-thesis small synthetic-file/metadata fixture, targeted per-file-limit tests, and backup/restore checksum verification, OpenAPI/client, architecture and guide updates, acceptance and handoff | P3.1–P3.5 |

P3.1 and P3.2 can start in parallel after P3.0 if D1 and D3 are settled.
P3.3 follows once attempt transitions and version storage are stable. P3.4
depends on review decisions and the expiry policy. UI slices can ship with each
stable API contract, but each screen ships with its API, tests, and CA/EN copy
in the same increment. Package boundaries and interfaces freeze in `plan.md`,
not in this brief.

## 6. Decision agenda

<mark class="revision">The owner decision agenda is resolved and frozen: D1–D5, the D4 exceptional Academic Administration approval addendum, and D7 are accepted; D6 is not activated and remains outside all current phases. Remaining spec-level details are routed to [detail-register.md](detail-register.md) with owners, decide-by milestones, and defaults. The plan is [approved](plan.md).</mark>

**Decision status (draft):**

| Decision | Status |
|---|---|
| D1 Q-013 term-enrolment and attempt lifecycle | Accepted — recommended default; contract details resolved and remaining details routed at P3.1 kickoff |
| D2 Approver rubric and evaluation-scheme boundary | Accepted — recommended default and contract details resolved; remaining details routed at P3.3 kickoff |
| D3 Submission and file policy | Accepted — recommended default and contract details resolved; remaining details routed at P3.2 kickoff |
| D4 Approval, dossier, and visibility policy | Accepted — recommended default and contract details resolved; remaining details routed at P3.3/P3.4 kickoff |
| D4 addendum Exceptional Academic Administration approval | Accepted — `VICEDEAN`-only reasoned/audited exception; checks/rubric recorded by exception with valid records reused; post-deadline/`EXPIRED` allowed until a later attempt exists; same lock, dossier, and no-reversal effects |
| D5 Q-012 deadline worker and expiry behavior | Accepted — recommended default and contract details resolved; remaining details routed at P3.1/P3.4 kickoff |
| D6 Evaluation-time proposal | Not activated — kept outside all phases for now; pending proposal remains `Proposed` with future dev/test-only instance-wide CLI-forward-only constraints |
| D7 Fixtures, performance, and volume scope | Accepted — recommended default and contract details resolved; remaining details routed at P3.6 kickoff |

### D1. Term-enrolment and attempt lifecycle (Q-013)

**Question.** How should `TermEnrolment` relate to `ThesisAttempt`,
`ThesisTermOutcome`, and eligibility, and which lifecycle corrections and
closures belong in Phase 3?

**Decision (2026-12-19): accepted as recommended.**

- Adopt `TermEnrolment` as the explicit student–thesis–term aggregate.
  `ThesisAttempt` becomes a call-level child; the existing status vocabulary is
  kept and enforced.
- One `TermEnrolment` spans the term's ordinary and
  additional-call attempts. An ordinary attempt that expires does not release
  the term-enrolment slot while an additional-call opportunity in the same term
  remains; the `TermEnrolment` becomes terminal after its final attempt or
  opportunity closes.
- Enforce at most one active term enrolment per student across all terms in the
  domain service and database (partial unique constraint).
- `TermEnrolment` has statuses `ACTIVE` and terminal
  `CLOSED`, `EXPIRED`, and `CANCELLED`. Only `ACTIVE` counts toward the global
  constraint; an `ACTIVE` term enrolment from an earlier term blocks a new term
  enrolment for the student until it reaches a terminal status.
- Terminal `TermEnrolment` statuses `CLOSED`,
  `EXPIRED`, and `CANCELLED` release the term-enrolment slot.
- Enrolment removal/replacement is a privileged lifecycle correction under the
  aggregate, separate from inscription and eligibility corrections. It requires
  a mandatory reason, expected version, correction permission, audit entry, no
  automatic cascade, and a replacement link when applicable; it is allowed only
  before a committee or defence appointment exists. The standing eligibility
  right remains. Only `CLERK_ADMIN` and `SUPERUSER` may
  perform it, as a single privileged actor with no four-eyes step.
- Reassess `ThesisTermOutcome`, eligibility consumption, term calendar,
  overview/read models, Registrar actions/corrections, audit, and tests.
- Keep `ThesisTermOutcome` as a separate thesis + term
  outcome with an optional link to the relevant/current `TermEnrolment`; it is
  not reparented by removal/replacement. Phase 4 writes its academic
  outcomes.
- Implement the pre-defence transitions in Phase 3; expose explicit
  result/defence hooks for Phase 4 rather than pretending to consolidate
  results that Phase 4 owns. Phase 3 provides and tests
  hooks for `DEFENDED`, attempt `CLOSED`, `TermEnrolment` closure/slot release,
  and term-outcome recording; Phase 4 owns the defence-act,
  result-consolidation, and end-of-defence-window triggers.

**Details to route at plan/spec or detail register.**

- What are the migration/backfill rules for existing Phase 2 `ThesisAttempt`
  rows, cancelled attempts, re-enrolled attempts, and active rows that might
  conflict with the new global rule?
- What replacement links and visible history are required when a term
  enrolment is removed or replaced, and what happens to a dependent Registrar
  event or existing appointment without cascading eligibility?
- What are the exact field, status, and API names, and
  how do `NO_DEFENCE` and administrative exceptions map to the separate
  `ThesisTermOutcome` after the aggregate change?

### D2. Approver rubric and evaluation-scheme boundary

**Question.** The roadmap places rubrics and evaluation schemes in Phase 4,
while the submission requirement makes checks, an advisor rubric evaluation,
and an optional private notice prerequisites for approval. What is the Phase 3
boundary and where does rubric content come from?

**Decision (2026-12-19): accepted as recommended.**

- Introduce the full versioned `EvaluationScheme` / `Rubric` / `RubricDimension` structure now, with only advisor rubrics active and populated for the undergraduate and master schemes. Committee rubrics, global weights/final calculation, result consolidation, honors, and public results remain Phase 4.
- Reuse the architecture's evaluation-scheme rules where applicable: two
  level-specific schemes (undergraduate and master), rubric dimensions with
  title, description, and weight summing to 100%, two-decimal scores in
  0.00–10.00, exact arithmetic, snapshotted rubric version, and frozen
  evaluation at approval.
- The evaluation scheme remains versioned and historically reproducible. Phase 3 includes an administration API and UI for versioned schemes/rubrics with permissions, validation, audit, and version management.
- A completed advisor evaluation is mandatory for approval. Its draft is editable until approval, then frozen and snapshotted with the approved version. A new version uploaded before approval while the attempt remains unapproved requires fresh plagiarism/format check declarations and a fresh advisor evaluation; earlier values remain history only. Once a version is approved, no other version can be uploaded.
- Keep the advisor evaluation private to the approver until Phase 4's
  act-closure release rule; the committee receives the dossier without it.
- The private approver notice is optional, frozen with the approved version, and immutable after approval with no edit or reopen in Phase 3; it is visible only to the current committee after approval and never to the student.

**Details to route at plan/spec or detail register.**

- Initial scheme/rubric seed content: exact advisor dimension titles, descriptions, weights, and scheme versions for undergraduate and master schemes, plus which Phase 4-only fields remain empty until then.
- Administration workflow details: exact permission split/roles, version publication/activation rules, validation, and audit fields for the scheme/rubric admin API and UI.
- Private-notice storage shape (frozen on the approved version/approval record or a separate immutable entity), length limit, and validation; immutability and visibility are settled.

### D3. Submission and file policy

**Question.** What are the file, version, replacement,
limit, storage, and download rules for a submission?

**Decision (2026-12-19): accepted as recommended.**

- One `Submission` per attempt, with immutable versions; only one version is
  active at a time, and previous versions are retained.
- Each version contains exactly one mandatory PDF manuscript and at most one
  optional auxiliary file (typically ZIP-like). Validate size, media type,
  extension, and single-file/version structure.
- Use a storage port with a local content-addressed volume in Phase 3. Stream
  uploads to a temporary file, hash with SHA-256, `fsync`, atomically rename to
  the content-addressed key, then commit metadata. A success response is
  returned only after both file and metadata are durable. Orphan files are
  garbage-collected; retrying the same upload/checksum is idempotent; integrity
  checks re-hash stored content.
- Per-file limits are configurable inside the architecture's 40 GB manuscript
  and 60 GB auxiliary budgets, with capacity warnings. Aggregate budgets and
  backup/restore coverage include versions and files.
- Downloads always stream through an authorization check and record sensitive
  accesses in the access log. Public paths never expose a private file key.
- Permit a first submission on an `ENROLLED` attempt and
  a revised version at any time while the attempt is active, not yet approved, and before
  the call's submission deadline. The approver
  communicates any required changes privately; no application change-request
  signal is required. Previous versions remain as audit history. Once approved, no other version can be uploaded.
- A new version uploaded before approval requires fresh check declarations and a fresh advisor evaluation; earlier values remain history only.
- Approver check declarations are recorded only against an active submission version, never a draft upload. Validation failures create no active version and leave any previous active version unchanged.
- Archive inspection and antivirus/malware scanning are deferred behind the validation port in Phase 3; size, media-type, extension, and checksum validation remain in scope.
- Superseded versions: the student may view and download their own active and superseded versions; the current approver may view and download the active version and prior versions of the same attempt as read-only history; committee members see and download only the approved dossier version; superseded versions are never exposed to committee, public, or unrelated teachers; all downloads remain authorized and logged.
- No hard version-count cap in Phase 3. Per-file limits are enforced; aggregate 40 GB manuscript / 60 GB auxiliary budgets are monitored with capacity warnings; versions are never automatically deleted.

**Details to route at plan/spec or detail register.**

- Exact allowed auxiliary media types/extensions and exact per-file limits inside the budgets, plus configuration/administration of those limits.
- Capacity-warning thresholds, monitoring cadence, enforcement/response mechanics, and the cleanup schedule for abandoned uploads/orphans.
- Resumable/chunked upload mechanics and exact retry/error-response guarantees; validation error details and draft-upload cleanup behavior consistent with active-version-only declarations.
- Validation-port design for deferred archive inspection/antivirus/malware scanning and its future configuration.

### D4. Approval, dossier, and visibility policy

**Question.** Who approves, what must be recorded, how is
the approve/not-approve outcome handled without an application change-request
workflow, and who can see the dossier, private notice, checks, and
advisor evaluation at each stage?

**Owner direction (2026-12-19).** The approver approves
for defence or does not approve; the application must not provide a
request-changes action. If any change is required, the approver must channel it
by private conversation. The student may submit a revised version before
approval and the submission deadline; no
change-request state, reason field, notification, or endpoint is recorded.
This supersedes the architecture's request-changes flow in §7.9/§8.3; the
corresponding architecture amendment is recorded in architecture revision 19
(2026-12-19).

**Owner direction (2026-12-19) — check evidence.** No
evidence is required for either the plagiarism check or the format check. The
approver's declaration for each check is the only evidence; no uploaded report,
external reference, or other supporting file is required or stored.

**Decision (2026-12-19): accepted as recommended.**

- The approver is the teacher advisor in modality A and the teacher tutor in
  modality B. An external advisor never authenticates, reviews, or approves.
- The approver's declarations of the plagiarism and
  format checks, and a completed advisor rubric evaluation, are required for
  approval. No evidence file, report upload, or external reference is required:
  each approver declaration is the only evidence. Initially the declarations
  are based on manual or external checks; later automation sits behind a
  port. Only the current approver may record or alter the declarations, except under the exceptional Academic Administration approval addendum below; clerks cannot record or alter them. Each declaration must record an affirmative passed/no-issue outcome with optional notes, and approval requires both affirmative declarations for the active submission version.
- The approver approves the active version for defence before the
  submission deadline or leaves it unapproved, except that `VICEDEAN` may approve exceptionally under the addendum below, including after the deadline or from `EXPIRED`.
  No explicit not-approved decision is recorded;
  no clerk administrator or other role may intervene in, reassign, reset, or override a stale or abandoned review;
  there is no request-changes action, reason field, state, or notification
  through the application; required changes are handled privately. When the
  approver does not approve, the attempt remains unapproved (`UNDER_REVIEW`
  while a version is active) until a revised version supersedes it or the
  deadline expires it. Clerks retain read-only operational visibility under existing management-read rules. Approval before the
  submission deadline moves the attempt to
  `APPROVED_FOR_DEFENCE`, freezes the active version, and records the approval
  decision; the thesis is formally submitted for defence only at this point.
- Approval creates the committee's defence dossier: approved manuscript,
  optional auxiliary file, private approver notice if present, and defence
  details including the appointment when available. It excludes the submitted
  advisor evaluation.
- Committee access grants apply to current committee members
  from approval, without waiting for a firm appointment;
  committee replacement revokes the replaced member's access and grants the
  new current member access while preserving logged access history.
  The private notice is committee-only after approval and never visible to the
  student. The advisor evaluation stays private to the approver until the
  appropriate later release point (Phase 4 act closure).
- A new version uploaded before approval requires fresh
  check declarations and a fresh advisor evaluation; earlier values remain
  history only. Approval cannot be reversed or corrected in Phase 3: no other
  version can be uploaded and no privileged reopen/change action exists.
- Notifications follow the notification policy: submission queued for approver
  review; student informed of approval (there is no
  change-request notification because that workflow does not exist);
  committee informed when the dossier is available; all actor-silent and
  consolidated. Reminders are idempotent per entity, event, and deadline.

**Details to route at plan/spec or detail register.**

- Exact check declaration outcome/status vocabulary, field names, notes limits, validation details, and API/UI shape; the recording actor (current approver, with the `VICEDEAN` exceptional path under the addendum), affirmative passed/no-issue requirement, and both-declarations-before-approval rule are settled. No supporting evidence file, report upload, or external reference is required or stored.
- Exact download access-log/audit fields and retention for sensitive manuscript, dossier, and private-notice downloads.
- Exact notification templates, recipient sets, reminder lead times, and escalation rules for Phase 3 acceptance.

### D4 addendum. Exceptional Academic Administration approval

**Question.** What happens when the current approver cannot review or approve a thesis for defence because of illness, leave, conflict of interest, absence, or another contingency?

**Decision (2026-12-19).**

- `VICEDEAN` only, representing Academic Administration, may exercise exceptional approval with a mandatory reason and audit. Clerks, degree coordinators, and superusers do not gain academic approval authority through this path; no general supervisor/approver substitution, delegation, or clerk review reassignment is introduced.
- The exceptional path requires an unapproved attempt with an active uploaded version. It may be used before the deadline and, case by case, after the submission deadline, including on an `EXPIRED` attempt, while no later attempt exists for the same thesis/term enrolment. It cannot approve an attempt with no submission or a `CANCELLED` attempt. If an additional-call attempt already exists, exceptional approval targets that current attempt; the earlier expired attempt cannot be revived to create two approved attempts.
- The vice-dean records both plagiarism and format check declarations and completes or records the advisor rubric using the same affirmative passed/no-issue, optional-note, completeness, scoring, weight, and snapshot rules as normal approval. Existing valid check declarations and a completed advisor evaluation recorded by the current approver on the active version remain valid and are reused; the vice-dean records only what is missing. The exception and actor are recorded on the declarations, evaluation, and approval.
- Exceptional approval freezes the active version, moves the attempt to `APPROVED_FOR_DEFENCE`, creates the committee dossier and access grants, and queues normal approval notifications; the audit records the exception, mandatory reason, actor, previous attempt state, and any deadline override. The same submission lock, no-reversal/no-reopen rule, checklist/notice snapshots, and dossier/visibility rules apply. It counts as formal submission for defence through the exception even when it occurs after the deadline.
- A post-deadline exceptional approval suppresses/clears any unexercised `additional_call_eligible_at` visibility for the approved attempt and reconciles any cancelled appointment; exact field mechanics and scheduling reconciliation are settled in P3.1/P3.4 specs.

**Details to route at plan/spec or detail register.**

- Exact exceptional reason fields/categories and whether any supporting evidence file is allowed; the mandatory reasoned record is settled.
- Handling of a previously drafted private approver notice and whether the vice-dean may attach/complete a private notice under the exceptional path.
- Clearing/suppressing `additional_call_eligible_at` and calendar/process display when an expired ordinary attempt is exceptionally approved with no later attempt.
- Appointment reconciliation when the expired attempt's appointment was already cancelled.
- Notification recipients/templates for exceptional approval and exact permission, API, UI, and test names.

### D5. Q-012 deadline worker and expiry behavior

**Owner direction (2026-12-19).** The submission deadline
and the approved-for-defence deadline are the same deadline, named
**submission deadline**. A thesis is considered formally submitted for defence
only after its manuscript is uploaded and approved for defence, and both must
happen before the submission deadline, except for the exceptional Academic Administration approval path in the D4 addendum.

**Question.** When and how does the submission deadline
trigger expiry, and how does expiry interact with approvals, appointments,
committee reuse, and the student calendar?

**Decision (2026-12-19): accepted as recommended.**

- Use the existing call `submission_deadline` as the
  single submission deadline; no distinct student-submission or
  approver-approval cutoff exists. At the ordinary submission deadline,
  an ordinary attempt that has not reached `APPROVED_FOR_DEFENCE` (for example
  `ENROLLED` or `UNDER_REVIEW`) becomes `EXPIRED`, with reason, timestamp,
  audit, and notification. An uploaded but unapproved
  attempt is not formally submitted for defence and expires at this
  deadline, subject to the later exceptional-approval override and later-attempt limit in the D4 addendum. The worker acts only on `ENROLLED`/`UNDER_REVIEW`; a `CANCELLED` ordinary attempt receives no new automatic `additional_call_eligible_at`, though any existing field value remains visible per Q-012.
- Set the ordinary attempt's `additional_call_eligible_at` to the deadline
  instant (not the later worker run time) so visibility and audit are stable
  even if the worker is delayed. There is no separate additional-call
  eligibility record.
- An ordinary attempt approved before the
  submission deadline remains
  `APPROVED_FOR_DEFENCE`; `additional_call_eligible_at` stays null and the
  student's calendar and workflow display hide the additional call. A student
  with no ordinary attempt gets no additional-call eligibility flag.
- Additional-call enrolment remains a Registrar's Office confirmation that
  creates an additional-call attempt under D1; it is not inferred from the
  flag.
- Handle ordinary appointment/committee state explicitly when an attempt
  expires: immediately cancel any provisional or firm non-terminal ordinary appointment at expiry and block further ordinary scheduling for that attempt; preserve committee history, keep an existing committee available for additional-call reuse/replacement, and exclude the expired attempt from active scheduling runs' new ordinary appointments. An unassigned or provisional committee does not delay expiry. Affected parties receive the consolidated expiry/cancellation notification. Allow the existing additional-call
  committee-reuse and replacement rules to run against the new attempt.
- Serialize approval and deadline processing in the write transaction; a
  server-side comparison against the deadline decides which transition wins.
  The worker is idempotent, repeatable, bounded, and safe if run late or after
  restart.
- Do not silently process attempts whose deadlines passed before Phase 3 deployment: normal worker processing starts from the deployment cutover or excludes pre-Phase-3 attempts until an explicit owner-approved bounded backfill job runs, with a dry-run/report first and an audited apply (scope, batches, idempotency, and notification suppression settled in P3.1/P3.4 specs).
- `StudentTermCalendarRead`, My Thesis, and the process diagram use
  `additional_call_eligible_at`, not `now >= ordinary.submission_deadline`.
  Q-012 test cases include: approved by the deadline hidden; under review, no
  submission, cancelled/expired with eligibility set visible; no ordinary
  attempt guarded. No Phase 2 time-only fallback remains.
- Additional-call submission deadlines expire
  unapproved additional-call attempts without creating a further eligibility
  flag.
- End-of-defence-window attempt closure remains a Phase 4 trigger under the accepted D1 boundary; Phase 3 exposes and tests the hooks only.

**Details to route at plan/spec or detail register.**

- The direction says upload and approval must occur
  before the submission deadline. Confirm the boundary is enforced strictly
  (`approval time < submission deadline`) and that an approval at the exact
  submission deadline is rejected, except for the reasoned `VICEDEAN` exceptional Academic Administration approval path in the D4 addendum; test both explicitly.
- Exact mechanics of the explicit owner-approved bounded backfill job: scope, dry-run/report format, batching, idempotency, audit, and notification suppression.
- Exact expiry-notification recipient details/templates and reminder lead times/escalation, coordinated with the D4 notification contract; deduplication/idempotency across worker restarts is settled.
- Exact appointment-cancellation status transitions/history fields and scheduling-run exclusion mechanics.

### D6. Evaluation-time proposal

**Question.** Should the pending evaluation-time and training-simulation
proposal be brought into Phase 3, and if so how narrowly?

**Decision (2026-12-19): kept outside all phases for now.**

- The
  [`amend-evaluation-time-and-simulation.md`](../pending/amend-evaluation-time-and-simulation.md)
  proposal remains `Proposed` and outside all current phases. No design spike,
  package, implementation, `--at` fixture switch, simulation clock, or training
  capability is authorized now. Phase 3 deadline tests continue using existing
  injectable clock/test patterns and fixture snapshot/anchor probes; D7 assumes
  no evaluation clock for now.
- If revisited later, the owner-recorded constraints are: dev/test instances only with hard environment allowlist and production refusal; one instance-wide evaluation time shared by API and worker domain predicates; no session-scoped time, no training facilities, and no interactive future-state preview; runtime adjustment through a CLI-only persisted shared setting; forward-only monotonic adjustment (`new >= current`), with rewind requiring a fresh instance/reset and fixture re-anchor; and a visible dev banner/server-authoritative `effective_now` with audit marking.
- Sessions, tokens, TOTP, outbox/leases, retries, rate limits, retention, maintenance, backups, metrics, UUIDv7, and model/audit timestamps must stay on real system/monotonic clocks.

**Future design details to settle if promoted.**

- Shared-setting storage, API/worker refresh, and locking/concurrency control for CLI adjustments.
- Whether a CLI advance triggers due domain transitions, the worker's evaluation-time behavior, and audit marker format.
- UI exposure of the dev banner/`effective_now`, reset/re-anchor procedure, and exact in-scope domain predicates.

### D7. Fixtures, performance, and volume scope

**Question.** What fixture, load, and human-verification evidence should Phase
3 acceptance require?

**Decision (2026-12-19): accepted as recommended.**

- Extend the P2.9 fixture tool and isolated volume fixture with
  submission/approval/dossier/expiry scenarios, including single-degree and
  DDST paths, without adding production-only fixture routes. Keep bulk fixture
  insertion isolated as in Phase 2 plan-amend-007.
- Because D6 is not activated, use snapshot scenarios and existing interim time-control probes instead of assuming a `--at` evaluation clock.
- Extend bounded-read and query-count tests for new student, approver, and
  committee dossier projections. Preserve Phase 2 pagination and read-model
  standards; no per-row query fan-out.
- Add authorization, durability, checksum, concurrency, and failure-injection
  tests for storage and deadlines. Include file storage in backup/restore
  verification.
- Keep 390/1440 px visual checks for new role surfaces, and treat a human role
  walk as optional/informal unless the owner orders it formally.
- No new standalone upload/deadline load-benchmark target is added in Phase 3: extend the existing volume fixture and automated volume baseline and rely on targeted concurrency, durability, failure-injection, backup/restore, and bounded-read/query-count tests. `make test-load` remains focused on the existing committee/scheduling benchmarks; add a focused benchmark later only if P3.6 measurements justify it.
- Extend the existing 320-thesis volume fixture with small valid synthetic PDFs, auxiliary files, and stored metadata instead of a separate multi-GB file-size stress profile; exercise configured per-file limit boundaries with targeted synthetic/sparse tests. Acceptance evidence is fixture verification (counts, checksums, metadata), bounded-read/query-count tests, concurrency/durability/failure-injection tests, and backup/restore checksum verification; exact numeric timing/query thresholds are set at P3.6 kickoff from the measured baseline.
- Phase 3 acceptance does not require a formal human role walk or a mandated manual walk-script update; keep the automated fixture scenario catalogue/coverage current as scenarios are added, and keep any human walk optional/informal using the fixture stack unless a formal walk is separately ordered.
- Automated thesis-upload concurrency tests are mandatory Phase 3 acceptance evidence in the normal fast integration suite: concurrent uploads racing to create/replace the active version yield exactly one winner and stale/conflict failure with no duplicate versions/files/outbox events; concurrent idempotent retries with the same checksum/key yield one durable result and no orphan, and identical content uploaded concurrently to the content-addressed store stays safe; upload/replacement racing with approval or deadline expiry/worker respects the approved-submission lock and serialization and never creates an active version after approval/deadline/expiry; failed file or metadata commits under concurrency create no active version and leave the previous active version unchanged, with orphan cleanup and integrity rehash correct; validation bounds and single-mandatory-PDF/optional-auxiliary structure hold under concurrency; the suite runs on SQLite and is included in PostgreSQL portability coverage where practical.

**Details to route at plan/spec or detail register.**

- Exact numeric bounded-read/query-count and volume thresholds from the P3.6 measured baseline.
- Fixture file generation, cleanup/reset, checksum verification, metadata shapes, synthetic content, and isolated-volume lifecycle mechanics.
- Exact per-file-limit boundary test mechanics (sparse/generated fixtures).
- Exact scenario names and single-degree/DDST coverage matrix in the P2.9/volume fixtures.
- Benchmark target details only if later P3.6 measurements justify an amendment.
- Catalogue/script wording if a later optional or formal human walk is requested.

## 7. Phase 2 carry-over and pending proposals

| Item | State | Handling in Phase 3 |
|---|---|---|
| Q-012 additional-call visibility | Deferred Phase 2 input | Owned by D5 and P3.1: set and use `additional_call_eligible_at`; no Phase 2 fallback |
| Q-013 `TermEnrolment` lifecycle | Deferred Phase 2 input; policy and vocabulary recorded | Owned by D1 and P3.1: aggregate, transitions, global invariant, corrections, reads, tests |
| Phase 2 §16 obligation for Phase 3 | Committed by the Phase 2 design | Implement submission/approval, `APPROVED_FOR_DEFENCE`, submission deadline expiry, deadline worker, and Q-012 hand-off tests |
| Q-009 fairness rework | Deferred to Phase 4 | Not in Phase 3; preserve interim committee policy and projection contract |
| Q-011 Thesis process workflow style contract | Deferred Phase 2 detail; no order | Do not start unless the owner separately orders it; preserve current panel states |
| [Evaluation-time proposal](../pending/amend-evaluation-time-and-simulation.md) | Proposed; owner-managed | D6 keeps it outside all current phases; no spike or package is authorized. Future dev/test-only instance-wide CLI-only forward-monotonic constraints are recorded for later review. |
| Later-phase scope | Defence acts, evaluations, results, honors, public directory, retention, OIDC, object storage, PostgreSQL | Not reopened by Phase 3 |

## 8. Candidate data model

| Entity | Purpose | Key constraints to settle |
|---|---|---|
| `TermEnrolment` (new) | Student–thesis–term registration aggregate that owns the active term enrolment slot and related attempts | Student, thesis, term, statuses ACTIVE/CLOSED/EXPIRED/CANCELLED, version; at most one ACTIVE term enrolment per student globally (partial unique); one TermEnrolment owns the term's ordinary and additional-call attempts; ordinary attempt expiry does not release the slot while an additional-call opportunity remains; terminal after the final attempt/opportunity closes; removal/replacement links/history, CLERK_ADMIN/SUPERUSER single actor, reason/expected version/audit/no cascade; an earlier ACTIVE term enrolment blocks a new term enrolment until terminal. |
| `ThesisAttempt` (existing, reassessed) | Call-level enrolment and defence cycle beneath a term enrolment | Link to `TermEnrolment`; preserve unique `(thesis, term, call)` and active-attempt rules within the revised aggregate; transition timestamps/reasons; status vocabulary already exists; result/defence hooks; migration backfill; exceptional `VICEDEAN` approval transition from `UNDER_REVIEW` after deadline or `EXPIRED` to `APPROVED_FOR_DEFENCE` while no later attempt exists, with reason/audit and deadline-override record; ordinary deadline expiry records reason/timestamp/audit/notification and sets `additional_call_eligible_at` to the deadline instant; approved-before-deadline ordinary attempts keep it null and hide the additional call; no separate eligibility record; `CANCELLED` ordinary attempts receive no new automatic flag while existing flags remain visible; expiry immediately cancels provisional/firm ordinary appointments and excludes expired attempts from active scheduling runs. |
| `ThesisTermOutcome` (existing, reassessed) | Term-level academic outcome | Keep the authoritative outcome per thesis and term (existing unique key) with an optional link to the relevant/current TermEnrolment; preserve PENDING/EVALUATED/NO_DEFENCE/ADMINISTRATIVE_EXCEPTION semantics and Phase 4 hand-off; not reparented by removal/replacement; exact NO_DEFENCE/administrative mapping in P3.1 spec. |
| `Submission` (new) | Submission for an attempt, grouping immutable versions and active-version selection | One submission per attempt or agreed shape; active version pointer/constraint; status derivation; version/optimistic concurrency rules; locked against further version uploads once approved. |
| `SubmissionVersion` (new) | Immutable manuscript version with one mandatory PDF and optional auxiliary file | Monotonic version number per submission; immutable file references; one active; state/transition history; review/approval links; previous versions retained; no version may be created after approval; replacements allowed only while unapproved and before the deadline; validation failures create no active version; student downloads own active/superseded versions; current approver downloads active and prior versions as read-only history; committee downloads approved dossier version only; no hard version-count cap and no automatic deletion. |
| `FileObject` (new) | Stored file metadata and durable content reference | Content-addressed key, SHA-256 checksum, byte size, content type, original name, uploader, timestamps, storage backend/status; integrity and access logging; no binary content in the database; validation port retained; archive inspection/AV scanning deferred in Phase 3. |
| `CheckResult` (new) | Approver declaration of a plagiarism or format check result | Version-scoped, check type (`PLAGIARISM`/`FORMAT`), declared by the current approver, declared timestamp, outcome/status, optional notes; no evidence file, report, or external reference field; recorded only against an active submission version, never a draft upload; mandatory before approval; only the current approver may record or alter declarations, except that `VICEDEAN` may record missing declarations during exceptional Academic Administration approval; each must record an affirmative passed/no-issue outcome with optional notes; both affirmative declarations are required before approval; clerks cannot record or alter them; exception records actor, reason, and deadline override; valid existing current-approver records remain reusable; correction/supersession rules |
| `EvaluationScheme` / `Rubric` / `RubricDimension` (new, full versioned structure with advisor-only active data) | Versioned level-specific evaluation schemes, advisor rubrics, and rubric dimensions; full structure introduced in Phase 3 with only advisor rubrics active/populated for undergraduate and master schemes | Two levels; dimension title/description/weight summing to 100%; scores two-decimal 0.00–10.00; snapshot/version immutability; administration API+UI with permissions, validation, audit, and version management; initial seed content and administration workflow details in P3.3 spec; committee rubrics, global weights/final calculation, honors, and results remain Phase 4. |
| `Evaluation` (new, Phase 3 advisor-only scope) | Private advisor/approver evaluation of a submission version; mandatory for approval | Draft editable until approval, then frozen/snapshotted with the approved version; rubric snapshot and scores; exact arithmetic; computed advisor note; version/approval link; a new version uploaded before approval requires a fresh evaluation and fresh check declarations, with earlier values history only; once approved, no other version can be uploaded; visibility limited to approver until Phase 4 release. In exceptional Academic Administration approval, `VICEDEAN` may complete or record the advisor rubric under the same rules, reusing a valid completed current-approver evaluation; audit marks the exception. |
| `PrivateApproverNotice` (new, shape per D4) | Optional committee-only notice from the approver | Frozen with the approved version; immutable after approval with no edit or reopen in Phase 3; visible only to current committee after approval; never student-visible; storage shape/length limit/validation in P3.3 spec. |
| `SubmissionAccessGrant` (new) | Access entitlement for a committee member to an approved submission/dossier | Created on approval for current committee; access begins on approval without waiting for a firm appointment; committee replacement revokes the replaced member's grant and creates a new grant for the current member while preserving grant/revocation and access-log history; download authorization; sensitive-read logging |
| `ExceptionalApproval` (new) | Exceptional Academic Administration approval record for an attempt/version | `VICEDEAN` actor, mandatory reason, active submission version, previous attempt state (including `EXPIRED`), deadline-override flag/time, original-approver context, audit reference; same freeze/lock/dossier/no-reversal effects; no general substitution/delegation; exact fields in P3.3 spec. |
| `ReminderSchedule` (new use) | Idempotent time-based reminder derived from the deadline and current state | Entity/event/deadline dedupe key; status/sent timestamps; worker ownership; actor-silent and consolidated delivery |

No separate additional-call eligibility record is introduced: Q-012 continues
to use `ThesisAttempt.additional_call_eligible_at`. The read projections for
the student workspace, approver queue, and committee dossier are derived from
the domain records and must not duplicate mutable state. Exact field names,
table prefixes, and migration order are settled in `plan.md` and package
specs.

## 9. Workflows

### 9.1 Term-enrolment lifecycle and corrections (Q-013)

1. A Registrar confirmation for ordinary, late ordinary, or additional
   enrolment resolves the student, thesis, term, and call.
2. If the student has another `ACTIVE` term enrolment, the command is rejected under the global one-active rule. Otherwise the active `TermEnrolment` is created or resolved for the student–thesis–term, and the call-level `ThesisAttempt` is created idempotently with the linked `RegistrarEvent`. Ordinary and additional-call attempts share the same `TermEnrolment` for the term; ordinary attempt expiry does not release the slot while an additional-call opportunity remains.
3. Standing eligibility remains a separate standing fact and is not rewritten
   by a lifecycle correction. Eligibility consumption
   reads are reassessed in P3.1 while preserving historical eligibility
   reads.
4. Attempt transitions through submission are handled by the lifecycle
   service:
   - manuscript submission moves `ENROLLED` to `UNDER_REVIEW`;
   - a revised version uploaded by the student while
     unapproved stays in `UNDER_REVIEW` and supersedes the previous active
     version; there is no request-changes transition or state;
   - approval before the submission deadline
     moves to `APPROVED_FOR_DEFENCE` and freezes the approved version; once approved, no further submission version can be uploaded for that thesis/attempt and no approval reversal/reopen exists in Phase 3;
   - exceptional Academic Administration approval by `VICEDEAN` may move `UNDER_REVIEW` after the deadline or `EXPIRED` to `APPROVED_FOR_DEFENCE` while no later attempt exists for the same thesis/term enrolment, with mandatory reason/audit and the same freeze/lock/no-reversal effects;
   - a submission deadline passed without
     approval moves to `EXPIRED`;
   - an EXPIRED ordinary attempt leaves the `TermEnrolment`
     ACTIVE while an additional-call opportunity remains; the `TermEnrolment`
     reaches CLOSED, EXPIRED, or CANCELLED after its final attempt or
     opportunity closes and then releases the slot;
   - cancellation and re-enrolment correction preserve existing history and
     record the correction event.
5. Privileged enrolment removal/replacement requires a reason, expected
   version, permission, and audit. The service revalidates all invariants and
   refuses the operation if a committee or defence appointment exists for the
   affected scope. It does not cascade to eligibility or inscription. When a
   replacement is recorded, the new record links to the replaced one and both
   remain in history. Only `CLERK_ADMIN` and `SUPERUSER`
   may perform it, as a single privileged actor with no four-eyes step.
6. Phase 3 exposes and tests hooks for `DEFENDED`,
   attempt `CLOSED`, `TermEnrolment` closure/slot release, and term-outcome
   recording. Phase 4 owns the defence-act, consolidated pass/fail/`NP`, and
   end-of-defence-window triggers; Phase 3 does not record evaluation results.
   `ThesisTermOutcome` remains a separate thesis + term outcome with an optional
   link to the relevant/current `TermEnrolment`.

### 9.2 Submission storage and versioning

1. The student selects an active attempt and uploads a manuscript PDF plus an
   optional auxiliary file through the authenticated multipart API.
2. The API authenticates and authorizes the upload, streams files to temporary
   storage, validates structure/size/type, computes SHA-256, and follows the
   durable write order: write and `fsync` the file, rename to the
   content-addressed key, then commit the metadata in one database transaction. Validation failures create no active version and leave any previous active version unchanged; archive inspection and antivirus/malware scanning are deferred behind the validation port.
3. Success creates an immutable `SubmissionVersion` and makes it the active
   version; a failed file write leaves no active version and a failed database
   commit leaves an orphan eligible for cleanup. Retrying the same upload and
   checksum is idempotent.
4. Submission records an outbox event for approver review; duplicate or
   replayed uploads do not duplicate notifications or versions.
5. The student can view their attempt status, active version, prior versions,
   and deadline next action. Downloads of manuscript/auxiliary files check
   ownership/relationship authorization and record the access. The student may download their own active and superseded versions; the current approver may download the active version and prior versions of the same attempt as read-only history; committee members may download only the approved dossier version.
6. A revised version uploaded while the attempt is
   unapproved and before the submission deadline
   follows the same durable path, supersedes the previous active version, and
   keeps the attempt in `UNDER_REVIEW`; previous versions remain immutable and
   review/approval state is attached to the version as settled in D4. The
   approver's change feedback happens privately and is not recorded as a change
   request. Once the active version is approved, any further upload is rejected; no other version can be created for that thesis/attempt.

### 9.3 Checks and approver review

1. The approver queue lists submissions awaiting review only for active
   versions where the signed-in teacher is the current approver for the
   thesis.
2. The approver declares the mandatory plagiarism and
   format checks for the active version; no supporting evidence file, report,
   or external reference is required and the declaration itself is the only
   evidence. Only the current approver may record or alter these declarations, except under the exceptional Academic Administration path in step 6; clerks cannot record or alter them. Each declaration must record an affirmative passed/no-issue outcome with optional notes. The approver then completes the advisor rubric evaluation and
   optionally writes the private notice.
3. Validation enforces approver identity (teacher advisor in modality A or
   teacher tutor in modality B; external advisors never act), active version,
   mandatory plagiarism and format check declarations
   from the current approver (or `VICEDEAN` under exceptional approval), both recording an affirmative passed/no-issue outcome, with no evidence upload or reference
   requirement, complete rubric dimensions, weight/score rules, and
   deadline state. Declarations are accepted only against an active submission version, never a draft upload.
4. The approver either approves the active version for
   defence or leaves it unapproved; there is no application request-changes
   action or state. Any required changes are channelled privately:
   - approve is accepted only before the
     submission deadline, moves the attempt to
     `APPROVED_FOR_DEFENCE`, freezes the approved version and its
     checks/evaluation/notice, and invokes the dossier/access path; approval locks the submission: no other version can be uploaded and no reversal/reopen action exists in Phase 3;
   - if the approver does not approve, no change-request
     reason, state, or notification is recorded; no explicit not-approved decision is recorded and the attempt remains `UNDER_REVIEW` while an active version is unapproved; no clerk administrator or other role may intervene in, reassign, reset, or override a stale or abandoned review; clerks retain read-only operational visibility under existing management-read rules; the student may upload a
     revised version before approval and the
     submission deadline, and otherwise the
     attempt remains unapproved until expiry;
   - after the submission deadline, normal approver approval is
     rejected and the deadline worker owns expiry under D5; exceptional Academic Administration approval follows step 6.
5. Optimistic versions protect concurrent review actions, worker expiry, and
   replacement/authorization changes; stale requests fail against the current
   state.
6. Exceptional Academic Administration approval:
   - only `VICEDEAN` with a mandatory reason and audit may perform the exceptional checks/rubric/approval path;
   - requires an unapproved attempt with an active uploaded version; may be used before the deadline and case by case after it, including on `EXPIRED`, while no later attempt exists for the same thesis/term enrolment; not allowed with no submission or on `CANCELLED`; if an additional-call attempt exists, exceptional approval targets that current attempt;
   - reuses valid current-approver check declarations and a completed advisor evaluation on the active version; the vice-dean records only missing declarations and completes/records the rubric using the same affirmative passed/no-issue, optional-note, completeness, weight, exact-arithmetic, and snapshot rules;
   - freezes the active version, moves the attempt to `APPROVED_FOR_DEFENCE`, creates/refreshes the dossier and access grants, queues normal approval notifications, and records the actor, reason, previous attempt state, exception, and deadline override in audit; the same submission lock, no-reversal/no-reopen, notice, and visibility rules apply;
   - post-deadline approval suppresses/clears any unexercised `additional_call_eligible_at` visibility for the approved attempt and reconciles a cancelled appointment per the P3.1/P3.4 specs; no general supervisor substitution, delegation, or clerk reassignment is introduced.

### 9.4 Approval, dossier, access, and reminders

1. A successful approval creates or refreshes the dossier projection for the
   attempt's current committee and grants each current committee member access
   to the approved manuscript, optional auxiliary file, private approver
   notice if present, and available defence details. Access begins on approval and does not wait for a firm appointment; appointment and defence details appear when available.
2. The dossier never contains the submitted advisor evaluation. The private
   notice is visible only to the committee and never to the student; the
   advisor evaluation remains approver-private until the Phase 4 release
   rule.
3. Downloads stream through authorization checks and are recorded in the
   sensitive-read log. Committee replacement revokes old committee access and
   grants the new member access while preserving audit history.
4. The outbox queues the localized student approval notification and committee
   dossier availability notification in the approval transaction. Worker
   delivery uses the existing retry/idempotency/recipient-consolidation rules
   and never emails the actor who performed the action. Exceptional Academic Administration approval uses the same dossier, access-grant, notification, and audit path, with the exception and deadline override recorded; post-deadline approval suppresses/clears additional-call eligibility visibility and reconciles any cancelled appointment per spec.
5. Reminder scheduling is idempotent per entity, event, and deadline. Reminder
   categories and lead times are resolved by D4/D5 and must not duplicate
   messages after worker restarts or replayed events.

### 9.5 Deadline worker and Q-012 additional-call visibility

1. The worker evaluates submission deadlines
   using the server clock and processes due attempts in a bounded, idempotent
   batch; it is repeatable and safe if run late or after restart.
2. For each ordinary attempt at the ordinary
   submission deadline:
   - if the attempt is `APPROVED_FOR_DEFENCE`, leave it approved and do not set
     `additional_call_eligible_at`;
   - if the attempt is `ENROLLED` or `UNDER_REVIEW`,
     expire it, record the reason, timestamp, audit, and notification, cancel immediately any provisional or firm non-terminal ordinary appointment, block further ordinary scheduling and exclude the expired attempt from active scheduling runs' new ordinary appointments, while preserving committee history and allowing the additional-call committee reuse/replacement rules to run against the new attempt; an unassigned or provisional committee does not delay expiry; affected parties receive the consolidated expiry/cancellation notification, and set `additional_call_eligible_at` to the deadline
     instant (not the later worker-run time); the owning `TermEnrolment` remains
     `ACTIVE` while an additional-call opportunity in the same term remains
     and becomes terminal only after its final attempt or opportunity
     closes;
   - if the attempt is `CANCELLED`, leave its state and flag unchanged: do not create a new `additional_call_eligible_at`; any existing field value remains visible per Q-012;
   - if no ordinary attempt exists, set no flag for that student.
3. Approval and expiry serialize against the same attempt version/deadline
   check so only one transition commits.
4. `StudentTermCalendarRead`, My Thesis, the workflow panel, and next-action
   copy use `additional_call_eligible_at` and the resulting attempt states;
   they no longer infer additional-call visibility from the deadline time
   alone. This includes the Q-012 cases for approved, under review,
   no submission, cancelled/expired with eligibility set, and no ordinary
   attempt. Approved-before-deadline ordinary attempts keep a null flag and hide the additional call, and no Phase 2 time-only fallback remains.
5. Additional-call enrolment remains a Registrar confirmation that creates the
   additional-call attempt; committee reuse follows the existing Phase 2 rules.
   At the additional call's own submission deadline,
   an unapproved additional attempt expires without creating another
   eligibility flag.
6. Expiry notifications and reminders are queued in the same transaction or
   per the agreed worker policy, never with real email inside the write
   transaction; expiry notifications follow the actor-silent, consolidated notification policy and remain idempotent per entity/event/deadline across worker restarts.
7. Post-deadline exceptional approval of an `EXPIRED` ordinary attempt while no later attempt exists records the override and suppresses/clears the unexercised `additional_call_eligible_at` visibility with audit; if a later additional-call attempt exists, exceptional approval targets that current attempt instead.
8. Deployment/backfill: normal worker processing starts from the deployment cutover or excludes attempts whose deadlines passed before Phase 3; those pre-Phase-3 past-deadline attempts are processed only through an explicit owner-approved bounded backfill job with a dry-run/report first and audited apply. Scope, batching, idempotency, and notification suppression are settled in P3.1/P3.4 specs.

## 10. Authorization proposal

| Actor | Proposed Phase 3 responsibilities |
|---|---|
| `STUDENT` | View and manage own term enrolment/attempt status and submission; upload permitted versions only while unapproved and before the submission deadline; never after approval; download own active and superseded versions; see own status, deadlines, and notifications; never see private notice, checks, advisor evaluation, or another student's data |
| `TEACHER` (approver) | View submissions for theses where currently advisor (modality A) or tutor (modality B); record affirmative passed/no-issue check declarations (current approver; optional notes; `VICEDEAN` exception under the D4 addendum); complete advisor rubric and private notice; approve before deadline or leave unapproved, with no request-changes action (change feedback is private); download the active version and prior versions of the same attempt as read-only history for review |
| `TEACHER` (committee member) | After approval, read the defence dossier for theses where currently a committee member; download only the approved dossier version with logged access; never see superseded versions, the advisor evaluation or another committee's dossier |
| `CLERK_PLAIN` | View operational submission/attempt status needed for support; exact read surface to be settled; no private evaluation or dossier editing |
| `CLERK_ADMIN` | Same as plain clerk plus term-enrolment removal/replacement lifecycle corrections; configuration/administration within permission rules; no bypass of invariants; no check declaration recording or alteration and no intervention, reassignment, reset, or override of stale/abandoned reviews |
| `VICEDEAN` | Read-only oversight of status/deadlines where already authorized by management-read rules; plus exceptional Academic Administration submission approval: record missing check declarations, complete/record the advisor rubric by exception, and approve an unapproved attempt with an active version before or after the deadline (including `EXPIRED` while no later attempt exists), with mandatory reason and audit; no normal approver powers, general supervisor substitution, delegation, or clerk review reassignment |
| `DEGREE_COORDINATOR` | Existing degree-scoped oversight reads only; no new operative submission powers |
| `SUPERUSER` | Audited privileged corrections/overrides within invariants; no ungoverned bypass; lifecycle correction permission per D1 |
| External advisor | No account, no review/approval, no submission access; optionally receives configured non-application notifications only |

Draft permission families:

```text
SUBMISSION_READ_SELF, SUBMISSION_UPLOAD, SUBMISSION_DOWNLOAD_SELF
SUBMISSION_APPROVER_READ, SUBMISSION_REVIEW, CHECK_RECORD, SUBMISSION_APPROVE
SUBMISSION_EXCEPTIONAL_APPROVAL                    # VICEDEAN only; includes missing checks and advisor rubric by exception
SUBMISSION_DOSSIER_READ, SUBMISSION_DOSSIER_DOWNLOAD
TERM_ENROLMENT_READ, TERM_ENROLMENT_CORRECTION
EVALUATION_SCHEME_READ, EVALUATION_SCHEME_WRITE   # D2 includes admin API + UI
```

D2 includes an evaluation-scheme/rubric administration API and UI; exact role split, version-publishing workflow, validation, and audit fields are settled in the P3.3 spec.

Names are provisional; `plan.md` freezes the authoritative permission list and
role matrix. Object-level checks are required on every endpoint, including
current approver relation, current committee membership, active access grant,
version ownership, and tenant-free single-school scope. Existing Phase 2
management-read restrictions remain in force and are not widened by Phase 3.

## 11. API surface (candidate)

The architecture examples are extended with version, dossier, correction, and
download boundaries. Exact resource shapes and action names freeze in the
package specs; every mutation uses the existing authentication/CSRF/origin,
optimistic-version, audit, and outbox conventions.

```text
GET  /attempts/{attempt_id}/submission
POST /attempts/{attempt_id}/submissions          # multipart: manuscript PDF + optional auxiliary
GET  /submissions/{submission_id}
GET  /submission-versions/{version_id}
GET  /submission-versions/{version_id}/files/{file_kind}
POST /submission-versions/{version_id}/checks
POST /submission-versions/{version_id}/approver-review
POST /submission-versions/{version_id}/approve
POST /submission-versions/{version_id}/exceptional-approval # VICEDEAN only; mandatory reason; records missing checks/evaluation or reuses valid records

GET  /approver/submissions                       # bounded, filtered approver queue
GET  /me/term-calendar                           # updated Q-012 semantics
GET  /theses/{thesis_id}/term-enrolments         # read history/scoped enrollment records
GET  /term-enrolments/{term_enrolment_id}
POST /term-enrolments/{term_enrolment_id}/remove
POST /term-enrolments/{term_enrolment_id}/replace

GET  /defence-appointments/{appointment_id}/dossier
GET  /defence-appointments/{appointment_id}/dossier/files/{file_kind}
GET  /submission-versions/{version_id}/access-log # authorized oversight/audit read

GET  /evaluation-schemes
GET  /evaluation-schemes/{scheme_id}
POST /admin/evaluation-schemes
```

- Multipart uploads stream to the API and never to a public path.
- Downloads stream through an authorization check and record access.
- Approver check declaration recording, rubric
  save/submit, approval, version replacement, and lifecycle corrections are
  explicit action commands with expected versions/`If-Match` and idempotency
  keys where retryable. There is no request-changes endpoint or action. Once a submission version is approved, uploads and version-replacement commands are rejected; no approval-reversal or reopen endpoint exists. Exceptional Academic Administration approval is a `VICEDEAN`-only command requiring a mandatory reason and recording or reusing checks/evaluation; exact resource shape freezes in the P3.3 spec.
- Lists are bounded and paginated with explicit filters; no full-scope Python
  processing or per-row query fan-out.
- Errors use RFC 9457 problem details and stable codes; OpenAPI and the
  generated TypeScript client stay in sync.
- The deadline worker runs as an internal worker job; any operator-triggered
  diagnostic or backfill path, if accepted, must be separately authorized and
  audited rather than a public arbitrary-clock endpoint.

## 12. Invariants and test focus

The invariants below are proposed and become the phase contract only when the
decision agenda is resolved and `plan.md` is approved.

### 12.1 Invariants

- A student has at most one `ACTIVE` `TermEnrolment` across all terms; a call-level `ThesisAttempt` cannot exist without its owning term enrolment; one attempt exists per thesis, term, and call as preserved from Phase 2. Only `ACTIVE` counts toward the constraint; an `ACTIVE` term enrolment from an earlier term blocks a new one until terminal.
- Terminal `TermEnrolment` statuses `CLOSED`, `EXPIRED`, and `CANCELLED` release the active term-enrolment slot. One `TermEnrolment` owns the term's ordinary and additional-call attempts; an expired ordinary attempt does not release the slot while an additional-call opportunity remains, and the `TermEnrolment` becomes terminal after its final attempt or opportunity closes. No partial mechanism is left for later phases.
- Enrolment removal/replacement is privileged, reasoned, versioned, audited,
  refused after a committee or appointment exists, never cascades to
  eligibility/inscription, and preserves a replacement link and history. Only `CLERK_ADMIN` and `SUPERUSER` may perform it, as a single privileged actor with no four-eyes step.
- Standing eligibility remains a separate standing fact, is never silently
  rewritten by an enrolment correction, and its consumption reads follow D1
  with historically accurate reassessment.
- `ThesisTermOutcome` remains keyed by thesis and term with an optional link to the relevant/current `TermEnrolment`; it is not reparented by removal/replacement, and Phase 4 records its academic outcomes. Phase 3 exposes post-defence hooks only; Phase 4 owns the defence-act, result-consolidation, and end-of-defence-window triggers.
- A submission version is immutable and belongs to exactly one attempt; it has
  exactly one mandatory PDF manuscript and at most one optional auxiliary
  file; only one version is active; previous versions remain available for
  audit. Once the active version is approved for defence, the submission is locked: no other version can be uploaded for that thesis/attempt, and no approval reversal or reopen exists in Phase 3.
- File writes are durable before metadata commit; checksums are verified on
  write and integrity checks; retries with the same checksum are idempotent;
  failed writes create no active version and leave safe retry/cleanup. Validation failures also create no active version and leave any previous active version unchanged. Archive inspection and antivirus/malware scanning are deferred behind the validation port in Phase 3.
- The student can submit only under the permitted attempt state/window and
  before the call submission deadline, and may
  upload a revised version while the attempt remains unapproved and before
  that submission deadline; the approver is the
  current teacher advisor in modality A or teacher tutor in modality B;
  external advisors never authenticate or approve. Exceptional Academic Administration approval is the only alternative approval authority: `VICEDEAN` only, with mandatory reason and audit, no general supervisor substitution, delegation, or clerk reassignment.
- Approval requires the current approver's plagiarism
  and format check declarations (the declarations themselves are the only
  evidence; no supporting evidence file, report, or external reference is
  required or stored) and a complete advisor rubric evaluation; scores
  are two-decimal 0.00–10.00, weights sum to 100%, arithmetic is exact, and
  rubric versions are snapshotted. The advisor evaluation is mandatory for approval, editable as a draft until approval, then frozen and snapshotted with the approved version; a new version uploaded before approval requires fresh declarations and a fresh advisor evaluation, with earlier values retained as history only. Once approved, no other version can be uploaded. Check declarations are accepted only against an active submission version, never a draft upload. Only the current approver may record or alter check declarations, except that `VICEDEAN` may record missing check declarations and complete/record the advisor rubric during exceptional Academic Administration approval, reusing valid existing current-approver records; each declaration must record an affirmative passed/no-issue outcome with optional notes, and approval requires both affirmative declarations for the active version; clerks cannot record or alter them.
- Approval freezes the active version and normally must occur
  before the submission deadline. Exceptional Academic Administration approval by `VICEDEAN` may approve an unapproved attempt with an active version before or after the deadline, including from `EXPIRED`, only while no later attempt exists for the same thesis/term enrolment; if a later attempt exists, the exception targets that attempt. It records reason, exception, previous state, and deadline override in audit and applies the same freeze, dossier, access-grant, submission-lock, and no-reversal rules. A thesis is formally submitted for defence
  only after its manuscript is uploaded and approved (normally before this deadline or through the exceptional path); upload alone is not formal submission for defence, and an uploaded but
  unapproved attempt expires at this deadline. Normal approval and expiry serialize
  so only one wins; exceptional post-deadline approval reconciles any expiry, additional-call eligibility, and appointment state per spec.
- The application has no request-changes action, reason
  field, state, notification, or endpoint. If the approver does not approve,
  the attempt remains unapproved until the student uploads a revised version
  before approval and submission deadline or the
  attempt expires; private change feedback is not recorded in the application. No separate not-approved decision is recorded; the attempt remains `UNDER_REVIEW` while an active version is unapproved. No clerk administrator or other role may intervene in, reassign, reset, or override a stale or abandoned review; clerks retain read-only operational visibility under existing management-read rules.
- Approval creates the defence dossier only for the current committee; the
  dossier contains the approved manuscript, optional auxiliary file, private
  notice if any, and defence details, and never the advisor evaluation. The
  private notice is never visible to the student; the advisor evaluation stays
  approver-private until the Phase 4 release gate. The private notice is optional, frozen with the approved version, and immutable after approval with no edit or reopen in Phase 3; it is visible only to the current committee after approval. Committee access begins on approval without waiting for a firm appointment; appointment and defence details appear when available; committee replacement revokes the old grant and grants the new current member while preserving logged history.
- The full versioned `EvaluationScheme` / `Rubric` / `RubricDimension` structure exists in Phase 3 with only advisor rubrics active for undergraduate and master schemes. Scheme/rubric versions are historically immutable; the administration API and UI support versioned management with permissions, validation, and audit. Committee rubrics, global weights/final calculation, honors, and public results remain Phase 4.
- Downloads are always authorized and sensitive accesses are logged; committee
  replacement updates access without rewriting history. Superseded versions are downloadable by the student for their own attempt and by the current approver as read-only history; committee members download only the approved dossier version; superseded versions are never exposed to committee, public, or unrelated teachers. There is no hard version-count cap, per-file limits are enforced, aggregate budgets are monitored with capacity warnings, and versions are never automatically deleted.
- At the ordinary submission deadline, an
  unapproved ordinary attempt expires and receives
  `additional_call_eligible_at` equal to the deadline instant; an approved
  attempt receives no flag and hides the additional call; a never-enrolled
  student gets no flag; there is no separate additional-call eligibility
  record. If an expired ordinary attempt is later exceptionally approved while no later attempt exists, the approval suppresses/clears the unexercised additional-call eligibility visibility with audit; if a later additional-call attempt exists, exceptional approval targets that current attempt instead. Expiry records reason, timestamp, audit, and notification; cancels/reconciles any non-terminal ordinary appointment while preserving committee history and allowing additional-call committee reuse/replacement rules against the new attempt; approval and expiry serialize against the same attempt version/deadline check; and the deadline worker is bounded, idempotent, and safe after late runs or restarts. The worker acts only on `ENROLLED`/`UNDER_REVIEW`: `CANCELLED` ordinary attempts receive no new automatic `additional_call_eligible_at` while existing field values remain visible; expiry immediately cancels provisional and firm non-terminal ordinary appointments, blocks further ordinary scheduling, excludes the expired attempt from active scheduling runs, keeps an existing committee available for additional-call reuse/replacement, and sends the consolidated expiry/cancellation notification. Pre-Phase-3 past-deadline attempts are not automatically processed by the normal worker and require an explicit owner-approved bounded dry-run/audited backfill.
- At an additional call's submission deadline, an unapproved additional-call attempt expires without creating a further eligibility flag.
- `StudentTermCalendarRead`, My Thesis, and process displays use
  `additional_call_eligible_at` rather than the Phase 2 time-only deadline
  check; approved ordinary attempts hide the additional call and no Phase 2 time-only fallback remains.
- Every mutation writes audit and outbox in the same transaction; delivery is
  outside transactions; notifications are actor-silent, consolidated, and
  localized; reminders are idempotent per entity/event/deadline.
- New reads remain bounded/paginated with query-count tests; server time is
  authoritative for deadlines; browser time is cosmetic.

### 12.2 Test focus

- Fresh and populated migrations from `0039_topic_request_access` to the Phase
  3 head, including backfill of `TermEnrolment` from Phase 2 attempts,
  upgrade/downgrade where supported, and no drift.
- Concurrent enrolment creation against the one-active-term-enrolment
  constraint; additional-call attempt creation under D1; attempt state
  transitions, invalid transition rejection, and unknown-state fail-closed. Cover `ACTIVE`/terminal `TermEnrolment` transitions, previous-term active blocking, the same term enrolment across ordinary and additional calls, ordinary expiry keeping the slot while additional eligibility remains, optional `ThesisTermOutcome` linkage, and Phase 3 post-defence hook boundaries.
- Enrolment removal/replacement: permission matrix, mandatory reason/version,
  pre-committee/pre-appointment gate, no cascade, replacement link/history,
  eligibility preserved, and audit.
- Submission lifecycle: mandatory PDF/optional auxiliary validation, malformed
  uploads, size/type limits, duplicate/idempotent retry, content-addressed
  checksum, integrity re-hash, orphan cleanup, failure injection between file
  and database writes, and backup/restore checksum verification. Validation failures create no active version and leave the previous active version unchanged; declarations are accepted only for active versions, never draft uploads; archive inspection/antivirus scanning is deferred behind the validation port.
- Versioning: one active version, immutable previous versions, student
  replacement versions while unapproved before the
  submission deadline and after private feedback, rejection of any upload after approval, no approval reversal/reopen path, no request-changes state or notification, deadline boundary, stale version
  conflicts, and history reads. Cover superseded-version download authorization (student own active/superseded; current approver active plus prior read-only; committee approved dossier only; denial for others), no hard version-count cap, warning-based aggregate budget monitoring, and no automatic version deletion.
- Checks/review: mandatory approver plagiarism and
  format check declarations, with no evidence upload or external reference
  required or stored, and tests asserting the declaration itself is the only
  evidence, rubric dimension/weight/score validation, approver identity
  and object-level authorization, external advisor denial, private notice
  visibility, advisor evaluation hidden from committee/student, absence of any
  request-changes action, state, reason, notification, or endpoint, approval
  freeze, and normal approver post-deadline rejection. Cover mandatory advisor evaluation draft/freeze behavior, fresh declarations/evaluation for a new version before approval, rejection of any upload after approval, non-approval recording no separate negative decision and leaving the attempt `UNDER_REVIEW` while a version is active, normal approver-only check declaration recording, affirmative passed/no-issue requirement for both declarations, clerk denial for check recording and alteration, and absence of stale/abandoned review intervention or override, absence of an approval reversal/reopen path, versioned scheme/rubric administration API+UI permissions/validation/audit, advisor-only active data in Phase 3, and immutable private notice after approval.
- Exceptional Academic Administration approval: `VICEDEAN`-only authority with denial of clerk, coordinator, approver, and superuser-only attempts; mandatory reason and audit; valid current-approver check declarations and completed advisor evaluation reused while missing checks/rubric are recorded by the vice-dean under the same validation, scoring, weight, arithmetic, and snapshot rules; active uploaded version required; denial with no submission or `CANCELLED`; pre-deadline and post-deadline approval; `EXPIRED` approval allowed until a later attempt exists; later attempt blocks earlier approval and is targeted instead; deadline override, previous state, and actor recorded; same freeze, dossier, access-grant, lock, no-reversal, and notification effects; post-deadline suppression/clearing of `additional_call_eligible_at` and calendar visibility when no later attempt exists; cancelled-appointment reconciliation; stale/concurrency behavior.
- Dossier/access: grant on approval to current committee only, no advisor
  evaluation in dossier or API responses, download authorization and logging,
  committee replacement grant/revocation, and student/unauthorized denials. Cover dossier access immediately after approval without waiting for a firm appointment, appointment/defence details shown when available, and replacement revoking the old grant and creating a new grant while preserving history.
- Q-012/deadline worker: approved before deadline hidden,
  submission-deadline boundary, under review, no
  submission, cancelled/expired with eligibility set, no ordinary attempt,
  repeat worker runs/idempotency, late worker/restart, approval-versus-expiry
  concurrency, appointment cancellation/committee reuse interaction,
  additional-call submission-deadline expiry, and
  calendar using `additional_call_eligible_at` only. Cover post-deadline/`EXPIRED` exceptional approval with deadline-override audit, later-attempt block/current-attempt targeting, suppression/clearing of unexercised additional-call eligibility with calendar/process display hiding, and appointment reconciliation. Assert deadline-instant storage even when the worker runs late, reason/timestamp/audit/notification on expiry, approved attempts keeping the flag null and hiding the additional call, no flag for never-enrolled students, ordinary appointment cancellation/reconciliation with preserved committee history and additional-call reuse/replacement, bounded/idempotent worker batches across restarts, serialized approval-versus-expiry, and additional-call deadline expiry without a new flag. Cover `CANCELLED` ordinary attempts receiving no new flag while existing flags remain visible, immediate cancellation of provisional and firm ordinary appointments with normal scheduling blocked and active runs excluding the expired attempt, consolidated expiry/cancellation notification, and the explicit owner-approved bounded backfill dry-run/audited apply with no silent pre-Phase-3 processing on deployment.
- Notifications/reminders: localized CA/EN templates, outbox-in-transaction,
  actor-silent recipients, consolidation, reminder dedup across restarts, and
  no email outside transaction/worker delivery.
- Role matrix and object-level access for every new endpoint and screen,
  including existing Phase 2 management-read constraints.
- Bounded query-count tests for student submission/calendar, approver queue,
  committee dossier, and oversight reads; no per-row fan-out.
- Single-degree and DDST end-to-end paths from enrolment through approval,
  dossier distribution, and deadline expiry/additional-call hand-off.
- Fixture/volume scenarios and performance evidence per D7: extended P2.9 fixture tool and isolated volume fixture covering submission/approval/dossier/expiry and single-degree/DDST scenarios, snapshot scenarios and existing interim time-control probes (no `--at` evaluation clock), extended bounded-read/query-count tests, storage/deadline authorization/durability/checksum/concurrency/failure-injection tests, file-storage backup/restore verification, and no production-only fixture routes; 320-thesis fixture with small valid synthetic PDFs, auxiliary files, and stored metadata; targeted per-file-limit boundary tests; no standalone upload/deadline load benchmark; exact numeric thresholds from the P3.6 baseline; no formal human walk/manual script requirement while keeping the automated fixture catalogue current; and mandatory automated thesis-upload concurrency tests covering active-version/replacement races with one winner and stale/conflict loser, concurrent idempotent retries/same-checksum/content-addressed dedupe, upload vs approval and deadline/expiry serialization, failed file/metadata commits and cleanup/integrity under concurrency, validation bounds and single-PDF/optional-auxiliary structure, and SQLite plus PostgreSQL portability coverage; visual checks at
  390 and 1440 px; a human role walk is optional/informal unless formally ordered; `make check`, `make visual`, `make api-check`,
  `make schema-check`; documentation freshness.

## 13. Definition of done (draft)

Phase 3 is complete when the owner-accepted decisions D1–D7 are implemented and
evidenced:

- the `TermEnrolment` aggregate is in place with `ACTIVE` and terminal `CLOSED`/`EXPIRED`/`CANCELLED` statuses, the global one-active invariant including previous-term blocking, one term enrolment spanning ordinary and additional calls, call-level attempts, explicit pre-defence transitions, Phase 3 hook-only support for `DEFENDED`/`CLOSED`/term-outcome recording with Phase 4 owning the triggers, a separate thesis+term `ThesisTermOutcome` with optional link, and privileged `CLERK_ADMIN`/`SUPERUSER` single-actor removal/replacement corrections with preserved history and no cascade;
- a student can upload an immutable submission version with one mandatory PDF
  and at most one optional auxiliary file; files are durable, content-addressed,
  checksum-verified, retry-safe, and accessible only through authorized and
  logged downloads; replacements are allowed only while unapproved and before the submission deadline; validation failures create no active version; archive inspection and antivirus/malware scanning are deferred behind the validation port; the student can download their own superseded versions, the current approver can download prior versions of the same attempt as read-only history, committee members download only the approved dossier version, there is no hard version-count cap, aggregate budgets are monitored with capacity warnings, and versions are never automatically deleted;
- the approver can declare the mandatory plagiarism and
  format checks (the approver declarations are the only evidence; no
  supporting evidence file, report, or external reference is required or
  stored), complete the accepted advisor rubric (mandatory, editable as a draft until approval, then frozen/snapshotted; a new version uploaded before approval requires fresh declarations and a fresh advisor evaluation), attach an optional
  private notice (frozen with the approved version and immutable after approval), and approve the version for defence before the
  submission deadline or leave it unapproved, except for the exceptional Academic Administration path below;
  only the current approver may record or alter check declarations, except that `VICEDEAN` may record missing declarations and complete/record the advisor rubric by exception; each declaration records an affirmative passed/no-issue outcome with optional notes; approval requires both affirmative declarations for the active version; clerks cannot record or alter check declarations and have no stale/abandoned review intervention or override beyond read-only operational visibility;
  there is no application change-request action or state, and any required
  changes are handled privately. A student may upload a revised version while
  unapproved and before the submission deadline; once approved, no other version can be uploaded and no approval reversal/reopen exists in Phase 3;
  one active version and version history are preserved and approval freezes the
  approved version; the thesis is formally submitted for
  defence only once it is uploaded and approved before that deadline; an evaluation-scheme/rubric administration API and UI exists for versioned advisor scheme/rubric management with permissions, validation, and audit, while only advisor rubrics are active in Phase 3;
- approval creates the committee defence dossier with the approved manuscript,
  auxiliary file, private notice, and defence details, excludes the advisor
  evaluation, grants the current committee access, and keeps the private
  notice invisible to the student and the advisor evaluation private until
  Phase 4's release rule; access begins on approval without waiting for a firm appointment, appointment details appear when available, committee replacement revokes the old grant and grants the new current member while preserving logged history, and non-approval records no separate negative decision;
- in exceptional circumstances, only `VICEDEAN` can record missing check declarations and complete/record the advisor rubric by exception (reusing valid current-approver records) and approve an unapproved attempt with an active uploaded version before or after the deadline, including from `EXPIRED` while no later attempt exists for the same thesis/term enrolment, with mandatory reason, audit, deadline-override record, and the same freeze, dossier, access-grant, submission-lock, notification, and no-reversal effects; no general substitution, delegation, or clerk reassignment exists; post-deadline approval suppresses/clears unexercised additional-call eligibility visibility and reconciles cancelled appointments;
- submission, review, approval, expiry, and deadline notifications and
  reminders follow the notification policy with bilingual copy, actor-silent
  recipients, and idempotent worker processing;
- at the ordinary submission deadline,
  unapproved ordinary attempts expire, `additional_call_eligible_at` is set
  and used by the student calendar/process displays, approved attempts hide the
  additional call, no ordinary attempt produces no flag, and
  appointment/committee reuse follows the settled D5 policy; except where exceptional Academic Administration approval later overrides an expired attempt while no later attempt exists, suppressing/clearing unexercised additional-call eligibility visibility and reconciling the appointment, or targets the current additional-call attempt instead; expiry records reason/timestamp/audit/notification, stores the deadline instant rather than worker-run time, cancels any non-terminal ordinary appointment while preserving committee history and allowing additional-call committee reuse/replacement rules, serializes approval versus expiry, runs the worker as bounded/idempotent and safe after late runs/restarts, and renews no eligibility flag when an unapproved additional-call attempt expires at its own deadline; `CANCELLED` attempts receive no new automatic flag while existing flags remain visible; provisional and firm ordinary appointments cancel immediately at expiry, further ordinary scheduling is blocked, active scheduling runs exclude expired attempts, and affected parties receive the consolidated expiry/cancellation notification; pre-Phase-3 past-deadline attempts require an explicit owner-approved bounded dry-run/audited backfill rather than silent worker processing;
- the evaluation-time proposal remains outside all phases for now; no evaluation-clock or simulation implementation is required in Phase 3, Phase 3 tests use existing injectable clocks and fixture snapshot/anchor probes, and no hidden simulation clock or production bypass exists;
- D7 acceptance evidence covers the extended P2.9 fixture tool and isolated volume fixture with submission/approval/dossier/expiry and single-degree/DDST scenarios; a 320-thesis fixture with small valid synthetic PDFs, auxiliary files, and stored metadata; targeted per-file-limit boundary tests; bounded-read/query-count and backup/restore checksum verification; snapshot/interim time-control probes with no `--at` evaluation clock; no standalone upload/deadline load benchmark and exact numeric thresholds from the P3.6 baseline; no formal human walk/manual script requirement while the automated fixture catalogue stays current; and mandatory automated thesis-upload concurrency tests covering version/replacement races, idempotent retries/content dedupe, upload vs approval/deadline expiry serialization, failed file/metadata commits and cleanup/integrity, validation bounds, and SQLite plus PostgreSQL portability coverage;
- migrations from `0039_topic_request_access` work on fresh and populated
  databases; authorization matrix, invariants, concurrency, storage failure,
  Q-012, E2E, query-count, and fixture/volume tests pass;
- frontend surfaces and visual checks pass at 390 and 1440 px in Catalan and
  English;
- OpenAPI/client, architecture, authorization, API, database, and operational
  documentation reflect the implemented behaviour;
- `make check`, `make visual`, `make schema-check`, `make api-check`, and the
  D7 evidence all pass, and the Phase 3 acceptance record and handoff note are
  written before tagging `v0.4.0`.

## 14. Planning sequence

1. Review this brief and resolve D1–D7 with the owner; record accepted
   decisions here and in the Phase 3 README. This draft authorizes no
   implementation.
2. Adopt `detail-control.md` for Phase 3, adapted from the Phase 2 trial, and
   seed `detail-register.md` with Q-012, Q-013, the pending evaluation-time
   proposal route, later-phase items, and any unresolved decision details.
3. Write `plan.md` as the Phase 3 package map with package contracts,
   interfaces, dependencies, verification, and approval checklist. Freeze the
   phase contract and approve the plan.
4. Create the Phase 3 `README.md` phase index/contract and start P3.1/P3.2 in
   parallel when their decisions are settled.
5. Write focused specs only at package kickoff, for example a term-enrolment
   and attempt lifecycle contract, a submission/file storage contract, an
   approver review/private-notice/dossier contract, and a deadline/reminder
   contract. Do not write them all upfront.
6. Implement packages with slices recorded in `plan.md`; write each package's
   tests, API/client, CA/EN copy, and docs in the same increment.
7. Record Phase 3 acceptance evidence, write `acceptance.md` and `handoff.md`,
   and only then tag the release under the
   [release versioning policy](../../guides/release-versioning.md).

### 14.1 Documentation placement

Apply the Phase 2 rule systematically:

- `plan.md` is the only home for package outcome, dependencies, boundaries,
  kickoff, slices, status, acceptance, out-of-scope, and close-out.
- A spec is a technical contract only; it does not carry package status,
  kickoff, slices, acceptance ownership, or close-out.
- Split specs by audience and contract boundary; keep one contract per spec
  and link related specs instead of copying content.
- A package may have no spec, one spec, or several. Packages without an
  underspecified exchange contract remain in `plan.md` and tests.
- When a package starts, record its slices in `plan.md`; when a spec is
  written, link it from the package block and the spec index.

## 15. Source traceability

| Phase 3 concern | Source |
|---|---|
| Submission, approver review, private notice, dossier | [Architecture §7.6, §8.3](../../architecture.md#83-submission-and-approver-approval), §7.10 I11–I13/I21/I23–I24, §12.2; [application requirements](../../product/source/application.orig.md) |
| Term enrolment, attempts, expiry, Q-012/Q-013 | [Phase 2 handoff](../phase-2/handoff.md), [Phase 2 detail register](../phase-2/detail-register.md) Q-012/Q-013, [bugs-008 observation 16](../phase-2/bugs-008.md#observation-16--registrar-eligibility-and-term-enrolment-rules-are-not-modelled), [Architecture §7.4, §7.9, §8.5](../../architecture.md#74-eligibility-enrolment-and-committees) |
| Rubrics and evaluation-scheme boundary | [Architecture §7.12, §7.10 I14–I15, §8.4, §16](../../architecture.md#712-evaluation-scheme); application requirements, Evaluation Scheme and Rubrics |
| Deadlines, files, storage, durability | [Architecture §12.2, §17](../../architecture.md#122-files), §7.10 I20/I27, §8.5 |
| Notifications and reminders | [Architecture §10.2, §7.8](../../architecture.md#102-email-notifications); [notification policy](../../guides/notification-policy.md) |
| Authorization and UI | [Authorization model](../../guides/authorization-model.md), [frontend style guide](../../guides/frontend-style-guide.md), [terminology guide](../../guides/terminology.md), [API conventions](../../guides/api-conventions.md) |
| Evaluation-time proposal | [Pending amendment](../pending/amend-evaluation-time-and-simulation.md) |
| Phase 2 baseline and constraints | [Phase 2 acceptance](../phase-2/acceptance.md), [Phase 2 handoff](../phase-2/handoff.md), [Phase 2 plan](../phase-2/plan.md) |

## 16. Cross-phase obligations

| Phase | Obligation |
|---|---|
| 3 | Adopt `TermEnrolment` and the one-active-term-enrolment rule; implement the Q-012 deadline field/worker and calendar correction; implement immutable submission versions, checks, advisor rubric/private notice, approval freeze, dossier access grants, and reminders, including the `VICEDEAN` exceptional Academic Administration approval path with checks/rubric reuse, post-deadline/`EXPIRED` limits, audit, and eligibility/appointment reconciliation; preserve Phase 2 contracts, history, audit/outbox, and read-model standards. |
| 4 | Implement `DefenceAct`, attendance, committee rubric/evaluation, final calculation, results/`NP`, honors, and result consolidation. Consume Phase 3's approved-for-defence state, dossier, and result-transition hooks: mark the attempt `DEFENDED` when the act is held; on consolidated pass close/move the thesis to `COMPLETED` and attempt to `CLOSED`, on consolidated fail/`NP` close the thesis and attempt, and close at defence-window end without a final value per the accepted policy; release advisor and committee evaluations to the committee only after the act closes while keeping private notices out of student/public surfaces. |
| 5 | Public directory/KPIs, honors decisions, teacher statistics, confidentiality expiry, retention exports/purge, and corrections console. Public manuscript/auxiliary downloads only for finished published non-confidential theses; retention exports include submission versions, check declarations, dossier grants/access logs, and other Phase 3 evidence; never expose private notices, evaluations, or confidential files. |
| 6 | Implement object storage behind the Phase 3 storage port, automated plagiarism/format adapters behind the check port, malware scanning if required, corporate OIDC, and the PostgreSQL replacement path without changing domain contracts. |
| All later phases | Preserve immutable submission versions, check declarations, rubric/approval snapshots, exceptional-approval/deadline-override audit records, private-notice privacy, access-grant/history logs, term-enrolment and attempt history, and forward-only migration discipline. Do not infer approval from uploads, infer defence/result from appointments, or expose private evaluations/notices through projections. Use server time and deadline authority; never send email inside a transaction. |
