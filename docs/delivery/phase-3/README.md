<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 8 | 2026-12-20 | Kicked off P3.5: recorded package-local kickoff, status, and slices in the plan with no scheduled spec required. | — |
| 7 | 2026-12-20 | Recorded P3.4 implementation slices delivered with package close-out evidence pending. | — |
| 6 | 2026-12-20 | Kicked off P3.4: recorded spec-004, resolved Q-104 (P3.4 portion) and Q-109–Q-110, and recorded P3.4 in-progress status. | — |
| 5 | 2026-12-20 | Recorded P3.3 implementation slices delivered with package close-out evidence pending. | — |
| 4 | 2026-12-20 | Kicked off P3.3: recorded spec-003, resolved Q-107–Q-108, and recorded P3.3 in-progress status; refreshed P3.1/P3.2 status to implementation delivered with close-out pending. | — |
| 3 | 2026-12-19 | Kicked off P3.2: recorded spec-002, resolved Q-105–Q-106, and recorded P3.2 in-progress status alongside P3.1. | — |
| 2 | 2026-12-19 | Kicked off P3.1: recorded spec-001 and P3.1 in-progress status; P3.2 remains ready for kickoff. | — |
| 1 | 2026-12-19 | New document. Phase 3 phase index, phase contract, accepted planning decisions D1–D7 with the D4 exceptional-approval addendum, and next step. | — |

# Phase 3 — Submission, approver review, and term-enrolment lifecycle

**Status:** P3.0 complete — plan approved 2026-12-19. P3.1, P3.2, P3.3, and P3.4 have implementation slices delivered with close-out evidence pending; <mark class="revision">P3.5 is in progress — kicked off 2026-12-20 with package-local slices recorded in the plan and no scheduled spec</mark>. Phase-level decisions D1–D7 and the D4 exceptional-approval addendum are frozen; D6 records that evaluation-time work remains outside all current phases.<br />
**Baseline:** Phase 2 accepted 2026-12-17 (tag `v0.3.0`) at schema head `0039_topic_request_access`<br />
**Outcome:** A confirmed term enrolment and attempt can flow through immutable manuscript submission, approver checks and advisor evaluation, normal or exceptional approval for defence, committee dossier access, deadline expiry/additional-call handoff, reminders, and privileged lifecycle corrections.<br />
**Release target:** `v0.4.0` — Submission accepted (reserved; see [releases.md](../releases.md))<br />
**Source:** [Architecture §16 delivery roadmap](../../architecture.md#16-delivery-roadmap), §§7.4, 7.6, 7.9, 8.3, 8.5, 12.2, and [Phase 2 handoff](../phase-2/handoff.md)

## 1. Phase status

Phase 2 is accepted at `v0.3.0` (`0039_topic_request_access`), with the accepted evidence in the [Phase 2 acceptance record](../phase-2/acceptance.md) and the Phase 3 baseline/constraints in the [Phase 2 handoff](../phase-2/handoff.md). Phase 3 does not reopen accepted Phase 2 scope.

D1–D5, the D4 exceptional Academic Administration approval addendum, and D7 are accepted and frozen as the Phase 3 phase contract. D6 records that the evaluation-time/training proposal remains `Proposed` and outside all current phases; Phase 3 uses existing injectable clocks and fixture snapshot/interim time-control probes. Detail handling follows [detail-control.md](detail-control.md), and spec-level/routed items are tracked in [detail-register.md](detail-register.md).

The [plan](plan.md) was approved on 2026-12-19. P3.1 was kicked off on 2026-12-19; its spec-001 is frozen and the P3.1 register items Q-101–Q-103 are resolved (with the P3.1 portion of Q-104). P3.2 was kicked off on 2026-12-19 in parallel; its spec-002 is frozen and Q-105–Q-106 are resolved. P3.1 and P3.2 implementation slices are delivered with package close-out evidence pending. P3.3 was kicked off on 2026-12-20; its spec-003 is frozen and Q-107–Q-108 are resolved. P3.3 implementation slices are delivered with package close-out evidence pending. P3.4 was kicked off on 2026-12-20; its spec-004 is frozen and Q-104 (P3.4 portion), Q-109–Q-110 are resolved. P3.4 implementation slices are delivered with package close-out evidence pending. <mark class="revision">P3.5 was kicked off on 2026-12-20; its package contract is [plan](plan.md) plus the [frontend style guide](../../guides/frontend-style-guide.md), no scheduled spec is required, and implementation slices have not started.</mark>

## 2. Planning records

| Document | Purpose | Status |
|---|---|---|
| [planning-brief.md](planning-brief.md) | Scope, baseline gap analysis, accepted decisions D1–D7, and work-package outline | Frozen for phase-level decisions — 2026-12-19 |
| [detail-control.md](detail-control.md) | Detail-control working agreement | Accepted — through Phase 3 acceptance |
| [detail-register.md](detail-register.md) | Cross-package, routed, and deferred detail inbox | Active — seeded at plan approval |
| [plan.md](plan.md) | Package map, package contracts, interfaces, and sequencing | Approved — 2026-12-19 |
| `acceptance.md` | Phase 3 acceptance evidence | Not written — pending implementation |
| `handoff.md` | Phase 3 handoff to Phase 4 | Not written — pending acceptance |

The plan is the implementation contract; the planning brief is the accepted policy record; this README is the phase contract summary.

### 2.1 Delivery records

| Record | Type | Status | Scope |
|---|---|---|---|
| [spec-001-term-enrolment-attempt-lifecycle.md](spec-001-term-enrolment-attempt-lifecycle.md) | Spec | Active — frozen at P3.1 kickoff 2026-12-19 | TermEnrolment aggregate, migration/backfill, corrections, attempt transitions, Q-012 deadline worker/backfill, Phase 4 hooks |
| [spec-002-submission-storage-files.md](spec-002-submission-storage-files.md) | Spec | Active — frozen at P3.2 kickoff 2026-12-19 | Submission/version/file models, content-addressed storage and validation ports, upload/download API, durability, idempotency, budgets, cleanup, concurrency boundaries |
| [spec-003-checks-advisor-evaluation-approval.md](spec-003-checks-advisor-evaluation-approval.md) | Spec | Active — frozen at P3.3 kickoff 2026-12-20 | Check declarations, versioned advisor evaluation schemes/rubrics/evaluations, private notice, approver queue/review, normal and exceptional approval, scheme admin API/UI, P3.4 interfaces |
| [spec-004-dossier-access-deadlines-reminders.md](spec-004-dossier-access-deadlines-reminders.md) | Spec | Active — frozen at P3.4 kickoff 2026-12-20 | Access grants, dossier projection/downloads, sensitive access log, approval/upload/expiry/replacement hooks, notifications, reminders, post-deadline reconciliation |

Plan amendments, bugs, and acceptance/handoff records will be added to this directory as they are created.

## 3. Phase contract

The phase contract is the stable reference for detail triage. It summarizes the accepted commitments; the planning brief keeps the detail. A detail that cannot name one of these terms is not phase-level.

**Outcome.** A confirmed `TermEnrolment`/`ThesisAttempt` can carry an enrolled student through immutable submission versions, approver plagiarism/format check declarations and advisor rubric evaluation, normal or `VICEDEAN` exceptional approval for defence, current-committee dossier access, deadline expiry and Q-012 additional-call handoff, notifications/reminders, and privileged lifecycle corrections, with every transition authorized, audited, and durable.

**Acceptance evidence.** The Phase 3 definition of done in the [planning brief §13](planning-brief.md#13-definition-of-done-draft); the planning brief D1–D7 accepted decisions; the approved [plan](plan.md); migrations from `0039_topic_request_access` on fresh and populated databases; `make check`, `make visual`, `make schema-check`, and `make api-check`; mandatory thesis-upload concurrency tests and fixture/volume/backup/restore evidence; and the `acceptance.md` record with evidence.

**In Phase 3 planning scope**

- `TermEnrolment` aggregate and call-level `ThesisAttempt` children, global one-active-term-enrolment rule, terminal slot release, attempt expiry/closure hooks, and enrolment removal/replacement corrections (Q-013).
- Q-012 deadline worker and calendar fix: `additional_call_eligible_at`, ordinary/additional deadline expiry, appointment/committee reconciliation, and calendar/process displays.
- Immutable submission versions, mandatory PDF/optional auxiliary files, content-addressed durable storage, upload/download authorization and logging, budgets, retries/idempotency, and mandatory upload concurrency tests.
- Approver plagiarism/format check declarations with no evidence file/report/external reference; versioned advisor evaluation scheme/rubrics/dimensions; mandatory advisor evaluation; optional private notice; approver review/approval; exceptional `VICEDEAN` Academic Administration approval; scheme/rubric administration API and UI.
- Approval snapshot/freeze, committee defence dossier projection, access grants and replacement history, sensitive access logging, transactional notifications and idempotent reminders.
- Role-specific UI, bilingual CA/EN copy, authorization/object-level checks, migrations, fixtures/volume extension, and documentation.

**Outside Phase 3**

- Defence acts, attendance, incidence minutes, committee evaluations/rubrics, global weights/final calculation, `NP` decisions, result consolidation, honors, grade transfer (Phase 4).
- Public directory/KPIs, teacher statistics, confidentiality expiry, retention exports/purge, and general corrections console (Phase 5).
- Object storage production cutover, automated plagiarism/format adapters, malware scanning, corporate OIDC, direct registrar integration, and PostgreSQL replacement (Phase 6).
- General supervisor/approver substitution, delegation, or clerk review reassignment; only the `VICEDEAN` exceptional Academic Administration approval path is in scope.
- Production-only fixture/test routes, evaluation-time simulation/training clock, and any `--at` evaluation-clock implementation (D6 keeps the proposal outside all current phases).

**Irreversible interfaces and invariants**

- `TermEnrolment` aggregate with `ACTIVE`/terminal `CLOSED`/`EXPIRED`/`CANCELLED`; one `ACTIVE` per student globally; earlier active blocks new; terminal releases slot; one term enrolment spans ordinary/additional-call attempts; `ThesisTermOutcome` remains thesis+term with optional link and no reparenting; Phase 3 hooks only, Phase 4 triggers.
- One immutable active `SubmissionVersion` per `Submission`; exactly one mandatory PDF manuscript and at most one optional auxiliary file; no version after approval; replacements only while unapproved and before deadline; validation failures create no active version and leave previous active unchanged; no hard version-count cap and no automatic deletion.
- Durable storage order (stream/temp/hash/validation/fsync/atomic content-addressed rename/commit), checksum verification, idempotent retry, orphan cleanup, authorized logged downloads, private file keys never public, archive/AV scanning deferred behind validation port.
- Approval prerequisites: both affirmative passed/no-issue check declarations from the current approver, no evidence file/report/external reference, completed advisor rubric evaluation; draft editable until approval then frozen/snapshotted; new version before approval requires fresh declarations/evaluation; no request-changes workflow/state/reason/notification/endpoint; binary approval or leave unapproved.
- Exceptional `VICEDEAN` Academic Administration approval: mandatory reason/audit, unapproved attempt with active uploaded version, before or after deadline including `EXPIRED` while no later attempt exists, reuse valid checks/rubric and record missing by exception, same freeze/lock/dossier/no-reversal effects, later-attempt targeting, no general substitution/delegation/clerk reassignment, post-deadline eligibility suppression and appointment reconciliation.
- Committee dossier contains approved manuscript, optional auxiliary, optional private notice, available defence details; never advisor evaluation/checks; current committee access from approval without firm appointment; replacement revokes old/new grant preserving history; private notice committee-only after approval never student; advisor evaluation private until Phase 4 release.
- Single call `submission_deadline`; ordinary deadline expires `ENROLLED`/`UNDER_REVIEW` with reason/timestamp/audit/notification and `additional_call_eligible_at = deadline instant` (not worker run time); `CANCELLED` gets no new flag while existing flags remain visible; approved-before-deadline hides additional call; never-enrolled no flag; immediate cancellation of provisional/firm ordinary appointments on expiry, blocked ordinary scheduling, active run exclusion, preserved committee reuse; approval/expiry serialize; bounded idempotent worker; explicit owner-approved bounded dry-run/audited pre-Phase-3 backfill; additional-call deadlines expire without new flag; no time-only fallback.
- Notification policy: transaction outbox, actor-silent, consolidated, localized CA/EN, idempotent reminders per entity/event/deadline across restarts, no email inside transaction.
- Authorization/object-level checks for every Phase 3 endpoint/screen; preserved Phase 2 management-read restrictions.
- Linear migration chain from `0039_topic_request_access`; file storage included in backup/restore and checksum verification.
- D6: evaluation-time/training proposal outside all phases; no simulation clock or evaluation-time implementation.

## 4. Next step

<div class="revision">

1. Complete the P3.1, P3.2, P3.3, and P3.4 package close-out evidence from frozen [spec-001](spec-001-term-enrolment-attempt-lifecycle.md), [spec-002](spec-002-submission-storage-files.md), [spec-003](spec-003-checks-advisor-evaluation-approval.md), and [spec-004](spec-004-dossier-access-deadlines-reminders.md) and their recorded slices; keep the migration chain linear from `0039_topic_request_access` through `0043_dossier_access_deadlines_reminders`.
2. Execute P3.5 from the four recorded slices in [plan.md](plan.md) §4 under the [frontend style guide](../../guides/frontend-style-guide.md); no scheduled spec is required, so close screen layout, empty/loading/error states, mobile behavior, and CA/EN copy in the P3.5 UI increments and tests, with 390/1440 px visual checks and no raw API `detail` as primary error copy.
3. Keep the P3.6 fixture/volume acceptance spec just-in-time at its package kickoff; do not write all specs upfront.
4. Preserve all accepted decisions and Phase 2 contracts; use a plan amendment for any scope/interface change after plan approval.
5. Keep `make check`, `make visual`, `make schema-check`, and `make api-check` green; record acceptance evidence only after implementation and write `acceptance.md`/`handoff.md` before tagging `v0.4.0`.

</div>
