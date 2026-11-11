import { shell } from "./shell";
import { identity } from "./identity";
import { tfe } from "./tfe";
import { foundation } from "./foundation";

export const catalan = {
  ...shell,
  ...identity,
  ...tfe,
  ...foundation,
} as const;
