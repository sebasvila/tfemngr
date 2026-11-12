"""Email delivery ports and SMTP adapters.

The rest of the application depends only on :class:`EmailPort`. SMTP network
I/O is deliberately isolated here so application services can enqueue an
outbox event inside a transaction and let the worker deliver it afterwards.
"""

from __future__ import annotations

import smtplib
import ssl
from dataclasses import dataclass, field
from email.message import EmailMessage as StdlibEmailMessage
from email.utils import formataddr, make_msgid
from typing import Protocol

from backend.config import Settings


@dataclass(frozen=True)
class EmailMessage:
    """A rendered message ready for transport."""

    recipient: str
    subject: str
    text_body: str
    html_body: str | None = None
    message_id: str | None = None


@dataclass(frozen=True)
class EmailSendResult:
    """Provider-neutral result of a successful send."""

    provider: str
    provider_message_id: str | None = None


class EmailPort(Protocol):
    """Narrow email boundary used by the outbox dispatcher."""

    provider_name: str

    def send(self, message: EmailMessage) -> EmailSendResult:
        """Deliver one message or raise an exception."""


@dataclass
class MemoryEmailPort:
    """In-memory adapter for tests and local inspection."""

    provider_name: str = "memory"
    sent: list[EmailMessage] = field(default_factory=list)
    attempts: list[EmailMessage] = field(default_factory=list)
    failures_remaining: int = 0
    failure_message: str = "forced email failure"

    def send(self, message: EmailMessage) -> EmailSendResult:
        self.attempts.append(message)
        if self.failures_remaining > 0:
            self.failures_remaining -= 1
            raise RuntimeError(self.failure_message)
        self.sent.append(message)
        return EmailSendResult(
            provider=self.provider_name,
            provider_message_id=f"memory-{len(self.sent)}",
        )


class SmtpEmailPort:
    """SMTP adapter shared by Mailpit and Google Education transports."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        sender: str,
        username: str | None,
        password: str | None,
        security: str,
        timeout_seconds: int,
        provider_name: str = "smtp",
    ) -> None:
        self.host = host
        self.port = port
        self.sender = sender
        self.username = username
        self._password = password
        self.security = security
        self.timeout_seconds = timeout_seconds
        self.provider_name = provider_name

    def _connect(self) -> smtplib.SMTP:
        if self.security == "ssl":
            return smtplib.SMTP_SSL(
                self.host,
                self.port,
                timeout=self.timeout_seconds,
                context=ssl.create_default_context(),
            )
        connection = smtplib.SMTP(self.host, self.port, timeout=self.timeout_seconds)
        if self.security == "starttls":
            connection.starttls(context=ssl.create_default_context())
        return connection

    def send(self, message: EmailMessage) -> EmailSendResult:
        stdlib_message = StdlibEmailMessage()
        stdlib_message["From"] = formataddr(("OficinaTFE", self.sender))
        stdlib_message["To"] = message.recipient
        stdlib_message["Subject"] = message.subject
        stdlib_message["Message-ID"] = message.message_id or make_msgid(
            domain=self.sender.rsplit("@", 1)[-1]
        )
        stdlib_message.set_content(message.text_body)
        if message.html_body is not None:
            stdlib_message.add_alternative(message.html_body, subtype="html")

        with self._connect() as connection:
            if self.security == "starttls":
                connection.ehlo()
            if self.username:
                connection.login(self.username, self._password or "")
            connection.send_message(stdlib_message)

        return EmailSendResult(
            provider=self.provider_name,
            provider_message_id=str(stdlib_message["Message-ID"]),
        )


class MailpitEmailPort(SmtpEmailPort):
    """Local Mailpit adapter used by the Compose development stack."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        sender: str,
        timeout_seconds: int,
    ) -> None:
        super().__init__(
            host=host,
            port=port,
            sender=sender,
            username=None,
            password=None,
            security="none",
            timeout_seconds=timeout_seconds,
            provider_name="mailpit",
        )


class GoogleEducationEmailPort(SmtpEmailPort):
    """University Google Education SMTP adapter using configured credentials."""

    def __init__(
        self,
        *,
        host: str,
        port: int,
        sender: str,
        username: str,
        password: str,
        security: str,
        timeout_seconds: int,
    ) -> None:
        super().__init__(
            host=host,
            port=port,
            sender=sender,
            username=username,
            password=password,
            security=security,
            timeout_seconds=timeout_seconds,
            provider_name="google-education",
        )


def build_email_port(settings: Settings) -> EmailPort:
    """Build the configured transport without performing any network I/O."""

    if settings.email_transport == "mailpit":
        return MailpitEmailPort(
            host=settings.smtp_host,
            port=settings.smtp_port,
            sender=settings.smtp_from,
            timeout_seconds=settings.smtp_timeout_seconds,
        )

    username = settings.smtp_username
    password = settings.smtp_password.get_secret_value() if settings.smtp_password else None
    if not username or not password:
        raise ValueError("Google Education SMTP credentials are not configured.")
    return GoogleEducationEmailPort(
        host=settings.smtp_host,
        port=settings.smtp_port,
        sender=settings.smtp_from,
        username=username,
        password=password,
        security=settings.smtp_security,
        timeout_seconds=settings.smtp_timeout_seconds,
    )
