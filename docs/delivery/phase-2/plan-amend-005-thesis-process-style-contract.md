# plan-amend-005 — Thesis process workflow style contract

- **Phase:** 2
- **Type:** Plan amendment
- **Status:** Accepted — future task; not started
- **Opened:** 2026-11-22
- **Source:** Owner request after [bugs-007 Observation 2](bugs-007.md#observation-2--student-thesis-information-must-live-in-the-thesis-workspace)
- **Related:** [plan.md §4 P2.10](plan.md#p210--thesis-process-workflow-style-contract); [bugs-007 Observation 2](bugs-007.md#observation-2--student-thesis-information-must-live-in-the-thesis-workspace); [frontend style guide](../../guides/frontend-style-guide.md); [design artifact](../../design/my-thesis-committee-defence-proposal.html)
- **Implementation:** —
- **Verification:** —

## 1. Requirement delta

Phase 2 adds a future task, **P2.10 — Thesis process workflow style contract**,
to settle the visual and copy rules for the workflow shown in the student
thesis **Thesis process** panel.

The panel currently distinguishes completed, current, scheduled, and future
steps and displays dates and deadlines. The 2026-11-22 loose-end correction
introduced the scheduled state, but its colours, deadline treatment, date
syntax, legend, and adjacent-panel rules remain implicit in the component and
the design artifact. This task makes them explicit before other workflow panels
reuse them.

This record files the task only. It does not change the implemented workflow,
the thesis read model, or any API.

## 2. Decision

P2.10 is a future documentation-and-design task. It starts only on an explicit
owner order and does not block P2.8 or P2.9.

The task must settle at least:

- **State vocabulary and colours** — define the meaning and visual treatment of
  `done`, `current`, `scheduled`, and `future`, plus any `overdue` or `blocked`
  treatment if needed. Specify semantic design tokens, contrast, non-colour
  cues, `aria-current`, and when the legend is shown.
- **Deadline treatment** — distinguish a deadline from a completion timestamp;
  decide how deadlines, passed deadlines, unknown dates, and date ranges are
  labelled; never infer completion from the passage of a deadline.
- **Date syntax** — settle absolute versus relative dates, school timezone,
  locale, month format, year inclusion, time format, range punctuation, zero
  padding, mobile truncation, and screen-reader text.
- **Adjacent panels** — keep **Thesis process**, **Next action**, **Known
  dates**, **Registered stamps**, and **Academic facts** consistent. The current
  step and the next action must agree; registered facts must not read as
  projected deadlines.
- **Responsive and accessibility behaviour** — define the desktop horizontal
  and mobile vertical layouts, overflow, focus order, text alternatives, and
  reduced-motion rules. Colour must never be the only carrier of meaning.
- **Verification examples** — cover English and Catalan, 390 px and 1440 px,
  `done` / `current` / `scheduled` / `future`, and at least one deadline-boundary
  case.

The deliverable is:

1. an approved section in the
   [frontend style guide](../../guides/frontend-style-guide.md);
2. an updated approved design artifact or visual reference;
3. a verification note with the EN/CA and desktop/mobile examples.

No production component changes are part of P2.10 unless separately ordered.
The contract must reuse existing design tokens; any new token needs a style-guide
entry.

### Out of scope

- Changing domain workflow states, attempt statuses, or data sources.
- Redesigning **Next action**, **Known dates**, **Registered stamps**, or
  **Academic facts** beyond the consistency rules above.
- Implementing the visual contract before a separate owner order.

## 3. Plan impact

- **Scope:** add P2.10 to the package map as a future documentation-and-design
  task. It does not change any implemented package behavior.
- **Data model and migrations:** none.
- **API and permissions:** none.
- **Frontend:** style-guide and design-artifact changes only; no component
  changes until a later implementation task.
- **Tests and checks:** contract review and visual-reference approval when the
  task runs. Implementation verification belongs to the later task that applies
  the contract.
- **Sequencing:** P2.10 is independent of P2.8 and P2.9 and starts only on an
  explicit owner order.

## 4. Implementation record

Not started. This record files the task and its acceptance criteria.

## 5. Verification

Not applicable while the task is not started. The task closes when the style
contract is approved and linked; applying it to the component requires a
separate implementation order.

## 6. Follow-ups

- The current `done` / `current` / `scheduled` / `future` behaviour remains in
  force until the contract is approved.
- If the contract changes user-visible behaviour, open a separate implementation
  task and visual verification.
