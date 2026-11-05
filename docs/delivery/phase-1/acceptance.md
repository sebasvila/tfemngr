<div class="revision-legend">

<mark class="revision">New document.</mark> This Phase 1 acceptance record captures the technical evidence at schema head `0019_registrar_inscription`. There is no previous revision.

</div>

# Phase 1 acceptance record

**Date:** 2026-11-04<br />
**Status:** Technical acceptance evidence complete; formal owner sign-off remains the governance item.<br />
**Plan:** [Phase 1 plan](plan.md)<br />
**Architecture:** [Architecture source](../../architecture.md) · render with `make architecture ARCHITECTURE_FORMAT=html\|pdf\|both`

## 1. Scope accepted

Phase 1 covers the implemented topics-and-theses workflow:

- first-class single and double degrees, immutable base links, and computed double-degree credits;
- topic lifecycle with offered-degree validation, optional co-advisor, modality B external advisor, and confidentiality approval before opening;
- student catalogue filtered by enrolled degree, one active request per student, assigned-thesis request blocking, and owner accept/reject;
- draft thesis creation with immutable source-topic, degree/base/credit, content, and supervisor snapshots;
- separate authenticated student and approver agreement acceptance;
- registrar tasks, structured outcomes, idempotent confirmation, rejection, correction, and reconciliation handling;
- degree/base-degree disable cascade and topic inactivity policy;
- role-specific teacher, student, vice-dean, clerk, co-advisor, and administration screens;
- transactional outbox notifications for the Phase 1 transitions.

Enrolment, committees, scheduling, manuscripts, defence, results, honors, retention, and full registrar exchange remain later phases.

## 2. Technical evidence

| Check | Result |
|---|---|
| Backend suite | <mark class="revision">123</mark> tests passing |
| Frontend suite | <mark class="revision">72</mark> tests passing |
| Static checks | Ruff, mypy, ESLint, and TypeScript passing |
| Build | Vite production build passing |
| API contract | OpenAPI document and generated TypeScript client current |
| Schema | Fresh migration reaches `0019_registrar_inscription`; populated `0014` upgrade reaches the same head |
| Architecture | Source renders successfully to `build/architecture.html` and `build/architecture.pdf` |
| Domain flows | Single-degree and DDST API flows reach registrar confirmation; topic, agreement, registrar, disable, and inactivity paths covered |
| Authorization | Phase 1 role matrix and object-level teacher/student/co-advisor/vice-dean/clerk tests |
| Notifications | Outbox events asserted for topic, co-advisor, request, agreement, and registrar transitions |
| Registrar idempotency | Duplicate confirmation/rejection, rejection, correction, and access tests |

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
