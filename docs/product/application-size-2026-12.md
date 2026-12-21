<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-12-21 | New document. Defined application-size parameters and recorded the current working-tree baseline. | — |

# Application size baseline (December 2026)

- **Status:** Historical — point-in-time measurement (2026-12-21)
- **Scope:** Source code, API contract, database schema, frontend routes, tests, documentation, generated API artifacts, delivery configuration, and repository history
- **Source:** Current working tree at HEAD `7a5a05d` plus the uncommitted local changes present on 2026-12-21
- **Related:** [Architecture](../architecture.md), [Frontend architecture review](frontend-architecture-2026-11.md), [Volume baseline record](../operations/volume-baseline.md)

## 1. Question

How large is OficinaTFE at this point, using reproducible parameters that cover more than a single line count?

## 2. Method

Size is measured along five dimensions: functional surface, source footprint, verification footprint, delivery/configuration footprint, and repository/generated-artifact footprint.

- Counts use the current working tree and exclude `.venv`, `node_modules`, caches, build outputs, and `docs/notes`.
- Physical lines are newline counts. Code lines are non-blank lines excluding whole-line `#` and `//` comments; Python docstrings and JSX text count as code.
- Functional values come from `backend/modules/`, `backend/api/v1/`, `docs/openapi.json`, SQLAlchemy metadata after importing all model modules, Alembic versions, `frontend/src/app/routes.tsx`, the role catalogue, and `frontend/src/i18n/messages/`.
- Test values come from source files and `pytest --collect-only -q`; the five `load`-marked backend cases are reported separately because the default pytest configuration excludes them.
- Documentation values exclude `docs/notes` and this new record.
- Generated artifact bytes are compared with the tracked working-tree payload from `git ls-files` at measurement time.

## 3. Functional surface

| Parameter | Definition | Current value |
|---|---|---:|
| Domain modules | Directories under `backend/modules/` | 17 |
| API routers | Router modules under `backend/api/v1/` | 18 v1 routers plus health and metrics |
| HTTP contract | Paths / operations / component schemas in `docs/openapi.json` | 170 paths / 206 operations / 364 schemas |
| Database schema | SQLAlchemy tables / columns / foreign keys / indexes | 66 tables / 783 columns / 194 FKs / 191 indexes |
| Schema constraints | Check / unique constraints | 188 checks / 62 unique constraints |
| Migrations | Alembic revision files through `0045_review_text_limits` | 45 |
| Authorization | Roles / permissions / role-permission grants | 7 roles / 72 permissions / 200 grants |
| SPA routes | Configured routes in `frontend/src/app/routes.tsx` | 41 routes plus wildcard fallback |
| Frontend pages / features | Non-test page TSX files / feature directories | 62 page files / 14 feature areas |
| Localization | Locales / message entries | 2 locales / about 4,570 messages (ca 2,275; en 2,295) |

## 4. Source footprint

| Component | Files | Physical lines | Code lines |
|---|---:|---:|---:|
| Backend runtime (`api`, `modules`, `platform`, `shared`, `main`, `config`) | 171 | 61,186 | 55,468 |
| Worker runtime | 2 | 308 | 274 |
| Backend CLI, fixture, and volume tooling | 30 | 15,197 | 13,973 |
| Alembic migrations | 45 | 8,548 | 7,796 |
| Frontend app (TS/TSX, CSS, i18n; excluding tests and generated client) | 178 | 38,810 | 37,174 |
| Backend tests (`tests/`, including fixtures) | 79 | 36,463 | 33,279 |
| Frontend unit tests (`*.test.ts(x)` plus helpers) | 66 | 16,616 | 15,396 |
| Playwright E2E | 1 | 2,828 | 2,732 |
| Repository tooling scripts (`.py` and `.sh`) | 12 | 3,278 | 3,075 |
| Documentation Markdown | 105 | 34,326 | — |

Derived totals:

- Production code (backend runtime, worker, CLI, migrations, and frontend): **124,049 physical lines / about 114,700 code lines**.
- Backend runtime is the largest component at about **50%** of production lines; frontend is about **31%**.
- Test code is about **0.45 lines per production line** (55,907 test lines / 124,049 production lines).

## 5. Verification footprint

| Parameter | Current value |
|---|---:|
| Backend test modules | 71 |
| Backend test functions | 431 |
| Backend collected cases | 463 total: 458 default lane plus 5 load-marked |
| Frontend unit test files / cases | 59 files / 351 cases |
| Playwright E2E spec / cases | 1 spec / 30 cases |
| Total automated cases | 844 (839 in default suites) |

## 6. Delivery and configuration footprint

| Parameter | Current value |
|---|---:|
| Python direct dependencies | 11 runtime / 10 dev |
| Frontend direct dependencies | 10 runtime / 18 dev |
| Runtime settings (`Settings.model_fields`) | 62 fields |
| Compose services | 7 (`migrate`, `api`, `worker`, `backup`, `tls-init`, `web`, `mailpit`) |
| Compose volumes / networks | 5 volumes / 2 networks |
| Dockerfiles / built project images | 3 Dockerfiles / 2 project images (`tfemngr-api` shared, `tfemngr-web`) |

## 7. Repository and generated-artifact footprint

| Parameter | Current value |
|---|---:|
| Git commits | 616 |
| Tracked files | 778 |
| Tracked payload | about 34.9 MB |
| Generated `docs/openapi.json` | 12.6 MB / 307,027 lines |
| Generated `frontend/src/api/schema.d.ts` | 7.2 MB / 100,741 lines |
| Generated artifacts share of tracked bytes | about 57% |

Notable finding: the OpenAPI document is large mainly because each operation repeats nine common error responses (about 3.4 KB each), which also propagates into the generated TypeScript schema.

## 8. Summary

OficinaTFE is a medium-sized, feature-rich modular monolith: **17 domain modules**, **66 persisted tables**, **206 API operations**, and **41 SPA routes**, backed by about **124k lines of production code** and **844 automated test cases**. The main size outlier is the generated API contract, which accounts for more than half of the tracked repository bytes despite contributing no hand-written logic.
