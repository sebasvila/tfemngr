# Frontend architecture review, November 2026

<div class="revision-legend">

<mark class="revision">New document.</mark> This document records the frontend architecture analysis and the proposed execution plan. It is a planning document; no production refactor has been started.

</div>

**Status:** <mark class="revision">A1–E4 complete; post-audit API boundary and test-mock cleanup complete</mark>
**Scope:** Frontend structure, data access, shared UI, tests, CSS, translations and bundle size
**Related:** `docs/guides/frontend-style-guide.md`, `docs/product/bundle-performance-2026-11.md`, `docs/product/ui-review-2026-11.md`, `frontend/src/`

## 1. Method

- Counted the current source, tests, hooks, API calls, route and translation surface.
- Reviewed the largest page modules, shared components, routing, authentication, API clients and test infrastructure.
- Reused the measured production bundle and route-chunk results from `bundle-performance-2026-11.md`.
- Checked the running frontend CI at `d06b081`: backend, frontend and container jobs passed.
- No production files were changed for this analysis.

## 2. Snapshot

| Measure | Current |
|---|---:|
| Application source lines | 16,079 |
| Test lines | 6,170 |
| Files under `src/pages` | 33 |
| Shared components | 12 |
| `useState` calls | 198 |
| `useQuery` calls | 81 |
| `useMutation` calls | 0 |
| Direct API calls in pages/components | 71 |
| Frontend tests | 169 across 21 files |
| Manual `fetch` stubs in tests | 93 |
| CSS | 75 kB, 263 classes |
| Translation source | 152 kB, 1,260 keys per locale |
| Generated API types | 2.1 MB, types only |
| Initial JavaScript | 545.7 kB raw / 159.9 kB gzip |
| Initial i18n chunk | 151.3 kB raw / 40.1 kB gzip |
| Markdown renderer chunk | 118.7 kB raw / 36.1 kB gzip |
| Largest route chunk | Directory, 46.3 kB raw / 9.6 kB gzip |

The frontend already has a solid base: typed OpenAPI client, route-level lazy loading, lazy KaTeX, a shared focus hook, status/dialog primitives, CSS regression tests and a consistent visual system. The risk is structural repetition as the number of pages and workflows grows, not the framework.

## 3. Findings

### 3.1 Data access belongs to pages

There are **71 direct API calls** in pages and components, **81 `useQuery` calls** and **no `useMutation` calls**. Each page owns endpoint paths, request parameters, response unwrapping, busy state, error state, success copy and cache invalidation.

Examples:

- `DirectoryPage` performs list, reference-data and mutation requests directly.
- `TopicsPage` mixes list data, form options, request creation, topic publication and confidentiality.
- `HomePage` runs seven independent queries and derives tasks from their raw responses.
- `foundation/api.ts` is a second, untyped API stack using raw `fetch`, a duplicated CSRF helper and duplicated response parsing.

Three local `requestError` helpers exist in `DirectoryPage`, `OutboxPage` and `AuthProvider`. The shared `unwrap`/`unwrapVoid` helpers are underused.

**Risk:** adding a workflow means adding another page-level request block and another place to forget invalidation or error translation.

**Recommendation:** feature data modules that expose typed functions and hooks:

```text
features/directory/api.ts
features/directory/queries.ts
features/tfe/topics/api.ts
features/tfe/topics/queries.ts
features/tfe/theses/api.ts
features/tfe/theses/queries.ts
```

Use the typed client and shared `unwrap` inside those modules. Pages consume hooks, not raw endpoint strings.

### 3.2 The query cache is fragmented

The same endpoint is fetched under different keys:

- Home uses `["home", "teacher-requests"]`; the request inbox uses `["tfe", "requests"]`; Layout uses `["tfe", "requests", "teacher"]`.
- Home uses `["home", "student-requests"]`; Topics, My thesis and Layout use `["tfe", "student-requests"]`.
- Home uses `["home", "teacher-theses"]`; My theses uses `["tfe", "my-theses"]`.
- Home uses `["home", "confidentiality"]`; Confidentiality uses `["tfe", "confidentiality", "pending"]`.

Nine mutations invalidate the broad `["tfe"]` prefix; some also invalidate `["home"]`; others do not. This produces duplicate requests, stale Home cards and inconsistent cache state.

**Recommendation:** a typed query-key factory and domain hooks. One `useTopicRequests(workspace, filters)` should serve Home, Layout, the request inbox, Topics and My thesis. One `useTheses(scope)` should serve Home and My theses. Invalidation should be domain-specific.

### 3.3 Route, navigation and access policy are duplicated

The same decisions live in:

- `routes.tsx` role guards;
- `Layout.tsx` navigation visibility;
- `auth/session.ts` role helpers;
- page-level `roles.includes(...)` checks;
- `PAGE_LABELS` route titles.

This already produces a concrete mismatch: `/confidentiality` allows `SUPERUSER`, but its rail link is shown only to `VICEDEAN`.

**Recommendation:** one route/navigation manifest with path, label key, roles, navigation group and lazy component. Generate route guards, rail items and page titles from it. Add a role/path matrix test.

### 3.4 Several page modules are monoliths

| File | Lines | Main pressure |
|---|---:|---|
| `DirectoryPage.tsx` | 1,981 | 58 `useState`, list + create/edit drawers + account actions + dialogs |
| `TopicsPage.tsx` | 1,245 | 24 `useState`, form/confidentiality/abstract drawers, teacher and student views |
| `HomePage.tsx` | 676 | 7 queries, role logic, task derivation and rendering |
| `Layout.tsx` | 601 | shell, navigation, page labels, role logic and pending-count queries |

Directory also has a document-level Escape handler that overlaps with `useDialogFocus`, and only Directory locks body scrolling for its drawers.

**Recommendation:** split by runtime concern:

- Directory: filters hook, list/table, create drawer, edit drawer, account-action dialog and pure directory rules.
- Topics: topic form drawer, confidentiality drawer, abstract drawer, teacher view, student view and form conversions.
- Home: task-building hook and pure selector, with presentational cards.
- Layout: navigation manifest, sidebar, topbar, public shell and mobile navigation.

### 3.5 Shared interaction primitives are missing

There are **10 drawer layers** with the same scrim, focus handling, header and sticky footer. There are **5 tablists**, but only the dual-role workspace switcher has full `aria-controls`, roving tab stop and arrow-key handling. There are **67 manual `data-label` cells**; `ResourceTable` has no caption or accessible table name.

**Recommendation:** introduce composable primitives:

- `Drawer`: scrim, focus, body-scroll lock, title, footer.
- `Tabs`: `aria-controls`, roving tab stop, arrows, Home/End.
- `DataTable`/`DataCell`: responsive labels, optional caption, group rows.
- `ActionFeedback`: standard busy, error and success presentation.

Keep an escape hatch for grouped tables and page-specific actions. Do not build a universal page framework.

### 3.6 Thesis detail markup is duplicated

`ThesisPage` and `MyThesisWorkspacePage` repeat the work panel, academic facts panel and stamps panel. `gradeLabel` is duplicated as well.

**Recommendation:** extract `ThesisWorkPanel`, `ThesisFactsPanel` and `ThesisStampsPanel` into the TFE feature. Keep the action/state card page-specific.

### 3.7 Mutation and feedback boilerplate

Across pages and components there are approximately:

- 101 `setError`
- 84 `setBusy`
- 49 `setNotice`
- 37 `try` blocks
- 24 manual `if (!data)` checks

This produces inconsistent feedback and makes every new action repeat the same code.

**Recommendation:** a small `useApiAction`/`useApiMutation` wrapper for the common case: busy state, localized error, success copy, declared domain invalidation. Keep bespoke handling for stale-version and multi-step workflows.

### 3.8 <mark class="revision">Translation keys</mark>

<mark class="revision">There were about 20 `as never` translation calls and 14 `as TranslationKey` casts. E3 replaced them with typed label maps in `i18n/labels.ts`. The backend field-message coupling in `i18n/problems.ts` remains.</mark>

<mark class="revision">**Remaining:** ask the backend for stable field-error codes and parameters instead of matching English prose, and keep the existing field-label map.</mark>

### 3.9 <mark class="revision">CSS layers</mark>

<mark class="revision">The first 299 lines of `styles.css` were an older stylesheet. E2 migrated the still-needed base declarations, split the visual system into layered files, and removed the legacy block.</mark>

<mark class="revision">**Implemented:** tokens, base, shell, components, features and responsive are imported in one `@layer` order. This is a maintenance improvement, not a large byte win.</mark>

### 3.10 Tests are effective but expensive to maintain

There are 93 manual `fetch` stubs. `Tfe.test.tsx` is 88 kB with 47 tests. Session, topic, thesis and request fixtures are duplicated. Lazy routes already required a global async timeout increase.

**Recommendation:**

- Add `test/factories` for users, sessions, topics, requests and theses.
- Add a small typed mock-fetch router instead of repeated URL branches.
- Split the TFE integration test by feature.
- Add a `renderRoute` helper that waits for the lazy route heading.
- Unit-test extracted pure helpers such as task building, request grouping and directory rules.

### 3.11 Bundle-size opportunities

Route splitting is already the main win. Remaining opportunities are route-specific:

1. **Defer `MarkdownText` rendering.** Topics imports it at module level, so the 118.7 kB Markdown chunk loads with the catalogue before an abstract drawer opens. My thesis has the same issue for its non-default detail tab.
2. **Lazy-load large drawers.** Directory create/edit and Topics form/confidentiality drawers are substantial parts of their route chunks.
3. **Split translations by locale.** Loading only the active locale could remove roughly half of the 40.1 kB gzip i18n chunk, but adds provider startup complexity.
4. **Split translation source by domain.** This helps maintenance; it does not reduce the bundle alone.
5. **Vendor chunking is not a first-load win.** It was already measured; it improves deploy-time caching and should remain behind the caching/vendor work.
6. **Do not add large form, table or state libraries** to solve architecture problems.

### 3.12 Runtime robustness

- <mark class="revision">E4 added a page-level boundary inside the shell. `ShellErrorBoundary` and `RouteErrorPage` remain last-resort fallbacks for shell and route-matching failures.</mark>
- <mark class="revision">Lazy route chunk failures now show retry/reload inside the shell while the rail stays available. Navigating to another route resets the page boundary.</mark>
- Drawer body-scroll locking is inconsistent.
- `ResourceTable` lacks an accessible name/caption.

## 4. Target structure

An incremental feature-oriented structure:

```text
src/
  app/                 router manifest, providers, shell
  shared/
    api/               client, errors, query keys
    auth/              session and access policy
    i18n/
    ui/                Drawer, Tabs, DataTable, Feedback
  features/
    account/
    directory/
    foundation/
    home/
    tfe/
      topics/
      requests/
      theses/
      registrar/
      confidentiality/
      settings/
  pages/               thin route entry points
```

Move shared table/pagination primitives out of `pages/foundation/shared` into `shared/ui`. Keep the existing `pages/tfe` split as the starting point; migrate one feature at a time.

## 5. Execution plan

Each step must end with lint, types, targeted tests and `make check`, and gets its own commit. No step may mix a visual redesign with a structural move.

### Phase A — Data foundation (no visual changes)

1. **A1. Shared test factories and mock-fetch router — done in `633a16e`.**
   - Add `frontend/src/test/factories.ts` and `frontend/src/test/mockServer.ts`.
   - Migrate the most repetitive fixtures in `Tfe.test.tsx`, `Shell.test.tsx` and `Identity.test.tsx`.
   - Add a `renderRoute` helper that waits for the lazy route content.
   - Acceptance: no test count loss; at least the new helpers are covered. Done: 173 frontend tests pass across 22 files, including four direct helper tests.

2. **A2. Query keys and TFE domain hooks — done in `25e0d4a` and `16f7fed`.**
   - Add a typed query-key factory.
   - Implement `useTopicRequests`, `useThesis`, `useTheses`, `useTfeOverview` in the TFE feature.
   - Migrate Home, Layout, Requests, Topics and My thesis to the shared hooks.
   - Remove duplicate `["home", ...]` and `["tfe", ...]` keys for the same endpoints.
   - Acceptance: one fetch per endpoint/parameters; mutation invalidation updates Home and list views together. Done: topic requests, thesis, my-thesis, theses, topics, overview, confidentiality and registrar now share typed keys and hooks; 176 tests pass across 23 files.

3. **A3. Typed API cleanup — done in `21d6183` and `4ce6f4f`.**
   - Replace local `requestError` and manual `if (!data)` checks with `unwrap`/`unwrapVoid`.
   - Migrate `pages/foundation/api.ts` to the generated OpenAPI client.
   - Remove duplicate CSRF/URL/response helpers.
   - Acceptance: no raw `fetch` for application data; field errors still localized. Done: local request helpers are removed, and the foundation CRUD panel uses the OpenAPI client with direct stale-version/validation coverage; 178 tests pass across 24 files.

### Phase B — Access and route manifest

4. **B1. Route/navigation/access manifest — done in `ba1f013` and `dae715d`.**
   - Define path, label key, roles, nav group and lazy component in one place.
   - Generate route guards, page titles and rail entries.
   - Fix the `SUPERUSER` confidentiality navigation mismatch.
   - Acceptance: a role/path matrix test covers every nav entry; adding a route is one registration. Done: route guards, page labels and rail access come from `routeMeta`; the superuser confidentiality link is fixed; 183 tests pass across 25 files.

### Phase C — Shared UI primitives

5. **C1. Drawer primitive** — <mark class="revision">done in `938d77d` and `84dadb5`.</mark>
   - <mark class="revision">Extract scrim, focus, body-scroll lock, header, optional form submission and footer into one `Drawer` primitive.</mark>
   - <mark class="revision">Migrate TopicForm, Confidentiality, Abstract, Registrar, Directory create/edit and CrudPanel. Keep `ConfirmDialog` and the temporary-password dialog as centered dialogs.</mark>
   - Acceptance: keyboard/focus tests pass; body scroll is restored after every close. <mark class="revision">Done: 186 tests pass across 26 files, including focus, Escape, scroll restoration, footer submission and `beforeForm` placement.</mark>

6. **C2. Tabs and feedback primitives** — <mark class="revision">done in `3fb71b4`.</mark>
   - <mark class="revision">Add a shared `Tabs` with `aria-controls`, one roving tab stop, arrows and Home/End; migrate teacher, workspace switcher, Directory, My thesis and Overview tabs.</mark>
   - <mark class="revision">Add a shared `ActionFeedback` for busy/error/success and notices, and use it on the migrated pages.</mark>
   - Acceptance: each tablist has `aria-controls`, one tab stop and arrow/Home/End tests. <mark class="revision">Done: 191 tests pass across 28 files, including ARIA, wrap-around, Home/End and feedback-state coverage.</mark>

### Phase D — Page decomposition

7. **D1. Directory split** — <mark class="revision">done in `cd7020d`.</mark>
   - <mark class="revision">Extract pure rules, filters, list table, create/edit drawers and account dialogs into `pages/directory/`.</mark>
   - <mark class="revision">Keep the page as the query and action-state orchestrator. Side drawers use the shared `Drawer`; the remaining centered dialogs keep the page-level scroll lock.</mark>
   - Acceptance: no behaviour change; the existing Directory tests pass; new unit tests cover extracted rules. <mark class="revision">Done: 197 tests pass across 29 files, including the new directory-rule suite; `make check` is green.</mark>

8. **D2. Topics split** — <mark class="revision">done in `2d089f6`.</mark>
   - <mark class="revision">Extract teacher/student views and the form, confidentiality and abstract drawers into `pages/tfe/topics/`.</mark>
   - <mark class="revision">Move form conversion and request-state helpers into typed modules with unit tests.</mark>
   - Acceptance: the route chunk is measured before and after; no lost actions. <mark class="revision">Done: 22.41→22.31 kB raw and 5.67→5.69 kB gzip; 202 tests pass across 31 files; `make check` is green.</mark>

9. **D3. Layout and Home split** — <mark class="revision">done in `5039c9a`.</mark>
   - <mark class="revision">Extract navigation, sidebar, topbar and the public/security shells; move Home derivation into `buildHomeView` and `useHomeView`.</mark>
   - <mark class="revision">Extract the Home task and state cards, and cover STUDENT, TEACHER, VICEDEAN and REGISTRAR in one selector test set.</mark>
   - Acceptance: shell tests pass; one Home task test set covers all scopes. <mark class="revision">Done: 204 tests pass across 32 files; shell and Home suites are green; `make check` passes.</mark>

10. **D4. Shared thesis panels** — <mark class="revision">done in `e38e488`.</mark>
    - <mark class="revision">Extract `ThesisWorkPanel`, `ThesisFactsPanel` and `ThesisStampsPanel` into one module reused by teacher and student detail.</mark>
    - <mark class="revision">Remove the duplicated `gradeLabel` and facts markup while preserving section ids and student-email visibility.</mark>
    - Acceptance: both thesis detail test suites pass; visual check at 390 and 1440 px. <mark class="revision">Done: 204 tests pass across 32 files; both detail suites and `make check` are green. Playwright now covers the detail views at 390 and 1440 px.</mark>

### Phase E — Size, style and translations

11. **E1. Lazy Markdown renderer and large drawers** — <mark class="revision">done in `8bc45b0`.</mark>
    - <mark class="revision">Defer `MarkdownRenderer` behind `MarkdownText`; keep `MathMarkdownText` lazy.</mark>
    - <mark class="revision">Lazy-load the Directory create/edit and Topics form/confidentiality/abstract drawers behind `Suspense`.</mark>
    - <mark class="revision">Record the measured route-chunk changes in `docs/product/bundle-performance-2026-11.md`.</mark>
    - <mark class="revision">Done: Directory 46.13→21.30 kB raw (10.28→5.96 kB gzip), Topics 22.31→14.88 kB (5.69→4.03 kB), and `MarkdownText` 118.74→1.13 kB with a 118.14 kB renderer loaded on demand.</mark>

12. **E2. CSS structure** — <mark class="revision">done in `2aa48a8`.</mark>
    - <mark class="revision">Split `styles.css` into tokens, base, shell, components, features and responsive files behind one `@layer` order.</mark>
    - <mark class="revision">Remove the legacy 299-line block after migrating the still-needed base declarations.</mark>
    - <mark class="revision">Keep global design tokens and no CSS-in-JS. Done: CSS 62.47→60.36 kB raw (12.01→11.70 kB gzip); 207 tests pass across 33 files. Playwright covers the layered layout at 390 and 1440 px.</mark>

13. **E3. Translation structure and locale size** — <mark class="revision">done in `94ae897`.</mark>
    - <mark class="revision">Split English and Catalan into `messages/{en,ca}/{shell,identity,tfe,foundation}.ts` with a merged catalogue per locale.</mark>
    - <mark class="revision">Replace every dynamic translation cast with typed maps in `i18n/labels.ts`; unknown statuses fall back to `status.unknown`.</mark>
    - <mark class="revision">Measured the i18n chunk at 151.03 kB raw / 40.38 kB gzip; each locale source is about 73–80 kB raw / 18–19 kB gzip. Loading only the active locale was deferred: it needs an async provider and adds a startup request, and both locales remain loaded.</mark>

14. **E4. Route-level error handling** — <mark class="revision">done in `0ad2012`.</mark>
    - <mark class="revision">Add `PageErrorBoundary` around the route outlet inside `Layout`, with retry and reload actions.</mark>
    - <mark class="revision">Key it by navigation so another route recovers; unit and shell integration tests assert the rail remains visible.</mark>
    - <mark class="revision">Done: 211 tests pass across 35 files; `make check` is green.</mark>

## 6. Priority

| Priority | Work | Impact | Effort | Risk |
|---|---|---|---|---|
| P0 | A2 query hooks and cache keys | Removes duplicate fetches and stale views | Medium | Low |
| P0 | A3 typed API cleanup | One API path, fewer error bugs | Medium | Low |
| P0 | B1 access/route manifest | Prevents nav/route drift as pages grow | Medium | Medium |
| P1 | C1 Drawer, C2 Tabs | Standard accessibility and less repetition | Medium | Low |
| P1 | D1 Directory split | Largest single maintainability win | Large | Medium |
| P1 | D2 Topics split | Second largest, high churn | Medium–large | Medium |
| P1 | A1 test factories | Makes all further refactors cheaper | Medium | Low |
| P2 | D3 Layout/Home split | Shell and landing maintainability | Medium | Medium |
| P2 | D4 thesis panels | Removes direct duplication | Small | Low |
| P2 | E1 lazy Markdown/drawers | Route-specific size reduction | Medium | Medium |
| P2 | E4 page error boundary | Better failure containment | Small | Low |
| P3 | E2 CSS layers | Long-term style maintenance | Medium | Medium |
| P3 | E3 translation split | Maintainability; optional size win | Medium | Medium |

## 7. Non-goals and guardrails

- Do not rewrite into microfrontends, Redux, Zustand or CSS-in-JS. TanStack Query plus local state is sufficient.
- Do not extend `CrudPanel` into TFE. It is a valid reference-data abstraction but would become a liability as a universal page builder.
- Do not lazy-load every small component. Measure the Markdown renderer and large drawers.
- Do not remove the legacy CSS block without visual regression coverage; some base declarations still matter.
- Keep route-level lazy loading, KaTeX lazy loading and the current cache headers.
- Do not change backend contracts for this refactor except the separate field-error-code proposal.
- Keep the existing accessibility and visual regression tests green at every step.

## 8. Definition of done

The refactor is complete when:

- Home no longer has a separate cache for every TFE endpoint;
- pages do not contain endpoint strings or manual response unwrapping;
- route, navigation and page-title metadata come from one manifest;
- drawers and tablists share one accessible implementation;
- Directory, Topics and Layout are decomposed into feature modules;
- tests use shared factories and a mock server rather than 93 URL stubs;
- the initial bundle has not regressed, and the performance document records the measured route-chunk changes;
- `make check` remains green after every committed step.

## 9. Final audit

<div class="revision">

### 9.1 Passed

- Home, Layout, Requests, Topics and My thesis share the typed TFE query layer.
- `routeMeta` drives route access, page titles and rail visibility.
- All tablists use `Tabs`; all side drawers use `Drawer`. `ConfirmDialog` and the temporary-password dialog remain intentionally centered.
- Directory, Topics and Layout are split into focused modules.
- The initial graph is **532.3 kB raw / 157.7 kB gzip** (entry plus i18n and JSX runtime), below the implemented route-splitting baseline of 545.7 / 159.9 and well below the original 857.3 / 236.3. CSS is 60.58 / 11.73 kB.
- The performance document records the deferred renderer and on-demand drawer measurements in §4.4.
- Final `make check`: <mark class="revision">214 frontend tests across 41 files</mark> and 139 backend tests pass, with lint, typecheck, API drift and builds green.
- <mark class="revision">Playwright with Chromium is installed locally and by the Debian bootstrap. `make visual` runs 14 checks across 7 scenarios at 390 and 1440 px and writes screenshots to `artifacts/visual/screens/`; it also asserts that no horizontal overflow is present.</mark>
- <mark class="revision">Post-audit A4 moved every page/component/auth endpoint into feature API modules. Pages and components now contain no direct `api.*` calls, no `/api/v1/...` strings and no manual response checks.</mark>
- <mark class="revision">Post-audit test cleanup removed every manual fetch branch. The suite now installs shared mock routes and fixtures through `src/test/http.ts`, `src/test/api.ts` and `src/test/fixtures.ts`; the TFE tests are split into feature files.</mark>

### 9.2 Remaining optional work

- Active-locale loading was measured and deferred; both locales still load at startup.
- The visual suite covers the main routes and the two large drawers; it does not yet compare screenshots against committed baselines.

</div>
