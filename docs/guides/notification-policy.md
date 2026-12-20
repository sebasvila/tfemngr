<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 5 | 2026-12-20 | Added Phase 3 submission, review/approval, dossier, expiry, and reminder recipients/templates, dedupe/consolidation rules, and tests. | — |
| 4 | 2026-11-24 | Added committee replacement completion notifications for confirmed and unscheduled defences, issue dismissal, issue-linked replacement rejection, and the silent exceptional-rejection case. | — |
| 3 | 2026-11-07 | Assignment closes competing requests; failed assignments reopen the topic and notify previously interested students. | — |
| 2 | 2026-11-05 | Co-advisor/external-advisor notices wait until publication; request acceptance records owner agreement acceptance; other requesters are told when topic assigned. | — |
| 1 | 2026-11-04 | New document. Recorded the workflow-email notification policy. | — |

# Workflow notification policy

## 1. Core rule

> A workflow email is sent only to a person whose state changed or who now has an important next action. It is never sent to the person who performed the action, unless the message is a security/account notice.

A person who clicks **Accept agreement**, **Reject thesis**, **Withdraw request**, **Publish topic**, **Accept request**, **Reject request**, **Decide confidentiality**, or **Record inscription outcome** already receives the result in the interface. Sending that person an email that repeats their own action is noise.

Accepting a topic request also records the topic owner's agreement acceptance. The student remains the only party who must accept the draft thesis agreement afterwards.

The audit trail always records the actor. Notification suppression does not hide the action or weaken authorization.

## 2. Notification categories

| Category | Purpose | Send? |
|---|---|---|
| **Action required** | The recipient must decide, accept, review, correct, or otherwise act. | Yes |
| **State changed** | The recipient's request, thesis, or topic changed state and they need to know. | Yes, if they are not the actor |
| **Self-confirmation** | “You successfully did X.” | No; the UI confirms it |
| **Security/account** | Password reset, activation, MFA, access changes. | Always to the account owner, even when self-initiated |
| **System action** | Inactivity, automatic expiry, cascade from a degree disable. | Notify affected people; there is no actor to suppress |

## 3. Recipient rules

- Resolve recipients to a canonical **person**, not merely an email or role.
- A person with several roles or profiles receives one notification for the event.
- If the recipient person is the actor person, skip the email.
- For role queues such as vice-deans, exclude the actor before enqueueing.
- System-initiated work has no actor and follows normal recipient rules.
- External persons never have an account. They receive only notifications explicitly designed for them, currently when a modality B topic for which they are the external advisor is published.
- Security and account messages are outside this workflow policy and must still reach the account owner.

## 4. Event matrix

| Event | Actor | Recipients | Rule |
|---|---|---|---|
| Topic created or updated with a co-advisor or external advisor | Teacher | None | Do not notify until the topic is published; assignment alone is not an actionable state change. |
| Topic published with a co-advisor | Teacher or vice-dean | Co-advisor | Tell the co-advisor the topic title, the advisor's name, and the degrees offered; the actor gets no self-confirmation. |
| Topic published with an external advisor | Teacher or vice-dean | External advisor | Tell the external advisor the topic title, the tutor's name, and the degrees offered; the actor gets no self-confirmation. |
| Topic returned to draft by teacher | Teacher | None | Self-confirmation; no email |
| Topic returned by inactivity or degree disable | System/clerk | Owner teacher | Notify, excluding the actor |
| Confidentiality requested | Teacher | Vice-deans | Exclude the actor if they are also a vice-dean |
| Confidentiality decided | Vice-dean | Topic owner | Exclude the actor if they are the owner |
| Committee issue accepted | Vice-dean | None | Acceptance itself is silent; replacement completion or rejection is the meaningful event |
| Committee replacement completed, confirmed appointment | Vice-dean or clerk administrator | Replaced member, new committee, internal supervisors | Exclude the actor; use `defence-committee-replacement` |
| Committee replacement completed, pre-scheduling | Vice-dean or clerk administrator | Replaced member, new committee, internal supervisors | Exclude the actor; use the unscheduled committee-change template with no date, time, or room |
| Committee replacement completed, provisional successor | Vice-dean or clerk administrator | None at replacement time | Later confirmation uses the P2.6 confirmed set |
| Issue-linked replacement rejected | Clerk administrator | Reporting teacher | State that the replacement could not be completed; no separate rejection reason is required |
| Committee issue dismissed directly | Vice-dean | Reporting teacher | Include the optional reason; use neutral dismissal copy otherwise |
| Exceptional replacement rejected | Clerk administrator | None | Nothing changed |
| Topic request received | Student | Topic owner | Exclude the actor if they are the owner |
| Request accepted | Teacher | Student | One combined “request accepted; accept the agreement” email; accepting the request also signs the draft thesis agreement for the owner. |
| Request accepted, other pending requesters | Teacher | Other students with pending requests for the same topic | Tell each student that the topic was assigned to another student and their request is closed so they can apply elsewhere. |
| Request rejected | Teacher | Student | Exclude the actor |
| Student withdraws pending request | Student | Topic owner | Tell the owner the student withdrew the request; actor gets no email. |
| Student accepts agreement | Student | Advisor/tutor | “Agreement complete; inscription pending”. This is the only agreement acceptance required from the student, because the owner signed when accepting the request. |
| Student rejects the draft thesis | Student | Topic owner and previously interested students | The thesis is deleted, the accepted request is marked rejected, and the topic is published again. Keeping the rejected request prevents the same student from requesting that topic again. Previously closed competitors are told that the topic is available again and may reapply. |
| Registrar's Office confirms inscription | Clerk | Student and topic owner | Exclude the actor if they are also one of them |
| Registrar's Office rejects inscription | Clerk | Student, advisor/tutor, co-advisor, external advisor, and previously interested students | Include the structured reason and clerk details. The thesis is removed from the active workflow, the topic is published again, and all requests are kept; the accepted request returns to pending. Previously closed competitors are told that the topic is available again and may reapply. Exclude the actor. |
| Thesis/request cancelled by degree disable | Clerk/system | Student and owner | Exclude the actor |
| Pending request cancelled by topic disable | Teacher/system | Student | Exclude the actor |
| <mark class="revision">Manuscript or revised version submitted</mark> | <mark class="revision">Student</mark> | <mark class="revision">Current internal approver (advisor modality A / tutor modality B)</mark> | <mark class="revision">`submission-submitted`; one per newly committed version; no external advisor; actor-silent; dedupe per version/recipient.</mark> |
| <mark class="revision">Version approved for defence (normal or exceptional)</mark> | <mark class="revision">Current approver or `VICEDEAN`</mark> | <mark class="revision">Student; current active committee members</mark> | <mark class="revision">`submission-approved` to student and `submission-dossier-available` to committee; same path for normal and exceptional; never include checks, evaluation, private notice, or exceptional reason; exclude actor; consolidated per person.</mark> |
| <mark class="revision">Committee becomes active after approval</mark> | <mark class="revision">Clerk/system</mark> | <mark class="revision">New current committee members</mark> | <mark class="revision">`submission-dossier-available`; dedupe per approved version/committee/person; no duplicate if approval already notified; committee replacement uses existing replacement notification instead.</mark> |
| <mark class="revision">Submission deadline expiry (ordinary or additional)</mark> | <mark class="revision">System</mark> | <mark class="revision">Student, current internal approver, current committee members (deduped per person)</mark> | <mark class="revision">One consolidated `submission-deadline-expired` per person including cancelled appointment details; no separate expiry cancellation email; backfill suppresses notifications; no escalation.</mark> |
| <mark class="revision">Student deadline reminder (7d / 2d)</mark> | <mark class="revision">System worker</mark> | <mark class="revision">Student owner</mark> | <mark class="revision">`submission-deadline-reminder`; tightest applicable lead only; dedupe per attempt/deadline/lead; idempotent across restarts.</mark> |
| <mark class="revision">Approver review reminder (5d wait / 2d deadline)</mark> | <mark class="revision">System worker</mark> | <mark class="revision">Current internal approver</mark> | <mark class="revision">`submission-review-reminder`; once per active version/deadline; no external advisor; idempotent across restarts.</mark> |

## 5. Consolidation rule

Send **at most one workflow email per recipient per state change**.

Examples:

- When a teacher accepts a request, the chosen student receives one email covering request acceptance, thesis creation, and the pending student acceptance.
- Other pending requesters each receive one email saying the topic was assigned to another student; no separate cancellation email is needed.
- Do not send a separate “agreement ready” email when the acceptance email already contains the next action.
- When the student accepts the agreement, send only the completion/inscription-pending message to the advisor or tutor. The owner does not perform a second acceptance.
- When the student withdraws a pending request, the topic owner receives one withdrawal notice.
- A registrar rejection sends one message to each thesis actor with the same structured reason and clerk details.
- Do not send a co-advisor or external-advisor email when the topic is created or edited; send one publication notice only when the topic is published.

## 6. Copy rules

Each message should answer:

1. What changed?
2. Why does it affect this recipient?
3. What should they do next?

Use user-facing language. Do not write internal phrases such as “the registrar task was created”; say “the inscription is pending confirmation”. In Catalan, use **director** for an advisor and **tutor** for a tutor, not “assessor” or “aprovador” for these roles.

## 7. Implementation invariants

- Workflow notification helpers accept an `exclude_person_id` derived from the authenticated actor.
- The outbox recipient carries the recipient person ID, so suppression is exact even when a person has several roles.
- Security/account notifications do not use the workflow suppression helper.
- Dedupe keys remain unique per state transition. Publishing a disabled topic again creates a new publication notice without duplicating the previous one.
- Retain legacy template keys in the catalogue for already queued outbox rows; removing a template can dead-letter an existing event. Legacy templates must not be used by new triggers.
- All notifications remain transactional outbox entries written in the same transaction as the state change.
- <mark class="revision">Phase 3 notification hooks run inside the upload, approval, expiry, and committee write transactions; a hook failure rolls back the domain transition. Reminders are derived by a bounded worker from current state and are deduped solely by outbox `dedupe_key`; no reminder table or automatic escalation exists. Expiry sends one consolidated message per canonical person and includes appointment cancellation in that message instead of a separate cancellation email. Phase 3 adds no not-approved, request-changes, or external-advisor submission notification.</mark>

## 8. Tests required for future changes

At minimum, tests must prove that:

- the actor does not receive the workflow email;
- the other affected party does;
- system actions still notify the affected people;
- role-queue notifications exclude the actor;
- co-advisors and external advisors receive nothing while the topic is draft and one publication notice, including the advisor or tutor name and the degrees offered, when it is published;
- other pending requesters are told when another student is assigned the topic and that their request is closed so they can apply elsewhere;
- previously interested students are told when a failed assignment returns the topic to publication and that they may request it again;
- accepting a request records the owner's thesis agreement acceptance, and the student acceptance completes the agreement;
- student rejection deletes the draft thesis, marks the accepted request rejected, publishes the topic again, and notifies the owner;
- student withdrawal cancels a pending request and notifies the owner;
- registrar rejection notifies every thesis actor with the reason and clerk details;
- consolidation does not send two emails for the same state change;
- <mark class="revision">Phase 3 tests in `tests/test_p34_notifications.py` and `tests/test_p34_reminders.py` prove the CA/EN template catalogue, upload/approval/dossier/expiry recipient and dedupe rules, actor-silence for approvers and `VICEDEAN`, committee assignment after approval, consolidated expiry with appointment note and no separate cancellation email, reminder thresholds/lead-time behavior, restart/replay idempotency, backfill suppression, and no email I/O inside transactions.</mark>
