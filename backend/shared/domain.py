"""Shared domain enumerations used by reference data and people records."""

from __future__ import annotations

from enum import StrEnum


class RecordStatus(StrEnum):
    """Lifecycle state shared by editable foundation records."""

    ACTIVE = "ACTIVE"
    DISABLED = "DISABLED"


class ProfileKind(StrEnum):
    """The four institutional profiles a Person may hold."""

    STAFF = "STAFF"
    TEACHER = "TEACHER"
    STUDENT = "STUDENT"
    EXTERNAL = "EXTERNAL"


class DegreeLevel(StrEnum):
    """Supported study-programme levels."""

    UNDERGRADUATE = "UNDERGRADUATE"
    MASTER = "MASTER"


class DegreeKind(StrEnum):
    """Single-degree or first-class double-degree program."""

    SINGLE = "SINGLE"
    DOUBLE = "DOUBLE"


class DefenceCallKind(StrEnum):
    """Defence call categories inside an academic term."""

    ORDINARY = "ORDINARY"
    ADDITIONAL = "ADDITIONAL"
