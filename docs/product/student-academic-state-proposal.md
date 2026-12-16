# Student academic state proposal

<div class="revision-legend">

New document. This proposal assessed labelling students with an academic state that gates what they may do. It was superseded by the reduced topic-request access gate documented below.

</div>

**Status:** <mark class="revision">Superseded — reduced to topic-request access on 2026-12-16</mark>
**Scope:** Student academic state, its transitions, and the actions it gates
**Related:** `backend/modules/people/models.py`, `backend/shared/domain.py`, `docs/architecture.md`

## Outcome — 2026-12-16

<mark class="revision">The real student academic condition is represented by the
internal relations between thesis, inscription, eligibility, attempts,
committees, and defence. The six-state academic lifecycle was retired and
replaced by a single clerk-controlled **topic-request access** gate with
`ALLOWED` and `BLOCKED` statuses. It blocks only creation of a new topic
request; existing work, Registrar facts, inscription, enrolment confirmation,
and eligibility remain unaffected. No student-facing visibility or notification
is provided. See [bugs-008 observation 5](../../delivery/phase-2/bugs-008.md#observation-5--academic-state-needs-an-explicit-policy-and-consequence-model).</mark>

## 1. Question

Clerks record the academic condition of a student, for example that their TFE
enrolment is pending or that they are suspended. Should the application store
that condition as a label on the student, and should the label decide whether
the student may request a topic, be assigned, or be inscribed?

## 2. The distinction that decides the design

Two different things are called “student state” today:

1. **Enablement.** The existing `RecordStatus.ACTIVE` / `DISABLED` on the
   student profile says whether the person is a student of the school at all.
   `DISABLED` already blocks the main actions: the thesis service, the topic
   service and the identity service all refuse a student who is not
   `ACTIVE`.
2. **Academic condition.** *Enrolled this year*, *TFE enrolment pending*,
   *suspended*, *graduated*, *on leave*. These describe a moment in the
   academic life cycle, not the existence of the person.

If the new label is added as more `RecordStatus` values, the
two collapse. A graduated student would lose their account, their thesis
history and access to their own record. The label must therefore live on a
separate axis, on top of `ACTIVE`.

A role grant is different again: it is a permission profile (student, teacher,
clerk). An academic state is a recorded fact about eligibility, not a
capability.

## 3. What a gate is

A gate is a set of rules of the form “action X requires one of the states S”.
The design decisions are:

- **Where it applies.** Requesting a topic, being assigned, accepting an
  agreement, being inscribed, and later enrolment. Some of these are
  student-initiated, some clerk-initiated, some automatic.
- **What happens to work already in flight.** A student suspended halfway
  through a thesis does not lose it. Either the state change is refused while
  the thesis is open, or the work is frozen with the reason recorded.
- **Who may change it, and with what evidence.** A clerk records the
  transition; the justification belongs in the audit trail, not only in the
  current value.

## 4. Consequences of labelling students

1. **Staleness and correctness.** One mutable column read by many modules
   needs an audit event per transition (actor, before, after, reason), a
   `version` column, and `STALE_VERSION` conflict handling. The gate must be
   evaluated inside the same transaction as the protected action; the frontend
   may hide a button, but the server must refuse.
2. **A new failure mode for every protected action.** Requesting a topic can
   fail for a reason unrelated to the request. The message must describe the
   state, not the request: “Your TFE enrolment is pending; contact the
   Registrar's Office”, with the office as the next step.
3. **Clerk workload and mistaken labels.** A wrong state blocks a student from
   everything, or lets an ineligible student be inscribed. With many states the
   chance of a wrong choice rises: use few states, each with a plain meaning,
   and require a reason when a transition blocks something.
4. **Students must see their own state.** If the label decides what a student
   can do, the student must be able to read it, with the effective date and the
   office to contact.
5. **Interaction with the Registrar's Office.** Inscription already rejects
   with the structured reason `STUDENT_NOT_ELIGIBLE`. The new state can move
   that decision earlier (refuse the request or the agreement) or leave
   inscription as the last line of defence. The two mechanisms must not
   disagree silently.
6. **Time.** Enrolled-this-year, suspended and graduated are time-bound.
   Either the state carries an effective period and expires automatically, or
   clerks keep it current by hand. The second fails quietly.
7. **Multiplicity.** A student can be suspended *and* enrolled. That can be one
   state with a defined precedence, or two independent dimensions (academic
   status and enrolment status). Mixing them into one field produces nonsense
   combinations later.
8. **Visibility to teachers and oversight.** A teacher accepting a request
   from an ineligible student should learn why, without exposing unnecessary
   personal data.

## 5. What to avoid

- Adding values to `RecordStatus`. It is the enablement axis; mixing the
  academic life cycle into it breaks accounts and history.
- A free-text status field: it cannot gate anything reliably.
- Gating in the frontend only.
- Gating inscription on the same label that gates requesting. When the two
  diverge, they need different decisions and different messages.
- A table of allowed states per action without a default: a forgotten row is an
  open gate.

## 6. Suggested shape

- **`StudentAcademicStatus`**, separate from `RecordStatus`: `ENROLLED`,
  `TFE_PENDING_ENROLMENT`, `SUSPENDED`, `ON_LEAVE`, `GRADUATED`,
  `NOT_ELIGIBLE`. Small, exclusive, with a defined precedence.
- **Transition rules**: who may set which state, which transitions are
  allowed, and the reason required for every blocked one.
- **Derived capabilities** in one place: `may_request_topic`,
  `may_be_assigned`, `may_be_inscribed`. Actions check the capability they need,
  not scattered status names.
- **A read model for the student**: current state, since when, what it blocks,
  where to ask.
- **History**: one audit event per transition, visible to the clerks who manage
  it.

## 7. Decisions needed

1. **What exactly is the gate?** Requesting a topic only, or also being
   assigned, accepting an agreement, and inscription? If inscription stays
   gated by the Registrar's Office as today, the new state should probably not
   duplicate it.
2. **One dimension or two?** One life-cycle state, or academic status plus
   enrolment status? A single state caps complexity; two is more honest if both
   vary independently.
3. **Does it expire?** Annual enrolment resets every year. Automatic expiry
   needs a period; manual upkeep silently rots.
4. **What happens to an assigned thesis when the state blocks the student?**
   Refuse the transition, or freeze the thesis with a recorded reason?
5. **Who may change it, and is a reason mandatory?**
6. **How does it interact with `STUDENT_NOT_ELIGIBLE` at inscription?**
   Replaced, complemented, or left as the last line of defence?

The recommendation is to keep `RecordStatus` untouched, add a small exclusive
academic status with explicit transitions, derive a handful of capabilities
from it, and gate actions on those capabilities in the service layer with a
specific message and next step.
