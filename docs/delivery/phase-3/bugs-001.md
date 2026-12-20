<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 3 | 2026-12-20 | Filed item 3: reconsider how VICEDEAN should find exceptional approval of an uploaded thesis. | — |
| 2 | 2026-12-20 | Filed item 2: Catalan submission terminology — English "Manuscript" should translate as "Memòria", and "Fitxer auxiliar" should be renamed "Material complementari". | — |
| 1 | 2026-12-20 | New document. Filed the nginx request-body limit inconsistency with the configured submission file limits. | — |

# bugs-001 — nginx request-body limit conflicts with submission file limits

- **Phase:** 3
- **Type:** Bug report
- **Status:** Open
- **Opened:** 2026-12-20
- **Reported by:** Project owner
- **Related:** [spec-002 §5.3](spec-002-submission-storage-files.md#53-limits-budgets-and-configuration); [UPCommons TFE manuscript-size study](../../product/manuscript-size-study-2026-12.md) §8; `deploy/nginx.conf`; `backend/config.py`; `.env.example`; `deploy/compose.yaml` ; `frontend/src/i18n/messages/ca/p35.ts`; `frontend/src/i18n/messages/ca/tfe.ts`; [terminology guide](../../guides/terminology.md) <mark class="revision">; `frontend/src/pages/tfe/ThesisPage.tsx`; `frontend/src/pages/approver/ExceptionalApprovalPage.tsx`; `frontend/src/app/routeMeta.ts`; [human-verification fixtures](../../operations/human-verification-fixtures.md)</mark>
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
3. <mark class="revision">**VICEDEAN exceptional-approval discoverability** — reconsider how the VICEDEAN should find and open exceptional approval for an uploaded thesis.</mark>
   - <mark class="revision">Expected: the VICEDEAN should have a clear, discoverable path to exceptional approval for eligible uploaded theses, rather than needing to know that the action is hidden on a particular thesis detail page.</mark>
   - <mark class="revision">Actual: the only entry point is the **"Aprovació excepcional" / "Exceptional approval"** link on the thesis detail page (`frontend/src/pages/tfe/ThesisPage.tsx`), shown only when the latest attempt is `UNDER_REVIEW` or `EXPIRED` and the submission is `OPEN`; the destination route `/submission-versions/:versionId/exceptional-approval` is VICEDEAN-only (`frontend/src/app/routeMeta.ts`). There is no VICEDEAN queue, navigation entry, or Overview/Committee-defence row action for eligible submissions. `/approver/submissions` is scoped to the current approver (`teacher1` for the `submission-review` fixture), so VICEDEAN sees an empty queue and no exceptional-approval action. For `submission-review`, the API data does meet the thesis-page conditions (attempt `UNDER_REVIEW`, submission `OPEN`, active v2), but the fixture catalogue does not direct the tester to Overview → Theses → thesis detail, making the surface effectively hidden.</mark>
   - <mark class="revision">Context: reconsider whether VICEDEAN should have a dedicated queue/navigation entry listing eligible submissions, explicit row actions in Overview/Committee-defence, or whether the thesis-page link remains the intended surface with clearer navigation and fixture-catalogue guidance. The chosen entry point should be covered by frontend tests for the `submission-review` fixture.</mark>

## Assessment

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | S | `client_max_body_size 100m` applies to the whole multipart body, while the API defaults permit 250 MB manuscript plus 1 GB auxiliary in one request |
| 2 | Confirmed | S | Catalan catalogue uses `Manuscrit` for English `Manuscript` and `Fitxer auxiliar`/`arxiu auxiliar` for auxiliary material across submission, file-kind, field, help, and error copy; no fix applied |
| <mark class="revision">3</mark> | <mark class="revision">Confirmed</mark> | <mark class="revision">M pending decision</mark> | <mark class="revision">VICEDEAN exceptional approval is reachable only from the thesis detail page; no VICEDEAN queue/nav entry or Overview/Committee-defence row action exists; the `submission-review` fixture meets the data conditions but has no catalogue guidance; UX/workflow decision needed</mark> |

### 1. nginx rejects uploads allowed by the configured submission limits

**Confirmed.** `deploy/nginx.conf:22` sets `client_max_body_size 100m;` on the site serving `/api/`. The submission endpoint accepts one multipart request with a mandatory `manuscript` part and optional `auxiliary` part, enforcing limits per file. With the current API defaults, a valid request can be up to approximately 1.25 GB plus multipart overhead; nginx rejects it at 100 MiB first. The frontend/nginx serves API requests only through this proxy in the Compose deployment, so the API's larger defaults cannot be exercised there. The fast test suite calls the application directly and does not catch this proxy/API mismatch.

**Fix.** Align the nginx request-body allowance with the effective submission limits so it exceeds `submission_manuscript_max_bytes + submission_auxiliary_max_bytes` plus multipart overhead. For the current defaults this requires at least roughly 1.25 GB; for the proposed 100 MB manuscript + 1 GB auxiliary pair, at least roughly 1.1 GB (for example `client_max_body_size 1200m;`). Alternatively, reduce the configured API limits to fit the proxy limit, but the proxy must not silently be tighter than the API's configured per-file limits. Add configuration/deployment verification that guards the nginx limit against the chosen API limits, and update the operations/runbook or study reference when the final limit pair is settled.

### 2. Catalan submission file terminology

**Confirmed.** `frontend/src/i18n/messages/ca/p35.ts` translates the English `Manuscript` label and field copy as `Manuscrit`/`manuscrit`, including `p35.common.kind.MANUSCRIPT`, `p35.submission.manuscript`, `p35.submission.manuscriptRequired`, `field.manuscript`, and `field.expected_active_version_id.manuscript`; `frontend/src/i18n/messages/ca/tfe.ts` uses `manuscrit` in `tfe.myThesis.forkNotApproved`. For auxiliary submission material the same catalogue uses `Fitxer auxiliar` and `fitxer auxiliar`/`arxiu auxiliar` in file-kind, field, upload-description, and validation strings. The requested Catalan copy is **Memòria** for English **Manuscript** and **Material complementari** instead of **Fitxer auxiliar**.

**Fix.** Replace Catalan user-facing `Manuscrit`/`manuscrit` with `Memòria`/`memòria` wherever it translates English `Manuscript`, and replace `Fitxer auxiliar`/`fitxer auxiliar`/`arxiu auxiliar` with `Material complementari`/`material complementari` for the auxiliary submission material. Keep internal identifiers (`MANUSCRIPT`, `AUXILIARY`, `manuscript`, `auxiliary`) stable. Update affected frontend copy tests and record the accepted labels in the terminology register.

### <mark class="revision">3. Reconsider how VICEDEAN should find exceptional approval of an uploaded thesis</mark>

<mark class="revision">**Confirmed.** `ExceptionalApprovalPage` (`frontend/src/pages/approver/ExceptionalApprovalPage.tsx`) and the VICEDEAN-only route `/submission-versions/:versionId/exceptional-approval` exist, and the thesis detail page renders the link when `isVice` is true, the latest attempt is `UNDER_REVIEW` or `EXPIRED`, and the current submission is `OPEN` with an active version. However, the approver queue is current-approver-scoped and returns nothing for VICEDEAN in the `submission-review` fixture; the scenario has no committee, and the fixture catalogue does not mention the VICEDEAN path. A tester using the `vice` account must go to Overview → Theses → `[HV submission-review] Single-degree thesis` to find the link, which is not an obvious administrative workflow.</mark>

<mark class="revision">**Reconsideration.** Decide the intended VICEDEAN workflow: add a dedicated eligible-submissions queue or navigation entry, add an explicit action in Overview/Committee-defence rows, or retain the thesis-detail entry and make the navigation and fixture catalogue explicit. Implement the chosen option with frontend/backend tests covering the `submission-review` fixture, and update the catalogue and `routeMeta`/navigation documentation.</mark>

## Implementation order

1. Decide the final manuscript/auxiliary limits (including whether to adopt the 100 MB manuscript recommendation).
2. Set `client_max_body_size` in `deploy/nginx.conf` above the combined limit plus multipart overhead.
3. Add verification for the proxy/API limit relationship and update the affected deployment documentation.
4. Replace Catalan `Manuscrit`/`manuscrit` with `Memòria`/`memòria` wherever it translates English `Manuscript`.
5. Rename Catalan `Fitxer auxiliar`/`fitxer auxiliar`/`arxiu auxiliar` to `Material complementari`/`material complementari`, update the affected frontend tests, and record the labels in the terminology register.
6. <mark class="revision">Decide the discoverable VICEDEAN exceptional-approval workflow (queue/nav entry, row action, or explicit thesis-page navigation) and document the decision.</mark>
7. <mark class="revision">Implement the chosen entry point with tests for the `submission-review` fixture and update the fixture catalogue and navigation guidance.</mark>

## Resolution

| # | Commit | Result |
|---|---|---|
| 1 | — | Open — no fix applied |
| 2 | — | Open — no fix applied |
| <mark class="revision">3</mark> | <mark class="revision">—</mark> | <mark class="revision">Open — no fix applied</mark> |

**Verification:** —

## Follow-ups

- Related decision: [UPCommons TFE manuscript-size study](../../product/manuscript-size-study-2026-12.md) §7–§8; any adopted limit change must update nginx and API configuration together.
- Item 2 terminology: update `frontend/src/i18n/messages/ca/p35.ts`, `frontend/src/i18n/messages/ca/tfe.ts`, affected frontend tests, and [the terminology guide](../../guides/terminology.md) together; keep internal file-kind identifiers unchanged.
- <mark class="revision">Item 3 discoverability: cover the chosen VICEDEAN entry point in frontend tests using the `submission-review` fixture and document it in [human-verification-fixtures.md](../../operations/human-verification-fixtures.md) §4.12; do not expose an exceptional-approval entry to non-`VICEDEAN` roles.</mark>
