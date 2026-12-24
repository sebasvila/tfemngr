# Architecture Proposal — Degree and Master Thesis Management System

**Status:** Implemented through Phase 2; later-phase sections remain proposals<br />
**Date:** <mark class="revision">2026-12-24</mark><br />
**Requirements:** [application.orig.md](./product/source/application.orig.md)<br />
**Revision notes:** <mark class="revision">The latest content revision records the implemented teacher TFE duty agenda and authenticated iCalendar export from Amendment 003: the confirmed teacher-duty scope and two-tab `/my-defence` page with direct rail access and past marking, persisted per-defence calendar event identity and monotonic revision with bounded participant tombstones (`0047_defence_calendar_agenda`), and deterministic RFC 5545 export with ETag/304 and no subscription, feed, or capability URL.</mark>

**Revision history.** Only the latest content revision is highlighted in the body; the table below is the complete record.

| # | Date | Change set | Commit |
|---|---|---|---|
| 37 | 2026-12-24 | Implemented the Amendment 003 teacher TFE duty agenda and idempotent iCalendar export: confirmed teacher-duty scope, upcoming plus past 30 days with explicit past marking, two-tab `/my-defence` page and direct rail **Agenda** entry, persisted per-defence event key/revision migration `0047_defence_calendar_agenda`, deterministic RFC 5545 serialization with school-timezone/DST handling, ETag/304, bounded cancellation/removal tombstones, and authenticated download only. | — |
| 36 | 2026-12-19 | Resolved Phase 3 D7 details: no new standalone upload/deadline load benchmark; 320-thesis small synthetic-file/metadata fixture, targeted per-file-limit tests and baseline-derived thresholds; no formal human walk requirement; mandatory automated thesis-upload concurrency tests covering version/replacement races, retries/dedupe, upload vs approval/deadline expiry, failure/orphan cleanup, validation bounds, and SQLite/PostgreSQL coverage. | — |
| 35 | 2026-12-19 | Accepted Phase 3 D7 verification scope: extended fixture/volume scenarios, snapshot/time-control probes without an evaluation clock, bounded-read/query-count tests, storage/deadline durability/concurrency/failure-injection and backup/restore coverage, visual checks, optional human role walk. | — |
| 34 | 2026-12-19 | Recorded D6 direction: evaluation-time/training proposal kept outside all current phases; future dev/test-only instance-wide CLI-only forward-only evaluation-time constraints recorded; infrastructure remains on real clocks. | — |
| 33 | 2026-12-19 | Resolved Phase 3 D5 details: CANCELLED attempts no new automatic flag with existing flags visible; immediate expiry cancellation of provisional/firm ordinary appointments, blocked ordinary scheduling, scheduling-run exclusion, preserved committee reuse, consolidated notification; explicit owner-approved bounded dry-run/audited backfill for pre-Phase-3 past-deadline attempts. | — |
| 32 | 2026-12-19 | Accepted Phase 3 D5 deadline/worker defaults: ordinary deadline expiry with reason/timestamp/audit/notification and deadline-instant `additional_call_eligible_at`; approved attempts hide additional call; appointment/committee reconciliation; serialized approval/expiry and bounded idempotent worker; calendar/process use `additional_call_eligible_at`; additional-call deadline expiry without new flag. | — |
| 31 | 2026-12-19 | Added exceptional Academic Administration approval: VICEDEAN-only reasoned/audited checks/rubric/approval path with reuse of valid records, post-deadline and EXPIRED approval until a later attempt exists, same freeze/lock/dossier effects, and post-deadline eligibility/appointment reconciliation. | — |
| 30 | 2026-12-19 | Resolved Phase 3 D4 policy details: approver-only affirmative passed/no-issue check declarations with optional notes required before approval; clerk denial for check recording and stale/abandoned review intervention or override. | — |
| 29 | 2026-12-19 | Accepted Phase 3 D4 approval, dossier, and visibility defaults: approver identity, check/evaluation prerequisites, binary approve-or-leave-unapproved without negative decision or change-request flow, dossier composition and current-committee access from approval, replacement access history, privacy visibility, and notification/reminder policy. | — |
| 28 | 2026-12-19 | Resolved Phase 3 D3 access/limit details: superseded-version download authorization, no hard version-count cap, warning-based aggregate budgets, and no automatic version deletion. | — |
| 27 | 2026-12-19 | Accepted the Phase 3 D3 details: submission version/file validation and storage policy, approved-submission lock, active-version-only declarations, validation failures creating no active version, and deferred archive/AV scanning behind the validation port. | — |
| 26 | 2026-12-19 | Applied the simplified submission lock: once a submission version is approved for defence, no other version can be uploaded; fresh review applies only before approval and no approval reversal/reopen exists in Phase 3. | — |
| 25 | 2026-12-19 | Recorded resolved D2 details: full versioned scheme/rubric/dimension structure with advisor-only active data and admin API+UI; mandatory advisor evaluation draft/freeze and fresh per-version review; immutable private notice after approval. | — |
| 24 | 2026-12-19 | Accepted the Phase 3 D2 boundary: minimal versioned advisor rubric/evaluation foundation only; committee rubrics, final calculation, result consolidation, honors, and public results remain Phase 4. | — |
| 23 | 2026-12-19 | Recorded resolved D1 details: one `TermEnrolment` across calls, ACTIVE/terminal statuses, separate `ThesisTermOutcome` with optional link, Phase 3 hook-only post-defence boundary, and `CLERK_ADMIN`/`SUPERUSER` single-actor corrections. | — |
| 22 | 2026-12-19 | Accepted the Phase 3 D1 model: `TermEnrolment` aggregate, call-level `ThesisAttempt` children, global one-active-term-enrolment invariant, terminal slot release, and enrolment removal/replacement lifecycle corrections. | — |
| 21 | 2026-12-19 | Recorded that plagiarism and format checks are approver declarations only, with no supporting evidence upload or external reference required or stored. | — |
| 20 | 2026-12-19 | Unified deadline terminology as **submission deadline** and recorded that a thesis is formally submitted for defence only after upload and approval before that deadline. | — |
| 19 | 2026-12-19 | Recorded the Phase 3 owner direction for submission approval: binary approval without request-changes workflow or state, private change feedback, and revised versions before approval and the deadline. | — |
| 18 | 2026-12-17 | Advanced implementation status through Phase 2; replaced `ThesisEnrolment` with `ThesisAttempt` and `ThesisTermOutcome`; removed double-degree base snapshots; reflected Phase 2 registrar, eligibility/enrolment, committee, scheduling, API, authorization, and schema-head behaviour. | — |
| 17 | 2026-11-30 | Added administrator-only eligibility and inscription correction windows, audited uninscription with a new inscription task, and the `THESIS_INSCRIPTION_CORRECTED` event. | — |
| 16 | 2026-11-30 | Made official eligibility a standing thesis decision with no term scope; added `eligibility-v2`, the call-close gate for ordinary enrolment, and privileged manual enrolment with implied eligibility. | — |
| 15 | 2026-11-29 | Aligned the registrar bridge with the candidate → external action → consignation model: one Registrar actions UI resource for initial facts and corrections, optional candidate CSV prefills, bulk inscription over existing tasks, and singular-only corrections. | `b68f918` |
| 14 | 2026-11-18 | Reconciled `NP` authority with the evaluation-results guide: the responsible evaluator or the Academic Administration in an exceptional *sua sponte* case may record `NP`; non-attendance is one possible basis. | `56e6598` |
| 13 | 2026-11-17 | Attempts are created only by confirmed enrolment; removed `PLANNED` and the no-enrolment cancellation path; clarified late ordinary creation and same-call re-enrolment correction. | `Pending` |
| 12 | 2026-11-17 | Reconciled evaluation-result terminology: final evaluation values, the `NP`/`unrecorded` distinction, MH as a qualifier, split attempt/result states, the result-outcome projection, approved-for-defence wording, term as a logical grouping, and no thesis reuse after failure. | `Pending` |
| 11 | 2026-11-13 | TFE overview becomes a management view for vice-deans, degree coordinators with exact degree scopes, and staff; it separates open topics from current theses and removes plain-teacher access. API and coordinator portal updated. Documentation link correction. | `cb77a1a`, `00e38b6` |
| 10 | 2026-11-08 | Student My thesis workspace API row: `GET /my-thesis` returns the student's current thesis or null. | `29a14ff` |
| 9 | 2026-11-07 | Phase 1 human-testing amendments: competing request closure, embargo-window visibility, read-only TFE overview and counterpart contact emails, registrar denial trace, student degree display, removal of in-place registrar correction, and confidentiality/embargo presentation. | `5cf773b`, `20efabd`, `fcf9e34`, `1959ebf`, `05eabee`, `8895352` |
| 8 | 2026-11-05 | Thesis agreement and rejection workflows refined; ER model split into domain clusters with UML multiplicity. | `2bf3360`, `64f304a` |
| 7 | 2026-11-04 | Topic request blocking after assignment; degree, co-advisor, and student thesis edge cases; actor-silent notification policy; Phase 1 quality and documentation. | `0d19b99`, `4f3ffee`, `2954e87`, `f778ee0` |
| 6 | 2026-11-01 | Phase 0 identity and access improvements. | `27c0575` |
| 5 | 2026-10-31 | Documentation reorganized into guides, delivery, product, and design. | `5676dd5` |
| 4 | 2026-10-29 | Teacher role renamed and staff localized as PAS; person-centric user management model. | `d91e5fc`, `6a8124e` |
| 3 | 2026-10-28 | OficinaTFE style and global clerk MFA policy. | `b0c1e90` |
| 2 | 2026-10-27 | Shared Person identity amendment. | `aaaa76a` |
| 1 | 2026-10-26 | New document: initial Phase 0 foundation. | `6ab8175` |

## 1. Executive summary

Build the system as a **modular monolith**:

- a React single-page application with role-specific portals;
- a FastAPI backend organized around explicit business modules;
- a separate background worker for email, reminders, registrar tasks, scheduling, retention, and KPI refreshes;
- SQLite as the initial database, used with a strict single-writer discipline and portable repositories;
- durable local manuscript storage behind a storage port.

The central domain concepts are **ThesisTopic**, **Thesis**, **TermEnrolment**, **ThesisAttempt**, **DefenceCall**, **Committee**, **DefenceAct**, **EvaluationScheme**, and **Result**. Thesis, attempt, topic, confidentiality, and committee lifecycles are modelled as explicit state machines with enforceable invariants. Academic policies—deadlines, committee rules, rubrics, grade weights, honors quotas, topic inactivity, and retention—are versioned and snapshotted so historical results remain reproducible.

All side effects use a **transactional outbox**. Email is never sent inside a database transaction, and registrar work is never implied by a database write. The registrar integration is a durable, human-operated **task/event bus**. The application prepares candidates, clerks prepare the external act, and consignations arrive through the Registrar actions resource or a versioned CSV transport. A future direct integration can replace those transports without changing the domain model.

SQLite is a reasonable initial database for a single-school workload if the system keeps transactions short, uses WAL mode, runs one API process and one worker, and keeps the schema and repositories portable. The requirement explicitly allows PostgreSQL to replace SQLite when that improves development or operations, so the architecture treats SQLite as the initial deployment baseline and keeps the replacement path low-friction rather than treating a database move as a rewrite. The expected ceiling is **320 theses per academic year**, with roughly **224 concentrated in the second term's first call**; that is comfortably within SQLite's capacity. The demanding moment is last-minute submission traffic, so manuscript uploads are treated as critical, durable writes rather than ordinary form submissions. The public thesis directory and the teacher service statistics are read models, not a reason to expose transactional tables directly.

## 2. Scope, assumptions, and drivers

### 2.1 In scope

- Durable thesis topic catalogue, multi-degree offering, requests, acceptance/rejection, agreement, and inscription.
- Thesis enrolment eligibility and confirmed enrolment attempts backed by registrar events, with term inscription and call submission deadlines.
- Committee appointment, online committee replacement, defence scheduling with rooms and slots, and committee-member lifecycle.
- Manuscript submission, plagiarism/format checks, approver review (advisor or tutor), and distribution.
- Advisor and committee evaluation schemes, rubrics, incidence minutes, results, honors, and final evaluation values including `NP`.
- Confidentiality requests, vice-dean approval, confidentiality windows, and public release of finished theses.
- Ordinary and additional defence calls.
- Email notifications and deadline reminders, including configured external-advisor notifications.
- Bidirectional, human-mediated communication with registrar applications, including batch student/teacher onboarding.
- Public thesis information, internal KPIs, and teacher service/attendance/incompatibility statistics.
- Moderate retention with verified archive extracts before expunge.
- Privileged corrections with invariant enforcement and audit.

### 2.2 Out of scope

- Appeals and other unstandard procedures, except incidence minutes inside a defence act.
- Direct system-to-system integration with registrar applications.
- Enrolment, payment, and official academic-record ownership; the registrar remains the system of record.
- Thesis modalities other than A and B.
- Multi-tenancy; this is a single-school application.
- Interactive access for external persons; they are recorded as annotations and, where configured, may receive specific emails.
- Intellectual-property ownership or exploitation; confidentiality is an administrative restriction, not an IP decision.
- Evaluation-time simulation, training/future-state previews, session-scoped time, and production clock overrides remain outside all current phases; the pending evaluation-time proposal is not adopted. Any future dev/test-only instance-wide evaluation time must use a CLI-only persisted forward-monotonic setting shared by API and worker domain predicates while sessions, tokens, TOTP, outbox/leases, retries, rate limits, retention, maintenance, backups, metrics, UUIDv7, and model/audit timestamps stay on real system/monotonic clocks.

### 2.3 Assumptions

- One school, one deployment, and a small operations team.
- The school has one official timezone; academic deadlines are expressed in that timezone but stored as exact UTC instants.
- Thesis topics are durable offerings independent of academic year or term. They are offered to one or more degrees, usually produce one thesis, and are disabled rather than deleted.
- The registrar interface is operated by clerks through one **Registrar actions** UI resource per thesis and a separate bulk CSV transport. Eligibility, enrolment, inscription outcomes, and people onboarding use versioned CSV files; eligibility and enrolment candidate downloads are optional prefills, not import prerequisites. Corrections are singular operations. No direct API is required initially.
- Email is an official communication channel, not a marketing channel, and is relayed through the university's Google Education mail service. Users cannot opt out of notifications; external advisors may receive a configured subset.
- Authentication starts with local identities. Students and teachers are pre-provisioned from registrar data and activate through their corporate email; the corporate `UserId` is their login identifier. Staff accounts are managed in the application. A corporate identity provider is expected later.
- The user interface is available in Catalan and English; code and internal identifiers are English.
- File submission is critical data. The manuscript is a mandatory PDF, the auxiliary file is optional, and the storage budgets are about 40 GB for manuscripts and 60 GB for auxiliary material.
- Finished theses are public by default unless an approved, unexpired confidentiality decision applies.
- External persons can be thesis advisors in modality B; they have no account and never authenticate.

### 2.4 Quality attributes

| Attribute | Why it matters | Architectural response |
|---|---|---|
| Correctness | Committee rules, grades, honors, and deadlines have legal/academic consequences. | Explicit domain model, state machines, invariant checks, database constraints, property-based tests. |
| Reliability | Deadline periods are peak periods; lost emails, lost manuscripts, or registrar tasks cause real harm. | Transactional outbox, idempotent workers, retries, dead-letter queues, durable upload path with checksums and backups, operational dashboards. |
| Privacy | Manuscripts, private notices, evaluations, confidentiality files, and personal data are sensitive, while committee members need the defence dossier after approval and the released evaluations after the act. | Relationship-based authorization, phase-aware evaluation visibility, least privilege, access logging, restricted file delivery, public/private projections. |
| Confidentiality | Confidential theses need a time-bounded, auditable restriction and later public release. | Vice-dean approval, closed reasons with fixed windows, expiry job, restricted files, public-status projection. |
| Auditability | Staff must explain who changed what and why, including replacements and expunges. | Command-oriented use cases, append-only audit log, versioned entities, policy snapshots, archive manifests. |
| Scheduling | Committee and defence appointments must satisfy room, slot, supervisor, and service constraints. | Explicit batch scheduling model, constraint checks, diagnostics, manual intervention, online replacement solver. |
| Retention | Historical detail is kept for a moderate window, then exported and expunged. | Retention policy, verified archive extract, controlled expunge job, longer-lived service records. |
| Evolvability | Academic rules and integrations will change. | Modules with clear boundaries, versioned policies, adapter ports for identity, email, storage, and registrar systems. |
| Operability | A small team must run the system. | Single deployable unit, boring infrastructure, health checks, backups, runbooks. |
| Performance | Batch committee assignment and deadline traffic must remain responsive at the 320-thesis annual ceiling. | Short transactions, in-memory planning, read models for KPIs, modest caching, queued uploads. |
| Usability | Users currently get lost in a complex procedure. | Role-specific dashboards, clear next actions, deadline visibility, guided forms. |

### 2.5 Capacity baseline

| Dimension | Expected | Architectural implication |
|---|---|---|
| Theses | At most 320 per academic year; about 70% (roughly 224) in the second term's first call. | SQLite and a single worker are sufficient; the peak is a scheduling and last-minute upload problem, not a database-scale problem. |
| Email | 10–20 messages per thesis, or roughly 3,200–6,400 per year, plus configured external-advisor messages. | Queue emails in the outbox; the university Google Education quotas are standard, but deadline bursts still require rate-aware sending. |
| Public KPI traffic | At most about 20 requests per day. | A cached read model is more than enough; no separate analytics store is needed. |
| Public directory | Current-term thesis metadata plus finished public theses; traffic volume is not specified. | Serve from a cached public projection; never query transactional tables directly. |
| Submission files | Critical data, with traffic concentrated near the deadline. | Durable uploads, checksums, versioning, retries, backups, and integrity checks are mandatory. |
| Storage | About 40 GB of manuscripts and 60 GB of auxiliary files, plus previous versions, public copies, and backups. | Plan a local volume with headroom, monitor usage, and keep file storage and database backups consistent. |
| Committee runs | Up to roughly 224 attempts in one peak term. | Generate and persist proposals in one batch, with a deterministic solver and a clerk-visible infeasibility report. |
| Defence scheduling | Up to roughly 224 appointments in a peak call, with rooms, slots, supervisor conflicts, and consecutive-service limits. | Batch scheduler per call, explicit constraints, diagnostics, and manual intervention for exceptions. |

Peak concurrency is not specified. The design assumes the 224 peak-term submissions may arrive in a short window, so uploads are streamed and queued rather than held in memory or written inside long database transactions.

## 3. Decisions at a glance

| ID | Decision | Rationale | Main consequence |
|---|---|---|---|
| A1 | Modular monolith, not microservices | One school, one team, one database; distributed transactions and operations would add cost without benefit. | Modules must enforce boundaries in code; reporting may use read models. |
| A2 | React SPA + versioned FastAPI API | Required stack; clean separation between UI and domain; generated API client. | API becomes a product with an OpenAPI contract. |
| A3 | SQLite with WAL, one API process, one worker, behind portable repositories | SQLite is the initial database; it is sufficient for at most 320 theses per year and roughly 224 in the peak term when writes are short and serialized. The requirement allows PostgreSQL to replace it when that improves development or operations. | No horizontal write scaling; PostgreSQL is a first-class replacement, and schema/query portability is enforced. |
| A4 | Transactional outbox for side effects | Emails and registrar tasks must not be lost or sent on rolled-back transactions. | At-least-once delivery with idempotent handlers and dedupe keys. |
| A5 | Registrar integration as a durable human-operated bus | Requirement forbids direct integration now, but future integration must be feasible. | Outbound tasks and inbound events share stable contracts; the clerk console is replaceable. |
| A6 | Invariants enforced in domain services and supported by database constraints | Some rules span multiple rows and cannot be expressed as simple constraints. | No direct table edits; all writes go through use cases. |
| A7 | Versioned policy snapshots | Rules, weights, and quotas change over time; old results must remain explainable. | Results and committees store the policy version used. |
| A8 | Local accounts first, behind an identity port; corporate OIDC later | The requirement starts with local identities, while a corporate identity provider is a probable future integration. | Argon2id password storage, activation and reset flows, server-side sessions; OIDC becomes an adapter rather than a rewrite. |
| A9 | Local file storage behind a port | Simple initial deployment; object storage can replace it later. | Files are streamed through authorized API endpoints, not served from a public directory. |
| A10 | UTC storage, injectable clock, explicit term calendar | Deadline and timezone bugs are costly and hard to test. | Domain logic never calls the system clock directly. |
| A11 | University Google Education SMTP adapter behind an email port | Gmail is the stated relay; provider details and limits should not leak into domain code. | Monitor quotas and deliverability; a university email API can replace the adapter later. |
| A12 | Versioned CSV for bulk registrar exchange | Clerks need a practical way to move hundreds of records between applications. | CSV import and export require headers, stable external IDs, validation, idempotent apply, and row-level error reports. A batch is transport, not a task; candidate downloads are optional prefills. |
| A13 | Topics are durable, term-independent, multi-degree offerings | The requirement defines topics as specific thesis offers with their own lifecycle, not per-term catalogue rows. | Topic–degree join table, owner-teaching validation, inactivity disablement, and snapshotting into the thesis. |
| A14 | Separate evaluation schemes for undergraduate and master degrees | Each level has two distinct rubrics and may have different weights; historical results must remain explainable. | Versioned `EvaluationScheme` with advisor rubric, committee rubric, dimensions, and global weights. |
| A15 | Confidentiality is a vice-dean-approved, time-bounded topic state | Students must know the status before requesting; approval is required before the topic opens, and the window later affects public release. | Closed reason set, written justification, pre-open approval gate, stored window, and a deferred expiry/public-release worker. |
| A16 | Defence scheduling is an OR-Tools CP-SAT batch optimisation with manual exception handling | Rooms, slots, committees, supervisors, and consecutive-service limits interact globally; OR-Tools is a proven fit for the bulk appointment problem. | `SchedulingRun` per call; planner port, explicit constraints, solver status/diagnostics, and provisional-to-firm appointments. |
| A17 | Committee replacement uses an online solver | Replacement is an exception that must be resolved quickly, not by re-running the full batch. | Single-thesis candidate search, mandatory reason, full revalidation, audited history, notifications. |
| A18 | Superuser plus scoped operational roles | The first user is a superuser; clerks and teachers have distinct capabilities. | `SUPERUSER`, clerk `CLERK_ADMIN/CLERK_PLAIN`, teacher `TEACHER`, school-wide `VICEDEAN`, and degree-scoped `DEGREE_COORDINATOR` assignments. |
| A19 | Public information and teacher statistics are read models | The public directory and service lists must never expose transactional or private data. | Cached projections, explicit field allow-lists, confidentiality filtering, and teacher-only endpoints. |
| A20 | Corporate login ID with a canonical person record | `UserId` is the stable login identifier shared with corporate services; email remains the unique corporate contact address. | A shared `person` record stores name, surname, email, and optional ID card; `auth_user` stores `login_id`, credentials, and a one-to-one person link. Existing accounts and profiles receive a merge/backfill migration. |

## 4. System context

```mermaid
flowchart LR
    Student([Student])
    Teacher([Teacher<br/>VICEDEAN / TEACHER])
    Clerk([Clerk<br/>CLERK_ADMIN / CLERK_PLAIN])
    Coordinator([Degree coordinator<br/>scoped teacher])
    ViceDean([Vice-dean<br/>school-wide teacher])
    Superuser([Superuser])
    Public([Public])

    SPA[React SPA<br/>role-based portals]
    API[FastAPI application]
    Worker[Background worker]
    DB[(SQLite)]
    Files[(Manuscript storage)]
    SMTP[Google Education SMTP]
    CorporateIdP[Corporate identity provider<br/>future]
    Registrar[Registrar applications]

    Student --> SPA
    Teacher --> SPA
    Clerk --> SPA
    Coordinator --> SPA
    ViceDean --> SPA
    Superuser --> SPA
    Public --> SPA

    SPA -->|HTTPS / JSON| API
    API --> DB
    API --> Files
    Worker --> DB
    Worker --> SMTP
    API -.->|future OIDC| CorporateIdP
    Clerk -->|manual steps and data entry| Registrar
    Registrar -.->|events and results reflected by clerk| Clerk
```

The important boundary is the bottom right: **the application never talks to registrar systems directly**. The clerk is the transport. The application makes the work explicit, durable, and auditable through its console. Authentication is local in the first release, behind an identity port; the dashed corporate identity provider is the expected future adapter. Outbound email leaves through the university's Google Education mail service. A superuser bootstraps the system; clerks and teachers operate through their scoped roles; the public sees only the public directory and KPIs.

## 5. Runtime and deployment architecture

### 5.1 Containers

| Container | Responsibility | Scaling |
|---|---|---|
| React SPA | Role-specific UI, forms, dashboards, clerk console, public thesis directory. | Static files behind the reverse proxy. |
| FastAPI API | Authentication, authorization, use cases, REST/OpenAPI, file streaming. | One process initially. |
| Background worker | Outbox dispatch, email delivery, reminders, committee batch runs, defence scheduling, topic inactivity, confidentiality expiry, retention, KPI refresh, reconciliation. | One process; DB-backed job claims. |
| SQLite (initial) | Transactional data, audit, outbox, registrar tasks/events, projection tables. | Single writer on local SSD; PostgreSQL is a supported replacement. |
| File storage | Durable storage for manuscripts, auxiliary files, confidentiality evidence, public files, and archive extracts. | Local volume behind a storage port. |
| Reverse proxy | TLS, static SPA files, API routing, security headers. | Caddy or Nginx. |
| Google Education SMTP | Outbound email through the university Google Education account. | Provider service; standard quotas and daily limits apply. |
| Local authentication | Local accounts, password hashing, sessions, and role assignments inside the API. | Future corporate OIDC is an adapter behind the same identity port. |

### 5.2 Why this shape

- **Modular monolith instead of services.** The domain is highly interconnected: committees depend on teachers, theses, terms, and enrolment; results depend on submissions and policies. A single transactional boundary is an advantage. Microservices would introduce distributed consistency problems for little gain.
- **Separate worker instead of sending side effects inline.** Email and registrar tasks must survive process restarts. The worker also provides one place for retries, dead letters, and operational visibility.
- **SPA + API instead of server-rendered pages.** Required stack, and the clerk console and public directory benefit from a clear API boundary. The cost is that the API contract and authorization must be treated seriously.
- **SQLite is the initial deployment baseline, not a domain assumption.** At 320 theses per year, with about 224 in the peak term, SQLite is comfortably adequate. The requirement allows PostgreSQL to replace it when that improves development or operations, so schema, repositories, migrations, and tests are kept portable enough for a low-friction switch; the trigger is not limited to scale.

### 5.3 SQLite operating rules and replacement path

These are non-negotiable for production:

- Enable WAL mode, `foreign_keys=ON`, and a `busy_timeout`.
- Use `synchronous=FULL` for academic-integrity writes; accept the modest write cost.
- Start write transactions with `BEGIN IMMEDIATE` to avoid lock-upgrade surprises.
- Keep transactions short; never perform network I/O (email, HTTP, file upload streaming) inside a transaction.
- Run **one API process** and **one worker process** initially. SQLite supports many readers but only one writer; multiple API workers increase lock contention and complicate job ownership.
- Use optimistic concurrency (`version` columns) for user-facing edits and unique partial indexes for race-prone rules.
- Treat the deadline window as a peak: queue email and upload post-processing, keep writes short, and avoid running committee batches while students are submitting.
- Run migrations with Alembic before starting the new version; the app refuses to start if the schema version is unknown.
- Store the database and uploads on a local SSD volume, never on NFS or a network share.
- Back up the database and the upload volume together, and test restore procedures.

The replacement path is explicit and intended to be low-friction. Move to PostgreSQL if write contention, reporting load, a second school, or operational or development needs make SQLite the constraint. Keep SQLAlchemy models, Alembic migrations, and repositories portable; avoid SQLite-only SQL outside the SQLite adapter and migrations (for example `rowid`, `INSERT OR REPLACE`, or backend-specific date/UUID functions); keep connection pragmas in infrastructure; and run the repository suite against SQLite in CI plus a PostgreSQL smoke profile. A cutover is a dump/restore plus a short maintenance window; files remain behind the storage port.

## 6. Application architecture

### 6.1 Layers and dependency rule

```mermaid
flowchart LR
    SPA[React SPA] -->|HTTPS / JSON| Routers
    subgraph Backend[FastAPI application]
        Routers[API routers<br/>request/response schemas]
        UseCases[Application services<br/>use cases and transactions]
        Domain[Domain model<br/>entities, policies, state machines]
        Ports[Ports]
        Adapters[Adapters<br/>SQLAlchemy, files, email, clock, registrar]
        Routers --> UseCases
        UseCases --> Domain
        UseCases --> Ports
        Ports --> Adapters
    end
    Adapters --> DB[(SQLite)]
    Adapters --> FS[(File storage)]
    Adapters --> SMTP[Google Education SMTP]
```

Dependencies point inward:

1. **API layer** parses HTTP, authenticates, validates transport schemas, and calls one application service. It contains no business rules.
2. **Application layer** implements use cases, owns transaction boundaries, checks authorization, loads aggregates, invokes domain logic, persists changes, and records outbox/audit entries.
3. **Domain layer** contains entities, value objects, state machines, policy evaluators, and domain services. It has no FastAPI or SQLAlchemy imports.
4. **Infrastructure layer** implements repositories, file storage, email, clocks, and registrar adapters behind ports.

### 6.2 Modules

| Module | Responsibilities | Main entities |
|---|---|---|
| Identity and access | Local accounts, sessions, superuser, clerk/teacher roles, school-wide vice-dean and degree-scoped coordinator assignments, permission checks, future identity adapters. | User, Session, RoleAssignment, RoleAssignmentScope |
| Academic catalog | Academic years, terms, degrees, knowledge areas, defence calls, rooms, slots, calendars, policy sets. | AcademicYear, Term, DefenceCall, Room, DefenceSlot, RoomBlackout, Degree, DoubleDegreeBase, KnowledgeArea, PolicySet |
| People | Person identity, student and teacher profiles, areas, degrees taught, full-time status, external persons, onboarding state. | Person, Student, Teacher, TeacherArea, TeacherDegree, ExternalPerson |
| Topics and agreements | Durable topic catalogue, single/double-degree offerings, co-advisors, external advisors, availability, confidentiality requests, student requests, and pending agreements. | ThesisTopic, ThesisTopicDegree, ThesisTopicCoadvisor, ThesisTopicExternalAdvisor, ConfidentialityRequest, TopicRequest, ThesisAgreement |
| Theses and attempts | Draft-to-inscription thesis lifecycle, snapshotted degrees/supervisors, registrar tasks/events, later attempts, eligibility, enrolment, and publication state. | Thesis, ThesisDegree, ThesisSupervisor, RegistrarTask, RegistrarEvent, TermEnrolment, ThesisAttempt, ThesisTermOutcome, EligibilityDecision |
| Committees and defence | Committee runs, appointment, replacement, scheduling runs, appointments, <mark class="revision">teacher duty agenda projection and calendar revisions,</mark> acts, attendance, evaluations, incidences. | Committee, CommitteeMember, CommitteeRun, CommitteeReplacement, CommitteeIssue, SchedulingRun, DefenceAppointment, <mark class="revision">DefenceCalendarEvent, DefenceCalendarParticipant,</mark> DefenceAct, Evaluation |
| Submission | Manuscript versions, mandatory PDF and optional auxiliary file, checks, approver review, private notices, distribution. | Submission, SubmissionVersion, CheckResult, FileObject |
| Results and honors | Evaluation schemes, rubrics, grade computation, final evaluation values including `NP`, result confirmation, honors proposals and decisions. | EvaluationScheme, Rubric, RubricDimension, Result, GradeComponent, HonorsProposal, HonorsDecision |
| Registrar bridge | Durable inscription tasks, candidate runs/reads, inbound events, one Registrar actions resource, versioned CSV transports, singular corrections, reconciliation, and people onboarding. | RegistrarTask, RegistrarTaskItem, RegistrarEvent, CsvImportBatch, CsvImportRow |
| Notifications | Templates, locales, outbox, delivery attempts, reminders, external-advisor recipients. | Notification, EmailDelivery, ReminderSchedule |
| Reporting | Internal dashboards, public thesis directory, public KPI projections, teacher service statistics. | KpiSnapshot, PublicThesisProjection, TeacherServiceProjection |
| Administration and audit | Privileged corrections, audit trail, settings, retention runs and archive exports, operational views. | AuditEvent, CorrectionRequest, RetentionRun, RetentionExport |

### 6.3 Module boundaries and communication

- A module exposes **application services**, not repositories or ORM models, to other modules.
- Cross-module reads go through a narrow query interface (for example, “is this teacher eligible for this thesis?”).
- Cross-module writes are not allowed. If a workflow spans modules, the orchestrating application service calls each module in one transaction.
- Domain events are written to the **outbox** in the same transaction as the state change. Handlers are idempotent and run after commit.
- Reporting may read across module tables through dedicated read models; it must never write to transactional tables.
- Shared kernel is deliberately small: IDs, clocks, money/grade value objects, pagination, errors, and actor context.
- Enforce boundaries in CI with import-linter rules.
- Solver-heavy planners sit behind a planner port; OR-Tools is an adapter, not a domain dependency.

### 6.4 Reference code layout

```text
backend/
  pyproject.toml
  alembic/
  app/
    main.py
    api/
      deps.py
      v1/
    modules/
      academic/
      people/
      topics/
      theses/
      committees/
      submission/
      results/
      registrar/
      notifications/
      reporting/
      admin/
    platform/
      db.py
      auth.py
      outbox.py
      jobs.py
      files.py
      mail.py
      planner.py
      clock.py
      errors.py
    shared/
      ids.py
      types.py
  tests/
worker/
  main.py
frontend/
  src/
    api/            # generated client
    app/            # routing, providers, layouts
    features/       # feature folders by business area
    components/
    pages/
  e2e/
deploy/
  compose.yaml
  Caddyfile
```

## 7. Domain model

The tables and diagrams are grouped by domain. Each entity is listed once in the table for its primary domain; shared entities are repeated in diagrams where needed.

**Diagram notation.** Each relationship label states the UML multiplicity from left to right, for example `1 -> 0..*`. Mermaid also renders the same cardinality at the line ends using crow's-foot markers.

### 7.1 Academic structure and people

Reference data, degree structure, identity profiles, and teaching relationships.

| Entity | Purpose | Key notes |
|---|---|---|
| AcademicYear | Container of terms and policy versions. | Rollover reviewed by staff. |
| Term | Logical academic grouping with an inscription deadline, enrolment window, and defence calls. Term begin/end dates are not modelled and do not constrain call windows or defence periods. | A thesis inscribed after the deadline cannot enrol in that term. |
| DefenceCall | Ordinary or additional defence call inside a term. | Owns its submission deadline, defence period, slots, and room restrictions. |
| DefenceSlot | A bookable time range for a call. | Appointments must fit inside a slot. |
| Room | A defence venue. | Rooms can be unavailable for selected calls. |
| RoomBlackout | A room's unavailability for a call or time range. | Scheduling validation rejects appointments in blacked-out rooms. |
| Degree | Study programme, with level (degree or master). | `kind` is `SINGLE` or `DOUBLE`; single degrees carry immutable TFE credits; double degrees carry exactly two immutable same-level single bases and computed credits. Double degrees participate in topic offerings, student profiles, coordinator scopes, and honors pools. |
| DoubleDegreeBase | Immutable link from a double degree to one of its two single bases. | Exactly two positions per double degree; same level; duplicate, cross-level, and self links are rejected. Base links and single-degree TFE credits never change after creation. |
| KnowledgeArea | Area of knowledge. | Teachers belong to one or more; topics have a main and optional secondary area. |
| Person | Canonical identity for anyone in the academic community. | First name, surname, unique email when present, optional non-unique ID-card number, version; may be accountless or linked to one account. |
| Teacher | Teaching staff profile. | Links to one person; full-time flag, areas, degrees taught; all time-varying data is snapshotted at appointment. Contextual roles such as advisor, co-advisor, tutor, president, and vocal are domain relationships, not account roles. |
| Student | Student profile linked to one degree and one person. | Holds the student-only registrar user ID, degree, and topic-request access gate; name/email/ID-card come from the person. |
| ExternalPerson | Annotated external participant, such as a modality B advisor. | Links to one person; no account and no interactive access; may have an email for configured notifications. |
| TeacherDegree | Link between a teacher and a degree they teach. | Immutable assignment used for topic ownership and offered-degree eligibility; a teacher may teach several single degrees or bases of a double degree. Internal co-advisors do not need this link. |
| TeacherArea | Link between a teacher and a knowledge area. | One row per area; used for topic classification and committee eligibility. |

```mermaid
erDiagram
    direction TB
    ACADEMIC_YEAR ||--o{ TERM : "contains"
    TERM ||--o{ DEFENCE_CALL : "schedules"
    DEFENCE_CALL ||--o{ DEFENCE_SLOT : "offers"
    ROOM ||--o{ ROOM_BLACKOUT : "blocked_by"
    DEFENCE_CALL ||--o{ ROOM_BLACKOUT : "restricts"
    PERSON ||--o| TEACHER : "has_profile"
    PERSON ||--o| STUDENT : "has_profile"
    PERSON ||--o| EXTERNAL_PERSON : "has_profile"
    DEGREE ||--o{ STUDENT : "has"
    DEGREE ||--o{ DOUBLE_DEGREE_BASE : "defines"
    DEGREE ||--o{ TEACHER_DEGREE : "taught_by"
    TEACHER ||--o{ TEACHER_DEGREE : "teaches"
    TEACHER ||--o{ TEACHER_AREA : "has"
    KNOWLEDGE_AREA ||--o{ TEACHER_AREA : "groups"
```

### 7.2 Topic catalogue and requests

Topic offerings, co-advisorship, confidentiality, and student requests.

| Entity | Purpose | Key notes |
|---|---|---|
| ThesisTopic | Durable thesis offering, independent of academic year or term. | Owner teacher, title, abstract, modality, areas, offered degrees, and `last_interest_at`. Statuses are `DRAFT`, `CONFIDENTIALITY_APPROVAL`, `OPEN`, and `ASSIGNED`. Returning a topic to `DRAFT` is the disablement mechanism; topics are never deleted. |
| TopicDegree | The degrees for which a topic is offered. | One row per offered degree and no duplicated credit value. A DDST topic has exactly one double-degree offering; ordinary topics may offer one or more single degrees. The owner must teach every offered degree, or one base for a double degree. |
| ThesisTopicCoadvisor | Optional single co-advisor on a modality A topic. | Internal `Teacher` or `ExternalPerson` reference, never both; the advisor and co-advisor are distinct; read-only role. |
| ThesisTopicExternalAdvisor | External advisor attached to a modality B topic. | Existing `ExternalPerson` only; no account; required before a modality B topic opens. |
| ConfidentialityRequest | Request to restrict a topic for a defined reason and window. | One request per topic with a closed reason set and written justification. The vice-dean decides before the topic can open; Phase 1 stores no attachments. The window is recorded for the later public-release phase. |
| TopicRequest | Student’s hand raise for a topic. | At most one active request per student; records the degree snapshot and, when closed without a teacher decision, the closure reason. |

```mermaid
erDiagram
    direction TB
    TEACHER ||--o{ THESIS_TOPIC : "proposes"
    THESIS_TOPIC ||--o{ THESIS_TOPIC_DEGREE : "offered_for"
    DEGREE ||--o{ THESIS_TOPIC_DEGREE : "receives"
    THESIS_TOPIC ||--o| THESIS_TOPIC_COADVISOR : "has"
    THESIS_TOPIC ||--o| THESIS_TOPIC_EXTERNAL_ADVISOR : "has"
    THESIS_TOPIC ||--o| CONFIDENTIALITY_REQUEST : "requests"
    STUDENT ||--o{ TOPIC_REQUEST : "raises"
    THESIS_TOPIC ||--o{ TOPIC_REQUEST : "receives"
```

Shared entities from 7.1: `DEGREE`, `TEACHER`, `STUDENT`.

### 7.3 Thesis formation and inscription

Draft thesis creation, snapshots, supervisor roles, agreement, and registrar inscription.

| Entity | Purpose | Key notes |
|---|---|---|
| Thesis | Durable relationship between student, topic, degree, and supervisor set. | Created as `DRAFT` from an accepted request. Copies title, abstract, credits, modality, and areas; keeps an immutable source-topic reference; snapshots the primary degree and supervisors. The owner acceptance is recorded at thesis creation; the student acceptance moves it through `AGREED` to `PENDING_REGISTRAR_INSCRIPTION`. A student rejection deletes the draft thesis and publishes the topic again. A registrar rejection marks the thesis row `CANCELLED` as an audit tombstone because registrar tasks and events reference it, but removes it from the active workflow. Only a registrar event sets `INSCRIBED`. |
| ThesisDegree | Snapshot of a thesis primary degree only. | Preserves kind, code, name, level, and credits at creation; never silently rewritten. Double-degree base degrees are reference configuration resolved from the double degree for credit computation and committee matching, not thesis snapshot rows. |
| ThesisSupervisor | Role link between a thesis and a teacher or external person. | Roles are advisor, co-advisor, and tutor; exactly one person reference is set. The approver is the advisor in modality A and the tutor in modality B. |
| ThesisAgreement | Explicit acceptance by student and approver. | The approver acceptance is recorded automatically at thesis creation, using the thesis creation timestamp and storing the owner actor and thesis version. The student acceptance is the only remaining action; it completes the agreement and queues registrar inscription. Rejecting the draft deletes the thesis and marks the accepted request rejected. |
| RegistrarTask | Durable external work item. | The thesis inscription task is created atomically with the completed agreement and snapshots student registrar ID/name, degree codes, title, modality, credits, approver, confidentiality status, academic year, and dedupe key. Academic eligibility and enrolment CSV batches are transport records and do not create task headers. Statuses `PENDING/CLAIMED/COMPLETED/FAILED/CANCELLED`. |
| RegistrarEvent | Inbound registrar fact reflected by a clerk. | Academic types cover inscription, eligibility, and enrolment outcomes, including corrections. A direct singular event may have `task_id` null; a bulk inscription event links to its existing task; academic import events link to no task. Academic year, external reference, structured rejection reason where relevant, notes, clerk, and dedupe key are stored. Statuses `RECEIVED/APPLIED/REJECTED/RECONCILIATION`; duplicate events are ignored. |

```mermaid
erDiagram
    direction TB
    TOPIC_REQUEST ||--o| THESIS : "creates"
    STUDENT ||--o{ THESIS : "writes"
    DEGREE ||--o{ THESIS : "belongs_to"
    THESIS_TOPIC ||--o{ THESIS : "originates"
    THESIS ||--o{ THESIS_DEGREE : "snapshots"
    THESIS ||--o{ THESIS_SUPERVISOR : "has"
    TEACHER ||--o{ THESIS_SUPERVISOR : "serves"
    EXTERNAL_PERSON ||--o{ THESIS_SUPERVISOR : "annotated_as"
    THESIS ||--o| THESIS_AGREEMENT : "accepts"
    THESIS ||--o{ REGISTRAR_TASK : "sends"
    REGISTRAR_TASK ||--o| REGISTRAR_EVENT : "reflects"
```

Shared entities from 7.1–7.2: `TOPIC_REQUEST`, `THESIS_TOPIC`, `DEGREE`, `STUDENT`, `TEACHER`, `EXTERNAL_PERSON`.

### 7.4 Eligibility, enrolment, and committees

Term enrolments and call-level attempts, eligibility and term outcomes, committee composition, replacements, and issues.

| Entity | Purpose | Key notes |
|---|---|---|
| EligibilityDecision | Standing official Registrar's Office eligibility result for a thesis and student. | Superseding corrections preserve history; the current decision gates ordinary enrolment and carries the eligibility milestone notification state. |
| TermEnrolment | Student–thesis–term registration aggregate that owns the active term-enrolment slot and call-level attempts. | Created or resolved from confirmed Registrar enrolment; one `TermEnrolment` spans the term's ordinary and additional-call attempts; ordinary attempt expiry does not release the slot while an additional-call opportunity remains. Statuses are `ACTIVE` and terminal `CLOSED`/`EXPIRED`/`CANCELLED`; only `ACTIVE` counts toward the global at-most-one-active-per-student constraint, enforced by the service and a partial unique constraint, and an earlier `ACTIVE` term enrolment blocks a new one until terminal. Terminal `CLOSED`/`EXPIRED`/`CANCELLED` releases the slot after the term's final attempt or opportunity closes. Enrolment removal/replacement is a privileged lifecycle correction allowed only before a committee or defence appointment exists, for `CLERK_ADMIN` and `SUPERUSER` as single actors with no four-eyes step, with mandatory reason, expected version, audit, no automatic cascade, and a replacement link when applicable; standing eligibility remains. |
| ThesisAttempt | Call-level enrolment and defence cycle beneath a `TermEnrolment`. | Child of `TermEnrolment`, created only by confirmed Registrar enrolment for its call, linked to the inbound `RegistrarEvent` and signed by source (`ORDINARY`, `LATE_ORDINARY`, `ADDITIONAL`); one active attempt within its term enrolment and one row per thesis, term, and call. Additional call is a new attempt with the same committee where possible; the existing status vocabulary is retained. |
| ThesisTermOutcome | Term-level academic status for one thesis and term. | Starts `PENDING`; remains the authoritative separate `(thesis, term)` outcome with an optional link to the relevant/current `TermEnrolment`; it is not reparented by removal/replacement. Phase 4 records evaluation, `NO_DEFENCE`, and administrative outcomes; exact `NO_DEFENCE`/administrative mapping is a Phase 3 P3.1 spec detail. |
| Committee | Three teachers serving a thesis. | Created by a committee run; includes eligibility snapshots. A replacement supersedes the previous committee while preserving history. |
| CommitteeMember | Role assignment (president, first vocal, second vocal). | Roles and members are never mutated silently; corrections and replacements are audited. |
| CommitteeRun | Batch appointment process for a term. | Stores diagnostics, run parameters, and outcome. |
| CommitteeReplacement | Replacement of a committee for an existing defence. | Mandatory reason, online revalidation, old/new committee links, approval, and notification state. |
| CommitteeIssue | Teacher-reported incompatibility with a designated committee. | Recorded even when handled manually; feeds teacher incompatibility statistics and replacement history. |

```mermaid
erDiagram
    direction TB
    STUDENT ||--o{ TERM_ENROLMENT : "holds"
    THESIS ||--o{ TERM_ENROLMENT : "registered_by"
    TERM ||--o{ TERM_ENROLMENT : "hosts"
    TERM_ENROLMENT ||--o{ THESIS_ATTEMPT : "has"
    DEFENCE_CALL ||--o{ THESIS_ATTEMPT : "runs"
    THESIS ||--o{ ELIGIBILITY_DECISION : "has"
    THESIS ||--o{ THESIS_TERM_OUTCOME : "has"
    TERM ||--o{ THESIS_TERM_OUTCOME : "hosts"
    THESIS ||--o{ COMMITTEE : "assigned"
    TERM ||--o{ COMMITTEE_RUN : "runs"
    COMMITTEE_RUN ||--o{ COMMITTEE : "appoints"
    COMMITTEE ||--o{ COMMITTEE_MEMBER : "has"
    TEACHER ||--o{ COMMITTEE_MEMBER : "serves"
    COMMITTEE ||--o{ COMMITTEE_REPLACEMENT : "replaced_by"
    TEACHER ||--o{ COMMITTEE_ISSUE : "files"
    COMMITTEE ||--o{ COMMITTEE_ISSUE : "raises"
    COMMITTEE_ISSUE ||--o| COMMITTEE_REPLACEMENT : "resolves"
```

Shared entities: `THESIS`, `TERM`, `DEFENCE_CALL`, `TEACHER`.

### 7.5 Defence scheduling and act

Scheduling runs, defence appointments, rooms, slots, and the recorded act.

| Entity | Purpose | Key notes |
|---|---|---|
| SchedulingRun | Batch optimisation of defence appointments for a call. | Stores solver/version, parameters, seed, time limit, status, rooms, slots, constraints, diagnostics, and the resulting appointment plan. |
| DefenceAppointment | Date, time, room, slot, and call for a defence. | Has provisional and firm phases; at most one active appointment per attempt. |
| DefenceAct | What actually happened during the defence. | Records attendance, student attendance, acting president, incidence minutes. |

```mermaid
erDiagram
    direction TB
    DEFENCE_CALL ||--o{ SCHEDULING_RUN : "plans"
    SCHEDULING_RUN ||--o{ DEFENCE_APPOINTMENT : "proposes"
    COMMITTEE ||--o{ DEFENCE_APPOINTMENT : "schedules"
    DEFENCE_SLOT ||--o{ DEFENCE_APPOINTMENT : "hosts"
    ROOM ||--o{ DEFENCE_APPOINTMENT : "hosts"
    THESIS_ATTEMPT ||--o{ DEFENCE_APPOINTMENT : "books"
    DEFENCE_APPOINTMENT ||--o| DEFENCE_ACT : "results_in"
    DEFENCE_CALL ||--o{ DEFENCE_SLOT : "offers"
    ROOM ||--o{ ROOM_BLACKOUT : "blocked_by"
    DEFENCE_CALL ||--o{ ROOM_BLACKOUT : "restricts"
```

Shared entities: `DEFENCE_CALL`, `DEFENCE_SLOT`, `ROOM`, `ROOM_BLACKOUT`, `COMMITTEE`, `THESIS_ATTEMPT`.

### 7.6 Submission and evaluation

Manuscripts, files, checks, evaluation schemes, and private evaluations.

| Entity | Purpose | Key notes |
|---|---|---|
| Submission | Manuscript submission for an attempt. | May have several versions; one active. There is no in-app change-request state: the approver approves for defence or does not approve, and any required changes are communicated privately. Once approved for defence, the submission is locked: no further version can be uploaded for that thesis/attempt. No clerk administrator or other role may intervene in, reassign, reset, or override a stale or abandoned review; clerks retain read-only operational visibility under existing management-read rules. |
| SubmissionVersion | Immutable manuscript plus optional auxiliary material. | One mandatory PDF manuscript and one optional ZIP-like auxiliary file; checksums and durable storage. No version may be created after the submission is approved. Versions may be uploaded only while the attempt is unapproved and before the submission deadline; validation enforces size, media type, extension, and single-file/version structure, and a validation failure creates no active version and leaves any previous active version unchanged. The student may download their own active and superseded versions; the current approver may download the active version and prior versions of the same attempt as read-only history; committee members may download only the approved dossier version; superseded versions are never exposed to committee, public, or unrelated teachers. There is no hard version-count cap; per-file limits are enforced, aggregate budgets are monitored with capacity warnings, and versions are never automatically deleted. |
| FileObject | Stored file metadata. | Access always authorized; content-addressed key; checksum verified on write and integrity checks. Archive inspection and antivirus/malware scanning are deferred behind the validation port in Phase 3. |
| CheckResult | Approver declaration of a plagiarism or format check result. | Mandatory before approver approval; the declaration itself (approver, time, check type, outcome/notes) is the only evidence, and no uploaded report or external reference is required or stored. Declarations are recorded only against an active submission version, never a draft upload. Only the current approver may record or alter declarations, except that `VICEDEAN` may record missing declarations during exceptional Academic Administration approval; clerks cannot record or alter them. Each declaration must record an affirmative passed/no-issue outcome with optional notes, and approval requires both affirmative declarations for the active version. Exception records the actor, reason, and deadline override; valid existing current-approver records remain reusable. |
| EvaluationScheme | Versioned evaluation scheme for a degree level. | One current scheme per level—undergraduate and master—holding the advisor and committee rubrics and global weights. Phase 3 introduces the versioned structure with only advisor rubrics active/populated; committee rubrics, global weights/final calculation, honors, and results remain Phase 4. |
| Rubric | A named rubric with weighted dimensions. | Kinds are advisor and committee member; dimension weights must sum to 100%. Only advisor rubrics are active in Phase 3; versions are immutable and historically reproducible. |
| RubricDimension | One scored dimension of a rubric. | Title, descriptive text, weight, and 0.00–10.00 score bounds; scores use two decimals. Dimension title, description, weight, and per-level scheme seed content are P3.3 details. |
| Evaluation | Private evaluation using a rubric. | Committee evaluation belongs to an act; advisor/approver evaluation belongs to the submission. Advisor evaluation is mandatory for approval: the draft is editable until approval, then frozen and snapshotted with the approved version. A new version uploaded before approval requires fresh check declarations and a fresh advisor evaluation; earlier values remain history only. Once approved, no other version can be uploaded. Scores are private until the release phase. In exceptional Academic Administration approval, `VICEDEAN` may complete or record the advisor rubric under the same rules, reusing a valid completed current-approver evaluation; audit marks the exception. |
| SubmissionAccessGrant | Access entitlement for a current committee member to the approved dossier. | Created on approval for each current committee member; access begins on approval without waiting for a firm appointment; committee replacement revokes the replaced member's grant and creates a new grant for the new current member while preserving grant/revocation and access-log history. |
| ExceptionalApproval | Exceptional Academic Administration approval record for an attempt/version. | `VICEDEAN` actor, mandatory reason, active submission version, prior attempt state (including `EXPIRED`), deadline-override flag/time, original-approver context, and audit reference; same freeze, lock, dossier, and no-reversal effects; no general supervisor substitution, delegation, or clerk reassignment; exact fields in P3.3 spec. |

Phase 3 introduces the full versioned `EvaluationScheme`/`Rubric`/`RubricDimension` structure with only advisor rubrics active for undergraduate and master schemes, and provides an administration API and UI for versioned scheme/rubric management with permissions, validation, audit, and version control. Exact initial seed content and administration workflow details are settled in the P3.3 spec. Committee rubrics, global weights/final calculation, result consolidation, honors, and public results remain Phase 4. The advisor evaluation stays private to the approver until the act-closure release rule. The optional private approver notice is frozen with the approved version and immutable after approval, with no edit or reopen in Phase 3; it is visible only to the current committee after approval and never to the student, with exact storage shape and length limit settled in the P3.3 spec. Once a submission version is approved for defence, the submission is locked: no other version can be uploaded for that thesis/attempt, and Phase 3 exposes no approval reversal or reopen action. A revised version may be uploaded at any time while the attempt is unapproved and before the submission deadline; it supersedes the active version and requires fresh check declarations and a fresh advisor evaluation, while earlier values remain history only. Invalid uploads create no active version and leave any previous active version unchanged. Archive inspection and antivirus/malware scanning are deferred behind the validation port. Exceptionally, `VICEDEAN` may exercise Academic Administration approval under the rules in §8.3, including after the deadline or from `EXPIRED` while no later attempt exists for the same thesis/term enrolment, using mandatory reason and audit and the same lock, dossier, and no-reversal rules; post-deadline approval suppresses/clears unexercised additional-call eligibility visibility and reconciles cancelled appointments.

```mermaid
erDiagram
    direction TB
    THESIS_ATTEMPT ||--o{ SUBMISSION : "submits"
    SUBMISSION ||--o{ SUBMISSION_VERSION : "has"
    SUBMISSION_VERSION ||--o{ FILE_OBJECT : "contains"
    SUBMISSION_VERSION ||--o{ CHECK_RESULT : "checked_by"
    SUBMISSION ||--o| EVALUATION : "advisor_evaluation"
    DEFENCE_ACT ||--o{ EVALUATION : "collects"
    COMMITTEE_MEMBER ||--o{ EVALUATION : "writes"
    EVALUATION_SCHEME ||--o{ RUBRIC : "defines"
    RUBRIC ||--o{ RUBRIC_DIMENSION : "contains"
```

Shared entities: `THESIS_ATTEMPT`, `DEFENCE_ACT`, `COMMITTEE_MEMBER`.

### 7.7 Results, honors, and retention

Final results, grade components, honors proposals and decisions, and retention exports.

| Entity | Purpose | Key notes |
|---|---|---|
| Result | Final thesis result for an attempt. | Stores the scheme snapshot, inputs, components, the final evaluation value (numeric two-decimal or `NP`), and any MH qualifier; student-visible only when consolidated. |
| GradeComponent | A stored contribution to the final note. | Advisor note, committee note, participating member scores, and weights, all snapshotted. Component scores are numeric; missing components are handled by the evaluation scheme and are not `NP`. |
| HonorsProposal | Committee proposal for honors. | Only allowed at or above the configured threshold for a passing final evaluation value. |
| HonorsDecision | Coordinator decision per degree and term. | Must respect the maximum number of honors for that degree and term. |
| RetentionRun | Scheduled expunge of an old academic year. | Refuses to run until a verified archive extract exists. |
| RetentionExport | Universally readable archive of a year's data and files. | Static pages or CSV tables plus files, manifest, checksum, and clerk preservation reference; not public. |

```mermaid
erDiagram
    direction TB
    THESIS_ATTEMPT ||--o| RESULT : "yields"
    RESULT ||--o{ GRADE_COMPONENT : "stores"
    RESULT ||--o| HONORS_PROPOSAL : "considered_for"
    HONORS_PROPOSAL ||--o| HONORS_DECISION : "decided_by"
    RETENTION_RUN ||--o{ RETENTION_EXPORT : "produces"
```

Shared entity: `THESIS_ATTEMPT`.

### 7.8 Identity, access, and cross-cutting operations

Accounts, roles, audit, notifications, and operational read/configuration tables.

| Entity | Purpose | Key notes |
|---|---|---|
| Notification | Notification intent and delivery status. | Created in the outbox; sent by the worker; users cannot opt out. |
| EmailDelivery | Delivery attempt and provider response. | Retries, bounce handling, and dead-letter state. |
| ReminderSchedule | Time-based reminder derived from the calendar and current state. | Idempotent per entity, event, and deadline. |
| User | Local login identity. | Internal UUID plus external corporate `UserId` (`login_id`); one-to-one link to a `Person`; credentials, locale (`ca`/`en`), status, and security state; no self-registration. |
| Session | Revocable server-side session. | HttpOnly cookie; expiry and revocation recorded. |
| RoleAssignment | Staff or teacher role grant. | Clerk `CLERK_ADMIN/CLERK_PLAIN`, teacher `TEACHER`, school-wide `VICEDEAN`, and degree-scoped `DEGREE_COORDINATOR` assignments. |
| RoleAssignmentScope | Degree scope attached to a role grant. | Required for `DEGREE_COORDINATOR`; a grant may cover one or more degrees. `VICEDEAN` is global. |
| AuditEvent | Append-only record of changes and sensitive reads. | Actor, action, entity, before/after, reason, request ID. |
| CorrectionRequest | Typed privileged correction. | Revalidates invariants and may require four-eyes approval. |
| PublicThesisProjection | Public directory read model. | Current-term and finished public theses, with confidentiality status and allow-listed fields. |
| TeacherServiceProjection | Teacher-only service statistics read model. | Confirmed attendances, non-attendances, and incompatibility counts, sorted and cached. |
| KpiSnapshot | Internal or public KPI projection. | Refreshed by the worker; never exposes transactional data. |
| PolicySet | Versioned academic policy. | Calendar, committee, scheduling, evaluation, confidentiality, honors, retention, and notification parameters. |

```mermaid
erDiagram
    direction TB
    PERSON ||--o| USER : "owns"
    USER ||--o{ SESSION : "opens"
    USER ||--o{ ROLE_ASSIGNMENT : "receives"
    ROLE_ASSIGNMENT ||--o{ ROLE_ASSIGNMENT_SCOPE : "scopes"
    USER ||--o{ AUDIT_EVENT : "acts"
    USER ||--o{ CORRECTION_REQUEST : "requests"
    PERSON ||--o{ NOTIFICATION : "receives"
    NOTIFICATION ||--o{ EMAIL_DELIVERY : "attempts"
```

Shared entity: `PERSON`. `ReminderSchedule`, the projection tables, `KpiSnapshot`, and `PolicySet` are operational read/configuration tables with no ownership edge shown.

**Not shown.** The diagrams show structural relationships only. Statuses, dedupe keys, actor and version fields, confidentiality evidence, evaluation content, correction workflow details, read-model metadata, and policy JSON are omitted. `ThesisSupervisor` holds the advisor, co-advisor, and tutor roles, with either a teacher or an external-person reference. An `ExternalPerson` may be attached to a thesis as an advisor and may have an email for configured notifications, but never has an account or permissions.

### 7.9 State machines

**Topic relationship** (implemented Phase 1 lifecycle):

```mermaid
stateDiagram-v2
    [*] --> DRAFT: topic created
    DRAFT --> CONFIDENTIALITY_APPROVAL: confidentiality requested
    DRAFT --> OPEN: open with no pending confidentiality gate
    CONFIDENTIALITY_APPROVAL --> DRAFT: rejected or withdrawn
    CONFIDENTIALITY_APPROVAL --> OPEN: vice-dean approves
    OPEN --> ASSIGNED: owner accepts a topic request
    OPEN --> DRAFT: owner disables
    OPEN --> DRAFT: inactivity threshold reached
    OPEN --> DRAFT: an offered degree is disabled
    ASSIGNED --> DRAFT: thesis cancelled/voided and no inscribed thesis remains
```

**Thesis relationship** (created from an accepted topic request):

```mermaid
stateDiagram-v2
    [*] --> DRAFT: request accepted, owner acceptance auto-signed
    DRAFT --> AGREED: student accepts agreement
    DRAFT --> [*]: student rejects, thesis and request deleted, topic published again
    AGREED --> PENDING_REGISTRAR_INSCRIPTION: registrar task created
    PENDING_REGISTRAR_INSCRIPTION --> INSCRIBED: registrar confirmation event
    PENDING_REGISTRAR_INSCRIPTION --> CANCELLED: registrar rejection, thesis removed and topic published again
    DRAFT --> CANCELLED: degree disabled or assignment withdrawn
    AGREED --> CANCELLED: degree disabled or assignment withdrawn
    PENDING_REGISTRAR_INSCRIPTION --> CANCELLED: degree disabled or assignment withdrawn
    INSCRIBED --> COMPLETED: final result consolidated as pass
    INSCRIBED --> CLOSED: withdrawn or no further attempts
    COMPLETED --> [*]
    CLOSED --> [*]
```

**Thesis attempt** (call-level child of a term enrolment; one defence cycle per call):

```mermaid
stateDiagram-v2
    [*] --> ENROLLED: registrar enrolment confirmed
    ENROLLED --> UNDER_REVIEW: manuscript submitted
    UNDER_REVIEW --> UNDER_REVIEW: revised version before approval
    UNDER_REVIEW --> APPROVED_FOR_DEFENCE: approver or exceptional VICEDEAN approval
    APPROVED_FOR_DEFENCE --> DEFENDED: defence act held
    DEFENDED --> CLOSED: result consolidated
    DEFENDED --> CLOSED: term closes without a final value
    ENROLLED --> EXPIRED: submission deadline missed
    UNDER_REVIEW --> EXPIRED: submission deadline missed before approval
    EXPIRED --> APPROVED_FOR_DEFENCE: exceptional VICEDEAN approval (no later attempt)
    EXPIRED --> [*]: new attempt may be opened
    CANCELLED --> ENROLLED: privileged re-enrolment correction
    CANCELLED --> [*]
    CLOSED --> [*]
```

**Result** (final evaluation value and consolidation):

```mermaid
stateDiagram-v2
    [*] --> UNRECORDED
    UNRECORDED --> COMPUTED: final evaluation value recorded
    COMPUTED --> CONSOLIDATED: no incidence
    COMPUTED --> PROVISIONAL: incidence minute
    PROVISIONAL --> CONSOLIDATED: vice-dean review
    UNRECORDED --> [*]: may remain unrecorded
    CONSOLIDATED --> [*]
```

Rules of thumb:

- A topic is a durable offering independent of term. `DRAFT` is editable and private; `OPEN` is visible to students for the enrolled degree; `ASSIGNED` produced a thesis and is not offered again while that thesis is active or inscribed. A topic is disabled rather than deleted. It can be re-enabled only when no agreement is in progress and any prior thesis is completed, closed, or cancelled.
- Confidentiality approval is a prerequisite for `OPEN`, not a gate at inscription. Students see the status before requesting. A substantive edit after approval withdraws the request and requires a new vice-dean decision. An approved window expires and the thesis then follows public release; the expiry worker is deferred to that phase.
- The thesis keeps an immutable source-topic reference and its own degree/base/credit, content, and supervisor snapshots. Request acceptance records the owner's agreement acceptance and leaves the thesis in `DRAFT`; the student's acceptance creates the registrar task and moves it to `PENDING_REGISTRAR_INSCRIPTION` in one transaction. Only a valid registrar event sets `INSCRIBED`.
- A degree or base-degree disable cancels pending requests and non-inscribed theses and returns their topics to `DRAFT`; inscribed theses and assigned topics are preserved. Re-enabling a degree does not automatically reopen topics, requests, or double degrees.
- The thesis is the durable academic relationship; `TermEnrolment` is the student–thesis–term registration aggregate, and the attempt is its call-level operational cycle. A failed or `NP` result closes the thesis record as `CLOSED`, and that record is never reused in a new procedure. A passing consolidated result closes it as `COMPLETED`; a withdrawn thesis is `CLOSED`.
- `TermEnrolment` has statuses `ACTIVE` and terminal `CLOSED`, `EXPIRED`, and `CANCELLED`. A student has at most one `ACTIVE` `TermEnrolment` across all terms; an earlier `ACTIVE` term enrolment blocks a new one until terminal. One `TermEnrolment` spans the term's ordinary and additional-call attempts; ordinary attempt expiry does not release the slot while an additional-call opportunity remains, and the `TermEnrolment` becomes terminal after its final attempt or opportunity closes. Enrolment removal/replacement is a privileged lifecycle correction allowed only before a committee or defence appointment exists, for `CLERK_ADMIN` and `SUPERUSER` as single actors with no four-eyes step, with mandatory reason, expected version, audit, no automatic cascade, and replacement link; standing eligibility remains.
- `ThesisTermOutcome` remains a separate thesis + term outcome with an optional link to the relevant/current `TermEnrolment`; removal/replacement does not reparent it. Phase 3 exposes and tests hooks for `DEFENDED`, attempt `CLOSED`, `TermEnrolment` closure/slot release, and term-outcome recording; Phase 4 owns the defence-act, result-consolidation, and end-of-defence-window triggers.
- An additional call is a **new attempt** in the same term under the same `ACTIVE` `TermEnrolment`, created only when its own enrolment is confirmed, with the same committee where possible.
- An attempt is created only when the Registrar's Office confirms enrolment for its call beneath a `TermEnrolment`; it starts as `ENROLLED`. Candidate and official eligibility never create one, and a never-enrolled candidate has no attempt row. Late ordinary enrolment creates the ordinary attempt when none exists; re-enrolment after cancellation in the same call is a privileged correction that returns the same attempt to `ENROLLED`.
- The approver either approves the active version for defence before the submission deadline or does not approve it. Exceptionally, `VICEDEAN` may exercise Academic Administration approval under §8.3, including after the deadline or from `EXPIRED` while no later attempt exists for the same thesis/term enrolment, with mandatory reason and audit and the same lock/no-reversal effects. A thesis is formally submitted for defence only after its manuscript is uploaded and approved for defence (normally before that deadline or through the exceptional path); upload alone is not enough. The application has no request-changes state, action, reason field, or notification; if any change is required, the approver must channel it by private conversation. A student may submit a revised version while the attempt is unapproved and before the submission deadline; only approval freezes the version, and otherwise the attempt expires at the deadline. Once approved, no further version can be uploaded for that thesis/attempt; the submission is locked and no approval reversal or reopen exists in Phase 3. Non-approval records no explicit not-approved decision; an unapproved attempt remains `UNDER_REVIEW` while a version is active. No general supervisor/approver substitution, delegation, or clerk review reassignment exists.
- At the ordinary submission deadline, an ordinary attempt not in `APPROVED_FOR_DEFENCE` (`ENROLLED` or `UNDER_REVIEW`) becomes `EXPIRED` with reason, timestamp, audit, and notification, and sets `additional_call_eligible_at` to the deadline instant rather than the later worker-run time; no separate additional-call eligibility record exists. An ordinary attempt already approved before the deadline stays `APPROVED_FOR_DEFENCE`, keeps `additional_call_eligible_at` null, and hides the additional call; a student with no ordinary attempt receives no flag. Any non-terminal ordinary appointment is cancelled/reconciled while committee history is preserved and the additional-call committee reuse/replacement rules apply to the new attempt. Approval and expiry serialize against the same attempt version and deadline check; the worker is bounded, idempotent, and safe after late runs or restarts. At an additional call's own submission deadline, an unapproved additional-call attempt expires without creating another eligibility flag. `StudentTermCalendarRead`, My Thesis, process displays, and next-action copy use `additional_call_eligible_at`, not a time-only deadline check, with no Phase 2 fallback; post-deadline exceptional approval under I42 suppresses/clears unexercised eligibility when no later attempt exists. The worker acts only on `ENROLLED`/`UNDER_REVIEW`: a `CANCELLED` ordinary attempt receives no new automatic `additional_call_eligible_at`, while any existing field value remains visible per Q-012. Expiry immediately cancels provisional or firm non-terminal ordinary appointments, blocks further ordinary scheduling, excludes the expired attempt from active scheduling runs' new ordinary appointments, preserves committee history and availability for additional-call reuse/replacement, allows an unassigned or provisional committee to not delay expiry, and sends the consolidated expiry/cancellation notification. Attempts whose deadlines passed before Phase 3 deployment are not silently processed: normal worker processing starts from cutover or excludes them until an explicit owner-approved bounded backfill job with a dry-run/report first and audited apply runs.
- The attempt keeps process states only. `PASSED`, `FAILED`, and `NP` are result outcomes projected read-only onto the attempt for display; they are not attempt states.
- `NP` is a final evaluation value, not a synonym for “not evaluated”. A student who has not yet been evaluated is `UNRECORDED`, not `NP`.
- The responsible evaluator, or the Academic Administration in an exceptional *sua sponte* case, may record `NP` when the academic act cannot be evaluated; non-attendance is one possible basis, not the only one.
- Honors are not an attempt state; MH qualifies a passing final evaluation value.
- Incidence review is a gate on result confirmation, not a separate lifecycle.

### 7.10 Invariants and how they are enforced

| ID | Invariant | Primary enforcement |
|---|---|---|
| I01 | A student has at most one `PENDING` topic request. Requesting a topic is limited to open topics offered to the student's active degree. A student/topic pair cannot be requested twice, except when the previous request was closed because the topic was assigned to another student and the topic is open again. | Partial unique index on `topic_request(student_id) WHERE status = 'PENDING'`; unique `(topic_id, student_id)` with controlled reactivation; service checks the offered degree and active degree. |
| I02 | A topic has at most one accepted request and resulting thesis. Acceptance, topic `ASSIGNED`, request resolution, and thesis creation commit in one `BEGIN IMMEDIATE` transaction. | Topic status gate; one accepted request per topic; transactional service. |
| I03 | A thesis is inscribed only after the owner acceptance is recorded at request acceptance, the student performs the remaining authenticated acceptance, and a clerk records a valid registrar confirmation event. Confidentiality is approved before the topic opens. | Thesis state machine; agreement actor/version fields; request-acceptance transaction auto-signs the owner; registrar event application; no direct `INSCRIBED` command. |
| I04 | Thesis primary degree, credits, title, abstract, modality, areas, supervisors, and source topic are snapshotted at creation; double-degree bases remain reference configuration. Later topic or reference-data edits do not change the thesis. | `Thesis` and `ThesisDegree`/`ThesisSupervisor` rows are immutable provenance; services read the snapshot. |
| I05 | Committee appointment and submission require a confirmed enrolment for the attempt. An attempt exists only after the Registrar's Office confirms enrolment for its call, beneath an active `TermEnrolment`. | Domain service checks the attempt's `ENROLLED` state and owning `TermEnrolment`; the attempt is created by the enrolment confirmation under the `TermEnrolment`. |
| I06 | A committee has exactly three members: one president and two vocals. | Domain service inside one transaction; unique `(committee_id, role)` and `(committee_id, teacher_id)`. |
| I07 | No supervisor of the thesis—advisor, co-advisor, or tutor, including an external advisor—can be a committee member. | Candidate set excludes every `ThesisSupervisor` link; external persons are not committee candidates; snapshots recorded. |
| I08 | Committee area rules are satisfied exactly: president and first vocal intersect the thesis areas, at least one covers the main area, and the second vocal follows the degree-level rule. | `CommitteePolicy` evaluator with set-based checks and degree-level variations; run output records which rules each member satisfies. |
| I09 | Committee members are full-time and president/first vocal teach on the thesis degree, or on either base degree of a double degree. | Teacher master data snapshot at appointment; policy evaluator. |
| I10 | At most one active defence appointment per attempt; the appointment lies inside a valid slot and an available room of the call's defence period. | Partial unique index; calendar, slot, and room validation in the scheduling service. |
| I11 | A submission has one active version; only the active version can be approved. The application has no request-changes action or state; an unapproved active version may be superseded by a revised student version before the deadline, and change feedback is communicated privately rather than recorded. Once the active version is approved for defence, the submission is locked: no other version can be uploaded for that thesis/attempt, and no approval reversal or reopen action exists in Phase 3. Validation failures create no active version and leave any previous active version unchanged. The student may download their own active and superseded versions; the current approver may download the active version and prior versions of the same attempt as read-only history; committee members may download only the approved dossier version; superseded versions are never exposed to committee, public, or unrelated teachers. There is no hard version-count cap, per-file limits are enforced, aggregate budgets are monitored with capacity warnings, and versions are never automatically deleted. No clerk administrator or other role may intervene in, reassign, reset, or override a stale or abandoned review; clerks retain read-only operational visibility under existing management-read rules. | Domain state transition; unique partial index on active version; replacement validation rejects revisions after approval or deadline and exposes no change-request command and rejects all further version creation after approval and rejects invalid uploads without changing the active version; download authorization enforces role/relationship/version scope and records every access; no automatic version-deletion path exists; role checks deny clerk check recording and stale-review intervention. |
| I12 | Approver approval requires the approver's plagiarism and format check declarations and a completed advisor rubric evaluation; the draft is editable until approval, then frozen/snapshotted with the approved version, and a new version uploaded before approval requires fresh declarations and a fresh evaluation; once approved, no other version can be uploaded. Check declarations are recorded only against an active submission version, never a draft upload. Only the current approver may record or alter check declarations, except that `VICEDEAN` may record missing declarations and complete/record the advisor rubric during exceptional Academic Administration approval, reusing valid current-approver records; each must record an affirmative passed/no-issue outcome with optional notes; approval requires both affirmative declarations for the active version; clerks cannot record or alter them. | Domain service checks mandatory `CheckResult` declarations and the approver evaluation; the approver declarations are the only evidence and no supporting evidence upload or external reference is required; earlier evaluation/declaration values remain history only for new versions; version creation after approval is rejected; draft uploads cannot receive declarations; declaration recording and alteration require the current approver or `VICEDEAN` under the exceptional path, both declarations must be affirmative, and clerks are denied; the approver is the advisor in modality A and the tutor in modality B. |
| I13 | Manuscript and the private approver notice become visible to the committee only after approval for defence. The submitted advisor evaluation is not visible to the committee until the act closes. Committee access to the approved dossier begins on approval without waiting for a firm appointment; appointment and defence details appear when available; committee replacement revokes the old grant and creates a new grant for the new current member while preserving history. | Authorization policy plus explicit access grants; evaluation-release phase check; access-grant revocation/grant history. |
| I14 | Each participating committee member files at most one evaluation per act; each evaluation uses the committee rubric; every dimension is scored; dimensions have a title, description, and weight; the weights sum to 100%; and numeric scores are two-decimal values in 0.00–10.00. | Unique `(act_id, committee_member_id)`; rubric configuration and value-object validation. |
| I15 | The final note is deterministic: each rubric application yields a two-decimal score in 0.00–10.00, the committee note is the mean of member notes, and the final note is the weighted mean of advisor and committee notes using the snapshotted scheme, quantized to two decimals with the snapshotted rounding rule. | Grade calculator reads only snapshotted rubrics, weights, and scores; exact Decimal arithmetic. |
| I16 | A result with an incidence minute cannot be confirmed before vice-dean review. | Result state gate; reviewer identity recorded. |
| I17 | A defence held with two members records the absent member, any president substitution, and adjusted weights. | `DefenceAct` captures actual participation; committee rows stay historical. |
| I18 | Honors are awarded only to proposed theses at or above the configured threshold and never exceed the quota for the degree and term. | Domain service with quota check and coordinator authorization. |
| I19 | No hard deletion of academic records, except an approved retention expunge after a verified archive extract. Corrections revalidate invariants and are audited. | Soft void/status fields; correction use cases; retention service; append-only audit. |
| I20 | Deadlines are evaluated against the term calendar, the call submission deadline, and server clock, never the browser clock. | Injectable `Clock` port; deadline instants stored per term and call. |
| I21 | Committee members can access the complete defence dossier after approval; submitted committee evaluations and the advisor evaluation become visible to that defence's committee after the act closes, while drafts remain private. Dossier access begins on approval without waiting for a firm appointment, with appointment and defence details shown when available. | Access grants plus an evaluation-release phase check; sensitive reads are logged. |
| I22 | The final result, `NP` value, and honors information are visible to the student only after consolidation. | Result state gate and a student-scoped result projection; honors proposal and final award are included. |
| I23 | The approver is always a teacher—the advisor in modality A or the tutor in modality B. An external person never authenticates or approves. Exceptionally, `VICEDEAN` may exercise Academic Administration approval under I42; no general supervisor substitution, delegation, or clerk approval authority is created. | Thesis supervisor validation; only `Teacher` accounts can perform approver actions; exceptional approval requires the `VICEDEAN` role. |
| I24 | Supervisor composition matches the modality: A has a teacher advisor and no tutor; B has a teacher tutor and an external-person advisor. Co-advisors are optional. | Domain service validates roles and person types; unique active advisor/tutor constraints. |
| I25 | A topic has at least one offered degree and its owner teaches every offered single degree; a DDST topic is offered to exactly one double degree and the owner must teach at least one base. A DDST topic never offers a base or another degree. Topics are never deleted. | `ThesisTopicDegree` validation and teacher-degree queries; partial cycle checks; topic state transitions and inactivity worker. |
| I26 | A thesis can enrol in a term only if it was inscribed before that term's end-of-inscription-period. Inscription in a later term is allowed. | Eligibility service checks `thesis.inscribed_at` against the term deadline; attempts reference the term. |
| I27 | An attempt is eligible for defence in a call only if its active submission was uploaded and approved for defence before that call's submission deadline; upload alone is not formal submission for defence, and a thesis is formally submitted for defence only at that point. Exceptional Academic Administration approval by `VICEDEAN` under I42 may approve an attempt after the deadline or from `EXPIRED` while no later attempt exists, recording the deadline override; it counts as formal submission for defence through the exception. | Call submission deadline check in the approver transition and defence gate, with the explicit exceptional-approval override path and its audit/deadline-override record; expired attempts cannot be appointed otherwise. |
| I28 | Confidentiality is allowed only for the closed reason set and fixed windows, requires a written justification and vice-dean approval before the topic can open. Phase 1 stores no supporting documents; automatic expiry waits for the public-release phase. An approved request exposes its configured embargo window; the end date is known only once the defence has ended. | `ConfidentialityRequest` state machine; `_open_topic` validation; audit and outbox events. |
| I29 | `NP` is a final evaluation value. The responsible evaluator may record `NP` when the act cannot be evaluated; in exceptional cases, the Academic Administration may decide the final evaluation value, including `NP`, as a *sua sponte* decision. Non-attendance is one possible basis, not the only one. `NP` is a fail and no MH can qualify it. | Result value validation; evaluator or Academic Administration decision; honors gate. |
| I30 | A committee replacement requires a mandatory reason, an entire hard-constraint revalidation, a new committee with an online solver, preserved history, and notification after it becomes solid. | `CommitteeReplacement` use case; same eligibility policy; audit and outbox events. |
| I31 | Defence appointments never double-book a room, slot, committee member, or any thesis supervisor; appointments fit the call period; no member exceeds the configured consecutive-service limit. | `SchedulingRun` constraint validator; database overlap constraints where possible; manual override audited. |
| I32 | Retention expunge happens only after a complete year extract is produced, checksummed, and verified; otherwise the year remains. Passed students are expunged with their thesis data, while teacher committee attendance may be retained longer. | Retention service, export manifest, two-step approval, audit; no generic deletion endpoint. |
| I33 | Public information is served only from allow-listed projections. Finished theses are public by default, except while an approved confidentiality window is active; private notices, evaluations, and confidential files are never public. | Public read-model builder and confidentiality filter; public endpoints never touch transactional tables. |
| I34 | At least one active superuser always exists, and no superuser can bypass domain invariants. | Account-management service rejects deactivating the last superuser; all privileged changes are typed and audited. |
| I35 | Registrar inscription tasks and events are idempotent: one AGREED thesis creates one inscription task, duplicate confirmations have no additional effect, a rejection leaves a visible rejected task/event, and the failed inscription is restarted from the topic rather than corrected in place. | Unique task/event dedupe keys, transactional event application, `PENDING_REGISTRAR_INSCRIPTION` status gate, and no correction endpoint for a removed thesis. |
| I36 | A failed or `NP` result closes the thesis record and it is never reused in a new procedure. The student must begin a fully new procedure from the start. | Thesis state gate; failed result closes the thesis as `CLOSED`; a new procedure creates a new thesis. |
| I37 | A `ThesisAttempt` is created only when the Registrar's Office confirms enrolment for its call under a `TermEnrolment`; it starts as `ENROLLED`, and a never-enrolled candidate has no attempt row. Late ordinary enrolment creates the ordinary attempt when absent; re-enrolment after cancellation in the same call is the only reactivation, through a privileged correction. | Enrolment application creates the `TermEnrolment`/attempt transactionally; no pre-enrolment state; unique active-attempt index; correction use case. |
| I38 | Every academic registrar action has a candidate, an external act, and a consignation. Individual and bulk consignations call the same domain command; a batch is transport, not a task. Corrections are singular. A direct singular event may have no task link; a bulk inscription event links to its existing task. | Shared enrolment commands; nullable `RegistrarEvent.task_id`; row-level inscription task link; bulk correction rejection; parity tests. |
| I39 | `TermEnrolment` statuses are `ACTIVE` and terminal `CLOSED`/`EXPIRED`/`CANCELLED`. A student has at most one `ACTIVE` `TermEnrolment` across all terms; an earlier `ACTIVE` term enrolment blocks a new one until terminal. One `TermEnrolment` owns the term's ordinary and additional-call `ThesisAttempt` children; ordinary attempt expiry does not release the slot while an additional-call opportunity remains, and the `TermEnrolment` becomes terminal after its final attempt or opportunity closes. Enrolment removal/replacement is a privileged lifecycle correction allowed only before a committee or defence appointment exists, for `CLERK_ADMIN` and `SUPERUSER` as single actors with no four-eyes step, with mandatory reason, expected version, audit, no automatic cascade, and a replacement link when applicable; standing eligibility remains. | Service enforcement plus partial unique constraint on `ACTIVE` `TermEnrolment` per student; status/transition service; lifecycle correction use case; audit and version checks. |
| I40 | `ThesisTermOutcome` remains one per thesis and term with an optional link to the relevant/current `TermEnrolment` and is not reparented by removal/replacement. Phase 3 exposes post-defence hooks only; Phase 4 owns the defence-act, result-consolidation, and end-of-defence-window triggers. | Unique `(thesis_id, term_id)`; optional link validated by the transition service; hook/service tests; Phase 4 owns the triggers. |
| I41 | The full versioned `EvaluationScheme`/`Rubric`/`RubricDimension` structure exists in Phase 3 with only advisor rubrics active for undergraduate and master schemes; scheme/rubric versions are immutable and historically reproducible; administration is performed through a versioned API and UI with permissions, validation, audit, and version control. The optional private approver notice is frozen with the approved version and immutable after approval, visible only to the current committee after approval and never to the student. | Versioned scheme/rubric persistence and snapshots; audited administration use case; approval snapshot validation; access policy and tests. |
| I42 | Exceptional Academic Administration approval is available only to `VICEDEAN`, requires a mandatory reason and audit, requires an unapproved attempt with an active uploaded version (not `CANCELLED` or no submission), may approve before or after the deadline including from `EXPIRED` while no later attempt exists for the same thesis/term enrolment (if a later attempt exists, it is the target), and reuses valid current-approver check declarations/completed advisor evaluation while recording any missing checks/rubric by exception under the same validation, scoring, and snapshot rules. It has the same freeze, lock, dossier, access-grant, notification, and no-reversal effects as normal approval, records actor/reason/prior state/deadline override, and post-deadline approval suppresses/clears unexercised `additional_call_eligible_at` visibility and reconciles cancelled appointments; no general supervision substitution or delegation is created. | Role/permission checks; attempt-state transition service and later-attempt guard; exceptional-approval audit record; rubric/check validation; unique/lock constraints; additional-call and appointment reconciliation; tests. |
| I43 | At the ordinary submission deadline, an unapproved ordinary attempt (`ENROLLED`/`UNDER_REVIEW`) becomes `EXPIRED` with reason, timestamp, audit, and notification and sets `additional_call_eligible_at` to the deadline instant (not worker-run time); an approved attempt keeps it null and hides the additional call, and a never-enrolled student gets no flag; no separate eligibility record exists. Non-terminal ordinary appointments are cancelled/reconciled with committee history preserved and additional-call committee reuse/replacement rules applied to the new attempt. Approval and expiry serialize against the same attempt version/deadline check; the worker is bounded, idempotent, and safe after late runs/restarts; additional-call deadlines expire unapproved additional attempts without creating another flag; calendar/My Thesis/process displays use `additional_call_eligible_at`, not a time-only check (subject to I42's post-deadline suppression/clearing when no later attempt exists). `CANCELLED` ordinary attempts receive no new automatic flag while existing flags remain visible; expiry immediately cancels provisional and firm non-terminal ordinary appointments, blocks further ordinary scheduling, excludes the expired attempt from active scheduling runs, preserves existing committees for additional-call reuse/replacement, and sends the consolidated expiry/cancellation notification. Pre-Phase-3 past-deadline attempts are not automatically processed by the normal worker and require an explicit owner-approved bounded dry-run/audited backfill. | Bounded idempotent deadline worker with dedupe keys; server-clock comparison; attempt state transitions; appointment reconciliation; backfill job with dry-run/audit and notification suppression; scheduling-run exclusion; query-count/calendar tests; additional-call/deadline tests. |

Enforcement is intentionally layered:

1. **Database constraints** catch local, structural mistakes: foreign keys, uniqueness, enumerations, ranges.
2. **Domain services** enforce cross-row and cross-aggregate rules inside a transaction.
3. **Application services** enforce authorization, idempotency, and orchestration.
4. **Tests** cover the rules that cannot be expressed in the schema; property-based tests explore edge cases.

If a rule cannot be expressed in the database, it must have a domain service and at least one dedicated test. This is the practical meaning of “the data model includes invariants and constraints”.

### 7.11 Policies and configuration

Academic rules must be configurable without code deploys, but changes must be auditable and historically accurate. Everything policy-like is a versioned `PolicySet`:

| Policy | Examples |
|---|---|
| Calendar policy | Term inscription deadlines, enrolment windows, call submission deadlines, defence periods, slots, publication dates. |
| Topic policy | Phase 1 stores the inactivity threshold as `admin_setting` key `topic.inactivity_terms` (default 2 completed academic terms); only `SUPERUSER` writes it and `CLERK_ADMIN` may read it. Offered-degree rules, TFE credits, double-degree bases, and confidentiality reasons are validated in code. Later policy versions can move this setting into a `PolicySet`. |
| Committee policy | Supervisor exclusions, the exact area rules, degree-level variations for master theses, full-time requirement, fairness weights, replacement rules. |
| Scheduling policy | Rooms, room blackouts, time slots, supervisor-overlap rule, maximum consecutive committee services `K`, batch objective weights, solver time limit and parameters, deterministic seed, manual override rules. |
| Evaluation policy | Two schemes (undergraduate and master), advisor and committee rubrics, dimension weights, global advisor/committee weights, fixed pass mark 5.00, honors threshold, rounding rule, `NP` final evaluation values, and two-member adjustments. |
| Honors policy | Maximum number of honors per degree and term, proposal requirements. |
| Confidentiality policy | Closed reasons, fixed durations (2 years, 2 years, 6 months), supporting-document requirements, approval role, and public-release rules. |
| Retention policy | Default retention window (for example 5 academic years), longer-lived service records, archive format, verification, and expunge approval. |
| Notification policy | Which transitions send mandatory email, configured external-advisor messages, reminder lead times, escalation rules, and template versions. |

Rules:

- A `PolicySet` is immutable once used. Changing rules creates a new version.
- Results, committees, and appointments store the policy ID and the resolved parameters they used.
- Policy changes require a privileged role and are audited.
- Policy evaluation is pure and unit-testable; no policy reads the clock or database directly.

### 7.12 Evaluation scheme

Evaluation is versioned and level-specific. There are exactly two current schemes: one for undergraduate degrees and one for master degrees; historical versions remain stored. Each scheme defines:

- an **advisor rubric** and a **committee-member rubric**;
- rubric dimensions with a title, descriptive text, weight, and a two-decimal 0.00–10.00 score;
- global weights for the advisor note and the committee note;
- the honors threshold, while the pass mark is always 5.00;
- the rounding rule for final notes (default half-up).

For one rubric application, the note is the weighted sum of its dimension scores. The committee note is the arithmetic mean of the participating members' notes. The final note is:

```text
final = advisor_weight × advisor_note + committee_weight × committee_note
```

with the weights summing to 100%. Numeric scores are two-decimal values; final notes are quantized to two decimals using the snapshotted rounding rule. `NP` is a final evaluation value and is not a dimension score. The responsible evaluator may record `NP` when the act cannot be evaluated; in exceptional cases, the Academic Administration may decide the final evaluation value, including `NP`, as a *sua sponte* decision. Non-attendance is one possible basis, not the only one. A two-member defence uses the policy's adjustment for the missing member, and the result records the actual weights used. `NP` is always a fail. Results store the scheme version, rubric versions, scores, computed notes, and weights so historical results remain reproducible.

## 8. Core workflows

### 8.1 From topic to inscription

1. A teacher creates a **thesis topic** in `DRAFT`. It carries title, abstract, modality, a main and optional secondary knowledge area, one or more offered degrees, and an optional co-advisor. A single-degree topic may offer several single degrees; a DDST topic is offered to exactly one double degree and never to its bases. The owner must teach every offered single degree, or at least one base of a double degree.
2. Before opening, the owner may request confidentiality. The vice-dean reviews one of the three fixed reasons and the written justification. Approval is required before `OPEN`; rejection or withdrawal returns the topic to `DRAFT`. A substantive edit invalidates the approval.
3. A modality B topic must already reference an active `ExternalPerson` advisor selected from the directory. The tutor owns the topic, is the approver, and remains the university-side supervisor; the external advisor has no account and no approval rights.
4. The owner publishes the topic. `OPEN` requires every offered degree and every base of an offered double degree to be active. Students see only published topics for their enrolled degree; a double-degree student sees only DDST topics for that double degree. A double-degree topic is never visible to either base.
5. A student creates one `PENDING` **topic request** for an offered degree of a published topic. The catalogue filters by the student's active degree. A student may hold only one active request (pending or accepted); a student/topic pair cannot be requested twice except when the previous request was closed because the topic was assigned to another student and the topic is open again. A student with an assigned thesis cannot request another topic. Before the owner decides, the student may withdraw the pending request.
6. The topic owner accepts or rejects a pending request. Acceptance atomically:
   - marks the request accepted, closes the other pending requests with reason `TOPIC_ASSIGNED_OTHER`, notifies those students that they can apply elsewhere, and sets the topic `ASSIGNED`;
   - creates the **Thesis** in `DRAFT` with an immutable source-topic reference;
   - snapshots the chosen primary degree, credits, title, abstract, modality, areas, and the supervisor configuration; double-degree bases are resolved from reference data when needed;
   - creates the **ThesisAgreement** with the owner acceptance recorded at thesis creation time, because accepting the request is the owner's agreement decision, and the registrar notification/workflow state.
   Rejection preserves the request for history and leaves the topic published.
7. The student performs the only remaining authenticated **acceptance**. When the student accepts, the same transaction creates one **RegistrarTask** for the thesis and moves the thesis through `AGREED` to `PENDING_REGISTRAR_INSCRIPTION`. If the student rejects the draft instead, the thesis is deleted, the accepted request is marked `REJECTED` so the same topic cannot be requested again, the topic is published again, and other pending requests remain available for the owner to accept.
8. A clerk uses the **Registrar actions** resource on the thesis to record one outcome, or completes many existing inscription tasks through the `inscription-v1` bulk transport. The clerk never edits the thesis directly:
   - confirmation applies a `THESIS_INSCRIPTION_CONFIRMED` event and sets `INSCRIBED`;
   - rejection records a structured reason plus notes, preserves the failed task/event, marks the thesis row `CANCELLED` as an audit tombstone, publishes the topic again, returns the accepted request to `PENDING`, keeps every request, and notifies the student and all supervisors with the reason and clerk details;
   - a duplicate confirmation is ignored; no in-place correction is offered after rejection, so the process restarts from the topic while the failed task/event remain as history;
   - a late confirmation after cancellation becomes a reconciliation event and cannot resurrect the thesis.
9. A degree or base-degree disable cancels pending requests and non-inscribed theses, cancels pending registrar tasks, and returns affected topics without an inscribed thesis to `DRAFT`. Inscribed theses and their assigned topics are preserved. Disabling a base degree also disables its double degree. Re-enabling a degree does not restore topics, requests, or double degrees automatically.
10. An `OPEN` topic with no request for the configured number of completed academic terms returns to `DRAFT` on the next worker run. The default is two terms; only `SUPERUSER` may change the threshold, and the worker never reopens topics.

### 8.2 Enrolment and committee appointment

1. An inscribed thesis may be enrolled in the first term after inscription or in a later term. The application computes **candidate eligibility** for a term from its own data: inscribed thesis, active degree, and inscription before that term's end-of-inscription-period. Candidate eligibility is a per-term projection, not an official decision.
2. Official eligibility is a **standing right** attached to the inscribed thesis/student. It is not scoped to a term. The student may use any future ordinary call whose close is at or after the eligibility decision time, including a call already open when the decision is recorded. The `eligibility-v2` CSV and the Registrar actions resource record this standing decision.
3. The registrar confirms enrolments. A clerk records C from the expected-enrolment list or through `enrolment-v1`; each confirmation is a **registrar event** with a dedupe key. Candidate downloads are optional, and corrections remain singular.
4. Each confirmed enrolment creates or resolves the student–thesis–term `TermEnrolment` and creates a call-level `ThesisAttempt` for the term and ordinary or additional `DefenceCall`; it starts as `ENROLLED`. Ordinary and additional-call attempts share the same `TermEnrolment` in the term. Statuses are `ACTIVE` and terminal `CLOSED`/`EXPIRED`/`CANCELLED`; only `ACTIVE` counts toward the one-active-per-student rule, and an earlier `ACTIVE` enrolment blocks a new term enrolment until terminal. Candidate and official eligibility never create a term enrolment or attempt, and a never-enrolled candidate has no attempt row. Late ordinary enrolment creates the ordinary attempt when none exists; the additional call creates a new attempt when its own enrolment is confirmed.
5. Normal ordinary enrolment requires a current positive standing eligibility decision effective before the call closes. A privileged manual ordinary enrolment may create or supersede the standing decision in the same transaction, with a mandatory reason, audit, and no duplicate eligibility email. Bulk CSV cannot grant eligibility.
5. After the enrolment period ends, a **committee run** proposes committees for all confirmed attempts in the term:
   - hard eligibility rules are applied;
   - fairness is optimized across the batch;
   - each assignment stores a rule trace and teacher-data snapshots.
   Late and additional enrolments trigger incremental runs with the same rules.
6. After committees exist, a **scheduling run** proposes defence appointments for the full call using the OR-Tools CP-SAT planner in §9.7, with rooms, slots, room blackouts, committee availability, supervisor conflicts, and the consecutive-service limit. Initial appointments may be provisional and become firm when the run is confirmed. Every appointment always includes date, time, and place.
7. All committee members, students, and—where configured—external advisors receive notifications.
8. If a committee or scheduling run has no feasible assignment for some thesis, it produces an explicit clerk task with diagnostics. Hard rules are never relaxed silently; any waiver is a privileged, reasoned, audited action.

### 8.3 Submission and approver approval

```mermaid
sequenceDiagram
    actor S as Student
    participant API as FastAPI
    participant W as Worker
    actor A as Approver
    actor C as Committee

    S->>API: upload manuscript and auxiliary files
    API->>API: create immutable submission version
    API-->>W: outbox event (manuscript submitted)
    W-->>A: email: review pending
    A->>API: record plagiarism and format checks
    A->>API: submit rubric evaluation and private notice
    A->>API: approve for defence
    API->>API: freeze version and grant committee access
    API-->>W: outbox event (approved for defence)
    W-->>S: email: approved for defence
    W-->>C: email: defence dossier available
```

Details:

- The **approver** is the advisor in modality A and the tutor in modality B. The external advisor in modality B is annotated but does not review in the application.
- A thesis is formally considered submitted for defence only after its manuscript is uploaded and the approver approves it for defence; normally both must occur before the call's submission deadline, except that exceptional Academic Administration approval by `VICEDEAN` may approve after the deadline under its own rule. Upload alone is not a formal submission for defence.
- A submission version contains one mandatory manuscript PDF and one optional auxiliary file, typically ZIP-like. The aggregate storage budgets are about 40 GB for manuscripts and 60 GB for auxiliary material; per-file limits are configurable inside those budgets. Validation enforces one mandatory PDF, at most one optional auxiliary file, size, media type, extension, and single-file/version structure; invalid uploads create no active version and leave any previous active version unchanged. Archive inspection and antivirus/malware scanning are deferred behind the validation port in Phase 3.
- Students may submit a revised version while the attempt is unapproved and the call's submission deadline has not passed; previous versions are retained. Only one version is active, and approval freezes the approved version. Once approved, no further version can be uploaded for that thesis/attempt; no approval reversal or reopen action exists in Phase 3. The student may view and download their own active and superseded versions; the current approver may view and download the active version and prior versions of the same attempt as read-only history; committee members see and download only the approved dossier version; superseded versions are never exposed to committee, public, or unrelated teachers. There is no hard version-count cap; per-file limits are enforced, aggregate budgets are monitored with capacity warnings, and versions are never automatically deleted.
- The approver must declare the plagiarism check and the format check before approving. No evidence file, report upload, or external reference is required: the approver declaration is the only evidence. Initially declarations are based on manual or external checks; later automation may supply or pre-fill them behind a port. Declarations are recorded only against an active submission version, never a draft upload. Only the current approver may record or alter the declarations, except that `VICEDEAN` may record missing declarations during exceptional Academic Administration approval while reusing valid existing current-approver records; clerks cannot record or alter them. Each declaration must record an affirmative passed/no-issue outcome with optional notes, and approval requires both affirmative declarations for the active version.
- The approver completes the **advisor rubric**, whose draft is editable until approval and then frozen/snapshotted with the approved version; a new version uploaded before approval requires fresh check declarations and a fresh advisor evaluation; once approved, no other version can be uploaded. The approver optionally attaches a private notice, which is frozen with the approved version and immutable after approval with no edit or reopen in Phase 3, and approves the active version for defence or does not approve it. The application has no request-changes action, reason field, state, notification, or endpoint; if any change is required, the approver must channel it by private conversation. If the approver does not approve, the attempt remains unapproved until the student submits a revised version before the deadline or the attempt expires. No explicit not-approved decision is recorded; the attempt remains `UNDER_REVIEW` while an active version is unapproved. No clerk administrator or other role may intervene in, reassign, reset, or override a stale or abandoned review; clerks retain read-only operational visibility under existing management-read rules. The private notice is visible to committee members only after approval, never to the student. The advisor evaluation itself is released to the committee only after the act closes.
- Once approved, the version is frozen and distributed through access grants. Downloads are authorized and logged.
- Approval creates the committee's **defence dossier**: the approved manuscript, auxiliary file, private approver notice, appointment and defence details when available. It does not include the submitted advisor evaluation. Committee access begins on approval and does not wait for a firm appointment; appointment and defence details appear when available. Committee replacement revokes the replaced member's grant and creates a new grant for the new current member while preserving logged access history.
- **Exceptional Academic Administration approval.** Only `VICEDEAN` with a mandatory reason and audit may approve an unapproved attempt with an active uploaded version before or after the deadline, including from `EXPIRED`, while no later attempt exists for the same thesis/term enrolment; no submission and `CANCELLED` attempts are ineligible; if an additional-call attempt exists, exceptional approval targets that current attempt rather than reviving the earlier one. The vice-dean records both check declarations and completes or records the advisor rubric using the same affirmative passed/no-issue, optional-note, completeness, weight, exact-arithmetic, and snapshot rules, reusing valid check declarations and a completed advisor evaluation already recorded by the current approver; only missing records are completed by exception. Approval freezes the active version, moves the attempt to `APPROVED_FOR_DEFENCE`, creates or refreshes the dossier and access grants, queues normal approval notifications, and records the actor, reason, prior state, exception, and deadline override in audit; the normal lock, no-reversal/no-reopen, notice, and visibility rules apply. Post-deadline approval suppresses/clears any unexercised `additional_call_eligible_at` visibility and reconciles a cancelled appointment. No general supervisor substitution, delegation, or clerk review reassignment is introduced.
- If the call's submission deadline passes without approval, the attempt expires and the student must confirm an additional enrolment to open a new attempt, unless the attempt is later approved through the exceptional Academic Administration path above while no later attempt exists.

### 8.4 Defence, evaluation, and honors

1. The president manages the act: opens it, records committee attendance and student attendance, and closes it.
2. If a member cannot attend, the act can proceed with two members. If the president is absent, one of the remaining members is recorded as acting president. The act stores the actual composition and adjusted weights; the committee record remains untouched.
3. Each participating member submits a private evaluation using the **committee rubric** (two-decimal 0.00–10.00 scores per dimension). Members cannot see each other’s drafts before the act is closed; after it is closed, the submitted committee evaluations and the advisor evaluation become visible to that defence's committee.
4. Optional **incidence minutes** are recorded per member. If any exist, the result becomes `PROVISIONAL` and requires vice-dean review before it is considered solid.
5. If the act cannot be evaluated, the responsible evaluator, or the Academic Administration in an exceptional *sua sponte* case, records `NP`; non-attendance is one possible basis, not the only one. `NP` is a final evaluation value, is a fail, and cannot receive MH.
6. Otherwise, the grade calculator applies the snapshotted **evaluation scheme**: the advisor note comes from the advisor rubric, the committee note is the mean of the participating members' notes, and the final note is the weighted mean using the scheme's global weights, quantized to two decimals. The pass mark is always 5.00. A two-member act uses the policy's adjustment and records the actual weights.
7. If the result passes and meets the honors threshold, the committee may file a **honors proposal**.
8. At the end of the term, the degree coordinator decides honors among proposals, respecting the maximum quota for the degree and term. The decision is audited and notified.
9. Once consolidated, the result is visible to the student, including the honors proposal and any MH distinction if one is granted. A **grade transfer task** is emitted for the registrar. A passing consolidated result moves the thesis to `COMPLETED`; a failed or `NP` result closes the thesis record as `CLOSED` and it is never reused; the student must begin a fully new procedure from the start.
10. A finished thesis becomes public by default after consolidation, unless an approved confidentiality window is active. Public release uses the allow-listed public projection and never exposes private notices, evaluations, or confidential files.

The result lifecycle is explicit: `UNRECORDED -> COMPUTED -> CONSOLIDATED` when no incidence exists, or `COMPUTED -> PROVISIONAL -> CONSOLIDATED` after vice-dean review. An `NP` result (with non-attendance as one possible basis) follows the same consolidation gate and is a fail. `UNRECORDED` means no final evaluation value has been recorded and is not `NP`. Only `CONSOLIDATED` results are student-visible or transferable to the registrar.

### 8.5 Additional call and failure

- Additional call is for theses whose ordinary manuscript is not approved for defence before the ordinary submission deadline. Eligibility is checked against the ordinary attempt status: the attempt must not have reached `APPROVED_FOR_DEFENCE` by that deadline. At that deadline, `additional_call_eligible_at` records the deadline instant (not the later worker-run time); an approved ordinary attempt keeps it null and hides the additional call, and a student with no ordinary attempt gets no flag. There is no separate eligibility record. A `CANCELLED` ordinary attempt receives no new automatic flag, while an existing field value remains visible per Q-012. It requires a new, specific enrolment, which creates a new attempt in the additional call. That attempt is a child of the same `ACTIVE` `TermEnrolment`; ordinary attempt expiry does not release the slot while the additional-call opportunity remains.
- The ordinary appointment is cancelled; the same committee is reused where members remain eligible and available. The additional call has its own submission deadline, rooms, and slots. Any replacement is validated against the same policy. Expiry cancels/reconciles any non-terminal ordinary appointment while preserving committee history and allows these reuse/replacement rules to run against the new attempt. Cancellation is immediate at expiry for both provisional and firm ordinary appointments; further ordinary scheduling is blocked, active scheduling runs exclude the expired attempt from new ordinary appointments, an unassigned or provisional committee does not delay expiry, and affected parties receive the consolidated expiry/cancellation notification. Approval and expiry serialize against the same attempt version/deadline check; the deadline worker is bounded, idempotent, repeatable, and safe after late runs or restarts. At the additional call's own submission deadline, an unapproved additional attempt expires without creating another eligibility flag; calendar and My Thesis use `additional_call_eligible_at` with no time-only fallback.
- Pre-Phase-3 attempts whose submission deadlines already passed are not silently expired or notified by the normal worker. Normal processing starts from the deployment cutover or excludes those attempts until an explicit owner-approved bounded backfill job runs, with a dry-run/report first, an audited apply, and notification suppression as settled in the P3.1/P3.4 specs. If an expired ordinary attempt is later exceptionally approved while no later attempt exists, the approval suppresses/clears unexercised additional-call eligibility visibility and reconciles any cancelled appointment; if an additional-call attempt already exists, exceptional approval targets that current attempt instead of reviving the ordinary attempt.
- If a committee considers the thesis failed, or the act closes without an evaluation, the result is a numeric fail or `NP`. The attempt closes when that result is consolidated. The failed thesis record is closed and is never reused. The student must begin a fully new procedure from the start; any topic reuse is subject to the topic-availability rules. A new procedure produces a new thesis and committee run.
- Honors are never carried over to a new procedure.

### 8.6 Incidences, appeals, and privileged corrections

Appeals and unstandard situations are handled by humans outside the application; the application provides a controlled way to reflect their outcome.

- Every correction goes through a **typed correction command** for a specific aggregate: thesis, attempt, committee, appointment, submission, evaluation, result, etc. The correction surface covers every mutable field; state rewinds use explicit reopen/correct actions rather than arbitrary assignment. For submission approval in Phase 3, approval is not reversible and no reopen action is exposed: once approved, no further version can be uploaded. Exceptional Academic Administration approval is a forward, reasoned, audited approval path under §8.3, not a reversal or reopen correction.
- Inscription and eligibility corrections are allowed only before dependent consequences exist. Uninscription is blocked when an eligibility decision, attempt, committee, or appointment exists; it returns the thesis to `PENDING_REGISTRAR_INSCRIPTION`, appends a `THESIS_INSCRIPTION_CORRECTED` event, and opens a new inscription task. Eligibility recording and correction are blocked after any attempt exists. Corrections do not cascade; late removal or replacement of a term enrolment is a Phase 3 lifecycle correction under the `TermEnrolment` aggregate. It is performed by `CLERK_ADMIN` or `SUPERUSER` as a single actor with no four-eyes step.
- Correction permissions are administrator-only: `INSCRIPTION_CORRECTION` and `ELIGIBILITY_CORRECTION` belong to `CLERK_ADMIN` and `SUPERUSER`. `CLERK_PLAIN` retains initial eligibility recording but not corrections.
- A correction carries the target ID, expected version, the requested changes, a mandatory reason, and the actor identity.
- The aggregate is loaded, the change is applied, and **all invariants and state transitions are revalidated** exactly as in a normal workflow.
- Derived values (grades, honors quotas, access grants) are recalculated or explicitly marked for recalculation.
- The correction is written to the audit log with before/after values. Sensitive corrections—grades, committee composition, result confirmation—require a second privileged approval (four-eyes).
- Hard deletion is not supported for ordinary corrections. The only hard-delete path is the approved retention expunge described below; drafts may be discarded, and academic records are otherwise voided, superseded, or corrected with history.
- No direct SQL console or generic table editor is exposed, because it would bypass invariants and audit. The superuser has full application powers, but still acts through audited commands and invariant checks.

This fulfils the requirement that a privileged user can change any record while guaranteeing data-model invariants, without turning the application into an ungoverned database front end.

### 8.7 Confidentiality and public release

Confidentiality is an administrative restriction on public access, not an intellectual-property decision.

1. A topic may be marked confidential with one of the closed reasons and a written justification:
   - non-anonymizable personal data: 2 years;
   - confidential industry contract: 2 years;
   - invention or patent intention: 6 months.
2. The vice-dean reviews the reason and justification **before the topic can open**. Without approval, a topic that needs confidentiality stays in `DRAFT` or `CONFIDENTIALITY_APPROVAL`. Rejection or withdrawal returns it to `DRAFT`; a substantive edit invalidates the approval and requires a new decision. The decision is audited.
3. Approval records the decision maker, reason, window, and decision time. Phase 1 does not store attachments; the window is recorded for the later public-release phase and is not yet expired automatically.
4. The confidentiality window will be anchored to publication/result consolidation by default in the public-release phase; the stored decision remains the historical record.
5. Finished theses are public by default after consolidation unless an approved, unexpired confidentiality window applies. Public metadata for theses in development includes title, degree, credits, abstract, supervisors, committee, defence appointment, and confidentiality status, as listed in the public information requirement. Manuscripts and auxiliary files are public only when the thesis is published and not confidential.
6. Private notices, evaluations, and confidentiality evidence are never part of the public projection.

## 9. Committee appointment engine

Committee appointment is the most rule-dense part of the system. It is designed as an explicit, inspectable batch process rather than an implicit query. One defence is served by exactly one committee; the same committee may serve the ordinary and additional defence of the same thesis, but a new procedure after failure requires a new thesis record and a new run.

### 9.1 Inputs

- Term and call.
- All attempts with confirmed enrolment and no active committee.
- Thesis: degree, level, modality, main and secondary area, student, supervisor set (advisor, co-advisor, tutor, including any external advisor), and approver.
- Teachers: knowledge areas, degrees taught, full-time status, and current service history.
- Committee policy version for the term and degree level.
- Defence scheduling inputs—rooms, room blackouts, slots, and teacher availability—are handled by the scheduling run in §9.7.

### 9.2 Hard constraints

These can never be relaxed silently:

| Rule | Default interpretation |
|---|---|
| No supervisor | Candidate set excludes every `ThesisSupervisor` link: advisor, co-advisor, and tutor. An external advisor is not a teacher and is never a committee candidate. |
| Full-time professors only | `teacher.full_time_snapshot = true`. |
| President and first vocal teach on the thesis degree | Both have a `TeacherDegree` link to the thesis degree. |
| President area | `P ∩ T ≠ ∅`, where `P` is the president’s area set and `T` is the thesis area set. |
| First vocal area | `V ∩ T ≠ ∅`, where `V` is the first vocal’s area set. |
| Main area coverage | `m ∈ P ∪ V`, where `m` is the thesis main area. At least one of the president and first vocal covers the main area. |
| Second vocal, degree level | Degree theses: `S ∩ T = ∅` (no area in common). Master theses: `S ∩ T ≠ ∅` (at least one area in common). |
| Distinct members | No teacher appears twice in the same committee. |
| Additional-call continuity | The ordinary committee is reused for the additional call unless a member is unavailable or no longer eligible; any replacement is validated against the same rules. |
| No duplicate service in the same act | A teacher cannot be in two committees scheduled at overlapping times (configurable availability rule). |

The area rule is now explicit and implemented as set operations. The engine stores a **rule trace** per member, and the policy records the exact rule version used. The master second-vocal difference is the only degree-level variation stated in the requirements; any further variation is a policy change, not an undocumented interpretation.

### 9.3 Soft constraints

Optimized, not guaranteed:

- Similar number of committee services across teachers over a rolling window (configurable, for example the current and previous academic years).
- Fair distribution of president vs vocal roles.
- Preference for teachers who have not served recently.
- Avoiding overload in a single defence period.

### 9.4 Algorithm

1. **Candidate generation.** For each thesis, generate eligible `(president, first vocal, second vocal)` triples. With a few dozen teachers per area, enumeration is small.
2. **Batch planning.** Solve all theses in a term together so fairness is global. Start with deterministic backtracking plus greedy repair, ordered by most-constrained thesis first.
3. **Objective.** Minimize the maximum weighted service count, then minimize variance; break ties deterministically by least-recently-served and stable teacher ID. Store the weights in the policy.
4. **Persistence.** Assignments are written in a `CommitteeRun` with members, role, area/degree snapshots, and a human-readable explanation for each choice.
5. **Infeasibility.** If a thesis has no valid triple, the run reports the blocking constraints. No hard constraint is auto-relaxed. A clerk receives a task. If policy defines an exception path, a privileged waiver requires a reason, is audited, and is visible on the run report; otherwise no appointment is made.
6. **Escalation.** If batch size or constraints grow, the planner interface allows replacing backtracking with an OR-Tools CP-SAT or min-cost-flow solver without changing the domain model.

The run is idempotent and can be triggered for the main enrolment wave after the window closes, or for an individual late or additional enrolment.

### 9.5 Snapshots and revalidation

Teacher attributes change: someone retires, stops being full-time, or starts teaching another degree. Appointment decisions must remain explainable:

- Store `full_time`, `area_ids`, `degree_ids`, and role weights **as they were at appointment time**.
- Later changes do not retroactively invalidate an appointment.
- Replacements and additional-call reuse are revalidated against the current policy; the run or appointment records what changed.
- Fairness service counters count completed services and exclude cancelled appointments. Teacher service statistics separately count confirmed attendance and non-attendance, as required by the public-information section.

### 9.6 Absence at the defence

The committee is a planning entity; the act is a historical record.

- `DefenceAct` records who actually attended.
- If the president is absent, the act records which member became acting president.
- Weights are adjusted according to the evaluation policy and stored in the result input snapshot.
- If an incidence minute exists, the vice-dean reviews the act before the result is confirmed.
- If two or more members are absent, the defence cannot proceed as a valid act; it is rescheduled and the incidence is recorded.
- The original committee rows stay as appointed, so service counting and audit remain accurate.

### 9.7 Defence appointment scheduling

Scheduling is separate from committee appointment. When a committee is assigned, the attempt may receive a **provisional** appointment. A call-wide **scheduling run** then optimises all appointments for that call and turns the feasible plan into firm appointments. Moving a provisional appointment notifies the affected actors.

Inputs:

- the defence call, its submission deadline and defence period;
- rooms and room blackouts for the call;
- defence slots;
- committees and their actual member sets;
- all thesis supervisors (advisor, co-advisor, tutor), including external advisors;
- already confirmed appointments and the scheduling policy.

Hard constraints:

- every appointment fits a defence slot and an available room inside the call period;
- a room hosts at most one defence at a time;
- a committee member is in at most one defence at a time;
- no two simultaneous defences involve the same thesis supervisor, so directors, co-directors, and tutors can attend their students' acts;
- no committee member exceeds the policy's maximum number `K` of consecutive defence acts;
- additional-call appointments use the same committee where possible, fit the additional call, and do not conflict with any confirmed appointment.

The preferred batch planner is **OR-Tools CP-SAT**, isolated behind a `SchedulingPlanner` port. The planner reads a consistent snapshot of the call, builds the model with the hard constraints above and the policy objective, and runs in the worker—not in an API request. It uses a fixed seed, fixed search parameters, and deterministic tie-breaking; because a wall-clock limit can make the solver's internal search vary, the persisted plan and diagnostics are the authoritative record. The objective minimises the number of changes from provisional appointments, then room/slot fragmentation and unnecessary gaps.

A run stores the solver name/version, model parameters, seed, time limit, status (`OPTIMAL`, `FEASIBLE`, `INFEASIBLE`, `UNKNOWN`), objective value, and diagnostics in `SchedulingRun`. A feasible plan is revalidated against current data in the commit transaction; if the snapshot is stale, the run is rejected or re-planned and no partial plan is committed. Infeasibility or an unknown result produces per-thesis diagnostics and a clerk task; no hard constraint is relaxed silently, and manual intervention is audited and revalidated. The run is idempotent.

### 9.8 Committee replacement

Committee replacement is an exception procedure for incidences, not a batch re-run.

- A teacher may file a **committee issue** (incompatibility) against an appointment. The vice-dean or a designated chair handles the human process; the application records the issue, its reason, and the resulting replacement.
- A replacement request has a mandatory reason, the old committee, the affected appointment, and the requested new member or full committee. It requires privileged approval.
- The replacement uses an **online solver** for that single thesis. All hard committee constraints, current teacher data, room/slot availability, supervisor conflicts, and service limits are revalidated.
- The old committee and appointment are preserved as history; the new committee supersedes them. Once the replacement is solid, all involved actors are notified.
- Teacher incompatibility counts and replacement history feed the teacher service statistics described in §12.3.

### 9.9 <mark class="revision">Teacher duty agenda and calendar export</mark>

<div class="revision">

> **Status:** Implemented 2026-12-24 under Amendment 003; see [amend-003.md](./delivery/phase-3/amend-003.md).

The teacher's personal **Agenda** is one read projection over confirmed TFE duty appointments. It covers the upcoming window plus the past 30 days and contains only appointments where the caller is a committee member or has an existing `ThesisSupervisor` relationship (`ADVISOR`, `CO_ADVISOR`, or `TUTOR`) with the student's thesis. It is teacher duty only: provisional appointments stay internal to staff management reads, and a dual-profile teacher/student does not see their own student defence in the teacher agenda or export. Role context distinguishes committee roles (president, first vocal, second vocal) from supervision roles. The legacy personal appointments read adds the same role context and applies the same teacher-duty-only scope when the caller has a teacher profile.

`/my-defence` uses two tabs: **Agenda** first and active by default, and **Committee participation** second (active memberships plus approved availability exclusions when present). The left navigation rail exposes a direct **Agenda** entry opening the agenda without an intermediate page or submenu. Upcoming appointments show first; past appointments are grouped under **Past appointments · last 30 days** and carry an explicit **Past** badge with muted treatment. Rows link to the thesis and, for committee service when authorized, the dossier, carrying `from=agenda` return context.

Calendar identity and revision state are persisted rather than derived from appointment rows:

- `DefenceCalendarEvent` has one row per attempt with a stable `event_key` (`defence-<attempt_id>@tfemngr`), a monotonic `revision`, and the state-based `last_modified_at`.
- `DefenceCalendarParticipant` records each teacher's participation in that event, the last appointment row used for the projection, and optional removal metadata (`removed_at`, `removed_revision`) for bounded cancellation tombstones.
- Confirmation, bulk confirmation, reschedule, cancellation, committee replacement, deadline expiry, and exceptional-approval reconciliation advance the revision only on real confirmed-appointment changes; provisional moves never touch it. A replaced-out teacher keeps a tombstones bound and a newly added teacher receives an active event under the same logical defense UID.
- Migration `0047_defence_calendar_agenda` backfills existing latest confirmed or cancelled appointments with committee and internal supervision participants and has a clean downgrade.

`GET /api/v1/me/defence-agenda` serves the paginated agenda with `attempt_id`, `role_kind`, `role`, and `is_past`. `GET /api/v1/me/defence-agenda.ics` serves the same projection as an authenticated `text/calendar` attachment (`tfe-duty-agenda.ics`). The serializer is deterministic: chronological event ordering, RFC 5545 UTF-8 escaping and 75-octet folding, CRLF line endings, school-timezone wall-clock slot conversion to UTC (DST-safe), state-based `DTSTAMP` and `LAST-MODIFIED`, stable `UID`, and monotonic `SEQUENCE`. Cancelled or removed-participant events remain as `STATUS:CANCELLED` tombstones within the bounded 30-day window and then expire from the export. The `ETag` is a SHA-256 digest of the deterministic body and supports `If-None-Match` returning `304`.

Event content is standard only: thesis title, student name, teacher role, room, start/end time, and an app link. Abstracts, private notices, evaluation data, other people's email addresses, and attendee/organizer invitations remain excluded. There is no automatic subscription service, capability URL, feed endpoint, or token persistence; authenticated download from a valid session is the sole delivery mechanism. Calendar clients vary in whether and when they apply updates or cancellation records on re-import, so the documented behaviour is bounded and the application remains the source of truth.

</div>

## 10. Integrations

### 10.1 Registrar bridge

The registrar bridge is a **durable, bidirectional, human-operated bus**. Academic actions follow the same sequence: the application prepares a candidate (**A**), the official act happens outside the application (**B**), and the application records the external fact as a consignation (**C**). The individual transport for C is the **Registrar actions** UI resource on the thesis; the bulk transport is versioned CSV.

```mermaid
flowchart LR
    App[Application state] -->|A: task, run, or derived read| Work[Candidate]
    Work --> Actions[Registrar actions UI]
    Work --> Prefill[Candidate CSV prefill optional]
    Actions -->|B: manual operation| Registrar[Registrar applications]
    Prefill -->|B: manual or AIS completion| Registrar
    Registrar -->|results and events| Actions
    Registrar -->|results and events| Import[CSV import]
    Actions --> Inbox[(registrar_event)]
    Import --> Inbox
    Inbox --> Command[Shared C command]
    Command --> App
```

Design principles:

- **No direct connection now.** The application never calls registrar systems, and clerks never edit the application database directly.
- **A is not an event.** Inscription A is an automatic task created inside the agreement transaction. Eligibility A is an explicit term candidate run. Enrolment A is a derived read model over official eligibility, the open call, and the absence of an attempt. Only actions that need durable external work create tasks.
- **Outbound work is a task.** The durable `RegistrarTask` is created directly inside the agreement transaction; the task row is the durable bus record and the clerk transport is manual. Eligibility and enrolment candidate lists are not task queues.
- **Inbound facts are events.** A clerk records what the registrar communicated; the event is stored, deduplicated, validated, and applied. A singular direct event may have no task link; a bulk inscription event links to its existing inscription task. An import batch is transport, not a task.
- **One C command.** The individual and bulk transports call the same domain command. The transport decides how rows arrive, never the resulting decision, attempt, event, audit, or notification.
- **Candidate downloads are optional.** Eligibility and expected-enrolment worklists may offer a prefilled version of the import template. An Academic Information System file or a manually prepared file is accepted without a prior download, snapshot id, or export token.
- **Corrections are singular.** Eligibility supersede, enrolment cancellation, and same-call re-enrolment are recorded through the individual resource with reason, reference, and audit. Bulk templates reject correction rows.
- **Stable contracts.** Payloads use schema versions, internal IDs, and clearly marked external references. The future API adapter consumes the same task/event types.
- **Idempotency.** Tasks and events have dedupe keys and external references; applying the same event or row twice has no additional effect.
- **Reconciliation.** Items that cannot be applied automatically become reconciliation records with a visible reason.
- **Audit.** Every task completion and every inbound event records the clerk, time, external reference, and notes.

| Direction | Task/event type | Payload highlights |
|---|---|---|
| Outbound | Thesis inscription (`THESIS_INSCRIPTION`) | Student registrar ID/name, degree codes, thesis title, approver, modality, credits, confidentiality status, selected academic year, external reference, dedupe key. |
| Candidate prefill | Eligibility list | Term, student and thesis context, blank result fields; optional download of `eligibility-v2`. |
| Candidate prefill | Expected enrolments | Term, call, student and thesis context, blank outcome fields; optional download of `enrolment-v1`. |
| Outbound | Export grade transfer | Student, thesis, final grade, call, result reference. |
| Inbound | Thesis inscription confirmed/rejected (`THESIS_INSCRIPTION_CONFIRMED`/`THESIS_INSCRIPTION_REJECTED`) | Task, thesis, academic year, external reference, structured rejection reason, notes, clerk, dedupe key. Bulk rows complete existing tasks. |
| Inbound | Thesis inscription corrected (`THESIS_INSCRIPTION_CORRECTED`) | Thesis, reason, external reference, event time; returns the thesis to pending inscription and opens a new task. |
| Inbound | Eligibility recorded/corrected (`ELIGIBILITY_RECORDED`/`ELIGIBILITY_CORRECTED`) | Student, thesis, result, reason, external reference, decision date; corrections supersede the current standing decision. |
| Inbound | Enrolment confirmed/reactivated/cancelled (`ENROLMENT_CONFIRMED`/`ENROLMENT_REACTIVATED`/`ENROLMENT_CANCELLED`) | Student, thesis, term, call, source, dates, external reference, late reason or cancellation reason. |
| Inbound | Student/teacher onboarding | Name and surname, corporate `UserId`, ID-card number, registrar user ID for students, degree, corporate email. |
| Inbound | Academic record update | Student, degree, relevant record snapshot. |

The bridge separates work items from transport. A thesis inscription task is one durable external work item per thesis. A bulk inscription file references existing task ids and completes many tasks, but the batch has no task header and creates no tasks. Eligibility and enrolment import batches are also transport records with per-row outcomes. A singular Registrar action and a bulk row share the same C command and event contract.

Student and teacher onboarding is also an inbound batch: the registrar data supplies name and surname, corporate `UserId`, ID-card number (optional), unique registrar user ID for students, degree, and corporate email. A `Person` record is created or matched by email; the student/teacher profile and, later, the account link to the same person. A student is added when clerks consider them eligible to begin the thesis procedure. There is no self-registration and no user-created account; the person activates access by proving control of the corporate email. Teachers follow the same pattern. Staff accounts are created and managed through the administration interface.

**Bulk CSV contract.** CSV is the supported bulk transport for inscription, eligibility, enrolment, people onboarding, and grade-transfer batches, not an afterthought:

- UTF-8, comma-separated, one header row, and a versioned column set. A template is downloadable from the clerk console.
- Every row carries the internal reference and the registrar's external reference; the latter is the idempotency key for inbound events. Inscription rows use `task_id` and `task_version` to complete an existing task.
- Eligibility and expected-enrolment worklists may download a prefilled import template. The download is optional, editable, and inert; any valid AIS or manually prepared file is accepted.
- Corrections are not bulk rows. A row that would supersede a current decision or reactivate a cancelled attempt is rejected and points to the individual resource.
- Uploads are validated in a dry run before apply. Validation checks required columns, degree/term membership, duplicates, unknown IDs, task status, and value ranges.
- Applying a file reports per-row outcomes rather than failing the whole batch, unless the task is explicitly configured as all-or-nothing. Re-uploading the same file or row is idempotent.
- The file checksum, uploader, row count, and outcome summary are audited. Files contain personal data and follow the same retention and access rules as the rest of the application.


### 10.2 Email notifications

Email is an official channel and must not be lost. It follows the same outbox pattern:

1. A use case writes a notification intent (an outbox row) in the same transaction as the state change.
2. The worker claims pending notifications with an atomic update.
3. The worker renders a versioned template, sends through the Google Education SMTP adapter, and records the delivery attempt.
4. Failures retry with exponential backoff; exhausted messages go to a dead-letter view for manual resend.
5. A dedupe key prevents duplicate reminders for the same entity, event, and deadline.

Notification triggers include:

- Topic state changes that affect another person: publishing notifies the co-advisor or external advisor with the advisor or tutor name, title, and degrees offered; assignment alone sends nothing, returns after inactivity or a degree disable, and request cancellation. Publishing a topic does not email the owner; returning a topic from the owner's own action does not email the actor.
- Topic request received, accepted, rejected, withdrawn, or cancelled after degree disablement. When one student is assigned the topic, other requesters are told that the topic went to another student and that their request is closed so they can apply elsewhere. If the assignment later fails and the topic is published again, those students are told that the topic is available and that they can request it again.
- Student agreement completion and the registrar's confirmation.
- Student rejection of a draft thesis, which deletes the draft, marks the accepted request rejected, publishes the topic again, and notifies the owner.
- Registrar rejection, which notifies the student and every supervisor with the structured reason and clerk details, removes the thesis from the active workflow, publishes the topic again, and keeps all requests with the accepted request returned to pending.
- External advisor publication notice for a modality B topic.
- Eligible to enrol and enrolment confirmed.
- Committee appointed, replaced, defence scheduled, rescheduled, or cancelled.
- Manuscript submitted and approved for defence; there is no change-request notification because required changes are communicated privately. Submission queues a review-pending notice to the current approver; approval notifies the student and the current committee when the dossier is available; there is no not-approved notification. Reminders are idempotent per entity, event, and deadline. Exceptional Academic Administration approval follows the normal approval notification and dossier path and records the exception and deadline override in audit; exact recipients and templates are settled in the P3.4 spec.
- Reminder to the approver (advisor or tutor) when a manuscript has waited too long before the deadline.
- Reminder to the student about approaching submission deadlines.
- Ordinary and additional-call deadline expiry notifies affected parties per the notification policy with a consolidated message; reason, timestamp, and audit are recorded. Exact expiry recipients, reminder lead times, and escalation are settled in the P3.4 spec; reminders remain idempotent across worker restarts. Expiry that cancels a provisional or firm ordinary appointment includes that cancellation in the same consolidated expiry message rather than sending a separate cancellation email; committee history and the additional-call reuse/replacement path remain visible.
- Reminder to committee members about pending evaluations and consecutive-service limits.
- Result consolidated, honors proposed, and honors awarded.
- Vice-dean review required for an incidence minute, confidentiality request, or committee replacement.
- Confidentiality approved, rejected, or expired.

Time-based reminders are generated by the worker from the term calendar and the current state of attempts. They are idempotent by construction: the same reminder for the same entity and deadline is never sent twice.

Workflow notifications are actor-silent: they are sent only to a person whose state changed or who has a pending action, never to the person who performed the action. The same action must not generate multiple emails to one recipient; the request-acceptance notice includes the pending student acceptance, and other requesters receive one assigned-to-another-student message instead of a separate cancellation email. Co-advisor and external-advisor notices are sent only when the topic is published, not when the relation is created or edited. Recipient suppression is by canonical person, not email or role, and role queues exclude the actor. Security/account messages are the exception and always reach the account owner. The full event matrix is in the [notification policy](guides/notification-policy.md).

Registered users cannot choose which notifications they receive; the policy sends every applicable notification. External advisors may receive a policy-configured subset when an email address is recorded, but never receive an account or access to the application. Notification templates are localized in Catalan and English and follow the recipient's language preference.

Email is delivered through the university's Google Education mail service, so the adapter is deliberately narrow. It uses a dedicated sender identity, TLS, and credentials from the secret store. The worker monitors standard Google quotas, authentication failures, and bounces; if a quota or deliverability problem appears, sending remains queued and a fallback university email API can replace the adapter without changing notification logic. The estimated 3,200–6,400 messages per year are small in aggregate, but deadline reminders can burst.

### 10.3 Future adapters

The following are deliberately behind ports so they can be added without domain changes:

| Port | Current implementation | Future implementation |
|---|---|---|
| Registrar gateway | Clerk console task/event bus with CSV bulk exchange | Direct API or file exchange adapter. |
| Plagiarism/format check | Approver declaration only; no evidence upload | External service call or automated check adapter. |
| File storage | Local content-addressed volume | S3-compatible object storage. |
| Email | Google Education SMTP adapter | University email API. |
| Identity | Local accounts and sessions | Corporate OIDC provisioning and deprovisioning. |

## 11. Interfaces

### 11.1 API design

- REST over HTTPS, JSON, versioned as `/api/v1`, OpenAPI 3.1 generated from FastAPI.
- Resource reads plus explicit **action endpoints** for lifecycle transitions, because transitions carry rules and side effects.

| Area | Endpoint examples |
|---|---|
| Session and profile | `GET /me`, `GET /my-tasks` |
| Academic catalog | `GET /terms`, `GET /terms/{id}/calls`, `GET /degrees`, `GET /knowledge-areas`, `GET /rooms` |
| Topics | `GET /topics`, `GET /topics/form-options`, `POST /topics`, `PATCH /topics/{id}`, `POST /topics/{id}/open`, `POST /topics/{id}/re-enable`, `POST /topics/{id}/disable`, `POST /topics/{id}/confidentiality-requests` |
| Topic requests | `GET /topic-requests`, `POST /topics/{id}/requests`, `POST /topic-requests/{id}/withdraw`, `POST /topic-requests/{id}/accept`, `POST /topic-requests/{id}/reject` |
| Theses | `GET /theses/{id}`, `POST /theses/{id}/agreement/accept`, `POST /theses/{id}/agreement/withdraw`, `POST /theses/{id}/reject` |
| Confidentiality | `GET /confidentiality-requests`, `POST /confidentiality-requests/{id}/decide` |
| Attempts and enrolment | `POST /terms/{term_id}/eligibility-runs`, `GET /eligibility`, `GET /theses/{thesis_id}/attempts`, `GET /attempts/{id}`, `POST /attempts/{id}/cancel`, `GET /me/term-calendar` |
| Committee | `POST/GET /defence-calls/{call_id}/committee-runs`, `GET /committee-runs/{run_id}`, `GET /committee-calls`, `GET /committee-console`, `GET /committee-issues`, `POST /committees/{committee_id}/issues`, `POST /committee-issues/{issue_id}/accept`, `POST /committee-issues/{issue_id}/dismiss`, `GET /committees/{committee_id}/replacement-candidates`, `POST /committees/{committee_id}/replacements`, `GET /committee-replacements`, `POST /committee-replacements/{replacement_id}/retry`, `POST /committee-replacements/{replacement_id}/reject` |
| Scheduling | `POST/GET /defence-calls/{call_id}/scheduling-runs`, `GET /scheduling-runs/{run_id}`, `POST /scheduling-runs/{run_id}/confirm`, `POST /defence-appointments/{id}/confirm`, `POST /defence-appointments/{id}/move`, `POST /defence-appointments/{id}/reschedule`, `POST /defence-appointments/{id}/cancel`, `GET /defence-appointments/{id}/target-slots`, `GET /defence-calls/{call_id}/appointments`, `GET /scheduling-console` |
| <mark class="revision">Teacher agenda</mark> | <mark class="revision">`GET /me/defence-agenda`, `GET /me/defence-agenda.ics` (authenticated download, ETag/304; no subscription or feed route)</mark> |
| Submission | `POST /attempts/{id}/submissions`, `POST /submissions/{id}/approver-review`, `POST /submissions/{id}/approve` |
| Defence | `POST /defence-appointments/{id}/act`, `POST /defence-acts/{id}/evaluations`, `POST /defence-acts/{id}/incidence-minutes` |
| Schemes and rubrics | `GET /evaluation-schemes`, `GET /evaluation-schemes/{id}`, `POST /admin/evaluation-schemes` |
| Results and honors | `POST /results/{id}/confirm`, `POST /honors/proposals`, `POST /honors/decisions` |
| Registrar console | `GET /registrar/tasks`, `GET /registrar/tasks/{id}`, `POST /registrar/tasks/{id}/complete`; `GET /registrar/theses/{id}/actions`, `POST /registrar/theses/{id}/eligibility`, `POST /registrar/theses/{id}/enrolment-confirmations`, `POST /registrar/theses/{id}/uninscription`; `GET /registrar/inscription-candidates.csv`, `GET /registrar/terms/{id}/eligibility-candidates.csv`, `GET /registrar/terms/{id}/enrolment-candidates.csv`; `GET /eligibility`; CSV templates and imports. |
| TFE overview | `GET /tfe-overview/topics`, `GET /tfe-overview/theses?scope=ALL`, and `GET /tfe-overview/committee-defence` with `/{thesis_id}/history` for vice-deans, degree coordinators with exact degree scopes, and staff. Topics lists only requestable open topics without a current thesis; theses lists current theses excluding cancelled records. Read-only. |
| Student thesis | `GET /my-thesis` returns the signed-in student's current thesis, including a rejected tombstone, or `null` when none exists. |
| Public information | `GET /public/theses`, `GET /public/theses/{id}`, `GET /public/kpis` |
| Teacher statistics | `GET /teacher/service-stats`, `GET /teacher/committee-issues` |
| Administration | `GET /admin/settings`, `GET /admin/settings/topic-inactivity`, `PUT /admin/settings/topic-inactivity`, `POST /admin/corrections`, `GET /admin/audit`, `POST /admin/users`, `POST /admin/retention-runs`, `GET /admin/retention-exports` |

Conventions:

- Errors use RFC 9457 `application/problem+json` with a stable `code` (`INVALID_TRANSITION`, `COMMITTEE_INFEASIBLE`, `STALE_VERSION`, `NOT_AUTHORIZED`), a human-readable `detail`, `errors[]` for field issues, and a `trace_id`.
- Commands that can be retried use an `Idempotency-Key` header.
- Mutations on versioned aggregates require an expected version (`If-Match` or body field) and return `409` on staleness with the current representation.
- Lists use cursor pagination and explicit filters; no unbounded queries.
- File uploads use multipart to the API, never direct-to-public paths; downloads stream through an authorization check.
- The OpenAPI document is the contract. The frontend client is generated in CI, and schema drift fails the build.

### 11.2 Frontend architecture

- **Stack:** React + TypeScript + Vite, React Router, TanStack Query, React Hook Form + Zod, generated API client, optional component library.
- **State:** server state belongs to Query; local UI state stays local. No global store unless a real cross-cutting need appears.
- **Layouts by role:**
  - student: dashboard, published topics for the enrolled degree, my requests, my thesis agreement/status; later submission and result;
  - teacher: my topics, topic creation/editing, request inbox, agreement review, advisees/tutees, committees, evaluations, service statistics;
  - clerk (CLERK_ADMIN/CLERK_PLAIN): registrar actions and imports, people onboarding, eligibility/enrolment, committee runs and replacement review, scheduling and appointments, teacher availability, rooms/slots/blackouts, operational settings read;
  - coordinator: degree-scoped TFE overview and later honors decisions; no Phase 1 honors screen;
  - vice-dean: confidentiality review, committee issue decisions, school-wide TFE overview; later incidence review, corrections, KPIs, audit;
  - superuser: bootstrap, user management, topic-inactivity policy, retention, audit;
  - public: thesis directory and aggregated KPI page.
- **Patterns:** generated client, query keys per aggregate, mutation invalidation, explicit handling of `409` conflicts, upload progress with mandatory-PDF/optional-auxiliary validation, deadline countdowns from server time, accessible forms with server-side validation as the source of truth.
- **Authorization:** route guards improve usability, but every server endpoint re-checks permissions. Hiding a button is not a security control.
- **Internationalization:** all user-facing strings in translation files, with Catalan and English available; Catalan is the default and English is the fallback. Code, identifiers, and internal documentation remain English. Dates and deadlines render in the school timezone with the UTC instant clearly available for audit. Email templates are localized too.
- **Accessibility:** WCAG 2.1 AA target; keyboard navigation and screen-reader labels for forms, tables, and rubrics.
- **Testing:** Vitest + Testing Library for components and forms; Playwright for critical end-to-end flows.

### 11.3 Authentication and authorization

- **Local accounts are the first implementation**, placed behind an `IdentityProvider` port. Passwords are stored with Argon2id and a per-user salt; password policy, breached-password checks, and rate limiting are enforced server-side.
- Every account has two identifiers: the internal UUID used by foreign keys, and the external corporate `UserId` used to sign in and shared with other corporate services. `UserId` is unique, normalized for lookup, and immutable in normal operation. Email is a separate unique corporate contact address; changing it does not change the login identifier.
- A shared `Person` record stores first name, surname, corporate email, and an optional informative ID-card number. `auth_user` stores the login identity and credentials and links one-to-one to that person. The ID-card value is an unvalidated string: several legal document types exist, so it is not an authentication factor, is not unique, and may be omitted. `display_name` remains a derived compatibility field for existing screens and audit projections.
- Students and teachers are provisioned from registrar data as a `Person` plus the appropriate student/teacher profile, with name, surname, corporate email, optional ID-card number, degree, and, for students, a unique registrar user ID. Account activation links their corporate email and login ID to the existing person. Accountless profiles remain valid until activation; no duplicate person is created.
- Staff accounts are created and managed through the application's administration interface. Each staff account also has a `Person` record. The first deployment starts with a single **superuser** who bootstraps the system; subsequent superusers, clerk accounts, and role assignments are audited. At least one active superuser must always remain; deactivating the last one is rejected. Until a second privileged account exists, four-eyes corrections remain unavailable rather than being silently downgraded.
- Teacher contextual roles—advisor, co-advisor, tutor, committee president, and committee vocal—are relationships on the thesis, supervisor, and committee records, not entries in the authentication role catalogue. Adding them to `Role` would confuse account authorization with per-thesis responsibility.
- Sessions are server-side in SQLite and can be revoked. The browser receives an HttpOnly, Secure, SameSite session cookie; CSRF protection is required for cookie-authenticated mutations.
- Authentication endpoints are rate-limited and temporarily locked after repeated failures. TOTP is mandatory for superusers and clerk administrators. Staff and Teacher accounts use a superuser-controlled per-account requirement; student-only accounts are entirely outside MFA. If profile changes remove the last eligible Staff or Teacher role, MFA state is cleared.
- Administration is person-centric. Every non-external person receives an enabled account with no password; the account owns the corporate login ID, roles, MFA state, and disabled/access-expiry metadata. External persons remain accountless. The `/admin/people` directory joins the canonical person, teacher/student/external relationship, account state, and responsibilities; it never requires administrators to manually link an account to a profile.
- First login and forgotten passwords use the same self-service flow: a generic request sends a one-time set/reset link to the corporate email. There is no invitation object. A superuser may set a temporary password as an audited delivery fallback. Disabling an account revokes sessions; re-enabling it clears the password and starts a fresh first-login flow. Student accounts carry an access-expiry date for the TFE closure rule.
- A future corporate OIDC integration is an adapter, not a redesign. It links an existing person to an external subject after verified-email or administrator confirmation, and maps directory groups to the same role assignments.
- External persons are accountless `Person` rows with an external-person profile. If an email is recorded, they may receive configured notifications only.

The role model is deliberately small:

| Role | Applies to | Main capabilities |
|---|---|---|
| `SUPERUSER` | System account | Full application powers through audited commands; bootstrap, user management, settings, retention, audit. Still bound by domain invariants. |
| `CLERK_ADMIN` | Clerk | Registrar actions and corrections, including eligibility/inscription corrections and privileged manual enrolment with implied eligibility, term-enrolment removal/replacement lifecycle corrections, bulk import/export, people onboarding, user management, operational-settings read. |
| `CLERK_PLAIN` | Clerk | Registrar actions and bulk import/export; no cancellation correction, implied eligibility grant, user administration, or settings write. |
| `VICEDEAN` | Teacher, school-wide assignment | Incidence review, confidentiality approval, committee replacement, corrections, oversight across the school. Also exceptional Academic Administration approval: record missing check declarations and complete/record the advisor rubric by exception, and approve an unapproved attempt with an active version before or after the deadline including `EXPIRED` while no later attempt exists, with mandatory reason and audit; no general supervisor substitution or delegation. |
| `TEACHER` | Teacher | Own topics and co-advised read-only topics, request decisions, automatic agreement signing when accepting a request, advisees/tutees, committee work, evaluations, service statistics. |
| `DEGREE_COORDINATOR` | Teacher, degree-scoped assignment | Honors decisions and degree-level oversight for the assigned degree(s). |
| `STUDENT` | Student | Published topics for the enrolled degree, one active request, the remaining thesis agreement acceptance, status, later submission, result, and public information. |
| External | External person | No login; optional configured email notifications only. |

- Authorization uses an `ActorContext` with these roles, degree-scoped coordinator assignments, and relationship checks. `DEGREE_COORDINATOR` grants carry one or more degree scopes; `SUPERUSER`, clerk roles, `VICEDEAN`, `TEACHER`, and `STUDENT` are global. A coordinator role without at least one degree scope is invalid.
- Role management replaces the previous `roles: [Role]` shape with grants of `{role, degree_ids}`. The server validates that every degree exists and is active, that global roles carry no scopes, and that scoped roles carry at least one. The account projection includes the scope map so the SPA can show the correct degree context and hide unsupported actions.
- Contextual relationships—approver (advisor or tutor), co-advisor, committee member, thesis owner—are derived from domain data, never from client claims.
- Policy functions such as `can_view_manuscript(actor, thesis)`, `can_approve_confidentiality(actor, request)`, and `can_submit_evaluation(actor, act)` are unit-tested. Endpoints call them explicitly.
- Phase 1 permissions are `TOPIC_READ`, `TOPIC_WRITE`, `TOPIC_DECIDE`, `TOPIC_REQUEST`, `THESIS_READ`, `THESIS_ACCEPT`, `CONFIDENTIALITY_REQUEST`, `CONFIDENTIALITY_DECIDE`, `REGISTRAR_TASK_READ`, `REGISTRAR_TASK_COMPLETE`, and `REGISTRAR_EVENT_APPLY`. Object-level checks still decide which topics, requests, theses, tasks, and co-advisor relationships each actor can see. `CLERK_PLAIN` cannot read or write operational settings under the Phase 1 amendment; `CLERK_ADMIN` reads and only `SUPERUSER` writes.
- Phase 2 adds teacher-availability, room/slot/blackout, scheduling-parameter, CSV-import, eligibility, enrolment, committee, replacement, and scheduling permissions. Operative committee and scheduling management reads require `COMMITTEE_MANAGE_READ` and `SCHEDULING_MANAGE_READ` (clerks and superusers); teachers, vice-deans, coordinators, and students keep self-scoped committee/appointment reads and the oversight views.

#### 11.3.1 Identity and role amendment

The revised application requirements add a corporate login identifier and common person attributes. **Option B is selected:** a shared `person` table is the canonical source for name, surname, email, and optional ID-card number; `auth_user` stores credentials, login identity, account state, and the person link. Student, teacher, and external-person profiles attach to the same person.

| Field | Storage | Rule |
|---|---|---|
| Person | `person` | First name and surname required; optional ID-card number; email unique when present. |
| Corporate email | `person.email` | Unique when present; required for account-bearing persons, students, and teachers; used for activation, reset, and notifications, not login. |
| ID-card number | `person.id_card_number` | Optional informative string; no uniqueness and no authentication/authorization meaning. |
| Corporate `UserId` | `auth_user.login_id` | Unique, normalized, immutable in normal operation; the login identifier. |
| Account-to-person link | `auth_user.person_id` | Unique and required; one person has at most one account. |
| Registrar user ID | `student.registrar_user_id` | Unique and required for students; null for faculty/staff; projected into a student account view. |
| Student/teacher/external links | `student.person_id`, `teacher.person_id`, `external_person.person_id` | Unique on each profile table; a person may hold the relevant academic profile(s). |
| Locale and security state | existing `auth_user` columns | Unchanged. |

Staff accounts also require a `person` row; external persons are accountless persons with an external-person profile. The migration creates people from existing accounts and profiles, merges rows that share a normalized email, and then removes the duplicated name/email/ID-card columns from the account and profile tables. `student.registrar_reference` becomes `student.registrar_user_id`. `login_id` is backfilled from the normalized email local part with a deterministic collision suffix; production identifiers must come from corporate/registrar data.

`UserRead` remains the browser-facing account projection and joins `person` and the relevant profile to expose `login_id`, first name, surname, display name (derived), email, ID card, and student registrar ID. Optimistic concurrency remains on `auth_user` and each profile; `person` also carries a version so common identity edits cannot silently overwrite one another.

Scoped roles use a separate `role_assignment_scope` row per degree:

- `DEGREE_COORDINATOR` requires at least one active degree scope.
- `VICEDEAN` is school-wide and global; it must not carry degree scopes.
- `SUPERUSER`, `CLERK_ADMIN`, `CLERK_PLAIN`, `TEACHER`, and `STUDENT` are global and reject scopes.
- A user may hold multiple degree scopes for the coordinator role and multiple roles.
- The actor projection carries `roles` plus `scopes_by_role`; scoped policy checks use the target thesis/topic degree, never a client-supplied claim.
- The administration API accepts grants of `{role, degree_ids}`. The frontend shows a degree selector for `DEGREE_COORDINATOR` and validates the selection before submitting.
- Advisor, co-advisor, tutor, committee president, and committee vocal remain contextual relationships in the domain model; they are not account roles.

The implementation sequence and migration details are in the [Phase 1 identity plan amendment](./delivery/phase-1/plan-amend-001-identity.md).

#### 11.3.2 Four-profile amendment

The current identity model has four explicit profiles: **Staff, Teacher, Student, and External**. A Person has at least one profile and at most one of each type. Staff, Teacher, and Student profiles share exactly one account; External is exclusive and accountless. Internal profiles have an `ACTIVE`/`DISABLED` lifecycle and are never physically deleted. External profiles are always `ACTIVE` and cannot be disabled.

- `CLERK_PLAIN`, `TEACHER`, and `STUDENT` are computed baseline roles from active profiles, not stored assignments.
- The database stores only optional profile-scoped roles: `SUPERUSER` and `CLERK_ADMIN` on Staff, `VICEDEAN` and `DEGREE_COORDINATOR` on Teacher.
- Disabling a profile permanently deletes its optional role assignments and degree scopes. Re-enabling the profile restores only its computed baseline role; optional responsibilities must be assigned again. The last enabled internal profile cannot be disabled; the account is disabled instead.
- The account state is `PENDING_FIRST_LOGIN`, `ACTIVE`, or `DISABLED`. Re-enabling an account can preserve its password or start a new first-login flow; it never re-enables disabled profiles.
- The directory groups one row per Person, shows all profile badges and statuses, and exposes only optional roles as editable responsibilities. The workspace switcher represents all active internal profiles.
- Migration `0011_user_profiles` adds the Staff table, profile status and optional role typing, the account-state rename, and the backfill from the earlier role-based model. Migration `0012_external_profile_active` keeps External profiles permanently active. Migration `0013_mfa_account_requirement` moves MFA from the global clerk cohort to a per-account requirement, keeps superusers, clerk administrators, and existing enrolments protected, and removes the obsolete `auth_mfa_policy` table. Migration `0014_discard_disabled_profile_roles` removes optional role assignments and scopes attached to disabled profiles and clears MFA for accounts left without an active Staff or Teacher profile.

## 12. Data and storage

### 12.1 Database conventions

- **Engine:** SQLAlchemy 2.x with synchronous sessions; FastAPI endpoints that touch the database run as synchronous `def` handlers in the threadpool. This keeps SQLite use simple and avoids blocking the event loop.
- **Migrations:** Alembic, forward-only in production, with tested upgrade and downgrade paths where safely possible. The Phase 2 schema head is `0039_topic_request_access`, continuing from the Phase 1 head `0020_topic_request_closed_reason` through `0021_academic_state_availability`, `0022_rooms_scheduling_parameters`, `0023_slots_and_blackouts`, `0024_registrar_task_items`, `0025_csv_import_batches`, `0026_eligibility_attempts_term_outcomes`, `0027_committee_engine`, `0028_task_item_reference_width`, `0029_committee_issues_replacements`, `0030_replacement_scope_and_targets`, `0031_scheduling_runs_appointments`, `0032_post_scheduling_replacement_links`, `0033_defence_call_issue_cutoff`, `0034_committee_issue_decisions`, `0035_remove_thesis_base_degrees`, `0036_registrar_singular_actions`, `0037_standing_eligibility`, `0038_inscription_correction_event`, and `0039_topic_request_access`; <mark class="revision">the Phase 3 chain continues from `0040_term_enrolment_lifecycle` through `0047_defence_calendar_agenda` as the current head.</mark>
- **IDs:** application-generated UUIDv7 stored as text; human-facing references are separate display codes.
- **Time:** UTC instants in the database; the term calendar carries the school timezone for display and deadline definition.
- **Scores and grades:** exact arithmetic with integer hundredths (basis points) or scaled integers, never floating point; numeric scores are two-decimal values in 0.00–10.00, the pass mark is 5.00, and `NP` is a final non-numeric evaluation value. Final notes are quantized to two decimals using the snapshotted rounding rule.
- **Enumerations:** text values with `CHECK` constraints; avoid database-specific enum types for portability.
- **Database portability:** keep SQL portable across SQLite and PostgreSQL; isolate SQLite pragmas and any backend-specific SQL in the database adapter; avoid `rowid`, `INSERT OR REPLACE`, and backend-specific date/UUID functions in domain or repository code.
- **JSON:** used for payloads, audit before/after snapshots, and policy parameters; queryable fields stay in columns.
- **Table ownership:** one module owns each table. Table prefixes make ownership visible (`acad_`, `thesis_`, `comm_`, `subm_`, `reg_`).
- **Soft deletion:** academic records are voided or superseded, not deleted. Drafts may be hard-deleted with audit. The only hard-delete path for academic records is the approved retention expunge in §12.4.
- **Public projections:** public and teacher-statistics tables are read models with explicit field allow-lists. They are rebuilt from domain events and never joined directly to private tables in a public request.
- **Retention metadata:** each academic year records its retention window, export status, and expunge state. No physical delete runs without those records.

### 12.2 Files

File submission is critical: a student must not lose a manuscript because a process died between the database and the disk.

- Uploads are streamed to a temporary file, hashed with SHA-256, and validated for size, MIME type, and extension; archive inspection and antivirus/malware scanning are deferred behind the validation port in Phase 3. A submission version has exactly one mandatory PDF manuscript and at most one optional auxiliary file, typically ZIP-like; any other payload is rejected.
- The aggregate budgets are about 40 GB for manuscripts and 60 GB for auxiliary files. Per-file limits are configurable inside those budgets, and the storage service warns before either budget is exhausted. There is no hard version-count cap; aggregate budgets are monitored with capacity warnings, and versions are never automatically deleted.
- The commit path is ordered: write the file, `fsync` it, atomically rename it to its content-addressed key, then commit metadata. A success response is returned only after both the file and the database record are durable.
- If the database commit fails, the orphan file is garbage-collected. If the file write fails, no active version is created and the student can retry safely. Retrying the same upload with the same checksum is idempotent.
- `FileObject` stores checksum, size, content type, uploader, and timestamps. Integrity checks re-hash stored objects, and downloads can verify the expected checksum.
- Previous submission versions remain available for audit and dispute resolution; only one version is active. Storage planning must include these versions, public copies, confidentiality evidence, and archive extracts, not only the current manuscripts.
- Downloads always go through an authorization check; manuscript downloads by committee members and the private notice are recorded in the access log. Confidentiality evidence is restricted to the vice-dean and authorized clerks. The student may download their own active and superseded versions; the current approver may download the active version and prior versions of the same attempt as read-only history; committee members may download only the approved dossier version; superseded versions are never exposed to committee, public, or unrelated teachers. All downloads are authorized and logged.
- Public manuscript and auxiliary downloads are allowed only for finished, published theses without an active confidentiality window. The public projection exposes only the allow-listed metadata and never a private file key.
- The storage port allows a local volume now and object storage later without changing domain code.
- Backups include the upload volume, not just the database. Restore drills verify both database rows and file checksums. Plan local capacity with headroom for about 100 GB of current files plus versions, public copies, and backups.

### 12.3 Public information, teacher statistics, and KPIs

**Public thesis directory.** Anonymous users and all authenticated roles can read a public projection with allow-listed fields. For theses in development (enrolled in the current term) it shows title, degree, credits, abstract, advisor, co-advisor and tutor, committee, defence appointment, and confidentiality status. A finished thesis is public by default after consolidation unless an approved confidentiality window is active; its manuscript and auxiliary files become downloadable only then. Confidential files, private notices, evaluations, and confidentiality evidence are never part of the projection. The projection is cached and paginated; it does not query transactional tables directly.

**Teacher service statistics.** Authenticated teachers can see, for the current scope, the sorted list and count of:

- confirmed committee attendances;
- appointments the teacher did not attend;
- incompatibilities filed against committee appointments, including the resulting replacement where recorded.

These views are built from `DefenceAct` attendance, `DefenceAppointment`, and `CommitteeIssue` data. They are teacher-only, use a stable sort order and period filter, and never expose student-sensitive data beyond what the teacher already needs for service administration.

**KPIs.** Internal KPIs include topic-to-agreement time, enrolment conversion, on-time submission rate, pass rate, grade distribution, honors rate, committee load distribution, scheduling changes, and registrar task turnaround. Public KPIs are aggregated, non-personal indicators, updated by the worker and served with caching headers. With at most about 20 requests per day, a cached read model is sufficient. Read models live in dedicated tables or views, are refreshed after relevant events, never block transactional writes, and apply cell suppression for small cohorts.

### 12.4 Retention and expunge

The default operational retention window is moderate—about five academic years—and configured in the versioned retention policy. Some data lives longer: teacher committee attendance and incompatibility history may be kept beyond the student record; exact durations are open. The application does not delete an academic year silently.

1. At the configured point, a clerk or superuser prepares a **RetentionRun** for one academic year.
2. The worker builds a **RetentionExport**: a universally readable extract with static HTML or CSV tables for all year data, the associated files, a manifest, and SHA-256 checksums. The export is not public; it is preserved by clerks outside the live application.
3. The export is verified by checksum and by a completeness check against the year's aggregate counts. A second privileged actor confirms the verification.
4. Only then may the retention job expunge the year's records and files. The audit entry records the export reference, checksums, approver, and counts.
5. Passed students are expunged together with their thesis data. Clerks and teachers are marked inactive rather than removed; audit entries keep pseudonymous actor references. Notification and session data follow shorter retention.
6. If an export is incomplete or verification fails, the expunge is refused and the year remains. Legal holds override the schedule. Backups expire according to their own documented schedule.

### 12.5 Backup and recovery

- SQLite: continuous WAL shipping or scheduled `VACUUM INTO` snapshots, plus file storage snapshots. PostgreSQL: continuous archiving/PITR, plus file storage snapshots.
- Encrypted backups stored off-host, with retention aligned to university policy.
- Restore is tested on a schedule; an untested backup is not a backup.
- The application exposes a readiness check that verifies database access and schema version.

## 13. Security and privacy

### 13.1 Sensitive data and visibility

| Data | Student | Advisor/Tutor | Committee | Coordinator | Clerk | Vice-dean | Public |
|---|---|---|---|---|---|---|---|
| Own thesis and status | own | advisees/tutees | assigned | degree | operational | read | public metadata only |
| Manuscript and auxiliary file | own | advisees/tutees | assigned after approval | on review | metadata only | on review | public after publication if not confidential |
| Private approver notice | — | author | assigned after approval | — | — | on review | — |
| Advisor evaluation | — | own | assigned after the act closes | aggregate | — | on review | — |
| Committee evaluations | — | assigned on other defences after the act | own draft; submitted after the act for assigned defence | aggregate | — | on review | — |
| Confidentiality request and evidence | own request status before opening | status only | status only | status only | operational | review before topic opening; no evidence attachments in Phase 1 | status only |
| Result and honors | own after consolidation | advisees/tutees | assigned | degree | status and transfer | read | — |
| Public thesis directory | all public fields | all public fields | all public fields | all public fields | all public fields | all public fields | all public fields |
| Teacher service statistics | — | own | own | own if teacher | — | own if teacher | — |
| <mark class="revision">Teacher duty agenda and `.ics`</mark> | <mark class="revision">—</mark> | <mark class="revision">own supervised-student defence duties</mark> | <mark class="revision">own committee service</mark> | <mark class="revision">—</mark> | <mark class="revision">—</mark> | <mark class="revision">own</mark> | <mark class="revision">—</mark> |
| Registrar console | own thesis status | own thesis status | — | — | operate normal tasks; admin corrections | read | — |
| Corrections | — | — | — | honors decisions | limited operational | privileged | — |
| Public KPIs | aggregate | aggregate | aggregate | aggregate | aggregate | aggregate | aggregate |

“Assigned” means access follows the domain relationship, not a static role. Access is revoked when the relationship ends, except where audit or retention obligations apply. Committee access is phase-aware: draft evaluations are private to their author; after approval the committee sees the dossier, and once the act is closed the submitted committee evaluations and the advisor evaluation become visible to that defence's committee. Committee access to the dossier begins on approval without waiting for a firm appointment, with appointment and defence details shown when available; committee replacement revokes the old grant and grants the new current member while preserving logged access history. The student sees the result, honors proposal, and final honors award only after consolidation. The public column is always served from the public projection, never from these private columns; superusers have full application access through audited commands and still obey the same domain rules.

### 13.2 Controls

- TLS everywhere; HSTS, content security policy, and standard security headers at the reverse proxy.
- CORS restricted to the SPA origin; no wildcard origins.
- Session cookies: HttpOnly, Secure, SameSite; server-side revocation; CSRF tokens for mutations.
- Passwords: Argon2id, per-user salt, policy checks, rate-limited login, temporary lockout, single-use activation and reset tokens; TOTP MFA is mandatory for superusers and clerk administrators, controlled per account for Staff and Teacher profiles, and absent for student-only accounts.
- Rate limiting on authentication, uploads, public directory, and public KPI endpoints.
- Input validation at the edge and in the domain; ORM parameters only, no dynamic SQL.
- File validation, checksum verification, durable write ordering, mandatory-PDF enforcement, and a validation port for future archive inspection/antivirus scanning (deferred in Phase 3); no executable content served inline. Public downloads are served only through the public projection and a final confidentiality check.
- Confidentiality evidence is stored as restricted files, visible only to the vice-dean and authorized clerks, and excluded from public and teacher projections.
- Manual committee or scheduling overrides require a reason, revalidation, and an audit entry.
- Retention exports are encrypted at rest, access-controlled, checksummed, and verified before any expunge. Public projections are rebuilt from allow-listed fields, never from ad-hoc serializers.
- Secrets from environment or a secret manager; never in the repository.
- Logs avoid personal data and manuscript content; identifiers are pseudonymous where possible.
- Audit log is append-only in application terms, backed up, and available to privileged roles.
- Sensitive reads (manuscript, private notice, evaluation, audit) are logged.
- <mark class="revision">Teacher agenda reads and `.ics` downloads require an authenticated session and `SCHEDULING_READ` with object-level teacher-duty scope; no subscription, feed, capability URL, or token route exists, responses are private/no-cache with `nosniff`, and the export carries standard event content only with bounded cancellation tombstones.</mark>
- Dependency and container scanning in CI.

### 13.3 Privacy

- Data minimization: the application mirrors only the registrar data needed for the procedure.
- Purpose limitation: internal evaluation data is used for the thesis procedure, not repurposed.
- Retention: the default window is about five academic years, configurable in policy. An academic year is expunged only after a complete, verified archive extract is produced; teacher committee attendance may be retained longer. Notification and session data have shorter retention. Legal holds override expunge.
- Public release: finished theses are public by default unless an approved confidentiality window is active. Confidentiality evidence and private notices are never public. Public metadata follows the requirement's field list, and public files are downloadable only after publication.
- Public reports never expose individual students or small cohorts without suppression.
- Data-subject requests are handled by university process; the system provides exports where required, including a permitted residual record after expunge.

## 14. Operations

### 14.1 Deployment

- Docker Compose containers on a single host: reverse proxy, API, worker, and optional backup sidecar. systemd only supervises the Docker service; it does not run the application processes directly.
- The delivery unit is a set of versioned container images. The host needs Docker Engine and the Compose plugin, not Python, Node, Caddy, Nginx, Mailpit, or a native application runtime.
- Persistent volume for SQLite and uploads on local SSD; if PostgreSQL is adopted, its storage and PITR are managed separately.
- Migrations run as a one-off step before the new version starts; the app fails fast on schema mismatch.
- Deployments avoid deadline windows and defence periods; zero-downtime deployment is not a requirement at this scale.
- Configuration is environment-based; development, staging, and production use the same images.

### 14.2 Observability

- Structured JSON logs with request ID, actor reference, route, status, latency, and error code.
- Metrics: HTTP latency/error rate, database busy/lock events, outbox backlog, email failures and Google quota usage, registrar task age, committee run duration, scheduling solve duration/status/objective and infeasibility, overdue reminders, upload failures, storage usage against the 40/60 GB budgets, file-integrity check results, confidentiality-expiry backlog, retention-export status, and public-projection freshness.
- Health endpoints: liveness and readiness; readiness checks database and schema.
- Operational dashboard for the small team: stuck jobs, dead letters, pending registrar tasks, reminders, scheduling/committee failures, confidentiality deadlines, retention runs, backup status.
- Alerts: worker down, outbox backlog, Google authentication or quota failures, database errors, disk nearly full, backup failure, checksum mismatch, failed confidentiality expiry, retention expunge attempted without a verified export.

### 14.3 Runbooks

- Restore from backup and verify integrity.
- Recover stuck outbox or registrar tasks and resend dead letters.
- Handle committee infeasibility and replacement requests.
- Handle scheduling infeasibility, room blackouts, and manual appointment changes.
- Review confidentiality requests and resolve expiries.
- Produce, verify, and expunge a retention export.
- Rotate Google credentials, respond to a quota or deliverability incident, and switch to a fallback sender.
- Roll the academic year: clone calendar and policies, review changes, open enrolment.
- Incident response for data exposure, misdirected email, or accidental public release.

## 15. Testing and quality

### 15.1 Test strategy

| Level | Scope | Tools |
|---|---|---|
| Domain unit tests | State machines, topic lifecycle, invariants, policy evaluators, rubric/grade calculator, confidentiality expiry, committee rules, scheduling constraints. | pytest, table-driven tests, Hypothesis. |
| Solver tests | CP-SAT model fixtures for hard-constraint regressions, deterministic seeds, time-limit and infeasible/unknown outcomes, objective values, and stale-snapshot revalidation. | pytest, OR-Tools fixtures. |
| Application tests | Use cases with in-memory or temporary SQLite, a PostgreSQL portability smoke profile, transaction rollback, outbox assertions, retention export/expunge gating. | pytest, factories. |
| API tests | Authentication, authorization matrix, public projection allow-lists, error contracts, idempotency, concurrency conflicts. | FastAPI TestClient, pytest. |
| Frontend tests | Forms, role-based rendering, error handling, upload flows, Catalan/English strings. | Vitest, Testing Library. |
| End-to-end tests | Critical journeys: topic to inscription (including confidentiality), enrolment to committee and scheduling, submission to approval, defence to result, public release, teacher statistics, registrar task round-trip. | Playwright, Mailpit. |
| Architecture tests | Module boundaries and forbidden imports. | import-linter. |
| Contract tests | Generated client matches OpenAPI; breaking changes detected. | OpenAPI diff in CI. |
| Operational tests | Migration from empty and previous schema, backup restore, worker retry. Phase 3 includes file-storage backup/restore verification with checksum checks. | CI jobs and scheduled drills. |
| Load tests | 224 peak-term committee assignments and scheduling runs, deadline upload bursts, public directory caching, and the stated KPI query rate. | k6 or Locust. |
| Fixtures and volume | Extended P2.9 fixture tool and isolated volume fixture with submission/approval/dossier/expiry scenarios, single-degree and DDST paths, snapshot scenarios and existing interim time-control probes (no `--at` evaluation clock), bounded-read/query-count tests for student/approver/committee dossier projections, and storage/deadline authorization, durability, checksum, concurrency, and failure-injection coverage; no production-only fixture routes. Uses a 320-thesis fixture with small valid synthetic PDFs, auxiliary files, and stored metadata, targeted per-file-limit boundary tests, and exact numeric thresholds set from the P3.6 baseline; adds no standalone upload/deadline load target (`make test-load` stays committee/scheduling) and requires no formal human walk or manual walk-script update while the automated fixture catalogue stays current. | Fixture tool, pytest, isolated volume Compose stack, Playwright/visual checks at 390 and 1440 px; human role walk optional/informal unless formally ordered. Mandatory thesis-upload concurrency tests run in the normal fast integration suite on SQLite and PostgreSQL portability coverage where practical. |

### 15.2 Non-negotiable test cases

- One active topic request per student under concurrent submissions (unique index).
- A topic cannot be opened without at least one degree, and cannot offer a degree its owner does not teach.
- A topic is auto-disabled after the configured number of terms without interest, is never deleted, and can be re-enabled only when no active agreement or thesis uses it.
- A thesis inscribed after a term's end-of-inscription-period cannot enrol in that term, while inscription in a later term is allowed.
- A submission approved at or after a call's submission deadline cannot be appointed for that call, except through exceptional Academic Administration approval by `VICEDEAN` with mandatory reason, audit, and recorded deadline override; a thesis is formally submitted for defence only after upload and approval, normally before the deadline or through that exception.
- A confidential topic cannot become an inscribed thesis without vice-dean approval and evidence, and an expired confidentiality window releases the thesis to the public path.
- Committee rules for degree and master theses, including the exact set-based area checks and the second-vocal difference.
- Infeasible committee run produces diagnostics, not a silent waiver.
- A committee replacement uses the online solver, preserves the old committee, revalidates all hard constraints, and notifies after it is solid.
- Scheduling never double-books a room, slot, committee member, or thesis supervisor; appointments fit the call and respect the consecutive-service limit.
- An OR-Tools scheduling run never commits a partial plan; infeasible or unknown outcomes produce diagnostics and an explicit clerk task; a stale snapshot is revalidated before commit; any manual override is reasoned and audited.
- Additional call reuses the committee, cancels the ordinary appointment, and schedules within its own call.
- Deadline worker and Q-012: an ordinary attempt not approved at the deadline expires with reason, timestamp, audit, and notification and sets `additional_call_eligible_at` to the deadline instant even when the worker runs late; an approved-before-deadline attempt keeps the flag null and hides the additional call; a never-enrolled student gets no flag; under-review/no-submission/cancelled cases produce expected calendar and process visibility with no time-only fallback; any non-terminal ordinary appointment is cancelled/reconciled with committee history preserved and additional-call reuse/replacement rules applied; approval and expiry serialize so only one wins; the worker is bounded, idempotent, and restart-safe; an additional-call deadline expires an unapproved additional attempt without creating another flag; post-deadline exceptional approval under I42 suppresses/clears unexercised eligibility when no later attempt exists. Cover `CANCELLED` ordinary attempts receiving no new automatic flag while existing flags remain visible; immediate expiry cancellation of both provisional and firm ordinary appointments; blocked further ordinary scheduling and active scheduling-run exclusion of the expired attempt; preserved committee reuse/replacement path; consolidated expiry/cancellation notification without duplicate email; and the explicit owner-approved bounded backfill job with dry-run/report, audited apply, notification suppression, and no silent pre-Phase-3 processing on deployment.
- A student cannot have more than one `ACTIVE` `TermEnrolment` across all terms, and an earlier `ACTIVE` term enrolment blocks a new term enrolment until terminal; statuses are `ACTIVE` and terminal `CLOSED`/`EXPIRED`/`CANCELLED`. One `TermEnrolment` spans the term's ordinary and additional-call attempts; ordinary attempt expiry does not release the slot while an additional-call opportunity remains, and the `TermEnrolment` becomes terminal after its final attempt or opportunity closes. A `ThesisAttempt` is created only beneath a `TermEnrolment`; removal/replacement is allowed only before a committee or appointment for `CLERK_ADMIN`/`SUPERUSER` as a single actor with no four-eyes step, reason, expected version, audit, no cascade, replacement link, and preserved standing eligibility. `ThesisTermOutcome` remains a separate thesis + term outcome with an optional link; Phase 3 exposes post-defence hooks only while Phase 4 owns the triggers.
- Modality B uses the tutor as approver while the external advisor remains annotation-only and cannot authenticate.
- Approver approval is impossible without the approver's plagiarism and format check declarations and the advisor rubric evaluation. The declarations themselves are the only evidence; no supporting evidence file, report, or external reference is required or stored. Only the current approver can record or alter check declarations, except that `VICEDEAN` may record missing declarations and complete/record the advisor rubric during exceptional Academic Administration approval, reusing valid current-approver records; each declaration must record an affirmative passed/no-issue outcome with optional notes; both affirmative declarations are required before approval; clerks cannot record or alter them. The advisor evaluation draft is editable until approval, frozen/snapshotted at approval, and a new version uploaded before approval requires fresh declarations and a fresh evaluation; once approved, no other version can be uploaded and no approval reversal/reopen path exists in Phase 3. The private notice is optional and immutable after approval; versioned scheme/rubric administration changes are validated, audited, and historically immutable with only advisor rubrics active in Phase 3.
- Exceptional Academic Administration approval is available only to `VICEDEAN` with mandatory reason and audit; requires an unapproved attempt with an active uploaded version (not no submission or `CANCELLED`); may approve before or after the deadline including from `EXPIRED` while no later attempt exists for the same thesis/term enrolment (if a later attempt exists, it is the target); reuses valid current-approver checks and completed advisor evaluation, recording only missing checks/rubric under the normal validation/scoring/snapshot rules; records actor, reason, prior state, exception, and deadline override; has the same freeze, dossier, access-grant, lock, no-reversal, and notification effects; post-deadline approval suppresses/clears unexercised `additional_call_eligible_at` visibility and reconciles cancelled appointments; no general supervisor substitution, delegation, or clerk reassignment is created; clerk/coordinator/approver/superuser-only paths are denied.
- The application exposes no request-changes action, state, notification, or endpoint; required changes are communicated privately, a revised submission version is accepted only while the attempt is unapproved and before the submission deadline, and an approved version cannot be replaced. Non-approval records no separate negative decision and leaves the attempt unapproved (`UNDER_REVIEW` while an active version is unapproved). No clerk administrator or other role may intervene in, reassign, reset, or override a stale or abandoned review; clerks retain read-only operational visibility under existing management-read rules.
- The advisor evaluation is invisible to the committee before the act closes; the private notice is visible after approval. Committee access to the dossier begins on approval without waiting for a firm appointment, appointment and defence details appear when available, and committee replacement revokes the old grant and creates a new grant for the new current member while preserving access history.
- Private notice is invisible to the student and to non-committee teachers.
- Committee members cannot see another member’s draft evaluation, but can see submitted evaluations after the act closes.
- A simulated crash during upload leaves no partial active version, and retrying the same checksum is idempotent.
- Thesis upload concurrency: concurrent uploads racing to create or replace the active version yield exactly one winner with stale/conflict failure for the loser and no duplicate versions, files, or outbox events; concurrent idempotent retries with the same checksum/key yield one durable result with no orphan, and identical content uploaded concurrently to the content-addressed store stays safe; upload/replacement racing with approval or deadline expiry/worker respects the approved-submission lock and deadline serialization and never creates an active version after approval, deadline, or expiry; failed file or metadata commits under concurrency create no active version and leave the previous active version unchanged with correct orphan cleanup and integrity rehash; validation bounds and single-mandatory-PDF/optional-auxiliary structure hold under concurrency; the suite runs on SQLite and is included in PostgreSQL portability coverage where practical.
- <mark class="revision">Teacher duty agenda and calendar export: only confirmed appointments in the upcoming plus past-30-days window appear; committee and existing `ADVISOR`/`CO_ADVISOR`/`TUTOR` roles are deduplicated per appointment; provisional appointments and a dual-profile user's own student defence are excluded; role context is returned; reschedules keep one stable UID and increase `SEQUENCE`; cancellation, deadline expiry, and committee replacement produce bounded `STATUS:CANCELLED` tombstones for removed teachers and an active event for new members; serialization is deterministic with RFC 5545 escaping/folding, UTF-8 names, school-timezone/DST conversion, and `ETag`/`304`; authenticated download rejects anonymous callers; no subscription or capability route exists.</mark>
- A submission version rejects a missing manuscript PDF and accepts at most one optional auxiliary file inside the storage budgets. Validation failures create no active version and leave any previous active version unchanged; check declarations attach only to active versions, never draft uploads; replacements are allowed only before approval and the submission deadline; archive inspection and antivirus/malware scanning are deferred behind the validation port in Phase 3. The student can download their own active and superseded versions, the current approver can download the active version and prior versions of the same attempt as read-only history, committee members can download only the approved dossier version, and others are denied; there is no hard version-count cap, aggregate budgets are monitored with capacity warnings, and versions are never automatically deleted.
- Two-member defence adjusts weights and records the substitution.
- The responsible evaluator, or the Academic Administration in an exceptional *sua sponte* case, may record `NP` when the act cannot be evaluated; non-attendance is one possible basis, not the only one. `NP` is a fail and cannot receive MH.
- `NP` is a final evaluation value, not an unrecorded value. Rubric and component scores are numeric and are never `NP`.
- A failed or `NP` result closes the thesis record; a later procedure creates a new thesis and cannot reuse the failed record.
- Numeric rubric scores are two-decimal values in 0.00–10.00, rubric weights sum to 100%, the pass mark is 5.00, the committee note is the mean of members, and the final note uses the snapshotted advisor/committee weights and rounding rule.
- Honors are allowed only at or above the configured threshold, not merely above it.
- Incidence minute blocks result confirmation until vice-dean review.
- Honors quota per degree and term cannot be exceeded, even with concurrent coordinator decisions.
- The student cannot see a result or honors information before consolidation.
- The public directory exposes only allow-listed metadata and never a private notice, evaluation, confidential file, or confidentiality evidence.
- A confidential finished thesis does not expose manuscript downloads until its confidentiality window expires; a public finished thesis does.
- Teacher service statistics count confirmed attendances, non-attendances, and incompatibilities correctly and are visible only to teachers.
- A retention expunge is refused unless a complete, checksummed, verified archive export exists; after expunge, passed student data is gone while required service records remain.
- Correction of a historical grade revalidates invariants and creates a new audit entry.
- The superuser cannot bypass invariants; all corrections are typed and audited.
- Deadline evaluation uses the server clock and term calendar, not the browser.

### 15.3 CI gates

- Backend: lint (ruff), type check (mypy/pyright), unit and integration tests, migration test.
- Frontend: lint, type check, unit tests, build.
- End-to-end smoke suite on a disposable environment.
- OpenAPI diff and generated-client check.
- Dependency and container vulnerability scan.
- No merge with failing invariant tests or reduced authorization coverage.

## 16. Delivery roadmap

| Phase | Outcome | Main content |
|---|---|---|
| 0. Foundations | A deployable skeleton. | Local auth with superuser and role assignments, academic years/terms/degrees/areas/defence calls, people, audit, outbox, worker, Google email adapter, Catalan/English UI, CI, container images and Compose delivery, backups. |
| 1. Topics and theses | Students can find a topic and create a thesis. | Durable multi-degree topics, requests, agreements, confidentiality gate, inscription, notifications. |
| 2. Enrolment, committees, and scheduling | Attempts and defence appointments exist. | Eligibility and deadlines, registrar task/event console, CSV onboarding/import, attempts, committee engine, online replacement, rooms/slots, scheduling runs. |
| 3. Submission | Manuscripts flow to committees under the revised term-enrolment lifecycle. | Term-enrolment lifecycle and attempt expiry, deadline worker and Q-012 additional-call visibility using deadline-instant `additional_call_eligible_at`, plus mandatory PDF plus optional auxiliary file, durable uploads, versions, checks, approver review, full versioned evaluation-scheme/rubric structure with advisor-only active data, scheme/rubric administration API and UI, access grants, reminders, and `VICEDEAN` exceptional Academic Administration approval with post-deadline/`EXPIRED` handling, audit, and eligibility/appointment reconciliation, with extended fixture/volume scenarios, bounded-read/query-count coverage, storage/deadline durability, concurrency, failure-injection, and backup/restore verification, including mandatory automated thesis-upload concurrency tests and the 320-thesis small synthetic-file/metadata fixture. |
| 4. Defence and results | The procedure completes. | Acts, attendance, advisor/committee rubrics, evaluation schemes, NP, incidences, grade calculator, registrar grade transfer. |
| 5. Public information, honors, and retention | Term is closed, measured, and archivable. | Honors decisions, public thesis directory, teacher service statistics, KPIs, confidentiality expiry, retention exports, corrections console. |
| 6. Evolution | Integrations and scale. | Corporate OIDC, direct registrar adapter, automated checks, object storage, PostgreSQL replacement path. |

<p>Phase 0 is planned in detail in <a href="./phase-0-plan.md">phase-0-plan.md</a>.</p>

## 17. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| SQLite write contention during deadline peaks | Slow or failed writes. | WAL, single writer discipline, short transactions, `busy_timeout`, uploads queued outside transactions, load tests, tested PostgreSQL replacement path. The 320-thesis annual ceiling keeps steady-state contention low. |
| Human-operated registrar bus loses work | Students appear unenrolled or grades are not transferred. | Durable tasks with item statuses, CSV validation and error reports, SLA dashboard, reminders, reconciliation, idempotent inbound events. |
| Committee rules change | Wrong appointments or constant code changes. | Versioned policy, explicit set-based rules, rule traces, tests per degree level. |
| No feasible committee | Defence cannot be scheduled. | Diagnostics, clerk task, explicit privileged waiver, solver upgrade path. |
| Email deliverability or Google quota | Actors miss deadlines. | University Google Education sender, TLS, SPF/DKIM/DMARC at the domain, bounce handling, rate-aware queue, visible delivery status, fallback adapter. |
| Local account compromise or weak lifecycle | Unauthorized access to sensitive records. | Argon2id, rate limiting, lockout, mandatory superuser and clerk-administrator MFA, per-account MFA requirement for staff and teachers, audited provisioning, revocation, future OIDC adapter. |
| Superuser misuse or accidental bypass | Unauthorized or inconsistent changes. | Typed audited commands, no generic table editor, invariant checks, four-eyes for sensitive corrections, MFA, alerting. |
| Single-host operations | Downtime or data loss. | Backups, restore drills, monitoring, documented runbooks, maintenance windows. |
| Manuscript loss or corruption | Student cannot be evaluated and may miss a deadline. | Durable write ordering, checksums, idempotent retries, versioning, file backups, integrity checks, restore drills. |
| Storage exhaustion | Uploads fail and public files become unavailable. | Monitor the 40/60 GB budgets and total volume, per-file limits, public-copy planning, capacity alerts, object-storage path. |
| Deadline and timezone bugs | Unfair rejections or late submissions. | Server clock, stored instants, per-term inscription and per-call submission deadlines, time-controlled tests. |
| Privacy leak of manuscripts, evaluations, or confidentiality evidence | Reputational and legal harm. | Relationship-based authorization, phase-aware evaluation visibility, public allow-lists, access log, least privilege, suppression. |
| Confidentiality expires early or late, or leaks | Harm to students or industrial partners. | Vice-dean approval, stored anchor/expiry, expiry job, restricted files, public filter, monitoring and audit. |
| Scheduling infeasibility or unfair appointments | Defences cannot be held or staff are overloaded. | Explicit constraints, diagnostics, OR-Tools CP-SAT with time limits and deterministic seeds, no partial commits, manual intervention, load tests. |
| Retention expunge deletes the only copy | Permanent loss of academic evidence. | Verified complete export, checksum/manifest, second approval, legal holds, restore drills, refusal on any mismatch. |
| Public directory exposes private data | Privacy breach. | Dedicated projection, field allow-list, confidentiality filter, no transactional access, API tests. |
| Scope creep into appeals and other modalities | Delays and unclear rules. | Explicit out-of-scope list, extension points, manual correction workflow. |
| Registrar data quality | Inconsistent records. | Validation on import, canonical mapping, reconciliation tasks, external references. |

## 18. Open questions

1. What are the actual rubric dimension titles, descriptions, and weights for the undergraduate and master schemes, the global advisor/committee weights, the honors threshold, the two-member adjustment, and the final-note rounding rule? The architecture defines the calculation and versioning.
2. What are the exact retention years, which records must live longer than the default window (for example committee attendance), and how are legal holds represented?
3. What are the per-file maximum sizes inside the overall 40 GB/60 GB budgets, and what concurrent upload volume should be planned for near the deadline?
4. Should the confidentiality window start at approval, inscription, or publication/result consolidation? The proposal anchors it to publication by default and stores the anchor. Should public title/abstract metadata be redacted for approved confidential theses?
5. Which specific notifications should external advisors receive, if any, and should they include the defence appointment and result?
6. Should a topic marked confidential appear in the open-topic catalogue before vice-dean approval, and with which fields?
7. Is a finished thesis manuscript public immediately after consolidation, or only at term close? The architecture assumes immediate publication unless confidentiality applies.
8. Who approves assignments and removals of `VICEDEAN` and degree-scoped coordinator roles, beyond the superuser's technical ability to make the change?

## Appendix A: Domain events

Domain events are persisted in the outbox with the state change. They are not a full event-sourcing store; they exist to make side effects reliable and to feed read models.

| Event | Typical consumers |
|---|---|
| TopicOpened, TopicRequested, TopicRequestDecided, TopicDisabled, TopicAutoDisabled | Notifications, topic catalogue, reporting. |
| ConfidentialityRequested, ConfidentialityDecided, ConfidentialityExpired | Notifications, thesis gate, public projection, audit. |
| ThesisAgreed, ThesisInscribed, ThesisPublished | Notifications, registrar export, public projection. |
| EnrolmentConfirmed | Attempts, committee run, scheduling, notifications. |
| CommitteeRunCompleted, CommitteeAppointed | Notifications, reporting, fairness counters. |
| CommitteeIssueFiled, CommitteeReplaced | Notifications, teacher statistics, audit, scheduling revalidation. |
| SchedulingRunCompleted, DefenceScheduled, DefenceRescheduled, DefenceCancelled | Notifications, <mark class="revision">teacher agenda calendar projection</mark>, public projection. |
| ManuscriptSubmitted, ApprovedForDefence | Notifications, access grants. |
| ExceptionalApprovalRecorded | Audit, notifications, dossier/access grants, additional-call eligibility and appointment reconciliation. |
| DefenceActRecorded | Result computation, notifications. |
| EvaluationSubmitted, IncidenceMinuteRaised | Result gating, notifications, vice-dean queue. |
| ResultComputed, ResultConsolidated | Notifications, registrar grade transfer, KPIs, honors, public release. |
| HonorsProposed, HonorsAwarded | Notifications, KPIs. |
| RetentionExportVerified, RetentionExpunged | Audit, archive manifest, operational reporting. |
| UserActivated, RoleAssigned | Audit, authorization cache invalidation, notifications where required. |
| RegistrarTaskCreated, RegistrarTaskCompleted, RegistrarEventApplied | Reconciliation, KPIs. |
| CorrectionApplied | Audit, recalculation, notifications where required. |
| PublicProjectionRefreshed, TeacherServiceProjectionRefreshed | Cache invalidation, reporting. |

## Appendix B: Glossary

- **Topic:** a durable thesis offering owned by a teacher, independent of term, offered to one or more degrees, and disabled rather than deleted.
- **Thesis:** the durable academic project, including its topic, degree snapshot, supervisor set, confidentiality decision, and areas.
- **Term enrolment:** the student–thesis–term registration aggregate that owns the active term-enrolment slot and the term's call-level attempts; statuses are `ACTIVE` and terminal `CLOSED`/`EXPIRED`/`CANCELLED`, and at most one `ACTIVE` term enrolment per student is allowed across all terms.
- **Attempt:** one call-level enrolment and defence cycle beneath a term enrolment for a thesis in a term and defence call.
- **Exceptional Academic Administration approval:** a `VICEDEAN`-only, reasoned, audited approval path for an unapproved attempt with an active uploaded version, including after the deadline or from `EXPIRED` while no later attempt exists, recording any missing check declarations and advisor rubric by exception while reusing valid current-approver records, with the same freeze, lock, dossier, and no-reversal effects as normal approval.
- **Defence call:** the ordinary or additional defence period within a term, with its own submission deadline, slots, and rooms.
- **Approver:** the teacher who approves the submission and provides the advisor-weighted evaluation: the advisor in modality A, the tutor in modality B. Exceptionally, `VICEDEAN` may exercise Academic Administration approval under the reasoned, audited exception; no general supervisor substitution or delegation is created.
- **Committee / tribunal:** the three teachers who evaluate a defence: one president and two vocals.
- **Act:** the actual defence event, including attendance, evaluations, and incidence minutes.
- **Evaluation scheme:** the versioned undergraduate or master definition of the advisor rubric, committee rubric, global weights, honors threshold, and rounding rule. The pass mark is always 5.00.
- **Rubric:** a weighted set of two-decimal 0.00–10.00 dimensions used by the advisor or by a committee member.
- **Final evaluation value:** the value recorded for an academic act: a numeric two-decimal value or `NP`.
- **Unrecorded:** no final evaluation value has been recorded. It is not `NP` and may remain unrecorded indefinitely.
- **NP:** a final non-numeric evaluation value recorded by the responsible evaluator or, in exceptional cases, by the Academic Administration as a *sua sponte* decision, when the act cannot be evaluated. Non-attendance is one possible basis, not the only one. It is always a fail and cannot receive MH.
- **Academic Administration:** the wider administrative function; in exceptional cases, it may decide the final evaluation value, including `NP`, as a *sua sponte* decision.
- **MH:** **Matrícula d'Honor**, a distinction that qualifies a passing final evaluation value; it is not itself a value.
- **Result:** the recorded academic result: the final evaluation value plus any MH qualifier, subject to the result lifecycle.
- **Confidentiality window:** the time-bounded, vice-dean-approved restriction that delays public release of a thesis.
- **Public directory:** the cached, allow-listed projection of in-development and public finished theses, including confidentiality status but never private material.
- **Teacher service statistics:** the teacher-only projection of confirmed committee attendances, non-attendances, and filed incompatibilities.
- **Retention export:** a complete, checksummed, universally readable archive of an academic year that must be verified before the year is expunged.
- **Superuser:** the bootstrap system account with full application powers, still constrained by domain invariants and audit.
- **Person:** the canonical identity record for a student, teacher, external participant, or staff member. It stores name, surname, optional ID card, and mandatory unique email; an account and one or more Staff/Teacher/Student/External profiles link to it.
- **UserId:** the unique corporate login identifier stored on the account; it is distinct from the internal UUID and from the corporate email.
- **Registrar user ID:** the unique registrar-assigned student identifier; it is stored on the student account/profile and is not used by faculty or staff.
- **Scoped role:** a role assignment limited to one or more degrees, currently `DEGREE_COORDINATOR`. Clerk, teacher (`TEACHER`), vice-dean, student, and superuser roles are global.
- **Degree coordinator:** a degree-scoped teacher responsibility for honors decisions and degree-level oversight, not a separate account class. A vice-dean is school-wide.
- **Modality A:** thesis done at the university. **Modality B:** thesis done during an external internship, with an external advisor and a university tutor who acts as the approver and academic proxy.
- **Policy set:** a versioned collection of academic rules such as rubrics, weights, deadlines, confidentiality reasons, retention, and quotas.
- **Outbox:** database table holding side effects (emails, registrar tasks) written transactionally with state changes.
- **Clerk console:** the part of the application where clerks perform registrar tasks, exchange CSV files, onboard people, and reflect registrar events.
