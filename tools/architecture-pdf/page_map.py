#!/usr/bin/env python3
"""Map TOC entries to the pages where they occur in the content PDF.

This is deliberately a text-based second pass rather than a browser-side
calculation: Chromium renders the PDF, and pdf extraction gives us the final
page numbers after pagination, page breaks, and table header repetition have
all been resolved.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from pypdf import PdfReader


def normalize(value: str) -> str:
    value = value.replace("\u00ad", "")
    value = value.replace("\u00a0", " ")
    return re.sub(r"\s+", " ", value).strip()


def load_json(path: Path) -> dict:
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


def write_json(path: Path, payload: dict) -> None:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def find_heading(pages: list[str], needle: str, start: int) -> int | None:
    """Find the first page at or after start that contains needle."""
    if not needle:
        return None

    for candidate in (needle, needle[:48], needle[:28]):
        candidate = normalize(candidate)
        if not candidate:
            continue
        for index in range(max(0, start), len(pages)):
            if candidate in pages[index]:
                return index
    return None


def main() -> int:
    if len(sys.argv) != 4:
        print(
            "usage: page_map.py CONTENT.pdf HEADINGS.json PAGE-MAP.json",
            file=sys.stderr,
        )
        return 2

    pdf_path = Path(sys.argv[1])
    headings_path = Path(sys.argv[2])
    output_path = Path(sys.argv[3])

    payload = load_json(headings_path)
    headings = payload.get("headings") or []
    fingerprint = normalize(payload.get("contentFingerprint") or "")

    reader = PdfReader(str(pdf_path))
    pages = [normalize(page.extract_text() or "") for page in reader.pages]
    if not pages:
        raise SystemExit("error: content PDF has no pages")

    content_start: int | None = None
    if fingerprint:
        content_start = next(
            (index for index, text in enumerate(pages) if fingerprint in text),
            None,
        )

    if content_start is None:
        # Fall back to the first page that contains the first section heading
        # and enough body text to rule out the table of contents.
        first_heading = normalize(headings[0]["text"]) if headings else ""
        for index, text in enumerate(pages):
            if first_heading and first_heading in text and len(text) > 700:
                content_start = index
                break

    if content_start is None:
        # A final conservative fallback: the table of contents is the first
        # page or two, and the body follows it.
        content_start = min(2, len(pages) - 1)

    page_map: dict[str, int | None] = {}
    last_page = content_start

    for heading in headings:
        heading_id = heading.get("id")
        heading_text = normalize(heading.get("text") or "")
        if not heading_id:
            continue

        found = find_heading(pages, heading_text, last_page)
        if found is None:
            # A cross-reference can occur slightly before the actual heading;
            # search from the beginning of the body as a last resort.
            found = find_heading(pages, heading_text, content_start)

        if found is not None:
            page_map[heading_id] = found + 1
            last_page = found
        else:
            page_map[heading_id] = None

    result = {
        "contentStart": content_start + 1,
        "pageCount": len(pages),
        "pages": page_map,
    }
    write_json(output_path, result)

    mappable = sum(1 for value in page_map.values() if value is not None)
    print(
        f"Page map: content starts on PDF page {content_start + 1}; "
        f"mapped {mappable}/{len(headings)} headings."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
