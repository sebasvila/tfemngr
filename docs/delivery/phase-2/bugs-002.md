# bugs-002 — People policy tabs and availability drawer

- **Phase:** 2
- **Type:** Bug report
- **Status:** Open
- **Opened:** 2026-11-18
- **Reported by:** Project owner
- **Related:** [plan.md](plan.md) §4 P2.1; [bugs-001](bugs-001.md); [frontend style guide](../../guides/frontend-style-guide.md)
- **Applied:** —
- **Verification:** —

## Original report

The project owner reviewed the P2.1 `/admin/people-policy` page and reported:

1. Move to a tabbed page schema.
2. In the case of teacher availability, use the same pattern as the `/topics` page: a table of existing availability exceptions plus a right drawer to add new ones.
3. Avoid filing a new availability issue for a teacher that overlaps another filed issue for the same teacher and period. Periods do not need to be the same: any overlapping invalidates the new issue.

## Assessment

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed | S | Two tabs using the shared `Tabs` and `tabPanelProps`; remove the duplicate intro panel and the displayed version fact. |
| 2 | Confirmed | M | Table of exceptions plus a lazy-loaded right drawer following `/topics`. |
| 3 | Confirmed | M | Backend overlap validation; no migration; `409` plus drawer feedback. |

### 1. Tabbed page schema

**Confirmed.** Split the page into **Academic state** and **Teacher availability** tabs using the shared `Tabs` component. Support `?tab=academic` and `?tab=availability`, with academic as the default. Keep the page title in the top bar and remove the current intro panel that repeats “People policy” and its lede.

The academic-state panel should not display the optimistic-concurrency `version`; the frontend style guide prohibits it in user-facing tables and forms.

The academic tab keeps the student selector, current-state summary, and state form. The availability tab contains the exceptions table and the add action.

### 2. Availability table and drawer

**Confirmed.** Follow the `/topics` page pattern:

- Keep the table of existing availability exceptions in the tab.
- Put **Add exclusion** in the panel heading.
- Open a right-side `Drawer`, lazy-loaded through `DrawerBoundary`.
- Drawer fields: teacher, term, defence call (optional, filtered by term), reason category, capacity factor, and private note.
- Changing the term clears the selected call.
- On save, close the drawer, invalidate the availability query, and show a success notice.
- On failure, keep the drawer open and show a localized `ProblemAlert`.
- Disable the add action until teachers and terms are available.
- Keep the table responsive; mobile becomes record cards.
- Keep the cancel action for active exceptions. Add a confirmation dialog if cancellation is treated as destructive.

### 3. Overlap validation

**Confirmed.** The service must reject a new exclusion when an active existing exclusion for the same teacher overlaps the requested period, consistent with the term/call scopes in D16.

| Existing exclusion | New exclusion | Result |
|---|---|---|
| Whole term | Any exclusion in the same term | Reject — the term scope contains the call |
| Call-scoped | Whole term in the same term | Reject |
| Call-scoped, same call | Same call | Reject |
| Call-scoped, different call, same term | Call-scoped | Reject if the two calls’ defence periods overlap; allow if disjoint |
| Any scope, different term | Any | Allow |

Cancelled exclusions are ignored. Different teachers are independent.

Implementation:

- Add a repository query for active availability exclusions by teacher.
- In `create_teacher_availability`, validate the overlap after the teacher, term, and call checks.
- Return `409 CONFLICT` with a clear message when an overlap exists.
- No migration: the overlap depends on term/call scope and call defence dates, so a simple unique constraint is insufficient.
- The check is service-level. Concurrent creates could theoretically race; that is acceptable for this admin flow unless a locking or uniqueness strategy is added later.

The frontend should show the teacher’s active exclusions for the selected term in or near the drawer, disable creation when a whole-term exclusion already exists, and show action-specific copy on a `409`:

> This teacher already has an active availability exclusion that overlaps this period. Cancel the existing exclusion first or choose another period.

The server remains authoritative; any client-side check is only a convenience.

## Tests

Backend:

- duplicate whole-term exclusion;
- whole-term versus call-specific in both directions;
- same call twice;
- different calls in the same term with overlapping and disjoint defence periods;
- cancelled existing exclusion ignored;
- different teachers and different terms allowed;
- authorization unchanged.

Frontend:

- tab switching and initial `?tab=availability`;
- opening and closing the drawer;
- creating an exception and refreshing the table;
- term-to-call filtering and reset;
- conflict warning and `409` handling;
- cancelling an exception;
- API failure handling;
- tablist and drawer accessibility;
- visual checks at 390 and 1440 px.

## Implementation order

1. Backend overlap validation and tests.
2. Tabbed page shell and query parameter.
3. Availability table.
4. Drawer and create flow.
5. Conflict feedback and frontend tests.
6. i18n, `make check`, and `make visual`.

## Resolution

Pending. This record remains **Open** until the tabbed layout, drawer, overlap validation, and verification are complete.

## Follow-ups

- No plan amendment: this is package-local behaviour within the existing availability API. Record the overlap acceptance rule in the P2.1 package spec/tests.
- Cross-term date overlap is currently allowed because terms are the scope. Revisit only if the owner wants a different rule.
- No visual-artifact gate is recorded for this report; the `/topics` page is the interaction reference.
- Concurrency: the overlap check is service-level only.
