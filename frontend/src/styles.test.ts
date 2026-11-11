import { readFileSync, readdirSync } from "node:fs";

import { describe, expect, it } from "vitest";

const directory = `${process.cwd()}/src/styles`;
const layers = [
  "tokens",
  "base",
  "shell",
  "components",
  "features",
  "responsive",
];

describe("stylesheet structure", () => {
  it("declares one cascade-layer order and imports every layer", () => {
    const manifest = readFileSync(`${process.cwd()}/src/styles.css`, "utf8");
    expect(manifest).toContain(
      "@layer tokens, base, shell, components, features, responsive;",
    );
    for (const layer of layers) {
      expect(manifest).toContain(`@import "./styles/${layer}.css";`);
    }
  });

  it("wraps each source file in its named layer", () => {
    expect(readdirSync(directory).filter((file) => file.endsWith(".css")).sort()).toEqual(
      layers.map((layer) => `${layer}.css`).sort(),
    );
    for (const layer of layers) {
      expect(readFileSync(`${directory}/${layer}.css`, "utf8")).toMatch(
        new RegExp(`^@layer ${layer} \\{`),
      );
    }
  });

  it("removed the legacy phase-0 stylesheet block", () => {
    const all = layers
      .map((layer) => readFileSync(`${directory}/${layer}.css`, "utf8"))
      .join("\n");
    expect(all).not.toContain("/* Identity and administration */");
    expect(all).not.toContain("/* -------------------------------------------------------------------------\n   OficinaTFE visual system");
  });
});
