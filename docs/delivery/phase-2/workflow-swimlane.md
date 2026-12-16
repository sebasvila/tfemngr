<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 2 | 2026-11-28 | Added the Phase 3 calendar correction: additional-call visibility must use `additional_call_eligible_at`, not the time-only submission-deadline check. | — |
| 1 | 2026-11-18 | New document. Phase 2 end-to-end swimlane atlas, circuit key, and main-object map. | `5d0236a` |

# Phase 2 workflow swimlane

- **Phase:** 2
- **Type:** Reading aid
- **Status:** Draft for review
- **Related:** [Planning brief](planning-brief.md), [Architecture §16](../../architecture.md#16-delivery-roadmap)

## 1. Purpose

This is a cross-functional, temporal map of the Phase 2 planning brief. The
participants are the swimlanes; the messages are the steps. It shows the ordinary
end-to-end circuit, the secondary and exception circuits, the actors who drive
them, and the main domain objects they touch.

It is a reading aid, not a normative specification. The [planning brief](planning-brief.md)
and its accepted decisions prevail. The diagrams are split so each one remains
readable in both the browser and the PDF. The Mermaid source can be lifted into
`plan.md` later.

## 2. How to read the diagrams

**Main ordinary circuit — §3.1.** The normal path from an inscribed thesis to a
confirmed defence appointment:

> candidate eligibility → Registrar's Office eligibility → eligibility email
> and student milestone → official enrolment → `ThesisAttempt` → committee run
> → scheduling run → provisional appointment → clerk confirmation → firm
> appointment → notifications.

**Secondary circuits — §§3.2–3.6.** Late ordinary enrolment, the additional
call, committee replacement, availability exclusions, corrections,
administrative cancellation, diagnostics, stuck-run recovery, and the
later-phase term outcome. These are real workflows but are not on the main
ordinary path. The `opt` blocks are independent exception paths; a thesis does
not normally pass through all of them.

**Actor notes.** The clerk lane covers `CLERK_PLAIN` and `CLERK_ADMIN`;
privileged corrections, reference-data administration, and bulk confirmation
are `CLERK_ADMIN` actions. The vice-dean/coordinator lane covers replacement
approval and oversight; the degree coordinator is read-only for Phase 2
scheduling. The superuser lane is limited to audited overrides and recovering
stuck runs.

## 3. Swimlanes

### 3.1 Main ordinary circuit

```mermaid
sequenceDiagram
  autonumber
  actor S as Student
  actor C as Clerk
  participant R as Registrar's Office
  participant Y as System
  actor T as Teacher / committee

  rect rgb(232, 241, 251)
    Note over S,T: MAIN ORDINARY CIRCUIT
    C->>Y: Start candidate-eligibility run
    Y->>Y: Candidate predicate (degree, deadline)
    Y->>C: RegistrarTask + CSV batch
    C->>R: Export candidate list
    R->>C: Official eligibility decisions
    C->>Y: Apply CSV
    Y->>Y: Store EligibilityDecision
    Y->>S: Term calendar + eligibility email + milestone
    S->>R: Official enrolment
    R->>C: Enrolment confirmation
    C->>Y: Record RegistrarEvent
    Y->>Y: Create ThesisAttempt ENROLLED
    Y->>Y: CommitteeRun (call-scoped) -> Committee
    Y->>Y: SchedulingRun (call, slots/rooms) -> provisional appointment
    C->>Y: Confirm appointment
    Y->>S: Firm appointment
    Y->>T: Firm appointment + notification set<br/>(committee, supervisors)
  end
```

### 3.2 Late ordinary and additional-call circuits

```mermaid
sequenceDiagram
  autonumber
  actor S as Student
  actor C as Clerk
  participant R as Registrar's Office
  participant Y as System

  opt Late ordinary enrolment before cutoff
    Note over S,Y: SECONDARY: late ordinary circuit
    R->>C: Late ordinary confirmation
    C->>Y: Record reason + RegistrarEvent
    Y->>Y: Create LATE_ORDINARY attempt if absent
    Y->>Y: Incremental CommitteeRun (SINGLE_ATTEMPT)
    Y->>Y: Single-thesis scheduling, firm appointments fixed
  end

  opt Additional call
    Note over S,Y: SECONDARY: additional-call circuit
    Y->>Y: Phase 3: no approved submission by ordinary deadline
    Y->>Y: Set additional_call_eligible_at
    S->>R: Additional-call enrolment
    R->>C: Additional-call confirmation
    C->>Y: Record RegistrarEvent
    Y->>Y: Create ADDITIONAL attempt
    Y->>Y: Reuse committee after revalidation or replace
    Y->>Y: Additional-call SchedulingRun (slots/rooms)
    C->>Y: Confirm appointment
    Y->>S: Firm additional appointment
  end
```

### 3.3 Committee replacement and availability circuits

```mermaid
sequenceDiagram
  autonumber
  actor T as Teacher / committee
  actor V as Vice-dean / coordinator
  actor C as Clerk
  participant Y as System

  opt Committee issue or replacement
    Note over T,V: SECONDARY: replacement circuit
    T->>V: File committee issue
    V->>Y: Approve replacement
    Y->>Y: Revalidate committee + appointment
    Y->>T: Notify directly involved staff
  end

  opt Teacher availability exclusion
    Note over T,C: SECONDARY: availability circuit
    T->>C: Request exclusion
    C->>Y: Record and approve exclusion
    Y->>Y: Hard constraint in committee + scheduling
  end
```

### 3.4 Correction and cancellation circuits

```mermaid
sequenceDiagram
  autonumber
  actor S as Student
  actor C as Clerk
  participant R as Registrar's Office
  participant Y as System
  actor A as Academic Administration (later)

  opt Eligibility correction or revocation
    Note over S,R: SECONDARY: correction circuit
    R->>C: Correction or revocation
    C->>Y: Apply result
    Y->>S: Supersede milestone, correction notice if already notified
  end

  opt Suspension or thesis closure
    Note over Y,A: SECONDARY: administrative cancellation
    Y->>Y: Cancel attempt + appointment
    Y->>A: ThesisTermOutcome
  end
```

### 3.5 Diagnostics and recovery circuits

```mermaid
sequenceDiagram
  autonumber
  actor C as Clerk
  participant Y as System
  actor V as Vice-dean / coordinator
  actor U as Superuser

  opt No committee or no feasible appointment
    Note over Y,V: SECONDARY: diagnostics circuit
    Y->>C: Diagnostics task with blocking constraints
    C->>V: Privileged waiver if required
    V->>Y: Approve or leave unresolved
  end

  opt Stuck run or audited override
    Note over Y,U: SECONDARY: recovery circuit
    U->>Y: Recover stuck run / audited override
  end
```

### 3.6 Term outcome and NP

```mermaid
sequenceDiagram
  autonumber
  actor S as Student
  participant Y as System
  actor A as Academic Administration (later)

  opt No defence or Phase 4 result
    Note over Y,A: SECONDARY: term outcome / NP
    Y->>A: NO_DEFENCE / pending evaluation
    A->>Y: NP as sua sponte (Phase 4)
    Y->>S: Term outcome
  end
```

## 4. Circuit key

### 4.1 Main ordinary circuit

1. A clerk starts the candidate-eligibility run.
2. The system applies the candidate predicate to inscribed theses — academic
   state, active degree, inscription deadline, and no active attempt — and
   creates a `RegistrarTask` / CSV batch.
3. The clerk exports the candidate list and the Registrar's Office returns the
   official eligibility decision.
4. The system records `EligibilityDecision`, updates the student milestone and
   term calendar, and queues one eligibility email.
5. The student completes official enrolment at the Registrar's Office.
6. The Registrar's Office confirmation becomes a `RegistrarEvent`; the system
   creates the `ThesisAttempt` in `ENROLLED`.
7. A `CommitteeRun` appoints a `Committee` of three teachers, or produces a
   diagnostics task.
8. A `SchedulingRun` proposes a `DefenceAppointment` in `PROVISIONAL`.
9. A clerk confirms it; the appointment becomes `CONFIRMED` (firm) and the
   notification set is sent to the student, committee, and supervisors.

Committee assignment alone does not notify. Provisional appointments are
internal planning records.

### 4.2 Secondary circuits

| Circuit | Trigger | Result |
|---|---|---|
| **Late ordinary enrolment** | Registrar's Office confirms a late ordinary enrolment before the ordinary submission deadline. | A `LATE_ORDINARY` attempt is created if absent; after the main run it uses a `SINGLE_ATTEMPT` committee run; after firm appointments it uses a single-thesis scheduling pass with existing appointments fixed. |
| **Additional call** | The Phase 3 worker finds no approved submission by the ordinary deadline. | The ordinary attempt expires, `additional_call_eligible_at` is set, and a new additional-call enrolment can create a new attempt. The committee is reused only after revalidation; scheduling uses the additional call's own slots and rooms. |
| **Committee replacement** | A teacher files an issue; the vice-dean or designated chair reviews it. | A `CommitteeReplacement` supersedes the committee, revalidates the existing appointment when firm, preserves history, and notifies the directly involved staff. |
| **Availability exclusion** | A teacher requests an exclusion; a clerk administrator records and approves it. | The exclusion is a hard constraint in committee and scheduling runs. It is not an eligibility decision. |
| **Eligibility correction / revocation** | The Registrar's Office corrects or revokes a result. | The milestone is superseded, the current state reflects the latest result, and a correction notice is sent only if the student was already notified as eligible. |
| **Administrative cancellation** | Suspension or thesis closure. | The active attempt and appointment are cancelled; the thesis remains the durable academic record. Degree-disable does not cancel an enrolled attempt; it blocks new eligibility. |
| **Diagnostics** | No valid committee or no feasible slot/room. | A clerk task is created with blocking constraints. No partial plan is committed and no hard rule is relaxed silently. |
| **Stuck-run recovery** | A committee or scheduling run is stuck. | A superuser recovers the run with an audited override. |
| **Term outcome / NP** | No defence in either call, or Phase 4 result consolidation. | `ThesisTermOutcome` records `NO_DEFENCE` or `EVALUATED`; the confirmed double-call non-evaluation `NP` is recorded by the Academic Administration as a *sua sponte* decision. |

## 5. Main objects

| Object | Role in the map |
|---|---|
| `Thesis` | Durable inscribed academic relationship; the map starts when it is `INSCRIBED`. |
| `StudentTopicRequestAccess` | <mark class="revision">Clerk-controlled topic-request access gate, separate from profile enablement and Registrar facts; blocks only creation of new topic requests.</mark> |
| `StudentTermCalendar` | Student-safe term and call dates, current next action; a read projection, not reference-data access. |
| `DefenceCall` | Ordinary or additional call; carries the call-scoped enrolment window, deadline, defence period, slots, and rooms. |
| `EligibilityDecision` | Official Registrar's Office result. Candidate eligibility is a computed proposal, not permission to enrol. |
| `RegistrarTask` / `RegistrarTaskItem` / `CsvImportBatch` | Bulk exchange, evidence, row outcomes, and idempotency. |
| `RegistrarEvent` | Inbound Registrar's Office fact and dedupe record; the enrolment confirmation creates the attempt. |
| `ThesisAttempt` | One enrolment and defence cycle per thesis, term, and call. Ordinary, late ordinary, and additional attempts are separate rows. |
| `CommitteeRun` / `Committee` / `CommitteeMember` | Committee appointment, rule trace, role assignment, and availability snapshots. |
| `SchedulingRun` / `DefenceSlot` / `Room` / `DefenceAppointment` | Slot generation, room concurrency, solver output, and provisional/firm appointment state. |
| `TeacherAvailabilityExclusion` | Term/call hard constraint used by committee and scheduling runs. |
| `TeacherServiceProjection` | Rebuildable, role-neutral service measure and availability-adjusted fairness snapshot used by committee runs. |
| `CommitteeIssue` / `CommitteeReplacement` | Issue filing, privileged review, replacement history, and revalidation evidence. |
| `ThesisTermOutcome` | Term-level outcome `PENDING`, `EVALUATED`, `NO_DEFENCE`, or `ADMINISTRATIVE_EXCEPTION`. |
| Outbox / audit | Every state change and notification is recorded transactionally. |

## 6. Phase boundaries

- **Phase 2 owns:** candidate eligibility, Registrar's Office eligibility import,
  student milestone and term calendar, confirmed enrolment and attempt creation,
  committee appointment, availability exclusions, committee issues and
  replacement, scheduling, provisional/confirmed appointments, cancellation,
  the `ThesisTermOutcome` model, and the Phase 3/4 hand-off hooks.
- **Phase 3 owns:** submission and approval, `APPROVED_FOR_DEFENCE`,
  the approved-for-defence deadline, attempt expiry, and the automatic
  additional-call eligibility flip.
- <mark class="revision">**Phase 3 calendar correction:** `StudentTermCalendarRead` must use `ThesisAttempt.additional_call_eligible_at` for additional-call visibility; an ordinary manuscript approved at the deadline must not expose the additional call. Verify approved (hidden), and under-review, no-submission, or cancelled/expired with eligibility set (visible); guard the no-ordinary-attempt case.</mark>
- **Phase 4 owns:** `DefenceAct`, attendance, final evaluation values, `NP`
  recording, result consolidation, and the term outcome's final evaluation value.
- **Academic Administration** records the confirmed double-call `NP` as a
  *sua sponte* decision. The exact operational role and permission remain
  plan/spec work.

The diagrams deliberately stop at the Phase 2 boundary. The later-phase steps
show where Phase 3 and Phase 4 enter; they are not Phase 2 implementation work.
