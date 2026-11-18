# plan-amend-001 — Blackout release action

- **Phase:** 2
- **Type:** Plan amendment
- **Status:** Implemented
- **Opened:** 2026-11-18
- **Supersedes:** —
- **Source:** Owner request from the P2.1 human-test review; [bugs-001](bugs-001.md)
- **Related:** [plan.md](plan.md) §4 P2.1; [bugs-001](bugs-001.md)
- **Implementation:** Backend and frontend implemented 2026-11-18
- **Verification:** `make check`; `make visual`

## 1. Requirement delta

P2.1 covers creating and listing room blackouts. It does not define releasing an existing blackout. The owner requested a per-row release action in the grouped blackout table, which adds a user-visible admin capability and one API operation.

## 2. Decision

- **Endpoint:** `POST /api/v1/defence-calls/{call_id}/blackouts/{blackout_id}/release`.
- **Authorization:** require `BLACKOUT_WRITE`.
- **Validation:** verify the blackout exists and belongs to the call; otherwise return `404`.
- **Effect:** delete the blackout row and return `204 No Content`.
- **Audit:** write a `reference.room_blackout.released` event with the before snapshot: room, call, slot date and time, and reason.
- **Frontend:** group the blackout table by room; show a suitable icon button with an accessible label; ask for confirmation; show a per-row busy state; refresh the list after success.
- **Scope:** one blackout at a time. No bulk release, restore, or blackout editing beyond this action.

## 3. Plan impact

- **Interfaces:** add the release endpoint to the P2.1 package contract.
- **Acceptance tests:** add coverage for release and removal, list decrement, re-creating the same room/slot blackout, authorization, audit, and the not-found response.
- **Data model and migrations:** none.
- **API and permissions:** endpoint as above; `BLACKOUT_WRITE`.
- **Frontend:** grouped-by-room blackout table with the release action.
- **Tests and checks:** backend service and API tests; frontend grouping, confirmation, and error-state tests; `make check`; `make visual`; OpenAPI/client regeneration after the endpoint is added.

## 4. Implementation record

The backend endpoint and frontend action are implemented on 2026-11-18:

- `POST /api/v1/defence-calls/{call_id}/blackouts/{blackout_id}/release` is registered with `204 No Content`.
- `ReferenceDataService.release_room_blackout` requires `BLACKOUT_WRITE`, verifies the call and blackout, deletes the row, and writes a `reference.room_blackout.released` audit event with the before snapshot.
- `tests/test_rooms_scheduling_params.py` covers release, list decrement, re-creating the same room/slot blackout, the `404` responses, `CLERK_PLAIN` authorization, and the audit event.
- The slots page groups blackouts by room and exposes the release action through a labelled icon button with a confirmation dialog and a per-row busy state.
- `frontend/src/pages/Slots.test.tsx` covers blocking, releasing, and pattern replacement; the visual suite captures the page at 1440 and 390 px.
- The OpenAPI document and frontend schema were regenerated.
- The P2.1 interfaces and acceptance tests in [plan.md](plan.md) now include the release action and its audit coverage.

## 5. Verification

- `make check`: Passed on 2026-11-18 with 177 backend tests passed, 1 skipped, 84.94% coverage, and 242 frontend tests across 44 files.
- `make visual`: Passed 21 checks with 3 intentional skips, including the slots administration scenario at 1440 and 390 px.
- Additional checks: release audit test passed; `make api-check` passed after OpenAPI/client regeneration.

## 6. Follow-ups

- Visual artifact approved on 2026-11-18 in [bugs-001](bugs-001.md).
- No bulk release, restore, or other blackout operations in this amendment.
