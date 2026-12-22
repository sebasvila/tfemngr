#!/usr/bin/env bash
#
# Render one Markdown document to a readable A4 PDF.
#
# Usage:
#   tools/docs/build-pdf.sh docs/operations/runbook.md
#   tools/docs/build-pdf.sh docs/operations/runbook.md docs/runbook.pdf
#
# The default output is build/pdf/<document>.pdf. Set PDF_OUT to override it.
#
# The first level-1 heading becomes the document title. A leading bold
# metadata paragraph is rendered before the table of contents. The PDF uses
# a compact serif body and sans-serif headings for screen/print readability.
#
# Set PDF_TEMPLATE to use a localized print template. Without it, Catalan
# manuals (docs/manuals/*.ca.md) use tools/docs/pdf-template-ca.html and other
# documents use tools/docs/pdf-template.html. Set PDF_FROM=markdown when the
# source uses Pandoc Markdown image attributes or implicit figures.
#
# Requirements:
#   - pandoc 3.x with Lua filter support
#   - chromium (or chromium-browser) for headless printing
#   - python3 and docs/mermaid.min.js only for documents with Mermaid diagrams

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"
CSS="$SCRIPT_DIR/print.css"
TITLE_FILTER="$SCRIPT_DIR/pdf-title.lua"
MERMAID="$ROOT_DIR/docs/mermaid.min.js"
POSTPROCESS="$ROOT_DIR/tools/architecture-html/postprocess.py"
FROM="${PDF_FROM:-gfm}"

usage() {
  cat <<'EOF'
Usage: tools/docs/build-pdf.sh DOCUMENT [OUTPUT]

  DOCUMENT   Markdown file to render, for example docs/operations/runbook.md.
  OUTPUT     Optional PDF path. Defaults to build/pdf/<document>.pdf.
             PDF_OUT is also accepted as an environment override.
  PDF_TEMPLATE Optional Pandoc HTML template path.
  PDF_FROM   Optional Pandoc input format. Defaults to gfm.
EOF
}

fail() {
  echo "error: $*" >&2
  exit 1
}

if [ "${1:-}" = "-h" ] || [ "${1:-}" = "--help" ]; then
  usage
  exit 0
fi

[ $# -ge 1 ] || {
  usage >&2
  exit 2
}

DOC="$1"
OUTPUT="${2:-${PDF_OUT:-}}"

if [ -n "${PDF_TEMPLATE:-}" ]; then
  TEMPLATE="$PDF_TEMPLATE"
else
  case "$DOC" in
    docs/manuals/*.ca.md|*/docs/manuals/*.ca.md)
      TEMPLATE="$SCRIPT_DIR/pdf-template-ca.html"
      ;;
    *)
      TEMPLATE="$SCRIPT_DIR/pdf-template.html"
      ;;
  esac
fi

case "$DOC" in
  /*) ;;
  *) DOC="$ROOT_DIR/$DOC" ;;
esac

[ -f "$DOC" ] || fail "Markdown file not found: $DOC"
[ -f "$CSS" ] || fail "print stylesheet not found: $CSS"
[ -f "$TEMPLATE" ] || fail "print template not found: $TEMPLATE"
[ -f "$TITLE_FILTER" ] || fail "title filter not found: $TITLE_FILTER"

command -v pandoc >/dev/null 2>&1 ||
  fail "pandoc is required; install it with: sudo apt install pandoc"

CHROMIUM_BIN="$(command -v chromium || command -v chromium-browser || true)"
[ -n "$CHROMIUM_BIN" ] ||
  fail "chromium is required; install it with: sudo apt install chromium"

if [ -z "$OUTPUT" ]; then
  OUTPUT="$ROOT_DIR/build/pdf/$(basename "$DOC" .md).pdf"
else
  case "$OUTPUT" in
    /*) ;;
    *) OUTPUT="$ROOT_DIR/$OUTPUT" ;;
  esac
fi

mkdir -p "$(dirname -- "$OUTPUT")"

TMPDIR_PDF="$(mktemp -d "${TMPDIR:-/tmp}/tfemngr-pdf.XXXXXX")"
cleanup() {
  rm -rf "$TMPDIR_PDF"
}
trap cleanup EXIT

HTML="$TMPDIR_PDF/document.html"
HEADER="$TMPDIR_PDF/header.html"
TITLE="$(basename "$DOC" .md)"
case "$DOC" in
  "$ROOT_DIR"/*) DOC_REL="${DOC#"$ROOT_DIR"/}" ;;
  *) DOC_REL="$DOC" ;;
esac

{
  echo '<style>'
  cat "$CSS"
  echo '</style>'
} > "$HEADER"

pandoc "$DOC" \
  --from="$FROM" \
  --to=html5 \
  --standalone \
  --toc \
  --toc-depth=3 \
  --wrap=none \
  --embed-resources \
  --resource-path="$(dirname "$DOC"):$ROOT_DIR" \
  --metadata "title=$TITLE" \
  --metadata "source=$DOC_REL" \
  --metadata "toc-title=Contents" \
  --template="$TEMPLATE" \
  --lua-filter="$TITLE_FILTER" \
  --include-in-header="$HEADER" \
  --output="$HTML"

MERMAID_RENDER=0
if grep -q 'class="mermaid"' "$HTML"; then
  command -v python3 >/dev/null 2>&1 ||
    fail "python3 is required to render Mermaid diagrams"

  [ -f "$MERMAID" ] ||
    fail "Mermaid is missing: $MERMAID (run make architecture-html once to fetch it)"
  [ -f "$POSTPROCESS" ] ||
    fail "Mermaid postprocessor is missing: $POSTPROCESS"

  python3 "$POSTPROCESS" "$HTML" >/dev/null
  cp "$MERMAID" "$TMPDIR_PDF/mermaid.min.js"

  python3 - "$HTML" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
snippet = """<script src="mermaid.min.js"></script>
<script>
  window.mermaid.initialize({
    startOnLoad: false,
    securityLevel: "loose",
    theme: "neutral",
    flowchart: { useMaxWidth: true, htmlLabels: true, curve: "basis" },
    sequence: { useMaxWidth: true, wrap: true, mirrorActors: false }
  });
  window.__mermaidReady = window.mermaid.run({ querySelector: ".mermaid" })
    .catch(function (error) { console.error("Mermaid rendering failed", error); });
</script>
"""
if "</body>" not in text:
    raise SystemExit("generated HTML has no closing </body>")
path.write_text(text.replace("</body>", snippet + "</body>"), encoding="utf-8")
PY

  MERMAID_RENDER=1
fi

CHROME_FLAGS=(
  --headless
  --disable-gpu
  --disable-dev-shm-usage
  --no-pdf-header-footer
  --user-data-dir="$TMPDIR_PDF/chromium"
)

if [ "$MERMAID_RENDER" -eq 1 ]; then
  CHROME_FLAGS+=(
    --virtual-time-budget=60000
    --run-all-compositor-stages-before-draw
  )
fi

if [ "$(id -u)" -eq 0 ]; then
  CHROME_FLAGS+=(--no-sandbox)
fi

# Catalan manuals are paginated for double-sided printing: the cover occupies
# its own sheet, the index starts on a new sheet, the introduction and revision
# history occupy whole sheets, and the rest of the document follows
# continuously. Render a probe first to measure the front matter, then insert
# blank pages where parity requires them and render the final PDF.
if [ "$TEMPLATE" = "$SCRIPT_DIR/pdf-template-ca.html" ]; then
  command -v python3 >/dev/null 2>&1 ||
    fail "python3 is required for manual pagination"
  python3 -c 'import pypdf' >/dev/null 2>&1 ||
    fail "pypdf is required for manual pagination; install it with python3 -m pip install pypdf"

  PROBE="$TMPDIR_PDF/probe.pdf"
  "$CHROMIUM_BIN" "${CHROME_FLAGS[@]}" --print-to-pdf="$PROBE" "file://$HTML" >/dev/null 2>&1
  [ -s "$PROBE" ] || fail "Chromium did not produce a probe PDF"

  python3 - "$PROBE" "$HTML" <<'PAGINATE'
from pathlib import Path
import sys

from pypdf import PdfReader

probe = Path(sys.argv[1])
html_path = Path(sys.argv[2])
reader = PdfReader(str(probe))
pages = reader.pages


def has_internal_link(page) -> bool:
    annots = page.get("/Annots")
    if not annots:
        return False
    for ref in annots:
        try:
            annot = ref.get_object()
        except Exception:
            continue
        if annot.get("/Subtype") == "/Link" and annot.get("/Dest") is not None:
            return True
    return False


if len(pages) < 4:
    raise SystemExit("manual pagination: probe PDF is too short")

# Template invariants: page 0 is the cover and page 1 is its blank verso;
# the table of contents starts on page index 2.
toc_start = 2
toc_pages = 0
while toc_start + toc_pages < len(pages) and has_internal_link(pages[toc_start + toc_pages]):
    toc_pages += 1
if toc_pages == 0:
    raise SystemExit("manual pagination: could not identify the index pages")

frontmatter_start = toc_start + toc_pages
chapter_page = None
for name, dest in reader.named_destinations.items():
    if "1-com-llegir-aquest-manual" in name:
        chapter_page = reader.get_destination_page_number(dest)
        break
if chapter_page is None:
    for index in range(frontmatter_start, len(pages)):
        text = pages[index].extract_text() or ""
        if "1. Com llegir aquest manual" in text:
            chapter_page = index
            break
if chapter_page is None:
    raise SystemExit("manual pagination: could not locate the first chapter")

frontmatter_pages = chapter_page - frontmatter_start
if frontmatter_pages < 1:
    raise SystemExit("manual pagination: could not measure the front matter")

text = html_path.read_text(encoding="utf-8")
for marker in ("<!--DOC_TOC_END-->", "<!--DOC_FRONTMATTER_END-->"):
    if marker not in text:
        raise SystemExit(f"manual pagination: missing marker {marker}")

blank = '<div class="doc-blank-page" aria-hidden="true"></div>'
replace_toc = blank if toc_pages % 2 == 1 else ""
replace_frontmatter = blank if frontmatter_pages % 2 == 1 else ""
text = text.replace("<!--DOC_TOC_END-->", replace_toc, 1)
text = text.replace("<!--DOC_FRONTMATTER_END-->", replace_frontmatter, 1)
html_path.write_text(text, encoding="utf-8")
print(
    f"Manual pagination: index={toc_pages} page(s), "
    f"front matter={frontmatter_pages} page(s), "
    f"blank after index={bool(replace_toc)}, "
    f"blank after front matter={bool(replace_frontmatter)}"
)
PAGINATE
fi

"$CHROMIUM_BIN" "${CHROME_FLAGS[@]}" --print-to-pdf="$OUTPUT" "file://$HTML" >/dev/null 2>&1

[ -s "$OUTPUT" ] || fail "Chromium did not produce a PDF at $OUTPUT"

echo "Wrote $OUTPUT"
