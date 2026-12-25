<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set |
|---|---|---|
| 25 | 2026-12-25 | Linked the accepted Phase 3 acceptance and handoff records in the delivery history and refreshed the documentation index date. |
| 24 | 2026-12-24 | Recorded Amendment 003 implementation in Phase 3; marked the Agenda page artifact as the design reference for the implemented page. |
| 23 | 2026-12-24 | Added the Agenda page proposal artifact for Amendment 003 to the design artifacts index. |
| 22 | 2026-12-24 | Added the normative iconography guide to the start-here index; recorded Amendment 002 implementation in Phase 3. |
| 21 | 2026-12-22 | Added the supervision manual for Vicedegà and degree coordinators, linked it from the index, and refreshed the index date. |
| 20 | 2026-12-21 | Added the application size baseline record and linked it from the product sources and history index; refreshed the documentation index date. |
| 19 | 2026-12-20 | Extended the UPCommons TFE manuscript-size study index entry to include the auxiliary-file size distribution. |
| 18 | 2026-12-20 | Linked the UPCommons TFE manuscript-size study from the product references. |
| 17 | 2026-12-20 | Linked Phase 3 phase index, plan, kickoff specs, and refreshed the documentation index date. |
| 16 | 2026-12-17 | Linked the Phase 2 plan, acceptance record, and Phase 3 handoff; refreshed the documentation index date. |
| 15 | 2026-11-29 | Implemented the committee and defence overview for bugs-008 observation 3, including degree-scoped coordinator access; artifact status updated. |
| 14 | 2026-11-29 | Added the committee and defence oversight proposal for bugs-008 observation 3; discussion artifact, no production change. |
| 13 | 2026-11-28 | Added the thesis process fork proposal artifact for discussion; no production change. |
| 12 | 2026-11-28 | Replaced the partial academic terminology guide with the central Terminology register, covering identity, academic structure, topics and theses, committees, scheduling, evaluation, and shared UI labels. |
| 11 | 2026-11-28 | Added the font-stacks and ela-geminada record to the start-here index; linked it from the frontend style guide and bugs-008. |
| 10 | 2026-11-26 | Added the Catalan teacher manual draft with four compact figures, the Catalan print template, and the PDF build path. |
| 9 | 2026-11-23 | Accepted the `/theses-in-progress` state and access design (bugs-007 observation 9) and updated the artifact status; implementation is recorded in Phase 2. |
| 8 | 2026-11-23 | Accepted the `/my-defence` committee-service design (bugs-007 observation 3) and updated the artifact status; implementation is recorded in Phase 2. |
| 7 | 2026-11-23 | Extended the `/my-defence` committee-service draft with an approved availability exclusions panel after the committee table; no implementation. |
| 6 | 2026-11-23 | Split the combined bugs-007 observation 3 into `/my-defence` committee service (observation 3) and `/theses-in-progress` state and access (observation 9); no implementation. |
| 5 | 2026-11-23 | Added row-level thesis access to the Theses in progress proposal and added the Committee service proposal for `/my-defence` under bugs-007 observation 3. |
| 4 | 2026-11-22 | Added the Theses in progress state proposal for bugs-007 observation 3. |
| 3 | 2026-11-22 | Added the My Thesis committee/defence integration design proposal. |
| 2 | 2026-11-17 | Added the evaluation-results guide to the index and stated its precedence over historical records and source snapshots. |
| 1 | 2026-11-14 | Added the release-versioning policy and release record. |

# OficinaTFE documentation

**Status:** Active  
**Last organized:** <mark class="revision">2026-12-25</mark>

## 1. Start here

| Need | Read |
|---|---|
| System design and decisions | [Architecture source](architecture.md) · render with `make architecture ARCHITECTURE_FORMAT=html\|pdf\|both` |
| API conventions and generated contract | [API conventions](guides/api-conventions.md) · [OpenAPI](openapi.json) |
| Database and migration conventions | [Database conventions](guides/database-conventions.md) |
| Security requirements and controls | [Security baseline](guides/security-baseline.md) |
| Authorization, roles, and data access | [Authorization model](guides/authorization-model.md) |
| Frontend visual language and components | [Frontend style guide](guides/frontend-style-guide.md) |
| Application iconography register and component | [Iconography guide](guides/iconography.md) |
| Font stacks and Catalan ela geminada | [Font stacks guide](guides/font-stacks.md) |
| Terminology and UI labels | [Terminology register](guides/terminology.md) |
| Final evaluation values and Catalan labels | [Evaluation results](guides/evaluation-results.md) |
| Deployment, backup, restore, and rollback | [Operations runbook](operations/runbook.md) |
| Single-superuser MFA recovery | [Break-glass recovery runbook](operations/mfa-recovery-break-glass.md) |
| Reviewer walkthrough | [Demo script](operations/demo-script.md) |
| Teacher user manual (Catalan, draft) | [Source](manuals/teacher.ca.md). Build with `PDF_FROM=markdown PDF_TEMPLATE=tools/docs/pdf-template-ca.html make pdf DOC=docs/manuals/teacher.ca.md OUT=build/pdf/manual-professorat.pdf`. |
| Supervision manual for Vicedegà and degree coordinators (Catalan, draft) | [Source](manuals/supervision.ca.md). Build with `make pdf DOC=docs/manuals/supervision.ca.md`. |
| Delivery record conventions | [Delivery documents](delivery/README.md) |
| Release versioning and git tags | [Release versioning](guides/release-versioning.md) · [Release record](delivery/releases.md) |

For final evaluation values and `NP`/MH terminology, the evaluation-results guide prevails over historical records and source snapshots.

## 2. Delivery history

The phase records are kept for traceability. They describe decisions and evidence at a point in time; use the architecture and current guides for present-day rules.

- [Phase 0 plan](delivery/phase-0/plan.md)
- [Phase 0 acceptance record](delivery/phase-0/acceptance.md)
- [Phase 1 plan](delivery/phase-1/plan.md)
- [Phase 1 acceptance record](delivery/phase-1/acceptance.md)
- [Phase 1 handoff](delivery/phase-1/handoff.md)
- [Phase 1 plan amendments and iterations](delivery/phase-1/README.md)
- [Phase 1 plan amendment 001 — identity model](delivery/phase-1/plan-amend-001-identity.md)
- [Phase 1 plan amendment 002 — four-profile user model](delivery/phase-1/plan-amend-002-user-model.md)
- [Phase 2 phase index](delivery/phase-2/README.md)
- [Phase 2 planning brief](delivery/phase-2/planning-brief.md)
- [Phase 2 plan](delivery/phase-2/plan.md)
- [Phase 2 acceptance record](delivery/phase-2/acceptance.md)
- [Phase 2 handoff](delivery/phase-2/handoff.md)
- [Phase 3 phase index](delivery/phase-3/README.md)
- [Phase 3 planning brief](delivery/phase-3/planning-brief.md)
- [Phase 3 plan](delivery/phase-3/plan.md)
- [Phase 3 specs](delivery/phase-3/README.md#21-delivery-records)
- <mark class="revision">[Phase 3 acceptance record](delivery/phase-3/acceptance.md)</mark>
- <mark class="revision">[Phase 3 handoff](delivery/phase-3/handoff.md)</mark>
- [Release record](delivery/releases.md)
- [Pending delivery proposals](delivery/pending/README.md)
- [Delivery record templates](delivery/templates/README.md)

## 3. Product sources and history

- [Application size baseline (December 2026)](product/application-size-2026-12.md) — definitions and current code, API, schema, test, documentation, and delivery footprint measurements.
- [UPCommons TFE manuscript-size study (December 2026)](product/manuscript-size-study-2026-12.md) — open-access EPSEM thesis manuscript and auxiliary file size distribution, and the recommended limits.
- [Application requirements source snapshot](product/source/application.orig.md)
- [User model source snapshot](product/source/user-model.orig.md)
- [Earlier person-centric user-management model](product/history/user-management-model.md)

Source snapshots are reference inputs, not current implementation guides. The earlier user-management model is retained for history; the current model is described in the four-profile amendment and the architecture.

## 4. Design artifacts

- [Frontend visual reference](design/frontend-style-reference.html)
- [Agenda page proposal](design/agenda-page-proposal.html) — design reference for the implemented teacher Agenda page (Amendment 003).
- [Directory layout proposal](design/directory-layout-proposal.html)
- [Directory edit proposal](design/directory-edit-proposal.html)
- [Directory table style proposal](design/directory-table-style-proposal.html)
- [Security page proposal](design/security-page-proposal.html)
- [Forced MFA setup flow design record](design/mfa-setup-flow-proposal.html)
- [My Thesis committee and defence proposal (approved)](design/my-thesis-committee-defence-proposal.html)
- [Theses in progress state proposal (accepted 2026-11-23)](design/theses-in-progress-proposal.html)
- [Committee service proposal for /my-defence (accepted 2026-11-23)](design/my-defence-committee-service-proposal.html)
- [Thesis process fork proposal](design/thesis-process-fork-proposal.html) — accepted design reference.
- [Committee and defence overview](design/committee-defence-oversight-proposal.html) — implemented 2026-11-29.
- [UPC logo asset](design/assets/upc-logo.svg)

Design files are prototypes and visual references, not production page specifications unless explicitly stated.

## 5. Generated and tooling files

These files are part of the documentation toolchain or are generated from the source documents:

- `build/architecture.html` — generated from `architecture.md` by `make architecture-html`; do not edit by hand.
- `build/architecture.pdf` — generated from `architecture.md` by `make architecture-pdf`; rebuild only when requested.
- `openapi.json` — generated API contract; update with `make openapi`.
- `mermaid.min.js` — vendored renderer used by the architecture build; copied into the output directory when the HTML is built.

## 6. Documentation status

Use these labels when adding documents:

- **Current** — normative for implementation.
- **Historical** — evidence or decisions kept for traceability.
- **Source snapshot** — an imported requirement or model input.
- **Generated** — reproduced by a tool; do not hand-edit.
- **Proposal** — review material, not an implemented contract.
