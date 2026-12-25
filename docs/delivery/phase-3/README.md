<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 58 | 2026-12-25 | Recorded Project owner acceptance on 2026-12-25; updated phase status to accepted/closed at schema head `0047_defence_calendar_agenda`, refreshed acceptance/handoff records with final gates/CI on `97b2981`, marked amendments closed, and advanced the next step to the `v0.4.0` release record/tag and Phase 4. | — |
| 57 | 2026-12-25 | Froze the Phase 3 closure scope through `90be51e` (base P3.1–P3.6, Amendments 001–003, resolved bugs-001–003, and post-amendment fixes); closed the detail register, reconciled bugs-001 to Resolved, and recorded the remaining closure steps. | — |
| 56 | 2026-12-25 | Added `other_members` to `/me/committees` and replaced the Committee column member count with the other members' short names and full-name tooltips. | — |
| 55 | 2026-12-25 | Removed thesis/dossier access icons from Agenda rows and restored the **Committee / Tribunal** column in the teacher Committee participation table. | — |
| 54 | 2026-12-24 | Extended Amendment 003 testing with parser-based iCalendar export validation and client-style re-import coverage using the dev-only `icalendar` dependency. | `1bdb8ad` |
| 53 | 2026-12-24 | Implemented and verified Amendment 003: teacher duty agenda read/role context, two-tab `/my-defence` page with direct rail **Agenda** entry and past marking, migration `0047_defence_calendar_agenda`, authenticated deterministic `.ics` export with ETag/304 and bounded tombstones, tests, visuals, and documentation. | `81cc0e7` |
| 52 | 2026-12-24 | Updated Amendment 003 page structure: two tabs — **Agenda** first/default (plain agenda) and **Committee participation** second (memberships plus exclusions when present); stacked panels removed from the proposal artifact. | — |
| 51 | 2026-12-24 | Added Amendment 003 requirement: past appointments are clearly marked in the Agenda with an explicit **Past** badge and muted row treatment distinct from upcoming duties. | — |
| 50 | 2026-12-24 | Added the [Agenda page proposal artifact](../../design/agenda-page-proposal.html) for Amendment 003: direct left-rail entry, desktop/mobile Agenda page layout, row anatomy, states, labels, and decision alignment. | — |
| 49 | 2026-12-24 | Added Amendment 003 access requirement: the teacher Agenda must be directly reachable from the left navigation rail through an **Agenda** menu entry. | — |
| 48 | 2026-12-24 | Resolved Amendment 003 decision D7 and recorded owner acceptance: agenda/export window is upcoming plus the past 30 days; teacher duty only (dual-profile own student defence excluded); approved labels **Agenda** and **Download calendar (.ics) / Descarregar el calendari (.ics)**; all D1–D7 settled and implementation authorized. | — |
| 47 | 2026-12-24 | Resolved Amendment 003 decision D6: persist an explicit per-defence calendar event key and monotonic revision/change counter via migration rather than deriving UID/SEQUENCE from the appointment supersession chain. D7 remains pending. | — |
| 46 | 2026-12-24 | Resolved Amendment 003 decision D5: explicit bounded `STATUS:CANCELLED` tombstones (same UID, higher `SEQUENCE`) for cancellation, expiry, and replaced-out teachers, with supported-client re-import verification. D6–D7 remain pending. | — |
| 45 | 2026-12-24 | Resolved Amendment 003 decision D4: standard calendar event content only (thesis title, student name, role, room/time, app link); no privacy-minimal export mode. D5–D7 remain pending. | — |
| 44 | 2026-12-24 | Resolved Amendment 003 decision D2: teacher agenda and authenticated `.ics` export include confirmed appointments only; provisional appointments remain internal staff-only. D4–D7 remain pending. | — |
| 43 | 2026-12-24 | Resolved Amendment 003 decision D3: authenticated `.ics` download only; no automatic subscription service, capability URL, feed endpoint, or token persistence. D2 and D4–D7 remain pending. | — |
| 42 | 2026-12-24 | Resolved Amendment 003 decision D1: agenda scope is committee service plus students with an existing advisor, co-advisor, or tutor relationship; removed the separate co-student/observer attendance concept. D2–D7 remain pending. | — |
| 41 | 2026-12-24 | Implemented Amendment 002 (iconography): added shared Lucide-backed `Icon` component and typed semantic registry, migrated all inline SVGs and control/state text glyphs, applied D3/D6 glyph, tooltip, and accessible-label mappings, added icon tokens/action styles and ESLint/static guardrails, published the normative [iconography guide](../../guides/iconography.md), and added 768 px visual coverage. | `a059f7b` |
| 40 | 2026-12-24 | Recorded owner acceptance of Amendment 002 (iconography) and decisions D1–D6: full migration in one pass, curated Lucide subset behind shared `Icon` component/registry, approved glyph mappings, text-glyph scope, dedicated iconography guide, and concise tooltip/object-specific accessible-label standard; implementation pending, no code change. | `f3ec052` |
| 39 | 2026-12-24 | Implemented bugs-003 Batch 4 (item 8): added shared `SelectField`, `SearchableCombobox`, and `SlotPickerField`; added advisor-options and replacement-candidate search/paging and target-slot date filtering/paging; migrated all 69 production selection controls; updated OpenAPI/client, frontend/backend tests, visuals, style guide, API conventions, and pending large-set report. | `05bb1b5` |
| 38 | 2026-12-24 | Recorded owner agreement to the bugs-003 item 8 replacement-UI proposal [selection-controls-proposal.html](../../design/selection-controls-proposal.html) and all recommended decisions D1–D8; implementation pending, no fix applied. | — |
| 37 | 2026-12-24 | Completed bugs-003 item 8 precondition 2: added the replacement-UI proposal [selection-controls-proposal.html](../../design/selection-controls-proposal.html) for owner agreement (shared SelectField, searchable people combobox states and variants, date-grouped slot picker, thresholds/scope/API boundaries, decisions D1–D8); awaiting owner agreement, no fix applied. | — |
| 36 | 2026-12-24 | Completed bugs-003 item 8 precondition 1: indexed [dropdown-inventory.md](dropdown-inventory.md) covering all 69 native `<select>` occurrences across 26 files with option sources/limits, HV/volume/target cardinalities, classification, and required API changes; replacement UI agreement pending, no fix applied. | — |
| 35 | 2026-12-24 | Implemented bugs-003 Batch 3 (item 3): renamed the **Academic facts** attempt-lifecycle fact to **Thesis status / Estat del treball** and kept the operational **Submission / Lliurament** fact unchanged; updated tests, visuals, terminology, and style guide. | `7eb7618` |
| 34 | 2026-12-24 | Implemented bugs-003 Batch 2 (items 4 and 7): rebalanced `/overview?tab=theses` columns with safe header wrapping in Catalan and English; `/my-defence` committee table icon-only Dossier action, normal-weight student names, truncated thesis titles with tooltips, removed Committee column with replacement context in Issue, and Catalan **Informar incidència** copy; updated tests, visuals, guides, and manual. | `374697e` |
| 33 | 2026-12-24 | Implemented bugs-003 Batch 1 (items 1, 2, 5, 6, 9, and 10): process-note footer, stacked version-history files, dossier panel labels/presentation, mobile panel-heading stacking, and stage-state workflow rails; updated tests, guides, and manuals. | `ecf9ffe` |
| 32 | 2026-12-24 | Opened amend-003 filing the teacher TFE duty agenda and idempotent iCalendar export proposal: current visibility and appointment-model assessment, unified agenda, modification/deletion/idempotence contract, security/privacy boundary, proposed direction, and pending owner decisions D1–D7. | — |
| 31 | 2026-12-24 | Filed bugs-003 item 10: student `/theses/{id}` mobile **Thesis process** workflow diagram current-state progress line is too short due to fixed gradient percentages; assessment confirmed, no fix applied. | — |
| 30 | 2026-12-24 | Filed bugs-003 item 9: `/theses/{id}` **Prepare for your defence** panel description squeezed into a narrow column on small viewports; assessment confirmed, no fix applied. | — |
| 29 | 2026-12-24 | Filed bugs-003 item 8: application-wide dropdown usefulness limit, selector component review, and dropdown/cardinality audit — 69 raw selects in 26 files, high-risk people pickers and capped list fetches identified; selector policy and shared select/combobox direction required, no fix applied. | — |
| 28 | 2026-12-24 | Opened amend-002 filing the application iconography audit: current SVG/text-glyph inventory with reproduced icons, confirmed semantic/duplication/accessibility/definition gaps, proposed direction, and pending owner decisions D1–D6. | — |
| 27 | 2026-12-23 | Filed bugs-003 item 7: teacher `/my-defence` committees table UI/copy review — dossier icon action, student weight, title truncation/tooltip, redundant **Committee** column, and Catalan **Informar incidència**; assessment confirmed, no fix applied. | — |
| 26 | 2026-12-23 | Filed bugs-003 item 6: dossier **Current committee** panel rename to **Committee** and alignment with the **Defence appointment** facts presentation; assessment confirmed, no fix applied. | — |
| 25 | 2026-12-23 | Filed bugs-003 item 5: dossier **Approved files** panel rename to **Manuscript and auxiliary material** with approved-version description; assessment confirmed, no fix applied. | — |
| 24 | 2026-12-23 | Filed bugs-003 item 4: vice-dean `/overview?tab=theses` table column widths and Catalan header overlap; layout assessment confirmed, no fix applied. | — |
| 23 | 2026-12-23 | Filed bugs-003 item 3: **Academic facts** **Call status** label assessed against the displayed attempt/thesis lifecycle and the separate operational **Submission** fact; naming decision required, no fix applied. | — |
| 22 | 2026-12-23 | Filed bugs-003 item 2: student thesis workspace **Submission and versions** history table **Files** column overflow and stacked kind/filename/size layout with centered download button; assessment confirmed, no fix applied. | — |
| 21 | 2026-12-23 | Filed bugs-003 item 1: student thesis workspace **Thesis process** note spacing and panel-footer treatment; assessment confirmed, no fix applied. | — |
| 20 | 2026-12-23 | Opened bugs-003 as the collection file for new Phase 3 follow-up bugs and improvements; no observations recorded yet. | — |
| 19 | 2026-12-23 | Recorded implementation and verification of amend-001 (integral text-length categories). | — |
| 18 | 2026-12-23 | Recorded owner acceptance of amend-001 (integral text-length categories); implementation pending. | — |
| 17 | 2026-12-23 | Indexed amend-001 for the integral text-length category redesign moved from bugs-002 item 2. | — |
| 16 | 2026-12-21 | Indexed bugs-002 with the required/optional field-marking standard and general text-field policy split out of bugs-001 item 4 for dedicated assessment. | — |
| 15 | 2026-12-20 | Corrected phase status after premature acceptance: owner acceptance remains pending and `v0.4.0` remains reserved. | — |
| 14 | 2026-12-20 | Recorded owner acceptance of Phase 3, updated phase status and acceptance/handoff record statuses, and closed the release/tag next step. | — |
| 13 | 2026-12-20 | Closed out P3.5 and P3.6: recorded verification evidence and complete statuses, linked the acceptance and handoff records, and updated the next step. | — |
| 12 | 2026-12-20 | Filed bugs-001 for the nginx request-body limit inconsistency with the configured submission file limits and indexed it in the delivery records. | — |
| 11 | 2026-12-20 | Kicked off P3.6: froze spec-005, recorded P3.6 kickoff/status/slices, resolved Q-111–Q-113, and linked the spec in plan. | — |
| 10 | 2026-12-20 | Recorded P3.5 implementation slices delivered with package close-out evidence pending. | — |
| 9 | 2026-12-20 | Closed out P3.1–P3.4: recorded verification evidence and complete statuses, refreshed implementation documentation, and advanced next steps to P3.5. | — |
| 8 | 2026-12-20 | Kicked off P3.5: recorded package-local kickoff, status, and slices in the plan with no scheduled spec required. | — |
| 7 | 2026-12-20 | Recorded P3.4 implementation slices delivered with package close-out evidence pending. | — |
| 6 | 2026-12-20 | Kicked off P3.4: recorded spec-004, resolved Q-104 (P3.4 portion) and Q-109–Q-110, and recorded P3.4 in-progress status. | — |
| 5 | 2026-12-20 | Recorded P3.3 implementation slices delivered with package close-out evidence pending. | — |
| 4 | 2026-12-20 | Kicked off P3.3: recorded spec-003, resolved Q-107–Q-108, and recorded P3.3 in-progress status; refreshed P3.1/P3.2 status to implementation delivered with close-out pending. | — |
| 3 | 2026-12-19 | Kicked off P3.2: recorded spec-002, resolved Q-105–Q-106, and recorded P3.2 in-progress status alongside P3.1. | — |
| 2 | 2026-12-19 | Kicked off P3.1: recorded spec-001 and P3.1 in-progress status; P3.2 remains ready for kickoff. | — |
| 1 | 2026-12-19 | New document. Phase 3 phase index, phase contract, accepted planning decisions D1–D7 with the D4 exceptional-approval addendum, and next step. | — |

# Phase 3 — Submission, approver review, and term-enrolment lifecycle

**Status:** P3.0 complete — plan approved 2026-12-19. P3.1, P3.2, P3.3, and P3.4 complete — verified 2026-12-20 with package close-out evidence in [plan.md](plan.md) §4. P3.5 and P3.6 complete — verified 2026-12-20 with package close-out evidence in [plan.md](plan.md) §4. <mark class="revision">Phase 3 is accepted and closed by the Project owner on 2026-12-25 at schema head `0047_defence_calendar_agenda`, covering the frozen scope through `97b2981`: base P3.1–P3.6, Amendments 001–003, resolved bugs-001–003, and post-amendment fixes. The [acceptance record](acceptance.md) is accepted, the [handoff](handoff.md) is ready for Phase 4, and the remaining release step is the `v0.4.0` release record and annotated tag.</mark> Phase-level decisions D1–D7 and the D4 exceptional-approval addendum are frozen; D6 records that evaluation-time work remains outside all current phases.<br />
**Baseline:** Phase 2 accepted 2026-12-17 (tag `v0.3.0`) at schema head `0039_topic_request_access`<br />
**Outcome:** A confirmed term enrolment and attempt can flow through immutable manuscript submission, approver checks and advisor evaluation, normal or exceptional approval for defence, committee dossier access, deadline expiry/additional-call handoff, reminders, and privileged lifecycle corrections.<br />
**Release target:** <mark class="revision">`v0.4.0` — Submission accepted 2026-12-25; release record and annotated tag remain under [release-versioning.md](../../guides/release-versioning.md).</mark><br />
**Source:** [Architecture §16 delivery roadmap](../../architecture.md#16-delivery-roadmap), §§7.4, 7.6, 7.9, 8.3, 8.5, 12.2, and [Phase 2 handoff](../phase-2/handoff.md)

## 1. Phase status

Phase 2 is accepted at `v0.3.0` (`0039_topic_request_access`), with the accepted evidence in the [Phase 2 acceptance record](../phase-2/acceptance.md) and the Phase 3 baseline/constraints in the [Phase 2 handoff](../phase-2/handoff.md). Phase 3 does not reopen accepted Phase 2 scope.

D1–D5, the D4 exceptional Academic Administration approval addendum, and D7 are accepted and frozen as the Phase 3 phase contract. D6 records that the evaluation-time/training proposal remains `Proposed` and outside all current phases; Phase 3 uses existing injectable clocks and fixture snapshot/interim time-control probes. Detail handling follows [detail-control.md](detail-control.md), and spec-level/routed items are tracked in [detail-register.md](detail-register.md).

The [plan](plan.md) was approved on 2026-12-19. P3.1 (spec-001; Q-101–Q-103 and the P3.1 portion of Q-104), P3.2 (spec-002; Q-105–Q-106), P3.3 (spec-003; Q-107–Q-108), and P3.4 (spec-004; Q-104 P3.4 portion, Q-109–Q-110) are complete and verified 2026-12-20; their acceptance evidence and close-out bullets are recorded in [plan.md](plan.md) §4, and the documentation guides reflect the implemented Phase 3 surfaces. P3.5 and P3.6 are complete and verified 2026-12-20 with close-out evidence in [plan.md](plan.md) §4; P3.5 used the [plan](plan.md) plus [frontend style guide](../../guides/frontend-style-guide.md), and P3.6 used frozen spec-005 with Q-111–Q-113 resolved. <mark class="revision">The Phase 3 [acceptance record](acceptance.md) was accepted by the Project owner on 2026-12-25 and the [handoff](handoff.md) is ready for Phase 4. The closure scope is frozen through `97b2981`: base P3.1–P3.6, Amendments 001–003, resolved bugs-001–003 (including the Agenda and Committee-participation follow-up fixes), and no further Phase 3 code or UI changes are expected. Final gates and CI passed on `97b2981` at schema head `0047_defence_calendar_agenda`; the detail register is closed with no open items. The remaining step is the `v0.4.0` release record and annotated tag under the release-versioning policy.</mark>

## 2. Planning records

| Document | Purpose | Status |
|---|---|---|
| [planning-brief.md](planning-brief.md) | Scope, baseline gap analysis, accepted decisions D1–D7, and work-package outline | Frozen for phase-level decisions — 2026-12-19 |
| [detail-control.md](detail-control.md) | Detail-control working agreement | Accepted — through Phase 3 acceptance |
| [detail-register.md](detail-register.md) | Cross-package, routed, and deferred detail inbox | Closed — no open items after 2026-12-25 closure review |
| [plan.md](plan.md) | Package map, package contracts, interfaces, and sequencing | Approved — 2026-12-19 |
| `acceptance.md` | Phase 3 acceptance evidence | <mark class="revision">Accepted — 2026-12-25</mark> |
| `handoff.md` | Phase 3 handoff to Phase 4 | <mark class="revision">Accepted — 2026-12-25; ready for Phase 4</mark> |

The plan is the implementation contract; the planning brief is the accepted policy record; this README is the phase contract summary.

### 2.1 Delivery records

| Record | Type | Status | Scope |
|---|---|---|---|
| [spec-001-term-enrolment-attempt-lifecycle.md](spec-001-term-enrolment-attempt-lifecycle.md) | Spec | Active — frozen at P3.1 kickoff 2026-12-19 | TermEnrolment aggregate, migration/backfill, corrections, attempt transitions, Q-012 deadline worker/backfill, Phase 4 hooks |
| [spec-002-submission-storage-files.md](spec-002-submission-storage-files.md) | Spec | Active — frozen at P3.2 kickoff 2026-12-19 | Submission/version/file models, content-addressed storage and validation ports, upload/download API, durability, idempotency, budgets, cleanup, concurrency boundaries |
| [spec-003-checks-advisor-evaluation-approval.md](spec-003-checks-advisor-evaluation-approval.md) | Spec | Active — frozen at P3.3 kickoff 2026-12-20 | Check declarations, versioned advisor evaluation schemes/rubrics/evaluations, private notice, approver queue/review, normal and exceptional approval, scheme admin API/UI, P3.4 interfaces |
| [spec-004-dossier-access-deadlines-reminders.md](spec-004-dossier-access-deadlines-reminders.md) | Spec | Active — frozen at P3.4 kickoff 2026-12-20 | Access grants, dossier projection/downloads, sensitive access log, approval/upload/expiry/replacement hooks, notifications, reminders, post-deadline reconciliation |
| [spec-005-fixtures-volume-acceptance.md](spec-005-fixtures-volume-acceptance.md) | Spec | Active — frozen at P3.6 kickoff 2026-12-20 | Phase-wide verification, synthetic fixture files and limit boundaries, P2.9/volume submission/approval/dossier/expiry scenarios, query/volume thresholds, acceptance and handoff |
| [bugs-001.md](bugs-001.md) | Bug report | Resolved | nginx request-body limit conflict and the 9 follow-up Phase 3 bug/improvement items; all resolved |
| [bugs-002.md](bugs-002.md) | Bug report | Resolved | Cross-application required/optional field-marking standard and general text-field policy (split from bugs-001 item 4); all items resolved, item 2 via amend-001 |
| [bugs-003.md](bugs-003.md) | Bug report | Resolved | All items fixed; Batch 4 implemented item 8 with [dropdown-inventory.md](dropdown-inventory.md), [selection-controls-proposal.html](../../design/selection-controls-proposal.html), shared selection controls, server search/paging, visual/test coverage, and updated docs |
| [amend-001.md](amend-001.md) | Amendment | <mark class="revision">Implemented — closed 2026-12-25</mark> | Integral text-length category redesign from bugs-002 item 2: shared six-category limits, field classification, full-stack enforcement, migration `0046_text_length_categories`, and completed implementation/verification |
| [amend-002.md](amend-002.md) | Amendment | <mark class="revision">Implemented — closed 2026-12-25</mark> | Application iconography register and migration: shared Lucide-backed `Icon` component and typed registry, full inline SVG and control/state text-glyph migration, D3 glyph mappings, D6 tooltips/accessible labels, icon tokens/action styles, guardrails, normative [iconography guide](../../guides/iconography.md), and visual coverage at 390/768/1440 px |
| [amend-003.md](amend-003.md) | Amendment | <mark class="revision">Implemented — closed 2026-12-25</mark> | Teacher TFE duty agenda and idempotent iCalendar export: current visibility/appointment assessment, unified agenda, update/delete/idempotence contract, security/privacy boundary, proposed direction, and owner decisions D1–D7. D1 resolved: formal supervision relationships only (`ADVISOR`, `CO_ADVISOR`, `TUTOR`); no separate co-student/observer attendance concept. D3 resolved: authenticated `.ics` download only; no automatic subscription or feed service. D2 resolved: confirmed appointments only in the agenda and `.ics` export; provisional appointments remain internal. D4 resolved: standard event content only; no privacy-minimal export mode. D5 resolved: explicit bounded `STATUS:CANCELLED` tombstones; supported-client re-import verified. D6 resolved: persisted explicit calendar event key and monotonic revision counter via migration. D7 resolved: upcoming plus past 30 days, teacher duty only, labels **Agenda** and **Download calendar (.ics) / Descarregar el calendari (.ics)**; all decisions settled, implementation authorized. Access requirement added: direct left-rail **Agenda** entry opening the teacher agenda without an intermediate page or submenu. Agenda page proposal artifact added: [agenda-page-proposal.html](../../design/agenda-page-proposal.html). Past appointments must be clearly marked with an explicit **Past** badge and muted treatment. Page uses two tabs: **Agenda** first/default plain agenda, **Committee participation** second with exclusions when present. Implemented 2026-12-24: confirmed teacher-duty read and role context; two-tab `/my-defence` with direct left-rail **Agenda** entry and explicit **Past / Passada** muted marking; migration `0047_defence_calendar_agenda` with stable event keys/monotonic revisions and bounded tombstones; deterministic authenticated `text/calendar` download with ETag/304 and no subscription/feed/capability URL; updated tests, visuals, teacher manual, architecture, terminology, API/authorization/security/database guides, and amendment verification record. Parser-based re-import verification added 2026-12-24 with the dev-only `icalendar` dependency: exports are parsed for calendar/event validity and decoded content, then re-imported across create, reschedule, stale snapshot, cancellation, tombstone expiry, deadline expiry, replacement old/new teacher, past, provisional/empty and reschedule-then-cancel chains; `tests/test_defence_agenda.py` 13 passed with 0 audit vulnerabilities. |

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

1. <mark class="revision">Finalize the `v0.4.0` release record in [releases.md](../releases.md), create the annotated tag from `main` on the release commit, and push it explicitly per [release-versioning.md](../../guides/release-versioning.md).</mark>
2. <mark class="revision">Start Phase 4 from the accepted [acceptance record](acceptance.md) and [handoff](handoff.md) at schema head `0047_defence_calendar_agenda`; do not reopen accepted Phase 3 scope. Keep the Phase 3 stable contracts and fixtures/volume baseline current for Phase 4.</mark>
3. Preserve all accepted decisions and Phase 2 contracts; use a plan amendment for any scope/interface change after plan approval.
4. Keep `make check`, `make visual`, `make schema-check`, and `make api-check` green; do not merge or deploy with a red `main`.
