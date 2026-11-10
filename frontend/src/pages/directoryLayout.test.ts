import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

describe("directory layout", () => {
  const css = readFileSync(`${process.cwd()}/src/styles.css`, "utf8");

  it("overlays the row menu instead of moving its trigger", () => {
    expect(css).toMatch(
      /\.directory-table-wrap \.row-menu-panel \{[^}]*position: absolute;[^}]*right: 0;/,
    );
  });
});
