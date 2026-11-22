# Delivery documents

> <mark class="revision">Revision 2026-11-22: added the technical improvements
> register.</mark>

> Revision 2026-11-14: added the release record and its link to the
> release-versioning policy.

## 1. Phase directories

Each development phase lives in `docs/delivery/phase-XX/`. The phase root holds
the plan, acceptance record, handoff record, and any plan-level amendments.
Post-acceptance work is recorded in numbered iteration files in the same
directory.

Before a phase plan is approved, the phase root may hold a `planning-brief.md`
working document with the proposed scope, the baseline gap analysis, and the
decisions needed before `plan.md` is written. A planning brief is not a plan
record and does not authorize implementation.

Numeric release tags are recorded in [releases.md](releases.md) and governed
by the [release-versioning policy](../guides/release-versioning.md).

Source requirements and models remain in `docs/product/source/`; they are
inputs, not delivery history.

## 2. Record types

| Prefix | Purpose | Where it lives |
|---|---|---|
| `plan-amend-NNN-<slug>.md` | Changes the phase plan before or during implementation. | Phase root |
| `bugs-NNN.md` | Human-testing defect or improvement report, with assessment and resolution. | Phase root |
| `amend-NNN.md` | Post-acceptance policy or scope amendment. | Phase root |
| `spec-NNN.md` | Detailed implementation specification that resolves an underspecified plan or amendment. | Phase root |
| `amend-<slug>.md` | Proposed amendment that has not been applied. | `pending/` |

A bug is a mismatch between the agreed behavior and the implementation. An
amendment changes the agreed behavior. A spec clarifies how agreed behavior is
implemented without silently changing policy.

### 2.1 Technical improvements

[`technical-improvements/`](technical-improvements/README.md) holds cross-cutting
engineering improvements that are not tied to a delivery phase or phase plan.
They are scheduled independently and do not change phase scope or acceptance
criteria until explicitly promoted into a phase.

## 3. Numbering

- Plan amendments, bugs, amendments, and specs use separate sequences within a
  phase.
- Numbers are assigned when the record enters the phase, not when the file is
  first drafted.
- Numbers are never reused or renumbered.
- A pending record has a descriptive filename and no phase number. When it is
  accepted for implementation, move it into the target phase and assign the
  next free number for its type. Record the promotion in the pending index.
- The phase `README.md` is the authoritative chronological index; filenames
  group records by type, not by application order.

## 4. Status

Use one of these statuses in the record header:

- `Proposed` — an idea that has not been accepted.
- `Accepted` — agreed, but not yet implemented.
- `Implemented` — applied and verified.
- `Superseded` — replaced by a later record; link to the successor.
- `Rejected` or `Deferred` — intentionally not applied.

Bugs found in a phase stay in that phase even when unresolved. Use
`Status: Open` or `Status: Deferred`; do not move them to `pending/`.

## 5. Record header

Every phase record starts with a short metadata block:

```markdown
# <record type and number> — <title>

- **Phase:** 1
- **Type:** Amendment
- **Status:** Implemented
- **Opened:** YYYY-MM-DD
- **Applied:** YYYY-MM-DD
- **Supersedes:** <record or —>
- **Related:** plan.md §...
- **Commits:** <hashes>
- **Verification:** make check; make visual
```

Omit fields that do not apply. Keep the original human-testing report text
intact; append the assessment and resolution rather than rewriting it.

Copy the record from the common templates in [`templates/`](templates/README.md):
[bugs](templates/bugs-template.md), [amendments](templates/amend-template.md),
and [plan amendments](templates/plan-amend-template.md). The templates are not
records and must not be edited when a report is created.

## 6. Pending work

`docs/delivery/pending/` is the staging area for ideas that are not applied.
It has its own index. When an item is promoted:

1. Move it to the target phase directory.
2. Assign the next free number for its type.
3. Add the metadata header and phase index entry.
4. Mark the pending index entry as promoted and link to the new location.
