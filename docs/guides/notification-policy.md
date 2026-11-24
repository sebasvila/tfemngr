<div class="revision-legend">

<mark class="revision">New document.</mark> This guide records the workflow-email notification policy adopted on 2026-11-04. It applies to every future notification template and trigger.

<mark class="revision">Revised 2026-11-05: co-advisor and external-advisor notices wait until the topic is published; other requesters are told when a topic is assigned; the topic owner's agreement acceptance is recorded automatically when the request is accepted.</mark>

<mark class="revision">Revised 2026-11-07: assignment now closes competing requests so those students can apply elsewhere; failed assignments reopen the topic and notify the previously interested students that they may reapply.</mark>

<mark class="revision">Revised 2026-11-24: added committee replacement completion notifications for confirmed and unscheduled defences, issue dismissal, issue-linked replacement rejection, and the silent exceptional-rejection case.</mark>

</div>

# Workflow notification policy

## 1. Core rule

> A workflow email is sent only to a person whose state changed or who now has an important next action. It is never sent to the person who performed the action, unless the message is a security/account notice.

A person who clicks **Accept agreement**, **Reject thesis**, **Withdraw request**, **Publish topic**, **Accept request**, **Reject request**, **Decide confidentiality**, or **Record inscription outcome** already receives the result in the interface. Sending that person an email that repeats their own action is noise.

<mark class="revision">Accepting a topic request also records the topic owner's agreement acceptance. The student remains the only party who must accept the draft thesis agreement afterwards.</mark>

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
- External persons never have an account. <mark class="revision">They receive only notifications explicitly designed for them, currently when a modality B topic for which they are the external advisor is published.</mark>
- Security and account messages are outside this workflow policy and must still reach the account owner.

## 4. Event matrix

| Event | Actor | Recipients | Rule |
|---|---|---|---|
| <mark class="revision">Topic created or updated with a co-advisor or external advisor</mark> | Teacher | None | <mark class="revision">Do not notify until the topic is published; assignment alone is not an actionable state change.</mark> |
| <mark class="revision">Topic published with a co-advisor</mark> | Teacher or vice-dean | Co-advisor | <mark class="revision">Tell the co-advisor the topic title, the advisor's name, and the degrees offered; the actor gets no self-confirmation.</mark> |
| <mark class="revision">Topic published with an external advisor</mark> | Teacher or vice-dean | External advisor | <mark class="revision">Tell the external advisor the topic title, the tutor's name, and the degrees offered; the actor gets no self-confirmation.</mark> |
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
| Request accepted | Teacher | Student | <mark class="revision">One combined “request accepted; accept the agreement” email; accepting the request also signs the draft thesis agreement for the owner.</mark> |
| <mark class="revision">Request accepted, other pending requesters</mark> | Teacher | <mark class="revision">Other students with pending requests for the same topic</mark> | <mark class="revision">Tell each student that the topic was assigned to another student and their request is closed so they can apply elsewhere.</mark> |
| Request rejected | Teacher | Student | Exclude the actor |
| <mark class="revision">Student withdraws pending request</mark> | Student | Topic owner | <mark class="revision">Tell the owner the student withdrew the request; actor gets no email.</mark> |
| <mark class="revision">Student accepts agreement</mark> | Student | Advisor/tutor | <mark class="revision">“Agreement complete; inscription pending”. This is the only agreement acceptance required from the student, because the owner signed when accepting the request.</mark> |
| <mark class="revision">Student rejects the draft thesis</mark> | Student | Topic owner and previously interested students | <mark class="revision">The thesis is deleted, the accepted request is marked rejected, and the topic is published again. Keeping the rejected request prevents the same student from requesting that topic again. Previously closed competitors are told that the topic is available again and may reapply.</mark> |
| Registrar's Office confirms inscription | Clerk | Student and topic owner | Exclude the actor if they are also one of them |
| <mark class="revision">Registrar's Office rejects inscription</mark> | Clerk | <mark class="revision">Student, advisor/tutor, co-advisor, external advisor, and previously interested students</mark> | <mark class="revision">Include the structured reason and clerk details. The thesis is removed from the active workflow, the topic is published again, and all requests are kept; the accepted request returns to pending. Previously closed competitors are told that the topic is available again and may reapply. Exclude the actor.</mark> |
| Thesis/request cancelled by degree disable | Clerk/system | Student and owner | Exclude the actor |
| Pending request cancelled by topic disable | Teacher/system | Student | Exclude the actor |

## 5. Consolidation rule

Send **at most one workflow email per recipient per state change**.

Examples:

- <mark class="revision">When a teacher accepts a request, the chosen student receives one email covering request acceptance, thesis creation, and the pending student acceptance.</mark>
- <mark class="revision">Other pending requesters each receive one email saying the topic was assigned to another student; no separate cancellation email is needed.</mark>
- Do not send a separate “agreement ready” email when the acceptance email already contains the next action.
- <mark class="revision">When the student accepts the agreement, send only the completion/inscription-pending message to the advisor or tutor. The owner does not perform a second acceptance.</mark>
- <mark class="revision">When the student withdraws a pending request, the topic owner receives one withdrawal notice.</mark>
- <mark class="revision">A registrar rejection sends one message to each thesis actor with the same structured reason and clerk details.</mark>
- <mark class="revision">Do not send a co-advisor or external-advisor email when the topic is created or edited; send one publication notice only when the topic is published.</mark>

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
- <mark class="revision">Dedupe keys remain unique per state transition. Publishing a disabled topic again creates a new publication notice without duplicating the previous one.</mark>
- Retain legacy template keys in the catalogue for already queued outbox rows; removing a template can dead-letter an existing event. Legacy templates must not be used by new triggers.
- All notifications remain transactional outbox entries written in the same transaction as the state change.

## 8. Tests required for future changes

At minimum, tests must prove that:

- the actor does not receive the workflow email;
- the other affected party does;
- system actions still notify the affected people;
- role-queue notifications exclude the actor;
- <mark class="revision">co-advisors and external advisors receive nothing while the topic is draft and one publication notice, including the advisor or tutor name and the degrees offered, when it is published;</mark>
- <mark class="revision">other pending requesters are told when another student is assigned the topic and that their request is closed so they can apply elsewhere;</mark>
- <mark class="revision">previously interested students are told when a failed assignment returns the topic to publication and that they may request it again;</mark>
- <mark class="revision">accepting a request records the owner's thesis agreement acceptance, and the student acceptance completes the agreement;</mark>
- <mark class="revision">student rejection deletes the draft thesis, marks the accepted request rejected, publishes the topic again, and notifies the owner;</mark>
- <mark class="revision">student withdrawal cancels a pending request and notifies the owner;</mark>
- <mark class="revision">registrar rejection notifies every thesis actor with the reason and clerk details;</mark>
- consolidation does not send two emails for the same state change.
