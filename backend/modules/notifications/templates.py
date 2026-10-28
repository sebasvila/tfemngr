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
            "Data: {sent_at}\n\n"
            "Aquest correu forma part de la configuració inicial del sistema."
        ),
        EmailLocale.EN: (
            "Hello,\n\n"
            "This is a test message from OficinaTFE. If you receive it, the "
            "transactional outbox and the email worker are working correctly.\n\n"
            "Recipient: {recipient}\n"
            "Date: {sent_at}\n\n"
            "This message is part of the initial system verification."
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
    return EmailMessage(
        recipient=str(recipient),
        subject=subject_template.format_map(render_values),
        text_body=body_template.format_map(render_values),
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
