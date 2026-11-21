# bugs-006 — Scheduling and committee review navigation entries missing

- **Phase:** 2
- **Type:** Bug report
- **Status:** Open
- **Opened:** 2026-11-21
- **Reported by:** Project owner
- **Related:** [route metadata](../../../frontend/src/app/routeMeta.ts); [layout](../../../frontend/src/components/Layout.tsx); [primary navigation](../../../frontend/src/components/layout/PrimaryNavigation.tsx); [layout model](../../../frontend/src/components/layout/layoutTypes.ts); [bugs-005](bugs-005.md); [plan.md](plan.md) §4 P2.7/P2.9
- **Applied:** —
- **Verification:** —

## Original report

> in fixture clerk-review, clerkadmin nor clerk have ant page to view or manage appointments. Check

## Assessment

**Confirmed for the navigation entry, not for the page itself.** There are two
separate observations:

1. **`clerk-review` is not implemented yet.** P2.9 currently implements L0–L2
   and `ordinary-single`; `clerk-review` is the required next scenario, not an
   optional extension. That is not the cause of the missing navigation entry.
2. **The implemented scheduling and committee-review pages have no rail
   entries.** The pages and routes exist, and authorized roles can open them by
   direct URL, but the navigation model never renders the links.

### Route and access state

- `/scheduling` is registered in `frontend/src/app/routes.tsx`.
- Its access list is `CLERK_ADMIN`, `CLERK_PLAIN`, `VICEDEAN`,
  `DEGREE_COORDINATOR`, and `SUPERUSER`.
- Its `ROUTE_META` entry already has a `nav` block with the same roles.
- `/committee-review` is registered and its access list is `VICEDEAN` and
  `SUPERUSER`; its `ROUTE_META` entry also has a `nav` block.

### Why the links do not appear

`Layout` computes `overviewReader`, `confidentialityReader`, `registrarReader`,
`foundationReader`, `adminReader`, and `settingsReader`, but does not compute a
reader for `/scheduling` or `/committee-review`.

`LayoutNavModel` in `frontend/src/components/layout/layoutTypes.ts` has no
fields for those readers. `PrimaryNavigation` therefore renders the oversight
group with only `/overview` and `/confidentiality`; it never renders
`/scheduling` or `/committee-review`.

Impact:

- `CLERK_ADMIN` and `CLERK_PLAIN` can view and manage appointments at
  `/scheduling`, but cannot discover the page from the rail.
- `VICEDEAN` and `DEGREE_COORDINATOR` also cannot discover `/scheduling`.
- `VICEDEAN` and `SUPERUSER` cannot discover `/committee-review`.
- The `ordinary-single` fixture's clerk walkthrough is impaired because the
  planner page is not reachable through normal navigation.
- The required-next `clerk-review` scenario would have the same discoverability
  problem if implemented before this is fixed.

This is the same class of rail omission as [bugs-005](bugs-005.md): route
metadata exists, but the manual navigation model was not extended.

## Fix

Do not change the route access lists. Restore the intended rail entries:

- Add `schedulingReader` and `committeeReviewReader` to `LayoutNavModel`.
- Compute them in `Layout` with `canSeeNav` against the existing route metadata.
- Render both links in the oversight group of `PrimaryNavigation`, including
  them in the group condition so the group label appears when only one of them
  is visible.
- Keep `/scheduling` visible to `CLERK_ADMIN`, `CLERK_PLAIN`, `VICEDEAN`,
  `DEGREE_COORDINATOR`, and `SUPERUSER`; keep `/committee-review` visible to
  `VICEDEAN` and `SUPERUSER`.
- Add route-metadata tests and a rail-rendering test covering clerk, clerk
  admin, vice-dean, coordinator, superuser, teacher, and student.
- Run `make check` and `make visual` at 390 and 1440 px.

## Verification

Pending. No fix has been applied.

## Follow-ups

- `clerk-review` is the required next P2.9 scenario but is still unimplemented;
  it is not the cause of this bug and should not be used to block or expand the
  bug fix.
- This is a P2.7 rail regression. It does not add P2.9 scope, but the P2.9
  `ordinary-single` clerk walkthrough depends on the scheduling page being
  discoverable.
- No plan amendment is needed if the fix only restores the existing route
  contract.
