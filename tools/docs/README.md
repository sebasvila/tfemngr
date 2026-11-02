<div class="revision-legend">

<mark class="revision">New tooling.</mark> This generic Markdown-to-PDF helper was added on demand for readable local copies. It is separate from the curated architecture PDF build.

<mark class="revision">Update:</mark> the title and leading metadata now appear before the contents, with a compact serif body and lighter print styling.

</div>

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

The conversion wraps long code lines, breaks tables cleanly, and preserves revision highlights. The body uses a smaller serif face with sans-serif headings, tables, and metadata for a lighter print layout. Title/meta extraction is in `pdf-title.lua`; the HTML shell is `pdf-template.html`. It is intentionally generic; diagrams written as Mermaid code blocks remain code blocks. Use `tools/architecture-pdf/build.sh` for the curated architecture PDF.

## Requirements

The current host already has:

- `pandoc` 3.x (with Lua filter support)
- `chromium`

If missing:

```bash
sudo apt install pandoc chromium
```

No repository dependencies or Python packages are needed. The print styles prefer the Liberation fonts and fall back to DejaVu; install `fonts-liberation` if neither is available.
