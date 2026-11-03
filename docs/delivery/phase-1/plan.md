<div class="revision-legend">

<mark class="revision">Revision 2:</mark> full rewrite consolidating the Phase 1 plan with the double-degree policy, the topic/thesis lifecycle, confidentiality before topic opening, the registrar-confirmed inscription flow, and the co-advisor policy. All sections below Source policies are revised. This is still a plan, not an implemented contract.

</div>

# Phase 1 plan — Topics and theses

**Status:** Proposed for approval<br />
**Baseline:** Schema head `0014_discard_disabled_profile_roles`; Phase 0 accepted<br />
**Outcome:** A teacher can publish a topic, a student can request it, the owner can accept or reject the request, the thesis is agreed, and the registrar confirms inscription. Double-degree students complete a single DDST under the same flow.<br />
**Delivery stage:** Phase 1 topics and theses, including a minimal registrar inscription console. Term enrolment, committees, scheduling, manuscripts, evaluation, honors, and full registrar exchange remain later work.

## 1. Source policies

This plan applies:

- [Double-degree policy](../../product/source/double-degrees.orig.md)
- [Topic and thesis lifecycle](../../product/source/topic-thesis.orig.md)
- [Co-advisor policy](../../product/source/coadvisors-policy.md)
- Current [architecture](../../architecture.md), until the Phase 1 amendments are applied to it

## 2. Settled decisions

<div class="revision">

| Decision | Choice |
|---|---|
| Double-degree model | A first-class `Degree` with exactly two immutable, non-double base degrees of the same level. |
| Student enrollment | `Student.degree_id` points to either a single or a double degree; no `StudentDegree` join table is introduced. |
| Double-degree TFE | DDST is mandatory; its credits are the sum of the two base-degree TFE credits. |
| TFE credits | An immutable attribute of a single degree. To change the value, create a new degree. |
| Teacher membership | The union of the base-degree teacher sets. A teacher belongs to the double degree when they teach either base degree. |
| Topic offering | A DDST topic is offered to exactly one double degree, never to a base or other degree. |
| DDST approval | No DDST-specific vice-dean approval. Confidentiality is the only topic-level vice-dean gate. |
| Confidentiality | Vice-dean approval is required before a confidential topic can become `OPEN`; students must see the status before requesting it. |
| Thesis lifecycle | Thesis starts in `DRAFT`, becomes `AGREED` after both signatures, then waits for registrar confirmation before `INSCRIBED`. |
| Registrar | Inscription is registrar-confirmed. The application does not set `INSCRIBED` itself. A minimal human-operated task/event flow is in scope. |
| Topic provenance | `Thesis` keeps an immutable source-topic reference but no live topic coupling. |
| Removal | Requests and non-inscribed theses are cancelled/voided, never hard-deleted. |
| Degree disable | A disabled base degree automatically disables its double degree. Only topics without an inscribed thesis return to `DRAFT`; inscribed theses and their assigned topics are preserved. |
| Re-enable | Re-enabling a base degree or any degree does not automatically re-enable topics, requests, or double degrees. |
| Base-degree links | Immutable after double-degree creation. |
| Coordinator | The existing `DEGREE_COORDINATOR` role covers double degrees through degree scopes; no new role or scope type. One designated teacher covers all double degrees. |
| Honors | One shared per-term honors pool across all double degrees, managed by the designated double-degree coordinator; honors implementation remains later. |

</div>

## 3. Scope

### In scope

- First-class double degrees and their immutable base links.
- Degree-level TFE credits, with computed double-degree credits.
- DDST topic and thesis rules.
- Topic lifecycle with confidentiality approval before `OPEN`.
- Student catalogue, one active request per student, and owner decisions.
- Thesis creation from an assigned topic, `DRAFT` → `AGREED` signatures, and immutable provenance.
- Minimal registrar task/event flow for thesis inscription.
- Cancellation/void on degree disable and preservation of inscribed theses.
- Notifications, audit, authorization, migration, API, and E2E tests.

### Not in scope

- Term enrolment and registrar eligibility.
- Full registrar integration, CSV onboarding/imports, grade transfer, and registrar reconciliation dashboards.
- Committees, replacements, rooms, slots, scheduling, or defence appointments.
- Manuscripts, files, plagiarism/format checks, or approver review.
- Defence acts, evaluations, results, honors process, public directory, retention, and registrar grade transfer.

The shared double-degree honors pool and coordinator policy are recorded here, but honors decisions remain a later phase.

## 4. Work packages

<div class="revision">

| Package | Deliverable |
|---|---|
| P1.0 Policy record | Record the decisions above and resolve the remaining open decisions below. |
| P1.1 Degree schema | Migration `0015_degree_double_degree`: `Degree.kind`, `Degree.tfe_credits`, and `DoubleDegreeBase` with same-level and immutability constraints. Backfill credits for existing single degrees. |
| P1.2 Degree administration | Reference-data UI/API for single and double degrees, base links, immutable credits, and coordinator degree scopes including double degrees. |
| P1.3 Topic lifecycle | Migration `0016_topics_theses`: topic creation/editing, offered-degree validation, confidentiality request/decision before `OPEN`, open, disable, and re-enable. |
| P1.4 Requests and assignment | Student catalogue, one active request per student, owner accept/reject, topic assignment, and thesis creation in `DRAFT`. |
| P1.5 Thesis agreement | Snapshot source topic, degree/base-degree/credit data, supervisors, and agreement signatures; both signatures move the thesis to `AGREED`. |
| P1.6 Registrar inscription | Migration `0017_registrar_inscription`: registrar task/event records, clerk console, idempotent confirmation, and `PENDING_REGISTRAR_INSCRIPTION` handling. |
| P1.7 Disable and cancellation | Degree/base-degree cascade, topic reset rules, cancellation/voiding of requests and non-inscribed theses, UI warnings, and no automatic re-enable. |
| P1.8 UI and notifications | Teacher, student, vice-dean, clerk, co-advisor, and coordinator-facing screens; outbox templates and events. |
| P1.9 Quality and documentation | Authorization/matrix tests, state-machine tests, migration tests, registrar idempotency tests, frontend tests, E2E, OpenAPI/client, architecture and guides. |

</div>

The migration numbers may be split differently during implementation. The important boundary is that the degree model is migrated before topics and theses that depend on it.

## 5. Data model

<div class="revision">

| Entity | Main responsibility |
|---|---|
| `Degree` | Existing reference entity extended with `kind = SINGLE | DOUBLE` and immutable `tfe_credits` for single degrees. Double-degree credits are computed from the bases. |
| `DoubleDegreeBase` | Exactly two rows per double degree, each pointing to a distinct single degree of the same level. Immutable after creation. |
| `ThesisTopic` | Durable offering owned by one teacher. Statuses are `DRAFT`, `CONFIDENTIALITY_APPROVAL`, `OPEN`, and `ASSIGNED`; `DRAFT` is the non-published/editable state after disablement. |
| `ThesisTopicDegree` | One offered degree per row. A DDST topic has exactly one double degree; ordinary topics may offer multiple single degrees. No credit value is stored here. |
| `ThesisTopicCoadvisor` | Optional single modality A co-advisor. Internal co-advisor must be in the double-degree teacher union for a DDST; external co-advisor is allowed without a base-degree affiliation. |
| `TopicRequest` | Student request for one offered degree; one active request per student. |
| `ConfidentialityRequest` | Topic-level restriction request with reason, evidence, vice-dean decision, and window. Must be approved before the topic can open. |
| `Thesis` | Initial `DRAFT` thesis created from an assigned topic. Stores immutable source-topic reference, snapshotted degree/base degrees/credits/content, status, and registrar reference. |
| `ThesisDegree` | Immutable snapshot of the thesis degree and, for a DDST, its two base degrees and their credited values. |
| `ThesisAgreement` | Student and approver signature timestamps. Both signatures are required for `AGREED`. |
| `ThesisSupervisor` | Advisor, co-advisor, or tutor link; exactly one teacher or external-person reference per link. Modality A has one teacher advisor and at most one co-advisor; modality B has one tutor and one external advisor. |
| `RegistrarTask` | Durable outbound clerk task, initially type `THESIS_INSCRIPTION`, with state, external reference, and idempotency key. |
| `RegistrarEvent` | Inbound registrar fact, initially `THESIS_INSCRIPTION_CONFIRMED` or `THESIS_INSCRIPTION_REJECTED`, deduplicated and applied idempotently. |

</div>

### 5.1 Topic lifecycle

```text
DRAFT
  ├─ no confidentiality ──────────────→ OPEN → ASSIGNED
  └─ confidentiality requested ─→ CONFIDENTIALITY_APPROVAL
                                      ├─ approved → OPEN → ASSIGNED
                                      └─ rejected/withdrawn → DRAFT

OPEN → DRAFT: owner disables the topic or all offered degrees become inactive
ASSIGNED → DRAFT: the thesis is cancelled/voided and no inscribed thesis exists
ASSIGNED stays: an inscribed thesis preserves its source topic
```

- `DRAFT` is editable and not visible to students.
- `OPEN` is visible to eligible students and not editable.
- `ASSIGNED` means the topic produced a thesis; it is not offered again while that thesis is active or inscribed.
- A DDST topic has exactly one double-degree offering and no base-degree offerings.
- A topic opens only when every offered degree is active. For a double degree, both base degrees must be active.
- Confidentiality approval is a prerequisite to `OPEN`, so students know the status before requesting.
- A modified topic after confidentiality approval requires a new decision.
- Disabling a degree returns only topics without an inscribed thesis to `DRAFT`; do not erase approved content or history.

### 5.2 Thesis lifecycle

```text
ASSIGNED topic
    ↓ snapshot source topic and create thesis
DRAFT
    ↓ both student and approver sign
AGREED
    ↓ create registrar inscription task
PENDING_REGISTRAR_INSCRIPTION
    ├─ registrar confirms → INSCRIBED
    └─ registrar rejects → REGISTRAR_INSCRIPTION_REJECTED

DRAFT / AGREED / PENDING_REGISTRAR_INSCRIPTION
    ↓ degree disabled or assignment withdrawn
CANCELLED
```

- `DRAFT` means the agreement is incomplete and the thesis is not eligible for inscription.
- One signature does not leave `DRAFT`.
- `AGREED` does not mean inscribed; it only means the internal agreement is complete.
- `PENDING_REGISTRAR_INSCRIPTION` is specifically waiting for registrar confirmation of inscription, not any other registrar process.
- `INSCRIBED` is set only by applying a valid registrar event.
- A rejected registrar event leaves a visible correction/rejection state; it must not silently remain pending.
- A late registrar confirmation must not resurrect a cancelled thesis.

## 6. Authorization and data scope

Phase 1 must use object-level policies, not only global roles.

- Teacher: manages topics they own and decides requests for their topics.
- Student: sees open topics for their enrolled degree; a double-degree student sees only DDST topics for that double degree and no base-degree topics.
- Approver: sees and signs the thesis they own as advisor or tutor.
- Co-advisor: read-only topic/thesis visibility; no decisions, signatures, evaluations, or mutations.
- Vice-dean: decides topic confidentiality requests before opening; does not have a separate DDST approval action.
- Clerk: operates the registrar task/event console; no hidden topic or thesis decisions except explicitly authorized registrar actions.
- Double-degree coordinator: uses the existing `DEGREE_COORDINATOR` scopes, including double-degree IDs; honors actions remain later work.
- Superuser: full access through audited commands, constrained by domain invariants.

Proposed permission families:

```text
TOPIC_READ, TOPIC_WRITE, TOPIC_REQUEST, TOPIC_DECIDE
THESIS_READ, THESIS_SIGN
CONFIDENTIALITY_REQUEST, CONFIDENTIALITY_DECIDE
REGISTRAR_TASK_READ, REGISTRAR_TASK_COMPLETE, REGISTRAR_EVENT_APPLY
```

Exact names may change during implementation, but row-level checks must be explicit and tested.

## 7. API surface

```text
GET|POST /topics
GET|PATCH /topics/{id}
POST /topics/{id}/confidentiality-requests
POST /confidentiality-requests/{id}/decide
POST /topics/{id}/open
POST /topics/{id}/disable
POST /topics/{id}/requests
POST /topic-requests/{id}/accept
POST /topic-requests/{id}/reject

GET /theses/{id}
POST /theses/{id}/agreement/sign

GET /registrar/tasks
POST /registrar/tasks/{id}/complete
POST /registrar/events
```

Accepted requests, thesis creation, topic assignment, competing-request resolution, audit, and outbox entries must commit in one transaction. Registrar tasks and events must be durable and idempotent.

## 8. Main invariants

- A double degree has exactly two distinct base degrees of the same level; both are single degrees.
- Base-degree links and single-degree TFE credits are immutable.
- Double-degree credits equal the sum of the two base-degree credits.
- A DDST topic is offered to exactly one double degree and no other degree.
- A teacher may own a DDST topic only if they teach at least one base degree.
- A student may have at most one active request.
- A topic can have at most one accepted request and one resulting thesis.
- Only the topic owner can accept or reject its requests.
- A confidential topic cannot become `OPEN` without vice-dean approval.
- Students see confidentiality status before requesting.
- Assignment snapshots the chosen degree, base degrees, credits, title, abstract, modality, areas, source topic, and supervisors.
- The thesis keeps its source-topic reference but does not read live topic data.
- A thesis is `AGREED` only after both student and approver signatures.
- A thesis is `INSCRIBED` only after a registrar confirmation event.
- Registrar tasks and events are idempotent; duplicate confirmation cannot create a second inscription.
- A degree/base-degree disable cancels requests and non-inscribed theses; it never hard-deletes history.
- Disabling an `OPEN` topic cancels its pending requests and returns the topic to `DRAFT`.
- Only topics without an inscribed thesis return to `DRAFT`.
- Inscribed theses and their assigned topics are preserved.
- Re-enabling a degree or base degree does not automatically re-open topics, requests, or double degrees.
- Every state change is audited and every notification is written to the outbox in the same transaction.

## 9. UI

- **Teacher:** My topics, create/edit `DRAFT`, choose offered degrees, confidentiality request, open/disable, request inbox, agreement review. No DDST approval action.
- **Student:** Open topics for the enrolled degree; DDST topics for a double degree; confidentiality status before request; my requests; thesis `DRAFT`, agreement/signature, pending registrar, rejection, and inscribed states.
- **Vice-dean:** Confidentiality queue and evidence before topic opening.
- **Clerk:** Registrar task inbox and event recording; visible external reference and rejection reason.
- **Co-advisor:** Read-only topic/thesis view and notification history; no lifecycle actions.
- **Coordinator:** Degree coordinator scopes can include double degrees. Honors screens are not part of Phase 1.
- **Administration:** Single/double degree management, immutable base links, credits, and teacher-degree membership.
- Reuse the responsive table, status, drawer, form, empty, loading, forbidden, and error patterns.
- Add Catalan and English copy together, using **doble grau** in Catalan.

## 10. Notifications

Use the existing outbox/worker:

- topic opened or returned to draft;
- confidentiality requested or decided;
- topic request received, accepted, or rejected;
- agreement ready for signature;
- thesis agreed and registrar task created;
- registrar inscription confirmed or rejected;
- thesis inscribed;
- request or thesis cancelled after degree disablement.

No inline email sends. Respect recipient locale and the current outbox retry/dead-letter behavior.

## 11. Testing and acceptance

- Migration tests from `0014` to the new head, including existing degree-credit backfill.
- Double-degree invariants: exactly two bases, same level, single bases, immutable links, computed credits.
- Teacher-union tests for topic ownership, advisor/tutor, internal co-advisor, and committee eligibility snapshots.
- DDST topic-offering tests: one double degree only; no base or other degree.
- Topic state tests: confidentiality before open, rejected/withdrawn confidentiality, disable to draft, and re-enable without automatic reopening.
- Thesis state tests: `DRAFT` initial, both signatures, `AGREED`, registrar task, rejection, confirmation, duplicate confirmation, and cancellation.
- Source-topic immutability and base-degree/credit snapshot tests.
- Cancellation tests: requests and non-inscribed theses are voided, never deleted; inscribed theses and assigned topics remain.
- Object-level authorization tests for teacher, student, approver, co-advisor, vice-dean, clerk, coordinator, and superuser.
- Frontend tests for catalogue visibility, confidentiality status, pending registrar, and disabled actions.
- One end-to-end single-degree path and one DDST path, each through registrar confirmation.
- `make check`, OpenAPI/client freshness, and documentation freshness.

## 12. Decisions still open

1. Exact confidentiality reasons, evidence rules, windows, and whether the expiry worker is Phase 1.
2. Whether the agreement is two separate acceptance actions or one action with explicit confirmation from both parties.
3. Topic inactivity policy and the default number of terms before automatic return to `DRAFT`.
4. Modality B topic fields and the external-advisor data-entry flow.
5. Registrar task/event contract: external reference format, rejection handling, correction flow, and whether clerks can complete tasks in `CLERK_PLAIN` or only `CLERK_ADMIN`.
6. Honors implementation details; the shared per-term double-degree pool and designated coordinator are settled policy, but the honors process is later.

## 13. Definition of done

Phase 1 is complete when:

- single-degree and DDST topics can be created, reviewed, opened, requested, and assigned;
- DDST topics are offered only to their double degree;
- confidentiality is approved before topic opening and visible to students before requesting;
- a thesis starts in `DRAFT`, becomes `AGREED` after both signatures, and becomes `INSCRIBED` only after registrar confirmation;
- requests and non-inscribed theses are cancelled/voided safely on degree disablement, while inscribed theses and their source topics are preserved;
- double-degree base links and TFE credits remain immutable and snapshotted;
- registrar tasks/events are idempotent and auditable;
- object-level authorization and the notification outbox are tested;
- the migration chain works on populated and fresh databases;
- `make check` passes and the architecture, authorization, API, database, and operational documentation reflect the implemented behavior.

Architecture §§7.3, 8.1, and 10.1 currently describe the older local-inscription and confidentiality-at-inscription flow. They must be amended as part of P1.9 before acceptance.
