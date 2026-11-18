<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-11-18 | Adopted the detail-control working agreement, added the phase contract and detail register, and set `plan.md` as the next step. | `03f1bb8` |
| 1 | 2026-11-14 | New document. Phase 2 phase index and planning status. | `ef197ac` |

# Phase 2 — Enrolment, committees, and scheduling

**Status:** <mark class="revision">Planning — phase-level decisions accepted and frozen; `plan.md` is next. No implementation has been approved.</mark><br />
**Baseline:** Phase 1 technically complete at schema head `0020_topic_request_closed_reason`<br />
**Outcome:** An inscribed thesis can be declared eligible, enrolled in a term and defence call, assigned a valid committee, and appointed a defence date, time, and room through an auditable scheduling run.<br />
**Source:** [Architecture §16 delivery roadmap](../../architecture.md#16-delivery-roadmap), §§7.4–7.5, §8.2, §9, and §10.1

## 1. Phase status

Phase 1 is technically complete. The owner has indicated it can be considered finished for planning purposes; the historical owner and reviewer signatures in the [Phase 1 acceptance record](../phase-1/acceptance.md) remain pending governance items. The open Phase 1 carry-overs are recorded in the [planning brief](planning-brief.md#7-phase-1-carry-over).

<mark class="revision">The Phase 2 phase-level decisions D1–D18, D18a, and D18b are accepted and frozen. Detail handling follows the [detail-control working agreement](detail-control.md), adopted as a trial through Phase 2 acceptance.</mark>

## 2. Planning records

| Document | Purpose | Status |
|---|---|---|
| [planning-brief.md](planning-brief.md) | Scope, baseline gap analysis, accepted decisions, and work-package outline | <mark class="revision">Frozen for phase-level decisions</mark> |
| <mark class="revision">[detail-control.md](detail-control.md)</mark> | <mark class="revision">Detail-control working agreement (Phase 2 trial)</mark> | <mark class="revision">Accepted</mark> |
| <mark class="revision">[detail-register.md](detail-register.md)</mark> | <mark class="revision">Cross-package and deferred detail inbox</mark> | <mark class="revision">Active</mark> |
| `plan.md` | <mark class="revision">Package map, package contracts, interfaces, and sequencing</mark> | <mark class="revision">Next</mark> |
| `acceptance.md` | Phase 2 acceptance evidence | Not started |
| `handoff.md` | Phase 2 handoff to Phase 3 | Not started |

The Phase 2 plan must be approved before implementation starts. The brief is not an implementation contract; the plan is.

## 3. <mark class="revision">Phase contract</mark>

<mark class="revision">The phase contract is the stable reference for detail triage. It summarizes the accepted commitments; the planning brief keeps the detail. A detail that cannot name one of these terms is not phase-level.</mark>

<mark class="revision">**Outcome.** An inscribed thesis can be declared eligible, enrolled in a term and defence call, assigned a valid committee, and appointed a defence date, time, and room through an auditable scheduling run.</mark>

<mark class="revision">**Acceptance evidence.** The Phase 2 definition of done in the [planning brief §13](planning-brief.md#13-definition-of-done-draft); the migration chain on fresh and populated databases; `make check` and `make visual`; and the `acceptance.md` record with evidence.</mark>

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

<div class="revision">

**Irreversible interfaces and invariants**

- Versioned CSV template and registrar event contract (D4).
- Idempotent inbound events with dedupe keys.
- Attempts are created only by confirmed enrolment, start as `ENROLLED`, and have no pre-enrolment state (D12 / I37).
- One active attempt per thesis and term; one attempt per thesis, term, and call.
- One slot per defence appointment; room concurrency limits (D9).
- No hard constraint is relaxed silently; manual intervention is audited.
- Authorization and privacy boundaries: role matrix, private notes, and student-safe projections.
- Migration chain from `0020_topic_request_closed_reason`.

</div>

## 4. Next step

<div class="revision">

1. Write `plan.md` as the package map: P2.0–P2.8 with one-page contracts, interfaces, dependencies, and acceptance tests.
2. Keep focused specs just-in-time: the CSV spec at P2.2 kickoff, the committee spec at P2.4 kickoff, and the scheduling spec at P2.6 kickoff.
3. Close package-local details in the spec and tests; use the [detail register](detail-register.md) only for cross-package or deferred items.
4. Approve the plan and freeze plan scope before implementation.

</div>
