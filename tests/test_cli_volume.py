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
    assert "85/85 checks passed." in output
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
    assert not volume_manifest_path(app_settings).exists()


def test_volume_scale_two_dry_run_counts() -> None:
    spec = VolumeSpec(anchor=date(2026, 12, 17), seed=20261217, scale=2)
    assert spec.theses == 640
    assert spec.peak_theses == 448
    assert spec.teachers == 120
    assert spec.students == 720
    assert spec.topics == 1000
    assert spec.pending_requests == 64
    assert spec.requests == 864


def test_volume_guard_rejects_production() -> None:
    from backend.cli.volume.cli import _guard

    with pytest.raises(VolumeError, match="restricted to development and test"):
        _guard(Settings.model_construct(environment="production"))
