<div class="revision-legend">

<mark class="revision">New document.</mark> This Phase 1 acceptance record captures the technical evidence at schema head `0020_topic_request_closed_reason`. There is no previous revision.

<mark class="revision">Revised 2026-11-05: updated test counts, recorded the owner auto-signing, co-advisor and external-advisor publication notices, and other-requester assignment notices, and adopted **Published / Publicat** as the user-facing label for the `OPEN` topic state in the UI and notification emails.</mark>

<mark class="revision">Further amended 2026-11-05: the owner acceptance uses the thesis creation timestamp; a student rejection deletes the draft thesis, marks the accepted request rejected, publishes the topic again, and leaves other pending requests available. Registrar rejection removes the thesis from the active workflow, keeps all requests, publishes the topic again, and notifies every thesis actor with the reason and clerk details. Students can withdraw pending requests.</mark>

<mark class="revision">Revised 2026-11-14: Phase 1 is recorded as technically complete and considered finished for Phase 2 planning. The final local gate counts are refreshed and the three visual checks are recorded. Formal owner and reviewer signatures remain pending governance items.</mark>

</div>

# Phase 1 acceptance record

**Date:** <mark class="revision">2026-11-05</mark><br />
**Status:** Technical acceptance evidence complete; formal owner sign-off remains the governance item.<br />
**Phase status:** <mark class="revision">Technically complete; considered finished for Phase 2 planning on 2026-11-14. The [Phase 2 planning brief](../phase-2/planning-brief.md) carries the open items.</mark><br />
**Plan:** [Phase 1 plan](plan.md)<br />
**Architecture:** [Architecture source](../../architecture.md) · render with `make architecture ARCHITECTURE_FORMAT=html\|pdf\|both`

## 1. Scope accepted

Phase 1 covers the implemented topics-and-theses workflow:

- first-class single and double degrees, immutable base links, and computed double-degree credits;
- topic lifecycle with offered-degree validation, optional co-advisor, modality B external advisor, and confidentiality approval before opening;
- student catalogue filtered by enrolled degree, one active request per student, assigned-thesis request blocking, and owner accept/reject;
- draft thesis creation with immutable source-topic, degree/base/credit, content, and supervisor snapshots;
- <mark class="revision">owner agreement acceptance recorded automatically at thesis creation, with only the student's separate authenticated acceptance remaining;</mark>
- <mark class="revision">student rejection of a draft thesis deletes the thesis, marks the accepted request rejected so the same topic cannot be requested again, publishes the topic again, and leaves other pending requests available;</mark>
- <mark class="revision">student withdrawal of a pending request before the owner decides; assignment closes competing requests so those students can apply elsewhere, and a failed assignment reopens the topic and lets them reapply;</mark>
- <mark class="revision">registrar rejection removes the thesis from the active workflow, keeps all requests, publishes the topic again, and notifies every thesis actor with the reason and clerk details;</mark>
- registrar tasks, structured outcomes, idempotent confirmation, rejection, restart-from-topic, visible denial trace on the cancelled thesis, and reconciliation handling;
- degree/base-degree disable cascade and topic inactivity policy;
- role-specific teacher, student, vice-dean, clerk, co-advisor, and administration screens;
- <mark class="revision">teacher request inbox grouped by topic, and a student request table with explicit thesis state and a direct draft-acceptance action;</mark>
- <mark class="revision">read-only TFE overview for teachers, separate vice-dean thesis oversight, and counterpart contact emails without bulk email exposure;</mark>
- <mark class="revision">thesis detail for every non-student reader in four blocks: state, title and abstract, academic facts, and registered stamps;</mark>
- <mark class="revision">a student-only **My thesis / El meu TFE** workspace with a process diagram, the current next action, known dates, and a detail tab without the state card;</mark>
- transactional outbox notifications for the Phase 1 transitions.

Enrolment, committees, scheduling, manuscripts, defence, results, honors, retention, and full registrar exchange remain later phases.

## 2. Technical evidence

| Check | Result |
|---|---|
| Backend suite | <mark class="revision">168</mark> tests passing; one PostgreSQL test skipped |
| Frontend suite | <mark class="revision">239</mark> tests passing |
| Visual regression | <mark class="revision">19 checks passing; three project-specific skips</mark> |
| Static checks | Ruff, mypy, ESLint, and TypeScript passing |
| Build | Vite production build passing |
| API contract | OpenAPI document and generated TypeScript client current |
| Schema | Fresh migration reaches `0020_topic_request_closed_reason`; populated `0014` upgrade reaches the same head |
| Architecture | Source renders successfully to `build/architecture.html` and `build/architecture.pdf` |
| Domain flows | <mark class="revision">Single-degree and DDST API flows reach registrar confirmation; topic, request withdrawal, agreement, draft rejection, registrar rejection, disable, and inactivity paths covered.</mark> |
| Authorization | Phase 1 role matrix and object-level teacher/student/co-advisor/vice-dean/clerk tests |
| Notifications | <mark class="revision">Outbox events assert topic-publication notices to co-advisors and external advisors, the assigned-to-another-student notice, owner auto-signing, request withdrawal, draft rejection, and registrar rejection with reason and details to all thesis actors.</mark> |
| Registrar idempotency | Duplicate confirmation/rejection, rejection, restart-from-topic, and access tests |

Run the local gate with:

```bash
make check
make architecture-html   # when documentation changes
```

## 3. Deferred items

The following are explicitly outside this acceptance and do not block Phase 1:

1. confidentiality expiry worker and public release;
2. honors UI, quota configuration, and decisions;
3. full registrar integration, CSV exchanges, term enrolment, eligibility, and grade transfer;
4. file attachments and manuscript storage;
5. detailed term/calendar policy beyond the inactivity counter.

## 4. Handoff notes

- Keep `docs/architecture.md` as the source of truth and render the HTML into `build/architecture.html` when the architecture changes.
- Rebuild `build/architecture.pdf` only when requested.
- The running Compose stack must be migrated and the web image rebuilt with `make up` after this head.
- Preserve the Phase 0 audit and outbox guarantees for every later domain transition.
