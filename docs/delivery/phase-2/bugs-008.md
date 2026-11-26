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

_No observations recorded yet._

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
