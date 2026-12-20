<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 10 | 2026-12-20 | Item 8: restrict rubric editing and creation to `SUPERUSER` only (remove `CLERK_ADMIN` edit access). | — |
| 9 | 2026-12-20 | Filed item 8: evaluation-scheme rubric editor `/admin/evaluation-schemes` is unreachable from the left rail or any in-app link for SUPERUSER/CLERK_ADMIN. | — |
| 8 | 2026-12-20 | Filed item 7: `/theses/{id}` “Registered stamps” shows “Recorded” instead of the upload/submission date for a submitted thesis. | — |
| 7 | 2026-12-20 | Filed item 6: uploaded files preserve original filenames; assess a standard automatically formed file title because long titles are inconvenient. | — |
| 6 | 2026-12-20 | Added to item 4: English "Private notice for the committee" should be Catalan "Informe privat pel tribunal". | — |
| 5 | 2026-12-20 | Filed item 5: teacher-profile rail counter/home-page review — counter for "Submissions to review", avoid "Committee participation" when unassigned, show pending submissions to review on `/`, and settle a general home-page composition policy. | — |
| 4 | 2026-12-20 | Filed item 4: `/submission-versions/{id}/exceptional-approval` UI/input review — spacing, explicit check ticks, required/optional marking, note/text-field policy, rubric 0–10 validation, and committee notice small-text treatment. | — |
| 3 | 2026-12-20 | Filed item 3: reconsider how VICEDEAN should find exceptional approval of an uploaded thesis. | — |
| 2 | 2026-12-20 | Filed item 2: Catalan submission terminology — English "Manuscript" should translate as "Memòria", and "Fitxer auxiliar" should be renamed "Material complementari". | — |
| 1 | 2026-12-20 | New document. Filed the nginx request-body limit inconsistency with the configured submission file limits. | — |

# bugs-001 — nginx request-body limit conflicts with submission file limits

- **Phase:** 3
- **Type:** Bug report
- **Status:** Open
- **Opened:** 2026-12-20
- **Reported by:** Project owner
- **Related:** [spec-002 §5.3](spec-002-submission-storage-files.md#53-limits-budgets-and-configuration); [UPCommons TFE manuscript-size study](../../product/manuscript-size-study-2026-12.md) §8; `deploy/nginx.conf`; `backend/config.py`; `.env.example`; `deploy/compose.yaml` ; `frontend/src/i18n/messages/ca/p35.ts`; `frontend/src/i18n/messages/ca/tfe.ts`; [terminology guide](../../guides/terminology.md) ; `frontend/src/pages/tfe/ThesisPage.tsx`; `frontend/src/pages/approver/ExceptionalApprovalPage.tsx`; `frontend/src/app/routeMeta.ts`; [human-verification fixtures](../../operations/human-verification-fixtures.md) ; `frontend/src/styles/features.css`; `frontend/src/styles/components.css`; `frontend/src/features/reviews/api.ts` ; `frontend/src/pages/HomePage.tsx`; `frontend/src/pages/home/useHomeView.ts`; `frontend/src/pages/home/homeView.ts`; `frontend/src/pages/home/HomeCards.tsx`; `frontend/src/components/layout/PrimaryNavigation.tsx`; `frontend/src/components/Layout.tsx`; [frontend style guide](../../guides/frontend-style-guide.md) ; `backend/modules/submissions/validation.py`; `backend/modules/submissions/models.py`; `backend/modules/submissions/service.py`; `backend/modules/dossier/service.py`; `frontend/src/pages/tfe/SubmissionPanel.tsx`; `frontend/src/pages/approver/ApproverReviewPage.tsx`; `frontend/src/pages/CommitteeDossierPage.tsx`; `frontend/src/pages/AccessLogPage.tsx` ; `frontend/src/pages/tfe/ThesisStampList.tsx`; `frontend/src/pages/tfe/ThesisPanels.tsx`; `frontend/src/i18n/messages/en/tfe.ts`; `frontend/src/i18n/messages/ca/tfe.ts` ; `frontend/src/pages/EvaluationSchemesPage.tsx`; `frontend/src/app/routes.tsx`; `frontend/src/i18n/messages/en/p33.ts`; `frontend/src/i18n/messages/ca/p33.ts`
- **Applied:** —
- **Verification:** —

## Original report

1. **nginx rejects uploads allowed by the configured submission limits** — deployment operator / student; submission upload through the reverse proxy.
   - Expected: nginx accepts a submission multipart request up to the combined configured manuscript and auxiliary limits plus multipart overhead, so the API's per-file validation and `413 SUBMISSION_FILE_TOO_LARGE` behavior apply consistently through the deployed stack.
   - Actual: `deploy/nginx.conf` sets `client_max_body_size 100m;` (104,857,600 bytes). The API defaults allow `submission_manuscript_max_bytes = 250_000_000` and `submission_auxiliary_max_bytes = 1_000_000_000`, and both parts are sent in one multipart request. Any request over 100 MiB is rejected by nginx before reaching the API, so the configured limits are unreachable through the proxy.
   - Context: detected while reviewing the UPCommons manuscript-size study. `deploy/nginx.conf:22` caps the whole request body while `backend/config.py:81-82`, `.env.example:74-75`, `deploy/compose.yaml:29-30`, and `docs/delivery/phase-3/spec-002-submission-storage-files.md` §5.3 configure the API limits. Even a manuscript below the nginx cap can fail when an auxiliary file is included.
2. **Catalan submission file terminology** — student/teacher UI and copy review; submission upload, review, dossier, and related file labels.
   - Expected: the English UI label **Manuscript** is translated as **Memòria** in Catalan (not "Manuscrit"), and **Fitxer auxiliar** is renamed **Material complementari** across the Catalan submission, file-kind, field, help, and error copy.
   - Actual: `frontend/src/i18n/messages/ca/p35.ts` uses `Manuscrit` for `p35.common.kind.MANUSCRIPT`, `p35.submission.manuscript`, `field.manuscript`, and `field.expected_active_version_id.manuscript`, and uses `Fitxer auxiliar` (also `fitxer auxiliar` and `arxiu auxiliar`) for `p35.common.kind.AUXILIARY`, `p35.submission.auxiliary`, `field.auxiliary`, `field.expected_active_version_id.auxiliary`, submission descriptions, and validation copy. `frontend/src/i18n/messages/ca/tfe.ts` also uses `manuscrit` in `tfe.myThesis.forkNotApproved`.
   - Context: the English catalogue uses **Manuscript** and **Auxiliary file**; the requested Catalan labels are **Memòria** and **Material complementari**. Internal code/API/database identifiers (`MANUSCRIPT`, `AUXILIARY`, `manuscript`, `auxiliary`) remain unchanged.
3. **VICEDEAN exceptional-approval discoverability** — reconsider how the VICEDEAN should find and open exceptional approval for an uploaded thesis.
   - Expected: the VICEDEAN should have a clear, discoverable path to exceptional approval for eligible uploaded theses, rather than needing to know that the action is hidden on a particular thesis detail page.
   - Actual: the only entry point is the **"Aprovació excepcional" / "Exceptional approval"** link on the thesis detail page (`frontend/src/pages/tfe/ThesisPage.tsx`), shown only when the latest attempt is `UNDER_REVIEW` or `EXPIRED` and the submission is `OPEN`; the destination route `/submission-versions/:versionId/exceptional-approval` is VICEDEAN-only (`frontend/src/app/routeMeta.ts`). There is no VICEDEAN queue, navigation entry, or Overview/Committee-defence row action for eligible submissions. `/approver/submissions` is scoped to the current approver (`teacher1` for the `submission-review` fixture), so VICEDEAN sees an empty queue and no exceptional-approval action. For `submission-review`, the API data does meet the thesis-page conditions (attempt `UNDER_REVIEW`, submission `OPEN`, active v2), but the fixture catalogue does not direct the tester to Overview → Theses → thesis detail, making the surface effectively hidden.
   - Context: reconsider whether VICEDEAN should have a dedicated queue/navigation entry listing eligible submissions, explicit row actions in Overview/Committee-defence, or whether the thesis-page link remains the intended surface with clearer navigation and fixture-catalogue guidance. The chosen entry point should be covered by frontend tests for the `submission-review` fixture.
4. **Exceptional-approval page UI and input review** — `/submission-versions/{id}/exceptional-approval`; VICEDEAN exceptional-approval page layout, form semantics, validation, and copy.
   - Affected surface: `frontend/src/pages/approver/ExceptionalApprovalPage.tsx`, with copy in `frontend/src/i18n/messages/{ca,en}/p35.ts` and shared form/layout styles.
   - Reported issues:
     1. **Element spacing** does not follow the general UI spacing rules used elsewhere in the application.
     2. **Plagiarism and format checks require an explicit tick** — missing declarations must be explicitly acknowledged/confirmed rather than relying only on a displayed outcome and notes field.
     3. **Optional and mandatory fields are not marked in a standard way** — settle a global standard for required/optional field marking and apply it consistently across the application, including this page.
     4. **Small note fields do not need long text** — review text fields across the application and settle a general policy for short text, multiline/textarea, and long-form content, lengths, and hints.
     5. **Rubric marks must be checked in the 0–10 value range** — enforce and validate the numeric range and precision consistently in the form and submission handling.
     6. **Committee notice should be treated as a small text (not a string)** — apply the agreed small-text field/content treatment to the private notice for the committee rather than treating it as a plain string.
     7. **Catalan wording for the committee notice** — English **Private notice for the committee** should be translated as **Informe privat pel tribunal**, with related Catalan notice copy using **informe privat** consistently.
5. **Teacher-profile navigation and home-page composition** — teacher role; rail menu and `/` home page.
   - Reported issues:
     1. **“Submissions to review” in the rail menu requires a counter** — the teacher rail item links to `/approver/submissions` without showing the pending count, unlike other rail items that display `nav-count`.
     2. **`/` shows “Committee participation” even when no committee participation is assigned** — the home page should not present that card for a teacher with no active committee assignment.
     3. **`/` does not show pending submissions to review** — a teacher with submissions awaiting review sees no home-page task/indicator for them.
     4. **Settle a general policy for how `/` pages must be composed** — define what the home page shows per role/state (pending actions, participation cards, counters, context, empty states, ordering, and when cards are hidden) and apply it consistently.
6. **Uploaded file titles and automatic standard title assessment** — uploaded submission files; student, approver, committee, and access-log file surfaces.
   - Expected/question: assess whether uploaded files should receive a standard automatically formed title instead of preserving and displaying the original client filename, because long original titles are inconvenient in lists, review screens, dossiers, and downloads.
   - Actual: `normalize_filename` reduces a client filename to a safe basename up to 255 characters, and `FileObject.original_filename` stores and preserves that original name. The UI displays `original_filename` directly in upload/history, approver review, exceptional approval, committee dossier, and access-log surfaces, and uses it as the download filename (`Content-Disposition`). There is no standard automatic display-title convention, and long names can disrupt layouts and readability.
   - Context: assess the possible title policy and its side effects before implementation: source fields for an automatic title (for example thesis/reference, student, call/term, attempt, version, file kind, and extension), format, maximum length and truncation, separators and localization, collisions/uniqueness, preserving the original filename as provenance/audit metadata, whether the title is presentation-only or changes `original_filename`, and effects on downloads, access logs, API schemas, fixtures, volume data, and tests.
7. **Submitted thesis stamp shows “Recorded” instead of upload/submission date** — `/theses/{id}` → **Registered stamps** panel; submitted thesis.
   - Expected: the **Submission** stamp displays the actual upload/submission date/time, formatted consistently with the other stamps, instead of a generic “Recorded” / “Registrat” label.
   - Actual: `ThesisStampList` sets the submission stamp `when` to `t("tfe.thesis.stampRecorded")` (`"Recorded"` / `"Registrat"`) whenever `submissionRecorded` is true (`UNDER_REVIEW`, `APPROVED_FOR_DEFENCE`, or `DEFENDED`), so the right-hand stamp slot renders the generic word rather than the upload date. `ThesisAttemptHistoryRead.submitted_at` is available from the API but is not used for this stamp. The issue appears on `/theses/{id}` and the shared stamps panel used by the student workspace.
   - Context: reproduce with a submitted thesis such as the `submission-review` fixture; use the relevant attempt’s submission timestamp (and handle missing timestamps safely), add regression coverage for the stamp display, and clean up the now-unused generic stamp copy if appropriate.
<mark class="revision">8. **Evaluation-scheme rubric editor has no left-rail or in-app entry, and rubric editing must be SUPERUSER-only** — `SUPERUSER` (edit/create) and route access currently `SUPERUSER`/`CLERK_ADMIN`; `/admin/evaluation-schemes`.</mark>
<mark class="revision">   - Expected: only `SUPERUSER` can edit and create/set new rubrics/evaluation schemes. A `SUPERUSER` can reach the evaluation-scheme/rubric editor from the left rail (under the Administration sections) or another visible in-app link, without needing to know the URL. `CLERK_ADMIN` and all other roles must not be able to edit, create, or activate rubrics.</mark>
<mark class="revision">   - Actual: `/admin/evaluation-schemes` is registered in `routes.tsx` and `routeMeta.ts` (with unused `nav` metadata in the `admin` group and route access for `SUPERUSER`/`CLERK_ADMIN`), and its translation keys exist (`nav.evaluationSchemes`, `p33.schemes.title`), but `PrimaryNavigation.tsx` never renders the entry. The admin rail shows Directory, Reference, Outbox, People policy, Slots, Settings, and (for superusers) API docs only; no other page links to the editor, so users can edit rubrics only by entering `/admin/evaluation-schemes` directly or via the API. In addition, `CLERK_ADMIN` currently holds `EVALUATION_SCHEME_WRITE` and editor route access, contrary to the required SUPERUSER-only rubric policy.</mark>
<mark class="revision">   - Context: confirmed while checking who can edit rubrics. Restrict `EVALUATION_SCHEME_WRITE` and `/admin/evaluation-schemes` editor access to `SUPERUSER` only, update the route/nav metadata, and add the rail entry for `SUPERUSER` with localized labels and frontend navigation tests, verifying active-route highlighting and compact rail behavior.</mark>

## Assessment

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | S | `client_max_body_size 100m` applies to the whole multipart body, while the API defaults permit 250 MB manuscript plus 1 GB auxiliary in one request |
| 2 | Confirmed | S | Catalan catalogue uses `Manuscrit` for English `Manuscript` and `Fitxer auxiliar`/`arxiu auxiliar` for auxiliary material across submission, file-kind, field, help, and error copy; no fix applied |
| 3 | Confirmed | M pending decision | VICEDEAN exceptional approval is reachable only from the thesis detail page; no VICEDEAN queue/nav entry or Overview/Committee-defence row action exists; the `submission-review` fixture meets the data conditions but has no catalogue guidance; UX/workflow decision needed |
| 4 | Confirmed — review required | M | Exceptional-approval page has six reported UI/input issues: element spacing, explicit check acknowledgement ticks, required/optional marking standard, note/text-field policy, rubric 0–10 validation, and committee notice small-text treatment, plus Catalan wording for **Informe privat pel tribunal**; no fix applied |
| 5 | Confirmed — policy review required | M | Teacher rail “Submissions to review” has no counter; home `/` always shows “Committee participation” for teachers regardless of active committee assignments, omits pending approver submissions, and lacks a general role/state composition policy; no fix applied |
| 6 | Confirmed — assessment required | M | Uploaded files preserve and display `FileObject.original_filename` (safe basename up to 255 chars) with no standard automatic title convention; long filenames can be inconvenient across lists, review/dossier surfaces, downloads, and access logs; assess automatic title policy and compatibility impact |
| 7 | Confirmed | S | Submission stamp hard-codes `"Recorded"`/`"Registrat"` instead of using the attempt’s `submitted_at` timestamp; `/theses/{id}` Registered stamps shows generic text for a submitted thesis; no fix applied |
| <mark class="revision">8</mark> | <mark class="revision">Confirmed — policy correction required</mark> | <mark class="revision">S</mark> | <mark class="revision">`/admin/evaluation-schemes` has route metadata and labels for `admin`/`SUPERUSER`/`CLERK_ADMIN` but no left-rail entry or any in-app link; only `SUPERUSER` may edit/create rubrics, yet `CLERK_ADMIN` currently has `EVALUATION_SCHEME_WRITE` and editor route access; no fix applied</mark> |

### 1. nginx rejects uploads allowed by the configured submission limits

**Confirmed.** `deploy/nginx.conf:22` sets `client_max_body_size 100m;` on the site serving `/api/`. The submission endpoint accepts one multipart request with a mandatory `manuscript` part and optional `auxiliary` part, enforcing limits per file. With the current API defaults, a valid request can be up to approximately 1.25 GB plus multipart overhead; nginx rejects it at 100 MiB first. The frontend/nginx serves API requests only through this proxy in the Compose deployment, so the API's larger defaults cannot be exercised there. The fast test suite calls the application directly and does not catch this proxy/API mismatch.

**Fix.** Align the nginx request-body allowance with the effective submission limits so it exceeds `submission_manuscript_max_bytes + submission_auxiliary_max_bytes` plus multipart overhead. For the current defaults this requires at least roughly 1.25 GB; for the proposed 100 MB manuscript + 1 GB auxiliary pair, at least roughly 1.1 GB (for example `client_max_body_size 1200m;`). Alternatively, reduce the configured API limits to fit the proxy limit, but the proxy must not silently be tighter than the API's configured per-file limits. Add configuration/deployment verification that guards the nginx limit against the chosen API limits, and update the operations/runbook or study reference when the final limit pair is settled.

### 2. Catalan submission file terminology

**Confirmed.** `frontend/src/i18n/messages/ca/p35.ts` translates the English `Manuscript` label and field copy as `Manuscrit`/`manuscrit`, including `p35.common.kind.MANUSCRIPT`, `p35.submission.manuscript`, `p35.submission.manuscriptRequired`, `field.manuscript`, and `field.expected_active_version_id.manuscript`; `frontend/src/i18n/messages/ca/tfe.ts` uses `manuscrit` in `tfe.myThesis.forkNotApproved`. For auxiliary submission material the same catalogue uses `Fitxer auxiliar` and `fitxer auxiliar`/`arxiu auxiliar` in file-kind, field, upload-description, and validation strings. The requested Catalan copy is **Memòria** for English **Manuscript** and **Material complementari** instead of **Fitxer auxiliar**.

**Fix.** Replace Catalan user-facing `Manuscrit`/`manuscrit` with `Memòria`/`memòria` wherever it translates English `Manuscript`, and replace `Fitxer auxiliar`/`fitxer auxiliar`/`arxiu auxiliar` with `Material complementari`/`material complementari` for the auxiliary submission material. Keep internal identifiers (`MANUSCRIPT`, `AUXILIARY`, `manuscript`, `auxiliary`) stable. Update affected frontend copy tests and record the accepted labels in the terminology register.

### 3. Reconsider how VICEDEAN should find exceptional approval of an uploaded thesis

**Confirmed.** `ExceptionalApprovalPage` (`frontend/src/pages/approver/ExceptionalApprovalPage.tsx`) and the VICEDEAN-only route `/submission-versions/:versionId/exceptional-approval` exist, and the thesis detail page renders the link when `isVice` is true, the latest attempt is `UNDER_REVIEW` or `EXPIRED`, and the current submission is `OPEN` with an active version. However, the approver queue is current-approver-scoped and returns nothing for VICEDEAN in the `submission-review` fixture; the scenario has no committee, and the fixture catalogue does not mention the VICEDEAN path. A tester using the `vice` account must go to Overview → Theses → `[HV submission-review] Single-degree thesis` to find the link, which is not an obvious administrative workflow.

**Reconsideration.** Decide the intended VICEDEAN workflow: add a dedicated eligible-submissions queue or navigation entry, add an explicit action in Overview/Committee-defence rows, or retain the thesis-detail entry and make the navigation and fixture catalogue explicit. Implement the chosen option with frontend/backend tests covering the `submission-review` fixture, and update the catalogue and `routeMeta`/navigation documentation.

### 4. Exceptional-approval page UI, inputs, and validation review

**Confirmed — review required.** The exceptional-approval route uses `ExceptionalApprovalPage` with several nested panels and ad-hoc field layouts rather than one consistent form layout. Missing check declarations render cards with the outcome as static text plus an optional notes textarea, with no explicit acknowledgement control. The reason field is marked `required` in HTML, the private notice label says "optional", and other fields have no uniform required/optional marker. Textfields use differing textarea limits (`maxLength` 2000 for check notes/reason, 1000 for notice) and some values are rendered as plain strings. Rubric inputs advertise `min=0`, `max=10`, `step=0.01` and submit parsing checks 0–10/two decimals, but the form does not provide a consistent field-level validation standard. The reusable committee notice is displayed as plain paragraph text while the new notice uses a textarea. English `p35.approver.noticeTitle` is "Private notice for the committee", while Catalan currently uses "Avís privat per al tribunal" and related strings use "Avís privat" (`p35.approver.notice`, `noticeKicker`, `noticeDescription`, `noticePlaceholder`, `noticeSaved`, `noticeCleared`, `noticeFailed`, `noticeFrozen`, exceptional reusable/new notice, dossier private notice, and `field.private_notice`).

**Fix / decisions.** (1) Align spacing and structure with the frontend style guide and shared form/panel primitives; add visual coverage. (2) Replace implicit missing-check outcomes with explicit affirmative acknowledgement ticks/confirmation controls and validation. (3) Settle and document a global required/optional field-marking standard and apply it across the application, including this page. (4) Review all application text fields and define a general policy for short text, multiline text, limits, hints, and validation; apply it to these note fields. (5) Enforce and test rubric scores in 0–10 with the agreed decimal precision and localized field errors. (6) Apply the agreed small-text field/content treatment to the committee/private notice consistently for new and reusable notices, rather than treating it as a plain string. (7) Change the Catalan label for English **Private notice for the committee** to **Informe privat pel tribunal** and update related Catalan notice copy to **informe privat** consistently, with tests and terminology-register entry.

### 5. Teacher-profile navigation counter and home-page composition review

**Confirmed — policy review required.** `PrimaryNavigation` renders the `nav.approverQueue` (“Submissions to review” / “Lliuraments per revisar”) link without a `nav-count`, while other rail items show counters from backend totals; `Layout` does not query the approver-queue total for the rail. On `/`, `HomePage` derives `hasStaffDefence` from staff roles including `TEACHER` and always renders the “Committee participation” card with `/my-defence`, even when the teacher has no active committee participation. `useHomeView`/`buildHomeView` do not query `/api/v1/approver/submissions` or include pending-review tasks, so a teacher's pending submissions are not shown on `/`. The home composition rules are currently implicit and vary by role/state.

**Fix / decisions.** (1) Add a pending approver-queue counter to the “Submissions to review” rail item using the existing approver-queue total pattern, with tests and visual coverage. (2) Show the “Committee participation” home card only when the teacher has actual committee participation, or replace it with the agreed empty-state guidance. (3) Query pending approver submissions on `/` and surface them in the home pending-actions/task model with the appropriate action link and count. (4) Settle and document a general `/` composition policy in the frontend style guide: role/state-specific tasks and counters, when participation/context cards appear, ordering, empty states, and hiding irrelevant cards; cover it with frontend and visual tests.

### 6. Uploaded file title convention assessment

**Confirmed — assessment required.** `FileObject.original_filename` is the normalized client basename (maximum 255 characters) and is preserved and shown across submission history, approver review, exceptional approval, dossier, and access-log views; downloads also use it as the filename. Long original titles can make tables, file lists, and download names unwieldy, and there is no consistent automatically composed display title.

**Assessment / decision needed.** Evaluate and document a standard automatic file-title policy before changing behavior: choose deterministic source fields (for example thesis title/reference, student, call/term, attempt, version, file kind, and extension), define format, separators, maximum length/truncation, collision handling, and localization; decide whether the original filename remains stored for provenance and audit and whether the automatic title is presentation-only or replaces the stored/download filename; identify effects on download `Content-Disposition`, access logs, API schemas, fixtures, volume data, and tests.

### 7. Submitted thesis stamp date display

**Confirmed.** In `ThesisStampList`, the `submission` stamp branch uses `when: t("tfe.thesis.stampRecorded")`, rendering “Recorded” / “Registrat” whenever the enrolment status is `UNDER_REVIEW`, `APPROVED_FOR_DEFENCE`, or `DEFENDED`. The API exposes `submitted_at` on each `ThesisAttemptHistoryRead`, so the actual upload/submission timestamp is available for display and formatting alongside the other stamps.

**Fix.** Render the relevant attempt’s `submitted_at` in the submission stamp using the shared school-date/time formatter (with a safe fallback if absent), instead of the generic recorded label; align the selected attempt with the current submission/status logic, update `ThesisDetail`/stamp tests for submitted states, and remove or reuse the obsolete `tfe.thesis.stampRecorded` copy as appropriate.

### 8. Evaluation-scheme rubric editor missing from navigation

<mark class="revision">**Confirmed — policy correction required.** The rubric editor route `/admin/evaluation-schemes` exists (`routes.tsx`, `EvaluationSchemesPage.tsx`) and `routeMeta.ts` declares `access: ["SUPERUSER", "CLERK_ADMIN"]` plus `nav: { group: "admin", labelKey: "nav.evaluationSchemes", roles: ["SUPERUSER", "CLERK_ADMIN"] }`. However, `PrimaryNavigation.tsx` has no link to it in any of its admin groups, and no page or component links to `/admin/evaluation-schemes`. Only `SUPERUSER` and `CLERK_ADMIN` can currently edit rubrics (`EVALUATION_SCHEME_WRITE`), so those users currently need the direct URL or API. The required policy is that **only `SUPERUSER` can edit and create/set new rubrics**; `CLERK_ADMIN` must not retain rubric write or editor access.</mark>

<mark class="revision">**Fix.** Restrict rubric/evaluation-scheme creation, editing, and activation to `SUPERUSER` only: remove `EVALUATION_SCHEME_WRITE` from `CLERK_ADMIN` (and keep it only via the superuser all-permissions grant), restrict `/admin/evaluation-schemes` access and nav metadata to `SUPERUSER`, and reject non-superuser write attempts with tests. Add an **Evaluation schemes / Esquemes d'avaluació** link to the administration rail for `SUPERUSER` only, using the existing `nav.evaluationSchemes` label and active-route behavior (including compact rail), and add frontend/backend tests covering SUPERUSER editing and navigation, absence for `CLERK_ADMIN` and other roles, and routing to the page.</mark>

## Implementation order

1. Decide the final manuscript/auxiliary limits (including whether to adopt the 100 MB manuscript recommendation).
2. Set `client_max_body_size` in `deploy/nginx.conf` above the combined limit plus multipart overhead.
3. Add verification for the proxy/API limit relationship and update the affected deployment documentation.
4. Replace Catalan `Manuscrit`/`manuscrit` with `Memòria`/`memòria` wherever it translates English `Manuscript`.
5. Rename Catalan `Fitxer auxiliar`/`fitxer auxiliar`/`arxiu auxiliar` to `Material complementari`/`material complementari`, update the affected frontend tests, and record the labels in the terminology register.
6. Decide the discoverable VICEDEAN exceptional-approval workflow (queue/nav entry, row action, or explicit thesis-page navigation) and document the decision.
7. Implement the chosen entry point with tests for the `submission-review` fixture and update the fixture catalogue and navigation guidance.
8. Align the exceptional-approval page spacing/layout and form structure with the shared style guide and visual checks.
9. Add explicit plagiarism/format acknowledgement ticks, settle and apply the global required/optional field-marking standard, and define the application text-field/note policy.
10. Enforce and test rubric 0–10 validation and apply the agreed committee-notice small-text treatment. Use **Informe privat pel tribunal** for the Catalan translation of **Private notice for the committee** and align related notice copy.
11. Add the pending counter to the teacher “Submissions to review” rail item and cover it in frontend tests.
12. Hide or conditionally render the “Committee participation” home card when no committee participation is assigned, and show pending submissions to review on `/`.
13. Document and apply the general home-page composition policy across roles/states, with frontend and visual test coverage.
14. Assess and decide the automatic standard uploaded-file title policy, including original-filename provenance and effects on downloads, access logs, API schemas, fixtures, volume data, and tests.
15. If adopted, implement the automatic title convention across upload, review, dossier, access-log, download, fixture, and volume surfaces with tests; otherwise record the decision to retain original filenames.
16. Replace the generic submission-stamp “Recorded” label with the formatted upload/submission date from the attempt history, and add regression coverage on `/theses/{id}` and the shared stamps panel.
<mark class="revision">17. Restrict rubric editing/creation and `/admin/evaluation-schemes` editor access to `SUPERUSER` only (remove `CLERK_ADMIN` write/editor access), add the evaluation-schemes/rubric editor link to the left rail for `SUPERUSER`, and add tests for role visibility, forbidden writes, and routing.</mark>

## Resolution

| # | Commit | Result |
|---|---|---|
| 1 | — | Open — no fix applied |
| 2 | — | Open — no fix applied |
| 3 | — | Open — no fix applied |
| 4 | — | Open — no fix applied |
| 5 | — | Open — no fix applied |
| 6 | — | Open — assessment required; no fix applied |
| 7 | — | Open — no fix applied |
| <mark class="revision">8</mark> | <mark class="revision">—</mark> | <mark class="revision">Open — no fix applied</mark> |

**Verification:** —

## Follow-ups

- Related decision: [UPCommons TFE manuscript-size study](../../product/manuscript-size-study-2026-12.md) §7–§8; any adopted limit change must update nginx and API configuration together.
- Item 2 terminology: update `frontend/src/i18n/messages/ca/p35.ts`, `frontend/src/i18n/messages/ca/tfe.ts`, affected frontend tests, and [the terminology guide](../../guides/terminology.md) together; keep internal file-kind identifiers unchanged.
- Item 3 discoverability: cover the chosen VICEDEAN entry point in frontend tests using the `submission-review` fixture and document it in [human-verification-fixtures.md](../../operations/human-verification-fixtures.md) §4.12; do not expose an exceptional-approval entry to non-`VICEDEAN` roles.
- Item 4 exceptional-approval UI/input policy: update `ExceptionalApprovalPage.tsx`, shared form styles, translation catalogues, and frontend/visual tests; coordinate the global required/optional marking and text-field policy in the frontend style guide. Update Catalan private-notice strings (`frontend/src/i18n/messages/ca/p35.ts`) to **Informe privat pel tribunal** and the corresponding terminology register entry.
- Item 5 teacher profile home/rail: update `PrimaryNavigation.tsx`, `Layout.tsx`, `HomePage.tsx`, `useHomeView.ts`, `homeView.ts` and their frontend/visual tests; document the general home-page composition policy in the frontend style guide and coordinate with the existing rail counter patterns.
- Item 6 automatic file title: assess the standard title format and decide whether to keep `original_filename` solely as provenance or add a separate display/download title; coordinate API/OpenAPI, download responses, access-log rows, P2.9/volume fixtures, and tests before implementation.
- Item 7 submitted stamp: update `ThesisStampList.tsx` to use the attempt’s formatted `submitted_at`, cover submitted states in `ThesisDetail`/shared stamp tests, and tidy `stampRecorded` copy in both locales.
<mark class="revision">- Item 8 evaluation-scheme navigation and access: restrict rubric editing/creation to `SUPERUSER` only by removing `EVALUATION_SCHEME_WRITE` from `CLERK_ADMIN` and limiting `/admin/evaluation-schemes` route/nav access to `SUPERUSER`; render the `nav.evaluationSchemes` entry in `PrimaryNavigation.tsx`/`Layout.tsx` for `SUPERUSER`, verify compact rail and active state, and add backend/frontend tests for allowed SUPERUSER editing and denied `CLERK_ADMIN` writes.</mark>
