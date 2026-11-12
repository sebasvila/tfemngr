import { describe, expect, it } from "vitest";

import { readStyles } from "../test/styles";

describe("directory layout", () => {
  const css = readStyles();

  it("renders row menus as a fixed overlay", () => {
    expect(css).toMatch(/\.row-menu-panel \{[^}]*position: fixed;/);
    expect(css).toMatch(/\.row-menu-panel \{[^}]*z-index: 90;/);
  });
});
