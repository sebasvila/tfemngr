# bugs-NNN — <short title>

<!--
Copy this file to docs/delivery/phase-NN/bugs-NNN.md using the next free number
in the target phase. Keep the reporter's original wording unchanged. Add the
assessment, resolution, commits, and verification after the report.
-->

- **Phase:** <NN>
- **Type:** Bug report
- **Status:** Open
- **Opened:** YYYY-MM-DD
- **Reported by:** <name or role>
- **Related:** plan.md §... / spec-NNN / amend-NNN
- **Applied:** —
- **Verification:** —

## Original report

1. **<short item title>** — <role>; <route or screen>; <viewport or environment>.
   - Expected: <what should happen>
   - Actual: <what happens instead>
   - Context: <steps, data state, screenshot, or reproduction detail>

2. **<short item title>** — <role>; <route or screen>.
   - Expected: ...
   - Actual: ...
   - Context: ...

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
