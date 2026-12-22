"""Dossier access grant synchronization helpers."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.committees.models import Committee, CommitteeMember
from backend.modules.dossier.models import SubmissionAccessGrant
from backend.modules.enrolment.models import ThesisAttempt
from backend.modules.identity.context import Actor
from backend.modules.identity.roles import Permission, Role
from backend.modules.submissions import lifecycle as submission_lifecycle
from backend.modules.submissions.models import SubmissionVersion
from backend.modules.theses.models import Thesis
from backend.shared.domain import (
    AccessGrantRevocationReason,
    CommitteeStatus,
    SubmissionAccessRoleScope,
    SubmissionStatus,
    SubmissionVersionStatus,
)
from backend.shared.time import as_utc


def active_committee_for_attempt(session: Session, attempt_id: str) -> Committee | None:
    return session.scalar(
        select(Committee).where(
            Committee.attempt_id == attempt_id,
            Committee.status == CommitteeStatus.ACTIVE.value,
        )
    )


def dossier_oversight_scope(
    actor: Actor,
    thesis: Thesis,
) -> SubmissionAccessRoleScope | None:
    """Return the read-only oversight scope available to the actor for a thesis."""

    if Permission.SUBMISSION_DOSSIER_READ not in actor.permissions:
        return None
    if Role.VICEDEAN in actor.roles:
        return SubmissionAccessRoleScope.VICEDEAN_OVERSIGHT
    if Role.DEGREE_COORDINATOR in actor.roles and actor.has_scoped_role(
        Role.DEGREE_COORDINATOR,
        thesis.degree_id,
    ):
        return SubmissionAccessRoleScope.DEGREE_COORDINATOR_OVERSIGHT
    return None


def committee_members(session: Session, committee_id: str) -> list[CommitteeMember]:
    return list(
        session.scalars(
            select(CommitteeMember)
            .where(CommitteeMember.committee_id == committee_id)
            .order_by(CommitteeMember.role, CommitteeMember.teacher_id)
        ).all()
    )


def approved_submission_version(
    session: Session,
    attempt: ThesisAttempt,
) -> tuple[str, SubmissionVersion] | None:
    submission = submission_lifecycle.get_submission_for_attempt(session, attempt.id)
    if submission is None:
        return None
    version = submission_lifecycle.get_approved_version(session, submission.id)
    if version is None and submission.status == SubmissionStatus.LOCKED.value:
        version = session.scalar(
            select(SubmissionVersion).where(
                SubmissionVersion.submission_id == submission.id,
                SubmissionVersion.status == SubmissionVersionStatus.ACTIVE.value,
                SubmissionVersion.approved_at.is_not(None),
            )
        )
    if version is None:
        return None
    return submission.id, version


def active_grant_for_teacher(
    session: Session,
    *,
    version_id: str,
    teacher_id: str,
) -> SubmissionAccessGrant | None:
    return session.scalar(
        select(SubmissionAccessGrant).where(
            SubmissionAccessGrant.submission_version_id == version_id,
            SubmissionAccessGrant.teacher_id == teacher_id,
            SubmissionAccessGrant.revoked_at.is_(None),
        )
    )


def sync_grants_for_committee(
    session: Session,
    *,
    attempt: ThesisAttempt,
    version: SubmissionVersion,
    committee: Committee,
    actor_user_id: str | None,
    at: datetime,
    reason: str,
    request_id: str | None = None,
    ip_address: str | None = None,
    replacement_id: str | None = None,
) -> list[SubmissionAccessGrant]:
    """Create missing active grants for current committee members."""

    granted_at = as_utc(at)
    existing = {
        grant.teacher_id: grant
        for grant in session.scalars(
            select(SubmissionAccessGrant).where(
                SubmissionAccessGrant.submission_version_id == version.id,
                SubmissionAccessGrant.revoked_at.is_(None),
            )
        ).all()
    }
    created: list[SubmissionAccessGrant] = []
    for member in committee_members(session, committee.id):
        if member.teacher_id in existing:
            continue
        grant = SubmissionAccessGrant(
            attempt_id=attempt.id,
            submission_version_id=version.id,
            teacher_id=member.teacher_id,
            source_committee_id=committee.id,
            granted_at=granted_at,
            granted_by_user_id=actor_user_id,
            version=1,
            created_at=granted_at,
            updated_at=granted_at,
        )
        try:
            with session.begin_nested():
                session.add(grant)
                session.flush()
        except IntegrityError:
            concurrent = active_grant_for_teacher(
                session,
                version_id=version.id,
                teacher_id=member.teacher_id,
            )
            if concurrent is None:
                raise
            existing[member.teacher_id] = concurrent
            continue
        existing[member.teacher_id] = grant
        created.append(grant)
        record_audit(
            session,
            action="submission.access_grant.created",
            entity_type="submission_access_grant",
            entity_id=grant.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            ip_address=ip_address,
            after={
                "attempt_id": attempt.id,
                "submission_version_id": version.id,
                "teacher_id": member.teacher_id,
                "source_committee_id": committee.id,
                "reason": reason,
                "replacement_id": replacement_id,
                "granted_at": granted_at,
            },
        )
    return created


def revoke_removed_grants_for_replacement(
    session: Session,
    *,
    attempt: ThesisAttempt,
    version: SubmissionVersion,
    new_committee: Committee,
    old_committee_id: str,
    actor_user_id: str | None,
    at: datetime,
    replacement_id: str,
    request_id: str | None = None,
    ip_address: str | None = None,
) -> list[SubmissionAccessGrant]:
    """Revoke active grants for teachers no longer in the new committee."""

    revoked_at = as_utc(at)
    new_teacher_ids = {member.teacher_id for member in committee_members(session, new_committee.id)}
    revoked: list[SubmissionAccessGrant] = []
    for grant in session.scalars(
        select(SubmissionAccessGrant).where(
            SubmissionAccessGrant.submission_version_id == version.id,
            SubmissionAccessGrant.revoked_at.is_(None),
        )
    ).all():
        if grant.teacher_id in new_teacher_ids:
            continue
        before = {
            "revoked_at": grant.revoked_at,
            "revocation_reason": grant.revocation_reason,
            "teacher_id": grant.teacher_id,
        }
        grant.revoked_at = revoked_at
        grant.revoked_by_user_id = actor_user_id
        grant.revocation_reason = AccessGrantRevocationReason.COMMITTEE_REPLACEMENT.value
        grant.updated_at = revoked_at
        session.flush()
        revoked.append(grant)
        record_audit(
            session,
            action="submission.access_grant.revoked",
            entity_type="submission_access_grant",
            entity_id=grant.id,
            actor_user_id=actor_user_id,
            request_id=request_id,
            ip_address=ip_address,
            before=before,
            after={
                "attempt_id": attempt.id,
                "submission_version_id": version.id,
                "teacher_id": grant.teacher_id,
                "old_committee_id": old_committee_id,
                "new_committee_id": new_committee.id,
                "replacement_id": replacement_id,
                "revoked_at": revoked_at,
                "revocation_reason": grant.revocation_reason,
            },
        )
    return revoked


__all__ = [
    "active_committee_for_attempt",
    "active_grant_for_teacher",
    "approved_submission_version",
    "committee_members",
    "dossier_oversight_scope",
    "revoke_removed_grants_for_replacement",
    "sync_grants_for_committee",
]
