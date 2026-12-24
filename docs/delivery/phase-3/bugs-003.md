<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 19 | 2026-12-24 | Implemented Batch 4 (item 8): added shared `SelectField`, `SearchableCombobox`, and `SlotPickerField` primitives; added `TOPIC_WRITE` advisor-options search/paging, trimmed `/topics/form-options`, added replacement-candidate search/paging and target-slot date filtering/paging; migrated all 69 production selection controls including the five searchable people pickers and date-grouped slot picker; updated OpenAPI/client, frontend/backend tests, visual coverage, style guide, API conventions, and pending large-set report. | `05bb1b5` |
| 18 | 2026-12-24 | Recorded owner agreement to [selection-controls-proposal.html](../../design/selection-controls-proposal.html) and all recommended decisions D1–D8 for item 8: shared SelectField/combobox direction, thresholds, mobile inline panel, date-grouped slot picker, state behavior, and API contracts accepted; implementation pending, no code change. | — |
| 17 | 2026-12-24 | Generated the replacement-UI proposal artifact [selection-controls-proposal.html](../../design/selection-controls-proposal.html) for item 8 precondition 2: shared SelectField states, searchable people combobox (grouped, loading/empty/error, mobile), date-grouped scheduling slot picker, thresholds/scope/API boundaries, and proposed owner decisions D1–D8; awaiting owner agreement, no code change. | — |
| 16 | 2026-12-24 | Completed precondition 1 for item 8: added [dropdown-inventory.md](dropdown-inventory.md), inventorying all 69 production `<select>` occurrences across 26 files with option sources/limits, HV/volume/target cardinalities, classification (5 searchable comboboxes, 1 different slot selector, 63 native selects), and required API changes; replacement UI agreement remains pending, no fix applied. | — |
| 15 | 2026-12-24 | Implemented Batch 3 (item 3): renamed the **Academic facts** attempt-lifecycle fact to **Thesis status / Estat del treball** (`tfe.thesis.thesisStatus`) and kept the operational **Submission / Lliurament** fact unchanged; updated tests, visuals, terminology, and style guide. | `7eb7618` |
| 14 | 2026-12-24 | Implemented Batch 2 (items 4 and 7): rebalanced `/overview?tab=theses` columns with safe header wrapping in Catalan and English; `/my-defence` committee table uses icon-only Dossier action, normal-weight student names, truncated thesis titles with full-title tooltips, removes the Committee column, keeps replacement context in the Issue column, and uses Catalan **Informar incidència**; updated tests, visuals, guides, and manual. | `374697e` |
| 13 | 2026-12-24 | Implemented Batch 1 (items 1, 2, 5, 6, 9, and 10): process-note footer, stacked version-history files, dossier **Manuscript and auxiliary material** and **Committee** panels, mobile panel-heading stacking, and stage-state mobile workflow rails; updated tests, visual fixtures, guides, and manuals. | `ecf9ffe` |
| 12 | 2026-12-24 | Recorded owner decisions for bugs-003 (item 3 **Thesis status**, item 4 rebalance with safe wrapping, item 7 remove **Committee** column, item 8 deferred pending joint inventory/design work) and recorded the proposed solving batches. | — |
| 11 | 2026-12-24 | Filed item 10: student `/theses/{id}` mobile **Thesis process** workflow diagram current-state line is shorter than expected because mobile progress gradients use fixed percentages; assessment confirmed, no fix applied. | — |
| 10 | 2026-12-24 | Filed item 9: `/theses/{id}` **Prepare for your defence** panel description is squeezed into a very narrow column on small viewports beside the details action; assessment confirmed, no fix applied. | — |
| 9 | 2026-12-24 | Filed item 8: application-wide dropdown usability limit and selector control audit — proposed count-based selector guidance, confirmed absence of shared select/combobox components across 69 native selects in 26 files, identified high-risk people pickers and capped list fetches, and required a complete dropdown/cardinality inventory and replacement plan; no fix applied. | — |
| 8 | 2026-12-23 | Filed item 7: teacher `/my-defence` committees table review — icon dossier action, normal-weight student name, truncated title with full tooltip, redundant **Committee** column assessment, and Catalan **Informar incidència** copy; assessment confirmed, no fix applied. | — |
| 7 | 2026-12-23 | Filed item 6: vice-dean dossier **Current committee** panel should be renamed to **Committee** and use the same compact facts presentation as **Defence appointment**; assessment confirmed, no fix applied. | — |
| 6 | 2026-12-23 | Filed item 5: vice-dean dossier **Approved files** panel should be renamed to **Manuscript and auxiliary material** and include an approved-version description; assessment confirmed, no fix applied. | — |
| 5 | 2026-12-23 | Filed item 4: vice-dean `/overview?tab=theses` table column widths and Catalan header overlap; assessment confirmed layout review required, no fix applied. | — |
| 4 | 2026-12-23 | Filed item 3: student thesis workspace **Academic facts** **Call status** label is misleading for the displayed attempt/thesis lifecycle state; assessed the proposed **Submission status** rename against the separate operational **Submission** fact and broader lifecycle values; naming decision required, no fix applied. | — |
| 3 | 2026-12-23 | Filed item 2: student thesis workspace **Submission and versions** history table **Files** column can overflow the download control, especially with Catalan labels; proposed stacked file-kind and filename/size lines with a centered button; assessment confirmed, no fix applied. | — |
| 2 | 2026-12-23 | Filed item 1: student thesis workspace **Thesis process** note sits too close to the process diagram and should use the shared panel-footer treatment; assessment confirmed, no fix applied. | — |
| 1 | 2026-12-23 | New document. Opened the Phase 3 follow-up bug and improvement collection; no observations recorded yet. | — |

# bugs-003 — Phase 3 follow-up observations

- **Phase:** 3
- **Type:** Bug report (multi-observation)
- **Status:** <mark class="revision">Resolved — all items fixed; Batch 4 implemented</mark>
- **Opened:** 2026-12-23
- **Reported by:** Project owner
- **Related:** [bugs-001](bugs-001.md); [bugs-002](bugs-002.md); [amend-001](amend-001.md); [plan.md](plan.md); [frontend style guide](../../guides/frontend-style-guide.md)
- **Applied:** <mark class="revision">2026-12-24</mark>
- **Verification:** Batch 1 — 469 frontend tests passed; lint, typecheck, build, and audit passed; 83 visual passed, 3 skipped. Batch 2 — 470 frontend tests passed across 64 files; lint, typecheck, production build, and npm audit (0 vulnerabilities) passed; full Playwright visual suite passed (84 passed, 4 skipped: 3 existing mobile/project skips plus the new desktop-only medium-width check). Backend unaffected. Batch 3 — 470 frontend tests passed across 64 files; lint, typecheck, production build, and npm audit (0 vulnerabilities) passed; full Playwright visual suite passed (84 passed, 4 skipped: 3 existing mobile/project skips plus the desktop-only medium-width check). Backend unaffected. Item 8 precondition 1 — documentation only: added and verified [dropdown-inventory.md](dropdown-inventory.md) covering all 69 `<select>` occurrences across 26 files; no code/runtime change. Item 8 precondition 2 — design artifact only: added [selection-controls-proposal.html](../../design/selection-controls-proposal.html); HTML structure checked and artifact rendered at 1440 and 390 px with no horizontal overflow; no code/runtime change. Item 8 owner agreement — documentation only: replacement-UI artifact and recommended decisions D1–D8 approved 2026-12-24; no code/runtime change. <mark class="revision">Batch 4 (item 8) — backend pytest 479 passed, 2 skipped, 5 deselected with 87.99% coverage; Ruff, Mypy, schema-check, OpenAPI drift check, and `api-check` passed; frontend 485 tests passed across 67 files; frontend lint, typecheck, production build, and npm audit (0 vulnerabilities) passed; full Playwright visual suite passed (86 passed, 4 skipped: 3 existing mobile/project skips plus the desktop-only medium-width check).</mark>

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

2. **Version-history files column layout and download control overflow** — student; `/theses/{id}/workspace`, **Submission and versions** panel, version-history table **Files** column.
   - Expected: each file entry shows the file-kind label (for example **Manuscript**) on the first line, with the filename and size below it, and the download button vertically centered relative to those two lines without overflowing.
   - Actual: the **Files** column sometimes overflows the download button, for example with the longer Catalan labels.
   - Context: “[student] /theses/{id}/workspace panel 'submission and versions' > version history table : column files sometimes (for instance in Catalan) overflows the download button. Better put the label (say 'Manuscript'), under it the file name and size, and position the button centered relative to these two lines.”

3. **“Call status” field title in Academic facts** — student; `/theses/{id}/workspace?tab=detail`, **Academic facts** panel, **Call status** field.
   - Expected: the field has a descriptive name that matches the state of the submission or thesis it displays, such as **Submission status**.
   - Actual: the field is titled **Call status**, which does not describe the value it displays.
   - Context: “[student] /theses/{id}/workspace?tab=detail panel 'academic facts' field named 'CALL STATUS' is badly titled; field refers to the state of submission ot thesis; consider a more descriptive name as 'Submission status'. Assess this.”

4. **Theses overview table columns and Catalan title overlap** — vice-dean; `/overview?tab=theses`, theses table.
   - Expected: the table columns accommodate localized column titles and cell content without overlap at supported viewport widths, including Catalan.
   - Actual: some titles in Catalan overlap after column sizing.
   - Context: “[vicedean] /overview?tab=theses adjust table columns; some titles (Catalan) overlap;”

5. **Dossier “Approved files” panel title and description** — vice-dean; `/overview?tab=theses` → `/my-defence/dossier/{id}`, **Approved files** panel.
   - Expected: the panel title names the contents — the manuscript and optional auxiliary material — rather than calling them approved files, and the panel description states that these are the files of the approved version.
   - Actual: the panel is titled **Approved files** / **Fitxers aprovats** with no description of the approved-version condition.
   - Context: “[vicedean] /overview?tab=theses > /my-defence/dossier/{id} panel 'Approved files' better renamed to 'Manuscript and auxiliary material'; as panel description it could be added the condition of approved version.”

6. **Dossier “Current committee” panel title and presentation** — vice-dean; `/overview?tab=theses` → `/my-defence/dossier/{id}`, **Current committee** panel.
   - Expected: the panel is titled **Committee** (it is already the current committee), and the members follow the same facts presentation style as the **Defence appointment** panel.
   - Actual: the panel is titled **Current committee** / **Tribunal actual** and presents members as a separate name-and-role list rather than the **Defence appointment** facts style.
   - Context: “[vicedean] /overview?tab=theses > /my-defence/dossier/{id} panel 'Current committee' beter renamed to 'Commitee' (as it is obviously the current); The way to presetn commitee, must follow the same style as 'defence appointment' panel.”

7. **Teacher `/my-defence` committees table UI and copy review** — teacher; `/my-defence`, active committees table.
   - Reported items:
     1. Dossier action should be an icon instead of a named button.
     2. Student name should use normal weight instead of boldface.
     3. Like `/overview?tab=theses`, truncate the thesis title and show the full title on mouseover.
     4. The **Committee** column is confusing: **Appointed** is obvious because the teacher only sees appointed committees, and **3 members** is obvious too; assess what values can appear there and whether the column should remain.
     5. Catalan: **Informar d'una incidència** → **Informar incidència**.
   - Context: “[teacher] /my-defence > committees table : (1) Dossier button as an icon instead of named button. (2) Student name in normal weight instead of boldface. (3) Like in /overview?tab=theses; make thesis title truncated and full title as mouseover. (4) Committee column is confuse. What means 'appointed'? obviouly it is appointed otherwise teacher will not see it. whict other values can appear there? And, '3 members' obviously! assess. (5) Catalan: Informar d'una incidència -> Informar incidència”

8. **Dropdown usefulness limit, selector components, and large-set dropdown audit** — all roles; every application selection control, especially people and reference-data pickers.
   - Expected: agree and document up to how many items a plain dropdown is useful and when another selection control is required; investigate whether frontend selection controls are organised as proper shared components; and analyse every dropdown in the application with its expected option count and source dataset to decide which must change to cope with the expected number of options.
   - Actual: The frontend has no shared dropdown/combobox selector component; it renders 69 raw native `<select>` controls across 26 files. Several are populated from large people sets — for example topic co-advisor combines active teachers and external persons (reported as about 180 teachers + 1,150 external persons), external advisor lists the external persons, teacher availability and people-policy pickers fetch lists capped at 100, and committee replacement candidates can span the eligible teacher population. Other dropdowns are small fixed enums or bounded reference lists. No complete dropdown inventory with expected cardinalities or keep/replace classification exists.
   - Context: “A dropdown input in the application, is useful until how many items?” and “Add also the need to investigate if frontend organized this in proper components and also analyse which dropdowns must be change to cope with the expected number of options.” Related pending report: [bugs-ui-large-set-selection.md](../pending/bugs-ui-large-set-selection.md) (topic co-advisor source dataset of about 180 teachers + 1,150 external persons; problematic elements and source datasets must be listed and the replacement UI agreed using an artifact).

9. **“Prepare for your defence” panel narrow content on small viewports** — student; `/theses/{id}` workspace, **Prepare for your defence** panel on small viewports.
   - Expected: the panel content text spans the available panel width on small viewports, with any action wrapping or stacking cleanly below it.
   - Actual: on small viewports the text “Your defence is confirmed...” is rendered in a very narrow column.
   - Context: “On small viewports /theses/{id} 'prepare your defence' panel : the content text "Your defence is confirmed..." is rendered in a very narrow column. File as new bug in bugs-003”

10. **Mobile workflow diagram current-state progress line is too short** — student; `/theses/{id}` workspace, **Thesis process** workflow diagram panel, small viewport.
   - Expected: the line that shows the current state extends to the current stage marker and reflects the actual stage states on small viewports.
   - Actual: the line that shows the current state is shorter than it must be.
   - Context: “On small viewports /theses/{id} workflow diagram panel : the thick line that show current state is shorter than it must be. File as new bug in bugs-003”

## Assessment

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | S | `MyThesisWorkspacePage` renders the process note with `.panel-note-copy` immediately after `ProcessDiagram`; the shared `.panel-footnote` treatment adds footer separation. No fix applied. |
| 2 | Confirmed | S | `VersionFiles` puts the kind label, filename, and size in one wrapping meta line beside the download button; longer Catalan labels compete with the button in the narrow Files column. Stack the kind above filename and size and vertically center the button; no fix applied. |
| 3 | Confirmed — naming decision required | S | The **Call status** fact renders `displayedAttempt.status` (`ThesisAttemptStatus`), not the call's own status. **Submission status** is more descriptive than **Call status** for the student but overlaps the separate operational **Submission** fact and the lifecycle includes **Enrolled**, **Expired**, **Closed**, and **Cancelled**; choose the final label, then update i18n, tests, and terminology. No fix applied. |
| 4 | Confirmed — layout review required | M | The fixed-layout theses overview table allocates only 9–10% to the Call column and varies widths by breakpoint/action count; long Catalan headers such as **Convocatòria** can overflow without a header wrapping/overflow guard. Rebalance columns and/or wrap headers safely with Catalan coverage; no fix applied. |
| 5 | Confirmed | S | The dossier files panel is titled **Approved files** / **Fitxers aprovats** and has no description tying its files to the approved version; rename it to **Manuscript and auxiliary material** / **Memòria i material complementari** and add an approved-version description. No fix applied. |
| 6 | Confirmed | S | The dossier committee panel is titled **Current committee** / **Tribunal actual** and uses a `ul.committee-members` name/role list; **Defence appointment** uses `.facts-tight` label/value rows. Rename the title to **Committee** / **Tribunal** and render the members in the same facts style; update tests/visuals/docs. No fix applied. |
| 7 | Confirmed — UI/copy review required | M | The dossier action is a named button, the student name is bold, and the thesis title lacks truncation/tooltip. The **Committee** column shows hardcoded **Appointed** and a member count despite active-only rows; backend statuses are ACTIVE/SUPERSEDED/CANCELLED but only ACTIVE is displayed. Catalan issue copy uses **Informar d'una incidència**. No fix applied. |
| 8 | Confirmed — selector policy, component review, and dropdown audit required | L | No shared select/combobox component exists; 69 raw `<select>` controls are spread across 26 files. High-risk people pickers (topic co-advisor and external advisor, availability teacher, people-policy student, replacement candidates) exceed the dropdown comfort range and some list fetches cap at 100; small enums can remain native selects. Need a complete cardinality inventory, shared components, and server-side search where needed. No fix applied. |
| 9 | Confirmed | S | On small viewports the next-action panel heading stays a horizontal flex row between `.panel-heading-text` and the nowrap **View defence details** button; column stacking applies only to headings containing `.filter-row`. The description text is squeezed into the remaining narrow column. Stack the heading/actions on small viewports. No fix applied. |
| 10 | Confirmed | S | Mobile workflow progress lines use hard-coded gradient percentages (60% on a plain track, 42% on a forked stem, 22%/52% on the additional branch) rather than the actual stage positions, so the current-state segment can end before the current stage marker. Derive line segments from stage states/positions. No fix applied. |

## Owner decisions

Recorded 2026-12-24. Batch 3 implemented; item 8 deferred. [dropdown-inventory.md](dropdown-inventory.md) complete. Owner agreed [selection-controls-proposal.html](../../design/selection-controls-proposal.html) and all recommended decisions D1–D8 on 2026-12-24; <mark class="revision">Batch 4 implemented item 8.</mark>

- **Item 3 — status label:** use **Thesis status / Estat del treball** in **Academic facts**; keep the separate operational **Submission / Lliurament** fact unchanged.
- **Item 4 — overview table layout:** use the recommended option: rebalance `/overview?tab=theses` column widths and allow safe header wrapping; do not introduce shorter localized labels.
- **Item 7 — Committee column:** remove the entire **Committee** column, including the redundant **Appointed** and member-count content; keep any meaningful replacement state with the relevant issue/appointment context during implementation.
- **Item 8 — selectors:** agree the proposed cardinality thresholds, shared `SelectField`/searchable-combobox direction, and server-side search need, but item 8 must be preceded by joint inventory/cardinality and replacement-UI work together with the pending large-set selection report; keep item 8 deferred from the immediate fix batches.
- **Item 8 — replacement-UI agreement (2026-12-24):** owner agreed [selection-controls-proposal.html](../../design/selection-controls-proposal.html) and all recommended decisions D1–D8: shared `SelectField` and searchable people combobox, thresholds, state behavior, mobile inline panel, date-grouped slot picker, migration scope, and API contract directions; <mark class="revision">implemented in Batch 4.</mark>

### 1. Thesis process note spacing and panel-footer treatment

**Confirmed.** In `frontend/src/pages/tfe/MyThesisWorkspacePage.tsx`, the **Thesis process** panel renders `<p className="panel-note-copy">{t("tfe.myThesis.processNote")}</p>` immediately after `<ProcessDiagram ... />`. In `frontend/src/styles/components.css`, `.panel-note-copy` is a content description with `margin: 0 0 16px` and no top padding, so the note sits directly against the diagram. The shared panel footnote treatment is `.panel-footnote` (`margin: auto 0 0; padding-top: 14px`), intended for quiet footer copy at the bottom of a panel. The note explains the diagram legend, so it belongs in the panel footer rather than as a panel description.

**Fix.** Render the process note with `.panel-footnote` instead of `.panel-note-copy` so the shared panel-footer spacing applies without changing the copy or diagram. Add a frontend assertion for the footnote class and visual coverage of the student workspace process panel.

### 2. Version-history files column layout and download control overflow

**Confirmed.** In `frontend/src/pages/tfe/SubmissionPanel.tsx`, `VersionFiles` renders each file's file-kind label, filename, and size together inside `.submission-file-meta` beside `FileDownloadButton` in each `.submission-file-list li`. Both `.submission-file-meta` and the list row wrap, and the row uses `justify-content: space-between` in the narrow **Files** table column. With longer Catalan labels such as **Material complementari** and long filenames, the meta line and download control compete for width and can overflow or wrap awkwardly.

**Fix.** Present each file as a stacked meta block — file-kind label on the first line, filename and size below — with the download button vertically centered beside the two lines and no overflow. Keep the mobile stacking behavior, and cover Catalan labels and long filenames in frontend and visual tests.

### 3. “Call status” field title in Academic facts

**Confirmed — naming decision required.** In `frontend/src/pages/tfe/ThesisPanels.tsx`, the **Academic facts** fact labelled `t("tfe.thesis.callStatus")` renders `t(\`status.${displayedAttempt.status}\`)` for the displayed attempt chosen by `currentAttempt(thesis.attempts, thesis.enrolment?.attempt_id)`. The displayed values are `ThesisAttemptStatus` lifecycle states — **Enrolled**, **Under review**, **Approved for defence**, **Defended**, **Expired**, **Closed**, and **Cancelled** — not the status of the call itself. The call's code and name are already shown in the **Enrolment** fact. On the student `/theses/{id}/workspace?tab=detail` view there is no separate **Thesis state** card, so this fact is the student's direct lifecycle reference and the misleading **Call status** label is especially visible there. The label was introduced in the bugs-002 item 19 split and is currently recorded in the terminology register and frontend style guide as **Call status / Estat de la convocatòria**.

**Assessment of the proposed name.** **Submission status** is more descriptive than **Call status** for submission-centric states such as **Under review** and **Approved for defence**, and it reads naturally for students. However, staff and `VICEDEAN` readers of **Academic facts** already have a separate **Submission** fact showing the submission window status (`OPEN`/`LOCKED`), active version, and locked timestamp (`submissionFacts` in `ThesisFactsPanel`). Labelling the lifecycle fact **Submission status** next to that **Submission** fact would introduce two different submission-status concepts. The lifecycle also covers **Enrolled** before submission and **Defended**, **Expired**, **Closed**, and **Cancelled** beyond submission, so **Submission status** is narrower than the displayed value. A label such as **Thesis status** (covering the thesis/attempt lifecycle) avoids that conflict; if **Submission status** is preferred, the operational **Submission** fact needs a distinct label or grouping. Because this reverses a term accepted in bugs-002 item 19, the owner should choose the final English and Catalan label before implementation.

**Fix.** Pending label decision. Once chosen, update `tfe.thesis.callStatus` (or rename the key), the English and Catalan `tfe` catalogs, `ThesisFactsPanel`, frontend/visual tests, [the terminology register](../../guides/terminology.md), and the frontend style guide. No API, schema, or read-model change is required; the displayed value stays the current `ThesisAttemptStatus`.

### 4. Theses overview table columns and Catalan title overlap

**Confirmed — layout review required.** `OverviewPage` renders the theses table with `.overview-table-theses`, whose fixed-layout percentage widths vary by breakpoint and by action count (`has-extra-actions`, `has-many-actions`, `has-four-actions`). The **Call** column is constrained to 9–10%, while `.data-table th` uses the uppercase table-header style with `0.08em` letter spacing. Catalan labels such as **Convocatòria** — and other longer localized headers such as **Confidencialitat** — can exceed the allocated cell width. At desktop widths table header cells have no wrapping or overflow rule, so header text can spill into and overlap adjacent columns; at `<=980px` headers are forced to `white-space: nowrap`. Column sizing must account for both Catalan and English header widths and the varying action-cell widths.

**Fix.** Rebalance the `/overview?tab=theses` column widths and/or allow safe header wrapping or an appropriate shorter localized label so headers and cell content do not overlap across desktop, medium, and mobile breakpoints, including the extra/many/four-action variants. Add frontend layout coverage and visual checks for Catalan and English in the allowed overview roles.

### 5. Dossier “Approved files” panel title and description

**Confirmed.** `CommitteeDossierPage` renders the dossier file panel with only the `p35.dossier.files` title (`Approved files` / `Fitxers aprovats`) and the file list; there is no panel description. The approved version is shown separately in **Dossier metadata**. The panel contains the approved version's mandatory manuscript and optional auxiliary material, so its title should name those contents rather than implying that every file was individually approved, and a panel description should state that the listed files belong to the approved version. The terminology guide already defines **Manuscript / Memòria** and **Auxiliary file / Material complementari**.

**Fix.** Rename `p35.dossier.files` to **Manuscript and auxiliary material** / **Memòria i material complementari** and add a localized panel description stating that the files belong to the approved version (for example “Files of the approved version.” / “Fitxers de la versió aprovada.”). Update dossier frontend tests, visual fixtures, and any documentation quoting the old panel title. No API, schema, or backend change is required.

### 6. Dossier “Current committee” panel title and presentation

**Confirmed.** `CommitteeDossierPage` renders the committee panel with `t("p35.dossier.committee")` (`Current committee` / `Tribunal actual`) and a `ul.committee-members` list whose items show the member display name in `strong` above the role in `small`. The adjacent **Defence appointment** panel uses `dl.facts-tight` rows with a muted `<dt>` label and `<dd>` value for Date and time, Room, and Status. The **Current** qualifier is redundant because the dossier always shows the current committee, and the two adjacent panels should share the same compact facts presentation.

**Fix.** Rename `p35.dossier.committee` to **Committee** / **Tribunal** and replace the dossier member list with `dl.facts-tight` rows — one row per member with the role label and member name value — aligned with the **Defence appointment** panel. Update frontend/i18n/visual tests and any documentation or manual copy quoting **Current committee** / **Tribunal actual**. No API, schema, or backend change is required.

### 7. Teacher `/my-defence` committees table UI and copy review

**Confirmed — UI/copy review required.** In `MyDefencePage`:

1. **Dossier action.** The last action cell renders a named `button button-secondary button-small` link **Dossier** / **Dossier** beside `ThesisLinkIcon`. `/overview?tab=theses` uses compact icon-only `.overview-detail-link` actions with accessible labels and tooltips. Replace the dossier button with an icon action consistent with the overview, preserving the `p35.dossier.actionFor` accessible label/tooltip.
2. **Student name weight.** The **Student** cell wraps `studentLabel` in `<strong>`, which the `.data-table strong` rule renders bold. Render the name in normal weight (keeping the full-name `title` tooltip for the short name) instead.
3. **Thesis title truncation.** The first cell renders `<strong>{committee.thesis_title}</strong>` with no truncation or `title` attribute. `/overview?tab=theses` uses the truncated `.overview-title` treatment with `title={thesis.title}`. Apply equivalent truncation and full-title mouseover, making sure the table column allows the ellipsis to work.
4. **Committee column.** The header is **Committee** / **Tribunal** and the cell always renders the hardcoded copy `p27.committees.appointed` (**Appointed** / **Nomenat**) followed by `p27.committees.memberCount` (**3 members** / **3 membres**). The API's `committee_status` enum has `ACTIVE`, `SUPERSEDED`, and `CANCELLED`, but `activeCommitteeMemberships` filters to `ACTIVE` with `!is_past`, so the table never shows another status; the UI does not read `committee_status` at all. The member count is also redundant for the standard committee, and the replacement context is squeezed into the same column. Recommended: remove the **Appointed** and member-count lines; either remove the entire **Committee** column or retain only meaningful replacement context in the appropriate **Issue** / **Appointment** column.
5. **Catalan copy.** `p27.committees.fileIssue`, `reportIssueFor`, and `fileIssueTitle` use **Informar d'una incidència**; replace the Catalan UI copy with **Informar incidència** (and aligned title/description wording), updating frontend/i18n tests and the Catalan teacher manual where it quotes the label.

**Fix.** Apply the icon dossier action, normal-weight student name, truncated thesis title with full-title mouseover, simplified or removed **Committee** column content, and Catalan **Informar incidència** copy. Add frontend, i18n, and desktop/mobile visual coverage. No API or schema change is required.

### 8. Dropdown usefulness limit, selector components, and large-set dropdown audit

**Confirmed — selector policy, component review, and dropdown audit required.** The frontend has no shared select or combobox primitive under `frontend/src/components`; selection controls are 69 raw native `<select>` elements across 26 files, with labels, requirement markers, help text, and option lists repeated per page. Preliminary inventory:

1. **High-risk people pickers — replace with searchable comboboxes and server-side search.** `TopicFormDrawer` renders a co-advisor `<select>` containing both `options.coadvisor_teachers` and `options.external_persons` from `GET /api/v1/topics/form-options`; `TopicsService.form_options` loads every active `Teacher` and `ExternalPerson` row and sorts externals by organisation. The reported real volume is about 180 teachers + 1,150 external persons. The modality B external-advisor select renders the same external persons. `AvailabilityDrawer` populates the teacher select from `listTeachersForPolicy()` (`/teachers?limit=100&offset=0`, default limit 100), `PeoplePolicyPage` populates the student select from `listStudentsForPolicy()` (`/students?limit=100&offset=0`), and `ThesisPage` renders all eligible `listCommitteeReplacementCandidates()` rows; each is capped or can grow to a large population. Capped fetches silently omit records beyond 100, so search must move server-side rather than merely adding client-side filtering.
2. **Growth-risk configuration lists — inventory and decide by expected cardinality.** Term, call, degree, area, room, slot, evaluation-scheme source, import-template, and overview call-term/degree/filter selects currently read bounded configuration or historical data, often with `limit: 100`/`500`. These are small in the current fixtures and usually predictable, but accumulated calls/terms/degrees/slots or future data growth can exceed comfortable dropdown scanning and truncate silently; record expected counts per source and decide keep-versus-searchable.
3. **Small fixed enums — keep native selects through a shared field component.** Locale, modality, confidentiality reason, access/availability reason, status and scope filters, appointment/committee filters, rejection/result categories, scope choices, and similar closed enums (2–6 values) remain native `<select>` controls; they still need consistent label, requirement, help, validation, and styling through a shared primitive.

**Working selector guidance to confirm.** Use visible radio/segmented choices for roughly 1–5 always-visible options when applicable; a native dropdown is comfortable up to about 10–15 items and borderline to about 25 only for predictable, known options in a stable order; use a searchable combobox above about 25 items or whenever users must recall a name among many; use server-side search, grouped/limited results, and keyboard navigation for hundreds or thousands. Predictability matters as much as count.

**Component assessment.** No shared `SelectField` or searchable combobox component exists. All pages write raw `<select>`/`<option>` markup and repeat `FieldLabel`, requirement, help, and error wiring; there is no keyboard/ARIA combobox pattern, async loading/empty/error state, or shared grouping/selected-value behavior for large sets. The fix should introduce a shared native short-list field component and a shared accessible searchable combobox component (ARIA combobox/listbox, keyboard navigation, clear/optional handling, grouping such as internal/external, loading/empty/error states, localized labels, and required/optional/help/invalid wiring), then migrate selection controls onto them.

**Fix / work plan.**

1. Produce a dropdown inventory artifact before implementation: every select occurrence with route/component/role, current control, option source/API and filter/limit, expected cardinality from fixtures and the target real environment, searchability/predictability, classification (keep native select via shared field / replace with searchable combobox / different selector / needs backend search), and required API changes. Include every item from the pending large-set report and agree the replacement UI artifact with the owner.
2. Record the selector-count guidance and shared-component rule in the frontend style guide; inventory the existing 69 controls and require future selection controls to use the shared components.
3. Build shared selection primitives and migrate the high-risk people pickers first: topic co-advisor (internal/external groups) and external advisor, availability teacher, people-policy student, and committee replacement candidates. Add or extend search/pagination endpoints and remove fixed-100 fetching so all records are reachable; never render hundreds of options into a native select. Preserve selected IDs and labels, role authorization, localization, and existing payload semantics.
4. Migrate growth-risk reference lists according to the agreed threshold, leaving small fixed enums on the shared native select/field primitive.
5. Add component accessibility/keyboard tests, unit/integration tests for search, pagination, capped-list removal, empty/loading/error states, and both locales; add desktop/mobile visual coverage including a large synthetic dataset, and update the pending report, style guide, and API documentation. No schema migration is expected unless search requires database indexes.

### 9. “Prepare for your defence” panel narrow content on small viewports

**Confirmed.** In `frontend/src/pages/tfe/MyThesisWorkspacePage.tsx`, the student **Prepare for your defence** next-action panel (`.my-thesis-next-action`) renders `.panel-heading-text` with the kicker, title, and `<p className="panel-note-copy">{t(nextAction.reasonKey, nextAction.reasonVars)}</p>` alongside `.panel-heading-actions` containing the **View defence details** button. `.panel-heading` is a `display: flex; justify-content: space-between` row; `.panel-heading-text` is `flex: 1 1 auto; min-width: 0`, and `.panel-heading-actions .button` is `white-space: nowrap`. At `<=760px`, `responsive.css` sets only `align-items: flex-start` on `.panel-heading`; the `flex-direction: column` stacking rule applies only to `.panel-heading:has(.filter-row)`. The action button therefore occupies its intrinsic width and squeezes the description into the narrow remaining column.

**Fix.** On small viewports, stack panel headings that contain `.panel-heading-actions` (or this next-action heading specifically) into a column so the title and description use the full panel width, with the action wrapping or sitting below using the existing mobile action alignment. Add responsive frontend/visual coverage at mobile width. No API or schema change is required.

### 10. Mobile workflow diagram current-state progress line is too short

**Confirmed.** `ProcessMobile` in `frontend/src/pages/tfe/MyThesisWorkspacePage.tsx` draws the vertical workflow line as one pseudo-element behind the stages, and `frontend/src/styles/features.css` colours it with fixed gradient stops independent of the actual stages: `.process-mobile-track::before` changes from `--ok` to `--line` at 60%; `.process-mobile.has-fork::before` changes at 42%; and `.process-mobile-branch.is-additional::before` uses fixed 22% and 52% stops. Because stage count and current state vary by thesis state and call, the highlighted/current-state segment can end before the current stage marker. The desktop diagram avoids this by colouring line segments per stage through `.stage.is-done` / `.is-current` / `.is-failed`.

**Fix.** Derive the mobile progress line from the actual stage states and positions — for example render connector segments per stage or expose stage-index/count CSS custom properties — so the highlighted segment reaches the current stage marker and future stages remain neutral, including the forked common stem and both ordinary/additional branches. Add frontend/visual coverage at mobile width for ordinary and additional-call current states. No API or schema change is required.


## Implementation order

Proposed solving path after owner decisions:

1. **Batch 1 — low-risk frontend fixes:** implemented; items 1, 2, 5, 6, 9, and 10. Change the process note to `.panel-footnote`; implement the stacked version-file cell scoped to `VersionFiles`; rename the dossier files panel and add its approved-version description; rename and restyle the dossier committee panel; stack mobile panel headings with actions; derive the mobile workflow progress line from actual stage geometry. Add frontend, manual, and visual coverage.
2. **Batch 2 — table consistency and `/my-defence`:** implemented; items 4 and 7. Extract/reuse the truncated-title tooltip treatment; rebalance overview columns with safe header wrapping; apply the icon dossier action, normal student weight, truncated thesis title, remove the redundant **Committee** column, and change Catalan copy to **Informar incidència**. Test desktop, medium, and mobile in Catalan and English.
3. **Batch 3 — status label:** implemented; item 3. Rename the **Academic facts** fact to **Thesis status / Estat del treball** and update tests, the terminology register, and the frontend style guide; no API or schema change.
4. **Batch 4 — item 8:** <mark class="revision">implemented.</mark> Precondition 1 complete — [dropdown-inventory.md](dropdown-inventory.md) records all 69 controls, cardinalities, classifications, and API changes. Precondition 2 complete — [selection-controls-proposal.html](../../design/selection-controls-proposal.html) and all recommended decisions D1–D8 were agreed by the owner on 2026-12-24. Built shared `SelectField`, `SearchableCombobox`, and `SlotPickerField` primitives, added backend search/pagination where needed, migrated high-risk people pickers, the scheduling slot picker, and all remaining production native selects through `SelectField`.

## Resolution

| # | Commit | Result |
|---|---|---|
| 1 | `ecf9ffe` | Resolved — the process note uses the shared `.panel-footnote`; frontend/visual coverage added. |
| 2 | `ecf9ffe` | Resolved — version-history files stack the kind above filename/size with the download control centered beside the block and a full-width mobile Files cell. |
| 3 | `7eb7618` | Resolved — the **Academic facts** attempt-lifecycle fact is labelled **Thesis status / Estat del treball** (`tfe.thesis.thesisStatus`); the operational **Submission / Lliurament** fact is unchanged. |
| 4 | `374697e` | Resolved — `/overview?tab=theses` columns rebalanced across breakpoints and action counts with safe header wrapping; verified in Catalan and English at 1440, 1184, and 390 px. |
| 5 | `ecf9ffe` | Resolved — dossier panel renamed **Manuscript and auxiliary material** with **Files of the approved version.** description. |
| 6 | `ecf9ffe` | Resolved — dossier panel renamed **Committee** with members rendered as `.facts-tight` role/name rows. |
| 7 | `374697e` | Resolved — `/my-defence` committee table uses the icon-only Dossier action, normal-weight student names, and truncated thesis titles with full-title tooltips; the **Committee** column is removed with replacement context kept in **Issue**; Catalan copy uses **Informar incidència**. |
| <mark class="revision">8</mark> | <mark class="revision">`05bb1b5`</mark> | <mark class="revision">Resolved — shared `SelectField`, `SearchableCombobox`, and `SlotPickerField` primitives added; five people pickers and date-grouped scheduling slot picker migrated with server search/paging; all 69 production selection controls migrated; verification and docs updated.</mark> |
| 9 | `ecf9ffe` | Resolved — mobile panel headings containing actions stack into a column so content uses the full width. |
| 10 | `ecf9ffe` | Resolved — mobile workflow rails render per stage and colour from actual stage state and geometry. |

**Verification:** Batch 1 — frontend tests 469 passed across 64 files; lint, typecheck, production build, and npm audit (0 vulnerabilities) passed; full Playwright visual suite passed (83 passed, 3 existing mobile skips). Backend unaffected. Batch 2 — frontend tests 470 passed across 64 files; lint, typecheck, production build, and npm audit (0 vulnerabilities) passed; full Playwright visual suite passed (84 passed, 4 skipped: 3 existing mobile/project skips plus the new desktop-only medium-width check). Backend unaffected. Batch 3 — frontend tests 470 passed across 64 files; lint, typecheck, production build, and npm audit (0 vulnerabilities) passed; full Playwright visual suite passed (84 passed, 4 skipped: 3 existing mobile/project skips plus the desktop-only medium-width check). Backend unaffected. Item 8 precondition 1 — documentation only: added and verified [dropdown-inventory.md](dropdown-inventory.md) covering all 69 `<select>` occurrences across 26 files; no code/runtime change. Item 8 precondition 2 — design artifact only: added [selection-controls-proposal.html](../../design/selection-controls-proposal.html); HTML structure checked and artifact rendered at 1440 and 390 px with no horizontal overflow; no code/runtime change. Item 8 owner agreement — documentation only: replacement-UI artifact and recommended decisions D1–D8 approved 2026-12-24; no code/runtime change. <mark class="revision">Batch 4 (item 8) — backend pytest 479 passed, 2 skipped, 5 deselected with 87.99% coverage; Ruff, Mypy, schema-check, OpenAPI drift check, and `api-check` passed; frontend 485 tests passed across 67 files; frontend lint, typecheck, production build, and npm audit (0 vulnerabilities) passed; full Playwright visual suite passed (86 passed, 4 skipped: 3 existing mobile/project skips plus the desktop-only medium-width check).</mark>

## Follow-ups

- None yet.
