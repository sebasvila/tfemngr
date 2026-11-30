<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record. This is a working note; git history keeps the detailed change log.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 17 | 2026-11-30 | Extended Q-013: enrolment removal/replacement is a lifecycle correction under Phase 3, not part of the inscription/eligibility correction policy. | — |
| 16 | 2026-11-30 | Decided Q-013: adopt a `TermEnrolment` aggregate in Phase 3 and reassess the meaning of related entities. | — |
| 15 | 2026-11-30 | Added Q-013: Phase 3 attempt closure, expiry, and one-active-term-enrolment enforcement; Phase 2 records the policy only. | — |
| 14 | 2026-11-28 | Added Q-012: Phase 3 must use `additional_call_eligible_at`, not the time-only submission-deadline check, for student additional-call visibility. | — |
| 13 | 2026-11-22 | Added Q-011: deferred Phase 2 style contract for the Thesis process workflow panel; no implementation. | — |
| 12 | 2026-11-21 | Resolved Q-008 at P2.7: the teacher self-view shows current active availability exclusions only, with cancelled and past exclusions filtered. | — |
| 11 | 2026-11-21 | Resolved Q-010 by plan-amend-002: self-scoped committee issues and a call-scoped K-week filing cutoff. | — |
| 10 | 2026-11-20 | Resolved Q-002 at P2.6 kickoff; linked the scheduling and CP-SAT contract. | — |
| 9 | 2026-11-19 | Added Q-010: defer a possible committee-issue cutoff date until after P2.5b, with an additive plan-amendment path. | — |
| 8 | 2026-11-19 | Added Q-009: defer the fairness-measure rework to Phase 4 because P2.3 has no defence-act or attendance data; linked spec-003 as the interim contract. | — |
| 7 | 2026-11-19 | Resolved Q-004 at P2.4 kickoff; linked the committee/service contract. | `73a68c4` |
| 6 | 2026-11-19 | Linked Q-001 to the split public CSV contract and internal import-bus contract; no new cross-package items. | — |
| 5 | 2026-11-19 | Resolved Q-001 at P2.2 kickoff and linked the frozen CSV/task spec. | `4d28b3e` |
| 4 | 2026-11-19 | Added Q-008: teacher self-view of active availability exclusions in the future teacher profile/committee-service area. | — |
| 3 | 2026-11-18 | Closed the plan-approval review: resolved plan items, routed package-local items, and deferred the Phase 4 item. | `b8ffa6d` |
| 2 | 2026-11-18 | Linked plan-level items to the draft plan and added a resolution column. | `3f67141` |
| 1 | 2026-11-18 | New document. Seed register for cross-package and deferred Phase 2 details. | `03f1bb8` |

# Phase 2 detail register

- **Phase:** 2
- **Type:** Working note (detail inbox)
- **Status:** Active
- **Opened:** 2026-11-18
- **Policy:** [detail-control.md](detail-control.md)

> This is an inbox, not a second brief. It holds only cross-package, deferred,
> or assumption items. A detail local to one package stays in that package's
> spec or test. Capture is one line; analysis happens only at a review point.

## 1. Open items

| ID | Item | Level requested | Contract term affected | Owner | Decide by | Default | Status | Resolution |
|---|---|---|---|---|---|---|---|---|
| Q-001 | CSV template versioning, row-level error semantics, and dry-run/apply contract | Package spec (P2.2) | Irreversible CSV contract (D4) | P2.2 owner | P2.2 kickoff | Versioned template; dry-run validates; apply is idempotent with per-row outcomes | Resolved | [spec-001-csv-exchange.md](spec-001-csv-exchange.md) and [spec-002-registrar-import-bus.md](spec-002-registrar-import-bus.md); plan §2.1 |
| Q-002 | Per-call `K`, concurrency caps, solver time limits, and slot-pattern snapshot details | Package spec (P2.6) | Scheduling policy (D9/D10) | P2.6 owner | P2.6 kickoff | Per-call configuration with conservative defaults; CP-SAT per D10 | Resolved | [spec-004 §2–§4](spec-004-scheduling-cp-sat.md#2-policy-version-parameters-and-defaults); `K = 3` default, 300-second solver limit, room and call caps, snapshot and resource-lock rules; plan §2.4 |
| Q-003 | `ThesisTermOutcome` exact fields and the Phase 3/4 hand-off | Plan | Data model (D12) | Project owner | Plan approval | Fields per plan §2.5; Phase 3 sets additional-call eligibility; Phase 4 records the final value | Resolved | plan §2.5 (approved 2026-11-18) |
| Q-004 | Availability-adjusted fairness capacity adjustment | Package spec (P2.4) | Fairness policy (D16) | P2.4 owner | P2.4 kickoff | Adjust capacity by approved exclusions; raw service remains role-neutral | Resolved | [spec-003 §5–§6](spec-003-committee-engine.md#5-availability-exclusions); raw service remains role-neutral |
| Q-005 | Incremental committee and scheduling run scope after late enrolment | Plan | Incremental runs (D17) | Project owner | Plan approval | Single-attempt committee run; single-thesis scheduling with firm appointments fixed | Resolved | plan §2.7 (approved 2026-11-18) |
| Q-006 | Both calls per term or on-demand call creation | Plan | Term/call model (D18b) | Project owner | Plan approval | Create both calls per term by default; on-demand only if operations require | Resolved | plan §2.8 (approved 2026-11-18) |
| Q-007 | Academic Administration `NP` role and permission | Future (Phase 4) | Authorization (D12) | Phase 4 owner | Phase 4 planning | Academic Administration decision; exact permission in the Phase 4 plan | Deferred | Phase 4 planning; Phase 4 owner |
| Q-008 | Teacher self-view of their own active availability exclusions near committee services in the teacher profile | Package spec (P2.7) | Teacher availability visibility and role screens (D16; P2.7) | P2.7 owner | P2.7 kickoff (resolved 2026-11-21) | Show active exclusions only; hide cancelled exclusions; treat an exclusion as past when its term or call end date is before today; reuse the existing `/me/teacher-availability-exclusions` projection or add a filtered read model | Resolved | P2.7 My defence page reuses `/me/teacher-availability-exclusions?current_only=true`. The backend filters to active exclusions whose term or call defence end is not before today; cancelled and past exclusions are omitted. Teachers see their own private note. |
| Q-009 | Redo the committee fairness measure using completed service obligations and attendance | Future (Phase 4) | Fairness policy (D6/D12) | Phase 4 owner | Phase 4 planning | Keep the interim Phase 2 current-obligation measure until Phase 4; then rebuild the projection, switch to completed service obligations plus outstanding current obligations, report attendance separately, and bump the committee policy version | Deferred | [spec-003 §6.6](spec-003-committee-engine.md#66-future-rework) is the interim contract; Phase 4 planning/implementation owns the rework |
| Q-010 | Add a cutoff date or cutoff state for filing committee issues | Future (after P2.5b) | Committee issue filing window (D8; P2.5a) | Project owner | P2.5b close-out (resolved 2026-11-21) | Only a committee member may file, and only about their own participation. New filings close at 00:00 school time `K` weeks before the call's defence period starts; `K` is call-scoped, default `2`, range `0–52`. Existing issues remain valid; exceptional replacements remain available after the cutoff. | Resolved | [plan-amend-002](plan-amend-002-committee-issue-scope-and-cutoff.md): self-scoped filing, linked single-member replacements replace the filer, and the call-scoped cutoff is enforced at issue filing with `409 COMMITTEE_ISSUE_CUTOFF_PASSED`. No teacher-facing override. |
| Q-011 | Style contract for the Thesis process workflow panel: state colours, deadline treatment, date syntax, legend, accessibility, and responsive rules | Phase 2 detail (frontend style guide) | Workflow presentation in the thesis workspace (P2.7) | Project owner | Before another workflow panel or a separate implementation order | Keep the current `done` / `current` / `scheduled` / `future` behaviour and provisional visual rules; do not infer completion from dates | Deferred — future task | Filed 2026-11-22. Deliverable: an approved frontend style-guide section, an updated design artifact/visual reference, and EN/CA examples at 390 px and 1440 px. No component change until a separate owner order. |
| Q-012 | Student term calendar must use `additional_call_eligible_at` for additional-call visibility; an approved ordinary manuscript must not expose the additional call | Future (Phase 3) | Additional-call eligibility and student calendar (D12/D18) | Phase 3 owner | Phase 3 planning | Phase 3 sets the timestamp; `StudentTermCalendarRead` uses it instead of `now >= ordinary.submission_deadline`; no Phase 2 fallback | Deferred | Filed 2026-11-28 from [bugs-008 observation 2](bugs-008.md#observation-2--cancelled-ordinary-attempt-and-additional-call-lineage-are-not-visible). Tests: approved at deadline hidden; under review, no submission, and cancelled/expired with eligibility set visible; no ordinary attempt guarded. Also recorded in [workflow-swimlane §6](workflow-swimlane.md#6-phase-boundaries). |
| <mark class="revision">Q-013</mark> | <mark class="revision">Phase 3 `TermEnrolment` aggregate, enrolment removal/replacement, attempt closure/expiry, and one-active-term-enrolment enforcement</mark> | <mark class="revision">Future (Phase 3)</mark> | <mark class="revision">`TermEnrolment` entity; `ThesisAttempt` and `ThesisTermOutcome` semantics; term-enrolment exclusivity; result consolidation and defence-window timers</mark> | <mark class="revision">Phase 3 owner</mark> | <mark class="revision">Phase 3 planning</mark> | <mark class="revision">Phase 2 records the policy only; Phase 3 adopts the `TermEnrolment` aggregate, reassesses related entities, implements the human and timer transitions, then enforces at most one active term enrolment per student</mark> | <mark class="revision">Deferred</mark> | <mark class="revision">Filed 2026-11-30 from [bugs-008 observation 16](bugs-008.md#observation-16--registrar-eligibility-and-term-enrolment-rules-are-not-modelled). Decision: adopt a `TermEnrolment` aggregate as the explicit student–thesis–term entity. `ThesisAttempt` becomes a call-level child; reassess `ThesisTermOutcome`, eligibility consumption, term calendar/overview reads, registrar actions/corrections, audit, and tests. This is a delicate change. Enrolment removal/replacement is a lifecycle correction under this item, not the inscription/eligibility correction policy: it requires a reason, expected version, correction permission, audit, no automatic cascade, a replacement link when applicable, and is allowed only before a committee or defence appointment exists; eligibility right remains. Transitions: submission deadline → `EXPIRED`; approver approval → `APPROVED_FOR_DEFENCE`; defence held → `DEFENDED`; consolidated pass → thesis `COMPLETED` and attempt `CLOSED`; consolidated fail/`NP` → thesis and attempt `CLOSED`; end of defence window without a final value → `CLOSED`/term outcome. Terminal `CLOSED`, `EXPIRED`, and `CANCELLED` release the term-enrolment slot. No Phase 2 partial mechanism.</mark> |

## 2. Routing rules

- **Defect** — use `bugs-NNN` in the phase where it was found (see [record types](../README.md#2-record-types)); do not use this register.
- **Scope or policy change** — use `plan-amend-NNN`; do not use this register.
- **Package-local detail** — close it in the package spec or test; do not add it here.
- **Accepted decision** — stays in the planning brief or `plan.md`; do not reopen it here.
- **Pending proposal** — follows the [`pending/`](../pending/README.md) promotion process; it is not a register item.

## 3. Review log

| Date | Review point | Outcome |
|---|---|---|
| 2026-11-18 | Plan approval | Q-003, Q-005, and Q-006 resolved in plan §2.5, §2.7, and §2.8; Q-001, Q-002, and Q-004 routed to P2.2, P2.6, and P2.4 specs; Q-007 deferred to Phase 4 planning. No open phase-level items. |
| 2026-11-19 | P2.2 kickoff | Q-001 resolved by the frozen [CSV/task spec](spec-001-csv-exchange.md); no new cross-package items. |
| 2026-11-19 | P2.4 kickoff | Q-004 resolved by [spec-003 §5–§6](spec-003-committee-engine.md#5-availability-exclusions); no new cross-package items. |
| 2026-11-19 | Owner direction | P2.3 lacks enough service data for a final fairness measure. Q-009 defers the completed-service and attendance rework to Phase 4; spec-003 §6 remains the interim Phase 2 contract. |
| 2026-11-19 | Owner direction | Q-010 records a possible committee-issue cutoff for review after P2.5b. Phase 2 keeps no date cutoff; any future gate is additive. |
| 2026-11-20 | P2.6 kickoff | Q-002 resolved by the frozen [scheduling and CP-SAT contract](spec-004-scheduling-cp-sat.md); no new cross-package items. |
| 2026-11-21 | P2.5b close-out | Q-010 resolved by [plan-amend-002](plan-amend-002-committee-issue-scope-and-cutoff.md): committee members file only about their own participation, and new filings close `K` call-scoped weeks before the defence period. Privileged replacements are unchanged. |
| 2026-11-21 | P2.7 close-out | Q-008 resolved: the teacher self-view shows current active availability exclusions only, filtering cancelled and past term/call exclusions. |
| 2026-11-22 | Owner direction | Q-011 filed as a deferred Phase 2 detail for the Thesis process workflow style contract. It is not a package or plan amendment; no implementation starts without a separate order. |
| 2026-11-28 | Phase 3 hand-off | Q-012 filed: Phase 3 must set `additional_call_eligible_at` and use it for student additional-call visibility, not the time-only submission-deadline check. No Phase 2 fallback. |
| 2026-11-30 | Phase 3 hand-off | Q-013 updated: adopt the `TermEnrolment` aggregate in Phase 3 and reassess `ThesisAttempt`, `ThesisTermOutcome`, eligibility consumption, reads, corrections, and tests. Phase 2 keeps the policy and status vocabulary only. |
| <mark class="revision">2026-11-30</mark> | <mark class="revision">Scope refinement</mark> | <mark class="revision">Enrolment removal/replacement is owned by Q-013 as a lifecycle correction; inscription and eligibility corrections remain decision-gate corrections.</mark> |
