import { describe, expect, it } from "vitest";

import { readStyles } from "../../test/styles";

describe("responsive TFE layout", () => {
  const css = readStyles();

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

  it("uses a two-column fork for the thesis process on phones", () => {
    expect(css).toMatch(
      /\.process-mobile-branches \{[^}]*grid-template-columns: minmax\(0, 1fr\) minmax\(0, 1fr\);/,
    );
    expect(css).toMatch(
      /\.process-mobile-branches::before \{[^}]*repeating-linear-gradient\(90deg/,
    );
  });
});
