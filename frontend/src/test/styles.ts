import { readFileSync, readdirSync } from "node:fs";

/** Read the split stylesheet sources as one string for CSS contract tests. */
export function readStyles(): string {
  const directory = `${process.cwd()}/src/styles`;
  return readdirSync(directory)
    .filter((file) => file.endsWith(".css"))
    .sort()
    .map((file) => readFileSync(`${directory}/${file}`, "utf8"))
    .join("\n");
}
