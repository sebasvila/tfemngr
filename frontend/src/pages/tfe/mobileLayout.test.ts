import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

describe("responsive TFE layout", () => {
  const css = readFileSync(`${process.cwd()}/src/styles.css`, "utf8");

  it("switches dense TFE tables to cards at the tablet breakpoint", () => {
    expect(css).toMatch(/@media \(min-width: 761px\) and \(max-width: 980px\)/);
    expect(css).toMatch(/\.table-wrap-responsive \.data-table \{/);
    expect(css).toMatch(/\.row-actions \{[^}]*flex-wrap: wrap/);
  });

  it("gives cards a full-width title and hides empty action cells", () => {
    expect(css).toMatch(
      /\.data-table td:first-child \{[^}]*display: block;[^}]*border-bottom/,
    );
    expect(css).toMatch(/\.data-table td\.row-actions-cell:has\(\.row-actions:empty\)/);
    expect(css).not.toMatch(/grid-row: 1 \/ span 4/);
  });

  it("stacks the thesis process vertically on phones", () => {
    expect(css).toMatch(
      /@media \(max-width: 760px\)[\s\S]*\.process-track \{ grid-template-columns: 1fr; min-width: 0;/,
    );
    expect(css).toMatch(/\.stage-dot \{ top: 0; left: 0; transform: none; \}/);
  });
});
