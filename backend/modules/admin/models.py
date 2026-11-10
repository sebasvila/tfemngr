"""Foundation settings persisted by the administration module."""

from __future__ import annotations

from datetime import datetime

from sqlalchemy import Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.platform.db import Base
from backend.shared.ids import new_uuid7_str
from backend.shared.time import UTCDateTime, utc_now


class FoundationSetting(Base):
    """A small, typed key/value record for foundation-level configuration.

    The table is deliberately narrow. Module-specific settings stay with the
    module that owns them; this record covers settings needed before the
    identity and reference-data modules exist.
    """

    __tablename__ = "admin_setting"
    __table_args__ = (UniqueConstraint("key", name="uq_admin_setting_key"),)

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=new_uuid7_str)
    key: Mapped[str] = mapped_column(String(120), nullable=False)
    value: Mapped[str] = mapped_column(Text, nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    version: Mapped[int] = mapped_column(Integer, nullable=False, default=1, server_default="1")

    __mapper_args__ = {"version_id_col": version}
    created_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False, default=utc_now)
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    def __repr__(self) -> str:
        return f"FoundationSetting(key={self.key!r}, version={self.version!r})"
