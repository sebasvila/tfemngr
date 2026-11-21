<div class="revision-legend">

New document. This plan describes the human verification required for the Phase 1 topics, requests, agreements, notifications, and registrar workflow. It is intentionally scoped to manual UI and email verification; automated workflow coverage is a separate follow-up.

</div>

<div class="revision-legend">

<mark class="revision">Revision 2026-11-21:</mark> clarified that this is the Phase 1 manual plan. Phase 2 eligibility, committee, and scheduling verification uses the [human fixture data catalogue](human-verification-fixtures.md) and [plan-amend-003](../delivery/phase-2/plan-amend-003-human-fixture-tool.md). `make human-verify-up` loads only the Phase 1 fixture; the Phase 2 overlay is applied separately. All 19 Phase 2 scenarios are implemented, including `clerk-review` and the former optional extensions.

</div>

# Human verification plan — Phase 1 topics and theses

## 1. Purpose

The Phase 1 workflow now has more interacting states than a single happy-path walkthrough can cover:

- topics can be draft, awaiting confidentiality review, published, assigned, disabled, or returned to draft;
- requests can be pending, accepted, rejected, cancelled by withdrawal, or cancelled by system action;
- draft theses can be accepted, rejected, or returned to the active workflow after registrar rejection;
- notifications depend on the actor, role, state, and recipient;
- single-degree, double-degree, modality A, and modality B topics have different supervisor rules.

This plan gives a repeatable way to verify the user-visible behaviour, the cross-role consequences, and the notification experience without relying only on automated tests.

## 2. Scope

### In scope

- Teacher, student, co-advisor, external-advisor, vice-dean, clerk, and administrator views where they participate in the workflow.
- Topic lifecycle and confidentiality.
- Request lifecycle: request, accept, reject, withdraw, and competing requests.
- Draft-thesis acceptance and rejection.
- Registrar confirmation and rejection.
- Notification recipients, wording, localization, and actor silence.
- UI terminology, status labels, empty states, and role-specific navigation.
- Session and refresh behaviour that can make a completed action look stale.

### Out of scope

- Load, performance, and capacity testing.
- Production deployment and infrastructure failover.
- Email provider deliverability and spam filtering.
- Legal signature requirements.
- MFA recovery procedures beyond the normal login required for test accounts.
- Detailed data-repair procedures for pre-existing inconsistent records. Those belong to a separate reconciliation plan.

## 3. Test environment

### 3.1 Recommended stack

Use a disposable Compose project or a database backup, not the shared development database, because this plan creates and destroys topics, requests, and theses.

- Use a separate Compose project/volume set where possible.
- Otherwise, take a backup immediately before the run.
- Record the image tag and schema revision at the start of the run.
- Use a fresh Mailpit mailbox view for the run.
- Keep the confirmation that no real user data is being used.

### 3.2 Required reference data

- At least one active single degree with TFE credits configured.
- At least one active double degree with two active single base degrees.
- At least one knowledge area.
- An active academic year.
- Test accounts with known passwords for the run.

### 3.3 Test accounts

Use distinct accounts so that role rules and notification recipients are unambiguous.

| Login | Role / profile | Purpose |
|---|---|---|
| `stud1` | Student, `GINF` | Primary student requester |
| `stud2` | Student, `GINF` | Competing request and draft rejection |
| `stud3` | Student, `GINF` | Request withdrawal |
| `stud4` | Student, `DDST` | Double-degree visibility and request checks |
| `teacher1` | Teacher, topic owner | Creates topics and decides requests |
| `teacher2` | Teacher, co-advisor | Co-advisor notification and read-only access |
| `external1@example.com` | External person, external advisor | Modality B publication notification; no login |
| `vice` | Vice-dean | Confidentiality decision |
| `clerk` | Clerk plain | Registrar task completion |
| `clerkadmin` | Clerk administrator | Correction-permission checks |
| `admin` | Superuser | Bootstrap, account setup, and high-level inspection |

Where a scenario needs a clean student account, create a new one rather than resetting an account that participated in an earlier scenario.

The Phase 2 fixture overlay adds `coord`, `teacher3`–`teacher7`, and `stud5`,
and may reset fixture credentials. See the [Phase 2 data catalogue](human-verification-fixtures.md)
for the complete account set and the level/scenario ownership.

### 3.4 Session caution

The development stack uses the standard session policy:

- idle timeout: 120 minutes;
- absolute lifetime: 720 minutes;
- activity touch interval: 300 seconds.

For a long run, re-login when prompted. Record a session expiry as an environment observation, not automatically as a workflow defect.

### 3.5 Starting the isolated stack

The repository provides a disposable Compose project for this plan:

```bash
make human-verify-up
```

This recreates the isolated `tfemngr-hv` project from empty volumes, starts it on:

- application: `http://localhost:8081`;
- Mailpit: `http://localhost:8026`.

The HV stack deliberately skips the normal development seed, so profiles such as `elena.bosch` and the seed teachers/students are not present. It creates only the minimum reference data plus the human-verification accounts.

Use:

```bash
make human-verify-continue   # start the existing HV stack without resetting data
make human-verify-accounts   # print accounts, shared password, and MFA secrets
make human-verify-fixture    # re-run the idempotent fixture on the existing stack
make human-verify-logs       # follow API and worker logs
make human-verify-down       # stop the HV stack, keeping its volumes
make human-verify-reset      # alias for a fresh human-verify-up run
```

The shared account password is:

```text
test-0000-ppp
```

All accounts in section 3.3 use that password. `admin` and `clerkadmin` require MFA; `make human-verify-accounts` prints their dev-only TOTP secrets and provisioning URIs. `external1@example.com` is the external advisor and has no account.

The fixture creates `GINF` and `GTIC` as active single degrees and `DDST` as a double degree with both as bases. `human-verify-up` is the clean-start command: it removes only the `tfemngr-hv` project volumes before starting. `human-verify-fixture` is safe to rerun, but repairs fixture credentials and reference data without deleting topics, requests, or theses already created during a run. Use `human-verify-reset` when you want the same clean-start behaviour explicitly.

**Phase 2 overlay.** `human-verify-up` and `human-verify-fixture` load the Phase 1
fixture only. They do not create Phase 2 terms, calls, rooms, slots, theses, or
appointments. Apply the Phase 2 P2.9 overlay separately:

```bash
make human-verify-fixtures FIXTURE_SCENARIO=ordinary-single
```

All Phase 2 scenarios are implemented, including `clerk-review`, the former
optional extensions, and both issue-window probes. See the
[Phase 2 data catalogue](human-verification-fixtures.md).

## 4. Run isolation and evidence

### 4.1 Run naming

Use a single run prefix in all titles and notes, for example:

```text
HV-2026-11-06-01
```

Apply it to topic titles, request notes where available, and account notes so that Mailpit and audit records are easy to find.

### 4.2 Evidence to record

For each scenario capture:

- scenario ID and timestamp;
- actor account and role;
- topic, request, thesis, or task title/ID;
- expected result;
- observed result;
- screenshot or short recording for UI differences;
- Mailpit recipient, subject, and body excerpt for notification checks;
- HTTP status and request ID when an error appears;
- whether refresh, logout/login, or browser back changed the result.

### 4.3 Suggested evidence table

| Scenario | Actor | Entity | Expected | Observed | Evidence | Result |
|---|---|---|---|---|---|---|
| H-01 |  |  |  |  |  |  |

### 4.4 Interpreting notifications

Use Mailpit (`http://localhost:8026`) and filter by recipient. Verify:

- the actor does not receive an email for their own action;
- each affected non-actor receives one relevant email;
- the message names the topic and the user-facing role correctly;
- the message states the next action or state change;
- Catalan and English wording is complete;
- the registrar rejection includes both the structured reason and the clerk’s details;
- publication emails to co-advisors and external advisors use “Ofertat a les titulacions” and name the advisor or tutor;
- no duplicate email is produced by a repeated refresh or duplicate request.

## 5. Scenario matrix

| ID | Priority | Scenario | Main roles | Indicative duration |
|---|---|---|---|---|
| H-01 | Required | Login, role landing, navigation, and logout | All roles | 10 min |
| H-02 | Required | Draft topic, edit, publish, and co-advisor notice | `teacher1`, `teacher2`, `stud1` | 15 min |
| H-03 | Required | Confidentiality request, approval, and publication | `teacher1`, `vice`, `stud1` | 20 min |
| H-04 | Required | Single-degree happy path through registrar inscription | `stud1`, `teacher1`, `clerk` | 25 min |
| H-05 | Required | Competing requests and assignment consequences | `stud1`, `stud2`, `teacher1` | 15 min |
| H-06 | Required | Student rejects the draft thesis | `stud1`, `stud2`, `teacher1`, `teacher2` | 20 min |
| H-07 | Required | Student withdraws a pending request | `stud3`, `teacher1` | 10 min |
| H-08 | Required | Registrar rejects the inscription | `stud2`, `teacher1`, `teacher2`, `clerk`, `clerkadmin` | 25 min |
| H-09 | Important | Modality A co-advisor and modality B external advisor | `teacher1`, `teacher2`, `external1` | 20 min |
| H-10 | Important | Double-degree visibility and offering rules | `stud4`, `stud1`, `teacher1` | 15 min |
| H-11 | Required | Authorization and read-only access | `stud1`, `teacher2`, `vice`, `clerk`, `clerkadmin` | 15 min |
| H-12 | Required | UI state, terminology, refresh, and stale actions | All accounts | 15 min |
| H-13 | Required | Oversight views and contact-email privacy | `stud1`, `teacher1`, `vice`, `clerk` | 20 min |

The **required critical path** is H-01, H-04, H-05, H-06, H-07, H-08, H-11, and H-12. It should take about 90–120 minutes after setup. The full matrix is about 3–4 hours.

These H-scenarios cover Phase 1 through registrar inscription and oversight;
they do not cover Phase 2 committees or scheduling. Those walks are separate
P2.9 scenarios in the [Phase 2 data catalogue](human-verification-fixtures.md).

## 6. Detailed scenarios

### H-01 — Login, role landing, navigation, and logout

**Purpose:** Confirm that each role reaches the correct workspace and that an expired or missing session does not look like a business error.

**Steps**

1. Sign in as `stud1`, `teacher1`, `teacher2`, `vice`, `clerk`, `clerkadmin`, and `admin` in separate browser profiles or after signing out each time.
2. Confirm each account lands on the expected home or workspace.
3. Confirm the navigation entries match the role.
4. Open a page directly by URL that the role should not access.
5. Log out and confirm protected pages return to login.
6. Optionally clear the session cookie and refresh a protected page.

**Expected**

- No teacher-only or administrator navigation appears for students.
- A forbidden direct URL shows a permission response or returns to login, not a broken page.
- Missing or expired authentication redirects to login with a clear message, not a data or workflow error.
- Logout ends access and a back-button reload does not restore the previous private view.
- Browser console and network tab show no unexpected 500 responses.

### H-02 — Draft topic, edit, publish, and co-advisor notice

**Purpose:** Verify the publication boundary and the co-advisor notification timing.

**Steps**

1. Sign in as `teacher1`.
2. Create a modality A topic for the active single degree, with `teacher2` as co-advisor.
3. Keep the topic in draft. Confirm `stud1` does not see it in the published catalogue.
4. Confirm `teacher2` has no publication email yet.
5. Edit the title and abstract while the topic is draft.
6. Publish the topic.
7. Check the topic status badge and the student catalogue.
8. Check Mailpit for `teacher2`.
9. Confirm `teacher1` does not receive a self-confirmation email.

**Expected**

- The draft is private and editable.
- The status is shown as **Published / Publicat**, not “Open”.
- `stud1` sees the topic after publication, with the correct degree and confidentiality state.
- `teacher2` receives one publication email after publication, with topic title, advisor name, and offered degrees.
- The email uses **“Ofertat a les titulacions”** and does not call the state “open”.
- `teacher1` receives no co-advisor-style self-email.

### H-03 — Confidentiality request, approval, and publication

**Purpose:** Verify the vice-dean gate and its effect on publication.

**Steps**

1. As `teacher1`, create a topic for the single degree and submit a confidentiality request with a valid reason and written justification.
2. Attempt to publish the topic before `vice` decides.
3. Sign in as `stud1` and confirm the topic is not available in the published catalogue.
4. As `vice`, open the confidentiality queue and review the request.
5. Approve it.
6. Confirm the topic is published and its confidentiality status is visible to `stud1`.
7. Create a second topic, request confidentiality, and reject it as `vice`.
8. Confirm the second topic returns to draft. If `teacher1` publishes it now, confirm it is treated as a normal non-confidential topic; a new request is required if confidentiality is still wanted.
9. Edit an approved topic and confirm the prior confidentiality approval is invalidated and requires a new decision.

**Expected**

- A pending confidentiality request blocks publication.
- The vice-dean sees the reason and written justification.
- Approval publishes the topic; rejection returns it to draft.
- A rejected confidentiality request does not automatically block a later non-confidential publication; a new confidentiality request is required if restriction is still wanted.
- Students see the approved confidentiality state before requesting.
- Approved confidentiality is labeled **Confidential / Confidencial**, not **Approved / Aprovat**, in topic tables and previews.
- The topic shows the embargo window (**Embargo: 24 months / Embargament: 24 mesos**) until a defence end date exists.
- A substantive edit after approval requires a new decision.
- The actor in each decision receives no self-email.

### H-04 — Single-degree happy path through registrar inscription

**Purpose:** Verify the core transition from request to inscription.

**Steps**

1. As `teacher1`, publish a modality A single-degree topic.
2. As `stud1`, request the topic.
3. Confirm `stud1` home shows the pending request state and the catalogue no longer offers another active request.
4. As `teacher1`, accept `stud1`’s request.
5. Open the resulting draft thesis as `teacher1` and then as `stud1`.
6. Confirm the advisor/tutor acceptance is already populated without `teacher1` performing a second acceptance.
7. As `stud1`, accept the agreement.
8. Confirm the status changes to pending inscription and the student home no longer shows **Review agreement**.
9. As `clerk`, complete the registrar task with a valid academic year and external reference.
10. Confirm the final status is **Inscribed** for the student and owner.
11. Check the relevant Mailpit messages.

**Expected**

- Request acceptance creates the draft thesis and records the owner acceptance at thesis creation time.
- The advisor page does not show the advisor acceptance as “Not accepted”.
- The student is the only party who performs a separate agreement acceptance.
- After student acceptance, status is pending Registrar’s Office and the home action disappears.
- The registrar confirmation produces the inscribed state and notifications to the student and owner, excluding the clerk actor.
- The thesis page shows the abstract in its metadata block and, after confirmation, the inscription date and academic record reference.
- The topic remains assigned to the inscribed thesis.
- The student cannot request another topic while the thesis is active.

### H-05 — Competing requests and assignment consequences

**Purpose:** Verify that accepting one student does not destroy other requests.

**Steps**

1. Prepare a published topic.
2. As `stud1` and `stud2`, both submit a request.
3. As `teacher1`, accept `stud1`’s request.
4. Check `stud2`’s request list and Mailpit.
5. Check the teacher request inbox.
6. Attempt to accept `stud2` while the topic is assigned to `stud1`.

**Expected**

- `stud1`’s request is accepted and the topic becomes assigned.
- `stud2`’s request is **Closed** with reason **topic assigned to another student**, not left pending.
- `stud2` receives one “topic assigned to another student” email that says the request is closed so they can apply elsewhere.
- The teacher inbox shows `stud2`’s request as closed and does not offer an Accept action.
- A direct attempt to accept `stud2` fails with a clear conflict, not a server error.
- No duplicate email is sent by refreshing the page.

### H-06 — Student rejects the draft thesis

**Purpose:** Verify the draft-rejection path and the same-topic block.

**Steps**

1. Continue from H-05 with `stud1` holding the draft thesis and `stud2`’s request closed.
2. As `stud1`, open the thesis and choose **Reject thesis**.
3. Confirm the success state, the topic state, and the request state.
4. Try to request the same topic again as `stud1`.
5. Check `stud2`’s request and Mailpit.
6. As `stud2`, request the topic again; it should reactivate the same request.
7. As `teacher1`, accept `stud2`’s pending request.
8. Confirm a new draft thesis is created for `stud2`.
9. Check the draft-rejection notification received by `teacher1`.

**Expected**

- The draft thesis is deleted from the active workflow.
- `stud1`’s request is marked **Rejected**, not deleted.
- The topic is **Published / Publicat** again.
- `stud2`’s request is still closed but `stud2` receives one “topic available again” email and can reapply.
- Reapplying reactivates the same request row as **Pending**, and the owner can accept it.
- `stud1` cannot request the same topic again; the catalogue shows an already-requested state and the request button is unavailable.
- The topic owner (`teacher1`) receives the draft-rejection notification; the student actor receives no self-email.
- The new thesis for `stud2` has its own owner acceptance at creation time.

### H-07 — Student withdraws a pending request

**Purpose:** Verify that a student can abandon a request before the owner decides.

**Steps**

1. Use a clean student `stud3` or a fresh eligible account.
2. Publish a new topic as `teacher1`.
3. As `stud3`, request the topic.
4. Before `teacher1` accepts or rejects, open **My requests** and choose **Withdraw request**.
5. Confirm the request status and the owner notification.
6. Try to request the same topic again.
7. Request a different published topic.

**Expected**

- The request becomes **Cancelled**.
- The owner receives one withdrawal notification; the student receives no self-email.
- The student can browse published topics again.
- The same topic remains unavailable for a new request.
- A different topic can be requested successfully.
- No stale “Back to topics” or active-request redirect remains.

### H-08 — Registrar rejects the inscription

**Purpose:** Verify the most consequential terminal outcome.

**Steps**

1. Continue with the thesis created for `stud2` in H-06, or create a new student and accepted thesis.
2. Ensure the topic has a co-advisor, and if possible repeat once with a modality B external advisor.
3. As `stud2`, accept the agreement.
4. As `clerk`, complete the registrar task with outcome **Rejected**, a structured reason, and detailed notes.
5. Check the topic, request, thesis, and registrar task states.
6. Check Mailpit for the student, owner, co-advisor, and external advisor.
7. Sign in as `clerkadmin` and inspect the failed task.
8. As `teacher1`, confirm that the returned request can be accepted again and that previously interested students may reapply.
9. As the student, confirm the request can be withdrawn if still pending.

**Expected**

- The thesis disappears from the active thesis workflow.
- The topic returns to **Published / Publicat**.
- The former accepted request returns to **Pending**; all requests are retained.
- The failed registrar task remains visible with its reason and notes, but the thesis is shown as removed from the active workflow.
- The admin clerk home and registrar console offer no in-place correction action for this removed thesis; the failed task remains read-only history.
- The student home and request row link to the cancelled thesis, which shows the rejection reason, registrar notes, reference, and date.
- The advisor/tutor and co-advisor can open the same cancelled thesis and see the rejection trace.
- The student, advisor/tutor, co-advisor, and external advisor each receive one rejection email containing the structured reason and clerk details.
- Previously interested students receive one “topic available again” email and can reapply.
- The clerk actor receives no self-email.
- The owner can accept the pending request again or another pending request.
- The student can withdraw the pending request.

### H-09 — Modality A co-advisor and modality B external advisor

**Purpose:** Verify supervisor-specific publication and notification rules.

**Steps**

1. As `teacher1`, create a modality A topic with `teacher2` as internal co-advisor.
2. Create a modality B topic with `external1` as external advisor.
3. Confirm the system rejects combining an internal and external co-advisor.
4. Confirm modality B rejects a co-advisor, and modality A rejects an external advisor.
5. Keep both topics in draft and inspect Mailpit.
6. Publish both.
7. Inspect the co-advisor and external-advisor emails.
8. Sign in as `teacher2` and confirm read-only topic access.
9. Confirm `external1` has no login.

**Expected**

- Neither `teacher2` nor `external1` receives an assignment email while the topic is draft.
- Each receives one publication email after publication.
- The co-advisor email names the advisor and offered degrees.
- The external-advisor email names the tutor and offered degrees.
- Both use **“Ofertat a les titulacions”**.
- `teacher2` can view but cannot edit, publish, disable, or decide requests.
- `external1` has no account and no application access.

### H-10 — Double-degree visibility and offering rules

**Purpose:** Verify that DDST is first-class and that base-degree students cannot see DDST topics.

**Steps**

1. As `teacher1`, create a topic offered to the configured double degree.
2. Publish it.
3. Sign in as `stud4` (double-degree student) and confirm visibility.
4. Sign in as `stud1` (single/base-degree student) and confirm non-visibility.
5. Attempt to configure a topic with both a double degree and a single degree.
6. Confirm the double-degree topic can use any active teacher as co-advisor, including a teacher who teaches neither base degree.

**Expected**

- The DDST student sees and can request the topic.
- A base-degree student does not see it.
- A double-degree topic cannot mix single degrees alongside the double degree.
- Only the double-degree offering is visible to the DDST student.
- Base-degree supervisor rules are enforced.
- The displayed degree codes are correct.

### H-11 — Authorization and read-only access

**Purpose:** Verify object-level access, not just navigation hiding.

**Steps**

1. As `teacher2`, open the co-advised topic and thesis.
2. Attempt to edit, publish, disable, accept/reject requests, or change the thesis.
3. As `stud1`, attempt to open teacher-only pages or call a teacher action by direct URL.
4. As `vice`, confirm only confidentiality responsibilities are available for Phase 1.
5. As `clerk`, confirm registrar task access and that user administration is unavailable.
6. As `clerkadmin`, confirm the additional correction/permission surface differs from `clerk`.

**Expected**

- Read-only users see no mutation controls and direct attempts are rejected.
- Students cannot see other students’ requests or private draft content.
- The vice-dean cannot perform teacher lifecycle actions unless separately authorized.
- Clerk-role differences are visible and enforced.
- Error copy is user-facing and does not expose raw internal authorization details as the primary message.

### H-12 — UI state, terminology, refresh, and stale actions

**Purpose:** Verify that completed actions are reflected consistently and that the agreed terminology is used.

**Steps**

1. Check the following labels in both English and Catalan:
   - **Published / Publicat**;
   - **Ofertes de projecte** and **Ofertes** in the Catalan student and teacher catalogues;
   - **Ofertat a les titulacions**;
   - student, advisor, and tutor acceptance states;
   - **Review agreement** / **Revisar l’acord**.
2. After each state-changing action, refresh the page and use browser back.
3. Confirm that completed actions do not remain available:
   - review agreement after acceptance;
   - withdraw request after withdrawal;
   - accept request while the topic is assigned;
   - any correction action after registrar rejection.
4. Confirm that the student home shows the correct task or context for:
   - no thesis;
   - pending request;
   - draft agreement;
   - pending Registrar’s Office confirmation;
   - inscribed thesis;
   - withdrawn, rejected, cancelled, or removed assignment.
5. Confirm that a completed action does not leave a stale success/error message after navigation.

**Expected**

- Terminology is consistent across tables, drawers, empty states, home cards, and emails.
- No generic “Not accepted” appears where a specific pending acceptance label is required.
- Refresh and browser back do not resurrect impossible actions.
- Home cards match the current state after a page reload.
- Status badges and filters agree with the entity state.

### H-13 — Oversight views and contact-email privacy

**Purpose:** Verify the read-only school-wide views and the counterpart email rule.

**Steps**

1. As `teacher1`, open **TFE overview** and inspect the topics table.
2. Confirm published and assigned topics appear, drafts and confidentiality-pending topics do not, and no edit or decision actions are offered.
3. Confirm an approved confidential topic shows its metadata, **Confidential**, and the embargo window.
4. Confirm no contact-email column or `mailto:` link appears in the overview.
5. Sign in as `vice`, open **TFE overview**, and switch to **Theses**.
6. Confirm current theses show student, degree, status, supervision, inscription state, and confidentiality; cancelled tombstones are absent.
7. Confirm **My topics** and the separate **Confidentiality** page still show only the vice-dean’s own working context and queue.
8. As `stud1`, open a published topic and confirm the advisor/tutor, co-advisor, and external-advisor emails are `mailto:` links.
9. As `teacher1`, open the request inbox and confirm the requester email is a `mailto:` link.
10. Open the thesis as a supervisor or operational reader and confirm supervisor and student emails; as the student owner, confirm the student email is not repeated.

**Expected**

- Overview tables are read-only and never expose a bulk email directory.
- Plain teachers see the school-wide topic landscape but not all theses.
- Vice-dean oversight is separate from personal topics and from the confidentiality queue.
- Counterpart emails are available exactly where a private follow-up is needed.
- Confidential titles and metadata follow the agreed overview rule, without exposing internal justification.

## 7. Notification verification matrix

Use this matrix as a cross-check after the scenarios. It supplements, but does not replace, the per-scenario Mailpit checks.

| Event | Recipient | Must include | Must not happen |
|---|---|---|---|
| Co-advisor assigned, topic still draft | Co-advisor | Nothing | No email before publication |
| External advisor assigned, topic still draft | External advisor | Nothing | No email before publication |
| Topic published with co-advisor | Co-advisor | Title, advisor, degrees, “Ofertat a les titulacions” | No actor self-email |
| Topic published with external advisor | External advisor | Title, tutor, degrees, “Ofertat a les titulacions” | No actor self-email |
| Request received | Topic owner | Student and topic title | No student self-email |
| Request accepted | Chosen student | Request accepted, draft ready, student acceptance pending | No teacher self-email |
| Request accepted, other requesters | Other pending students | Topic assigned to another student; request closed so they can apply elsewhere | No duplicate emails |
| Assignment fails and topic reopens | Previously interested students | Topic available again; previous request was closed and they may reapply | No email to unrelated students |
| Request rejected | Requesting student | Topic title and rejection | No teacher self-email |
| Request withdrawn | Topic owner | Student and topic title | No student self-email |
| Draft thesis rejected | Topic owner (advisor/tutor) | Draft removed, topic published again, request rejected | No student self-email |
| Agreement completed | Advisor/tutor | Agreement complete; inscription pending | No student self-email |
| Registrar confirms | Student and owner | Inscription confirmed | No clerk self-email |
| Registrar rejects | Student, advisor/tutor, co-advisor, external advisor | Structured reason, clerk details, topic published again; thesis removed | No clerk self-email; no missing supervisor |

## 8. Exit criteria

A run is successful only when all of the following are true:

- all required scenarios H-01, H-04, H-05, H-06, H-07, H-08, H-11, and H-12 pass;
- the selected important scenarios pass or have a recorded, accepted deviation;
- no required notification is missing and no actor receives a self-email;
- no impossible action remains available after refresh;
- no role can reach a forbidden mutation through direct navigation;
- terminology is consistent in English and Catalan;
- every failure has a request ID, screenshot, or Mailpit evidence attached;
- any state that cannot be explained by the current workflow is recorded for data reconciliation rather than silently corrected during the test.

## 9. Failure handling

If a scenario fails:

1. Stop the scenario at the first unexpected state.
2. Record the screen, action, timestamp, account, and request ID.
3. Capture Mailpit and, where needed, the relevant topic/request/thesis identifiers.
4. Do not manually edit the database to make the next scenario pass; create fresh data instead.
5. Classify the failure as:
   - authentication/session;
   - UI copy or navigation;
   - authorization;
   - workflow/state transition;
   - notification;
   - data inconsistency requiring reconciliation.
6. Resume from a clean run or a new set of entities after recording the evidence.

## 10. Follow-up automation

The deterministic scenarios in this plan are good candidates for an on-demand automated workflow suite. In particular:

- API workflow tests for H-04 through H-10;
- notification assertions over the outbox and Mailpit;
- browser tests only for the UI-only checks in H-01, H-11, and H-12.

That automation is deliberately not part of this document. The human plan should remain usable without a code change or a test harness.
