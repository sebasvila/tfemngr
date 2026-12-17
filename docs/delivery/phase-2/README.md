<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 183 | 2026-12-17 | Recorded owner acceptance of Phase 2 and P2.9; updated the phase status, acceptance/handoff record statuses, and next step. | — |
| 182 | 2026-12-17 | Closed P2.8 and Phase 2 technical acceptance: added single-degree and DDST scheduling E2E paths and populated-0020 migration coverage; refreshed architecture and authorization/API/database guides; closed bugs-009 observations 1/4/5; recorded acceptance and Phase 3 handoff; marked P2.8 complete. | — |
| 181 | 2026-12-17 | Made the human role walk informal and optional rather than a formal step or Phase 2 acceptance prerequisite. | — |
| 180 | 2026-12-17 | Filed bugs-009 observation 5: the vice-dean rail Confidentiality link lacks the pending-item counter; no fix ordered. | — |
| 179 | 2026-12-17 | Recorded the volume-baseline read-model query and scaling findings in bugs-009; closed bugs-008 observation 6 for its implemented scope and moved the human role walk to a Phase 2 acceptance prerequisite. | — |
| 178 | 2026-12-17 | Implemented bugs-008 observation 6 volume fixture increment via plan-amend-007: accepted volume/exception/scope decisions and narrow bulk-insert exception; added deterministic realistic-volume profile, isolated `tfemngr-volume` stack and Make targets, 85 verification checks, diagnostic API/UI baseline harness and baseline record, operations guide, and tests; `make check` and visual suite green. Human role walk still pending owner order. | — |
| 177 | 2026-12-17 | Implemented bugs-008 observation 6 UI truncation remediation: server-side overview/topic/request filters, pagination for operational lists, load-more for oversight/grouped lists, API-derived home counts, and component/backend test coverage; `make check` and visual suite green. Volume fixture/human performance test still pending owner order. | — |
| 176 | 2026-12-17 | Annotated bugs-008 observation 6 with UI truncation remediation options: recommended server-side filters plus server-side pagination/load-more, per-surface guidance, alternatives rejected or deferred, and implementation guardrails; implementation remains pending owner order. | — |
| 175 | 2026-12-16 | Reassessed bugs-008 observation 6: documented current fixture/load/UI volume limits, corrected the proposed volume inventory, and proposed fixture, isolated-stack, baseline, and human-walk increments; implementation pending owner order. | — |
| 174 | 2026-12-16 | Implemented and verified bugs-008 observation 8: server-side room-blackout scopes (`SLOTS`/`DAY`/`CALL`), bulk day/all-dates blocking with skip/report counts, compact slot-pattern row, merged replacement warning, UI/API/tests/visual coverage, `make check`, and visual suite green. | — |
| 173 | 2026-12-16 | Implemented and verified bugs-008 observation 5: reduced student academic state to a clerk-controlled topic-request access gate; migration `0039`; staff endpoints/UI, audit history, retired gates, tests, `make check`, and visual suite green. | — |
| 172 | 2026-12-16 | Implemented bugs-008 observation 3 API enforcement: added `COMMITTEE_MANAGE_READ` and `SCHEDULING_MANAGE_READ`, restricted operative committee and scheduling management APIs to clerks and superusers, and updated the authorization guide and tests. | — |
| 171 | 2026-12-16 | Implemented bugs-008 observation 13: applied **Vicedegà**, **tribunal**, **Autoritzat per a defensa**, **Committee participation**, and **Pendent d'avaluar**; updated UI copy, teacher manual, guides, and tests; removed resolved terminology deviations. | — |
| 170 | 2026-12-16 | Fixed date-sensitive backend tests to be clock-independent: injected `ThesisService._today()` in scheduling tests, fixed eligibility/enrolment setup timestamps, and pinned fixture scenario committee clocks; `make check` green. | — |
| 169 | 2026-12-16 | Implemented bugs-008 observation 9: the Terms table shows academic year, the Defence calls table shows one combined Term · Academic year column, and localized missing-parent fallbacks are added with component and visual coverage. | — |
| 168 | 2026-11-30 | Verified bugs-008 observation 16 corrections via `make check` and CI `46524647908`; correction windows, uninscription, migration `0038`, API/UI, and tests green. Q-013 remains deferred. | `76cc09a` |
| 167 | 2026-11-30 | Implemented bugs-008 observation 16 corrections: administrator-only eligibility and inscription correction permissions, correction windows, audited uninscription with a new inscription task, migration `0038`, API/UI, and tests. Q-013 lifecycle remains deferred. | — |
| 166 | 2026-11-30 | Verified bugs-008 observation 16 core via `make check` and CI `46515576085`; migration `0037`, `eligibility-v2`, standing eligibility, candidate pool, normal gate, and privileged manual grant green. Uninscription and Q-013 remain open. | `0112b8c` |
| 165 | 2026-11-30 | Implemented bugs-008 observation 16 core: standing eligibility, migration `0037`, `eligibility-v2`, candidate pool, normal enrolment gate, and privileged manual eligibility grant. Uninscription correction and Q-013 lifecycle remain open. | — |
| 164 | 2026-11-30 | Extended Q-013: enrolment removal/replacement is a Phase 3 lifecycle correction under the `TermEnrolment` aggregate, not part of the inscription/eligibility correction policy. No implementation yet. | — |
| 163 | 2026-11-30 | Decided Q-013: Phase 3 adopts a `TermEnrolment` aggregate and reassesses the meaning of `ThesisAttempt`, `ThesisTermOutcome`, eligibility consumption, reads, corrections, and tests. No implementation yet. | — |
| 162 | 2026-11-30 | Filed Q-013: Phase 3 owns attempt closure/expiry, result transitions, and global one-active-term-enrolment enforcement; Phase 2 records the policy only. | — |
| 161 | 2026-11-30 | Settled bugs-008 observation 16 eligibility and attempt lifecycle: no eligibility `term_id` even as audit context, no extra correction roles, and attempt closure at result consolidation with pass -> completed and fail/NP -> closed. No implementation yet. | — |
| 160 | 2026-11-30 | Clarified the bugs-008 observation 16 candidate unit: the candidate is the thesis, which already identifies its single student. No implementation yet. | — |
| 159 | 2026-11-30 | Clarified the bugs-008 observation 16 candidate pool: the unit is a student+thesis pair; a positive standing decision removes it, every other pair remains, and the pool is expected to drain as candidates become eligible. No implementation yet. | — |
| 158 | 2026-11-30 | Agreed the bugs-008 observation 16 candidate pool: a standing worklist of inscribed theses without a current standing eligibility decision; term context is only an operational filter. No implementation yet. | — |
| 157 | 2026-11-30 | Ordered the bugs-008 observation 16 invariant: enforce at most one active term enrolment per student across all terms; no implementation yet. | — |
| 156 | 2026-11-30 | Filed bugs-008 observation 16: registrar eligibility and term-enrolment rules; standing eligibility direction agreed, correction surface open, no fix ordered. | — |
| 155 | 2026-11-29 | Fixed the `/theses/{id}` crash in the Registrar actions history: full eligibility datetimes now use the datetime formatter; added a regression test. | `493ce60` |
| 154 | 2026-11-29 | Implemented bugs-008 observation 4: migration `0036`, shared eligibility/enrolment commands, one Registrar actions UI resource, singular corrections, optional candidate CSV prefills, bulk inscription over existing tasks, transport-only academic imports, permissions, and tests. | `b68f918` |
| 153 | 2026-11-29 | Clarified bugs-008 observation 4: an action point is one UI resource for reporting an individual C or correcting a previous one; corrections append and preserve history while using distinct domain commands; updated the circuit artifact. | — |
| 152 | 2026-11-29 | Refined bugs-008 observation 4: corrections use the same individual action point as first consignation, with distinct domain commands, and candidate CSV downloads are optional rather than import prerequisites; updated the circuit artifact. | — |
| 151 | 2026-11-29 | Added the registrar action circuits design artifact for bugs-008 observation 4: individual and bulk lanes for inscription, eligibility, enrolment, corrections, and onboarding; no production change. | — |
| 150 | 2026-11-29 | Clarified bugs-008 observation 4 candidate exports and corrections: eligibility and expected-enrolment worklists can download a prefilled C import CSV, while corrections are singular-only and rejected by bulk validation; no fix ordered. | — |
| 149 | 2026-11-29 | Clarified bugs-008 observation 4 task generation and scale model: one task per external work item, bulk inscription completes existing tasks, eligibility should use a persisted term candidate run, and enrolment should use a derived candidate list; no fix ordered. | — |
| 148 | 2026-11-29 | Reassessed bugs-008 observation 4 against the candidate → external action → consignation pattern: bulk and singular are transports for consignation, and onboarding is excluded as a simpler provisioning flow; no fix ordered. | — |
| 147 | 2026-11-29 | Removed `/committees` and `/scheduling` from vice-dean and degree-coordinator routes/navigation; clerks and superusers retain them. Updated bugs-008 observation 3; API-level enforcement remains open. | — |
| 146 | 2026-11-29 | Implemented bugs-008 observation 3: committee and defence overview API and page, filtered counts, history drawer, mobile cards, degree-scoped coordinator access, and the thesis back link; operative console access remains open. | — |
| 145 | 2026-11-29 | Recorded the owner design decisions for bugs-008 observation 3, including degree-scoped coordinator access to the proposed committee and defence overview; no production change. | — |
| 144 | 2026-11-29 | Drafted the committee and defence oversight proposal for bugs-008 observation 3; discussion artifact, no production change. | — |
| 143 | 2026-11-29 | Implemented bugs-008 observation 15: overview theses show call and term, the call/term/year filter is available, narrow screens show the call/term under the title, and the overview filter widths are compact. | — |
| 142 | 2026-11-29 | Corrected bugs-008 observation 14: the confidentiality filter includes Not confidential, and the Catalan all-options are shortened to Totes and Tots els estats. | — |
| 141 | 2026-11-29 | Implemented bugs-008 observation 14: the overview Theses tab shows visible-state values, adds a status filter, and uses compact degree and confidentiality filters. | — |
| 140 | 2026-11-28 | Applied the approved continuous-fork thesis process diagram to the student workspace: continuous desktop stem with a second-row additional branch, two-column phone fork, panel-level additional-call chip, no in-diagram call labels, and numeric diagram dates; updated the frontend style guide and bugs-008 observation 2. | — |
| 139 | 2026-11-28 | Recorded the continuous-fork thesis process diagram as a design-review follow-up to bugs-008 observation 2; production remains lane-based; no code change. | — |
| 138 | 2026-11-28 | Implemented bugs-008 observation 2: thesis attempt/appointment history, per-call stamps, overview and My theses call labels, common-stem two-call process diagram, and per-call known dates; documented the UI rules in the frontend style guide; the Phase 3 eligibility field still gates the additional branch. | — |
| 137 | 2026-11-28 | Added the Phase 3 calendar hand-off (Q-012) and workflow boundary note: additional-call visibility must use `additional_call_eligible_at`, not the time-only submission-deadline check. | — |
| 136 | 2026-11-28 | Recorded the Phase 2/Phase 3 boundary for bugs-008 observation 2: no temporary eligibility hook; the additional-call branch waits for the Phase 3 worker to populate `additional_call_eligible_at`. | — |
| 135 | 2026-11-28 | Added the accepted call-specific labels to the terminology register and clarified the Phase 2/Phase 3 eligibility signal for bugs-008 observation 2; no fix ordered. | — |
| 134 | 2026-11-28 | Recorded bugs-008 observation 2 owner decisions: current-call column/subline, per-call stamps with current-only committee, cancelled/not-approved states, additional dates on eligibility, explicit approval stage and additional branch at eligibility, role-specific reason detail, and shorter labels. | — |
| 133 | 2026-11-28 | Clarified bugs-008 observation 2: the additional-call process branch follows the ordinary manuscript not being approved for defence by the deadline, not the submission deadline alone. | — |
| 132 | 2026-11-28 | Assessed the owner's design hints for bugs-008 observation 2: multi-attempt stamps, overview call column, My theses call subline, per-call known dates, current-only facts, and failed/two-call process diagram; no fix ordered. | — |
| 131 | 2026-11-28 | Reassessed bugs-008 observation 2: current-state-only thesis detail recommended; the current enrolment source is not rendered, while the cancelled ordinary attempt remains available through the attempts endpoint; no fix ordered. | — |
| 130 | 2026-11-28 | Filed bugs-008 observation 13: six terminology deviations from the central register covering vice-dean, committee, approved-for-defence, committee participation, unrecorded evaluation, and profile filter labels; no fix ordered. | — |
| 129 | 2026-11-28 | Implemented bugs-008 observation 7 items 1–4 and 5b: àmbit, període acadèmic, participació en tribunals, període, and tongada across the Catalan catalogs and teacher manual; retained incidència. | — |
| 128 | 2026-11-28 | Reassessed bugs-008 observation 7: the requested Catalan terms are not applied; only partial `àmbit` adoption exists. Incidència, servei al tribunal, terme/semestre, finestra, and execució remain; no fix ordered. | — |
| 127 | 2026-11-28 | Implemented bugs-008 observation 1: stopped recording double-degree base snapshots, added migration `0035`, made thesis/overview/Registrar reads primary-only, and resolved committee base-degree matching from reference data. | — |
| 126 | 2026-11-28 | Updated bugs-008 observation 1: a double-degree thesis should not record base-degree snapshot rows; resolve base degrees from reference data for credits and teacher matching. Recorded the data migration and UI implications; no fix ordered. | — |
| 125 | 2026-11-28 | Updated bugs-008 observation 1 with the owner domain rule: a double degree is the student's single degree; base degrees are internal for credits and teacher/committee matching only. Added `/my-theses` and home task metadata to the affected UI audit; no fix ordered. | — |
| 124 | 2026-11-28 | Completed the consumer audit for bugs-008 observation 1: double-degree base degrees also appear in the student home summary/task metadata and the Registrar task detail/list; no fix ordered. | — |
| 123 | 2026-11-28 | Implemented bugs-008 observation 12: past defence slots are filtered from candidate targets, direct move/reschedule and confirmation are rejected, and scheduling snapshots exclude past slots. | — |
| 122 | 2026-11-28 | Implemented bugs-008 observation 11: title counters now sit beside their titles through `TitleWithCount`, rail counters follow their labels, Outbox uses a title count, and the visual suite guards the pattern. | — |
| 121 | 2026-11-28 | Implemented bugs-008 observation 10: CSS-only free-font stacks with Noto/Source Serif fallbacks, `var(--mono)` consolidation, and the font-stack/ela-geminada record; no bundled fonts. | — |
| 120 | 2026-11-28 | Filed bugs-008 observation 9: `/admin/reference` Terms and Defence calls tables omit their academic-year/term context; no fix ordered. | — |
| 119 | 2026-11-28 | Filed bugs-008 observation 8: `/admin/slots` needs bulk room blocking for a day/all active dates, compact slot-pattern fields, and the replacement warning merged into the panel subtitle; no fix ordered. | — |
| 118 | 2026-11-27 | Updated bugs-008 observation 7: applied `impediment` to all committee-issue UI, with `Impediments de tribunals` as the vice-dean queue title; no UI copy changed. | — |
| 117 | 2026-11-27 | Updated bugs-008 observation 7: fixed the committee-member term as `impediment`, scoped only to `/my-defence` committee participation; the vice-dean issue queue remains `incidència`; no UI copy changed. | — |
| 116 | 2026-11-27 | Filed bugs-008 observation 7: Catalan UI terminology changes — `àmbit/àmbits`, `període acadèmic`, `participació en tribunals`, `període` for time windows, a pending replacement for `incidència`, and `tongada` for committee/scheduling runs; no fix ordered. | — |
| 115 | 2026-11-26 | Updated bugs-008 observation 6 to require realistic-looking synthetic data — plausible names, degrees, titles, abstracts, and organisations — for human volume tests, keeping synthetic markers out of user-visible fields; implementation still pending owner order. | — |
| 114 | 2026-11-26 | Filed bugs-008 observation 6: a realistic-volume fixture and human performance test is feasible but not provided by the current fixture tool; proposed an isolated volume stack with 320 annual / 224 peak records, UI pressure points, and a phased test plan; implementation pending owner order. | — |
| 113 | 2026-11-26 | Filed bugs-008 observation 5: the academic-state panel is a manual capability gate with no transition/expiry model; documented its gated actions, in-flight-work behaviour, enrolment and official-eligibility boundaries, and UI gaps; policy decision pending, no fix ordered. | — |
| 112 | 2026-11-26 | Filed bugs-008 observation 4: registrar actions are asymmetric — inscription is singular-only while eligibility and enrolment are bulk-only; confirmed requirement for matching bulk and singular clerk paths, including bulk inscription; scope and priority pending, no fix ordered. | — |
| 111 | 2026-11-26 | Filed bugs-008 observation 3: vice-dean access to `/committees` and `/scheduling` is proposed as unnecessary because `/overview` reaches committee and schedule facts; policy confirmation pending, no fix ordered. | — |
| 110 | 2026-11-26 | Filed bugs-008 observation 2: the cancelled ordinary attempt before the additional-call enrolment is not shown on `/theses/{id}`; the data remains available through the attempts endpoint and audit; product decision pending, no fix ordered. | — |
| 109 | 2026-11-26 | Filed bugs-008 observation 1: a double-degree thesis shows its base degrees under the user-facing **Degrees** field; assessment recorded, no fix ordered. | — |
| 108 | 2026-11-26 | Opened bugs-008 as the collection file for new Phase 2 bugs and improvements after bugs-007; no observations or fixes yet. | — |
| 107 | 2026-11-24 | Implemented plan-amend-006: issue accept/dismiss, automatic and durable replacement execution, clerk retry/reject, exceptional replacements, migration `0034`, permissions, notifications, CLI fixtures, split issue/clerk queues, teacher status display, and verification. | — |
| 106 | 2026-11-23 | Recorded accepted plan-amend-006: vice-dean issue acceptance executes a single-member replacement, durable `REPLACEMENT_PENDING`, issue-decision/replacement permission split, clerk-administrator replacement ownership, vice-issue/clerk-replacement UI split, queue actions, status and field renames, and revised notifications; no implementation. | — |
| 105 | 2026-11-23 | Kicked off bugs-007 observation 6: unresolved-issue counter, rail wording, issue actions, and replacement dependencies recorded; decisions pending, no implementation. | — |
| 104 | 2026-11-23 | Uniformized the scheduling run-detail facts with the shared thesis-facts grid used by the academic facts panel. | — |
| 103 | 2026-11-23 | Implemented bugs-007 observations 5 and 10: closeable run detail with focus return; review-gated **Confirm plan** with provisional-only confirmation, updated states, and detail polling. Verified by `make check` and `make visual`. | — |
| 102 | 2026-11-23 | Filed bugs-007 observation 10: the scheduling-run **Open** action silently gates **Confirm plan**; UX decision required, no fix applied. | — |
| 101 | 2026-11-23 | Annotated bugs-007 observation 4 as resolved by observation 3's accepted Committee service design; no separate implementation. | — |
| 100 | 2026-11-23 | Removed the duplicate active-membership count from the `/my-defence` panel title; the rail counter remains the only count. | — |
| 99 | 2026-11-23 | Accepted and implemented bugs-007 observation 9: one visible state across the list and detail, progress groups with Committee and Defence columns, row thesis access, and the defended-retention setting. Verified by `make check` and `make visual`. | — |
| 98 | 2026-11-23 | Fixed committee-member thesis access from Committee service: `/theses/{id}` now allows active committee members while unrelated teachers remain denied; the thesis back link returns to Committee service. | — |
| 97 | 2026-11-23 | Accepted and implemented bugs-007 observation 3: committee-service rail entry and counter, active-membership table with thesis access and issue actions, and approved availability exclusions panel. Verified by `make check` and `make visual`. | — |
| 96 | 2026-11-23 | Extended bugs-007 observation 3 and the `/my-defence` draft with an approved availability exclusions panel after the committee service table; not agreed. | — |
| 95 | 2026-11-23 | Split bugs-007 observation 3 into `/my-defence` committee service (observation 3) and `/theses-in-progress` state and access (observation 9); renamed observation 3; not agreed. | — |
| 94 | 2026-11-23 | Updated the `/theses-in-progress` draft with row-level thesis access; added the `/my-defence` Committee service draft with thesis access and condensed issue actions and deadlines. Not agreed. | — |
| 93 | 2026-11-22 | Added the draft `/theses-in-progress` state proposal and referenced it from bugs-007 observation 3; not agreed. | — |
| 92 | 2026-11-22 | Recorded the bugs-007 observation 3 refocused assessment and draft design; not agreed; owner review pending. | — |
| 91 | 2026-11-22 | Reclassified the thesis process workflow style contract from P2.10/plan-amend-005 to detail-register Q-011; removed the future package and plan amendment. No implementation. | — |
| 90 | 2026-11-22 | Filed P2.10 as a future Phase 2 task for the thesis process workflow style contract; no implementation. | — |
| 89 | 2026-11-22 | Corrected bugs-007 observation 2 loose ends: submission is the current step while enrolled, confirmed defence is scheduled, the next action follows review and defence status, and the defence stamp is named Defence appointment. | `9bf196b` |
| 88 | 2026-11-22 | Verified bugs-007 observation 2: `make check`, desktop and mobile visual checks, real HV-stack read model, and CI `45026210704`; backend, frontend, PostgreSQL, and containers green. | — |
| 87 | 2026-11-22 | Implemented bugs-007 observation 2: thesis read model committee/defence data, calendar-backed student workspace, retained abstract, student `/my-defence` removal, tests, and visual checks. | `19c9b6d` |
| 86 | 2026-11-22 | Approved the My Thesis committee/defence design artifact and associated it with bugs-007 observation 2; implementation not started. | — |
| 85 | 2026-11-22 | Defined bugs-007 observation 2: student defence/calendar information moves into the thesis workspace and `/my-defence` is removed for students; implementation not started. | — |
| 84 | 2026-11-22 | Moved the local test feedback proposal out of Phase 2 into the standalone technical improvements register; no phase scope or implementation. | — |
| 83 | 2026-11-22 | Promoted the local test feedback proposal from pending to Phase 2 as plan-amend-004 for discussion; no package integration or implementation. | — |
| 82 | 2026-11-22 | Filed bugs-007 observation 8: committee runs and committees have no management UI; Option A (run/inspect console) recorded, implementation not started. | — |
| 81 | 2026-11-21 | Filed bugs-007 observation 7: bulk CSV imports have backend endpoints but no clerk-facing UI; no fix applied. | — |
| 80 | 2026-11-21 | Filed bugs-007 observation 6: `/committee-review` needs an unresolved-issue counter, revised labels, and actionable issue resolution; design decision required. | — |
| 79 | 2026-11-21 | Filed bugs-007 observation 5: the `/scheduling` run detail panel cannot be closed; no fix applied. | — |
| 78 | 2026-11-21 | Filed bugs-007 observation 4: `/my-defence` needs a teacher-role redesign with thesis access; design discussion required. | — |
| 77 | 2026-11-21 | Filed bugs-007 observation 3: teachers have no `/my-defence` rail entry or active-service counter; label and counter definition need confirmation. | — |
| 76 | 2026-11-21 | Filed bugs-007 observation 2: student `/my-defence` has the wrong information architecture and needs a product decision before any fix. | — |
| 75 | 2026-11-21 | Reopened bugs-006 after a real HV-stack check; fixed Phase 1 profile reconciliation, partial `ordinary-single` resume, and the `HV-ORD` scheduling default; re-verified all observations. | — |
| 74 | 2026-11-21 | Filed bugs-007 observation 1: the Phase 1 fixture leaves student registrar IDs incompatible with P2.9 L0; no fix applied. | — |
| 73 | 2026-11-21 | Opened bugs-007 as a multi-observation follow-up file; recorded bugs-006 as implemented in the delivery index. | — |
| 72 | 2026-11-21 | Completed P2.9: implemented all remaining scenarios, optional extensions, and issue-window probes, with scenario verification, idempotency, access checks, and tests. | — |
| 71 | 2026-11-21 | Corrected P2.9 scenario taxonomy: `clerk-review` is required next, not optional; cleaned the human verification fixture docs, commands, and coverage statuses. | — |
| 70 | 2026-11-21 | Filed bugs-006 for missing scheduling and committee review navigation entries; no fix applied. Indexed bugs-005 and bugs-006 in the delivery records. | — |
| 69 | 2026-11-21 | Implemented P2.9 slice 2: ordinary-single through confirmed appointment, scenario verification, idempotency, CLI/Make support, and tests. | — |
| 68 | 2026-11-21 | Implemented P2.9 slice 1: CLI/context/manifest/status/verify, L0–L2 through services, Make targets, and tests. | — |
| 67 | 2026-11-21 | Kicked off P2.9: first increment for CLI/context/manifest/status/verify and L0–L2 through services. | — |
| 66 | 2026-11-21 | Integrated plan-amend-003 as P2.9 and prepared its kickoff; implementation not started. | — |
| 65 | 2026-11-21 | Recorded the known human fixture coverage gaps as optional plan-amend-003 extensions, to be decided after the preceding scenarios are implemented. | — |
| 64 | 2026-11-21 | Added the human fixture scenario coverage matrix and prioritized the next scenario candidates. | — |
| 63 | 2026-11-21 | Recorded the pending evaluation-time and training-simulation amendment and added interim issue-window probes to plan-amend-003 and the human fixture catalogue. | — |
| 62 | 2026-11-21 | Added the proposed human fixture data catalogue with per-level and per-scenario accounts, records, states, and counts. | — |
| 61 | 2026-11-21 | Recorded proposed plan-amend-003 for a CLI-only, service-first human fixture tool; no implementation started. | — |
| 60 | 2026-11-21 | Implemented and verified P2.7: read-only projections and reviewer queues, staff scheduling and appointment actions, teacher/vice-dean committee screens, student/teacher My defence, availability self-view, bilingual copy, authorization, visual checks, E2E, and package close-out. | — |
| 59 | 2026-11-21 | Kicked off P2.7: froze the role-specific committee, scheduling, student calendar, notification, and visual contract; added the read-only projections and four slices. | — |
| 58 | 2026-11-21 | Implemented plan-amend-002 and resolved Q-010: self-scoped committee issue filing, linked single-member replacements replace the filer, call-scoped `K`-week cutoff with migration `0033`, API/client, frontend call settings, tests, and E2E. | — |
| 57 | 2026-11-20 | Closed P2.5b after slice 4: authorization reviewer roles, migration upgrade/downgrade verification, the foundation E2E post-scheduling replacement flow, OpenAPI/client verification, and package close-out. | — |
| 56 | 2026-11-20 | Implemented and verified P2.5b slice 3: movable replacement selection, single-defence moves, firm-appointment committee notifications, the approval-time active-run guard, and tests. | — |
| 55 | 2026-11-20 | Implemented and verified P2.5b slice 2: fixed post-scheduling replacement selection, full constraint revalidation, committee and appointment supersession, diagnostics tasks, audit, and tests. | — |
| 54 | 2026-11-20 | Implemented and verified P2.5b slice 1: shared appointment-constraint extraction, replacement appointment links, migration `0032_post_scheduling_replacement_links`, mode-aware create/read schemas, OpenAPI/client, and tests. | — |
| 53 | 2026-11-20 | Kicked off P2.5b: froze the post-scheduling replacement contract, mode selection, fixed and movable revalidation, supersession, notifications, diagnostics, migration, and slices. | — |
| 52 | 2026-11-20 | Closed P2.6 after slice 4: final authorization and migration review, scheduling E2E, image-delta measurement, 224-target peak-term load benchmark with status, objective, elapsed time, and peak RSS printed in CI, and package close-out. | — |
| 51 | 2026-11-20 | Implemented and verified P2.6 slice 3: appointment confirmation, moves, reschedules, cancellation, stale revalidation, resource locks, the pre-scheduling replacement guard, notification templates and recipients, and audit. | — |
| 50 | 2026-11-20 | Implemented and verified P2.6 slice 2: OR-Tools dependency, CP-SAT planner, hard scheduling constraints, sequential objective, frozen snapshots and fingerprints, worker execution, complete-plan persistence, diagnostics, and no-partial-commit behaviour. | — |
| 49 | 2026-11-20 | Implemented and verified P2.6 slice 1: scheduling-run and appointment models, policy constants, permissions, migration `0031_scheduling_runs_appointments`, run request/read APIs, the call schedule read, the worker claim/lease boundary, OpenAPI/client, and tests. | — |
| 48 | 2026-11-20 | Kicked off P2.6, froze the scheduling and CP-SAT contract in spec-004, added the call schedule read, and recorded the four package slices. | — |
| 47 | 2026-11-20 | Closed P2.5a after slice 4: final authorization and CSRF review, migration-chain verification, E2E issue/replacement flow, and package close-out. | — |
| 46 | 2026-11-19 | Implemented and verified P2.5a slice 3: pre-scheduling replacement request and approval, full revalidation, committee supersession, history, diagnostics, and audit. | — |
| 45 | 2026-11-19 | Implemented and verified P2.5a slice 2: committee issue filing with state, object-level, reason, CSRF, and audit checks. | — |
| 44 | 2026-11-19 | Implemented and verified P2.5a slice 1: issue and replacement models, permissions, migration, the internal replacement run trigger, and the replacement read surface. | — |
| 43 | 2026-11-19 | Recorded Q-010 for a possible committee-issue cutoff date after P2.5b; Phase 2 keeps no date cutoff. | — |
| 42 | 2026-11-19 | Kicked off P2.5a, froze the issue-filing and pre-scheduling replacement contract, and recorded the package slices. | `562b599` |
| 41 | 2026-11-19 | Closed P2.4 after slice 4: final authorization and CSRF review, migration-chain verification, foundation E2E committee run, and package close-out. | — |
| 40 | 2026-11-19 | Implemented and verified P2.4 slice 3: call-scoped and single-attempt runs, fairness, rule traces, diagnostics, audit, idempotent reruns, additional-call reuse, availability snapshots, API/OpenAPI, and the 224-attempt peak-call load benchmark. | — |
| 39 | 2026-11-19 | Implemented and verified P2.4 slice 2: candidate generation, hard constraints, deterministic planner port, and single-attempt planning. | — |
| 38 | 2026-11-19 | Implemented and verified P2.4 slice 1: committee run, committee, and member models, policy constant, permissions, migration, service projection, and read APIs. | — |
| 37 | 2026-11-19 | Marked the Phase 2 fairness measure as interim and routed its completed-service and attendance rework to Phase 4 as Q-009. | — |
| 36 | 2026-11-19 | Kicked off P2.4, froze the committee and service contract in spec-003, and recorded the four package slices. | `73a68c4` |
| 35 | 2026-11-19 | Closed P2.3 after slices 1–4: student term calendar, authorization matrix, migrations, OpenAPI/client, `make check`, and foundation E2E smoke verified. | — |
| 34 | 2026-11-19 | Implemented and verified P2.3 slice 3: enrolment apply handler, attempt creation and cancellation, privileged re-enrolment, late ordinary, additional-call hand-off, eligibility reconciliation, and term outcome. | — |
| 33 | 2026-11-19 | Implemented and verified P2.3 slice 2: candidate eligibility run, official eligibility apply handler, eligibility milestone/email, and correction/revocation. | — |
| 32 | 2026-11-19 | Implemented and verified P2.3 slice 1: call-scoped enrolment windows, eligibility, attempt, and term-outcome models, permissions, migration, and read APIs. | — |
| 31 | 2026-11-19 | Kicked off P2.3, froze its package contract, and recorded the four slices. | `49ee5db` |
| 30 | 2026-11-19 | Closed P2.2 after slices 1–4: contract tests, authorization matrix, migrations, OpenAPI/client, and foundation E2E verified. | — |
| 29 | 2026-11-19 | Implemented and verified P2.2 slice 3: student and teacher onboarding apply, account provisioning, task/item/event creation, and idempotent apply behavior. | — |
| 28 | 2026-11-19 | Implemented and verified P2.2 slice 2: template registry, CSV parser/dry-run, batch/row persistence, checksum idempotency, error reports, and raw-file retention. | — |
| 27 | 2026-11-19 | Implemented and verified P2.2 slice 1: generic task/item/event bus, permissions, migration, and task detail items. | — |
| 26 | 2026-11-19 | Split the P2.2 documentation into a public CSV contract and an internal import-bus contract; moved package slices/status into the plan and recorded the documentation-placement rule. | — |
| 25 | 2026-11-19 | Clarified that CSV template names, columns, and row error codes are reversible on clerk feedback; transport invariants remain fixed. | — |
| 24 | 2026-11-19 | Kicked off P2.2; linked the frozen CSV/task spec and recorded the package slices. | `4d28b3e` |
| 23 | 2026-11-19 | Approved P2.1 after the minor UI and copy fixes; marked the work package complete and moved the next step to P2.2. | — |
| 22 | 2026-11-19 | Implemented the ten minor P2.1 UI and copy fixes in bugs-003; `make check` and `make visual` are green. | — |
| 21 | 2026-11-19 | Added the Existing-blackouts total-count item to the consolidated bugs-003 record. | — |
| 20 | 2026-11-19 | Added the Block-a-room visual-structure item to the consolidated bugs-003 record. | — |
| 19 | 2026-11-19 | Added the Block-a-room slot-column item to the consolidated bugs-003 record. | — |
| 18 | 2026-11-19 | Added the slot-pattern validation-feedback item to the consolidated bugs-003 record. | — |
| 17 | 2026-11-19 | Added the date-selection controls item to the consolidated bugs-003 record. | — |
| 16 | 2026-11-19 | Added the slot-pattern date-grid item to the consolidated bugs-003 record. | — |
| 15 | 2026-11-19 | Added the slots facts-layout item to the consolidated bugs-003 record. | — |
| 14 | 2026-11-19 | Consolidated the minor P2.1 fixes into bugs-003, added the academic-state duplication, and superseded bugs-004. | — |
| 13 | 2026-11-19 | Filed bugs-004 for the cancel-exclusion action using the destructive button treatment and confirmation. | — |
| 12 | 2026-11-19 | Filed bugs-003 for Catalan copy that uses composed gender forms instead of the normative masculine generic. | — |
| 11 | 2026-11-18 | Implemented bugs-002: people-policy tabs, availability drawer, and overlapping-period validation; verification is green. | — |
| 10 | 2026-11-18 | Implemented the slots-form improvements and completed the blackout-release frontend; `make check` and `make visual` are green. | — |
| 9 | 2026-11-18 | Accepted the blackout-release plan amendment and implemented its backend endpoint; the frontend release action remains gated on visual approval. | — |
| 8 | 2026-11-18 | Filed bugs-002 for the people-policy tabs, availability table and drawer, and overlap validation. | — |
| 7 | 2026-11-18 | Filed the P2.1 slots-form improvement report and the blackout-release plan amendment; recorded that P2.1 is not yet accepted and implementation is gated on visual approval. | — |
| 6 | 2026-11-18 | Kicked off P2.1 and marked it in progress. | `3276574` |
| 5 | 2026-11-18 | Closed P2.0 after the plan-approval detail-register review. | `b8ffa6d` |
| 4 | 2026-11-18 | Approved the Phase 2 plan and updated the phase status and next step. | `f8beddb` |
| 3 | 2026-11-18 | Recorded the draft plan for approval, linked plan-level register items, and updated the next step. | `3f67141` |
| 2 | 2026-11-18 | Adopted the detail-control working agreement, added the phase contract and detail register, and set `plan.md` as the next step. | `03f1bb8` |
| 1 | 2026-11-14 | New document. Phase 2 phase index and planning status. | `ef197ac` |

# Phase 2 — Enrolment, committees, and scheduling

**Status:** P2.7 complete — approved 2026-11-21. <mark class="revision">P2.8 complete and accepted 2026-12-17; Phase 2 accepted by the Project owner on 2026-12-17 in [acceptance.md](acceptance.md), with [handoff.md](handoff.md) recording the Phase 3 handoff. P2.9 is complete and accepted: L0–L2 and all 19 catalogue scenarios and probes are implemented and verified. The human role walk is optional and informal, not a formal acceptance prerequisite.</mark> plan-amend-006 is implemented and verified; it supersedes the replacement-approval clauses in plan-amend-002, planning-brief D8, and the P2.5a/P2.5b contracts. plan-amend-002 remains implemented, and Q-008 and Q-010 remain resolved. The fairness measure is interim pending Phase 4 (Q-009).<br />
**Baseline:** Phase 1 technically complete at schema head `0020_topic_request_closed_reason`<br />
**Outcome:** An inscribed thesis can be declared eligible, enrolled in a term and defence call, assigned a valid committee, and appointed a defence date, time, and room through an auditable scheduling run.<br />
**Source:** [Architecture §16 delivery roadmap](../../architecture.md#16-delivery-roadmap), §§7.4–7.5, §8.2, §9, and §10.1

## 1. Phase status

Phase 1 is technically complete. The owner has indicated it can be considered finished for planning purposes; the historical owner and reviewer signatures in the [Phase 1 acceptance record](../phase-1/acceptance.md) remain pending governance items. The open Phase 1 carry-overs are recorded in the [planning brief](planning-brief.md#7-phase-1-carry-over).

The Phase 2 phase-level decisions D1–D18, D18a, and D18b are accepted and frozen. Detail handling follows the [detail-control working agreement](detail-control.md), adopted as a trial through Phase 2 acceptance.

## 2. Planning records

| Document | Purpose | Status |
|---|---|---|
| [planning-brief.md](planning-brief.md) | Scope, baseline gap analysis, accepted decisions, and work-package outline | Frozen for phase-level decisions |
| [detail-control.md](detail-control.md) | Detail-control working agreement (Phase 2 trial) | Accepted |
| [detail-register.md](detail-register.md) | Cross-package and deferred detail inbox | Active |
| [plan.md](plan.md) | Package map, package contracts, interfaces, and sequencing | Approved — 2026-11-18 |
| `acceptance.md` | Phase 2 acceptance evidence | <mark class="revision">Accepted — 2026-12-17</mark> |
| `handoff.md` | Phase 2 handoff to Phase 3 | <mark class="revision">Complete — 2026-12-17; Phase 3 calendar correction tracked as Q-012 and lifecycle aggregate as Q-013</mark> |

The Phase 2 plan must be approved before implementation starts. The brief is not an implementation contract; the plan is.

### 2.1 Delivery records

| Record | Type | Status | Scope |
|---|---|---|---|
| [bugs-001.md](bugs-001.md) | Bug report | Implemented | Slots admin form improvements |
| [plan-amend-001-blackout-release.md](plan-amend-001-blackout-release.md) | Plan amendment | Implemented | Single room-blackout release action |
| [plan-amend-002-committee-issue-scope-and-cutoff.md](plan-amend-002-committee-issue-scope-and-cutoff.md) | Plan amendment | Implemented — replacement-approval clauses superseded by plan-amend-006 | Self-scoped committee issue filing and call-scoped cutoff |
| [plan-amend-003-human-fixture-tool.md](plan-amend-003-human-fixture-tool.md) | Plan amendment | Implemented — all scenarios and probes complete 2026-11-21 | CLI-only, service-first human fixture levels and scenarios, with a [human-facing data catalogue](../../operations/human-verification-fixtures.md) and issue-window probes |
| [plan-amend-007-volume-fixture.md](plan-amend-007-volume-fixture.md) | Plan amendment | Implemented — 2026-12-17 | Accepted volume decisions and narrow bulk-insert exception; dedicated realistic-volume fixture profile, isolated stack, verification, and diagnostic baseline |
| [plan-amend-006-committee-issue-replacement-execution.md](plan-amend-006-committee-issue-replacement-execution.md) | Plan amendment | Implemented — verified 2026-11-24 | Committee issue decisions, automatic issue-linked replacement execution, durable `REPLACEMENT_PENDING`, clerk-administrator retry and rejection, exceptional replacements, split vice issue and clerk replacement surfaces, counters, status renames, and notifications |
| [bugs-002.md](bugs-002.md) | Bug report | Implemented | People policy tabs, availability table and drawer, and overlap validation |
| [bugs-003.md](bugs-003.md) | Bug report | Implemented | Minor P2.1 UI and copy fixes |
| [bugs-004.md](bugs-004.md) | Bug report | Superseded — merged into bugs-003 | Cancel-exclusion action uses the destructive treatment |
| [bugs-005.md](bugs-005.md) | Bug report | Implemented | Registrar's Office task console missing from navigation |
| [bugs-006.md](bugs-006.md) | Bug report | Implemented — reopened and re-verified 2026-11-21 | Scheduling rail entries, `/scheduling` default call, and teacher `/my-defence` dates |
| [bugs-007.md](bugs-007.md) | Bug report | Implemented — 2026-11-25; observation 8 pending details recorded | Observations 1–3 and 5–10 implemented; observation 4 resolved by observation 3 |
| [bugs-008.md](bugs-008.md) | Bug report | Solved — observations 1–6 and 7–15 solved; observation 16 implemented with Q-013 deferred to Phase 3 | Observations 1–16 filed — observation 1 solved: a double degree is the student's single degree; base snapshots are no longer recorded, and base degrees are resolved from reference data only for credits and teacher/committee matching; observation 2 implemented and applied with the approved continuous fork: desktop second-row additional branch, two-column phone fork, panel-level additional-call chip, no in-diagram call labels, and numeric diagram dates; vice-dean management-page access solved; observation 4 solved: one Registrar actions UI resource for singular consignations and corrections, shared C commands, optional candidate CSV prefills, bulk inscription over existing tasks, transport-only academic batches, and singular-only corrections; migration 0036; fixed the Registrar actions history date-format crash that prevented `/theses/{id}` from loading; observation 5 solved: the former student academic state is reduced to a clerk-controlled topic-request access gate with `Allowed`/`Blocked`, audit history, and no student visibility; the other progression gates are retired and existing work continues; observation 6 solved: UI truncation remediation, realistic-volume fixture, isolated stack, verification, diagnostic baseline, and human role-walk design implemented; baseline read-model findings moved to bugs-009; human role walk is optional and informal, not a formal acceptance prerequisite; observation 7 solved for items 1–4 and 5b: `àmbit`, `període acadèmic`, `participació en tribunals`, `període`, and `tongada` applied to the Catalan UI and teacher manual; `incidència` retained; observation 8 solved: server-side room-blackout scopes (`SLOTS`/`DAY`/`CALL`), bulk **Block all day** and **Block all dates** actions with confirmation and created/already-blocked/conflicted counts, compact slot-pattern row, and replacement warning merged into the subtitle; observation 9 solved: the Terms table shows academic year, the Defence calls table shows one combined Term · Academic year column, and localized missing-parent fallbacks are added with component and visual coverage; date-sensitive backend tests fixed for deterministic verification and `make check` green; observation 10 font-stack/ela-geminada fix implemented with CSS-only option B; observation 11 title-counter placement fixed and guarded by the visual suite; observation 12 past-slot filtering and rejection implemented; observation 13 solved: applied **Vicedegà**, **tribunal**, **Autoritzat per a defensa**, **Committee participation**, and **Pendent d'avaluar**; updated UI copy, teacher manual, guides, and tests; removed resolved terminology deviations; observation 14 solved: the overview Theses tab shows visible-state values and filters by visible state, with compact degree and confidentiality filters; follow-up added Not confidential to the confidentiality filter and shortened the Catalan all-options to Totes and Tots els estats; observation 15 solved: overview theses show call and term, a call/term/year filter is available, narrow screens show the call/term under the title, and the filter widths are compact; observation 3 solved: committee and defence overview implemented, `/committees`/`/scheduling` removed from vice-dean and coordinator routes/navigation, and committee and scheduling management APIs restricted to clerks and superusers; vice-deans and coordinators keep overview, thesis detail, committee-defence, and their self-service surfaces; observation 6 UI truncation remediation implemented 2026-12-17: server-side filters, pagination and load-more across previously truncated lists, API-derived home counts, tests and visual suite green; observation 6 solved for its implemented scope; baseline read-model query and scaling findings recorded in bugs-009; human role-walk design complete in the volume fixture guide and the walk is optional and informal, not a formal acceptance prerequisite; observation 16 implemented 2026-11-30: standing eligibility with no `term_id`, migration `0037`, `eligibility-v2`, candidate pool, normal enrolment gate, privileged manual eligibility grant, administrator-only eligibility/inscription corrections, correction windows, audited uninscription with a new inscription task, migration `0038`, API/UI, and tests; Phase 3 adopts a `TermEnrolment` aggregate, closure/expiry, global active-enrolment enforcement, and enrolment removal/replacement via Q-013. |
| [bugs-009.md](bugs-009.md) | Bug report | Solved — observations 1–5 solved 2026-12-17 | Volume-baseline findings resolved: batched scheduling appointment reads, batched teacher request inbox, shared single-thesis read context, SQL-pushed overview/committee-defence projections with 50-row pages, and the vice-dean/superuser Confidentiality rail counter. |
| [spec-001-csv-exchange.md](spec-001-csv-exchange.md) | Spec | Active — public CSV contract; non-key columns revisable | Templates, columns, validation, dry-run/apply, and row outcomes |
| [spec-002-registrar-import-bus.md](spec-002-registrar-import-bus.md) | Spec | Active | Internal import bus, onboarding apply, storage, API, and handler boundary |
| [spec-003-committee-engine.md](spec-003-committee-engine.md) | Spec | Active — frozen at P2.4 kickoff | Committee policy, hard constraints, fairness, service projection, planner, run lifecycle, API, and diagnostics |
| [spec-004-scheduling-cp-sat.md](spec-004-scheduling-cp-sat.md) | Spec | Active — frozen at P2.6 kickoff | Scheduling policy, slots, rooms, blackouts, appointment states, `K`, CP-SAT planner, worker lifecycle, diagnostics, notifications, API, image delta, and load |

All P2.1 delivery records are implemented and the package is approved.
[plan-amend-003](plan-amend-003-human-fixture-tool.md) is implemented as P2.9:
all catalogue scenarios and probes are complete, and it does not change the P2.8
next step.
`bugs-004` remains superseded. P2.2 is complete under
[spec-001](spec-001-csv-exchange.md) and
[spec-002](spec-002-registrar-import-bus.md); both specs remain active, and
their template names, non-key columns, and row error codes are reversible
package-local details. P2.3 is complete under the frozen CSV contract and the
registrar import bus. P2.4 is complete under
[spec-003](spec-003-committee-engine.md); its fairness measure remains interim
under Q-009. P2.5a is complete with its package-local contract. P2.6 is
complete under the frozen [scheduling contract](spec-004-scheduling-cp-sat.md);
P2.5b is complete with its package-local contract.
[plan-amend-002](plan-amend-002-committee-issue-scope-and-cutoff.md)
implements Q-010's self-scoped issue filing and call-scoped cutoff.
[plan-amend-006](plan-amend-006-committee-issue-replacement-execution.md) is
implemented and verified. It supersedes the replacement-approval clauses in
plan-amend-002, planning-brief D8, and the P2.5a/P2.5b contracts; the issue and
replacement routes are split by role.
P2.7 is complete with its package-local
contract.

## 3. Phase contract

The phase contract is the stable reference for detail triage. It summarizes the accepted commitments; the planning brief keeps the detail. A detail that cannot name one of these terms is not phase-level.

**Outcome.** An inscribed thesis can be declared eligible, enrolled in a term and defence call, assigned a valid committee, and appointed a defence date, time, and room through an auditable scheduling run.

**Acceptance evidence.** The Phase 2 definition of done in the [planning brief §13](planning-brief.md#13-definition-of-done-draft); the migration chain on fresh and populated databases; `make check` and `make visual`; and the `acceptance.md` record with evidence.

**In planning scope**

- Student eligibility and academic-state gates for TFE enrolment.
- Registrar task/event console extension and versioned CSV exchange for eligibility, enrolment, and people onboarding.
- Thesis attempts and confirmed term enrolment.
- Committee policy, batch appointment, rule traces, issues, and online replacement.
- Rooms, defence slots, room blackouts, scheduling policy, scheduling runs, and defence appointments.
- Role-specific UI, notifications, authorization, audit, migrations, and tests.

**Outside Phase 2**

- Manuscripts, submissions, plagiarism/format checks, and approver review (Phase 3).
- Defence acts, attendance, evaluations, results, honors, public directory, retention, and grade transfer (Phase 4–5).
- Direct registrar integration, corporate OIDC, object storage, and PostgreSQL replacement (Phase 6).

**Irreversible interfaces and invariants**

- Versioned CSV template and registrar event contract (D4).
- Idempotent inbound events with dedupe keys.
- Attempts are created only by confirmed enrolment, start as `ENROLLED`, and have no pre-enrolment state (D12 / I37).
- One active attempt per thesis and term; one attempt per thesis, term, and call.
- One slot per defence appointment; room concurrency limits (D9).
- No hard constraint is relaxed silently; manual intervention is audited.
- Authorization and privacy boundaries: role matrix, private notes, and student-safe projections.
- Migration chain from `0020_topic_request_closed_reason`.

## 4. Next step

1. <mark class="revision">Phase 2 and P2.9 are accepted as of 2026-12-17, recorded in
   [acceptance.md](acceptance.md), with the Phase 3 handoff in
   [handoff.md](handoff.md). Phase 3 planning can start from the accepted phase
   boundary, carrying Q-012 (additional-call visibility uses
   `additional_call_eligible_at`) and Q-013 (the `TermEnrolment` aggregate and
   lifecycle corrections). The human role walk remains optional and informal,
   not a formal Phase 2 acceptance requirement. Reuse the Phase 2 read models
   and screens; do not add new domain behavior without an order.</mark>
2. Treat CSV template names, non-key columns, and row
   error codes as reversible on clerk feedback. Keep the versioned-template,
   external-reference idempotency, checksum, row-outcome, and no-silent-drop
   rules fixed. Keep specs contract-only: package status, slices, acceptance,
   and close-out stay in `plan.md`. The committee and scheduling specs are
   frozen; P2.5b is package-local and consumes the scheduling contract.
3. Close package-local details in the spec and tests; use the [detail register](detail-register.md) only for cross-package or deferred items.
4. Record package progress and acceptance evidence as packages complete.
