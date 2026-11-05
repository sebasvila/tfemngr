#!/usr/bin/env bash
#
# Rebuild the architecture HTML from docs/architecture.md.
#
# Usage:
#   tools/architecture-html/build.sh          # rebuild build/architecture.html
#   tools/architecture-html/build.sh --check  # fail if build/architecture.html is stale
#
# Requirements:
#   - pandoc (3.x recommended)
#   - python3 (for Mermaid post-processing)
#   - curl or wget (only if docs/mermaid.min.js is missing)
#
# The generated HTML references a copied docs/mermaid.min.js in the output
# directory for offline diagram rendering. If that file is missing, the runtime
# falls back to the pinned Mermaid CDN version when the reader is online.

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd -- "$SCRIPT_DIR/../.." && pwd)"
DOCS_DIR="$ROOT_DIR/docs"

SOURCE="$DOCS_DIR/architecture.md"
OUTPUT="${ARCHITECTURE_HTML_OUTPUT:-$ROOT_DIR/build/architecture.html}"
MERMAID="$DOCS_DIR/mermaid.min.js"
TEMPLATE="$SCRIPT_DIR/template.html"
RUNTIME="$SCRIPT_DIR/runtime.js"
POSTPROCESS="$SCRIPT_DIR/postprocess.py"

TITLE="Architecture — Degree and Master Thesis Management System"

# Keep in sync with the fallback URL in runtime.js.
MERMAID_VERSION="11.17.2"
MERMAID_URL="https://cdn.jsdelivr.net/npm/mermaid@${MERMAID_VERSION}/dist/mermaid.min.js"
MERMAID_SHA256="581ed7d74bd9048d0e3a91363927d72ef22942d7722546b27f7cc29e35390eb8"

CHECK_ONLY=0

usage() {
  cat <<'EOF'
Usage: tools/architecture-html/build.sh [--check]

  (no options)  Rebuild build/architecture.html.
  --check       Rebuild into a temporary file and fail if it differs
                from build/architecture.html.

Set ARCHITECTURE_HTML_OUTPUT to write somewhere else.
EOF
}

fail() {
  echo "error: $*" >&2
  exit 1
}

hash_file() {
  local file="$1"
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$file" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$file" | awk '{print $1}'
  else
    echo ""
  fi
}

ensure_mermaid() {
  if [ -f "$MERMAID" ]; then
    local actual
    actual="$(hash_file "$MERMAID")"
    if [ -n "$actual" ] && [ "$actual" != "$MERMAID_SHA256" ]; then
      echo "warning: $MERMAID has an unexpected checksum; keeping the existing file." >&2
    fi
    return 0
  fi

  echo "Downloading Mermaid ${MERMAID_VERSION} to docs/mermaid.min.js ..."
  local tmp="$MERMAID.tmp"
  rm -f "$tmp"

  if command -v curl >/dev/null 2>&1; then
    if ! curl -fsSL --max-time 120 -o "$tmp" "$MERMAID_URL"; then
      rm -f "$tmp"
      echo "warning: could not download Mermaid; the HTML will use the CDN at runtime." >&2
      return 0
    fi
  elif command -v wget >/dev/null 2>&1; then
    if ! wget -q -O "$tmp" "$MERMAID_URL"; then
      rm -f "$tmp"
      echo "warning: could not download Mermaid; the HTML will use the CDN at runtime." >&2
      return 0
    fi
  else
    echo "warning: neither curl nor wget found; the HTML will use the CDN at runtime." >&2
    return 0
  fi

  local actual
  actual="$(hash_file "$tmp")"
  if [ -n "$actual" ] && [ "$actual" != "$MERMAID_SHA256" ]; then
    rm -f "$tmp"
    echo "warning: downloaded Mermaid checksum mismatch; leaving docs/mermaid.min.js absent." >&2
    return 0
  fi

  mv "$tmp" "$MERMAID"
  echo "Saved docs/mermaid.min.js"
}

while [ $# -gt 0 ]; do
  case "$1" in
    --check)
      CHECK_ONLY=1
      ;;
    -h|--help)
      usage
      exit 0
      ;;
    *)
      echo "error: unknown option: $1" >&2
      usage >&2
      exit 2
      ;;
  esac
  shift
done

[ -f "$SOURCE" ] || fail "source not found: $SOURCE"
[ -f "$TEMPLATE" ] || fail "template not found: $TEMPLATE"
[ -f "$RUNTIME" ] || fail "runtime not found: $RUNTIME"
[ -f "$POSTPROCESS" ] || fail "post-processing script not found: $POSTPROCESS"

command -v pandoc >/dev/null 2>&1 || fail "pandoc is required but was not found"
command -v python3 >/dev/null 2>&1 || fail "python3 is required but was not found"

build_html() {
  local destination="$1"
  local output_dir
  output_dir="$(dirname "$destination")"
  mkdir -p "$output_dir"

  pandoc "$SOURCE" \
    --from gfm \
    --to html5 \
    --standalone \
    --toc \
    --toc-depth=3 \
    --no-highlight \
    --wrap=none \
    --metadata title="$TITLE" \
    --template="$TEMPLATE" \
    --include-after-body="$RUNTIME" \
    --output="$destination"

  python3 "$POSTPROCESS" "$destination"

  if [ -f "$MERMAID" ] && ! [ "$MERMAID" -ef "$output_dir/mermaid.min.js" ]; then
    cp "$MERMAID" "$output_dir/mermaid.min.js"
  fi

  grep -q 'id="TOC"' "$destination" || fail "generated HTML has no table of contents"
  grep -q '<div class="mermaid">' "$destination" || fail "generated HTML has no Mermaid diagrams"
  grep -q 'mermaid.min.js' "$destination" || fail "generated HTML does not reference mermaid.min.js"
}

if [ "$CHECK_ONLY" -eq 1 ]; then
  [ -f "$OUTPUT" ] || fail "output not found: $OUTPUT (run the script without --check first)"

  tmpdir="$(mktemp -d)"
  trap 'rm -rf "$tmpdir"' EXIT

  build_html "$tmpdir/architecture.html" >/dev/null

  if cmp -s "$tmpdir/architecture.html" "$OUTPUT"; then
    echo "$OUTPUT is up to date."
    exit 0
  fi

  echo "$OUTPUT is stale; run tools/architecture-html/build.sh" >&2
  if command -v diff >/dev/null 2>&1; then
    diff -u "$OUTPUT" "$tmpdir/architecture.html" | head -n 60 >&2 || true
  fi
  exit 1
fi

ensure_mermaid
build_html "$OUTPUT"
echo "Built $OUTPUT"
