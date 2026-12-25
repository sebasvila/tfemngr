<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 18 | 2026-12-25 | Recorded Project owner acceptance (2026-12-25), final gates/CI on code commit `97b2981` at schema head `0047_defence_calendar_agenda`, and closure of Phase 3/P3.5/P3.6; removed pending-acceptance and reserved-tag wording. | — |
| 17 | 2026-12-25 | Recorded the Phase 3 closure scope freeze through `90be51e` (base P3.1–P3.6, Amendments 001–003, resolved bugs-001–003, and post-amendment fixes) and confirmed no open packages or register items; final gates, acceptance/handoff refresh, owner acceptance, and release tagging remain. | — |
| 16 | 2026-12-21 | Recorded the item 9 access policy: read-only co-advisor submission files via `SUBMISSION_CO_ADVISOR_READ`, and read-only approved-dossier oversight for `VICEDEAN` (all degrees) and degree-scoped `DEGREE_COORDINATOR`, with explicit access-log scopes and Phase 4 deferral of full defence-act results. | — |
| 15 | 2026-12-20 | Restricted evaluation-scheme administration writes to `SUPERUSER` only, removing `EVALUATION_SCHEME_WRITE` from `CLERK_ADMIN`. | — |
| 14 | 2026-12-20 | Corrected Phase 3/P3.5/P3.6 status: complete and verified, owner acceptance remains pending; `v0.4.0` remains reserved. | — |
| 13 | 2026-12-20 | Recorded owner acceptance of Phase 3, closed P3.5 and P3.6, and linked the accepted acceptance/handoff and release record. | — |
| 12 | 2026-12-20 | Closed out P3.5 and P3.6: recorded verification evidence and complete statuses, linked the Phase 3 acceptance/handoff records, and updated the next step. | — |
| 11 | 2026-12-20 | Kicked off P3.6: froze spec-005, recorded P3.6 kickoff/status/slices, resolved Q-111–Q-113, and linked the spec in the plan. | — |
| 10 | 2026-12-20 | Recorded P3.5 implementation slices delivered with package close-out evidence pending. | — |
| 9 | 2026-12-20 | Closed out P3.1–P3.4 with package verification evidence, close-out bullets, updated statuses, and refreshed implementation documentation. | — |
| 8 | 2026-12-20 | Kicked off P3.5: recorded package-local kickoff, status, and slices in the plan with no scheduled spec required. | — |
| 7 | 2026-12-20 | Recorded P3.4 implementation slices delivered with package close-out evidence pending. | — |
| 6 | 2026-12-20 | Kicked off P3.4: froze spec-004, recorded P3.4 kickoff/status/slices, resolved Q-104 (P3.4 portion) and Q-109–Q-110, and linked the spec in the plan. | — |
| 5 | 2026-12-20 | Recorded P3.3 implementation slices delivered with package close-out evidence pending. | — |
| 4 | 2026-12-20 | Kicked off P3.3: froze spec-003, recorded P3.3 kickoff/status/slices, resolved Q-107–Q-108, linked the spec in the plan, and refreshed P3.1/P3.2 status to implementation delivered with close-out pending. | — |
| 3 | 2026-12-19 | Kicked off P3.2: froze spec-002, recorded P3.2 kickoff/status/slices, resolved Q-105–Q-106, and linked the spec in the plan. | — |
| 2 | 2026-12-19 | Kicked off P3.1: froze spec-001, recorded P3.1 kickoff/status/slices, and linked the spec in the plan. P3.2 remains ready for kickoff. | — |
| 1 | 2026-12-19 | New document. Filled the Phase 3 package map, plan-level decisions, package contracts, interfaces, data/API map, specs, verification, risks, and approval checklist; approved 2026-12-19. | — |

# Phase 3 plan — Submission, approver review, and term-enrolment lifecycle

- **Phase:** 3
- **Type:** Plan
- **Status:** Approved — 2026-12-19
- **Baseline:** Phase 2 accepted 2026-12-17 (tag `v0.3.0`) at schema head `0039_topic_request_access`
- **Phase contract:** [Phase 3 README §3](README.md#3-phase-contract)
- **Planning brief:** [planning-brief.md](planning-brief.md)
- **Working agreement:** [detail-control.md](detail-control.md)
- **Register:** [detail-register.md](detail-register.md)
- **Acceptance:** <mark class="revision">[acceptance.md](acceptance.md) accepted by the Project owner on 2026-12-25 at schema head `0047_defence_calendar_agenda`; Phase 3 closed</mark>
- **Scope freeze:** <mark class="revision">2026-12-25 — Phase 3 closure scope frozen through `97b2981`: base P3.1–P3.6 + Amendments 001–003 + resolved bugs-001–003 + post-amendment fixes; all packages complete and the detail register closed. Final gates and CI passed on `97b2981`; release record/tag finalization remains under the release-versioning policy.</mark>

## 1. Purpose

This plan turns the phase contract into a package map. It settles the choices the planning brief delegated to `plan.md`, defines each package's interfaces, dependencies, acceptance tests, and detail budget, and fixes the sequence in which the packages are built.

It does not resolve package-local details. Those close in the package spec or tests under the [detail-control working agreement](detail-control.md). The plan is the implementation contract; the planning brief is the accepted policy record; the [Phase 3 README](README.md) is the phase contract summary.

## 2. Plan-level decisions

These decisions were delegated by the planning brief to this plan. They are settled for Phase 3; changing one requires a plan amendment.

### 2.1 Data model ownership and migration order

- P3.1 owns the `TermEnrolment` aggregate, the call-level `ThesisAttempt` reassessment, `ThesisTermOutcome` optional `TermEnrolment` linkage, transition timestamps/reasons/audit, and the migration/backfill from `0039_topic_request_access` to the term-enrolment lifecycle.
- P3.2 owns `Submission`, `SubmissionVersion`, `FileObject`, file metadata, and content-addressed storage references.
- P3.3 owns `CheckResult`, the full versioned `EvaluationScheme`/`Rubric`/`RubricDimension` structure, the advisor `Evaluation`, the optional `PrivateApproverNotice` storage shape chosen in P3.3 spec, and `ExceptionalApproval`.
- P3.4 owns `SubmissionAccessGrant`, the sensitive-read/access-log linkage, and reminder/notification support; it reuses existing outbox/notification/reminder infrastructure.
- P3.5 adds no domain tables; P3.6 adds tests, fixture/volume data, and documentation only.
- Each package adds its own Alembic revision on a linear chain from `0039_topic_request_access`; no package edits a prior revision. P3.1 and P3.2 may develop in parallel, but the merged migration chain keeps P3.1 before P3.2 unless a package spec explicitly freezes a different safe merge order.
- Exact table prefixes, field names, indexes, constraint names, and migration revision identifiers are settled in the owning package spec. The architectural ownership and migration order above are fixed by this plan.
- No separate additional-call eligibility table is introduced; Q-012 continues to use `ThesisAttempt.additional_call_eligible_at`.

### 2.2 Submission storage, validation, and download boundary

- Phase 3 uses a storage port with a local content-addressed volume. Uploads stream to a temporary file, are validated, hashed with SHA-256, `fsync`ed, atomically renamed to a content-addressed key, and only then committed in one database transaction. A success response is returned only after both file and metadata are durable.
- Every submission version has exactly one mandatory PDF manuscript and at most one optional auxiliary file; validation failures create no active version and leave any previous active version unchanged. Failed writes leave no active version or a cleanup-safe orphan; retries with the same checksum/key are idempotent.
- Per-file limits are configurable inside the 40 GB manuscript and 60 GB auxiliary aggregate budgets; aggregate budgets are monitored with capacity warnings. There is no hard version-count cap and no automatic version deletion.
- Archive inspection and antivirus/malware scanning are deferred behind the validation port in Phase 3. The validation port and hook point are retained; no external scanner or archive parser is implemented in this phase.
- All downloads stream through an authorization check and record sensitive access. Public routes never expose a private file key. Student own active/superseded downloads, current-approver active/prior history previews, and current-committee approved-dossier downloads are object-scoped as fixed in the planning brief D3.
- File storage is part of backup/restore verification with checksum checks; no binary content is stored in the database.

### 2.3 Approval, evaluation, checks, and exceptional approval

- The normal approver is the teacher advisor in modality A and the teacher tutor in modality B; external advisors never authenticate, review, or approve. The normal approval path is binary: approve for defence or leave unapproved. There is no request-changes action, state, reason field, notification, or endpoint.
- Check declarations record affirmative passed/no-issue results with optional notes. Normal declarations are recorded by the current approver only; clerks cannot record or alter them. Both declarations for the active version are required before normal approval. No evidence file, report upload, or external reference is accepted or stored.
- Advisor evaluation is mandatory for normal approval, editable as a draft until approval, then frozen and snapshotted with the approved version. A new version uploaded before approval requires fresh declarations and a fresh advisor evaluation; earlier values remain history only.
- Phase 3 builds the full versioned `EvaluationScheme`/`Rubric`/`RubricDimension` structure with only advisor rubrics active for undergraduate and master schemes. Committee rubrics, global weights/final calculation, honors, and public results remain Phase 4.
- The optional private approver notice is frozen with the approved version and immutable after approval; it is visible only to the current committee after approval and never to the student. Its exact storage shape/length is settled in P3.3 spec.
- Exceptional Academic Administration approval is `VICEDEAN` only, with mandatory reason and audit. It reuses valid current-approver checks/rubric and records only missing checks/rubric by exception under the normal validation/scoring/snapshot rules. It may approve an unapproved attempt with an active uploaded version before or after the deadline, including from `EXPIRED`, only while no later attempt exists for the same thesis/term enrolment; if a later attempt exists, it targets that attempt. It applies the same freeze, lock, dossier, access-grant, notification, and no-reversal rules as normal approval.
- Once a version is approved (normally or exceptionally), the submission is locked: no further version can be uploaded and no reversal/reopen action exists in Phase 3.

### 2.4 Deadline worker, expiry, backfill, and additional-call visibility

- Each call has one `submission_deadline`; there is no separate student-submission or approver-approval deadline. Normal approval must occur strictly before the deadline; exceptional `VICEDEAN` approval follows the exception rule above.
- At the ordinary deadline, the worker acts only on `ENROLLED`/`UNDER_REVIEW`: it expires the attempt with reason, timestamp, audit, and notification, sets `additional_call_eligible_at` to the deadline instant (not worker-run time), immediately cancels any provisional or firm non-terminal ordinary appointment, blocks further ordinary scheduling, excludes the expired attempt from active scheduling runs, preserves committee history and reuse/replacement availability, and queues the consolidated expiry/cancellation notification. `CANCELLED` attempts receive no new automatic flag while existing values remain visible per Q-012.
- Approved-before-deadline ordinary attempts keep the flag null and hide the additional call; never-enrolled students get no flag; additional-call attempts are created only by Registrar-confirmed enrolment; an additional-call deadline expires unapproved additional attempts without creating a further flag.
- Approval and expiry serialize against the same attempt version and deadline check; the worker is bounded, idempotent, repeatable, and safe after late runs or restarts. No real email is sent inside a transaction.
- Pre-Phase-3 attempts whose deadlines already passed are not silently processed. Normal worker processing starts from deployment cutover or excludes them until an explicit owner-approved bounded backfill job runs with a dry-run/report first, an audited apply, and notification suppression as settled in P3.1/P3.4 specs.
- `StudentTermCalendarRead`, My Thesis, workflow panel, and next-action copy use `additional_call_eligible_at` and resulting attempt states; there is no Phase 2 time-only fallback.
- End-of-defence-window attempt closure remains a Phase 4 trigger; Phase 3 exposes and tests the hooks only.

### 2.5 Dossier, access grants, and notifications

- Approval (normal or exceptional) freezes the active version and creates/refreshes the defence dossier for the current committee; the dossier contains the approved manuscript, optional auxiliary file, private approver notice if present, and available defence details including appointment when available. It never includes the advisor evaluation or check declarations.
- Committee access begins on approval without waiting for a firm appointment. Committee replacement revokes the replaced member's access grant and creates a new grant for the new current member while preserving grant/revocation and access-log history.
- Submission, review, approval, expiry, and deadline notifications follow the notification policy: actor-silent, consolidated, localized, queued in the transaction, delivered by the worker, and never sent to the actor who performed the action. Reminders are idempotent per entity, event, and deadline across restarts and late deliveries.
- Exact notification templates, recipient details, reminder lead times/escalation, and access-log fields/retention are settled in P3.4 spec; the actor-silent/consolidated/transactional/idempotent boundaries are fixed here.

### 2.6 Fixtures, performance, concurrency, and verification

- D6 is not activated: no evaluation-clock or simulation implementation is added. Deadline tests use existing injectable test clocks and fixture snapshot/interim time-control probes; D7 assumes no `--at` evaluation clock.
- D7 verification uses the extended P2.9 fixture tool and isolated volume fixture with submission/approval/dossier/expiry scenarios including single-degree and DDST paths, no production-only fixture routes, and isolated bulk fixture insertion as in Phase 2 plan-amend-007.
- The 320-thesis volume fixture includes small valid synthetic PDFs, auxiliary files, and stored metadata; targeted synthetic/sparse tests exercise configured per-file limit boundaries; no separate multi-GB stress profile is added. Exact numeric bounded-read/query-count and volume thresholds are set at P3.6 kickoff from the measured baseline.
- No standalone upload/deadline load-benchmark target is added in Phase 3; `make test-load` remains focused on existing committee/scheduling benchmarks. A focused benchmark may be added later only if P3.6 measurements justify it.
- Automated thesis-upload concurrency tests are mandatory in the normal fast integration suite: concurrent active-version/replacement races yield exactly one winner with stale/conflict failure for the loser and no duplicate versions/files/outbox; idempotent retries/same checksum/content-addressed dedupe stay safe; upload racing with approval or deadline expiry respects locks/serialization; failed file/metadata commits leave no active version and preserve previous active; validation bounds hold; SQLite and PostgreSQL portability coverage is included where practical.
- Visual checks cover 390 and 1440 px; human role walks are optional/informal unless the owner separately orders a formal walk and manual walk-script update.

### 2.7 Documentation placement

- `plan.md` is the only home for package outcome, dependencies, boundaries, kickoff, slices, status, acceptance, out-of-scope, and close-out.
- A spec is a technical contract only; it does not carry package status, kickoff, slices, acceptance ownership, or close-out.
- Split specs by audience and contract boundary; keep one contract per spec and link related specs instead of copying content.
- When a package starts, record its slices in `plan.md`; when a spec is written, link it from the package block and the spec index in §8.

## 3. Package map

| Package | Contract focus | Depends on | Spec kickoff | Plan status |
|---|---|---|---|---|
| P3.0 Policy record | Decisions, working agreement, register, plan, phase contract | — | — | Complete — 2026-12-19 |
| P3.1 Term-enrolment and attempt lifecycle | `TermEnrolment` aggregate, call-level attempts, global one-active rule, corrections, Q-012 worker, expiry/exceptional transition guard, reads/Registrar reassessment | P3.0 | [spec-001](spec-001-term-enrolment-attempt-lifecycle.md) — frozen 2026-12-19 | Complete — verified 2026-12-20 |
| P3.2 Submission storage and versioning | Submission/version/file models, content-addressed storage port, upload/download API, validation, durable writes, retry/idempotency, budgets, mandatory upload concurrency tests | P3.0 | [spec-002](spec-002-submission-storage-files.md) — frozen 2026-12-19 | Complete — verified 2026-12-20 |
| P3.3 Checks and approver review | Check declarations, versioned advisor schemes/rubrics/evaluations, private notice, approver queue/review, exceptional approval action, admin API/UI | P3.1, P3.2 | [spec-003](spec-003-checks-advisor-evaluation-approval.md) — frozen 2026-12-20 | Complete — verified 2026-12-20 |
| P3.4 Approval, dossier, access, and reminders | Freeze/approval snapshot, dossier projection, access grants, access log, notifications/reminders, deadline appointment reconciliation, exceptional-approval effects | P3.1, P3.2, P3.3 | [spec-004](spec-004-dossier-access-deadlines-reminders.md) — frozen 2026-12-20 | Complete — verified 2026-12-20 |
| P3.5 UI and role surfaces | Student, approver, scheme admin, committee dossier, oversight/status/reminder screens, bilingual copy, authorization guards, visual checks | P3.2–P3.4 | Package-local — no scheduled spec | Complete — verified 2026-12-20 |
| P3.6 Quality, fixtures, and acceptance | Migration/authorization/invariant/E2E/query-count/upload-concurrency tests, fixture/volume extension, backup/restore, OpenAPI/client, docs, acceptance, handoff | P3.1–P3.5 | [spec-005](spec-005-fixtures-volume-acceptance.md) — frozen 2026-12-20 | Complete — verified 2026-12-20; <mark class="revision">acceptance record accepted 2026-12-25 at schema head `0047_defence_calendar_agenda`</mark> |

The project owner is the default owner of every package; a package may name a delegate at kickoff. The delegate is recorded in this plan or the detail register.

## 4. Package contracts

Every contract below is the package-level interface. A package-local detail that is not an interface or an acceptance test belongs in the package spec or test, not here.

### P3.0 — Policy record

- **Outcome:** the accepted Phase 3 decisions, working agreement, plan, phase contract, and package contracts are recorded; the detail register is seeded and reviewed; the plan is approved.
- **Interfaces:** planning brief, this plan, the phase contract, detail-control, detail-register, and architecture/guides.
- **Acceptance tests:** D1–D5, the D4 exceptional-approval addendum, D6 outcome, and D7 are recorded; all routed details are in the register with owner, milestone, and default; the plan approval checklist passes; no open phase-level decision remains.
- **Close-out:** plan approved 2026-12-19; detail register review row recorded; detail-control adopted; planning brief status closed out; no implementation started under P3.0.
- **Out of scope:** implementation, package specs, and data migrations.
- **Detail budget:** none.
- **Spec:** none (uses planning brief and detail register).

### P3.1 — Term-enrolment and attempt lifecycle

- **Outcome:** the `TermEnrolment` aggregate and call-level `ThesisAttempt` children are enforced, including global one-active-term-enrolment, terminal slot release, lifecycle removal/replacement corrections, attempt review/approval/expiry transitions, Phase 4 hooks, Q-012 additional-call visibility, the bounded deadline worker, and the exceptional-approval transition/later-attempt guard.
- **Interfaces:** `TermEnrolment`, `ThesisAttempt` reassessment, `ThesisTermOutcome` optional link, lifecycle correction commands, attempt transition services (submission submitted/replaced, normal approval, exceptional approval transition, expiry, Phase 4 hooks), deadline worker job, Q-012 calendar/process projections, Registrar reads/corrections, and the explicit owner-approved bounded backfill job interface.
- **Acceptance tests:** fresh and populated migration/backfill from `0039_topic_request_access`; global one-active-term-enrolment concurrency and previous-term blocking; call-level attempts spanning ordinary/additional calls; terminal slot release and final-attempt/opportunity closure; removal/replacement permission/reason/version/pre-committee/pre-appointment/no-cascade/replacement-link/history/eligibility-preserved/audit; `ThesisTermOutcome` linkage/no reparenting; Phase 4 hooks; Q-012 calendar/My Thesis/process visibility; deadline boundary equality and exceptional exception; worker expiry/queries/backfill/dry-run/audit/notification-suppression; CANCELLED no new flag preserving existing visibility; appointment/committee reconciliation hooks and scheduling-run exclusion; exceptional transition/later-attempt guard; serialization/concurrency/stale-version/audit tests.
- **Out of scope:** submission file storage/versioning (P3.2); checks/rubrics/evaluation/private notice/exceptional approval endpoint (P3.3); dossier/access grants/notification templates/reminders (P3.4); Phase 4 defence act/results.
- **Detail budget:** migration/backfill details, exact field/status/API names, score/outcome mapping, and local read schemas close in the P3.1 spec and tests.
- **Spec:** [spec-001-term-enrolment-attempt-lifecycle.md](spec-001-term-enrolment-attempt-lifecycle.md) — frozen at P3.1 kickoff (2026-12-19).
- **Kickoff:** 2026-12-19; owner: Project owner; contract frozen. P3.1 and P3.2 may run in parallel; P3.1 owns migration `0040_term_enrolment_lifecycle` first in the merged linear chain, and P3.2 adds its own revision after P3.1 in merge order.
- **Slices:** (1) `TermEnrolment` model, migration/backfill, global one-active constraint, attempt reassessment, correction endpoints/commands, audit and read APIs; (2) attempt transition lifecycle service, deadline worker/Q-012 calendar fix, appointment/scheduling exclusion, Phase 4 hooks, and exceptional transition/later-attempt guard; (3) explicit owner-approved bounded backfill CLI, notification hook boundary, authorization matrix, OpenAPI/client, and migration/contract tests; (4) package verification and close-out evidence.
- **Status:** Complete — verified 2026-12-20.
- **Close-out:** Complete — verified 2026-12-20 (implementation commit `730ac62`; verified on schema head `0043_dossier_access_deadlines_reminders`). Evidence: `tests/test_term_enrolment_migration.py` (fresh `0040` schema, `0039` backfill/conflict rejection, downgrade/upgrade), `tests/test_term_enrolment_lifecycle.py` (aggregate, global one-active concurrency, terminal release, removal/replacement corrections, outcome linkage), `tests/test_attempt_lifecycle.py` (strict deadline approvals, exceptional/later-attempt guard, reactivation, Phase 4 hooks), `tests/test_deadline_worker.py` (bounded expiry, appointment cancellation, CANCELLED/approved skips, backfill CLI), and updated `tests/test_term_calendar.py`, `tests/test_scheduling.py`, `tests/test_committees.py`, and `tests/test_committee_runs.py`; `make check` (`backend 423 passed, 1 skipped, 5 deselected, 87.67% coverage; frontend 351 tests passed; lint/typecheck/schema/api checks and production build green`), `make schema-check`, and `make api-check` green. Documentation updated in authorization, API, database, notification, and security guides. No open P3.1 register items.

### P3.2 — Submission storage and versioning

- **Outcome:** a student can upload an immutable submission version containing one mandatory PDF and at most one optional auxiliary file; files are durable, content-addressed, checksum-verified, retry-safe, and downloadable only through authorized logged paths; replacements are allowed only while unapproved and before the deadline; once approved the submission is locked.
- **Interfaces:** `Submission`, `SubmissionVersion`, `FileObject`; storage port and local content-addressed volume; validation port; multipart upload endpoint; submission/version/file read endpoints; authorized download endpoints for student/approver; metadata projection; upload idempotency/retry contract; mandatory upload-concurrency test seam.
- **Acceptance tests:** mandatory PDF/optional auxiliary validation; malformed/wrong type/extension/size/structure failures create no active version and leave previous active unchanged; checksum/SHA-256, temp/fsync/atomic rename/metadata durability ordering; failed file/metadata writes and orphan cleanup; retry/idempotency and concurrent active-version/replacement races; concurrent idempotent retry/content-addressed dedupe; upload vs approval/deadline-expiry serialization; download authorization and logged access for student/current approver and denial for others; budgets/warnings; integrity rehash; file-storage backup/restore verification; SQLite/PostgreSQL portability coverage where practical.
- **Out of scope:** submission review/check declarations/evaluations/dossier grants/notifications; archive inspection/AV scanning implementation; object storage cutover; public downloads (Phase 5).
- **Detail budget:** auxiliary media types/extensions, per-file limits/config, capacity thresholds/cleanup, upload mechanics/error details, validation-port configuration, and exact endpoint/schema names close in P3.2 spec/tests.
- **Spec:** [spec-002-submission-storage-files.md](spec-002-submission-storage-files.md) — frozen at P3.2 kickoff (2026-12-19).
- **Kickoff:** 2026-12-19; owner: Project owner; contract frozen. P3.2 runs in parallel with P3.1; its migration `0041_submission_storage_versioning` revises P3.1's `0040_term_enrolment_lifecycle` and follows it in the merged linear chain.
- **Slices:** (1) `Submission`/`SubmissionVersion`/`FileObject` models, shared enums, migration `0041_submission_storage_versioning`, storage port/local content-addressed volume, validation port, limits/budget configuration, and cleanup/integrity helpers; (2) streamed multipart upload with durability ordering, idempotency/dedupe, attempt/deadline/lock serialization, P3.1 transition integration, read/download endpoints, authorization/access-log boundary, and P3.3/P3.4 lock/read interfaces; (3) worker/CLI cleanup, integrity verification, budget metrics, backup/restore integration, mandatory upload-concurrency and failure-injection suites, authorization/OpenAPI/client/docs updates; (4) package verification and close-out evidence.
- **Status:** Complete — verified 2026-12-20.
- **Close-out:** Complete — verified 2026-12-20 (implementation commit `42f4e95`; verified on schema head `0043_dossier_access_deadlines_reminders`). Evidence: `tests/test_submissions_flow.py` (first upload/replacement, authorization/download scopes, idempotency replay/conflict/dedupe/hook, validation/filename sanitization, limits/inspection/cleanup/storage failure, deadline/lock/integrity, concurrent upload/replacement/same-key races), `tests/test_submission_operations.py` (`0041` migration/downgrade, local storage safety, cleanup/CLI, metrics/capacity, backup/restore), and `tests/p32_support.py`; `make check` (`backend 423 passed, 1 skipped, 5 deselected, 87.67% coverage; frontend 351 tests passed; lint/typecheck/schema/api checks and production build green`), `make schema-check`, and `make api-check` green. Documentation updated in authorization, API, database, notification, and security guides. No open P3.2 register items.

### P3.3 — Checks and approver review

- **Outcome:** the current approver can declare plagiarism/format checks, complete a versioned advisor rubric evaluation and optional private notice, and approve the active version for defence or leave it unapproved; `VICEDEAN` can exercise the reasoned exceptional Academic Administration approval path; clerks cannot record checks or intervene in stale reviews; the versioned evaluation-scheme/rubric administration API and UI exist with only advisor rubrics active.
- **Interfaces:** `CheckResult`, `EvaluationScheme`, `Rubric`, `RubricDimension`, advisor `Evaluation`, `PrivateApproverNotice`, `ExceptionalApproval`; check declaration endpoints; rubric/evaluation save/submit/read endpoints; private-notice submission; approver queue; normal approval command; `VICEDEAN`-only exceptional-approval command; evaluation-scheme admin API and UI; snapshot/freeze interfaces consumed by P3.4.
- **Acceptance tests:** mandatory both affirmative passed/no-issue declarations with optional notes; approver-only check recording and clerk denial; advisor rubric dimension/weight/score/arithmetic/snapshot validation; draft editable until approval then frozen; fresh checks/evaluation for a new version before approval; no request-changes action/state/reason/notification/endpoint; normal approval before deadline; post-deadline normal rejection; external-advisor and non-approver denial; `VICEDEAN`-only exceptional approval, reason/audit, reuse of valid current-approver records and recording only missing records, active-version requirement, no submission/CANCELLED denial, pre/post deadline and `EXPIRED` rules under later-attempt limit, same freeze/lock/no-reversal/dossier effects; exceptional record/audit/deadline override; administrative schemes/rubrics versioning, permissions, validation, audit, and historical immutability; private notice optional/frozen/committee-only/student-invisible; upload lock after approval.
- **Out of scope:** committee rubrics/global weights/final calculation/honors/results (Phase 4); submission file storage internals (P3.2); dossier projection/access grants/notification delivery (P3.4); allowed check/approval UI beyond role surfaces (P3.5).
- **Detail budget:** check outcome/API fields, exceptional reason/evidence policy, private-notice shape/length, initial scheme/rubric seeds, admin workflow/role split, and audit fields close in P3.3 spec/tests.
- **Spec:** [spec-003-checks-advisor-evaluation-approval.md](spec-003-checks-advisor-evaluation-approval.md) — frozen at P3.3 kickoff (2026-12-20).
- **Kickoff:** 2026-12-20; owner: Project owner; contract frozen. P3.3 follows the P3.1/P3.2 contracts; its migration `0042_checks_advisor_evaluation` revises P3.2's `0041_submission_storage_versioning` and follows it in the merged linear chain.
- **Slices:** (1) `CheckResult`/`EvaluationScheme`/`Rubric`/`RubricDimension`/advisor `Evaluation`/`PrivateApproverNotice`/`ExceptionalApproval` models, shared enums, migration `0042_checks_advisor_evaluation` with the seeded undergraduate/master active advisor schemes, evaluation policy/snapshot validation, and P3.3 permissions; (2) versioned evaluation-scheme administration API and functional `/admin/evaluation-schemes` UI with draft/copy/edit/validation/activation/retirement, reads, audits, and historical immutability; (3) approver queue/review context, check declarations, advisor evaluation draft/save/submit/freeze/snapshot, private notice draft/clear/freeze, normal approval before deadline with P3.1/P3.2 lock integration and P3.4 approval hook; (4) `VICEDEAN` exceptional review/approval path with reason/category/audit, later-attempt/eligibility rules, reuse and record-missing checks/evaluation/notice, tests, authorization, OpenAPI/client, and package verification/close-out evidence.
- **Status:** Complete — verified 2026-12-20.
- **Close-out:** Complete — verified 2026-12-20 (implementation commit `42f4e95`; verified on schema head `0043_dossier_access_deadlines_reminders`). Evidence: `tests/test_reviews_schemes.py` (`0042` migration/seeds/downgrade, scheme read permissions, draft/activation/audit), `tests/test_reviews_contract.py` (exact half-up arithmetic and binding, evaluation/notice validation, authorization/queue/operational metadata, exceptional guard, permission grants), `tests/test_reviews_flow.py` (checks/evaluation/notice/normal approval, fresh review/deadline boundaries, prerequisites/validation, concurrent approvals), `tests/test_reviews_exceptional.py` (record reuse, missing records, authorization/eligibility), and `frontend/src/pages/EvaluationSchemes.test.tsx` (admin UI role guard/list/create/edit/validation/stale/activate, CA/EN copy); `make check` (`backend 423 passed, 1 skipped, 5 deselected, 87.67% coverage; frontend 351 tests passed; lint/typecheck/schema/api checks and production build green`), `make schema-check`, `make api-check`, and `make visual` (`43 passed, 3 skipped at 390/1440 px`) green. Documentation updated in authorization, API, database, notification, and security guides. No open P3.3 register items.

### P3.4 — Approval, dossier, access, and reminders

- **Outcome:** approval freezes the active version and creates the committee dossier/access grants; downloads are authorized and logged; committee replacement revokes/grant history is preserved; deadline expiry appointment/committee reconciliation is coordinated; notifications and reminders are queued transactionally and delivered idempotently; exceptional approval and post-deadline reconciliation use the same dossier path.
- **Interfaces:** `SubmissionAccessGrant`, dossier projection/read endpoints, dossier/file download endpoints, access-log read endpoint, notification/reminder outbox events and templates, reminder schedule/dedupe interface, expiry appointment/committee reconciliation interface, post-deadline exceptional-approval eligibility/appointment reconciliation interface, policy-configured reminder timing hooks.
- **Acceptance tests:** dossier composition (approved manuscript, optional auxiliary, private notice, available defence details; never advisor evaluation/checks); committee access from approval without firm appointment; appointment details when available; committee replacement revoke/new grant preserving history; student/committee/approver/sensitive access denials; access-log authorization/logging; student approval and committee dossier notifications in transaction/actor-silent/consolidated/localized; no email outside transaction/worker; reminder idempotency across restarts/replays/late worker; expiry cancellation notification consolidated; provisional/firm ordinary appointment cancellation, blocked ordinary scheduling, active scheduling-run exclusion, committee history/reuse; exceptional approval notifications/audit; post-deadline exceptional approval suppresses/clears unexercised `additional_call_eligible_at` visibility and reconciles cancelled appointments; later-attempt targeting.
- **Out of scope:** submission upload/storage internals (P3.2); check/rubric/approval action implementation (P3.3); Phase 4 committee evaluations/results; direct object storage/email provider changes.
- **Detail budget:** access-log/audit fields/retention, notification templates/recipients, reminder lead times/escalation, exact reconciliation fields, and exact permission/API/UI/test names close in P3.4 spec/tests with P3.1 coordination.
- **Spec:** [spec-004-dossier-access-deadlines-reminders.md](spec-004-dossier-access-deadlines-reminders.md) — frozen at P3.4 kickoff (2026-12-20).
- **Kickoff:** 2026-12-20; owner: Project owner; contract frozen. P3.4 follows the P3.1–P3.3 contracts; its migration `0043_dossier_access_deadlines_reminders` revises P3.3's `0042_checks_advisor_evaluation` and follows it in the merged linear chain.
- **Slices:** (1) `SubmissionAccessGrant`/`SubmissionAccessLog` models, shared enums, migration `0043_dossier_access_deadlines_reminders` with active-grant backfill and append-only access-log guards, P3.4 permissions, and grant sync on approval/committee creation/replacement; (2) dossier projection and attempt/appointment dossier read/download endpoints with active-grant/current-committee authorization, frozen private notice inclusion, storage streaming/access logging, and the authorized access-log reader with append-only retention; (3) P3.1/P3.2/P3.3 hook wiring for upload notifications, approval notifications/grants/dossier, expiry consolidated notifications, exceptional-approval eligibility/appointment reconciliation, notification templates/recipients/dedupe/consolidation, and the bounded idempotent reminder worker with lead-time policy; (4) authorization/query-count/concurrency/migration/notification/reminder tests, OpenAPI/client/docs updates, and package verification/close-out evidence.
- **Status:** Complete — verified 2026-12-20.
- **Close-out:** Complete — verified 2026-12-20 (implementation commit `a28c360`; verified on schema head `0043_dossier_access_deadlines_reminders`). Evidence: `tests/test_p34_migration.py` (`0043` populated P3.3 backfill and downgrade), `tests/test_p34_dossier.py` (approval grants/dossier/access log, access-log reader permissions/filters/immutability, pre-approval and membership-removal denials, committee replacement revoke/grant, P3.2 download access rows), `tests/test_p34_notifications.py` (exact CA/EN template catalogue, upload/approval/committee activation/expiry consolidation/exceptional approval path), and `tests/test_p34_reminders.py` (student 7d/2d, approver wait/deadline thresholds, batch/config validation, worker wiring/failure isolation); `make check` (`backend 423 passed, 1 skipped, 5 deselected, 87.67% coverage; frontend 351 tests passed; lint/typecheck/schema/api checks and production build green`), `make schema-check`, and `make api-check` green. Documentation updated in authorization, API, database, notification, and security guides. No open P3.4 register items.

### P3.5 — UI and role surfaces

- **Outcome:** role-specific screens expose the accepted Phase 3 flows: student submission/version/history and deadline status; approver queue/checks/advisor rubric/private notice/decision; evaluation-scheme/rubric administration and version management; committee dossier/download; oversight/status/reminder surfaces; bilingual CA/EN resources; visual checks at 390/1440 px.
- **Interfaces:** P3.1–P3.4 APIs and projections; existing route/navigation metadata, i18n catalogue, shared drawers/tabs/tables, `ProblemAlert` error-copy boundary, authorization guards.
- **Acceptance tests:** role visibility and object-access hides; student upload/replacement/history/download and status/deadline next actions; approver queue, affirmative checks, rubric draft/save/submit, optional private notice, approve action, no request-changes affordance; exceptional approval UI restricted to `VICEDEAN` with mandatory reason and audit visibility; evaluation-scheme admin screens version management/validation; committee dossier/download with private-notice visibility and no advisor evaluation; oversight/status/reminder displays; Catalan/English copy; visual checks at 390 and 1440 px; no raw API `detail` as primary error copy.
- **Out of scope:** new domain behavior or policy changes; Phase 4/5 screens; production-only fixture/test controls.
- **Detail budget:** screen layout, empty/loading/error states, mobile behavior, and exact bilingual copy close in P3.5 spec/tests under the frontend style guide.
- **Spec:** none scheduled; the package contract is this plan and the [frontend style guide](../../guides/frontend-style-guide.md), with screen-local details closed in P3.5 tests.
- **Kickoff:** 2026-12-20; owner: Project owner; contract frozen. No scheduled spec is required at kickoff; P3.5 consumes the P3.1–P3.4 APIs and projections with no new domain tables or migrations.
- **Slices:** (1) Shared Phase 3 frontend foundation: generated API client wrappers and hooks for the P3.1–P3.4 contracts, role-sensitive routes/navigation/authorization guards, shared upload/download/dossier/notice/rubric/status primitives, CA/EN catalogue additions, and `ProblemAlert` mappings for the new stable problem codes; (2) student submission and deadline surface in My Thesis/workspace: attempt/submission status, deadline and additional-call next actions, first/replacement upload with expected-active-version and idempotency, localized validation feedback, version history, own file downloads, approved/locked/expired states, and role-visibility tests; (3) approver review, exceptional-approval, and evaluation-scheme administration surfaces: approver queue and review, check declarations, advisor rubric draft/save/submit, optional private notice, approval action without any request-changes affordance, `VICEDEAN` exceptional review/approval with mandatory reason/category and missing-record inputs, audit/override visibility, and versioned evaluation-scheme/rubric admin/version management; (4) committee dossier and oversight surfaces plus package verification: current-committee dossier projection/download with private notice and available appointment details (never checks or advisor evaluation), role-scoped operational/oversight status/reminder/access-log views, complete CA/EN copy, responsive 390/1440 px visual checks, authorization/route/frontend tests, and package verification/close-out evidence.
- **Status:** Complete — verified 2026-12-20.
- **Close-out:** Complete — verified 2026-12-20 (implementation commit `31c12a0`; verified on schema head `0043_dossier_access_deadlines_reminders`). Evidence: student submission/upload/history/download/status and deadline surfaces; approver queue/review/checks/rubric/notice/decision without request-changes affordance; `VICEDEAN`-only exceptional approval UI with mandatory reason/audit; evaluation-scheme admin UI; committee dossier/download and operational access-log/oversight/reminder views; CA/EN catalogue additions and `ProblemAlert` primary-copy mappings; `make check` (backend 451 passed, 2 skipped, 5 deselected, 87.84% coverage; frontend 59 test files / 372 tests passed; lint/typecheck/schema/api checks and production build green), `make visual` (`53 passed, 3 project-specific skips at 390/1440 px`), and `make api-check` green. Documentation updated in the frontend/phase guides. No open P3.5 register items. <mark class="revision">Phase 3 was accepted by the Project owner on 2026-12-25 in [acceptance.md](acceptance.md).</mark>

### P3.6 — Quality, fixtures, and acceptance

- **Outcome:** phase-wide verification, fixture/volume extension, mandatory thesis-upload concurrency evidence, backup/restore checksum evidence, retained load baseline, OpenAPI/client sync, documentation freshness, and the Phase 3 acceptance/handoff records.
- **Interfaces:** CI checks (`make check`, `make visual`, `make schema-check`, `make api-check`), P2.9 fixture tool and isolated volume stack, mandatory upload-concurrency test suite, migration chain, OpenAPI/generated client, delivery docs.
- **Acceptance tests:** migrations fresh/populated from `0039`; authorization matrix/object-level access; invariant/concurrency/storage failure tests; mandatory thesis-upload concurrency tests on SQLite and PostgreSQL portability coverage; bounded-read query-count tests; single-degree and DDST E2E paths; extended P2.9/isolated volume scenarios including submission/approval/dossier/expiry, single-degree/DDST, snapshot/interim time probes, small valid synthetic files/metadata, targeted per-file limit boundaries, fixture cleanup/verification, and backup/restore file checksum verification; no new standalone upload/deadline load benchmark; measure P3.6 baseline and set numeric thresholds; visual checks; documentation updates; acceptance and handoff.
- **Out of scope:** new features or policy; production-only fixture routes; large multi-GB stress dataset; formal human walk/manual script unless separately ordered; evaluation clock.
- **Detail budget:** exact numeric thresholds, fixture generation/cleanup/metadata, limit-test mechanics, scenario names/coverage matrix, and optional catalogue wording close in P3.6 spec/tests.
- **Spec:** [spec-005-fixtures-volume-acceptance.md](spec-005-fixtures-volume-acceptance.md) — frozen at P3.6 kickoff (2026-12-20).
- **Kickoff:** 2026-12-20; owner: Project owner; contract frozen. P3.6 follows the P3.1–P3.5 contracts and adds no domain tables, migrations, or production routes; it owns tests, fixture/volume data, and acceptance/handoff documentation only.
- **Slices:** (1) phase-wide contract verification: consolidated Phase 3 authorization/object-access matrix, fresh/populated migration chain from `0039_topic_request_access` through `0043_dossier_access_deadlines_reminders`, invariant/concurrency/storage-failure and PostgreSQL portability coverage, single-degree and DDST E2E paths through submission/approval/dossier/expiry, backup/restore checksum verification, OpenAPI/client drift, and documentation freshness; (2) bounded-read and boundary suites: query-count tests with fixed ceilings for student/calendar/submission, approver queue/review, dossier, access-log, and oversight reads; deterministic synthetic fixture-file helper; targeted generated/sparse per-file-limit boundary tests and cleanup/orphan assertions; (3) P2.9 and volume fixture extension: four new service-first scenarios (`submission-review`, `submission-approved`, `submission-expired`, `submission-ddst-additional`) with deterministic PDF/ZIP files, metadata/checksum/verification/cleanup and catalogue updates; volume profile submission/review/approval/dossier/expiry dataset, manifest summary, storage-port files, extended verification, and volume API/browser baseline probes and thresholds; update operations docs; (4) P3.6 verification, acceptance, and close-out: run full gates (`make check`, `make visual`, `make schema-check`, `make api-check`, fixture/volume verification, `make volume-verify`/`make volume-baseline`), record P3.6 baseline and evidence, write `acceptance.md` and `handoff.md`, and update package/release records per versioning policy.
- **Status:** Complete — verified 2026-12-20 (implementation commit `c295eb0`; schema head `0043_dossier_access_deadlines_reminders`); acceptance record and handoff written. <mark class="revision">Phase 3 accepted 2026-12-25; final closure evidence is in [acceptance.md](acceptance.md) §2.2.</mark>
- **Close-out:** Complete — verified 2026-12-20 (implementation commit `c295eb0`; verified on schema head `0043_dossier_access_deadlines_reminders`). Evidence: `tests/test_p36_migrations.py` (linear chain and populated `0039`→`0043`→`0039`→head), `tests/test_p36_authorization.py` (seven-role Phase 3 matrix and object/mutation denials), `tests/test_p36_query_counts.py` (all spec-005 §5.1 ceilings and growth comparisons), `tests/test_p36_limits.py` (manuscript/auxiliary limit boundaries and cleanup), `tests/test_p36_fixtures.py` (four Phase 3 scenarios, exact synthetic files/checksums/metadata, idempotent re-apply, expiry clock probes, dossier visibility), `tests/test_p36_backup_restore.py` (multi-version backup/restore checksum, clean restore, API byte equality, tamper detection), `tests/test_p36_volume_baseline.py`, `tests/test_phase3_e2e.py` (single-degree and DDST/additional/expiry paths), extended `tests/test_cli_volume.py` (scale-1/2 apply/verify and scale 2–4 counts), and extended `tests/test_postgres_smoke.py` (2 passed locally on ephemeral PostgreSQL 16); `make check` (backend 451 passed, 2 skipped, 5 deselected, 87.84% coverage; frontend 59 test files / 372 tests passed; lint/typecheck/schema/api checks and production build green), `make visual` (53 passed, 3 project-specific skips at 390/1440 px), `make schema-check`, `make api-check`, `make test-load` (3 passed, 2 PostgreSQL variants skipped, 453 deselected), `make volume-up` + `make volume-verify` (`92/92 checks passed`), and `make volume-baseline` (29 API probes, 13 browser routes under fixed thresholds; measured values in `docs/operations/volume-baseline.md`). Documentation updated in the fixture/volume/operations guides, CI policy, Phase 3 spec-005 revision, [acceptance.md](acceptance.md), and [handoff.md](handoff.md). <mark class="revision">Phase 3 was accepted by the Project owner on 2026-12-25; final gates and CI passed on code commit `97b2981`; release record/tag finalization remains under the release-versioning policy.</mark> No open P3.6 register items.

## 5. Interfaces and sequencing

- P3.0 is complete.
- P3.1 and P3.2 start in parallel after P3.0; their contracts are independent, but the merged migration chain is linear from `0039_topic_request_access`.
- P3.3 starts once attempt transitions and submission/version storage are stable; it consumes P3.1 attempt transition interfaces and P3.2 active-version/file interfaces.
- P3.4 starts after P3.3 contracts are stable; it consumes P3.1 expiry/appointment hooks, P3.2 files, and P3.3 approval/check/evaluation/exception snapshots.
- P3.5 ships UI slices with each stable API contract; each screen ships with its API, tests, and CA/EN copy in the same increment.
- P3.6 runs continuously for quality gates and closes the phase with fixtures, volume/performance evidence, acceptance, and handoff.

Cross-package interfaces to fix before dependent packages start:

- **Term-enrolment, attempt, and deadline contract (P3.1 → P3.3/P3.4/P3.5):** aggregate and attempt states/transition commands, deadline evaluation/expiry event, later-attempt guard, exceptional-approval transition entry point, Q-012 projections, and appointment/committee reconciliation hooks.
- **Submission/version/file contract (P3.2 → P3.3/P3.4/P3.5):** `Submission`/`SubmissionVersion`/`FileObject`, active-version selection/lock, storage validation port, upload/download authorization, checksum/retention semantics, and durable write/idempotency behavior.
- **Review/evaluation/exceptional-approval contract (P3.3 → P3.4/P3.5):** check declaration fields/rules, rubric/evaluation snapshot, private-notice shape, approver queue/approval/exceptional-approval commands, and admin scheme API/UI contract.
- **Dossier/access/notification/reminder contract (P3.4 → P3.5):** dossier projection contents, access grants/revocation history, access-log reads, notification templates/recipients/consolidation, reminder schedule/dedupe, and post-deadline reconciliation.
- **Fixture/volume/verification contract (all → P3.6):** fixture scenarios, synthetic file/metadata generation, upload-concurrency test harness, query-count fixtures, backup/restore drill, and acceptance-evidence mapping.

Freeze points: the phase contract freezes at plan approval; a package contract freezes when the package starts. After a freeze, changes need evidence and the appropriate amendment.

## 6. Data model and migration map

| Package | New or changed entities | Migration notes |
|---|---|---|
| P3.1 | `TermEnrolment` (new); `ThesisAttempt` reassessment (`term_enrolment_id`, transition fields, `additional_call_eligible_at` semantics); `ThesisTermOutcome` optional `TermEnrolment` link | New aggregate/table, backfill from Phase 2 attempts, global partial unique active term enrolment per student, link/index changes; preserve existing attempt/term-outcome history; conflicting active rows fail closed and are reported. No new eligibility table. |
| P3.2 | `Submission`, `SubmissionVersion`, `FileObject` | New tables and unique partial active-version constraint; file metadata only, no binary content in DB; content-addressed storage behind port. No changes to TermEnrolment tables. |
| P3.3 | `CheckResult`, `EvaluationScheme`, `Rubric`, `RubricDimension`, advisor `Evaluation`, `PrivateApproverNotice`, `ExceptionalApproval` | New versioned scheme/rubric tables and snapshots; check/evaluation/exception records linked to active version/attempt; concrete private-notice storage shape chosen in P3.3 spec. |
| P3.4 | `SubmissionAccessGrant`; access-log linkage; reminder/notification usage | New grant table/history; reuse existing outbox/notification tables; add reminder schedule support only if existing model cannot represent required dedupe/fields. |
| P3.5 | None | UI/i18n/route/navigation only. |
| P3.6 | None | Tests, fixture/volume data, documentation only. |

The migration chain is linear from `0039_topic_request_access`. Each package adds its own Alembic revision; no package edits a prior revision. Fresh and populated database upgrade tests are mandatory in each package and at acceptance. Exact table prefixes, field names, constraint names, and revision identifiers freeze in the owning package spec.

## 7. Authorization and API surface

### 7.1 Permission families and role matrix

These are the authoritative Phase 3 permission families. Every endpoint also enforces object-level relationships: current approver relation, current committee membership/access grant, own attempt/version ownership, current committee relation, and single-school scope. Existing Phase 2 management-read restrictions remain in force and are not widened.

| Permission | Purpose / gate |
|---|---|
| `SUBMISSION_READ_SELF` | Student reads own submission, versions, status, and history |
| `SUBMISSION_UPLOAD` | Student uploads first/replacement version on own permitted attempt before approval/deadline |
| `SUBMISSION_DOWNLOAD_SELF` | Student downloads own active and superseded files |
| `SUBMISSION_APPROVER_READ` | Current approver reads submission/version history for assigned thesis |
| `SUBMISSION_CO_ADVISOR_READ` | Internal teacher co-advisor reads submission metadata and active/prior files read-only for the thesis |
| `SUBMISSION_REVIEW` | Current approver saves/submits advisor rubric evaluation and private notice |
| `CHECK_RECORD` | Current approver records/updates check declarations |
| `SUBMISSION_APPROVE` | Current approver approves active version for defence before deadline |
| `SUBMISSION_EXCEPTIONAL_APPROVAL` | `VICEDEAN`-only exceptional Academic Administration path: missing checks/rubric, exceptional approval, exception/deadline-override record |
| `SUBMISSION_DOSSIER_READ` | Current committee member or authorized oversight reader reads approved dossier projection |
| `SUBMISSION_DOSSIER_DOWNLOAD` | Current committee member or authorized oversight reader downloads approved dossier files |
| `SUBMISSION_OPERATIONAL_READ` | Clerk/vice-dean/superuser operational metadata/status read without private evaluation, notice content, or file content |
| `SUBMISSION_ACCESS_LOG_READ` | Authorized oversight/audit read of sensitive download/access log |
| `TERM_ENROLMENT_READ` | Own/relationship/operational/oversight read of term enrolments and attempts |
| `TERM_ENROLMENT_CORRECTION` | Privileged term-enrolment removal/replacement correction |
| `EVALUATION_SCHEME_READ` | Read versioned evaluation schemes/rubrics for permitted roles |
| `EVALUATION_SCHEME_WRITE` | Administer versioned evaluation schemes/rubrics |

| Role | Phase 3 permissions and scope |
|---|---|
| `STUDENT` | `SUBMISSION_READ_SELF`, `SUBMISSION_UPLOAD`, `SUBMISSION_DOWNLOAD_SELF`, `TERM_ENROLMENT_READ` (own); own status/deadlines/notifications; never sees checks, private notice, advisor evaluation, dossier, or other student data |
| `TEACHER` (current approver) | `SUBMISSION_APPROVER_READ`, `SUBMISSION_REVIEW`, `CHECK_RECORD`, `SUBMISSION_APPROVE`, `TERM_ENROLMENT_READ` (assigned), `EVALUATION_SCHEME_READ`; object-scoped to current approver relation |
| `TEACHER` (internal co-advisor) | `SUBMISSION_CO_ADVISOR_READ`, `EVALUATION_SCHEME_READ`; object-scoped to the thesis co-advisor link; read-only metadata and active/prior file download in non-approved and approved states; no review/check/evaluation/private-notice/approval/dossier/access-log rights; external co-advisors have no account |
| `TEACHER` (current committee member) | `SUBMISSION_DOSSIER_READ`, `SUBMISSION_DOSSIER_DOWNLOAD`, `EVALUATION_SCHEME_READ`; object-scoped to current committee/access grant after approval; never sees advisor evaluation, checks, or superseded versions |
| `VICEDEAN` | `SUBMISSION_EXCEPTIONAL_APPROVAL`, `SUBMISSION_OPERATIONAL_READ`, `SUBMISSION_ACCESS_LOG_READ`, `SUBMISSION_DOSSIER_READ`, `SUBMISSION_DOSSIER_DOWNLOAD`, `TERM_ENROLMENT_READ`, `EVALUATION_SCHEME_READ`; exceptional path only for approval/evaluation/checks; read-only approved-dossier oversight for all degrees without a grant; no normal approver powers or general substitution/delegation |
| `CLERK_PLAIN` | `SUBMISSION_OPERATIONAL_READ`, `TERM_ENROLMENT_READ`, `EVALUATION_SCHEME_READ`; no check recording, review intervention, dossier/evaluation/private-notice content, or correction authority |
| `CLERK_ADMIN` | `SUBMISSION_OPERATIONAL_READ`, `SUBMISSION_ACCESS_LOG_READ`, `TERM_ENROLMENT_READ`, `TERM_ENROLMENT_CORRECTION`, `EVALUATION_SCHEME_READ`; no check recording or stale-review intervention; no academic approval/evaluation authority |
| `DEGREE_COORDINATOR` | `SUBMISSION_DOSSIER_READ`, `SUBMISSION_DOSSIER_DOWNLOAD` plus existing degree-scoped oversight reads; read-only approved-dossier oversight restricted to active degree scopes without a grant; full Phase 4 defence-act results deferred |
| `SUPERUSER` | Audited privileged technical override within invariants (including `SUBMISSION_OPERATIONAL_READ`, `SUBMISSION_ACCESS_LOG_READ`, `TERM_ENROLMENT_READ`, `TERM_ENROLMENT_CORRECTION`, `EVALUATION_SCHEME_READ/WRITE`); `SUBMISSION_EXCEPTIONAL_APPROVAL` is reserved to `VICEDEAN`; normal approver/committee object checks still require the relationship |
| External advisor | No account, permission, review/approval, or submission access; configured non-application notifications only |

Permission names above are fixed for Phase 3. If an implementation detail requires an adjustment, record it through a plan amendment before changing the role matrix. Existing permissions (`THESIS_READ`, `AUDIT_READ`, management-read permissions, etc.) continue to apply where relevant and are not widened by Phase 3.

### 7.2 API endpoint families

Exact payloads, action names, and schemas freeze in package specs and OpenAPI/client updates. Candidate families from the planning brief are the baseline:

| Package | Endpoint/interface focus |
|---|---|
| P3.1 | `GET /me/term-calendar` updated Q-012 semantics; `GET /theses/{thesis_id}/term-enrolments`; `GET /term-enrolments/{term_enrolment_id}`; `POST /term-enrolments/{term_enrolment_id}/remove`; `POST /term-enrolments/{term_enrolment_id}/replace`; attempt/read transitions and internal deadline/backfill job interfaces |
| P3.2 | `GET /attempts/{attempt_id}/submission`; `POST /attempts/{attempt_id}/submissions` multipart; `GET /submissions/{submission_id}`; `GET /submission-versions/{version_id}`; `GET /submission-versions/{version_id}/files/{file_kind}`; authorized downloads and version history reads |
| P3.3 | `POST /submission-versions/{version_id}/checks`; `POST /submission-versions/{version_id}/approver-review`; `POST /submission-versions/{version_id}/approve`; `POST /submission-versions/{version_id}/exceptional-approval` (`VICEDEAN` only); `GET /approver/submissions`; `GET /evaluation-schemes`; `GET /evaluation-schemes/{scheme_id}`; `POST /admin/evaluation-schemes` |
| P3.4 | `GET /defence-appointments/{appointment_id}/dossier`; `GET /defence-appointments/{appointment_id}/dossier/files/{file_kind}`; `GET /submission-versions/{version_id}/access-log`; internal notification/reminder/reconciliation interfaces |
| P3.5 | Consumes the above APIs; no new domain operations beyond authorized reads/actions |
| P3.6 | None; tests/fixtures/docs |

Every mutation uses existing authentication/CSRF/origin, optimistic versions/`If-Match`, idempotency keys where retryable, audit, and outbox conventions. Lists are bounded/paginated with explicit filters; no full-scope Python per-row fan-out. Errors use RFC 9457 problem details and stable codes; OpenAPI and generated client stay in sync.

## 8. Specs and detail closure

Focused specs are just-in-time:

| Spec | Package | Kickoff trigger | Stop condition |
|---|---|---|---|
| [spec-001-term-enrolment-attempt-lifecycle.md](spec-001-term-enrolment-attempt-lifecycle.md) | P3.1 | P3.1 kickoff — frozen 2026-12-19 | Term-enrolment/attempt/deadline/backfill contract tests pass |
| [spec-002-submission-storage-files.md](spec-002-submission-storage-files.md) | P3.2 | P3.2 kickoff — frozen 2026-12-19 | Submission storage/upload/download/validation/concurrency contract tests pass |
| [spec-003-checks-advisor-evaluation-approval.md](spec-003-checks-advisor-evaluation-approval.md) | P3.3 | P3.3 kickoff — frozen 2026-12-20 | Check, rubric/evaluation, private notice, approver review, exceptional approval, and scheme admin contract tests pass |
| [spec-004-dossier-access-deadlines-reminders.md](spec-004-dossier-access-deadlines-reminders.md) | P3.4 | P3.4 kickoff — frozen 2026-12-20 | Dossier/access-log/notifications/reminders/appointment+eligibility reconciliation contract tests pass |
| [spec-005-fixtures-volume-acceptance.md](spec-005-fixtures-volume-acceptance.md) | P3.6 | P3.6 kickoff — frozen 2026-12-20 | Fixture/volume/performance/concurrency/evidence contract tests pass |

P3.5 has no scheduled spec; its UI contract is this plan plus the frontend style guide, unless a local cross-cutting UI contract needs one at kickoff.

A local detail closes in the package spec or test. It enters the [detail register](detail-register.md) only if it crosses a package boundary or must be deferred beyond the package. Defects go to `bugs-NNN`; scope changes go to `plan-amend-NNN`.

Package planning and technical contracts have separate homes. This plan records package outcome, boundaries, kickoff, slices, status, acceptance, and close-out. Specs record only technical contracts; they do not carry package status, kickoff, slices, acceptance ownership, or close-out. Split specs by audience/contract boundary; keep one contract per spec and link related specs instead of copying.

## 9. Verification and acceptance

- Unit and integration tests for every package contract.
- Migration from `0039_topic_request_access` on fresh and populated databases; linear Alembic chain.
- Authorization matrix and object-level access for every Phase 3 role and endpoint; preserved Phase 2 management-read restrictions.
- Invariant, concurrency, storage-failure, checksum, durability, idempotency, and failure-injection tests for storage and deadlines.
- Mandatory automated thesis-upload concurrency tests in the normal fast integration suite, including SQLite and PostgreSQL portability coverage where practical.
- Q-012 deadline/calendar tests, including no time-only fallback, expiry/approval serialization, late worker/restart safety, and bounded backfill dry-run/apply.
- Bounded-read/query-count tests for student submission/calendar, approver queue, committee dossier, and oversight reads; no per-row query fan-out.
- Single-degree and DDST E2E paths from enrolment through approval, dossier distribution, and deadline expiry/additional-call hand-off.
- Extended P2.9 fixture tool and isolated volume fixture with submission/approval/dossier/expiry, single-degree/DDST, snapshot/interim time probes, small valid synthetic files/metadata, targeted per-file-limit boundaries, cleanup/verification, and file-storage backup/restore checksum verification.
- No standalone upload/deadline load benchmark in Phase 3; retain existing 224-target committee/scheduling `make test-load`, and add a focused benchmark only if P3.6 evidence justifies an amendment.
- Visual checks at 390 and 1440 px for new role surfaces; human role walk optional/informal unless formally ordered.
- `make check`, `make visual`, `make schema-check`, `make api-check`, OpenAPI/client drift, and documentation freshness.
- Write `acceptance.md` only after implementation evidence exists, mapping every definition-of-done item to evidence; then write `handoff.md` and tag per release-versioning policy.

## 10. Risks, assumptions, and defaults

| Item | Plan default | Review trigger |
|---|---|---|
| Storage volumes | Local content-addressed volume behind storage port; 40 GB manuscript / 60 GB auxiliary aggregate budgets with warnings | Capacity warnings approach exhaustion; object storage scheduled in Phase 6 |
| Submission versions | No hard version-count cap; immutable versions retained; no automatic deletion | Storage growth/operational evidence cannot be managed with warnings alone |
| Archive/AV scanning | Deferred behind retained validation port | Security requirement or Phase 6 scanner integration |
| Upload concurrency | Mandatory automated concurrency suite in fast tests | If concurrency failures or performance show a bottleneck requiring a focused benchmark |
| Upload/deadline load test | No new standalone load target; existing volume baseline plus targeted tests | P3.6 measurements justify a plan amendment for a focused benchmark |
| Evaluation time | No evaluation clock; fixture snapshot/interim time probes | D6 proposal promoted later through pending process |
| Term-enrolment lifecycle | Accepted D1 aggregate/invariants; migration conflicts fail closed and are reported | Populated-migration evidence shows a legitimate conflict rule requiring plan amendment |
| Pre-Phase-3 backfill | Explicit owner-approved bounded dry-run/audited job; no silent processing | Operations provides deployment cutover scope/evidence |
| Reminder/notification delivery | Actor-silent, consolidated, transactional outbox, worker idempotency | Policy/template/lead-time evidence requires plan amendment |
| Human verification | Automated fixture catalogue current; human walk optional/informal | Owner separately orders a formal walk and manual script |
| SQLite/PostgreSQL | SQLite initial runtime; PostgreSQL portability smoke/coverage preserved | Concurrency/load evidence threatens migration portability or write contention |

## 11. Plan approval checklist

- The phase contract is unchanged, or each change is explicitly recorded.
- D1–D7 and the D4 addendum outcomes are recorded in the planning brief and architecture; D6 remains outside all phases.
- Every package has an owner, contract, interfaces, dependencies, acceptance tests, and a detail budget.
- No open phase-level item lacks an owner, decide-by milestone, and default.
- Specs are scheduled at package kickoff, not written all upfront.
- The [detail register](detail-register.md) was reviewed at plan approval and contains Q-101–Q-113 plus carry-over/non-register routes.
- The migration chain from `0039_topic_request_access`, storage budgets, upload-concurrency verification, and fixture/volume assumptions are accepted.
- The plan is approved by the owner before implementation starts.

**Approval:** Approved by the Project owner on 2026-12-19 as the Phase 3 planning close-out. Implementation starts at P3.1/P3.2 kickoff.
