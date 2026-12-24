<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-12-24 | New document. Established the normative Lucide-backed icon–meaning–graphism register, shared `Icon` component rules, control treatments, accessible naming/tooltip standard, retained typographic notation, and guardrails under Amendment 002 decisions D1–D6. | — |

# Iconography

**Status:** Normative for all application icons<br />
**Related:** [frontend style guide](frontend-style-guide.md), [terminology register](terminology.md), [Amendment 002](../delivery/phase-3/amend-002.md)

## 1. Purpose and normative rule

This guide is the single icon–meaning–graphism register for the application. It implements the accepted Amendment 002 decisions D1–D6.

- One glyph has one meaning. Do not reuse a glyph for another action without an explicit row in this register.
- Icons come from a curated **Lucide** subset (`lucide-react`) behind our own typed `Icon` component (`frontend/src/components/Icon.tsx`) and registry (`frontend/src/components/iconRegistry.ts`). Page components import `Icon` only; they must not import Lucide components directly or define inline `<svg>` icons.
- Add a new icon only together with a row in this register, its typed registry entry, and a visual check at 390, 768, and 1440 px.
- Render icons monochrome in `currentColor` with a 24×24 viewBox and the shared rounded-stroke treatment. Shared tokens are `--icon-size-xs` (14 px), `--icon-size-sm` (16 px), `--icon-size-md` (18 px), `--icon-size-lg` (20 px), and `--icon-stroke` (1.75). Container CSS must not be needed to make a glyph legible.
- The icon primitive is decorative by default (`aria-hidden="true"`, `focusable="false"`). The containing control owns the accessible name and tooltip.

## 2. Icon register

| Registered name | Meaning / action | Lucide glyph | Allowed contexts | Control treatment | Accessible name and tooltip |
|---|---|---|---|---|---|
| `home` | Home / workspace entry | `Home` | Compact navigation rail | Navigation item, 18 px; inherits label and active state | Visible navigation label; icon hidden from assistive technology |
| `account` | Account entry | `UserRound` | Compact navigation rail and account link | Navigation item, 18 px | Visible account label; icon hidden |
| `topics` | Topics catalogue | `BookOpen` | Compact navigation rail for Topics catalogue entries only | Navigation item, 18 px | Visible navigation label; icon hidden |
| `thesis` | Thesis / open thesis | `FileText` | Nav rail, overview thesis link, thesis row actions, progress rows, committee-defence rows | Document/row action uses the shared icon action; navigation uses 18 px | Icon-only link: label **Open thesis for {{title}}**, tooltip **Open thesis** |
| `requests` | Request inbox | `Mail` | Compact navigation rail | Navigation item, 18 px | Visible navigation label; icon hidden |
| `registrar` | Registrar's Office | `ClipboardCheck` | Compact navigation rail for the Registrar's Office area | Navigation item, 18 px | Visible navigation label; icon hidden |
| `settings` | Foundation settings | `Settings` | Compact navigation rail for Settings | Navigation item, 18 px | Visible navigation label; icon hidden |
| `topicDetail` | Offer/topic detail drawer | `Eye` | Topic/offer list trailing action; opens the details drawer rather than a page | Dense icon action (28 px) | Label **Open offer details for {{title}}**, tooltip **Open offer details** |
| `dossier` | Defence dossier | `FolderOpen` | TFE overview row action, `/my-defence` committee row action, and shared dossier link | Dense icon action in tables; default icon action in committee rows | Label **Open dossier for {{title}}**, tooltip **Open dossier** |
| `accessLog` | Submission access log | `FileSearch` | TFE overview row action, and access-log links | Dense icon action | Label **Open access log for {{title}}**, tooltip **Open access log** |
| `exceptionalApproval` | Exceptional Academic Administration approval | `ShieldCheck` | TFE overview exceptional-approval row action | Dense icon action | Label **Open exceptional approval for {{title}}**, tooltip **Open exceptional approval** |
| `history` | Committee and appointment history | `History` | Committee and defence overview row/card history action | Dense icon action | Label **Open committee and appointment history for {{title}}**, tooltip **Open history** |
| `clock` | Waiting / pending state | `Clock` | Home state cards | Decorative state glyph inside its state badge | Adjacent card copy conveys state; icon hidden |
| `check` | Success / done / clear state | `Check` | Home state cards, MFA completion mark, process diagram, slot selection, stamp list | Decorative state glyph; xs/sm/lg by context | Adjacent text or control state conveys meaning; icon hidden |
| `alert` | Failed / attention state | `TriangleAlert` | Process diagram failed stage and stamp-list failure marker | Decorative state glyph, xs | Adjacent text/tone conveys failure; icon hidden; colour is never the sole signal |
| `dot` | Current / scheduled stage marker | `Dot` | Process diagram and stamp-list waiting/current marker | Decorative state glyph, xs | Adjacent stage/stamp text conveys state; icon hidden |
| `minus` | Absent / not-reached stamp marker | `Minus` | Stamp-list absent marker inside its circular marker | Decorative state glyph, xs | Adjacent stamp text conveys state; icon hidden |
| `releaseBlackout` | Release room blackout | `LockOpen` | Defence slots blackout row action | Neutral secondary 32 px icon action with confirmation dialog; never danger red | Label **Release blackout for {{target}}**, tooltip **Release blackout** |
| `close` | Close / dismiss / clear | `X` | Drawer close, sidebar close, locale error dismiss, combobox clear controls | Shared icon button/control; 14–18 px by context | Label and tooltip **Close** (or the specific localized close/dismiss label, and **Clear selection** for combobox clear) |
| `menu` | Open navigation menu | `Menu` | Mobile topbar menu button | 44 px menu button; 18 px glyph | Label and tooltip **Menu**; expanded state exposed |
| `signOut` | Sign out | `LogOut` | Sidebar sign-out control | Shared sidebar control; compact mode keeps an accessible name | Label and tooltip **Sign out** / **Signing out…**; compact mode must not rely on `title` alone |
| `ellipsis` | More row actions | `Ellipsis` | Shared row overflow menu trigger | Row menu trigger, 16 px glyph | Label **More actions for {{name}}**, tooltip **More actions** |
| `arrowUp` | Move dimension up | `ArrowUp` | Evaluation-scheme dimension reorder control | Small secondary button, 16 px glyph | Label **Move dimension {{number}} up**, tooltip **Move up** |
| `arrowDown` | Move dimension down | `ArrowDown` | Evaluation-scheme dimension reorder control | Small secondary button, 16 px glyph | Label **Move dimension {{number}} down**, tooltip **Move down** |
| `plus` | Add / create action prefix | `Plus` | Visible **Add person** and **Create** buttons | Leading icon before visible text, 16 px | Visible button text remains the accessible name; icon hidden |
| `search` | Search / explore / empty state | `Search` | Home neutral/search state cards, searchable combobox search affordance | Decorative state/search glyph, xs/sm | Adjacent text or field label conveys meaning; icon hidden |
| `chevronDown` | Expand dropdown/listbox | `ChevronDown` | Searchable combobox and slot-picker control affordance | Decorative disclosure glyph, xs | Control aria-expanded state conveys meaning; icon hidden |

## 3. Control treatments and sizes

- Use `Icon` sizes only through the shared tokens: `xs` for state markers and compact affordances, `sm` for standard row/action controls and buttons, `md` for navigation close/menu and compact rail glyphs, and `lg` for the MFA completion mark.
- Use one of the shared icon-action classes instead of per-page icon button styles:
  - `icon-action`: default 32 px bordered icon link/button for row or toolbar actions;
  - `icon-action icon-action--dense`: 28 px dense variant for overview and committee-defence table rows;
  - `icon-action icon-action--neutral`: neutral secondary treatment for non-destructive controls such as releasing a room blackout.
- Action classes own only the container geometry, border, colour, and hover state. Do not add per-container `svg { width; height; stroke-width }` rules; the `Icon` component owns glyph size and stroke through the shared tokens.
- Destructive actions keep danger styling and confirmation. `releaseBlackout` uses `LockOpen` with neutral styling because it releases a restriction; it keeps the existing confirmation dialog.

## 4. Naming and tooltip standard

For an icon-only control:

- The **accessible label** is verb-first, names the action, object, and target when a target exists: `Open dossier for {{title}}`, `Open thesis for {{title}}`, `Open access log for {{title}}`, `Open exceptional approval for {{title}}`, `Open committee and appointment history for {{title}}`, `Open offer details for {{title}}`, `Release blackout for {{target}}`.
- The visible **tooltip** is concise and action-oriented: `Open dossier`, `Open thesis`, `Open access log`, `Open exceptional approval`, `Open history`, `Open offer details`, `Release blackout`, `More actions`, `Move up`, `Move down`.
- Controls without an object use the same short action text for both accessible label and tooltip: `Close`, `Clear selection`, `Menu`, `Sign out`, `Move up`, `Move down`.
- Never rely on `title` alone for a compact icon-only button; set `aria-label` as well. Visible text controls that carry a leading icon keep the visible text as their accessible name.

## 5. Typographic notation retained as text

The following are intentional text/typographic notation, not icons:

- `—` / `–` for missing dates or empty-value placeholders in data fields;
- `·` separators and `→` in narrative replacement sequences;
- punctuation in localized sentences and counts (for example `{{from}}–{{to}}`);
- ordinary prose symbols and mathematical notation.

Discrete state markers and icon-like control glyphs (`×`, `☰`, `↪`, `···`, `↑`/`↓`, `✓`, `!`, `•`, and the stamp absent marker inside its circular marker) use the shared icons above. Do not introduce new text-character controls.

## 6. Guardrails and verification

- `frontend/eslint.config.js` rejects JSX `<svg>` elements outside the shared icon path through `no-restricted-syntax`; use `Icon` instead.
- `frontend/src/components/Icon.test.tsx` verifies every typed registry entry renders as an accessible-hidden shared SVG, checks size classes, keeps this register in sync, rejects inline `<svg>` in production source, and rejects direct `lucide-react` imports outside the registry.
- Review icon-only controls at 390, 768, and 1440 px in desktop and mobile visual checks, including row actions, drawer/mobile controls, and state markers.
- When adding or changing an icon, update this register and the tests together; do not add page-local glyph components.
