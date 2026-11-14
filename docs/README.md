<div class="revision-legend">

<mark class="revision">New document.</mark> This is the entry point for the documentation set. It separates current guidance, delivery history, source models, design artifacts, and generated files.

</div>

<div class="revision-legend">

<mark class="revision">Revision 2026-11-14: Phase 1 is recorded as technically complete and considered finished for planning. The Phase 2 planning brief and phase index are added.</mark>

</div>

<div class="revision-legend">

<mark class="revision">Revision:</mark> added the current authorization-model guide, the forced MFA setup flow design record, the single-superuser break-glass recovery runbook, the profile role-cleanup policy in migration `0014_discard_disabled_profile_roles`, the Phase 1 topics-and-theses plan, and the academic-terminology glossary.

</div>

<div class="revision-legend">

<mark class="revision">Revision:</mark> architecture HTML and PDF are now generated into `build/` through the Makefile; `docs/architecture.md` remains the source of truth.

</div>

# OficinaTFE documentation

**Status:** Active  
**Last organized:** <mark class="revision">2026-11-14</mark>

## 1. Start here

| Need | Read |
|---|---|
| System design and decisions | <mark class="revision">[Architecture source](architecture.md) · render with `make architecture ARCHITECTURE_FORMAT=html\|pdf\|both`</mark> |
| API conventions and generated contract | [API conventions](guides/api-conventions.md) · [OpenAPI](openapi.json) |
| Database and migration conventions | [Database conventions](guides/database-conventions.md) |
| Security requirements and controls | [Security baseline](guides/security-baseline.md) |
| <mark class="revision">Authorization, roles, and data access</mark> | <mark class="revision">[Authorization model](guides/authorization-model.md)</mark> |
| Frontend visual language and components | [Frontend style guide](guides/frontend-style-guide.md) |
| <mark class="revision">Academic names and workflow terminology</mark> | <mark class="revision">[Academic terminology](guides/academic-terminology.md)</mark> |
| Deployment, backup, restore, and rollback | [Operations runbook](operations/runbook.md) |
| <mark class="revision">Single-superuser MFA recovery</mark> | <mark class="revision">[Break-glass recovery runbook](operations/mfa-recovery-break-glass.md)</mark> |
| Reviewer walkthrough | [Demo script](operations/demo-script.md) |
| <mark class="revision">Delivery record conventions</mark> | <mark class="revision">[Delivery documents](delivery/README.md)</mark> |

## 2. Delivery history

The phase records are kept for traceability. They describe decisions and evidence at a point in time; use the architecture and current guides for present-day rules.

- [Phase 0 plan](delivery/phase-0/plan.md)
- [Phase 0 acceptance record](delivery/phase-0/acceptance.md)
- <mark class="revision">[Phase 1 plan](delivery/phase-1/plan.md)</mark>
- <mark class="revision">[Phase 1 acceptance record](delivery/phase-1/acceptance.md)</mark>
- [Phase 1 handoff](delivery/phase-1/handoff.md)
- [Phase 1 plan amendments and iterations](delivery/phase-1/README.md)
- [Phase 1 plan amendment 001 — identity model](delivery/phase-1/plan-amend-001-identity.md)
- [Phase 1 plan amendment 002 — four-profile user model](delivery/phase-1/plan-amend-002-user-model.md)
- <mark class="revision">[Phase 2 phase index](delivery/phase-2/README.md)</mark>
- <mark class="revision">[Phase 2 planning brief](delivery/phase-2/planning-brief.md)</mark>
- [Pending delivery proposals](delivery/pending/README.md)
- [Delivery record templates](delivery/templates/README.md)

## 3. Product sources and history

- [Application requirements source snapshot](product/source/application.orig.md)
- [User model source snapshot](product/source/user-model.orig.md)
- [Earlier person-centric user-management model](product/history/user-management-model.md)

Source snapshots are reference inputs, not current implementation guides. The earlier user-management model is retained for history; the current model is described in the four-profile amendment and the architecture.

## 4. Design artifacts

- [Frontend visual reference](design/frontend-style-reference.html)
- [Directory layout proposal](design/directory-layout-proposal.html)
- [Directory edit proposal](design/directory-edit-proposal.html)
- [Directory table style proposal](design/directory-table-style-proposal.html)
- [Security page proposal](design/security-page-proposal.html)
- <mark class="revision">[Forced MFA setup flow design record](design/mfa-setup-flow-proposal.html)</mark>
- [UPC logo asset](design/assets/upc-logo.svg)

Design files are prototypes and visual references, not production page specifications unless explicitly stated.

## 5. Generated and tooling files

These files are part of the documentation toolchain or are generated from the source documents:

- <mark class="revision">`build/architecture.html` — generated from `architecture.md` by `make architecture-html`; do not edit by hand.</mark>
- <mark class="revision">`build/architecture.pdf` — generated from `architecture.md` by `make architecture-pdf`; rebuild only when requested.</mark>
- `openapi.json` — generated API contract; update with `make openapi`.
- <mark class="revision">`mermaid.min.js` — vendored renderer used by the architecture build; copied into the output directory when the HTML is built.</mark>

## 6. Documentation status

Use these labels when adding documents:

- **Current** — normative for implementation.
- **Historical** — evidence or decisions kept for traceability.
- **Source snapshot** — an imported requirement or model input.
- **Generated** — reproduced by a tool; do not hand-edit.
- **Proposal** — review material, not an implemented contract.
