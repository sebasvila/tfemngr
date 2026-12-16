<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the
body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 5 | 2026-12-16 | Adopted **Pendent d'avaluar** as the Catalan label for an unrecorded evaluation, resolving bugs-008 observation 13. | — |
| 4 | 2026-11-28 | Linked the central Terminology register. | — |
| 3 | 2026-11-18 | Aligned the guide with the accepted Academic Administration *sua sponte* authority, reconciled the `NP` rules with that exception, and cleaned up terminology and revision marks. | `56e6598` |
| 2 | 2026-11-17 | Added the English/Catalan label mapping, clarified source traceability, and set the guide to Current. | `Pending` |
| 1 | 2026-11-17 | New document. Authoritative evaluation-results terminology. | `33edc6d` |

# Evaluation results — authoritative terminology

- **Status:** Current
- **Owner:** Project owner
- **Applies to:** Domain model, API copy, UI, notifications, documentation, and tests
- **Related:** [Application requirements](../product/source/application.orig.md), [Architecture](../architecture.md), [Terminology](terminology.md)

## 1. Purpose

This guide is the single authoritative reference for final evaluation values and
evaluation-result terminology in OficinaTFE. It defines the allowed values, the
difference between an unrecorded evaluation and a final `NP` result, the meaning
of pass and fail, and the role of MH as a qualifier. It applies to the domain
model, API, UI, notifications, documentation, and tests.

This guide defines project terminology. The Registrar's Office remains
authoritative for the official academic record. When the official record changes,
this guide and the implementation must be reconciled with it.

## 2. Scope

In scope:

- final evaluation values, pass/fail boundaries, and precision;
- `NP` as a final evaluation value, including the responsible evaluator's role
  and the exceptional Academic Administration *sua sponte* decision;
- the difference between `NP` and an unrecorded evaluation;
- MH as a qualifier of a passing final value;
- vocabulary used for final evaluation values across the project.

Out of scope:

- component and rubric scores, which are related but not final evaluation
  values;
- rubric design and grade calculation;
- honors threshold, quota, and award process;
- appeals, incidences, and corrections;
- retention, publication, and notification content.

The rules apply to any academic act. The current project domain implements only
the thesis defence.

## 3. Main rules

- The final evaluation value of an academic act is a number from `0.00` to
  `10.00`, inclusive, or the non-numeric value `NP`.
- Numeric evaluation values are stored and displayed with two decimal places.
- Numeric values `X` with `0.00 <= X < 5.00` are a fail (**Suspès**).
- Numeric values `X` with `5.00 <= X <= 10.00` are a pass (**Aprovat**).
- `NP` is a final evaluation value. It is a fail.
- `NP` is an explicit decision by the responsible evaluator (teacher or
  committee) or, in exceptional cases, by the Academic Administration as a
  *sua sponte* decision, not an attendance flag. Non-attendance is one possible
  basis, not the only one.
- An unrecorded evaluation has no final evaluation value. It is not `NP` and does
  not imply that an evaluation will occur later.
- Only a passing final evaluation value can carry MH.

The official English and Catalan labels are:

| Concept | English | Catalan | Internal identifier | Meaning |
|---|---|---|---|---|
| Numeric pass | Pass | **Aprovat** | `PASSED` | Final evaluation value from `5.00` to `10.00`, inclusive. |
| Numeric fail | Fail | **Suspès** | `FAILED` | Final evaluation value from `0.00` to below `5.00`. |
| Non-evaluation result | Not presented | **No presentat** | `NP` | Final non-evaluation value; a fail. Not an unrecorded value. |
| <mark class="revision">Unrecorded evaluation</mark> | <mark class="revision">Unrecorded</mark> | <mark class="revision">**Pendent d'avaluar**</mark> | <mark class="revision">`UNRECORDED`</mark> | <mark class="revision">No final evaluation value has been recorded. Not `NP`.</mark> |
| Honors qualifier | Honors distinction | **Matrícula d'Honor** | `MH` | Qualifies a passing final evaluation value; it is not itself a value. |

Internal identifiers remain stable in code and API. The Catalan labels are the
user-facing terms.

The label “Not presented” / “No presentat” names the final non-evaluation
value; it does not make non-attendance the only allowed basis.

## 4. Honors

- MH (**Matrícula d'Honor**) is a distinction that qualifies a passing final
  evaluation value. It is not a numeric value and does not replace the value.
- A result may be recorded as, for example, `9.00` with MH.
- Only a passing final evaluation value can carry MH. `NP` and unrecorded
  evaluations cannot carry MH.
- The threshold, quota, and award process are defined by the honors policy and
  are outside this guide.

## 5. `NP` and unrecorded values

- `NP` is a final evaluation value, not an unrecorded value.
- Its Catalan label is **No presentat**.
- `NP` is recorded when the responsible evaluator, or the Academic
  Administration in an exceptional *sua sponte* case, decides that the academic
  act cannot be evaluated under the applicable rules.
- Non-attendance is one possible basis, not the only one. Insufficient evidence
  may also be a basis when the applicable rules allow it.
- `NP` is a fail and cannot carry MH.
- An evaluation with no recorded value is **unrecorded**
  (<mark class="revision">**Pendent d'avaluar**</mark>). Unrecorded is not `NP`
  and does not imply that an evaluation will ever occur.
- A student who has not yet been evaluated is unrecorded, not `NP`.
- Do not use "not evaluated" as a synonym for `NP`. Use "unrecorded" for the
  absence of a value and `NP` for the final non-evaluation result.

## 6. Final evaluation value and result

- An **academic act** is an assessed academic activity. The rules in this guide
  apply to any academic act; the current project domain implements only the
  thesis defence.
- The **responsible evaluator** is the teacher or committee responsible for
  deciding the final evaluation value. In exceptional cases, the **Academic
  Administration** may decide the final evaluation value as a *sua sponte*
  decision.
- A **final evaluation value** is the value recorded for an academic act. It is
  either a numeric value or `NP`.
- A **result** is the recorded academic result: the final evaluation value plus
  any MH qualifier.
- An **unrecorded** evaluation has no final evaluation value. It may remain
  unrecorded indefinitely.
- `NP` is a final evaluation value and is valid only at the result level.
- Component and rubric scores are outside this guide. They must not be confused
  with final evaluation values or with `NP`.

## 7. Authority and change control

- This guide is the single authoritative source for final evaluation values and
  evaluation-result terminology.
- Other project documents, API copy, UI text, and tests must use these terms.
- A change to a definition requires owner review and a new revision of this
  guide.
- If another document differs, this guide prevails and the other document is
  corrected.
- The Registrar's Office is authoritative for the official academic record;
  this guide is authoritative for the project's representation of it.

## 8. Source traceability

| Concern | Source |
|---|---|
| Official academic record and regulations | Registrar's Office / official academic regulations (to be added) |
| Historical source snapshot | [Application requirements](../product/source/application.orig.md) — reference input, not normative for evaluation terminology |
| Implementation reference | [Architecture](../architecture.md) — downstream; reconciled with this guide |
