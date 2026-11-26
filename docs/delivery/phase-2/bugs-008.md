# bugs-008 — Phase 2 post-acceptance follow-up observations

- **Phase:** 2
- **Type:** Bug report (multi-observation)
- **Status:** Open — collecting observations
- **Opened:** 2026-11-26
- **Reported by:** Project owner
- **Related:** [plan.md](plan.md); [bugs-007](bugs-007.md); [detail-register](detail-register.md); [frontend style guide](../../guides/frontend-style-guide.md)
- **Applied:** —
- **Verification:** —

## Purpose

This file collects new Phase 2 bugs and improvement requests after the
bugs-007 follow-up so they can be triaged together and implemented later.

Add each report as an `## Observation N` section with the same shape as
bugs-005, bugs-006, and bugs-007: original report, assessment, fix,
verification, and follow-ups. Keep independent observations separate even when
they touch the same screen.

Triage and any fix require an explicit owner order.

## Observations

### Observation 1 — Double-degree thesis shows its base degrees under **Degrees**

- **Status:** Open — assessment recorded; no fix ordered.
- **Reported by:** Project owner
- **Surface:** `/theses/{id}` and the student thesis workspace **Academic facts**; `ddst-additional` fixture.

#### Original report

> A student of a double degree is not a student of its base degrees. A
> double degree is a degree on its own. However, with `ddst-additional`
> fixture, `/theses/{id}` shows under field 'degrees' the double degree and the
> base degrees, which is confusing.

#### Assessment

**Confirmed.** The read model and the display disagree with the stated degree
rule.

- `ThesisRead.degrees` includes both the primary degree row and, for a double
  degree, the base-degree snapshot rows.
- The `ddst-additional` fixture creates a DDST thesis with `GINF` and `GTIC` as
  base-degree snapshots.
- `ThesisFactsPanel` renders every `thesis.degrees` row joined together under
  **Degrees**, so the field shows the double degree and both base degrees.
- The same panel is used by the staff thesis detail and the student thesis
  workspace, so the confusion affects both surfaces.
- The base-degree snapshots are needed internally for committee eligibility and
  rule traces; the problem is their presentation as the student's degrees, not
  their storage.

This is a display/read-contract issue. It does not necessarily require a
migration or a change to the stored snapshots.

#### Fix

Not ordered. Candidate direction:

- Show only the primary degree in the user-facing **Degrees** field. A double
  degree is one degree on its own.
- Keep base-degree snapshots internal for committee eligibility and rule
  traces.
- If base degrees must be visible in a staff or committee context, show them in
  a separately labelled **Base degrees** field, not as the student's degrees.
- Prefer a backend primary-degree projection so every consumer is protected
  from repeating the mistake; filtering `kind === "PRIMARY"` in the frontend is
  a smaller alternative.
- Add a regression check with `ddst-additional` and verify that single-degree
  theses are unchanged.

#### Verification

Pending. No fix has been applied.

#### Follow-ups

- Audit other consumers of `ThesisRead.degrees` for the same double-degree
  display assumption.
- Keep the base-degree snapshots available to committee eligibility and rule
  traces after the display change.

_No further observations recorded yet._

When adding one, use this structure:

### Observation N — Short title

- **Status:** Open.

#### Original report

> The owner's report, quoted verbatim.

#### Assessment

Confirm or reject the report, identify the affected surface and data, and
record any product or design decision required.

#### Fix

Record the agreed change and its scope. Leave this section empty until the
owner orders a fix.

#### Verification

Record tests, visual checks, migration/API checks, and the final evidence.
Leave this section pending until the fix is implemented.

#### Follow-ups

Record deferred details separately so they are not lost. Link an existing
delivery record when the follow-up already belongs elsewhere.

## Deferred items from earlier records

These are not new observations; they remain tracked in
[bugs-007 observation 8](bugs-007.md#observation-8--committee-runs-and-committees-have-no-management-ui):

- single-attempt late-enrolment and additional-call committee runs;
- the committee service/fairness projection;
- a run filter on the committee table and a direct committee filter on the
  replacement queue;
- the oversight committee-to-scheduling cross-link.
