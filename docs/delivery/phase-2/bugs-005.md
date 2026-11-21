# bugs-005 — Registrar's Office task console missing from navigation

- **Phase:** 2
- **Type:** Bug report
- **Status:** Implemented
- **Opened:** 2026-11-21
- **Reported by:** Project owner
- **Related:** [route metadata](../../../frontend/src/app/routeMeta.ts); `dae715d`; [frontend style guide](../../guides/frontend-style-guide.md)
- **Applied:** 2026-11-21
- **Verification:** Frontend lint, typecheck, route-metadata test, build, and CI `44884125836` (Backend, Frontend, PostgreSQL, Containers) passed; secret scan passed.

## Original report

> registrar bus console has disappeared, confirm

The Registrar's Office task console is no longer reachable from the navigation
rail for the roles that are allowed to use it.

## Assessment

**Confirmed.** The `/registrar` route still exists in
`frontend/src/app/routes.tsx`, and its access list still allows `CLERK_ADMIN`,
`CLERK_PLAIN`, and `SUPERUSER`.

The rail entry is hidden because `PrimaryNavigation` renders it only when
`canSeeNav(session, ROUTE_META["/registrar"])` is true. `canSeeNav` returns
false when the route has no `nav` metadata, and the `/registrar` entry has only
`path`, `labelKey`, and `access`.

This is a regression from `dae715d` ("Drive routes and rail from access
metadata"). Before that change the rail condition was
`fullSession && (clerk || superuser)`; the refactor replaced it with
`registrarReader` without adding the matching `nav` block.

Impact: clerks and superusers can still open `/registrar` directly, but cannot
discover the console from the rail. The page itself is not broken.

## Fix

- Add the missing `nav` metadata to `/registrar` with the same three roles as
  its route access: `CLERK_ADMIN`, `CLERK_PLAIN`, and `SUPERUSER`.
- Keep the route access unchanged.
- Add a route-metadata test proving the console is visible to clerks and
  superusers and hidden from teachers, vice-deans, coordinators, and students.

## Verification

- `npm --prefix frontend run lint`
- `npm --prefix frontend run typecheck`
- `npm --prefix frontend run test -- --run src/app/routeMeta.test.ts`
- `npm --prefix frontend run build`
- CI `44884125836` passed, including Backend, Frontend, PostgreSQL, and
  Containers.

## Follow-ups

- No plan amendment: this restores existing behaviour and does not change the
  route contract.
- The user-facing name remains the Registrar's Office / Secretaria acadèmica;
  `registrar` stays an internal identifier.
