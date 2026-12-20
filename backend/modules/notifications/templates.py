"""Small versioned notification template catalogue.

Phase 0 ships one operational test template in Catalan and English. Later work
packages add domain templates without changing the outbox contract: the event
records a template key and version, and the worker renders it just before send.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

from backend.modules.notifications.contracts import EmailLocale
from backend.platform.mail import EmailMessage
from backend.shared.time import utc_now

TEST_TEMPLATE_KEY = "test-message"
TEST_TEMPLATE_VERSION = 1


class TemplateNotFoundError(LookupError):
    """Raised when an outbox event references an unknown template version."""


@dataclass(frozen=True)
class EmailTemplate:
    """Localized subject and text body for one template version."""

    key: str
    version: int
    subjects: dict[EmailLocale, str]
    bodies: dict[EmailLocale, str]


TEST_MESSAGE_TEMPLATE = EmailTemplate(
    key=TEST_TEMPLATE_KEY,
    version=TEST_TEMPLATE_VERSION,
    subjects={
        EmailLocale.CA: "OficinaTFE — missatge de prova",
        EmailLocale.EN: "OficinaTFE — test message",
    },
    bodies={
        EmailLocale.CA: (
            "Hola,\n\n"
            "Aquest és un missatge de prova de OficinaTFE. Si el rebeu, la cua "
            "transaccional i el treballador de correu funcionen correctament.\n\n"
            "Destinatari: {recipient}\n"
            "Data: {sent_at}"
        ),
        EmailLocale.EN: (
            "Hello,\n\n"
            "This is a test message from OficinaTFE. If you receive it, the "
            "transactional outbox and the email worker are working correctly.\n\n"
            "Recipient: {recipient}\n"
            "Date: {sent_at}"
        ),
    },
)

_TEMPLATES: dict[tuple[str, int], EmailTemplate] = {
    (template.key, template.version): template for template in (TEST_MESSAGE_TEMPLATE,)
}


def render_template(
    *,
    template_key: str,
    template_version: int,
    locale: EmailLocale,
    variables: dict[str, str],
    sent_at: datetime | None = None,
    signature: str | None = None,
) -> EmailMessage:
    """Render one template version for transport."""

    template = _TEMPLATES.get((template_key, template_version))
    if template is None:
        raise TemplateNotFoundError(
            f"unknown notification template {template_key!r} version {template_version}"
        )

    subject_template = template.subjects.get(locale)
    body_template = template.bodies.get(locale)
    if subject_template is None or body_template is None:
        raise TemplateNotFoundError(
            f"template {template_key!r} version {template_version} "
            f"has no {locale.value} translation"
        )

    render_values = {
        "app_name": "OficinaTFE",
        "sent_at": (sent_at or utc_now()).isoformat(),
        **variables,
    }
    recipient = render_values.get("recipient")
    if not recipient:
        raise ValueError("the notification recipient is missing")
    body = body_template.format_map(render_values)
    if signature and template.key not in SIGNATURE_EXCLUDED_TEMPLATE_KEYS:
        body = f"{body}\n\n--\n{signature.strip()}"
    return EmailMessage(
        recipient=str(recipient),
        subject=subject_template.format_map(render_values),
        text_body=body,
    )


PASSWORD_RESET_TEMPLATE_KEY = "password-reset"
PASSWORD_RESET_TEMPLATE_VERSION = 1

PASSWORD_RESET_TEMPLATE = EmailTemplate(
    key=PASSWORD_RESET_TEMPLATE_KEY,
    version=PASSWORD_RESET_TEMPLATE_VERSION,
    subjects={
        EmailLocale.CA: "OficinaTFE — establiu la vostra contrasenya",
        EmailLocale.EN: "OficinaTFE — set your password",
    },
    bodies={
        EmailLocale.CA: (
            "Hola,\n\n"
            "Hem rebut una sol·licitud per establir o restablir la contrasenya "
            "del vostre compte d'OficinaTFE.\n\n"
            "Obriu aquest enllaç d'un sol ús: {reset_url}\n\n"
            "L'enllaç caduca d'aquí a {expires_minutes} minuts. Si no heu fet "
            "aquesta sol·licitud, no cal que feu res.\n\n"
            "Aquest correu forma part del flux de seguretat del compte."
        ),
        EmailLocale.EN: (
            "Hello,\n\n"
            "We received a request to set or reset the password for your "
            "OficinaTFE account.\n\n"
            "Open this single-use link: {reset_url}\n\n"
            "The link expires in {expires_minutes} minutes. If you did not make "
            "this request, you do not need to do anything.\n\n"
            "This message is part of the account security flow."
        ),
    },
)

_TEMPLATES[(PASSWORD_RESET_TEMPLATE.key, PASSWORD_RESET_TEMPLATE.version)] = PASSWORD_RESET_TEMPLATE

# Security flows carry no administrator content: a signature would be
# untrusted text inside a trusted account email.
SIGNATURE_EXCLUDED_TEMPLATE_KEYS = frozenset({PASSWORD_RESET_TEMPLATE_KEY})


def _workflow_template(
    *,
    key: str,
    ca_subject: str,
    en_subject: str,
    ca_body: str,
    en_body: str,
) -> EmailTemplate:
    return EmailTemplate(
        key=key,
        version=1,
        subjects={EmailLocale.CA: ca_subject, EmailLocale.EN: en_subject},
        bodies={
            EmailLocale.CA: ca_body + "\n\nOficinaTFE",
            EmailLocale.EN: en_body + "\n\nOficinaTFE",
        },
    )


# Legacy templates remain registered so outbox rows created before the
# actor-silent policy can still render. No new trigger may use them.
TOPIC_OPENED_TEMPLATE = _workflow_template(
    key="topic-opened",
    ca_subject="OficinaTFE — tema publicat: {title}",
    en_subject="OficinaTFE — topic published: {title}",
    ca_body="S'ha publicat el tema «{title}».",
    en_body="The topic entitled “{title}” has been published.",
)
AGREEMENT_READY_TEMPLATE = _workflow_template(
    key="agreement-ready",
    ca_subject="OficinaTFE — acord pendent: {title}",
    en_subject="OficinaTFE — agreement pending: {title}",
    ca_body="El treball «{title}» ja té les dades per a l'acceptació.",
    en_body="The thesis “{title}” is ready for acceptance.",
)

TOPIC_RETURNED_TEMPLATE = _workflow_template(
    key="topic-returned-to-draft",
    ca_subject="OficinaTFE — tema retornat a esborrany: {title}",
    en_subject="OficinaTFE — topic returned to draft: {title}",
    ca_body="El tema «{title}» ha tornat a esborrany.",
    en_body="The topic “{title}” has returned to draft.",
)
CONFIDENTIALITY_REQUESTED_TEMPLATE = _workflow_template(
    key="confidentiality-requested",
    ca_subject="OficinaTFE — sol·licitud de confidencialitat: {title}",
    en_subject="OficinaTFE — confidentiality request: {title}",
    ca_body="El professorat ha sol·licitat confidencialitat per al tema «{title}».",
    en_body="A teacher requested confidentiality for the topic “{title}”.",
)
CONFIDENTIALITY_DECIDED_TEMPLATE = _workflow_template(
    key="confidentiality-decided",
    ca_subject="OficinaTFE — decisió de confidencialitat: {title}",
    en_subject="OficinaTFE — confidentiality decision: {title}",
    ca_body="La confidencialitat del tema «{title}» s'ha decidit: {status}.",
    en_body="The confidentiality request for “{title}” was decided: {status}.",
)
CONFIDENTIALITY_APPROVED_TEMPLATE = _workflow_template(
    key="confidentiality-approved",
    ca_subject="OficinaTFE — confidencialitat aprovada: {title}",
    en_subject="OficinaTFE — confidentiality approved: {title}",
    ca_body="S'ha aprovat la confidencialitat del tema «{title}».",
    en_body="Confidentiality was approved for the topic “{title}”.",
)
CONFIDENTIALITY_REJECTED_TEMPLATE = _workflow_template(
    key="confidentiality-rejected",
    ca_subject="OficinaTFE — confidencialitat rebutjada: {title}",
    en_subject="OficinaTFE — confidentiality rejected: {title}",
    ca_body="S'ha rebutjat la confidencialitat del tema «{title}».",
    en_body="Confidentiality was rejected for the topic “{title}”.",
)
TOPIC_REQUEST_RECEIVED_TEMPLATE = _workflow_template(
    key="topic-request-received",
    ca_subject="OficinaTFE — nova sol·licitud de tema: {title}",
    en_subject="OficinaTFE — new topic request: {title}",
    ca_body="{student} ha sol·licitat el tema «{title}».",
    en_body="{student} requested the topic “{title}”.",
)
TOPIC_REQUEST_ACCEPTED_TEMPLATE = _workflow_template(
    key="topic-request-accepted",
    ca_subject="OficinaTFE — sol·licitud acceptada: {title}",
    en_subject="OficinaTFE — request accepted: {title}",
    ca_body=(
        "S'ha acceptat la vostra sol·licitud del tema «{title}». "
        "S'ha creat el treball en esborrany i el director o tutor ja l'ha acceptat; "
        "només cal la vostra acceptació de l'acord."
    ),
    en_body=(
        "Your request for the topic “{title}” was accepted. "
        "The draft thesis is ready; the advisor or tutor has already accepted it, "
        "and only your agreement acceptance is pending."
    ),
)
TOPIC_REQUEST_REJECTED_TEMPLATE = _workflow_template(
    key="topic-request-rejected",
    ca_subject="OficinaTFE — sol·licitud rebutjada: {title}",
    en_subject="OficinaTFE — request rejected: {title}",
    ca_body="La sol·licitud del tema «{title}» ha estat rebutjada.",
    en_body="Your request for “{title}” was rejected.",
)
TOPIC_REQUEST_WITHDRAWN_TEMPLATE = _workflow_template(
    key="topic-request-withdrawn",
    ca_subject="OficinaTFE — sol·licitud retirada: {title}",
    en_subject="OficinaTFE — request withdrawn: {title}",
    ca_body="{student} ha retirat la sol·licitud del tema «{title}».",
    en_body="{student} withdrew their request for “{title}”.",
)
AGREEMENT_STUDENT_ACCEPTED_TEMPLATE = _workflow_template(
    key="agreement-student-accepted",
    ca_subject="OficinaTFE — acord pendent: {title}",
    en_subject="OficinaTFE — agreement pending: {title}",
    ca_body=(
        "L'estudiant ha acceptat l'acord del treball «{title}». Pendent de la vostra acceptació."
    ),
    en_body=("The student accepted the agreement for “{title}”. Your acceptance is pending."),
)
AGREEMENT_ADVISOR_ACCEPTED_TEMPLATE = _workflow_template(
    key="agreement-advisor-accepted",
    ca_subject="OficinaTFE — acord pendent: {title}",
    en_subject="OficinaTFE — agreement pending: {title}",
    ca_body=(
        "El director ha acceptat l'acord del treball «{title}». Pendent de la vostra acceptació."
    ),
    en_body=("The advisor accepted the agreement for “{title}”. Your acceptance is pending."),
)
AGREEMENT_TUTOR_ACCEPTED_TEMPLATE = _workflow_template(
    key="agreement-tutor-accepted",
    ca_subject="OficinaTFE — acord pendent: {title}",
    en_subject="OficinaTFE — agreement pending: {title}",
    ca_body=(
        "El tutor ha acceptat l'acord del treball «{title}». Pendent de la vostra acceptació."
    ),
    en_body=("The tutor accepted the agreement for “{title}”. Your acceptance is pending."),
)
AGREEMENT_STUDENT_WITHDRAWN_TEMPLATE = _workflow_template(
    key="agreement-student-withdrawn",
    ca_subject="OficinaTFE — acceptació retirada: {title}",
    en_subject="OficinaTFE — acceptance withdrawn: {title}",
    ca_body=(
        "L'estudiant ha retirat l'acceptació de l'acord del treball «{title}». "
        "La seva acceptació torna a estar pendent."
    ),
    en_body=(
        "The student withdrew the agreement acceptance for “{title}”. "
        "Their acceptance is pending again."
    ),
)
AGREEMENT_ADVISOR_WITHDRAWN_TEMPLATE = _workflow_template(
    key="agreement-advisor-withdrawn",
    ca_subject="OficinaTFE — acceptació retirada: {title}",
    en_subject="OficinaTFE — acceptance withdrawn: {title}",
    ca_body=(
        "El director ha retirat l'acceptació de l'acord del treball «{title}». "
        "La seva acceptació torna a estar pendent."
    ),
    en_body=(
        "The advisor withdrew the agreement acceptance for “{title}”. "
        "Their acceptance is pending again."
    ),
)
AGREEMENT_TUTOR_WITHDRAWN_TEMPLATE = _workflow_template(
    key="agreement-tutor-withdrawn",
    ca_subject="OficinaTFE — acceptació retirada: {title}",
    en_subject="OficinaTFE — acceptance withdrawn: {title}",
    ca_body=(
        "El tutor ha retirat l'acceptació de l'acord del treball «{title}». "
        "La seva acceptació torna a estar pendent."
    ),
    en_body=(
        "The tutor withdrew the agreement acceptance for “{title}”. "
        "Their acceptance is pending again."
    ),
)
THESIS_AGREED_TEMPLATE = _workflow_template(
    key="thesis-agreed",
    ca_subject="OficinaTFE — acord complet: {title}",
    en_subject="OficinaTFE — agreement complete: {title}",
    ca_body=(
        "Les dues parts han acceptat el treball «{title}». "
        "La inscripció queda pendent de confirmació."
    ),
    en_body="Both parties accepted “{title}”. The inscription is awaiting confirmation.",
)
REGISTRAR_CONFIRMED_TEMPLATE = _workflow_template(
    key="registrar-inscription-confirmed",
    ca_subject="OficinaTFE — inscripció confirmada: {title}",
    en_subject="OficinaTFE — inscription confirmed: {title}",
    ca_body="La Secretaria acadèmica ha confirmat la inscripció del treball «{title}».",
    en_body="The Registrar's Office confirmed the inscription of “{title}”.",
)
REGISTRAR_REJECTED_TEMPLATE = _workflow_template(
    key="registrar-inscription-rejected",
    ca_subject="OficinaTFE — inscripció rebutjada: {title}",
    en_subject="OficinaTFE — inscription rejected: {title}",
    ca_body=(
        "La Secretaria acadèmica ha rebutjat la inscripció del treball «{title}». "
        "Motiu: {reason}. Detalls: {notes}. "
        "El treball s'ha retirat i el tema torna a estar publicat."
    ),
    en_body=(
        "The Registrar's Office rejected the inscription of “{title}”. "
        "Reason: {reason}. Details: {notes}. "
        "The thesis has been removed and the topic is published again."
    ),
)
THESIS_UNINSCRIBED_TEMPLATE = _workflow_template(
    key="thesis-uninscribed",
    ca_subject="OficinaTFE — inscripció corregida: {title}",
    en_subject="OficinaTFE — inscription corrected: {title}",
    ca_body=(
        "La Secretaria acadèmica ha corregit la inscripció del treball «{title}». "
        "Motiu: {reason}. El treball torna a estar pendent d'inscripció i s'ha "
        "obert una nova tasca per a la Secretaria acadèmica."
    ),
    en_body=(
        "The Registrar's Office corrected the inscription of “{title}”. "
        "Reason: {reason}. The thesis is pending inscription again and a new "
        "task has been opened for the Registrar's Office."
    ),
)
ELIGIBILITY_CONFIRMED_TEMPLATE = _workflow_template(
    key="eligibility-confirmed",
    ca_subject="OficinaTFE — elegible per matricular-vos: {title}",
    en_subject="OficinaTFE — eligible to enrol: {title}",
    ca_body=(
        "Hola,\n\n"
        "La Secretaria acadèmica ha confirmat que sou elegible per matricular "
        "el treball «{title}» en qualsevol convocatòria ordinària futura.\n\n"
        "El següent pas és completar la matrícula oficial a la Secretaria "
        "acadèmica quan s'obri la convocatòria que trieu. OficinaTFE no fa la "
        "matrícula.\n\n"
        "Contacte: la Secretaria acadèmica."
    ),
    en_body=(
        "Hello,\n\n"
        "The Registrar's Office confirmed that you are eligible to enrol the "
        "thesis “{title}” in any future ordinary call.\n\n"
        "The next step is to complete the official enrolment at the Registrar's "
        "Office when the call you choose opens. OficinaTFE does not perform the "
        "enrolment.\n\n"
        "Contact: the Registrar's Office."
    ),
)
ELIGIBILITY_CORRECTION_TEMPLATE = _workflow_template(
    key="eligibility-corrected",
    ca_subject="OficinaTFE — elegibilitat revisada: {title}",
    en_subject="OficinaTFE — eligibility revised: {title}",
    ca_body=(
        "Hola,\n\n"
        "La Secretaria acadèmica ha revisat la vostra elegibilitat per al "
        "treball «{title}».\n\n"
        "Motiu: {reason}\n\n"
        "Consulteu l'estat actual i el següent pas al portal. Si ja havíeu "
        "rebut un avís d'elegibilitat, aquesta revisió el substitueix.\n\n"
        "Contacte: la Secretaria acadèmica."
    ),
    en_body=(
        "Hello,\n\n"
        "The Registrar's Office revised your eligibility for the thesis "
        "“{title}”.\n\n"
        "Reason: {reason}\n\n"
        "Check the current status and next step in the portal. If you had "
        "already received an eligibility notice, this revision supersedes it.\n\n"
        "Contact: the Registrar's Office."
    ),
)
LATE_ENROLMENT_ACCEPTED_TEMPLATE = _workflow_template(
    key="late-enrolment-accepted",
    ca_subject="OficinaTFE — matrícula tardana confirmada: {title}",
    en_subject="OficinaTFE — late enrolment confirmed: {title}",
    ca_body=(
        "Hola,\n\n"
        "La Secretaria acadèmica ha confirmat la vostra matrícula tardana al "
        "treball «{title}» per al terme {term}, crida {call}.\n\n"
        "Motiu registrat: {reason}\n\n"
        "La matrícula ja consta al sistema. Si cal revisar alguna dada, "
        "adreceu-vos a la Secretaria acadèmica."
    ),
    en_body=(
        "Hello,\n\n"
        "The Registrar's Office confirmed your late enrolment in the thesis "
        "“{title}” for term {term}, call {call}.\n\n"
        "Recorded reason: {reason}\n\n"
        "The enrolment is now recorded. If any detail needs review, contact the "
        "Registrar's Office."
    ),
)
THESIS_CANCELLED_TEMPLATE = _workflow_template(
    key="thesis-cancelled",
    ca_subject="OficinaTFE — treball cancel·lat: {title}",
    en_subject="OficinaTFE — thesis cancelled: {title}",
    ca_body="El treball «{title}» ha estat cancel·lat.",
    en_body="The thesis “{title}” was cancelled.",
)
REQUEST_CANCELLED_TEMPLATE = _workflow_template(
    key="topic-request-cancelled",
    ca_subject="OficinaTFE — sol·licitud cancel·lada: {title}",
    en_subject="OficinaTFE — request cancelled: {title}",
    ca_body="La sol·licitud del tema «{title}» ha estat cancel·lada.",
    en_body="Your request for “{title}” was cancelled.",
)
TOPIC_REQUEST_ASSIGNED_OTHER_TEMPLATE = _workflow_template(
    key="topic-request-assigned-other",
    ca_subject="OficinaTFE — tema assignat: {title}",
    en_subject="OficinaTFE — topic assigned: {title}",
    ca_body=(
        "El tema «{title}» s'ha assignat a un altre estudiant. "
        "La vostra sol·licitud s'ha tancat perquè pugueu sol·licitar un altre tema."
    ),
    en_body=(
        "The topic “{title}” was assigned to another student. "
        "Your request has been closed so you can apply for another topic."
    ),
)
TOPIC_REQUEST_REOPENED_TEMPLATE = _workflow_template(
    key="topic-request-reopened",
    ca_subject="OficinaTFE — tema disponible de nou: {title}",
    en_subject="OficinaTFE — topic available again: {title}",
    ca_body=(
        "El tema «{title}» torna a estar disponible. La vostra sol·licitud anterior "
        "es va tancar perquè el tema es va assignar a un altre estudiant; si encara "
        "no teniu una altra sol·licitud activa, podeu tornar a sol·licitar-lo."
    ),
    en_body=(
        "The topic “{title}” is available again. Your previous request was closed "
        "because the topic was assigned to another student; if you do not already "
        "have another active request, you can request it again."
    ),
)
THESIS_DRAFT_REJECTED_TEMPLATE = _workflow_template(
    key="thesis-draft-rejected",
    ca_subject="OficinaTFE — treball rebutjat: {title}",
    en_subject="OficinaTFE — thesis rejected: {title}",
    ca_body=(
        "{student} ha rebutjat el treball en esborrany «{title}». El tema s'ha publicat de nou."
    ),
    en_body=("{student} rejected the draft thesis “{title}”. The topic has been published again."),
)
EXTERNAL_ADVISOR_ADDED_TEMPLATE = _workflow_template(
    key="external-advisor-added",
    ca_subject="OficinaTFE — Director extern: {title}",
    en_subject="OficinaTFE — External advisor: {title}",
    ca_body="Us han nomenat director extern del tema «{title}».",
    en_body="You were assigned as an external advisor for “{title}”.",
)
CO_ADVISOR_ASSIGNED_TEMPLATE = _workflow_template(
    key="coadvisor-assigned",
    ca_subject="OficinaTFE — codirecció: {title}",
    en_subject="OficinaTFE — co-advisor: {title}",
    ca_body="Us han assignat com a codirector del tema «{title}».",
    en_body="You were assigned as a co-advisor for the topic “{title}”.",
)
CO_ADVISOR_TOPIC_OPENED_TEMPLATE = _workflow_template(
    key="coadvisor-topic-opened",
    ca_subject="OficinaTFE — tema publicat (codirecció): {title}",
    en_subject="OficinaTFE — topic published (co-advisor): {title}",
    ca_body=(
        "S'ha publicat el tema «{title}», en què participeu com a codirector. "
        "El director és {advisor}. Ofertat a les titulacions: {degrees}."
    ),
    en_body=(
        "The topic entitled “{title}” has been published, and you are its co-advisor. "
        "Advisor: {advisor}. Degrees offered: {degrees}."
    ),
)
EXTERNAL_ADVISOR_TOPIC_OPENED_TEMPLATE = _workflow_template(
    key="external-advisor-topic-opened",
    ca_subject="OficinaTFE — tema publicat (direcció externa): {title}",
    en_subject="OficinaTFE — topic published (external advisor): {title}",
    ca_body=(
        "S'ha publicat el tema «{title}», en què participeu com a director extern. "
        "El tutor és {tutor}. Ofertat a les titulacions: {degrees}."
    ),
    en_body=(
        "The topic entitled “{title}” has been published, and you are its external advisor. "
        "Tutor: {tutor}. Degrees offered: {degrees}."
    ),
)
DEFENCE_APPOINTMENT_CONFIRMED_TEMPLATE = _workflow_template(
    key="defence-appointment-confirmed",
    ca_subject="OficinaTFE — defensa confirmada: {thesis_title}",
    en_subject="OficinaTFE — defence confirmed: {thesis_title}",
    ca_body=(
        "S'ha confirmat la defensa de «{thesis_title}» per al {defence_date}, "
        "de {start_time} a {end_time}, a {room_name}."
    ),
    en_body=(
        "The defence of “{thesis_title}” is confirmed for {defence_date}, "
        "from {start_time} to {end_time}, in {room_name}."
    ),
)
DEFENCE_APPOINTMENT_RESCHEDULED_TEMPLATE = _workflow_template(
    key="defence-appointment-rescheduled",
    ca_subject="OficinaTFE — defensa reprogramada: {thesis_title}",
    en_subject="OficinaTFE — defence rescheduled: {thesis_title}",
    ca_body=(
        "La defensa de «{thesis_title}» s'ha reprogramat del "
        "{previous_defence_date}, {previous_start_time}, a {previous_room_name}, "
        "al {defence_date}, de {start_time} a {end_time}, a {room_name}."
    ),
    en_body=(
        "The defence of “{thesis_title}” moved from "
        "{previous_defence_date}, {previous_start_time}, in {previous_room_name}, "
        "to {defence_date}, from {start_time} to {end_time}, in {room_name}."
    ),
)
DEFENCE_APPOINTMENT_CANCELLED_TEMPLATE = _workflow_template(
    key="defence-appointment-cancelled",
    ca_subject="OficinaTFE — defensa cancel·lada: {thesis_title}",
    en_subject="OficinaTFE — defence cancelled: {thesis_title}",
    ca_body=(
        "La defensa de «{thesis_title}» prevista per al {previous_defence_date}, "
        "de {previous_start_time} a {previous_end_time}, a "
        "{previous_room_name}, s'ha cancel·lat. Motiu: {reason}."
    ),
    en_body=(
        "The defence of “{thesis_title}” scheduled for {previous_defence_date}, "
        "from {previous_start_time} to {previous_end_time}, in "
        "{previous_room_name}, was cancelled. Reason: {reason}."
    ),
)
DEFENCE_COMMITTEE_REPLACEMENT_TEMPLATE = _workflow_template(
    key="defence-committee-replacement",
    ca_subject="OficinaTFE — canvi de tribunal: {thesis_title}",
    en_subject="OficinaTFE — defence committee changed: {thesis_title}",
    ca_body=(
        "El tribunal de la defensa de «{thesis_title}» ha canviat. La defensa "
        "queda programada per al {defence_date}, de {start_time} a {end_time}, "
        "a {room_name}. Canvis: {changed_roles}. Motiu: {reason}."
    ),
    en_body=(
        "The committee for the defence of “{thesis_title}” has changed. The "
        "defence is scheduled for {defence_date}, from {start_time} to "
        "{end_time}, in {room_name}. Changes: {changed_roles}. Reason: {reason}."
    ),
)

DEFENCE_COMMITTEE_REPLACEMENT_UNSCHEDULED_TEMPLATE = _workflow_template(
    key="defence-committee-replacement-unscheduled",
    ca_subject="OficinaTFE — canvi de tribunal: {thesis_title}",
    en_subject="OficinaTFE — defence committee changed: {thesis_title}",
    ca_body=(
        "El tribunal de la defensa de «{thesis_title}» ha canviat. La defensa "
        "encara no té data, hora ni aula assignades. Canvis: {changed_roles}. "
        "Motiu: {reason}."
    ),
    en_body=(
        "The committee for the defence of “{thesis_title}” has changed. The "
        "defence has no date, time, or room yet. Changes: {changed_roles}. "
        "Reason: {reason}."
    ),
)

COMMITTEE_ISSUE_DISMISSED_TEMPLATE = _workflow_template(
    key="committee-issue-dismissed",
    ca_subject="OficinaTFE — incidència descartada: {thesis_title}",
    en_subject="OficinaTFE — committee issue dismissed: {thesis_title}",
    ca_body=(
        "La incidència que vau presentar sobre la vostra participació en el "
        "tribunal de «{thesis_title}» s'ha descartat. Motiu: {reason}."
    ),
    en_body=(
        "The issue you filed about your participation in the committee for "
        "“{thesis_title}” was dismissed. Reason: {reason}."
    ),
)

COMMITTEE_ISSUE_REPLACEMENT_FAILED_TEMPLATE = _workflow_template(
    key="committee-issue-replacement-failed",
    ca_subject="OficinaTFE — substitució no completada: {thesis_title}",
    en_subject="OficinaTFE — committee replacement not completed: {thesis_title}",
    ca_body=(
        "La substitució del tribunal de «{thesis_title}» no s'ha pogut "
        "completar. La incidència que vau presentar s'ha descartat."
    ),
    en_body=(
        "The committee replacement for “{thesis_title}” could not be completed. "
        "The issue you filed was dismissed."
    ),
)

SUBMISSION_SUBMITTED_TEMPLATE = _workflow_template(
    key="submission-submitted",
    ca_subject="OficinaTFE — lliurament pendent de revisió: {thesis_title}",
    en_subject="OficinaTFE — submission awaiting review: {thesis_title}",
    ca_body=(
        "S'ha tramès la versió {version_number} del treball «{thesis_title}» per a "
        "la convocatòria {call_name}. La data límit de lliurament és "
        "{submission_deadline}. Reviseu el lliurament a OficinaTFE."
    ),
    en_body=(
        "Version {version_number} of the thesis “{thesis_title}” was submitted for "
        "the call {call_name}. The submission deadline is {submission_deadline}. "
        "Review the submission in OficinaTFE."
    ),
)
SUBMISSION_APPROVED_TEMPLATE = _workflow_template(
    key="submission-approved",
    ca_subject="OficinaTFE — treball autoritzat per a defensa: {thesis_title}",
    en_subject="OficinaTFE — thesis approved for defence: {thesis_title}",
    ca_body=(
        "El treball «{thesis_title}» ha estat autoritzat per a defensa a la "
        "convocatòria {call_name}. Data d'autorització: {approved_at}."
    ),
    en_body=(
        "The thesis “{thesis_title}” was approved for defence in the call "
        "{call_name}. Approval time: {approved_at}."
    ),
)
SUBMISSION_DOSSIER_AVAILABLE_TEMPLATE = _workflow_template(
    key="submission-dossier-available",
    ca_subject="OficinaTFE — dossier de defensa disponible: {thesis_title}",
    en_subject="OficinaTFE — defence dossier available: {thesis_title}",
    ca_body=(
        "El dossier de defensa del treball «{thesis_title}» ja és disponible per "
        "al tribunal a la convocatòria {call_name}. Podeu consultar-lo i "
        "descarregar-ne els fitxers a OficinaTFE."
    ),
    en_body=(
        "The defence dossier for the thesis “{thesis_title}” is now available to "
        "the committee for the call {call_name}. View it and download its files "
        "in OficinaTFE."
    ),
)
SUBMISSION_DEADLINE_EXPIRED_TEMPLATE = _workflow_template(
    key="submission-deadline-expired",
    ca_subject="OficinaTFE — data límit de lliurament superada: {thesis_title}",
    en_subject="OficinaTFE — submission deadline passed: {thesis_title}",
    ca_body=(
        "La data límit de lliurament de la convocatòria {call_name} per al treball "
        "«{thesis_title}» ha passat sense autorització per a defensa, i l'intent "
        "ha vençut. {appointment_note} Consulteu les dates de la convocatòria a "
        "OficinaTFE."
    ),
    en_body=(
        "The submission deadline for the call {call_name} for the thesis "
        "“{thesis_title}” passed without approval for defence, and the attempt "
        "has expired. {appointment_note} Check the call dates in OficinaTFE."
    ),
)
SUBMISSION_DEADLINE_REMINDER_TEMPLATE = _workflow_template(
    key="submission-deadline-reminder",
    ca_subject="OficinaTFE — recordatori de data límit de lliurament: {thesis_title}",
    en_subject="OficinaTFE — submission deadline reminder: {thesis_title}",
    ca_body=(
        "La data límit de lliurament de la convocatòria {call_name} per al treball "
        "«{thesis_title}» és {submission_deadline}. Reviseu l'estat del vostre "
        "lliurament a OficinaTFE."
    ),
    en_body=(
        "The submission deadline for the call {call_name} for the thesis "
        "“{thesis_title}” is {submission_deadline}. Check your submission status "
        "in OficinaTFE."
    ),
)
SUBMISSION_REVIEW_REMINDER_TEMPLATE = _workflow_template(
    key="submission-review-reminder",
    ca_subject="OficinaTFE — revisió pendent: {thesis_title}",
    en_subject="OficinaTFE — review pending: {thesis_title}",
    ca_body=(
        "Hi ha una versió del treball «{thesis_title}» pendent de revisió per a la "
        "convocatòria {call_name}. La data límit de lliurament és "
        "{submission_deadline}."
    ),
    en_body=(
        "A version of the thesis “{thesis_title}” is awaiting review for the call "
        "{call_name}. The submission deadline is {submission_deadline}."
    ),
)

_WORKFLOW_TEMPLATES = (
    SUBMISSION_SUBMITTED_TEMPLATE,
    SUBMISSION_APPROVED_TEMPLATE,
    SUBMISSION_DOSSIER_AVAILABLE_TEMPLATE,
    SUBMISSION_DEADLINE_EXPIRED_TEMPLATE,
    SUBMISSION_DEADLINE_REMINDER_TEMPLATE,
    SUBMISSION_REVIEW_REMINDER_TEMPLATE,
    TOPIC_RETURNED_TEMPLATE,
    CONFIDENTIALITY_REQUESTED_TEMPLATE,
    CONFIDENTIALITY_APPROVED_TEMPLATE,
    CONFIDENTIALITY_REJECTED_TEMPLATE,
    TOPIC_REQUEST_RECEIVED_TEMPLATE,
    TOPIC_REQUEST_ACCEPTED_TEMPLATE,
    TOPIC_REQUEST_REJECTED_TEMPLATE,
    TOPIC_REQUEST_WITHDRAWN_TEMPLATE,
    TOPIC_REQUEST_ASSIGNED_OTHER_TEMPLATE,
    TOPIC_REQUEST_REOPENED_TEMPLATE,
    THESIS_DRAFT_REJECTED_TEMPLATE,
    AGREEMENT_STUDENT_ACCEPTED_TEMPLATE,
    AGREEMENT_ADVISOR_ACCEPTED_TEMPLATE,
    AGREEMENT_TUTOR_ACCEPTED_TEMPLATE,
    AGREEMENT_STUDENT_WITHDRAWN_TEMPLATE,
    THESIS_AGREED_TEMPLATE,
    REGISTRAR_CONFIRMED_TEMPLATE,
    REGISTRAR_REJECTED_TEMPLATE,
    THESIS_UNINSCRIBED_TEMPLATE,
    ELIGIBILITY_CONFIRMED_TEMPLATE,
    ELIGIBILITY_CORRECTION_TEMPLATE,
    LATE_ENROLMENT_ACCEPTED_TEMPLATE,
    THESIS_CANCELLED_TEMPLATE,
    REQUEST_CANCELLED_TEMPLATE,
    CO_ADVISOR_TOPIC_OPENED_TEMPLATE,
    EXTERNAL_ADVISOR_TOPIC_OPENED_TEMPLATE,
    DEFENCE_APPOINTMENT_CONFIRMED_TEMPLATE,
    DEFENCE_APPOINTMENT_RESCHEDULED_TEMPLATE,
    DEFENCE_APPOINTMENT_CANCELLED_TEMPLATE,
    DEFENCE_COMMITTEE_REPLACEMENT_TEMPLATE,
    DEFENCE_COMMITTEE_REPLACEMENT_UNSCHEDULED_TEMPLATE,
    COMMITTEE_ISSUE_DISMISSED_TEMPLATE,
    COMMITTEE_ISSUE_REPLACEMENT_FAILED_TEMPLATE,
)
_LEGACY_WORKFLOW_TEMPLATES = (
    TOPIC_OPENED_TEMPLATE,
    AGREEMENT_READY_TEMPLATE,
    CONFIDENTIALITY_DECIDED_TEMPLATE,
    AGREEMENT_ADVISOR_WITHDRAWN_TEMPLATE,
    AGREEMENT_TUTOR_WITHDRAWN_TEMPLATE,
    EXTERNAL_ADVISOR_ADDED_TEMPLATE,
    CO_ADVISOR_ASSIGNED_TEMPLATE,
)
for _template in (*_WORKFLOW_TEMPLATES, *_LEGACY_WORKFLOW_TEMPLATES):
    _TEMPLATES[(_template.key, _template.version)] = _template
