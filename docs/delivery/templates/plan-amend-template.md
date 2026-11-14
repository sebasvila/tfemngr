# plan-amend-NNN — <short title>

<!--
Copy this file to docs/delivery/phase-NN/plan-amend-NNN-<slug>.md using the next
free plan-amendment number in the target phase. This template is for amendments
that shape the phase plan before or during implementation. For post-acceptance
policy changes, use amend-template.md.
-->

- **Phase:** <NN>
- **Type:** Plan amendment
- **Status:** Proposed
- **Opened:** YYYY-MM-DD
- **Supersedes:** <record or —>
- **Source:** <requirement, architecture section, or decision record>
- **Related:** plan.md §...
- **Implementation:** <migrations, commits, or verification reference>
- **Verification:** —

## Requirement delta

State what changed relative to the approved phase plan. Keep this section
focused on the requirement or policy delta, not on the implementation.

## Decision

Record the settled decision, including scope boundaries and any behavior that
must remain unchanged.

## Plan impact

Update the relevant plan sections explicitly:

- scope and acceptance criteria;
- data model and migrations;
- API and permissions;
- frontend pages and interactions;
- workflow and notifications;
- tests and operational checks.

## Implementation record

Describe what was implemented and where. Name migrations, services, routes,
components, and commits where useful.

## Verification

- `make check`:
- `make visual`:
- Additional checks:

## Follow-ups

- <deferred item, related plan amendment, spec, or bug>
- <none>
