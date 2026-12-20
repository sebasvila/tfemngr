"""Tests for the dedicated realistic-volume fixture profile."""

from __future__ import annotations

from datetime import date

import pytest

from backend.cli.fixtures.manifest import load_manifest
from backend.cli.volume.builder import VolumeError, apply_volume
from backend.cli.volume.manifest import load_volume_manifest, volume_manifest_path
from backend.cli.volume.specs import VolumeSpec
from backend.cli.volume.verify import run_volume_checks
from backend.config import Settings
from backend.platform.db import Database


def test_volume_fixture_applies_and_verifies(
    database: Database,
    app_settings: Settings,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    anchor = date(2026, 12, 17)
    manifest = apply_volume(
        database,
        app_settings,
        anchor=anchor,
        seed=20261217,
        scale=1,
    )
    spec = VolumeSpec(anchor=anchor, seed=20261217, scale=1)
    results = run_volume_checks(database, app_settings, spec, manifest)
    failed = [result for result in results if not result.ok]
    assert not failed, failed
    assert manifest.summary["theses"] == 320
    assert manifest.summary["active_committees"] == 320
    assert manifest.summary["pending_replacements"] == 6
    assert manifest.summary["submissions"] == 42
    assert manifest.summary["submission_versions"] == 52
    assert manifest.summary["file_objects"] == 62
    assert manifest.summary["active_access_grants"] == 24
    assert manifest.summary["active_appointments"] == 316
    assert manifest.summary["cancelled_appointments"] == 8
    assert manifest.summary["stored_file_bytes"] > 0
    assert manifest.ids["submission.review_version_id"]
    assert manifest.ids["submission.approved_attempt_id"]
    assert manifest.ids["submission.dossier_login"] == "volteacher2"
    assert manifest.ids["representative.thesis_id"]
    assert volume_manifest_path(app_settings).exists()
    assert load_volume_manifest(app_settings).scale == 1
    # The volume profile must never touch the HV fixture manifest path.
    assert load_manifest(app_settings).scenario == ""

    # A matching re-run is a verified no-op and returns the same manifest.
    again = apply_volume(database, app_settings, anchor=anchor, seed=20261217, scale=1)
    assert again.summary == manifest.summary
    assert again.ids == manifest.ids

    from backend.cli.volume import cli as volume_cli

    monkeypatch.setattr(volume_cli, "settings", app_settings)
    assert volume_cli.main(["status", "--json"]) == 0
    assert volume_cli.main(["verify"]) == 0
    assert volume_cli.main(["accounts"]) == 0
    output = capsys.readouterr().out
    assert '"theses": 320' in output
    assert "92/92 checks passed." in output
    assert "volstud3" in output


def test_volume_dry_run_does_not_write(
    database: Database,
    app_settings: Settings,
) -> None:
    manifest = apply_volume(
        database,
        app_settings,
        anchor=date(2026, 12, 17),
        scale=1,
        dry_run=True,
    )
    assert manifest.summary["theses"] == 320
    assert manifest.summary["topics"] == 500
    assert manifest.summary["submissions"] == 42
    assert manifest.summary["file_objects"] == 62
    assert manifest.summary["under_review_submissions"] == 30
    assert manifest.summary["approved_submissions"] == 8
    assert manifest.summary["expired_submissions"] == 4
    assert manifest.summary["active_appointments"] == 316
    assert manifest.summary["cancelled_appointments"] == 8
    assert not volume_manifest_path(app_settings).exists()


def test_volume_scale_two_dry_run_counts() -> None:
    for scale in (2, 3, 4):
        spec = VolumeSpec(anchor=date(2026, 12, 17), seed=20261217, scale=scale)
        assert spec.theses == 320 * scale
        assert spec.peak_theses == 224 * scale
        assert spec.teachers == 60 * scale
        assert spec.students == 360 * scale
        assert spec.topics == 500 * scale
        assert spec.pending_requests == 32 * scale
        assert spec.requests == 432 * scale
        assert spec.submissions == 42 * scale
        assert spec.submission_versions == 52 * scale
        assert spec.superseded_versions == 10 * scale
        assert spec.file_objects == 62 * scale
        assert spec.submission_review == 30 * scale
        assert spec.submission_approved == 8 * scale
        assert spec.submission_expired == 4 * scale
        assert spec.approved_checks == 16 * scale
        assert spec.approved_evaluations == 8 * scale
        assert spec.private_notices == 4 * scale
        assert spec.active_access_grants == 24 * scale
        assert spec.active_appointments == 316 * scale
        assert spec.cancelled_appointments == 8 * scale


def test_volume_scale_two_applies_and_verifies(
    database: Database,
    app_settings: Settings,
) -> None:
    anchor = date(2026, 12, 17)
    manifest = apply_volume(
        database,
        app_settings,
        anchor=anchor,
        seed=20261217,
        scale=2,
    )
    spec = VolumeSpec(anchor=anchor, seed=20261217, scale=2)
    assert manifest.summary["theses"] == 640
    assert manifest.summary["submissions"] == 84
    assert manifest.summary["submission_versions"] == 104
    assert manifest.summary["file_objects"] == 124
    assert manifest.summary["active_access_grants"] == 48
    assert manifest.summary["active_appointments"] == 632
    assert manifest.summary["cancelled_appointments"] == 16
    results = run_volume_checks(database, app_settings, spec, manifest)
    failed = [result for result in results if not result.ok]
    assert not failed, failed


def test_volume_guard_rejects_production() -> None:
    from backend.cli.volume.cli import _guard

    with pytest.raises(VolumeError, match="restricted to development and test"):
        _guard(Settings.model_construct(environment="production"))
