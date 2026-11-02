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
# Requirements:
#   - pandoc 3.x with Lua filter support
#   - chromium (or chromium-browser) for headless printing

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"
CSS="$SCRIPT_DIR/print.css"
TEMPLATE="$SCRIPT_DIR/pdf-template.html"
TITLE_FILTER="$SCRIPT_DIR/pdf-title.lua"

usage() {
  cat <<'EOF'
Usage: tools/docs/build-pdf.sh DOCUMENT [OUTPUT]

  DOCUMENT   Markdown file to render, for example docs/operations/runbook.md.
  OUTPUT     Optional PDF path. Defaults to build/pdf/<document>.pdf.
             PDF_OUT is also accepted as an environment override.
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
  --from=gfm \
  --to=html5 \
  --standalone \
  --toc \
  --toc-depth=3 \
  --wrap=none \
  --metadata "title=$TITLE" \
  --metadata "source=$DOC_REL" \
  --metadata "toc-title=Contents" \
  --template="$TEMPLATE" \
  --lua-filter="$TITLE_FILTER" \
  --include-in-header="$HEADER" \
  --output="$HTML"

CHROME_FLAGS=(
  --headless
  --disable-gpu
  --disable-dev-shm-usage
  --no-pdf-header-footer
  --user-data-dir="$TMPDIR_PDF/chromium"
  --print-to-pdf="$OUTPUT"
)

if [ "$(id -u)" -eq 0 ]; then
  CHROME_FLAGS+=(--no-sandbox)
fi

"$CHROMIUM_BIN" "${CHROME_FLAGS[@]}" "file://$HTML" >/dev/null 2>&1

[ -s "$OUTPUT" ] || fail "Chromium did not produce a PDF at $OUTPUT"

echo "Wrote $OUTPUT"
