<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-12-24 | Linked this pending report to Phase 3 [bugs-003](../phase-3/bugs-003.md) item 8 and recorded its inventory, owner-approved selection controls, implementation, and resolution. | `05bb1b5` |
| 1 | 2026-11-19 | New document. Large-set selection usability report and requested dataset/replacement-UI analysis. | `d8f7516` |

# Pending bug report — Large set selection

- **Phase:** <mark class="revision">3 — tracked as [bugs-003](../phase-3/bugs-003.md) item 8</mark>
- **Type:** Bug report
- **Status:** <mark class="revision">Resolved</mark>
- **Opened:** 2026-11-19
- **Reported by:** sebas
- **Related:** <mark class="revision">[bugs-003](../phase-3/bugs-003.md) item 8; [dropdown-inventory.md](../phase-3/dropdown-inventory.md); [selection-controls-proposal.html](../../design/selection-controls-proposal.html); [frontend style guide](../../guides/frontend-style-guide.md)</mark>
- **Applied:** <mark class="revision">2026-12-24</mark>
- **Verification:** <mark class="revision">backend pytest 479 passed, 2 skipped, 5 deselected with 87.99% coverage; Ruff, Mypy, schema-check, OpenAPI drift check, and `api-check` passed; frontend 485 tests passed across 67 files; frontend lint, typecheck, production build, and npm audit (0 vulnerabilities) passed; full Playwright visual suite passed (86 passed, 4 skipped: 3 existing mobile/project skips plus the desktop-only medium-width check).</mark>

## Original report

1. **Improve UI selection widgets for large sets** — all; many screens; .
   - Expected: UI elements in the application pages intended to select
     data from finite sets, must guarantee a good usability to end
     user when the data set grows. For instance, in real environment,
     co-advisor selection in «topic create» form must offer a good
     experience considering a source data set of about 180 teachers +
     1150 external persons.
   - Actual: In most of the cases, simple autocomplete fields are used.
   - Context: 
	 - Problematic elements must be found first and source datasets
       listed.
     - Expected dataset length should be approximated.
     - The replacement UI element should be agreed using an artifact.

## Assessment

<div class="revision">

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | L | Assessed as Phase 3 [bugs-003](../phase-3/bugs-003.md) item 8. [dropdown-inventory.md](../phase-3/dropdown-inventory.md) records all 69 production `<select>` occurrences across 26 files with routes, roles, option sources and limits, fixture and target cardinalities, and the classification: 5 searchable people pickers, 1 date-grouped slot picker, 63 native controls including the shell locale exception. No shared selection primitive existed before implementation. |

### 1. Improve UI selection widgets for large sets

**Confirmed.** The application lacked shared selection components and used 69 raw native `<select>` controls across 26 files. The high-risk people pickers (topic co-advisor, topic external advisor, availability teacher, people-policy student, and requested replacement teacher) either loaded unbounded populations or silently capped fetches at 100 rows; the scheduling target-slot selector could face hundreds of feasible slots. Small fixed enums and short predictable reference lists remained appropriate for native selects. The complete cardinality and source analysis is in [dropdown-inventory.md](../phase-3/dropdown-inventory.md), and the owner approved [selection-controls-proposal.html](../../design/selection-controls-proposal.html) with decisions D1–D8 on 2026-12-24.

**Fix.** Implemented shared `SelectField`, `SearchableCombobox`, and `SlotPickerField` primitives; added the `TOPIC_WRITE` advisor-options search/paging contract and trimmed the unbounded lists from `/topics/form-options`; added search/paging to replacement candidates and target slots; migrated the five people pickers and scheduling slot selector, then migrated every remaining production native select through `SelectField`. The selector thresholds, shared-component rule, state behavior, mobile inline panel, and selected-label preservation are recorded in the [frontend style guide](../../guides/frontend-style-guide.md#selection-controls).

</div>

## Implementation order

<div class="revision">

1. Complete the dropdown/cardinality inventory and owner-approved replacement-UI proposal (completed).
2. Build the shared primitives and migrate the five people pickers with server-side search/paging (completed).
3. Replace the scheduling target-slot selector with the date-grouped/filterable picker and migrate the remaining native selects through `SelectField` (completed).
4. Add backend/API coverage, frontend component and feature tests, desktop/mobile visual coverage, and update the pending report, style guide, and API documentation (completed).

</div>

## Resolution

<div class="revision">

| # | Commit | Result |
|---|---|---|
| 1 | `05bb1b5` | Resolved — shared selection controls, server search/paging contracts, all 69 production select migrations, tests, visual coverage, and documentation completed through Phase 3 bugs-003 item 8. |

**Verification:** backend pytest 479 passed, 2 skipped, 5 deselected with 87.99% coverage; Ruff, Mypy, schema-check, OpenAPI drift check, and `api-check` passed; frontend 485 tests passed across 67 files; frontend lint, typecheck, production build, and npm audit (0 vulnerabilities) passed; full Playwright visual suite passed (86 passed, 4 skipped: 3 existing mobile/project skips plus the desktop-only medium-width check).

</div>

## Follow-ups

- None.
