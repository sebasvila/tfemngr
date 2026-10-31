<div class="revision-legend">

<mark class="revision">New tooling.</mark> This generic Markdown-to-PDF helper was added on demand for readable local copies. It is separate from the curated architecture PDF build.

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

The conversion includes a table of contents up to level 3, wraps long code lines, breaks tables cleanly, and preserves revision highlights. It is intentionally generic; diagrams written as Mermaid code blocks remain code blocks. Use `tools/architecture-pdf/build.sh` for the curated architecture PDF.

## Requirements

The current host already has:

- `pandoc`
- `chromium`

If missing:

```bash
sudo apt install pandoc chromium
```

No repository dependencies or Python packages are needed.
