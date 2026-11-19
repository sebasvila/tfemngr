# bugs-NNN — Large set selection

<!--
Copy this file to docs/delivery/phase-NN/bugs-NNN.md using the next free number
in the target phase. Keep the reporter's original wording unchanged. Add the
assessment, resolution, commits, and verification after the report.
-->

- **Phase:** <NN>
- **Type:** Bug report
- **Status:** Open
- **Opened:** YYYY-MM-DD
- **Reported by:** sebas
- **Related:** plan.md §... / spec-NNN / amend-NNN
- **Applied:** —
- **Verification:** —

## Original report

1. **Improve UI selection widgets for large sets** — all; many screens; .
   - Expected: UI elements in the application pages intended to select
     data from finite sets, must guarantee a good usability to end
     user when the data set grows. For instance, in real environment,
     co-advisor selection in «topic create» form must offer a good
     experience considering a source data set of about 180 teachers +
     1150 external persons.
   - Actual: In most of the cases, simple autocomplete fields are used.
   - Context: 
	 - Problematic elements must be found first and source datasets
       listed.
     - Expected dataset length should be approximated.
     - The replacement UI element should be agreed using an artifact.

## Assessment

| # | Result | Effort | Notes |
|---|---|---|---|
| 1 | Confirmed / Needs reproduction / Not reproduced / By design / Needs spec | S / M / L | <short note> |
| 2 | Confirmed / Needs reproduction / Not reproduced / By design / Needs spec | S / M / L | <short note> |

Result values: **Confirmed**, **Needs reproduction**, **Not reproduced**,
**By design**, **Needs spec**.

### 1. <short item title>

**Confirmed.** <Evidence and root cause. Reference files and lines when useful.>

**Fix.** <Expected behavior and implementation approach. Name affected
frontend, backend, API, or data-model files.>

### 2. <short item title>

**Confirmed.** <Evidence and root cause.>

**Fix.** <Expected behavior and implementation approach.>

## Implementation order

1. <items that should ship together>
2. <next group>
3. <tests, documentation, and visual checks>

## Resolution

| # | Commit | Result |
|---|---|---|
| 1 | `<hash>` | <what changed> |
| 2 | `<hash>` | <what changed> |

**Verification:** `make check` passed with <counts>; `make visual` passed with
<counts>.

## Follow-ups

- <deferred item, related bug, spec, or amendment>
- <none>
