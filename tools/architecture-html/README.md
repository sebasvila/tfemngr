# Architecture HTML build

This directory contains the build assets used to render
`docs/architecture.md` as a styled, standalone HTML document.

The output is `docs/architecture.html`; it is intentionally committed so
the document can be read or shared without running the build.

## Usage

```bash
tools/architecture-html/build.sh          # rebuild docs/architecture.html
tools/architecture-html/build.sh --check  # fail if the committed HTML is stale
```

`--check` is suitable for CI: it rebuilds into a temporary file and
compares it with the committed output.

## Files

| File | Purpose |
|---|---|
| `build.sh` | The build entry point. |
| `template.html` | Pandoc HTML template with the layout, CSS, and table-of-contents structure. |
| `runtime.js` | Theme toggle, table wrapping, anchor links, table-of-contents highlighting, and Mermaid initialization. Injected into the HTML by pandoc. |
| `postprocess.py` | Converts pandoc's `<pre class="mermaid">` blocks into the `<div class="mermaid">` elements Mermaid renders. |

## Revision markers

Changed material is marked in the Markdown source so reviewers can see what
is new or revised:

- use `<mark class="revision">...</mark>` for inline changes;
- use `<div class="revision">...</div>` for block changes.

The template styles these with an amber background and a left changebar.
Keep the marks in the source; the generated HTML inherits them.

## Requirements

- [pandoc](https://pandoc.org/) 3.x (the script uses a custom template, `--toc`, and `--include-after-body`)
- Python 3.9 or newer
- `curl` or `wget` only when `docs/mermaid.min.js` is missing and needs to be downloaded

## Mermaid diagrams

The generated HTML references `docs/mermaid.min.js` for offline diagram
rendering. If that file is absent, the page falls back to the pinned
Mermaid CDN version in `runtime.js` when the reader is online. If neither
is available, the diagram source remains visible as a code block.

The build script downloads Mermaid `11.17.2` from jsDelivr and verifies
its SHA-256 checksum when `docs/mermaid.min.js` is missing. Update
`MERMAID_VERSION`, `MERMAID_URL`, and `MERMAID_SHA256` in `build.sh`
together with the fallback URL in `runtime.js` when upgrading Mermaid.

## Adding a new Markdown file

The script is intentionally specific to the architecture document. To
render another Markdown file with the same styling, copy the script or
parameterize `SOURCE` and `OUTPUT`; the template and runtime are generic.
