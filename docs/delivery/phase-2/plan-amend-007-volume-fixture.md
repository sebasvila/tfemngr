<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 3 | 2026-12-17 | Made the human role walk informal and optional rather than a formal step or Phase 2 acceptance prerequisite. | — |
| 2 | 2026-12-17 | Linked baseline read-model query/scaling findings to bugs-009 and recorded the human role-walk design; running the walk is a Phase 2 acceptance prerequisite. | — |
| 1 | 2026-12-17 | New document. Accepted the bugs-008 observation 6 volume fixture decisions and the narrow plan-amend-003 bulk-insert exception; implemented the dedicated volume profile, isolated stack, verification, and diagnostic baseline harness. | — |

# plan-amend-007 — Realistic-volume fixture profile

- **Phase:** 2
- **Type:** Plan amendment
- **Status:** <mark class="revision">Implemented — fixture, isolated stack, verification, and diagnostic baseline implemented 2026-12-17.</mark>
- **Opened:** 2026-12-17
- **Supersedes:** adds a narrow exception to the service-first rule in [plan-amend-003](plan-amend-003-human-fixture-tool.md) §2.2–§2.3 for high-volume profile rows only
- **Source:** Owner decisions during the [bugs-008](bugs-008.md#observation-6--realistic-volume-fixture-and-human-performance-test) observation 6 recovery review, 2026-12-17
- **Related:** [bugs-008](bugs-008.md#observation-6--realistic-volume-fixture-and-human-performance-test); [plan-amend-003](plan-amend-003-human-fixture-tool.md); [volume fixture operations guide](../../operations/volume-fixtures.md); [diagnostic baseline](../../operations/volume-baseline.md)
- **Implementation:** `backend.cli.volume`, `backend.cli.volume_baseline`, `deploy/compose.volume.yaml`, Make volume targets, `frontend`/Playwright volume baseline, and `tools/volume/baseline_ui.mjs`
- **Verification:** `make check` (346 backend tests, 87.51% coverage, 346 frontend tests), `npm --prefix frontend run visual` (43 passed, 3 skipped), `make volume-up`, `make volume-verify` (85/85), `make volume-baseline`, and the existing planner/solver `make test-load` path unchanged

## 1. Requirement delta

Observation 6 requested a realistic-volume fixture and human performance test.
The 2026-12-16 reassessment proposed a dedicated volume profile, an isolated
Compose stack, a diagnostic API/UI baseline, and a human role walk. The
2026-12-17 annotation recommended server-side filtering plus pagination or
load-more for the UI truncation risks; that UI remediation was implemented
separately and is already in the codebase.

The 2026-12-17 owner review accepted the default decisions and settled the
service-first exception needed to make a 320-thesis volume profile practical.

## 2. Accepted decisions

1. **Volume:** the default acceptance dataset is **320 annual theses / 224
   peak targets**, with an optional generator scale factor for stress
   exploration. The default stays at scale 1.
2. **Exception mix:** include the moderate first-version mix — provisional,
   confirmed, and cancelled appointments; committee issues; a pending
   replacement; late and additional enrolments; DDST and coordinator scope;
   confidentiality states; reduced/zero availability.
3. **First objective:** implement fixture + verification + automated baseline
   first. The baseline is diagnostic rather than a pass/fail gate.
   <mark class="revision">The human role walk is informal and optional, not a
   formal step or acceptance prerequisite.</mark>
4. **Scope:** one-off local volume tooling increment with a repeatable baseline
   artifact; it is not a new CI performance programme. The existing planner and
   solver `make test-load` path remains unchanged.
5. **Narrow bulk-insert exception:** the volume profile may use direct ORM bulk
   inserts for high-volume records, provided that reference data, walk personas,
   and at least one representative end-to-end thesis path are built through the
   real services, and that a read-only verification pass checks counts and
   invariants.

### 2.1 Service-first exception boundary

The service-first rule in plan-amend-003 remains the default for the HV
catalogue. The volume profile uses this narrow exception:

- **Services:** academic reference data, room/slot generation, walk persona
  accounts, and one representative late-enrolment thesis through topic →
  request → acceptance → agreement → inscription → eligibility/enrolment →
  committee run → scheduling run → appointment confirmation.
- **Direct ORM bulk inserts:** profile-only teachers/students/external
  advisors, high-volume topics/requests/theses, snapshots, events, attempts,
  committees/members, scheduling runs/appointments, issues/replacements, and
  availability exclusions.
- **No per-row audit/outbox noise:** the bulk path does not create hundreds of
  user-action notifications or audit rows. The representative service path
  exercises the normal audit/outbox machinery.
- **Verification:** `volume verify` runs read-only count, state, relationship,
  committee-rule, scheduling-conflict, issue/replacement, manifest, and
  representative-path checks.

This exception does not allow direct inserts in HV scenarios, production
seeding, or any application runtime path.

## 3. Implemented contract

- New CLI: `python -m backend.cli.volume apply|status|verify|accounts` with
  `--anchor`, `--seed`, `--scale`, `--dry-run`, and `--json`.
- Default seed: `20261217`; default anchor: current school date; scale range:
  `1–4`; shared walk password: `test-0000-ppp`.
- Separate manifest: `runtime_dir/volume/volume-manifest.json`; the HV manifest
  is never touched.
- Isolated Compose project: `tfemngr-volume`, default ports HTTP `8082`, HTTPS
  `8445`, Mailpit `8027`/`1027`; `deploy/compose.volume.yaml` skips the normal
  development seed. `volume-up` is the clean reset.
- Make targets: `volume-up`, `volume-fixture`, `volume-verify`,
  `volume-status`, `volume-accounts`, `volume-baseline`, and `volume-down`.
- Realistic data: curated plausible names, degree/area names, topic
  titles/abstracts, organisations, varied lengths and accents; synthetic
  markers stay in emails, login IDs, and internal references (`VOL-*`).
- Baseline harness: diagnostic HTTP API latency/query-count records and
  Playwright browser metrics written under `build/volume/`; no fixed threshold
  or CI gate.
- Operational catalogue and human role-walk script:
  [volume-fixtures.md](../../operations/volume-fixtures.md).

## 4. Remaining work

- <mark class="revision">The human role walk is optional and informal; if run,
  observations may be recorded in
  [volume-fixtures.md §7](../../operations/volume-fixtures.md#7-human-role-walk-design-and-script),
  but it is not a formal Phase 2 acceptance gate.</mark>
- Read-model query-count and scaling findings from the first diagnostic
  baseline are tracked in [bugs-009](bugs-009.md).
