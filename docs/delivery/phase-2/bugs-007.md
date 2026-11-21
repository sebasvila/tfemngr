# bugs-007 — Phase 2 human-verification follow-up observations

- **Phase:** 2
- **Type:** Bug report (multi-observation)
- **Status:** Open — collecting observations
- **Opened:** 2026-11-21
- **Reported by:** Project owner
- **Related:** [plan.md](plan.md) §4 P2.9; [human fixture data catalogue](../../operations/human-verification-fixtures.md); [bugs-006](bugs-006.md)
- **Applied:** —
- **Verification:** —

## Purpose

This file collects multiple independent Phase 2 human-verification bugs so they
can be triaged together without opening one file per observation. Add each
report as an `## Observation N` section with the same shape as bugs-005 and
bugs-006: original report, assessment, fix, verification, and follow-ups.

Triage and any fix require an explicit owner order.

## Observations

### Observation 1 — Phase 1 fixture student registrar IDs are not reconciled

- **Status:** Implemented — 2026-11-21

#### Original report

> Run `make human-verify-up`; then run
> `make human-verify-fixtures FIXTURE_SCENARIO=ordinary-single`. Fails with
> message `Fixture error: The CSV batch 'hv-hv-el-001.csv' ended APPLIED: row 2:
> ROW_UNKNOWN_REFERENCE The student does not exist.`

#### Reproduction

1. Start from a fresh human-verification stack with `make human-verify-up`.
2. Apply the Phase 2 overlay with
   `make human-verify-fixtures FIXTURE_SCENARIO=ordinary-single`.
3. The apply stops while processing the eligibility CSV for `ordinary-single`.

Confirmed on a fresh migrated database by running the Phase 1
`backend.cli.human_verification fixture` command followed by
`backend.cli.fixtures apply --scenario ordinary-single`.

#### Assessment

**Confirmed.** The Phase 1 fixture and P2.9 do not agree on the student
registrar identifier.

- The Phase 1 fixture creates `stud1`–`stud4` with
  `registrar_user_id = REG-STUD1` … `REG-STUD4`.
- P2.9 L0 reuses the existing person by email but does not reconcile the
  existing `Student` profile. Its persona contract expects
  `HV-REG-STUD1` … `HV-REG-STUD5`.
- The `ordinary-single` eligibility CSV references `HV-REG-STUD1`.
  `EligibilityApply._scope` looks up the student by that registrar ID, finds
  none, and returns `ROW_UNKNOWN_REFERENCE — The student does not exist.`
- A database dump after the failure shows `stud1`–`stud4` still on
  `REG-STUDx`; `stud5` is on `HV-REG-STUD5` because P2.9 created that persona
  itself.

This is not a CSV-format problem. It is a cumulative-fixture reconciliation
gap: L0 must update the profiles of existing Phase 1 personas, not only create
missing ones. The existing P2.9 tests bootstrap only the `admin` account, so
they never exercise the Phase 1 → P2.9 transition.

The filename `hv-hv-el-001.csv` is a cosmetic double prefix from the fixture
helper (`hv-` plus the `HV-EL-001` reference). It is not the cause.

#### Fix

- In L0 persona reconciliation, when a student person already exists, update
  the existing student profile’s `registrar_user_id`, degree, and status to the
  P2.9 contract through the people/directory service.
- Add a regression test that applies the Phase 1 human-verification fixture
  first, then `ordinary-single`, and asserts the scenario completes and
  `verify` passes.
- Check the same transition for teacher profiles, roles, and credentials, even
  though the current failure stops earlier.

#### Verification

Implemented 2026-11-21. L0 now reconciles existing Phase 1 student profiles
(`registrar_user_id`, degree, and status) and teacher profiles (`full_time`,
area links, and degree links) through the people service. A partial
`ordinary-single` thesis is no longer treated as complete. A regression test
applies the Phase 1 fixture first, then `ordinary-single`, and asserts the
scenario, profile reconciliation, and catalogue checks. The full fixture suite
passes 29 tests, and a clean `human-verify-up` followed by
`human-verify-fixtures FIXTURE_SCENARIO=ordinary-single` now succeeds on the
HV stack. CI `44944024787` passed Backend, Frontend, PostgreSQL, and
Containers; secret scan `44944024881` passed.

The `hv-hv-el-001.csv` filename prefix remains cosmetic and does not affect the
fix.
