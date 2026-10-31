<div class="revision-legend">

<mark class="revision">New document.</mark> This is the entry point for the documentation set. It separates current guidance, delivery history, source models, design artifacts, and generated files.

</div>

# OficinaTFE documentation

**Status:** Active  
**Last organized:** 2026-10-31

## 1. Start here

| Need | Read |
|---|---|
| System design and decisions | [Architecture](architecture.md) · [HTML](architecture.html) · [PDF](architecture.pdf) |
| API conventions and generated contract | [API conventions](guides/api-conventions.md) · [OpenAPI](openapi.json) |
| Database and migration conventions | [Database conventions](guides/database-conventions.md) |
| Security requirements and controls | [Security baseline](guides/security-baseline.md) |
| Frontend visual language and components | [Frontend style guide](guides/frontend-style-guide.md) |
| Deployment, backup, restore, and rollback | [Operations runbook](operations/runbook.md) |
| Reviewer walkthrough | [Demo script](operations/demo-script.md) |

## 2. Delivery history

The phase records are kept for traceability. They describe decisions and evidence at a point in time; use the architecture and current guides for present-day rules.

- [Phase 0 plan](delivery/phase-0/plan.md)
- [Phase 0 acceptance record](delivery/phase-0/acceptance.md)
- [Phase 1 handoff](delivery/phase-1/handoff.md)
- [Phase 1 identity amendment](delivery/phase-1/identity-amendment.md)
- [Phase 1 four-profile user-model amendment](delivery/phase-1/user-model-amendment.md)

## 3. Product sources and history

- [Application requirements source snapshot](product/source/application.orig.md)
- [User model source snapshot](product/source/user-model.orig.md)
- [Earlier person-centric user-management model](product/history/user-management-model.md)

Source snapshots are reference inputs, not current implementation guides. The earlier user-management model is retained for history; the current model is described in the four-profile amendment and the architecture.

## 4. Design artifacts

- [Frontend visual reference](design/frontend-style-reference.html)
- [Directory layout proposal](design/directory-layout-proposal.html)
- [UPC logo asset](design/assets/upc-logo.svg)

Design files are prototypes and visual references, not production page specifications unless explicitly stated.

## 5. Generated and tooling files

These files are part of the documentation toolchain or are generated from the source documents:

- `architecture.html` — generated from `architecture.md`; do not edit by hand.
- `architecture.pdf` — generated HTML-to-PDF output; rebuild only when requested.
- `openapi.json` — generated API contract; update with `make openapi`.
- `mermaid.min.js` — vendored renderer used by the architecture build.

## 6. Documentation status

Use these labels when adding documents:

- **Current** — normative for implementation.
- **Historical** — evidence or decisions kept for traceability.
- **Source snapshot** — an imported requirement or model input.
- **Generated** — reproduced by a tool; do not hand-edit.
- **Proposal** — review material, not an implemented contract.
