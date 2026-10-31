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
# Requirements:
#   - pandoc
#   - chromium (or chromium-browser) for headless printing

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"
CSS="$SCRIPT_DIR/print.css"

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
  --metadata "pagetitle=$TITLE" \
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
