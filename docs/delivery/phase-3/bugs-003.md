<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-12-23 | Filed item 1: student thesis workspace **Thesis process** note sits too close to the process diagram and should use the shared panel-footer treatment; assessment confirmed, no fix applied. | — |
| 1 | 2026-12-23 | New document. Opened the Phase 3 follow-up bug and improvement collection; no observations recorded yet. | — |

# bugs-003 — Phase 3 follow-up observations

- **Phase:** 3
- **Type:** Bug report (multi-observation)
- **Status:** Open — collecting observations
- **Opened:** 2026-12-23
- **Reported by:** Project owner
- **Related:** [bugs-001](bugs-001.md); [bugs-002](bugs-002.md); [amend-001](amend-001.md); [plan.md](plan.md); [frontend style guide](../../guides/frontend-style-guide.md)
- **Applied:** —
- **Verification:** —

## Purpose

This file collects new Phase 3 bugs and improvement requests after bugs-001,
bugs-002, and amend-001 so they can be triaged together and implemented later.

Add each report as a numbered item in **Original report**, keeping the
reporter's wording unchanged, then record a matching **Assessment** row and
detail section. Keep independent observations separate even when they touch the
same screen.

Triage and any fix require an explicit owner order.

## Original report

<div class="revision">

1. **Thesis process note spacing and panel-footer treatment** — student; `/theses/{id}/workspace`, **Thesis process** panel.
   - Expected: the small note below the process diagram has clear separation from the diagram and uses the panel-footer treatment.
   - Actual: the small text at the bottom is too close to the diagram; it is not marked as the panel footer.
   - Context: “[student] /theses/{id}/workspace panel 'thesis process' small tex at bottom is too close to diagram; I guess it is not marked as the panel footer (as it should be).”

</div>

## Assessment

<div class="revision">

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | S | `MyThesisWorkspacePage` renders the process note with `.panel-note-copy` immediately after `ProcessDiagram`; the shared `.panel-footnote` treatment adds footer separation. No fix applied. |

### 1. Thesis process note spacing and panel-footer treatment

**Confirmed.** In `frontend/src/pages/tfe/MyThesisWorkspacePage.tsx`, the **Thesis process** panel renders `<p className="panel-note-copy">{t("tfe.myThesis.processNote")}</p>` immediately after `<ProcessDiagram ... />`. In `frontend/src/styles/components.css`, `.panel-note-copy` is a content description with `margin: 0 0 16px` and no top padding, so the note sits directly against the diagram. The shared panel footnote treatment is `.panel-footnote` (`margin: auto 0 0; padding-top: 14px`), intended for quiet footer copy at the bottom of a panel. The note explains the diagram legend, so it belongs in the panel footer rather than as a panel description.

**Fix.** Render the process note with `.panel-footnote` instead of `.panel-note-copy` so the shared panel-footer spacing applies without changing the copy or diagram. Add a frontend assertion for the footnote class and visual coverage of the student workspace process panel.

</div>

## Implementation order

<div class="revision">

1. Apply `.panel-footnote` to the student thesis workspace process note and add frontend/visual coverage.

</div>

## Resolution

| # | Commit | Result |
|---|---|---|
| <mark class="revision">1</mark> | <mark class="revision">—</mark> | <mark class="revision">Open — no fix applied</mark> |

**Verification:** Not run; the report is open.

## Follow-ups

- None yet.
