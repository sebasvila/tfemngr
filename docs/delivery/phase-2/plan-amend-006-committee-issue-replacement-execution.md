# plan-amend-006 — Committee issue decisions and replacement execution

- **Phase:** 2
- **Type:** Plan amendment
- **Status:** Implemented — verified 2026-11-24
- **Opened:** 2026-11-23
- **Supersedes:** the replacement-approval clauses in
  [plan-amend-002](plan-amend-002-committee-issue-scope-and-cutoff.md) §2.1–2.2;
  the replacement-approval authority, approval step, and approval-based
  notification clauses in [plan.md](plan.md) §4 P2.5a and P2.5b; the
  replacement-approval clause in
  [planning-brief.md](planning-brief.md#d8-committee-replacement-policy-and-approval)
  D8; and any reading of [spec-003](spec-003-committee-engine.md) that treats
  P2.5 replacement handling as a separate approval stage.
- **Source:** Owner direction during the [bugs-007](bugs-007.md#observation-6--committee-review-lacks-issue-count-wording-and-actions)
  observation 6 design review
- **Related:** [bugs-007](bugs-007.md#observation-6--committee-review-lacks-issue-count-wording-and-actions)
  observation 6; [plan.md](plan.md) §4 P2.5a, P2.5b, and P2.7;
  [plan-amend-002](plan-amend-002-committee-issue-scope-and-cutoff.md);
  [planning-brief.md](planning-brief.md#d8-committee-replacement-policy-and-approval)
  D8; [spec-003](spec-003-committee-engine.md) §9 and §15
- **Implementation:** Migration `0034_committee_issue_decisions`; committee
  domain, models, schemas, service, permissions, API, notifications, CLI
  fixtures, and frontend issue/replacement surfaces — 2026-11-24
- **Verification:** `make lint`, `make typecheck`, `make test`,
  `make schema-check`, `make api-check`, `make frontend-build-only`, and
  `make visual` — 2026-11-24

## 1. Requirement delta

P2.5a and P2.5b treat a committee replacement as an approval request. A
reviewer with `COMMITTEE_REPLACE` — in Phase 2 the `VICEDEAN`, with
`SUPERUSER` as an override — approves it, and approval is also the execution
trigger. An issue stays `OPEN` until the linked replacement is approved. The
vice-dean issue screen therefore has no decision action, and pending
replacements are invisible to clerk administration.

The owner has accepted a different model:

- the vice-dean decides issues by accepting or dismissing them;
- accepting an issue authorises a single-member replacement and executes it
  immediately, with no second approval;
- an accepted but unexecuted replacement leaves the issue durably in
  `REPLACEMENT_PENDING`;
- clerk administrators own replacement execution, retry, and rejection;
- exceptional replacements without an issue are a clerk-administrator action
  managed face to face, with no approval step; and
- replacement status, fields, and audit language describe execution, not
  approval.

## 2. Decision

### 2.1 Authority and permissions

| Action | Owner |
|---|---|
| Read the issue roster and decide an `OPEN` issue | `VICEDEAN` |
| Accept an issue, creating and executing its linked replacement | `VICEDEAN` |
| Dismiss an `OPEN` issue directly | `VICEDEAN` |
| Read the replacement queue, retry, or reject a pending replacement | `CLERK_ADMIN` |
| Create and execute an exceptional replacement without an issue | `CLERK_ADMIN` |
| Technical access to every operation | `SUPERUSER` |
| File an issue about the teacher's own committee service | `TEACHER` with `COMMITTEE_ISSUE` |

- `COMMITTEE_REPLACE` is granted to `CLERK_ADMIN` and `SUPERUSER`; it is
  removed from `VICEDEAN`.
- A new issue-decision permission, `COMMITTEE_ISSUE_DECIDE`, is granted to
  `VICEDEAN` and `SUPERUSER`. It covers the issue roster and the accept and
  dismiss actions, not replacement management.
- `CLERK_PLAIN` holds neither replacement management nor issue decisions.
- `SUPERUSER` retains technical access because it holds every permission. It
  is not the operational owner of the replacement queue.
- The embedded issue context in a replacement read does not grant the clerk
  administrator the issue roster or issue-decision actions.
- The vice-dean sees `REPLACEMENT_PENDING` issues read-only. The clerk
  administrator sees the linked issue context in the replacement queue but
  cannot accept or dismiss the issue.

### 2.2 Issue lifecycle

`CommitteeIssueStatus` becomes:

| State | Meaning | Owner of the next action |
|---|---|---|
| `OPEN` | Filed and awaiting a vice-dean decision | `VICEDEAN` |
| `REPLACEMENT_PENDING` | Accepted; a linked replacement exists but has not completed | `CLERK_ADMIN` |
| `RESOLVED` | The linked replacement completed successfully | — |
| `DISMISSED` | Dismissed directly by the vice-dean, or closed after a clerk rejected the replacement | — |
| `WITHDRAWN` | Reserved terminal state; this amendment adds no teacher withdrawal path | — |

Transitions:

| From | To | Trigger |
|---|---|---|
| `OPEN` | `REPLACEMENT_PENDING` | Vice-dean accepts and the replacement record is created; execution does not complete |
| `OPEN` | `RESOLVED` | Vice-dean accepts; the replacement record is created and execution completes in the same request |
| `OPEN` | `DISMISSED` | Vice-dean dismisses directly |
| `REPLACEMENT_PENDING` | `RESOLVED` | Clerk administrator retries and execution completes |
| `REPLACEMENT_PENDING` | `DISMISSED` | Clerk administrator rejects the replacement |

`OPEN → RESOLVED` is the synchronous collapse of acceptance and completion;
the issue is still written as `REPLACEMENT_PENDING` before the replacement
completes in the same transaction.

- Acceptance always creates the replacement and attempts execution. When
  execution succeeds synchronously, the issue passes through
  `REPLACEMENT_PENDING` and is stored as `RESOLVED`; the intermediate state is
  not left behind and the response returns the final state.
- Acceptance fails and leaves the issue `OPEN` when the replacement record
  cannot be created: the committee is not active, the filing member row is
  missing or no longer belongs to the committee, a post-scheduling replacement
  has a scheduling run in progress, the active appointment belongs to another
  committee, or the issue version is stale. No partial acceptance is stored.
- Once the replacement record exists, execution failure is not an acceptance
  failure. The issue becomes `REPLACEMENT_PENDING`, the replacement stays
  `PENDING` with diagnostics, and the acceptance response reports the pending
  outcome rather than returning a failure that implies the issue is undecided.
- `REPLACEMENT_PENDING` is durable until a clerk administrator retries
  successfully or rejects. Diagnostics never auto-dismiss the issue and never
  return it to `OPEN`.
- No terminal state returns to `OPEN`. A dismissed or resolved issue cannot be
  reopened.
- The vice-dean's roster shows `OPEN` and `REPLACEMENT_PENDING`. Pending rows
  are read-only, show the linked replacement state, and are marked as managed
  by clerk administration.
- The vice-dean's rail counter counts `OPEN + REPLACEMENT_PENDING`. A single
  unresolved count is preferred over two separate counter requests.
- `REPLACEMENT_PENDING` does not transfer issue ownership to the clerk
  administrator. Clerks resolve execution; they do not decide the issue.

### 2.3 Issue-linked replacement execution

Accepting an `OPEN` issue:

1. records the vice-dean's decision actor and time; a decision reason is
   optional and applies to direct dismissal;
2. creates one issue-linked `CommitteeReplacement` for the issue's committee:
   - `scope=SINGLE_MEMBER`;
   - the replaced member is the issue's filing member, derived by the server;
   - the reason is the issue's reason, with no second reason prompt;
   - the requester is the accepting vice-dean;
3. infers the mode from the appointment state: `PRE_SCHEDULING` when no active
   appointment exists, `POST_SCHEDULING_FIXED` when one does;
4. revalidates every committee rule and availability constraint with current
   data;
5. selects the substitute, creates the replacement committee through the
   internal `REPLACEMENT` run, and supersedes the old committee;
6. for a post-scheduling replacement, supersedes the old appointment and
   creates the successor with the existing fixed-slot and room-preservation
   rules;
7. on success marks the replacement `COMPLETED` and the issue `RESOLVED`;
8. on infeasibility leaves the replacement `PENDING` with refreshed
   diagnostics and the issue `REPLACEMENT_PENDING`.

The existing revalidation, planner, diagnostics task, supersession, audit, and
transaction boundaries are reused. This amendment removes the separate
approval gate; it does not weaken any hard committee or appointment rule.

Only one replacement may be linked to an issue. Acceptance is rejected when a
replacement already exists for the issue.

Substitute selection also excludes every teacher already removed from the
committee's replacement lineage by a completed replacement. This prevents an
A → B → A cycle and any return by a member discarded in an earlier replacement
of the same committee service. The exclusion applies to automatic selection,
full-committee replacement, and an optional requested teacher. When the
requested teacher is excluded, the replacement stays `PENDING` with the
`PREVIOUS_MEMBER_EXCLUDED` blocking rule.

### 2.4 Clerk retry and rejection

Clerk administrators manage replacements in `PENDING`:

- **Retry** re-runs validation and selection against current data. It accepts
  the replacement version and an optional mode change.
- The only permitted mode change is
  `POST_SCHEDULING_FIXED → POST_SCHEDULING_MOVABLE`, for the case where no
  fixed slot and room are viable. Other mode changes are rejected.
- A successful retry completes the replacement with the ordinary effects,
  resolves the linked issue when present, and notifies the affected people.
- A failed retry leaves the replacement `PENDING`, refreshes the diagnostics
  and reconciliation task, and leaves the issue `REPLACEMENT_PENDING`.
- **Reject** is available only while the replacement is `PENDING`. It records
  the clerk administrator, time, and an optional note, and sets the
  replacement `REJECTED`.
- For an issue-linked replacement, rejection sets the issue `DISMISSED` and
  notifies the reporting teacher that the replacement could not be completed.
  No separate rejection reason is required; the replacement's original reason
  and diagnostics remain available.
- For an exceptional replacement, rejection sends no notification because no
  committee or appointment changed.
- Rejection is terminal. A rejected replacement cannot be retried.
- Retry and reject use the replacement version and status guard so concurrent
  clerks cannot execute the same replacement twice.
- When a replacement reaches `COMPLETED` or `REJECTED`, its open reconciliation
  task item is closed as part of the same transaction.

### 2.5 Exceptional replacements

`CLERK_ADMIN` may create a replacement without an issue through the existing
committee replacement endpoint.

- The reason is required.
- The endpoint does not accept an issue ID. Issue-linked replacements are
  created only by accepting an issue, so a clerk administrator cannot bypass
  the vice-dean's decision.
- Scope, replaced member, requested teacher, and mode are selected by the clerk
  administrator under the existing validation rules.
- The replacement is created and executed immediately. There is no approval
  step and no second actor.
- A committee that already has a `PENDING` replacement does not accept a second
  exceptional replacement; the clerk retries or rejects the existing one.
- On success it is `COMPLETED`; the §2.8 notification rules apply, including
  the new unscheduled copy when there is no appointment.
- On infeasibility it stays `PENDING` for retry or rejection.
- The face-to-face handling is procedural context. The application records the
  reason, actor, execution result, and audit trail; it does not add a separate
  approval or acknowledgement field.

### 2.6 Replacement status and field semantics

`CommitteeReplacementStatus` becomes:

| Status | Meaning |
|---|---|
| `PENDING` | Created and authorised, but execution has not completed; includes diagnostic and reconciliation cases |
| `COMPLETED` | The committee and, when applicable, the appointment were successfully changed |
| `REJECTED` | Clerk administration concluded that execution cannot be reconciled |

- `APPROVED` is renamed to `COMPLETED`; existing `APPROVED` rows migrate to
  `COMPLETED`.
- `approved_by_user_id` becomes `completed_by_user_id`.
- `approved_at` becomes `completed_at`.
- `completed_by_user_id` records the actor whose execution attempt succeeded:
  the accepting vice-dean on synchronous acceptance, or the clerk administrator
  who retried an issue-linked replacement or created or retried an exceptional
  one.
- The audit event `committee.replacement.approved` becomes
  `committee.replacement.completed`. Historical audit rows keep their original
  event name.
- Audit and API copy must not describe a clerk retry as an approval. The
  vice-dean's acceptance is the authorisation; completion is the execution
  result.
- `decision_reason` remains the optional rejection or decision note.
- The `POST /committee-replacements/{replacement_id}/approve` endpoint is
  removed. The committee replacement create endpoint becomes the exceptional
  path; it creates and executes immediately.

### 2.7 Filing uniqueness

A teacher may have at most one issue per committee service, regardless of the
issue's state. Filing is refused after any earlier issue, including a dismissed
one. The uniqueness anchor must follow the committee-service unit used by the
service measure, so a replacement committee or a superseded committee does not
create a new filing opportunity for the same service.

### 2.8 Notifications

| Event | Recipients | Notes |
|---|---|---|
| Issue accepted | None | The replacement result is the meaningful event |
| Replacement completed, confirmed successor appointment | Replaced member, new committee, internal supervisors, excluding the actor | Existing `defence-committee-replacement` version 1 |
| Replacement completed, pre-scheduling with no appointment | Replaced member, new committee, internal supervisors, excluding the actor | New unscheduled committee-change copy; no date, time, or room |
| Issue-linked replacement rejected | Reporting teacher | States that the replacement could not be completed |
| Issue dismissed directly by the vice-dean | Reporting teacher | Includes the optional reason when provided; neutral copy otherwise |
| Exceptional replacement rejected | None | Nothing changed |

- Acceptance itself sends no teacher email.
- A provisional post-scheduling successor keeps the existing P2.5b rule: no
  replacement email at replacement time; confirmation uses the P2.6 confirmed
  set. This amendment changes the pre-scheduling case only.
- No separate issue-resolved email is sent; the replacement-completion
  notification covers the successful outcome.
- Notifications exclude the actor and use the existing outbox and dedupe
  patterns.

## 3. Supersession

This amendment replaces the following accepted clauses:

- [plan-amend-002](plan-amend-002-committee-issue-scope-and-cutoff.md) §2.1's
  assignment of replacement approval to `COMMITTEE_REPLACE` and §2.2's
  treatment of a privileged `COMMITTEE_REPLACE` action as a vice-dean approval
  path. The no-self-approval principle is retained for issue decisions and is
  recorded in §7;
- [plan.md](plan.md) §4 P2.5a: replacement approval, the `VICEDEAN` reviewer,
  the `SUPERUSER` override, and issue resolution on approval;
- [plan.md](plan.md) §4 P2.5b: request and approval gated by
  `COMMITTEE_REPLACE`, the `VICEDEAN` reviewer, and the approval-based
  notification and audit language;
- the P2.7 reviewer-queue assumptions that replacement approval is a
  vice-dean action and that clerks cannot manage replacements;
- [planning-brief.md](planning-brief.md#d8-committee-replacement-policy-and-approval)
  D8's statement that replacement approval is by the vice-dean or a designated
  chair; the issue decision replaces that approval step; and
- [spec-003](spec-003-committee-engine.md) only to the extent that its
  deferral of replacement handling to P2.5 is read as requiring a separate
  approval stage. Its committee-engine policy, constraints, and run contract
  remain unchanged.

Historical reports, assessments, and implementation records remain as written.
Where they conflict with this amendment, this amendment governs future work.

## 4. Plan impact

### 4.1 Data model and migration

- Add `REPLACEMENT_PENDING` to the `CommitteeIssueStatus` enum, the issue
  status check constraint, and the API schema.
- Add issue decision fields for the vice-dean's accept or dismiss decision:
  actor, time, and optional reason; do not infer the decision from audit alone.
  A clerk rejection that dismisses an issue is recorded in the issue audit and
  on the replacement; it does not overwrite the vice-dean's decision fields.
- The issue list must expose an unresolved count or filter covering `OPEN` and
  `REPLACEMENT_PENDING`.
- Expose the replacement summary and the vice decision fields in
  `CommitteeIssueSummaryRead` for the issue table: replacement ID, status,
  mode, decision actor/time, and optional decision reason.
- Expose the issue `version` in `CommitteeIssueSummaryRead` for the
  accept/dismiss version guard.
- Resolve the teacher's issue across the committee-service lineage (the
  attempt), not only by the current committee ID, in `MyCommitteeRead`. After
  a replacement, `/my-defence` must still show the teacher's issue and must
  block a second filing for the same service.
- Add `diagnostic_count` to `CommitteeReplacementSummaryRead`; keep the full
  diagnostics and revalidation evidence in `CommitteeReplacementRead` for the
  retry/reject drawer.
- Expose the requested teacher's display name in the replacement summary and
  detail for the clerk queue; do not render a raw teacher ID.
- Expose `completed_at` and the optional decision note in the teacher
  replacement read, and `decision_reason` in the teacher issue read.
- Add `member_id` to `ThesisCommitteeMemberRead`, or expose committee member
  IDs through the committee detail, so the exceptional replacement drawer can
  send `replaced_committee_member_id`.
- The teacher's committee projection must render `REPLACEMENT_PENDING` and the
  dismissal outcome without exposing clerk diagnostics.
- Rename the replacement status value and check constraint; migrate
  `APPROVED` rows to `COMPLETED`.
- Rename `approved_by_user_id` and `approved_at` to
  `completed_by_user_id` and `completed_at` in the model, schemas, OpenAPI,
  and frontend client.
- Enforce one issue per teacher per committee service with a database
  constraint or an equivalent service-level lock and uniqueness check anchored
  to the service, not the current committee row. If existing rows violate the
  invariant, do not delete history; enforce it for new filings and record the
  legacy exception explicitly before adding a database constraint.
- Use one new Alembic revision. Do not edit a prior revision. Provide the
  SQLite batch path and the PostgreSQL path, and verify upgrade, downgrade, and
  re-upgrade.

### 4.2 API and permissions

- `POST /committee-issues/{issue_id}/accept` — `COMMITTEE_ISSUE_DECIDE`;
  version guard; creates and attempts the linked replacement; returns the
  issue and replacement outcome.
- `POST /committee-issues/{issue_id}/dismiss` — `COMMITTEE_ISSUE_DECIDE`;
  version guard; optional reason; notifies the teacher.
- `GET /committee-issues` — issue roster for `COMMITTEE_ISSUE_DECIDE`, with an
  unresolved filter or count covering both non-terminal states; the summary
  includes the linked replacement and decision fields needed by the table.
  The unresolved view orders oldest first; history remains newest first.
- `POST /committee-replacements/{replacement_id}/retry` — `COMMITTEE_REPLACE`;
  version guard; optional fixed-to-movable mode change.
- `POST /committee-replacements/{replacement_id}/reject` —
  `COMMITTEE_REPLACE`; version guard; optional note; closes the linked issue
  when present.
- `POST /committees/{committee_id}/replacements` — `COMMITTEE_REPLACE`;
  exceptional path only; rejects an `issue_id`; creates and executes
  immediately.
- `GET /committees/{committee_id}/replacement-candidates` —
  `COMMITTEE_REPLACE`; requires `replaced_member_id` and accepts an optional
  `mode`. Returns only teachers that pass the hard committee rules for that
  member and role, excluding current members and every teacher discarded by a
  completed replacement in the lineage. For `POST_SCHEDULING_FIXED`, it also
  keeps only candidates that fit the current slot and room; for
  `POST_SCHEDULING_MOVABLE`, placement is validated on submit. This is a read
  model for the clerk picker; it does not reserve or create anything.
- Remove `POST /committee-replacements/{replacement_id}/approve`.
- Keep `GET /committee-replacements/{replacement_id}` and the replacement
  list for the clerk queue. The list summary carries `diagnostic_count`; the
  detail read supplies the diagnostics and revalidation evidence when the
  retry or reject drawer opens. The pending view orders oldest first; history
  remains newest first.
- Expose the active committee's member IDs in `GET /theses/{thesis_id}` (or
  fetch `GET /committees/{committee_id}`) for the exceptional replacement
  drawer.
- Reuse `GET /teachers?search=&status=ACTIVE` for the optional requested
  teacher; no new teacher-picker endpoint is required.
- No new committee search or picker endpoint is required: the clerk queue
  order picker reuses the TFE overview thesis list, and the exceptional action
  starts from the active committee on the thesis detail.
- Update error codes and problem copy for non-open issues, duplicate issue
  filing, non-pending replacements, duplicate pending replacements, and
  disallowed mode changes.
- Update the authorization model and permission tables for
  `COMMITTEE_ISSUE_DECIDE` and the `COMMITTEE_REPLACE` reassignment.
- Regenerate OpenAPI and the frontend client; check drift.

### 4.3 UI surfaces

#### 4.3.1 Surface inventory

| Surface | Entry point | Roles | Current state | Required change |
|---|---|---|---|---|
| Vice issue queue | `/committee-review` — `CommitteeReviewPage` | `VICEDEAN`, `SUPERUSER` | Issue and replacement tabs; issue table is read-only; replacement approval drawer | Issue-only queue; unresolved default; **Accept**/**Dismiss**; pending row read-only; remove replacement tab and approval drawer |
| Clerk replacement queue | new `/committee-replacements` — new page | `CLERK_ADMIN`, `SUPERUSER` | Replacement tab is inside the vice page; clerks cannot reach it | Pending queue with **Retry**/**Reject**, diagnostics, history, per-row thesis access, and **Order replacement** |
| Exceptional replacement / thesis committee block | `/theses/:thesisId` — `ThesisPage`, `ThesisPanels` | `CLERK_ADMIN`, `SUPERUSER` | Read-only committee facts | Add the exceptional action and drawer; create and execute immediately; refresh the thesis; link to the queue on pending/failure |
| Navigation rail | `Layout`, `PrimaryNavigation`, `layoutTypes`, `routeMeta` | role-scoped | One **Committee review** link; no issue count | Rename issue entry; add issue counter (`OPEN + REPLACEMENT_PENDING`); add clerk queue link and pending count |
| Teacher committee service | `/my-defence` — `MyDefencePage` | `TEACHER`; staff read-only | Active services; issue/replacement badge; **Report issue** | Show `REPLACEMENT_PENDING` and dismissal outcome; block refiling by service; do not block a new member because the committee has a replacement |
| Shared status and copy | `StatusBadge`, `statusTone`, CA/EN resources | all | `APPROVED`, approval copy, no `REPLACEMENT_PENDING` | New statuses/tones; issue-only and replacement-queue copy; remove approval language |
| Route access and lazy loading | `routeMeta`, `routes.tsx`, `lazyPages.ts` | role-scoped | `/committee-review` is vice-only | Keep the issue route; add the clerk route; deny cross-access |
| API client | `features/committees/api.ts` | — | list issues/replacements; request replacement; approve replacement | Add accept/dismiss/retry/reject wrappers; keep the create wrapper for exceptional use; remove approve; add unresolved/status/limit/detail parameters |
| Registrar task console | `/registrar` | `CLERK_ADMIN`, `CLERK_PLAIN`, `SUPERUSER` | Reconciliation task is visible | No retry/reject action; keep diagnostics secondary; optional link to the queue only |
| Student/teacher thesis and scheduling views | My Thesis, My Theses, `/scheduling` | students, teachers, staff | Committee and appointment facts | No new controls; data refresh only |

#### 4.3.2 Vice issue queue

Keep the `/committee-review` path and make the page issue-only.

- Remove the **Issues**/**Replacements** tabs, the replacement table, and the
  approval drawer. The page kicker, title, and description become issue-only:
  Catalan “Incidències de tribunals” / “Reviseu les incidències dels membres i
  decidiu si cal una substitució”, English “Committee issues” / “Review member
  issues and decide whether a replacement is required”.
- Default the status filter to **Unresolved**, covering `OPEN` and
  `REPLACEMENT_PENDING`. Offer individual statuses as secondary filter
  choices. The unresolved option is a filter group, not an issue status value.
- Keep the committee, member/role, reason, filed date, and status columns. Add
  an actions column and show the linked replacement status/mode under
  `REPLACEMENT_PENDING`.
- Every row exposes the thesis through a row-level thesis-access icon in the
  actions column, linking to `/theses/{id}?from=committee-review` so the
  reviewer can inspect the full committee context.
- Row actions:
  - `OPEN`: **Accept** (primary) and **Dismiss** (destructive treatment).
  - `REPLACEMENT_PENDING`: no buttons; show “Replacement pending” and
    “Managed by clerk administration”.
  - `RESOLVED`, `DISMISSED`, `WITHDRAWN`: no buttons; show the decision
    outcome and the optional dismissal reason.
- **Accept** drawer:
  - Show the thesis, call, member and role, issue reason, filed date, and the
    expected single-member behaviour, including that a scheduled defence keeps
    its slot and room.
  - State that acceptance creates a single-member replacement and attempts it
    immediately, cannot be undone, and requires no second approval.
  - Do not ask for a decision reason; the issue reason is the execution basis.
  - On synchronous success, show “Issue accepted; replacement completed.”
  - On diagnostic or infeasible execution, keep the drawer or row state as
    `REPLACEMENT_PENDING`, show “Issue accepted; replacement pending with clerk
    administration”, and expose the diagnostics as a secondary disclosure. Do
    not render this as an error.
  - If the replacement record cannot be created, keep the issue `OPEN` and
    show a localized, action-specific `ProblemAlert`; refresh the list and
    counter.
- **Dismiss** drawer:
  - Show the issue context and an optional reason.
  - State that dismissal is final, the teacher is notified, and the same
    committee service cannot file another issue.
  - On success, show “Issue dismissed; the teacher was notified.” and refresh
    the list and counter.
- Use a per-row busy state, prevent double submission, and handle a stale
  version with a refresh message.
- The page must not show replacement retry/reject actions and must not link to
  the clerk queue, because the vice-dean cannot access it.
- Show an all-caught-up empty state when there are no unresolved issues, and a
  separate filter-empty state when a history filter matches nothing.

#### 4.3.3 Clerk replacement queue

Add a separate clerk-administrator surface rather than a role-scoped tab on the
vice page.

- Route `/committee-replacements`; access `CLERK_ADMIN` and `SUPERUSER` only.
  Nav label: Catalan “Substitucions de tribunals”, English “Committee
  replacements”. Page kicker: “Gestió acadèmica” / “Academic administration”.
- Default filter **Pending**. Offer **Completed**, **Rejected**, and **All** as
  history filters. Sort pending rows oldest first so the queue is actionable.
- Table columns: thesis/call, origin (issue-linked or exceptional), replaced
  member and role, scope, mode, status, diagnostic count, filed date, and
  actions.
- Every row exposes the thesis through a row-level thesis-access icon in the
  actions column, linking to `/theses/{id}?from=committee-replacements`.
- The page header offers **Order replacement** in addition to **Find thesis**.
  It opens a drawer that lists theses with an active committee and an
  eligible defence state from the TFE overview list, with a local search.
  Selecting one continues to
  `/theses/{id}?from=committee-replacements&replace=1`, where the exceptional
  replacement drawer opens with the committee context. Reuse the existing
  overview, thesis-detail, teacher-picker, and create-replacement endpoints; do
  not add a committee search endpoint.
- Pending rows offer:
  - **Retry** — open a drawer with the replacement context and diagnostics.
  - **Reject** — open the rejection drawer.
- Completed and rejected rows are read-only and show the completion/rejection
  outcome and date. Do not offer issue accept/dismiss actions anywhere on this
  page.
- **Retry** drawer:
  - Fetch the replacement detail when the drawer opens; use its version,
    diagnostics, and revalidation evidence.
  - Show the replacement reason, scope, mode, replaced member, and status as
    context.
  - For an issue-linked replacement, show the issue reason and status as
    context; the clerk resolves execution, not the issue decision.
  - Show a localized summary first: no valid substitute was found, the listed
    rules blocked execution, and the clerk may change data/availability and
    retry or reject.
  - Put diagnostic messages, codes, and blocking rules in a secondary,
    opt-in disclosure; do not render API `detail` as the primary message.
  - If the current mode is `POST_SCHEDULING_FIXED`, offer “Allow one move if no
    fixed slot is available” and send `POST_SCHEDULING_MOVABLE`. Do not offer a
    mode change for pre-scheduling or already-movable replacements.
  - On success, show “Replacement completed; the affected people were
    notified.” and refresh the replacement and issue query families.
  - On a failed retry, leave the replacement `PENDING`, refresh the row and
    diagnostics, and show “Still pending; no valid replacement was found.” Do
    not close the drawer automatically.
  - If execution cannot start, show a localized `ProblemAlert` such as the
    scheduling-run-in-progress case.
- **Reject** drawer:
  - Show the context, a diagnostics summary, and an optional note.
  - State that rejection is final. If the replacement came from an issue, the
    issue will be dismissed and the reporting teacher notified; an exceptional
    replacement notifies nobody.
  - Use the destructive treatment for **Reject replacement**. On success,
    show “Replacement rejected.” and refresh the queue and issue query
    families.
- Add a secondary **Find thesis** link to the existing TFE overview for
  exceptional cases. Do not add a free-standing committee picker or a new
  thesis search surface.
- Support a `replacement` query parameter that opens the matching pending
  row's retry/reject drawer, so the exceptional pending flow can link directly
  to it.
- Show a pending count on the rail entry. It counts `PENDING` replacements
  only and is separate from the vice issue counter.
- Show an all-caught-up empty state when there are no pending replacements,
  and a separate filter-empty state for completed or rejected history.

#### 4.3.4 Exceptional replacement entry

The exceptional path starts from the active committee on the staff thesis
detail (`ThesisPage` / `ThesisPanels`), where the thesis, committee, and members
are already visible.

- Show **Exceptional replacement** only to `CLERK_ADMIN` and `SUPERUSER`, only
  when the thesis has an active committee. Hide it for `VICEDEAN`,
  `CLERK_PLAIN`, `TEACHER`, and `STUDENT`; do not render a disabled control
  that implies an unavailable permission.
- Also require that the thesis is not closed or defended and, for a
  post-scheduling replacement, that the active appointment is provisional or
  confirmed. If the action is unavailable, show an explanatory note rather
  than a control that will fail; the service remains the authority.
- If the active committee already has a `PENDING` replacement, do not offer a
  second exceptional replacement. Show a note and a link to the clerk queue so
  the existing replacement can be retried or rejected. Determine this with
  `GET /committee-replacements?committee_id=<id>&status=PENDING&limit=1`; no
  new endpoint is needed. Enforce the same guard in the service to prevent
  conflicting executions.
- Drawer fields:
  - Scope: single member (default) or full committee.
  - Single member: select from the active committee members, using member ID,
    name, and role.
  - Requested teacher: optional. Fetch only the teachers eligible for the
    selected member and mode from
    `GET /committees/{committee_id}/replacement-candidates?replaced_member_id=<id>&mode=<mode>`.
    The endpoint applies the same hard rules, current-member and
    discarded-member exclusions, and, for fixed post-scheduling, the slot/room
    check. Keep the automatic **No preference** option; revalidate on submit.
    Do not show the requested-teacher field for a full-committee replacement.
  - Mode: infer `PRE_SCHEDULING` when there is no appointment and
    `POST_SCHEDULING_FIXED` when there is one. If an appointment exists, show
    its date, time, room, and state before the mode choice. Offer “Allow one
    move if no fixed slot is available” only for a scheduled defence.
  - Reason: required.
- State that the replacement is created and executed immediately, with no
  approval or second actor, and that failure leaves it pending in the clerk
  queue.
- On success, show a notice and refresh the thesis, committee, replacement,
  and issue query families.
- If the replacement is created but stays `PENDING`, keep the drawer open or
  show a pending notice with a secondary diagnostics disclosure and an **Open
  replacement queue** link for the new replacement.
- If creation fails validation, show a localized action-specific
  `ProblemAlert`; do not promote raw field messages or API `detail`.
- Add the committee member ID to the thesis committee read, or fetch the
  committee detail, so the drawer can send `replaced_committee_member_id`.

#### 4.3.5 Teacher committee service

Keep `/my-defence` as the teacher's active-service surface; do not add a new
history page in this amendment.

- Show the teacher's own issue status across the committee-service lineage:
  - `OPEN` — open.
  - `REPLACEMENT_PENDING` — “Replacement pending”, with the note that clerk
    administration is resolving it and the replacement mode/created date.
  - `RESOLVED` — resolved.
  - `DISMISSED` — dismissed, with the optional vice-decision reason.
  - `WITHDRAWN` — withdrawn, if the path exists.
- Put the issue state and the **Report issue** action in a dedicated **Issue**
  column before the final action column, so the state is not mixed with row
  actions. Before filing, the column holds the report action and its cutoff;
  after filing, it holds the issue state and decision context. Keep thesis
  access in the final column and show a committee-level replacement as
  secondary context on the committee cell when the teacher has no issue.
- Show the committee-level replacement as secondary context. A replacement on
  the committee does not mean the current teacher has an issue.
- Allow **Report issue** only when the teacher has no issue for the service,
  the teacher is an active member, and the issue window is open. Remove the
  `committee.replacement === null` blocker: a new member joining through a
  replacement must still be able to report an issue about their own service.
- Resolve the teacher's issue by attempt/service, not only the current
  committee ID, so an issue filed against a superseded committee still blocks
  refiling and remains visible after the replacement.
- If the window is closed and no issue exists, show the cutoff-closed note
  instead of an empty action cell. Update the copy to direct exceptional cases
  to the Registrar's Office / Secretaria acadèmica, not the vice-dean.
- Do not expose clerk diagnostics, blocking-rule codes, or internal
  identifiers on this page.
- After a successful replacement, the replaced teacher is no longer an active
  member and the row disappears. The replacement notification is the outcome
  surface; do not add a new “past services” section in this amendment.

#### 4.3.6 Navigation, counters, and route access

- Keep `/committee-review`; change its label to the issue wording and keep
  access to `VICEDEAN` and `SUPERUSER`.
- Add `/committee-replacements`; label it as the replacement queue and keep
  access to `CLERK_ADMIN` and `SUPERUSER`.
- Place both entries in the existing **Oversight** navigation group; do not add
  a new navigation group or a one-off link pattern.
- `CLERK_PLAIN` sees neither entry. `VICEDEAN` sees the issue entry only.
  `CLERK_ADMIN` sees the replacement entry only. `SUPERUSER` sees both.
- Add `unresolvedIssueCount` and `pendingReplacementCount` to the nav model,
  and add `replacementQueueReader` alongside the existing
  `committeeReviewReader`. The issue count uses
  `GET /committee-issues?unresolved=true&limit=1`; the replacement count uses
  `GET /committee-replacements?status=PENDING&limit=1`. Enable each query only
  for its reader role.
- Use separate counter query keys from the page lists, for example
  `["committee-review", "issues", "unresolved", "count"]` and
  `["committee-replacements", "pending", "count"]`. Invalidate the shared
  page families after accept, dismiss, retry, reject, and exceptional create.
- Render the counts as the existing rail badges only when greater than zero.
  The count must be part of the link's accessible name or carry a visually
  hidden suffix such as “3 unresolved committee issues”.
- Keep the issue and replacement surfaces role-separated even for navigation;
  do not show a link that the role cannot open.
- Update `routeMeta`, `routes.tsx`, `lazyPages.ts`, `Layout`, `layoutTypes`,
  `PrimaryNavigation`, and the shell/route tests together.

#### 4.3.7 Shared status and copy

- In the committee context, map `REPLACEMENT_PENDING` to the pending tone,
  `COMPLETED` to ok, `REJECTED` to error, `RESOLVED` to ok, `OPEN` to pending
  work, and `DISMISSED`/`WITHDRAWN` to neutral. Do not change the global
  topic/confidentiality tones for `OPEN` or `WITHDRAWN`. Use a
  context-specific tone helper or an optional `tone` prop on `StatusBadge`.
- Add Catalan and English copy for:
  - the issue and replacement nav labels;
  - `p27.issueStatus.REPLACEMENT_PENDING`;
  - `p27.replacementStatus.COMPLETED`;
  - accept, dismiss, retry, reject, and exceptional-replacement actions,
    drawer titles, warnings, notices, and action-specific errors;
  - unresolved/pending/all filters;
  - pending ownership and diagnostic disclosures;
  - accessible counter labels.
- Remove or retire the approval copy (`approveTitle`, `approveDescription`,
  `approve`, `approved`, approval decision reason) and the
  `p27.replacementStatus.APPROVED` key.
- Replace “privileged replacement” with “exceptional replacement” and update
  the teacher cutoff-closed note to point to the Registrar's Office /
  Secretaria acadèmica.
- Use `ProblemAlert`/`ActionFeedback` with localized, action-specific copy.
  API `detail`, diagnostic messages, blocking-rule codes, and identifiers are
  secondary diagnostics, never the primary UI message.
- Reuse the existing panel, table, filter row, drawer, action feedback, count
  chip, status badge, and destructive button patterns. Do not introduce a new
  palette or navigation pattern. If the status-tone override or queue layout
  becomes a reusable pattern, update the frontend style guide.

#### 4.3.8 Surfaces explicitly unchanged

- Student **My Thesis** committee/defence panel: it shows the current active
  committee after a replacement; no issue or replacement controls.
- Teacher **My theses** (`/theses-in-progress`): no issue/replacement column;
  the existing committee status and member count already reflect the current
  committee.
- Scheduling page and appointment detail: they show the current committee and
  appointment after a replacement; no retry/reject actions there.
- Registrar task console: the reconciliation task remains the diagnostic and
  audit record. Do not add retry/reject actions; `CLERK_PLAIN` may see the task
  but not the replacement queue. A deep link to the queue is optional and only
  if the task item can carry the replacement ID.
- Outbox and admin reference/settings: no change.
- `CLERK_PLAIN` receives no issue-decision or replacement-management control.

### 4.4 Tests

- Issue state transitions, including no reopen and no refiling after any
  earlier issue.
- Acceptance that completes synchronously; acceptance that leaves a durable
  `REPLACEMENT_PENDING`; acceptance that fails before replacement creation and
  leaves the issue `OPEN`.
- One linked replacement per issue; duplicate filing and duplicate acceptance
  rejection.
- Clerk retry success, retry failure, fixed-to-movable retry, and disallowed
  mode changes.
- Clerk rejection of an issue-linked replacement: replacement `REJECTED`,
  issue `DISMISSED`, teacher notification.
- Clerk rejection of an exceptional replacement: no notification.
- Exceptional create-and-execute success and failure paths.
- Permission matrix: `VICEDEAN` can decide issues but cannot manage
  replacements; `CLERK_ADMIN` can manage replacements but cannot decide
  issues; `CLERK_PLAIN` can do neither; `SUPERUSER` can do both.
- Vice counter and unresolved filter include `OPEN` and
  `REPLACEMENT_PENDING`.
- Notification recipients and copy for confirmed, unscheduled, and rejected
  outcomes, including the unchanged provisional case.
- Vice issue-queue UI: unresolved default filter, accept with synchronous
  completion, accept with durable pending and diagnostics, dismiss with and
  without a reason, terminal read-only rows, and no replacement tab or
  approval action.
- Clerk replacement-queue UI: pending default, retry success, retry staying
  pending, fixed-to-movable retry, rejection warning and notice, history rows
  read-only, and no issue-decision action.
- Exceptional-replacement UI: visibility only for `CLERK_ADMIN`/`SUPERUSER`,
  single and full scope, member and requested-teacher selection, inferred mode,
  movable option, success, created-but-pending, validation failure, and the
  duplicate-pending guard.
- Teacher committee-service UI: `REPLACEMENT_PENDING` display, dismissal reason,
  no refiling, a new member filing despite committee-level replacement history,
  and the cutoff-closed note.
- Navigation and route access: issue and replacement links per role, issue
  counter covering `OPEN + REPLACEMENT_PENDING`, pending replacement count,
  accessible counter names, and denial of cross-role routes.
- Status and copy: `REPLACEMENT_PENDING` and `COMPLETED` tones, no `APPROVED`
  status or approval copy, and localized action-specific errors.
- Thesis detail: exceptional action visibility and thesis/committee refresh
  after execution.
- Update the P27 issue and replacement fixtures for the replacement summary,
  decision fields, diagnostic count, and completion fields.
- Shell and page fixtures: add the unresolved-issue and pending-replacement
  list routes to the layout test harness and update the old committee-review
  label expectations.
- Visual checks at 390 px and 1440 px for the vice issue queue, clerk
  replacement queue, teacher committee service, and exceptional drawer.
- Migration upgrade, downgrade, and re-upgrade; OpenAPI/client drift;
  frontend action and read-only states; E2E issue-to-replacement flow.

## 5. Implementation record

Implemented 2026-11-24.

- **Migration:** `0034_committee_issue_decisions` adds the issue decision
  fields, widens the issue status to hold `REPLACEMENT_PENDING`, replaces the
  issue and replacement status checks, and renames the replacement completion
  fields. The SQLite and PostgreSQL paths map incoming `APPROVED` rows to
  `COMPLETED`; the downgrade maps them back and converts
  `REPLACEMENT_PENDING` to `OPEN`. A populated upgrade → downgrade → re-upgrade
  test covers an existing replacement row.
- **Domain and models:** `CommitteeIssueStatus` gains
  `REPLACEMENT_PENDING`; `CommitteeReplacementStatus` becomes `PENDING`,
  `COMPLETED`, `REJECTED`; `CommitteeIssue` gains decision actor/time/reason;
  `CommitteeReplacement` uses `completed_by_user_id` and `completed_at`.
- **Permissions:** `COMMITTEE_REPLACE` moves to `CLERK_ADMIN` and
  `SUPERUSER`; `VICEDEAN` and `SUPERUSER` gain
  `COMMITTEE_ISSUE_DECIDE`.
- **Service and API:** issue accept/dismiss, replacement retry/reject, and
  exceptional create-and-execute are implemented. Approval is removed.
  Acceptance creates the issue-linked single-member replacement and executes
  it immediately; diagnostics leave the issue `REPLACEMENT_PENDING` and the
  replacement `PENDING`. Retry supports fixed-to-movable only. Rejection
  dismisses a linked issue, notifies the teacher, and closes reconciliation
  items. Exceptional create rejects `issue_id` and duplicate pending
  replacements. Substitute selection excludes current members and every
  teacher removed by a prior completed replacement in the committee lineage,
  for automatic and requested candidates, and returns
  `PREVIOUS_MEMBER_EXCLUDED` when a requested teacher is excluded. A
  clerk-only candidate read reuses the same filters for the picker.
- **Read models:** issue summaries carry decision and linked-replacement
  fields plus the thesis ID; replacement summaries carry `diagnostic_count`,
  requested-teacher name, completion fields, and the thesis ID; teacher
  committee reads resolve the issue across the committee-service lineage;
  thesis committee members expose `member_id`.
- **Notifications:** the unscheduled committee-change template, issue-dismissed
  template, and issue-replacement-failed template are registered and used.
  Confirmed replacements keep the existing template; provisional replacements
  remain silent until confirmation.
- **CLI and E2E:** fixture scenarios use issue acceptance and the new
  execution flow; verification checks the new statuses and audit/template
  names. The foundation smoke uses accept and immediate exceptional execution.
- **Frontend:** `/committee-review` is the issue-only vice queue with
  Accept/Dismiss, the unresolved counter, and a per-row thesis-access icon;
  `/committee-replacements` is the clerk queue with Retry/Reject, diagnostics,
  history, a pending counter, per-row thesis access, and an **Order
  replacement** picker that opens the exceptional drawer on the selected
  thesis; `/my-defence` shows the issue state and **Report issue** action in a
  dedicated Issue column, shows `REPLACEMENT_PENDING` and dismissal outcomes,
  and no longer blocks a new member because the committee has replacement
  history; the thesis committee block hosts the exceptional replacement drawer.
  Its requested-teacher picker lists only the candidates returned for the
  selected member and mode, with an automatic **No preference** option.
  Approval tabs, drawers, copy, and the `APPROVED` frontend status are
  removed.

## 6. Verification

- `make lint`: passed 2026-11-24.
- `make typecheck`: passed 2026-11-24.
- `make test`: 313 passed, 1 skipped, 5 deselected; 87.50% coverage.
- `make schema-check`: fresh SQLite upgrade and `alembic check` passed.
- `make api-check`: OpenAPI and generated client are current.
- Frontend tests: 294 passed.
- `make frontend-build-only`: passed.
- `make visual`: 33 passed, 3 skipped at 390 px and 1440 px, including the
  vice issue queue, clerk replacement queue, teacher committee service, and
  exceptional drawer.
- Additional checks: populated migration cycle for `0034`; issue duplicate
  filing; dismissal and replacement-failure notifications; retry/reject flow
  and reconciliation closure; fixed-to-movable retry; pre-scheduling
  notification; role matrix for both queues.

## 7. Follow-ups

- Confirm the final Catalan rail label and the English equivalent before
  acceptance.
- Confirm the recusal implementation when the accepting vice-dean is the
  reporting teacher; the retained no-self-approval principle points to a
  `SUPERUSER` holder deciding that issue.
- Decide whether a teacher withdrawal path is added; `WITHDRAWN` remains
  reserved until then.
- Map historical `APPROVED` audit events where reports still reference them;
  the data migration maps the rows, not the historical audit text.
- Update the frontend style guide and visual reference if the status-tone
  override or the new queue layout becomes a reusable pattern.
- Refresh the architecture's committee replacement narrative, endpoint example,
  and role table; the phase plan and this amendment carry the current policy
  until that edit.
- Confirm the concurrency guard when an issue acceptance and an exceptional
  replacement would both be pending for the same committee; serialize them or
  reject the second with action-specific copy.
