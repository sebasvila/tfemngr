import { readFileSync } from "node:fs";

import { describe, expect, it } from "vitest";

describe("navigation rail layout", () => {
  const css = readFileSync(`${process.cwd()}/src/styles.css`, "utf8");

  it("keeps the mobile menu trigger at the touch target", () => {
    expect(css).toMatch(/\.mobile-menu-button \{[^}]*width: 44px;[^}]*height: 44px;/);
  });

  it("pushes the public account actions to the far side", () => {
    expect(css).toMatch(/\.header-account \{[^}]*margin-left: auto;/);
  });

  it("fits the compact labels without a horizontal scrollbar", () => {
    expect(css).toMatch(
      /\.app-shell\.is-compact \{ grid-template-columns: 88px minmax\(0, 1fr\); \}/,
    );
    expect(css).toMatch(/\.app-nav \{[^}]*overflow-x: hidden;/);
    expect(css).toMatch(/\.sidebar-account \{[^}]*overflow-x: hidden;/);
  });

  it("tightens the text rail but keeps mobile touch targets", () => {
    expect(css).toMatch(/\.nav-link \{[^}]*min-height: 32px;[^}]*padding: 6px 9px;/);
    expect(css).toMatch(
      /@media \(max-width: 760px\)[\s\S]*\.nav-link \{ min-height: 44px; \}/,
    );
  });

  it("keeps the account separator above scrolled rail content", () => {
    expect(css).toMatch(/\.app-nav \{[^}]*margin: 0;[^}]*padding: 3px;/);
    expect(css).toMatch(
      /\.sidebar-bottom \{[^}]*position: relative;[^}]*z-index: 1;[^}]*background: var\(--ink\);/,
    );
  });
});
