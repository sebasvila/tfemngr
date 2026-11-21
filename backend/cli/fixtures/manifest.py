"""Small idempotency/status manifest for the human fixture tool."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from backend.config import Settings


@dataclass
class FixtureManifest:
    version: int = 1
    anchor: str = ""
    scenario: str = ""
    levels: list[int] = field(default_factory=list)
    ids: dict[str, str] = field(default_factory=dict)


def manifest_path(settings: Settings) -> Path:
    return Path(settings.runtime_dir) / "fixtures" / "manifest.json"


def load_manifest(settings: Settings) -> FixtureManifest:
    path = manifest_path(settings)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return FixtureManifest()
    levels = payload.get("levels") if isinstance(payload, dict) else None
    ids = payload.get("ids") if isinstance(payload, dict) else None
    return FixtureManifest(
        version=int(payload.get("version", 1)) if isinstance(payload, dict) else 1,
        anchor=str(payload.get("anchor", "")) if isinstance(payload, dict) else "",
        scenario=str(payload.get("scenario", "")) if isinstance(payload, dict) else "",
        levels=[int(value) for value in levels] if isinstance(levels, list) else [],
        ids={str(key): str(value) for key, value in ids.items()} if isinstance(ids, dict) else {},
    )


def save_manifest(settings: Settings, manifest: FixtureManifest) -> Path:
    path = manifest_path(settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "version": manifest.version,
                "anchor": manifest.anchor,
                "scenario": manifest.scenario,
                "levels": sorted(set(manifest.levels)),
                "ids": manifest.ids,
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    return path


def record_level(settings: Settings, *, level: int, anchor: str, ids: dict[str, str]) -> Path:
    manifest = load_manifest(settings)
    manifest.anchor = anchor
    manifest.levels = sorted(set(manifest.levels) | {level})
    manifest.ids.update(ids)
    return save_manifest(settings, manifest)


def record_scenario(
    settings: Settings,
    *,
    scenario: str,
    anchor: str,
    ids: dict[str, str],
) -> Path:
    manifest = load_manifest(settings)
    manifest.anchor = anchor
    manifest.scenario = scenario
    manifest.ids.update(ids)
    return save_manifest(settings, manifest)
