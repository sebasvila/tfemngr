<div class="revision-legend">

<mark class="revision">New document.</mark> This guide records the workflow-email notification policy adopted on 2026-11-04. It applies to every future notification template and trigger.

</div>

# Workflow notification policy

## 1. Core rule

> A workflow email is sent only to a person whose state changed or who now has an important next action. It is never sent to the person who performed the action, unless the message is a security/account notice.

A person who clicks **Accept agreement**, **Open topic**, **Accept request**, **Reject request**, **Decide confidentiality**, or **Record inscription outcome** already receives the result in the interface. Sending that person an email that repeats their own action is noise.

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
- External persons never have an account. They receive only notifications explicitly designed for them, currently assignment as an external advisor.
- Security and account messages are outside this workflow policy and must still reach the account owner.

## 4. Event matrix

| Event | Actor | Recipients | Rule |
|---|---|---|---|
| Topic created or updated with a co-advisor | Teacher | New co-advisor | Notify the appointed internal or external co-advisor; actor gets no email |
| Topic opened | Teacher or vice-dean | Co-advisor | Notify the co-advisor; the actor gets no self-confirmation email |
| Topic returned to draft by teacher | Teacher | None | Self-confirmation; no email |
| Topic returned by inactivity or degree disable | System/clerk | Owner teacher | Notify, excluding the actor |
| Confidentiality requested | Teacher | Vice-deans | Exclude the actor if they are also a vice-dean |
| Confidentiality decided | Vice-dean | Topic owner | Exclude the actor if they are the owner |
| Topic request received | Student | Topic owner | Exclude the actor if they are the owner |
| Request accepted | Teacher | Student | One combined “request accepted; accept the agreement” email; no teacher self-email |
| Request rejected | Teacher | Student | Exclude the actor |
| Student accepts agreement, approver pending | Student | Advisor/tutor | “Student accepted; your acceptance is pending” |
| Advisor or tutor accepts, student pending | Advisor/tutor | Student | Role-specific “director/tutor accepted; your acceptance is pending” |
| Agreement complete | The second acceptor | The other party only | “Agreement complete; inscription pending”; actor gets no email |
| Agreement acceptance withdrawn | Student/advisor/tutor | The other party | Tell the other party that acceptance is pending again; actor gets no email |
| Registrar's Office confirms/rejects | Clerk | Student and topic owner | Exclude the actor if they are also one of them |
| Thesis/request cancelled by degree disable | Clerk/system | Student and owner | Exclude the actor |
| Pending request cancelled by topic disable | Teacher/system | Student | Exclude the actor |
| External advisor assigned | Teacher | External advisor | Keep; the external advisor is not the actor |

## 5. Consolidation rule

Send **at most one workflow email per recipient per state change**.

Examples:

- When a teacher accepts a request, the student receives one email covering request acceptance, thesis creation, and the pending agreement.
- Do not send a separate “agreement ready” email when the acceptance email already contains the next action.
- When the second acceptance completes the agreement, send only the completion/inscription-pending message to the non-actor.
- When the first acceptance is recorded, send only the pending-acceptance message to the counterpart. Do not also send a generic state-change email.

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
- Dedupe keys remain unique per state transition; withdrawal and re-acceptance must be able to send a new notification for the new state.
- Retain legacy template keys in the catalogue for already queued outbox rows; removing a template can dead-letter an existing event. Legacy templates must not be used by new triggers.
- All notifications remain transactional outbox entries written in the same transaction as the state change.

## 8. Tests required for future changes

At minimum, tests must prove that:

- the actor does not receive the workflow email;
- the other affected party does;
- system actions still notify the affected people;
- role-queue notifications exclude the actor;
- co-advisor assignment and topic-opening notifications reach the co-advisor;
- consolidation does not send two emails for the same state change;
- withdrawal and re-acceptance generate the appropriate counterpart notifications.
