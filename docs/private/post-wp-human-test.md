Yes. This is the intended kind of checkpoint.

## Why this checkpoint works

The working procedure treats **package boundaries** as review points: plan approval, each package boundary, and phase acceptance (`docs/delivery/phase-2/detail-control.md` §10). P2.1 is now at exactly that boundary:

- All three slices are committed and automated gates are green.
- It has real human-facing admin surfaces: `/admin/people-policy`, `/admin/reference` (rooms and per-call parameters), and `/admin/slots`.
- Automated tests cannot judge workflow fit, copy, table/selection behaviour, or role-based clarity.
- P2.1 is a dependency for P2.3 and P2.6, so finding workflow or model problems now is much cheaper.

Two cautions:

- Keep P2.1 marked **In progress** until the findings are triaged and re-verified. A human test is part of acceptance, not a post-acceptance activity.
- P2.2 can start in parallel now. P2.3/P2.6 should not rely on P2.1 interfaces until P2.1 is accepted.

No git tag is involved. Tags are phase-level (`v0.3.0-rc.N` / `v0.3.0`), not per package (`docs/guides/release-versioning.md`).

## How to route changes

The first question for every finding is: **does this change agreed behaviour?**

| Finding | Where it goes | Effect |
|---|---|---|
| **Bug** — implementation does not match agreed behaviour | `docs/delivery/phase-2/bugs-001.md` from `templates/bugs-template.md` | Package-local fix; no plan amendment unless the agreed behaviour itself is wrong |
| **Improvement** — usability, copy, consistency, friction, but agreed behaviour is unchanged | Same `bugs-NNN` record; the delivery convention explicitly covers “defect or improvement” reports | Batch and implement as package-local polish |
| **Reconsideration of a local detail** — validation rule, layout, exact field name, within P2.1’s detail budget | Package spec or test; use the detail register only if it crosses packages or must be deferred | Close during the package; no plan amendment |
| **Reconsideration that changes the package contract or phase plan** — interfaces, acceptance tests, data model/migration, permissions, scope | `docs/delivery/phase-2/plan-amend-001-<slug>.md` from `templates/plan-amend-template.md` | Write the amendment first; update plan impact and verification |
| **Reopening a frozen Phase 2 decision (D1–D18, D18a, D18b)** | Plan amendment only, and only for a new fact that invalidates the decision or implementation evidence of a defect | No new `D#` unless a phase-contract term actually changes |
| **Idea not yet accepted** | `docs/delivery/pending/` with a descriptive filename | Promote into the phase later with the next number |
| **Post-acceptance policy/scope change** | `amend-NNN.md` | New patch release if already tagged |

### Bugs and improvements in practice

1. Copy `bugs-template.md` to `docs/delivery/phase-2/bugs-001.md` (next free Phase 2 number).
2. Keep the original human-test wording unchanged; append the assessment.
3. Classify each item: **Confirmed**, **Needs reproduction**, **Not reproduced**, **By design**, or **Needs spec**.
4. Record the fix, implementation order, commits, and verification.
5. Add the record to the Phase 2 `README.md` index and revision row.
6. Status goes `Open` → `Implemented`; bugs found in a phase stay in that phase.

If a reported “bug” turns out to be behaviour the contract deliberately requires, it is **not** a bug — it becomes an improvement or a contract reconsideration, and follows that route instead.

### Reconsiderations in practice

First determine the level:

- **Implementation-level** — reversible, local, no interface change: decide it in code/tests/spec. No ceremony.
- **Package-level** — changes P2.1’s contract: write a plan amendment, because the P2.1 contract froze at kickoff. After a freeze, changes need evidence and the appropriate amendment (`detail-control.md` §6).
- **Phase-level** — changes a phase contract term: same amendment route, with explicit evidence; do not re-read the brief to reopen a decision.
- **Cross-package/deferred** — add one line to `detail-register.md` with owner, decide-by milestone, and default; review it at the package boundary. Keep the WIP limit of three open phase-level items.

## Recommended sequence now

1. Human-test P2.1 on a fresh dev stack with seeded/admin accounts, against the frozen package contract. Record every finding in one batch rather than opening records item by item.
2. Triage using the table above. Apply the 20-minute rule: decide, defer, or dismiss.
3. Implement accepted bugs/improvements; run `make check` and `make visual` again.
4. Only then mark P2.1 complete in `plan.md` and the Phase 2 `README.md` revision table, with verification evidence. Phase acceptance is not written yet — `acceptance.md` closes the whole phase.
5. Start or continue P2.2 in parallel; hold P2.3/P2.6 until P2.1 is accepted.

I can draft a P2.1 human-test checklist from the package contract and prepare a test dataset with rooms, calls, slot patterns, and blackout scenarios if you want to run it now.
