"""Unit checks for P3.6 volume-baseline probe thresholds."""

from __future__ import annotations

from backend.cli.volume_baseline import (
    API_MAX_BUDGET_MS,
    API_MEDIAN_BUDGET_MS,
    Probe,
    _probe_budget_violations,
    _probe_endpoints,
)


def test_probe_budget_violations_use_fixed_thresholds() -> None:
    probe = Probe(
        "probe",
        "volteacher",
        "/api/v1/approver/submissions",
        {},
        max_queries=25,
    )
    assert (
        _probe_budget_violations(
            probe,
            status_code=200,
            median_ms=100.0,
            max_ms=200.0,
            query_counts=[10, 12],
        )
        == []
    )
    violations = _probe_budget_violations(
        probe,
        status_code=200,
        median_ms=API_MEDIAN_BUDGET_MS + 1,
        max_ms=API_MAX_BUDGET_MS + 1,
        query_counts=[26],
    )
    assert len(violations) == 3
    assert any("median" in item for item in violations)
    assert any("max" in item for item in violations)
    assert any("queries" in item for item in violations)


def test_probe_catalogue_includes_phase3_surfaces_and_ceilings() -> None:
    manifest_ids = {
        "submission.dossier_login": "volteacher2",
        "submission.review_attempt_id": "attempt-r",
        "submission.review_submission_id": "submission-r",
        "submission.review_version_id": "version-r",
        "submission.approved_attempt_id": "attempt-a",
        "submission.approved_version_id": "version-a",
    }
    probes = {probe.name: probe for probe in _probe_endpoints(manifest_ids)}
    assert probes["teacher.approver.queue"].max_queries == 25
    assert probes["teacher.approver.review"].max_queries == 35
    assert probes["teacher.submission.status"].max_queries == 15
    assert probes["teacher.submission.versions"].max_queries == 15
    assert probes["teacher.dossier"].max_queries == 35
    assert probes["teacher.dossier"].login_id == "volteacher2"
    assert probes["vice.access-log"].max_queries == 20
    assert "{submission_review_version_id}" in probes["teacher.approver.review"].path
