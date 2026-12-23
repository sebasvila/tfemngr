<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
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

<div class="revision">

7. **Teacher `/my-defence` committees table UI and copy review** — teacher; `/my-defence`, active committees table.
   - Reported items:
     1. Dossier action should be an icon instead of a named button.
     2. Student name should use normal weight instead of boldface.
     3. Like `/overview?tab=theses`, truncate the thesis title and show the full title on mouseover.
     4. The **Committee** column is confusing: **Appointed** is obvious because the teacher only sees appointed committees, and **3 members** is obvious too; assess what values can appear there and whether the column should remain.
     5. Catalan: **Informar d'una incidència** → **Informar incidència**.
   - Context: “[teacher] /my-defence > committees table : (1) Dossier button as an icon instead of named button. (2) Student name in normal weight instead of boldface. (3) Like in /overview?tab=theses; make thesis title truncated and full title as mouseover. (4) Committee column is confuse. What means 'appointed'? obviouly it is appointed otherwise teacher will not see it. whict other values can appear there? And, '3 members' obviously! assess. (5) Catalan: Informar d'una incidència -> Informar incidència”

</div>

## Assessment

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | S | `MyThesisWorkspacePage` renders the process note with `.panel-note-copy` immediately after `ProcessDiagram`; the shared `.panel-footnote` treatment adds footer separation. No fix applied. |
| 2 | Confirmed | S | `VersionFiles` puts the kind label, filename, and size in one wrapping meta line beside the download button; longer Catalan labels compete with the button in the narrow Files column. Stack the kind above filename and size and vertically center the button; no fix applied. |
| 3 | Confirmed — naming decision required | S | The **Call status** fact renders `displayedAttempt.status` (`ThesisAttemptStatus`), not the call's own status. **Submission status** is more descriptive than **Call status** for the student but overlaps the separate operational **Submission** fact and the lifecycle includes **Enrolled**, **Expired**, **Closed**, and **Cancelled**; choose the final label, then update i18n, tests, and terminology. No fix applied. |
| 4 | Confirmed — layout review required | M | The fixed-layout theses overview table allocates only 9–10% to the Call column and varies widths by breakpoint/action count; long Catalan headers such as **Convocatòria** can overflow without a header wrapping/overflow guard. Rebalance columns and/or wrap headers safely with Catalan coverage; no fix applied. |
| 5 | Confirmed | S | The dossier files panel is titled **Approved files** / **Fitxers aprovats** and has no description tying its files to the approved version; rename it to **Manuscript and auxiliary material** / **Memòria i material complementari** and add an approved-version description. No fix applied. |
| 6 | Confirmed | S | The dossier committee panel is titled **Current committee** / **Tribunal actual** and uses a `ul.committee-members` name/role list; **Defence appointment** uses `.facts-tight` label/value rows. Rename the title to **Committee** / **Tribunal** and render the members in the same facts style; update tests/visuals/docs. No fix applied. |
| <mark class="revision">7</mark> | <mark class="revision">Confirmed — UI/copy review required</mark> | <mark class="revision">M</mark> | <mark class="revision">The dossier action is a named button, the student name is bold, and the thesis title lacks truncation/tooltip. The **Committee** column shows hardcoded **Appointed** and a member count despite active-only rows; backend statuses are ACTIVE/SUPERSEDED/CANCELLED but only ACTIVE is displayed. Catalan issue copy uses **Informar d'una incidència**. No fix applied.</mark> |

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

<div class="revision">

### 7. Teacher `/my-defence` committees table UI and copy review

**Confirmed — UI/copy review required.** In `MyDefencePage`:

1. **Dossier action.** The last action cell renders a named `button button-secondary button-small` link **Dossier** / **Dossier** beside `ThesisLinkIcon`. `/overview?tab=theses` uses compact icon-only `.overview-detail-link` actions with accessible labels and tooltips. Replace the dossier button with an icon action consistent with the overview, preserving the `p35.dossier.actionFor` accessible label/tooltip.
2. **Student name weight.** The **Student** cell wraps `studentLabel` in `<strong>`, which the `.data-table strong` rule renders bold. Render the name in normal weight (keeping the full-name `title` tooltip for the short name) instead.
3. **Thesis title truncation.** The first cell renders `<strong>{committee.thesis_title}</strong>` with no truncation or `title` attribute. `/overview?tab=theses` uses the truncated `.overview-title` treatment with `title={thesis.title}`. Apply equivalent truncation and full-title mouseover, making sure the table column allows the ellipsis to work.
4. **Committee column.** The header is **Committee** / **Tribunal** and the cell always renders the hardcoded copy `p27.committees.appointed` (**Appointed** / **Nomenat**) followed by `p27.committees.memberCount` (**3 members** / **3 membres**). The API's `committee_status` enum has `ACTIVE`, `SUPERSEDED`, and `CANCELLED`, but `activeCommitteeMemberships` filters to `ACTIVE` with `!is_past`, so the table never shows another status; the UI does not read `committee_status` at all. The member count is also redundant for the standard committee, and the replacement context is squeezed into the same column. Recommended: remove the **Appointed** and member-count lines; either remove the entire **Committee** column or retain only meaningful replacement context in the appropriate **Issue** / **Appointment** column.
5. **Catalan copy.** `p27.committees.fileIssue`, `reportIssueFor`, and `fileIssueTitle` use **Informar d'una incidència**; replace the Catalan UI copy with **Informar incidència** (and aligned title/description wording), updating frontend/i18n tests and the Catalan teacher manual where it quotes the label.

**Fix.** Apply the icon dossier action, normal-weight student name, truncated thesis title with full-title mouseover, simplified or removed **Committee** column content, and Catalan **Informar incidència** copy. Add frontend, i18n, and desktop/mobile visual coverage. No API or schema change is required.

</div>

## Implementation order

1. Apply `.panel-footnote` to the student thesis workspace process note and add frontend/visual coverage.
2. Reflow the version-history **Files** column as a stacked file-kind/filename/size block with a vertically centered download button and coverage for Catalan labels and long filenames.
3. Decide the **Academic facts** lifecycle-status label (assess **Submission status** versus **Thesis status**), then update the i18n key/catalogs, tests, terminology register, and visual coverage.
4. Rebalance the `/overview?tab=theses` table columns and header wrapping for Catalan labels across viewport and action-count variants, with frontend and visual coverage.
5. Rename the dossier files panel to **Manuscript and auxiliary material** and add the approved-version panel description, updating i18n, tests, visual fixtures, and documentation.
6. Rename the dossier committee panel to **Committee** / **Tribunal** and render members with the shared `.facts-tight` label/value layout, updating i18n, tests, visual fixtures, and documentation.
7. <mark class="revision">Apply the `/my-defence` committees table review: icon dossier action, normal-weight student name, truncated title with full tooltip, simplified/removed redundant **Committee** column content, and Catalan **Informar incidència** copy with frontend/visual coverage.</mark>

## Resolution

| # | Commit | Result |
|---|---|---|
| 1 | — | Open — no fix applied |
| 2 | — | Open — no fix applied |
| 3 | — | Open — naming decision required; no fix applied |
| 4 | — | Open — no fix applied |
| 5 | — | Open — no fix applied |
| 6 | — | Open — no fix applied |
| <mark class="revision">7</mark> | <mark class="revision">—</mark> | <mark class="revision">Open — no fix applied</mark> |

**Verification:** Not run; the report is open.

## Follow-ups

- None yet.
