# Amendment 004: Three dots actions menu in table rows

> **New document (2026-11-12).** This amendment records the assessment and
> implementation of the row action display policy. There is no previous
> revision to compare against.

In the past it was decided to 'hide' under a 'tree dots button' (TDB
in this amendment) most of the action buttons bound to a table
row. However, after some human tests this policy is considered not
fully satisfactory and have to be modified.

## Cases where TBD must be avoided

Non satisfactory cases:

- When there are only one or two buttons hidden under TDB: in this
  case directly viewing the buttons is preferred.
- When there are three or more buttons but table has enough horizontal
  space to contain the buttons.
- When row is rendered as a panel.

In all these cases, is better to avoid TDB and directly render the buttons
following the standard style.

## Style of TBD

TBD should be rendered as a popover attached to the TBD that, when
expanded, do not change the table. 

## Policy conflict with destructive actions

The style guide currently says:
- destructive actions stay in the overflow menu.

This is an intent to put them in a second plane to protect user from
unwanted actions. However, most of them have been protected by opening
a modal that asks for confirmation and informs of risks. This should
be the right policy from now on and style guide modified. Confirmation
must be used sparingly, only when strictly necessary.

## Assessment

Reviewed on 2026-11-12 against the implementation that existed before this
amendment.

### Confirmed defects

1. The shared row menu was a `<details>` element with its panel in normal
   document flow. Only the directory table overrode the panel to absolute
   positioning, so opening the menu in the teacher topics and request tables
   increased the row height and moved the table. That directly violated the
   non-reflow requirement.
2. The teacher request row hid **Reject** behind the menu while **Accept** was
   direct. The student request row hid **Withdraw**, and an open teacher topic
   hid **Return to draft**. These are the one-action cases that this amendment
   makes direct.
3. The directory table built a second copy of the menu markup instead of using
   the shared component. It had no Escape handling, outside-click closing, or
   focus restoration, and it would have kept using the menu in panel layout.
4. Dense TFE tables switch to record cards at 980 px, while the other tables
   switch at 760 px. The menu had no panel-mode branch, so it remained visible
   inside cards.

### Destructive-action safety

The actions that become direct already open a confirmation dialog:

- **Reject** request;
- **Withdraw** request;
- **Return to draft**;
- **Disable access**;
- **Reset MFA**;
- **Temporary password**.

Direct rendering therefore does not remove the safety net. The style guide
rule was updated accordingly: a direct destructive action keeps the danger
treatment and its confirmation, and is not hidden only for safety.

### Space rule

A runtime overflow measurement would move buttons after render and risk
flicker. The implementation uses a fixed per-table breakpoint instead:
one or two actions are always inline, panel/card layout is always inline, and
three or more actions switch between inline and the menu at an explicit
`inlineFrom` viewport width. The request and teacher-topic tables use 1000 px;
the wider directory table uses 1200 px.

## Implementation record

Commit: `b473eac` — Apply the row action display policy.

### Shared row actions

- Added `frontend/src/components/RowActions.tsx`.
- It receives an ordered action list, optional constraint notes, a trigger
  label, and an `inlineFrom` breakpoint.
- It renders directly when there are one or two actions, when the viewport is
  in panel/card layout (`max-width: 980px`), or when the viewport reaches
  `inlineFrom`. Otherwise it renders the shared `RowMenu`.
- Callers pass `RowAction` and `RowActionNote` values, so each row's actions are
  data, not duplicated markup.

### Non-reflowing popover

- Rewrote `frontend/src/components/RowMenu.tsx` as a button trigger plus a
  panel rendered through a React portal on `document.body`.
- The panel uses fixed positioning against the trigger, flips above the trigger
  when it would leave the viewport, clamps horizontally, and scrolls when
  taller than the viewport.
- It closes on Escape, outside pointer press, viewport resize or scroll, and
  after choosing an action. Escape returns focus to the trigger; keyboard
  navigation supports Arrow Up, Arrow Down, Home and End.
- The trigger exposes `aria-expanded` and `aria-controls`; the panel is a
  labelled group so it does not claim menu semantics for ordinary buttons and
  links.
- `.row-menu-panel` is now a fixed overlay with its own stacking context;
  the directory-only absolute-positioning override was removed.

### Screen changes

- **Teacher topics**: draft offers render Edit, Publish and Confidentiality as
  data-driven actions; open offers render Return to draft directly. Assigned
  rows render the thesis link, request history and reuse action through the
  same policy.
- **Request inbox**: Accept and Reject render directly for teachers; Withdraw
  renders directly for students; the thesis link joins the same action list.
- **Directory**: Edit and every account action are collected into one ordered
  list. Constraint notes such as the last-superuser rule remain with the
  actions. The duplicate `<details>` markup was deleted, and the table uses
  `inlineFrom={1200}`.
- **Panel layout**: no table uses the menu at 980 px or below; actions wrap in
  the card action row.

### Style guide

Updated `docs/guides/frontend-style-guide.md` to replace the unconditional
“destructive actions stay in the overflow menu” rule with the action-count and
space policy, the fixed-popover requirement, and the direct destructive-action
rules.

### Verification

- `make check` passed: backend lint, typecheck, tests, schema and OpenAPI
  checks, frontend tests and production build.
- `make visual` passed: 15 checks and 1 skipped project-specific check at the
  1440 px and 390 px projects.
- Added `RowActions.test.tsx` for the inline/menu breakpoints, portal
  placement, focus entry and restoration, Escape, outside click, arrow-key
  navigation and action-click closing.
- Added a Playwright scenario at 1100 px that opens the directory menu and
  asserts the table height and trigger position do not change. The same
  scenario confirms that the three-plus action menu is in use below the
  1200 px directory breakpoint.
- Updated existing tests that assumed a `<details>` menu or a menu for
  single actions.

### Scope

This amendment is frontend-only. No API, backend or data-model changes were
required.
