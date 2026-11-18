<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 10 | 2026-11-18 | Implemented the slots-form improvements and completed the blackout-release frontend; `make check` and `make visual` are green. | — |
| 9 | 2026-11-18 | Accepted the blackout-release plan amendment and implemented its backend endpoint; the frontend release action remains gated on visual approval. | — |
| 8 | 2026-11-18 | Filed bugs-002 for the people-policy tabs, availability table and drawer, and overlap validation. | — |
| 7 | 2026-11-18 | Filed the P2.1 slots-form improvement report and the blackout-release plan amendment; recorded that P2.1 is not yet accepted and implementation is gated on visual approval. | — |
| 6 | 2026-11-18 | Kicked off P2.1 and marked it in progress. | `3276574` |
| 5 | 2026-11-18 | Closed P2.0 after the plan-approval detail-register review. | `b8ffa6d` |
| 4 | 2026-11-18 | Approved the Phase 2 plan and updated the phase status and next step. | `f8beddb` |
| 3 | 2026-11-18 | Recorded the draft plan for approval, linked plan-level register items, and updated the next step. | `3f67141` |
| 2 | 2026-11-18 | Adopted the detail-control working agreement, added the phase contract and detail register, and set `plan.md` as the next step. | `03f1bb8` |
| 1 | 2026-11-14 | New document. Phase 2 phase index and planning status. | `ef197ac` |

# Phase 2 — Enrolment, committees, and scheduling

**Status:** P2.1 in progress; not accepted; P2.2 not started.<br />
**Baseline:** Phase 1 technically complete at schema head `0020_topic_request_closed_reason`<br />
**Outcome:** An inscribed thesis can be declared eligible, enrolled in a term and defence call, assigned a valid committee, and appointed a defence date, time, and room through an auditable scheduling run.<br />
**Source:** [Architecture §16 delivery roadmap](../../architecture.md#16-delivery-roadmap), §§7.4–7.5, §8.2, §9, and §10.1

## 1. Phase status

Phase 1 is technically complete. The owner has indicated it can be considered finished for planning purposes; the historical owner and reviewer signatures in the [Phase 1 acceptance record](../phase-1/acceptance.md) remain pending governance items. The open Phase 1 carry-overs are recorded in the [planning brief](planning-brief.md#7-phase-1-carry-over).

The Phase 2 phase-level decisions D1–D18, D18a, and D18b are accepted and frozen. Detail handling follows the [detail-control working agreement](detail-control.md), adopted as a trial through Phase 2 acceptance.

## 2. Planning records

| Document | Purpose | Status |
|---|---|---|
| [planning-brief.md](planning-brief.md) | Scope, baseline gap analysis, accepted decisions, and work-package outline | Frozen for phase-level decisions |
| [detail-control.md](detail-control.md) | Detail-control working agreement (Phase 2 trial) | Accepted |
| [detail-register.md](detail-register.md) | Cross-package and deferred detail inbox | Active |
| [plan.md](plan.md) | Package map, package contracts, interfaces, and sequencing | Approved — 2026-11-18 |
| `acceptance.md` | Phase 2 acceptance evidence | Not started |
| `handoff.md` | Phase 2 handoff to Phase 3 | Not started |

The Phase 2 plan must be approved before implementation starts. The brief is not an implementation contract; the plan is.

### 2.1 Delivery records

| Record | Type | Status | Scope |
|---|---|---|---|
| [bugs-001.md](bugs-001.md) | Bug report | <mark class="revision">Implemented</mark> | Slots admin form improvements |
| [plan-amend-001-blackout-release.md](plan-amend-001-blackout-release.md) | Plan amendment | <mark class="revision">Implemented</mark> | Single room-blackout release action |
| [bugs-002.md](bugs-002.md) | Bug report | Open | People policy tabs, availability table and drawer, and overlap validation |

<mark class="revision">The slots-form improvements and the blackout-release frontend are implemented and verified. `bugs-002` remains open. P2.1 is still not accepted.</mark>

## 3. Phase contract

The phase contract is the stable reference for detail triage. It summarizes the accepted commitments; the planning brief keeps the detail. A detail that cannot name one of these terms is not phase-level.

**Outcome.** An inscribed thesis can be declared eligible, enrolled in a term and defence call, assigned a valid committee, and appointed a defence date, time, and room through an auditable scheduling run.

**Acceptance evidence.** The Phase 2 definition of done in the [planning brief §13](planning-brief.md#13-definition-of-done-draft); the migration chain on fresh and populated databases; `make check` and `make visual`; and the `acceptance.md` record with evidence.

**In planning scope**

- Student eligibility and academic-state gates for TFE enrolment.
- Registrar task/event console extension and versioned CSV exchange for eligibility, enrolment, and people onboarding.
- Thesis attempts and confirmed term enrolment.
- Committee policy, batch appointment, rule traces, issues, and online replacement.
- Rooms, defence slots, room blackouts, scheduling policy, scheduling runs, and defence appointments.
- Role-specific UI, notifications, authorization, audit, migrations, and tests.

**Outside Phase 2**

- Manuscripts, submissions, plagiarism/format checks, and approver review (Phase 3).
- Defence acts, attendance, evaluations, results, honors, public directory, retention, and grade transfer (Phase 4–5).
- Direct registrar integration, corporate OIDC, object storage, and PostgreSQL replacement (Phase 6).

**Irreversible interfaces and invariants**

- Versioned CSV template and registrar event contract (D4).
- Idempotent inbound events with dedupe keys.
- Attempts are created only by confirmed enrolment, start as `ENROLLED`, and have no pre-enrolment state (D12 / I37).
- One active attempt per thesis and term; one attempt per thesis, term, and call.
- One slot per defence appointment; room concurrency limits (D9).
- No hard constraint is relaxed silently; manual intervention is audited.
- Authorization and privacy boundaries: role matrix, private notes, and student-safe projections.
- Migration chain from `0020_topic_request_closed_reason`.

## 4. Next step

1. P2.1 is in progress; start P2.2 in parallel.
2. Keep focused specs just-in-time: the CSV spec at P2.2 kickoff, the committee and service spec at P2.4 kickoff, and the scheduling and CP-SAT spec at P2.6 kickoff.
3. Close package-local details in the spec and tests; use the [detail register](detail-register.md) only for cross-package or deferred items.
4. Record package progress and acceptance evidence as packages complete.
