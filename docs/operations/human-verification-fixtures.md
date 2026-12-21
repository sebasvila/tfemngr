# Human verification fixture data catalogue

<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 5 | 2026-12-22 | Documented the exceptional-approval summary's paired deadline/state fact, original-approver display name, and localized missing-approver fallback in the `submission-review` and `submission-expired` walkthroughs. | `1b03ac1` |
| 4 | 2026-12-21 | Documented automatic human-readable display filenames on Phase 3 submission/review/dossier/access-log surfaces, with fixture original filenames retained as provenance metadata. | — |
| 3 | 2026-12-21 | Documented the VICEDEAN Overview → Theses exceptional-approval row action walkthrough for the `submission-review` and `submission-expired` scenarios. | — |
| 2 | 2026-12-20 | Added Phase 3 fixture coverage: four submission/review/approval/expiry scenarios, synthetic PDF/ZIP files, checksum and metadata verification, manifest IDs, expiry clock probes, and updated counts and reset notes. | — |
| 1 | 2026-11-21 | New document. Documented L0–L2 fixture levels and the Phase 2 P2.9 scenario catalogue; replacement scenarios amended 2026-11-24. | — |

- **Status:** Complete — L0–L2 and all 23 catalogue scenarios implemented through Phase 3 (2026-12-20); replacement scenarios amended for plan-amend-006 execution semantics 2026-11-24. Contract for P2.9 / [plan-amend-003](../delivery/phase-2/plan-amend-003-human-fixture-tool.md)
- **Audience:** Human testers and reviewers using the disposable `tfemngr-hv` stack
- **Source of truth:** The fixture CLI and its `status`/`verify` output must match this catalogue
- **Related:** [Human verification plan](workflow-human-verification-plan.md); [plan amendment](../delivery/phase-2/plan-amend-003-human-fixture-tool.md); [runbook](runbook.md)

## 1. Purpose

This catalogue records the particular data each fixture level and scenario is expected to populate. It is written for a human tester: it says which accounts to use, which record codes to look for, what state each record should be in, and which UI path the data is meant to exercise.

The fixture is service-first. The data below is the expected result of applying the real domain services, not a list of direct SQL inserts.


Phase 3 adds four service-first submission/review/approval/expiry scenarios to
the same catalogue. They use deterministic synthetic PDF and ZIP fixture files
written through the content-addressed storage port, and their manifests expose
the submission, version, file, and private-notice record IDs for inspection.


## 1.1 Relationship to the Phase 1 plan

There are two related but distinct documents:

- [workflow-human-verification-plan.md](workflow-human-verification-plan.md) is the
  Phase 1 manual plan with scenarios H-01–H-13. It covers Phase 1 through
  registrar inscription and oversight, and does not cover Phase 2 committees or
  scheduling.
- This catalogue is the Phase 2 P2.9 overlay. It covers eligibility, enrolment,
  committees, scheduling, and appointments.

`make human-verify-up` loads only the Phase 1 fixture. Apply the Phase 2 overlay
separately:

```bash
make human-verify-fixtures FIXTURE_SCENARIO=ordinary-single
```

`clerk-review` is a **required Phase 2 clerk scheduling-review scenario**, not
an optional extension. It is a state variant of `ordinary-single`: one ordinary
thesis, committee, and completed run, with the appointment left provisional so a
clerk can confirm or move it.

## 2. Shared conventions

### 2.1 Anchor date

- `A` is the fixture anchor date. It defaults to the day the fixture is applied.
- `--anchor YYYY-MM-DD` overrides it for reproducible runs.
- Dates below are relative to `A`. Examples use an anchor of 2026-11-21.
- Scenario-specific anchors are listed in §4. The CLI applies the scenario anchor before calculating windows and defence periods.

### 2.2 Credentials and locale

- Every account uses the shared human-verification password `test-0000-ppp`.
- `admin` and `clerkadmin` require MFA; `make human-verify-accounts` prints their dev-only TOTP secrets and provisioning URIs.
- Every account has a primary locale (`ca` or `en`) as listed below.
- Fixture records use the `HV-*` namespace and `[HV ...]` titles so they are easy to find and reset.

### 2.3 Phase 3 synthetic files, clock probes, and manifest IDs


- Submission fixture files are deterministic: a minimal valid one-page PDF
  manuscript (`%PDF-1.4`, computed xref, trailer, `%%EOF`, under 4 KiB) and a
  deterministic `ZIP_STORED` auxiliary archive with fixed DOS timestamps (under
  4 KiB), both derived from the stable fixture record key. Different keys produce
  different bytes and SHA-256 checksums.
- Files are written through the P3.2 storage port under the configured
  `files_root`; the `SubmissionVersion` and `FileObject` rows carry the exact
  checksum, size, media type, original filename, and storage key. `fixture-verify`
  re-hashes each stored object and confirms no temporary staging files remain.
- Read surfaces and downloads show the automatic human-readable display filename derived from the student, truncated thesis title, call, version, and validated extension (for example `student-one_hv-submission-review-single-degree-thesis_hv-ord_v2.pdf` or `.zip`); the synthetic `original_filename` remains the stored provenance value and fixture-verification metadata.
- Phase 3 fixtures reuse the existing `--anchor YYYY-MM-DD` date anchor and the
  existing injectable service clock seam. Submission and review services use the
  anchor noon instant; deadline expiry uses the call's `submission_deadline`
  instant explicitly. Tests probe `deadline - 1s`, `deadline`, and
  `deadline + 1s`; there is no runtime CLI clock switch, `--at` flag, or
  production fixture route.
- Scenario manifests add `submission`, `version`, `active_version`,
  `manuscript_file`, optional `auxiliary_file`, optional `superseded_version`,
  and optional `private_notice` IDs alongside the existing bundle IDs. The
  `submission-ddst-additional` manifest also records `additional_attempt`.


## 3. Level inventories

### 3.1 L0 — Identity and persons

The first increment creates the minimal active degree set required by the personas: `GINF`, `GTIC`, and `DDST`. L1 reuses and enriches that degree set and adds the term and call reference data.

| Login | Profile / roles | Locale | MFA | Purpose |
|---|---|---|---|---|
| `admin` | Staff, `SUPERUSER` | `ca` | yes | Fixture actor and superuser checks |
| `clerkadmin` | Staff, `CLERK_ADMIN` | `en` | yes | Bulk confirmation, resources, availability, corrections |
| `clerk` | Staff, `CLERK_PLAIN` | `ca` | no | Normal committee, scheduling, and import work |
| `vice` | Teacher, `VICEDEAN` | `ca` | no | Replacement and issue review; not committee-eligible |
| `coord` | Teacher, `DEGREE_COORDINATOR` scoped to `GINF` | `en` | no | Degree-scoped oversight; not committee-eligible |
| `teacher1` | Teacher, full-time, `GINF`/`CS` | `ca` | no | Advisor for the single-degree thesis |
| `teacher2` | Teacher, part-time, `GTIC`/`SE` | `en` | no | Co-advisor; excluded from committee eligibility by part-time status |
| `teacher3` | Teacher, full-time, `GINF`/`CS` | `ca` | no | Committee president |
| `teacher4` | Teacher, full-time, `GTIC`/`SE` | `en` | no | Committee first vocal; later reduced-load exclusion |
| `teacher5` | Teacher, full-time, `DS` only | `ca` | no | Committee second vocal for undergraduate theses |
| `teacher6` | Teacher, full-time, `GINF`/`CS` | `en` | no | Replacement candidate for president or first vocal |
| `teacher7` | Teacher, full-time, `DS` only | `ca` | no | Replacement candidate for second vocal |
| `stud1` | Student, `GINF` | `ca` | no | Ordinary single-degree thesis |
| `stud2` | Student, `GINF` | `en` | no | Pending eligibility, no attempt |
| `stud3` | Student, `GINF` | `ca` | no | Negative eligibility, no attempt |
| `stud4` | Student, `DDST` | `en` | no | Double-degree additional-call thesis |
| `stud5` | Student, `GINF` | `ca` | no | Late ordinary enrolment |
| `external1@example.com` | External person, external advisor | — | — | Modality B external advisor; no account |

`vice`, `coord`, and `teacher2` have `full_time = false` or no committee-eligible links so they do not disturb deterministic committee selection.

### 3.2 L1 — Academic reference

| Record | Code | Key facts |
|---|---|---|
| Academic year | `HV-2026-2027` | Starts `A-180`, ends `A+180` |
| Past term | `HV-T0` | `A-180` to `A-61`; no active call |
| Current term | `HV-T1` | `A-30` to `A+60`; ordinary call |
| Future term | `HV-T2` | `A+61` to `A+180`; no active call |
| Single degree | `GINF` | Undergraduate, 18 TFE credits |
| Single degree | `GTIC` | Undergraduate, 20 TFE credits |
| Double degree | `DDST` | Undergraduate, bases `GINF` and `GTIC`, credits `38` |
| Knowledge areas | `CS`, `SE`, `DS` | Computer Science, Software Engineering, Data Science |
| Ordinary call | `HV-ORD` | `T1`; enrolment `A-14` to `A+7`; submission `A+15`; defence `A+30` to `A+44`; issue cutoff `A+16`; `K=3`; maximum simultaneous `2`; solver limit `120` |
| Additional call | `HV-ADD` | `T1`; enrolment `A+16` to `A+30`; submission `A+45`; defence `A+46` to `A+60`; issue cutoff `A+32`; `K=3`; maximum simultaneous `2`; solver limit `120` |

Teacher links:

| Teacher | Areas | Degrees |
|---|---|---|
| `teacher1` | `CS` | `GINF` |
| `teacher2` | `SE` | `GTIC` |
| `teacher3` | `CS` | `GINF` |
| `teacher4` | `SE` | `GTIC` |
| `teacher5` | `DS` | none |
| `teacher6` | `CS` | `GINF` |
| `teacher7` | `DS` | none |

All students have topic-request access allowed. `stud4` has `DDST` as the primary degree and the two base-degree snapshots on the thesis.

### 3.3 L2 — Scheduling resources

| Record | Code | Key facts |
|---|---|---|
| Room | `HV-R1` | Capacity `1`, active |
| Room | `HV-R2` | Capacity `2`, active |
| Room | `HV-R3` | Capacity `1`, disabled |
| Ordinary pattern | `HV-SP-ORD` | `09:00–12:00`, 60-minute slots, `A+30` to `A+34`, excludes `A+32` |
| Ordinary slots | `HV-SL-ORD-*` | 12 slots (4 days × 3) |
| Additional pattern | `HV-SP-ADD` | `09:00–12:00`, 60-minute slots, `A+46` to `A+48` |
| Additional slots | `HV-SL-ADD-*` | 9 slots (3 days × 3) |
| Blackout | `HV-BL-001` | `HV-R1`, `HV-ORD`, `A+31 10:00`, reason “Maintenance” |
| Call parameters | — | `K=3`, maximum simultaneous `2`, solver limit `120` |

The ordinary pattern deliberately leaves `A+31 09:00` free for the `stale-resources` scenario.

### 3.4 L3–L5 — Scenario-composed layers

L3–L5 are conceptual layers composed by scenarios. The records in the three
tables below are catalogue labels; each scenario builds only the subset it
needs. The CLI exposes bulk `--level` values `0–2`; there is no standalone
`--level 3/4/5` target.

#### L3 — Thesis pipeline

| Record | Code | State and key facts |
|---|---|---|
| Topic | `HV-TOPIC-001` | Published and assigned to `stud1`; accepted request |
| Topic | `HV-TOPIC-002` | Published and assigned to `stud4`; accepted request |
| Topic | `HV-TOPIC-003` | Published; pending request from `stud2` |
| Topic | `HV-TOPIC-004` | Draft owned by `teacher1` |
| Topic | `HV-TOPIC-005` | Confidentiality review pending |
| Request | `HV-REQ-001` | Accepted for `stud1` on `HV-TOPIC-001` |
| Request | `HV-REQ-002` | Accepted for `stud4` on `HV-TOPIC-002` |
| Request | `HV-REQ-003` | Pending for `stud2` on `HV-TOPIC-003` |
| Request | `HV-REQ-004` | Rejected/withdrawn for `stud3` |
| Thesis | `HV-TH-001` | `GINF`, `stud1`, inscribed; advisor `teacher1`, co-advisor `teacher2`; areas `CS`/`SE`; registrar reference `HV-TH-001` |
| Thesis | `HV-TH-002` | `DDST`, `stud4`, inscribed; advisor `teacher1`, co-advisor `teacher2`; areas `CS`/`SE`; primary + base degree snapshots; registrar reference `HV-TH-002` |
| Thesis | `HV-TH-003` | `GINF`, `stud2`, inscribed; no official eligibility and no attempt |
| Thesis | `HV-TH-004` | `GINF`, `stud3`, inscribed; official negative eligibility and no attempt |
| Thesis | `HV-TH-005` | `GINF`, `stud5`, inscribed; late ordinary path |
| Registrar event | `HV-RE-001` | Completed inscription evidence for `HV-TH-001` |
| Registrar event | `HV-RE-002` | Completed inscription evidence for `HV-TH-002` |
| Registrar event | `HV-RE-005` | Completed inscription evidence for `HV-TH-005` |
| Eligibility | `HV-EL-001` | Official eligible, `stud1`, `T1` |
| Eligibility | `HV-EL-002` | Official eligible, `stud4`, `T2` |
| Eligibility | `HV-EL-003` | Official negative, `stud3`, `T1` |
| Eligibility | `HV-EL-004` | Candidate/pending, `stud2`, no official result |
| Eligibility | `HV-EL-005` | Enrolment reconciliation for the `HV-TH-005` late ordinary attempt |
| Attempt | `HV-ATT-001` | `HV-TH-001`, `T1`, `HV-ORD`, `ENROLLED`, source `ORDINARY`, linked `HV-RE-001` |
| Attempt | `HV-ATT-002O` | `HV-TH-002`, `T2`, `HV-ORD`, `CANCELLED`, ordinary attempt before the additional call |
| Attempt | `HV-ATT-002A` | `HV-TH-002`, `T2`, `HV-ADD`, `ENROLLED`, source `ADDITIONAL`, linked `HV-RE-002` |
| Attempt | `HV-ATT-005` | `HV-TH-005`, `T1`, `HV-ORD`, `ENROLLED`, source `LATE_ORDINARY`, late reason required |
| Term outcome | `HV-TO-001` | `HV-TH-001`, `T1`, `PENDING` |
| Term outcome | `HV-TO-002` | `HV-TH-002`, `T2`, `PENDING` |
| Term outcome | `HV-TO-005` | `HV-TH-005`, `T1`, `PENDING` |
| Availability | `HV-AV-001` | `teacher4`, `T1`, reduced load `0.5`, active |
| Availability | `HV-AV-002` | `teacher2`, `HV-ADD`, leave, active; supervisor only |
| Availability | `HV-AV-003` | `teacher7`, `T1`, cancelled exclusion; history check |

`HV-TH-003` and `HV-TH-004` intentionally have no attempt. They exercise pending and negative eligibility reads without creating a pre-enrolment attempt.

#### L4 — Committees

| Record | Code | State and key facts |
|---|---|---|
| Committee run | `HV-CRUN-001` | `CALL`, `MAIN`, `COMPLETED`; one target; one committee; zero diagnostics |
| Committee | `HV-C-001` | Active for `HV-ATT-001`; `teacher3` president, `teacher4` first vocal, `teacher5` second vocal |
| Committee run | `HV-CRUN-002O` | `CALL`, `MAIN`, `COMPLETED` for the ordinary `HV-TH-002` attempt |
| Committee | `HV-C-002O` | Superseded ordinary committee for `HV-ATT-002O` |
| Committee run | `HV-CRUN-002A` | `CALL`, `MAIN`, `COMPLETED` for the additional call |
| Committee | `HV-C-002A` | Active for `HV-ATT-002A`; `reused_from_committee_id = HV-C-002O`; same three members |
| Issue | `HV-ISS-001` | Open, self-scoped to `teacher5` on `HV-C-001`; filed before `A+16` |
| Replacement | `HV-REP-001` | Pending single-member replacement of `teacher5`; candidate `teacher7`; reviewer queue |

The service projection counts the active committee obligations. `HV-C-002O` does not count after supersession.

#### L5 — Scheduling

| Record | Code | State and key facts |
|---|---|---|
| Scheduling run | `HV-SRUN-001` | `CALL`, `MAIN`, `HV-ORD`, `COMPLETED`; one target; one provisional appointment |
| Appointment | `HV-AP-001` | `HV-ATT-001`, `HV-C-001`, `HV-R1`, `A+30 09:00`; `PROVISIONAL`; not pinned |
| Scheduling run | `HV-SRUN-002` | `CALL`, `MAIN`, `HV-ADD`, `COMPLETED`; one target; one provisional appointment |
| Appointment | `HV-AP-002` | `HV-ATT-002A`, `HV-C-002A`, `HV-R2`, `A+75 09:00`; `PROVISIONAL`; not pinned |

The base L5 state creates provisional appointments only. Scenario commands perform confirmation, reschedule, cancellation, or stale-resource actions.

## 4. Scenario inventories

Every scenario below is implemented. Each applies the permanent L0–L2 base pack,
builds its own L3–L5 records through real services, and then performs the listed
actions. The result is the final state a human tester should see. The `HV-*`
identifiers are catalogue labels; the actual record IDs are printed by
`make fixture-status` under the manifest IDs.

### 4.1 `ordinary-single`

- **Levels:** L0–L5.
- **Anchor:** `A`.
- **Accounts in use:** `stud1`, `teacher1`, `teacher2`, `teacher3`, `teacher4`, `teacher5`, `clerk`, `clerkadmin`, `admin`.
- **Final records:**
  - `HV-TH-001` inscribed; `HV-ATT-001` `ENROLLED`.
  - `HV-C-001` active with `teacher3`/`teacher4`/`teacher5`.
  - `HV-SRUN-001` completed with zero diagnostics.
  - `HV-AP-001` `CONFIRMED` through bulk run confirmation, pinned, confirmed by `admin`.
  - One `defence-appointment-confirmed` outbox event set.
- **What to check:**
  - `stud1` sees a confirmed appointment in My defence and no provisional data.
  - `teacher3`, `teacher4`, and `teacher5` see the confirmed defence in their own schedule.
  - `teacher1` and `teacher2` see it as supervisors.
  - `clerk` sees the completed run and confirmed appointment; `clerkadmin` can reschedule it.

### 4.2 `clerk-review`

- **Levels:** L0–L5.
- **Anchor:** `A`.
- **Final records:**
  - `HV-AP-001` remains `PROVISIONAL`, not pinned.
  - The ordinary scheduling run is completed with zero diagnostics.
  - The appointment is hidden from student, teacher, and supervisor projections.
- **What to check:**
  - A plain clerk sees the provisional appointment in staff screens.
  - Individual confirmation and provisional move actions work for `clerk`.
  - Bulk confirmation is rejected for `clerk` and accepted for `clerkadmin`/`admin`.
  - Students, teachers, and supervisors do not see provisional appointments.
  - The `/scheduling` rail entry is present for clerks. The current missing
    entry is tracked by [bugs-006](../delivery/phase-2/bugs-006.md); until it is
    fixed, use the direct URL in manual testing.

### 4.3 `ddst-additional`

- **Levels:** L0–L5.
- **Anchor:** `A`; the additional enrolment is recorded on `A+16`.
- **Final records:**
  - One GINF thesis and one DDST thesis with base-degree snapshots.
  - DDST ordinary attempt `CANCELLED`; ordinary committee preserved as history.
  - DDST additional attempt `ENROLLED`; its committee reuses the ordinary committee.
  - GINF and DDST additional appointments `CONFIRMED`, pinned.
- **What to check:**
  - `stud4` sees the additional-call appointment; the cancelled ordinary attempt remains in history.
  - The DDST committee president and first vocal have base-degree links.
  - The additional committee records `reused_from_committee_id`.

### 4.4 `replacement-review`

- **Levels:** L0–L4; no scheduling.
- **Anchor:** `A`.
- **Final records:**
  - Committee active; no appointment.
  - `teacher3`'s issue is accepted and `REPLACEMENT_PENDING`.
  - A pre-scheduling single-member replacement is pending with diagnostics for clerk administration.
- **What to check:**
  - `teacher3` can file only about their own participation.
  - `vice` sees the issue in the issue queue and cannot execute the replacement.
  - `clerkadmin` sees the pending replacement in the replacement queue and can retry or reject it.
  - `teacher3` cannot manage replacements.

### 4.5 `infeasible`

- **Levels:** L0–L5.
- **Anchor:** `A`.
- **Final records:**
  - A first thesis is confirmed into the only usable slot and room.
  - A second thesis has an active committee but no appointment.
  - The second scheduling run is `INFEASIBLE` with diagnostics and a reconciliation task.
- **What to check:**
  - The clerk sees the diagnostics and task.
  - Student and teacher views show no appointment for the second thesis.
  - No partial plan exists.

### 4.6 `stale-resources`

- **Levels:** L0–L5.
- **Anchor:** `A`.
- **Final records:**
  - The provisional appointment is placed at `A+31 09:00` in a fixture room.
  - A blackout is added for that room and slot after placement.
  - The appointment remains `PROVISIONAL`; confirmation returns `409 APPOINTMENT_STALE`.
  - No confirmation notification is queued.
- **What to check:**
  - The clerk sees the stale-resource error.
  - The appointment is not silently moved or confirmed.
  - A new run or manual move is required.

### 4.7 `notification-matrix`

- **Levels:** L0–L5.
- **Anchor:** `A`.
- **Actions:**
  - Confirm the appointment; queue `defence-appointment-confirmed`.
  - Accept the issue and execute the fixed post-scheduling replacement; queue `defence-committee-replacement`.
  - Reschedule the replacement appointment; queue `defence-appointment-rescheduled`.
  - Cancel the rescheduled appointment with a reason; queue `defence-appointment-cancelled`.
- **Final records:**
  - Four appointment history rows: confirmed, replaced, rescheduled, cancelled.
  - Outbox rows for all four templates.
  - Audit actions for confirmation, replacement completion, reschedule, and cancellation.
- **What to check:**
  - No provisional edit sends email.
  - Reschedule and cancellation preserve history.
  - Recipient sets exclude the acting user where the service says so.

### 4.8 `coordinator-scope`

- **Levels:** L0–L4; no scheduling.
- **Anchor:** `A`.
- **Final records:**
  - Two theses, three attempts, three committees, no appointments.
  - `coord` is scoped to `GINF` only.
- **What to check:**
  - `coord` can read the `GINF` committee/run and thesis.
  - `coord` receives `403` for the `DDST` committee, run, and thesis.
  - `coord` cannot mutate scheduling or committee data.
  - The scoped read does not expose unrelated student or teacher records.

### 4.9 Time-dependent probes

`issue-window-open` and `issue-window-closed` are implemented. They reuse a
single committee and change only the ordinary call dates and cutoff, so the
resulting `issue_window_open` state differs without moving any runtime clock.

| Probe | Anchor | Defence starts | `K` | Cutoff | Expected |
|---|---|---|---:|---|---|
| `issue-window-open` | `A` | `A+21` | 2 | `A+7 00:00` | Issue filing accepted; form enabled |
| `issue-window-closed` | `A` | `A+13` | 2 | `A-1 00:00` | Filing returns `409 COMMITTEE_ISSUE_CUTOFF_PASSED`; form disabled |

## 4.10 Implemented extensions

The following scenarios were originally listed as optional extensions and are
now implemented. Each remains independently runnable on a fresh HV stack.

| Scenario | Adds / final state | What to check |
|---|---|---|
| `late-enrolment` | A confirmed firm ordinary thesis plus a late ordinary thesis on `A+10`, its own committee, and a confirmed appointment; the firm appointment never moves. | Late reason and source are visible; the single-attempt run keeps the firm appointment fixed. |
| `availability-exclusion` | Teacher 4 reduced load `0.5`, teacher 2 call-scoped leave on `HV-ADD`, teacher 7 cancelled exclusion; committee and replacement revalidation. | The teacher self-view shows the private note; other teachers cannot read it; the pending replacement is visible to `clerkadmin`. |
| `post-scheduling-replacement` | A confirmed appointment, an accepted issue, a completed fixed replacement, a new active committee, and a confirmed successor at the same slot. | The old committee and appointment remain as history; the issue is resolved; replacement staff receive the notification. |
| `registrar-imports` | Six CSV batches covering eligibility, enrolment, invalid rows, duplicates, and student/teacher onboarding. | Invalid rows are visible, duplicate uploads are idempotent, and both onboarded people exist. |
| `eligibility-review` | Positive, pending, negative, and enrolment-reconciliation decisions; a past term inscription deadline. | The positive student receives an eligibility email, the negative student does not, and the pending student sees `CONTACT_REGISTRAR`. |
| `object-access` | Two provisional appointments plus the access matrix. | An unrelated teacher, student, and coordinator are denied; provisional data and run diagnostics stay staff-only. |
| `room-concurrency` | Two confirmed appointments in one capacity-2 room and slot; a third run is rejected as infeasible. | The room shows two occupants and the third thesis has no appointment. |
| `committee-diagnostics` | A committee run with blocking availability rules and a reconciliation task. | The run is `PARTIAL`, the diagnostics name the blocking rules, and the task appears in the clerk queue. |
| `audit-outbox-review` | The notification-matrix history plus the audit trail. | Confirmation, replacement, reschedule, and cancellation actions are all inspectable with their recipients. |

## 4.11 Coverage and remaining gaps

The current scenario set covers the Phase 2 happy paths and the important
manual-review states. It is deliberately bounded by the Phase 2 contract.

| Phase 2 feature | Scenario | Status |
|---|---|---|
| L0 identities and role login | All implemented scenarios | Implemented |
| L1 academic reference and calls | All implemented scenarios | Implemented |
| L2 rooms, slots, blackouts, parameters | All implemented scenarios | Implemented |
| Room capacity `2` with two simultaneous appointments | `room-concurrency` | Implemented |
| Positive eligibility | `ordinary-single`, `eligibility-review` | Implemented |
| Positive eligibility in the DDST/additional flow | `ddst-additional` | Implemented |
| Negative, pending, and reconciliation eligibility | `eligibility-review` | Implemented |
| Ordinary enrolment and attempt | `ordinary-single` | Implemented |
| Late ordinary enrolment and incremental runs | `late-enrolment` | Implemented |
| Additional-call enrolment | `ddst-additional` | Implemented |
| Availability exclusions and self-view | `availability-exclusion` | Implemented |
| Valid committee run | `ordinary-single`, `ddst-additional` | Implemented |
| Committee diagnostics | `committee-diagnostics` | Implemented |
| Issue cutoff before/after | `issue-window-open`, `issue-window-closed` | Implemented |
| Pre-scheduling replacement | `replacement-review` | Implemented — issue accepted; replacement pending with diagnostics |
| Post-scheduling fixed replacement | `post-scheduling-replacement`, `notification-matrix` | Implemented — completed on execution |
| Provisional appointment and move | `clerk-review` | Implemented |
| Individual confirmation | `clerk-review` | Implemented |
| Bulk confirmation | `ordinary-single` | Implemented |
| Confirmed reschedule and cancellation | `notification-matrix` | Implemented |
| Scheduling infeasibility and diagnostics | `infeasible` | Implemented |
| Stale resource revalidation | `stale-resources` | Implemented |
| CSV eligibility, enrolment, and onboarding | `registrar-imports` | Implemented |
| Registrar task/items and row outcomes | `registrar-imports`, `committee-diagnostics`, `infeasible` | Implemented |
| Notification recipients and history | `notification-matrix` | Implemented |
| Audit and outbox inspection | `audit-outbox-review` | Implemented |
| Coordinator degree scope | `coordinator-scope` | Implemented |
| Student-safe confirmed projections | `ordinary-single` | Implemented |
| Provisional-hidden projections | `clerk-review`, `object-access` | Implemented |
| Additional-call calendar visibility | `ddst-additional` | Implemented |
| Past-deadline and later-term guidance | `eligibility-review` | Implemented |
| Teacher availability self-view | `availability-exclusion` | Implemented |
| Unrelated teacher/student/coordinator object access | `object-access` | Implemented |


Remaining gaps are outside the Phase 3 fixture boundary: defence acts,
attendance, committee evaluation/results, honours, public results, and
evaluation-time simulation. They require later-phase work or the separate
[pending evaluation-time proposal](../delivery/pending/amend-evaluation-time-and-simulation.md).
Phase 3 does not add standalone upload/deadline benchmarks or production fixture
controls.


### 4.12 Phase 3 submission, review, approval, and expiry scenarios


Each scenario applies the L0–L2 base pack, builds its thesis/enrolment/committee
records through real services, and drives upload, review, approval, or expiry
through the Phase 3 services. Run them with the same command, for example
`make human-verify-fixtures FIXTURE_SCENARIO=submission-review`.

| Scenario | Accounts and manifest IDs | Final state | What to check (UI/API) |
|---|---|---|---|
| `submission-review` | GINF `stud1`, advisor `teacher1`, checker `admin`; IDs: `thesis`, `attempt`, `submission`, `version`, `active_version`, `manuscript_file`, `auxiliary_file`, `superseded_version`, `private_notice` | `UNDER_REVIEW` attempt; `OPEN` submission; superseded v1 manuscript and active v2 with manuscript + auxiliary ZIP (distinct checksums); affirmative `PLAGIARISM` check by `teacher1`; `FORMAT` missing; `DRAFT` advisor evaluation; draft private notice; no grants or dossier. | Student sees version history, replacement, and own downloads for v1/v2; approver queue contains the item; review screen edits checks, rubric draft, and notice; no dossier is available; `vice` opens Overview → Theses, searches for `[HV submission-review] Single-degree thesis`, sees the exceptional-approval row action, and opens the exceptional page (which records the exceptional review view); <mark class="revision">the exceptional page pairs the deadline with **Under review** and shows original approver **Owner Teacher** by display name; a missing internal approver shows **Not recorded / No consta** instead of an identifier;</mark> `fixture-verify` is green. |
| `submission-approved` | GINF `stud1`, advisor `teacher1`, committee `teacher3`/`teacher4`/`teacher5`; same submission/file IDs plus `private_notice` | Active committee with confirmed appointment; active version with manuscript + auxiliary; both checks; completed/frozen advisor evaluation and frozen private notice; normal approval by `teacher1`; attempt `APPROVED_FOR_DEFENCE`, submission `LOCKED`, version frozen; three active grants for the current committee; approval and dossier notifications queued. | Approver review is read-only/frozen; lock rejects replacement; current committee reads and downloads the dossier with private notice and appointment but never checks or advisor evaluation; access-log and grant history are populated; `vice` sees no exceptional-approval row action in Overview → Theses; `fixture-verify` is green. |
| `submission-expired` | GINF `stud1`, advisor `teacher1`, committee accounts; IDs: `thesis`, `attempt`, `submission`, `version`, `active_version`, `manuscript_file` | Committee with confirmed appointment; uploaded unapproved active v1 manuscript; expiry at the `HV-ORD` deadline through the injectable seam; attempt `EXPIRED`; appointment `CANCELLED` with `SUBMISSION_DEADLINE_EXPIRED`; ordinary `additional_call_eligible_at = deadline`; consolidated expiry notification queued; no dossier grants. | Student sees expired state and additional-call eligibility; appointment history shows the cancellation; approver sees no active queue item; dossier returns `SUBMISSION_DOSSIER_NOT_AVAILABLE`; `vice` also gets the exceptional-approval row action on the Closed thesis in Overview → Theses; <mark class="revision">the exceptional page pairs the deadline with **Expired** and shows original approver **Owner Teacher** by display name;</mark> `fixture-verify` is green. |
| `submission-ddst-additional` | DDST `stud4`, advisor `teacher1`, committee accounts; IDs: `thesis`, `attempt` (additional), `additional_attempt`, `submission`, `version`, `active_version`, `manuscript_file`, `private_notice` | Ordinary attempt cancelled/replaced; `HV-ADD` additional attempt `APPROVED_FOR_DEFENCE` with a committee reused from the ordinary committee; active version with manuscript; checks, frozen evaluation/notice, and normal approval before the `HV-ADD` deadline; three active grants for the reused committee; dossier available. | DDST primary degree snapshot and additional-call history are visible; reused committee records its predecessor; current committee reads/downloads the dossier and private notice; `fixture-verify` is green. |

`submission-review` and `submission-approved` include one auxiliary ZIP; the
expired and DDST-additional scenarios include the manuscript only. The
scenarios are deterministic and idempotent at the same anchor: re-applying a
verified scenario returns identical manifest IDs and creates no duplicate rows
or outbox events. Reset remains `make human-verify-reset`.

In every Phase 3 scenario, the student/co-advisor submission panel, approver
review, exceptional approval, dossier, and access-log surfaces show the
automatic human-readable display filename (for `submission-review`, for example
`student-one_hv-submission-review-single-degree-thesis_hv-ord_v1.pdf` for the
superseded manuscript and `student-one_hv-submission-review-single-degree-thesis_hv-ord_v2.pdf`
and `.zip` for the active files); the original synthetic filename remains stored
as provenance and is not shown as the primary title.


## 5. Counts summary

Counts are for one scenario applied to a fresh HV stack, on top of the
permanent L0–L2 base pack. Scenarios are not intended to be stacked on one
database.

| Scenario | Theses | Attempts | Committees | Appointments | Key state |
|---|---:|---:|---:|---:|---|
| `ordinary-single` | 1 | 1 | 1 | 1 | confirmed |
| `clerk-review` | 1 | 1 | 1 | 1 | provisional |
| `ddst-additional` | 2 | 3 | 3 | 2 | one confirmed additional appointment |
| `replacement-review` | 1 | 1 | 1 | 0 | issue accepted; replacement pending with diagnostics |
| `infeasible` | 2 | 2 | 2 | 1 | firm first thesis; second run infeasible |
| `stale-resources` | 1 | 1 | 1 | 1 | provisional and stale |
| `notification-matrix` | 1 | 1 | 2 | 4 history rows | confirmed → replaced → rescheduled → cancelled |
| `coordinator-scope` | 2 | 3 | 3 | 0 | degree-scoped reads |
| `late-enrolment` | 2 | 2 | 2 | 2 | firm and late appointments confirmed |
| `availability-exclusion` | 1 | 1 | 1 | 0 | three availability exclusions |
| `post-scheduling-replacement` | 1 | 1 | 2 | 2 | old superseded; new confirmed |
| `registrar-imports` | 1 | 1 | 0 | 0 | 6 CSV batches; 2 onboarded accounts |
| `eligibility-review` | 4 | 2 | 0 | 0 | positive, pending, negative, reconciliation |
| `object-access` | 2 | 2 | 2 | 2 | two provisional appointments |
| `room-concurrency` | 3 | 3 | 3 | 2 | two in one capacity-2 slot; third rejected |
| `committee-diagnostics` | 1 | 1 | 0 | 0 | partial run and reconciliation task |
| `audit-outbox-review` | 1 | 1 | 2 | 4 history rows | notification-matrix plus audit trail |
| `issue-window-open` | 1 | 1 | 1 | 0 | open window; issue filed |
| `issue-window-closed` | 1 | 1 | 1 | 0 | closed window; no issue |
| `submission-review` | 1 | 1 | 0 | 0 | under review; v2 active with manuscript + auxiliary; v1 superseded; no dossier |
| `submission-approved` | 1 | 1 | 1 | 1 confirmed | approved/locked; frozen review; 3 active grants; dossier available |
| `submission-expired` | 1 | 1 | 1 | 1 cancelled | expired at deadline; additional-call eligible; no dossier |
| `submission-ddst-additional` | 1 | 2 | 2 | 0 | DDST additional attempt approved/locked; reused committee; dossier available |

The permanent L0–L2 base pack always contains 17 accounts, 18 persons including
the external advisor, 1 academic year, 3 terms, 3 degrees, 3 areas, 2 calls,
3 rooms, 2 slot patterns, 21 generated slots, and 1 blackout. `room-concurrency`
adds five scenario-local teachers, and `registrar-imports` adds two onboarded
accounts, so those scenarios have more accounts than the base pack.

## 6. Deliberately absent


The Phase 3 fixture stops at the approved-dossier boundary. It does not create:

- defence acts, attendance, incidence minutes, Phase 4 committee evaluation or final results, `NP`, honors, or grade transfer;
- public-directory records or retention exports;
- provisional appointment visibility for students, teachers, or supervisors;
- internal diagnostics in student projections;
- a runtime evaluation clock, `--at` flag, production fixture route, or large multi-GB file-size stress dataset.

A human test that needs those states must use the corresponding later-phase fixture when it exists.


## 7. Inspection and reset

Phase 1 and Phase 2 use different commands:

```bash
# Phase 1 fixture only
make human-verify-up

# Phase 2 P2.9 overlay
make human-verify-fixtures FIXTURE_SCENARIO=ordinary-single

make human-verify-accounts
```

`make human-verify-up` does not load P2.9 data or accept a Phase 2 scenario
name. The overlay is applied separately.

For a local development database with a bootstrapped superuser:

```bash
make fixture FIXTURE_LEVEL=2
make fixture-status
make fixture-verify
```

`fixture-status` also prints the manifest scenario and the record IDs for the
created scenario. All 23 scenarios in §4 are
available; run `python -m backend.cli.fixtures apply --help` to list their exact
names. `fixture-verify` checks the new Phase 3 scenario
states, stored file metadata/checksums, grants, notifications, and dossier
availability; re-running a verified scenario is a no-op.

- Application: `http://localhost:8081`
- Mailpit: `http://localhost:8026`
- Shared password: `test-0000-ppp`

`make human-verify-reset` is the clean-start operation. It removes only the `tfemngr-hv` project volumes and recreates the stack.

## 8. Maintenance rule

This catalogue is the human-facing fixture contract. When a level, scenario, account, code, state, or expected count changes:

1. Update this catalogue.
2. Update the fixture `status`/`verify` expectations.
3. Update the amendment if the change affects the level or scenario contract.
4. Run the fixture acceptance test on a migrated database.
