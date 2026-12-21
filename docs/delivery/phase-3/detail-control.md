<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-12-21 | Updated the private-notice length example to the amended 2,500-character spec-003 limit. | — |
| 1 | 2026-12-19 | New document. Phase 3 detail-control working agreement adopted, adapted from the Phase 2 trial. | — |

# Phase 3 detail-control working agreement

- **Phase:** 3
- **Type:** Working agreement
- **Status:** Accepted — through Phase 3 acceptance
- **Opened:** 2026-12-19
- **Owner:** Project owner
- **Related:** [Phase 3 README](README.md), [Planning brief](planning-brief.md), [Plan](plan.md), [Detail register](detail-register.md)

## 1. Purpose

Phase 3 introduces submission storage, approver review, advisor evaluation, exceptional approval, dossier access, notification reminders, and the revised `TermEnrolment` lifecycle. This agreement channels detail growth by closing each detail at the lowest level that has enough information to decide it.

It is a working agreement, not a phase record. It does not decide Phase 3 policy; it decides **where** a detail is decided.

**Cost cap.** If following this agreement costs more than about 20 minutes per checkpoint, simplify it. A rule that is not used is removed, not defended.

## 2. Principle: partition before deciding

Details interact. If all details are debated at phase level, the work grows with the number of pairwise interactions. The countermeasure is to partition the phase into work packages with fixed interfaces and let each package resolve its internals.

- The **phase contract** fixes the outcome, acceptance, scope fence, invariants, and irreversible interfaces.
- Each **work package** fixes its own contract: interfaces, acceptance tests, dependencies, and out-of-scope.
- **Implementation** closes reversible internal choices in code, tests, and the package spec.

A detail is escalated only when it changes a higher-level contract or crosses a package boundary. Everything else stays local. The phase record should stay roughly flat while implementation grows; that is the success condition.

## 3. Resolution levels

| Level | What it decides | Where it is recorded | Stop condition |
|---|---|---|---|
| **Phase contract** | Outcome, acceptance evidence, in/out of scope, invariants, irreversible interfaces | [Phase 3 README §3](README.md#3-phase-contract) and the planning brief | Plan approval |
| **Work package** | Package interfaces, dependencies, acceptance tests, local policy | `plan.md` package contract and the package spec | Package accepted |
| **Implementation** | Reversible internal choices | Code, tests, and a short spec note when durable | Tests pass |
| **Future** | Commitments that belong to a later phase | Cross-phase obligations table or `pending/` | Recorded with a trigger |

**Closure rule.** A detail closes at the lowest level where the information exists. It moves up only if it changes a contract at a higher level or affects another package. It moves down if a test or local spec can decide it.

**Importance test.** A detail is phase-level only if it changes user-observable behavior, data integrity, legal or privacy obligations, or an external or irreversible interface **in Phase 3**.

### 3.1 How a detail moves

1. Capture it as one line.
2. Ask which contract it changes: phase, package, or none.
3. If phase-level or cross-package, add it to the detail register with an owner, a decide-by milestone, and a default.
4. If package-local, attach it to the package spec or test and close it when the package is built.
5. If it survives implementation, record it in the spec; if not, discard it.
6. At package end, promote only what another package or a later phase needs.

**Examples.**

- “The allowed auxiliary extensions are `.zip` and `.tar.gz`” is a P3.2 spec detail.
- “Once a version is approved, no further version can be uploaded” is phase-level because it is a frozen contract.
- “The private notice length limit is <mark class="revision">2,500</mark> characters” is a P3.3 spec detail.
- “A post-deadline exceptional approval clears additional-call eligibility” is phase-level because it changes attempt visibility and the deadline contract.

## 4. Phase contract

The phase contract is the summary at the top of the [Phase 3 README](README.md#3-phase-contract). It is an index, not a duplicate source of truth.

- D1–D5, the D4 exceptional-approval addendum, and D7 are accepted and frozen as the phase contract. D6 records that the evaluation-time proposal remains outside all current phases.
- Details placed under “Details to route at plan/spec or detail register” in the planning brief are implementation items, not open phase decisions.
- No new decision number (`D#`) unless a phase contract term changes. Plan-level changes use `plan-amend-NNN`; package-level decisions live in the package spec.
- If the summary and detailed accepted text disagree, the detailed text wins and the summary is corrected in the next batch.

## 5. Work packages

The Phase 3 work packages P3.0–P3.6 are the partitions and primary containers for detail.

- `plan.md` gives each package a contract: outcome, inputs and outputs, interfaces, dependencies, acceptance tests, out-of-scope, and detail budget.
- **Specs are just-in-time.** Specs scheduled in `plan.md` are written at package kickoff, not before. A package may use multiple specs when contracts have different audiences or boundaries.
- A local detail closes in the package spec or test. It enters the [detail register](detail-register.md) only if it crosses a package boundary or must be deferred beyond the package.
- A package has a bounded detail budget. When the budget is exhausted, apply the default, record the assumption in the package spec or `plan.md`, and let the tests decide.

## 6. Decision rules

- **Phase decisions are frozen.** Reopen a phase decision only for a new fact that invalidates it or implementation evidence of a defect. Use a plan amendment, not a re-reading of the brief.
- **WIP limit.** No more than three open phase-level items at a time. A fourth requires closing, deferring, or explicitly replacing one. Package-local questions do not count against the limit, but they must close in the package.
- **Every open phase-level item has** an owner, a decide-by date or milestone, and a default. Without all three it is not open; it is deferred.
- **Defaults.** Current behavior, the reversible choice, or the simple choice with the assumption recorded in `plan.md`.
- **Two freeze points.** The phase contract freezes at plan approval; a package contract freezes when the package starts. After a freeze, changes need evidence and the appropriate amendment.
- **Owner decides; reviewers propose.**

## 7. Detail register

The [detail register](detail-register.md) is an **inbox**, not a second brief.

- Holds only cross-package, deferred, or assumption items. A detail local to one package stays in that package.
- Capture is one line. No analysis at capture time.
- Each entry records the resolution level requested, the contract term affected, an owner, a decide-by date or milestone, a default, and a status.
- Review it at plan approval, at package boundaries, and at phase acceptance. Twenty minutes is enough; outcomes are promote, defer, dismiss, or apply the default.
- Nothing is deleted. Dismissed items stay with a reason; deferred items stay with the trigger that brings them back.
- Route by kind: defects go to `bugs-NNN`; scope changes go to `plan-amend-NNN`; local details go to the package spec or test; accepted decisions stay in the brief or plan; pending proposals follow the `pending/` promotion process.

## 8. Revision discipline

- Batch edits into one revision per session or work package; one revision-table row per batch.
- Editorial changes ride in the same batch as the change that triggered them.
- Do not create a revision for a single wording fix, a single link, or an item that is still under discussion.
- Only the latest revision is highlighted in the body; remove prior body marks at the start of each revision. Full revision history stays in the table.
- Accepted decision text is not re-marked unless it actually changed.

## 9. Working with AI reviewers

Bound the review to the phase contract or to one package. Open-ended “review the whole phase” requests produce unnecessary detail growth.

**Required output shape**

```text
Phase-level blocking (max 3):
1. <item> — contract term affected: <...> — if deferred: <...> — recommendation: <...>

Everything else (one line each):
- <item> — resolution level: <package|implementation|future> — destination: <...>

Safe to defer now:
- <...>
```

Reject any phase-level item that cannot name the contract term it affects. Ask explicitly: “What can be deferred without harming this package?” and “Which of these would change a test or acceptance check?” More than three genuine phase-level blockers is a scope signal, not a review output: escalate it to the owner.

## 10. Phase 3 application

- The phase contract is in [Phase 3 README §3](README.md#3-phase-contract).
- D1–D5, the D4 addendum, and D7 are frozen; D6 records that evaluation-time work remains outside all current phases.
- The approved [plan](plan.md) is the package map. Write specs only at package kickoff.
- The [detail register](detail-register.md) starts with the routed details from the planning brief and the carry-over inputs.
- Review at each package boundary and at Phase 3 acceptance.

## 11. Review and simplification

- **Review points:** plan approval and phase acceptance, plus package boundaries.
- **Success signals:** the phase record stays roughly flat while implementation grows; the register stays small; details close in packages; accepted decisions are not re-litigated.
- If a rule is not used, remove it. If the register becomes a second brief, simplify it.

## 12. What this agreement does not do

- It does not decide any Phase 3 policy.
- It does not change the phase contract, the plan, the architecture, or any delivery record by itself.
- It does not require new tooling.
- It does not prevent recording a detail; it only routes it.
- It does not make a deferred detail unimportant; it makes it scheduled.
