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

  it("keeps the free Noto faces ahead of platform-only fallbacks", () => {
    const tokens = readFileSync(`${directory}/tokens.css`, "utf8");
    const value = (name: string) => {
      const match = tokens.match(new RegExp(`--${name}: ([^;]+);`));
      expect(match).not.toBeNull();
      return match?.[1] ?? "";
    };
    const sans = value("sans");
    const serif = value("serif");
    const mono = value("mono");

    expect(sans.indexOf('"Noto Sans"')).toBeGreaterThan(-1);
    expect(sans.indexOf('"Noto Sans"')).toBeLessThan(
      sans.indexOf('"Segoe UI"'),
    );
    expect(serif.indexOf('"Source Serif 4"')).toBeGreaterThan(-1);
    expect(serif.indexOf('"Noto Serif"')).toBeGreaterThan(-1);
    expect(serif.indexOf('"Source Serif 4"')).toBeLessThan(
      serif.indexOf('"Noto Serif"'),
    );
    expect(serif.indexOf('"Noto Serif"')).toBeLessThan(
      serif.indexOf('"Palatino Linotype"'),
    );
    expect(mono.indexOf('"Noto Sans Mono"')).toBeGreaterThan(-1);
    expect(mono.indexOf('"Noto Sans Mono"')).toBeLessThan(
      mono.indexOf("Consolas"),
    );
  });

  it("routes component monospace through the mono token", () => {
    const components = readFileSync(`${directory}/components.css`, "utf8");
    expect(components).not.toContain("ui-monospace");
    expect(components).toContain("font-family: var(--mono);");
  });

  it("keeps title counters beside their titles", () => {
    const components = readFileSync(`${directory}/components.css`, "utf8");
    const features = readFileSync(`${directory}/features.css`, "utf8");
    expect(components).toContain(".title-with-count {");
    expect(components).toContain(
      ".panel-heading > .count-chip { margin-right: auto; }",
    );
    expect(features).not.toMatch(
      /\.nav-count \{[^}]*margin-left: auto;/s,
    );
  });

  it("styles compact facts lists as wrapping inline label/value rows", () => {
    const components = readFileSync(`${directory}/components.css`, "utf8");
    expect(components).toMatch(/\.facts,\s*\.facts-tight \{[^}]*display: grid;/s);
    expect(components).toMatch(
      /\.facts div,\s*\.facts-tight div \{[^}]*display: flex;[^}]*flex-wrap: wrap;/s,
    );
    expect(components).toMatch(
      /\.facts dt,\s*\.facts-tight dt \{[^}]*text-transform: uppercase;/s,
    );
    expect(components).toMatch(
      /\.facts dd,\s*\.facts-tight dd \{[^}]*min-width: 0;[^}]*overflow-wrap: anywhere;/s,
    );
  });

  it("uses quiet inline required/optional markers with a two-tone cue", () => {
    const tokens = readFileSync(`${directory}/tokens.css`, "utf8");
    expect(tokens).toContain("--requirement-size: .6875rem;");
    expect(tokens).toContain("--requirement-weight: 600;");
    expect(tokens).toContain("--requirement-line-height: 1.35;");
    expect(tokens).toContain("--requirement-gap: .35rem;");
    expect(tokens).toContain("--requirement-required: var(--accent);");
    expect(tokens).toContain("--requirement-optional: var(--muted);");

    const components = readFileSync(`${directory}/components.css`, "utf8");
    expect(components).toMatch(
      /\.field-label \{[^}]*display: inline-flex;[^}]*flex-wrap: wrap;[^}]*align-items: baseline;/s,
    );
    expect(components).toMatch(
      /\.field-requirement \{[^}]*font-size: var\(--requirement-size\);[^}]*font-weight: var\(--requirement-weight\);[^}]*text-transform: lowercase;/s,
    );
    expect(components).toContain(
      ".field-requirement.is-required {\n  color: var(--requirement-required);\n}",
    );
    expect(components).toContain(
      ".field-requirement.is-optional {\n  color: var(--requirement-optional);\n}",
    );

    const features = readFileSync(`${directory}/features.css`, "utf8");
    expect(features).not.toContain(".req-tag");
    expect(features).not.toContain(".opt-tag");
  });

  it("uses one canonical panel title rule and keeps documented exceptions", () => {
    const tokens = readFileSync(`${directory}/tokens.css`, "utf8");
    expect(tokens).toContain("--panel-title-size: 1.35rem;");
    expect(tokens).toContain("--panel-title-mobile-size: 1.2rem;");
    expect(tokens).toContain("--panel-title-line-height: 1.08;");
    expect(tokens).toContain("--panel-title-weight: 600;");
    expect(tokens).toContain("--panel-title-letter-spacing: -.035em;");
    expect(tokens).toContain("--panel-heading-gap: 14px;");

    const components = readFileSync(`${directory}/components.css`, "utf8");
    expect(components).toMatch(
      /\.panel-heading h2,\s*\.panel-title \{[^}]*font-family: var\(--serif\);[^}]*font-size: var\(--panel-title-size\);[^}]*font-weight: var\(--panel-title-weight\);[^}]*letter-spacing: var\(--panel-title-letter-spacing\);[^}]*line-height: var\(--panel-title-line-height\);/s,
    );
    expect(components).toContain(
      ".panel-heading .panel-note-copy {\n  margin-bottom: 0;\n}",
    );
    expect(components).toContain("gap: var(--panel-heading-gap);");
    expect(components).toContain("margin-bottom: var(--panel-heading-gap);");

    const responsive = readFileSync(`${directory}/responsive.css`, "utf8");
    expect(responsive).toContain(
      ".panel-heading h2, .panel-title { font-size: var(--panel-title-mobile-size); }",
    );
    expect(responsive).toContain(
      ".panel-heading:has(.filter-row),\n  .panel-heading:has(.panel-heading-actions) { flex-direction: column; align-items: stretch; }",
    );

    const features = readFileSync(`${directory}/features.css`, "utf8");
    for (const removed of [
      ".thesis-detail .panel h2",
      ".security-card .panel-heading h2",
      ".my-thesis-next-action h3",
      ".my-thesis-committee-defence .panel-heading h3",
      ".registrar-actions-panel h2",
      ".account-summary-identity h2",
      ".scheme-rubric-title",
    ]) {
      expect(features).not.toContain(removed);
    }
    expect(features).toContain(".home-state-copy h2 {");
    expect(features).toContain(".home-task-card h3 {");
    expect(features).toContain(
      ".process-mobile-stage.is-done .process-mobile-rail { background: var(--ok); }",
    );
    expect(features).toContain(
      ".process-mobile-stage.is-current .process-mobile-rail { background: var(--amber); }",
    );
    expect(features).not.toContain("linear-gradient(var(--ok) 0 60%");
    expect(features).not.toContain("linear-gradient(var(--ok) 0 42%");
    expect(features).not.toContain("linear-gradient(var(--ok) 0 22%");
  });


  it("styles compact textarea counters and line-preserving read-only text", () => {
    const components = readFileSync(`${directory}/components.css`, "utf8");
    expect(components).toContain(
      ".field-meta { display: flex; align-items: baseline; justify-content: space-between; gap: 4px 12px; flex-wrap: wrap; }",
    );
    expect(components).toMatch(/\.field-counter \{[^}]*margin-left: auto;[^}]*color: var\(--muted\);/s);
    expect(components).toMatch(/\.readonly-text,\s*\.readonly-note,\s*\.readonly-cell \{[^}]*white-space: pre-wrap;[^}]*overflow-wrap: anywhere;/s);
    expect(components).toMatch(/\.readonly-inline \{[^}]*white-space: pre-line;[^}]*overflow-wrap: anywhere;/s);
    const features = readFileSync(`${directory}/features.css`, "utf8");
    expect(features).toMatch(
      /\.submission-file-list\.submission-file-list-stacked li \{[^}]*display: grid;[^}]*grid-template-columns: minmax\(0, 1fr\) auto;[^}]*align-items: center;/s,
    );
    expect(features).toMatch(
      /\.submission-file-meta\.submission-file-meta-stacked \{[^}]*display: grid;/s,
    );
  });
});
