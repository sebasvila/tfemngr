# plan-amend-002 — Committee issue self-scope and call-scoped cutoff

- **Phase:** 2
- **Type:** Plan amendment
- **Status:** Implemented
- **Opened:** 2026-11-21
- **Supersedes:** Q-010 default in [detail-register.md](detail-register.md#1-open-items)
- **Source:** Owner direction after the P2.5b close-out review
- **Related:** [plan.md](plan.md) §2.3, §4 P2.5a, §4 P2.5b; [detail-register.md](detail-register.md) Q-010
- **Implementation:** Migration `0033_defence_call_issue_cutoff`, backend services
  and reads, frontend call settings, tests, and E2E — 2026-11-21
- **Verification:** `make check`, SQLite migration cycle, Compose foundation E2E
  — 2026-11-21

## 1. Requirement delta

P2.5a allowed a committee member **or a thesis supervisor** to file an issue
against the committee or another member, with no filing cutoff. P2.5b then made
post-scheduling replacement possible. The owner has narrowed the filing rule and
defined the cutoff that Q-010 left open:

- a teacher may file only about their **own participation** in the committee;
- a supervisor who is not a committee member may not file;
- a linked single-member replacement must replace the filing member; and
- new filings close a call-scoped number of weeks before the defence period.

## 2. Decision

### 2.1 Eligibility and scope

- The filer must hold `COMMITTEE_ISSUE` and be a member of the committee.
- The issue is always tied to the filer's own `CommitteeMember` row. The server
  derives it; if the create payload supplies `committee_member_id`, it must equal
  the filer's own member ID.
- A member cannot target another member. A committee-level issue with no member
  is not accepted from a teacher.
- A thesis supervisor who is not a committee member cannot file.
- The filer cannot approve the replacement; approval remains with
  `COMMITTEE_REPLACE`.

### 2.2 Replacement linkage

- A single-member replacement linked to an issue must replace the issue's member
  (the filer). The server derives the member when
  `replaced_committee_member_id` is omitted; a different member is rejected with
  `422 VALIDATION_ERROR`.
- A privileged replacement without an issue may replace any member, with the
  existing reason and audit requirements.
- A full-committee replacement remains a privileged `COMMITTEE_REPLACE` action.
  The self-issue is context for the review; it does not authorize targeting
  another member.

### 2.3 Call-scoped cutoff

- Add `DefenceCall.issue_cutoff_weeks`, a non-null integer call parameter.
- Default `2`; allowed range `0–52`; existing calls receive `2` through the
  migration.
- New filings are accepted only while the current instant is before `00:00`
  school time (`Europe/Andorra`) on the date `defence_starts_on - K weeks`.
  The last full filing day is the day before that date. `K = 0` closes at the
  start of the defence period.
- Existing issues remain valid. The cutoff does not affect replacement
  requests, approvals, or privileged replacements.
- A rejected filing returns `409 COMMITTEE_ISSUE_CUTOFF_PASSED` with the cutoff
  date and `K` in the problem fields.
- No teacher-facing override exists. The privileged replacement path remains
  available after the cutoff.

## 3. Plan impact

- **Data model and migrations:** add `issue_cutoff_weeks` and the `0–52` check
  to `defence_call`; migration `0033_defence_call_issue_cutoff`.
- **API and permissions:** extend `DefenceCallCreate`, `DefenceCallUpdate`, and
  `DefenceCallRead`; the read exposes the derived `issue_cutoff_date`. Keep
  `COMMITTEE_ISSUE` and `COMMITTEE_REPLACE`.
- **Workflow and notifications:** issue filing becomes self-scoped; linked
  single-member replacements replace the filer. Notifications are unchanged.
- **Frontend:** expose `issue_cutoff_weeks` in the call form and show the derived
  cutoff date. The committee issue UI in P2.7 disables the action after the
  cutoff and explains the date.
- **Tests:** self-only filing, supervisor denial, another-member rejection,
  linked-replacement target enforcement, cutoff boundary and `K = 0`, range
  validation, call create/update/read, and OpenAPI/client drift.
- **Unchanged:** existing issue and replacement rows; full-committee replacement
  rules; the P2.5b fixed/movable appointment behavior; notifications.

## 4. Implementation record

- **Model and migration:** `DefenceCall.issue_cutoff_weeks` is non-null with
  default `2` and a `0–52` check; migration
  `0033_defence_call_issue_cutoff` adds the column and check with a SQLite batch
  path and a PostgreSQL path.
- **Reference API:** `DefenceCallCreate`, `DefenceCallUpdate`, and
  `DefenceCallRead` expose `issue_cutoff_weeks`; the read also derives
  `issue_cutoff_date`. The create default and update validation are covered by
  `tests/test_rooms_scheduling_params.py`.
- **Issue filing:** `CommitteeService.file_issue` requires committee membership,
  derives the filer's own member row, rejects another target, and enforces the
  school-time cutoff with `409 COMMITTEE_ISSUE_CUTOFF_PASSED`. The service
  receives the school timezone from `Settings`.
- **Replacement linkage:** `create_replacement` derives the replaced member from
  a linked issue when omitted and rejects a different member with
  `422 VALIDATION_ERROR`.
- **Frontend:** the call form exposes `issue_cutoff_weeks`; the call table shows
  the derived cutoff date; Catalan and English copy are added.
- **Tests:** committee issue eligibility and cutoff boundaries, linked-target
  enforcement, call parameter defaults/ranges, and the foundation E2E
  self-issue → replacement flow.
- **E2E:** the second vocal receives an account when needed, files a self-scoped
  issue, and the privileged replacement derives that member before the
  scheduling flow.

## 5. Verification

- `make check`: passed 2026-11-21 with 265 backend tests, 1 skipped, 86.17%
  coverage, and 245 frontend tests; schema drift, OpenAPI/client, lint, types,
  and the production build are green.
- `make visual`: not required; no visual layout change beyond the call form
  field and table column.
- Additional checks: SQLite migration upgrade → downgrade → upgrade; Compose
  foundation E2E passed with the self-scoped issue and derived replacement.

## 6. Follow-ups

- P2.7 presents the cutoff date and the self-scope rule in the committee issue
  UI.
- No request or notification behavior changes after the cutoff.
