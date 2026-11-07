"""Confidentiality windows."""

from __future__ import annotations

from backend.shared.domain import ConfidentialityReason

CONFIDENTIALITY_WINDOWS: dict[ConfidentialityReason, int] = {
    ConfidentialityReason.NON_ANONYMIZABLE_PERSONAL_DATA: 24,
    ConfidentialityReason.CONFIDENTIAL_INDUSTRY_CONTRACT: 24,
    ConfidentialityReason.INVENTION_OR_PATENT: 6,
}
