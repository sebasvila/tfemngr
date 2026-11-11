import { shell } from "./shell";
import { identity } from "./identity";
import { tfe } from "./tfe";
import { foundation } from "./foundation";

export const english = {
  ...shell,
  ...identity,
  ...tfe,
  ...foundation,
} as const;
