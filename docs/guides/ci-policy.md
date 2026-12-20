<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 4 | 2026-12-20 | Extended PostgreSQL smoke coverage to the Phase 3 upload/review/approval/dossier/access-log/reminder flow on migration head and concurrent active-version/replay checks. | — |
| 3 | 2026-12-17 | Recorded the scheduling load benchmark alongside the committee benchmark, the deterministic load-clock fixture, and the updated `COMMITTEE_LOAD`/`SCHEDULING_LOAD` evidence in the parallel PostgreSQL job. | — |
| 2 | 2026-11-19 | Recorded the peak-call committee load benchmark, its `load` marker, `make test-load`, and its place in the parallel PostgreSQL job. | — |
| 1 | 2026-11-04 | New document. Adopted the CI and verification policy. | — |

# CI and verification policy

## 1. Goal

Keep the feedback loop short without weakening the checks that protect `main`.

The policy separates:

- a **fast lane** that gives immediate feedback on every code change;
- an **integration lane** that runs the expensive container and end-to-end checks asynchronously;
- a **secret scan** that always runs, including documentation-only changes.

## 2. Pipeline lanes

### Fast lane

Runs on every code push and pull request:

- backend lint, type formatting, type check, tests, OpenAPI drift, dependency audit;
- backend tests enforce a minimum 80% line-coverage threshold and run `alembic check` against a migrated SQLite database;
- a PostgreSQL 16 matrix job runs migrations, `alembic check`, the authenticated API smoke test, and the peak-call load benchmark;
- frontend generated-client drift, lint, type check, tests, production build, dependency audit.

Target: finish in about four to five minutes; backend, PostgreSQL and frontend jobs run in parallel.

### Integration lane

The `Containers` job runs on:

- pull requests;
- pushes to `main`;
- manual `workflow_dispatch`.

It does not run on ordinary feature-branch pushes. It builds the runtime images once, scans them, generates SBOMs, and runs the Compose smoke flow.

Target: finish in about four to five minutes after the fast lane.

### Secret scan

The dedicated Secret scan workflow runs on every push and pull request, including documentation-only changes. Documentation can contain credentials, so it is not skipped by the path filter.

## 3. Workflow invariants

Future CI changes must preserve these rules:

1. **Do not rebuild images inside the Compose smoke job.** Build them once in CI and start Compose with `--no-build` and `TFEM_IMAGE_TAG=ci`.
2. **Keep one runtime image for API and worker.** The worker runs the same code and dependencies as the API; Compose supplies its command. Do not reintroduce a separately built worker image without a measured reason.
3. **Use Docker layer caching.** API and web builds use GitHub Actions cache with separate scopes.
4. **Cancel superseded runs.** The workflow uses a per-ref `concurrency` group with `cancel-in-progress: true`.
5. **Skip code jobs for documentation-only changes.** `docs/**` and Markdown-only changes still run the secret scan.
6. **Do not block interactive work on the integration lane.** Wait for the fast lane when immediate feedback matters. Let the integration lane report asynchronously and act on failures through notifications.
7. **Do not merge or deploy against a red `main`.** Asynchronous observation does not mean ignoring the result.
8. **Keep security gates intact.** Do not remove image scans, SBOM generation, or the Compose smoke test to save time; make them cheaper instead.

## 4. Local verification

- Run `make check` before pushing code. It is still the full local gate for lint, type check, tests, generated contracts, and the production frontend build.
- `make test` runs the backend suite with the same 80% coverage gate as CI. `make schema-check` migrates a temporary database and verifies that migrations match the SQLAlchemy metadata.
- The PostgreSQL smoke test is skipped unless `TFEM_TEST_POSTGRES_URL` points at a disposable PostgreSQL database. CI provides that database; local runs normally use SQLite. <mark class="revision">The PostgreSQL job exercises migration head, a Phase 3 upload/review/approval/dossier/access-log/reminder flow, and concurrent active-version winner/loser plus idempotent replay/dedupe checks; the full SQLite suite remains mandatory in the fast lane.</mark>
- `make test-load` runs the 224-target committee and scheduling peak-call benchmarks at the 320-thesis annual ceiling, printing `COMMITTEE_LOAD` and `SCHEDULING_LOAD` records with status, objective, elapsed time, and peak RSS. The `load` marker keeps the benchmarks out of the default `pytest` selection, so `make test` and `make check` stay quick; CI runs them in the parallel PostgreSQL job against SQLite and PostgreSQL using the deterministic load-clock fixture. Committee runs warn above 60 seconds or 1 GiB; scheduling runs fail above 300 seconds and warn above the 195 s / 135 s review marks or 2 GiB peak RSS; correctness and determinism failures always fail the job.
- Run `make visual-install` once and `make visual` when a change affects layout, drawers, tabs or feedback. It runs Playwright/Chromium at 390 and 1440 px and writes screenshots to `artifacts/visual/`; it is not part of the fast `make check` lane.
- Do not run the Compose stack before every push. Use `make up` when the running environment needs the change.
- Use `gh run watch --exit-status` only when a result is needed immediately. Otherwise rely on GitHub notifications for the integration lane.
- If a fast-lane check fails, fix it before starting unrelated work. If only the integration lane fails, keep the fast lane result and address the container failure separately.

## 5. Branch protection

If branch protection or a ruleset is enabled:

- require the fast-lane checks for code pull requests;
- require the secret scan for documentation-only pull requests;
- do not mark a path-skipped workflow as required without a gate job, because a check that never runs can leave the pull request blocked;
- run the integration lane once in the merge queue or before merge, not after every work-in-progress push.

## 6. When the policy must change

A change to this policy needs evidence: measured duration, a concrete failure mode, or a new security requirement. Do not add a new pipeline stage without saying which existing stage it replaces or why it must run in addition.
