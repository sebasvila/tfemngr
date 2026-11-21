import { shell } from "./shell";
import { identity } from "./identity";
import { tfe } from "./tfe";
import { foundation } from "./foundation";
import { p27 } from "./p27";

export const english = {
  ...shell,
  ...identity,
  ...tfe,
  ...foundation,
  ...p27,
} as const;
