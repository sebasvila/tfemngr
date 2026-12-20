"""Pure scoring, snapshot, and validation helpers for P3.3 reviews."""

from __future__ import annotations

import json
from decimal import Decimal, InvalidOperation

from backend.modules.reviews.models import EvaluationScheme, Rubric, RubricDimension
from backend.shared.domain import RubricKind


class ScoreValidationError(ValueError):
    """Raised when a dimension score does not satisfy the two-decimal contract."""


def score_to_string(hundredths: int) -> str:
    """Format an integer number of hundredths as a two-decimal string."""

    return f"{hundredths // 100}.{hundredths % 100:02d}"


def parse_score_hundredths(value: object) -> int:
    """Parse a decimal score in 0.00–10.00 with at most two fractional digits."""

    if value is None or isinstance(value, bool):
        raise ScoreValidationError("A score is required.")
    text = str(value).strip()
    if not text or text.lower() in {"np", "nan", "infinity", "-infinity"}:
        raise ScoreValidationError("Enter a numeric score between 0.00 and 10.00.")
    try:
        decimal = Decimal(text)
    except (InvalidOperation, ValueError) as exc:
        raise ScoreValidationError("Enter a numeric score between 0.00 and 10.00.") from exc
    if not decimal.is_finite():
        raise ScoreValidationError("Enter a numeric score between 0.00 and 10.00.")
    exponent = decimal.as_tuple().exponent
    if not isinstance(exponent, int) or exponent < -2:
        raise ScoreValidationError("Use at most two decimals.")
    if decimal < Decimal("0") or decimal > Decimal("10"):
        raise ScoreValidationError("Use a score between 0.00 and 10.00.")
    hundredths = decimal * Decimal(100)
    if hundredths != hundredths.to_integral_value():
        raise ScoreValidationError("Use at most two decimals.")
    return int(hundredths)


def parse_stored_scores(scores_json: str) -> dict[str, int]:
    """Read the canonical JSON score map, failing closed on malformed data."""

    try:
        data = json.loads(scores_json)
    except (TypeError, json.JSONDecodeError) as exc:
        raise ScoreValidationError("The stored evaluation scores are invalid.") from exc
    if not isinstance(data, dict):
        raise ScoreValidationError("The stored evaluation scores are invalid.")
    result: dict[str, int] = {}
    for key, value in data.items():
        if not isinstance(key, str) or not isinstance(value, int) or isinstance(value, bool):
            raise ScoreValidationError("The stored evaluation scores are invalid.")
        if value < 0 or value > 1000:
            raise ScoreValidationError("The stored evaluation scores are invalid.")
        result[key] = value
    return result


def dump_scores(scores: dict[str, int]) -> str:
    """Serialize scores deterministically for persistence."""

    return json.dumps(
        {key: int(value) for key, value in sorted(scores.items())},
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def calculate_score_hundredths(
    scores: dict[str, int],
    dimensions: list[RubricDimension],
) -> int:
    """Compute the exact half-up weighted advisor score in hundredths."""

    if not dimensions:
        raise ScoreValidationError("The rubric has no dimensions.")
    expected_ids = {dimension.id for dimension in dimensions}
    if set(scores.keys()) != expected_ids:
        raise ScoreValidationError("Every rubric dimension must be scored.")
    if sum(dimension.weight_percent for dimension in dimensions) != 100:
        raise ScoreValidationError("The rubric weights must sum to 100.")
    numerator = sum(scores[dimension.id] * dimension.weight_percent for dimension in dimensions)
    return (numerator + 50) // 100


def build_snapshot(
    *,
    scheme: EvaluationScheme,
    rubric: Rubric,
    dimensions: list[RubricDimension],
    scores: dict[str, int],
) -> dict[str, object]:
    """Build the immutable frozen snapshot stored with an approved evaluation."""

    ordered = sorted(dimensions, key=lambda item: (item.position, item.id))
    computed = calculate_score_hundredths(scores, ordered)
    return {
        "scheme_id": scheme.id,
        "level": scheme.level,
        "scheme_version_number": scheme.version_number,
        "rubric_id": rubric.id,
        "rubric_title": rubric.title,
        "rubric_kind": RubricKind(rubric.kind).value,
        "dimensions": [
            {
                "id": dimension.id,
                "position": dimension.position,
                "title": dimension.title,
                "description": dimension.description,
                "weight_percent": dimension.weight_percent,
                "score_hundredths": scores[dimension.id],
                "score": score_to_string(scores[dimension.id]),
            }
            for dimension in ordered
        ],
        "computed_score_hundredths": computed,
        "computed_score": score_to_string(computed),
        "rounding_rule": "HALF_UP",
    }


def dump_snapshot(snapshot: dict[str, object]) -> str:
    return json.dumps(snapshot, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


__all__ = [
    "ScoreValidationError",
    "build_snapshot",
    "calculate_score_hundredths",
    "dump_scores",
    "dump_snapshot",
    "parse_score_hundredths",
    "parse_stored_scores",
    "score_to_string",
]
