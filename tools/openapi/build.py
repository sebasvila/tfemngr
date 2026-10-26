"""Generate the OpenAPI contract from the FastAPI application."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "docs" / "openapi.json"


def render_openapi() -> str:
    """Return the deterministic OpenAPI document."""

    from backend.main import app

    return json.dumps(app.openapi(), indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help=f"output path (default: {DEFAULT_OUTPUT})",
    )
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail when the committed document differs from the application schema",
    )
    args = parser.parse_args()

    rendered = render_openapi()
    output: Path = args.output
    if args.check:
        if not output.exists():
            print(f"missing generated OpenAPI document: {output}", file=sys.stderr)
            return 1
        if output.read_text(encoding="utf-8") != rendered:
            print(
                f"generated OpenAPI document is stale: {output}\n"
                "Run 'make openapi' and commit the result.",
                file=sys.stderr,
            )
            return 1
        print(f"OpenAPI document is current: {output}")
        return 0

    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(rendered, encoding="utf-8")
    print(f"wrote {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
