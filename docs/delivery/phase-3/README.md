<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-12-19 | New document. Phase 3 phase index, phase contract, accepted planning decisions D1–D7 with the D4 exceptional-approval addendum, and next step. | — |

# Phase 3 — Submission, approver review, and term-enrolment lifecycle

**Status:** P3.0 complete — plan approved 2026-12-19. Phase-level decisions D1–D7 and the D4 exceptional-approval addendum are frozen; D6 records that evaluation-time work remains outside all current phases. Implementation has not started; next step is P3.1 and P3.2 kickoff in parallel.<br />
**Baseline:** Phase 2 accepted 2026-12-17 (tag `v0.3.0`) at schema head `0039_topic_request_access`<br />
**Outcome:** A confirmed term enrolment and attempt can flow through immutable manuscript submission, approver checks and advisor evaluation, normal or exceptional approval for defence, committee dossier access, deadline expiry/additional-call handoff, reminders, and privileged lifecycle corrections.<br />
**Release target:** `v0.4.0` — Submission accepted (reserved; see [releases.md](../releases.md))<br />
**Source:** [Architecture §16 delivery roadmap](../../architecture.md#16-delivery-roadmap), §§7.4, 7.6, 7.9, 8.3, 8.5, 12.2, and [Phase 2 handoff](../phase-2/handoff.md)

## 1. Phase status

Phase 2 is accepted at `v0.3.0` (`0039_topic_request_access`), with the accepted evidence in the [Phase 2 acceptance record](../phase-2/acceptance.md) and the Phase 3 baseline/constraints in the [Phase 2 handoff](../phase-2/handoff.md). Phase 3 does not reopen accepted Phase 2 scope.

D1–D5, the D4 exceptional Academic Administration approval addendum, and D7 are accepted and frozen as the Phase 3 phase contract. D6 records that the evaluation-time/training proposal remains `Proposed` and outside all current phases; Phase 3 uses existing injectable clocks and fixture snapshot/interim time-control probes. Detail handling follows [detail-control.md](detail-control.md), and spec-level/routed items are tracked in [detail-register.md](detail-register.md).

The [plan](plan.md) was approved on 2026-12-19. Implementation starts when P3.1 and P3.2 are kicked off and their just-in-time specs are frozen.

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

None yet. Plan amendments, bugs, specs, and acceptance/handoff records will be added to this directory as they are created.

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

1. Start **P3.1** and **P3.2** in parallel from the approved [plan](plan.md).
2. Write `spec-001-term-enrolment-attempt-lifecycle.md` at P3.1 kickoff and `spec-002-submission-storage-files.md` at P3.2 kickoff; close the corresponding routed register items (Q-101–Q-106) and record slices in `plan.md`.
3. Keep P3.3/P3.4 specs and P3.6 fixture/volume acceptance spec just-in-time at their package kickoff; do not write all specs upfront.
4. Preserve all accepted decisions and Phase 2 contracts; use a plan amendment for any scope/interface change after plan approval.
5. Keep `make check`, `make visual`, `make schema-check`, and `make api-check` green; record acceptance evidence only after implementation and write `acceptance.md`/`handoff.md` before tagging `v0.4.0`.
