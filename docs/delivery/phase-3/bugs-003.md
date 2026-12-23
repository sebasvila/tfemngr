<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 3 | 2026-12-23 | Filed item 2: student thesis workspace **Submission and versions** history table **Files** column can overflow the download control, especially with Catalan labels; proposed stacked file-kind and filename/size lines with a centered button; assessment confirmed, no fix applied. | — |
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

1. **Thesis process note spacing and panel-footer treatment** — student; `/theses/{id}/workspace`, **Thesis process** panel.
   - Expected: the small note below the process diagram has clear separation from the diagram and uses the panel-footer treatment.
   - Actual: the small text at the bottom is too close to the diagram; it is not marked as the panel footer.
   - Context: “[student] /theses/{id}/workspace panel 'thesis process' small tex at bottom is too close to diagram; I guess it is not marked as the panel footer (as it should be).”

<div class="revision">

2. **Version-history files column layout and download control overflow** — student; `/theses/{id}/workspace`, **Submission and versions** panel, version-history table **Files** column.
   - Expected: each file entry shows the file-kind label (for example **Manuscript**) on the first line, with the filename and size below it, and the download button vertically centered relative to those two lines without overflowing.
   - Actual: the **Files** column sometimes overflows the download button, for example with the longer Catalan labels.
   - Context: “[student] /theses/{id}/workspace panel 'submission and versions' > version history table : column files sometimes (for instance in Catalan) overflows the download button. Better put the label (say 'Manuscript'), under it the file name and size, and position the button centered relative to these two lines.”

</div>

## Assessment

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | S | `MyThesisWorkspacePage` renders the process note with `.panel-note-copy` immediately after `ProcessDiagram`; the shared `.panel-footnote` treatment adds footer separation. No fix applied. |
| <mark class="revision">2</mark> | <mark class="revision">Confirmed</mark> | <mark class="revision">S</mark> | <mark class="revision">`VersionFiles` puts the kind label, filename, and size in one wrapping meta line beside the download button; longer Catalan labels compete with the button in the narrow Files column. Stack the kind above filename and size and vertically center the button; no fix applied.</mark> |

### 1. Thesis process note spacing and panel-footer treatment

**Confirmed.** In `frontend/src/pages/tfe/MyThesisWorkspacePage.tsx`, the **Thesis process** panel renders `<p className="panel-note-copy">{t("tfe.myThesis.processNote")}</p>` immediately after `<ProcessDiagram ... />`. In `frontend/src/styles/components.css`, `.panel-note-copy` is a content description with `margin: 0 0 16px` and no top padding, so the note sits directly against the diagram. The shared panel footnote treatment is `.panel-footnote` (`margin: auto 0 0; padding-top: 14px`), intended for quiet footer copy at the bottom of a panel. The note explains the diagram legend, so it belongs in the panel footer rather than as a panel description.

**Fix.** Render the process note with `.panel-footnote` instead of `.panel-note-copy` so the shared panel-footer spacing applies without changing the copy or diagram. Add a frontend assertion for the footnote class and visual coverage of the student workspace process panel.

<div class="revision">

### 2. Version-history files column layout and download control overflow

**Confirmed.** In `frontend/src/pages/tfe/SubmissionPanel.tsx`, `VersionFiles` renders each file's file-kind label, filename, and size together inside `.submission-file-meta` beside `FileDownloadButton` in each `.submission-file-list li`. Both `.submission-file-meta` and the list row wrap, and the row uses `justify-content: space-between` in the narrow **Files** table column. With longer Catalan labels such as **Material complementari** and long filenames, the meta line and download control compete for width and can overflow or wrap awkwardly.

**Fix.** Present each file as a stacked meta block — file-kind label on the first line, filename and size below — with the download button vertically centered beside the two lines and no overflow. Keep the mobile stacking behavior, and cover Catalan labels and long filenames in frontend and visual tests.

</div>

## Implementation order

1. Apply `.panel-footnote` to the student thesis workspace process note and add frontend/visual coverage.
2. <mark class="revision">Reflow the version-history **Files** column as a stacked file-kind/filename/size block with a vertically centered download button and coverage for Catalan labels and long filenames.</mark>

## Resolution

| # | Commit | Result |
|---|---|---|
| 1 | — | Open — no fix applied |
| <mark class="revision">2</mark> | <mark class="revision">—</mark> | <mark class="revision">Open — no fix applied</mark> |

**Verification:** Not run; the report is open.

## Follow-ups

- None yet.
