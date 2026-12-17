"""Profile-scoped manifest for the realistic-volume fixture."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from backend.config import Settings


@dataclass
class VolumeManifest:
    version: int = 1
    profile: str = "volume"
    anchor: str = ""
    seed: int = 0
    scale: int = 1
    schema_head: str = ""
    summary: dict[str, int] = field(default_factory=dict)
    ids: dict[str, str] = field(default_factory=dict)


def volume_manifest_path(settings: Settings) -> Path:
    return Path(settings.runtime_dir) / "volume" / "volume-manifest.json"


def load_volume_manifest(settings: Settings) -> VolumeManifest:
    path = volume_manifest_path(settings)
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return VolumeManifest()
    if not isinstance(payload, dict):
        return VolumeManifest()
    raw_summary = payload.get("summary", {})
    raw_ids = payload.get("ids", {})
    return VolumeManifest(
        version=int(payload.get("version", 1)),
        profile=str(payload.get("profile", "volume")),
        anchor=str(payload.get("anchor", "")),
        seed=int(payload.get("seed", 0)),
        scale=int(payload.get("scale", 1)),
        schema_head=str(payload.get("schema_head", "")),
        summary={
            str(key): int(value) for key, value in raw_summary.items() if isinstance(value, int)
        }
        if isinstance(raw_summary, dict)
        else {},
        ids={str(key): str(value) for key, value in raw_ids.items() if isinstance(value, str)}
        if isinstance(raw_ids, dict)
        else {},
    )


def save_volume_manifest(settings: Settings, manifest: VolumeManifest) -> Path:
    path = volume_manifest_path(settings)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "version": manifest.version,
                "profile": manifest.profile,
                "anchor": manifest.anchor,
                "seed": manifest.seed,
                "scale": manifest.scale,
                "schema_head": manifest.schema_head,
                "summary": dict(sorted(manifest.summary.items())),
                "ids": dict(sorted(manifest.ids.items())),
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )
    return path
