<div class="revision-legend">

**Revision history.** Only the latest revision is highlighted in the body; the table below is the complete record.

</div>

| # | Date | Change set | Commit |
|---|---|---|---|
| 3 | 2026-11-18 | Render Mermaid diagrams in generic PDFs and document the requirements. | `cec9d87` |
| 2 | 2026-11-02 | Title and leading metadata moved before the contents; compact serif body and lighter print styling. | `98eb04e` |
| 1 | 2026-10-26 | New tooling: generic Markdown-to-PDF helper. | `6ab8175` |

# Markdown to PDF

Render any Markdown document to a readable A4 PDF with Pandoc and headless Chromium:

```bash
make pdf DOC=docs/operations/runbook.md
```

The default output is:

```text
build/pdf/runbook.pdf
```

Choose a different path with `OUT`:

```bash
make pdf DOC=docs/guides/security-baseline.md OUT=/tmp/security-baseline.pdf
```

Or call the script directly:

```bash
tools/docs/build-pdf.sh docs/delivery/phase-0/acceptance.md build/pdf/acceptance.pdf
```

The first level-1 heading becomes the PDF title. If the paragraph immediately after it starts with bold metadata fields such as `**Status:**` or `**Scope:**`, those fields are rendered as a compact grid before the contents. The contents list follows the title block, uses up to level 3, and starts the body on a new page.

The conversion wraps long code lines, breaks tables cleanly, and preserves revision highlights. The body uses a smaller serif face with sans-serif headings, tables, and metadata for a lighter print layout. Title/meta extraction is in `pdf-title.lua`; the HTML shell is `pdf-template.html`. It is intentionally generic; <mark class="revision">Mermaid code blocks are rendered as diagrams when `docs/mermaid.min.js` is present. Tall diagrams are scaled to fit the page.</mark> Use `make architecture-pdf` for the curated architecture PDF.

## Requirements

The build needs:

- `pandoc` 3.x (with Lua filter support)
- `chromium`
- <mark class="revision">`python3` for Mermaid block post-processing</mark>
- <mark class="revision">`docs/mermaid.min.js` in the repository; required only for documents with Mermaid diagrams</mark>

If missing:

```bash
sudo apt install pandoc chromium python3
```

<mark class="revision">No repository dependencies or Python packages are needed.</mark> The print styles use the project Noto/Source Serif font stacks, which render Catalan `l·l` tightly, and fall back to DejaVu or Liberation; install `fonts-noto-core` if the Noto faces are unavailable.
