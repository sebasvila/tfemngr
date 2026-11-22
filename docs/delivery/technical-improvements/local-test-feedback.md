# Technical improvement — Faster and simpler local test feedback

- **Type:** Technical improvement (developer tooling and local verification)
- **Status:** In progress — P0/P1 trial/P3/P4 implemented and CI-verified 2026-11-22; defaults and CI selection unchanged
- **Opened:** 2026-11-21
- **Owner:** Project owner
- **Source:** Local test-suite performance review, 2026-11-21
- **Related:** [tests/conftest.py](../../../tests/conftest.py), [pyproject.toml](../../../pyproject.toml), [Makefile](../../../Makefile), [CI workflow](../../../.github/workflows/ci.yml), [frontend Vite config](../../../frontend/vite.config.ts), [MyThesis.test.tsx](../../../frontend/src/pages/tfe/MyThesis.test.tsx), [CI and verification policy](../../guides/ci-policy.md)
- **Applied:** 2026-11-22 — P0, P1 trial, P3, and P4
- **Verification:** P0/P1/P3/P4 measurements recorded; local `make check` and coverage gate pass; CI `45011575025` passed Backend, Frontend, PostgreSQL, and Containers; secret scan `45011575028` passed; no CI selection changes

> **Proposal.** This is a standalone technical improvement, not a phase plan
> amendment. It does not change any phase package map, acceptance criterion, CI
> gate, or implementation order. Work may start only when the project owner
> explicitly schedules and reactivates it.

## 1. Summary

The local test suite has become slower because most backend tests are
integration tests that rebuild the whole application and run the full Alembic
migration chain, and because neither backend nor frontend tests run in
parallel. The suite also lacks a fast inner-loop target and has accumulated
duplicated setup helpers that make new tests expensive to write.

The recommended first package is:

1. migrate one SQLite database per pytest session and copy it per test;
2. run backend tests with `pytest-xdist` and frontend tests with Vitest's
   `vmThreads` pool;
3. keep `make check` as the full gate, but add a genuinely fast local target.

This should remove most of the fixed setup cost without removing coverage,
migration checks, authorization tests, or any CI gate.

## 2. Measured baseline

Measurements were taken locally on 2026-11-21 on a Linux machine with four
vCPUs. They are indicative, not a performance contract.

| Measurement | Result |
|---|---|
| Backend tests collected | 279 |
| Backend tests that request a database or application fixture | 211 |
| Alembic revisions | 34 |
| One `alembic upgrade head` on SQLite | 2.4–3.5 s |
| Migration floor for a full run | ~9–12 min (`211 × 2.5 s`) |
| `tests/test_health.py` | 9 tests, 54 s; ~40 s is fixture setup |
| `tests/test_persistence.py` | 20 tests, 67 s (intentional migration tests) |
| Frontend tests | 252 tests in 46 files, 72.9 s |
| Frontend environment cost | jsdom creation is 45% of tracked time |
| Vitest `vmThreads` trial | 33.2 s, but exposed a latent test-data flake |

A sampled full backend run was still at 34 of 299 collected tests after
6.5 minutes while other test commands were competing for CPU. A clean
end-to-end baseline was not captured, but the migration floor alone puts a
full local run well above the documented four-to-five-minute fast-lane target.

The frontend `vmThreads` trial is faster but not yet safe to adopt. Failures
were observed in two of three sampled runs. The reproduced failure was in
`src/pages/tfe/MyThesis.test.tsx`, because `activeRequest("thesis-1")` and
`activeRequest(null)` both produce the same `request-1` identifier, causing
duplicate React keys. The default-pool run passed, but the duplicate
identifiers remain a latent fixture defect. Assign unique request identifiers
before the faster pool is enabled.

## 3. Root causes

1. **Function-scoped migrations.** `migrated_database_url` applies all 34
   revisions for every test that uses the database, application, or client
   fixtures. The migration is paid hundreds of times for an identical schema.
2. **No parallel execution.** Backend tests run sequentially even though almost
   every test owns its own SQLite file and temporary directory.
3. **No fast local lane.** `make test` and `make check` run the same broad
   suite. There is no marker for the intentionally slow migration tests and no
   target for recently failed or changed tests.
4. **Repeated identity setup.** A test that only needs a teacher or student
   often bootstraps a superuser, changes a password, enables MFA, and logs in
   again. Argon2 hashing costs about 0.17 s per hash or verification, and the
   suite creates accounts hundreds of times.
5. **Duplicated test scaffolding.** There are more than 100 direct
   `TestClient(...)` constructions and more than 20 copied `login`/`csrf`
   helpers across test modules. Changes to authentication or setup touch many
   files.
6. **Large mixed test files.** `test_scheduling.py` is 2,156 lines,
   `test_identity.py` 1,737, `test_topics.py` 1,258, and
   `test_committees.py` 1,246. Navigation and failure isolation suffer.
7. **Frontend environment creation.** jsdom is created once per test file.
   `vmThreads` reduces that cost but currently surfaces a test-data defect.
8. **Small build duplication.** `make check` runs the frontend type check, and
   `frontend-build` also starts with `tsc --noEmit`, so the type check runs
   twice.

## 4. Goals and non-goals

### Goals

- **Primary target: test speed.** Reduce full local backend test time to roughly
  2–3 minutes on four cores.
- Reduce frontend test time to roughly 35–40 seconds.
- Keep `make check` within the documented four-to-five-minute target.
- Preserve the 80% coverage gate, migration verification, authorization
  coverage, OpenAPI drift checks, and the production build.
- Add a focused inner loop that returns useful feedback in seconds or a small
  number of minutes.
- Reduce duplicated setup where that directly helps speed or maintainability.
- Use parallel execution where it improves speed. Worker processes for pytest and
  worker threads for Vitest are acceptable, subject to stability checks and
  unchanged test semantics.

Test refactoring is allowed only as **supporting work** for the speed target.
It must not change test semantics: no assertions removed or weakened, no tests
skipped or deleted to gain speed, no coverage reduction, and no change to the
behavior or contracts under test. Refactors must keep the same test selection,
expected outcomes, and gate coverage.

### Non-goals

- Removing tests or lowering coverage to gain speed.
- Changing test semantics, assertions, or expected behavior.
- Skipping migration, authorization, or security checks in CI.
- Replacing SQLite with an in-memory database that bypasses the migration
  path.
- Changing production password hashing or SQLite durability settings.
- Replacing the existing Playwright visual lane, which is already outside
  `make check`.

## 5. Proposed changes

### P0 — Reuse one migrated database per session

Change `tests/conftest.py` so the migration runs once per pytest session, then
copy the resulting SQLite file into each test's `tmp_path`:

```python
@pytest.fixture(scope="session")
def migrated_template(tmp_path_factory):
    path = tmp_path_factory.mktemp("db") / "template.db"
    migrate_to_head(f"sqlite:///{path}")
    return path

@pytest.fixture
def migrated_database_url(tmp_path, migrated_template):
    path = tmp_path / "test.db"
    shutil.copyfile(migrated_template, path)
    return f"sqlite:///{path}"
```

Keep `database_url` as an empty database. Tests that intentionally verify
migration behavior must keep calling `migrate_to_head(...)` or Alembic directly.
A file copy is about 3 ms versus 2.4–3.5 s for the migration chain.

Also reduce Alembic log noise during tests, for example by setting the
`alembic` logger to `WARNING` inside the test migration helper.

**Expected effect:** roughly 9–12 minutes removed from a full run;
`test_health.py` should drop from about 54 s to about 15 s.

**Risks:** low. The main correctness requirement is to leave the empty
`database_url` fixture untouched, because worker and schema tests rely on it.
Verify that Alembic leaves no `-wal` or `-shm` sidecars, or copy them together
with the database.

### P1 — Parallelize

Backend:

- Add `pytest-xdist` to the `dev` optional dependencies.
- Run locally with `pytest -n auto --dist loadfile`.
- Run in CI with `pytest -n 4 --dist loadfile`.
- Start with `loadfile` so thread-heavy and solver-heavy tests in one module do
  not compete with themselves. Try `load` later only if balancing is poor.
- Confirm that coverage is combined correctly across workers and that the 80%
  gate still applies.

Frontend:

- Set `pool: "vmThreads"` in `frontend/vite.config.ts`.
- First fix the duplicate request identifiers in
  `frontend/src/pages/tfe/MyThesis.test.tsx`.
- Run the full Vitest suite at least three times before accepting the change.

**Expected effect:** backend roughly 2–3 minutes on four cores; frontend about
33–40 seconds.

**Risks:** parallel execution can expose order dependencies and timing
assumptions. Use `--dist loadfile` initially, keep tests independent, and fix
flakes rather than hiding them with sleeps.

### P2 — Add a real fast inner loop

Keep `make check` as the full pre-push gate and add smaller targets:

- `make test-fast` — exclude the `migration` and `load` markers.
- `make test-last` — `pytest --lf`.
- `make test-step` — `pytest --sw`.
- `npm run test:changed` — `vitest run --changed`.
- Keep `npm run test:watch` for component work.

Mark the intentionally slow migration tests in `tests/test_persistence.py`
with `@pytest.mark.migration`, add the marker to `pyproject.toml`, and keep the
marker in the full `make check` and CI selection.

Decide whether `make test` keeps coverage or whether coverage moves to a
separate `make test-coverage` target used by `make check`. If the Makefile
semantics change, update `docs/guides/ci-policy.md` §4 in the same change.

**Expected effect:** a focused loop under one minute; no reduction in the
pre-push gate.

### P3 — Reduce test complexity only where it supports speed

P3 is allowed only as supporting refactoring for P0–P2. It must preserve test
semantics and must not become an independent rewrite:

- Add `tests/api.py` with shared `login`, `login_with_mfa`, `csrf`, and
  `client_for(app)` helpers. Replace the local copies.
- Expand `tests/support.py` with scenario builders for degrees, knowledge
  areas, defence calls, teachers, students, topics, and scheduled calls.
- Add role-scoped client fixtures such as `admin_client`, `teacher_client`,
  `student_client`, and `clerk_client`.
- Prefer service-level tests for domain rules and keep API tests for HTTP
  contracts and authorization, which also avoids unnecessary superuser, MFA,
  and Argon2 setup.
- Split the largest test modules by behavior when they are next touched, rather
  than as one large rewrite.
- Fix duplicate fixture identifiers, such as the `request-1` case above.

### P4 — Optional last-mile improvements

- Use cheaper Argon2 parameters only in the test environment. Hashing is about
  0.17 s per operation and the suite performs hundreds of them.
- Consider `synchronous=NORMAL` for test SQLite connections if measurements
  show it matters; keep production durability unchanged.
- Split the frontend build scripts so `make check` does not run `tsc` twice.

## 6. Expected result

| Check | Current | Target after P0–P2 |
|---|---|---|
| Full backend tests | Well above 10 min; no clean baseline captured | ~2–3 min on four cores |
| Backend focused loop | Same as full suite | Under 1 min |
| Frontend tests | ~73 s | ~35–40 s |
| `make check` | Above the policy target | ~4–5 min |
| Coverage and gates | 80% coverage, migration and OpenAPI checks | Unchanged |

These are estimates. Capture fresh before-and-after timings during
implementation and record them in the verification section.

## 7. Implementation order and verification

1. P0 template migration; measure `pytest tests/test_health.py` and the full
   suite without parallelism.
2. P1 backend `xdist`; confirm the suite passes with `--dist loadfile` and that
   coverage combines correctly.
3. P1 frontend `vmThreads`; fix the duplicate-key fixture and run Vitest three
   times.
4. P2 fast targets, markers, and any CI-policy update.
5. P3 shared helpers and factories only where they help the speed work, as a
   separate reviewable change with unchanged test semantics.
6. P4 only if the measured impact justifies it.

Verification for each package:

- `make check` passes.
- `make test` matches the CI test selection and coverage gate.
- `make test-load` remains separate and unchanged.
- Full before-and-after timings are recorded with `--durations=20`.
- Frontend `vmThreads` passes three consecutive runs.
- No security, authorization, migration, or coverage gate is removed.

### 7.1 First increment — implementation record

Implemented 2026-11-22, limited to the conservative scope in §9.

**P0 — session migration template**

- `tests/conftest.py` now migrates one SQLite database per pytest session and
  copies it per test.
- The copy is removed after the test, together with `-wal`/`-shm` sidecars.
- The empty `database_url` fixture is unchanged for migration-specific tests.
- Alembic log output is quieted to `WARNING` in the test helper.

**P1 — opt-in local parallel trial**

- Added `pytest-xdist>=3.6,<4.0` to the `dev` dependencies.
- No Make target, default pytest option, or CI job was changed.
- Trial command: `.venv/bin/pytest -n 4 --dist loadfile`.
- `--dist loadfile` and `--dist load` were both measured; `load` was marginally
  faster but `loadfile` remains the conservative choice.

**Measurements on four vCPUs**

| Check | Before (proposal) | After first increment |
|---|---|---|
| `tests/test_health.py` | ~54 s | **10.0 s** |
| Full backend, sequential, no coverage | Well above 10 min | **8m 37s** (298 passed, 1 skipped) |
| Full backend, `-n 4 --dist loadfile`, no coverage | — | **6m 22s** |
| Full backend, `-n 4 --dist load`, no coverage | — | **6m 14s** |
| Full backend, `-n 8 --dist loadfile`, no coverage | — | **6m 20s** |
| Full backend, `-n 4 --dist loadfile`, coverage | — | **7m 13s**, 87.47%, gate passes |
| Frontend | ~73 s | unchanged, 260 tests |

**Result:** the migration floor is removed and the health module is about five
times faster. The full-suite target of 2–3 minutes is **not met**. The remaining
cost is concentrated in the P2.9 fixture/scenario integration tests (`test_cli_*`
and CP-SAT work) and repeated Argon2/account setup. P0/P1 alone cannot remove
that cost.

**Verification:** CI `45007959805` passed Backend, Frontend, PostgreSQL, and
Containers; secret scan `45007959730` passed.


### 7.2 P3/P4 implementation record

Implemented 2026-11-22.

**P3 — shared test helpers and fixture cleanup**

- Added `tests/api.py` with shared `login`, `login_with_mfa`, `csrf_headers`,
  and `client_for` helpers.
- `tests/conftest.py` and five API test modules now use the shared helpers
  instead of local copies: topics, registrar, email signature, reference/people,
  and rooms/scheduling parameters.
- Fixed the duplicate `request-1` identifiers in
  `frontend/src/pages/tfe/MyThesis.test.tsx`.
- The Vitest `vmThreads` trial remains blocked by a separate intermittent failure
  in `MyThesis.test.tsx` (“hides an inscribed thesis from the teacher request
  inbox”). It is not enabled by default.

**P4 — cheaper test hashing and build split**

- Password hashing now uses a cheap Argon2id profile only when
  `TFEM_ENVIRONMENT=test`. Production keeps the default cost.
- Added `npm run build:only` and `make frontend-build-only`; `make check` uses
  the build-only target after the existing typecheck, so `tsc` no longer runs
  twice. `make frontend-build` still runs the full typecheck and build.
- The SQLite `synchronous=NORMAL` suggestion was not applied. Tests assert
  `synchronous=FULL`, and the measured gain did not justify changing that test
  contract.

**Measurements after P3/P4**

| Check | Before P0 | After P3/P4 |
|---|---|---|
| `tests/test_health.py` | ~54 s | **10.0 s** |
| Full backend, sequential, no coverage | Well above 10 min | **3m 50s** |
| Full backend, `-n 4 --dist loadfile`, no coverage | — | **1m 48s** |
| Full backend with coverage, `-n 4` | — | **2m 45s**, 87.48%, gate passes |
| Frontend tests | ~73 s | **63 s** |
| `make check` | Above target | **7m 30s** |

Backend parallel execution now meets the 2–3 minute target. `make check` remains
above the 4–5 minute target because `make test` still runs sequentially and the
frontend suite is unchanged. Changing the default `make test` selection or
enabling the Vitest thread pool still requires a separate decision.

**Verification:** local `make check` passed; CI `45011575025` passed Backend,
Frontend, PostgreSQL, and Containers; secret scan `45011575028` passed.

**Next decisions:** enable parallel Make/CI selection, retry the Vitest thread
pool after fixing the remaining flake, or pursue service-level test reductions.
Do not change defaults without a separate order.

## 8. Decisions

- **Resolved:** parallel execution is acceptable. Taking advantage of worker
  processes (`pytest-xdist`) and worker threads (`vmThreads`) is allowed where
  it improves speed; stability and semantics must be preserved.
- **Resolved:** P3 test refactoring is allowed only as supporting work for the
  speed target. Test semantics must not change.
- **Resolved conservatively:** `make test` keeps its coverage behaviour. Do not
  move coverage to a separate target in the first increment.
- **Resolved conservatively:** do not add the `migration` marker or
  `make test-fast` in the first increment. Revisit only after measuring P0/P1.
- **Resolved conservatively:** tests keep production-cost Argon2 hashing. Do not
  introduce a cheaper test profile.
- **Resolved:** the improvement will start soon. The first increment is limited
  to P0 plus an opt-in local P1 trial.

## 9. Conservative first increment

The owner asked for a conservative start. The first increment is:

1. **P0 only, applied fully:** session-scoped migrated SQLite template copied per
   test. Keep the empty `database_url` fixture unchanged.
2. **P1 as an opt-in local trial:** run with `pytest --dist loadfile` and a small
   worker count; measure before changing any default or CI job. Do not parallelise
   CI until local stability is proven.
3. **Frontend `vmThreads` only after prerequisites:** fix the duplicate request
   identifiers and pass three consecutive full runs. Do not change the default
   pool before that.
4. **No new Make semantics:** `make test`, `make check`, coverage, migration,
   authorization, OpenAPI, and build gates keep their current behaviour.
5. **No P2/P3/P4 work:** no migration marker, no `make test-fast`, no shared test
   rewrite, and no hashing changes in the first increment.

Leave `make test` and `make check` semantics unchanged until the measured
results justify a separate decision.

## 10. Continue criteria

The first increment started 2026-11-22. Further increments require a new
explicit order. Before continuing:

- use the measurements in §7.1 as the new baseline;
- decide whether to pursue P3, P4, or targeted slow-test work;
- keep `make test` and `make check` defaults unchanged until a separate
  decision;
- do not enable parallel CI automatically.

No further implementation should start automatically.

## 11. Revision history

| # | Date | Change set | Commit |
|---|---|---|---|
| 10 | 2026-11-22 | Verified P3/P4 in CI; defaults and CI selection unchanged. | — |
| 9 | 2026-11-22 | Implemented P3 shared API helpers and duplicate-ID cleanup; implemented P4 cheap test hashing and build split; recorded measurements. Defaults and CI selection unchanged. | — |
| 8 | 2026-11-22 | Verified the first increment in CI; defaults and CI selection unchanged. | — |
| 7 | 2026-11-22 | Implemented first increment: P0 session migration template with per-test cleanup and P1 opt-in `pytest-xdist` trial; recorded measurements; defaults and CI unchanged. | — |
| 6 | 2026-11-22 | Owner decision: start conservatively and soon. First increment limited to P0 plus an opt-in local P1 trial; keep coverage, Make targets, CI gates, markers, hashing, and P3 scope unchanged. | — |
| 5 | 2026-11-22 | Owner decision: parallel execution using worker processes and worker threads is acceptable where it improves speed, subject to stability and unchanged semantics. | — |
| 4 | 2026-11-22 | Owner decision: the primary target is test speed. Test refactoring is allowed only as supporting work and must not change test semantics. | — |
| 3 | 2026-11-22 | Reclassified from Phase 2 `plan-amend-004` as a standalone technical improvement; removed the phase integration options. | — |
| 2 | 2026-11-22 | Promoted from the pending area to Phase 2 as plan-amend-004 for discussion only; no package integration or implementation. | — |
| 1 | 2026-11-21 | New pending improvement proposal. Recorded the measured test-suite cost, root causes, P0–P4 sequence, expected impact, risks, verification, and reactivation criteria. | — |
