# plan-amend-003 — Human fixture tool

- **Phase:** 2
- **Type:** Plan amendment
- **Status:** In progress — first increment implemented 2026-11-21; `clerk-review` required next; optional extensions pending
- **Opened:** 2026-11-21
- **Supersedes:** —
- **Source:** Owner request from the Phase 2 human-test review, 2026-11-21
- **Related:** [plan.md](plan.md); [planning brief](planning-brief.md) §12–§13; [human verification plan](../../operations/workflow-human-verification-plan.md); [runbook](../../operations/runbook.md)
- **Data catalogue:** [human-verification-fixtures.md](../../operations/human-verification-fixtures.md) — the human-facing inventory of accounts, records, states, and counts per level and scenario
- **Evaluation-time design:** [amend-evaluation-time-and-simulation.md](../pending/amend-evaluation-time-and-simulation.md) — pending platform proposal; not part of this amendment's first increment
- **Plan integration:** [plan.md](plan.md) §3 package map and §4 P2.9
- **Kickoff:** 2026-11-21; owner: Project owner; first-increment contract frozen
- **Implementation:** First increment implemented (CLI, L0–L2, ordinary-single); `clerk-review` required next; optional extensions pending
- **Verification:** —

## 1. Requirement delta

The current fixture surface is flat and Phase 1-oriented:

- `make seed` creates foundation settings, academic reference data, two teachers, two students, and one external advisor. It creates no rooms, slots, theses, attempts, committees, or appointments.
- `make human-verify-up` creates the disposable human-verification accounts and minimum reference data. It is sufficient for login, role, topic, and Phase 1 checks, but not for Phase 2 committee and scheduling walks.
- The foundation E2E and load scenarios contain useful Phase 2 seed logic, but they are test-specific and not safe or convenient as human fixtures.

At the current data-model depth, a human tester cannot reach many Phase 2 states without hand-building the chain: academic reference → thesis and enrolment → committee → resources → appointment. The owner wants cumulative population levels for human testing, starting with identities and reference data and ending with scheduling states.

This amendment adds a CLI-only, development/test-only fixture tool. It does not add domain behaviour, UI, or production seeding.

## 2. Decision

### 2.1 Tool contract

- **CLI-only.** No admin screen, no new frontend route, and no production seed path.
- **Service-first.** Every domain state transition goes through the existing service layer, so fixtures exercise the same authorization, state machines, audit, outbox, and scheduling code as real users.
- **Cumulative levels.** L0–L5 build on each other. A scenario composes levels and applies stateful steps.
- **Idempotent.** Re-running a level or scenario repairs or skips; it never duplicates.
- **Namespaced.** Fixture records use stable `HV-*` codes, emails, titles, and dedupe keys.
- **Deterministic.** Fixture dates use an explicit anchor or fixture clock, not `utc_now()` scattered through builders.
- **Disposable-stack reset.** The normal reset is a full human-verification stack reset. Per-level delete operations are not part of the first increment.

### 2.2 Service-first rule

The fixture runner uses real services:

| Concern | Service |
|---|---|
| Academic years, terms, degrees, areas, calls, rooms, slots, blackouts, parameters | `ReferenceDataService` |
| Persons, accounts, profiles, roles, scopes | `DirectoryService` and `UserAdminService` |
| Topics, requests, theses, agreements | `TopicService` and `ThesisService` |
| Eligibility, confirmed enrolment, attempts, term outcomes | `RegistrarImportService` and the registered apply handlers |
| Committee runs, issues, replacements | `CommitteeService` |
| Scheduling runs, confirmation, moves, reschedules, cancellation | `SchedulingService` |
| Solver execution | `SchedulingWorker` in-process |
| Notifications and audit | Real service writes; the background worker or a bounded drain delivers email |

The fixture actor is built from a real persistent user with the code-defined `SUPERUSER` permissions. Services receive a normal `Actor` and `RequestContext`; the tool does not invent permissions or bypass service checks.

### 2.3 Narrow exceptions

- Known fixture passwords and TOTP secrets are development credentials, not domain state. A narrow dev-only helper may set them.
- A full-stack reset uses the disposable Compose project, not domain delete services.
- A fixture clock or `--anchor` date is allowed so deadlines and defence periods are reproducible.
- A direct read-only query is allowed in `verify`; it does not mutate state.

No direct insert or state mutation for business records is allowed in the first increment. If a required state has no service path, the amendment is revised before adding a bypass.

## 3. Levels

| Level | Contents | Unlocks |
|---|---|---|
| **L0 — Identity** | Staff, teacher, external, and student personas; accounts, profiles, roles and scopes, locale, MFA, first-login and disabled states; the minimal active degree set for the student FK | Login, navigation, role visibility, account administration, MFA |
| **L1 — Academic reference** | Academic year; past, current, and future terms; single and double degrees with bases; knowledge areas; ordinary and additional calls; enrolment windows, deadlines, issue cutoff; teacher area/degree links; student academic state | Reference screens, term calendar, topic/request workflow, eligibility setup |
| **L2 — Scheduling resources** | Rooms with capacity `1`, `N`, and disabled; call slot patterns; generated slots; blackouts; `K`, concurrency cap, solver limit | Room/slot administration and scheduling configuration validation |
| **L3 — Thesis pipeline** | Topics and requests in multiple states; inscribed theses; supervisors and external advisors; registrar tasks/events; eligibility decisions; ordinary, late, additional, and cancelled attempts; term outcomes; availability exclusions | Eligibility/enrolment, attempt reads, My Thesis, committee prerequisites |
| **L4 — Committees** | Committee runs, active and superseded committees, members and rule traces, diagnostics, issues, pre- and post-scheduling replacements, service projection | Committee screens, reviewer queues, teacher committee service, replacement flows |
| **L5 — Scheduling** | Provisional and confirmed appointments, confirmation, moves, reschedules, cancellations, history, infeasible and unknown runs, stale resources, notifications, outbox, audit | Scheduling screens, student and teacher appointment views, diagnostics, notifications |

L0 includes the minimal active degree set required by the student personas (`GINF`, `GTIC`, and `DDST`) solely because `Student.degree_id` is non-null. L1 reuses and enriches that degree set; it does not create duplicates.

There is no `Course` entity. “Planned courses” was a typo; L1 covers degree, area, term, and call planning only.

## 4. Scenarios

Scenarios compose levels and stateful service actions:

| Scenario | Status | Composition |
|---|---|---|
| `ordinary-single` | Implemented | L0–L5; one single-degree thesis, valid committee, confirmed ordinary appointment |
| `clerk-review` | Required next | Same ordinary data; provisional appointment ready for confirmation or move |
| `ddst-additional` | Optional | DDST student, base-degree committee eligibility, additional call, confirmed appointment |
| `replacement-review` | Optional | Open issue and pre- or post-scheduling replacement in the reviewer queue |
| `infeasible` | Optional | Committee or scheduling run with diagnostics and a reconciliation task |
| `stale-resources` | Optional | Blackout or room change invalidating a provisional appointment |
| `notification-matrix` | Optional | Confirmed, rescheduled, cancelled, and replacement outbox events |
| `coordinator-scope` | Optional | Two degrees, coordinator scoped to one, records on both sides |

`clerk-review` is a required Phase 2 clerk scheduling-review state, not an
optional extension. It reuses the `ordinary-single` thesis, committee, and run
and leaves the appointment provisional. The optional extensions are listed in
§12.1.

### 4.1 Human-facing data catalogue

The detailed inventory is in
[human-verification-fixtures.md](../../operations/human-verification-fixtures.md).
It lists the exact accounts, codes, titles, states, counts, and expected UI
observations for each level and scenario, including:

- the 17 accounts and 18 persons in the L0 base pack;
- the academic year, terms, degrees, calls, rooms, slots, and blackouts in L1–L2;
- the thesis, eligibility, attempt, committee, issue, replacement, run, and
  appointment records in L3–L5;
- the final state and tester checks for every scenario.

The catalogue is part of this amendment's contract. The fixture `status` and
`verify` output must match it, and any level or scenario change updates both.

The first increment implements `ordinary-single`. `clerk-review` is the required next scenario; the remaining scenarios require a separate order.

### 4.2 Time-dependent scenarios

Time-dependent probes are minimal snapshot pairs for human testing, not the
primary long-term mechanism. The first pair is:

| Probe | Defence starts | `K` | Cutoff | Expected |
|---|---:|---:|---|---|
| `issue-window-open` | `A+21` | 2 | `A+7 00:00` | Issue filing accepted; form enabled |
| `issue-window-closed` | `A+14` | 2 | `A 00:00` | Issue filing returns `409 COMMITTEE_ISSUE_CUTOFF_PASSED` |

Both probes reuse the L0–L4 committee data and differ only in the call dates
and the resulting `issue_window_open` state. They prove the visible open and
closed states without changing any clock. The exact one-second boundary remains
covered by the automated clock-injected test.

This snapshot approach does not scale to every window and deadline. A separate
[pending evaluation-time amendment](../pending/amend-evaluation-time-and-simulation.md)
records the design for request-scoped domain time, server-authoritative UI
time, and a training simulation. That proposal is not part of this amendment's
first increment and must be ordered separately.

## 5. CLI and Make contract

```bash
python -m backend.cli.fixtures apply --level 0
python -m backend.cli.fixtures apply --level 1
python -m backend.cli.fixtures apply --level 2
python -m backend.cli.fixtures apply --scenario ordinary-single
python -m backend.cli.fixtures status
python -m backend.cli.fixtures verify
python -m backend.cli.fixtures accounts
```

Common options:

- `--anchor YYYY-MM-DD` for deterministic fixture dates.
- `--dry-run` to print planned actions without mutation.
- `--json` for machine-readable status and manifests.
- `--actor-login` to choose an existing superuser; the default is the human-verification `admin`.

Make targets:

```bash
make fixture FIXTURE_LEVEL=0
make fixture FIXTURE_SCENARIO=ordinary-single
make fixture-status
make fixture-verify
make human-verify-fixtures FIXTURE_SCENARIO=ordinary-single
```

`human-verify-up` loads the Phase 1 fixture only. The Phase 2 levels and
scenarios are applied with `human-verify-fixtures`; `human-verify-up` does not
accept a Phase 2 scenario name.

`apply` prints created, updated, and skipped counts, the manifest, and the next useful URL or login. `verify` fails with the specific invariant and entity ID.

## 6. Naming, idempotency, and manifest

Natural keys:

```text
HV-GINF, HV-DDST, HV-2026-2027, HV-T1, HV-ORD, HV-ADD
hv.stud1@example.com, hv.teacher1@example.com
[HV ordinary-single] ...
```

The runner stores a small manifest in the runtime directory:

```json
{
  "scenario": "ordinary-single",
  "schema_head": "0033_defence_call_issue_cutoff",
  "anchor": "2026-11-21",
  "ids": {
    "call_id": "...",
    "attempt_id": "...",
    "committee_id": "...",
    "run_id": "...",
    "appointment_id": "..."
  }
}
```

On re-run:

- Validate that manifest IDs still exist.
- Reuse reference and people records by natural key.
- Skip a completed scenario when its state is already present.
- If the database was reset, discard the manifest and recreate.
- Do not repair user-created records that merely share a broad code or title.

## 7. Reset

The normal reset is the disposable stack:

```bash
make human-verify-reset
```

For a development stack, the existing `make dev-reset-data` remains the destructive reset and requires its current confirmation.

No per-level deletion is promised in the first increment. Adding one would either bypass services or require new delete commands; that is a separate decision.

## 8. Verification

`verify` is read-only and checks at least:

- one active attempt per thesis and term;
- one active committee per attempt and three distinct members with valid roles;
- one active appointment per attempt;
- confirmed appointments are pinned and have confirmation evidence;
- every appointment slot belongs to its call and room capacity is respected;
- no provisional appointment appears in student projections;
- expected outbox and audit rows exist for confirmed, rescheduled, and cancelled states;
- fixture counts match the requested level or scenario.

Verification uses database reads, not services, so it can detect a service bug rather than trusting the same path that created the data.

## 9. Plan impact

Integration effect:

- P2.9 is added to the package map with dependencies P2.1–P2.7.
- P2.1–P2.8 contracts remain unchanged.
- CLI and Make interfaces only; no API, permission, migration, frontend, or domain-model change.
- Adds `tests/test_cli_fixtures.py` and a fixture smoke check on a migrated database.
- Adds `docs/operations/human-verification-fixtures.md` and links it from the [human verification plan](../../operations/workflow-human-verification-plan.md) and [runbook](../../operations/runbook.md).
- Keeps fixture tooling out of the production seed path.

P2.8 and this amendment are independent. This work must not be folded into P2.8 without a separate owner order.

## 10. Acceptance tests

- L0 applies on a fresh migrated database and creates the expected personas, accounts, roles, and known credentials.
- L0 applies twice without duplicate people or accounts.
- L1 applies after L0 and creates the academic year, terms, degrees, areas, calls, and teacher/student links.
- L2 applies after L1 and creates rooms, slot patterns, slots, blackouts, and call parameters.
- `ordinary-single` reaches a completed committee, completed scheduling run, and confirmed appointment through services.
- Re-applying the scenario is idempotent.
- `verify` passes after a clean scenario and fails with a specific entity when an invariant is broken.
- The tool refuses to run outside `development` or `test`.
- The CLI help and JSON output are stable enough for scripts.
- `status` and `verify` match the counts, codes, and expected states in the [data catalogue](../../operations/human-verification-fixtures.md).

## 11. Out of scope

- An admin or developer UI.
- A new `Course` or subject entity.
- Production seeding or production demo data.
- Load and capacity data.
- Per-level deletion or reset services.
- Direct inserts for business state.
- Global clock changes, evaluation-time simulation, or training simulation; these
  are recorded in the separate pending amendment.
- Changes to P2.1–P2.8 domain behaviour.
- Replacing the E2E or load-test fixtures; they remain test contracts.

## 12. Sequencing

Only after an explicit owner order:

1. **First increment — complete 2026-11-21:** CLI/context/manifest/status/verify scaffolding; L0–L2 via services; `ordinary-single` through a confirmed appointment; tests and documentation.
2. **Required next:** `clerk-review` — reuse the ordinary data, leave the appointment provisional, and verify clerk confirmation, provisional move, bulk-confirm gating, and provisional-hidden projections.
3. **Optional extensions:** the scenarios in §12.1, including `ddst-additional` and `replacement-review`, only after `clerk-review` is accepted.

Each increment ships with its own acceptance evidence; the later increments are not implied by starting the first.

### 12.1 Optional extensions

`clerk-review` is the required next increment, not an optional extension. The
scenario coverage review identified the gaps below as optional extensions, not
promised scope:

| Optional extension | Adds |
|---|---|
| `late-enrolment` | Late ordinary attempt, single-attempt committee run, and single-thesis scheduling with existing firm appointments fixed |
| `availability-exclusion` | Reduced load and call-scoped leave; committee and replacement revalidation; teacher self-view and private notes |
| `post-scheduling-replacement` | Confirmed appointment, issue, fixed replacement, history preservation, and staff notifications |
| `registrar-imports` | Eligibility, enrolment, and onboarding CSV dry-run/apply; duplicate rows, unknown IDs, row errors, and re-upload idempotency |
| `eligibility-review` | Pending, negative, and reconciliation results; milestone and email behaviour; past-deadline later-term guidance |
| `object-access` | Unrelated teacher, student, and coordinator denial; provisional appointments and diagnostics stay staff-only |
| `room-concurrency` | Room capacity `2` accepts two appointments in one slot and rejects the third |
| `committee-diagnostics` | Committee run with blocking rules and a reconciliation task |
| `audit-outbox-review` | Human inspection of audit events, outbox history, and notification recipients |

Secondary gaps can be folded into these scenarios rather than creating a new
scenario for every case: individual confirmation into `clerk-review`, and
teacher availability self-view into `availability-exclusion`.

Decision rule:

- None of these extensions is scheduled by this amendment.
- Each requires an explicit owner decision after the preceding scenario set is
  implemented and accepted.
- The owner may reorder, combine, or drop them based on training and bug-review
  feedback.
- Selecting an extension updates the [data catalogue](../../operations/human-verification-fixtures.md),
  the `status`/`verify` expectations, and the acceptance tests in the same
  increment.

## 13. Open question

- **Level 0 student personas:** the proposed default includes one minimal active degree so L0 can cover student accounts. The alternative is to move student personas to L1 and keep L0 to staff, teacher, and external accounts. The amendment assumes the first option unless the owner changes it.

## 14. Implementation record

- **2026-11-21 — slice 1.** Added `backend/cli/fixtures` with the fixture
  context, manifest, declarative specs, L0–L2 service-first levels, read-only
  `status`/`verify`, account printing, and the `apply/status/verify/accounts`
  CLI. Added Make targets `fixture`, `fixture-status`, `fixture-verify`, and
  `human-verify-fixtures`. Added `tests/test_cli_fixtures.py` covering L0–L2,
  idempotency, the production guard, and the CLI. The catalogue checks pass.
- **2026-11-21 — slice 2.** Added `ordinary-single`: published topic, student
  request, owner acceptance, student agreement, registrar inscription,
  eligibility and enrolment CSV application, committee run, scheduling run,
  and bulk confirmation. Added scenario idempotency, `status`/`verify` checks,
  CLI `--scenario`, Make support, and tests. The first increment is complete.
- **Required next — `clerk-review`.** The ordinary scenario data must be
  replayed with the appointment left provisional, covering clerk confirmation,
  provisional move, bulk-confirm gating, and provisional-hidden projections.
- **Optional — remaining scenarios.** The §12.1 extensions remain pending and
  are not part of the required next increment.

## 15. Revision history

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-11-21 | New document. First proposed contract for the human fixture tool. | — |
| 2 | 2026-11-21 | Added the human-facing data catalogue and required `status`/`verify` to match it. | — |
| 3 | 2026-11-21 | Added interim issue-window snapshot probes and linked the pending evaluation-time and training-simulation proposal. | — |
| 4 | 2026-11-21 | Added optional scenario extensions for the known coverage gaps; none is scheduled until the preceding scenarios are implemented and accepted. | — |
| 5 | 2026-11-21 | Integrated into the plan as P2.9 and prepared the kickoff; implementation not started. | — |
| 6 | 2026-11-21 | Implemented P2.9 slice 1: CLI, manifest, L0–L2, status/verify, Make targets, and tests; slice 2 pending. | — |
| 7 | 2026-11-21 | Implemented P2.9 slice 2: ordinary-single through confirmed appointment, scenario verification, idempotency, CLI/Make support, and tests; first increment complete. | — |
| 8 | 2026-11-21 | Corrected scenario taxonomy: `clerk-review` is the required next scenario, not optional; fixed the Phase 1/Phase 2 command distinction and coverage statuses. | — |
