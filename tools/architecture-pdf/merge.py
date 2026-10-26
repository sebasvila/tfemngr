#!/usr/bin/env python3
"""Combine the cover and content PDFs and add PDF navigation metadata."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from pypdf import PdfReader, PdfWriter
from pypdf.constants import PageLabelStyle


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cover", required=True)
    parser.add_argument("--content", required=True)
    parser.add_argument("--headings", required=True)
    parser.add_argument("--page-map", required=True)
    parser.add_argument("--output", required=True)
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    cover_path = Path(args.cover)
    content_path = Path(args.content)
    headings_path = Path(args.headings)
    page_map_path = Path(args.page_map)
    output_path = Path(args.output)

    payload = json.loads(headings_path.read_text(encoding="utf-8"))
    page_map = json.loads(page_map_path.read_text(encoding="utf-8"))
    mapped_pages = page_map.get("pages") or {}

    cover_reader = PdfReader(str(cover_path))
    content_reader = PdfReader(str(content_path))
    cover_count = len(cover_reader.pages)
    content_count = len(content_reader.pages)

    writer = PdfWriter()
    for page in cover_reader.pages:
        writer.add_page(page)
    for page in content_reader.pages:
        writer.add_page(page)

    title = (
        payload.get("fullTitle")
        or payload.get("title")
        or "Architecture Proposal — Degree and Master Thesis Management System"
    )
    writer.add_metadata(
        {
            "/Title": title,
            "/Subject": (
                "Architecture proposal for the Degree and Master Thesis "
                "Management System"
            ),
            "/Keywords": (
                "architecture, thesis management, FastAPI, React, SQLite, "
                "degree, master, defence, evaluation"
            ),
            "/Creator": "tools/architecture-pdf/build.sh",
            "/Producer": "Chromium and pypdf",
        }
    )

    # Bookmarks mirror the table of contents. A section's TOC page number is
    # already 1-based within the content PDF; the cover shifts page indexes by
    # exactly cover_count pages.
    root = writer.add_outline_item(title, 0, is_open=True)
    if content_count:
        writer.add_outline_item("Contents", cover_count, parent=root)

    current_section = None
    for heading in payload.get("headings") or []:
        content_page = mapped_pages.get(heading.get("id"))
        if not isinstance(content_page, int):
            continue
        if content_page < 1 or content_page > content_count:
            continue

        page_index = cover_count + content_page - 1
        level = int(heading.get("level") or 2)
        heading_title = heading.get("text") or "Untitled section"

        if level == 2:
            current_section = writer.add_outline_item(
                heading_title,
                page_index,
                parent=root,
                bold=True,
                is_open=True,
            )
        else:
            writer.add_outline_item(
                heading_title,
                page_index,
                parent=current_section or root,
            )

    # Keep the viewer's page labels aligned with the printed page numbers:
    # the cover is labelled "Cover" and the content starts from page 1.
    if cover_count:
        try:
            writer.set_page_label(
                0,
                cover_count - 1,
                style=None,
                prefix="Cover",
            )
        except Exception:
            pass
    if content_count:
        writer.set_page_label(
            cover_count,
            cover_count + content_count - 1,
            style=PageLabelStyle.DECIMAL,
            start=1,
        )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("wb") as handle:
        writer.write(handle)

    print(
        f"Merged {cover_count} cover page and {content_count} content pages "
        f"into {output_path}."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
