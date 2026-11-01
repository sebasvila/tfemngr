<div class="revision-legend">

<mark class="revision">New document.</mark> This policy defines co-advisor scope, authority, eligibility, visibility, storage, notification, and committee rules for the Phase 1 topic-to-inscription flow. Later phases extend it explicitly.

</div>

# Co-advisor policy

**Status:** Proposed for Phase 1 approval  
**Scope:** Thesis topics and theses in modality A and modality B

## 1. Cardinality and modality

- Only **modality A** topics and theses may have a co-advisor.
- Modality A has:
  - one teacher **advisor**;
  - zero or one **co-advisor**.
- Modality B has:
  - one teacher **tutor/approver**;
  - one **external advisor**;
  - **no co-advisor**.
- A modality B external advisor is not a co-advisor. The two roles must not be conflated.
- A topic may never have more than one co-advisor.

## 2. Authority

- The advisor is the topic owner and process manager.
- The advisor selects the student, accepts or rejects requests, signs the agreement, and approves the thesis submission.
- Only the topic owner may declare or change the co-advisor.
- The co-advisor is collaborative but does not manage the process.
- The co-advisor must not:
  - accept or reject topic requests;
  - sign the agreement;
  - approve a submission;
  - submit the advisor evaluation;
  - change topic or thesis data;
  - decide confidentiality;
  - act as an approver.
- The co-advisor’s relationship is based on personal agreement with the advisor. The system records the relationship; it does not require a separate co-advisor acceptance step.

## 3. Eligibility and registration

- An internal co-advisor must have an **active Teacher profile**.
- The internal co-advisor does not need to be full-time or teach the topic’s degree.
- An external co-advisor must be an existing **ExternalPerson**.
- The application does not create people from free-text co-advisor entries.
- If an external co-advisor is not registered, the teacher must ask staff to register the ExternalPerson before changing the topic.
- The advisor and co-advisor must be different people.
- A co-advisor cannot be the student.

## 4. Topic and thesis storage

- The co-advisor is declared on the topic.
- Students must see the co-advisor on the topic before requesting it.
- The thesis snapshots the co-advisor from the topic when the thesis is created.
- Changing the co-advisor after the thesis exists is an audited correction, not a silent topic edit.
- The topic keeps the co-advisor until a thesis is created; the thesis retains its snapshot after later topic edits.

## 5. Visibility

### Internal co-advisor

Internal co-advisors may see, read-only:

- topic title, abstract, modality, areas, offered degrees, and status;
- student identity and topic-request/candidate status;
- agreement and inscription status;
- thesis status and publication/confidentiality status;
- important notifications related to the topic/thesis.

Internal co-advisors must not see:

- confidentiality evidence;
- private approver notices;
- advisor evaluation drafts or submitted advisor evaluations;
- private committee material;
- private material of other candidates.

### External co-advisor

External co-advisors:

- have no account and no workspace;
- receive configured email notifications when an email address is recorded;
- do not receive application access, action rights, or confidential evidence.

## 6. Notifications

Internal and external co-advisors receive notifications for important topic/thesis events. Phase 1 covers:

- topic created or updated with a co-advisor;
- topic opened, disabled, or re-enabled;
- topic request received;
- topic request accepted or rejected;
- agreement signed;
- confidentiality decision status;
- thesis inscribed.

Later phases may add enrolment, committee, defence, submission, and result notifications without changing the co-advisor’s authority.

Notifications must not include confidential evidence, private notices, or evaluation content. Internal co-advisors receive in-app and email notifications; external co-advisors receive email only when an address is available.

## 7. Committee exclusion

- A co-advisor is a thesis supervisor and must be excluded from that thesis’s committee.
- This applies to both internal and external co-advisors.

## 8. Invariants

1. Only modality A has a co-advisor.
2. A topic has at most one co-advisor.
3. A co-advisor is either an active Teacher or an existing ExternalPerson.
4. The advisor and co-advisor are distinct.
5. The topic exposes the co-advisor before the student requests it.
6. The thesis snapshots the co-advisor at creation.
7. The co-advisor has no approval, signature, evaluation, decision, or mutation rights.
8. A co-advisor is excluded from the committee.
9. Notifications never expose private evidence, notices, or evaluations.
