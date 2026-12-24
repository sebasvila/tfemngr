"""Application services for thesis topics and confidentiality."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import delete, func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.modules.audit.service import record_audit
from backend.modules.identity.context import Actor, RequestContext
from backend.modules.identity.overview import overview_access
from backend.modules.identity.roles import Permission
from backend.modules.notifications.templates import (
    CO_ADVISOR_TOPIC_OPENED_TEMPLATE,
    CONFIDENTIALITY_APPROVED_TEMPLATE,
    CONFIDENTIALITY_REJECTED_TEMPLATE,
    CONFIDENTIALITY_REQUESTED_TEMPLATE,
    EXTERNAL_ADVISOR_TOPIC_OPENED_TEMPLATE,
)
from backend.modules.notifications.workflow import (
    Recipient,
    notify,
    notify_teacher,
    recipient_for_external,
    recipient_for_teacher,
    vice_dean_recipients,
)
from backend.modules.people import repository as people_repository
from backend.modules.people.models import ExternalPerson, Person, Student, Teacher
from backend.modules.reference import repository as reference_repository
from backend.modules.reference.models import Degree, KnowledgeArea
from backend.modules.registrar import repository as registrar_repository
from backend.modules.registrar.models import RegistrarEvent
from backend.modules.theses import repository as theses_repository
from backend.modules.theses.models import Thesis, ThesisDegree, TopicRequest
from backend.modules.topics import repository
from backend.modules.topics.confidentiality import CONFIDENTIALITY_WINDOWS
from backend.modules.topics.disable import cancel_pending_requests_for_topic
from backend.modules.topics.models import (
    ConfidentialityRequest,
    ThesisTopic,
    ThesisTopicCoadvisor,
    ThesisTopicDegree,
    ThesisTopicExternalAdvisor,
)
from backend.modules.topics.schemas import (
    ConfidentialityDecision,
    ConfidentialityList,
    ConfidentialityRead,
    ConfidentialityRequestCreate,
    OverviewConfidentialityFilter,
    TopicAdvisorGroup,
    TopicAdvisorOption,
    TopicAdvisorOptionList,
    TopicAreaRead,
    TopicCoadvisorRead,
    TopicCreate,
    TopicDegreeRead,
    TopicExternalAdvisorRead,
    TopicFormOptions,
    TopicList,
    TopicOverviewList,
    TopicOverviewRead,
    TopicRead,
    TopicThesisRead,
    TopicUpdate,
)
from backend.platform.db import Database
from backend.platform.problems import (
    conflict as _conflict,
)
from backend.platform.problems import (
    forbidden as _forbidden,
)
from backend.platform.problems import (
    not_found as _not_found,
)
from backend.platform.problems import (
    stale as _stale,
)
from backend.platform.problems import (
    validation as _validation,
)
from backend.shared.domain import (
    ConfidentialityReason,
    ConfidentialityStatus,
    DegreeKind,
    DegreeLevel,
    RecordStatus,
    RegistrarRejectionReason,
    ThesisDegreeKind,
    ThesisModality,
    ThesisStatus,
    ThesisTopicStatus,
)
from backend.shared.text_limits import LINE_MAX_CHARS, PAGE_MAX_CHARS
from backend.shared.time import utc_now


def _clean(value: str, field: str, *, max_length: int) -> str:
    cleaned = value.strip()
    if not cleaned:
        raise _validation(field, "This field is required.")
    if len(cleaned) > max_length:
        raise _validation(field, f"Use at most {max_length} characters.")
    return cleaned


def _area_read(value: KnowledgeArea) -> TopicAreaRead:
    return TopicAreaRead(id=value.id, code=value.code, name=value.name)


def _degree_credits(
    session: Session,
    degree: Degree,
    *,
    bases: dict[str, list[Degree]] | None = None,
) -> int | None:
    if degree.kind != DegreeKind.DOUBLE.value:
        return degree.tfe_credits
    base_degrees = (
        bases.get(degree.id, [])
        if bases is not None
        else reference_repository.base_degrees_for_double_degree(session, degree.id)
    )
    if len(base_degrees) != 2 or any(base.tfe_credits is None for base in base_degrees):
        return None
    return sum(base.tfe_credits or 0 for base in base_degrees)


def _coadvisor_recipient(session: Session, topic_id: str) -> Recipient | None:
    coadvisor, _ = repository.coadvisor_for_topic(session, topic_id)
    if coadvisor is None:
        return None
    if coadvisor.teacher_id is not None:
        return recipient_for_teacher(session, coadvisor.teacher_id)
    if coadvisor.external_person_id is not None:
        return recipient_for_external(session, coadvisor.external_person_id)
    return None


def _topic_owner_name(session: Session, topic: ThesisTopic) -> str:
    owner = session.get(Teacher, topic.owner_teacher_id)
    return owner.person.display_name if owner is not None else topic.owner_teacher_id


def _topic_degrees_text(session: Session, topic: ThesisTopic) -> str:
    return ", ".join(
        f"{degree.code} — {degree.name}" for degree in repository.topic_degrees(session, topic.id)
    )


def _notify_topic_advisors_opened(
    session: Session,
    *,
    topic: ThesisTopic,
    request_id: str | None,
    actor_person_id: str,
) -> None:
    owner_name = _topic_owner_name(session, topic)
    degrees = _topic_degrees_text(session, topic)
    notify(
        session,
        recipient=_coadvisor_recipient(session, topic.id),
        template=CO_ADVISOR_TOPIC_OPENED_TEMPLATE,
        variables={"title": topic.title, "advisor": owner_name, "degrees": degrees},
        dedupe_key=f"coadvisor-topic-opened:{topic.id}:{topic.version}",
        aggregate_type="thesis_topic",
        aggregate_id=topic.id,
        request_id=request_id,
        exclude_person_id=actor_person_id,
    )
    if topic.modality != ThesisModality.B.value:
        return
    external = repository.external_advisor_for_topic(session, topic.id)
    if external is None:
        return
    notify(
        session,
        recipient=recipient_for_external(session, external.id),
        template=EXTERNAL_ADVISOR_TOPIC_OPENED_TEMPLATE,
        variables={"title": topic.title, "tutor": owner_name, "degrees": degrees},
        dedupe_key=f"external-advisor-topic-opened:{topic.id}:{topic.version}",
        aggregate_type="thesis_topic",
        aggregate_id=topic.id,
        request_id=request_id,
        exclude_person_id=actor_person_id,
    )


def _confidentiality_read(
    value: ConfidentialityRequest,
    *,
    topic_title: str,
    owner_name: str,
    owner_short_name: str,
) -> ConfidentialityRead:
    status = ConfidentialityStatus(value.status)
    return ConfidentialityRead(
        id=value.id,
        topic_id=value.topic_id,
        topic_title=topic_title,
        owner_name=owner_name,
        owner_short_name=owner_short_name,
        reason=ConfidentialityReason(value.reason),
        justification=value.justification,
        status=status,
        window_months=value.window_months,
        decision_note=value.decision_note,
        decided_at=value.decided_at,
        version=value.version,
        created_at=value.created_at,
        updated_at=value.updated_at,
    )


@dataclass(frozen=True)
class TopicReadContext:
    """Batched data used to project one or many topics."""

    owners: dict[str, Teacher]
    areas: dict[str, KnowledgeArea]
    coadvisors: dict[str, tuple[ThesisTopicCoadvisor, Teacher | ExternalPerson]]
    external_advisors: dict[str, ExternalPerson]
    confidentiality: dict[str, ConfidentialityRequest]
    degrees: dict[str, list[Degree]]
    degree_bases: dict[str, list[Degree]]
    latest_theses: dict[str, Thesis]
    active_theses: dict[str, Thesis]
    accepted_requests: dict[str, TopicRequest]
    students: dict[str, Student]
    thesis_degrees: dict[str, list[ThesisDegree]]
    confirmations: dict[str, RegistrarEvent]
    rejections: dict[str, RegistrarEvent]


class TopicService:
    """Topic lifecycle, ownership, and confidentiality decisions."""

    def __init__(self, database: Database) -> None:
        self.database = database

    def _require(self, actor: Actor, permission: Permission) -> None:
        if permission not in actor.permissions:
            raise _forbidden("You do not have permission to perform this action.")

    def _teacher(self, session: Session, actor: Actor) -> Teacher:
        teacher = repository.teacher_for_person(session, actor.user.person_id)
        if teacher is None or teacher.status != RecordStatus.ACTIVE.value:
            raise _forbidden("An active Teacher profile is required.")
        return teacher

    def _topic(
        self,
        session: Session,
        topic_id: str,
        *,
        write: bool,
        actor: Actor,
    ) -> ThesisTopic:
        topic = repository.get_topic(session, topic_id)
        if topic is None:
            raise _not_found("The topic does not exist.")
        if write and not actor.is_superuser:
            teacher = repository.teacher_for_person(session, actor.user.person_id)
            if teacher is None or topic.owner_teacher_id != teacher.id:
                raise _forbidden("Only the topic owner may change this topic.")
        return topic

    def _read_context(
        self,
        session: Session,
        topics: list[ThesisTopic],
    ) -> TopicReadContext:
        """Load all related topic records in a fixed number of queries."""

        topic_ids = [topic.id for topic in topics]
        owner_ids = [topic.owner_teacher_id for topic in topics]
        area_ids = [topic.main_area_id for topic in topics]
        area_ids.extend(
            topic.secondary_area_id for topic in topics if topic.secondary_area_id is not None
        )
        degrees = repository.topic_degrees_for_topics(session, topic_ids)
        double_degree_ids = [
            degree.id
            for values in degrees.values()
            for degree in values
            if degree.kind == DegreeKind.DOUBLE.value
        ]
        latest_theses = theses_repository.latest_theses_for_topics(session, topic_ids)
        active_theses = theses_repository.active_theses_for_topics(session, topic_ids)
        accepted_requests = theses_repository.accepted_requests_for_topics(session, topic_ids)
        thesis_ids = [thesis.id for thesis in latest_theses.values()]
        student_ids = [thesis.student_id for thesis in latest_theses.values()]
        student_ids.extend(request.student_id for request in accepted_requests.values())
        return TopicReadContext(
            owners=people_repository.teachers_by_ids(session, owner_ids),
            areas=reference_repository.areas_by_ids(session, area_ids),
            coadvisors=repository.coadvisors_for_topics(session, topic_ids),
            external_advisors=repository.external_advisors_for_topics(session, topic_ids),
            confidentiality=repository.confidentiality_for_topics(session, topic_ids),
            degrees=degrees,
            degree_bases=reference_repository.base_degrees_for_double_degrees(
                session,
                double_degree_ids,
            ),
            latest_theses=latest_theses,
            active_theses=active_theses,
            accepted_requests=accepted_requests,
            students=people_repository.students_by_ids(session, student_ids),
            thesis_degrees=theses_repository.thesis_degrees_for_theses(session, thesis_ids),
            confirmations=registrar_repository.latest_confirmations_for_theses(
                session,
                thesis_ids,
            ),
            rejections=registrar_repository.latest_rejections_for_theses(
                session,
                thesis_ids,
            ),
        )

    def _read(
        self,
        session: Session,
        topic: ThesisTopic,
        context: TopicReadContext | None = None,
    ) -> TopicRead:
        context = context or self._read_context(session, [topic])
        owner = context.owners.get(topic.owner_teacher_id)
        owner_name = owner.person.display_name if owner is not None else topic.owner_teacher_id
        owner_email = owner.person.email if owner is not None else ""
        main_area = context.areas.get(topic.main_area_id)
        secondary = (
            context.areas.get(topic.secondary_area_id)
            if topic.secondary_area_id is not None
            else None
        )
        if main_area is None:
            raise _conflict("The topic main area no longer exists.")
        coadvisor_entry = context.coadvisors.get(topic.id)
        coadvisor = None
        if coadvisor_entry is not None:
            _, coadvisor_person = coadvisor_entry
            if isinstance(coadvisor_person, Teacher):
                display_name = coadvisor_person.person.display_name
                organisation = None
                teacher_id = coadvisor_person.id
                external_id = None
            else:
                display_name = coadvisor_person.person.display_name
                organisation = coadvisor_person.organisation
                teacher_id = None
                external_id = coadvisor_person.id
            coadvisor = TopicCoadvisorRead(
                teacher_id=teacher_id,
                external_person_id=external_id,
                display_name=display_name,
                short_name=coadvisor_person.person.short_name,
                organisation=organisation,
                email=coadvisor_person.person.email,
            )
        external = context.external_advisors.get(topic.id)
        external_read = None
        if external is not None:
            external_read = TopicExternalAdvisorRead(
                external_person_id=external.id,
                display_name=external.person.display_name,
                short_name=external.person.short_name,
                organisation=external.organisation,
                email=external.person.email,
            )
        confidentiality = context.confidentiality.get(topic.id)
        return TopicRead(
            id=topic.id,
            owner_teacher_id=topic.owner_teacher_id,
            owner_name=owner_name,
            owner_short_name=(
                owner.person.short_name if owner is not None else topic.owner_teacher_id
            ),
            owner_email=owner_email,
            title=topic.title,
            abstract=topic.abstract,
            modality=ThesisModality(topic.modality),
            status=ThesisTopicStatus(topic.status),
            main_area=_area_read(main_area),
            secondary_area=_area_read(secondary) if secondary is not None else None,
            degrees=[
                TopicDegreeRead(
                    id=degree.id,
                    code=degree.code,
                    name=degree.name,
                    level=DegreeLevel(degree.level),
                    kind=DegreeKind(degree.kind),
                    tfe_credits=_degree_credits(
                        session,
                        degree,
                        bases=context.degree_bases,
                    ),
                )
                for degree in context.degrees.get(topic.id, [])
            ],
            coadvisor=coadvisor,
            external_advisor=external_read,
            confidentiality=(
                _confidentiality_read(
                    confidentiality,
                    topic_title=topic.title,
                    owner_name=owner_name,
                    owner_short_name=(owner.person.short_name if owner is not None else owner_name),
                )
                if confidentiality is not None
                else None
            ),
            last_interest_at=topic.last_interest_at,
            thesis=self._topic_thesis(topic, context),
            version=topic.version,
            created_at=topic.created_at,
            updated_at=topic.updated_at,
        )

    def _topic_thesis(
        self,
        topic: ThesisTopic,
        context: TopicReadContext,
    ) -> TopicThesisRead | None:
        """Describe the thesis created from the topic, if any."""

        thesis = context.latest_theses.get(topic.id)
        if thesis is None:
            return None
        rejection = (
            context.rejections.get(thesis.id)
            if thesis.status == ThesisStatus.CANCELLED.value
            else None
        )
        confirmation = context.confirmations.get(thesis.id)
        student = context.students.get(thesis.student_id)
        degree_rows = context.thesis_degrees.get(thesis.id, [])
        primary_degree = next(
            (row for row in degree_rows if row.kind == ThesisDegreeKind.PRIMARY.value),
            None,
        )
        return TopicThesisRead(
            id=thesis.id,
            student_name=(
                student.person.display_name if student is not None else thesis.student_id
            ),
            student_short_name=(
                student.person.short_name if student is not None else thesis.student_id
            ),
            degree_codes=[row.code for row in degree_rows],
            primary_degree_code=(primary_degree.code if primary_degree is not None else None),
            status=ThesisStatus(thesis.status),
            registrar_reference=thesis.registrar_reference,
            registrar_confirmed_at=(
                confirmation.applied_at or confirmation.created_at
                if confirmation is not None
                else None
            ),
            registrar_rejection_reason=(
                RegistrarRejectionReason(rejection.rejection_reason)
                if rejection is not None and rejection.rejection_reason is not None
                else None
            ),
            registrar_rejected_at=(
                rejection.applied_at or rejection.created_at if rejection is not None else None
            ),
        )

    def _validate_degrees(
        self,
        session: Session,
        *,
        teacher: Teacher,
        degree_ids: list[str],
    ) -> list[Degree]:
        unique_ids = list(dict.fromkeys(degree_ids))
        if not unique_ids:
            raise _validation("degree_ids", "Select at least one degree.")
        degrees: list[Degree] = []
        for degree_id in unique_ids:
            degree = reference_repository.get_degree(session, degree_id)
            if degree is None:
                raise _validation("degree_ids", "One or more degrees do not exist.")
            if degree.status != RecordStatus.ACTIVE.value:
                raise _validation("degree_ids", "Select active degrees only.")
            degrees.append(degree)

        double_degrees = [degree for degree in degrees if degree.kind == DegreeKind.DOUBLE.value]
        teacher_degree_ids = set(
            people_repository.degree_ids_for_teachers(session, [teacher.id]).get(teacher.id, [])
        )
        if double_degrees:
            if len(degrees) != 1:
                raise _validation(
                    "degree_ids",
                    "A double-degree topic must be offered to exactly one double degree.",
                )
            bases = reference_repository.base_degrees_for_double_degree(
                session, double_degrees[0].id
            )
            if len(bases) != 2 or any(
                base.status != RecordStatus.ACTIVE.value
                or base.kind != DegreeKind.SINGLE.value
                or base.tfe_credits is None
                for base in bases
            ):
                raise _validation(
                    "degree_ids",
                    "The double degree must have two active, configured single base degrees.",
                )
            if not teacher_degree_ids.intersection({base.id for base in bases}):
                raise _validation(
                    "degree_ids",
                    "The teacher must teach in at least one base degree.",
                )
            return degrees

        for degree in degrees:
            if degree.id not in teacher_degree_ids:
                raise _validation(
                    "degree_ids",
                    f"The teacher does not teach degree {degree.code}.",
                )
            if degree.tfe_credits is None:
                raise _validation(
                    "degree_ids",
                    f"Degree {degree.code} needs TFE credits before it can be offered.",
                )
        return degrees

    def _validate_areas(
        self,
        session: Session,
        *,
        main_area_id: str,
        secondary_area_id: str | None,
    ) -> tuple[KnowledgeArea, KnowledgeArea | None]:
        main = reference_repository.get_knowledge_area(session, main_area_id)
        if main is None or main.status != RecordStatus.ACTIVE.value:
            raise _validation("main_area_id", "Select an active main knowledge area.")
        secondary = None
        if secondary_area_id is not None:
            secondary = reference_repository.get_knowledge_area(session, secondary_area_id)
            if secondary is None or secondary.status != RecordStatus.ACTIVE.value:
                raise _validation(
                    "secondary_area_id",
                    "Select an active secondary knowledge area.",
                )
            if secondary.id == main.id:
                raise _validation("secondary_area_id", "Choose a different secondary area.")
        return main, secondary

    def _validate_coadvisor(
        self,
        session: Session,
        *,
        modality: ThesisModality,
        owner: Teacher,
        teacher_id: str | None,
        external_person_id: str | None,
    ) -> None:
        if modality is ThesisModality.B and (teacher_id or external_person_id):
            raise _validation("coadvisor_teacher_id", "Modality B cannot have a co-advisor.")
        if teacher_id and external_person_id:
            raise _validation(
                "coadvisor_teacher_id",
                "Choose one internal or external co-advisor, not both.",
            )
        if teacher_id is not None:
            teacher = session.get(Teacher, teacher_id)
            if teacher is None or teacher.status != RecordStatus.ACTIVE.value:
                raise _validation("coadvisor_teacher_id", "Select an active teacher.")
            if teacher.id == owner.id:
                raise _validation("coadvisor_teacher_id", "The owner cannot be the co-advisor.")
        if external_person_id is not None:
            external = repository.external_person_by_id(session, external_person_id)
            if external is None:
                raise _validation(
                    "coadvisor_external_person_id",
                    "Select an existing external person.",
                )

    def _validate_external_advisor(
        self,
        session: Session,
        *,
        modality: ThesisModality,
        external_person_id: str | None,
    ) -> None:
        if modality is ThesisModality.A and external_person_id is not None:
            raise _validation(
                "external_advisor_id",
                "Modality A cannot have an external advisor.",
            )
        if external_person_id is not None:
            external = repository.external_person_by_id(session, external_person_id)
            if external is None:
                raise _validation(
                    "external_advisor_id",
                    "Select an existing external person.",
                )

    def _validate_topic(
        self,
        session: Session,
        *,
        actor: Actor,
        teacher: Teacher,
        title: str,
        abstract: str,
        modality: ThesisModality,
        main_area_id: str,
        secondary_area_id: str | None,
        degree_ids: list[str],
        coadvisor_teacher_id: str | None,
        coadvisor_external_person_id: str | None,
        external_advisor_id: str | None,
    ) -> tuple[list[Degree], KnowledgeArea, KnowledgeArea | None]:
        del actor
        _clean(title, "title", max_length=LINE_MAX_CHARS)
        _clean(abstract, "abstract", max_length=PAGE_MAX_CHARS)
        main, secondary = self._validate_areas(
            session,
            main_area_id=main_area_id,
            secondary_area_id=secondary_area_id,
        )
        degrees = self._validate_degrees(
            session,
            teacher=teacher,
            degree_ids=degree_ids,
        )
        self._validate_coadvisor(
            session,
            modality=modality,
            owner=teacher,
            teacher_id=coadvisor_teacher_id,
            external_person_id=coadvisor_external_person_id,
        )
        self._validate_external_advisor(
            session,
            modality=modality,
            external_person_id=external_advisor_id,
        )
        return degrees, main, secondary

    def _replace_relations(
        self,
        session: Session,
        *,
        topic: ThesisTopic,
        degree_ids: list[str],
        coadvisor_teacher_id: str | None,
        coadvisor_external_person_id: str | None,
        external_advisor_id: str | None,
    ) -> None:
        session.execute(delete(ThesisTopicDegree).where(ThesisTopicDegree.topic_id == topic.id))
        session.execute(
            delete(ThesisTopicCoadvisor).where(ThesisTopicCoadvisor.topic_id == topic.id)
        )
        session.execute(
            delete(ThesisTopicExternalAdvisor).where(
                ThesisTopicExternalAdvisor.topic_id == topic.id
            )
        )
        for degree_id in list(dict.fromkeys(degree_ids)):
            session.add(ThesisTopicDegree(topic_id=topic.id, degree_id=degree_id))
        if coadvisor_teacher_id is not None or coadvisor_external_person_id is not None:
            session.add(
                ThesisTopicCoadvisor(
                    topic_id=topic.id,
                    teacher_id=coadvisor_teacher_id,
                    external_person_id=coadvisor_external_person_id,
                )
            )
        if external_advisor_id is not None:
            session.add(
                ThesisTopicExternalAdvisor(
                    topic_id=topic.id,
                    external_person_id=external_advisor_id,
                )
            )

    def _open_topic(self, session: Session, topic: ThesisTopic) -> None:
        degrees = repository.topic_degrees(session, topic.id)
        if not degrees:
            raise _validation("degree_ids", "The topic has no offered degrees.")
        for degree in degrees:
            if degree.status != RecordStatus.ACTIVE.value:
                raise _validation("degree_ids", "All offered degrees must be active.")
            if degree.kind == DegreeKind.DOUBLE.value:
                bases = reference_repository.base_degrees_for_double_degree(session, degree.id)
                if len(bases) != 2 or any(
                    base.status != RecordStatus.ACTIVE.value for base in bases
                ):
                    raise _validation(
                        "degree_ids",
                        "Both base degrees of a double degree must be active.",
                    )
        if topic.modality == ThesisModality.B.value:
            external = repository.external_advisor_for_topic(session, topic.id)
            if external is None:
                raise _validation(
                    "external_advisor_id",
                    "A modality B topic needs an external advisor before publishing.",
                )
        confidentiality = repository.confidentiality_for_topic(session, topic.id)
        if (
            confidentiality is not None
            and confidentiality.status == ConfidentialityStatus.PENDING.value
        ):
            raise _validation(
                "confidentiality",
                "The confidentiality request is awaiting a vice-dean decision.",
            )
        topic.status = ThesisTopicStatus.OPEN.value
        topic.last_interest_at = utc_now()

    def create_topic(
        self,
        actor: Actor,
        payload: TopicCreate,
        context: RequestContext,
    ) -> TopicRead:
        self._require(actor, Permission.TOPIC_WRITE)
        try:
            with self.database.write_session() as session:
                teacher = self._teacher(session, actor)
                degrees, main, secondary = self._validate_topic(
                    session,
                    actor=actor,
                    teacher=teacher,
                    title=payload.title,
                    abstract=payload.abstract,
                    modality=payload.modality,
                    main_area_id=payload.main_area_id,
                    secondary_area_id=payload.secondary_area_id,
                    degree_ids=payload.degree_ids,
                    coadvisor_teacher_id=payload.coadvisor_teacher_id,
                    coadvisor_external_person_id=payload.coadvisor_external_person_id,
                    external_advisor_id=payload.external_advisor_id,
                )
                del main, secondary
                topic = ThesisTopic(
                    owner_teacher_id=teacher.id,
                    title=_clean(payload.title, "title", max_length=LINE_MAX_CHARS),
                    abstract=_clean(payload.abstract, "abstract", max_length=PAGE_MAX_CHARS),
                    modality=payload.modality.value,
                    main_area_id=payload.main_area_id,
                    secondary_area_id=payload.secondary_area_id,
                    status=ThesisTopicStatus.DRAFT.value,
                )
                session.add(topic)
                session.flush()
                self._replace_relations(
                    session,
                    topic=topic,
                    degree_ids=[degree.id for degree in degrees],
                    coadvisor_teacher_id=payload.coadvisor_teacher_id,
                    coadvisor_external_person_id=payload.coadvisor_external_person_id,
                    external_advisor_id=payload.external_advisor_id,
                )
                session.flush()
                record_audit(
                    session,
                    action="topics.topic.created",
                    entity_type="thesis_topic",
                    entity_id=topic.id,
                    actor_user_id=actor.user_id,
                    request_id=context.request_id,
                    ip_address=context.ip_address,
                    after={"title": topic.title, "modality": topic.modality},
                )
                return self._read(session, topic)
        except IntegrityError as exc:
            raise _conflict("The topic could not be created.") from exc

    def list_topics(
        self,
        actor: Actor,
        *,
        search: str | None,
        status: ThesisTopicStatus | None,
        assigned: bool | None = None,
        limit: int,
        offset: int,
    ) -> TopicList:
        self._require(actor, Permission.TOPIC_READ)
        with self.database.read_session() as session:
            teacher_id = None
            degree_id = None
            requested_status = status
            elevated = any(role.value in {"CLERK_ADMIN", "CLERK_PLAIN"} for role in actor.roles)
            if not actor.is_superuser and not elevated:
                teacher = repository.teacher_for_person(session, actor.user.person_id)
                if teacher is not None:
                    teacher_id = teacher.id
                elif any(role.value == "STUDENT" for role in actor.roles):
                    student = repository.student_for_person(session, actor.user.person_id)
                    if student is None or student.status != RecordStatus.ACTIVE.value:
                        raise _forbidden("An active Student profile is required.")
                    degree = reference_repository.get_degree(session, student.degree_id)
                    if degree is None or degree.status != RecordStatus.ACTIVE.value:
                        raise _forbidden("The student's degree is not active.")
                    degree_id = student.degree_id
                    requested_status = ThesisTopicStatus.OPEN
                else:
                    raise _forbidden("An active Teacher or Student profile is required.")
            rows, total = repository.list_topics(
                session,
                teacher_id=teacher_id,
                status=requested_status,
                degree_id=degree_id,
                assigned=assigned,
                search=search,
                limit=limit,
                offset=offset,
            )
            context = self._read_context(session, rows)
            status_counts = repository.topic_status_counts(
                session,
                teacher_id=teacher_id,
                degree_id=degree_id,
            )
            return TopicList(
                items=[self._read(session, row, context) for row in rows],
                total=total,
                limit=limit,
                offset=offset,
                status_counts=status_counts,
            )

    def list_overview(
        self,
        actor: Actor,
        *,
        search: str | None,
        degree_code: str | None = None,
        confidentiality_filter: OverviewConfidentialityFilter | None = None,
        limit: int,
        offset: int,
    ) -> TopicOverviewList:
        """Read the open-topic overview for oversight readers and coordinators."""

        self._require(actor, Permission.TOPIC_READ)
        access = overview_access(actor)
        if access is None:
            raise _forbidden("The TFE overview is not available for this account.")
        degree_ids = None if access.all_records else access.degree_ids
        with self.database.read_session() as session:
            rows, total = repository.list_overview_topics(
                session,
                statuses=[ThesisTopicStatus.OPEN],
                search=search,
                degree_code=degree_code,
                confidentiality=(
                    confidentiality_filter.value if confidentiality_filter is not None else None
                ),
                degree_ids=degree_ids,
                limit=limit,
                offset=offset,
            )
            degree_options = repository.list_overview_topic_degree_codes(
                session,
                statuses=[ThesisTopicStatus.OPEN],
                degree_ids=degree_ids,
            )
            topic_ids = [topic.id for topic in rows]
            owners = people_repository.teachers_by_ids(
                session,
                [topic.owner_teacher_id for topic in rows],
            )
            degrees = repository.topic_degrees_for_topics(session, topic_ids)
            confidentiality = repository.confidentiality_for_topics(session, topic_ids)
            coadvisors = repository.coadvisors_for_topics(session, topic_ids)
            external_advisors = repository.external_advisors_for_topics(session, topic_ids)
            area_ids = [topic.main_area_id for topic in rows]
            area_ids.extend(
                topic.secondary_area_id for topic in rows if topic.secondary_area_id is not None
            )
            areas = reference_repository.areas_by_ids(session, area_ids)
            items: list[TopicOverviewRead] = []
            for topic in rows:
                owner = owners.get(topic.owner_teacher_id)
                request = confidentiality.get(topic.id)
                main_area = areas.get(topic.main_area_id)
                if main_area is None:
                    raise _conflict("The topic main area no longer exists.")
                secondary_area = (
                    areas.get(topic.secondary_area_id)
                    if topic.secondary_area_id is not None
                    else None
                )
                coadvisor = None
                coadvisor_entry = coadvisors.get(topic.id)
                if coadvisor_entry is not None:
                    _, coadvisor_person = coadvisor_entry
                    if isinstance(coadvisor_person, Teacher):
                        coadvisor = TopicCoadvisorRead(
                            teacher_id=coadvisor_person.id,
                            external_person_id=None,
                            display_name=coadvisor_person.person.display_name,
                            short_name=coadvisor_person.person.short_name,
                            organisation=None,
                            email=coadvisor_person.person.email,
                        )
                    else:
                        coadvisor = TopicCoadvisorRead(
                            teacher_id=None,
                            external_person_id=coadvisor_person.id,
                            display_name=coadvisor_person.person.display_name,
                            short_name=coadvisor_person.person.short_name,
                            organisation=coadvisor_person.organisation,
                            email=coadvisor_person.person.email,
                        )
                external = external_advisors.get(topic.id)
                external_advisor = (
                    TopicExternalAdvisorRead(
                        external_person_id=external.id,
                        display_name=external.person.display_name,
                        short_name=external.person.short_name,
                        organisation=external.organisation,
                        email=external.person.email,
                    )
                    if external is not None
                    else None
                )
                items.append(
                    TopicOverviewRead(
                        id=topic.id,
                        title=topic.title,
                        abstract=topic.abstract,
                        owner_name=(
                            owner.person.display_name
                            if owner is not None
                            else topic.owner_teacher_id
                        ),
                        owner_short_name=(
                            owner.person.short_name if owner is not None else topic.owner_teacher_id
                        ),
                        modality=ThesisModality(topic.modality),
                        main_area=_area_read(main_area),
                        secondary_area=(
                            _area_read(secondary_area) if secondary_area is not None else None
                        ),
                        degree_codes=[degree.code for degree in degrees.get(topic.id, [])],
                        coadvisor=coadvisor,
                        external_advisor=external_advisor,
                        confidentiality_status=(
                            ConfidentialityStatus(request.status) if request is not None else None
                        ),
                        embargo_months=(request.window_months if request is not None else None),
                    )
                )
            return TopicOverviewList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
                degrees=degree_options,
            )

    def form_options(self, actor: Actor) -> TopicFormOptions:
        self._require(actor, Permission.TOPIC_WRITE)
        with self.database.read_session() as session:
            teacher = self._teacher(session, actor)
            teacher_degree_ids = set(
                people_repository.degree_ids_for_teachers(session, [teacher.id]).get(teacher.id, [])
            )
            all_degrees = list(
                session.scalars(
                    select(Degree)
                    .where(Degree.status == RecordStatus.ACTIVE.value)
                    .order_by(Degree.name, Degree.code)
                ).all()
            )
            allowed_degrees: list[Degree] = []
            for degree in all_degrees:
                if degree.kind == DegreeKind.SINGLE.value:
                    if degree.id in teacher_degree_ids:
                        allowed_degrees.append(degree)
                else:
                    bases = reference_repository.base_degrees_for_double_degree(session, degree.id)
                    if any(base.id in teacher_degree_ids for base in bases):
                        allowed_degrees.append(degree)
            areas = list(
                session.scalars(
                    select(KnowledgeArea)
                    .where(KnowledgeArea.status == RecordStatus.ACTIVE.value)
                    .order_by(KnowledgeArea.name, KnowledgeArea.code)
                ).all()
            )
            return TopicFormOptions(
                current_teacher_id=teacher.id,
                degrees=[
                    TopicDegreeRead(
                        id=degree.id,
                        code=degree.code,
                        name=degree.name,
                        level=DegreeLevel(degree.level),
                        kind=DegreeKind(degree.kind),
                        tfe_credits=_degree_credits(session, degree),
                    )
                    for degree in allowed_degrees
                ],
                areas=[TopicAreaRead(id=area.id, code=area.code, name=area.name) for area in areas],
            )

    def advisor_options(
        self,
        actor: Actor,
        *,
        group: TopicAdvisorGroup,
        search: str | None,
        limit: int,
        offset: int,
    ) -> TopicAdvisorOptionList:
        self._require(actor, Permission.TOPIC_WRITE)
        with self.database.read_session() as session:
            teacher = self._teacher(session, actor)
            pattern = f"%{search.strip()}%" if search and search.strip() else None
            name_expr = func.trim(Person.first_name + " " + Person.last_name)
            if group is TopicAdvisorGroup.TEACHER:
                conditions = [
                    Teacher.status == RecordStatus.ACTIVE.value,
                    Teacher.id != teacher.id,
                ]
                if pattern is not None:
                    conditions.append(
                        or_(
                            Person.first_name.ilike(pattern),
                            Person.last_name.ilike(pattern),
                            Person.email.ilike(pattern),
                            name_expr.ilike(pattern),
                        )
                    )
                base = (
                    select(Teacher).join(Person, Person.id == Teacher.person_id).where(*conditions)
                )
                count_base = (
                    select(func.count())
                    .select_from(Teacher)
                    .join(Person, Person.id == Teacher.person_id)
                    .where(*conditions)
                )
                total = int(session.scalar(count_base) or 0)
                rows = list(
                    session.scalars(
                        base.order_by(
                            Person.last_name,
                            Person.first_name,
                            Person.email,
                            Teacher.id,
                        )
                        .limit(limit)
                        .offset(offset)
                    ).all()
                )
                degree_map = people_repository.degree_ids_for_teachers(
                    session, [row.id for row in rows]
                )
                items = [
                    TopicAdvisorOption(
                        id=row.id,
                        display_name=row.person.display_name,
                        email=row.person.email,
                        organisation=None,
                        degree_ids=degree_map.get(row.id, []),
                    )
                    for row in rows
                ]
                return TopicAdvisorOptionList(
                    items=items,
                    total=total,
                    limit=limit,
                    offset=offset,
                )

            conditions = [ExternalPerson.status == RecordStatus.ACTIVE.value]
            if pattern is not None:
                conditions.append(
                    or_(
                        Person.first_name.ilike(pattern),
                        Person.last_name.ilike(pattern),
                        Person.email.ilike(pattern),
                        ExternalPerson.organisation.ilike(pattern),
                        name_expr.ilike(pattern),
                    )
                )
            external_base = (
                select(ExternalPerson)
                .join(Person, Person.id == ExternalPerson.person_id)
                .where(*conditions)
            )
            external_count_base = (
                select(func.count())
                .select_from(ExternalPerson)
                .join(Person, Person.id == ExternalPerson.person_id)
                .where(*conditions)
            )
            external_total = int(session.scalar(external_count_base) or 0)
            external_rows = list(
                session.scalars(
                    external_base.order_by(
                        ExternalPerson.organisation,
                        Person.last_name,
                        Person.first_name,
                        Person.email,
                        ExternalPerson.id,
                    )
                    .limit(limit)
                    .offset(offset)
                ).all()
            )
            external_items = [
                TopicAdvisorOption(
                    id=row.id,
                    display_name=row.person.display_name,
                    email=row.person.email,
                    organisation=row.organisation,
                    degree_ids=[],
                )
                for row in external_rows
            ]
            return TopicAdvisorOptionList(
                items=external_items,
                total=external_total,
                limit=limit,
                offset=offset,
            )

    def get_topic(self, actor: Actor, topic_id: str) -> TopicRead:
        self._require(actor, Permission.TOPIC_READ)
        with self.database.read_session() as session:
            topic = self._topic(session, topic_id, write=False, actor=actor)
            if not actor.is_superuser:
                elevated = any(
                    role.value in {"VICEDEAN", "CLERK_ADMIN", "CLERK_PLAIN"} for role in actor.roles
                )
                teacher = repository.teacher_for_person(session, actor.user.person_id)
                if not elevated and teacher is not None:
                    coadvisor, _ = repository.coadvisor_for_topic(session, topic.id)
                    if topic.owner_teacher_id != teacher.id and not (
                        coadvisor is not None and coadvisor.teacher_id == teacher.id
                    ):
                        raise _forbidden("You cannot read this topic.")
                elif not elevated:
                    student = repository.student_for_person(session, actor.user.person_id)
                    if student is None or student.status != RecordStatus.ACTIVE.value:
                        raise _forbidden("You cannot read this topic.")
                    catalogue_access = (
                        topic.status == ThesisTopicStatus.OPEN.value
                        and student.degree_id in repository.topic_degree_ids(session, topic.id)
                    )
                    request_access = theses_repository.student_has_request_for_topic(
                        session,
                        student_id=student.id,
                        topic_id=topic.id,
                    )
                    if not catalogue_access and not request_access:
                        raise _forbidden("You cannot read this topic.")
            return self._read(session, topic)

    def update_topic(
        self,
        actor: Actor,
        *,
        topic_id: str,
        payload: TopicUpdate,
        context: RequestContext,
    ) -> TopicRead:
        self._require(actor, Permission.TOPIC_WRITE)
        with self.database.write_session() as session:
            topic = self._topic(session, topic_id, write=True, actor=actor)
            if topic.version != payload.version:
                raise _stale()
            if topic.status != ThesisTopicStatus.DRAFT.value:
                raise _conflict("Only DRAFT topics can be edited.")
            teacher = self._teacher(session, actor)
            changes = payload.model_dump(exclude_unset=True, exclude={"version"})
            current_degrees = repository.topic_degree_ids(session, topic.id)
            degree_ids = changes.get("degree_ids", current_degrees)
            modality = ThesisModality(changes.get("modality", topic.modality))
            title = changes.get("title", topic.title)
            abstract = changes.get("abstract", topic.abstract)
            main_area_id = changes.get("main_area_id", topic.main_area_id)
            secondary_area_id = changes.get("secondary_area_id", topic.secondary_area_id)
            coadvisor_row, _ = repository.coadvisor_for_topic(session, topic.id)
            coadvisor_teacher_id = changes.get(
                "coadvisor_teacher_id",
                coadvisor_row.teacher_id if coadvisor_row is not None else None,
            )
            coadvisor_external_person_id = changes.get(
                "coadvisor_external_person_id",
                coadvisor_row.external_person_id if coadvisor_row is not None else None,
            )
            external = repository.external_advisor_for_topic(session, topic.id)
            external_advisor_id = changes.get(
                "external_advisor_id",
                external.id if external is not None else None,
            )
            degrees, _, _ = self._validate_topic(
                session,
                actor=actor,
                teacher=teacher,
                title=title,
                abstract=abstract,
                modality=modality,
                main_area_id=main_area_id,
                secondary_area_id=secondary_area_id,
                degree_ids=degree_ids,
                coadvisor_teacher_id=coadvisor_teacher_id,
                coadvisor_external_person_id=coadvisor_external_person_id,
                external_advisor_id=external_advisor_id,
            )
            confidentiality = repository.confidentiality_for_topic(session, topic.id)
            if confidentiality is not None:
                confidentiality.status = ConfidentialityStatus.WITHDRAWN.value
                confidentiality.decided_by_user_id = None
                confidentiality.decided_at = None
                confidentiality.decision_note = None
            topic.title = _clean(title, "title", max_length=LINE_MAX_CHARS)
            topic.abstract = _clean(abstract, "abstract", max_length=PAGE_MAX_CHARS)
            topic.modality = modality.value
            topic.main_area_id = main_area_id
            topic.secondary_area_id = secondary_area_id
            topic.status = ThesisTopicStatus.DRAFT.value
            self._replace_relations(
                session,
                topic=topic,
                degree_ids=[degree.id for degree in degrees],
                coadvisor_teacher_id=coadvisor_teacher_id,
                coadvisor_external_person_id=coadvisor_external_person_id,
                external_advisor_id=external_advisor_id,
            )
            topic.updated_at = utc_now()
            session.flush()
            record_audit(
                session,
                action="topics.topic.updated",
                entity_type="thesis_topic",
                entity_id=topic.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"title": topic.title, "status": topic.status},
            )
            return self._read(session, topic)

    def open_topic(
        self,
        actor: Actor,
        *,
        topic_id: str,
        context: RequestContext,
    ) -> TopicRead:
        self._require(actor, Permission.TOPIC_WRITE)
        with self.database.write_session() as session:
            topic = self._topic(session, topic_id, write=True, actor=actor)
            if topic.status == ThesisTopicStatus.OPEN.value:
                return self._read(session, topic)
            if topic.status != ThesisTopicStatus.DRAFT.value:
                raise _conflict("Only a DRAFT topic can be published.")
            self._open_topic(session, topic)
            session.flush()
            _notify_topic_advisors_opened(
                session,
                topic=topic,
                request_id=context.request_id,
                actor_person_id=actor.user.person_id,
            )
            record_audit(
                session,
                action="topics.topic.opened",
                entity_type="thesis_topic",
                entity_id=topic.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"status": topic.status},
            )
            return self._read(session, topic)

    def disable_topic(
        self,
        actor: Actor,
        *,
        topic_id: str,
        context: RequestContext,
    ) -> TopicRead:
        self._require(actor, Permission.TOPIC_WRITE)
        with self.database.write_session() as session:
            topic = self._topic(session, topic_id, write=True, actor=actor)
            if topic.status == ThesisTopicStatus.ASSIGNED.value:
                raise _conflict("An assigned topic cannot be disabled.")
            topic.status = ThesisTopicStatus.DRAFT.value
            confidentiality = repository.confidentiality_for_topic(session, topic.id)
            if confidentiality is not None and confidentiality.status in {
                ConfidentialityStatus.PENDING.value,
                ConfidentialityStatus.APPROVED.value,
            }:
                confidentiality.status = ConfidentialityStatus.WITHDRAWN.value
            cancel_pending_requests_for_topic(
                session,
                topic_id=topic.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                reason="topic_disabled",
            )
            topic.updated_at = utc_now()
            session.flush()
            record_audit(
                session,
                action="topics.topic.disabled",
                entity_type="thesis_topic",
                entity_id=topic.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"status": topic.status},
            )
            return self._read(session, topic)

    def request_confidentiality(
        self,
        actor: Actor,
        *,
        topic_id: str,
        payload: ConfidentialityRequestCreate,
        context: RequestContext,
    ) -> TopicRead:
        self._require(actor, Permission.CONFIDENTIALITY_REQUEST)
        with self.database.write_session() as session:
            topic = self._topic(session, topic_id, write=True, actor=actor)
            if topic.status != ThesisTopicStatus.DRAFT.value:
                raise _conflict("Confidentiality can be requested only while the topic is DRAFT.")
            request = repository.confidentiality_for_topic(session, topic.id)
            if request is not None and request.status == ConfidentialityStatus.APPROVED.value:
                raise _conflict("This topic already has an approved confidentiality decision.")
            window_months = CONFIDENTIALITY_WINDOWS[payload.reason]
            if request is None:
                request = ConfidentialityRequest(
                    topic_id=topic.id,
                    reason=payload.reason.value,
                    justification=payload.justification.strip(),
                    window_months=window_months,
                    requested_by_user_id=actor.user_id,
                )
                session.add(request)
            else:
                request.reason = payload.reason.value
                request.justification = payload.justification.strip()
                request.window_months = window_months
                request.status = ConfidentialityStatus.PENDING.value
                request.requested_by_user_id = actor.user_id
                request.decided_by_user_id = None
                request.decided_at = None
                request.decision_note = None
            topic.status = ThesisTopicStatus.CONFIDENTIALITY_APPROVAL.value
            topic.updated_at = utc_now()
            session.flush()
            record_audit(
                session,
                action="topics.confidentiality.requested",
                entity_type="confidentiality_request",
                entity_id=request.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"reason": request.reason, "status": request.status},
            )
            for recipient in vice_dean_recipients(session):
                notify(
                    session,
                    recipient=recipient,
                    template=CONFIDENTIALITY_REQUESTED_TEMPLATE,
                    variables={"title": topic.title},
                    dedupe_key=f"confidentiality-requested:{request.id}:{recipient.email}",
                    aggregate_type="confidentiality_request",
                    aggregate_id=request.id,
                    request_id=context.request_id,
                    exclude_person_id=actor.user.person_id,
                )
            return self._read(session, topic)

    def decide_confidentiality(
        self,
        actor: Actor,
        *,
        request_id: str,
        payload: ConfidentialityDecision,
        context: RequestContext,
    ) -> TopicRead:
        self._require(actor, Permission.CONFIDENTIALITY_DECIDE)
        if payload.decision not in {
            ConfidentialityStatus.APPROVED,
            ConfidentialityStatus.REJECTED,
        }:
            raise _validation("decision", "Choose approved or rejected.")
        with self.database.write_session() as session:
            request = repository.get_confidentiality(session, request_id)
            if request is None:
                raise _not_found("The confidentiality request does not exist.")
            if request.version != payload.version:
                raise _stale()
            if request.status != ConfidentialityStatus.PENDING.value:
                raise _conflict("This confidentiality request is no longer pending.")
            topic = repository.get_topic(session, request.topic_id)
            if topic is None:
                raise _not_found("The topic does not exist.")
            if topic.status != ThesisTopicStatus.CONFIDENTIALITY_APPROVAL.value:
                raise _conflict("The topic is not awaiting confidentiality approval.")
            request.status = payload.decision.value
            request.decided_by_user_id = actor.user_id
            request.decided_at = utc_now()
            request.decision_note = payload.note.strip() if payload.note else None
            if payload.decision is ConfidentialityStatus.APPROVED:
                self._open_topic(session, topic)
            else:
                topic.status = ThesisTopicStatus.DRAFT.value
            topic.updated_at = utc_now()
            session.flush()
            if payload.decision is ConfidentialityStatus.APPROVED:
                _notify_topic_advisors_opened(
                    session,
                    topic=topic,
                    request_id=context.request_id,
                    actor_person_id=actor.user.person_id,
                )
            record_audit(
                session,
                action="topics.confidentiality.decided",
                entity_type="confidentiality_request",
                entity_id=request.id,
                actor_user_id=actor.user_id,
                request_id=context.request_id,
                ip_address=context.ip_address,
                after={"status": request.status, "topic_status": topic.status},
            )
            decision_template = (
                CONFIDENTIALITY_APPROVED_TEMPLATE
                if payload.decision is ConfidentialityStatus.APPROVED
                else CONFIDENTIALITY_REJECTED_TEMPLATE
            )
            notify_teacher(
                session,
                teacher_id=topic.owner_teacher_id,
                template=decision_template,
                variables={"title": topic.title},
                dedupe_key=f"confidentiality-decided:{request.id}:{request.status}",
                aggregate_type="confidentiality_request",
                aggregate_id=request.id,
                request_id=context.request_id,
                exclude_person_id=actor.user.person_id,
            )
            return self._read(session, topic)

    def list_confidentiality(
        self,
        actor: Actor,
        *,
        status: ConfidentialityStatus | None,
        limit: int,
        offset: int,
    ) -> ConfidentialityList:
        self._require(actor, Permission.CONFIDENTIALITY_DECIDE)
        with self.database.read_session() as session:
            rows, total = repository.list_confidentiality_requests(
                session,
                status=status,
                limit=limit,
                offset=offset,
            )
            topic_ids = [row.topic_id for row in rows]
            topics = repository.topics_by_ids(session, topic_ids)
            owners = people_repository.teachers_by_ids(
                session,
                [topic.owner_teacher_id for topic in topics.values() if topic is not None],
            )
            items: list[ConfidentialityRead] = []
            for row in rows:
                topic = topics.get(row.topic_id)
                owner = owners.get(topic.owner_teacher_id) if topic is not None else None
                items.append(
                    _confidentiality_read(
                        row,
                        topic_title=topic.title if topic is not None else "",
                        owner_name=(owner.person.display_name if owner is not None else ""),
                        owner_short_name=(owner.person.short_name if owner is not None else ""),
                    )
                )
            return ConfidentialityList(
                items=items,
                total=total,
                limit=limit,
                offset=offset,
            )
