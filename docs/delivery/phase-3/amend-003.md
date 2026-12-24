<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

| # | Date | Change set | Commit |
|---|---|---|---|
| 14 | 2026-12-24 | Added parser-based iCalendar export and client-style re-import tests with the dev-only `icalendar` dependency: valid structure/decoded properties plus create, update/reschedule, stale snapshot, cancellation, tombstone expiry, deadline expiry, replacement old/new teacher, past, provisional/empty, and reschedule-then-cancel re-import cases. | `1bdb8ad` |
| 13 | 2026-12-24 | Implemented and verified Amendment 003: confirmed teacher-duty agenda read and role context, two-tab `/my-defence` page with direct left-rail **Agenda** entry and past marking, persisted calendar event identity/revision migration `0047_defence_calendar_agenda`, deterministic authenticated `.ics` export with ETag/304 and bounded tombstones, tests, visuals, and documentation. | `81cc0e7` |
| 12 | 2026-12-24 | Updated Agenda page structure to two tabs: **Agenda** first and active by default (plain agenda), and **Committee participation** second (active committee memberships plus approved availability exclusions when present); removed the stacked-panels layout and updated the [Agenda page proposal](../../design/agenda-page-proposal.html). | — |
| 11 | 2026-12-24 | Added accepted Agenda presentation requirement: past appointments are clearly marked with an explicit **Past** badge and muted treatment, separate from upcoming duties; updated the [Agenda page proposal](../../design/agenda-page-proposal.html). | — |
| 10 | 2026-12-24 | Added the [Agenda page proposal](../../design/agenda-page-proposal.html) design artifact for the direct left-rail entry, desktop/mobile page layout, row anatomy, states, labels, and Amendment 003 alignment. | — |
| 9 | 2026-12-24 | Added accepted access requirement: the teacher Agenda must be directly reachable from the left navigation rail through an **Agenda** menu entry opening the agenda without an intermediate page or submenu. | — |
| 8 | 2026-12-24 | Resolved D7 and accepted Amendment 003: agenda/export window is upcoming plus the past 30 days; teacher duty only (dual-profile own student defence excluded); approved labels **Agenda** and **Download calendar (.ics) / Descarregar el calendari (.ics)** in the terminology register. All D1–D7 settled; implementation authorized. | — |
| 7 | 2026-12-24 | Resolved D6: persist an explicit per-defence calendar event key and monotonic revision/change counter (with migration) rather than deriving UID/SEQUENCE from the appointment supersession chain. | — |
| 6 | 2026-12-24 | Resolved D5: cancellations, deadline expiry, and replaced-out teacher events emit explicit `STATUS:CANCELLED` tombstones with the same UID and a higher `SEQUENCE` for a bounded recent period, then expire from the export; supported-client re-import behaviour is verified. | — |
| 5 | 2026-12-24 | Resolved D4: standard calendar event content only — thesis title, student name, role, room/time, and app link; no privacy-minimal export mode. Private content, other emails, and invitations remain excluded. | — |
| 4 | 2026-12-24 | Resolved D2: teacher agenda and authenticated `.ics` export include confirmed appointments only; provisional appointments remain internal staff-only and provisional moves stay silent. | — |
| 3 | 2026-12-24 | Resolved D3: authenticated `.ics` download only; no automatic subscription service, capability URL, feed endpoint, or token persistence. Removed subscription from proposal, confirmed gaps, affected surfaces, alternatives, and pending jobs; retained download idempotence and ETag/304 contract. | — |
| 2 | 2026-12-24 | Resolved D1: the agenda covers committee service plus students with an existing advisor, co-advisor, or tutor relationship to the teacher; “co-students” was only descriptive wording. Removed the observer/co-student attendance gap and alternative; no separate attendance feature is proposed. | — |
| 1 | 2026-12-24 | New document. Filed the teacher TFE duty agenda and idempotent iCalendar export proposal: current visibility and appointment-model assessment, agenda and export contract, modification/deletion/idempotence semantics, security/privacy boundary, proposed direction, and pending owner decisions. | — |

# Amendment 003 — Teacher TFE duty agenda and idempotent iCalendar export

- **Phase:** 3
- **Type:** Amendment
- **Status:** Implemented
- **Opened:** 2026-12-24
- **Applied:** 2026-12-24
- **Supersedes:** —
- **Related:** [Agenda page proposal](../../design/agenda-page-proposal.html), [plan.md](plan.md), [terminology](../../guides/terminology.md), [authorization model](../../guides/authorization-model.md), [security baseline](../../guides/security-baseline.md), [notification policy](../../guides/notification-policy.md), [teacher manual](../../manuals/teacher.ca.md), [README](README.md)
- **Commits:** <mark class="revision">`a172b00` (acceptance), `81cc0e7` (implementation), `1bdb8ad` (parser re-import tests)</mark>
- **Verification:** <mark class="revision">Passed 2026-12-24 — backend full suite (489 passed, 2 skipped, 5 load tests deselected at implementation; final `tests/test_defence_agenda.py` 13 passed including parser-based client re-import coverage), ruff, mypy, pip check and pip-audit (`0` vulnerabilities), schema-check and api-check; frontend lint, typecheck, 69 files / 500 tests, 0 audit vulnerabilities and production build; full visual suite 91 passed / 7 skipped at 1440 and 390 px including Agenda and Committee participation screenshots; `make architecture-html`</mark>

## 1. Proposal

A teacher has no single timetable or agenda showing all appointments related to their TFE duty. Today the teacher must combine several places: committee participation on **My defence / La meva defensa**, supervised theses in **My theses**, emails about scheduling changes, and the defence dossier. There is no chronological view of all personal defence obligations.

The desired outcome is:

- a single agenda of the teacher's TFE duty appointments, including serving on a committee and attending defences of the students they supervise;
- the ability to export that agenda as iCalendar (`.ics`) through an authenticated download only, with no automatic subscription or feed service;
- correct handling of an agenda that is **not immutable**: a defence may be reprogrammed, cancelled, expired, or moved to another committee member; and
- **idempotent** export: repeated authenticated downloads for the same state must not duplicate events or create spurious revisions.

The owner clarified that the `.ics` contract itself must manage event modification and deletion as well as idempotence; a one-off snapshot of the current table is not sufficient.

This amendment records the assessment and proposed direction. The owner confirmed all decisions D1–D7 on 2026-12-24; the amendment is `Accepted` and implementation is authorized. Section §3.2 records the settled decisions.

## 2. Assessment

### 2.1 Current implementation and evidence

- Appointment persistence is in `backend/modules/scheduling/models.py`. `DefenceAppointment` has states `PROVISIONAL`, `CONFIRMED`, `CANCELLED`, and `SUPERSEDED`, with `attempt_id`, `committee_id`, `call_id`, `slot_id`, `room_id`, `run_id`, `source`, `pinned`, confirmation/cancellation metadata, `superseded_by_id`, and `version`.
- A confirmed reschedule or a provisional move supersedes the current appointment and creates a new appointment row whose `version` restarts at `1`; cancellation changes the current row to `CANCELLED`; committee replacement supersedes the old committee appointment and creates a new appointment; ordinary-deadline expiry cancels non-terminal appointments.
- `GET /api/v1/me/defence-appointments` (`SchedulingService.list_my_appointments`) already aggregates **confirmed** appointments for:
  - a teacher who is a `CommitteeMember` of the appointment's committee;
  - a teacher who is a `ThesisSupervisor` on the thesis, for any of `ADVISOR`, `CO_ADVISOR`, or `TUTOR`;
  - a student's own confirmed appointment.
  The result is deduplicated by appointment id and returned chronologically.
- `MyDefenceAppointmentRead` currently exposes the thesis, student, call, slot date/time, room, committee id, state, and version, but no role context (committee role or supervision role) and no history or role label.
- The frontend client has `listMyDefenceAppointments` in `frontend/src/features/scheduling/api.ts`, but it is not used by `MyDefencePage.tsx`. `/my-defence` renders the active committee participation table (`MyCommitteeRead`, which contains only the teacher's own committee membership and its confirmed appointment) and the teacher's approved availability exclusions. Supervised defences are not shown there.
- Current authorization restricts plain teachers and students to their own confirmed appointments; provisional appointments and management reads are staff-only. Confirmed changes generate the existing notifications; provisional moves do not.
- `DefenceSlot.slot_date`, `start_time`, and `end_time` are stored as local wall-clock values; the configured school timezone (default `Europe/Andorra`) defines the display context. Other instants are stored in UTC.
- The terminology register already defines **My defence / La meva defensa** as “The teacher's defence calendar and committee participation”.
- There is no calendar or ICS implementation anywhere in the application. The architecture mentions calendars as a future consumer of scheduling events, but no current module or endpoint serves them.
- The agenda’s student-defence scope is the existing supervision relationship: every student with an `ADVISOR`, `CO_ADVISOR`, or `TUTOR` relationship to a teacher is already represented by `ThesisSupervisor`. “Co-students of tutorized students” was only descriptive wording for those supervised students; there is no separate co-student, classmate, observer, or attendance relationship, and none is being introduced.

### 2.2 Confirmed gaps

1. **No unified agenda.** The teacher cannot see committee service and supervised-student defences together in one chronological personal view.
2. **No role context.** The existing read model cannot tell whether the teacher is president, first vocal, second vocal, advisor, co-advisor, or tutor on an appointment.
3. **Unused endpoint.** The confirmed-appointment endpoint already includes supervision appointments but is not surfaced in the UI.
4. **No calendar export contract.** There is no stable event identity, revision/sequence rule, cancellation representation, timezone serialization, or download/delivery mechanism.
5. **Reschedule identity hazard.** Appointment rows and their versions are not suitable directly as calendar identity/revision because a reschedule creates a new row with a reset version. Using them would duplicate events or emit non-monotonic revisions.
6. **No direct Agenda entry in the left rail.** The teacher rail currently links to `/my-defence` as **Committee participation**; the agenda needs a direct **Agenda** entry from the left navigation menu.

### 2.3 Calendar update, deletion, and idempotence contract

The following is required of the calendar projection, whichever delivery mechanism is used:

- **Stable identity.** Persist an explicit per-defence calendar event key; the `UID` is stable for that logical defence (for example `defence-<attempt_id>@tfemngr`). A reschedule keeps the same UID and changes time/room/location. A new attempt in the additional call is a new logical defence and receives a new UID.
- **Monotonic revision.** `SEQUENCE` must increase for every real change and never decrease. Resolved D6 (2026-12-24): persist an explicit per-defence calendar event key and monotonic revision/change counter, updated only on real changes, instead of deriving it from appointment-row versions or the supersession chain.
- **State-based timestamps.** `DTSTAMP` and `LAST-MODIFIED` must come from the event's change time, not from download time. Using `now()` on every request would make unchanged events look revised and defeat idempotence.
- **Deterministic output.** Event ordering, folding, and the rest of the serialization must be deterministic so the same state produces byte-identical output and the same `ETag`.
- **Modification.** Confirmation, reschedule, room change, or committee replacement updates the event under the same UID with a higher `SEQUENCE`.
- **Deletion/cancellation.** Cancellation, deadline expiry, or replacement of the teacher must not silently look like a new event. Resolved D5 (2026-12-24): emit an explicit `STATUS:CANCELLED` tombstone with the same UID and a higher `SEQUENCE` for a defined recent period, then let it expire from the export. Verify supported-client re-import behaviour. A replaced-out teacher must lose the event; a new committee member receives it.
- **Idempotence.** Repeated authenticated downloads with unchanged state must not create duplicates, must not bump `SEQUENCE`, and should return `304 Not Modified` when the client presents the matching `ETag`. A teacher matching several relationships still gets one event per appointment.
- **Bounded windows.** Resolved D7 (2026-12-24): the agenda and export include upcoming confirmed appointments plus the past 30 days, including cancelled tombstones within that 30-day window, rather than unbounded history.
- **Time handling.** Serialize with the configured school timezone and include correct timezone data (or canonical UTC times), with tests around DST changes.
- **Content.** Use RFC 5545 escaping, UTF-8, and 75-octet folding. The event carries the thesis title, student name, teacher role, room, start/end time, and an app link; this is the standard content only, with no privacy-minimal export mode. It must not include abstracts, private notices, evaluation data, other people's email addresses, or attendee/organizer invitations. The app remains the source of truth; calendar import delays and client reminders do not replace workflow notifications.

### 2.4 Security and privacy boundary

- **Authenticated `.ics` download** from a logged-in session is low risk and straightforward. Re-importing a downloaded file may update existing entries in clients that honour UID/`SEQUENCE`/cancellation records, but client behaviour varies, especially for deletion and Outlook. This must be covered by an explicit supported-client verification rather than assumed.
- **Automatic subscription is out of scope:** it would require an unauthenticated bearer capability URL because calendar clients cannot complete the application's session/MFA flow, which is an exception to the strict session/MFA baseline. By owner decision D3 (2026-12-24), no subscription URL, feed endpoint, capability token, or token-management surface is provided; authenticated `.ics` download is the sole delivery mechanism.
- The teacher should be warned that the calendar provider will receive the standard event details, including thesis title and student name. No privacy-minimal event option is provided; a teacher who does not want third-party calendar processing can avoid importing the `.ics` file.
- No calendar link may grant access to check/evaluation content, dossier downloads, or management views.

### 2.5 Affected surfaces and contracts

- Backend: `backend/modules/scheduling/service.py` and `schemas.py`; a new calendar read/export service or module with persisted per-defence event key/revision state and migration; OpenAPI/client regeneration; authorization and object-scope tests.
- Frontend: `frontend/src/pages/MyDefencePage.tsx`, `frontend/src/components/layout/PrimaryNavigation.tsx`, `frontend/src/components/Layout.tsx`, `frontend/src/app/routeMeta.ts`, `frontend/src/features/scheduling/api.ts`, routes/i18n copy, and the authenticated download control, with a direct left-rail **Agenda** entry linking straight to the agenda.
- Documentation: terminology register (new labels such as the agenda and calendar download before introducing UI copy), authorization model, security baseline, teacher manual, architecture revision, and this amendment's implementation record.
- Tests: golden ICS output, escaping/folding, UTF-8 names, DST, stable UID/revision across reschedule/cancel/replacement, idempotent duplicate download/import, ETag/304, role deduplication, authorization and disabled-account rejection for authenticated download, and client compatibility for update/delete.

### 2.6 Alternatives considered

- **Static snapshot-only `.ics`:** rejected as the sole design because it does not satisfy the owner's requirement that modification, deletion, and idempotence be managed by the export contract. It remains useful as an authenticated download if it shares the same projection semantics.
- **Using appointment id/version as UID/`SEQUENCE`:** rejected; rescheduling creates a new appointment row with version reset, so it produces duplicate events and non-monotonic revisions.
- **Emailing `.ics` attachments or calendar invitations:** rejected as the primary mechanism; one-shot attachments go stale, leak data to recipients, and cannot reflect later changes or revocations. Existing workflow emails remain separate.
- **Automatic subscription/capability URL:** rejected by owner decision D3; no feed endpoint, token persistence, or subscription service will be implemented. Authenticated `.ics` download is the only delivery mechanism.
- **Separate co-student/classmate attendance:** rejected and dropped from scope; supervision through `ADVISOR`, `CO_ADVISOR`, or `TUTOR` is the complete relationship model, with no observer or invitation feature.
- **Showing provisional appointments in the teacher agenda/calendar export:** rejected by owner decision D2 (2026-12-24); provisional appointments remain internal staff-only and provisional moves stay silent. A separate policy decision would be required to change this.
- **Privacy-minimal event mode:** rejected by owner decision D4 (2026-12-24); one standard event content format is exported, carrying thesis title, student name, role, room/time, and app link.
- **Omitting cancelled events or retaining tombstones indefinitely:** rejected by owner decision D5; bounded explicit `STATUS:CANCELLED` tombstones are used and supported-client re-import is verified.
- **Deriving UID/SEQUENCE from the appointment supersession chain:** rejected by owner decision D6; an explicit persisted per-defence event key and monotonic revision/change counter is added by migration.
- **Full OAuth/CalDAV integration:** disproportionate for this single-school application unless the owner explicitly requires provider-native synchronisation.
- **Including vice-dean/coordinator oversight rosters:** rejected for the personal agenda; oversight is a management view, not the teacher's own TFE duty.
- **Including a dual-profile user's own student defence in the teacher agenda/export:** excluded by owner decision D7 (2026-12-24); the agenda is teacher duty only — committee service and supervised-student defences.

## 3. Decision

All owner decisions D1–D7 are settled; Amendment 003 is accepted.

### 3.1 Accepted direction

- Add a chronological **Agenda** section to `/my-defence`, showing upcoming confirmed appointments plus the past 30 days, keeping committee participation usable for issue filing and linking each agenda row to the thesis/dossier where authorized.
- Expose the Agenda directly from the left navigation rail via an **Agenda** menu entry; selecting it opens the agenda without an intermediate page or submenu.
- Clearly mark past appointments in the Agenda: keep them under the **Past appointments · last 30 days** group and give each past row an explicit **Past** badge with muted treatment, distinct from upcoming duties.
- Use two tabs on `/my-defence`: **Agenda** first and active by default showing the plain agenda, and **Committee participation** second showing active committee memberships plus the approved availability exclusions panel when the teacher has any (omitted when none).
- Design reference: the [Agenda page proposal](../../design/agenda-page-proposal.html) illustrates the direct left-rail entry, desktop/mobile layout, row anatomy, empty/loading/error states, approved labels, and decision alignment.
- Include **confirmed** appointments where the teacher is a committee member or has an existing supervision relationship with a student (`ADVISOR`, `CO_ADVISOR`, or `TUTOR`), with the role shown; these supervision relationships are the complete scope. Keep provisional appointments out. A dual-profile user's own student defence is excluded.
- Implement **one calendar projection** with stable per-defence UID, monotonic revision/`SEQUENCE`, state-based timestamps, explicit cancellation/tombstone semantics, bounded windows, deterministic output, and `ETag`/304 support.
- Provide authenticated `.ics` download from the same projection. Support modification/deletion in the contract and verify which calendar clients apply it on re-import; state the supported behaviour rather than promising universal client re-import deletion.
- Export standard event content only: thesis title, student name, teacher role, room, time, and an app link; do not provide a privacy-minimal mode.
- Represent cancellation, deadline expiry, and committee replacement of the teacher with explicit `STATUS:CANCELLED` tombstones (same UID, higher `SEQUENCE`) for a defined recent period, then expire them; verify supported-client re-import behaviour.
- Persist an explicit per-defence calendar event key and monotonic revision/change counter, including the required migration, so `SEQUENCE` never resets across reschedules or replacements.
- Do not provide an automatic subscription service: authenticated `.ics` download is the sole calendar delivery mechanism, with no feed URL, capability token, or subscription-management UI.
- Use the approved terminology register labels: **Agenda** and **Download calendar (.ics)** / **Descarregar el calendari (.ics)**. Update the teacher manual, authorization/security documentation, and the architecture record before user-facing labels are introduced.

### 3.2 Owner decisions

All decisions D1–D7 are resolved (2026-12-24).

| # | Decision | Options / current draft |
|---|---|---|
| D1 | Scope of student-defence inclusion | **Resolved 2026-12-24** — committee service plus students with an existing `ADVISOR`, `CO_ADVISOR`, or `TUTOR` relationship to the teacher. “Co-students” was only descriptive wording; no separate co-student, classmate, observer, or invitation feature is introduced. |
| D2 | Provisional appointments | **Resolved 2026-12-24** — confirmed appointments only in the teacher agenda and authenticated `.ics` export. Provisional appointments remain internal staff-only and provisional moves stay silent. |
| D3 | Calendar delivery and automatic updates | **Resolved 2026-12-24** — authenticated `.ics` download only. No subscription URL, capability token, feed endpoint, or automatic subscription service is implemented. |
| D4 | Event content and privacy | **Resolved 2026-12-24** — standard event content only: thesis title, student name, teacher role, room, time, and an app link. No privacy-minimal export mode is provided; abstracts, private notices, evaluation data, other people's emails, and invitations remain excluded. |
| D5 | Cancellation/tombstone contract | **Resolved 2026-12-24** — explicit `STATUS:CANCELLED` tombstones with the same UID and a higher `SEQUENCE` for a defined recent period, then expired from the export; supported-client re-import behaviour is verified before release. |
| D6 | Event identity/revision storage | **Resolved 2026-12-24** — persist an explicit per-defence calendar event key and monotonic revision/change counter (updated only for real changes), with the required migration; do not derive `UID`/`SEQUENCE` from appointment-row versions or the supersession chain. |
| D7 | Agenda window and terminology | **Resolved 2026-12-24** — upcoming confirmed appointments plus the past 30 days, including cancelled tombstones within that window; teacher duty only, excluding a dual-profile user's own student defence. Approved labels: **Agenda**; export action **Download calendar (.ics)** / **Descarregar el calendari (.ics)**. |

## 4. Implementation record

Implemented 2026-12-24 in commit `81cc0e7`. No new permission was introduced; the agenda and export reuse `SCHEDULING_READ` with object-level teacher-duty scope.

- Added `DefenceCalendarEvent` and `DefenceCalendarParticipant` in `backend/modules/scheduling/models.py`, `DefenceCalendarRoleKind` in `backend/shared/domain.py`, and migration `backend/alembic/versions/0047_defence_calendar_agenda.py` with confirmed/cancelled appointment backfill and clean downgrade.
- Added `backend/modules/scheduling/calendar.py`: teacher-duty agenda projection over confirmed committee service and existing `ADVISOR`/`CO_ADVISOR`/`TUTOR` relationships, upcoming plus past 30 days with `is_past`, role context, persisted stable `event_key` (`defence-<attempt_id>@tfemngr`) and monotonic `revision`, participant removal tombstones, deterministic RFC 5545 serialization with UTF-8 escaping and 75-octet folding, school-timezone wall-clock conversion to UTC (DST-safe), state-based timestamps, standard-only event content, SHA-256 ETag, and `If-None-Match`/304 matching.
- Extended `SchedulingService` and `backend/api/v1/scheduling.py` with `GET /api/v1/me/defence-agenda` and authenticated `GET /api/v1/me/defence-agenda.ics` (`text/calendar` attachment `tfe-duty-agenda.ics`, private/no-cache headers, `nosniff`), and added role context to the personal appointments read. A teacher profile selects teacher-duty-only scope, excluding a dual-profile user's own student defence; provisional appointments are excluded; students receive an empty agenda.
- Instrumented real confirmed-appointment lifecycle changes in scheduling confirmation/bulk confirmation/reschedule/cancellation, committee replacement, ordinary-deadline expiry, and exceptional-approval reconciliation. Provisional moves never advance the calendar revision. Cancellation, expiry, and replacement emit bounded `STATUS:CANCELLED` tombstones (same UID, higher `SEQUENCE`) for removed teachers and active events for current participants.
- Regenerated `docs/openapi.json` and `frontend/src/api/schema.d.ts`.
- Frontend: `frontend/src/pages/MyDefencePage.tsx` now uses URL-backed two-tab layout with **Agenda** first/default and **Committee participation** second (`?tab=committee`); added `frontend/src/pages/myDefence/AgendaPanel.tsx` with upcoming and **Past appointments · last 30 days** groups, explicit **Past / Passada** badge and muted rows, role/room/student columns, thesis and dossier links with `from=agenda` back paths, the authenticated **Download calendar (.ics) / Descarregar el calendari (.ics)** action, and localized load/download failure copy through `ProblemAlert`.
- Navigation and return paths: direct left-rail **Agenda** entry in `PrimaryNavigation` and `routeMeta` with the rail committee count removed; the Home committee card links to `/my-defence?tab=committee`; committee-tab thesis/dossier links return to `?tab=committee`; agenda links return to Agenda. Added EN/CA copy, agenda styles, responsive rules, and updated/added unit and visual tests.
- Tests: added `tests/test_defence_agenda.py` (teacher roles and supervision, provisional exclusion, bounded window/past marking, folding/escaping/ETag/idempotence, reschedule sequence continuity, cancellation tombstone expiry, deadline-expiry revision, committee replacement old/new teachers, `0047` migration upgrade/backfill/downgrade, DST conversion), updated `tests/test_p36_migrations.py`, added `frontend/src/pages/MyDefenceAgenda.test.tsx`, updated P27/P35/Home/labels/return-path tests and `frontend/e2e/visual/app.spec.ts` (Agenda visual scenario and committee routes).
- Documentation: updated terminology (`Past / Passada`, Agenda/committee scope), API conventions, authorization model, security baseline, frontend style guide, database conventions, architecture, teacher manual, Phase 3 index, and this amendment record.
- <mark class="revision">Parser/re-import coverage: added the dev-only `icalendar` dependency in `pyproject.toml` and parser assertions plus a minimal client re-import model in `tests/test_defence_agenda.py`. Generated exports are parsed for calendar/event validity and decoded properties, then re-imported across initial confirmed events (including folded UTF-8 and escaped fields), idempotent repeats, past appointments, provisional/empty exports, reschedules with stale-snapshot rejection, cancellation tombstones (repeat, stale and expiry), deadline expiry, committee replacement old/new teachers, and reschedule-then-cancel chains.</mark>

## 5. Verification

Verified 2026-12-24:

- Backend: full pytest suite passed (exit 0; 489 passed, 2 skipped, 5 load tests deselected at implementation); final <mark class="revision">`tests/test_defence_agenda.py` passed with 13 tests including multi-relationship deduplication, disabled-account rejection and parser-based client re-import coverage</mark>; ruff lint/format and mypy clean; `make schema-check` and `make api-check` passed.
- Frontend: lint, typecheck, `npm --prefix frontend run test`, audit (`0` vulnerabilities) and production build passed — 69 test files / 500 tests passed.
- Visual: full suite passed — 91 passed / 7 skipped across desktop (1440 px) and mobile (390 px); Agenda and Committee participation screenshots inspected at both sizes.
- Migration/lifecycle: `tests/test_defence_agenda.py` covers teacher roles and supervision, dual-profile own-defence exclusion, provisional exclusion, 30-day window and past marking, RFC 5545 escaping/folding/ETag/304/idempotence, reschedule UID/`SEQUENCE` continuity, bounded cancellation tombstone expiry, deadline-expiry revision, committee replacement old/new teachers, `0047` backfill/downgrade, and DST conversion; `tests/test_p36_migrations.py` includes `0047` in the linear chain.
- Documentation: `make architecture-html` rebuilt; terminology, API conventions, authorization model, security baseline, database conventions, frontend style guide, architecture, teacher manual, Phase 3 index and this record updated.
- Supported-client re-import verification: deterministic re-import semantics are covered at contract level (stable UID, monotonic `SEQUENCE`, `STATUS:CANCELLED` within the bounded window); client-specific application of updates and cancellations varies and is documented as such, without a universal deletion claim.
- <mark class="revision">Parser and re-import tests: `icalendar` 7.3.3 parses every generated export in `tests/test_defence_agenda.py`; the client model verifies initial creation, idempotent repeats, stale-snapshot rejection, reschedule updates, cancellation, tombstone expiry, deadline expiry, replacement old/new teacher, past, provisional/empty and reschedule-then-cancel re-imports. `tests/test_defence_agenda.py` 13 passed, `ruff`, `mypy`, `pip check`, and `pip-audit` (`0` vulnerabilities) passed with the new dev-only dependency.</mark>

## 6. Pending jobs

| Job | Scope | Status |
|---|---|---|
| Confirm owner decisions D1–D7 | Resolve §3.2 and promote the amendment to `Accepted` | Done — 2026-12-24 |
| Extend the personal defence read model/agenda | Role context, confirmed-only teacher duty scope (exclude own student defence for dual-profile users), chronological **Agenda** with upcoming plus past 30 days on `/my-defence`, direct left-rail **Agenda** entry opening the agenda directly, explicit **Past** badge and muted treatment for past appointments, two tabs with **Agenda** first/default and **Committee participation** second containing exclusions when present, links to authorized thesis/dossier targets | Done — 2026-12-24 |
| Define the calendar projection contract | Persisted event key/revision migration, stable UID, monotonic `SEQUENCE`, bounded cancellation/tombstone behaviour, timezone handling, deterministic output, and bounded window | Done — 2026-12-24 |
| Implement authenticated `.ics` download | RFC 5545 serializer/endpoint, `Content-Type`/filename, escaping/folding, ETag/idempotence tests, and supported-client re-import verification | <mark class="revision">Done — 2026-12-24 (parser-based `icalendar` validation and client-style re-import tests across create/update/stale/cancel/expiry/replacement/past/empty/chained cases; real client application varies and is stated as such)</mark> |
| Decide and, if accepted, implement subscription | Dropped with D3: no subscription service, capability URL, feed endpoint, or token persistence | Dropped — 2026-12-24 |
| Update documentation and tests | Terminology register, teacher manual, architecture revision, authorization/security guides, OpenAPI/client, and full-state/idempotence/DST/role matrix coverage | Done — 2026-12-24 |
