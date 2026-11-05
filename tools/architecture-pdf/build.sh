#!/usr/bin/env bash
#
# Rebuild build/architecture.pdf from docs/architecture.md.
#
# The PDF is a print-oriented rendering of the same generated HTML that
# browsers use. It adds a cover, a two-column contents page, running headers
# and footers, figure captions, and PDF bookmarks.
#
# Usage:
#   tools/architecture-pdf/build.sh
#
# Override the output paths with ARCHITECTURE_PDF_OUTPUT and
# ARCHITECTURE_HTML_OUTPUT if needed.
#
# Requirements:
#   - pandoc, python3 (for the HTML build)
#   - node and Playwright
#   - chromium (set CHROMIUM_PATH if it is not on PATH)
#   - pypdf (python3 -m pip install pypdf or sudo apt install python3-pypdf)
#
# The HTML source of truth is docs/architecture.md. The HTML is rebuilt first
# so the PDF can never be produced from a stale architecture page.

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"
DOCS_DIR="$ROOT_DIR/docs"
HTML="${ARCHITECTURE_HTML_OUTPUT:-$ROOT_DIR/build/architecture.html}"
OUTPUT="${ARCHITECTURE_PDF_OUTPUT:-$ROOT_DIR/build/architecture.pdf}"

fail() {
  echo "error: $*" >&2
  exit 1
}

command -v pandoc >/dev/null 2>&1 || fail "pandoc is required but was not found"
command -v python3 >/dev/null 2>&1 || fail "python3 is required but was not found"
command -v node >/dev/null 2>&1 || fail "node is required but was not found"

python3 -c 'import pypdf' >/dev/null 2>&1 ||
  fail "pypdf is required; install it with: python3 -m pip install pypdf"

CHROMIUM_PATH="${CHROMIUM_PATH:-$(command -v chromium || command -v chromium-browser || true)}"
[ -n "$CHROMIUM_PATH" ] || fail "chromium is required but was not found (set CHROMIUM_PATH)"
export CHROMIUM_PATH

NODE_GLOBAL_ROOT="$(npm root -g 2>/dev/null || true)"
if [ -n "$NODE_GLOBAL_ROOT" ]; then
  export NODE_PATH="${NODE_PATH:+$NODE_PATH:}$NODE_GLOBAL_ROOT"
fi
if [ -d /usr/share/nodejs ]; then
  export NODE_PATH="${NODE_PATH:+$NODE_PATH:}/usr/share/nodejs"
fi
node -e 'require("playwright")' >/dev/null 2>&1 ||
  fail "playwright is required; install it with: npm install --global playwright"

mkdir -p "$(dirname -- "$HTML")" "$(dirname -- "$OUTPUT")"

# Keep the HTML deliverable in sync with the Markdown source.
ARCHITECTURE_HTML_OUTPUT="$HTML" "$ROOT_DIR/tools/architecture-html/build.sh"

tmpdir="$(mktemp -d "${TMPDIR:-/tmp}/architecture-pdf.XXXXXX")"
trap 'rm -rf "$tmpdir"' EXIT

COVER="$tmpdir/cover.pdf"
CONTENT="$tmpdir/content.pdf"
HEADINGS="$tmpdir/headings.json"
PAGE_MAP=""
STABLE=0

for pass in 1 2 3; do
  node_args=(
    "$SCRIPT_DIR/build.cjs"
    --html "$HTML"
    --cover "$COVER"
    --content "$CONTENT"
    --headings "$HEADINGS"
  )

  if [ -n "$PAGE_MAP" ]; then
    node_args+=(--page-map "$PAGE_MAP")
  fi

  node "${node_args[@]}"

  next_map="$tmpdir/page-map-$pass.json"
  python3 "$SCRIPT_DIR/page_map.py" "$CONTENT" "$HEADINGS" "$next_map"

  if [ -n "$PAGE_MAP" ] && cmp -s "$PAGE_MAP" "$next_map"; then
    cp "$next_map" "$tmpdir/page-map.json"
    STABLE=1
    break
  fi

  PAGE_MAP="$next_map"
done

if [ "$STABLE" -eq 0 ]; then
  cp "$PAGE_MAP" "$tmpdir/page-map.json"
  echo "warning: TOC page numbers did not converge; using the final mapping." >&2
fi

python3 "$SCRIPT_DIR/merge.py" \
  --cover "$COVER" \
  --content "$CONTENT" \
  --headings "$HEADINGS" \
  --page-map "$tmpdir/page-map.json" \
  --output "$OUTPUT"

if command -v qpdf >/dev/null 2>&1; then
  qpdf --check "$OUTPUT" >/dev/null ||
    fail "the generated PDF did not pass qpdf --check"
fi

PAGE_COUNT="$(python3 - "$OUTPUT" <<'PY'
import sys
from pypdf import PdfReader
print(len(PdfReader(sys.argv[1]).pages))
PY
)"

echo "Built $OUTPUT ($PAGE_COUNT pages)"
