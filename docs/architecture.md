# Architecture Proposal — Degree and Master Thesis Management System

**Status:** <mark class="revision">Implemented through Phase 1; later-phase sections remain proposals</mark><br />
**Date:** <mark class="revision">2026-11-07</mark><br />
**Requirements:** [application.orig.md](./product/source/application.orig.md)<br />
**Revision notes:** <mark class="revision">This revision records the implemented Phase 1 topics-and-theses model: first-class double degrees with immutable base links, topic confidentiality before opening, student requests, draft-thesis acceptance, registrar-confirmed inscription, degree-disable cancellation, and topic inactivity. It also keeps the earlier identity amendment, evaluation scale, SQLite/PostgreSQL path, OR-Tools scheduling decision, and Docker Compose delivery.</mark> <mark class="revision">The domain entity table and ER diagram are now split into semantically coherent submodels with UML multiplicity labels.</mark> <mark class="revision">The latest amendment delays co-advisor and external-advisor notices until the topic is published, closes competing requests when a topic is assigned so those students can apply elsewhere, records the topic owner's agreement acceptance automatically with the thesis creation timestamp when the request is accepted, and reopens the same request if the assignment fails and the topic is published again. A student rejection deletes the draft thesis, marks the request rejected so the same topic cannot be requested again, and publishes the topic again. Registrar rejection removes the thesis from the active workflow, keeps all requests, publishes the topic again, and notifies every thesis actor with the reason and clerk details. Students can withdraw a pending request.</mark> <mark class="revision">A later human-testing amendment lets any active teacher act as an internal co-advisor regardless of the degrees they teach or their full-time status, removes the in-place registrar correction action, and restarts a rejected inscription from the topic while preserving the failed task and event as history. The cancelled thesis remains readable to its actors and exposes the structured rejection; the student's request row and home status link back to it. Approved confidentiality is presented as **Confidential** with the embargo window in topic tables and previews. <mark class="revision">The TFE overview is now a management view for vice-deans, degree coordinators with exact degree scopes, and staff; it separates open topics from current theses and no longer grants plain teachers access.</mark> Contact emails follow the counterpart rule and are not bulk-exposed in oversight tables. A student with an active thesis gets a dedicated **My thesis / El meu TFE** workspace: a process diagram with known dates, a next-action card for the current state, and a detail tab reusing the thesis detail without the state card.</mark>

<div class="revision-legend">

<mark class="revision">Highlighted text</mark> marks material added or changed since the previous revision.

</div>

## 1. Executive summary

Build the system as a **modular monolith**:

- a React single-page application with role-specific portals;
- a FastAPI backend organized around explicit business modules;
- a separate background worker for email, reminders, registrar tasks, scheduling, retention, and KPI refreshes;
- <mark class="revision">SQLite as the initial database, used with a strict single-writer discipline and portable repositories;</mark>
- durable local manuscript storage behind a storage port.

The central domain concepts are **ThesisTopic**, **Thesis**, **ThesisAttempt**, **DefenceCall**, **Committee**, **DefenceAct**, **EvaluationScheme**, and **Result**. Thesis, attempt, topic, confidentiality, and committee lifecycles are modelled as explicit state machines with enforceable invariants. Academic policies—deadlines, committee rules, rubrics, grade weights, honors quotas, topic inactivity, and retention—are versioned and snapshotted so historical results remain reproducible.

All side effects use a **transactional outbox**. Email is never sent inside a database transaction, and registrar work is never implied by a database write. The registrar integration is a durable, human-operated **task/event bus**: the application emits tasks to a clerk console, and clerks reflect registrar events back into the application. A future direct integration can replace the console transport without changing the domain model.

<div class="revision">

SQLite is a reasonable initial database for a single-school workload if the system keeps transactions short, uses WAL mode, runs one API process and one worker, and keeps the schema and repositories portable. The requirement explicitly allows PostgreSQL to replace SQLite when that improves development or operations, so the architecture treats SQLite as the initial deployment baseline and keeps the replacement path low-friction rather than treating a database move as a rewrite. The expected ceiling is **320 theses per academic year**, with roughly **224 concentrated in the second term's first call**; that is comfortably within SQLite's capacity. The demanding moment is last-minute submission traffic, so manuscript uploads are treated as critical, durable writes rather than ordinary form submissions. The public thesis directory and the teacher service statistics are read models, not a reason to expose transactional tables directly.

</div>

## 2. Scope, assumptions, and drivers

### 2.1 In scope

- Durable thesis topic catalogue, multi-degree offering, requests, acceptance/rejection, agreement, and inscription.
- Thesis enrolment eligibility and a local mirror of registrar-confirmed enrolment, with term inscription and call submission deadlines.
- Committee appointment, online committee replacement, defence scheduling with rooms and slots, and committee-member lifecycle.
- Manuscript submission, plagiarism/format checks, approver review (advisor or tutor), and distribution.
- Advisor and committee evaluation schemes, rubrics, incidence minutes, results, honors, and NP handling.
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

### 2.3 Assumptions

- One school, one deployment, and a small operations team.
- The school has one official timezone; academic deadlines are expressed in that timezone but stored as exact UTC instants.
- Thesis topics are durable offerings independent of academic year or term. They are offered to one or more degrees, usually produce one thesis, and are disabled rather than deleted.
- The registrar interface is operated by clerks. Bulk exchanges such as eligibility, enrolment, and people onboarding use a versioned CSV file; individual actions use the clerk console. No direct API is required initially.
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
| A3 | <mark class="revision">SQLite with WAL, one API process, one worker, behind portable repositories</mark> | <mark class="revision">SQLite is the initial database; it is sufficient for at most 320 theses per year and roughly 224 in the peak term when writes are short and serialized. The requirement allows PostgreSQL to replace it when that improves development or operations.</mark> | <mark class="revision">No horizontal write scaling; PostgreSQL is a first-class replacement, and schema/query portability is enforced.</mark> |
| A4 | Transactional outbox for side effects | Emails and registrar tasks must not be lost or sent on rolled-back transactions. | At-least-once delivery with idempotent handlers and dedupe keys. |
| A5 | Registrar integration as a durable human-operated bus | Requirement forbids direct integration now, but future integration must be feasible. | Outbound tasks and inbound events share stable contracts; the clerk console is replaceable. |
| A6 | Invariants enforced in domain services and supported by database constraints | Some rules span multiple rows and cannot be expressed as simple constraints. | No direct table edits; all writes go through use cases. |
| A7 | Versioned policy snapshots | Rules, weights, and quotas change over time; old results must remain explainable. | Results and committees store the policy version used. |
| A8 | Local accounts first, behind an identity port; corporate OIDC later | The requirement starts with local identities, while a corporate identity provider is a probable future integration. | Argon2id password storage, activation and reset flows, server-side sessions; OIDC becomes an adapter rather than a rewrite. |
| A9 | Local file storage behind a port | Simple initial deployment; object storage can replace it later. | Files are streamed through authorized API endpoints, not served from a public directory. |
| A10 | UTC storage, injectable clock, explicit term calendar | Deadline and timezone bugs are costly and hard to test. | Domain logic never calls the system clock directly. |
| A11 | University Google Education SMTP adapter behind an email port | Gmail is the stated relay; provider details and limits should not leak into domain code. | Monitor quotas and deliverability; a university email API can replace the adapter later. |
| A12 | Versioned CSV for bulk registrar exchange | Clerks need a practical way to move hundreds of records between applications. | CSV import and export require headers, stable external IDs, validation, idempotent apply, and row-level error reports. |
| A13 | Topics are durable, term-independent, multi-degree offerings | The requirement defines topics as specific thesis offers with their own lifecycle, not per-term catalogue rows. | Topic–degree join table, owner-teaching validation, inactivity disablement, and snapshotting into the thesis. |
| A14 | Separate evaluation schemes for undergraduate and master degrees | Each level has two distinct rubrics and may have different weights; historical results must remain explainable. | Versioned `EvaluationScheme` with advisor rubric, committee rubric, dimensions, and global weights. |
| A15 | <mark class="revision">Confidentiality is a vice-dean-approved, time-bounded topic state</mark> | <mark class="revision">Students must know the status before requesting; approval is required before the topic opens, and the window later affects public release.</mark> | <mark class="revision">Closed reason set, written justification, pre-open approval gate, stored window, and a deferred expiry/public-release worker.</mark> |
| A16 | <mark class="revision">Defence scheduling is an OR-Tools CP-SAT batch optimisation with manual exception handling</mark> | <mark class="revision">Rooms, slots, committees, supervisors, and consecutive-service limits interact globally; OR-Tools is a proven fit for the bulk appointment problem.</mark> | <mark class="revision">`SchedulingRun` per call; planner port, explicit constraints, solver status/diagnostics, and provisional-to-firm appointments.</mark> |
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
| <mark class="revision">SQLite (initial)</mark> | Transactional data, audit, outbox, registrar tasks/events, projection tables. | <mark class="revision">Single writer on local SSD; PostgreSQL is a supported replacement.</mark> |
| File storage | Durable storage for manuscripts, auxiliary files, confidentiality evidence, public files, and archive extracts. | Local volume behind a storage port. |
| Reverse proxy | TLS, static SPA files, API routing, security headers. | Caddy or Nginx. |
| Google Education SMTP | Outbound email through the university Google Education account. | Provider service; standard quotas and daily limits apply. |
| Local authentication | Local accounts, password hashing, sessions, and role assignments inside the API. | Future corporate OIDC is an adapter behind the same identity port. |

### 5.2 Why this shape

- **Modular monolith instead of services.** The domain is highly interconnected: committees depend on teachers, theses, terms, and enrolment; results depend on submissions and policies. A single transactional boundary is an advantage. Microservices would introduce distributed consistency problems for little gain.
- **Separate worker instead of sending side effects inline.** Email and registrar tasks must survive process restarts. The worker also provides one place for retries, dead letters, and operational visibility.
- **SPA + API instead of server-rendered pages.** Required stack, and the clerk console and public directory benefit from a clear API boundary. The cost is that the API contract and authorization must be treated seriously.
- <mark class="revision">**SQLite is the initial deployment baseline, not a domain assumption.** At 320 theses per year, with about 224 in the peak term, SQLite is comfortably adequate. The requirement allows PostgreSQL to replace it when that improves development or operations, so schema, repositories, migrations, and tests are kept portable enough for a low-friction switch; the trigger is not limited to scale.</mark>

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

<div class="revision">

The replacement path is explicit and intended to be low-friction. Move to PostgreSQL if write contention, reporting load, a second school, or operational or development needs make SQLite the constraint. Keep SQLAlchemy models, Alembic migrations, and repositories portable; avoid SQLite-only SQL outside the SQLite adapter and migrations (for example `rowid`, `INSERT OR REPLACE`, or backend-specific date/UUID functions); keep connection pragmas in infrastructure; and run the repository suite against SQLite in CI plus a PostgreSQL smoke profile. A cutover is a dump/restore plus a short maintenance window; files remain behind the storage port.

</div>

## 6. Application architecture

### 6.1 Layers and dependency rule

```mermaid
flowchart TB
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
| Topics and agreements | <mark class="revision">Durable topic catalogue, single/double-degree offerings, co-advisors, external advisors, availability, confidentiality requests, student requests, and pending agreements.</mark> | <mark class="revision">ThesisTopic, ThesisTopicDegree, ThesisTopicCoadvisor, ThesisTopicExternalAdvisor, ConfidentialityRequest, TopicRequest, ThesisAgreement</mark> |
| Theses and attempts | <mark class="revision">Draft-to-inscription thesis lifecycle, snapshotted degrees/supervisors, registrar tasks/events, later attempts, eligibility, enrolment, and publication state.</mark> | <mark class="revision">Thesis, ThesisDegree, ThesisSupervisor, RegistrarTask, RegistrarEvent, ThesisAttempt, ThesisEnrolment</mark> |
| Committees and defence | Committee runs, appointment, replacement, scheduling runs, appointments, acts, attendance, evaluations, incidences. | Committee, CommitteeMember, CommitteeRun, CommitteeReplacement, CommitteeIssue, SchedulingRun, DefenceAppointment, DefenceAct, Evaluation |
| Submission | Manuscript versions, mandatory PDF and optional auxiliary file, checks, approver review, private notices, distribution. | Submission, SubmissionVersion, CheckResult, FileObject |
| Results and honors | Evaluation schemes, rubrics, grade computation, NP, result confirmation, honors proposals and decisions. | EvaluationScheme, Rubric, RubricDimension, Result, GradeComponent, HonorsProposal, HonorsDecision |
| Registrar bridge | <mark class="revision">Durable inscription tasks, inbound events, clerk console, correction/reconciliation, later CSV import/export and people onboarding.</mark> | <mark class="revision">RegistrarTask, RegistrarEvent</mark> |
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
- <mark class="revision">Solver-heavy planners sit behind a planner port; OR-Tools is an adapter, not a domain dependency.</mark>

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
| Term | Academic period with an inscription deadline, enrolment window, and defence calls. | A thesis inscribed after the deadline cannot enrol in that term. |
| DefenceCall | Ordinary or additional defence call inside a term. | Owns its submission deadline, defence period, slots, and room restrictions. |
| DefenceSlot | A bookable time range for a call. | Appointments must fit inside a slot. |
| Room | A defence venue. | Rooms can be unavailable for selected calls. |
| RoomBlackout | A room's unavailability for a call or time range. | Scheduling validation rejects appointments in blacked-out rooms. |
| Degree | Study programme, with level (degree or master). | <mark class="revision">`kind` is `SINGLE` or `DOUBLE`; single degrees carry immutable TFE credits; double degrees carry exactly two immutable same-level single bases and computed credits. Double degrees participate in topic offerings, student profiles, coordinator scopes, and honors pools.</mark> |
| DoubleDegreeBase | <mark class="revision">Immutable link from a double degree to one of its two single bases.</mark> | <mark class="revision">Exactly two positions per double degree; same level; duplicate, cross-level, and self links are rejected. Base links and single-degree TFE credits never change after creation.</mark> |
| KnowledgeArea | Area of knowledge. | Teachers belong to one or more; topics have a main and optional secondary area. |
| Person | Canonical identity for anyone in the academic community. | First name, surname, unique email when present, optional non-unique ID-card number, version; may be accountless or linked to one account. |
| Teacher | Teaching staff profile. | Links to one person; full-time flag, areas, degrees taught; all time-varying data is snapshotted at appointment. Contextual roles such as advisor, co-advisor, tutor, president, and vocal are domain relationships, not account roles. |
| Student | Student profile linked to one degree and one person. | Holds the student-only registrar user ID, degree, and academic state; name/email/ID-card come from the person. |
| ExternalPerson | Annotated external participant, such as a modality B advisor. | Links to one person; no account and no interactive access; may have an email for configured notifications. |
| <mark class="revision">TeacherDegree</mark> | Link between a teacher and a degree they teach. | Immutable assignment used for topic ownership and offered-degree eligibility; a teacher may teach several single degrees or bases of a double degree. Internal co-advisors do not need this link. |
| <mark class="revision">TeacherArea</mark> | Link between a teacher and a knowledge area. | One row per area; used for topic classification and committee eligibility. |

<div class="revision">

```mermaid
erDiagram
    direction TB
    ACADEMIC_YEAR ||--o{ TERM : "contains (1 -> 0..*)"
    TERM ||--o{ DEFENCE_CALL : "schedules (1 -> 0..*)"
    DEFENCE_CALL ||--o{ DEFENCE_SLOT : "offers (1 -> 0..*)"
    ROOM ||--o{ ROOM_BLACKOUT : "blocked_by (1 -> 0..*)"
    DEFENCE_CALL ||--o{ ROOM_BLACKOUT : "restricts (1 -> 0..*)"
    PERSON ||--o| TEACHER : "has_profile (1 -> 0..1)"
    PERSON ||--o| STUDENT : "has_profile (1 -> 0..1)"
    PERSON ||--o| EXTERNAL_PERSON : "has_profile (1 -> 0..1)"
    DEGREE ||--o{ STUDENT : "has (1 -> 0..*)"
    DEGREE ||--o{ DOUBLE_DEGREE_BASE : "defines (1 -> 0..*)"
    DEGREE ||--o{ TEACHER_DEGREE : "taught_by (1 -> 0..*)"
    TEACHER ||--o{ TEACHER_DEGREE : "teaches (1 -> 0..*)"
    TEACHER ||--o{ TEACHER_AREA : "has (1 -> 0..*)"
    KNOWLEDGE_AREA ||--o{ TEACHER_AREA : "groups (1 -> 0..*)"
```

</div>

### 7.2 Topic catalogue and requests

Topic offerings, co-advisorship, confidentiality, and student requests.

| Entity | Purpose | Key notes |
|---|---|---|
| ThesisTopic | Durable thesis offering, independent of academic year or term. | <mark class="revision">Owner teacher, title, abstract, modality, areas, offered degrees, and `last_interest_at`. Statuses are `DRAFT`, `CONFIDENTIALITY_APPROVAL`, `OPEN`, and `ASSIGNED`. Returning a topic to `DRAFT` is the disablement mechanism; topics are never deleted.</mark> |
| TopicDegree | The degrees for which a topic is offered. | <mark class="revision">One row per offered degree and no duplicated credit value. A DDST topic has exactly one double-degree offering; ordinary topics may offer one or more single degrees. The owner must teach every offered degree, or one base for a double degree.</mark> |
| <mark class="revision">ThesisTopicCoadvisor</mark> | Optional single co-advisor on a modality A topic. | Internal `Teacher` or `ExternalPerson` reference, never both; the advisor and co-advisor are distinct; read-only role. |
| <mark class="revision">ThesisTopicExternalAdvisor</mark> | External advisor attached to a modality B topic. | Existing `ExternalPerson` only; no account; required before a modality B topic opens. |
| ConfidentialityRequest | Request to restrict a topic for a defined reason and window. | <mark class="revision">One request per topic with a closed reason set and written justification. The vice-dean decides before the topic can open; Phase 1 stores no attachments. The window is recorded for the later public-release phase.</mark> |
| TopicRequest | Student’s hand raise for a topic. | At most one active request per student; records the degree snapshot and, when closed without a teacher decision, the closure reason. |

<div class="revision">

```mermaid
erDiagram
    direction TB
    TEACHER ||--o{ THESIS_TOPIC : "proposes (1 -> 0..*)"
    THESIS_TOPIC ||--o{ THESIS_TOPIC_DEGREE : "offered_for (1 -> 0..*)"
    DEGREE ||--o{ THESIS_TOPIC_DEGREE : "receives (1 -> 0..*)"
    THESIS_TOPIC ||--o| THESIS_TOPIC_COADVISOR : "has (1 -> 0..1)"
    THESIS_TOPIC ||--o| THESIS_TOPIC_EXTERNAL_ADVISOR : "has (1 -> 0..1)"
    THESIS_TOPIC ||--o| CONFIDENTIALITY_REQUEST : "requests (1 -> 0..1)"
    STUDENT ||--o{ TOPIC_REQUEST : "raises (1 -> 0..*)"
    THESIS_TOPIC ||--o{ TOPIC_REQUEST : "receives (1 -> 0..*)"
```

</div>

Shared entities from 7.1: `DEGREE`, `TEACHER`, `STUDENT`.

### 7.3 Thesis formation and inscription

Draft thesis creation, snapshots, supervisor roles, agreement, and registrar inscription.

| Entity | Purpose | Key notes |
|---|---|---|
| Thesis | Durable relationship between student, topic, degree, and supervisor set. | <mark class="revision">Created as `DRAFT` from an accepted request. Copies title, abstract, credits, modality, and areas; keeps an immutable source-topic reference; snapshots primary/base degrees and supervisors. <mark class="revision">The owner acceptance is recorded at thesis creation; the student acceptance moves it through `AGREED` to `PENDING_REGISTRAR_INSCRIPTION`. A student rejection deletes the draft thesis and publishes the topic again. A registrar rejection marks the thesis row `CANCELLED` as an audit tombstone because registrar tasks and events reference it, but removes it from the active workflow.</mark> Only a registrar event sets `INSCRIBED`.</mark> |
| <mark class="revision">ThesisDegree</mark> | Snapshot of a thesis primary degree and DDST base degrees. | Preserves kind, code, name, level, and credits at creation; never silently rewritten. |
| ThesisSupervisor | Role link between a thesis and a teacher or external person. | Roles are advisor, co-advisor, and tutor; exactly one person reference is set. The approver is the advisor in modality A and the tutor in modality B. |
| ThesisAgreement | Explicit acceptance by student and approver. | <mark class="revision">The approver acceptance is recorded automatically at thesis creation, using the thesis creation timestamp and storing the owner actor and thesis version. <mark class="revision">The student acceptance is the only remaining action; it completes the agreement and queues registrar inscription. Rejecting the draft deletes the thesis and marks the accepted request rejected.</mark></mark> |
| RegistrarTask | Outbound work for a clerk. | <mark class="revision">Phase 1 type `THESIS_INSCRIPTION`, created atomically with the completed agreement. Snapshots student registrar ID/name, degree codes, title, modality, credits, approver, confidentiality status, academic year, and dedupe key. Statuses `PENDING/CLAIMED/COMPLETED/FAILED/CANCELLED`.</mark> |
| RegistrarEvent | Inbound registrar fact reflected by a clerk. | <mark class="revision">Phase 1 types `THESIS_INSCRIPTION_CONFIRMED` and `THESIS_INSCRIPTION_REJECTED`, with academic year, external reference, structured rejection reason, notes, clerk, and dedupe key. Statuses `RECEIVED/APPLIED/REJECTED/RECONCILIATION`; duplicate confirmations are ignored.</mark> |

<div class="revision">

```mermaid
erDiagram
    direction TB
    TOPIC_REQUEST ||--o| THESIS : "creates (1 -> 0..1)"
    STUDENT ||--o{ THESIS : "writes (1 -> 0..*)"
    DEGREE ||--o{ THESIS : "belongs_to (1 -> 0..*)"
    THESIS_TOPIC ||--o{ THESIS : "originates (1 -> 0..*)"
    THESIS ||--o{ THESIS_DEGREE : "snapshots (1 -> 0..*)"
    THESIS ||--o{ THESIS_SUPERVISOR : "has (1 -> 0..*)"
    TEACHER ||--o{ THESIS_SUPERVISOR : "serves (1 -> 0..*)"
    EXTERNAL_PERSON ||--o{ THESIS_SUPERVISOR : "annotated_as (1 -> 0..*)"
    THESIS ||--o| THESIS_AGREEMENT : "accepts (1 -> 0..1)"
    THESIS ||--o{ REGISTRAR_TASK : "sends (1 -> 0..*)"
    REGISTRAR_TASK ||--o| REGISTRAR_EVENT : "reflects (1 -> 0..1)"
```

</div>

Shared entities from 7.1–7.2: `TOPIC_REQUEST`, `THESIS_TOPIC`, `DEGREE`, `STUDENT`, `TEACHER`, `EXTERNAL_PERSON`.

### 7.4 Enrolment and committees

Attempts, enrolment mirrors, committee composition, replacements, and issues.

| Entity | Purpose | Key notes |
|---|---|---|
| ThesisAttempt | One enrolment and defence cycle within a term and call. | Additional call is a new attempt with the same committee where possible. |
| ThesisEnrolment | Local mirror of registrar enrolment. | Confirmed by a clerk-reflected registrar event. |
| Committee | Three teachers serving a thesis. | Created by a committee run; includes eligibility snapshots. A replacement supersedes the previous committee while preserving history. |
| CommitteeMember | Role assignment (president, first vocal, second vocal). | Roles and members are never mutated silently; corrections and replacements are audited. |
| CommitteeRun | Batch appointment process for a term. | Stores diagnostics, run parameters, and outcome. |
| CommitteeReplacement | Replacement of a committee for an existing defence. | Mandatory reason, online revalidation, old/new committee links, approval, and notification state. |
| CommitteeIssue | Teacher-reported incompatibility with a designated committee. | Recorded even when handled manually; feeds teacher incompatibility statistics and replacement history. |

<div class="revision">

```mermaid
erDiagram
    direction TB
    THESIS ||--o{ THESIS_ATTEMPT : "has (1 -> 0..*)"
    TERM ||--o{ THESIS_ATTEMPT : "hosts (1 -> 0..*)"
    DEFENCE_CALL ||--o{ THESIS_ATTEMPT : "runs (1 -> 0..*)"
    THESIS ||--o{ THESIS_ENROLMENT : "has (1 -> 0..*)"
    TERM ||--o{ THESIS_ENROLMENT : "hosts (1 -> 0..*)"
    THESIS ||--o{ COMMITTEE : "assigned (1 -> 0..*)"
    TERM ||--o{ COMMITTEE_RUN : "runs (1 -> 0..*)"
    COMMITTEE_RUN ||--o{ COMMITTEE : "appoints (1 -> 0..*)"
    COMMITTEE ||--o{ COMMITTEE_MEMBER : "has (1 -> 0..*)"
    TEACHER ||--o{ COMMITTEE_MEMBER : "serves (1 -> 0..*)"
    COMMITTEE ||--o{ COMMITTEE_REPLACEMENT : "replaced_by (1 -> 0..*)"
    TEACHER ||--o{ COMMITTEE_ISSUE : "files (1 -> 0..*)"
    COMMITTEE ||--o{ COMMITTEE_ISSUE : "raises (1 -> 0..*)"
    COMMITTEE_ISSUE ||--o| COMMITTEE_REPLACEMENT : "resolves (1 -> 0..1)"
```

</div>

Shared entities: `THESIS`, `TERM`, `DEFENCE_CALL`, `TEACHER`.

### 7.5 Defence scheduling and act

Scheduling runs, defence appointments, rooms, slots, and the recorded act.

| Entity | Purpose | Key notes |
|---|---|---|
| SchedulingRun | Batch optimisation of defence appointments for a call. | <mark class="revision">Stores solver/version, parameters, seed, time limit, status, rooms, slots, constraints, diagnostics, and the resulting appointment plan.</mark> |
| DefenceAppointment | Date, time, room, slot, and call for a defence. | Has provisional and firm phases; at most one active appointment per attempt. |
| DefenceAct | What actually happened during the defence. | Records attendance, student attendance, acting president, incidence minutes. |

<div class="revision">

```mermaid
erDiagram
    direction TB
    DEFENCE_CALL ||--o{ SCHEDULING_RUN : "plans (1 -> 0..*)"
    SCHEDULING_RUN ||--o{ DEFENCE_APPOINTMENT : "proposes (1 -> 0..*)"
    COMMITTEE ||--o{ DEFENCE_APPOINTMENT : "schedules (1 -> 0..*)"
    DEFENCE_SLOT ||--o{ DEFENCE_APPOINTMENT : "hosts (1 -> 0..*)"
    ROOM ||--o{ DEFENCE_APPOINTMENT : "hosts (1 -> 0..*)"
    THESIS_ATTEMPT ||--o{ DEFENCE_APPOINTMENT : "books (1 -> 0..*)"
    DEFENCE_APPOINTMENT ||--o| DEFENCE_ACT : "results_in (1 -> 0..1)"
    DEFENCE_CALL ||--o{ DEFENCE_SLOT : "offers (1 -> 0..*)"
    ROOM ||--o{ ROOM_BLACKOUT : "blocked_by (1 -> 0..*)"
    DEFENCE_CALL ||--o{ ROOM_BLACKOUT : "restricts (1 -> 0..*)"
```

</div>

Shared entities: `DEFENCE_CALL`, `DEFENCE_SLOT`, `ROOM`, `ROOM_BLACKOUT`, `COMMITTEE`, `THESIS_ATTEMPT`.

### 7.6 Submission and evaluation

Manuscripts, files, checks, evaluation schemes, and private evaluations.

| Entity | Purpose | Key notes |
|---|---|---|
| Submission | Manuscript submission for an attempt. | May have several versions; one active. |
| SubmissionVersion | Immutable manuscript plus optional auxiliary material. | One mandatory PDF manuscript and one optional ZIP-like auxiliary file; checksums and durable storage. |
| FileObject | Stored file metadata. | Access always authorized; content-addressed key; checksum verified on write and integrity checks. |
| CheckResult | Plagiarism or format check result. | Mandatory before approver approval. |
| EvaluationScheme | Versioned evaluation scheme for a degree level. | One current scheme per level—undergraduate and master—holding the advisor and committee rubrics and global weights. |
| Rubric | A named rubric with weighted dimensions. | Kinds are advisor and committee member; dimension weights must sum to 100%. |
| RubricDimension | One scored dimension of a rubric. | <mark class="revision">Title, descriptive text, weight, and 0.00–10.00 score bounds; scores use two decimals.</mark> |
| Evaluation | Private evaluation using a rubric. | Committee evaluation belongs to an act; advisor/approver evaluation belongs to the submission. Scores are private until the release phase. |

<div class="revision">

```mermaid
erDiagram
    direction TB
    THESIS_ATTEMPT ||--o{ SUBMISSION : "submits (1 -> 0..*)"
    SUBMISSION ||--o{ SUBMISSION_VERSION : "has (1 -> 0..*)"
    SUBMISSION_VERSION ||--o{ FILE_OBJECT : "contains (1 -> 0..*)"
    SUBMISSION_VERSION ||--o{ CHECK_RESULT : "checked_by (1 -> 0..*)"
    SUBMISSION ||--o| EVALUATION : "advisor_evaluation (1 -> 0..1)"
    DEFENCE_ACT ||--o{ EVALUATION : "collects (1 -> 0..*)"
    COMMITTEE_MEMBER ||--o{ EVALUATION : "writes (1 -> 0..*)"
    EVALUATION_SCHEME ||--o{ RUBRIC : "defines (1 -> 0..*)"
    RUBRIC ||--o{ RUBRIC_DIMENSION : "contains (1 -> 0..*)"
```

</div>

Shared entities: `THESIS_ATTEMPT`, `DEFENCE_ACT`, `COMMITTEE_MEMBER`.

### 7.7 Results, honors, and retention

Final results, grade components, honors proposals and decisions, and retention exports.

| Entity | Purpose | Key notes |
|---|---|---|
| Result | Final thesis result for an attempt. | <mark class="revision">Stores scheme snapshot, inputs, components, two-decimal final note, and NP marker; student-visible only when consolidated.</mark> |
| GradeComponent | A stored contribution to the final note. | Advisor note, committee note, participating member scores, weights, and NP marker, all snapshotted. |
| HonorsProposal | Committee proposal for honors. | <mark class="revision">Only allowed at or above the configured threshold for a passing result.</mark> |
| HonorsDecision | Coordinator decision per degree and term. | Must respect the maximum number of honors for that degree and term. |
| RetentionRun | Scheduled expunge of an old academic year. | Refuses to run until a verified archive extract exists. |
| RetentionExport | Universally readable archive of a year's data and files. | Static pages or CSV tables plus files, manifest, checksum, and clerk preservation reference; not public. |

<div class="revision">

```mermaid
erDiagram
    direction TB
    THESIS_ATTEMPT ||--o| RESULT : "yields (1 -> 0..1)"
    RESULT ||--o{ GRADE_COMPONENT : "stores (1 -> 0..*)"
    RESULT ||--o| HONORS_PROPOSAL : "considered_for (1 -> 0..1)"
    HONORS_PROPOSAL ||--o| HONORS_DECISION : "decided_by (1 -> 0..1)"
    RETENTION_RUN ||--o{ RETENTION_EXPORT : "produces (1 -> 0..*)"
```

</div>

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

<div class="revision">

```mermaid
erDiagram
    direction TB
    PERSON ||--o| USER : "owns (1 -> 0..1)"
    USER ||--o{ SESSION : "opens (1 -> 0..*)"
    USER ||--o{ ROLE_ASSIGNMENT : "receives (1 -> 0..*)"
    ROLE_ASSIGNMENT ||--o{ ROLE_ASSIGNMENT_SCOPE : "scopes (1 -> 0..*)"
    USER ||--o{ AUDIT_EVENT : "acts (1 -> 0..*)"
    USER ||--o{ CORRECTION_REQUEST : "requests (1 -> 0..*)"
    PERSON ||--o{ NOTIFICATION : "receives (1 -> 0..*)"
    NOTIFICATION ||--o{ EMAIL_DELIVERY : "attempts (1 -> 0..*)"
```

</div>

Shared entity: `PERSON`. `ReminderSchedule`, the projection tables, `KpiSnapshot`, and `PolicySet` are operational read/configuration tables with no ownership edge shown.

<div class="revision">

**Not shown.** The diagrams show structural relationships only. Statuses, dedupe keys, actor and version fields, confidentiality evidence, evaluation content, correction workflow details, read-model metadata, and policy JSON are omitted. `ThesisSupervisor` holds the advisor, co-advisor, and tutor roles, with either a teacher or an external-person reference. An `ExternalPerson` may be attached to a thesis as an advisor and may have an email for configured notifications, but never has an account or permissions.

</div>

### 7.9 State machines

<div class="revision">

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
    [*] --> DRAFT: request accepted; owner acceptance auto-signed
    DRAFT --> AGREED: student accepts agreement
    DRAFT --> [*]: student rejects; thesis and request deleted; topic published again
    AGREED --> PENDING_REGISTRAR_INSCRIPTION: registrar task created
    PENDING_REGISTRAR_INSCRIPTION --> INSCRIBED: registrar confirmation event
    PENDING_REGISTRAR_INSCRIPTION --> CANCELLED: registrar rejection; thesis removed and topic published again
    DRAFT --> CANCELLED: degree disabled or assignment withdrawn
    AGREED --> CANCELLED: degree disabled or assignment withdrawn
    PENDING_REGISTRAR_INSCRIPTION --> CANCELLED: degree disabled or assignment withdrawn
    INSCRIBED --> COMPLETED: final result consolidated as pass
    INSCRIBED --> CLOSED: withdrawn or no further attempts
    COMPLETED --> [*]
    CLOSED --> [*]
```

</div>

Rules of thumb:

- <mark class="revision">A topic is a durable offering independent of term. `DRAFT` is editable and private; `OPEN` is visible to students for the enrolled degree; `ASSIGNED` produced a thesis and is not offered again while that thesis is active or inscribed. A topic is returned to `DRAFT` rather than deleted, and re-enabling is always an explicit owner action.</mark>
- <mark class="revision">Confidentiality approval is a prerequisite for `OPEN`, not a gate at inscription. Students see the status before requesting. A substantive edit after approval withdraws the request and requires a new vice-dean decision. The expiry worker is deferred to the public-release phase.</mark>
- <mark class="revision">The thesis keeps an immutable source-topic reference and its own degree/base/credit, content, and supervisor snapshots. <mark class="revision">Request acceptance records the owner's agreement acceptance and leaves the thesis in `DRAFT`; the student's acceptance creates the registrar task and moves it to `PENDING_REGISTRAR_INSCRIPTION` in one transaction.</mark> Only a valid registrar event sets `INSCRIBED`.</mark>
- <mark class="revision">A degree or base-degree disable cancels pending requests and non-inscribed theses and returns their topics to `DRAFT`; inscribed theses and assigned topics are preserved. Re-enabling a degree does not automatically reopen topics, requests, or double degrees.</mark>
- <mark class="revision">The thesis is the durable academic relationship; the attempt is the operational cycle. A failed attempt does not delete the thesis. A passing consolidated result closes it as `COMPLETED`; a withdrawn thesis is `CLOSED`.</mark>
- <mark class="revision">An additional call is a **new attempt** in the same term, with the same committee where possible, and its own enrolment.</mark>
- <mark class="revision">Honors are not an attempt state; they are a separate decision attached to a passing result.</mark>
- <mark class="revision">`NP` means *not evaluated*; a student who does not attend the defence receives `NP`, which is always a fail and cannot receive honors.</mark>
- <mark class="revision">Incidence review is a gate on result confirmation, not a separate lifecycle.</mark>

**Thesis attempt** (one enrolment and defence cycle per term and call):

<div class="revision">

```mermaid
stateDiagram-v2
    [*] --> PLANNED: attempt created for a term/call
    PLANNED --> ENROLLED: registrar enrolment confirmed
    PLANNED --> CANCELLED: no enrolment
    ENROLLED --> UNDER_REVIEW: manuscript submitted
    UNDER_REVIEW --> ENROLLED: changes requested
    UNDER_REVIEW --> APPROVED_FOR_DEFENCE: approver approves before call deadline
    APPROVED_FOR_DEFENCE --> DEFENDED: defence act held
    DEFENDED --> EVALUATED: evaluations complete
    DEFENDED --> NP: student absent
    EVALUATED --> PASSED: final note at or above 5.00
    EVALUATED --> FAILED: final note below 5.00
    ENROLLED --> EXPIRED: call submission deadline missed
    UNDER_REVIEW --> EXPIRED: call deadline missed before approval
    EXPIRED --> [*]: new attempt may be opened
    NP --> [*]: fail
```

</div>

Rules of thumb:

- The thesis is the durable academic relationship; the attempt is the operational cycle. A failed attempt does not delete the thesis. A passing consolidated result closes it as `COMPLETED`; a withdrawn thesis is `CLOSED`.
- A topic is a durable offering independent of term. It is disabled rather than deleted, can be edited while disabled, and can be re-enabled only when no agreement is in progress and any prior thesis is completed, closed, or cancelled.
- Confidentiality is a gate on inscription, not a thesis deletion or a permanent state. An approved window expires and the thesis then follows public release.
- An additional call is a **new attempt** in the same term, with the same committee where possible, and its own enrolment.
- Honors are not an attempt state; they are a separate decision attached to a passing result.
- <mark class="revision">`NP` means *not evaluated*; a student who does not attend the defence receives `NP`, which is always a fail and cannot receive honors.</mark>
- Incidence review is a gate on result confirmation, not a separate lifecycle.

### 7.10 Invariants and how they are enforced

| ID | Invariant | Primary enforcement |
|---|---|---|
| I01 | <mark class="revision">A student has at most one `PENDING` topic request. Requesting a topic is limited to open topics offered to the student's active degree. A student/topic pair cannot be requested twice, except when the previous request was closed because the topic was assigned to another student and the topic is open again.</mark> | <mark class="revision">Partial unique index on `topic_request(student_id) WHERE status = 'PENDING'`; unique `(topic_id, student_id)` with controlled reactivation; service checks the offered degree and active degree.</mark> |
| I02 | <mark class="revision">A topic has at most one accepted request and resulting thesis. Acceptance, topic `ASSIGNED`, request resolution, and thesis creation commit in one `BEGIN IMMEDIATE` transaction.</mark> | <mark class="revision">Topic status gate; one accepted request per topic; transactional service.</mark> |
| I03 | <mark class="revision">A thesis is inscribed only after the owner acceptance is recorded at request acceptance, the student performs the remaining authenticated acceptance, and a clerk records a valid registrar confirmation event. Confidentiality is approved before the topic opens.</mark> | <mark class="revision">Thesis state machine; agreement actor/version fields; request-acceptance transaction auto-signs the owner; registrar event application; no direct `INSCRIBED` command.</mark> |
| I04 | <mark class="revision">Thesis degree, base degrees, credits, title, abstract, modality, areas, supervisors, and source topic are snapshotted at creation. Later topic or reference-data edits do not change the thesis.</mark> | <mark class="revision">`Thesis` and `ThesisDegree`/`ThesisSupervisor` rows are immutable provenance; services read the snapshot.</mark> |
| I05 | Committee appointment and submission require confirmed enrolment for the attempt. | Domain service checks enrolment status; attempt references its enrolment record. |
| I06 | A committee has exactly three members: one president and two vocals. | Domain service inside one transaction; unique `(committee_id, role)` and `(committee_id, teacher_id)`. |
| I07 | No supervisor of the thesis—advisor, co-advisor, or tutor, including an external advisor—can be a committee member. | Candidate set excludes every `ThesisSupervisor` link; external persons are not committee candidates; snapshots recorded. |
| I08 | Committee area rules are satisfied exactly: president and first vocal intersect the thesis areas, at least one covers the main area, and the second vocal follows the degree-level rule. | `CommitteePolicy` evaluator with set-based checks and degree-level variations; run output records which rules each member satisfies. |
| I09 | Committee members are full-time and president/first vocal teach on the thesis degree. | Teacher master data snapshot at appointment; policy evaluator. |
| I10 | At most one active defence appointment per attempt; the appointment lies inside a valid slot and an available room of the call's defence period. | Partial unique index; calendar, slot, and room validation in the scheduling service. |
| I11 | A submission has one active version; only the active version can be approved. | Domain state transition; unique partial index on active version. |
| I12 | Approver approval requires plagiarism check, format check, and a completed advisor rubric. | Domain service checks mandatory `CheckResult` rows and the approver evaluation; the approver is the advisor in modality A and the tutor in modality B. |
| I13 | Manuscript and the private approver notice become visible to the committee only after approval for defence. The submitted advisor evaluation is not visible to the committee until the act closes. | Authorization policy plus explicit access grants; evaluation-release phase check. |
| I14 | <mark class="revision">Each participating committee member files at most one evaluation per act; each evaluation uses the committee rubric; every dimension is scored; dimensions have a title, description, and weight; the weights sum to 100%; and numeric scores are two-decimal values in 0.00–10.00.</mark> | Unique `(act_id, committee_member_id)`; rubric configuration and value-object validation. |
| I15 | <mark class="revision">The final note is deterministic: each rubric application yields a two-decimal score in 0.00–10.00, the committee note is the mean of member notes, and the final note is the weighted mean of advisor and committee notes using the snapshotted scheme, quantized to two decimals with the snapshotted rounding rule.</mark> | Grade calculator reads only snapshotted rubrics, weights, and scores; exact Decimal arithmetic. |
| I16 | A result with an incidence minute cannot be confirmed before vice-dean review. | Result state gate; reviewer identity recorded. |
| I17 | A defence held with two members records the absent member, any president substitution, and adjusted weights. | `DefenceAct` captures actual participation; committee rows stay historical. |
| I18 | <mark class="revision">Honors are awarded only to proposed theses at or above the configured threshold and never exceed the quota for the degree and term.</mark> | Domain service with quota check and coordinator authorization. |
| I19 | No hard deletion of academic records, except an approved retention expunge after a verified archive extract. Corrections revalidate invariants and are audited. | Soft void/status fields; correction use cases; retention service; append-only audit. |
| I20 | Deadlines are evaluated against the term calendar, the call submission deadline, and server clock, never the browser clock. | Injectable `Clock` port; deadline instants stored per term and call. |
| I21 | Committee members can access the complete defence dossier after approval; submitted committee evaluations and the advisor evaluation become visible to that defence's committee after the act closes, while drafts remain private. | Access grants plus an evaluation-release phase check; sensitive reads are logged. |
| I22 | The final result, NP status, and honors information are visible to the student only after consolidation. | Result state gate and a student-scoped result projection; honors proposal and final award are included. |
| I23 | The approver is always a teacher—the advisor in modality A or the tutor in modality B. An external person never authenticates or approves. | Thesis supervisor validation; only `Teacher` accounts can perform approver actions. |
| I24 | Supervisor composition matches the modality: A has a teacher advisor and no tutor; B has a teacher tutor and an external-person advisor. Co-advisors are optional. | Domain service validates roles and person types; unique active advisor/tutor constraints. |
| I25 | <mark class="revision">A topic has at least one offered degree and its owner teaches every offered single degree; a DDST topic is offered to exactly one double degree and the owner must teach at least one base. A DDST topic never offers a base or another degree. Topics are never deleted.</mark> | <mark class="revision">`ThesisTopicDegree` validation and teacher-degree queries; partial cycle checks; topic state transitions and inactivity worker.</mark> |
| I26 | A thesis can enrol in a term only if it was inscribed before that term's end-of-inscription-period. Inscription in a later term is allowed. | Eligibility service checks `thesis.inscribed_at` against the term deadline; attempts reference the term. |
| I27 | An attempt is eligible for defence in a call only if the active submission was approved before that call's end-of-submission-period. | Call deadline check in the approver transition and defence gate; expired attempts cannot be appointed. |
| I28 | <mark class="revision">Confidentiality is allowed only for the closed reason set and fixed windows, requires a written justification and vice-dean approval before the topic can open. Phase 1 stores no supporting documents; automatic expiry waits for the public-release phase. An approved request exposes its configured embargo window; the end date is known only once the defence has ended.</mark> | <mark class="revision">`ConfidentialityRequest` state machine; `_open_topic` validation; audit and outbox events.</mark> |
| I29 | <mark class="revision">`NP` means not evaluated. A student who does not attend the defence receives `NP`, which is a fail; no honors proposal is allowed.</mark> | `DefenceAct` student-attendance flag; result calculator and honors gate. |
| I30 | A committee replacement requires a mandatory reason, an entire hard-constraint revalidation, a new committee with an online solver, preserved history, and notification after it becomes solid. | `CommitteeReplacement` use case; same eligibility policy; audit and outbox events. |
| I31 | Defence appointments never double-book a room, slot, committee member, or any thesis supervisor; appointments fit the call period; no member exceeds the configured consecutive-service limit. | `SchedulingRun` constraint validator; database overlap constraints where possible; manual override audited. |
| I32 | Retention expunge happens only after a complete year extract is produced, checksummed, and verified; otherwise the year remains. Passed students are expunged with their thesis data, while teacher committee attendance may be retained longer. | Retention service, export manifest, two-step approval, audit; no generic deletion endpoint. |
| I33 | Public information is served only from allow-listed projections. Finished theses are public by default, except while an approved confidentiality window is active; private notices, evaluations, and confidential files are never public. | Public read-model builder and confidentiality filter; public endpoints never touch transactional tables. |
| I34 | At least one active superuser always exists, and no superuser can bypass domain invariants. | Account-management service rejects deactivating the last superuser; all privileged changes are typed and audited. |
| I35 | <mark class="revision">Registrar inscription tasks and events are idempotent: one AGREED thesis creates one inscription task, duplicate confirmations have no additional effect, a rejection leaves a visible rejected task/event, and the failed inscription is restarted from the topic rather than corrected in place.</mark> | <mark class="revision">Unique task/event dedupe keys, transactional event application, `PENDING_REGISTRAR_INSCRIPTION` status gate, and no correction endpoint for a removed thesis.</mark> |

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
| Topic policy | <mark class="revision">Phase 1 stores the inactivity threshold as `admin_setting` key `topic.inactivity_terms` (default 2 completed academic terms); only `SUPERUSER` writes it and `CLERK_ADMIN` may read it. Offered-degree rules, TFE credits, double-degree bases, and confidentiality reasons are validated in code. Later policy versions can move this setting into a `PolicySet`.</mark> |
| Committee policy | Supervisor exclusions, the exact area rules, degree-level variations for master theses, full-time requirement, fairness weights, replacement rules. |
| Scheduling policy | <mark class="revision">Rooms, room blackouts, time slots, supervisor-overlap rule, maximum consecutive committee services `K`, batch objective weights, solver time limit and parameters, deterministic seed, manual override rules.</mark> |
| Evaluation policy | <mark class="revision">Two schemes (undergraduate and master), advisor and committee rubrics, dimension weights, global advisor/committee weights, fixed pass mark 5.00, honors threshold, rounding rule, NP and two-member adjustments.</mark> |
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
- <mark class="revision">rubric dimensions with a title, descriptive text, weight, and a two-decimal 0.00–10.00 score;</mark>
- global weights for the advisor note and the committee note;
- <mark class="revision">the honors threshold, while the pass mark is always 5.00;</mark>
- <mark class="revision">the rounding rule for final notes (default half-up).</mark>

For one rubric application, the note is the weighted sum of its dimension scores. The committee note is the arithmetic mean of the participating members' notes. The final note is:

```text
final = advisor_weight × advisor_note + committee_weight × committee_note
```

<div class="revision">

with the weights summing to 100%. Numeric scores are two-decimal values; final notes are quantized to two decimals using the snapshotted rounding rule. `NP` is a non-numeric result-level value, not a dimension score. A two-member defence uses the policy's adjustment for the missing member, and the result records the actual weights used. A student who does not attend receives `NP`, which is always a fail. Results store the scheme version, rubric versions, scores, computed notes, and weights so historical results remain reproducible.

</div>

## 8. Core workflows

### 8.1 From topic to inscription

<div class="revision">

1. A teacher creates a **thesis topic** in `DRAFT`. It carries title, abstract, modality, a main and optional secondary knowledge area, one or more offered degrees, and an optional co-advisor. A single-degree topic may offer several single degrees; a DDST topic is offered to exactly one double degree and never to its bases. The owner must teach every offered single degree, or at least one base of a double degree.
2. Before opening, the owner may request confidentiality. The vice-dean reviews one of the three fixed reasons and the written justification. Approval is required before `OPEN`; rejection or withdrawal returns the topic to `DRAFT`. A substantive edit invalidates the approval.
3. A modality B topic must already reference an active `ExternalPerson` advisor selected from the directory. The tutor owns the topic, is the approver, and remains the university-side supervisor; the external advisor has no account and no approval rights.
4. The owner publishes the topic. `OPEN` requires every offered degree and every base of an offered double degree to be active. Students see only published topics for their enrolled degree; a double-degree student sees only DDST topics for that double degree. A double-degree topic is never visible to either base.
5. A student creates one `PENDING` **topic request** for an offered degree of a published topic. The catalogue filters by the student's active degree. A student may hold only one active request (pending or accepted); a student/topic pair cannot be requested twice except when the previous request was closed because the topic was assigned to another student and the topic is open again. A student with an assigned thesis cannot request another topic. Before the owner decides, the student may withdraw the pending request.
6. The topic owner accepts or rejects a pending request. Acceptance atomically:
   - marks the request accepted, <mark class="revision">closes the other pending requests with reason `TOPIC_ASSIGNED_OTHER`, notifies those students that they can apply elsewhere, and sets the topic `ASSIGNED`;</mark>
   - creates the **Thesis** in `DRAFT` with an immutable source-topic reference;
   - snapshots the chosen degree, DDST base degrees, credits, title, abstract, modality, areas, and the supervisor configuration;
   - creates the **ThesisAgreement** <mark class="revision">with the owner acceptance recorded at thesis creation time, because accepting the request is the owner's agreement decision</mark>, and the registrar notification/workflow state.
   Rejection preserves the request for history and leaves the topic published.
7. <mark class="revision">The student performs the only remaining authenticated **acceptance**. When the student accepts, the same transaction creates one **RegistrarTask** for the thesis and moves the thesis through `AGREED` to `PENDING_REGISTRAR_INSCRIPTION`. If the student rejects the draft instead, the thesis is deleted, the accepted request is marked `REJECTED` so the same topic cannot be requested again, the topic is published again, and other pending requests remain available for the owner to accept.</mark>
8. A clerk lists the inscription task, selects the academic year, records the external registrar reference, and records one outcome. The clerk never edits the thesis directly:
   - confirmation applies a `THESIS_INSCRIPTION_CONFIRMED` event and sets `INSCRIBED`;
   - <mark class="revision">rejection records a structured reason plus notes, preserves the failed task/event, marks the thesis row `CANCELLED` as an audit tombstone, publishes the topic again, returns the accepted request to `PENDING`, keeps every request, and notifies the student and all supervisors with the reason and clerk details;</mark>
   - a duplicate confirmation is ignored; no in-place correction is offered after rejection, so the process restarts from the topic while the failed task/event remain as history;
   - a late confirmation after cancellation becomes a reconciliation event and cannot resurrect the thesis.
9. A degree or base-degree disable cancels pending requests and non-inscribed theses, cancels pending registrar tasks, and returns affected topics without an inscribed thesis to `DRAFT`. Inscribed theses and their assigned topics are preserved. Disabling a base degree also disables its double degree. Re-enabling a degree does not restore topics, requests, or double degrees automatically.
10. An `OPEN` topic with no request for the configured number of completed academic terms returns to `DRAFT` on the next worker run. The default is two terms; only `SUPERUSER` may change the threshold, and the worker never reopens topics.

</div>

### 8.2 Enrolment and committee appointment

1. An inscribed thesis may be enrolled in the first term after inscription or in a later term. The application computes **candidate eligibility** from its own data: inscribed thesis, active degree, and inscription before that term's end-of-inscription-period. Official eligibility and enrolment remain registrar decisions.
2. It emits a registrar task to mark eligibility in the registrar application. The clerk performs the action and records an external reference.
3. The registrar confirms enrolments. A clerk reflects them into the application through the clerk console or a CSV import; each confirmation is a **registrar event** with a dedupe key.
4. Each confirmed enrolment is attached to a **ThesisAttempt**, with the term and the ordinary or additional `DefenceCall`. Attempts may be pre-created as `PLANNED` during eligibility, then move to `ENROLLED` on confirmation.
5. After the enrolment period ends, a **committee run** proposes committees for all confirmed attempts in the term:
   - hard eligibility rules are applied;
   - fairness is optimized across the batch;
   - each assignment stores a rule trace and teacher-data snapshots.
   Late and additional enrolments trigger incremental runs with the same rules.
6. <mark class="revision">After committees exist, a **scheduling run** proposes defence appointments for the full call using the OR-Tools CP-SAT planner in §9.7, with rooms, slots, room blackouts, committee availability, supervisor conflicts, and the consecutive-service limit. Initial appointments may be provisional and become firm when the run is confirmed. Every appointment always includes date, time, and place.</mark>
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
- A submission version contains one mandatory manuscript PDF and one optional auxiliary file, typically ZIP-like. The aggregate storage budgets are about 40 GB for manuscripts and 60 GB for auxiliary material; per-file limits are configurable inside those budgets.
- Students may submit a new version while changes are requested and the call's submission deadline has not passed; previous versions are retained.
- Plagiarism and format checks are mandatory and recorded with evidence. Initially they are performed manually or with external tools whose results are uploaded; later they can be automated behind a port.
- The approver completes the **advisor rubric**, optionally attaches a private notice, and approves. The private notice is visible to committee members only after approval, never to the student. The advisor evaluation itself is released to the committee only after the act closes.
- Once approved, the version is frozen and distributed through access grants. Downloads are authorized and logged.
- Approval creates the committee's **defence dossier**: the approved manuscript, auxiliary file, private approver notice, appointment, and defence details. It does not include the submitted advisor evaluation.
- If the call's submission deadline passes without approval, the attempt expires and the student must confirm an additional enrolment to open a new attempt.

### 8.4 Defence, evaluation, and honors

1. The president manages the act: opens it, records committee attendance and student attendance, and closes it.
2. If a member cannot attend, the act can proceed with two members. If the president is absent, one of the remaining members is recorded as acting president. The act stores the actual composition and adjusted weights; the committee record remains untouched.
3. <mark class="revision">Each participating member submits a private evaluation using the **committee rubric** (two-decimal 0.00–10.00 scores per dimension). Members cannot see each other’s drafts before the act is closed; after it is closed, the submitted committee evaluations and the advisor evaluation become visible to that defence's committee.</mark>
4. Optional **incidence minutes** are recorded per member. If any exist, the result becomes `PROVISIONAL` and requires vice-dean review before it is considered solid.
5. <mark class="revision">If the student did not attend, the result is `NP` (not evaluated) and a fail; no honors proposal is possible.</mark>
6. <mark class="revision">Otherwise, the grade calculator applies the snapshotted **evaluation scheme**: the advisor note comes from the advisor rubric, the committee note is the mean of the participating members' notes, and the final note is the weighted mean using the scheme's global weights, quantized to two decimals. The pass mark is always 5.00. A two-member act uses the policy's adjustment and records the actual weights.</mark>
7. If the result passes and meets the honors threshold, the committee may file a **honors proposal**.
8. At the end of the term, the degree coordinator decides honors among proposals, respecting the maximum quota for the degree and term. The decision is audited and notified.
9. Once consolidated, the result is visible to the student, including the honors proposal and the final honors award if one is granted. A **grade transfer task** is emitted for the registrar. A passing consolidated result moves the thesis to `COMPLETED`; a failed result leaves it inscribed for a possible new procedure.
10. A finished thesis becomes public by default after consolidation, unless an approved confidentiality window is active. Public release uses the allow-listed public projection and never exposes private notices, evaluations, or confidential files.

<div class="revision">

The result lifecycle is explicit: `COMPUTED -> CONSOLIDATED` when no incidence exists, or `COMPUTED -> PROVISIONAL -> CONSOLIDATED` after vice-dean review. An `NP` result (canonically, student absent) follows the same consolidation gate and is a fail. Only `CONSOLIDATED` results are student-visible or transferable to the registrar.

</div>

### 8.5 Additional call and failure

- Additional call is for theses not fully submitted before the ordinary call's submission deadline. Eligibility is checked against the ordinary attempt status: the attempt must not have reached `APPROVED_FOR_DEFENCE` by that deadline. It requires a new, specific enrolment, which creates a new attempt in the additional call.
- The ordinary appointment is cancelled; the same committee is reused where members remain eligible and available. The additional call has its own submission deadline, rooms, and slots. Any replacement is validated against the same policy.
- If a committee considers the thesis failed, the attempt closes as `FAILED` or `NP`. The student begins again as a new procedure: either a new attempt on the same thesis or a new thesis/topic. A new procedure produces a new committee run. A topic can be re-enabled only when no active agreement or thesis still uses it.
- Honors are never carried over from a failed or reopened attempt.

### 8.6 Incidences, appeals, and privileged corrections

Appeals and unstandard situations are handled by humans outside the application; the application provides a controlled way to reflect their outcome.

- Every correction goes through a **typed correction command** for a specific aggregate: thesis, attempt, committee, appointment, submission, evaluation, result, etc. The correction surface covers every mutable field; state rewinds use explicit reopen/correct actions rather than arbitrary assignment.
- A correction carries the target ID, expected version, the requested changes, a mandatory reason, and the actor identity.
- The aggregate is loaded, the change is applied, and **all invariants and state transitions are revalidated** exactly as in a normal workflow.
- Derived values (grades, honors quotas, access grants) are recalculated or explicitly marked for recalculation.
- The correction is written to the audit log with before/after values. Sensitive corrections—grades, committee composition, result confirmation—require a second privileged approval (four-eyes).
- Hard deletion is not supported for ordinary corrections. The only hard-delete path is the approved retention expunge described below; drafts may be discarded, and academic records are otherwise voided, superseded, or corrected with history.
- No direct SQL console or generic table editor is exposed, because it would bypass invariants and audit. The superuser has full application powers, but still acts through audited commands and invariant checks.

This fulfils the requirement that a privileged user can change any record while guaranteeing data-model invariants, without turning the application into an ungoverned database front end.

### 8.7 Confidentiality and public release

Confidentiality is an administrative restriction on public access, not an intellectual-property decision.

<div class="revision">

1. A topic may be marked confidential with one of the closed reasons and a written justification:
   - non-anonymizable personal data: 2 years;
   - confidential industry contract: 2 years;
   - invention or patent intention: 6 months.
2. The vice-dean reviews the reason and justification **before the topic can open**. Without approval, a topic that needs confidentiality stays in `DRAFT` or `CONFIDENTIALITY_APPROVAL`. Rejection or withdrawal returns it to `DRAFT`; a substantive edit invalidates the approval and requires a new decision. The decision is audited.
3. Approval records the decision maker, reason, window, and decision time. Phase 1 does not store attachments; the window is recorded for the later public-release phase and is not yet expired automatically.
4. The confidentiality window will be anchored to publication/result consolidation by default in the public-release phase; the stored decision remains the historical record.
5. Finished theses are public by default after consolidation unless an approved, unexpired confidentiality window applies. Public metadata for theses in development includes title, degree, credits, abstract, supervisors, committee, defence appointment, and confidentiality status, as listed in the public information requirement. Manuscripts and auxiliary files are public only when the thesis is published and not confidential.
6. Private notices, evaluations, and confidentiality evidence are never part of the public projection.

</div>

## 9. Committee appointment engine

Committee appointment is the most rule-dense part of the system. It is designed as an explicit, inspectable batch process rather than an implicit query. One defence is served by exactly one committee; the same committee may serve the ordinary and additional defence of the same thesis, but a new procedure after failure requires a new run.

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
6. <mark class="revision">**Escalation.** If batch size or constraints grow, the planner interface allows replacing backtracking with an OR-Tools CP-SAT or min-cost-flow solver without changing the domain model.</mark>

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

<div class="revision">

The preferred batch planner is **OR-Tools CP-SAT**, isolated behind a `SchedulingPlanner` port. The planner reads a consistent snapshot of the call, builds the model with the hard constraints above and the policy objective, and runs in the worker—not in an API request. It uses a fixed seed, fixed search parameters, and deterministic tie-breaking; because a wall-clock limit can make the solver's internal search vary, the persisted plan and diagnostics are the authoritative record. The objective minimises the number of changes from provisional appointments, then room/slot fragmentation and unnecessary gaps.

A run stores the solver name/version, model parameters, seed, time limit, status (`OPTIMAL`, `FEASIBLE`, `INFEASIBLE`, `UNKNOWN`), objective value, and diagnostics in `SchedulingRun`. A feasible plan is revalidated against current data in the commit transaction; if the snapshot is stale, the run is rejected or re-planned and no partial plan is committed. Infeasibility or an unknown result produces per-thesis diagnostics and a clerk task; no hard constraint is relaxed silently, and manual intervention is audited and revalidated. The run is idempotent.

</div>

### 9.8 Committee replacement

Committee replacement is an exception procedure for incidences, not a batch re-run.

- A teacher may file a **committee issue** (incompatibility) against an appointment. The vice-dean or a designated chair handles the human process; the application records the issue, its reason, and the resulting replacement.
- A replacement request has a mandatory reason, the old committee, the affected appointment, and the requested new member or full committee. It requires privileged approval.
- The replacement uses an **online solver** for that single thesis. All hard committee constraints, current teacher data, room/slot availability, supervisor conflicts, and service limits are revalidated.
- The old committee and appointment are preserved as history; the new committee supersedes them. Once the replacement is solid, all involved actors are notified.
- Teacher incompatibility counts and replacement history feed the teacher service statistics described in §12.3.

## 10. Integrations

### 10.1 Registrar bridge

The registrar bridge is a **durable, bidirectional, human-operated bus**. It has the same shape as a future API integration, but the transport is a clerk console.

```mermaid
flowchart LR
    App[Application transaction] --> Task[(registrar_task)]
    App --> Outbox[(outbox_event)]
    Outbox --> Dispatcher[Worker dispatcher]
    Dispatcher -.->|future materialization| Task
    Task --> Console[Clerk console]
    Console -->|manual operation| Registrar[Registrar applications]
    Registrar -->|results and events| Console
    Console --> Inbox[(registrar_event)]
    Inbox --> Apply[Inbound event handler]
    Apply --> App
```

Design principles:

- **No direct connection now.** The application never calls registrar systems, and clerks never edit the application database directly.
- **Outbound work is a task.** <mark class="revision">In the implemented Phase 1 inscription flow, the durable `RegistrarTask` is created directly inside the agreement transaction; the task row itself is the durable bus record and the clerk transport is manual. Email intents still use the outbox. A future dispatcher can materialize tasks from an outbox event without changing the task/event contracts.</mark>
- **Inbound facts are events.** A clerk records what the registrar communicated; the event is stored, deduplicated, validated, and applied.
- **Stable contracts.** Payloads use schema versions, internal IDs, and clearly marked external references. The future API adapter consumes the same task/event types.
- **Idempotency.** Tasks and events have dedupe keys and external references; applying the same event twice has no additional effect.
- **Reconciliation.** Items that cannot be applied automatically become reconciliation tasks with a visible reason.
- **Audit.** Every task completion and every inbound event records the clerk, time, external reference, and notes.

| Direction | Task/event type | Payload highlights |
|---|---|---|
| Outbound | <mark class="revision">Thesis inscription (`THESIS_INSCRIPTION`)</mark> | <mark class="revision">Student registrar ID/name, degree codes, thesis title, approver, modality, credits, confidentiality status, selected academic year, external reference, dedupe key.</mark> |
| Outbound | Export eligibility list | Term, degree, eligible students, criteria evaluated. |
| Outbound | Export grade transfer | Student, thesis, final grade, call, result reference. |
| Inbound | <mark class="revision">Thesis inscription confirmed/rejected (`THESIS_INSCRIPTION_CONFIRMED`/`THESIS_INSCRIPTION_REJECTED`)</mark> | <mark class="revision">Task, thesis, academic year, external reference, structured rejection reason, notes, clerk, dedupe key.</mark> |
| Inbound | Enrolment confirmed | Student, thesis, term, call, registrar reference. |
| Inbound | Eligibility status | Student, term, eligible/not eligible, reason. |
| Inbound | Student/teacher onboarding | Name and surname, corporate `UserId`, ID-card number, registrar user ID for students, degree, corporate email. |
| Inbound | Academic record update | Student, degree, relevant record snapshot. |

Bulk tasks use a task header plus per-student items, so a 320-student eligibility list is not 320 separate console entries. The clerk can complete items individually or in batch, and partial failures remain visible. A task moves `PENDING -> CLAIMED -> COMPLETED / FAILED / CANCELLED`; an inbound event moves `RECEIVED -> APPLIED / REJECTED / RECONCILIATION`. <mark class="revision">Phase 1 uses the same status contract for a single thesis task: completion records the academic year, external reference, outcome, event, and audit in one transaction; rejection requires a structured reason and notes; correction is restricted to `CLERK_ADMIN`.</mark>

Student and teacher onboarding is also an inbound batch: the registrar data supplies name and surname, corporate `UserId`, ID-card number (optional), unique registrar user ID for students, degree, and corporate email. A `Person` record is created or matched by email; the student/teacher profile and, later, the account link to the same person. A student is added when clerks consider them eligible to begin the thesis procedure. There is no self-registration and no user-created account; the person activates access by proving control of the corporate email. Teachers follow the same pattern. Staff accounts are created and managed through the administration interface.

**Bulk CSV contract.** Clerks prefer a suitable CSV file for bulk interaction, so CSV is the supported bulk transport for eligibility, enrolment, people onboarding, and grade-transfer batches, not an afterthought:

- UTF-8, comma-separated, one header row, and a versioned column set. A template is downloadable from the clerk console.
- Every row carries the internal reference and the registrar’s external reference; the latter is the idempotency key for inbound events.
- Uploads are validated in a dry run before apply. Validation checks required columns, degree/term membership, duplicates, unknown IDs, and value ranges.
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

- <mark class="revision">Topic state changes that affect another person: <mark class="revision">publishing notifies the co-advisor or external advisor with the advisor or tutor name, title, and degrees offered; assignment alone sends nothing</mark>, returns after inactivity or a degree disable, and request cancellation. Publishing a topic does not email the owner; returning a topic from the owner's own action does not email the actor.</mark>
- <mark class="revision">Topic request received, accepted, rejected, withdrawn, or cancelled after degree disablement. <mark class="revision">When one student is assigned the topic, other requesters are told that the topic went to another student and that their request is closed so they can apply elsewhere. If the assignment later fails and the topic is published again, those students are told that the topic is available and that they can request it again.</mark></mark>
- <mark class="revision">Student agreement completion and the registrar's confirmation.</mark>
- <mark class="revision">Student rejection of a draft thesis, which deletes the draft, marks the accepted request rejected, publishes the topic again, and notifies the owner.</mark>
- <mark class="revision">Registrar rejection, which notifies the student and every supervisor with the structured reason and clerk details, removes the thesis from the active workflow, publishes the topic again, and keeps all requests with the accepted request returned to pending.</mark>
- <mark class="revision">External advisor publication notice for a modality B topic.</mark>
- Eligible to enrol and enrolment confirmed.
- Committee appointed, replaced, defence scheduled, rescheduled, or cancelled.
- Manuscript received, changes requested, and approved for defence.
- Reminder to the approver (advisor or tutor) when a manuscript has waited too long before the deadline.
- Reminder to the student about approaching submission deadlines.
- Reminder to committee members about pending evaluations and consecutive-service limits.
- Result consolidated, honors proposed, and honors awarded.
- Vice-dean review required for an incidence minute, confidentiality request, or committee replacement.
- Confidentiality approved, rejected, or expired.

Time-based reminders are generated by the worker from the term calendar and the current state of attempts. They are idempotent by construction: the same reminder for the same entity and deadline is never sent twice.

<mark class="revision">Workflow notifications are actor-silent: they are sent only to a person whose state changed or who has a pending action, never to the person who performed the action. The same action must not generate multiple emails to one recipient; <mark class="revision">the request-acceptance notice includes the pending student acceptance, and other requesters receive one assigned-to-another-student message instead of a separate cancellation email</mark>. <mark class="revision">Co-advisor and external-advisor notices are sent only when the topic is published, not when the relation is created or edited.</mark> Recipient suppression is by canonical person, not email or role, and role queues exclude the actor. Security/account messages are the exception and always reach the account owner. The full event matrix is in the [notification policy](guides/notification-policy.md).</mark>

Registered users cannot choose which notifications they receive; the policy sends every applicable notification. External advisors may receive a policy-configured subset when an email address is recorded, but never receive an account or access to the application. Notification templates are localized in Catalan and English and follow the recipient's language preference.

Email is delivered through the university's Google Education mail service, so the adapter is deliberately narrow. It uses a dedicated sender identity, TLS, and credentials from the secret store. The worker monitors standard Google quotas, authentication failures, and bounces; if a quota or deliverability problem appears, sending remains queued and a fallback university email API can replace the adapter without changing notification logic. The estimated 3,200–6,400 messages per year are small in aggregate, but deadline reminders can burst.

### 10.3 Future adapters

The following are deliberately behind ports so they can be added without domain changes:

| Port | Current implementation | Future implementation |
|---|---|---|
| Registrar gateway | Clerk console task/event bus with CSV bulk exchange | Direct API or file exchange adapter. |
| Plagiarism/format check | Manual result upload | External service call with evidence. |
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
| Topics | <mark class="revision">`GET /topics`, `GET /topics/form-options`, `POST /topics`, `PATCH /topics/{id}`, `POST /topics/{id}/open`, `POST /topics/{id}/re-enable`, `POST /topics/{id}/disable`, `POST /topics/{id}/confidentiality-requests`</mark> |
| Topic requests | <mark class="revision">`GET /topic-requests`, `POST /topics/{id}/requests`, `POST /topic-requests/{id}/withdraw`, `POST /topic-requests/{id}/accept`, `POST /topic-requests/{id}/reject`</mark> |
| Theses | <mark class="revision">`GET /theses/{id}`, `POST /theses/{id}/agreement/accept`, `POST /theses/{id}/agreement/withdraw`, `POST /theses/{id}/reject`</mark> |
| Confidentiality | <mark class="revision">`GET /confidentiality-requests`, `POST /confidentiality-requests/{id}/decide`</mark> |
| Attempts and enrolment | `POST /attempts/{id}/enrolment-confirmations`, `GET /attempts/{id}` |
| Committee | `POST /terms/{id}/committee-runs`, `GET /committee-runs/{id}`, `POST /committees/{id}/issues`, `POST /committees/{id}/replacement-requests`, `POST /replacement-requests/{id}/approve` |
| Scheduling | `POST /defence-calls/{id}/scheduling-runs`, `GET /scheduling-runs/{id}`, `POST /defence-appointments/{id}/confirm` |
| Submission | `POST /attempts/{id}/submissions`, `POST /submissions/{id}/approver-review`, `POST /submissions/{id}/approve` |
| Defence | `POST /defence-appointments/{id}/act`, `POST /defence-acts/{id}/evaluations`, `POST /defence-acts/{id}/incidence-minutes` |
| Schemes and rubrics | `GET /evaluation-schemes`, `GET /evaluation-schemes/{id}`, `POST /admin/evaluation-schemes` |
| Results and honors | `POST /results/{id}/confirm`, `POST /honors/proposals`, `POST /honors/decisions` |
| Registrar console | <mark class="revision">`GET /registrar/tasks`, `GET /registrar/tasks/{id}`, `POST /registrar/tasks/{id}/complete`. CSV export/imports remain later work.</mark> |
| <mark class="revision">TFE overview</mark> | <mark class="revision">`GET /tfe-overview/topics` and `GET /tfe-overview/theses?scope=ALL` for vice-deans, degree coordinators with exact degree scopes, and staff. Topics lists only requestable open topics without a current thesis; theses lists current theses excluding cancelled records. Read-only.</mark> |
| <mark class="revision">Student thesis</mark> | <mark class="revision">`GET /my-thesis` returns the signed-in student's current thesis, including a rejected tombstone, or `null` when none exists.</mark> |
| Public information | `GET /public/theses`, `GET /public/theses/{id}`, `GET /public/kpis` |
| Teacher statistics | `GET /teacher/service-stats`, `GET /teacher/committee-issues` |
| Administration | <mark class="revision">`GET /admin/settings`, `GET /admin/settings/topic-inactivity`, `PUT /admin/settings/topic-inactivity`, `POST /admin/corrections`, `GET /admin/audit`, `POST /admin/users`, `POST /admin/retention-runs`, `GET /admin/retention-exports`</mark> |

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
  - <mark class="revision">student: dashboard, <mark class="revision">published</mark> topics for the enrolled degree, my requests, my thesis agreement/status; later submission and result;</mark>
  - <mark class="revision">teacher: my topics, topic creation/editing, request inbox, agreement review, advisees/tutees, committees, evaluations, service statistics;</mark>
  - <mark class="revision">clerk (CLERK_ADMIN/CLERK_PLAIN): registrar task inbox and outcome recording, people onboarding, operational settings read; later eligibility/enrolment, committees, scheduling, reconciliation;</mark>
  - <mark class="revision">coordinator: degree-scoped TFE overview and later honors decisions; no Phase 1 honors screen;</mark>
  - <mark class="revision">vice-dean: confidentiality review; later incidence review, committee replacement, corrections, KPIs, audit;</mark>
  - <mark class="revision">superuser: bootstrap, user management, topic-inactivity policy, retention, audit;</mark>
  - public: thesis directory and aggregated KPI page.
- **Patterns:** generated client, query keys per aggregate, mutation invalidation, explicit handling of `409` conflicts, upload progress with mandatory-PDF/optional-auxiliary validation, deadline countdowns from server time, accessible forms with server-side validation as the source of truth.
- **Authorization:** route guards improve usability, but every server endpoint re-checks permissions. Hiding a button is not a security control.
- **Internationalization:** all user-facing strings in translation files, with Catalan and English available; Catalan is the default and English is the fallback. Code, identifiers, and internal documentation remain English. Dates and deadlines render in the school timezone with the UTC instant clearly available for audit. Email templates are localized too.
- **Accessibility:** WCAG 2.1 AA target; keyboard navigation and screen-reader labels for forms, tables, and rubrics.
- **Testing:** Vitest + Testing Library for components and forms; Playwright for critical end-to-end flows.

### 11.3 Authentication and authorization

- **Local accounts are the first implementation**, placed behind an `IdentityProvider` port. Passwords are stored with Argon2id and a per-user salt; password policy, breached-password checks, and rate limiting are enforced server-side.
- <mark class="revision">Every account has two identifiers: the internal UUID used by foreign keys, and the external corporate `UserId` used to sign in and shared with other corporate services. `UserId` is unique, normalized for lookup, and immutable in normal operation. Email is a separate unique corporate contact address; changing it does not change the login identifier.</mark>
- <mark class="revision">A shared `Person` record stores first name, surname, corporate email, and an optional informative ID-card number. `auth_user` stores the login identity and credentials and links one-to-one to that person. The ID-card value is an unvalidated string: several legal document types exist, so it is not an authentication factor, is not unique, and may be omitted. `display_name` remains a derived compatibility field for existing screens and audit projections.</mark>
- <mark class="revision">Students and teachers are provisioned from registrar data as a `Person` plus the appropriate student/teacher profile, with name, surname, corporate email, optional ID-card number, degree, and, for students, a unique registrar user ID. Account activation links their corporate email and login ID to the existing person. Accountless profiles remain valid until activation; no duplicate person is created.</mark>
- Staff accounts are created and managed through the application's administration interface. Each staff account also has a `Person` record. The first deployment starts with a single **superuser** who bootstraps the system; subsequent superusers, clerk accounts, and role assignments are audited. At least one active superuser must always remain; deactivating the last one is rejected. Until a second privileged account exists, four-eyes corrections remain unavailable rather than being silently downgraded.
- <mark class="revision">Teacher contextual roles—advisor, co-advisor, tutor, committee president, and committee vocal—are relationships on the thesis, supervisor, and committee records, not entries in the authentication role catalogue. Adding them to `Role` would confuse account authorization with per-thesis responsibility.</mark>
- Sessions are server-side in SQLite and can be revoked. The browser receives an HttpOnly, Secure, SameSite session cookie; CSRF protection is required for cookie-authenticated mutations.
- Authentication endpoints are rate-limited and temporarily locked after repeated failures. <mark class="revision">TOTP is mandatory for superusers and clerk administrators. Staff and Teacher accounts use a superuser-controlled per-account requirement; student-only accounts are entirely outside MFA. If profile changes remove the last eligible Staff or Teacher role, MFA state is cleared.</mark>
- <mark class="revision">Administration is person-centric. Every non-external person receives an enabled account with no password; the account owns the corporate login ID, roles, MFA state, and disabled/access-expiry metadata. External persons remain accountless. The `/admin/people` directory joins the canonical person, teacher/student/external relationship, account state, and responsibilities; it never requires administrators to manually link an account to a profile.</mark>
- <mark class="revision">First login and forgotten passwords use the same self-service flow: a generic request sends a one-time set/reset link to the corporate email. There is no invitation object. A superuser may set a temporary password as an audited delivery fallback. Disabling an account revokes sessions; re-enabling it clears the password and starts a fresh first-login flow. Student accounts carry an access-expiry date for the TFE closure rule.</mark>
- A future corporate OIDC integration is an adapter, not a redesign. It links an existing person to an external subject after verified-email or administrator confirmation, and maps directory groups to the same role assignments.
- External persons are accountless `Person` rows with an external-person profile. If an email is recorded, they may receive configured notifications only.

The role model is deliberately small:

| Role | Applies to | Main capabilities |
|---|---|---|
| `SUPERUSER` | System account | Full application powers through audited commands; bootstrap, user management, settings, retention, audit. Still bound by domain invariants. |
| `CLERK_ADMIN` | Clerk | <mark class="revision">Registrar console and corrections, people onboarding, user management, operational-settings read; later bulk import/export.</mark> |
| `CLERK_PLAIN` | Clerk | <mark class="revision">Registrar task console and data entry; no user administration, corrections, or settings write.</mark> |
| `VICEDEAN` | Teacher, school-wide assignment | Incidence review, confidentiality approval, committee replacement, corrections, oversight across the school. |
| `TEACHER` | Teacher | <mark class="revision">Own topics and co-advised read-only topics, request decisions, <mark class="revision">automatic agreement signing when accepting a request</mark>, advisees/tutees, committee work, evaluations, service statistics.</mark> |
| `DEGREE_COORDINATOR` | Teacher, degree-scoped assignment | Honors decisions and degree-level oversight for the assigned degree(s). |
| `STUDENT` | Student | <mark class="revision"><mark class="revision">Published</mark> topics for the enrolled degree, one active request, <mark class="revision">the remaining thesis agreement acceptance</mark>, status, later submission, result, and public information.</mark> |
| External | External person | No login; optional configured email notifications only. |

- Authorization uses an `ActorContext` with these roles, degree-scoped coordinator assignments, and relationship checks. `DEGREE_COORDINATOR` grants carry one or more degree scopes; `SUPERUSER`, clerk roles, `VICEDEAN`, `TEACHER`, and `STUDENT` are global. A coordinator role without at least one degree scope is invalid.
- <mark class="revision">Role management replaces the previous `roles: [Role]` shape with grants of `{role, degree_ids}`. The server validates that every degree exists and is active, that global roles carry no scopes, and that scoped roles carry at least one. The account projection includes the scope map so the SPA can show the correct degree context and hide unsupported actions.</mark>
- Contextual relationships—approver (advisor or tutor), co-advisor, committee member, thesis owner—are derived from domain data, never from client claims.
- Policy functions such as `can_view_manuscript(actor, thesis)`, `can_approve_confidentiality(actor, request)`, and `can_submit_evaluation(actor, act)` are unit-tested. Endpoints call them explicitly.
- <mark class="revision">Phase 1 permissions are `TOPIC_READ`, `TOPIC_WRITE`, `TOPIC_DECIDE`, `TOPIC_REQUEST`, `THESIS_READ`, `THESIS_ACCEPT`, `CONFIDENTIALITY_REQUEST`, `CONFIDENTIALITY_DECIDE`, `REGISTRAR_TASK_READ`, `REGISTRAR_TASK_COMPLETE`, and `REGISTRAR_EVENT_APPLY`. Object-level checks still decide which topics, requests, theses, tasks, and co-advisor relationships each actor can see. `CLERK_PLAIN` cannot read or write operational settings under the Phase 1 amendment; `CLERK_ADMIN` reads and only `SUPERUSER` writes.</mark>

<div class="revision">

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

<div class="revision">

#### 11.3.2 Four-profile amendment

The current identity model has four explicit profiles: **Staff, Teacher, Student, and External**. A Person has at least one profile and at most one of each type. Staff, Teacher, and Student profiles share exactly one account; External is exclusive and accountless. Internal profiles have an `ACTIVE`/`DISABLED` lifecycle and are never physically deleted. External profiles are always `ACTIVE` and cannot be disabled.

- `CLERK_PLAIN`, `TEACHER`, and `STUDENT` are computed baseline roles from active profiles, not stored assignments.
- The database stores only optional profile-scoped roles: `SUPERUSER` and `CLERK_ADMIN` on Staff, `VICEDEAN` and `DEGREE_COORDINATOR` on Teacher.
- <mark class="revision">Disabling a profile permanently deletes its optional role assignments and degree scopes. Re-enabling the profile restores only its computed baseline role; optional responsibilities must be assigned again.</mark> The last enabled internal profile cannot be disabled; the account is disabled instead.
- The account state is `PENDING_FIRST_LOGIN`, `ACTIVE`, or `DISABLED`. Re-enabling an account can preserve its password or start a new first-login flow; it never re-enables disabled profiles.
- The directory groups one row per Person, shows all profile badges and statuses, and exposes only optional roles as editable responsibilities. The workspace switcher represents all active internal profiles.
- <mark class="revision">Migration `0011_user_profiles` adds the Staff table, profile status and optional role typing, the account-state rename, and the backfill from the earlier role-based model. Migration `0012_external_profile_active` keeps External profiles permanently active. Migration `0013_mfa_account_requirement` moves MFA from the global clerk cohort to a per-account requirement, keeps superusers, clerk administrators, and existing enrolments protected, and removes the obsolete `auth_mfa_policy` table. Migration `0014_discard_disabled_profile_roles` removes optional role assignments and scopes attached to disabled profiles and clears MFA for accounts left without an active Staff or Teacher profile.</mark>

</div>

</div>

## 12. Data and storage

### 12.1 Database conventions

- **Engine:** SQLAlchemy 2.x with synchronous sessions; FastAPI endpoints that touch the database run as synchronous `def` handlers in the threadpool. This keeps SQLite use simple and avoids blocking the event loop.
- **Migrations:** Alembic, forward-only in production, with tested upgrade and downgrade paths where safely possible. <mark class="revision">The Phase 1 schema head is `0020_topic_request_closed_reason`, following `0015_degree_double_degree`, `0016_topics`, `0017_requests_theses`, `0018_agreement_acceptance`, and `0019_registrar_inscription`.</mark>
- **IDs:** application-generated UUIDv7 stored as text; human-facing references are separate display codes.
- **Time:** UTC instants in the database; the term calendar carries the school timezone for display and deadline definition.
- <mark class="revision">**Scores and grades:** exact arithmetic with integer hundredths (basis points) or scaled integers, never floating point; numeric scores are two-decimal values in 0.00–10.00, the pass mark is 5.00, and NP is a separate non-numeric sentinel. Final notes are quantized to two decimals using the snapshotted rounding rule.</mark>
- **Enumerations:** text values with `CHECK` constraints; avoid database-specific enum types for portability.
- <mark class="revision">**Database portability:** keep SQL portable across SQLite and PostgreSQL; isolate SQLite pragmas and any backend-specific SQL in the database adapter; avoid `rowid`, `INSERT OR REPLACE`, and backend-specific date/UUID functions in domain or repository code.</mark>
- **JSON:** used for payloads, audit before/after snapshots, and policy parameters; queryable fields stay in columns.
- **Table ownership:** one module owns each table. Table prefixes make ownership visible (`acad_`, `thesis_`, `comm_`, `subm_`, `reg_`).
- **Soft deletion:** academic records are voided or superseded, not deleted. Drafts may be hard-deleted with audit. The only hard-delete path for academic records is the approved retention expunge in §12.4.
- **Public projections:** public and teacher-statistics tables are read models with explicit field allow-lists. They are rebuilt from domain events and never joined directly to private tables in a public request.
- **Retention metadata:** each academic year records its retention window, export status, and expunge state. No physical delete runs without those records.

### 12.2 Files

File submission is critical: a student must not lose a manuscript because a process died between the database and the disk.

- Uploads are streamed to a temporary file, hashed with SHA-256, and validated (size, MIME type, extension, optional virus scan). A submission version has exactly one mandatory PDF manuscript and at most one optional auxiliary file, typically ZIP-like; any other payload is rejected.
- The aggregate budgets are about 40 GB for manuscripts and 60 GB for auxiliary files. Per-file limits are configurable inside those budgets, and the storage service warns before either budget is exhausted.
- The commit path is ordered: write the file, `fsync` it, atomically rename it to its content-addressed key, then commit metadata. A success response is returned only after both the file and the database record are durable.
- If the database commit fails, the orphan file is garbage-collected. If the file write fails, no active version is created and the student can retry safely. Retrying the same upload with the same checksum is idempotent.
- `FileObject` stores checksum, size, content type, uploader, and timestamps. Integrity checks re-hash stored objects, and downloads can verify the expected checksum.
- Previous submission versions remain available for audit and dispute resolution; only one version is active. Storage planning must include these versions, public copies, confidentiality evidence, and archive extracts, not only the current manuscripts.
- Downloads always go through an authorization check; manuscript downloads by committee members and the private notice are recorded in the access log. Confidentiality evidence is restricted to the vice-dean and authorized clerks.
- Public manuscript and auxiliary downloads are allowed only for finished, published theses without an active confidentiality window. The public projection exposes only the allow-listed metadata and never a private file key.
- The storage port allows a local volume now and object storage later without changing domain code.
- Backups include the upload volume, not just <mark class="revision">the database</mark>. Restore drills verify both database rows and file checksums. Plan local capacity with headroom for about 100 GB of current files plus versions, public copies, and backups.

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

- <mark class="revision">SQLite: continuous WAL shipping or scheduled `VACUUM INTO` snapshots, plus file storage snapshots. PostgreSQL: continuous archiving/PITR, plus file storage snapshots.</mark>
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
| Confidentiality request and evidence | <mark class="revision">own request status before opening</mark> | <mark class="revision">status only</mark> | <mark class="revision">status only</mark> | <mark class="revision">status only</mark> | <mark class="revision">operational</mark> | <mark class="revision">review before topic opening; no evidence attachments in Phase 1</mark> | <mark class="revision">status only</mark> |
| Result and honors | own after consolidation | advisees/tutees | assigned | degree | status and transfer | read | — |
| Public thesis directory | all public fields | all public fields | all public fields | all public fields | all public fields | all public fields | all public fields |
| Teacher service statistics | — | own | own | own if teacher | — | own if teacher | — |
| Registrar console | <mark class="revision">own thesis status</mark> | <mark class="revision">own thesis status</mark> | — | — | <mark class="revision">operate normal tasks; admin corrections</mark> | <mark class="revision">read</mark> | — |
| Corrections | — | — | — | honors decisions | limited operational | privileged | — |
| Public KPIs | aggregate | aggregate | aggregate | aggregate | aggregate | aggregate | aggregate |

“Assigned” means access follows the domain relationship, not a static role. Access is revoked when the relationship ends, except where audit or retention obligations apply. Committee access is phase-aware: draft evaluations are private to their author; after approval the committee sees the dossier, and once the act is closed the submitted committee evaluations and the advisor evaluation become visible to that defence's committee. The student sees the result, honors proposal, and final honors award only after consolidation. The public column is always served from the public projection, never from these private columns; superusers have full application access through audited commands and still obey the same domain rules.

### 13.2 Controls

- TLS everywhere; HSTS, content security policy, and standard security headers at the reverse proxy.
- CORS restricted to the SPA origin; no wildcard origins.
- Session cookies: HttpOnly, Secure, SameSite; server-side revocation; CSRF tokens for mutations.
- Passwords: Argon2id, per-user salt, policy checks, rate-limited login, temporary lockout, single-use activation and reset tokens; <mark class="revision">TOTP MFA is mandatory for superusers and clerk administrators, controlled per account for Staff and Teacher profiles, and absent for student-only accounts.</mark>
- Rate limiting on authentication, uploads, public directory, and public KPI endpoints.
- Input validation at the edge and in the domain; ORM parameters only, no dynamic SQL.
- File validation, checksum verification, durable write ordering, mandatory-PDF enforcement, and optional antivirus scanning; no executable content served inline. Public downloads are served only through the public projection and a final confidentiality check.
- Confidentiality evidence is stored as restricted files, visible only to the vice-dean and authorized clerks, and excluded from public and teacher projections.
- Manual committee or scheduling overrides require a reason, revalidation, and an audit entry.
- Retention exports are encrypted at rest, access-controlled, checksummed, and verified before any expunge. Public projections are rebuilt from allow-listed fields, never from ad-hoc serializers.
- Secrets from environment or a secret manager; never in the repository.
- Logs avoid personal data and manuscript content; identifiers are pseudonymous where possible.
- Audit log is append-only in application terms, backed up, and available to privileged roles.
- Sensitive reads (manuscript, private notice, evaluation, audit) are logged.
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

- <mark class="revision">Docker Compose containers on a single host: reverse proxy, API, worker, and optional backup sidecar. systemd only supervises the Docker service; it does not run the application processes directly.</mark>
- <mark class="revision">The delivery unit is a set of versioned container images. The host needs Docker Engine and the Compose plugin, not Python, Node, Caddy, Nginx, Mailpit, or a native application runtime.</mark>
- <mark class="revision">Persistent volume for SQLite and uploads on local SSD; if PostgreSQL is adopted, its storage and PITR are managed separately.</mark>
- Migrations run as a one-off step before the new version starts; the app fails fast on schema mismatch.
- Deployments avoid deadline windows and defence periods; zero-downtime deployment is not a requirement at this scale.
- Configuration is environment-based; development, staging, and production use the same images.

### 14.2 Observability

- Structured JSON logs with request ID, actor reference, route, status, latency, and error code.
- Metrics: HTTP latency/error rate, database busy/lock events, outbox backlog, email failures and Google quota usage, registrar task age, committee run duration, <mark class="revision">scheduling solve duration/status/objective and infeasibility</mark>, overdue reminders, upload failures, storage usage against the 40/60 GB budgets, file-integrity check results, confidentiality-expiry backlog, retention-export status, and public-projection freshness.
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
| Solver tests | <mark class="revision">CP-SAT model fixtures for hard-constraint regressions, deterministic seeds, time-limit and infeasible/unknown outcomes, objective values, and stale-snapshot revalidation.</mark> | <mark class="revision">pytest, OR-Tools fixtures.</mark> |
| Application tests | Use cases with in-memory or temporary SQLite, <mark class="revision">a PostgreSQL portability smoke profile</mark>, transaction rollback, outbox assertions, retention export/expunge gating. | pytest, factories. |
| API tests | Authentication, authorization matrix, public projection allow-lists, error contracts, idempotency, concurrency conflicts. | FastAPI TestClient, pytest. |
| Frontend tests | Forms, role-based rendering, error handling, upload flows, Catalan/English strings. | Vitest, Testing Library. |
| End-to-end tests | Critical journeys: topic to inscription (including confidentiality), enrolment to committee and scheduling, submission to approval, defence to result, public release, teacher statistics, registrar task round-trip. | Playwright, Mailpit. |
| Architecture tests | Module boundaries and forbidden imports. | import-linter. |
| Contract tests | Generated client matches OpenAPI; breaking changes detected. | OpenAPI diff in CI. |
| Operational tests | Migration from empty and previous schema, backup restore, worker retry. | CI jobs and scheduled drills. |
| Load tests | 224 peak-term committee assignments and scheduling runs, deadline upload bursts, public directory caching, and the stated KPI query rate. | k6 or Locust. |

### 15.2 Non-negotiable test cases

- One active topic request per student under concurrent submissions (unique index).
- A topic cannot be opened without at least one degree, and cannot offer a degree its owner does not teach.
- A topic is auto-disabled after the configured number of terms without interest, is never deleted, and can be re-enabled only when no active agreement or thesis uses it.
- A thesis inscribed after a term's end-of-inscription-period cannot enrol in that term, while inscription in a later term is allowed.
- A submission approved after a call's end-of-submission-period cannot be appointed for that call.
- A confidential topic cannot become an inscribed thesis without vice-dean approval and evidence, and an expired confidentiality window releases the thesis to the public path.
- Committee rules for degree and master theses, including the exact set-based area checks and the second-vocal difference.
- Infeasible committee run produces diagnostics, not a silent waiver.
- A committee replacement uses the online solver, preserves the old committee, revalidates all hard constraints, and notifies after it is solid.
- Scheduling never double-books a room, slot, committee member, or thesis supervisor; appointments fit the call and respect the consecutive-service limit.
- <mark class="revision">An OR-Tools scheduling run never commits a partial plan; infeasible or unknown outcomes produce diagnostics and an explicit clerk task; a stale snapshot is revalidated before commit; any manual override is reasoned and audited.</mark>
- Additional call reuses the committee, cancels the ordinary appointment, and schedules within its own call.
- Modality B uses the tutor as approver while the external advisor remains annotation-only and cannot authenticate.
- Approver approval is impossible without plagiarism check, format check, and the advisor rubric.
- The advisor evaluation is invisible to the committee before the act closes; the private notice is visible after approval.
- Private notice is invisible to the student and to non-committee teachers.
- Committee members cannot see another member’s draft evaluation, but can see submitted evaluations after the act closes.
- A simulated crash during upload leaves no partial active version, and retrying the same checksum is idempotent.
- A submission version rejects a missing manuscript PDF and accepts at most one optional auxiliary file inside the storage budgets.
- Two-member defence adjusts weights and records the substitution.
- <mark class="revision">A student who does not attend receives `NP`, meaning not evaluated; it is a fail and cannot receive honors.</mark>
- <mark class="revision">`NP` is accepted only as a final result marker; rubric dimensions must be scored numerically before a result can be computed.</mark>
- <mark class="revision">Numeric rubric scores are two-decimal values in 0.00–10.00, rubric weights sum to 100%, the pass mark is 5.00, the committee note is the mean of members, and the final note uses the snapshotted advisor/committee weights and rounding rule.</mark>
- <mark class="revision">Honors are allowed only at or above the configured threshold, not merely above it.</mark>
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
| 0. Foundations | A deployable skeleton. | Local auth with superuser and role assignments, academic years/terms/degrees/areas/defence calls, people, audit, outbox, worker, Google email adapter, Catalan/English UI, CI, <mark class="revision">container images and Compose delivery</mark>, backups. |
| 1. Topics and theses | Students can find a topic and create a thesis. | Durable multi-degree topics, requests, agreements, confidentiality gate, inscription, notifications. |
| 2. Enrolment, committees, and scheduling | Attempts and defence appointments exist. | Eligibility and deadlines, registrar task/event console, CSV onboarding/import, attempts, committee engine, online replacement, rooms/slots, scheduling runs. |
| 3. Submission | Manuscripts flow to committees. | Mandatory PDF plus optional auxiliary file, durable uploads, versions, checks, approver review, access grants, reminders. |
| 4. Defence and results | The procedure completes. | Acts, attendance, advisor/committee rubrics, evaluation schemes, NP, incidences, grade calculator, registrar grade transfer. |
| 5. Public information, honors, and retention | Term is closed, measured, and archivable. | Honors decisions, public thesis directory, teacher service statistics, KPIs, confidentiality expiry, retention exports, corrections console. |
| 6. Evolution | Integrations and scale. | Corporate OIDC, direct registrar adapter, automated checks, object storage, <mark class="revision">PostgreSQL replacement path</mark>. |

<p><mark class="revision">Phase 0 is planned in detail in <a href="./phase-0-plan.md">phase-0-plan.md</a>.</mark></p>

## 17. Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| SQLite write contention during deadline peaks | Slow or failed writes. | WAL, single writer discipline, short transactions, `busy_timeout`, uploads queued outside transactions, load tests, <mark class="revision">tested PostgreSQL replacement path</mark>. The 320-thesis annual ceiling keeps steady-state contention low. |
| Human-operated registrar bus loses work | Students appear unenrolled or grades are not transferred. | Durable tasks with item statuses, CSV validation and error reports, SLA dashboard, reminders, reconciliation, idempotent inbound events. |
| Committee rules change | Wrong appointments or constant code changes. | Versioned policy, explicit set-based rules, rule traces, tests per degree level. |
| No feasible committee | Defence cannot be scheduled. | Diagnostics, clerk task, explicit privileged waiver, solver upgrade path. |
| Email deliverability or Google quota | Actors miss deadlines. | University Google Education sender, TLS, SPF/DKIM/DMARC at the domain, bounce handling, rate-aware queue, visible delivery status, fallback adapter. |
| Local account compromise or weak lifecycle | Unauthorized access to sensitive records. | Argon2id, rate limiting, lockout, <mark class="revision">mandatory superuser and clerk-administrator MFA, per-account MFA requirement for staff and teachers, audited provisioning, revocation, future OIDC adapter</mark>. |
| Superuser misuse or accidental bypass | Unauthorized or inconsistent changes. | Typed audited commands, no generic table editor, invariant checks, four-eyes for sensitive corrections, MFA, alerting. |
| Single-host operations | Downtime or data loss. | Backups, restore drills, monitoring, documented runbooks, maintenance windows. |
| Manuscript loss or corruption | Student cannot be evaluated and may miss a deadline. | Durable write ordering, checksums, idempotent retries, versioning, file backups, integrity checks, restore drills. |
| Storage exhaustion | Uploads fail and public files become unavailable. | Monitor the 40/60 GB budgets and total volume, per-file limits, public-copy planning, capacity alerts, object-storage path. |
| Deadline and timezone bugs | Unfair rejections or late submissions. | Server clock, stored instants, per-term inscription and per-call submission deadlines, time-controlled tests. |
| Privacy leak of manuscripts, evaluations, or confidentiality evidence | Reputational and legal harm. | Relationship-based authorization, phase-aware evaluation visibility, public allow-lists, access log, least privilege, suppression. |
| Confidentiality expires early or late, or leaks | Harm to students or industrial partners. | Vice-dean approval, stored anchor/expiry, expiry job, restricted files, public filter, monitoring and audit. |
| Scheduling infeasibility or unfair appointments | Defences cannot be held or staff are overloaded. | <mark class="revision">Explicit constraints, diagnostics, OR-Tools CP-SAT with time limits and deterministic seeds, no partial commits, manual intervention, load tests.</mark> |
| Retention expunge deletes the only copy | Permanent loss of academic evidence. | Verified complete export, checksum/manifest, second approval, legal holds, restore drills, refusal on any mismatch. |
| Public directory exposes private data | Privacy breach. | Dedicated projection, field allow-list, confidentiality filter, no transactional access, API tests. |
| Scope creep into appeals and other modalities | Delays and unclear rules. | Explicit out-of-scope list, extension points, manual correction workflow. |
| Registrar data quality | Inconsistent records. | Validation on import, canonical mapping, reconciliation tasks, external references. |

## 18. Open questions

1. What exact CSV columns, mandatory fields, and apply semantics should the eligibility, enrolment, and people-onboarding exchanges use? The architecture proposes versioned, validated files; the registrar-side contract still needs confirmation.
2. What are the actual rubric dimension titles, descriptions, and weights for the undergraduate and master schemes, the global advisor/committee weights, the honors threshold, the two-member adjustment, and <mark class="revision">the final-note rounding rule</mark>? The architecture defines the calculation and versioning.
3. What are the exact retention years, which records must live longer than the default window (for example committee attendance), and how are legal holds represented?
4. What are the per-file maximum sizes inside the overall 40 GB/60 GB budgets, and what concurrent upload volume should be planned for near the deadline?
5. Should the confidentiality window start at approval, inscription, or publication/result consolidation? The proposal anchors it to publication by default and stores the anchor. Should public title/abstract metadata be redacted for approved confidential theses?
6. Which specific notifications should external advisors receive, if any, and should they include the defence appointment and result?
7. Should a topic marked confidential appear in the open-topic catalogue before vice-dean approval, and with which fields?
8. Is a finished thesis manuscript public immediately after consolidation, or only at term close? The architecture assumes immediate publication unless confidentiality applies.
9. Who approves assignments and removals of `VICEDEAN` and degree-scoped coordinator roles, beyond the superuser's technical ability to make the change?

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
| SchedulingRunCompleted, DefenceScheduled, DefenceRescheduled, DefenceCancelled | Notifications, calendars, public projection. |
| ManuscriptSubmitted, ChangesRequested, ApprovedForDefence | Notifications, access grants. |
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
- **Attempt:** one enrolment and defence cycle for a thesis in a term and defence call.
- **Defence call:** the ordinary or additional defence period within a term, with its own submission deadline, slots, and rooms.
- **Approver:** the teacher who approves the submission and provides the advisor-weighted evaluation: the advisor in modality A, the tutor in modality B.
- **Committee / tribunal:** the three teachers who evaluate a defence: one president and two vocals.
- **Act:** the actual defence event, including attendance, evaluations, and incidence minutes.
- <mark class="revision">**Evaluation scheme:** the versioned undergraduate or master definition of the advisor rubric, committee rubric, global weights, honors threshold, and rounding rule. The pass mark is always 5.00.</mark>
- <mark class="revision">**Rubric:** a weighted set of two-decimal 0.00–10.00 dimensions used by the advisor or by a committee member.</mark>
- <mark class="revision">**NP:** a special non-numeric score meaning *not evaluated*; non-attendance is the canonical case. It is always a fail and cannot receive honors.</mark>
- **Confidentiality window:** the time-bounded, vice-dean-approved restriction that delays public release of a thesis.
- **Public directory:** the cached, allow-listed projection of in-development and public finished theses, including confidentiality status but never private material.
- **Teacher service statistics:** the teacher-only projection of confirmed committee attendances, non-attendances, and filed incompatibilities.
- **Retention export:** a complete, checksummed, universally readable archive of an academic year that must be verified before the year is expunged.
- **Superuser:** the bootstrap system account with full application powers, still constrained by domain invariants and audit.
- <mark class="revision">**Person:** the canonical identity record for a student, teacher, external participant, or staff member. It stores name, surname, optional ID card, and mandatory unique email; an account and one or more Staff/Teacher/Student/External profiles link to it.</mark>
- <mark class="revision">**UserId:** the unique corporate login identifier stored on the account; it is distinct from the internal UUID and from the corporate email.</mark>
- <mark class="revision">**Registrar user ID:** the unique registrar-assigned student identifier; it is stored on the student account/profile and is not used by faculty or staff.</mark>
- <mark class="revision">**Scoped role:** a role assignment limited to one or more degrees, currently `DEGREE_COORDINATOR`. Clerk, teacher (`TEACHER`), vice-dean, student, and superuser roles are global.</mark>
- <mark class="revision">**Degree coordinator:** a degree-scoped teacher responsibility for honors decisions and degree-level oversight, not a separate account class. A vice-dean is school-wide.</mark>
- **Modality A:** thesis done at the university. **Modality B:** thesis done during an external internship, with an external advisor and a university tutor who acts as the approver and academic proxy.
- **Policy set:** a versioned collection of academic rules such as rubrics, weights, deadlines, confidentiality reasons, retention, and quotas.
- **Outbox:** database table holding side effects (emails, registrar tasks) written transactionally with state changes.
- **Clerk console:** the part of the application where clerks perform registrar tasks, exchange CSV files, onboard people, and reflect registrar events.

