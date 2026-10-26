#!/usr/bin/env python3
"""Post-process the HTML produced by pandoc.

Pandoc renders fenced ```mermaid blocks as:

    <pre class="mermaid"><code>...graph source...</code></pre>

Mermaid expects the graph source directly inside an element with class
"mermaid". This script converts the former into:

    <div class="mermaid">...graph source...</div>

The graph source keeps its HTML escaping; Mermaid reads textContent and
decodes entities before parsing the diagram.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

MERMAID_BLOCK = re.compile(
    r'<pre class="mermaid"><code>(?P<source>.*?)</code></pre>',
    re.DOTALL,
)


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: postprocess.py <html-file>", file=sys.stderr)
        return 2

    path = Path(sys.argv[1])
    if not path.is_file():
        print(f"error: file not found: {path}", file=sys.stderr)
        return 1

    text = path.read_text(encoding="utf-8")
    text, replacements = MERMAID_BLOCK.subn(
        lambda match: '<div class="mermaid">' + match.group("source") + "</div>",
        text,
    )
    path.write_text(text, encoding="utf-8")

    print(f"postprocess: converted {replacements} Mermaid block(s)")
    if replacements == 0:
        print(
            "warning: no Mermaid blocks were found; check the Markdown fences.",
            file=sys.stderr,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
