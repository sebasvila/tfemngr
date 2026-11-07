<div class="revision-legend">

<mark class="revision">Revision 3:</mark> resolved the Phase 1 policy decisions for confidentiality, agreement acceptance, topic inactivity, modality B external advisors, registrar operations, and later honors. All sections below Source policies are revised. This is still a plan, not an implemented contract.

<mark class="revision">Revision 4 (2026-11-05):</mark> the topic owner's agreement acceptance is recorded automatically when the owner accepts a request; only the student performs a separate agreement acceptance. Co-advisor and external-advisor notices wait until the topic opens, and other requesters are told when the topic is assigned.

<mark class="revision">Revision 5 (2026-11-05):</mark> the owner acceptance uses the thesis creation timestamp. If the student rejects the draft, the thesis and accepted request are deleted, the topic is published again, and other pending requests remain available.

<mark class="revision">Revision 6 (2026-11-05):</mark> a draft rejection keeps the request marked rejected so the same topic cannot be requested again. A registrar rejection removes the thesis from the active workflow, publishes the topic again, keeps all requests, and notifies every thesis actor with the reason and clerk details. Students can withdraw a pending request.

</div>

# Phase 1 plan — Topics and theses

**Status:** <mark class="revision">Implemented through P1.9 at schema head `0020_topic_request_closed_reason`</mark><br />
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
| Confidentiality | Vice-dean approval is required before a confidential topic can become `OPEN`; students must see the status before requesting it. Fixed reasons and windows; written justification only in Phase 1. |
| Agreement | <mark class="revision">Accepting a topic request records the owner's authenticated agreement acceptance automatically. The student performs the only remaining acceptance. No cryptographic signature is implied.</mark> |
| Thesis lifecycle | <mark class="revision">Thesis starts in `DRAFT` with the owner acceptance already recorded; the student acceptance moves it to `AGREED`, then it waits for registrar confirmation before `INSCRIBED`.</mark> |
| Registrar | Inscription is registrar-confirmed. The application does not set `INSCRIBED` itself. A minimal human-operated task/event flow is in scope; both clerk roles complete normal tasks. A rejected inscription is restarted from the topic, with the failed task/event retained as history. |
| Topic provenance | `Thesis` keeps an immutable source-topic reference but no live topic coupling. |
| Removal | Requests and non-inscribed theses are cancelled/voided, never hard-deleted. |
| Degree disable | A disabled base degree automatically disables its double degree. Only topics without an inscribed thesis return to `DRAFT`; inscribed theses and their assigned topics are preserved. |
| Re-enable | Re-enabling a base degree or any degree does not automatically re-enable topics, requests, or double degrees. |
| Topic inactivity | Default 2 academic terms without a request; configurable globally by `SUPERUSER`; `CLERK_ADMIN` may view read-only. |
| Modality B | The tutor is the owner/approver; a modality B topic requires an existing `ExternalPerson` external advisor before `OPEN`; the external advisor is snapshotted and has no account. |
| Base-degree links | Immutable after double-degree creation. |
| Coordinator | The existing `DEGREE_COORDINATOR` role covers double degrees through degree scopes; no new role or scope type. One designated teacher covers all double degrees. |
| Honors | One shared per-term honors pool across all double degrees, with a separate pool from single degrees; managed by the designated double-degree coordinator; honors implementation remains later. |

</div>

## 3. Scope

### In scope

- First-class double degrees and their immutable base links.
- Degree-level TFE credits, with computed double-degree credits.
- DDST topic and thesis rules.
- Topic lifecycle with confidentiality approval before `OPEN`.
- Student catalogue, one active request per student, and owner decisions.
- Thesis creation from an assigned topic, `DRAFT` → `AGREED` authenticated acceptances, and immutable provenance.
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
| P1.0 Policy record | Record the settled decisions above; no Phase 1 policy decisions remain open. |
| P1.1 Degree schema | Migration `0015_degree_double_degree`: `Degree.kind`, `Degree.tfe_credits`, and `DoubleDegreeBase` with same-level and immutability constraints. Backfill credits for existing single degrees. |
| P1.2 Degree administration | Reference-data UI/API for single and double degrees, base links, immutable credits, and coordinator degree scopes including double degrees. |
| P1.3 Topic lifecycle | Migration `0016_topics`: topic creation/editing, offered-degree validation, confidentiality request/decision before `OPEN`, open, disable, and re-enable. |
| P1.4 Requests and assignment | Migration `0017_requests_theses`: student catalogue, one active request per student, owner accept/reject, topic assignment, and thesis creation in `DRAFT`. |
| P1.5 Thesis agreement | Migration `0018_agreement_acceptance`: snapshot source topic, degree/base-degree/credit data, supervisors, and agreement acceptance; <mark class="revision">request acceptance records the owner acceptance, and the student acceptance moves the thesis to `AGREED`.</mark> |
| P1.6 Registrar inscription | Migration `0019_registrar_inscription`: registrar task/event records, clerk console, idempotent confirmation, and `PENDING_REGISTRAR_INSCRIPTION` handling. |
| P1.7 Disable and inactivity | Degree/base-degree cascade, topic reset rules, cancellation/voiding of requests and non-inscribed theses, UI warnings, no automatic re-enable, the 2-term inactivity worker, and the superuser-only global setting page. |
| P1.8 UI and notifications | Teacher, student, vice-dean, clerk, co-advisor, coordinator, and administration screens, including modality B external-advisor selection and topic-inactivity settings; outbox templates and events. |
| P1.9 Quality and documentation | Authorization/matrix tests, state-machine tests, migration tests, registrar idempotency tests, frontend tests, E2E, OpenAPI/client, architecture and guides. |

</div>

The migration numbers may be split differently during implementation. The important boundary is that the degree model is migrated before topics and theses that depend on it.

<mark class="revision">All P1.0–P1.9 work packages are implemented. The current test evidence is recorded in the repository: `make check`, OpenAPI/client freshness, the fresh and populated migration tests, single-degree and DDST API flows, registrar idempotency/correction tests, authorization/object-ownership tests, frontend role-workspace tests, and the architecture HTML freshness check.</mark>

## 5. Data model

<div class="revision">

| Entity | Main responsibility |
|---|---|
| `Degree` | Existing reference entity extended with `kind = SINGLE | DOUBLE` and immutable `tfe_credits` for single degrees. Double-degree credits are computed from the bases. |
| `DoubleDegreeBase` | Exactly two rows per double degree, each pointing to a distinct single degree of the same level. Immutable after creation. |
| `ThesisTopic` | Durable offering owned by one teacher. Statuses are `DRAFT`, `CONFIDENTIALITY_APPROVAL`, `OPEN`, and `ASSIGNED`; `DRAFT` is the non-published/editable state after disablement. Carries `last_interest_at` for inactivity. |
| `ThesisTopicDegree` | One offered degree per row. A DDST topic has exactly one double degree; ordinary topics may offer multiple single degrees. No credit value is stored here. |
| `ThesisTopicCoadvisor` | Optional single modality A co-advisor. Any active teacher may be an internal co-advisor, regardless of the degrees they teach or their full/part-time status; an external co-advisor needs no base-degree affiliation. |
| `ThesisTopicExternalAdvisor` | Modality B external advisor selected from an existing `ExternalPerson`; required before the topic opens. |
| `TopicRequest` | Student request for one offered degree; one active request per student. |
| `ConfidentialityRequest` | Topic-level restriction request with one of three fixed reasons, written justification, vice-dean decision, and window. No attachment upload in Phase 1. Must be approved before the topic can open. |
| `Thesis` | Initial `DRAFT` thesis created from an assigned topic. Stores immutable source-topic reference, snapshotted degree/base degrees/credits/content, status, and registrar reference. |
| `ThesisDegree` | Immutable snapshot of the thesis degree and, for a DDST, its two base degrees and their credited values. |
| `ThesisAgreement` | <mark class="revision">Authenticated student and approver acceptance timestamps. The owner acceptance is recorded at thesis creation; the student acceptance is required for `AGREED`. Rejection deletes the draft thesis and marks the accepted request rejected.</mark> |
| `ThesisSupervisor` | Advisor, co-advisor, or tutor link; exactly one teacher or external-person reference per link. Modality A has one teacher advisor and at most one co-advisor; modality B has one tutor and one external advisor. |
| `RegistrarTask` | Durable outbound clerk task, initially type `THESIS_INSCRIPTION`, with academic year, state, external reference, and idempotency key. |
| `RegistrarEvent` | Inbound registrar fact, initially `THESIS_INSCRIPTION_CONFIRMED` or `THESIS_INSCRIPTION_REJECTED`, with reason and notes, deduplicated and applied idempotently. |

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
- A modality B topic also requires an existing external advisor before `OPEN`.
- Confidentiality approval is a prerequisite to `OPEN`, so students know the status before requesting.
- A modified topic after confidentiality approval requires a new decision.
- Disabling a degree returns only topics without an inscribed thesis to `DRAFT`; do not erase approved content or history.

### 5.2 Thesis lifecycle

```text
ASSIGNED topic
    ↓ snapshot source topic and create thesis; owner acceptance auto-signed at creation time
DRAFT
    ├─ student rejects → thesis deleted, request REJECTED, topic published again
    ↓ student accepts
AGREED
    ↓ create registrar inscription task
PENDING_REGISTRAR_INSCRIPTION
    ├─ registrar confirms → INSCRIBED
    └─ registrar rejects → thesis removed from active workflow; topic published again;
                            accepted request returns to PENDING; all requests kept

DRAFT / AGREED / PENDING_REGISTRAR_INSCRIPTION
    ↓ degree disabled or assignment withdrawn
CANCELLED
```

- `DRAFT` means the agreement is incomplete and the thesis is not eligible for inscription.
- One acceptance does not leave `DRAFT`.
- `AGREED` does not mean inscribed; it only means the internal agreement is complete.
- `PENDING_REGISTRAR_INSCRIPTION` is specifically waiting for registrar confirmation of inscription, not any other registrar process.
- `INSCRIBED` is set only by applying a valid registrar event.
- A rejected registrar event leaves a visible rejection state and no in-place correction action; it must not silently remain pending.
- A late registrar confirmation must not resurrect a cancelled thesis.

### 5.3 Confidentiality

- Reasons are fixed:
  - non-anonymizable personal data: 2 years;
  - confidential industry contract: 2 years;
  - invention or patent intention: 6 months.
- The owner provides a written justification. Attachment upload is deferred to the later file-storage phase.
- The vice-dean decides before the topic becomes `OPEN`.
- The window duration is stored with the decision and anchored to result consolidation/publication.
- The expiry worker is deferred to the public-release phase.
- Rejection or withdrawal returns the topic to `DRAFT`; a substantive edit invalidates approval.

### 5.4 Agreement acceptance

- <mark class="revision">Accepting a topic request records the topic owner's agreement acceptance in the same transaction as thesis creation. The owner does not perform a second acceptance.</mark>
- <mark class="revision">The student performs the only remaining authenticated acceptance action.</mark>
- <mark class="revision">The owner acceptance cannot be withdrawn while the thesis is `DRAFT`; the request decision is the owner's agreement decision.</mark>
- Each acceptance records actor, role, timestamp, thesis version, request ID, and audit event.
- A material thesis change invalidates pending acceptances.
- <mark class="revision">When the student accepts, the thesis becomes `AGREED` and the registrar task is created.</mark>
- <mark class="revision">When the student rejects a draft thesis, the thesis is deleted, the accepted request is marked `REJECTED`, the topic becomes `OPEN` again, and other pending requests remain pending and acceptable.</mark>
- The UI and data model use “acceptance,” not “signature,” unless a legal signature is later required.

### 5.5 Topic inactivity

- The default is 2 consecutive academic terms without a request.
- `last_interest_at` is updated by any `TopicRequest`, including a later-rejected request.
- If no request exists, inactivity is measured from the date the topic became `OPEN`.
- Only `OPEN` topics are eligible; `DRAFT`, `ASSIGNED`, and topics with pending requests are excluded.
- The worker returns an inactive topic to `DRAFT`, notifies the owner, and never deletes it.
- The global value is stored as `topic.inactivity_terms`.
- Only `SUPERUSER` can change it; `CLERK_ADMIN` may view it read-only if the configuration page is visible.
- Changing the setting applies on the next worker run and never reopens topics automatically.

### 5.6 Modality B external advisor

- The tutor owns the topic and is the approver.
- A modality B topic requires an existing `ExternalPerson` external advisor before it can open.
- The external advisor is selected from the directory; free-text creation is not allowed.
- The student sees the external advisor’s name and organisation.
- The external advisor is snapshotted into the thesis, has no account, and receives configured notifications.
- The external advisor does not accept the agreement and is not the approver.
- For a DDST, the tutor must be in the double-degree teacher union; the external advisor needs no degree affiliation.

### 5.7 Registrar operations and honors

- On `AGREED`, create one `RegistrarTask` with the thesis ID, student registrar user ID and name, degree codes, title, modality, credits, approver, confidentiality status, current academic year, and dedupe key.
- Both `CLERK_ADMIN` and `CLERK_PLAIN` may view and complete normal registrar tasks.
- A single clerk action records the outcome, external reference, task completion, and inbound event transactionally.
- The clerk selects the academic year; rejection requires a structured reason plus notes.
- <mark class="revision">A rejection preserves the failed task/event, removes the thesis from the active workflow, publishes the topic again, returns the accepted request to `PENDING`, keeps every request, and notifies every thesis actor with the reason and clerk details.</mark>
- Duplicate confirmations and rejections are ignored; late confirmation after cancellation is a reconciliation item.
- Honors implementation is later. Single-degree and double-degree pools are separate; all double degrees share one per-term pool managed by the designated coordinator.

## 6. Authorization and data scope

Phase 1 must use object-level policies, not only global roles.

- Teacher: manages topics they own and decides requests for their topics.
- Student: sees <mark class="revision">published</mark> topics for their enrolled degree; a double-degree student sees only DDST topics for that double degree and no base-degree topics.
- Approver: sees and accepts the thesis they own as advisor or tutor.
- Co-advisor: read-only topic/thesis visibility; no decisions, acceptances, evaluations, or mutations.
- Vice-dean: decides topic confidentiality requests before opening; does not have a separate DDST approval action.
- Clerk: `CLERK_ADMIN` and `CLERK_PLAIN` view and complete normal registrar tasks. Neither role has hidden topic or thesis decisions or an in-place correction for a rejected inscription.
- Double-degree coordinator: uses the existing `DEGREE_COORDINATOR` scopes, including double-degree IDs; honors actions remain later work.
- Superuser: full access through audited commands, constrained by domain invariants; only superusers may change the global topic-inactivity setting.
- `CLERK_ADMIN`: may read the topic-inactivity setting; cannot change it.

Proposed permission families:

```text
TOPIC_READ, TOPIC_WRITE, TOPIC_REQUEST, TOPIC_DECIDE
THESIS_READ, THESIS_ACCEPT
CONFIDENTIALITY_REQUEST, CONFIDENTIALITY_DECIDE
REGISTRAR_TASK_READ, REGISTRAR_TASK_COMPLETE, REGISTRAR_EVENT_APPLY
FOUNDATION_SETTINGS_READ, FOUNDATION_SETTINGS_WRITE   # existing; inactivity setting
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
POST /topic-requests/{id}/withdraw
POST /topic-requests/{id}/accept
POST /topic-requests/{id}/reject

GET /theses/{id}
POST /theses/{id}/agreement/accept
POST /theses/{id}/reject

GET /registrar/tasks
POST /registrar/tasks/{id}/complete   # records outcome, external reference, and inbound event

GET /admin/settings
PUT /admin/settings/topic-inactivity  # SUPERUSER only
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
- A confidential topic cannot become `OPEN` without vice-dean approval of one of the three fixed reasons and a written justification.
- Students see confidentiality status before requesting.
- A modality B topic cannot become `OPEN` without an existing `ExternalPerson` external advisor.
- Assignment snapshots the chosen degree, base degrees, credits, title, abstract, modality, areas, source topic, external advisor, and supervisors.
- The thesis keeps its source-topic reference but does not read live topic data.
- <mark class="revision">A thesis is `AGREED` only after the owner acceptance recorded at request acceptance and the student's authenticated acceptance.</mark>
- <mark class="revision">Rejecting a draft thesis deletes it, marks the accepted request `REJECTED`, returns the topic to `OPEN`, and leaves other pending requests available.</mark>
- <mark class="revision">Registrar rejection removes the thesis from the active workflow, returns the topic to `OPEN`, keeps all requests with the accepted request `PENDING`, and notifies every thesis actor with the reason and clerk details.</mark>
- A thesis is `INSCRIBED` only after a registrar confirmation event.
- Registrar tasks and events are idempotent; duplicate confirmation cannot create a second inscription.
- Only `SUPERUSER` may change the global inactivity setting.
- An `OPEN` topic with no request for the configured number of terms returns to `DRAFT`; it is never deleted or automatically reopened.
- A degree/base-degree disable cancels requests and non-inscribed theses; it never hard-deletes history.
- Disabling an `OPEN` topic cancels its pending requests and returns the topic to `DRAFT`.
- Only topics without an inscribed thesis return to `DRAFT`.
- Inscribed theses and their assigned topics are preserved.
- Re-enabling a degree or base degree does not automatically re-open topics, requests, or double degrees.
- Every state change is audited and every notification is written to the outbox in the same transaction.

## 9. UI

- **Teacher:** My topics, create/edit `DRAFT`, choose offered degrees, confidentiality request, modality B external-advisor selection, <mark class="revision">publish/disable</mark>, request inbox. <mark class="revision">Accepting a request records the owner agreement acceptance; no separate agreement-review action remains.</mark> No DDST approval action.
- **Student:** <mark class="revision">Published</mark> topics for the enrolled degree; DDST topics for a double degree; confidentiality status before request; my requests with <mark class="revision">withdrawal of a pending request</mark>; thesis `DRAFT`, <mark class="revision">agreement acceptance or rejection of the draft</mark>, pending registrar, and inscribed states.
- **Vice-dean:** Confidentiality queue and written justification before topic opening.
- **Clerk:** Registrar task inbox, outcome recording, external reference, rejection reason, and visible rejection state. Both clerk roles handle normal tasks; a rejected process restarts from the topic.
- **Co-advisor:** Read-only topic/thesis view and notification history; no lifecycle actions.
- **Coordinator:** Degree coordinator scopes can include double degrees. Honors screens are not part of Phase 1.
- **Administration:** Single/double degree management, immutable base links, credits, teacher-degree membership, and a topic-policy page where only `SUPERUSER` can edit the inactivity threshold. `CLERK_ADMIN` may view it read-only.
- Reuse the responsive table, status, drawer, form, empty, loading, forbidden, and error patterns.
- Add Catalan and English copy together, using **doble grau** and **acceptació** terminology.

## 10. Notifications

Use the existing outbox/worker:

- topic opened or returned to draft, including inactivity;
- confidentiality requested or decided;
- topic request received, accepted, or rejected;
- <mark class="revision">draft thesis rejected, deleted, and topic published again;</mark>
- thesis agreed and registrar task created;
- registrar inscription confirmed or rejected;
- thesis inscribed;
- request or thesis cancelled after degree disablement;
- external advisor added to a modality B topic.

No inline email sends. Respect recipient locale and the current outbox retry/dead-letter behavior.

## 11. Testing and acceptance

- Migration tests from `0014` to the new head, including existing degree-credit backfill.
- Double-degree invariants: exactly two bases, same level, single bases, immutable links, computed credits.
- Teacher-union tests for topic ownership, advisor/tutor, internal co-advisor, and committee eligibility snapshots.
- DDST topic-offering tests: one double degree only; no base or other degree.
- Topic state tests: confidentiality reasons/windows, written justification, rejection/withdrawal, disable to draft, re-enable without automatic reopening, and inactivity after two terms.
- Inactivity setting tests: default 2, superuser-only writes, clerk-admin read-only, worker effective on next run, no automatic reopen.
- <mark class="revision">Thesis state tests: `DRAFT` with auto-signed owner acceptance at thesis creation, student acceptance to `AGREED`, registrar task, rejection, confirmation, duplicate confirmation, and cancellation.</mark>
- <mark class="revision">Draft rejection tests: thesis deletion, accepted request marked rejected, same-topic request blocked, topic publication again, and acceptance of another pending request.</mark>
- <mark class="revision">Request withdrawal tests: pending request cancellation, same-topic request blocked, alternative request allowed, and owner notification.</mark>
- <mark class="revision">Registrar rejection tests: thesis removal from the active workflow, topic publication again, all requests retained, accepted request returned to pending, and all-actor notification with reason and details.</mark>
- Modality B tests: external advisor required from existing `ExternalPerson`, no free-text entry, tutor remains approver, snapshot retained.
- Source-topic immutability and base-degree/credit snapshot tests.
- Cancellation tests: requests and non-inscribed theses are voided, never deleted; inscribed theses and assigned topics remain.
- Registrar tests: both clerk roles complete normal tasks, external reference required, rejection preserves the failed task/event and removes the thesis, late event reconciliation.
- Object-level authorization tests for teacher, student, approver, co-advisor, vice-dean, clerk, coordinator, and superuser.
- Frontend tests for catalogue visibility, confidentiality status, acceptance, pending registrar, and disabled actions.
- One end-to-end single-degree path and one DDST path, each through registrar confirmation.
- `make check`, OpenAPI/client freshness, and documentation freshness.

## 12. Deferred to later phases

No Phase 1 policy decisions remain open. These details are intentionally deferred and do not block the Phase 1 schema or workflow:

1. Confidentiality expiry worker, together with public release.
2. Honors UI, quota configuration, and honors decisions.
3. Full registrar integration, CSV exchanges, term enrolment, eligibility, and grade transfer.
4. File attachments for confidentiality evidence and manuscript storage.
5. Terms/calendar policy details beyond the inactivity counter.

The Phase 1 scope remains topics, requests, thesis acceptance, registrar-confirmed inscription, cancellation, and the configuration needed to operate those flows.

## 13. Definition of done

Phase 1 is complete when:

- single-degree and DDST topics can be created, reviewed, opened, requested, and assigned;
- DDST topics are offered only to their double degree;
- modality B topics require an existing external advisor before opening;
- confidentiality uses the three fixed reasons, written justification, and approval before opening;
- <mark class="revision">a thesis starts in `DRAFT` with the owner acceptance recorded at request acceptance, becomes `AGREED` after the student's authenticated acceptance, and becomes `INSCRIBED` only after registrar confirmation;</mark>
- requests and non-inscribed theses are cancelled/voided safely on degree disablement, while inscribed theses and their source topics are preserved;
- double-degree base links and TFE credits remain immutable and snapshotted;
- topic inactivity uses the two-term default, is configurable only by superusers, and never reopens topics automatically;
- registrar tasks/events are idempotent and auditable, with the agreed clerk split;
- object-level authorization and the notification outbox are tested;
- the migration chain works on populated and fresh databases;
- `make check` passes and the architecture, authorization, API, database, and operational documentation reflect the implemented behavior.

Architecture §§7.3, 8.1, and 10.1 currently describe the older local-inscription and confidentiality-at-inscription flow. They must be amended as part of P1.9 before acceptance.
