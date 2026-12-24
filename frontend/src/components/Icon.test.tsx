import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";

import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Icon } from "./Icon";
import { ICONS, type IconName, type IconSize } from "./iconRegistry";

describe("Icon", () => {
  it("renders every registered semantic icon as a decorative shared SVG", () => {
    for (const name of Object.keys(ICONS) as IconName[]) {
      const { container, unmount } = render(<Icon name={name} />);
      const svg = container.querySelector("svg");
      expect(svg, name).not.toBeNull();
      expect(svg, name).toHaveAttribute("aria-hidden", "true");
      expect(svg, name).toHaveAttribute("focusable", "false");
      expect(svg, name).toHaveAttribute("data-icon", name);
      expect(svg, name).toHaveClass("icon", "icon--sm");
      unmount();
    }
  });

  it("uses the shared size classes without container-specific styling", () => {
    for (const size of ["xs", "sm", "md", "lg"] satisfies IconSize[]) {
      const { container } = render(<Icon name="thesis" size={size} />);
      expect(container.querySelector("svg")).toHaveClass(`icon--${size}`);
    }
  });

  it("keeps the normative register in sync with the iconography guide", () => {
    const guide = readFileSync(
      join(process.cwd(), "..", "docs", "guides", "iconography.md"),
      "utf8",
    );
    for (const name of Object.keys(ICONS) as IconName[]) {
      expect(guide).toContain(`| \`${name}\` |`);
    }
  });

  it("forbids inline SVG markup in production source", () => {
    const productionFiles: string[] = [];
    const walk = (directory: string) => {
      for (const entry of readdirSync(directory)) {
        const fullPath = join(directory, entry);
        if (statSync(fullPath).isDirectory()) {
          walk(fullPath);
        } else if (
          /\.(ts|tsx)$/.test(entry) &&
          !/\.test\.(ts|tsx)$/.test(entry)
        ) {
          productionFiles.push(fullPath);
        }
      }
    };
    walk(join(process.cwd(), "src"));
    const offenders = productionFiles.filter((file) =>
      /<svg\b/.test(readFileSync(file, "utf8")),
    );
    expect(offenders).toEqual([]);
  });

  it("forbids direct Lucide imports outside the registry", () => {
    const productionFiles: string[] = [];
    const walk = (directory: string) => {
      for (const entry of readdirSync(directory)) {
        const fullPath = join(directory, entry);
        if (statSync(fullPath).isDirectory()) {
          walk(fullPath);
        } else if (
          /\.(ts|tsx)$/.test(entry) &&
          !/\.test\.(ts|tsx)$/.test(entry)
        ) {
          productionFiles.push(fullPath);
        }
      }
    };
    walk(join(process.cwd(), "src"));
    const registry = join(process.cwd(), "src", "components", "iconRegistry.ts");
    const offenders = productionFiles.filter(
      (file) =>
        file !== registry &&
        /from\s+["']lucide-react["']/.test(readFileSync(file, "utf8")),
    );
    expect(offenders).toEqual([]);
  });
});
