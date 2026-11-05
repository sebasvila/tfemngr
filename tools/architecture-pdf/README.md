# Architecture PDF build

`build/architecture.pdf` is a print-oriented rendering of
`docs/architecture.md`. The Markdown source remains the source of truth.
`build/architecture.html` and `build/architecture.pdf` are generated build
artifacts; do not edit either by hand.

## Build

```bash
make architecture-pdf
```

The command first rebuilds `build/architecture.html` through
`tools/architecture-html/build.sh`, then renders the PDF to
`build/architecture.pdf`.

To write the PDF somewhere else:

```bash
ARCHITECTURE_PDF_OUTPUT=/tmp/architecture.pdf tools/architecture-pdf/build.sh
```

## What the PDF adds

The PDF is not a raw browser print. The build applies a dedicated print
stylesheet and a small DOM transformation:

- a dark A4 cover with document status, date, source, and requirements;
- a two-column contents page with section numbers and page references;
- running headers, document footer, and `Page X of Y` numbering;
- page breaks before each top-level section;
- repeated table headers and print-sized tables, including a smaller layout
  for tables with seven or more columns;
- figure captions for the seven Mermaid diagrams;
- revision marks from the Markdown source, when present (amber inline highlights and block changebars);
- PDF bookmarks for the contents, sections, and subsections;
- PDF page labels so the cover is labelled `Cover` and content starts at 1.

Mermaid is rendered by Chromium before printing, so the diagrams are vector
graphics in the PDF rather than screenshots.

## Requirements

- `pandoc`, `python3`, and the HTML build dependencies;
- Node.js with Playwright (`npm install --global playwright`, or Debian's
  `node-playwright` package);
- Chromium (the build uses `chromium` from `PATH`, or `CHROMIUM_PATH`);
- `pypdf` (`sudo apt install python3-pypdf` or `python3 -m pip install pypdf`).

The repository bootstrap installs these host tools. The build is intentionally
not a byte-for-byte freshness check. Chromium PDFs can contain build-dependent
metadata and structure. Regenerate the PDF when the architecture or the print
styles change.

## Files

- `build.sh` — orchestrates the HTML rebuild, PDF rendering passes, and merge.
- `build.cjs` — Chromium/Playwright renderer and print DOM transformation.
- `print.css` — A4 Paged Media layout, typography, tables, diagrams, and TOC.
- `cover.html` — cover page template.
- `page_map.py` — extracts final heading page numbers from the content PDF for
  the TOC and bookmarks.
- `merge.py` — combines the cover and content PDFs, adds metadata, bookmarks,
  and page labels.

The two-pass TOC flow is deliberate: Chromium does not implement
`target-counter()` reliably, so the content is rendered once with empty page
fields, the final pages are extracted with `pypdf`, and the TOC is rendered
again with the resolved numbers. The page-number column has a fixed width, so
filling it in does not change pagination.
