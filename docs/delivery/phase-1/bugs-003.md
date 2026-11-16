# bugs-003 — Overview interactions and navigation polish

- **Phase:** 1
- **Type:** Bug report
- **Status:** Closed — item 1 dismissed by the owner; items 2–5 implemented
- **Opened:** 2026-11-13
- **Reported by:** sebas
- **Related:** plan.md; amend-002.md (TFE overview)
- **Applied:** 2026-11-13 (items 2–5)
- **Closed:** 2026-11-16 (item 1 dismissed; cross-referenced to bugs-005 item 5)
- **Verification:** `make check`; `make visual`

## Original report

1. **fails to load a page** — admin;
   /admin/people;
   medium screen.

   - Expected: The directory page should be shown
   - Actual: A message asking to reload the page is shown
   - Context:

2. **avoid link in overview open topics title** — vicedean;
   /overview.
   - Expected: Rows in tab 'Open topics' have an icon at end of row
     that opens an offer full view using a right drawer.
   - Actual: Topic title is a link that opens full offer view.
   - Context: Assume the same behaviour and interaction that is used
     in other tab for theses. This a minor change over previous
     amendment.

3. **overview tabs require a count badge** - admin|vicedean|coordinator;
   /overview.
   - Expected: tab switchers have attached a count badge with the
     number of elements in each tab.
   - Actual: only tabs rendered.
   - Context: apply the same criterion as in /topics tabs

4. **remove hline in overview** - admin|vicedean|coordinator;
   /overview.
   - Expected: There is no hline between tab switcher and search box.
   - Actual: an hline exists there.
   - Context: the line is visual noise.

5. **improve back buttons label** - all;
   /theses/id et altri.
   - Expected: The text of all back buttons in second level pages must
     begin by a "back to". For instance, in thesis view /theses/{id},
     the top right button must be labeled as "Back to TFE overview"
     (or Catalan equivalent).
   - Actual: some of these labels do no make clear the action.



## Assessment

Assessed on 2026-11-13.

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Needs reproduction | M | Not reproduced with mock data at 700–1440 px; needs the exact browser, width, console, and network response |
| 2 | Confirmed | S/M | Title is the only trigger; expected end-of-row icon and drawer need a small interaction change |
| 3 | Confirmed | S | `Tabs` already accepts ReactNode labels; use the shared `CountChip` |
| 4 | Confirmed | S | The line is the shared `.tab-row` border; override only for the overview |
| 5 | Confirmed | S | The thesis-detail back labels need “Back to …” translations; other audited back actions already comply |

Result values: **Confirmed**, **Needs reproduction**, **Not reproduced**,
**By design**, **Needs spec**.

### 1. `/admin/people` fails at medium width

**Dismissed (2026-11-16).** The owner dismissed this item and cross-referenced
it to [bugs-005](bugs-005.md) item 5. No reproduction or fix is required. The
investigation notes below are retained for history.

**Needs reproduction.** The reported page is the page-level error boundary:
the user sees the Retry/Reload card rather than the directory. The current
directory code has no width-dependent rendering except `RowActions`, and
existing visual coverage loads `/admin/people` successfully at 700, 760, 800,
900, 980, 1000, 1100, 1200, 1300, and 1440 px with both four- and five-action
rows. No error was reproduced with the standard mocked directory payload.

The likely causes are data-specific or environment-specific:

- a missing or malformed `account.role_grants` array in the directory response;
- an invalid `last_login_at` value reaching `formatSchoolDateTime`;
- a stale development bundle or a failed lazy chunk;
- a browser/extension or HMR failure unrelated to the viewport.

**Investigation.** Capture the browser console (`Page render failed` is emitted
by `PageErrorBoundary`) and the failing `/api/v1/admin/people` response. Record
the exact viewport width, browser, and whether the page was opened directly or
navigated to. Reproduce with the real directory record that fails, then add a
defensive regression test around that payload.

**Fix.** Only after reproducing: guard the specific nullable field or correct
the backend projection. Do not add a blanket reload fallback.

### 2. Replace the topic-title link with an end-of-row icon

**Confirmed.** The Open topics title is currently a button that opens the
abstract drawer. There is no trailing action column in the topics table. The
Theses tab already has a trailing document icon that opens the thesis detail
view, so the two tables have inconsistent interactions.

**Fix.** Render the topic title as plain text and add a trailing icon link or
button using the same accessible treatment as the thesis detail icon. The icon
opens the topic/offer detail in the existing side drawer. Remove the title
button and its `aria-haspopup="dialog"` behavior.

**Resolved.** The shared `Drawer` opens from the right by default; the offer
detail uses that right-side interaction with the same focus and close behavior
as the other drawers. “Offer full view” uses the fields currently available to
the overview: title, abstract, owner, modality, degrees, and confidentiality.
If more topic fields are needed later, extend the overview read model rather
than opening a second navigation pattern.

### 3. Add count chips to the overview tabs

**Confirmed.** The overview passes plain labels to `Tabs`; the `/topics` tabs
already use the shared `CountChip`. `Tabs` accepts a `ReactNode` label, so no
component change is required.

**Fix.** Add a count chip after each tab label, using the total number of
records in that tab. The Theses query is currently enabled only while the
Theses tab is active; enable it on page load, or return both totals from a
small overview-count endpoint, so the Theses badge is correct before the tab
is opened. Use the API `total`, not the number of loaded rows, if the list can
exceed the 500-row request cap.

### 4. Remove the full-width rule below the overview tabs

**Confirmed.** The line is the global `.tab-row` bottom border
(`components.css:216`). Other pages use the same component and may rely on it,
so the global rule should not be removed.

**Fix.** Add a page-specific wrapper or a `Tabs` variant that removes only the
full-width bottom border on `/overview`. Keep the active tab’s own underline;
the report is about the horizontal rule between the tab row and the search
box, not the selected-tab indicator.

### 5. Make back-button labels explicit

**Confirmed for `/theses/{id}`.** The thesis detail page uses navigation labels
for several return paths (`ThesisPage.tsx:140-151`):

- `nav.myThesis` renders **My thesis**;
- `nav.tfeOverview` renders **TFE overview**;
- `nav.myTheses` renders **My theses**.

The assigned-offers and Registrar’s Office paths already use **Back to …**.
The rejected-thesis link to topics also already starts with **Back to topics**.
No other second-level back action was found with a label that omits “Back to”.

**Fix.** Add localized keys such as `tfe.thesis.backMyThesis`,
`tfe.thesis.backMyTheses`, and `tfe.thesis.backOverview`, and use them in
`backTarget`. Update the thesis-detail tests for both languages and add a
general rule to the frontend style guide: second-level back actions begin with
“Back to” / “Tornar a”.

## Implementation order

1. Item 1 is dismissed by the owner; no reproduction is required.
2. Ship the overview interaction and layout items together: 2, 3 and 4.
3. Update the back labels in item 5 and the thesis-detail tests.
4. Update the style guide and run frontend unit and visual checks.

## Resolution

| # | Commit | Result |
|---|---|---|
| 1 | — | Dismissed by the owner; cross-referenced to [bugs-005](bugs-005.md) item 5 |
| 2 | `86e5cbf` | Topic title is plain text; an eye icon opens the offer detail in a right-side drawer; mobile topic columns fit the icon |
| 3 | `86e5cbf` | `CountChip` counts on both tabs; the theses query loads on page entry and uses API totals |
| 4 | `86e5cbf` | The overview tab row no longer renders the full-width divider |
| 5 | `86e5cbf` | Thesis back labels now begin with “Back to”; the style guide records the rule |

**Verification:** `make check` passed with 157 backend tests, 1 skipped
PostgreSQL test, and 236 frontend tests. `make visual` passed 18 checks with 2
project-specific skips.

## Follow-ups

- Item 1 remains dismissed; reopen only if the owner provides a reproducible
  payload.
- Apply the “Back to …” label rule to any new second-level pages.
