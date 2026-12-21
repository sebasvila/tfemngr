<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-12-21 | New document. Split the cross-application required/optional field-marking standard and general text-field policy out of bugs-001 item 4 for dedicated assessment. | — |

# bugs-002 — Cross-application form field conventions

- **Phase:** 3
- **Type:** Bug report
- **Status:** Open
- **Opened:** 2026-12-21
- **Reported by:** Project owner
- **Related:** [bugs-001 item 4](bugs-001.md#4-exceptional-approval-page-ui-inputs-and-validation-review); [exceptional approval page artifact](../../design/exceptional-approval-page-proposal.html); [frontend style guide](../../guides/frontend-style-guide.md); `frontend/src/pages/`; `frontend/src/components/`; `frontend/src/styles/components.css`; `frontend/src/i18n/messages/{ca,en}/`

## Original report

1. **Required/optional field-marking standard across application forms** — every editable form surface.
   - Expected: settle one visible, localized, accessible standard for marking mandatory and optional fields, including conditionally required fields and grouped choices, and apply it consistently across the application.
   - Actual: forms mix conventions. Some optional labels embed “(optional)” in translation copy; some optional fields have no marker; required fields often rely only on the invisible HTML `required` attribute or service validation; conditionally required fields do not indicate when they become required. This was identified during the bugs-001 item 4 review. Affected surfaces include Directory, Topics, Confidentiality, Availability, People policy, Registrar actions and imports, Scheduling, Slots, Committees, Evaluation schemes, Approver and Exceptional approval, Settings, Outbox, and account/authentication forms.
   - Context: this needs a dedicated cross-application UI assessment before implementation. Inventory all editable fields and conditional cases, choose the marker wording, markup, tokens, and accessible naming, document the standard in the frontend style guide, add shared helpers/tests, and stage the migration without breaking translations or responsive layouts. bugs-001 item 4 keeps only the approval-page application of the convention.

2. **General text-field policy: short text, notes/reasons, and long-form content** — every editable form surface.
   - Expected: define a coherent policy for control choice (`input` vs textarea), length tiers, `maxLength` alignment with backend limits, hints/counters, validation, and line-preserving read-only display; document it and apply it consistently with tests.
   - Actual: text controls and limits vary across the application. Some short reasons use 2,000-character single-line inputs; note/reason textareas allow 500, 1,000, 2,000, or 4,000 characters without a shared hint/counter convention; long-form topic abstracts and confidentiality justifications allow 10,000 characters without a visible maximum; read-only notes and notices are sometimes rendered as plain strings that collapse line breaks; frontend `maxLength` and help copy do not consistently reflect backend limits. This was identified during the bugs-001 item 4 review.
   - Context: assess the field inventory, define control and length tiers (single-line, small note/reason, long-form), design shared small-text and read-only components, settle hint/counter behavior, and plan the migration across pages. bugs-001 item 4 keeps only the approval-page fields and their explicit limits (private notice 2,500 characters; check notes 300 characters; exceptional reason 300 characters).

## Assessment

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed — assessment required | L | A global required/optional marking standard affects many forms, labels, conditional fields, translations, and responsive layouts; assess the standard and rollout before changing application-wide markup |
| 2 | Confirmed — assessment required | L | Control choice, limits, hints, and read-only display vary across many modules; assess the text-field policy and shared primitives before applying it beyond the approval pages |
