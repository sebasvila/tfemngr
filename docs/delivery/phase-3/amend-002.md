<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 3 | 2026-12-24 | Implemented Amendment 002: added the Lucide-backed typed `Icon` component and semantic registry, migrated all inline SVGs and control/state text glyphs, applied D3 glyph and D6 naming/tooltip mappings, added icon tokens and action styles, added ESLint/static guardrails, published the normative iconography guide, and verified unit/build/audit/visual checks. | `a059f7b` |
| 2 | 2026-12-24 | Recorded owner acceptance of Amendment 002 and all decisions D1–D6: full migration in one pass; curated Lucide subset behind a shared typed `Icon` component; approved semantic glyph mappings; control and state-marker glyph migration with typographic punctuation retained; normative register in `docs/guides/iconography.md`; concise action tooltips with object-specific accessible labels. Implementation pending. | `f3ec052` |
| 1 | 2026-12-24 | New document. Filed the iconography audit: current SVG and text-glyph inventory with reproduced icons, confirmed semantic/duplication/accessibility/definition gaps, proposed direction, and pending owner decisions. | — |

# Amendment 002 — Application iconography definition and current icon audit

- **Phase:** 3
- **Type:** Amendment
- **Status:** <mark class="revision">Implemented</mark>
- **Opened:** 2026-12-24
- **Applied:** <mark class="revision">2026-12-24</mark>
- **Supersedes:** —
- **Related:** <mark class="revision">[iconography guide](../../guides/iconography.md)</mark>, [frontend style guide](../../guides/frontend-style-guide.md), [visual reference](../../design/frontend-style-reference.html), [bugs-003](bugs-003.md) item 7, [README](README.md)
- **Commits:** <mark class="revision">`f3ec052` (acceptance), `a059f7b` (implementation)</mark>
- **Verification:** <mark class="revision">Passed 2026-12-24 — frontend lint, typecheck, 492 tests, 0 audit vulnerabilities and production build; full visual suite 89 passed / 7 skipped including 390, 768 and 1440 px coverage</mark>

## 1. Proposal

The owner observed that icons used across the application for different actions are not clearly defined as an icon–meaning–graphism mapping: the same action may not look the same everywhere, the same drawing may stand for different things, and there is no accepted register that says which meaning each glyph carries.

The audit confirmed the concern. The application has no icon library, no shared icon component, no typed icon registry, and no iconography section in the frontend style guide. Icons are ad-hoc inline SVGs and text glyphs defined page by page. Their meaning lives only in scattered accessible labels and page context, while their size, stroke, colour and container styling depend on each call site.

This amendment records the current inventory, the confirmed gaps, and a proposed direction for a normative icon–meaning–graphism definition and a consolidated shared icon set. It is a working record: policy decisions are not settled and no implementation is authorized until the owner confirms the pending decisions in §3.2.

## 2. Assessment

### 2.1 Current implementation and evidence

- `frontend/package.json` has no icon dependency. Icons are hand-authored inline `<svg>` elements inside React components.
- There are 16 distinct inline SVG path sets covering 15 icon meanings (the thesis document exists in two variants), spread across eight source files: `CompactNavIcon.tsx`, `ThesisLinkIcon.tsx`, `TopicDetailButton.tsx`, `pages/home/HomeCards.tsx`, `pages/tfe/OverviewPage.tsx`, `pages/tfe/CommitteeDefenceOverviewPage.tsx`, `pages/tfe/ThesesInProgressPage.tsx`, and `SlotsPage.tsx`.
- The same glyph is duplicated rather than shared: the thesis document appears five times in two slightly different variants, the close `×` appears three times, and the check mark exists both as an SVG (`StateIcon "check"`) and as a text glyph (`✓` in MFA setup, process stages and stamp markers).
- Eleven files use text characters as controls or state markers (`☰`, `×`, `↪`, `···`, `↑`/`↓`, `✓`, `!`, `•`, `–`, `+`) alongside the SVG set.
- Visual treatment is not centralized. Stroke styling is split between inline SVG attributes (`strokeWidth="2"` in `ThesisLinkIcon`, `ThesesInProgressPage`, `SlotsPage`) and container CSS rules (`.app-nav.compact svg`, `.overview-detail-link svg`, `.home-state-icon svg`). Moving a glyph to another container can silently drop or change its stroke styling.
- Measurements vary for the same kind of control: glyph sizes 15, 16 and 18 px; containers 27, 28 and 32 px (`.row-icon-link` 32 px, `.overview-detail-link` 28 px with a 27 px committee-defence override, `.icon-button` 32 px); strokes 1.7, 1.8 and 2.
- The frontend style guide has no iconography section. It only mentions placement of specific icons ("thesis-access icon", "history icon", "dossier icon") in page rules. Design prototypes embed their own SVGs and have diverged from production: `frontend-style-reference.html` uses a different thesis document path and a folder "Documents" icon, and `account-rail-proposal.html` uses shield/key icons where production uses person/gear.
- There is no guardrail (typed icon name union, unit test, shared component or lint check) preventing a new one-off inline SVG or text glyph.
- The icon images in §2.2 and §2.3 are vector reproductions of the current production paths and stroke widths from `frontend/src`, rendered in neutral ink for legibility; the release padlock keeps its current danger colour.

### 2.2 Current SVG icon inventory

| Meaning / action | Current glyph | Locations and treatment | Definition gap |
|---|---|---|---|
| Home | <img src="assets/iconography/nav-home.svg" width="22" height="22" alt="House outline"> House outline | `CompactNavIcon "home"` in the student compact rail; 18 px, CSS stroke 1.7 | No register entry; only the compact rail uses it |
| Account | <img src="assets/iconography/nav-account.svg" width="22" height="22" alt="Person bust"> Person bust | `CompactNavIcon "account"` in the compact rail; 18 px, CSS stroke 1.7 | Diverges from the account-rail proposal's shield/key icon set |
| Topics catalogue / explore topics | <img src="assets/iconography/nav-topics.svg" width="22" height="22" alt="Notebook or book"> Notebook/book | `CompactNavIcon "topics"` for every Topics rail entry (18 px, stroke 1.7), and `HomeCards` `StateIcon` default for the `"search"` kind and unknown kinds (15 px, CSS stroke 1.8) | One glyph means the Topics catalogue and generic search/explore/empty states; the `"search"` kind has no magnifier, and any future kind silently falls back to the book |
| Thesis (nav and page variant) | <img src="assets/iconography/nav-thesis.svg" width="22" height="22" alt="Document with folded corner and two text lines"> Document with folded corner and two lines | `CompactNavIcon "thesis"`, inline in `OverviewPage` thesis link, and `CommitteeDefenceOverviewPage` `ThesisIcon`; 15 or 18 px, stroke 1.7 | Duplicated three times; same meaning as the row variant below but a different drawing |
| Thesis (row action variant) | <img src="assets/iconography/thesis-row.svg" width="22" height="22" alt="Document with folded corner and shorter second text line"> Same document with shorter second line | `ThesisLinkIcon` (committee, review, replacement and defence rows) and inline in `ThesesInProgressPage`; `.row-icon-link` 32 px with inline stroke 2 | Duplicated twice; same action as the variant above rendered with a different glyph, size, class and stroke |
| My requests | <img src="assets/iconography/nav-requests.svg" width="22" height="22" alt="Envelope"> Envelope | `CompactNavIcon "requests"` in the compact rail; 18 px, CSS stroke 1.7 | No register entry |
| Registrar's Office | <img src="assets/iconography/nav-registrar.svg" width="22" height="22" alt="Clipboard with check mark"> Clipboard with check | `CompactNavIcon "registrar"` in the compact rail; 18 px, CSS stroke 1.7 | Reads as a completed checklist rather than an office |
| Foundation settings | <img src="assets/iconography/nav-settings.svg" width="22" height="22" alt="Radial gear or sun"> Radial gear/sun | `CompactNavIcon "settings"` in the compact rail; 18 px, CSS stroke 1.7 | Reads like a sun/asterisk; no register entry |
| Offer/topic detail drawer | <img src="assets/iconography/topic-detail-eye.svg" width="22" height="22" alt="Eye"> Eye | `TopicDetailButton` in Overview topics, TeacherTopics and Requests; `.overview-detail-link` 28 px, CSS stroke 1.7 | Opens a drawer while the document icon opens a page; the eye/document distinction is undocumented |
| Dossier | <img src="assets/iconography/dossier-folder.svg" width="22" height="22" alt="Folder with text lines"> Folder with lines | `OverviewPage` `DossierIcon`; `.overview-detail-link` 28 px, CSS stroke 1.7 | `/my-defence` still renders a named **Dossier** button for the same action ([bugs-003](bugs-003.md) item 7) |
| Access log | <img src="assets/iconography/access-log-magnifier.svg" width="22" height="22" alt="Document with magnifier"> Document with magnifier | `OverviewPage` `AccessLogIcon`; `.overview-detail-link` 28 px, CSS stroke 1.7 | No register entry; magnifier overlaps the document content |
| Exceptional approval | <img src="assets/iconography/exceptional-approval-shield.svg" width="22" height="22" alt="Shield with exclamation mark"> Shield with exclamation mark | `OverviewPage` `ExceptionalApprovalIcon`; `.overview-detail-link` 28 px, CSS stroke 1.7 | Common security-alert/warning metaphor, not an approval action; meaning relies entirely on label/tooltip |
| Committee and appointment history | <img src="assets/iconography/history-clock.svg" width="22" height="22" alt="Clock with counter-clockwise arrow"> Clock with counter-clockwise arrow | `CommitteeDefenceOverviewPage` `HistoryIcon`; `.overview-detail-link` 28 px with a 27 px override, CSS stroke 1.7 | Close to the waiting-state clock at small size; difference is the arrow only |
| Waiting/pending state | <img src="assets/iconography/state-clock.svg" width="22" height="22" alt="Clock"> Clock | `HomeCards` `StateIcon "clock"`; `.home-state-icon` 28 px circle, glyph 15 px, CSS stroke 1.8 | Separate drawing of a clock from the history icon; colour/tone applied by card state |
| Success/clear state | <img src="assets/iconography/state-check.svg" width="22" height="22" alt="Check mark"> Check mark | `HomeCards` `StateIcon "check"`; `.home-state-icon` 28 px circle, glyph 15 px, CSS stroke 1.8 | Same meaning drawn here as SVG and elsewhere as text `✓` |
| Release room blackout | <img src="assets/iconography/blackout-release-padlock.svg" width="22" height="22" alt="Open padlock"> Open padlock | `SlotsPage` `.icon-button`; 32 px, glyph 16 px, inline stroke 2; base class forced to danger red with danger-soft hover and a confirmation dialog | Reads as destructive/locked-danger; `.icon-button` hardwires danger styling even though the class asserts no danger meaning |

### 2.3 Text glyphs used as controls or state markers

| Use | Glyph | Locations | Notes |
|---|---|---|---|
| Open menu | `☰` | `AppTopbar` | Inside a labelled button with `aria-hidden`; font-dependent rendering |
| Close | `×` | `Drawer`, `LocaleSwitcher`, `AuthenticatedSidebar` | Three implementations; labelled buttons; does not match the SVG stroke style |
| Sign out | `↪` | `AuthenticatedSidebar` | In compact mode the button has no visible text and only a `title` (no `aria-label`), so its accessible name depends on title fallback |
| More row actions | `···` | `RowMenu` | Labelled trigger; font glyph used as an icon |
| Move dimension up/down | `↑` / `↓` | `EvaluationSchemesPage` | Labelled buttons; font glyphs used as reorder icons |
| Complete / done | `✓` | `MfaSetupPage` done mark, `MyThesisWorkspacePage` process stages, `ThesisStampList` done markers | Decorative beside visible text in MFA; state marker in process diagram and stamp list |
| Failed / waiting / absent | `!` / `•` / `–` | `MyThesisWorkspacePage` process stages, `ThesisStampList` | Diagram and stamp notation; tone comes from state styling |
| Add | `+` prefix | `DirectoryPage`, `CrudPanel` | Decorative inline prefix beside the visible action label |

### 2.4 Confirmed gaps

1. **No canonical icon–meaning–graphism definition.** There is no register mapping icon name → meaning/action → glyph → allowed contexts → control treatment → accessible label/tooltip pattern. Placement rules are scattered in the style guide, and design prototypes disagree with production.
2. **Semantic mismatches and ambiguous metaphors.** `"search"` renders a notebook; shield-alert means exceptional approval; clipboard-check means the Registrar's Office; an open padlock under danger styling means "release blackout"; eye versus document for "open detail" is undocumented; the history and pending clocks differ only by an arrow.
3. **Duplication and visual drift.** The thesis document exists five times in two variants; close `×` exists three times; the check mark exists as SVG and text glyph; sizes, strokes and containers vary; stroke styling depends on container CSS; the same dossier action is an icon in Overview and a named button in `/my-defence`.
4. **Inconsistent accessible naming and tooltips.** All SVG icons are `aria-hidden` with labelled controls, but the same action carries different labels and tooltip patterns across surfaces: Overview uses "Open the thesis description for {{title}}" for both label and title; `ThesisLinkIcon` uses "Open thesis: {{thesis}}" as label and generic "Open thesis" as title; committee-defence combines the descriptive label with generic "Open thesis"; dossier labels say "Dossier for {{title}}" with no verb. The compact sign-out button relies on `title` only.
5. **No guardrails.** Nothing prevents adding another inline SVG or text-glyph icon, and no test asserts that an icon name has a glyph and an accessible label.

### 2.5 Affected files and keys

- SVG definitions and controls: `frontend/src/components/layout/CompactNavIcon.tsx`, `frontend/src/components/ThesisLinkIcon.tsx`, `frontend/src/components/TopicDetailButton.tsx`, `frontend/src/pages/home/HomeCards.tsx`, `frontend/src/pages/tfe/OverviewPage.tsx`, `frontend/src/pages/tfe/CommitteeDefenceOverviewPage.tsx`, `frontend/src/pages/tfe/ThesesInProgressPage.tsx`, `frontend/src/pages/SlotsPage.tsx`.
- Text-glyph controls and markers: `frontend/src/components/layout/AppTopbar.tsx`, `frontend/src/components/Drawer.tsx`, `frontend/src/components/LocaleSwitcher.tsx`, `frontend/src/components/layout/AuthenticatedSidebar.tsx`, `frontend/src/components/RowMenu.tsx`, `frontend/src/pages/EvaluationSchemesPage.tsx`, `frontend/src/pages/MfaSetupPage.tsx`, `frontend/src/pages/tfe/MyThesisWorkspacePage.tsx`, `frontend/src/pages/tfe/ThesisStampList.tsx`, `frontend/src/pages/DirectoryPage.tsx`, `frontend/src/pages/foundation/CrudPanel.tsx`.
- Styling: `frontend/src/styles/shell.css`, `frontend/src/styles/components.css`, `frontend/src/styles/features.css`.
- Copy keys: `tfe.overview.openThesis`, `p27.committees.openThesis`, `p27.committees.openThesisFor`, `tfe.committeeDefence.openThesis`, `tfe.committeeDefence.openThesisAction`, `tfe.committeeDefence.history`, `tfe.committeeDefence.historyAction`, `tfe.topic.openDetails`, `tfe.overview.openOffer`, `p35.exceptional.actionFor`, `p35.dossier.action`, `p35.dossier.actionFor`, `p35.accessLog.actionFor`, `slots.release`, `common.close`, `nav.menu`, `common.moreActionsFor`, `p33.schemes.moveUp`, `p33.schemes.moveDown`.
- Documentation: `docs/guides/frontend-style-guide.md`, `docs/design/frontend-style-reference.html`, and the page proposals that embed their own SVGs.

## 3. Decision

The owner accepted Amendment 002 and the decisions below on 2026-12-24. <mark class="revision">Implementation was completed on 2026-12-24 (see §4).</mark>

### 3.1 Accepted direction

- Maintain one normative icon register in a dedicated `docs/guides/iconography.md`, linked from the frontend style guide as the normative source: icon name → meaning/action → glyph → allowed contexts → control treatment → accessible label/tooltip pattern.
- One glyph has one meaning. Do not reuse a glyph for a different action without an explicit registered exception.
- Icon-only controls are allowed only for an established, registered meaning and always carry a visible tooltip and an accessible label naming the object. Icons do not replace a visible text action when the action is novel or destructive.
- Codify one monochrome 24×24 rounded-stroke style with shared size and stroke tokens; container CSS must not be required for a glyph to render correctly.
- Use a curated **Lucide** subset behind our own typed `Icon` component and semantic registry. Page components must not use Lucide components directly or define their own inline `<svg>` icons; new icons require a register entry and a visual check.
- Centralize glyphs in the shared `Icon` component with a typed `IconName` union, and implement the register, component, full migration, guardrails, and visual verification in one pass.
- Migrate control text glyphs (`×`, `☰`, `↪`, `↑`/`↓`, `···`, and icon-like `+`) to the shared icon set. Migrate discrete state markers (`✓`, `!`, `•`, and the stamp-list absent marker inside its circular marker) to registered icons; keep literal punctuation and empty-value placeholders (`—`, `–`, separators, decorative text symbols) typographic. Fix the compact sign-out accessible name during migration.
- Standardize row-action control sizes/classes and the accessible label/tooltip pattern for repeated actions (open thesis, offer detail, dossier, access log, exceptional approval, history, release blackout).
- Resolve the semantic mismatches listed in §2.4: `"search"` versus the book glyph, exceptional approval, dossier, access log, blackout release, and eye-versus-document detail actions. Coordinate the `/my-defence` dossier icon action with [bugs-003](bugs-003.md) item 7.

### 3.2 Accepted owner decisions

| # | Decision | Accepted choice |
|---|---|---|
| D1 | Scope of the amendment | Normative register + shared `Icon` component + migration of all current usages in one pass. |
| D2 | Visual language | Curated **Lucide** subset behind our own typed `Icon` component and semantic registry; no direct page usage of Lucide components. |
| D3 | Ambiguous glyphs | Exceptional approval → `ShieldCheck`; dossier → `FolderOpen`; access log → `FileSearch`; release room blackout → `LockOpen` with neutral/secondary styling and the existing confirmation dialog; search/explore/empty state → `Search`, with `BookOpen` reserved for the Topics catalogue. History → `History` and waiting/pending → `Clock` remain distinct mappings. The approved glyph is used consistently everywhere the meaning appears. |
| D4 | Text glyphs | Migrate controls (`×` → `X`, `☰` → `Menu`, `↪` → `LogOut`, `↑`/`↓` → `ArrowUp`/`ArrowDown`, `···` → `Ellipsis`, icon-like `+` → `Plus`) and discrete state markers (`✓` → `Check`, `!` → `TriangleAlert`, `•` → `Dot`, stamp absent marker → `Minus`) to shared icons; keep literal punctuation and empty-value placeholders typographic as documented notation. Fix the compact sign-out accessible name. |
| D5 | Register location | Dedicated `docs/guides/iconography.md` linked from the frontend style guide as the normative icon register. |
| D6 | Naming and tooltip standard | Concise action-oriented tooltip; object-specific verb-first accessible label naming the target (for example, tooltip **Open dossier**, label **Open dossier for {{title}}**); controls without an object use the same short text for both. |

## 4. Implementation record

<div class="revision">

Implemented 2026-12-24 in commits `f3ec052` (acceptance) and `a059f7b` (implementation). No backend, API, or schema changes were needed.

- Added `frontend/src/components/Icon.tsx` and `frontend/src/components/iconRegistry.ts`: 27 semantic names backed by curated `lucide-react` 1.96.0 glyphs; `Icon` renders decorative `aria-hidden` SVGs with shared `icon` and `icon--{xs,sm,md,lg}` classes.
- Added `--icon-size-*` and `--icon-stroke` tokens in `frontend/src/styles/tokens.css`; centralized `.icon` and `.icon-action`/`--dense`/`--neutral` styles in `frontend/src/styles/components.css`; removed per-container SVG rules and the old `.icon-button`, `.row-icon-link`, and `.overview-detail-link` styles.
- Replaced all inline SVG definitions and duplicates across `CompactNavIcon`, `ThesisLinkIcon`, `DossierLinkIcon`, `TopicDetailButton`, `HomeCards`, `OverviewPage`, `CommitteeDefenceOverviewPage`, `ThesesInProgressPage`, and `SlotsPage` with the shared icons.
- Migrated control and state text glyphs: `×`→`X`, `☰`→`Menu`, `↪`→`LogOut`, `···`→`Ellipsis`, `↑`/`↓`→`ArrowUp`/`ArrowDown`, icon-like `+`→`Plus`, `✓`→`Check`, `!`→`TriangleAlert`, `•`→`Dot`, and stamp absent→`Minus`; kept literal punctuation and empty-value placeholders typographic. The compact sign-out control now carries an `aria-label` as well as its tooltip.
- Applied the D3 mappings (`ShieldCheck` exceptional approval, `FolderOpen` dossier, `FileSearch` access log, neutral `LockOpen` for release blackout with confirmation, `Search` separate from `BookOpen`, `History` separate from `Clock`) and the D6 verb-first accessible labels and concise action tooltips across row actions. Added matching `en`/`ca` copy, including `common.moreActions`, `slots.releaseFor`, and action tooltip keys.
- Published `docs/guides/iconography.md` as the normative register and linked it from `docs/guides/frontend-style-guide.md`; documented the shared component, action classes, naming/tooltip standard, retained typographic notation, and guardrails.
- Added `frontend/src/components/Icon.test.tsx` and an ESLint `no-restricted-syntax` rule rejecting inline JSX `<svg>`; the unit test verifies the registry, accessible-hidden rendering, register synchronization, no inline `<svg>`, and no direct `lucide-react` imports outside the registry. Updated unit tests and visual scenarios (including 768 px icon coverage) for the new labels, tooltips, and `.icon-action` classes.

</div>

## 5. Verification

<div class="revision">

Verified 2026-12-24:

- `make frontend-lint frontend-typecheck frontend-test frontend-audit frontend-build-only`: passed — ESLint and TypeScript clean; 68 test files / 492 tests passed; `npm audit --audit-level=high` found 0 vulnerabilities; production Vite build succeeded.
- `make visual`: passed — 89 passed and 7 skipped across the desktop (1440 px) and mobile (390 px) projects plus the 768 px tablet check; screenshots inspected at 390, 768, and 1440 px.
- Static guardrails: ESLint rejects new JSX `<svg>`; `Icon.test.tsx` confirms all 27 registry entries render decorative SVGs, the registry stays in sync with this register, and production source has no inline `<svg>` or direct `lucide-react` imports outside the registry.

</div>

## 6. Pending jobs

| Job | Scope | Status |
|---|---|---|
| Confirm owner decisions D1–D6 | Resolve §3.2 and promote the amendment to `Accepted` | Done — 2026-12-24 |
| Publish the normative icon register | Icon–meaning–graphism table, control rules, size/stroke tokens and accessible label/tooltip patterns in `docs/guides/iconography.md` and link it from the frontend style guide | <mark class="revision">Done — 2026-12-24</mark> |
| Add the shared `Icon` component and styles | Curated Lucide subset behind a typed `IconName` union and semantic registry; centralized paths and styles, no per-container stroke rules; replace the eight inline SVG definitions and duplicated thesis/close glyphs | <mark class="revision">Done — 2026-12-24</mark> |
| Migrate text-glyph controls | Replace agreed control glyphs and discrete state markers with registered icons; keep literal punctuation/placeholders typographic and documented; fix compact sign-out accessible name | <mark class="revision">Done — 2026-12-24</mark> |
| Resolve semantics and surface drift | Apply the approved D3 mappings consistently, unify row-action sizes/classes, and apply the D6 tooltip/accessible-label standard across surfaces | <mark class="revision">Done — 2026-12-24</mark> |
| Guardrails and verification | Unit coverage for icon rendering and accessible names, a lint/static check forbidding inline `<svg>` outside `Icon`, style-guide revision marking, and visual checks at 390/768/1440 px | <mark class="revision">Done — 2026-12-24</mark> |
