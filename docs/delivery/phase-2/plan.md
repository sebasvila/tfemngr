<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-11-18 | New document. Skeleton for the Phase 2 package map; package contracts are not yet written or approved. | `03f1bb8` |

# Phase 2 plan — Enrolment, committees, and scheduling

- **Phase:** 2
- **Type:** Plan
- **Status:** Draft skeleton — not approved
- **Baseline:** Phase 1 technically complete at schema head `0020_topic_request_closed_reason`
- **Phase contract:** [Phase 2 README §3](README.md#3-phase-contract)
- **Working agreement:** [detail-control.md](detail-control.md)
- **Register:** [detail-register.md](detail-register.md)
- **Acceptance:** `acceptance.md` — not started

## 1. Purpose

This plan turns the phase contract into a package map. It defines each package's
interfaces, dependencies, acceptance tests, and detail budget. It does not
resolve package-local details; those close in the package spec or tests.

The plan is the implementation contract. The planning brief is the accepted
policy record; the phase README is the phase contract summary.

## 2. Package map

| Package | Contract focus | Depends on | Spec kickoff | Status |
|---|---|---|---|---|
| P2.0 Policy record | Plan, package contracts, working agreement | — | — | Next |
| P2.1 Academic state and reference data | Academic state, availability, rooms, slots, per-call parameters | P2.0 | Package-local | Skeleton |
| P2.2 Registrar bus and CSV | Task/event console, versioned CSV, idempotent events | P2.0 | CSV spec | Skeleton |
| P2.3 Eligibility and enrolment | Candidate eligibility, eligibility import, enrolment, attempts | P2.1, P2.2 | Uses CSV spec | Skeleton |
| P2.4 Committee engine | Candidate generation, constraints, fairness, rule traces | P2.3 | Committee and service spec | Skeleton |
| P2.5a Committee issues and pre-scheduling replacement | Issue filing, review, replacement before a firm appointment | P2.4 | Package-local | Skeleton |
| P2.5b Post-scheduling replacement | Fixed-appointment replacement, revalidation, diagnostics | P2.5a, P2.6 | Package-local | Skeleton |
| P2.6 Scheduling engine | CP-SAT, slots, rooms, provisional and firm appointments | P2.4, P2.1 | Scheduling and CP-SAT spec | Skeleton |
| P2.7 UI and notifications | Role-specific screens, copy, notifications | P2.2–P2.6, P2.5b | Package-local | Skeleton |
| P2.8 Quality and documentation | Invariants, authorization, E2E, load, OpenAPI, docs | P2.1–P2.7 | — | Skeleton |

## 3. Package contract template

Every package contract must state:

- **Outcome** — the observable result of the package.
- **Inputs and outputs** — data, events, and user-visible effects.
- **Interfaces** — API, CSV, events, and UI contracts that other packages rely on.
- **Dependencies** — packages and decisions that must be settled first.
- **Acceptance tests** — the tests that prove the contract, including negative and authorization cases.
- **Out of scope** — what the package deliberately does not do.
- **Detail budget** — the planning effort cap and the defaults to apply when it is reached.
- **Spec link** — the just-in-time spec, when the package has one.

Package contracts are written here as the plan is filled in. A package-local
detail that is not an interface or an acceptance test does not belong in this
section; it belongs in the package spec.

## 4. Interfaces and sequencing

The package order follows the planning brief §5:

- P2.0 precedes everything.
- P2.1 and P2.2 can run in parallel.
- P2.3 follows both.
- P2.4 precedes P2.6.
- P2.5a follows P2.4; P2.5b follows P2.5a and P2.6.
- P2.7 starts when the first API contract is stable and ships each screen with its API, tests, and copy.
- P2.8 runs continuously and closes the phase.

Cross-package interfaces to fix in the plan:

- registrar CSV and event contract;
- attempt and committee contract;
- committee and appointment contract;
- notification and audit contract;
- authorization and student-safe projection boundaries.

## 5. Specs and detail closure

Focused specs are just-in-time:

| Spec | Package | Kickoff |
|---|---|---|
| CSV/task contract and template versions | P2.2 | P2.2 start |
| Committee rules, rule trace, service projection, and fairness | P2.4 | P2.4 start |
| Scheduling model, slot patterns, rooms, and CP-SAT | P2.6 | P2.6 start |

A local detail closes in the package spec or test. It enters the
[detail register](detail-register.md) only if it crosses a package boundary or
must be deferred beyond the package. Defects go to `bugs-NNN`; scope changes go
to `plan-amend-NNN`.

## 6. Verification and acceptance

- Package acceptance tests are defined in each package contract.
- The phase definition of done is in the [planning brief §13](planning-brief.md#13-definition-of-done-draft).
- The migration chain runs on fresh and populated databases.
- `make check` and `make visual` pass.
- The `acceptance.md` record is written only after implementation evidence exists.

## 7. Plan approval checklist

- The phase contract is unchanged, or each change is explicitly recorded.
- Every package has an owner, a contract, interfaces, dependencies, acceptance tests, and a detail budget.
- No open phase-level item lacks an owner, a decide-by milestone, and a default.
- Specs are scheduled at package kickoff, not all before approval.
- The [detail register](detail-register.md) has been reviewed and is small.
