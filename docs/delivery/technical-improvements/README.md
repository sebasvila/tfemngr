<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 7 | 2026-11-22 | Verified P3/P4 in CI; parallel backend meets the target, Make/CI defaults unchanged. | — |
| 6 | 2026-11-22 | Recorded P3 shared helpers/fixture cleanup and P4 cheap test hashing/build split; parallel backend meets the target, Make/CI defaults unchanged. | — |
| 5 | 2026-11-22 | Verified the first increment in CI; defaults and CI selection unchanged. | — |
| 4 | 2026-11-22 | Recorded first-increment implementation: session migration template and opt-in `pytest-xdist` trial; defaults and CI unchanged. | — |
| 3 | 2026-11-22 | Recorded acceptance and the conservative first increment: P0 plus an opt-in local P1 trial, with Make/CI/coverage/hashing semantics unchanged. | — |
| 2 | 2026-11-22 | Recorded the owner decision that test speed is the primary target and test refactoring is supporting work with unchanged semantics. | — |
| 1 | 2026-11-22 | New document. Created the technical improvements register and indexed the local test feedback proposal. | — |

# Technical improvements

This register holds cross-cutting engineering improvements that are **not tied
to a delivery phase or a phase plan**. They may improve developer productivity,
test feedback, CI, tooling, or maintainability without changing product scope or
phase acceptance criteria.

Technical improvements are scheduled independently. A record here does not
authorize implementation; the project owner must set a scope and a scheduling
window before work starts.

## Open improvements

| Record | Status | Scope |
|---|---|---|
| <mark class="revision">[local-test-feedback.md](local-test-feedback.md)</mark> | <mark class="revision">In progress — P3/P4 implemented</mark> | <mark class="revision">Parallel backend meets the target with cheap test hashing; shared test helpers and build split; Make/CI defaults and test semantics remain unchanged</mark> |

## Promotion rule

When an improvement is scheduled, record the owner, scope, and target window in
the record. If it later becomes part of a delivery phase, move it into that
phase, assign the appropriate record number, and link back here. Do not silently
fold it into a phase plan.
