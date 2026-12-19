<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record. This is a working note; git history keeps the detailed change log.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-12-19 | New document. Seeded Phase 3 detail register at plan approval with routed details and carry-over routes. | — |

# Phase 3 detail register

- **Phase:** 3
- **Type:** Working note (detail inbox)
- **Status:** Active
- **Opened:** 2026-12-19
- **Policy:** [detail-control.md](detail-control.md)

> This is an inbox, not a second brief. It holds only cross-package, deferred,
> or assumption items. A detail local to one package stays in that package's
> spec or test. Capture is one line; analysis happens only at a review point.

## 1. Carry-over and non-register routes

| Input | Source | Phase 3 handling | Status |
|---|---|---|---|
| Q-012 additional-call visibility | [Phase 2 detail register](../phase-2/detail-register.md) | Resolved in the planning brief D5: set and use `additional_call_eligible_at` for student calendar/process visibility; no Phase 2 time-only fallback. Implementation and tests are owned by P3.1. | Carried over — resolved by D5; P3.1 implementation |
| Q-013 `TermEnrolment` lifecycle | [Phase 2 detail register](../phase-2/detail-register.md) | Resolved in the planning brief D1: adopt the `TermEnrolment` aggregate, call-level attempts, global one-active rule, terminal slot release, corrections, and Phase 4 hooks. Implementation and tests are owned by P3.1. | Carried over — resolved by D1; P3.1 implementation |
| Evaluation-time proposal | [Pending amendment](../pending/amend-evaluation-time-and-simulation.md) | D6 keeps the proposal `Proposed` and outside all current phases; no spike, package, implementation, `--at` switch, or evaluation clock. Not a register item; future design details stay in the pending proposal. | Non-register route — outside phases |

## 2. Open items

| ID | Item | Level requested | Contract term affected | Owner | Decide by | Default | Status | Resolution |
|---|---|---|---|---|---|---|---|---|
| Q-101 | `TermEnrolment` migration/backfill rules for existing Phase 2 `ThesisAttempt` rows, cancelled/re-enrolled attempts, and active rows that could violate the global one-active rule | Package spec (P3.1) | `TermEnrolment` model and migration from `0039_topic_request_access` | P3.1 owner | P3.1 kickoff | Backfill from existing attempts with preserved history; conflicting active rows fail closed and are reported rather than silently merged | Routed — P3.1 | — |
| Q-102 | Term-enrolment replacement links/visible history, dependent Registrar-event/appointment handling, exact field/status/API names, and `NO_DEFENCE`/administrative-exception mapping to `ThesisTermOutcome` | Package spec (P3.1) | `TermEnrolment`, `ThesisAttempt`, `ThesisTermOutcome`, read models, and correction contract | P3.1 owner | P3.1 kickoff | Mandatory reason/expected version/audit/no cascade/replacement link; `ThesisTermOutcome` not reparented; Phase 4 owns final academic outcomes | Routed — P3.1 | — |
| Q-103 | Strict deadline boundary tests (`approval time < submission deadline`, exact-equality rejection, except exceptional `VICEDEAN` path) and explicit owner-approved bounded backfill-job mechanics (scope, dry-run/report, batching, idempotency, audit, notification suppression) | Package spec (P3.1/P3.4) | Submission-deadline and expiry boundary; deployment cutover | P3.1 owner with P3.4 | P3.1 kickoff | Normal approval strictly before deadline; no silent pre-Phase-3 processing; dry-run/audited bounded backfill only | Routed — P3.1/P3.4 | — |
| Q-104 | Ordinary appointment/committee reconciliation mechanics, cancellation statuses/history fields, active scheduling-run exclusion, expiry recipient/template details, reminder lead times/escalation, and consolidated expiry notification | Package spec (P3.1/P3.4) | Attempt expiry, appointment/committee state, notification and reminder contracts | P3.4 owner with P3.1 | P3.4 kickoff | Immediate cancellation of provisional/firm non-terminal ordinary appointments; preserve committee history/reuse; block ordinary scheduling; active runs exclude expired attempt; actor-silent consolidated notification; reminders idempotent per entity/event/deadline | Routed — P3.1/P3.4 | — |
| Q-105 | Exact allowed auxiliary media types/extensions, per-file limits inside the 40 GB/60 GB budgets, configuration/administration, capacity-warning thresholds/monitoring/enforcement, orphan cleanup schedule, and validation-port design/configuration for deferred archive/AV scanning | Package spec (P3.2) | Submission/file validation, storage budgets, validation port | P3.2 owner | P3.2 kickoff | Configurable limits inside budgets; warning-based aggregate budgets; no hard version cap or automatic deletion; validation port retained; archive/AV scanning deferred | Routed — P3.2 | — |
| Q-106 | Resumable/chunked upload vs streamed multipart mechanics, exact retry/error-response guarantees, validation error details, `ProblemAlert` copy mapping, and draft-upload cleanup consistent with active-version-only declarations | Package spec (P3.2) | Upload API and file-validation boundary | P3.2 owner | P3.2 kickoff | Streamed multipart with idempotent retry; validation failures create no active version and leave previous active version unchanged; no raw API detail as primary UI copy | Routed — P3.2 | — |
| Q-107 | Initial advisor scheme/rubric seed content (dimension titles, descriptions, weights, scheme versions for undergraduate/master, Phase 4-empty fields), administration permission/workflow/validation/audit details, and private-notice storage shape/length/validation | Package spec (P3.3) | `EvaluationScheme`/`Rubric`/`RubricDimension`, admin API/UI, private notice | P3.3 owner | P3.3 kickoff | Two level-specific schemes with advisor rubrics active; weights sum to 100%; two-decimal 0.00–10.00; versioned immutable schemes; private notice optional, frozen with approved version, immutable | Routed — P3.3 | — |
| Q-108 | Check-declaration outcome/status vocabulary, field names, notes limits, validation/API/UI shape, exceptional-approval reason fields/categories/evidence policy, and handling of a previously drafted or vice-dean private notice under exceptional approval | Package spec (P3.3) | `CheckResult`, `Evaluation`, `PrivateApproverNotice`, `ExceptionalApproval` | P3.3 owner | P3.3 kickoff | Approver-only affirmative passed/no-issue declarations with optional notes; VICEDEAN records missing checks/rubric by exception reusing valid records; mandatory reason/audit; no evidence file required by default | Routed — P3.3 | — |
| Q-109 | Download access-log/audit fields, reader surface and retention; notification templates/recipient sets/reminder lead times/escalation; exceptional-approval notification recipients/templates; exact permission/API/UI/test names | Package spec (P3.4) | Sensitive access logging, notification/reminder contract, authorization/API | P3.4 owner | P3.4 kickoff | All sensitive downloads authorized/logged; actor-silent consolidated notifications; reminders idempotent; access-log read limited to authorized oversight/audit roles | Routed — P3.4 | — |
| Q-110 | Exceptional-approval eligibility suppression/clearing mechanics and calendar/process display when an expired ordinary attempt is exceptionally approved with no later attempt; appointment reconciliation after cancelled appointment; coordination of later-attempt guard with P3.1 | Package spec (P3.4) | Post-deadline exceptional approval effects, additional-call visibility, appointment state | P3.4 owner with P3.1 | P3.4 kickoff | Suppress/clear unexercised `additional_call_eligible_at` visibility with audit; reconcile cancelled appointment; if later attempt exists, target current attempt | Routed — P3.4 | — |
| Q-111 | Exact numeric bounded-read/query-count and volume thresholds derived from the P3.6 measured baseline | Package spec (P3.6) | Read-model and fixture/volume acceptance evidence | P3.6 owner | P3.6 kickoff | No arbitrary SLA; thresholds set from measured P3.6 baseline and preserved pagination/query-count standards | Routed — P3.6 | — |
| Q-112 | Fixture file generation, cleanup/reset, checksum verification, metadata shapes, synthetic content, isolated-volume lifecycle, and per-file-limit boundary test mechanics (sparse/generated fixtures) | Package spec (P3.6) | P2.9/volume fixture contract and storage limits verification | P3.6 owner | P3.6 kickoff | 320-thesis fixture with small valid synthetic PDFs/auxiliary files/metadata; isolated stack; no production-only routes; targeted limit tests | Routed — P3.6 | — |
| Q-113 | Exact scenario names and single-degree/DDST coverage matrix in P2.9/volume fixtures; catalogue/script wording if a later optional or formal human walk is requested; benchmark details only if later measurements justify an amendment | Package spec (P3.6) | Fixture scenario catalogue and acceptance evidence | P3.6 owner | P3.6 kickoff | Submission/approval/dossier/expiry scenarios plus single-degree/DDST; snapshot/interim time-control probes; automated catalogue current; human walk optional/informal; no standalone load target now | Routed — P3.6 | — |

## 3. Routing rules

- **Defect** — use `bugs-NNN` in the phase where it was found; do not use this register.
- **Scope or policy change** — use `plan-amend-NNN`; do not use this register.
- **Package-local detail** — close it in the package spec or test; do not add it here.
- **Accepted decision** — stays in the planning brief, `plan.md`, or phase contract; do not reopen it here.
- **Pending proposal** — follows the [`pending/`](../pending/README.md) promotion process; it is not a register item.

## 4. Review log

| Date | Review point | Outcome |
|---|---|---|
| 2026-12-19 | Plan approval / Phase 3 planning close | Planning brief D1–D7 decisions frozen (D6 outside phases); plan approved; Q-101–Q-113 seeded with owner, decide-by milestone, and default; no open phase-level item remains; carry-over Q-012/Q-013 routed to P3.1 implementation; evaluation-time proposal remains non-register/pending. |
