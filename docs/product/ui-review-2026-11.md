# UI review, November 2026

<div class="revision-legend">

<mark class="revision">Revision 20:</mark> consolidated Security and Password into one Account rail entry and made `/account` canonical. <mark class="revision">Revision 19:</mark> evaluated vendor chunking under HTTP/2 and recommended the React/router/query split. <mark class="revision">Revision 18:</mark> enabled HTTP/2 on the TLS listener. <mark class="revision">Revision 17:</mark> added immutable caching for hashed assets and a no-cache shell. <mark class="revision">Revision 16:</mark> implemented the route-splitting phase of item 10. <mark class="revision">Revision 15:</mark> documented the bundle-splitting study for item 10. <mark class="revision">Revision 14:</mark> recorded Step 6 items 1–9, deferred the bundle split, and resolved the page-title size conflict. <mark class="revision">Revision 13:</mark> tightened the text rail, pinned its account separator and widened the compact rail. <mark class="revision">Revision 12:</mark> recorded Step 5 of §10: finding 13. <mark class="revision">Revision 11:</mark> recorded Step 4 of §10: findings 9 and 10. <mark class="revision">Revision 10:</mark> recorded Step 3 of §10: finding 11. <mark class="revision">Revision 9:</mark> recorded Step 2 of §10: findings 3 and 16. <mark class="revision">Revision 8:</mark> recorded Step 1 of §10: findings 14 and 12. <mark class="revision">Revision 7:</mark> added the plan for the remaining findings in §10 and corrected the outbox wording in finding 15. No finding status changed. <mark class="revision">Revision 6:</mark> recorded the resolution of findings 8 and 15: a type-size pass and a copy pass. <mark class="revision">Revision 5:</mark> recorded finding 7: the slim rail is reserved for pure students, staff keep the full rail, and My thesis has its own icon. <mark class="revision">Revision 4:</mark> recorded the resolution of findings 5 and 6: colour-token aliases, and page titles that follow the rail with a changing document title. <mark class="revision">Revision 3:</mark> recorded finding 4: focus management for every drawer and the mobile menu, and one focus ring. <mark class="revision">Revision 2:</mark> added the resolution record in §9 for the two commits that resolved findings 1 and 2. The rest of the document records the original review of 2026-11-10 against the [frontend style guide](../guides/frontend-style-guide.md). It lists findings by priority with their evidence; the status table says which ones have been addressed.

</div>

**Status:** <mark class="revision">Review findings · findings 1–16 implemented; finding 17 partially implemented, with vendor chunk groups pending</mark>
**Scope:** Every authenticated and public screen, at 1440, 768, and 390 px
**Related:** `docs/guides/frontend-style-guide.md`, `frontend/src/components/Layout.tsx`, `frontend/src/styles.css`, `frontend/src/pages/`

## 1. Method

- The current working tree was built into a temporary directory and served against an isolated SQLite database. The database held the human-verification fixture plus workflow data: published, draft, and confidentiality-review topics; pending, closed, and withdrawn requests; one draft thesis; and one thesis pending inscription.
- Every role was captured in headless Chromium at 1440, 768, and 390 px: student, teacher, co-advising teacher, vice-dean, clerk, clerk administrator, and superuser.
- Keyboard focus was tested with real Tab, Enter, and Escape key events. Colours, sizes, and overflow were read from computed styles in the browser. Contrast was calculated with the WCAG formula.
- The shared `tfemngr-hv` stack and the repository were not touched during the review.

## 2. Status

| # | Finding | Priority | Status |
|---|---|---|---|
| 1 | Students with an active request lose the application shell | High | Implemented |
| 2 | Irreversible actions run on one click | High | Implemented |
| 3 | My topics breaks the mobile and tablet layout | High | Implemented |
| 4 | Drawers, the mobile menu, and focus rings fail keyboard users | High | Implemented |
| 5 | Undefined colour tokens | Medium | Implemented |
| 6 | Page titles disagree with the rail | Medium | Implemented |
| 7 | Teachers get the slim student rail | Medium | Implemented |
| 8 | Text below the guide minimums | Medium | Implemented |
| 9 | Row-action emphasis contradicts the guide | Medium | Implemented |
| 10 | Disabled controls instead of a state and a reason | Medium | Implemented |
| 11 | Thesis stamps and supervisor numbering | Medium | Implemented |
| 12 | `panel-note` used on paragraphs | Medium | Implemented |
| 13 | Navigation gaps | Medium | Implemented |
| 14 | Success messages are not announced | Medium | Implemented |
| 15 | Developer and demo copy in the UI | Medium | Implemented |
| 16 | Mobile record cards are mechanical | Medium | Implemented |
| 17 | Polish items | Low | Partially implemented |

## 3. High priority

### 3.1 Students with an active request lose the application shell (finding 1)

A student with a pending or accepted request was shown a bare card, with no rail, top bar, or skip link, on every route outside a short allow-list. This included the student's own **Security / Seguretat** rail entry (`/account/mfa`), `/account/password`, and any unknown address.

The card read "Your thesis workspace is loading. Open it again from the menu…", but no menu was on screen. The guard came from the first My thesis workspace and had been narrowed since. By the time of the review it caught only account pages, unknown addresses, and routes that `RequireRoles` already refuses.

`/my-thesis` had a second branch in `Layout` that also bypassed the shell and the route's own `RequireRoles` guard. That route already renders `MyThesisRedirect` as its element.

**Resolution:**
- Both branches were removed from `Layout.tsx`, so every authenticated route renders inside the shell.
- The orphaned `tfe.myThesis.unavailable` copy was removed from both locales.
- Two regression tests in `frontend/src/pages/tfe/MyThesis.test.tsx` cover account security and an unknown address for a student with a thesis. Each waits for the My thesis rail entry, so the active-thesis state is in force before the assertions run.

### 3.2 Irreversible actions run on one click (finding 2)

None of these actions asks for confirmation:

| Action | Where | Consequence |
|---|---|---|
| Student rejects the draft thesis | `ThesisPage.tsx:344`, `MyThesisWorkspacePage.tsx:492` | Deletes the draft; the topic can never be requested again |
| Teacher rejects a request | `RequestsPage.tsx:296` | Final decision, notified to the student |
| Student withdraws a request | `RequestsPage.tsx:307` | The topic shows "Already requested" afterwards |
| Return a published topic to draft | `TopicsPage.tsx:790` | Unpublishes the offer |
| Disable reference data | `CrudPanel.tsx:370` | Disabling a degree cancels its pending requests and non-inscribed theses (`architecture.md:667`) |
| Student requests a topic | `TopicsPage.tsx:1049` | Hides the catalogue; the page redirects at `:981`, so the success notice is never seen |

The Directory already follows the guide: destructive actions sit in the row menu and open a confirmation dialog (`DirectoryPage.tsx:1863`). The same pattern should be reused.

**Resolution:**
- A shared `ConfirmDialog` component (`frontend/src/components/ConfirmDialog.tsx`) replaces the Directory's inline dialog.
  - It is an `alertdialog` named by its question and described by its consequences.
  - Focus starts on Cancel, stays inside the dialog, and returns to the trigger.
  - Escape, the scrim, and Cancel dismiss it unless the action is running.
  - Escape stops at the dialog, so an underlying drawer stays open.
- Every action in the table above now asks first. Each description states the real consequences, taken from the service code.
- **Return to draft** adds a sentence when an approved confidentiality would be withdrawn.
- **Disabling a degree** spells out the cascade. A single degree also mentions the double degrees that include it.
- **Edit form:** saving a reference record whose Status changes from Active to Disabled asks with the same dialog, because the Status field reaches the same consequences as the row action.
- **Directory:** the review found three more account actions that ran on one click.
  - **Reset MFA** and **Temporary password** revoke the person's sessions and now ask first.
  - **Disable sign-in** moved onto the shared component.
  - The MFA-requirement switch is reversible and still runs directly.
- **Request topic:** the confirmation now reaches the student. The catalogue hands it to **My requests** when it redirects, and the requests page clears it from the history state so a reload does not repeat it.
- The rule is recorded in the style guide under *Confirmation dialogs*.
- **Tests:**
  - The existing flows now confirm, and assert that nothing is sent before confirming.
  - New tests cover cancel and Escape, the request handover, the inbox rejection, return to draft, both disable paths, and the component's own focus and dismissal behaviour.
- **Open question:** accepting a request closes every competing request for the topic. It is not destructive for the accepting teacher and still runs directly.
- Finding 9 is unchanged: the triggers keep their current placement and emphasis.

### 3.3 My topics breaks the mobile and tablet layout (finding 3)

- **At 390 px:**
  - The draft row's three actions do not wrap (`.row-actions` has no `flex-wrap`), so the page becomes 445 px wide.
  - The wider layout viewport makes the fixed **Create offer** drawer 445 px wide too, which puts its close button and submit button off-screen.
  - The nowrap badge "Pending at the Registrar's Office" overflows by 6 px on `/overview` and `/registrar`.
- **At 768 px:** tables scroll horizontally inside the panel, and the whole Actions column of My topics is out of view. Touch devices give no scrollbar affordance.
- My theses, the overview, and the Registrar's Office list also scroll at 768 px.

**Resolution:**
- Row actions wrap, so the draft row no longer widens the page at 390 px; the drawer is capped at `100vw`.
- The dense TFE lists use a responsive table mode that becomes record cards at 980 px: My topics (both tabs), the student catalogue, My theses, the request inbox, the TFE overview, the Registrar's Office, and the confidentiality queue.
- Cards lead with the identifier, hide an empty action cell, drop the spanning label that caused dead space, and let long status badges wrap.
- The thesis process becomes a vertical stepper at 760 px, so all six stages stay visible.
- The compiled card and process markup was checked in headless Chromium at 390 and 768 px; CSS regression tests cover the card breakpoint, the action-cell rule, and the vertical process.

### 3.4 Drawers, the mobile menu, and focus rings fail keyboard users (finding 4)

- **Drawers and the mobile menu:**
  - Opening one does not move focus into it, does not contain focus, and does not return focus to the trigger. The next Tab goes to the page behind the scrim.
  - `useDrawerDismiss` handles only Escape.
  - The mobile menu does not close on Escape.
  - The full-screen scrim is a tab stop labelled **Cancel**.
- **Focus rings:** the guide asks for a 3 px clay ring with a 3 px offset. The CSS has three different treatments:

  | Element | Ring | Contrast |
  |---|---|---|
  | Buttons and selects | 3 px `#F59E0B` (`styles.css:9-16`), which is not a token | 1.85:1 on paper |
  | Links | 2 px accent (`styles.css:373`) | 2.21:1 on the dark rail, almost invisible |
  | Inputs | 3 px accent at 15% alpha (`styles.css:715`) | Barely visible |

  The guide's clay ring would give 5.05:1 on paper.

**Resolution:**
- A shared `useDialogFocus` hook replaces `useDrawerDismiss`. It moves focus into the layer, wraps Tab and Shift+Tab, closes on Escape without closing an underlying layer, and returns focus to the trigger.
- It is applied to every drawer: topic form, confidentiality, abstract, registrar completion, Directory create and edit, and reference-record edit. The one-time temporary-password dialog uses it as well. The mobile menu uses the same hook, with the close button as its first stop.
- Drawer scrims and the mobile overlay are no longer buttons; they are non-focusable elements. Escape and Cancel remain the keyboard dismissal paths.
- One focus ring replaces three treatments. `--focus-ring` is `--clay` on paper and `--paper` on the dark rail, always 3 px with a 3 px offset. The orange ring, the 2 px link ring, and the 15 % input ring are gone. On paper, clay reaches 5.05:1; on the rail, paper reaches 13.64:1.
- Tests: a hook harness covers focus entry, both Tab directions, Escape, and focus return; the shell test covers opening the mobile menu and closing it with Escape; a stylesheet assertion keeps the single-ring rule and the dark-surface variant.

## 4. Medium priority

### 4.1 Undefined colour tokens (finding 5)

The CSS referenced `--amber`, `--amber-soft`, `--ok-soft`, `--accent-dark`, and `--danger-soft`, which are the names used in the guide. The stylesheet defined `--pending`, `--pending-bg`, `--ok-bg`, `--accent-strong`, and `--error-bg` instead, so those declarations were dropped as invalid and the affected elements fell back: the pending home card had an ink left edge instead of amber, and its icon disc was transparent (`styles.css:1265-1269`). The same applied to the success home cards, the security-shell sign-out hover (`:1115`), and the locale-error dismiss hover (`:695`).

**Resolution:** the guide names are now aliases of the existing scale (`--amber: var(--pending)`, `--amber-soft: var(--pending-bg)`, `--ok-soft: var(--ok-bg)`, `--danger-soft: var(--error-bg)`, `--accent-dark: var(--accent-strong)`). There is one palette with two spellings rather than a second set. The compiled stylesheet keeps the `var(--amber)` references and resolves them through the alias, so the pending card and the hovers render as the guide describes.

### 4.2 Page titles disagree with the rail (finding 6)

The top-bar `h1` comes from a path-only map (`Layout.tsx:22`). As a result:

| Page | Top bar shows | Expected |
|---|---|---|
| Student catalogue | **My topics** | Rail: *Topics catalogue*; panel: *Published topics* |
| Student requests | **Request inbox** | Rail: *My requests* |
| Thesis workspace | *Thesis / Treball* | Content heading: *My thesis* |
| Unknown address | *Home* | *Page not found*, which also renders as a second `h1` |
| Account security | *Account security* | Rail: *Security* |

- Most operational pages repeat the title as a kicker, an `h2`, and a lede, which §8 of the guide asks to avoid.
- `document.title` never changes from `OficinaTFE · UPC Manresa` (WCAG 2.4.2).

**Resolution:**
- `Layout` resolves the page title from the rail label, with role-aware destinations: **Topics catalogue** or **My topics** on `/topics`, **Request inbox** or **My requests** on `/requests`, **My thesis** on the thesis workspace, **Security** on account security, and **Page not found** on an unknown address.
- `document.title` follows the same title with the application name, and updates on locale change.
- Repeated page titles left the panel headings: **My topics**, **Topics catalogue**, **Request inbox**, **My requests**, **TFE overview**, and **My thesis**. Kickers that repeated the title changed to **Supervision** for My theses and **Academic administration** for the Registrar's Office. The thesis list heading now reads **Theses by next action**, matching its grouping.
- The not-found page uses an `h2` inside the authenticated shell, where the top bar already carries the `h1`; it keeps its `h1` in the public shell.
- Tests cover five role/path title pairs, the unknown address, and the document title on the student workspace and account security.

### 4.3 Teachers get the slim student rail (finding 7)

- `compact` is `!foundationReader`, so teachers and vice-deans get the 76 px rail that the guide reserves for students.
- Four or five entries share the same book icon (`Layout.tsx:228-271`).
- Labels are 9.3 px and wrap to three lines. `overflow-wrap: anywhere` breaks *Confidencialitat* mid-word.

**Resolution:**
- The slim rail now applies only to a student without a staff role. Teachers, vice-deans, clerks and administrators keep the 218 px rail, with group labels and the normal label size.
- The compact My thesis entry uses its own document icon, so it no longer shares the catalogue's book.
- Compact labels wrap at word boundaries instead of breaking a word.
- The style guide's student section now lists the actual entries and no longer claims three.
- Tests cover the full rail for a teacher and a vice-dean and the slim rail for a student. The remaining compact label size is finding 8.

### 4.4 Text below the guide minimums (finding 8)

| Element | Size |
|---|---|
| Rail labels | 9.3 px |
| Home section labels | 9.8 px |
| Home task kicker | 9.1 px |
| Home summary labels and scope chip | 8.6 px |
| Field help and footer | 10.9 px |
| Row-menu note | 10.4 px |

Inputs are 13 px, so iOS Safari zooms in when a field takes focus. The guide sets 11–12 px for metadata and no continuous text below 12 px.

**Resolution:**
- Every interface text size below 11 px was raised. Compact rail and group labels, home labels, kickers, chips, summaries and counts now use 11 px; field help, footer, row-menu notes, error details, breadcrumbs, panel footnotes and muted text use 12 px.
- Compact rail labels use a 1.15 line height so two lines fit the 76 px rail without crowding.
- Mobile form controls use 16 px, so iOS Safari no longer zooms when a field takes focus.
- A stylesheet test fails if a `font-size` below 11 px is introduced or the mobile 16 px rule disappears.

### 4.5 Row-action emphasis contradicts the guide (finding 9)

- Row actions use the filled blue style: Publish, Accept, Complete task, Request topic.
- Destructive row actions are inline danger buttons: Return to draft, Reject, Disable.
- The guide reserves blue fill for the page-level primary action and puts destructive actions in the overflow menu.

**Resolution:**
- Adopted the Directory pattern through a shared `RowMenu`. Non-destructive row actions use the secondary style in My topics (both tabs), the request inbox, the student catalogue, the Registrar's Office, and the confidentiality queue. Publish, Accept, Complete task, Request topic and Review are no longer filled.
- Return to draft, Reject and Withdraw request now sit in the row overflow menu and keep their shared confirmation dialogs.
- New topic and the other page-level primary actions keep the filled blue treatment.
- A test asserts the quiet Publish action and the destructive action inside the row menu.

### 4.6 Disabled controls instead of a state and a reason (finding 10)

- **Already requested** is a disabled button at 2.4:1 contrast. It is also shown for withdrawn requests, without saying why the topic cannot be requested.
- The read-only Settings textareas look editable, keep live character counters, and show editing instructions.
- The create-topic submit button is disabled until a degree is chosen, with no reason given next to it.

**Resolution:**
- The student catalogue now shows a request state badge and a reason line in place of the disabled button: waiting, accepted, rejected, or a neutral **Withdrawn** with “You withdrew this request.” The backend still blocks a second request after withdrawal.
- Read-only Settings renders both signatures as text, without textareas, character counters, or editing instructions. The editable form remains superuser-only.
- Create topic keeps its submit button enabled. Submitting without a degree shows “Select at least one degree.” beside the degree field, and the message clears when a degree is selected.
- Tests cover the withdrawn catalogue state, the degree validation, and the read-only signature view.

### 4.7 Thesis stamps and supervisor numbering (finding 11)

- The teacher thesis detail (`ThesisPage.tsx:257-263`) and My theses show inscription as *Pending* before the student has accepted. The guide says such steps read *Not reached*.
- Supervisor numbering uses the index in the whole list (`ThesisPage.tsx:408-410`), which produces "Co-advisor 2, Co-advisor 3".

**Resolution:**
- A shared `ThesisStampList` now builds the stamps for both the teacher detail and the student detail: request, approval, student acceptance, inscription, and later phases. A step is *not reached* until its prerequisite exists; a Registrar rejection is shown even if a stale fixture lacks the earlier dates.
- A shared `orderedSupervisors` sorts supervisors by role and numbers repeats within the same role. Two co-advisors are **Co-advisor 1** and **Co-advisor 2**; the same numbering appears in the student detail and supervision card.
- Tests cover a teacher detail with two co-advisors, a draft awaiting the student, and the shared stamp order. Existing student-workspace tests continue to pass.

### 4.8 `panel-note` used on paragraphs (finding 12)

`panel-note` is a panel modifier. On a `<p>` it renders 16 px text on a beige band (`ThesisPage.tsx:329`, `SettingsPage.tsx:147, 212`).

**Resolution:** the four affected paragraphs use `panel-note-copy`, the muted paragraph style. `panel-note` now remains only as a panel modifier on the account-security aside. The rule is recorded in the style guide.

### 4.9 Navigation gaps (finding 13)

- `/overview` is authorized for clerks, superusers, and vice-deans, but only teachers have a rail link to it.
- For staff, **Security** sits under *Administration sections*.
- Panel headings carry buttons that repeat the rail: *Back to offers*, *My theses*, *My requests*.

**Resolution:**
- **TFE overview** now sits in a separate **Oversight / Supervisió** group for every role the route authorizes: teacher, vice-dean, clerk and superuser. It no longer appears inside **My TFE**.
- **Security** and **Password** form an **Account / Compte** navigation landmark above the user card. It stays visible when the main rail scrolls and is no longer part of *Administration sections*.
- Removed panel-heading actions that repeated the rail: **My requests** from the student catalogue, and **Back to topics** from the request inbox and the empty My theses heading. Contextual links remain for filtered or nested origins, such as the thesis back target and the topic-filter reset.
- A dual-role teacher/student sees one neutral **Topics / Ofertes** rail entry and page title. The **My topics** and **Catalogue** tabs choose the mode, instead of the entry claiming to be the catalogue while opening teacher offers.
- Tests cover the seven role rails, the separate Account landmark, the dual-role title and tabs, and the removed duplicate panel actions. The rail was checked at 1440 and 390 px.
- Follow-up after the review: text rail rows are 32 px high (44 px on touch) with tighter group spacing, so more destinations fit without scrolling. The account separator is layered above the scrolling list, and the nav no longer uses negative margins that let its content paint over the line.
- The compact rail grew from 76 px to 88 px, which fits the 11 px Catalan and English labels without the unwanted horizontal scrollbar. Horizontal overflow stays hidden as a guard.
- Follow-up: the separate Security and Password links were merged into one **Account** entry because the Security page already contains the password card. `/account` is now canonical; `/account/mfa` redirects there, and `/account/password` remains the password-change subroute. The wide account row uses the normal nav-link treatment without icon or arrow; the compact rail uses one normal icon-and-label entry. The identity block and Sign out remain separate, with a divider before the identity.

### 4.10 Success messages are not announced (finding 14)

`form-success` lacked `role="status"` in seven places in the TFE, outbox, and settings pages, so a screen reader heard nothing when a save or request succeeded. The foundation pages already had it.

**Resolution:** every `form-success` notice is now a `status` region. The request flow test asserts that the sent notice is exposed that way. The rule is recorded in the style guide.

### 4.11 Developer and demo copy in the UI (finding 15)

- The 404 page says "the current Phase 0 shell".
- Reference data shows "Demo seed data includes…" and "Phase 1 builds on… same transaction", and its panel kicker reads **Directory** (`crud.directoryKicker`).
- The outbox says "The API only writes an outbox event…".
- The login page shows the operator-only "First deployment?" note and the term *TOTP*.

**Resolution:**
- The 404 page says the address does not match a page and suggests checking the link or returning home.
- Reference data drops the kicker **Directory**, the demo-seed note, the phase language and the "same transaction" wording. The note now says the records are shared by every degree and TFE workflow; the defence call explains that room and slot booking happen outside the application.
- The outbox explains queueing in user terms; the test panel says the message is queued now and sent automatically. The "Email port" kicker is now **Test email**.
- The login page no longer shows the operator bootstrap hint. *TOTP* became an **authenticator app** in the sign-in copy.
- The account invitation copy says role changes are recorded in the audit log, without the transaction detail.
- Tests assert the new sign-in, 404, reference-data and outbox copy.

### 4.12 Mobile record cards are mechanical (finding 16)

- Below 760 px, every table becomes a label/value grid. The title is squeezed into the value column, and empty *Actions* rows remain.
- `grid-row: 1 / span 4` on the label adds dead space (`styles.css:980`).
- The guide asks for cards with the identifier, the status, and the two or three fields needed for the next action.
- The thesis process diagram scrolls horizontally on phones and hides stages four to six.

**Resolution:**
- Cards start with a full-width title, then the labelled fields. Empty action cells disappear, and the label no longer spans four rows.
- The thesis process is a vertical stepper on phones.
- The card still shows the row's fields; reducing redundant columns is part of finding 17.

## 5. Low priority (finding 17)

- **Status and badge tones:**
  - *Assigned* uses the pending tone (`StatusBadge.tsx:29`).
  - Counts and page sizes are styled as pending badges: "1–11 of 11", "25 per page", "12 total".
- **Greeting and public pages:**
  - The Catalan greeting is always *Bon dia*, while English says *Hello*.
  - The public header keeps the locale switcher and sign-in on the left at desktop widths; `margin-left: auto` exists only inside media queries.
  - The login page has two sign-in buttons.
- **Mobile menu labels:** the button is named *Principal* and is 40 px, below the 44 px target. The close controls are named *Cancel*.
- **Columns that add nothing:**
  - The request inbox's thesis column always reads "No thesis yet", because only pending requests reach the inbox.
  - Closed requests also say "No thesis yet".
  - The Registrar's Office list has two columns that both say pending.
- **My theses:** each group renders its own table, so columns do not align. The heading says "most recently updated" although the rows are grouped by who acts next.
- **Directory:** rows are not sorted. The row menu opens in the flow of the row and moves its own trigger.
- **Time zone:** the school time zone is `Europe/Andorra` (`format.ts:3`, and again hard-coded in `MyThesisWorkspacePage.tsx:320`). `Europe/Madrid` is correct for Manresa; the offsets are the same today.
- **Error alert:** `ProblemAlert` always shows the problem code and trace ID, even for an ordinary wrong password.
- **Teacher/student tabs:** the `workspace-switcher` class has no CSS, and the tabs lack `aria-controls` and arrow-key handling.
- **Bundle size:** the main bundle is 846 kB, with no route-level code splitting.

**Resolution (items 1–9):**
- **Badges and tones:** **Assigned** is neutral, and counts, page ranges and page sizes use neutral chips in the Directory, outbox and reference data.
- **Greeting and public pages:** the Catalan greeting follows the school hour (Bon dia, Bona tarda, Bon vespre); English stays neutral. The public account actions are pushed to the far side at every width, and the duplicate sign-in link is gone from the login route.
- **Mobile menu:** the trigger reads **Menu / Menú** and measures 44 px; the close control reads **Close menu / Tanca el menú**.
- **Empty columns:** the pending teacher inbox no longer carries a Thesis column. A closed request without a thesis reads **Closed — no thesis**, and the Registrar columns are labelled **Task status** and **Thesis status**.
- **My theses:** one table holds all groups, with group-header rows and aligned columns.
- **Directory:** rows sort by the displayed name, and the row menu overlays the table without moving its trigger.
- **Time zone:** the shared school time zone is `Europe/Madrid`; the hard-coded duplicate is gone.
- **ProblemAlert:** the stable code and trace ID sit inside a collapsed **Technical details for support** disclosure; raw detail remains optional.
- **Workspace switcher:** the dual-role switcher is a real tablist with `aria-controls`, a roving tab stop, Left/Right wrapping, Home/End, focus movement, and a quiet selected style.
- **Bundle size:** route splitting, immutable asset caching and HTTP/2 are implemented as recorded in [bundle-performance-2026-11.md](bundle-performance-2026-11.md); the initial JavaScript falls from 236.3 kB to 159.9 kB gzip. Vendor chunking is evaluated: the React/router/query split is recommended but not implemented. Caddy parity remains deferred.

## 6. What already works

- Tokens, typography, and the table density roles are applied consistently on most screens.
- The Directory's overflow menu and confirmation dialog are the model for destructive actions.
- `ProblemAlert` keeps server detail out of the primary message.
- The Catalan and English resources are complete; the type system enforces parity between them.
- The signed-in user's own email is suppressed in contact columns, as the guide requires.
- The `lang` attribute follows the selected locale.

## 7. Style guide conflicts — resolved

- §5 set the page title at 30–46 px. §8 makes the top-bar `h1` the single page title, and that title is rendered at about 17 px.
- **Resolution:** §5 now defines the top-bar shell title at 17–20 px, sans and one line, as the single `h1`. The 30–46 px desktop and 26–30 px mobile serif sizes are reserved for in-page display headings such as a public landing or empty state.

## 8. Suggested order

1. Findings 1 (done) and 3: shell and mobile layout.
2. Finding 2 (done): confirmations, through the shared `ConfirmDialog`.
3. Finding 4 (done): drawer and menu focus management, and one focus ring.
4. Findings 5 and 6 (done): token names and page titles.
5. Finding 7 (done): the teacher rail.
6. Findings 8 and 15 (done): a type-size pass and a copy pass.

<div class="revision">

## 9. Resolution record

The commits that resolved the review findings also own this document.

| Commit | Date | Findings | Delivered |
|---|---|---|---|
| `00b5ef5` · **Keep the app shell for students with an active request** | 2026-11-10 | 1 | Removed both `Layout` branches that replaced the shell with a bare card; deleted the orphaned `tfe.myThesis.unavailable` copy from both locales; added the two regression tests for account security and an unknown address; created this review. |
| `c89f2a6` · **Ask before irreversible actions** | 2026-11-10 | 2 | Added the shared `ConfirmDialog`; confirmed the six actions in §3.2 and the three additional Directory account actions; handed the request confirmation to **My requests**; recorded the dialog rule in the style guide; added the flow and component tests. |
| `fc43052` · **Keep keyboard focus inside drawers and the mobile menu** | 2026-11-10 | 4 | Added the shared `useDialogFocus`; applied it to every drawer, the one-time password dialog, and the mobile menu; took scrims and the overlay out of the tab order; replaced three focus-ring treatments with one; added the hook, shell, and stylesheet tests. |
| `f28ecab` · **Align page titles with the rail and restore the guide colour names** | 2026-11-10 | 5, 6 | Aliased the guide colour tokens to the existing palette; resolved the page title from the rail label, including role-aware destinations; mirrored it in `document.title`; removed repeated panel headings; used an `h2` for the not-found page inside the shell; extended the title tests. |
| `2f112f0` · **Reserve the slim rail for students** | 2026-11-10 | 7 | Kept the 218 px rail for teachers, vice-deans, clerks and administrators; restricted the compact rail to students without a staff role; gave My thesis its own icon; wrapped compact labels at word boundaries; updated the student rail section of the guide. |
| `17434a0` · **Raise the interface type floor and remove developer copy** | 2026-11-10 | 8, 15 | Raised every interface text size below 11 px, kept continuous copy at 12 px and mobile controls at 16 px; replaced phase, demo, transaction and outbox-internals copy; removed the operator bootstrap hint and TOTP from the sign-in page; added copy and type-size tests. |
| `558ecb1` · **Announce success notices and fix paragraph semantics** | 2026-11-10 | 12, 14 | Exposed every `form-success` notice as a status region; moved the four explanatory paragraphs from `panel-note` to `panel-note-copy`; asserted the sent-request notice through its role; recorded the feedback rules in the style guide. |
| `32a71a5` · **Make the dense TFE lists usable on phones and tablets** | 2026-11-10 | 3, 16 | Wrapped row actions and capped the drawer; switched dense TFE tables to record cards at 980 px; led cards with the identifier, hid empty action cells and removed the spanning label; stacked the thesis process vertically on phones; added responsive-layout tests. |
| `b4404b9` · **Keep thesis stamps in order and number supervisors by role** | 2026-11-10 | 11 | Extracted a shared `ThesisStampList`; showed later stamps as not reached until their prerequisite exists; kept a Registrar rejection visible; numbered repeated supervisor roles within their role; added the two-co-advisor test. |
| `abd095c` · **Give row actions one emphasis and explain unavailable actions** | 2026-11-10 | 9, 10 | Added a shared `RowMenu`; made non-destructive row actions secondary and moved destructive ones into the overflow menu; replaced the disabled request action with a state badge and reason; rendered read-only signatures as text; validated the missing degree in place; added action-model, withdrawal, validation and read-only tests. |
| `39d0bc1` · **Group oversight and account navigation in the rail** | 2026-11-11 | 13 | Moved TFE overview into Oversight for every authorized role; moved Security and Password into an Account landmark above the user card; removed panel actions that repeated the rail; introduced the neutral dual-role Topics entry; added role-rail, dual-role and duplicate-action tests. |
| `ff06421` · **Tighten the rail and stop compact overflow** | 2026-11-11 | 13 follow-up | Reduced text-rail row height and group spacing; pinned the account separator above scrolled content; widened the compact rail to 88 px and hid horizontal overflow; added a navigation geometry test. |
| `ebceb95` · **Use neutral tones for assigned states and counts** | 2026-11-11 | 17.1 | Treated **Assigned** as neutral; rendered page ranges and page sizes as neutral chips; added a `StatusBadge` tone test. |
| `0a9909f` · **Greet by school time and tidy the public header** | 2026-11-11 | 17.2 | Added Catalan morning, afternoon and evening greetings; kept English neutral; pushed public account actions to the far side; removed the duplicate login-route sign-in link; added greeting, header and login tests. |
| `4964692` · **Name the mobile menu and raise its trigger** | 2026-11-11 | 17.3 | Renamed the trigger to **Menu / Menú** and the close control to **Close menu / Tanca el menú**; raised the trigger to 44 px; updated the focus test. |
| `23f593e` · **Remove empty request columns and clarify task state** | 2026-11-11 | 17.4 | Removed the Thesis column from the pending teacher inbox; rendered a closed request without a thesis as **Closed — no thesis**; labelled Registrar columns **Task status** and **Thesis status**. |
| `09fd1fd` · **Align My theses in one grouped table** | 2026-11-11 | 17.5 | Merged the next-action groups into one table with group-header rows; kept columns aligned; added a two-group test. |
| `7b672e0` · **Sort the Directory and overlay its row menu** | 2026-11-11 | 17.6 | Sorted rows by the displayed name; overlaid the row menu without moving its trigger; added order and overlay tests. |
| `5d6675b` · **Use the Manresa time zone everywhere** | 2026-11-11 | 17.7 | Changed the shared time zone to `Europe/Madrid`; removed the hard-coded duplicate; covered winter and summer offsets. |
| `7261d8a` · **Put problem diagnostics behind a disclosure** | 2026-11-11 | 17.8 | Collapsed the stable code and trace ID into **Technical details for support**; kept raw detail optional; updated the component test and diagnostics policy. |
| `2401e75` · **Give the workspace switcher real tab semantics** | 2026-11-11 | 17.9 | Connected both tabs to one panel; added roving tab stop, arrow/Home/End keys and focus movement; styled the selected tab quietly; extended the dual-role test. |
| `59b0491` · **Separate shell and display heading sizes** | 2026-11-11 | §7 | Defined the 17–20 px shell `h1` separately from the 30–46 px desktop and 26–30 px mobile display headings, closing the style-guide conflict. |
| `49895bd` · **Document the route-splitting decision** | 2026-11-11 | 17.10 study | Recorded the baseline bundle, the prototype, the eager/lazy boundary, the expected savings and the deferred vendor and caching work. |
| `aac5601` · **Lazy-load operational routes** | 2026-11-11 | 17.10 phase 1 | Kept the shell, Home, Login, 404 and route error eager; split twenty pages into lazy chunks; added the layout loading status; reduced initial JavaScript from 236.3 to 159.9 kB gzip; updated the two async tests and the performance document. |
| `39bbf7f` · **Cache immutable assets and keep the shell fresh** | 2026-11-11 | 17.10 phase 2 | Added the shared security-header snippet; gave hashed assets a one-year immutable cache, kept the shell and logo no-cache, added `gzip_vary`, returned 404 for missing assets, and extended the security and delivery smoke checks. |
| `3778fbe` · **Enable HTTP/2 on the TLS listener** | 2026-11-11 | 17.10 transport | Added `http2 on` to the TLS server; asserted the directive in the security test; added an ALPN negotiation check to the delivery smoke; recorded HTTP/1.1 fallback and the cleartext listener boundary. |
| `28fec15` · **Make Account the canonical account destination** | 2026-11-11 | 13 follow-up | Renamed Security to Account; removed the Password rail entry; made `/account` canonical with an `/account/mfa` redirect; kept the account summary and security cards; used a normal wide link and one compact Account entry. |

**Verification:** a clean `make check` on `c89f2a6` passes with 139 backend tests and 123 frontend tests across 13 files. The focus commit passes with 139/126 across 14 files. The title commit passes with 139/132 across 14 files. The rail commit passes with 139/133 across 14 files. The type and copy commit passes with 139/135 across 14 files. The notice commit passes with 139/135 across 14 files. The responsive commit passes with 139/138 across 15 files. The stamp commit passes with 139/139 across 15 files. The action commit passes with 139/142 across 15 files. The navigation commit passes with 139/153 across 15 files. The rail-fix commit passes with 139/156 across 16 files. The Step 6 item commits pass with 139/167 across 21 files. The lazy-route commit passes with 139/167 across 21 files and produces a 545.7 kB raw / 159.9 kB gzip initial JavaScript graph, down from 236.3 kB gzip and without the 500 kB chunk warning. The cache commit passes with 139/167 across 21 files; its nginx response was checked against the built image, including the shell, a hashed asset, a missing asset and the preserved security headers. The HTTP/2 commit passes with 139/167 and negotiates `h2` through ALPN while keeping HTTP/1.1 fallback. The Account consolidation passes with 139/169 across 21 files, including the redirect from `/account/mfa`. A follow-up test-timeout commit, `2d7e065`, keeps lazy-route tests stable under full-suite load. None of the runs shows lint, type, or OpenAPI drift. The review itself was made against a separate `tfemngr-hv` stack. The frontend commits change no backend code, database schema, or API contract. Vendor chunk groups and Caddy parity remain deferred.

</div>

<div class="revision">

## 10. Plan for the remaining findings

**Scope:** findings 3, 9, 10, 11, 12, 13, 14, 16, and 17, plus the page-title size conflict in §7.
This is a plan; no status in §2 changes. The findings are grouped so each step can be committed and verified on its own.

### 10.1 Sequence

| Step | Findings | Reason | Size |
|---|---|---|---|
| 1 | 14 + 12 (done) | Quick, low-risk fixes that need no design decision | Small |
| 2 | 3 + 16 (done) | The only High finding left; both are the same responsive-table problem | Large |
| 3 | 11 (done) | Correctness of the thesis stage order and supervisor numbering | Small–medium |
| 4 | 10 + 9 (done) | Both change how actions are presented; settle one action model first | Medium |
| 5 | 13 (done) | Rail and panel-button consistency; needs role decisions | Medium |
| 6 | 17 (items 1–9 done; item 10 route split, caching and HTTP/2 done; vendor split evaluated, pending) | Independent polish items, split into small commits | Large, splittable |

### 10.2 Step 1 — Announcements and paragraph semantics (14, 12) — done

**Finding 14**
- Add `role="status"` to the seven remaining `form-success` notices: outbox, topic pages, request inbox, thesis detail, and both settings panels.
- Add a test that a save or request flow exposes the notice as a status region.

**Finding 12**
- Replace `panel-note` on `<p>` elements with `panel-note-copy` or plain text in the thesis detail and the read-only settings messages.
- Keep `panel-note` only as a panel modifier, or remove it if unused.
- Check the rejected-thesis and read-only settings views at 390 and 1440 px.

### 10.3 Step 2 — Mobile and tablet layout (3, 16) — done

**Tables**
- Add `flex-wrap: wrap` to `.row-actions` and constrain the action group to the cell width. This also stops the page-wide overflow that widens the drawer.
- Add a shared responsive-table mode for the five TFE lists: My topics, My theses, Request inbox, TFE overview, and Registrar. Switch those tables to cards at **980 px**; keep Directory and reference data at the current breakpoint unless they need the same change.
- Card content: title, status, the two or three fields needed for the next action, then actions. Remove the `grid-row: 1 / span 4` label span, hide empty action cells, and stop squeezing the title into the value column.
- Shorten or wrap long badges such as “Pending at the Registrar’s Office”.

**Process**
- At 760 px, replace the horizontal process track with a vertical stepper so all six stages stay visible.

**Drawer**
- Keep the drawer within the viewport with `max-width: 100vw` as a guard.

**Verification**
- Inspect 390, 768, and 980 px with the `tfemngr-hv` stack for each of the five tables.
- Add CSS/class regression tests for the responsive mode and a real overflow check in the headless browser.

### 10.4 Step 3 — Thesis stamps and supervisor numbering (11) — done

- Extract the stage ordering used by the student workspace into a shared helper:
  - approval waits only when it is not recorded;
  - student acceptance is *not reached* until approval;
  - inscription is *not reached* until both acceptances.
- Use the helper in the teacher thesis detail so it matches the student workspace.
- Number supervisors within their own role, so two co-advisors become “Co-advisor 1” and “Co-advisor 2”, not 2 and 3.
- Tests: draft without student acceptance shows *not reached* for later stages; two co-advisors are numbered correctly.

### 10.5 Step 4 — Action model (10, 9) — done

These need a decision before code.

**Finding 9**
- Adopt the Directory pattern: non-destructive row actions in a quiet or secondary style; destructive actions in a row overflow menu with the shared confirmation; blue fill only for the page-level primary action.
- Convert My topics, the request inbox, Registrar tasks, and the student catalogue.
- Keep New topic and the other page-level primary actions filled.

**Finding 10**
- Replace the disabled “Already requested” action with a state badge and a reason line.
- Decide whether a student may request again after withdrawing. If yes, show the request action with a withdrawal note; if no, state “You withdrew this request” as the reason. Confirm the backend allows a second request before enabling it.
- Read-only settings: render the signatures as text, without counters or editing instructions.
- Create-topic submit: either keep it enabled and validate with a visible “Select at least one degree” message, or disable it with that reason beside it. Prefer enable-and-validate.

### 10.6 Step 5 — Navigation gaps (13) — done

- Add `/overview` to every authorized role, not only teachers. Put it in a separate **School / Centre** or **Oversight** group so it does not mix with “My TFE”.
- Move **Security** out of the administration group and next to the account area.
- Remove panel-heading buttons that only repeat the rail: *Back to offers*, *My theses*, *My requests*. Keep a contextual back link only when the user arrived from a filtered or nested view, and label the destination.
- Revisit the dual-role `/topics` title and mode: one rail entry cannot mean both catalogue and teacher offers.
- Tests: clerk, vice-dean, teacher, and student rails; no duplicate panel action.

### 10.7 Step 6 — Polish (17), split into small commits — items 1–9, route split, caching and HTTP/2 done

1. **Badges and tones:** Assigned uses a neutral or positive tone, not pending; counts and page sizes use a neutral chip, not a pending badge.
2. **Greeting and public pages:** time-aware Catalan greeting (Bon dia / Bona tarda / Bon vespre) or neutral copy; fix the public header's space-between layout; remove the duplicate sign-in button on the login route.
3. **Mobile menu:** rename the trigger to **Menu / Menú**, raise it to 44 px, and name the close control **Close menu**.
4. **Empty columns:** remove the Thesis column from the teacher pending inbox; replace “No thesis yet” on closed requests with the closed state; remove or differentiate the Registrar list's duplicate pending column.
5. **My theses:** use one table with group-header rows instead of one table per group so columns align. The heading is already **Theses by next action**.
6. **Directory:** default row order, and position the row menu so it does not move its trigger.
7. **Time zone:** change `Europe/Andorra` to `Europe/Madrid` and remove the hard-coded duplicate in `MyThesisWorkspacePage.tsx`.
8. **ProblemAlert:** keep code and trace behind an opt-in disclosure, or show them only for server errors; an ordinary wrong password should not display diagnostics.
9. **Workspace switcher:** either remove it now that the rail separates destinations, or give it real tab semantics (`aria-controls`, arrow keys) and CSS.
10. **Bundle size:** route-level lazy loading and chunking. Keep this as a separate performance commit; measure before and after. The measurement, chosen design, implemented result and vendor-chunk evaluation are recorded in [bundle-performance-2026-11.md](bundle-performance-2026-11.md). Route splitting, immutable asset caching and HTTP/2 are done; the recommended vendor split still needs implementation, and Caddy parity remains deferred.

Recheck each sub-item first: the My theses heading is already fixed, and some badge and count styles may have changed during the type pass.

**Status:** items 1–9, route splitting, immutable asset caching and HTTP/2 are implemented. The React/router/query vendor split is evaluated and recommended; implementation and Caddy parity remain for a later performance change.

### 10.8 Documentation to settle

- **Page title size (resolved):** §5 now defines the 17–20 px shell `h1` separately from the 30–46 px in-page display headings.
- Mark each finding implemented with its resolution and add the commit to §9, as with the previous steps.

### 10.9 Verification per step

- `npm --prefix frontend run lint`, `typecheck`, targeted tests, then `make check`.
- Visual checks at 390, 768, and 980 px for steps 1, 2, 4, and 6.
- Keyboard and screen-reader checks for steps 1, 4, 5, and 6.
- One commit per step or per independent polish item; do not push unless asked.

</div>
