<div class="revision-legend">

<mark class="revision">New document.</mark> This is the Phase 2 phase index and planning status. It has no previous revision.

</div>

# Phase 2 — Enrolment, committees, and scheduling

**Status:** <mark class="revision">Planning — planning brief under review; no Phase 2 plan or implementation has been approved.</mark><br />
**Baseline:** Phase 1 technically complete at schema head `0020_topic_request_closed_reason`<br />
**Outcome:** An inscribed thesis can be declared eligible, enrolled in a term and defence call, assigned a valid committee, and appointed a defence date, time, and room through an auditable scheduling run.<br />
**Source:** [Architecture §16 delivery roadmap](../../architecture.md#16-delivery-roadmap), §§7.4–7.5, §8.2, §9, and §10.1

## 1. Phase status

Phase 1 is technically complete. The owner has indicated it can be considered finished for planning purposes; the historical owner and reviewer signatures in the [Phase 1 acceptance record](../phase-1/acceptance.md) remain pending governance items. The open Phase 1 carry-overs are recorded in the [planning brief](planning-brief.md#7-phase-1-carry-over).

## 2. Planning records

| Document | Purpose | Status |
|---|---|---|
| [planning-brief.md](planning-brief.md) | Scope, baseline gap analysis, proposed work packages, and decisions needed before plan approval | Draft for review |
| `plan.md` | Phase 2 plan and settled decisions | Not started |
| `acceptance.md` | Phase 2 acceptance evidence | Not started |
| `handoff.md` | Phase 2 handoff to Phase 3 | Not started |

The Phase 2 plan must be approved before implementation starts. The brief is not an implementation contract.

## 3. Scope at a glance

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

## 4. Next step

Review the [planning brief](planning-brief.md), resolve the decisions listed in
§6, and approve the scope. Only then create `plan.md` with settled decisions and
work-package sequencing.
