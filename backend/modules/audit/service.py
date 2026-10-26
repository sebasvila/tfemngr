"""The single application entry point for writing audit records."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy.orm import Session

from backend.modules.audit.models import AuditEvent


def _json(value: Any) -> str | None:
    if value is None:
        return None
    return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)


def record_audit(
    session: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: str | None = None,
    actor_user_id: str | None = None,
    request_id: str | None = None,
    ip_address: str | None = None,
    before: Any = None,
    after: Any = None,
    reason: str | None = None,
) -> AuditEvent:
    """Append an audit event inside the caller's transaction."""

    event = AuditEvent(
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        actor_user_id=actor_user_id,
        request_id=request_id,
        ip_address=ip_address,
        before_json=_json(before),
        after_json=_json(after),
        reason=reason,
    )
    session.add(event)
    return event
