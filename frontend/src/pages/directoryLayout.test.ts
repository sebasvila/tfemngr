import { describe, expect, it } from "vitest";

import { readStyles } from "../test/styles";

describe("directory layout", () => {
  const css = readStyles();

  it("overlays the row menu instead of moving its trigger", () => {
    expect(css).toMatch(
      /\.directory-table-wrap \.row-menu-panel \{[^}]*position: absolute;[^}]*right: 0;/,
    );
  });
});
