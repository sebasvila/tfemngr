# bugs-003 — Minor P2.1 UI and copy fixes

- **Phase:** 2
- **Type:** Bug report
- **Status:** Implemented
- **Opened:** 2026-11-19
- **Reported by:** Project owner
- **Related:** [plan.md](plan.md) §4 P2.1; [bugs-002](bugs-002.md); [bugs-004](bugs-004.md) (superseded); [frontend style guide](../../guides/frontend-style-guide.md)
- **Applied:** 2026-11-19
- **Verification:** `make check`; `make visual`

This is the single batch for minor P2.1 UI and copy fixes. Add new minor items here instead of opening a separate bug file.

## Original report

1. Do not use multiple genre (composed) words like “Matriculat/ada”; use the normative masculine as a generic instead.
2. Button “Cancel exclusion” in `/admin/people-policy` is a delete button and must follow the application standard reddish style.
3. In `/admin/people-policy` > Academic state: the labels “Current state” and “Academic state” refer to the same value and look duplicated.
4. In `/admin/slots` > Defence slots: “Defence period” and the other facts are rendered with the label and value at opposite ends of the panel, which is hard to read on large viewports. Associate each label with its value more tightly.
5. In `/admin/slots` > Slot pattern: the excluded dates are rendered in two columns, leaving a lot of white space on wide viewports. Use more columns when space allows.
6. Same page and panel: “Select all” and “Clear” are not visually related to the checkbox list.
7. Same page and panel: when the slot length does not divide the window length, slots cannot be generated. The note says so, but the feedback is unsatisfactory; provide clear feedback beyond disabling the save button, such as emphasising the note, changing the input background, or another clear treatment.
8. Panel “Block a room”: apply the previous improvement with more columns to the slot checkbox list, so it uses the available width instead of staying at two columns.
9. Panel “Block a room” has no appealing visual aspect and looks messy in a wide viewport: elements have inconsistent heights, the element titles are unaligned and use different fonts, and the overall layout does not help the user understand the function.
10. “Existing blackouts” shows the total number on the right margin, detached from the title. Remove the global number, or place it next to the title; keep the per-room counts.

## Assessment

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | S | Replace composed Catalan gender forms with the normative masculine generic. |
| 2 | Confirmed | S | Use `button-danger` and add the destructive-action confirmation. |
| 3 | Confirmed | S | Remove the duplicated read-only state, or show the saved state only while the form is dirty. |
| 4 | Confirmed | S | Use a compact facts layout so each label sits next to its value. |
| 5 | Confirmed | S | Use an auto-fill date grid that adds columns when space allows. |
| 6 | Confirmed | S | Group the date list and its select/clear actions in one bounded panel. |
| 7 | Confirmed | S | Show a specific inline validation message and error treatment when the window and slot length are incompatible. |
| 8 | Confirmed | S | Apply the auto-fill multi-column treatment to the Block a room slot list. |
| 9 | Confirmed | M | Unify field titles, control heights, spacing, and the action area in the Block a room panel. |
| 10 | Confirmed | S | Remove the detached global count or attach it to the title; keep per-room counts. |

### 1. Catalan composed gender forms

The Catalan catalogue contains composed forms in user-facing labels:

| Key | Current | Expected |
|---|---|---|
| `people.policy.teacher` | Professor/a | Professor |
| `people.policy.state.enrolled` | Matriculat/ada | Matriculat |
| `people.policy.state.suspended` | Suspès/ssa | Suspès |
| `people.policy.state.graduated` | Graduat/ada | Graduat |
| `tfe.overview.advisor` | Director/a o tutor/a | Director o tutor |
| `tfe.overview.searchTopics` | Cerca títol o director/a o tutor/a | Cerca títol o director o tutor |
| `tfe.overview.searchTheses` | Cerca títol, estudiant o director/a o tutor/a | Cerca títol, estudiant o director o tutor |

Slash-separated role alternatives such as “Director / Tutor” are not gender forms and remain valid. Add the rule to the frontend style guide so future copy does not reintroduce the pattern.

### 2. Cancel-exclusion visual treatment

The teacher-availability row action in `frontend/src/pages/PeoplePolicyPage.tsx` uses:

```text
button button-secondary button-small
```

It removes the active availability exclusion, so it must use:

```text
button button-small button-danger
```

The label stays **Cancel exclusion** because the record is cancelled rather than deleted. The destructive-action policy also requires a `ConfirmDialog` before the request; the dialog should state that the teacher becomes available again for the excluded period.

### 3. Duplicated academic state

**Confirmed.** The read-only “Current state” fact and the “Academic state” selector refer to the same field, `StudentAcademicState.state`:

- the fact shows the persisted `academicState.state`;
- the selector holds the editable draft `state`, initialised from that value.

They match on load and diverge after the user changes the selector before saving, but the page does not explain the difference. Remove the read-only fact and let the selector carry the current value. If the saved value should remain visible during unsaved edits, show a small **Saved state** line only when `state !== academicState.state`.

### 4. Slots facts layout

**Confirmed.** The **Defence slots** panel renders the defence period, daily window, and slot length as `.facts` rows. The shared `.facts div` rule uses `justify-content: space-between`, so on wide screens the value is pushed to the far right of the panel and becomes visually detached from its label.

Add a compact facts modifier for this panel, for example:

```text
facts facts-tight
```

with left-aligned values, a small label/value gap, and the same wrapping behaviour on mobile. Keep the existing global `.facts` layout for pages where right-aligned values are intentional.

### 5. Slot-pattern date grid

**Confirmed.** The pattern form uses the shared `.checkbox-grid`, which is fixed at two columns on desktop. With only a handful of defence dates, this leaves large empty areas on wide screens and makes the date list look sparse.

Use a shared date/slot auto-fill grid for these lists, for example:

```text
checkbox-grid checkbox-grid-auto
```

```css
.checkbox-grid-auto {
  grid-template-columns: repeat(auto-fill, minmax(13rem, 1fr));
}
```

Keep the existing single-column behaviour below the mobile breakpoint. Do not change the global `.checkbox-grid`, because other forms rely on its two-column default.

### 6. Date-selection controls

**Confirmed.** The “Select all” and “Clear” buttons are siblings below the checkbox grid, separated only by help text. They read as page-level actions rather than controls for the date list.

Group the date list and its actions in one bounded area, reusing existing primitives:

- `.checkbox-panel` or a `fieldset` with a “Defence dates” legend;
- a header row containing the excluded count and the **Select all** / **Clear** buttons;
- the date checkbox grid inside the same panel.

Keep the buttons secondary and small. Do not introduce a new container style when the existing checkbox panel already provides the border and background.

### 7. Slot-pattern validation feedback

**Confirmed.** The save button is disabled when the daily window cannot be divided into equal slots, but the only explanation is a static help line. The user cannot tell which value is wrong or what to change.

Provide proactive, specific feedback:

- If the end time is not after the start time, say so next to the time fields.
- If the slot length is not a whole number of minutes greater than zero, say so.
- If the window duration is not divisible by the slot length, say so with the numbers, for example: “09:00–14:00 is 300 minutes; 300 is not divisible by 90. Choose 60 or 75 minutes.”
- If all defence dates are excluded, state that separately.
- Mark the relevant input with `aria-invalid`, connect it to the message with `aria-describedby`, and use the existing `.field-error`/error surface styling so the input border or background changes.
- Use a polite live region for the message so it is announced while the user edits.
- Keep the save button disabled while the values are invalid, but do not rely on that alone as the feedback.

The static generic help line can remain when the values are valid, but the invalid state should replace it with the actionable explanation.

### 8. Block-a-room slot columns

**Confirmed.** The **Block a room** slot checkbox list uses the same fixed two-column `.checkbox-grid` as the date list. On wide screens it leaves unused space and makes the slots look unnecessarily tall.

Apply the shared `checkbox-grid-auto` modifier from item 5 to this list as well. The slot labels are short, so the same 13rem minimum is a reasonable starting point; adjust the minimum only if the visual check shows that more columns would fit comfortably. Keep the single-column mobile behaviour and do not change the global `.checkbox-grid`.

### 9. Block-a-room visual structure

**Confirmed.** The panel mixes several field patterns: Room and Reason use form labels, while Blackout date and Slots use muted help text as titles; the date buttons, slot checkboxes, inputs, and submit button do not share a consistent height or rhythm. On a wide screen the result looks loose and does not communicate a clear sequence.

Align the panel with the approved slots artifact and one consistent form structure:

- Use the same label typography for **Room**, **Blackout date**, **Slots**, and **Reason**; do not use `field-help` as a field title.
- Prefer a `fieldset`/`legend` for the date and slot groups so their titles are semantically and visually consistent.
- Use one control-height scale: inputs and selects at the standard height, date choices at a consistent smaller height, slot rows with uniform padding, and the primary action at the standard button height.
- Put the selected-slot count and the primary action in a clear footer row rather than mixing the button into the field grid.
- Use a deliberate two-column field arrangement on wide screens only where fields are related; keep date and slot selection full width and collapse to one column on mobile.
- Reuse the existing form, button, checkbox, and status primitives. If a new slot-row style is required, update the frontend style guide with it.
- Use the approved `docs/design/slots-admin-form-proposal.html` as the visual reference. If the fix changes the panel structure beyond that artifact, refresh the artifact and obtain approval before implementation.

### 10. Existing-blackouts total count

**Confirmed.** The **Existing blackouts** heading renders the global count as a `CountChip` at the far right of the panel heading, while each room group already has its own count. The global number is visually detached from the title and duplicates information that is more useful per room.

Remove the global count. Keep the per-room `CountChip` in each group row. If a total is still needed for scanning, render it as part of the heading itself, for example **Existing blackouts (3)**, not at the opposite edge of the panel.

## Implementation order

1. Replace the composed Catalan forms and add the copy rule to the frontend style guide.
2. Change the cancel action to `button-danger`, add its confirmation dialog, and update the frontend test.
3. Remove or conditionally render the duplicated academic-state fact, and add a test for the dirty-state presentation.
4. Apply the compact facts layout to the slots page and update the visual check.
5. Add the shared auto-fill grid modifier to the slot-pattern date list.
6. Group the date list and its select/clear actions in one panel.
7. Add specific slot-pattern validation feedback, input error styling, and accessibility attributes.
8. Apply the same auto-fill modifier to the Block a room slot list and update the visual check.
9. Restructure the Block a room panel for consistent titles, heights, spacing, and action placement; update the visual check.
10. Remove the detached Existing blackouts total count and keep the per-room counts.
11. Run `npm --prefix frontend test`, `make check`, and `make visual`.

## Resolution

Implemented on 2026-11-19:

- Replaced the composed Catalan gender forms with the normative masculine generic and added the rule to the frontend style guide.
- Changed the cancel-exclusion action to `button-danger` and added the `ConfirmDialog` confirmation.
- Removed the duplicated academic-state fact; the saved state is shown only when the selector has unsaved changes.
- Added the compact `facts-tight` layout to the slots facts.
- Added the shared `checkbox-grid-auto` layout to the slot-pattern date list and the Block a room slot list.
- Grouped the date list with its select/clear actions in a `checkbox-panel` fieldset.
- Added specific slot-pattern validation messages, `aria-invalid`, `aria-describedby`, and error input styling.
- Restructured Block a room with consistent labels, fieldset legends, control heights, and a form-actions footer.
- Removed the detached global Existing blackouts count while keeping the per-room counts.
- Updated component and visual tests for the changed interactions.

Verification: `make check` passed with 178 backend tests passed, 1 skipped, 84.96% coverage, and 245 frontend tests across 45 files. `make visual` passed 23 checks with 3 intentional skips.

## Follow-ups

- `bugs-004` is superseded by this record.
- No plan amendment: all ten items were package-local UI and copy corrections.
- No visual-artifact gate applied.
