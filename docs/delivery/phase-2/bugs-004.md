# bugs-004 — Cancel-exclusion action uses the wrong visual treatment

- **Phase:** 2
- **Type:** Bug report
- **Status:** Superseded
- **Opened:** 2026-11-19
- **Reported by:** Project owner
- **Related:** [bugs-002](bugs-002.md); [bugs-003](bugs-003.md); [frontend style guide](../../guides/frontend-style-guide.md)
- **Applied:** —
- **Verification:** —

> **Superseded by [bugs-003](bugs-003.md).** Minor P2.1 UI and copy fixes are consolidated there to avoid a separate bug file per item. The original report is preserved below.

## Original report

2. Button “Cancel exclusion” in `/admin/people-policy` is a delete button and must follow the application standard reddish style.

## Assessment

**Confirmed.** The teacher-availability row action in `frontend/src/pages/PeoplePolicyPage.tsx` currently uses:

```text
button button-secondary button-small
```

It removes the active availability exclusion, so it must use the standard destructive treatment:

```text
button button-small button-danger
```

This is the same treatment used by other destructive row actions in the application. The button keeps the existing “Cancel exclusion” label because the record is cancelled rather than deleted.

The destructive-action policy also requires confirmation. Add a `ConfirmDialog` before the request and keep the existing success/error feedback. The dialog copy should state that the teacher becomes available again for the excluded period.

## Fix

- Change the row action class to `button button-small button-danger`.
- Add a confirmation dialog with a localized title, description, and confirm label.
- Keep the action disabled while the request is running.
- Add a frontend assertion that the action carries `button-danger`.
- Update the existing cancel test to confirm through the dialog.

## Verification

- `npm --prefix frontend test`
- `make check`
- `make visual`

## Follow-ups

- No plan amendment: this is a visual and interaction correction within the existing page.
- No visual-artifact gate applies.
