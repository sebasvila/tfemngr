<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 54 | 2026-12-25 | Replaced the member count in the Committee / Tribunal column with the short names of the other members (full names in tooltips), alongside Appointed and replacement context. | — |
| 53 | 2026-12-25 | Removed thesis/dossier access icons from Agenda rows so Agenda is a plain chronological schedule; restored the **Committee / Tribunal** column in the teacher Committee participation table (Appointed, member count, replacement context) while keeping the Issue column and row actions. | — |
| 52 | 2026-12-25 | Documented the dossier **Degree / Titulació** metadata fact as degree code, level and snapshotted thesis credits separated by centered dots (`GINF · Bachelor · 12 credits` / `GINF · Grau · 12 crèdits`). | — |
| 51 | 2026-12-24 | Documented the two-tab `/my-defence` page with **Agenda** first/default and **Committee participation** second, the direct left-rail **Agenda** entry without a rail count, Agenda row anatomy, links and back paths, the explicit **Past** badge and muted past treatment, the authenticated download action, and the still-hidden empty availability panel. | — |
| 50 | 2026-12-24 | Documented the normative iconography guide link and shared Lucide-backed `Icon` component rules; replaced inline SVGs and control/state text glyphs with the shared icon set, added the icon register, naming/tooltip standard, and guardrails. | — |
| 49 | 2026-12-24 | Added the shared selection-control policy: `SelectField` for short lists, `SearchableCombobox` with server search for large/people sets, and `SlotPickerField` for date-grouped scheduling slots; documented thresholds, bounded paging, selected-label preservation, and the migration of all 69 production selects. | — |
| 48 | 2026-12-24 | Renamed the **Academic facts** attempt-lifecycle fact to **Thesis status / Estat del treball**, keeping the operational **Submission / Lliurament** fact unchanged. | — |
| 47 | 2026-12-24 | Documented the overview theses table column rebalancing and safe header wrapping, and the `/my-defence` committee table review: icon-only Dossier action, normal-weight student names, truncated thesis titles with tooltips, removal of the redundant Committee column, replacement context in the Issue column, and Catalan **Informar incidència** copy. | — |
| 46 | 2026-12-24 | Documented the dossier **Manuscript and auxiliary material** and **Committee** panels, stacked version-history file entries, mobile panel-heading stacking with actions, the process-note footnote, and stage-state mobile workflow rails. | — |
| 45 | 2026-12-23 | Documented the six text-length categories, shared `TextAreaField`/limit/read-only primitives, live textarea counters, minimum-length validation, email/signature exceptions, and line-preserving read-only rendering; updated approval limits to paragraph 320/page 2,500 and linked amend-001. | — |
| 44 | 2026-12-22 | Documented quiet field-by-field required/optional markers, the login/authentication exception, conditional and grouped-choice rules, accessibility wiring, and copy cleanup across editable forms. | `1bf51db` |
| 43 | 2026-12-22 | Documented comma/dot decimal input acceptance, shared decimal normalization and localized read-only/prefill formatting, and inline capacity validation with conditional required handling. | `d864d04` |
| 42 | 2026-12-22 | Added the shared Panel anatomy and Panel title rule, documented exception panels E1–E6 (including Lead panel and Titleless wrapper panel), and recorded the item 16 panel migration. | `d246720` |
| 41 | 2026-12-22 | Documented the dossier page panel-heading structure, **Dossier metadata** panel title, SHA-256 removal from the primary view, and combined appointment status/confirmation presentation. | `af9f3f9` |
| 40 | 2026-12-22 | Documented **Academic facts** enrolment metadata (source, call, term/year, confirmation date) with late ordinary shown as ordinary, a separate **Call status** fact for exact attempt lifecycle, and the removal of attempt status from `ThesisEnrolmentRead`. | `0958dc5` |
| 39 | 2026-12-22 | Documented the overview Theses access-log row action and four-icon action widths, and moved operational submission status/version/locked facts into Academic facts without the separate submission status panel. | `6c9c02e` |
| 38 | 2026-12-22 | Documented the conditional direct dossier action on **TFE overview → Theses**, count-aware action-column widths for two or three icons, and the overview-origin dossier back label. | `60d35e1` |
| 37 | 2026-12-22 | Documented URL-backed `/overview` tab state (`?tab=theses`, default/unknown fallback to **Open topics**) and `from=overview&tab=theses` return context through thesis, exceptional-approval, access-log, and dossier links. | `2d318e1` |
| 36 | 2026-12-22 | Documented the `/committee-defence` top-panel label **Committee and defence** / **Tribunals i defenses**, distinct from the **Oversight / Supervisió** navigation group. | `43f38d7` |
| 35 | 2026-12-22 | Documented the per-call **Approval for defence** / **Aprovació per a la defensa** registration stamp, distinct from advisor/tutor acceptance, with approval timestamps and pending/not-reached states. | `0745cb2` |
| 34 | 2026-12-22 | Documented hiding the empty **Approved availability exclusions** panel on `/my-defence` while preserving visible load failures. | `a7f5060` |
| 33 | 2026-12-22 | Documented the approver review first-panel heading and single-context facts hierarchy, avoiding page-title/kicker repetition and duplicate version/status text. | `992f292` |
| 32 | 2026-12-22 | Documented shared approval declaration acknowledgements, inline action footers, enabled approval validation, and read-only frozen rubric rows on both approval pages. | `3baae6e` |
| 31 | 2026-12-22 | Documented immediate rubric score validation on change/blur, no premature required errors for empty fields, and decimal-friendly text inputs. | `2d127c8` |
| 30 | 2026-12-22 | Documented exceptional-approval summary display names and localized missing-approver fallback, paired deadline/state facts, and removal of Attempt wording. | — |
| 29 | 2026-12-21 | Documented shared facts typography and wrapping, inline deadline/state pairing, Call wording in submission summaries, and suppressing duplicate active-version text when version history renders. | — |
| 28 | 2026-12-21 | Documented quiet lowercase approval requirement tags and removal of redundant declaration outcome badges while preserving outcomes in API data and reusable-check lists. | — |
| 27 | 2026-12-21 | Documented automatic human-readable submission file titles (`display_filename`) across student/approver/exceptional/dossier/access-log surfaces and downloads; original client filenames remain provenance-only API/audit metadata. | — |
| 26 | 2026-12-21 | Documented the VICEDEAN exceptional-approval row action on TFE overview → Theses: conditional display from the API field, compact icon action beside thesis detail, and responsive column-width/visual verification. | — |
| 25 | 2026-12-21 | Added the approval-page form rules shared by the ordinary approver review and exceptional approval pages: shared field/panel primitives, 300/300/2,500 character limits, required/optional tags, explicit missing-check acknowledgements, inline rubric validation, and pre-wrap read-only notice treatment. | — |
| 24 | 2026-12-20 | Documented the role-aware home-page composition policy, context section and action/state surface distinction, committee participation visibility, and teacher pending-review rail counter. | — |
| 23 | 2026-12-19 | Unified the thesis process deadline wording on **submission deadline**. | — |
| 22 | 2026-12-16 | Documented compact multi-field form rows and warning status regions. | — |
| 21 | 2026-11-29 | Documented the read-only committee and defence overview, its filters, history drawer, mobile cards, and degree-scoped coordinator access. | — |
| 20 | 2026-11-29 | Documented the overview call/term cell, the call/term/year filter, the narrow-screen call/term line, and the compact overview filter widths. | — |
| 19 | 2026-11-28 | Replaced the thesis process lane diagram with the approved continuous fork: one common stem, a second-row additional branch on wide screens, a two-column phone fork, a panel-level additional-call chip, no in-diagram call labels, and numeric diagram dates. | — |
| 18 | 2026-11-28 | Documented per-call registration stamps, overview/My theses call labels, and the common-stem two-call process diagram with failed and not-approved stages. | — |
| 17 | 2026-11-28 | Linked the central Terminology register as the normative source for UI labels. | — |
| 16 | 2026-11-28 | Updated the teacher committee label to **Committee participation / Participació en tribunals** and the corresponding verb. | — |
| 15 | 2026-11-28 | Documented the title-counter placement rule, the shared `TitleWithCount` pattern, and the compact icon-rail exception. | — |
| 14 | 2026-11-28 | Updated the sans, serif, and mono stacks to prioritize free Noto faces on Linux/Samsung while retaining Apple/Windows faces; documented the ela-geminada measurements, the conditional Samsung limitation, and the deferred bundled-font option. | — |
| 13 | 2026-11-24 | Documented thesis-access icons in the vice issue and clerk replacement queues, and the clerk **Order replacement** picker that opens the exceptional drawer on the selected thesis. | — |
| 12 | 2026-11-24 | Documented the dedicated teacher **Issue** column, the issue-state and cutoff-closed cell contents, and the committee-replacement context on the committee cell. | — |
| 11 | 2026-11-24 | Documented the split vice issue queue and clerk replacement queue, their rail counters, and the committee-context status-tone override. | — |
| 10 | 2026-11-23 | Documented the My theses visible-state list, progress groups, parallel Committee and Defence columns, row thesis access, and defended retention. | — |
| 9 | 2026-11-23 | Documented the teacher **Committee service** rail entry and count, the row-level thesis-access icon, and the condensed committee issue action. | — |
| 8 | 2026-11-19 | Added the Catalan masculine-generic rule; documented specific validation feedback, compact facts, auto-fill checkbox grids, bordered slot choices, and form action rows. | — |
| 7 | — | Added the feedback rules for status regions and panel notes. | — |
| 6 | — | Added the confirmation-dialog rule and the shared `ConfirmDialog` component. | — |
| 5 | — | Added Catalan topic terminology, confidentiality and request-table rules, oversight privacy, thesis detail, and workspace proposals. | — |
| 4 | — | Added the home action landing proposal to the reference artifacts. | — |
| 3 | — | Added the permanent error-message policy and opt-in technical diagnostics. | — |
| 2 | — | Added the right-side drawer pattern, directory layout proposal, and the inapplicable-actions rule. | — |
| 1 | 2026-10-27 | New document. Frontend visual direction and shared primitives. | — |

# OficinaTFE frontend style guide

**Status:** Applied to the current frontend shell, tokens, login, responsive navigation, and shared table/form primitives. Page-specific refinements remain open.
**Reference artifact:** [Visual reference](../design/frontend-style-reference.html)
**Brand assets:** [UPC logo](../design/assets/upc-logo.svg)
**Applies to:** all future frontend screens, shared components, and visual tokens.
**Does not define:** page-by-page information architecture, domain copy, or API behavior. Those are reviewed per page.
**Terminology:** [Terminology register](terminology.md) defines the accepted English and Catalan labels.

## 1. Direction in one sentence

A quiet academic operations workspace: institutional, editorial, legible, and efficient, with the warmth of paper rather than the gloss of a generic SaaS admin panel.

## 2. Brand

- Public name: **OficinaTFE**.
- Subtitle: **UPC Manresa**.
- Use the official UPC “ball” logo supplied in `docs/design/assets/upc-logo.svg`; do not replace it with a monogram or recolor it.
- Keep the logo at a legible size: 28–40 px in the application chrome, with clear space around it.
- Always provide the alternative text `UPC`.
- The wordmark is the text `OficinaTFE`; it accompanies the logo on desktop and in the login view.
- Use the logo alone in compact rails where the wordmark would compete with navigation.

## 3. Design principles

1. **Hierarchy before decoration.** Page title, role context, and primary task come first. Cards and ornamental blocks never compete with the work.
2. **Useful density.** Academic administration benefits from compact, scannable data. Keep tables and forms readable; density is not permission for tiny text.
3. **Mobile is a first-class workspace.** Do not merely stack desktop columns. Navigation, tables, filters, forms, and login have dedicated mobile behaviour.
4. **Role-sensitive navigation.** Administration sees the full rail; students see a short, personal rail. Never expose administrative sections to students.
5. **Calm surfaces, clear states.** Warm paper, quiet lines, explicit status labels and visible focus. Colour supports meaning but is never the only signal.
6. **One design system.** Page-specific requests must reuse these tokens and primitives. Do not introduce one-off colours, type scales, or navigation patterns.

## 4. Colour tokens

The exact corporate blue is used for the institutional mark and decorative accents. For small text and primary actions use the darker derivative to preserve contrast.

| Token | Value | Use |
|---|---|---|
| `--ink` | `#13252C` | Primary text, dark rails, strong surfaces |
| `--ink-2` | `#213841` | Secondary dark surfaces |
| `--paper` | `#F2EEE4` | Main application background |
| `--paper-2` | `#E8E2D5` | Recessed or tonal areas |
| `--surface` | `#FFFDF8` | Cards, forms, tables |
| `--line` | `#D7D0C1` | Hairline borders and separators |
| `--muted` | `#647078` | Secondary text and metadata |
| `--corporate` | `#0077C8` | UPC mark reference and decorative accent |
| `--accent` | `#005A9C` | Accessible primary text links and actions |
| `--accent-dark` | `#00446F` | Hover/active primary action |
| `--accent-soft` | `#DCEEFC` | Institutional highlight and avatar backgrounds |
| `--clay` | `#A44A2A` | Editorial accent, current step, focus ring |
| `--clay-soft` | `#F4E3DA` | Warm highlight surface |
| `--ok` | `#2E6B4F` | Success text and indicators |
| `--ok-soft` | `#E1EFE7` | Success background |
| `--amber` | `#84621D` | Warning text and indicators |
| `--amber-soft` | `#F8EED8` | Warning background |
| `--danger` | `#8B2F3D` | Error and destructive text |
| `--danger-soft` | `#F8E3E6` | Error background |

Rules:

- Do not use `#0077C8` for small text or as a primary-button background without checking contrast.
- Use the blue family for institutional identity, primary actions, active navigation, and focus-adjacent accents.
- Use clay for the current process step and editorial emphasis; do not use it for destructive actions.
- Status always includes text, not only a coloured dot or badge.

## 5. Typography

- **Display serif:** headings, page titles, key dates, and prominent numbers. System stack:
  `"Iowan Old Style", "Source Serif 4", "Noto Serif", "Palatino Linotype", Palatino, "Book Antiqua", Georgia, "DejaVu Serif", "Liberation Serif", serif`.
- **UI sans:** body, controls, tables, labels:
  `-apple-system, BlinkMacSystemFont, "Noto Sans", "Inter", "Segoe UI", system-ui, "Roboto", "DejaVu Sans", "Liberation Sans", Arial, sans-serif`.
- **Mono:** identifiers, schema revisions, tokens, and code:
  `"SFMono-Regular", "Noto Sans Mono", Consolas, "Cascadia Mono", "Roboto Mono", "DejaVu Sans Mono", "Liberation Mono", Menlo, monospace`.
- The free Noto faces sit before Palatino, Georgia, and Roboto because Linux fontconfig may resolve those names to Tinos, P052, or Roboto, which render the Catalan middle dot at full width. Apple and Windows keep their native faces because Noto is normally absent there. The measurements and the deferred self-hosted option are in [Font stacks and ela geminada](font-stacks.md). The tight `l·l` form depends on the document `lang="ca"` set by `I18nProvider`; Catalan text rendered under `lang="en"` needs its own language tag.
- Body text: 15 px / 1.55.
- Shell page title: 17–20 px in the top bar, sans, one line, and the single `h1`. In-page display headings, such as a public landing or an empty state, use 30–46 px on desktop and 26–30 px on mobile in the serif face.
- Table body: 13 px minimum in production; metadata and labels 11–12 px with adequate contrast. Never set interface text below 11 px; continuous text stays at 12 px or above. Form controls use 16 px on mobile so iOS Safari does not zoom on focus.
- Do not use continuous text below 12 px.
- Use uppercase labels sparingly: 10–11 px, letter-spaced, for section kickers and table headers.

## 6. Shape, spacing, and focus

- Spacing scale: `4 / 8 / 12 / 16 / 24 / 32 / 48`.
- Radii: 4–6 px for controls and cards; avoid pill-shaped buttons except status/filter chips.
- Borders: 1 px hairlines using `--line`; reserve shadow for floating surfaces, drawers, and modals.
- Primary/secondary buttons: minimum 40 px desktop, 44 px mobile.
- Focus ring: 3 px `--focus-ring`, 3 px offset, visible on every interactive element. `--focus-ring` is `--clay` on paper and `--paper` on the dark rail. Do not add page-specific ring treatments.
- Touch targets: at least 44 × 44 px in mobile layouts.
- Transitions: 120–180 ms and disabled under `prefers-reduced-motion`.

## 7. App shell and navigation

### Desktop staff

- Persistent left rail, 218 px.
- Teachers, vice-deans, clerks and administrators use this rail; the slim rail is reserved for students without a staff role.
- Dark ink surface with light text.
- Navigation rows are 32 px high at pointer widths and 44 px on touch. Keep the account separator pinned above the scrolling list so scrolled labels never paint over it.
- Group labels in small uppercase text.
- Rail groups run **Workspace**, **My TFE**, **Oversight**, then **Administration sections**. **TFE overview** lives under **Oversight / Supervisió** for every role allowed to read it; it is not repeated inside My TFE. A single **Account / Compte** link sits above the identity block, never under Administration sections. Do not add a separate Password link or an Account group label.
- A panel heading does not repeat a rail destination. Keep a back link only when the user arrived from a filtered or nested view, and name the destination. Every second-level back action begins with **Back to** / **Tornar a** and names the destination, for example **Back to TFE overview** or **Back to My theses**. A dual-role teacher/student sees one neutral **Topics / Ofertes** entry; the **My topics** and **Catalogue** tabs choose the mode.
- Teachers see **Agenda / Agenda** in the rail for `/my-defence`; selecting it opens the **Agenda** tab directly without an intermediate page or submenu. The page has two tabs: **Agenda** first and active by default, and **Committee participation / Participació en tribunals** second, with the active committee membership count on the tab rather than the rail. Vice-deans see **Committee issues / Incidències de tribunals** at `/committee-review` with the unresolved-issue count; clerk administrators see **Committee replacements / Substitucions de tribunals** at `/committee-replacements` with the pending count. The two queues are role-separated even for superusers, who see both.
- On the **Agenda** tab of `/my-defence`, show the page action **Download calendar (.ics) / Descarregar el calendari (.ics)** as an authenticated download. Agenda rows are a plain chronological schedule with no access or action icons: they show when, thesis and student, role, and room only, without thesis or dossier links. Group upcoming appointments first and past appointments under **Past appointments · last 30 days / Defenses passades · darrers 30 dies**; each past row carries the explicit **Past / Passada** badge and muted treatment. The panel heading does not repeat the tab label.
- On the **Committee participation** tab, render the **Approved availability exclusions** panel only when the teacher has current approved exclusions; omit its heading, count, description, and empty-state copy when none exist. Keep availability load failures visible through the shared problem alert even though the empty panel is hidden. The tab keeps the active committee table, issue filing, and dossier/thesis links with `from=committee` return paths.
- The teacher **My theses / Els meus TFEs** list uses one visible state per row: Student agreement pending, Awaiting inscription, Enrolment pending, Submission pending, Under review, Approved for defence, or Defended. Closed theses are not listed. Rows group under Agreement and inscription, Enrolment and submission, Under review, Approved for defence, and Defended; Committee and Defence are separate parallel columns.
- Active item uses a quiet highlight and a 2 px light-blue edge.
- Page top bar: breadcrumb, current academic context, account avatar.
- Main content width: up to 1240 px with 27–32 px page padding.

### Desktop student

- Slim rail, 88 px, so 11 px labels fit without a horizontal scrollbar. Keep horizontal overflow hidden in the rail and account group.
- Logo only at the top.
- Primary entries: **Home**; **My thesis** once a thesis exists, otherwise **Topics catalogue** while the student may still request; **My requests**; and one **Account** entry in the compact icon-and-label pattern.
- Icon plus short label; the full label is available through `title`. Never break a word to make it fit.
- No administrative groups, no “El meu espai” heading, no secondary card in the rail.
- Account avatar at the bottom.
- The Account page lives at `/account`; `/account/mfa` redirects there. Password change stays at `/account/password` and is reached from the password card, not from the rail.

### Mobile

- Top app bar of 52–56 px with the UPC logo and `OficinaTFE`.
- Hamburger opens a drawer; do not wrap navigation into multiple rows above the page. The menu follows the drawer focus rules and closes on Escape.
- The page title and the primary action appear before secondary content.
- Login shows the form first; intro and help copy come after the form or behind a disclosure.
- Filters become a horizontal scroll row or a filter drawer.
- Provide safe-area padding for notched devices.
- No horizontal table scrolling as the primary mobile pattern.

Breakpoints: 980 px for collapsing multi-column layouts, 760 px for mobile navigation and single-column forms, 430 px for compact rail/action adjustments.

## 8. Shared component directives

### Page header

- The current page title belongs in the application top bar as the single `h1`; the rail provides global navigation. The document title mirrors it as `<page title> · OficinaTFE`, in the active language.
- Do not repeat the rail's first-level navigation as a tab row. Keep only the second-level tabs that select a sub-view, such as teacher/student/external or year/term/degree.
- The dual-role teacher/student switcher is a real tablist: each tab names the shared panel with `aria-controls`, only the active tab is in the tab order, Left/Right wrap, Home/End jump, and the selected tab uses a quiet surface rather than the page-primary fill.
- Do not add a hero, kicker, and description above every operational page. Start with the work: filters, tabs, table, form, or empty state.
- Use a compact context line only when it changes the user's decision; omit descriptions that merely restate the page title.
- Do not add an introductory lede above every table. Add one only when it states a scope, permission, filter, or workflow consequence that is not obvious from the table itself. Keep it to one line; otherwise omit it and let the table, filters, and empty state carry the context.
- Primary actions belong near the object they affect; on mobile they follow the data rather than preceding it.
- Avoid repeating the same title in a header and a card.

### Panels

- Use the normative Panel anatomy in [the panel structure reference](../design/panel-structure-reference.html): a `.panel` landmark with `aria-labelledby`, a `.panel-heading` containing `.panel-heading-text`, one **Panel title** (`h2.panel-title`), optional **Panel kicker** above or description via `.panel-note-copy` below, optional `.panel-heading-actions`, content in the Panel body (`.panel-body` hook available), and optional footnote or action bar. Nested sections use the Panel subheading hierarchy (`h3`, then `h4`).
- A single label on a standard content panel is a **Panel title** (`h2`), never a standalone kicker. Use a kicker only as optional context above an accompanying Panel title.
- Keep one shared Panel title rule in `components.css` backed by tokens: serif family, weight 600, letter-spacing `-.035em`, line-height 1.08, desktop size `1.35rem`, mobile size `1.2rem` at `<=760px`, heading gap `14px`, and `.panel-heading .panel-kicker` bottom gap `0.35rem`. Page and component rules must not override Panel title typography or heading spacing.
- At `<=760px`, panel headings that contain `.panel-heading-actions` stack into a column so the title and description use the full panel width and the actions follow below; filter headings stack the same way.
- Named exceptions: **E1 Identity panel** (`account-summary`, structure exception keeping the shared Panel title typography); **E2 Dashboard task card** (`home-task-card`, non-panel card using `h3`/`1.42rem`); **E3 Home status card** (`home-state-card`, compact status layout using a `1.25rem` title); **E4 Embedded card** (inset card nested in a panel using `h3` and subheading hierarchy); **E5 Lead panel** (top page panel whose page title is already the top-bar `h1`: `/overview`, `/topics`, `/requests`, and `/committee-defence` use kicker/lede and actions without repeating the title as `h2`); and **E6 Titleless wrapper panel** (table, tab-content, or feedback wrapper with no content title, such as the second table panels on `/committee-review` and `/committee-replacements`, the `/people-policy` availability action panel, and the exceptional-approval not-available message panel: do not invent a heading; keep accessible context from the enclosing region, table headers, or message copy).
- Out of scope: drawer and dialog headings, auth cards, inline notices, home and system section labels, and nested block headings. The reference artifact demonstrates the standard and exceptions; it is not a production page specification.

### Home page composition

The home page is the same role-aware action landing for every role: the content changes by role and state, not the structure. Compose it in this order:

1. **Greeting and summary.** Show the greeting and one action summary with the full pending count across all active roles.
2. **Awaiting your action.** Show only work that requires the signed-in user's decision or confirmation. Cap the visible cards at three, ordered by priority then newest first: student agreement (10), approver submission review (15), teacher topic request (20), teacher thesis agreement (25), vice-dean confidentiality (40), registrar inscription (50). Multi-role users get scope chips; waiting states and private drafts with no deadline are context, not tasks. Show an overflow count and links to the relevant full queues; the task count in the section heading uses the full pending count, not the visible slice.
3. **Your context.** Show applicable state/context cards under the shared **Your context / El vostre context** section title. Action cards use a white raised surface, strong accent edge, status badge, and prominent action button; context cards use a quiet `surface-2` panel, hairline edge, muted icon, and quiet secondary action. Do not mix the two surface treatments. Show the **Committee participation / Participació en tribunals** card only when the user has at least one active committee membership and can access `/my-defence`, linking directly to `/my-defence?tab=committee`; omit it when participation is zero instead of showing an empty placeholder. Role onboarding, topic context, and caught-up cards follow the same section-title and relevance rules.
4. **Role summaries and fallbacks.** Student thesis summary and teacher **Your topics** summary appear after context when applicable; role-specific caught-up or no-topics cards appear only for that role/state; superuser system status remains a secondary link at the end.

Show at most one loading line while home queries settle and one localized `ProblemAlert` on failure; do not flash context cards from partial state. Teacher **Submissions to review** in the rail carries a `nav-count` from the pending approver-queue total when greater than zero, matching the other counted rail destinations. The full policy mockup is in [the home composition policy proposal](../design/home-page-composition-policy-proposal.html).

### Buttons and links

- Primary: accessible blue fill, white text.
- Secondary: transparent/white surface, hairline border, ink text.
- Destructive: danger text, danger border, never filled by default.
- Text links: blue; use an arrow only when it communicates navigation.
- Do not use a card as a button unless the whole card has an accessible interactive role.

### Data tables and records

- Desktop: hairline rows, compact 13 px body, uppercase 11 px headers, sticky header where the dataset is long.
- Table type roles: 14 px primary cell, 13 px body, 12 px metadata/chips/controls, 11 px column headers. Use only weights 400, 600, and 700.
- Table density: 10 px vertical / 12 px horizontal cell padding, 22 px chips and statuses, 32 px row actions, 40 px filter and page controls.
- Compact table person names use the computed short form (`P. Garriga`, `JM. Giménez`) with the full name in the tooltip. Full names remain in detail pages, drawers, forms, and confirmation dialogs; search and sorting always use the full name.
- Row actions stay in the final column. Destructive actions require confirmation.
- A row-level thesis-access icon in the final action column uses a 32 px neutral icon link, has an accessible label naming the thesis, opens `/theses/{id}`, and never makes the whole row a link. The vice issue queue and the clerk replacement queue use this icon on every row, with `from=committee-review` and `from=committee-replacements` so the detail returns to the originating queue.
- <mark class="revision">The teacher committee table has a dedicated **Committee / Tribunal** column after **Role**, showing **Appointed / Nomenat**, the short names of the other committee members with their full names in tooltips, and any committee-level replacement context when there is no reported issue; do not show the member count. It keeps a dedicated **Issue** column before the final action column: before filing, it holds the secondary small **Report issue** / **Informar incidència** action with its filing cutoff directly below; after filing, it shows the issue state, the replacement-pending note, and the decision reason. A closed window shows the cutoff-closed note. Student names use normal weight; thesis titles truncate with the full title in a tooltip; and the final action column contains the icon-only **Dossier** action with an accessible label and the thesis-access icon. Show the report action only while the window is open; deadline styling remains under the Q-011 contract.</mark>
- The clerk replacement queue's **Order replacement** action opens a picker drawer over the TFE overview thesis list. The drawer searches by thesis, student, or owner and lists only theses with an active committee and an eligible defence state. **Continue** opens the thesis detail with `replace=1`, where the exceptional replacement drawer opens on the committee context. **Find thesis** remains the full overview path.
- Row action policy: render one or two actions directly. Render three or more directly when the table has enough horizontal space; otherwise use the shared row menu. A row rendered as a panel or card never uses the row menu. The shared `RowActions` component implements this with explicit `inlineFrom` breakpoints per table: one or two actions are always inline, panel layout is always inline, and three or more switch to the menu below their breakpoint. A table may use one breakpoint for every action count or a per-count map when wider action sets need more room. Do not use an overflow-measurement heuristic that moves buttons after render.
- On **TFE overview → Theses**, an eligible `VICEDEAN` row shows the compact exceptional-approval icon link, any row with an approved dossier for the actor shows the dossier icon link, and any row with an active submission version for an authorized access-log reader shows the access-log icon link, before the thesis-detail link. Render each extra action only when the API returns `exceptional_approval_version_id`, `dossier_attempt_id`, or `access_log_version_id` for the displayed attempt; use the shared 28 px icon-link style with a 4 px gap and count-aware action-column widths (68 px for two actions, 100 px for three, 120 px for four) that rebalance desktop, medium, and mobile columns so long titles and names stay ellipsised without horizontal overflow. Access-log actions open `/submission-versions/{versionId}/access-log?from=overview&tab=theses` without `thesisId` so the back link returns directly to the overview tab. Verify at 1440, 1184, and 390 px; never expose an action to unauthorized roles or add any extra action to the read-only Committee and defence overview.
- Rebalance the TFE overview theses table columns across breakpoints and action counts, and wrap long column headers safely without clipping or overlapping in Catalan and English at 1440, 1184, and 390 px. Keep cell content ellipsised or wrapped separately from the headers.
- Default a list by the name it displays. The row menu is a fixed popover portalled outside the table, anchored to its trigger; opening it must not move the trigger or reflow the table. Escape closes it and returns focus to the trigger; an outside click closes it without stealing focus from the clicked control, and choosing an action closes it.
- Action emphasis: blue fill belongs to the page-level primary action. Row actions use neutral secondary or quiet treatments; their hover uses the dedicated control wash, never the table row wash. A destructive row action keeps the danger treatment and its confirmation dialog even when it is rendered directly; do not hide it in the overflow menu solely for safety.
- When a row contains focus, use the row-focus wash plus a 3 px inset clay rule. Chips and statuses keep opaque surfaces: baseline neutral, optional accent-soft.
- Teacher request tables group rows under a topic header and show the group count with the shared `CountChip`; student request tables keep one row per request and make the derived thesis state explicit. Do not repeat a topic status that the current view already guarantees, and do not mix request state and thesis state in one status badge.
- Do not keep a column that is empty for every row in the current view. Omit it and carry the state in the row where it belongs. A closed request without a thesis reads **Closed — no thesis**, not **No thesis yet**. When a task and its thesis both carry state, label the columns **Task status** and **Thesis status**.
- A defended thesis remains in My theses until its confirmed defence date plus `theses.defended_retention_days`; use the call defence-window end as the fallback. The setting is audited in the foundation settings surface.
- Read-only oversight tables show names and operational state, never contact-email columns. Email addresses appear only in counterpart contexts as `mailto:` links: published topic supervision, the owner request inbox, and thesis supervision/detail.
- A registration stamp is only *pending* once its prerequisite exists; before that it reads *not reached*. Enrolment and defence-appointment rows are shown per call, ordinary before additional; committee and submission stay current-only. Cancelled or expired rows use the failed tone. Number repeated supervisor roles inside their own role, so two co-advisors are 1 and 2.
- Show a per-call **Approval for defence** / **Aprovació per a la defensa** stamp separate from **Advisor or tutor acceptance** / **Acceptació del director o tutor**: use `approved_at` with **Recorded** / **Registrat** fallback when an approved attempt lacks the timestamp, **Pending** / **Pendent** while under review, and **Not reached** / **No assolit** before submission or for attempts that ended without approval.
- The thesis detail for non-student readers is four blocks in a fixed order: a **Thesis state** card with only the status badge, next-step note, and actions; a **Thesis work** block with the title and the full abstract expanded by default; an **Academic facts** block with student, degree and level, credits, modality, and every supervisor; and a **Registered stamps** block listing accepted, pending, rejected, cancelled, and later-phase registrations, including the per-call rows. For operational submission readers (`VICEDEAN` and roles with `SUBMISSION_OPERATIONAL_READ`), **Academic facts** includes a **Submission / Lliurament** fact in the shared facts typography with the submission status, active version or no-active-version note, and locked timestamp; loading, no-submission, and localized load-failure states remain visible there. Do not render a separate **Submission status** panel. The **Enrolment / Matrícula** fact shows current-call enrolment metadata only: ordinary/additional source (late ordinary uses the ordinary label), call code and name, term and academic year, and confirmation date/time, with no attempt lifecycle status. A separate **Thesis status / Estat del treball** fact after Enrolment shows the exact current attempt status from `thesis.attempts`; the operational **Submission / Lliurament** fact remains unchanged. On `/my-defence/dossier/{attemptId}`, keep **Defence dossier / Dossier de defensa** as the route/top-bar page label and label the first panel **Dossier metadata / Metadades del dossier**. Render the **Degree / Titulació** fact as degree code, level, and snapshotted thesis credits separated by centered dots: **GINF · Bachelor · 12 credits** / **GINF · Grau · 12 crèdits**. Wrap every dossier panel title in the shared `.panel-heading` structure, including the unavailable panel, so heading typography and spacing match. Label the approved files panel **Manuscript and auxiliary material / Memòria i material complementari** with description **Files of the approved version. / Fitxers de la versió aprovada.** Use **Committee / Tribunal** for the committee panel and render its members as role/name `.facts-tight` rows like **Defence appointment**. Do not render file SHA-256 values in the primary dossier view; retain them in API/audit data. Show one **Status / Estat** appointment fact combining confirmed state and timestamp (`Confirmed · date/time` / `Confirmat · date/time`), with **Provisional** alone when not confirmed and **Not scheduled** when absent.
- A student with an active thesis uses **My thesis / El meu TFE** instead of the catalogue; the entry appears in the rail only while a thesis exists, never as a redirect stub. Its default tab shows the process diagram, the next action for the current state, known dates, and supervision. Its detail tab reuses the thesis detail with the state card removed.
- The overview theses table shows the current/latest attempt's call and term as **Ord. (T1)** or **Add. (T1)** under the **Call / Convocatòria** heading. The term follows the call in parentheses; the tooltip carries the full call, academic year, term code, and term name. Below 980 px the compact call/term line appears under the thesis title because the call column is hidden. A **Call and term** filter selects call, term, and academic year together. The overview filter controls use compact fixed widths for degree, call/term, confidentiality, and status, with search taking the remaining space. The My theses state cell keeps the ordinary/additional call subline.
- Keep the `/overview` tab in the URL as `?tab=theses`; omit the parameter for the default **Open topics** tab and fall back to topics for unknown values. Carry `from=overview&tab=theses` through thesis detail and exceptional-approval, access-log, and dossier links so **Back to TFE overview** restores the originating tab; do not encode filters.
- The committee and defence overview is a read-only oversight table for the vice-dean and degree coordinators. One row represents an enrolled thesis, with the active committee members and the current confirmed, provisional, or cancelled appointment. A history icon opens a right drawer with committee versions, member replacements, and appointment changes. Filters cover search, degree, call/term, committee, and appointment; summary counts respect the filtered set. Degree coordinators see only their exact degree scopes, including double-degree scopes. At 980 px and below the table becomes stacked record cards; the history and thesis-access icons remain visible.
- On `/committee-defence`, use **Committee and defence / Tribunals i defenses** as the top panel label; keep **Oversight / Supervisió** only for the navigation group.
- A request closed because the topic was assigned to another student is shown as **Closed / Tancada** with the short copy **Topic assigned to another student / Oferta assignada a un altre estudiant**. Do not label it as a teacher rejection or a withdrawal.
- Rail labels name the destination, not the domain: the student catalogue is **Topics catalogue / Catàleg d'ofertes**, the teacher workspace is **My topics / Les meves ofertes**, the teacher request list is **Request inbox / Safata de sol·licituds**, and the student thesis workspace is **My thesis / El meu TFE**. The rail group is **My TFE / El meu TFE**, not the application name.
- The teacher's topic page has two tabs: **Offers / Ofertes** (draft, in approval, open) and **Assigned / Assignades**, a read-only reference. An assigned topic never appears among the offers, whatever the thesis stage; a cancelled thesis stays on the assigned tab with its rejection trace. Links use one treatment everywhere: the accent colour plus a 1 px underline, thicker on hover, with a visible focus ring. The rule must survive muted containers: an inline link inside `cell-subtitle`, `thesis-fact-sub`, `panel-footnote` or `field-help` keeps the accent colour, so no ancestor's grey text can hide it. A link styled as a button keeps its button shape without the underline. A clamped line box (`-webkit-box` with a line clamp) does not paint text decorations, so an underlined trigger uses a plain block instead. A title that is a link keeps the table's bold ink colour and only the underline marks it, so **My theses** and **My topics** read as titles while remaining links. The Registrar's Office list links each thesis the same way. The offer title opens the full abstract in My topics, as it does in the student catalogue; the catalogue never shows the last-interest line, which belongs to the owner. Tab labels carry the count in the shared `CountChip`, as in **Offers** followed by the count. **Reuse as new offer** only prefills the new-offer form; nothing is created until the teacher submits.
- Once a thesis exists the teacher follows it in **My theses / Els meus TFEs** (`/theses-in-progress`), which lists theses where the teacher owns the topic or supervises any role, including read-only co-advised theses. Rows are grouped by who holds the ball — needs your action, waiting for the student, waiting for the Registrar's Office, inscribed, cancelled — and empty groups disappear. Co-advised rows never enter *needs your action* and carry a read-only tag. Cancelled and rejected theses stay with their assigned topic instead. The request inbox opens on pending decisions, with the count shown in the rail and an all-caught-up empty state. Decided requests never appear in the inbox; they are reached only through the topic they belong to, from the Assigned tab. A student always sees every request of their own, pending or decided. In the student detail, approval and inscription are only *pending* once the preceding step exists: before the agreement is complete they read *not reached*, never *pending*. Assignment already records the advisor's or tutor's acceptance, so the teacher is never asked to accept an agreement again; only the student's acceptance remains. A page shows its primary action once, in the panel heading above the content, so the position does not move when the list is empty. A thesis opened from the assigned tab returns to that tab (`?from=assigned`), not to the portfolio. An inscribed thesis leaves the request inbox. A nested destination such as the request history keeps its parent rail item active and uses its own page title; it carries a named back link to the parent list. Other page titles are the rail label, shown once in the top bar as the `h1`; page sections use their own `h2`.
- Do not repeat the signed-in user's own email in contact columns, table subtitles, or supervision lists. Other counterpart emails remain visible.
- Mobile: replace the table with labelled record cards. Every card shows the primary identifier, status, and the two or three fields needed to decide the next action.
- Dense TFE task lists switch to record cards at 980 px; other tables keep the 760 px breakpoint. The card leads with the identifier, hides an empty action row, and does not use a spanning label that leaves dead space. The TFE overview is the exception: it keeps a compact table at every width, removes the modality column below 1200 px and the remaining lower-priority columns below 980 px, and keeps its filters available.
- A management table expected to hold hundreds of rows uses compact row padding, text statuses instead of chips, truncated titles with the full title in a tooltip, and no pagination controls. It is continuous; filters narrow the visible set in place.
- Submission file surfaces (student/co-advisor version history, approver review, exceptional approval, committee dossier, and access log) show the API's automatic human-readable `display_filename` as the primary file title. Keep `original_filename` as provenance only and do not render it in primary lists. Use `display_filename` for download fallback names and accessible download labels, keep the localized file-kind label adjacent, and let long titles wrap or truncate safely without horizontal overflow. In the version-history **Files** column, stack the localized file-kind label above the filename and size and vertically center the download control beside the two-line block; on mobile, let the Files cell span the card width with the same stacked block and centered control.
- The thesis process is one continuous diagram, not a set of labeled lanes. A common request/agreement/inscription stem continues into the ordinary call stages. The additional branch appears at automatic eligibility, before additional enrolment, when a dashed fork drops to a second row for its stages; the ordinary path stays on the main line. Show the call only through the panel-level **Additional call** chip at the top right, never with labels inside the diagram. Add an explicit **Approved for defence** stage; a missed submission deadline reads **Not approved for defence**, and a cancelled appointment reads **Cancelled**. Failed stages use a symbol and accessible text, not colour alone; failed text is slightly larger than the other stage text. On phones, the common stages run down a single spine and the fork opens two columns: ordinary continues on the left and additional branches to the right, with explicit connectors. Diagram dates use dd/mm/yyyy. Keep every stage visible without horizontal scrolling. Derive the mobile spine/segment colours from the actual stage state and geometry (done green, current amber, failed red, later neutral) rather than fixed gradient percentages; render the diagram note as the panel footnote.
- Never hide the only path to an action inside a hover-only element.

### Forms

- One column on mobile; two columns only when fields are genuinely related.
- Labels above fields, help text below, errors adjacent to the field and summarized at the top.
- Long forms use a clear primary action area; do not rely on a button buried below an unbounded list.
- Validation errors use the shared localized problem renderer. Do not render raw server detail, domain status names, or internal field identifiers as the primary message.
- Do not render controls for actions that the current state or permissions make impossible. Show the current state and a short reason instead; keep backend validation as the final guard.
- Read-only settings show the saved values as text, without editable controls, character counters, or editing instructions.
- Keep the submit action enabled and validate a missing required choice in place, next to the field. Do not leave the button disabled without an adjacent reason.
- For incompatible numeric values, show a specific inline message with the actual numbers and connect it to the input through `aria-invalid` and `aria-describedby`. A generic help line or a disabled button alone is not sufficient feedback.
- Decimal-capable inputs accept both `.` and `,` as a single decimal separator in every locale through the shared parser, normalize to canonical dot strings for API payloads, and reject mixed/repeated separators, thousands grouping, malformed text, and excess precision. Keep raw typed text while editing; display and prefill decimal values with the active locale separator (`8,50` / `8.50`, `0,50` / `0.50`) through the shared formatter. Use text inputs with `inputMode="decimal"` and localized inline errors rather than native `type="number"` validation. Capacity factors are optional for leave/sabbatical (backend default `0.00`) and required for reduced-load/other exclusions.
- Use `.checkbox-grid-auto` for date or short slot lists so wide screens gain columns; keep `.checkbox-grid` for general two-column choices. Use bordered `.slot-choice` rows for slot options, `.facts-tight` for compact label/value facts, and `.form-actions` for a clear action footer containing the primary action and selected count.
- Render facts with `.facts` or `.facts-tight`: muted uppercase weighted labels and values aligned on the same line where space allows, wrapping cleanly on narrow screens with safe long-value wrapping. In submission summaries, pair the deadline with its current state label, use **Call / Convocatòria** terminology, and omit the standalone active-version note when the version history already shows the active badge.
- Show people in summary facts by display name, with a localized fallback such as **Not recorded / No consta** when no original approver is recorded; never render teacher IDs or UUIDs. The exceptional-approval summary uses the same paired deadline/state fact treatment as the submission summary and avoids internal Attempt wording.
- Use `.form-grid-compact` for a short row of related time or number fields so three fields share one desktop row without stretching; it collapses to one full-width column on mobile. Use `.form-warning` for partial outcomes that need attention and `.form-success` for completed actions.


### Selection controls

- Use the shared `SelectField` (`frontend/src/components/SelectField.tsx`) for fixed enums and predictable short reference lists. It supplies `FieldLabel`, requirement markers, help/error wiring, `aria-invalid`, native required state, and the shared compact filter styling; do not hand-write raw `<select>` markup outside the shared primitives. All production selection controls now route through the shared selection primitives rather than page-local `<select>` markup.
- Keep native selects comfortable for roughly 10–15 predictable items and borderline to about 25 in a stable order. Use visible radio/segmented choices for roughly 1–5 always-visible form options only when that is clearer; small fixed filters remain native selects.
- Use the shared `SearchableCombobox` (`frontend/src/components/SearchableCombobox.tsx`) above about 25 items or whenever users must recall a name among many: query the server from one character with a ~250 ms debounce, return bounded pages (about 20 results), group internal teachers and external persons where both apply, show group counts and “type to narrow” guidance, preserve the selected ID/label during paging and errors, expose loading/empty/error states, and keep the current selection when a search fails. Editing or prefilling a record must retain its stored label even when that record is not in the current page.
- Never render hundreds of options into a native select and never fetch only the first 100 rows as the effective option set. Existing searchable endpoints (`/teachers`, `/students`) must receive the search and offset parameters; advisor options use the `TOPIC_WRITE` `advisor-options` contract; replacement candidates accept `search`, `limit`, and `offset`.
- Use the shared `SlotPickerField` (`frontend/src/components/SlotPickerField.tsx`) for scheduling target slots: date-grouped options, optional date filter, bounded pages with load-more dates, keyboard listbox navigation, preserved selected slot, and server `slot_date`/pagination at peak calls. Do not flatten hundreds of candidate slots into a native select.
- Selected labels survive paging and search; required pickers validate in place on submit; optional pickers can be cleared to none. On mobile, combobox and slot results expand as a full-width inline panel inside the current drawer (not a nested modal) with a sticky search/filter, scrollable results, and 44 px rows. The locale switcher in the top bar remains the one documented shell-level native-select exception.

### Iconography

- Use the shared `Icon` component (`frontend/src/components/Icon.tsx`) and typed registry (`frontend/src/components/iconRegistry.ts`) for every application icon. The normative icon–meaning–graphism register, Lucide subset, sizes/stroke tokens, typographic notation, and accessible label/tooltip standard are in [Iconography](iconography.md).
- Do not add inline `<svg>` markup or page-local icon components; new icons require a register entry, registry type entry, and visual check. Icon-only controls carry a concise action-oriented tooltip and a verb-first accessible label naming the target, while decorative icons are `aria-hidden`.
- Use the shared `icon-action` classes for icon links/buttons (`icon-action--dense` for dense tables and `icon-action--neutral` for non-destructive neutral actions); keep literal punctuation and placeholders typographic, not pictorial.

### Text fields and length categories

- Use the six shared categories from `frontend/src/forms/textLimits.ts` (mirrored from `backend/shared/text_limits.py`): `code` 32, `reference` 80, `line` 140, `paragraph` 320, `page` 2500, and `file` 255. Keep every `maxLength`, `minLength`, schema, and validator aligned to those constants.
- Single-line inputs use `code`, `reference`, and `line`; free-text `paragraph` and `page` fields use the shared `TextAreaField` with rows 4 and 8–10 respectively. Email remains a single-line `type="email"` input under `paragraph` 320; the email signature remains a multiline textarea under `line` 140; filenames use `file` 255 and system-generated errors are read-only.
- Every textarea renders a compact muted live `{{used}} of {{max}} characters` / `{{used}} de {{max}} caràcters` counter through the shared `form.characterCount` key, placed as quiet field metadata (right-aligned when space permits, wrapping below help on narrow screens; no border, box, icon, or duplicate static limit copy). Single-line and secret fields do not show counters.
- Minimum-length fields show concise localized guidance (for example “At least 10 characters” / “Mínim 10 caràcters”) and validate inline on change/blur/submit with localized errors, `aria-invalid`, and `aria-describedby`; keep submit/activate enabled and clear stale errors when conditional fields become optional or hidden.
- Preserve line breaks everywhere for read-only text: `ReadOnlyText`/`.readonly-text` and `ReadOnlyNote` use `white-space: pre-wrap; overflow-wrap: anywhere` in details/drawers/notes; dense table cells use `.readonly-inline` with `white-space: pre-line` and wrapping, with no line clamping. Keep Markdown abstracts on `MarkdownText` and signatures on `<pre>`.
- Authentication/password/token fields and decimal-capable inputs remain governed by their existing policies.

### Required and optional field markers

- Every editable field and grouped-choice legend on a non-login form carries a quiet inline lowercase suffix: `required` / `optional` (**obligatori** / **opcional**). Mark each field individually; never add a whole-form “All fields are required/optional” note and never encode requirement state as “(optional)”, “(opcional)”, “Required.”, or similar wording in labels, placeholders, or help.
- Use the shared `FieldLabel` and `RequirementTag` primitives from `frontend/src/components/FieldRequirement.tsx` with the `form.required` / `form.optional` keys. Style the suffix at 11 px/600 weight, lowercase via CSS, using `--accent` blue for `required` and `--muted` grey for `optional` from the shared `--requirement-*` tokens; no border, background, icon, pill, or red square. Keep the suffix in the label/legend line and let it wrap with the label on narrow screens.
- The login and authentication forms are the single exception: sign in, forgot password, token activation/reset, MFA verify/setup, and account password change render no requirement markers and no form-level note while keeping native/ARIA required on their controls. Filters, search, context selectors, and read-only values are not data-entry fields and stay unmarked.
- Grouped checkbox and radio choices put the marker in their `legend` line, validate at least one choice with an inline group error, and never put native required on every checkbox. Standalone optional boolean toggles stay unmarked; required acknowledgements and conditional grant checks carry a quiet `required` suffix plus their existing help and validation.
- Conditional fields and groups swap their suffix between `optional` and `required` in place together with their native/ARIA required state, keep a short condition in field help, and clear stale errors when the condition makes them optional or hides them. Fields and legends rendered only for one branch carry the requirement for that branch and show no marker outside it.
- Keep the requirement word as visible text inside the accessible label or legend (never `aria-hidden`) and mirror it with native `required` or `aria-required="true"`. Keep help and errors connected through `aria-describedby` and invalid values through `aria-invalid`; marker state and programmatic state always change together.

### Approval forms

The ordinary approver review page and the exceptional approval page share the same approval field components, validation rules, localized messages, and form/panel spacing primitives.

- Use compact textarea note fields with the shared quiet `required` / `optional` suffixes (**obligatori** / **opcional**) and matching `maxLength`: check notes and exceptional reason use paragraph (320 characters); private notice uses page (2,500 characters). Keep labels above controls, help below, compact live counters for textareas, and field errors adjacent to the affected control with an action-specific summary at the top of the form.
- Render shared field requirement suffixes in lowercase with subdued weight and compact spacing using the shared `FieldLabel`/`RequirementTag` primitives, while keeping at least the 11 px interface text minimum and accessible contrast. Do not render outcome badges such as **No issue found** or **Passed** inside check declaration cards; keep outcomes in API data and recorded/reusable check lists.
- The exceptional page requires one affirmative acknowledgement checkbox per missing check declaration. Keep the action enabled, validate before opening the confirmation dialog, mark each missing tick field in place, and name the declaration in the summary.
- Rubric scores accept finite decimals from 0.00 to 10.00 with at most two decimals. Accept either `.` or `,` in any locale through the shared decimal parser and send canonical dot payloads; format prefilled and read-only scores with the active locale separator. Show a specific localized inline error connected with `aria-invalid` and `aria-describedby`, and block evaluation submission or exceptional confirmation while a field is invalid. Validate non-empty score values immediately on change and blur so out-of-range, decimal-precision, and malformed-text errors update or clear in place; do not show a required error for an empty field until submit. Use a decimal-friendly text input rather than relying on native numeric `min`/`max`/`step` validation.
- Both approval pages use the shared declaration acknowledgement checkbox with inline and top-level validation before saving checks, and keep separate check, evaluation, notice, and decision actions as normal inline buttons in `.form-stack` / `.form-actions` footers. Keep the incomplete final approval action enabled and validate its prerequisites before opening confirmation. Render frozen, locked, or reusable rubric evaluations as read-only rubric rows with score text instead of disabled inputs.
- On `/approver/submissions/{id}`, use the thesis title as the first panel heading instead of repeating the top-bar page title or a near-duplicate kicker. Keep submission context once in `.facts-tight`: pair the attempt state inline with the submission deadline, show the submission version/status once, and show the computed score only when present.
- Render saved, reusable, or frozen private notices and read-only check notes as small pre-wrap text blocks (`.readonly-note`), preserving line breaks. Never render them as plain string interpolation or as a disabled textarea.
- Use the shared Catalan **Informe privat pel tribunal** and related **informe privat** copy; keep internal `private_notice` identifiers unchanged. The application-wide required/optional marker standard is defined above; the text-length and control policy is defined in [Amendment 001](../delivery/phase-3/amend-001.md).


### Markdown content

- Topic abstracts use a restricted Markdown subset: paragraphs, line breaks, bold, italic, lists, links, inline code, and inline math with `$...$`.
- Display equations, raw HTML, images, headings, tables, and embedded content are not rendered. Authors escape literal currency as `\$`.
- Render through the shared `MarkdownText` component. Do not use `dangerouslySetInnerHTML` or add an HTML sanitizer bypass.
- KaTeX is loaded lazily only when an abstract contains inline math. Keep KaTeX trust disabled and errors non-fatal.
- Links open in a new tab with `noopener noreferrer`.
- In tables, show a short plain-text excerpt rather than a block of rendered Markdown. Clamp it to three lines and open the full rendered abstract in a drawer on click.
- Forms that edit Markdown show a short format hint and a live rendered preview.


### Drawers

- Use a right-side drawer for an occasional create or edit task that would otherwise consume permanent page width.
- Desktop width: approximately 480 px. Mobile: full-width sheet with safe-area padding.
- Keep the page title and primary action visible behind the scrim; close on Escape, scrim click, or Cancel. Focus moves into the drawer, stays inside while it is open, and returns to the trigger when it closes. The scrim is not a tab stop.
- Use a sticky footer for Cancel and the primary action. Long forms scroll inside the drawer, never behind the footer.
- Drawers are not a second navigation pattern: do not put the rail, page navigation, or a duplicate quick-action menu inside one.
- Group long forms into short, labelled sections. For the directory, the creation sections are Identity, Profile, and Access.


### Confirmation dialogs

- Ask before an action that cannot be undone or that commits the user. This covers rejecting, withdrawing, unpublishing, disabling, replacing a password or an authenticator, and sending a topic request. Reversible changes, such as enabling a record, do not ask.
- Use the shared `ConfirmDialog` component. Do not build page-specific confirmation markup.
- The title is the question, naming the object: “Reject Cesc Student’s request?”. The description states the consequences: who is notified, what is cancelled, and what cannot be done afterwards. Do not use a generic “Are you sure?”.
- The confirm button repeats the action label. Destructive actions use the danger treatment. A commitment that is not destructive, such as sending a request, uses the primary treatment.
- Focus starts on Cancel, stays inside the dialog, and returns to the control that opened it. Escape, the scrim, and Cancel dismiss the dialog, except while the action runs. Escape closes only the dialog, never an underlying drawer.
- When a form field reaches the same consequence as a row action, for example a Status select that disables a record, saving the form asks with the same dialog.


### Status and metadata

- Status is a small badge with text, a subtle tinted background, and a fine border. Do not add decorative status dots.
- Counts, page ranges and page sizes use the shared neutral `CountChip`. **Assigned** is a neutral state; the pending tone is reserved for work still waiting.
- A title counter belongs beside the title it counts, on the same line: use `TitleWithCount` for panel headings and keep tab and table-group counts inline with their labels. Never let a `space-between` header or a rail row push a count to the right margin. Page ranges and page sizes are controls metadata and stay with the controls. The compact icon rail may overlay the badge on the icon corner; once it expands to a text row, the badge follows the label.
- Committee queues use a context-specific tone override: issue `OPEN` and `REPLACEMENT_PENDING` are pending; `RESOLVED` and replacement `COMPLETED` are ok; replacement `REJECTED` is error; issue `DISMISSED` and `WITHDRAWN` are neutral. Do not change the global topic or confidentiality meanings of `OPEN`, `WITHDRAWN`, or `APPROVED`.
- Role scopes use short text chips, for example `Coordinadora · GINF · MINF`.
- Technical identifiers use mono and secondary colour.
- Never render the optimistic-concurrency `version` in user-facing tables or forms. It is an implementation detail: keep it in React state and API payloads, and surface conflicts through the localized stale-version message.
- On `409 STALE_VERSION`, refetch the affected list and close the stale editor. Tell the user that unsaved changes were not applied, then let them reopen the current record. Do not ask the user to edit or compare a hidden version number.
- A status column contains status only; do not append internal version numbers or unrelated metadata to the badge.

### Error messages and technical diagnostics

This is a permanent UI policy.

1. **The primary message belongs to the UI, not the API.** It must say what the user was trying to do and what they can do next. The server `detail` is developer-facing diagnostic text and is never the primary message.
2. **Never use raw data-model wording as user copy.** Values such as `DRAFT`, `PENDING_REGISTRAR_INSCRIPTION`, `ThesisTopic`, degree codes, record IDs, entity names, or internal field paths are not explanations. Translate them into the user's task language, or omit them.
3. **Prefer action-specific copy.** When a page knows the operation, pass a localized `message` to `ProblemAlert`, for example “We could not save this topic. Check the selected degrees and try again.” The generic stable-code copy is the fallback, not the preferred message.
4. **Field messages are also user copy.** Render the localized field label and an actionable sentence. Unknown server field messages fall back to “This value is not valid.” Do not echo the server sentence.
5. **Technical diagnostics always sit behind an opt-in disclosure.** Keep the stable problem code and trace ID inside a collapsed “technical details” control. Raw detail may be added there only when it is safe and useful for support; redact secrets and never make it the headline. An ordinary wrong password must not display diagnostics. `ProblemAlert` exposes this through `showTechnicalDetails`.
6. **Backend details remain diagnostic.** API authors may write precise domain-language details for logs and support, but clients must not display them directly.
7. **Tests must prove the boundary.** At minimum, a component test must verify that a realistic server `detail` is absent from the rendered primary message and that the intent-specific localized copy is present.

Examples:

- Avoid: “A double-degree topic must be offered to exactly one double degree.”
- Use: “Choose the double degree this topic is for.”
- Avoid: “The thesis is not pending registrar inscription.”
- Use: “This thesis is no longer waiting for registrar confirmation. Refresh to see its current state.”
- Avoid: “Invalid transition.”
- Use: “That action is not available at this stage. Refresh and try again.”

### Login

- Desktop: split layout with a dark institutional panel and the form on a warm surface.
- Mobile: logo and form first; no long introductory block before the fields.
- Use the corporate user ID, not email, as the login label.
- Secondary links: activation and password reset, below the primary action.

## 9. Accessibility and internationalization

- All user-facing strings go through the Catalan/English resources; no hardcoded copy.
- Catalan is the default; English is the fallback and must remain complete.
- Error messages follow the error-copy policy above: stable problem codes, intent-specific localized primary copy, localized field guidance, and diagnostics only in a secondary disclosure. Never render raw API `detail` text as the primary message.
- Describe the `OPEN` topic state as **Published / Publicat** in status labels, headings, actions, help text, and notification emails. Use “open” only for generic UI actions such as opening a record, never as the user-facing topic state. Keep `OPEN` as the internal API and data-model identifier.
- In Catalan UI copy, name the topic entity **Oferta** or **Oferta de projecte**. Use **Ofertes de projecte** for page titles and empty states, and **Ofertes** for navigation, table headers, buttons, and compact labels. Keep `Topic` and `ThesisTopic` as internal code and API identifiers.
- Use the normative masculine as the generic form in Catalan copy. Do not write composed gender forms such as “Matriculat/ada” or “Professor/a”; write “Matriculat” and “Professor”. Slash-separated role alternatives such as “Director / Tutor” are not gender forms.
- For a topic with an approved confidentiality decision, show **Confidential / Confidencial** rather than the generic **Approved / Aprovat**. Until the defence has ended, show the configured window as **Embargo: {{count}} months / Embargament: {{count}} mesos**. Once a defence end date exists, the calculated end may be shown as **Embargo until {{date}} / Embargament fins a {{date}}**.
- Maintain minimum contrast for small text and controls.
- Keep keyboard navigation, skip links, visible focus, reduced motion, and labelled controls.
- Do not rely on colour alone for status or errors.
- Test at 390 px, 768 px, and 1440 px widths.
- Run the frontend lint, typecheck, unit tests, OpenAPI/client check, and build for every frontend change.

## 10. Page-specific work

This guide fixes the visual language, shell, tokens, and shared primitives. It intentionally does not fix every page layout.

Page-specific discussions may adjust:

- information architecture and section order;
- which fields appear in a table or card;
- the exact primary action and workflow copy;
- role-specific navigation entries beyond the agreed student rail;
- empty, loading, permission, and error copy.

They must not introduce:

- a different palette or type scale;
- a second navigation pattern on the same viewport;
- raw unstyled tables on mobile;
- new one-off button or status styles;
- unlocalized strings or raw API errors.

When a page needs a new component, define it in the shared component layer and add it to this guide after review.

## 11. Reference artifact

Open the visual reference:

- [Full reference](../design/frontend-style-reference.html)
- [Student, desktop](../design/frontend-style-reference.html?screen=student&viewport=desktop)
- [Student, mobile](../design/frontend-style-reference.html?screen=student&viewport=mobile)
- [People, mobile cards](../design/frontend-style-reference.html?screen=people&viewport=mobile)
- [Directory layout proposal](../design/directory-layout-proposal.html)
- [Directory edit proposal](../design/directory-edit-proposal.html)
- [Home action landing proposal](../design/home-action-landing-proposal.html)
- [Home composition policy proposal](../design/home-page-composition-policy-proposal.html)
- [Exceptional approval page proposal](../design/exceptional-approval-page-proposal.html)
- [Request table IA proposal](../design/request-table-ia-proposal.html)
- [Oversight and contact privacy proposal](../design/oversight-privacy-proposal.html)
- [Thesis detail proposal](../design/thesis-detail-proposal.html)
- [Student “El meu TFE” proposal](../design/student-my-thesis-proposal.html)
- [Teacher TFE workspace proposal](../design/teacher-tfe-workspace-proposal.html)
- [Login](../design/frontend-style-reference.html?screen=login&viewport=mobile)

The artifact is a visual prototype, not a production page specification. It demonstrates the shell, palette, type, table-to-card behaviour, role rail, and mobile form rules.

## 12. Application order

1. Introduce tokens and typography.
2. Replace the shell and navigation with the desktop rail/mobile drawer.
3. Build shared page header, table, record card, form, status, and alert primitives.
4. Apply the primitives to login, home, people, accounts, reference data, and outbox.
5. Review each page visually at desktop and mobile widths; discuss page-specific changes separately.
6. Keep backend contracts and authorization behavior unchanged unless a page requirement explicitly requires an API change.

## 13. Email signature

- The signature is one short plain-text field per language (Catalan and English), edited on the admin settings page beside the topic policy.
- It is appended at send time after a `--` line and never reaches security mail such as password reset.
- Use the current closing line as the default so an empty field keeps the existing wordings.

## 14. Feedback and notices

- A success notice uses `form-success` with `role="status"`, so it is announced without moving focus.
- `panel-note` is a panel modifier. Use `panel-note-copy` for an explanatory paragraph; never put `panel-note` on a `<p>`.
