<div class="revision-legend">

<mark class="revision">New document.</mark> This Phase 1 implementation plan was prepared on 2026-11-01 from the current architecture and the completed Phase 0 baseline. It is a plan, not an implemented contract.

</div>

# Phase 1 plan — Topics and theses

**Status:** Proposed for approval
**Baseline:** Schema head `0014_discard_disabled_profile_roles`; Phase 0 accepted
**Outcome:** A teacher can publish a thesis topic, a student can request it, the owner can accept or reject the request, and an accepted topic becomes an inscribed thesis after the required agreement and confidentiality steps.
**Delivery stage:** Phase 1 (topics and theses), not enrolment, committees, scheduling, submission, or evaluation.

## 1. Scope

### In scope

- Durable thesis topics owned by teachers.
- Multi-degree topic offerings with credit snapshots.
- Student topic catalogue and topic requests.
- Teacher request decisions with a single accepted student per topic.
- Thesis creation and supervisor configuration from an accepted request.
- Student/approver agreement signatures.
- Confidentiality request and vice-dean decision as an inscription gate.
- Thesis inscription.
- Transactional notifications for the new lifecycle events.
- Role-specific teacher, student, and vice-dean screens.
- Authorization, audit, migration, API, and E2E coverage for the above.

### Not in scope

- Term enrolment and registrar eligibility.
- Committees, replacements, rooms, slots, scheduling, or defence appointments.
- Manuscripts, files, plagiarism/format checks, or approver review.
- Defence acts, evaluations, results, honors, public directory, retention, and registrar grade transfer.

Those remain Phase 2 or later as defined in the architecture.

## 2. Work packages

| Package | Deliverable |
|---|---|
| P1.0 Policy decisions | Confirm topic inactivity, confidentiality reasons/windows, credit values, agreement semantics, and modality B fields. |
| P1.1 Schema | Migration `0015_topics_theses` with topics, topic-degree offerings, requests, confidentiality, theses, agreements, and supervisor links. |
| P1.2 Topic management | Teacher topic list, create/edit, open, disable/re-enable, and offered-degree validation. |
| P1.3 Requests | Student catalogue, one active request per student, request submission, owner accept/reject, and automatic resolution of competing requests. |
| P1.4 Thesis lifecycle | Thesis creation, supervisor/approver snapshot, agreement signatures, confidentiality gate, and inscription. |
| P1.5 Notifications | Transactional outbox events and bilingual templates for requested, decided, signed, confidentiality-decided, and inscribed states. |
| P1.6 UI | Teacher topic workspace, student topic/request workspace, thesis agreement view, and vice-dean confidentiality queue using the shared table/drawer/form primitives. |
| P1.7 Quality | Invariant, authorization, migration, outbox, frontend, and E2E tests; OpenAPI/client regeneration; architecture and guide updates. |

## 3. Data model

| Entity | Main responsibility |
|---|---|
| `ThesisTopic` | Durable offering owned by one teacher; title, abstract, modality, areas, lifecycle status, ownership, and last-interest timestamp. |
| `ThesisTopicDegree` | Offered degree plus the credit value that will be snapshotted into the thesis. |
| `TopicRequest` | Student request for one offered degree; one active request per student. |
| `ConfidentialityRequest` | Optional restriction request with reason, evidence, vice-dean decision, start, and expiry. |
| `Thesis` | Durable student/topic relationship with snapshotted title, abstract, modality, areas, degree, credits, approver, and publication state. |
| `ThesisAgreement` | Student and approver signature timestamps for the accepted offer. |
| `ThesisSupervisor` | Advisor, co-advisor, or tutor link; exactly one teacher or external-person reference per link. |

Suggested lifecycle:

```text
Topic:  DRAFT → OPEN → ASSIGNED
                 ↘ DISABLED → OPEN

Thesis: AGREED → INSCRIBED
        CONFIDENTIALITY_PENDING → INSCRIBED
        AGREED / CONFIDENTIALITY_PENDING → CANCELLED
```

Keep the actual state names and constraints aligned with architecture §7.3.

## 4. Authorization and data scope

Phase 1 must add **object-level policies**, not only role permissions:

- Teacher: manages topics they own and decides requests for their topics.
- Student: sees open topics for their active degree and can request one; sees only their own requests and thesis.
- Approver: sees and signs the thesis they own as advisor or tutor.
- Vice-dean: sees and decides confidentiality requests.
- Clerks: read-only oversight unless a later requirement explicitly adds an action.
- Superuser: full access through audited commands, still constrained by domain invariants.

Proposed permission families:

```text
TOPIC_READ, TOPIC_WRITE, TOPIC_REQUEST, TOPIC_DECIDE
THESIS_READ, THESIS_SIGN, THESIS_INSCRIBE
CONFIDENTIALITY_REQUEST, CONFIDENTIALITY_DECIDE
```

Exact permission names can change during implementation, but the row-level checks must be explicit and tested. Do not satisfy Phase 1 by granting teachers or students broad global access.

## 5. API surface

The API should follow the existing action-oriented conventions:

```text
GET|POST /topics
GET|PATCH /topics/{id}
POST /topics/{id}/open
POST /topics/{id}/disable
POST /topics/{id}/re-enable
POST /topics/{id}/requests
POST /topic-requests/{id}/accept
POST /topic-requests/{id}/reject

GET /theses/{id}
POST /theses/{id}/agreement/sign
POST /theses/{id}/inscribe
POST /confidentiality-requests/{id}/decide
```

Use optimistic versions and stable problem codes. Accepted requests, thesis creation, topic assignment, competing-request resolution, audit, and outbox entries must commit in one transaction.

## 6. Main invariants

- A topic owner must own the relevant Teacher profile.
- A topic can offer only degrees the owner teaches.
- A student can have at most one active request.
- A topic can have at most one accepted request and one resulting thesis.
- Only the topic owner can accept or reject its requests.
- Acceptance snapshots the chosen degree, credits, modality, title, abstract, and areas.
- The thesis keeps its snapshot when the topic later changes.
- Agreement requires both student and approver signatures.
- Confidentiality blocks inscription until approved.
- A topic is disabled or assigned, never hard-deleted.
- Every state change is audited and every notification is written to the outbox in the same transaction.

## 7. UI

- **Teacher:** My topics, create/edit topic, offered degrees/credits, open/disable, request inbox, agreement review.
- **Student:** Open topics filtered by degree and area, topic detail, request action, my requests, agreement/signature, thesis status.
- **Vice-dean:** Confidentiality queue, evidence, decision.
- **Clerk:** Read-only topic/thesis oversight; no hidden write actions.
- Reuse the existing responsive table, status, drawer, form, empty, loading, forbidden, and error patterns.
- Add Catalan and English copy together.

## 8. Notifications

Use the existing outbox/worker:

- topic request received;
- request accepted or rejected;
- agreement ready for signature;
- confidentiality decision;
- thesis inscribed.

No inline email sends. Respect the recipient locale and current outbox retry/dead-letter behavior.

## 9. Testing and acceptance

- Migration tests from `0014` to the new head.
- State-machine and invariant tests for every transition.
- Concurrency test for accepting competing requests.
- Snapshot-immutability tests.
- Object-level authorization tests for teacher, student, approver, vice-dean, clerk, and superuser.
- Outbox/event and notification-template tests.
- Frontend tests for all role-specific screens and disabled actions.
- One end-to-end path: teacher creates and opens a topic; student requests it; teacher accepts; both sign; confidentiality is approved if required; thesis becomes inscribed; notifications are queued.

## 10. Decisions to confirm before P1.1

1. Exact confidentiality reasons, durations, evidence rules, and whether Phase 1 implements the expiry worker.
2. Exact credits per degree and whether credits are configured per topic-degree offering or copied from reference data.
3. Whether the agreement is two separate acceptance actions or one action with explicit confirmation from both parties.
4. Topic inactivity policy and the default number of terms before automatic disablement.
5. Modality B fields and the external-advisor data-entry flow.
6. Whether clerks can initiate any Phase 1 lifecycle action or remain read-only.

## 11. Definition of done

Phase 1 is complete when the end-to-end topic-to-inscribed-thesis flow works for both modalities, confidentiality is correctly gated, all object-level authorization is enforced, the outbox delivers the new notifications, the migration is tested on populated and fresh databases, `make check` passes, and the architecture, authorization, API, database, and operational documentation reflect the implemented behavior.
