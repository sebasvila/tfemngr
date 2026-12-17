<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 1 | 2026-12-17 | New document. Documented the realistic-volume fixture profile, isolated stack, accounts, dataset contract, bulk-insert exception, diagnostic baseline, and human role-walk script. | — |

# Realistic-volume fixture

- **Status:** Implemented — fixture, isolated stack, verification, and diagnostic baseline available; human role walk pending owner run
- **Audience:** Developers, reviewers, and human testers using the disposable `tfemngr-volume` stack
- **Source of truth:** `backend.cli.volume` and `make volume-verify`
- **Related:** [plan-amend-007](../delivery/phase-2/plan-amend-007-volume-fixture.md); [plan-amend-003](../delivery/phase-2/plan-amend-003-human-fixture-tool.md); [human-verification fixtures](human-verification-fixtures.md); [volume baseline record](volume-baseline.md)

## 1. Purpose

This profile populates a separate realistic-volume stack for observing system
performance and UI behaviour at the architecture baseline of **320 annual
theses, 224 in the peak call, and 60 teachers**. It is not a small HV scenario
and never shares volumes, manifests, or ports with `tfemngr-hv` or the normal
development stack.

The first profile is an acceptance/diagnostic baseline, not a pass/fail
benchmark gate. It supports a scale factor of 1–4 for optional stress runs.

## 2. Commands and isolation

```bash
make volume-up                 # clean reset, start stack, apply and verify the fixture
make volume-fixture            # apply the fixture profile (VOLUME_SEED=..., VOLUME_SCALE=1..4)
make volume-verify             # 85/85 read-only invariant and count checks
make volume-status             # manifest summary
make volume-accounts           # print walk accounts and MFA secrets
make volume-baseline           # record diagnostic API and browser baseline in build/volume/
make volume-down               # stop the stack, keeping its volumes
```

Defaults:

| Setting | Default |
|---|---|
| Compose project | `tfemngr-volume` |
| Application | `http://localhost:8082` |
| HTTPS | `https://localhost:8445` |
| Mailpit | `http://localhost:8027` |
| SMTP | `localhost:1027` |
| Fixture seed | `20261217` |
| Anchor | Current school date; override with `VOLUME_ANCHOR=YYYY-MM-DD` |
| Scale | `1` (supported `1–4`) |
| Manifest | `/run/tfemngr/volume/volume-manifest.json` inside the stack |
| Shared password | `test-0000-ppp` |

`volume-up` removes only the `tfemngr-volume` Compose project volumes and
recreates the stack. The profile is intentionally isolated from
`tfemngr-hv` (ports 8081/8444, Mailpit 8026) and from normal development data.

## 3. Walk accounts

All non-external accounts use the shared password `test-0000-ppp`. MFA is
mandatory only for `voladmin` and `volclerkadmin`; `make volume-accounts`
prints the current TOTP secrets.

| Login | Roles / profile | Locale | MFA | Walk purpose |
|---|---|---|---|---|
| `voladmin` | Staff, `SUPERUSER` | ca | yes | Technical checks and administration |
| `volclerkadmin` | Staff, `CLERK_ADMIN` | en | yes | Replacement queue and bulk confirmation |
| `volclerk` | Staff, `CLERK_PLAIN` | ca | no | `/committees`, `/scheduling`, day-to-day clerk work |
| `volvice` | Teacher, `VICEDEAN` | ca | no | `/overview`, `/committee-defence`, issue review |
| `volcoord` | Teacher, `DEGREE_COORDINATOR` scoped to `GINF` | en | no | Degree-scoped oversight |
| `volteacher` | Teacher, full-time | ca | no | Own topics, pending requests, supervised theses, committee service |
| `volteacher2` | Teacher, full-time | en | no | Second teacher persona and committee member |
| `volstud1` | Student, inscribed thesis | ca | no | Own thesis workspace and defence |
| `volstud2` | Student, pre-thesis with pending request | en | no | Request confirmation and pending state |
| `volstud3` | Student, pre-thesis with no active request | ca | no | Open catalogue browsing and request action |

All other teachers, students, and external advisors are profile-only records
without login accounts.

## 4. Dataset contract (scale 1)

The profile uses realistic-looking synthetic names, degrees, titles, abstracts,
and organisations. Synthetic markers (`vol.` emails/logins and `VOL-*`
references) stay out of user-visible names, titles, and abstracts. The
deterministic seed and anchor drive all content; `volume-up` is the clean reset
and a matching re-run of `apply` is a verified no-op.

| Data | Count / state mix |
|---|---|
| Academic years | 1 active year (`2026-2027` relative to the anchor), terms `T1`/`T2` |
| Calls | `T1-ORD` (96 cohort), `T2-ORD` (224 peak), `T2-ADD` (4 additional) |
| Degrees | `GINF`, `GTIC`, `DDST` (bases `GINF`/`GTIC`), `MINF` |
| Knowledge areas | 8: `CS`, `SE`, `DS`, `IA`, `XS`, `CSG`, `IHC`, `ROB` |
| Rooms | 6 active rooms (two capacity 2) + 1 disabled room; 2 blackouts |
| Teachers | 60 profiles: walk personas + profile-only teachers; 4 part-time; 4 reduced-load and 2 zero-capacity availability exclusions |
| Students | 360 profiles: 320 thesis-bearing + 40 pre-thesis |
| External advisors | 8 profile-only external advisors with plausible organisations |
| Topics | 500: 320 assigned, 140 open, 30 draft, 10 confidentiality approval |
| Topic requests | 432: 320 accepted, 32 pending (leaving 8 pre-thesis students active-request-free for catalogue browsing), 40 rejected, 24 cancelled on assignment, 16 withdrawn/cancelled |
| Confidentiality-requested topics | 28 requests: 12 approved (8 assigned + 4 open), 10 pending, 4 rejected, 2 withdrawn |
| Theses | 320 inscribed theses, including 4 DDST and mixed modality A/B examples |
| Attempts | 324: 320 active (224 `T2-ORD`, 92 `T1-ORD`, 4 `T2-ADD`) + 4 cancelled ordinary predecessors for additional-call theses; 4 late ordinary attempts |
| Term outcomes / eligibility | 324 pending outcomes; 320 current eligible standing decisions; 648 registrar events |
| Committees | 324: 320 active (three members each) + 4 superseded ordinary committees reused for the additional-call committees |
| Scheduling runs | 4 completed runs: `T1-ORD` bulk (95), representative single attempt (1), `T2-ORD` (224), `T2-ADD` (4); 324 assigned |
| Appointments | 324: 320 active (224 peak: 140 provisional + 84 confirmed; 92 T1 confirmed; 4 additional confirmed) + 4 cancelled historical appointments |
| Issues / replacements | 14 issues (4 open, 6 replacement pending, 4 dismissed); 10 replacements (6 pending, 4 rejected), including a pending replacement |

Every active committee is checked for role composition, full-time membership,
supervisor exclusion, degree/area rules, and no scheduling conflicts. Active
appointments use unique feasible slots, active rooms, no blackouts, and valid
committee links.

## 5. Service-first exception and verification

The volume profile follows the accepted narrow exception in
[plan-amend-007](../delivery/phase-2/plan-amend-007-volume-fixture.md):

- Reference data, slot generation, walk persona accounts, and one
  representative end-to-end late-enrolment thesis are created through the real
  services. The representative thesis has its own completed committee and
  scheduling run and a confirmed appointment.
- High-volume profile rows use direct ORM bulk inserts without per-row user
  audit/outbox noise.
- `make volume-verify` checks 85 read-only invariants covering reference data,
  account roles/scopes, realistic names/titles, topic/request/confidentiality
  counts, attempts, outcomes, eligibility, committee composition and rules,
  reused additional committees, appointment mix/scheduling constraints,
  issues/replacements, manifest summary, and the representative service path.

## 6. Diagnostic baseline

`make volume-baseline` records:

- `build/volume/api-baseline.json`: HTTP latency and per-request SQL query
  counts for 23 target read endpoints, plus response totals and database size.
  The query-count header is enabled only in development/test environments when
  explicitly requested.
- `build/volume/ui-baseline.json`: Playwright route timing, table row counts,
  load-more/filter/tab/history-drawer timings, long tasks, and JS heap
  observations at 1440×900.
- `build/volume/manifest.json`: volume manifest summary from the stack.

The first run is recorded in [volume-baseline.md](volume-baseline.md) as a
diagnostic baseline, not a hard pass/fail gate. Re-run after changes and
compare trends; the API baseline also supports checking for new query
fan-out.

## 7. Human role-walk script

Run this after `make volume-up` and record findings in the observation/issue
linked to the walk. Capture expected counts, waits, errors, layout issues, and
anything that needed scrolling or unloaded data; the first walk is findings,
not a pass/fail gate.

### Teacher — `volteacher`

1. Open `/topics`: confirm assigned/open topic counts, page through at least
   two pages, search by realistic title/owner text, and confirm assigned tab
   counts match `status_counts`.
2. Open `/requests`: confirm pending request total (12 for `volteacher`), load
   more if needed, and open a request detail.
3. Open `/theses-in-progress`: confirm 31 supervised/loaded rows and paginate or
   load more; open a thesis detail.
4. Open `/my-defence`: confirm the loaded committee-service rows and check
   dates/rooms; open a defence issue form on one row.

### Coordinator / vice-dean — `volvice`, `volcoord`

1. As `volvice`, open `/overview`: topics first page shows 100 of 140; use
   load more; filter by degree/confidentiality/search; switch to Theses and
   verify 100 of 320 with load more; try state/call filters.
2. Open `/committee-defence`: confirm 100 of 320, load more, filter by
   committee/appointment, and open the history drawer on a row.
3. Open `/committee-review`: confirm 14 issues (open + replacement pending) and
   filter/layout; as `volcoord`, confirm degree-scoped data excludes other
   degrees.

### Clerk / clerk-admin — `volclerk`, `volclerkadmin`

1. As `volclerk`, open `/committees`: select `T2-ORD`, confirm run list and
   224 committee total, page through at least two pages, open a committee.
2. Open `/scheduling`: select `T2-ORD`, confirm 224 appointments total, page,
   and exercise state/date/room filters; open a scheduling run and a
   provisional appointment.
3. As `volclerkadmin`, open `/committee-replacements` and confirm 6 pending
   replacements; check `/admin/reference` and `/admin/people` pages with large
   lists.

### Student — `volstud1`, `volstud2`, `volstud3`

1. As `volstud3`, open `/topics`: page through the open catalogue, search,
   filter by degree, and open an abstract.
2. As `volstud2`, open `/requests`: confirm the pending request and redirect
   behaviour from the catalogue; inspect the request detail.
3. As `volstud1`, open `/my-thesis`: confirm dates, status, committee, and
   confirmed defence; check the thesis workspace rendering and navigation.

## 8. Constraints and follow-ups

- Do not run the volume profile against `tfemngr-hv` or production data.
- Keep the normal `make test-load` planner/solver benchmark path unchanged.
- The human role walk remains pending owner order; the automated baseline is
  diagnostic only.
- Baseline findings and candidate follow-ups, including measured read-model
  fan-out, are recorded in [volume-baseline.md](volume-baseline.md).
